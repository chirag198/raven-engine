from fastapi import FastAPI
from scanners.factory import ScannerFactory

app = FastAPI()

@app.post("/scan")
def scan(data: dict):
    scan_type = data.get("scan_type")
    target = data.get("target")

    if not scan_type or not target:
        return {"status": "error", "error": "scan_type or target missing"}

    scanner = ScannerFactory.get_service(scan_type)

    # ✅ DIRECT CALL
    return scanner.scan(
        target=target,
        scan_type=scan_type
    )
