from __future__ import annotations

import email
import imaplib
import smtplib
from email.header import decode_header, make_header
from email.message import EmailMessage
from typing import Any


class GmailError(RuntimeError):
    pass


def _require_credentials(address: str, app_password: str) -> None:
    if not address or not app_password:
        raise GmailError("Gmail credentials are missing. Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD.")


def _decode(value: str | None) -> str:
    if not value:
        return ""
    return str(make_header(decode_header(value)))


def _preview_from_message(message: email.message.Message, limit: int = 300) -> str:
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_type() == "text/plain" and part.get_content_disposition() in {None, "inline"}:
                payload = part.get_payload(decode=True) or b""
                return payload.decode(part.get_content_charset() or "utf-8", errors="replace")[:limit]
    payload = message.get_payload(decode=True) or b""
    return payload.decode(message.get_content_charset() or "utf-8", errors="replace")[:limit]


def list_unread_emails(address: str, app_password: str, limit: int = 5) -> list[dict[str, Any]]:
    """Return unread Gmail messages using IMAP over SSL."""

    _require_credentials(address, app_password)
    with imaplib.IMAP4_SSL("imap.gmail.com") as mailbox:
        mailbox.login(address, app_password)
        mailbox.select("INBOX")
        status, data = mailbox.search(None, "UNSEEN")
        if status != "OK":
            raise GmailError("Unable to search unread messages.")
        message_ids = data[0].split()[:limit]
        unread_messages: list[dict[str, Any]] = []
        for message_id in message_ids:
            status, payload = mailbox.fetch(message_id, "(RFC822)")
            if status != "OK" or not payload or not payload[0]:
                continue
            raw_message = payload[0][1]
            parsed = email.message_from_bytes(raw_message)
            unread_messages.append(
                {
                    "id": message_id.decode(),
                    "from": _decode(parsed.get("From")),
                    "subject": _decode(parsed.get("Subject")),
                    "date": _decode(parsed.get("Date")),
                    "preview": _preview_from_message(parsed),
                }
            )
        return unread_messages


def send_email(address: str, app_password: str, to_address: str, subject: str, body: str) -> dict[str, str]:
    """Send an email using Gmail SMTP over SSL."""

    _require_credentials(address, app_password)
    message = EmailMessage()
    message["From"] = address
    message["To"] = to_address
    message["Subject"] = subject
    message.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(address, app_password)
        server.send_message(message)

    return {"status": "sent", "to": to_address, "subject": subject}
