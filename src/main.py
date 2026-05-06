"""Command-line shell for the coursework search engine."""

from __future__ import annotations

import argparse
import json
import shlex
from pathlib import Path

from .crawler import Crawler, DEFAULT_BASE_URL, DEFAULT_POLITENESS_SECONDS
from .indexer import DEFAULT_INDEX_PATH, InvertedIndex, build_index
from .search import find_pages


class SearchShell:
    """Small command shell supporting build, load, print and find."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        index_path: Path = DEFAULT_INDEX_PATH,
        politeness_seconds: float = DEFAULT_POLITENESS_SECONDS,
    ) -> None:
        self.base_url = base_url
        self.index_path = index_path
        self.politeness_seconds = politeness_seconds
        self.index: InvertedIndex | None = None

    def execute(self, raw_command: str) -> bool:
        """Execute one command. Return False when the shell should exit."""

        try:
            parts = shlex.split(raw_command)
        except ValueError as exc:
            print(f"Invalid command: {exc}")
            return True

        if not parts:
            print("Please enter a command: build, load, print <word>, find <query>, or exit.")
            return True

        command, args = parts[0].lower(), parts[1:]
        if command in {"exit", "quit"}:
            return False
        if command == "build":
            self.build()
        elif command == "load":
            self.load()
        elif command == "print":
            self.print_word(args)
        elif command == "find":
            self.find(args)
        else:
            print(f"Unknown command: {command}")
        return True

    def build(self) -> None:
        crawler = Crawler(self.base_url, politeness_seconds=self.politeness_seconds)
        pages = crawler.crawl()
        self.index = build_index(pages)
        self.index.save(self.index_path)
        print(f"Built index for {len(pages)} pages and saved it to {self.index_path}.")

    def load(self) -> None:
        if not self.index_path.exists():
            print(f"No index file found at {self.index_path}. Run build first.")
            return
        self.index = InvertedIndex.load(self.index_path)
        print(f"Loaded index with {len(self.index.terms)} terms from {self.index_path}.")

    def print_word(self, args: list[str]) -> None:
        if len(args) != 1:
            print("Usage: print <word>")
            return
        index = self._require_index()
        if index is None:
            return

        postings = index.print_term(args[0])
        if not postings:
            print(f"No index entries found for '{args[0]}'.")
            return
        print(json.dumps(postings, indent=2, sort_keys=True))

    def find(self, args: list[str]) -> None:
        if not args:
            print("Usage: find <query terms>")
            return
        index = self._require_index()
        if index is None:
            return

        query = " ".join(args)
        results = find_pages(index, query)
        if not results:
            print(f"No pages found for '{query}'.")
            return

        for rank, result in enumerate(results, start=1):
            print(f"{rank}. {result.url} (score: {result.score})")

    def _require_index(self) -> InvertedIndex | None:
        if self.index is None:
            if not self.index_path.exists():
                print("No index loaded. Run load or build first.")
                return None
            self.index = InvertedIndex.load(self.index_path)
        return self.index


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="XJCO3011 search engine tool")
    parser.add_argument("command", nargs="*", help="Optional single command to run, e.g. build or find good friends")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="Website to crawl")
    parser.add_argument("--index-path", type=Path, default=DEFAULT_INDEX_PATH, help="Path to the saved index file")
    parser.add_argument(
        "--politeness-seconds",
        type=float,
        default=DEFAULT_POLITENESS_SECONDS,
        help="Delay between successive HTTP requests",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    shell = SearchShell(args.base_url, args.index_path, args.politeness_seconds)

    if args.command:
        shell.execute(" ".join(args.command))
        return

    print("Search Engine Tool. Commands: build, load, print <word>, find <query>, exit.")
    while True:
        try:
            raw_command = input("> ")
        except EOFError:
            break
        if not shell.execute(raw_command):
            break


if __name__ == "__main__":
    main()
