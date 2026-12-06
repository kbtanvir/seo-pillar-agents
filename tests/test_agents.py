import json

import pytest

from seo_pillar_agents.agents import NOTE_MARK, build_plan, split_review


def _raw(n):
    topics = [{"title": f"T{i}", "keyword": f"kw {i}", "summary": "s"} for i in range(n)]
    return "Here you go:\n" + json.dumps({"topics": topics})


def test_plan_links_cluster_to_pillar_and_pillar_to_clusters():
    plan = build_plan(_raw(5), 5)
    assert plan.pillar.role == "pillar" and len(plan.topics) == 5
    clusters = [t for t in plan.topics if t.role == "cluster"]
    assert len(clusters) == 4
    assert plan.pillar.links == [c.slug for c in clusters]
    assert all(c.links == [plan.pillar.slug] for c in clusters)


def test_plan_truncates_extra_topics():
    assert len(build_plan(_raw(8), 5).topics) == 5


def test_plan_rejects_too_few_topics_and_non_json():
    with pytest.raises(ValueError):
        build_plan(_raw(2), 5)
    with pytest.raises(ValueError):
        build_plan("no json here", 5)


def test_split_review():
    body, note = split_review(f"# Post\n\ntext\n\n{NOTE_MARK}\nLooks fine.")
    assert body.endswith("text") and note == "Looks fine."
    assert split_review("only text") == ("only text", "")
