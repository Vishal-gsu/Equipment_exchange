from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import database_label, get_settings
from app.db import get_db
from app.logic import load_actor
from app.models import User

router = APIRouter()


@router.get("/api/health")
def health():
    return {"ok": True, "database": database_label(get_settings().database_url)}


@router.get("/api/ready")
def ready(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="The database is not ready.") from exc
    return {"ok": True}


@router.get("/api/dev/actors")
def dev_actors(db: Session = Depends(get_db)):
    if get_settings().app_env == "production":
        raise HTTPException(status_code=404, detail="Not available.")
    rows = []
    for user in db.scalars(select(User).where(User.is_active.is_(True)).order_by(User.display_name)).all():
        actor = load_actor(db, user.id)
        if actor is None:
            continue
        rows.append(
            {
                "user_id": user.id,
                "display_name": user.display_name,
                "email": user.email,
                "institution_name": actor["institution_name"],
                "roles": actor["roles"],
            }
        )
    return rows


@router.get("/api/dev/ui")
def dev_ui():
    settings = get_settings()
    return {"color_lab": settings.app_env == "development" and settings.color_lab}


@router.get("/api/categories")
def categories(db: Session = Depends(get_db)):
    from app.models import Category

    return [
        {"id": row.id, "name": row.name}
        for row in db.scalars(select(Category).where(Category.is_active.is_(True)).order_by(Category.name)).all()
    ]
