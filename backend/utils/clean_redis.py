#!/usr/bin/env python3
"""
Redis Database Cleaner
Cleans all scanner-related data from Redis database
"""

import json
import os
import ssl
import sys
from typing import Any, Dict, List, Optional

import redis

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


def _as_bool(value: Optional[str], default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in BOOLEAN_TRUE


def _looks_like_tls_error(error: Exception) -> bool:
    msg = str(error).lower()
    return any(
        token in msg
        for token in (
            "wrong version number",
            "ssl routines",
            "unknown protocol",
            "handshake failure",
            "tls",
        )
    )


def _resolve_ssl_cert_reqs(setting: Optional[str]) -> int:
    value = (setting or "").strip().lower()
    if value in {"none", "false", "0", "off"}:
        return ssl.CERT_NONE
    if value in {"optional", "request"}:
        return ssl.CERT_OPTIONAL
    return ssl.CERT_REQUIRED


class RedisCleanup:
    def __init__(self, host: Optional[str] = None, port: Optional[int] = None, db: Optional[int] = None):
        self.host = host or os.getenv("REDIS_HOST", DEFAULT_REDIS_HOST)
        self.port = int(port if port is not None else os.getenv("REDIS_PORT", DEFAULT_REDIS_PORT))
        self.db = int(db if db is not None else os.getenv("REDIS_DB", 0))
        self.username = os.getenv("REDIS_USER", DEFAULT_REDIS_USER)
        self.password = os.getenv("REDIS_PASSWORD", DEFAULT_REDIS_PASSWORD)
        self.use_ssl = _as_bool(os.getenv("REDIS_USE_SSL"), DEFAULT_USE_SSL)
        self.ssl_cert_reqs = os.getenv("REDIS_SSL_CERT_REQS", "none")
        self.client: Optional[redis.Redis] = None
        self.connect()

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

    def show_current_data_summary(self):
        if not self.client:
            print("❌ Not connected to Redis")
            return
        
        print("\n" + "=" * 80)
        print("📊 CURRENT REDIS DATA SUMMARY")
        print("=" * 80)
        
        queues = [
            ("Queued Requests", QUEUE_QUEUED),
            ("Processing Requests", QUEUE_PROCESSING),
            ("Completed Requests", QUEUE_COMPLETED),
            ("Failed Requests", QUEUE_FAILED),
        ]
        
        total = 0
        for name, queue in queues:
            count = self.client.llen(queue)
            total += count
            icon = "📋" if count else "📪"
            print(f"{icon} {name}: {count} items")
        
        # Metrics
        if self.client.exists(METRICS_KEY):
            print(f"📈 Metrics: present")
        else:
            print(f"📈 Metrics: empty")
        
        print(f"\n📊 Total items in queues: {total}")
        
        try:
            info = self.client.info()
            print(f"💾 Memory Usage: {info.get('used_memory_human', 'N/A')}")
        except Exception:
            pass

    def clean_queue(self, queue_name: str) -> int:
        if not self.client:
            return 0
        count = self.client.llen(queue_name)
        if count > 0:
            self.client.delete(queue_name)
            print(f"  ✓ Cleared {count} items from '{queue_name}'")
        else:
            print(f"  📪 '{queue_name}' is already empty")
        return count

    def clean_all(self):
        if not self.client:
            print("❌ Not connected to Redis. Aborting cleanup.")
            return False
        
        self.show_current_data_summary()
        
        print("\n⚠️  WARNING: This will delete ALL scanner data from Redis!")
        if input("Are you sure you want to continue? (yes/no): ").lower() != "yes":
            print("❌ Cleanup cancelled")
            return False
        
        print("\n🧹 CLEANING REDIS DATA")
        print("=" * 50)
        
        total_deleted = 0
        for queue in [QUEUE_QUEUED, QUEUE_PROCESSING, QUEUE_COMPLETED, QUEUE_FAILED]:
            total_deleted += self.clean_queue(queue)
        
        # Clean metrics
        if self.client.exists(METRICS_KEY):
            self.client.delete(METRICS_KEY)
            print(f"  ✓ Cleared metrics")
        
        print(f"\n✅ Cleanup complete! Deleted {total_deleted} items.")
        self.show_current_data_summary()
        return True

    def clean_specific(self, queue_type: str):
        if not self.client:
            print("❌ Not connected to Redis. Aborting cleanup.")
            return False
        
        queue_map = {
            "queued": QUEUE_QUEUED,
            "processing": QUEUE_PROCESSING,
            "completed": QUEUE_COMPLETED,
            "failed": QUEUE_FAILED,
        }
        
        if queue_type not in queue_map:
            print(f"❌ Invalid queue type: {queue_type}")
            print(f"Available: {', '.join(queue_map.keys())}")
            return False
        
        queue_name = queue_map[queue_type]
        count = self.client.llen(queue_name)
        
        print(f"\n⚠️  WARNING: This will delete {count} items from '{queue_name}'!")
        if input(f"Delete all {queue_type} requests? (yes/no): ").lower() != "yes":
            print("❌ Cleanup cancelled")
            return False
        
        deleted = self.clean_queue(queue_name)
        print(f"✅ Deleted {deleted} items")
        return True


def main():
    print("🧹 Redis Database Cleaner")
    print("=" * 50)
    cleaner = RedisCleanup()
    if not cleaner.client:
        print("❌ Cannot connect to Redis. Exiting.")
        sys.exit(1)
    
    if len(sys.argv) > 1:
        queue_type = sys.argv[1].lower()
        allowed = ["queued", "processing", "completed", "failed"]
        
        if queue_type == "list":
            print("\nAvailable queue types:")
            for item in allowed:
                print(f"  - {item}")
            return
        
        if queue_type in allowed:
            cleaner.clean_specific(queue_type)
        else:
            print(f"❌ Invalid queue type: {queue_type}")
            print(f"Available: {', '.join(allowed)}")
            print("Use 'list' to see all queue types.")
    else:
        cleaner.clean_all()


if __name__ == "__main__":
    main()