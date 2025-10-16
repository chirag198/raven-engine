"""
Analysis Coordinator

This module coordinates the execution of different analysis types and manages
their interdependencies and scheduling.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Set
from enum import Enum
from pydantic import BaseModel, Field
from .main_orchestrator import AnalysisType, AnalysisTask, AnalysisStatus


class CoordinationStrategy(Enum):
    """Strategies for coordinating analysis execution."""
    SEQUENTIAL = "sequential"      # Run analyses one after another
    PARALLEL = "parallel"          # Run analyses concurrently
    CONDITIONAL = "conditional"    # Run based on conditions/dependencies
    PRIORITY = "priority"          # Run based on priority order


class AnalysisDependency(BaseModel):
    """Represents a dependency between analysis tasks."""
    source_type: AnalysisType
    target_type: AnalysisType
    condition: str  # e.g., "on_completion", "on_failure", "if_vulnerabilities_found"
    required: bool = True

    class Config:
        arbitrary_types_allowed = True


class AnalysisCoordinator:
    """
    Coordinates the execution of multiple analysis types with dependency management.
    
    This class handles:
    - Task scheduling and prioritization
    - Dependency resolution
    - Resource allocation
    - Progress monitoring
    - Error handling and recovery
    """
    
    def __init__(self):
        """Initialize the Analysis Coordinator."""
        self.logger = logging.getLogger(__name__)
        
        # Coordination configuration
        self.strategy = CoordinationStrategy.SEQUENTIAL
        self.max_concurrent_analyses = 3
        self.dependencies: List[AnalysisDependency] = []
        
        # Runtime state
        self.running_tasks: Set[str] = set()
        self.completed_tasks: Set[str] = set()
        self.failed_tasks: Set[str] = set()
        
        # Default dependencies
        self._setup_default_dependencies()
    
    def _setup_default_dependencies(self):
        """Set up default analysis dependencies."""
        # System analysis often informs web analysis (discover web services)
        self.dependencies.append(
            AnalysisDependency(
                source_type=AnalysisType.SYSTEM_ANALYSIS,
                target_type=AnalysisType.WEB_ANALYSIS,
                condition="on_web_services_found",
                required=False
            )
        )
        
        # Code analysis can inform web analysis (API endpoints)
        self.dependencies.append(
            AnalysisDependency(
                source_type=AnalysisType.CODE_ANALYSIS,
                target_type=AnalysisType.WEB_ANALYSIS,
                condition="on_endpoints_discovered",
                required=False
            )
        )
    
    async def coordinate_analyses(self, tasks: List[AnalysisTask]) -> List[AnalysisTask]:
        """
        Coordinate the execution of multiple analysis tasks.
        
        Args:
            tasks: List of analysis tasks to coordinate
            
        Returns:
            List of completed tasks
        """
        self.logger.info(f"Coordinating {len(tasks)} analysis tasks with strategy: {self.strategy.value}")
        
        if self.strategy == CoordinationStrategy.SEQUENTIAL:
            return await self._execute_sequential(tasks)
        elif self.strategy == CoordinationStrategy.PARALLEL:
            return await self._execute_parallel(tasks)
        elif self.strategy == CoordinationStrategy.CONDITIONAL:
            return await self._execute_conditional(tasks)
        elif self.strategy == CoordinationStrategy.PRIORITY:
            return await self._execute_priority_based(tasks)
        else:
            raise ValueError(f"Unknown coordination strategy: {self.strategy}")
    
    async def _execute_sequential(self, tasks: List[AnalysisTask]) -> List[AnalysisTask]:
        """Execute tasks sequentially."""
        ordered_tasks = self._order_tasks_by_priority(tasks)
        
        for task in ordered_tasks:
            self.logger.info(f"Starting sequential execution of {task.analysis_type.value}")
            self.running_tasks.add(task.id)
            
            try:
                # Task execution would be delegated to the main orchestrator
                # This is a coordination layer, not the execution layer
                await self._wait_for_task_completion(task)
                self.completed_tasks.add(task.id)
                self.running_tasks.discard(task.id)
                
            except Exception as e:
                self.logger.error(f"Task {task.id} failed: {str(e)}")
                self.failed_tasks.add(task.id)
                self.running_tasks.discard(task.id)
                
                # Decide whether to continue or stop based on task criticality
                if self._is_critical_task(task):
                    self.logger.error("Critical task failed, stopping sequential execution")
                    break
        
        return tasks
    
    async def _execute_parallel(self, tasks: List[AnalysisTask]) -> List[AnalysisTask]:
        """Execute tasks in parallel with concurrency limits."""
        semaphore = asyncio.Semaphore(self.max_concurrent_analyses)
        
        async def execute_with_semaphore(task: AnalysisTask):
            async with semaphore:
                self.running_tasks.add(task.id)
                try:
                    await self._wait_for_task_completion(task)
                    self.completed_tasks.add(task.id)
                except Exception as e:
                    self.logger.error(f"Task {task.id} failed: {str(e)}")
                    self.failed_tasks.add(task.id)
                finally:
                    self.running_tasks.discard(task.id)
        
        # Execute all tasks concurrently
        await asyncio.gather(*[execute_with_semaphore(task) for task in tasks], return_exceptions=True)
        
        return tasks
    
    async def _execute_conditional(self, tasks: List[AnalysisTask]) -> List[AnalysisTask]:
        """Execute tasks based on conditional dependencies."""
        remaining_tasks = tasks.copy()
        completed_tasks = []
        
        while remaining_tasks:
            # Find tasks that can be executed (dependencies satisfied)
            ready_tasks = []
            for task in remaining_tasks:
                if self._are_dependencies_satisfied(task, completed_tasks):
                    ready_tasks.append(task)
            
            if not ready_tasks:
                # Check for circular dependencies or unresolvable conditions
                self.logger.warning("No tasks ready for execution - possible circular dependency")
                break
            
            # Execute ready tasks in parallel
            await self._execute_parallel(ready_tasks)
            
            # Move completed tasks
            for task in ready_tasks:
                remaining_tasks.remove(task)
                completed_tasks.append(task)
        
        return tasks
    
    async def _execute_priority_based(self, tasks: List[AnalysisTask]) -> List[AnalysisTask]:
        """Execute tasks based on priority order."""
        prioritized_tasks = self._order_tasks_by_priority(tasks)
        
        # Use sequential execution for priority-based approach
        return await self._execute_sequential(prioritized_tasks)
    
    def _order_tasks_by_priority(self, tasks: List[AnalysisTask]) -> List[AnalysisTask]:
        """Order tasks by priority (system -> code -> web)."""
        priority_order = {
            AnalysisType.SYSTEM_ANALYSIS: 1,
            AnalysisType.CODE_ANALYSIS: 2,
            AnalysisType.WEB_ANALYSIS: 3,
            AnalysisType.COMPREHENSIVE: 0  # Highest priority
        }
        
        return sorted(tasks, key=lambda t: priority_order.get(t.analysis_type, 999))
    
    def _are_dependencies_satisfied(self, task: AnalysisTask, completed_tasks: List[AnalysisTask]) -> bool:
        """Check if task dependencies are satisfied."""
        task_dependencies = [dep for dep in self.dependencies if dep.target_type == task.analysis_type]
        
        for dependency in task_dependencies:
            if dependency.required:
                # Check if required dependency is completed
                required_completed = any(
                    t.analysis_type == dependency.source_type and t.status == AnalysisStatus.COMPLETED
                    for t in completed_tasks
                )
                if not required_completed:
                    return False
            
            # Check condition-based dependencies
            if dependency.condition and not self._evaluate_dependency_condition(dependency, completed_tasks):
                if dependency.required:
                    return False
        
        return True
    
    def _evaluate_dependency_condition(self, dependency: AnalysisDependency, completed_tasks: List[AnalysisTask]) -> bool:
        """Evaluate whether a dependency condition is met."""
        source_tasks = [t for t in completed_tasks if t.analysis_type == dependency.source_type]
        
        if not source_tasks:
            return False
        
        source_task = source_tasks[0]  # Take the first completed task of this type
        
        if dependency.condition == "on_completion":
            return source_task.status == AnalysisStatus.COMPLETED
        elif dependency.condition == "on_failure":
            return source_task.status == AnalysisStatus.FAILED
        elif dependency.condition == "on_web_services_found":
            # Check if system analysis found web services
            return self._has_web_services(source_task)
        elif dependency.condition == "on_endpoints_discovered":
            # Check if code analysis discovered API endpoints
            return self._has_api_endpoints(source_task)
        else:
            self.logger.warning(f"Unknown dependency condition: {dependency.condition}")
            return True
    
    def _has_web_services(self, task: AnalysisTask) -> bool:
        """Check if system analysis found web services."""
        if not task.result:
            return False
        
        # Look for common web ports in the results
        findings = task.result.get('findings', [])
        web_ports = {80, 443, 8080, 8443, 3000, 5000, 8000}
        
        for finding in findings:
            if isinstance(finding, dict) and finding.get('port') in web_ports:
                return True
        
        return False
    
    def _has_api_endpoints(self, task: AnalysisTask) -> bool:
        """Check if code analysis discovered API endpoints."""
        if not task.result:
            return False
        
        # This would be implemented based on code analysis results
        # For now, return True as placeholder
        return True
    
    def _is_critical_task(self, task: AnalysisTask) -> bool:
        """Determine if a task is critical for the overall analysis."""
        # System analysis is usually critical
        return task.analysis_type == AnalysisType.SYSTEM_ANALYSIS
    
    async def _wait_for_task_completion(self, task: AnalysisTask):
        """Wait for a task to complete (placeholder for actual execution)."""
        # This would typically delegate to the main orchestrator
        # For now, simulate task execution time
        execution_times = {
            AnalysisType.SYSTEM_ANALYSIS: 5,
            AnalysisType.CODE_ANALYSIS: 10,
            AnalysisType.WEB_ANALYSIS: 15,
            AnalysisType.COMPREHENSIVE: 20
        }
        
        wait_time = execution_times.get(task.analysis_type, 5)
        await asyncio.sleep(wait_time)
        
        # Simulate task completion
        task.status = AnalysisStatus.COMPLETED
        task.completed_at = datetime.now()
        task.progress = 100.0
    
    def set_coordination_strategy(self, strategy: CoordinationStrategy):
        """Set the coordination strategy."""
        self.strategy = strategy
        self.logger.info(f"Coordination strategy set to: {strategy.value}")
    
    def add_dependency(self, dependency: AnalysisDependency):
        """Add a custom dependency."""
        self.dependencies.append(dependency)
        self.logger.info(f"Added dependency: {dependency.source_type.value} -> {dependency.target_type.value}")
    
    def get_execution_plan(self, tasks: List[AnalysisTask]) -> Dict[str, Any]:
        """Get the execution plan for given tasks."""
        ordered_tasks = self._order_tasks_by_priority(tasks)
        
        plan = {
            'strategy': self.strategy.value,
            'total_tasks': len(tasks),
            'execution_order': [
                {
                    'task_id': task.id,
                    'analysis_type': task.analysis_type.value,
                    'target': task.target,
                    'dependencies': [
                        dep.source_type.value for dep in self.dependencies 
                        if dep.target_type == task.analysis_type and dep.required
                    ]
                }
                for task in ordered_tasks
            ],
            'estimated_duration': self._estimate_total_duration(tasks),
            'parallelization_possible': self.strategy in [CoordinationStrategy.PARALLEL, CoordinationStrategy.CONDITIONAL]
        }
        
        return plan
    
    def _estimate_total_duration(self, tasks: List[AnalysisTask]) -> int:
        """Estimate total execution duration in seconds."""
        base_durations = {
            AnalysisType.SYSTEM_ANALYSIS: 300,    # 5 minutes
            AnalysisType.CODE_ANALYSIS: 600,      # 10 minutes
            AnalysisType.WEB_ANALYSIS: 900,       # 15 minutes
            AnalysisType.COMPREHENSIVE: 1200      # 20 minutes
        }
        
        if self.strategy == CoordinationStrategy.PARALLEL:
            # Return the duration of the longest task
            return max(base_durations.get(task.analysis_type, 300) for task in tasks)
        else:
            # Return sum of all task durations
            return sum(base_durations.get(task.analysis_type, 300) for task in tasks)
    
    def get_coordination_status(self) -> Dict[str, Any]:
        """Get current coordination status."""
        return {
            'strategy': self.strategy.value,
            'running_tasks': len(self.running_tasks),
            'completed_tasks': len(self.completed_tasks),
            'failed_tasks': len(self.failed_tasks),
            'max_concurrent': self.max_concurrent_analyses,
            'dependencies_configured': len(self.dependencies)
        }