from __future__ import annotations

import httpx

from shared.config import settings


async def send_otp_email(email: str, code: str, purpose: str) -> None:
    if not settings.resend_api_key:
        print(f"[DEV OTP] {purpose} for {email}: {code}")
        return
    async with httpx.AsyncClient(timeout=30.0) as client:
        await client.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {settings.resend_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "from": settings.auth_email_from,
                "to": [email],
                "subject": f"MindAnchor verification code",
                "html": f"<p>Your verification code is: <strong>{code}</strong></p>",
            },
        )
