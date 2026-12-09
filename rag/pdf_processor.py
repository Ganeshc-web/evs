import fitz
import re

from config.settings import (
    CHUNK_SIZE,
    CHUNK_OVERLAP
)


def extract_pdf(file_bytes):

    pdf = fitz.open(
        stream=file_bytes,
        filetype="pdf"
    )

    pages = []

    for page_number, page in enumerate(pdf):

        text = page.get_text()

        if text.strip():

            pages.append({
                "page": page_number + 1,
                "text": text
            })

    return pages


def detect_chapter(text):

    patterns = [

        r"Chapter\s+\d+\s*[:\-]?\s*.*",

        r"CHAPTER\s+\d+\s*[:\-]?\s*.*",

        r"\bUnit\s+\d+\s*[:\-]?\s*.*"

    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            return match.group(0).strip()

    return None


def create_chunks(pages):

    chunks = []

    current_chapter = "General Content"

    for page in pages:

        text = page["text"]

        chapter = detect_chapter(text)

        if chapter:

            current_chapter = chapter

        start = 0

        while start < len(text):

            end = start + CHUNK_SIZE

            chunk_text = text[start:end]

            if len(chunk_text.strip()) > 50:

                chunks.append({

                    "text": chunk_text,

                    "chapter": current_chapter,

                    "page": page["page"]

                })

            start += CHUNK_SIZE - CHUNK_OVERLAP

    return chunks


def process_pdf(file_bytes):

    pages = extract_pdf(file_bytes)

    chunks = create_chunks(pages)

    chapters = list(set(

        chunk["chapter"]

        for chunk in chunks

    ))

    return chunks, sorted(chapters)