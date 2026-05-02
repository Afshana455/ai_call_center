import os
import csv
import json


def extract_text(filepath: str) -> str:

    ext = os.path.splitext(filepath)[1].lower()

    if ext == ".pdf":
        return _extract_pdf(filepath)
    elif ext == ".docx":
        return _extract_docx(filepath)
    elif ext == ".txt":
        return _extract_txt(filepath)
    elif ext == ".csv":
        return _extract_csv(filepath)
    elif ext == ".json":
        return _extract_json(filepath)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _extract_pdf(filepath: str) -> str:
    from pypdf import PdfReader
    reader = PdfReader(filepath)
    pages = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages.append(text.strip())
    return "\n\n".join(pages)


def _extract_docx(filepath: str) -> str:
    from docx import Document
    doc = Document(filepath)
    paragraphs = []
    for para in doc.paragraphs:
        if para.text.strip():
            paragraphs.append(para.text.strip())
    return "\n\n".join(paragraphs)


def _extract_txt(filepath: str) -> str:
    with open(filepath, encoding="utf-8", errors="ignore") as f:
        return f.read()


def _extract_csv(filepath: str) -> str:
    rows = []
    with open(filepath, encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Convert each row to a readable sentence
            line = " | ".join(f"{k}: {v}" for k, v in row.items() if v)
            rows.append(line)
    return "\n".join(rows)


def _extract_json(filepath: str) -> str:
    with open(filepath, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        parts = []
        for item in data:
            if isinstance(item, dict):
                # Convert each dict entry to readable text
                text = item.get("content") or item.get("text") or json.dumps(item)
                parts.append(text)
        return "\n\n".join(parts)
    return json.dumps(data, indent=2)


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end - overlap
    return chunks