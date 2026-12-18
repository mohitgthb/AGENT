
import pytest

from backend.app.agent.runtime import AgentRuntime
from backend.app.agent.schemas import TaskRequest
from backend.app.agent.hybrid_planner import HybridPlanner


@pytest.mark.asyncio
async def test_complete_agent_workflow():

    runtime = AgentRuntime(planner=HybridPlanner(llm_planner=None))

    task = TaskRequest(
        goal="Search for Laptop Beta and compare it.",
        max_actions=5,
        timeout_seconds=60,
    )

    result = await runtime.run(task)

    assert result.status == "completed"

    assert result.action_count == 3

    assert len(result.trace) == 3

    for record in result.trace:

        assert record.success is True
        assert record.verification_passed is True

        assert record.completed_at is not None


@pytest.mark.asyncio
async def test_agent_rejects_unsupported_task():

    runtime = AgentRuntime(planner=HybridPlanner(llm_planner=None))

    task = TaskRequest(
        goal="Open a weather website.",
    )

    result = await runtime.run(task)

    assert result.status == "failed"
    assert result.action_count == 0
