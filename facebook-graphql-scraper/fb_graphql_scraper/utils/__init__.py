# -*- coding: utf-8 -*-
"""
Utility modules for Facebook GraphQL Scraper.
"""

from fb_graphql_scraper.utils.utils import (
    find_feedback_with_subscription_target_id,
    find_message_text,
    find_creation,
    find_actors,
    find_owning_profile,
    find_attachments,
    find_location,
    find_comments,
    find_story_node,
    extract_post_id_from_url,
    get_before_time,
    get_payload,
    get_next_payload,
    get_next_cursor,
    get_next_page_status,
    compare_timestamp,
    days_difference_from_now,
    is_date_exceed_limit,
    get_posts_image,
    pause,
)

from fb_graphql_scraper.utils.parser import RequestsParser

from fb_graphql_scraper.utils.locator import (
    PageXpath,
    PageClass,
    PageText,
    PageRoleValue,
    PageLocators,
    HtmlFallbackSelectors,
    GraphqlFields,
)

from fb_graphql_scraper.utils.html_fallback import (
    HtmlFallbackParser,
    parse_post_html_fallback,
)

__all__ = [
    # Parser
    "RequestsParser",
    
    # Utils functions
    "find_feedback_with_subscription_target_id",
    "find_message_text",
    "find_creation",
    "find_actors",
    "find_owning_profile",
    "find_attachments",
    "find_location",
    "find_comments",
    "find_story_node",
    "extract_post_id_from_url",
    "get_before_time",
    "get_payload",
    "get_next_payload",
    "get_next_cursor",
    "get_next_page_status",
    "compare_timestamp",
    "days_difference_from_now",
    "is_date_exceed_limit",
    "get_posts_image",
    "pause",
    
    # Locators
    "PageXpath",
    "PageClass",
    "PageText",
    "PageRoleValue",
    "PageLocators",
    "HtmlFallbackSelectors",
    "GraphqlFields",
    
    # HTML fallback
    "HtmlFallbackParser",
    "parse_post_html_fallback",
]
