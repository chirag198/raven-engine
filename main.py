"""Main entry point for RAVEN vulnerability mitigation system."""

import asyncio

from src.common.logger import get_logger, setup_logging
from src.mitigator.agents.enums import WorkflowName
from src.mitigator.config.load_config import load_config
from src.mitigator.workflows.factory import WorkflowFactory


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
