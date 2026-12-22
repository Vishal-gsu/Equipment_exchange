from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import signed_in
from app.logic import admin_summary

router = APIRouter()


@router.get("/api/admin/summary")
def admin_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return admin_summary(db, actor)
