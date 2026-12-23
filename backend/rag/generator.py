
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()


class GeminiGenerator:

    def __init__(self, model=None):
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in .env")

        self.client = genai.Client(api_key=api_key)
        self.model = model or os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        )

    def generate_answer(self, query, context):

        prompt = f"""
You are OpenSource Finder, an assistant that helps users
discover open-source software repositories.

Answer the user's question using ONLY the repository
information provided below.

Rules:
1. Use ONLY the retrieved repository information to answer.
2. Never invent repository features, technologies, or capabilities.
3. Recommend a repository only when the provided information supports its relevance.
4. Clearly distinguish strong matches from partial matches.
5. If no suitable repository is found, say so honestly.
6. Explain briefly why each recommended repository matches the user's request.
7. Include the GitHub URL for every repository you recommend.
8. If information is missing, explicitly say that it is not available.
9. For follow-up questions, use the previous conversation when relevant,
   but do not assume a repository has a feature unless the context supports it.
10. Be clear, concise, and avoid repeating information.

User query:
{query}

Retrieved repository information:
{context}
"""

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt
        )

        return response.text
