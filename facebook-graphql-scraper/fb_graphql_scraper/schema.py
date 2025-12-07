# -*- coding: utf-8 -*-
"""
Schema definitions for Facebook GraphQL Scraper.

This module defines the standard data structures used throughout the project.
All functions should return data conforming to these schemas, regardless of
whether the data comes from GraphQL or HTML fallback.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum


class AttachmentType(Enum):
    """Types of attachments that can be found in a Facebook post."""
    IMAGE = "image"
    VIDEO = "video"
    LINK = "link"
    SHARE = "share"
    ALBUM = "album"
    STICKER = "sticker"
    UNKNOWN = "unknown"


class DetailLevel(Enum):
    """Detail level for scraping."""
    SUMMARY = "summary"  # Basic metadata + text + reactions
    FULL = "full"        # Full details including comments


@dataclass
class Author:
    """Represents the author of a post or comment."""
    id: str
    name: str
    profile_url: Optional[str] = None
    typename: Optional[str] = None  # User, Page, Group, etc.
    short_name: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class Location:
    """Represents a location/place associated with a post."""
    name: str
    id: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class Attachment:
    """Represents an attachment (image, video, link, etc.) in a post."""
    type: str  # image, video, link, share, album
    url: Optional[str] = None
    preview_url: Optional[str] = None
    preview_text: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[int] = None  # for videos, in seconds
    
    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class ReactionBreakdown:
    """Breakdown of reactions on a post or comment."""
    total: int = 0
    like: int = 0
    love: int = 0
    care: int = 0
    haha: int = 0
    wow: int = 0
    sad: int = 0
    angry: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        result = {"total": self.total}
        if self.like > 0:
            result["like"] = self.like
        if self.love > 0:
            result["love"] = self.love
        if self.care > 0:
            result["care"] = self.care
        if self.haha > 0:
            result["haha"] = self.haha
        if self.wow > 0:
            result["wow"] = self.wow
        if self.sad > 0:
            result["sad"] = self.sad
        if self.angry > 0:
            result["angry"] = self.angry
        return result


@dataclass
class Comment:
    """Represents a comment on a post."""
    comment_id: str
    author: Author
    text: str
    created_at: Optional[datetime] = None
    timestamp: Optional[int] = None
    reactions: Optional[ReactionBreakdown] = None
    reply_count: int = 0
    parent_id: Optional[str] = None  # For nested comments
    replies: List['Comment'] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "comment_id": self.comment_id,
            "author": self.author.to_dict() if self.author else None,
            "text": self.text,
            "reply_count": self.reply_count
        }
        if self.created_at:
            result["created_at"] = self.created_at.isoformat()
        if self.timestamp:
            result["timestamp"] = self.timestamp
        if self.reactions:
            result["reactions"] = self.reactions.to_dict()
        if self.parent_id:
            result["parent_id"] = self.parent_id
        if self.replies:
            result["replies"] = [r.to_dict() for r in self.replies]
        return {k: v for k, v in result.items() if v is not None}


@dataclass
class Post:
    """
    Represents a Facebook post with all its metadata.
    
    This is the standard schema for post data. All scraping functions
    should return data conforming to this structure.
    """
    post_id: str
    post_url: str
    
    # Author info
    author: Optional[Author] = None
    
    # Timing
    created_at: Optional[datetime] = None
    timestamp: Optional[int] = None
    published_date: Optional[str] = None  # YYYY-MM-DD format
    
    # Location
    location: Optional[Location] = None
    
    # Content
    text: Optional[str] = None
    
    # Attachments (images, videos, links)
    attachments: List[Attachment] = field(default_factory=list)
    
    # Engagement metrics
    reactions_total: int = 0
    reactions_breakdown: Optional[ReactionBreakdown] = None
    comments_count: int = 0
    shares_count: int = 0
    video_view_count: Optional[int] = None
    
    # Comments (optional, based on detail_level)
    comments: List[Comment] = field(default_factory=list)
    
    # Original username/userid used to fetch
    username_or_userid: Optional[str] = None
    
    # Owning profile info from GraphQL
    owning_profile: Optional[Dict[str, Any]] = None
    
    # Raw data for debugging
    raw_graphql: Optional[Dict[str, Any]] = None
    
    def to_dict(self, include_raw: bool = False) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        result = {
            "post_id": self.post_id,
            "post_url": self.post_url,
        }
        
        if self.author:
            result["author"] = self.author.to_dict()
        
        if self.created_at:
            result["created_at"] = self.created_at.isoformat()
        if self.timestamp:
            result["timestamp"] = self.timestamp
        if self.published_date:
            result["published_date"] = self.published_date
            
        if self.location:
            result["location"] = self.location.to_dict()
            
        if self.text:
            result["text"] = self.text
            
        if self.attachments:
            result["attachments"] = [a.to_dict() for a in self.attachments]
            
        result["reactions_total"] = self.reactions_total
        if self.reactions_breakdown:
            result["reactions_breakdown"] = self.reactions_breakdown.to_dict()
        result["comments_count"] = self.comments_count
        result["shares_count"] = self.shares_count
        
        if self.video_view_count is not None:
            result["video_view_count"] = self.video_view_count
            
        if self.comments:
            result["comments"] = [c.to_dict() for c in self.comments]
            
        if self.username_or_userid:
            result["username_or_userid"] = self.username_or_userid
            
        if self.owning_profile:
            result["owning_profile"] = self.owning_profile
            
        if include_raw and self.raw_graphql:
            result["raw_graphql"] = self.raw_graphql
            
        return result


@dataclass
class Profile:
    """
    Represents a Facebook user/page profile.
    
    Contains basic profile information and optionally a list of posts.
    """
    user_id: str
    username: Optional[str] = None
    name: Optional[str] = None
    profile_url: Optional[str] = None
    profile_type: Optional[str] = None  # User, Page, Group
    
    # Profile details
    bio: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    phone: Optional[str] = None
    
    # Metrics
    followers_count: Optional[int] = None
    following_count: Optional[int] = None
    friends_count: Optional[int] = None
    
    # Raw text (backward compatible with original get_profile_feed)
    profile_raw_text: List[str] = field(default_factory=list)
    
    # Posts from this profile
    posts: List[Post] = field(default_factory=list)
    
    def to_dict(self, include_posts: bool = True) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        result = {
            "user_id": self.user_id,
        }
        
        if self.username:
            result["username"] = self.username
        if self.name:
            result["name"] = self.name
        if self.profile_url:
            result["profile_url"] = self.profile_url
        if self.profile_type:
            result["profile_type"] = self.profile_type
            
        if self.bio:
            result["bio"] = self.bio
        if self.email:
            result["email"] = self.email
        if self.website:
            result["website"] = self.website
        if self.phone:
            result["phone"] = self.phone
            
        if self.followers_count is not None:
            result["followers_count"] = self.followers_count
        if self.following_count is not None:
            result["following_count"] = self.following_count
        if self.friends_count is not None:
            result["friends_count"] = self.friends_count
            
        if self.profile_raw_text:
            result["profile_raw_text"] = self.profile_raw_text
            
        if include_posts and self.posts:
            result["posts"] = [p.to_dict() for p in self.posts]
            
        return result


@dataclass 
class ScrapeResult:
    """
    Standard result wrapper for all scraping operations.
    
    Provides a consistent return format with success status,
    data, and any error information.
    """
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    source: str = "graphql"  # graphql or html_fallback
    
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "success": self.success,
            "source": self.source,
        }
        if self.data:
            if hasattr(self.data, 'to_dict'):
                result["data"] = self.data.to_dict()
            else:
                result["data"] = self.data
        if self.error:
            result["error"] = self.error
        return result


# Mapping between localized reaction names and standard names
REACTION_NAME_MAP = {
    # English
    "like": "like",
    "love": "love", 
    "care": "care",
    "haha": "haha",
    "wow": "wow",
    "sad": "sad",
    "angry": "angry",
    # Traditional Chinese (Taiwan)
    "讚": "like",
    "大心": "love",
    "加油": "care",
    "哈": "haha", 
    "哇": "wow",
    "嗚": "sad",
    "怒": "angry",
    # Simplified Chinese
    "赞": "like",
    "强": "love",
    # Vietnamese
    "thích": "like",
    "yêu thích": "love",
    "thương thương": "care",
    "haha": "haha",
    "wow": "wow",
    "buồn": "sad",
    "phẫn nộ": "angry",
}


def normalize_reaction_name(localized_name: str) -> str:
    """Convert localized reaction name to standard English name."""
    return REACTION_NAME_MAP.get(localized_name.lower(), localized_name.lower())
