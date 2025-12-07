# -*- coding: utf-8 -*-
"""
Configuration module for Facebook GraphQL Scraper.

This module provides configuration options for controlling scraper behavior,
including rate limiting, content depth, fallback options, and debugging.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
import os
import json
import logging


@dataclass
class ScraperConfig:
    """
    Configuration settings for Facebook GraphQL Scraper.
    
    These settings control various aspects of scraper behavior including
    rate limiting, content depth, fallback options, and debugging.
    
    Attributes:
        max_posts_per_profile: Maximum number of posts to fetch per profile.
            None means no limit. Default: None
        
        comments_limit_per_post: Maximum number of comments to fetch per post.
            None means fetch all available. Default: 10
            
        sleep_between_requests: Seconds to wait between requests to avoid
            rate limiting. Default: 0.5
            
        use_html_fallback: Whether to fall back to HTML parsing when GraphQL
            fails. Default: True
            
        log_raw_graphql: Whether to save raw GraphQL JSON responses for
            debugging and reverse engineering. Default: False
            
        raw_graphql_dir: Directory to save raw GraphQL JSON files.
            Default: "./graphql_dumps"
            
        timeout: Request timeout in seconds. Default: 30
        
        retry_count: Number of times to retry failed requests. Default: 3
        
        retry_delay: Seconds to wait between retries. Default: 1.0
        
        proxy: Proxy configuration for requests.
            Format: {"http": "...", "https": "..."} or None
            
        user_agent: Custom user agent string. None uses default.
        
        locale: Facebook locale for content. Default: "en_US"
        
        fetch_reactions_breakdown: Whether to fetch detailed reaction breakdown.
            Default: True
            
        fetch_attachments: Whether to extract attachment info (images, videos, links).
            Default: True
            
        fetch_location: Whether to extract location/checkin info.
            Default: True
            
        fetch_comments: Whether to fetch comments.
            Default: False (for performance)
            
        log_level: Logging level. Default: "INFO"
    """
    
    # Content limits
    max_posts_per_profile: Optional[int] = None
    comments_limit_per_post: Optional[int] = 10
    
    # Rate limiting
    sleep_between_requests: float = 0.5
    timeout: int = 30
    retry_count: int = 3
    retry_delay: float = 1.0
    
    # Fallback options
    use_html_fallback: bool = True
    
    # Debugging
    log_raw_graphql: bool = False
    raw_graphql_dir: str = "./graphql_dumps"
    log_level: str = "INFO"
    
    # Network
    proxy: Optional[Dict[str, str]] = None
    user_agent: Optional[str] = None
    
    # Localization
    locale: str = "en_US"
    
    # Feature flags for data extraction
    fetch_reactions_breakdown: bool = True
    fetch_attachments: bool = True
    fetch_location: bool = True
    fetch_comments: bool = False
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        self._setup_logging()
        self._ensure_dirs()
        
    def _setup_logging(self):
        """Configure logging based on settings."""
        level = getattr(logging, self.log_level.upper(), logging.INFO)
        logging.basicConfig(
            level=level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger("fb_graphql_scraper")
        self.logger.setLevel(level)
        
    def _ensure_dirs(self):
        """Create necessary directories."""
        if self.log_raw_graphql and self.raw_graphql_dir:
            os.makedirs(self.raw_graphql_dir, exist_ok=True)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            "max_posts_per_profile": self.max_posts_per_profile,
            "comments_limit_per_post": self.comments_limit_per_post,
            "sleep_between_requests": self.sleep_between_requests,
            "timeout": self.timeout,
            "retry_count": self.retry_count,
            "retry_delay": self.retry_delay,
            "use_html_fallback": self.use_html_fallback,
            "log_raw_graphql": self.log_raw_graphql,
            "raw_graphql_dir": self.raw_graphql_dir,
            "log_level": self.log_level,
            "proxy": self.proxy,
            "user_agent": self.user_agent,
            "locale": self.locale,
            "fetch_reactions_breakdown": self.fetch_reactions_breakdown,
            "fetch_attachments": self.fetch_attachments,
            "fetch_location": self.fetch_location,
            "fetch_comments": self.fetch_comments,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ScraperConfig':
        """Create configuration from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
    
    @classmethod
    def from_json_file(cls, filepath: str) -> 'ScraperConfig':
        """Load configuration from JSON file."""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cls.from_dict(data)
    
    def save_to_json(self, filepath: str):
        """Save configuration to JSON file."""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
    
    @classmethod
    def from_env(cls) -> 'ScraperConfig':
        """Create configuration from environment variables."""
        config_data = {}
        
        env_mapping = {
            "FB_SCRAPER_MAX_POSTS": ("max_posts_per_profile", int),
            "FB_SCRAPER_COMMENTS_LIMIT": ("comments_limit_per_post", int),
            "FB_SCRAPER_SLEEP": ("sleep_between_requests", float),
            "FB_SCRAPER_TIMEOUT": ("timeout", int),
            "FB_SCRAPER_RETRY_COUNT": ("retry_count", int),
            "FB_SCRAPER_RETRY_DELAY": ("retry_delay", float),
            "FB_SCRAPER_USE_HTML_FALLBACK": ("use_html_fallback", lambda x: x.lower() == 'true'),
            "FB_SCRAPER_LOG_RAW": ("log_raw_graphql", lambda x: x.lower() == 'true'),
            "FB_SCRAPER_RAW_DIR": ("raw_graphql_dir", str),
            "FB_SCRAPER_LOG_LEVEL": ("log_level", str),
            "FB_SCRAPER_HTTP_PROXY": ("proxy", lambda x: {"http": x, "https": x}),
            "FB_SCRAPER_USER_AGENT": ("user_agent", str),
            "FB_SCRAPER_LOCALE": ("locale", str),
            "FB_SCRAPER_FETCH_REACTIONS": ("fetch_reactions_breakdown", lambda x: x.lower() == 'true'),
            "FB_SCRAPER_FETCH_ATTACHMENTS": ("fetch_attachments", lambda x: x.lower() == 'true'),
            "FB_SCRAPER_FETCH_LOCATION": ("fetch_location", lambda x: x.lower() == 'true'),
            "FB_SCRAPER_FETCH_COMMENTS": ("fetch_comments", lambda x: x.lower() == 'true'),
        }
        
        for env_var, (config_key, converter) in env_mapping.items():
            value = os.environ.get(env_var)
            if value is not None:
                try:
                    config_data[config_key] = converter(value)
                except (ValueError, TypeError):
                    pass
                    
        return cls.from_dict(config_data)


# Default configuration instance
DEFAULT_CONFIG = ScraperConfig()


def get_default_config() -> ScraperConfig:
    """Get the default configuration instance."""
    return DEFAULT_CONFIG


def create_config(**kwargs) -> ScraperConfig:
    """
    Create a new configuration with custom settings.
    
    Args:
        **kwargs: Configuration options to override defaults.
        
    Returns:
        ScraperConfig: New configuration instance.
        
    Example:
        >>> config = create_config(
        ...     max_posts_per_profile=100,
        ...     fetch_comments=True,
        ...     comments_limit_per_post=50
        ... )
    """
    return ScraperConfig(**kwargs)
