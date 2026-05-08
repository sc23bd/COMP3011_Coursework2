from __future__ import annotations

import pytest
import responses
from pytest_mock import MockerFixture

from crawler import Crawler


@pytest.fixture
def crawler() -> Crawler:
    return Crawler(start_url="http://quotes.toscrape.com/", politeness_window_seconds=1)


def test_extract_text(crawler: Crawler) -> None:
    html = """
    <html>
        <head><title>Test</title><style>.hidden { display: none; }</style></head>
        <body>
            <div class="container">
                <div class="header-box">Boilerplate Header</div>
                <p>Hello <b>world</b></p>
                <div class="tags-box">Boilerplate Tags</div>
                <script>alert('test');</script>
            </div>
            <p>Outside container</p>
        </body>
    </html>
    """
    text = crawler.extract_text(html)
    # The crawler specifically looks for div.container first, and removes header-box/tags-box
    assert text == "Hello world"


def test_extract_title(crawler: Crawler) -> None:
    html = "<html><head><title> My Title </title></head><body></body></html>"
    assert crawler.extract_title(html) == "My Title"

    no_title_html = "<html><head></head><body></body></html>"
    assert crawler.extract_title(no_title_html) is None


def test_extract_links(crawler: Crawler) -> None:
    html = """
    <a href="/page/2/">Next</a>
    <a href="http://quotes.toscrape.com/author/albert-einstein/">Albert</a>
    <a href="http://otherdomain.com/bad">External</a>
    <a href="#section">Anchor</a>
    <a href="mailto:test@test.com">Mail</a>
    <a href="/page/2/">Duplicate</a>
    """
    links = crawler.extract_links(html, "http://quotes.toscrape.com/")
    
    assert links == [
        "http://quotes.toscrape.com/page/2/",
        "http://quotes.toscrape.com/author/albert-einstein/"
    ]


@responses.activate
def test_fetch(crawler: Crawler) -> None:
    responses.add(
        responses.GET,
        "http://quotes.toscrape.com/",
        body="<html>Hello</html>",
        status=200
    )
    
    html = crawler.fetch("http://quotes.toscrape.com/")
    assert html == "<html>Hello</html>"


@responses.activate
def test_crawl_politeness_and_queue(crawler: Crawler, mocker: MockerFixture) -> None:
    # Mock time.sleep to avoid actually waiting during tests
    mock_sleep = mocker.patch("time.sleep")
    
    # Page 1 has a link to Page 2
    responses.add(
        responses.GET,
        "http://quotes.toscrape.com/",
        body='<html><div class="container">First</div><a href="/page/2/">Next</a></html>',
        status=200
    )
    # Page 2 has a link back to Page 1 (should be ignored due to visited set)
    responses.add(
        responses.GET,
        "http://quotes.toscrape.com/page/2/",
        body='<html><div class="container">Second</div><a href="/">Back</a></html>',
        status=200
    )

    docs = crawler.crawl()
    
    assert len(docs) == 2
    assert docs[0].url == "http://quotes.toscrape.com/"
    assert docs[0].content == "First"
    assert docs[1].url == "http://quotes.toscrape.com/page/2/"
    assert docs[1].content == "Second"
    
    # The first fetch shouldn't sleep. The second fetch should sleep.
    assert mock_sleep.call_count == 1
    
    # Verify the argument to time.sleep was close to the politeness window (1 second)
    sleep_arg = mock_sleep.call_args[0][0]
    assert 0.0 <= sleep_arg <= 1.0


import requests

@responses.activate
def test_crawl_deduplicates_by_shortest_url(crawler: Crawler, mocker: MockerFixture) -> None:
    mocker.patch("time.sleep")
    
    # These two pages have identical text but different URLs and pagination links.
    # The volatile extract_features strips pagination, so the shingles will match perfectly.
    responses.add(
        responses.GET,
        "http://quotes.toscrape.com/tag/love/page/1",
        body='<html><div class="container">Duplicate text</div><ul class="pager"><li class="next"><a href="http://quotes.toscrape.com/tag/love">Next <span aria-hidden="true">→</span></a></li></ul></html>',
        status=200
    )
    responses.add(
        responses.GET,
        "http://quotes.toscrape.com/tag/love",
        body='<html><div class="container">Duplicate text</div><ul class="pager"><li class="next"><a href="http://quotes.toscrape.com/tag/love/page/1">Next <span aria-hidden="true">→</span></a></li></ul></html>',
        status=200
    )

    crawler.start_url = "http://quotes.toscrape.com/tag/love/page/1"
    docs = crawler.crawl()
    
    assert len(docs) == 1
    urls = [doc.url for doc in docs]
    assert "http://quotes.toscrape.com/tag/love" in urls
    assert "http://quotes.toscrape.com/tag/love/page/1" not in urls

@responses.activate
def test_crawl_handles_request_exception(crawler: Crawler) -> None:
    # Simulating a timeout/connection error using a requests exception
    responses.add(
        responses.GET,
        "http://quotes.toscrape.com/",
        body=requests.exceptions.ConnectionError("Connection timeout")
    )
    
    # Ensure it doesn't crash
    crawler.start_url = "http://quotes.toscrape.com/"
    docs = crawler.crawl()
    assert len(docs) == 0
