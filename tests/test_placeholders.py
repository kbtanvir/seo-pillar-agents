from seo_pillar_agents import placeholders as ph

TARGETS = {"pillar-slug": ("pillar-pillar-slug.md", "The Pillar")}


def test_find_all_kinds():
    text = (
        "A [[KEYWORD: pour over]] b [[LINK: internal → pillar-slug]] "
        "c [[LINK: external -> a roasting guide]]\n[[IMAGE: a cup / alt]]"
    )
    kinds = [(p.kind, p.value) for p in ph.find(text)]
    assert kinds == [
        ("keyword", "pour over"),
        ("internal", "pillar-slug"),
        ("external", "a roasting guide"),
        ("image", "a cup / alt"),
    ]
    assert ph.count_by_kind(text) == {"keyword": 1, "internal": 1, "external": 1, "image": 1}


def test_internal_link_becomes_markdown_link():
    out = ph.finalize("See [[LINK: internal → pillar-slug]].", TARGETS)
    assert out == "See [The Pillar](pillar-pillar-slug.md)."


def test_unknown_internal_slug_becomes_todo_not_a_broken_link():
    out = ph.finalize("See [[LINK: internal → nope]].", TARGETS)
    assert "TODO" in out and "](" not in out


def test_image_and_external_stay_as_todo_markers():
    out = ph.finalize("Text [[LINK: external → a source]] end.\n\n[[IMAGE: a cup]]\n", TARGETS)
    assert "**[TODO external link: a source]**" in out
    assert "> **TODO (image):** a cup" in out


def test_leftover_keyword_is_hidden_in_a_comment():
    out = ph.finalize("Brew well. [[KEYWORD: pour over]]", TARGETS)
    assert "[[" not in out and "<!-- keyword: pour over -->" in out


def test_no_raw_placeholder_survives_finalize():
    text = "[[KEYWORD: a]] [[LINK: internal → pillar-slug]] [[LINK: external → x]]\n[[IMAGE: y]]"
    assert "[[" not in ph.finalize(text, TARGETS)


def test_text_without_placeholders_is_untouched():
    assert ph.finalize("Plain text.\n", TARGETS) == "Plain text.\n"
