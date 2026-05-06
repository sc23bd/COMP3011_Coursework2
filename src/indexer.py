from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class PageDocument:
    url: str
    title: str | None = None
    content: str = ""
    tokens: list[str] = field(default_factory=list)


@dataclass(slots=True)
class TermStats:
    frequency: int = 0
    positions: list[int] = field(default_factory=list)


InvertedIndex = dict[str, dict[str, TermStats]]


class Indexer:
    def __init__(self) -> None:
        self.index: InvertedIndex = {}

    def add_document(self, document: PageDocument) -> None:
        tokens = document.tokens or self.tokenize(document.content)

        for position, token in enumerate(tokens):
            term = self.normalize(token)
            if not term:
                continue

            self.index.setdefault(term, {})
            stats = self.index[term].setdefault(document.url, TermStats())
            stats.frequency += 1
            stats.positions.append(position)

    def build(self, documents: list[PageDocument]) -> InvertedIndex:
        self.index = {}
        for document in documents:
            self.add_document(document)
        return self.index

    def tokenize(self, text: str) -> list[str]:
        return [token for token in re.split(r"\W+", text) if token]

    def normalize(self, token: str) -> str:
        return token.lower().strip()

    def to_serializable(self) -> dict[str, dict[str, dict[str, list[int] | int]]]:
        serializable: dict[str, dict[str, dict[str, list[int] | int]]] = {}
        for term, pages in self.index.items():
            serializable[term] = {}
            for url, stats in pages.items():
                serializable[term][url] = {
                    "frequency": stats.frequency,
                    "positions": stats.positions,
                }
        return serializable

    def from_serializable(self, data: dict[str, dict[str, dict[str, Any]]]) -> InvertedIndex:
        index: InvertedIndex = {}
        for term, pages in data.items():
            index[term] = {}
            for url, stats in pages.items():
                raw_frequency = stats.get("frequency", 0)
                raw_positions = stats.get("positions", [])

                frequency = int(raw_frequency) if isinstance(raw_frequency, (int, str)) else 0
                positions = raw_positions if isinstance(raw_positions, list) else []

                index[term][url] = TermStats(
                    frequency=frequency,
                    positions=[int(position) for position in positions if isinstance(position, (int, str))],
                )
        self.index = index
        return index
