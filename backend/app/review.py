"""Decide whether a listing belongs in the directory.

The model sees the category, instrument, brand, model, part names, and whether
a photograph is attached. It does not see a serial, a phone, or a PDF.
When the model key is empty, the listing waits for the portal operator.
A later review reuses the stored verdict when those public fields are unchanged.
"""

from __future__ import annotations

import hashlib
import logging

from app.prompts import REVIEW_SYSTEM, review_user

logger = logging.getLogger("equip")


def listing_fingerprint(*, category: str, name: str, brand: str, model: str, parts: list[str], photo: bool) -> str:
    """Hash the public listing fields the review model is allowed to see."""
    folded_parts = ",".join(sorted(" ".join((part or "").lower().split()) for part in parts if (part or "").strip()))
    raw = "|".join(
        [
            " ".join((category or "").lower().split()),
            " ".join((name or "").lower().split()),
            " ".join((brand or "").lower().split()),
            " ".join((model or "").lower().split()),
            folded_parts,
            "photo" if photo else "nophoto",
        ]
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

ALLOWED = {
    "scientific",
    "instrument",
    "spectrometer",
    "microscope",
    "chromatograph",
    "centrifuge",
    "pump",
    "laser",
}


def review_listing(*, category: str, name: str, brand: str, model: str, parts: list[str], photo: bool) -> dict:
    from app.llm import complete_json, configured

    if not configured():
        return {"verdict": "pending", "reason": "Waiting for the portal operator to review this listing."}
    try:
        data = complete_json(
            REVIEW_SYSTEM,
            review_user(category, name, brand, model, parts, photo),
        )
    except Exception:
        logger.exception("listing review failed")
        return {"verdict": "pending", "reason": "The review could not be finished. It waits for the portal operator."}
    verdict = str(data.get("verdict") or "").strip().lower()
    reason = str(data.get("reason") or "").strip()[:400]
    if verdict not in {"allow", "hold", "refuse"}:
        return {"verdict": "hold", "reason": reason or "The review did not allow this listing."}
    return {"verdict": verdict, "reason": reason or "Reviewed."}
