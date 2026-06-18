"""验证房源图片添加情况"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import create_app
from app.extensions import db
from app.models import Listing, ListingImage

app = create_app('development')

def main():
    with app.app_context():
        print("=" * 70)
        print("📊 房源图片库状态报告")
        print("=" * 70)
        
        listings = Listing.query.filter_by(status='available').all()
        
        total_listings = len(listings)
        total_images = 0
        listings_with_images = 0
        
        for i, listing in enumerate(listings, 1):
            image_count = len(listing.images)
            if image_count > 0:
                listings_with_images += 1
            total_images += image_count
            
            # 状态指示
            status_icon = "🖼️ " if image_count > 0 else "❌"
            
            print(f"\n{i}. {status_icon} {listing.title}")
            print(f"   📍 {listing.address} | 💰 ¥{listing.rent}/月")
            print(f"   📷 图片数：{image_count} 张")
            
            if image_count > 0:
                print(f"   图片列表：")
                for j, img in enumerate(listing.images, 1):
                    file_size_kb = 0
                    file_path = os.path.join(app.config['UPLOAD_FOLDER'], img.image_url)
                    if os.path.exists(file_path):
                        file_size_kb = os.path.getsize(file_path) / 1024
                    print(f"     {j}. {img.image_url} ({file_size_kb:.1f}KB)")
        
        print("\n" + "=" * 70)
        print(f"📈 统计信息")
        print("=" * 70)
        print(f"上架房源总数：{total_listings} 个")
        print(f"有图片的房源：{listings_with_images} 个 ({listings_with_images/total_listings*100:.1f}%)")
        print(f"总图片数：{total_images} 张")
        if total_listings > 0:
            print(f"平均每个房源：{total_images/total_listings:.1f} 张图片")
        
        print("\n" + "=" * 70)
        print("✅ 前往 http://localhost:5000 查看效果")
        print("=" * 70)
        
        return 0

if __name__ == '__main__':
    sys.exit(main())
