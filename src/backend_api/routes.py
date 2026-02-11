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
    CodeScanRequest,
    CodeScanResponse,
    MitigationRequest,
    MitigationResponse,
    ScanRequest,
    ScanResponse,
    SonarQubeCredentialsRequest,
    SonarQubeCredentialsResponse,
    SonarQubeProjectsResponse,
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
        "tools": ["nmap", "nikto", "sqlmap", "dirb", "sonarqube"],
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
    """Submit system scan to job queue.

    Args:
        request: Scan request with target, scan_type, and optional scan_id.

    Returns:
        Scan submission response with scan_id for tracking.

    Raises:
        HTTPException: If job submission fails or scan_id missing in production.
    """
    from settings import Settings
    config = Settings()
    
    # In production, scan_id MUST be provided
    # In dev mode, auto-generate UUID for local testing
    if not request.scan_id:
        if not config.development.dev_mode:
            logger.error("scan_id is required in production mode")
            raise HTTPException(
                status_code=400,
                detail="scan_id is required. Set DEV_MODE=true for auto-generation."
            )
        scan_id = str(uuid.uuid4())
        logger.info(f"[DEV MODE] Auto-generated scan_id: {scan_id}")
    else:
        scan_id = request.scan_id
    
    logger.info(f"System scan requested: {request.target} ({request.scan_type}) [scan_id: {scan_id}]")

    try:
        # Submit scan job to Redis queue
        job_manager = get_job_manager()
        
        payload = {
            "target": request.target,
            "scan_type": request.scan_type,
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
        
        # Execute scan immediately (sync for now, can be moved to worker later)
        try:
            job_manager.set_processing(scan_id)
            
            result = ScanService.execute_system_scan(
                target=request.target,
                variant=request.scan_type,
            )
            
            job_manager.set_completed(scan_id, result)
            
        except Exception as scan_error:
            logger.error(f"Scan execution failed for {scan_id}: {scan_error}")
            job_manager.set_failed(scan_id, str(scan_error))
        
        return {
            "status": "queued",
            "scan_id": scan_id,
            "message": "Scan submitted successfully",
            "target": request.target,
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Scan submission failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/api/scan/status/{scan_id}", tags=["scanning"])
def get_scan_status(scan_id: str) -> dict[str, Any]:
    """Get scan job status and results.

    Args:
        scan_id: Scan job identifier.

    Returns:
        Scan status and results if completed.

    Raises:
        HTTPException: If scan not found.
    """
    logger.info(f"Scan status check: {scan_id}")
    
    job_manager = get_job_manager()
    job_data = job_manager.get_job_status(scan_id)
    
    if not job_data:
        logger.warning(f"Scan not found: {scan_id}")
        raise HTTPException(status_code=404, detail=f"Scan {scan_id} not found")
    
    response = {
        "scan_id": scan_id,
        "status": job_data.get("status"),
        "target": job_data.get("target"),
        "created_at": job_data.get("created_at"),
        "started_at": job_data.get("started_at"),
        "completed_at": job_data.get("completed_at"),
    }
    
    # Include result if completed
    if job_data.get("status") == "completed" and job_data.get("result"):
        import json
        response["result"] = json.loads(job_data.get("result"))
    
    # Include error if failed
    if job_data.get("status") == "failed" and job_data.get("error"):
        response["error"] = job_data.get("error")
    
    return response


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


@router.post("/api/code-scan", response_model=CodeScanResponse, tags=["scanning"])
def code_scan(request: CodeScanRequest) -> dict[str, Any]:
    """Execute static code analysis scan via SonarQube/SonarCloud.

    Fetches existing analysis results from SonarQube/SonarCloud for the
    specified project. The project must already be analyzed in SonarCloud.

    Args:
        request: Code scan request with target GitHub URL and optional credentials.

    Returns:
        Code scan results with vulnerabilities, bugs, and code smells.

    Raises:
        HTTPException: If scan execution fails or credentials are invalid.
    """
    logger.info(f"Code scan requested: {request.target}")

    try:
        # Build kwargs for the scanner
        scan_kwargs = {
            "project_key": request.project_key,
            "token": request.token,
            "organization": request.organization,
            "endpoint": request.endpoint,
            "include_hotspots": request.include_hotspots,
        }

        # Remove None values to use defaults from config
        scan_kwargs = {k: v for k, v in scan_kwargs.items() if v is not None}

        result = ScanService.execute_code_scan(
            target=request.target,
            **scan_kwargs
        )

        # Format response
        return {
            "status": result.get("status", "success"),
            "target": result.get("target", request.target),
            "project_key": result.get("project_key"),
            "summary": result.get("summary"),
            "vulnerabilities": result.get("vulnerabilities", []),
            "bugs": result.get("bugs", []),
            "code_smells": result.get("code_smells", []),
            "security_hotspots": result.get("security_hotspots", []),
            "error": result.get("error"),
        }
    except Exception as e:
        logger.error(f"Code scan failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post(
    "/api/scan/sonarqube/validate",
    response_model=SonarQubeCredentialsResponse,
    tags=["scanning"]
)
def validate_sonarqube_credentials(
    request: SonarQubeCredentialsRequest
) -> dict[str, Any]:
    """Validate SonarQube/SonarCloud credentials.

    Tests the provided token and organization against the SonarQube/SonarCloud
    API to verify they are valid.

    Args:
        request: Credentials to validate.

    Returns:
        Validation result with user info if valid.
    """
    logger.info("SonarQube credential validation requested")

    try:
        from src.services.scanner_gateway.scanners.code_service import CodeScannerService

        scanner = CodeScannerService()
        result = scanner.validate_credentials(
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
    "/api/scan/sonarqube/projects",
    response_model=SonarQubeProjectsResponse,
    tags=["scanning"]
)
def list_sonarqube_projects(
    request: SonarQubeCredentialsRequest
) -> dict[str, Any]:
    """List available projects in SonarQube/SonarCloud.

    Returns all projects accessible to the provided credentials
    within the specified organization.

    Args:
        request: Credentials to use for listing projects.

    Returns:
        List of available projects.
    """
    logger.info("SonarQube project listing requested")

    try:
        from src.services.scanner_gateway.scanners.code_service import CodeScannerService

        scanner = CodeScannerService()
        result = scanner.list_projects(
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


@router.post("/api/mitigate", response_model=MitigationResponse, tags=["mitigation"])
async def submit_mitigation_job(request: MitigationRequest) -> dict[str, Any]:
    """Submit vulnerability mitigation job.

    Forwards request to Mitigator Service microservice (port 8200).
    Jobs are queued asynchronously. API returns immediately with mitigation_id.
    Client polls /api/jobs/{mitigation_id} to check status and retrieve results.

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

        # Use our mitigation_id (service may return its own internal ID)
        status = mitigator_response.get("status", "queued")

        logger.info(f"Mitigation job {mitigation_id} queued successfully in mitigator service")

        return {
            "status": status,
            "workflow_id": mitigation_id,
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
