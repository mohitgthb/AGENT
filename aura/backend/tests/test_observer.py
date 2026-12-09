
import pytest

from backend.app.browser.controller import BrowserController


BASE_URL = "http://127.0.0.1:8001"


@pytest.mark.asyncio
async def test_observer_captures_page_state():

    controller = BrowserController()

    await controller.start()

    try:
        await controller.navigate(BASE_URL)

        observation = await controller.observe()

        assert observation.url == BASE_URL + "/"

        assert observation.title == "AURA Synthetic Store"

        assert "Laptop Alpha" in observation.body_text

        assert "Laptop Beta" in observation.body_text

        assert len(observation.interactive_elements) > 0

        assert len(observation.state_fingerprint) == 64

        print("\nOBSERVATION RESULT")
        print("URL:", observation.url)
        print("TITLE:", observation.title)

        print(
            "INTERACTIVE ELEMENTS:",
            len(observation.interactive_elements)
        )

        print(
            "FINGERPRINT:",
            observation.state_fingerprint
        )

    finally:
        await controller.close()
