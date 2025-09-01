# utils/resume_parser.py
import io
from PyPDF2 import PdfReader
from docx import Document

def extract_text_from_file(filename: str, content_bytes: bytes) -> str:
    """Extract text from uploaded file bytes (pdf or docx)."""
    name = filename.lower()
    if name.endswith(".pdf"):
        return _pdf_bytes_to_text(content_bytes)
    elif name.endswith(".docx"):
        return _docx_bytes_to_text(content_bytes)
    else:
        return ""

def _pdf_bytes_to_text(b: bytes) -> str:
    with io.BytesIO(b) as bio:
        reader = PdfReader(bio)
        texts = []
        for page in reader.pages:
            try:
                texts.append(page.extract_text() or "")
            except Exception:
                continue
        return "\n".join(texts)

def _docx_bytes_to_text(b: bytes) -> str:
    with io.BytesIO(b) as bio:
        doc = Document(bio)
        return "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
