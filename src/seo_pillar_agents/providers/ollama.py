from __future__ import annotations

from .base import Completion, Provider, post_json


class OllamaProvider(Provider):
    """Local models through the Ollama HTTP API. No key, no cost."""

    name = "ollama"
    default_model = "llama3.1"

    def __init__(self, model: str | None = None, host: str = "http://localhost:11434") -> None:
        super().__init__(model)
        self.url = f"{host.rstrip('/')}/api/chat"

    def complete(self, *, system: str, prompt: str, agent: str, post: str) -> Completion:
        body = post_json(
            self.url,
            headers={},
            payload={
                "model": self.model,
                "stream": False,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=600.0,
        )
        return Completion(
            body["message"]["content"],
            body.get("prompt_eval_count", 0),
            body.get("eval_count", 0),
        )
