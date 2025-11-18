#!/usr/bin/env python3
"""
Redis Cleanup Script
Manually clean up expired or old data
"""

import redis
import json
import sys
from datetime import datetime, timedelta

REDIS_HOST = 'localhost'  # Change to 'redis-cache' when running in Docker
REDIS_PORT = 6379
REDIS_DB = 0

def connect_redis():
    """Connect to Redis server"""
    try:
        r = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=REDIS_DB,
            decode_responses=True
        )
        r.ping()
        print(f"✅ Connected to Redis at {REDIS_HOST}:{REDIS_PORT}")
        return r
    except Exception as e:
        print(f"❌ Failed to connect to Redis: {e}")
        sys.exit(1)

def cleanup_expired_data(redis_client):
    """Clean up expired data manually"""
    print("🧹 Cleaning up expired data...")
    
    patterns_to_clean = [
        "scan:*",
        "session:*", 
        "metrics:*",
        "scans:recent",
        "sessions:active"
    ]
    
    total_deleted = 0
    for pattern in patterns_to_clean:
        keys = redis_client.keys(pattern)
        if keys:
            deleted = redis_client.delete(*keys)
            total_deleted += deleted
            print(f"  ✓ Deleted {deleted} keys matching '{pattern}'")
    
    print(f"🗑️  Total keys deleted: {total_deleted}")
    return total_deleted

def get_redis_stats(redis_client):
    """Get current Redis statistics"""
    print("\n📊 Current Redis Statistics:")
    
    info = redis_client.info()
    print(f"  • Used Memory: {info.get('used_memory_human', 'N/A')}")
    print(f"  • Total Keys: {info.get('db0', {}).get('keys', 0) if 'db0' in info else 0}")
    print(f"  • Expired Keys: {info.get('expired_keys', 0)}")
    print(f"  • Evicted Keys: {info.get('evicted_keys', 0)}")
    
    # Check population info if exists
    try:
        pop_info = redis_client.get("system:population_info")
        if pop_info:
            data = json.loads(pop_info)
            print(f"  • Last Populated: {data.get('populated_at', 'Unknown')}")
            print(f"  • Expires At: {data.get('expires_at', 'Unknown')}")
    except:
        print("  • No population info found")

def main():
    """Main cleanup function"""
    print("🧹 BlackFlag Redis Cleanup Tool")
    print("=" * 40)
    
    redis_client = connect_redis()
    
    # Show current stats
    get_redis_stats(redis_client)
    
    # Ask for confirmation
    print("\n⚠️  This will delete ALL scan data, sessions, and metrics!")
    confirm = input("Are you sure you want to proceed? (yes/no): ")
    
    if confirm.lower() == 'yes':
        deleted_count = cleanup_expired_data(redis_client)
        print(f"\n✅ Cleanup completed! Deleted {deleted_count} keys.")
        
        # Show stats after cleanup
        get_redis_stats(redis_client)
    else:
        print("❌ Cleanup cancelled.")

if __name__ == "__main__":
    main()