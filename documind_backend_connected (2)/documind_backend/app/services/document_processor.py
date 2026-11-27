import io
from pathlib import Path
import pymupdf
from docx import Document as DocxDocument
from app.config import CHUNK_SIZE, CHUNK_OVERLAP


def _extract_docx_text(file_bytes: bytes) -> str:
    doc = DocxDocument(io.BytesIO(file_bytes))
    parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def extract_pages(filename: str, file_bytes: bytes) -> list[dict]:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        result = []
        with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
            for page_num, page in enumerate(pdf, start=1):
                text = page.get_text("text").strip()
                if text:
                    result.append({"page_number": page_num, "text": text})
        return result
    if ext == ".docx":
        text = _extract_docx_text(file_bytes).strip()
        return [{"page_number": None, "text": text}] if text else []
    if ext == ".txt":
        text = file_bytes.decode("utf-8-sig", errors="replace").strip()
        return [{"page_number": None, "text": text}] if text else []
    raise ValueError("Only PDF, DOCX and TXT files are supported.")


def split_text(text: str) -> list[str]:
    normalized = "\n".join(" ".join(line.split()) for line in text.splitlines() if line.strip())
    if not normalized:
        return []
    chunks, start = [], 0
    overlap = min(CHUNK_OVERLAP, max(0, CHUNK_SIZE - 1))
    while start < len(normalized):
        end = min(start + CHUNK_SIZE, len(normalized))
        if end < len(normalized):
            boundary = max(
                normalized.rfind("\n", start, end),
                normalized.rfind(". ", start, end),
                normalized.rfind(" ", start, end),
            )
            if boundary > start + int(CHUNK_SIZE * 0.55):
                end = boundary + (1 if normalized[boundary] == "." else 0)
        part = normalized[start:end].strip()
        if part:
            chunks.append(part)
        if end >= len(normalized):
            break
        start = max(end - overlap, start + 1)
    return chunks


def make_chunks(pages: list[dict]) -> list[dict]:
    result = []
    for page in pages:
        for part in split_text(page["text"]):
            result.append({"page_number": page["page_number"], "content": part})
    return result
