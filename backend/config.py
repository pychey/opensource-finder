"""
Central configuration for OpenSource Finder.

Every file path and environment setting lives here, so modules never hard-code
"data/..." strings. Paths are absolute (anchored to the project root), which
means scripts work no matter which folder they are started from.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Project root & environment
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

# ---------------------------------------------------------------------------
# Data folders
# ---------------------------------------------------------------------------
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"                  # collected GitHub data (input)
PROCESSED_DIR = DATA_DIR / "processed"      # cleaned + chunked data
INDICES_DIR = DATA_DIR / "indices"          # generated search indexes
EVALUATION_DIR = DATA_DIR / "evaluation"    # test queries, qrels, results
CRAWLER_DIR = DATA_DIR / "crawler"          # web crawler output

# ---------------------------------------------------------------------------
# Data files
# ---------------------------------------------------------------------------
RAW_REPOS_FILE = RAW_DIR / "repositories.jsonl"
PROCESSED_REPOS_FILE = PROCESSED_DIR / "clean_repositories.jsonl"

INVERTED_INDEX_FILE = INDICES_DIR / "inverted_index.pkl"
TFIDF_INDEX_FILE = INDICES_DIR / "tfidf_vsm_index.pkl"
BM25_INDEX_FILE = INDICES_DIR / "bm25_index.pkl"
VECTOR_EMBEDDINGS_FILE = INDICES_DIR / "vector_embeddings.npy"
VECTOR_METADATA_FILE = INDICES_DIR / "vector_metadata.json"
LSA_PIPELINE_FILE = INDICES_DIR / "lsa_pipeline.pkl"
WEB_GRAPH_FILE = INDICES_DIR / "web_graph.json"

TEST_QUERIES_FILE = EVALUATION_DIR / "test_queries.json"
QRELS_FILE = EVALUATION_DIR / "ground_truth_qrels.json"
BENCHMARK_RESULTS_FILE = EVALUATION_DIR / "benchmark_results.json"

CRAWL_GRAPH_FILE = CRAWLER_DIR / "crawl_graph.json"

# ---------------------------------------------------------------------------
# Web app
# ---------------------------------------------------------------------------
STATIC_DIR = PROJECT_ROOT / "backend" / "app" / "static"

# ---------------------------------------------------------------------------
# External services (values come from .env)
# ---------------------------------------------------------------------------
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "fallback").lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
