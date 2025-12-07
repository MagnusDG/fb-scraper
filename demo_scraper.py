# -*- coding: utf-8 -*-
"""
Demo sử dụng Facebook GraphQL Scraper
"""

import sys
sys.path.insert(0, '/home/polimg/fb-scraper/facebook-graphql-scraper')

from fb_graphql_scraper import FacebookGraphqlScraper, create_config
import json

# ==============================================================================
# CẤU HÌNH - Thay đổi các giá trị này theo nhu cầu của bạn
# ==============================================================================

# Đường dẫn tới ChromeDriver - BẮT BUỘC phải thay đổi
DRIVER_PATH = "/path/to/chromedriver"  # <-- THAY ĐỔI ĐƯỜNG DẪN NÀY

# Target Facebook user/page
TARGET_USER = "love.yuweishao"  # Username hoặc User ID
# Hoặc dùng ID: TARGET_USER = "100044253168423"

# Số ngày posts muốn lấy
DAYS_LIMIT = 7

# ==============================================================================
# VÍ DỤ 1: Scrape cơ bản (không cần đăng nhập)
# ==============================================================================

def example_basic():
    """Scrape posts cơ bản - giống API cũ"""
    print("\n" + "="*60)
    print("VÍ DỤ 1: Scrape cơ bản")
    print("="*60)
    
    # Tạo scraper
    scraper = FacebookGraphqlScraper(
        driver_path=DRIVER_PATH,
        open_browser=False  # True nếu muốn xem browser
    )
    
    try:
        # Lấy posts
        result = scraper.get_user_posts(
            fb_username_or_userid=TARGET_USER,
            days_limit=DAYS_LIMIT,
            display_progress=True
        )
        
        # In kết quả
        print(f"\n✅ Đã thu thập {len(result['data'])} bài viết")
        print(f"Profile: {result.get('profile', [])[:3]}...")  # 3 dòng đầu profile
        
        # In chi tiết 3 bài đầu
        for i, post in enumerate(result['data'][:3], 1):
            print(f"\n--- Bài {i} ---")
            print(f"ID: {post['post_id']}")
            print(f"URL: {post['post_url']}")
            print(f"Ngày: {post.get('published_date2', 'N/A')}")
            print(f"Nội dung: {(post.get('context') or 'Không có')[:100]}...")
            print(f"Reactions: {post.get('reaction_count.count', 0)}")
            print(f"Comments: {post.get('comment_rendering_instance.comments.total_count', 0)}")
            print(f"Shares: {post.get('share_count.count', 0)}")
        
        # Lưu ra file JSON
        with open('basic_result.json', 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2, default=str)
        print(f"\n📁 Đã lưu kết quả vào basic_result.json")
        
        return result
        
    finally:
        # Đóng browser
        scraper.base_page.driver.quit()


# ==============================================================================
# VÍ DỤ 2: Scrape mở rộng (với attachments, location)
# ==============================================================================

def example_extended():
    """Scrape với dữ liệu mở rộng: hình ảnh, video, location"""
    print("\n" + "="*60)
    print("VÍ DỤ 2: Scrape mở rộng (attachments, location)")
    print("="*60)
    
    # Tạo config với các tính năng mở rộng
    config = create_config(
        fetch_attachments=True,      # Lấy hình ảnh, video, link
        fetch_location=True,         # Lấy vị trí check-in
        fetch_comments=False,        # Không lấy comments (nhanh hơn)
        sleep_between_requests=0.7,  # Delay giữa các request
        max_posts_per_profile=20,    # Giới hạn số posts
    )
    
    # Tạo scraper với config
    scraper = FacebookGraphqlScraper(
        driver_path=DRIVER_PATH,
        open_browser=False,
        config=config
    )
    
    try:
        # Lấy posts với dữ liệu mở rộng
        result = scraper.get_user_posts_extended(
            fb_username_or_userid=TARGET_USER,
            days_limit=DAYS_LIMIT,
            detail_level="summary",
            include_attachments=True,
            include_location=True,
            include_comments=False,
            max_posts=20
        )
        
        print(f"\n✅ Đã thu thập {len(result['data'])} bài viết với dữ liệu mở rộng")
        
        # In chi tiết
        for i, post in enumerate(result['data'][:3], 1):
            print(f"\n--- Bài {i} ---")
            print(f"ID: {post['post_id']}")
            print(f"Nội dung: {(post.get('context') or 'Không có')[:80]}...")
            
            # Attachments
            attachments = post.get('attachments', [])
            if attachments:
                print(f"Attachments ({len(attachments)}):")
                for att in attachments[:3]:
                    att_type = att.get('type', 'unknown')
                    att_url = att.get('url', 'N/A')[:60]
                    print(f"  - [{att_type}] {att_url}...")
            
            # Location
            location = post.get('location')
            if location:
                print(f"Location: {location.get('name', 'Unknown')}")
        
        # Lưu ra file
        with open('extended_result.json', 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2, default=str)
        print(f"\n📁 Đã lưu kết quả vào extended_result.json")
        
        return result
        
    finally:
        scraper.base_page.driver.quit()


# ==============================================================================
# VÍ DỤ 3: Lấy chi tiết 1 bài viết cụ thể
# ==============================================================================

def example_single_post():
    """Lấy chi tiết đầy đủ của 1 bài viết"""
    print("\n" + "="*60)
    print("VÍ DỤ 3: Chi tiết 1 bài viết")
    print("="*60)
    
    # URL hoặc ID của bài viết cần lấy
    POST_URL = "https://www.facebook.com/love.yuweishao/posts/1245565493595211"
    # Hoặc chỉ dùng ID: POST_ID = "1245565493595211"
    
    config = create_config(
        fetch_comments=True,
        comments_limit_per_post=30,
    )
    
    scraper = FacebookGraphqlScraper(
        driver_path=DRIVER_PATH,
        open_browser=False,
        config=config
    )
    
    try:
        result = scraper.get_post_detail(
            post_id_or_url=POST_URL,
            detail_level="full",
            use_html_fallback=True,
            comments_limit=30
        )
        
        if result['success']:
            post = result['data']
            print(f"\n✅ Lấy thành công từ: {result['source']}")
            print(f"Post ID: {post.get('post_id')}")
            print(f"Author: {post.get('author', {}).get('name', 'N/A')}")
            print(f"Text: {post.get('text', 'N/A')[:200]}...")
            print(f"Reactions: {post.get('reactions_total', 0)}")
            
            # Comments
            comments = post.get('comments', [])
            print(f"Comments ({len(comments)}):")
            for c in comments[:5]:
                author = c.get('author', {}).get('name', 'Unknown')
                text = c.get('text', '')[:50]
                print(f"  - {author}: {text}...")
            
            # Lưu
            with open('post_detail.json', 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2, default=str)
            print(f"\n📁 Đã lưu kết quả vào post_detail.json")
        else:
            print(f"❌ Lỗi: {result.get('error')}")
        
        return result
        
    finally:
        scraper.base_page.driver.quit()


# ==============================================================================
# VÍ DỤ 4: Scrape với đăng nhập (có thể thấy nhiều nội dung hơn)
# ==============================================================================

def example_with_login():
    """Scrape với đăng nhập Facebook account"""
    print("\n" + "="*60)
    print("VÍ DỤ 4: Scrape với đăng nhập")
    print("="*60)
    
    # ⚠️ CẢNH BÁO: Đăng nhập có thể khiến tài khoản bị hạn chế!
    FB_EMAIL = "your_email@example.com"  # <-- THAY ĐỔI
    FB_PASSWORD = "your_password"         # <-- THAY ĐỔI
    
    scraper = FacebookGraphqlScraper(
        fb_account=FB_EMAIL,
        fb_pwd=FB_PASSWORD,
        driver_path=DRIVER_PATH,
        open_browser=True  # Nên mở browser để xem quá trình đăng nhập
    )
    
    try:
        result = scraper.get_user_posts(
            fb_username_or_userid=TARGET_USER,
            days_limit=DAYS_LIMIT,
            display_progress=True
        )
        
        print(f"\n✅ Đã thu thập {len(result['data'])} bài viết (đăng nhập)")
        return result
        
    finally:
        scraper.base_page.driver.quit()


# ==============================================================================
# MAIN
# ==============================================================================

if __name__ == "__main__":
    print("="*60)
    print("FACEBOOK GRAPHQL SCRAPER - DEMO")
    print("="*60)
    
    print("""
Chọn ví dụ để chạy:
1. Scrape cơ bản (không đăng nhập)
2. Scrape mở rộng (attachments, location)
3. Chi tiết 1 bài viết
4. Scrape với đăng nhập
0. Thoát
    """)
    
    choice = input("Nhập lựa chọn (1-4): ").strip()
    
    if choice == "1":
        example_basic()
    elif choice == "2":
        example_extended()
    elif choice == "3":
        example_single_post()
    elif choice == "4":
        example_with_login()
    elif choice == "0":
        print("Thoát.")
    else:
        print("Lựa chọn không hợp lệ!")
    
    print("\n" + "="*60)
    print("HOÀN THÀNH!")
    print("="*60)
