"""Take screenshots of the rental platform for PPT slides."""
import os
from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:5000"
SCREENSHOT_DIR = r"C:\Users\pengc\Desktop\mu\ppt_screenshots"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

def ss(page, name, wait=1500):
    page.wait_for_timeout(wait)
    path = os.path.join(SCREENSHOT_DIR, f"{name}.png")
    page.screenshot(path=path, full_page=False)
    print(f"  saved: {name}.png")
    return path

def login(page, username, password):
    # Clear session cookies first then login fresh
    page.context.clear_cookies()
    page.goto(f"{BASE_URL}/login")
    page.wait_for_load_state("networkidle")
    page.wait_for_selector("input[name=username]", timeout=10000)
    page.fill("input[name=username]", username)
    page.fill("input[name=password]", password)
    page.click("button[type=submit]")
    page.wait_for_timeout(2000)

def safe_goto(page, url, name, wait=2000):
    try:
        page.goto(url)
        page.wait_for_timeout(wait)
        ss(page, name, wait=0)
    except Exception as e:
        print(f"  SKIP {name}: {e}")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={"width": 1440, "height": 810})
    page = ctx.new_page()

    # === 公开页面 ===
    print("[公开页面]")
    page.goto(BASE_URL)
    page.wait_for_load_state("networkidle")
    ss(page, "01_homepage")

    page.goto(f"{BASE_URL}/login")
    page.wait_for_load_state("networkidle")
    ss(page, "02_login_page")

    page.goto(f"{BASE_URL}/register")
    page.wait_for_load_state("networkidle")
    ss(page, "03_register_page")

    page.goto(f"{BASE_URL}/search")
    page.wait_for_load_state("networkidle")
    ss(page, "04_search_public")

    # === 租客视角 (tenant1) ===
    print("[租客 tenant1]")
    login(page, "tenant1", "123456")
    page.wait_for_load_state("networkidle")
    ss(page, "05_tenant_after_login")

    safe_goto(page, f"{BASE_URL}/dashboard/user", "06_tenant_dashboard")
    safe_goto(page, f"{BASE_URL}/search", "07_tenant_search")
    safe_goto(page, f"{BASE_URL}/listings", "08_tenant_listings")

    # 房源详情 - 找第一个房源
    try:
        page.goto(f"{BASE_URL}/search")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        links = page.query_selector_all("a[href*='/listings/']")
        if links:
            href = links[0].get_attribute("href")
            page.goto(f"{BASE_URL}{href}" if not href.startswith("http") else href)
            page.wait_for_timeout(2000)
            ss(page, "09_listing_detail")
        else:
            # try direct detail page
            page.goto(f"{BASE_URL}/listings/1/detail")
            page.wait_for_timeout(2000)
            ss(page, "09_listing_detail")
    except Exception as e:
        print(f"  SKIP listing_detail: {e}")

    safe_goto(page, f"{BASE_URL}/appointments", "10_tenant_appointments")
    safe_goto(page, f"{BASE_URL}/contracts", "11_tenant_contracts")
    safe_goto(page, f"{BASE_URL}/wallet", "12_tenant_wallet")
    safe_goto(page, f"{BASE_URL}/payments", "13_tenant_payments")
    safe_goto(page, f"{BASE_URL}/community", "14_community")

    # 社区帖子详情
    try:
        page.goto(f"{BASE_URL}/community")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(1000)
        post_links = page.query_selector_all("a[href*='/community/post/']")
        if post_links:
            href = post_links[0].get_attribute("href")
            page.goto(f"{BASE_URL}{href}" if not href.startswith("http") else href)
            page.wait_for_timeout(1500)
            ss(page, "15_community_post")
    except Exception as e:
        print(f"  SKIP community_post: {e}")

    safe_goto(page, f"{BASE_URL}/api/services/page", "16_services")
    safe_goto(page, f"{BASE_URL}/favorites", "17_favorites")

    # 消息/会话
    try:
        page.goto(f"{BASE_URL}/search")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(500)
        # find a consult/message button
        msg_btn = page.query_selector("button[onclick*='consult'], a[href*='message'], button.btn-outline")
        if msg_btn:
            msg_btn.click()
            page.wait_for_timeout(1500)
            ss(page, "18_messaging")
    except Exception as e:
        print(f"  SKIP messaging: {e}")

    # === 房东视角 (landlord1) ===
    print("[房东 landlord1]")
    login(page, "landlord1", "123456")
    page.wait_for_load_state("networkidle")
    ss(page, "19_landlord_after_login")

    safe_goto(page, f"{BASE_URL}/dashboard/landlord", "20_landlord_dashboard")
    safe_goto(page, f"{BASE_URL}/dashboard/landlord/listings", "21_landlord_listings")
    safe_goto(page, f"{BASE_URL}/listings/create", "22_landlord_create_listing")
    safe_goto(page, f"{BASE_URL}/appointments", "23_landlord_appointments")
    safe_goto(page, f"{BASE_URL}/contracts", "24_landlord_contracts")
    safe_goto(page, f"{BASE_URL}/wallet", "25_landlord_wallet")
    safe_goto(page, f"{BASE_URL}/payments", "26_landlord_payments")
    safe_goto(page, f"{BASE_URL}/api/services/page", "27_landlord_services")

    # === 管理员视角 (admin) ===
    print("[管理员 admin]")
    login(page, "admin", "admin123")
    page.wait_for_load_state("networkidle")
    ss(page, "28_admin_after_login")

    safe_goto(page, f"{BASE_URL}/admin", "29_admin_dashboard")

    browser.close()
    print("\n=== Done ===")
    files = sorted(os.listdir(SCREENSHOT_DIR))
    print(f"Total: {len(files)} screenshots")
    for f in files:
        path = os.path.join(SCREENSHOT_DIR, f)
        size = os.path.getsize(path)
        print(f"  {f}  ({size//1024}KB)")
