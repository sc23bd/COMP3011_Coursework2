from __future__ import annotations

import pytest
from pathlib import Path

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
    
    # Verify index was saved
    assert engine.db_path.exists()
    assert engine.is_loaded


def test_load_index_missing_file(engine: SearchEngine, capsys) -> None:
    result = engine.load_index()
    assert result is False
    
    captured = capsys.readouterr()
    assert "Error: Index database" in captured.out


def test_save_and_load_index(engine: SearchEngine) -> None:
    # Manually populate index memory then save to DB
    engine.indexer.add_document(PageDocument(url="http://example.com", content="hello world"))
    engine.save_index()
    assert engine.db_path.exists()
    
    # Clear and load
    new_engine = SearchEngine(data_dir=engine.data_dir)
    result = new_engine.load_index()
    
    assert result is True
    assert new_engine.is_loaded

    results = new_engine.find_query("hello")
    assert results == ["http://example.com"]


def test_find_query(engine: SearchEngine) -> None:
    engine.indexer.add_document(PageDocument(url="http://example.com/1", content="hello world hello"))
    engine.indexer.add_document(PageDocument(url="http://example.com/2", content="hello test"))
    engine.indexer.add_document(PageDocument(url="http://example.com/3", content="hello world hello world hello"))
    engine.save_index()

    # Single term
    results = engine.find_query("hello")
    # Should be ordered by frequency: /3 (freq=3), /1 (freq=2), /2 (freq=1)
    assert results == ["http://example.com/3", "http://example.com/1", "http://example.com/2"]

    # Multiple terms (AND logic)
    results = engine.find_query("hello world")
    assert results == ["http://example.com/3", "http://example.com/1"]

    # Term not found
    results = engine.find_query("missing")
    assert results == []

    # Case insensitive
    results = engine.find_query("HELLO")
    assert results == ["http://example.com/3", "http://example.com/1", "http://example.com/2"]

    # Stop words are ignored during search
    results = engine.find_query("hello the world")
    assert results == ["http://example.com/3", "http://example.com/1"]

    # Stemming matches variant suffixes
    engine.indexer.add_document(PageDocument(url="http://example.com/4", content="running fast"))
    engine.save_index()
    results = engine.find_query("run")
    assert results == ["http://example.com/4"]


def test_print_term(engine: SearchEngine, capsys) -> None:
    engine.indexer.add_document(PageDocument(url="http://example.com/1", content="hello world hello"))
    engine.save_index()

    engine.print_term("hello")
    captured = capsys.readouterr()
    
    assert "hello (IDF:" in captured.out
    assert "http://example.com/1" in captured.out
    assert "frequency: 2" in captured.out
    assert "score:" in captured.out

    engine.print_term("missing")
    captured = capsys.readouterr()
    assert "No matches for 'missing'." in captured.out
