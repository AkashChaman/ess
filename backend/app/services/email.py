import logging

logger = logging.getLogger("ess_portal.email")


async def send_password_reset_email(to_email: str, reset_token: str) -> None:
    """Stub email service: logs to console instead of sending a real email.
    Swap this for a real provider (SES/SendGrid/etc.) without touching callers."""
    logger.info("Password reset requested for %s — reset token: %s", to_email, reset_token)
