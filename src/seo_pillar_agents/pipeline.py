"""Plan, then write -> review -> rewrite for each post."""

from __future__ import annotations

from pathlib import Path

from . import placeholders
from .agents import Planner, Reviewer, Writer
from .cost import CostTracker
from .export import write_export
from .models import Inputs, Plan, PostResult
from .providers import Provider
from .ui import UI


def run_pipeline(inputs: Inputs, provider: Provider, tracker: CostTracker, out_root: Path, ui: UI) -> tuple[Path, Plan, list[PostResult]]:
    hook = ui.step
    planner = Planner(provider, tracker, hook)
    writer = Writer(provider, tracker, hook)
    reviewer = Reviewer(provider, tracker, hook)

    ui.console.print("\n[bold]Planning[/]")
    with ui.working("planner is outlining the content cluster"):
        plan = planner.run(inputs)
    ui.plan(plan)

    results: list[PostResult] = []
    for n, topic in enumerate(plan.topics, 1):
        ui.post_header(n, len(plan.topics), f"{topic.title} [dim]({topic.role})[/]")
        with ui.working(f"writer drafting {topic.slug}"):
            draft = writer.draft(inputs, topic, plan)
        with ui.working(f"reviewer marking {topic.slug}"):
            reviewed, note = reviewer.review(topic, draft)
        counts = placeholders.count_by_kind(reviewed)
        with ui.working(f"writer resolving {topic.slug}"):
            rewritten = writer.finish(topic, reviewed, plan, note)
        final = placeholders.finalize(rewritten, plan.targets())
        results.append(PostResult(topic, draft, reviewed, note, final, counts))

    out = write_export(out_root, inputs, plan, results, tracker)
    ui.console.print()
    ui.cost_table(tracker)
    ui.done(out)
    return out, plan, results
