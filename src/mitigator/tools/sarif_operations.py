"""
SARIF Operations Tools

Tools for reading and saving SARIF vulnerability reports.
"""

import json
from pathlib import Path
from typing import Annotated

from pydantic import Field

from src.mitigator.tools.core.context import ToolContext
from src.mitigator.tools.core.registry import tool


@tool
def read_sarif_report() -> str:
    """Read the SARIF report file from the configured path and return its content with metadata."""
    try:
        sarif_report_path = ToolContext.get_required("sarif_report_path")
        sarif_path = Path(sarif_report_path)

        # Read and parse SARIF file
        with open(sarif_path, encoding="utf-8") as f:
            sarif_content = json.load(f)

        return json.dumps(
            {
                "status": "success",
                "message": f"Successfully read SARIF report: {sarif_path.name}",
                "file_path": str(sarif_path),
                "content": sarif_content,
            }
        )

    except json.JSONDecodeError as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Invalid JSON in SARIF report: {e}",
                "file_path": str(ToolContext.get_required("sarif_report_path")),
                "content": None,
            }
        )
    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error reading SARIF report: {e}",
                "file_path": str(ToolContext.get_required("sarif_report_path")),
                "content": None,
            }
        )


@tool
def save_sarif_report(
    sarif_content: Annotated[
        str, Field(description="SARIF report content as JSON string to save")
    ],
) -> str:
    """Save SARIF report content to the output directory and return save status."""
    try:
        # Parse sarif_content if it's a string
        if isinstance(sarif_content, str):
            sarif_data = json.loads(sarif_content)
        else:
            sarif_data = sarif_content

        # Create output directory structure
        output_path = Path(ToolContext.get_required("output_path"))
        reports_dir = output_path / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)

        # Full file path using default filename
        file_path = reports_dir / "results.sarif"

        # Save SARIF content
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(sarif_data, f, indent=2, ensure_ascii=False)

        return json.dumps(
            {
                "status": "success",
                "message": "Successfully saved SARIF report: results.sarif",
                "file_path": str(file_path),
                "directory": str(reports_dir),
                "filename": "results.sarif",
                "file_size": file_path.stat().st_size,
            }
        )

    except json.JSONDecodeError as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Invalid JSON in SARIF content: {e}",
                "file_path": None,
                "directory": str(
                    Path(ToolContext.get_required("output_path")) / "reports"
                ),
                "filename": "results.sarif",
            }
        )
    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error saving SARIF report: {e}",
                "file_path": None,
                "directory": str(
                    Path(ToolContext.get_required("output_path")) / "reports"
                ),
                "filename": "results.sarif",
            }
        )
