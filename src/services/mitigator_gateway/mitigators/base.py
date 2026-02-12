"""Abstract base class for all mitigators.

Mitigators follow the same pattern as Scanners:
1. Receive target + vulnerability context
2. Execute mitigation logic (via existing agents)
3. Return structured results with recommendations and actions

Phase 1-4: Agents called directly (no changes to existing agent code)
Phase 5+: Agents composed via AgentRegistry (prepared but unused now)
"""

from abc import ABC, abstractmethod
from typing import Any

from src.utils.logger import get_logger

logger = get_logger(__name__)


class BaseMitigator(ABC):
    """Abstract base for all mitigator implementations.

    Mitigators orchestrate agents to:
    - Analyze vulnerabilities from scan results
    - Generate remediation recommendations
    - Execute fixes (if auto_fix enabled)
    - Return detailed analysis and actions
    """

    @property
    @abstractmethod
    def mitigator_type(self) -> str:
        """Get type of mitigator (e.g., 'system', 'web', 'api').
        
        Returns:
            String identifier for this mitigator type
        """
        pass

    @property
    @abstractmethod
    def mitigator_name(self) -> str:
        """Get human-readable name for this mitigator.
        
        Returns:
            Display name (e.g., 'System Mitigator')
        """
        pass

    @abstractmethod
    async def mitigate(
        self,
        target: str,
        vulnerability_context: dict[str, Any],
        auto_fix: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Execute mitigation workflow.

        Args:
            target: Target to mitigate (system name, URL, etc.)
            vulnerability_context: Vulnerabilities from scan results
            auto_fix: Whether to auto-apply fixes if possible
            **kwargs: Additional options including:
                user_consent_to_execute (bool): if True, run commands on target; else dry run.
                allow_dangerous_actions (bool): if True, allow blocked commands (e.g. firewall).

        Returns:
            Dictionary with structure:
            {
                "status": "success|partial|failed",
                "target": str,
                "vulnerabilities_analyzed": int,
                "vulnerabilities_mitigated": int,
                "recommendations": list[dict],
                "actions_taken": list[dict],
                "detailed_analysis": dict,
            }
        """
        pass

    def get_required_agents(self) -> list[str]:
        """Declare what agents this mitigator needs.

        Used for:
        - Phase 1-4: Documentation only
        - Phase 5+: Registry-based agent selection
        - Phase 7+: Dynamic workflow composition

        Returns:
            List of agent names this mitigator requires
        """
        return []

    async def _invoke_agent(
        self,
        agent_name: str,
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Invoke an agent with given context.

        Phase 1-4: Direct agent calls (no registry)
        Phase 5+: Will query registry and compose dynamically

        Args:
            agent_name: Name of agent to invoke
            context: Shared execution context

        Returns:
            Agent output merged into workflow context
        """
        # Phase 1-4: This will be overridden in concrete mitigators
        # to call existing agents directly
        raise NotImplementedError(
            f"Agent '{agent_name}' not implemented in {self.__class__.__name__}"
        )
