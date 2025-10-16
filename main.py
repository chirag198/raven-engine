#!/usr/bin/env python3
"""
RAVEN Security Platform - Main Entry Point

This is the main entry point for the RAVEN Security Platform's
Application Logic Orchestrator.
"""

import sys
import os
import asyncio
import argparse

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from orchestrator import (
    ApplicationLogicOrchestrator,
    WorkflowManager, 
    AnalysisType,
    WorkflowPriority,
    quick_analysis,
    comprehensive_analysis
)


async def main():
    """Main entry point for RAVEN Security Platform."""
    parser = argparse.ArgumentParser(
        description="RAVEN Security Platform - Application Logic Orchestrator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Quick system analysis
  python main.py analyze 192.168.1.1 --type system

  # Comprehensive analysis with all types
  python main.py analyze example.com --type comprehensive

  # Create workflow from template
  python main.py workflow --template quick_assessment --target 10.0.0.1

  # List available templates
  python main.py templates

  # Schedule recurring scan
  python main.py schedule --template vulnerability_assessment --target example.com --frequency daily

For detailed usage, see: python orchestrator/cli.py --help
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Perform security analysis')
    analyze_parser.add_argument('target', help='Target to analyze (IP, hostname, etc.)')
    analyze_parser.add_argument('--type', choices=['system', 'code', 'web', 'comprehensive'], 
                               default='system', help='Analysis type')
    analyze_parser.add_argument('--export', choices=['json'], help='Export results')
    analyze_parser.add_argument('--quiet', action='store_true', help='Minimal output')
    
    # Workflow command
    workflow_parser = subparsers.add_parser('workflow', help='Create workflow from template')
    workflow_parser.add_argument('--template', required=True, help='Template ID')
    workflow_parser.add_argument('--target', required=True, help='Target for analysis')
    workflow_parser.add_argument('--priority', type=int, choices=[1,2,3,4,5], help='Priority')
    
    # Templates command
    templates_parser = subparsers.add_parser('templates', help='List available templates')
    
    # Schedule command
    schedule_parser = subparsers.add_parser('schedule', help='Schedule recurring analysis')
    schedule_parser.add_argument('--template', required=True, help='Template ID')
    schedule_parser.add_argument('--target', required=True, help='Target for analysis')
    schedule_parser.add_argument('--frequency', required=True, 
                                choices=['hourly', 'daily', 'weekly'], help='Schedule frequency')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    try:
        if args.command == 'analyze':
            return await handle_analyze(args)
        elif args.command == 'workflow':
            return await handle_workflow(args)
        elif args.command == 'templates':
            return await handle_templates(args)
        elif args.command == 'schedule':
            return await handle_schedule(args)
        else:
            print(f"Unknown command: {args.command}")
            return 1
            
    except KeyboardInterrupt:
        print("\nOperation interrupted by user")
        return 130
    except Exception as e:
        print(f"Error: {e}")
        return 1


async def handle_analyze(args):
    """Handle analyze command."""
    target = args.target
    analysis_type = args.type
    
    if not args.quiet:
        print(f"RAVEN Security Platform")
        print(f"Analyzing target: {target}")
        print(f"Analysis type: {analysis_type}")
        print("-" * 50)
    
    try:
        if analysis_type == 'comprehensive':
            result = await comprehensive_analysis(target)
        else:
            # Map string to enum
            type_map = {
                'system': AnalysisType.SYSTEM_ANALYSIS,
                'code': AnalysisType.CODE_ANALYSIS,
                'web': AnalysisType.WEB_ANALYSIS
            }
            result = await quick_analysis(target, type_map[analysis_type])
        
        if result:
            summary = result.get('summary', {})
            if not args.quiet:
                print(f"\nAnalysis Results:")
                print(f"  Total vulnerabilities: {summary.get('total_vulnerabilities', 0)}")
                print(f"  Critical issues: {summary.get('critical_issues', 0)}")
                print(f"  High issues: {summary.get('high_issues', 0)}")
                print(f"  Overall risk: {summary.get('overall_risk', 'Unknown')}")
            else:
                print(f"{target}: {summary.get('total_vulnerabilities', 0)} vulnerabilities, "
                      f"risk: {summary.get('overall_risk', 'Unknown')}")
            
            # Export if requested
            if args.export == 'json':
                import json
                filename = f"raven_analysis_{target.replace(':', '_').replace('/', '_')}.json"
                with open(filename, 'w') as f:
                    json.dump(result, f, indent=2, default=str)
                print(f"Results exported to: {filename}")
        
        return 0
        
    except Exception as e:
        print(f"Analysis failed: {e}")
        return 1


async def handle_workflow(args):
    """Handle workflow command."""
    workflow_manager = WorkflowManager()
    
    try:
        priority = WorkflowPriority(args.priority) if args.priority else None
        
        execution = await workflow_manager.create_workflow_from_template(
            template_id=args.template,
            target=args.target,
            priority=priority
        )
        
        print(f"Created workflow execution: {execution.id}")
        print(f"Template: {execution.template_id}")
        print(f"Target: {execution.target}")
        print(f"Priority: {execution.priority.value}")
        
        print("\nExecuting workflow...")
        completed = await workflow_manager.execute_workflow(execution.id)
        
        print(f"Execution completed: {completed.status.value}")
        
        if completed.error_message:
            print(f"Error: {completed.error_message}")
            return 1
        
        return 0
        
    except Exception as e:
        print(f"Workflow execution failed: {e}")
        return 1


async def handle_templates(args):
    """Handle templates command."""
    workflow_manager = WorkflowManager()
    
    templates = workflow_manager.list_templates()
    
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
    
    return 0


async def handle_schedule(args):
    """Handle schedule command."""
    workflow_manager = WorkflowManager()
    
    try:
        scheduled = workflow_manager.schedule_workflow(
            template_id=args.template,
            target=args.target,
            schedule_expression=args.frequency
        )
        
        print(f"Scheduled workflow: {scheduled.id}")
        print(f"Template: {scheduled.template_id}")
        print(f"Target: {scheduled.target}")
        print(f"Frequency: {scheduled.schedule_expression}")
        print(f"Next execution: {scheduled.next_execution}")
        
        # Start scheduler if not running
        if not workflow_manager.scheduler_running:
            workflow_manager.start_scheduler()
            print("Scheduler started")
        
        return 0
        
    except Exception as e:
        print(f"Scheduling failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))