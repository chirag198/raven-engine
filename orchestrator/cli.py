#!/usr/bin/env python3
"""
Command-line interface for the RAVEN Application Logic Orchestrator.
This provides CLI access to the purple box orchestration layer.
"""

import argparse
import asyncio
import sys
import os
import json
from datetime import datetime

# Add the parent directory to the path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orchestrator import (
    ApplicationLogicOrchestrator, 
    AnalysisType,
    WorkflowManager, 
    WorkflowPriority,
    ResultAggregator
)


async def command_create_workflow(args):
    """Create and execute a workflow."""
    orchestrator = ApplicationLogicOrchestrator()
    
    # Parse analysis types
    analysis_types = []
    for at_str in args.analysis_types:
        try:
            analysis_types.append(AnalysisType(at_str))
        except ValueError:
            print(f"Invalid analysis type: {at_str}")
            return 1
    
    try:
        # Create workflow
        workflow = await orchestrator.create_workflow(
            target=args.target,
            analysis_types=analysis_types,
            workflow_name=args.name
        )
        
        if not args.quiet:
            print(f"Created workflow: {workflow.id}")
            print(f"Target: {workflow.target}")
            print(f"Analysis types: {[at.value for at in workflow.analysis_types]}")
            print("-" * 50)
        
        # Execute workflow
        if not args.quiet:
            print("Executing workflow...")
        
        completed_workflow = await orchestrator.execute_workflow(workflow.id)
        
        # Show results
        if not args.quiet:
            print(f"Workflow completed: {completed_workflow.status.value}")
            
            if completed_workflow.aggregated_result:
                summary = completed_workflow.aggregated_result.get('summary', {})
                print(f"\nResults Summary:")
                print(f"  Total vulnerabilities: {summary.get('total_vulnerabilities', 0)}")
                print(f"  Critical issues: {summary.get('critical_issues', 0)}")
                print(f"  High issues: {summary.get('high_issues', 0)}")
                print(f"  Overall risk: {summary.get('overall_risk', 'Unknown')}")
        else:
            # Quiet mode - minimal output
            if completed_workflow.aggregated_result:
                summary = completed_workflow.aggregated_result.get('summary', {})
                print(f"{args.target}: {summary.get('total_vulnerabilities', 0)} vulnerabilities, "
                      f"risk: {summary.get('overall_risk', 'Unknown')}")
        
        # Export results if requested
        if args.export:
            aggregator = ResultAggregator()
            report = await aggregator.aggregate_workflow_results(completed_workflow)
            exported = aggregator.export_report(report.id, args.export)
            
            if args.export == "json":
                # Save to file
                filename = f"orchestrator_report_{workflow.id}.json"
                with open(filename, 'w') as f:
                    f.write(exported)
                if not args.quiet:
                    print(f"Report exported to: {filename}")
                else:
                    print(f"Exported: {filename}")
        
        # Return appropriate exit code based on risk level
        if completed_workflow.aggregated_result:
            summary = completed_workflow.aggregated_result.get('summary', {})
            risk = summary.get('overall_risk', 'LOW')
            
            if risk == 'CRITICAL':
                return 3
            elif risk == 'HIGH':
                return 2
            elif risk == 'MEDIUM':
                return 1
            else:
                return 0
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


async def command_workflow_manager(args):
    """Workflow manager commands."""
    workflow_manager = WorkflowManager()
    
    try:
        if args.action == "list-templates":
            templates = workflow_manager.list_templates()
            if args.format == "json":
                print(json.dumps(templates, indent=2))
            else:
                print("Available Workflow Templates:")
                print("-" * 40)
                for template in templates:
                    print(f"ID: {template['id']}")
                    print(f"Name: {template['name']}")
                    print(f"Description: {template['description']}")
                    print(f"Analysis Types: {', '.join(template['analysis_types'])}")
                    print(f"Priority: {template['priority']}")
                    print(f"Est. Duration: {template['estimated_duration']}s")
                    print(f"Tags: {', '.join(template['tags'])}")
                    print("-" * 40)
        
        elif args.action == "create-from-template":
            if not args.template_id or not args.target:
                print("Error: --template-id and --target are required for create-from-template")
                return 1
            
            execution = await workflow_manager.create_workflow_from_template(
                template_id=args.template_id,
                target=args.target,
                priority=WorkflowPriority(args.priority) if args.priority else None
            )
            
            if not args.quiet:
                print(f"Created workflow execution: {execution.id}")
                print(f"Template: {execution.template_id}")
                print(f"Target: {execution.target}")
                print(f"Priority: {execution.priority.value}")
            
            # Execute if requested
            if not args.no_execute:
                if not args.quiet:
                    print("Executing workflow...")
                
                completed = await workflow_manager.execute_workflow(execution.id)
                
                if not args.quiet:
                    print(f"Execution completed: {completed.status.value}")
                    
                    if completed.error_message:
                        print(f"Error: {completed.error_message}")
        
        elif args.action == "list-executions":
            executions = workflow_manager.list_executions(limit=args.limit or 20)
            if args.format == "json":
                print(json.dumps(executions, indent=2))
            else:
                print("Recent Workflow Executions:")
                print("-" * 60)
                for execution in executions:
                    print(f"ID: {execution['id'][:8]}...")
                    print(f"Target: {execution['target']}")
                    print(f"Template: {execution['template_id']}")
                    print(f"Status: {execution['status']}")
                    print(f"Started: {execution['started_at']}")
                    print("-" * 60)
        
        elif args.action == "schedule":
            if not all([args.template_id, args.target, args.schedule]):
                print("Error: --template-id, --target, and --schedule are required for schedule")
                return 1
            
            scheduled = workflow_manager.schedule_workflow(
                template_id=args.template_id,
                target=args.target,
                schedule_expression=args.schedule
            )
            
            print(f"Scheduled workflow: {scheduled.id}")
            print(f"Template: {scheduled.template_id}")
            print(f"Target: {scheduled.target}")
            print(f"Schedule: {scheduled.schedule_expression}")
            print(f"Next execution: {scheduled.next_execution}")
        
        elif args.action == "metrics":
            metrics = workflow_manager.get_performance_metrics()
            if args.format == "json":
                print(json.dumps(metrics, indent=2))
            else:
                print("Workflow Manager Metrics:")
                print("-" * 30)
                for key, value in metrics.items():
                    print(f"{key}: {value}")
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


async def command_status(args):
    """Get status of workflows or executions."""
    try:
        if args.workflow_id:
            orchestrator = ApplicationLogicOrchestrator()
            status = orchestrator.get_workflow_status(args.workflow_id)
            
            if args.format == "json":
                print(json.dumps(status, indent=2))
            else:
                print(f"Workflow Status: {args.workflow_id}")
                print("-" * 40)
                print(f"Name: {status['name']}")
                print(f"Target: {status['target']}")
                print(f"Status: {status['status']}")
                print(f"Progress: {status['progress']:.1f}%")
                print(f"Created: {status['created_at']}")
                print(f"Started: {status['started_at']}")
                print(f"Completed: {status['completed_at']}")
                
                print(f"\nTasks:")
                for task in status['tasks']:
                    print(f"  - {task['type']}: {task['status']} ({task['progress']:.1f}%)")
                    if task['error']:
                        print(f"    Error: {task['error']}")
        
        elif args.execution_id:
            workflow_manager = WorkflowManager()
            status = workflow_manager.get_execution_status(args.execution_id)
            
            if args.format == "json":
                print(json.dumps(status, indent=2))
            else:
                print(f"Execution Status: {args.execution_id}")
                print("-" * 40)
                print(f"Target: {status['target']}")
                print(f"Template: {status['template_id']}")
                print(f"Status: {status['status']}")
                print(f"Priority: {status['priority']}")
                print(f"Started: {status['started_at']}")
                print(f"Completed: {status['completed_at']}")
                print(f"Retries: {status['retry_count']}")
                
                if status['error_message']:
                    print(f"Error: {status['error_message']}")
        
        else:
            print("Error: Either --workflow-id or --execution-id is required")
            return 1
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="RAVEN Application Logic Orchestrator - Command Line Interface",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Create and execute a system analysis workflow
  %(prog)s create 192.168.1.1 system_analysis

  # Comprehensive analysis with all types
  %(prog)s create example.com system_analysis code_analysis web_analysis

  # Create workflow from template
  %(prog)s workflow create-from-template --template-id quick_assessment --target 10.0.0.1

  # List available templates
  %(prog)s workflow list-templates

  # Schedule recurring workflow
  %(prog)s workflow schedule --template-id vulnerability_assessment --target example.com --schedule daily

  # Get workflow status
  %(prog)s status --workflow-id 12345678-1234-5678-9abc-123456789abc
        """
    )
    
    # Global options
    parser.add_argument('--quiet', action='store_true', help='Minimal output')
    parser.add_argument('--format', choices=['text', 'json'], default='text', help='Output format')
    
    # Subcommands
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Create workflow command
    create_parser = subparsers.add_parser('create', help='Create and execute workflow')
    create_parser.add_argument('target', help='Target to analyze (IP address, hostname, etc.)')
    create_parser.add_argument('analysis_types', nargs='+', 
                              choices=['system_analysis', 'code_analysis', 'web_analysis', 'comprehensive'],
                              help='Analysis types to perform')
    create_parser.add_argument('--name', help='Workflow name')
    create_parser.add_argument('--export', choices=['json'], help='Export format')
    
    # Workflow manager command
    workflow_parser = subparsers.add_parser('workflow', help='Workflow management')
    workflow_parser.add_argument('action', 
                                choices=['list-templates', 'create-from-template', 'list-executions', 'schedule', 'metrics'],
                                help='Workflow action')
    workflow_parser.add_argument('--template-id', help='Template ID')
    workflow_parser.add_argument('--target', help='Target for analysis')
    workflow_parser.add_argument('--priority', type=int, choices=[1,2,3,4,5], help='Priority (1=critical, 5=background)')
    workflow_parser.add_argument('--schedule', help='Schedule expression (e.g., daily, hourly)')
    workflow_parser.add_argument('--limit', type=int, help='Limit number of results')
    workflow_parser.add_argument('--no-execute', action='store_true', help='Create but do not execute')
    
    # Status command
    status_parser = subparsers.add_parser('status', help='Get workflow or execution status')
    status_parser.add_argument('--workflow-id', help='Workflow ID')
    status_parser.add_argument('--execution-id', help='Execution ID')
    
    # Parse arguments
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    try:
        # Run appropriate command
        if args.command == 'create':
            return asyncio.run(command_create_workflow(args))
        elif args.command == 'workflow':
            return asyncio.run(command_workflow_manager(args))
        elif args.command == 'status':
            return asyncio.run(command_status(args))
        else:
            print(f"Unknown command: {args.command}")
            return 1
            
    except KeyboardInterrupt:
        print("\nOperation interrupted by user", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())