"""YAML file loading and validation utilities."""

from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import ValidationError, validate
from yaml import YAMLError, safe_load

from src.common.logger import get_logger

logger = get_logger(__name__)

# Path to the agent spec schema file
SCHEMA_PATH = Path(__file__).parent / "schema.yaml"


@lru_cache(maxsize=1)
def _load_schema() -> dict[str, Any]:
    """Load and cache the JSON schema for agent spec validation.

    Returns:
        The loaded schema dictionary.
    """
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        return safe_load(f)  # type: ignore[return-value]


def load_yaml_file(file_path: Path) -> dict[str, Any] | None:
    """Load and validate a single YAML agent spec file against schema.

    Args:
        file_path: Path to the YAML file.

    Returns:
        Parsed agent spec configuration, or None if loading/validation fails.
    """
    try:
        with open(file_path, encoding="utf-8") as f:
            data = safe_load(f)

        if not isinstance(data, dict):
            logger.error(
                f"Invalid YAML structure in {file_path}: Expected dict, got {type(data)}"
            )
            return None

        # Validate against schema
        schema = _load_schema()
        validate(instance=data, schema=schema)

        return data  # type: ignore[return-value]

    except (YAMLError, OSError, ValidationError) as e:
        error_type = type(e).__name__
        message = e.message if isinstance(e, ValidationError) else str(e)
        logger.error(f"{error_type} loading {file_path}: {message}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error loading {file_path}: {e}", exc_info=True)
        return None
