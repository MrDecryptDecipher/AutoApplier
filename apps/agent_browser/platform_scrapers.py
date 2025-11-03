"""
🔍 AutoApplier-X Platform Scrapers
Job discovery and scraping for LinkedIn, Indeed, Upwork, and Glassdoor
"""

import asyncio
import re
import json
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import structlog
from urllib.parse import urlencode, urlparse
from .browser_engine import BrowserEngine
from ..shared import get_logger, get_config

logger = structlog.get_logger(__name__)


@dataclass
class JobListing:
    """Job listing structure"""
    job_id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    platform: str
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    job_type: str = "full_time"
    experience_level: str = "mid"
    posted_date: Optional[datetime] = None
    application_url: str = ""
    easy_apply: bool = False
    scraped_at: datetime = None
    
    def __post_init__(self):
        if self.scraped_at is None:
            self.scraped_at = datetime.utcnow()


class LinkedInScraper:
    """
    LinkedIn job scraper with stealth capabilities
    Handles job discovery, filtering, and application detection
    """
    
    def __init__(self, browser_engine: BrowserEngine):
        self.browser_engine = browser_engine
        self.config = get_config()
        self.base_url = "https://www.linkedin.com"
        self.session_id = None
        
        # LinkedIn selectors
        self.selectors = {
            'login_email': 'input[name="session_key"]',
            'login_password': 'input[name="session_password"]',
            'login_button': 'button[type="submit"]',
            'job_search_input': 'input[placeholder*="Search jobs"]',
            'location_input': 'input[placeholder*="City"]',
            'search_button': 'button[aria-label*="Search"]',
            'job_cards': '.job-search-card',
            'job_title': '.job-search-card__title',
            'company_name': '.job-search-card__subtitle',
            'job_location': '.job-search-card__location',
            'easy_apply_button': '.jobs-apply-button--top-card',
            'job_description': '.jobs-description-content__text',
            'salary_info': '.job-search-card__salary-info'
        }
        
        logger.info("LinkedIn scraper initialized")
    
    async def start_session(self) -> str:
        """Start LinkedIn scraping session"""
        try:
            self.session_id = await self.browser_engine.create_session('linkedin', stealth_mode=True)
            
            # Navigate to LinkedIn
            success = await self.browser_engine.navigate_to(self.session_id, self.base_url)
            if not success:
                raise Exception("Failed to navigate to LinkedIn")
            
            logger.info("LinkedIn session started", session_id=self.session_id)
            return self.session_id
            
        except Exception as e:
            logger.error("Failed to start LinkedIn session", error=str(e))
            raise
    
    async def login(self, email: str, password: str) -> bool:
        """Login to LinkedIn"""
        try:
            if not self.session_id:
                await self.start_session()
            
            page = await self.browser_engine.get_page(self.session_id)
            
            # Navigate to login page
            await self.browser_engine.navigate_to(self.session_id, f"{self.base_url}/login")
            
            # Fill login form
            await self.browser_engine.human_type(self.session_id, self.selectors['login_email'], email)
            await self.browser_engine.human_delay(500, 1000)
            
            await self.browser_engine.human_type(self.session_id, self.selectors['login_password'], password)
            await self.browser_engine.human_delay(500, 1000)
            
            # Submit login
            await self.browser_engine.human_click(self.session_id, self.selectors['login_button'])
            
            # Wait for navigation
            await page.wait_for_url("**/feed/**", timeout=30000)
            
            logger.info("LinkedIn login successful", session_id=self.session_id)
            return True
            
        except Exception as e:
            logger.error("LinkedIn login failed", error=str(e))
            return False
    
    async def search_jobs(self, keywords: str, location: str = "United States", 
                         limit: int = 50, easy_apply_only: bool = True) -> List[JobListing]:
        """
        Search for jobs on LinkedIn
        
        Args:
            keywords: Job search keywords
            location: Job location
            limit: Maximum number of jobs to scrape
            easy_apply_only: Only return Easy Apply jobs
            
        Returns:
            List of JobListing objects
        """
        try:
            if not self.session_id:
                await self.start_session()
            
            page = await self.browser_engine.get_page(self.session_id)
            
            # Build search URL
            search_params = {
                'keywords': keywords,
                'location': location,
                'f_LF': 'f_AL' if easy_apply_only else '',  # Easy Apply filter
                'f_TPR': 'r86400',  # Posted in last 24 hours
                'f_JT': 'F'  # Full-time jobs
            }
            
            search_url = f"{self.base_url}/jobs/search?" + urlencode(search_params)
            
            # Navigate to search results
            await self.browser_engine.navigate_to(self.session_id, search_url)
            await self.browser_engine.human_delay(2000, 3000)
            
            jobs = []
            page_num = 0
            
            while len(jobs) < limit and page_num < 10:  # Max 10 pages
                # Scroll to load more jobs
                await self.browser_engine.human_scroll(self.session_id, 'down', 3)
                await self.browser_engine.human_delay(1000, 2000)
                
                # Get job cards on current page
                job_cards = await page.query_selector_all(self.selectors['job_cards'])
                
                for card in job_cards:
                    if len(jobs) >= limit:
                        break
                    
                    try:
                        job = await self._extract_job_from_card(card)
                        if job and (not easy_apply_only or job.easy_apply):
                            jobs.append(job)
                            
                    except Exception as e:
                        logger.warning("Failed to extract job from card", error=str(e))
                        continue
                
                # Try to go to next page
                try:
                    next_button = await page.query_selector('button[aria-label="Next"]')
                    if next_button and await next_button.is_enabled():
                        await self.browser_engine.human_click(self.session_id, 'button[aria-label="Next"]')
                        await self.browser_engine.human_delay(2000, 3000)
                        page_num += 1
                    else:
                        break
                except:
                    break
            
            logger.info("LinkedIn job search completed", 
                       keywords=keywords, jobs_found=len(jobs))
            
            return jobs
            
        except Exception as e:
            logger.error("LinkedIn job search failed", keywords=keywords, error=str(e))
            return []
    
    async def _extract_job_from_card(self, card) -> Optional[JobListing]:
        """Extract job information from a job card element"""
        try:
            # Extract basic info
            title_elem = await card.query_selector(self.selectors['job_title'])
            title = await title_elem.inner_text() if title_elem else "Unknown Title"
            
            company_elem = await card.query_selector(self.selectors['company_name'])
            company = await company_elem.inner_text() if company_elem else "Unknown Company"
            
            location_elem = await card.query_selector(self.selectors['job_location'])
            location = await location_elem.inner_text() if location_elem else "Unknown Location"
            
            # Get job URL
            link_elem = await card.query_selector('a[href*="/jobs/view/"]')
            job_url = await link_elem.get_attribute('href') if link_elem else ""
            if job_url and not job_url.startswith('http'):
                job_url = self.base_url + job_url
            
            # Extract job ID from URL
            job_id = ""
            if job_url:
                match = re.search(r'/jobs/view/(\d+)', job_url)
                if match:
                    job_id = match.group(1)
            
            # Check for Easy Apply
            easy_apply_elem = await card.query_selector('.jobs-apply-button')
            easy_apply = easy_apply_elem is not None
            
            # Extract salary if available
            salary_elem = await card.query_selector(self.selectors['salary_info'])
            salary_min, salary_max = None, None
            if salary_elem:
                salary_text = await salary_elem.inner_text()
                salary_min, salary_max = self._parse_salary(salary_text)
            
            # Create job listing
            job = JobListing(
                job_id=job_id or f"linkedin_{int(datetime.utcnow().timestamp())}",
                title=title.strip(),
                company=company.strip(),
                location=location.strip(),
                description="",  # Will be filled when viewing job details
                url=job_url,
                platform="linkedin",
                salary_min=salary_min,
                salary_max=salary_max,
                easy_apply=easy_apply,
                application_url=job_url
            )
            
            return job
            
        except Exception as e:
            logger.warning("Failed to extract job from card", error=str(e))
            return None
    
    async def get_job_details(self, job: JobListing) -> JobListing:
        """Get detailed job description"""
        try:
            if not job.url:
                return job
            
            # Navigate to job page
            await self.browser_engine.navigate_to(self.session_id, job.url)
            await self.browser_engine.human_delay(1000, 2000)
            
            page = await self.browser_engine.get_page(self.session_id)
            
            # Extract job description
            desc_elem = await page.query_selector(self.selectors['job_description'])
            if desc_elem:
                job.description = await desc_elem.inner_text()
            
            logger.debug("Job details extracted", job_id=job.job_id)
            return job
            
        except Exception as e:
            logger.warning("Failed to get job details", job_id=job.job_id, error=str(e))
            return job
    
    def _parse_salary(self, salary_text: str) -> Tuple[Optional[int], Optional[int]]:
        """Parse salary range from text"""
        try:
            # Remove common prefixes/suffixes
            text = salary_text.lower().replace('$', '').replace(',', '').replace('k', '000')
            
            # Look for range pattern (e.g., "80000 - 120000")
            range_match = re.search(r'(\d+)\s*-\s*(\d+)', text)
            if range_match:
                return int(range_match.group(1)), int(range_match.group(2))
            
            # Look for single number
            single_match = re.search(r'(\d+)', text)
            if single_match:
                salary = int(single_match.group(1))
                return salary, salary
            
            return None, None
            
        except:
            return None, None
    
    async def close_session(self):
        """Close LinkedIn session"""
        if self.session_id:
            await self.browser_engine.close_session(self.session_id)
            self.session_id = None


class IndeedScraper:
    """Indeed job scraper"""
    
    def __init__(self, browser_engine: BrowserEngine):
        self.browser_engine = browser_engine
        self.base_url = "https://www.indeed.com"
        self.session_id = None
        
        logger.info("Indeed scraper initialized")
    
    async def search_jobs(self, keywords: str, location: str = "United States", 
                         limit: int = 50) -> List[JobListing]:
        """Search for jobs on Indeed"""
        try:
            self.session_id = await self.browser_engine.create_session('indeed')
            
            # Build search URL
            search_params = {
                'q': keywords,
                'l': location,
                'fromage': '1',  # Last 24 hours
                'jt': 'fulltime'
            }
            
            search_url = f"{self.base_url}/jobs?" + urlencode(search_params)
            
            # Navigate and scrape
            await self.browser_engine.navigate_to(self.session_id, search_url)
            
            # Implementation similar to LinkedIn but with Indeed-specific selectors
            jobs = []
            # TODO: Implement Indeed-specific scraping logic
            
            logger.info("Indeed job search completed", jobs_found=len(jobs))
            return jobs
            
        except Exception as e:
            logger.error("Indeed job search failed", error=str(e))
            return []
        finally:
            if self.session_id:
                await self.browser_engine.close_session(self.session_id)


class UpworkScraper:
    """Upwork freelance job scraper"""
    
    def __init__(self, browser_engine: BrowserEngine):
        self.browser_engine = browser_engine
        self.base_url = "https://www.upwork.com"
        self.session_id = None
        
        logger.info("Upwork scraper initialized")
    
    async def search_jobs(self, keywords: str, limit: int = 20) -> List[JobListing]:
        """Search for freelance jobs on Upwork"""
        try:
            self.session_id = await self.browser_engine.create_session('upwork')
            
            # Build search URL
            search_params = {
                'q': keywords,
                'sort': 'recency'
            }
            
            search_url = f"{self.base_url}/nx/search/jobs?" + urlencode(search_params)
            
            # Navigate and scrape
            await self.browser_engine.navigate_to(self.session_id, search_url)
            
            # Implementation for Upwork-specific scraping
            jobs = []
            # TODO: Implement Upwork-specific scraping logic
            
            logger.info("Upwork job search completed", jobs_found=len(jobs))
            return jobs
            
        except Exception as e:
            logger.error("Upwork job search failed", error=str(e))
            return []
        finally:
            if self.session_id:
                await self.browser_engine.close_session(self.session_id)


class GlassdoorScraper:
    """Glassdoor job scraper"""
    
    def __init__(self, browser_engine: BrowserEngine):
        self.browser_engine = browser_engine
        self.base_url = "https://www.glassdoor.com"
        self.session_id = None
        
        logger.info("Glassdoor scraper initialized")
    
    async def search_jobs(self, keywords: str, location: str = "United States", 
                         limit: int = 30) -> List[JobListing]:
        """Search for jobs on Glassdoor"""
        try:
            self.session_id = await self.browser_engine.create_session('glassdoor')
            
            # Build search URL
            search_params = {
                'sc.keyword': keywords,
                'locT': 'C',
                'locId': '1',
                'jobType': 'fulltime'
            }
            
            search_url = f"{self.base_url}/Job/jobs.htm?" + urlencode(search_params)
            
            # Navigate and scrape
            await self.browser_engine.navigate_to(self.session_id, search_url)
            
            # Implementation for Glassdoor-specific scraping
            jobs = []
            # TODO: Implement Glassdoor-specific scraping logic
            
            logger.info("Glassdoor job search completed", jobs_found=len(jobs))
            return jobs
            
        except Exception as e:
            logger.error("Glassdoor job search failed", error=str(e))
            return []
        finally:
            if self.session_id:
                await self.browser_engine.close_session(self.session_id)


if __name__ == "__main__":
    # Example usage
    async def test_scrapers():
        browser_engine = BrowserEngine()
        await browser_engine.start()
        
        try:
            # Test LinkedIn scraper
            linkedin = LinkedInScraper(browser_engine)
            jobs = await linkedin.search_jobs("python developer", "San Francisco", limit=5)
            
            print(f"Found {len(jobs)} LinkedIn jobs")
            for job in jobs[:3]:
                print(f"- {job.title} at {job.company}")
                
        finally:
            await browser_engine.stop()
    
    # asyncio.run(test_scrapers())
    print("Platform scrapers ready for use")
