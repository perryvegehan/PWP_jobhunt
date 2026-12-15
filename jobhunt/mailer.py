
"""Send email digests and verify SMTP without sending a message."""
from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage


def _smtp_settings():
    required = ("SMTP_USER", "SMTP_PASS")
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Missing email configuration: " + ", ".join(missing)
        )

    return {
        "host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
        "port": int(os.getenv("SMTP_PORT", "587")),
        "user": os.environ["SMTP_USER"],
        "password": os.environ["SMTP_PASS"],
        "from_addr": os.getenv("MAIL_FROM", os.environ["SMTP_USER"]),
        "to_addr": os.getenv("MAIL_TO", os.environ["SMTP_USER"]),
    }


def test_connection() -> dict:
    """Verify SMTP connectivity and authentication; send no email."""
    settings = _smtp_settings()

    with smtplib.SMTP(
        settings["host"], settings["port"], timeout=30
    ) as server:
        server.starttls()
        server.login(settings["user"], settings["password"])

    return {
        "success": True,
        "message": "SMTP connection and authentication successful. No email sent.",
    }


def send(subject: str, html_body: str) -> None:
    settings = _smtp_settings()

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings["from_addr"]
    msg["To"] = settings["to_addr"]
    msg.set_content("This digest is HTML. Open it in an HTML-capable client.")
    msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(
        settings["host"], settings["port"], timeout=30
    ) as server:
        server.starttls()
        server.login(settings["user"], settings["password"])
        server.send_message(msg)

    print(f"  mailed -> {settings['to_addr']}")
