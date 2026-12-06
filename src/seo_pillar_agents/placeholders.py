"""Typed placeholders the reviewer inserts and the second writer pass resolves.

    [[KEYWORD: pour over coffee ratio]]
    [[LINK: internal -> pillar-slug]]
    [[LINK: external -> a roasting association guide]]
    [[IMAGE: alt text / brief]]

Keyword and internal-link placeholders are resolved into prose and Markdown links.
Image and external-link placeholders stay as visible TODO markers for a human.
``finalize`` is the deterministic safety net run after the model's second pass, so the
export never contains a raw placeholder, whatever the model did.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

PATTERN = re.compile(r"\[\[(KEYWORD|LINK|IMAGE):\s*(.*?)\s*\]\]", re.DOTALL)
ARROW = re.compile(r"\s*(?:→|->)\s*")


@dataclass(frozen=True)
class Placeholder:
    kind: str  # keyword | internal | external | image
    value: str  # keyword, slug, source type, or image brief
    raw: str


def _parse(match: re.Match) -> Placeholder:
    tag, body = match.group(1), match.group(2)
    if tag == "LINK":
        parts = ARROW.split(body, maxsplit=1)
        scope = parts[0].strip().lower()
        if len(parts) == 2 and scope in ("internal", "external"):
            return Placeholder(scope, parts[1].strip(), match.group(0))
        return Placeholder("external", body, match.group(0))
    return Placeholder(tag.lower(), body, match.group(0))


def find(text: str) -> list[Placeholder]:
    return [_parse(m) for m in PATTERN.finditer(text)]


def count_by_kind(text: str) -> dict[str, int]:
    counts = {"keyword": 0, "internal": 0, "external": 0, "image": 0}
    for ph in find(text):
        counts[ph.kind] += 1
    return counts


def _alone_on_line(text: str, start: int, end: int) -> bool:
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    line_end = len(text) if line_end == -1 else line_end
    return not text[line_start:start].strip() and not text[end:line_end].strip()


def finalize(text: str, targets: dict[str, tuple[str, str]]) -> str:
    """Resolve every placeholder left in ``text``.

    ``targets`` maps a post slug to ``(filename, title)`` for internal links.
    """
    out: list[str] = []
    pos = 0
    for m in PATTERN.finditer(text):
        ph = _parse(m)
        out.append(text[pos : m.start()])
        pos = m.end()
        if ph.kind == "keyword":
            out.append(f"<!-- keyword: {ph.value} -->")
        elif ph.kind == "internal" and ph.value in targets:
            filename, title = targets[ph.value]
            out.append(f"[{title}]({filename})")
        else:
            label = "image" if ph.kind == "image" else f"{ph.kind} link"
            if _alone_on_line(text, m.start(), m.end()):
                out.append(f"> **TODO ({label}):** {ph.value}")
            else:
                out.append(f"**[TODO {label}: {ph.value}]**")
    out.append(text[pos:])
    result = "".join(out)
    return re.sub(r"[ \t]+([.,;:])", r"\1", re.sub(r"[ \t]{2,}", " ", result))
