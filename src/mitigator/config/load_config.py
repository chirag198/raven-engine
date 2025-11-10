"""Configuration loading utilities."""

import os
from functools import lru_cache
from pathlib import Path
from string import Template
from typing import Any

import yaml
from dotenv import load_dotenv

from src.common.logger import get_logger
from src.mitigator.config.models.mitigation_config import MitigationConfig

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
    env_file = config_path.parent / ".env"

    if env_file.exists():
        load_dotenv(env_file)
        logger.info(f"Successfully loaded environment variables from {env_file}")
    else:
        logger.warning(f".env file not found at {env_file}")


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
    return MitigationConfig(**config_data)
