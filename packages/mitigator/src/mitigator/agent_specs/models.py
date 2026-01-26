"""Data models for agent specifications."""

from dataclasses import dataclass, field

from langchain_core.tools import BaseTool


@dataclass(frozen=True)
class RawAgentSpec:
    """Raw agent specification validated by JSON Schema at load time."""

    name: str
    system_prompt: str
    user_prompt: str | None = None
    whitelisted_tools: list[str] = field(default_factory=list)
    whitelisted_mcp_servers: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class AgentSpec:
    """Complete agent specification with system prompt, user prompt, and tools."""

    system_prompt: str
    user_prompt: str | None
    tools: list[BaseTool]


# Type aliases for organizational structures
LanguageSpecs = dict[str, RawAgentSpec]  # agent_name -> RawAgentSpec
SpecRegistry = dict[str, LanguageSpecs]  # language_name -> LanguageSpecs
