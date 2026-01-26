#!/usr/bin/env python3
"""
Utility functions for CodeQL scanner
"""

import re
import logging
import requests
from urllib.parse import urlparse
from typing import Dict, Optional

def setup_logging():
    """Setup logging configuration"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

def validate_github_url(url: str) -> bool:
    """Validate GitHub repository URL"""
    if not url:
        return False
    
    # GitHub URL pattern
    github_pattern = r'^https://github\.com/[\w.-]+/[\w.-]+/?$'
    
    return bool(re.match(github_pattern, url))

def get_repo_info(repo_url: str) -> Optional[Dict]:
    """Extract repository information from GitHub URL"""
    try:
        # Parse URL to extract owner and repo name
        match = re.match(r'https://github\.com/([^/]+)/([^/]+)/?', repo_url)
        if not match:
            return None
        
        owner, repo = match.groups()
        
        # Try to get repo info from GitHub API (optional)
        try:
            api_url = f'https://api.github.com/repos/{owner}/{repo}'
            response = requests.get(api_url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    'owner': owner,
                    'name': repo,
                    'full_name': data.get('full_name'),
                    'description': data.get('description'),
                    'language': data.get('language'),
                    'stars': data.get('stargazers_count', 0),
                    'size': data.get('size', 0),
                    'is_private': data.get('private', False)
                }
        except:
            pass  # API call failed, return basic info
        
        # Return basic info if API call fails
        return {
            'owner': owner,
            'name': repo,
            'full_name': f'{owner}/{repo}'
        }
        
    except Exception as e:
        logging.error(f"Repository info extraction failed: {e}")
        return None

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"

def truncate_string(text: str, max_length: int = 100) -> str:
    """Truncate string to maximum length"""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."