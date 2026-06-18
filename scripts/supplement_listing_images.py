"""为所有房源添加网络图片（第二轮-补充模式）"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import create_app
from app.extensions import db
from app.models import Listing, ListingImage
import requests
from io import BytesIO
from PIL import Image
import time
from datetime import datetime

app = create_app('development')

# 更多免费房间图片URL
MORE_ROOM_IMAGES = [
    ("客厅-明亮宽敞", "https://images.unsplash.com/photo-1506439773649-6e0eb8cfb237?w=1920&q=85"),
    ("卧室-舒适温暖", "https://images.unsplash.com/photo-1631046252861-71d75e7726ae?w=1920&q=85"),
    ("厨房-现代设计", "https://images.unsplash.com/photo-1556909114-f6e7ad7d3136?w=1920&q=85"),
    ("居家-简约风", "https://images.unsplash.com/photo-1545457733-7b6b07c7e4d6?w=1920&q=85"),
    ("公寓-开放式", "https://images.unsplash.com/photo-1567521464027-f127ff144326?w=1920&q=85"),
    ("居室-温馨", "https://images.unsplash.com/photo-1552321554-5fefe8c9ef14?w=1920&q=85"),
    ("房间-亮堂", "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?w=1920&q=85"),
    ("套房-豪华", "https://images.unsplash.com/photo-1493857671505-72967e2e2760?w=1920&q=85"),
    ("空间-宽敞", "https://images.unsplash.com/photo-1455849318743-d233a0a92bbd?w=1920&q=85"),
    ("家居-现代", "https://images.unsplash.com/photo-1616977214287-1577a0a95cfc?w=1920&q=85"),
]

def download_image(url, max_retries=2):
    """下载图片"""
    for attempt in range(max_retries):
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return BytesIO(response.content)
        except:
            pass
        if attempt < max_retries - 1:
            time.sleep(1)
    return None

def process_and_save_image(image_data, listing_id, description, upload_folder):
    """处理和保存图片"""
    try:
        img = Image.open(image_data)
        if img.mode in ('RGBA', 'LA', 'P'):
            rgb_img = Image.new('RGB', img.size, (255, 255, 255))
            rgb_img.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
            img = rgb_img
        
        timestamp = int(datetime.now().timestamp())
        filename = f"{listing_id}_{timestamp}_{description.replace(' ', '_')}.jpg"
        
        file_path = os.path.join(upload_folder, filename)
        img.save(file_path, quality=85, optimize=True)
        
        thumb = img.copy()
        thumb.thumbnail((300, 200), Image.Resampling.LANCZOS)
        thumb_name = f"thumb_{filename}"
        thumb_path = os.path.join(upload_folder, thumb_name)
        thumb.save(thumb_path, quality=85, optimize=True)
        
        return filename
    except:
        return None

def add_images_to_listing(listing_id, num_images=3):
    """为房源添加图片"""
    with app.app_context():
        listing = Listing.query.filter_by(id=listing_id).first()
        if not listing:
            return False
        
        upload_folder = app.config['UPLOAD_FOLDER']
        os.makedirs(upload_folder, exist_ok=True)
        
        import random
        selected_images = random.sample(MORE_ROOM_IMAGES, min(num_images, len(MORE_ROOM_IMAGES)))
        
        success_count = 0
        for desc, url in selected_images:
            image_data = download_image(url)
            if not image_data:
                continue
            
            filename = process_and_save_image(image_data, listing_id, f"img{success_count+1}", upload_folder)
            if not filename:
                continue
            
            try:
                img_record = ListingImage(listing_id=listing_id, image_url=filename)
                db.session.add(img_record)
                db.session.commit()
                success_count += 1
                time.sleep(0.5)
            except:
                db.session.rollback()
        
        return success_count > 0

def main():
    """为所有房源补充图片"""
    with app.app_context():
        listings = Listing.query.filter_by(status='available').all()
        
        print("=" * 60)
        print("🎨 房源图片补充工具（第二轮）")
        print("=" * 60)
        
        listings_updated = 0
        total_added = 0
        
        for listing in listings:
            current_count = len(listing.images)
            if current_count >= 2:  # 已有足够图片
                continue
            
            need = 3 - current_count
            print(f"\n📝 补充 {listing.title}")
            print(f"   当前 {current_count} 张，需要 {need} 张...")
            
            if add_images_to_listing(listing.id, need):
                listings_updated += 1
                total_added += need
                print(f"   ✅ 已添加")
        
        print("\n" + "=" * 60)
        print(f"✅ 更新了 {listings_updated} 个房源")
        print("=" * 60)
        
        return 0

if __name__ == '__main__':
    sys.exit(main())
