import asyncio
import os
from dataclasses import replace
from pathlib import Path
from time import monotonic
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from pydantic import ValidationError

from backend.app.agent.memory import Journal, Pause, View
from backend.app.agent.runtime import AgentRuntime
from backend.app.agent.hybrid_planner import HybridPlanner
from backend.app.agent.schemas import TaskRequest, VerificationResult
from backend.app.browser.actions import BrowserAction


@pytest.mark.parametrize("field", ["session", "target", "fingerprint", "url"])
def test_changed_context(field):
    view = View("session", "url", "state", "target", "now", monotonic())
    with pytest.raises(Pause):
        view.check(replace(view, **{field: "changed"}), "click")


def test_risk(monkeypatch):
    monkeypatch.setenv("AURA_TTL_FILL", "5")
    monkeypatch.setenv("AURA_TTL_CLICK", "1")
    v = View("s", "u", "f", "t", "now", monotonic()-2)
    v.check(v, "fill")
    with pytest.raises(Pause):
        v.check(v, "click")


def test_parameters():
    assert BrowserAction(type="scroll", scroll_y=-100).scroll_y == -100
    assert BrowserAction(type="wait", timeout_ms=30).timeout_ms == 30
    for kind in ("timeout_ms", "wait", "scroll", "click", "navigate"):
        with pytest.raises(ValidationError):
            BrowserAction(type=kind)


@pytest.fixture
def journal(monkeypatch):
    dsn = os.getenv("AURA_TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Set AURA_TEST_DATABASE_URL to an isolated PostgreSQL database")
    import psycopg
    with psycopg.connect(dsn, autocommit=True) as db:
        db.execute((Path(__file__).parents[2] / "migrations/001_memory.sql").read_text())
    monkeypatch.setenv("AURA_DATABASE_URL", dsn)
    return Journal(dsn, str(uuid4()))


@pytest.mark.asyncio
async def test_race(journal):
    other = Journal(journal.dsn, journal.task_id)
    outcomes = await asyncio.gather(*(j.append("started", {}) for j in (journal, other)),
                                    return_exceptions=True)
    assert outcomes.count(None) == 1
    assert sum(isinstance(x, Pause) for x in outcomes) == 1
    assert (await journal.latest())[0] == 1


@pytest.mark.asyncio
async def test_atomic_and_duplicate(journal):
    await journal.append("started", {})
    def fault():
        raise RuntimeError("injected before commit")
    with pytest.raises(RuntimeError):
        await journal.append("reserved", {"action_id": "x"}, fault)
    assert (await journal.latest())[0] == 1
    await journal.append("reserved", {"action_id": "x"})
    with pytest.raises(Pause):
        await journal.append("reserved", {"action_id": "x"})
    assert (await journal.latest())[0] == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("scenario", ["ok", "lost", "changed", "unverified"])
async def test_runtime(journal, monkeypatch, scenario):
    task = TaskRequest(task_id=journal.task_id, goal="compare Laptop Beta")
    browser = MagicMock()
    for name in ("start", "navigate", "close"):
        setattr(browser, name, AsyncMock())
    page = browser.get_page.return_value
    page.url = task.start_url + "/"
    page.locator.return_value.first.wait_for = AsyncMock()
    loc = MagicMock()
    loc.wait_for = AsyncMock()
    loc.count = AsyncMock(return_value=1)
    loc.is_enabled = AsyncMock(return_value=True)
    loc.evaluate = AsyncMock(return_value="A")
    if scenario == "changed":
        loc.evaluate.side_effect = ["A", "B"]
    monkeypatch.setattr("backend.app.browser.guard.resolve_locator", lambda *_: loc)
    browser.observe = AsyncMock(return_value=SimpleNamespace(
        url=page.url, state_fingerprint="state", observed_at=MagicMock(isoformat=lambda: "now")))
    monkeypatch.setattr("backend.app.agent.runtime.BrowserController", lambda: browser)
    runtime = AgentRuntime(planner=HybridPlanner(llm_planner=None))
    runtime.executor.execute = AsyncMock(return_value={"success": True})
    if scenario == "lost":
        runtime.executor.execute.side_effect = TimeoutError()
    runtime.verifier.verify = AsyncMock(return_value=VerificationResult(
        passed=scenario != "unverified", kind="text_visible", expected="X", details="test"))
    result = await runtime.run(task)
    checkpoint = await journal.latest(True)
    if scenario == "ok":
        assert result.status == "completed"
        assert checkpoint[0] == 7 and len(checkpoint[2]["completed"]) == 3
        assert (await journal.latest())[:2] == (8, "completed")
    else:
        assert result.status != "completed" and checkpoint is None
        assert (await journal.latest())[1] == "review"
        assert result.action_count == (0 if scenario == "changed" else 1)
    calls = runtime.executor.execute.await_count
    assert (await runtime.run(task)).status == "stopped"
    assert runtime.executor.execute.await_count == calls


@pytest.mark.asyncio
async def test_live_store_checkpoint_and_duplicate(journal):
    runtime = AgentRuntime(planner=HybridPlanner(llm_planner=None))
    task = TaskRequest(task_id=journal.task_id, goal="Search for Laptop Beta and compare it.")
    result = await runtime.run(task)
    assert result.status == "completed", result.summary
    assert result.action_count == 3
    assert (await journal.latest())[:2] == (8, "completed")
    assert (await journal.latest(True))[:2] == (7, "verified")
    replay = await runtime.run(task)
    assert replay.status == "stopped" and replay.action_count == 0
    assert (await journal.latest())[0] == 8


@pytest.mark.asyncio
async def test_invalid_browser_path(monkeypatch, tmp_path):
    from backend.app.browser.controller import BrowserController
    monkeypatch.setenv("AURA_CHROMIUM_PATH", str(tmp_path / "missing"))
    with pytest.raises(FileNotFoundError, match="AURA_CHROMIUM_PATH"):
        await BrowserController().start()


def test_locator_can_be_imported_first():
    import subprocess
    import sys
    subprocess.run([sys.executable, "-c", "from backend.app.browser.locator import resolve_locator"],
                   cwd=Path(__file__).parents[2], check=True)
