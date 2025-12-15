#!/usr/bin/env python3
"""
Scanner Client for Pinger Service
Handles communication with scanner services
"""

import requests
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class ScannerClient:
    def __init__(self):
        self.go_middleware_url = "http://127.0.0.1:5000"
        self.python_backend_url = "http://127.0.0.1:8000"
        self.timeout = 300  # 5 minutes timeout for scans

    def is_scanner_available(self) -> Dict[str, bool]:
        status = {
            "go_middleware": False,
            "python_backend": False,
        }

        try:
            requests.get(f"{self.go_middleware_url}/", timeout=3)
            status["go_middleware"] = True
        except Exception:
            status["go_middleware"] = False

        try:
            r = requests.get(f"{self.python_backend_url}/", timeout=3)
            status["python_backend"] = r.status_code == 200
        except Exception:
            status["python_backend"] = False

        return status

    def execute_scan(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute scan request through Go middleware.

        IMPORTANT:
        - system scans ALREADY return final scan_results → return as-is
        - web scans need wrapping later
        """
        scan_type = request.get("scanType", "")
        target = request.get("target", "")

        logger.info("🔍 Executing %s scan on %s", scan_type, target)

        scan_request = {
            "userId": request.get("user_id", "system"),
            "authToken": "VALID_TOKEN",
            "scanType": scan_type,
            "target": target,
            "status": "processing",
        }

        try:
            response = requests.post(
                f"{self.go_middleware_url}/scan",
                json=scan_request,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"},
            )

            if response.status_code != 200:
                return {
                    "status": "error",
                    "error": f"Scanner returned {response.status_code}",
                    "target": target,
                    "scanType": scan_type,
                }

            result = response.json()

            # 🔑 CRITICAL FIX:
            # If this ALREADY looks like final scan_results, return it AS-IS
            if (
                isinstance(result, dict)
                and result.get("scanType") == scan_type
                and "scanner_results" in result
                and "summary" in result
            ):
                logger.info("✅ Wrapping FINAL scan_results for RequestProcessor")

                return result


            # Otherwise, return raw result (web scan path)
            return result

        except requests.exceptions.Timeout:
            return {
                "status": "timeout",
                "error": f"Scan timeout for {target}",
                "target": target,
                "scanType": scan_type,
            }

        except Exception as exc:
            logger.exception("Scan failed")
            return {
                "status": "error",
                "error": str(exc),
                "target": target,
                "scanType": scan_type,
            }

    def get_scanner_stats(self) -> Dict[str, Any]:
        availability = self.is_scanner_available()

        stats = {
            "go_middleware": {
                "available": availability["go_middleware"],
                "url": self.go_middleware_url,
            },
            "python_backend": {
                "available": availability["python_backend"],
                "url": self.python_backend_url,
            },
        }

        return stats
