from __future__ import annotations

import json
import sqlite3
from contextlib import closing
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

        Complexity Analysis:
            - Time: O(C + I + S) where C is the time to crawl (O(N^2 * W) due to deduplication),
              I is the time to index (O(N * W)), and S is the time to save to SQLite. Overall
              dominated by the crawling phase.
            - Space: O(N * W) where N is the number of documents and W is the average
              number of unique words per document, representing the in-memory footprint
              of the `InvertedIndex` before saving to disk.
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
            with closing(sqlite3.connect(self.db_path)) as conn:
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
            
        with closing(sqlite3.connect(self.db_path, timeout=10.0)) as conn:
            with conn:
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
        Prints the indexing statistics for a single term to the console,
        ordered by TF-IDF score.

        Args:
            term: The search term to look up (will be normalized automatically).
        """
        import math
        normalized = self.indexer.normalize(term)
        if not normalized:
            print(f"No matches for '{term}' (It is a stop word or invalid).")
            return
        
        with closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM pages")
            total_docs = cursor.fetchone()[0]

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

        df = len(rows)
        idf = math.log((total_docs + 1) / (df + 1)) + 1

        # Calculate scores and sort descending
        scored_rows = []
        for url, freq, pos_json in rows:
            score = freq * idf
            positions = json.loads(pos_json)
            scored_rows.append((score, url, freq, positions))
            
        scored_rows.sort(key=lambda x: (-x[0], x[1]))

        print(f"{normalized} (IDF: {idf:.4f}):")
        for score, url, freq, positions in scored_rows:
            print(f"- {url} (score: {score:.4f}, frequency: {freq}, positions: {positions})")

    def find_query(self, query: str) -> list[str]:
        """
        Executes a multi-term search query against the SQLite index.

        Uses boolean AND logic—pages must contain all of the normalized terms
        in the query string to be returned.

        Results are ordered descending by their TF-IDF score.
        TF-IDF = (Term Frequency) * log(Total Documents / Document Frequency)

        Complexity Analysis:
            - Time: O(Q + db_search + R * log R) where:
                - Q is the number of query terms (normalization time).
                - db_search is the time taken by SQLite to execute the relational joins
                  across `pages`, `occurrences`, and `terms` tables. With indexes, this is
                  approximately O(Q * D_t) where D_t is the average number of documents
                  containing a specific term.
                - R is the number of matching documents that contain *all* query terms.
                  Python sorts this final list of valid pages, taking O(R * log R).
            - Space: O(R) where R is the number of matching documents stored in memory
              to perform the sorting and final filtering.

        Args:
            query: A string containing one or more words.

        Returns:
            A sorted list of absolute URLs matching the search query.
        """
        import math
        
        terms = [t for t in (self.indexer.normalize(term) for term in query.split()) if t]
        if not terms:
            return []

        # Connect with a timeout to handle high concurrency during benchmarks
        with closing(sqlite3.connect(self.db_path, timeout=10.0)) as conn:
            cursor = conn.cursor()
            
            # 1. Get the total number of documents in the index
            cursor.execute("SELECT COUNT(*) FROM pages")
            total_docs = cursor.fetchone()[0]
            
            if total_docs == 0:
                return []
                
            placeholders = ",".join("?" * len(terms))
            
            # 2. Calculate the document frequency (DF) for each term
            # This is the number of distinct pages that contain the term
            cursor.execute(f"""
                SELECT t.term, COUNT(DISTINCT o.page_id)
                FROM occurrences o
                JOIN terms t ON o.term_id = t.id
                WHERE t.term IN ({placeholders})
                GROUP BY t.id
            """, terms)
            
            df_map = {row[0]: row[1] for row in cursor.fetchall()}
            
            # Calculate IDF for each query term
            idf_map = {}
            for term in terms:
                df = df_map.get(term, 0)
                if df == 0:
                    # If any term is not in any document, the AND query fails entirely
                    return []
                # Add 1 to numerator/denominator to prevent division by zero / negative log
                idf_map[term] = math.log((total_docs + 1) / (df + 1)) + 1
            
            # 3. Find matching pages and calculate TF-IDF score
            cursor.execute(f"""
                SELECT p.url, t.term, o.frequency
                FROM pages p
                JOIN occurrences o ON p.id = o.page_id
                JOIN terms t ON o.term_id = t.id
                WHERE t.term IN ({placeholders})
            """, terms)
            
            # Group by page URL
            page_scores = {}
            page_terms = {}
            
            for url, term, tf in cursor.fetchall():
                if url not in page_scores:
                    page_scores[url] = 0.0
                    page_terms[url] = set()
                    
                page_terms[url].add(term)
                # TF * IDF
                page_scores[url] += tf * idf_map[term]

            # Filter to only include pages that contain ALL query terms (AND logic)
            valid_pages = [
                (url, score) for url, score in page_scores.items() 
                if len(page_terms[url]) == len(set(terms))
            ]
            
            # Sort by score descending, then by URL alphabetically for deterministic ties
            valid_pages.sort(key=lambda x: (-x[1], x[0]))
            
        return [url for url, score in valid_pages]
