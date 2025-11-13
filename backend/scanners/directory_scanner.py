import subprocess
import logging

logger = logging.getLogger(__name__)

def run_directory_scan(target: str, wordlist: str = "common") -> dict:
    """
    Discover hidden directories and files
    """
    logger.info(f"Running directory scan on {target}")
    
    # Use dirb with common wordlist
    wordlist_path = "/usr/share/dirb/wordlists/common.txt"
    
    try:
        result = subprocess.run(
            ["dirb", target, wordlist_path, "-S", "-r"],
            capture_output=True,
            text=True,
            timeout=120
        )
        
        output = result.stdout
        vulnerabilities = parse_dirb_output(output, target)
        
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
            "raw_output": "Scan timeout"
        }
    except Exception as e:
        logger.error(f"Directory scan failed: {str(e)}")
        return {
            "status": "error",
            "target": target,
            "vulnerabilities": [],
            "raw_output": str(e)
        }

def parse_dirb_output(output: str, target: str) -> list:
    """
    Parse dirb output for interesting findings
    """
    vulns = []  # ← Make sure this is 'vulns'
    interesting_paths = []
    
    for line in output.split('\n'):
        if '==> DIRECTORY:' in line or '+ ' in line:
            path = line.split()[-1] if line.split() else ""
            
            if any(keyword in path.lower() for keyword in 
                ['admin', 'backup', 'config', '.env', 'db', 'sql', 'test']):
                interesting_paths.append(path)
    
    if interesting_paths:
        vulns.append({
            "title": "Sensitive Directories/Files Discovered",
            "severity": "medium", 
            "description": f"Found {len(interesting_paths)} interesting paths: {', '.join(interesting_paths[:5])}",
            "location": target,
            "recommendation": "Restrict access to sensitive directories"
        })
    
    return vulns  # ← Fixed: was 'vulnss'