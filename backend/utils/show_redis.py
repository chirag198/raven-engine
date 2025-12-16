#!/usr/bin/env python3
"""
Redis Data Viewer
Shows all Redis data in exact format as currently stored
"""

import redis
import json
import sys
from datetime import datetime
from typing import Dict, List, Any
from tabulate import tabulate

class RedisViewer:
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
    
    def get_redis_info(self):
        """Get Redis server information"""
        if not self.client:
            return {}
        
        try:
            info = self.client.info()
            return {
                'redis_version': info.get('redis_version', 'Unknown'),
                'used_memory_human': info.get('used_memory_human', 'N/A'),
                'connected_clients': info.get('connected_clients', 0),
                'total_commands_processed': info.get('total_commands_processed', 0),
                'keyspace': info.get('db0', {})
            }
        except:
            return {}
    
    def show_header(self):
        """Show header with Redis info"""
        print("📊 REDIS DATABASE VIEWER")
        print("="*80)
        print(f"🕐 Current Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        redis_info = self.get_redis_info()
        if redis_info:
            print(f"🔧 Redis Version: {redis_info.get('redis_version', 'N/A')}")
            print(f"💾 Memory Usage: {redis_info.get('used_memory_human', 'N/A')}")
            print(f"👥 Connected Clients: {redis_info.get('connected_clients', 0)}")
            
            keyspace = redis_info.get('keyspace', {})
            if keyspace:
                print(f"🔑 Total Keys: {keyspace.get('keys', 0)}")
                print(f"⏰ Keys with TTL: {keyspace.get('expires', 0)}")
        
        print("="*80)
    
    def get_all_keys_by_pattern(self) -> Dict[str, List[str]]:
        """Get all keys organized by pattern"""
        if not self.client:
            return {}
        
        patterns = {
            'Pending Requests': 'request:pending:*',
            'Processing Requests': 'request:processing:*', 
            'Completed Requests': 'request:completed:*',
            'Recent Completions': 'completions:recent',
            'User Sessions': 'session:*',
            'System Metrics': 'metrics:*',
            'Cache Data': 'cache:*',
            'Other Keys': '*'
        }
        
        categorized_keys = {}
        all_found_keys = set()
        
        for category, pattern in patterns.items():
            keys = self.client.keys(pattern)
            if category == 'Other Keys':
                # For "Other Keys", exclude already categorized keys
                keys = [k for k in keys if k not in all_found_keys]
            else:
                all_found_keys.update(keys)
            
            categorized_keys[category] = sorted(keys)
        
        return categorized_keys
    
    def format_json_value(self, value: str, max_length: int = 100) -> str:
        """Format JSON value for display"""
        try:
            parsed = json.loads(value)
            formatted = json.dumps(parsed, indent=2)
            if len(formatted) > max_length:
                return formatted[:max_length] + "...\n}"
            return formatted
        except:
            if len(value) > max_length:
                return value[:max_length] + "..."
            return value
    
    def show_key_details(self, key: str):
        """Show detailed information about a specific key"""
        if not self.client:
            return
        
        try:
            # Get key type and TTL
            key_type = self.client.type(key)
            ttl = self.client.ttl(key)
            
            print(f"\n🔑 KEY: {key}")
            print("-" * 60)
            print(f"Type: {key_type}")
            
            if ttl == -1:
                ttl_str = "No expiration"
            elif ttl == -2:
                ttl_str = "Key doesn't exist"
            else:
                ttl_str = f"{ttl} seconds"
            print(f"TTL: {ttl_str}")
            
            # Get value based on type
            if key_type == 'string':
                value = self.client.get(key)
                print(f"Value:\n{self.format_json_value(value)}")
            
            elif key_type == 'list':
                length = self.client.llen(key)
                print(f"List Length: {length}")
                
                # Show first few items
                items = self.client.lrange(key, 0, 4)  # First 5 items
                for i, item in enumerate(items):
                    print(f"  [{i}]: {self.format_json_value(item, 50)}")
                
                if length > 5:
                    print(f"  ... and {length - 5} more items")
            
            elif key_type == 'hash':
                hash_data = self.client.hgetall(key)
                print("Hash Fields:")
                for field, value in hash_data.items():
                    print(f"  {field}: {self.format_json_value(value, 50)}")
            
            elif key_type == 'set':
                members = self.client.smembers(key)
                print(f"Set Members ({len(members)}):")
                for member in list(members)[:5]:
                    print(f"  - {member}")
                if len(members) > 5:
                    print(f"  ... and {len(members) - 5} more")
            
        except Exception as e:
            print(f"❌ Error reading key {key}: {e}")
    
    def show_category_summary(self):
        """Show summary of all categories"""
        categorized_keys = self.get_all_keys_by_pattern()
        
        summary_data = []
        total_keys = 0
        
        for category, keys in categorized_keys.items():
            count = len(keys)
            total_keys += count
            
            if count == 0:
                status = "📪 Empty"
            elif count < 5:
                status = f"📋 {count} keys"
            else:
                status = f"📊 {count} keys"
            
            # Get sample key for preview
            sample = keys[0] if keys else "None"
            summary_data.append([category, status, sample])
        
        print(f"\n📋 CATEGORY SUMMARY (Total: {total_keys} keys)")
        print(tabulate(summary_data, headers=['Category', 'Status', 'Sample Key'], tablefmt='grid'))
        
        return categorized_keys
    
    def show_all_data(self, detailed: bool = False):
        """Show all Redis data"""
        self.show_header()
        
        categorized_keys = self.show_category_summary()
        
        if detailed:
            print(f"\n📄 DETAILED KEY DATA")
            print("="*80)
            
            for category, keys in categorized_keys.items():
                if not keys:
                    continue
                
                print(f"\n📁 {category.upper()}")
                print("="*60)
                
                for key in keys:
                    self.show_key_details(key)
                    
                    # Add separator between keys
                    if key != keys[-1]:  # Not the last key
                        print("\n" + "-"*40)
        else:
            print(f"\n💡 Use --detailed flag to see full key contents")
    
    def search_keys(self, pattern: str):
        """Search for keys matching pattern"""
        if not self.client:
            return
        
        keys = self.client.keys(pattern)
        print(f"\n🔍 SEARCH RESULTS for pattern: {pattern}")
        print("="*60)
        
        if not keys:
            print("📪 No keys found")
            return
        
        print(f"Found {len(keys)} keys:")
        for key in sorted(keys):
            print(f"🔑 {key}")
        
        # Show details of first few keys
        if keys:
            print(f"\n📄 SAMPLE KEY DETAILS:")
            for key in sorted(keys)[:3]:
                self.show_key_details(key)

def main():
    print("📊 Redis Database Viewer")
    
    # Check if running in Docker container
    import os
    if os.path.exists('/.dockerenv'):
        redis_host = 'redis-cache'
        print("🐳 Running in Docker container")
    else:
        redis_host = 'localhost'
        print("💻 Running on host machine")
    
    viewer = RedisViewer(host=redis_host)
    
    if not viewer.client:
        print("❌ Cannot connect to Redis. Exiting.")
        sys.exit(1)
    
    # Parse command line arguments
    detailed = '--detailed' in sys.argv or '-d' in sys.argv
    
    # Check for search pattern
    search_pattern = None
    for i, arg in enumerate(sys.argv):
        if arg == '--search' or arg == '-s':
            if i + 1 < len(sys.argv):
                search_pattern = sys.argv[i + 1]
    
    if search_pattern:
        viewer.search_keys(search_pattern)
    else:
        viewer.show_all_data(detailed=detailed)

if __name__ == "__main__":
    main()