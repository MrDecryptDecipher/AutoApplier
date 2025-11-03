"""
📅 AutoApplier-X Interview Calendar Agent
Automated interview scheduling and calendar management
"""

import asyncio
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import structlog
from ..shared import get_logger, get_config, SecurityVault

logger = structlog.get_logger(__name__)


@dataclass
class InterviewSlot:
    """Interview time slot"""
    start_time: datetime
    end_time: datetime
    timezone: str
    available: bool = True
    interviewer: str = ""
    interview_type: str = ""  # phone, video, onsite


@dataclass
class Interview:
    """Interview information"""
    interview_id: str
    job_id: str
    company: str
    position: str
    interviewer_name: str
    interviewer_email: str
    scheduled_time: datetime
    duration_minutes: int
    interview_type: str
    meeting_link: Optional[str] = None
    location: Optional[str] = None
    status: str = "scheduled"  # scheduled, confirmed, completed, cancelled
    prep_materials: List[str] = None
    
    def __post_init__(self):
        if self.prep_materials is None:
            self.prep_materials = []


class InterviewCalendarAgent:
    """
    Automated interview scheduling and calendar management
    Integrates with Google Calendar and handles interview logistics
    """
    
    def __init__(self):
        self.config = get_config()
        self.vault = SecurityVault()
        self.calendar_service = None
        
        # Interview scheduling preferences
        self.preferences = {
            'preferred_times': {
                'monday': [(9, 17)],    # 9 AM to 5 PM
                'tuesday': [(9, 17)],
                'wednesday': [(9, 17)],
                'thursday': [(9, 17)],
                'friday': [(9, 16)],    # End earlier on Friday
                'saturday': [],         # No weekend interviews
                'sunday': []
            },
            'buffer_minutes': 30,       # Buffer between interviews
            'max_interviews_per_day': 3,
            'preferred_duration': 60,   # Default 1 hour
            'timezone': 'UTC'
        }
        
        # Scheduled interviews
        self.interviews: Dict[str, Interview] = {}
        
        logger.info("Interview Calendar Agent initialized")
    
    async def initialize_calendar_service(self):
        """Initialize Google Calendar service"""
        try:
            # In production, would initialize Google Calendar API
            # For now, simulate calendar service
            self.calendar_service = "mock_calendar_service"
            
            logger.info("Calendar service initialized")
            
        except Exception as e:
            logger.error("Failed to initialize calendar service", error=str(e))
            raise
    
    async def suggest_interview_slots(self, num_slots: int = 5, 
                                    days_ahead: int = 14) -> List[InterviewSlot]:
        """
        Suggest available interview slots
        
        Args:
            num_slots: Number of slots to suggest
            days_ahead: Look ahead this many days
            
        Returns:
            List of available InterviewSlot objects
        """
        try:
            available_slots = []
            current_date = datetime.utcnow().date()
            
            for day_offset in range(1, days_ahead + 1):
                check_date = current_date + timedelta(days=day_offset)
                day_name = check_date.strftime('%A').lower()
                
                # Skip if no preferred times for this day
                if day_name not in self.preferences['preferred_times']:
                    continue
                
                time_ranges = self.preferences['preferred_times'][day_name]
                
                for start_hour, end_hour in time_ranges:
                    # Generate hourly slots
                    for hour in range(start_hour, end_hour):
                        slot_start = datetime.combine(check_date, datetime.min.time().replace(hour=hour))
                        slot_end = slot_start + timedelta(hours=1)
                        
                        # Check if slot is available
                        if await self._is_slot_available(slot_start, slot_end):
                            slot = InterviewSlot(
                                start_time=slot_start,
                                end_time=slot_end,
                                timezone=self.preferences['timezone'],
                                available=True
                            )
                            available_slots.append(slot)
                            
                            if len(available_slots) >= num_slots:
                                break
                
                if len(available_slots) >= num_slots:
                    break
            
            logger.info("Interview slots suggested", count=len(available_slots))
            return available_slots
            
        except Exception as e:
            logger.error("Failed to suggest interview slots", error=str(e))
            return []
    
    async def _is_slot_available(self, start_time: datetime, end_time: datetime) -> bool:
        """Check if a time slot is available"""
        try:
            # Check against existing interviews
            for interview in self.interviews.values():
                interview_start = interview.scheduled_time
                interview_end = interview_start + timedelta(minutes=interview.duration_minutes)
                
                # Add buffer time
                buffer = timedelta(minutes=self.preferences['buffer_minutes'])
                interview_start -= buffer
                interview_end += buffer
                
                # Check for overlap
                if (start_time < interview_end and end_time > interview_start):
                    return False
            
            # Check daily interview limit
            day_interviews = len([
                i for i in self.interviews.values()
                if i.scheduled_time.date() == start_time.date()
            ])
            
            if day_interviews >= self.preferences['max_interviews_per_day']:
                return False
            
            # In production, would also check Google Calendar
            
            return True
            
        except Exception as e:
            logger.warning("Slot availability check failed", error=str(e))
            return False
    
    async def schedule_interview(self, job_id: str, company: str, position: str,
                               interviewer_name: str, interviewer_email: str,
                               preferred_slot: InterviewSlot,
                               interview_type: str = "video") -> Optional[Interview]:
        """
        Schedule an interview
        
        Args:
            job_id: Job application ID
            company: Company name
            position: Position title
            interviewer_name: Interviewer's name
            interviewer_email: Interviewer's email
            preferred_slot: Preferred time slot
            interview_type: Type of interview
            
        Returns:
            Interview object if successful
        """
        try:
            # Generate interview ID
            interview_id = f"interview_{job_id}_{int(datetime.utcnow().timestamp())}"
            
            # Create interview object
            interview = Interview(
                interview_id=interview_id,
                job_id=job_id,
                company=company,
                position=position,
                interviewer_name=interviewer_name,
                interviewer_email=interviewer_email,
                scheduled_time=preferred_slot.start_time,
                duration_minutes=self.preferences['preferred_duration'],
                interview_type=interview_type
            )
            
            # Generate meeting link for video interviews
            if interview_type == "video":
                interview.meeting_link = await self._generate_meeting_link(interview)
            
            # Add to calendar
            calendar_event = await self._create_calendar_event(interview)
            
            # Send confirmation email
            await self._send_interview_confirmation(interview)
            
            # Store interview
            self.interviews[interview_id] = interview
            
            logger.info("Interview scheduled successfully",
                       interview_id=interview_id,
                       company=company,
                       scheduled_time=preferred_slot.start_time)
            
            return interview
            
        except Exception as e:
            logger.error("Failed to schedule interview", error=str(e))
            return None
    
    async def _generate_meeting_link(self, interview: Interview) -> str:
        """Generate video meeting link"""
        try:
            # In production, would integrate with Zoom/Google Meet/Teams
            # For now, generate a placeholder link
            meeting_id = f"meeting_{interview.interview_id}"
            meeting_link = f"https://meet.google.com/{meeting_id}"
            
            logger.debug("Meeting link generated", link=meeting_link)
            return meeting_link
            
        except Exception as e:
            logger.warning("Failed to generate meeting link", error=str(e))
            return ""
    
    async def _create_calendar_event(self, interview: Interview) -> bool:
        """Create calendar event"""
        try:
            # In production, would create actual Google Calendar event
            event_data = {
                'summary': f"Interview: {interview.position} at {interview.company}",
                'description': f"Interview with {interview.interviewer_name}",
                'start': interview.scheduled_time.isoformat(),
                'end': (interview.scheduled_time + timedelta(minutes=interview.duration_minutes)).isoformat(),
                'attendees': [interview.interviewer_email]
            }
            
            if interview.meeting_link:
                event_data['description'] += f"\n\nMeeting Link: {interview.meeting_link}"
            
            logger.debug("Calendar event created", interview_id=interview.interview_id)
            return True
            
        except Exception as e:
            logger.error("Failed to create calendar event", error=str(e))
            return False
    
    async def _send_interview_confirmation(self, interview: Interview) -> bool:
        """Send interview confirmation email"""
        try:
            # In production, would send actual email
            confirmation_data = {
                'to': interview.interviewer_email,
                'subject': f"Interview Confirmation: {interview.position}",
                'body': f"""
                Dear {interview.interviewer_name},
                
                I am confirming our interview for the {interview.position} position at {interview.company}.
                
                Interview Details:
                - Date: {interview.scheduled_time.strftime('%A, %B %d, %Y')}
                - Time: {interview.scheduled_time.strftime('%I:%M %p')} ({self.preferences['timezone']})
                - Duration: {interview.duration_minutes} minutes
                - Type: {interview.interview_type.title()}
                
                {f"Meeting Link: {interview.meeting_link}" if interview.meeting_link else ""}
                
                I look forward to our conversation.
                
                Best regards,
                AutoApplier-X System
                """
            }
            
            logger.debug("Interview confirmation sent", interview_id=interview.interview_id)
            return True
            
        except Exception as e:
            logger.error("Failed to send interview confirmation", error=str(e))
            return False
    
    async def reschedule_interview(self, interview_id: str, new_slot: InterviewSlot) -> bool:
        """Reschedule an existing interview"""
        try:
            if interview_id not in self.interviews:
                raise ValueError(f"Interview {interview_id} not found")
            
            interview = self.interviews[interview_id]
            old_time = interview.scheduled_time
            
            # Update interview time
            interview.scheduled_time = new_slot.start_time
            
            # Update calendar event
            await self._create_calendar_event(interview)
            
            # Send reschedule notification
            await self._send_reschedule_notification(interview, old_time)
            
            logger.info("Interview rescheduled",
                       interview_id=interview_id,
                       old_time=old_time,
                       new_time=new_slot.start_time)
            
            return True
            
        except Exception as e:
            logger.error("Failed to reschedule interview", interview_id=interview_id, error=str(e))
            return False
    
    async def _send_reschedule_notification(self, interview: Interview, old_time: datetime) -> bool:
        """Send reschedule notification"""
        try:
            # In production, would send actual email
            notification_data = {
                'to': interview.interviewer_email,
                'subject': f"Interview Rescheduled: {interview.position}",
                'body': f"""
                Dear {interview.interviewer_name},
                
                I need to reschedule our interview for the {interview.position} position.
                
                Previous Time: {old_time.strftime('%A, %B %d, %Y at %I:%M %p')}
                New Time: {interview.scheduled_time.strftime('%A, %B %d, %Y at %I:%M %p')}
                
                {f"Meeting Link: {interview.meeting_link}" if interview.meeting_link else ""}
                
                I apologize for any inconvenience.
                
                Best regards,
                AutoApplier-X System
                """
            }
            
            logger.debug("Reschedule notification sent", interview_id=interview.interview_id)
            return True
            
        except Exception as e:
            logger.error("Failed to send reschedule notification", error=str(e))
            return False
    
    async def cancel_interview(self, interview_id: str, reason: str = "") -> bool:
        """Cancel an interview"""
        try:
            if interview_id not in self.interviews:
                raise ValueError(f"Interview {interview_id} not found")
            
            interview = self.interviews[interview_id]
            interview.status = "cancelled"
            
            # Send cancellation notification
            await self._send_cancellation_notification(interview, reason)
            
            # Remove from calendar
            # In production, would delete calendar event
            
            logger.info("Interview cancelled", interview_id=interview_id, reason=reason)
            return True
            
        except Exception as e:
            logger.error("Failed to cancel interview", interview_id=interview_id, error=str(e))
            return False
    
    async def _send_cancellation_notification(self, interview: Interview, reason: str) -> bool:
        """Send cancellation notification"""
        try:
            # In production, would send actual email
            notification_data = {
                'to': interview.interviewer_email,
                'subject': f"Interview Cancelled: {interview.position}",
                'body': f"""
                Dear {interview.interviewer_name},
                
                I need to cancel our scheduled interview for the {interview.position} position 
                on {interview.scheduled_time.strftime('%A, %B %d, %Y at %I:%M %p')}.
                
                {f"Reason: {reason}" if reason else ""}
                
                I apologize for any inconvenience and appreciate your understanding.
                
                Best regards,
                AutoApplier-X System
                """
            }
            
            logger.debug("Cancellation notification sent", interview_id=interview.interview_id)
            return True
            
        except Exception as e:
            logger.error("Failed to send cancellation notification", error=str(e))
            return False
    
    def get_upcoming_interviews(self, days_ahead: int = 7) -> List[Interview]:
        """Get upcoming interviews"""
        cutoff_date = datetime.utcnow() + timedelta(days=days_ahead)
        
        upcoming = [
            interview for interview in self.interviews.values()
            if (interview.scheduled_time > datetime.utcnow() and 
                interview.scheduled_time <= cutoff_date and
                interview.status == "scheduled")
        ]
        
        # Sort by scheduled time
        upcoming.sort(key=lambda x: x.scheduled_time)
        
        return upcoming
    
    def get_interview_statistics(self) -> Dict[str, Any]:
        """Get interview statistics"""
        total_interviews = len(self.interviews)
        
        if total_interviews == 0:
            return {
                'total_interviews': 0,
                'scheduled': 0,
                'completed': 0,
                'cancelled': 0,
                'upcoming_this_week': 0
            }
        
        status_counts = {}
        for interview in self.interviews.values():
            status = interview.status
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Count upcoming interviews this week
        week_ahead = datetime.utcnow() + timedelta(days=7)
        upcoming_this_week = len([
            i for i in self.interviews.values()
            if (i.scheduled_time > datetime.utcnow() and 
                i.scheduled_time <= week_ahead and
                i.status == "scheduled")
        ])
        
        return {
            'total_interviews': total_interviews,
            'scheduled': status_counts.get('scheduled', 0),
            'completed': status_counts.get('completed', 0),
            'cancelled': status_counts.get('cancelled', 0),
            'upcoming_this_week': upcoming_this_week,
            'status_breakdown': status_counts
        }


if __name__ == "__main__":
    # Example usage
    async def test_calendar_agent():
        agent = InterviewCalendarAgent()
        
        # Initialize calendar service
        await agent.initialize_calendar_service()
        
        # Suggest interview slots
        slots = await agent.suggest_interview_slots(5)
        print(f"✅ Suggested {len(slots)} interview slots")
        
        if slots:
            # Schedule a test interview
            interview = await agent.schedule_interview(
                job_id="test_job_123",
                company="Test Company",
                position="Software Engineer",
                interviewer_name="John Doe",
                interviewer_email="john@testcompany.com",
                preferred_slot=slots[0]
            )
            
            if interview:
                print(f"📅 Interview scheduled: {interview.interview_id}")
                
                # Get statistics
                stats = agent.get_interview_statistics()
                print(f"📊 Interview stats: {stats}")
    
    # asyncio.run(test_calendar_agent())
    print("Interview Calendar Agent ready for use")
