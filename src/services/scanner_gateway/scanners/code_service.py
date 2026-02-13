"""Code scanner service: CodeQL via Scanner Service container.

All scanning tools (including CodeQL) run in the scanner Docker image.
Backend calls scanner-service HTTP API; no tools run on the backend.
"""

import logging
import os

import requests

from settings import Settings
from src.services.scanner_gateway.scanners.base import BaseScanner
from src.utils.logger import get_logger

logger = get_logger(__name__)
config = Settings()


class CodeScannerService(BaseScanner):
    """Code scanner using CodeQL in the remote Scanner Service container.

    target: path to source root as seen inside the scanner container (e.g. /app/input/code).
    When using Docker, mount the same path in scanner-service (e.g. ./input:/app/input).
    """

    SCANNER_SERVICE_URL = os.getenv(
        "SCANNER_SERVICE_URL",
        "http://scanner-service:8100",
    )

    def scan(self, target: str, **kwargs):
        logger.info("CodeScannerService: analyzing %s via scanner-service", target)
        language = kwargs.get("language", "python")

        try:
            response = requests.post(
                f"{self.SCANNER_SERVICE_URL}/scan/codeql",
                json={"source_path": target, "language": language},
                timeout=config.timeouts.code_scan_timeout,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError as e:
            logger.error("Cannot connect to scanner service at %s: %s", self.SCANNER_SERVICE_URL, e)
            return {
                "status": "error",
                "target": target,
                "vulnerabilities": [],
                "results": {},
                "error": "Scanner service unavailable. Ensure scanner-service is running (Docker).",
            }
        except requests.exceptions.Timeout:
            return {
                "status": "error",
                "target": target,
                "vulnerabilities": [],
                "results": {},
                "error": f"CodeQL scan timed out after {config.timeouts.code_scan_timeout} seconds",
            }
        except requests.exceptions.HTTPError as e:
            detail = e.response.json().get("detail", e.response.text) if e.response else str(e)
            return {
                "status": "error",
                "target": target,
                "vulnerabilities": [],
                "results": {},
                "error": detail,
            }
