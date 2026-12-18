from typing import Protocol, runtime_checkable
from backend.app.agent.schemas import AgentDecision

class LLMProviderError(RuntimeError):
    """Safe, provider-independent error raised for LLM failures."""

class LLMConfigurationError(LLMProviderError):
    """Raised when provider configuration is invalid or unsupported."""

@runtime_checkable
class LLMProvider(Protocol):
    async def propose_decision(self, *, system_prompt: str, user_prompt: str) -> AgentDecision:
        """Return one schema-validated agent decision."""
