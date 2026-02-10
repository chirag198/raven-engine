"""API vulnerability scanner: detect over-exposure, IDOR, excessive data.

Probes API endpoints (optionally from OpenAPI spec) with altered IDs/params
and compares responses to flag IDOR, oversized or sensitive responses.
"""

import re
from typing import Any

import requests

from settings import Settings
from src.utils.logger import get_logger

logger = get_logger(__name__)
config = Settings()


def _normalize_url(base: str, path: str) -> str:
    base = base.rstrip("/")
    path = path if path.startswith("/") else f"/{path}"
    return f"{base}{path}"


def _probe_idor(
    base_url: str,
    path_template: str,
    param_id: str,
    auth_headers: dict | None,
    timeout: int | None = None,
) -> list[dict]:
    """Probe for IDOR by substituting different IDs in path or query."""
    if timeout is None:
        timeout = config.timeouts.api_scan_timeout
    vulns = []
    # Replace {id} or :id in path with different values
    test_ids = ["1", "2", "999", "0", "admin"]
    for tid in test_ids:
        path = path_template.replace("{id}", tid).replace("{userId}", tid).replace(":id", tid)
        url = _normalize_url(base_url, path)
        try:
            r = requests.get(
                url,
                headers=auth_headers or {},
                timeout=timeout,
            )
            # If we get 200 for another ID with same auth, might be IDOR
            if r.status_code == 200 and tid not in ("1", "2"):
                try:
                    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else None
                    if data and isinstance(data, dict) and len(str(data)) > 200:
                        vulns.append({
                            "type": "possible_idor",
                            "endpoint": url,
                            "message": f"Endpoint returned 200 for id={tid}; verify authorization checks.",
                            "severity": "medium",
                        })
                except Exception:
                    pass
        except requests.RequestException:
            pass
    return vulns


def _check_response_size_and_fields(
    base_url: str,
    path: str,
    auth_headers: dict | None,
    sensitive_keys: tuple[str, ...] = ("password", "token", "secret", "email", "ssn"),
    timeout: int | None = None,
) -> list[dict]:
    """Check if response is oversized or contains sensitive keys."""
    if timeout is None:
        timeout = config.timeouts.api_scan_timeout
    vulns = []
    url = _normalize_url(base_url, path)
    try:
        r = requests.get(url, headers=auth_headers or {}, timeout=timeout)
        if r.status_code != 200:
            return vulns
        ct = r.headers.get("content-type", "")
        if "json" in ct:
            try:
                data = r.json()
                if isinstance(data, list) and len(data) > 100:
                    vulns.append({
                        "type": "over_exposure",
                        "endpoint": url,
                        "message": f"List endpoint returned {len(data)} items; consider pagination.",
                        "severity": "low",
                    })
                if isinstance(data, dict):
                    def find_keys(obj: Any, prefix: str = "") -> list[str]:
                        if isinstance(obj, dict):
                            for k, v in obj.items():
                                key = f"{prefix}.{k}" if prefix else k
                                if k.lower() in sensitive_keys:
                                    yield key
                                yield from find_keys(v, key)
                        elif isinstance(obj, list) and obj:
                            yield from find_keys(obj[0], f"{prefix}[]")
                    found = list(find_keys(data))
                    if found:
                        vulns.append({
                            "type": "sensitive_data",
                            "endpoint": url,
                            "message": f"Response may contain sensitive keys: {found[:5]}",
                            "severity": "medium",
                        })
            except ValueError:
                pass
    except requests.RequestException:
        pass
    return vulns


def run_api_scan(
    target: str,
    openapi_spec_url: str | None = None,
    auth_headers: dict | None = None,
    timeout: int | None = None,
) -> dict[str, Any]:
    """Run API vulnerability checks. target = base URL (e.g. http://api:8080)."""
    if timeout is None:
        timeout = config.timeouts.api_scan_timeout
    vulnerabilities = []
    paths_to_check = ["/", "/users", "/api/users", "/api/v1/users", "/health"]

    if openapi_spec_url:
        try:
            r = requests.get(openapi_spec_url, timeout=timeout)
            if r.status_code == 200:
                spec = r.json()
                paths = spec.get("paths", {})
                paths_to_check = list(paths.keys())[:20]
        except Exception as e:
            logger.warning("Could not load OpenAPI spec: %s", e)

    for path in paths_to_check:
        vulns = _check_response_size_and_fields(target, path, auth_headers, timeout=timeout)
        vulnerabilities.extend(vulns)
        if re.search(r"\{id\}|\{userId\}|:id", path):
            vulns_idor = _probe_idor(target, path, "id", auth_headers, timeout=timeout)
            vulnerabilities.extend(vulns_idor)

    return {
        "status": "success",
        "target": target,
        "vulnerabilities": vulnerabilities,
        "results": {"count": len(vulnerabilities), "paths_checked": len(paths_to_check)},
    }


class APIVulnerabilityScanner:
    """Scanner for API over-exposure and IDOR."""

    def scan(self, target: str, **kwargs) -> dict[str, Any]:
        return run_api_scan(
            target=target,
            openapi_spec_url=kwargs.get("openapi_spec_url"),
            auth_headers=kwargs.get("auth_headers"),
            timeout=kwargs.get("timeout"),
        )
