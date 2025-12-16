import requests
import logging

logger = logging.getLogger(__name__)

SENSITIVE_FILES = [
    '.env',
    'config.php',
    'wp-config.php',
    '.htaccess',
    '.git/config',
    'composer.json',
    'package.json',
    'web.config',
    'database.yml',
    '.htpasswd',
    'phpinfo.php'
]

def check_config_exposure(target: str, files: list = None) -> dict:
    """
    Check for exposed configuration files
    """
    if files is None:
        files = SENSITIVE_FILES
    
    vulnerabilities = []
    
    for filename in files:
        url = f"{target.rstrip('/')}/{filename}"
        
        try:
            response = requests.get(url, timeout=5, allow_redirects=False)
            
            if response.status_code == 200:
                vulnerabilities.append({
                    "title": f"Exposed Configuration File: {filename}",
                    "severity": "critical" if filename == '.env' else "high",
                    "description": f"File {filename} is publicly accessible",
                    "location": url,
                    "recommendation": f"Block access to {filename} via server configuration"
                })
        
        except Exception as e:
            logger.debug(f"Config check error for {filename}: {str(e)}")
    
    return {
        "status": "success",
        "target": target,
        "vulnerabilities": vulnerabilities
    }