#!/usr/bin/env python3
"""
Redis Client for Pinger Service
Handles all Redis operations for request processing
"""

import redis
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import uuid

logger = logging.getLogger(__name__)

class RedisClient:
    def __init__(self, host='redis-cache', port=6379, db=0):
        self.host = host
        self.port = port
        self.db = db
        self.client = None
        self.TTL_48_HOURS = 48 * 60 * 60  # 48 hours in seconds
        self.connect()
    
    def connect(self):
        """Connect to Redis server with retry logic"""
        max_retries = 5
        for attempt in range(max_retries):
            try:
                self.client = redis.Redis(
                    host=self.host,
                    port=self.port,
                    db=self.db,
                    decode_responses=True,
                    socket_connect_timeout=10,
                    socket_timeout=10
                )
                self.client.ping()
                logger.info(f"✅ Connected to Redis at {self.host}:{self.port}")
                return True
            except Exception as e:
                logger.warning(f"Redis connection attempt {attempt + 1}/{max_retries} failed: {e}")
                if attempt < max_retries - 1:
                    import time
                    time.sleep(2)
                else:
                    logger.error(f"❌ Failed to connect to Redis after {max_retries} attempts")
                    self.client = None
                    return False
        return False
    
    def is_connected(self) -> bool:
        """Check if Redis connection is alive"""
        if not self.client:
            return False
        try:
            self.client.ping()
            return True
        except:
            return False
    
    def get_pending_requests(self) -> List[Dict[str, Any]]:
        """Get all pending scan requests"""
        if not self.client:
            return []
        
        try:
            # Look for request keys
            request_keys = self.client.keys("request:pending:*")
            requests = []
            
            for key in request_keys:
                try:
                    data = self.client.get(key)
                    if data:
                        request = json.loads(data)
                        request['redis_key'] = key
                        requests.append(request)
                except Exception as e:
                    logger.error(f"Failed to parse request {key}: {e}")
            
            return requests
        except Exception as e:
            logger.error(f"Failed to get pending requests: {e}")
            return []
    
    def mark_request_processing(self, request: Dict[str, Any]) -> bool:
        """Mark request as being processed"""
        if not self.client:
            return False
        
        try:
            old_key = request.get('redis_key', '')
            if not old_key:
                return False
            
            # Create processing key
            request_id = request.get('id', str(uuid.uuid4()))
            processing_key = f"request:processing:{request_id}"
            
            # Add processing timestamp
            request['processing_started'] = datetime.now().isoformat()
            request['status'] = 'processing'
            
            # Move to processing queue
            self.client.setex(processing_key, self.TTL_48_HOURS, json.dumps(request))
            self.client.delete(old_key)
            
            logger.info(f"🔄 Marked request {request_id} as processing")
            return True
        except Exception as e:
            logger.error(f"Failed to mark request as processing: {e}")
            return False
    
    def store_completed_request(self, request: Dict[str, Any], results: Dict[str, Any]) -> bool:
        """Store completed request with results"""
        if not self.client:
            return False
        
        try:
            request_id = request.get('id', str(uuid.uuid4()))
            
            # Prepare final data
            completed_request = {
                **request,
                'scan_results': results,
                'status': 'completed',
                'completed_at': datetime.now().isoformat(),
                'processing_time_seconds': self._calculate_processing_time(request)
            }
            
            # Store in completed queue
            completed_key = f"request:completed:{request_id}"
            self.client.setex(completed_key, self.TTL_48_HOURS, json.dumps(completed_request))
            
            # Remove from processing queue
            processing_key = f"request:processing:{request_id}"
            self.client.delete(processing_key)
            
            # Add to recent completions list
            self._add_to_recent_completions(completed_request)
            
            logger.info(f"✅ Stored completed request {request_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to store completed request: {e}")
            return False
    
    def _calculate_processing_time(self, request: Dict[str, Any]) -> float:
        """Calculate processing time in seconds"""
        try:
            start_time = request.get('processing_started')
            if start_time:
                start = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                end = datetime.now()
                return (end - start).total_seconds()
        except:
            pass
        return 0.0
    
    def _add_to_recent_completions(self, completed_request: Dict[str, Any]):
        """Add to recent completions list"""
        try:
            summary = {
                'id': completed_request['id'],
                'scan_type': completed_request['scanType'],
                'target': completed_request['target'],
                'completed_at': completed_request['completed_at'],
                'vulnerability_count': len(completed_request.get('scan_results', {}).get('vulnerabilities', []))
            }
            
            self.client.lpush("completions:recent", json.dumps(summary))
            self.client.ltrim("completions:recent", 0, 49)  # Keep last 50
            self.client.expire("completions:recent", self.TTL_48_HOURS)
        except Exception as e:
            logger.error(f"Failed to add to recent completions: {e}")
    
    def populate_mock_requests(self, mock_data: List[Dict[str, Any]]) -> int:
        """Populate Redis with mock requests"""
        if not self.client:
            return 0
        
        try:
            populated = 0
            for request in mock_data:
                request_id = str(uuid.uuid4())
                request['id'] = request_id
                request['status'] = 'pending'
                request['created_at'] = datetime.now().isoformat()
                
                key = f"request:pending:{request_id}"
                self.client.setex(key, self.TTL_48_HOURS, json.dumps(request))
                populated += 1
                
            logger.info(f"📊 Populated {populated} mock requests")
            return populated
        except Exception as e:
            logger.error(f"Failed to populate mock requests: {e}")
            return 0
    
    def get_stats(self) -> Dict[str, Any]:
        """Get Redis statistics"""
        if not self.client:
            return {'status': 'disconnected'}
        
        try:
            pending_count = len(self.client.keys("request:pending:*"))
            processing_count = len(self.client.keys("request:processing:*"))
            completed_count = len(self.client.keys("request:completed:*"))
            total_keys = len(self.client.keys("*"))
            
            info = self.client.info()
            
            return {
                'status': 'connected',
                'pending_requests': pending_count,
                'processing_requests': processing_count,
                'completed_requests': completed_count,
                'total_keys': total_keys,
                'memory_used': info.get('used_memory_human', 'N/A'),
                'connected_clients': info.get('connected_clients', 0)
            }
        except Exception as e:
            logger.error(f"Failed to get Redis stats: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def cleanup_expired_keys(self) -> int:
        """Cleanup expired keys manually"""
        if not self.client:
            return 0
        
        try:
            patterns = ["request:*", "completions:*", "session:*"]
            cleaned = 0
            
            for pattern in patterns:
                keys = self.client.keys(pattern)
                for key in keys:
                    ttl = self.client.ttl(key)
                    if ttl == -2:  # Key doesn't exist
                        continue
                    elif ttl == -1:  # Key exists but no expiration
                        self.client.expire(key, self.TTL_48_HOURS)
                        cleaned += 1
            
            return cleaned
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            return 0