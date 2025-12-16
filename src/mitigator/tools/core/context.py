"""
Tool context management using context variables.

This module provides a centralized context system for tools to access shared
execution state without requiring parameters to be passed through every function call.
Uses Python's contextvars for thread-safe and async-safe context management.
"""

from contextvars import ContextVar
from typing import Any

# Single context variable that holds all shared state as a dictionary
# Using a shared dictionary so all executions can see the same state
_tool_context: ContextVar[dict[str, Any]] = ContextVar("tool_context", default={})  # noqa: B039


class ToolContext:
    """Context manager for tool execution with shared state stored in a dictionary."""

    @classmethod
    def set(cls, key: str, value: Any) -> None:
        """Set a value in the tool context.

        Args:
            key: The context key to set
            value: The value to store
        """
        context = _tool_context.get()
        context[key] = value

    @classmethod
    def get(cls, key: str, default: Any = None) -> Any:
        """Get a value from the tool context.

        Args:
            key: The context key to retrieve
            default: Default value if key is not found

        Returns:
            The stored value or default if not found
        """
        context = _tool_context.get()
        return context.get(key, default)

    @classmethod
    def get_required(cls, key: str) -> Any:
        """Get a required value from the tool context.

        Args:
            key: The context key to retrieve

        Returns:
            The stored value

        Raises:
            KeyError: If the key is not found in context
        """
        context = _tool_context.get()
        if key not in context:
            raise KeyError(f"Required context key '{key}' not found in tool context")
        return context[key]

    @classmethod
    def update(cls, data: dict[str, Any]) -> None:
        """Update multiple values in the tool context.

        Args:
            data: Dictionary of key-value pairs to update in context
        """
        context = _tool_context.get()
        context.update(data)

    @classmethod
    def clear(cls) -> None:
        """Clear all values from the tool context."""
        context = _tool_context.get()
        context.clear()

    @classmethod
    def get_all(cls) -> dict[str, Any]:
        """Get all values from the tool context.

        Returns:
            Copy of the entire context dictionary
        """
        return _tool_context.get().copy()

    @classmethod
    def has(cls, key: str) -> bool:
        """Check if a key exists in the tool context.

        Args:
            key: The context key to check

        Returns:
            True if key exists, False otherwise
        """
        context = _tool_context.get()
        return key in context
