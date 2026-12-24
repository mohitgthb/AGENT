from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator

class TargetSpec(BaseModel):
    strategy: Literal[
        "role",
        "label",
        "text",
        "test_id"
    ]

    value: str = Field(min_length=1, max_length=300)

class BrowserAction(BaseModel):
    type: Literal[
        "navigate",
        "click",
        "fill",
        "select",
        "scroll",
        "wait",

    ]

    target: Optional[TargetSpec] = None

    value: Optional[str] = None

    url: Optional[str] = None
    scroll_y: int | None = Field(default=None, ge=-10000, le=10000)
    timeout_ms: int | None = Field(default=None, ge=0, le=30000)

    @model_validator(mode="after")
    def validate_parameters(self):
        required = {"navigate": "url", "scroll": "scroll_y", "wait": "timeout_ms"}
        if getattr(self, required.get(self.type, "target")) is None:
            raise ValueError("Missing required action parameter")
        if self.type in ("fill", "select") and self.value is None:
            raise ValueError("Missing input value")
        return self



from playwright.async_api import Page



async def execute_action(
    page: Page,
    action: BrowserAction
) -> dict:

    if action.type == "navigate":
        raise ValueError(
            "Navigation must use BrowserController.navigate()"
        )

    if action.type == "scroll":

        await page.mouse.wheel(
            0,
            action.scroll_y
        )

        return {
            "success": True,
            "action": "scroll"
        }

    if action.type == "wait":

        await page.wait_for_timeout(
            action.timeout_ms
        )

        return {
            "success": True,
            "action": "wait"
        }

    if action.target is None:
        raise ValueError("Action target is missing")

    from .locator import resolve_locator
    locator = resolve_locator(
        page,
        action.target
    )

    if action.type == "click":

        await locator.click(
            timeout=5000
        )

    elif action.type == "fill":

        await locator.fill(
            action.value,
            timeout=5000
        )

    elif action.type == "select":

        await locator.select_option(
            label=action.value,
            timeout=5000
        )

    return {
        "success": True,
        "action": action.type,
        "target": action.target.value
    }
