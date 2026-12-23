
from backend.retrieval.hybrid_retrieval import HybridRetrieval
from backend.rag.context_builder import ContextBuilder
from backend.rag.generator import GeminiGenerator


# 1. Define the user's search query
query = "open source API development and testing tools"


# 2. Retrieve relevant repositories
print("Retrieving repositories...")

hybrid = HybridRetrieval()
results = hybrid.search(query, top_k=3)

documents = hybrid.get_retrieved_documents(results)


# 3. Build RAG context
print("Building RAG context...")

context_builder = ContextBuilder(max_readme_chars=3000)
context = context_builder.build_context(documents)


# 4. Generate an answer using Gemini
print("Generating answer with Gemini...\n")

generator = GeminiGenerator()
answer = generator.generate_answer(query, context)


# 5. Display the result
print("=" * 70)
print("USER QUERY:")
print(query)

print("\nGEMINI GENERATED ANSWER:")
print("=" * 70)
print(answer)
print("=" * 70)
