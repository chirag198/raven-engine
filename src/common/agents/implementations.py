"""Agent implementations wrapping existing LangChain agents (Phase 5-6).

This module provides BaseAgent wrappers around the existing LangChain agents,
enabling registration and orchestration via the AgentRegistry.

Phase 5-6: Agents adopt BaseAgent interface and register
Phase 7+:  Dynamic composition, parallel execution, multi-model support
"""

from typing import Any

from src.common.agents.registry import AgentType, BaseAgent
from src.utils.logger import get_logger

logger = get_logger(__name__)


class PreProcessorAgent(BaseAgent):
    """Pre-processor analyzes SARIF reports and prioritizes vulnerabilities."""

    def __init__(self):
        """Initialize pre-processor agent."""
        from src.mitigator.agents.pre_processor import create_pre_processor
        self._agent = create_pre_processor()

    @property
    def agent_type(self) -> AgentType:
        return AgentType.ANALYZER

    @property
    def agent_name(self) -> str:
        return "PreProcessor"

    @property
    def agent_version(self) -> str:
        return "1.0"

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        """Analyze and prioritize vulnerabilities from SARIF report.

        Args:
            context: Contains vulnerabilities and SARIF data

        Returns:
            Processed vulnerabilities with priority scores
        """
        try:
            result = await self._agent.ainvoke(context)
            return {
                "status": "success",
                "analyzed_vulnerabilities": len(context.get("vulnerabilities", [])),
                "prioritized": result.get("prioritized", []),
                "summary": result.get("summary", {}),
            }
        except Exception as e:
            logger.error(f"PreProcessor failed: {e}", exc_info=True)
            return {
                "status": "failed",
                "error": str(e),
            }


class VulnerabilityRemediatorAgent(BaseAgent):
    """Vulnerability remediator generates mitigation strategies and fixes."""

    def __init__(self):
        """Initialize vulnerability remediator agent."""
        from src.mitigator.agents.vulnerability_remediator import (
            create_vulnerability_remediator,
        )
        self._agent = create_vulnerability_remediator()

    @property
    def agent_type(self) -> AgentType:
        return AgentType.REMEDIATION

    @property
    def agent_name(self) -> str:
        return "VulnerabilityRemediator"

    @property
    def agent_version(self) -> str:
        return "1.0"

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        """Generate mitigation strategies for vulnerabilities.

        Args:
            context: Contains prioritized vulnerabilities, target info

        Returns:
            Mitigation strategies and recommended actions
        """
        try:
            result = await self._agent.ainvoke(context)
            return {
                "status": "success",
                "recommendations": result.get("recommendations", []),
                "actions_taken": result.get("actions_taken", []),
                "fixing_summary": result.get("fixing_summary", {}),
            }
        except Exception as e:
            logger.error(f"VulnerabilityRemediator failed: {e}", exc_info=True)
            return {
                "status": "failed",
                "error": str(e),
            }


class TestGeneratorAgent(BaseAgent):
    """Test generator creates test cases to verify mitigations."""

    def __init__(self):
        """Initialize test generator agent."""
        from src.mitigator.agents.test_generator import create_test_generator
        self._agent = create_test_generator()

    @property
    def agent_type(self) -> AgentType:
        return AgentType.VERIFICATION

    @property
    def agent_name(self) -> str:
        return "TestGenerator"

    @property
    def agent_version(self) -> str:
        return "1.0"

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        """Generate targeted test cases for vulnerabilities.

        Args:
            context: Contains vulnerabilities and mitigation strategies

        Returns:
            Generated test cases and test code
        """
        try:
            result = await self._agent.ainvoke(context)
            return {
                "status": "success",
                "test_cases_generated": result.get("test_cases_generated", 0),
                "test_code": result.get("test_code", ""),
                "test_summary": result.get("test_summary", {}),
            }
        except Exception as e:
            logger.error(f"TestGenerator failed: {e}", exc_info=True)
            return {
                "status": "failed",
                "error": str(e),
            }


class TestExecutorAgent(BaseAgent):
    """Test executor runs tests to validate mitigations."""

    def __init__(self):
        """Initialize test executor agent."""
        from src.mitigator.agents.test_executor import create_test_executor
        self._agent = create_test_executor()

    @property
    def agent_type(self) -> AgentType:
        return AgentType.VERIFICATION

    @property
    def agent_name(self) -> str:
        return "TestExecutor"

    @property
    def agent_version(self) -> str:
        return "1.0"

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        """Execute tests to validate mitigation effectiveness.

        Args:
            context: Contains test cases and target environment

        Returns:
            Test execution results and pass/fail status
        """
        try:
            result = await self._agent.ainvoke(context)
            return {
                "status": "success",
                "tests_executed": result.get("tests_executed", 0),
                "tests_passed": result.get("tests_passed", 0),
                "tests_failed": result.get("tests_failed", 0),
                "execution_summary": result.get("execution_summary", {}),
            }
        except Exception as e:
            logger.error(f"TestExecutor failed: {e}", exc_info=True)
            return {
                "status": "failed",
                "error": str(e),
            }


class TestOptimizerAgent(BaseAgent):
    """Test optimizer improves test coverage and efficiency."""

    def __init__(self):
        """Initialize test optimizer agent."""
        from src.mitigator.agents.test_optimizer import create_test_optimizer
        self._agent = create_test_optimizer()

    @property
    def agent_type(self) -> AgentType:
        return AgentType.VERIFICATION

    @property
    def agent_name(self) -> str:
        return "TestOptimizer"

    @property
    def agent_version(self) -> str:
        return "1.0"

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        """Optimize tests for coverage and performance.

        Args:
            context: Contains test results and test cases

        Returns:
            Optimization recommendations and improved tests
        """
        try:
            result = await self._agent.ainvoke(context)
            return {
                "status": "success",
                "coverage_improved": result.get("coverage_improved", False),
                "optimization_suggestions": result.get("optimization_suggestions", []),
                "optimized_tests": result.get("optimized_tests", ""),
            }
        except Exception as e:
            logger.error(f"TestOptimizer failed: {e}", exc_info=True)
            return {
                "status": "failed",
                "error": str(e),
            }


def register_all_agents() -> None:
    """Register all built-in agents with the registry.

    Called during application startup to enable dynamic agent discovery.
    """
    from src.common.agents.registry import AgentRegistry

    agents_to_register = [
        PreProcessorAgent,
        VulnerabilityRemediatorAgent,
        TestGeneratorAgent,
        TestExecutorAgent,
        TestOptimizerAgent,
    ]

    for agent_class in agents_to_register:
        try:
            AgentRegistry.register(agent_class)
            logger.info(f"✅ Registered agent: {agent_class.__name__}")
        except Exception as e:
            logger.error(f"Failed to register {agent_class.__name__}: {e}")

    # Log what's available
    all_agents = AgentRegistry.list_all_agents()
    total_agents = sum(len(v) for v in all_agents.values())
    logger.info(f"✅ Agent registry ready: {total_agents} agents available")
    logger.debug(f"   Agent types: {list(all_agents.keys())}")
