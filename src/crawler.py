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
    """
    A polite web crawler designed to extract text and links from HTML pages.

    The crawler enforces a politeness window between requests to avoid
    overwhelming the target server. It restricts its crawling to the domain
    of the `start_url` provided.

    Attributes:
        start_url: The initial URL to begin crawling from.
        politeness_window_seconds: The minimum time in seconds to wait between HTTP requests.
        logger: A standard Python logger instance for tracking crawl progress.
    """
    start_url: str = "https://quotes.toscrape.com/"
    politeness_window_seconds: int = 6
    logger: logging.Logger = logging.getLogger(__name__)

    def crawl(self) -> list[PageDocument]:
        """
        Executes the crawling process starting from `start_url`.

        Maintains a queue of URLs to visit and a set of visited URLs to prevent
        infinite loops. Adheres to the politeness window. Exceptions during
        HTTP requests are caught and logged without aborting the crawl.
        
        Deduplicates content: If two URLs return the exact same text, only
        the URL with the shortest string length is kept.

        Returns:
            A list of parsed PageDocument instances representing the crawled site.
        """
        visited: set[str] = set()
        queue: list[str] = [self.start_url]
        documents: list[PageDocument] = []
        last_request_time: float | None = None
        
        # Maps a content hash to the index of the document in the `documents` list
        content_hashes: dict[int, int] = {}
        
        self.logger.info("Starting crawl at %s", self.start_url)

        while queue:
            url = queue.pop(0)
            if url in visited:
                continue

            if last_request_time is not None:
                elapsed = time.time() - last_request_time
                if elapsed < self.politeness_window_seconds:
                    wait_time = self.politeness_window_seconds - elapsed
                    # self.logger.info("Waiting %.2f seconds before fetching %s", wait_time, url)
                    time.sleep(wait_time)

            # self.logger.info("Fetching %s", url)
            
            try:
                html = self.fetch(url)
            except requests.exceptions.RequestException as e:
                # Use standard ANSI red escape codes to ensure errors are highly visible
                self.logger.error("\033[91mFailed to fetch %s: %s\033[0m", url, e)
                last_request_time = time.time()
                visited.add(url)
                continue
                
            last_request_time = time.time()
            visited.add(url)
            
            # Extract text and hash it to prevent indexing duplicated content
            extracted_text = self.extract_text(html)
            text_hash = hash(extracted_text)
            
            doc = PageDocument(
                url=url,
                title=self.extract_title(html),
                content=extracted_text,
                tokens=[],
            )

            if text_hash in content_hashes:
                existing_idx = content_hashes[text_hash]
                existing_doc = documents[existing_idx]
                
                if len(url) < len(existing_doc.url):
                    self.logger.info("Replaced %s with shorter URL %s (Duplicate content)", existing_doc.url, url)
                    documents[existing_idx] = doc
                else:
                    self.logger.info("Skipped %s (Duplicate content, keeping %s)", url, existing_doc.url)
            else:
                documents.append(doc)
                content_hashes[text_hash] = len(documents) - 1

            self.logger.info("Crawled %s (%d unique pages, %d pending in queue)", url, len(documents), len(queue))

            links = self.extract_links(html, url)
            # self.logger.info("Found %d links on %s", len(links), url)

            for link in links:
                if link not in visited and link not in queue:
                    queue.append(link)

        self.logger.info("Crawl finished with %d unique pages", len(documents))
        return documents

    def fetch(self, url: str) -> str:
        """
        Fetches the raw HTML text from the specified URL.

        Args:
            url: The absolute HTTP/HTTPS URL to fetch.

        Returns:
            The raw HTML content as a string.

        Raises:
            requests.exceptions.RequestException: If the network request fails
                (e.g., timeout, 404 Not Found).
        """
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.text

    def extract_links(self, html: str, base_url: str) -> list[str]:
        """
        Extracts valid, internal, absolute URLs from anchor tags in the HTML.

        Filters out empty links, anchors ('#'), mailto links, and external domains.

        Args:
            html: The raw HTML content to parse.
            base_url: The URL of the page the HTML belongs to, used for resolving
                relative links.

        Returns:
            A list of unique absolute URLs discovered in the HTML.
        """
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
        """
        Extracts visible textual content from HTML.

        Removes unreadable elements like scripts and styles. Also removes boilerplate
        elements like the header and tags-box so they do not pollute the search index
        and skew TF-IDF scores. Prioritizes the 'div.container' element if present,
        falling back to the body or full DOM.

        Args:
            html: The raw HTML content to parse.

        Returns:
            A cleaned string containing only the extracted text.
        """
        soup = BeautifulSoup(html, "html.parser")

        for element in soup(["script", "style", "noscript"]):
            element.decompose()
            
        # Decompose boilerplate navigation/sidebars
        for element in soup.find_all(class_=["header-box", "tags-box"]):
            element.decompose()

        content = soup.find("div", class_="container") or soup.body or soup
        return " ".join(content.stripped_strings)

    def extract_title(self, html: str) -> str | None:
        """
        Extracts the contents of the HTML <title> tag.

        Args:
            html: The raw HTML content to parse.

        Returns:
            The page title as a string, or None if no title tag exists.
        """
        soup = BeautifulSoup(html, "html.parser")
        title = soup.find("title")
        return title.get_text(strip=True) if title else None
