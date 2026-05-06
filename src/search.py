from __future__ import annotations

import json
from pathlib import Path

from crawler import Crawler
from indexer import InvertedIndex, Indexer


class SearchEngine:
    """
    High-level orchestrator for crawling, indexing, and searching operations.

    Wraps the Crawler and Indexer classes to provide a unified API suitable
    for use by the CLI shell. Manages reading and writing index data to disk.

    Attributes:
        data_dir: The filesystem directory where the index data is stored.
        index_file: The specific Path object pointing to the JSON index database.
        indexer: The underlying Indexer instance.
        index: The in-memory InvertedIndex mapping.
    """
    def __init__(self, data_dir: str | Path = "data") -> None:
        """
        Initializes the SearchEngine.

        Args:
            data_dir: The directory path where data files will be persisted.
                Defaults to 'data'.
        """
        self.data_dir = Path(data_dir)
        self.index_file = self.data_dir / "index.json"
        self.indexer = Indexer()
        self.index: InvertedIndex = {}

    def build_index(self) -> None:
        """
        Executes a fresh crawl and reconstructs the index from scratch.
        
        Saves the resulting index out to disk automatically upon completion.
        """
        self.data_dir.mkdir(parents=True, exist_ok=True)
        crawler = Crawler()
        documents = crawler.crawl()
        self.index = self.indexer.build(documents)
        self.save_index()

    def load_index(self) -> bool:
        """
        Loads the inverted index from the JSON file on disk into memory.

        Returns:
            True if the index was loaded successfully, False if the file was
            missing or corrupted.
        """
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
        """Saves the current in-memory index to the JSON file on disk."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        payload = self.indexer.to_serializable()
        with self.index_file.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)

    def print_term(self, term: str) -> None:
        """
        Prints the indexing statistics for a single term to the console.

        Args:
            term: The search term to look up (will be normalized automatically).
        """
        normalized = self.indexer.normalize(term)
        pages = self.index.get(normalized)

        if not pages:
            print(f"No matches for '{term}'.")
            return

        print(f"{normalized}:")
        for url, stats in pages.items():
            print(f"- {url} (frequency: {stats.frequency}, positions: {stats.positions})")

    def find_query(self, query: str) -> list[str]:
        """
        Executes a multi-term search query against the index.

        Uses boolean AND logic—pages must contain all of the normalized terms
        in the query string to be returned.

        Args:
            query: A string containing one or more words.

        Returns:
            A sorted list of absolute URLs matching the search query.
        """
        terms = [self.indexer.normalize(term) for term in query.split() if term]
        if not terms:
            return []

        matching_pages: set[str] | None = None
        for term in terms:
            pages = set(self.index.get(term, {}).keys())
            matching_pages = pages if matching_pages is None else matching_pages & pages

        return sorted(matching_pages) if matching_pages else []
