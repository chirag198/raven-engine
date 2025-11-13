from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import logging

# Import existing scanner
from scanner import run_nmap_scan

# Import new scanners
from scanners.nikto_scanner import run_nikto_scan
from scanners.sqlmap_scanner import run_sqlmap_scan
from scanners.xss_tester import run_xss_test
from scanners.directory_scanner import run_directory_scan
from scanners.header_checker import check_security_headers
from scanners.source_analyzer import analyze_source_code
from scanners.config_checker import check_config_exposure

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="BlackFlag Security Scanner API")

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
    test_urls: Optional[List[str]] = None

class XSSTestRequest(BaseModel):
    target: str
    test_forms: bool = True

class DirectoryScanRequest(BaseModel):
    target: str
    wordlist: str = "common"

class ConfigExposureRequest(BaseModel):
    target: str
    files: Optional[List[str]] = None

class VulnerabilityResponse(BaseModel):
    status: str
    target: str
    vulnerabilities: Optional[List[dict]] = []
    results: Optional[str] = None

# ========== ENDPOINTS ==========

@app.get("/")
def root():
    return {
        "status": "operational",
        "service": "BlackFlag Backend v2",
        "container": "backendv2",
        "tools": ["nmap", "nikto", "sqlmap", "dirb"]
    }

@app.post("/api/scan")
def scan_nmap(request: ScanRequest):
    """Original nmap scanner"""
    logger.info(f"Nmap scan: {request.target}")
    
    try:
        results = run_nmap_scan(request.target, request.scan_type)
        return {
            "status": "success",
            "target": request.target,
            "results": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/web-vuln-scan", response_model=VulnerabilityResponse)
def web_vulnerability_scan(request: WebScanRequest):
    """Nikto web vulnerability scanner"""
    logger.info(f"Nikto scan: {request.target}")
    
    try:
        result = run_nikto_scan(request.target)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/sql-injection-test", response_model=VulnerabilityResponse)
def sql_injection_test(request: SQLInjectionRequest):
    """SQLmap injection testing"""
    logger.info(f"SQL injection test: {request.target}")
    
    try:
        result = run_sqlmap_scan(request.target, request.test_urls)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/xss-test", response_model=VulnerabilityResponse)
def xss_test(request: XSSTestRequest):
    """XSS vulnerability testing"""
    logger.info(f"XSS test: {request.target}")
    
    try:
        result = run_xss_test(request.target, request.test_forms)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/directory-scan", response_model=VulnerabilityResponse)
def directory_scan(request: DirectoryScanRequest):
    """Directory and file discovery"""
    logger.info(f"Directory scan: {request.target}")
    
    try:
        result = run_directory_scan(request.target, request.wordlist)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/header-check", response_model=VulnerabilityResponse)
def header_check(request: WebScanRequest):
    """Security headers analysis"""
    logger.info(f"Header check: {request.target}")
    
    try:
        result = check_security_headers(request.target)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/source-analysis", response_model=VulnerabilityResponse)
def source_analysis(request: WebScanRequest):
    """HTML source code analysis"""
    logger.info(f"Source analysis: {request.target}")
    
    try:
        result = analyze_source_code(request.target)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/config-exposure", response_model=VulnerabilityResponse)
def config_exposure(request: ConfigExposureRequest):
    """Configuration file exposure check"""
    logger.info(f"Config check: {request.target}")
    
    try:
        result = check_config_exposure(request.target, request.files)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/full-assessment", response_model=VulnerabilityResponse)
def full_assessment(request: WebScanRequest):
    """Comprehensive security assessment"""
    logger.info(f"Full assessment: {request.target}")
    
    all_vulnerabilities = []
    
    try:
        # Run all scans
        scans = [
            check_security_headers(request.target),
            analyze_source_code(request.target),
            check_config_exposure(request.target),
            run_xss_test(request.target),
            run_directory_scan(request.target)
        ]
        
        for scan_result in scans:
            if scan_result.get('vulnerabilities'):
                all_vulnerabilities.extend(scan_result['vulnerabilities'])
        
        return {
            "status": "success",
            "target": request.target,
            "vulnerabilities": all_vulnerabilities
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/status")
def get_status():
    return {
        "nmap": "available",
        "nikto": "available",
        "sqlmap": "available",
        "dirb": "available",
        "backend": "running",
        "container": "backendv2"
    }