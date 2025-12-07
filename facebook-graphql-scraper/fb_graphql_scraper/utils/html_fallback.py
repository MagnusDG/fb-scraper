# -*- coding: utf-8 -*-
"""
HTML Fallback Parser for Facebook Posts.

This module provides HTML parsing capabilities as a fallback when GraphQL
extraction fails. It uses CSS selectors and XPath to extract post data
from Facebook's rendered HTML.

Note: Facebook frequently changes their HTML structure and CSS classes.
All selectors are centralized in locator.py for easy maintenance.
"""

import re
import logging
from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup
from datetime import datetime

from fb_graphql_scraper.utils.locator import HtmlFallbackSelectors
from fb_graphql_scraper.schema import (
    Post, Author, Location, Attachment, Comment,
    ReactionBreakdown, AttachmentType
)

logger = logging.getLogger("fb_graphql_scraper.html_fallback")


class HtmlFallbackParser:
    """
    Parser for extracting post data from Facebook HTML when GraphQL fails.
    
    This parser is designed to be a fallback mechanism. It should only be
    used when GraphQL parsing fails or returns incomplete data.
    
    All CSS selectors and XPath expressions are defined in locator.py
    to centralize maintenance when Facebook changes their markup.
    """
    
    def __init__(self, selectors: Optional[HtmlFallbackSelectors] = None):
        """
        Initialize the HTML fallback parser.
        
        Args:
            selectors: Custom selectors instance. If None, uses defaults.
        """
        self.selectors = selectors or HtmlFallbackSelectors()
    
    def parse_post_from_html(self, html_content: str, post_url: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Parse a single Facebook post from HTML content.
        
        This is the main entry point for HTML fallback parsing.
        
        Args:
            html_content: Raw HTML string containing the post
            post_url: Optional URL of the post for ID extraction
            
        Returns:
            Dictionary with post data conforming to schema, or None if parsing fails
        """
        try:
            soup = BeautifulSoup(html_content, "html.parser")
            
            post_data = {
                "source": "html_fallback"
            }
            
            # Extract post ID
            post_id = self._extract_post_id(soup, post_url)
            if post_id:
                post_data["post_id"] = post_id
                post_data["post_url"] = f"https://www.facebook.com/{post_id}"
            elif post_url:
                post_data["post_url"] = post_url
            
            # Extract author
            author = self._extract_author(soup)
            if author:
                post_data["author"] = author
            
            # Extract text content
            text = self._extract_text_content(soup)
            if text:
                post_data["text"] = text
            
            # Extract timestamp
            timestamp_data = self._extract_timestamp(soup)
            if timestamp_data:
                post_data.update(timestamp_data)
            
            # Extract attachments (images, videos, links)
            attachments = self._extract_attachments(soup)
            if attachments:
                post_data["attachments"] = attachments
            
            # Extract location
            location = self._extract_location(soup)
            if location:
                post_data["location"] = location
            
            # Extract reactions
            reactions = self._extract_reactions(soup)
            if reactions:
                post_data.update(reactions)
            
            # Extract comments count
            comments_count = self._extract_comments_count(soup)
            if comments_count is not None:
                post_data["comments_count"] = comments_count
            
            # Extract shares count
            shares_count = self._extract_shares_count(soup)
            if shares_count is not None:
                post_data["shares_count"] = shares_count
            
            return post_data if post_data.get("post_id") or post_data.get("text") else None
            
        except Exception as e:
            logger.error(f"HTML parsing failed: {e}")
            return None
    
    def _extract_post_id(self, soup: BeautifulSoup, post_url: Optional[str] = None) -> Optional[str]:
        """Extract post ID from HTML or URL."""
        # Try to find in data attributes
        for attr in self.selectors.POST_ID_ATTRIBUTES:
            elements = soup.find_all(attrs={attr: True})
            for elem in elements:
                value = elem.get(attr)
                if value and re.match(r'^\d{10,}$', str(value)):
                    return str(value)
        
        # Try to extract from permalink links
        permalink_patterns = [
            r'/posts/(\d+)',
            r'/permalink/(\d+)',
            r'story_fbid=(\d+)',
            r'fbid=(\d+)',
        ]
        
        links = soup.find_all('a', href=True)
        for link in links:
            href = link['href']
            for pattern in permalink_patterns:
                match = re.search(pattern, href)
                if match:
                    return match.group(1)
        
        # Extract from URL if provided
        if post_url:
            from fb_graphql_scraper.utils.utils import extract_post_id_from_url
            return extract_post_id_from_url(post_url)
        
        return None
    
    def _extract_author(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        """Extract author information from HTML."""
        author = {}
        
        # Try author name selectors
        for selector in self.selectors.POST_AUTHOR_SELECTORS:
            element = soup.select_one(selector)
            if element:
                # Get name from text or specific child
                name = element.get_text(strip=True)
                if name:
                    author["name"] = name
                
                # Try to get profile URL
                link = element.find('a', href=True) if element.name != 'a' else element
                if link:
                    href = link.get('href', '')
                    if href and '/profile.php' in href or '/' in href:
                        author["profile_url"] = href if href.startswith('http') else f"https://www.facebook.com{href}"
                        
                        # Try to extract ID from URL
                        id_match = re.search(r'id=(\d+)', href) or re.search(r'/(\d+)/?$', href)
                        if id_match:
                            author["id"] = id_match.group(1)
                break
        
        # Try h2 with "Post by..." pattern (common in embedded posts)
        if not author.get("name"):
            h2_elements = soup.find_all('h2')
            for h2 in h2_elements:
                text = h2.get_text(strip=True)
                # Match patterns like "Bài viết của X", "Post by X"
                patterns = [
                    r'Bài viết của (.+)',
                    r'Post by (.+)',
                    r'Posted by (.+)',
                ]
                for pattern in patterns:
                    match = re.search(pattern, text)
                    if match:
                        author["name"] = match.group(1)
                        break
        
        return author if author.get("name") else None
    
    def _extract_text_content(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract post text content from HTML."""
        # Try content selectors
        for selector in self.selectors.POST_CONTENT_SELECTORS:
            element = soup.select_one(selector)
            if element:
                # Remove "See more" buttons and their text
                for see_more in element.find_all(class_=re.compile(r'see.*more', re.I)):
                    see_more.decompose()
                
                text = element.get_text(separator='\n', strip=True)
                if text and len(text) > 5:  # Minimum viable content
                    return text
        
        # Fallback: look for data-ad-preview attribute
        preview = soup.find(attrs={"data-ad-preview": True})
        if preview:
            text = preview.get_text(separator='\n', strip=True)
            if text:
                return text
        
        return None
    
    def _extract_timestamp(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        """Extract post timestamp from HTML."""
        result = {}
        
        # Try timestamp selectors
        for selector in self.selectors.POST_TIMESTAMP_SELECTORS:
            element = soup.select_one(selector)
            if element:
                # Try data-utime attribute (Unix timestamp)
                utime = element.get('data-utime')
                if utime:
                    try:
                        timestamp = int(utime)
                        result["timestamp"] = timestamp
                        result["created_at"] = datetime.fromtimestamp(timestamp).isoformat()
                        result["published_date"] = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d')
                        return result
                    except:
                        pass
                
                # Try to parse text timestamp
                time_text = element.get_text(strip=True)
                timestamp = self._parse_relative_time(time_text)
                if timestamp:
                    result["timestamp"] = timestamp
                    result["created_at"] = datetime.fromtimestamp(timestamp).isoformat()
                    result["published_date"] = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d')
                    return result
        
        # Try abbr elements with timestamps
        abbr_elements = soup.find_all('abbr')
        for abbr in abbr_elements:
            utime = abbr.get('data-utime')
            if utime:
                try:
                    timestamp = int(utime)
                    result["timestamp"] = timestamp
                    result["created_at"] = datetime.fromtimestamp(timestamp).isoformat()
                    result["published_date"] = datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d')
                    return result
                except:
                    pass
        
        return result if result else None
    
    def _parse_relative_time(self, time_text: str) -> Optional[int]:
        """Parse relative time strings like '2h', '3d', 'Yesterday'."""
        import time
        now = int(time.time())
        
        patterns = [
            (r'(\d+)\s*m(?:in)?(?:ute)?s?\s*(?:ago)?', lambda m: now - int(m.group(1)) * 60),
            (r'(\d+)\s*h(?:our)?s?\s*(?:ago)?', lambda m: now - int(m.group(1)) * 3600),
            (r'(\d+)\s*d(?:ay)?s?\s*(?:ago)?', lambda m: now - int(m.group(1)) * 86400),
            (r'(\d+)\s*w(?:eek)?s?\s*(?:ago)?', lambda m: now - int(m.group(1)) * 604800),
            (r'yesterday', lambda m: now - 86400),
            (r'just now', lambda m: now),
        ]
        
        time_text = time_text.lower()
        for pattern, calculator in patterns:
            match = re.search(pattern, time_text)
            if match:
                return calculator(match)
        
        return None
    
    def _extract_attachments(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract attachments (images, videos, links) from HTML."""
        attachments = []
        
        # Extract images
        for selector in self.selectors.POST_IMAGE_SELECTORS:
            images = soup.select(selector)
            for img in images:
                src = img.get('src') or img.get('data-src')
                if src and 'scontent' in src:  # Facebook CDN images
                    attachment = {
                        "type": "image",
                        "url": src,
                    }
                    # Get alt text
                    alt = img.get('alt')
                    if alt:
                        attachment["preview_text"] = alt
                    
                    # Get dimensions
                    width = img.get('width')
                    height = img.get('height')
                    if width:
                        attachment["width"] = int(width)
                    if height:
                        attachment["height"] = int(height)
                    
                    attachments.append(attachment)
        
        # Extract videos
        for selector in self.selectors.POST_VIDEO_SELECTORS:
            videos = soup.select(selector)
            for video in videos:
                src = video.get('src') or video.get('data-src')
                if src:
                    attachment = {
                        "type": "video",
                        "url": src,
                    }
                    
                    # Get poster/thumbnail
                    poster = video.get('poster')
                    if poster:
                        attachment["preview_url"] = poster
                    
                    attachments.append(attachment)
        
        # Extract links
        for selector in self.selectors.POST_LINK_SELECTORS:
            links = soup.select(selector)
            for link in links:
                href = link.get('href')
                if href and 'l.facebook.com' in href:  # External link redirector
                    # Extract actual URL from redirect
                    actual_url = re.search(r'u=([^&]+)', href)
                    if actual_url:
                        from urllib.parse import unquote
                        href = unquote(actual_url.group(1))
                
                if href and not href.startswith('/'):
                    attachment = {
                        "type": "link",
                        "url": href,
                    }
                    
                    # Get link title
                    title = link.get_text(strip=True)
                    if title:
                        attachment["title"] = title
                    
                    attachments.append(attachment)
        
        # Deduplicate by URL
        seen = set()
        unique = []
        for att in attachments:
            url = att.get("url")
            if url and url not in seen:
                seen.add(url)
                unique.append(att)
        
        return unique
    
    def _extract_location(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        """Extract location/check-in information from HTML."""
        for selector in self.selectors.POST_LOCATION_SELECTORS:
            element = soup.select_one(selector)
            if element:
                name = element.get_text(strip=True)
                if name:
                    location = {"name": name}
                    
                    # Try to get place link
                    link = element.find('a', href=True) if element.name != 'a' else element
                    if link:
                        href = link.get('href', '')
                        # Extract place ID from URL
                        place_match = re.search(r'/(\d+)/?$', href)
                        if place_match:
                            location["id"] = place_match.group(1)
                    
                    return location
        
        # Look for "at Location" pattern in text
        location_patterns = [
            r'(?:at|tại|ở)\s+([^—–-]+?)(?:\s+·|\s*$)',
            r'— at (.+?)(?:\.|$)',
        ]
        
        text = soup.get_text()
        for pattern in location_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return {"name": match.group(1).strip()}
        
        return None
    
    def _extract_reactions(self, soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
        """Extract reaction counts from HTML."""
        result = {}
        
        # Try to find total reaction count
        for selector in self.selectors.POST_REACTIONS_SELECTORS:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                # Parse numbers like "1.2K", "3,456"
                count = self._parse_count(text)
                if count is not None:
                    result["reactions_total"] = count
                    break
        
        # Try to find reaction breakdown (if available)
        # This is harder in HTML as it often requires hovering
        
        return result if result else None
    
    def _extract_comments_count(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract comments count from HTML."""
        for selector in self.selectors.POST_COMMENTS_COUNT_SELECTORS:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                # Look for comment count patterns
                match = re.search(r'(\d[\d,\.KkMm]*)\s*(?:comment|bình luận|回覆)', text, re.I)
                if match:
                    return self._parse_count(match.group(1))
        
        return None
    
    def _extract_shares_count(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract shares count from HTML."""
        for selector in self.selectors.POST_SHARES_COUNT_SELECTORS:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                # Look for share count patterns
                match = re.search(r'(\d[\d,\.KkMm]*)\s*(?:share|chia sẻ|分享)', text, re.I)
                if match:
                    return self._parse_count(match.group(1))
        
        return None
    
    def _parse_count(self, text: str) -> Optional[int]:
        """Parse count strings like '1.2K', '3,456', '1M'."""
        if not text:
            return None
        
        text = text.strip().replace(',', '').replace(' ', '')
        
        multipliers = {
            'k': 1000,
            'm': 1000000,
            'b': 1000000000,
        }
        
        # Check for suffix
        suffix = text[-1].lower() if text else ''
        if suffix in multipliers:
            try:
                number = float(text[:-1])
                return int(number * multipliers[suffix])
            except:
                pass
        
        # Try direct parse
        try:
            return int(float(text))
        except:
            pass
        
        return None
    
    def parse_comments_from_html(self, html_content: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Parse comments from HTML content.
        
        Args:
            html_content: Raw HTML string containing comments
            limit: Maximum number of comments to extract
            
        Returns:
            List of comment dictionaries
        """
        comments = []
        
        try:
            soup = BeautifulSoup(html_content, "html.parser")
            
            for selector in self.selectors.COMMENT_CONTAINER_SELECTORS:
                comment_elements = soup.select(selector)
                
                for elem in comment_elements:
                    if limit and len(comments) >= limit:
                        break
                    
                    comment = self._extract_single_comment(elem)
                    if comment:
                        comments.append(comment)
        
        except Exception as e:
            logger.error(f"Comment HTML parsing failed: {e}")
        
        return comments
    
    def _extract_single_comment(self, element) -> Optional[Dict[str, Any]]:
        """Extract a single comment from its HTML element."""
        comment = {}
        
        # Extract author
        author_elem = element.select_one(self.selectors.COMMENT_AUTHOR_SELECTOR)
        if author_elem:
            comment["author"] = {
                "name": author_elem.get_text(strip=True)
            }
            link = author_elem.find('a', href=True) if author_elem.name != 'a' else author_elem
            if link:
                comment["author"]["profile_url"] = link.get('href')
        
        # Extract text
        text_elem = element.select_one(self.selectors.COMMENT_TEXT_SELECTOR)
        if text_elem:
            comment["text"] = text_elem.get_text(strip=True)
        
        # Extract timestamp
        time_elem = element.select_one(self.selectors.COMMENT_TIME_SELECTOR)
        if time_elem:
            utime = time_elem.get('data-utime')
            if utime:
                comment["timestamp"] = int(utime)
        
        return comment if comment.get("text") or comment.get("author") else None


def parse_post_html_fallback(html_content: str, post_url: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Convenience function to parse a post from HTML.
    
    Args:
        html_content: Raw HTML string
        post_url: Optional URL of the post
        
    Returns:
        Post data dictionary or None
    """
    parser = HtmlFallbackParser()
    return parser.parse_post_from_html(html_content, post_url)
