import json
import logging
from typing import Any

from backend.app.agent.schemas import AgentDecision, TaskRequest
from backend.app.browser.observer import Observation
from backend.app.llm.base import LLMProvider

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are AURA's browser task planner. Propose exactly ONE next browser action.
You do not execute actions. Use only the supplied observed page and user goal.
Never invent targets that are absent from the observation. Never propose arbitrary code,
shell commands, external navigation, purchases, credential entry, or actions outside
the controlled test website. Return only JSON matching the supplied AgentDecision schema.
The action must use an allowed action type and a supported target strategy. Keep the
rationale concise and define a postcondition that can be independently verified."""

class LLMPlanner:
    def __init__(self, provider: LLMProvider) -> None:
        self.provider = provider

    async def propose(
        self, task: TaskRequest, action_index: int, observation: Observation
    ) -> AgentDecision:
        context: dict[str, Any] = {
            "goal": task.goal,
            "action_index": action_index,
            "constraints": task.constraints,
            "current_page": {
                "url": observation.url,
                "title": observation.title,
                "body_text": observation.body_text[:6000],
                "interactive_elements": observation.interactive_elements[:60],
            },
            "required_output": AgentDecision.model_json_schema(),
        }
        return await self.provider.propose_decision(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=json.dumps(context, ensure_ascii=False),
        )
