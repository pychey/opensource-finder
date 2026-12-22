
import json
import re
from pathlib import Path


INDEX_FILE = Path("data/processed/inverted_index.json")


class BooleanRetrieval:

    def __init__(self):
        # Load the inverted index
        with open(INDEX_FILE, "r", encoding="utf-8") as file:
            self.index_data = json.load(file)

        self.index = self.index_data["index"]
        self.documents = self.index_data["documents"]

        # All document IDs
        self.all_documents = set(self.documents.keys())

    def get_documents(self, term):
        """
        Return documents containing a particular term.
        """

        term = term.lower()

        # Apply the same stemming used during preprocessing
        from nltk.stem import PorterStemmer
        stemmer = PorterStemmer()
        term = stemmer.stem(term)

        postings = self.index.get(term, {})

        return set(postings.keys())

    def search(self, query):
        """
        Execute a Boolean query containing AND, OR, and NOT.
        Supports expressions such as:
        react AND firebase
        python OR javascript
        react AND NOT angular
        """

        query = query.strip()

        if not query:
            return []

        # Split query into terms and operators
        raw_tokens = re.findall(
            r"\(|\)|\bAND\b|\bOR\b|\bNOT\b|[^\s()]+",
            query,
            flags=re.IGNORECASE
        )

        # Normalize Boolean operators to uppercase
        tokens = [
            token.upper()
            if token.upper() in {"AND", "OR", "NOT"}
            else token
            for token in raw_tokens
        ]

        # Convert to Reverse Polish Notation using shunting-yard algorithm
        precedence = {
            "OR": 1,
            "AND": 2,
            "NOT": 3
        }

        output = []
        operators = []

        for token in tokens:

            if token in ("AND", "OR", "NOT"):
                while (
                    operators
                    and operators[-1] != "("
                    and precedence.get(operators[-1], 0) >= precedence[token]
                ):
                    output.append(operators.pop())

                operators.append(token)

            elif token == "(":
                operators.append(token)

            elif token == ")":
                while operators and operators[-1] != "(":
                    output.append(operators.pop())

                if not operators:
                    raise ValueError("Mismatched parentheses")

                operators.pop()

            else:
                output.append(token)

        while operators:
            if operators[-1] == "(":
                raise ValueError("Mismatched parentheses")

            output.append(operators.pop())

        # Evaluate the Reverse Polish Notation
        stack = []

        for token in output:

            if token == "NOT":
                if not stack:
                    raise ValueError("NOT operator requires a term")

                operand = stack.pop()
                stack.append(self.all_documents - operand)

            elif token in ("AND", "OR"):
                if len(stack) < 2:
                    raise ValueError(f"{token} operator requires two operands")

                right = stack.pop()
                left = stack.pop()

                if token == "AND":
                    stack.append(left & right)

                else:
                    stack.append(left | right)

            else:
                stack.append(self.get_documents(token))

        if len(stack) != 1:
            raise ValueError("Invalid Boolean query")

        return sorted(stack.pop())

    def display_results(self, results):

        print(f"\nFound {len(results)} repositories")
        print("-" * 60)

        for doc_id in results:

            repo = self.documents[doc_id]

            print(f"\nRepository: {doc_id}")
            print(f"Description: {repo.get('description')}")
            print(f"Language: {repo.get('language')}")
            print(f"Stars: {repo.get('stars')}")
            print(f"URL: {repo.get('url')}")


if __name__ == "__main__":

    search_engine = BooleanRetrieval()

    print("=" * 60)
    print("OPEN SOURCE FINDER - BOOLEAN RETRIEVAL")
    print("=" * 60)

    while True:

        query = input("\nEnter search query (or 'exit' to quit): ")

        if query.lower() == "exit":
            print("Goodbye!")
            break

        try:
            results = search_engine.search(query)
            search_engine.display_results(results)

        except ValueError as error:
            print(f"Invalid query: {error}")
