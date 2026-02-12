"""
Scanner Service - FastAPI Application
Isolated security scanning service with nmap, nikto, and other tools.
Runs in Docker container on private network with no internet access.
"""

import json
import logging
import subprocess
import tempfile
from datetime import datetime
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# ============================================================================
# Logging Configuration
# ============================================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# ============================================================================
# FastAPI Application
# ============================================================================
app = FastAPI(
    title="RAVEN Scanner Service",
    description="Isolated security scanning service (nmap, nikto)",
    version="2.0.0"
)

# ============================================================================
# Request/Response Models
# ============================================================================
class NmapScanRequest(BaseModel):
    """Request model for nmap scans"""
    target: str
    scan_type: str = "quick"  # quick, full, vuln
    
    class Config:
        json_schema_extra = {
            "example": {
                "target": "target-machine",
                "scan_type": "quick"
            }
        }


class NiktoScanRequest(BaseModel):
    """Request model for nikto web scans"""
    target: str
    port: int = 80
    
    class Config:
        json_schema_extra = {
            "example": {
                "target": "target-machine",
                "port": 80
            }
        }


class ScanResponse(BaseModel):
    """Response model for scan results"""
    status: str
    tool: str
    target: str
    timestamp: str
    output: str | None = None
    error: str | None = None


class CodeQLScanRequest(BaseModel):
    """Request model for CodeQL code scans"""
    source_path: str
    language: str = "python"

    class Config:
        json_schema_extra = {
            "example": {"source_path": "/app/input/code", "language": "python"}
        }


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: str
    version: str
    tools: dict[str, bool]


# ============================================================================
# Health Check Endpoint
# ============================================================================
@app.get("/health", response_model=HealthResponse)
def health_check() -> dict[str, Any]:
    """Health check endpoint - verify tools are available"""
    
    def tool_available(tool: str) -> bool:
        """Check if a tool is available in PATH"""
        try:
            subprocess.run(
                ["which", tool],
                capture_output=True,
                timeout=5
            )
            return True
        except Exception:
            return False
    
    tools = {
        "nmap": tool_available("nmap"),
        "nikto": tool_available("nikto"),
        "netcat": tool_available("nc"),
        "codeql": tool_available("codeql"),
    }
    
    return {
        "status": "healthy" if all(tools.values()) else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "2.0.0",
        "tools": tools
    }


# ============================================================================
# nmap Scan Endpoint
# ============================================================================
@app.post("/scan/nmap", response_model=ScanResponse)
def scan_nmap(request: NmapScanRequest) -> dict[str, Any]:
    """Execute nmap scan on target
    
    Args:
        request: NmapScanRequest with target and scan_type
        
    Returns:
        ScanResponse with nmap output or error
        
    Raises:
        HTTPException: If nmap fails or tool not available
    """
    
    logger.info(f"Starting nmap {request.scan_type} scan on {request.target}")
    
    # Define nmap commands by type.
    # Use -sT (TCP connect) instead of -sS (SYN) so nmap works as non-root in container.
    # Note: -O (OS detection) removed from full scan as it requires root privileges
    commands = {
        "quick": [
            "nmap",
            "-F",
            "-T4",
            "-oX", "-",
            request.target
        ],
        "full": [
            "nmap",
            "-p-",
            "-sT",
            "-sV",
            "--script", "vuln",
            "--open",
            "-T4",
            "-oX", "-",
            request.target
        ],
        "vuln": [
            "nmap",
            "-sT",
            "-sV",
            "-sC",
            "--script", "vuln",
            "-oX", "-",
            request.target
        ]
    }
    
    command = commands.get(request.scan_type, commands["quick"])
    
    try:
        logger.debug(f"Executing: {' '.join(command)}")
        
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=600,  # 10 minutes for full scan
        )
        
        if result.returncode == 0:
            logger.info(f"✅ nmap scan completed for {request.target}")
            return {
                "status": "success",
                "tool": "nmap",
                "target": request.target,
                "timestamp": datetime.utcnow().isoformat(),
                "output": result.stdout
            }
        else:
            error_msg = result.stderr or result.stdout or "Unknown error"
            logger.error(f"nmap scan failed: {error_msg}")
            raise HTTPException(
                status_code=400,
                detail=f"nmap failed: {error_msg}"
            )
            
    except subprocess.TimeoutExpired:
        error_msg = f"Scan timeout - target {request.target} may be unreachable"
        logger.error(error_msg)
        raise HTTPException(status_code=408, detail=error_msg)
    except FileNotFoundError:
        error_msg = "nmap is not installed in container"
        logger.error(error_msg)
        raise HTTPException(status_code=503, detail=error_msg)
    except Exception as e:
        error_msg = f"{type(e).__name__}: {str(e)}"
        logger.error(f"Unexpected error: {error_msg}", exc_info=True)
        raise HTTPException(status_code=500, detail=error_msg)


# ============================================================================
# nikto Scan Endpoint
# ============================================================================
@app.post("/scan/nikto", response_model=ScanResponse)
def scan_nikto(request: NiktoScanRequest) -> dict[str, Any]:
    """Execute nikto web vulnerability scan
    
    Args:
        request: NiktoScanRequest with target and port
        
    Returns:
        ScanResponse with nikto output or error
    """
    
    logger.info(f"Starting nikto scan on {request.target}:{request.port}")
    
    command = [
        "nikto",
        "-h", f"{request.target}:{request.port}",
        "-o", "-",  # Output to stdout
        "-Format", "txt"
    ]
    
    try:
        logger.debug(f"Executing: {' '.join(command)}")
        
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=300,
        )
        
        # nikto returns 0 even on findings (which is expected)
        logger.info(f"✅ nikto scan completed for {request.target}")
        
        return {
            "status": "success",
            "tool": "nikto",
            "target": request.target,
            "timestamp": datetime.utcnow().isoformat(),
            "output": result.stdout
        }
            
    except subprocess.TimeoutExpired:
        error_msg = f"Scan timeout - target {request.target} may be unreachable"
        logger.error(error_msg)
        raise HTTPException(status_code=408, detail=error_msg)
    except FileNotFoundError:
        error_msg = "nikto is not installed in container"
        logger.error(error_msg)
        raise HTTPException(status_code=503, detail=error_msg)
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# CodeQL Code Scan Endpoint
# ============================================================================
def _parse_sarif_to_vulnerabilities(sarif_path: str) -> list[dict]:
    """Parse SARIF file and return list of vulnerability dicts."""
    try:
        with open(sarif_path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return []
    vulns = []
    for run in data.get("runs", []):
        results = run.get("results", [])
        rules = {r.get("id"): r for r in run.get("tool", {}).get("driver", {}).get("rules", [])}
        for r in results:
            loc = r.get("locations", [{}])[0].get("physicalLocation", {})
            art = loc.get("artifactLocation", {})
            region = loc.get("region", {})
            rule_id = r.get("ruleId", "")
            rule_meta = rules.get(rule_id, {})
            vulns.append({
                "rule_id": rule_id,
                "message": r.get("message", {}).get("text", str(r.get("message", ""))),
                "file": art.get("uri", ""),
                "line": region.get("startLine"),
                "severity": rule_meta.get("properties", {}).get("security-severity", "unknown"),
                "name": rule_meta.get("name", rule_id),
            })
    return vulns


@app.post("/scan/codeql")
def scan_codeql(request: CodeQLScanRequest) -> dict[str, Any]:
    """Run CodeQL database create + analyze on source_path. Returns vulnerabilities and SARIF path."""
    import os
    source_path = request.source_path
    language = request.language
    if not os.path.isdir(source_path):
        raise HTTPException(status_code=400, detail=f"Source path is not a directory: {source_path}")

    db_path = os.path.join("/tmp/scans", "codeql_db_" + os.path.basename(source_path.rstrip("/")) or "src")
    out_dir = os.path.join("/tmp/scans", "codeql_out")
    os.makedirs(out_dir, exist_ok=True)
    sarif_path = os.path.join(out_dir, "results.sarif")

    # codeql database create
    try:
        subprocess.run(
            ["codeql", "database", "create", db_path, "--source-root", source_path, f"--language={language}", "--overwrite"],
            check=True,
            capture_output=True,
            text=True,
            timeout=600,
        )
    except subprocess.CalledProcessError as e:
        logger.error("CodeQL database create failed: %s", e.stderr or e.stdout)
        raise HTTPException(status_code=400, detail=f"CodeQL database create failed: {e.stderr or e.stdout}")
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="CodeQL CLI not installed in scanner container")
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="CodeQL database create timed out")

    # codeql database analyze
    try:
        subprocess.run(
            ["codeql", "database", "analyze", db_path, "--format=sarif-latest", f"--output={sarif_path}"],
            check=True,
            capture_output=True,
            text=True,
            timeout=600,
        )
    except subprocess.CalledProcessError as e:
        logger.error("CodeQL analyze failed: %s", e.stderr or e.stdout)
        raise HTTPException(status_code=400, detail=f"CodeQL analyze failed: {e.stderr or e.stdout}")
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="CodeQL analyze timed out")

    vulnerabilities = _parse_sarif_to_vulnerabilities(sarif_path)
    return {
        "status": "success",
        "target": source_path,
        "vulnerabilities": vulnerabilities,
        "results": {"sarif_path": sarif_path, "count": len(vulnerabilities)},
    }


# ============================================================================
# Port Connectivity Check Endpoint
# ============================================================================
@app.post("/check/port")
def check_port_open(target: str, port: int) -> dict[str, Any]:
    """Check if a port is open on target using netcat
    
    Args:
        target: Hostname or IP to check
        port: Port number to check
        
    Returns:
        Dictionary with port open status
    """
    
    logger.info(f"Checking port {port} on {target}")
    
    command = ["nc", "-zv", "-w", "5", target, str(port)]
    
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=10
        )
        
        is_open = result.returncode == 0
        logger.info(f"Port {port} on {target}: {'open' if is_open else 'closed'}")
        
        return {
            "target": target,
            "port": port,
            "open": is_open,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Port check error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Info Endpoint
# ============================================================================
@app.get("/info")
def info() -> dict[str, Any]:
    """Get scanner service information"""
    return {
        "name": "RAVEN Scanner Service",
        "version": "2.0.0",
        "description": "Isolated security scanning service",
        "tools": ["nmap", "nikto", "netcat", "codeql"],
        "endpoints": {
            "health": "/health",
            "nmap_scan": "/scan/nmap",
            "nikto_scan": "/scan/nikto",
            "codeql_scan": "/scan/codeql",
            "port_check": "/check/port",
            "info": "/info"
        }
    }


# ============================================================================
# Root Endpoint
# ============================================================================
@app.get("/")
def root() -> dict[str, str]:
    """Root endpoint"""
    return {
        "message": "RAVEN Scanner Service - API for security scanning tools",
        "docs": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8100)
