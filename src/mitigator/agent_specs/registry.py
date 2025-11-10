"""Dynamic agent spec registry for loading framework-specific YAML configurations.

Automatically discovers and loads agent specification files from framework directories,
organizing them into a typed registry structure.
"""

from functools import lru_cache
from pathlib import Path

from src.common.logger import get_logger
from src.mitigator.agent_specs.load_yaml import load_yaml_file
from src.mitigator.agent_specs.models import (
    AgentSpec,
    LanguageSpecs,
    RawAgentSpec,
    SpecRegistry,
)
from src.mitigator.agent_specs.prompt_factory import get_system_prompt, get_user_prompt
from src.mitigator.enums import SupportedLanguages
from src.mitigator.tools.core import get_tools

logger = get_logger(__name__)

# Module-level registry (loaded on import)
AGENT_SPECS: SpecRegistry

# Path to the agent specs directory (same directory as this module)
AGENT_SPECS_DIR = Path(__file__).parent


@lru_cache(maxsize=1)
def load_agent_specs() -> SpecRegistry:
    """Load YAML agent specification files from framework-specific directories.

    Returns:
        SpecRegistry containing all framework agent specs.
    """
    try:
        registry: SpecRegistry = {}

        # Iterate over all supported languages
        for language in SupportedLanguages:
            language_name = str(language)
            language_dir = AGENT_SPECS_DIR / language_name

            # Check if directory exists for this language
            if not language_dir.exists() or not language_dir.is_dir():
                continue

            # Initialize language entry in registry
            language_specs: LanguageSpecs = {}

            # Load all YAML files in the language directory
            for yaml_file in language_dir.iterdir():
                if not yaml_file.is_file() or yaml_file.suffix != ".yaml":
                    continue

                spec_data = load_yaml_file(yaml_file)

                if spec_data is not None:
                    # Create RawAgentSpec dataclass from dict with unpacking
                    agent_spec = RawAgentSpec(**spec_data)
                    language_specs[agent_spec.name] = agent_spec

            registry[language_name] = language_specs

        # Log summary
        total_specs = sum(len(specs) for specs in registry.values())
        logger.info(
            f"Loaded {total_specs} agent specs across {len(registry)} language(s)"
        )

        return registry

    except Exception as e:
        logger.error(f"Failed to load agent specs: {e}", exc_info=True)
        raise


def get_agent_specification(
    framework: str, agent_name: str, placeholders: dict[str, str] | None = None
) -> AgentSpec:
    """Get agent specification: system prompt, user prompt, and tools.

    Args:
        framework: Framework name (e.g., "python")
        agent_name: Agent name from prompts
        placeholders: Optional placeholder substitutions for prompts

    Returns:
        AgentSpec with processed prompts and tools
    """
    try:
        agent_spec = AGENT_SPECS[framework][agent_name]

        # Get system prompt with optional placeholders
        system_prompt = get_system_prompt(
            system_prompt=agent_spec.system_prompt,
            placeholders=placeholders,
        )

        # Get user prompt with optional placeholders (if present)
        user_prompt = None
        if agent_spec.user_prompt:
            user_prompt = get_user_prompt(
                user_prompt=agent_spec.user_prompt,
                placeholders=placeholders,
            )

        # Get tool functions from registry by their names
        tools = get_tools(agent_spec.whitelisted_tools)

        return AgentSpec(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            tools=tools,
        )

    except KeyError as e:
        logger.error(
            f"Failed to get agent specification for framework='{framework}', "
            f"agent='{agent_name}': {e}"
        )
        raise


# Load agent specs on module import
AGENT_SPECS: SpecRegistry = load_agent_specs()
