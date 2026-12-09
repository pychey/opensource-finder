# 🛠️ Data Engineering, Cleaning, & Preprocessing Report
> **Course:** Information Web Retrieval & Analytics  
> **Institution:** Cambodia Academy of Digital Technology (CADT)  
> **Project:** OpenSource Finder  
> **Role:** Data Engineering, Data Preprocessing, & Data Cleaning  

---

## 📌 1. Executive Summary & Course Alignment

In Information Retrieval (IR) and Web Analytics systems, the quality of search results and downstream ranking models (BM25, Vector Space Model, Dense Vectors, and RAG) is strictly bounded by the quality, cleanliness, and representation of the underlying data. As taught in the course:

> *"Garbage In, Garbage Out"* — Raw web and repository data is noisy, duplicated, unstructured, and filled with non-informational boilerplate. 

This document details the complete **Data Engineering, Data Collection, Data Cleaning, and Text Preprocessing Pipeline** designed and implemented for **OpenSource Finder**, mapping directly to the concepts learned in **Lectures 1 and 2**:

| Course Lecture | Theoretical Concept Learned | Project Implementation |
|---|---|---|
| **Lecture 1: Intro to IR** | Search System Anatomy: Offline Pipeline (Collect $\to$ Preprocess $\to$ Index) | End-to-end ingestion, cleaning, and structured `.jsonl` pipeline. |
| **Lecture 2: Preprocessing & Indexing** | Tokenization (case, hyphens, tech terms), Stop-word Removal, Stemming (Snowball/Porter), and Vocabulary Trade-offs | Custom technical tokenizer + Snowball Stemmer + sorted postings list inverted index (`inverted_index.py`). |

---

## 🏗️ 2. End-to-End Data Engineering Architecture

The data pipeline operates strictly in the **offline indexing phase** to absorb the computational overhead once, enabling real-time millisecond retrieval during online user queries:

```mermaid
flowchart TD
    subgraph DataCollection["1. Data Ingestion & Engineering"]
        GH[GitHub REST API] -->|Star Range Slicing| Collector[github_collector.py]
        Collector --> RateLimit[Rate-Limit Tracking & Backoff]
        RateLimit --> Dedup{Repository already collected?}
        Dedup -->|Duplicate| Skip[Skip Repository]
        Dedup -->|New| RawJSONL[(data/raw/repositories.jsonl)]
    end

    subgraph DataCleaning["2. Cleaning & Noise Removal"]
        RawJSONL --> CleanerEngine[data_cleaner.py]
        CleanerEngine --> StripBadges[Strip CI/CD Badges & SVGs]
        CleanerEngine --> StripBoilerplate[Remove License & Contributor Tables]
        CleanerEngine --> StripHTML[Parse HTML via BeautifulSoup]
        CleanerEngine --> CleanJSONL[(data/processed/clean_repositories.jsonl)]
    end

    subgraph PreprocessingChunking["3. Semantic Chunking & IR Preprocessing (Lecture 2)"]
        CleanJSONL --> ChunkEngine[Section-Aware Hierarchical Chunker]
        ChunkEngine --> ChunksOut[(697 Chunks with Metadata Headers)]
        CleanJSONL --> Tokenizer[Technical Tokenizer: react-native, c++]
        Tokenizer --> StopWords[Stop-Words Removal]
        StopWords --> Stemmer[Snowball Stemmer]
        Stemmer --> Postings[Sorted Postings Inverted Index]
    end
```

---

## 🚀 3. Data Collection & Ingestion Engine

### 3.1 Overcoming API Search Constraints via Star Range Slicing
The GitHub REST API `/search/repositories` imposes a strict ceiling: **maximum 1,000 search results** per query string. 
To reliably retrieve repositories across categories without being truncated at 1,000, we implemented **Star-Tier Slicing** in [`github_collector.py`](../backend/data_pipeline/github_collector.py):

```python
STAR_TIERS = [
    ">5000",
    "2000..5000",
    "800..1999",
    "300..799",
    "100..299",
]
```

### 3.2 Category-Topic Matrix
Data collection partitions repositories into 5 major core domains of computer science:
1. `web_development`: (`react`, `vue`, `angular`, `frontend`, `fullstack`, `nextjs`, `svelte`)
2. `mobile_development`: (`flutter`, `react-native`, `android`, `ios`, `swift`, `kotlin`)
3. `ai_machine_learning`: (`machine-learning`, `deep-learning`, `llm`, `computer-vision`, `nlp`, `rag`)
4. `backend_development`: (`fastapi`, `spring-boot`, `microservices`, `django`, `nodejs`, `golang`)
5. `developer_tools`: (`developer-tools`, `cli`, `devops`, `docker`, `kubernetes`, `testing`, `automation`)

### 3.3 Atomic Streaming Storage (`.jsonl`)
Instead of monolithic JSON arrays (`repositories.json`), the pipeline streams records line-by-line as **JSON Lines (`.jsonl`)**:
- **Crash-Resilient:** If a network failure occurs after collecting 500 repositories, the 500 records are safely persisted on disk.
- **Memory-Efficient:** Downstream indexers process records using lazy streaming generators (`O(1)` memory overhead) rather than loading gigabytes of raw JSON into RAM.

---

## 🧹 4. Data Cleaning & Markdown Noise Removal (`data_cleaner.py`)

Raw README files on GitHub contain heavy visual and operational artifacts that degrade BM25 term weighting and dense vector embeddings. Implemented in [`backend/data_pipeline/data_cleaner.py`](../backend/data_pipeline/data_cleaner.py):

### 4.1 Noise Removal Filters
1. **CI/CD Badges & Shields:** Strips `[![Build](...)]` and `![badge](...)` markdown constructs.
2. **Inline Graphics & SVGs:** Removes raw SVG vectors and base64-encoded image payloads.
3. **HTML Tag Normalization:** Uses `BeautifulSoup(text, "html.parser").get_text(separator=" ")` to convert raw HTML blocks (e.g. `<div align="center">`) into clean readable text.
4. **URL Filtering:** Replaces `[Link Text](http://...)` with just `Link Text`, removing raw URLs.
5. **Boilerplate Sections:** Regex-based removal of non-functional sections:
   - `## License` / `MIT License`
   - `## Contributors` / `all-contributors` tables
   - `## Sponsors` / `Donations` / `Backers`
6. **Whitespace Normalization:** Compresses consecutive spaces and excessive newlines into uniform paragraph boundaries.

### 4.2 Data Cleaning Impact (Empirical Proof)
Running `python -m backend.data_pipeline.data_cleaner` produces the following verified metrics:

```text
=== Processing Completed Successfully ===
  repositories_processed: 96
  total_chunks_created: 697
  avg_chunks_per_repo: 7.26
  raw_characters: 3,373,301 characters
  cleaned_characters: 1,771,114 characters
  reduction_percentage: 47.50% noise reduction
  output_path: data/processed/clean_repositories.jsonl
```

> **Key Achievement:** **47.50% of the raw corpus size was identified as non-informational noise** (badges, base64 images, licensing tables) and eliminated, substantially increasing signal-to-noise ratio for TF-IDF and BM25 term matching.

---

## 🧩 5. Section-Aware Hierarchical Chunking

Large README files often exceed 8,000 words, far exceeding transformer and bi-encoder context windows. Rather than arbitrary fixed-window sliding chunking (which cuts sentences in half), we implemented **Section-Aware Hierarchical Chunking**:

1. **Header Boundary Detection:** Splits documents along markdown headers (`#`, `##`, `###`).
2. **Context-Preserving Metadata Header:** Every chunk has a prepended structured header:
   ```text
   [Repository: {full_name} | Language: {language} | Category: {category} | Topics: {topics}]
   Summary: {description}
   {section_text}
   ```
   *Benefit:* When a dense vector or BM25 query matches a single chunk, the system retains full awareness of which repository, language, and category that snippet belongs to.
3. **Word Budget Sub-splitting:** Oversized sections (>300 words) are split cleanly at paragraph boundaries (`\n\n`).
4. **Chunk Capping:** Capped at 8 chunks per repository to prevent massive repositories from dominating vector index memory.

---

## 🔤 6. Text Preprocessing Pipeline for Information Retrieval (`inverted_index.py`)

Following **Lecture 2**, text representation requires a 4-stage transformation pipeline:

```
Raw Text  ──>  [1. Tokenization]  ──>  [2. Stop Words Removal]  ──>  [3. Stemming]  ──>  [4. Sorted Postings List]
```

### 6.1 Technical Tokenization
Standard whitespace tokenization breaks on programming terminology. Our tokenizer preserves technical hyphenated terms and programming symbols:
```python
tokens = re.findall(r"[a-zA-Z0-9_\-\.\+]{2,}", text.lower())
```
- Preserves: `react-native`, `c++`, `spring-boot`, `.NET`, `vue.js`.

### 6.2 Stop Words Removal
Filters out high-frequency functional English words (`the`, `is`, `at`, `which`, `on`) that inflate index size without adding discriminative search value (Lecture 2, Slide 5).

### 6.3 Morphological Stemming (Snowball Algorithm)
We integrate the **Snowball Stemmer** (`py_rust_stemmers` / Porter-variant):
- `playing` $\to$ `play`
- `connection` $\to$ `connect`
- `running` $\to$ `run`
- `studies` $\to$ `studi`

**Trade-off Analysis (Lecture 2, Slide 8):**
- *Over-stemming risk:* `universe` and `university` collapsing to `univers`.
- *Under-stemming risk:* Irregular forms remaining separate.
- *Decision:* English Snowball stemmer strikes the optimal balance between high Recall without collapsing technical terms.

### 6.4 Inverted Index with Sorted Postings Lists
Constructs a dictionary mapping `term -> sorted list of document IDs`:
```python
"flutter": [20, 22, 60, 91]
"firebase": [22, 60, 75]
```
Sorted integer arrays allow **$O(L_1 + L_2)$ linear two-pointer merge** operations for `AND` (intersection) and `OR` (union) queries without scanning document text!

---

## 📂 7. Data Schemas

### 7.1 Raw Data Schema (`data/raw/repositories.jsonl`)
```json
{
  "id": 31792824,
  "name": "flutter",
  "full_name": "flutter/flutter",
  "description": "Flutter makes it easy and fast to build beautiful apps for mobile and beyond",
  "readme": "# Flutter\n\n[![Build Status](https://cirrus-ci.com/...)](...)\n...",
  "language": "Dart",
  "topics": ["cross-platform", "dart", "flutter", "mobile"],
  "stars": 181141,
  "forks": 27500,
  "open_issues": 12400,
  "url": "https://github.com/flutter/flutter",
  "category": "mobile_development",
  "collected_at": "2026-11-19T22:38:00Z"
}
```

### 7.2 Processed Clean Data Schema (`data/processed/clean_repositories.jsonl`)
```json
{
  "id": 31792824,
  "name": "flutter",
  "full_name": "flutter/flutter",
  "description": "Flutter makes it easy and fast to build beautiful apps for mobile and beyond",
  "language": "Dart",
  "topics": ["cross-platform", "dart", "flutter", "mobile"],
  "stars": 181141,
  "forks": 27500,
  "open_issues": 12400,
  "url": "https://github.com/flutter/flutter",
  "category": "mobile_development",
  "searchable_text": "flutter flutter/flutter Flutter makes it easy and fast... cross-platform dart",
  "cleaned_readme_preview": "Flutter makes it easy and fast to build beautiful apps for mobile and beyond...",
  "chunks": [
    {
      "chunk_id": "flutter/flutter#0",
      "text": "[Repository: flutter/flutter | Language: Dart | Category: mobile_development | Topics: cross-platform, dart, flutter, mobile]\nSummary: Flutter makes it easy...\nOverview and architecture details...",
      "word_count": 142
    }
  ]
}
```

---

## 🧪 8. Execution & Verification Guide

All scripts are modular and can be independently executed and verified from PowerShell:

```powershell
# 1. Activate virtual environment (from the project root)
cd opensource-finder
.\.venv\Scripts\Activate.ps1

# 2. Run Data Cleaning & Chunking Pipeline
python -m backend.data_pipeline.data_cleaner

# 3. Build and Test Inverted Index (Text Preprocessing, Stemming, Postings Merge)
python -m backend.app.services.inverted_index
```

---

## 🏆 9. Role Contributions & Deliverables Checklist

- [x] **Data Ingestion Engine:** Implemented star-range slicing in `github_collector.py` to overcome 1,000 search API caps.
- [x] **Noise Removal & Cleaning:** Achieved **47.50% noise reduction** across 3.37M characters in `data_cleaner.py`.
- [x] **Semantic Chunking:** Produced **697 context-aware chunks** with structured metadata headers.
- [x] **IR Preprocessing & Inverted Index:** Implemented technical tokenization, stop-words removal, Snowball stemming, and sorted postings lists in `inverted_index.py`.
