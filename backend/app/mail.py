"""Send a match notice when SMTP is configured.

The notice row is the record. A missing host leaves it unsent, and a
delivery error never fails the listing that created it.
"""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models import Equipment, Institute, MatchNotice, User, utcnow

logger = logging.getLogger("equip")


def mail_configured(settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    return bool(settings.smtp_host and settings.smtp_from)


def deliver_unsent(db: Session) -> None:
    settings = get_settings()
    if not mail_configured(settings):
        return
    pending = db.scalars(select(MatchNotice).where(MatchNotice.sent_at.is_(None)).order_by(MatchNotice.id)).all()
    for notice in pending:
        try:
            _send(db, notice, settings)
        except Exception:
            logger.exception("match mail failed notice=%s", notice.id)
            continue
        notice.sent_at = utcnow()


def _send(db: Session, notice: MatchNotice, settings: Settings) -> None:
    user = db.get(User, notice.user_id)
    equipment = db.get(Equipment, notice.equipment_id)
    if user is None or equipment is None or not user.email:
        raise RuntimeError("The notice has nobody to mail.")
    institute = db.get(Institute, equipment.institution_id)
    owner = institute.name if institute else "Another institute"
    link = f"{settings.public_base_url}/directory/{equipment.id}"
    message = EmailMessage()
    message["Subject"] = "A listed part looks like one you asked for"
    message["From"] = settings.smtp_from
    message["To"] = user.email
    message.set_content(
        "\n".join(
            [
                "A listed part looks like one you asked for.",
                "",
                equipment.equipment_name,
                f"{equipment.original_brand} {equipment.original_model}".strip(),
                f"Part: {notice.part_name}",
                f"Listed by: {owner}",
                "",
                "A match says the model looks the same. It does not certify fit or safety.",
                "",
                link,
            ]
        )
    )
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        if settings.smtp_tls:
            smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(message)
