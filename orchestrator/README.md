# RAVEN Application Logic Orchestrator

> **📋 Recent Updates**: This module has been restructured with Pydantic v2 models, vulnerability scanner integration, and enhanced type safety. See the main [README.md](../README.md) and [RESTRUCTURING_SUMMARY.md](../RESTRUCTURING_SUMMARY.md) for complete details.

This directory contains the **Application Logic Orchestrator Architecture** (the purple box from the system diagram) that coordinates between the three analysis orchestrators:

- **Code Analysis Orchestrator** (Green box) - *Integration Ready*
- **Web Analysis Orchestrator** (Orange box) - *Integration Ready*
- **System Analysis Orchestrator** (Blue box) - ✅ **Fully Implemented**

> **Note**: The vulnerability scanner has been integrated as the System Analysis component within this orchestrator module.

## 🎯 **Architecture Overview**

The Application Logic Orchestrator serves as the central coordination layer that:

1. **Orchestrates Workflows** - Coordinates execution across multiple analysis types
2. **Manages Dependencies** - Handles inter-orchestrator dependencies and data flow
3. **Aggregates Results** - Combines findings from all analysis types into unified reports
4. **Provides Workflow Management** - Scheduling, monitoring, and lifecycle management
5. **Handles Coordination Strategies** - Sequential, parallel, and conditional execution

## 📁 **Module Structure**

```
orchestrator/
├── __init__.py                    # Package initialization with Pydantic exports
├── main_orchestrator.py           # Core ApplicationLogicOrchestrator class (Pydantic v2)
├── analysis_coordinator.py        # Analysis coordination and dependency management (Pydantic v2)
├── result_aggregator.py          # Result aggregation and reporting (Pydantic v2)
├── workflow_manager.py           # Workflow lifecycle and scheduling management (Pydantic v2)
├── examples.py                   # Usage examples and demonstrations
├── cli.py                        # Command-line interface
├── README.md                     # This documentation
└── vulnerability_scanner/        # Integrated System Analysis component
    ├── app.py                    # Main scanner application
    ├── cli.py                    # Scanner CLI
    ├── examples.py               # Scanner examples
    ├── config/, core/, models/, utils/  # Scanner modules
    └── ...
```

## 🚀 **Quick Start**

### Basic Usage

```python
# Import from the orchestrator package
from orchestrator import ApplicationLogicOrchestrator, AnalysisType

# Create orchestrator
orchestrator = ApplicationLogicOrchestrator()

# Create workflow with available analysis types
workflow = await orchestrator.create_workflow(
    target="example.com",
    analysis_types=[
        AnalysisType.SYSTEM_ANALYSIS,  # ✅ Fully operational
        # AnalysisType.CODE_ANALYSIS,   # 🔄 Integration ready
        # AnalysisType.WEB_ANALYSIS     # 🔄 Integration ready
    ]
)

# Execute workflow
completed_workflow = await orchestrator.execute_workflow(workflow.id)

# Get aggregated results
results = completed_workflow.aggregated_result
```

### Command Line Usage

```bash
# Use the main entry point for platform-wide operations
cd /path/to/raven
python main.py analyze example.com --type system

# Or use the orchestrator CLI directly for advanced workflows
python orchestrator/cli.py create example.com system_analysis

# Use workflow templates
python main.py workflow create --template quick_assessment --target 192.168.1.1

# Schedule recurring analysis
python main.py schedule --template vulnerability_assessment --target example.com --frequency daily

# Check workflow status
python main.py status --workflow-id 12345678-1234-5678-9abc-123456789abc
```

## 🧩 **Core Components**

### 1. ApplicationLogicOrchestrator

The main orchestrator class that coordinates all security analysis activities.

**Key Features:**
- Creates and manages workflows across multiple analysis types
- Integrates your existing `VulnerabilityManager` (System Analysis)
- Provides placeholder integration for Code and Web Analysis orchestrators
- Supports asynchronous execution with comprehensive error handling

**Usage:**
```python
# Import from orchestrator package
from orchestrator import ApplicationLogicOrchestrator, AnalysisType

orchestrator = ApplicationLogicOrchestrator()

# Create comprehensive analysis workflow
workflow = await orchestrator.create_workflow(
    target="scanme.nmap.org",
    analysis_types=[
        AnalysisType.SYSTEM_ANALYSIS,  # ✅ Implemented with vulnerability scanner
        # Additional types when other teams implement them:
        # AnalysisType.CODE_ANALYSIS,   # 🔄 Integration ready
        # AnalysisType.WEB_ANALYSIS     # 🔄 Integration ready
    ],
    workflow_name="Comprehensive Security Assessment"
)

# Execute and get results
completed = await orchestrator.execute_workflow(workflow.id)
```

### 2. AnalysisCoordinator

Manages coordination strategies and dependencies between different analysis types.

**Coordination Strategies:**
- **Sequential**: Execute analyses one after another
- **Parallel**: Execute analyses concurrently with resource limits
- **Conditional**: Execute based on dependencies and conditions
- **Priority**: Execute based on priority ordering

**Usage:**
```python
# Import from orchestrator package
from orchestrator import AnalysisCoordinator, CoordinationStrategy

coordinator = AnalysisCoordinator()
coordinator.set_coordination_strategy(CoordinationStrategy.PARALLEL)

# Coordinate multiple analysis tasks
coordinated_tasks = await coordinator.coordinate_analyses(tasks)
```

### 3. ResultAggregator

Aggregates and correlates results from different analysis orchestrators.

**Key Features:**
- Standardizes findings across all analysis types
- Deduplicates and correlates vulnerabilities
- Generates executive summaries and recommendations
- Supports multiple export formats (JSON, HTML, CSV)
- Provides trend analysis capabilities

**Usage:**
```python
# Import from orchestrator package
from orchestrator import ResultAggregator

aggregator = ResultAggregator()

# Aggregate workflow results
report = await aggregator.aggregate_workflow_results(completed_workflow)

# Export aggregated report
json_report = aggregator.export_report(report.id, "json")
```

### 4. WorkflowManager

Manages workflow lifecycle, templates, and scheduling.

**Key Features:**
- Pre-built workflow templates (Quick Assessment, Comprehensive Audit, etc.)
- Scheduling and recurring execution
- Priority-based execution queuing
- Performance monitoring and metrics
- Retry logic and error recovery

**Usage:**
```python
# Import from orchestrator package
from orchestrator import WorkflowManager, WorkflowPriority

workflow_manager = WorkflowManager()

# Create from template
execution = await workflow_manager.create_workflow_from_template(
    template_id="comprehensive_audit",
    target="example.com",
    priority=WorkflowPriority.HIGH
)

# Schedule recurring workflow
scheduled = workflow_manager.schedule_workflow(
    template_id="vulnerability_assessment",
    target="example.com",
    schedule_expression="daily"
)
```

## 📊 **Analysis Types**

### Currently Integrated

#### ✅ System Analysis (Fully Implemented)
- **Source**: Integrated `vulnerability_scanner` module within orchestrator
- **Location**: `orchestrator/vulnerability_scanner/`
- **Capabilities**: Network scanning, vulnerability detection, CVE enrichment
- **Output**: Port scan results, vulnerability findings, risk scores
- **Integration**: Direct integration via `VulnerabilityManager`

### Placeholder Integration Ready

#### 🔄 Code Analysis (Integration Ready)
- **Purpose**: Static code analysis, security scanning, quality assessment
- **Placeholders**: SonarQube integration, Bandit scanning, test coverage
- **Integration Point**: `_execute_code_analysis()` method

#### 🔄 Web Analysis (Integration Ready) 
- **Purpose**: Web application security testing, endpoint analysis
- **Placeholders**: OWASP ZAP integration, SSL analysis, security headers
- **Integration Point**: `_execute_web_analysis()` method

## 🔧 **Configuration & Integration**

### Integrating New Analysis Orchestrators

When the Code and Web Analysis orchestrators are implemented by other teams, integration is straightforward:

```python
# In main_orchestrator.py __init__ method
self.code_analyzer = CodeAnalysisOrchestrator(settings)  # Replace None
self.web_analyzer = WebAnalysisOrchestrator(settings)    # Replace None

# In _execute_code_analysis method
async def _execute_code_analysis(self, task: AnalysisTask) -> Dict[str, Any]:
    # Replace placeholder with actual implementation
    result = await self.code_analyzer.analyze_code(
        target=task.target,
        parameters=task.parameters
    )
    return result
```

### Workflow Templates

The orchestrator comes with built-in templates:

1. **Quick Assessment** - Fast system scan for immediate threat identification
2. **Comprehensive Audit** - Full security assessment across all analysis types  
3. **Vulnerability Assessment** - Standard vulnerability scanning with CVE enrichment

Create custom templates:
```python
template = workflow_manager.create_template(
    name="Custom Security Scan",
    description="Tailored security assessment",
    analysis_types=[AnalysisType.SYSTEM_ANALYSIS, AnalysisType.WEB_ANALYSIS],
    default_parameters={'scan_type': 'comprehensive'},
    priority=WorkflowPriority.HIGH,
    tags=['custom', 'security']
)
```

## 📈 **Result Aggregation**

### Standardized Findings Format

All findings are normalized to a Pydantic v2 model:

```python
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum

class RiskLevel(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

class VulnerabilityFinding(BaseModel):
    id: str = Field(..., description="Unique finding identifier")
    source_analysis: AnalysisType = Field(..., description="Source analysis type")
    vulnerability_type: str = Field(..., description="Type of vulnerability")
    severity: RiskLevel = Field(..., description="Risk severity level")
    title: str = Field(..., description="Vulnerability title")
    description: str = Field(..., description="Detailed description")
    target: str = Field(..., description="Target system/URL/file")
    location: str = Field(..., description="Specific location (port/URL/file path)")
    cve_id: Optional[str] = Field(None, description="CVE identifier")
    cwe_id: Optional[str] = Field(None, description="CWE identifier")
    cvss_score: Optional[float] = Field(None, description="CVSS score")
    confidence: float = Field(..., description="Confidence level (0.0-1.0)")
    remediation: Optional[str] = Field(None, description="Remediation guidance")
    references: List[str] = Field(default_factory=list, description="Reference URLs")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
```

### Risk Scoring

The orchestrator calculates overall risk levels:
- **CRITICAL**: Critical vulnerabilities present
- **HIGH**: High-severity vulnerabilities present  
- **MEDIUM**: Medium-severity vulnerabilities present
- **LOW**: Low-severity or no vulnerabilities

### Executive Reporting

Generates comprehensive reports including:
- Executive summary with risk assessment
- Vulnerability breakdown by analysis type
- Actionable recommendations
- Trend analysis across multiple scans

## 🕐 **Scheduling & Automation**

### Schedule Expressions

Support for various scheduling patterns:
- `hourly` - Every hour
- `daily` - Every day
- `weekly` - Every week  
- `every_X_minutes` - Custom minute intervals

### Automatic Execution

```python
# Schedule daily vulnerability assessment
scheduled = workflow_manager.schedule_workflow(
    template_id="vulnerability_assessment",
    target="production.example.com",
    schedule_expression="daily",
    parameters={'scan_type': 'comprehensive'}
)

# Start the scheduler
workflow_manager.start_scheduler()
```

## 🚨 **Error Handling & Resilience**

### Retry Logic
- Automatic retry for failed workflows (configurable max retries)
- Exponential backoff for temporary failures
- Smart scheduling for retry attempts

### Resource Management
- Configurable concurrent workflow limits
- Priority-based execution queuing
- Resource allocation and monitoring

### Error Recovery
- Graceful degradation when analysis orchestrators are unavailable
- Partial result preservation for multi-analysis workflows
- Detailed error logging and reporting

## 📊 **Monitoring & Metrics**

### Performance Metrics

```python
metrics = workflow_manager.get_performance_metrics()
# Returns:
# {
#     'total_executions': 150,
#     'completed_executions': 140,
#     'failed_executions': 10,
#     'success_rate': 93.3,
#     'average_duration_seconds': 450.2,
#     'scheduler_running': True
# }
```

### Workflow Status Tracking

Real-time status monitoring:
- Workflow creation and queuing
- Task-level progress tracking
- Completion and failure notifications
- Performance analytics

## 🔌 **API Integration**

### Programmatic Interface

```python
# Convenience functions
from orchestrator.main_orchestrator import quick_analysis, comprehensive_analysis

# Quick single analysis
result = await quick_analysis("example.com", AnalysisType.SYSTEM_ANALYSIS)

# Full comprehensive analysis
result = await comprehensive_analysis("example.com")
```

### Status Monitoring

```python
# Get workflow status
status = orchestrator.get_workflow_status(workflow_id)

# List all workflows
workflows = orchestrator.list_workflows()

# Get execution history
history = workflow_manager.list_executions(limit=50)
```

## 🔧 **CLI Reference**

### Create Workflows

```bash
# System analysis only
python cli.py create 192.168.1.1 system_analysis

# Multiple analysis types
python cli.py create example.com system_analysis code_analysis web_analysis

# With custom name and export
python cli.py create target.com system_analysis --name "Security Audit" --export json
```

### Workflow Management

```bash
# List available templates
python cli.py workflow list-templates

# Create from template
python cli.py workflow create-from-template --template-id quick_assessment --target 10.0.0.1

# List recent executions
python cli.py workflow list-executions --limit 20

# Get performance metrics
python cli.py workflow metrics
```

### Scheduling

```bash
# Schedule daily scan
python cli.py workflow schedule --template-id vulnerability_assessment --target example.com --schedule daily

# List scheduled workflows
python cli.py workflow list-scheduled
```

### Status Checking

```bash
# Get workflow status
python cli.py status --workflow-id 12345678-1234-5678-9abc-123456789abc

# Get execution status
python cli.py status --execution-id 87654321-4321-8765-cba9-987654321cba
```

## 🔄 **Integration with Existing System**

### Your Current System Integration

The orchestrator seamlessly integrates the vulnerability scanner as a first-class component:

```python
# Vulnerability scanner is now part of the orchestrator package
from orchestrator.vulnerability_scanner.app import VulnerabilityManager

# The orchestrator uses it for System Analysis
self.system_analyzer = VulnerabilityManager()

# All existing functionality preserved and enhanced:
# - scan_target()
# - export_results()  
# - get_scan_summary()
# - get_detailed_findings()
# Plus new orchestration capabilities:
# - Workflow integration
# - Result aggregation
# - Scheduling support
```

### Migration Path

1. **✅ Current State**: Vulnerability scanner integrated as System Analysis component
2. **✅ Phase 1**: Application Logic Orchestrator with workflow management completed
3. **🔄 Phase 2**: Integration ready for Code Analysis orchestrator
4. **🔄 Phase 3**: Integration ready for Web Analysis orchestrator  
5. **🚀 Future**: Full unified security platform with all analysis types

## 🚀 **Next Steps**

### For Your Team (Purple Box Implementation)
1. ✅ **Complete** - Application Logic Orchestrator foundation with Pydantic v2
2. ✅ **Complete** - Integration with existing System Analysis (vulnerability scanner)
3. ✅ **Complete** - Workflow management and scheduling capabilities
4. ✅ **Complete** - Result aggregation and unified reporting
5. ✅ **Complete** - CLI and programmatic interfaces
6. ✅ **Complete** - Vulnerability scanner moved inside orchestrator structure

### For Other Teams
1. **Code Analysis Orchestrator** - Replace placeholder in `_execute_code_analysis()`
2. **Web Analysis Orchestrator** - Replace placeholder in `_execute_web_analysis()`
3. **Infrastructure Platform** - Database, API Gateway, UI Layer

### Integration Points Ready
- Clear interface definitions for Code and Web Analysis orchestrators
- Standardized result format for easy integration
- Placeholder methods ready for replacement
- Comprehensive error handling for missing components

## 📚 **Examples**

See `examples.py` for comprehensive usage examples including:
- Basic orchestration workflows
- Comprehensive multi-analysis coordination
- Workflow template usage
- Result aggregation and reporting
- Scheduling and automation
- Performance monitoring

## 🆘 **Support & Troubleshooting**

### Common Issues

1. **VulnerabilityManager Import Error**
   - Ensure you're importing from the correct path: `from orchestrator.vulnerability_scanner.app import VulnerabilityManager`
   - The vulnerability scanner is now integrated within the orchestrator package

2. **Workflow Execution Failures**
   - Check logs for detailed error messages
   - Verify target accessibility
   - Ensure required dependencies are installed

3. **Scheduling Issues**
   - Verify scheduler is started: `workflow_manager.start_scheduler()`
   - Check schedule expression format
   - Monitor scheduler logs

### Debug Mode

Enable detailed logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 🎯 **Architecture Benefits**

### Achieved Goals
✅ **Unified Orchestration** - Single point of control for all analysis types with Pydantic v2 models  
✅ **Scalable Architecture** - Ready for integration with other orchestrators  
✅ **Workflow Management** - Complete lifecycle and scheduling support  
✅ **Result Aggregation** - Unified reporting across analysis types  
✅ **Integrated System Analysis** - Vulnerability scanner fully integrated as component  
✅ **Type Safety** - Comprehensive Pydantic v2 models with runtime validation  

### Future Ready
🔄 **Extensible Design** - Easy integration of new analysis types  
🔄 **Modular Architecture** - Independent development of orchestrator components  
🔄 **API-First Design** - Ready for REST API and web UI integration  
🔄 **Enterprise Ready** - Scheduling, monitoring, and management capabilities  

This Application Logic Orchestrator provides the complete foundation for the purple box in your architecture diagram, ready for integration with the Code and Web Analysis orchestrators when they become available.