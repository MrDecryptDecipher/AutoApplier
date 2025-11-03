"""
🎯 AutoApplier-X Project Scorer
Score GitHub projects for CV relevance
"""

from typing import Dict, List, Any
import structlog
from ..shared import get_logger

logger = structlog.get_logger(__name__)


class ProjectScorer:
    """Score GitHub projects for CV relevance"""
    
    def __init__(self):
        logger.info("Project Scorer initialized")
    
    def score_project(self, project_data: Dict[str, Any]) -> float:
        """Score a project for CV relevance"""
        return 0.75
