"""Spare search over the catalog and the live listings.

The catalog is category, then instrument, then spare part.
The second table is parts institutes have actually listed, plus a short
excerpt when a datasheet contains the same words.
The model ranks only those rows.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.llm_log import input_key, record_llm_call
from app.logic import RuleError, fold_match
from app.models import CatalogModel, CatalogPart, Category, Equipment, EquipmentFile, EquipmentPart, Institute
from app.prompts import MATCH_SYSTEM, match_user

logger = logging.getLogger("equip")


def catalog_table(db: Session) -> list[dict]:
    rows = []
    categories = db.scalars(select(Category).where(Category.is_active.is_(True)).order_by(Category.name)).all()
    for category in categories:
        models = db.scalars(
            select(CatalogModel).where(CatalogModel.category_id == category.id).order_by(CatalogModel.name)
        ).all()
        for model in models:
            parts = db.scalars(
                select(CatalogPart).where(CatalogPart.catalog_model_id == model.id).order_by(CatalogPart.part_name)
            ).all()
            rows.append(
                {
                    "category_id": category.id,
                    "category": category.name,
                    "catalog_model_id": model.id,
                    "equipment": model.name,
                    "parts": [{"id": part.id, "part_name": part.part_name} for part in parts],
                }
            )
    return rows


def match_spares(db: Session, actor: dict, query: str, category_id: int | None, ask_model: bool) -> dict:
    from app.llm import complete_json, configured

    needle = fold_match(query)
    if len(needle) < 2:
        raise RuleError("invalid", "Type at least two letters of the spare or the instrument.")
    tokens = [token for token in needle.split() if len(token) > 1]
    catalog_hits = []
    for row in catalog_table(db):
        if category_id and row["category_id"] != category_id:
            continue
        for part in row["parts"]:
            score = _score(needle, tokens, row["equipment"], part["part_name"])
            if score <= 0:
                continue
            catalog_hits.append(
                {
                    "ref": f"c{part['id']}",
                    "source": "catalog",
                    "score": score,
                    "category": row["category"],
                    "category_id": row["category_id"],
                    "catalog_model_id": row["catalog_model_id"],
                    "catalog_part_id": part["id"],
                    "equipment": row["equipment"],
                    "part": part["part_name"],
                    "why": "The catalog name matches.",
                }
            )
    catalog_hits.sort(key=lambda item: (-item["score"], item["equipment"], item["part"]))
    catalog_hits = catalog_hits[:12]

    listings = _listing_hits(db, actor["institution_id"], needle, tokens, category_id)
    configured_now = configured()
    suggestions = []
    called = False
    if ask_model and configured_now:
        pool = catalog_hits + listings
        if pool:
            lines = [
                " | ".join(
                    [
                        item["ref"],
                        item["source"],
                        item["category"],
                        item["equipment"],
                        item["part"],
                        item.get("institution") or item.get("why") or "",
                    ]
                )
                for item in pool
            ]
            rank_key = input_key("rank", needle, category_id or 0, *[item["ref"] for item in pool])
            try:
                data = complete_json(MATCH_SYSTEM, match_user(needle, lines))
                called = True
                suggestions = _picks(data, pool)
                record_llm_call(db, purpose="search_rank", key=rank_key, reused=False)
            except Exception:
                logger.exception("spare ranking skipped")
                record_llm_call(db, purpose="search_rank", key=rank_key, reused=False)
    return {
        "query": needle,
        "configured": configured_now,
        "called": called,
        "searched": [
            "catalog: category, instrument, spare part",
            "listings: offered parts on instruments other institutes have listed",
            "datasheets: text read from uploaded PDFs",
        ],
        "catalog": catalog_hits,
        "listings": listings,
        "suggestions": suggestions,
    }


def _listing_hits(db: Session, home_id: int, needle: str, tokens: list[str], category_id: int | None) -> list[dict]:
    rows = db.scalars(
        select(Equipment).where(
            Equipment.publication_status == "approved",
            Equipment.offered.is_(True),
            Equipment.institution_id != home_id,
        )
    ).all()
    hits = []
    for equipment in rows:
        if category_id and equipment.category_id != category_id:
            continue
        category = db.get(Category, equipment.category_id)
        institute = db.get(Institute, equipment.institution_id)
        parts = db.scalars(select(EquipmentPart).where(EquipmentPart.equipment_id == equipment.id)).all()
        datasheet = _datasheet(db, equipment.id, needle)
        for part in parts:
            if not part.offered:
                continue
            score = _score(needle, tokens, equipment.equipment_name, part.part_name)
            if datasheet and score < 55:
                score = max(score, 55)
            if score <= 0:
                continue
            hits.append(
                {
                    "ref": f"l{part.id}",
                    "source": "listing",
                    "score": score,
                    "category": category.name if category else "",
                    "equipment_id": equipment.id,
                    "equipment": equipment.equipment_name,
                    "part": part.part_name,
                    "institution": institute.name if institute else "",
                    "brand": equipment.original_brand,
                    "model": equipment.original_model,
                    "price_inr": float(part.price_inr) if part.price_inr is not None else None,
                    "datasheet": datasheet,
                    "why": "A datasheet mentions these words." if datasheet and score <= 55 else "The listed part name matches.",
                }
            )
    hits.sort(key=lambda item: (-item["score"], item["institution"], item["part"]))
    return hits[:12]


def _datasheet(db: Session, equipment_id: int, needle: str) -> str:
    from app.pdftext import snippet

    files = db.scalars(
        select(EquipmentFile).where(EquipmentFile.equipment_id == equipment_id, EquipmentFile.kind == "pdf")
    ).all()
    for record in files:
        text = record.extracted_text or ""
        if needle and needle in fold_match(text):
            return snippet(text, needle)
    return ""


def _score(needle: str, tokens: list[str], equipment: str, part: str) -> int:
    instrument = fold_match(equipment)
    spare = fold_match(part)
    both = f"{instrument} {spare}".strip()
    if spare == needle or both == needle:
        return 100
    if len(spare) > 2 and (needle in spare or spare in needle):
        return 85
    if needle in both:
        return 70
    if tokens and all(token in both for token in tokens):
        return 60
    if tokens and any(token in spare for token in tokens):
        return 40
    return 0


def _picks(data: dict, pool: list[dict]) -> list[dict]:
    by_ref = {item["ref"]: item for item in pool}
    raw = data.get("picks") if isinstance(data, dict) else None
    if not isinstance(raw, list):
        return []
    chosen = []
    seen = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        ref = str(item.get("id") or "").strip()
        if ref not in by_ref or ref in seen:
            continue
        seen.add(ref)
        row = dict(by_ref[ref])
        why = str(item.get("why") or "").strip()[:180]
        row["why"] = why or "The model ranked this with the rows that were found."
        row["source"] = "suggested"
        chosen.append(row)
        if len(chosen) >= 6:
            break
    return chosen
