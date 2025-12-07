# -*- coding: utf-8 -*-
import concurrent.futures as futures
import requests
import re
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import pytz
import time
import json
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger("fb_graphql_scraper")


# ==============================================================================
# GRAPHQL DATA EXTRACTION HELPERS
# ==============================================================================

def find_attachments(data: Any, visited: Optional[set] = None) -> List[Dict[str, Any]]:
    """
    Extract attachments (images, videos, links, shares) from GraphQL JSON data.
    
    This function recursively searches through the GraphQL response to find
    all media attachments associated with a post.
    
    Args:
        data: The GraphQL JSON data (typically a node or story object)
        visited: Set of visited object IDs to prevent infinite recursion
        
    Returns:
        List of attachment dictionaries with structure:
        {
            "type": "image" | "video" | "link" | "share" | "album",
            "url": str,
            "preview_url": str (optional),
            "preview_text": str (optional),
            "title": str (optional),
            "description": str (optional),
            "width": int (optional),
            "height": int (optional),
            "duration": int (optional, for videos)
        }
    """
    if visited is None:
        visited = set()
    
    attachments = []
    
    if isinstance(data, dict):
        # Check for circular reference
        obj_id = id(data)
        if obj_id in visited:
            return attachments
        visited.add(obj_id)
        
        typename = data.get("__typename", "")
        
        # Handle Photo attachments
        if typename == "Photo" or "photo" in typename.lower():
            attachment = _extract_photo_attachment(data)
            if attachment:
                attachments.append(attachment)
                
        # Handle Video attachments
        elif typename == "Video" or "video" in typename.lower():
            attachment = _extract_video_attachment(data)
            if attachment:
                attachments.append(attachment)
                
        # Handle ExternalUrl / Link attachments
        elif typename in ["ExternalUrl", "Story", "Share"] or "link" in typename.lower():
            attachment = _extract_link_attachment(data)
            if attachment:
                attachments.append(attachment)
                
        # Handle Album/Slideshow
        elif typename in ["Album", "PhotoSet", "MediaSet"]:
            attachment = _extract_album_attachment(data)
            if attachment:
                attachments.append(attachment)
        
        # Search in known attachment containers
        attachment_keys = [
            "attachments", "media", "photo", "video", 
            "subattachments", "all_subattachments",
            "comet_sections", "story", "attached_story",
            "media_set", "photo_set"
        ]
        
        for key in attachment_keys:
            if key in data:
                sub_attachments = find_attachments(data[key], visited)
                attachments.extend(sub_attachments)
        
        # Recursively search other values
        for key, value in data.items():
            if key not in attachment_keys and isinstance(value, (dict, list)):
                sub_attachments = find_attachments(value, visited)
                attachments.extend(sub_attachments)
                
    elif isinstance(data, list):
        for item in data:
            sub_attachments = find_attachments(item, visited)
            attachments.extend(sub_attachments)
    
    # Deduplicate by URL
    seen_urls = set()
    unique_attachments = []
    for att in attachments:
        url = att.get("url") or att.get("preview_url")
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_attachments.append(att)
        elif not url:
            unique_attachments.append(att)
    
    return unique_attachments


def _extract_photo_attachment(data: Dict) -> Optional[Dict[str, Any]]:
    """Extract photo attachment info from a Photo node."""
    attachment = {"type": "image"}
    
    # Try various image URL fields
    image_fields = [
        "photo_image", "image", "full_image", "large_image",
        "viewer_image", "massive_image", "huge_image"
    ]
    
    for field in image_fields:
        if field in data and isinstance(data[field], dict):
            img = data[field]
            if "uri" in img:
                attachment["url"] = img["uri"]
            if "width" in img:
                attachment["width"] = img["width"]
            if "height" in img:
                attachment["height"] = img["height"]
            break
    
    # Fallback to direct URL
    if "url" not in attachment:
        if "url" in data:
            attachment["url"] = data["url"]
        elif "uri" in data:
            attachment["url"] = data["uri"]
    
    # Get accessibility caption
    if "accessibility_caption" in data:
        attachment["preview_text"] = data["accessibility_caption"]
        
    return attachment if "url" in attachment else None


def _extract_video_attachment(data: Dict) -> Optional[Dict[str, Any]]:
    """Extract video attachment info from a Video node."""
    attachment = {"type": "video"}
    
    # Try various video URL fields
    video_url_fields = [
        "playable_url", "playable_url_quality_hd", "playable_url_dash",
        "browser_native_hd_url", "browser_native_sd_url", "url"
    ]
    
    for field in video_url_fields:
        if field in data and data[field]:
            attachment["url"] = data[field]
            break
    
    # Get thumbnail/preview
    thumbnail_fields = ["preferred_thumbnail", "thumbnailImage", "thumbnail_image"]
    for field in thumbnail_fields:
        if field in data and isinstance(data[field], dict):
            thumb = data[field]
            if "uri" in thumb:
                attachment["preview_url"] = thumb["uri"]
            break
    
    # Get video dimensions
    if "original_width" in data:
        attachment["width"] = data["original_width"]
    if "original_height" in data:
        attachment["height"] = data["original_height"]
    
    # Get duration
    if "playable_duration_in_ms" in data:
        attachment["duration"] = data["playable_duration_in_ms"] // 1000
    elif "length_in_second" in data:
        attachment["duration"] = data["length_in_second"]
        
    # Get title
    if "title" in data and isinstance(data["title"], dict):
        attachment["title"] = data["title"].get("text")
    elif "title" in data and isinstance(data["title"], str):
        attachment["title"] = data["title"]
        
    return attachment if "url" in attachment or "preview_url" in attachment else None


def _extract_link_attachment(data: Dict) -> Optional[Dict[str, Any]]:
    """Extract link/share attachment info."""
    attachment = {"type": "link"}
    
    # Get URL
    url_fields = ["url", "uri", "external_url", "target_url", "story_attachment_link_renderer"]
    for field in url_fields:
        if field in data:
            val = data[field]
            if isinstance(val, str):
                attachment["url"] = val
                break
            elif isinstance(val, dict) and "url" in val:
                attachment["url"] = val["url"]
                break
    
    # Get title
    title_fields = ["title", "name", "title_with_entities"]
    for field in title_fields:
        if field in data:
            val = data[field]
            if isinstance(val, str):
                attachment["title"] = val
                break
            elif isinstance(val, dict) and "text" in val:
                attachment["title"] = val["text"]
                break
    
    # Get description
    desc_fields = ["description", "summary", "subtitle"]
    for field in desc_fields:
        if field in data:
            val = data[field]
            if isinstance(val, str):
                attachment["description"] = val
                break
            elif isinstance(val, dict) and "text" in val:
                attachment["description"] = val["text"]
                break
    
    # Get preview image
    if "image" in data and isinstance(data["image"], dict):
        img = data["image"]
        if "uri" in img:
            attachment["preview_url"] = img["uri"]
    
    return attachment if "url" in attachment else None


def _extract_album_attachment(data: Dict) -> Optional[Dict[str, Any]]:
    """Extract album/media set attachment info."""
    attachment = {"type": "album", "items": []}
    
    # Look for nested photos/videos
    item_keys = ["photos", "videos", "media", "all_media_including_hidden"]
    for key in item_keys:
        if key in data and isinstance(data[key], dict):
            edges = data[key].get("edges", [])
            nodes = data[key].get("nodes", [])
            items = edges or nodes
            
            for item in items:
                node = item.get("node", item) if isinstance(item, dict) else item
                if isinstance(node, dict):
                    typename = node.get("__typename", "")
                    if "Photo" in typename:
                        photo = _extract_photo_attachment(node)
                        if photo:
                            attachment["items"].append(photo)
                    elif "Video" in typename:
                        video = _extract_video_attachment(node)
                        if video:
                            attachment["items"].append(video)
    
    return attachment if attachment.get("items") else None


def find_location(data: Any, visited: Optional[set] = None) -> Optional[Dict[str, Any]]:
    """
    Extract location/place information from GraphQL JSON data.
    
    This function searches for location data such as check-ins, places,
    and geographic information associated with a post.
    
    Args:
        data: The GraphQL JSON data
        visited: Set of visited object IDs to prevent infinite recursion
        
    Returns:
        Location dictionary with structure:
        {
            "name": str,
            "id": str (optional),
            "latitude": float (optional),
            "longitude": float (optional),
            "address": str (optional),
            "city": str (optional),
            "country": str (optional)
        }
        Or None if no location found.
    """
    if visited is None:
        visited = set()
    
    if isinstance(data, dict):
        obj_id = id(data)
        if obj_id in visited:
            return None
        visited.add(obj_id)
        
        typename = data.get("__typename", "")
        
        # Check if this is a Place/Location node
        if typename in ["Page", "Place"] and data.get("is_place"):
            return _extract_place_info(data)
        
        # Check for location keys
        location_keys = ["place", "location", "checkin", "place_info", "attached_place"]
        for key in location_keys:
            if key in data and data[key]:
                location = _extract_place_info(data[key])
                if location:
                    return location
        
        # Search in story
        if "story" in data and isinstance(data["story"], dict):
            location = find_location(data["story"], visited)
            if location:
                return location
                
        # Check story attachments for places
        if "attachments" in data:
            location = find_location(data["attachments"], visited)
            if location:
                return location
                
        # Search in attached_story
        if "attached_story" in data:
            location = find_location(data["attached_story"], visited)
            if location:
                return location
        
    elif isinstance(data, list):
        for item in data:
            location = find_location(item, visited)
            if location:
                return location
    
    return None


def _extract_place_info(data: Dict) -> Optional[Dict[str, Any]]:
    """Extract place information from a place node."""
    if not isinstance(data, dict):
        return None
        
    location = {}
    
    # Get name
    if "name" in data:
        location["name"] = data["name"]
    elif "title" in data:
        location["name"] = data["title"]
    
    # Get ID
    if "id" in data:
        location["id"] = data["id"]
    
    # Get coordinates
    if "location" in data and isinstance(data["location"], dict):
        loc = data["location"]
        if "latitude" in loc:
            location["latitude"] = loc["latitude"]
        if "longitude" in loc:
            location["longitude"] = loc["longitude"]
    
    # Direct lat/lon
    if "latitude" in data:
        location["latitude"] = data["latitude"]
    if "longitude" in data:
        location["longitude"] = data["longitude"]
        
    # Get address components
    address_parts = []
    if "address" in data and isinstance(data["address"], dict):
        addr = data["address"]
        if "street" in addr:
            address_parts.append(addr["street"])
            location["address"] = addr["street"]
        if "city" in addr:
            location["city"] = addr["city"]
            address_parts.append(addr["city"])
        if "country" in addr:
            location["country"] = addr["country"]
            address_parts.append(addr["country"])
    elif "address" in data and isinstance(data["address"], str):
        location["address"] = data["address"]
    
    # Single line address
    if "single_line_address" in data:
        location["address"] = data["single_line_address"]
        
    return location if "name" in location else None


def find_comments(data: Any, limit: Optional[int] = None, visited: Optional[set] = None) -> List[Dict[str, Any]]:
    """
    Extract comments from GraphQL JSON data.
    
    This function searches for comment data within the GraphQL response,
    extracting author info, text, timestamp, and reactions for each comment.
    
    Args:
        data: The GraphQL JSON data
        limit: Maximum number of comments to return. None for all.
        visited: Set of visited object IDs to prevent infinite recursion
        
    Returns:
        List of comment dictionaries with structure:
        {
            "comment_id": str,
            "author": {
                "id": str,
                "name": str,
                "profile_url": str (optional)
            },
            "text": str,
            "created_at": str (ISO format, optional),
            "timestamp": int (optional),
            "reactions_total": int,
            "reactions_breakdown": dict (optional),
            "reply_count": int,
            "parent_id": str (optional for nested comments)
        }
    """
    if visited is None:
        visited = set()
    
    comments = []
    
    if isinstance(data, dict):
        obj_id = id(data)
        if obj_id in visited:
            return comments
        visited.add(obj_id)
        
        typename = data.get("__typename", "")
        
        # Check if this is a Comment node
        if typename == "Comment" or "comment" in typename.lower():
            comment = _extract_comment_info(data)
            if comment:
                comments.append(comment)
        
        # Look for comments in known containers
        comment_keys = [
            "comments", "feedback", "comment_rendering_instance",
            "display_comments", "top_level_comments", "replies"
        ]
        
        for key in comment_keys:
            if key in data:
                val = data[key]
                if isinstance(val, dict):
                    # Check for edges/nodes structure
                    edges = val.get("edges", [])
                    nodes = val.get("nodes", [])
                    items = edges or nodes
                    
                    if items:
                        for item in items:
                            node = item.get("node", item) if isinstance(item, dict) else item
                            sub_comments = find_comments(node, limit, visited)
                            comments.extend(sub_comments)
                    else:
                        # Recurse into the value
                        sub_comments = find_comments(val, limit, visited)
                        comments.extend(sub_comments)
                elif isinstance(val, list):
                    for item in val:
                        sub_comments = find_comments(item, limit, visited)
                        comments.extend(sub_comments)
        
    elif isinstance(data, list):
        for item in data:
            sub_comments = find_comments(item, limit, visited)
            comments.extend(sub_comments)
    
    # Apply limit
    if limit is not None and len(comments) > limit:
        comments = comments[:limit]
    
    return comments


def _extract_comment_info(data: Dict) -> Optional[Dict[str, Any]]:
    """Extract comment information from a Comment node."""
    if not isinstance(data, dict):
        return None
    
    comment = {}
    
    # Get comment ID
    if "id" in data:
        comment["comment_id"] = data["id"]
    elif "legacy_token" in data:
        comment["comment_id"] = data["legacy_token"]
    else:
        return None  # Need ID
    
    # Get author
    author_keys = ["author", "user", "commenter"]
    for key in author_keys:
        if key in data and isinstance(data[key], dict):
            author_data = data[key]
            comment["author"] = {
                "id": author_data.get("id"),
                "name": author_data.get("name"),
            }
            if "url" in author_data:
                comment["author"]["profile_url"] = author_data["url"]
            break
    
    # Get text
    body_keys = ["body", "text", "message"]
    for key in body_keys:
        if key in data:
            val = data[key]
            if isinstance(val, str):
                comment["text"] = val
                break
            elif isinstance(val, dict) and "text" in val:
                comment["text"] = val["text"]
                break
    
    if "text" not in comment:
        comment["text"] = ""
    
    # Get timestamp
    time_keys = ["created_time", "timestamp", "creation_time"]
    for key in time_keys:
        if key in data:
            comment["timestamp"] = data[key]
            try:
                comment["created_at"] = datetime.fromtimestamp(data[key]).isoformat()
            except:
                pass
            break
    
    # Get reactions
    if "feedback" in data and isinstance(data["feedback"], dict):
        fb = data["feedback"]
        if "reaction_count" in fb and isinstance(fb["reaction_count"], dict):
            comment["reactions_total"] = fb["reaction_count"].get("count", 0)
        if "top_reactions" in fb:
            comment["reactions_breakdown"] = _extract_reactions_breakdown(fb["top_reactions"])
    
    # Get reply count
    if "replies" in data and isinstance(data["replies"], dict):
        comment["reply_count"] = data["replies"].get("total_count", 0)
    elif "comment_count" in data:
        comment["reply_count"] = data["comment_count"]
    else:
        comment["reply_count"] = 0
    
    # Parent ID for nested comments
    if "parent_comment" in data and isinstance(data["parent_comment"], dict):
        comment["parent_id"] = data["parent_comment"].get("id")
    
    return comment


def _extract_reactions_breakdown(top_reactions: Any) -> Dict[str, int]:
    """Extract reactions breakdown from top_reactions data."""
    breakdown = {}
    
    if isinstance(top_reactions, dict):
        edges = top_reactions.get("edges", [])
        for edge in edges:
            if isinstance(edge, dict):
                node = edge.get("node", {})
                if isinstance(node, dict):
                    name = node.get("localized_name", node.get("reaction_type", "unknown"))
                    count = edge.get("reaction_count", 0)
                    breakdown[name] = count
    
    return breakdown


def find_story_node(data: Any) -> Optional[Dict[str, Any]]:
    """
    Find the main story node from GraphQL data.
    
    Args:
        data: The GraphQL JSON data
        
    Returns:
        The story node dictionary or None
    """
    if isinstance(data, dict):
        # Direct story key
        if "story" in data and isinstance(data["story"], dict):
            return data["story"]
        
        # In node.comet_sections
        if "node" in data:
            node = data["node"]
            if isinstance(node, dict):
                if "comet_sections" in node:
                    return node
                if "story" in node:
                    return node["story"]
        
        # Direct comet_sections
        if "comet_sections" in data:
            return data
            
        # Search in data.node
        if "data" in data and isinstance(data["data"], dict):
            return find_story_node(data["data"])
    
    return None


def extract_post_id_from_url(url: str) -> Optional[str]:
    """
    Extract post ID from a Facebook post URL.
    
    Supports various Facebook URL formats:
    - https://www.facebook.com/username/posts/123456789
    - https://www.facebook.com/story.php?story_fbid=123456789&id=...
    - https://www.facebook.com/photo/?fbid=123456789
    - https://www.facebook.com/123456789
    - https://www.facebook.com/watch/?v=123456789
    
    Args:
        url: Facebook post URL
        
    Returns:
        Post ID string or None if not found
    """
    import re
    from urllib.parse import urlparse, parse_qs
    
    patterns = [
        r'/posts/(\d+)',
        r'/photos/[^/]+/(\d+)',
        r'/photo/?\?fbid=(\d+)',
        r'story_fbid=(\d+)',
        r'fbid=(\d+)',
        r'/videos/(\d+)',
        r'/watch/?\?v=(\d+)',
        r'/permalink/(\d+)',
        r'/(\d{15,})',  # Direct post ID (15+ digits)
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    # Try URL parameters
    try:
        parsed = urlparse(url)
        params = parse_qs(parsed.query)
        for key in ['story_fbid', 'fbid', 'v', 'id']:
            if key in params:
                return params[key][0]
    except:
        pass
    
    return None


# ==============================================================================
# EXISTING FUNCTIONS (PRESERVED)
# ==============================================================================

# if key: 'subscription_target_id' in feedback, store this feedback
def find_feedback_with_subscription_target_id(data):
    if isinstance(data, dict):
        if 'feedback' in data and isinstance(data['feedback'], dict):
            feedback = data['feedback']
            if 'subscription_target_id' in list(feedback.keys()):
                return feedback

        # Traverse the values of the dictionary and continue recursively searching
        for value in data.values():
            result = find_feedback_with_subscription_target_id(value)
            if result:
                return result

    # If it is a list, traverse each element in the list and continue recursively searching
    elif isinstance(data, list):
        for item in data:
            result = find_feedback_with_subscription_target_id(item)
            if result:
                return result

    # If no matching feedback is found, return None
    return None


def find_message_text(data):
    if isinstance(data, dict):
        # type is dict，check 'story' key
        if 'story' in data:
            # if key 'story's value type is dict, and include 'message' key
            if isinstance(data['story'], dict) and 'message' in data['story']:
                # if key 'message's value type is dict, and include 'text' key
                if isinstance(data['story']['message'], dict) and 'text' in data['story']['message']:
                    # return 'text' key
                    return data['story']['message']['text']

        # recursively check each value in dict if can not find anything
        for value in data.values():
            result = find_message_text(value)
            if result:
                return result
    elif isinstance(data, list):
        # if array, check each element recursively
        for item in data:
            result = find_message_text(item)
            if result:
                return result
    # 如果沒有符合條件的值，return None
    return None


def find_creation(data):
    if isinstance(data, dict):
        # If it's a dictionary, check if it contains the 'story' key
        if 'story' in data:
            # If the value of the 'story' key is a dictionary and contains the 'creation_time' key
            if isinstance(data['story'], dict) and 'creation_time' in data['story']:
                # Return the value of the 'creation_time' key
                return data['story']['creation_time']

        # If no matching condition is found, recursively check each value in the dictionary
        for value in data.values():
            result = find_creation(value)
            if result:
                return result

    elif isinstance(data, list):
        # If it's a list, recursively check each element in the list
        for item in data:
            result = find_creation(item)
            if result:
                return result
    # If no matching condition is found, return None
    return None


def find_actors(data):
    if isinstance(data, dict):
        # If it's a dictionary, check if it contains the 'story' key
        if 'story' in data:
            # If the value of the 'story' key is a dictionary and contains the 'actors' key
            if isinstance(data['story'], dict) and 'actors' in data['story']:
                # Return the value of the 'id' key under 'actors'
                return data['story']['actors']['id']

        # If no matching condition is found, recursively check each value in the dictionary
        for value in data.values():
            result = find_actors(value)
            if result:
                return result

    elif isinstance(data, list):
        # If it's a list, recursively check each element in the list
        for item in data:
            result = find_actors(item)
            if result:
                return result
    # If no matching condition is found, return None
    return None


def find_owning_profile(data):
    if isinstance(data, dict):
        # If it's a dictionary, check if it contains the 'story' key
        if 'owning_profile' in data:
            # If the value of the 'story' key is a dictionary and contains the 'actors' key
            if isinstance(data['owning_profile'], dict):
                # Return the value of the 'id' key under 'actors'
                return data['owning_profile']

        # If no matching condition is found, recursively check each value in the dictionary
        for value in data.values():
            result = find_owning_profile(value)
            if result:
                return result

    elif isinstance(data, list):
        # If it's a list, recursively check each element in the list
        for item in data:
            result = find_owning_profile(item)
            if result:
                return result
    # If no matching condition is found, return None
    return None


def timeout(timelimit):
    def decorator(func):
        def decorated(*args, **kwargs):
            with futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(func, *args, **kwargs)
                try:
                    result = future.result(timelimit)
                except futures.TimeoutError:
                    print('Time out!')
                    raise TimeoutError from None
                else:
                    pass
                executor._threads.clear()
                futures.thread._threads_queues.clear()
                return result
        return decorated
    return decorator


def get_current_time(timezone="Asia/Taipei"):
    current_time_utc = datetime.utcnow()
    target_timezone = pytz.timezone(timezone)
    target_current_time = current_time_utc.replace(
        tzinfo=pytz.utc).astimezone(target_timezone)
    return target_current_time


def days_difference_from_now(tmp_creation_array: list) -> int:
    """計算第一次發文日期與當前日間隔天數

    Args:
        tmp_creation_array (list): _description_

    Returns:
        int: 間隔天數
    """
    timestamp = min(tmp_creation_array)
    current_date_time = datetime.now()
    date_time_obj = datetime.fromtimestamp(timestamp)
    difference = current_date_time - date_time_obj
    return difference.days


def is_date_exceed_limit(max_days_ago, days_limit: int = 61):
    if max_days_ago > days_limit:
        return True
    return False

def pause(pause_time: int = 1):
    time.sleep(pause_time)


def get_payload(doc_id_in: str, id_in: str, before_time: str = None):
    variables_dict = {
        "afterTime": None,
        "beforeTime": before_time,
        "count": 3,
        "cursor": None,
        "feedLocation": "TIMELINE",
        "feedbackSource": 0,
        "focusCommentID": None,
        "memorializedSplitTimeFilter": None,
        "omitPinnedPost": True,
        "postedBy": {"group": "OWNER"},
        "privacy": {"exclusivity": "INCLUSIVE", "filter": "ALL"},
        "privacySelectorRenderLocation": "COMET_STREAM",
        "renderLocation": "timeline",
        "scale": 3,
        "stream_count": 1,
        "taggedInOnly": False,
        "useDefaultActor": False,
        "id": id_in,
        "__relay_internal__pv__CometImmersivePhotoCanUserDisable3DMotionrelayprovider": False,
        "__relay_internal__pv__IsWorkUserrelayprovider": False,
        "__relay_internal__pv__IsMergQAPollsrelayprovider": False,
        "__relay_internal__pv__CometUFIReactionsEnableShortNamerelayprovider": False,
        "__relay_internal__pv__CometUFIShareActionMigrationrelayprovider": False,
        "__relay_internal__pv__StoriesArmadilloReplyEnabledrelayprovider": False,
        "__relay_internal__pv__StoriesTrayShouldShowMetadatarelayprovider": False,
        "__relay_internal__pv__StoriesRingrelayprovider": False,
        "__relay_internal__pv__EventCometCardImage_prefetchEventImagerelayprovider": False
    }

    payload_out = {
        "variables": json.dumps(variables_dict),
        "doc_id": doc_id_in
    }
    return payload_out

def get_next_payload(
    doc_id_in:str, 
    id_in:str, 
    before_time:str, 
    cursor_in:str
):
    variables_dict = {
        "afterTime": None,
        "beforeTime": before_time,
        "count": 3,
        "cursor": cursor_in,
        "feedLocation": "TIMELINE",
        "feedbackSource": 0,
        "focusCommentID": None,
        "memorializedSplitTimeFilter": None,
        "omitPinnedPost": True,
        "postedBy": {"group": "OWNER"},
        "privacy": {"exclusivity": "INCLUSIVE", "filter": "ALL"},
        "privacySelectorRenderLocation": "COMET_STREAM",
        "renderLocation": "timeline",
        "scale": 3,
        "stream_count": 1,
        "taggedInOnly": False,
        "useDefaultActor": False,
        "id": id_in,
        "__relay_internal__pv__CometImmersivePhotoCanUserDisable3DMotionrelayprovider": False,
        "__relay_internal__pv__IsWorkUserrelayprovider": False,
        "__relay_internal__pv__IsMergQAPollsrelayprovider": False,
        "__relay_internal__pv__CometUFIReactionsEnableShortNamerelayprovider": False,
        "__relay_internal__pv__CometUFIShareActionMigrationrelayprovider": False,
        "__relay_internal__pv__StoriesArmadilloReplyEnabledrelayprovider": False,
        "__relay_internal__pv__StoriesTrayShouldShowMetadatarelayprovider": False,
        "__relay_internal__pv__StoriesRingrelayprovider": False,
        "__relay_internal__pv__EventCometCardImage_prefetchEventImagerelayprovider": False
    }
    payload_out = {
        "variables": json.dumps(variables_dict),
        "doc_id": doc_id_in
    }
    return payload_out

def get_next_cursor(body_content_in):
    for i in range(len(body_content_in)-1, -1, -1):
        try:
            json_tail = json.loads(body_content_in[i])
            nex_cursor = json_tail.get("data").get(
                "page_info").get("end_cursor")
            return nex_cursor
        except AttributeError:
            pass

def get_next_page_status(body_content):
    for each_body in body_content:
        try:
            tmp_json = json.loads(each_body)
            next_page_status = tmp_json.get("data").get(
                "page_info").get("has_next_page")
            return next_page_status
        except Exception as e:
            pass
    return True # sometimes, scraper can not collect API's "has_next" info, Program choose return True, I will improve this step in the near future.


def compare_timestamp(timestamp: int, days_limit: int, display_progress: bool) -> bool:
    timestamp_date = datetime.utcfromtimestamp(timestamp).date()
    current_date = datetime.utcnow().date()
    past_date = current_date - timedelta(days=days_limit)
    if display_progress:
        days_remaining = (timestamp_date - past_date).days
        if days_remaining > 0:
            print(f"{days_remaining} more days of posts to collect.")
        else:
            print("Target days reached or exceeded.")
    return timestamp_date < past_date


def get_before_time(time_zone='Asia/Taipei'):
    location_tz = pytz.timezone(time_zone)
    current_time = datetime.now(location_tz)
    timestamp = str(int(current_time.timestamp()))
    return timestamp

def get_posts_image(post_id:str):
    url = f"https://www.facebook.com/plugins/post.php?href=https%3A%2F%2Fwww.facebook.com%2Ftoolbox003%2Fposts%2F{post_id}&show_text=true&width=800"
    """You can check out the content through the link 
    to better understand what I'm talking about haha"""
    response = requests.get(url=url)
    response.status_code
    soup = BeautifulSoup(response.text, "html.parser")
    pattern = re.compile(r"^https://scontent")
    all_src_links = [tag['src'] for tag in soup.find_all(src=pattern)]
    return all_src_links