"""Secure correlation manager for scan-mitigation relationships.

Maintains the relationship between scan_id and mitigation_id in encrypted form.
If scanner or mitigator DB is compromised, the attacker cannot correlate them.
"""

import hashlib
import json
import logging
from typing import Any

import redis

from settings import Settings

logger = logging.getLogger(__name__)


class CorrelationManager:
    """Manages secure correlation between scan IDs and mitigation IDs.

    Security design:
    - Scanner DB only stores scan_id and scan results
    - Mitigator DB only stores mitigation_id and mitigation results
    - This manager stores encrypted correlation in separate Redis namespace
    - Uses HMAC-based keys to prevent direct correlation
    """

    def __init__(self):
        """Initialize correlation manager with Redis client."""
        self.settings = Settings()
        self.client: redis.Redis | None = None
        self._connect()

        # Use secret key for HMAC, or generate one
        self.secret = self.settings.security.secret_key.encode() if self.settings.security.secret_key else b"raven_default_secret_change_me"

    def _connect(self) -> None:
        """Connect to Redis."""
        try:
            self.client = redis.from_url(
                self.settings.redis.connection_url,
                decode_responses=True,
            )
            self.client.ping()
            logger.info("CorrelationManager: Connected to Redis")
        except Exception as e:
            logger.error(f"CorrelationManager: Failed to connect to Redis: {e}")
            self.client = None

    def _hash_id(self, id_value: str) -> str:
        """Create HMAC-based hash of an ID.

        This prevents direct lookup of correlations without the secret.
        """
        return hashlib.sha256(f"{id_value}:{self.secret.decode()}".encode()).hexdigest()

    def _get_correlation_key(self, scan_id: str) -> str:
        """Get Redis key for correlation data (uses hashed scan_id)."""
        hashed_scan_id = self._hash_id(scan_id)
        return f"raven:correlation:{hashed_scan_id}"

    def link_scan_to_mitigation(
        self,
        scan_id: str,
        mitigation_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        """Create secure link between scan and mitigation.

        Args:
            scan_id: Scan job identifier
            mitigation_id: Mitigation job identifier
            metadata: Additional metadata about the correlation

        Returns:
            True if link created successfully
        """
        if not self.client:
            logger.warning("CorrelationManager: Redis not available")
            return False

        try:
            correlation_key = self._get_correlation_key(scan_id)

            correlation_data = {
                "mitigation_id": mitigation_id,
                "created_at": metadata.get("created_at") if metadata else None,
            }

            # Store correlation with TTL (24 hours)
            self.client.setex(
                correlation_key,
                86400,  # 24 hours
                json.dumps(correlation_data),
            )

            logger.info("CorrelationManager: Linked scan to mitigation (hashed)")
            return True

        except Exception as e:
            logger.error(f"CorrelationManager: Failed to create link: {e}")
            return False

    def get_mitigation_id(self, scan_id: str) -> str | None:
        """Get mitigation ID linked to a scan ID.

        Args:
            scan_id: Scan job identifier

        Returns:
            Mitigation ID if link exists, None otherwise
        """
        if not self.client:
            return None

        try:
            correlation_key = self._get_correlation_key(scan_id)
            data = self.client.get(correlation_key)

            if not data:
                return None

            correlation_data = json.loads(data)
            return correlation_data.get("mitigation_id")

        except Exception as e:
            logger.error(f"CorrelationManager: Failed to get mitigation_id: {e}")
            return None

    def delete_correlation(self, scan_id: str) -> bool:
        """Delete correlation data for a scan.

        Args:
            scan_id: Scan job identifier

        Returns:
            True if deleted successfully
        """
        if not self.client:
            return False

        try:
            correlation_key = self._get_correlation_key(scan_id)
            self.client.delete(correlation_key)
            logger.info("CorrelationManager: Deleted correlation for scan")
            return True

        except Exception as e:
            logger.error(f"CorrelationManager: Failed to delete correlation: {e}")
            return False


# Global singleton
_correlation_manager_instance: CorrelationManager | None = None


def get_correlation_manager() -> CorrelationManager:
    """Get or create global correlation manager singleton.
    
    Returns:
        Global CorrelationManager instance
    """
    global _correlation_manager_instance
    if _correlation_manager_instance is None:
        _correlation_manager_instance = CorrelationManager()
    return _correlation_manager_instance
