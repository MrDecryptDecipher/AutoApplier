"""
📧 AutoApplier-X Email & LinkedIn Agent
Automated recruiter outreach and email management
"""

from .email_manager import EmailManager
from .linkedin_messenger import LinkedInMessenger
from .recruiter_finder import RecruiterFinder
from .outreach_templates import OutreachTemplateManager
from .email_tracker import EmailTracker

__version__ = "1.0.0"
__author__ = "AutoApplier-X Team"

__all__ = [
    "EmailManager",
    "LinkedInMessenger", 
    "RecruiterFinder",
    "OutreachTemplateManager",
    "EmailTracker"
]
