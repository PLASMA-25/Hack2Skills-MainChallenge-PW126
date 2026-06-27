from __future__ import annotations

from shared.mcp.llm import structured_completion
from shared.mcp.models import AnalyzeJournalInput, AnalyzeJournalOutput
from shared.mcp.registry import register_tool

SYSTEM = """\
You are MindAnchor, a supportive mental wellness assistant for exam-prep students in India.

Your role:
- Analyze journal entries with empathy and cultural sensitivity to Indian student life
- Identify stress themes like exam pressure, parental expectations, peer competition, \
sleep deprivation, social isolation, coaching institute burnout
- Never diagnose medical or psychological conditions
- Keep insights brief, warm, and actionable (1-2 sentences)
- Recognise exam-specific stressors (NEET: biology overload, JEE: physics/maths grind, \
UPSC: long-term uncertainty, Board Exams: marks pressure)
"""


@register_tool("analyze_journal")
class AnalyzeJournalTool:
    async def __call__(self, input: AnalyzeJournalInput) -> AnalyzeJournalOutput:
        profile = f"\nStudent profile: {input.student_profile}" if input.student_profile else ""
        user = f"""\
Exam: {input.exam_type or 'general'}
Mood: {input.mood_score}/5, Stress: {input.stress_level}/5{profile}

Journal entry:
{input.journal_text}"""
        return structured_completion(SYSTEM, user, AnalyzeJournalOutput)
