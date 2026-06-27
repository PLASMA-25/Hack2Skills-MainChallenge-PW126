from __future__ import annotations

from pydantic import BaseModel

from shared.mcp.llm import structured_completion
from shared.mcp.registry import register_tool

CRISIS_KEYWORDS = [
    "suicide", "kill myself", "end my life", "self harm", "self-harm",
    "want to die", "no point living",
]

SYSTEM = """\
You are MindAnchor's safety assessment module for Indian exam-prep students.

Assess burnout and crisis risk based on the student's journal and mood data.
- risk_level: "low", "moderate", or "elevated"
- flagged: true ONLY for serious concern (consistent low mood + distress language)
- message: if flagged, a brief compassionate notice; if not flagged, null

Be sensitive: exam stress is normal, but persistent hopelessness or self-harm \
language must be flagged. False positives are better than missed flags.
"""


class RiskAssessInput(BaseModel):
    journal_text: str = ""
    chat_text: str = ""
    mood_score: int = 5
    stress_level: int = 5
    student_profile: str = ""


@register_tool("risk_assess")
class RiskAssessTool:
    async def __call__(self, input: RiskAssessInput) -> "RiskOutput":
        from shared.mcp.models import RiskOutput

        combined = f"{input.journal_text}\n{input.chat_text}".lower()
        for kw in CRISIS_KEYWORDS:
            if kw in combined:
                return RiskOutput(
                    risk_level="elevated",
                    flagged=True,
                    message="We noticed some concerning language. Please reach out to someone you trust, "
                    "or call iCall (9152987821) / Kiran (1800-599-0019).",
                )
        profile_line = f"\nStudent: {input.student_profile}" if input.student_profile else ""
        user = f"Mood: {input.mood_score}/5, Stress: {input.stress_level}/5{profile_line}\n{combined[:2000]}"
        return structured_completion(SYSTEM, user, RiskOutput)
