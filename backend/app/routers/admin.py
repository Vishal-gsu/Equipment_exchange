from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import signed_in
from app.logic import admin_summary, operator_listings, operator_review
from app.schemas import ReviewIn

router = APIRouter()


@router.get("/api/admin/summary")
def admin_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return admin_summary(db, actor)


@router.get("/api/operator/listings")
def operator_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return operator_listings(db, actor)


@router.post("/api/operator/listings/{equipment_id}/{action}")
def operator_act(
    equipment_id: int,
    action: str,
    body: ReviewIn,
    db: Session = Depends(get_db),
    actor: dict = Depends(signed_in),
):
    row = operator_review(db, actor, equipment_id, action, body.reason)
    return {"id": row.id, "publication_status": row.publication_status, "review_status": row.review_status}
