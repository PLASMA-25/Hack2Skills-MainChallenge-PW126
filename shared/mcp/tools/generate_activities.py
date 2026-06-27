from __future__ import annotations

from pydantic import BaseModel

from shared.mcp.llm import structured_completion
from shared.mcp.models import ActivitiesOutput
from shared.mcp.registry import register_tool

SYSTEM = """\
You are MindAnchor's wellness activity planner for Indian exam-prep students.

Generate exactly 3 practical, doable wellness activities and a simple daily schedule.

Guidelines:
- Activities must be realistic for a student studying 6-12 hours/day
- Include a mix of: quick stress relief (5-10 min), physical movement, and a \
mindfulness/social activity
- Tailor to the student's exam and situation (e.g. NEET students: biology-break \
walks; JEE students: Pomodoro with stretching; UPSC: news-digest + journaling)
- Each activity needs: "name" (short title), "description" (1-2 sentences with \
specific instructions), "duration" (e.g. "10 min")
- Schedule items need: "time" (e.g. "7:00 AM"), "activity" (what to do)
- Schedule should weave activities around study blocks, not replace them
- Be culturally aware: suggest things available in India (no expensive equipment)

If web search context is provided, use it to make suggestions more specific to \
the student's exam syllabus and preparation stage.
"""


class GenerateActivitiesInput(BaseModel):
    mood_score: int
    stress_level: int
    exam_type: str | None = None
    triggers: list[str] = []
    student_profile: str = ""
    search_context: str = ""


@register_tool("generate_activities")
class GenerateActivitiesTool:
    async def __call__(self, input: GenerateActivitiesInput) -> ActivitiesOutput:
        parts = [
            f"Exam: {input.exam_type or 'general'}",
            f"Mood: {input.mood_score}/5, Stress: {input.stress_level}/5",
            f"Known triggers: {', '.join(input.triggers) or 'none yet'}",
        ]
        if input.student_profile:
            parts.append(f"Student: {input.student_profile}")
        if input.search_context:
            parts.append(f"\nRelevant context from web:\n{input.search_context}")
        user = "\n".join(parts)
        return structured_completion(SYSTEM, user, ActivitiesOutput)
