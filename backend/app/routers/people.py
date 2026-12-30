from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.accounts import invite_member, set_member_active
from app.db import get_db
from app.deps import signed_in
from app.logic import assign_duty, people, withdraw_duty
from app.schemas import ActiveIn, DutyIn, InviteIn

router = APIRouter()


@router.get("/api/people")
def people_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return {"can_name_nodal": "IN" in actor["roles"], "people": people(db, actor)}


@router.post("/api/people/assign")
def people_assign(body: DutyIn, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    assign_duty(db, actor, body.user_id, body.role_code)
    return {"ok": True}


@router.post("/api/people/withdraw")
def people_withdraw(body: DutyIn, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    withdraw_duty(db, actor, body.user_id, body.role_code)
    return {"ok": True}


@router.post("/api/people/invites")
def people_invite(body: InviteIn, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    token, user = invite_member(db, actor, body.email, body.display_name, body.phone)
    return {
        "ok": True,
        "user_id": user.id,
        "register_path": f"/register?invite={token}",
        "join_path": f"/register?invite={token}",
    }


@router.post("/api/people/active")
def people_active(body: ActiveIn, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    set_member_active(db, actor, body.user_id, body.active)
    return {"ok": True}
