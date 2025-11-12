from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from scanner import run_nmap_scan
import logging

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

class ScanRequest(BaseModel):
    target: str
    scan_type: str = "quick"

class ScanResponse(BaseModel):
    status: str
    target: str
    results: str

@app.get("/")
def root():
    return {
        "status": "operational",
        "service": "BlackFlag Backend v2",
        "container": "backendv2",
        "tools": ["nmap"]
    }

@app.post("/api/scan", response_model=ScanResponse)
def scan_target(request: ScanRequest):
    logger.info(f"Received scan request for target: {request.target}")
    
    try:
        scan_results = run_nmap_scan(request.target, request.scan_type)
        logger.info(f"Scan completed for {request.target}")
        
        return ScanResponse(
            status="success",
            target=request.target,
            results=scan_results
        )
    
    except Exception as e:
        logger.error(f"Scan failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/status")
def get_status():
    return {
        "nmap": "available",
        "backend": "running",
        "container": "backendv2"
    }