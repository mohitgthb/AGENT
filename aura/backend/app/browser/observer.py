import hashlib
import json

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel
from playwright.async_api import Page

class Observation(BaseModel):

    url: str
    title: str
    body_text: str
    interactive_elements: list[dict[str, Any]]
    state_fingerprint: str
    observed_at: datetime

class BrowserObserver:

    async def capture(
            self,
            page: Page
    ) -> Observation:

        title = await page.title()
        url = page.url

        body_text = await page.locator(
            "body"
        ).inner_text(timeout=5000)

        body_text = body_text[:8000]

        elements = await page.locator(
            "button, input, select, a, [role='button']"
        ).evaluate_all("""
            elements => elements.slice(0, 100).map(el => ({
                tag: el.tagName.toLowerCase(),
                text: (el.innerText || '').trim().slice(0, 200),
                role: el.getAttribute('role'),
                aria_label: el.getAttribute('aria-label'),
                placeholder: el.getAttribute('placeholder'),
                test_id: el.getAttribute('data-testid'),
                value: el.tagName === "INPUT" && el.type === "text" ? el.value : null,
                disabled: Boolean(el.disabled)
            }))
        """)

        fingerprint_data = {
            "url": url,
            "title": title,
            "body_text": body_text,
            "interactive_elements": elements
        }

        serialized = json.dumps(
            fingerprint_data,
            sort_keys=True,
            ensure_ascii=False
        )

        fingerprint = hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

        return Observation(
            url=url,
            title=title,
            body_text=body_text,
            interactive_elements=elements,
            state_fingerprint=fingerprint,
            observed_at=datetime.now(timezone.utc)
        )
