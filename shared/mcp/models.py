from __future__ import annotations

from pydantic import BaseModel, Field


class AnalyzeJournalInput(BaseModel):
    journal_text: str
    mood_score: int
    stress_level: int
    exam_type: str | None = None
    student_profile: str = ""


class AnalyzeJournalOutput(BaseModel):
    tags: list[str] = Field(description="Stress theme tags")
    instant_insight: str = Field(description="One supportive insight sentence")
    sentiment: str = Field(description="positive, neutral, or negative")


class ChatMoodSignalOutput(BaseModel):
    signal: float = Field(ge=0, le=1, description="0=very low mood, 1=positive")
    note: str = ""


class PatternOutput(BaseModel):
    triggers: list[str]
    patterns: list[str]
    weekly_summary: str
    risk_level: str = Field(description="low, moderate, or elevated")


class ActivitiesOutput(BaseModel):
    activities: list[dict[str, str]]
    schedule: list[dict[str, str]]


class RiskOutput(BaseModel):
    risk_level: str
    flagged: bool
    message: str | None = None


class CounselorOutput(BaseModel):
    reply: str
