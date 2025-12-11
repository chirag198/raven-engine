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

    def get_all_scanner_keys(self) -> Dict[str, List[str]]:
        if not self.client:
            return {}
        patterns = {
            "pending_requests": "request:pending:*",
            "processing_requests": "request:processing:*",
            "completed_requests": "request:completed:*",
            "recent_completions": "completions:recent",
            "user_sessions": "session:*",
            "system_metrics": "metrics:*",
            "cache_data": "cache:*",
        }
        return {category: self.client.keys(pattern) for category, pattern in patterns.items()}

    def show_current_data_summary(self):
        if not self.client:
            print("❌ Not connected to Redis")
            return
        print("\n" + "=" * 80)
        print("📊 CURRENT REDIS DATA SUMMARY")
        print("=" * 80)
        all_keys = self.get_all_scanner_keys()
        total = 0
        for category, keys in all_keys.items():
            count = len(keys)
            total += count
            icon = "📋" if count else "📪"
            print(f"{icon} {category.replace('_', ' ').title()}: {count} keys")
            if keys and count <= 3:
                for key in keys:
                    print(f"   └── {key}")
            elif keys:
                for key in keys[:2]:
                    print(f"   ├── {key}")
                print(f"   └── ... and {count - 2} more")
        print(f"\n📊 Total Scanner Keys: {total}")
        try:
            info = self.client.info()
            print(f"💾 Memory Usage: {info.get('used_memory_human', 'N/A')}")
            print(f"🔑 Total Redis Keys: {info.get('db0', {}).get('keys', 0)}")
        except Exception:
            pass

    def clean_by_category(self, categories: Optional[List[str]] = None):
        if not self.client:
            print("❌ Not connected to Redis")
            return 0
        all_keys = self.get_all_scanner_keys()
        if categories is None:
            categories = list(all_keys.keys())
        total_deleted = 0
        print("\n🧹 CLEANING REDIS DATA")
        print("=" * 50)
        for category in categories:
            if category not in all_keys:
                print(f"⚠️ Category '{category}' not found")
                continue
            keys = all_keys[category]
            if not keys:
                print(f"📪 {category}: No keys to delete")
                continue
            deleted = 0
            for key in keys:
                try:
                    if self.client.delete(key):
                        deleted += 1
                except Exception as exc:
                    print(f"❌ Failed to delete {key}: {exc}")
            total_deleted += deleted
            icon = "✅" if deleted else "📪"
            print(f"{icon} {category}: Deleted {deleted}/{len(keys)} keys")
        print(f"\n✅ Total keys deleted: {total_deleted}")
        return total_deleted

    def clean_all(self):
        if not self.client:
            print("❌ Not connected to Redis. Aborting cleanup.")
            return False
        self.show_current_data_summary()
        print("\n⚠️  WARNING: This will delete ALL scanner data from Redis!")
        if input("Are you sure you want to continue? (yes/no): ").lower() != "yes":
            print("❌ Cleanup cancelled")
            return False
        deleted = self.clean_by_category()
        if deleted:
            print("\n🎉 Cleanup complete!")
            self.show_current_data_summary()
        else:
            print("📪 No data deleted.")
        return True

    def clean_specific(self, category: str):
        if not self.client:
            print("❌ Not connected to Redis. Aborting cleanup.")
            return False
        self.show_current_data_summary()
        print(f"\n⚠️  WARNING: This will delete all '{category}' data!")
        if input(f"Delete all {category}? (yes/no): ").lower() != "yes":
            print("❌ Cleanup cancelled")
            return False
        deleted = self.clean_by_category([category])
        print(f"✅ Deleted {deleted} keys in category '{category}'")
        return True


def main():
    print("🧹 Redis Database Cleaner")
    print("=" * 50)
    cleaner = RedisCleanup()
    if not cleaner.client:
        print("❌ Cannot connect to Redis. Exiting.")
        sys.exit(1)
    if len(sys.argv) > 1:
        category = sys.argv[1]
        allowed = [
            "pending_requests",
            "processing_requests",
            "completed_requests",
            "recent_completions",
            "user_sessions",
            "system_metrics",
            "cache_data",
        ]
        if category == "list":
            print("\nAvailable categories:")
            for item in allowed:
                print(f"  - {item}")
            return
        if category in allowed:
            cleaner.clean_specific(category)
        else:
            print(f"❌ Invalid category: {category}")
            print(f"Available categories: {', '.join(allowed)}")
            print("Use 'list' to see all categories.")
    else:
        cleaner.clean_all()


if __name__ == "__main__":
    main()