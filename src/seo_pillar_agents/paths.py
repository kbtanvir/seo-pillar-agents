"""Locate the repo-level data folders (``demo/`` and ``pricing.toml``)."""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def demo_dir() -> Path:
    return Path(os.environ.get("SEO_PILLAR_DEMO_DIR", REPO_ROOT / "demo"))


def pricing_file() -> Path:
    return Path(os.environ.get("SEO_PILLAR_PRICING", REPO_ROOT / "pricing.toml"))
