"""Job queuing and management for async operations.

Handles job submission to Redis, result storage, and status tracking.
Enables API to return immediately while work is processed asynchronously.
"""

import json
from datetime import datetime, timedelta
from enum import Enum
from typing import Any

import redis

from settings import Settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class JobStatus(str, Enum):
    """Job lifecycle states."""

    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobManager:
    """Manages job submission and tracking via Redis.

    Features:
    - Submit jobs to queue
    - Track job status
    - Store results with TTL
    - Retrieve completed results

    Job Structure:
    {
        "job_id": str,
        "type": str (mitigation, scan),
        "target": str,
        "status": JobStatus,
        "created_at": timestamp,
        "started_at": timestamp (optional),
        "completed_at": timestamp (optional),
        "result": dict (optional),
        "error": str (optional),
    }
    """

    def __init__(self):
        """Initialize job manager with Redis client."""
        self.settings = Settings()
        self.client: redis.Redis | None = None
        self._connect()

    def _connect(self) -> None:
        """Connect to Redis."""
        try:
            self.client = redis.from_url(
                self.settings.redis.connection_url,
                decode_responses=True,
            )
            # Test connection
            self.client.ping()
            logger.info("JobManager: Connected to Redis")
        except Exception as e:
            logger.error(f"JobManager: Failed to connect to Redis: {e}")
            self.client = None

    def _get_queue_key(self, job_type: str) -> str:
        """Get Redis queue key for a job type."""
        return f"{self.settings.tools.job_queue_prefix}:{job_type}:queue"

    def _get_job_key(self, job_id: str) -> str:
        """Get Redis key for a specific job."""
        return f"{self.settings.tools.job_queue_prefix}:job:{job_id}"

    def submit_job(
        self,
        job_id: str,
        job_type: str,
        target: str,
        payload: dict[str, Any],
    ) -> bool:
        """Submit a job to the queue.

        Args:
            job_id: Unique job identifier
            job_type: Type of job (mitigation, scan)
            target: Target to operate on
            payload: Additional job data

        Returns:
            True if submitted successfully, False otherwise
        """
        if not self.client:
            logger.warning("JobManager: Redis not available; cannot submit job")
            return False

        try:
            queue_key = self._get_queue_key(job_type)
            job_key = self._get_job_key(job_id)

            job_data = {
                "job_id": job_id,
                "type": job_type,
                "target": target,
                "status": JobStatus.QUEUED,
                "created_at": datetime.utcnow().isoformat(),
                "payload": json.dumps(payload),
            }

            # Store job metadata
            self.client.hset(job_key, mapping=job_data)
            self.client.expire(
                job_key,
                self.settings.tools.job_result_ttl_seconds,
            )

            # Add to queue
            self.client.rpush(queue_key, job_id)

            logger.info(f"JobManager: Submitted job {job_id} (type: {job_type})")
            return True

        except Exception as e:
            logger.error(f"JobManager: Failed to submit job {job_id}: {e}")
            return False

    def set_processing(self, job_id: str) -> bool:
        """Mark job as processing.

        Args:
            job_id: Job identifier

        Returns:
            True if updated successfully
        """
        if not self.client:
            return False

        try:
            job_key = self._get_job_key(job_id)
            self.client.hset(
                job_key,
                mapping={
                    "status": JobStatus.PROCESSING,
                    "started_at": datetime.utcnow().isoformat(),
                },
            )
            logger.debug(f"JobManager: Set job {job_id} to processing")
            return True
        except Exception as e:
            logger.error(f"JobManager: Failed to set job {job_id} processing: {e}")
            return False

    def set_completed(
        self,
        job_id: str,
        result: dict[str, Any],
    ) -> bool:
        """Mark job as completed with result.

        Args:
            job_id: Job identifier
            result: Job result data

        Returns:
            True if updated successfully
        """
        if not self.client:
            return False

        try:
            job_key = self._get_job_key(job_id)
            self.client.hset(
                job_key,
                mapping={
                    "status": JobStatus.COMPLETED,
                    "completed_at": datetime.utcnow().isoformat(),
                    "result": json.dumps(result),
                },
            )
            logger.info(f"JobManager: Job {job_id} completed")
            return True
        except Exception as e:
            logger.error(f"JobManager: Failed to set job {job_id} completed: {e}")
            return False

    def set_failed(
        self,
        job_id: str,
        error: str,
    ) -> bool:
        """Mark job as failed with error.

        Args:
            job_id: Job identifier
            error: Error message

        Returns:
            True if updated successfully
        """
        if not self.client:
            return False

        try:
            job_key = self._get_job_key(job_id)
            self.client.hset(
                job_key,
                mapping={
                    "status": JobStatus.FAILED,
                    "completed_at": datetime.utcnow().isoformat(),
                    "error": error,
                },
            )
            logger.error(f"JobManager: Job {job_id} failed: {error}")
            return True
        except Exception as e:
            logger.error(f"JobManager: Failed to set job {job_id} failed: {e}")
            return False

    def get_job_status(self, job_id: str) -> dict[str, Any] | None:
        """Get job status and info.

        Args:
            job_id: Job identifier

        Returns:
            Job data dict, or None if not found
        """
        if not self.client:
            return None

        try:
            job_key = self._get_job_key(job_id)
            job_data = self.client.hgetall(job_key)
            return job_data if job_data else None
        except Exception as e:
            logger.error(f"JobManager: Failed to get job {job_id} status: {e}")
            return None

    def get_queue_status(self, job_type: str) -> dict[str, Any]:
        """Get queue statistics.

        Args:
            job_type: Type of job queue

        Returns:
            Queue statistics
        """
        if not self.client:
            return {"available": False}

        try:
            queue_key = self._get_queue_key(job_type)
            queue_length = self.client.llen(queue_key)
            return {
                "available": True,
                "job_type": job_type,
                "queue_length": queue_length,
            }
        except Exception as e:
            logger.error(f"JobManager: Failed to get queue status: {e}")
            return {"available": False, "error": str(e)}

    def is_healthy(self) -> dict[str, Any]:
        """Check health of JobManager and Redis connection.

        Returns:
            Dictionary with health status and details
        """
        if not self.client:
            return {
                "healthy": False,
                "redis_connected": False,
                "reason": "Redis client not initialized",
            }

        try:
            # Test Redis connection
            self.client.ping()
            return {
                "healthy": True,
                "redis_connected": True,
                "job_queue_available": True,
            }
        except Exception as e:
            logger.warning(f"JobManager: Health check failed: {e}")
            return {
                "healthy": False,
                "redis_connected": False,
                "reason": str(e),
            }


# Global singleton
_job_manager_instance: JobManager | None = None


def get_job_manager() -> JobManager:
    """Get or create global job manager singleton.

    Returns:
        Global JobManager instance
    """
    global _job_manager_instance
    if _job_manager_instance is None:
        _job_manager_instance = JobManager()
    return _job_manager_instance
