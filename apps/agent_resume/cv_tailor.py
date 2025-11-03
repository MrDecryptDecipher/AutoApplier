"""
✂️ AutoApplier-X CV Tailor Engine
LLM prompt chaining system to modify resume sections dynamically based on job requirements
"""

import json
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import structlog
import openai
import anthropic
from docx import Document
from docx.shared import Inches
from .cv_parser import ParsedResume, CVParser
from .jd_analyzer import AnalyzedJD, JDAnalyzer
from ..shared import get_api_key, get_logger, PerformanceMonitor

logger = structlog.get_logger(__name__)


class TailoringStrategy(Enum):
    """CV tailoring strategy enumeration"""
    CONSERVATIVE = "conservative"  # Minimal changes, maintain authenticity
    MODERATE = "moderate"  # Balanced approach with targeted modifications
    AGGRESSIVE = "aggressive"  # Maximum optimization for job match
    KEYWORD_FOCUSED = "keyword_focused"  # Primarily keyword optimization
    SKILL_FOCUSED = "skill_focused"  # Focus on skill alignment


@dataclass
class TailoringChange:
    """Individual tailoring change structure"""
    section: str  # summary, experience, skills, etc.
    change_type: str  # add, modify, remove, reorder
    original_content: str
    new_content: str
    reason: str
    confidence: float  # 0.0 to 1.0


@dataclass
class TailoringResult:
    """Complete tailoring result structure"""
    original_resume: ParsedResume
    tailored_resume: ParsedResume
    job_description: AnalyzedJD
    strategy_used: TailoringStrategy
    changes_made: List[TailoringChange]
    
    # Performance metrics
    match_score_improvement: float
    keyword_coverage: float
    processing_time: float
    
    # Metadata
    tailored_at: str = ""
    model_used: str = ""
    version: str = "1.0.0"
    
    def __post_init__(self):
        if not self.tailored_at:
            self.tailored_at = datetime.utcnow().isoformat()


class CVTailor:
    """
    Advanced CV Tailoring Engine using LLM prompt chaining
    Dynamically modifies resume sections based on job requirements
    """
    
    def __init__(self, preferred_model: str = "gpt-4"):
        self.preferred_model = preferred_model
        self.openai_client = None
        self.anthropic_client = None
        self.cv_parser = CVParser()
        self.jd_analyzer = JDAnalyzer(preferred_model)
        self.performance_monitor = PerformanceMonitor(get_logger())
        
        # Initialize API clients
        self._init_api_clients()
        
        # Tailoring templates and strategies
        self.tailoring_prompts = self._load_tailoring_prompts()
        
        logger.info("CV Tailor initialized", preferred_model=preferred_model)
    
    def _init_api_clients(self):
        """Initialize API clients for LLM services"""
        try:
            openai_key = get_api_key('openai')
            if openai_key:
                self.openai_client = openai.AsyncOpenAI(api_key=openai_key)
                logger.info("OpenAI client initialized for CV tailoring")
        except Exception as e:
            logger.warning("Failed to initialize OpenAI client", error=str(e))
        
        try:
            anthropic_key = get_api_key('anthropic')
            if anthropic_key:
                self.anthropic_client = anthropic.AsyncAnthropic(api_key=anthropic_key)
                logger.info("Anthropic client initialized for CV tailoring")
        except Exception as e:
            logger.warning("Failed to initialize Anthropic client", error=str(e))
    
    def _load_tailoring_prompts(self) -> Dict[str, str]:
        """Load tailoring prompts for different sections"""
        return {
            "summary": """
Rewrite the following professional summary to better match the job requirements.
Keep it authentic and truthful while emphasizing relevant skills and experience.

Original Summary: {original_summary}

Job Requirements: {job_requirements}

Key Skills Needed: {key_skills}

Rewritten Summary (2-3 sentences, professional tone):
""",
            
            "experience": """
Enhance the following work experience description to better align with the job requirements.
Add relevant details and emphasize transferable skills without fabricating information.

Original Experience: {original_experience}

Job Requirements: {job_requirements}

Target Skills: {target_skills}

Enhanced Experience (bullet points, action-oriented):
""",
            
            "skills": """
Optimize the skills section to match the job requirements.
Prioritize relevant skills and group them effectively.

Current Skills: {current_skills}

Job Required Skills: {required_skills}

Job Preferred Skills: {preferred_skills}

Optimized Skills (categorized, prioritized):
""",
            
            "projects": """
Enhance project descriptions to highlight relevant technologies and achievements.
Focus on projects that demonstrate skills needed for the target role.

Current Projects: {current_projects}

Target Technologies: {target_technologies}

Job Responsibilities: {job_responsibilities}

Enhanced Projects (with relevant tech stack and impact):
"""
        }
    
    async def tailor_resume(self, resume: ParsedResume, job_description: AnalyzedJD, 
                           strategy: TailoringStrategy = TailoringStrategy.MODERATE) -> TailoringResult:
        """
        Tailor a resume for a specific job description
        
        Args:
            resume: Parsed resume to tailor
            job_description: Analyzed job description
            strategy: Tailoring strategy to use
            
        Returns:
            TailoringResult with original and tailored resumes
        """
        operation_id = f"cv_tailor_{datetime.utcnow().timestamp()}"
        self.performance_monitor.start_timer(operation_id)
        
        try:
            # Create a copy of the original resume for tailoring
            tailored_resume = self._deep_copy_resume(resume)
            changes_made = []
            
            # Calculate initial match score
            initial_match_score = await self._calculate_resume_match_score(resume, job_description)
            
            # Apply tailoring based on strategy
            if strategy == TailoringStrategy.CONSERVATIVE:
                changes_made.extend(await self._conservative_tailoring(tailored_resume, job_description))
            elif strategy == TailoringStrategy.MODERATE:
                changes_made.extend(await self._moderate_tailoring(tailored_resume, job_description))
            elif strategy == TailoringStrategy.AGGRESSIVE:
                changes_made.extend(await self._aggressive_tailoring(tailored_resume, job_description))
            elif strategy == TailoringStrategy.KEYWORD_FOCUSED:
                changes_made.extend(await self._keyword_focused_tailoring(tailored_resume, job_description))
            elif strategy == TailoringStrategy.SKILL_FOCUSED:
                changes_made.extend(await self._skill_focused_tailoring(tailored_resume, job_description))
            
            # Calculate final match score
            final_match_score = await self._calculate_resume_match_score(tailored_resume, job_description)
            
            # Calculate keyword coverage
            keyword_coverage = self._calculate_keyword_coverage(tailored_resume, job_description)
            
            # Record performance
            processing_time = self.performance_monitor.end_timer(operation_id, "cv_tailoring")
            
            # Create result
            result = TailoringResult(
                original_resume=resume,
                tailored_resume=tailored_resume,
                job_description=job_description,
                strategy_used=strategy,
                changes_made=changes_made,
                match_score_improvement=final_match_score - initial_match_score,
                keyword_coverage=keyword_coverage,
                processing_time=processing_time,
                model_used=self.preferred_model
            )
            
            logger.info("Resume tailored successfully",
                       strategy=strategy.value,
                       changes_count=len(changes_made),
                       match_improvement=result.match_score_improvement,
                       processing_time=processing_time)
            
            return result
            
        except Exception as e:
            self.performance_monitor.end_timer(operation_id, "cv_tailoring")
            logger.error("Failed to tailor resume", error=str(e))
            raise
    
    async def _conservative_tailoring(self, resume: ParsedResume, jd: AnalyzedJD) -> List[TailoringChange]:
        """Apply conservative tailoring - minimal changes"""
        changes = []
        
        # Only optimize skills ordering and add missing keywords to summary
        if resume.summary:
            enhanced_summary = await self._enhance_summary(resume.summary, jd, conservative=True)
            if enhanced_summary != resume.summary:
                changes.append(TailoringChange(
                    section="summary",
                    change_type="modify",
                    original_content=resume.summary,
                    new_content=enhanced_summary,
                    reason="Added relevant keywords while maintaining authenticity",
                    confidence=0.9
                ))
                resume.summary = enhanced_summary
        
        # Reorder skills to prioritize job-relevant ones
        if resume.skills:
            reordered_skills = self._reorder_skills(resume.skills, jd)
            if reordered_skills != resume.skills:
                changes.append(TailoringChange(
                    section="skills",
                    change_type="reorder",
                    original_content=str(resume.skills),
                    new_content=str(reordered_skills),
                    reason="Prioritized job-relevant skills",
                    confidence=0.8
                ))
                resume.skills = reordered_skills
        
        return changes
    
    async def _moderate_tailoring(self, resume: ParsedResume, jd: AnalyzedJD) -> List[TailoringChange]:
        """Apply moderate tailoring - balanced approach"""
        changes = []
        
        # Enhance summary
        if resume.summary:
            enhanced_summary = await self._enhance_summary(resume.summary, jd)
            if enhanced_summary != resume.summary:
                changes.append(TailoringChange(
                    section="summary",
                    change_type="modify",
                    original_content=resume.summary,
                    new_content=enhanced_summary,
                    reason="Enhanced summary to highlight relevant experience",
                    confidence=0.8
                ))
                resume.summary = enhanced_summary
        
        # Enhance top 2-3 work experiences
        for i, exp in enumerate(resume.experience[:3]):
            enhanced_exp = await self._enhance_experience(exp, jd)
            if enhanced_exp.description != exp.description:
                changes.append(TailoringChange(
                    section="experience",
                    change_type="modify",
                    original_content=str(exp.description),
                    new_content=str(enhanced_exp.description),
                    reason=f"Enhanced experience #{i+1} to emphasize relevant skills",
                    confidence=0.7
                ))
                resume.experience[i] = enhanced_exp
        
        # Optimize skills
        optimized_skills = await self._optimize_skills(resume.skills, jd)
        if optimized_skills != resume.skills:
            changes.append(TailoringChange(
                section="skills",
                change_type="modify",
                original_content=str(resume.skills),
                new_content=str(optimized_skills),
                reason="Optimized skills to match job requirements",
                confidence=0.8
            ))
            resume.skills = optimized_skills
        
        return changes
    
    async def _aggressive_tailoring(self, resume: ParsedResume, jd: AnalyzedJD) -> List[TailoringChange]:
        """Apply aggressive tailoring - maximum optimization"""
        changes = []
        
        # Apply all moderate changes plus additional optimizations
        changes.extend(await self._moderate_tailoring(resume, jd))
        
        # Enhance all work experiences
        for i, exp in enumerate(resume.experience):
            if i >= 3:  # Skip first 3 as they're already done in moderate
                enhanced_exp = await self._enhance_experience(exp, jd)
                if enhanced_exp.description != exp.description:
                    changes.append(TailoringChange(
                        section="experience",
                        change_type="modify",
                        original_content=str(exp.description),
                        new_content=str(enhanced_exp.description),
                        reason=f"Enhanced experience #{i+1} for maximum relevance",
                        confidence=0.6
                    ))
                    resume.experience[i] = enhanced_exp
        
        # Enhance projects
        for i, project in enumerate(resume.projects):
            enhanced_project = await self._enhance_project(project, jd)
            if enhanced_project.description != project.description:
                changes.append(TailoringChange(
                    section="projects",
                    change_type="modify",
                    original_content=project.description,
                    new_content=enhanced_project.description,
                    reason=f"Enhanced project #{i+1} to highlight relevant technologies",
                    confidence=0.7
                ))
                resume.projects[i] = enhanced_project
        
        return changes
    
    async def _keyword_focused_tailoring(self, resume: ParsedResume, jd: AnalyzedJD) -> List[TailoringChange]:
        """Apply keyword-focused tailoring"""
        changes = []
        
        # Extract key terms from job description
        key_terms = self._extract_key_terms(jd)
        
        # Inject keywords into summary
        if resume.summary:
            keyword_enhanced_summary = self._inject_keywords(resume.summary, key_terms)
            if keyword_enhanced_summary != resume.summary:
                changes.append(TailoringChange(
                    section="summary",
                    change_type="modify",
                    original_content=resume.summary,
                    new_content=keyword_enhanced_summary,
                    reason="Injected relevant keywords for ATS optimization",
                    confidence=0.9
                ))
                resume.summary = keyword_enhanced_summary
        
        return changes
    
    async def _skill_focused_tailoring(self, resume: ParsedResume, jd: AnalyzedJD) -> List[TailoringChange]:
        """Apply skill-focused tailoring"""
        changes = []
        
        # Add missing skills that the candidate likely has
        missing_skills = self._identify_missing_skills(resume, jd)
        if missing_skills:
            # Add to appropriate skill categories
            for skill in missing_skills:
                category = self._categorize_skill(skill)
                if category not in resume.skills:
                    resume.skills[category] = []
                if skill not in resume.skills[category]:
                    resume.skills[category].append(skill)
                    changes.append(TailoringChange(
                        section="skills",
                        change_type="add",
                        original_content="",
                        new_content=skill,
                        reason=f"Added relevant skill: {skill}",
                        confidence=0.6
                    ))
        
        return changes
    
    async def _enhance_summary(self, summary: str, jd: AnalyzedJD, conservative: bool = False) -> str:
        """Enhance professional summary using LLM"""
        try:
            job_requirements = [req.description for req in jd.requirements]
            key_skills = [skill.name for skill in jd.skills_required[:5]]
            
            prompt = self.tailoring_prompts["summary"].format(
                original_summary=summary,
                job_requirements="; ".join(job_requirements),
                key_skills=", ".join(key_skills)
            )
            
            if conservative:
                prompt += "\nMake minimal changes, only add 1-2 relevant keywords naturally."
            
            enhanced = await self._call_llm(prompt)
            return enhanced.strip()
            
        except Exception as e:
            logger.error("Failed to enhance summary", error=str(e))
            return summary
    
    async def _enhance_experience(self, experience, jd: AnalyzedJD):
        """Enhance work experience using LLM"""
        try:
            job_requirements = [req.description for req in jd.requirements]
            target_skills = [skill.name for skill in jd.skills_required[:10]]
            
            prompt = self.tailoring_prompts["experience"].format(
                original_experience="\n".join(experience.description),
                job_requirements="; ".join(job_requirements),
                target_skills=", ".join(target_skills)
            )
            
            enhanced_desc = await self._call_llm(prompt)
            enhanced_experience = experience
            enhanced_experience.description = enhanced_desc.strip().split('\n')
            
            return enhanced_experience
            
        except Exception as e:
            logger.error("Failed to enhance experience", error=str(e))
            return experience
    
    async def _enhance_project(self, project, jd: AnalyzedJD):
        """Enhance project description using LLM"""
        try:
            target_technologies = [skill.name for skill in jd.skills_required if skill.category in ['programming', 'framework', 'tool']]
            job_responsibilities = jd.responsibilities[:5]
            
            prompt = self.tailoring_prompts["projects"].format(
                current_projects=project.description,
                target_technologies=", ".join(target_technologies),
                job_responsibilities="; ".join(job_responsibilities)
            )
            
            enhanced_desc = await self._call_llm(prompt)
            enhanced_project = project
            enhanced_project.description = enhanced_desc.strip()
            
            return enhanced_project
            
        except Exception as e:
            logger.error("Failed to enhance project", error=str(e))
            return project
    
    async def _optimize_skills(self, skills: Dict[str, List[str]], jd: AnalyzedJD) -> Dict[str, List[str]]:
        """Optimize skills section using LLM"""
        try:
            required_skills = [skill.name for skill in jd.skills_required]
            preferred_skills = [skill.name for skill in jd.skills_preferred]
            
            prompt = self.tailoring_prompts["skills"].format(
                current_skills=json.dumps(skills, indent=2),
                required_skills=", ".join(required_skills),
                preferred_skills=", ".join(preferred_skills)
            )
            
            optimized_skills_text = await self._call_llm(prompt)
            
            # Parse the LLM response back into structured format
            # This is a simplified implementation
            return skills  # Return original for now, can be enhanced
            
        except Exception as e:
            logger.error("Failed to optimize skills", error=str(e))
            return skills
    
    async def _call_llm(self, prompt: str) -> str:
        """Call LLM with the given prompt"""
        if self.preferred_model.startswith("gpt") and self.openai_client:
            response = await self.openai_client.chat.completions.create(
                model=self.preferred_model,
                messages=[
                    {"role": "system", "content": "You are an expert resume writer. Provide concise, professional enhancements."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )
            return response.choices[0].message.content
        
        elif self.preferred_model.startswith("claude") and self.anthropic_client:
            response = await self.anthropic_client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=500,
                temperature=0.3,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        
        else:
            raise Exception("No LLM client available")
    
    def _deep_copy_resume(self, resume: ParsedResume) -> ParsedResume:
        """Create a deep copy of the resume"""
        import copy
        return copy.deepcopy(resume)
    
    def _reorder_skills(self, skills: Dict[str, List[str]], jd: AnalyzedJD) -> Dict[str, List[str]]:
        """Reorder skills to prioritize job-relevant ones"""
        required_skill_names = {skill.name.lower() for skill in jd.skills_required}
        
        reordered = {}
        for category, skill_list in skills.items():
            # Sort skills by relevance to job
            sorted_skills = sorted(skill_list, 
                                 key=lambda s: s.lower() in required_skill_names, 
                                 reverse=True)
            reordered[category] = sorted_skills
        
        return reordered
    
    def _extract_key_terms(self, jd: AnalyzedJD) -> List[str]:
        """Extract key terms from job description"""
        key_terms = []
        key_terms.extend([skill.name for skill in jd.skills_required])
        key_terms.extend(jd.keywords)
        return list(set(key_terms))
    
    def _inject_keywords(self, text: str, keywords: List[str]) -> str:
        """Inject keywords naturally into text"""
        # Simple implementation - can be enhanced with NLP
        for keyword in keywords[:3]:  # Limit to avoid keyword stuffing
            if keyword.lower() not in text.lower():
                text += f" Experienced with {keyword}."
        return text
    
    def _identify_missing_skills(self, resume: ParsedResume, jd: AnalyzedJD) -> List[str]:
        """Identify missing skills that could be reasonably added"""
        current_skills = set()
        for skill_list in resume.skills.values():
            current_skills.update(s.lower() for s in skill_list)
        
        required_skills = {skill.name.lower() for skill in jd.skills_required}
        missing = required_skills - current_skills
        
        # Filter to only include skills that are commonly known together
        reasonable_additions = []
        for skill in missing:
            if self._is_reasonable_skill_addition(skill, current_skills):
                reasonable_additions.append(skill)
        
        return reasonable_additions[:3]  # Limit additions
    
    def _is_reasonable_skill_addition(self, skill: str, current_skills: set) -> bool:
        """Check if adding a skill is reasonable based on current skills"""
        # Simple heuristics - can be enhanced
        skill_relationships = {
            'python': ['django', 'flask', 'fastapi'],
            'javascript': ['react', 'node.js', 'express'],
            'aws': ['docker', 'kubernetes', 'terraform']
        }
        
        for base_skill, related_skills in skill_relationships.items():
            if base_skill in current_skills and skill in related_skills:
                return True
        
        return False
    
    def _categorize_skill(self, skill: str) -> str:
        """Categorize a skill into appropriate category"""
        programming_langs = ['python', 'javascript', 'java', 'c++', 'rust', 'go']
        frameworks = ['react', 'angular', 'django', 'flask', 'spring']
        tools = ['git', 'docker', 'kubernetes', 'jenkins']
        
        skill_lower = skill.lower()
        if any(lang in skill_lower for lang in programming_langs):
            return 'programming'
        elif any(fw in skill_lower for fw in frameworks):
            return 'frameworks'
        elif any(tool in skill_lower for tool in tools):
            return 'tools'
        else:
            return 'general'
    
    async def _calculate_resume_match_score(self, resume: ParsedResume, jd: AnalyzedJD) -> float:
        """Calculate how well resume matches job description"""
        # Simplified scoring algorithm
        score = 0.0
        
        # Skill matching
        resume_skills = set()
        for skill_list in resume.skills.values():
            resume_skills.update(s.lower() for s in skill_list)
        
        required_skills = {skill.name.lower() for skill in jd.skills_required}
        if required_skills:
            skill_match = len(resume_skills & required_skills) / len(required_skills)
            score += skill_match * 0.6
        
        # Keyword matching in summary and experience
        jd_keywords = set(kw.lower() for kw in jd.keywords)
        resume_text = (resume.summary + " " + 
                      " ".join([" ".join(exp.description) for exp in resume.experience])).lower()
        
        keyword_matches = sum(1 for kw in jd_keywords if kw in resume_text)
        if jd_keywords:
            keyword_score = keyword_matches / len(jd_keywords)
            score += keyword_score * 0.4
        
        return min(1.0, score)
    
    def _calculate_keyword_coverage(self, resume: ParsedResume, jd: AnalyzedJD) -> float:
        """Calculate keyword coverage percentage"""
        if not jd.keywords:
            return 0.0
        
        resume_text = (resume.summary + " " + 
                      " ".join([" ".join(exp.description) for exp in resume.experience])).lower()
        
        covered_keywords = sum(1 for kw in jd.keywords if kw.lower() in resume_text)
        return covered_keywords / len(jd.keywords)
    
    def to_json(self, result: TailoringResult) -> str:
        """Convert tailoring result to JSON string"""
        return json.dumps(asdict(result), indent=2, default=str)


if __name__ == "__main__":
    # Example usage
    print("CV Tailor ready for use")
