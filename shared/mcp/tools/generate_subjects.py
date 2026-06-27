from __future__ import annotations

from pydantic import BaseModel, Field

from shared.mcp.llm import structured_completion
from shared.mcp.registry import register_tool

SYSTEM = """\
You are MindAnchor's exam syllabus expert for Indian competitive exams.

Given an exam type, return the core subjects with:
1. **name** -- subject name (e.g. "Physics", "Organic Chemistry")
2. **icon** -- one of: atom, flask, calculator, book, brain, globe, pen, code
3. **description** -- key topics covered (1 sentence, comma-separated)
4. **resources** -- 2-3 well-known reference books, YouTube channels, or free \
websites that Indian students actually use. Include real names.

Exam subject mappings:
- JEE: Physics, Chemistry (split into Physical/Organic/Inorganic if needed), Mathematics
- NEET: Physics, Chemistry, Biology (Botany + Zoology)
- GATE: depends on branch, default to CS (DSA, OS, DBMS, Networks, Math)
- UPSC: History, Geography, Polity, Economy, Science, Current Affairs
- Board Exams: Physics, Chemistry, Math, English, Hindi (or regional language)

If web search context is provided, use it to include real, current resource URLs.
Otherwise, use well-known resources (HC Verma, NCERT, Unacademy, PW, etc.)
"""


class SubjectResource(BaseModel):
    title: str
    url: str = ""


class Subject(BaseModel):
    name: str
    icon: str = "book"
    description: str
    resources: list[SubjectResource] = Field(default_factory=list)


class SubjectsOutput(BaseModel):
    subjects: list[Subject]


class GenerateSubjectsInput(BaseModel):
    exam_type: str
    student_profile: str = ""
    search_context: str = ""


@register_tool("generate_subjects")
class GenerateSubjectsTool:
    async def __call__(self, input: GenerateSubjectsInput) -> SubjectsOutput:
        parts = [f"Exam: {input.exam_type}"]
        if input.student_profile:
            parts.append(f"Student: {input.student_profile}")
        if input.search_context:
            parts.append(f"\nWeb search results for reference:\n{input.search_context}")
        user = "\n".join(parts)
        return structured_completion(SYSTEM, user, SubjectsOutput)
