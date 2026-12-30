"""Decide whether a listing belongs in the directory.

The model sees the category, instrument, brand, model, part names, and whether
a photograph is attached. It does not see a serial, a phone, or a PDF.
When the model key is empty, the listing waits for the portal operator.
"""

from __future__ import annotations

import logging

from app.llm import complete_json, configured
from app.prompts import REVIEW_SYSTEM, review_user

logger = logging.getLogger("equip")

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
