"""
🎭 AutoApplier-X Role Template System
Specialized templates for Rust Infra, ML Ops, Web3 Dev, Research, and Freelance roles
"""

import json
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import structlog
from .cv_parser import ParsedResume, ContactInfo, WorkExperience, Education, Project, Certification

logger = structlog.get_logger(__name__)


class RoleType(Enum):
    """Role type enumeration"""
    RUST_INFRA = "rust_infra"
    ML_OPS = "ml_ops"
    WEB3_DEV = "web3_dev"
    RESEARCH = "research"
    FREELANCE = "freelance"
    FULL_STACK = "full_stack"
    BACKEND = "backend"
    FRONTEND = "frontend"
    DEVOPS = "devops"
    DATA_SCIENCE = "data_science"


@dataclass
class TemplateSection:
    """Template section structure"""
    name: str
    content: str
    priority: int  # 1-10, higher is more important
    keywords: List[str]
    customizable: bool = True


@dataclass
class RoleTemplate:
    """Complete role template structure"""
    role_type: RoleType
    name: str
    description: str
    
    # Template sections
    summary_template: str
    skills_template: Dict[str, List[str]]
    experience_keywords: List[str]
    project_keywords: List[str]
    
    # Formatting preferences
    preferred_sections: List[str]
    section_order: List[str]
    emphasis_areas: List[str]
    
    # Customization rules
    keyword_density: float  # 0.0 to 1.0
    technical_focus: float  # 0.0 to 1.0
    business_focus: float  # 0.0 to 1.0
    
    # Metadata
    created_at: str = ""
    version: str = "1.0.0"


class RoleTemplateManager:
    """
    Manages role-specific resume templates
    Provides specialized formatting and content for different career paths
    """
    
    def __init__(self):
        self.templates: Dict[RoleType, RoleTemplate] = {}
        self._initialize_templates()
        
        logger.info("Role Template Manager initialized", template_count=len(self.templates))
    
    def _initialize_templates(self):
        """Initialize all role templates"""
        self.templates[RoleType.RUST_INFRA] = self._create_rust_infra_template()
        self.templates[RoleType.ML_OPS] = self._create_ml_ops_template()
        self.templates[RoleType.WEB3_DEV] = self._create_web3_dev_template()
        self.templates[RoleType.RESEARCH] = self._create_research_template()
        self.templates[RoleType.FREELANCE] = self._create_freelance_template()
        self.templates[RoleType.FULL_STACK] = self._create_full_stack_template()
        self.templates[RoleType.BACKEND] = self._create_backend_template()
        self.templates[RoleType.FRONTEND] = self._create_frontend_template()
        self.templates[RoleType.DEVOPS] = self._create_devops_template()
        self.templates[RoleType.DATA_SCIENCE] = self._create_data_science_template()
    
    def _create_rust_infra_template(self) -> RoleTemplate:
        """Create Rust Infrastructure Engineer template"""
        return RoleTemplate(
            role_type=RoleType.RUST_INFRA,
            name="Rust Infrastructure Engineer",
            description="Template optimized for Rust-based infrastructure and systems programming roles",
            
            summary_template="""Experienced Systems Engineer specializing in high-performance Rust applications and infrastructure automation. 
            Proven track record in building scalable, memory-safe systems with focus on performance optimization and reliability. 
            Strong background in distributed systems, containerization, and cloud-native architectures.""",
            
            skills_template={
                "Programming Languages": ["Rust", "Go", "C++", "Python", "Shell/Bash"],
                "Infrastructure": ["Kubernetes", "Docker", "Terraform", "Ansible", "Helm"],
                "Cloud Platforms": ["AWS", "GCP", "Azure", "DigitalOcean"],
                "Databases": ["PostgreSQL", "Redis", "MongoDB", "InfluxDB"],
                "Monitoring": ["Prometheus", "Grafana", "Jaeger", "OpenTelemetry"],
                "Networking": ["TCP/IP", "HTTP/2", "gRPC", "WebSockets", "Load Balancing"],
                "Security": ["TLS/SSL", "OAuth2", "JWT", "Cryptography", "Security Auditing"]
            },
            
            experience_keywords=[
                "performance optimization", "memory safety", "concurrent programming",
                "microservices", "distributed systems", "infrastructure automation",
                "CI/CD pipelines", "container orchestration", "system reliability"
            ],
            
            project_keywords=[
                "high-throughput", "low-latency", "scalable architecture", "zero-downtime",
                "performance benchmarking", "system monitoring", "infrastructure as code"
            ],
            
            preferred_sections=["summary", "experience", "skills", "projects", "certifications"],
            section_order=["contact", "summary", "skills", "experience", "projects", "education", "certifications"],
            emphasis_areas=["technical_skills", "system_design", "performance"],
            
            keyword_density=0.8,
            technical_focus=0.9,
            business_focus=0.3
        )
    
    def _create_ml_ops_template(self) -> RoleTemplate:
        """Create ML Operations Engineer template"""
        return RoleTemplate(
            role_type=RoleType.ML_OPS,
            name="ML Operations Engineer",
            description="Template optimized for Machine Learning Operations and MLOps roles",
            
            summary_template="""ML Operations Engineer with expertise in deploying, monitoring, and scaling machine learning models in production. 
            Experienced in building end-to-end ML pipelines, implementing MLOps best practices, and ensuring model reliability and performance. 
            Strong background in cloud platforms, containerization, and data engineering.""",
            
            skills_template={
                "ML Frameworks": ["TensorFlow", "PyTorch", "Scikit-learn", "XGBoost", "Hugging Face"],
                "MLOps Tools": ["MLflow", "Kubeflow", "Airflow", "DVC", "Weights & Biases"],
                "Programming": ["Python", "R", "SQL", "Scala", "Java"],
                "Cloud ML": ["AWS SageMaker", "Google AI Platform", "Azure ML", "Databricks"],
                "Data Engineering": ["Apache Spark", "Kafka", "Airflow", "dbt", "Snowflake"],
                "Infrastructure": ["Docker", "Kubernetes", "Terraform", "Jenkins", "GitLab CI"],
                "Monitoring": ["Prometheus", "Grafana", "ELK Stack", "Model Monitoring"]
            },
            
            experience_keywords=[
                "model deployment", "ML pipeline", "feature engineering", "model monitoring",
                "A/B testing", "data versioning", "model versioning", "automated retraining",
                "production ML", "model serving", "feature stores"
            ],
            
            project_keywords=[
                "end-to-end ML pipeline", "model performance optimization", "automated ML workflows",
                "real-time inference", "batch processing", "model drift detection"
            ],
            
            preferred_sections=["summary", "experience", "skills", "projects", "education"],
            section_order=["contact", "summary", "skills", "experience", "projects", "education", "certifications"],
            emphasis_areas=["ml_experience", "technical_skills", "data_engineering"],
            
            keyword_density=0.7,
            technical_focus=0.8,
            business_focus=0.5
        )
    
    def _create_web3_dev_template(self) -> RoleTemplate:
        """Create Web3 Developer template"""
        return RoleTemplate(
            role_type=RoleType.WEB3_DEV,
            name="Web3 Developer",
            description="Template optimized for blockchain and decentralized application development",
            
            summary_template="""Blockchain Developer specializing in smart contract development and decentralized applications (dApps). 
            Experienced in Ethereum, Solidity, and Web3 technologies with focus on DeFi protocols and NFT platforms. 
            Strong background in cryptography, consensus mechanisms, and decentralized system architecture.""",
            
            skills_template={
                "Blockchain": ["Ethereum", "Polygon", "Binance Smart Chain", "Solana", "Avalanche"],
                "Smart Contracts": ["Solidity", "Vyper", "Rust (Solana)", "Move (Aptos)"],
                "Web3 Tools": ["Hardhat", "Truffle", "Remix", "Ganache", "OpenZeppelin"],
                "Frontend": ["React", "Next.js", "Web3.js", "Ethers.js", "Wagmi"],
                "Programming": ["JavaScript", "TypeScript", "Python", "Rust", "Go"],
                "Protocols": ["DeFi", "NFTs", "DAOs", "Cross-chain", "Layer 2"],
                "Testing": ["Mocha", "Chai", "Waffle", "Foundry", "Security Auditing"]
            },
            
            experience_keywords=[
                "smart contract development", "DeFi protocols", "NFT marketplace", "tokenomics",
                "gas optimization", "security auditing", "cross-chain bridges", "DAO governance",
                "yield farming", "liquidity mining", "flash loans"
            ],
            
            project_keywords=[
                "decentralized exchange", "lending protocol", "NFT collection", "governance token",
                "multi-signature wallet", "oracle integration", "layer 2 scaling"
            ],
            
            preferred_sections=["summary", "experience", "skills", "projects", "certifications"],
            section_order=["contact", "summary", "skills", "experience", "projects", "education", "certifications"],
            emphasis_areas=["blockchain_experience", "smart_contracts", "defi_knowledge"],
            
            keyword_density=0.8,
            technical_focus=0.9,
            business_focus=0.4
        )
    
    def _create_research_template(self) -> RoleTemplate:
        """Create Research Scientist template"""
        return RoleTemplate(
            role_type=RoleType.RESEARCH,
            name="Research Scientist",
            description="Template optimized for research positions in academia and industry",
            
            summary_template="""Research Scientist with expertise in [FIELD] and strong publication record in peer-reviewed journals. 
            Experienced in experimental design, statistical analysis, and collaborative research projects. 
            Proven ability to translate complex research findings into practical applications and communicate results to diverse audiences.""",
            
            skills_template={
                "Research Methods": ["Experimental Design", "Statistical Analysis", "Data Collection", "Literature Review"],
                "Programming": ["Python", "R", "MATLAB", "Julia", "SQL"],
                "Statistics": ["Hypothesis Testing", "Regression Analysis", "Machine Learning", "Bayesian Methods"],
                "Tools": ["Jupyter", "RStudio", "LaTeX", "Git", "SPSS", "SAS"],
                "Visualization": ["Matplotlib", "ggplot2", "Plotly", "Tableau", "D3.js"],
                "Collaboration": ["Grant Writing", "Peer Review", "Conference Presentations", "Technical Writing"]
            },
            
            experience_keywords=[
                "research methodology", "data analysis", "statistical modeling", "publication",
                "grant funding", "collaboration", "peer review", "conference presentation",
                "experimental validation", "hypothesis testing"
            ],
            
            project_keywords=[
                "research project", "data collection", "statistical analysis", "publication",
                "conference paper", "grant proposal", "collaborative study"
            ],
            
            preferred_sections=["summary", "experience", "education", "publications", "skills", "awards"],
            section_order=["contact", "summary", "education", "experience", "publications", "skills", "awards"],
            emphasis_areas=["research_experience", "publications", "education"],
            
            keyword_density=0.6,
            technical_focus=0.7,
            business_focus=0.6
        )
    
    def _create_freelance_template(self) -> RoleTemplate:
        """Create Freelance Developer template"""
        return RoleTemplate(
            role_type=RoleType.FREELANCE,
            name="Freelance Developer",
            description="Template optimized for freelance and contract development work",
            
            summary_template="""Experienced Freelance Developer with [X] years of delivering high-quality solutions for diverse clients. 
            Specialized in [TECHNOLOGIES] with proven track record of meeting deadlines and exceeding client expectations. 
            Strong communication skills and ability to work independently while maintaining close collaboration with client teams.""",
            
            skills_template={
                "Full Stack": ["React", "Node.js", "Python", "PostgreSQL", "MongoDB"],
                "Frontend": ["HTML5", "CSS3", "JavaScript", "TypeScript", "Responsive Design"],
                "Backend": ["REST APIs", "GraphQL", "Microservices", "Database Design"],
                "Cloud": ["AWS", "Heroku", "Vercel", "Netlify", "DigitalOcean"],
                "Tools": ["Git", "Docker", "CI/CD", "Testing", "Agile Methodologies"],
                "Business": ["Client Communication", "Project Management", "Time Management", "Requirements Gathering"]
            },
            
            experience_keywords=[
                "client projects", "deadline delivery", "remote collaboration", "project management",
                "requirements gathering", "client communication", "quality assurance", "maintenance",
                "scalable solutions", "cost-effective development"
            ],
            
            project_keywords=[
                "client project", "custom solution", "web application", "mobile app",
                "e-commerce platform", "API integration", "database optimization"
            ],
            
            preferred_sections=["summary", "skills", "experience", "projects", "testimonials"],
            section_order=["contact", "summary", "skills", "experience", "projects", "education"],
            emphasis_areas=["client_results", "technical_versatility", "communication"],
            
            keyword_density=0.7,
            technical_focus=0.7,
            business_focus=0.8
        )
    
    def _create_full_stack_template(self) -> RoleTemplate:
        """Create Full Stack Developer template"""
        return RoleTemplate(
            role_type=RoleType.FULL_STACK,
            name="Full Stack Developer",
            description="Template for full-stack web development roles",
            
            summary_template="""Full Stack Developer with expertise in modern web technologies and end-to-end application development. 
            Experienced in building scalable web applications using React, Node.js, and cloud platforms. 
            Strong problem-solving skills and passion for creating user-friendly, performant applications.""",
            
            skills_template={
                "Frontend": ["React", "Vue.js", "Angular", "HTML5", "CSS3", "JavaScript", "TypeScript"],
                "Backend": ["Node.js", "Python", "Java", "Express.js", "Django", "Spring Boot"],
                "Databases": ["PostgreSQL", "MySQL", "MongoDB", "Redis"],
                "Cloud": ["AWS", "Azure", "GCP", "Heroku", "Vercel"],
                "Tools": ["Git", "Docker", "Webpack", "Jest", "Cypress"]
            },
            
            experience_keywords=[
                "full stack development", "web applications", "responsive design", "API development",
                "database design", "user experience", "performance optimization", "testing"
            ],
            
            project_keywords=[
                "web application", "responsive design", "API integration", "database optimization",
                "user interface", "performance improvement"
            ],
            
            preferred_sections=["summary", "experience", "skills", "projects", "education"],
            section_order=["contact", "summary", "skills", "experience", "projects", "education"],
            emphasis_areas=["technical_skills", "project_experience", "problem_solving"],
            
            keyword_density=0.7,
            technical_focus=0.8,
            business_focus=0.5
        )
    
    def _create_backend_template(self) -> RoleTemplate:
        """Create Backend Developer template"""
        return RoleTemplate(
            role_type=RoleType.BACKEND,
            name="Backend Developer",
            description="Template for backend and API development roles",
            
            summary_template="""Backend Developer specializing in scalable server-side applications and API development. 
            Experienced in microservices architecture, database optimization, and cloud deployment. 
            Strong focus on performance, security, and maintainable code architecture.""",
            
            skills_template={
                "Programming": ["Python", "Java", "Node.js", "Go", "C#"],
                "Frameworks": ["Django", "Flask", "Spring Boot", "Express.js", ".NET"],
                "Databases": ["PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch"],
                "APIs": ["REST", "GraphQL", "gRPC", "WebSockets"],
                "Cloud": ["AWS", "Docker", "Kubernetes", "Microservices"],
                "Tools": ["Git", "Jenkins", "Postman", "Swagger", "Testing Frameworks"]
            },
            
            experience_keywords=[
                "backend development", "API design", "database optimization", "microservices",
                "scalability", "performance tuning", "security", "testing", "deployment"
            ],
            
            project_keywords=[
                "REST API", "microservices architecture", "database design", "performance optimization",
                "scalable backend", "API integration"
            ],
            
            preferred_sections=["summary", "experience", "skills", "projects", "education"],
            section_order=["contact", "summary", "skills", "experience", "projects", "education"],
            emphasis_areas=["backend_expertise", "api_development", "system_design"],
            
            keyword_density=0.8,
            technical_focus=0.9,
            business_focus=0.4
        )
    
    def _create_frontend_template(self) -> RoleTemplate:
        """Create Frontend Developer template"""
        return RoleTemplate(
            role_type=RoleType.FRONTEND,
            name="Frontend Developer",
            description="Template for frontend and UI development roles",
            
            summary_template="""Frontend Developer with expertise in modern JavaScript frameworks and responsive web design. 
            Passionate about creating intuitive user interfaces and optimizing user experience. 
            Strong skills in React, CSS, and performance optimization with focus on accessibility and mobile-first design.""",
            
            skills_template={
                "Frontend": ["React", "Vue.js", "Angular", "JavaScript", "TypeScript"],
                "Styling": ["CSS3", "Sass", "Styled Components", "Tailwind CSS", "Bootstrap"],
                "Tools": ["Webpack", "Vite", "Babel", "ESLint", "Prettier"],
                "Testing": ["Jest", "Cypress", "React Testing Library"],
                "Design": ["Figma", "Adobe XD", "Responsive Design", "Accessibility"],
                "Performance": ["Web Vitals", "Lighthouse", "Bundle Optimization"]
            },
            
            experience_keywords=[
                "frontend development", "user interface", "responsive design", "user experience",
                "performance optimization", "accessibility", "cross-browser compatibility", "mobile-first"
            ],
            
            project_keywords=[
                "responsive website", "user interface", "interactive components", "performance optimization",
                "accessibility improvements", "mobile application"
            ],
            
            preferred_sections=["summary", "experience", "skills", "projects", "education"],
            section_order=["contact", "summary", "skills", "experience", "projects", "education"],
            emphasis_areas=["ui_ux_skills", "frontend_expertise", "design_sense"],
            
            keyword_density=0.7,
            technical_focus=0.8,
            business_focus=0.6
        )
    
    def _create_devops_template(self) -> RoleTemplate:
        """Create DevOps Engineer template"""
        return RoleTemplate(
            role_type=RoleType.DEVOPS,
            name="DevOps Engineer",
            description="Template for DevOps and Site Reliability Engineering roles",
            
            summary_template="""DevOps Engineer with expertise in CI/CD pipelines, infrastructure automation, and cloud platforms. 
            Experienced in containerization, orchestration, and monitoring solutions. 
            Strong focus on reliability, scalability, and security in production environments.""",
            
            skills_template={
                "Cloud": ["AWS", "Azure", "GCP", "Multi-cloud"],
                "Containers": ["Docker", "Kubernetes", "Helm", "Container Security"],
                "IaC": ["Terraform", "CloudFormation", "Ansible", "Pulumi"],
                "CI/CD": ["Jenkins", "GitLab CI", "GitHub Actions", "Azure DevOps"],
                "Monitoring": ["Prometheus", "Grafana", "ELK Stack", "Datadog"],
                "Scripting": ["Python", "Bash", "PowerShell", "Go"]
            },
            
            experience_keywords=[
                "infrastructure automation", "CI/CD pipelines", "container orchestration",
                "monitoring", "scalability", "reliability", "security", "deployment automation"
            ],
            
            project_keywords=[
                "infrastructure automation", "CI/CD pipeline", "container deployment",
                "monitoring solution", "scalability improvement", "security enhancement"
            ],
            
            preferred_sections=["summary", "experience", "skills", "projects", "certifications"],
            section_order=["contact", "summary", "skills", "experience", "projects", "certifications"],
            emphasis_areas=["infrastructure_skills", "automation_experience", "cloud_expertise"],
            
            keyword_density=0.8,
            technical_focus=0.9,
            business_focus=0.4
        )
    
    def _create_data_science_template(self) -> RoleTemplate:
        """Create Data Science template"""
        return RoleTemplate(
            role_type=RoleType.DATA_SCIENCE,
            name="Data Scientist",
            description="Template for data science and analytics roles",
            
            summary_template="""Data Scientist with expertise in machine learning, statistical analysis, and data visualization. 
            Experienced in extracting insights from complex datasets and building predictive models. 
            Strong background in Python, SQL, and cloud-based analytics platforms.""",
            
            skills_template={
                "Programming": ["Python", "R", "SQL", "Scala"],
                "ML/AI": ["Scikit-learn", "TensorFlow", "PyTorch", "XGBoost"],
                "Data Tools": ["Pandas", "NumPy", "Jupyter", "Apache Spark"],
                "Visualization": ["Matplotlib", "Seaborn", "Plotly", "Tableau"],
                "Cloud": ["AWS", "GCP", "Azure", "Databricks"],
                "Statistics": ["Hypothesis Testing", "Regression", "Time Series", "A/B Testing"]
            },
            
            experience_keywords=[
                "data analysis", "machine learning", "statistical modeling", "data visualization",
                "predictive analytics", "feature engineering", "model deployment", "A/B testing"
            ],
            
            project_keywords=[
                "predictive model", "data analysis", "machine learning pipeline", "statistical study",
                "data visualization", "recommendation system"
            ],
            
            preferred_sections=["summary", "experience", "skills", "projects", "education"],
            section_order=["contact", "summary", "skills", "experience", "projects", "education"],
            emphasis_areas=["analytical_skills", "ml_experience", "data_expertise"],
            
            keyword_density=0.7,
            technical_focus=0.8,
            business_focus=0.6
        )
    
    def get_template(self, role_type: RoleType) -> Optional[RoleTemplate]:
        """Get template for specific role type"""
        return self.templates.get(role_type)
    
    def get_all_templates(self) -> Dict[RoleType, RoleTemplate]:
        """Get all available templates"""
        return self.templates.copy()
    
    def suggest_role_type(self, resume: ParsedResume) -> RoleType:
        """Suggest best role type based on resume content"""
        # Simple heuristic-based suggestion
        resume_text = (resume.summary + " " + 
                      " ".join([" ".join(exp.description) for exp in resume.experience])).lower()
        
        # Count keywords for each role type
        role_scores = {}
        for role_type, template in self.templates.items():
            score = 0
            for keyword in template.experience_keywords:
                if keyword.lower() in resume_text:
                    score += 1
            
            # Check skills
            for skill_category, skills in template.skills_template.items():
                for skill in skills:
                    if skill.lower() in resume_text:
                        score += 1
            
            role_scores[role_type] = score
        
        # Return role type with highest score
        if role_scores:
            best_role = max(role_scores, key=role_scores.get)
            logger.info("Role type suggested", role_type=best_role.value, score=role_scores[best_role])
            return best_role
        
        return RoleType.FULL_STACK  # Default fallback
    
    def apply_template(self, resume: ParsedResume, role_type: RoleType) -> ParsedResume:
        """Apply role template to resume"""
        template = self.get_template(role_type)
        if not template:
            logger.warning("Template not found", role_type=role_type.value)
            return resume
        
        # Create a copy of the resume
        import copy
        templated_resume = copy.deepcopy(resume)
        
        # Apply template modifications
        if not templated_resume.summary and template.summary_template:
            templated_resume.summary = template.summary_template
        
        # Enhance skills based on template
        for category, skills in template.skills_template.items():
            if category not in templated_resume.skills:
                templated_resume.skills[category] = []
            
            # Add missing skills that are commonly associated
            for skill in skills:
                if skill not in templated_resume.skills[category]:
                    # Only add if it's reasonable based on existing skills
                    if self._should_add_skill(skill, templated_resume.skills):
                        templated_resume.skills[category].append(skill)
        
        logger.info("Template applied", role_type=role_type.value)
        return templated_resume
    
    def _should_add_skill(self, skill: str, current_skills: Dict[str, List[str]]) -> bool:
        """Determine if a skill should be added based on existing skills"""
        # Simple heuristic - can be enhanced
        all_current_skills = []
        for skill_list in current_skills.values():
            all_current_skills.extend([s.lower() for s in skill_list])
        
        # Skill relationships
        related_skills = {
            'react': ['javascript', 'html', 'css'],
            'django': ['python'],
            'kubernetes': ['docker'],
            'aws': ['cloud'],
            'postgresql': ['sql', 'database']
        }
        
        skill_lower = skill.lower()
        if skill_lower in related_skills:
            required_skills = related_skills[skill_lower]
            return any(req_skill in all_current_skills for req_skill in required_skills)
        
        return False
    
    def to_json(self, template: RoleTemplate) -> str:
        """Convert template to JSON string"""
        return json.dumps(asdict(template), indent=2, default=str)


if __name__ == "__main__":
    # Example usage
    manager = RoleTemplateManager()
    
    # Get Rust Infrastructure template
    rust_template = manager.get_template(RoleType.RUST_INFRA)
    print(f"Rust template: {rust_template.name}")
    print(f"Skills: {list(rust_template.skills_template.keys())}")
    
    print("Role Template Manager ready for use")
