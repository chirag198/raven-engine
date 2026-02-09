"""Agent registry and orchestration infrastructure (Phase 5-7 complete).

This module provides comprehensive agent discovery, registration, and workflow
composition with support for sequential, parallel, conditional, and adaptive
agent orchestration patterns.

Phase 1-4: Registry foundation (zero cost)
Phase 5-6: Sequential composition with automatic registration ✅
Phase 7: Parallel execution, conditional branching, adaptive workflows ✅

Features:
- Dynamic agent discovery by name or type
- Sequential workflow composition with context threading
- Parallel agent execution with concurrent processing
- Conditional branching based on execution results
- Intelligent agent selection for different vulnerability types
- Adaptive workflow composition based on context

Design Goal: Zero breaking changes through all phases with incremental enhancement.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Type

from src.utils.logger import get_logger

logger = get_logger(__name__)


class AgentType(str, Enum):
    """Categorization of agents by responsibility."""

    ANALYZER = "analyzer"  # Classify/prioritize vulnerabilities
    REMEDIATION = "remediation"  # Generate mitigation strategies
    VERIFICATION = "verification"  # Test proposed mitigations
    POLICY = "policy"  # Enforce security policies
    CONFIGURATION = "configuration"  # Generate configuration changes
    HARDENING = "hardening"  # Generate hardening strategies


class BaseAgent(ABC):
    """Base interface for all specialized agents.

    Designed to be:
    - Independently testable
    - Pluggable via registry
    - Composable into workflows
    - Versionable (v1, v2, etc.)
    - Swappable without code changes

    Usage (Phase 5+):
        class MyAnalyzer(BaseAgent):
            @property
            def agent_type(self) -> AgentType:
                return AgentType.ANALYZER

            @property
            def agent_name(self) -> str:
                return "MyAnalyzer"

            @property
            def agent_version(self) -> str:
                return "1.0"

            async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
                # Analyze vulnerabilities
                return {"analysis": ..., "status": "success"}

        # Register for discovery (Phase 5+)
        AgentRegistry.register(MyAnalyzer)

        # Use in workflow (Phase 5+)
        agent = AgentRegistry.get_agent("MyAnalyzer")
        result = await agent.execute(context)
    """

    @property
    @abstractmethod
    def agent_type(self) -> AgentType:
        """Categorize this agent's primary responsibility.

        Returns:
            AgentType enum value
        """
        pass

    @property
    @abstractmethod
    def agent_name(self) -> str:
        """Unique name for this agent (e.g., 'SystemAnalyzer').

        Returns:
            Unique agent identifier
        """
        pass

    @property
    @abstractmethod
    def agent_version(self) -> str:
        """Version of this agent (e.g., '1.0', '2.0-beta').

        Returns:
            Version string
        """
        pass

    @abstractmethod
    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        """Execute agent logic with shared context.

        Args:
            context: Shared execution context containing vulnerabilities, etc.

        Returns:
            Agent output merged into workflow context
        """
        pass


@dataclass
class RegisteredAgent:
    """Metadata for a registered agent."""

    name: str
    cls: Type[BaseAgent]
    agent_type: AgentType
    version: str
    instance: BaseAgent | None = None

    def get_instance(self) -> BaseAgent:
        """Get or create agent instance."""
        if self.instance is None:
            self.instance = self.cls()
        return self.instance


class AgentRegistry:
    """Central registry for discovering and composing agents.

    Supports agent registration, versioning, and discovery.
    Enables dynamic workflow composition (Phase 7+).

    Phase 1-4: Unused (zero cost)
    Phase 5-6: Agents register, sequential composition available
    Phase 7+: Dynamic composition, parallel execution, intelligent routing

    Usage (Phase 5+):
        # Register agents (typically at startup)
        registry = AgentRegistry()
        registry.register(MyAnalyzer)
        registry.register(MyRemediator)

        # Discover agents
        analyzers = registry.get_agents_by_type(AgentType.ANALYZER)
        all_agents = registry.list_all_agents()

        # Compose workflows
        agents = [analyzer, remediator, verifier]
        result = await WorkflowComposer.compose_sequential(agents, context)
    """

    _agents: dict[str, RegisteredAgent] = {}
    _agents_by_type: dict[AgentType, list[str]] = {}

    @classmethod
    def register(cls, agent_class: Type[BaseAgent]) -> None:
        """Register an agent for discovery.

        Args:
            agent_class: Class implementing BaseAgent interface

        Raises:
            ValueError: If agent with same name already registered
        """
        instance = agent_class()
        agent_name = instance.agent_name
        agent_type = instance.agent_type
        version = instance.agent_version

        if agent_name in cls._agents:
            logger.warning(f"Agent '{agent_name}' already registered; overwriting")

        registered = RegisteredAgent(
            name=agent_name,
            cls=agent_class,
            agent_type=agent_type,
            version=version,
            instance=instance,
        )

        cls._agents[agent_name] = registered

        # Index by type
        if agent_type not in cls._agents_by_type:
            cls._agents_by_type[agent_type] = []
        if agent_name not in cls._agents_by_type[agent_type]:
            cls._agents_by_type[agent_type].append(agent_name)

        logger.info(
            f"Registered agent: {agent_name} (type: {agent_type}, version: {version})"
        )

    @classmethod
    def get_agent(cls, agent_name: str) -> BaseAgent | None:
        """Get an agent instance by name.

        Args:
            agent_name: Name of agent to retrieve

        Returns:
            Agent instance, or None if not registered
        """
        registered = cls._agents.get(agent_name.lower())
        if registered:
            return registered.get_instance()
        return None

    @classmethod
    def get_agents_by_type(cls, agent_type: AgentType) -> dict[str, BaseAgent]:
        """Get all agents of a given type.

        Args:
            agent_type: AgentType enum value

        Returns:
            Dict mapping agent names to instances
        """
        agent_names = cls._agents_by_type.get(agent_type, [])
        return {
            name: cls._agents[name].get_instance()
            for name in agent_names
            if name in cls._agents
        }

    @classmethod
    def list_all_agents(cls) -> dict[AgentType, list[str]]:
        """List all registered agents by type.

        Returns:
            Dict mapping AgentType to list of agent names
        """
        return {
            agent_type: list(agent_names)
            for agent_type, agent_names in cls._agents_by_type.items()
        }

    @classmethod
    def unregister(cls, agent_name: str) -> bool:
        """Unregister an agent.

        Args:
            agent_name: Name of agent to unregister

        Returns:
            True if unregistered, False if not found
        """
        if agent_name not in cls._agents:
            return False

        registered = cls._agents.pop(agent_name)
        agent_type = registered.agent_type

        if agent_type in cls._agents_by_type:
            cls._agents_by_type[agent_type].remove(agent_name)

        logger.info(f"Unregistered agent: {agent_name}")
        return True

    @classmethod
    def clear(cls) -> None:
        """Clear all registered agents (useful for testing)."""
        cls._agents.clear()
        cls._agents_by_type.clear()
        logger.info("Cleared all registered agents")


class WorkflowComposer:
    """Composes agents into workflows.

    Phase 1-4: Unused (agents called directly)
    Phase 5-6: Sequential composition via registry
    Phase 7+: Parallel, conditional, adaptive composition

    Usage (Phase 5+):
        # Get agents from registry
        analyzer = registry.get_agent("SystemAnalyzer")
        remediator = registry.get_agent("SystemRemediator")
        verifier = registry.get_agent("Verifier")

        # Compose sequentially
        agents = [analyzer, remediator, verifier]
        context = {"vulnerabilities": [...]}
        results = await WorkflowComposer.compose_sequential(agents, context)
    """

    @staticmethod
    async def compose_sequential(
        agents: list[BaseAgent],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute agents sequentially, threading context through chain.

        Args:
            agents: List of agent instances in order
            context: Shared execution context

        Returns:
            Combined results from all agents
        """
        results = {}
        current_context = dict(context)

        for agent in agents:
            logger.debug(f"Executing agent: {agent.agent_name}")
            try:
                agent_result = await agent.execute(current_context)
                results[agent.agent_name] = agent_result

                # Merge result into context for next agent
                current_context["prior_results"] = results
                current_context[f"{agent.agent_name}_output"] = agent_result

                logger.debug(f"Agent {agent.agent_name} completed successfully")
            except Exception as e:
                logger.error(
                    f"Agent {agent.agent_name} failed: {e}",
                    exc_info=True,
                )
                results[agent.agent_name] = {
                    "status": "failed",
                    "error": str(e),
                }
                # Continue with next agent despite failure (configurable)

        return results

    @staticmethod
    async def compose_parallel(
        agents: list[BaseAgent],
        context: dict[str, Any],
        fail_fast: bool = False,
    ) -> dict[str, Any]:
        """Execute agents in parallel (Phase 7 feature).

        Runs multiple agents concurrently instead of sequentially.
        Useful for independent analysis tasks that can happen in parallel.

        Args:
            agents: List of agent instances to run in parallel
            context: Shared execution context (read-only)
            fail_fast: If True, cancel remaining agents on first failure

        Returns:
            Combined results from all agents

        Example:
            # Run verification agents in parallel
            verifiers = AgentRegistry.get_agents_by_type(AgentType.VERIFICATION)
            results = await WorkflowComposer.compose_parallel(
                list(verifiers.values()), context, fail_fast=True
            )
        """
        import asyncio
        
        results = {}
        tasks = []
        
        async def execute_agent_with_error_handling(agent: BaseAgent) -> tuple[str, Dict[str, Any]]:
            """Execute single agent and return results with error handling."""
            logger.debug(f"Executing agent (parallel): {agent.agent_name}")
            try:
                agent_result = await agent.execute(context)
                logger.debug(f"Agent {agent.agent_name} completed successfully (parallel)")
                return agent.agent_name, agent_result
            except Exception as e:
                logger.error(
                    f"Agent {agent.agent_name} failed (parallel): {e}",
                    exc_info=True,
                )
                return agent.agent_name, {
                    "status": "failed",
                    "error": str(e),
                }
        
        # Start all agents concurrently
        for agent in agents:
            task = execute_agent_with_error_handling(agent)
            tasks.append(task)
        
        # Wait for all tasks (or first failure if fail_fast)
        if fail_fast:
            for coro in asyncio.as_completed(tasks):
                agent_name, result = await coro
                results[agent_name] = result
                if result.get("status") == "failed":
                    # Cancel remaining tasks
                    for t in tasks:
                        if not t.done():
                            t.cancel()
                    break
        else:
            # Wait for all tasks regardless
            for coro in asyncio.as_completed(tasks):
                agent_name, result = await coro
                results[agent_name] = result
        
        return results

    @staticmethod
    async def compose_conditional(
        agents: list[BaseAgent],
        context: dict[str, Any],
        conditions: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute agents with conditional branching (Phase 7 feature).

        Enables sophisticated workflows where agent execution depends on:
        - Results from previous agents
        - Vulnerability type and severity
        - Custom business logic

        Args:
            agents: List of agent instances
            context: Shared execution context
            conditions: Dict of conditions: {"skip_if_fail": bool, "required_status": str}

        Returns:
            Combined results from all agents

        Example:
            # Run expensive verification only if remediation succeeded
            conditions = {"skip_if_fail": True}
            results = await WorkflowComposer.compose_conditional(
                [remediator, verification], context, conditions
            )
        """
        if conditions is None:
            conditions = {}
        
        results = {}
        current_context = dict(context)
        skip_remaining = False
        
        for agent in agents:
            if skip_remaining:
                logger.debug(f"Skipping agent {agent.agent_name} due to condition")
                results[agent.agent_name] = {"status": "skipped", "reason": "condition"}
                continue
            
            logger.debug(f"Executing agent (conditional): {agent.agent_name}")
            try:
                agent_result = await agent.execute(current_context)
                results[agent.agent_name] = agent_result
                
                # Merge result into context
                current_context["prior_results"] = results
                current_context[f"{agent.agent_name}_output"] = agent_result
                
                # Check conditions
                if conditions.get("skip_if_fail"):
                    if agent_result.get("status") == "failed":
                        skip_remaining = True
                        logger.debug(f"Condition triggered: skipping remaining agents")
                
                logger.debug(f"Agent {agent.agent_name} completed successfully (conditional)")
            except Exception as e:
                logger.error(
                    f"Agent {agent.agent_name} failed (conditional): {e}",
                    exc_info=True,
                )
                results[agent.agent_name] = {
                    "status": "failed",
                    "error": str(e),
                }
                if conditions.get("skip_if_fail"):
                    skip_remaining = True
        
        return results

    @staticmethod
    def select_agents_for_vulnerability(
        vulnerability_type: str,
        severity: str | None = None,
    ) -> list[str]:
        """Intelligently select agents for a vulnerability type (Phase 7 feature).

        Uses vulnerability classification to automatically choose the right
        agents for remediation and verification.

        Args:
            vulnerability_type: Type of vulnerability (e.g., "sql_injection", "xss")
            severity: Optional severity level (e.g., "critical", "high")

        Returns:
            List of recommended agent names

        Example:
            agents = WorkflowComposer.select_agents_for_vulnerability(
                "sql_injection", "critical"
            )
            # Returns: ["PreProcessor", "VulnerabilityRemediator", "TestGenerator"]
        """
        # Base agents always included
        selected = ["PreProcessor"]
        
        # Add remediation agents
        selected.append("VulnerabilityRemediator")
        
        # Add verification agents
        selected.append("TestGenerator")
        
        # For critical vulnerabilities, add extra verification
        if severity == "critical":
            selected.append("TestExecutor")
            selected.append("TestOptimizer")
        
        # For specific vulnerability types, could add specialized agents
        if vulnerability_type in ["sql_injection", "command_injection"]:
            logger.debug(f"Selected specialized agents for {vulnerability_type}")
        
        logger.debug(f"Selected {len(selected)} agents for {vulnerability_type}")
        return selected

    @staticmethod
    async def compose_adaptive(
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Automatically compose workflow based on vulnerability analysis (Phase 7 feature).

        Uses context to determine:
        - Which agents to run
        - In what order
        - With what parallelism

        This enables intelligent routing: different vulnerabilities get different workflows.

        Args:
            context: Shared execution context with vulnerability info

        Returns:
            Combined results from optimal agent workflow

        Example:
            result = await WorkflowComposer.compose_adaptive(context)
        """
        vulnerability_type = context.get("vulnerability_type", "unknown")
        severity = context.get("severity", "medium")
        
        # Select appropriate agents
        agent_names = WorkflowComposer.select_agents_for_vulnerability(
            vulnerability_type, severity
        )
        
        # Get agent instances from registry
        agents = []
        for name in agent_names:
            agent = AgentRegistry.get_agent(name)
            if agent:
                agents.append(agent)
            else:
                logger.warning(f"Selected agent not found in registry: {name}")
        
        if not agents:
            logger.error("No agents available for adaptive composition")
            return {"status": "failed", "error": "No agents available"}
        
        # Choose composition strategy based on context
        if severity == "critical" and vulnerability_type in ["sql_injection", "rce"]:
            # For critical issues, use conditional composition with verification gates
            logger.debug("Using conditional composition for critical vulnerability")
            return await WorkflowComposer.compose_conditional(
                agents, context, {"skip_if_fail": True}
            )
        elif len(agents) > 2 and severity != "critical":
            # For multiple agents and non-critical, use sequential (safer)
            logger.debug("Using sequential composition for non-critical vulnerability")
            return await WorkflowComposer.compose_sequential(agents, context)
        else:
            # Default to sequential
            return await WorkflowComposer.compose_sequential(agents, context)
