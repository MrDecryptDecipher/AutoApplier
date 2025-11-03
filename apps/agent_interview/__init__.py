"""
🎤 AutoApplier-X Interview Agent
Interview scheduling, preparation, and negotiation automation
"""

from .calendar_agent import InterviewCalendarAgent
from .prep_generator import InterviewPrepGenerator
from .mock_interviewer import MockInterviewer
from .negotiation_agent import NegotiationAgent

__version__ = "1.0.0"
__author__ = "AutoApplier-X Team"

__all__ = [
    "InterviewCalendarAgent",
    "InterviewPrepGenerator",
    "MockInterviewer",
    "NegotiationAgent"
]
