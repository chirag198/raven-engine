from enum import Enum


class SupportedLanguages(str, Enum):
    """Available languages for vulnerability mitigation."""

    def __str__(self):
        return self.value

    # Supported Languages
    PYTHON = "python"
