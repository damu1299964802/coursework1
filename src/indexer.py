"""Build and persist an inverted index for crawled pages."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from .crawler import Page


TOKEN_RE = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)?", re.IGNORECASE)
DEFAULT_INDEX_PATH = Path(__file__).resolve().parent.parent / "data" / "index.json"


def tokenize(text: str) -> list[str]:
    """Return lowercase word tokens, making search case-insensitive."""

    return [match.group(0).lower() for match in TOKEN_RE.finditer(text)]


class InvertedIndex:
    """Inverted index storing per-page frequency and word positions."""

    def __init__(self) -> None:
        self.terms: dict[str, dict[str, dict[str, Any]]] = {}
        self.pages: dict[str, dict[str, Any]] = {}

    def add_page(self, page: Page) -> None:
        tokens = tokenize(page.text)
        self.pages[page.url] = {
            "title": page.title,
            "url": page.url,
            "word_count": len(tokens),
        }

        positions_by_term: dict[str, list[int]] = defaultdict(list)
        for position, token in enumerate(tokens):
            positions_by_term[token].append(position)

        for term, positions in positions_by_term.items():
            postings = self.terms.setdefault(term, {})
            postings[page.url] = {
                "frequency": len(positions),
                "positions": positions,
            }

    def print_term(self, word: str) -> dict[str, dict[str, Any]]:
        """Return postings for a single word."""

        tokens = tokenize(word)
        if not tokens:
            return {}
        return self.terms.get(tokens[0], {})

    def to_dict(self) -> dict[str, Any]:
        return {"pages": self.pages, "terms": self.terms}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "InvertedIndex":
        index = cls()
        index.pages = data.get("pages", {})
        index.terms = data.get("terms", {})
        return index

    def save(self, path: Path = DEFAULT_INDEX_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, sort_keys=True), encoding="utf-8")

    @classmethod
    def load(cls, path: Path = DEFAULT_INDEX_PATH) -> "InvertedIndex":
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls.from_dict(data)


def build_index(pages: list[Page]) -> InvertedIndex:
    index = InvertedIndex()
    for page in pages:
        index.add_page(page)
    return index
