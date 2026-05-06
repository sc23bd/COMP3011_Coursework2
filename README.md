# COMP3011_Coursework2

![Python Version](https://img.shields.io/badge/python-3.14%2B-blue.svg)
![Tests](https://img.shields.io/badge/tests-passing-brightgreen.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

A professional-grade, polite web crawler and search engine designed to extract text, build an inverted index, and process complex multi-word queries. This tool was developed for the COMP3011 Web Services coursework.

## Features

- **Polite Crawling:** Respects an enforced 6-second window between requests, mitigating server load.
- **Robust Parsing:** Strips CSS, Javascript, and extraneous HTML to index only meaningful textual content.
- **Resilient:** Implements exception handling for network requests, ensuring the crawler never crashes due to a single dropped connection.
- **Inverted Indexing:** Tracks global occurrences, frequencies, and exact text positions for all discovered terms.
- **Set Intersections:** Uses high-performance boolean AND logic to process multi-term queries.
- **Extensively Tested:** Core indexing, crawling, and search logic is covered by isolated unit and mock-driven tests.

## Architecture

The search engine adheres to strict modular design principles:

- `src/crawler.py`: Orchestrates network calls, HTML parsing (`BeautifulSoup`), domain restriction, and rate limiting.
- `src/indexer.py`: Handles pure data structures (`PageDocument`, `TermStats`), token normalization, and data serialization. 
- `src/search.py`: Acts as the high-level controller binding the Indexer and Crawler to disk I/O.
- `src/main.py`: Provides a robust, interactive Command Line Interface (REPL) using the built-in `shlex` library.

## Prerequisites

- **Python 3.14+**
- (Optional but recommended) `uv` for lightning-fast dependency management.

## Installation

Clone the repository and install the dependencies:

```bash
git clone https://github.com/yourusername/COMP3011_Coursework2.git
cd COMP3011_Coursework2
uv sync
```

*Note: If you are not using `uv`, you can install standard dependencies via `pip install -r requirements.txt` or equivalent.*

## Usage

You can use the tool either via one-shot shell commands or by entering the interactive REPL.

### Interactive Mode

Run the main file without arguments to enter the interactive shell:

```bash
uv run python src/main.py
```

```text
Interactive mode. Commands: build, load, print <term>, find <query>, help, exit
> build
Starting crawl at https://quotes.toscrape.com/
...
Index built.
> find indifference
http://quotes.toscrape.com/page/10/
http://quotes.toscrape.com/page/3/
```

### One-Shot Commands

- `uv run python src/main.py build`: Crawls the website and writes `data/index.json`.
- `uv run python src/main.py load`: Validates the `index.json` format is healthy.
- `uv run python src/main.py print <term>`: Dumps the raw frequency and positional tracking data for a specific term.
- `uv run python src/main.py find <term1> <term2> ...`: Retrieves all pages containing *all* specified terms.

## Testing

The test suite mocks all network requests using `responses` and avoids physical rate limits using `pytest-mock`.

To run the tests:

```bash
uv run pytest
```

To run static type checking:

```bash
uv run pyright src/ tests/
```