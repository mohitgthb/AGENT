
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import (
    async_playwright,
    Browser,
    BrowserContext,
    Page,
    Playwright
)

from .actions import BrowserAction, execute_action
from .observer import BrowserObserver, Observation


class BrowserController:

    def __init__(self):

        self.playwright: Playwright | None = None
        self.browser: Browser | None = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None

        self.observer = BrowserObserver()

        self.allowed_hosts = {
            "localhost",
            "127.0.0.1"
        }

        self.allowed_ports = {8001}

    async def start(self):

        if self.browser is not None:
            raise RuntimeError("Browser already started")

        executable = os.getenv("AURA_CHROMIUM_PATH") or None
        if executable and not Path(executable).is_file():
            raise FileNotFoundError("AURA_CHROMIUM_PATH must point to a browser executable")
        self.playwright = await async_playwright().start()

        self.browser = await self.playwright.chromium.launch(
            executable_path=executable, headless=True
        )

        self.context = await self.browser.new_context()

        self.page = await self.context.new_page()

        return self

    async def close(self):

        try:
            if self.context:
                await self.context.close()

            if self.browser:
                await self.browser.close()

        finally:
            if self.playwright:
                await self.playwright.stop()

            self.page = None
            self.context = None
            self.browser = None
            self.playwright = None

    def get_page(self) -> Page:

        if self.page is None:
            raise RuntimeError("Browser is not started")

        return self.page

    def validate_url(self, url: str):

        try:
            parsed = urlsplit(url)
            port = parsed.port
        except ValueError as exc:
            raise ValueError("Invalid URL") from exc

        if parsed.scheme != "http":
            raise ValueError("Only HTTP is allowed")

        if parsed.hostname not in self.allowed_hosts:
            raise ValueError("Host is not allowlisted")

        if port not in self.allowed_ports:
            raise ValueError("Port is not allowlisted")

    async def navigate(self, url: str):

        self.validate_url(url)

        page = self.get_page()

        response = await page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=10000
        )

        return {
            "url": page.url,
            "status": response.status if response else None
        }

    async def observe(self) -> Observation:

        return await self.observer.capture(
            self.get_page()
        )

    async def perform(
        self,
        action: BrowserAction
    ) -> dict:

        if action.type == "navigate":

            return await self.navigate(
                action.url
            )

        return await execute_action(
            self.get_page(),
            action
        )
