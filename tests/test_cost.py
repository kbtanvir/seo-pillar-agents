import pytest

from seo_pillar_agents.cost import CostTracker, Pricing, fmt_usd


def test_cost_math(pricing):
    # claude-sonnet-5-5 in pricing.toml: $3 in / $15 out per 1M tokens
    assert pricing.cost("anthropic", "claude-sonnet-5-5", 1_000_000, 0) == pytest.approx(3.0)
    assert pricing.cost("anthropic", "claude-sonnet-5-5", 1000, 2000) == pytest.approx(0.033)


def test_ollama_is_free(pricing):
    assert pricing.cost("ollama", "any-local-model", 5_000_000, 5_000_000) == 0.0


def test_unpriced_model_is_zero_and_flagged(pricing):
    t = CostTracker(pricing, "openai", "model-nobody-priced")
    t.record("writer", "a", 100, 100)
    assert t.total_usd == 0.0 and not t.priced


def test_grouping_and_totals(tracker):
    tracker.record("writer", "a", 1000, 1000)
    tracker.record("reviewer", "a", 2000, 500)
    tracker.record("writer", "b", 1000, 1000)
    assert tracker.by_agent()["writer"][:2] == (2000, 2000)
    assert tracker.by_post()["a"][:2] == (3000, 1500)
    assert tracker.total_in == 4000 and tracker.total_out == 2500
    assert tracker.total_usd == pytest.approx(sum(s.usd for s in tracker.steps))
    assert sum(v[2] for v in tracker.by_post().values()) == pytest.approx(tracker.total_usd)


def test_pricing_file_has_date(pricing):
    assert pricing.as_of != "unknown"


def test_fmt_usd():
    assert fmt_usd(0.5) == "$0.5000"
    assert fmt_usd(12.345) == "$12.35"


def test_custom_pricing_table():
    p = Pricing({"openai": {"m": {"input": 1.0, "output": 2.0}}})
    assert p.cost("openai", "m", 1_000_000, 1_000_000) == pytest.approx(3.0)


def test_zero_cost_shows_two_decimals():
    assert fmt_usd(0.0) == "$0.00"
