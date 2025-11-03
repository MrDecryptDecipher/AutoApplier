"""
⏰ AutoApplier-X Scheduler Engine
Advanced task scheduling and multi-agent orchestration
"""

import asyncio
import json
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
import structlog
from .task_manager import TaskManager
from .agent_coordinator import AgentCoordinator
from ..shared import get_logger, get_config

logger = structlog.get_logger(__name__)


class TaskPriority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ScheduledTask:
    """Scheduled task definition"""
    task_id: str
    name: str
    agent_type: str
    function_name: str
    parameters: Dict[str, Any]
    priority: TaskPriority
    scheduled_time: datetime
    deadline: Optional[datetime] = None
    retry_count: int = 0
    max_retries: int = 3
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    result: Optional[Any] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()


@dataclass
class WorkflowDefinition:
    """Workflow definition with multiple tasks"""
    workflow_id: str
    name: str
    description: str
    tasks: List[ScheduledTask]
    dependencies: Dict[str, List[str]]  # task_id -> [dependency_task_ids]
    schedule: str  # cron-like schedule
    enabled: bool = True
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()


class SchedulerEngine:
    """
    Advanced scheduler engine for multi-agent task orchestration
    Handles task scheduling, prioritization, and workflow management
    """
    
    def __init__(self):
        self.config = get_config()
        self.task_manager = TaskManager()
        self.agent_coordinator = AgentCoordinator()
        
        # Task queues by priority
        self.task_queues: Dict[TaskPriority, List[ScheduledTask]] = {
            TaskPriority.CRITICAL: [],
            TaskPriority.HIGH: [],
            TaskPriority.MEDIUM: [],
            TaskPriority.LOW: []
        }
        
        # Running tasks
        self.running_tasks: Dict[str, ScheduledTask] = {}
        
        # Completed tasks (keep last 1000)
        self.completed_tasks: List[ScheduledTask] = []
        
        # Workflows
        self.workflows: Dict[str, WorkflowDefinition] = {}
        
        # Scheduler state
        self.is_running = False
        self.max_concurrent_tasks = 10
        
        # Task execution callbacks
        self.task_callbacks: Dict[str, Callable] = {}
        
        logger.info("Scheduler Engine initialized")
    
    async def start(self):
        """Start the scheduler engine"""
        if self.is_running:
            logger.warning("Scheduler already running")
            return
        
        self.is_running = True
        
        # Start background tasks
        asyncio.create_task(self._scheduler_loop())
        asyncio.create_task(self._workflow_scheduler())
        asyncio.create_task(self._cleanup_loop())
        
        logger.info("Scheduler Engine started")
    
    async def stop(self):
        """Stop the scheduler engine"""
        self.is_running = False
        
        # Cancel running tasks
        for task in self.running_tasks.values():
            task.status = TaskStatus.CANCELLED
        
        logger.info("Scheduler Engine stopped")
    
    def schedule_task(self, task: ScheduledTask) -> str:
        """
        Schedule a task for execution
        
        Args:
            task: ScheduledTask to schedule
            
        Returns:
            Task ID
        """
        try:
            # Add to appropriate priority queue
            self.task_queues[task.priority].append(task)
            
            # Sort queue by scheduled time
            self.task_queues[task.priority].sort(key=lambda t: t.scheduled_time)
            
            logger.info("Task scheduled", 
                       task_id=task.task_id,
                       name=task.name,
                       priority=task.priority.name,
                       scheduled_time=task.scheduled_time)
            
            return task.task_id
            
        except Exception as e:
            logger.error("Failed to schedule task", task_id=task.task_id, error=str(e))
            raise
    
    def schedule_immediate_task(self, agent_type: str, function_name: str, 
                              parameters: Dict[str, Any], priority: TaskPriority = TaskPriority.MEDIUM) -> str:
        """Schedule a task for immediate execution"""
        task_id = f"{agent_type}_{function_name}_{int(datetime.utcnow().timestamp())}"
        
        task = ScheduledTask(
            task_id=task_id,
            name=f"{agent_type}.{function_name}",
            agent_type=agent_type,
            function_name=function_name,
            parameters=parameters,
            priority=priority,
            scheduled_time=datetime.utcnow()
        )
        
        return self.schedule_task(task)
    
    def schedule_delayed_task(self, agent_type: str, function_name: str,
                            parameters: Dict[str, Any], delay_seconds: int,
                            priority: TaskPriority = TaskPriority.MEDIUM) -> str:
        """Schedule a task with delay"""
        task_id = f"{agent_type}_{function_name}_{int(datetime.utcnow().timestamp())}"
        scheduled_time = datetime.utcnow() + timedelta(seconds=delay_seconds)
        
        task = ScheduledTask(
            task_id=task_id,
            name=f"{agent_type}.{function_name}",
            agent_type=agent_type,
            function_name=function_name,
            parameters=parameters,
            priority=priority,
            scheduled_time=scheduled_time
        )
        
        return self.schedule_task(task)
    
    def create_workflow(self, workflow: WorkflowDefinition) -> str:
        """Create a new workflow"""
        try:
            self.workflows[workflow.workflow_id] = workflow
            
            logger.info("Workflow created",
                       workflow_id=workflow.workflow_id,
                       name=workflow.name,
                       task_count=len(workflow.tasks))
            
            return workflow.workflow_id
            
        except Exception as e:
            logger.error("Failed to create workflow", 
                        workflow_id=workflow.workflow_id, error=str(e))
            raise
    
    async def execute_workflow(self, workflow_id: str) -> bool:
        """Execute a workflow"""
        try:
            if workflow_id not in self.workflows:
                raise ValueError(f"Workflow {workflow_id} not found")
            
            workflow = self.workflows[workflow_id]
            
            if not workflow.enabled:
                logger.warning("Workflow is disabled", workflow_id=workflow_id)
                return False
            
            logger.info("Starting workflow execution", 
                       workflow_id=workflow_id, name=workflow.name)
            
            # Execute tasks based on dependencies
            await self._execute_workflow_tasks(workflow)
            
            logger.info("Workflow execution completed", workflow_id=workflow_id)
            return True
            
        except Exception as e:
            logger.error("Workflow execution failed", 
                        workflow_id=workflow_id, error=str(e))
            return False
    
    async def _execute_workflow_tasks(self, workflow: WorkflowDefinition):
        """Execute workflow tasks respecting dependencies"""
        completed_tasks = set()
        
        while len(completed_tasks) < len(workflow.tasks):
            # Find tasks ready to execute
            ready_tasks = []
            
            for task in workflow.tasks:
                if task.task_id in completed_tasks:
                    continue
                
                # Check if all dependencies are completed
                dependencies = workflow.dependencies.get(task.task_id, [])
                if all(dep_id in completed_tasks for dep_id in dependencies):
                    ready_tasks.append(task)
            
            if not ready_tasks:
                logger.error("Workflow deadlock detected", workflow_id=workflow.workflow_id)
                break
            
            # Execute ready tasks
            for task in ready_tasks:
                try:
                    await self._execute_task(task)
                    completed_tasks.add(task.task_id)
                except Exception as e:
                    logger.error("Workflow task failed", 
                               task_id=task.task_id, error=str(e))
                    # Continue with other tasks
    
    async def _scheduler_loop(self):
        """Main scheduler loop"""
        while self.is_running:
            try:
                # Check if we can run more tasks
                if len(self.running_tasks) >= self.max_concurrent_tasks:
                    await asyncio.sleep(1)
                    continue
                
                # Get next task to execute
                next_task = self._get_next_task()
                
                if next_task and next_task.scheduled_time <= datetime.utcnow():
                    # Execute task
                    asyncio.create_task(self._execute_task(next_task))
                
                await asyncio.sleep(0.1)  # Small delay to prevent busy waiting
                
            except Exception as e:
                logger.error("Scheduler loop error", error=str(e))
                await asyncio.sleep(5)
    
    def _get_next_task(self) -> Optional[ScheduledTask]:
        """Get the next task to execute based on priority and schedule"""
        # Check queues in priority order
        for priority in [TaskPriority.CRITICAL, TaskPriority.HIGH, 
                        TaskPriority.MEDIUM, TaskPriority.LOW]:
            queue = self.task_queues[priority]
            
            if queue:
                # Get first task (earliest scheduled time)
                task = queue[0]
                
                # Remove from queue
                queue.pop(0)
                
                return task
        
        return None
    
    async def _execute_task(self, task: ScheduledTask):
        """Execute a single task"""
        try:
            task.status = TaskStatus.RUNNING
            task.started_at = datetime.utcnow()
            self.running_tasks[task.task_id] = task
            
            logger.info("Executing task", 
                       task_id=task.task_id,
                       name=task.name,
                       agent_type=task.agent_type)
            
            # Get agent and execute function
            agent = await self.agent_coordinator.get_agent(task.agent_type)
            
            if not agent:
                raise Exception(f"Agent {task.agent_type} not available")
            
            # Execute the function
            if hasattr(agent, task.function_name):
                function = getattr(agent, task.function_name)
                
                if asyncio.iscoroutinefunction(function):
                    result = await function(**task.parameters)
                else:
                    result = function(**task.parameters)
                
                task.result = result
                task.status = TaskStatus.COMPLETED
                
            else:
                raise Exception(f"Function {task.function_name} not found on agent {task.agent_type}")
            
            task.completed_at = datetime.utcnow()
            
            logger.info("Task completed successfully", 
                       task_id=task.task_id,
                       execution_time=(task.completed_at - task.started_at).total_seconds())
            
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.completed_at = datetime.utcnow()
            
            logger.error("Task execution failed", 
                        task_id=task.task_id, error=str(e))
            
            # Retry if possible
            if task.retry_count < task.max_retries:
                task.retry_count += 1
                task.status = TaskStatus.PENDING
                task.scheduled_time = datetime.utcnow() + timedelta(seconds=60 * task.retry_count)
                
                # Re-schedule task
                self.task_queues[task.priority].append(task)
                
                logger.info("Task scheduled for retry", 
                           task_id=task.task_id, retry_count=task.retry_count)
        
        finally:
            # Remove from running tasks
            if task.task_id in self.running_tasks:
                del self.running_tasks[task.task_id]
            
            # Add to completed tasks
            self.completed_tasks.append(task)
            
            # Keep only last 1000 completed tasks
            if len(self.completed_tasks) > 1000:
                self.completed_tasks = self.completed_tasks[-1000:]
    
    async def _workflow_scheduler(self):
        """Schedule workflows based on their cron schedules"""
        while self.is_running:
            try:
                current_time = datetime.utcnow()
                
                for workflow in self.workflows.values():
                    if workflow.enabled and self._should_execute_workflow(workflow, current_time):
                        asyncio.create_task(self.execute_workflow(workflow.workflow_id))
                
                # Check every minute
                await asyncio.sleep(60)
                
            except Exception as e:
                logger.error("Workflow scheduler error", error=str(e))
                await asyncio.sleep(60)
    
    def _should_execute_workflow(self, workflow: WorkflowDefinition, current_time: datetime) -> bool:
        """Check if workflow should be executed based on schedule"""
        # Simplified cron-like scheduling
        # In production, would use a proper cron parser
        
        if workflow.schedule == "daily":
            # Execute once per day at midnight
            return (current_time.hour == 0 and current_time.minute == 0)
        elif workflow.schedule == "hourly":
            # Execute every hour
            return current_time.minute == 0
        elif workflow.schedule.startswith("every_"):
            # Parse "every_X_minutes" format
            try:
                minutes = int(workflow.schedule.split("_")[1])
                return current_time.minute % minutes == 0
            except:
                return False
        
        return False
    
    async def _cleanup_loop(self):
        """Cleanup old completed tasks and logs"""
        while self.is_running:
            try:
                # Clean up old completed tasks (older than 24 hours)
                cutoff_time = datetime.utcnow() - timedelta(hours=24)
                
                self.completed_tasks = [
                    task for task in self.completed_tasks
                    if task.completed_at and task.completed_at > cutoff_time
                ]
                
                # Sleep for 1 hour
                await asyncio.sleep(3600)
                
            except Exception as e:
                logger.error("Cleanup loop error", error=str(e))
                await asyncio.sleep(3600)
    
    def get_task_status(self, task_id: str) -> Optional[ScheduledTask]:
        """Get status of a specific task"""
        # Check running tasks
        if task_id in self.running_tasks:
            return self.running_tasks[task_id]
        
        # Check completed tasks
        for task in self.completed_tasks:
            if task.task_id == task_id:
                return task
        
        # Check queued tasks
        for queue in self.task_queues.values():
            for task in queue:
                if task.task_id == task_id:
                    return task
        
        return None
    
    def get_scheduler_stats(self) -> Dict[str, Any]:
        """Get scheduler statistics"""
        total_queued = sum(len(queue) for queue in self.task_queues.values())
        
        return {
            "is_running": self.is_running,
            "queued_tasks": total_queued,
            "running_tasks": len(self.running_tasks),
            "completed_tasks": len(self.completed_tasks),
            "workflows": len(self.workflows),
            "max_concurrent_tasks": self.max_concurrent_tasks,
            "queue_breakdown": {
                priority.name: len(queue) 
                for priority, queue in self.task_queues.items()
            }
        }


if __name__ == "__main__":
    # Example usage
    async def test_scheduler():
        scheduler = SchedulerEngine()
        await scheduler.start()
        
        # Schedule a test task
        task_id = scheduler.schedule_immediate_task(
            "browser_agent",
            "search_jobs",
            {"keywords": "python developer", "limit": 10},
            TaskPriority.HIGH
        )
        
        print(f"✅ Scheduled task: {task_id}")
        
        # Wait a bit and check status
        await asyncio.sleep(2)
        
        task_status = scheduler.get_task_status(task_id)
        if task_status:
            print(f"📊 Task status: {task_status.status.value}")
        
        await scheduler.stop()
    
    # asyncio.run(test_scheduler())
    print("Scheduler Engine ready for use")
