import html
import logging
from email.message import EmailMessage

import aiosmtplib

from app.config import settings

logger = logging.getLogger(__name__)


async def send_email(to: str, subject: str, text: str, html_body: str | None = None) -> None:
    msg = EmailMessage()
    msg["From"] = settings.smtp_from
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    if html_body:
        msg.add_alternative(html_body, subtype="html")

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_user,
            password=settings.smtp_password,
            start_tls=settings.smtp_starttls,
            use_tls=settings.smtp_use_tls,
        )
    except Exception:
        logger.exception("Failed to send email to %s", to)


async def send_verification_email(to: str, username: str, token: str) -> None:
    link = f"{settings.frontend_url}/verify-email?token={token}"
    hours = settings.verification_token_ttl_hours

    text = (
        f"Hi, {username}!\n\n"
        f"Please confirm your email address by opening this link:\n{link}\n\n"
        f"The link is valid for {hours} hours.\n"
        f"If you did not create an account, just ignore this email."
    )
    html_body = f"""\
<p>Hi, {html.escape(username)}!</p>
<p>Please confirm your email address:</p>
<p><a href="{link}">Confirm email</a></p>
<p>The link is valid for {hours} hours.<br>
If you did not create an account, just ignore this email.</p>
"""
    await send_email(to, "Confirm your email", text, html_body)
