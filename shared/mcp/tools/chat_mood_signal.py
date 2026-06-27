from __future__ import annotations

from pydantic import BaseModel

from shared.mcp.llm import structured_completion
from shared.mcp.models import ChatMoodSignalOutput
from shared.mcp.registry import register_tool


class ChatMoodInput(BaseModel):
    messages: list[dict[str, str]]


@register_tool("chat_mood_signal")
class ChatMoodSignalTool:
    async def __call__(self, input: ChatMoodInput) -> ChatMoodSignalOutput:
        if not input.messages:
            return ChatMoodSignalOutput(signal=0.5, note="no chat history")
        lines = "\n".join(f"{m['role']}: {m['content']}" for m in input.messages[-5:])
        return structured_completion(
            "Estimate emotional tone from recent chat. Return signal 0-1 (low to positive).",
            lines,
            ChatMoodSignalOutput,
        )
