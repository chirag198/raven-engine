"""Web application vulnerability mitigator (Phase 5-6).

Handles mitigation of web application vulnerabilities discovered by
web scanners (OWASP ZAP, Nikto, etc.).

Responsibilities:
- Analyze OWASP findings (SQLi, XSS, CSRF, etc.)
- Generate code fixes
- Suggest WAF rules
- Create security headers configuration

Phase 5-6 Update:
- Uses AgentRegistry for agent discovery
- Composes sequential workflows with WorkflowComposer
"""

from typing import Any

from src.common.agents.registry import AgentRegistry, WorkflowComposer
from src.services.mitigator_gateway.mitigators.base import BaseMitigator
from src.utils.logger import get_logger

logger = get_logger(__name__)


class WebMitigator(BaseMitigator):
    """Mitigates web application vulnerabilities.

    Handles:
    - SQL injection, XSS, CSRF attacks
    - Authentication and authorization flaws
    - Sensitive data exposure
    - Security misconfiguration
    - API security issues

    Agent Composition (Future - Phase 5+):
    - OWASPAnalyzer: Classify OWASP findings
    - WebFixGenerator: Generate code fixes
    - WAFRuleAgent: Generate WAF rules
    - SecurityHeaderAgent: Generate security headers
    - VerificationAgent: Validate fixes
    """

    @property
    def mitigator_type(self) -> str:
        """Return mitigator type."""
        return "web"

    @property
    def mitigator_name(self) -> str:
        """Return human-readable name."""
        return "Web Mitigator"

    def get_required_agents(self) -> list[str]:
        """Required agents for web mitigation (Phase 5-6)."""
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
        """Mitigate web application vulnerabilities using agent registry (Phase 5-6).

        Uses AgentRegistry to compose sequential workflow:
        1. PreProcessor: Analyze and prioritize vulnerabilities
        2. VulnerabilityRemediator: Generate code fixes and WAF rules
        3. TestGenerator: Create test cases for validation

        Args:
            target: URL or web application to mitigate
            vulnerability_context: Vulnerabilities from web scanner
            auto_fix: Whether to generate code patches
            **kwargs: Additional options

        Returns:
            Structured mitigation results
        """
        logger.info(f"Web mitigation for {target}")

        try:
            # Phase 5-6: Build agent workflow from registry
            agents = []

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

            context = {
                "target": target,
                "vulnerability_type": "web",
                "vulnerabilities": vulnerability_context.get("vulnerabilities", []),
                "web_scan_results": vulnerability_context.get("results", {}),
                "auto_fix": auto_fix,
            }

            logger.debug(f"Processing {len(context['vulnerabilities'])} web vulnerabilities")

            workflow_results = await WorkflowComposer.compose_sequential(
                agents, context
            )

            preprocess_result = workflow_results.get("PreProcessor", {})
            remediation_result = workflow_results.get("VulnerabilityRemediator", {})
            test_result = workflow_results.get("TestGenerator", {})

            vulnerabilities_analyzed = preprocess_result.get(
                "analyzed_vulnerabilities", len(context["vulnerabilities"])
            )
            vulnerabilities_mitigated = len(remediation_result.get("actions_taken", []))

            return {
                "status": "success",
                "target": target,
                "mitigator_type": self.mitigator_type,
                "vulnerabilities_analyzed": vulnerabilities_analyzed,
                "vulnerabilities_mitigated": vulnerabilities_mitigated,
                "recommendations": remediation_result.get("recommendations", []),
                "actions_taken": remediation_result.get("actions_taken", []),
                "test_summary": test_result.get("test_summary", {}),
                "workflow_results": workflow_results,
            }

        except Exception as e:
            logger.error(f"Web mitigation failed for {target}: {e}", exc_info=True)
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
