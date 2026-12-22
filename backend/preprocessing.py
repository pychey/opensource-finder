
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer
from nltk.tokenize import wordpunct_tokenize


# File locations
INPUT_FILE = Path("data/processed/repositories_cleaned.json")
OUTPUT_FILE = Path("data/processed/repositories_preprocessed.json")


# Initialize NLP tools
stemmer = PorterStemmer()
stop_words = set(stopwords.words("english"))


def clean_text(text):
    """
    Remove Markdown, HTML, URLs, and unnecessary symbols.
    """

    if not text:
        return ""

    # Remove HTML tags
    text = BeautifulSoup(text, "html.parser").get_text(" ")

    # Remove Markdown image syntax
    text = re.sub(r"!\[.*?\]\(.*?\)", " ", text)

    # Keep link text but remove URLs
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)

    # Remove remaining URLs
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)

    # Remove code blocks
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)

    # Remove inline code formatting
    text = re.sub(r"`([^`]*)`", r"\1", text)

    # Remove Markdown headings and formatting symbols
    text = re.sub(r"[#*_~>|]", " ", text)

    # Convert to lowercase
    text = text.lower()

    # Keep letters and numbers
    text = re.sub(r"[^a-z0-9\s]", " ", text)

    # Remove extra whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text


def preprocess_text(text):
    """
    Tokenize, remove stop words, and apply stemming.
    """

    cleaned_text = clean_text(text)

    # Split text into tokens
    tokens = wordpunct_tokenize(cleaned_text)

    processed_tokens = []

    for token in tokens:

        # Ignore stop words and very short tokens
        if token in stop_words or len(token) < 2:
            continue

        # Apply stemming
        stemmed_token = stemmer.stem(token)

        processed_tokens.append(stemmed_token)

    return processed_tokens


def preprocess_dataset():
    # Load cleaned repositories
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        repositories = json.load(file)

    processed_repositories = []

    for repo in repositories:

        # Combine searchable repository information
        combined_text = " ".join([
            repo.get("name") or "",
            repo.get("description") or "",
            " ".join(repo.get("topics") or []),
            repo.get("readme") or ""
        ])

        # Process the combined text
        tokens = preprocess_text(combined_text)

        # Keep original repository information
        processed_repo = repo.copy()

        # Add searchable tokens
        processed_repo["processed_tokens"] = tokens

        # Save a combined searchable text field
        processed_repo["processed_text"] = " ".join(tokens)

        processed_repositories.append(processed_repo)

    # Save processed dataset
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            processed_repositories,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("=" * 45)
    print("TEXT PREPROCESSING REPORT")
    print("=" * 45)
    print(f"Repositories processed: {len(processed_repositories)}")
    print(f"Saved to: {OUTPUT_FILE}")
    print("=" * 45)


if __name__ == "__main__":
    preprocess_dataset()
