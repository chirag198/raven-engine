#!/usr/bin/env python3
"""
Example usage of the RAVEN Application Logic Orchestrator.
This demonstrates how to use the purple box (orchestration layer) that coordinates
between Code Analysis, Web Analysis, and System Analysis orchestrators.
"""

import asyncio
import sys
import os
from datetime import datetime

# Add the parent directory to the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orchestrator import (
    ApplicationLogicOrchestrator, 
    AnalysisType, 
    quick_analysis, 
    comprehensive_analysis,
    WorkflowManager, 
    WorkflowPriority,
    ResultAggregator
)


async def example_basic_orchestration():
    """Example of basic orchestration usage."""
    print("=" * 60)
    print("BASIC ORCHESTRATION EXAMPLE")
    print("=" * 60)
    
    # Create orchestrator instance
    orchestrator = ApplicationLogicOrchestrator()
    
    # Example target
    target = "scanme.nmap.org"
    
    print(f"Target: {target}")
    print("Creating workflow with System Analysis...")
    
    try:
        # Create a workflow with system analysis
        workflow = await orchestrator.create_workflow(
            target=target,
            analysis_types=[AnalysisType.SYSTEM_ANALYSIS],
            workflow_name=f"Basic Security Assessment of {target}"
        )
        
        print(f"Workflow created: {workflow.id}")
        print(f"Analysis types: {[at.value for at in workflow.analysis_types]}")
        
        # Execute the workflow
        print("\nExecuting workflow...")
        completed_workflow = await orchestrator.execute_workflow(workflow.id)
        
        print(f"Workflow completed with status: {completed_workflow.status.value}")
        
        if completed_workflow.aggregated_result:
            print("\nAggregated Results Summary:")
            summary = completed_workflow.aggregated_result.get('summary', {})
            print(f"  Total vulnerabilities: {summary.get('total_vulnerabilities', 0)}")
            print(f"  Critical issues: {summary.get('critical_issues', 0)}")
            print(f"  High issues: {summary.get('high_issues', 0)}")
            print(f"  Overall risk: {summary.get('overall_risk', 'Unknown')}")
        
    except Exception as e:
        print(f"Error: {e}")


async def example_comprehensive_orchestration():
    """Example of comprehensive orchestration with all analysis types."""
    print("\n" + "=" * 60)
    print("COMPREHENSIVE ORCHESTRATION EXAMPLE")
    print("=" * 60)
    
    orchestrator = ApplicationLogicOrchestrator()
    target = "testphp.vulnweb.com"
    
    print(f"Target: {target}")
    print("Creating comprehensive workflow...")
    
    try:
        # Create workflow with all analysis types
        workflow = await orchestrator.create_workflow(
            target=target,
            analysis_types=[
                AnalysisType.SYSTEM_ANALYSIS,
                AnalysisType.CODE_ANALYSIS,
                AnalysisType.WEB_ANALYSIS
            ],
            workflow_name=f"Comprehensive Security Audit of {target}"
        )
        
        print(f"Workflow created: {workflow.id}")
        print("Analysis types:")
        for at in workflow.analysis_types:
            print(f"  - {at.value}")
        
        # Show workflow status before execution
        status = orchestrator.get_workflow_status(workflow.id)
        print(f"\nInitial status: {status['status']}")
        print(f"Tasks: {len(status['tasks'])}")
        
        # Execute workflow
        print("\nExecuting comprehensive workflow...")
        completed_workflow = await orchestrator.execute_workflow(workflow.id)
        
        # Show final results
        print(f"\nWorkflow completed: {completed_workflow.status.value}")
        
        if completed_workflow.aggregated_result:
            results = completed_workflow.aggregated_result.get('results', {})
            print("\nResults by Analysis Type:")
            
            for analysis_type, result in results.items():
                print(f"\n{analysis_type.upper()}:")
                if analysis_type == 'system_analysis':
                    print(f"  Vulnerabilities found: {result.get('vulnerabilities_found', 0)}")
                    print(f"  Ports scanned: {result.get('ports_scanned', 0)}")
                    print(f"  Critical issues: {result.get('critical_issues', 0)}")
                elif analysis_type == 'code_analysis':
                    print(f"  Status: {result.get('status', 'Unknown')}")
                    print(f"  Message: {result.get('message', 'N/A')}")
                elif analysis_type == 'web_analysis':
                    print(f"  Status: {result.get('status', 'Unknown')}")
                    print(f"  Message: {result.get('message', 'N/A')}")
        
    except Exception as e:
        print(f"Error: {e}")


async def example_workflow_manager():
    """Example of using the Workflow Manager."""
    print("\n" + "=" * 60)
    print("WORKFLOW MANAGER EXAMPLE")
    print("=" * 60)
    
    # Create workflow manager
    workflow_manager = WorkflowManager()
    
    print("Available workflow templates:")
    templates = workflow_manager.list_templates()
    for template in templates:
        print(f"  - {template['name']} ({template['id']})")
        print(f"    Analysis types: {template['analysis_types']}")
        print(f"    Priority: {template['priority']}")
        print(f"    Est. duration: {template['estimated_duration']}s")
        print()
    
    # Create workflow from template
    target = "127.0.0.1"
    print(f"Creating workflow from template for target: {target}")
    
    try:
        # Use quick assessment template
        execution = await workflow_manager.create_workflow_from_template(
            template_id="quick_assessment",
            target=target,
            priority=WorkflowPriority.HIGH
        )
        
        print(f"Created execution: {execution.id}")
        print(f"Priority: {execution.priority.value}")
        print(f"Status: {execution.status.value}")
        
        # Execute workflow
        print("\nExecuting workflow from template...")
        completed_execution = await workflow_manager.execute_workflow(execution.id)
        
        print(f"Execution completed: {completed_execution.status.value}")
        
        # Get execution status
        status = workflow_manager.get_execution_status(execution.id)
        print(f"\nExecution Status:")
        print(f"  ID: {status['id']}")
        print(f"  Target: {status['target']}")
        print(f"  Status: {status['status']}")
        print(f"  Started: {status['started_at']}")
        print(f"  Completed: {status['completed_at']}")
        
    except Exception as e:
        print(f"Error: {e}")


async def example_result_aggregation():
    """Example of result aggregation."""
    print("\n" + "=" * 60)
    print("RESULT AGGREGATION EXAMPLE")
    print("=" * 60)
    
    orchestrator = ApplicationLogicOrchestrator()
    aggregator = ResultAggregator()
    
    target = "scanme.nmap.org"
    
    try:
        # Create and execute workflow
        workflow = await orchestrator.create_workflow(
            target=target,
            analysis_types=[AnalysisType.SYSTEM_ANALYSIS],
            workflow_name=f"Aggregation Example - {target}"
        )
        
        completed_workflow = await orchestrator.execute_workflow(workflow.id)
        
        # Aggregate results
        print("Aggregating workflow results...")
        aggregated_report = await aggregator.aggregate_workflow_results(completed_workflow)
        
        print(f"\nAggregated Report: {aggregated_report.id}")
        print(f"Scope: {aggregated_report.scope.value}")
        print(f"Targets: {aggregated_report.targets}")
        print(f"Analysis types: {[at.value for at in aggregated_report.analysis_types]}")
        print(f"Total findings: {len(aggregated_report.findings)}")
        
        print(f"\nRisk Summary:")
        for severity, count in aggregated_report.risk_summary.items():
            if count > 0:
                print(f"  {severity.title()}: {count}")
        
        print(f"\nExecutive Summary:")
        print(aggregated_report.executive_summary)
        
        print(f"\nRecommendations:")
        for i, rec in enumerate(aggregated_report.recommendations, 1):
            print(f"  {i}. {rec}")
        
        # Export report
        json_report = aggregator.export_report(aggregated_report.id, "json")
        print(f"\nExported JSON report (first 500 chars):")
        print(json_report[:500] + "..." if len(json_report) > 500 else json_report)
        
    except Exception as e:
        print(f"Error: {e}")


async def example_convenience_functions():
    """Example of convenience functions."""
    print("\n" + "=" * 60)
    print("CONVENIENCE FUNCTIONS EXAMPLE")
    print("=" * 60)
    
    target = "scanme.nmap.org"
    
    try:
        # Quick analysis
        print(f"Performing quick analysis of {target}...")
        quick_result = await quick_analysis(target, AnalysisType.SYSTEM_ANALYSIS)
        
        print("Quick Analysis Results:")
        if quick_result:
            summary = quick_result.get('summary', {})
            print(f"  Total vulnerabilities: {summary.get('total_vulnerabilities', 0)}")
            print(f"  Overall risk: {summary.get('overall_risk', 'Unknown')}")
        
        # Comprehensive analysis
        print(f"\nPerforming comprehensive analysis of {target}...")
        comp_result = await comprehensive_analysis(target)
        
        print("Comprehensive Analysis Results:")
        if comp_result:
            summary = comp_result.get('summary', {})
            print(f"  Total vulnerabilities: {summary.get('total_vulnerabilities', 0)}")
            print(f"  Critical issues: {summary.get('critical_issues', 0)}")
            print(f"  High issues: {summary.get('high_issues', 0)}")
            print(f"  Overall risk: {summary.get('overall_risk', 'Unknown')}")
            
            results = comp_result.get('results', {})
            print(f"  Analysis types completed: {list(results.keys())}")
        
    except Exception as e:
        print(f"Error: {e}")


async def example_scheduling():
    """Example of workflow scheduling."""
    print("\n" + "=" * 60)
    print("WORKFLOW SCHEDULING EXAMPLE")
    print("=" * 60)
    
    workflow_manager = WorkflowManager()
    
    target = "testphp.vulnweb.com"
    
    try:
        # Schedule a daily vulnerability assessment
        print(f"Scheduling daily vulnerability assessment for {target}...")
        
        scheduled = workflow_manager.schedule_workflow(
            template_id="vulnerability_assessment",
            target=target,
            schedule_expression="daily",
            parameters={
                'scan_type': 'vuln',
                'enable_enrichment': True
            }
        )
        
        print(f"Scheduled workflow: {scheduled.id}")
        print(f"Template: {scheduled.template_id}")
        print(f"Schedule: {scheduled.schedule_expression}")
        print(f"Next execution: {scheduled.next_execution}")
        print(f"Enabled: {scheduled.enabled}")
        
        # List all scheduled workflows
        print("\nAll scheduled workflows:")
        scheduled_list = workflow_manager.list_scheduled_workflows()
        for sched in scheduled_list:
            print(f"  - {sched['id']}: {sched['target']} ({sched['schedule_expression']})")
            print(f"    Next: {sched['next_execution']}")
        
        # Get performance metrics
        print("\nWorkflow Manager Performance Metrics:")
        metrics = workflow_manager.get_performance_metrics()
        for key, value in metrics.items():
            print(f"  {key}: {value}")
        
    except Exception as e:
        print(f"Error: {e}")


async def main():
    """Run all orchestrator examples."""
    print("RAVEN Application Logic Orchestrator Examples")
    print("=" * 60)
    print("This demonstrates the purple box (orchestration layer) that coordinates")
    print("between Code Analysis, Web Analysis, and System Analysis orchestrators.")
    print("=" * 60)
    
    try:
        # Run examples
        await example_basic_orchestration()
        await example_comprehensive_orchestration()
        await example_workflow_manager()
        await example_result_aggregation()
        await example_convenience_functions()
        await example_scheduling()
        
        print("\n" + "=" * 60)
        print("All orchestrator examples completed successfully!")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\nExamples interrupted by user")
    except Exception as e:
        print(f"\nExample execution failed: {e}")


if __name__ == "__main__":
    asyncio.run(main())