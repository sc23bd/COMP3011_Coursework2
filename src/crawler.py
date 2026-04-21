from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Crawler:
    start_url: str = "https://quotes.toscrape.com/"
    politeness_window_seconds: int = 6

    def crawl(self) -> list[str]:
        raise NotImplementedError

    def fetch(self, url: str) -> str:
        raise NotImplementedError

    def extract_links(self, html: str, base_url: str) -> list[str]:
        raise NotImplementedError

    def extract_text(self, html: str) -> str:
        raise NotImplementedError
