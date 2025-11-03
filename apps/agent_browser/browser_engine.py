"""
🌐 AutoApplier-X Browser Engine
Core Playwright automation engine with stealth capabilities
"""

import asyncio
import random
import time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import structlog
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from ..shared import get_logger, get_config, ProxyManager

logger = structlog.get_logger(__name__)


@dataclass
class BrowserSession:
    """Browser session information"""
    browser: Browser
    context: BrowserContext
    page: Page
    user_agent: str
    proxy: Optional[str]
    platform: str
    session_id: str
    created_at: datetime


class BrowserEngine:
    """
    Core browser automation engine using Playwright
    Handles stealth operations, proxy rotation, and human-like interactions
    """
    
    def __init__(self):
        self.config = get_config()
        self.proxy_manager = ProxyManager()
        self.sessions: Dict[str, BrowserSession] = {}
        self.playwright = None
        self.browser_types = ['chromium', 'firefox']
        
        # Human-like interaction settings
        self.typing_delay = (50, 150)  # ms between keystrokes
        self.click_delay = (100, 300)  # ms before click
        self.scroll_delay = (200, 500)  # ms between scrolls
        
        logger.info("Browser Engine initialized")
    
    async def start(self):
        """Initialize Playwright"""
        try:
            self.playwright = await async_playwright().start()
            logger.info("Playwright started successfully")
        except Exception as e:
            logger.error("Failed to start Playwright", error=str(e))
            raise
    
    async def stop(self):
        """Cleanup Playwright and all sessions"""
        try:
            # Close all active sessions
            for session_id in list(self.sessions.keys()):
                await self.close_session(session_id)
            
            if self.playwright:
                await self.playwright.stop()
                logger.info("Playwright stopped")
        except Exception as e:
            logger.error("Error stopping browser engine", error=str(e))
    
    async def create_session(self, platform: str, stealth_mode: bool = True) -> str:
        """
        Create a new browser session for a specific platform
        
        Args:
            platform: Platform name (linkedin, indeed, etc.)
            stealth_mode: Enable stealth features
            
        Returns:
            Session ID
        """
        try:
            session_id = f"{platform}_{int(time.time())}_{random.randint(1000, 9999)}"
            
            # Get proxy and user agent
            proxy_info, user_agent = await self.proxy_manager.get_proxy_session(platform)
            
            # Choose browser type
            browser_type = random.choice(self.browser_types)
            browser_launcher = getattr(self.playwright, browser_type)
            
            # Browser launch options
            launch_options = {
                'headless': not self.config.agents.debug_mode if hasattr(self.config.agents, 'debug_mode') else True,
                'args': self._get_browser_args(stealth_mode)
            }
            
            # Add proxy if available
            if proxy_info and proxy_info.get('server'):
                launch_options['proxy'] = proxy_info
            
            # Launch browser
            browser = await browser_launcher.launch(**launch_options)
            
            # Create context with stealth settings
            context_options = {
                'user_agent': user_agent.user_agent,
                'viewport': {'width': 1920, 'height': 1080},
                'locale': 'en-US',
                'timezone_id': 'America/New_York',
                'permissions': ['geolocation'],
                'geolocation': {'latitude': 37.7749, 'longitude': -122.4194}  # San Francisco
            }
            
            if stealth_mode:
                context_options.update(self._get_stealth_context_options())
            
            context = await browser.new_context(**context_options)
            
            # Add stealth scripts
            if stealth_mode:
                await self._inject_stealth_scripts(context)
            
            # Create page
            page = await context.new_page()
            
            # Set additional stealth properties
            if stealth_mode:
                await self._setup_stealth_page(page)
            
            # Store session
            session = BrowserSession(
                browser=browser,
                context=context,
                page=page,
                user_agent=user_agent.user_agent,
                proxy=proxy_info.get('server') if proxy_info else None,
                platform=platform,
                session_id=session_id,
                created_at=datetime.utcnow()
            )
            
            self.sessions[session_id] = session
            
            logger.info("Browser session created", 
                       session_id=session_id, 
                       platform=platform,
                       browser_type=browser_type,
                       proxy=bool(proxy_info))
            
            return session_id
            
        except Exception as e:
            logger.error("Failed to create browser session", 
                        platform=platform, error=str(e))
            raise
    
    async def close_session(self, session_id: str):
        """Close a browser session"""
        try:
            if session_id in self.sessions:
                session = self.sessions[session_id]
                await session.page.close()
                await session.context.close()
                await session.browser.close()
                del self.sessions[session_id]
                
                logger.info("Browser session closed", session_id=session_id)
        except Exception as e:
            logger.error("Error closing session", session_id=session_id, error=str(e))
    
    async def get_page(self, session_id: str) -> Page:
        """Get page from session"""
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")
        return self.sessions[session_id].page
    
    async def navigate_to(self, session_id: str, url: str, wait_for: str = 'networkidle') -> bool:
        """Navigate to URL with human-like behavior"""
        try:
            page = await self.get_page(session_id)
            
            # Add random delay before navigation
            await self.human_delay(500, 1500)
            
            # Navigate
            response = await page.goto(url, wait_until=wait_for, timeout=30000)
            
            if response and response.status < 400:
                logger.debug("Navigation successful", session_id=session_id, url=url)
                return True
            else:
                logger.warning("Navigation failed", session_id=session_id, url=url, status=response.status if response else None)
                return False
                
        except Exception as e:
            logger.error("Navigation error", session_id=session_id, url=url, error=str(e))
            return False
    
    async def human_type(self, session_id: str, selector: str, text: str, clear_first: bool = True):
        """Type text with human-like timing"""
        try:
            page = await self.get_page(session_id)
            element = await page.wait_for_selector(selector, timeout=10000)
            
            if clear_first:
                await element.clear()
                await self.human_delay(100, 300)
            
            # Type with random delays between characters
            for char in text:
                await element.type(char)
                delay = random.randint(*self.typing_delay)
                await asyncio.sleep(delay / 1000)
            
            logger.debug("Human typing completed", session_id=session_id, selector=selector)
            
        except Exception as e:
            logger.error("Human typing failed", session_id=session_id, selector=selector, error=str(e))
            raise
    
    async def human_click(self, session_id: str, selector: str, button: str = 'left'):
        """Click with human-like behavior"""
        try:
            page = await self.get_page(session_id)
            
            # Wait for element and add random delay
            element = await page.wait_for_selector(selector, timeout=10000)
            await self.human_delay(*self.click_delay)
            
            # Get element bounds for realistic click position
            box = await element.bounding_box()
            if box:
                # Click at random position within element
                x = box['x'] + random.uniform(0.2, 0.8) * box['width']
                y = box['y'] + random.uniform(0.2, 0.8) * box['height']
                await page.mouse.click(x, y, button=button)
            else:
                await element.click(button=button)
            
            logger.debug("Human click completed", session_id=session_id, selector=selector)
            
        except Exception as e:
            logger.error("Human click failed", session_id=session_id, selector=selector, error=str(e))
            raise
    
    async def human_scroll(self, session_id: str, direction: str = 'down', amount: int = 3):
        """Scroll with human-like behavior"""
        try:
            page = await self.get_page(session_id)
            
            for _ in range(amount):
                if direction == 'down':
                    await page.mouse.wheel(0, random.randint(200, 400))
                elif direction == 'up':
                    await page.mouse.wheel(0, random.randint(-400, -200))
                
                delay = random.randint(*self.scroll_delay)
                await asyncio.sleep(delay / 1000)
            
            logger.debug("Human scroll completed", session_id=session_id, direction=direction)
            
        except Exception as e:
            logger.error("Human scroll failed", session_id=session_id, error=str(e))
    
    async def human_delay(self, min_ms: int = 500, max_ms: int = 1500):
        """Add human-like random delay"""
        delay = random.randint(min_ms, max_ms) / 1000
        await asyncio.sleep(delay)
    
    async def take_screenshot(self, session_id: str, path: str = None) -> str:
        """Take screenshot of current page"""
        try:
            page = await self.get_page(session_id)
            
            if not path:
                timestamp = int(time.time())
                path = f"data/screenshots/{session_id}_{timestamp}.png"
            
            # Ensure directory exists
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            
            await page.screenshot(path=path, full_page=True)
            logger.debug("Screenshot taken", session_id=session_id, path=path)
            
            return path
            
        except Exception as e:
            logger.error("Screenshot failed", session_id=session_id, error=str(e))
            raise
    
    def _get_browser_args(self, stealth_mode: bool) -> List[str]:
        """Get browser launch arguments"""
        args = [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-accelerated-2d-canvas',
            '--no-first-run',
            '--no-zygote',
            '--disable-gpu'
        ]
        
        if stealth_mode:
            args.extend([
                '--disable-blink-features=AutomationControlled',
                '--disable-features=VizDisplayCompositor',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding'
            ])
        
        return args
    
    def _get_stealth_context_options(self) -> Dict[str, Any]:
        """Get stealth context options"""
        return {
            'java_script_enabled': True,
            'accept_downloads': True,
            'ignore_https_errors': True,
            'extra_http_headers': {
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            }
        }
    
    async def _inject_stealth_scripts(self, context: BrowserContext):
        """Inject stealth scripts into context"""
        stealth_script = """
        // Remove webdriver property
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined,
        });
        
        // Mock plugins
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5],
        });
        
        // Mock languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en'],
        });
        
        // Mock permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );
        """
        
        await context.add_init_script(stealth_script)
    
    async def _setup_stealth_page(self, page: Page):
        """Setup additional stealth properties on page"""
        # Override navigator.webdriver
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined,
            });
        """)
        
        # Set realistic screen properties
        await page.set_viewport_size({'width': 1920, 'height': 1080})


if __name__ == "__main__":
    # Example usage
    async def test_browser_engine():
        engine = BrowserEngine()
        await engine.start()
        
        try:
            session_id = await engine.create_session('linkedin', stealth_mode=True)
            success = await engine.navigate_to(session_id, 'https://linkedin.com')
            
            if success:
                await engine.take_screenshot(session_id)
                print("✅ Browser engine test successful")
            else:
                print("❌ Navigation failed")
                
        finally:
            await engine.stop()
    
    # asyncio.run(test_browser_engine())
    print("Browser Engine ready for use")
