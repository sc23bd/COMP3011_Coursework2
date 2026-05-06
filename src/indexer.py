from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class PageDocument:
    """
    Represents a single parsed webpage.

    Attributes:
        url: The absolute URL of the page.
        title: The extracted title of the page (if any).
        content: The extracted raw text content of the page.
        tokens: An optional pre-processed list of word tokens.
    """
    url: str
    title: str | None = None
    content: str = ""
    tokens: list[str] = field(default_factory=list)


@dataclass(slots=True)
class TermStats:
    """
    Tracks the statistics of a specific term within a single page.

    Attributes:
        frequency: The total number of times the term appears on the page.
        positions: A list of 0-indexed positional offsets where the term occurs.
    """
    frequency: int = 0
    positions: list[int] = field(default_factory=list)


# Type alias defining the shape of the core inverted index memory structure
InvertedIndex = dict[str, dict[str, TermStats]]


class Indexer:
    """
    Builds and manages an inverted index of web documents.

    The indexer handles text tokenization, normalization, term frequency
    tracking, and JSON serialization.
    """

    def __init__(self) -> None:
        """Initializes an empty inverted index."""
        self.index: InvertedIndex = {}

    def add_document(self, document: PageDocument) -> None:
        """
        Tokenizes a single PageDocument and merges its terms into the index.

        Args:
            document: The PageDocument to index.
        """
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
        """
        Clears the current index and builds a new one from a list of documents.

        Args:
            documents: A list of PageDocuments gathered by the Crawler.

        Returns:
            The newly constructed InvertedIndex dictionary.
        """
        self.index = {}
        for document in documents:
            self.add_document(document)
        return self.index

    def tokenize(self, text: str) -> list[str]:
        """
        Splits a string of text into a list of word tokens using regex boundaries.

        Args:
            text: The raw string of text to process.

        Returns:
            A list of non-empty token strings.
        """
        return [token for token in re.split(r"\W+", text) if token]

    def normalize(self, token: str) -> str:
        """
        Normalizes a string token by stripping whitespace and lowercasing.

        Args:
            token: The string token to normalize.

        Returns:
            A case-insensitive, uniform string token.
        """
        return token.lower().strip()

    def to_serializable(self) -> dict[str, dict[str, dict[str, list[int] | int]]]:
        """
        Converts the inner TermStats dataclasses into native Python primitives.
        
        Returns:
            A dictionary structure ready for JSON serialization.
        """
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
        """
        Reconstructs the InvertedIndex and TermStats dataclasses from parsed JSON data.

        Args:
            data: The nested dictionary loaded from JSON.

        Returns:
            The fully reconstructed InvertedIndex object.
        """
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
