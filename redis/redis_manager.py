#!/usr/bin/env python3
"""
Redis Data Manager for BlackFlag Scanner
Handles automatic expiration and data management
"""

import redis
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

class RedisDataManager:
    def __init__(self, host='redis-cache', port=6379, db=0):
        self.host = host
        self.port = port
        self.db = db
        self.client = None
        self.TTL_48_HOURS = 48 * 60 * 60  # 48 hours in seconds
        self.connect()
    
    def connect(self):
        """Connect to Redis server"""
        try:
            self.client = redis.Redis(
                host=self.host,
                port=self.port,
                db=self.db,
                decode_responses=True,
                socket_connect_timeout=5
            )
            self.client.ping()
            logger.info(f"Connected to Redis at {self.host}:{self.port}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            self.client = None
    
    def store_scan_result(self, scan_type: str, target: str, result: dict) -> bool:
        """Store scan result with automatic 48-hour expiration"""
        if not self.client:
            return False
        
        try:
            # Generate unique scan ID
            scan_id = f"{scan_type}_{target.replace('://', '_').replace(':', '_')}_{int(datetime.now().timestamp())}"
            
            # Prepare scan data
            scan_data = {
                "id": scan_id,
                "scan_type": scan_type,
                "target": target,
                "timestamp": datetime.now().isoformat(),
                "results": result,
                "ttl": self.TTL_48_HOURS
            }
            
            # Store with automatic expiration
            scan_key = f"scan:result:{scan_type}:{scan_id}"
            success = self.client.setex(scan_key, self.TTL_48_HOURS, json.dumps(scan_data))
            
            if success:
                # Add to recent scans
                self._add_to_recent_scans(scan_id, scan_type, target)
                logger.info(f"Stored scan result: {scan_key} (expires in 48h)")
                return True
            
        except Exception as e:
            logger.error(f"Failed to store scan result: {e}")
        
        return False
    
    def get_scan_result(self, scan_type: str, scan_id: str) -> Optional[dict]:
        """Retrieve scan result"""
        if not self.client:
            return None
        
        try:
            scan_key = f"scan:result:{scan_type}:{scan_id}"
            data = self.client.get(scan_key)
            if data:
                return json.loads(data)
        except Exception as e:
            logger.error(f"Failed to retrieve scan result: {e}")
        
        return None
    
    def get_recent_scans(self, limit: int = 10) -> List[dict]:
        """Get recent scans"""
        if not self.client:
            return []
        
        try:
            recent_scans = self.client.lrange("scans:recent", 0, limit - 1)
            return [json.loads(scan) for scan in recent_scans]
        except Exception as e:
            logger.error(f"Failed to get recent scans: {e}")
            return []
    
    def _add_to_recent_scans(self, scan_id: str, scan_type: str, target: str):
        """Add scan to recent scans list"""
        try:
            scan_summary = {
                "id": scan_id,
                "type": scan_type,
                "target": target,
                "timestamp": datetime.now().isoformat()
            }
            
            self.client.lpush("scans:recent", json.dumps(scan_summary))
            self.client.ltrim("scans:recent", 0, 99)  # Keep only last 100
            self.client.expire("scans:recent", self.TTL_48_HOURS)
            
        except Exception as e:
            logger.error(f"Failed to add to recent scans: {e}")
    
    def cleanup_expired_keys(self) -> int:
        """Manually clean up expired keys"""
        if not self.client:
            return 0
        
        try:
            patterns = ["scan:*", "session:*", "metrics:*"]
            deleted_count = 0
            
            for pattern in patterns:
                keys = self.client.keys(pattern)
                for key in keys:
                    ttl = self.client.ttl(key)
                    if ttl == -2:  # Key doesn't exist
                        continue
                    elif ttl == -1:  # Key exists but no expiration
                        # Set expiration for keys without TTL
                        self.client.expire(key, self.TTL_48_HOURS)
            
            logger.info(f"Cleanup completed, processed {len(keys)} keys")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            return 0
    
    def get_stats(self) -> dict:
        """Get Redis statistics"""
        if not self.client:
            return {}
        
        try:
            info = self.client.info()
            
            # Count keys by pattern
            scan_keys = len(self.client.keys("scan:*"))
            session_keys = len(self.client.keys("session:*"))
            metric_keys = len(self.client.keys("metrics:*"))
            
            return {
                "memory_used": info.get('used_memory_human', 'N/A'),
                "total_keys": info.get('db0', {}).get('keys', 0),
                "scan_keys": scan_keys,
                "session_keys": session_keys,
                "metric_keys": metric_keys,
                "expired_keys": info.get('expired_keys', 0),
                "uptime": info.get('uptime_in_seconds', 0)
            }
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            return {}

# Global manager instance
redis_manager = RedisDataManager()