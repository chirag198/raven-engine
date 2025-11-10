"""Azure OpenAI configuration model."""

from pydantic import BaseModel, Field


class AzureOpenAIConfig(BaseModel):
    """Azure OpenAI specific configuration settings."""

    api_base: str = Field(
        default="https://your-azure-endpoint.openai.azure.com",
        description="Azure OpenAI endpoint URL",
    )
    api_version: str = Field(
        default="2024-08-01-preview",
        description="Azure OpenAI API version",
    )
    api_key: str = Field(
        default="your-azure-api-key-here",
        description="Azure OpenAI API key",
    )
    deployment_name: str = Field(
        default="your-deployment-name",
        description="Azure deployment name",
    )
