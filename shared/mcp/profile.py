from __future__ import annotations


def build_student_profile(session: dict) -> str:
    """Build a short profile string from a wellness session record for LLM context."""
    parts: list[str] = []
    if session.get("display_name"):
        parts.append(f"Name: {session['display_name']}")
    if session.get("age"):
        parts.append(f"Age: {session['age']}")
    if session.get("gender"):
        parts.append(f"Gender: {session['gender']}")
    if session.get("exam_type"):
        parts.append(f"Exam: {session['exam_type']}")
    if session.get("days_to_exam"):
        parts.append(f"Days to exam: {session['days_to_exam']}")
    if session.get("study_hours_per_day"):
        parts.append(f"Study hours/day: {session['study_hours_per_day']}")
    return ", ".join(parts) if parts else "Student (no profile yet)"
