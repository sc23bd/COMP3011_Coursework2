# COMP3011_Coursework2
Coursework 2: Search Engine Tool

## Project Layout

- `src/crawler.py` - crawl and fetch pages
- `src/indexer.py` - build the inverted index
- `src/search.py` - build, load, and query the index
- `src/main.py` - CLI entrypoint
- `tests/` - unit test stubs
- `data/` - persisted index output

## CLI

Run the tool through `src/main.py` with one of:
- `build`
- `load`
- `print <term>`
- `find <query>`
