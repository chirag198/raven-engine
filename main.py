"""Main entry point for RAVEN vulnerability mitigation system."""

import asyncio

from settings import Settings
from src.mitigator.agents.enums import WorkflowName
from src.mitigator.config.load_config import load_config
from src.mitigator.workflows.factory import WorkflowFactory
from src.utils.logger import get_logger, setup_logging


async def main() -> None:
    """Start RAVEN vulnerability mitigation system.

    Loads configuration, initializes logging, and executes the default
    Test Engineer workflow for vulnerability analysis and remediation.
    """
    # Load configuration
    config = Settings()
    mitigation_config = load_config()

    # Initialize logging
    setup_logging(log_level=config.logging.level)
    logger = get_logger(__name__)

    logger.info("Starting RAVEN vulnerability mitigation system .")

    try:
        # Execute Test Engineer workflow
        await WorkflowFactory.execute_workflow(
            config=mitigation_config,
            workflow_name=str(WorkflowName.TEST_ENGINEER),
        )

        logger.info("✅ RAVEN workflow completed successfully")

    except Exception as e:
        logger.error(f"❌ RAVEN workflow failed: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    asyncio.run(main())

