"""Custom exceptions for the vulnerability mitigation assistant."""


class MitigationError(Exception):
    """Base exception for mitigation-related errors."""

    pass


class ConfigurationError(MitigationError):
    """Raised when there are configuration-related errors."""

    pass


class AzureOpenAIConfigurationError(ConfigurationError):
    """Raised when Azure OpenAI configuration is missing or invalid."""

    def __init__(self, missing_field: str):
        self.missing_field = missing_field
        super().__init__(
            f"'{missing_field}' is required when genai_type is set to 'azure'. "
            f"Please set the {missing_field.upper()} environment variable."
        )


class OpenAIConfigurationError(ConfigurationError):
    """Raised when OpenAI configuration is missing or invalid."""

    def __init__(self, missing_field: str):
        self.missing_field = missing_field
        super().__init__(
            f"'{missing_field}' is required when genai_type is set to 'openai'. "
            f"Please set the {missing_field.upper()} environment variable."
        )


class InputPathError(ConfigurationError):
    """Raised when the mitigation input path does not exist or is invalid."""

    def __init__(self, path: str):
        self.path = path
        super().__init__(
            f"Mitigation input path '{path}' does not exist. "
            f"Please ensure the path is correct and the directory exists."
        )
