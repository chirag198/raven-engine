import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from scanners.factory import ScannerFactory

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


app = FastAPI(title="RAVEN Security Scanner API")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========== REQUEST/RESPONSE MODELS ==========
class ScanRequest(BaseModel):
    target: str
    scan_type: str = "quick"


class WebScanRequest(BaseModel):
    target: str


class SQLInjectionRequest(BaseModel):
    target: str
    test_urls: list[str] | None = None


class XSSTestRequest(BaseModel):
    target: str
    test_forms: bool = True


class DirectoryScanRequest(BaseModel):
    target: str
    wordlist: str = "common"


class ConfigExposureRequest(BaseModel):
    target: str
    files: list[str] | None = None


class VulnerabilityResponse(BaseModel):
    status: str
    target: str
    vulnerabilities: list[dict] | None = []
    results: dict | None = None


@app.get("/")
def root():
    return {
        "status": "operational",
        "service": "BlackFlag Backend v2",
        "container": "backendv2",
        "tools": ["nmap", "nikto", "sqlmap", "dirb"],
    }


@app.post("/api/scan")
def scan_nmap(request: ScanRequest):
    """System scan via SystemScannerService.


    Accepts `scan_type` values: "quick", "full", "vuln" (default quick).
    """
    logger.info(f"Request system scan: {request.target} ({request.scan_type})")

    service = ScannerFactory.get_service("system")
    try:
        result = service.scan(request.target, scan_type=request.scan_type)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/api/web-vuln-scan", response_model=VulnerabilityResponse)
def web_vulnerability_scan(request: WebScanRequest):
    service = ScannerFactory.get_service("web")

    try:
        result = service.scan(request.target)
        # normalize to VulnerabilityResponse shape if possible
        return {
            "status": result.get("status", "success"),
            "target": result.get("target", request.target),
            "vulnerabilities": result.get("vulnerabilities", []),
            "results": result.get("results"),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
