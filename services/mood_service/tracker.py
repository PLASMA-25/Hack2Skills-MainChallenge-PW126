from __future__ import annotations

from uuid import UUID

from shared.db.repositories import (
    ChatRepository,
    JournalRepository,
    MoodSnapshotRepository,
    WellnessSessionRepository,
)
from shared.mcp.registry import get_tool
from shared.mcp.tools.chat_mood_signal import ChatMoodInput
from shared.mcp.tools.mood_engine import MoodEngineInput


class MoodTrackerService:
    def __init__(self) -> None:
        self.sessions = WellnessSessionRepository()
        self.journals = JournalRepository()
        self.moods = MoodSnapshotRepository()
        self.chats = ChatRepository()

    async def recalculate(self, session_id: UUID, trigger: str) -> dict:
        session = self._get_session_raw(session_id)
        panel = self._panel_state(session)
        trend = self.moods.list_recent(session_id, limit=7)
        trend_scores = [float(s["live_score"]) for s in trend]
        chat_msgs = self.chats.list_recent(session_id, limit=5)
        chat_signal = 0.5
        if chat_msgs and trigger in ("chat", "checkin", "panel"):
            result = await get_tool("chat_mood_signal")(
                ChatMoodInput(messages=[{"role": m["role"], "content": m["content"]} for m in chat_msgs])
            )
            chat_signal = result.signal
        engine = get_tool("mood_engine")
        output = engine(
            MoodEngineInput(
                mood_score=panel["mood_score"],
                stress_level=panel["stress_level"],
                sleep_hours=panel["sleep_hours"],
                trend_scores=trend_scores,
                chat_signal=chat_signal,
            )
        )
        snapshot = self.moods.create(session_id, output.live_score, {**output.factors, "trigger": trigger})
        return snapshot

    def _panel_state(self, session: dict) -> dict:
        latest = self.journals.get_latest(UUID(session["id"]))
        return {
            "mood_score": session.get("panel_mood") or (latest or {}).get("mood_score", 3),
            "stress_level": session.get("panel_stress") or (latest or {}).get("stress_level", 3),
            "sleep_hours": float(
                session.get("panel_sleep_hours") or (latest or {}).get("sleep_hours") or 7
            ),
        }

    def _get_session_raw(self, session_id: UUID) -> dict:
        from shared.db.client import get_supabase

        sb = get_supabase()
        res = sb.table("wellness_sessions").select("*").eq("id", str(session_id)).limit(1).execute()
        if not res.data:
            raise ValueError("Session not found")
        return res.data[0]

    def update_panel(self, session_id: UUID, mood: int, stress: int, sleep_hours: float) -> None:
        from shared.db.client import get_supabase

        sb = get_supabase()
        sb.table("wellness_sessions").update(
            {"panel_mood": mood, "panel_stress": stress, "panel_sleep_hours": sleep_hours}
        ).eq("id", str(session_id)).execute()
