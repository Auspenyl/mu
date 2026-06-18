"""Take additional targeted screenshots for admin tabs and AI chat."""
import os
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:5000"
SCREENSHOT_DIR = r"C:\Users\pengc\Desktop\mu\ppt_screenshots"

def ss(page, name, wait=1000):
    page.wait_for_timeout(wait)
    path = os.path.join(SCREENSHOT_DIR, f"{name}.png")
    page.screenshot(path=path, full_page=False)
    print(f"  saved: {name}.png")

def login(page, username, password):
    page.context.clear_cookies()
    page.goto(f"{BASE_URL}/login")
    page.wait_for_load_state("networkidle")
    page.wait_for_selector("input[name=username]", timeout=10000)
    page.fill("input[name=username]", username)
    page.fill("input[name=password]", password)
    page.click("button[type=submit]")
    page.wait_for_timeout(2000)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={"width": 1440, "height": 810})
    page = ctx.new_page()

    # === 管理员各tab截图 ===
    print("[管理员各Tab截图]")
    login(page, "admin", "admin123")
    page.goto(f"{BASE_URL}/admin")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1500)

    # 用户管理 tab (默认显示)
    ss(page, "30_admin_users_tab")

    # 房源管理 tab
    page.click("button#tab-listings")
    page.wait_for_timeout(1000)
    ss(page, "31_admin_listings_tab")

    # 合同管理 tab
    page.click("button#tab-contracts")
    page.wait_for_timeout(1500)
    ss(page, "32_admin_contracts_tab")

    # 投诉/维修 tab
    try:
        page.click("button#tab-complaints")
        page.wait_for_timeout(1000)
        ss(page, "33_admin_complaints_tab")
    except:
        print("  SKIP complaints tab")

    # 系统设置 tab
    try:
        page.click("button#tab-settings")
        page.wait_for_timeout(1000)
        ss(page, "34_admin_settings_tab")
    except:
        print("  SKIP settings tab")

    # === 租客视角 - AI聊天 ===
    print("[AI聊天截图]")
    login(page, "tenant1", "123456")
    page.goto(f"{BASE_URL}/search")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)

    # 尝试点击AI聊天按钮
    try:
        ai_btn = page.query_selector("[data-bs-target='#aiChatModal'], .ai-chat-btn, button[onclick*='ai'], #aiChatBtn")
        if ai_btn:
            ai_btn.click()
            page.wait_for_timeout(1500)
            ss(page, "35_ai_chat_widget")
        else:
            # Just take the main page which may show AI widget
            page.goto(f"{BASE_URL}/dashboard/user")
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1500)
            ss(page, "35_ai_chat_widget")
    except Exception as e:
        print(f"  SKIP ai: {e}")

    # === 房源详情页截图 ===
    print("[房源详情]")
    # 搜索页点击第一个房源
    page.goto(f"{BASE_URL}/search")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(2000)
    try:
        # Find listing cards
        links = page.query_selector_all("a.card, a[href*='/listings/'], .listing-card a, .card-body a")
        if links:
            href = links[0].get_attribute("href")
            if href:
                if not href.startswith("http"):
                    href = BASE_URL + href
                page.goto(href)
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(1500)
                ss(page, "36_listing_detail_full")
    except Exception as e:
        print(f"  SKIP listing detail: {e}")

    # === 通知页截图 ===
    print("[通知截图]")
    page.goto(f"{BASE_URL}/notifications")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)
    ss(page, "37_notifications")

    # 房东创建房源页
    login(page, "landlord1", "123456")
    page.goto(f"{BASE_URL}/listings/create")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1500)
    ss(page, "38_create_listing_form")

    # 租客签约合同页
    login(page, "tenant1", "123456")
    page.goto(f"{BASE_URL}/contracts")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1000)
    ss(page, "39_tenant_contracts_detail")

    browser.close()

    print("\n=== Done ===")
    files = sorted(f for f in os.listdir(SCREENSHOT_DIR) if f.startswith("3"))
    for f in files:
        path = os.path.join(SCREENSHOT_DIR, f)
        size = os.path.getsize(path)
        print(f"  {f}  ({size//1024}KB)")
