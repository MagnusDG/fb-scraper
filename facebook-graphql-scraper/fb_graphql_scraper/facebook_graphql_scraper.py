# -*- coding: utf-8 -*-
import pandas as pd
import time
import json
import logging
from typing import Dict, List, Any, Optional, Union
from bs4 import BeautifulSoup
import requests
from urllib.parse import parse_qs, unquote
from fb_graphql_scraper.base.base_page import BasePage
from fb_graphql_scraper.pages.page_optional import PageOptional
from fb_graphql_scraper.utils.parser import RequestsParser
from fb_graphql_scraper.utils.locator import *
from fb_graphql_scraper.utils.utils import *
from fb_graphql_scraper.config import ScraperConfig, create_config
from fb_graphql_scraper.schema import (
    Post, Author, Location, Attachment, Comment,
    ReactionBreakdown, DetailLevel, normalize_reaction_name
)

logger = logging.getLogger("fb_graphql_scraper")


class FacebookSettings:
    """ How to use:
    from fb_graphql_scraper.facebook_graphql_scraper import FacebookGraphqlScraper as fb_graphql_scraper
    
    # >> Example.1 - without logging in
    if __name__ == "__main__":
        facebook_user_name = "love.yuweishao"
        facebook_user_id = "100044253168423"
        days_limit = 30 # Number of days within which to scrape posts
        driver_path = "/Users/renren/Desktop/FB_graphql_scraper拷貝/fb_graphql_scraper/resources/chromedriver-mac-arm64/chromedriver" 
        fb_spider = fb_graphql_scraper(driver_path=driver_path)
        res = fb_spider.get_user_posts(fb_username_or_userid=facebook_user_name, days_limit=days_limit,display_progress=True)
        print(res)

    # >> Example.2 - login in your facebook account to collect data
    # if __name__ == "__main__":
        # facebook_user_name = "love.yuweishao"
        # facebook_user_id = "100044253168423"
        # fb_account = "facebook_account"
        # fb_pwd = "facebook_paswword"
        # days_limit = 30 # Number of days within which to scrape posts
        # driver_path = "/Users/renren/Desktop/FB_graphql_scraper拷貝/fb_graphql_scraper/resources/chromedriver-mac-arm64/chromedriver" 
        # fb_spider = fb_graphql_scraper(fb_account=fb_account,fb_pwd=fb_pwd,driver_path=driver_path)
        # res = fb_spider.get_user_posts(fb_username_or_userid=facebook_user_name, days_limit=days_limit,display_progress=True)
        # print(res)
    """
    def __init__(self, fb_account: str = None, fb_pwd: str = None, driver_path: str = None, open_browser: bool = False):
        super().__init__()
        self.fb_account = fb_account
        self.fb_pwd = fb_pwd
        self.driver_path = driver_path
        self._set_spider(
            driver_path=driver_path, 
            open_browser=open_browser
        )
        self._set_container()
        self._set_stop_point()

    def _set_spider(self, driver_path, open_browser):
        """Description: Auto login account or click "X" button to continue,
        but some accounts cannot display info if you don't login account
        Args: url (str): target user which you want to collect data."""
        self.base_page = BasePage(
            driver_path=driver_path, 
            open_browser=open_browser
        )
        self.page_optional = PageOptional(
            driver=self.base_page.driver,
            fb_account=self.fb_account,
            fb_pwd=self.fb_pwd
        )
        time.sleep(3)
        self.requests_parser = RequestsParser(driver=self.page_optional.driver)

    def _set_container(self):
        self.post_id_list = []
        self.reaction_count_list = []
        self.profile_feed = []
        self.res = {
            "post_caption": [],
            "post_date": [],
            "post_likes": [],
            "comment_share_type": [],
            "comment_share_value": []
        }

    def _set_stop_point(self):
        self.pre_diff_days = float("-inf")
        self.counts_of_same_diff_days = 0


class FacebookGraphqlScraper(FacebookSettings):
    """
    Facebook GraphQL Scraper for extracting post and profile data.
    
    This class provides methods to scrape Facebook posts using GraphQL API
    responses captured from browser network traffic. It supports:
    - Scraping user profile feeds (get_user_posts)
    - Scraping single post details (get_post_detail)
    - Configurable detail levels (summary vs full)
    - HTML fallback when GraphQL fails
    
    Attributes:
        config: ScraperConfig instance for controlling behavior
    """
    
    def __init__(
        self, 
        fb_account: str = None, 
        fb_pwd: str = None, 
        driver_path: str = None, 
        open_browser: bool = False,
        config: Optional[ScraperConfig] = None
    ):
        """
        Initialize the Facebook GraphQL Scraper.
        
        Args:
            fb_account: Facebook account email/phone for login
            fb_pwd: Facebook account password
            driver_path: Path to ChromeDriver executable
            open_browser: Whether to show browser window
            config: Optional ScraperConfig for advanced settings
        """
        super().__init__(
            fb_account=fb_account, 
            fb_pwd=fb_pwd, 
            driver_path=driver_path,
            open_browser=open_browser
        )
        self.config = config or create_config()

    def check_progress(self, days_limit: int = 61, display_progress:bool=True):
        """Check the published date of collected posts"""
        driver_requests = self.page_optional.driver.requests
        tmp_creation_array = []
        # 取得當前頁面最底部貼文
        for i in range(len(driver_requests)-1, -1, -1):
            req = driver_requests[i]
            req_response, req_url = req.response, req.url
            body_out = self.requests_parser.get_graphql_body_content(
                req_response=req_response, req_url=req_url)

            if body_out:
                for each_body in body_out:
                    json_data = json.loads(each_body)
                    try:
                        each_res = json_data['data']['node'].copy()
                        each_feedback = find_feedback_with_subscription_target_id(
                            each_res)
                        if each_feedback:
                            creation_time = find_creation(json_data)
                            tmp_creation_array.append(int(creation_time))
                    except Exception as e: # 可以直接略過, 表示此graphql內容並非貼文
                        pass
        diff_days = days_difference_from_now(
            tmp_creation_array=tmp_creation_array)
        if self.pre_diff_days == diff_days:
            self.counts_of_same_diff_days += 1
        else:
            self.counts_of_same_diff_days = 0
        self.pre_diff_days = max(diff_days, self.pre_diff_days)
        if display_progress:
            print(f"To access posts acquired within the past {self.pre_diff_days} days.") # 已取得n日內貼文
        return is_date_exceed_limit(max_days_ago=diff_days, days_limit=days_limit)
    
    def get_profile_feed(self, dict_in:dict={"data-pagelet": "ProfileTilesFeed_0"}):
        time.sleep(2)
        page_source = (self.page_optional.driver.page_source)
        soup = BeautifulSoup(page_source, "html.parser")
        target_div = soup.find("div", dict_in)
        if target_div:
            texts = target_div.find_all(text=True)
        return texts[2::]
    
    def get_plugin_page_followers(self, fb_username_or_userid):
        """透過嵌入式貼文取得粉絲專頁追蹤人數"""
        plugin_page_url = f"https://www.facebook.com/plugins/page.php?href=https%3A%2F%2Fwww.facebook.com%2F{fb_username_or_userid}&tabs=timeline&width=340&height=500&small_header=false&adapt_container_width=true&hide_cover=false&show_facepile=true&appId&locale=en_us"
        plugin_response = requests.get(url=plugin_page_url)
        plugin_soup = BeautifulSoup(plugin_response.text, "html.parser")
        plugin_soup = plugin_soup.find("div", class_="_1drq")
        if not plugin_soup:
            return plugin_soup
        return plugin_soup.text
    
    def format_data(self, res_in, fb_username_or_userid, new_reactions):
        """
        Format basic post data into a list of dictionaries.
        
        This is the original format_data method, preserved for backward compatibility.
        """
        final_res = pd.json_normalize(res_in)
        final_res['context'] = self.requests_parser.context_list
        final_res['username_or_userid'] = fb_username_or_userid
        final_res['owing_profile'] = self.requests_parser.owning_profile
        final_res['sub_reactions'] = new_reactions
        final_res['post_url'] = "https://www.facebook.com/" + final_res['post_id']
        final_res['time'] = self.requests_parser.creation_list
        final_res['published_date'] = pd.to_datetime(final_res['time'], unit='s')
        final_res['published_date2'] = final_res['published_date'].dt.strftime('%Y-%m-%d')
        final_res = final_res[[
            'post_id',
            'post_url',
            'username_or_userid',
            'owing_profile',
            'published_date',
            'published_date2',
            'time',
            'reaction_count.count',
            'comment_rendering_instance.comments.total_count',
            'share_count.count',
            'sub_reactions',
            'context',
            'video_view_count',
        ]].to_dict(orient="records")
        filtered_post_id = []
        filtered_data = []
        for each_data in list(final_res):
            if each_data["post_id"] not in filtered_post_id:
                filtered_data.append(each_data)
                filtered_post_id.append(each_data["post_id"])
        return filtered_data

    def format_data_extended(
        self, 
        res_in: List[Dict], 
        fb_username_or_userid: str, 
        new_reactions: List[Dict],
        include_attachments: bool = True,
        include_location: bool = True,
        include_comments: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Format post data with extended information (attachments, location, comments).
        
        This method returns richer post data conforming to the new schema while
        maintaining backward compatibility with the original format.
        
        Args:
            res_in: List of raw post data from collect_posts_extended()
            fb_username_or_userid: The user/page ID being scraped
            new_reactions: Processed reaction breakdown list
            include_attachments: Whether to include attachment data
            include_location: Whether to include location data
            include_comments: Whether to include comment data
            
        Returns:
            List of post dictionaries with extended data
        """
        final_res = pd.json_normalize(res_in)
        final_res['context'] = self.requests_parser.context_list
        final_res['username_or_userid'] = fb_username_or_userid
        final_res['owing_profile'] = self.requests_parser.owning_profile
        final_res['sub_reactions'] = new_reactions
        final_res['post_url'] = "https://www.facebook.com/" + final_res['post_id']
        final_res['time'] = self.requests_parser.creation_list
        final_res['published_date'] = pd.to_datetime(final_res['time'], unit='s')
        final_res['published_date2'] = final_res['published_date'].dt.strftime('%Y-%m-%d')
        
        # Base columns (backward compatible)
        columns = [
            'post_id',
            'post_url',
            'username_or_userid',
            'owing_profile',
            'published_date',
            'published_date2',
            'time',
            'reaction_count.count',
            'comment_rendering_instance.comments.total_count',
            'share_count.count',
            'sub_reactions',
            'context',
            'video_view_count',
        ]
        
        # Add extended data columns if available
        if include_attachments and 'attachments' in final_res.columns:
            columns.append('attachments')
        else:
            final_res['attachments'] = self.requests_parser.attachments_list
            if include_attachments:
                columns.append('attachments')
        
        if include_location and 'location' in final_res.columns:
            columns.append('location')
        else:
            final_res['location'] = self.requests_parser.locations_list
            if include_location:
                columns.append('location')
        
        if include_comments and 'comments' in final_res.columns:
            columns.append('comments')
        else:
            final_res['comments'] = self.requests_parser.comments_list
            if include_comments:
                columns.append('comments')
        
        # Filter to only existing columns
        available_columns = [c for c in columns if c in final_res.columns]
        final_res = final_res[available_columns].to_dict(orient="records")
        
        # Deduplicate by post_id
        filtered_post_id = []
        filtered_data = []
        for each_data in list(final_res):
            if each_data["post_id"] not in filtered_post_id:
                filtered_data.append(each_data)
                filtered_post_id.append(each_data["post_id"])
        
        return filtered_data

    def process_reactions(self, res_in):
        reactions_out = []
        for each_res in res_in:
            each_reactions = each_res['top_reactions']['edges']
            processed_reactions = self.requests_parser.process_reactions(
                reactions_in=each_reactions)
            reactions_out.append(processed_reactions)
        return reactions_out
    
    def get_init_payload(self):
        requests_list = self.page_optional.driver.requests
        for req in requests_list:
            if req.url == "https://www.facebook.com/api/graphql/":
                payload = req.body.decode('utf-8')  # 解碼成字串
                break
        first_payload = self.requests_parser.extract_first_payload(payload=payload)
        return first_payload


    def get_user_posts(self, fb_username_or_userid: str, days_limit: int = 61, display_progress:bool=True) -> dict:
        url = f"https://www.facebook.com/{fb_username_or_userid}?locale=en_us" # 建立完整user連結
        self.page_optional.load_next_page(url=url, clear_limit=20)# driver 跳至該連結
        self.page_optional.load_next_page(url=url, clear_limit=20)# 徹底清除requests避免參雜上一用戶資料
        self.requests_parser._clean_res() # 清空所有用於儲存結果的array
        self._set_container() # 清空用於儲存貼文資訊的array
        self._set_stop_point() # 設置/重置停止條件 | 停止條件: 瀏覽器無法往下取得更多貼文(n次) or 已取得目標天數內貼文

        # If you did not login, click X button
        if self.fb_account == None:
            self.page_optional.click_reject_login_button()
            time.sleep(2)
            self.page_optional.scroll_window_with_parameter("4000")
            for _ in range(30):
                try:
                    init_payload = self.get_init_payload()
                    payload_variables = init_payload.get("variables")
                    user_id = str(payload_variables["id"])
                    doc_id = str(init_payload.get("doc_id"))
                    print("Collect posts wihout loggin in.")
                    break
                except Exception as e:
                    print("Wait 1 second to load page")
                    time.sleep(1)

        # Get profile information
        try:
            if self.fb_account == None:
                profile_feed = self.get_profile_feed(dict_in={"class": "xieb3on"})
            else:
                profile_feed = self.get_profile_feed()

        except Exception as e:
            try:
                if self.fb_account != None:
                    profile_feed = self.get_profile_feed(dict_in={"class": "xieb3on"})
                else:
                    profile_feed = self.get_profile_feed()
                    
            except Exception as e:
                print("Collect profile info failed, profile info will be empty array.")
                profile_feed = []

        if "Page" in profile_feed:
            followers = self.get_plugin_page_followers(fb_username_or_userid=fb_username_or_userid)
            if followers: profile_feed.append(followers)
          
        # collect data without login  
        if self.fb_account == None:
            res = self.requests_flow(doc_id = doc_id, fb_username_or_userid=user_id, days_limit=days_limit, profile_feed=profile_feed, display_progress=display_progress)
            return res

        # Scroll page
        # print("-------------------- Another execute process is started.......... --------------------")
        counts_of_round = 0
        for _ in range(1000): # max rounds of scrolling page
            self.page_optional.scroll_window()
            if counts_of_round >= 5:  # Check progress every 5 times you scroll the page
                if display_progress:
                    print("Check spider progress..")
                if self.check_progress(days_limit=days_limit,display_progress=display_progress):
                    break
                # If you find that the published dates 
                # of the collected posts are on the same day five times in a row, 
                # it may mean that the page has scrolled to the bottom.
                elif self.counts_of_same_diff_days >= 5:
                    break
                else:
                    counts_of_round = 0

            counts_of_round += 1
            pause(0.7)

        # Collect data, extract graphql from driver requests.
        driver_requests = self.page_optional.driver.requests
        for req in driver_requests:
            req_response, req_url = req.response, req.url
            body_out = self.requests_parser.get_graphql_body_content(
                req_response=req_response, req_url=req_url)
            if body_out:
                self.requests_parser.parse_body(body_content=body_out)
        res_out = self.requests_parser.collect_posts()
        new_reactions = self.process_reactions(res_in=res_out)

        # 建立result
        final_res = self.format_data(
            res_in=res_out, 
            fb_username_or_userid=fb_username_or_userid, 
            new_reactions=new_reactions
        )
        return {
            "fb_username_or_userid": fb_username_or_userid,
            "profile": profile_feed,
            "data": final_res,
        }
        
    def requests_flow(self, doc_id:str, fb_username_or_userid:str, days_limit:int, profile_feed:list, display_progress=True):
        """
        Fetch more posts from a user's Facebook profile using the requests module.

        Flow:
            1. Get the document ID of the target Facebook profile.
            2. Use the requests module to fetch data from the profile.
            3. Continuously fetch data by checking for new posts until the specified days limit is reached.

        Args:
            doc_id (str): The document ID of the target Facebook account.
            fb_username_or_userid (str): The Facebook username or user ID of the target account.
            days_limit (int): The number of days for which to fetch posts (limits the time range of retrieved posts).
            profile_feed (list): A list containing the posts retrieved from the target profile.

        Helper Functions:
            1. get_before_time:
                Retrieves Facebook posts from a specified time period before the current date.

            2. get_payload:
                Prepares the payload for the next round of requests to the server.

            3. get_next_page_status:
                Checks whether the target Facebook user has more posts available for retrieval.

            4. compare_timestamp:
                Verifies whether a retrieved post falls within the specified time period for collection.
        """

        url = "https://www.facebook.com/api/graphql/"
        before_time = get_before_time()
        loop_limit = 5000
        is_first_time = True
        # Extract data
        for i in range(loop_limit):
            if is_first_time:
                payload_in = get_payload(
                    doc_id_in=doc_id, 
                    id_in=fb_username_or_userid, 
                    before_time=before_time
                )
                is_first_time = False
                
            # if not the first tiime send request, use function 'get_next_payload' for extracting end cursor to scrape next round
            elif not is_first_time:
                next_cursor = get_next_cursor(body_content_in=body_content)
                payload_in = get_next_payload(
                    doc_id_in=doc_id, 
                    id_in=fb_username_or_userid, 
                    before_time=before_time, # input before_time
                    cursor_in=next_cursor
                )
            
            response = requests.post(
                url=url, 
                data=payload_in,
            )
            body = response.content
            decoded_body = body.decode("utf-8")
            body_content = decoded_body.split("\n")
            self.requests_parser.parse_body(body_content=body_content)

            # Check progress
            next_page_status = get_next_page_status(body_content=body_content)
            
            before_time = str(self.requests_parser.creation_list[-1])
            if not next_page_status:
                print("There are no more posts.")
                break
            
            # date_object = int(datetime.strptime(before_time, "%Y-%m-%d"))
            if compare_timestamp(timestamp=int(before_time), days_limit=days_limit, display_progress=display_progress):
                print(f"The scraper has successfully retrieved posts from the past {str(days_limit)} days.")
                break

        res_out = self.requests_parser.collect_posts()
        new_reactions = self.process_reactions(res_in=res_out)
        # create result
        final_res = self.format_data(
            res_in=res_out, 
            fb_username_or_userid=fb_username_or_userid, 
            new_reactions=new_reactions
        )
        return {
            "fb_username_or_userid": fb_username_or_userid,
            "profile": profile_feed,
            "data": final_res,
        }

    # ==========================================================================
    # NEW EXTENDED API METHODS
    # ==========================================================================
    
    def get_post_detail(
        self,
        post_id_or_url: str,
        detail_level: str = "full",
        use_html_fallback: bool = True,
        comments_limit: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Get detailed information about a single Facebook post.
        
        This method fetches comprehensive data for a specific post including:
        - Full text content
        - All attachments (images, videos, links)
        - Location/check-in information
        - Reaction breakdown
        - Comments (optional, based on detail_level)
        
        The method uses GraphQL as the primary data source and falls back to
        HTML parsing if GraphQL fails and use_html_fallback is True.
        
        Args:
            post_id_or_url: Either a Facebook post ID (numeric string) or
                full post URL
            detail_level: "summary" for basic data, "full" for complete data
                including comments
            use_html_fallback: Whether to try HTML parsing if GraphQL fails
            comments_limit: Maximum number of comments to fetch (None for all,
                or use config default)
                
        Returns:
            Dictionary with post data conforming to schema:
            {
                "success": bool,
                "source": "graphql" | "html_fallback",
                "data": {
                    "post_id": str,
                    "post_url": str,
                    "author": {...},
                    "text": str,
                    "created_at": str,
                    "timestamp": int,
                    "location": {...} | None,
                    "attachments": [...],
                    "reactions_total": int,
                    "reactions_breakdown": {...},
                    "comments_count": int,
                    "shares_count": int,
                    "comments": [...] (if detail_level="full"),
                },
                "error": str | None
            }
        """
        # Normalize input
        if post_id_or_url.startswith('http'):
            post_id = extract_post_id_from_url(post_id_or_url)
            post_url = post_id_or_url
        else:
            post_id = post_id_or_url
            post_url = f"https://www.facebook.com/{post_id}"
        
        if not post_id:
            return {
                "success": False,
                "source": "none",
                "data": None,
                "error": "Could not extract post ID from input"
            }
        
        # Determine comments limit
        if comments_limit is None:
            comments_limit = self.config.comments_limit_per_post if detail_level == "full" else 0
        
        # Try GraphQL first
        try:
            result = self._get_post_detail_graphql(
                post_id=post_id,
                post_url=post_url,
                detail_level=detail_level,
                comments_limit=comments_limit
            )
            if result and result.get("success"):
                return result
        except Exception as e:
            logger.warning(f"GraphQL extraction failed for post {post_id}: {e}")
        
        # Fall back to HTML if enabled
        if use_html_fallback and self.config.use_html_fallback:
            try:
                result = self._get_post_detail_html_fallback(
                    post_id=post_id,
                    post_url=post_url,
                    comments_limit=comments_limit
                )
                if result and result.get("success"):
                    return result
            except Exception as e:
                logger.warning(f"HTML fallback failed for post {post_id}: {e}")
        
        return {
            "success": False,
            "source": "none",
            "data": None,
            "error": "Failed to extract post data from both GraphQL and HTML"
        }
    
    def _get_post_detail_graphql(
        self,
        post_id: str,
        post_url: str,
        detail_level: str,
        comments_limit: int
    ) -> Optional[Dict[str, Any]]:
        """
        Extract post details using GraphQL from browser network traffic.
        
        Args:
            post_id: The post ID
            post_url: Full URL to the post
            detail_level: "summary" or "full"
            comments_limit: Max comments to extract
            
        Returns:
            Result dictionary or None if extraction fails
        """
        # Navigate to post URL
        self.page_optional.load_next_page(url=post_url, clear_limit=10)
        
        # Handle login popup if not logged in
        if self.fb_account is None:
            self.page_optional.click_reject_login_button()
            time.sleep(2)
        
        # Scroll to trigger content loading
        self.page_optional.scroll_window_with_parameter("1000")
        time.sleep(2)
        
        # Clear and prepare parser
        self.requests_parser._clean_res()
        
        # Collect GraphQL requests
        driver_requests = self.page_optional.driver.requests
        found_post = False
        
        for req in driver_requests:
            req_response, req_url = req.response, req.url
            body_out = self.requests_parser.get_graphql_body_content(
                req_response=req_response, req_url=req_url
            )
            
            if body_out:
                # Parse with extended data extraction
                if detail_level == "full":
                    self.requests_parser.parse_body_with_comments(
                        body_content=body_out,
                        comments_limit=comments_limit
                    )
                else:
                    self.requests_parser.parse_body(
                        body_content=body_out,
                        extract_extended=True
                    )
                
                # Check if we found the target post
                for i, feedback in enumerate(self.requests_parser.feedback_list):
                    if feedback.get('subscription_target_id') == post_id:
                        found_post = True
                        break
        
        if not found_post and len(self.requests_parser.feedback_list) == 0:
            return None
        
        # Collect and format data
        res_out = self.requests_parser.collect_posts_extended()
        
        # Find the specific post
        target_post = None
        target_index = 0
        for i, post in enumerate(res_out):
            if post.get('post_id') == post_id or not found_post:
                target_post = post
                target_index = i
                break
        
        if not target_post:
            target_post = res_out[0] if res_out else None
        
        if not target_post:
            return None
        
        # Build result
        new_reactions = self.process_reactions(res_in=[target_post])
        
        post_data = {
            "post_id": target_post.get('post_id', post_id),
            "post_url": post_url,
            "text": self.requests_parser.context_list[target_index] if target_index < len(self.requests_parser.context_list) else None,
            "timestamp": self.requests_parser.creation_list[target_index] if target_index < len(self.requests_parser.creation_list) else None,
            "reactions_total": target_post.get('reaction_count', {}).get('count', 0),
            "reactions_breakdown": new_reactions[0] if new_reactions else {},
            "comments_count": target_post.get('comment_rendering_instance', {}).get('comments', {}).get('total_count', 0),
            "shares_count": target_post.get('share_count', {}).get('count', 0),
            "video_view_count": target_post.get('video_view_count'),
        }
        
        # Add owning profile as author
        if target_index < len(self.requests_parser.owning_profile):
            owning = self.requests_parser.owning_profile[target_index]
            if owning:
                post_data["author"] = {
                    "id": owning.get('id'),
                    "name": owning.get('name'),
                    "typename": owning.get('__typename'),
                }
        post_data["owning_profile"] = self.requests_parser.owning_profile[target_index] if target_index < len(self.requests_parser.owning_profile) else None
        
        # Add timestamp formatting
        if post_data.get("timestamp"):
            from datetime import datetime
            ts = post_data["timestamp"]
            post_data["created_at"] = datetime.fromtimestamp(ts).isoformat()
            post_data["published_date"] = datetime.fromtimestamp(ts).strftime('%Y-%m-%d')
        
        # Add extended data
        post_data["attachments"] = target_post.get('attachments', [])
        post_data["location"] = target_post.get('location')
        
        if detail_level == "full":
            post_data["comments"] = target_post.get('comments', [])
        
        # Save raw GraphQL if configured
        if self.config.log_raw_graphql:
            self.requests_parser.save_raw_graphql(
                self.config.raw_graphql_dir,
                post_id=post_id
            )
        
        return {
            "success": True,
            "source": "graphql",
            "data": post_data,
            "error": None
        }
    
    def _get_post_detail_html_fallback(
        self,
        post_id: str,
        post_url: str,
        comments_limit: int
    ) -> Optional[Dict[str, Any]]:
        """
        Extract post details by parsing HTML (fallback when GraphQL fails).
        
        Args:
            post_id: The post ID
            post_url: Full URL to the post
            comments_limit: Max comments to extract
            
        Returns:
            Result dictionary or None if extraction fails
        """
        from fb_graphql_scraper.utils.html_fallback import HtmlFallbackParser
        
        # Get page source
        html_content = self.page_optional.driver.page_source
        
        # Parse using HTML fallback
        parser = HtmlFallbackParser()
        post_data = parser.parse_post_from_html(html_content, post_url)
        
        if not post_data:
            return None
        
        # Ensure post_id is set
        if not post_data.get("post_id"):
            post_data["post_id"] = post_id
        if not post_data.get("post_url"):
            post_data["post_url"] = post_url
        
        # Extract comments if available
        if comments_limit and comments_limit > 0:
            comments = parser.parse_comments_from_html(html_content, limit=comments_limit)
            post_data["comments"] = comments
        
        return {
            "success": True,
            "source": "html_fallback",
            "data": post_data,
            "error": None
        }
    
    def get_user_posts_extended(
        self,
        fb_username_or_userid: str,
        days_limit: int = 61,
        detail_level: str = "summary",
        display_progress: bool = True,
        max_posts: Optional[int] = None,
        include_attachments: bool = True,
        include_location: bool = True,
        include_comments: bool = False,
        comments_limit: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Get posts from a user profile with extended data.
        
        This is an enhanced version of get_user_posts that includes:
        - Attachments (images, videos, links)
        - Location/check-in data
        - Optionally, comments
        
        Args:
            fb_username_or_userid: Facebook username or user ID
            days_limit: Number of days of posts to fetch
            detail_level: "summary" for basic data, "full" for complete data
            display_progress: Whether to show progress messages
            max_posts: Maximum number of posts to fetch (None for no limit)
            include_attachments: Whether to extract attachment info
            include_location: Whether to extract location info
            include_comments: Whether to extract comments
            comments_limit: Max comments per post (uses config default if None)
            
        Returns:
            Dictionary with profile and post data:
            {
                "fb_username_or_userid": str,
                "profile": [...],
                "data": [
                    {
                        "post_id": str,
                        "post_url": str,
                        "text": str,
                        "attachments": [...],
                        "location": {...},
                        ...
                    },
                    ...
                ]
            }
        """
        # Use config defaults if not specified
        if max_posts is None:
            max_posts = self.config.max_posts_per_profile
        if comments_limit is None:
            comments_limit = self.config.comments_limit_per_post
        
        # Determine if we should include comments based on detail_level
        if detail_level == "full" and include_comments is False:
            include_comments = self.config.fetch_comments
        
        url = f"https://www.facebook.com/{fb_username_or_userid}?locale={self.config.locale}"
        self.page_optional.load_next_page(url=url, clear_limit=20)
        self.page_optional.load_next_page(url=url, clear_limit=20)
        self.requests_parser._clean_res()
        self._set_container()
        self._set_stop_point()

        # Handle login popup
        if self.fb_account is None:
            self.page_optional.click_reject_login_button()
            time.sleep(2)
            self.page_optional.scroll_window_with_parameter("4000")
            for _ in range(30):
                try:
                    init_payload = self.get_init_payload()
                    payload_variables = init_payload.get("variables")
                    user_id = str(payload_variables["id"])
                    doc_id = str(init_payload.get("doc_id"))
                    if display_progress:
                        print("Collecting posts without logging in (extended mode).")
                    break
                except Exception as e:
                    time.sleep(1)

        # Get profile information
        try:
            if self.fb_account is None:
                profile_feed = self.get_profile_feed(dict_in={"class": "xieb3on"})
            else:
                profile_feed = self.get_profile_feed()
        except Exception as e:
            try:
                if self.fb_account is not None:
                    profile_feed = self.get_profile_feed(dict_in={"class": "xieb3on"})
                else:
                    profile_feed = self.get_profile_feed()
            except Exception as e:
                profile_feed = []

        if "Page" in profile_feed:
            followers = self.get_plugin_page_followers(fb_username_or_userid=fb_username_or_userid)
            if followers:
                profile_feed.append(followers)

        # Use requests flow for non-logged-in scraping
        if self.fb_account is None:
            res = self._requests_flow_extended(
                doc_id=doc_id,
                fb_username_or_userid=user_id,
                days_limit=days_limit,
                profile_feed=profile_feed,
                display_progress=display_progress,
                max_posts=max_posts,
                include_comments=include_comments,
                comments_limit=comments_limit
            )
            return res

        # Scroll-based scraping for logged-in mode
        counts_of_round = 0
        posts_collected = 0
        
        for _ in range(1000):
            self.page_optional.scroll_window()
            
            if counts_of_round >= 5:
                if display_progress:
                    print("Check spider progress..")
                if self.check_progress(days_limit=days_limit, display_progress=display_progress):
                    break
                if self.counts_of_same_diff_days >= 5:
                    break
                counts_of_round = 0
            
            # Check max posts limit
            if max_posts and posts_collected >= max_posts:
                if display_progress:
                    print(f"Reached max posts limit: {max_posts}")
                break

            counts_of_round += 1
            pause(self.config.sleep_between_requests)

        # Collect data with extended extraction
        driver_requests = self.page_optional.driver.requests
        for req in driver_requests:
            req_response, req_url = req.response, req.url
            body_out = self.requests_parser.get_graphql_body_content(
                req_response=req_response, req_url=req_url
            )
            if body_out:
                if include_comments:
                    self.requests_parser.parse_body_with_comments(
                        body_content=body_out,
                        comments_limit=comments_limit
                    )
                else:
                    self.requests_parser.parse_body(
                        body_content=body_out,
                        extract_extended=True
                    )
        
        res_out = self.requests_parser.collect_posts_extended()
        new_reactions = self.process_reactions(res_in=res_out)

        # Format with extended data
        final_res = self.format_data_extended(
            res_in=res_out,
            fb_username_or_userid=fb_username_or_userid,
            new_reactions=new_reactions,
            include_attachments=include_attachments,
            include_location=include_location,
            include_comments=include_comments
        )
        
        # Apply max posts limit
        if max_posts and len(final_res) > max_posts:
            final_res = final_res[:max_posts]
        
        # Save raw GraphQL if configured
        if self.config.log_raw_graphql:
            self.requests_parser.save_raw_graphql(
                self.config.raw_graphql_dir,
                post_id=fb_username_or_userid
            )
        
        return {
            "fb_username_or_userid": fb_username_or_userid,
            "profile": profile_feed,
            "data": final_res,
        }
    
    def _requests_flow_extended(
        self,
        doc_id: str,
        fb_username_or_userid: str,
        days_limit: int,
        profile_feed: list,
        display_progress: bool = True,
        max_posts: Optional[int] = None,
        include_comments: bool = False,
        comments_limit: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Extended requests flow with attachment, location, and comment extraction.
        """
        url = "https://www.facebook.com/api/graphql/"
        before_time = get_before_time()
        loop_limit = 5000
        is_first_time = True
        
        for i in range(loop_limit):
            if is_first_time:
                payload_in = get_payload(
                    doc_id_in=doc_id,
                    id_in=fb_username_or_userid,
                    before_time=before_time
                )
                is_first_time = False
            else:
                next_cursor = get_next_cursor(body_content_in=body_content)
                payload_in = get_next_payload(
                    doc_id_in=doc_id,
                    id_in=fb_username_or_userid,
                    before_time=before_time,
                    cursor_in=next_cursor
                )
            
            response = requests.post(url=url, data=payload_in)
            body = response.content
            decoded_body = body.decode("utf-8")
            body_content = decoded_body.split("\n")
            
            # Parse with extended data
            if include_comments:
                self.requests_parser.parse_body_with_comments(
                    body_content=body_content,
                    comments_limit=comments_limit
                )
            else:
                self.requests_parser.parse_body(
                    body_content=body_content,
                    extract_extended=True
                )

            # Check progress
            next_page_status = get_next_page_status(body_content=body_content)
            
            before_time = str(self.requests_parser.creation_list[-1]) if self.requests_parser.creation_list else before_time
            
            if not next_page_status:
                if display_progress:
                    print("There are no more posts.")
                break
            
            if compare_timestamp(timestamp=int(before_time), days_limit=days_limit, display_progress=display_progress):
                if display_progress:
                    print(f"The scraper has successfully retrieved posts from the past {str(days_limit)} days.")
                break
            
            # Check max posts limit
            if max_posts and len(self.requests_parser.feedback_list) >= max_posts:
                if display_progress:
                    print(f"Reached max posts limit: {max_posts}")
                break
            
            # Rate limiting
            time.sleep(self.config.sleep_between_requests)

        res_out = self.requests_parser.collect_posts_extended()
        new_reactions = self.process_reactions(res_in=res_out)
        
        final_res = self.format_data_extended(
            res_in=res_out,
            fb_username_or_userid=fb_username_or_userid,
            new_reactions=new_reactions,
            include_attachments=True,
            include_location=True,
            include_comments=include_comments
        )
        
        # Apply max posts limit
        if max_posts and len(final_res) > max_posts:
            final_res = final_res[:max_posts]
        
        return {
            "fb_username_or_userid": fb_username_or_userid,
            "profile": profile_feed,
            "data": final_res,
        }
    
    def close(self):
        """Close the browser and cleanup resources."""
        try:
            self.page_optional.quit_driver()
        except:
            try:
                self.page_optional.close_driver()
            except:
                pass