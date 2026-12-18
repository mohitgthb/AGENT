from backend.app.config import Settings
from .base import LLMConfigurationError, LLMProvider
from .ollama import OllamaProvider

def create_provider(settings: Settings) -> LLMProvider:
    provider = settings.llm_provider.strip().lower()
    if provider == "ollama":
        return OllamaProvider(
            base_url=settings.llm_base_url,
            model=settings.llm_model,
            timeout_seconds=settings.llm_timeout_seconds,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            retries=settings.llm_retries,
        )
    # Explicitly fail rather than silently pretending an unimplemented adapter works.
    if provider in {"openai", "anthropic", "gemini"}:
        raise LLMConfigurationError(
            f"Provider '{provider}' is reserved for a future adapter and is not implemented yet."
        )
    raise LLMConfigurationError(f"Unsupported LLM provider: '{provider}'.")
