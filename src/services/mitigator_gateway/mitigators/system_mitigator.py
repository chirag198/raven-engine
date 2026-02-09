"""System vulnerability mitigator (Phase 5-6).

Handles mitigation of system/network vulnerabilities discovered by Nmap.

Responsibilities:
- Analyze Nmap findings (open ports, services, versions)
- Generate hardening recommendations
- Suggest firewall/service configuration changes
- Create patch management plans

Phase 5-6 Update:
- Uses AgentRegistry for agent discovery
- Composes sequential workflows with WorkflowComposer
- No backward compatibility required per user request
- Direct registry queries replace direct agent calls
"""

from typing import Any

from src.common.agents.registry import AgentRegistry, WorkflowComposer
from src.services.mitigator_gateway.mitigators.base import BaseMitigator
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SystemMitigator(BaseMitigator):
    """Mitigates system-level vulnerabilities.

    Handles:
    - Open ports and exposed services
    - Outdated software and missing patches
    - Service hardening recommendations
    - Firewall and network configuration

    Agent Composition (Future - Phase 5+):
    - SystemAnalyzer: Classify Nmap findings by severity
    - SystemHardeningAgent: Generate OS/service hardening
    - ServiceConfigAgent: Generate service-specific configs
    - FirewallAgent: Generate firewall rules
    - VerificationAgent: Validate proposed changes
    """

    def __init__(self, variant: str = "system-quick"):
        """Initialize system mitigator.

        Args:
            variant: Mitigation variant (quick, full) affecting scope
        """
        self.variant = variant.lower()

    @property
    def mitigator_type(self) -> str:
        """Return mitigator type."""
        return "system"

    @property
    def mitigator_name(self) -> str:
        """Return human-readable name."""
        return f"System Mitigator ({self.variant})"

    def get_required_agents(self) -> list[str]:
        """Required agents for system mitigation (Phase 5-6)."""
        return [
            "PreProcessor",
            "VulnerabilityRemediator",
            "TestGenerator",
        ]

    async def mitigate(
        self,
        target: str,
        vulnerability_context: dict[str, Any],
        auto_fix: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Mitigate system vulnerabilities using agent registry (Phase 5-6).

        Uses AgentRegistry to compose sequential workflow:
        1. PreProcessor: Analyze and prioritize vulnerabilities
        2. VulnerabilityRemediator: Generate mitigation strategies
        3. TestGenerator: Create test cases for validation

        Args:
            target: System/hostname to mitigate
            vulnerability_context: Vulnerabilities from Nmap scan
            auto_fix: Whether to generate/apply patches
            **kwargs: Additional options

        Returns:
            Structured mitigation results
        """
        logger.info(f"System mitigation for {target} (variant: {self.variant})")

        try:
            # Phase 5-6: Build agent workflow dynamically from registry
            agents = []

            # Get required agents from registry
            preprocessor = AgentRegistry.get_agent("PreProcessor")
            remediator = AgentRegistry.get_agent("VulnerabilityRemediator")
            test_generator = AgentRegistry.get_agent("TestGenerator")

            if not preprocessor or not remediator:
                logger.error("Required agents not available in registry")
                return {
                    "status": "failed",
                    "target": target,
                    "mitigator_type": self.mitigator_type,
                    "error": "Required agents not registered",
                    "vulnerabilities_analyzed": 0,
                    "vulnerabilities_mitigated": 0,
                    "recommendations": [],
                    "actions_taken": [],
                }

            agents.append(preprocessor)
            agents.append(remediator)
            if test_generator:
                agents.append(test_generator)

            # Prepare context for workflow
            context = {
                "target": target,
                "vulnerability_type": "system",
                "vulnerabilities": vulnerability_context.get("vulnerabilities", []),
                "nmap_results": vulnerability_context.get("results", {}),
                "auto_fix": auto_fix,
                "variant": self.variant,
            }

            logger.debug(
                f"Processing {len(context['vulnerabilities'])} vulnerabilities "
                f"through {len(agents)} agents"
            )

            # Compose and execute sequential workflow
            workflow_results = await WorkflowComposer.compose_sequential(
                agents, context
            )

            # Extract results from each agent
            preprocess_result = workflow_results.get("PreProcessor", {})
            remediation_result = workflow_results.get("VulnerabilityRemediator", {})
            test_result = workflow_results.get("TestGenerator", {})

            vulnerabilities_analyzed = preprocess_result.get(
                "analyzed_vulnerabilities", len(context["vulnerabilities"])
            )
            vulnerabilities_mitigated = len(
                remediation_result.get("actions_taken", [])
            )

            return {
                "status": "success",
                "target": target,
                "mitigator_type": self.mitigator_type,
                "mitigator_variant": self.variant,
                "vulnerabilities_analyzed": vulnerabilities_analyzed,
                "vulnerabilities_mitigated": vulnerabilities_mitigated,
                "recommendations": remediation_result.get("recommendations", []),
                "actions_taken": remediation_result.get("actions_taken", []),
                "test_summary": test_result.get("test_summary", {}),
                "workflow_results": workflow_results,
            }

        except Exception as e:
            logger.error(f"System mitigation failed for {target}: {e}", exc_info=True)
            return {
                "status": "failed",
                "target": target,
                "mitigator_type": self.mitigator_type,
                "error": str(e),
                "vulnerabilities_analyzed": 0,
                "vulnerabilities_mitigated": 0,
                "recommendations": [],
                "actions_taken": [],
            }
