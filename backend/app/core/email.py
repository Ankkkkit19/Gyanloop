from email.message import EmailMessage
import logging
import aiosmtplib
from app.core.config import get_settings

logger = logging.getLogger("gyanloop.email")


async def send_email(to_email: str, subject: str, body_text: str) -> None:
    settings = get_settings()
    if settings.EMAIL_BACKEND == "smtp":
        msg = EmailMessage()
        msg["From"] = settings.EMAIL_FROM
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body_text)
        await aiosmtplib.send(msg, hostname=settings.SMTP_HOST, port=settings.SMTP_PORT)
        return

    logger.info("[DEV EMAIL] To=%s | Subject=%s | Body=%s", to_email, subject, body_text)
