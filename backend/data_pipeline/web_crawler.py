"""
Web Crawler & Frontier Engine for OpenSource Finder
Implements Lecture 6 concepts:
- Seeds: Initial repository URLs
- URL Frontier: Breadth-first search (FIFO queue)
- Seen Set: Normalized URLs already scheduled/visited
- URL Normalization: Resolve relative links, strip fragments (#top), clean query parameters
- Duplicate Detection: URL deduplication + Content hashing (MD5) to detect duplicate pages
- Spider Trap Protections: Depth limit, max fetch budget, host scope restrictions, and skipped URL logging
- Graph Output: Generates directed edges (source -> target) for Web Graph analysis
"""

import collections
import hashlib
import json
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urljoin, urlparse

from backend.config import CRAWL_GRAPH_FILE
from backend.data_pipeline.web_scraper import WebScraper


def normalize_url(raw_url: str, base_url: str = "") -> Optional[str]:
    """
    URL Normalization (Lecture 6, Slide 8):
    1. Resolve relative links against base URL
    2. Strip fragment identifiers (#heading, #top)
    3. Lowercase scheme and netloc
    """
    if not raw_url:
        return None

    if base_url:
        resolved = urljoin(base_url, raw_url)
    else:
        resolved = raw_url

    parsed = urlparse(resolved)
    if parsed.scheme not in ("http", "https"):
        return None

    # Strip fragments
    normalized = f"{parsed.scheme.lower()}://{parsed.netloc.lower()}{parsed.path.rstrip('/')}"
    if parsed.query:
        normalized += f"?{parsed.query}"

    return normalized


def hash_content(text: str) -> str:
    """Computes MD5 hash to detect duplicate content across different URLs (Lecture 6, Slide 9)."""
    return hashlib.md5(text.encode("utf-8")).hexdigest()


class WebCrawler:
    """
    Breadth-First Web Crawler with Frontier Queue, Seen Set, and Spider Trap Defenses.
    """

    def __init__(
        self,
        max_depth: int = 2,
        fetch_budget: int = 20,
        allowed_domains: Optional[List[str]] = None,
    ):
        self.max_depth = max_depth
        self.fetch_budget = fetch_budget
        self.allowed_domains = allowed_domains or ["github.com", "github.io"]
        self.scraper = WebScraper(polite_delay_seconds=0.2)

        # Frontier: FIFO queue storing (normalized_url, current_depth)
        self.frontier: collections.deque = collections.deque()
        # Seen set: Normalized URLs already scheduled (Lecture 6, Slide 3)
        self.seen_urls: Set[str] = set()
        # Content hashes: MD5 hashes of fetched text to skip duplicate content
        self.seen_content_hashes: Set[str] = set()
        # Directed graph edges: list of (source_url, target_url)
        self.directed_edges: List[Dict[str, str]] = []
        # Fetched pages metadata
        self.fetched_pages: Dict[str, Dict[str, Any]] = {}
        # Skipped URLs log for auditing gaps
        self.skipped_urls: List[Dict[str, str]] = []

    def is_in_scope(self, url: str) -> bool:
        """Enforces domain scope restrictions to avoid wandering off into spider traps."""
        parsed = urlparse(url)
        netloc = parsed.netloc.lower()
        return any(netloc == domain or netloc.endswith("." + domain) for domain in self.allowed_domains)

    def crawl(self, seed_urls: List[str]) -> Dict[str, Any]:
        """
        Executes the Breadth-First Crawler Loop (Lecture 6, Slide 4 & 6).
        """
        print(f"[Crawler] Initializing crawl with {len(seed_urls)} seeds. Depth Limit={self.max_depth}, Budget={self.fetch_budget}")

        # Add normalized seed URLs to frontier and mark seen
        for seed in seed_urls:
            norm_seed = normalize_url(seed)
            if norm_seed and norm_seed not in self.seen_urls:
                self.frontier.append((norm_seed, 0))
                self.seen_urls.add(norm_seed)

        fetched_count = 0

        while self.frontier and fetched_count < self.fetch_budget:
            current_url, depth = self.frontier.popleft()

            # Spider Trap Bound: Check depth limit
            if depth > self.max_depth:
                self.skipped_urls.append({"url": current_url, "reason": "exceeded_depth_limit"})
                continue

            # Check robots.txt permissions
            if not self.scraper.can_fetch(current_url):
                self.skipped_urls.append({"url": current_url, "reason": "disallowed_by_robots_txt"})
                continue

            print(f"[Crawler Depth {depth} | {fetched_count+1}/{self.fetch_budget}] Fetching: {current_url}")
            html = self.scraper.fetch_page(current_url)

            if not html:
                self.skipped_urls.append({"url": current_url, "reason": "fetch_failed_or_non_200"})
                continue

            # Duplicate Content Detection (Slide 9)
            content_hash = hash_content(html)
            if content_hash in self.seen_content_hashes:
                self.skipped_urls.append({"url": current_url, "reason": "duplicate_content_hash"})
                continue
            self.seen_content_hashes.add(content_hash)

            # Parse page and extract outgoing links
            parsed_data = self.scraper.parse_repository_html(html, base_url=current_url)
            self.fetched_pages[current_url] = {
                "title": parsed_data["title"],
                "description": parsed_data["description"],
                "depth": depth,
            }
            fetched_count += 1

            # Discover outgoing links and expand directed edges
            for raw_link in parsed_data["outgoing_links"]:
                norm_link = normalize_url(raw_link, base_url=current_url)
                if not norm_link:
                    continue

                # Record directed edge in web graph (source -> target)
                self.directed_edges.append({
                    "source": current_url,
                    "target": norm_link,
                })

                # Queue eligible unseen links if within domain scope
                if norm_link not in self.seen_urls:
                    if self.is_in_scope(norm_link):
                        self.seen_urls.add(norm_link)
                        self.frontier.append((norm_link, depth + 1))
                    else:
                        self.skipped_urls.append({"url": norm_link, "reason": "outside_domain_scope"})

        summary = {
            "seeds_count": len(seed_urls),
            "pages_fetched": len(self.fetched_pages),
            "edges_discovered": len(self.directed_edges),
            "unique_seen_urls": len(self.seen_urls),
            "skipped_urls_count": len(self.skipped_urls),
            "frontier_remaining": len(self.frontier),
        }

        # Save crawl graph
        CRAWL_GRAPH_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(CRAWL_GRAPH_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "summary": summary,
                "edges": self.directed_edges,
                "pages": self.fetched_pages,
            }, f, indent=2)

        print(f"[Crawler Completed] Fetched {summary['pages_fetched']} pages, discovered {summary['edges_discovered']} graph edges.")
        return summary


# Global instance
web_crawler = WebCrawler()

if __name__ == "__main__":
    crawler = WebCrawler(max_depth=1, fetch_budget=2)
    # Fast test with simulated or sample seeds
    test_seeds = ["https://github.com/flutter/flutter"]
    crawler.crawl(test_seeds)
