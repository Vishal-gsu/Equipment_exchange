"""Read a PDF the institute uploaded.

A page with a text layer is read directly. A page that is only a picture is
sent to a CPU OCR model (RapidOCR on ONNX Runtime). The upload still succeeds
when OCR is unavailable.
"""

from __future__ import annotations

import io
import logging
import re

logger = logging.getLogger("equip")

_MAX_CHARS = 20_000
_engine = None


def text_pdf(text: str) -> bytes:
    """A one-page PDF whose text layer is the given sentence. Used for samples and tests."""
    safe = "".join(ch if 32 <= ord(ch) < 127 else " " for ch in text)
    safe = safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 72 700 Td ({safe}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets[1:]:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    )
    return bytes(out)


def read_pdf(raw: bytes) -> str:
    pages = _text_pages(raw)
    pieces = []
    short = []
    for index, page in enumerate(pages):
        if _enough(page):
            pieces.append(page)
        else:
            short.append(index)
    if short:
        pieces.append(_ocr_pdf_pages(raw, short))
    if not pages and not pieces:
        pieces.append(_ocr_pdf_pages(raw, None))
    return _clip("\n".join(piece for piece in pieces if piece).strip())


def snippet(text: str, needle: str) -> str:
    """A short excerpt around the words that matched, without long number runs."""
    source = text or ""
    folded = " ".join(source.lower().split())
    key = " ".join((needle or "").lower().split())
    at = folded.find(key) if key else -1
    if at < 0:
        excerpt = source[:160]
    else:
        start = max(0, at - 40)
        excerpt = source[start : start + 160]
    cleaned = re.sub(r"\d{5,}", "", excerpt)
    return " ".join(cleaned.split())[:160]


def _text_pages(raw: bytes) -> list[str]:
    try:
        from pypdf import PdfReader
    except ImportError:
        logger.warning("pypdf is not installed, so the text layer was skipped")
        return []
    try:
        reader = PdfReader(io.BytesIO(raw))
        return [(page.extract_text() or "") for page in reader.pages]
    except Exception:
        logger.exception("pdf text layer failed")
        return []


def _enough(text: str) -> bool:
    return sum(ch.isalpha() for ch in text) >= 40


def _ocr_pdf_pages(raw: bytes, indexes: list[int] | None) -> str:
    try:
        import pypdfium2 as pdfium
    except ImportError:
        logger.warning("pypdfium2 is not installed, so scanned pages were skipped")
        return ""
    try:
        document = pdfium.PdfDocument(raw)
    except Exception:
        logger.exception("pdf render failed")
        return ""
    chosen = range(len(document)) if indexes is None else indexes
    lines = []
    try:
        for index in chosen:
            if index < 0 or index >= len(document):
                continue
            page = document[index]
            bitmap = page.render(scale=2)
            lines.append(_ocr_image(bitmap.to_pil()))
            page.close()
    except Exception:
        logger.exception("ocr failed")
    finally:
        document.close()
    return "\n".join(line for line in lines if line)


def _ocr_image(image) -> str:
    global _engine
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        logger.warning("rapidocr is not installed, so CPU OCR was skipped")
        return ""
    try:
        if _engine is None:
            _engine = RapidOCR()
        result, _elapsed = _engine(image)
    except Exception:
        logger.exception("ocr model failed")
        return ""
    if not result:
        return ""
    return " ".join(str(item[1]) for item in result if len(item) > 1 and item[1])


def _clip(text: str) -> str:
    return (text or "").strip()[:_MAX_CHARS]
