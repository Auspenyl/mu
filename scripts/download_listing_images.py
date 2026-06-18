"""为现有房源下载并添加网络房间图片

使用 Unsplash 的免费房间/公寓图片，按照创意共享许可证授权
每张图片来自真实的房间照片集合，适合作为房源示例
"""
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

# 免费房间图片集URL（来自 Unsplash、支持免费使用）
# 格式：(描述, URL)
ROOM_IMAGES = [
    # 现代公寓客厅
    ("现代客厅-北欧风格", "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?w=1920&q=85"),
    ("现代客厅-简约", "https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=1920&q=85"),
    ("客厅-舒适沙发", "https://images.unsplash.com/photo-1567016432779-094461a60ff0?w=1920&q=85"),
    
    # 卧室
    ("现代卧室-简洁", "https://images.unsplash.com/photo-1505693314967-38190d9fea4d?w=1920&q=85"),
    ("卧室-温暖柔和", "https://images.unsplash.com/photo-1540932239986-310128078ceb?w=1920&q=85"),
    ("卧室-北欧风格", "https://images.unsplash.com/photo-1616594039964-ae9021eadecf?w=1920&q=85"),
    
    # 厨房/餐厅
    ("现代厨房-开放式", "https://images.unsplash.com/photo-1556909114-f6e7ad7d3136?w=1920&q=85"),
    ("厨房-简约现代", "https://images.unsplash.com/photo-1556909114-f6e7ad7d3136?w=1920&q=85"),
    ("餐厅-温馨", "https://images.unsplash.com/photo-1567521464027-f127ff144326?w=1920&q=85"),
    
    # 卫浴间
    ("现代浴室-简洁", "https://images.unsplash.com/photo-1552321554-5fefe8c9ef14?w=1920&q=85"),
    ("浴室-明亮", "https://images.unsplash.com/photo-1552329088-659ecac8d546?w=1920&q=85"),
    
    # 入户/玄关
    ("玄关-现代", "https://images.unsplash.com/photo-1516389339661-a6a8e25c6989?w=1920&q=85"),
    ("入户-简约", "https://images.unsplash.com/photo-1513694203232-c1c99a02f010?w=1920&q=85"),
    
    # 阳台/露台
    ("阳台-采光好", "https://images.unsplash.com/photo-1455849318743-d233a0a92bbd?w=1920&q=85"),
    ("露台-现代", "https://images.unsplash.com/photo-1616977214287-1577a0a95cfc?w=1920&q=85"),
]

def download_image(url, max_retries=3):
    """下载图片，带重试机制"""
    for attempt in range(max_retries):
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return BytesIO(response.content)
            else:
                print(f"  ⚠️  HTTP {response.status_code}，重试...")
        except requests.RequestException as e:
            print(f"  ⚠️  请求失败 ({attempt + 1}/{max_retries})：{e}")
            if attempt < max_retries - 1:
                time.sleep(2)  # 重试前等待
    return None

def process_and_save_image(image_data, listing_id, description, upload_folder):
    """处理图片（压缩和生成缩略图）并保存"""
    try:
        # 打开图片
        img = Image.open(image_data)
        
        # 确保是 RGB 格式（处理 RGBA）
        if img.mode in ('RGBA', 'LA', 'P'):
            rgb_img = Image.new('RGB', img.size, (255, 255, 255))
            rgb_img.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
            img = rgb_img
        
        # 生成唯一文件名
        timestamp = int(datetime.now().timestamp())
        filename = f"{listing_id}_{timestamp}_{description.replace(' ', '_')}.jpg"
        
        # 保存原图（自动压缩）
        file_path = os.path.join(upload_folder, filename)
        img.save(file_path, quality=85, optimize=True)
        original_size = os.path.getsize(file_path)
        
        # 生成缩略图
        thumb = img.copy()
        thumb.thumbnail((300, 200), Image.Resampling.LANCZOS)
        thumb_name = f"thumb_{filename}"
        thumb_path = os.path.join(upload_folder, thumb_name)
        thumb.save(thumb_path, quality=85, optimize=True)
        thumb_size = os.path.getsize(thumb_path)
        
        return filename, original_size, thumb_size
    except Exception as e:
        print(f"  ❌ 图片处理失败：{e}")
        return None, 0, 0

def add_images_to_listing(listing_id, num_images=4):
    """为指定房源添加多张网络图片"""
    with app.app_context():
        listing = Listing.query.get(listing_id)
        if not listing:
            print(f"❌ 房源 ID {listing_id} 不存在")
            return False
        
        print(f"\n🏠 房源：{listing.title} (ID: {listing_id})")
        print(f"📍 地址：{listing.address}")
        print(f"💰 租金：¥{listing.rent}/月")
        print(f"🖼️  准备下载 {num_images} 张图片...\n")
        
        upload_folder = app.config['UPLOAD_FOLDER']
        os.makedirs(upload_folder, exist_ok=True)
        
        # 随机选择图片
        import random
        selected_images = random.sample(ROOM_IMAGES, min(num_images, len(ROOM_IMAGES)))
        
        success_count = 0
        for i, (desc, url) in enumerate(selected_images, 1):
            print(f"  [{i}/{num_images}] 下载中：{desc}")
            
            # 下载图片
            image_data = download_image(url)
            if not image_data:
                print(f"    ❌ 下载失败，跳过")
                continue
            
            # 处理并保存
            filename, orig_size, thumb_size = process_and_save_image(
                image_data, listing_id, f"img{i}", upload_folder
            )
            
            if not filename:
                print(f"    ❌ 处理失败，跳过")
                continue
            
            # 保存到数据库
            try:
                img_record = ListingImage(listing_id=listing_id, image_url=filename)
                db.session.add(img_record)
                db.session.commit()
                print(f"    ✅ 已保存：{filename}")
                print(f"       原图：{orig_size / 1024:.1f}KB | 缩略图：{thumb_size / 1024:.1f}KB")
                success_count += 1
                time.sleep(1)  # 礼貌的网络延迟
            except Exception as e:
                print(f"    ❌ 数据库保存失败：{e}")
                db.session.rollback()
        
        print(f"\n✅ 已为房源添加 {success_count} 张图片")
        return success_count > 0

def main():
    """为所有房源添加图片"""
    with app.app_context():
        # 获取所有没有足够图片的房源
        listings = Listing.query.filter_by(status='available').all()
        
        if not listings:
            print("❌ 未找到上架房源")
            return 1
        
        print("=" * 60)
        print("🎨 房源图片库完善工具")
        print("=" * 60)
        
        total_images_added = 0
        for i, listing in enumerate(listings[:5], 1):  # 为前 5 个房源添加图片
            current_images = len(listing.images)
            target_images = 4 - current_images  # 目标 4 张
            
            if target_images <= 0:
                print(f"\n⏭️  房源 {i}/{len(listings)} - {listing.title}：已有 {current_images} 张图片，跳过")
                continue
            
            if add_images_to_listing(listing.id, target_images):
                total_images_added += target_images
        
        print("\n" + "=" * 60)
        print(f"📊 总计添加 {total_images_added} 张图片")
        print("=" * 60)
        
        return 0

if __name__ == '__main__':
    sys.exit(main())
