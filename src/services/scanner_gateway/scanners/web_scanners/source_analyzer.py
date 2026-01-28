import logging
import re

import requests

logger = logging.getLogger(__name__)


def analyze_source_code(target: str) -> dict:
    """
    Analyze HTML source for sensitive information
    """
    vulnerabilities = []

    try:
        response = requests.get(target, timeout=10)
        html = response.text

        # Check for credentials in comments
        comment_secrets = re.findall(
            r"<!--[\s\S]*?(?:password|credential|key|secret|admin)[\s\S]*?-->",
            html,
            re.IGNORECASE,
        )
        if comment_secrets:
            vulnerabilities.append(
                {
                    "title": "Credentials Found in HTML Comments",
                    "severity": "high",
                    "description": f"Found {len(comment_secrets)} comments containing sensitive keywords",
                    "location": target,
                    "recommendation": "Remove all sensitive information from HTML comments",
                }
            )

        # Check for hardcoded API keys
        api_keys = re.findall(
            r'(?:api[_-]?key|apikey|access[_-]?key)[\s]*[=:][\s]*["\']([^"\']+)["\']',
            html,
            re.IGNORECASE,
        )
        if api_keys:
            vulnerabilities.append(
                {
                    "title": "API Keys in Source Code",
                    "severity": "critical",
                    "description": f"Found {len(api_keys)} potential API keys in HTML",
                    "location": target,
                    "recommendation": "Never expose API keys in client-side code",
                }
            )

        # Check for TODO comments
        todos = re.findall(r"<!--[\s\S]*?TODO[\s\S]*?-->", html, re.IGNORECASE)
        if todos:
            vulnerabilities.append(
                {
                    "title": "Development Comments (TODO) Found",
                    "severity": "info",
                    "description": f"Found {len(todos)} TODO comments",
                    "location": target,
                    "recommendation": "Remove development comments from production",
                }
            )

        return {
            "status": "success",
            "target": target,
            "vulnerabilities": vulnerabilities,
        }

    except Exception as e:
        logger.error(f"Source analysis failed: {str(e)}")
        return {
            "status": "error",
            "target": target,
            "vulnerabilities": [],
            "error": str(e),
        }
