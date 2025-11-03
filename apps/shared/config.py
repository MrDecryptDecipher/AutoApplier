"""
⚙️ AutoApplier-X Configuration Management
Environment-based configuration system for development, staging, and production
"""

import os
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from enum import Enum
import json
from pathlib import Path
import structlog

logger = structlog.get_logger(__name__)


class Environment(Enum):
    """Environment types"""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"


@dataclass
class DatabaseConfig:
    """Database configuration"""
    host: str = "localhost"
    port: int = 5432
    database: str = "autoapplier"
    username: str = "autoapplier"
    password: str = ""
    pool_size: int = 10
    max_overflow: int = 20
    pool_timeout: int = 30


@dataclass
class RedisConfig:
    """Redis configuration"""
    host: str = "localhost"
    port: int = 6379
    database: int = 0
    password: Optional[str] = None
    max_connections: int = 50


@dataclass
class APIConfig:
    """API service configuration"""
    host: str = "0.0.0.0"
    port: int = 8080
    workers: int = 4
    reload: bool = False
    debug: bool = False
    cors_origins: List[str] = field(default_factory=lambda: ["*"])


@dataclass
class AgentConfig:
    """Agent configuration"""
    max_concurrent_applications: int = 10
    application_delay_min: int = 30  # seconds
    application_delay_max: int = 300  # seconds
    max_retries: int = 3
    retry_delay: int = 60
    health_check_interval: int = 300  # seconds


@dataclass
class PlatformConfig:
    """Platform-specific configuration"""
    enabled: bool = True
    max_daily_applications: int = 100
    rate_limit_delay: int = 60  # seconds
    use_proxy: bool = True
    stealth_mode: bool = True
    custom_headers: Dict[str, str] = field(default_factory=dict)


@dataclass
class EmailConfig:
    """Email configuration"""
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    use_tls: bool = True
    max_emails_per_hour: int = 50
    follow_up_delay_hours: int = 72
    template_directory: str = "data/email_templates"


@dataclass
class CVConfig:
    """CV/Resume configuration"""
    template_directory: str = "data/cv_templates"
    output_directory: str = "data/generated_cvs"
    max_versions_per_job: int = 3
    enable_a_b_testing: bool = True
    tailoring_model: str = "gpt-4"
    max_tailoring_time: int = 120  # seconds


@dataclass
class MonitoringConfig:
    """Monitoring and logging configuration"""
    log_level: str = "INFO"
    log_directory: str = "data/logs"
    metrics_port: int = 8000
    enable_prometheus: bool = True
    enable_grafana: bool = True
    health_check_port: int = 8001


class AutoApplierConfig:
    """
    Main configuration class for AutoApplier-X
    Loads configuration from environment variables and config files
    """
    
    def __init__(self, env: Environment = None, config_file: str = None):
        self.env = env or self._detect_environment()
        self.config_file = config_file or f"config/{self.env.value}.json"
        
        # Initialize configuration sections
        self.database = DatabaseConfig()
        self.redis = RedisConfig()
        self.api = APIConfig()
        self.agents = AgentConfig()
        self.email = EmailConfig()
        self.cv = CVConfig()
        self.monitoring = MonitoringConfig()
        
        # Platform configurations
        self.platforms: Dict[str, PlatformConfig] = {
            "linkedin": PlatformConfig(max_daily_applications=50),
            "indeed": PlatformConfig(max_daily_applications=100),
            "glassdoor": PlatformConfig(max_daily_applications=30),
            "angellist": PlatformConfig(max_daily_applications=40),
            "greenhouse": PlatformConfig(max_daily_applications=60),
            "lever": PlatformConfig(max_daily_applications=60),
            "wellfound": PlatformConfig(max_daily_applications=40),
            "upwork": PlatformConfig(max_daily_applications=20),
            "freelancer": PlatformConfig(max_daily_applications=15),
            "contra": PlatformConfig(max_daily_applications=10)
        }
        
        # Load configuration
        self._load_from_environment()
        self._load_from_file()
        
        logger.info("Configuration loaded", environment=self.env.value)
    
    def _detect_environment(self) -> Environment:
        """Detect environment from environment variables"""
        env_name = os.getenv("AUTOAPPLIER_ENV", "development").lower()
        try:
            return Environment(env_name)
        except ValueError:
            logger.warning("Invalid environment name, defaulting to development", env_name=env_name)
            return Environment.DEVELOPMENT
    
    def _load_from_environment(self):
        """Load configuration from environment variables"""
        # Database
        self.database.host = os.getenv("DB_HOST", self.database.host)
        self.database.port = int(os.getenv("DB_PORT", self.database.port))
        self.database.database = os.getenv("DB_NAME", self.database.database)
        self.database.username = os.getenv("DB_USER", self.database.username)
        self.database.password = os.getenv("DB_PASSWORD", self.database.password)
        
        # Redis
        self.redis.host = os.getenv("REDIS_HOST", self.redis.host)
        self.redis.port = int(os.getenv("REDIS_PORT", self.redis.port))
        self.redis.password = os.getenv("REDIS_PASSWORD", self.redis.password)
        
        # API
        self.api.host = os.getenv("API_HOST", self.api.host)
        self.api.port = int(os.getenv("API_PORT", self.api.port))
        self.api.debug = os.getenv("API_DEBUG", "false").lower() == "true"
        
        # Monitoring
        self.monitoring.log_level = os.getenv("LOG_LEVEL", self.monitoring.log_level)
        self.monitoring.metrics_port = int(os.getenv("METRICS_PORT", self.monitoring.metrics_port))
        
        # CV Configuration
        self.cv.tailoring_model = os.getenv("CV_TAILORING_MODEL", self.cv.tailoring_model)
        
        logger.debug("Environment variables loaded")
    
    def _load_from_file(self):
        """Load configuration from JSON file"""
        config_path = Path(self.config_file)
        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    file_config = json.load(f)
                
                # Update configurations from file
                self._update_from_dict(file_config)
                logger.info("Configuration file loaded", config_file=str(config_path))
                
            except Exception as e:
                logger.error("Failed to load configuration file", 
                           config_file=str(config_path), error=str(e))
        else:
            logger.info("No configuration file found, using defaults", 
                       config_file=str(config_path))
    
    def _update_from_dict(self, config_dict: Dict[str, Any]):
        """Update configuration from dictionary"""
        for section, values in config_dict.items():
            if hasattr(self, section) and isinstance(values, dict):
                config_obj = getattr(self, section)
                for key, value in values.items():
                    if hasattr(config_obj, key):
                        setattr(config_obj, key, value)
    
    def get_database_url(self) -> str:
        """Get database connection URL"""
        return (f"postgresql://{self.database.username}:{self.database.password}"
                f"@{self.database.host}:{self.database.port}/{self.database.database}")
    
    def get_redis_url(self) -> str:
        """Get Redis connection URL"""
        auth = f":{self.redis.password}@" if self.redis.password else ""
        return f"redis://{auth}{self.redis.host}:{self.redis.port}/{self.redis.database}"
    
    def get_platform_config(self, platform: str) -> PlatformConfig:
        """Get configuration for a specific platform"""
        return self.platforms.get(platform, PlatformConfig())
    
    def is_platform_enabled(self, platform: str) -> bool:
        """Check if a platform is enabled"""
        return self.get_platform_config(platform).enabled
    
    def get_max_daily_applications(self, platform: str) -> int:
        """Get max daily applications for a platform"""
        return self.get_platform_config(platform).max_daily_applications
    
    def save_to_file(self, file_path: str = None):
        """Save current configuration to file"""
        file_path = file_path or self.config_file
        
        config_dict = {
            "database": self.database.__dict__,
            "redis": self.redis.__dict__,
            "api": self.api.__dict__,
            "agents": self.agents.__dict__,
            "email": self.email.__dict__,
            "cv": self.cv.__dict__,
            "monitoring": self.monitoring.__dict__,
            "platforms": {k: v.__dict__ for k, v in self.platforms.items()}
        }
        
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'w') as f:
            json.dump(config_dict, f, indent=2)
        
        logger.info("Configuration saved", file_path=file_path)
    
    def validate(self) -> List[str]:
        """Validate configuration and return list of issues"""
        issues = []
        
        # Validate database configuration
        if not self.database.host:
            issues.append("Database host is required")
        if not self.database.database:
            issues.append("Database name is required")
        
        # Validate API configuration
        if self.api.port < 1 or self.api.port > 65535:
            issues.append("API port must be between 1 and 65535")
        
        # Validate monitoring configuration
        if self.monitoring.metrics_port < 1 or self.monitoring.metrics_port > 65535:
            issues.append("Metrics port must be between 1 and 65535")
        
        # Validate platform configurations
        total_daily_applications = sum(
            config.max_daily_applications for config in self.platforms.values() if config.enabled
        )
        if total_daily_applications > 1000:
            issues.append("Total daily applications across all platforms exceeds 1000")
        
        return issues
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            "environment": self.env.value,
            "database": self.database.__dict__,
            "redis": self.redis.__dict__,
            "api": self.api.__dict__,
            "agents": self.agents.__dict__,
            "email": self.email.__dict__,
            "cv": self.cv.__dict__,
            "monitoring": self.monitoring.__dict__,
            "platforms": {k: v.__dict__ for k, v in self.platforms.items()}
        }


# Global configuration instance
_config_instance = None

def get_config() -> AutoApplierConfig:
    """Get global configuration instance"""
    global _config_instance
    if _config_instance is None:
        _config_instance = AutoApplierConfig()
    return _config_instance


def reload_config():
    """Reload configuration from files and environment"""
    global _config_instance
    _config_instance = AutoApplierConfig()
    logger.info("Configuration reloaded")


if __name__ == "__main__":
    # Example usage
    config = get_config()
    
    print(f"Environment: {config.env.value}")
    print(f"Database URL: {config.get_database_url()}")
    print(f"Redis URL: {config.get_redis_url()}")
    print(f"LinkedIn enabled: {config.is_platform_enabled('linkedin')}")
    print(f"Max LinkedIn applications: {config.get_max_daily_applications('linkedin')}")
    
    # Validate configuration
    issues = config.validate()
    if issues:
        print("Configuration issues:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("Configuration is valid")
    
    # Save example configuration
    config.save_to_file("config/example.json")
