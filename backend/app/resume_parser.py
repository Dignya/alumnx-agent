"""Local resume text extraction - PDF via PyMuPDF, DOCX via python-docx.
Resumes never leave the server except as model input through the Gemini call."""
from pathlib import Path

import fitz  # PyMuPDF
import docx

ALLOWED = {".pdf", ".docx"}
MAX_BYTES = 5 * 1024 * 1024


class ParseError(Exception):
    pass


def extract_text(path: str) -> str:
    p = Path(path)
    if p.suffix.lower() not in ALLOWED:
        raise ParseError(f"Unsupported file type '{p.suffix}'. Please upload PDF or DOCX.")
    if p.stat().st_size > MAX_BYTES:
        raise ParseError("File is larger than 5 MB.")

    if p.suffix.lower() == ".pdf":
        with fitz.open(p) as doc:
            text = "\n".join(page.get_text() for page in doc)
    else:
        d = docx.Document(str(p))
        parts = [para.text for para in d.paragraphs]
        for table in d.tables:                     # resumes often live in tables
            for row in table.rows:
                parts.append(" | ".join(c.text for c in row.cells))
        text = "\n".join(parts)

    text = text.strip()
    if len(text) < 40:
        raise ParseError("Could not read enough text from this file. "
                         "It may be a scanned image - please upload a text-based resume.")
    return text[:12_000]
