#!/usr/bin/env python3
"""
Redis Data Viewer
Shows all Redis data in exact format as currently stored
"""

import json
import os
import ssl
import sys
from datetime import datetime
from typing import Any

import redis
from tabulate import tabulate

DEFAULT_REDIS_HOST = "redis-12531.crce206.ap-south-1-1.ec2.cloud.redislabs.com"
DEFAULT_REDIS_PORT = 12531
DEFAULT_REDIS_USER = "default"
DEFAULT_REDIS_PASSWORD = "Xk2rIW96T8ag95bsyV4q8HsnvWg4tZXL"
DEFAULT_USE_SSL = False
BOOLEAN_TRUE = {"1", "true", "yes", "on"}

# Queue names
QUEUE_QUEUED = "requests:queued:"
QUEUE_PROCESSING = "requests:processing:"
QUEUE_COMPLETED = "requests:completed:"
QUEUE_FAILED = "requests:failed:"
METRICS_KEY = "requests:metrics:"


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in BOOLEAN_TRUE


def _looks_like_tls_error(error: Exception) -> bool:
    msg = str(error).lower()
    return any(
        term in msg
        for term in (
            "wrong version number",
            "unknown protocol",
            "ssl routines",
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


class RedisViewer:
    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        db: int | None = None,
    ):
        self.host = host or os.getenv("REDIS_HOST", DEFAULT_REDIS_HOST)
        self.port = int(
            port if port is not None else os.getenv("REDIS_PORT", DEFAULT_REDIS_PORT)
        )
        self.db = int(db if db is not None else os.getenv("REDIS_DB", 0))
        self.username = os.getenv("REDIS_USER", DEFAULT_REDIS_USER)
        self.password = os.getenv("REDIS_PASSWORD", DEFAULT_REDIS_PASSWORD)
        self.use_ssl = _as_bool(os.getenv("REDIS_USE_SSL"), DEFAULT_USE_SSL)
        self.ssl_cert_reqs = os.getenv("REDIS_SSL_CERT_REQS", "none")
        self.client: redis.Redis | None = None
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
            print(
                f"✅ Connected to Redis at {self.host}:{self.port} (db={self.db}, ssl={self.use_ssl})"
            )
            return True
        except Exception as exc:
            if attempt_use_ssl and allow_fallback and _looks_like_tls_error(exc):
                print("⚠️  TLS handshake failed, retrying without TLS...")
                try:
                    self.client = redis.Redis(**self._connection_kwargs(False))
                    self.client.ping()
                    self.use_ssl = False
                    print(
                        f"✅ Connected to Redis at {self.host}:{self.port} (db={self.db}, ssl=False)"
                    )
                    return True
                except Exception as plain_exc:
                    print(f"❌ Failed to connect without TLS: {plain_exc}")
            print(f"❌ Failed to connect to Redis: {exc}")
            self.client = None
            return False

    def get_redis_info(self) -> dict[str, Any]:
        if not self.client:
            return {}
        try:
            info = self.client.info()
            return {
                "redis_version": info.get("redis_version", "Unknown"),
                "used_memory_human": info.get("used_memory_human", "N/A"),
                "connected_clients": info.get("connected_clients", 0),
                "total_commands_processed": info.get("total_commands_processed", 0),
            }
        except Exception:
            return {}

    def show_header(self) -> None:
        print("📊 REDIS DATABASE VIEWER")
        print("=" * 80)
        print(f"🕐 Current Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        info = self.get_redis_info()
        if info:
            print(f"🔧 Redis Version: {info.get('redis_version', 'N/A')}")
            print(f"💾 Memory Usage: {info.get('used_memory_human', 'N/A')}")
            print(f"👥 Connected Clients: {info.get('connected_clients', 0)}")
        print("=" * 80)

    def show_queue_summary(self) -> None:
        """Show summary of all queues"""
        if not self.client:
            print("❌ Not connected to Redis")
            return

        print("\n📋 QUEUE SUMMARY")
        print("-" * 60)

        queues = [
            (QUEUE_QUEUED, "⏳ Queued"),
            (QUEUE_PROCESSING, "🔄 Processing"),
            (QUEUE_COMPLETED, "✅ Completed"),
            (QUEUE_FAILED, "❌ Failed"),
        ]

        summary_data = []
        for queue_name, label in queues:
            count = self.client.llen(queue_name)
            summary_data.append([label, queue_name, count])

        print(
            tabulate(
                summary_data, headers=["Status", "Queue", "Count"], tablefmt="simple"
            )
        )

    def show_queue_contents(self, queue_name: str, limit: int = 10) -> None:
        """Show contents of a specific queue"""
        if not self.client:
            return

        items = self.client.lrange(queue_name, 0, limit - 1)
        total = self.client.llen(queue_name)

        print(f"\n📄 {queue_name} ({total} total items)")
        print("-" * 60)

        if not items:
            print("  (empty)")
            return

        for i, item in enumerate(items, 1):
            try:
                data = json.loads(item)
                print(f"\n  [{i}] ID: {data.get('id', 'N/A')}")
                print(f"      Target: {data.get('target', 'N/A')}")
                print(f"      Type: {data.get('scanType', 'N/A')}")
                print(f"      Status: {data.get('status', 'N/A')}")
                if data.get("error"):
                    print(f"      Error: {data.get('error')}")
            except json.JSONDecodeError:
                print(f"  [{i}] (invalid JSON)")

        if total > limit:
            print(f"\n  ... and {total - limit} more items")

    def show_metrics(self) -> None:
        """Show metrics data"""
        if not self.client:
            return

        print(f"\n📈 METRICS ({METRICS_KEY})")
        print("-" * 60)

        if not self.client.exists(METRICS_KEY):
            print("  (no metrics recorded)")
            return

        metrics = self.client.hgetall(METRICS_KEY)
        for key, value in sorted(metrics.items()):
            print(f"  {key}: {value}")

    def show_all_data(self, detailed: bool = False, limit: int = 5):
        """Show all Redis data"""
        if not self.client:
            print("❌ Not connected to Redis.")
            return

        self.show_header()
        self.show_queue_summary()
        self.show_metrics()

        if detailed:
            for queue in [
                QUEUE_QUEUED,
                QUEUE_PROCESSING,
                QUEUE_COMPLETED,
                QUEUE_FAILED,
            ]:
                self.show_queue_contents(queue, limit)

    def search_by_id(self, request_id: str) -> None:
        """Search for a request by ID across all queues"""
        if not self.client:
            return

        print(f"\n🔍 Searching for request ID: {request_id}")
        print("-" * 60)

        found = False
        for queue in [QUEUE_QUEUED, QUEUE_PROCESSING, QUEUE_COMPLETED, QUEUE_FAILED]:
            items = self.client.lrange(queue, 0, -1)
            for item in items:
                try:
                    data = json.loads(item)
                    if data.get("id") == request_id:
                        print(f"\n✅ Found in {queue}:")
                        print(json.dumps(data, indent=2))
                        found = True
                except json.JSONDecodeError:
                    continue

        if not found:
            print("❌ Request not found in any queue")


def main():
    print("📊 Redis Database Viewer")
    viewer = RedisViewer()
    if not viewer.client:
        print("❌ Cannot connect to Redis. Exiting.")
        sys.exit(1)

    detailed = "--detailed" in sys.argv or "-d" in sys.argv

    # Check for search argument
    search_id = None
    for idx, arg in enumerate(sys.argv):
        if arg in ("--search", "-s") and idx + 1 < len(sys.argv):
            search_id = sys.argv[idx + 1]
            break

    if search_id:
        viewer.search_by_id(search_id)
    else:
        viewer.show_all_data(detailed=detailed)


if __name__ == "__main__":
    main()
