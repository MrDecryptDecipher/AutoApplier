"""
🥷 AutoApplier-X Stealth Manager
Advanced anti-detection and stealth capabilities for browser automation
"""

import random
import time
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import structlog
from .browser_engine import BrowserEngine
from ..shared import get_logger, get_config

logger = structlog.get_logger(__name__)


@dataclass
class StealthProfile:
    """Stealth behavior profile"""
    typing_speed_min: int = 50  # ms between keystrokes
    typing_speed_max: int = 150
    click_delay_min: int = 100  # ms before click
    click_delay_max: int = 300
    scroll_delay_min: int = 200  # ms between scrolls
    scroll_delay_max: int = 500
    page_load_wait_min: int = 1000  # ms to wait after page load
    page_load_wait_max: int = 3000
    mouse_movement_enabled: bool = True
    random_scrolling_enabled: bool = True
    tab_switching_enabled: bool = True


@dataclass
class DetectionEvent:
    """Detection event information"""
    event_type: str  # captcha, rate_limit, blocked, suspicious
    platform: str
    session_id: str
    timestamp: datetime
    details: Dict[str, Any]
    severity: str  # low, medium, high, critical


class StealthManager:
    """
    Advanced stealth management system
    Implements anti-detection techniques and behavioral mimicry
    """
    
    def __init__(self, browser_engine: BrowserEngine):
        self.browser_engine = browser_engine
        self.config = get_config()
        
        # Stealth profiles for different scenarios
        self.profiles = {
            'conservative': StealthProfile(
                typing_speed_min=80,
                typing_speed_max=200,
                click_delay_min=200,
                click_delay_max=500,
                page_load_wait_min=2000,
                page_load_wait_max=4000
            ),
            'moderate': StealthProfile(),  # Default values
            'aggressive': StealthProfile(
                typing_speed_min=30,
                typing_speed_max=100,
                click_delay_min=50,
                click_delay_max=200,
                page_load_wait_min=500,
                page_load_wait_max=1500
            )
        }
        
        # Detection patterns
        self.detection_patterns = {
            'captcha': [
                'captcha', 'recaptcha', 'hcaptcha', 'verify you are human',
                'prove you are not a robot', 'security check'
            ],
            'rate_limit': [
                'too many requests', 'rate limit', 'slow down',
                'try again later', 'temporarily blocked'
            ],
            'blocked': [
                'access denied', 'blocked', 'forbidden',
                'your account has been restricted', 'suspended'
            ],
            'suspicious': [
                'unusual activity', 'suspicious behavior',
                'automated traffic', 'bot detected'
            ]
        }
        
        # Platform-specific detection counters
        self.detection_events: List[DetectionEvent] = []
        self.session_behaviors: Dict[str, Dict[str, Any]] = {}
        
        logger.info("Stealth Manager initialized")
    
    async def apply_stealth_profile(self, session_id: str, profile_name: str = 'moderate'):
        """Apply stealth profile to a session"""
        try:
            if profile_name not in self.profiles:
                profile_name = 'moderate'
            
            profile = self.profiles[profile_name]
            
            # Store profile for session
            self.session_behaviors[session_id] = {
                'profile': profile,
                'start_time': datetime.utcnow(),
                'actions_count': 0,
                'last_action_time': datetime.utcnow(),
                'mouse_positions': [],
                'scroll_positions': []
            }
            
            logger.info("Stealth profile applied", 
                       session_id=session_id, profile=profile_name)
            
        except Exception as e:
            logger.error("Failed to apply stealth profile", 
                        session_id=session_id, error=str(e))
    
    async def perform_human_like_actions(self, session_id: str, duration_seconds: int = 30):
        """Perform random human-like actions to appear natural"""
        try:
            if session_id not in self.session_behaviors:
                await self.apply_stealth_profile(session_id)
            
            profile = self.session_behaviors[session_id]['profile']
            page = await self.browser_engine.get_page(session_id)
            
            end_time = time.time() + duration_seconds
            
            while time.time() < end_time:
                action = random.choice([
                    'scroll', 'mouse_move', 'pause', 'read_simulation'
                ])
                
                if action == 'scroll' and profile.random_scrolling_enabled:
                    await self._random_scroll(session_id)
                
                elif action == 'mouse_move' and profile.mouse_movement_enabled:
                    await self._random_mouse_movement(session_id)
                
                elif action == 'pause':
                    await self._human_pause(profile)
                
                elif action == 'read_simulation':
                    await self._simulate_reading(session_id)
                
                # Random delay between actions
                delay = random.uniform(2, 8)
                await asyncio.sleep(delay)
            
            logger.debug("Human-like actions completed", 
                        session_id=session_id, duration=duration_seconds)
            
        except Exception as e:
            logger.warning("Human-like actions failed", 
                          session_id=session_id, error=str(e))
    
    async def _random_scroll(self, session_id: str):
        """Perform random scrolling"""
        try:
            page = await self.browser_engine.get_page(session_id)
            
            # Random scroll direction and amount
            direction = random.choice(['up', 'down'])
            amount = random.randint(1, 4)
            
            await self.browser_engine.human_scroll(session_id, direction, amount)
            
            # Update session behavior
            if session_id in self.session_behaviors:
                scroll_pos = await page.evaluate('window.pageYOffset')
                self.session_behaviors[session_id]['scroll_positions'].append(scroll_pos)
            
        except Exception as e:
            logger.warning("Random scroll failed", error=str(e))
    
    async def _random_mouse_movement(self, session_id: str):
        """Perform random mouse movements"""
        try:
            page = await self.browser_engine.get_page(session_id)
            
            # Get viewport size
            viewport = await page.viewport_size()
            
            # Generate random mouse path
            start_x = random.randint(100, viewport['width'] - 100)
            start_y = random.randint(100, viewport['height'] - 100)
            
            end_x = random.randint(100, viewport['width'] - 100)
            end_y = random.randint(100, viewport['height'] - 100)
            
            # Move mouse in steps to simulate human movement
            steps = random.randint(5, 15)
            for i in range(steps):
                progress = i / steps
                x = start_x + (end_x - start_x) * progress
                y = start_y + (end_y - start_y) * progress
                
                await page.mouse.move(x, y)
                await asyncio.sleep(random.uniform(0.01, 0.05))
            
            # Update session behavior
            if session_id in self.session_behaviors:
                self.session_behaviors[session_id]['mouse_positions'].append((end_x, end_y))
            
        except Exception as e:
            logger.warning("Random mouse movement failed", error=str(e))
    
    async def _human_pause(self, profile: StealthProfile):
        """Simulate human reading/thinking pause"""
        pause_duration = random.uniform(1, 5)
        await asyncio.sleep(pause_duration)
    
    async def _simulate_reading(self, session_id: str):
        """Simulate reading behavior with eye tracking patterns"""
        try:
            page = await self.browser_engine.get_page(session_id)
            
            # Get text elements on page
            text_elements = await page.query_selector_all('p, h1, h2, h3, h4, h5, h6, span, div')
            
            if text_elements:
                # Select random text element to "read"
                element = random.choice(text_elements)
                
                # Get element position
                box = await element.bounding_box()
                if box:
                    # Simulate reading by moving mouse across text
                    start_x = box['x'] + 10
                    start_y = box['y'] + box['height'] / 2
                    
                    end_x = box['x'] + box['width'] - 10
                    end_y = start_y
                    
                    # Move mouse across text
                    steps = random.randint(3, 8)
                    for i in range(steps):
                        progress = i / steps
                        x = start_x + (end_x - start_x) * progress
                        y = start_y + random.uniform(-5, 5)  # Slight vertical variation
                        
                        await page.mouse.move(x, y)
                        await asyncio.sleep(random.uniform(0.1, 0.3))
                    
                    # Pause as if reading
                    reading_time = random.uniform(1, 4)
                    await asyncio.sleep(reading_time)
            
        except Exception as e:
            logger.warning("Reading simulation failed", error=str(e))
    
    async def check_for_detection(self, session_id: str) -> Optional[DetectionEvent]:
        """Check if automation has been detected"""
        try:
            page = await self.browser_engine.get_page(session_id)
            
            # Get page content
            page_content = await page.content()
            page_text = await page.evaluate('document.body.innerText || ""')
            
            # Check for detection patterns
            for detection_type, patterns in self.detection_patterns.items():
                for pattern in patterns:
                    if pattern.lower() in page_text.lower():
                        # Detection found
                        event = DetectionEvent(
                            event_type=detection_type,
                            platform=self._get_platform_from_url(page.url),
                            session_id=session_id,
                            timestamp=datetime.utcnow(),
                            details={'pattern': pattern, 'url': page.url},
                            severity=self._get_detection_severity(detection_type)
                        )
                        
                        self.detection_events.append(event)
                        
                        logger.warning("Detection event found", 
                                     event_type=detection_type,
                                     pattern=pattern,
                                     session_id=session_id)
                        
                        return event
            
            # Check for specific detection elements
            detection_selectors = [
                '[id*="captcha"]', '[class*="captcha"]',
                '[id*="recaptcha"]', '[class*="recaptcha"]',
                '[id*="hcaptcha"]', '[class*="hcaptcha"]',
                '.blocked', '.rate-limit', '.access-denied'
            ]
            
            for selector in detection_selectors:
                element = await page.query_selector(selector)
                if element:
                    event = DetectionEvent(
                        event_type='element_detection',
                        platform=self._get_platform_from_url(page.url),
                        session_id=session_id,
                        timestamp=datetime.utcnow(),
                        details={'selector': selector, 'url': page.url},
                        severity='medium'
                    )
                    
                    self.detection_events.append(event)
                    return event
            
            return None
            
        except Exception as e:
            logger.error("Detection check failed", session_id=session_id, error=str(e))
            return None
    
    def _get_platform_from_url(self, url: str) -> str:
        """Extract platform name from URL"""
        if 'linkedin.com' in url:
            return 'linkedin'
        elif 'indeed.com' in url:
            return 'indeed'
        elif 'upwork.com' in url:
            return 'upwork'
        elif 'glassdoor.com' in url:
            return 'glassdoor'
        else:
            return 'unknown'
    
    def _get_detection_severity(self, detection_type: str) -> str:
        """Get severity level for detection type"""
        severity_map = {
            'captcha': 'high',
            'rate_limit': 'medium',
            'blocked': 'critical',
            'suspicious': 'medium'
        }
        return severity_map.get(detection_type, 'low')
    
    async def handle_detection(self, event: DetectionEvent) -> bool:
        """Handle detection event with appropriate response"""
        try:
            logger.warning("Handling detection event", 
                          event_type=event.event_type,
                          severity=event.severity,
                          platform=event.platform)
            
            if event.event_type == 'captcha':
                return await self._handle_captcha(event)
            
            elif event.event_type == 'rate_limit':
                return await self._handle_rate_limit(event)
            
            elif event.event_type == 'blocked':
                return await self._handle_blocked(event)
            
            elif event.event_type == 'suspicious':
                return await self._handle_suspicious_activity(event)
            
            return False
            
        except Exception as e:
            logger.error("Detection handling failed", error=str(e))
            return False
    
    async def _handle_captcha(self, event: DetectionEvent) -> bool:
        """Handle CAPTCHA detection"""
        logger.warning("CAPTCHA detected - manual intervention required", 
                      session_id=event.session_id)
        
        # Take screenshot for manual review
        screenshot_path = await self.browser_engine.take_screenshot(
            event.session_id, 
            f"data/screenshots/captcha_{event.session_id}_{int(time.time())}.png"
        )
        
        # Pause automation and wait
        await asyncio.sleep(30)
        
        return False  # Requires manual intervention
    
    async def _handle_rate_limit(self, event: DetectionEvent) -> bool:
        """Handle rate limiting"""
        logger.info("Rate limit detected - implementing backoff", 
                   session_id=event.session_id)
        
        # Exponential backoff
        backoff_time = random.uniform(60, 300)  # 1-5 minutes
        await asyncio.sleep(backoff_time)
        
        return True
    
    async def _handle_blocked(self, event: DetectionEvent) -> bool:
        """Handle account blocking"""
        logger.error("Account blocked - stopping automation", 
                    session_id=event.session_id)
        
        # Close session immediately
        await self.browser_engine.close_session(event.session_id)
        
        return False
    
    async def _handle_suspicious_activity(self, event: DetectionEvent) -> bool:
        """Handle suspicious activity warning"""
        logger.warning("Suspicious activity detected - increasing stealth", 
                      session_id=event.session_id)
        
        # Switch to more conservative profile
        await self.apply_stealth_profile(event.session_id, 'conservative')
        
        # Perform extended human-like behavior
        await self.perform_human_like_actions(event.session_id, 60)
        
        return True
    
    def get_detection_summary(self, platform: str = None, 
                            hours: int = 24) -> Dict[str, Any]:
        """Get detection event summary"""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        recent_events = [
            event for event in self.detection_events
            if event.timestamp > cutoff_time and 
            (platform is None or event.platform == platform)
        ]
        
        summary = {
            'total_events': len(recent_events),
            'by_type': {},
            'by_platform': {},
            'by_severity': {}
        }
        
        for event in recent_events:
            # Count by type
            summary['by_type'][event.event_type] = summary['by_type'].get(event.event_type, 0) + 1
            
            # Count by platform
            summary['by_platform'][event.platform] = summary['by_platform'].get(event.platform, 0) + 1
            
            # Count by severity
            summary['by_severity'][event.severity] = summary['by_severity'].get(event.severity, 0) + 1
        
        return summary
    
    async def cleanup_session_behavior(self, session_id: str):
        """Clean up session behavior data"""
        if session_id in self.session_behaviors:
            del self.session_behaviors[session_id]


if __name__ == "__main__":
    # Example usage
    print("Stealth Manager ready for use")
