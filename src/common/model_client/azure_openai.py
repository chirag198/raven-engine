"""Azure OpenAI client module for RAVEN."""

from functools import lru_cache

from langchain_openai import AzureChatOpenAI
from pydantic import SecretStr

from src.mitigator.config.load_config import load_config


@lru_cache(maxsize=128)
def create_client() -> AzureChatOpenAI:
    """Create Azure OpenAI client.

    Returns:
        AzureChatOpenAI: Configured Azure OpenAI client for LangChain.
    """
    config = load_config()
    azure_config = config.models.azure_openai

    return AzureChatOpenAI(
        azure_deployment=azure_config.deployment_name,
        azure_endpoint=azure_config.api_base,
        api_version=azure_config.api_version,
        api_key=SecretStr(azure_config.api_key),
    )


def clear_cache() -> None:
    """Clear the client cache. Useful for testing or when model configuration changes."""
    create_client.cache_clear()
