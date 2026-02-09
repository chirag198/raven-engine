"""Project configuration for vulnerability mitigation assistant."""

import logging
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

from src.mitigator.config.errors import InputPathError
from src.mitigator.config.models.model_client_config import LanguageModelConfig
from src.mitigator.enums import SupportedLanguages


class MitigationConfig(BaseModel):
    """Project configuration for vulnerability mitigation assistant."""

    # Settings instance - can be shared across instances or customized per project
    models: LanguageModelConfig = Field(
        default_factory=LanguageModelConfig,
        description="Application settings for environment-configurable values",
    )

    # Project-specific configuration
    source_language: SupportedLanguages = Field(
        default=SupportedLanguages.PYTHON,
        description="The source language of the code project",
    )

    mitigation_input_path: str = Field(
        default="input/vulnerable_project",
        description="Path to the source code directory for vulnerability mitigation",
    )

    sarif_report_path: str = Field(
        default="input/vulnerabilities_report.sarif",
        description="Path to the SARIF vulnerability report file",
    )

    mitigation_output_path: str = Field(
        default="output",
        description="Path to the output directory for generated files",
    )

    # Logging settings
    log_level: str = Field(
        default="INFO", description="Logging level for the application"
    )

    def get_absolute_input_path(self) -> str:
        """Get absolute path for input directory as POSIX string."""
        return Path(self.mitigation_input_path).resolve().as_posix()

    def get_absolute_output_path(self) -> str:
        """Get absolute path for output directory as POSIX string."""
        return Path(self.mitigation_output_path).resolve().as_posix()

    def get_absolute_sarif_path(self) -> str:
        """Get absolute path for SARIF report as POSIX string."""
        return Path(self.sarif_report_path).resolve().as_posix()

    @model_validator(mode="after")
    def validate_input_path_exists(self):
        """Validate that the mitigation input path exists."""
        logger = logging.getLogger(__name__)
        input_path = Path(self.mitigation_input_path)

        # If it's not absolute, resolve it relative to current working directory
        if not input_path.is_absolute():
            input_path = input_path.resolve()

        if not input_path.exists():
            logger.warning(
                "Mitigation input path '%s' does not exist; skipping validation.",
                input_path,
            )
            return self

        if not input_path.is_dir():
            logger.warning(
                "Mitigation input path '%s' is not a directory; skipping validation.",
                input_path,
            )
            return self

        return self
