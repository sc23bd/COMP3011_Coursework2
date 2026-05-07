from __future__ import annotations

import json
import sqlite3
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
        db_path: The specific Path object pointing to the SQLite index database.
        indexer: The underlying Indexer instance (used for building).
        is_loaded: Boolean flag indicating if the index is ready for querying.
    """
    def __init__(self, data_dir: str | Path = "data") -> None:
        """
        Initializes the SearchEngine.

        Args:
            data_dir: The directory path where data files will be persisted.
                Defaults to 'data'.
        """
        self.data_dir = Path(data_dir)
        self.db_path = self.data_dir / "index.db"
        self.indexer = Indexer()
        self.is_loaded = False

    def build_index(self) -> None:
        """
        Executes a fresh crawl and reconstructs the index from scratch.
        
        Saves the resulting index out to disk automatically upon completion.
        """
        self.data_dir.mkdir(parents=True, exist_ok=True)
        crawler = Crawler()
        documents = crawler.crawl()
        self.indexer.build(documents)
        self.save_index()
        self.is_loaded = True

    def load_index(self) -> bool:
        """
        Validates the SQLite index on disk.

        Returns:
            True if the database is accessible, False if the file was
            missing or corrupted.
        """
        if not self.db_path.exists():
            print(f"Error: Index database '{self.db_path}' not found. Please run 'build' first.")
            return False

        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("SELECT 1 FROM pages LIMIT 1")
            self.is_loaded = True
            return True
        except sqlite3.Error as e:
            print(f"Error: Failed to load database '{self.db_path}': {e}")
            return False

    def save_index(self) -> None:
        """Saves the current in-memory index to the SQLite database on disk."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # delete if exists
        if self.db_path.exists():
            self.db_path.unlink()
            
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("""
                CREATE TABLE pages (
                    id INTEGER PRIMARY KEY,
                    url TEXT UNIQUE
                )
            """)
            conn.execute("""
                CREATE TABLE terms (
                    id INTEGER PRIMARY KEY,
                    term TEXT UNIQUE
                )
            """)
            conn.execute("""
                CREATE TABLE occurrences (
                    term_id INTEGER,
                    page_id INTEGER,
                    frequency INTEGER,
                    positions TEXT,
                    FOREIGN KEY(term_id) REFERENCES terms(id),
                    FOREIGN KEY(page_id) REFERENCES pages(id)
                )
            """)
            
            cursor = conn.cursor()
            
            urls = {url for pages in self.indexer.index.values() for url in pages.keys()}
            url_to_id = {}
            for url in urls:
                cursor.execute("INSERT INTO pages (url) VALUES (?)", (url,))
                url_to_id[url] = cursor.lastrowid
                
            for term, pages in self.indexer.index.items():
                cursor.execute("INSERT INTO terms (term) VALUES (?)", (term,))
                term_id = cursor.lastrowid
                for url, stats in pages.items():
                    page_id = url_to_id[url]
                    cursor.execute(
                        "INSERT INTO occurrences (term_id, page_id, frequency, positions) VALUES (?, ?, ?, ?)",
                        (term_id, page_id, stats.frequency, json.dumps(stats.positions))
                    )
            
            conn.execute("CREATE INDEX idx_occurrences_term ON occurrences(term_id)")
            conn.execute("CREATE INDEX idx_occurrences_page ON occurrences(page_id)")
            conn.execute("CREATE INDEX idx_terms_term ON terms(term)")

    def print_term(self, term: str) -> None:
        """
        Prints the indexing statistics for a single term to the console.

        Args:
            term: The search term to look up (will be normalized automatically).
        """
        normalized = self.indexer.normalize(term)
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT p.url, o.frequency, o.positions 
                FROM occurrences o
                JOIN pages p ON o.page_id = p.id
                JOIN terms t ON o.term_id = t.id
                WHERE t.term = ?
            """, (normalized,))
            rows = cursor.fetchall()

        if not rows:
            print(f"No matches for '{term}'.")
            return

        print(f"{normalized}:")
        for url, freq, pos_json in rows:
            positions = json.loads(pos_json)
            print(f"- {url} (frequency: {freq}, positions: {positions})")

    def find_query(self, query: str) -> list[str]:
        """
        Executes a multi-term search query against the SQLite index.

        Uses boolean AND logic—pages must contain all of the normalized terms
        in the query string to be returned.

        Results are ordered descending by the total frequency of all query terms 
        on that page.

        Args:
            query: A string containing one or more words.

        Returns:
            A sorted list of absolute URLs matching the search query.
        """
        terms = [self.indexer.normalize(term) for term in query.split() if term]
        if not terms:
            return []

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            placeholders = ",".join("?" * len(terms))
            cursor.execute(f"""
                SELECT p.url, SUM(o.frequency) as total_freq
                FROM pages p
                JOIN occurrences o ON p.id = o.page_id
                JOIN terms t ON o.term_id = t.id
                WHERE t.term IN ({placeholders})
                GROUP BY p.id
                HAVING COUNT(DISTINCT t.term) = ?
                ORDER BY total_freq DESC, p.url ASC
            """, (*terms, len(terms)))
            rows = cursor.fetchall()
            
        return [row[0] for row in rows]
