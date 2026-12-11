
from backend.app.agent.schemas import AgentDecision
from backend.app.browser.controller import BrowserController


class AgentExecutor:
    """
    Executes planner decisions using the browser controller.
    """

    async def execute(
        self,
        controller: BrowserController,
        decision: AgentDecision,
    ) -> dict:

        result = await controller.perform(
            decision.action
        )

        return result
