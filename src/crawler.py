"""Website crawler for quotes.toscrape.com.

The crawler follows pagination links within the target site and returns the
visible text needed by the indexer. It enforces the coursework politeness
window before each request after the first one.
"""

from __future__ import annotations

from dataclasses import dataclass
from time import monotonic, sleep
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


DEFAULT_BASE_URL = "https://quotes.toscrape.com/"
DEFAULT_POLITENESS_SECONDS = 6.0


@dataclass(frozen=True)
class Page:
    """A crawled page with its URL and extracted visible text."""

    url: str
    title: str
    text: str


class Crawler:
    """Crawl pages from one website while respecting a politeness window."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        politeness_seconds: float = DEFAULT_POLITENESS_SECONDS,
        timeout_seconds: float = 10.0,
        session: requests.Session | None = None,
        sleep_func: Callable[[float], None] = sleep,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self.base_url = self._normalise_url(base_url)
        self.politeness_seconds = politeness_seconds
        self.timeout_seconds = timeout_seconds
        self.session = session or requests.Session()
        if hasattr(self.session, "headers"):
            self.session.headers.update({"User-Agent": "XJCO3011 coursework crawler"})
        self.sleep_func = sleep_func
        self.clock = clock
        self._last_request_at: float | None = None

    def crawl(self, max_pages: int | None = None) -> list[Page]:
        """Crawl the target website and return pages in visit order."""

        to_visit = [self.base_url]
        visited: set[str] = set()
        pages: list[Page] = []

        while to_visit:
            if max_pages is not None and len(pages) >= max_pages:
                break

            url = to_visit.pop(0)
            if url in visited or not self._same_site(url):
                continue

            visited.add(url)
            try:
                html = self._fetch(url)
            except requests.RequestException as exc:
                print(f"Warning: failed to fetch {url}: {exc}")
                continue

            soup = BeautifulSoup(html, "html.parser")
            pages.append(self._extract_page(url, soup))

            for link in self._pagination_links(url, soup):
                if link not in visited and link not in to_visit:
                    to_visit.append(link)

        return pages

    def _fetch(self, url: str) -> str:
        try:
            return self._request(url)
        except (requests.exceptions.ConnectionError, requests.exceptions.SSLError) as exc:
            fallback_url = self._http_fallback(url)
            if fallback_url is None:
                raise
            print(f"Warning: HTTPS request failed for {url}; retrying as {fallback_url}: {exc}")
            return self._request(fallback_url)

    def _request(self, url: str) -> str:
        self._wait_if_needed()
        try:
            response = self.session.get(url, timeout=self.timeout_seconds)
        finally:
            self._last_request_at = self.clock()
        response.raise_for_status()
        return response.text

    def _wait_if_needed(self) -> None:
        if self._last_request_at is None:
            return

        elapsed = self.clock() - self._last_request_at
        remaining = self.politeness_seconds - elapsed
        if remaining > 0:
            self.sleep_func(remaining)

    def _pagination_links(self, current_url: str, soup: BeautifulSoup) -> list[str]:
        links: list[str] = []
        for anchor in soup.select("li.next a[href]"):
            href = anchor.get("href")
            if not href:
                continue

            absolute = self._normalise_url(urljoin(current_url, href))
            if self._same_site(absolute):
                links.append(absolute)
        return links

    def _extract_page(self, url: str, soup: BeautifulSoup) -> Page:
        title = soup.title.get_text(" ", strip=True) if soup.title else url
        text = soup.get_text(" ", strip=True)
        return Page(url=url, title=title, text=text)

    def _same_site(self, url: str) -> bool:
        base = urlparse(self.base_url)
        candidate = urlparse(url)
        return candidate.scheme in {"http", "https"} and candidate.netloc == base.netloc

    @staticmethod
    def _normalise_url(url: str) -> str:
        parsed = urlparse(url)
        path = parsed.path or "/"
        if not path.endswith("/") and "." not in path.rsplit("/", 1)[-1]:
            path += "/"
        return parsed._replace(path=path, fragment="", query="").geturl()

    @staticmethod
    def _http_fallback(url: str) -> str | None:
        parsed = urlparse(url)
        if parsed.scheme != "https":
            return None
        return parsed._replace(scheme="http").geturl()
