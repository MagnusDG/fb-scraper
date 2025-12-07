# -*- coding: utf-8 -*-
"""
Extended Examples for Facebook GraphQL Scraper

This file demonstrates the new extended capabilities of the scraper including:
- Attachment extraction (images, videos, links)
- Location/check-in extraction
- Comment extraction
- Single post detail fetching
- Configuration options
"""

from fb_graphql_scraper import (
    FacebookGraphqlScraper,
    ScraperConfig,
    create_config,
)
import json


# ==============================================================================
# BASIC USAGE (Backward Compatible)
# ==============================================================================

def example_basic_usage():
    """
    Example 1: Basic usage - same as before, fully backward compatible.
    
    This example shows the original API which still works exactly as before.
    """
    facebook_user_id = "100044253168423"
    days_limit = 30
    driver_path = "/path/to/chromedriver"  # Update this path
    
    # Create scraper (original way)
    scraper = FacebookGraphqlScraper(driver_path=driver_path, open_browser=False)
    
    # Get posts (original method)
    result = scraper.get_user_posts(
        fb_username_or_userid=facebook_user_id,
        days_limit=days_limit,
        display_progress=True
    )
    
    print(f"Collected {len(result['data'])} posts")
    for post in result['data'][:3]:  # Show first 3 posts
        print(f"  - Post {post['post_id']}: {post['context'][:50] if post['context'] else 'No text'}...")
    
    scraper.close()
    return result


# ==============================================================================
# EXTENDED USAGE - WITH ATTACHMENTS, LOCATION, COMMENTS
# ==============================================================================

def example_extended_profile_scraping():
    """
    Example 2: Extended profile scraping with attachments, location, and comments.
    
    This example shows how to use the new extended API to get richer data.
    """
    facebook_user_id = "100044253168423"
    days_limit = 30
    driver_path = "/path/to/chromedriver"  # Update this path
    
    # Create configuration with extended features
    config = create_config(
        fetch_attachments=True,      # Extract images, videos, links
        fetch_location=True,         # Extract check-in/location
        fetch_comments=False,        # Don't fetch comments for summary
        comments_limit_per_post=10,  # If comments enabled, limit per post
        sleep_between_requests=0.7,  # Rate limiting
        log_raw_graphql=False,       # Set True to save raw JSON for debugging
    )
    
    # Create scraper with config
    scraper = FacebookGraphqlScraper(
        driver_path=driver_path,
        open_browser=False,
        config=config
    )
    
    # Get posts with extended data
    result = scraper.get_user_posts_extended(
        fb_username_or_userid=facebook_user_id,
        days_limit=days_limit,
        detail_level="summary",  # "summary" or "full"
        display_progress=True,
        include_attachments=True,
        include_location=True,
        include_comments=False,
        max_posts=50  # Limit to 50 posts
    )
    
    print(f"\nCollected {len(result['data'])} posts with extended data")
    
    # Show example post with attachments
    for post in result['data'][:3]:
        print(f"\n--- Post {post['post_id']} ---")
        print(f"Text: {post.get('context', 'No text')[:100]}...")
        print(f"Reactions: {post.get('reaction_count.count', 0)}")
        
        # Show attachments
        attachments = post.get('attachments', [])
        if attachments:
            print(f"Attachments ({len(attachments)}):")
            for att in attachments[:3]:
                print(f"  - {att.get('type', 'unknown')}: {att.get('url', 'N/A')[:80]}...")
        
        # Show location
        location = post.get('location')
        if location:
            print(f"Location: {location.get('name', 'Unknown')}")
    
    scraper.close()
    return result


def example_full_detail_with_comments():
    """
    Example 3: Get full post details including comments.
    
    This example shows how to fetch complete post data with comments.
    """
    facebook_user_id = "100044253168423"
    days_limit = 7  # Shorter period for fewer posts
    driver_path = "/path/to/chromedriver"  # Update this path
    
    # Config with comments enabled
    config = create_config(
        fetch_comments=True,
        comments_limit_per_post=20,  # Max 20 comments per post
    )
    
    scraper = FacebookGraphqlScraper(
        driver_path=driver_path,
        open_browser=False,
        config=config
    )
    
    # Get posts with full detail
    result = scraper.get_user_posts_extended(
        fb_username_or_userid=facebook_user_id,
        days_limit=days_limit,
        detail_level="full",  # Full detail level
        include_comments=True,
        max_posts=10
    )
    
    print(f"\nCollected {len(result['data'])} posts with comments")
    
    for post in result['data'][:2]:
        print(f"\n--- Post {post['post_id']} ---")
        print(f"Text: {post.get('context', 'No text')[:80]}...")
        
        comments = post.get('comments', [])
        print(f"Comments ({len(comments)}):")
        for comment in comments[:3]:
            author = comment.get('author', {})
            print(f"  - {author.get('name', 'Unknown')}: {comment.get('text', '')[:50]}...")
    
    scraper.close()
    return result


# ==============================================================================
# SINGLE POST DETAIL
# ==============================================================================

def example_single_post_detail():
    """
    Example 4: Get detailed information about a single post.
    
    This is useful when you have a specific post URL and want full details.
    """
    # Can use either post ID or full URL
    post_url = "https://www.facebook.com/100044253168423/posts/1245565493595211"
    # Or just: post_id = "1245565493595211"
    
    driver_path = "/path/to/chromedriver"  # Update this path
    
    config = create_config(
        fetch_comments=True,
        comments_limit_per_post=50,  # More comments for single post
    )
    
    scraper = FacebookGraphqlScraper(
        driver_path=driver_path,
        open_browser=False,
        config=config
    )
    
    # Get single post detail
    result = scraper.get_post_detail(
        post_id_or_url=post_url,
        detail_level="full",
        use_html_fallback=True,  # Try HTML parsing if GraphQL fails
        comments_limit=50
    )
    
    if result['success']:
        post = result['data']
        print(f"\n=== Post Detail ===")
        print(f"Source: {result['source']}")
        print(f"Post ID: {post.get('post_id')}")
        print(f"URL: {post.get('post_url')}")
        print(f"Author: {post.get('author', {}).get('name', 'Unknown')}")
        print(f"Text: {post.get('text', 'No text')}")
        print(f"Created: {post.get('created_at')}")
        
        # Reactions
        print(f"\nReactions: {post.get('reactions_total', 0)}")
        breakdown = post.get('reactions_breakdown', {})
        if breakdown:
            print(f"  Breakdown: {json.dumps(breakdown)}")
        
        # Attachments
        attachments = post.get('attachments', [])
        print(f"\nAttachments ({len(attachments)}):")
        for att in attachments:
            print(f"  - {att.get('type')}: {att.get('url', 'N/A')[:60]}...")
        
        # Location
        location = post.get('location')
        if location:
            print(f"\nLocation: {location.get('name')}")
        
        # Comments
        comments = post.get('comments', [])
        print(f"\nComments ({len(comments)}):")
        for comment in comments[:5]:
            author = comment.get('author', {})
            print(f"  - {author.get('name', 'Unknown')}: {comment.get('text', '')[:50]}...")
    else:
        print(f"Failed to get post: {result.get('error')}")
    
    scraper.close()
    return result


# ==============================================================================
# CONFIGURATION EXAMPLES
# ==============================================================================

def example_with_login():
    """
    Example 5: Scraping with Facebook account login.
    
    Note: Login-based scraping may have account risk. Use with caution.
    """
    facebook_user_name = "love.yuweishao"
    driver_path = "/path/to/chromedriver"  # Update this path
    
    # Your Facebook credentials
    fb_account = "your_email@example.com"
    fb_password = "your_password"
    
    config = create_config(
        max_posts_per_profile=100,
        fetch_attachments=True,
        fetch_location=True,
    )
    
    scraper = FacebookGraphqlScraper(
        fb_account=fb_account,
        fb_pwd=fb_password,
        driver_path=driver_path,
        open_browser=False,  # Set True to see the browser
        config=config
    )
    
    result = scraper.get_user_posts_extended(
        fb_username_or_userid=facebook_user_name,
        days_limit=30,
        detail_level="summary"
    )
    
    print(f"Collected {len(result['data'])} posts (logged in)")
    scraper.close()
    return result


def example_debug_mode():
    """
    Example 6: Debug mode - save raw GraphQL responses.
    
    Useful for debugging or understanding the GraphQL structure.
    """
    facebook_user_id = "100044253168423"
    driver_path = "/path/to/chromedriver"  # Update this path
    
    # Enable debug logging
    config = create_config(
        log_raw_graphql=True,  # Save raw JSON
        raw_graphql_dir="./debug_output",  # Where to save
        log_level="DEBUG",
    )
    
    scraper = FacebookGraphqlScraper(
        driver_path=driver_path,
        open_browser=False,
        config=config
    )
    
    result = scraper.get_user_posts_extended(
        fb_username_or_userid=facebook_user_id,
        days_limit=7,
        max_posts=5
    )
    
    print(f"Collected {len(result['data'])} posts")
    print("Raw GraphQL saved to ./debug_output/")
    
    scraper.close()
    return result


def example_config_from_env():
    """
    Example 7: Load configuration from environment variables.
    
    Useful for production deployments or CI/CD.
    """
    import os
    
    # Set environment variables (in real use, set these in your shell)
    os.environ['FB_SCRAPER_MAX_POSTS'] = '50'
    os.environ['FB_SCRAPER_COMMENTS_LIMIT'] = '20'
    os.environ['FB_SCRAPER_FETCH_COMMENTS'] = 'true'
    os.environ['FB_SCRAPER_SLEEP'] = '1.0'
    
    # Load config from environment
    config = ScraperConfig.from_env()
    
    print(f"Config loaded from env:")
    print(f"  max_posts_per_profile: {config.max_posts_per_profile}")
    print(f"  comments_limit_per_post: {config.comments_limit_per_post}")
    print(f"  fetch_comments: {config.fetch_comments}")
    
    return config


# ==============================================================================
# MAIN
# ==============================================================================

if __name__ == "__main__":
    print("Facebook GraphQL Scraper - Extended Examples")
    print("=" * 50)
    
    # Uncomment the example you want to run:
    
    # Basic usage (backward compatible)
    # example_basic_usage()
    
    # Extended profile scraping
    # example_extended_profile_scraping()
    
    # Full detail with comments
    # example_full_detail_with_comments()
    
    # Single post detail
    # example_single_post_detail()
    
    # With login
    # example_with_login()
    
    # Debug mode
    # example_debug_mode()
    
    # Config from environment
    # example_config_from_env()
    
    print("\nDone! Uncomment an example function to run it.")
