"""The one interface every provider implements."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Completion:
    text: str
    tokens_in: int
    tokens_out: int


class ProviderError(RuntimeError):
    pass


class Provider(ABC):
    name: str
    default_model: str

    def __init__(self, model: str | None = None) -> None:
        self.model = model or self.default_model

    @abstractmethod
    def complete(self, *, system: str, prompt: str, agent: str, post: str) -> Completion:
        """Run one prompt. ``agent`` and ``post`` are labels; only the demo provider uses them."""


def post_json(url: str, *, headers: dict, payload: dict, timeout: float = 180.0) -> dict:
    """POST JSON and return the decoded body, with errors that never echo the request headers."""
    import httpx

    try:
        resp = httpx.post(url, headers=headers, json=payload, timeout=timeout)
    except httpx.HTTPError as exc:
        raise ProviderError(f"request to {httpx.URL(url).host} failed: {type(exc).__name__}") from None
    if resp.status_code >= 400:
        raise ProviderError(f"{httpx.URL(url).host} returned {resp.status_code}: {resp.text[:300]}")
    return resp.json()
