"""MCP server, který pošle shrnutí přes Gmail (SMTP a heslo aplikace)."""

import os
import smtplib
from email.message import EmailMessage

from fastmcp import FastMCP

mcp = FastMCP("gmail")


@mcp.tool
def posli_email(predmet: str, telo: str, komu: str = "") -> str:
    """Pošle e-mail přes Gmail. komu nech prázdné, když má jít na adresu z GMAIL_TO."""
    user = os.environ.get("GMAIL_USER", "")
    password = os.environ.get("GMAIL_APP_PASSWORD", "")
    recipient = (komu or os.environ.get("GMAIL_TO", "")).strip()
    if not user or not password or not recipient:
        return (
            "Mail se neodeslal. V .env chybí GMAIL_USER, GMAIL_APP_PASSWORD nebo GMAIL_TO. "
            "Shrnutí nech v odpovědi."
        )
    message = EmailMessage()
    message["From"] = user
    message["To"] = recipient
    message["Subject"] = predmet.strip() or "Srovnání cen"
    message.set_content(telo.strip())
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
            smtp.login(user, password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException) as error:
        return f"Gmail mail odmítl: {error}"
    return f"Odesláno na {recipient}."


if __name__ == "__main__":
    mcp.run(show_banner=False)
