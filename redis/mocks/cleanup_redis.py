#!/usr/bin/env python3
"""
Redis Cleanup Script (remote Redis Cloud)
Manually clean up expired or old data
"""

import argparse
import json
import os
import ssl
import sys
from typing import Any, Dict, Optional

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
        term in msg
        for term in (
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


def _connection_kwargs(force_ssl: Optional[bool] = None) -> Dict[str, Any]:
    host = os.getenv("REDIS_HOST", DEFAULT_REDIS_HOST)
    port = int(os.getenv("REDIS_PORT", DEFAULT_REDIS_PORT))
    db = int(os.getenv("REDIS_DB", 0))
    username = os.getenv("REDIS_USER", DEFAULT_REDIS_USER)
    password = os.getenv("REDIS_PASSWORD", DEFAULT_REDIS_PASSWORD)
    use_ssl_env = _as_bool(os.getenv("REDIS_USE_SSL"), DEFAULT_USE_SSL)
    use_ssl = use_ssl_env if force_ssl is None else force_ssl

    kwargs: Dict[str, Any] = {
        "host": host,
        "port": port,
        "db": db,
        "decode_responses": True,
        "socket_connect_timeout": 10,
        "socket_timeout": 10,
    }
    if username:
        kwargs["username"] = username
    if password:
        kwargs["password"] = password
    if use_ssl:
        kwargs["ssl"] = True
        kwargs["ssl_cert_reqs"] = _resolve_ssl_cert_reqs(os.getenv("REDIS_SSL_CERT_REQS", "none"))
    return kwargs


def connect_redis() -> redis.Redis:
    try:
        client = redis.Redis(**_connection_kwargs())
        client.ping()
        print(
            f"✅ Connected to Redis at {client.connection_pool.connection_kwargs['host']}:{client.connection_pool.connection_kwargs['port']} "
            f"(ssl={bool(client.connection_pool.connection_kwargs.get('ssl'))})"
        )
        return client
    except Exception as exc:
        if _looks_like_tls_error(exc):
            print(f"⚠️  TLS handshake failed ({exc}), retrying without TLS...")
            try:
                client = redis.Redis(**_connection_kwargs(False))
                client.ping()
                print(
                    f"✅ Connected to Redis at {client.connection_pool.connection_kwargs['host']}:{client.connection_pool.connection_kwargs['port']} (ssl=False)"
                )
                return client
            except Exception as plain_exc:
                print(f"❌ Failed to connect without TLS: {plain_exc}")
        print(f"❌ Failed to connect to Redis: {exc}")
        sys.exit(1)


def cleanup_patterns(redis_client: redis.Redis, patterns) -> int:
    total_deleted = 0
    for pattern in patterns:
        keys = redis_client.keys(pattern)
        if keys:
            deleted = redis_client.delete(*keys)
            total_deleted += deleted
            print(f"  ✓ Deleted {deleted} keys matching '{pattern}'")
    return total_deleted


def get_redis_stats(redis_client: redis.Redis):
    info = redis_client.info()
    print("\n📊 Current Redis Statistics:")
    print(f"  • Used Memory: {info.get('used_memory_human', 'N/A')}")
    print(f"  • Total Keys: {info.get('db0', {}).get('keys', 0) if 'db0' in info else 0}")
    print(f"  • Expired Keys: {info.get('expired_keys', 0)}")
    print(f"  • Evicted Keys: {info.get('evicted_keys', 0)}")
    population_info = redis_client.get("system:population_info")
    if population_info:
        data = json.loads(population_info)
        print(f"  • Last Populated: {data.get('populated_at', 'Unknown')}")
        print(f"  • Expires At: {data.get('expires_at', 'Unknown')}")


def main():
    parser = argparse.ArgumentParser(description="Cleanup mock scanner data in Redis Cloud.")
    parser.add_argument(
        "--purge-history",
        action="store_true",
        help="Also remove completed requests and recent completion history.",
    )
    args = parser.parse_args()

    print("🧹 BlackFlag Redis Cleanup Tool (Remote)")
    print("=" * 40)
    client = connect_redis()
    get_redis_stats(client)

    print("\n⚠️  This will delete scanner data!")
    if input("Are you sure you want to proceed? (yes/no): ").lower() != "yes":
        print("❌ Cleanup cancelled.")
        sys.exit(0)

    patterns = [
        "request:pending:*",
        "request:processing:*",
        "sessions:active",
        "session:*",
        "metrics:*",
        "scan:*",
        "system:population_info",
        "system:cleanup_trigger",
    ]
    if args.purge_history:
        patterns.extend(["request:completed:*", "completions:recent"])

    deleted_count = cleanup_patterns(client, patterns)
    print(f"\n✅ Cleanup completed! Deleted {deleted_count} keys.")
    get_redis_stats(client)


if __name__ == "__main__":
    main()