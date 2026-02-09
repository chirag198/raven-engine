"""Test generator agent for creating targeted test cases."""

from langchain.agents import create_agent
from src.common.model_client.factory import create_noop_agent, get_language_model_client
from src.mitigator.agent_specs import get_agent_specification
from src.mitigator.agents.enums import AgentName
from src.mitigator.enums import SupportedLanguages


def create_test_generator(
    language: SupportedLanguages = SupportedLanguages.PYTHON,
    placeholders: dict[str, str] | None = None,
) -> object:
    """
    Create a test generator agent for creating pytest test cases.

    Args:
        language: Programming language for agent specifications (default: Python)
        placeholders: Optional Jinja2 template placeholders for prompts

    Returns:
        Configured LangChain agent
    """
    # Get agent specification from registry
    agent_spec = get_agent_specification(
        framework=str(language),
        agent_name=str(AgentName.TEST_GENERATOR),
        placeholders=placeholders,
    )

    # Get model from factory
    model = get_language_model_client()
    if model is None:
        return create_noop_agent(str(AgentName.TEST_GENERATOR))

    # Create agent with spec's system prompt and tools
    agent = create_agent(
        model=model,
        tools=agent_spec.tools,
        system_prompt=agent_spec.system_prompt,
        name=str(AgentName.TEST_GENERATOR),
    )

    return agent
