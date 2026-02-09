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
    
    # Define nmap commands by type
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
            "-sS",
            "-sV",
            "-O",
            "--script", "vuln",
            "--open",
            "-T4",
            "-oX", "-",
            request.target
        ],
        "vuln": [
            "nmap",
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
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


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
        "tools": ["nmap", "nikto", "netcat"],
        "endpoints": {
            "health": "/health",
            "nmap_scan": "/scan/nmap",
            "nikto_scan": "/scan/nikto",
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
