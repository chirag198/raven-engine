#!/usr/bin/env python3
"""
Redis Mock Data Population Script (remote Redis Cloud)
Populates Redis with mock scan data and sets 48-hour expiration
"""

import argparse
import json
import os
import ssl
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

import redis

DEFAULT_REDIS_HOST = "redis-12531.crce206.ap-south-1-1.ec2.cloud.redislabs.com"
DEFAULT_REDIS_PORT = 12531
DEFAULT_REDIS_USER = "default"
DEFAULT_REDIS_PASSWORD = "Xk2rIW96T8ag95bsyV4q8HsnvWg4tZXL"
DEFAULT_USE_SSL = False
TTL_48_HOURS = 48 * 60 * 60
BOOLEAN_TRUE = {"1", "true", "yes", "on"}

THIS_DIR = Path(__file__).resolve().parent
MOCK_FILE = THIS_DIR / "mockRequest.json"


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
        print("✅ Connected to Redis (SSL=%s)" % bool(client.connection_pool.connection_kwargs.get("ssl")))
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


def load_mock_data() -> Dict[str, Any]:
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


def pending_requests_exist(client: redis.Redis) -> bool:
    return bool(client.keys("request:pending:*"))


def purge_existing_data(client: redis.Redis, purge_completed: bool) -> int:
    patterns = [
        "request:pending:*",
        "request:processing:*",
    ]
    if purge_completed:
        patterns.append("request:completed:*")
    deleted = 0
    for pattern in patterns:
        keys = client.keys(pattern)
        if keys:
            client.delete(*keys)
            deleted += len(keys)
            print(f"  ✓ Deleted {len(keys)} keys matching '{pattern}'")
    if purge_completed and client.exists("completions:recent"):
        client.delete("completions:recent")
        deleted += 1
        print("  ✓ Deleted 'completions:recent'")
    return deleted


def populate_pending_requests(client: redis.Redis, requests: List[Dict[str, Any]]) -> int:
    total = 0
    for entry in requests:
        request_id = entry.get("id") or str(uuid.uuid4())
        payload = {
            **entry,
            "id": request_id,
            "status": "pending",
            "created_at": datetime.utcnow().isoformat(),
        }
        client.setex(f"request:pending:{request_id}", TTL_48_HOURS, json.dumps(payload))
        total += 1
    return total


def populate_user_sessions(client: redis.Redis, sessions: List[Dict[str, Any]]) -> int:
    total = 0
    for session in sessions:
        key = f"session:{session['session_id']}"
        client.setex(key, TTL_48_HOURS, json.dumps(session))
        client.sadd("sessions:active", session["session_id"])
        client.expire("sessions:active", TTL_48_HOURS)
        total += 1
    return total


def populate_metrics(client: redis.Redis, metrics: Dict[str, Any]) -> None:
    for key, value in metrics.items():
        client.setex(f"metrics:{key}", TTL_48_HOURS, json.dumps(value))
    client.setex("metrics:all", TTL_48_HOURS, json.dumps(metrics))


def populate_auxiliary_data(client: redis.Redis) -> None:
    samples = [
        {
            "key": "scan:nmap:test_quick",
            "data": {"type": "nmap", "result": "quick scan completed", "ports": [22, 80]},
        },
        {
            "key": "scan:nikto:test_web",
            "data": {"type": "nikto", "result": "web scan completed", "vulns": 3},
        },
    ]
    for sample in samples:
        client.setex(sample["key"], TTL_48_HOURS, json.dumps(sample["data"]))
    info = {
        "populated_at": datetime.utcnow().isoformat(),
        "expires_at": (datetime.utcnow() + timedelta(hours=48)).isoformat(),
        "total_keys": client.dbsize(),
        "auto_cleanup": True,
    }
    client.setex("system:population_info", TTL_48_HOURS, json.dumps(info))
    client.setex("system:cleanup_trigger", TTL_48_HOURS, "trigger_cleanup")


def main():
    parser = argparse.ArgumentParser(description="Populate remote Redis Cloud with mock scan data.")
    parser.add_argument("--force", action="store_true", help="Purge pending/processing requests before seeding.")
    parser.add_argument(
        "--keep-completed",
        action="store_true",
        help="When used with --force, preserves completed requests/history.",
    )
    args = parser.parse_args()

    client = connect_redis()
    data = load_mock_data()

    if not args.force and pending_requests_exist(client):
        print("⚠️  Pending requests already exist. No data seeded. Use --force to overwrite.")
        sys.exit(0)

    if args.force:
        deleted = purge_existing_data(client, purge_completed=not args.keep_completed)
        print(f"🧹 Cleared {deleted} existing request keys")

    queued = populate_pending_requests(client, data.get("scan_requests", []))
    sessions = populate_user_sessions(client, data.get("user_sessions", []))
    populate_metrics(client, data.get("system_metrics", {}))
    populate_auxiliary_data(client)

    print("\n✅ Population completed!")
    print(f"  • Pending requests queued: {queued}")
    print(f"  • Sessions stored: {sessions}")
    print(f"  • Total keys after seeding: {client.dbsize()}")
    print("  • Data will auto-expire in 48 hours")


if __name__ == "__main__":
    main()