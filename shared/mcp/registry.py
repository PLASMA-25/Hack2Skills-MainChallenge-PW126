from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

T = TypeVar("T")

_registry: dict[str, type[Any]] = {}
_instances: dict[str, Any] = {}


def register_tool(name: str) -> Callable[[type[T]], type[T]]:
    def decorator(cls: type[T]) -> type[T]:
        _registry[name] = cls
        return cls

    return decorator


def get_tool(name: str) -> Any:
    if name not in _registry:
        raise KeyError(f"Unknown tool: {name}")
    if name not in _instances:
        _instances[name] = _registry[name]()
    return _instances[name]


def clear_tools() -> None:
    _instances.clear()
