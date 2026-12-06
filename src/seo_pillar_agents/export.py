"""Write the export folder: posts, plan.json and run-report.md."""

from __future__ import annotations

import json
from pathlib import Path

from .cost import CostTracker, fmt_usd
from .models import Inputs, Plan, PostResult, site_dir_name


def export_dir(root: Path, site: str) -> Path:
    return root / site_dir_name(site)


def front_matter(result: PostResult, post_type: str, plan: Plan) -> str:
    topic = result.topic
    links = "\n".join(f"  - {plan.by_slug(s).filename}" for s in topic.links)
    title = topic.title.replace('"', '\\"')
    return f'---\ntitle: "{title}"\nkeyword: "{topic.keyword}"\ntype: {post_type}\nlinks:\n{links}\n---\n\n'


def cost_table_md(tracker: CostTracker) -> str:
    def rows(group: dict, label: str) -> list[str]:
        head = [f"| {label} | Tokens in | Tokens out | Cost |", "|---|---:|---:|---:|"]
        body = [f"| {k} | {i:,} | {o:,} | {fmt_usd(c)} |" for k, (i, o, c) in group.items()]
        return head + body + [""]

    total = f"**Total: {fmt_usd(tracker.total_usd)}** ({tracker.total_in:,} in / {tracker.total_out:,} out)"
    return "\n".join(rows(tracker.by_agent(), "Agent") + rows(tracker.by_post(), "Post") + [total])


def write_export(
    root: Path, inputs: Inputs, plan: Plan, results: list[PostResult], tracker: CostTracker
) -> Path:
    out = export_dir(root, inputs.site)
    out.mkdir(parents=True, exist_ok=True)
    for r in results:
        (out / r.topic.filename).write_text(
            front_matter(r, inputs.post_type, plan) + r.final.strip() + "\n", encoding="utf-8"
        )
    (out / "plan.json").write_text(json.dumps(plan.to_dict(), indent=2) + "\n", encoding="utf-8")
    (out / "run-report.md").write_text(_report(inputs, results, tracker), encoding="utf-8")
    return out


def _report(inputs: Inputs, results: list[PostResult], tracker: CostTracker) -> str:
    mode = "DEMO (no API calls)" if inputs.demo else "live run"
    lines = [f"# Run report: {inputs.site}", "", f"Mode: {mode}", "", "## Inputs", ""]
    for key, value in inputs.public_dict().items():
        if key == "demo":
            continue
        shown = ", ".join(value) if isinstance(value, list) else value
        lines.append(f"- **{key}:** {shown or 'none'}")
    lines += ["", "## Agent steps", "", "| # | Agent | Post | Tokens in | Tokens out | Cost |", "|--:|---|---|--:|--:|--:|"]
    for n, s in enumerate(tracker.steps, 1):
        lines.append(f"| {n} | {s.agent} | {s.post} | {s.tokens_in:,} | {s.tokens_out:,} | {fmt_usd(s.usd)} |")
    lines += ["", "## Review notes", ""]
    for r in results:
        lines.append(f"- **{r.topic.title}** ({r.topic.role}): {r.review_note or 'no note'}")
    lines += ["", "## Cost", "", cost_table_md(tracker), ""]
    lines.append(f"Prices as of {tracker.pricing.as_of}, from `pricing.toml`.")
    if not tracker.priced:
        lines.append(f"No price listed for `{tracker.provider}/{tracker.model}`, so costs show as $0.")
    return "\n".join(lines) + "\n"
