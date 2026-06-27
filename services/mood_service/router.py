from __future__ import annotations

import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from services.mood_service.tracker import MoodTrackerService
from shared.config import settings
from shared.db.repositories import (
    DailyPlanRepository, JournalRepository, StudySubjectsRepository,
    TodoRepository, WellnessSessionRepository,
)
from shared.deps import get_current_user
from shared.mcp.models import AnalyzeJournalInput
from shared.mcp.profile import build_student_profile
from shared.mcp.registry import get_tool
from shared.mcp.tools.generate_activities import GenerateActivitiesInput
from shared.mcp.tools.generate_schedule import GenerateScheduleInput
from shared.mcp.tools.generate_subjects import GenerateSubjectsInput
from shared.mcp.tools.web_search import search_exam_context

router = APIRouter(prefix="/api/sessions", tags=["Mood"])


class CreateSessionRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class OnboardingRequest(BaseModel):
    display_name: str | None = None
    age: int | None = Field(default=None, ge=13, le=40)
    gender: str | None = None
    exam_type: str | None = None
    days_to_exam: int | None = None
    study_hours_per_day: float | None = None
    initial_feeling: str | None = None
    mood_score: int = Field(ge=1, le=5)
    stress_level: int = Field(default=3, ge=1, le=5)
    sleep_hours: float = Field(ge=0, le=12, default=7)
    journal_text: str = Field(default="")


class CheckinRequest(BaseModel):
    mood_score: int = Field(ge=1, le=5)
    stress_level: int = Field(ge=1, le=5)
    sleep_hours: float = Field(ge=0, le=12, default=7)
    journal_text: str = Field(default="")


class PanelUpdateRequest(BaseModel):
    mood_score: int = Field(ge=1, le=5)
    stress_level: int = Field(ge=1, le=5)
    sleep_hours: float = Field(ge=0, le=12, default=7)


def _require_session(session_id: UUID, user: dict) -> dict:
    session = WellnessSessionRepository().get(session_id, UUID(user["id"]))
    if not session:
        raise HTTPException(404, "Session not found")
    return session


@router.get("")
async def list_sessions(user: dict = Depends(get_current_user)):
    sessions = WellnessSessionRepository().list_for_user(UUID(user["id"]))
    return {"sessions": sessions, "max": settings.max_sessions_per_user}


@router.post("")
async def create_session(body: CreateSessionRequest, user: dict = Depends(get_current_user)):
    repo = WellnessSessionRepository()
    count = repo.count_for_user(UUID(user["id"]))
    if count >= settings.max_sessions_per_user:
        raise HTTPException(409, "Maximum journeys reached (5). Archive or use an existing journey.")
    session = repo.create(UUID(user["id"]), body.title)
    return session


@router.post("/{session_id}/onboarding")
async def onboarding(session_id: UUID, body: OnboardingRequest, user: dict = Depends(get_current_user)):
    session = _require_session(session_id, user)
    if session.get("onboarding_complete"):
        raise HTTPException(400, "Onboarding already complete")

    repo = WellnessSessionRepository()
    profile_fields = body.model_dump(exclude={"mood_score", "stress_level", "sleep_hours", "journal_text"})
    updated = repo.update_onboarding(session_id, profile_fields)

    profile_str = build_student_profile({**session, **profile_fields})

    tasks: dict[str, asyncio.Task] = {}

    if body.journal_text.strip():
        tasks["analyze"] = asyncio.create_task(
            get_tool("analyze_journal")(
                AnalyzeJournalInput(
                    journal_text=body.journal_text,
                    mood_score=body.mood_score,
                    stress_level=body.stress_level,
                    exam_type=body.exam_type,
                    student_profile=profile_str,
                )
            )
        )

    tasks["search"] = asyncio.create_task(
        search_exam_context(body.exam_type, "student mental wellness preparation tips")
    )

    if tasks:
        await asyncio.gather(*tasks.values(), return_exceptions=True)

    tags: list[str] = []
    insight: str | None = None
    if "analyze" in tasks:
        try:
            analyze = tasks["analyze"].result()
            tags = analyze.tags
            insight = analyze.instant_insight
        except Exception:
            pass

    search_context = ""
    if "search" in tasks:
        try:
            search_context = tasks["search"].result()
        except Exception:
            pass

    JournalRepository().create(
        {
            "wellness_session_id": str(session_id),
            "mood_score": body.mood_score,
            "stress_level": body.stress_level,
            "sleep_hours": body.sleep_hours,
            "journal_text": body.journal_text or "(no entry)",
            "ai_tags": tags,
            "instant_insight": insight,
        }
    )

    tracker = MoodTrackerService()
    tracker.update_panel(session_id, body.mood_score, body.stress_level, body.sleep_hours)

    subjects_task = asyncio.create_task(
        get_tool("generate_subjects")(
            GenerateSubjectsInput(
                exam_type=body.exam_type or "general",
                student_profile=profile_str,
                search_context=search_context,
            )
        )
    )
    activities_task = asyncio.create_task(
        get_tool("generate_activities")(
            GenerateActivitiesInput(
                mood_score=body.mood_score,
                stress_level=body.stress_level,
                exam_type=body.exam_type,
                student_profile=profile_str,
                search_context=search_context,
            )
        )
    )
    snapshot_task = asyncio.create_task(tracker.recalculate(session_id, "checkin"))

    await asyncio.gather(subjects_task, activities_task, snapshot_task, return_exceptions=True)

    subject_names: list[str] = []
    try:
        subjects_result = subjects_task.result()
        subjects_data = [s.model_dump() for s in subjects_result.subjects]
        StudySubjectsRepository().upsert(session_id, subjects_data)
        subject_names = [s.name for s in subjects_result.subjects]
    except Exception:
        pass

    try:
        activities = activities_task.result()
        DailyPlanRepository().upsert_today(session_id, activities.activities, activities.schedule)
    except Exception:
        pass

    try:
        schedule_result = await get_tool("generate_schedule")(
            GenerateScheduleInput(
                exam_type=body.exam_type or "",
                student_profile=profile_str,
                study_hours=float(body.study_hours_per_day or 8),
                subjects=subject_names,
                mood_score=body.mood_score,
            )
        )
        TodoRepository().replace_ai_todos(
            session_id,
            [item.model_dump() for item in schedule_result.items],
        )
    except Exception:
        pass

    snapshot = None
    try:
        snapshot = snapshot_task.result()
    except Exception:
        pass

    return {"session": updated, "snapshot": snapshot, "insight": insight}


@router.post("/{session_id}/checkin")
async def checkin(session_id: UUID, body: CheckinRequest, user: dict = Depends(get_current_user)):
    session = _require_session(session_id, user)
    profile_str = build_student_profile(session)

    tags: list[str] = []
    insight: str | None = None
    if body.journal_text.strip():
        analyze = await get_tool("analyze_journal")(
            AnalyzeJournalInput(
                journal_text=body.journal_text,
                mood_score=body.mood_score,
                stress_level=body.stress_level,
                exam_type=session.get("exam_type"),
                student_profile=profile_str,
            )
        )
        tags = analyze.tags
        insight = analyze.instant_insight
    entry = JournalRepository().create(
        {
            "wellness_session_id": str(session_id),
            "mood_score": body.mood_score,
            "stress_level": body.stress_level,
            "sleep_hours": body.sleep_hours,
            "journal_text": body.journal_text or "(no entry)",
            "ai_tags": tags,
            "instant_insight": insight,
        }
    )
    tracker = MoodTrackerService()
    tracker.update_panel(session_id, body.mood_score, body.stress_level, body.sleep_hours)
    snapshot = await tracker.recalculate(session_id, "checkin")
    return {"entry": entry, "snapshot": snapshot, "insight": insight}


@router.patch("/{session_id}/mood")
async def update_mood_panel(session_id: UUID, body: PanelUpdateRequest, user: dict = Depends(get_current_user)):
    _require_session(session_id, user)
    tracker = MoodTrackerService()
    tracker.update_panel(session_id, body.mood_score, body.stress_level, body.sleep_hours)
    snapshot = await tracker.recalculate(session_id, "panel")
    return {"snapshot": snapshot}


# =================== TODOS ===================

class CreateTodoRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    category: str = Field(default="other", pattern=r"^(study|wellness|break|other)$")
    time_slot: str | None = None


class ToggleTodoRequest(BaseModel):
    completed: bool


@router.get("/{session_id}/todos")
async def list_todos(session_id: UUID, user: dict = Depends(get_current_user)):
    _require_session(session_id, user)
    todos = TodoRepository().list_today(session_id)
    return {"todos": todos}


@router.post("/{session_id}/todos", status_code=201)
async def create_todo(session_id: UUID, body: CreateTodoRequest, user: dict = Depends(get_current_user)):
    _require_session(session_id, user)
    todo = TodoRepository().create(session_id, body.title, body.category, body.time_slot, source="user")
    return todo


@router.patch("/{session_id}/todos/{todo_id}")
async def toggle_todo(session_id: UUID, todo_id: UUID, body: ToggleTodoRequest, user: dict = Depends(get_current_user)):
    _require_session(session_id, user)
    todo = TodoRepository().toggle(todo_id, body.completed)
    return todo


@router.delete("/{session_id}/todos/{todo_id}", status_code=204)
async def delete_todo(session_id: UUID, todo_id: UUID, user: dict = Depends(get_current_user)):
    _require_session(session_id, user)
    TodoRepository().delete(todo_id)
