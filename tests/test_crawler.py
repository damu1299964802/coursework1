import requests

from src.crawler import Crawler


class FakeResponse:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, pages):
        self.pages = pages
        self.requested_urls = []

    def get(self, url, timeout):
        self.requested_urls.append(url)
        return FakeResponse(self.pages[url])


class FallbackSession(FakeSession):
    def get(self, url, timeout):
        self.requested_urls.append(url)
        if url.startswith("https://"):
            raise requests.exceptions.SSLError("test SSL failure")
        return FakeResponse(self.pages[url])


def test_crawler_follows_site_links_and_extracts_text():
    pages = {
        "https://quotes.toscrape.com/": """
            <html><head><title>Quotes</title></head>
            <body><div class="quote">First quote</div><li class="next"><a href="/page/2/">Next</a></li></body></html>
        """,
        "https://quotes.toscrape.com/page/2/": """
            <html><head><title>Quotes page 2</title></head>
            <body><div class="quote">Second quote</div></body></html>
        """,
    }
    session = FakeSession(pages)
    sleeps = []
    current_time = [100.0]

    def fake_clock():
        return current_time[0]

    def fake_sleep(seconds):
        sleeps.append(seconds)
        current_time[0] += seconds

    crawler = Crawler(
        session=session,
        politeness_seconds=6.0,
        sleep_func=fake_sleep,
        clock=fake_clock,
    )

    crawled_pages = crawler.crawl()

    assert [page.url for page in crawled_pages] == [
        "https://quotes.toscrape.com/",
        "https://quotes.toscrape.com/page/2/",
    ]
    assert "First quote" in crawled_pages[0].text
    assert "Second quote" in crawled_pages[1].text
    assert sleeps == [6.0]


def test_crawler_ignores_external_links():
    pages = {
        "https://quotes.toscrape.com/": """
            <html><body>
              <a href="https://example.com/page/">External</a>
              <li class="next"><a href="/page/2/">Internal</a></li>
            </body></html>
        """,
        "https://quotes.toscrape.com/page/2/": "<html><body>Internal page</body></html>",
    }
    session = FakeSession(pages)
    crawler = Crawler(session=session, politeness_seconds=0)

    crawler.crawl()

    assert "https://example.com/page/" not in session.requested_urls
    assert "https://quotes.toscrape.com/page/2/" in session.requested_urls


def test_crawler_retries_https_failure_over_http():
    pages = {"http://quotes.toscrape.com/": "<html><body>Fallback page</body></html>"}
    session = FallbackSession(pages)
    crawler = Crawler(session=session, politeness_seconds=0)

    crawled_pages = crawler.crawl()

    assert session.requested_urls == [
        "https://quotes.toscrape.com/",
        "http://quotes.toscrape.com/",
    ]
    assert crawled_pages[0].text == "Fallback page"
