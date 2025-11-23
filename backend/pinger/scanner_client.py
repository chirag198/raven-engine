#!/usr/bin/env python3
"""
Scanner Client for Pinger Service
Handles communication with scanner services
"""

import requests
import logging
from typing import Dict, Any, Optional
import json

logger = logging.getLogger(__name__)

class ScannerClient:
    def __init__(self):
        # Use localhost since all services run in the same container
        self.go_middleware_url = "http://127.0.0.1:5000"
        self.python_backend_url = "http://127.0.0.1:8000"
        self.timeout = 300  # 5 minutes timeout for scans
    
    def is_scanner_available(self) -> Dict[str, bool]:
        """Check if scanner services are available"""
        status = {
            'go_middleware': False,
            'python_backend': False
        }
        
        try:
            # Check Go middleware
            response = requests.get(f"{self.go_middleware_url}/health", timeout=5)
            status['go_middleware'] = response.status_code == 200
        except:
            # Try alternative endpoint for Go middleware
            try:
                response = requests.get(f"{self.go_middleware_url}/", timeout=5)
                status['go_middleware'] = response.status_code in [200, 404, 405]  # Any response means it's running
            except:
                pass
        
        try:
            # Check Python backend
            response = requests.get(f"{self.python_backend_url}/", timeout=5)
            status['python_backend'] = response.status_code == 200
        except:
            pass
        
        return status
    
    def execute_scan(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Execute scan request through Go middleware"""
        try:
            scan_type = request.get('scanType', '')
            target = request.get('target', '')
            
            logger.info(f"🔍 Executing {scan_type} scan on {target}")
            
            # Prepare request for Go middleware
            scan_request = {
                'userId': request.get('user_id', 'system'),
                'authToken': 'VALID_TOKEN',  # Use valid token for system requests
                'scanType': scan_type,
                'target': target,
                'status': 'processing'
            }
            
            # Send to Go middleware
            response = requests.post(
                f"{self.go_middleware_url}/scan",
                json=scan_request,
                timeout=self.timeout,
                headers={'Content-Type': 'application/json'}
            )
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"✅ Scan completed for {target}")
                return result
            else:
                error_msg = f"Scanner returned status {response.status_code}: {response.text}"
                logger.error(error_msg)
                return {
                    'status': 'error',
                    'error': error_msg,
                    'target': target,
                    'scanType': scan_type
                }
                
        except requests.exceptions.Timeout:
            error_msg = f"Scan timeout for {target}"
            logger.error(error_msg)
            return {
                'status': 'timeout',
                'error': error_msg,
                'target': target,
                'scanType': scan_type
            }
        except Exception as e:
            error_msg = f"Scan failed for {target}: {str(e)}"
            logger.error(error_msg)
            return {
                'status': 'error',
                'error': error_msg,
                'target': target,
                'scanType': scan_type
            }
    
    def get_scanner_stats(self) -> Dict[str, Any]:
        """Get scanner service statistics"""
        availability = self.is_scanner_available()
        
        stats = {
            'go_middleware': {
                'available': availability['go_middleware'],
                'url': self.go_middleware_url
            },
            'python_backend': {
                'available': availability['python_backend'],
                'url': self.python_backend_url
            }
        }
        
        # Try to get more detailed stats if available
        try:
            if availability['python_backend']:
                response = requests.get(f"{self.python_backend_url}/", timeout=5)
                if response.status_code == 200:
                    backend_info = response.json()
                    stats['python_backend']['info'] = backend_info
        except:
            pass
        
        return stats