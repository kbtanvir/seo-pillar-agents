from __future__ import annotations

from .base import Completion, Provider, post_json


class AnthropicProvider(Provider):
    name = "anthropic"
    default_model = "claude-sonnet-5-5"
    url = "https://api.anthropic.com/v1/messages"

    def __init__(self, api_key: str, model: str | None = None) -> None:
        super().__init__(model)
        self._api_key = api_key

    def complete(self, *, system: str, prompt: str, agent: str, post: str) -> Completion:
        body = post_json(
            self.url,
            headers={"x-api-key": self._api_key, "anthropic-version": "2023-06-01"},
            payload={
                "model": self.model,
                "max_tokens": 4096,
                "system": system,
                "messages": [{"role": "user", "content": prompt}],
            },
        )
        text = "".join(b.get("text", "") for b in body["content"] if b.get("type") == "text")
        usage = body.get("usage", {})
        return Completion(text, usage.get("input_tokens", 0), usage.get("output_tokens", 0))
