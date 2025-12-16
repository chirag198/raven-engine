"""
Search Operations Tools

Tools for searching patterns in files and code analysis.
"""

import json
import re
from pathlib import Path
from typing import Annotated

from pydantic import Field

from src.mitigator.tools.core.context import ToolContext
from src.mitigator.tools.core.registry import tool


@tool
def search_pattern_in_files(
    pattern: Annotated[
        str,
        Field(description="Regular expression pattern to search for in Python files"),
    ],
) -> str:
    """Search for a regex pattern in Python files under the input path and return matching files with details."""
    try:
        compiled_pattern = re.compile(pattern, re.IGNORECASE | re.MULTILINE)
    except re.error as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Invalid regex pattern: {e}",
                "matches": [],
                "total_files_searched": 0,
                "total_matches": 0,
            }
        )

    input_path = Path(ToolContext.get_required("copied_project_path"))
    matching_files = []
    total_files_searched = 0
    total_matches = 0

    # Search through all Python files recursively
    try:
        for file_path in input_path.rglob("*.py"):
            if file_path.is_file():
                total_files_searched += 1

                try:
                    # Skip very large files
                    if file_path.stat().st_size > 10 * 1024 * 1024:  # Skip files > 10MB
                        continue

                    with open(file_path, encoding="utf-8", errors="ignore") as f:
                        content = f.read()

                    matches = []
                    for match in compiled_pattern.finditer(content):
                        # Get line number
                        line_start = content.rfind("\n", 0, match.start()) + 1
                        line_num = content[: match.start()].count("\n") + 1

                        # Get the line content
                        line_end = content.find("\n", match.start())
                        if line_end == -1:
                            line_end = len(content)
                        line_content = content[line_start:line_end].strip()

                        matches.append(
                            {
                                "line_number": line_num,
                                "line_content": line_content,
                                "match_text": match.group(),
                                "start_pos": match.start(),
                                "end_pos": match.end(),
                            }
                        )

                    if matches:
                        matching_files.append(
                            {
                                "file_path": str(file_path),
                                "relative_path": str(file_path.relative_to(input_path)),
                                "matches": matches,
                                "match_count": len(matches),
                            }
                        )
                        total_matches += len(matches)

                except (UnicodeDecodeError, PermissionError, OSError):
                    # Skip files that can't be read
                    continue

    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error during search: {e}",
                "matches": [],
                "total_files_searched": 0,
                "total_matches": 0,
            }
        )

    return json.dumps(
        {
            "status": "success",
            "message": f"Search completed. Found {total_matches} matches in {len(matching_files)} Python files.",
            "pattern": pattern,
            "matches": matching_files,
            "total_files_searched": total_files_searched,
            "total_matches": total_matches,
            "files_with_matches": len(matching_files),
        }
    )
