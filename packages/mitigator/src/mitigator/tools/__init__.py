"""
Tools package for the vulnerability mitigation assistant.

This package contains various tools that agents use during the mitigation process.
It is organized into functional modules based on tool capabilities:
- core: Core infrastructure (context management, tool registry)
- file_operations: File reading and folder structure analysis
- search_operations: Pattern searching and code analysis
- sarif_operations: SARIF report reading and saving
- python: Pytest execution and test validation
- test_file_operations: Test file creation, management, and reporting
"""

# Import modules to trigger tool registration and make components available
import src.mitigator.tools.file_operations  # noqa: F401
import src.mitigator.tools.python  # noqa: F401
import src.mitigator.tools.sarif_operations  # noqa: F401
import src.mitigator.tools.search_operations  # noqa: F401
import src.mitigator.tools.test_file_operations  # noqa: F401
from src.mitigator.tools.core import ToolContext, get_tools, registry, tool

__all__ = ["ToolContext", "registry", "tool", "get_tools"]
