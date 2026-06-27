from __future__ import annotations

import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from shared.db.repositories import (
    AnalysisRepository,
    DailyPlanRepository,
    JournalRepository,
    MoodSnapshotRepository,
    StudySubjectsRepository,
    TodoRepository,
    WellnessSessionRepository,
)
from shared.deps import get_current_user
from shared.mcp.profile import build_student_profile
from shared.mcp.registry import get_tool
from shared.mcp.tools.detect_patterns import DetectPatternsInput
from shared.mcp.tools.generate_activities import GenerateActivitiesInput
from shared.mcp.tools.risk_assess import RiskAssessInput
from shared.mcp.tools.web_search import search_exam_context

router = APIRouter(prefix="/api/sessions", tags=["Analytics"])


def _require_session(session_id: UUID, user: dict) -> dict:
    session = WellnessSessionRepository().get(session_id, UUID(user["id"]))
    if not session:
        raise HTTPException(404, "Session not found")
    return session


@router.get("/{session_id}/dashboard")
async def dashboard(session_id: UUID, user: dict = Depends(get_current_user)):
    session = _require_session(session_id, user)
    profile_str = build_student_profile(session)

    journals = JournalRepository().list_for_session(session_id, limit=14)
    moods = MoodSnapshotRepository().list_recent(session_id, limit=7)
    analysis_repo = AnalysisRepository()
    plan_repo = DailyPlanRepository()

    patterns = analysis_repo.get_latest(session_id)
    daily_plan = plan_repo.get_today(session_id)
    latest_journal = journals[0] if journals else None
    mood_score = (latest_journal or {}).get("mood_score", 3)
    stress_level = (latest_journal or {}).get("stress_level", 3)

    ai_tasks: dict[str, asyncio.Task] = {}
    need_patterns = len(journals) >= 2 and not patterns
    existing_activities = (daily_plan or {}).get("activities", [])
    need_activities = not daily_plan or not existing_activities
    journal_text = (latest_journal or {}).get("journal_text", "")
    need_risk = bool(latest_journal) and journal_text.strip() and journal_text != "(no entry)"

    if need_activities:
        ai_tasks["search"] = asyncio.create_task(
            search_exam_context(session.get("exam_type"), "wellness tips")
        )

    if need_patterns:
        ai_tasks["patterns"] = asyncio.create_task(
            get_tool("detect_patterns")(
                DetectPatternsInput(
                    journals=journals,
                    mood_scores=[float(m["live_score"]) for m in moods] if moods else [],
                    exam_type=session.get("exam_type"),
                    student_profile=profile_str,
                )
            )
        )

    if need_risk:
        ai_tasks["risk"] = asyncio.create_task(
            get_tool("risk_assess")(
                RiskAssessInput(
                    journal_text=journal_text,
                    mood_score=mood_score,
                    stress_level=stress_level,
                    student_profile=profile_str,
                )
            )
        )

    if ai_tasks:
        await asyncio.gather(*ai_tasks.values(), return_exceptions=True)

    if "patterns" in ai_tasks:
        try:
            detected = ai_tasks["patterns"].result()
            patterns = analysis_repo.upsert(
                session_id,
                {
                    "triggers": detected.triggers,
                    "patterns": detected.patterns,
                    "weekly_summary": detected.weekly_summary,
                    "risk_level": detected.risk_level,
                },
            )
        except Exception:
            pass

    search_context = ""
    if "search" in ai_tasks:
        try:
            search_context = ai_tasks["search"].result()
        except Exception:
            pass

    if need_activities:
        triggers = (patterns or {}).get("triggers", [])
        try:
            activities_result = await get_tool("generate_activities")(
                GenerateActivitiesInput(
                    mood_score=mood_score,
                    stress_level=stress_level,
                    exam_type=session.get("exam_type"),
                    triggers=triggers if isinstance(triggers, list) else [],
                    student_profile=profile_str,
                    search_context=search_context,
                )
            )
            daily_plan = plan_repo.upsert_today(
                session_id, activities_result.activities, activities_result.schedule
            )
        except Exception:
            pass

    risk_flag = False
    risk_message = None
    if "risk" in ai_tasks:
        try:
            risk = ai_tasks["risk"].result()
            risk_flag = risk.flagged
            risk_message = risk.message
        except Exception:
            pass

    mood_trend = [float(m["live_score"]) / 20.0 for m in moods] if moods else []
    pattern_list = (patterns or {}).get("patterns", [])
    activity_list = (daily_plan or {}).get("activities", [])
    if isinstance(activity_list, list) and activity_list and isinstance(activity_list[0], str):
        activity_list = [{"name": a, "description": ""} for a in activity_list]

    subjects_row = StudySubjectsRepository().get(session_id)
    subjects = subjects_row["subjects"] if subjects_row and subjects_row.get("subjects") else []

    todos = TodoRepository().list_today(session_id)

    return {
        "mood_score": mood_score,
        "stress_level": stress_level,
        "mood_trend": mood_trend,
        "patterns": pattern_list if isinstance(pattern_list, list) else [],
        "activities": activity_list if isinstance(activity_list, list) else [],
        "risk_flag": risk_flag,
        "risk_message": risk_message,
        "subjects": subjects,
        "todos": todos,
    }
