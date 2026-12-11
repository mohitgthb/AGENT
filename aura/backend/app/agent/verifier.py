
from playwright.async_api import Page

from backend.app.agent.schemas import (
    Postcondition,
    VerificationResult,
)


class AgentVerifier:
    """
    Independently verifies browser state after an action.
    """

    async def verify(
        self,
        page: Page,
        condition: Postcondition,
    ) -> VerificationResult:

        try:

            # 1. Check whether expected text is visible.
            if condition.kind == "text_visible":

                locator = page.get_by_text(
                    condition.value,
                    exact=True,
                )

                count = await locator.count()

                visible = False

                for index in range(count):

                    if await locator.nth(index).is_visible():
                        visible = True
                        break

                return VerificationResult(
                    passed=visible,
                    kind=condition.kind,
                    expected=condition.value,
                    observed=(
                        "Visible" if visible else "Not visible"
                    ),
                    details=(
                        "Expected text was found."
                        if visible
                        else "Expected text was not visible."
                    ),
                )

            # 2. Check whether expected text is absent.
            elif condition.kind == "text_not_visible":

                locator = page.get_by_text(
                    condition.value,
                    exact=True,
                )

                count = await locator.count()

                visible = False

                for index in range(count):

                    if await locator.nth(index).is_visible():
                        visible = True
                        break

                passed = not visible

                return VerificationResult(
                    passed=passed,
                    kind=condition.kind,
                    expected=condition.value,
                    observed=(
                        "Visible" if visible else "Not visible"
                    ),
                    details=(
                        "Text is not visible as expected."
                        if passed
                        else "Unexpected text is still visible."
                    ),
                )

            # 3. Check the value of a specific input field.
            elif condition.kind == "input_value_equals":

                if not condition.target:
                    raise ValueError(
                        "Input verification requires a target label."
                    )

                locator = page.get_by_label(
                    condition.target,
                    exact=True,
                )

                observed = await locator.input_value()

                passed = observed == condition.value

                return VerificationResult(
                    passed=passed,
                    kind=condition.kind,
                    expected=condition.value,
                    observed=observed,
                    details=(
                        "Input value matches."
                        if passed
                        else "Input value does not match."
                    ),
                )

            # 4. Check the current page URL.
            elif condition.kind == "url_equals":

                observed = page.url

                passed = observed == condition.value

                return VerificationResult(
                    passed=passed,
                    kind=condition.kind,
                    expected=condition.value,
                    observed=observed,
                    details=(
                        "URL matches."
                        if passed
                        else "URL does not match."
                    ),
                )

            # 5. Check the current page title.
            elif condition.kind == "title_equals":

                observed = await page.title()

                passed = observed == condition.value

                return VerificationResult(
                    passed=passed,
                    kind=condition.kind,
                    expected=condition.value,
                    observed=observed,
                    details=(
                        "Page title matches."
                        if passed
                        else "Page title does not match."
                    ),
                )

            raise ValueError(
                f"Unsupported condition: {condition.kind}"
            )

        except Exception as error:

            return VerificationResult(
                passed=False,
                kind=condition.kind,
                expected=condition.value,
                observed=None,
                details=f"Verification error: {error}",
            )
