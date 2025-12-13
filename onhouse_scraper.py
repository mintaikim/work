"""
온하우스(onhouse.com) 매물 정보 크롤링
Playwright를 사용하여 매물 데이터를 수집하고 Excel로 저장
"""

from playwright.sync_api import sync_playwright
import pandas as pd
import time
from datetime import datetime

def scrape_onhouse_properties():
    """온하우스 매물 정보를 크롤링하여 Excel로 저장"""
    
    properties_data = []
    
    with sync_playwright() as p:
        # 브라우저 실행 (headless=False로 설정하면 브라우저 창이 보임)
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )
        page = context.new_page()
        
        try:
            # 온하우스 로그인 페이지 열기
            print("=" * 70)
            print("🔐 온하우스 크롤링 시작")
            print("=" * 70)
            print()
            print("📋 절차:")
            print("  1. 브라우저 창이 열립니다.")
            print("  2. 온하우스에 로그인하세요.")
            print("  3. 원하는 매물 페이지로 이동하세요 (예: 매매 목록, 임차 목록 등).")
            print("  4. 이 화면으로 돌아와서 URL을 입력하세요.")
            print()
            print("=" * 70)
            
            page.goto('https://www.onhouse.com/', wait_until='load', timeout=60000)
            print("✅ 온하우스가 열렸습니다.")
            print()
            print("⏳ 로그인 및 페이지 이동 대기 중... (60초)")
            print("  브라우저에서 원하는 매물 페이지로 이동해주세요.")
            print()
            
            # 사용자가 로그인하고 페이지를 이동할 때까지 60초 대기
            for i in range(60, 0, -1):
                time.sleep(1)
                if i % 10 == 0 or i <= 5:
                    print(f"   {i:3d}초 남음...", end='\r')
            
            print()
            print()
            print("✅ 브라우저 준비 완료")
            print()
            
            # 사용자로부터 현재 URL 입력받기
            print("-" * 70)
            current_url = page.url
            print(f"현재 페이지 URL: {current_url}")
            print()
            print("🔗 URL 입력 방법:")
            print("  - 위 URL이 맞으면: 그냥 엔터 누르세요")
            print("  - 다른 URL을 사용하려면: 새로운 URL을 입력하세요")
            print()
            
            user_url = input("URL 입력 (또는 엔터 누르기) >> ").strip()
            
            if user_url:
                print(f"\n📄 입력된 URL로 이동: {user_url}")
                try:
                    page.goto(user_url, wait_until='load', timeout=60000)
                except Exception as e:
                    print(f"⚠️ URL 로드 중 오류: {e}")
                    print("현재 페이지에서 계속 진행합니다.")
            else:
                print(f"\n📄 현재 URL에서 크롤링 시작")
            
            print("-" * 70)
            
            # 페이지 로딩 대기
            print("페이지 콘텐츠 로딩 대기 중...")
            time.sleep(5)
            
            # 로그아웃 버튼 확인 (로그인 여부 확인)
            logout_btn = page.locator('text=로그아웃')
            if logout_btn.count() > 0:
                print("✅ 로그인 상태 확인!")
            else:
                print("⚠️ 로그인 상태 미확인. 계속 진행합니다.")
            
            time.sleep(2)
            
            # 팝업창 닫기
            print("팝업 처리 중...")
            try:
                # 일반적인 팝업 닫기 버튼들
                close_buttons = page.locator('.popup-close, .modal-close, .close-btn, button[aria-label="close"], button[aria-label="닫기"], [class*="close"][class*="btn"]')
                if close_buttons.count() > 0:
                    print(f"팝업 닫기 버튼 {close_buttons.count()}개 발견")
                    for i in range(min(close_buttons.count(), 3)):  # 최대 3개까지만
                        try:
                            close_buttons.nth(0).click()
                            print(f"팝업 {i+1} 닫음")
                            time.sleep(0.5)
                        except Exception as e:
                            print(f"팝업 닫기 실패: {e}")
                            pass
                
                # X 버튼 클릭
                x_buttons = page.locator('button:has-text("X"), a:has-text("X")')
                if x_buttons.count() > 0:
                    print("X 버튼 클릭")
                    x_buttons.first.click()
                    time.sleep(0.5)
                    
                # ESC 키로 팝업 닫기
                page.keyboard.press('Escape')
                time.sleep(0.5)
                print("팝업 처리 완료")
            except Exception as e:
                print(f"팝업 처리 중 오류: {e}")
                pass
            
            # 지도가 아닌 리스트 뷰로 전환 (있는 경우)
            try:
                list_button = page.locator('button:has-text("리스트"), a:has-text("리스트")')
                if list_button.count() > 0:
                    list_button.first.click()
                    time.sleep(2)
            except:
                pass
            
            print("매물 정보 수집 중...")
            
            # 디버그: 스크린샷 저장
            try:
                page.screenshot(path='before_scraping.png')
                print("📸 스크린샷 저장: before_scraping.png")
            except Exception as e:
                print(f"스크린샷 저장 실패: {e}")
            
            # 동적 로드 콘텐츠 기다리기 (매물 목록이 나타날 때까지)
            try:
                page.wait_for_selector('li, tr, div[class*="item"]', timeout=5000)
                print("✅ 페이지 콘텐츠 로드 완료")
            except:
                print("⚠️ 대기 시간 초과, 계속 진행...")
                time.sleep(2)
            
            # 매물 카드 선택자 (실제 사이트 구조에 맞게 조정 필요)
            property_cards = page.locator('.property-item, .item-card, .list-item, [class*="property"], .product, .product-item, li[class*="item"]')
            
            # 선택자가 없으면 다른 방법 시도
            if property_cards.count() == 0:
                print("기본 선택자로 매물 없음, 테이블 행 검색...")
                property_cards = page.locator('tr[class*="item"], tr[class*="product"]')
            
            if property_cards.count() == 0:
                print("테이블도 없음, li 태그 검색...")
                property_cards = page.locator('li[class*="item"], li[class*="product"]')
                
            if property_cards.count() == 0:
                print("li 태그도 없음, div 검색...")
                property_cards = page.locator('div[class*="item"], div[class*="card"], div[class*="product"]')
            
            total_properties = property_cards.count()
            print(f"총 {total_properties}개의 요소 발견")
            print()
            
            if total_properties == 0:
                print("⚠️ 매물을 찾을 수 없습니다. 페이지 구조를 확인하세요.")
                print(f"현재 페이지 제목: {page.title()}")
                print(f"현재 URL: {page.url}")
                
                # 페이지 스크린샷 저장
                try:
                    page.screenshot(path='no_data_screenshot.png')
                    print("📸 스크린샷 저장: no_data_screenshot.png")
                except Exception as e:
                    print(f"스크린샷 저장 실패: {e}")
                
                # 페이지 HTML 저장 (구조 분석용)
                try:
                    html_content = page.content()
                    with open('no_data_html.txt', 'w', encoding='utf-8') as f:
                        f.write(html_content)
                    print("📄 HTML 저장: no_data_html.txt")
                except Exception as e:
                    print(f"HTML 저장 실패: {e}")
                
                return None
            
            print(f"매물 정보 추출 시작 (최대 100개)...")
            for i in range(min(total_properties, 100)):  # 최대 100개까지
                try:
                    card = property_cards.nth(i)
                    
                    # 매물 정보 추출
                    property_info = {
                        '수집일시': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        '제목': '',
                        '가격': '',
                        '위치': '',
                        '면적': '',
                        '방/욕실': '',
                        '매물유형': '',
                        '링크': ''
                    }
                    
                    # 제목
                    try:
                        title_elem = card.locator('.title, .name, h3, h4, [class*="title"]').first
                        if title_elem.count() > 0:
                            property_info['제목'] = title_elem.inner_text().strip()
                    except Exception as e:
                        print(f"  ⚠️ 제목 추출 오류: {e}")
                    
                    # 가격
                    try:
                        price_elem = card.locator('.price, [class*="price"]').first
                        if price_elem.count() > 0:
                            property_info['가격'] = price_elem.inner_text().strip()
                    except Exception as e:
                        print(f"  ⚠️ 가격 추출 오류: {e}")
                    
                    # 위치
                    try:
                        location_elem = card.locator('.location, .address, [class*="location"], [class*="address"]').first
                        if location_elem.count() > 0:
                            property_info['위치'] = location_elem.inner_text().strip()
                    except Exception as e:
                        print(f"  ⚠️ 위치 추출 오류: {e}")
                    
                    # 면적
                    try:
                        area_elem = card.locator('[class*="area"], [class*="size"]').first
                        if area_elem.count() > 0:
                            property_info['면적'] = area_elem.inner_text().strip()
                    except Exception as e:
                        print(f"  ⚠️ 면적 추출 오류: {e}")
                    
                    # 링크
                    try:
                        link = card.get_attribute('href')
                        if link:
                            if link.startswith('/'):
                                link = 'https://www.onhouse.com' + link
                            property_info['링크'] = link
                    except Exception as e:
                        print(f"  ⚠️ 링크 추출 오류: {e}")
                    
                    properties_data.append(property_info)
                    
                    if (i + 1) % 10 == 0:
                        print(f"  ✅ {i + 1}개 매물 수집 완료...")
                        
                except Exception as e:
                    print(f"🔴 매물 {i+1} 처리 중 오류: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    continue
            
            print(f"\n총 {len(properties_data)}개 매물 수집 완료")
            
        except Exception as e:
            print(f"크롤링 중 오류 발생: {str(e)}")
            import traceback
            traceback.print_exc()
            
            # 오류 발생 시 스크린샷과 HTML 저장
            try:
                page.screenshot(path='error_screenshot.png')
                print("📸 오류 상황 스크린샷: error_screenshot.png")
                
                with open('error_html.txt', 'w', encoding='utf-8') as f:
                    f.write(page.content())
                print("📄 오류 상황 HTML: error_html.txt")
            except:
                pass
            
        finally:
            browser.close()
    
    # DataFrame 생성 및 Excel 저장
    if properties_data:
        df = pd.DataFrame(properties_data)
        
        # 파일명에 타임스탬프 추가
        filename = f'onhouse_properties_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        
        # Excel 저장
        df.to_excel(filename, index=False, engine='openpyxl')
        print(f"\n✅ 데이터가 '{filename}' 파일로 저장되었습니다.")
        
        # 데이터 미리보기
        print("\n=== 수집된 데이터 미리보기 ===")
        print(df.head())
        print(f"\n총 행 수: {len(df)}")
        
        return df
    else:
        print("❌ 수집된 데이터가 없습니다.")
        return None


def scrape_with_pagination(max_pages=5):
    """페이지네이션을 고려한 크롤링"""
    
    all_properties = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080}
        )
        page = context.new_page()
        
        try:
            page.goto('https://www.onhouse.com/index/all_sale_map', 
                     wait_until='networkidle')
            time.sleep(3)
            
            # 팝업창 닫기
            try:
                close_buttons = page.locator('.popup-close, .modal-close, .close-btn, button[aria-label="close"], button[aria-label="닫기"], [class*="close"][class*="btn"]')
                if close_buttons.count() > 0:
                    for i in range(close_buttons.count()):
                        try:
                            close_buttons.nth(0).click()
                            time.sleep(0.5)
                        except:
                            pass
                x_buttons = page.locator('button:has-text("X"), a:has-text("X")')
                if x_buttons.count() > 0:
                    x_buttons.first.click()
                    time.sleep(0.5)
                page.locator('body').click(position={'x': 100, 'y': 100})
                time.sleep(0.5)
            except:
                pass
            
            for page_num in range(1, max_pages + 1):
                print(f"\n=== 페이지 {page_num} 크롤링 중 ===")
                
                # 현재 페이지의 매물 정보 수집
                # (위의 scrape_onhouse_properties 함수의 로직 사용)
                
                # 다음 페이지 버튼 찾기
                next_button = page.locator('a:has-text("다음"), button:has-text("다음"), .next, [class*="next"]')
                
                if next_button.count() > 0 and page_num < max_pages:
                    next_button.first.click()
                    time.sleep(2)
                else:
                    print("마지막 페이지 도달")
                    break
                    
        except Exception as e:
            print(f"오류: {str(e)}")
            
        finally:
            browser.close()
    
    # Excel 저장
    if all_properties:
        df = pd.DataFrame(all_properties)
        filename = f'onhouse_all_pages_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        df.to_excel(filename, index=False, engine='openpyxl')
        print(f"\n✅ 전체 데이터가 '{filename}' 파일로 저장되었습니다.")
        return df
    
    return None


if __name__ == '__main__':
    # 로그 파일에 기록
    import sys
    
    log_filename = f'scraper_log_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt'
    
    class Tee:
        def __init__(self, *files):
            self.files = files
        def write(self, obj):
            for f in self.files:
                f.write(obj)
                f.flush()
        def flush(self):
            for f in self.files:
                f.flush()
    
    with open(log_filename, 'w', encoding='utf-8') as f:
        original_stdout = sys.stdout
        original_stderr = sys.stderr
        sys.stdout = Tee(sys.stdout, f)
        sys.stderr = Tee(sys.stderr, f)
        
        try:
            # 필요한 패키지 설치 안내
            print("=" * 60)
            print("필수 패키지 설치:")
            print("pip install playwright pandas openpyxl")
            print("playwright install chromium")
            print("=" * 60)
            print()
            
            # 기본 크롤링 실행
            df = scrape_onhouse_properties()
            
            # 여러 페이지 크롤링이 필요한 경우:
            # df = scrape_with_pagination(max_pages=3)
        except Exception as e:
            print(f"🔴 오류 발생: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            sys.stdout = original_stdout
            sys.stderr = original_stderr
            print(f"\n✅ 로그가 '{log_filename}'에 저장되었습니다.")
