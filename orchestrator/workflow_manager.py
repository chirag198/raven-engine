"""
Workflow Manager

This module manages complex security analysis workflows, including scheduling,
monitoring, and lifecycle management of orchestrated analyses.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from enum import Enum
from pydantic import BaseModel, Field
import uuid
from .main_orchestrator import ApplicationLogicOrchestrator, AnalysisType, OrchestrationWorkflow, AnalysisStatus


class WorkflowTrigger(Enum):
    """Triggers that can initiate workflows."""
    MANUAL = "manual"
    SCHEDULED = "scheduled"
    EVENT_DRIVEN = "event_driven"
    API_REQUEST = "api_request"
    CONTINUOUS = "continuous"


class WorkflowPriority(Enum):
    """Priority levels for workflow execution."""
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4
    BACKGROUND = 5


class WorkflowTemplate(BaseModel):
    """Template for creating standardized workflows."""
    id: str
    name: str
    description: str
    analysis_types: List[AnalysisType]
    default_parameters: Dict[str, Any]
    priority: WorkflowPriority = WorkflowPriority.NORMAL
    estimated_duration: int = 300  # seconds
    tags: List[str] = Field(default_factory=list)
    created_by: str = "system"
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        arbitrary_types_allowed = True


class ScheduledWorkflow(BaseModel):
    """Represents a scheduled workflow execution."""
    id: str
    template_id: str
    target: str
    schedule_expression: str  # cron-like expression
    next_execution: datetime
    last_execution: Optional[datetime] = None
    enabled: bool = True
    max_retries: int = 3
    retry_count: int = 0
    parameters: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        arbitrary_types_allowed = True


class WorkflowExecution(BaseModel):
    """Tracks the execution of a workflow."""
    id: str
    workflow_id: str
    template_id: Optional[str]
    target: str
    trigger: WorkflowTrigger
    priority: WorkflowPriority
    status: AnalysisStatus
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        arbitrary_types_allowed = True


class WorkflowManager:
    """
    Manages the lifecycle of security analysis workflows.
    
    This class handles:
    - Workflow template management
    - Scheduled execution
    - Priority-based queuing
    - Retry logic and error handling
    - Performance monitoring
    - Resource allocation
    """
    
    def __init__(self):
        """Initialize the Workflow Manager."""
        self.logger = logging.getLogger(__name__)
        
        # Core orchestrator
        self.orchestrator = ApplicationLogicOrchestrator()
        
        # Workflow storage
        self.templates: Dict[str, WorkflowTemplate] = {}
        self.scheduled_workflows: Dict[str, ScheduledWorkflow] = {}
        self.executions: Dict[str, WorkflowExecution] = {}
        
        # Execution management
        self.execution_queue: List[WorkflowExecution] = []
        self.active_executions: Dict[str, WorkflowExecution] = {}
        self.max_concurrent_workflows = 5
        
        # Scheduling
        self.scheduler_running = False
        self.scheduler_task: Optional[asyncio.Task] = None
        
        # Initialize default templates
        self._create_default_templates()
        
        self.logger.info("Workflow Manager initialized")
    
    def _create_default_templates(self):
        """Create default workflow templates."""
        # Quick Security Assessment
        quick_template = WorkflowTemplate(
            id="quick_assessment",
            name="Quick Security Assessment",
            description="Fast security scan for immediate threat identification",
            analysis_types=[AnalysisType.SYSTEM_ANALYSIS],
            default_parameters={
                'scan_type': 'quick',
                'enable_enrichment': False,
                'timeout': 120
            },
            priority=WorkflowPriority.HIGH,
            estimated_duration=120,
            tags=["quick", "threat-detection", "network"]
        )
        self.templates[quick_template.id] = quick_template
        
        # Comprehensive Security Audit
        comprehensive_template = WorkflowTemplate(
            id="comprehensive_audit",
            name="Comprehensive Security Audit",
            description="Full security assessment across all analysis types",
            analysis_types=[AnalysisType.SYSTEM_ANALYSIS, AnalysisType.CODE_ANALYSIS, AnalysisType.WEB_ANALYSIS],
            default_parameters={
                'scan_type': 'comprehensive',
                'enable_enrichment': True,
                'timeout': 1800,
                'deep_scan': True
            },
            priority=WorkflowPriority.NORMAL,
            estimated_duration=1800,
            tags=["comprehensive", "audit", "compliance"]
        )
        self.templates[comprehensive_template.id] = comprehensive_template
        
        # Vulnerability Assessment
        vuln_template = WorkflowTemplate(
            id="vulnerability_assessment",
            name="Vulnerability Assessment",
            description="Standard vulnerability scanning with CVE enrichment",
            analysis_types=[AnalysisType.SYSTEM_ANALYSIS],
            default_parameters={
                'scan_type': 'vuln',
                'enable_enrichment': True,
                'timeout': 600
            },
            priority=WorkflowPriority.NORMAL,
            estimated_duration=600,
            tags=["vulnerability", "cve", "security"]
        )
        self.templates[vuln_template.id] = vuln_template
    
    async def create_workflow_from_template(self, template_id: str, target: str, 
                                          custom_parameters: Optional[Dict[str, Any]] = None,
                                          priority: Optional[WorkflowPriority] = None) -> WorkflowExecution:
        """
        Create a workflow execution from a template.
        
        Args:
            template_id: ID of the workflow template
            target: Target for analysis
            custom_parameters: Override default template parameters
            priority: Override default template priority
            
        Returns:
            WorkflowExecution object
        """
        if template_id not in self.templates:
            raise ValueError(f"Template {template_id} not found")
        
        template = self.templates[template_id]
        
        # Merge parameters
        parameters = template.default_parameters.copy()
        if custom_parameters:
            parameters.update(custom_parameters)
        
        # Create workflow execution
        execution = WorkflowExecution(
            id=str(uuid.uuid4()),
            workflow_id="",  # Will be set when orchestrator workflow is created
            template_id=template_id,
            target=target,
            trigger=WorkflowTrigger.MANUAL,
            priority=priority or template.priority,
            status=AnalysisStatus.PENDING,
            metadata={
                'template_name': template.name,
                'parameters': parameters,
                'estimated_duration': template.estimated_duration
            }
        )
        
        self.executions[execution.id] = execution
        self.logger.info(f"Created workflow execution {execution.id} from template {template_id}")
        
        return execution
    
    async def execute_workflow(self, execution_id: str) -> WorkflowExecution:
        """
        Execute a workflow.
        
        Args:
            execution_id: ID of the workflow execution
            
        Returns:
            Updated WorkflowExecution object
        """
        if execution_id not in self.executions:
            raise ValueError(f"Execution {execution_id} not found")
        
        execution = self.executions[execution_id]
        template = self.templates.get(execution.template_id) if execution.template_id else None
        
        try:
            execution.status = AnalysisStatus.RUNNING
            execution.started_at = datetime.now()
            self.active_executions[execution_id] = execution
            
            self.logger.info(f"Starting workflow execution {execution_id}")
            
            # Create orchestrator workflow
            analysis_types = template.analysis_types if template else [AnalysisType.SYSTEM_ANALYSIS]
            workflow_name = template.name if template else f"Workflow for {execution.target}"
            
            orchestrator_workflow = await self.orchestrator.create_workflow(
                target=execution.target,
                analysis_types=analysis_types,
                workflow_name=workflow_name
            )
            
            execution.workflow_id = orchestrator_workflow.id
            
            # Execute the workflow
            completed_workflow = await self.orchestrator.execute_workflow(orchestrator_workflow.id)
            
            execution.status = AnalysisStatus.COMPLETED
            execution.completed_at = datetime.now()
            execution.metadata['orchestrator_result'] = completed_workflow.aggregated_result
            
            self.logger.info(f"Workflow execution {execution_id} completed successfully")
            
        except Exception as e:
            execution.status = AnalysisStatus.FAILED
            execution.completed_at = datetime.now()
            execution.error_message = str(e)
            
            self.logger.error(f"Workflow execution {execution_id} failed: {str(e)}")
            
            # Handle retry logic
            if execution.retry_count < 3:  # Max retries
                execution.retry_count += 1
                execution.status = AnalysisStatus.PENDING
                execution.started_at = None
                execution.completed_at = None
                self.logger.info(f"Scheduling retry {execution.retry_count} for execution {execution_id}")
            
        finally:
            if execution_id in self.active_executions:
                del self.active_executions[execution_id]
        
        return execution
    
    async def queue_workflow(self, execution: WorkflowExecution) -> None:
        """Add workflow to execution queue."""
        self.execution_queue.append(execution)
        self.execution_queue.sort(key=lambda e: e.priority.value)  # Sort by priority
        self.logger.info(f"Queued workflow execution {execution.id} with priority {execution.priority.value}")
    
    async def process_execution_queue(self) -> None:
        """Process queued workflow executions."""
        while self.execution_queue and len(self.active_executions) < self.max_concurrent_workflows:
            execution = self.execution_queue.pop(0)  # Get highest priority (lowest number)
            
            # Execute workflow in background
            task = asyncio.create_task(self.execute_workflow(execution.id))
            execution.metadata['execution_task'] = task
            
            self.logger.info(f"Started background execution of workflow {execution.id}")
    
    def schedule_workflow(self, template_id: str, target: str, 
                         schedule_expression: str, 
                         parameters: Optional[Dict[str, Any]] = None) -> ScheduledWorkflow:
        """
        Schedule a workflow for recurring execution.
        
        Args:
            template_id: ID of the workflow template
            target: Target for analysis
            schedule_expression: Cron-like schedule expression
            parameters: Custom parameters for the workflow
            
        Returns:
            ScheduledWorkflow object
        """
        if template_id not in self.templates:
            raise ValueError(f"Template {template_id} not found")
        
        scheduled = ScheduledWorkflow(
            id=str(uuid.uuid4()),
            template_id=template_id,
            target=target,
            schedule_expression=schedule_expression,
            next_execution=self._calculate_next_execution(schedule_expression),
            parameters=parameters or {}
        )
        
        self.scheduled_workflows[scheduled.id] = scheduled
        self.logger.info(f"Scheduled workflow {scheduled.id} for {target} with expression {schedule_expression}")
        
        # Start scheduler if not running
        if not self.scheduler_running:
            self.start_scheduler()
        
        return scheduled
    
    def _calculate_next_execution(self, schedule_expression: str) -> datetime:
        """Calculate next execution time from schedule expression."""
        # Simplified scheduler - in production would use croniter or similar
        now = datetime.now()
        
        if schedule_expression == "hourly":
            return now + timedelta(hours=1)
        elif schedule_expression == "daily":
            return now + timedelta(days=1)
        elif schedule_expression == "weekly":
            return now + timedelta(weeks=1)
        elif schedule_expression.startswith("every_"):
            # Parse "every_X_minutes" format
            parts = schedule_expression.split("_")
            if len(parts) == 3 and parts[2] == "minutes":
                minutes = int(parts[1])
                return now + timedelta(minutes=minutes)
        
        # Default to 1 hour
        return now + timedelta(hours=1)
    
    def start_scheduler(self) -> None:
        """Start the workflow scheduler."""
        if not self.scheduler_running:
            self.scheduler_running = True
            self.scheduler_task = asyncio.create_task(self._scheduler_loop())
            self.logger.info("Workflow scheduler started")
    
    async def stop_scheduler(self) -> None:
        """Stop the workflow scheduler."""
        if self.scheduler_running:
            self.scheduler_running = False
            if self.scheduler_task:
                self.scheduler_task.cancel()
                try:
                    await self.scheduler_task
                except asyncio.CancelledError:
                    pass
            self.logger.info("Workflow scheduler stopped")
    
    async def _scheduler_loop(self) -> None:
        """Main scheduler loop."""
        while self.scheduler_running:
            try:
                await self._check_scheduled_workflows()
                await self.process_execution_queue()
                await asyncio.sleep(60)  # Check every minute
            except Exception as e:
                self.logger.error(f"Scheduler error: {str(e)}")
                await asyncio.sleep(60)
    
    async def _check_scheduled_workflows(self) -> None:
        """Check for scheduled workflows that need to be executed."""
        now = datetime.now()
        
        for scheduled in self.scheduled_workflows.values():
            if scheduled.enabled and scheduled.next_execution <= now:
                try:
                    # Create and queue workflow execution
                    execution = await self.create_workflow_from_template(
                        template_id=scheduled.template_id,
                        target=scheduled.target,
                        custom_parameters=scheduled.parameters
                    )
                    execution.trigger = WorkflowTrigger.SCHEDULED
                    
                    await self.queue_workflow(execution)
                    
                    # Update scheduled workflow
                    scheduled.last_execution = now
                    scheduled.next_execution = self._calculate_next_execution(scheduled.schedule_expression)
                    scheduled.retry_count = 0
                    
                    self.logger.info(f"Triggered scheduled workflow {scheduled.id}")
                    
                except Exception as e:
                    self.logger.error(f"Failed to trigger scheduled workflow {scheduled.id}: {str(e)}")
                    scheduled.retry_count += 1
                    
                    if scheduled.retry_count < scheduled.max_retries:
                        # Retry in 5 minutes
                        scheduled.next_execution = now + timedelta(minutes=5)
                    else:
                        # Disable after max retries
                        scheduled.enabled = False
                        self.logger.error(f"Disabled scheduled workflow {scheduled.id} after max retries")
    
    def create_template(self, name: str, description: str, 
                       analysis_types: List[AnalysisType],
                       default_parameters: Dict[str, Any],
                       priority: WorkflowPriority = WorkflowPriority.NORMAL,
                       tags: Optional[List[str]] = None) -> WorkflowTemplate:
        """Create a new workflow template."""
        template = WorkflowTemplate(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            analysis_types=analysis_types,
            default_parameters=default_parameters,
            priority=priority,
            tags=tags or []
        )
        
        self.templates[template.id] = template
        self.logger.info(f"Created workflow template {template.id}: {name}")
        
        return template
    
    def get_execution_status(self, execution_id: str) -> Dict[str, Any]:
        """Get status of a workflow execution."""
        if execution_id not in self.executions:
            raise ValueError(f"Execution {execution_id} not found")
        
        execution = self.executions[execution_id]
        
        # Get orchestrator workflow status if available
        orchestrator_status = None
        if execution.workflow_id:
            try:
                orchestrator_status = self.orchestrator.get_workflow_status(execution.workflow_id)
            except Exception:
                pass
        
        return {
            'id': execution.id,
            'template_id': execution.template_id,
            'target': execution.target,
            'trigger': execution.trigger.value,
            'priority': execution.priority.value,
            'status': execution.status.value,
            'started_at': execution.started_at.isoformat() if execution.started_at else None,
            'completed_at': execution.completed_at.isoformat() if execution.completed_at else None,
            'retry_count': execution.retry_count,
            'error_message': execution.error_message,
            'orchestrator_status': orchestrator_status,
            'metadata': execution.metadata
        }
    
    def list_templates(self) -> List[Dict[str, Any]]:
        """List all workflow templates."""
        return [
            {
                'id': template.id,
                'name': template.name,
                'description': template.description,
                'analysis_types': [at.value for at in template.analysis_types],
                'priority': template.priority.value,
                'estimated_duration': template.estimated_duration,
                'tags': template.tags,
                'created_at': template.created_at.isoformat()
            }
            for template in self.templates.values()
        ]
    
    def list_executions(self, limit: int = 50, status_filter: Optional[AnalysisStatus] = None) -> List[Dict[str, Any]]:
        """List workflow executions."""
        executions = list(self.executions.values())
        
        if status_filter:
            executions = [e for e in executions if e.status == status_filter]
        
        # Sort by creation time (most recent first)
        executions.sort(key=lambda e: e.started_at or datetime.min, reverse=True)
        
        return [
            {
                'id': execution.id,
                'template_id': execution.template_id,
                'target': execution.target,
                'status': execution.status.value,
                'started_at': execution.started_at.isoformat() if execution.started_at else None,
                'completed_at': execution.completed_at.isoformat() if execution.completed_at else None,
                'retry_count': execution.retry_count
            }
            for execution in executions[:limit]
        ]
    
    def list_scheduled_workflows(self) -> List[Dict[str, Any]]:
        """List all scheduled workflows."""
        return [
            {
                'id': scheduled.id,
                'template_id': scheduled.template_id,
                'target': scheduled.target,
                'schedule_expression': scheduled.schedule_expression,
                'next_execution': scheduled.next_execution.isoformat(),
                'last_execution': scheduled.last_execution.isoformat() if scheduled.last_execution else None,
                'enabled': scheduled.enabled,
                'retry_count': scheduled.retry_count
            }
            for scheduled in self.scheduled_workflows.values()
        ]
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get workflow performance metrics."""
        completed_executions = [e for e in self.executions.values() if e.status == AnalysisStatus.COMPLETED]
        failed_executions = [e for e in self.executions.values() if e.status == AnalysisStatus.FAILED]
        
        avg_duration = 0
        if completed_executions:
            durations = []
            for execution in completed_executions:
                if execution.started_at and execution.completed_at:
                    duration = (execution.completed_at - execution.started_at).total_seconds()
                    durations.append(duration)
            
            if durations:
                avg_duration = sum(durations) / len(durations)
        
        return {
            'total_executions': len(self.executions),
            'completed_executions': len(completed_executions),
            'failed_executions': len(failed_executions),
            'active_executions': len(self.active_executions),
            'queued_executions': len(self.execution_queue),
            'scheduled_workflows': len(self.scheduled_workflows),
            'success_rate': len(completed_executions) / len(self.executions) * 100 if self.executions else 0,
            'average_duration_seconds': avg_duration,
            'scheduler_running': self.scheduler_running
        }