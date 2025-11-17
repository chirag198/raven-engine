"""
File Operations Tools

Tools for reading files and analyzing folder structures.
"""

import json
from pathlib import Path
from typing import Annotated

from pydantic import Field

from src.mitigator.tools.core.context import ToolContext
from src.mitigator.tools.core.registry import tool


@tool
def get_folder_structure() -> str:
    """Get the copied project folder structure as a markdown-formatted directory tree."""
    input_path = Path(ToolContext.get_required("copied_project_path"))
    structure_lines = []
    python_cache: dict[Path, bool] = {}

    def has_python_files(path: Path) -> bool:
        """Return True if the path contains at least one Python source file."""
        if path in python_cache:
            return python_cache[path]

        if path.is_file():
            result = path.suffix == ".py"
        else:
            result = any(has_python_files(child) for child in path.iterdir())

        python_cache[path] = result
        return result

    def add_directory_tree(path: Path, prefix: str = "") -> None:
        """Recursively build directory tree."""
        directories = [p for p in path.iterdir() if p.is_dir() and has_python_files(p)]
        files = [p for p in path.iterdir() if p.is_file() and p.suffix == ".py"]

        entries = sorted(directories, key=lambda x: x.name.lower()) + sorted(
            files, key=lambda x: x.name.lower()
        )

        for index, item in enumerate(entries):
            is_last = index == len(entries) - 1
            connector = "└── " if is_last else "├── "
            structure_lines.append(f"{prefix}{connector}{item.name}")

            if item.is_dir():
                next_prefix = prefix + ("    " if is_last else "│   ")
                add_directory_tree(item, next_prefix)

    add_directory_tree(input_path)
    return "\n".join(structure_lines)


@tool
def read_input_file(
    relative_path: Annotated[
        str,
        Field(
            description="Path relative to the input folder, e.g. 'book_rental/main.py'"
        ),
    ],
) -> str:
    """Read a file from the input folder and return its content with metadata."""
    try:
        input_path = Path(ToolContext.get_required("copied_project_path"))
        file_path = input_path / relative_path

        if not file_path.exists():
            return json.dumps(
                {
                    "status": "error",
                    "message": f"File not found: {relative_path}",
                    "file_path": str(file_path),
                    "content": None,
                }
            )

        if not file_path.is_file():
            return json.dumps(
                {
                    "status": "error",
                    "message": f"Path is not a file: {relative_path}",
                    "file_path": str(file_path),
                    "content": None,
                }
            )

        # Read file content
        try:
            with open(file_path, encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            # Try reading as binary and decode
            with open(file_path, "rb") as f:
                raw_content = f.read()
            content = raw_content.decode("utf-8", errors="replace")

        return json.dumps(
            {
                "status": "success",
                "message": f"Successfully read file: {relative_path}",
                "file_path": str(file_path),
                "content": content,
                "file_extension": file_path.suffix,
                "line_count": len(content.splitlines()) if content else 0,
            }
        )

    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error reading file {relative_path}: {e}",
                "file_path": str(
                    Path(ToolContext.get_required("copied_project_path"))
                    / relative_path
                ),
                "content": None,
            }
        )


@tool
def write_input_file(
    relative_path: Annotated[
        str,
        Field(
            description=(
                "Path relative to the copied project root, e.g. 'app/views.py'"
            )
        ),
    ],
    content: Annotated[
        str, Field(description="Full file content to write to the given path")
    ],
) -> str:
    """Write content to a file within the copied project directory."""
    try:
        project_root = Path(ToolContext.get_required("copied_project_path")).resolve()
        relative_path_obj = Path(relative_path)

        if relative_path_obj.is_absolute():
            return json.dumps(
                {
                    "status": "error",
                    "message": "Relative path must not be absolute",
                    "file_path": str(relative_path_obj),
                    "written": False,
                }
            )

        target_path = (project_root / relative_path_obj).resolve()

        try:
            target_path.relative_to(project_root)
        except ValueError:
            return json.dumps(
                {
                    "status": "error",
                    "message": "Target path escapes the copied project directory",
                    "file_path": str(target_path),
                    "written": False,
                }
            )

        target_path.parent.mkdir(parents=True, exist_ok=True)

        with open(target_path, "w", encoding="utf-8") as f:
            f.write(content)

        return json.dumps(
            {
                "status": "success",
                "message": f"Successfully wrote file: {relative_path}",
                "file_path": str(target_path),
                "written": True,
                "file_size": target_path.stat().st_size,
                "line_count": len(content.splitlines()),
            }
        )

    except Exception as e:
        fallback_path = (
            Path(ToolContext.get_required("copied_project_path")) / relative_path
        )
        return json.dumps(
            {
                "status": "error",
                "message": f"Error writing file {relative_path}: {e}",
                "file_path": str(fallback_path),
                "written": False,
            }
        )
