
import json
from collections import Counter
from pathlib import Path

# Locate the collected dataset
dataset_path = Path("data/raw/repositories.json")

# Load the JSON file
with open(dataset_path, "r", encoding="utf-8") as file:
    repositories = json.load(file)

print("=" * 50)
print("DATASET INSPECTION REPORT")
print("=" * 50)

# 1. Total repositories
print(f"\nTotal repositories: {len(repositories)}")

# 2. Count repositories by category
print("\n--- Repositories by Category ---")
category_counts = Counter(
    repo.get("category", "Unknown") for repo in repositories
)

for category, count in category_counts.items():
    print(f"{category}: {count}")

# 3. Check missing information
missing_description = sum(
    not repo.get("description") for repo in repositories
)

missing_readme = sum(
    not repo.get("readme") for repo in repositories
)

missing_language = sum(
    not repo.get("language") for repo in repositories
)

print("\n--- Missing Information ---")
print(f"Missing descriptions: {missing_description}")
print(f"Missing README files: {missing_readme}")
print(f"Missing programming languages: {missing_language}")

# 4. Check duplicate repositories
repository_names = [
    repo.get("full_name") for repo in repositories
]

duplicate_count = len(repository_names) - len(set(repository_names))

print("\n--- Duplicate Check ---")
print(f"Duplicate repositories: {duplicate_count}")

# 5. Check README lengths
readme_lengths = [
    len(repo.get("readme") or "") for repo in repositories
]

if readme_lengths:
    average_length = sum(readme_lengths) / len(readme_lengths)

    print("\n--- README Statistics ---")
    print(f"Average README length: {average_length:.0f} characters")
    print(f"Shortest README: {min(readme_lengths)} characters")
    print(f"Longest README: {max(readme_lengths)} characters")

# 6. Display one sample repository
print("\n--- Sample Repository ---")

if repositories:
    sample = repositories[0]

    print(f"Name: {sample.get('full_name')}")
    print(f"Description: {sample.get('description')}")
    print(f"Language: {sample.get('language')}")
    print(f"Topics: {sample.get('topics')}")
    print(f"Stars: {sample.get('stars')}")
    print(f"README length: {len(sample.get('readme') or '')} characters")

print("\nInspection completed!")
