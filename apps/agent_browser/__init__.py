"""
🤖 AutoApplier-X Browser Agent
Playwright-based automation for job applications across platforms
"""

from .browser_engine import BrowserEngine
from .platform_scrapers import LinkedInScraper, IndeedScraper, UpworkScraper, GlassdoorScraper
from .application_handler import ApplicationHandler
from .stealth_manager import StealthManager
from .form_filler import FormFiller

__version__ = "1.0.0"
__author__ = "AutoApplier-X Team"

__all__ = [
    "BrowserEngine",
    "LinkedInScraper",
    "IndeedScraper", 
    "UpworkScraper",
    "GlassdoorScraper",
    "ApplicationHandler",
    "StealthManager",
    "FormFiller"
]
