"""
📊 AutoApplier-X Dashboard Agent
Real-time web dashboard for monitoring and control
"""

from .dashboard_server import DashboardServer
from .metrics_collector import MetricsCollector
from .real_time_monitor import RealTimeMonitor
from .api_endpoints import DashboardAPI

__version__ = "1.0.0"
__author__ = "AutoApplier-X Team"

__all__ = [
    "DashboardServer",
    "MetricsCollector",
    "RealTimeMonitor", 
    "DashboardAPI"
]
