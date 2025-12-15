"""OpenAI client module for RAVEN."""

from functools import lru_cache

from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from src.mitigator.config.load_config import load_config


@lru_cache(maxsize=128)
def create_client() -> ChatOpenAI:
    """Create OpenAI client.

    Returns:
        ChatOpenAI: Configured OpenAI client for LangChain.
    """
    config = load_config()
    openai_config = config.models.openai

    return ChatOpenAI(
        model=openai_config.model_name,
        api_key=SecretStr(openai_config.api_key),
    )


def clear_cache() -> None:
    """Clear the client cache. Useful for testing or when model configuration changes."""
    create_client.cache_clear()
