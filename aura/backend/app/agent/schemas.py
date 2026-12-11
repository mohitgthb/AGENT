from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from backend.app.browser.actions import BrowserAction

class TaskRequest(BaseModel):
    """A task submitted to the AURA agent."""

    start_url: str = "http://127.0.0.1:8001"

    task_id: str = Field(default_factory=lambda: str(uuid4()))
    goal: str = Field(min_length=5, max_length=1000)

    max_actions: int = Field(default=8, ge=1, le=30)
    timeout_seconds: int = Field(default=60, ge=5, le=300)

    constraints: list[str] = Field(default_factory=list)

class Postcondition(BaseModel):
    """An observable condition that must hold after an action."""

    kind: Literal[
        "text_visible",
        "text_not_visible",
        "input_value_equals",
        "url_equals",
        "title_equals",
    ]


    value: str = Field(min_length=1, max_length=500)
    target: str | None = None

class AgentDecision(BaseModel):
    """One bounded decision made by the planner."""

    action: BrowserAction
    rationale: str = Field(min_length=3, max_length=500)

    expected_postcondition: Postcondition

class ActionRecord(BaseModel):
    """Audit record for one attempted browser action."""

    task_id: str
    sequence: int = Field(ge=1)

    action: BrowserAction
    rationale: str

    started_at: datetime
    completed_at: datetime | None = None

    success: bool = False
    verification_passed: bool | None = None

    result: str | None = None

class TaskRunResult(BaseModel):
    """Final result returned by the agent runtime."""

    task_id: str

    status: Literal[
        "completed",
        "failed",
        "stopped",
    ]

    action_count: int = Field(ge=0)
    summary: str

    started_at: datetime
    completed_at: datetime

    trace: list[ActionRecord] = Field(default_factory=list)


class VerificationResult(BaseModel):
    """Result of independently checking an action's postcondition."""

    passed: bool

    kind: str
    expected: str

    observed: str | None = None
    details: str
