
import json
from collections import Counter, defaultdict
from pathlib import Path


# Input and output locations
INPUT_FILE = Path("data/processed/repositories_preprocessed.json")
OUTPUT_FILE = Path("data/processed/inverted_index.json")


def build_inverted_index():

    # Load preprocessed repositories
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        repositories = json.load(file)

    # Each term maps to repositories and their term frequencies
    inverted_index = defaultdict(dict)

    # Store information about each document
    documents = {}

    for repo in repositories:

        # Use GitHub repository name as document ID
        doc_id = repo["full_name"]

        # Get preprocessed tokens
        tokens = repo.get("processed_tokens", [])

        # Count how often each term appears in this repository
        term_frequencies = Counter(tokens)

        # Add terms to the inverted index
        for term, frequency in term_frequencies.items():
            inverted_index[term][doc_id] = frequency

        # Store document information
        documents[doc_id] = {
            "name": repo.get("name"),
            "full_name": doc_id,
            "description": repo.get("description"),
            "language": repo.get("language"),
            "topics": repo.get("topics", []),
            "stars": repo.get("stars", 0),
            "url": repo.get("url"),
            "category": repo.get("category"),
            "document_length": len(tokens)
        }

    # Convert defaultdict into a regular dictionary
    inverted_index = dict(inverted_index)

    # Create the complete index structure
    index_data = {
        "total_documents": len(documents),
        "vocabulary_size": len(inverted_index),
        "index": inverted_index,
        "documents": documents
    }

    # Save the index
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            index_data,
            file,
            indent=4,
            ensure_ascii=False
        )

    # Display report
    print("=" * 45)
    print("INVERTED INDEX REPORT")
    print("=" * 45)
    print(f"Total documents: {len(documents)}")
    print(f"Vocabulary size: {len(inverted_index)}")
    print(f"Total indexed terms: {sum(len(postings) for postings in inverted_index.values())}")
    print(f"Saved to: {OUTPUT_FILE}")
    print("=" * 45)


if __name__ == "__main__":
    build_inverted_index()
