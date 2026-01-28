"""Main entry point for RAVEN vulnerability mitigation system."""

import asyncio

from settings import BaseSettings
from src.services.mitigator_gateway.mitigator.agents.enums import WorkflowName
from src.services.mitigator_gateway.mitigator.config.load_config import load_config
from src.services.mitigator_gateway.mitigator.workflows.factory import WorkflowFactory
from src.utils.logger import get_logger, setup_logging

# # Add mitigator package to path
# PROJECT_ROOT = Path(__file__).resolve().parent
# MITIGATOR_SRC = PROJECT_ROOT / "packages" / "mitigator" / "src"
# if str(MITIGATOR_SRC) not in sys.path:
#     sys.path.insert(0, str(MITIGATOR_SRC))


async def main():
    """FastAPI Application for the Raven Engine Application."""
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


# 
from fastapi import FastAPI
from scanners.factory import ScannerFactory

app = FastAPI()


@app.post("/scan")
def scan(data: dict):
    scan_type = data.get("scan_type")
    target = data.get("target")

    if not scan_type or not target:
        return {"status": "error", "error": "scan_type or target missing"}

    scanner = ScannerFactory.get_service(scan_type)

    # ✅ DIRECT CALL
    return scanner.scan(target=target, scan_type=scan_type)
