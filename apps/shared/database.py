"""
🗄️ AutoApplier-X Database Schema & Models
PostgreSQL schema for applications, resumes, job descriptions, and tracking data
"""

from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, Float, JSON, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
import uuid
import structlog
from typing import Optional, Dict, Any, List

logger = structlog.get_logger(__name__)

Base = declarative_base()


class JobDescription(Base):
    """Job description model"""
    __tablename__ = "job_descriptions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    external_id = Column(String(255), nullable=False)  # Platform-specific job ID
    platform = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    location = Column(String(255))
    job_type = Column(String(50))  # full_time, part_time, contract, freelance
    salary_min = Column(Integer)
    salary_max = Column(Integer)
    currency = Column(String(10), default="USD")
    description = Column(Text, nullable=False)
    requirements = Column(Text)
    benefits = Column(Text)
    url = Column(String(500))
    posted_date = Column(DateTime)
    expires_date = Column(DateTime)
    
    # Analysis fields
    skills_required = Column(JSONB)  # List of required skills
    experience_level = Column(String(50))  # junior, mid, senior, lead
    remote_friendly = Column(Boolean, default=False)
    match_score = Column(Float)  # AI-calculated match score
    red_flags = Column(JSONB)  # List of detected red flags
    
    # Metadata
    scraped_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    applications = relationship("Application", back_populates="job_description")
    
    # Indexes
    __table_args__ = (
        Index('idx_jd_platform_external', 'platform', 'external_id'),
        Index('idx_jd_company', 'company'),
        Index('idx_jd_posted_date', 'posted_date'),
        Index('idx_jd_match_score', 'match_score'),
    )


class Resume(Base):
    """Resume/CV model"""
    __tablename__ = "resumes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    version = Column(String(50), nullable=False)
    template_type = Column(String(50))  # rust_infra, ml_ops, web3_dev, research, freelance
    
    # Content sections
    personal_info = Column(JSONB)  # Name, contact, etc.
    summary = Column(Text)
    experience = Column(JSONB)  # List of work experiences
    education = Column(JSONB)  # List of education entries
    skills = Column(JSONB)  # List of skills
    projects = Column(JSONB)  # List of projects
    certifications = Column(JSONB)  # List of certifications
    
    # File information
    file_path = Column(String(500))
    file_format = Column(String(10), default="docx")
    file_size = Column(Integer)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_template = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    applications = relationship("Application", back_populates="resume")
    tailoring_sessions = relationship("ResumeTailoring", back_populates="resume")


class Application(Base):
    """Job application model"""
    __tablename__ = "applications"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_description_id = Column(UUID(as_uuid=True), ForeignKey("job_descriptions.id"), nullable=False)
    resume_id = Column(UUID(as_uuid=True), ForeignKey("resumes.id"), nullable=False)
    
    # Application details
    platform = Column(String(50), nullable=False)
    status = Column(String(50), default="submitted")  # submitted, viewed, rejected, interview, offer
    cover_letter = Column(Text)
    additional_documents = Column(JSONB)  # List of additional documents
    
    # Submission details
    submitted_at = Column(DateTime, default=datetime.utcnow)
    submission_method = Column(String(50))  # automated, manual
    confirmation_id = Column(String(255))  # Platform confirmation ID
    screenshot_path = Column(String(500))  # Screenshot of submission
    
    # Tracking
    last_status_check = Column(DateTime)
    response_received_at = Column(DateTime)
    interview_scheduled_at = Column(DateTime)
    rejection_reason = Column(Text)
    
    # Agent information
    agent_id = Column(String(100))
    session_id = Column(String(100))
    proxy_used = Column(String(255))
    user_agent = Column(String(500))
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    job_description = relationship("JobDescription", back_populates="applications")
    resume = relationship("Resume", back_populates="applications")
    email_threads = relationship("EmailThread", back_populates="application")
    
    # Indexes
    __table_args__ = (
        Index('idx_app_platform', 'platform'),
        Index('idx_app_status', 'status'),
        Index('idx_app_submitted_at', 'submitted_at'),
        Index('idx_app_job_id', 'job_description_id'),
    )


class EmailThread(Base):
    """Email thread model for recruiter communications"""
    __tablename__ = "email_threads"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id = Column(UUID(as_uuid=True), ForeignKey("applications.id"))
    
    # Email details
    thread_id = Column(String(255))  # Gmail thread ID
    subject = Column(String(500))
    sender_email = Column(String(255))
    sender_name = Column(String(255))
    recipient_email = Column(String(255))
    
    # Message content
    message_body = Column(Text)
    message_type = Column(String(50))  # received, sent, follow_up
    sentiment = Column(String(50))  # positive, negative, neutral
    response_type = Column(String(50))  # rejection, interview_request, offer, etc.
    
    # Timing
    received_at = Column(DateTime)
    sent_at = Column(DateTime)
    responded_at = Column(DateTime)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    is_automated_response = Column(Boolean, default=False)
    
    # Relationships
    application = relationship("Application", back_populates="email_threads")


class ResumeTailoring(Base):
    """Resume tailoring session model"""
    __tablename__ = "resume_tailoring"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resume_id = Column(UUID(as_uuid=True), ForeignKey("resumes.id"), nullable=False)
    job_description_id = Column(UUID(as_uuid=True), ForeignKey("job_descriptions.id"), nullable=False)
    
    # Tailoring details
    original_content = Column(JSONB)  # Original resume content
    tailored_content = Column(JSONB)  # Tailored resume content
    changes_made = Column(JSONB)  # List of changes made
    tailoring_strategy = Column(String(100))  # Strategy used
    
    # AI model information
    model_used = Column(String(50))
    prompt_version = Column(String(20))
    processing_time = Column(Float)  # Time taken in seconds
    
    # Performance tracking
    success_score = Column(Float)  # How successful this tailoring was
    feedback_received = Column(Text)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    resume = relationship("Resume", back_populates="tailoring_sessions")


class RecruiterProfile(Base):
    """Recruiter profile model for personality learning"""
    __tablename__ = "recruiter_profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False)
    name = Column(String(255))
    company = Column(String(255))
    title = Column(String(255))
    
    # Communication patterns
    response_time_avg = Column(Float)  # Average response time in hours
    communication_style = Column(String(50))  # formal, casual, brief, detailed
    preferred_contact_time = Column(String(50))  # morning, afternoon, evening
    timezone = Column(String(50))
    
    # Interaction history
    total_interactions = Column(Integer, default=0)
    positive_responses = Column(Integer, default=0)
    negative_responses = Column(Integer, default=0)
    interview_requests = Column(Integer, default=0)
    
    # Preferences (learned from interactions)
    preferred_skills = Column(JSONB)
    preferred_experience_level = Column(String(50))
    red_flag_keywords = Column(JSONB)
    
    # Metadata
    first_contact = Column(DateTime, default=datetime.utcnow)
    last_contact = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AgentActivity(Base):
    """Agent activity tracking model"""
    __tablename__ = "agent_activities"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(String(100), nullable=False)
    agent_type = Column(String(50), nullable=False)
    
    # Activity details
    action = Column(String(100), nullable=False)
    status = Column(String(50), nullable=False)
    platform = Column(String(50))
    target_id = Column(String(255))  # Job ID, email ID, etc.
    
    # Performance metrics
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime)
    duration = Column(Float)  # Duration in seconds
    success = Column(Boolean)
    error_message = Column(Text)
    
    # Context data
    context_data = Column(JSONB)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_agent_activity_agent_id', 'agent_id'),
        Index('idx_agent_activity_start_time', 'start_time'),
        Index('idx_agent_activity_platform', 'platform'),
    )


class SystemMetrics(Base):
    """System metrics model"""
    __tablename__ = "system_metrics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float, nullable=False)
    metric_type = Column(String(50))  # counter, gauge, histogram
    labels = Column(JSONB)  # Metric labels
    
    # Metadata
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_metrics_name_timestamp', 'metric_name', 'timestamp'),
    )


# Database connection and session management
class DatabaseManager:
    """Database connection and session manager"""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.engine = create_engine(
            database_url,
            pool_size=10,
            max_overflow=20,
            pool_timeout=30,
            pool_recycle=3600
        )
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
        logger.info("Database manager initialized", database_url=database_url.split('@')[1] if '@' in database_url else database_url)
    
    def create_tables(self):
        """Create all tables"""
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created")
    
    def drop_tables(self):
        """Drop all tables (use with caution!)"""
        Base.metadata.drop_all(bind=self.engine)
        logger.warning("Database tables dropped")
    
    def get_session(self):
        """Get database session"""
        return self.SessionLocal()
    
    def health_check(self) -> bool:
        """Check database connectivity"""
        try:
            with self.engine.connect() as conn:
                conn.execute("SELECT 1")
            return True
        except Exception as e:
            logger.error("Database health check failed", error=str(e))
            return False


# Global database manager instance
_db_manager = None

def get_database_manager() -> DatabaseManager:
    """Get global database manager instance"""
    global _db_manager
    if _db_manager is None:
        from .config import get_config
        config = get_config()
        _db_manager = DatabaseManager(config.get_database_url())
    return _db_manager


def get_db_session():
    """Get database session (dependency injection helper)"""
    db_manager = get_database_manager()
    session = db_manager.get_session()
    try:
        yield session
    finally:
        session.close()


if __name__ == "__main__":
    # Example usage
    from .config import get_config
    
    config = get_config()
    db_manager = DatabaseManager(config.get_database_url())
    
    # Create tables
    db_manager.create_tables()
    
    # Test database connection
    if db_manager.health_check():
        print("Database connection successful")
    else:
        print("Database connection failed")
