"""
📝 AutoApplier-X Application Handler
Automated job application submission with form filling and file uploads
"""

import asyncio
import os
import time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import structlog
from .browser_engine import BrowserEngine
from .platform_scrapers import JobListing
from .form_filler import FormFiller
from ..shared import get_logger, get_config
from ..agent_resume import ParsedResume

logger = structlog.get_logger(__name__)


@dataclass
class ApplicationResult:
    """Application submission result"""
    job_id: str
    platform: str
    success: bool
    application_id: Optional[str] = None
    error_message: Optional[str] = None
    screenshot_path: Optional[str] = None
    submitted_at: Optional[datetime] = None
    processing_time: float = 0.0
    
    def __post_init__(self):
        if self.submitted_at is None:
            self.submitted_at = datetime.utcnow()


@dataclass
class ApplicationData:
    """Data needed for job application"""
    resume_path: str
    cover_letter_path: Optional[str] = None
    personal_info: Dict[str, str] = None
    work_authorization: str = "yes"
    willing_to_relocate: str = "yes"
    salary_expectation: Optional[int] = None
    availability: str = "immediately"
    
    def __post_init__(self):
        if self.personal_info is None:
            self.personal_info = {}


class ApplicationHandler:
    """
    Handles automated job application submission across platforms
    Manages form filling, file uploads, and application tracking
    """
    
    def __init__(self, browser_engine: BrowserEngine):
        self.browser_engine = browser_engine
        self.form_filler = FormFiller(browser_engine)
        self.config = get_config()
        
        # Platform-specific application handlers
        self.platform_handlers = {
            'linkedin': self._handle_linkedin_application,
            'indeed': self._handle_indeed_application,
            'upwork': self._handle_upwork_application,
            'glassdoor': self._handle_glassdoor_application
        }
        
        # Common form field mappings
        self.common_fields = {
            'first_name': ['firstName', 'first_name', 'fname', 'given_name'],
            'last_name': ['lastName', 'last_name', 'lname', 'family_name'],
            'email': ['email', 'emailAddress', 'email_address'],
            'phone': ['phone', 'phoneNumber', 'phone_number', 'mobile'],
            'address': ['address', 'street_address', 'address1'],
            'city': ['city', 'locality'],
            'state': ['state', 'region', 'province'],
            'zip_code': ['zipCode', 'zip_code', 'postal_code'],
            'country': ['country'],
            'linkedin_url': ['linkedinUrl', 'linkedin_url', 'linkedin'],
            'github_url': ['githubUrl', 'github_url', 'github'],
            'website': ['website', 'portfolio_url', 'personal_website']
        }
        
        logger.info("Application Handler initialized")
    
    async def apply_to_job(self, job: JobListing, application_data: ApplicationData, 
                          session_id: str) -> ApplicationResult:
        """
        Apply to a specific job
        
        Args:
            job: Job listing to apply to
            application_data: Application data and files
            session_id: Browser session ID
            
        Returns:
            ApplicationResult with submission status
        """
        start_time = time.time()
        
        try:
            logger.info("Starting job application", 
                       job_id=job.job_id, 
                       platform=job.platform,
                       title=job.title,
                       company=job.company)
            
            # Get platform-specific handler
            handler = self.platform_handlers.get(job.platform)
            if not handler:
                raise ValueError(f"No handler for platform: {job.platform}")
            
            # Navigate to application page
            if job.application_url:
                await self.browser_engine.navigate_to(session_id, job.application_url)
            else:
                await self.browser_engine.navigate_to(session_id, job.url)
            
            await self.browser_engine.human_delay(1000, 2000)
            
            # Take screenshot before application
            screenshot_path = await self.browser_engine.take_screenshot(
                session_id, f"data/screenshots/before_apply_{job.job_id}_{int(time.time())}.png"
            )
            
            # Execute platform-specific application
            result = await handler(job, application_data, session_id)
            
            # Calculate processing time
            processing_time = time.time() - start_time
            result.processing_time = processing_time
            result.screenshot_path = screenshot_path
            
            if result.success:
                logger.info("Job application successful", 
                           job_id=job.job_id,
                           application_id=result.application_id,
                           processing_time=processing_time)
            else:
                logger.error("Job application failed", 
                           job_id=job.job_id,
                           error=result.error_message,
                           processing_time=processing_time)
            
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = str(e)
            
            logger.error("Job application error", 
                        job_id=job.job_id,
                        error=error_msg,
                        processing_time=processing_time)
            
            return ApplicationResult(
                job_id=job.job_id,
                platform=job.platform,
                success=False,
                error_message=error_msg,
                processing_time=processing_time
            )
    
    async def _handle_linkedin_application(self, job: JobListing, 
                                         application_data: ApplicationData, 
                                         session_id: str) -> ApplicationResult:
        """Handle LinkedIn Easy Apply application"""
        try:
            page = await self.browser_engine.get_page(session_id)
            
            # Look for Easy Apply button
            easy_apply_selectors = [
                '.jobs-apply-button--top-card',
                '.jobs-apply-button',
                'button[aria-label*="Easy Apply"]',
                'button:has-text("Easy Apply")'
            ]
            
            easy_apply_button = None
            for selector in easy_apply_selectors:
                try:
                    easy_apply_button = await page.wait_for_selector(selector, timeout=5000)
                    if easy_apply_button:
                        break
                except:
                    continue
            
            if not easy_apply_button:
                return ApplicationResult(
                    job_id=job.job_id,
                    platform=job.platform,
                    success=False,
                    error_message="Easy Apply button not found"
                )
            
            # Click Easy Apply
            await self.browser_engine.human_click(session_id, easy_apply_selectors[0])
            await self.browser_engine.human_delay(1000, 2000)
            
            # Handle multi-step application process
            application_id = await self._handle_linkedin_application_flow(
                job, application_data, session_id
            )
            
            return ApplicationResult(
                job_id=job.job_id,
                platform=job.platform,
                success=True,
                application_id=application_id
            )
            
        except Exception as e:
            return ApplicationResult(
                job_id=job.job_id,
                platform=job.platform,
                success=False,
                error_message=str(e)
            )
    
    async def _handle_linkedin_application_flow(self, job: JobListing, 
                                              application_data: ApplicationData, 
                                              session_id: str) -> Optional[str]:
        """Handle LinkedIn's multi-step application flow"""
        try:
            page = await self.browser_engine.get_page(session_id)
            step = 1
            max_steps = 5
            
            while step <= max_steps:
                logger.debug("Processing LinkedIn application step", step=step, job_id=job.job_id)
                
                # Wait for modal to load
                await page.wait_for_selector('.jobs-easy-apply-modal', timeout=10000)
                await self.browser_engine.human_delay(500, 1000)
                
                # Check for resume upload
                resume_upload = await page.query_selector('input[type="file"]')
                if resume_upload and application_data.resume_path:
                    await resume_upload.set_input_files(application_data.resume_path)
                    await self.browser_engine.human_delay(1000, 2000)
                
                # Fill form fields
                await self._fill_linkedin_form_fields(application_data, session_id)
                
                # Look for Next/Submit button
                next_button = await page.query_selector('button[aria-label="Continue to next step"]')
                submit_button = await page.query_selector('button[aria-label="Submit application"]')
                
                if submit_button:
                    # Final submission
                    await self.browser_engine.human_click(session_id, 'button[aria-label="Submit application"]')
                    await self.browser_engine.human_delay(2000, 3000)
                    
                    # Look for confirmation
                    try:
                        await page.wait_for_selector('.jobs-easy-apply-confirmation', timeout=10000)
                        logger.info("LinkedIn application submitted successfully", job_id=job.job_id)
                        return f"linkedin_{job.job_id}_{int(time.time())}"
                    except:
                        logger.warning("No confirmation found", job_id=job.job_id)
                        return None
                
                elif next_button:
                    # Continue to next step
                    await self.browser_engine.human_click(session_id, 'button[aria-label="Continue to next step"]')
                    await self.browser_engine.human_delay(1000, 2000)
                    step += 1
                
                else:
                    # No more buttons found
                    break
            
            logger.warning("LinkedIn application flow incomplete", job_id=job.job_id, final_step=step)
            return None
            
        except Exception as e:
            logger.error("LinkedIn application flow error", job_id=job.job_id, error=str(e))
            return None
    
    async def _fill_linkedin_form_fields(self, application_data: ApplicationData, session_id: str):
        """Fill LinkedIn application form fields"""
        try:
            page = await self.browser_engine.get_page(session_id)
            
            # Common LinkedIn form fields
            field_mappings = {
                'phone': application_data.personal_info.get('phone', ''),
                'location': application_data.personal_info.get('city', ''),
                'salary': str(application_data.salary_expectation) if application_data.salary_expectation else '',
                'availability': application_data.availability
            }
            
            # Fill text inputs
            for field_name, value in field_mappings.items():
                if not value:
                    continue
                
                selectors = [
                    f'input[name*="{field_name}"]',
                    f'input[id*="{field_name}"]',
                    f'input[placeholder*="{field_name}"]'
                ]
                
                for selector in selectors:
                    try:
                        element = await page.query_selector(selector)
                        if element:
                            await self.browser_engine.human_type(session_id, selector, value)
                            break
                    except:
                        continue
            
            # Handle dropdowns and radio buttons
            await self._handle_linkedin_dropdowns(application_data, session_id)
            
        except Exception as e:
            logger.warning("Error filling LinkedIn form fields", error=str(e))
    
    async def _handle_linkedin_dropdowns(self, application_data: ApplicationData, session_id: str):
        """Handle LinkedIn dropdown selections"""
        try:
            page = await self.browser_engine.get_page(session_id)
            
            # Work authorization
            work_auth_dropdown = await page.query_selector('select[name*="workAuthorization"]')
            if work_auth_dropdown:
                await page.select_option('select[name*="workAuthorization"]', application_data.work_authorization)
            
            # Willing to relocate
            relocate_dropdown = await page.query_selector('select[name*="relocate"]')
            if relocate_dropdown:
                await page.select_option('select[name*="relocate"]', application_data.willing_to_relocate)
            
        except Exception as e:
            logger.warning("Error handling LinkedIn dropdowns", error=str(e))
    
    async def _handle_indeed_application(self, job: JobListing, 
                                       application_data: ApplicationData, 
                                       session_id: str) -> ApplicationResult:
        """Handle Indeed application"""
        try:
            # Implementation for Indeed application flow
            # TODO: Implement Indeed-specific application logic
            
            return ApplicationResult(
                job_id=job.job_id,
                platform=job.platform,
                success=False,
                error_message="Indeed application not yet implemented"
            )
            
        except Exception as e:
            return ApplicationResult(
                job_id=job.job_id,
                platform=job.platform,
                success=False,
                error_message=str(e)
            )
    
    async def _handle_upwork_application(self, job: JobListing, 
                                       application_data: ApplicationData, 
                                       session_id: str) -> ApplicationResult:
        """Handle Upwork proposal submission"""
        try:
            # Implementation for Upwork proposal flow
            # TODO: Implement Upwork-specific application logic
            
            return ApplicationResult(
                job_id=job.job_id,
                platform=job.platform,
                success=False,
                error_message="Upwork application not yet implemented"
            )
            
        except Exception as e:
            return ApplicationResult(
                job_id=job.job_id,
                platform=job.platform,
                success=False,
                error_message=str(e)
            )
    
    async def _handle_glassdoor_application(self, job: JobListing, 
                                          application_data: ApplicationData, 
                                          session_id: str) -> ApplicationResult:
        """Handle Glassdoor application"""
        try:
            # Implementation for Glassdoor application flow
            # TODO: Implement Glassdoor-specific application logic
            
            return ApplicationResult(
                job_id=job.job_id,
                platform=job.platform,
                success=False,
                error_message="Glassdoor application not yet implemented"
            )
            
        except Exception as e:
            return ApplicationResult(
                job_id=job.job_id,
                platform=job.platform,
                success=False,
                error_message=str(e)
            )
    
    async def batch_apply(self, jobs: List[JobListing], application_data: ApplicationData) -> List[ApplicationResult]:
        """Apply to multiple jobs in batch"""
        results = []
        
        for job in jobs:
            try:
                # Create session for this application
                session_id = await self.browser_engine.create_session(job.platform, stealth_mode=True)
                
                # Apply to job
                result = await self.apply_to_job(job, application_data, session_id)
                results.append(result)
                
                # Close session
                await self.browser_engine.close_session(session_id)
                
                # Add delay between applications
                delay = self.config.agents.application_delay_min
                await asyncio.sleep(delay)
                
            except Exception as e:
                logger.error("Batch application error", job_id=job.job_id, error=str(e))
                results.append(ApplicationResult(
                    job_id=job.job_id,
                    platform=job.platform,
                    success=False,
                    error_message=str(e)
                ))
        
        return results


if __name__ == "__main__":
    # Example usage
    print("Application Handler ready for use")
