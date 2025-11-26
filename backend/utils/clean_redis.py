#!/usr/bin/env python3
"""
Redis Database Cleaner
Cleans all scanner-related data from Redis database
"""

import redis
import json
import sys
from datetime import datetime
from typing import Dict, List, Any

class RedisCleanup:
    def __init__(self, host='redis-cache', port=6379, db=0):
        self.host = host
        self.port = port
        self.db = db
        self.client = None
        self.connect()
    
    def connect(self):
        """Connect to Redis server"""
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
            print(f"✅ Connected to Redis at {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"❌ Failed to connect to Redis: {e}")
            return False
    
    def get_all_scanner_keys(self) -> Dict[str, List[str]]:
        """Get all scanner-related keys organized by type"""
        if not self.client:
            return {}
        
        key_patterns = {
            'pending_requests': 'request:pending:*',
            'processing_requests': 'request:processing:*',
            'completed_requests': 'request:completed:*',
            'recent_completions': 'completions:recent',
            'user_sessions': 'session:*',
            'system_metrics': 'metrics:*',
            'cache_data': 'cache:*'
        }
        
        all_keys = {}
        for category, pattern in key_patterns.items():
            keys = self.client.keys(pattern)
            all_keys[category] = keys
        
        return all_keys
    
    def show_current_data_summary(self):
        """Show summary of current data before cleaning"""
        print("\n" + "="*80)
        print("📊 CURRENT REDIS DATA SUMMARY")
        print("="*80)
        
        all_keys = self.get_all_scanner_keys()
        total_keys = 0
        
        for category, keys in all_keys.items():
            count = len(keys)
            total_keys += count
            status_icon = "📋" if count > 0 else "📪"
            print(f"{status_icon} {category.replace('_', ' ').title()}: {count} keys")
            
            # Show first few keys as examples
            if keys and count <= 3:
                for key in keys:
                    print(f"   └── {key}")
            elif keys and count > 3:
                for key in keys[:2]:
                    print(f"   ├── {key}")
                print(f"   └── ... and {count-2} more")
        
        print(f"\n📊 Total Scanner Keys: {total_keys}")
        
        # Show Redis memory usage
        try:
            info = self.client.info()
            memory_used = info.get('used_memory_human', 'N/A')
            total_keys_redis = info.get('db0', {}).get('keys', 0)
            print(f"💾 Memory Usage: {memory_used}")
            print(f"🔑 Total Redis Keys: {total_keys_redis}")
        except:
            pass
    
    def clean_by_category(self, categories: List[str] = None):
        """Clean specific categories or all if none specified"""
        if not self.client:
            print("❌ Not connected to Redis")
            return
        
        all_keys = self.get_all_scanner_keys()
        
        if categories is None:
            categories = list(all_keys.keys())
        
        total_deleted = 0
        
        print(f"\n🧹 CLEANING REDIS DATA")
        print("="*50)
        
        for category in categories:
            if category not in all_keys:
                print(f"⚠️ Category '{category}' not found")
                continue
                
            keys = all_keys[category]
            if not keys:
                print(f"📪 {category}: No keys to delete")
                continue
            
            deleted_count = 0
            for key in keys:
                try:
                    result = self.client.delete(key)
                    if result:
                        deleted_count += 1
                except Exception as e:
                    print(f"❌ Failed to delete {key}: {e}")
            
            total_deleted += deleted_count
            status_icon = "✅" if deleted_count > 0 else "📪"
            print(f"{status_icon} {category}: Deleted {deleted_count}/{len(keys)} keys")
        
        print(f"\n✅ Total keys deleted: {total_deleted}")
        return total_deleted
    
    def clean_all(self):
        """Clean all scanner-related data"""
        self.show_current_data_summary()
        
        print(f"\n⚠️  WARNING: This will delete ALL scanner data from Redis!")
        response = input("Are you sure you want to continue? (yes/no): ").lower()
        
        if response != 'yes':
            print("❌ Cleanup cancelled")
            return False
        
        deleted = self.clean_by_category()
        
        if deleted > 0:
            print(f"\n🎉 Successfully cleaned Redis database!")
            print(f"📊 Deleted {deleted} keys")
            
            # Show final state
            print(f"\n📋 FINAL STATE:")
            self.show_current_data_summary()
        else:
            print("📪 No data found to clean")
        
        return True
    
    def clean_specific(self, category: str):
        """Clean specific category only"""
        self.show_current_data_summary()
        
        print(f"\n⚠️  WARNING: This will delete all '{category}' data!")
        response = input(f"Delete all {category}? (yes/no): ").lower()
        
        if response != 'yes':
            print("❌ Cleanup cancelled")
            return False
        
        deleted = self.clean_by_category([category])
        print(f"✅ Cleaned {category}: {deleted} keys deleted")
        return True

def main():
    print("🧹 Redis Database Cleaner")
    print("="*50)
    
    # Check if running in Docker container
    import os
    if os.path.exists('/.dockerenv'):
        redis_host = 'redis-cache'
        print("🐳 Running in Docker container")
    else:
        redis_host = 'localhost'
        print("💻 Running on host machine")
    
    cleaner = RedisCleanup(host=redis_host)
    
    if not cleaner.client:
        print("❌ Cannot connect to Redis. Exiting.")
        sys.exit(1)
    
    if len(sys.argv) > 1:
        category = sys.argv[1]
        available_categories = [
            'pending_requests', 'processing_requests', 'completed_requests',
            'recent_completions', 'user_sessions', 'system_metrics', 'cache_data'
        ]
        
        if category == 'list':
            print(f"\nAvailable categories:")
            for cat in available_categories:
                print(f"  - {cat}")
            return
        elif category in available_categories:
            cleaner.clean_specific(category)
        else:
            print(f"❌ Invalid category: {category}")
            print(f"Available: {', '.join(available_categories)}")
            print(f"Use 'list' to see all categories")
    else:
        # Interactive mode
        cleaner.clean_all()

if __name__ == "__main__":
    main()