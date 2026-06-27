from __future__ import annotations

from urllib.parse import urlencode
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr, Field

from shared.auth.google_oauth import build_google_authorize_url, exchange_google_code
from shared.auth.pkce import generate_oauth_state, generate_pkce_pair
from shared.auth.security import AuthError
from shared.auth.service import EmailAuthService, GoogleAuthService
from shared.config import settings
from shared.deps import get_current_user

router = APIRouter(prefix="/api/auth", tags=["Auth"])

_OAUTH_PKCE = "oauth_pkce_verifier"
_OAUTH_STATE = "oauth_state"
_COOKIE_MAX_AGE = 600


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class VerifyOtpRequest(BaseModel):
    email: EmailStr
    token: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
    purpose: str = Field(pattern=r"^(signup|login)$")


class ResendOtpRequest(BaseModel):
    email: EmailStr
    purpose: str = Field(pattern=r"^(signup|login)$")


def _auth_err(e: AuthError) -> HTTPException:
    return HTTPException(status_code=e.status_code, detail=e.detail)


@router.post("/signup", status_code=201)
async def signup(body: SignupRequest):
    try:
        return await EmailAuthService().signup(body.email, body.password)
    except AuthError as e:
        raise _auth_err(e) from e


@router.post("/login")
async def login(body: LoginRequest):
    try:
        return await EmailAuthService().login(body.email, body.password)
    except AuthError as e:
        raise _auth_err(e) from e


@router.post("/verify-otp")
async def verify_otp(body: VerifyOtpRequest):
    try:
        return await EmailAuthService().verify_otp(body.email, body.token, body.purpose)
    except AuthError as e:
        raise _auth_err(e) from e


@router.post("/resend-otp", status_code=204)
async def resend_otp(body: ResendOtpRequest):
    try:
        await EmailAuthService().resend_otp(body.email, body.purpose)
    except AuthError as e:
        raise _auth_err(e) from e


@router.get("/oauth/google")
async def google_oauth_start(response: Response):
    if not settings.google_client_id:
        raise HTTPException(503, "Google OAuth not configured")
    verifier, challenge = generate_pkce_pair()
    state = generate_oauth_state()
    url = build_google_authorize_url(state=state, code_challenge=challenge)
    response.set_cookie(_OAUTH_PKCE, verifier, max_age=_COOKIE_MAX_AGE, httponly=True, samesite="lax")
    response.set_cookie(_OAUTH_STATE, state, max_age=_COOKIE_MAX_AGE, httponly=True, samesite="lax")
    return {"url": url}


@router.get("/oauth/callback")
async def google_oauth_callback(request: Request, code: str | None = None, state: str | None = None):
    if not code:
        raise HTTPException(400, "Missing code")
    verifier = request.cookies.get(_OAUTH_PKCE)
    expected_state = request.cookies.get(_OAUTH_STATE)
    if not verifier or not expected_state or state != expected_state:
        raise HTTPException(400, "Invalid OAuth state")
    try:
        profile = await exchange_google_code(code, verifier)
        result = GoogleAuthService().login_or_register(profile)
    except AuthError as e:
        raise _auth_err(e) from e
    query = urlencode({"token": result["access_token"]})
    redirect = RedirectResponse(f"{settings.auth_frontend_base_url}/oauth/callback?{query}")
    redirect.delete_cookie(_OAUTH_PKCE)
    redirect.delete_cookie(_OAUTH_STATE)
    return redirect


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return {
        "user_id": user["id"],
        "email": user.get("email"),
        "display_name": user.get("display_name"),
    }
