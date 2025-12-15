"""Factory for getting agent prompts with optional Jinja2 template rendering."""

from jinja2 import Template

from src.common.logger import get_logger

logger = get_logger(__name__)


def get_system_prompt(
    system_prompt: str,
    placeholders: dict[str, str] | None = None,
) -> str:
    """Get system prompt with optional Jinja2 template rendering.

    Args:
        system_prompt: The system-level instructions for the agent using Jinja2 syntax.
        placeholders: Optional dict of {placeholder: value} for Jinja2 template rendering.

    Returns:
        Rendered system prompt string.
    """
    if placeholders:
        return Template(system_prompt).render(**placeholders)
    return system_prompt


def get_user_prompt(
    user_prompt: str,
    placeholders: dict[str, str] | None = None,
) -> str:
    """Get user prompt with optional Jinja2 template rendering.

    Args:
        user_prompt: The user prompt template using Jinja2 syntax.
        placeholders: Optional dict of {placeholder: value} for Jinja2 template rendering.

    Returns:
        Rendered user prompt string.
    """
    if placeholders:
        return Template(user_prompt).render(**placeholders)
    return user_prompt
