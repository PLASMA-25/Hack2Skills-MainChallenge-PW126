from __future__ import annotations

from pydantic import BaseModel, Field

from shared.mcp.llm import structured_completion
from shared.mcp.registry import register_tool

SYSTEM = """\
You are MindAnchor's daily schedule planner for Indian exam-prep students.

Create a realistic full-day schedule that balances study with wellness. Rules:
- Generate 8-12 items covering a full day (7 AM to 10 PM)
- Mix study blocks (60-90 min) with short breaks (15 min) and wellness activities
- Study blocks should name the specific subject and topic
- Include meals, exercise, and a wind-down period
- Each item needs: title (what to do), time_slot (e.g. "7:00 AM"), \
category (study/break/wellness), duration (e.g. "90 min")
- Adapt to the student's mood: low mood = lighter schedule with more breaks; \
high mood = focused deep-work blocks
- Use the student's study_hours to calibrate total study time
- If user preferences/chat context mention wanting more of a specific subject, \
weight that subject more heavily

Keep it practical and achievable. Indian students studying 8-12 hrs/day is normal \
but they NEED breaks to prevent burnout.
"""


class ScheduleItem(BaseModel):
    title: str
    time_slot: str
    category: str = Field(description="study, break, or wellness")
    duration: str = ""


class ScheduleOutput(BaseModel):
    items: list[ScheduleItem]


class GenerateScheduleInput(BaseModel):
    exam_type: str = ""
    student_profile: str = ""
    study_hours: float = 8
    subjects: list[str] = Field(default_factory=list)
    mood_score: int = 3
    preferences: str = ""
    search_context: str = ""


@register_tool("generate_schedule")
class GenerateScheduleTool:
    async def __call__(self, input: GenerateScheduleInput) -> ScheduleOutput:
        parts = [
            f"Exam: {input.exam_type or 'general'}",
            f"Target study hours: {input.study_hours}",
            f"Mood: {input.mood_score}/5",
            f"Subjects: {', '.join(input.subjects) or 'all core subjects'}",
        ]
        if input.student_profile:
            parts.append(f"Student: {input.student_profile}")
        if input.preferences:
            parts.append(f"Preferences: {input.preferences}")
        if input.search_context:
            parts.append(f"\nContext:\n{input.search_context}")
        user = "\n".join(parts)
        return structured_completion(SYSTEM, user, ScheduleOutput)
