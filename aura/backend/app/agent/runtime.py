import asyncio
import logging
import os
from .memory import Pause
from .protection import Protection
from datetime import datetime, timezone

from backend.app.config import get_settings
from backend.app.agent.schemas import TaskRequest, ActionRecord, TaskRunResult
from backend.app.agent.planner import DeterministicPlanner
from backend.app.agent.llm_planner import LLMPlanner
from backend.app.agent.hybrid_planner import HybridPlanner
from backend.app.llm.factory import create_provider
from backend.app.agent.executor import AgentExecutor
from backend.app.agent.verifier import AgentVerifier
from backend.app.browser.controller import BrowserController

logger = logging.getLogger(__name__)

class _UnavailableLLMPlanner:
    async def propose(self, task, action_index, observation):
        raise RuntimeError("Configured LLM provider is unavailable.")

class AgentRuntime:
    """Coordinates planning, execution and verification; the model never executes tools."""

    def __init__(self, planner=None):
        self.executor = AgentExecutor()
        self.verifier = AgentVerifier()
        if planner is not None:
            self.planner = planner
        else:
            settings = get_settings()
            llm_planner = None
            try:
                llm_planner = LLMPlanner(create_provider(settings))
            except Exception as exc:
                logger.warning("LLM provider initialization failed. Error type: %s", type(exc).__name__)
                if not settings.llm_fallback_enabled:
                    llm_planner = _UnavailableLLMPlanner()
            self.planner = HybridPlanner(
                llm_planner=llm_planner,
                deterministic_planner=DeterministicPlanner(),
                fallback_enabled=settings.llm_fallback_enabled,
            )

    async def _propose(self, task, action_index, controller):
        observation = await controller.observe()
        return await self.planner.propose(task, action_index, observation)

    async def run(self, task: TaskRequest) -> TaskRunResult:
        started_at = datetime.now(timezone.utc)
        controller = BrowserController()
        protection = Protection(task) if os.getenv("AURA_DATABASE_URL") else None
        trace = []
        seen_actions = set()
        status = "failed"
        summary = "Task did not complete."
        action_index = 0
        try:
            async with asyncio.timeout(task.timeout_seconds):
                if protection:
                    await protection.start()
                await controller.start()
                await controller.navigate(task.start_url)
                if protection:
                    await controller.get_page().locator(".product").first.wait_for(state="visible", timeout=5000)
                while action_index < task.max_actions:
                    decision = await self._propose(task, action_index, controller)
                    if decision is None:
                        status = "completed"
                        summary = "All planned actions were completed and verified."
                        break
                    action_signature = decision.action.model_dump_json()
                    if action_signature in seen_actions:
                        status = "stopped"
                        summary = "Repeated action detected. Execution stopped."
                        break
                    seen_actions.add(action_signature)
                    if protection:
                        await protection.reserve(controller, decision)
                    record = ActionRecord(
                        task_id=task.task_id,
                        sequence=action_index + 1,
                        action=decision.action,
                        rationale=decision.rationale,
                        started_at=datetime.now(timezone.utc),
                    )
                    trace.append(record)
                    try:
                        execution_result = await self.executor.execute(controller, decision)
                        record.success = bool(execution_result.get("success", True))
                        record.result = str(execution_result)
                        if not record.success:
                            status = "failed"
                            summary = "Browser action execution failed."
                            break
                        verification = await self.verifier.verify(
                            controller.get_page(), decision.expected_postcondition
                        )
                        record.verification_passed = verification.passed
                        record.completed_at = datetime.now(timezone.utc)
                        if not verification.passed:
                            status = "failed"
                            summary = "Action executed, but verification failed: " + verification.details
                            break
                        if protection:
                            await protection.checkpoint(controller, verification)
                    except Pause:
                        raise
                    except Exception as error:
                        logger.exception("Agent action or verification failed")
                        record.success = False
                        record.verification_passed = False
                        record.result = f"{type(error).__name__}: {error}"
                        record.completed_at = datetime.now(timezone.utc)
                        status = "failed"
                        summary = f"Action failed: {type(error).__name__}"
                        break
                    action_index += 1
                else:
                    next_decision = await self._propose(task, action_index, controller)
                    if next_decision is None:
                        status = "completed"
                        summary = "All planned actions were completed and verified."
                    else:
                        status = "stopped"
                        summary = "Maximum action limit reached."
        except Pause as error:
            status = "stopped"
            summary = str(error)
        except TimeoutError:
            status = "stopped"
            summary = "Task execution timed out."
        except Exception as error:
            logger.error("Agent runtime failed (%s)", type(error).__name__)
            status = "failed"
            summary = f"Runtime error: {type(error).__name__}"
        finally:
            await controller.close()
            if protection:
                try:
                    async with asyncio.timeout(10):
                        await protection.finish(status, trace)
                except Exception:
                    status = "stopped"
                    summary = "Memory finalization uncertain. Inspect history before retrying."
        return TaskRunResult(
            task_id=task.task_id,
            status=status,
            action_count=len(trace),
            summary=summary,
            started_at=started_at,
            completed_at=datetime.now(timezone.utc),
            trace=trace,
        )
