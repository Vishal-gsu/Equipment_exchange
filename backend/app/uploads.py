"""Photograph and PDF checks. The stored name is generated here."""

from __future__ import annotations

import os
from pathlib import Path

from app.logic import RuleError

MAX_BYTES = 8_000_000
IMAGE_MAX_BYTES = 4_000_000
PDF_MAX_BYTES = 5_000_000


def max_bytes(kind: str) -> int:
    if kind == "pdf":
        return PDF_MAX_BYTES
    if kind == "image":
        return IMAGE_MAX_BYTES
    return MAX_BYTES

_MIME_SUFFIX = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}


def detected_mime(kind: str, raw: bytes) -> str:
    if kind not in {"image", "pdf"}:
        raise RuleError("invalid", "Attach a photograph or a PDF.")
    limit = max_bytes(kind)
    label = "4 MB" if kind == "image" else "5 MB"
    if not raw or len(raw) < 16:
        raise RuleError("invalid", f"The file must be present and under {label}.")
    if len(raw) > limit:
        raise RuleError("invalid", f"The file must be present and under {label}.")
    if kind == "pdf":
        if raw.startswith(b"%PDF-"):
            return "application/pdf"
        raise RuleError("invalid", "Attach a PDF.")
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if len(raw) >= 12 and raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        return "image/webp"
    raise RuleError("invalid", "Attach a JPEG, PNG, GIF, or WebP photograph.")


def stored_name(equipment_id: int, kind: str, mime: str) -> str:
    suffix = _MIME_SUFFIX[mime]
    return f"{equipment_id}-{kind}-{os.urandom(8).hex()}{suffix}"


def safe_path(storage: Path, name: str) -> Path | None:
    if not name or name != Path(name).name or ".." in name or "/" in name or "\\" in name:
        return None
    root = storage.resolve()
    path = (root / name).resolve()
    if path.parent != root:
        return None
    return path


def write_bytes(path: Path, raw: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.part")
    temporary.write_bytes(raw)
    temporary.replace(path)
