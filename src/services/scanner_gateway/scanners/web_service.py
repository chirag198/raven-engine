import logging
from typing import Any

from settings import Settings
from src.services.scanner_gateway.scanners.base import BaseScanner
from src.services.scanner_gateway.scanners.web_scanners.config_checker import (
    check_config_exposure,
)
from src.services.scanner_gateway.scanners.web_scanners.directory_scanner import (
    run_directory_scan,
)
from src.services.scanner_gateway.scanners.web_scanners.header_checker import (
    check_security_headers,
)
from src.services.scanner_gateway.scanners.web_scanners.nikto_scanner import (
    run_nikto_scan,
)
from src.services.scanner_gateway.scanners.web_scanners.source_analyzer import (
    analyze_source_code,
)
from src.services.scanner_gateway.scanners.web_scanners.sqlmap_scanner import (
    run_sqlmap_scan,
)
from src.services.scanner_gateway.scanners.web_scanners.xss_tester import run_xss_test

logger = logging.getLogger(__name__)
config = Settings()


class WebScannerService(BaseScanner):
    """Orchestrates web vulnerability scanners and returns unified output.


    The service runs the configured web scanners and returns a dict with
    structured results. It does not raise; it returns per-tool result objects.
    """

    def scan(self, target: str, **kwargs) -> dict[str, Any]:
        logger.info(f"WebScannerService: running web scans for {target}")
        
        # Get timeout from kwargs or use configured default
        timeout = kwargs.get("timeout", config.timeouts.web_scan_timeout)

        output: dict[str, Any] = {
            "status": "success",
            "target": target,
            "vulnerabilities": [],
            "results": {},
        }
        try:
            try:
                nikto_res = run_nikto_scan(target)
                output["results"]["nikto"] = nikto_res
                if isinstance(nikto_res, dict) and nikto_res.get("vulnerabilities"):
                    output["vulnerabilities"].extend(nikto_res.get("vulnerabilities"))
            except Exception as e:
                logger.exception("nikto failed")
                output["results"]["nikto_error"] = str(e)
            try:
                headers_res = check_security_headers(target)
                output["results"]["headers"] = headers_res
                if isinstance(headers_res, dict) and headers_res.get("vulnerabilities"):
                    output["vulnerabilities"].extend(headers_res.get("vulnerabilities"))
            except Exception as e:
                logger.exception("headers check failed")
                output["results"]["headers_error"] = str(e)

            try:
                dir_res = run_directory_scan(target)
                output["results"]["directory"] = dir_res
                if isinstance(dir_res, dict) and dir_res.get("vulnerabilities"):
                    output["vulnerabilities"].extend(dir_res.get("vulnerabilities"))
            except Exception as e:
                logger.exception("directory scan failed")
                output["results"]["directory_error"] = str(e)

            try:
                xss_res = run_xss_test(target)
                output["results"]["xss"] = xss_res
                if isinstance(xss_res, dict) and xss_res.get("vulnerabilities"):
                    output["vulnerabilities"].extend(xss_res.get("vulnerabilities"))
            except Exception as e:
                logger.exception("xss test failed")
                output["results"]["xss_error"] = str(e)

            try:
                sql_res = run_sqlmap_scan(target)
                output["results"]["sqlmap"] = sql_res
                if isinstance(sql_res, dict) and sql_res.get("vulnerabilities"):
                    output["vulnerabilities"].extend(sql_res.get("vulnerabilities"))
            except Exception as e:
                logger.exception("sqlmap failed")
                output["results"]["sqlmap_error"] = str(e)

            try:
                source_res = analyze_source_code(target)
                output["results"]["source"] = source_res
                if isinstance(source_res, dict) and source_res.get("vulnerabilities"):
                    output["vulnerabilities"].extend(source_res.get("vulnerabilities"))
            except Exception as e:
                logger.exception("source analysis failed")
                output["results"]["source_error"] = str(e)

            try:
                config_res = check_config_exposure(target)
                output["results"]["config"] = config_res
                if isinstance(config_res, dict) and config_res.get("vulnerabilities"):
                    output["vulnerabilities"].extend(config_res.get("vulnerabilities"))
            except Exception as e:
                logger.exception("config check failed")
                output["results"]["config_error"] = str(e)
        except Exception:
            # Generic fallback
            logger.exception("web scan pipeline encountered an error")
            output["status"] = "error"

        return output
