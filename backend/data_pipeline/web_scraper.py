"""
Polite & Robots.txt-Compliant Web Scraper for OpenSource Finder
Implements Lecture 5 concepts:
- HTTP request/response handling (headers, descriptive User-Agent)
- HTTP status codes recognition (200, 401/403 forbidden, 404 not found, 429 rate limit backoff, 5xx)
- Programmatic robots.txt verification via urllib.robotparser.RobotFileParser
- Politeness: crawl-delay enforcement, request timeouts, and respectful headers
- HTML parsing & CSS selector extraction using BeautifulSoup
"""

import time
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

USER_AGENT = "OpenSourceFinder-Bot/1.0 (+http://localhost:8000; educational academic research)"


class WebScraper:
    """
    Scrapes web documents politely while strictly honoring robots.txt and HTTP status codes.
    """

    def __init__(self, polite_delay_seconds: float = 1.0, timeout: int = 15):
        self.polite_delay = polite_delay_seconds
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        })
        self._robots_cache: Dict[str, RobotFileParser] = {}

    def get_robots_parser(self, url: str) -> Optional[RobotFileParser]:
        """
        Fetches and caches robots.txt for the host of given URL (Lecture 5, Slide 14).
        Uses urllib.robotparser.RobotFileParser.
        """
        parsed = urlparse(url)
        host_key = f"{parsed.scheme}://{parsed.netloc}"

        if host_key in self._robots_cache:
            return self._robots_cache[host_key]

        robots_url = f"{host_key}/robots.txt"
        rp = RobotFileParser()
        try:
            rp.set_url(robots_url)
            rp.read()
            self._robots_cache[host_key] = rp
            return rp
        except Exception as e:
            print(f"[Robots.txt Warning] Unable to parse {robots_url}: {e}. Assuming allowed.")
            return None

    def can_fetch(self, url: str) -> bool:
        """Checks if robots.txt allows OpenSourceFinder-Bot to fetch the URL."""
        rp = self.get_robots_parser(url)
        if rp is None:
            return True
        return rp.can_fetch(USER_AGENT, url) or rp.can_fetch("*", url)

    def fetch_page(self, url: str) -> Optional[str]:
        """
        Fetches raw HTML body while respecting status codes and robots.txt.
        Status codes handled (Lecture 5, Slide 7):
        - 200: OK -> return HTML
        - 401 / 403: Forbidden -> do not bypass (respect access controls)
        - 404: Not Found -> log and skip
        - 429: Too Many Requests -> back off and check Retry-After
        - 5xx: Server Error -> stop or retry cautiously
        """
        # 1. Verify robots.txt permission
        if not self.can_fetch(url):
            print(f"[Scraper] Disallowed by robots.txt: {url}")
            return None

        # 2. Politeness delay
        time.sleep(self.polite_delay)

        try:
            response = self.session.get(url, timeout=self.timeout)

            # 3. Handle Status Codes
            if response.status_code == 200:
                return response.text
            elif response.status_code in (401, 403):
                print(f"[Scraper 401/403] Authentication required or forbidden: {url} -> Skipping.")
                return None
            elif response.status_code == 404:
                print(f"[Scraper 404] Page not found: {url} -> Skipping.")
                return None
            elif response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 10))
                print(f"[Scraper 429] Rate limit hit. Backing off for {retry_after}s...")
                time.sleep(retry_after)
                return None
            elif response.status_code >= 500:
                print(f"[Scraper 5xx] Server error ({response.status_code}) on {url} -> Skipping.")
                return None
            else:
                print(f"[Scraper HTTP {response.status_code}] Unexpected status for {url}")
                return None

        except requests.RequestException as err:
            print(f"[Scraper Error] Network error fetching {url}: {err}")
            return None

    def parse_repository_html(self, html: str, base_url: str) -> Dict[str, Any]:
        """
        Extracts structured fields from HTML using BeautifulSoup & CSS Selectors (Lecture 5, Slides 8-10):
        - Title / heading
        - Description meta / paragraph
        - Outgoing hyperlinks (for web graph)
        """
        soup = BeautifulSoup(html, "html.parser")

        # 1. Title / Name extraction
        title_tag = soup.select_one("title")
        title = title_tag.get_text(strip=True) if title_tag else ""

        # 2. Meta description or main paragraph
        meta_desc = soup.select_one("meta[name='description']")
        description = meta_desc.get("content", "").strip() if meta_desc else ""
        if not description:
            p_tag = soup.select_one("article p, main p, p")
            description = p_tag.get_text(strip=True) if p_tag else ""

        # 3. Extract outgoing links for web graph construction
        outgoing_links: List[str] = []
        for a in soup.select("a[href]"):
            href = a.get("href", "").strip()
            if not href or href.startswith("javascript:") or href.startswith("mailto:"):
                continue
            # Resolve relative link against base URL (Lecture 6, Slide 8)
            resolved_url = urljoin(base_url, href)
            # Strip fragment identifier (#top, etc.)
            parsed = urlparse(resolved_url)
            clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
            if parsed.query:
                clean_url += f"?{parsed.query}"
            outgoing_links.append(clean_url)

        return {
            "title": title,
            "description": description[:300],
            "outgoing_links": outgoing_links[:50],
        }


# Global instance
web_scraper = WebScraper()

if __name__ == "__main__":
    scraper = WebScraper()
    test_url = "https://en.wikipedia.org/robots.txt"
    print(f"Testing robots.txt parser on {test_url}...")
    can_fetch_api = scraper.can_fetch("https://en.wikipedia.org/api/rest_v1/")
    print(f"Can fetch Wikipedia API: {can_fetch_api}")
