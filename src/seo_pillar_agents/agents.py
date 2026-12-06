"""The three agents: planner, writer (two passes) and reviewer."""

from __future__ import annotations

import json
import re
from collections.abc import Callable

from .cost import CostTracker, Step
from .models import Inputs, Plan, Topic, slugify
from .providers import Provider

StepHook = Callable[[Step, str], None]  # (step, label) -> None
NOTE_MARK = "---REVIEW NOTE---"

TYPE_HINTS = {
    "guide": "an in-depth guide with clear H2 sections",
    "how-to": "a step-by-step how-to with numbered steps",
    "listicle": "a numbered list article with a short intro and one H2 per item",
}


class Agent:
    role = "agent"
    system = ""

    def __init__(self, provider: Provider, tracker: CostTracker, on_step: StepHook | None = None) -> None:
        self.provider = provider
        self.tracker = tracker
        self.on_step = on_step

    def _call(self, prompt: str, post: str, label: str) -> str:
        result = self.provider.complete(system=self.system, prompt=prompt, agent=label, post=post)
        step = self.tracker.record(self.role, post, result.tokens_in, result.tokens_out)
        if self.on_step:
            self.on_step(step, label)
        return result.text


class Planner(Agent):
    role = "planner"
    system = "You are an SEO content strategist. Reply with JSON only, no commentary."

    def run(self, inputs: Inputs) -> Plan:
        n_clusters = inputs.posts - 1
        prompt = (
            f"Site: {inputs.site}\n"
            f"Post type: {inputs.post_type}\n"
            f"Seed keywords: {', '.join(inputs.keywords) or 'none given'}\n"
            f"Competitor URLs (context only, not fetched): {', '.join(inputs.competitors) or 'none given'}\n\n"
            f"Plan one pillar page and {n_clusters} cluster posts that support it.\n"
            'Return {"topics": [{"role": "pillar"|"cluster", "title": str, "keyword": str, "summary": str}]}'
            f" with the pillar first and exactly {inputs.posts} topics. One distinct target keyword per topic."
        )
        raw = self._call(prompt, post="plan", label="plan")
        return build_plan(raw, inputs.posts)


def build_plan(raw: str, expected: int) -> Plan:
    """Parse the planner's JSON and wire up the internal links (done in code, not by the model)."""
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        raise ValueError("planner did not return JSON")
    items = json.loads(match.group(0))["topics"]
    if len(items) < expected:
        raise ValueError(f"planner returned {len(items)} topics, expected {expected}")
    topics = [
        Topic(
            slug=slugify(item.get("slug") or item["keyword"]),
            title=item["title"],
            keyword=item["keyword"],
            role="pillar" if i == 0 else "cluster",
            summary=item.get("summary", ""),
        )
        for i, item in enumerate(items[:expected])
    ]
    pillar, clusters = topics[0], topics[1:]
    pillar.links = [c.slug for c in clusters]
    for c in clusters:
        c.links = [pillar.slug]
    return Plan(topics)


class Writer(Agent):
    role = "writer"
    system = "You are a precise SEO writer. Write clean Markdown. Never invent statistics or quotes."

    def draft(self, inputs: Inputs, topic: Topic, plan: Plan) -> str:
        related = ", ".join(plan.by_slug(s).title for s in topic.links)
        prompt = (
            f"Write the first draft of a {topic.role} post for {inputs.site}.\n"
            f"Format: {TYPE_HINTS[inputs.post_type]}.\n"
            f"Title: {topic.title}\nTarget keyword: {topic.keyword}\nAngle: {topic.summary}\n"
            f"Related posts (do not link yet, a reviewer will mark spots): {related}\n"
            "Start with a single H1. Reply with the Markdown post only."
        )
        return self._call(prompt, post=topic.slug, label="write")

    def finish(self, topic: Topic, reviewed: str, plan: Plan, note: str) -> str:
        link_help = "\n".join(f"- {s}: [{plan.by_slug(s).title}]({plan.by_slug(s).filename})" for s in topic.links)
        prompt = (
            "Revise the post below. Resolve only these placeholders:\n"
            "- [[KEYWORD: x]]: work the keyword into the nearby prose naturally, then remove the placeholder.\n"
            "- [[LINK: internal -> slug]]: turn the nearest anchor phrase into a Markdown link to the file below.\n"
            "Leave every [[IMAGE: ...]] and [[LINK: external -> ...]] exactly as written, a human handles them.\n"
            f"Internal link targets:\n{link_help}\n\nReviewer note: {note}\n\n--- POST ---\n{reviewed}"
        )
        return self._call(prompt, post=topic.slug, label="rewrite")


class Reviewer(Agent):
    role = "reviewer"
    system = "You are a careful SEO editor. You never rewrite prose; you only insert placeholders."

    def review(self, topic: Topic, draft: str) -> tuple[str, str]:
        links = ", ".join(topic.links)
        prompt = (
            "Insert typed placeholders into the draft. Do not change any existing words.\n"
            f"- [[KEYWORD: {topic.keyword}]] where the target keyword should appear.\n"
            f"- [[LINK: internal -> slug]] after an anchor phrase, one per slug in: {links}.\n"
            "- [[LINK: external -> suggested source type]] where a citation helps.\n"
            "- [[IMAGE: alt text / brief]] on its own line where a picture helps.\n"
            f"Then write the line {NOTE_MARK} followed by a two-sentence review note.\n\n--- DRAFT ---\n{draft}"
        )
        return split_review(self._call(prompt, post=topic.slug, label="review"))


def split_review(raw: str) -> tuple[str, str]:
    body, _, note = raw.partition(NOTE_MARK)
    return body.strip(), note.strip()
