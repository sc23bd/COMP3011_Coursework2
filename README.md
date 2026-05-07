# COMP3011_Coursework2

![Python Version](https://img.shields.io/badge/python-3.14%2B-blue.svg)
![Tests](https://img.shields.io/badge/tests-passing-brightgreen.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

A professional-grade, polite web crawler and search engine designed to extract text, build an inverted index, and process complex multi-word queries. This tool was developed for the COMP3011 Web Services coursework and heavily optimized with advanced Information Retrieval (IR) algorithms.

## Advanced Features

- **TF-IDF Ranking:** Search queries are mathematically scored and sorted using Term Frequency-Inverse Document Frequency (TF-IDF) to ensure the most relevant pages appear first.
- **NLP Query Processing:** Integrates NLTK's `SnowballStemmer` to match word variations (e.g., "running" matches "run") and strips high-frequency English stop words (e.g., "the", "and") to drastically improve index quality.
- **High-Signal Extraction:** Intelligently separates crawling from indexing. It crawls all navigational links (like the "Top Ten tags" box) but completely strips that boilerplate from the text index so words like "love" don't artificially skew TF-IDF scores across the entire site.
- **Scalable SQLite Storage:** Replaces traditional JSON dictionaries with a high-performance relational SQLite database (`data/index.db`) featuring optimized indexes (`CREATE INDEX`) and fast $O(\log N)$ query intersections.
- **Smart Deduplication:** Hashes page text in memory to detect identical content across different URLs (e.g., `/tag/love` vs `/tag/love/page/1`), automatically keeping the shortest, cleanest URL in the database.
- **Resilient & Polite:** Enforces a strict 6-second politeness window between requests and gracefully catches `requests` exceptions so the crawler never crashes mid-run.

## Architecture

The search engine adheres to strict modular design principles:

- `src/crawler.py`: Orchestrates network calls, HTML parsing (`BeautifulSoup`), boilerplate stripping, deduplication, and rate limiting.
- `src/indexer.py`: Handles token normalization, NLTK stemming, stop-word removal, and term frequency logic.
- `src/search.py`: Acts as the high-level controller binding the Indexer and Crawler to the SQLite disk I/O and computing dynamic TF-IDF scores.
- `src/main.py`: Provides a robust, interactive Command Line Interface (REPL) and prints search performance analytics (ms).

## Prerequisites

- **Python 3.14+**

## Installation

Clone the repository and navigate into the directory:

```bash
git clone https://github.com/yourusername/COMP3011_Coursework2.git
cd COMP3011_Coursework2
```

### Option 1: Using `uv` (Recommended)
`uv` provides lightning-fast dependency management and automatic virtual environment handling.

```bash
uv sync
```

### Option 2: Standard Python (`pip` + `venv`)
If you do not have `uv` installed, you can use standard Python tools to install the project and its development dependencies directly from the `pyproject.toml` file:

```bash
# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows, use: .venv\Scripts\activate

# Install the project and dependencies
pip install -e ".[dev]"
```

## Usage

You can use the tool either via one-shot shell commands or by entering the interactive REPL. 

*(Note: If using standard Python, simply omit `uv run` and ensure your virtual environment is activated).*

### Interactive Mode

Run the main file without arguments to enter the interactive shell:

```bash
uv run src/main.py
```

```text
Interactive mode. Commands: build, load, print <term>, find <query>, help, exit
> build
INFO:crawler:Starting crawl at https://quotes.toscrape.com/
...
Index built.
> find good friends
Found 2 pages in 3.42ms:
http://quotes.toscrape.com/page/10/
http://quotes.toscrape.com/page/3/
```

### One-Shot Commands

- `uv run src/main.py build`: Crawls the website and generates `data/index.db`.
- `uv run src/main.py load`: Validates the `index.db` database connection.
- `uv run src/main.py print <term>`: Dumps the global IDF, TF-IDF score, raw frequency, and positional tracking data for a specific term.
- `uv run src/main.py find <term1> <term2> ...`: Retrieves and ranks pages containing *all* specified terms.

## Testing

The test suite mocks all network requests using `responses` and avoids physical rate limits using `pytest-mock` so tests run instantly.

To run the unit tests:

```bash
uv run pytest
# Or without uv: pytest
```

To run static type checking:

```bash
uv run pyright src/ tests/
# Or without uv: pyright src/ tests/
```