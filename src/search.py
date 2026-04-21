from __future__ import annotations

from pathlib import Path

from src.indexer import InvertedIndex, Indexer


class SearchEngine:
    def __init__(self, data_dir: str | Path = "data") -> None:
        self.data_dir = Path(data_dir)
        self.indexer = Indexer()
        self.index: InvertedIndex = {}

    def build_index(self) -> None:
        raise NotImplementedError

    def load_index(self) -> None:
        raise NotImplementedError

    def save_index(self) -> None:
        raise NotImplementedError

    def print_term(self, term: str) -> None:
        raise NotImplementedError

    def find_query(self, query: str) -> list[str]:
        raise NotImplementedError
