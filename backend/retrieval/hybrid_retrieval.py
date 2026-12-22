
from backend.retrieval.bm25 import BM25Retrieval
from backend.retrieval.dense_retrieval import DenseRetrieval


class HybridRetrieval:
    def __init__(self, rrf_k=60, candidate_k=50):
        print("Initializing Hybrid Retrieval...")

        self.bm25 = BM25Retrieval()
        self.dense = DenseRetrieval()

        self.rrf_k = rrf_k
        self.candidate_k = candidate_k

        # Use Dense E5's document list as the common document collection.
        self.documents = self.dense.documents

        # Map repository names to their common integer document IDs.
        self.name_to_id = {
            repo["full_name"]: index
            for index, repo in enumerate(self.documents)
        }

        # Verify that both models contain the same repositories.
        bm25_names = {
            repo["full_name"]
            for repo in self.bm25.documents.values()
        }

        dense_names = set(self.name_to_id)

        if bm25_names != dense_names:
            raise ValueError(
                "BM25 and Dense E5 contain different repositories."
            )

        print(f"Hybrid Retrieval ready: {len(self.documents)} repositories.")

    def search(self, query, top_k=10):
        # Retrieve rankings from both models.
        bm25_results = self.bm25.search(query, top_k=self.candidate_k)
        dense_results = self.dense.search(query, top_k=self.candidate_k)

        # Store the combined RRF scores.
        rrf_scores = {}

        # Add BM25 ranking contributions.
        for rank, (doc_id, score) in enumerate(bm25_results, start=1):
            repo = self.bm25.documents[doc_id]
            common_id = self.name_to_id[repo["full_name"]]

            rrf_scores[common_id] = (
                rrf_scores.get(common_id, 0)
                + 1 / (self.rrf_k + rank)
            )

        # Add Dense E5 ranking contributions.
        for rank, (doc_id, score) in enumerate(dense_results, start=1):
            rrf_scores[doc_id] = (
                rrf_scores.get(doc_id, 0)
                + 1 / (self.rrf_k + rank)
            )

        # Sort by combined score, highest first.
        ranked_results = sorted(
            rrf_scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        return ranked_results[:top_k]

    
    def get_retrieved_documents(self, results):
        retrieved_documents = []

        for rank, (doc_id, score) in enumerate(results, start=1):
            repo = self.documents[doc_id]

            retrieved_documents.append({
                "rank": rank,
                "score": score,
                "full_name": repo.get("full_name", ""),
                "description": repo.get("description", ""),
                "url": repo.get("url", ""),
                "readme": repo.get("readme", ""),
                "language": repo.get("language", ""),
                "topics": repo.get("topics", [])
            })

        return retrieved_documents


    def display_results(self, results):
        for rank, (doc_id, score) in enumerate(results, start=1):
            repo = self.documents[doc_id]

            print(f"\n{rank}. {repo['full_name']}")
            print(f"   RRF Score: {score:.6f}")
            print(f"   Description: {repo.get('description', 'No description')}")


if __name__ == "__main__":
    hybrid = HybridRetrieval()

    test_queries = [
        "open source API development and testing tools",
        "cross platform mobile application framework"
    ]

    for query in test_queries:
        print("\n" + "=" * 65)
        print("QUERY:", query)
        print("=" * 65)

        results = hybrid.search(query, top_k=10)
        hybrid.display_results(results)
