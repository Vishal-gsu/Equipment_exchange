"""Record whether a model call ran or a stored answer was reused.

The log keeps purpose, input key, model, reuse, and time. It does not keep
serials, phones, PDF bodies, prompts, or responses.
"""

from __future__ import annotations

import hashlib
import re

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import LlmCall

_PRIVATE = re.compile(
    r"(serial|phone|pdf|mailto:|@|\+?\d[\d\s().-]{7,}\d)",
    re.IGNORECASE,
)


def input_key(*parts: object) -> str:
    """A stable key from public catalog fields. Private values are refused."""
    raw = "|".join(" ".join(str(part or "").split()) for part in parts)
    if _PRIVATE.search(raw):
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        return f"hash:{digest}"
    if len(raw) <= 200:
        return raw
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def record_llm_call(db: Session, *, purpose: str, key: str, reused: bool) -> LlmCall:
    settings = get_settings()
    row = LlmCall(
        purpose=(purpose or "")[:40],
        input_key=(key or "")[:200],
        model=(settings.llm_model or "")[:80],
        reused=bool(reused),
    )
    db.add(row)
    db.flush()
    return row
