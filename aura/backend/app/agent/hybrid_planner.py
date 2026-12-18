import logging

from backend.app.agent.schemas import AgentDecision, TaskRequest
from backend.app.agent.planner import DeterministicPlanner
from backend.app.agent.llm_planner import LLMPlanner
from backend.app.browser.observer import Observation

logger = logging.getLogger(__name__)

class HybridPlanner:
    """Use the LLM when available; fall back to the deterministic baseline on failure."""

    def __init__(
        self,
        llm_planner: LLMPlanner | None,
        deterministic_planner: DeterministicPlanner | None = None,
        fallback_enabled: bool = True,
    ) -> None:
        self.llm_planner = llm_planner
        self.deterministic_planner = deterministic_planner or DeterministicPlanner()
        self.fallback_enabled = fallback_enabled

    async def propose(
        self, task: TaskRequest, action_index: int, observation: Observation
    ) -> AgentDecision | None:
        if self.llm_planner is not None:
            try:
                return await self.llm_planner.propose(task, action_index, observation)
            except Exception as exc:
                logger.warning(
                    "LLM planning failed; deterministic fallback is %s. Error type: %s",
                    "enabled" if self.fallback_enabled else "disabled",
                    type(exc).__name__,
                )
                if not self.fallback_enabled:
                    raise
        return self.deterministic_planner.propose(task, action_index)
