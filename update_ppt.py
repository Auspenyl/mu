"""Replace placeholder images in PPT with actual website screenshots."""
import os
import shutil
import copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from lxml import etree

SCREENSHOT_DIR = r"C:\Users\pengc\Desktop\mu\ppt_screenshots"
PPT_IN = r"C:\Users\pengc\Desktop\mu\乌托邦智能房屋租赁平台3.pptx"
PPT_OUT = r"C:\Users\pengc\Desktop\mu\乌托邦智能房屋租赁平台_完善版.pptx"

def img(name):
    return os.path.join(SCREENSHOT_DIR, name)

# Slide index -> screenshot file (for replacing the LARGEST picture on that slide)
# Key: 0-based slide index, Value: screenshot filename
SLIDE_SCREENSHOT_MAP = {
    5:  img("21_landlord_listings.png"),          # 房源管理
    6:  img("07_tenant_search.png"),              # 搜索
    7:  img("10_tenant_appointments.png"),        # 预约看房
    8:  img("12_tenant_wallet.png"),              # 平台钱包
    9:  img("13_tenant_payments.png"),            # 支付功能
    10: img("35_ai_chat_widget.png"),             # AI客服
    11: img("15_community_post.png"),             # 即时通讯
    12: img("16_services.png"),                   # 维修管理
    13: img("14_community.png"),                  # 社区功能
    14: img("37_notifications.png"),              # 通知系统
    16: img("30_admin_users_tab.png"),            # 管理员-用户管理
    17: img("31_admin_listings_tab.png"),         # 管理员-房源管理
    18: img("32_admin_contracts_tab.png"),        # 管理员-合同管理
    19: img("33_admin_complaints_tab.png"),       # 管理员-投诉
    20: img("34_admin_settings_tab.png"),         # 系统配置
}

def find_main_picture(slide):
    """Return the main content PICTURE shape on the slide.

    Prefers images with a reasonable aspect ratio (0.4–3.5) and
    a minimum height of 1.5 inches. Falls back to largest by area.
    """
    MIN_H = 1.5 * 914400  # 1.5 inches in EMU
    candidates = []
    for shape in slide.shapes:
        if shape.shape_type != 13:
            continue
        w = shape.width or 0
        h = shape.height or 0
        area = w * h
        ar = w / h if h else 99
        if h >= MIN_H and 0.4 <= ar <= 3.5:
            candidates.append((area, shape))
    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1]
    # fallback: largest by area
    best = None
    best_area = 0
    for shape in slide.shapes:
        if shape.shape_type == 13:
            area = (shape.width or 0) * (shape.height or 0)
            if area > best_area:
                best_area = area
                best = shape
    return best

def replace_picture(slide, old_shape, new_img_path):
    """Remove old picture shape and add new one at same position/size."""
    left = old_shape.left
    top = old_shape.top
    width = old_shape.width
    height = old_shape.height

    # Remove old shape
    sp_elem = old_shape._element
    sp_elem.getparent().remove(sp_elem)

    # Add new picture
    slide.shapes.add_picture(new_img_path, left, top, width, height)
    print(f"    Replaced at ({left/914400:.2f},{top/914400:.2f}) "
          f"{width/914400:.2f}x{height/914400:.2f}")

def add_picture_to_slide_16(slide, img_path):
    """Slide 16 has no large placeholder - add a screenshot in the center."""
    # Position: right side of slide (after the text boxes on left)
    left = Inches(0.5)
    top = Inches(1.6)
    width = Inches(12.3)
    height = Inches(5.2)
    slide.shapes.add_picture(img_path, left, top, width, height)
    print(f"    Added admin screenshot at center-right")

prs = Presentation(PPT_IN)

for slide_idx, screenshot_path in SLIDE_SCREENSHOT_MAP.items():
    if not os.path.exists(screenshot_path):
        print(f"  SKIP slide {slide_idx+1}: screenshot not found: {screenshot_path}")
        continue

    slide = prs.slides[slide_idx]
    print(f"Slide {slide_idx+1}: {os.path.basename(screenshot_path)}")

    if slide_idx == 15:  # Slide 16 - special case, no large placeholder
        add_picture_to_slide_16(slide, screenshot_path)
    else:
        largest = find_main_picture(slide)
        if largest:
            print(f"  Found largest picture: {largest.name} "
                  f"({largest.width/914400:.2f}x{largest.height/914400:.2f})")
            replace_picture(slide, largest, screenshot_path)
        else:
            print(f"  No picture found on slide {slide_idx+1}, adding new")
            slide.shapes.add_picture(screenshot_path, Inches(0.5), Inches(1.5),
                                     Inches(6), Inches(4))

# Also add screenshots to a few business flow slides
# These slides have specific role-based flows
BUSINESS_FLOW_ADDITIONS = {
    # Slide 22 (index 21): 业务流程开始 - 房东流程概述
    # Already has full-slide background, skip
    # Slide 25 (index 24): 房源上架验证
    24: (img("38_create_listing_form.png"), Inches(7.0), Inches(1.5), Inches(6.0), Inches(4.5)),
    # Slide 31 (index 30): 租客-浏览筛选
    30: (img("07_tenant_search.png"), Inches(7.0), Inches(1.5), Inches(6.0), Inches(4.5)),
    # Slide 32 (index 31): 租客-预约看房
    31: (img("10_tenant_appointments.png"), Inches(7.0), Inches(1.5), Inches(6.0), Inches(4.5)),
    # Slide 33 (index 32): 租客-签约
    32: (img("39_tenant_contracts_detail.png"), Inches(7.0), Inches(1.5), Inches(6.0), Inches(4.5)),
    # Slide 34 (index 33): 租客-支付
    33: (img("13_tenant_payments.png"), Inches(7.0), Inches(1.5), Inches(6.0), Inches(4.5)),
}

for slide_idx, (screenshot_path, left, top, width, height) in BUSINESS_FLOW_ADDITIONS.items():
    if not os.path.exists(screenshot_path):
        print(f"  SKIP business slide {slide_idx+1}: screenshot not found")
        continue
    slide = prs.slides[slide_idx]
    print(f"Business slide {slide_idx+1}: adding {os.path.basename(screenshot_path)}")
    try:
        slide.shapes.add_picture(screenshot_path, left, top, width, height)
    except Exception as e:
        print(f"  ERROR: {e}")

prs.save(PPT_OUT)
print(f"\nSaved: {PPT_OUT}")
