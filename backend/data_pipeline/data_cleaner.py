"""
Data Cleaning and Preprocessing Pipeline for OpenSource Finder
Strips markdown noise, normalizes text, and performs section-aware semantic chunking.
"""

import html
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup

from backend.config import PROCESSED_REPOS_FILE as PROCESSED_FILE
from backend.config import RAW_REPOS_FILE as RAW_DATA_PATH

# Markdown code: fenced blocks (``` or ~~~) and inline `code` spans
CODE_SPAN = re.compile(r"```[\s\S]*?```|~~~[\s\S]*?~~~|`[^`\n]+`")

# HTML elements whose content the HTML parser hides from get_text(). If one is left
# unclosed, everything after it disappears from the cleaned README.
RAW_TEXT_BLOCK = re.compile(r"<(script|style|template)\b[^>]*>[\s\S]*?</\1\s*>", re.IGNORECASE)
RAW_TEXT_TAG = re.compile(r"</?(?:script|style|template)\b[^>]*>", re.IGNORECASE)


def _escape_html(match: re.Match) -> str:
    """Escape < and > so the HTML parser keeps code as literal text (get_text() turns them back)."""
    return match.group(0).replace("<", "&lt;").replace(">", "&gt;")


def clean_markdown(text: Optional[str]) -> str:
    """Removes HTML, markdown badges, inline images, and noise from repository READMEs."""
    if not text:
        return ""

    # 1. Remove HTML comments <!-- ... -->
    text = re.sub(r"<!--[\s\S]*?-->", "", text)

    # 2. Remove markdown images & badges: [![alt](img_url)](target_url) and ![alt](img_url)
    text = re.sub(r"\[\!\[.*?\]\(.*?\)\]\(.*?\)", "", text)
    text = re.sub(r"\!\[.*?\]\(.*?\)", "", text)

    # 3. Protect code: tags written inside code (e.g. `<script>`) are text, not HTML
    text = CODE_SPAN.sub(_escape_html, text)

    # 4. Drop <script>/<style>/<template> blocks, then any unclosed leftover tag,
    #    so no stray opening tag can hide the rest of the README
    text = RAW_TEXT_BLOCK.sub(" ", text)
    text = RAW_TEXT_TAG.sub(" ", text)

    # 5. Strip HTML tags using BeautifulSoup for robust handling
    try:
        soup = BeautifulSoup(text, "html.parser")
        text = soup.get_text(separator=" ")
    except Exception:
        text = html.unescape(re.sub(r"<[^>]+>", " ", text))

    # 6. Remove standalone URLs (keep anchor text if in [text](url))
    text = re.sub(r"\[([^\]]+)\]\((?:https?://[^\)]+)\)", r"\1", text)
    text = re.sub(r"https?://\S+", "", text)

    # 7. Remove common boilerplate sections (e.g. License, Contributors, Sponsor)
    boilerplate_patterns = [
        r"(?i)##\s+license[\s\S]*?(?=\n##|\Z)",
        r"(?i)##\s+contributors?[\s\S]*?(?=\n##|\Z)",
        r"(?i)##\s+sponsors?[\s\S]*?(?=\n##|\Z)",
        r"(?i)##\s+acknowledgements?[\s\S]*?(?=\n##|\Z)",
        r"(?i)##\s+donation?[\s\S]*?(?=\n##|\Z)",
    ]
    for pattern in boilerplate_patterns:
        text = re.sub(pattern, "", text)

    # 8. Normalize whitespace: reduce consecutive spaces and blank lines
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)

    return text.strip()


def chunk_document(
    full_name: str,
    description: str,
    language: str,
    category: str,
    topics: List[str],
    cleaned_readme: str,
    max_chunk_words: int = 300,
) -> List[Dict[str, Any]]:
    """Splits a cleaned README into contextual, section-aware chunks for dense embedding and RAG."""
    chunks: List[Dict[str, Any]] = []

    # Metadata header prepended to every chunk so dense retrieval retains repository context
    topics_str = ", ".join(topics) if topics else "none"
    header = (
        f"[Repository: {full_name} | Language: {language} | "
        f"Category: {category} | Topics: {topics_str}]\n"
        f"Summary: {description}\n"
    )

    if not cleaned_readme:
        # Create at least one chunk from metadata + description
        chunks.append({
            "chunk_id": f"{full_name}#0",
            "section": "Overview",
            "text": header,
            "word_count": len(header.split()),
        })
        return chunks

    # Split by markdown headers (# Header) or double newlines
    raw_sections = re.split(r"\n(?=#{1,4}\s+)", cleaned_readme)
    chunk_index = 0

    for section in raw_sections:
        section = section.strip()
        if not section or len(section) < 30:
            continue

        words = section.split()
        if len(words) <= max_chunk_words:
            chunks.append({
                "chunk_id": f"{full_name}#{chunk_index}",
                "text": f"{header}\n{section}",
                "word_count": len(words),
            })
            chunk_index += 1
        else:
            # Sub-split oversized sections by paragraphs
            paragraphs = section.split("\n\n")
            current_buffer: List[str] = []
            current_word_count = 0

            for p in paragraphs:
                p_words = p.split()
                if current_word_count + len(p_words) > max_chunk_words and current_buffer:
                    sub_text = " ".join(current_buffer)
                    chunks.append({
                        "chunk_id": f"{full_name}#{chunk_index}",
                        "text": f"{header}\n{sub_text}",
                        "word_count": current_word_count,
                    })
                    chunk_index += 1
                    current_buffer = []
                    current_word_count = 0

                current_buffer.append(p)
                current_word_count += len(p_words)

            if current_buffer:
                sub_text = " ".join(current_buffer)
                chunks.append({
                    "chunk_id": f"{full_name}#{chunk_index}",
                    "text": f"{header}\n{sub_text}",
                    "word_count": current_word_count,
                })
                chunk_index += 1

    # Cap chunks per repository to 8 to avoid indexing bias toward huge READMEs
    return chunks[:8] if chunks else [{
        "chunk_id": f"{full_name}#0",
        "text": header,
        "word_count": len(header.split()),
    }]


def clean_and_process_dataset(
    input_file: Path = RAW_DATA_PATH,
    output_file: Path = PROCESSED_FILE,
) -> Dict[str, Any]:
    """Processes raw repositories, strips noise, generates chunks, and writes cleaned records."""
    output_file.parent.mkdir(parents=True, exist_ok=True)

    if not input_file.exists():
        raise FileNotFoundError(f"Raw data file not found at {input_file}")

    processed_count = 0
    total_chunks = 0
    total_raw_chars = 0
    total_cleaned_chars = 0

    with open(input_file, "r", encoding="utf-8") as in_f, \
         open(output_file, "w", encoding="utf-8") as out_f:

        for line in in_f:
            line = line.strip()
            if not line:
                continue

            try:
                repo = json.loads(line)
            except json.JSONDecodeError:
                continue

            raw_readme = repo.get("readme") or ""
            total_raw_chars += len(raw_readme)

            cleaned_readme = clean_markdown(raw_readme)
            total_cleaned_chars += len(cleaned_readme)

            chunks = chunk_document(
                full_name=repo.get("full_name", ""),
                description=repo.get("description") or "",
                language=repo.get("language") or "Unknown",
                category=repo.get("category") or "general",
                topics=repo.get("topics") or [],
                cleaned_readme=cleaned_readme,
            )

            # Combined textual representation for lexical BM25 indexing
            searchable_text = (
                f"{repo.get('name', '')} {repo.get('full_name', '')} "
                f"{repo.get('description', '')} "
                f"{' '.join(repo.get('topics', []))} "
                f"{cleaned_readme[:1500]}"
            )

            processed_record = {
                "id": repo.get("id"),
                "name": repo.get("name"),
                "full_name": repo.get("full_name"),
                "description": repo.get("description"),
                "language": repo.get("language"),
                "topics": repo.get("topics", []),
                "stars": repo.get("stars", 0),
                "forks": repo.get("forks", 0),
                "open_issues": repo.get("open_issues", 0),
                "url": repo.get("url"),
                "category": repo.get("category"),
                "searchable_text": searchable_text,
                "cleaned_readme_preview": cleaned_readme[:500],
                "chunks": chunks,
            }

            out_f.write(json.dumps(processed_record, ensure_ascii=False) + "\n")
            processed_count += 1
            total_chunks += len(chunks)

    stats = {
        "repositories_processed": processed_count,
        "total_chunks_created": total_chunks,
        "avg_chunks_per_repo": round(total_chunks / max(processed_count, 1), 2),
        "raw_characters": total_raw_chars,
        "cleaned_characters": total_cleaned_chars,
        "reduction_percentage": round((1 - (total_cleaned_chars / max(total_raw_chars, 1))) * 100, 2),
        "output_path": str(output_file),
    }

    return stats


if __name__ == "__main__":
    print("Running Data Cleaning and Preprocessing Pipeline...")
    results = clean_and_process_dataset()
    print("=== Processing Completed Successfully ===")
    for k, v in results.items():
        print(f"  {k}: {v}")
