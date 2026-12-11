
import asyncio

from datetime import datetime, timezone

from backend.app.agent.schemas import (
    TaskRequest,
    ActionRecord,
    TaskRunResult,
)

from backend.app.agent.planner import DeterministicPlanner
from backend.app.agent.executor import AgentExecutor
from backend.app.agent.verifier import AgentVerifier

from backend.app.browser.controller import BrowserController


class AgentRuntime:
    """
    Coordinates planning, execution and verification.
    """

    def __init__(self):

        self.planner = DeterministicPlanner()
        self.executor = AgentExecutor()
        self.verifier = AgentVerifier()

    async def run(self, task: TaskRequest) -> TaskRunResult:

        started_at = datetime.now(timezone.utc)

        controller = BrowserController()

        trace = []
        seen_actions = set()

        status = "failed"
        summary = "Task did not complete."

        action_index = 0

        try:

            async with asyncio.timeout(task.timeout_seconds):

                await controller.start()

                await controller.navigate(task.start_url)

                while action_index < task.max_actions:

                    # 1. Ask planner for the next action.
                    decision = self.planner.propose(
                        task,
                        action_index,
                    )

                    # No more planned actions means the plan is complete.
                    if decision is None:

                        status = "completed"
                        summary = "All planned actions were completed and verified."
                        break

                    # 2. Detect repeated actions.
                    action_signature = (
                        decision.action.model_dump_json()
                    )

                    if action_signature in seen_actions:

                        status = "stopped"
                        summary = "Repeated action detected. Execution stopped."
                        break

                    seen_actions.add(action_signature)

                    # 3. Start an audit record.
                    record = ActionRecord(
                        task_id=task.task_id,
                        sequence=action_index + 1,
                        action=decision.action,
                        rationale=decision.rationale,
                        started_at=datetime.now(timezone.utc),
                    )

                    trace.append(record)

                    try:

                        # 4. Execute the action.
                        execution_result = await self.executor.execute(
                            controller,
                            decision,
                        )

                        record.success = bool(
                            execution_result.get("success", True)
                        )

                        record.result = str(execution_result)

                        if not record.success:

                            status = "failed"
                            summary = "Browser action execution failed."
                            break

                        # 5. Independently verify the result.
                        verification = await self.verifier.verify(
                            controller.get_page(),
                            decision.expected_postcondition,
                        )

                        record.verification_passed = (
                            verification.passed
                        )

                        record.completed_at = datetime.now(
                            timezone.utc
                        )

                        if not verification.passed:

                            status = "failed"

                            summary = (
                                "Action executed, but verification failed: "
                                + verification.details
                            )

                            break

                    except Exception as error:

                        record.success = False
                        record.verification_passed = False
                        record.result = str(error)

                        record.completed_at = datetime.now(
                            timezone.utc
                        )

                        status = "failed"
                        summary = f"Action failed: {error}"

                        break

                    action_index += 1

                else:

                    # Determine whether the plan actually finished
                    # or whether the action budget was exhausted.
                    next_decision = self.planner.propose(
                        task,
                        action_index,
                    )

                    if next_decision is None:

                        status = "completed"
                        summary = "All planned actions were completed and verified."

                    else:

                        status = "stopped"
                        summary = "Maximum action limit reached."

        except TimeoutError:

            status = "stopped"
            summary = "Task execution timed out."

        except Exception as error:

            status = "failed"
            summary = f"Runtime error: {error}"

        finally:

            await controller.close()

        completed_at = datetime.now(timezone.utc)

        return TaskRunResult(
            task_id=task.task_id,
            status=status,
            action_count=len(trace),
            summary=summary,
            started_at=started_at,
            completed_at=completed_at,
            trace=trace,
        )
