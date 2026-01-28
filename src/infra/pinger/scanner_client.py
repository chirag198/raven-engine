#!/usr/bin/env python3
"""
Scanner Client for Pinger Service
Handles communication with scanner-gateway service
"""

import logging
import os
from typing import Any

import requests

logger = logging.getLogger(__name__)


class ScannerClient:
    def __init__(self):
        # Use environment variables; fallback to defaults for local dev
        self.backend_api_url = os.getenv("BACKEND_API_URL", "http://127.0.0.1:8000")
        self.scanner_gateway_url = os.getenv(
            "SCANNER_GATEWAY_URL", "http://127.0.0.1:8100"
        )
        self.timeout = 300  # 5 minutes timeout for scans

    def is_scanner_available(self) -> dict[str, bool]:
        status = {
            "backend_api": False,
            "scanner_gateway": False,
        }

        try:
            requests.get(f"{self.backend_api_url}/", timeout=3)
            status["backend_api"] = True
        except Exception:
            status["backend_api"] = False

        try:
            r = requests.get(f"{self.scanner_gateway_url}/", timeout=3)
            status["scanner_gateway"] = r.status_code == 200
        except Exception:
            status["scanner_gateway"] = False

        return status

    def execute_scan(self, request: dict[str, Any]) -> dict[str, Any]:
        """
        Execute scan request through scanner-gateway.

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
                f"{self.scanner_gateway_url}/api/scan",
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

    def get_scanner_stats(self) -> dict[str, Any]:
        availability = self.is_scanner_available()

        stats = {
            "backend_api": {
                "available": availability["backend_api"],
                "url": self.backend_api_url,
            },
            "scanner_gateway": {
                "available": availability["scanner_gateway"],
                "url": self.scanner_gateway_url,
            },
        }
        return stats
