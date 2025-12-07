# -*- coding: utf-8 -*-
"""
Locators for Facebook Scraper.

This module centralizes all CSS selectors, XPath expressions, and class names
used throughout the scraper. When Facebook changes their markup, update only
this file to fix the entire scraper.

Note: Facebook frequently obfuscates class names. These selectors may need
regular updates.
"""

from selenium.webdriver.common.by import By
from typing import List


# ==============================================================================
# SELENIUM LOCATORS (for browser interaction)
# ==============================================================================

class PageXpath(object):
    """XPath expressions for Selenium WebDriver."""
    CLOSE_LOGIN_BUTTON = "/html/body/div[1]/div/div[1]/div/div[5]/div/div/div[1]/div/div[2]/div/div/div/div[1]/div/i"


class PageClass(object):
    """CSS class names for page elements."""
    DISPLAY_MORE = "x1i10hfl xjbqb8w x1ejq31n xd10rxx x1sy0etr x17r0tee x972fbf xcfux6l x1qhh985 xm0m39n x9f619 x1ypdohk xt0psk2 xe8uvvx xdj266r x11i5rnm xat24cr x1mh8g0r xexx8yu x4uap5 x18d9i69 xkhd6sd x16tdsg8 x1hl2dhg xggy1nq x1a2a7pz xt0b8zv xzsf02u x1s688f"
    CONTENTS = "x1yztbdb x1n2onr6 xh8yej3 x1ja2u2z"
    CAPTION = "x193iq5w xeuugli x13faqbe x1vvkbs x1xmvt09 x1lliihq x1s928wv xhkezso x1gmr53x x1cpjm7i x1fgarty x1943h6x xudqn12 x3x7a5m x6prxxf xvq8zen xo1l8bm xzsf02u x1yc453h"
    CAPTION2 = "xdj266r x11i5rnm xat24cr x1mh8g0r x1vvkbs x126k92a"
    POSTDATE = "x1i10hfl xjbqb8w x1ejq31n xd10rxx x1sy0etr x17r0tee x972fbf xcfux6l x1qhh985 xm0m39n x9f619 x1ypdohk xt0psk2 xe8uvvx xdj266r x11i5rnm xat24cr x1mh8g0r xexx8yu x4uap5 x18d9i69 xkhd6sd x16tdsg8 x1hl2dhg xggy1nq x1a2a7pz x1heor9g xt0b8zv xo1l8bm"
    POSTDATE = "x1i10hfl xjbqb8w x1ejq31n xd10rxx x1sy0etr x17r0tee x972fbf xcfux6l x1qhh985 xm0m39n x9f619 x1ypdohk xt0psk2 xe8uvvx xdj266r x11i5rnm xat24cr x1mh8g0r xexx8yu x4uap5 x18d9i69 xkhd6sd x16tdsg8 x1hl2dhg xggy1nq x1a2a7pz x1heor9g xt0b8zv xo1l8bm"
    LIKES = "x6s0dn4 x78zum5 x1iyjqo2 x6ikm8r x10wlt62"
    COMMENT_SHARE_PARENTS = "x9f619 x1n2onr6 x1ja2u2z x78zum5 x2lah0s x1qughib x1qjc9v5 xozqiw3 x1q0g3np xykv574 xbmpl8g x4cne27 xifccgj"
    COMMENT_SHARE_CHILD = "x193iq5w xeuugli x13faqbe x1vvkbs x1xmvt09 x1lliihq x1s928wv xhkezso x1gmr53x x1cpjm7i x1fgarty x1943h6x xudqn12 x3x7a5m x6prxxf xvq8zen xo1l8bm xi81zsa"


class SoupElement(object):
    """BeautifulSoup element identifiers."""
    pass


class PageText(object):
    """Text content for element identification."""
    DISPLAY_MORE = "查看更多"
    DISPLAY_MORE2 = "顯示更多"
    DISPLAY_MORE_EN = "See more"
    DISPLAY_MORE_VI = "Xem thêm"


class PageRoleValue(object):
    """ARIA role values for element identification."""
    DISPLAY_MORE = "button"


class PageLocators(object):
    """Selenium locator tuples for WebDriver find_element(s)."""
    CLOSELOGIN = (
        By.XPATH, "/html/body/div[2]/div/div[1]/div/div[5]/div/div/div[1]/div/div[2]/div/div/div/div[1]/div/i")
    DISPLAY_MORE = (
        By.XPATH, f"//div[@class='{PageClass.DISPLAY_MORE}' and @role='{PageRoleValue.DISPLAY_MORE}' and text()='{PageText.DISPLAY_MORE}']")

    LOGGINUSR1 = (
        "/html/body/div[1]/div[1]/div[1]/div/div/div/div[2]/div/div[1]/form/div[1]/div[1]/input"
    )
    LOGGINPWD1 = (
        "/html/body/div[1]/div[1]/div[1]/div/div/div/div[2]/div/div[1]/form/div[1]/div[2]/div/input"
    )
    
    LOGGINUSR2 = (
        "/html/body/div[1]/div/div[1]/div/div[5]/div/div/div[1]/div/div[2]/div/div/div/div[2]/form/div/div[3]/div/label/div/div/input")
    LOGGINPWD2 = (
        "/html/body/div[1]/div/div[1]/div/div[5]/div/div/div[1]/div/div[2]/div/div/div/div[2]/form/div/div[4]/div/label/div/div/input")

    # version.3: facebook login page
    LOGGINUSR3 = (By.NAME, "email")
    LOGGINPWD3 = (By.NAME, "pass")


# ==============================================================================
# HTML FALLBACK SELECTORS (for BeautifulSoup parsing)
# ==============================================================================

class HtmlFallbackSelectors:
    """
    CSS selectors for HTML fallback parsing.
    
    These selectors are used when GraphQL parsing fails and we need to
    extract data directly from rendered HTML.
    
    Note: Facebook uses obfuscated class names that change frequently.
    Update these selectors when scraping stops working.
    """
    
    def __init__(self):
        """Initialize with default selectors."""
        # Post ID extraction
        self.POST_ID_ATTRIBUTES: List[str] = [
            "data-ft",  # Legacy format
            "data-story-id",
            "data-post-id",
            "content_id",
        ]
        
        # Author/Profile selectors
        self.POST_AUTHOR_SELECTORS: List[str] = [
            # Modern Facebook
            'h2 a[href*="facebook.com"]',
            'h3 a[href*="facebook.com"]',
            '[data-hovercard] > a',
            'a[aria-label][href*="/"]',
            # Embedded posts
            'h2',
            '.userContent + div a',
            # Generic profile links
            'a[href*="/profile.php"]',
            'a[href*="facebook.com/"][role="link"]',
        ]
        
        # Post content/text selectors
        self.POST_CONTENT_SELECTORS: List[str] = [
            # Modern Facebook
            '[data-ad-preview="message"]',
            '[data-ad-comet-preview="message"]',
            'div[dir="auto"]',
            # Legacy
            '.userContent',
            '[data-testid="post_message"]',
            # Embedded posts
            '._5pbx',
            '.text_exposed_root',
            # Generic content areas
            'div[class*="text"]',
        ]
        
        # Timestamp selectors
        self.POST_TIMESTAMP_SELECTORS: List[str] = [
            'abbr[data-utime]',
            'a[href*="posts"] abbr',
            'a[href*="permalink"] abbr',
            'span[id*="jsc_c"] a',
            '[data-testid="story-subtitle"] a',
            'a[href*="?__cft__"]',
        ]
        
        # Image selectors
        self.POST_IMAGE_SELECTORS: List[str] = [
            'img[src*="scontent"]',
            'img[data-src*="scontent"]',
            '[data-testid="post_message"] + div img',
            '.scaledImageFitWidth',
            '.mtm img',
            # Photo viewer
            'img[class*="spotlight"]',
        ]
        
        # Video selectors
        self.POST_VIDEO_SELECTORS: List[str] = [
            'video[src]',
            'video[data-src]',
            '[data-video-id] video',
            '.html5-video-player video',
        ]
        
        # Link/share selectors
        self.POST_LINK_SELECTORS: List[str] = [
            'a[href*="l.facebook.com/l.php"]',  # External link redirector
            'a[rel="nofollow noopener"]',
            '[data-lynx-mode="async"] a',
            'a[target="_blank"]',
        ]
        
        # Location/checkin selectors
        self.POST_LOCATION_SELECTORS: List[str] = [
            'a[href*="/pages/"]',
            'a[href*="place"]',
            '[data-testid="story-subtitle"] a[href*="/"]',
            'a[aria-label*="location"]',
            'a[aria-label*="at"]',
            # Text patterns handled separately
        ]
        
        # Reaction count selectors
        self.POST_REACTIONS_SELECTORS: List[str] = [
            '[aria-label*="reaction"]',
            '[aria-label*="like"]',
            'span[class*="gpro0wi8"]',  # May change
            '[data-testid="UFI2ReactionsCount/root"]',
            'a[href*="ufi/reaction"]',
        ]
        
        # Comments count selectors
        self.POST_COMMENTS_COUNT_SELECTORS: List[str] = [
            '[href*="comment"]',
            'a[href*="#comments"]',
            'span:contains("comment")',
            '[aria-label*="comment"]',
        ]
        
        # Shares count selectors
        self.POST_SHARES_COUNT_SELECTORS: List[str] = [
            '[href*="shares"]',
            'a[href*="/shares"]',
            'span:contains("share")',
            '[aria-label*="share"]',
        ]
        
        # Comment container selectors
        self.COMMENT_CONTAINER_SELECTORS: List[str] = [
            '[data-testid="UFI2Comment/root_depth_0"]',
            '.UFIComment',
            '[aria-label*="Comment by"]',
            'li[class*="comment"]',
        ]
        
        # Individual comment element selectors
        self.COMMENT_AUTHOR_SELECTOR: str = 'a[data-hovercard]'
        self.COMMENT_TEXT_SELECTOR: str = 'span[dir="auto"]'
        self.COMMENT_TIME_SELECTOR: str = 'abbr[data-utime]'
        self.COMMENT_REACTIONS_SELECTOR: str = '[aria-label*="reaction"]'


# ==============================================================================
# GRAPHQL FIELD NAMES (for JSON navigation)
# ==============================================================================

class GraphqlFields:
    """
    Common field names in Facebook GraphQL responses.
    
    These constants help navigate the GraphQL JSON structure consistently.
    """
    
    # Post/Story fields
    NODE = "node"
    DATA = "data"
    STORY = "story"
    ATTACHED_STORY = "attached_story"
    FEEDBACK = "feedback"
    SUBSCRIPTION_TARGET_ID = "subscription_target_id"
    
    # Content fields
    MESSAGE = "message"
    TEXT = "text"
    CREATION_TIME = "creation_time"
    
    # Author fields
    OWNING_PROFILE = "owning_profile"
    ACTORS = "actors"
    AUTHOR = "author"
    
    # Attachment fields
    ATTACHMENTS = "attachments"
    MEDIA = "media"
    PHOTO = "photo"
    VIDEO = "video"
    SUBATTACHMENTS = "subattachments"
    
    # Location fields
    PLACE = "place"
    LOCATION = "location"
    CHECKIN = "checkin"
    
    # Engagement fields
    REACTION_COUNT = "reaction_count"
    TOP_REACTIONS = "top_reactions"
    COMMENT_RENDERING_INSTANCE = "comment_rendering_instance"
    COMMENTS = "comments"
    SHARE_COUNT = "share_count"
    VIDEO_VIEW_COUNT = "video_view_count"
    
    # Pagination fields
    EDGES = "edges"
    NODES = "nodes"
    PAGE_INFO = "page_info"
    END_CURSOR = "end_cursor"
    HAS_NEXT_PAGE = "has_next_page"
    
    # Type fields
    TYPENAME = "__typename"
