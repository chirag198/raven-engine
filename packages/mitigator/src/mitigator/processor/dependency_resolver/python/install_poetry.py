import shutil
import subprocess
from pathlib import Path


def install_poetry_packages(output_project_path: str) -> str:
    """Install Poetry packages for the given Python project."""
    project_path = Path(output_project_path)
    pyproject_file = project_path / "pyproject.toml"

    if not pyproject_file.exists():
        return f"No pyproject.toml found at {pyproject_file}"

    poetry_executable = shutil.which("poetry")
    if not poetry_executable:
        return "Poetry executable not found in PATH"

    try:
        result = subprocess.run(
            [poetry_executable, "install"],
            cwd=str(project_path),
            capture_output=True,
            text=True,
            check=False,
        )

        if result.returncode == 0:
            return f"Successfully installed Poetry dependencies from {pyproject_file}"
        else:
            return f"Failed to install Poetry dependencies. Exit code: {result.returncode}\n{result.stderr}"

    except Exception as e:
        return f"Error installing Poetry dependencies: {e}"
