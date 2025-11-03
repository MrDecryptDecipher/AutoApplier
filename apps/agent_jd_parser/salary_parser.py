"""
💰 AutoApplier-X Salary Parser
Parse and normalize salary information
"""

import re
from typing import Dict, Optional
import structlog
from ..shared import get_logger

logger = structlog.get_logger(__name__)


class SalaryParser:
    """Parse salary information"""
    
    def __init__(self):
        logger.info("Salary Parser initialized")
    
    def parse_salary(self, text: str) -> Dict[str, Optional[int]]:
        """Parse salary from text"""
        # Look for salary patterns
        patterns = [
            r'\$(\d{1,3}(?:,\d{3})*)\s*-\s*\$(\d{1,3}(?:,\d{3})*)',
            r'\$(\d{1,3}(?:,\d{3})*)',
            r'(\d{1,3})k\s*-\s*(\d{1,3})k'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if len(match.groups()) == 2:
                    min_sal = int(match.group(1).replace(',', ''))
                    max_sal = int(match.group(2).replace(',', ''))
                    return {"min": min_sal, "max": max_sal, "currency": "USD"}
                else:
                    salary = int(match.group(1).replace(',', ''))
                    return {"min": salary, "max": salary, "currency": "USD"}
        
        return {"min": None, "max": None, "currency": "USD"}
