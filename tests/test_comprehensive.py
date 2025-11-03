"""
🧪 AutoApplier-X Comprehensive Test Suite
Tests for all core components and integration points
"""

import pytest
import asyncio
import json
import tempfile
import os
from datetime import datetime
from pathlib import Path

# Import all components to test
from apps.shared import (
    SecurityVault, ProxyManager, AutoApplierLogger, AutoApplierConfig,
    DatabaseManager, BaseAgent, AgentCoordinator
)
from apps.agent_resume import (
    CVParser, JDAnalyzer, CVTailor, RoleTemplateManager, ABTestingFramework,
    ATSOptimizer, ParsedResume, AnalyzedJD, RoleType, TailoringStrategy
)


class TestSecurityVault:
    """Test security vault functionality"""
    
    def setup_method(self):
        """Setup test vault"""
        self.vault = SecurityVault(vault_path="test_vault.enc")
    
    def teardown_method(self):
        """Cleanup test vault"""
        if os.path.exists("test_vault.enc"):
            os.remove("test_vault.enc")
    
    def test_store_and_retrieve_api_key(self):
        """Test storing and retrieving API keys"""
        # Store API key
        self.vault.store_credential('openai', 'api_key', {'api_key': 'test-key-123'})
        
        # Retrieve API key
        retrieved = self.vault.get_credential('openai', 'api_key')
        assert retrieved['api_key'] == 'test-key-123'
    
    def test_store_oauth_token(self):
        """Test OAuth token storage"""
        token_data = {
            'access_token': 'access-123',
            'refresh_token': 'refresh-456',
            'expires_at': '2024-12-31T23:59:59Z'
        }
        
        self.vault.store_credential('gmail', 'oauth_token', token_data)
        retrieved = self.vault.get_credential('gmail', 'oauth_token')
        
        assert retrieved['access_token'] == 'access-123'
        assert retrieved['refresh_token'] == 'refresh-456'
    
    def test_vault_persistence(self):
        """Test vault data persistence"""
        # Store data
        self.vault.store_credential('test_service', 'test_type', {'data': 'test_value'})
        
        # Create new vault instance (should load existing data)
        new_vault = SecurityVault(vault_path="test_vault.enc")
        retrieved = new_vault.get_credential('test_service', 'test_type')
        
        assert retrieved['data'] == 'test_value'


class TestProxyManager:
    """Test proxy management functionality"""
    
    def setup_method(self):
        """Setup proxy manager"""
        self.proxy_manager = ProxyManager()
    
    @pytest.mark.asyncio
    async def test_get_proxy_session(self):
        """Test proxy session allocation"""
        proxy, user_agent = await self.proxy_manager.get_proxy_session(platform='linkedin')
        
        # Should return user agent even if no proxy available
        assert user_agent is not None
        assert user_agent.user_agent is not None
        assert user_agent.browser in ['Chrome', 'Firefox']
    
    @pytest.mark.asyncio
    async def test_health_check(self):
        """Test proxy manager health check"""
        health = await self.proxy_manager.health_check()
        
        assert 'total_proxies' in health
        assert 'available_proxies' in health
        assert 'user_agent_profiles' in health
        assert health['user_agent_profiles'] > 0


class TestConfiguration:
    """Test configuration management"""
    
    def test_config_initialization(self):
        """Test configuration initialization"""
        config = AutoApplierConfig()
        
        assert config.env is not None
        assert config.database is not None
        assert config.api is not None
        assert config.platforms is not None
    
    def test_database_url_generation(self):
        """Test database URL generation"""
        config = AutoApplierConfig()
        db_url = config.get_database_url()
        
        assert 'postgresql://' in db_url
        assert config.database.host in db_url
        assert str(config.database.port) in db_url
    
    def test_platform_configuration(self):
        """Test platform-specific configuration"""
        config = AutoApplierConfig()
        
        linkedin_config = config.get_platform_config('linkedin')
        assert linkedin_config is not None
        assert linkedin_config.max_daily_applications > 0
        
        assert config.is_platform_enabled('linkedin')


class TestCVParser:
    """Test CV parsing functionality"""
    
    def setup_method(self):
        """Setup CV parser"""
        self.parser = CVParser()
    
    def test_contact_info_parsing(self):
        """Test contact information extraction"""
        content = [
            "John Doe",
            "john.doe@email.com",
            "(555) 123-4567",
            "linkedin.com/in/johndoe",
            "github.com/johndoe"
        ]
        
        contact = self.parser._parse_contact_info(content)
        
        assert contact.name == "John Doe"
        assert contact.email == "john.doe@email.com"
        assert contact.phone == "(555) 123-4567"
        assert "linkedin.com/in/johndoe" in contact.linkedin
        assert "github.com/johndoe" in contact.github
    
    def test_skills_parsing(self):
        """Test skills section parsing"""
        content = [
            "Programming Languages: Python, JavaScript, Java",
            "Frameworks: React, Django, Flask",
            "Databases: PostgreSQL, MongoDB"
        ]
        
        skills = self.parser._parse_skills(content)
        
        assert 'general' in skills
        assert len(skills['general']) > 0
    
    def test_json_serialization(self):
        """Test resume JSON serialization"""
        resume = ParsedResume()
        resume.contact_info.name = "Test User"
        resume.summary = "Test summary"
        
        json_str = self.parser.to_json(resume)
        parsed_json = json.loads(json_str)
        
        assert parsed_json['contact_info']['name'] == "Test User"
        assert parsed_json['summary'] == "Test summary"


class TestJDAnalyzer:
    """Test job description analysis"""
    
    def setup_method(self):
        """Setup JD analyzer"""
        self.analyzer = JDAnalyzer()
    
    def test_text_preprocessing(self):
        """Test job description text preprocessing"""
        raw_text = """
        <p>Senior Python Developer</p>
        
        We are looking for a    senior developer...
        
        Requirements:
        • 5+ years Python
        • Django/Flask experience
        """
        
        cleaned = self.analyzer._preprocess_jd_text(raw_text)
        
        assert '<p>' not in cleaned
        assert '•' not in cleaned
        assert 'Senior Python Developer' in cleaned
    
    @pytest.mark.asyncio
    async def test_red_flag_detection(self):
        """Test red flag detection in job descriptions"""
        jd_text = "We're a work hard play hard environment looking for a rockstar ninja developer"
        
        # Create a mock AnalyzedJD
        analyzed_jd = AnalyzedJD()
        analyzed_jd.title = "Test Job"
        
        red_flags = await self.analyzer._detect_red_flags(jd_text, analyzed_jd)
        
        # Should detect culture red flags
        culture_flags = [flag for flag in red_flags if flag.type == "culture"]
        assert len(culture_flags) > 0


class TestCVTailor:
    """Test CV tailoring functionality"""
    
    def setup_method(self):
        """Setup CV tailor"""
        self.tailor = CVTailor()
    
    def test_deep_copy_resume(self):
        """Test resume deep copying"""
        original = ParsedResume()
        original.summary = "Original summary"
        original.skills = {"Python": ["Django", "Flask"]}
        
        copy = self.tailor._deep_copy_resume(original)
        
        # Modify copy
        copy.summary = "Modified summary"
        copy.skills["Python"].append("FastAPI")
        
        # Original should be unchanged
        assert original.summary == "Original summary"
        assert "FastAPI" not in original.skills["Python"]
    
    def test_skill_reordering(self):
        """Test skill reordering based on job requirements"""
        skills = {
            "Programming": ["Java", "Python", "JavaScript"],
            "Frameworks": ["Spring", "React", "Django"]
        }
        
        # Mock job description requiring Python
        jd = AnalyzedJD()
        from apps.agent_resume.jd_analyzer import Skill
        jd.skills_required = [Skill(name="Python", category="programming")]
        
        reordered = self.tailor._reorder_skills(skills, jd)
        
        # Python should be first in programming list
        assert reordered["Programming"][0] == "Python"


class TestRoleTemplates:
    """Test role template system"""
    
    def setup_method(self):
        """Setup role template manager"""
        self.manager = RoleTemplateManager()
    
    def test_template_initialization(self):
        """Test template initialization"""
        templates = self.manager.get_all_templates()
        
        assert len(templates) >= 10
        assert RoleType.RUST_INFRA in templates
        assert RoleType.ML_OPS in templates
        assert RoleType.WEB3_DEV in templates
    
    def test_rust_infra_template(self):
        """Test Rust infrastructure template"""
        template = self.manager.get_template(RoleType.RUST_INFRA)
        
        assert template is not None
        assert "Rust" in template.skills_template.get("Programming Languages", [])
        assert template.technical_focus > 0.8
        assert "performance optimization" in template.experience_keywords
    
    def test_role_suggestion(self):
        """Test role type suggestion"""
        # Create resume with Rust-related content
        resume = ParsedResume()
        resume.summary = "Experienced Rust developer with systems programming background"
        resume.skills = {"Programming": ["Rust", "C++", "Go"]}
        
        suggested_role = self.manager.suggest_role_type(resume)
        
        # Should suggest Rust infrastructure or similar technical role
        assert suggested_role in [RoleType.RUST_INFRA, RoleType.BACKEND, RoleType.FULL_STACK]


class TestABTesting:
    """Test A/B testing framework"""
    
    def setup_method(self):
        """Setup A/B testing framework"""
        self.framework = ABTestingFramework()
    
    def test_test_creation(self):
        """Test A/B test creation"""
        from apps.agent_resume.ab_testing import TestVariant, TestType
        
        variants = [
            TestVariant("var_a", "Variant A", "First variant", {}, 0.5),
            TestVariant("var_b", "Variant B", "Second variant", {}, 0.5)
        ]
        
        test = self.framework.create_test(
            "Test Summary Variations",
            "Testing different summary approaches",
            TestType.SUMMARY_VARIATION,
            variants
        )
        
        assert test.test_id is not None
        assert len(test.variants) == 2
        assert test.test_type == TestType.SUMMARY_VARIATION
    
    def test_variant_assignment(self):
        """Test variant assignment"""
        from apps.agent_resume.ab_testing import TestVariant, TestType
        
        variants = [
            TestVariant("var_a", "Variant A", "First variant", {}, 0.7),
            TestVariant("var_b", "Variant B", "Second variant", {}, 0.3)
        ]
        
        test = self.framework.create_test(
            "Test Assignment",
            "Testing variant assignment",
            TestType.SUMMARY_VARIATION,
            variants
        )
        
        self.framework.start_test(test.test_id)
        
        # Test assignment
        assigned = self.framework.assign_variant("job_123", TestType.SUMMARY_VARIATION)
        assert assigned is not None
        assert assigned.variant_id in ["var_a", "var_b"]
    
    def test_statistical_analysis(self):
        """Test statistical analysis"""
        # Test proportion z-test
        p_value, winner = self.framework._proportion_z_test(15, 100, 10, 100)
        
        assert 0 <= p_value <= 1
        assert winner in [0, 1]


class TestATSOptimizer:
    """Test ATS optimization"""
    
    def setup_method(self):
        """Setup ATS optimizer"""
        self.optimizer = ATSOptimizer()
    
    def test_compatibility_analysis(self):
        """Test ATS compatibility analysis"""
        # Create resume with missing elements
        resume = ParsedResume()
        resume.contact_info.name = "Test User"
        # Missing email and phone
        
        issues = self.optimizer._analyze_ats_compatibility(resume)
        
        # Should find missing contact info issues
        contact_issues = [issue for issue in issues if issue.issue_type == "missing_contact"]
        assert len(contact_issues) > 0
    
    def test_keyword_analysis(self):
        """Test keyword analysis"""
        resume = ParsedResume()
        resume.summary = "Python developer with Django experience"
        resume.skills = {"Programming": ["Python", "JavaScript"]}
        
        # Mock job description
        jd = AnalyzedJD()
        from apps.agent_resume.jd_analyzer import Skill
        jd.skills_required = [
            Skill(name="Python", category="programming"),
            Skill(name="Django", category="framework"),
            Skill(name="React", category="framework")
        ]
        jd.keywords = ["Python", "Django", "React"]
        
        analysis = self.optimizer._analyze_keywords(resume, jd)
        
        assert analysis.total_keywords == 3
        assert analysis.matched_keywords >= 2  # Python and Django should match
        assert "React" in analysis.missing_keywords
    
    def test_compatibility_scoring(self):
        """Test compatibility score calculation"""
        from apps.agent_resume.ats_optimizer import ATSIssue
        
        issues = [
            ATSIssue("test", "critical", "Critical issue", "Fix it", "section", 1.0),
            ATSIssue("test", "medium", "Medium issue", "Fix it", "section", 0.8)
        ]
        
        score = self.optimizer._calculate_compatibility_score(issues)
        
        assert 0 <= score <= 1
        assert score < 1  # Should be penalized for issues


class TestIntegration:
    """Test system integration"""
    
    @pytest.mark.asyncio
    async def test_end_to_end_resume_processing(self):
        """Test complete resume processing pipeline"""
        # Create sample resume
        resume = ParsedResume()
        resume.contact_info.name = "John Doe"
        resume.contact_info.email = "john@example.com"
        resume.summary = "Software engineer with Python experience"
        resume.skills = {"Programming": ["Python", "JavaScript"]}
        
        # Create sample job description
        jd = AnalyzedJD()
        jd.title = "Senior Python Developer"
        from apps.agent_resume.jd_analyzer import Skill
        jd.skills_required = [
            Skill(name="Python", category="programming"),
            Skill(name="Django", category="framework")
        ]
        
        # Test CV tailoring
        tailor = CVTailor()
        tailoring_result = await tailor.tailor_resume(resume, jd, TailoringStrategy.MODERATE)
        
        assert tailoring_result.tailored_resume is not None
        assert tailoring_result.match_score_improvement >= 0
        
        # Test ATS optimization
        optimizer = ATSOptimizer()
        ats_result = optimizer.optimize_resume(tailoring_result.tailored_resume, jd)
        
        assert ats_result.compatibility_score > 0
        assert ats_result.optimized_resume is not None
    
    def test_logging_integration(self):
        """Test logging system integration"""
        logger = AutoApplierLogger()
        
        # Test application logging
        logger.log_application_submitted(
            platform="linkedin",
            job_id="test_job_123",
            job_title="Test Job",
            company="Test Company",
            cv_version="v1.0"
        )
        
        # Test CV tailoring logging
        logger.log_cv_tailoring(
            job_id="test_job_123",
            original_cv="original.docx",
            tailored_cv="tailored.docx",
            tailoring_time=1.5,
            changes_made=["Enhanced summary", "Added skills"]
        )
        
        # Should not raise exceptions
        assert True


class TestAgentFramework:
    """Test agent framework"""
    
    def setup_method(self):
        """Setup agent framework"""
        self.coordinator = AgentCoordinator()
    
    @pytest.mark.asyncio
    async def test_agent_registration(self):
        """Test agent registration"""
        # Create a simple test agent
        class TestAgent(BaseAgent):
            async def on_start(self):
                pass
            
            async def on_stop(self):
                pass
            
            async def on_pause(self):
                pass
            
            async def on_resume(self):
                pass
            
            async def handle_task_request(self, message):
                pass
        
        agent = TestAgent("test_agent", "test_type")
        await self.coordinator.register_agent(agent)
        
        assert "test_agent" in self.coordinator.agents
        assert self.coordinator.agents["test_agent"] == agent
    
    @pytest.mark.asyncio
    async def test_health_check(self):
        """Test coordinator health check"""
        health = await self.coordinator.health_check()
        
        assert "coordinator_running" in health
        assert "total_agents" in health
        assert "healthy_agents" in health


# Test runner function
def run_comprehensive_tests():
    """Run all comprehensive tests"""
    print("🧪 Running AutoApplier-X Comprehensive Test Suite...")
    
    # Run pytest with verbose output
    pytest_args = [
        __file__,
        "-v",
        "--tb=short",
        "--color=yes"
    ]
    
    exit_code = pytest.main(pytest_args)
    
    if exit_code == 0:
        print("✅ All tests passed!")
    else:
        print("❌ Some tests failed!")
    
    return exit_code


if __name__ == "__main__":
    run_comprehensive_tests()
