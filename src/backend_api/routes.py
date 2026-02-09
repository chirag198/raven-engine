"""Shared scanner API routes."""

import asyncio
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any
import uuid

import requests
from fastapi import APIRouter, HTTPException

from src.backend_api.models import (
    AIReadinessResponse,
    MitigationRequest,
    MitigationResponse,
    ScanRequest,
    VulnerabilityResponse,
    WebScanRequest,
)
from src.services.scanner_gateway.service import ScanService
from src.services.mitigator_gateway.service import MitigationService
from src.common.job_queue import get_job_manager
from src.mitigator.workflows.factory import WorkflowFactory
from src.mitigator.config.models.mitigation_config import MitigationConfig
from src.mitigator.enums import SupportedLanguages

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", tags=["health"])
async def root() -> dict[str, Any]:
    """Health check and service information, including redis and job queue."""
    job_manager = get_job_manager()
    job_queue_health = job_manager.is_healthy()

    return {
        "status": "operational",
        "service": "RAVEN Security Scanner API",
        "version": "2.0.0",
        "tools": ["nmap", "nikto", "sqlmap", "dirb"],
        "redis": {
            "connected": job_queue_health.get("redis_connected", False),
            "healthy": job_queue_health.get("healthy", False),
        },
        "job_queue": {
            "available": job_queue_health.get("job_queue_available", False),
        },
        "timestamp": datetime.now().isoformat(),
    }


@router.get("/api/ai-readiness", response_model=AIReadinessResponse, tags=["health"])
def ai_readiness() -> dict[str, Any]:
    """Check if the AI system is ready and the LLM is working.

    Returns:
        AI readiness status with provider info and test result.
    """
    from src.common.model_client.factory import get_language_model_client
    from settings import Settings

    try:
        # Get current configuration
        config = Settings()
        provider = config.llm.provider
        model = config.llm.model

        # Attempt to initialize the LLM
        llm = get_language_model_client()

        if llm is None:
            logger.warning("AI readiness check failed: No LLM provider available")
            return {
                "ready": False,
                "provider": provider,
                "model": model,
                "message": "No LLM provider available",
                "error": "Failed to initialize any LLM provider",
            }

        # Try to invoke the LLM with a simple test
        try:
            test_prompt = "Respond with 'OK' only."
            response = llm.invoke(test_prompt)
            logger.info(f"AI readiness check passed: {type(llm).__name__} (model: {model})")
            return {
                "ready": True,
                "provider": provider,
                "model": model,
                "message": f"✅ AI system is ready using {type(llm).__name__}",
                "error": None,
            }
        except Exception as e:
            logger.error(f"AI readiness check failed - LLM invocation error: {e}")
            return {
                "ready": False,
                "provider": provider,
                "model": model,
                "message": "LLM initialized but invocation failed",
                "error": str(e),
            }
    except Exception as e:
        logger.error(f"AI readiness check failed: {e}")
        return {
            "ready": False,
            "provider": "unknown",
            "model": "unknown",
            "message": "Failed to check AI readiness",
            "error": str(e),
        }


@router.post("/api/scan", tags=["scanning"])
def scan_nmap(request: ScanRequest) -> dict[str, Any]:
    """Execute system scan via ScanService.

    Args:
        request: Scan request with target and scan_type.

    Returns:
        Scan results from system scanner.

    Raises:
        HTTPException: If scan execution fails.
    """
    logger.info(f"System scan requested: {request.target} ({request.scan_type})")

    try:
        result = ScanService.execute_system_scan(
            target=request.target,
            variant=request.scan_type,
        )
        return result
    except ValueError as e:
        logger.error(f"Invalid scan request: {e}")
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.error(f"Scan failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/api/web-vuln-scan", response_model=VulnerabilityResponse, tags=["scanning"])
def web_vulnerability_scan(request: WebScanRequest) -> dict[str, Any]:
    """Execute web vulnerability scan via ScanService.

    Args:
        request: Web scan request with target URL.

    Returns:
        Normalized vulnerability response.

    Raises:
        HTTPException: If scan execution fails.
    """
    logger.info(f"Web vulnerability scan requested: {request.target}")

    try:
        result = ScanService.execute_web_scan(target=request.target)
        return {
            "status": result.get("status", "success"),
            "target": result.get("target", request.target),
            "vulnerabilities": result.get("vulnerabilities", []),
            "results": result.get("results"),
        }
    except Exception as e:
        logger.error(f"Web scan failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/api/mitigate", response_model=MitigationResponse, tags=["mitigation"])
async def submit_mitigation_job(request: MitigationRequest) -> dict[str, Any]:
    """Submit vulnerability mitigation job.

    Forwards request to Mitigator Service microservice (port 8200).
    Jobs are queued asynchronously. API returns immediately with job_id.
    Client polls /api/jobs/{job_id} to check status and retrieve results.

    Args:
        request: Mitigation request with target, vulnerabilities, options.

    Returns:
        Job submission response with job_id.

    Raises:
        HTTPException: If request validation fails or service unavailable.
    """
    mitigator_service_url = os.getenv(
        "MITIGATOR_SERVICE_URL",
        "http://mitigator-service:8200"  # Docker network
    )

    job_id = str(uuid.uuid4())
    logger.info(f"Mitigation job submitted: {job_id}")
    logger.info(f"  Target: {request.sarif_report_path}")
    logger.info(f"  Language: {request.source_language}")

    try:
        # Validate input paths exist
        sarif_path = Path(request.sarif_report_path)
        source_path = Path(request.source_code_path)

        if not sarif_path.exists():
            raise ValueError(f"SARIF report not found: {request.sarif_report_path}")
        if not source_path.exists():
            raise ValueError(f"Source code path not found: {request.source_code_path}")

        # Prepare job payload for mitigator service
        job_payload = {
            "sarif_report_path": str(sarif_path),
            "source_code_path": str(source_path),
            "source_language": request.source_language,
            "output_path": request.output_path,
        }

        # Call mitigator service via HTTP
        logger.debug(f"Calling mitigator service: {mitigator_service_url}/mitigate")

        response = requests.post(
            f"{mitigator_service_url}/mitigate",
            json=job_payload,
            timeout=30,
        )

        response.raise_for_status()
        mitigator_response = response.json()

        # Extract job_id from mitigator service response
        mitigator_job_id = mitigator_response.get("job_id", job_id)
        status = mitigator_response.get("status", "queued")

        logger.info(f"Job {mitigator_job_id} queued successfully in mitigator service")

        return {
            "status": status,
            "workflow_id": mitigator_job_id,
            "message": mitigator_response.get("message", "Mitigation job submitted successfully"),
            "output_path": None,
            "checkpoint_path": None,
        }

    except ValueError as e:
        logger.error(f"Invalid mitigation request: {e}")
        raise HTTPException(status_code=400, detail=str(e)) from e
    except requests.exceptions.ConnectionError as e:
        logger.error(f"Cannot connect to mitigator service at {mitigator_service_url}: {e}")
        raise HTTPException(
            status_code=503,
            detail=f"Mitigator service unavailable: {str(e)}"
        ) from e
    except requests.exceptions.Timeout:
        logger.error("Mitigator service request timeout")
        raise HTTPException(
            status_code=504,
            detail="Mitigator service timeout"
        ) from None
    except requests.exceptions.HTTPError as e:
        logger.error(f"Mitigator service error: {e.response.status_code}")
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Mitigator service error: {e.response.text}"
        ) from e
    except Exception as e:
        logger.error(f"Failed to submit mitigation job: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/api/jobs/{job_id}", tags=["jobs"])
async def get_job_status(job_id: str) -> dict[str, Any]:
    """Get status of a submitted job.

    Queries Mitigator Service for job status. Returns current state
    and results if completed.

    Args:
        job_id: Job identifier from submission response.

    Returns:
        Job status with current state and results (if completed).

    Raises:
        HTTPException: If job not found.
    """
    mitigator_service_url = os.getenv(
        "MITIGATOR_SERVICE_URL",
        "http://mitigator-service:8200"  # Docker network
    )

    logger.debug(f"Job status requested: {job_id}")

    try:
        # Query mitigator service for job status
        logger.debug(f"Calling mitigator service: {mitigator_service_url}/mitigate/status/{job_id}")

        response = requests.get(
            f"{mitigator_service_url}/mitigate/status/{job_id}",
            timeout=10,
        )

        if response.status_code == 404:
            logger.warning(f"Job not found: {job_id}")
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

        response.raise_for_status()
        job_status = response.json()

        return {
            "job_id": job_id,
            "status": job_status.get("status", "unknown"),
            "created_at": job_status.get("timestamp"),
            "started_at": job_status.get("started_at"),
            "completed_at": job_status.get("completed_at"),
            "result": job_status.get("result"),
            "error": job_status.get("error"),
        }

    except requests.exceptions.ConnectionError as e:
        logger.error(f"Cannot connect to mitigator service at {mitigator_service_url}: {e}")
        raise HTTPException(
            status_code=503,
            detail=f"Mitigator service unavailable: {str(e)}"
        ) from e
    except requests.exceptions.Timeout:
        logger.error("Mitigator service request timeout")
        raise HTTPException(
            status_code=504,
            detail="Mitigator service timeout"
        ) from None
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found") from e
        logger.error(f"Mitigator service error: {e.response.status_code}")
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Mitigator service error: {e.response.text}"
        ) from e
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get job status {job_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e
