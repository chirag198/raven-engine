"""
Result Aggregator

This module aggregates results from different analysis orchestrators and provides
unified reporting, risk scoring, and data correlation.
"""

import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from enum import Enum
from pydantic import BaseModel, Field
import json
from .main_orchestrator import AnalysisType, OrchestrationWorkflow


class RiskLevel(Enum):
    """Risk levels for vulnerability assessment."""
    CRITICAL = "critical"
    HIGH = "high" 
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AggregationScope(Enum):
    """Scope of result aggregation."""
    SINGLE_TARGET = "single_target"
    MULTIPLE_TARGETS = "multiple_targets"
    CAMPAIGN = "campaign"
    ORGANIZATION = "organization"


class VulnerabilityFinding(BaseModel):
    """Standardized vulnerability finding across all analysis types."""
    id: str
    source_analysis: AnalysisType
    vulnerability_type: str
    severity: RiskLevel
    title: str
    description: str
    target: str
    location: str  # port/URL/file path
    cve_id: Optional[str] = None
    cwe_id: Optional[str] = None
    cvss_score: Optional[float] = None
    confidence: float = 1.0
    remediation: Optional[str] = None
    references: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    discovered_at: datetime = Field(default_factory=datetime.now)

    class Config:
        arbitrary_types_allowed = True


class AggregatedReport(BaseModel):
    """Aggregated security analysis report."""
    id: str
    scope: AggregationScope
    targets: List[str]
    analysis_types: List[AnalysisType]
    findings: List[VulnerabilityFinding]
    risk_summary: Dict[str, int]
    executive_summary: str
    recommendations: List[str]
    created_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        arbitrary_types_allowed = True


class ResultAggregator:
    """
    Aggregates and correlates results from different analysis orchestrators.
    
    This class handles:
    - Result normalization across different analysis types
    - Vulnerability correlation and deduplication
    - Risk scoring and prioritization
    - Report generation and formatting
    - Trend analysis and metrics
    """
    
    def __init__(self):
        """Initialize the Result Aggregator."""
        self.logger = logging.getLogger(__name__)
        
        # Storage for aggregated results
        self.reports: Dict[str, AggregatedReport] = {}
        self.findings_cache: Dict[str, List[VulnerabilityFinding]] = {}
        
        # Configuration
        self.deduplication_enabled = True
        self.correlation_enabled = True
        self.risk_scoring_weights = {
            AnalysisType.SYSTEM_ANALYSIS: 1.0,
            AnalysisType.CODE_ANALYSIS: 0.8,
            AnalysisType.WEB_ANALYSIS: 0.9
        }
    
    async def aggregate_workflow_results(self, workflow: OrchestrationWorkflow) -> AggregatedReport:
        """
        Aggregate results from a completed workflow.
        
        Args:
            workflow: Completed orchestration workflow
            
        Returns:
            AggregatedReport with aggregated findings and analysis
        """
        self.logger.info(f"Aggregating results for workflow: {workflow.name}")
        
        # Extract findings from all tasks
        all_findings = []
        for task in workflow.tasks:
            if task.result and task.status.value == "completed":
                findings = await self._extract_findings_from_task(task)
                all_findings.extend(findings)
        
        # Deduplicate and correlate findings
        if self.deduplication_enabled:
            all_findings = self._deduplicate_findings(all_findings)
        
        if self.correlation_enabled:
            all_findings = self._correlate_findings(all_findings)
        
        # Generate risk summary
        risk_summary = self._calculate_risk_summary(all_findings)
        
        # Generate executive summary and recommendations
        executive_summary = self._generate_executive_summary(workflow, all_findings, risk_summary)
        recommendations = self._generate_recommendations(all_findings)
        
        # Create aggregated report
        report = AggregatedReport(
            id=f"report_{workflow.id}",
            scope=AggregationScope.SINGLE_TARGET,
            targets=[workflow.target],
            analysis_types=workflow.analysis_types,
            findings=all_findings,
            risk_summary=risk_summary,
            executive_summary=executive_summary,
            recommendations=recommendations,
            metadata={
                'workflow_id': workflow.id,
                'workflow_name': workflow.name,
                'execution_time': (workflow.completed_at - workflow.started_at).total_seconds() if workflow.completed_at and workflow.started_at else 0,
                'analysis_count': len(workflow.tasks)
            }
        )
        
        self.reports[report.id] = report
        self.logger.info(f"Generated aggregated report {report.id} with {len(all_findings)} findings")
        
        return report
    
    async def _extract_findings_from_task(self, task) -> List[VulnerabilityFinding]:
        """Extract standardized findings from a task result."""
        findings = []
        
        if not task.result:
            return findings
        
        if task.analysis_type.value == "system_analysis":
            findings.extend(self._extract_system_findings(task))
        elif task.analysis_type.value == "code_analysis":
            findings.extend(self._extract_code_findings(task))
        elif task.analysis_type.value == "web_analysis":
            findings.extend(self._extract_web_findings(task))
        elif task.analysis_type.value == "comprehensive":
            # Handle comprehensive analysis results
            if 'system_analysis' in task.result:
                findings.extend(self._extract_system_findings_from_dict(task.result['system_analysis'], task.target))
            if 'code_analysis' in task.result:
                findings.extend(self._extract_code_findings_from_dict(task.result['code_analysis'], task.target))
            if 'web_analysis' in task.result:
                findings.extend(self._extract_web_findings_from_dict(task.result['web_analysis'], task.target))
        
        return findings
    
    def _extract_system_findings(self, task) -> List[VulnerabilityFinding]:
        """Extract findings from system analysis results."""
        findings = []
        task_findings = task.result.get('findings', [])
        
        for finding in task_findings:
            if isinstance(finding, dict) and finding.get('cve_id', 'N/A') != 'N/A':
                vulnerability = VulnerabilityFinding(
                    id=f"sys_{task.id}_{finding.get('port')}_{finding.get('cve_id')}",
                    source_analysis=AnalysisType.SYSTEM_ANALYSIS,
                    vulnerability_type="Network Vulnerability",
                    severity=self._map_severity(finding.get('severity', 'Medium')),
                    title=f"CVE {finding.get('cve_id')} on port {finding.get('port')}",
                    description=finding.get('description', 'Network vulnerability detected'),
                    target=task.target,
                    location=f"Port {finding.get('port')} ({finding.get('service', 'unknown')})",
                    cve_id=finding.get('cve_id'),
                    cwe_id=finding.get('cwe_id'),
                    cvss_score=self._parse_cvss_score(finding.get('score')),
                    confidence=0.9,  # High confidence for CVE-based findings
                    metadata={
                        'service': finding.get('service'),
                        'product': finding.get('product'),
                        'version': finding.get('version'),
                        'port_state': finding.get('state')
                    }
                )
                findings.append(vulnerability)
        
        return findings
    
    def _extract_code_findings(self, task) -> List[VulnerabilityFinding]:
        """Extract findings from code analysis results (placeholder)."""
        # Placeholder for code analysis findings extraction
        findings = []
        
        # This would be implemented when code analysis orchestrator is available
        if task.result.get('status') == 'placeholder':
            # Create a placeholder finding to show the structure
            placeholder = VulnerabilityFinding(
                id=f"code_{task.id}_placeholder",
                source_analysis=AnalysisType.CODE_ANALYSIS,
                vulnerability_type="Code Quality",
                severity=RiskLevel.INFO,
                title="Code Analysis Pending",
                description="Code analysis orchestrator not yet implemented",
                target=task.target,
                location="Source code",
                confidence=0.0,
                metadata={'status': 'placeholder'}
            )
            findings.append(placeholder)
        
        return findings
    
    def _extract_web_findings(self, task) -> List[VulnerabilityFinding]:
        """Extract findings from web analysis results (placeholder)."""
        # Placeholder for web analysis findings extraction
        findings = []
        
        # This would be implemented when web analysis orchestrator is available
        if task.result.get('status') == 'placeholder':
            # Create a placeholder finding to show the structure
            placeholder = VulnerabilityFinding(
                id=f"web_{task.id}_placeholder",
                source_analysis=AnalysisType.WEB_ANALYSIS,
                vulnerability_type="Web Security",
                severity=RiskLevel.INFO,
                title="Web Analysis Pending",
                description="Web analysis orchestrator not yet implemented",
                target=task.target,
                location="Web application",
                confidence=0.0,
                metadata={'status': 'placeholder'}
            )
            findings.append(placeholder)
        
        return findings
    
    def _extract_system_findings_from_dict(self, result_dict: Dict, target: str) -> List[VulnerabilityFinding]:
        """Extract system findings from a result dictionary."""
        findings = []
        task_findings = result_dict.get('findings', [])
        
        for finding in task_findings:
            if isinstance(finding, dict) and finding.get('cve_id', 'N/A') != 'N/A':
                vulnerability = VulnerabilityFinding(
                    id=f"sys_comp_{target}_{finding.get('port')}_{finding.get('cve_id')}",
                    source_analysis=AnalysisType.SYSTEM_ANALYSIS,
                    vulnerability_type="Network Vulnerability",
                    severity=self._map_severity(finding.get('severity', 'Medium')),
                    title=f"CVE {finding.get('cve_id')} on port {finding.get('port')}",
                    description=finding.get('description', 'Network vulnerability detected'),
                    target=target,
                    location=f"Port {finding.get('port')} ({finding.get('service', 'unknown')})",
                    cve_id=finding.get('cve_id'),
                    cwe_id=finding.get('cwe_id'),
                    cvss_score=self._parse_cvss_score(finding.get('score')),
                    confidence=0.9,
                    metadata={
                        'service': finding.get('service'),
                        'product': finding.get('product'),
                        'version': finding.get('version')
                    }
                )
                findings.append(vulnerability)
        
        return findings
    
    def _extract_code_findings_from_dict(self, result_dict: Dict, target: str) -> List[VulnerabilityFinding]:
        """Extract code findings from a result dictionary."""
        # Placeholder implementation
        return []
    
    def _extract_web_findings_from_dict(self, result_dict: Dict, target: str) -> List[VulnerabilityFinding]:
        """Extract web findings from a result dictionary."""
        # Placeholder implementation
        return []
    
    def _map_severity(self, severity_str: str) -> RiskLevel:
        """Map severity string to RiskLevel enum."""
        severity_map = {
            'critical': RiskLevel.CRITICAL,
            'high': RiskLevel.HIGH,
            'medium': RiskLevel.MEDIUM,
            'low': RiskLevel.LOW,
            'info': RiskLevel.INFO,
            'none': RiskLevel.INFO
        }
        return severity_map.get(severity_str.lower(), RiskLevel.MEDIUM)
    
    def _parse_cvss_score(self, score_str: Union[str, float, None]) -> Optional[float]:
        """Parse CVSS score from various formats."""
        if score_str is None or score_str == 'N/A':
            return None
        
        try:
            if isinstance(score_str, (int, float)):
                return float(score_str)
            
            # Handle string scores
            score_str = str(score_str).strip()
            if score_str.lower() in ['n/a', 'none', '']:
                return None
            
            return float(score_str)
        except (ValueError, TypeError):
            return None
    
    def _deduplicate_findings(self, findings: List[VulnerabilityFinding]) -> List[VulnerabilityFinding]:
        """Remove duplicate findings based on CVE, location, etc."""
        seen_signatures = set()
        deduplicated = []
        
        for finding in findings:
            # Create signature for deduplication
            signature = f"{finding.cve_id}_{finding.target}_{finding.location}"
            
            if signature not in seen_signatures:
                seen_signatures.add(signature)
                deduplicated.append(finding)
            else:
                # Update confidence if we see the same finding from multiple sources
                for existing in deduplicated:
                    if (existing.cve_id == finding.cve_id and 
                        existing.target == finding.target and 
                        existing.location == finding.location):
                        existing.confidence = min(1.0, existing.confidence + 0.1)
                        break
        
        self.logger.info(f"Deduplicated {len(findings)} findings to {len(deduplicated)}")
        return deduplicated
    
    def _correlate_findings(self, findings: List[VulnerabilityFinding]) -> List[VulnerabilityFinding]:
        """Correlate related findings to identify attack chains."""
        # Placeholder for correlation logic
        # This would implement sophisticated correlation algorithms
        
        # For now, just add correlation metadata
        for finding in findings:
            finding.metadata['correlated'] = False
            finding.metadata['correlation_group'] = None
        
        return findings
    
    def _calculate_risk_summary(self, findings: List[VulnerabilityFinding]) -> Dict[str, int]:
        """Calculate risk summary statistics."""
        summary = {
            'total': len(findings),
            'critical': 0,
            'high': 0,
            'medium': 0,
            'low': 0,
            'info': 0
        }
        
        for finding in findings:
            summary[finding.severity.value] += 1
        
        return summary
    
    def _generate_executive_summary(self, workflow: OrchestrationWorkflow, 
                                  findings: List[VulnerabilityFinding], 
                                  risk_summary: Dict[str, int]) -> str:
        """Generate executive summary of findings."""
        total_vulns = risk_summary['total']
        critical_count = risk_summary['critical']
        high_count = risk_summary['high']
        
        if total_vulns == 0:
            return f"Security analysis of {workflow.target} completed successfully with no vulnerabilities identified."
        
        risk_level = "LOW"
        if critical_count > 0:
            risk_level = "CRITICAL"
        elif high_count > 0:
            risk_level = "HIGH"
        elif risk_summary['medium'] > 0:
            risk_level = "MEDIUM"
        
        summary = f"""Security Analysis Executive Summary for {workflow.target}

Overall Risk Level: {risk_level}

A comprehensive security analysis was performed using {len(workflow.analysis_types)} analysis types. 
The assessment identified {total_vulns} total security findings."""
        
        if critical_count > 0:
            summary += f"\n\nCRITICAL: {critical_count} critical vulnerabilities require immediate attention."
        
        if high_count > 0:
            summary += f"\nHIGH: {high_count} high-severity issues should be addressed promptly."
        
        return summary
    
    def _generate_recommendations(self, findings: List[VulnerabilityFinding]) -> List[str]:
        """Generate security recommendations based on findings."""
        recommendations = []
        
        critical_findings = [f for f in findings if f.severity == RiskLevel.CRITICAL]
        high_findings = [f for f in findings if f.severity == RiskLevel.HIGH]
        
        if critical_findings:
            recommendations.append("Immediately address all critical vulnerabilities to prevent potential system compromise.")
        
        if high_findings:
            recommendations.append("Prioritize remediation of high-severity vulnerabilities within the next maintenance window.")
        
        # Analysis-specific recommendations
        system_findings = [f for f in findings if f.source_analysis == AnalysisType.SYSTEM_ANALYSIS]
        if system_findings:
            recommendations.append("Review network security configurations and apply security patches to identified services.")
        
        if not findings:
            recommendations.append("Continue regular security assessments to maintain security posture.")
        else:
            recommendations.append("Implement a vulnerability management program for ongoing security monitoring.")
            recommendations.append("Consider implementing additional security controls based on identified attack vectors.")
        
        return recommendations
    
    def export_report(self, report_id: str, format_type: str = "json") -> str:
        """Export aggregated report in specified format."""
        if report_id not in self.reports:
            raise ValueError(f"Report {report_id} not found")
        
        report = self.reports[report_id]
        
        if format_type.lower() == "json":
            return self._export_json_report(report)
        elif format_type.lower() == "html":
            return self._export_html_report(report)
        elif format_type.lower() == "csv":
            return self._export_csv_report(report)
        else:
            raise ValueError(f"Unsupported export format: {format_type}")
    
    def _export_json_report(self, report: AggregatedReport) -> str:
        """Export report as JSON."""
        # Convert dataclass to dict for JSON serialization
        report_dict = {
            'id': report.id,
            'scope': report.scope.value,
            'targets': report.targets,
            'analysis_types': [at.value for at in report.analysis_types],
            'risk_summary': report.risk_summary,
            'executive_summary': report.executive_summary,
            'recommendations': report.recommendations,
            'created_at': report.created_at.isoformat(),
            'metadata': report.metadata,
            'findings': [
                {
                    'id': f.id,
                    'source_analysis': f.source_analysis.value,
                    'vulnerability_type': f.vulnerability_type,
                    'severity': f.severity.value,
                    'title': f.title,
                    'description': f.description,
                    'target': f.target,
                    'location': f.location,
                    'cve_id': f.cve_id,
                    'cwe_id': f.cwe_id,
                    'cvss_score': f.cvss_score,
                    'confidence': f.confidence,
                    'remediation': f.remediation,
                    'references': f.references,
                    'metadata': f.metadata,
                    'discovered_at': f.discovered_at.isoformat()
                }
                for f in report.findings
            ]
        }
        
        return json.dumps(report_dict, indent=2)
    
    def _export_html_report(self, report: AggregatedReport) -> str:
        """Export report as HTML."""
        # Placeholder for HTML report generation
        return f"<html><body><h1>Security Report: {report.id}</h1><p>HTML export not yet implemented</p></body></html>"
    
    def _export_csv_report(self, report: AggregatedReport) -> str:
        """Export report as CSV."""
        # Placeholder for CSV report generation
        return "CSV export not yet implemented"
    
    def get_trend_analysis(self, target: str) -> Dict[str, Any]:
        """Get trend analysis for a specific target."""
        target_reports = [r for r in self.reports.values() if target in r.targets]
        
        if not target_reports:
            return {'error': f'No reports found for target {target}'}
        
        # Sort reports by creation date
        target_reports.sort(key=lambda r: r.created_at)
        
        trend_data = {
            'target': target,
            'report_count': len(target_reports),
            'date_range': {
                'first_scan': target_reports[0].created_at.isoformat(),
                'last_scan': target_reports[-1].created_at.isoformat()
            },
            'vulnerability_trends': [],
            'risk_progression': []
        }
        
        for report in target_reports:
            trend_data['vulnerability_trends'].append({
                'date': report.created_at.isoformat(),
                'total_vulnerabilities': report.risk_summary['total'],
                'critical': report.risk_summary['critical'],
                'high': report.risk_summary['high'],
                'medium': report.risk_summary['medium'],
                'low': report.risk_summary['low']
            })
        
        return trend_data