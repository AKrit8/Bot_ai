from typing import Iterable, List, Set

from io import BytesIO

from PyPDF2 import PdfReader
from docx import Document


def parse_resume_file(file_bytes: bytes, file_name: str) -> str:
    name_lower = (file_name or "").lower()
    if name_lower.endswith(".pdf"):
        return _extract_text_from_pdf(file_bytes)
    if name_lower.endswith(".docx"):
        return _extract_text_from_docx(file_bytes)
    if name_lower.endswith(".txt"):
        return file_bytes.decode("utf-8", errors="ignore")
    # Fallback: try text decode
    return file_bytes.decode("utf-8", errors="ignore")


def parse_resume_text(text: str) -> str:
    return text or ""


def extract_skill_tokens(text: str) -> List[str]:
    import re
    tokens = re.split(r"[^A-Za-zА-Яа-я0-9+#./-]+", text or "")
    cleaned = []
    for t in tokens:
        t = t.strip().strip(".,:;()[]{}")
        if len(t) < 2:
            continue
        if t.isdigit():
            continue
        cleaned.append(t)
    return cleaned


def normalize_skills(tokens: Iterable[str]) -> List[str]:
    return [t.lower() for t in tokens]


def _extract_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(BytesIO(file_bytes))
    parts: List[str] = []
    for page in reader.pages:
        try:
            parts.append(page.extract_text() or "")
        except Exception:
            continue
    return "\n".join(parts)


def _extract_text_from_docx(file_bytes: bytes) -> str:
    bio = BytesIO(file_bytes)
    doc = Document(bio)
    parts: List[str] = []
    for p in doc.paragraphs:
        parts.append(p.text)
    return "\n".join(parts)