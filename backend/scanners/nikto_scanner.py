import subprocess
import logging

logger = logging.getLogger(__name__)

def run_nikto_scan(target: str) -> dict:
    """
    Run Nikto web vulnerability scanner
    """
    logger.info(f"Running Nikto scan on {target}")
    
    try:
        result = subprocess.run(
            ["nikto", "-h", target],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        output = result.stdout if result.returncode == 0 else result.stderr
        vulnerabilities = parse_nikto_output(output)
        
        return {
            "status": "success",
            "target": target,
            "vulnerabilities": vulnerabilities,
            "raw_output": output
        }
    
    except subprocess.TimeoutExpired:
        return {
            "status": "timeout",
            "target": target,
            "vulnerabilities": [],
            "raw_output": "Scan timeout after 5 minutes"
        }
    except Exception as e:
        logger.error(f"Nikto scan failed: {str(e)}")
        return {
            "status": "error",
            "target": target,
            "vulnerabilities": [],
            "raw_output": str(e)
        }

def parse_nikto_output(output: str) -> list:
    """
    Parse Nikto output to extract vulnerabilities
    """
    print("RAW OUTPUT FROM NIKTO:\n", output)

    vulns = []
    
    for line in output.split('\n'):
        if '+ ' in line and any(keyword in line.lower() for keyword in 
            ['vuln', 'missing', 'found', 'accessible', 'exposed', 'weak']):
            
            severity = "medium"
            if any(word in line.lower() for word in ['critical', 'dangerous', 'shell']):
                severity = "high"
            elif any(word in line.lower() for word in ['info', 'banner']):
                severity = "low"
            
            vulns.append({
                "title": "Web Server Vulnerability",
                "severity": severity,
                "description": line.strip(),
                "location": "Web Server",
                "recommendation": "Review Nikto findings and patch affected components"
            })
    
    return vulns