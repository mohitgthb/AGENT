
import pytest

from backend.app.browser.controller import BrowserController
from backend.app.browser.actions import (
    BrowserAction,
    TargetSpec
)


BASE_URL = "http://127.0.0.1:8001"


@pytest.mark.asyncio
async def test_browser_navigation():

    controller = BrowserController()

    await controller.start()

    try:
        result = await controller.navigate(BASE_URL)

        assert result["status"] == 200

        page = controller.get_page()

        assert await page.title() == "AURA Synthetic Store"

    finally:
        await controller.close()


@pytest.mark.asyncio
async def test_browser_can_search_and_click():

    controller = BrowserController()

    await controller.start()

    try:
        await controller.navigate(BASE_URL)

        await controller.get_page().get_by_role(
            "heading",
            name="Laptop Alpha"
        ).wait_for()

        fill_action = BrowserAction(
            type="fill",
            target=TargetSpec(
                strategy="label",
                value="Search products:"
            ),
            value="Laptop Beta"
        )

        await controller.perform(fill_action)

        search_action = BrowserAction(
            type="click",
            target=TargetSpec(
                strategy="text",
                value="Search"
            )
        )

        # The page has only one Search button.
        await controller.perform(search_action)

        page = controller.get_page()

        assert await page.get_by_role(
            "heading",
            name="Laptop Beta"
        ).is_visible()

        compare_action = BrowserAction(
            type="click",
            target=TargetSpec(
                strategy="test_id",
                value="compare-2"
            )
        )

        await controller.perform(compare_action)

        assert await page.get_by_text(
            "Laptop Beta - ₹55000"
        ).is_visible()

    finally:
        await controller.close()


@pytest.mark.asyncio
async def test_external_navigation_is_blocked():

    controller = BrowserController()

    await controller.start()

    try:
        with pytest.raises(ValueError):
            await controller.navigate(
                "https://google.com"
            )

    finally:
        await controller.close()
