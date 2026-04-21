from __future__ import annotations

from dataclasses import dataclass, field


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
        raise NotImplementedError

    def build(self, documents: list[PageDocument]) -> InvertedIndex:
        raise NotImplementedError

    def tokenize(self, text: str) -> list[str]:
        raise NotImplementedError

    def normalize(self, token: str) -> str:
        raise NotImplementedError
