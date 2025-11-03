"""
📄 AutoApplier-X Resume Engine
Comprehensive CV processing system with AI-powered tailoring and optimization
"""

from .cv_parser import CVParser, ParsedResume, ContactInfo, WorkExperience, Education, Project, Certification
from .jd_analyzer import JDAnalyzer, AnalyzedJD, Skill, Requirement, CompanyInfo, RedFlag, ExperienceLevel, JobType
from .cv_tailor import CVTailor, TailoringStrategy, TailoringResult, TailoringChange
from .role_templates import RoleTemplateManager, RoleTemplate, RoleType, TemplateSection
from .ab_testing import ABTestingFramework, ABTest, TestVariant, TestType, TestStatus
from .ats_optimizer import ATSOptimizer, ATSOptimizationResult, ATSIssue, KeywordAnalysis, ATSCompatibilityLevel
from .resume_api import app as resume_api_app

__version__ = "1.0.0"
__author__ = "AutoApplier-X Team"

# Export all main classes and functions
__all__ = [
    # CV Parser
    "CVParser",
    "ParsedResume",
    "ContactInfo",
    "WorkExperience",
    "Education",
    "Project",
    "Certification",
    
    # JD Analyzer
    "JDAnalyzer",
    "AnalyzedJD",
    "Skill",
    "Requirement",
    "CompanyInfo",
    "RedFlag",
    "ExperienceLevel",
    "JobType",
    
    # CV Tailor
    "CVTailor",
    "TailoringStrategy",
    "TailoringResult",
    "TailoringChange",
    
    # Role Templates
    "RoleTemplateManager",
    "RoleTemplate",
    "RoleType",
    "TemplateSection",
    
    # A/B Testing
    "ABTestingFramework",
    "ABTest",
    "TestVariant",
    "TestType",
    "TestStatus",
    
    # ATS Optimizer
    "ATSOptimizer",
    "ATSOptimizationResult",
    "ATSIssue",
    "KeywordAnalysis",
    "ATSCompatibilityLevel",
    
    # API
    "resume_api_app"
]
