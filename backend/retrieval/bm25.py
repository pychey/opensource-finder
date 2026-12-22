
import json
import math
import re
from pathlib import Path

from bs4 import BeautifulSoup
from nltk.corpus import stopwords
from nltk.tokenize import wordpunct_tokenize
from nltk.stem import PorterStemmer


class BM25Retrieval:
    def __init__(self, k1=1.5, b=0.75):
        project_root = Path(__file__).resolve().parents[2]
        index_path = project_root / "data" / "processed" / "inverted_index.json"

        with open(index_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        self.index = data["index"]
        self.documents = data["documents"]

        self.total_documents = len(self.documents)

        self.k1 = k1
        self.b = b

        self.stop_words = set(stopwords.words("english"))
        self.stemmer = PorterStemmer()

        # Store document lengths
        self.document_lengths = {
            doc_id: doc.get("document_length", 0)
            for doc_id, doc in self.documents.items()
        }

        # Calculate average document length
        self.average_document_length = (
            sum(self.document_lengths.values()) / self.total_documents
            if self.total_documents > 0 else 0
        )

        # Calculate IDF for every term
        self.idf = {}

        for term, postings in self.index.items():
            document_frequency = len(postings)

            self.idf[term] = math.log(
                1 + (
                    self.total_documents - document_frequency + 0.5
                ) / (document_frequency + 0.5)
            )

    def preprocess_query(self, query):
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

    def search(self, query, top_k=10):
        query_tokens = self.preprocess_query(query)

        if not query_tokens or self.average_document_length == 0:
            return []

        scores = {}

        # Avoid scoring the same query term multiple times
        for term in set(query_tokens):

            if term not in self.index:
                continue

            postings = self.index[term]
            idf = self.idf[term]

            for doc_id, frequency in postings.items():

                document_length = self.document_lengths[doc_id]

                length_normalization = (
                    1 - self.b
                    + self.b * (
                        document_length / self.average_document_length
                    )
                )

                numerator = frequency * (self.k1 + 1)

                denominator = (
                    frequency + self.k1 * length_normalization
                )

                term_score = idf * (numerator / denominator)

                scores[doc_id] = scores.get(doc_id, 0) + term_score

        # Sort results by BM25 score
        ranked_results = sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        return ranked_results[:top_k]

    def display_results(self, results):
        print("\n" + "=" * 60)
        print("BM25 SEARCH RESULTS")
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
            print(f"BM25 Score: {score:.4f}")
            print(f"URL: {repo['url']}")
            print("-" * 60)


def main():
    search_engine = BM25Retrieval()

    print("=" * 60)
    print("OPEN SOURCE FINDER - BM25 RETRIEVAL")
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
