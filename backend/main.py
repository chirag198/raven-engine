from fastapi import FastAPI
from scanners.factory import ScannerFactory

app = FastAPI()

@app.post("/scan")
def scan(data: dict):

    scan_type = data.get("scan_type")
    if not scan_type:
        return {"status": "error", "error": "scan_type missing"}

    try:
        scanner = ScannerFactory.get_scanner(scan_type)
        return scanner.run(data)

    except Exception as e:
        return {"status": "error", "error": str(e)}
