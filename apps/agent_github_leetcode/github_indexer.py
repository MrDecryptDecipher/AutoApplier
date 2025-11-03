"""
🐙 AutoApplier-X GitHub Indexer
Index and summarize GitHub repositories for CV enhancement
"""

import asyncio
import requests
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import structlog
from ..shared import get_logger, get_config, SecurityVault

logger = structlog.get_logger(__name__)


@dataclass
class GitHubRepository:
    """GitHub repository information"""
    name: str
    description: str
    url: str
    language: str
    stars: int
    forks: int
    last_updated: datetime
    topics: List[str]
    readme_summary: str = ""
    tech_stack: List[str] = None
    cv_bullet_points: List[str] = None
    
    def __post_init__(self):
        if self.tech_stack is None:
            self.tech_stack = []
        if self.cv_bullet_points is None:
            self.cv_bullet_points = []


@dataclass
class GitHubProfile:
    """Complete GitHub profile analysis"""
    username: str
    total_repos: int
    total_stars: int
    total_commits: int
    languages: Dict[str, int]
    top_repositories: List[GitHubRepository]
    contribution_streak: int
    profile_summary: str
    skill_keywords: List[str]


class GitHubIndexer:
    """
    GitHub repository indexer and analyzer
    Extracts project information for CV enhancement
    """
    
    def __init__(self):
        self.config = get_config()
        self.vault = SecurityVault()
        self.github_token = None
        self._load_credentials()
        
        # Tech stack detection patterns
        self.tech_patterns = {
            'python': ['python', 'django', 'flask', 'fastapi', 'pandas', 'numpy'],
            'javascript': ['javascript', 'node', 'react', 'vue', 'angular', 'express'],
            'rust': ['rust', 'cargo', 'tokio', 'serde', 'actix'],
            'go': ['golang', 'go', 'gin', 'gorilla', 'gorm'],
            'java': ['java', 'spring', 'maven', 'gradle', 'hibernate'],
            'cpp': ['c++', 'cpp', 'cmake', 'boost', 'qt'],
            'blockchain': ['solidity', 'ethereum', 'web3', 'smart contract', 'defi'],
            'ml': ['machine learning', 'tensorflow', 'pytorch', 'scikit', 'keras'],
            'devops': ['docker', 'kubernetes', 'aws', 'terraform', 'jenkins']
        }
        
        logger.info("GitHub Indexer initialized")
    
    def _load_credentials(self):
        """Load GitHub credentials"""
        try:
            self.github_token = self.vault.get_credential('github', 'access_token')
        except Exception as e:
            logger.warning("GitHub credentials not found", error=str(e))
    
    async def analyze_profile(self, username: str) -> GitHubProfile:
        """
        Analyze complete GitHub profile
        
        Args:
            username: GitHub username
            
        Returns:
            GitHubProfile with complete analysis
        """
        try:
            logger.info("Analyzing GitHub profile", username=username)
            
            # Get user information
            user_data = await self._get_user_data(username)
            
            # Get repositories
            repositories = await self._get_repositories(username)
            
            # Analyze repositories
            analyzed_repos = []
            for repo_data in repositories[:20]:  # Top 20 repos
                repo = await self._analyze_repository(repo_data)
                if repo:
                    analyzed_repos.append(repo)
            
            # Calculate statistics
            total_stars = sum(repo.stars for repo in analyzed_repos)
            languages = self._calculate_language_stats(analyzed_repos)
            
            # Generate profile summary
            profile_summary = await self._generate_profile_summary(user_data, analyzed_repos)
            
            # Extract skill keywords
            skill_keywords = self._extract_skill_keywords(analyzed_repos)
            
            profile = GitHubProfile(
                username=username,
                total_repos=user_data.get('public_repos', 0),
                total_stars=total_stars,
                total_commits=0,  # Would need additional API calls
                languages=languages,
                top_repositories=analyzed_repos,
                contribution_streak=0,  # Would need contribution API
                profile_summary=profile_summary,
                skill_keywords=skill_keywords
            )
            
            logger.info("GitHub profile analysis completed", 
                       username=username,
                       repos_analyzed=len(analyzed_repos),
                       total_stars=total_stars)
            
            return profile
            
        except Exception as e:
            logger.error("GitHub profile analysis failed", username=username, error=str(e))
            raise
    
    async def _get_user_data(self, username: str) -> Dict[str, Any]:
        """Get GitHub user data"""
        headers = {}
        if self.github_token:
            headers['Authorization'] = f'token {self.github_token}'
        
        response = requests.get(f'https://api.github.com/users/{username}', headers=headers)
        response.raise_for_status()
        
        return response.json()
    
    async def _get_repositories(self, username: str) -> List[Dict[str, Any]]:
        """Get user repositories"""
        headers = {}
        if self.github_token:
            headers['Authorization'] = f'token {self.github_token}'
        
        repos = []
        page = 1
        
        while len(repos) < 100:  # Limit to 100 repos
            response = requests.get(
                f'https://api.github.com/users/{username}/repos',
                headers=headers,
                params={'page': page, 'per_page': 30, 'sort': 'updated'}
            )
            
            if response.status_code != 200:
                break
            
            page_repos = response.json()
            if not page_repos:
                break
            
            repos.extend(page_repos)
            page += 1
        
        return repos
    
    async def _analyze_repository(self, repo_data: Dict[str, Any]) -> Optional[GitHubRepository]:
        """Analyze a single repository"""
        try:
            # Extract basic information
            name = repo_data.get('name', '')
            description = repo_data.get('description', '') or ''
            url = repo_data.get('html_url', '')
            language = repo_data.get('language', '') or 'Unknown'
            stars = repo_data.get('stargazers_count', 0)
            forks = repo_data.get('forks_count', 0)
            topics = repo_data.get('topics', [])
            
            # Parse last updated
            updated_str = repo_data.get('updated_at', '')
            last_updated = datetime.fromisoformat(updated_str.replace('Z', '+00:00')) if updated_str else datetime.utcnow()
            
            # Get README summary
            readme_summary = await self._get_readme_summary(repo_data.get('full_name', ''))
            
            # Detect tech stack
            tech_stack = self._detect_tech_stack(description, readme_summary, language, topics)
            
            # Generate CV bullet points
            cv_bullet_points = self._generate_cv_bullets(name, description, tech_stack, stars, forks)
            
            repository = GitHubRepository(
                name=name,
                description=description,
                url=url,
                language=language,
                stars=stars,
                forks=forks,
                last_updated=last_updated,
                topics=topics,
                readme_summary=readme_summary,
                tech_stack=tech_stack,
                cv_bullet_points=cv_bullet_points
            )
            
            return repository
            
        except Exception as e:
            logger.warning("Repository analysis failed", repo=repo_data.get('name'), error=str(e))
            return None
    
    async def _get_readme_summary(self, full_name: str) -> str:
        """Get repository README summary"""
        try:
            headers = {}
            if self.github_token:
                headers['Authorization'] = f'token {self.github_token}'
            
            response = requests.get(
                f'https://api.github.com/repos/{full_name}/readme',
                headers=headers
            )
            
            if response.status_code == 200:
                readme_data = response.json()
                # In production, would decode base64 content and summarize
                return "README available"
            
            return ""
            
        except Exception as e:
            logger.debug("README fetch failed", repo=full_name, error=str(e))
            return ""
    
    def _detect_tech_stack(self, description: str, readme: str, language: str, topics: List[str]) -> List[str]:
        """Detect technology stack from repository information"""
        tech_stack = set()
        
        # Add primary language
        if language and language != 'Unknown':
            tech_stack.add(language.lower())
        
        # Add topics
        for topic in topics:
            tech_stack.add(topic.lower())
        
        # Analyze description and README
        text = (description + ' ' + readme).lower()
        
        for category, keywords in self.tech_patterns.items():
            for keyword in keywords:
                if keyword in text:
                    tech_stack.add(keyword)
        
        return list(tech_stack)
    
    def _generate_cv_bullets(self, name: str, description: str, tech_stack: List[str], 
                           stars: int, forks: int) -> List[str]:
        """Generate CV bullet points for repository"""
        bullets = []
        
        # Main project bullet
        if description:
            tech_str = ', '.join(tech_stack[:3]) if tech_stack else ''
            bullet = f"Developed {name}: {description}"
            if tech_str:
                bullet += f" using {tech_str}"
            bullets.append(bullet)
        
        # Popularity bullet
        if stars > 10 or forks > 5:
            bullets.append(f"Open source project with {stars} stars and {forks} forks on GitHub")
        
        # Technical achievements
        if 'machine learning' in tech_stack or 'ml' in tech_stack:
            bullets.append("Implemented machine learning algorithms and data processing pipelines")
        
        if 'blockchain' in tech_stack or 'web3' in tech_stack:
            bullets.append("Built blockchain applications and smart contracts")
        
        if 'api' in description.lower() or 'rest' in description.lower():
            bullets.append("Designed and implemented RESTful APIs with comprehensive documentation")
        
        return bullets[:3]  # Limit to 3 bullets per project
    
    def _calculate_language_stats(self, repositories: List[GitHubRepository]) -> Dict[str, int]:
        """Calculate language usage statistics"""
        language_count = {}
        
        for repo in repositories:
            if repo.language and repo.language != 'Unknown':
                language_count[repo.language] = language_count.get(repo.language, 0) + 1
        
        return language_count
    
    def _extract_skill_keywords(self, repositories: List[GitHubRepository]) -> List[str]:
        """Extract skill keywords from repositories"""
        skills = set()
        
        for repo in repositories:
            # Add tech stack
            skills.update(repo.tech_stack)
            
            # Add topics
            skills.update(repo.topics)
            
            # Add language
            if repo.language and repo.language != 'Unknown':
                skills.add(repo.language)
        
        # Filter and clean skills
        cleaned_skills = []
        for skill in skills:
            if len(skill) > 2 and skill.isalpha():
                cleaned_skills.append(skill.title())
        
        return sorted(cleaned_skills)
    
    async def _generate_profile_summary(self, user_data: Dict[str, Any], 
                                      repositories: List[GitHubRepository]) -> str:
        """Generate profile summary"""
        total_repos = len(repositories)
        total_stars = sum(repo.stars for repo in repositories)
        top_languages = sorted(
            self._calculate_language_stats(repositories).items(),
            key=lambda x: x[1],
            reverse=True
        )[:3]
        
        summary = f"Active GitHub developer with {total_repos} public repositories and {total_stars} total stars. "
        
        if top_languages:
            lang_str = ', '.join([lang for lang, _ in top_languages])
            summary += f"Primary languages: {lang_str}. "
        
        if repositories:
            recent_activity = len([r for r in repositories if r.last_updated > datetime.utcnow() - timedelta(days=90)])
            summary += f"Recent activity: {recent_activity} repositories updated in last 90 days."
        
        return summary
    
    async def get_trending_projects(self, language: str = None, days: int = 7) -> List[GitHubRepository]:
        """Get trending GitHub projects for inspiration"""
        try:
            headers = {}
            if self.github_token:
                headers['Authorization'] = f'token {self.github_token}'
            
            # Search for trending repositories
            query = f"created:>{(datetime.utcnow() - timedelta(days=days)).strftime('%Y-%m-%d')}"
            if language:
                query += f" language:{language}"
            
            response = requests.get(
                'https://api.github.com/search/repositories',
                headers=headers,
                params={'q': query, 'sort': 'stars', 'order': 'desc', 'per_page': 10}
            )
            
            if response.status_code == 200:
                data = response.json()
                trending_repos = []
                
                for repo_data in data.get('items', []):
                    repo = await self._analyze_repository(repo_data)
                    if repo:
                        trending_repos.append(repo)
                
                return trending_repos
            
            return []
            
        except Exception as e:
            logger.error("Failed to get trending projects", error=str(e))
            return []
    
    def generate_cv_section(self, profile: GitHubProfile, max_projects: int = 5) -> Dict[str, Any]:
        """Generate CV section from GitHub profile"""
        # Sort repositories by relevance (stars + recency)
        sorted_repos = sorted(
            profile.top_repositories,
            key=lambda r: r.stars + (1 if r.last_updated > datetime.utcnow() - timedelta(days=180) else 0),
            reverse=True
        )
        
        cv_section = {
            'title': 'Open Source Projects',
            'summary': profile.profile_summary,
            'projects': []
        }
        
        for repo in sorted_repos[:max_projects]:
            project = {
                'name': repo.name,
                'url': repo.url,
                'description': repo.description,
                'technologies': repo.tech_stack,
                'achievements': repo.cv_bullet_points,
                'stats': f"{repo.stars} stars, {repo.forks} forks"
            }
            cv_section['projects'].append(project)
        
        return cv_section


if __name__ == "__main__":
    # Example usage
    async def test_github_indexer():
        indexer = GitHubIndexer()
        
        # Test with a sample username
        try:
            profile = await indexer.analyze_profile("octocat")
            print(f"✅ Analyzed profile: {profile.username}")
            print(f"📊 Total repos: {profile.total_repos}")
            print(f"⭐ Total stars: {profile.total_stars}")
            print(f"🔧 Top languages: {list(profile.languages.keys())[:3]}")
            
        except Exception as e:
            print(f"❌ GitHub analysis failed: {e}")
    
    # asyncio.run(test_github_indexer())
    print("GitHub Indexer ready for use")
