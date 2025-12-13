from playwright.sync_api import sync_playwright
import time

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    
    print('온하우스 메인 페이지 접속...')
    page.goto('https://www.onhouse.com/', wait_until='load', timeout=30000)
    time.sleep(3)
    
    # 현재 URL 확인
    print(f'현재 URL: {page.url}')
    
    # 로그인 여부 확인
    login_btn = page.locator('text=로그인')
    logout_btn = page.locator('text=로그아웃')
    
    print(f'로그인 버튼: {login_btn.count()}개')
    print(f'로그아웃 버튼: {logout_btn.count()}개')
    
    # 페이지 타이틀
    print(f'페이지 타이틀: {page.title()}')
    
    # 매물 관련 텍스트 찾기
    sale_text = page.locator('text=매매|text=임차|text=매물')
    print(f'매물 관련 텍스트: {sale_text.count()}개')
    
    # 페이지 HTML의 일부 출력
    print('\n=== 페이지 주요 요소 ===')
    page.screenshot(path='check_login_screenshot.png')
    print('스크린샷 저장됨: check_login_screenshot.png')
    
    # 현재 세션 쿠키 확인
    cookies = page.context.cookies()
    print(f'\n현재 쿠키: {len(cookies)}개')
    for cookie in cookies[:3]:
        print(f"  - {cookie['name']}: {cookie['value'][:50] if len(cookie['value']) > 50 else cookie['value']}")
    
    browser.close()
    print('\n✅ 분석 완료')
