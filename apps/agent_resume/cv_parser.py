"""
📄 AutoApplier-X CV Parser Core
python-docx based parser to convert .docx resumes to structured JSON format
"""

import re
import json
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from datetime import datetime
import structlog
from docx import Document
from docx.shared import Inches
import spacy
from dataclasses import dataclass, asdict

logger = structlog.get_logger(__name__)

# Load spaCy model for NLP processing
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    logger.warning("spaCy model 'en_core_web_sm' not found. Install with: python -m spacy download en_core_web_sm")
    nlp = None


@dataclass
class ContactInfo:
    """Contact information structure"""
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""
    website: str = ""
    portfolio: str = ""


@dataclass
class WorkExperience:
    """Work experience structure"""
    title: str = ""
    company: str = ""
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    current: bool = False
    description: List[str] = None
    technologies: List[str] = None
    achievements: List[str] = None
    
    def __post_init__(self):
        if self.description is None:
            self.description = []
        if self.technologies is None:
            self.technologies = []
        if self.achievements is None:
            self.achievements = []


@dataclass
class Education:
    """Education structure"""
    degree: str = ""
    field: str = ""
    institution: str = ""
    location: str = ""
    graduation_date: str = ""
    gpa: str = ""
    honors: List[str] = None
    relevant_coursework: List[str] = None
    
    def __post_init__(self):
        if self.honors is None:
            self.honors = []
        if self.relevant_coursework is None:
            self.relevant_coursework = []


@dataclass
class Project:
    """Project structure"""
    name: str = ""
    description: str = ""
    technologies: List[str] = None
    url: str = ""
    github_url: str = ""
    start_date: str = ""
    end_date: str = ""
    achievements: List[str] = None
    
    def __post_init__(self):
        if self.technologies is None:
            self.technologies = []
        if self.achievements is None:
            self.achievements = []


@dataclass
class Certification:
    """Certification structure"""
    name: str = ""
    issuer: str = ""
    date_obtained: str = ""
    expiry_date: str = ""
    credential_id: str = ""
    url: str = ""


@dataclass
class ParsedResume:
    """Complete parsed resume structure"""
    contact_info: ContactInfo = None
    summary: str = ""
    experience: List[WorkExperience] = None
    education: List[Education] = None
    skills: Dict[str, List[str]] = None
    projects: List[Project] = None
    certifications: List[Certification] = None
    languages: List[str] = None
    awards: List[str] = None
    publications: List[str] = None
    volunteer_work: List[str] = None
    
    # Metadata
    parsed_at: str = ""
    source_file: str = ""
    parser_version: str = "1.0.0"
    
    def __post_init__(self):
        if self.contact_info is None:
            self.contact_info = ContactInfo()
        if self.experience is None:
            self.experience = []
        if self.education is None:
            self.education = []
        if self.skills is None:
            self.skills = {}
        if self.projects is None:
            self.projects = []
        if self.certifications is None:
            self.certifications = []
        if self.languages is None:
            self.languages = []
        if self.awards is None:
            self.awards = []
        if self.publications is None:
            self.publications = []
        if self.volunteer_work is None:
            self.volunteer_work = []
        if not self.parsed_at:
            self.parsed_at = datetime.utcnow().isoformat()


class CVParser:
    """
    Advanced CV parser using python-docx and NLP
    Extracts structured data from .docx resume files
    """
    
    def __init__(self):
        self.email_pattern = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
        self.phone_pattern = re.compile(r'(\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})')
        self.linkedin_pattern = re.compile(r'linkedin\.com/in/[\w-]+')
        self.github_pattern = re.compile(r'github\.com/[\w-]+')
        self.url_pattern = re.compile(r'https?://[^\s]+')
        
        # Common section headers
        self.section_headers = {
            'experience': ['experience', 'work experience', 'employment', 'professional experience', 'career history'],
            'education': ['education', 'academic background', 'qualifications'],
            'skills': ['skills', 'technical skills', 'core competencies', 'technologies'],
            'projects': ['projects', 'key projects', 'notable projects', 'personal projects'],
            'certifications': ['certifications', 'certificates', 'credentials'],
            'summary': ['summary', 'profile', 'objective', 'about', 'professional summary'],
            'awards': ['awards', 'honors', 'achievements', 'recognition'],
            'publications': ['publications', 'papers', 'articles'],
            'volunteer': ['volunteer', 'volunteer work', 'community service']
        }
        
        logger.info("CV Parser initialized")
    
    def parse_docx(self, file_path: str) -> ParsedResume:
        """
        Parse a .docx resume file and return structured data
        
        Args:
            file_path: Path to the .docx file
            
        Returns:
            ParsedResume object with structured data
        """
        try:
            doc = Document(file_path)
            text_content = self._extract_text_content(doc)
            
            # Initialize parsed resume
            parsed_resume = ParsedResume()
            parsed_resume.source_file = file_path
            
            # Parse different sections
            parsed_resume.contact_info = self._parse_contact_info(text_content)
            parsed_resume.summary = self._parse_summary(text_content)
            parsed_resume.experience = self._parse_experience(text_content)
            parsed_resume.education = self._parse_education(text_content)
            parsed_resume.skills = self._parse_skills(text_content)
            parsed_resume.projects = self._parse_projects(text_content)
            parsed_resume.certifications = self._parse_certifications(text_content)
            parsed_resume.languages = self._parse_languages(text_content)
            parsed_resume.awards = self._parse_awards(text_content)
            
            logger.info("Resume parsed successfully", 
                       file_path=file_path,
                       sections_found=self._count_sections(parsed_resume))
            
            return parsed_resume
            
        except Exception as e:
            logger.error("Failed to parse resume", file_path=file_path, error=str(e))
            raise
    
    def _extract_text_content(self, doc: Document) -> List[str]:
        """Extract text content from document paragraphs"""
        content = []
        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if text:
                content.append(text)
        return content
    
    def _parse_contact_info(self, content: List[str]) -> ContactInfo:
        """Parse contact information from the top of the resume"""
        contact = ContactInfo()
        
        # Usually contact info is in the first few lines
        header_text = ' '.join(content[:10])
        
        # Extract email
        email_match = self.email_pattern.search(header_text)
        if email_match:
            contact.email = email_match.group()
        
        # Extract phone
        phone_match = self.phone_pattern.search(header_text)
        if phone_match:
            contact.phone = phone_match.group()
        
        # Extract LinkedIn
        linkedin_match = self.linkedin_pattern.search(header_text)
        if linkedin_match:
            contact.linkedin = f"https://{linkedin_match.group()}"
        
        # Extract GitHub
        github_match = self.github_pattern.search(header_text)
        if github_match:
            contact.github = f"https://{github_match.group()}"
        
        # Extract name (usually the first line or largest text)
        if content:
            # Simple heuristic: first non-empty line is likely the name
            contact.name = content[0]
        
        return contact
    
    def _parse_summary(self, content: List[str]) -> str:
        """Parse professional summary/objective"""
        summary_section = self._find_section(content, 'summary')
        if summary_section:
            return ' '.join(summary_section)
        return ""
    
    def _parse_experience(self, content: List[str]) -> List[WorkExperience]:
        """Parse work experience section"""
        experience_section = self._find_section(content, 'experience')
        experiences = []
        
        if not experience_section:
            return experiences
        
        # Simple parsing logic - can be enhanced with more sophisticated NLP
        current_exp = None
        for line in experience_section:
            line = line.strip()
            if not line:
                continue
            
            # Check if this looks like a job title/company line
            if self._looks_like_job_header(line):
                if current_exp:
                    experiences.append(current_exp)
                current_exp = WorkExperience()
                self._parse_job_header(line, current_exp)
            elif current_exp:
                # Add to description
                current_exp.description.append(line)
        
        if current_exp:
            experiences.append(current_exp)
        
        return experiences
    
    def _parse_education(self, content: List[str]) -> List[Education]:
        """Parse education section"""
        education_section = self._find_section(content, 'education')
        educations = []
        
        if not education_section:
            return educations
        
        current_edu = None
        for line in education_section:
            line = line.strip()
            if not line:
                continue
            
            if self._looks_like_education_header(line):
                if current_edu:
                    educations.append(current_edu)
                current_edu = Education()
                self._parse_education_header(line, current_edu)
            elif current_edu and line:
                # Additional education details
                if 'gpa' in line.lower():
                    current_edu.gpa = line
        
        if current_edu:
            educations.append(current_edu)
        
        return educations
    
    def _parse_skills(self, content: List[str]) -> Dict[str, List[str]]:
        """Parse skills section"""
        skills_section = self._find_section(content, 'skills')
        skills = {}
        
        if not skills_section:
            return skills
        
        # Common skill categories
        categories = ['programming', 'frameworks', 'databases', 'tools', 'languages', 'cloud']
        
        for line in skills_section:
            line = line.strip()
            if not line:
                continue

            # Check if line contains a category
            category = 'general'
            for cat in categories:
                if cat in line.lower():
                    category = cat
                    break

            # Extract skills (comma-separated or bullet points)
            skill_items = re.split(r'[,•·\-\n]', line)
            skill_items = [skill.strip() for skill in skill_items if skill.strip() and len(skill.strip()) > 1]

            if skill_items:  # Only add if we have actual skills
                if category not in skills:
                    skills[category] = []
                skills[category].extend(skill_items)
        
        return skills
    
    def _parse_projects(self, content: List[str]) -> List[Project]:
        """Parse projects section"""
        projects_section = self._find_section(content, 'projects')
        projects = []
        
        if not projects_section:
            return projects
        
        current_project = None
        for line in projects_section:
            line = line.strip()
            if not line:
                continue
            
            if self._looks_like_project_header(line):
                if current_project:
                    projects.append(current_project)
                current_project = Project()
                current_project.name = line
            elif current_project:
                current_project.description += f" {line}"
        
        if current_project:
            projects.append(current_project)
        
        return projects
    
    def _parse_certifications(self, content: List[str]) -> List[Certification]:
        """Parse certifications section"""
        cert_section = self._find_section(content, 'certifications')
        certifications = []
        
        if not cert_section:
            return certifications
        
        for line in cert_section:
            line = line.strip()
            if line:
                cert = Certification()
                cert.name = line
                certifications.append(cert)
        
        return certifications
    
    def _parse_languages(self, content: List[str]) -> List[str]:
        """Parse languages section"""
        # Simple implementation - can be enhanced
        languages = []
        for line in content:
            if 'language' in line.lower():
                # Extract language names
                lang_matches = re.findall(r'\b[A-Z][a-z]+\b', line)
                languages.extend(lang_matches)
        return list(set(languages))
    
    def _parse_awards(self, content: List[str]) -> List[str]:
        """Parse awards/honors section"""
        awards_section = self._find_section(content, 'awards')
        return awards_section if awards_section else []
    
    def _find_section(self, content: List[str], section_type: str) -> Optional[List[str]]:
        """Find a specific section in the content"""
        headers = self.section_headers.get(section_type, [])
        
        start_idx = None
        for i, line in enumerate(content):
            line_lower = line.lower().strip()
            if any(header in line_lower for header in headers):
                start_idx = i + 1
                break
        
        if start_idx is None:
            return None
        
        # Find the end of the section (next section header or end of document)
        end_idx = len(content)
        for i in range(start_idx, len(content)):
            line_lower = content[i].lower().strip()
            # Check if this is another section header
            for section_name, section_headers in self.section_headers.items():
                if section_name != section_type and any(header in line_lower for header in section_headers):
                    end_idx = i
                    break
            if end_idx != len(content):
                break
        
        return content[start_idx:end_idx]
    
    def _looks_like_job_header(self, line: str) -> bool:
        """Check if a line looks like a job title/company header"""
        # Simple heuristics - can be improved
        return (len(line.split()) <= 8 and 
                not line.startswith('•') and 
                not line.startswith('-') and
                any(char.isupper() for char in line))
    
    def _looks_like_education_header(self, line: str) -> bool:
        """Check if a line looks like an education header"""
        education_keywords = ['university', 'college', 'institute', 'school', 'bachelor', 'master', 'phd', 'degree']
        return any(keyword in line.lower() for keyword in education_keywords)
    
    def _looks_like_project_header(self, line: str) -> bool:
        """Check if a line looks like a project header"""
        return (len(line.split()) <= 6 and 
                not line.startswith('•') and 
                not line.startswith('-'))
    
    def _parse_job_header(self, line: str, experience: WorkExperience):
        """Parse job title and company from header line"""
        # Simple parsing - can be enhanced
        parts = line.split(' at ')
        if len(parts) == 2:
            experience.title = parts[0].strip()
            experience.company = parts[1].strip()
        else:
            experience.title = line
    
    def _parse_education_header(self, line: str, education: Education):
        """Parse education degree and institution from header line"""
        # Simple parsing - can be enhanced
        education.degree = line
        education.institution = line
    
    def _count_sections(self, resume: ParsedResume) -> int:
        """Count non-empty sections in parsed resume"""
        count = 0
        if resume.contact_info.email:
            count += 1
        if resume.summary:
            count += 1
        if resume.experience:
            count += 1
        if resume.education:
            count += 1
        if resume.skills:
            count += 1
        if resume.projects:
            count += 1
        if resume.certifications:
            count += 1
        return count
    
    def to_json(self, resume: ParsedResume) -> str:
        """Convert parsed resume to JSON string"""
        return json.dumps(asdict(resume), indent=2, default=str)
    
    def from_json(self, json_str: str) -> ParsedResume:
        """Create ParsedResume from JSON string"""
        data = json.loads(json_str)
        return ParsedResume(**data)


if __name__ == "__main__":
    # Example usage
    parser = CVParser()
    
    # Test with a sample resume file
    # resume = parser.parse_docx("sample_resume.docx")
    # print(parser.to_json(resume))
    
    print("CV Parser ready for use")
