from playwright.async_api import Page, Locator
from .actions import TargetSpec

def resolve_locator(
        page: Page,
        target: TargetSpec
) -> Locator:

    if target.strategy == "role":
        return page.get_by_role(
            target.value,
            exact=True
        )

    if target.strategy == "label":
        return page.get_by_label(
            target.value,
            exact=True
        )

    if target.strategy == "text":
        return page.get_by_text(
            target.value,
            exact=True
        )

    if target.strategy == "test_id":
        return page.get_by_test_id(
            target.value
        )

    raise ValueError(
        f"Unsupported locator strategy: {target.strategy}"
    )