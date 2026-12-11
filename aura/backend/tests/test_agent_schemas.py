import pytest

from pydantic import ValidationError

from backend.app.agent.schemas import (
    TaskRequest,
    Postcondition,  
    AgentDecision,
)

from backend.app.browser.actions import (
    BrowserAction,
    TargetSpec,
)

def test_task_request_generates_task_id():

    task = TaskRequest(
        goal="Search for Laptop Beta and compare it."
    )

    assert task.task_id
    assert task.max_actions == 8
    assert task.timeout_seconds == 60

def test_task_request_rejects_invalid_action_limit():

    with pytest.raises(ValidationError):

        TaskRequest(
            goal="Search for Laptop Beta.",
            max_actions=100
        )

def test_postcondition_schema():

    condition = Postcondition(
        kind="text_visible",
        value="Laptop Beta"
    )

    assert condition.kind == "text_visible"
    assert condition.value == "Laptop Beta"


def test_agent_decision_schema():

    decision = AgentDecision(
        action=BrowserAction(
            type="click",
            target=TargetSpec(
                strategy="text",
                value="Search"
            )
        ),
        rationale="Submit the search.",
        expected_postcondition=Postcondition(
            kind="text_visible",
            value="Laptop Beta"
        )
    )

    assert decision.action.type == "click"
    assert decision.expected_postcondition.value == "Laptop Beta"
