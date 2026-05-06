from __future__ import annotations

import pytest
from indexer import Indexer, PageDocument, TermStats


@pytest.fixture
def indexer() -> Indexer:
    return Indexer()


def test_tokenize(indexer: Indexer) -> None:
    text = "Hello, world! This is a test-case."
    tokens = indexer.tokenize(text)
    assert tokens == ["Hello", "world", "This", "is", "a", "test", "case"]


def test_normalize(indexer: Indexer) -> None:
    assert indexer.normalize(" Hello ") == "hello"
    assert indexer.normalize("WORLD") == "world"


def test_add_document(indexer: Indexer) -> None:
    doc = PageDocument(
        url="http://example.com/1",
        title="Test Page",
        content="hello world Hello"
    )
    indexer.add_document(doc)
    
    # "hello" should appear twice, at positions 0 and 2
    assert "hello" in indexer.index
    stats_hello = indexer.index["hello"]["http://example.com/1"]
    assert stats_hello.frequency == 2
    assert stats_hello.positions == [0, 2]

    # "world" should appear once, at position 1
    assert "world" in indexer.index
    stats_world = indexer.index["world"]["http://example.com/1"]
    assert stats_world.frequency == 1
    assert stats_world.positions == [1]


def test_build(indexer: Indexer) -> None:
    docs = [
        PageDocument(url="http://example.com/1", content="hello world"),
        PageDocument(url="http://example.com/2", content="hello test"),
    ]
    index = indexer.build(docs)
    
    assert "hello" in index
    assert len(index["hello"]) == 2
    assert "http://example.com/1" in index["hello"]
    assert "http://example.com/2" in index["hello"]
    
    assert "world" in index
    assert len(index["world"]) == 1
    
    assert "test" in index
    assert len(index["test"]) == 1


def test_serializable_roundtrip(indexer: Indexer) -> None:
    doc = PageDocument(url="http://example.com", content="hello world hello")
    indexer.add_document(doc)
    
    serialized = indexer.to_serializable()
    assert "hello" in serialized
    assert serialized["hello"]["http://example.com"]["frequency"] == 2
    assert serialized["hello"]["http://example.com"]["positions"] == [0, 2]
    
    new_indexer = Indexer()
    new_indexer.from_serializable(serialized)
    
    assert "hello" in new_indexer.index
    stats = new_indexer.index["hello"]["http://example.com"]
    assert isinstance(stats, TermStats)
    assert stats.frequency == 2
    assert stats.positions == [0, 2]
