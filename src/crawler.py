from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from indexer import PageDocument


@dataclass(slots=True)
class Crawler:
    start_url: str = "https://quotes.toscrape.com/"
    politeness_window_seconds: int = 6
    logger: logging.Logger = logging.getLogger(__name__)

    def crawl(self) -> list[PageDocument]:
        visited: set[str] = set()
        queue: list[str] = [self.start_url]
        documents: list[PageDocument] = []
        last_request_time: float | None = None

        self.logger.info("Starting crawl at %s", self.start_url)

        while queue:
            url = queue.pop(0)
            if url in visited:
                continue

            if last_request_time is not None:
                elapsed = time.time() - last_request_time
                if elapsed < self.politeness_window_seconds:
                    wait_time = self.politeness_window_seconds - elapsed
                    self.logger.info("Waiting %.2f seconds before fetching %s", wait_time, url)
                    time.sleep(wait_time)

            self.logger.info("Fetching %s", url)
            
            try:
                html = self.fetch(url)
            except requests.exceptions.RequestException as e:
                self.logger.error("Failed to fetch %s: %s", url, e)
                last_request_time = time.time()
                visited.add(url)
                continue
                
            last_request_time = time.time()
            visited.add(url)

            documents.append(
                PageDocument(
                    url=url,
                    title=self.extract_title(html),
                    content=self.extract_text(html),
                    tokens=[],
                )
            )
            self.logger.info("Crawled %s (%d pages total)", url, len(documents))

            links = self.extract_links(html, url)
            self.logger.info("Found %d links on %s", len(links), url)

            for link in links:
                if link not in visited and link not in queue:
                    queue.append(link)

        self.logger.info("Crawl finished with %d pages", len(documents))
        return documents

    def fetch(self, url: str) -> str:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.text

    def extract_links(self, html: str, base_url: str) -> list[str]:
        soup = BeautifulSoup(html, "html.parser")
        links: list[str] = []
        base_domain = urlparse(self.start_url).netloc

        for anchor in soup.find_all("a", href=True):
            href_value = anchor.get("href")
            if not isinstance(href_value, str):
                continue

            href = href_value.strip()
            if not href or href.startswith("#") or href.startswith("mailto:"):
                continue

            absolute_url = urljoin(base_url, href)
            parsed = urlparse(absolute_url)

            if parsed.scheme not in {"http", "https"}:
                continue
            if parsed.netloc != base_domain:
                continue

            cleaned_url = parsed._replace(fragment="").geturl()
            if cleaned_url not in links:
                links.append(cleaned_url)

        return links

    def extract_text(self, html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")

        for element in soup(["script", "style", "noscript"]):
            element.decompose()

        content = soup.find("div", class_="container") or soup.body or soup
        return " ".join(content.stripped_strings)

    def extract_title(self, html: str) -> str | None:
        soup = BeautifulSoup(html, "html.parser")
        title = soup.find("title")
        return title.get_text(strip=True) if title else None
