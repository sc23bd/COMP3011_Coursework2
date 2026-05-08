from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

import nltk
from nltk.stem import SnowballStemmer
from nltk.corpus import stopwords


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
        """
        Initializes an empty inverted index and bootstraps NLTK.
        
        Downloads required NLTK datasets (stopwords) if they are not already
        present on the system. If offline, falls back to a hardcoded basic list.
        Initializes the Snowball Stemmer.
        """
        self.index: InvertedIndex = {}
        
        try:
            try:
                nltk.data.find('corpora/stopwords')
            except LookupError:
                nltk.download('stopwords', quiet=True)
            self.stop_words = set(stopwords.words('english'))
        except Exception:
            import logging
            logging.getLogger(__name__).warning("NLTK stopwords unavailable offline. Using fallback list.")
            self.stop_words = {
                "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your",
                "yours", "yourself", "yourselves", "he", "him", "his", "himself", "she",
                "her", "hers", "herself", "it", "its", "itself", "they", "them", "their",
                "theirs", "themselves", "what", "which", "who", "whom", "this", "that",
                "these", "those", "am", "is", "are", "was", "were", "be", "been", "being",
                "have", "has", "had", "having", "do", "does", "did", "doing", "a", "an",
                "the", "and", "but", "if", "or", "because", "as", "until", "while", "of",
                "at", "by", "for", "with", "about", "against", "between", "into", "through",
                "during", "before", "after", "above", "below", "to", "from", "up", "down",
                "in", "out", "on", "off", "over", "under", "again", "further", "then",
                "once", "here", "there", "when", "where", "why", "how", "all", "any",
                "both", "each", "few", "more", "most", "other", "some", "such", "no", "nor",
                "not", "only", "own", "same", "so", "than", "too", "very", "s", "t", "can",
                "will", "just", "don", "should", "now"
            }
            
        self.stemmer = SnowballStemmer('english')

    def add_document(self, document: PageDocument) -> None:
        """
        Tokenizes a single PageDocument and merges its terms into the index.

        Complexity Analysis:
            - Time: O(W) where W is the number of tokens (words) in the document.
              Iterating over the tokens, normalizing them, and inserting/updating
              the nested dictionary all execute in amortized O(1) time per token.
            - Space: O(U) where U is the number of *unique* terms in the document,
              as they are added to the dictionary. The list of positions appended to
              grows linearly with W.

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

        Complexity Analysis:
            - Time: O(N * W_avg) where N is the total number of documents and
              W_avg is the average number of words per document.
            - Space: O(V * D_avg) where V is the total vocabulary size (unique terms
              across all documents) and D_avg is the average number of documents
              a term appears in.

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

    def normalize(self, token: str) -> str | None:
        """
        Normalizes a string token by lowercasing, stripping whitespace,
        removing stop words, and applying the Snowball stemmer.

        Args:
            token: The string token to normalize.

        Returns:
            The stemmed token string, or None if the token is a stop word
            or evaluates to empty.
        """
        clean = token.lower().strip()
        if not clean or clean in self.stop_words:
            return None
            
        return self.stemmer.stem(clean)
