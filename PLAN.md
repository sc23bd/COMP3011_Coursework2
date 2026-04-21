# Implementation Plan

## Goal
Build a Python CLI search tool for `https://quotes.toscrape.com/` that can:
- Crawl all pages on the site
- Build an inverted index with word statistics
- Save and load the index from disk
- Support `print` and `find` queries

## Suggested Structure

### `main.py`
CLI entrypoint that parses commands and delegates to the search engine.

### Core classes

#### `Crawler`
Responsible for fetching pages politely and extracting usable content.
- Methods:
  - `crawl(start_url) -> list[PageDocument]`
  - `fetch(url) -> str`
  - `extract_links(html, base_url) -> list[str]`
  - `extract_text(html) -> str`
- Notes:
  - Enforce a `6s` delay between requests.
  - Keep a `visited` set to avoid duplicate pages.

#### `Indexer`
Builds the inverted index from crawled pages.
- Methods:
  - `add_document(document) -> None`
  - `build(documents) -> InvertedIndex`
- Notes:
  - Normalize to lowercase.
  - Tokenize text consistently.
  - Store stats per word per page.

#### `SearchEngine`
Wraps build/load/query behavior for the CLI.
- Methods:
  - `build_index() -> None`
  - `load_index() -> None`
  - `print_term(term) -> None`
  - `find_query(query) -> list[str]`

## Data Structures

### `PageDocument`
Use a dataclass to represent one crawled page.
- Fields:
  - `url: str`
  - `title: str | None`
  - `content: str`
  - `tokens: list[str]`

### `TermStats`
Store word statistics for a page.
- Fields:
  - `frequency: int`
  - `positions: list[int]`

### `InvertedIndex`
Use a nested dictionary structure.
- Shape:
  - `dict[str, dict[str, TermStats]]`
- Meaning:
  - outer key = normalized word
  - inner key = page URL
  - value = statistics for that word on that page

### Supporting collections
- `visited: set[str]` for crawl deduplication
- `queue: list[str]` or `collections.deque[str]` for crawl traversal
- `query_terms: list[str]` for `find`

## Algorithms

### Crawling
1. Start from the home page.
2. Fetch page HTML.
3. Extract quote text and links to next pages.
4. Add discovered pages to the queue if not visited.
5. Sleep as needed to satisfy the politeness window.

### Tokenization
1. Lowercase all text.
2. Split on non-word boundaries with a regex.
3. Remove empty tokens.

### Index construction
1. For each page, tokenize the extracted text.
2. Track the position of each token.
3. For each token, update frequency and positions for that page.
4. Store the result in the inverted index.

### `print` command
- Look up one normalized term.
- Display all matching pages and the stored statistics.

### `find` command
- Normalize each query word.
- Retrieve the set of pages containing each term.
- Intersect the sets to find pages containing all query words.
- Optionally rank results by total frequency or occurrence count.

## Storage

### Persistence format
Use JSON for simplicity.
- Save the full index to a single file, e.g. `index.json`
- Also save basic metadata such as crawl time and seed URL if useful

### Load behavior
- Read JSON from disk.
- Reconstruct the nested dictionary and stats objects.

## Error Handling
- Catch request failures and continue crawling where possible.
- Handle missing index files in `load`.
- Validate CLI usage and show a helpful message for invalid commands.

## Testing Plan

### Unit tests
- Tokenization and normalization
- Link extraction
- Index updates for a single page
- Query intersection logic
- Save/load round trip

### Integration tests
- Crawl a small mocked site structure
- Build index from sample HTML
- Verify `print` and `find` output

### Mocking
- Mock `requests.get` so tests do not depend on the live website.
- Mock `time.sleep` to verify politeness logic without slowing tests.

## Implementation Order
1. Replace the placeholder `main.py` with CLI parsing.
2. Implement HTML fetching and parsing.
3. Implement page crawling with a visited set and politeness delay.
4. Build the inverted index and token statistics.
5. Add JSON save/load support.
6. Implement `print` and `find`.
7. Add tests for each component.
8. Refine output formatting and documentation.

## Extension Ideas
- TF-IDF ranking for `find`
- Phrase queries
- Better output formatting for top matches
- Query suggestions for misspellings
