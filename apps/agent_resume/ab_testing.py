"""
🧪 AutoApplier-X A/B Testing Framework
System to rotate resume formats, phrasing variations, and styling options with performance tracking
"""

import json
import random
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
import structlog
import numpy as np
from scipy import stats
from .cv_parser import ParsedResume
from .jd_analyzer import AnalyzedJD
from ..shared import get_logger, get_database_manager

logger = structlog.get_logger(__name__)


class TestType(Enum):
    """A/B test type enumeration"""
    SUMMARY_VARIATION = "summary_variation"
    SKILL_ORDERING = "skill_ordering"
    EXPERIENCE_PHRASING = "experience_phrasing"
    FORMAT_STYLE = "format_style"
    KEYWORD_DENSITY = "keyword_density"
    SECTION_ORDER = "section_order"
    LENGTH_OPTIMIZATION = "length_optimization"


class TestStatus(Enum):
    """Test status enumeration"""
    DRAFT = "draft"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass
class TestVariant:
    """A/B test variant structure"""
    variant_id: str
    name: str
    description: str
    changes: Dict[str, Any]  # Specific changes made for this variant
    weight: float = 0.5  # Traffic allocation (0.0 to 1.0)
    
    # Performance metrics
    applications_sent: int = 0
    responses_received: int = 0
    interviews_scheduled: int = 0
    offers_received: int = 0
    
    # Calculated metrics
    response_rate: float = 0.0
    interview_rate: float = 0.0
    offer_rate: float = 0.0
    
    def update_metrics(self):
        """Update calculated metrics"""
        if self.applications_sent > 0:
            self.response_rate = self.responses_received / self.applications_sent
            self.interview_rate = self.interviews_scheduled / self.applications_sent
            self.offer_rate = self.offers_received / self.applications_sent


@dataclass
class ABTest:
    """Complete A/B test structure"""
    test_id: str
    name: str
    description: str
    test_type: TestType
    status: TestStatus
    
    # Test configuration
    variants: List[TestVariant]
    primary_metric: str  # response_rate, interview_rate, offer_rate
    minimum_sample_size: int = 100
    confidence_level: float = 0.95
    minimum_effect_size: float = 0.05  # 5% improvement
    
    # Test period
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    duration_days: int = 30
    
    # Results
    winner_variant_id: Optional[str] = None
    statistical_significance: bool = False
    p_value: Optional[float] = None
    confidence_interval: Optional[Tuple[float, float]] = None
    
    # Metadata
    created_at: str = ""
    updated_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat()
        if not self.updated_at:
            self.updated_at = datetime.utcnow().isoformat()


class ABTestingFramework:
    """
    A/B Testing Framework for resume optimization
    Tracks performance of different resume variations and determines winners
    """
    
    def __init__(self):
        self.db_manager = get_database_manager()
        self.active_tests: Dict[str, ABTest] = {}
        self.variant_assignments: Dict[str, str] = {}  # job_id -> variant_id
        
        # Load active tests from database
        self._load_active_tests()
        
        logger.info("A/B Testing Framework initialized", active_tests=len(self.active_tests))
    
    def _load_active_tests(self):
        """Load active tests from database"""
        # This would load from database in production
        # For now, we'll start with empty state
        pass
    
    def create_test(self, name: str, description: str, test_type: TestType,
                   variants: List[TestVariant], primary_metric: str = "response_rate",
                   duration_days: int = 30) -> ABTest:
        """
        Create a new A/B test
        
        Args:
            name: Test name
            description: Test description
            test_type: Type of test being conducted
            variants: List of test variants
            primary_metric: Primary metric to optimize
            duration_days: Test duration in days
            
        Returns:
            Created ABTest object
        """
        test_id = f"test_{datetime.utcnow().timestamp()}"
        
        # Validate variants
        if len(variants) < 2:
            raise ValueError("At least 2 variants required for A/B test")
        
        total_weight = sum(v.weight for v in variants)
        if abs(total_weight - 1.0) > 0.01:
            raise ValueError("Variant weights must sum to 1.0")
        
        test = ABTest(
            test_id=test_id,
            name=name,
            description=description,
            test_type=test_type,
            status=TestStatus.DRAFT,
            variants=variants,
            primary_metric=primary_metric,
            duration_days=duration_days
        )
        
        self.active_tests[test_id] = test
        
        logger.info("A/B test created", test_id=test_id, name=name, variants=len(variants))
        return test
    
    def start_test(self, test_id: str) -> bool:
        """Start an A/B test"""
        if test_id not in self.active_tests:
            logger.error("Test not found", test_id=test_id)
            return False
        
        test = self.active_tests[test_id]
        if test.status != TestStatus.DRAFT:
            logger.error("Test cannot be started", test_id=test_id, status=test.status.value)
            return False
        
        test.status = TestStatus.RUNNING
        test.start_date = datetime.utcnow()
        test.end_date = test.start_date + timedelta(days=test.duration_days)
        test.updated_at = datetime.utcnow().isoformat()
        
        logger.info("A/B test started", test_id=test_id, end_date=test.end_date)
        return True
    
    def assign_variant(self, job_id: str, test_type: TestType) -> Optional[TestVariant]:
        """
        Assign a variant for a specific job application
        
        Args:
            job_id: Unique job identifier
            test_type: Type of test to assign variant for
            
        Returns:
            Assigned TestVariant or None if no active test
        """
        # Find active test for this type
        active_test = None
        for test in self.active_tests.values():
            if (test.test_type == test_type and 
                test.status == TestStatus.RUNNING and
                test.end_date and test.end_date > datetime.utcnow()):
                active_test = test
                break
        
        if not active_test:
            return None
        
        # Check if already assigned
        assignment_key = f"{job_id}_{test_type.value}"
        if assignment_key in self.variant_assignments:
            variant_id = self.variant_assignments[assignment_key]
            return next((v for v in active_test.variants if v.variant_id == variant_id), None)
        
        # Assign variant based on weights
        variant = self._weighted_random_assignment(active_test.variants)
        self.variant_assignments[assignment_key] = variant.variant_id
        
        logger.debug("Variant assigned", job_id=job_id, variant_id=variant.variant_id, test_type=test_type.value)
        return variant
    
    def _weighted_random_assignment(self, variants: List[TestVariant]) -> TestVariant:
        """Assign variant using weighted random selection"""
        weights = [v.weight for v in variants]
        return random.choices(variants, weights=weights)[0]
    
    def record_application(self, job_id: str, test_type: TestType, variant_id: str):
        """Record that an application was sent with a specific variant"""
        test = self._find_test_by_type(test_type)
        if not test:
            return
        
        variant = next((v for v in test.variants if v.variant_id == variant_id), None)
        if variant:
            variant.applications_sent += 1
            variant.update_metrics()
            test.updated_at = datetime.utcnow().isoformat()
            
            logger.debug("Application recorded", job_id=job_id, variant_id=variant_id)
    
    def record_response(self, job_id: str, test_type: TestType, response_type: str):
        """
        Record a response for an application
        
        Args:
            job_id: Job identifier
            test_type: Test type
            response_type: Type of response (response, interview, offer)
        """
        assignment_key = f"{job_id}_{test_type.value}"
        if assignment_key not in self.variant_assignments:
            return
        
        variant_id = self.variant_assignments[assignment_key]
        test = self._find_test_by_type(test_type)
        if not test:
            return
        
        variant = next((v for v in test.variants if v.variant_id == variant_id), None)
        if not variant:
            return
        
        # Update appropriate metric
        if response_type == "response":
            variant.responses_received += 1
        elif response_type == "interview":
            variant.interviews_scheduled += 1
        elif response_type == "offer":
            variant.offers_received += 1
        
        variant.update_metrics()
        test.updated_at = datetime.utcnow().isoformat()
        
        # Check if test should be analyzed
        self._check_test_completion(test)
        
        logger.debug("Response recorded", job_id=job_id, variant_id=variant_id, response_type=response_type)
    
    def _find_test_by_type(self, test_type: TestType) -> Optional[ABTest]:
        """Find active test by type"""
        for test in self.active_tests.values():
            if test.test_type == test_type and test.status == TestStatus.RUNNING:
                return test
        return None
    
    def _check_test_completion(self, test: ABTest):
        """Check if test has enough data for analysis"""
        total_applications = sum(v.applications_sent for v in test.variants)
        
        # Check minimum sample size
        if total_applications < test.minimum_sample_size:
            return
        
        # Check if test duration has passed
        if test.end_date and datetime.utcnow() > test.end_date:
            self.analyze_test(test.test_id)
    
    def analyze_test(self, test_id: str) -> Dict[str, Any]:
        """
        Analyze A/B test results and determine winner
        
        Args:
            test_id: Test identifier
            
        Returns:
            Analysis results
        """
        if test_id not in self.active_tests:
            raise ValueError(f"Test {test_id} not found")
        
        test = self.active_tests[test_id]
        
        # Get primary metric values for each variant
        metric_values = []
        for variant in test.variants:
            if test.primary_metric == "response_rate":
                metric_values.append(variant.response_rate)
            elif test.primary_metric == "interview_rate":
                metric_values.append(variant.interview_rate)
            elif test.primary_metric == "offer_rate":
                metric_values.append(variant.offer_rate)
            else:
                metric_values.append(0.0)
        
        # Perform statistical analysis
        if len(test.variants) == 2:
            # Two-sample t-test for A/B test
            variant_a = test.variants[0]
            variant_b = test.variants[1]
            
            # Get success counts and total counts
            if test.primary_metric == "response_rate":
                successes_a = variant_a.responses_received
                successes_b = variant_b.responses_received
            elif test.primary_metric == "interview_rate":
                successes_a = variant_a.interviews_scheduled
                successes_b = variant_b.interviews_scheduled
            else:  # offer_rate
                successes_a = variant_a.offers_received
                successes_b = variant_b.offers_received
            
            total_a = variant_a.applications_sent
            total_b = variant_b.applications_sent
            
            # Perform proportion z-test
            if total_a > 0 and total_b > 0:
                p_value, winner_idx = self._proportion_z_test(
                    successes_a, total_a, successes_b, total_b
                )
                
                test.p_value = p_value
                test.statistical_significance = p_value < (1 - test.confidence_level)
                
                if test.statistical_significance:
                    test.winner_variant_id = test.variants[winner_idx].variant_id
                    test.status = TestStatus.COMPLETED
        
        # Calculate confidence intervals
        self._calculate_confidence_intervals(test)
        
        test.updated_at = datetime.utcnow().isoformat()
        
        analysis_result = {
            "test_id": test_id,
            "status": test.status.value,
            "winner_variant_id": test.winner_variant_id,
            "statistical_significance": test.statistical_significance,
            "p_value": test.p_value,
            "confidence_interval": test.confidence_interval,
            "variants": [
                {
                    "variant_id": v.variant_id,
                    "name": v.name,
                    "applications_sent": v.applications_sent,
                    "response_rate": v.response_rate,
                    "interview_rate": v.interview_rate,
                    "offer_rate": v.offer_rate
                }
                for v in test.variants
            ]
        }
        
        logger.info("Test analyzed", test_id=test_id, 
                   winner=test.winner_variant_id, 
                   significant=test.statistical_significance)
        
        return analysis_result
    
    def _proportion_z_test(self, x1: int, n1: int, x2: int, n2: int) -> Tuple[float, int]:
        """
        Perform two-proportion z-test
        
        Returns:
            Tuple of (p_value, winner_index)
        """
        if n1 == 0 or n2 == 0:
            return 1.0, 0
        
        p1 = x1 / n1
        p2 = x2 / n2
        
        # Pooled proportion
        p_pool = (x1 + x2) / (n1 + n2)
        
        # Standard error
        se = np.sqrt(p_pool * (1 - p_pool) * (1/n1 + 1/n2))
        
        if se == 0:
            return 1.0, 0
        
        # Z-statistic
        z = (p1 - p2) / se
        
        # Two-tailed p-value
        p_value = 2 * (1 - stats.norm.cdf(abs(z)))
        
        # Winner is variant with higher proportion
        winner_idx = 0 if p1 > p2 else 1
        
        return p_value, winner_idx
    
    def _calculate_confidence_intervals(self, test: ABTest):
        """Calculate confidence intervals for test results"""
        # Simplified implementation for primary metric
        intervals = []
        
        for variant in test.variants:
            if variant.applications_sent > 0:
                if test.primary_metric == "response_rate":
                    p = variant.response_rate
                elif test.primary_metric == "interview_rate":
                    p = variant.interview_rate
                else:
                    p = variant.offer_rate
                
                n = variant.applications_sent
                
                # Wilson score interval
                z = stats.norm.ppf(1 - (1 - test.confidence_level) / 2)
                denominator = 1 + z**2 / n
                centre = (p + z**2 / (2 * n)) / denominator
                half_width = z * np.sqrt((p * (1 - p) + z**2 / (4 * n)) / n) / denominator
                
                intervals.append((centre - half_width, centre + half_width))
            else:
                intervals.append((0.0, 0.0))
        
        test.confidence_interval = intervals
    
    def get_test_summary(self, test_id: str) -> Dict[str, Any]:
        """Get summary of test results"""
        if test_id not in self.active_tests:
            return {}
        
        test = self.active_tests[test_id]
        
        return {
            "test_id": test_id,
            "name": test.name,
            "status": test.status.value,
            "test_type": test.test_type.value,
            "primary_metric": test.primary_metric,
            "start_date": test.start_date.isoformat() if test.start_date else None,
            "end_date": test.end_date.isoformat() if test.end_date else None,
            "variants": len(test.variants),
            "total_applications": sum(v.applications_sent for v in test.variants),
            "winner": test.winner_variant_id,
            "significant": test.statistical_significance
        }
    
    def get_all_tests(self) -> List[Dict[str, Any]]:
        """Get summary of all tests"""
        return [self.get_test_summary(test_id) for test_id in self.active_tests.keys()]
    
    def stop_test(self, test_id: str, reason: str = "Manual stop"):
        """Stop a running test"""
        if test_id in self.active_tests:
            test = self.active_tests[test_id]
            if test.status == TestStatus.RUNNING:
                test.status = TestStatus.COMPLETED
                test.updated_at = datetime.utcnow().isoformat()
                logger.info("Test stopped", test_id=test_id, reason=reason)
    
    def create_summary_variation_test(self, base_summary: str, variations: List[str]) -> ABTest:
        """Create a test for summary variations"""
        variants = []
        for i, variation in enumerate(variations):
            variant = TestVariant(
                variant_id=f"summary_var_{i}",
                name=f"Summary Variation {i+1}",
                description=f"Summary variation: {variation[:50]}...",
                changes={"summary": variation},
                weight=1.0 / len(variations)
            )
            variants.append(variant)
        
        return self.create_test(
            name="Summary Variation Test",
            description="Testing different professional summary variations",
            test_type=TestType.SUMMARY_VARIATION,
            variants=variants,
            primary_metric="response_rate"
        )
    
    def create_skill_ordering_test(self, skill_orders: List[Dict[str, List[str]]]) -> ABTest:
        """Create a test for skill ordering variations"""
        variants = []
        for i, skill_order in enumerate(skill_orders):
            variant = TestVariant(
                variant_id=f"skill_order_{i}",
                name=f"Skill Order {i+1}",
                description=f"Skill ordering variation {i+1}",
                changes={"skills": skill_order},
                weight=1.0 / len(skill_orders)
            )
            variants.append(variant)
        
        return self.create_test(
            name="Skill Ordering Test",
            description="Testing different skill section orderings",
            test_type=TestType.SKILL_ORDERING,
            variants=variants,
            primary_metric="response_rate"
        )


if __name__ == "__main__":
    # Example usage
    framework = ABTestingFramework()
    
    # Create a summary variation test
    summaries = [
        "Experienced software engineer with 5+ years in web development.",
        "Full-stack developer specializing in React and Node.js with proven track record.",
        "Senior developer with expertise in modern web technologies and agile methodologies."
    ]
    
    test = framework.create_summary_variation_test("Base summary", summaries)
    framework.start_test(test.test_id)
    
    print(f"Created test: {test.name}")
    print("A/B Testing Framework ready for use")
