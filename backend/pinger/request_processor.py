#!/usr/bin/env python3
"""
Request Processor for Pinger Service
Handles the processing of scan requests
"""

import logging
import json
import os
from typing import Dict, Any, List
from .redis_client import RedisClient
from .scanner_client import ScannerClient
from .result_formatter import ResultFormatter

logger = logging.getLogger(__name__)

class RequestProcessor:
    def __init__(self):
        self.redis_client = RedisClient()
        self.scanner_client = ScannerClient()
        self.result_formatter = ResultFormatter()
    
    def load_mock_data(self) -> List[Dict[str, Any]]:
        """Load mock data from JSON file"""
        # Try multiple possible locations for the mock data
        possible_paths = [
            '/app/mocks/mockRequest.json',
            '/mocks/mockRequest.json', 
            './mocks/mockRequest.json',
            '/app/redis/mocks/mockRequest.json'
        ]
        
        for path in possible_paths:
            try:
                if os.path.exists(path):
                    with open(path, 'r') as f:
                        data = json.load(f)
                    logger.info(f"✅ Loaded mock data from {path}")
                    return data.get('scan_requests', [])
            except Exception as e:
                logger.debug(f"Failed to load from {path}: {e}")
                continue
        
        # If no file found, create basic mock data
        logger.warning("⚠️ No mock data file found, creating basic requests...")
        return self._create_basic_mock_data()
    
    def _create_basic_mock_data(self) -> List[Dict[str, Any]]:
        """Create basic mock data if file not found"""
        return [
            {
                "user_id": "system_user_001",
                "project_id": "proj_target_system_001",
                "auth_token": "VALID_TOKEN",
                "target": "target",
                "scanType": "system-full",
                "status": "submitted"
            },
            {
                "user_id": "system_user_002",
                "project_id": "proj_target_web_001", 
                "auth_token": "VALID_TOKEN",
                "target": "http://target:80",
                "scanType": "web",
                "status": "submitted"
            }
        ]
    
    def ensure_requests_available(self) -> bool:
        """Ensure there are requests in Redis, populate if empty"""
        try:
            pending_requests = self.redis_client.get_pending_requests()
            
            if not pending_requests:
                logger.info("🔄 No requests found in Redis, loading mock data...")
                mock_data = self.load_mock_data()
                
                if mock_data:
                    populated_count = self.redis_client.populate_mock_requests(mock_data)
                    logger.info(f"✅ Populated {populated_count} mock requests")
                    return populated_count > 0
                else:
                    logger.warning("⚠️ No mock data available to populate")
                    return False
            else:
                logger.info(f"📋 Found {len(pending_requests)} pending requests")
                return True
                
        except Exception as e:
            logger.error(f"Failed to ensure requests availability: {e}")
            return False
    
    def process_single_request(self, request: Dict[str, Any]) -> bool:
        """Process a single scan request"""
        try:
            request_id = request.get('id', 'unknown')
            target = request.get('target', 'unknown')
            scan_type = request.get('scanType', 'unknown')
            
            logger.info(f"🔄 Processing request {request_id}: {scan_type} scan of {target}")
            
            # Mark as processing
            if not self.redis_client.mark_request_processing(request):
                logger.error(f"Failed to mark request {request_id} as processing")
                return False
            
            # Execute scan
            scan_results = self.scanner_client.execute_scan(request)
            
            # Store completed request
            if self.redis_client.store_completed_request(request, scan_results):
                # Format and display results
                formatted_results = self.result_formatter.format_scan_results(
                    {**request, 'completed_at': scan_results.get('completed_at')}, 
                    scan_results
                )
                print(formatted_results)
                
                logger.info(f"✅ Successfully processed request {request_id}")
                return True
            else:
                logger.error(f"Failed to store results for request {request_id}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to process request: {e}")
            return False
    
    def process_all_pending_requests(self) -> int:
        """Process all pending requests"""
        try:
            pending_requests = self.redis_client.get_pending_requests()
            
            if not pending_requests:
                return 0
            
            processed_count = 0
            for request in pending_requests:
                if self.process_single_request(request):
                    processed_count += 1
                else:
                    logger.warning(f"Failed to process request {request.get('id', 'unknown')}")
            
            return processed_count
            
        except Exception as e:
            logger.error(f"Failed to process pending requests: {e}")
            return 0
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        redis_stats = self.redis_client.get_stats()
        scanner_stats = self.scanner_client.get_scanner_stats()
        
        return {
            'redis': redis_stats,
            'scanners': scanner_stats,
            'timestamp': 'N/A'
        }
    
    def cleanup_old_data(self) -> int:
        """Cleanup expired data"""
        return self.redis_client.cleanup_expired_keys()