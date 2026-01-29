"""Workflow factory for registering and managing mitigation workflows."""

from src.mitigator.agents.enums import WorkflowName
from src.mitigator.config.load_config import load_config
from src.mitigator.config.models.mitigation_config import MitigationConfig
from src.mitigator.workflows.base import WorkflowBase
from src.mitigator.workflows.test_engineer import TestEngineerWorkflow
from src.mitigator.workflows.vulnerability_remediator import (
    VulnerabilityRemediationWorkflow,
)

from src.utils.logger import get_logger

logger = get_logger(__name__)

# Load configuration at module level
config = load_config()


class WorkflowFactory:
    """Factory for registering and managing mitigation workflows."""

    _workflows: dict[str, type[WorkflowBase]] = {}

    @classmethod
    def register_workflow(
        cls,
        workflow_name: str,
        workflow_class: type[WorkflowBase],
    ) -> None:
        """Register a workflow.

        Args:
            workflow_name: Name of the workflow
            workflow_class: Class of the workflow to register
        """
        cls._workflows[workflow_name] = workflow_class
        logger.info(f"Registered workflow: {workflow_name}")

    @classmethod
    async def execute_workflow(
        cls,
        config: MitigationConfig,
        workflow_name: str,
    ) -> None:
        """Execute a single workflow.

        Args:
            config: Mitigation configuration for the workflow
            workflow_name: Name of the workflow to run
        """
        logger.info(f"Executing workflow: {workflow_name}")

        try:
            workflow_class = cls._workflows[workflow_name]
            workflow = workflow_class(config)
            await workflow.run_workflow()
            logger.info(f"Completed workflow: {workflow_name}")

        except KeyError:
            logger.error(f"Workflow '{workflow_name}' not registered")
            raise ValueError(
                f"Workflow '{workflow_name}' not found in registry"
            ) from None
        except Exception as e:
            logger.error(f"Workflow '{workflow_name}' failed: {e}")
            raise


# Register workflows at module level
WorkflowFactory.register_workflow(
    workflow_name=str(WorkflowName.TEST_ENGINEER),
    workflow_class=TestEngineerWorkflow,
)
WorkflowFactory.register_workflow(
    workflow_name=str(WorkflowName.VULNERABILITY_REMEDIATION),
    workflow_class=VulnerabilityRemediationWorkflow,
)
