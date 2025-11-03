"""
🔍 AutoApplier-X Job Description Parser Agent
Advanced job description analysis and scoring system
"""

from .jd_parser_engine import JDParserEngine
from .job_scorer import JobScorer
from .company_analyzer import CompanyAnalyzer
from .requirement_extractor import RequirementExtractor
from .salary_parser import SalaryParser

__version__ = "1.0.0"
__author__ = "AutoApplier-X Team"

__all__ = [
    "JDParserEngine",
    "JobScorer",
    "CompanyAnalyzer", 
    "RequirementExtractor",
    "SalaryParser"
]
