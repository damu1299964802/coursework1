from pathlib import Path

from src.crawler import Page
from src.indexer import InvertedIndex, build_index, tokenize


def test_tokenize_is_case_insensitive_and_ignores_punctuation():
    assert tokenize("Good, good! FRIENDS.") == ["good", "good", "friends"]


def test_index_stores_frequency_and_positions():
    page = Page(url="https://example.test/", title="Example", text="Good friends are good")

    index = build_index([page])

    postings = index.print_term("GOOD")
    assert postings["https://example.test/"]["frequency"] == 2
    assert postings["https://example.test/"]["positions"] == [0, 3]
    assert index.pages["https://example.test/"]["word_count"] == 4


def test_index_can_be_saved_and_loaded(tmp_path: Path):
    index = build_index([Page(url="u", title="T", text="alpha beta alpha")])
    path = tmp_path / "index.json"

    index.save(path)
    loaded = InvertedIndex.load(path)

    assert loaded.print_term("alpha")["u"]["frequency"] == 2
    assert loaded.pages["u"]["title"] == "T"
