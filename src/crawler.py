from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from indexer import PageDocument
from simhash import compute_simhash, hamming_distance, SimHashIndex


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
        simhash_tolerance: Maximum Hamming distance for two pages to be considered duplicates.
        logger: A standard Python logger instance for tracking crawl progress.
    """
    start_url: str = "https://quotes.toscrape.com/"
    politeness_window_seconds: int = 6
    simhash_tolerance: int = 3
    logger: logging.Logger = logging.getLogger(__name__)

    def extract_features(self, html: str) -> list[str]:
        """
        Extracts stable structural/content features for near-duplicate detection.
        Normalizes the DOM by removing volatile elements like pagination and navigation,
        then produces 3-gram word shingles.

        Complexity Analysis:
            - Time: O(H) where H is the length of the HTML string.
            - Space: O(H) to hold the DOM tree and the resulting shingles.
        """
        soup = BeautifulSoup(html, "html.parser")

        # 1. Remove volatile or boilerplate regions (pagination, ads, etc.)
        volatile_selectors = [
            "nav", "header", "footer", "script", "style", "noscript",
            ".pagination", ".pager", ".next", ".prev",  # Pagination controls
            ".ad", ".advertisement", ".sponsor",        # Ads
            ".timestamp", ".date", ".time",             # Timestamps
            ".session", ".tracker",                     # Tracking
            ".header-box", ".tags-box"                  # Known project boilerplates
        ]
        
        for selector in volatile_selectors:
            for element in soup.select(selector):
                element.decompose()
                
        # 2. Extract normalized text
        text = " ".join(soup.stripped_strings).lower()
        
        # 3. Tokenize
        tokens = [t for t in re.split(r"\W+", text) if t]
        
        # 4. Generate 3-gram shingles
        shingles = []
        if len(tokens) < 3:
            shingles = [" ".join(tokens)] if tokens else []
        else:
            for i in range(len(tokens) - 2):
                shingles.append(f"{tokens[i]} {tokens[i+1]} {tokens[i+2]}")
                
        return shingles

    def crawl(self) -> list[PageDocument]:
        """
        Executes the crawling process starting from `start_url`.

        Maintains a queue of URLs to visit and a set of visited URLs to prevent
        infinite loops. Adheres to the politeness window. Exceptions during
        HTTP requests are caught and logged without aborting the crawl.
        
        Deduplicates content using a scalable Locality-Sensitive Hashing (LSH)
        pipeline via SimHash. Eliminates O(N^2) pairwise comparisons by mapping
        fingerprints to partitioned Hamming buckets.

        Complexity Analysis (Deduplication):
            - Time: O(N * (H + B + C)) where N is the number of documents, H is the
              time to compute the SimHash, B is the number of LSH blocks, and C is
              the small subset of retrieved candidates evaluated for exact Hamming distance.
              This reduces the deduplication bound to approximately O(N).
            - Space: O(N * B) to store the LSH index buckets and document mappings.

        Returns:
            A list of parsed PageDocument instances representing the crawled site.
        """
        visited: set[str] = set()
        queue: list[str] = [self.start_url]
        documents: list[PageDocument] = []
        last_request_time: float | None = None
        
        # SimHash Locality-Sensitive Hash Index
        lsh_index = SimHashIndex(tolerance=self.simhash_tolerance)
        doc_fingerprints: dict[int, int] = {}
        
        self.logger.info("Starting crawl at %s", self.start_url)

        while queue:
            url = queue.pop(0)
            if url in visited:
                continue

            if last_request_time is not None:
                elapsed = time.time() - last_request_time
                if elapsed < self.politeness_window_seconds:
                    wait_time = self.politeness_window_seconds - elapsed
                    time.sleep(wait_time)
            
            try:
                html = self.fetch(url)
            except requests.exceptions.RequestException as e:
                self.logger.error("\033[91mFailed to fetch %s: %s\033[0m", url, e)
                last_request_time = time.time()
                visited.add(url)
                continue
                
            last_request_time = time.time()
            visited.add(url)
            
            extracted_text = self.extract_text(html)
            features = self.extract_features(html)
            doc_sig = compute_simhash(features)
            
            doc = PageDocument(
                url=url,
                title=self.extract_title(html),
                content=extracted_text,
                tokens=[],
            )

            # Check for near-duplicates using O(1) LSH candidate lookup
            candidates = lsh_index.get_candidates(doc_sig)
            duplicate_idx = -1
            
            # Second-stage exact Hamming distance comparison
            for cand_idx in candidates:
                if cand_idx in doc_fingerprints:
                    if hamming_distance(doc_sig, doc_fingerprints[cand_idx]) <= self.simhash_tolerance:
                        duplicate_idx = cand_idx
                        break

            if duplicate_idx != -1:
                existing_doc = documents[duplicate_idx]
                
                if len(url) < len(existing_doc.url):
                    self.logger.info("Replaced %s with shorter URL %s (Near-Duplicate)", existing_doc.url, url)
                    documents[duplicate_idx] = doc
                    # Update index with new fingerprint
                    lsh_index.remove(duplicate_idx, doc_fingerprints[duplicate_idx])
                    doc_fingerprints[duplicate_idx] = doc_sig
                    lsh_index.add(duplicate_idx, doc_sig)
                else:
                    self.logger.info("Skipped %s (Near-Duplicate, keeping %s)", url, existing_doc.url)
            else:
                documents.append(doc)
                doc_idx = len(documents) - 1
                doc_fingerprints[doc_idx] = doc_sig
                lsh_index.add(doc_idx, doc_sig)

            self.logger.info("Crawled %s (%d unique pages, %d pending in queue)", url, len(documents), len(queue))

            links = self.extract_links(html, url)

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

        Complexity Analysis:
            - Time: O(H + L) where H is the length of the HTML string (parsed by BeautifulSoup)
              and L is the number of <a> anchor tags found. Validating and parsing
              each link is O(1).
            - Space: O(H + L_valid) to hold the DOM tree in memory and store the
              resulting list of valid links.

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
