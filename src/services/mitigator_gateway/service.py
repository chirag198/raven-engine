"""Service abstraction layer for mitigation operations.

Mirrors ScanService pattern for consistency. Provides high-level interface
to mitigation subsystem, decoupling API from implementation.

Both Scanner and Mitigator inherit from BaseOperationService to ensure
consistent behavior across the platform.
"""

import asyncio
import logging
from typing import Any

from settings import Settings
from src.services.base_service import BaseOperationService
from src.services.mitigator_gateway.mitigators.factory import MitigatorFactory
from src.utils.logger import get_logger

logger = get_logger(__name__)
config = Settings()


class MitigationService(BaseOperationService):
    """Service abstraction for mitigation operations.

    Provides a high-level interface to the mitigation subsystem, handling
    mitigator initialization, validation, and error handling.

    This class acts as a gateway between API endpoints and mitigator
    implementations, allowing mitigators to be swapped or modified without
    affecting the API layer.

    Supported mitigation types:
    - system: OS/service hardening, patch management
    - web: Web app vulnerability fixes, WAF rules, API security
    - api: API security, rate limiting, authentication
    """

    # Supported mitigation types by category
    SYSTEM_MITIGATIONS = ("system", "system-quick", "system-full")
    WEB_MITIGATIONS = ("web",)
    API_MITIGATIONS = ("api",)
    ALL_MITIGATION_TYPES = SYSTEM_MITIGATIONS + WEB_MITIGATIONS + API_MITIGATIONS

    @classmethod
    def is_valid_mitigation_type(cls, mitigation_type: str) -> bool:
        """Check if a mitigation type is supported.

        Args:
            mitigation_type: The mitigation type to validate.

        Returns:
            True if the mitigation type is supported, False otherwise.
        """
        return mitigation_type.lower() in cls.ALL_MITIGATION_TYPES

    @classmethod
    def get_supported_types(cls) -> tuple[str, ...]:
        """Return tuple of all supported mitigation types.

        Returns:
            Tuple of supported mitigation type strings
        """
        return cls.ALL_MITIGATION_TYPES

    @classmethod
    def is_valid_operation_type(cls, operation_type: str) -> bool:
        """Check if operation type is supported (BaseOperationService interface).

        Args:
            operation_type: The operation type to validate.

        Returns:
            True if supported, False otherwise.
        """
        return cls.is_valid_mitigation_type(operation_type)

    @classmethod
    async def execute_mitigation(
        cls,
        mitigation_type: str,
        target: str,
        vulnerability_context: dict[str, Any],
        auto_fix: bool = False,
        user_consent_to_execute: bool = False,
        allow_dangerous_actions: bool = False,
        timeout: int | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Execute a mitigation operation.

        Args:
            mitigation_type: Type of mitigation (system, web, api).
            target: Target to mitigate (system name, URL, API endpoint).
            vulnerability_context: Vulnerabilities from scan results.
            auto_fix: Whether to auto-apply fixes (if permitted).
            user_consent_to_execute: If True, run remediation commands on target;
                if False, dry run (run in container and return output with disclaimer).
            allow_dangerous_actions: If True, allow commands that would otherwise be
                blocked (e.g. firewall disable, OS file delete). Requires explicit user consent.
            timeout: Maximum time in seconds for mitigation to complete. If None, uses
                configured default from settings.
            **kwargs: Additional mitigator-specific options.

        Returns:
            Mitigation results dictionary with recommendations, actions, and optionally
            execution output and rollback info when commands are run.

        Raises:
            ValueError: If mitigation_type is not supported.
            asyncio.TimeoutError: If mitigation exceeds timeout.
            Exception: If mitigation execution fails.
        """
        logger.info(f"Executing {mitigation_type} mitigation on {target}")
        
        # Use configured timeout if not specified
        if timeout is None:
            timeout = config.timeouts.mitigation_timeout

        # Validate mitigation type
        if not cls.is_valid_mitigation_type(mitigation_type):
            logger.error(f"Invalid mitigation type: {mitigation_type}")
            raise ValueError(
                f"Invalid mitigation type: {mitigation_type}. "
                f"Supported types: {', '.join(cls.ALL_MITIGATION_TYPES)}"
            )

        # Get mitigator and execute (pass consent flags for execution agent)
        try:
            mitigator = MitigatorFactory.get_mitigator(mitigation_type)
            logger.debug(f"Using mitigator: {mitigator.__class__.__name__}")

            # Execute with timeout
            result = await asyncio.wait_for(
                mitigator.mitigate(
                    target=target,
                    vulnerability_context=vulnerability_context,
                    auto_fix=auto_fix,
                    user_consent_to_execute=user_consent_to_execute,
                    allow_dangerous_actions=allow_dangerous_actions,
                    **kwargs,
                ),
                timeout=timeout,
            )

            logger.info(f"✅ {mitigation_type} mitigation completed successfully")
            return result
        except asyncio.TimeoutError:
            logger.error(f"❌ {mitigation_type} mitigation timed out after {timeout}s")
            return {
                "status": "error",
                "error": f"Mitigation timed out after {timeout} seconds",
                "target": target,
                "mitigation_type": mitigation_type,
            }
        except Exception as e:
            logger.error(f"❌ {mitigation_type} mitigation failed: {e}", exc_info=True)
            raise

    @classmethod
    def execute(
        cls,
        operation_type: str,
        target: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Execute a mitigation operation (BaseOperationService interface).

        This is provided for interface compliance but async_execute_mitigation
        should be preferred.

        Args:
            operation_type: Type of mitigation.
            target: Target to mitigate.
            **kwargs: Additional operation-specific options.

        Returns:
            Mitigation results.

        Raises:
            ValueError: If operation_type not supported.
            Exception: If execution fails.
        """
        raise RuntimeError(
            "Use execute_mitigation() instead. Mitigation is async; use await."
        )
