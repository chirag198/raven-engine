#!/usr/bin/env python3
"""
Request Processor for Pinger Service
Handles the processing of scan requests
"""

import json
import logging
import os
import requests
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from .redis_client import RedisClient
from .result_formatter import ResultFormatter
from .scanner_client import ScannerClient

logger = logging.getLogger(__name__)


def _env_true(value: Optional[str], default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class RequestProcessor:
    def __init__(self) -> None:
        self.redis_client = RedisClient()
        self.scanner_client = ScannerClient()
        self.result_formatter = ResultFormatter()
        self.auto_seed = _env_true(
            os.getenv("USE_MOCK_REQUESTS", os.getenv("ENABLE_MOCK_REQUESTS")),
            False
        )

    def load_mock_data(self) -> List[Dict[str, Any]]:
        paths = [
            "/app/mocks/mockRequest.json",
            "/mocks/mockRequest.json",
            "./mocks/mockRequest.json",
            "/app/redis/mocks/mockRequest.json",
        ]
        for path in paths:
            try:
                if os.path.exists(path):
                    with open(path, "r", encoding="utf-8") as fh:
                        data = json.load(fh)
                    logger.info("✅ Loaded mock data from %s", path)
                    return data.get("scan_requests", [])
            except Exception as exc:
                logger.debug("Failed to load mock data from %s: %s", path, exc)

        logger.warning("⚠️  No mock data file found; mock fallback not available.")
        return []

    def _create_basic_mock_data(self) -> List[Dict[str, Any]]:
        return [
            {
                "user_id": "system_user_001",
                "project_id": "proj_target_system_001",
                "auth_token": "mock_token",
                "target": "target",
                "scanType": "system-full",
                "status": "queued",
            },
        ]

    def ensure_requests_available(self) -> bool:
        """Make sure queued jobs exist before the pinger starts running."""
        try:
            self.redis_client._debug_list_keys()

            queued_count = self.redis_client.get_queue_length(
                RedisClient.QUEUE_QUEUED
            )

            logger.info(
                "📋 Queue check: %s has %d request(s)",
                RedisClient.QUEUE_QUEUED,
                queued_count,
            )

            if queued_count > 0:
                return True

            if not self.auto_seed:
                logger.info("ℹ️ Queue is empty; waiting for requests from backend.")
                return False

            logger.info("🔄 Auto-seeding mock requests")
            mock_data = self.load_mock_data() or self._create_basic_mock_data()
            populated = self.redis_client.populate_mock_requests(mock_data)
            return populated > 0

        except Exception as exc:
            logger.error("Failed to ensure requests availability: %s", exc)
            return False

    def validate_request(self, request: Dict[str, Any]) -> Tuple[bool, str, str]:
        """Validate a request before processing."""
        auth_token = request.get("auth_token", request.get("authToken", ""))
        if not auth_token:
            return False, "Missing authentication token", "auth_failed"

        target = request.get("target", "")
        if not target:
            return False, "No target specified", "invalid_request"

        scan_type = request.get("scanType", request.get("scan_type", ""))
        if scan_type == "web" and target.startswith(("http://", "https://")):
            try:
                response = requests.head(
                    target, timeout=5, allow_redirects=True
                )
                if response.status_code >= 500:
                    return False, f"Target returned {response.status_code}", "host_unreachable"
            except requests.exceptions.ConnectionError:
                return False, f"Cannot connect to target: {target}", "host_unreachable"
            except requests.exceptions.Timeout:
                return False, f"Connection timeout: {target}", "host_unreachable"
            except Exception as e:
                logger.warning("Target validation warning: %s", e)

        return True, "", ""

    def process_single_request(self, request: Dict[str, Any]) -> bool:
        request_id = request.get("id", "unknown")
        target = request.get("target", "unknown")
        scan_type = request.get("scanType", request.get("scan_type", "unknown"))

        try:
            logger.info(
                "🔄 Processing request %s: %s scan of %s",
                request_id,
                scan_type,
                target,
            )

            is_valid, error_msg, error_type = self.validate_request(request)
            if not is_valid:
                self.redis_client.push_to_failed(request, error_msg, error_type)
                return False

            if not self.redis_client.push_to_processing(request):
                return False

            logger.info("🔍 Executing scan for request %s...", request_id)
            scan_results = self.scanner_client.execute_scan(request)

            if scan_results.get("status") in {"error", "timeout"}:
                self.redis_client.push_to_failed(
                    request,
                    scan_results.get("error", "Scan failed"),
                    scan_results.get("status"),
                )
                return False

            # 🔑 IMPORTANT FIX:
            # If scanner already returned FINAL scan_results (system scan),
            # do NOT wrap or modify it.
            final_results = scan_results
            if (
                isinstance(scan_results, dict)
                and scan_results.get("scanType") == request.get("scanType")
                and "scanner_results" in scan_results
            ):
                final_results = scan_results

            if self.redis_client.push_to_completed(request, final_results):
                formatted = self.result_formatter.format_scan_results(
                    {**request, "completed_at": datetime.utcnow().isoformat()},
                    final_results,
                )
                print(formatted)
                logger.info("✅ Successfully processed request %s", request_id)
                return True

            return False

        except Exception as exc:
            logger.error(
                "Failed to process request %s: %s",
                request_id,
                exc,
                exc_info=True,
            )
            self.redis_client.push_to_failed(request, str(exc), "processing_error")
            return False

    def process_all_queued_requests(self) -> int:
        try:
            processed = 0
            failed = 0

            while True:
                request = self.redis_client.pop_queued_request()
                if request is None:
                    break

                if self.process_single_request(request):
                    processed += 1
                else:
                    failed += 1

            if processed or failed:
                logger.info(
                    "📊 Batch complete: %d processed, %d failed",
                    processed,
                    failed,
                )

            return processed

        except Exception as exc:
            logger.error("Failed to process queued requests: %s", exc, exc_info=True)
            return 0

    def get_system_status(self) -> Dict[str, Any]:
        return {
            "redis": self.redis_client.get_stats(),
            "scanners": self.scanner_client.get_scanner_stats(),
            "metrics": self.redis_client.get_metrics(),
            "timestamp": datetime.utcnow().isoformat(),
        }

    def cleanup_old_data(self) -> int:
        return self.redis_client.cleanup_old_data()
