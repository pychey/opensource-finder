
import json
from pathlib import Path

from backend.retrieval.tfidf import TFIDFRetrieval
from backend.retrieval.bm25 import BM25Retrieval
from backend.retrieval.dense_retrieval import DenseRetrieval
from backend.retrieval.hybrid_retrieval import HybridRetrieval

PROJECT_ROOT = Path(__file__).resolve().parents[2]
QUERY_FILE = PROJECT_ROOT / "backend" / "evaluation" / "test_queries.json"

TOP_K = 10


def show_results(model_name, results, documents):
    print(f"\n{'=' * 65}")
    print(model_name)
    print("=" * 65)

    for rank, (doc_id, score) in enumerate(results, start=1):
        repo = documents[doc_id]

        print(f"\n{rank}. {repo['full_name']}")
        print(f"   Score: {score:.4f}")
        print(f"   Description: {repo.get('description', 'No description')}")


def main():
    with open(QUERY_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    queries = data["queries"]

    print("Loading retrieval models...")

    tfidf = TFIDFRetrieval()
    bm25 = BM25Retrieval()
    dense = DenseRetrieval()
    hybrid = HybridRetrieval()

    models = [
        ("TF-IDF", tfidf),
        ("BM25", bm25),
        ("DENSE E5", dense),
        ("HYBRID RRF", hybrid)
    ]

    for item in queries:
        query = item["query"]

        print("\n\n" + "#" * 75)
        print(f"QUERY: {query}")
        print("#" * 75)

        for model_name, model in models:
            results = model.search(query, top_k=TOP_K)

            show_results(
                model_name,
                results,
                model.documents
            )


if __name__ == "__main__":
    main()
