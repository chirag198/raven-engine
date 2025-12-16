"""
Tool registry system for managing agent tools.

This module provides a simple registry system for registering tools
that can be used by agents during the vulnerability mitigation process.
"""

from collections.abc import Callable
from typing import Any

from langchain.tools import BaseTool
from langchain.tools import tool as langchain_tool

# Global registry dictionary mapping function names to BaseTool instances
registry: dict[str, BaseTool] = {}


def tool(func: Callable | None = None, **kwargs: Any) -> Callable | BaseTool:
    """
    Tool decorator factory to register a function as a LangChain tool in the global registry.

    This decorator wraps functions with @tool from langchain.tools,
    automatically providing Pydantic validation and JSON schema generation.

    Args:
        func: The function to register (when used as @tool)
        **kwargs: Additional arguments to pass to langchain tool decorator

    Returns:
        The BaseTool instance, now registered in the global registry

    Example:
        @tool
        def search_database(query: str, limit: int = 10) -> str:
            '''Search the customer database for records matching the query.

            Args:
                query: Search terms to look for
                limit: Maximum number of results to return
            '''
            return f"Found {limit} results for '{query}'"
    """

    def decorator(f: Callable) -> BaseTool:
        # Wrap the function with @tool from langchain.tools
        # This creates a BaseTool instance with proper schema validation
        tool_instance = langchain_tool(f, **kwargs)

        # Register the BaseTool using its name as the key
        registry[tool_instance.name] = tool_instance

        return tool_instance

    # Support both @tool and @tool() usage patterns
    return decorator(func) if func else decorator


def get_tools(tool_names: list[str]) -> list[BaseTool]:
    """Get BaseTool instances from the registry by their names.

    Args:
        tool_names: List of tool function names to retrieve

    Returns:
        List of BaseTool instances that were found in the registry.
        Tools not found in registry are silently skipped.
    """
    tools = []
    for name in tool_names:
        if name in registry:
            tools.append(registry[name])
    return tools
