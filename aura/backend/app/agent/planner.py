
from backend.app.agent.schemas import (
    TaskRequest,
    AgentDecision,
    Postcondition,
)

from backend.app.browser.actions import (
    BrowserAction,
    TargetSpec,
)


class DeterministicPlanner:
    """
    A rule-based planner for testing the AURA agent runtime.

    This is a temporary planner.
    A local LLM planner will replace it later.
    """

    def propose(
        self,
        task: TaskRequest,
        action_index: int,
    ) -> AgentDecision | None:

        goal = task.goal.lower()

        if "laptop beta" not in goal:
            raise ValueError(
                "The deterministic planner currently supports "
                "tasks involving Laptop Beta."
            )

        if "compare" not in goal:
            raise ValueError(
                "The task must request product comparison."
            )

        steps = [

            AgentDecision(
                action=BrowserAction(
                    type="fill",
                    target=TargetSpec(
                        strategy="label",
                        value="Search products:"
                    ),
                    value="Laptop Beta",
                ),
                rationale="Enter Laptop Beta in the product search field.",
                expected_postcondition=Postcondition(
                  kind="input_value_equals",
                  target="Search products:",
                  value="Laptop Beta",
                ),
            ),

            AgentDecision(
                action=BrowserAction(
                    type="click",
                    target=TargetSpec(
                        strategy="text",
                        value="Search",
                    ),
                ),
                rationale="Submit the product search.",
                expected_postcondition=Postcondition(
                    kind="text_visible",
                    value="Laptop Beta",
            ),
            ),

            AgentDecision(
                action=BrowserAction(
                    type="click",
                    target=TargetSpec(
                        strategy="test_id",
                        value="compare-2",
                    ),
                ),
                rationale="Add Laptop Beta to the comparison list.",
                expected_postcondition=Postcondition(
                    kind="text_visible",
                    value="Laptop Beta - ₹55000",
                ),
            ),
        ]

        if action_index >= len(steps):
            return None

        if action_index < 0:
            raise ValueError("action_index cannot be negative.")

        return steps[action_index]
