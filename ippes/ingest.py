"""Turn an uploaded proposal (PDF, TXT or JSON) into a bid of page-addressed passages."""
from __future__ import annotations

import io
import json
import re
import uuid

from ippes.case import Bid, bid_from_dict

MAX_BYTES = 8 * 1024 * 1024
MAX_PAGES = 100
MAX_CHARACTERS = 700_000
WINDOW_WORDS = 90

_MARKER = re.compile(r"^p\d+[a-z]$")
_FURNITURE = re.compile(r"^(Synthetic case document|Page \d+ of \d+)", re.IGNORECASE)
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")


class ImportError_(ValueError):
    """The file cannot be turned into a bid; the message says why."""


def read_bid(filename: str, content: bytes) -> Bid:
    if len(content) > MAX_BYTES:
        raise ImportError_("Choose a file up to 8 MB.")
    name, _, extension = filename.rpartition(".")
    name = re.sub(r"[_-]+", " ", name).strip() or "Imported proposal"
    extension = extension.lower()
    if extension == "pdf":
        pages = _pdf_pages(content)
    elif extension == "txt":
        pages = _text_pages(content.decode("utf-8", errors="replace"))
    elif extension == "json":
        return _json_bid(content, name)
    else:
        raise ImportError_("Choose a PDF, TXT or JSON file.")
    return _bid(name, pages)


def _bid(name: str, pages: list[dict]) -> Bid:
    pages = [p for p in pages if p["passages"]]
    if not pages:
        raise ImportError_("No readable text found. Scanned pages need OCR before import.")
    if sum(len(x["text"]) for p in pages for x in p["passages"]) > MAX_CHARACTERS:
        raise ImportError_("This proposal has more text than the 700,000-character limit.")
    return bid_from_dict({"id": f"upload-{uuid.uuid4().hex[:8]}", "name": name[:100],
                          "summary": "Imported for this session", "pages": pages})


def _pdf_pages(content: bytes) -> list[dict]:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError
    try:
        reader = PdfReader(io.BytesIO(content))
        if len(reader.pages) > MAX_PAGES:
            raise ImportError_("Choose a PDF with at most 100 pages.")
        texts = [page.extract_text() or "" for page in reader.pages]
    except PdfReadError as error:
        raise ImportError_("The PDF could not be read.") from error
    return [_pdf_page(number, text) for number, text in enumerate(texts, start=1)]


def _pdf_page(number: int, text: str) -> dict:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    markers = [i for i, line in enumerate(lines) if _MARKER.match(line)]
    if not markers:
        return {"title": f"Page {number}", "passages": _windows(" ".join(lines), number)}
    passages = []
    for k, start in enumerate(markers):
        end = markers[k + 1] if k + 1 < len(markers) else len(lines)
        body = [line for line in lines[start + 1:end] if not _FURNITURE.match(line)]
        if body:
            passages.append({"id": lines[start], "text": " ".join(body)})
    title = lines[markers[0] - 1] if markers[0] > 0 else f"Page {number}"
    return {"title": title, "passages": passages}


def _text_pages(text: str) -> list[dict]:
    pages = re.split(r"\f|\n\s*---\s*PAGE\s*---\s*\n", text.replace("\r\n", "\n"), flags=re.IGNORECASE)
    result = []
    for number, page in enumerate(pages, start=1):
        paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", page) if p.strip()]
        windows = [w for paragraph in paragraphs for w in _split(paragraph)]
        result.append({"title": f"Page {number}",
                       "passages": [{"id": f"p{number}-{i}", "text": w} for i, w in enumerate(windows, start=1)]})
    return result


def _windows(text: str, page: int) -> list[dict]:
    return [{"id": f"p{page}-{i}", "text": w} for i, w in enumerate(_split(" ".join(text.split())), start=1)]


def _split(paragraph: str) -> list[str]:
    """Keep short paragraphs whole; cut long ones into windows of whole sentences."""
    if len(paragraph.split()) <= WINDOW_WORDS + 30:
        return [paragraph] if paragraph else []
    windows, current = [], []
    for sentence in _SENTENCE.split(paragraph):
        if current and len(" ".join(current + [sentence]).split()) > WINDOW_WORDS:
            windows.append(" ".join(current))
            current = []
        current.append(sentence)
    if current:
        windows.append(" ".join(current))
    return windows


def _json_bid(content: bytes, name: str) -> Bid:
    try:
        raw = json.loads(content)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ImportError_("The JSON file could not be parsed.") from error
    if not isinstance(raw, dict) or not isinstance(raw.get("pages"), list):
        raise ImportError_("A JSON bid needs a pages list, as in data/bids.json.")
    try:
        pages = [{"title": str(p.get("title", f"Page {i}")),
                  "passages": [{"id": str(x["id"]), "text": str(x["text"]).strip()} for x in p["passages"]]}
                 for i, p in enumerate(raw["pages"], start=1)]
    except (KeyError, TypeError, AttributeError) as error:
        raise ImportError_("Each page needs passages with an id and text.") from error
    return _bid(str(raw.get("name") or name), pages)
