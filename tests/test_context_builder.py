
from backend.retrieval.hybrid_retrieval import HybridRetrieval
from backend.rag.context_builder import ContextBuilder


# Initialize Hybrid Retrieval.
hybrid = HybridRetrieval()

query = "open source API development and testing tools"

# Retrieve the top 3 repositories.
results = hybrid.search(query, top_k=3)

# Convert results into repository documents.
documents = hybrid.get_retrieved_documents(results)

# Build RAG context.
context_builder = ContextBuilder(max_readme_chars=3000)
context = context_builder.build_context(documents)

# Display the generated context.
print("\nQUERY:", query)
print("\nGENERATED RAG CONTEXT:")
print("=" * 70)
print(context)
print("=" * 70)

print("\nTotal context characters:", len(context))
