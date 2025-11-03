"""
🌐 AutoApplier-X Proxy Routing Infrastructure
BrightData integration and fingerprinting evasion for stealth operations
"""

import random
import asyncio
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import aiohttp
import structlog
from .security_vault import SecurityVault

logger = structlog.get_logger(__name__)


class ProxyType(Enum):
    """Proxy type enumeration"""
    RESIDENTIAL = "residential"
    DATACENTER = "datacenter"
    MOBILE = "mobile"
    STATIC = "static"


@dataclass
class ProxyConfig:
    """Proxy configuration"""
    host: str
    port: int
    username: str
    password: str
    proxy_type: ProxyType
    country: Optional[str] = None
    city: Optional[str] = None
    session_id: Optional[str] = None
    max_requests: int = 100
    current_requests: int = 0


@dataclass
class UserAgentProfile:
    """User agent profile for fingerprinting evasion"""
    user_agent: str
    viewport_width: int
    viewport_height: int
    platform: str
    browser: str
    version: str
    languages: List[str]
    timezone: str


class ProxyManager:
    """
    Manages proxy rotation and fingerprinting evasion
    Integrates with BrightData and other proxy services
    """

    def __init__(self):
        self.vault = SecurityVault()
        self.proxy_pools: Dict[str, List[ProxyConfig]] = {}
        self.user_agent_profiles: List[UserAgentProfile] = []
        self.session_mapping: Dict[str, ProxyConfig] = {}
        self.blacklisted_proxies: set = set()

        # Initialize proxy pools and user agents
        self._init_proxy_pools()
        self._init_user_agent_profiles()

        logger.info("Proxy manager initialized")

    def _init_proxy_pools(self):
        """Initialize proxy pools from vault"""
        # BrightData configuration
        brightdata_config = self.vault.get_credential('brightdata', 'proxy_config')
        if brightdata_config:
            self._setup_brightdata_proxies(brightdata_config)

        # Add other proxy services here
        logger.info("Proxy pools initialized", pool_count=len(self.proxy_pools))

    def _setup_brightdata_proxies(self, config: Dict[str, Any]):
        """Setup BrightData proxy configurations"""
        brightdata_proxies = []

        # Residential proxies
        for i in range(config.get('residential_count', 10)):
            proxy = ProxyConfig(
                host=config['residential_host'],
                port=config['residential_port'],
                username=f"{config['username']}-session-{random.randint(1000, 9999)}",
                password=config['password'],
                proxy_type=ProxyType.RESIDENTIAL,
                country=random.choice(['US', 'UK', 'CA', 'AU', 'DE']),
                max_requests=random.randint(50, 150)
            )
            brightdata_proxies.append(proxy)

        # Datacenter proxies
        for i in range(config.get('datacenter_count', 5)):
            proxy = ProxyConfig(
                host=config['datacenter_host'],
                port=config['datacenter_port'],
                username=config['username'],
                password=config['password'],
                proxy_type=ProxyType.DATACENTER,
                max_requests=random.randint(200, 500)
            )
            brightdata_proxies.append(proxy)

        self.proxy_pools['brightdata'] = brightdata_proxies
        logger.info("BrightData proxies configured", count=len(brightdata_proxies))

    def _init_user_agent_profiles(self):
        """Initialize realistic user agent profiles"""
        profiles = [
            UserAgentProfile(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport_width=1920, viewport_height=1080,
                platform="Win32", browser="Chrome", version="120.0.0.0",
                languages=["en-US", "en"], timezone="America/New_York"
            ),
            UserAgentProfile(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport_width=1440, viewport_height=900,
                platform="MacIntel", browser="Chrome", version="120.0.0.0",
                languages=["en-US", "en"], timezone="America/Los_Angeles"
            ),
            UserAgentProfile(
                user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport_width=1366, viewport_height=768,
                platform="Linux x86_64", browser="Chrome", version="120.0.0.0",
                languages=["en-US", "en"], timezone="America/Chicago"
            ),
            UserAgentProfile(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
                viewport_width=1920, viewport_height=1080,
                platform="Win32", browser="Firefox", version="121.0",
                languages=["en-US", "en"], timezone="America/New_York"
            ),
            UserAgentProfile(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
                viewport_width=1440, viewport_height=900,
                platform="MacIntel", browser="Firefox", version="121.0",
                languages=["en-US", "en"], timezone="America/Los_Angeles"
            )
        ]

        self.user_agent_profiles = profiles
        logger.info("User agent profiles initialized", count=len(profiles))

    async def get_proxy_session(self, platform: str = None, country: str = None,
                               session_id: str = None) -> tuple[ProxyConfig, UserAgentProfile]:
        """
        Get a proxy and user agent profile for a session

        Args:
            platform: Target platform (e.g., 'linkedin', 'indeed')
            country: Preferred country for proxy
            session_id: Specific session ID for consistency

        Returns:
            Tuple of (ProxyConfig, UserAgentProfile)
        """
        # Reuse existing session if provided
        if session_id and session_id in self.session_mapping:
            proxy = self.session_mapping[session_id]
            if proxy.current_requests < proxy.max_requests:
                user_agent = random.choice(self.user_agent_profiles)
                return proxy, user_agent

        # Get available proxies
        available_proxies = []
        for pool_name, proxies in self.proxy_pools.items():
            for proxy in proxies:
                if (proxy.current_requests < proxy.max_requests and
                    f"{proxy.host}:{proxy.port}" not in self.blacklisted_proxies):

                    # Filter by country if specified
                    if country and proxy.country and proxy.country.lower() != country.lower():
                        continue

                    available_proxies.append(proxy)

        if not available_proxies:
            logger.warning("No available proxies found")
            # Return a direct connection with random user agent
            return None, random.choice(self.user_agent_profiles)

        # Select proxy based on platform requirements
        if platform in ['linkedin', 'glassdoor']:
            # Use residential proxies for sensitive platforms
            residential_proxies = [p for p in available_proxies if p.proxy_type == ProxyType.RESIDENTIAL]
            selected_proxy = random.choice(residential_proxies) if residential_proxies else random.choice(available_proxies)
        else:
            # Use any available proxy for other platforms
            selected_proxy = random.choice(available_proxies)

        # Select matching user agent profile
        user_agent = random.choice(self.user_agent_profiles)

        # Update session mapping
        if session_id:
            self.session_mapping[session_id] = selected_proxy

        # Increment request counter
        selected_proxy.current_requests += 1

        logger.debug("Proxy session allocated",
                    proxy_host=selected_proxy.host,
                    proxy_type=selected_proxy.proxy_type.value,
                    user_agent=user_agent.browser)

        return selected_proxy, user_agent

    async def release_proxy_session(self, session_id: str):
        """Release a proxy session"""
        if session_id in self.session_mapping:
            proxy = self.session_mapping[session_id]
            proxy.current_requests = max(0, proxy.current_requests - 1)
            del self.session_mapping[session_id]
            logger.debug("Proxy session released", session_id=session_id)

    async def blacklist_proxy(self, proxy: ProxyConfig, reason: str = ""):
        """Blacklist a problematic proxy"""
        proxy_key = f"{proxy.host}:{proxy.port}"
        self.blacklisted_proxies.add(proxy_key)
        logger.warning("Proxy blacklisted", proxy=proxy_key, reason=reason)

    async def get_aiohttp_connector(self, proxy: ProxyConfig = None) -> aiohttp.TCPConnector:
        """Get aiohttp connector with proxy configuration"""
        if proxy:
            connector = aiohttp.TCPConnector(
                limit=100,
                limit_per_host=10,
                ttl_dns_cache=300,
                use_dns_cache=True,
            )
            return connector
        else:
            return aiohttp.TCPConnector(
                limit=100,
                limit_per_host=10,
                ttl_dns_cache=300,
                use_dns_cache=True,
            )

    def get_proxy_url(self, proxy: ProxyConfig) -> str:
        """Get proxy URL for requests"""
        if proxy:
            return f"http://{proxy.username}:{proxy.password}@{proxy.host}:{proxy.port}"
        return None

    def get_headers(self, user_agent: UserAgentProfile, platform: str = None) -> Dict[str, str]:
        """Get HTTP headers for requests"""
        headers = {
            'User-Agent': user_agent.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': ','.join(user_agent.languages),
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        }

        # Platform-specific headers
        if platform == 'linkedin':
            headers.update({
                'Sec-Fetch-User': '?1',
                'sec-ch-ua': f'"{user_agent.browser}";v="{user_agent.version.split(".")[0]}", "Chromium";v="{user_agent.version.split(".")[0]}", "Not_A Brand";v="8"',
                'sec-ch-ua-mobile': '?0',
                'sec-ch-ua-platform': f'"{user_agent.platform}"'
            })

        return headers

    async def test_proxy(self, proxy: ProxyConfig) -> bool:
        """Test if a proxy is working"""
        try:
            proxy_url = self.get_proxy_url(proxy)
            timeout = aiohttp.ClientTimeout(total=10)

            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(
                    'http://httpbin.org/ip',
                    proxy=proxy_url
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.debug("Proxy test successful",
                                   proxy=f"{proxy.host}:{proxy.port}",
                                   ip=data.get('origin'))
                        return True
                    else:
                        logger.warning("Proxy test failed",
                                     proxy=f"{proxy.host}:{proxy.port}",
                                     status=response.status)
                        return False
        except Exception as e:
            logger.error("Proxy test error",
                        proxy=f"{proxy.host}:{proxy.port}",
                        error=str(e))
            return False

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on proxy pools"""
        total_proxies = sum(len(pool) for pool in self.proxy_pools.values())
        available_proxies = 0
        blacklisted_count = len(self.blacklisted_proxies)

        for pool in self.proxy_pools.values():
            for proxy in pool:
                if (proxy.current_requests < proxy.max_requests and
                    f"{proxy.host}:{proxy.port}" not in self.blacklisted_proxies):
                    available_proxies += 1

        return {
            "total_proxies": total_proxies,
            "available_proxies": available_proxies,
            "blacklisted_proxies": blacklisted_count,
            "active_sessions": len(self.session_mapping),
            "pool_names": list(self.proxy_pools.keys()),
            "user_agent_profiles": len(self.user_agent_profiles)
        }


# Convenience functions
async def get_stealth_session(platform: str = None, country: str = None) -> tuple[Optional[ProxyConfig], UserAgentProfile]:
    """Get a stealth proxy session for web scraping"""
    manager = ProxyManager()
    return await manager.get_proxy_session(platform=platform, country=country)


async def create_stealth_client_session(platform: str = None, country: str = None) -> aiohttp.ClientSession:
    """Create an aiohttp client session with stealth configuration"""
    manager = ProxyManager()
    proxy, user_agent = await manager.get_proxy_session(platform=platform, country=country)

    headers = manager.get_headers(user_agent, platform)
    connector = await manager.get_aiohttp_connector(proxy)

    # Configure session with proxy if available
    session_kwargs = {
        'headers': headers,
        'connector': connector,
        'timeout': aiohttp.ClientTimeout(total=30)
    }

    if proxy:
        session_kwargs['proxy'] = manager.get_proxy_url(proxy)

    return aiohttp.ClientSession(**session_kwargs)


if __name__ == "__main__":
    # Example usage
    async def test_proxy_manager():
        manager = ProxyManager()

        # Get a proxy session for LinkedIn
        proxy, user_agent = await manager.get_proxy_session(platform='linkedin', country='US')
        print(f"Proxy: {proxy.host if proxy else 'Direct'}")
        print(f"User Agent: {user_agent.user_agent}")

        # Test stealth client session
        async with await create_stealth_client_session('linkedin') as session:
            async with session.get('http://httpbin.org/headers') as response:
                data = await response.json()
                print(f"Headers: {data}")

    asyncio.run(test_proxy_manager())