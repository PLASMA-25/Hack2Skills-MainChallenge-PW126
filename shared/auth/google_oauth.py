from __future__ import annotations

from urllib.parse import urlencode

from shared.config import settings

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


def build_google_authorize_url(*, state: str, code_challenge: str) -> str:
    query = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": settings.auth_oauth_callback_url,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "access_type": "online",
            "prompt": "select_account",
        }
    )
    return f"{GOOGLE_AUTH_URL}?{query}"


async def exchange_google_code(code: str, code_verifier: str) -> dict[str, str | None]:
    import httpx

    from shared.auth.security import AuthError

    async with httpx.AsyncClient(timeout=30.0) as client:
        token_resp = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "code": code,
                "code_verifier": code_verifier,
                "grant_type": "authorization_code",
                "redirect_uri": settings.auth_oauth_callback_url,
            },
        )
        if token_resp.status_code >= 400:
            raise AuthError("Google sign in failed.")
        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            raise AuthError("Google sign in failed.")
        user_resp = await client.get(
            GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if user_resp.status_code >= 400:
            raise AuthError("Google sign in failed.")
        profile = user_resp.json()

    email = profile.get("email")
    if not email:
        raise AuthError("Google account did not provide an email address.")
    return {
        "provider_user_id": str(profile.get("sub", "")),
        "email": str(email).lower(),
        "display_name": profile.get("name"),
    }
