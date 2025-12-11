#!/usr/bin/env python3
import json
import logging
import os
import ssl
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

import redis

logger = logging.getLogger(__name__)

DEFAULT_REDIS_HOST = "redis-12531.crce206.ap-south-1-1.ec2.cloud.redislabs.com"
DEFAULT_REDIS_PORT = 12531
DEFAULT_REDIS_USER = "default"
DEFAULT_REDIS_PASSWORD = "Xk2rIW96T8ag95bsyV4q8HsnvWg4tZXL"
DEFAULT_USE_SSL = False
BOOLEAN_TRUE = {"1", "true", "yes", "on"}


def _as_bool(value: Optional[str], default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in BOOLEAN_TRUE


class RedisClient:
    def __init__(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: Optional[int] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        use_ssl: Optional[bool] = None,
    ):
        self.host = host or os.getenv("REDIS_HOST", DEFAULT_REDIS_HOST)
        self.port = int(port if port is not None else os.getenv("REDIS_PORT", DEFAULT_REDIS_PORT))
        self.db = int(db if db is not None else os.getenv("REDIS_DB", 0))
        self.username = username if username is not None else os.getenv("REDIS_USER", DEFAULT_REDIS_USER)
        self.password = password if password is not None else os.getenv("REDIS_PASSWORD", DEFAULT_REDIS_PASSWORD)
        self.use_ssl = use_ssl if use_ssl is not None else _as_bool(os.getenv("REDIS_USE_SSL"), DEFAULT_USE_SSL)
        self.ssl_cert_reqs = os.getenv("REDIS_SSL_CERT_REQS", "none")
        self.client: Optional[redis.Redis] = None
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
                "tls",
                "handshake failure",
            )
        )

    def _resolve_ssl_cert_reqs(self) -> int:
        value = (self.ssl_cert_reqs or "").strip().lower()
        if value in {"none", "false", "0", "off"}:
            return ssl.CERT_NONE
        if value in {"optional", "request"}:
            return ssl.CERT_OPTIONAL
        return ssl.CERT_REQUIRED

    def _connection_kwargs(self, force_ssl: Optional[bool] = None) -> Dict[str, Any]:
        use_ssl = self.use_ssl if force_ssl is None else force_ssl
        kwargs: Dict[str, Any] = {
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
                kwargs = self._connection_kwargs(attempt_use_ssl)
                self.client = redis.Redis(**kwargs)
                self.client.ping()
                self.use_ssl = attempt_use_ssl
                logger.info(
                    "✅ Connected to Redis at %s:%s (db=%s, ssl=%s)",
                    self.host,
                    self.port,
                    self.db,
                    self.use_ssl,
                )
                return True
            except Exception as exc:
                if attempt_use_ssl and allow_fallback and self._looks_like_tls_error(exc):
                    logger.warning("TLS handshake failed (%s). Retrying without TLS...", exc)
                    attempt_use_ssl = False
                    allow_fallback = False
                    continue
                logger.warning(
                    "Redis connection attempt %s/5 failed: %s",
                    attempt + 1,
                    exc,
                )
        logger.error(
            "❌ Failed to connect to Redis after 5 attempts (host=%s, port=%s, ssl=%s)",
            self.host,
            self.port,
            self.use_ssl,
        )
        self.client = None
        return False

    def is_connected(self) -> bool:
        if not self.client:
            return False
        try:
            self.client.ping()
            return True
        except Exception:
            return False

    def get_pending_requests(self) -> List[Dict[str, Any]]:
        if not self.client:
            return []
        try:
            result: List[Dict[str, Any]] = []
            for key in self.client.keys("request:pending:*"):
                try:
                    payload = json.loads(self.client.get(key))
                    payload["redis_key"] = key
                    result.append(payload)
                except Exception as exc:
                    logger.error("Failed to parse pending request %s: %s", key, exc)
            return result
        except Exception as exc:
            logger.error("Failed to list pending requests: %s", exc)
            return []

    def mark_request_processing(self, request: Dict[str, Any]) -> bool:
        if not self.client:
            return False
        try:
            old_key = request.get("redis_key")
            if not old_key:
                return False
            request_id = request.get("id", str(uuid.uuid4()))
            new_key = f"request:processing:{request_id}"
            request["processing_started"] = datetime.utcnow().isoformat()
            request["status"] = "processing"
            self.client.setex(new_key, self.TTL_48_HOURS, json.dumps(request))
            self.client.delete(old_key)
            logger.info("🔄 Marked request %s as processing", request_id)
            return True
        except Exception as exc:
            logger.error("Failed to mark request as processing: %s", exc)
            return False

    def store_completed_request(self, request: Dict[str, Any], results: Dict[str, Any]) -> bool:
        if not self.client:
            return False
        try:
            request_id = request.get("id", str(uuid.uuid4()))
            completed = {
                **request,
                "scan_results": results,
                "status": "completed",
                "completed_at": datetime.utcnow().isoformat(),
                "processing_time_seconds": self._calculate_processing_time(request),
            }
            completed_key = f"request:completed:{request_id}"
            self.client.setex(completed_key, self.TTL_48_HOURS, json.dumps(completed))
            self.client.delete(f"request:processing:{request_id}")
            self._add_to_recent_completions(completed)
            logger.info("✅ Stored completed request %s", request_id)
            return True
        except Exception as exc:
            logger.error("Failed to store completed request: %s", exc)
            return False

    def _calculate_processing_time(self, request: Dict[str, Any]) -> float:
        try:
            start = request.get("processing_started")
            if start:
                started = datetime.fromisoformat(start.replace("Z", "+00:00"))
                return (datetime.utcnow() - started).total_seconds()
        except Exception:
            pass
        return 0.0

    def _add_to_recent_completions(self, completed_request: Dict[str, Any]) -> None:
        if not self.client:
            return
        try:
            summary = {
                "id": completed_request["id"],
                "scan_type": completed_request.get("scanType"),
                "target": completed_request.get("target"),
                "completed_at": completed_request.get("completed_at"),
                "vulnerability_count": len(
                    completed_request.get("scan_results", {}).get("vulnerabilities", [])
                ),
            }
            self.client.lpush("completions:recent", json.dumps(summary))
            self.client.ltrim("completions:recent", 0, 49)
            self.client.expire("completions:recent", self.TTL_48_HOURS)
        except Exception as exc:
            logger.error("Failed to update completions history: %s", exc)

    def populate_mock_requests(self, mock_data: List[Dict[str, Any]]) -> int:
        if not self.client:
            return 0
        try:
            count = 0
            for record in mock_data:
                request_id = str(uuid.uuid4())
                record = {
                    **record,
                    "id": request_id,
                    "status": "pending",
                    "created_at": datetime.utcnow().isoformat(),
                }
                self.client.setex(f"request:pending:{request_id}", self.TTL_48_HOURS, json.dumps(record))
                count += 1
            logger.info("📊 Populated %s mock requests", count)
            return count
        except Exception as exc:
            logger.error("Failed to populate mock requests: %s", exc)
            return 0

    def get_stats(self) -> Dict[str, Any]:
        if not self.client:
            return {"status": "disconnected"}
        try:
            info = self.client.info()
            return {
                "status": "connected",
                "pending_requests": len(self.client.keys("request:pending:*")),
                "processing_requests": len(self.client.keys("request:processing:*")),
                "completed_requests": len(self.client.keys("request:completed:*")),
                "total_keys": len(self.client.keys("*")),
                "memory_used": info.get("used_memory_human", "N/A"),
                "connected_clients": info.get("connected_clients", 0),
            }
        except Exception as exc:
            logger.error("Failed to gather Redis stats: %s", exc)
            return {"status": "error", "error": str(exc)}

    def cleanup_expired_keys(self) -> int:
        if not self.client:
            return 0
        cleaned = 0
        try:
            for pattern in ("request:*", "completions:*", "session:*"):
                for key in self.client.keys(pattern):
                    ttl = self.client.ttl(key)
                    if ttl == -1:
                        self.client.expire(key, self.TTL_48_HOURS)
                        cleaned += 1
            return cleaned
        except Exception as exc:
            logger.error("Redis cleanup failed: %s", exc)
            return 0