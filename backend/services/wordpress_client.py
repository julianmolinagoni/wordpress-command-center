#!/usr/bin/env python3
"""
WordPress Client - WordPress REST API integration
Handles communication with WordPress sites for management and monitoring
"""

import asyncio
import aiohttp
import requests
from typing import Dict, List, Optional, Any
from urllib.parse import urljoin, urlparse
import base64
import json
from datetime import datetime
import ssl

class WordPressClient:
    def __init__(self, site_url: str, username: str = None, password: str = None, api_key: str = None):
        self.site_url = site_url.rstrip('/')
        self.username = username
        self.password = password
        self.api_key = api_key
        self.session = None
        
        # WordPress REST API endpoints
        self.api_base = f"{self.site_url}/wp-json/wp/v2"
        self.custom_api = f"{self.site_url}/wp-json/wp-command/v1"
        
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            connector=aiohttp.TCPConnector(ssl=ssl.create_default_context())
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers for WordPress API"""
        headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'WordPress-Command-Center/1.0'
        }
        
        if self.api_key:
            # Custom API key authentication (from our plugin)
            headers['X-WP-Command-Key'] = self.api_key
        elif self.username and self.password:
            # Basic authentication
            credentials = base64.b64encode(f"{self.username}:{self.password}".encode()).decode()
            headers['Authorization'] = f'Basic {credentials}'
        
        return headers
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test connection to WordPress site"""
        try:
            async with self.session.get(f"{self.site_url}/wp-json/") as response:
                if response.status == 200:
                    data = await response.json()
                    return {
                        'status': 'success',
                        'site_info': {
                            'name': data.get('name', 'Unknown'),
                            'description': data.get('description', ''),
                            'url': data.get('url', self.site_url),
                            'wp_version': data.get('wp_version', 'Unknown'),
                            'api_version': data.get('api_version', 'Unknown')
                        }
                    }
                else:
                    return {
                        'status': 'error',
                        'message': f'HTTP {response.status}: {response.reason}'
                    }
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
    
    async def get_site_health(self) -> Dict[str, Any]:
        """Get comprehensive site health information"""
        try:
            # Try our custom endpoint first (requires our plugin)
            headers = self._get_auth_headers()
            
            async with self.session.get(f"{self.custom_api}/health", headers=headers) as response:
                if response.status == 200:
                    return await response.json()
            
            # Fallback to standard WordPress endpoints
            health_data = {
                'wordpress_version': await self._get_wp_version(),
                'plugins': await self._get_plugins_info(),
                'themes': await self._get_themes_info(),
                'users': await self._get_users_count(),
                'posts': await self._get_posts_count(),
                'media': await self._get_media_count(),
                'last_updated': datetime.now().isoformat()
            }
            
            return {
                'status': 'success',
                'data': health_data
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
    
    async def _get_wp_version(self) -> str:
        """Get WordPress version"""
        try:
            async with self.session.get(f"{self.site_url}/wp-json/") as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('wp_version', 'Unknown')
        except:
            pass
        return 'Unknown'
    
    async def _get_plugins_info(self) -> List[Dict]:
        """Get plugins information (requires authentication)"""
        try:
            headers = self._get_auth_headers()
            async with self.session.get(f"{self.api_base}/plugins", headers=headers) as response:
                if response.status == 200:
                    return await response.json()
        except:
            pass
        return []
    
    async def _get_themes_info(self) -> List[Dict]:
        """Get themes information (requires authentication)"""
        try:
            headers = self._get_auth_headers()
            async with self.session.get(f"{self.api_base}/themes", headers=headers) as response:
                if response.status == 200:
                    return await response.json()
        except:
            pass
        return []
    
    async def _get_users_count(self) -> int:
        """Get total users count"""
        try:
            async with self.session.get(f"{self.api_base}/users") as response:
                if response.status == 200:
                    users = await response.json()
                    return len(users)
        except:
            pass
        return 0
    
    async def _get_posts_count(self) -> int:
        """Get total posts count"""
        try:
            async with self.session.get(f"{self.api_base}/posts?per_page=1") as response:
                if response.status == 200:
                    # WordPress returns total count in headers
                    total = response.headers.get('X-WP-Total', '0')
                    return int(total)
        except:
            pass
        return 0
    
    async def _get_media_count(self) -> int:
        """Get total media count"""
        try:
            async with self.session.get(f"{self.api_base}/media?per_page=1") as response:
                if response.status == 200:
                    total = response.headers.get('X-WP-Total', '0')
                    return int(total)
        except:
            pass
        return 0
    
    async def get_security_info(self) -> Dict[str, Any]:
        """Get security-related information"""
        try:
            # Try custom security endpoint
            headers = self._get_auth_headers()
            
            async with self.session.get(f"{self.custom_api}/security", headers=headers) as response:
                if response.status == 200:
                    return await response.json()
            
            # Fallback security checks
            security_data = {
                'ssl_enabled': self.site_url.startswith('https://'),
                'wp_version_hidden': await self._check_wp_version_hidden(),
                'admin_user_exists': await self._check_admin_user(),
                'file_permissions': await self._check_file_permissions(),
                'last_scan': datetime.now().isoformat()
            }
            
            return {
                'status': 'success',
                'data': security_data
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
    
    async def _check_wp_version_hidden(self) -> bool:
        """Check if WordPress version is hidden from public view"""
        try:
            async with self.session.get(self.site_url) as response:
                if response.status == 200:
                    content = await response.text()
                    # Look for WordPress version in meta tags
                    return 'wp-version' not in content.lower()
        except:
            pass
        return False
    
    async def _check_admin_user(self) -> bool:
        """Check if default 'admin' user exists"""
        try:
            async with self.session.get(f"{self.api_base}/users?search=admin") as response:
                if response.status == 200:
                    users = await response.json()
                    return len(users) > 0
        except:
            pass
        return False
    
    async def _check_file_permissions(self) -> Dict[str, Any]:
        """Check critical file permissions (requires custom endpoint)"""
        try:
            headers = self._get_auth_headers()
            async with self.session.get(f"{self.custom_api}/file-permissions", headers=headers) as response:
                if response.status == 200:
                    return await response.json()
        except:
            pass
        
        return {
            'wp_config': 'unknown',
            'htaccess': 'unknown',
            'uploads': 'unknown'
        }
    
    async def update_plugins(self, plugin_slugs: List[str] = None) -> Dict[str, Any]:
        """Update WordPress plugins"""
        try:
            headers = self._get_auth_headers()
            
            # If no specific plugins, update all
            if not plugin_slugs:
                endpoint = f"{self.custom_api}/plugins/update-all"
            else:
                endpoint = f"{self.custom_api}/plugins/update"
            
            data = {'plugins': plugin_slugs} if plugin_slugs else {}
            
            async with self.session.post(endpoint, headers=headers, json=data) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    return {
                        'status': 'error',
                        'message': f'Update failed: HTTP {response.status}'
                    }
                    
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
    
    async def create_backup(self) -> Dict[str, Any]:
        """Create site backup"""
        try:
            headers = self._get_auth_headers()
            
            async with self.session.post(f"{self.custom_api}/backup", headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    return {
                        'status': 'error',
                        'message': f'Backup failed: HTTP {response.status}'
                    }
                    
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get site performance metrics"""
        try:
            # Measure response time
            start_time = asyncio.get_event_loop().time()
            
            async with self.session.get(self.site_url) as response:
                end_time = asyncio.get_event_loop().time()
                response_time = (end_time - start_time) * 1000  # Convert to milliseconds
                
                if response.status == 200:
                    content = await response.text()
                    
                    return {
                        'status': 'success',
                        'data': {
                            'response_time_ms': round(response_time, 2),
                            'status_code': response.status,
                            'content_size_kb': round(len(content) / 1024, 2),
                            'timestamp': datetime.now().isoformat()
                        }
                    }
                else:
                    return {
                        'status': 'error',
                        'message': f'Site returned HTTP {response.status}'
                    }
                    
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

# Utility functions for batch operations
async def batch_site_health_check(sites: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """Check health of multiple sites concurrently"""
    results = []
    
    async def check_single_site(site_config):
        async with WordPressClient(
            site_config['url'],
            site_config.get('username'),
            site_config.get('password'),
            site_config.get('api_key')
        ) as client:
            health = await client.get_site_health()
            return {
                'site_id': site_config.get('id'),
                'url': site_config['url'],
                'health': health
            }
    
    # Run health checks concurrently
    tasks = [check_single_site(site) for site in sites]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Handle exceptions
    processed_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            processed_results.append({
                'site_id': sites[i].get('id'),
                'url': sites[i]['url'],
                'health': {
                    'status': 'error',
                    'message': str(result)
                }
            })
        else:
            processed_results.append(result)
    
    return processed_results