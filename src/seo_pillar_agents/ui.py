"""Terminal output. Everything printed goes through here."""

from __future__ import annotations

from contextlib import contextmanager

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .cost import CostTracker, Step, fmt_usd
from .models import Inputs, Plan


class UI:
    def __init__(self, console: Console | None = None) -> None:
        self.console = console or Console()

    def banner(self, inputs: Inputs) -> None:
        mode = "[bold black on yellow] DEMO (no API calls) [/]" if inputs.demo else "[bold green] LIVE [/]"
        body = (
            f"{mode}\n[bold]{inputs.site}[/]  ·  {inputs.provider}/{inputs.model}\n"
            f"{inputs.posts} posts (1 pillar + {inputs.posts - 1} clusters)  ·  type: {inputs.post_type}"
        )
        self.console.print(Panel(body, title="seo-pillar-agents", border_style="cyan"))

    @contextmanager
    def working(self, message: str):
        with self.console.status(f"[cyan]{message}[/]", spinner="dots"):
            yield

    def step(self, step: Step, label: str) -> None:
        self.console.print(
            f"  [green]✓[/] [bold]{step.agent:<8}[/] {label:<8} [dim]{step.post:<28}[/] "
            f"{step.tokens_in:>6,} in {step.tokens_out:>6,} out  [yellow]{fmt_usd(step.usd)}[/]"
        )

    def plan(self, plan: Plan) -> None:
        table = Table(title="Content plan", header_style="bold")
        table.add_column("Role")
        table.add_column("Title")
        table.add_column("Keyword", style="cyan")
        table.add_column("Links to", style="dim")
        for t in plan.topics:
            table.add_row(t.role, t.title, t.keyword, f"{len(t.links)} post(s)")
        self.console.print(table)

    def post_header(self, index: int, total: int, title: str) -> None:
        self.console.print(f"\n[bold]Post {index}/{total}[/] {title}")

    def cost_table(self, tracker: CostTracker) -> None:
        for label, group in (("agent", tracker.by_agent()), ("post", tracker.by_post())):
            table = Table(title=f"Cost by {label}", header_style="bold", title_justify="left")
            table.add_column(label.capitalize())
            table.add_column("Tokens in", justify="right")
            table.add_column("Tokens out", justify="right")
            table.add_column("Cost", justify="right", style="yellow")
            for name, (tin, tout, usd) in group.items():
                table.add_row(name, f"{tin:,}", f"{tout:,}", fmt_usd(usd))
            table.add_section()
            table.add_row("[bold]total[/]", f"{sum(g[0] for g in group.values()):,}",
                          f"{sum(g[1] for g in group.values()):,}", f"[bold]{fmt_usd(tracker.total_usd)}[/]")
            self.console.print(table)
        note = f"prices as of {tracker.pricing.as_of} (pricing.toml)"
        if not tracker.priced:
            note = f"[red]no price listed for {tracker.provider}/{tracker.model}, showing $0[/]"
        self.console.print(f"[bold]Total cost: {fmt_usd(tracker.total_usd)}[/]  [dim]{note}[/]")

    def done(self, path) -> None:
        self.console.print(f"\n[bold green]Done.[/] Exported to [underline]{path}[/]")

    def error(self, message: str) -> None:
        self.console.print(f"[bold red]error:[/] {message}")
