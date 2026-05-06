"""Search logic for querying the inverted index."""

from __future__ import annotations

from dataclasses import dataclass

from .indexer import InvertedIndex, tokenize


@dataclass(frozen=True)
class SearchResult:
    """A ranked page result returned by a query."""

    url: str
    title: str
    score: int
    matched_terms: list[str]


def find_pages(index: InvertedIndex, query: str) -> list[SearchResult]:
    """Return pages containing every term in the query.

    Results are ranked by the combined frequency of the query terms, then by
    URL to keep output deterministic.
    """

    terms = tokenize(query)
    if not terms:
        return []

    unique_terms = list(dict.fromkeys(terms))
    posting_sets: list[set[str]] = []
    for term in unique_terms:
        postings = index.terms.get(term)
        if not postings:
            return []
        posting_sets.append(set(postings))

    matching_urls = set.intersection(*posting_sets)
    results: list[SearchResult] = []
    for url in matching_urls:
        score = sum(index.terms[term][url]["frequency"] for term in unique_terms)
        page_info = index.pages.get(url, {"title": url})
        results.append(
            SearchResult(
                url=url,
                title=page_info.get("title", url),
                score=score,
                matched_terms=unique_terms,
            )
        )

    return sorted(results, key=lambda result: (-result.score, result.url))
