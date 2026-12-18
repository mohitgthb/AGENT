import asyncio
import logging
from typing import Any

import httpx
from pydantic import ValidationError

from backend.app.agent.schemas import AgentDecision
from .base import LLMProviderError

logger = logging.getLogger(__name__)

class OllamaProvider:
    """Ollama chat adapter. It only returns a validated proposal; it never executes actions."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        timeout_seconds: float = 45.0,
        temperature: float = 0.0,
        max_tokens: int = 512,
        retries: int = 1,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.retries = retries
        self.transport = transport

    async def propose_decision(self, *, system_prompt: str, user_prompt: str) -> AgentDecision:
        payload: dict[str, Any] = {
            "model": self.model,
            "stream": False,
            "format": AgentDecision.model_json_schema(),
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
            },
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                timeout = httpx.Timeout(self.timeout_seconds)
                async with httpx.AsyncClient(
                    timeout=timeout, transport=self.transport
                ) as client:
                    response = await client.post(
                        f"{self.base_url}/api/chat", json=payload
                    )
                    response.raise_for_status()
                    data = response.json()
                content = data.get("message", {}).get("content")
                if not isinstance(content, str) or not content.strip():
                    raise LLMProviderError("Ollama returned an empty response.")
                try:
                    return AgentDecision.model_validate_json(content)
                except (ValidationError, ValueError) as exc:
                    raise LLMProviderError(
                        "Ollama response did not match the AgentDecision schema."
                    ) from exc
            except (httpx.TimeoutException, httpx.ConnectError, httpx.RemoteProtocolError) as exc:
                last_error = exc
                logger.warning(
                    "Ollama request failed (attempt %s/%s): %s",
                    attempt + 1, self.retries + 1, type(exc).__name__
                )
                if attempt < self.retries:
                    await asyncio.sleep(min(0.25 * (2 ** attempt), 1.0))
            except httpx.HTTPStatusError as exc:
                # Retry only server-side errors; 4xx usually means configuration/request error.
                if exc.response.status_code >= 500 and attempt < self.retries:
                    last_error = exc
                    await asyncio.sleep(min(0.25 * (2 ** attempt), 1.0))
                    continue
                raise LLMProviderError(
                    f"Ollama returned HTTP {exc.response.status_code}."
                ) from exc
            except (ValueError, LLMProviderError):
                raise
            except Exception as exc:
                logger.exception("Unexpected Ollama adapter failure")
                raise LLMProviderError("Unexpected Ollama provider failure.") from exc
        raise LLMProviderError(
            f"Ollama request failed after {self.retries + 1} attempt(s)."
        ) from last_error
