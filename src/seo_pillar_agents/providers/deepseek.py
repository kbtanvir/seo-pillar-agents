from __future__ import annotations

from .openai import OpenAIProvider


class DeepSeekProvider(OpenAIProvider):
    """DeepSeek exposes an OpenAI-compatible chat API, so only the endpoint and defaults differ."""

    name = "deepseek"
    default_model = "deepseek-chat"
    url = "https://api.deepseek.com/chat/completions"
