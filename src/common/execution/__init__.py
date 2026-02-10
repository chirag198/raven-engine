"""Execution agent for running remediation commands on target containers."""

import os

from src.common.execution.agent import ExecutionAgent, ExecutionResult
from src.common.execution.safety import is_command_allowed

__all__ = [
    "ExecutionAgent",
    "ExecutionResult",
    "is_command_allowed",
    "get_execution_agent",
]

_agent: ExecutionAgent | None = None

# Map user-facing target names to actual container names
TARGET_NAME_MAP = {
    "target-machine": "raven-target",
    "target": "raven-target",
    "raven-target": "raven-target",
}


def _resolve_container_name(target_name: str | None) -> str:
    """Resolve user-facing target name to actual Docker container name.
    
    Args:
        target_name: Target name from API (e.g., "target-machine", "target")
        
    Returns:
        Actual container name (e.g., "raven-target")
    """
    if not target_name:
        return os.getenv("TARGET_CONTAINER_NAME", "raven-target")
    return TARGET_NAME_MAP.get(target_name.lower(), target_name)


def get_execution_agent(container_name: str | None = None) -> ExecutionAgent:
    """Return an execution agent instance.
    
    Creates a new agent if container_name is specified, otherwise returns singleton.
    This ensures we can target different containers while maintaining a default singleton.
    
    Args:
        container_name: User-facing target name or actual container name
        
    Returns:
        ExecutionAgent configured with resolved container name
    """
    # If container_name is specified, create a new agent (don't use singleton)
    if container_name:
        resolved_name = _resolve_container_name(container_name)
        return ExecutionAgent(container_name=resolved_name)
    
    # Otherwise use singleton for the default container
    global _agent
    if _agent is None:
        resolved_name = _resolve_container_name(None)
        _agent = ExecutionAgent(container_name=resolved_name)
    return _agent
