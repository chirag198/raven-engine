"""Factory module for creating RAVEN language model clients."""

from langchain_openai import AzureChatOpenAI, ChatOpenAI

from src.common.model_client import azure_openai, openai
from src.mitigator.config.load_config import load_config


def get_language_model_client() -> AzureChatOpenAI | ChatOpenAI:
    """Get the appropriate AI client based on configuration.

    Returns:
        Union[AzureChatOpenAI, ChatOpenAI]:
        Configured AI client based on provider.

    Raises:
        ValueError: If the genai_type is not supported.
    """
    config = load_config()

    match config.models.genai_type:
        case "azure":
            return azure_openai.create_client()
        case "openai":
            return openai.create_client()
        case _:
            raise ValueError(
                f"Unsupported GENAI_TYPE: {config.models.genai_type}. "
                "Supported values are: 'azure', 'openai'"
            )


def clear_all_caches() -> None:
    """Clear all client caches. Useful for testing or when model configuration changes."""
    azure_openai.clear_cache()
    openai.clear_cache()
