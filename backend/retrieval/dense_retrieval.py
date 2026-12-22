
import json
import time
from pathlib import Path

import chromadb
import numpy as np
from sentence_transformers import SentenceTransformer


class DenseRetrieval:

    def __init__(self):

        # Project paths
        project_root = Path(__file__).resolve().parents[2]

        dataset_path = (
            project_root
            / "data"
            / "processed"
            / "repositories_cleaned.json"
        )

        embedding_path = (
            project_root
            / "data"
            / "processed"
            / "repository_embeddings.npy"
        )

        chroma_path = project_root / "data" / "chroma_db"

        model_name = "intfloat/multilingual-e5-small"

        # Load repository dataset
        with open(dataset_path, "r", encoding="utf-8") as file:
            self.documents = json.load(file)

        print(f"Loaded {len(self.documents)} repositories.")

        # Load E5 model on CPU
        print("Loading E5 model...")
        self.model = SentenceTransformer(
            model_name,
            device="cpu"
        )

        # Prepare repository text
        self.document_texts = []

        for repo in self.documents:

            combined_text = " ".join([
                repo.get("name") or "",
                repo.get("description") or "",
                " ".join(repo.get("topics") or []),
                repo.get("readme") or ""
            ])

            self.document_texts.append(
                "passage: " + combined_text
            )

        # Load or generate embeddings
        if embedding_path.exists():

            print("Loading existing repository embeddings...")
            self.embeddings = np.load(embedding_path)

            if self.embeddings.shape[0] != len(self.documents):
                print("Dataset size changed. Regenerating embeddings...")
                self.generate_embeddings(embedding_path)

        else:

            self.generate_embeddings(embedding_path)

        # Initialize persistent ChromaDB
        print("Initializing ChromaDB...")

        self.chroma_client = chromadb.PersistentClient(
            path=str(chroma_path)
        )

        self.collection_name = "opensource_repositories"

        # Create or retrieve collection
        self.collection = self.chroma_client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )

        # Synchronize collection with current dataset
        self.sync_chromadb()

    def generate_embeddings(self, embedding_path):

        print("Generating repository embeddings...")

        start_time = time.time()

        self.embeddings = self.model.encode(
            self.document_texts,
            batch_size=16,
            show_progress_bar=True,
            normalize_embeddings=True,
            convert_to_numpy=True
        )

        elapsed_time = time.time() - start_time

        np.save(embedding_path, self.embeddings)

        print("Embeddings generated successfully!")
        print(f"Embedding shape: {self.embeddings.shape}")
        print(f"Generation time: {elapsed_time:.2f} seconds")
        print(f"Saved to: {embedding_path}")

    def sync_chromadb(self):

        print("Syncing repositories with ChromaDB...")

        # Remove old records so the collection matches the dataset
        existing = self.collection.get()

        if existing["ids"]:
            self.collection.delete(ids=existing["ids"])

        # Insert repository embeddings and metadata in batches
        batch_size = 100

        for start in range(0, len(self.documents), batch_size):

            end = min(start + batch_size, len(self.documents))

            ids = [
                str(index)
                for index in range(start, end)
            ]

            embeddings = self.embeddings[start:end].tolist()

            metadatas = []

            for repo in self.documents[start:end]:

                metadatas.append({
                    "full_name": repo.get("full_name") or "",
                    "description": repo.get("description") or "",
                    "language": repo.get("language") or "Unknown",
                    "stars": int(repo.get("stars") or 0),
                    "url": repo.get("url") or ""
                })

            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                metadatas=metadatas
            )

        print(
            f"ChromaDB synchronization complete: "
            f"{self.collection.count()} repositories."
        )

    def search(self, query, top_k=10):

        if not query.strip():
            return []

        # E5 query prefix
        query_text = "query: " + query

        # Generate query embedding
        query_embedding = self.model.encode(
            [query_text],
            normalize_embeddings=True,
            convert_to_numpy=True
        )

        # Search ChromaDB
        results = self.collection.query(
            query_embeddings=query_embedding.tolist(),
            n_results=min(top_k, self.collection.count())
        )

        # Convert ChromaDB results to existing project format
        search_results = []

        for doc_id, distance in zip(
            results["ids"][0],
            results["distances"][0]
        ):

            # ChromaDB cosine distance = 1 - cosine similarity
            score = 1.0 - distance

            search_results.append((
                int(doc_id),
                float(score)
            ))

        return search_results

    def display_results(self, results):

        print("\n" + "=" * 60)
        print("DENSE RETRIEVAL RESULTS (E5 + ChromaDB)")
        print("=" * 60)

        if not results:
            print("No matching repositories found.")
            return

        for rank, (doc_id, score) in enumerate(results, start=1):

            repo = self.documents[doc_id]

            print(f"\nRank: {rank}")
            print(f"Repository: {repo['full_name']}")
            print(f"Description: {repo.get('description') or 'No description'}")
            print(f"Language: {repo.get('language') or 'Unknown'}")
            print(f"Stars: {repo.get('stars', 0)}")
            print(f"Dense Score: {score:.4f}")
            print(f"URL: {repo['url']}")
            print("-" * 60)


def main():

    search_engine = DenseRetrieval()

    print("\n" + "=" * 60)
    print("OPEN SOURCE FINDER - DENSE RETRIEVAL")
    print("=" * 60)

    while True:

        query = input(
            "\nEnter search query (or 'exit' to quit): "
        ).strip()

        if query.lower() == "exit":
            print("Goodbye!")
            break

        results = search_engine.search(query, top_k=10)

        search_engine.display_results(results)


if __name__ == "__main__":
    main()
