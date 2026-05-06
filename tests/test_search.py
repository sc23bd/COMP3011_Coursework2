from __future__ import annotations

import json
from pathlib import Path

import pytest

from search import SearchEngine
from indexer import PageDocument


@pytest.fixture
def engine(tmp_path: Path) -> SearchEngine:
    return SearchEngine(data_dir=tmp_path)


def test_build_index(engine: SearchEngine, mocker) -> None:
    # Mock crawler to return dummy documents
    mock_crawler_instance = mocker.MagicMock()
    mock_crawler_instance.crawl.return_value = [
        PageDocument(url="http://example.com/1", content="hello world"),
        PageDocument(url="http://example.com/2", content="hello test"),
    ]
    mocker.patch("search.Crawler", return_value=mock_crawler_instance)

    engine.build_index()

    # Verify index was built
    assert "hello" in engine.index
    assert "world" in engine.index
    
    # Verify index was saved
    assert engine.index_file.exists()


def test_load_index_missing_file(engine: SearchEngine, capsys) -> None:
    result = engine.load_index()
    assert result is False
    
    captured = capsys.readouterr()
    assert "Error: Index file" in captured.out


def test_save_and_load_index(engine: SearchEngine) -> None:
    # Manually populate index
    engine.indexer.add_document(PageDocument(url="http://example.com", content="hello world"))
    engine.index = engine.indexer.index
    
    # Save
    engine.save_index()
    assert engine.index_file.exists()
    
    # Clear and load
    new_engine = SearchEngine(data_dir=engine.data_dir)
    result = new_engine.load_index()
    
    assert result is True
    assert "hello" in new_engine.index
    assert "http://example.com" in new_engine.index["hello"]


def test_find_query(engine: SearchEngine) -> None:
    engine.indexer.add_document(PageDocument(url="http://example.com/1", content="hello world"))
    engine.indexer.add_document(PageDocument(url="http://example.com/2", content="hello test"))
    engine.index = engine.indexer.index

    # Single term
    results = engine.find_query("hello")
    assert set(results) == {"http://example.com/1", "http://example.com/2"}

    # Multiple terms (AND logic)
    results = engine.find_query("hello world")
    assert results == ["http://example.com/1"]

    # Term not found
    results = engine.find_query("missing")
    assert results == []

    # Case insensitive
    results = engine.find_query("HELLO")
    assert set(results) == {"http://example.com/1", "http://example.com/2"}


def test_print_term(engine: SearchEngine, capsys) -> None:
    engine.indexer.add_document(PageDocument(url="http://example.com/1", content="hello world hello"))
    engine.index = engine.indexer.index

    engine.print_term("hello")
    captured = capsys.readouterr()
    
    assert "hello:" in captured.out
    assert "http://example.com/1" in captured.out
    assert "frequency: 2" in captured.out

    engine.print_term("missing")
    captured = capsys.readouterr()
    assert "No matches for 'missing'." in captured.out
