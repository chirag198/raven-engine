"""System vulnerability mitigator (Phase 5-6).

Handles mitigation of system/network vulnerabilities discovered by Nmap.

Responsibilities:
- Analyze Nmap findings (open ports, services, versions)
- Generate hardening recommendations
- Suggest firewall/service configuration changes
- Create patch management plans
- Optionally run remediation commands on target via execution agent (with consent/dry run).
"""

from typing import Any

from src.common.agents.registry import AgentRegistry, WorkflowComposer
from src.common.execution import get_execution_agent
from src.common.execution.command_generator import generate_commands_from_remediation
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
                "target_facts": vulnerability_context.get("target_facts", None),  # Include target capabilities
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

            recommendations = remediation_result.get("recommendations", [])
            actions_taken = remediation_result.get("actions_taken", [])

            result = {
                "status": "success",
                "target": target,
                "mitigator_type": self.mitigator_type,
                "mitigator_variant": self.variant,
                "vulnerabilities_analyzed": vulnerabilities_analyzed,
                "vulnerabilities_mitigated": vulnerabilities_mitigated,
                "recommendations": recommendations,
                "actions_taken": actions_taken,
                "test_summary": test_result.get("test_summary", {}),
                "workflow_results": workflow_results,
            }

            # Generate commands and run via execution agent (dry run if no consent, live if consent)
            user_consent = kwargs.get("user_consent_to_execute", False)
            allow_dangerous = kwargs.get("allow_dangerous_actions", False)
            # Always generate commands; then run (dry_run when consent is False, live when True)
            commands = await generate_commands_from_remediation(
                recommendations=recommendations,
                actions_taken=actions_taken,
                target=target,
                nmap_results=context.get("nmap_results"),
                target_facts=context.get("target_facts"),  # Pass target capabilities to command generator
            )
            if commands:
                agent = get_execution_agent(container_name=target)
                dry_run = not user_consent
                exec_result = agent.run_commands(
                    commands=commands,
                    dry_run=dry_run,
                    allow_dangerous=allow_dangerous,
                )
                result["execution_output"] = [
                    {"cmd": o.get("cmd"), "stdout": o.get("stdout"), "stderr": o.get("stderr"), "success": o.get("success")}
                    for o in exec_result.output_per_command
                ]
                result["execution_success"] = exec_result.success
                result["rollback_performed"] = exec_result.rollback_performed
                result["rollback_output"] = exec_result.rollback_output
                result["execution_message"] = exec_result.message
                result["rollback_available"] = bool(any(c.get("rollback_cmd") for c in commands))
                result["commands_executed"] = commands
            else:
                result["execution_output"] = []
                result["execution_success"] = True
                result["rollback_available"] = False

            return result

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
