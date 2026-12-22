
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "repositories_cleaned.json"
)

QUERY_FILE = (
    PROJECT_ROOT
    / "backend"
    / "evaluation"
    / "test_queries.json"
)

with open(DATASET_FILE, "r", encoding="utf-8") as file:
    repositories = json.load(file)

with open(QUERY_FILE, "r", encoding="utf-8") as file:
    evaluation_data = json.load(file)

available_repositories = {
    repo["full_name"]: repo
    for repo in repositories
}

print("=" * 60)
print("RELEVANCE LABEL VALIDATION")
print("=" * 60)

missing = []

for item in evaluation_data["queries"]:
    print(f"\nQuery: {item['query']}")

    for full_name, grade in item["relevant_repositories"].items():

        if full_name not in available_repositories:
            print(f"  NOT FOUND: {full_name}")
            missing.append(full_name)
            continue

        repo = available_repositories[full_name]

        print(f"  FOUND: {full_name}")
        print(f"    Grade: {grade}")
        print(f"    Description: {repo.get('description')}")

print("\n" + "=" * 60)
print(f"Total queries: {len(evaluation_data['queries'])}")
print(f"Missing repository labels: {len(missing)}")
print("=" * 60)
