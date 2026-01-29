"""Test Engineer workflow orchestrating the vulnerability mitigation pipeline using LangGraph."""

import shutil
import uuid
from pathlib import Path
from typing import Any

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, StateGraph
from src.mitigator.agents.pre_processor import create_pre_processor
from src.mitigator.agents.test_executor import create_test_executor
from src.mitigator.agents.test_generator import create_test_generator
from src.mitigator.agents.test_optimizer import create_test_optimizer
from src.mitigator.agents.vulnerability_remediator import (
    create_vulnerability_remediator,
)
from src.mitigator.config.models.mitigation_config import MitigationConfig
try:
    from src.mitigator.processor.dependency_resolver.factory import (
        install_dependencies,
    )
except ModuleNotFoundError:  # pragma: no cover
    install_dependencies = None
from src.mitigator.tools.core.context import ToolContext
from src.mitigator.workflows.base import WorkflowBase
from typing_extensions import TypedDict

from src.utils.logger import get_logger

logger = get_logger(__name__)


class TestEngineerState(TypedDict):
    """State schema for the test engineer workflow."""

    messages: list[str]


class TestEngineerWorkflow(WorkflowBase):
    """Test Engineer workflow that orchestrates the five-agent pipeline."""

    def __init__(self, config: MitigationConfig) -> None:
        """Initialize the Test Engineer workflow.

        Args:
            config: Mitigation configuration for the workflow
        """
        super().__init__(config)
        self.language = config.source_language

    def _setup_tool_context(self) -> None:
        """Set up ToolContext with required paths from configuration."""
        # Resolve all paths from configuration
        input_path = Path(self.config.mitigation_input_path).resolve()
        output_path = Path(self.config.mitigation_output_path).resolve()
        sarif_report_path = Path(self.config.sarif_report_path).resolve()

        # Create output directory if it doesn't exist
        output_path.mkdir(parents=True, exist_ok=True)

        # Copy input project to output folder
        project_name = input_path.name
        copied_project_path = output_path / project_name

        # Copy project only if a previous copy doesn't already exist
        if copied_project_path.exists():
            logger.info(
                "Existing project copy detected at %s; skipping copy step.",
                copied_project_path,
            )
        else:
            shutil.copytree(input_path, copied_project_path)
            logger.info(f"Copied project from {input_path} to {copied_project_path}")

        # Create tests directory inside copied project
        tests_path = copied_project_path / "tests"
        tests_path.mkdir(parents=True, exist_ok=True)
        (tests_path / "__init__.py").write_text("", encoding="utf-8")
        logger.info(f"Created tests directory at: {tests_path}")

        # Install dependencies for the copied project
        if install_dependencies is None:
            logger.warning(
                "Dependency installer not available; skipping dependency installation."
            )
        else:
            logger.info("Installing project dependencies...")
            install_result = install_dependencies(
                self.config.source_language, str(copied_project_path)
            )
            logger.info(f"Dependency installation result: {install_result}")

        # Create checkpoints directory
        self.checkpoint_dir = output_path / "TEMP" / "checkpoints"
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

        # Set context values that tools will use
        ToolContext.update(
            {
                "input_path": str(input_path),
                "output_path": str(output_path),
                "sarif_report_path": str(sarif_report_path),
                "copied_project_path": str(copied_project_path),
                "tests_path": str(tests_path),
            }
        )

        logger.info(f"Input path: {input_path}")
        logger.info(f"Output path: {output_path}")
        logger.info(f"SARIF report path: {sarif_report_path}")
        logger.info(f"Copied project path: {copied_project_path}")
        logger.info(f"Tests path: {tests_path}")
        logger.info(f"Checkpoint directory: {self.checkpoint_dir}")

    def _get_checkpoint_config(self, checkpoint) -> dict:
        """Extract configuration from checkpoint safely."""
        return checkpoint.config.get("configurable", {}) if checkpoint.config else {}  # type: ignore

    def _is_incomplete_checkpoint(self, checkpoint) -> bool:
        """Check if a checkpoint represents an incomplete workflow."""
        return bool(getattr(checkpoint, "next", None))

    async def _find_incomplete_workflow(self, checkpointer) -> tuple[str | None, Any]:
        """Find the most recent incomplete workflow to resume.

        Returns:
            Tuple of (thread_id, checkpoint) or (None, None) if no incomplete workflow found
        """
        try:
            async for checkpoint in checkpointer.alist({}):
                if not self._is_incomplete_checkpoint(checkpoint):
                    continue

                checkpoint_config = self._get_checkpoint_config(checkpoint)
                thread_id = checkpoint_config.get("thread_id")  # type: ignore
                checkpoint_id = checkpoint_config.get("checkpoint_id", "unknown")  # type: ignore

                logger.info(f"Found incomplete workflow with thread_id: {thread_id}")
                logger.info(f"Will resume from checkpoint: {checkpoint_id}")
                return thread_id, checkpoint
        except Exception as e:
            logger.debug(f"No existing checkpoints found: {e}")

        return None, None

    async def run_workflow(self) -> None:
        """Run the Test Engineer workflow using LangGraph.

        This workflow orchestrates five agents in sequence:
        1. Pre-processor: Analyzes SARIF reports and traces vulnerabilities
        2. Test Generator: Creates targeted test cases
        3. Test Optimizer: Validates and fixes test syntax
        4. Test Executor: Runs tests and fixes failures
        5. Vulnerability Remediator: Applies code fixes based on updated findings
        """
        logger.info("Starting Test Engineer workflow")

        # Set up ToolContext with required paths
        self._setup_tool_context()

        # Create agents
        pre_processor: Any = create_pre_processor(language=self.language)
        test_generator: Any = create_test_generator(language=self.language)
        test_optimizer: Any = create_test_optimizer(language=self.language)
        test_executor: Any = create_test_executor(language=self.language)
        vulnerability_remediator: Any = create_vulnerability_remediator(
            language=self.language
        )

        # Define node functions that wrap agents
        def pre_processor_node(state: TestEngineerState) -> dict:
            """Pre-processor node: Analyze SARIF and trace vulnerabilities."""
            logger.info("Running pre-processor agent")
            result = pre_processor.invoke({})  # type: ignore
            return {"messages": state["messages"] + [str(result)]}

        def test_generator_node(state: TestEngineerState) -> dict:
            """Test generator node: Create test cases."""
            logger.info("Running test generator agent")
            result = test_generator.invoke({})  # type: ignore
            return {"messages": state["messages"] + [str(result)]}

        def test_optimizer_node(state: TestEngineerState) -> dict:
            """Test optimizer node: Validate and fix test syntax."""
            logger.info("Running test optimizer agent")
            result = test_optimizer.invoke({})  # type: ignore
            return {"messages": state["messages"] + [str(result)]}

        def test_executor_node(state: TestEngineerState) -> dict:
            """Test executor node: Run tests and fix failures."""
            logger.info("Running test executor agent")
            result = test_executor.invoke({})  # type: ignore
            return {"messages": state["messages"] + [str(result)]}

        def vulnerability_remediator_node(state: TestEngineerState) -> dict:
            """Vulnerability remediator node: Apply security fixes."""
            logger.info("Running vulnerability remediator agent")
            result = vulnerability_remediator.invoke({})  # type: ignore
            return {"messages": state["messages"] + [str(result)]}

        # Build the graph
        workflow = StateGraph(TestEngineerState)

        # Add nodes
        workflow.add_node("pre_processor", pre_processor_node)
        workflow.add_node("test_generator", test_generator_node)
        workflow.add_node("test_optimizer", test_optimizer_node)
        workflow.add_node("test_executor", test_executor_node)
        workflow.add_node("vulnerability_remediator", vulnerability_remediator_node)

        # Add edges for the linear workflow
        workflow.add_edge(START, "pre_processor")
        workflow.add_edge("pre_processor", "test_generator")
        workflow.add_edge("test_generator", "test_optimizer")
        workflow.add_edge("test_optimizer", "test_executor")
        workflow.add_edge("test_executor", "vulnerability_remediator")
        workflow.add_edge("vulnerability_remediator", END)

        # Set up checkpointer for persistence
        checkpoint_db = str(self.checkpoint_dir / "workflow.db")
        logger.info(f"Using checkpoint database: {checkpoint_db}")

        async with AsyncSqliteSaver.from_conn_string(checkpoint_db) as checkpointer:
            # Compile the graph with checkpointer
            graph = workflow.compile(checkpointer=checkpointer)

            # Check for incomplete workflow to resume
            thread_id, latest_checkpoint = await self._find_incomplete_workflow(
                checkpointer
            )

            # Generate new thread_id if no incomplete workflow found
            is_resume = latest_checkpoint is not None
            if not is_resume:
                thread_id = str(uuid.uuid4())
                logger.info(f"Starting new workflow: {thread_id}")

            config = {"configurable": {"thread_id": thread_id}}

            # Set initial state (None for resume, fresh state for new)
            initial_state = (
                None
                if is_resume
                else {"messages": ["Starting vulnerability mitigation workflow"]}
            )

            logger.info(f"{'Resuming' if is_resume else 'Starting'} workflow execution")

            # Stream the workflow execution
            async for chunk in graph.astream(  # type: ignore
                initial_state,  # type: ignore
                config=config,  # type: ignore
                stream_mode="updates",
            ):
                for node_name, node_output in chunk.items():
                    logger.info(f"Node '{node_name}' completed")
                    if messages := node_output.get("messages"):
                        logger.info(f"Output from '{node_name}': {messages[-1]}")

            logger.info("Test Engineer workflow completed successfully")
            logger.info(f"Checkpoints saved to: {checkpoint_db}")
