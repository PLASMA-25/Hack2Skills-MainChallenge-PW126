from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

from shared.auth.emailer import send_otp_email
from shared.auth.security import (
    AuthError,
    generate_otp_code,
    hash_password,
    issue_access_token,
    verify_otp_code,
    verify_password,
)
from shared.db.repositories import IdentityRepository, OtpRepository, UserRepository

OTP_RESEND_COOLDOWN = 60
OTP_MAX_PER_HOUR = 5
OTP_MAX_ATTEMPTS = 5
OTP_TTL_MINUTES = 10

DEMO_EMAIL = "demo_user@demo.com"


class EmailAuthService:
    def __init__(self) -> None:
        self.users = UserRepository()
        self.identities = IdentityRepository()
        self.otps = OtpRepository()

    async def signup(self, email: str, password: str) -> dict:
        normalized = email.lower().strip()
        existing = self.users.get_by_email(normalized)

        if existing and existing.get("email_verified_at"):
            if existing.get("password_hash"):
                raise AuthError("This email is already registered. Please sign in.", 409)
            identity = self.identities.get_by_provider_for_user(
                UUID(existing["id"]), "google"
            )
            if identity:
                raise AuthError(
                    "This email is linked with Google. Sign in with Google, or sign up with email to link.",
                    409,
                )

        self._enforce_resend_limits(normalized)

        if existing:
            user_id = UUID(str(existing["id"]))
            self.users.update_password_hash(user_id, hash_password(password))
        else:
            user = self.users.create(normalized, hash_password(password))
            user_id = UUID(str(user["id"]))
            self.identities.create(user_id, "email", normalized)

        await self._send_otp(normalized, "signup")
        return {"verification_required": True, "email": normalized, "otp_purpose": "signup"}

    async def login(self, email: str, password: str) -> dict:
        normalized = email.lower().strip()
        user = self.users.get_by_email(normalized)
        if not user:
            raise AuthError("No account exists for this email. Please sign up.", 401)

        if not user.get("password_hash"):
            raise AuthError(
                "This email is linked with Google. Sign in with Google instead.", 401
            )

        if not user.get("email_verified_at"):
            raise AuthError(
                "Email not verified. Complete signup with the code we sent, "
                "or sign up again to get a new code.",
                401,
            )

        if not verify_password(user["password_hash"], password):
            raise AuthError("Incorrect password.", 401)

        if normalized == DEMO_EMAIL:
            token = issue_access_token(UUID(str(user["id"])), user.get("email"))
            return {
                "demo": True,
                "access_token": token,
                "user_id": user["id"],
                "email": user.get("email"),
                "display_name": user.get("display_name"),
            }

        await self._send_otp(normalized, "login")
        return {"verification_required": True, "email": normalized, "otp_purpose": "login"}

    async def verify_otp(self, email: str, code: str, purpose: str) -> dict:
        normalized = email.lower().strip()
        challenge = self.otps.get_latest(normalized, purpose)
        if not challenge:
            raise AuthError("Verification code expired or not found. Request a new one.")

        expires = datetime.fromisoformat(challenge["expires_at"].replace("Z", "+00:00"))
        if expires < datetime.now(tz=UTC):
            raise AuthError("Verification code expired or not found. Request a new one.")

        attempts = challenge.get("attempts", 0)
        if attempts >= OTP_MAX_ATTEMPTS:
            raise AuthError("Too many failed attempts. Request a new code.")

        if not verify_otp_code(code, challenge["code_hash"]):
            self.otps.increment_attempts(challenge["id"])
            raise AuthError("Invalid verification code.")

        user = self.users.get_by_email(normalized)
        if not user:
            raise AuthError("User not found.", 404)

        user_id = UUID(str(user["id"]))
        if purpose == "signup" and not user.get("email_verified_at"):
            self.users.mark_verified(user_id)

        token = issue_access_token(user_id, user.get("email"))
        return {
            "access_token": token,
            "user_id": user["id"],
            "email": user.get("email"),
            "display_name": user.get("display_name"),
        }

    async def resend_otp(self, email: str, purpose: str) -> dict:
        normalized = email.lower().strip()
        user = self.users.get_by_email(normalized)

        if purpose == "signup":
            if not user:
                raise AuthError("No signup found for this email.")
            if user.get("email_verified_at"):
                raise AuthError("This email is already verified. Please sign in.")
        elif purpose == "login":
            if not user or not user.get("password_hash") or not user.get("email_verified_at"):
                raise AuthError("Invalid email or password.")
        else:
            raise AuthError("Invalid verification purpose.")

        self._enforce_resend_limits(normalized)
        self._enforce_resend_cooldown(normalized, purpose)
        await self._send_otp(normalized, purpose)
        return {"message": "Code sent"}

    async def _send_otp(self, email: str, purpose: str) -> None:
        code = generate_otp_code()
        self.otps.create(email, self.otps.hash_code(code), purpose, ttl_minutes=OTP_TTL_MINUTES)
        await send_otp_email(email, code, purpose)

    def _enforce_resend_cooldown(self, email: str, purpose: str) -> None:
        latest = self.otps.get_latest(email, purpose)
        if not latest:
            return
        created_raw = latest.get("created_at")
        if not created_raw:
            return
        created_at = datetime.fromisoformat(str(created_raw).replace("Z", "+00:00"))
        if datetime.now(tz=UTC) - created_at < timedelta(seconds=OTP_RESEND_COOLDOWN):
            raise AuthError(f"Please wait {OTP_RESEND_COOLDOWN} seconds before requesting a new code.")

    def _enforce_resend_limits(self, email: str) -> None:
        count = self.otps.count_recent_hour(email)
        if count >= OTP_MAX_PER_HOUR:
            raise AuthError("Email rate limit exceeded. Try again later.")


class GoogleAuthService:
    def __init__(self) -> None:
        self.users = UserRepository()
        self.identities = IdentityRepository()

    def login_or_register(self, profile: dict[str, str | None]) -> dict:
        provider_id = profile["provider_user_id"] or ""
        email = profile["email"] or ""
        identity = self.identities.get_by_provider("google", provider_id)
        if identity:
            user = self.users.get_by_id(UUID(identity["user_id"]))
        else:
            existing = self.users.get_by_email(email)
            if existing:
                user = existing
                self.identities.create(UUID(user["id"]), "google", provider_id)
            else:
                user = self.users.create(email, None, profile.get("display_name"))
                self.users.mark_verified(UUID(user["id"]))
                self.identities.create(UUID(user["id"]), "google", provider_id)
        if not user:
            raise AuthError("Could not complete Google sign in.", 500)
        token = issue_access_token(UUID(user["id"]), user.get("email"))
        return {
            "access_token": token,
            "user_id": user["id"],
            "email": user.get("email"),
            "display_name": user.get("display_name"),
        }
