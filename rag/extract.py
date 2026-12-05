"""Turn an uploaded file into clean text for chunking (PDF, DOCX, TXT, Markdown).

Does: `detect_type` checks the extension against an allow-list and the file's first bytes against
the type, `extract_text` reads the text (DOCX headings become Markdown headings, so the
heading-aware chunker works), `normalise` removes control characters and tidies whitespace, and
`to_article` wraps the text so `rag.chunking.chunk_article` can split it.
Must NOT: import `app.*`, execute or render anything in the file, or trust the filename's extension
alone. A file with no readable text raises `ExtractionError`; it never yields an empty document.
"""

import io
import re
import unicodedata
from pathlib import PurePath

from rag.chunking import Article

SUPPORTED = ("pdf", "docx", "txt", "md")
MAX_PDF_PAGES = 300
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class ExtractionError(ValueError):
    """The file cannot be turned into text. The message is safe to show the user."""


def detect_type(filename: str, head: bytes) -> str:
    ext = PurePath(filename or "").suffix.lower().lstrip(".")
    ext = "md" if ext == "markdown" else ext
    if ext not in SUPPORTED:
        raise ExtractionError(f"Unsupported file type. Use one of: {', '.join(SUPPORTED)}.")
    if ext == "pdf" and not head.startswith(b"%PDF-"):
        raise ExtractionError("The file is not a PDF.")
    if ext == "docx" and not head.startswith(b"PK"):
        raise ExtractionError("The file is not a DOCX document.")
    if ext in ("txt", "md") and (b"\x00" in head or head.startswith((b"%PDF-", b"PK"))):
        raise ExtractionError("The file is not plain text.")
    return ext


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ExtractionError("The text file is not valid UTF-8.") from None


def _pdf(data: bytes) -> str:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ExtractionError("The PDF is encrypted.")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise ExtractionError(f"The PDF has more than {MAX_PDF_PAGES} pages.")
        return "\n\n".join((page.extract_text() or "") for page in reader.pages)
    except ExtractionError:
        raise
    except Exception:  # noqa: BLE001 - a parser error text can echo file content
        raise ExtractionError("The PDF could not be read.") from None


def _docx(data: bytes) -> str:
    from docx import Document

    try:
        document = Document(io.BytesIO(data))
        lines: list[str] = []
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue
            style = (paragraph.style.name if paragraph.style is not None else "") or ""
            level = re.match(r"Heading (\d)", style)
            lines.append(f"{'#' * int(level.group(1))} {text}" if level else text)
        for table in document.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if cells:
                    lines.append(" | ".join(cells))
        return "\n\n".join(lines)
    except Exception:  # noqa: BLE001
        raise ExtractionError("The DOCX document could not be read.") from None


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL.sub("", text)
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def extract_text(file_type: str, data: bytes) -> str:
    raw = {"pdf": _pdf, "docx": _docx}.get(file_type, lambda d: _decode(d))(data)
    text = normalise(raw)
    if not text:
        raise ExtractionError("The file contains no extractable text.")
    return text


def to_article(slug: str, title: str, category: str, text: str) -> Article:
    return Article(slug=slug, title=title, category=category, tags=[], summary="", body=text)
