
import json
from pathlib import Path

# File locations
RAW_FILE = Path("data/raw/repositories.json")
OUTPUT_FILE = Path("data/processed/repositories_cleaned.json")

# Repositories reviewed and identified as irrelevant
EXCLUDED_REPOSITORIES = {
    # Previously reviewed repositories
    "Developer-Y/cs-video-courses",
    "binhnguyennus/awesome-scalability",
    "AllThingsSmitty/css-protips",
    "joshbuchea/HEAD",
    "thedaviddias/Front-End-Performance-Checklist",
    "P1xt/p1xt-guides",
    "AllThingsSmitty/must-watch-javascript",
    "jondot/awesome-react-native",
    "mlabonne/llm-course",
    "GitHubDaily/GitHubDaily",
    "backend-br/vagas",

    # Newly reviewed repositories
    "thedaviddias/Front-End-Design-Checklist",
    "AllThingsSmitty/must-watch-css",
    "AllThingsSmitty/jquery-tips-everyone-should-know",
    "ml-tooling/best-of-web-python",
    "Avik-Jain/100-Days-Of-ML-Code",
    "ashishpatel26/500-AI-Machine-learning-Deep-learning-Computer-vision-NLP-Projects-with-code",
    "cheatsnake/backend-cheats",
    "zhashkevych/awesome-backend",
    "AlloyTeam/Mars",

    # Additional repositories identified during manual review
    "thedaviddias/Front-End-Checklist",
    "greatfrontend/top-javascript-interview-questions",
    "Xtremilicious/projectlearn-project-based-learning",
    "hemanth/awesome-pwa",
    "Solido/awesome-flutter",
    "LeCoupa/awesome-cheatsheets",
    "ComposioHQ/awesome-claude-skills",
    "microsoft/ML-For-Beginners",
}


def clean_dataset():
    # Load original dataset
    with open(RAW_FILE, "r", encoding="utf-8") as file:
        repositories = json.load(file)

    # Keep repositories that are not in the exclusion list
    cleaned_repositories = [
        repo for repo in repositories
        if repo.get("full_name") not in EXCLUDED_REPOSITORIES
    ]

    # Create output directory if it doesn't exist
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    # Save cleaned dataset
    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            cleaned_repositories,
            file,
            indent=4,
            ensure_ascii=False
        )

    # Display cleaning report
    excluded_count = len(repositories) - len(cleaned_repositories)

    print("=" * 45)
    print("DATASET CLEANING REPORT")
    print("=" * 45)
    print(f"Original repositories: {len(repositories)}")
    print(f"Excluded repositories: {excluded_count}")
    print(f"Remaining repositories: {len(cleaned_repositories)}")
    print(f"Saved to: {OUTPUT_FILE}")
    print("=" * 45)


if __name__ == "__main__":
    clean_dataset()
