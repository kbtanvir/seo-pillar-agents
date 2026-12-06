from pathlib import Path

import pytest

from seo_pillar_agents import paths
from seo_pillar_agents.cost import CostTracker, Pricing


@pytest.fixture
def pricing() -> Pricing:
    return Pricing.load(paths.pricing_file())


@pytest.fixture
def tracker(pricing) -> CostTracker:
    return CostTracker(pricing, "anthropic", "claude-sonnet-5-5")


@pytest.fixture
def export_root(tmp_path: Path) -> Path:
    return tmp_path / "export"
