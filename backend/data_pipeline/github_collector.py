"""
GitHub Repository Data Collector for OpenSource Finder
Implements star-slicing pagination, rate limit tracking, and incremental JSONL persistence.
"""

import argparse
import base64
import json
import time
from datetime import datetime
from typing import Dict, List, Optional, Set

import requests

from backend.config import GITHUB_TOKEN
from backend.config import RAW_DIR as OUTPUT_DIR
from backend.config import RAW_REPOS_FILE as RAW_JSONL_FILE

BASE_URL = "https://api.github.com"

HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "OpenSourceFinder-Collector/1.0",
}

if GITHUB_TOKEN:
    HEADERS["Authorization"] = f"Bearer {GITHUB_TOKEN}"

# Comprehensive topics per category to retrieve 600-1000 repositories each
CATEGORY_TOPICS: Dict[str, List[str]] = {
    "web_development": [
        "web-development",
        "react",
        "vue",
        "angular",
        "frontend",
        "fullstack",
        "nextjs",
        "svelte",
    ],
    "mobile_development": [
        "mobile",
        "flutter",
        "react-native",
        "android",
        "ios",
        "swift",
        "kotlin",
        "kmp",
    ],
    "ai_machine_learning": [
        "machine-learning",
        "deep-learning",
        "llm",
        "computer-vision",
        "nlp",
        "generative-ai",
        "rag",
        "transformers",
    ],
    "backend_development": [
        "backend",
        "fastapi",
        "spring-boot",
        "microservices",
        "django",
        "nodejs",
        "golang",
        "graphql",
    ],
    "developer_tools": [
        "developer-tools",
        "cli",
        "devops",
        "docker",
        "kubernetes",
        "testing",
        "automation",
        "monitoring",
    ],
}

# Star tiers to slice large search spaces without hitting GitHub's 1000 items cap
STAR_TIERS = [
    ">5000",
    "2000..5000",
    "800..1999",
    "300..799",
    "100..299",
]


def check_rate_limit(response: requests.Response) -> None:
    """Inspects GitHub rate limit headers and sleeps if approaching limit."""
    remaining = int(response.headers.get("X-RateLimit-Remaining", 100))
    reset_time = int(response.headers.get("X-RateLimit-Reset", 0))

    if remaining <= 2:
        now = int(time.time())
        sleep_seconds = max(reset_time - now + 2, 5)
        print(f"\n[Rate Limit Warning] Only {remaining} requests left. Pausing for {sleep_seconds} seconds...")
        time.sleep(sleep_seconds)


def get_existing_ids() -> Set[str]:
    """Loads existing full_names from repositories.jsonl to avoid duplicates."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    existing: Set[str] = set()

    if RAW_JSONL_FILE.exists():
        with open(RAW_JSONL_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        record = json.loads(line)
                        if "full_name" in record:
                            existing.add(record["full_name"])
                    except json.JSONDecodeError:
                        continue

    return existing


def search_repositories(topic: str, star_range: str, page: int = 1, per_page: int = 50) -> List[dict]:
    """Queries GitHub REST API /search/repositories with topic and star range."""
    url = f"{BASE_URL}/search/repositories"
    query = f"topic:{topic} stars:{star_range} fork:false archived:false"
    params = {
        "q": query,
        "sort": "stars",
        "order": "desc",
        "per_page": per_page,
        "page": page,
    }

    response = requests.get(url, headers=HEADERS, params=params, timeout=30)
    check_rate_limit(response)

    if response.status_code == 403 or response.status_code == 429:
        print("[Rate Limit Hit] GitHub returned 403/429. Sleeping 60s...")
        time.sleep(60)
        return []

    response.raise_for_status()
    return response.json().get("items", [])


def get_readme(full_name: str) -> str:
    """Fetches and decodes repository README from GitHub API."""
    url = f"{BASE_URL}/repos/{full_name}/readme"
    try:
        response = requests.get(url, headers=HEADERS, timeout=30)
        check_rate_limit(response)

        if response.status_code == 404:
            return ""

        response.raise_for_status()
        data = response.json()
        content = data.get("content", "")
        encoding = data.get("encoding", "")

        if encoding == "base64" and content:
            return base64.b64decode(content).decode("utf-8", errors="replace")
    except requests.RequestException as err:
        print(f"    [README Warning] Failed {full_name}: {err}")
    return ""


def collect_repositories(target_total: int = 3000, category_filter: Optional[str] = None) -> None:
    """Collects repositories in batches until target_total is met."""
    existing_repos = get_existing_ids()
    print(f"=== OpenSource Finder Data Collector ===")
    print(f"Token Configured: {'Yes' if GITHUB_TOKEN else 'No (Rate Limit: 60/hr. Set GITHUB_TOKEN in .env for 5,000/hr)'}")
    print(f"Existing Repositories: {len(existing_repos)}")
    print(f"Target Total: {target_total}")

    categories = (
        {category_filter: CATEGORY_TOPICS[category_filter]}
        if category_filter and category_filter in CATEGORY_TOPICS
        else CATEGORY_TOPICS
    )

    per_category_target = target_total // len(categories)

    with open(RAW_JSONL_FILE, "a", encoding="utf-8") as jsonl_out:
        for cat_name, topics in categories.items():
            print(f"\n--- Collecting Category: {cat_name} (Goal: ~{per_category_target}) ---")

            for topic in topics:
                if len(existing_repos) >= target_total:
                    break

                for star_range in STAR_TIERS:
                    if len(existing_repos) >= target_total:
                        break

                    for page in range(1, 4):  # top 3 pages per slice = 150 items
                        try:
                            items = search_repositories(topic, star_range, page=page, per_page=50)
                            if not items:
                                break

                            added_in_page = 0
                            for item in items:
                                full_name = item["full_name"]
                                if full_name in existing_repos:
                                    continue

                                readme_text = get_readme(full_name)

                                repo_record = {
                                    "id": item["id"],
                                    "name": item["name"],
                                    "full_name": full_name,
                                    "description": item.get("description") or "",
                                    "readme": readme_text,
                                    "language": item.get("language") or "Unknown",
                                    "topics": item.get("topics", []),
                                    "stars": item.get("stargazers_count", 0),
                                    "forks": item.get("forks_count", 0),
                                    "open_issues": item.get("open_issues_count", 0),
                                    "url": item.get("html_url", ""),
                                    "category": cat_name,
                                    "collected_at": datetime.utcnow().isoformat(),
                                }

                                jsonl_out.write(json.dumps(repo_record, ensure_ascii=False) + "\n")
                                jsonl_out.flush()

                                existing_repos.add(full_name)
                                added_in_page += 1
                                print(f"[{len(existing_repos)}/{target_total}] + {full_name} ({item.get('stargazers_count')} stars)")

                                time.sleep(0.3)  # Gentle pacing between README requests

                                if len(existing_repos) >= target_total:
                                    break

                            if added_in_page == 0:
                                break

                        except requests.RequestException as req_err:
                            print(f"[Query Error] topic={topic}, stars={star_range}, page={page}: {req_err}")
                            time.sleep(5)
                            break

    print(f"\nCollection process completed or paused. Total repositories now: {len(existing_repos)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OpenSource Finder Repository Collector")
    parser.add_argument("--target", type=int, default=3000, help="Target total number of repositories")
    parser.add_argument("--category", type=str, default=None, help="Filter by single category")

    args = parser.parse_args()
    collect_repositories(target_total=args.target, category_filter=args.category)
