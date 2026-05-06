from __future__ import annotations

import json
from pathlib import Path

from crawler import Crawler
from indexer import InvertedIndex, Indexer


class SearchEngine:
    def __init__(self, data_dir: str | Path = "data") -> None:
        self.data_dir = Path(data_dir)
        self.index_file = self.data_dir / "index.json"
        self.indexer = Indexer()
        self.index: InvertedIndex = {}

    def build_index(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        crawler = Crawler()
        documents = crawler.crawl()
        self.index = self.indexer.build(documents)
        self.save_index()

    def load_index(self) -> bool:
        if not self.index_file.exists():
            print(f"Error: Index file '{self.index_file}' not found. Please run 'build' first.")
            return False

        try:
            with self.index_file.open("r", encoding="utf-8") as handle:
                raw_data = json.load(handle)
            self.index = self.indexer.from_serializable(raw_data)
            return True
        except (json.JSONDecodeError, OSError) as e:
            print(f"Error: Failed to load index from '{self.index_file}': {e}")
            return False

    def save_index(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        payload = self.indexer.to_serializable()
        with self.index_file.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)

    def print_term(self, term: str) -> None:
        normalized = self.indexer.normalize(term)
        pages = self.index.get(normalized)

        if not pages:
            print(f"No matches for '{term}'.")
            return

        print(f"{normalized}:")
        for url, stats in pages.items():
            print(f"- {url} (frequency: {stats.frequency}, positions: {stats.positions})")

    def find_query(self, query: str) -> list[str]:
        terms = [self.indexer.normalize(term) for term in query.split() if term]
        if not terms:
            return []

        matching_pages: set[str] | None = None
        for term in terms:
            pages = set(self.index.get(term, {}).keys())
            matching_pages = pages if matching_pages is None else matching_pages & pages

        return sorted(matching_pages) if matching_pages else []
