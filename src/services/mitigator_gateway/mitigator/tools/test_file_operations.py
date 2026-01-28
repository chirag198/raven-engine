"""
Test File Management Tools

Tools for creating, managing, and organizing test files in the output folder.
"""

import json
from pathlib import Path
from typing import Annotated

from pydantic import Field

from src.mitigator.tools.core.context import ToolContext
from src.mitigator.tools.core.registry import tool


@tool
def write_test_file(
    test_file_path: Annotated[
        str,
        Field(
            description="Path for the test file relative to tests folder, e.g. 'test_book_rental_api.py'"
        ),
    ],
    content: Annotated[str, Field(description="Content to write to the test file")],
    overwrite: Annotated[
        bool, Field(description="Whether to overwrite existing files")
    ] = False,
) -> str:
    """Write a test file to the copied project's tests folder and return status information."""
    try:
        tests_path = Path(ToolContext.get_required("tests_path"))

        full_path = tests_path / test_file_path

        # Check if file already exists
        if full_path.exists() and not overwrite:
            return json.dumps(
                {
                    "status": "error",
                    "message": f"File already exists: {test_file_path}. Use overwrite=True to replace.",
                    "file_path": str(full_path),
                    "written": False,
                }
            )

        # Create directory structure if needed
        full_path.parent.mkdir(parents=True, exist_ok=True)

        # Write content to file
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)

        return json.dumps(
            {
                "status": "success",
                "message": f"Successfully wrote test file: {test_file_path}",
                "file_path": str(full_path),
                "written": True,
                "file_size": len(content.encode("utf-8")),
                "line_count": len(content.splitlines()),
            }
        )

    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error writing test file {test_file_path}: {e}",
                "file_path": str(
                    Path(ToolContext.get_required("tests_path")) / test_file_path
                ),
                "written": False,
            }
        )


@tool
def list_test_files(
    pattern: Annotated[
        str, Field(description="File pattern to match, e.g. '*.py' or 'test_*.py'")
    ] = "*.py",
) -> str:
    """List test files in the copied project's tests folder matching the given pattern."""
    try:
        tests_path = Path(ToolContext.get_required("tests_path"))

        if not tests_path.exists():
            return json.dumps(
                {
                    "status": "success",
                    "message": "Tests folder does not exist yet",
                    "files": [],
                    "count": 0,
                }
            )

        files = []
        for file_path in tests_path.rglob(pattern):
            if file_path.is_file():
                relative_path = file_path.relative_to(tests_path)
                files.append(str(relative_path))

        return json.dumps(
            {
                "status": "success",
                "message": f"Found {len(files)} files matching pattern '{pattern}'",
                "files": sorted(files),
                "count": len(files),
            }
        )

    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error listing test files: {e}",
                "files": [],
                "count": 0,
            }
        )


@tool
def read_test_file(
    test_file_path: Annotated[
        str, Field(description="Path relative to the tests folder")
    ],
) -> str:
    """Read a test file from the copied project's tests folder and return its content with metadata."""
    try:
        tests_path = Path(ToolContext.get_required("tests_path"))
        file_path = tests_path / test_file_path

        if not file_path.exists():
            return json.dumps(
                {
                    "status": "error",
                    "message": f"Test file not found: {test_file_path}",
                    "file_path": str(file_path),
                    "content": None,
                }
            )

        with open(file_path, encoding="utf-8") as f:
            content = f.read()

        return json.dumps(
            {
                "status": "success",
                "message": f"Successfully read test file: {test_file_path}",
                "file_path": str(file_path),
                "content": content,
                "file_size": file_path.stat().st_size,
                "line_count": len(content.splitlines()),
            }
        )

    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error reading test file {test_file_path}: {e}",
                "file_path": str(
                    Path(ToolContext.get_required("tests_path")) / test_file_path
                ),
                "content": None,
            }
        )


@tool
def delete_test_file(
    test_file_path: Annotated[
        str, Field(description="Path relative to the tests folder")
    ],
) -> str:
    """Delete a test file from the copied project's tests folder and return status information."""
    try:
        tests_path = Path(ToolContext.get_required("tests_path"))
        file_path = tests_path / test_file_path

        if not file_path.exists():
            return json.dumps(
                {
                    "status": "error",
                    "message": f"Test file not found: {test_file_path}",
                    "file_path": str(file_path),
                    "deleted": False,
                }
            )

        file_path.unlink()

        return json.dumps(
            {
                "status": "success",
                "message": f"Successfully deleted test file: {test_file_path}",
                "file_path": str(file_path),
                "deleted": True,
            }
        )

    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error deleting test file {test_file_path}: {e}",
                "file_path": str(
                    Path(ToolContext.get_required("tests_path")) / test_file_path
                ),
                "deleted": False,
            }
        )


@tool
def get_tests_folder_structure() -> str:
    """Get the complete output folder structure as a markdown-formatted directory tree."""
    output_path = Path(ToolContext.get_required("output_path"))

    if not output_path.exists():
        return "❌ Output folder does not exist at: " + str(output_path)

    structure_lines = []

    def add_directory_tree(path: Path, prefix: str = "") -> None:
        """Recursively build directory tree."""
        items = sorted(path.iterdir(), key=lambda x: (x.is_file(), x.name.lower()))

        for i, item in enumerate(items):
            is_last = i == len(items) - 1
            connector = "└── " if is_last else "├── "
            icon = "📄" if item.is_file() else "📁"

            structure_lines.append(f"{prefix}{connector}{icon} {item.name}")

            if item.is_dir():
                next_prefix = prefix + ("    " if is_last else "│   ")
                add_directory_tree(item, next_prefix)

    try:
        add_directory_tree(output_path)
    except Exception as e:
        structure_lines.append(f"❌ Error reading directory: {e}")

    return "\n".join(structure_lines)


@tool
def write_test_generation_report(
    report_content: Annotated[
        str, Field(description="The content of the test generation report")
    ],
) -> str:
    """Write a test generation report to the reports directory and return status."""
    try:
        output_path = Path(ToolContext.get_required("output_path"))
        report_path = output_path / "reports" / "test_generation_report.md"

        # Create directory structure if needed
        report_path.parent.mkdir(parents=True, exist_ok=True)

        # Write report content to file
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_content)

        return json.dumps(
            {
                "status": "success",
                "message": "Successfully wrote test generation report: test_generation_report.md",
                "file_path": str(report_path),
                "written": True,
                "file_size": len(report_content.encode("utf-8")),
                "line_count": len(report_content.splitlines()),
            }
        )

    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error writing test generation report: {e}",
                "file_path": str(
                    Path(ToolContext.get_required("output_path"))
                    / "reports"
                    / "test_generation_report.md"
                ),
                "written": False,
            }
        )


@tool
def write_test_function_mapping(
    mapping_data: Annotated[
        str,
        Field(
            description="JSON string mapping vulnerable functions to their test functions"
        ),
    ],
) -> str:
    """Write a test function mapping report to the reports directory and return status."""
    try:
        # Parse mapping data
        mapping_dict = json.loads(mapping_data)

        output_path = Path(ToolContext.get_required("output_path"))
        report_path = output_path / "reports" / "test_function_mapping.json"

        # Create directory structure if needed
        report_path.parent.mkdir(parents=True, exist_ok=True)

        # Write mapping data to file
        json_content = json.dumps(mapping_dict, indent=2, ensure_ascii=False)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(json_content)

        # Calculate statistics
        total_vulnerable_functions = len(mapping_dict)
        total_test_functions = sum(
            len(test_list) for test_list in mapping_dict.values()
        )

        return json.dumps(
            {
                "status": "success",
                "message": "Successfully wrote test function mapping: test_function_mapping.json",
                "file_path": str(report_path),
                "written": True,
                "total_vulnerable_functions": total_vulnerable_functions,
                "total_test_functions": total_test_functions,
                "file_size": len(json_content.encode("utf-8")),
            }
        )

    except json.JSONDecodeError as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Invalid JSON in mapping data: {e}",
                "file_path": str(
                    Path(ToolContext.get_required("output_path"))
                    / "reports"
                    / "test_function_mapping.json"
                ),
                "written": False,
            }
        )
    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error writing test function mapping: {e}",
                "file_path": str(
                    Path(ToolContext.get_required("output_path"))
                    / "reports"
                    / "test_function_mapping.json"
                ),
                "written": False,
            }
        )


@tool
def write_test_optimizer_report(
    report_content: Annotated[
        str, Field(description="The content of the test optimizer validation report")
    ],
) -> str:
    """Write a test optimizer validation report to the reports directory and return status."""
    try:
        output_path = Path(ToolContext.get_required("output_path"))
        report_path = output_path / "reports" / "test_optimizer_report.md"

        # Create directory structure if needed
        report_path.parent.mkdir(parents=True, exist_ok=True)

        # Write report content to file
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_content)

        return json.dumps(
            {
                "status": "success",
                "message": "Successfully wrote test optimizer report: test_optimizer_report.md",
                "file_path": str(report_path),
                "written": True,
                "file_size": len(report_content.encode("utf-8")),
                "line_count": len(report_content.splitlines()),
            }
        )

    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error writing test optimizer report: {e}",
                "file_path": str(
                    Path(ToolContext.get_required("output_path"))
                    / "reports"
                    / "test_optimizer_report.md"
                ),
                "written": False,
            }
        )


@tool
def write_test_execution_report(
    report_content: Annotated[
        str, Field(description="The content of the test execution report")
    ],
) -> str:
    """Write a test execution report to the reports directory and return status."""
    try:
        output_path = Path(ToolContext.get_required("output_path"))
        report_path = output_path / "reports" / "test_execution_report.md"

        # Create directory structure if needed
        report_path.parent.mkdir(parents=True, exist_ok=True)

        # Write report content to file
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_content)

        return json.dumps(
            {
                "status": "success",
                "message": "Successfully wrote test execution report: test_execution_report.md",
                "file_path": str(report_path),
                "written": True,
                "file_size": len(report_content.encode("utf-8")),
                "line_count": len(report_content.splitlines()),
            }
        )

    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error writing test execution report: {e}",
                "file_path": str(
                    Path(ToolContext.get_required("output_path"))
                    / "reports"
                    / "test_execution_report.md"
                ),
                "written": False,
            }
        )
