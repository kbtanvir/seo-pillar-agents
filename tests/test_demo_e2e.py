import json
import re

from seo_pillar_agents.cli import main

SITE_DIR = "brewlab-example"


def run_demo(export_root, capsys):
    code = main(["--demo", "--fast", "--out", str(export_root)])
    return code, capsys.readouterr().out


def test_demo_runs_end_to_end(export_root, capsys):
    code, out = run_demo(export_root, capsys)
    assert code == 0
    assert "DEMO (no API calls)" in out
    assert "Total cost: $" in out
    assert "Cost by agent" in out and "Cost by post" in out


def test_export_layout(export_root, capsys):
    run_demo(export_root, capsys)
    folder = export_root / SITE_DIR
    names = sorted(p.name for p in folder.iterdir())
    assert names.count("plan.json") == 1 and names.count("run-report.md") == 1
    assert len([n for n in names if n.startswith("pillar-")]) == 1
    assert len([n for n in names if n.startswith("cluster-")]) == 4


def test_posts_have_front_matter_and_resolved_links(export_root, capsys):
    run_demo(export_root, capsys)
    folder = export_root / SITE_DIR
    plan = json.loads((folder / "plan.json").read_text())
    pillar = next(t for t in plan["topics"] if t["role"] == "pillar")
    for path in folder.glob("*-*.md"):
        if path.name == "run-report.md":
            continue
        text = path.read_text()
        assert text.startswith("---\ntitle:") and "\nkeyword:" in text and "\ntype: guide" in text
        assert "\nlinks:\n" in text
        assert "[[" not in text, f"raw placeholder left in {path.name}"
        for target in re.findall(r"\]\(([^)]+\.md)\)", text):
            assert (folder / target).exists(), f"{path.name} links to missing {target}"
    # every cluster links to the pillar, the pillar links to every cluster
    for path in folder.glob("cluster-*.md"):
        assert f"pillar-{pillar['slug']}.md" in path.read_text()
    pillar_text = (folder / f"pillar-{pillar['slug']}.md").read_text()
    for path in folder.glob("cluster-*.md"):
        assert path.name in pillar_text


def test_image_and_external_placeholders_become_todos(export_root, capsys):
    run_demo(export_root, capsys)
    text = "".join(p.read_text() for p in (export_root / SITE_DIR).glob("*-*.md"))
    assert "TODO (image)" in text and "TODO external link" in text


def test_run_report_contents(export_root, capsys):
    _, out = run_demo(export_root, capsys)
    report = (export_root / SITE_DIR / "run-report.md").read_text()
    for heading in ("## Inputs", "## Agent steps", "## Review notes", "## Cost"):
        assert heading in report
    assert "DEMO (no API calls)" in report
    total = re.search(r"Total cost: (\$[\d.,]+)", out).group(1)
    assert f"**Total: {total}**" in report
    assert "api_key" not in report.lower()


def test_demo_makes_fifteen_plus_one_agent_calls(export_root, capsys):
    run_demo(export_root, capsys)
    report = (export_root / SITE_DIR / "run-report.md").read_text()
    rows = re.findall(r"^\| \d+ \| (\w+) \|", report, flags=re.M)
    assert rows[0] == "planner" and len(rows) == 1 + 5 * 3
    assert rows[1:4] == ["writer", "reviewer", "writer"]


def test_api_key_never_reaches_output_or_disk(export_root, capsys, monkeypatch):
    secret = "sk-test-SENTINEL-1234567890"
    monkeypatch.setenv("ANTHROPIC_API_KEY", secret)
    _, out = run_demo(export_root, capsys)
    assert secret not in out
    for path in export_root.rglob("*"):
        if path.is_file():
            assert secret not in path.read_text()


def test_demo_honours_site_and_provider_flags(export_root, capsys):
    code = main(["--demo", "--fast", "--out", str(export_root), "--site", "https://shop.example/",
                 "--provider", "deepseek", "--model", "deepseek-chat"])
    out = capsys.readouterr().out
    assert code == 0 and "deepseek/deepseek-chat" in out and "DEMO (no API calls)" in out
    assert (export_root / "shop-example" / "plan.json").exists()
