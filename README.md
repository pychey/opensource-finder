# OpenSource Finder
### An Open-Source Repository Discovery and Intelligent Retrieval System

OpenSource Finder is a repository discovery system that helps developers find relevant open-source GitHub projects through natural-language queries and multiple information retrieval techniques.

Instead of relying only on keyword matching, the system combines traditional lexical retrieval and semantic search to identify repositories that best match a user's needs. It also uses Retrieval-Augmented Generation (RAG) to provide AI-generated explanations grounded in retrieved repository information.

## Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Technologies Used](#technologies-used)
- [Dataset](#dataset)
- [Information Retrieval Methods](#information-retrieval-methods)
- [RAG Pipeline](#rag-pipeline)
- [Evaluation](#evaluation)
- [Project Structure](#project-structure)
- [Installation and Setup](#installation-and-setup)
- [Data Preparation](#data-preparation)
- [Running the Application](#running-the-application)
- [Limitations](#limitations)

## Project Overview

Finding suitable open-source repositories can be challenging when developers have specific requirements, such as programming languages, frameworks, project functionality, or development tools.

OpenSource Finder addresses this problem by providing a centralized search application that retrieves and ranks GitHub repositories based on their relevance to a user's query.

For example, a user can search:

> Beginner-friendly Flutter applications with Firebase authentication.

The system retrieves relevant repositories using different retrieval methods and presents ranked results with repository descriptions and GitHub links. In the Chatbot section, a RAG-based component can also explain why the retrieved repositories match the query.

## Key Features

The application contains three main sections:

### 1. Chatbot

- Accepts natural-language repository discovery queries.
- Retrieves relevant repositories using Hybrid Retrieval.
- Uses Gemini to generate explanations based on retrieved repository information.
- Supports follow-up questions using temporary conversation context.
- Provides repository links and relevant details.
- Allows users to start a new conversation.

### 2. Repository Search

Allows users to search repositories using different retrieval methods:

- Boolean Retrieval
- TF-IDF
- BM25
- Dense Retrieval (E5)
- Hybrid Retrieval (Reciprocal Rank Fusion)

Users can compare search results and rankings produced by different retrieval approaches.

### 3. Evaluation

Provides an evaluation interface for comparing retrieval methods using:

- Precision@K
- Recall@K
- F1-score
- Mean Average Precision (MAP)
- Normalized Discounted Cumulative Gain (NDCG)

The evaluation section presents the results to help users understand and compare retrieval performance.

## System Architecture

The system follows a retrieval pipeline consisting of data collection, preprocessing, indexing, retrieval, evaluation, and RAG-based answer generation.

1. **Data Collection:** Collects GitHub repository information and README content.
2. **Preprocessing:** Cleans and prepares repository text for retrieval.
3. **Indexing:** Builds an inverted index for efficient term-based retrieval.
4. **Retrieval:** Uses lexical, semantic, and hybrid retrieval methods to find relevant repositories.
5. **Evaluation:** Measures retrieval performance using relevance-labelled test queries.
6. **RAG Generation:** Uses retrieved repository information as context for generating grounded answers.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | User interface |
| FastAPI | Backend API |
| GitHub REST API | Repository data collection |
| Sentence Transformers | Dense text embeddings |
| multilingual-e5-small | Semantic embedding model |
| ChromaDB | Vector storage and similarity search |
| Gemini API | AI-generated explanations |
| NumPy | Numerical operations and embedding storage |
| scikit-learn / mathematical implementations | Retrieval and evaluation support |

## Dataset

The project uses a focused dataset of public GitHub repositories collected through the GitHub REST API.

Repositories are collected across five categories:

- Web Development
- Mobile Development
- Artificial Intelligence and Machine Learning
- Backend Development
- Developer Tools

Repository records include information such as:

- Repository name and full name
- Description
- README content
- Programming language
- Topics
- Star count
- GitHub repository URL
- Category

### Dataset Statistics

The latest processed dataset contains **1,332 repositories**.

| Category | Repositories |
|---|---:|
| Backend Development | 321 |
| Web Development | 302 |
| Developer Tools | 277 |
| AI and Machine Learning | 246 |
| Mobile Development | 214 |
| **Total** | **1,360 raw / 1,332 processed** |

The raw dataset initially contained 1,360 repositories. After data cleaning, 28 records were excluded, leaving 1,332 repositories for retrieval.

Repository records are deduplicated using their full repository names. The collection process also retrieves README content where available.

### Data Processing

The data preparation pipeline consists of:

1. Collecting repository metadata and README content.
2. Removing unsuitable or incomplete records during cleaning.
3. Preprocessing repository text for indexing and retrieval.
4. Building the inverted index.
5. Generating dense embeddings for semantic retrieval.

The processed dataset and index files are stored under the `data/processed/` directory.

## Information Retrieval Methods

OpenSource Finder implements multiple retrieval approaches to compare their strengths and weaknesses.

### 1. Boolean Retrieval

Uses an inverted index to retrieve documents based on Boolean operators:

- AND
- OR
- NOT

This method provides exact term-based matching according to the query conditions.

### 2. TF-IDF

Uses Term Frequency–Inverse Document Frequency to calculate the importance of query terms within repository documents.

The implementation uses:

\[
TF(t,d)=f(t,d)
\]

\[
IDF(t)=\ln\left(\frac{N}{DF(t)}\right)
\]

\[
TFIDF(t,d)=TF(t,d)\times IDF(t)
\]

Cosine similarity is used to compare query and document vectors and rank repositories.

### 3. BM25

BM25 is a probabilistic ranking function that considers term frequency, inverse document frequency, and document length normalization.

The implementation uses the parameters:

- \(k_1 = 1.5\)
- \(b = 0.75\)

BM25 improves upon basic term-frequency ranking by considering document length and term saturation.

### 4. Dense Retrieval (E5)

Dense Retrieval uses the `intfloat/multilingual-e5-small` embedding model to convert repository content and search queries into dense vector representations.

The system uses:

- `query:` prefix for search queries.
- `passage:` prefix for repository documents.
- Normalized embeddings.
- Cosine similarity for semantic retrieval.

ChromaDB stores the repository embeddings and supports vector similarity search.

### 5. Hybrid Retrieval (RRF)

Hybrid Retrieval combines BM25 and Dense E5 rankings using Reciprocal Rank Fusion (RRF).

The RRF formula is:

\[
RRF(d)=\sum_{r\in R}\frac{1}{k+rank_r(d)}
\]

Where:

- \(d\) represents a repository.
- \(R\) represents the individual retrieval rankings.
- \(rank_r(d)\) is the position of repository \(d\) in ranking \(r\).
- \(k\) is the RRF constant, set to 60.

By combining lexical and semantic retrieval, Hybrid RRF can retrieve repositories that match both the query's terminology and its underlying meaning.

## RAG Pipeline

The Chatbot uses Retrieval-Augmented Generation (RAG) to generate answers based on retrieved repository information.

The pipeline consists of:

1. **User Query:** The user submits a natural-language request.
2. **Hybrid Retrieval:** The system retrieves relevant repositories using BM25, Dense E5, and RRF.
3. **Context Building:** Retrieved repository information is prepared as context.
4. **Answer Generation:** Gemini generates a response using the retrieved context.
5. **Response:** The application presents the explanation and relevant repository links.

The RAG component is designed to ground its responses in retrieved information and avoid presenting unsupported repository features as verified facts.

## Evaluation

The retrieval methods are evaluated using a set of test queries with manually assigned relevance labels.

All retrieval methods are evaluated using the same test queries and a ranking cutoff of \(K=10\).

The evaluation metrics include:

| Metric | Purpose |
|---|---|
| Precision@10 | Measures the proportion of retrieved top-10 repositories that are relevant. |
| Recall@10 | Measures how many of the relevant repositories are retrieved in the top 10. |
| F1-score | Measures the balance between precision and recall. |
| MAP | Measures average precision across the test queries. |
| NDCG@10 | Measures ranking quality while considering the positions and graded relevance of results. |

### Evaluation Results

The latest evaluation results across eight test queries are:

| Metric | TF-IDF | BM25 | Dense E5 | Hybrid RRF |
|---|---:|---:|---:|---:|
| Precision@10 | 0.0750 | 0.1125 | 0.1250 | **0.1625** |
| Recall@10 | 0.4000 | 0.5625 | 0.5458 | **0.6917** |
| F1-score | 0.1227 | 0.1834 | 0.1949 | **0.2522** |
| MAP | 0.2967 | 0.4154 | 0.4182 | **0.4962** |
| NDCG@10 | 0.3180 | 0.4522 | 0.4873 | **0.5761** |

### Evaluation Discussion

Based on the current evaluation results, Hybrid RRF achieved the highest scores across all five metrics.

The results suggest that combining lexical retrieval (BM25) and semantic retrieval (Dense E5) improves repository discovery on the evaluated test set.

TF-IDF provides a baseline for term-based retrieval, while BM25 improves ranking by considering term frequency and document length. Dense E5 captures semantic similarity, and Hybrid RRF combines the strengths of both approaches.

These results are based on eight test queries and their relevance labels. Therefore, they provide an initial comparison rather than a comprehensive evaluation of all possible repository discovery queries.

## Project Structure

```text
opensource-finder/
│
├── backend/
│   ├── data_collection/
│   │   ├── github_collector.py
│   │   ├── clean_dataset.py
│   │   ├── inspect_dataset.py
│   │   └── review_repositories.py
│   │
│   ├── evaluation/
│   │   ├── check_relevance.py
│   │   ├── evaluate.py
│   │   ├── evaluation_results.json
│   │   ├── inspect_results.py
│   │   └── test_queries.json
│   │
│   ├── rag/
│   │   ├── context_builder.py
│   │   └── generator.py
│   │
│   ├── retrieval/
│   │   ├── boolean_retrieval.py
│   │   ├── tfidf.py
│   │   ├── bm25.py
│   │   ├── dense_retrieval.py
│   │   └── hybrid_retrieval.py
│   │
│   ├── indexing.py
│   ├── preprocessing.py
│   └── main.py
│
├── data/
│   ├── raw/
│   │   └── repositories.json
│   │
│   └── processed/
│       ├── repositories_cleaned.json
│       ├── repositories_preprocessed.json
│       ├── repositories_review.json
│       ├── inverted_index.json
│       └── repository_embeddings.npy
│
├── frontend/
│   ├── pages/
│   │   ├── chatbot.py
│   │   ├── repo_search.py
│   │   └── evaluation.py
│   ├── app.py
│   └── style.py
│
├── .streamlit/
│   └── config.toml
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation and Setup

### Requirements

- Python 3.12 or later
- Internet connection
- Gemini API key for AI-powered chatbot responses
- GitHub personal access token (optional, for repository data collection)

### 1. Clone the Repository

```bash
git clone https://github.com/pychey/opensource-finder.git
cd opensource-finder
```

Replace the placeholder with the actual GitHub repository URL.

Alternatively, download and extract the project ZIP file, then open the project folder in VS Code.

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment.

**macOS / Linux**

```bash
source .venv/bin/activate
```

**Windows**

```bash
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root directory.

Add the following configuration:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
GITHUB_TOKEN=your_github_token
```

Replace the placeholder values with your own API credentials.

`GITHUB_TOKEN` is optional if you only want to run the application using the existing dataset. It is recommended when collecting repository data through the GitHub API.

**Important:** Never upload your actual `.env` file or expose API keys in public repositories.

## Data Preparation

Before starting the application, prepare the repository dataset and search indexes. Run the following commands from the project root directory with the virtual environment activated.

### 1. Collect GitHub Repositories

Collect repository metadata and README content using the GitHub API.

```bash
python -m backend.data_collection.github_collector
```

A GitHub personal access token is recommended for data collection.

### 2. Clean the Dataset

Remove unsuitable or incomplete repository records.

```bash
python -m backend.data_collection.clean_dataset
```

### 3. Preprocess Repository Text

Prepare repository text and searchable tokens.

```bash
python -m backend.preprocessing
```

### 4. Build the Inverted Index

Create the inverted index used by Boolean Retrieval and other lexical retrieval methods.

```bash
python -m backend.indexing
```

### 5. Initialize Dense E5 and ChromaDB

Dense E5 embeddings and the ChromaDB collection are initialized automatically when the Dense Retrieval or Hybrid Retrieval engine is first loaded by the application.

The system will:

- Load the `intfloat/multilingual-e5-small` model.
- Load existing repository embeddings or generate them if unavailable.
- Initialize the persistent ChromaDB collection.
- Synchronize repository embeddings and metadata with the collection.

The first initialization may take some time because the embedding model may need to be downloaded and repository embeddings generated.

After completing data preparation, start the backend and frontend as described below.

## Running the Application

Open two terminal windows in the project root directory.

### Terminal 1: Start the Backend

Activate the virtual environment if necessary, then run:

```bash
python -m uvicorn backend.main:app --reload
```

The FastAPI backend will be available at:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### Terminal 2: Start the Frontend

Activate the virtual environment, then run:

```bash
python -m streamlit run frontend/app.py
```

Streamlit will display a local application URL, usually:

```text
http://localhost:8501
```

Open the URL in your browser to use OpenSource Finder.

**Note:** Keep both the backend and frontend running while using the application.

The first Dense E5 initialization may take longer if the embedding model needs to be downloaded. Existing processed data and embeddings are used when available.

## Limitations

- The quality of search results depends on the coverage and quality of the collected GitHub repository dataset.
- The dataset focuses on five development categories and does not represent every available GitHub repository.
- Some repositories may have incomplete descriptions, README files, or programming-language information.
- Semantic similarity does not always guarantee that a repository implements every feature requested by a user.
- RAG-generated explanations depend on the information available in retrieved repository records and may not reflect the latest changes on GitHub.
- The current evaluation uses eight test queries, so additional queries and relevance judgements would provide a more comprehensive assessment.

## Conclusion

OpenSource Finder demonstrates how traditional information retrieval, semantic search, hybrid ranking, and Retrieval-Augmented Generation can be integrated into a practical open-source repository discovery application.

By comparing Boolean Retrieval, TF-IDF, BM25, Dense E5, and Hybrid RRF, the project explores different approaches to retrieving relevant repositories. The current evaluation results indicate that Hybrid RRF performs best among the implemented methods on the selected test queries.

The project provides a foundation for more effective and intelligent discovery of open-source software projects.