import re
import nltk
from typing import List, Dict, Any
from loguru import logger

# Download required NLTK data
try:
    nltk.data.find("tokenizers/punkt")
except LookupError:
    nltk.download("punkt", quiet=True)

try:
    nltk.data.find("tokenizers/punkt_tab")
except LookupError:
    nltk.download("punkt_tab", quiet=True)


def extract_text_from_pdf(file_path: str) -> List[Dict[str, Any]]:
    """Extract text from PDF with page numbers."""
    from pypdf import PdfReader

    pages = []
    try:
        reader = PdfReader(file_path)
        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append({
                    "page_number": page_num,
                    "text": text
                })
        logger.info(f"Extracted {len(pages)} pages from PDF")
    except Exception as e:
        logger.error(f"PDF extraction failed: {e}")
        raise

    return pages


def extract_text_from_docx(file_path: str) -> List[Dict[str, Any]]:
    """Extract text from DOCX file."""
    from docx import Document

    try:
        doc = Document(file_path)
        full_text = "\n".join([para.text for para in doc.paragraphs if para.text.strip()])
        logger.info("Extracted text from DOCX")
        return [{"page_number": 1, "text": full_text}]
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        raise


def extract_text_from_txt(file_path: str) -> List[Dict[str, Any]]:
    """Extract text from TXT file."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        logger.info("Extracted text from TXT")
        return [{"page_number": 1, "text": text}]
    except Exception as e:
        logger.error(f"TXT extraction failed: {e}")
        raise


def clean_text(text: str) -> str:
    """
    Clean and normalize extracted text.
    Removes noise while preserving meaning.
    """
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)

    # Remove special characters but keep punctuation
    text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)\[\]\{\}\"\'\/\@\#\%\&\*\+\=]', '', text)

    # Remove repeated punctuation
    text = re.sub(r'\.{3,}', '...', text)
    text = re.sub(r'\-{2,}', '-', text)

    # Fix spacing around punctuation
    text = re.sub(r'\s+([\.,:;!?])', r'\1', text)

    return text.strip()


def semantic_chunk(
    text: str,
    chunk_size: int = 512,
    overlap: int = 50,
    page_number: int = 1,
) -> List[Dict[str, Any]]:
    """
    Split text into semantic chunks using sentence boundaries.
    Better than fixed-size chunking — preserves meaning.
    """
    # Split into sentences using NLTK
    sentences = nltk.sent_tokenize(text)

    chunks = []
    current_chunk = []
    current_length = 0
    start_char = 0

    for sentence in sentences:
        sentence_length = len(sentence.split())

        # If adding this sentence exceeds chunk size, save current chunk
        if current_length + sentence_length > chunk_size and current_chunk:
            chunk_text = " ".join(current_chunk)
            chunks.append({
                "content": chunk_text,
                "content_length": len(chunk_text),
                "page_number": page_number,
                "start_char": start_char,
                "end_char": start_char + len(chunk_text),
            })

            # Overlap: keep last N words for context continuity
            overlap_words = " ".join(current_chunk[-overlap:]).split()
            current_chunk = overlap_words
            current_length = len(overlap_words)
            start_char = start_char + len(chunk_text) - len(" ".join(overlap_words))

        current_chunk.append(sentence)
        current_length += sentence_length

    # Save the last chunk
    if current_chunk:
        chunk_text = " ".join(current_chunk)
        chunks.append({
            "content": chunk_text,
            "content_length": len(chunk_text),
            "page_number": page_number,
            "start_char": start_char,
            "end_char": start_char + len(chunk_text),
        })

    logger.info(f"Created {len(chunks)} chunks from page {page_number}")
    return chunks


def process_document(file_path: str, file_type: str) -> List[Dict[str, Any]]:
    """
    Full pipeline:
    File → Extract → Clean → Chunk → Return
    """
    # Step 1: Extract text based on file type
    if file_type == "pdf":
        pages = extract_text_from_pdf(file_path)
    elif file_type == "docx":
        pages = extract_text_from_docx(file_path)
    elif file_type == "txt":
        pages = extract_text_from_txt(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")

    # Step 2: Clean and chunk each page
    all_chunks = []
    for page in pages:
        cleaned = clean_text(page["text"])
        if not cleaned:
            continue
        chunks = semantic_chunk(
            cleaned,
            chunk_size=512,
            overlap=50,
            page_number=page["page_number"],
        )
        all_chunks.extend(chunks)

    logger.info(f"Total chunks created: {len(all_chunks)}")
    return all_chunks