#!/usr/bin/env python3
"""
Redis Mock Data Population Script (remote Redis Cloud)
Populates Redis with mock scan data using LIST-based queues
"""

import argparse
import json
import os
import ssl
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import redis

DEFAULT_REDIS_HOST = "redis-12531.crce206.ap-south-1-1.ec2.cloud.redislabs.com"
DEFAULT_REDIS_PORT = 12531
DEFAULT_REDIS_USER = "default"
DEFAULT_REDIS_PASSWORD = "Xk2rIW96T8ag95bsyV4q8HsnvWg4tZXL"
DEFAULT_USE_SSL = False
TTL_48_HOURS = 48 * 60 * 60
BOOLEAN_TRUE = {"1", "true", "yes", "on"}

# Queue names
QUEUE_QUEUED = "requests:queued:"
QUEUE_PROCESSING = "requests:processing:"
QUEUE_COMPLETED = "requests:completed:"
QUEUE_FAILED = "requests:failed:"
METRICS_KEY = "requests:metrics:"

THIS_DIR = Path(__file__).resolve().parent
MOCK_FILE = THIS_DIR / "mockRequest.json"


def _as_bool(value: str | None, default: bool = False) -> bool:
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


def _resolve_ssl_cert_reqs(setting: str | None) -> int:
    value = (setting or "").strip().lower()
    if value in {"none", "false", "0", "off"}:
        return ssl.CERT_NONE
    if value in {"optional", "request"}:
        return ssl.CERT_OPTIONAL
    return ssl.CERT_REQUIRED


def _connection_kwargs(force_ssl: bool | None = None) -> dict[str, Any]:
    host = os.getenv("REDIS_HOST", DEFAULT_REDIS_HOST)
    port = int(os.getenv("REDIS_PORT", DEFAULT_REDIS_PORT))
    db = int(os.getenv("REDIS_DB", 0))
    username = os.getenv("REDIS_USER", DEFAULT_REDIS_USER)
    password = os.getenv("REDIS_PASSWORD", DEFAULT_REDIS_PASSWORD)
    use_ssl_env = _as_bool(os.getenv("REDIS_USE_SSL"), DEFAULT_USE_SSL)
    use_ssl = use_ssl_env if force_ssl is None else force_ssl

    kwargs: dict[str, Any] = {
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
        kwargs["ssl_cert_reqs"] = _resolve_ssl_cert_reqs(
            os.getenv("REDIS_SSL_CERT_REQS", "none")
        )
    return kwargs


def connect_redis() -> redis.Redis:
    try:
        client = redis.Redis(**_connection_kwargs())
        client.ping()
        print(
            "✅ Connected to Redis (SSL=%s)"
            % bool(client.connection_pool.connection_kwargs.get("ssl"))
        )
        return client
    except Exception as exc:
        if _looks_like_tls_error(exc):
            print(f"⚠️  TLS handshake failed ({exc}), retrying without TLS...")
            try:
                client = redis.Redis(**_connection_kwargs(False))
                client.ping()
                print("✅ Connected to Redis (SSL=False)")
                return client
            except Exception as plain_exc:
                print(f"❌ Failed to connect without TLS: {plain_exc}")
        print(f"❌ Failed to connect to Redis: {exc}")
        sys.exit(1)


def load_mock_data() -> dict[str, Any]:
    if MOCK_FILE.exists():
        path = MOCK_FILE
    else:
        path = Path("/mocks/mockRequest.json")
    if not path.exists():
        print(f"❌ mockRequest.json not found (checked {MOCK_FILE} and {path})")
        sys.exit(1)
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        print(f"✅ Loaded mock data from {path}")
        return data
    except Exception as exc:
        print(f"❌ Failed to load mock data: {exc}")
        sys.exit(1)


def queued_requests_exist(client: redis.Redis) -> bool:
    return client.llen(QUEUE_QUEUED) > 0


def purge_existing_data(client: redis.Redis, purge_completed: bool) -> int:
    deleted = 0

    # Clear queued and processing queues
    for queue in [QUEUE_QUEUED, QUEUE_PROCESSING]:
        count = client.llen(queue)
        if count > 0:
            client.delete(queue)
            deleted += count
            print(f"  ✓ Cleared {count} items from '{queue}'")

    # Optionally clear completed and failed
    if purge_completed:
        for queue in [QUEUE_COMPLETED, QUEUE_FAILED]:
            count = client.llen(queue)
            if count > 0:
                client.delete(queue)
                deleted += count
                print(f"  ✓ Cleared {count} items from '{queue}'")

        # Clear metrics
        if client.exists(METRICS_KEY):
            client.delete(METRICS_KEY)
            deleted += 1
            print(f"  ✓ Cleared '{METRICS_KEY}'")

    return deleted


def populate_queued_requests(
    client: redis.Redis, requests: list[dict[str, Any]]
) -> int:
    total = 0
    for entry in requests:
        request_id = entry.get("id") or str(uuid.uuid4())
        payload = {
            **entry,
            "id": request_id,
            "status": "queued",
            "created_at": datetime.utcnow().isoformat(),
        }
        client.lpush(QUEUE_QUEUED, json.dumps(payload))
        total += 1
    return total


def populate_user_sessions(client: redis.Redis, sessions: list[dict[str, Any]]) -> int:
    total = 0
    for session in sessions:
        key = f"sessions:{session['session_id']}"
        client.setex(key, TTL_48_HOURS, json.dumps(session))
        total += 1
    return total


def populate_initial_metrics(client: redis.Redis) -> None:
    today = datetime.utcnow().strftime("%Y-%m-%d")
    client.hset(METRICS_KEY, f"total_scans:{today}", 0)
    client.hset(METRICS_KEY, f"successful_scans:{today}", 0)
    client.hset(METRICS_KEY, f"failed_scans:{today}", 0)
    client.hset(METRICS_KEY, "last_activity", datetime.utcnow().isoformat())
    client.expire(METRICS_KEY, 30 * 24 * 60 * 60)  # 30 days


def main():
    parser = argparse.ArgumentParser(
        description="Populate remote Redis Cloud with mock scan data."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Purge queued/processing requests before seeding.",
    )
    parser.add_argument(
        "--keep-completed",
        action="store_true",
        help="When used with --force, preserves completed/failed requests.",
    )
    args = parser.parse_args()

    client = connect_redis()
    data = load_mock_data()

    if not args.force and queued_requests_exist(client):
        print(
            "⚠️  Queued requests already exist. No data seeded. Use --force to overwrite."
        )
        sys.exit(0)

    if args.force:
        deleted = purge_existing_data(client, purge_completed=not args.keep_completed)
        print(f"🧹 Cleared {deleted} existing items")

    queued = populate_queued_requests(client, data.get("scan_requests", []))
    sessions = populate_user_sessions(client, data.get("user_sessions", []))
    populate_initial_metrics(client)

    print("\n✅ Population completed!")
    print(f"  • Requests queued: {queued}")
    print(f"  • Sessions stored: {sessions}")
    print("  • Queue lengths:")
    print(f"    - {QUEUE_QUEUED}: {client.llen(QUEUE_QUEUED)}")
    print(f"    - {QUEUE_PROCESSING}: {client.llen(QUEUE_PROCESSING)}")
    print(f"    - {QUEUE_COMPLETED}: {client.llen(QUEUE_COMPLETED)}")
    print(f"    - {QUEUE_FAILED}: {client.llen(QUEUE_FAILED)}")


if __name__ == "__main__":
    main()
