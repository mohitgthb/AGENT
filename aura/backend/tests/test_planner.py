
import pytest

from backend.app.agent.schemas import TaskRequest
from backend.app.agent.planner import DeterministicPlanner


def test_planner_proposes_search_input():

    planner = DeterministicPlanner()

    task = TaskRequest(
        goal="Search for Laptop Beta and compare it."
    )

    decision = planner.propose(task, 0)

    assert decision.action.type == "fill"
    assert decision.action.value == "Laptop Beta"


def test_planner_proposes_search_click():

    planner = DeterministicPlanner()

    task = TaskRequest(
        goal="Search for Laptop Beta and compare it."
    )

    decision = planner.propose(task, 1)

    assert decision.action.type == "click"
    assert decision.expected_postcondition.kind == "text_visible"


def test_planner_proposes_comparison():

    planner = DeterministicPlanner()

    task = TaskRequest(
        goal="Search for Laptop Beta and compare it."
    )

    decision = planner.propose(task, 2)

    assert decision.action.type == "click"
    assert decision.action.target.value == "compare-2"


def test_planner_stops_after_final_step():

    planner = DeterministicPlanner()

    task = TaskRequest(
        goal="Search for Laptop Beta and compare it."
    )

    decision = planner.propose(task, 3)

    assert decision is None


def test_planner_rejects_unsupported_task():

    planner = DeterministicPlanner()

    task = TaskRequest(
        goal="Open a weather website."
    )

    with pytest.raises(ValueError):
        planner.propose(task, 0)
