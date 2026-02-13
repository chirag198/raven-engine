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
    APIScanRequest,
    CodeQLScanRequest,
    MitigationListResponse,
    MitigationRequest,
    MitigationResponse,
    MitigationSummaryItem,
    ScanListResponse,
    ScanRequest,
    ScanResponse,
    ScanSummaryItem,
    SonarQubeCredentialsRequest,
    SonarQubeCredentialsResponse,
    SonarQubeProjectsResponse,
    SonarQubeScanRequest,
    SonarQubeScanResponse,
    SystemMitigationRequest,
    SystemRollbackRequest,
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


# ============================================================================
# Background Task Helpers
# ============================================================================

async def _execute_scan_background(scan_id: str, target: str, scan_type_str: str) -> None:
    """Execute scan in background and update job status.

    Args:
        scan_id: Scan job identifier
        target: Target to scan
        scan_type_str: Type of scan to execute
    """
    job_manager = get_job_manager()

    try:
        job_manager.set_processing(scan_id)
        logger.info(f"Background scan started: {scan_id}")

        # Execute blocking scan in a worker thread so the event loop stays responsive
        result = await asyncio.to_thread(
            ScanService.execute_system_scan,
            target=target,
            variant=scan_type_str,
        )

        job_manager.set_completed(scan_id, result)
        logger.info(f"Background scan completed: {scan_id}")

    except Exception as scan_error:
        logger.error(f"Background scan failed for {scan_id}: {scan_error}", exc_info=True)
        job_manager.set_failed(scan_id, str(scan_error))


async def _execute_system_mitigation_background(
    mitigation_id: str,
    target: str,
    vulnerability_context: dict[str, Any],
    user_consent_to_execute: bool,
    allow_dangerous_actions: bool,
) -> None:
    """Execute system mitigation in background and update job status."""
    job_manager = get_job_manager()

    try:
        job_manager.set_processing(mitigation_id)
        logger.info("Background system mitigation started: %s", mitigation_id)

        def _run_mitigation_sync() -> dict[str, Any]:
            return asyncio.run(
                MitigationService.execute_mitigation(
                    mitigation_type="system",
                    target=target,
                    vulnerability_context=vulnerability_context,
                    auto_fix=True,
                    user_consent_to_execute=user_consent_to_execute,
                    allow_dangerous_actions=allow_dangerous_actions,
                )
            )

        result = await asyncio.to_thread(_run_mitigation_sync)
        job_manager.set_completed(mitigation_id, result)
        logger.info("Background system mitigation completed: %s", mitigation_id)
    except Exception as mitigation_error:
        logger.error(
            "Background system mitigation failed for %s: %s",
            mitigation_id,
            mitigation_error,
            exc_info=True,
        )
        job_manager.set_failed(mitigation_id, str(mitigation_error))


async def _execute_sonarqube_scan_background(
    scan_id: str,
    target: str,
    project_key: str | None,
    token: str | None,
    organization: str | None,
    endpoint: str | None,
    include_hotspots: bool,
) -> None:
    """Execute SonarQube scan in background and update job status."""
    job_manager = get_job_manager()

    try:
        job_manager.set_processing(scan_id)
        logger.info(f"Background SonarQube scan started: {scan_id}")

        # Build scan kwargs
        scan_kwargs = {
            "project_key": project_key,
            "token": token,
            "organization": organization,
            "endpoint": endpoint,
            "include_hotspots": include_hotspots,
        }
        # Remove None values to use defaults from config
        scan_kwargs = {k: v for k, v in scan_kwargs.items() if v is not None}

        # Execute scan in thread pool
        result = await asyncio.to_thread(
            ScanService.execute_sonarqube_scan,
            target=target,
            **scan_kwargs
        )

        job_manager.set_completed(scan_id, result)
        logger.info(f"Background SonarQube scan completed: {scan_id}")

    except Exception as scan_error:
        logger.error(f"Background SonarQube scan failed for {scan_id}: {scan_error}", exc_info=True)
        job_manager.set_failed(scan_id, str(scan_error))


# ============================================================================
# Health & Status Endpoints
# ============================================================================

@router.get("/", tags=["health"])
async def root() -> dict[str, Any]:
    """Health check and service information, including redis and job queue."""
    job_manager = get_job_manager()
    job_queue_health = job_manager.is_healthy()

    return {
        "status": "operational",
        "service": "RAVEN Security Scanner API",
        "version": "2.0.0",
        "tools": ["nmap", "nikto", "sqlmap", "dirb", "codeql", "sonarqube"],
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
                "message": f"AI system is ready using {type(llm).__name__}",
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


# ============================================================================
# System (Nmap) Scanning Endpoints
# ============================================================================

@router.post("/api/scan", response_model=ScanResponse, tags=["scanning"])
async def scan_nmap(request: ScanRequest) -> dict[str, Any]:
    """Submit system scan to job queue.

    Demo mode (DEV_MODE=true): scan_id is optional; if omitted, one is generated.
    Production: scan_id is required. In both modes, a scan_id that is already
    in use (stored in Redis) is rejected with 409. Scan IDs and job state are
    stored in Redis for GET /api/jobs/{job_id}.

    Args:
        request: Scan request with target, scan_type, and optional scan_id (required in production).

    Returns:
        Scan submission response including scan_id for tracking.
    """
    from settings import Settings
    config = Settings()
    job_manager = get_job_manager()

    # Resolve scan_id: demo = optional (generate if missing); production = required.
    # Reject if scan_id is already in use (any mode).
    if config.development.dev_mode:
        if request.scan_id:
            if job_manager.get_job_status(request.scan_id) is not None:
                raise HTTPException(
                    status_code=409,
                    detail="scan_id already in use; each scan must have a unique ID.",
                )
            scan_id = request.scan_id
        else:
            scan_id = str(uuid.uuid4())
            while job_manager.get_job_status(scan_id) is not None:
                scan_id = str(uuid.uuid4())
            logger.info(f"[DEV MODE] Auto-generated scan_id: {scan_id}")
    else:
        if not request.scan_id:
            raise HTTPException(
                status_code=400,
                detail="scan_id is required in production mode. Set DEV_MODE=true for demo.",
            )
        if job_manager.get_job_status(request.scan_id) is not None:
            raise HTTPException(
                status_code=409,
                detail="scan_id already in use; each scan must have a unique ID.",
            )
        scan_id = request.scan_id

    logger.info(f"System scan requested: {request.target} ({request.scan_type.value}) [scan_id: {scan_id}]")

    try:
        scan_type_str = request.scan_type.value
        payload = {
            "target": request.target,
            "scan_type": scan_type_str,
        }

        success = job_manager.submit_job(
            job_id=scan_id,
            job_type="scan",
            target=request.target,
            payload=payload,
        )

        if not success:
            logger.error(f"Failed to submit scan job {scan_id}")
            raise HTTPException(
                status_code=503,
                detail="Job queue unavailable. Check Redis connection."
            )

        # Start scan execution in background (non-blocking)
        asyncio.create_task(_execute_scan_background(scan_id, request.target, scan_type_str))

        return {
            "status": "queued",
            "scan_id": scan_id,
            "message": "Scan submitted successfully and will be processed in background",
            "target": request.target,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Scan submission failed: {e}")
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


# ============================================================================
# CodeQL Code Scan Endpoints (Scanner Service)
# ============================================================================

@router.post("/api/code-scan/codeql", tags=["scanning"])
def code_scan_codeql(request: CodeQLScanRequest) -> dict[str, Any]:
    """Run CodeQL code scan on source path. Returns vulnerabilities and SARIF path.

    This endpoint uses CodeQL via the Scanner Service container.

    Args:
        request: CodeQL scan request with source_path and language.

    Returns:
        Scan results with vulnerabilities and SARIF path.
    """
    try:
        result = ScanService.execute_code_scan(
            target=request.source_path,
            language=request.language,
        )
        return result
    except Exception as e:
        logger.exception("CodeQL scan failed")
        raise HTTPException(status_code=500, detail=str(e)) from e


# ============================================================================
# SonarQube/SonarCloud Code Scan Endpoints (Async)
# ============================================================================

@router.post(
    "/api/code-scan/sonarqube/validate",
    response_model=SonarQubeCredentialsResponse,
    tags=["scanning"]
)
async def validate_sonarqube_credentials(
    request: SonarQubeCredentialsRequest
) -> dict[str, Any]:
    """Validate SonarQube/SonarCloud credentials asynchronously.

    Tests the provided token and organization against the SonarQube/SonarCloud
    API to verify they are valid.

    Args:
        request: Credentials to validate.

    Returns:
        Validation result with user info if valid.
    """
    logger.info("SonarQube credential validation requested")

    try:
        from src.services.scanner_gateway.scanners.sonarqube_service import SonarQubeService

        scanner = SonarQubeService()

        # Execute validation in thread pool for async support
        result = await asyncio.to_thread(
            scanner.validate_credentials,
            token=request.token,
            organization=request.organization,
            endpoint=request.endpoint,
        )

        return {
            "valid": result.get("valid", False),
            "user": result.get("user"),
            "name": result.get("name"),
            "email": result.get("email"),
            "error": result.get("error"),
        }
    except Exception as e:
        logger.error(f"Credential validation failed: {e}")
        return {
            "valid": False,
            "error": str(e),
        }


@router.post(
    "/api/code-scan/sonarqube/projects",
    response_model=SonarQubeProjectsResponse,
    tags=["scanning"]
)
async def list_sonarqube_projects(
    request: SonarQubeCredentialsRequest
) -> dict[str, Any]:
    """List available projects in SonarQube/SonarCloud asynchronously.

    Returns all projects accessible to the provided credentials
    within the specified organization.

    Args:
        request: Credentials to use for listing projects.

    Returns:
        List of available projects.
    """
    logger.info("SonarQube project listing requested")

    try:
        from src.services.scanner_gateway.scanners.sonarqube_service import SonarQubeService

        scanner = SonarQubeService()

        # Execute in thread pool for async support
        result = await asyncio.to_thread(
            scanner.list_projects,
            token=request.token,
            organization=request.organization,
            endpoint=request.endpoint,
        )

        return {
            "status": result.get("status", "success"),
            "count": result.get("count", 0),
            "projects": result.get("projects", []),
            "error": result.get("error"),
        }
    except Exception as e:
        logger.error(f"Project listing failed: {e}")
        return {
            "status": "error",
            "count": 0,
            "projects": [],
            "error": str(e),
        }


@router.post("/api/code-scan/sonarqube", response_model=SonarQubeScanResponse, tags=["scanning"])
async def code_scan_sonarqube(request: SonarQubeScanRequest) -> dict[str, Any]:
    """Execute async static code analysis scan via SonarQube/SonarCloud.

    Fetches existing analysis results from SonarQube/SonarCloud for the
    specified project. The project must already be analyzed in SonarCloud.

    This endpoint is fully async - it queues the scan and returns immediately.
    Poll /api/jobs/{scan_id} for results.

    Args:
        request: Code scan request with target GitHub URL and optional credentials.

    Returns:
        Scan submission response with scan_id for tracking.
    """
    from settings import Settings
    config = Settings()
    job_manager = get_job_manager()

    logger.info(f"SonarQube code scan requested: {request.target}")

    # Generate scan_id
    scan_id = str(uuid.uuid4())
    logger.info(f"Generated scan_id for SonarQube scan: {scan_id}")

    try:
        # Submit job to queue
        payload = {
            "target": request.target,
            "scan_type": "sonarqube",
            "project_key": request.project_key,
        }

        success = job_manager.submit_job(
            job_id=scan_id,
            job_type="code-scan",
            target=request.target,
            payload=payload,
        )

        if not success:
            logger.error(f"Failed to submit SonarQube scan job {scan_id}")
            raise HTTPException(
                status_code=503,
                detail="Job queue unavailable. Check Redis connection."
            )

        # Start scan execution in background (non-blocking)
        asyncio.create_task(_execute_sonarqube_scan_background(
            scan_id=scan_id,
            target=request.target,
            project_key=request.project_key,
            token=request.token,
            organization=request.organization,
            endpoint=request.endpoint,
            include_hotspots=request.include_hotspots,
        ))

        return {
            "status": "queued",
            "target": request.target,
            "project_key": request.project_key,
            "summary": None,
            "vulnerabilities": [],
            "bugs": [],
            "code_smells": [],
            "security_hotspots": [],
            "error": None,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"SonarQube scan submission failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


# ============================================================================
# API Scan Endpoints
# ============================================================================

@router.post("/api/api-scan", tags=["scanning"])
def api_scan(request: APIScanRequest) -> dict[str, Any]:
    """Run API vulnerability scan (over-exposure, IDOR)."""
    try:
        result = ScanService.execute_api_scan(
            target=request.target,
            openapi_spec_url=request.openapi_spec_url,
        )
        return result
    except Exception as e:
        logger.exception("API scan failed")
        raise HTTPException(status_code=500, detail=str(e)) from e


# ============================================================================
# Mitigation Endpoints
# ============================================================================

@router.post("/api/mitigate-code", response_model=MitigationResponse, tags=["mitigation"])
async def submit_mitigation_code_job(request: MitigationRequest) -> dict[str, Any]:
    """Submit code (SARIF) mitigation job.

    Forwards request to Mitigator Service microservice (port 8200).
    Jobs are queued asynchronously. API returns immediately with workflow_id.
    Client polls /api/jobs/{workflow_id} to check status and retrieve results.

    Args:
        request: Mitigation request with paths, scan_id, optional mitigation_id.

    Returns:
        Job submission response with mitigation_id.

    Raises:
        HTTPException: If request validation fails or service unavailable.
    """
    from settings import Settings
    from src.common.correlation_manager import get_correlation_manager

    config = Settings()
    mitigator_service_url = os.getenv(
        "MITIGATOR_SERVICE_URL",
        "http://mitigator-service:8200"  # Docker network
    )

    # Generate or use provided mitigation_id
    if not request.mitigation_id:
        if not config.development.dev_mode:
            logger.error("mitigation_id is required in production mode")
            raise HTTPException(
                status_code=400,
                detail="mitigation_id is required. Set DEV_MODE=true for auto-generation."
            )
        mitigation_id = str(uuid.uuid4())
        logger.info(f"[DEV MODE] Auto-generated mitigation_id: {mitigation_id}")
    else:
        mitigation_id = request.mitigation_id

    # If scan_id is provided, create secure correlation
    if request.scan_id:
        correlation_manager = get_correlation_manager()
        from datetime import datetime
        correlation_manager.link_scan_to_mitigation(
            scan_id=request.scan_id,
            mitigation_id=mitigation_id,
            metadata={"created_at": datetime.utcnow().isoformat()}
        )
        logger.info(f"Linked scan to mitigation (IDs stored separately for security)")

    logger.info(f"Mitigation job submitted: {mitigation_id}")
    logger.info(f"  Target: {request.sarif_report_path}")
    logger.info(f"  Language: {request.source_language}")

    try:
        # Validate input paths exist
        # sarif_path = Path(request.sarif_report_path)
        # source_path = Path(request.source_code_path)

        # if not sarif_path.exists():
        #     raise ValueError(f"SARIF report not found: {request.sarif_report_path}")
        # if not source_path.exists():
        #     raise ValueError(f"Source code path not found: {request.source_code_path}")

        # Prepare job payload for mitigator service
        job_payload = {
            "mitigation_id": mitigation_id,
            "sarif_report_path": request.sarif_report_path,
            "source_code_path": request.source_code_path,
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

        # Use mitigator's job_id so client can poll GET /api/jobs/{workflow_id} successfully
        mitigator_job_id = mitigator_response.get("job_id") or mitigation_id
        status = mitigator_response.get("status", "queued")

        logger.info(f"Mitigation job {mitigation_id} -> mitigator job {mitigator_job_id} queued successfully")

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


@router.post("/api/system-mitigate", tags=["mitigation"])
async def system_mitigate(request: SystemMitigationRequest) -> dict[str, Any]:
    """Run system (nmap) mitigation with optional execution on target container.

    Uses gateway mitigator + execution agent. If user_consent_to_execute is False,
    runs commands in target (dry run) and returns output with disclaimer. If True,
    runs for real and supports rollback on failure or via POST /api/system-mitigate/rollback.
    """
    import json as _json

    vulnerability_context = request.vulnerability_context
    if vulnerability_context is None and request.scan_id:
        job_manager = get_job_manager()
        job_data = job_manager.get_job_status(request.scan_id)
        if not job_data:
            raise HTTPException(status_code=404, detail=f"Scan {request.scan_id} not found")
        if job_data.get("status") != "completed" or not job_data.get("result"):
            raise HTTPException(
                status_code=400,
                detail=f"Scan {request.scan_id} not completed or has no result",
            )
        raw = job_data.get("result")
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        result = _json.loads(raw) if isinstance(raw, str) else raw
        vulnerability_context = {
            "vulnerabilities": result.get("vulnerabilities", []),
            "results": result.get("results", result),
            "target_facts": result.get("target_facts", None),  # Include target facts from scan
        }
    if vulnerability_context is None:
        vulnerability_context = {"vulnerabilities": [], "results": {}}

    job_manager = get_job_manager()
    mitigation_id = str(uuid.uuid4())

    success = job_manager.submit_job(
        job_id=mitigation_id,
        job_type="mitigation",
        target=request.target,
        payload={
            "mitigation_type": "system",
            "target": request.target,
        },
    )

    if not success:
        logger.error("Failed to submit system mitigation job %s", mitigation_id)
        raise HTTPException(
            status_code=503,
            detail="Job queue unavailable. Check Redis connection.",
        )

    asyncio.create_task(
        _execute_system_mitigation_background(
            mitigation_id=mitigation_id,
            target=request.target,
            vulnerability_context=vulnerability_context,
            user_consent_to_execute=request.user_consent_to_execute,
            allow_dangerous_actions=request.allow_dangerous_actions,
        )
    )

    return {
        "status": "queued",
        "job_id": mitigation_id,
        "message": "System mitigation submitted successfully and will be processed in background",
        "target": request.target,
    }


@router.post("/api/system-mitigate/rollback", tags=["mitigation"])
async def system_mitigate_rollback(request: SystemRollbackRequest) -> dict[str, Any]:
    """Run rollback for a previous system mitigation (user-triggered)."""
    from src.common.execution import get_execution_agent

    agent = get_execution_agent(container_name=request.target)
    exec_result = agent.run_rollback_only(
        commands=request.commands,
        allow_dangerous=request.allow_dangerous_actions,
    )
    return {
        "success": exec_result.success,
        "rollback_performed": True,
        "rollback_output": exec_result.rollback_output,
        "message": exec_result.message,
    }


# ============================================================================
# Job Status Endpoints
# ============================================================================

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
    job_manager = get_job_manager()
    job_data = job_manager.get_job_status(job_id)
    if job_data:
        response = {
            "job_id": job_id,
            "status": job_data.get("status"),
            "target": job_data.get("target"),
            "created_at": job_data.get("created_at"),
            "started_at": job_data.get("started_at"),
            "completed_at": job_data.get("completed_at"),
        }

        if job_data.get("status") == "completed" and job_data.get("result"):
            import json
            response["result"] = json.loads(job_data.get("result"))

        if job_data.get("status") == "failed" and job_data.get("error"):
            response["error"] = job_data.get("error")

        return response

    mitigator_service_url = os.getenv(
        "MITIGATOR_SERVICE_URL",
        "http://mitigator-service:8200"  # Docker network
    )

    logger.debug(f"Job status requested: {job_id}")

    try:
        # Query mitigator service for job status (code mitigation workflow)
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


@router.get("/api/mitigations", response_model=MitigationListResponse, tags=["mitigation"])
def list_mitigations() -> dict[str, Any]:
    """List all mitigation jobs with status (queued, running, completed, failed).

    Data is read from the Mitigator Service. Most recent first.
    """
    mitigator_service_url = os.getenv(
        "MITIGATOR_SERVICE_URL",
        "http://mitigator-service:8200",
    )
    try:
        response = requests.get(
            f"{mitigator_service_url}/mitigate/jobs",
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        jobs = data.get("jobs", [])
        items = [
            MitigationSummaryItem(
                job_id=j.get("job_id", ""),
                status=j.get("status", "unknown"),
                source_code_path=j.get("source_code_path"),
                sarif_report_path=j.get("sarif_report_path"),
                created_at=j.get("created_at"),
                progress=j.get("progress", 0),
                error=j.get("error"),
            )
            for j in jobs
        ]
        items.sort(key=lambda m: (m.created_at or ""), reverse=True)
        return {"mitigations": items, "total": len(items)}
    except requests.exceptions.ConnectionError as e:
        logger.error(f"Cannot connect to mitigator service: {e}")
        raise HTTPException(
            status_code=503,
            detail=f"Mitigator service unavailable: {str(e)}"
        ) from e
    except requests.exceptions.Timeout:
        raise HTTPException(status_code=504, detail="Mitigator service timeout") from None
    except requests.exceptions.HTTPError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"Mitigator service error: {e.response.text}",
        ) from e
    except Exception as e:
        logger.error(f"Failed to list mitigations: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e
