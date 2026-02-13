"""Factory for creating language model clients.

Supports OLLAMA, OpenAI, and Azure OpenAI through a configurable provider registry.
Use LLM_PROVIDER environment variable to select the provider.
"""

from typing import Any, Callable

from langchain_openai import AzureChatOpenAI, ChatOpenAI

from settings import Settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _get_ollama_client() -> Any | None:
    """Create OLLAMA chat model client.

    Returns:
        ChatOllama client if connection successful, None otherwise.
    """
    try:
        from langchain_ollama import ChatOllama
    except ImportError:
        # Fall back to langchain_community if langchain_ollama not available
        try:
            from langchain_community.chat_models import ChatOllama
        except ImportError:
            logger.error(
                "OLLAMA support requires: pip install langchain-ollama or langchain-community"
            )
            return None

    config = Settings()
    try:
        logger.info(f"Initializing OLLAMA with model: {config.llm.model}")
        logger.info(f"  Endpoint: {config.llm.ollama_endpoint}")

        return ChatOllama(
            model=config.llm.model,
            base_url=config.llm.ollama_endpoint,
            temperature=0,
        )
    except Exception as e:
        logger.error(f"Failed to initialize OLLAMA: {e}")
        return None


def _get_openai_client() -> Any | None:
    """Create OpenAI chat model client.

    Returns:
        ChatOpenAI client if API key configured, None otherwise.
    """
    config = Settings()

    if not config.llm.openai_api_key:
        logger.debug("OpenAI API key not configured")
        return None

    try:
        logger.info(f"Initializing OpenAI with model: {config.llm.model}")
        return ChatOpenAI(
            api_key=config.llm.openai_api_key,
            model=config.llm.model,
            temperature=0,
        )
    except Exception as e:
        logger.error(f"Failed to initialize OpenAI: {e}")
        return None


def _get_azure_openai_client() -> Any | None:
    """Create Azure OpenAI chat model client.

    Returns:
        AzureChatOpenAI client if credentials configured, None otherwise.
    """
    config = Settings()

    if not config.llm.azure_openai_api_key or not config.llm.azure_openai_endpoint:
        logger.debug("Azure OpenAI credentials not configured")
        return None

    try:
        logger.info(f"Initializing Azure OpenAI with model: {config.llm.model}")
        return AzureChatOpenAI(
            api_key=config.llm.azure_openai_api_key,
            api_version="2024-02-15-preview",
            azure_endpoint=config.llm.azure_openai_endpoint,
            model=config.llm.model,
        )
    except Exception as e:
        logger.error(f"Failed to initialize Azure OpenAI: {e}")
        return None


def _get_dial_client() -> Any | None:
    """Create EPAM DIAL chat model client.

    DIAL uses the Azure OpenAI API format but connects to EPAM's AI proxy endpoint.

    Returns:
        AzureChatOpenAI client configured for DIAL if credentials provided, None otherwise.
    """
    config = Settings()

    if not config.llm.dial_api_key or not config.llm.dial_deployment:
        logger.debug("EPAM DIAL credentials not configured")
        return None

    try:
        logger.info(f"Initializing EPAM DIAL with deployment: {config.llm.dial_deployment}")
        logger.info(f"  Endpoint: {config.llm.dial_endpoint}")
        logger.info(f"  API Version: {config.llm.dial_api_version}")

        # DIAL uses Azure OpenAI client but with EPAM's endpoint
        return AzureChatOpenAI(
            api_key=config.llm.dial_api_key,
            api_version=config.llm.dial_api_version,
            azure_endpoint=config.llm.dial_endpoint,
            azure_deployment=config.llm.dial_deployment,
            temperature=0,
        )
    except Exception as e:
        logger.error(f"Failed to initialize EPAM DIAL: {e}")
        return None


# Provider registry: maps provider names to factory functions
PROVIDER_REGISTRY: dict[str, Callable[[], Any | None]] = {
    "ollama": _get_ollama_client,
    "openai": _get_openai_client,
    "azure": _get_azure_openai_client,
    "dial": _get_dial_client,
}

# Default priority order for "auto" mode
AUTO_PROVIDER_ORDER = ["ollama", "dial", "azure", "openai"]


class NoOpAgent:
    """Fallback agent used when no LLM is configured."""

    def __init__(self, name: str) -> None:
        self.name = name

    def invoke(self, *_args: Any, **_kwargs: Any) -> dict[str, Any]:
        return {
            "status": "skipped",
            "agent": self.name,
            "message": "LLM not configured; AI step skipped.",
        }


def create_noop_agent(name: str) -> NoOpAgent:
    """Create a no-op agent placeholder when LLM is unavailable."""
    return NoOpAgent(name)


def get_language_model_client() -> Any | None:
    """Create and return a language model client based on configured provider.

    Uses LLM_PROVIDER setting to select which provider to use:
    - "ollama": OLLAMA only (local)
    - "openai": OpenAI only (cloud)
    - "azure": Azure OpenAI only (cloud)
    - "auto": tries ollama → azure → openai (default)

    Returns:
        Configured LLM client (ChatOllama, ChatOpenAI, or AzureChatOpenAI).
        Returns None if no provider is available or configured.

    Example:
        model = get_language_model_client()
        response = model.invoke("What is 2+2?")
    """
    config = Settings()
    provider = config.llm.provider.lower()

    logger.info(f"LLM Provider setting: {provider}")

    if provider == "auto":
        # Try each provider in priority order
        logger.info(f"Attempting auto-detection with providers: {AUTO_PROVIDER_ORDER}")
        for prov_name in AUTO_PROVIDER_ORDER:
            logger.debug(f"  Trying {prov_name}...")
            client = PROVIDER_REGISTRY[prov_name]()
            if client is not None:
                logger.info(f"✅ Successfully initialized {prov_name}")
                return client
        logger.warning("No LLM provider could be initialized in auto mode")
        return None

    elif provider in PROVIDER_REGISTRY:
        # Use specified provider
        logger.info(f"Using explicitly configured provider: {provider}")
        client = PROVIDER_REGISTRY[provider]()
        if client is not None:
            logger.info(f"✅ Successfully initialized {provider}")
            return client
        logger.error(f"Failed to initialize configured provider: {provider}")
        return None

    else:
        # Invalid provider
        logger.error(f"Unknown LLM provider: {provider}")
        logger.error(f"Valid options: auto, {', '.join(PROVIDER_REGISTRY.keys())}")
        return None
