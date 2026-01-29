"""OpenAI configuration model."""

from pydantic import BaseModel, Field


class OpenAIConfig(BaseModel):
    """OpenAI specific configuration settings."""

    api_key: str = Field(
        default="sk-proj-example123456789",
        description="OpenAI API key",
    )
    model_name: str = Field(
        default="gpt-4o",
        description="OpenAI model name",
    )
