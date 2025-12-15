import subprocess
import sys
from pathlib import Path


def install_pip_packages(output_project_path: str) -> str:
    """Install pip packages for the given Python project."""
    project_path = Path(output_project_path)
    requirements_file = project_path / "requirements.txt"

    if not requirements_file.exists():
        return f"No requirements.txt found at {requirements_file}"

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", str(requirements_file)],
            cwd=str(project_path),
            capture_output=True,
            text=True,
            check=False,
        )

        if result.returncode == 0:
            return f"Successfully installed dependencies from {requirements_file}"
        else:
            return f"Failed to install dependencies. Exit code: {result.returncode}\n{result.stderr}"

    except Exception as e:
        return f"Error installing dependencies: {e}"
