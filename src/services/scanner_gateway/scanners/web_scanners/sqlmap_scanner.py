import logging
import subprocess

logger = logging.getLogger(__name__)


def run_sqlmap_scan(target: str, test_urls: list = None) -> dict:
    """
    Run SQLmap injection testing
    """
    if test_urls is None:
        test_urls = ["/sqli.php?q=test", "/login.php", "/search.php"]

    vulnerabilities = []

    for path in test_urls:
        full_url = f"{target.rstrip('/')}{path}"
        logger.info(f"Testing SQL injection on {full_url}")

        try:
            result = subprocess.run(
                [
                    "sqlmap",
                    "-u",
                    full_url,
                    "--batch",
                    "--level=1",
                    "--risk=1",
                    "--technique=BEUST",
                    "--timeout=30",
                    "--retries=1",
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )

            output = result.stdout + result.stderr

            if any(
                keyword in output.lower()
                for keyword in ["vulnerable", "injectable", "parameter"]
            ):
                vulnerabilities.append(
                    {
                        "title": f"SQL Injection Found: {path}",
                        "severity": "high",
                        "description": f"SQL injection vulnerability detected in {path}",
                        "location": full_url,
                        "recommendation": "Use prepared statements and parameterized queries",
                    }
                )

        except subprocess.TimeoutExpired:
            logger.warning(f"SQLmap timeout on {full_url}")
        except Exception as e:
            logger.error(f"SQLmap error: {str(e)}")

    return {"status": "success", "target": target, "vulnerabilities": vulnerabilities}
