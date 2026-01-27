#!/usr/bin/env python3
"""
Redis Client for Pinger Service
Handles all Redis operations for request processing using LIST-based queues
"""

import json
import logging
import os
import ssl
import uuid
from datetime import datetime
from typing import Any

import redis

logger = logging.getLogger(__name__)

DEFAULT_REDIS_HOST = "redis-12531.crce206.ap-south-1-1.ec2.cloud.redislabs.com"
DEFAULT_REDIS_PORT = 12531
DEFAULT_REDIS_USER = "default"
DEFAULT_REDIS_PASSWORD = "Xk2rIW96T8ag95bsyV4q8HsnvWg4tZXL"
DEFAULT_USE_SSL = False
BOOLEAN_TRUE = {"1", "true", "yes", "on"}


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in BOOLEAN_TRUE


class RedisClient:
    """
    Redis client using LIST-based queues for request management.

    Queue Structure:
    - requests:queued      - LIST of requests waiting to be processed
    - requests:processing  - LIST of requests currently being scanned
    - requests:completed   - LIST of completed requests with results
    - requests:failed      - LIST of failed requests with error info
    - requests:metrics     - HASH containing scan metrics
    """

    # Queue names (folder:subfolder pattern for Redis Insight)
    QUEUE_QUEUED = "requests:queued:"
    QUEUE_PROCESSING = "requests:processing:"
    QUEUE_COMPLETED = "requests:completed:"
    QUEUE_FAILED = "requests:failed:"
    METRICS_KEY = "requests:metrics:"

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        db: int | None = None,
        username: str | None = None,
        password: str | None = None,
        use_ssl: bool | None = None,
    ):
        # Use environment variables, then defaults
        self.host = host or os.getenv("REDIS_HOST", DEFAULT_REDIS_HOST)
        self.port = int(
            port if port is not None else os.getenv("REDIS_PORT", DEFAULT_REDIS_PORT)
        )
        self.db = int(db if db is not None else os.getenv("REDIS_DB", 0))
        self.username = (
            username
            if username is not None
            else os.getenv("REDIS_USER", DEFAULT_REDIS_USER)
        )
        self.password = (
            password
            if password is not None
            else os.getenv("REDIS_PASSWORD", DEFAULT_REDIS_PASSWORD)
        )
        self.use_ssl = (
            use_ssl
            if use_ssl is not None
            else _as_bool(os.getenv("REDIS_USE_SSL"), DEFAULT_USE_SSL)
        )
        self.ssl_cert_reqs = os.getenv("REDIS_SSL_CERT_REQS", "none")

        self.client: redis.Redis | None = None
        self.TTL_48_HOURS = 48 * 60 * 60
        self.connect()

    @staticmethod
    def _looks_like_tls_error(error: Exception) -> bool:
        msg = str(error).lower()
        return any(
            token in msg
            for token in (
                "wrong version number",
                "ssl: unknown protocol",
                "ssl routines",
                "handshake failure",
                "tls",
            )
        )

    def _resolve_ssl_cert_reqs(self) -> int:
        value = (self.ssl_cert_reqs or "").strip().lower()
        if value in {"none", "false", "0", "off"}:
            return ssl.CERT_NONE
        if value in {"optional", "request"}:
            return ssl.CERT_OPTIONAL
        return ssl.CERT_REQUIRED

    def _connection_kwargs(self, force_ssl: bool | None = None) -> dict[str, Any]:
        use_ssl = self.use_ssl if force_ssl is None else force_ssl
        kwargs: dict[str, Any] = {
            "host": self.host,
            "port": self.port,
            "db": self.db,
            "decode_responses": True,
            "socket_connect_timeout": 10,
            "socket_timeout": 10,
        }
        if self.username:
            kwargs["username"] = self.username
        if self.password:
            kwargs["password"] = self.password
        if use_ssl:
            kwargs["ssl"] = True
            kwargs["ssl_cert_reqs"] = self._resolve_ssl_cert_reqs()
        return kwargs

    def connect(self) -> bool:
        attempt_use_ssl = self.use_ssl
        allow_fallback = attempt_use_ssl

        for attempt in range(5):
            try:
                self.client = redis.Redis(**self._connection_kwargs(attempt_use_ssl))
                self.client.ping()
                self.use_ssl = attempt_use_ssl
                logger.info(
                    "✅ Connected to Redis at %s:%s (db=%s, ssl=%s)",
                    self.host,
                    self.port,
                    self.db,
                    self.use_ssl,
                )

                # Debug: List all keys to verify connection
                self._debug_list_keys()

                return True
            except Exception as exc:
                if (
                    attempt_use_ssl
                    and allow_fallback
                    and self._looks_like_tls_error(exc)
                ):
                    logger.warning(
                        "TLS handshake failed (%s). Retrying without TLS...", exc
                    )
                    attempt_use_ssl = False
                    allow_fallback = False
                    continue

                logger.warning(
                    "Redis connection attempt %s/5 failed: %s", attempt + 1, exc
                )

        logger.error(
            "❌ Failed to connect to Redis after 5 attempts (host=%s, port=%s, ssl=%s)",
            self.host,
            self.port,
            self.use_ssl,
        )
        self.client = None
        return False

    def _debug_list_keys(self) -> None:
        """Debug method to list all keys in Redis"""
        if not self.client:
            return
        try:
            # Get all keys matching requests:*
            keys = self.client.keys("requests:*")
            logger.info(
                "🔍 DEBUG: Found %d keys matching 'requests:*': %s", len(keys), keys
            )

            # Check each queue
            for queue in [
                self.QUEUE_QUEUED,
                self.QUEUE_PROCESSING,
                self.QUEUE_COMPLETED,
                self.QUEUE_FAILED,
            ]:
                queue_type = self.client.type(queue)
                if queue_type == "list":
                    length = self.client.llen(queue)
                    logger.info(
                        "🔍 DEBUG: Queue '%s' (type=%s) has %d items",
                        queue,
                        queue_type,
                        length,
                    )
                elif queue_type == "none":
                    logger.info("🔍 DEBUG: Queue '%s' does not exist", queue)
                else:
                    logger.info(
                        "🔍 DEBUG: Key '%s' has unexpected type: %s", queue, queue_type
                    )

        except Exception as exc:
            logger.error("🔍 DEBUG: Failed to list keys: %s", exc)

    def is_connected(self) -> bool:
        if not self.client:
            return False
        try:
            self.client.ping()
            return True
        except Exception:
            return False

    # ==================== QUEUE OPERATIONS ====================

    def get_queue_length(self, queue_name: str) -> int:
        """Get the length of a queue"""
        if not self.client:
            logger.error("Redis client not connected")
            return 0
        try:
            length = self.client.llen(queue_name)
            logger.debug("Queue '%s' length: %d", queue_name, length)
            return length
        except Exception as exc:
            logger.error("Failed to get queue length for %s: %s", queue_name, exc)
            return 0

    def get_queued_requests(self) -> list[dict[str, Any]]:
        """Get all requests from the queued queue (non-destructive peek)"""
        if not self.client:
            return []
        try:
            items = self.client.lrange(self.QUEUE_QUEUED, 0, -1)
            logger.info("📋 Found %d items in %s", len(items), self.QUEUE_QUEUED)
            results = []
            for item in items:
                try:
                    payload = json.loads(item)
                    results.append(payload)
                except json.JSONDecodeError as exc:
                    logger.error("Failed to parse queued request: %s", exc)
            return results
        except Exception as exc:
            logger.error("Failed to get queued requests: %s", exc)
            return []

    def pop_queued_request(self) -> dict[str, Any] | None:
        """Pop a single request from the queued queue (FIFO - from right)"""
        if not self.client:
            logger.error("Redis client not connected, cannot pop request")
            return None
        try:
            # First check how many items are in the queue
            queue_length = self.client.llen(self.QUEUE_QUEUED)
            logger.info(
                "📥 Checking queue '%s' - current length: %d",
                self.QUEUE_QUEUED,
                queue_length,
            )

            if queue_length == 0:
                return None

            # Use RPOP to get from the end (FIFO order if pushed with LPUSH)
            raw = self.client.rpop(self.QUEUE_QUEUED)

            if raw is None:
                logger.debug("RPOP returned None")
                return None

            logger.info(
                "📥 Popped raw data: %s...", raw[:100] if len(raw) > 100 else raw
            )

            request = json.loads(raw)

            # Ensure request has an ID
            if "id" not in request:
                request["id"] = str(uuid.uuid4())

            # Normalize field names (handle both snake_case and camelCase)
            request = self._normalize_request(request)

            # Set status to processing
            request["status"] = "processing"
            request["processing_started"] = datetime.utcnow().isoformat()

            logger.info(
                "✅ Successfully popped request ID: %s, target: %s",
                request.get("id"),
                request.get("target"),
            )

            return request

        except json.JSONDecodeError as exc:
            logger.error("Failed to parse queued request JSON: %s", exc)
            return None
        except Exception as exc:
            logger.error("Failed to pop queued request: %s", exc)
            return None

    def _normalize_request(self, request: dict[str, Any]) -> dict[str, Any]:
        """Normalize request field names to handle both snake_case and camelCase"""
        normalized = dict(request)

        # Map snake_case to camelCase (prefer camelCase internally)
        field_mapping = {
            "scan_type": "scanType",
            "user_id": "userId",
            "project_id": "projectId",
            "auth_token": "authToken",
            "sql_path": "sqlPath",
            "custom_files": "customFiles",
        }

        for snake, camel in field_mapping.items():
            if snake in normalized and camel not in normalized:
                normalized[camel] = normalized[snake]
            # Keep both versions for compatibility
            if camel in normalized and snake not in normalized:
                normalized[snake] = normalized[camel]

        return normalized

    def push_to_processing(self, request: dict[str, Any]) -> bool:
        """Push a request to the processing queue"""
        if not self.client:
            return False
        try:
            request["status"] = "processing"
            if "processing_started" not in request:
                request["processing_started"] = datetime.utcnow().isoformat()

            self.client.lpush(self.QUEUE_PROCESSING, json.dumps(request))
            logger.info(
                "🔄 Pushed request %s to processing queue", request.get("id", "unknown")
            )
            return True
        except Exception as exc:
            logger.error("Failed to push to processing queue: %s", exc)
            return False

    def remove_from_processing(self, request_id: str) -> bool:
        """Remove a specific request from the processing queue"""
        if not self.client:
            return False
        try:
            items = self.client.lrange(self.QUEUE_PROCESSING, 0, -1)
            for item in items:
                try:
                    payload = json.loads(item)
                    if payload.get("id") == request_id:
                        self.client.lrem(self.QUEUE_PROCESSING, 1, item)
                        return True
                except json.JSONDecodeError:
                    continue
            return False
        except Exception as exc:
            logger.error("Failed to remove from processing queue: %s", exc)
            return False

    def push_to_completed(
        self, request: dict[str, Any], results: dict[str, Any]
    ) -> bool:
        """Push a completed request with results to the completed queue"""
        if not self.client:
            return False
        try:
            request_id = request.get("id", str(uuid.uuid4()))

            processing_time = self._calculate_processing_time(request)

            completed_request = {
                **request,
                "status": "completed",
                "completed_at": datetime.utcnow().isoformat(),
                "processing_time_seconds": processing_time,
                "scan_results": results,
            }

            self.remove_from_processing(request_id)

            self.client.lpush(self.QUEUE_COMPLETED, json.dumps(completed_request))

            self._update_metrics(completed_request, "completed")

            logger.info("✅ Pushed request %s to completed queue", request_id)
            return True
        except Exception as exc:
            logger.error("Failed to push to completed queue: %s", exc)
            return False

    def push_to_failed(
        self, request: dict[str, Any], error: str, error_type: str = "unknown"
    ) -> bool:
        """Push a failed request to the failed queue"""
        if not self.client:
            return False
        try:
            request_id = request.get("id", str(uuid.uuid4()))

            processing_time = self._calculate_processing_time(request)

            failed_request = {
                **request,
                "status": "failed",
                "failed_at": datetime.utcnow().isoformat(),
                "processing_time_seconds": processing_time,
                "error": error,
                "error_type": error_type,
            }

            self.remove_from_processing(request_id)

            self.client.lpush(self.QUEUE_FAILED, json.dumps(failed_request))

            self._update_metrics(failed_request, "failed")

            logger.warning(
                "❌ Pushed request %s to failed queue: %s", request_id, error
            )
            return True
        except Exception as exc:
            logger.error("Failed to push to failed queue: %s", exc)
            return False

    def _calculate_processing_time(self, request: dict[str, Any]) -> float:
        """Calculate processing time in seconds"""
        try:
            started = request.get("processing_started")
            if started:
                start_dt = datetime.fromisoformat(started.replace("Z", "+00:00"))
                return (
                    datetime.utcnow() - start_dt.replace(tzinfo=None)
                ).total_seconds()
        except Exception:
            pass
        return 0.0

    # ==================== METRICS OPERATIONS ====================

    def _update_metrics(self, request: dict[str, Any], status: str) -> None:
        """Update scan metrics in requests:metrics"""
        if not self.client:
            return
        try:
            today = datetime.utcnow().strftime("%Y-%m-%d")
            scan_type = request.get("scanType", request.get("scan_type", "unknown"))

            self.client.hincrby(self.METRICS_KEY, f"total_scans:{today}", 1)
            self.client.hincrby(
                self.METRICS_KEY, f"scans_by_type:{scan_type}:{today}", 1
            )

            if status == "completed":
                self.client.hincrby(self.METRICS_KEY, f"successful_scans:{today}", 1)

                vulns = request.get("scan_results", {}).get("vulnerabilities", [])
                if vulns:
                    self.client.hincrby(
                        self.METRICS_KEY, f"total_vulnerabilities:{today}", len(vulns)
                    )

                    for vuln in vulns:
                        severity = vuln.get("severity", "unknown").lower()
                        self.client.hincrby(
                            self.METRICS_KEY, f"vulns_{severity}:{today}", 1
                        )

                processing_time = request.get("processing_time_seconds", 0)
                self.client.hincrbyfloat(
                    self.METRICS_KEY, f"total_processing_time:{today}", processing_time
                )

            elif status == "failed":
                self.client.hincrby(self.METRICS_KEY, f"failed_scans:{today}", 1)
                error_type = request.get("error_type", "unknown")
                self.client.hincrby(
                    self.METRICS_KEY, f"failures_by_type:{error_type}:{today}", 1
                )

            self.client.hset(
                self.METRICS_KEY, "last_activity", datetime.utcnow().isoformat()
            )
            self.client.expire(self.METRICS_KEY, 30 * 24 * 60 * 60)

        except Exception as exc:
            logger.error("Failed to update metrics: %s", exc)

    def get_metrics(self) -> dict[str, Any]:
        """Get all metrics from requests:metrics"""
        if not self.client:
            return {}
        try:
            metrics = self.client.hgetall(self.METRICS_KEY)
            return metrics
        except Exception as exc:
            logger.error("Failed to get metrics: %s", exc)
            return {}

    # ==================== QUEUE STATS ====================

    def get_stats(self) -> dict[str, Any]:
        """Get comprehensive queue statistics"""
        if not self.client:
            return {"status": "disconnected"}

        try:
            info = self.client.info()

            queued_count = self.get_queue_length(self.QUEUE_QUEUED)
            processing_count = self.get_queue_length(self.QUEUE_PROCESSING)
            completed_count = self.get_queue_length(self.QUEUE_COMPLETED)
            failed_count = self.get_queue_length(self.QUEUE_FAILED)

            return {
                "status": "connected",
                "queued_requests": queued_count,
                "processing_requests": processing_count,
                "completed_requests": completed_count,
                "failed_requests": failed_count,
                "total_in_queues": queued_count
                + processing_count
                + completed_count
                + failed_count,
                "memory_used": info.get("used_memory_human", "N/A"),
                "connected_clients": info.get("connected_clients", 0),
            }
        except Exception as exc:
            logger.error("Failed to get Redis stats: %s", exc)
            return {"status": "error", "error": str(exc)}

    # ==================== UTILITY OPERATIONS ====================

    def get_completed_requests(self, limit: int = 50) -> list[dict[str, Any]]:
        """Get recent completed requests"""
        if not self.client:
            return []
        try:
            items = self.client.lrange(self.QUEUE_COMPLETED, 0, limit - 1)
            results = []
            for item in items:
                try:
                    results.append(json.loads(item))
                except json.JSONDecodeError:
                    continue
            return results
        except Exception as exc:
            logger.error("Failed to get completed requests: %s", exc)
            return []

    def get_failed_requests(self, limit: int = 50) -> list[dict[str, Any]]:
        """Get recent failed requests"""
        if not self.client:
            return []
        try:
            items = self.client.lrange(self.QUEUE_FAILED, 0, limit - 1)
            results = []
            for item in items:
                try:
                    results.append(json.loads(item))
                except json.JSONDecodeError:
                    continue
            return results
        except Exception as exc:
            logger.error("Failed to get failed requests: %s", exc)
            return []

    def get_processing_requests(self) -> list[dict[str, Any]]:
        """Get all requests currently being processed"""
        if not self.client:
            return []
        try:
            items = self.client.lrange(self.QUEUE_PROCESSING, 0, -1)
            results = []
            for item in items:
                try:
                    results.append(json.loads(item))
                except json.JSONDecodeError:
                    continue
            return results
        except Exception as exc:
            logger.error("Failed to get processing requests: %s", exc)
            return []

    def populate_mock_requests(self, mock_data: list[dict[str, Any]]) -> int:
        """Populate the queued queue with mock requests"""
        if not self.client:
            return 0

        try:
            populated = 0
            for record in mock_data:
                request_id = record.get("id") or str(uuid.uuid4())
                request = {
                    **record,
                    "id": request_id,
                    "status": "queued",
                    "created_at": datetime.utcnow().isoformat(),
                }
                self.client.lpush(self.QUEUE_QUEUED, json.dumps(request))
                populated += 1

            logger.info(
                "📊 Populated %s mock requests to %s", populated, self.QUEUE_QUEUED
            )
            return populated
        except Exception as exc:
            logger.error("Failed to populate mock requests: %s", exc)
            return 0

    def cleanup_old_data(self, max_completed: int = 1000, max_failed: int = 500) -> int:
        """Trim completed and failed queues to prevent unbounded growth"""
        if not self.client:
            return 0

        cleaned = 0
        try:
            current_completed = self.client.llen(self.QUEUE_COMPLETED)
            if current_completed > max_completed:
                self.client.ltrim(self.QUEUE_COMPLETED, 0, max_completed - 1)
                cleaned += current_completed - max_completed

            current_failed = self.client.llen(self.QUEUE_FAILED)
            if current_failed > max_failed:
                self.client.ltrim(self.QUEUE_FAILED, 0, max_failed - 1)
                cleaned += current_failed - max_failed

            if cleaned > 0:
                logger.info("🧹 Cleaned %s old records from queues", cleaned)

            return cleaned
        except Exception as exc:
            logger.error("Failed to cleanup old data: %s", exc)
            return 0

    def clear_all_queues(self) -> dict[str, int]:
        """Clear all queues (use with caution!)"""
        if not self.client:
            return {}

        cleared = {}
        for queue in [
            self.QUEUE_QUEUED,
            self.QUEUE_PROCESSING,
            self.QUEUE_COMPLETED,
            self.QUEUE_FAILED,
        ]:
            try:
                count = self.client.llen(queue)
                self.client.delete(queue)
                cleared[queue] = count
            except Exception as exc:
                logger.error("Failed to clear queue %s: %s", queue, exc)
                cleared[queue] = 0

        return cleared
