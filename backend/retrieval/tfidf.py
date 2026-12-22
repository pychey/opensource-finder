
import json
import math
import re
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup
from nltk.corpus import stopwords
from nltk.tokenize import wordpunct_tokenize
from nltk.stem import PorterStemmer


class TFIDFRetrieval:
    def __init__(self):
        # Locate the inverted index file
        project_root = Path(__file__).resolve().parents[2]
        index_path = project_root / "data" / "processed" / "inverted_index.json"

        with open(index_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        self.index = data["index"]
        self.documents = data["documents"]
        self.total_documents = len(self.documents)

        self.stop_words = set(stopwords.words("english"))
        self.stemmer = PorterStemmer()

        # Calculate IDF for every term in the index
        self.idf = {}

        for term, postings in self.index.items():
            document_frequency = len(postings)

            self.idf[term] = math.log(
                (self.total_documents + 1) / (document_frequency + 1)
            ) + 1

        # Precalculate document TF-IDF vectors and their lengths
        self.document_vectors = {}
        self.document_norms = {}

        self.build_document_vectors()

    def preprocess_query(self, query):
        """Apply the same basic preprocessing used for documents."""

        text = BeautifulSoup(query, "html.parser").get_text()
        text = text.lower()
        text = re.sub(r"https?://\S+|www\.\S+", " ", text)
        text = re.sub(r"[^a-z0-9\s]", " ", text)

        tokens = wordpunct_tokenize(text)

        processed_tokens = []

        for token in tokens:
            if token.isalpha() and token not in self.stop_words:
                if len(token) > 1:
                    processed_tokens.append(self.stemmer.stem(token))

        return processed_tokens

    def calculate_tf(self, frequency):
        """Use logarithmic term frequency weighting."""
        return 1 + math.log(frequency)

    def build_document_vectors(self):
        """Build a TF-IDF vector for every repository."""

        for doc_id in self.documents:
            self.document_vectors[doc_id] = {}

        for term, postings in self.index.items():
            idf_value = self.idf[term]

            for doc_id, frequency in postings.items():
                tf = self.calculate_tf(frequency)
                weight = tf * idf_value

                self.document_vectors[doc_id][term] = weight

        # Calculate the length of each document vector
        for doc_id, vector in self.document_vectors.items():
            squared_weights = sum(weight ** 2 for weight in vector.values())
            self.document_norms[doc_id] = math.sqrt(squared_weights)

    def search(self, query, top_k=10):
        """Rank repositories using cosine similarity."""

        query_tokens = self.preprocess_query(query)

        if not query_tokens:
            return []

        query_frequencies = Counter(query_tokens)
        query_vector = {}

        # Build the query's TF-IDF vector
        for term, frequency in query_frequencies.items():
            if term in self.idf:
                tf = self.calculate_tf(frequency)
                query_vector[term] = tf * self.idf[term]

        if not query_vector:
            return []

        # Calculate query vector length
        query_norm = math.sqrt(
            sum(weight ** 2 for weight in query_vector.values())
        )

        scores = {}

        # Only score documents containing at least one query term
        candidate_documents = set()

        for term in query_vector:
            candidate_documents.update(self.index[term].keys())

        for doc_id in candidate_documents:
            document_vector = self.document_vectors[doc_id]

            dot_product = sum(
                query_weight * document_vector.get(term, 0)
                for term, query_weight in query_vector.items()
            )

            document_norm = self.document_norms[doc_id]

            if document_norm > 0 and query_norm > 0:
                similarity = dot_product / (document_norm * query_norm)
                scores[doc_id] = similarity

        # Sort by similarity, highest first
        ranked_results = sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        return ranked_results[:top_k]

    def display_results(self, results):
        """Display ranked repository results."""

        print("\n" + "=" * 60)
        print("TF-IDF SEARCH RESULTS")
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
            print(f"Similarity: {score:.4f}")
            print(f"URL: {repo['url']}")
            print("-" * 60)


def main():
    search_engine = TFIDFRetrieval()

    print("=" * 60)
    print("OPEN SOURCE FINDER - TF-IDF RETRIEVAL")
    print("=" * 60)

    while True:
        query = input("\nEnter search query (or 'exit' to quit): ").strip()

        if query.lower() == "exit":
            print("Goodbye!")
            break

        results = search_engine.search(query, top_k=10)
        search_engine.display_results(results)


if __name__ == "__main__":
    main()
