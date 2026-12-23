
from backend.retrieval.hybrid_retrieval import HybridRetrieval

hybrid = HybridRetrieval()

query = "open source API development and testing tools"

# Retrieve the top 5 repositories.
results = hybrid.search(query, top_k=5)

# Convert retrieval results into repository documents.
documents = hybrid.get_retrieved_documents(results)

print("\nQUERY:", query)
print("\nRETRIEVED DOCUMENTS:")

for doc in documents:
    print("\n" + "=" * 60)
    print("Rank:", doc["rank"])
    print("Repository:", doc["full_name"])
    print("RRF Score:", round(doc["score"], 6))
    print("Description:", doc["description"])
    print("Language:", doc["language"])
    print("Topics:", doc["topics"])
    print("GitHub URL:", doc["url"])
    print("README length:", len(doc["readme"]))
