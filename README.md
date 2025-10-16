# 🛡️ RAVEN Security Platform

> **R**apid **A**nalysis & **V**ulnerability **E**valuation **N**etwork

A comprehensive security analysis platform that orchestrates multiple analysis types through a unified interface.

## 🎯 Overview

RAVEN is a modular security platform designed to coordinate and execute comprehensive security assessments across multiple domains:

- **🔍 System Analysis** - Network scanning, vulnerability detection, CVE enrichment
- **💻 Code Analysis** - Static code analysis, security scanning, quality assessment *(Integration Ready)*
- **🌐 Web Analysis** - Web application security testing, endpoint analysis *(Integration Ready)*

## 🏗️ Architecture

RAVEN follows a microservices-based orchestration architecture:

```
┌─────────────────────────────────────────────────────────────────┐
│                    RAVEN Security Platform                      │
├─────────────────────────────────────────────────────────────────┤
│                Application Logic Orchestrator                   │
│                        (Purple Box)                            │
│  ┌─────────────────┬─────────────────┬─────────────────────────┐ │
│  │  Code Analysis  │  Web Analysis   │    System Analysis      │ │
│  │  Orchestrator   │  Orchestrator   │    Orchestrator         │ │
│  │   (Green Box)   │  (Orange Box)   │     (Blue Box)          │ │
│  │  *Coming Soon*  │  *Coming Soon*  │    ✅ Implemented       │ │
│  └─────────────────┴─────────────────┴─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd raven

# Install dependencies (using uv - recommended)
pip install uv
uv sync

# Or with pip
pip install -r requirements.txt
```

### Basic Usage

```bash
# Quick system analysis
python main.py analyze 192.168.1.1 --type system

# Comprehensive analysis (all available types)
python main.py analyze example.com --type comprehensive

# List available workflow templates
python main.py templates

# Schedule recurring security scan
python main.py schedule --template vulnerability_assessment --target example.com --frequency daily
```

### Programmatic Usage

```python
from orchestrator import (
    ApplicationLogicOrchestrator,
    AnalysisType,
    quick_analysis,
    comprehensive_analysis
)

# Quick analysis
result = await quick_analysis("example.com", AnalysisType.SYSTEM_ANALYSIS)

# Comprehensive orchestrated workflow
orchestrator = ApplicationLogicOrchestrator()
workflow = await orchestrator.create_workflow(
    target="example.com",
    analysis_types=[AnalysisType.SYSTEM_ANALYSIS]
)

# Execute and get results
completed = await orchestrator.execute_workflow(workflow.id)
print(f"Workflow completed with {len(completed.aggregated_result.findings)} findings")
```

## 📁 Project Structure

```
raven/
├── main.py                           # 🎯 Main entry point
├── requirements.txt                  # 📦 Dependencies
├── README.md                        # 📚 This documentation
├── RESTRUCTURING_SUMMARY.md         # 📋 Recent changes summary
│
├── orchestrator/                    # 🎼 Application Logic Orchestrator
│   ├── __init__.py                 # 📦 Package exports
│   ├── main_orchestrator.py        # 🎭 Core orchestration logic
│   ├── analysis_coordinator.py     # 🔄 Analysis coordination
│   ├── result_aggregator.py       # 📊 Result aggregation
│   ├── workflow_manager.py        # ⏰ Workflow management
│   ├── cli.py                      # 💻 Command-line interface
│   ├── examples.py                 # 📝 Usage examples
│   ├── README.md                   # 📚 Detailed documentation
│   │
│   └── vulnerability_scanner/      # 🔍 System Analysis Component
│       ├── app.py                  # 🏠 Main scanner application
│       ├── cli.py                  # 💻 Scanner CLI
│       ├── examples.py             # 📝 Scanner examples
│       ├── requirements.txt        # 📦 Scanner dependencies
│       ├── setup.py               # ⚙️ Scanner setup
│       ├── config/                # ⚙️ Configuration
│       ├── core/                  # 🏗️ Core scanning logic
│       ├── models/                # 📊 Data models
│       └── utils/                 # 🔧 Utilities
│
└── exports/                        # 📁 Analysis results
```

## 🧩 Core Components

### 🎼 Application Logic Orchestrator
> **Primary Module** - Coordinates all security analysis activities

- **Purpose**: Central coordination layer for all analysis types
- **Features**: Workflow management, result aggregation, scheduling
- **Integration**: Seamlessly integrates System Analysis with placeholders for Code/Web Analysis
- **Status**: ✅ **Fully Implemented** with Pydantic v2 models

### 🔍 System Analysis (Vulnerability Scanner)
> **Fully Operational** - Network and system vulnerability scanning

- **Capabilities**: Network scanning, vulnerability detection, CVE enrichment
- **Technology**: Nmap integration, NIST NVD lookup, CVSS scoring
- **Outputs**: Port scans, vulnerability findings, risk assessments
- **Status**: ✅ **Production Ready**

### 💻 Code Analysis *(Integration Ready)*
> **Placeholder** - Static code analysis and security scanning

- **Purpose**: Source code security analysis, quality assessment
- **Planned Features**: Static analysis, dependency scanning, security rule validation
- **Integration Point**: `orchestrator/main_orchestrator.py:_execute_code_analysis()`
- **Status**: 🔄 **Awaiting Implementation by Code Analysis Team**

### 🌐 Web Analysis *(Integration Ready)*
> **Placeholder** - Web application security testing

- **Purpose**: Web application vulnerability assessment
- **Planned Features**: OWASP scanning, SSL analysis, security headers validation
- **Integration Point**: `orchestrator/main_orchestrator.py:_execute_web_analysis()`
- **Status**: 🔄 **Awaiting Implementation by Web Analysis Team**

## 🔥 Key Features

### ✅ **Production Ready**
- **Async Architecture**: Full asynchronous execution with comprehensive error handling
- **Pydantic v2 Models**: Runtime validation and automatic serialization
- **Workflow Management**: Template system, scheduling, and lifecycle management
- **Result Aggregation**: Unified reporting across all analysis types
- **CLI & API**: Both command-line and programmatic interfaces

### ✅ **Enterprise Features**
- **Scheduling**: Automated recurring scans with cron-like expressions
- **Priority Queuing**: Priority-based workflow execution
- **Performance Monitoring**: Execution metrics and performance analytics
- **Error Recovery**: Retry logic and graceful degradation
- **Export Formats**: JSON, HTML, CSV, and SARIF export support

### ✅ **Developer Friendly**
- **Type Safety**: Comprehensive type hints and runtime validation
- **Modular Design**: Clean separation of concerns and easy testing
- **Extensive Documentation**: Comprehensive guides and examples
- **Integration Ready**: Clear interfaces for additional orchestrators

## 🎯 Analysis Types

| Analysis Type | Status | Description | Integration |
|---------------|--------|-------------|-------------|
| **System Analysis** | ✅ **Active** | Network scanning, vulnerability detection | Fully integrated |
| **Code Analysis** | 🔄 **Ready** | Static code analysis, security scanning | Awaiting implementation |
| **Web Analysis** | 🔄 **Ready** | Web application security testing | Awaiting implementation |
| **Comprehensive** | ✅ **Active** | All available analysis types combined | Orchestrator manages |

## 📊 Workflow Templates

RAVEN includes built-in workflow templates:

| Template | Description | Analysis Types | Duration |
|----------|-------------|----------------|----------|
| **Quick Assessment** | Fast threat identification | System | ~5 minutes |
| **Vulnerability Assessment** | Standard vulnerability scan | System + Web* | ~15 minutes |
| **Comprehensive Audit** | Full security assessment | All types | ~30 minutes |
| **Compliance Scan** | Regulatory compliance check | All types | ~45 minutes |

*\*Web Analysis pending integration*

## 🚀 Usage Examples

### Command Line Interface

```bash
# System analysis with export
python main.py analyze scanme.nmap.org --type system --export json

# Create workflow from template
python main.py workflow create --template quick_assessment --target 192.168.1.1

# Schedule daily security scan
python main.py schedule --template vulnerability_assessment \
  --target production.example.com --frequency daily

# Check workflow status
python main.py status --workflow-id <workflow-id>

# List recent executions
python main.py history --limit 10
```

### Python API

```python
# Import orchestrator components
from orchestrator import (
    ApplicationLogicOrchestrator,
    WorkflowManager,
    ResultAggregator,
    AnalysisType,
    WorkflowPriority
)

# Quick convenience functions
from orchestrator import quick_analysis, comprehensive_analysis

# Simple analysis
result = await quick_analysis("example.com", AnalysisType.SYSTEM_ANALYSIS)

# Advanced workflow management
orchestrator = ApplicationLogicOrchestrator()
workflow_manager = WorkflowManager()

# Create comprehensive workflow
workflow = await orchestrator.create_workflow(
    target="secure.example.com",
    analysis_types=[AnalysisType.SYSTEM_ANALYSIS],  # More types when available
    workflow_name="Security Assessment",
    priority=WorkflowPriority.HIGH
)

# Execute and monitor
execution = await orchestrator.execute_workflow(workflow.id)
print(f"Found {len(execution.aggregated_result.findings)} security findings")

# Create scheduled workflow
scheduled = workflow_manager.schedule_workflow(
    template_id="vulnerability_assessment",
    target="api.example.com",
    schedule_expression="daily",
    parameters={'scan_type': 'comprehensive'}
)
```

### Result Processing

```python
from orchestrator import ResultAggregator, RiskLevel

aggregator = ResultAggregator()

# Process workflow results
report = await aggregator.aggregate_workflow_results(completed_workflow)

# Filter critical findings
critical_findings = [
    finding for finding in report.findings 
    if finding.severity == RiskLevel.CRITICAL
]

# Export in multiple formats
json_report = aggregator.export_report(report.id, "json")
html_report = aggregator.export_report(report.id, "html")
sarif_report = aggregator.export_report(report.id, "sarif")
```

## 🔧 Configuration

### Environment Setup

```bash
# Set up Python environment (recommended: Python 3.11+)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install with uv (faster)
pip install uv
uv sync

# Or with pip
pip install -r requirements.txt
```

### Dependencies

**Core Dependencies:**
- `pydantic>=2.0` - Data validation and serialization
- `aiofiles` - Async file operations
- `click` - Command-line interface
- `rich` - Rich text and progress bars

**System Analysis Dependencies:**
- `python-nmap` - Network scanning
- `requests` - HTTP client for API calls
- `beautifulsoup4` - HTML parsing

### Custom Configuration

```python
# Custom orchestrator settings
from orchestrator import ApplicationLogicOrchestrator

orchestrator = ApplicationLogicOrchestrator(
    max_concurrent_workflows=5,
    default_timeout_seconds=3600,
    enable_scheduler=True,
    result_retention_days=30
)
```

## 🔌 Integration Guide

### For Code Analysis Team

Replace the placeholder in `orchestrator/main_orchestrator.py`:

```python
# Current placeholder
self.code_analyzer = None  # Will be replaced with CodeAnalysisOrchestrator

# Target integration
self.code_analyzer = CodeAnalysisOrchestrator(settings)

# Implement the analysis method
async def _execute_code_analysis(self, task: AnalysisTask) -> Dict[str, Any]:
    return await self.code_analyzer.analyze_code(
        target=task.target,
        parameters=task.parameters
    )
```

### For Web Analysis Team

Replace the placeholder in `orchestrator/main_orchestrator.py`:

```python
# Current placeholder  
self.web_analyzer = None  # Will be replaced with WebAnalysisOrchestrator

# Target integration
self.web_analyzer = WebAnalysisOrchestrator(settings)

# Implement the analysis method
async def _execute_web_analysis(self, task: AnalysisTask) -> Dict[str, Any]:
    return await self.web_analyzer.analyze_web(
        target=task.target, 
        parameters=task.parameters
    )
```

### Expected Interface

Analysis orchestrators should implement:

```python
class AnalysisOrchestrator:
    async def analyze(self, target: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute analysis and return standardized results.
        
        Returns:
        {
            'findings': List[VulnerabilityFinding],
            'metadata': Dict[str, Any],
            'execution_time': float,
            'status': 'completed' | 'failed' | 'partial'
        }
        """
        pass
```

## 📈 Monitoring & Observability

### Performance Metrics

```python
from orchestrator import WorkflowManager

workflow_manager = WorkflowManager()
metrics = workflow_manager.get_performance_metrics()

print(f"Success Rate: {metrics['success_rate']:.1f}%")
print(f"Average Duration: {metrics['average_duration_seconds']:.1f}s")
print(f"Total Executions: {metrics['total_executions']}")
```

### Execution Monitoring

```bash
# Real-time workflow monitoring
python main.py monitor --follow

# Performance dashboard
python main.py dashboard

# Export metrics
python main.py metrics --export csv --timeframe 30d
```

## 🛠️ Development

### Running Tests

```bash
# Run all tests
python -m pytest

# Run with coverage
python -m pytest --cov=orchestrator

# Run specific test categories
python -m pytest tests/test_orchestrator.py
python -m pytest tests/test_vulnerability_scanner.py
```

### Code Quality

```bash
# Format code
black orchestrator/
isort orchestrator/

# Type checking
mypy orchestrator/

# Linting
pylint orchestrator/
```

### Contributing

1. **Fork the repository**
2. **Create feature branch**: `git checkout -b feature/amazing-feature`
3. **Make changes** and add tests
4. **Run quality checks**: `make lint test`
5. **Commit changes**: `git commit -m 'Add amazing feature'`
6. **Push to branch**: `git push origin feature/amazing-feature`
7. **Create Pull Request**

## 📚 Documentation

- **[Orchestrator Guide](orchestrator/README.md)** - Detailed orchestrator documentation
- **[Vulnerability Scanner Guide](orchestrator/vulnerability_scanner/README.md)** - Scanner-specific documentation
- **[API Reference](docs/api.md)** - Complete API documentation *(Coming Soon)*
- **[Examples](orchestrator/examples.py)** - Comprehensive usage examples

## 🔍 Recent Changes

See **[RESTRUCTURING_SUMMARY.md](RESTRUCTURING_SUMMARY.md)** for details on recent architectural changes:

- ✅ **Moved vulnerability scanner inside orchestrator**
- ✅ **Made orchestrator the main module**
- ✅ **Replaced all dataclasses with Pydantic v2**
- ✅ **Enhanced type safety and validation**
- ✅ **Unified CLI interface**

## 🆘 Support & Troubleshooting

### Common Issues

**Import Errors:**
```bash
# Ensure proper Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
python main.py --help
```

**Missing Dependencies:**
```bash
# Reinstall dependencies
uv sync --reinstall
# Or with pip
pip install -r requirements.txt --force-reinstall
```

**Nmap Permission Issues:**
```bash
# On Linux/macOS, may need sudo for some scans
sudo python main.py analyze 192.168.1.1 --type system
```

### Debug Mode

```bash
# Enable verbose logging
python main.py --verbose analyze target.com --type system

# Python debug mode
python -v main.py analyze target.com --type system
```

### Getting Help

```bash
# General help
python main.py --help

# Command-specific help
python main.py analyze --help
python main.py workflow --help
python main.py schedule --help
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **NIST National Vulnerability Database** - CVE data and scoring
- **Nmap Project** - Network scanning capabilities
- **OWASP** - Web security guidance and standards
- **Pydantic** - Data validation and serialization

---

## 🎯 Status Summary

| Component | Status | Description |
|-----------|--------|-------------|
| **Application Logic Orchestrator** | ✅ **Production Ready** | Core coordination and workflow management |
| **System Analysis** | ✅ **Production Ready** | Network scanning and vulnerability detection |
| **Result Aggregation** | ✅ **Production Ready** | Unified reporting and correlation |
| **Workflow Management** | ✅ **Production Ready** | Scheduling and lifecycle management |
| **CLI Interface** | ✅ **Production Ready** | Command-line interface |
| **API Interface** | ✅ **Production Ready** | Programmatic interface |
| **Code Analysis Integration** | 🔄 **Ready for Integration** | Awaiting Code Analysis orchestrator |
| **Web Analysis Integration** | 🔄 **Ready for Integration** | Awaiting Web Analysis orchestrator |

**RAVEN Security Platform is ready for production use with System Analysis, and prepared for seamless integration of Code and Web Analysis components.**