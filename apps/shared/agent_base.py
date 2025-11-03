"""
🤖 AutoApplier-X Agent Swarm Base Framework
Base classes and coordination system for the 7-agent architecture
"""

import asyncio
import uuid
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Callable
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
import structlog

logger = structlog.get_logger(__name__)


class AgentStatus(Enum):
    """Agent status enumeration"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"
    STOPPED = "stopped"


class MessageType(Enum):
    """Inter-agent message types"""
    TASK_REQUEST = "task_request"
    TASK_RESPONSE = "task_response"
    STATUS_UPDATE = "status_update"
    ERROR_REPORT = "error_report"
    COORDINATION = "coordination"
    SHUTDOWN = "shutdown"


@dataclass
class AgentMessage:
    """Message structure for inter-agent communication"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sender: str = ""
    recipient: str = ""
    message_type: MessageType = MessageType.COORDINATION
    payload: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    correlation_id: Optional[str] = None


@dataclass
class AgentMetrics:
    """Agent performance metrics"""
    tasks_completed: int = 0
    tasks_failed: int = 0
    average_response_time: float = 0.0
    uptime_seconds: float = 0.0
    last_activity: Optional[datetime] = None


class BaseAgent(ABC):
    """
    Base class for all AutoApplier agents
    Implements common functionality for the 7-agent architecture
    """
    
    def __init__(self, agent_id: str, agent_type: str):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.status = AgentStatus.IDLE
        self.metrics = AgentMetrics()
        self.message_queue = asyncio.Queue()
        self.coordinator = None
        self.config = {}
        self.start_time = datetime.utcnow()
        
        logger.info("Agent initialized", agent_id=agent_id, agent_type=agent_type)
    
    async def start(self):
        """Start the agent"""
        self.status = AgentStatus.RUNNING
        self.start_time = datetime.utcnow()
        
        # Start message processing loop
        asyncio.create_task(self._message_loop())
        
        # Call agent-specific startup
        await self.on_start()
        
        logger.info("Agent started", agent_id=self.agent_id)
    
    async def stop(self):
        """Stop the agent"""
        self.status = AgentStatus.STOPPED
        await self.on_stop()
        logger.info("Agent stopped", agent_id=self.agent_id)
    
    async def pause(self):
        """Pause the agent"""
        self.status = AgentStatus.PAUSED
        await self.on_pause()
        logger.info("Agent paused", agent_id=self.agent_id)
    
    async def resume(self):
        """Resume the agent"""
        self.status = AgentStatus.RUNNING
        await self.on_resume()
        logger.info("Agent resumed", agent_id=self.agent_id)
    
    async def send_message(self, recipient: str, message_type: MessageType, 
                          payload: Dict[str, Any], correlation_id: Optional[str] = None):
        """Send a message to another agent"""
        message = AgentMessage(
            sender=self.agent_id,
            recipient=recipient,
            message_type=message_type,
            payload=payload,
            correlation_id=correlation_id
        )
        
        if self.coordinator:
            await self.coordinator.route_message(message)
        else:
            logger.warning("No coordinator available for message routing", 
                         sender=self.agent_id, recipient=recipient)
    
    async def _message_loop(self):
        """Internal message processing loop"""
        while self.status != AgentStatus.STOPPED:
            try:
                if self.status == AgentStatus.RUNNING:
                    # Process messages with timeout
                    try:
                        message = await asyncio.wait_for(self.message_queue.get(), timeout=1.0)
                        await self.handle_message(message)
                        self.metrics.last_activity = datetime.utcnow()
                    except asyncio.TimeoutError:
                        # No message received, continue loop
                        pass
                else:
                    # Agent is paused, wait longer
                    await asyncio.sleep(1.0)
                    
            except Exception as e:
                logger.error("Error in message loop", agent_id=self.agent_id, error=str(e))
                self.status = AgentStatus.ERROR
                await asyncio.sleep(5.0)  # Wait before retrying
    
    async def handle_message(self, message: AgentMessage):
        """Handle incoming messages"""
        logger.debug("Message received", agent_id=self.agent_id, 
                    sender=message.sender, message_type=message.message_type.value)
        
        try:
            if message.message_type == MessageType.TASK_REQUEST:
                await self.handle_task_request(message)
            elif message.message_type == MessageType.STATUS_UPDATE:
                await self.handle_status_update(message)
            elif message.message_type == MessageType.COORDINATION:
                await self.handle_coordination(message)
            elif message.message_type == MessageType.SHUTDOWN:
                await self.stop()
            else:
                await self.handle_custom_message(message)
                
        except Exception as e:
            logger.error("Error handling message", agent_id=self.agent_id, 
                        message_id=message.id, error=str(e))
            self.metrics.tasks_failed += 1
            
            # Send error response if this was a task request
            if message.message_type == MessageType.TASK_REQUEST:
                await self.send_message(
                    message.sender,
                    MessageType.ERROR_REPORT,
                    {"error": str(e), "original_message_id": message.id},
                    message.correlation_id
                )
    
    def update_metrics(self, task_completed: bool = True, response_time: float = 0.0):
        """Update agent metrics"""
        if task_completed:
            self.metrics.tasks_completed += 1
        else:
            self.metrics.tasks_failed += 1
        
        # Update average response time
        total_tasks = self.metrics.tasks_completed + self.metrics.tasks_failed
        if total_tasks > 0:
            self.metrics.average_response_time = (
                (self.metrics.average_response_time * (total_tasks - 1) + response_time) / total_tasks
            )
        
        # Update uptime
        self.metrics.uptime_seconds = (datetime.utcnow() - self.start_time).total_seconds()
    
    def get_status(self) -> Dict[str, Any]:
        """Get agent status and metrics"""
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "status": self.status.value,
            "metrics": {
                "tasks_completed": self.metrics.tasks_completed,
                "tasks_failed": self.metrics.tasks_failed,
                "average_response_time": self.metrics.average_response_time,
                "uptime_seconds": self.metrics.uptime_seconds,
                "last_activity": self.metrics.last_activity.isoformat() if self.metrics.last_activity else None
            },
            "config": self.config
        }
    
    # Abstract methods that must be implemented by specific agents
    @abstractmethod
    async def on_start(self):
        """Called when agent starts"""
        pass
    
    @abstractmethod
    async def on_stop(self):
        """Called when agent stops"""
        pass
    
    @abstractmethod
    async def on_pause(self):
        """Called when agent is paused"""
        pass
    
    @abstractmethod
    async def on_resume(self):
        """Called when agent resumes"""
        pass
    
    @abstractmethod
    async def handle_task_request(self, message: AgentMessage):
        """Handle task request messages"""
        pass
    
    # Optional methods with default implementations
    async def handle_status_update(self, message: AgentMessage):
        """Handle status update messages"""
        logger.debug("Status update received", agent_id=self.agent_id, payload=message.payload)
    
    async def handle_coordination(self, message: AgentMessage):
        """Handle coordination messages"""
        logger.debug("Coordination message received", agent_id=self.agent_id, payload=message.payload)
    
    async def handle_custom_message(self, message: AgentMessage):
        """Handle custom message types"""
        logger.debug("Custom message received", agent_id=self.agent_id, 
                    message_type=message.message_type.value, payload=message.payload)


class AgentCoordinator:
    """
    Central coordinator for the agent swarm
    Manages agent lifecycle, message routing, and coordination
    """
    
    def __init__(self):
        self.agents: Dict[str, BaseAgent] = {}
        self.message_handlers: Dict[str, Callable] = {}
        self.running = False
        
        logger.info("Agent coordinator initialized")
    
    async def register_agent(self, agent: BaseAgent):
        """Register an agent with the coordinator"""
        agent.coordinator = self
        self.agents[agent.agent_id] = agent
        logger.info("Agent registered", agent_id=agent.agent_id, agent_type=agent.agent_type)
    
    async def unregister_agent(self, agent_id: str):
        """Unregister an agent"""
        if agent_id in self.agents:
            del self.agents[agent_id]
            logger.info("Agent unregistered", agent_id=agent_id)
    
    async def start_all_agents(self):
        """Start all registered agents"""
        self.running = True
        for agent in self.agents.values():
            await agent.start()
        logger.info("All agents started", agent_count=len(self.agents))
    
    async def stop_all_agents(self):
        """Stop all agents"""
        self.running = False
        for agent in self.agents.values():
            await agent.stop()
        logger.info("All agents stopped")
    
    async def route_message(self, message: AgentMessage):
        """Route a message to the appropriate agent"""
        if message.recipient in self.agents:
            await self.agents[message.recipient].message_queue.put(message)
        elif message.recipient == "broadcast":
            # Broadcast to all agents except sender
            for agent_id, agent in self.agents.items():
                if agent_id != message.sender:
                    await agent.message_queue.put(message)
        else:
            logger.warning("Message recipient not found", 
                         recipient=message.recipient, sender=message.sender)
    
    def get_agent_status(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific agent"""
        if agent_id in self.agents:
            return self.agents[agent_id].get_status()
        return None
    
    def get_all_agent_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all agents"""
        return {agent_id: agent.get_status() for agent_id, agent in self.agents.items()}
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on all agents"""
        healthy_agents = 0
        total_agents = len(self.agents)
        
        for agent in self.agents.values():
            if agent.status in [AgentStatus.RUNNING, AgentStatus.IDLE]:
                healthy_agents += 1
        
        return {
            "coordinator_running": self.running,
            "total_agents": total_agents,
            "healthy_agents": healthy_agents,
            "health_percentage": (healthy_agents / total_agents * 100) if total_agents > 0 else 0,
            "timestamp": datetime.utcnow().isoformat()
        }
