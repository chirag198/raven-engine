#!/usr/bin/env python3
"""
Result Formatter for Pinger Service
Formats scan results into readable tables and reports
"""

import logging
from typing import Dict, Any, List
from tabulate import tabulate
from colorama import Fore, Back, Style, init

# Initialize colorama
init(autoreset=True)

logger = logging.getLogger(__name__)

class ResultFormatter:
    def __init__(self):
        self.severity_colors = {
            'critical': Fore.RED + Style.BRIGHT,
            'high': Fore.RED,
            'medium': Fore.YELLOW,
            'low': Fore.CYAN,
            'info': Fore.BLUE
        }
        self.status_colors = {
            'completed': Fore.GREEN,
            'error': Fore.RED,
            'timeout': Fore.YELLOW,
            'processing': Fore.CYAN
        }
    
    def format_scan_results(self, request: Dict[str, Any], results: Dict[str, Any]) -> str:
        """Format complete scan results"""
        output = []
        
        # Header
        output.append(self._format_header(request, results))
        
        # Summary
        output.append(self._format_summary(results))
        
        # Vulnerabilities table
        if results.get('vulnerabilities'):
            output.append(self._format_vulnerabilities_table(results['vulnerabilities']))
        
        # Scanner-specific results
        if results.get('scanner_results'):
            output.append(self._format_scanner_results(results['scanner_results']))
        
        return '\n'.join(output)
    
    def _format_header(self, request: Dict[str, Any], results: Dict[str, Any]) -> str:
        """Format scan header"""
        status = results.get('status', 'unknown')
        color = self.status_colors.get(status, Fore.WHITE)
        
        header_data = [
            ['Scan ID', request.get('id', 'N/A')],
            ['Target', request.get('target', 'N/A')],
            ['Scan Type', request.get('scanType', 'N/A')],
            ['Status', f"{color}{status.upper()}{Style.RESET_ALL}"],
            ['Completed At', request.get('completed_at', 'N/A')],
            ['Processing Time', f"{request.get('processing_time_seconds', 0):.2f}s"]
        ]
        
        return f"\n{'='*80}\n🔍 SCAN RESULTS\n{'='*80}\n" + \
               tabulate(header_data, headers=['Field', 'Value'], tablefmt='grid')
    
    def _format_summary(self, results: Dict[str, Any]) -> str:
        """Format vulnerability summary"""
        summary = results.get('summary', {})
        
        if not summary:
            return "\n📊 SUMMARY: No summary data available"
        
        summary_data = []
        total_vulns = summary.get('total', 0)
        
        for severity in ['critical', 'high', 'medium', 'low', 'info']:
            count = summary.get(severity, 0)
            color = self.severity_colors.get(severity, Fore.WHITE)
            summary_data.append([
                f"{color}{severity.upper()}{Style.RESET_ALL}",
                f"{color}{count}{Style.RESET_ALL}"
            ])
        
        summary_data.append([
            f"{Style.BRIGHT}TOTAL{Style.RESET_ALL}",
            f"{Style.BRIGHT}{total_vulns}{Style.RESET_ALL}"
        ])
        
        return f"\n📊 VULNERABILITY SUMMARY\n" + \
               tabulate(summary_data, headers=['Severity', 'Count'], tablefmt='grid')
    
    def _format_vulnerabilities_table(self, vulnerabilities: List[Dict[str, Any]]) -> str:
        """Format vulnerabilities as a table"""
        if not vulnerabilities:
            return "\n✅ No vulnerabilities found"
        
        vuln_data = []
        for i, vuln in enumerate(vulnerabilities, 1):
            severity = vuln.get('severity', 'unknown')
            color = self.severity_colors.get(severity, Fore.WHITE)
            
            vuln_data.append([
                i,
                f"{color}{severity.upper()}{Style.RESET_ALL}",
                vuln.get('title', 'N/A')[:50] + ('...' if len(vuln.get('title', '')) > 50 else ''),
                vuln.get('location', 'N/A')[:30] + ('...' if len(vuln.get('location', '')) > 30 else ''),
                vuln.get('description', 'N/A')[:40] + ('...' if len(vuln.get('description', '')) > 40 else '')
            ])
        
        return f"\n🚨 VULNERABILITIES ({len(vulnerabilities)} found)\n" + \
               tabulate(vuln_data, 
                       headers=['#', 'Severity', 'Title', 'Location', 'Description'], 
                       tablefmt='grid')
    
    def _format_scanner_results(self, scanner_results: Dict[str, Any]) -> str:
        """Format scanner-specific results"""
        output = ["\n🔧 SCANNER DETAILS"]
        
        for scanner_name, scanner_data in scanner_results.items():
            if isinstance(scanner_data, dict):
                vuln_count = len(scanner_data.get('vulnerabilities', []))
                status = scanner_data.get('status', 'unknown')
                
                scanner_info = [
                    ['Scanner', scanner_name.upper()],
                    ['Status', status],
                    ['Vulnerabilities Found', vuln_count]
                ]
                
                if scanner_data.get('error'):
                    scanner_info.append(['Error', scanner_data['error']])
                
                output.append(
                    tabulate(scanner_info, headers=['Field', 'Value'], tablefmt='simple')
                )
            else:
                # Handle raw string output (like nmap results)
                output.append(f"\n{scanner_name.upper()} Output:")
                output.append("-" * 40)
                output.append(str(scanner_data)[:500] + ('...' if len(str(scanner_data)) > 500 else ''))
        
        return '\n'.join(output)
    
    def format_monitoring_status(self, redis_stats: Dict[str, Any], scanner_stats: Dict[str, Any]) -> str:
        """Format monitoring status"""
        # Redis status
        redis_status = "🟢 CONNECTED" if redis_stats.get('status') == 'connected' else "🔴 DISCONNECTED"
        
        # Scanner status
        go_status = "🟢" if scanner_stats.get('go_middleware', {}).get('available') else "🔴"
        python_status = "🟢" if scanner_stats.get('python_backend', {}).get('available') else "🔴"
        
        status_data = [
            ['Redis Cache', redis_status],
            ['Go Middleware', f"{go_status} {'Available' if go_status == '🟢' else 'Unavailable'}"],
            ['Python Backend', f"{python_status} {'Available' if python_status == '🟢' else 'Unavailable'}"],
            ['Pending Requests', redis_stats.get('pending_requests', 0)],
            ['Processing Requests', redis_stats.get('processing_requests', 0)],
            ['Completed Requests', redis_stats.get('completed_requests', 0)],
            ['Memory Usage', redis_stats.get('memory_used', 'N/A')]
        ]
        
        return f"📊 SYSTEM STATUS - {Style.BRIGHT}{Fore.CYAN}BlackFlag Scanner{Style.RESET_ALL}\n" + \
               tabulate(status_data, headers=['Component', 'Status'], tablefmt='simple')