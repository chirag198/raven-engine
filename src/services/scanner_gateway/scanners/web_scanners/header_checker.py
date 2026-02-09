import logging

import requests

logger = logging.getLogger(__name__)

SECURITY_HEADERS = {
    "X-Frame-Options": {"severity": "medium", "purpose": "Clickjacking protection"},
    "X-Content-Type-Options": {
        "severity": "low",
        "purpose": "MIME-sniffing protection",
    },
    "Strict-Transport-Security": {"severity": "high", "purpose": "HTTPS enforcement"},
    "Content-Security-Policy": {
        "severity": "high",
        "purpose": "XSS/injection protection",
    },
    "X-XSS-Protection": {"severity": "low", "purpose": "Legacy XSS filter"},
    "Referrer-Policy": {"severity": "low", "purpose": "Referrer control"},
    "Permissions-Policy": {"severity": "low", "purpose": "Feature restriction"},
}


def check_security_headers(target: str) -> dict:
    """
    Analyze HTTP security headers
    """
    vulnerabilities = []

    try:
        response = requests.get(target, timeout=10, allow_redirects=True)
        headers = response.headers

        for header, info in SECURITY_HEADERS.items():
            if header not in headers:
                vulnerabilities.append(
                    {
                        "title": f"Missing Security Header: {header}",
                        "severity": info["severity"],
                        "description": f"Purpose: {info['purpose']}",
                        "location": target,
                        "recommendation": f"Add '{header}' header to HTTP responses",
                    }
                )

        # Check for information disclosure
        if "Server" in headers:
            vulnerabilities.append(
                {
                    "title": "Server Banner Disclosure",
                    "severity": "info",
                    "description": f"Server header reveals: {headers['Server']}",
                    "location": target,
                    "recommendation": "Remove or obfuscate Server header",
                }
            )

        return {
            "status": "success",
            "target": target,
            "vulnerabilities": vulnerabilities,
        }

    except Exception as e:
        logger.error(f"Header check failed: {str(e)}")
        return {
            "status": "error",
            "target": target,
            "vulnerabilities": [],
            "error": str(e),
        }
