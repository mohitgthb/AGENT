import os
from hashlib import sha256
from uuid import uuid4

from .memory import Journal, Pause, evidence
from ..browser.guard import inspect_target


class Protection:
    """Run-local state plus durable reservations when configured."""

    def __init__(self, task):
        self.task = task
        self.session = str(uuid4())
        self.journal = Journal(os.getenv("AURA_DATABASE_URL"), task.task_id)
        self.state = {"goal": task.goal, "session": self.session, "application": "browser",
                      "start_url": task.start_url, "completed": []}
        self.previous = None

    async def start(self):
        if self.task.start_url.rstrip("/") not in ("http://localhost:8001", "http://127.0.0.1:8001"):
            raise Pause("Only the local store root is supported.")
        if self.task.constraints:
            raise Pause("Cannot enforce custom constraints.")
        await self.journal.append("started", self.state)

    async def reserve(self, controller, decision):
        action = decision.action
        view = await inspect_target(controller, self.session, self.task, action)
        if self.previous and self.previous != view.fingerprint:
            raise Pause("Page changed after checkpoint. Review required.")
        current = await inspect_target(controller, self.session, self.task, action)
        self.state.update(action_id=sha256(action.model_dump_json().encode()).hexdigest(),
                          pending=decision.model_dump(mode="json"), observation=evidence(view))
        self.state.pop("verification", None)
        await self.journal.append("reserved", self.state, lambda: view.check(current, action.type))
        live = await inspect_target(controller, self.session, self.task, action)
        view.check(live, action.type)

    async def checkpoint(self, controller, verification):
        obs = await controller.observe()
        if obs.url != self.state["observation"]["url"]:
            raise Pause("Unexpected post-action navigation.")
        self.previous = obs.state_fingerprint
        self.state.update(verification=verification.model_dump(mode="json"),
                          post_fingerprint=self.previous, verified_at=obs.observed_at.isoformat(),
                          completed=self.state["completed"] + [self.state["action_id"]],
                          pending=None)
        await self.journal.append("verified", self.state)

    async def finish(self, status, trace):
        if self.journal.version:
            await self.journal.append("completed" if status == "completed" else "review",
                                      {"status": status, "attempts": len(trace),
                                       "last_version": self.journal.version})
