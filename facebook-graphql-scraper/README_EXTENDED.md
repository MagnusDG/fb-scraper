# Facebook GraphQL Scraper - Extended Edition

A powerful Python library for scraping Facebook posts and profiles using GraphQL API responses captured from browser network traffic.

## Features

### Original Features (v1.x)
- Scrape user/page posts by username or user ID
- Extract post text, reactions, comments count, shares count
- Support login-based and non-login scraping
- Progress display during scraping

### New Extended Features (v2.0)
- **Attachment Extraction**: Images, videos, links, shared content
- **Location/Check-in Data**: Place name, ID, coordinates (when available)
- **Full Comment Extraction**: Comment text, author, timestamp, reactions
- **Single Post Detail**: Fetch comprehensive data for a specific post
- **HTML Fallback**: Parse HTML when GraphQL fails
- **Configurable Options**: Rate limiting, content depth, debugging
- **Standardized Schema**: Consistent data structure across all methods

## Installation

```sh
pip install facebook-graphql-scraper
```

Or install from source:

```sh
git clone https://github.com/FaustRen/facebook-graphql-scraper.git
cd facebook-graphql-scraper
pip install -r requirements.txt
pip install -e .
```

## Requirements

- Python 3.8+
- Chrome browser
- ChromeDriver (matching your Chrome version)

## Quick Start

### Basic Usage (Original API)

```python
from fb_graphql_scraper import FacebookGraphqlScraper

# Create scraper
scraper = FacebookGraphqlScraper(
    driver_path="/path/to/chromedriver",
    open_browser=False
)

# Get posts from a profile
result = scraper.get_user_posts(
    fb_username_or_userid="100044253168423",
    days_limit=30,
    display_progress=True
)

print(f"Collected {len(result['data'])} posts")
for post in result['data']:
    print(f"Post {post['post_id']}: {post['context']}")

scraper.close()
```

### Extended Usage (New API)

```python
from fb_graphql_scraper import FacebookGraphqlScraper, create_config

# Create configuration with extended features
config = create_config(
    fetch_attachments=True,      # Extract images, videos, links
    fetch_location=True,         # Extract check-in/location
    fetch_comments=True,         # Extract comments
    comments_limit_per_post=20,  # Limit comments per post
    max_posts_per_profile=100,   # Limit total posts
)

# Create scraper with config
scraper = FacebookGraphqlScraper(
    driver_path="/path/to/chromedriver",
    open_browser=False,
    config=config
)

# Get posts with extended data
result = scraper.get_user_posts_extended(
    fb_username_or_userid="100044253168423",
    days_limit=30,
    detail_level="full",  # "summary" or "full"
    include_attachments=True,
    include_location=True,
    include_comments=True,
)

# Access extended data
for post in result['data']:
    print(f"\n=== Post {post['post_id']} ===")
    print(f"Text: {post.get('context', 'No text')}")
    
    # Attachments
    for att in post.get('attachments', []):
        print(f"  Attachment: {att['type']} - {att.get('url', 'N/A')}")
    
    # Location
    location = post.get('location')
    if location:
        print(f"  Location: {location['name']}")
    
    # Comments
    for comment in post.get('comments', []):
        author = comment.get('author', {})
        print(f"  Comment by {author.get('name')}: {comment.get('text')}")

scraper.close()
```

### Single Post Detail

```python
from fb_graphql_scraper import FacebookGraphqlScraper

scraper = FacebookGraphqlScraper(driver_path="/path/to/chromedriver")

# Get details for a specific post (by URL or ID)
result = scraper.get_post_detail(
    post_id_or_url="https://www.facebook.com/100044253168423/posts/1245565493595211",
    detail_level="full",
    comments_limit=50
)

if result['success']:
    post = result['data']
    print(f"Post ID: {post['post_id']}")
    print(f"Author: {post['author']['name']}")
    print(f"Text: {post['text']}")
    print(f"Reactions: {post['reactions_total']}")
    print(f"Comments: {len(post.get('comments', []))}")

scraper.close()
```

## API Reference

### FacebookGraphqlScraper

#### Constructor

```python
FacebookGraphqlScraper(
    fb_account: str = None,      # Facebook email/phone (optional)
    fb_pwd: str = None,          # Facebook password (optional)
    driver_path: str = None,     # Path to ChromeDriver
    open_browser: bool = False,  # Show browser window
    config: ScraperConfig = None # Configuration options
)
```

#### Methods

##### `get_user_posts(fb_username_or_userid, days_limit, display_progress)`
Original method for basic post scraping. Returns posts with text, reactions, comments count.

##### `get_user_posts_extended(...)`
Extended method with attachment, location, and comment extraction.

Parameters:
- `fb_username_or_userid`: Username or user ID to scrape
- `days_limit`: Number of days of posts to fetch
- `detail_level`: "summary" or "full" (with comments)
- `include_attachments`: Extract attachment info
- `include_location`: Extract location info
- `include_comments`: Extract comments
- `max_posts`: Maximum posts to fetch
- `comments_limit`: Max comments per post

##### `get_post_detail(post_id_or_url, detail_level, use_html_fallback, comments_limit)`
Get detailed information about a single post.

Parameters:
- `post_id_or_url`: Post ID or full URL
- `detail_level`: "summary" or "full"
- `use_html_fallback`: Try HTML parsing if GraphQL fails
- `comments_limit`: Max comments to fetch

Returns:
```python
{
    "success": True/False,
    "source": "graphql" or "html_fallback",
    "data": {...},  # Post data
    "error": None or "error message"
}
```

### ScraperConfig

Configuration options for controlling scraper behavior.

```python
from fb_graphql_scraper import ScraperConfig, create_config

# Method 1: Using create_config()
config = create_config(
    max_posts_per_profile=100,
    comments_limit_per_post=20,
    sleep_between_requests=0.5,
    use_html_fallback=True,
    log_raw_graphql=False,
    fetch_attachments=True,
    fetch_location=True,
    fetch_comments=False,
)

# Method 2: Direct instantiation
config = ScraperConfig(
    max_posts_per_profile=100,
    # ... other options
)

# Method 3: From JSON file
config = ScraperConfig.from_json_file("config.json")

# Method 4: From environment variables
config = ScraperConfig.from_env()
```

#### Configuration Options

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `max_posts_per_profile` | int/None | None | Maximum posts to fetch per profile |
| `comments_limit_per_post` | int/None | 10 | Maximum comments per post |
| `sleep_between_requests` | float | 0.5 | Delay between requests (seconds) |
| `timeout` | int | 30 | Request timeout (seconds) |
| `retry_count` | int | 3 | Number of retry attempts |
| `use_html_fallback` | bool | True | Enable HTML fallback parser |
| `log_raw_graphql` | bool | False | Save raw GraphQL JSON |
| `raw_graphql_dir` | str | "./graphql_dumps" | Directory for raw JSON |
| `fetch_attachments` | bool | True | Extract attachment info |
| `fetch_location` | bool | True | Extract location info |
| `fetch_comments` | bool | False | Extract comments |
| `locale` | str | "en_US" | Facebook locale |

## Data Schema

### Post Data

```python
{
    "post_id": "1245565493595211",
    "post_url": "https://www.facebook.com/1245565493595211",
    "username_or_userid": "100044253168423",
    "owing_profile": {
        "__typename": "User",
        "name": "User Name",
        "id": "100044253168423"
    },
    "published_date": "2025-05-09T09:14:42",
    "published_date2": "2025-05-09",
    "time": 1746782082,
    "reaction_count.count": 3566,
    "comment_rendering_instance.comments.total_count": 55,
    "share_count.count": 13,
    "sub_reactions": {"like": 3273, "love": 283, "care": 6},
    "context": "Post text content...",
    "video_view_count": None,
    
    # Extended fields (when enabled):
    "attachments": [
        {
            "type": "image",
            "url": "https://scontent...",
            "width": 1080,
            "height": 1080,
            "preview_text": "Alt text"
        },
        {
            "type": "video",
            "url": "https://video...",
            "preview_url": "https://thumbnail...",
            "duration": 60
        },
        {
            "type": "link",
            "url": "https://example.com",
            "title": "Link Title",
            "description": "Link description"
        }
    ],
    "location": {
        "name": "Place Name",
        "id": "123456789",
        "latitude": 25.033,
        "longitude": 121.565
    },
    "comments": [
        {
            "comment_id": "123456",
            "author": {"id": "111", "name": "User"},
            "text": "Comment text",
            "timestamp": 1746782100,
            "reactions_total": 5
        }
    ]
}
```

## Environment Variables

You can configure the scraper using environment variables:

| Variable | Maps To |
|----------|---------|
| `FB_SCRAPER_MAX_POSTS` | `max_posts_per_profile` |
| `FB_SCRAPER_COMMENTS_LIMIT` | `comments_limit_per_post` |
| `FB_SCRAPER_SLEEP` | `sleep_between_requests` |
| `FB_SCRAPER_TIMEOUT` | `timeout` |
| `FB_SCRAPER_USE_HTML_FALLBACK` | `use_html_fallback` |
| `FB_SCRAPER_LOG_RAW` | `log_raw_graphql` |
| `FB_SCRAPER_LOCALE` | `locale` |

## Notes

- **Rate Limiting**: Facebook may rate-limit or block aggressive scraping. Use reasonable `sleep_between_requests` values.
- **Account Risk**: Login-based scraping carries risk of account restrictions. Use with caution.
- **Data Availability**: Not all posts have attachments, location, or comments. Always handle missing data.
- **Facebook Changes**: Facebook frequently changes their GraphQL structure. If scraping fails, check for updates to this library.

## License

MIT License

## Support

If you find this project useful, please consider supporting:
- **PayPal**: [https://www.paypal.me/faustren1z](https://www.paypal.me/faustren1z)
- **Buy Me a Coffee**: [https://buymeacoffee.com/faustren1z](https://buymeacoffee.com/faustren1z)
