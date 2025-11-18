#!/usr/bin/env python3
"""
Redis Mock Data Population Script
Populates Redis with mock scan data and sets 48-hour expiration
"""

import json
import redis
import time
import sys
from datetime import datetime, timedelta
import uuid

# Redis Configuration
REDIS_HOST = 'localhost'  # Change to 'redis-cache' when running in Docker
REDIS_PORT = 6379
REDIS_DB = 0
TTL_48_HOURS = 48 * 60 * 60  # 48 hours in seconds

def connect_redis():
    """Connect to Redis server"""
    try:
        r = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT, 
            db=REDIS_DB,
            decode_responses=True,
            socket_connect_timeout=5
        )
        r.ping()
        print(f"✅ Connected to Redis at {REDIS_HOST}:{REDIS_PORT}")
        return r
    except Exception as e:
        print(f"❌ Failed to connect to Redis: {e}")
        sys.exit(1)

def load_mock_data():
    """Load mock data from JSON file"""
    try:
        with open('/mocks/mockRequest.json', 'r') as f:
            data = json.load(f)
        print("✅ Loaded mock data from JSON file")
        return data
    except Exception as e:
        print(f"❌ Failed to load mock data: {e}")
        sys.exit(1)

def populate_scan_results(redis_client, scan_requests):
    """Populate Redis with scan results"""
    print("\n📊 Populating scan results...")
    
    for scan in scan_requests:
        # Store individual scan result
        scan_key = f"scan:result:{scan['scan_type']}:{scan['id']}"
        redis_client.setex(scan_key, TTL_48_HOURS, json.dumps(scan))
        
        # Store scan by target for quick lookup
        target_key = f"scan:target:{scan['target'].replace('://', '_').replace(':', '_')}"
        redis_client.sadd(target_key, scan['id'])
        redis_client.expire(target_key, TTL_48_HOURS)
        
        # Store recent scans list
        recent_key = "scans:recent"
        scan_summary = {
            "id": scan['id'],
            "type": scan['scan_type'],
            "target": scan['target'],
            "timestamp": scan['timestamp'],
            "status": scan['results']['status'],
            "vuln_count": len(scan['results']['vulnerabilities'])
        }
        redis_client.lpush(recent_key, json.dumps(scan_summary))
        redis_client.expire(recent_key, TTL_48_HOURS)
        
        print(f"  ✓ Stored scan: {scan['id']} ({scan['scan_type']})")

def populate_user_sessions(redis_client, user_sessions):
    """Populate Redis with user session data"""
    print("\n👥 Populating user sessions...")
    
    for session in user_sessions:
        session_key = f"session:{session['session_id']}"
        redis_client.setex(session_key, TTL_48_HOURS, json.dumps(session))
        
        # Add to active sessions set
        redis_client.sadd("sessions:active", session['session_id'])
        redis_client.expire("sessions:active", TTL_48_HOURS)
        
        print(f"  ✓ Stored session: {session['session_id']}")

def populate_system_metrics(redis_client, metrics):
    """Populate Redis with system metrics"""
    print("\n📈 Populating system metrics...")
    
    # Store individual metrics
    for key, value in metrics.items():
        metric_key = f"metrics:{key}"
        redis_client.setex(metric_key, TTL_48_HOURS, json.dumps(value))
        print(f"  ✓ Stored metric: {key}")
    
    # Store aggregated metrics
    redis_client.setex("metrics:all", TTL_48_HOURS, json.dumps(metrics))

def create_additional_test_data(redis_client):
    """Create additional test data for various scenarios"""
    print("\n🧪 Creating additional test data...")
    
    # Cache some scan results with different TTLs for testing
    test_scans = [
        {
            "key": "scan:nmap:test_quick",
            "data": {"type": "nmap", "result": "quick scan completed", "ports": [22, 80]},
            "ttl": TTL_48_HOURS
        },
        {
            "key": "scan:nikto:test_web", 
            "data": {"type": "nikto", "result": "web scan completed", "vulns": 3},
            "ttl": TTL_48_HOURS
        }
    ]
    
    for scan in test_scans:
        redis_client.setex(scan['key'], scan['ttl'], json.dumps(scan['data']))
        print(f"  ✓ Created test scan: {scan['key']}")

def set_expiration_monitoring(redis_client):
    """Set up monitoring for key expiration"""
    print("\n⏰ Setting up expiration monitoring...")
    
    # Create a key to track when data was populated
    population_info = {
        "populated_at": datetime.now().isoformat(),
        "expires_at": (datetime.now() + timedelta(hours=48)).isoformat(),
        "total_keys": len(redis_client.keys("*")),
        "auto_cleanup": True
    }
    
    redis_client.setex("system:population_info", TTL_48_HOURS, json.dumps(population_info))
    
    # Set up a key that expires in 48 hours to trigger cleanup
    redis_client.setex("system:cleanup_trigger", TTL_48_HOURS, "trigger_cleanup")
    
    print(f"  ✓ Expiration monitoring set for 48 hours")
    print(f"  ✓ Data will auto-expire on: {population_info['expires_at']}")

def main():
    """Main population function"""
    print("🚀 BlackFlag Redis Data Population")
    print("=" * 50)
    
    # Connect to Redis
    redis_client = connect_redis()
    
    # Load mock data
    mock_data = load_mock_data()
    
    # Clear existing data (optional)
    print("\n🧹 Clearing existing mock data...")
    for key in redis_client.scan_iter(match="scan:*"):
        redis_client.delete(key)
    for key in redis_client.scan_iter(match="session:*"):
        redis_client.delete(key)
    for key in redis_client.scan_iter(match="metrics:*"):
        redis_client.delete(key)
    
    # Populate data
    populate_scan_results(redis_client, mock_data['scan_requests'])
    populate_user_sessions(redis_client, mock_data['user_sessions'])
    populate_system_metrics(redis_client, mock_data['system_metrics'])
    create_additional_test_data(redis_client)
    set_expiration_monitoring(redis_client)
    
    # Summary
    total_keys = len(redis_client.keys("*"))
    print(f"\n✅ Population completed successfully!")
    print(f"📊 Total keys in Redis: {total_keys}")
    print(f"⏰ All data will expire in 48 hours")
    print(f"🔄 Run this script again to refresh data")

if __name__ == "__main__":
    main()