"""Agent specifications module for loading and managing agent configurations."""

from src.mitigator.agent_specs.models import AgentSpec, RawAgentSpec
from src.mitigator.agent_specs.prompt_factory import get_system_prompt, get_user_prompt
from src.mitigator.agent_specs.registry import (
    AGENT_SPECS,
    get_agent_specification,
    load_agent_specs,
)

__all__ = [
    "AGENT_SPECS",
    "AgentSpec",
    "RawAgentSpec",
    "get_agent_specification",
    "get_system_prompt",
    "get_user_prompt",
    "load_agent_specs",
]
