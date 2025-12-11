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
from typing import Any, Dict, List, Optional

import redis
from tabulate import tabulate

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
        term in msg
        for term in (
            "wrong version number",
            "unknown protocol",
            "ssl routines",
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


class RedisViewer:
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

    def get_redis_info(self) -> Dict[str, Any]:
        if not self.client:
            return {}
        try:
            info = self.client.info()
            return {
                "redis_version": info.get("redis_version", "Unknown"),
                "used_memory_human": info.get("used_memory_human", "N/A"),
                "connected_clients": info.get("connected_clients", 0),
                "total_commands_processed": info.get("total_commands_processed", 0),
                "keyspace": info.get("db0", {}),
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
            keyspace = info.get("keyspace", {})
            if keyspace:
                print(f"🔑 Total Keys: {keyspace.get('keys', 0)}")
                print(f"⏰ Keys with TTL: {keyspace.get('expires', 0)}")
        print("=" * 80)

    def get_all_keys_by_pattern(self) -> Dict[str, List[str]]:
        if not self.client:
            return {}
        patterns = {
            "Pending Requests": "request:pending:*",
            "Processing Requests": "request:processing:*",
            "Completed Requests": "request:completed:*",
            "Recent Completions": "completions:recent",
            "User Sessions": "session:*",
            "System Metrics": "metrics:*",
            "Cache Data": "cache:*",
            "Other Keys": "*",
        }
        found: Dict[str, List[str]] = {}
        seen = set()
        for category, pattern in patterns.items():
            keys = self.client.keys(pattern)
            if category == "Other Keys":
                keys = [key for key in keys if key not in seen]
            else:
                seen.update(keys)
            found[category] = sorted(keys)
        return found

    def format_json_value(self, value: str, max_length: int = 100) -> str:
        try:
            parsed = json.loads(value)
            formatted = json.dumps(parsed, indent=2)
            return formatted if len(formatted) <= max_length else formatted[:max_length] + "...\n}"
        except Exception:
            return value if len(value) <= max_length else value[:max_length] + "..."

    def show_key_details(self, key: str):
        if not self.client:
            return
        try:
            key_type = self.client.type(key)
            ttl = self.client.ttl(key)
            print(f"\n🔑 KEY: {key}")
            print("-" * 60)
            print(f"Type: {key_type}")
            if ttl == -1:
                ttl_text = "No expiration"
            elif ttl == -2:
                ttl_text = "Key doesn't exist"
            else:
                ttl_text = f"{ttl} seconds"
            print(f"TTL: {ttl_text}")
            if key_type == "string":
                value = self.client.get(key)
                print(f"Value:\n{self.format_json_value(value)}")
            elif key_type == "list":
                length = self.client.llen(key)
                print(f"List Length: {length}")
                for idx, item in enumerate(self.client.lrange(key, 0, 4)):
                    print(f"  [{idx}]: {self.format_json_value(item, 50)}")
                if length > 5:
                    print(f"  ... and {length - 5} more items")
            elif key_type == "hash":
                data = self.client.hgetall(key)
                print("Hash Fields:")
                for field, value in data.items():
                    print(f"  {field}: {self.format_json_value(value, 50)}")
            elif key_type == "set":
                members = list(self.client.smembers(key))
                print(f"Set Members ({len(members)}):")
                for member in members[:5]:
                    print(f"  - {member}")
                if len(members) > 5:
                    print(f"  ... and {len(members) - 5} more")
        except Exception as exc:
            print(f"❌ Error reading key {key}: {exc}")

    def show_category_summary(self) -> Dict[str, List[str]]:
        categories = self.get_all_keys_by_pattern()
        summary: List[List[str]] = []
        total = 0
        for category, keys in categories.items():
            count = len(keys)
            total += count
            if count == 0:
                status = "📪 Empty"
            elif count < 5:
                status = f"📋 {count} keys"
            else:
                status = f"📊 {count} keys"
            sample = keys[0] if keys else "None"
            summary.append([category, status, sample])
        print(f"\n📋 CATEGORY SUMMARY (Total: {total} keys)")
        print(tabulate(summary, headers=["Category", "Status", "Sample Key"], tablefmt="grid"))
        return categories

    def show_all_data(self, detailed: bool = False):
        if not self.client:
            print("❌ Not connected to Redis.")
            return
        self.show_header()
        categories = self.show_category_summary()
        if detailed:
            print("\n📄 DETAILED KEY DATA")
            print("=" * 80)
            for category, keys in categories.items():
                if not keys:
                    continue
                print(f"\n📁 {category.upper()}")
                print("=" * 60)
                for key in keys:
                    self.show_key_details(key)
                    if key != keys[-1]:
                        print("\n" + "-" * 40)
        else:
            print("\n💡 Use --detailed flag to see full key contents")

    def search_keys(self, pattern: str):
        if not self.client:
            print("❌ Not connected to Redis.")
            return
        keys = self.client.keys(pattern)
        print(f"\n🔍 SEARCH RESULTS for pattern: {pattern}")
        print("=" * 60)
        if not keys:
            print("📪 No keys found")
            return
        print(f"Found {len(keys)} keys:")
        for key in sorted(keys):
            print(f"🔑 {key}")
        print("\n📄 SAMPLE KEY DETAILS:")
        for key in sorted(keys)[:3]:
            self.show_key_details(key)


def main():
    print("📊 Redis Database Viewer")
    viewer = RedisViewer()
    if not viewer.client:
        print("❌ Cannot connect to Redis. Exiting.")
        sys.exit(1)
    detailed = "--detailed" in sys.argv or "-d" in sys.argv
    search_pattern = None
    for idx, arg in enumerate(sys.argv):
        if arg in ("--search", "-s") and idx + 1 < len(sys.argv):
            search_pattern = sys.argv[idx + 1]
            break
    if search_pattern:
        viewer.search_keys(search_pattern)
    else:
        viewer.show_all_data(detailed=detailed)


if __name__ == "__main__":
    main()