import logging

import requests

logger = logging.getLogger(__name__)

COMMON_PATHS = [
    "admin",
    "admin.php",
    "config.php",
    ".env",
    "backup",
    "backups",
    "uploads",
    "upload",
    "sql",
    "db",
    "database",
    "test",
]


def run_directory_scan(target: str, wordlist: str = "common") -> dict:
    """
    Fast directory scanner (no dirb, no subprocess)
    Uses HEAD requests to discover common sensitive paths.
    Runtime: <1 second
    """
    logger.info(f"Fast directory scan on {target}")

    vulnerabilities = []
    discovered = []

    for path in COMMON_PATHS:
        url = f"{target.rstrip('/')}/{path}"

        try:
            r = requests.head(url, timeout=1, allow_redirects=True)

            # Interested if HTTP 200 / 301 / 302 / 403 etc.
            if r.status_code in [200, 301, 302, 401, 403]:
                discovered.append(url)

        except Exception:
            pass  # Ignore failures, keep speed high

    if discovered:
        vulnerabilities.append(
            {
                "title": "Sensitive Directories/Files Discovered",
                "severity": "medium",
                "description": f"Found {len(discovered)} paths: {', '.join(discovered[:5])}",
                "location": target,
                "recommendation": "Restrict access to sensitive directories",
            }
        )

    return {
        "status": "success",
        "target": target,
        "vulnerabilities": vulnerabilities,
        "raw_output": discovered,
    }
