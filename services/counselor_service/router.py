from __future__ import annotations

import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from services.mood_service.tracker import MoodTrackerService
from shared.db.repositories import (
    ChatRepository, JournalRepository, StudySubjectsRepository,
    TodoRepository, WellnessSessionRepository,
)
from shared.deps import get_current_user
from shared.mcp.profile import build_student_profile
from shared.mcp.registry import get_tool
from shared.mcp.tools.counselor_reply import CounselorInput, prepend_helplines
from shared.mcp.tools.generate_schedule import GenerateScheduleInput
from shared.mcp.tools.risk_assess import RiskAssessInput
from shared.mcp.tools.web_search import search_exam_context

router = APIRouter(prefix="/api/sessions", tags=["Counselor"])


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


def _require_session(session_id: UUID, user: dict) -> dict:
    session = WellnessSessionRepository().get(session_id, UUID(user["id"]))
    if not session:
        raise HTTPException(404, "Session not found")
    return session


def _build_context(session: dict, journals: list) -> str:
    parts = [
        f"Journey: {session.get('title')}",
        f"Exam: {session.get('exam_type', 'general')}",
        f"Days to exam: {session.get('days_to_exam', 'unknown')}",
    ]
    if journals:
        latest = journals[-1]
        parts.append(f"Latest mood {latest.get('mood_score')}/5, stress {latest.get('stress_level')}/5")
        parts.append(f"Recent journal: {latest.get('journal_text', '')[:500]}")
    return "\n".join(parts)


@router.post("/{session_id}/chat")
async def chat(session_id: UUID, body: ChatRequest, user: dict = Depends(get_current_user)):
    session = _require_session(session_id, user)
    profile_str = build_student_profile(session)

    chat_repo = ChatRepository()
    journals = JournalRepository().list_for_session(session_id, limit=5)
    history = chat_repo.list_recent(session_id, limit=20)

    chat_repo.add(session_id, "user", body.message)

    context = _build_context(session, list(reversed(journals)))
    latest = journals[0] if journals else {}

    risk_task = asyncio.create_task(
        get_tool("risk_assess")(
            RiskAssessInput(
                journal_text=latest.get("journal_text", ""),
                chat_text=body.message,
                mood_score=latest.get("mood_score", 3),
                stress_level=latest.get("stress_level", 3),
                student_profile=profile_str,
            )
        )
    )

    search_context = ""
    try:
        search_context = await search_exam_context(
            session.get("exam_type"), "student wellness"
        )
    except Exception:
        pass

    counselor = await get_tool("counselor_reply")(
        CounselorInput(
            message=body.message,
            context_summary=context,
            chat_history=[{"role": m["role"], "content": m["content"]} for m in history],
            student_profile=profile_str,
            search_context=search_context,
        )
    )

    risk = await risk_task
    reply = counselor.reply
    if risk.flagged:
        reply = prepend_helplines(reply)

    schedule_updated = False
    if counselor.update_schedule:
        try:
            subjects_row = StudySubjectsRepository().get(session_id)
            subject_names = []
            if subjects_row and subjects_row.get("subjects"):
                subject_names = [s.get("name", "") for s in subjects_row["subjects"] if isinstance(s, dict)]

            schedule_result = await get_tool("generate_schedule")(
                GenerateScheduleInput(
                    exam_type=session.get("exam_type", ""),
                    student_profile=profile_str,
                    study_hours=float(session.get("study_hours_per_day") or 8),
                    subjects=subject_names,
                    mood_score=latest.get("mood_score", 3),
                    preferences=counselor.schedule_reason,
                )
            )
            TodoRepository().replace_ai_todos(
                session_id,
                [item.model_dump() for item in schedule_result.items],
            )
            schedule_updated = True
        except Exception:
            pass

    saved = chat_repo.add(session_id, "assistant", reply)
    await MoodTrackerService().recalculate(session_id, "chat")

    return {
        "reply": saved.get("content", reply),
        "risk": risk.model_dump(),
        "schedule_updated": schedule_updated,
    }
