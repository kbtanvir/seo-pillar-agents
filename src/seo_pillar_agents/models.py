from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

POST_TYPES = ("guide", "how-to", "listicle")


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def site_dir_name(site: str) -> str:
    """``brewlab.example`` -> ``brewlab-example``."""
    return slugify(site.replace("https://", "").replace("http://", "").rstrip("/"))


@dataclass
class Inputs:
    site: str
    provider: str
    model: str
    posts: int = 5
    post_type: str = "guide"
    competitors: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    demo: bool = False

    def public_dict(self) -> dict:
        """Everything except secrets (the API key is never stored on this object)."""
        return asdict(self)


@dataclass
class Topic:
    slug: str
    title: str
    keyword: str
    role: str  # pillar | cluster
    summary: str
    links: list[str] = field(default_factory=list)  # slugs of posts this one links to

    @property
    def filename(self) -> str:
        return f"{self.role}-{self.slug}.md"


@dataclass
class Plan:
    topics: list[Topic]

    @property
    def pillar(self) -> Topic:
        return next(t for t in self.topics if t.role == "pillar")

    def by_slug(self, slug: str) -> Topic:
        return next(t for t in self.topics if t.slug == slug)

    def targets(self) -> dict[str, tuple[str, str]]:
        return {t.slug: (t.filename, t.title) for t in self.topics}

    def to_dict(self) -> dict:
        return {"topics": [asdict(t) for t in self.topics]}


@dataclass
class PostResult:
    topic: Topic
    draft: str
    reviewed: str
    review_note: str
    final: str
    placeholders: dict[str, int]
