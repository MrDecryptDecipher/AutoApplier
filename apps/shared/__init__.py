"""
🚀 AutoApplier-X Shared Components
Core infrastructure components for the multi-agent job application system
"""

from .agent_base import BaseAgent, AgentCoordinator, AgentStatus, MessageType, AgentMessage
from .security_vault import SecurityVault, store_api_key, get_api_key, store_oauth_token, get_oauth_token
from .proxy_manager import ProxyManager, ProxyConfig, UserAgentProfile, get_stealth_session, create_stealth_client_session
from .logging_config import AutoApplierLogger, PerformanceMonitor, get_logger, start_metrics_server
from .config import AutoApplierConfig, Environment, get_config, reload_config
from .database import (
    DatabaseManager, get_database_manager, get_db_session,
    JobDescription, Resume, Application, EmailThread, ResumeTailoring,
    RecruiterProfile, AgentActivity, SystemMetrics
)

__version__ = "1.0.0"
__author__ = "AutoApplier-X Team"

# Export all main classes and functions
__all__ = [
    # Agent framework
    "BaseAgent",
    "AgentCoordinator", 
    "AgentStatus",
    "MessageType",
    "AgentMessage",
    
    # Security
    "SecurityVault",
    "store_api_key",
    "get_api_key", 
    "store_oauth_token",
    "get_oauth_token",
    
    # Proxy management
    "ProxyManager",
    "ProxyConfig",
    "UserAgentProfile",
    "get_stealth_session",
    "create_stealth_client_session",
    
    # Logging and monitoring
    "AutoApplierLogger",
    "PerformanceMonitor", 
    "get_logger",
    "start_metrics_server",
    
    # Configuration
    "AutoApplierConfig",
    "Environment",
    "get_config",
    "reload_config",
    
    # Database
    "DatabaseManager",
    "get_database_manager",
    "get_db_session",
    "JobDescription",
    "Resume", 
    "Application",
    "EmailThread",
    "ResumeTailoring",
    "RecruiterProfile",
    "AgentActivity",
    "SystemMetrics"
]
