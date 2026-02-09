"""
Main Application Logic Orchestrator

This is the central coordinator that manages the entire security analysis workflow.
It coordinates between Code Analysis, Web Analysis, and System Analysis orchestrators,
and manages the overall analysis pipeline.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from enum import Enum
from pydantic import BaseModel, Field
import uuid

# Import vulnerability scanner from local module
from .vulnerability_scanner.app import VulnerabilityManager


class AnalysisType(Enum):
    """Types of security analysis available."""
    CODE_ANALYSIS = "code_analysis"
    WEB_ANALYSIS = "web_analysis" 
    SYSTEM_ANALYSIS = "system_analysis"
    COMPREHENSIVE = "comprehensive"


class AnalysisStatus(Enum):
    """Status of analysis execution."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AnalysisTask(BaseModel):
    """Represents a single analysis task."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    analysis_type: AnalysisType = AnalysisType.SYSTEM_ANALYSIS
    target: str = ""
    parameters: Dict[str, Any] = Field(default_factory=dict)
    status: AnalysisStatus = AnalysisStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    progress: float = 0.0

    class Config:
        arbitrary_types_allowed = True


class OrchestrationWorkflow(BaseModel):
    """Defines the workflow for coordinated analysis."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    target: str = ""
    analysis_types: List[AnalysisType] = Field(default_factory=list)
    tasks: List[AnalysisTask] = Field(default_factory=list)
    status: AnalysisStatus = AnalysisStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    aggregated_result: Optional[Dict[str, Any]] = None

    class Config:
        arbitrary_types_allowed = True


class ApplicationLogicOrchestrator:
    """
    Main orchestrator that coordinates all security analysis activities.
    
    This class manages the workflow between different analysis orchestrators:
    - Code Analysis Orchestrator (static code analysis)
    - Web Analysis Orchestrator (web app security testing)  
    - System Analysis Orchestrator (network/infrastructure scanning)
    """
    
    def __init__(self):
        """Initialize the Application Logic Orchestrator."""
        self.logger = logging.getLogger(__name__)
        
        # Storage for workflows and tasks
        self.workflows: Dict[str, OrchestrationWorkflow] = {}
        self.active_tasks: Dict[str, AnalysisTask] = {}
        
        # Initialize orchestrator components
        self.system_analyzer = VulnerabilityManager()  # System analysis using vulnerability scanner
        self.code_analyzer = None  # Placeholder for Code Analysis Orchestrator
        self.web_analyzer = None   # Placeholder for Web Analysis Orchestrator
        
        # Result aggregation
        self.aggregated_results: Dict[str, Dict[str, Any]] = {}
        
        self.logger.info("Application Logic Orchestrator initialized")
    
    async def create_workflow(self, 
                             target: str, 
                             analysis_types: List[AnalysisType],
                             workflow_name: Optional[str] = None) -> OrchestrationWorkflow:
        """
        Create a new orchestrated analysis workflow.
        
        Args:
            target: Target to analyze (URL, IP, codebase path, etc.)
            analysis_types: List of analysis types to perform
            workflow_name: Optional name for the workflow
            
        Returns:
            OrchestrationWorkflow object
        """
        workflow_name = workflow_name or f"Analysis of {target}"
        
        workflow = OrchestrationWorkflow(
            name=workflow_name,
            target=target,
            analysis_types=analysis_types
        )
        
        # Create individual tasks for each analysis type
        for analysis_type in analysis_types:
            task = AnalysisTask(
                analysis_type=analysis_type,
                target=target,
                parameters=self._get_default_parameters(analysis_type)
            )
            workflow.tasks.append(task)
            self.active_tasks[task.id] = task
        
        self.workflows[workflow.id] = workflow
        self.logger.info(f"Created workflow {workflow.id} for target {target}")
        
        return workflow
    
    async def execute_workflow(self, workflow_id: str) -> OrchestrationWorkflow:
        """
        Execute a complete analysis workflow.
        
        Args:
            workflow_id: ID of the workflow to execute
            
        Returns:
            Updated workflow with results
        """
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow = self.workflows[workflow_id]
        workflow.status = AnalysisStatus.RUNNING
        workflow.started_at = datetime.now()
        
        self.logger.info(f"Starting workflow execution: {workflow.name}")
        
        try:
            # Execute tasks based on analysis types
            for task in workflow.tasks:
                await self._execute_task(task)
            
            # Aggregate results from all tasks
            workflow.aggregated_result = await self._aggregate_workflow_results(workflow)
            
            workflow.status = AnalysisStatus.COMPLETED
            workflow.completed_at = datetime.now()
            
            self.logger.info(f"Workflow {workflow_id} completed successfully")
            
        except Exception as e:
            workflow.status = AnalysisStatus.FAILED
            workflow.completed_at = datetime.now()
            self.logger.error(f"Workflow {workflow_id} failed: {str(e)}")
            raise
        
        return workflow
    
    async def _execute_task(self, task: AnalysisTask) -> None:
        """
        Execute a single analysis task.
        
        Args:
            task: AnalysisTask to execute
        """
        task.status = AnalysisStatus.RUNNING
        task.started_at = datetime.now()
        
        try:
            self.logger.info(f"Executing {task.analysis_type.value} for {task.target}")
            
            if task.analysis_type == AnalysisType.SYSTEM_ANALYSIS:
                result = await self._execute_system_analysis(task)
            elif task.analysis_type == AnalysisType.CODE_ANALYSIS:
                result = await self._execute_code_analysis(task)
            elif task.analysis_type == AnalysisType.WEB_ANALYSIS:
                result = await self._execute_web_analysis(task)
            elif task.analysis_type == AnalysisType.COMPREHENSIVE:
                result = await self._execute_comprehensive_analysis(task)
            else:
                raise ValueError(f"Unknown analysis type: {task.analysis_type}")
            
            task.result = result
            task.status = AnalysisStatus.COMPLETED
            task.completed_at = datetime.now()
            task.progress = 100.0
            
        except Exception as e:
            task.status = AnalysisStatus.FAILED
            task.completed_at = datetime.now()
            task.error = str(e)
            self.logger.error(f"Task {task.id} failed: {str(e)}")
            raise
    
    async def _execute_system_analysis(self, task: AnalysisTask) -> Dict[str, Any]:
        """Execute system/network analysis using existing vulnerability scanner."""
        scan_type = task.parameters.get('scan_type', 'vuln')
        enable_enrichment = task.parameters.get('enable_enrichment', True)
        timeout = task.parameters.get('timeout', 300)
        
        # Use the vulnerability scanner
        scan_result = self.system_analyzer.scan_target(
            target=task.target,
            scan_type=scan_type,
            enable_enrichment=enable_enrichment,
            timeout=timeout
        )
        
        # Convert to standardized format
        return {
            'analysis_type': 'system_analysis',
            'target': task.target,
            'scan_result': scan_result,
            'summary': self.system_analyzer.get_scan_summary(scan_result),
            'findings': self.system_analyzer.get_detailed_findings(scan_result),
            'vulnerabilities_found': scan_result.total_vulnerabilities,
            'ports_scanned': scan_result.total_ports,
            'critical_issues': len(scan_result.critical_vulnerabilities),
            'high_issues': len(scan_result.high_vulnerabilities)
        }
    
    async def _execute_code_analysis(self, task: AnalysisTask) -> Dict[str, Any]:
        """Execute code analysis (placeholder - to be implemented by other team)."""
        self.logger.warning("Code Analysis Orchestrator not yet implemented")
        
        # Placeholder implementation
        await asyncio.sleep(2)  # Simulate analysis time
        
        return {
            'analysis_type': 'code_analysis',
            'target': task.target,
            'status': 'placeholder',
            'message': 'Code Analysis Orchestrator integration pending',
            'static_analysis_issues': 0,
            'security_vulnerabilities': 0,
            'code_quality_score': 'N/A',
            'test_coverage': 'N/A'
        }
    
    async def _execute_web_analysis(self, task: AnalysisTask) -> Dict[str, Any]:
        """Execute web analysis (placeholder - to be implemented by other team)."""
        self.logger.warning("Web Analysis Orchestrator not yet implemented")
        
        # Placeholder implementation  
        await asyncio.sleep(3)  # Simulate analysis time
        
        return {
            'analysis_type': 'web_analysis',
            'target': task.target,
            'status': 'placeholder',
            'message': 'Web Analysis Orchestrator integration pending',
            'web_vulnerabilities': 0,
            'endpoints_tested': 0,
            'security_headers': 'N/A',
            'ssl_analysis': 'N/A'
        }
    
    async def _execute_comprehensive_analysis(self, task: AnalysisTask) -> Dict[str, Any]:
        """Execute comprehensive analysis combining all analysis types."""
        # Create sub-tasks for each analysis type
        system_task = AnalysisTask(
            analysis_type=AnalysisType.SYSTEM_ANALYSIS,
            target=task.target,
            parameters=task.parameters
        )
        
        code_task = AnalysisTask(
            analysis_type=AnalysisType.CODE_ANALYSIS,
            target=task.target,
            parameters=task.parameters
        )
        
        web_task = AnalysisTask(
            analysis_type=AnalysisType.WEB_ANALYSIS,
            target=task.target,
            parameters=task.parameters
        )
        
        # Execute all analysis types
        system_result = await self._execute_system_analysis(system_task)
        code_result = await self._execute_code_analysis(code_task)
        web_result = await self._execute_web_analysis(web_task)
        
        # Combine results
        return {
            'analysis_type': 'comprehensive',
            'target': task.target,
            'system_analysis': system_result,
            'code_analysis': code_result,
            'web_analysis': web_result,
            'total_issues': (
                system_result.get('vulnerabilities_found', 0) +
                code_result.get('security_vulnerabilities', 0) +
                web_result.get('web_vulnerabilities', 0)
            ),
            'risk_level': self._calculate_overall_risk(system_result, code_result, web_result)
        }
    
    def _calculate_overall_risk(self, system_result: Dict, code_result: Dict, web_result: Dict) -> str:
        """Calculate overall risk level from all analysis results."""
        critical_count = system_result.get('critical_issues', 0)
        high_count = system_result.get('high_issues', 0)
        
        if critical_count > 0:
            return "CRITICAL"
        elif high_count > 0:
            return "HIGH"
        elif system_result.get('vulnerabilities_found', 0) > 0:
            return "MEDIUM"
        else:
            return "LOW"
    
    async def _aggregate_workflow_results(self, workflow: OrchestrationWorkflow) -> Dict[str, Any]:
        """Aggregate results from all tasks in a workflow."""
        aggregated = {
            'workflow_id': workflow.id,
            'workflow_name': workflow.name,
            'target': workflow.target,
            'analysis_types': [at.value for at in workflow.analysis_types],
            'execution_time': (workflow.completed_at - workflow.started_at).total_seconds() if workflow.completed_at and workflow.started_at else 0,
            'tasks_completed': len([t for t in workflow.tasks if t.status == AnalysisStatus.COMPLETED]),
            'tasks_failed': len([t for t in workflow.tasks if t.status == AnalysisStatus.FAILED]),
            'results': {}
        }
        
        # Collect results from each task
        for task in workflow.tasks:
            if task.result:
                aggregated['results'][task.analysis_type.value] = task.result
        
        # Calculate overall metrics
        total_vulnerabilities = 0
        critical_issues = 0
        high_issues = 0
        
        for result in aggregated['results'].values():
            total_vulnerabilities += result.get('vulnerabilities_found', 0)
            total_vulnerabilities += result.get('security_vulnerabilities', 0)
            total_vulnerabilities += result.get('web_vulnerabilities', 0)
            critical_issues += result.get('critical_issues', 0)
            high_issues += result.get('high_issues', 0)
        
        aggregated['summary'] = {
            'total_vulnerabilities': total_vulnerabilities,
            'critical_issues': critical_issues,
            'high_issues': high_issues,
            'overall_risk': self._calculate_overall_risk_from_summary(critical_issues, high_issues, total_vulnerabilities)
        }
        
        return aggregated
    
    def _calculate_overall_risk_from_summary(self, critical: int, high: int, total: int) -> str:
        """Calculate overall risk from summary counts."""
        if critical > 0:
            return "CRITICAL"
        elif high > 0:
            return "HIGH"
        elif total > 0:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _get_default_parameters(self, analysis_type: AnalysisType) -> Dict[str, Any]:
        """Get default parameters for each analysis type."""
        defaults = {
            AnalysisType.SYSTEM_ANALYSIS: {
                'scan_type': 'vuln',
                'enable_enrichment': True,
                'timeout': 300
            },
            AnalysisType.CODE_ANALYSIS: {
                'static_analysis': True,
                'security_scan': True,
                'quality_check': True
            },
            AnalysisType.WEB_ANALYSIS: {
                'crawl_depth': 3,
                'test_auth': True,
                'check_ssl': True
            },
            AnalysisType.COMPREHENSIVE: {
                'deep_scan': True,
                'full_coverage': True
            }
        }
        return defaults.get(analysis_type, {})
    
    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Get current status of a workflow."""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow = self.workflows[workflow_id]
        return {
            'id': workflow.id,
            'name': workflow.name,
            'target': workflow.target,
            'status': workflow.status.value,
            'progress': self._calculate_workflow_progress(workflow),
            'created_at': workflow.created_at.isoformat(),
            'started_at': workflow.started_at.isoformat() if workflow.started_at else None,
            'completed_at': workflow.completed_at.isoformat() if workflow.completed_at else None,
            'tasks': [
                {
                    'id': task.id,
                    'type': task.analysis_type.value,
                    'status': task.status.value,
                    'progress': task.progress,
                    'error': task.error
                }
                for task in workflow.tasks
            ]
        }
    
    def _calculate_workflow_progress(self, workflow: OrchestrationWorkflow) -> float:
        """Calculate overall progress of a workflow."""
        if not workflow.tasks:
            return 0.0
        
        total_progress = sum(task.progress for task in workflow.tasks)
        return total_progress / len(workflow.tasks)
    
    def list_workflows(self) -> List[Dict[str, Any]]:
        """List all workflows."""
        return [
            {
                'id': workflow.id,
                'name': workflow.name,
                'target': workflow.target,
                'status': workflow.status.value,
                'created_at': workflow.created_at.isoformat(),
                'progress': self._calculate_workflow_progress(workflow)
            }
            for workflow in self.workflows.values()
        ]
    
    async def cancel_workflow(self, workflow_id: str) -> None:
        """Cancel a running workflow."""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow = self.workflows[workflow_id]
        if workflow.status == AnalysisStatus.RUNNING:
            workflow.status = AnalysisStatus.CANCELLED
            workflow.completed_at = datetime.now()
            
            # Cancel all running tasks
            for task in workflow.tasks:
                if task.status == AnalysisStatus.RUNNING:
                    task.status = AnalysisStatus.CANCELLED
                    task.completed_at = datetime.now()
            
            self.logger.info(f"Workflow {workflow_id} cancelled")


# Convenience functions for direct use
async def quick_analysis(target: str, analysis_type: AnalysisType = AnalysisType.SYSTEM_ANALYSIS) -> Dict[str, Any]:
    """Perform a quick single analysis."""
    orchestrator = ApplicationLogicOrchestrator()
    workflow = await orchestrator.create_workflow(target, [analysis_type])
    completed_workflow = await orchestrator.execute_workflow(workflow.id)
    return completed_workflow.aggregated_result or {}


async def comprehensive_analysis(target: str) -> Dict[str, Any]:
    """Perform comprehensive analysis with all analysis types."""
    orchestrator = ApplicationLogicOrchestrator()
    workflow = await orchestrator.create_workflow(
        target, 
        [AnalysisType.SYSTEM_ANALYSIS, AnalysisType.CODE_ANALYSIS, AnalysisType.WEB_ANALYSIS]
    )
    completed_workflow = await orchestrator.execute_workflow(workflow.id)
    return completed_workflow.aggregated_result or {}