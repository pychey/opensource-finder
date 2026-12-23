
import os
import json
import time
import base64
from pathlib import Path

import requests
from dotenv import load_dotenv
from requests.exceptions import RequestException

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

BASE_URL = "https://api.github.com"

HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

if GITHUB_TOKEN:
    HEADERS["Authorization"] = f"Bearer {GITHUB_TOKEN}"


# Each category has several focused searches to improve topic coverage.
CATEGORIES = {
    "web_development": [
        "topic:web-development",
        "topic:frontend",
        "topic:react",
        "topic:vue",
        "topic:angular",
        "topic:nextjs",
    ],
    "mobile_development": [
        "topic:mobile",
        "topic:android",
        "topic:ios",
        "topic:flutter",
        "topic:react-native",
    ],
    "ai_machine_learning": [
        "topic:machine-learning",
        "topic:artificial-intelligence",
        "topic:deep-learning",
        "topic:natural-language-processing",
        "topic:computer-vision",
        "topic:llm",
    ],
    "backend_development": [
        "topic:backend",
        "topic:api",
        "topic:server",
        "topic:django",
        "topic:fastapi",
        "topic:spring-boot",
    ],
    "developer_tools": [
        "topic:developer-tools",
        "topic:cli",
        "topic:devtools",
        "topic:testing",
        "topic:code-editor",
        "topic:automation",
    ],
}

OUTPUT_DIR = Path("data/raw")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "repositories.json"

# Start with a small test collection.
PER_PAGE = 30
MAX_PAGES_PER_QUERY = 2

REQUEST_TIMEOUT = 30
REQUEST_DELAY = 0.2
MAX_RETRIES = 5


def request_with_retry(url, params=None):
    """
    Send a GitHub API request with retry handling.

    Handles rate limits, temporary server errors,
    and network-related request failures.
    """

    for attempt in range(MAX_RETRIES):
        try:
            response = requests.get(
                url,
                headers=HEADERS,
                params=params,
                timeout=REQUEST_TIMEOUT,
            )

            # Handle GitHub API rate limits.
            if response.status_code in (403, 429):
                remaining = response.headers.get(
                    "X-RateLimit-Remaining"
                )
                reset_time = response.headers.get(
                    "X-RateLimit-Reset"
                )

                is_rate_limited = (
                    response.status_code == 429
                    or remaining == "0"
                    or "rate limit" in response.text.lower()
                )

                if is_rate_limited:
                    if reset_time:
                        wait_time = max(
                            int(reset_time) - int(time.time()) + 2,
                            1,
                        )
                    else:
                        wait_time = min(60 * (attempt + 1), 300)

                    print(
                        f"Rate limited. Waiting {wait_time} seconds..."
                    )
                    time.sleep(wait_time)
                    continue

            # Retry temporary server errors.
            if response.status_code in (500, 502, 503, 504):
                wait_time = 2 ** attempt
                print(
                    f"GitHub server error "
                    f"({response.status_code}). "
                    f"Retrying in {wait_time}s..."
                )
                time.sleep(wait_time)
                continue

            response.raise_for_status()
            return response

        except RequestException as error:
            if attempt == MAX_RETRIES - 1:
                raise

            wait_time = 2 ** attempt
            print(
                f"Request failed: {error}. "
                f"Retrying in {wait_time}s..."
            )
            time.sleep(wait_time)

    raise RuntimeError(f"Request failed after {MAX_RETRIES} attempts: {url}")


def load_existing_repositories():
    """Load the existing raw dataset to avoid overwriting it."""

    if not OUTPUT_FILE.exists():
        return {}

    try:
        with open(OUTPUT_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        repositories = {}

        for repo in data:
            full_name = repo.get("full_name")

            if full_name:
                repositories[full_name.lower()] = repo

        print(
            f"Loaded {len(repositories)} existing repositories."
        )
        return repositories

    except (json.JSONDecodeError, OSError) as error:
        raise RuntimeError(
            f"Could not safely load existing dataset: {error}"
        ) from error


def search_repositories(query, page=1, per_page=PER_PAGE):
    """Search one page of GitHub repositories."""

    url = f"{BASE_URL}/search/repositories"

    params = {
        "q": f"{query} fork:false archived:false",
        "sort": "stars",
        "order": "desc",
        "per_page": per_page,
        "page": page,
    }

    response = request_with_retry(url, params=params)
    data = response.json()

    return data.get("items", [])


def get_readme(full_name):
    """Fetch and decode a repository README."""

    url = f"{BASE_URL}/repos/{full_name}/readme"

    response = request_with_retry(url)

    content = response.json().get("content", "")
    encoding = response.json().get("encoding", "")

    if encoding == "base64":
        return base64.b64decode(content).decode(
            "utf-8",
            errors="replace",
        )

    return ""


def build_repository_record(item, category):
    """Convert GitHub API data into the existing project format."""

    return {
        "id": item["id"],
        "name": item["name"],
        "full_name": item["full_name"],
        "description": item.get("description"),
        "readme": "",
        "language": item.get("language"),
        "topics": item.get("topics", []),
        "stars": item.get("stargazers_count", 0),
        "url": item["html_url"],
        "category": category,
    }


def save_repositories(repositories):
    """Save the merged dataset as JSON."""

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    temporary_file = OUTPUT_FILE.with_suffix(".tmp")

    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(
            list(repositories.values()),
            file,
            indent=2,
            ensure_ascii=False,
        )

    temporary_file.replace(OUTPUT_FILE)


def collect_repositories():
    """Collect repositories and merge them with the existing dataset."""

    repositories = load_existing_repositories()

    initial_count = len(repositories)
    new_count = 0
    readme_count = 0

    for category, queries in CATEGORIES.items():
        print(f"\n{'=' * 50}")
        print(f"Collecting category: {category}")
        print(f"{'=' * 50}")

        for query in queries:
            print(f"\nSearch query: {query}")

            for page in range(1, MAX_PAGES_PER_QUERY + 1):
                print(f"Page {page}/{MAX_PAGES_PER_QUERY}")

                try:
                    items = search_repositories(
                        query=query,
                        page=page,
                    )

                except (RequestException, RuntimeError) as error:
                    print(f"Search failed: {error}")
                    break

                if not items:
                    print("No more results for this query.")
                    break

                for item in items:
                    full_name = item.get("full_name")

                    if not full_name:
                        continue

                    key = full_name.lower()

                    # Do not collect the same repository twice.
                    if key in repositories:
                        continue

                    repo = build_repository_record(item, category)

                    print(f"New repository: {full_name}")

                    # Save the basic repository record first.
                    repositories[key] = repo
                    new_count += 1

                    # A README failure should not discard the repo.
                    try:
                        readme = get_readme(full_name)
                        repo["readme"] = readme

                        if readme:
                            readme_count += 1

                    except (RequestException, RuntimeError) as error:
                        print(
                            f"README unavailable for {full_name}: {error}"
                        )

                    time.sleep(REQUEST_DELAY)

                # Save progress after each search page.
                save_repositories(repositories)

                # GitHub Search API returns at most 1,000 results
                # for a search query, so stay within that limit.
                if len(items) < PER_PAGE:
                    break

    # Final save.
    save_repositories(repositories)

    final_count = len(repositories)

    print(f"\n{'=' * 50}")
    print("COLLECTION COMPLETED")
    print(f"{'=' * 50}")
    print(f"Existing repositories: {initial_count}")
    print(f"New repositories added: {new_count}")
    print(f"Repositories with README fetched: {readme_count}")
    print(f"Total raw repositories: {final_count}")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    collect_repositories()
