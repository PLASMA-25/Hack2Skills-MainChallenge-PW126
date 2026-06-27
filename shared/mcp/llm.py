from __future__ import annotations

import json
from typing import TypeVar

from openai import OpenAI
from pydantic import BaseModel

from shared.config import settings

T = TypeVar("T", bound=BaseModel)

_client: OpenAI | None = None


def get_openai() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client


def structured_completion(system_prompt: str, user_prompt: str, output_model: type[T]) -> T:
    client = get_openai()
    response = client.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format=output_model,
    )
    parsed = response.choices[0].message.parsed
    if parsed is None:
        raise ValueError("Empty LLM response")
    return parsed


def text_completion(system_prompt: str, user_prompt: str) -> str:
    client = get_openai()
    response = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    content = response.choices[0].message.content
    return content or ""
