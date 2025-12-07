# -*- coding: utf-8 -*-
import pandas as pd
from seleniumwire.utils import decode
import json
import os
from typing import List, Dict, Any, Optional
from urllib.parse import parse_qs, unquote
from fb_graphql_scraper.utils.utils import *


class RequestsParser(object):
    """
    Parser for extracting post data from Facebook GraphQL responses.
    
    This class handles parsing of GraphQL API responses captured from
    browser network requests, extracting post content, reactions,
    comments, attachments, and location data.
    
    Attributes:
        driver: Selenium WebDriver instance
        reaction_names: List of reaction names in Traditional Chinese
        en_reaction_names: List of reaction names in English
        story_nodes: List of raw story node JSON for debugging/further processing
    """
    
    def __init__(self, driver) -> None:
        self.driver = driver
        self.reaction_names = ["讚", "哈", "怒", "大心", "加油", "哇", "嗚"]
        self.en_reaction_names = ["like", "haha", "angry", "love", "care", "sorry", "wow"]
        self._clean_res()

    def get_graphql_body_content(self, req_response, req_url):
        target_url = "https://www.facebook.com/api/graphql/"
        if req_response and req_url == target_url:
            response = req_response
            body = decode(response.body, response.headers.get(
                'Content-Encoding', 'identity'))
            body_content = body.decode("utf-8").split("\n")
            return body_content
        return None
    
    def _clean_res(self):
        """Reset all result containers."""
        self.res_new = []
        self.feedback_list = []
        self.context_list = []
        self.creation_list = []
        self.author_id_list = []
        self.author_id_list2 = []
        self.owning_profile = []
        # New: store raw story nodes for extended data extraction
        self.story_nodes = []
        # New: store extracted attachments, locations, comments per post
        self.attachments_list = []
        self.locations_list = []
        self.comments_list = []

    def parse_body(self, body_content: List[str], extract_extended: bool = True):
        """
        Parse GraphQL response body and extract post data.
        
        Args:
            body_content: List of JSON strings from the response
            extract_extended: Whether to extract attachments, location, comments
        """
        for each_body in body_content:
            try:
                json_data = json.loads(each_body)
            except json.JSONDecodeError:
                continue
                
            self.res_new.append(json_data)
            
            try:
                each_res = json_data['data']['node'].copy()
                each_feedback = find_feedback_with_subscription_target_id(each_res)
                
                if each_feedback:
                    self.feedback_list.append(each_feedback)
                    
                    # Extract message text
                    message_text = find_message_text(json_data)
                    self.context_list.append(message_text if message_text else None)
                    
                    # Extract creation time
                    creation_time = find_creation(json_data)
                    if creation_time:
                        self.creation_list.append(creation_time)
                    
                    # Extract owning profile
                    owing_profile = find_owning_profile(json_data)
                    self.owning_profile.append(owing_profile)
                    
                    # NEW: Store raw story node for extended processing
                    story_node = find_story_node(json_data)
                    self.story_nodes.append(story_node if story_node else each_res)
                    
                    # NEW: Extract extended data if enabled
                    if extract_extended:
                        # Extract attachments
                        attachments = find_attachments(each_res)
                        self.attachments_list.append(attachments)
                        
                        # Extract location
                        location = find_location(each_res)
                        self.locations_list.append(location)
                        
                        # Note: Comments are extracted on-demand to avoid overhead
                        # Initial extraction is deferred
                        self.comments_list.append(None)
                    else:
                        self.attachments_list.append([])
                        self.locations_list.append(None)
                        self.comments_list.append(None)

            except Exception as e:
                # Skip non-post GraphQL responses silently
                pass

    def parse_body_with_comments(self, body_content: List[str], comments_limit: Optional[int] = 10):
        """
        Parse GraphQL response body with full comment extraction.
        
        Args:
            body_content: List of JSON strings from the response
            comments_limit: Maximum comments to extract per post (None for all)
        """
        for each_body in body_content:
            try:
                json_data = json.loads(each_body)
            except json.JSONDecodeError:
                continue
                
            self.res_new.append(json_data)
            
            try:
                each_res = json_data['data']['node'].copy()
                each_feedback = find_feedback_with_subscription_target_id(each_res)
                
                if each_feedback:
                    self.feedback_list.append(each_feedback)
                    
                    message_text = find_message_text(json_data)
                    self.context_list.append(message_text if message_text else None)
                    
                    creation_time = find_creation(json_data)
                    if creation_time:
                        self.creation_list.append(creation_time)
                    
                    owing_profile = find_owning_profile(json_data)
                    self.owning_profile.append(owing_profile)
                    
                    story_node = find_story_node(json_data)
                    self.story_nodes.append(story_node if story_node else each_res)
                    
                    # Extract attachments
                    attachments = find_attachments(each_res)
                    self.attachments_list.append(attachments)
                    
                    # Extract location
                    location = find_location(each_res)
                    self.locations_list.append(location)
                    
                    # Extract comments
                    comments = find_comments(each_res, limit=comments_limit)
                    self.comments_list.append(comments)

            except Exception as e:
                pass

    def collect_posts(self) -> List[Dict[str, Any]]:
        """Collect parsed post data into a list of dictionaries."""
        res_out = []
        for each in self.feedback_list:
            res_out.append({
                "post_id": each['subscription_target_id'],
                "reaction_count": each['reaction_count'],
                "top_reactions": each['top_reactions'],
                "share_count": each['share_count'],
                "comment_rendering_instance": each['comment_rendering_instance'],
                "video_view_count": each['video_view_count']
            })
        return res_out

    def collect_posts_extended(self) -> List[Dict[str, Any]]:
        """
        Collect parsed post data with extended information.
        
        Returns:
            List of post dictionaries with attachments, location, and comments.
        """
        res_out = []
        for i, each in enumerate(self.feedback_list):
            post_data = {
                "post_id": each['subscription_target_id'],
                "reaction_count": each['reaction_count'],
                "top_reactions": each['top_reactions'],
                "share_count": each['share_count'],
                "comment_rendering_instance": each['comment_rendering_instance'],
                "video_view_count": each['video_view_count'],
            }
            
            # Add extended data
            if i < len(self.attachments_list):
                post_data["attachments"] = self.attachments_list[i]
            if i < len(self.locations_list):
                post_data["location"] = self.locations_list[i]
            if i < len(self.comments_list):
                post_data["comments"] = self.comments_list[i]
            if i < len(self.story_nodes):
                post_data["_story_node"] = self.story_nodes[i]
                
            res_out.append(post_data)
        return res_out

    def get_story_node(self, index: int) -> Optional[Dict[str, Any]]:
        """
        Get raw story node for a specific post index.
        
        Args:
            index: Index of the post
            
        Returns:
            Raw story node dictionary or None
        """
        if 0 <= index < len(self.story_nodes):
            return self.story_nodes[index]
        return None

    def save_raw_graphql(self, output_dir: str, post_id: str = None):
        """
        Save raw GraphQL responses to files for debugging.
        
        Args:
            output_dir: Directory to save files
            post_id: Optional post ID to filter/name files
        """
        os.makedirs(output_dir, exist_ok=True)
        
        timestamp = int(time.time())
        
        for i, json_data in enumerate(self.res_new):
            filename = f"graphql_{timestamp}_{i}"
            if post_id:
                filename = f"graphql_{post_id}_{i}"
            
            filepath = os.path.join(output_dir, f"{filename}.json")
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)

    def convert_res_to_df(self, res_in):
        df_res = pd.json_normalize(res_in)
        df_res = df_res[[
            'post_id',
            'reaction_count.count',
            'comment_rendering_instance.comments.total_count',
            'share_count.count',
            'top_reactions.edges',
            'video_view_count'
        ]]
        return df_res

    def process_reactions(self, reactions_in) -> dict:
        """Extract sub reaction value: 
        Args:
            reactions_in (_type_): _description_
        Returns:
            _dict_: {
                "like": value, 
                "haha": value, 
                "angry": value, 
                "love": value, 
                "care": value, 
                "sorry": value, 
                "wow": value
        }
        Note: 
        """
        reaction_hash = {}
        for each_react in reactions_in:
            reaction_hash[each_react['node']['localized_name']
                          ] = each_react['reaction_count']  # get reaction value
        return reaction_hash

    def extract_first_payload(self, payload:str):
        parsed_data = parse_qs(payload)
        decoded_data = {unquote(k): [unquote(v) for v in vals] for k, vals in parsed_data.items()} # 解碼 keys 和 values
        first_payload = {k: v[0] for k, v in decoded_data.items()} # 如果只需要第一個值作為字典中的單一值
        payload_variables = json.loads(first_payload['variables'])
        first_payload['variables'] = payload_variables
        return first_payload