from __future__ import annotations

from .anthropic import AnthropicProvider
from .deepseek import DeepSeekProvider
from .base import Completion, Provider, ProviderError
from .ollama import OllamaProvider
from .openai import OpenAIProvider

PROVIDERS = ("deepseek", "openai", "anthropic", "ollama")
DEFAULT_MODELS = {
    "deepseek": DeepSeekProvider.default_model,
    "anthropic": AnthropicProvider.default_model,
    "openai": OpenAIProvider.default_model,
    "ollama": OllamaProvider.default_model,
}
KEY_ENV_VARS = {"deepseek": "DEEPSEEK_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}


def make_provider(name: str, model: str | None, api_key: str | None) -> Provider:
    if name == "ollama":
        return OllamaProvider(model)
    if not api_key:
        raise ProviderError(f"{name} needs an API key (set {KEY_ENV_VARS[name]})")
    if name == "anthropic":
        return AnthropicProvider(api_key, model)
    if name == "openai":
        return OpenAIProvider(api_key, model)
    if name == "deepseek":
        return DeepSeekProvider(api_key, model)
    raise ProviderError(f"unknown provider: {name}")


__all__ = ["PROVIDERS", "DEFAULT_MODELS", "KEY_ENV_VARS", "Completion", "Provider", "ProviderError", "make_provider"]
