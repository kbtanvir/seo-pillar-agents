from __future__ import annotations

from .base import Completion, Provider, post_json


class OpenAIProvider(Provider):
    name = "openai"
    default_model = "gpt-4o-mini"
    url = "https://api.openai.com/v1/chat/completions"

    def __init__(self, api_key: str, model: str | None = None) -> None:
        super().__init__(model)
        self._api_key = api_key

    def complete(self, *, system: str, prompt: str, agent: str, post: str) -> Completion:
        body = post_json(
            self.url,
            headers={"Authorization": f"Bearer {self._api_key}"},
            payload={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
            },
        )
        usage = body.get("usage", {})
        return Completion(
            body["choices"][0]["message"]["content"],
            usage.get("prompt_tokens", 0),
            usage.get("completion_tokens", 0),
        )
