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
        ChunkEngine --> ChunksOut[(703 Chunks with Metadata Headers)]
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
3. **Code Protection:** Markdown code spans and fenced code blocks are escaped first, so tags written inside code (e.g. `` `<script async>` ``) stay as literal text instead of being parsed as HTML. Leftover `<script>`, `<style>` and `<template>` tags are removed so an unclosed one can never hide the rest of a README (see [EDA §7.4](#74-cleaning-impact)).
4. **HTML Tag Normalization:** Uses `BeautifulSoup(text, "html.parser").get_text(separator=" ")` to convert raw HTML blocks (e.g. `<div align="center">`) into clean readable text.
5. **URL Filtering:** Replaces `[Link Text](http://...)` with just `Link Text`, removing raw URLs.
6. **Boilerplate Sections:** Regex-based removal of non-functional sections:
   - `## License` / `MIT License`
   - `## Contributors` / `all-contributors` tables
   - `## Sponsors` / `Donations` / `Backers`
7. **Whitespace Normalization:** Compresses consecutive spaces and excessive newlines into uniform paragraph boundaries.

### 4.2 Data Cleaning Impact (Empirical Proof)
Running `python -m backend.data_pipeline.data_cleaner` produces the following verified metrics:

```text
=== Processing Completed Successfully ===
  repositories_processed: 96
  total_chunks_created: 703
  avg_chunks_per_repo: 7.32
  raw_characters: 3,373,301 characters
  cleaned_characters: 2,105,376 characters
  reduction_percentage: 37.59% noise reduction
  output_path: data/processed/clean_repositories.jsonl
```

> **Key Achievement:** **37.59% of the raw corpus size was identified as non-informational noise** (badges, base64 images, licensing tables) and eliminated, substantially increasing signal-to-noise ratio for TF-IDF and BM25 term matching.
>
> **Corrected by the EDA:** this figure used to read 47.50%. The EDA ([§7.4](#74-cleaning-impact)) found that about 10 percentage points of it were real content lost to a parsing bug in 5 READMEs. That bug is now fixed, and 37.59% is the corrected figure.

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
4. **Chunk Capping:** Capped at 8 chunks per repository to prevent massive repositories from dominating vector index memory. The EDA ([§7.5](#75-chunking)) measures the trade-off: 79% of repositories hit the cap, and only 24.1% of cleaned README words reach a chunk.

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

## 📊 7. Exploratory Data Analysis (EDA)

Before the data is handed to the indexing team, the EDA checks four things: **is the data complete and consistent, what does the collection cover, what did cleaning and chunking do to the text, and what does the vocabulary look like for retrieval?**

The full analysis, with code, tables and every number below, is in [`notebooks/exploratory_data_analysis.ipynb`](../notebooks/exploratory_data_analysis.ipynb). Its charts are saved to [`docs/figures/eda/`](figures/eda/).

### 7.1 Dataset at a Glance

| Metric | Value |
|---|---|
| Repositories | 96 (raw) → 96 (processed) |
| Categories | 5, with 18–20 repositories each |
| Fields | 10 (raw) → 14 (processed) |
| README text | 3,373,301 characters (raw) → 2,105,376 (cleaned) |
| Chunks | 703 |
| Tokens / distinct terms | 248,685 / 28,626 |

### 7.2 Data Quality

| Check | Result |
|---|---|
| Duplicate `id` / `full_name` | **0 / 0**: the collector's de-duplication works |
| Empty README or description | **0** |
| Missing `language` | **11 repositories (11.5%)**: curated lists, guides and courses with no code (e.g. `awesome-scalability`, `css-protips`, `llm-course`); 7 are in Web |
| Schema | The raw file has **no `forks`, `open_issues` or `collected_at`** (it was collected with an earlier collector version). The cleaner fills `forks` and `open_issues` with **0 for every repository**: placeholders, not real values |
| Non-English READMEs | **4 are mostly CJK text** (30–56% of characters): `d2l-ai/d2l-zh`, `GitHubDaily/GitHubDaily`, `liyupi/codefather`, `Ebony-Vinyl/dsh-our-free-model` |

### 7.3 Collection Coverage

![Repositories per category](figures/eda/category_balance.png)

- The five categories are **balanced** (18–20 repositories each), so no category dominates the index.
- **37 repositories (39%) carry the query topics of more than one category** (e.g. `react-native` and `expo` match both Mobile and Web), but each is stored with a single category.

![Primary programming language](figures/eda/languages.png)

- **Python (19), TypeScript (18) and JavaScript (13)** make up half the dataset. AI / ML is mostly Python (10 of 18).

![Star distribution](figures/eda/stars_distribution.png)

![Stars by category](figures/eda/stars_by_category.png)

- Stars range from **6,397 to 300,921** (median 43,270), a heavy-tailed distribution.
- **All 96 repositories are in the `>5000` star tier; the other four `STAR_TIERS` slices are empty.** Collection stopped before reaching smaller projects, so the search engine can only return very popular repositories (**popularity bias**).
- AI / ML repositories have a median of about **80,000 stars**, Backend about **15,000**. Any popularity-based ranking boost favours AI / ML.

![Topics](figures/eda/topics.png)

- Every repository has topics (3–20, median 13). Of 638 distinct topics, **468 (73%) appear on only one repository**.
- The top 5 topics, and 11 of the top 20, are the **collection query topics themselves** (blue). They reflect how the data was collected, not independent popularity.

### 7.4 Cleaning Impact

![README length before and after cleaning](figures/eda/readme_cleaning.png)

- READMEs range from 673 to about 390,000 characters (median 11,799).
- Cleaning removes **37.6% of all text**, but the share varies widely per repository: **median 40%, range 3–93%**. The most heavily cleaned READMEs (e.g. `swiper`, 93%) are mostly sponsor logos, badges and links.

**Bug found and fixed during the EDA.** The first EDA run showed `greatfrontend/top-javascript-interview-questions`, a 330,217-character README of real interview questions, keeping only **2,835 characters (99% removed)**. The cause: when a README *mentions* `<script>`, `<style>` or `<template>` in its text (e.g. `` `<script async>` ``, common in web-development READMEs), BeautifulSoup treats it as a real tag, and an unclosed one hides **everything after it**. The fix escapes Markdown code before HTML parsing and removes leftover raw-text tags. `tests/test_data_cleaner.py` covers the case: 6 of its 7 tests fail on the old cleaner and all pass on the fixed one.

| Repository | % removed before fix | % removed after fix |
|---|---|---|
| `greatfrontend/top-javascript-interview-questions` | 99.1% | 5.1% |
| `joshbuchea/HEAD` | 68.6% | 40.8% |
| `thedaviddias/Front-End-Performance-Checklist` | 63.6% | 29.6% |
| `liriliri/eruda` | 59.4% | 55.3% |
| `Tencent/vConsole` | 40.5% | 37.2% |

Overall, the reported noise reduction falls from **47.5% to 37.6%**: about 10 percentage points of the old figure was real content. The interview-questions repository's chunks now hold 4,808 words instead of 377, and it ranks first for an interview-questions search in hybrid, TF-IDF and vector modes.

### 7.5 Chunking

![Chunks per repository and chunk size](figures/eda/chunking.png)

- **76 of 96 repositories (79%) hit the 8-chunk cap**, and 68 have more than 8 sections.
- **Only 24.1% of cleaned README words end up in chunks**, and 36 repositories keep less than half their text. Later sections (installation, API details) are never embedded for vector search or RAG.
- **66 chunks have under 10 words** (a heading with almost no text) and **17 exceed the 300-word limit** (up to 3,036 words), because a single long paragraph or table is never split.

### 7.6 Vocabulary: Zipf's Law and Heaps' Law

![Zipf's law and Heaps' law](figures/eda/zipf_heaps.png)

- Term frequencies follow **Zipf's law** with slope **−0.82** (close to the classic −1): a few terms are very frequent, and **56.0% of terms appear only once**.
- The vocabulary grows by **Heaps' law** with **β = 0.74**, above the 0.4–0.6 typical of English prose. Technical text keeps introducing new identifiers, package names and version strings.
- **Tokenizer issue:** the pattern `[a-zA-Z0-9_\-\.\+]{2,}` keeps `.` so that `vue.js` survives, but it also keeps sentence-final periods. **3,175 terms (11.1%) carry a leading or trailing period** (`code.` ≠ `code`). Stripping them shrinks the vocabulary by 8.8%.

![Most widespread terms](figures/eda/top_terms.png)

- The most widespread terms (`code`, `use`, `using`, `run`, `install`…) appear in more than half of all READMEs, so they get a low IDF and add little to ranking. Ranking by document frequency rather than raw count matters: `phases` occurs 569 times, 99% of them in a single README.

### 7.7 Findings & Recommendations

| # | Finding | Impact on retrieval | Recommendation |
|---|---|---|---|
| 1 | **Fixed:** the cleaner deleted everything after a literal `<script>` / `<style>` / `<template>` mention (5 repos, up to 99% lost) | Real content was missing from every index | Done: code is escaped before HTML parsing; covered by `tests/test_data_cleaner.py` |
| 2 | Only 24.1% of cleaned text reaches the chunks; 79% of repos hit the 8-chunk cap | Vector search and RAG never see later sections | Raise the cap or prioritise informative sections; merge chunks under 10 words; split paragraphs over 300 words |
| 3 | All 96 repos have more than 5,000 stars; lower star tiers are empty | Index covers only very popular projects | Continue collection (with `GITHUB_TOKEN`) so lower star tiers are filled |
| 4 | `forks`, `open_issues`, `collected_at` missing from raw data; cleaner writes 0 placeholders | Misleading zeros if used for ranking or display | Re-collect with the current collector, or drop the placeholder fields |
| 5 | 3,175 terms (11.1%) carry a leading/trailing period | Query `code` misses documents containing `code.` | Strip leading/trailing punctuation in the tokenizer |
| 6 | 4 READMEs are mostly CJK text | English tokenizer and stemmer cannot match them | Detect language; flag or filter non-English READMEs |
| 7 | 11 repos have no language; 37 fit more than one category | Language and category filters hide relevant results | Label missing language as "Documentation / List"; store all matching categories |

**Strengths:** no duplicates, no empty READMEs or descriptions, every repository has topics, and the five categories are balanced.

---

## 📂 8. Data Schemas

### 8.1 Raw Data Schema (`data/raw/repositories.jsonl`)

This is the schema `github_collector.py` writes. The current raw file was collected with an earlier version and has no `forks`, `open_issues` or `collected_at` (see [EDA §7.2](#72-data-quality)).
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

### 8.2 Processed Clean Data Schema (`data/processed/clean_repositories.jsonl`)

With the current raw file, `forks` and `open_issues` are written as `0` for every repository.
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

## 🧪 9. Execution & Verification Guide

All scripts are modular and can be independently executed and verified from PowerShell:

```powershell
# 1. Activate virtual environment (from the project root)
cd opensource-finder
.\.venv\Scripts\Activate.ps1

# 2. Run Data Cleaning & Chunking Pipeline
python -m backend.data_pipeline.data_cleaner

# 3. Build and Test Inverted Index (Text Preprocessing, Stemming, Postings Merge)
python -m backend.app.services.inverted_index

# 4. Run the cleaner's unit tests
python -m unittest discover tests

# 5. Open the Exploratory Data Analysis notebook (re-running it regenerates docs/figures/eda/)
jupyter notebook notebooks/exploratory_data_analysis.ipynb
```

---

## 🏆 10. Role Contributions & Deliverables Checklist

- [x] **Data Ingestion Engine:** Implemented star-range slicing in `github_collector.py` to overcome 1,000 search API caps.
- [x] **Noise Removal & Cleaning:** Achieved **37.59% noise reduction** across 3.37M characters in `data_cleaner.py`, with code protected from HTML parsing and unit tests in `tests/test_data_cleaner.py`.
- [x] **Semantic Chunking:** Produced **703 context-aware chunks** with structured metadata headers.
- [x] **IR Preprocessing & Inverted Index:** Implemented technical tokenization, stop-words removal, Snowball stemming, and sorted postings lists in `inverted_index.py`.
- [x] **Exploratory Data Analysis:** Profiled data quality, collection coverage, cleaning impact, chunking and vocabulary (Zipf's and Heaps' laws) in `notebooks/exploratory_data_analysis.ipynb`, surfacing 7 data issues with recommendations, and fixing the cleaner bug it found.
