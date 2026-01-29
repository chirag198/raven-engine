"""Shared scanner API routes."""

import asyncio
import logging
from pathlib import Path
from typing import Any
import uuid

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
from src.mitigator.workflows.factory import WorkflowFactory
from src.mitigator.config.models.mitigation_config import MitigationConfig
from src.mitigator.enums import SupportedLanguages

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", tags=["health"])
def root() -> dict[str, Any]:
    """Health check and service information."""
    return {
        "status": "operational",
        "service": "RAVEN Security Scanner API",
        "version": "1.0",
        "tools": ["nmap", "nikto", "sqlmap", "dirb"],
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
            scan_type=request.scan_type,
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
async def mitigate_vulnerabilities(request: MitigationRequest) -> dict[str, Any]:
    """Execute vulnerability mitigation workflow.

    Args:
        request: Mitigation request with SARIF report path and source code path.

    Returns:
        Mitigation workflow status and output path.

    Raises:
        HTTPException: If mitigation execution fails.
    """
    workflow_id = str(uuid.uuid4())
    logger.info(f"Mitigation workflow requested: {workflow_id}")
    logger.info(f"  SARIF: {request.sarif_report_path}")
    logger.info(f"  Source: {request.source_code_path}")
    logger.info(f"  Language: {request.source_language}")

    try:
        # Validate input paths exist
        sarif_path = Path(request.sarif_report_path)
        source_path = Path(request.source_code_path)

        if not sarif_path.exists():
            raise ValueError(f"SARIF report not found: {request.sarif_report_path}")
        if not source_path.exists():
            raise ValueError(f"Source code path not found: {request.source_code_path}")

        # Create mitigation config
        output_path = Path(request.output_path) / workflow_id
        output_path.mkdir(parents=True, exist_ok=True)

        # Load default config which will handle environment variables
        from src.mitigator.config.load_config import load_config
        default_config = load_config()

        config = MitigationConfig(
            models=default_config.models,
            source_language=request.source_language,
            mitigation_input_path=str(source_path),
            sarif_report_path=str(sarif_path),
            mitigation_output_path=str(output_path),
            log_level="INFO",
        )

        # Execute workflow asynchronously
        await WorkflowFactory.execute_workflow(
            workflow_name="test_engineer",
            config=config,
        )

        checkpoint_path = output_path / "TEMP" / "checkpoints" / "workflow.db"

        logger.info(f"Mitigation workflow completed: {workflow_id}")

        return {
            "status": "success",
            "workflow_id": workflow_id,
            "message": "Vulnerability mitigation workflow completed successfully",
            "output_path": str(output_path),
            "checkpoint_path": str(checkpoint_path) if checkpoint_path.exists() else None,
        }

    except ValueError as e:
        logger.error(f"Invalid mitigation request: {e}")
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.error(f"Mitigation workflow failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e
