"""Token pricing and cost tracking."""

from __future__ import annotations

import tomllib
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Price:
    input: float  # USD per 1M input tokens
    output: float  # USD per 1M output tokens


class Pricing:
    """Price table loaded from ``pricing.toml``."""

    def __init__(self, table: dict, as_of: str = "unknown") -> None:
        self._table = table
        self.as_of = as_of

    @classmethod
    def load(cls, path: Path) -> "Pricing":
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        as_of = data.pop("meta", {}).get("prices_as_of", "unknown")
        return cls(data, as_of)

    def lookup(self, provider: str, model: str) -> Price | None:
        """Return the price, ``$0`` for ollama, or ``None`` if the model is unpriced."""
        if provider == "ollama":
            return Price(0.0, 0.0)
        entry = self._table.get(provider, {}).get(model)
        return Price(entry["input"], entry["output"]) if entry else None

    def cost(self, provider: str, model: str, tokens_in: int, tokens_out: int) -> float:
        price = self.lookup(provider, model)
        if price is None:
            return 0.0
        return (tokens_in * price.input + tokens_out * price.output) / 1_000_000


@dataclass(frozen=True)
class Step:
    agent: str
    post: str
    tokens_in: int
    tokens_out: int
    usd: float


@dataclass
class CostTracker:
    pricing: Pricing
    provider: str
    model: str
    steps: list[Step] = field(default_factory=list)

    @property
    def priced(self) -> bool:
        return self.pricing.lookup(self.provider, self.model) is not None

    def record(self, agent: str, post: str, tokens_in: int, tokens_out: int) -> Step:
        usd = self.pricing.cost(self.provider, self.model, tokens_in, tokens_out)
        step = Step(agent, post, tokens_in, tokens_out, usd)
        self.steps.append(step)
        return step

    def _group(self, key: str) -> dict[str, tuple[int, int, float]]:
        out: dict[str, list] = defaultdict(lambda: [0, 0, 0.0])
        for s in self.steps:
            row = out[getattr(s, key)]
            row[0] += s.tokens_in
            row[1] += s.tokens_out
            row[2] += s.usd
        return {k: (v[0], v[1], v[2]) for k, v in out.items()}

    def by_agent(self) -> dict[str, tuple[int, int, float]]:
        return self._group("agent")

    def by_post(self) -> dict[str, tuple[int, int, float]]:
        return self._group("post")

    @property
    def total_in(self) -> int:
        return sum(s.tokens_in for s in self.steps)

    @property
    def total_out(self) -> int:
        return sum(s.tokens_out for s in self.steps)

    @property
    def total_usd(self) -> float:
        return sum(s.usd for s in self.steps)


def fmt_usd(value: float) -> str:
    if value == 0:
        return "$0.00"
    return f"${value:,.4f}" if value < 1 else f"${value:,.2f}"
