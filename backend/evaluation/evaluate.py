
import json
import math
from pathlib import Path

from backend.retrieval.tfidf import TFIDFRetrieval
from backend.retrieval.bm25 import BM25Retrieval
from backend.retrieval.dense_retrieval import DenseRetrieval
from backend.retrieval.hybrid_retrieval import HybridRetrieval


PROJECT_ROOT = Path(__file__).resolve().parents[2]
QUERY_FILE = PROJECT_ROOT / "backend" / "evaluation" / "test_queries.json"
RESULT_FILE = (
    PROJECT_ROOT
    / "backend"
    / "evaluation"
    / "evaluation_results.json"
)

TOP_K = 10


def precision_at_k(results, relevant, k):

    if k <= 0:
        return 0.0

    retrieved = [doc_id for doc_id, score in results[:k]]

    relevant_count = sum(
        1 for doc_id in retrieved
        if relevant.get(doc_id, 0) > 0
    )

    return relevant_count / k


def recall_at_k(results, relevant, k):
    """Calculate Recall@K."""

    total_relevant = sum(
        1 for grade in relevant.values()
        if grade > 0
    )

    if total_relevant == 0:
        return 0.0

    retrieved = [doc_id for doc_id, score in results[:k]]

    relevant_count = sum(
        1 for doc_id in retrieved
        if relevant.get(doc_id, 0) > 0
    )

    return relevant_count / total_relevant


def f1_score(precision, recall):
    """Calculate the harmonic mean of precision and recall."""

    if precision + recall == 0:
        return 0.0

    return 2 * precision * recall / (precision + recall)


def average_precision(results, relevant):

    total_relevant = sum(
        1 for grade in relevant.values()
        if grade > 0
    )

    if total_relevant == 0:
        return 0.0

    relevant_found = 0
    precision_sum = 0.0

    for rank, (doc_id, score) in enumerate(results, start=1):
        if relevant.get(doc_id, 0) > 0:
            relevant_found += 1
            precision_sum += relevant_found / rank

    return precision_sum / total_relevant


def dcg(results, relevant, k):
    """Calculate Discounted Cumulative Gain."""

    score = 0.0

    for rank, (doc_id, similarity) in enumerate(results[:k], start=1):
        relevance = relevant.get(doc_id, 0)
        score += (2 ** relevance - 1) / math.log2(rank + 1)

    return score


def ndcg_at_k(results, relevant, k):
    """Calculate Normalized Discounted Cumulative Gain."""

    actual_dcg = dcg(results, relevant, k)

    ideal_grades = sorted(
        relevant.values(),
        reverse=True
    )[:k]

    ideal_results = [
        (str(index), 0)
        for index in range(len(ideal_grades))
    ]

    ideal_relevance = {
        str(index): grade
        for index, grade in enumerate(ideal_grades)
    }

    ideal_dcg = dcg(ideal_results, ideal_relevance, k)

    if ideal_dcg == 0:
        return 0.0

    return actual_dcg / ideal_dcg


def get_relevant_doc_ids(model, relevant):
    """Map repository names to document IDs without losing missing judgments."""

    name_to_id = {}

    if isinstance(model.documents, list):
        for index, document in enumerate(model.documents):
            full_name = document["full_name"].lower()
            name_to_id[full_name] = index

    else:
        for doc_id, document in model.documents.items():
            full_name = document["full_name"].lower()
            name_to_id[full_name] = doc_id

    relevant_doc_ids = {}

    for full_name, grade in relevant.items():
        normalized_name = full_name.lower()

        if normalized_name in name_to_id:
            doc_id = name_to_id[normalized_name]
        else:
            # Keep missing repositories in evaluation denominators.
            doc_id = f"__missing__{normalized_name}"

        relevant_doc_ids[doc_id] = grade

    return relevant_doc_ids


def evaluate_model(model, queries, model_name):
    """Evaluate a retrieval model across all test queries."""

    print("\n" + "=" * 65)
    print(f"{model_name} EVALUATION")
    print("=" * 65)

    totals = {
        "precision": 0.0,
        "recall": 0.0,
        "f1": 0.0,
        "map": 0.0,
        "ndcg": 0.0
    }

    for item in queries:
        query = item["query"]
        relevant = item["relevant_repositories"]

        results = model.search(
            query,
            top_k=len(model.documents)
        )

        relevant_doc_ids = get_relevant_doc_ids(
            model, relevant
        )

        precision = precision_at_k(
            results, relevant_doc_ids, TOP_K
        )

        recall = recall_at_k(
            results, relevant_doc_ids, TOP_K
        )

        f1 = f1_score(precision, recall)

        ap = average_precision(
            results, relevant_doc_ids
        )

        ndcg = ndcg_at_k(
            results, relevant_doc_ids, TOP_K
        )

        totals["precision"] += precision
        totals["recall"] += recall
        totals["f1"] += f1
        totals["map"] += ap
        totals["ndcg"] += ndcg

        print(f"\nQuery: {query}")
        print(f"Precision@{TOP_K}: {precision:.4f}")
        print(f"Recall@{TOP_K}:    {recall:.4f}")
        print(f"F1-score:          {f1:.4f}")
        print(f"Average Precision: {ap:.4f}")
        print(f"NDCG@{TOP_K}:      {ndcg:.4f}")

    number_of_queries = len(queries)

    print("\n" + "-" * 65)
    print(f"{model_name} FINAL RESULTS")
    print("-" * 65)

    mean_scores = {}

    for metric, total in totals.items():
        mean_score = (
            total / number_of_queries
            if number_of_queries else 0
        )

        mean_scores[metric] = mean_score
        print(f"{metric.upper():<15}: {mean_score:.4f}")

    return mean_scores


def main():
    with open(QUERY_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    queries = data["queries"]

    print("OPEN SOURCE FINDER - RETRIEVAL EVALUATION")
    print(f"Test queries: {len(queries)}")
    print(f"Evaluation cutoff: {TOP_K}")

    tfidf_model = TFIDFRetrieval()
    bm25_model = BM25Retrieval()
    dense_model = DenseRetrieval()
    hybrid_model = HybridRetrieval()

    tfidf_scores = evaluate_model(
        tfidf_model, queries, "TF-IDF"
    )

    bm25_scores = evaluate_model(
        bm25_model, queries, "BM25"
    )

    dense_scores = evaluate_model(
        dense_model, queries, "DENSE E5"
    )

    hybrid_scores = evaluate_model(
        hybrid_model, queries, "HYBRID RRF"
    )

    # Save evaluation results for the frontend
    evaluation_results = {
        "total_queries": len(queries),
        "top_k": TOP_K,
        "results": {
            "TF-IDF": tfidf_scores,
            "BM25": bm25_scores,
            "Dense E5": dense_scores,
            "Hybrid RRF": hybrid_scores
        }
    }

    with open(RESULT_FILE, "w", encoding="utf-8") as file:
        json.dump(evaluation_results, file, indent=4)

    print(f"\nEvaluation results saved to: {RESULT_FILE}")

    print("\n" + "=" * 90)
    print("RETRIEVAL MODEL COMPARISON")
    print("=" * 90)

    print(
        f"{'Metric':<15}"
        f"{'TF-IDF':>12}"
        f"{'BM25':>12}"
        f"{'DENSE E5':>12}"
        f"{'HYBRID':>12}"
    )

    for metric in tfidf_scores:
        print(
            f"{metric.upper():<15}"
            f"{tfidf_scores[metric]:>12.4f}"
            f"{bm25_scores[metric]:>12.4f}"
            f"{dense_scores[metric]:>12.4f}"
            f"{hybrid_scores[metric]:>12.4f}"
        )


if __name__ == "__main__":
    main()
