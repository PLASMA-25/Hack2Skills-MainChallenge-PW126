from __future__ import annotations

from pydantic import BaseModel

from shared.mcp.llm import structured_completion
from shared.mcp.models import PatternOutput
from shared.mcp.registry import register_tool

SYSTEM = """\
You are MindAnchor's pattern-detection engine for Indian exam-prep students.

Analyse the student's recent journal entries and mood scores to identify:
1. **Triggers** — specific recurring stressors (e.g. "mock test anxiety", \
"parental comparison", "sleep debt before revision", "coaching schedule overload")
2. **Patterns** — behavioural or emotional trends (e.g. "mood dips on weekends \
when alone", "stress spikes before weekly tests")
3. **Weekly summary** — a 2-3 sentence compassionate overview of the week
4. **Risk level** — "low", "moderate", or "elevated"

Be culturally aware: Indian students face unique pressures (coaching culture, \
family expectations, competitive ranking systems). Frame observations with empathy, \
never blame or diagnose.
"""


class DetectPatternsInput(BaseModel):
    journals: list[dict]
    mood_scores: list[float]
    exam_type: str | None = None
    student_profile: str = ""


@register_tool("detect_patterns")
class DetectPatternsTool:
    async def __call__(self, input: DetectPatternsInput) -> PatternOutput:
        journal_text = "\n---\n".join(
            f"Mood {j.get('mood_score', '?')}/5, Stress {j.get('stress_level', '?')}/5: "
            f"{j.get('journal_text', '')}"
            for j in input.journals[:7]
        )
        moods = ", ".join(str(s) for s in input.mood_scores[-7:])
        profile = f"\nStudent: {input.student_profile}" if input.student_profile else ""
        user = f"Exam: {input.exam_type or 'general'}{profile}\nRecent mood scores: {moods}\n\nJournal entries:\n{journal_text}"
        return structured_completion(SYSTEM, user, PatternOutput)
