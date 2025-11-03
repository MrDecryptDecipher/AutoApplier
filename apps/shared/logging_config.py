"""
📊 AutoApplier-X Logging & Monitoring Foundation
JSON logging infrastructure, audit trail system, and Prometheus integration
"""

import os
import json
import logging
import structlog
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path
from prometheus_client import Counter, Histogram, Gauge, start_http_server
import asyncio

# Prometheus metrics
APPLICATIONS_SUBMITTED = Counter('autoapplier_applications_submitted_total', 
                                'Total applications submitted', ['platform', 'job_type'])
APPLICATION_RESPONSE_TIME = Histogram('autoapplier_application_response_time_seconds',
                                    'Time taken to submit application', ['platform'])
ACTIVE_AGENTS = Gauge('autoapplier_active_agents', 'Number of active agents', ['agent_type'])
EMAIL_RESPONSES = Counter('autoapplier_email_responses_total',
                         'Email responses received', ['response_type'])
CV_TAILORING_TIME = Histogram('autoapplier_cv_tailoring_time_seconds',
                             'Time taken to tailor CV')
JOB_MATCHES = Counter('autoapplier_job_matches_total',
                     'Job matches found', ['platform', 'match_score'])


class AutoApplierLogger:
    """
    Centralized logging system for AutoApplier-X
    Provides structured JSON logging with audit trail capabilities
    """
    
    def __init__(self, log_dir: str = "data/logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure structlog
        self._configure_structlog()
        
        # Setup file handlers
        self._setup_file_handlers()
        
        # Initialize audit logger
        self.audit_logger = structlog.get_logger("audit")
        self.system_logger = structlog.get_logger("system")
        self.agent_logger = structlog.get_logger("agent")
        self.application_logger = structlog.get_logger("application")
        
        self.system_logger.info("Logging system initialized", log_dir=str(self.log_dir))
    
    def _configure_structlog(self):
        """Configure structlog with JSON formatting"""
        structlog.configure(
            processors=[
                structlog.stdlib.filter_by_level,
                structlog.stdlib.add_logger_name,
                structlog.stdlib.add_log_level,
                structlog.stdlib.PositionalArgumentsFormatter(),
                structlog.processors.TimeStamper(fmt="iso"),
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                structlog.processors.UnicodeDecoder(),
                structlog.processors.JSONRenderer()
            ],
            context_class=dict,
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )
    
    def _setup_file_handlers(self):
        """Setup rotating file handlers for different log types"""
        import logging.handlers
        
        # Main application log
        app_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / "autoapplier.log",
            maxBytes=50*1024*1024,  # 50MB
            backupCount=10
        )
        app_handler.setLevel(logging.INFO)
        
        # Audit log (never rotated, for compliance)
        audit_handler = logging.FileHandler(
            self.log_dir / "audit.log"
        )
        audit_handler.setLevel(logging.INFO)
        
        # Error log
        error_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / "errors.log",
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        error_handler.setLevel(logging.ERROR)
        
        # Agent activity log
        agent_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / "agents.log",
            maxBytes=25*1024*1024,  # 25MB
            backupCount=7
        )
        agent_handler.setLevel(logging.DEBUG)
        
        # Application activity log
        application_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / "applications.log",
            maxBytes=100*1024*1024,  # 100MB
            backupCount=15
        )
        application_handler.setLevel(logging.INFO)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)
        root_logger.addHandler(app_handler)
        root_logger.addHandler(error_handler)
        
        # Configure specific loggers
        logging.getLogger("audit").addHandler(audit_handler)
        logging.getLogger("agent").addHandler(agent_handler)
        logging.getLogger("application").addHandler(application_handler)
    
    def log_application_submitted(self, platform: str, job_id: str, job_title: str, 
                                company: str, cv_version: str, **kwargs):
        """Log application submission"""
        APPLICATIONS_SUBMITTED.labels(platform=platform, job_type=kwargs.get('job_type', 'full_time')).inc()
        
        self.application_logger.info(
            "Application submitted",
            platform=platform,
            job_id=job_id,
            job_title=job_title,
            company=company,
            cv_version=cv_version,
            timestamp=datetime.utcnow().isoformat(),
            **kwargs
        )
        
        # Audit trail
        self.audit_logger.info(
            "APPLICATION_SUBMITTED",
            action="submit_application",
            platform=platform,
            job_id=job_id,
            company=company,
            timestamp=datetime.utcnow().isoformat()
        )
    
    def log_email_response(self, sender: str, subject: str, response_type: str, 
                          job_id: Optional[str] = None, **kwargs):
        """Log email response received"""
        EMAIL_RESPONSES.labels(response_type=response_type).inc()
        
        self.application_logger.info(
            "Email response received",
            sender=sender,
            subject=subject,
            response_type=response_type,
            job_id=job_id,
            timestamp=datetime.utcnow().isoformat(),
            **kwargs
        )
    
    def log_cv_tailoring(self, job_id: str, original_cv: str, tailored_cv: str, 
                        tailoring_time: float, changes_made: list):
        """Log CV tailoring activity"""
        CV_TAILORING_TIME.observe(tailoring_time)
        
        self.application_logger.info(
            "CV tailored",
            job_id=job_id,
            original_cv=original_cv,
            tailored_cv=tailored_cv,
            tailoring_time=tailoring_time,
            changes_made=changes_made,
            timestamp=datetime.utcnow().isoformat()
        )
    
    def log_agent_activity(self, agent_id: str, agent_type: str, action: str, 
                          status: str, **kwargs):
        """Log agent activity"""
        self.agent_logger.info(
            "Agent activity",
            agent_id=agent_id,
            agent_type=agent_type,
            action=action,
            status=status,
            timestamp=datetime.utcnow().isoformat(),
            **kwargs
        )
    
    def log_job_match(self, platform: str, job_id: str, match_score: float, 
                     job_title: str, company: str, **kwargs):
        """Log job match found"""
        # Convert match_score to string for Prometheus label
        score_bucket = "high" if match_score >= 0.8 else "medium" if match_score >= 0.6 else "low"
        JOB_MATCHES.labels(platform=platform, match_score=score_bucket).inc()
        
        self.application_logger.info(
            "Job match found",
            platform=platform,
            job_id=job_id,
            match_score=match_score,
            job_title=job_title,
            company=company,
            timestamp=datetime.utcnow().isoformat(),
            **kwargs
        )
    
    def log_error(self, error_type: str, error_message: str, agent_id: Optional[str] = None,
                 platform: Optional[str] = None, **kwargs):
        """Log error with context"""
        self.system_logger.error(
            "System error",
            error_type=error_type,
            error_message=error_message,
            agent_id=agent_id,
            platform=platform,
            timestamp=datetime.utcnow().isoformat(),
            **kwargs
        )
    
    def update_agent_metrics(self, agent_type: str, count: int):
        """Update agent metrics"""
        ACTIVE_AGENTS.labels(agent_type=agent_type).set(count)
    
    def get_log_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get log summary for the last N hours"""
        # This would typically query a log aggregation system
        # For now, return basic metrics
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "period_hours": hours,
            "applications_submitted": "See Prometheus metrics",
            "email_responses": "See Prometheus metrics",
            "active_agents": "See Prometheus metrics",
            "log_files": [
                str(f) for f in self.log_dir.glob("*.log")
            ]
        }


class PerformanceMonitor:
    """
    Performance monitoring and metrics collection
    """
    
    def __init__(self, logger: AutoApplierLogger):
        self.logger = logger
        self.start_times: Dict[str, float] = {}
    
    def start_timer(self, operation_id: str):
        """Start timing an operation"""
        import time
        self.start_times[operation_id] = time.time()
    
    def end_timer(self, operation_id: str, operation_type: str = "general") -> float:
        """End timing and log the duration"""
        import time
        if operation_id in self.start_times:
            duration = time.time() - self.start_times[operation_id]
            del self.start_times[operation_id]
            
            # Log to appropriate metric
            if operation_type == "application":
                APPLICATION_RESPONSE_TIME.labels(platform="unknown").observe(duration)
            elif operation_type == "cv_tailoring":
                CV_TAILORING_TIME.observe(duration)
            
            self.logger.system_logger.debug(
                "Operation completed",
                operation_id=operation_id,
                operation_type=operation_type,
                duration=duration
            )
            
            return duration
        return 0.0
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform system health check"""
        import psutil
        
        # System metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Application metrics
        active_timers = len(self.start_times)
        
        health_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024**3)
            },
            "application": {
                "active_timers": active_timers,
                "log_directory": str(self.logger.log_dir),
                "prometheus_metrics": "Available on metrics endpoint"
            }
        }
        
        self.logger.system_logger.info("Health check completed", **health_data)
        return health_data


# Global logger instance
_logger_instance = None

def get_logger() -> AutoApplierLogger:
    """Get global logger instance"""
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = AutoApplierLogger()
    return _logger_instance


def start_metrics_server(port: int = 8000):
    """Start Prometheus metrics server"""
    start_http_server(port)
    logger = get_logger()
    logger.system_logger.info("Prometheus metrics server started", port=port)


if __name__ == "__main__":
    # Example usage
    logger = get_logger()
    monitor = PerformanceMonitor(logger)
    
    # Start metrics server
    start_metrics_server(8000)
    
    # Example logging
    logger.log_application_submitted(
        platform="linkedin",
        job_id="12345",
        job_title="Senior Python Developer",
        company="TechCorp",
        cv_version="v1.2.3",
        job_type="full_time"
    )
    
    # Example performance monitoring
    monitor.start_timer("test_operation")
    import time
    time.sleep(1)
    duration = monitor.end_timer("test_operation", "application")
    print(f"Operation took {duration} seconds")
