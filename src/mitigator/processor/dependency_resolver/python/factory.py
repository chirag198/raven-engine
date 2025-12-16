from pathlib import Path

from src.mitigator.processor.dependency_resolver.python.install_pip import (
    install_pip_packages,
)
from src.mitigator.processor.dependency_resolver.python.install_poetry import (
    install_poetry_packages,
)
from src.mitigator.processor.dependency_resolver.python.install_uv import (
    install_uv_packages,
)


def install_python_dependencies(output_project_path: str) -> str:
    """Examine and install dependencies for a Python project based on available files."""
    project_path = Path(output_project_path)

    if not project_path.exists():
        return f"Project path does not exist: {output_project_path}"

    # Check for pyproject.toml first (uv and poetry both use it)
    pyproject_file = project_path / "pyproject.toml"
    if pyproject_file.exists():
        # Try uv first (modern tool)
        result = install_uv_packages(output_project_path)
        if "Successfully installed" in result:
            return result

        # Fall back to poetry if uv fails or not available
        result = install_poetry_packages(output_project_path)
        if "Successfully installed" in result or "not found in PATH" not in result:
            return result

    # Fall back to requirements.txt
    requirements_file = project_path / "requirements.txt"
    if requirements_file.exists():
        return install_pip_packages(output_project_path)

    return f"No dependency files found in {output_project_path}"
