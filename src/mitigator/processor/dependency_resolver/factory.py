from src.mitigator.enums import SupportedLanguages
from src.mitigator.processor.dependency_resolver.python.factory import (
    install_python_dependencies,
)


def install_dependencies(language: SupportedLanguages, output_project_path: str) -> str:
    """Install dependencies for the project based on the language."""
    match language:
        case SupportedLanguages.PYTHON:
            return install_python_dependencies(output_project_path)
        case _:
            return f"Unsupported language: {language}"
