
import pytest

from backend.app.agent.verifier import AgentVerifier
from backend.app.agent.schemas import Postcondition
from backend.app.browser.controller import BrowserController


BASE_URL = "http://127.0.0.1:8001"


@pytest.mark.asyncio
async def test_verify_visible_text():

    controller = BrowserController()
    verifier = AgentVerifier()

    await controller.start()

    try:
        await controller.navigate(BASE_URL)

        result = await verifier.verify(
            controller.get_page(),
            Postcondition(
                kind="text_visible",
                value="Laptop Alpha",
            ),
        )

        assert result.passed is True

    finally:
        await controller.close()


@pytest.mark.asyncio
async def test_verify_missing_text():

    controller = BrowserController()
    verifier = AgentVerifier()

    await controller.start()

    try:
        await controller.navigate(BASE_URL)

        result = await verifier.verify(
            controller.get_page(),
            Postcondition(
                kind="text_not_visible",
                value="Laptop Omega",
            ),
        )

        assert result.passed is True

    finally:
        await controller.close()


@pytest.mark.asyncio
async def test_verify_input_value():

    controller = BrowserController()
    verifier = AgentVerifier()

    await controller.start()

    try:
        await controller.navigate(BASE_URL)

        page = controller.get_page()

        await page.get_by_label(
            "Search products:",
            exact=True,
        ).fill("Laptop Beta")

        result = await verifier.verify(
            page,
            Postcondition(
                kind="input_value_equals",
                target="Search products:",
                value="Laptop Beta",
            ),
        )

        assert result.passed is True
        assert result.observed == "Laptop Beta"

    finally:
        await controller.close()


@pytest.mark.asyncio
async def test_verify_page_title_and_url():

    controller = BrowserController()
    verifier = AgentVerifier()

    await controller.start()

    try:
        await controller.navigate(BASE_URL)

        page = controller.get_page()

        title_result = await verifier.verify(
            page,
            Postcondition(
                kind="title_equals",
                value="AURA Synthetic Store",
            ),
        )

        url_result = await verifier.verify(
            page,
            Postcondition(
                kind="url_equals",
                value=BASE_URL + "/",
            ),
        )

        assert title_result.passed is True
        assert url_result.passed is True

    finally:
        await controller.close()


