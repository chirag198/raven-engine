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
