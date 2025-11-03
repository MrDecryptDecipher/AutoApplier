"""
🔍 AutoApplier-X JD Parser Engine
Advanced job description parsing with LLM integration and scoring
"""

import asyncio
import re
import json
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import structlog
from .job_scorer import JobScorer
from .company_analyzer import CompanyAnalyzer
from .requirement_extractor import RequirementExtractor
from .salary_parser import SalaryParser
from ..shared import get_logger, get_config, SecurityVault
from ..agent_resume import ParsedResume

logger = structlog.get_logger(__name__)


@dataclass
class ParsedJobDescription:
    """Complete parsed job description structure"""
    # Basic info
    job_id: str
    title: str
    company: str
    location: str
    job_type: str  # full_time, part_time, contract, freelance
    experience_level: str  # entry, mid, senior, executive
    
    # Detailed analysis
    description: str
    requirements: List[str]
    responsibilities: List[str]
    skills_required: List[str]
    skills_preferred: List[str]
    
    # Compensation
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    currency: str = "USD"
    benefits: List[str] = None
    
    # Company info
    company_size: Optional[str] = None
    industry: str = ""
    company_description: str = ""
    
    # Scoring
    match_score: float = 0.0
    relevance_score: float = 0.0
    difficulty_score: float = 0.0
    
    # Red flags
    red_flags: List[str] = None
    
    # Metadata
    platform: str = ""
    url: str = ""
    posted_date: Optional[datetime] = None
    parsed_at: datetime = None
    
    def __post_init__(self):
        if self.benefits is None:
            self.benefits = []
        if self.red_flags is None:
            self.red_flags = []
        if self.parsed_at is None:
            self.parsed_at = datetime.utcnow()


class JDParserEngine:
    """
    Advanced job description parser with LLM integration
    Provides comprehensive analysis, scoring, and filtering
    """
    
    def __init__(self):
        self.config = get_config()
        self.vault = SecurityVault()
        
        # Initialize sub-components
        self.job_scorer = JobScorer()
        self.company_analyzer = CompanyAnalyzer()
        self.requirement_extractor = RequirementExtractor()
        self.salary_parser = SalaryParser()
        
        # LLM integration
        self.llm_available = False
        self._check_llm_availability()
        
        # Parsing patterns
        self.section_patterns = {
            'requirements': [
                r'requirements?:?',
                r'qualifications?:?',
                r'what we\'re looking for:?',
                r'you should have:?',
                r'must have:?'
            ],
            'responsibilities': [
                r'responsibilities?:?',
                r'duties:?',
                r'what you\'ll do:?',
                r'role description:?',
                r'job duties:?'
            ],
            'benefits': [
                r'benefits?:?',
                r'what we offer:?',
                r'perks:?',
                r'compensation:?',
                r'package includes:?'
            ],
            'company': [
                r'about us:?',
                r'company:?',
                r'who we are:?',
                r'our company:?'
            ]
        }
        
        # Red flag patterns
        self.red_flag_patterns = {
            'culture': [
                r'work hard[,\s]*play hard',
                r'rockstar',
                r'ninja',
                r'guru',
                r'family atmosphere',
                r'fast[- ]paced environment'
            ],
            'compensation': [
                r'competitive salary',
                r'salary commensurate',
                r'based on experience',
                r'negotiable'
            ],
            'workload': [
                r'wear many hats',
                r'multitask',
                r'juggle multiple',
                r'fast[- ]paced',
                r'high[- ]pressure'
            ],
            'requirements': [
                r'10\+ years',
                r'15\+ years',
                r'phd required',
                r'must have.*years'
            ]
        }
        
        logger.info("JD Parser Engine initialized", llm_available=self.llm_available)
    
    def _check_llm_availability(self):
        """Check if LLM APIs are available"""
        try:
            openai_key = self.vault.get_credential('openai', 'api_key')
            claude_key = self.vault.get_credential('anthropic', 'api_key')
            
            self.llm_available = bool(openai_key or claude_key)
            
        except Exception as e:
            logger.warning("LLM availability check failed", error=str(e))
            self.llm_available = False
    
    async def parse_job_description(self, job_text: str, job_url: str = "", 
                                  platform: str = "", user_resume: ParsedResume = None) -> ParsedJobDescription:
        """
        Parse and analyze a job description
        
        Args:
            job_text: Raw job description text
            job_url: Job posting URL
            platform: Platform name (linkedin, indeed, etc.)
            user_resume: User's resume for match scoring
            
        Returns:
            ParsedJobDescription with complete analysis
        """
        try:
            start_time = datetime.utcnow()
            
            # Generate job ID
            job_id = f"{platform}_{hash(job_text[:100])}_{int(start_time.timestamp())}"
            
            # Clean and preprocess text
            cleaned_text = self._preprocess_text(job_text)
            
            # Extract basic information
            basic_info = await self._extract_basic_info(cleaned_text, job_url)
            
            # Extract structured sections
            sections = self._extract_sections(cleaned_text)
            
            # Parse requirements and skills
            requirements = await self.requirement_extractor.extract_requirements(
                sections.get('requirements', '')
            )
            
            skills_required, skills_preferred = await self.requirement_extractor.extract_skills(
                cleaned_text
            )
            
            # Parse salary information
            salary_info = self.salary_parser.parse_salary(cleaned_text)
            
            # Analyze company
            company_info = await self.company_analyzer.analyze_company(
                basic_info.get('company', ''),
                sections.get('company', '')
            )
            
            # Detect red flags
            red_flags = self._detect_red_flags(cleaned_text)
            
            # Create parsed job description
            parsed_jd = ParsedJobDescription(
                job_id=job_id,
                title=basic_info.get('title', 'Unknown Title'),
                company=basic_info.get('company', 'Unknown Company'),
                location=basic_info.get('location', 'Unknown Location'),
                job_type=basic_info.get('job_type', 'full_time'),
                experience_level=basic_info.get('experience_level', 'mid'),
                description=cleaned_text,
                requirements=requirements.get('must_have', []),
                responsibilities=self._extract_list_items(sections.get('responsibilities', '')),
                skills_required=skills_required,
                skills_preferred=skills_preferred,
                salary_min=salary_info.get('min'),
                salary_max=salary_info.get('max'),
                currency=salary_info.get('currency', 'USD'),
                benefits=self._extract_list_items(sections.get('benefits', '')),
                company_size=company_info.get('size'),
                industry=company_info.get('industry', ''),
                company_description=company_info.get('description', ''),
                red_flags=red_flags,
                platform=platform,
                url=job_url
            )
            
            # Calculate scores
            if user_resume:
                scores = await self.job_scorer.calculate_scores(parsed_jd, user_resume)
                parsed_jd.match_score = scores.get('match_score', 0.0)
                parsed_jd.relevance_score = scores.get('relevance_score', 0.0)
                parsed_jd.difficulty_score = scores.get('difficulty_score', 0.0)
            
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            logger.info("Job description parsed successfully",
                       job_id=job_id,
                       title=parsed_jd.title,
                       company=parsed_jd.company,
                       match_score=parsed_jd.match_score,
                       processing_time=processing_time)
            
            return parsed_jd
            
        except Exception as e:
            logger.error("Job description parsing failed", error=str(e))
            raise
    
    def _preprocess_text(self, text: str) -> str:
        """Clean and preprocess job description text"""
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\.\,\:\;\!\?\-\(\)\[\]\/\$\%\+\=]', '', text)
        
        # Normalize line breaks
        text = re.sub(r'\n+', '\n', text)
        
        return text.strip()
    
    async def _extract_basic_info(self, text: str, url: str) -> Dict[str, str]:
        """Extract basic job information"""
        info = {}
        
        # Extract title (usually first line or in URL)
        lines = text.split('\n')
        if lines:
            # Try to find title in first few lines
            for line in lines[:5]:
                if len(line.strip()) > 10 and len(line.strip()) < 100:
                    # Likely a title
                    info['title'] = line.strip()
                    break
        
        # Extract company name
        company_patterns = [
            r'company[:\s]+([^\n]+)',
            r'employer[:\s]+([^\n]+)',
            r'organization[:\s]+([^\n]+)'
        ]
        
        for pattern in company_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                info['company'] = match.group(1).strip()
                break
        
        # Extract location
        location_patterns = [
            r'location[:\s]+([^\n]+)',
            r'based in[:\s]+([^\n]+)',
            r'([A-Z][a-z]+,\s*[A-Z]{2})',  # City, State
            r'([A-Z][a-z]+,\s*[A-Z][a-z]+)'  # City, Country
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                info['location'] = match.group(1).strip()
                break
        
        # Determine job type
        if any(word in text.lower() for word in ['contract', 'contractor', 'freelance']):
            info['job_type'] = 'contract'
        elif any(word in text.lower() for word in ['part-time', 'part time']):
            info['job_type'] = 'part_time'
        else:
            info['job_type'] = 'full_time'
        
        # Determine experience level
        if any(word in text.lower() for word in ['senior', 'lead', 'principal', 'staff']):
            info['experience_level'] = 'senior'
        elif any(word in text.lower() for word in ['junior', 'entry', 'new grad', 'graduate']):
            info['experience_level'] = 'entry'
        else:
            info['experience_level'] = 'mid'
        
        return info
    
    def _extract_sections(self, text: str) -> Dict[str, str]:
        """Extract different sections from job description"""
        sections = {}
        
        for section_name, patterns in self.section_patterns.items():
            section_text = ""
            
            for pattern in patterns:
                # Find section start
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    start_pos = match.end()
                    
                    # Find section end (next section or end of text)
                    end_pos = len(text)
                    
                    # Look for next section
                    for other_section, other_patterns in self.section_patterns.items():
                        if other_section == section_name:
                            continue
                        
                        for other_pattern in other_patterns:
                            other_match = re.search(other_pattern, text[start_pos:], re.IGNORECASE)
                            if other_match:
                                potential_end = start_pos + other_match.start()
                                if potential_end < end_pos:
                                    end_pos = potential_end
                    
                    section_text = text[start_pos:end_pos].strip()
                    break
            
            sections[section_name] = section_text
        
        return sections
    
    def _extract_list_items(self, text: str) -> List[str]:
        """Extract list items from text"""
        if not text:
            return []
        
        items = []
        
        # Split by bullet points or line breaks
        lines = re.split(r'[•·\-\*\n]', text)
        
        for line in lines:
            line = line.strip()
            if len(line) > 10:  # Minimum length for meaningful item
                items.append(line)
        
        return items[:20]  # Limit to 20 items
    
    def _detect_red_flags(self, text: str) -> List[str]:
        """Detect red flags in job description"""
        red_flags = []
        
        for category, patterns in self.red_flag_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    red_flags.append(f"{category}: {pattern}")
        
        return red_flags
    
    async def batch_parse_jobs(self, job_texts: List[Tuple[str, str, str]], 
                              user_resume: ParsedResume = None) -> List[ParsedJobDescription]:
        """
        Parse multiple job descriptions in batch
        
        Args:
            job_texts: List of (text, url, platform) tuples
            user_resume: User's resume for scoring
            
        Returns:
            List of ParsedJobDescription objects
        """
        results = []
        
        for text, url, platform in job_texts:
            try:
                parsed_jd = await self.parse_job_description(text, url, platform, user_resume)
                results.append(parsed_jd)
                
                # Add delay to avoid overwhelming LLM APIs
                await asyncio.sleep(0.5)
                
            except Exception as e:
                logger.error("Batch parsing failed for job", url=url, error=str(e))
                continue
        
        logger.info("Batch job parsing completed", 
                   total_jobs=len(job_texts),
                   successful=len(results))
        
        return results
    
    def filter_jobs_by_score(self, jobs: List[ParsedJobDescription], 
                           min_match_score: float = 0.7,
                           min_relevance_score: float = 0.6) -> List[ParsedJobDescription]:
        """Filter jobs by scoring thresholds"""
        filtered_jobs = [
            job for job in jobs
            if (job.match_score >= min_match_score and 
                job.relevance_score >= min_relevance_score)
        ]
        
        # Sort by combined score
        filtered_jobs.sort(
            key=lambda x: (x.match_score + x.relevance_score) / 2,
            reverse=True
        )
        
        logger.info("Jobs filtered by score",
                   original_count=len(jobs),
                   filtered_count=len(filtered_jobs))
        
        return filtered_jobs
    
    def to_json(self, parsed_jd: ParsedJobDescription) -> str:
        """Convert ParsedJobDescription to JSON"""
        return json.dumps(asdict(parsed_jd), indent=2, default=str)


if __name__ == "__main__":
    # Example usage
    async def test_jd_parser():
        parser = JDParserEngine()
        
        sample_jd = """
        Senior Python Developer - TechCorp Inc.
        
        Location: San Francisco, CA
        
        About Us:
        TechCorp is a leading technology company building innovative solutions.
        
        Requirements:
        • 5+ years of Python development experience
        • Experience with Django or Flask
        • Knowledge of PostgreSQL
        • AWS experience preferred
        
        Responsibilities:
        • Develop and maintain web applications
        • Collaborate with cross-functional teams
        • Write clean, maintainable code
        
        What We Offer:
        • Competitive salary ($120,000 - $160,000)
        • Health insurance
        • 401k matching
        """
        
        parsed = await parser.parse_job_description(
            sample_jd, 
            "https://example.com/job/123",
            "example"
        )
        
        print(f"✅ Parsed job: {parsed.title} at {parsed.company}")
        print(f"📊 Skills required: {len(parsed.skills_required)}")
        print(f"💰 Salary range: ${parsed.salary_min} - ${parsed.salary_max}")
        
    # asyncio.run(test_jd_parser())
    print("JD Parser Engine ready for use")
