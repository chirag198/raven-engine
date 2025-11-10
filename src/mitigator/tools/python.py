"""
Pytest Tools Module

Contains tools for running and managing pytest operations.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

from src.mitigator.tools.core.context import ToolContext
from src.mitigator.tools.core.registry import tool


@tool
def run_pytest() -> str:
    """Run pytest on the tests folder and return execution results."""
    try:
        output_path = Path(ToolContext.get_required("output_path"))
        input_path = Path(ToolContext.get_required("input_path"))
        tests_path = output_path / "tests"

        if not tests_path.exists():
            return json.dumps(
                {
                    "status": "error",
                    "message": f"Tests folder does not exist at {tests_path}",
                    "exit_code": None,
                    "stdout": None,
                    "stderr": None,
                }
            )

        # Use shutil.which to find pytest executable safely
        pytest_path = shutil.which("pytest")
        if not pytest_path:
            return json.dumps(
                {
                    "status": "error",
                    "message": "pytest not found in PATH",
                    "exit_code": None,
                    "stdout": None,
                    "stderr": None,
                }
            )

        # Validate pytest executable path for security
        if not os.path.isfile(pytest_path) or not os.access(pytest_path, os.X_OK):
            return json.dumps(
                {
                    "status": "error",
                    "message": "Invalid pytest executable",
                    "exit_code": None,
                    "stdout": None,
                    "stderr": None,
                }
            )

        # Run pytest on the tests folder
        # nosec B603: subprocess call with validated arguments
        result = subprocess.run(  # noqa: S603
            [pytest_path, str(tests_path), "-v", "--tb=short"],
            capture_output=True,
            text=True,
            cwd=str(input_path),
            timeout=300,  # 5 minutes timeout
        )

        return json.dumps(
            {
                "status": "success" if result.returncode == 0 else "failed",
                "message": f"Pytest completed with exit code {result.returncode}",
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            }
        )

    except subprocess.TimeoutExpired:
        return json.dumps(
            {
                "status": "error",
                "message": "pytest execution timed out after 300 seconds",
                "exit_code": None,
                "stdout": None,
                "stderr": None,
            }
        )
    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Error running pytest: {str(e)}",
                "exit_code": None,
                "stdout": None,
                "stderr": None,
            }
        )


@tool
def validate_test_syntax() -> str:
    """Validate Python syntax of all test files in the tests folder using py_compile."""
    try:
        import py_compile

        output_path = Path(ToolContext.get_required("output_path"))
        tests_path = output_path / "tests"

        if not tests_path.exists():
            return json.dumps(
                {
                    "status": "error",
                    "message": f"Tests folder does not exist at {tests_path}",
                    "results": [],
                    "summary": {
                        "valid_files": 0,
                        "invalid_files": 0,
                        "total_files": 0,
                    },
                }
            )

        # Find all Python files in the tests folder
        python_files = list(tests_path.glob("*.py"))

        if not python_files:
            return json.dumps(
                {
                    "status": "success",
                    "message": "No Python test files found in the tests folder",
                    "results": [],
                    "summary": {
                        "valid_files": 0,
                        "invalid_files": 0,
                        "total_files": 0,
                    },
                }
            )

        validation_results = []
        valid_files = 0
        invalid_files = 0

        for py_file in python_files:
            try:
                py_compile.compile(str(py_file), doraise=True)
                validation_results.append(
                    {
                        "file": str(py_file.relative_to(tests_path)),
                        "status": "valid",
                        "message": "Syntax is valid",
                    }
                )
                valid_files += 1
            except py_compile.PyCompileError as e:
                validation_results.append(
                    {
                        "file": str(py_file.relative_to(tests_path)),
                        "status": "invalid",
                        "message": e.msg,
                    }
                )
                invalid_files += 1
            except Exception as e:
                validation_results.append(
                    {
                        "file": str(py_file.relative_to(tests_path)),
                        "status": "error",
                        "message": str(e),
                    }
                )
                invalid_files += 1

        return json.dumps(
            {
                "status": "success",
                "message": f"Validation completed: {valid_files} valid, {invalid_files} invalid files",
                "results": validation_results,
                "summary": {
                    "valid_files": valid_files,
                    "invalid_files": invalid_files,
                    "total_files": len(python_files),
                },
            }
        )

    except Exception as e:
        return json.dumps(
            {
                "status": "error",
                "message": f"Validation error: {str(e)}",
                "results": [],
                "summary": {
                    "valid_files": 0,
                    "invalid_files": 0,
                    "total_files": 0,
                },
            }
        )
