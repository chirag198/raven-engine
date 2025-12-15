#!/usr/bin/env python3
"""
Result Formatter for Pinger Service
Formats scan results into readable tables and reports
"""

import logging
from typing import Dict, Any, List
from tabulate import tabulate
from colorama import Fore, Style, init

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
            'processing': Fore.CYAN,
            'failed': Fore.RED,
            'queued': Fore.BLUE
        }

    def format_scan_results(self, request: Dict[str, Any], results: Dict[str, Any]) -> str:
        """Format complete scan results (without redundant summary)"""
        output = []

        # Header with basic info
        output.append(self._format_header(request, results))

        # Vulnerability summary (counts only)
        vulns = results.get('vulnerabilities', [])
        if vulns:
            output.append(self._format_vulnerability_summary(vulns))
            output.append(self._format_vulnerabilities_table(vulns))

        return '\n'.join(output)

    def _format_header(self, request: Dict[str, Any], results: Dict[str, Any]) -> str:
        """Format scan header"""
        status = results.get('status', 'unknown')
        color = self.status_colors.get(status, Fore.WHITE)

        processing_time = request.get('processing_time_seconds', 0)
        if isinstance(processing_time, (int, float)):
            time_str = f"{processing_time:.2f}s"
        else:
            time_str = "N/A"

        header_data = [
            ['Scan ID', request.get('id', 'N/A')],
            ['Target', request.get('target', 'N/A')],
            ['Scan Type', request.get('scanType', 'N/A')],
            ['Status', f"{color}{status.upper()}{Style.RESET_ALL}"],
            ['Completed At', request.get('completed_at', 'N/A')],
            ['Processing Time', time_str]
        ]

        return f"\n{'='*80}\n🔍 SCAN RESULTS\n{'='*80}\n" + \
               tabulate(header_data, headers=['Field', 'Value'], tablefmt='grid')

    def _format_vulnerability_summary(self, vulnerabilities: List[Dict[str, Any]]) -> str:
        """Format a brief vulnerability count summary"""
        counts = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0, 'info': 0}
        
        for vuln in vulnerabilities:
            severity = vuln.get('severity', 'info').lower()
            if severity in counts:
                counts[severity] += 1
            else:
                counts['info'] += 1

        summary_parts = []
        for severity, count in counts.items():
            if count > 0:
                color = self.severity_colors.get(severity, Fore.WHITE)
                summary_parts.append(f"{color}{severity.upper()}: {count}{Style.RESET_ALL}")

        total = len(vulnerabilities)
        
        if summary_parts:
            return f"\n📊 VULNERABILITIES FOUND: {total} ({', '.join(summary_parts)})"
        else:
            return f"\n✅ NO VULNERABILITIES FOUND"

    def _format_vulnerabilities_table(self, vulnerabilities: List[Dict[str, Any]]) -> str:
        """Format vulnerabilities as a compact table"""
        if not vulnerabilities:
            return ""

        vuln_data = []
        for i, vuln in enumerate(vulnerabilities[:20], 1):  # Limit to 20 for display
            severity = vuln.get('severity', 'unknown')
            color = self.severity_colors.get(severity.lower(), Fore.WHITE)

            title = vuln.get('title', 'N/A')
            if len(title) > 45:
                title = title[:42] + '...'
            
            location = vuln.get('location', 'N/A')
            if len(location) > 35:
                location = location[:32] + '...'

            vuln_data.append([
                i,
                f"{color}{severity.upper()}{Style.RESET_ALL}",
                title,
                location
            ])

        table = tabulate(
            vuln_data,
            headers=['#', 'Severity', 'Title', 'Location'],
            tablefmt='simple'
        )
        
        result = f"\n{table}"
        
        if len(vulnerabilities) > 20:
            result += f"\n... and {len(vulnerabilities) - 20} more vulnerabilities"
        
        return result

    def format_monitoring_status(self, redis_stats: Dict[str, Any], scanner_stats: Dict[str, Any]) -> str:
        """Format monitoring status display"""
        redis_status = "🟢 CONNECTED" if redis_stats.get('status') == 'connected' else "🔴 DISCONNECTED"

        go_status = "🟢" if scanner_stats.get('go_middleware', {}).get('available') else "🔴"
        python_status = "🟢" if scanner_stats.get('python_backend', {}).get('available') else "🔴"

        status_data = [
            ['Redis Cache', redis_status],
            ['Go Middleware', f"{go_status} {'Available' if go_status == '🟢' else 'Unavailable'}"],
            ['Python Backend', f"{python_status} {'Available' if python_status == '🟢' else 'Unavailable'}"],
            ['Queued Requests', redis_stats.get('queued_requests', 0)],
            ['Processing', redis_stats.get('processing_requests', 0)],
            ['Completed', redis_stats.get('completed_requests', 0)],
            ['Failed', redis_stats.get('failed_requests', 0)],
            ['Memory Usage', redis_stats.get('memory_used', 'N/A')]
        ]

        return f"📊 SYSTEM STATUS\n" + \
               tabulate(status_data, headers=['Component', 'Status'], tablefmt='simple')

    def format_failed_request(self, request: Dict[str, Any]) -> str:
        """Format a failed request for display"""
        error_type = request.get('error_type', 'unknown')
        error = request.get('error', 'Unknown error')
        
        color = Fore.RED
        
        return f"""
{color}{'='*60}
❌ SCAN FAILED
{'='*60}{Style.RESET_ALL}
Scan ID: {request.get('id', 'N/A')}
Target: {request.get('target', 'N/A')}
Scan Type: {request.get('scanType', 'N/A')}
Error Type: {error_type}
Error: {error}
Failed At: {request.get('failed_at', 'N/A')}
"""