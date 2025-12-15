#!/usr/bin/env python3
"""
Redis Cleanup Script (remote Redis Cloud)
Manually clean up scanner queues and data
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


def get_redis_stats(redis_client: redis.Redis):
    info = redis_client.info()
    print("\n📊 Current Redis Statistics:")
    print(f"  • Used Memory: {info.get('used_memory_human', 'N/A')}")
    
    print(f"\n📋 Queue Lengths:")
    print(f"  • {QUEUE_QUEUED}: {redis_client.llen(QUEUE_QUEUED)}")
    print(f"  • {QUEUE_PROCESSING}: {redis_client.llen(QUEUE_PROCESSING)}")
    print(f"  • {QUEUE_COMPLETED}: {redis_client.llen(QUEUE_COMPLETED)}")
    print(f"  • {QUEUE_FAILED}: {redis_client.llen(QUEUE_FAILED)}")
    
    # Show metrics
    if redis_client.exists(METRICS_KEY):
        metrics = redis_client.hgetall(METRICS_KEY)
        print(f"\n📈 Metrics:")
        for key, value in sorted(metrics.items()):
            print(f"  • {key}: {value}")


def cleanup_queues(redis_client: redis.Redis, queues: list) -> int:
    total_deleted = 0
    for queue in queues:
        count = redis_client.llen(queue)
        if count > 0:
            redis_client.delete(queue)
            total_deleted += count
            print(f"  ✓ Cleared {count} items from '{queue}'")
        else:
            print(f"  • '{queue}' is already empty")
    return total_deleted


def main():
    parser = argparse.ArgumentParser(description="Cleanup scanner queues in Redis Cloud.")
    parser.add_argument(
        "--purge-history",
        action="store_true",
        help="Also remove completed/failed requests and metrics.",
    )
    parser.add_argument(
        "--queue",
        choices=["queued", "processing", "completed", "failed", "all"],
        default="all",
        help="Specific queue to clean (default: all)",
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

    # Determine which queues to clean
    if args.queue == "all":
        queues = [QUEUE_QUEUED, QUEUE_PROCESSING]
        if args.purge_history:
            queues.extend([QUEUE_COMPLETED, QUEUE_FAILED])
    else:
        queue_map = {
            "queued": QUEUE_QUEUED,
            "processing": QUEUE_PROCESSING,
            "completed": QUEUE_COMPLETED,
            "failed": QUEUE_FAILED,
        }
        queues = [queue_map[args.queue]]

    deleted_count = cleanup_queues(client, queues)
    
    # Clean metrics if purging history
    if args.purge_history and client.exists(METRICS_KEY):
        client.delete(METRICS_KEY)
        print(f"  ✓ Cleared metrics")

    print(f"\n✅ Cleanup completed! Deleted {deleted_count} items.")
    get_redis_stats(client)


if __name__ == "__main__":
    main()