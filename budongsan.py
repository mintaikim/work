"""
부동산 매물 관리 Access 자동화 시스템
Python + Claude를 활용한 완전 자동 DB 구축 및 관리
"""

import win32com.client
import os
from datetime import datetime

class RealEstateAccessAutomation:
    def __init__(self, db_path):
        """Access 데이터베이스 자동화 초기화"""
        self.db_path = db_path
        self.access = None
        self.db = None
        
    def create_database(self):
        """새 Access 데이터베이스 생성"""
        try:
            self.access = win32com.client.Dispatch("Access.Application")
            
            # 기존 파일이 있으면 삭제
            if os.path.exists(self.db_path):
                os.remove(self.db_path)
            
            # 새 데이터베이스 생성
            self.access.NewCurrentDatabase(self.db_path)
            print(f"✓ 데이터베이스 생성 완료: {self.db_path}")
            return True
        except Exception as e:
            print(f"✗ 데이터베이스 생성 실패: {e}")
            return False
    
    def create_tables(self):
        """Claude가 설계한 테이블 자동 생성"""
        tables = {
            "매물정보": """
                CREATE TABLE 매물정보 (
                    매물ID AUTOINCREMENT PRIMARY KEY,
                    매물번호 VARCHAR(50),
                    매물유형 VARCHAR(20),
                    거래유형 VARCHAR(10),
                    주소_시도 VARCHAR(20),
                    주소_시군구 VARCHAR(30),
                    주소_읍면동 VARCHAR(30),
                    주소_상세 VARCHAR(200),
                    건물명 VARCHAR(100),
                    층수 INTEGER,
                    전체층수 INTEGER,
                    전용면적 DOUBLE,
                    공급면적 DOUBLE,
                    방개수 INTEGER,
                    욕실개수 INTEGER,
                    매매가 CURRENCY,
                    전세가 CURRENCY,
                    월세보증금 CURRENCY,
                    월세금액 CURRENCY,
                    관리비 CURRENCY,
                    입주가능일 DATETIME,
                    건축년도 INTEGER,
                    방향 VARCHAR(10),
                    주차가능대수 INTEGER,
                    엘리베이터유무 YESNO,
                    상태 VARCHAR(20),
                    등록일 DATETIME,
                    수정일 DATETIME,
                    비고 MEMO
                )
            """,
            
            "고객정보": """
                CREATE TABLE 고객정보 (
                    고객ID AUTOINCREMENT PRIMARY KEY,
                    고객명 VARCHAR(50),
                    연락처 VARCHAR(20),
                    이메일 VARCHAR(100),
                    주소 VARCHAR(200),
                    고객구분 VARCHAR(10),
                    선호지역 VARCHAR(100),
                    희망매물유형 VARCHAR(50),
                    예산_최소 CURRENCY,
                    예산_최대 CURRENCY,
                    등록일 DATETIME,
                    최근연락일 DATETIME,
                    비고 MEMO
                )
            """,
            
            "중개사정보": """
                CREATE TABLE 중개사정보 (
                    중개사ID AUTOINCREMENT PRIMARY KEY,
                    중개사명 VARCHAR(50),
                    연락처 VARCHAR(20),
                    이메일 VARCHAR(100),
                    소속중개사무소 VARCHAR(100),
                    등록번호 VARCHAR(50),
                    담당지역 VARCHAR(100),
                    등록일 DATETIME
                )
            """,
            
            "상담이력": """
                CREATE TABLE 상담이력 (
                    상담ID AUTOINCREMENT PRIMARY KEY,
                    매물ID INTEGER,
                    고객ID INTEGER,
                    중개사ID INTEGER,
                    상담일시 DATETIME,
                    상담유형 VARCHAR(20),
                    상담내용 MEMO,
                    다음상담예정일 DATETIME
                )
            """,
            
            "계약정보": """
                CREATE TABLE 계약정보 (
                    계약ID AUTOINCREMENT PRIMARY KEY,
                    매물ID INTEGER,
                    매도인ID INTEGER,
                    매수인ID INTEGER,
                    중개사ID INTEGER,
                    계약일 DATETIME,
                    계약금 CURRENCY,
                    중도금 CURRENCY,
                    잔금 CURRENCY,
                    계약금지급일 DATETIME,
                    중도금지급일 DATETIME,
                    잔금지급일 DATETIME,
                    중개수수료 CURRENCY,
                    계약상태 VARCHAR(20),
                    특약사항 MEMO
                )
            """
        }
        
        for table_name, sql in tables.items():
            try:
                self.access.CurrentDb().Execute(sql)
                print(f"✓ 테이블 생성 완료: {table_name}")
            except Exception as e:
                print(f"✗ 테이블 생성 실패 ({table_name}): {e}")
    
    def create_queries(self):
        """유용한 쿼리 자동 생성"""
        queries = {
            "매물목록_전체": """
                SELECT 매물번호, 매물유형, 거래유형, 
                       주소_시군구 & ' ' & 주소_읍면동 AS 주소,
                       매매가, 전세가, 월세금액, 상태
                FROM 매물정보
                ORDER BY 등록일 DESC
            """,
            
            "매물검색_매매": """
                SELECT * FROM 매물정보
                WHERE 거래유형 = '매매' AND 상태 = '등록'
                ORDER BY 매매가
            """,
            
            "고객상담이력": """
                SELECT c.고객명, c.연락처, s.상담일시, s.상담유형, 
                       m.매물번호, m.주소_시군구
                FROM (상담이력 s INNER JOIN 고객정보 c ON s.고객ID = c.고객ID)
                LEFT JOIN 매물정보 m ON s.매물ID = m.매물ID
                ORDER BY s.상담일시 DESC
            """,
            
            "월별계약현황": """
                SELECT Format([계약일],'yyyy-mm') AS 계약월,
                       Count(*) AS 계약건수,
                       Sum(중개수수료) AS 총수수료
                FROM 계약정보
                WHERE 계약상태 = '완료'
                GROUP BY Format([계약일],'yyyy-mm')
                ORDER BY 계약월 DESC
            """
        }
        
        for query_name, sql in queries.items():
            try:
                # 기존 쿼리 삭제
                try:
                    self.access.CurrentDb().QueryDefs.Delete(query_name)
                except:
                    pass
                
                # 새 쿼리 생성
                qdf = self.access.CurrentDb().CreateQueryDef(query_name, sql)
                print(f"✓ 쿼리 생성 완료: {query_name}")
            except Exception as e:
                print(f"✗ 쿼리 생성 실패 ({query_name}): {e}")
    
    def create_form_vba(self, form_name):
        """Claude가 생성한 VBA 코드를 폼에 추가"""
        vba_code = {
            "매물등록폼": """
Private Sub Form_Load()
    ' 폼 로드 시 초기화
    Me.등록일 = Date
    Me.상태 = "등록"
End Sub

Private Sub 저장버튼_Click()
    ' 필수 입력 검증
    If IsNull(Me.매물번호) Or Me.매물번호 = "" Then
        MsgBox "매물번호를 입력해주세요.", vbExclamation
        Me.매물번호.SetFocus
        Exit Sub
    End If
    
    If IsNull(Me.매물유형) Then
        MsgBox "매물유형을 선택해주세요.", vbExclamation
        Me.매물유형.SetFocus
        Exit Sub
    End If
    
    ' 데이터 저장
    DoCmd.RunCommand acCmdSaveRecord
    MsgBox "저장되었습니다.", vbInformation
End Sub

Private Sub 계산버튼_Click()
    ' 평수 자동 계산 (제곱미터 → 평)
    If Not IsNull(Me.전용면적) Then
        Me.평수 = Round(Me.전용면적 / 3.3058, 2)
    End If
End Sub
            """,
            
            "고객관리폼": """
Private Sub 연락처_AfterUpdate()
    ' 연락처 형식 자동 변환
    Dim phone As String
    phone = Replace(Me.연락처, "-", "")
    
    If Len(phone) = 11 Then
        Me.연락처 = Left(phone, 3) & "-" & Mid(phone, 4, 4) & "-" & Right(phone, 4)
    ElseIf Len(phone) = 10 Then
        Me.연락처 = Left(phone, 3) & "-" & Mid(phone, 4, 3) & "-" & Right(phone, 4)
    End If
End Sub

Private Sub 상담이력보기_Click()
    ' 고객의 상담 이력 조회
    DoCmd.OpenForm "상담이력폼", , , "고객ID=" & Me.고객ID
End Sub
            """
        }
        
        if form_name in vba_code:
            return vba_code[form_name]
        return ""
    
    def generate_sample_data(self):
        """샘플 데이터 자동 생성"""
        sample_properties = [
            ("A001", "아파트", "매매", "서울시", "강남구", "역삼동", "테헤란로 123", "강남아파트", 
             15, 20, 84.5, 100.2, 3, 2, 800000000, None, None, None, 150000, 
             datetime.now(), 2015, "남향", 2, True, "등록", datetime.now()),
            
            ("A002", "오피스텔", "전세", "서울시", "서초구", "서초동", "서초대로 456", "서초오피스텔",
             10, 25, 45.3, 55.8, 1, 1, None, 350000000, None, None, 80000,
             datetime.now(), 2018, "동향", 1, True, "등록", datetime.now()),
            
            ("A003", "빌라", "월세", "서울시", "송파구", "잠실동", "잠실로 789", "잠실빌라",
             3, 5, 55.0, 65.0, 2, 1, None, None, 5000000, 800000, 50000,
             datetime.now(), 2010, "남동", 1, False, "등록", datetime.now())
        ]
        
        for data in sample_properties:
            sql = """
                INSERT INTO 매물정보 (
                    매물번호, 매물유형, 거래유형, 주소_시도, 주소_시군구, 주소_읍면동,
                    주소_상세, 건물명, 층수, 전체층수, 전용면적, 공급면적, 방개수, 욕실개수,
                    매매가, 전세가, 월세보증금, 월세금액, 관리비, 입주가능일, 건축년도,
                    방향, 주차가능대수, 엘리베이터유무, 상태, 등록일
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
            """
            try:
                self.access.CurrentDb().Execute(sql, data)
                print(f"✓ 샘플 데이터 추가: {data[0]}")
            except Exception as e:
                print(f"✗ 샘플 데이터 추가 실패: {e}")
    
    def close(self):
        """Access 종료"""
        if self.access:
            self.access.CloseCurrentDatabase()
            self.access.Quit()
            print("✓ Access 종료")


# ============================================
# 실행 예제
# ============================================

if __name__ == "__main__":
    # 데이터베이스 경로 설정
    db_path = os.path.join(os.getcwd(), "부동산매물관리.accdb")
    
    print("=" * 50)
    print("부동산 매물 관리 시스템 자동 구축 시작")
    print("=" * 50)
    
    # 자동화 객체 생성
    automation = RealEstateAccessAutomation(db_path)
    
    # 1. 데이터베이스 생성
    if automation.create_database():
        # 2. 테이블 생성
        automation.create_tables()
        
        # 3. 쿼리 생성
        automation.create_queries()
        
        # 4. 샘플 데이터 추가
        automation.generate_sample_data()
        
        print("\n" + "=" * 50)
        print("✓ 자동 구축 완료!")
        print(f"✓ 파일 위치: {db_path}")
        print("=" * 50)
    
    # 5. Access 종료
    automation.close()