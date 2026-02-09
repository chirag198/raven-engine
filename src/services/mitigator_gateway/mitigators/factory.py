"""Factory for creating mitigator instances.

Follows same pattern as ScannerFactory for consistency.
Routes mitigation types to appropriate concrete mitigator implementation.

Extensibility: Add new mitigators by:
1. Create concrete mitigator class extending BaseMitigator
2. Add one line to this factory
"""

from src.services.mitigator_gateway.mitigators.base import BaseMitigator
from src.services.mitigator_gateway.mitigators.system_mitigator import SystemMitigator
from src.services.mitigator_gateway.mitigators.web_mitigator import WebMitigator
from src.services.mitigator_gateway.mitigators.api_mitigator import APIMitigator
from src.utils.logger import get_logger

logger = get_logger(__name__)


class MitigatorFactory:
    """Factory for creating mitigator instances.

    Maps mitigation types to concrete mitigator classes.
    Supports extensibility: add new types without modifying API.
    """

    @staticmethod
    def get_mitigator(mitigator_type: str) -> BaseMitigator:
        """Get mitigator instance for a given type.

        Args:
            mitigator_type: Type of mitigator (system, web, api, etc.)

        Returns:
            Concrete mitigator instance ready to use

        Raises:
            ValueError: If mitigator_type is not recognized
        """
        mitigator_type = mitigator_type.lower()

        # System mitigators: OS/service hardening, patches
        if mitigator_type in ("system", "system-quick", "system-full"):
            logger.debug(
                f"Creating SystemMitigator for type: {mitigator_type}"
            )
            return SystemMitigator(variant=mitigator_type)

        # Web mitigators: Web app vulnerabilities, WAF rules
        if mitigator_type == "web":
            logger.debug(f"Creating WebMitigator for type: {mitigator_type}")
            return WebMitigator()

        # API mitigators: API security, rate limiting, auth
        if mitigator_type == "api":
            logger.debug(f"Creating APIMitigator for type: {mitigator_type}")
            return APIMitigator()

        # Unknown type
        logger.error(f"Unknown mitigator type: {mitigator_type}")
        raise ValueError(
            f"Unknown mitigator type: {mitigator_type}. "
            f"Supported types: system, system-quick, system-full, web, api"
        )
