"""Configuration loading utilities."""

import os
from functools import lru_cache
from pathlib import Path
from string import Template
from typing import Any

import yaml
from dotenv import load_dotenv

from settings import Settings

from src.mitigator.config.models.mitigation_config import MitigationConfig
from src.utils.logger import get_logger

logger = get_logger(__name__)


def _get_config_path() -> Path:
    """Get the path to the configuration file.

    Returns
    -------
    Path
        The path to the settings.yaml configuration file.

    Raises
    ------
    FileNotFoundError
        If the configuration file is not found at the expected location.
    """
    config_path = Path(__file__).parent.parent / "settings.yaml"
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found at {config_path}")
    return config_path


def _parse_yaml(contents: str) -> dict[str, Any]:
    """Parse YAML content and return data.

    Parameters
    ----------
    contents : str
        The YAML content as a string.

    Returns
    -------
    dict[str, Any]
        The parsed YAML data as a dictionary.

    Raises
    ------
    yaml.YAMLError
        If YAML parsing fails due to invalid syntax.
    """
    return yaml.load(contents, Loader=yaml.FullLoader)


def _load_env(config_path: Path) -> None:
    """Load environment variables from .env file.

    Parameters
    ----------
    config_path : Path
        The path to the configuration file, used to locate the .env file.

    Returns
    -------
    None

    Raises
    ------
    FileNotFoundError
        If the .env file is not found at the expected location.
    """
    root_env_file = config_path.parents[2] / ".env"

    if root_env_file.exists():
        load_dotenv(root_env_file)
        logger.info(
            "Successfully loaded environment variables from %s", root_env_file
        )
    else:
        logger.warning("Central .env file not found at %s", root_env_file)


def _parse_env(text: str) -> str:
    """Parse environment variables in the configuration text.

    Parameters
    ----------
    text : str
        The configuration text.

    Returns
    -------
    str
        The configuration text with environment variables parsed.

    Raises
    ------
    KeyError
        If an environment variable is not found.
    """
    return Template(text).safe_substitute(os.environ)


@lru_cache(maxsize=1)
def load_config() -> MitigationConfig:
    """Load and parse the application configuration.

    Returns
    -------
    MitigationConfig
        Parsed configuration as a Pydantic model instance.

    Raises
    ------
    FileNotFoundError
        If settings.yaml or .env file is not found.
    KeyError
        If required environment variables are missing.
    yaml.YAMLError
        If YAML parsing fails.
    ValidationError
        If configuration validation fails.
    """
    config_path = _get_config_path()
    config_text = config_path.read_text(encoding="utf-8")
    _load_env(config_path)
    config_text = _parse_env(config_text)
    config_data = _parse_yaml(config_text)
    _apply_defaults(config_data)
    return MitigationConfig(**config_data)


def _apply_defaults(config_data: dict[str, Any]) -> None:
    """Apply defaults when environment placeholders are unresolved.

    This prevents placeholder strings (e.g., ${VAR}) from causing validation
    errors when .env is missing. Defaults are intentionally minimal and meant
    for local/dev execution only.
    """

    def _is_placeholder(value: Any) -> bool:
        if value is None:
            return True
        if isinstance(value, str):
            return value == "" or "${" in value
        return False

    settings = Settings()

    models = config_data.get("models", {})
    if _is_placeholder(models.get("genai_type")):
        models["genai_type"] = "openai"

    openai = models.get("openai", {})
    if _is_placeholder(openai.get("model_name")):
        openai["model_name"] = "gpt-4o"
    if _is_placeholder(openai.get("api_key")):
        openai["api_key"] = settings.llm.openai_api_key or ""

    azure = models.get("azure_openai", {})
    if _is_placeholder(azure.get("api_base")):
        azure["api_base"] = settings.llm.azure_openai_endpoint or ""
    if _is_placeholder(azure.get("api_version")):
        azure["api_version"] = ""
    if _is_placeholder(azure.get("api_key")):
        azure["api_key"] = settings.llm.azure_openai_api_key or ""
    if _is_placeholder(azure.get("deployment_name")):
        azure["deployment_name"] = ""

    config_data["models"] = models

    if _is_placeholder(config_data.get("source_language")):
        config_data["source_language"] = "python"
    if _is_placeholder(config_data.get("mitigation_input_path")):
        config_data["mitigation_input_path"] = "input/vulnerable_project"
    if _is_placeholder(config_data.get("sarif_report_path")):
        config_data["sarif_report_path"] = "input/vulnerabilities_report.sarif"
    if _is_placeholder(config_data.get("mitigation_output_path")):
        config_data["mitigation_output_path"] = "output"
    if _is_placeholder(config_data.get("log_level")):
        config_data["log_level"] = settings.logging.level
