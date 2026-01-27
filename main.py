"""Main entry point for RAVEN vulnerability mitigation system."""

import asyncio
import sys
from pathlib import Path

# Add mitigator package to path
PROJECT_ROOT = Path(__file__).resolve().parent
MITIGATOR_SRC = PROJECT_ROOT / "packages" / "mitigator" / "src"
if str(MITIGATOR_SRC) not in sys.path:
    sys.path.insert(0, str(MITIGATOR_SRC))

from mitigator.agents.enums import WorkflowName
from mitigator.config.load_config import load_config
from mitigator.workflows.factory import WorkflowFactory

from utils.logger import get_logger, setup_logging


async def main():
    """Execute the Test Engineer workflow for vulnerability mitigation."""
    # Load configuration first
    config = load_config()

    # Set up logging with configuration
    setup_logging(log_level=config.log_level)

    logger = get_logger(__name__)
    logger.info("Starting RAVEN vulnerability mitigation system")

    try:
        logger.info(f"Configuration loaded for language: {config.source_language}")

        # Execute Test Engineer workflow (already registered in factory)
        await WorkflowFactory.execute_workflow(
            config=config,
            workflow_name=str(WorkflowName.TEST_ENGINEER),
        )

        logger.info("RAVEN workflow completed successfully")

    except Exception as e:
        logger.error(f"RAVEN workflow failed: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    asyncio.run(main())
