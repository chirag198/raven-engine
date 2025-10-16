"""
RAVEN Application Logic Orchestrator Architecture

This is the main orchestrator module that provides the Application Logic Orchestrator
Architecture (the purple box) which coordinates between:
- Code Analysis Orchestrator 
- Web Analysis Orchestrator
- System Analysis Orchestrator

The orchestrator manages the workflow, data flow, and result aggregation
across all security analysis components.

This module also includes the vulnerability scanner as a sub-component
for System Analysis capabilities.
"""

from .main_orchestrator import (
    ApplicationLogicOrchestrator, 
    AnalysisType, 
    AnalysisStatus,
    AnalysisTask,
    OrchestrationWorkflow,
    quick_analysis, 
    comprehensive_analysis
)
from .analysis_coordinator import AnalysisCoordinator, CoordinationStrategy
from .result_aggregator import ResultAggregator, VulnerabilityFinding, AggregatedReport, RiskLevel
from .workflow_manager import (
    WorkflowManager, 
    WorkflowTemplate, 
    ScheduledWorkflow, 
    WorkflowExecution,
    WorkflowPriority,
    WorkflowTrigger
)

# Import vulnerability scanner components for direct access if needed
from .vulnerability_scanner.app import VulnerabilityManager

__version__ = "1.0.0"
__author__ = "RAVEN Security Platform"

__all__ = [
    # Main orchestrator components
    'ApplicationLogicOrchestrator',
    'AnalysisCoordinator', 
    'ResultAggregator',
    'WorkflowManager',
    
    # Enums and types
    'AnalysisType',
    'AnalysisStatus',
    'CoordinationStrategy',
    'RiskLevel',
    'WorkflowPriority',
    'WorkflowTrigger',
    
    # Data models
    'AnalysisTask',
    'OrchestrationWorkflow',
    'VulnerabilityFinding',
    'AggregatedReport',
    'WorkflowTemplate',
    'ScheduledWorkflow', 
    'WorkflowExecution',
    
    # Convenience functions
    'quick_analysis',
    'comprehensive_analysis',
    
    # Vulnerability scanner
    'VulnerabilityManager'
]