"""Base workflow class for all vulnerability mitigation workflows."""

from abc import ABC, abstractmethod

from src.mitigator.config.models.mitigation_config import MitigationConfig


class WorkflowBase(ABC):
    """Abstract base class for all workflows."""

    def __init__(self, config: MitigationConfig) -> None:
        """Initialize the workflow with configuration.

        Args:
            config: Configuration object for the workflow
        """
        self.config = config

    @abstractmethod
    async def run_workflow(self) -> None:
        """Run the workflow.

        This method must be implemented by all concrete workflow classes.
        It should contain the main logic for executing the workflow.
        """
        pass
