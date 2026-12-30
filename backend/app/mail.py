"""Mail for codes, requests, reminders, and listing review.

The row is saved first. Sending happens after that, and a missing host
leaves the notice unsent. A serial number is never written into the mail.
"""

from __future__ import annotations

import logging
import smtplib
import threading
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models import Equipment, Institute, MailJob, MatchNotice, User, utcnow

logger = logging.getLogger("equip")
_DELIVER_LOCK = threading.Lock()


def mail_configured(settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    return bool(settings.smtp_host and settings.smtp_from)


def public_link(path: str) -> str:
    base = get_settings().public_base_url.rstrip("/")
    if not path.startswith("/"):
        path = "/" + path
    return f"{base}{path}"


def send_plain(to_address: str, subject: str, text: str, html: str) -> None:
    settings = get_settings()
    if not mail_configured(settings):
        raise RuntimeError("Mail is not configured.")
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.smtp_from
    message["To"] = to_address
    message.set_content(text)
    message.add_alternative(html, subtype="html")
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        if settings.smtp_tls:
            smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(message)


def queue_mail(db: Session, *, user_id: int | None, to_address: str, subject: str, text: str, html: str) -> None:
    if not to_address:
        return
    body = text + "\n\n<!--html-->\n" + html
    already = db.scalar(
        select(MailJob.id).where(
            MailJob.to_address == to_address,
            MailJob.subject == subject[:200],
            MailJob.body == body,
            MailJob.sent_at.is_(None),
        )
    )
    if already:
        return
    db.add(
        MailJob(
            user_id=user_id,
            to_address=to_address,
            subject=subject[:200],
            body=body,
        )
    )


def notice_copy(*, title: str, instrument: str, part: str, code: str, link: str, extra: str = "") -> tuple[str, str, str]:
    lines = [title, "", instrument]
    if part:
        lines.append(f"Part: {part}")
    if code:
        lines.append(f"Request: {code}")
    if extra:
        lines.extend(["", extra])
    lines.extend(["", "Open RePair:", link, "", "A match does not certify fit or safety."])
    text = "\n".join(lines)
    html = (
        '<div style="font-family:Segoe UI,Arial,sans-serif;line-height:1.5;color:#04275c;max-width:36rem">'
        f'<p style="margin:0 0 0.4rem;font-size:0.8rem;letter-spacing:0.04em;text-transform:uppercase;color:#3d5c84">RePair</p>'
        f'<h1 style="margin:0 0 0.8rem;font-size:1.25rem">{title}</h1>'
        f"<p style=\"margin:0 0 0.6rem\"><strong>{instrument}</strong>"
        + (f"<br>Part: {part}" if part else "")
        + (f"<br>Request: {code}" if code else "")
        + "</p>"
        + (f'<p style="margin:0 0 0.8rem">{extra}</p>' if extra else "")
        + f'<p style="margin:0 0 1rem"><a href="{link}" style="display:inline-block;padding:0.55rem 0.9rem;border-radius:999px;background:#143661;color:#ffffff;text-decoration:none">Open RePair</a></p>'
        + '<p style="margin:0;color:#3d5c84;font-size:0.9rem">A match does not certify fit or safety.</p>'
        + "</div>"
    )
    return title, text, html


def listing_review_copy(*, verdict: str, instrument: str, parts: str, reason: str, link: str) -> tuple[str, str, str]:
    if verdict == "refused":
        title = "This listing was not added to the directory"
        lead = f"{instrument} was saved, but it cannot go into the directory."
    elif verdict == "pending":
        title = "This listing is waiting for review"
        lead = f"{instrument} was saved. It stays off the directory until the review is finished."
    else:
        title = "This listing was held back from the directory"
        lead = f"{instrument} was saved, but it is not in the directory yet."
    extra = lead
    if reason:
        extra = f"{lead} {reason}"
    return notice_copy(title=title, instrument=instrument, part=parts, code="", link=link, extra=extra)


def deliver_unsent(db: Session) -> None:
    settings = get_settings()
    if not mail_configured(settings):
        return
    pending = db.scalars(select(MatchNotice).where(MatchNotice.sent_at.is_(None)).order_by(MatchNotice.id)).all()
    for notice in pending:
        try:
            _send_match(db, notice, settings)
        except Exception:
            logger.exception("match mail failed notice=%s", notice.id)
            continue
        notice.sent_at = utcnow()
    jobs = db.scalars(select(MailJob).where(MailJob.sent_at.is_(None)).order_by(MailJob.id)).all()
    for job in jobs:
        try:
            text, html = _split_body(job.body)
            send_plain(job.to_address, job.subject, text, html)
        except Exception:
            logger.exception("mail job failed id=%s", job.id)
            continue
        job.sent_at = utcnow()


def deliver_mail_jobs() -> None:
    from app.db import SessionLocal

    if not _DELIVER_LOCK.acquire(blocking=False):
        return
    db = SessionLocal()
    try:
        deliver_unsent(db)
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("mail delivery failed")
    finally:
        db.close()
        _DELIVER_LOCK.release()


def _split_body(body: str) -> tuple[str, str]:
    marker = "\n\n<!--html-->\n"
    if marker in body:
        text, html = body.split(marker, 1)
        return text, html
    return body, f"<p>{body}</p>"


def _send_match(db: Session, notice: MatchNotice, settings: Settings) -> None:
    user = db.get(User, notice.user_id)
    equipment = db.get(Equipment, notice.equipment_id)
    if user is None or equipment is None or not user.email:
        raise RuntimeError("The notice has nobody to mail.")
    institute = db.get(Institute, equipment.institution_id)
    owner = institute.name if institute else "Another institute"
    link = public_link(f"/directory/{equipment.id}")
    subject, text, html = notice_copy(
        title="A spare you asked for is now listed",
        instrument=f"{equipment.equipment_name}, {equipment.original_brand} {equipment.original_model}".strip(),
        part=notice.part_name,
        code="",
        link=link,
        extra=f"Listed by: {owner}",
    )
    send_plain(user.email, subject, text, html)
