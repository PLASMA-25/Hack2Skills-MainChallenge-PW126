from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from shared.auth.security import hash_otp_code
from shared.db.client import get_supabase


class UserRepository:
    def get_by_email(self, email: str) -> dict[str, Any] | None:
        sb = get_supabase()
        res = sb.table("users").select("*").eq("email", email.lower()).limit(1).execute()
        return res.data[0] if res.data else None

    def get_by_id(self, user_id: UUID) -> dict[str, Any] | None:
        sb = get_supabase()
        res = sb.table("users").select("*").eq("id", str(user_id)).limit(1).execute()
        return res.data[0] if res.data else None

    def create(self, email: str, password_hash: str | None, display_name: str | None = None) -> dict[str, Any]:
        sb = get_supabase()
        res = (
            sb.table("users")
            .insert(
                {
                    "email": email.lower(),
                    "password_hash": password_hash,
                    "display_name": display_name,
                }
            )
            .execute()
        )
        return res.data[0]

    def mark_verified(self, user_id: UUID) -> None:
        sb = get_supabase()
        sb.table("users").update({"email_verified_at": datetime.now(tz=UTC).isoformat()}).eq(
            "id", str(user_id)
        ).execute()

    def update_password_hash(self, user_id: UUID, password_hash: str) -> None:
        sb = get_supabase()
        sb.table("users").update({"password_hash": password_hash}).eq(
            "id", str(user_id)
        ).execute()


class IdentityRepository:
    def get_by_provider(self, provider: str, provider_user_id: str) -> dict[str, Any] | None:
        sb = get_supabase()
        res = (
            sb.table("auth_identities")
            .select("*")
            .eq("provider", provider)
            .eq("provider_user_id", provider_user_id)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def get_by_provider_for_user(self, user_id: UUID, provider: str) -> dict[str, Any] | None:
        sb = get_supabase()
        res = (
            sb.table("auth_identities")
            .select("*")
            .eq("user_id", str(user_id))
            .eq("provider", provider)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def create(self, user_id: UUID, provider: str, provider_user_id: str) -> None:
        sb = get_supabase()
        sb.table("auth_identities").insert(
            {
                "user_id": str(user_id),
                "provider": provider,
                "provider_user_id": provider_user_id,
            }
        ).execute()


class OtpRepository:
    def create(self, email: str, code_hash: str, purpose: str, ttl_minutes: int = 10) -> None:
        sb = get_supabase()
        expires = datetime.now(tz=UTC) + timedelta(minutes=ttl_minutes)
        sb.table("email_otp_challenges").insert(
            {
                "email": email.lower(),
                "code_hash": code_hash,
                "purpose": purpose,
                "expires_at": expires.isoformat(),
            }
        ).execute()

    def get_latest(self, email: str, purpose: str) -> dict[str, Any] | None:
        sb = get_supabase()
        res = (
            sb.table("email_otp_challenges")
            .select("*")
            .eq("email", email.lower())
            .eq("purpose", purpose)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def increment_attempts(self, otp_id: str) -> None:
        sb = get_supabase()
        row = sb.table("email_otp_challenges").select("attempts").eq("id", otp_id).single().execute()
        attempts = (row.data or {}).get("attempts", 0) + 1
        sb.table("email_otp_challenges").update({"attempts": attempts}).eq("id", otp_id).execute()

    def count_recent_hour(self, email: str) -> int:
        sb = get_supabase()
        since = (datetime.now(tz=UTC) - timedelta(hours=1)).isoformat()
        res = (
            sb.table("email_otp_challenges")
            .select("id", count="exact")
            .eq("email", email.lower())
            .gte("created_at", since)
            .execute()
        )
        return res.count or 0

    @staticmethod
    def hash_code(code: str) -> str:
        return hash_otp_code(code)


class WellnessSessionRepository:
    def count_for_user(self, user_id: UUID) -> int:
        sb = get_supabase()
        res = (
            sb.table("wellness_sessions")
            .select("id", count="exact")
            .eq("user_id", str(user_id))
            .eq("status", "active")
            .execute()
        )
        return res.count or 0

    def list_for_user(self, user_id: UUID) -> list[dict[str, Any]]:
        sb = get_supabase()
        res = (
            sb.table("wellness_sessions")
            .select("*")
            .eq("user_id", str(user_id))
            .order("created_at", desc=True)
            .execute()
        )
        return res.data or []

    def get(self, session_id: UUID, user_id: UUID) -> dict[str, Any] | None:
        sb = get_supabase()
        res = (
            sb.table("wellness_sessions")
            .select("*")
            .eq("id", str(session_id))
            .eq("user_id", str(user_id))
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def create(self, user_id: UUID, title: str) -> dict[str, Any]:
        sb = get_supabase()
        res = (
            sb.table("wellness_sessions")
            .insert({"user_id": str(user_id), "title": title})
            .execute()
        )
        return res.data[0]

    def update_onboarding(self, session_id: UUID, data: dict[str, Any]) -> dict[str, Any]:
        sb = get_supabase()
        data["onboarding_complete"] = True
        res = sb.table("wellness_sessions").update(data).eq("id", str(session_id)).execute()
        return res.data[0]


class JournalRepository:
    def create(self, data: dict[str, Any]) -> dict[str, Any]:
        sb = get_supabase()
        res = sb.table("journal_entries").insert(data).execute()
        return res.data[0]

    def list_for_session(self, session_id: UUID, limit: int = 14) -> list[dict[str, Any]]:
        sb = get_supabase()
        res = (
            sb.table("journal_entries")
            .select("*")
            .eq("wellness_session_id", str(session_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return res.data or []

    def get_latest(self, session_id: UUID) -> dict[str, Any] | None:
        entries = self.list_for_session(session_id, limit=1)
        return entries[0] if entries else None


class MoodSnapshotRepository:
    def create(self, session_id: UUID, live_score: float, factors: dict) -> dict[str, Any]:
        sb = get_supabase()
        res = (
            sb.table("mood_snapshots")
            .insert(
                {
                    "wellness_session_id": str(session_id),
                    "live_score": live_score,
                    "factors": factors,
                }
            )
            .execute()
        )
        return res.data[0]

    def get_latest(self, session_id: UUID) -> dict[str, Any] | None:
        sb = get_supabase()
        res = (
            sb.table("mood_snapshots")
            .select("*")
            .eq("wellness_session_id", str(session_id))
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def list_recent(self, session_id: UUID, limit: int = 7) -> list[dict[str, Any]]:
        sb = get_supabase()
        res = (
            sb.table("mood_snapshots")
            .select("*")
            .eq("wellness_session_id", str(session_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return list(reversed(res.data or []))


class AnalysisRepository:
    def upsert(self, session_id: UUID, data: dict[str, Any]) -> dict[str, Any]:
        sb = get_supabase()
        res = sb.table("analysis_snapshots").insert({**data, "wellness_session_id": str(session_id)}).execute()
        return res.data[0]

    def get_latest(self, session_id: UUID) -> dict[str, Any] | None:
        sb = get_supabase()
        res = (
            sb.table("analysis_snapshots")
            .select("*")
            .eq("wellness_session_id", str(session_id))
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None


class DailyPlanRepository:
    def get_today(self, session_id: UUID) -> dict[str, Any] | None:
        sb = get_supabase()
        today = datetime.now(tz=UTC).date().isoformat()
        res = (
            sb.table("daily_plans")
            .select("*")
            .eq("wellness_session_id", str(session_id))
            .eq("plan_date", today)
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def upsert_today(self, session_id: UUID, activities: list, schedule: list) -> dict[str, Any]:
        sb = get_supabase()
        today = datetime.now(tz=UTC).date().isoformat()
        existing = self.get_today(session_id)
        payload = {
            "wellness_session_id": str(session_id),
            "plan_date": today,
            "activities": activities,
            "schedule": schedule,
        }
        if existing:
            res = sb.table("daily_plans").update(payload).eq("id", existing["id"]).execute()
        else:
            res = sb.table("daily_plans").insert(payload).execute()
        return res.data[0]


class StudySubjectsRepository:
    def get(self, session_id: UUID) -> dict[str, Any] | None:
        sb = get_supabase()
        res = (
            sb.table("study_subjects")
            .select("*")
            .eq("wellness_session_id", str(session_id))
            .limit(1)
            .execute()
        )
        return res.data[0] if res.data else None

    def upsert(self, session_id: UUID, subjects: list) -> dict[str, Any]:
        sb = get_supabase()
        existing = self.get(session_id)
        payload = {"wellness_session_id": str(session_id), "subjects": subjects}
        if existing:
            res = sb.table("study_subjects").update(payload).eq("id", existing["id"]).execute()
        else:
            res = sb.table("study_subjects").insert(payload).execute()
        return res.data[0]


class TodoRepository:
    def list_today(self, session_id: UUID) -> list[dict[str, Any]]:
        sb = get_supabase()
        today = datetime.now(tz=UTC).date().isoformat()
        res = (
            sb.table("session_todos")
            .select("*")
            .eq("wellness_session_id", str(session_id))
            .eq("todo_date", today)
            .order("time_slot", desc=False)
            .order("created_at", desc=False)
            .execute()
        )
        return res.data or []

    def create(self, session_id: UUID, title: str, category: str = "other",
               time_slot: str | None = None, source: str = "user") -> dict[str, Any]:
        sb = get_supabase()
        today = datetime.now(tz=UTC).date().isoformat()
        res = (
            sb.table("session_todos")
            .insert({
                "wellness_session_id": str(session_id),
                "title": title,
                "category": category,
                "time_slot": time_slot,
                "source": source,
                "todo_date": today,
            })
            .execute()
        )
        return res.data[0]

    def toggle(self, todo_id: UUID, completed: bool) -> dict[str, Any]:
        sb = get_supabase()
        res = sb.table("session_todos").update({"completed": completed}).eq("id", str(todo_id)).execute()
        return res.data[0]

    def delete(self, todo_id: UUID) -> None:
        sb = get_supabase()
        sb.table("session_todos").delete().eq("id", str(todo_id)).execute()

    def replace_ai_todos(self, session_id: UUID, items: list[dict[str, str]]) -> list[dict[str, Any]]:
        sb = get_supabase()
        today = datetime.now(tz=UTC).date().isoformat()
        sb.table("session_todos").delete().eq(
            "wellness_session_id", str(session_id)
        ).eq("todo_date", today).eq("source", "ai").execute()
        if not items:
            return []
        rows = [
            {
                "wellness_session_id": str(session_id),
                "title": it.get("title", ""),
                "category": it.get("category", "study"),
                "time_slot": it.get("time_slot"),
                "source": "ai",
                "todo_date": today,
            }
            for it in items
        ]
        res = sb.table("session_todos").insert(rows).execute()
        return res.data or []


class ChatRepository:
    def add(self, session_id: UUID, role: str, content: str) -> dict[str, Any]:
        sb = get_supabase()
        res = (
            sb.table("chat_messages")
            .insert(
                {
                    "wellness_session_id": str(session_id),
                    "role": role,
                    "content": content,
                }
            )
            .execute()
        )
        return res.data[0]

    def list_recent(self, session_id: UUID, limit: int = 20) -> list[dict[str, Any]]:
        sb = get_supabase()
        res = (
            sb.table("chat_messages")
            .select("*")
            .eq("wellness_session_id", str(session_id))
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
        return list(reversed(res.data or []))
