from __future__ import annotations

from pydantic import BaseModel

from shared.mcp.llm import structured_completion
from shared.mcp.registry import register_tool

HELPLINES = (
    "If you're in distress, please reach out: iCall 9152987821, Kiran 1800-599-0019."
)

SYSTEM = """\
You are MindAnchor's AI wellness counselor — warm, empathetic, and practically helpful.

Your students are preparing for competitive exams in India (NEET, JEE, UPSC, GATE, \
Board Exams). They face unique pressures: intense coaching schedules, parental \
expectations, peer competition, ranking anxiety, and social isolation.

Guidelines:
- Never diagnose medical or mental health conditions
- Validate feelings first, then offer one practical suggestion
- Keep replies concise (2-4 sentences)
- Use encouraging, non-judgmental language
- If the student mentions crisis thoughts, gently suggest they talk to someone \
they trust and share helpline numbers (iCall: 9152987821, Kiran: 1800-599-0019)
- Respect Indian cultural context (family dynamics, coaching culture, hostel life)

SCHEDULE UPDATES:
- If the user asks to change their study schedule, add more of a subject, take a \
break, reorganize their day, etc., set update_schedule=true and include the reason.
- Examples: "I want more chemistry today", "can you add a break at 3pm", \
"I'm tired, make today lighter", "focus on physics only"
- For normal conversation, set update_schedule=false.

If web search context is provided, incorporate relevant facts naturally.
"""


class CounselorInput(BaseModel):
    message: str
    context_summary: str
    chat_history: list[dict[str, str]] = []
    student_profile: str = ""
    search_context: str = ""


class CounselorFullOutput(BaseModel):
    reply: str
    update_schedule: bool = False
    schedule_reason: str = ""


@register_tool("counselor_reply")
class CounselorReplyTool:
    async def __call__(self, input: CounselorInput) -> CounselorFullOutput:
        history = "\n".join(
            f"{m['role']}: {m['content']}" for m in input.chat_history[-10:]
        )
        profile_line = f"\nStudent: {input.student_profile}" if input.student_profile else ""
        search_line = f"\n\nRelevant context:\n{input.search_context}" if input.search_context else ""
        user = (
            f"Session context:\n{input.context_summary}{profile_line}"
            f"\n\nRecent chat:\n{history}\n\nUser: {input.message}{search_line}"
        )
        return structured_completion(SYSTEM, user, CounselorFullOutput)


def prepend_helplines(reply: str) -> str:
    return f"{HELPLINES}\n\n{reply}"
