import logging
import subprocess

import requests

logger = logging.getLogger(__name__)


def run_nikto_scan(target: str) -> dict:
    """
    Run Nikto web vulnerability scanner with custom checks
    """
    logger.info(f"Running Nikto scan on {target}")

    vulnerabilities = []

    # First, run standard Nikto scan
    try:
        result = subprocess.run(
            ["perl", "/opt/nikto/program/nikto.pl", "-h", target],
            capture_output=True,
            text=True,
            timeout=8,  # Reduced timeout
        )

        output = result.stdout if result.returncode == 0 else result.stderr
        nikto_vulns = parse_nikto_output(output)
        vulnerabilities.extend(nikto_vulns)

    except subprocess.TimeoutExpired:
        logger.warning("Nikto scan timeout")
        output = "Nikto scan timeout"
    except Exception as e:
        logger.error(f"Nikto scan failed: {str(e)}")
        output = str(e)

    # Add custom checks for your vulnerable website
    custom_vulns = run_custom_web_checks(target)
    vulnerabilities.extend(custom_vulns)

    return {
        "status": "success",
        "target": target,
        "vulnerabilities": vulnerabilities,
        "raw_output": output if "output" in locals() else "Custom checks completed",
    }


def run_custom_web_checks(target: str) -> list:
    """
    Custom vulnerability checks for your specific target website
    """
    vulnerabilities = []

    try:
        # Test main page accessibility
        response = requests.get(target, timeout=1)
        if response.status_code != 200:
            logger.warning(f"Target not accessible: {response.status_code}")
            return vulnerabilities

        # Check for specific vulnerable pages
        vulnerable_pages = [
            "/sqli.php",
            "/xss.php",
            "/cmd.php",
            "/upload.php",
            "/comments.php",
            "/admin.php",
            "/admin/",
            "/.env",
            "/backups/",
            "/config.php",
        ]

        for page in vulnerable_pages:
            page_url = f"{target.rstrip('/')}{page}"
            try:
                page_response = requests.get(page_url, timeout=1)

                if page_response.status_code == 200:
                    # Determine severity based on page type
                    severity = get_page_severity(page, page_response.text)

                    vulnerabilities.append(
                        {
                            "title": f"Vulnerable Page Detected: {page}",
                            "severity": severity,
                            "description": get_page_description(page),
                            "location": page_url,
                            "recommendation": get_page_recommendation(page),
                        }
                    )

            except Exception as e:
                logger.debug(f"Error checking {page}: {str(e)}")

        # Check for SQL injection in sqli.php
        sqli_test_url = f"{target.rstrip('/')}/sqli.php?q=' OR '1'='1"
        try:
            sqli_response = requests.get(sqli_test_url, timeout=1)
            if "Results" in sqli_response.text and len(sqli_response.text) > 1000:
                vulnerabilities.append(
                    {
                        "title": "SQL Injection Vulnerability Confirmed",
                        "severity": "critical",
                        "description": "SQL injection payload successfully executed",
                        "location": sqli_test_url,
                        "recommendation": "Use prepared statements and input validation",
                    }
                )
        except Exception as e:
            logger.debug(f"SQL injection test failed: {str(e)}")

        # Check for XSS in xss.php
        xss_test_url = f"{target.rstrip('/')}/xss.php?q=<script>alert('XSS')</script>"
        try:
            xss_response = requests.get(xss_test_url, timeout=1)
            if "<script>alert('XSS')</script>" in xss_response.text:
                vulnerabilities.append(
                    {
                        "title": "Reflected XSS Vulnerability Confirmed",
                        "severity": "high",
                        "description": "XSS payload successfully reflected without encoding",
                        "location": xss_test_url,
                        "recommendation": "Implement proper output encoding and CSP headers",
                    }
                )
        except Exception as e:
            logger.debug(f"XSS test failed: {str(e)}")

        # Check for missing security headers
        main_response = requests.get(target, timeout=1)
        headers = main_response.headers

        missing_headers = []
        security_headers = [
            "X-Frame-Options",
            "X-Content-Type-Options",
            "Strict-Transport-Security",
            "Content-Security-Policy",
        ]

        for header in security_headers:
            if header not in headers:
                missing_headers.append(header)

        if missing_headers:
            vulnerabilities.append(
                {
                    "title": "Missing Security Headers",
                    "severity": "medium",
                    "description": f"Missing headers: {', '.join(missing_headers)}",
                    "location": target,
                    "recommendation": "Implement security headers to prevent common attacks",
                }
            )

    except Exception as e:
        logger.error(f"Custom web checks failed: {str(e)}")

    return vulnerabilities


def get_page_severity(page: str, content: str) -> str:
    """Determine severity based on page type"""
    if page in ["/.env", "/config.php"]:
        return "critical"
    elif page in ["/sqli.php", "/cmd.php"]:
        return "high"
    elif page in ["/admin.php", "/admin/", "/backups/"]:
        return "high"
    elif page in ["/xss.php", "/upload.php", "/comments.php"]:
        return "medium"
    else:
        return "low"


def get_page_description(page: str) -> str:
    """Get description for vulnerable page"""
    descriptions = {
        "/sqli.php": "SQL injection test page accessible",
        "/xss.php": "Cross-site scripting test page accessible",
        "/cmd.php": "Command injection test page accessible",
        "/upload.php": "Insecure file upload page accessible",
        "/comments.php": "User comment page with potential stored XSS",
        "/admin.php": "Administrative interface accessible without authentication",
        "/admin/": "Administrative directory accessible",
        "/.env": "Environment configuration file exposed",
        "/backups/": "Backup directory accessible",
        "/config.php": "Configuration file accessible",
    }
    return descriptions.get(page, f"Potentially vulnerable page: {page}")


def get_page_recommendation(page: str) -> str:
    """Get recommendation for vulnerable page"""
    recommendations = {
        "/sqli.php": "Remove test pages from production or implement proper input validation",
        "/xss.php": "Remove test pages from production or implement output encoding",
        "/cmd.php": "Remove test pages from production or sanitize command inputs",
        "/upload.php": "Implement file type validation and access controls",
        "/comments.php": "Implement XSS protection and input sanitization",
        "/admin.php": "Implement authentication and access controls",
        "/admin/": "Restrict access to administrative areas",
        "/.env": "Move environment files outside web root",
        "/backups/": "Restrict access to backup directories",
        "/config.php": "Move configuration files outside web root",
    }
    return recommendations.get(page, "Review and secure this resource")


def parse_nikto_output(output: str) -> list:
    """
    Parse Nikto output to extract vulnerabilities
    """
    print("RAW OUTPUT FROM NIKTO:\n", output)

    vulns = []

    for line in output.split("\n"):
        if "+ " in line and any(
            keyword in line.lower()
            for keyword in [
                "vuln",
                "missing",
                "found",
                "accessible",
                "exposed",
                "weak",
                "error",
                "directory",
            ]
        ):
            severity = "medium"
            if any(
                word in line.lower()
                for word in ["critical", "dangerous", "shell", "injection"]
            ):
                severity = "high"
            elif any(word in line.lower() for word in ["info", "banner", "version"]):
                severity = "low"

            vulns.append(
                {
                    "title": "Nikto Finding",
                    "severity": severity,
                    "description": line.strip(),
                    "location": "Web Server",
                    "recommendation": "Review Nikto finding and implement appropriate fixes",
                }
            )

    return vulns
