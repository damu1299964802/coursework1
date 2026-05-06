from src.crawler import Page
from src.indexer import build_index
from src.search import find_pages


def test_find_returns_pages_containing_all_query_terms_ranked_by_frequency():
    index = build_index(
        [
            Page(url="https://example.test/one", title="One", text="good friends good"),
            Page(url="https://example.test/two", title="Two", text="good friends"),
            Page(url="https://example.test/three", title="Three", text="good only"),
        ]
    )

    results = find_pages(index, "good friends")

    assert [result.url for result in results] == [
        "https://example.test/one",
        "https://example.test/two",
    ]
    assert results[0].score == 3


def test_find_handles_empty_and_missing_queries():
    index = build_index([Page(url="u", title="T", text="known word")])

    assert find_pages(index, "") == []
    assert find_pages(index, "missing") == []
