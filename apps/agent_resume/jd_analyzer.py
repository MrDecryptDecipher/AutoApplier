"""
🧠 AutoApplier-X Job Description Analyzer
GPT-4/Claude integration for job context extraction, requirement parsing, and skill matching
"""

import re
import json
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import structlog
import openai
import anthropic
from ..shared import get_api_key, get_logger, PerformanceMonitor

logger = structlog.get_logger(__name__)


class ExperienceLevel(Enum):
    """Experience level enumeration"""
    ENTRY = "entry"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    PRINCIPAL = "principal"
    EXECUTIVE = "executive"


class JobType(Enum):
    """Job type enumeration"""
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    FREELANCE = "freelance"
    INTERNSHIP = "internship"
    TEMPORARY = "temporary"


@dataclass
class Skill:
    """Skill requirement structure"""
    name: str
    category: str  # programming, framework, tool, soft_skill, etc.
    required: bool = True
    experience_years: Optional[int] = None
    proficiency_level: str = "intermediate"  # beginner, intermediate, advanced, expert


@dataclass
class Requirement:
    """Job requirement structure"""
    type: str  # education, experience, skill, certification
    description: str
    required: bool = True
    alternatives: List[str] = None
    
    def __post_init__(self):
        if self.alternatives is None:
            self.alternatives = []


@dataclass
class CompanyInfo:
    """Company information structure"""
    name: str = ""
    size: str = ""  # startup, small, medium, large, enterprise
    industry: str = ""
    culture: str = ""
    benefits: List[str] = None
    
    def __post_init__(self):
        if self.benefits is None:
            self.benefits = []


@dataclass
class RedFlag:
    """Red flag detection structure"""
    type: str  # salary, workload, culture, scam, etc.
    description: str
    severity: str  # low, medium, high, critical
    confidence: float  # 0.0 to 1.0


@dataclass
class AnalyzedJD:
    """Complete analyzed job description structure"""
    # Basic information
    title: str = ""
    company: CompanyInfo = None
    location: str = ""
    job_type: JobType = JobType.FULL_TIME
    experience_level: ExperienceLevel = ExperienceLevel.MID
    
    # Compensation
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    currency: str = "USD"
    equity: bool = False
    
    # Requirements
    skills_required: List[Skill] = None
    skills_preferred: List[Skill] = None
    requirements: List[Requirement] = None
    
    # Job details
    responsibilities: List[str] = None
    team_size: Optional[int] = None
    remote_policy: str = "unknown"  # remote, hybrid, onsite, unknown
    
    # Analysis results
    match_score: float = 0.0  # 0.0 to 1.0
    red_flags: List[RedFlag] = None
    keywords: List[str] = None
    sentiment: str = "neutral"  # positive, neutral, negative
    
    # Metadata
    analyzed_at: str = ""
    analyzer_model: str = ""
    processing_time: float = 0.0
    
    def __post_init__(self):
        if self.company is None:
            self.company = CompanyInfo()
        if self.skills_required is None:
            self.skills_required = []
        if self.skills_preferred is None:
            self.skills_preferred = []
        if self.requirements is None:
            self.requirements = []
        if self.responsibilities is None:
            self.responsibilities = []
        if self.red_flags is None:
            self.red_flags = []
        if self.keywords is None:
            self.keywords = []
        if not self.analyzed_at:
            self.analyzed_at = datetime.utcnow().isoformat()


class JDAnalyzer:
    """
    Advanced Job Description Analyzer using GPT-4 and Claude
    Extracts requirements, skills, and provides match scoring
    """
    
    def __init__(self, preferred_model: str = "gpt-4"):
        self.preferred_model = preferred_model
        self.openai_client = None
        self.anthropic_client = None
        self.performance_monitor = PerformanceMonitor(get_logger())
        
        # Initialize API clients
        self._init_api_clients()
        
        # Skill categories for classification
        self.skill_categories = {
            'programming': ['python', 'javascript', 'java', 'c++', 'rust', 'go', 'typescript'],
            'frameworks': ['react', 'angular', 'vue', 'django', 'flask', 'spring', 'express'],
            'databases': ['postgresql', 'mysql', 'mongodb', 'redis', 'elasticsearch'],
            'cloud': ['aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform'],
            'tools': ['git', 'jenkins', 'jira', 'confluence', 'slack'],
            'soft_skills': ['leadership', 'communication', 'teamwork', 'problem-solving']
        }
        
        logger.info("JD Analyzer initialized", preferred_model=preferred_model)
    
    def _init_api_clients(self):
        """Initialize API clients for LLM services"""
        try:
            openai_key = get_api_key('openai')
            if openai_key:
                self.openai_client = openai.AsyncOpenAI(api_key=openai_key)
                logger.info("OpenAI client initialized")
        except Exception as e:
            logger.warning("Failed to initialize OpenAI client", error=str(e))
        
        try:
            anthropic_key = get_api_key('anthropic')
            if anthropic_key:
                self.anthropic_client = anthropic.AsyncAnthropic(api_key=anthropic_key)
                logger.info("Anthropic client initialized")
        except Exception as e:
            logger.warning("Failed to initialize Anthropic client", error=str(e))
    
    async def analyze_job_description(self, jd_text: str, jd_url: str = None) -> AnalyzedJD:
        """
        Analyze a job description and extract structured information
        
        Args:
            jd_text: Raw job description text
            jd_url: Optional URL of the job posting
            
        Returns:
            AnalyzedJD object with structured analysis
        """
        operation_id = f"jd_analysis_{datetime.utcnow().timestamp()}"
        self.performance_monitor.start_timer(operation_id)
        
        try:
            # Clean and preprocess the text
            cleaned_text = self._preprocess_jd_text(jd_text)
            
            # Analyze using LLM
            analysis_result = await self._llm_analyze(cleaned_text)
            
            # Post-process and structure the results
            analyzed_jd = self._structure_analysis(analysis_result, cleaned_text)
            
            # Calculate match score (placeholder - will be enhanced with user profile)
            analyzed_jd.match_score = await self._calculate_match_score(analyzed_jd)
            
            # Detect red flags
            analyzed_jd.red_flags = await self._detect_red_flags(cleaned_text, analyzed_jd)
            
            # Record performance
            processing_time = self.performance_monitor.end_timer(operation_id, "jd_analysis")
            analyzed_jd.processing_time = processing_time
            analyzed_jd.analyzer_model = self.preferred_model
            
            logger.info("Job description analyzed successfully",
                       title=analyzed_jd.title,
                       company=analyzed_jd.company.name,
                       match_score=analyzed_jd.match_score,
                       processing_time=processing_time)
            
            return analyzed_jd
            
        except Exception as e:
            self.performance_monitor.end_timer(operation_id, "jd_analysis")
            logger.error("Failed to analyze job description", error=str(e))
            raise
    
    def _preprocess_jd_text(self, text: str) -> str:
        """Clean and preprocess job description text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove HTML tags if present
        text = re.sub(r'<[^>]+>', '', text)
        
        # Remove special characters that might confuse the LLM
        text = re.sub(r'[^\w\s\-.,;:()\[\]{}$%&@#!?/\\]', '', text)
        
        # Limit length to prevent token limits
        if len(text) > 8000:
            text = text[:8000] + "..."
        
        return text.strip()
    
    async def _llm_analyze(self, jd_text: str) -> Dict[str, Any]:
        """Use LLM to analyze job description"""
        prompt = self._create_analysis_prompt(jd_text)
        
        if self.preferred_model.startswith("gpt") and self.openai_client:
            return await self._analyze_with_openai(prompt)
        elif self.preferred_model.startswith("claude") and self.anthropic_client:
            return await self._analyze_with_anthropic(prompt)
        else:
            # Fallback to available client
            if self.openai_client:
                return await self._analyze_with_openai(prompt)
            elif self.anthropic_client:
                return await self._analyze_with_anthropic(prompt)
            else:
                raise Exception("No LLM client available")
    
    def _create_analysis_prompt(self, jd_text: str) -> str:
        """Create analysis prompt for LLM"""
        return f"""
Analyze the following job description and extract structured information. Return a JSON object with the following structure:

{{
    "title": "job title",
    "company": {{
        "name": "company name",
        "size": "startup|small|medium|large|enterprise",
        "industry": "industry sector",
        "culture": "company culture description"
    }},
    "location": "job location",
    "job_type": "full_time|part_time|contract|freelance|internship",
    "experience_level": "entry|junior|mid|senior|lead|principal|executive",
    "salary_min": null or number,
    "salary_max": null or number,
    "currency": "USD|EUR|GBP|etc",
    "skills_required": [
        {{
            "name": "skill name",
            "category": "programming|framework|database|cloud|tool|soft_skill",
            "required": true|false,
            "experience_years": null or number,
            "proficiency_level": "beginner|intermediate|advanced|expert"
        }}
    ],
    "skills_preferred": [similar structure to skills_required],
    "requirements": [
        {{
            "type": "education|experience|skill|certification",
            "description": "requirement description",
            "required": true|false,
            "alternatives": ["alternative options"]
        }}
    ],
    "responsibilities": ["list of key responsibilities"],
    "team_size": null or number,
    "remote_policy": "remote|hybrid|onsite|unknown",
    "keywords": ["important keywords from the JD"],
    "sentiment": "positive|neutral|negative"
}}

Job Description:
{jd_text}

Provide only the JSON response, no additional text.
"""
    
    async def _analyze_with_openai(self, prompt: str) -> Dict[str, Any]:
        """Analyze using OpenAI GPT"""
        try:
            response = await self.openai_client.chat.completions.create(
                model=self.preferred_model,
                messages=[
                    {"role": "system", "content": "You are an expert job description analyzer. Extract structured information and return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=2000
            )
            
            content = response.choices[0].message.content
            return json.loads(content)
            
        except Exception as e:
            logger.error("OpenAI analysis failed", error=str(e))
            raise
    
    async def _analyze_with_anthropic(self, prompt: str) -> Dict[str, Any]:
        """Analyze using Anthropic Claude"""
        try:
            response = await self.anthropic_client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=2000,
                temperature=0.1,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            content = response.content[0].text
            return json.loads(content)
            
        except Exception as e:
            logger.error("Anthropic analysis failed", error=str(e))
            raise
    
    def _structure_analysis(self, analysis_result: Dict[str, Any], original_text: str) -> AnalyzedJD:
        """Structure the LLM analysis result into AnalyzedJD object"""
        analyzed_jd = AnalyzedJD()
        
        # Basic information
        analyzed_jd.title = analysis_result.get('title', '')
        analyzed_jd.location = analysis_result.get('location', '')
        
        # Job type and experience level
        try:
            analyzed_jd.job_type = JobType(analysis_result.get('job_type', 'full_time'))
        except ValueError:
            analyzed_jd.job_type = JobType.FULL_TIME
        
        try:
            analyzed_jd.experience_level = ExperienceLevel(analysis_result.get('experience_level', 'mid'))
        except ValueError:
            analyzed_jd.experience_level = ExperienceLevel.MID
        
        # Company information
        company_data = analysis_result.get('company', {})
        analyzed_jd.company = CompanyInfo(
            name=company_data.get('name', ''),
            size=company_data.get('size', ''),
            industry=company_data.get('industry', ''),
            culture=company_data.get('culture', '')
        )
        
        # Salary information
        analyzed_jd.salary_min = analysis_result.get('salary_min')
        analyzed_jd.salary_max = analysis_result.get('salary_max')
        analyzed_jd.currency = analysis_result.get('currency', 'USD')
        
        # Skills
        analyzed_jd.skills_required = [
            Skill(**skill) for skill in analysis_result.get('skills_required', [])
        ]
        analyzed_jd.skills_preferred = [
            Skill(**skill) for skill in analysis_result.get('skills_preferred', [])
        ]
        
        # Requirements
        analyzed_jd.requirements = [
            Requirement(**req) for req in analysis_result.get('requirements', [])
        ]
        
        # Other fields
        analyzed_jd.responsibilities = analysis_result.get('responsibilities', [])
        analyzed_jd.team_size = analysis_result.get('team_size')
        analyzed_jd.remote_policy = analysis_result.get('remote_policy', 'unknown')
        analyzed_jd.keywords = analysis_result.get('keywords', [])
        analyzed_jd.sentiment = analysis_result.get('sentiment', 'neutral')
        
        return analyzed_jd
    
    async def _calculate_match_score(self, analyzed_jd: AnalyzedJD) -> float:
        """Calculate match score (placeholder implementation)"""
        # This would be enhanced with user profile matching
        score = 0.5  # Base score
        
        # Adjust based on experience level
        if analyzed_jd.experience_level in [ExperienceLevel.MID, ExperienceLevel.SENIOR]:
            score += 0.2
        
        # Adjust based on remote policy
        if analyzed_jd.remote_policy in ['remote', 'hybrid']:
            score += 0.1
        
        # Adjust based on sentiment
        if analyzed_jd.sentiment == 'positive':
            score += 0.1
        elif analyzed_jd.sentiment == 'negative':
            score -= 0.2
        
        return min(1.0, max(0.0, score))
    
    async def _detect_red_flags(self, jd_text: str, analyzed_jd: AnalyzedJD) -> List[RedFlag]:
        """Detect potential red flags in job description"""
        red_flags = []
        text_lower = jd_text.lower()
        
        # Salary red flags
        if 'competitive salary' in text_lower and not analyzed_jd.salary_min:
            red_flags.append(RedFlag(
                type="salary",
                description="Vague salary description without specific range",
                severity="medium",
                confidence=0.7
            ))
        
        # Workload red flags
        workload_flags = ['work hard play hard', 'fast-paced environment', 'wear many hats', 'hit the ground running']
        for flag in workload_flags:
            if flag in text_lower:
                red_flags.append(RedFlag(
                    type="workload",
                    description=f"Potential high workload indicator: '{flag}'",
                    severity="medium",
                    confidence=0.6
                ))
        
        # Culture red flags
        culture_flags = ['family environment', 'work family', 'ninja', 'rockstar', 'guru']
        for flag in culture_flags:
            if flag in text_lower:
                red_flags.append(RedFlag(
                    type="culture",
                    description=f"Potential culture red flag: '{flag}'",
                    severity="low",
                    confidence=0.5
                ))
        
        # Scam indicators
        scam_flags = ['no experience required', 'make money fast', 'work from home easy money']
        for flag in scam_flags:
            if flag in text_lower:
                red_flags.append(RedFlag(
                    type="scam",
                    description=f"Potential scam indicator: '{flag}'",
                    severity="critical",
                    confidence=0.9
                ))
        
        return red_flags
    
    def to_json(self, analyzed_jd: AnalyzedJD) -> str:
        """Convert analyzed JD to JSON string"""
        return json.dumps(asdict(analyzed_jd), indent=2, default=str)
    
    def from_json(self, json_str: str) -> AnalyzedJD:
        """Create AnalyzedJD from JSON string"""
        data = json.loads(json_str)
        return AnalyzedJD(**data)


if __name__ == "__main__":
    # Example usage
    async def test_analyzer():
        analyzer = JDAnalyzer()
        
        sample_jd = """
        Senior Python Developer - TechCorp
        
        We are looking for a Senior Python Developer to join our growing team.
        
        Requirements:
        - 5+ years of Python experience
        - Experience with Django/Flask
        - Knowledge of PostgreSQL
        - AWS experience preferred
        
        Responsibilities:
        - Develop and maintain web applications
        - Work with cross-functional teams
        - Mentor junior developers
        
        Salary: $120,000 - $150,000
        Location: San Francisco, CA (Remote friendly)
        """
        
        result = await analyzer.analyze_job_description(sample_jd)
        print(analyzer.to_json(result))
    
    # asyncio.run(test_analyzer())
    print("JD Analyzer ready for use")
