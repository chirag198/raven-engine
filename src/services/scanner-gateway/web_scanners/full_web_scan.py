import logging

from config_checker import check_config_exposure
from directory_scanner import run_directory_scan
from header_checker import check_security_headers
from nikto_scanner import run_nikto_scan
from source_analyzer import analyze_source_code
from sqlmap_scanner import run_sqlmap_scan
from xss_tester import run_xss_test

logger = logging.getLogger(__name__)


def run_full_web_scan(target: str) -> dict:
    """
    Runs ALL web scanners with a single call.
    Returns a unified structured JSON response.
    """

    logger.info(f"Starting full web scan on {target}")

    scan_results = {
        "target": target,
        "status": "success",
        "scanners": {},
        "all_vulnerabilities": [],
    }

    scanners = {
        "nikto": run_nikto_scan,
        "sqlmap": run_sqlmap_scan,
        "xss": run_xss_test,
        "directory": run_directory_scan,
        "headers": check_security_headers,
        "source": analyze_source_code,
        "config": check_config_exposure,
    }

    for name, scanner in scanners.items():
        try:
            logger.info(f"Running {name} scanner...")
            result = scanner(target)

            scan_results["scanners"][name] = result

            # Collect vulnerabilities into unified list
            vulns = result.get("vulnerabilities", [])
            scan_results["all_vulnerabilities"].extend(vulns)

        except Exception as e:
            logger.error(f"{name} scanner failed: {str(e)}")
            scan_results["scanners"][name] = {
                "status": "error",
                "error": str(e),
                "vulnerabilities": [],
            }

    logger.info(f"Completed full web scan on {target}")
    return scan_results
