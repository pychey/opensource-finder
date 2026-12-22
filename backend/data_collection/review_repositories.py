
import json
from pathlib import Path

# File locations
RAW_FILE = Path("data/raw/repositories.json")
OUTPUT_FILE = Path("data/processed/repositories_review.json")

# Signals that may indicate a resource collection.
# These are review signals, NOT automatic exclusion rules.
RESOURCE_SIGNALS = [
    "awesome list",
    "list of resources",
    "curated list",
    "reading list",
    "video courses",
    "programming curricula",
    "collection of talks",
    "collection of tips",
    "interview questions",
    "tutorial collection",
    "ranked list",
    "project tutorials",
    "cheat sheet",
    "cheatsheet",
    "checklist",
]


def review_repositories():
    # Load original dataset
    with open(RAW_FILE, "r", encoding="utf-8") as file:
        repositories = json.load(file)

    review_items = []

    for repo in repositories:
        description = (repo.get("description") or "").lower()
        name = (repo.get("name") or "").lower()
        readme = (repo.get("readme") or "").lower()

        # Check for missing programming language
        missing_language = not repo.get("language")

        # Check repository name and description for resource signals
        matched_signals = [
            signal
            for signal in RESOURCE_SIGNALS
            if signal in name or signal in description
        ]

        # Include repository if either condition is true
        if missing_language or matched_signals:
            review_items.append({
                "full_name": repo.get("full_name"),
                "description": repo.get("description"),
                "language": repo.get("language"),
                "category": repo.get("category"),
                "topics": repo.get("topics"),
                "stars": repo.get("stars"),
                "url": repo.get("url"),
                "missing_language": missing_language,
                "matched_signals": sorted(matched_signals),
                "readme_preview": (repo.get("readme") or "")[:400],
            })

    # Save review report
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            review_items,
            file,
            indent=4,
            ensure_ascii=False,
        )

    # Display report
    print("=" * 55)
    print("REPOSITORY REVIEW REPORT")
    print("=" * 55)
    print(f"Repositories inspected: {len(repositories)}")
    print(f"Repositories needing review: {len(review_items)}")

    missing_count = sum(
        repo["missing_language"] for repo in review_items
    )

    resource_count = sum(
        bool(repo["matched_signals"]) for repo in review_items
    )

    print(f"Missing programming language: {missing_count}")
    print(f"Possible resource collections: {resource_count}")
    print(f"Saved to: {OUTPUT_FILE}")

    for index, repo in enumerate(review_items, start=1):
        print(f"\n[{index}] {repo['full_name']}")
        print(f"Description: {repo['description']}")
        print(f"Language: {repo['language']}")
        print(f"Missing language: {repo['missing_language']}")
        print(f"Resource signals: {repo['matched_signals']}")
        print(f"README preview: {repo['readme_preview'][:200]}")
        print("-" * 55)


if __name__ == "__main__":
    review_repositories()
