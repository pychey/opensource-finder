
class ContextBuilder:

    def __init__(self, max_readme_chars=3000):
        self.max_readme_chars = max_readme_chars

    def build_context(self, retrieved_documents):

        context_parts = []

        for doc in retrieved_documents:

            readme = doc.get("readme", "")

            # Limit README length to avoid excessively large context.
            readme = readme[:self.max_readme_chars]

            repository_context = f"""
Repository: {doc.get('full_name', 'Unknown')}
Description: {doc.get('description', 'No description')}
Programming Language: {doc.get('language', 'Unknown')}
Topics: {', '.join(doc.get('topics', []))}
GitHub URL: {doc.get('url', '')}

README:
{readme}
"""

            context_parts.append(repository_context)

        return "\n\n".join(context_parts)
