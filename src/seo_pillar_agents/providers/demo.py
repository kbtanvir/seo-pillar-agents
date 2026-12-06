"""Replays canned responses from ``demo/`` so the whole flow runs with no key and no network."""

from __future__ import annotations

import json
import time
from pathlib import Path

from ..agents import NOTE_MARK
from .base import Completion, Provider, ProviderError

STAGE_FILES = {"write": "1-draft.md", "review": "2-reviewed.md", "rewrite": "3-rewritten.md"}


def load_inputs(demo_dir: Path) -> dict:
    return json.loads((demo_dir / "inputs.json").read_text(encoding="utf-8"))


class DemoProvider(Provider):
    name = "demo"
    default_model = "demo"

    def __init__(self, demo_dir: Path, model: str | None = None, delay: float = 0.6) -> None:
        super().__init__(model)
        self.dir = demo_dir
        self.delay = delay
        # Demo posts are short; scale token counts so the cost table looks like full-length posts.
        self.scale = load_inputs(demo_dir).get("token_scale", 1)

    def _response(self, agent: str, post: str) -> str:
        if agent == "plan":
            return (self.dir / "plan.json").read_text(encoding="utf-8")
        folder = self.dir / "posts" / post
        try:
            text = (folder / STAGE_FILES[agent]).read_text(encoding="utf-8")
        except (KeyError, FileNotFoundError):
            raise ProviderError(f"no demo data for {agent}/{post}") from None
        if agent == "review":
            note = (folder / "note.txt").read_text(encoding="utf-8").strip()
            text = f"{text.rstrip()}\n\n{NOTE_MARK}\n{note}"
        return text

    def complete(self, *, system: str, prompt: str, agent: str, post: str) -> Completion:
        text = self._response(agent, post)
        time.sleep(self.delay)
        scale = 1 if agent == "plan" else self.scale  # the plan is small even for real runs
        tokens_in = max(1, (len(system) + len(prompt)) // 4) * scale
        tokens_out = max(1, len(text) // 4) * scale
        return Completion(text, tokens_in, tokens_out)
