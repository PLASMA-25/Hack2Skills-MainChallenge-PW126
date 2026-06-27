from __future__ import annotations

from pydantic import BaseModel, Field

from shared.mcp.registry import register_tool


class MoodEngineInput(BaseModel):
    mood_score: int = Field(ge=1, le=5)
    stress_level: int = Field(ge=1, le=5)
    sleep_hours: float = Field(ge=0, le=12, default=7)
    trend_scores: list[float] = Field(default_factory=list)
    chat_signal: float = Field(ge=0, le=1, default=0.5)


class MoodEngineOutput(BaseModel):
    live_score: float
    factors: dict[str, float]


@register_tool("mood_engine")
class MoodEngineTool:
    def __call__(self, input: MoodEngineInput) -> MoodEngineOutput:
        mood_norm = (input.mood_score - 1) / 4 * 100
        stress_penalty = (input.stress_level - 1) / 4 * 30
        sleep_bonus = min(max((input.sleep_hours - 5) / 3, 0), 1) * 10
        trend_avg = sum(input.trend_scores) / len(input.trend_scores) if input.trend_scores else mood_norm
        trend_weight = trend_avg * 0.2
        chat_weight = input.chat_signal * 100 * 0.15
        raw = mood_norm - stress_penalty + sleep_bonus + trend_weight + chat_weight
        live_score = round(max(0, min(100, raw)), 1)
        factors = {
            "mood": round(mood_norm, 1),
            "stress": round(stress_penalty, 1),
            "sleep": round(sleep_bonus, 1),
            "trend": round(trend_weight, 1),
            "chat": round(chat_weight, 1),
        }
        return MoodEngineOutput(live_score=live_score, factors=factors)
