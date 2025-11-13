import requests
import logging
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

XSS_PAYLOADS = [
    "<script>alert('XSS')</script>",
    "<img src=x onerror=alert('XSS')>",
    "<svg onload=alert('XSS')>",
    "javascript:alert('XSS')"
]

def run_xss_test(target: str, test_forms: bool = True) -> dict:
    """
    Test for XSS vulnerabilities
    """
    vulnerabilities = []
    
    # Test common XSS endpoints
    xss_urls = [
        '/xss.php?q=',
        '/search.php?q=',
        '/comments.php'
    ]
    
    for url_path in xss_urls:
        full_url = f"{target.rstrip('/')}{url_path}"
        
        for payload in XSS_PAYLOADS[:2]:  # Test first 2 payloads
            try:
                response = requests.get(
                    f"{full_url}{payload}",
                    timeout=10,
                    allow_redirects=True
                )
                
                if payload in response.text:
                    vulnerabilities.append({
                        "title": f"Reflected XSS: {url_path}",
                        "severity": "high",
                        "description": f"Unescaped user input reflected in response",
                        "location": full_url,
                        "recommendation": "Sanitize and escape all user inputs before output"
                    })
                    break  # Found XSS, move to next URL
            
            except Exception as e:
                logger.debug(f"XSS test error on {full_url}: {str(e)}")
    
    # Check for forms (stored XSS potential)
    if test_forms:
        try:
            response = requests.get(f"{target.rstrip('/')}/comments.php", timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            if soup.find_all('form'):
                vulnerabilities.append({
                    "title": "Potential Stored XSS in Forms",
                    "severity": "medium",
                    "description": "Forms found that may not sanitize input",
                    "location": f"{target}/comments.php",
                    "recommendation": "Implement input validation and output encoding"
                })
        except Exception as e:
            logger.debug(f"Form check error: {str(e)}")
    
    return {
        "status": "success",
        "target": target,
        "vulnerabilities": vulnerabilities
    }