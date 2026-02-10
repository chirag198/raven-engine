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


def get_execution_agent(container_name: str | None = None) -> ExecutionAgent:
    """Return the shared execution agent instance (singleton)."""
    global _agent
    if _agent is None:
        name = container_name or os.getenv("TARGET_CONTAINER_NAME", "raven-target")
        _agent = ExecutionAgent(container_name=name)
    return _agent
