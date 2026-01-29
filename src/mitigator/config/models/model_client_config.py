"""Model client settings."""

import logging
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from src.mitigator.config.errors import (
    AzureOpenAIConfigurationError,
    OpenAIConfigurationError,
)
from src.mitigator.config.models.azure_openai_config import AzureOpenAIConfig
from src.mitigator.config.models.openai_config import OpenAIConfig


class LanguageModelConfig(BaseModel):
    """Model client settings."""

    # API configuration
    genai_type: Literal["azure", "openai"] = Field(default="azure")

    # Azure OpenAI settings
    azure_openai: AzureOpenAIConfig = Field(default_factory=AzureOpenAIConfig)

    # OpenAI settings
    openai: OpenAIConfig = Field(default_factory=OpenAIConfig)

    @model_validator(mode="after")
    def validate_provider_configuration(self):
        """Validate configuration based on selected genai_type."""
        logger = logging.getLogger(__name__)
        if self.genai_type == "azure":
            # Validate Azure OpenAI configuration
            required_checks = [
                (
                    "api_base",
                    self.azure_openai.api_base,
                    "https://your-azure-endpoint.openai.azure.com",
                ),
                ("api_version", self.azure_openai.api_version, "your-api-version-here"),
                ("api_key", self.azure_openai.api_key, "your-azure-api-key-here"),
                (
                    "deployment_name",
                    self.azure_openai.deployment_name,
                    "your-deployment-name",
                ),
            ]
            for field_name, field_value, default_placeholder in required_checks:
                if not field_value:
                    logger.warning(
                        "Azure OpenAI config missing '%s'; skipping strict validation.",
                        field_name,
                    )
                    return self
                if field_value == default_placeholder:
                    raise AzureOpenAIConfigurationError(field_name)

        elif self.genai_type == "openai":
            # Validate OpenAI configuration
            required_checks = [
                ("api_key", self.openai.api_key, "sk-proj-example123456789"),
                ("model_name", self.openai.model_name, "gpt-4o"),
            ]
            for field_name, field_value, default_placeholder in required_checks:
                if not field_value:
                    logger.warning(
                        "OpenAI config missing '%s'; skipping strict validation.",
                        field_name,
                    )
                    return self
                if field_value == default_placeholder:
                    raise OpenAIConfigurationError(field_name)

        return self
