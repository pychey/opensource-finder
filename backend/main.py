
import logging

from google.genai import errors as genai_errors

from backend.rag.context_builder import ContextBuilder
from backend.rag.generator import GeminiGenerator

from functools import lru_cache

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.retrieval.boolean_retrieval import BooleanRetrieval
from backend.retrieval.tfidf import TFIDFRetrieval
from backend.retrieval.bm25 import BM25Retrieval
from backend.retrieval.dense_retrieval import DenseRetrieval
from backend.retrieval.hybrid_retrieval import HybridRetrieval

from typing import Literal

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)


# Initialize FastAPI application
app = FastAPI(
    title="OpenSource Finder API",
    description="API for discovering and retrieving open-source software repositories.",
    version="1.0.0"
)


# Search request structure
class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=10, ge=1, le=20)

class AskRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=10)

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    history: list[ChatMessage] = Field(default_factory=list)

class MethodSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    method: str = Field(...)
    top_k: int = Field(default=10, ge=1, le=20)


# Initialize retrieval engine only when first needed
@lru_cache(maxsize=1)
def get_hybrid_retrieval():
    return HybridRetrieval()

@lru_cache(maxsize=1)
def get_boolean_retrieval():
    return BooleanRetrieval()


@lru_cache(maxsize=1)
def get_tfidf_retrieval():
    return TFIDFRetrieval()


@lru_cache(maxsize=1)
def get_bm25_retrieval():
    return BM25Retrieval()


@lru_cache(maxsize=1)
def get_dense_retrieval():
    return DenseRetrieval()


# Root endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to OpenSource Finder API!",
        "status": "running"
    }


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "OpenSource Finder"
    }


# Repository search endpoint
@app.post("/search")
def search_repositories(request: SearchRequest):

    query = request.query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    # Get retrieval engine
    hybrid = get_hybrid_retrieval()

    # Perform hybrid retrieval
    results = hybrid.search(query, top_k=request.top_k)

    # Convert retrieved IDs into repository information
    documents = hybrid.get_retrieved_documents(results)

    # Prepare API response
    repositories = []

    for doc in documents:
        repositories.append({
            "rank": doc["rank"],
            "score": doc["score"],
            "full_name": doc["full_name"],
            "description": doc["description"],
            "language": doc["language"],
            "topics": doc["topics"],
            "url": doc["url"]
        })

    return {
        "query": query,
        "total_results": len(repositories),
        "retrieval_method": "Hybrid Retrieval (BM25 + E5 + RRF)",
        "results": repositories
    }


# Initialize RAG components
@lru_cache(maxsize=1)
def get_context_builder():
    return ContextBuilder(max_readme_chars=3000)


@lru_cache(maxsize=1)
def get_gemini_generator():
    return GeminiGenerator()



# AI-powered repository search endpoint
@app.post("/ask")
def ask_repositories(request: AskRequest):

    query = request.query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    try:
        # 1. Retrieve relevant repositories
        hybrid = get_hybrid_retrieval()

        results = hybrid.search(
            query,
            top_k=request.top_k
        )

        documents = hybrid.get_retrieved_documents(results)

        if not documents:
            return {
                "query": query,
                "total_results": 0,
                "answer": "No relevant repositories were found.",
                "repositories": []
            }

        # 2. Build RAG context
        context_builder = get_context_builder()

        context = context_builder.build_context(documents)

        # 3. Generate answer using Gemini
        generator = get_gemini_generator()

        answer = generator.generate_answer(
            query=query,
            context=context
        )

        # 4. Return results
        return {
            "query": query,
            "total_results": len(documents),
            "answer": answer,
            "repositories": [
                {
                    "rank": doc["rank"],
                    "score": doc["score"],
                    "full_name": doc["full_name"],
                    "description": doc["description"],
                    "language": doc["language"],
                    "topics": doc["topics"],
                    "url": doc["url"]
                }
                for doc in documents
            ]
        }

    except genai_errors.APIError as error:
        logger.exception("Gemini API error")

        raise HTTPException(
            status_code=502,
            detail="The AI generation service is currently unavailable."
        ) from error

    except HTTPException:
        raise

    except Exception as error:
        logger.exception("Unexpected error during RAG processing")

        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while processing your request."
        ) from error


# Conversational chatbot endpoint
@app.post("/chat")
def chat(request: ChatRequest):

    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    try:
        # 1. Build a retrieval query using conversation history
        hybrid = get_hybrid_retrieval()

        previous_user_messages = [
            item.content
            for item in request.history[-6:]
            if item.role == "user"
        ]

        retrieval_query = " ".join(
            previous_user_messages + [message]
        )

        # 2. Retrieve repositories using hybrid retrieval
        results = hybrid.search(
            retrieval_query,
            top_k=10
        )

        documents = hybrid.get_retrieved_documents(results)

        # 2. Build repository context
        context_builder = get_context_builder()

        if documents:
            context = context_builder.build_context(documents)
        else:
            context = "No repositories were retrieved for this message."

        # 3. Prepare conversation history
        conversation = []

        for item in request.history[-10:]:
            conversation.append(
                f"{item.role.capitalize()}: {item.content}"
            )

        conversation_text = "\n".join(conversation)

        # 4. Include conversation history in the generation prompt
        conversational_query = f"""
Previous conversation:
{conversation_text}

Current user message:
{message}

Respond naturally to the current message.
Use the previous conversation when answering follow-up questions.
"""

        # 5. Generate the response using Gemini
        generator = get_gemini_generator()

        answer = generator.generate_answer(
            query=conversational_query,
            context=context
        )

        # 6. Return chatbot response and retrieved repositories
        return {
            "message": message,
            "answer": answer,
            "total_results": len(documents),
            "repositories": [
                {
                    "rank": doc["rank"],
                    "score": doc["score"],
                    "full_name": doc["full_name"],
                    "description": doc["description"],
                    "language": doc["language"],
                    "topics": doc["topics"],
                    "url": doc["url"]
                }
                for doc in documents
            ]
        }

    except genai_errors.APIError as error:
        logger.exception("Gemini API error")

        raise HTTPException(
            status_code=502,
            detail="The AI generation service is currently unavailable."
        ) from error

    except HTTPException:
        raise

    except Exception as error:
        logger.exception("Unexpected error during chatbot processing")

        raise HTTPException(
            status_code=500,
            detail="An internal error occurred while processing your message."
        ) from error

@app.post("/retrieve")
def retrieve_repositories(request: MethodSearchRequest):

    query = request.query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    method = request.method

    valid_methods = [
        "Boolean Retrieval",
        "TF-IDF",
        "BM25",
        "Dense Retrieval (E5)",
        "Hybrid Retrieval (RRF)"
    ]

    if method not in valid_methods:
        raise HTTPException(
            status_code=400,
            detail="Invalid retrieval method."
        )

    results = []

    try:

        # Boolean Retrieval
        if method == "Boolean Retrieval":

            retrieval = get_boolean_retrieval()
            doc_ids = retrieval.search(query)

            total_results = len(doc_ids)

            for rank, doc_id in enumerate(doc_ids[:request.top_k], start=1):

                repo = retrieval.documents[doc_id]

                results.append({
                    "rank": rank,
                    "score": None,
                    "full_name": repo.get("full_name", doc_id),
                    "description": repo.get("description"),
                    "language": repo.get("language"),
                    "topics": repo.get("topics", []),
                    "stars": repo.get("stars"),
                    "url": repo.get("url")
                })

        # TF-IDF
        elif method == "TF-IDF":

            retrieval = get_tfidf_retrieval()
            ranked_results = retrieval.search(query, top_k=request.top_k)

            total_results = len(ranked_results)

            for rank, (doc_id, score) in enumerate(ranked_results, start=1):

                repo = retrieval.documents[doc_id]

                results.append({
                    "rank": rank,
                    "score": float(score),
                    "full_name": repo.get("full_name", doc_id),
                    "description": repo.get("description"),
                    "language": repo.get("language"),
                    "topics": repo.get("topics", []),
                    "stars": repo.get("stars"),
                    "url": repo.get("url")
                })

        # BM25
        elif method == "BM25":

            retrieval = get_bm25_retrieval()
            ranked_results = retrieval.search(query, top_k=request.top_k)

            total_results = len(ranked_results)

            for rank, (doc_id, score) in enumerate(ranked_results, start=1):

                repo = retrieval.documents[doc_id]

                results.append({
                    "rank": rank,
                    "score": float(score),
                    "full_name": repo.get("full_name", doc_id),
                    "description": repo.get("description"),
                    "language": repo.get("language"),
                    "topics": repo.get("topics", []),
                    "stars": repo.get("stars"),
                    "url": repo.get("url")
                })

        # Dense Retrieval
        elif method == "Dense Retrieval (E5)":

            retrieval = get_dense_retrieval()
            ranked_results = retrieval.search(query, top_k=request.top_k)

            total_results = len(ranked_results)

            for rank, (doc_id, score) in enumerate(ranked_results, start=1):

                repo = retrieval.documents[doc_id]

                results.append({
                    "rank": rank,
                    "score": float(score),
                    "full_name": repo.get("full_name"),
                    "description": repo.get("description"),
                    "language": repo.get("language"),
                    "topics": repo.get("topics", []),
                    "stars": repo.get("stars"),
                    "url": repo.get("url")
                })

        # Hybrid Retrieval
        elif method == "Hybrid Retrieval (RRF)":

            retrieval = get_hybrid_retrieval()
            ranked_results = retrieval.search(query, top_k=request.top_k)

            results = retrieval.get_retrieved_documents(ranked_results)
            total_results = len(results)

        return {
            "query": query,
            "method": method,
            "total_results": total_results,
            "results": results
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )