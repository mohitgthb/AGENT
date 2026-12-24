"""Bound observations for the local store. No arbitrary scripting from plans."""
from hashlib import sha256
from time import monotonic

from ..agent.memory import Pause, View
from .locator import resolve_locator


async def inspect_target(controller, session, task, action):
    page = controller.get_page()
    controller.validate_url(page.url)
    if page.url != task.start_url.rstrip("/") + "/" or task.constraints:
        raise Pause("Protected mode requires the local store root and no unsupported constraints.")
    if action.type not in ("click", "fill", "select") or not action.target:
        raise Pause("Action outside the protected store policy.")
    tick = monotonic()
    locator = resolve_locator(page, action.target)
    await locator.wait_for(state="visible", timeout=5000)
    if await locator.count() != 1 or not await locator.is_enabled():
        raise Pause("Target ambiguous or disabled.")
    identity = await locator.evaluate("""el => JSON.stringify([
        el.tagName, el.id, el.getAttribute('data-testid'), el.innerText,
        el.value, el.parentElement?.innerText, location.href
    ])""")
    obs = await controller.observe()
    controller.validate_url(obs.url)
    if obs.url != task.start_url.rstrip("/") + "/":
        raise Pause("Unexpected navigation.")
    return View(session, obs.url, obs.state_fingerprint,
                sha256(identity.encode()).hexdigest(), obs.observed_at.isoformat(), tick)
