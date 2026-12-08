from playwright.sync_api import sync_playwright

BASE_URL = "http://localhost:8001"

def test_aura_can_control_synthetic_website():
    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(BASE_URL)

        assert page.title() == "AURA Synthetic store"

        page.get_by_role(
            "heading",
            name="Laptop Alpha"
        ).wait_for()

        assert page.get_by_text(
            "Price: ₹50000"
        ).is_visible()

        page.get_by_role(
            "button",
            name="Search"
        ).click()

        assert page.get_by_role(
            "heading",
            name="Laptop Beta"
        ).is_visible()

        # Add product to comparison
        page.get_by_test_id("compare-2").click()

        assert page.get_by_text(
            "Laptop Beta - ₹55000"
        ).is_visible()

        browser.close()

