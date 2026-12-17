"""Send HTML digests and verify SMTP without sending a message."""
from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage
from email.utils import parseaddr


def _smtp_settings() -> dict:
    required = ("SMTP_USER", "SMTP_PASS", "MAIL_TO")
    missing = [key for key in required if not os.getenv(key, "").strip()]
    if missing:
        raise RuntimeError("Missing email configuration: " + ", ".join(missing))

    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError as exc:
        raise RuntimeError("SMTP_PORT must be a valid integer") from exc

    if not 1 <= port <= 65535:
        raise RuntimeError("SMTP_PORT must be between 1 and 65535")

    host = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    user = os.environ["SMTP_USER"].strip()
    password = os.environ["SMTP_PASS"]
    from_addr = os.getenv("MAIL_FROM", user).strip()
    to_addr = os.environ["MAIL_TO"].strip()

    for key, address in (("MAIL_FROM", from_addr), ("MAIL_TO", to_addr)):
        if not address or parseaddr(address)[1] != address or "@" not in address:
            raise RuntimeError(f"{key} must contain one valid email address")

    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "from_addr": from_addr,
        "to_addr": to_addr,
        "use_ssl": os.getenv("SMTP_USE_SSL", "").strip().lower() in {"1", "true", "yes"}
                   or port == 465,
    }


def _connect(settings: dict):
    """Create an authenticated SMTP session with implicit TLS or STARTTLS."""
    if settings["use_ssl"]:
        server = smtplib.SMTP_SSL(
            settings["host"], settings["port"], timeout=30
        )
    else:
        server = smtplib.SMTP(settings["host"], settings["port"], timeout=30)
        server.ehlo()
        server.starttls()
        server.ehlo()

    try:
        server.login(settings["user"], settings["password"])
    except Exception:
        server.quit()
        raise
    return server


def test_connection() -> dict:
    """Verify SMTP connectivity and authentication; send no email."""
    settings = _smtp_settings()
    with _connect(settings) as server:
        pass

    return {
        "success": True,
        "message": "SMTP connection and authentication successful. No email sent.",
    }


def send(subject: str, html_body: str) -> None:
    """Send one HTML digest to the explicitly configured recipient."""
    settings = _smtp_settings()

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings["from_addr"]
    msg["To"] = settings["to_addr"]
    msg.set_content("This digest is HTML. Open it in an HTML-capable client.")
    msg.add_alternative(html_body, subtype="html")

    with _connect(settings) as server:
        server.send_message(msg)

    print(f"  mailed -> {settings['to_addr']}")
