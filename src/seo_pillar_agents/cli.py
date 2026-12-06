"""Command line entry point: every prompt can also be passed as a flag."""

from __future__ import annotations

import argparse
import getpass
import os
import re
import sys
from pathlib import Path

from rich.prompt import IntPrompt, Prompt

from . import __version__, paths
from .cost import CostTracker, Pricing
from .models import POST_TYPES, Inputs
from .pipeline import run_pipeline
from .providers import DEFAULT_MODELS, KEY_ENV_VARS, PROVIDERS, ProviderError, make_provider
from .providers.demo import DemoProvider, load_inputs
from .ui import UI

MAX_POSTS = 12


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="seo-pillar-agents",
        description="Plan and write one SEO pillar post plus cluster posts with three cooperating agents.",
        epilog="API keys are read from ANTHROPIC_API_KEY / OPENAI_API_KEY, or prompted with hidden input.",
    )
    p.add_argument("--demo", action="store_true", help="same prompts, but runs on canned data: no key, no network")
    p.add_argument("--site", help="site domain, e.g. brewlab.example")
    p.add_argument("--provider", choices=PROVIDERS)
    p.add_argument("--model", help="model name (default depends on provider)")
    p.add_argument("--posts", type=int, help="total posts: 1 pillar + N-1 clusters (default 5)")
    p.add_argument("--type", dest="post_type", choices=POST_TYPES, help="post type (default guide)")
    p.add_argument("--competitors", help="competitor URLs, comma separated (context only, never fetched)")
    p.add_argument("--keywords", help="seed keywords, comma separated")
    p.add_argument("--out", default="export", type=Path, help="export root folder (default ./export)")
    p.add_argument("--fast", action="store_true", help="demo only: skip the simulated latency")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def split_list(value: str | None) -> list[str]:
    return [part.strip() for part in re.split(r"[,\n]", value or "") if part.strip()]


def gather_inputs(args: argparse.Namespace, ui: UI, demo: dict | None = None) -> tuple[Inputs, str | None]:
    """Fill every input from flags, then prompts. Returns the inputs and the API key (kept apart).

    In demo mode the same prompts run (minus the key, which is not needed), with the demo
    site and keywords as defaults. The post count and type are fixed by the canned data.
    """
    interactive = sys.stdin.isatty()

    def ask(value, prompt, default=None, **kw):
        if value is not None:
            return value
        if not interactive:
            if default is None:
                raise SystemExit(f"error: --{prompt.split()[0].lower()} is required when not run in a terminal")
            return default
        return Prompt.ask(prompt, console=ui.console, default=default, **kw)

    site = ask(args.site, "site (e.g. brewlab.example)", demo["site"] if demo else None)
    provider = ask(args.provider, "provider", "anthropic", choices=list(PROVIDERS))

    api_key = None
    if provider != "ollama" and not demo:
        env = KEY_ENV_VARS[provider]
        api_key = os.environ.get(env)
        if not api_key:
            if not interactive:
                raise SystemExit(f"error: set {env} (no terminal to prompt on)")
            api_key = getpass.getpass(f"{provider} API key (hidden, never stored): ")

    model = ask(args.model, "model", DEFAULT_MODELS[provider])
    if demo:
        posts, post_type = demo["posts"], demo["post_type"]
        d_comp, d_kw = ", ".join(demo["competitors"]), ", ".join(demo["keywords"])
        competitors = split_list(ask(args.competitors, "competitor URLs (comma separated, optional)", d_comp))
        keywords = split_list(ask(args.keywords, "seed keywords (comma separated)", d_kw))
        return Inputs(site, provider, model, posts, post_type, competitors, keywords, demo=True), None
    posts = args.posts
    if posts is None:
        posts = IntPrompt.ask("number of posts (1 pillar + clusters)", console=ui.console, default=5) if interactive else 5
    if not 2 <= posts <= MAX_POSTS:
        raise SystemExit(f"error: --posts must be between 2 and {MAX_POSTS}")
    post_type = ask(args.post_type, "post type", "guide", choices=list(POST_TYPES))
    competitors = split_list(ask(args.competitors, "competitor URLs (comma separated, optional)", ""))
    keywords = split_list(ask(args.keywords, "seed keywords (comma separated)", ""))
    return Inputs(site, provider, model, posts, post_type, competitors, keywords), api_key


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    ui = UI()
    pricing = Pricing.load(paths.pricing_file())

    if args.demo:
        demo_dir = paths.demo_dir()
        data = load_inputs(demo_dir)
        inputs, _ = gather_inputs(args, ui, data)
        provider = DemoProvider(demo_dir, delay=0.0 if args.fast else 0.6)
    else:
        inputs, api_key = gather_inputs(args, ui)
        try:
            provider = make_provider(inputs.provider, inputs.model, api_key)
        except ProviderError as exc:
            ui.error(str(exc))
            return 1

    tracker = CostTracker(pricing, inputs.provider, inputs.model)
    ui.banner(inputs)
    try:
        run_pipeline(inputs, provider, tracker, args.out, ui)
    except (ProviderError, ValueError, KeyError) as exc:
        ui.error(str(exc))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
