#!/usr/bin/env python3
"""
Redis Data Manager for BlackFlag Scanner
Handles automatic expiration and data management
"""

import json
import logging
import os
import ssl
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


def _looks_like_tls_error(error: Exception) -> bool:
    msg = str(error).lower()
    return any(
        phrase in msg
        for phrase in (
            "wrong version number",
            "ssl routines",
            "unknown protocol",
            "handshake failure",
            "tls",
        )
    )


def _resolve_ssl_cert_reqs(setting: str | None) -> int:
    value = (setting or "").strip().lower()
    if value in {"none", "false", "0", "off"}:
        return ssl.CERT_NONE
    if value in {"optional", "request"}:
        return ssl.CERT_OPTIONAL
    return ssl.CERT_REQUIRED


class RedisDataManager:
    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        db: int | None = None,
        username: str | None = None,
        password: str | None = None,
        use_ssl: bool | None = None,
    ):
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
            kwargs["ssl_cert_reqs"] = _resolve_ssl_cert_reqs(self.ssl_cert_reqs)
        return kwargs

    def connect(self) -> bool:
        attempt_use_ssl = self.use_ssl
        allow_fallback = attempt_use_ssl
        try:
            self.client = redis.Redis(**self._connection_kwargs(attempt_use_ssl))
            self.client.ping()
            self.use_ssl = attempt_use_ssl
            logger.info(
                "Connected to Redis at %s:%s (db=%s, ssl=%s)",
                self.host,
                self.port,
                self.db,
                self.use_ssl,
            )
            return True
        except Exception as exc:
            if attempt_use_ssl and allow_fallback and _looks_like_tls_error(exc):
                logger.warning(
                    "TLS handshake failed (%s). Retrying without TLS...", exc
                )
                try:
                    self.client = redis.Redis(**self._connection_kwargs(False))
                    self.client.ping()
                    self.use_ssl = False
                    logger.info(
                        "Connected to Redis at %s:%s (db=%s, ssl=False)",
                        self.host,
                        self.port,
                        self.db,
                    )
                    return True
                except Exception as plain_exc:
                    logger.error("Failed to connect without TLS: %s", plain_exc)
            logger.error("Failed to connect to Redis: %s", exc)
            self.client = None
            return False

    def store_scan_result(self, scan_type: str, target: str, result: dict) -> bool:
        if not self.client:
            return False
        try:
            scan_id = f"{scan_type}_{target.replace('://', '_').replace(':', '_')}_{int(datetime.utcnow().timestamp())}"
            payload = {
                "id": scan_id,
                "scan_type": scan_type,
                "target": target,
                "timestamp": datetime.utcnow().isoformat(),
                "results": result,
                "ttl": self.TTL_48_HOURS,
            }
            key = f"scan:result:{scan_type}:{scan_id}"
            if self.client.setex(key, self.TTL_48_HOURS, json.dumps(payload)):
                self._add_to_recent_scans(scan_id, scan_type, target)
                logger.info("Stored scan result %s", key)
                return True
        except Exception as exc:
            logger.error("Failed to store scan result: %s", exc)
        return False

    def get_scan_result(self, scan_type: str, scan_id: str) -> dict | None:
        if not self.client:
            return None
        try:
            data = self.client.get(f"scan:result:{scan_type}:{scan_id}")
            return json.loads(data) if data else None
        except Exception as exc:
            logger.error("Failed to retrieve scan result: %s", exc)
            return None

    def get_recent_scans(self, limit: int = 10) -> list[dict]:
        if not self.client:
            return []
        try:
            entries = self.client.lrange("scans:recent", 0, limit - 1)
            return [json.loads(item) for item in entries]
        except Exception as exc:
            logger.error("Failed to fetch recent scans: %s", exc)
            return []

    def _add_to_recent_scans(self, scan_id: str, scan_type: str, target: str) -> None:
        if not self.client:
            return
        try:
            payload = {
                "id": scan_id,
                "type": scan_type,
                "target": target,
                "timestamp": datetime.utcnow().isoformat(),
            }
            self.client.lpush("scans:recent", json.dumps(payload))
            self.client.ltrim("scans:recent", 0, 99)
            self.client.expire("scans:recent", self.TTL_48_HOURS)
        except Exception as exc:
            logger.error("Failed to update recent scans: %s", exc)

    def cleanup_expired_keys(self) -> int:
        if not self.client:
            return 0
        renewed = 0
        try:
            for pattern in ("scan:*", "session:*", "metrics:*"):
                for key in self.client.keys(pattern):
                    ttl = self.client.ttl(key)
                    if ttl == -1:
                        self.client.expire(key, self.TTL_48_HOURS)
                        renewed += 1
            logger.info("Processed %s keys during cleanup", renewed)
            return renewed
        except Exception as exc:
            logger.error("Cleanup failed: %s", exc)
            return 0

    def get_stats(self) -> dict:
        if not self.client:
            return {}
        try:
            info = self.client.info()
            return {
                "memory_used": info.get("used_memory_human", "N/A"),
                "total_keys": info.get("db0", {}).get("keys", 0),
                "scan_keys": len(self.client.keys("scan:*")),
                "session_keys": len(self.client.keys("session:*")),
                "metric_keys": len(self.client.keys("metrics:*")),
                "expired_keys": info.get("expired_keys", 0),
                "uptime": info.get("uptime_in_seconds", 0),
            }
        except Exception as exc:
            logger.error("Failed to read Redis stats: %s", exc)
            return {}
