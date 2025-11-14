import shutil
import subprocess
from pathlib import Path


def install_uv_packages(output_project_path: str) -> str:
    """Install uv packages for the given Python project."""
    project_path = Path(output_project_path)
    pyproject_file = project_path / "pyproject.toml"

    if not pyproject_file.exists():
        return f"No pyproject.toml found at {pyproject_file}"

    uv_executable = shutil.which("uv")
    if not uv_executable:
        return "uv executable not found in PATH"

    try:
        result = subprocess.run(
            [uv_executable, "sync"],
            cwd=str(project_path),
            capture_output=True,
            text=True,
            check=False,
        )

        if result.returncode == 0:
            return f"Successfully installed uv dependencies from {pyproject_file}"
        else:
            return f"Failed to install uv dependencies. Exit code: {result.returncode}\n{result.stderr}"

    except Exception as e:
        return f"Error installing uv dependencies: {e}"
