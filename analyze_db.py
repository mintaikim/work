"""
Database1.accdb 완전 분석 스크립트
실행하면 데이터베이스 구조를 완전히 분석합니다
"""

import win32com.client
import sys
from datetime import datetime

def analyze_database():
    """Database1.accdb 분석"""
    
    db_path = r"C:\Users\brickly\Documents\Database1.accdb"
    
    print("="*70)
    print("🔍 Database1.accdb 분석 시작")
    print("="*70)
    print(f"파일: {db_path}")
    print(f"분석 시작 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    try:
        # Access 애플리케이션 시작
        print("\n📂 Access 연결 중...")
        access = win32com.client.Dispatch("Access.Application")
        access.Visible = False
        access.OpenCurrentDatabase(db_path)
        db = access.CurrentDb()
        print("✓ 연결 성공!")
        
        # ==================== 테이블 분석 ====================
        print("\n" + "="*70)
        print("📊 테이블 구조 분석")
        print("="*70)
        
        table_count = 0
        total_records = 0
        
        for tdf in db.TableDefs:
            # 시스템 테이블 제외
            if not tdf.Name.startswith("MSys") and not tdf.Name.startswith("~"):
                table_count += 1
                
                print(f"\n{'='*70}")
                print(f"📋 테이블 #{table_count}: {tdf.Name}")
                print(f"{'='*70}")
                
                # 레코드 수 계산
                try:
                    rs = db.OpenRecordset(f"SELECT COUNT(*) FROM [{tdf.Name}]")
                    record_count = rs.Fields(0).Value
                    total_records += record_count
                    rs.Close()
                    print(f"📈 레코드 수: {record_count:,}개")
                except Exception as e:
                    print(f"📈 레코드 수: 조회 불가 ({str(e)[:50]})")
                    record_count = 0
                
                # 필드 정보
                print(f"\n📝 필드 목록 ({len(tdf.Fields)}개):")
                print(f"{'─'*70}")
                print(f"{'필드명':<25} {'타입':<15} {'크기':<8} {'필수':<6}")
                print(f"{'─'*70}")
                
                for field in tdf.Fields:
                    field_type = get_field_type_name(field.Type)
                    field_size = field.Size if hasattr(field, 'Size') else '-'
                    required = "✓" if field.Required else ""
                    
                    print(f"{field.Name:<25} {field_type:<15} {str(field_size):<8} {required:<6}")
                
                # 인덱스 정보
                if len(tdf.Indexes) > 0:
                    print(f"\n🔑 인덱스 ({len(tdf.Indexes)}개):")
                    for idx in tdf.Indexes:
                        idx_type = "기본키" if idx.Primary else "인덱스"
                        unique = " [고유]" if idx.Unique else ""
                        fields = ", ".join([f.Name for f in idx.Fields])
                        print(f"   • {idx.Name} ({idx_type}{unique}): {fields}")
                else:
                    print(f"\n⚠️  인덱스 없음 - 성능 저하 가능")
                
                # 샘플 데이터 조회 (처음 3개)
                if record_count > 0:
                    try:
                        print(f"\n📄 샘플 데이터 (최대 3개):")
                        rs = db.OpenRecordset(f"SELECT TOP 3 * FROM [{tdf.Name}]")
                        
                        row_num = 0
                        while not rs.EOF and row_num < 3:
                            row_num += 1
                            print(f"\n   레코드 #{row_num}:")
                            for field in rs.Fields:
                                value = field.Value
                                if value is not None:
                                    # 값이 너무 길면 자르기
                                    value_str = str(value)
                                    if len(value_str) > 50:
                                        value_str = value_str[:47] + "..."
                                    print(f"     {field.Name}: {value_str}")
                            rs.MoveNext()
                        
                        rs.Close()
                    except Exception as e:
                        print(f"   샘플 데이터 조회 실패: {str(e)[:50]}")
        
        print(f"\n{'='*70}")
        print(f"📊 테이블 요약: 총 {table_count}개 테이블, {total_records:,}개 레코드")
        print(f"{'='*70}")
        
        # ==================== 쿼리 분석 ====================
        print("\n" + "="*70)
        print("🔍 쿼리 분석")
        print("="*70)
        
        query_count = 0
        for qdf in db.QueryDefs:
            if not qdf.Name.startswith("~"):
                query_count += 1
                print(f"\n🔎 쿼리 #{query_count}: {qdf.Name}")
                print(f"   유형: {'선택 쿼리' if qdf.Type == 0 else '실행 쿼리'}")
                
                # 매개변수
                if qdf.Parameters.Count > 0:
                    print(f"   매개변수: {qdf.Parameters.Count}개")
                    for param in qdf.Parameters:
                        print(f"     • {param.Name} ({get_field_type_name(param.Type)})")
                
                # SQL 출력
                sql = qdf.SQL
                print(f"   SQL:")
                # SQL을 여러 줄로 출력
                for line in sql.split('\n')[:10]:  # 처음 10줄만
                    print(f"      {line}")
                if len(sql.split('\n')) > 10:
                    print(f"      ... ({len(sql.split('\n'))-10}줄 더)")
        
        if query_count == 0:
            print("\n   저장된 쿼리가 없습니다.")
        else:
            print(f"\n{'='*70}")
            print(f"🔍 쿼리 요약: 총 {query_count}개")
            print(f"{'='*70}")
        
        # ==================== 관계 분석 ====================
        print("\n" + "="*70)
        print("🔗 테이블 관계 분석")
        print("="*70)
        
        rel_count = 0
        try:
            for rel in db.Relations:
                rel_count += 1
                print(f"\n🔗 관계 #{rel_count}: {rel.Name}")
                print(f"   {rel.Table} ➡️  {rel.ForeignTable}")
                for field in rel.Fields:
                    print(f"   • {field.Name} = {field.ForeignName}")
        except:
            pass
        
        if rel_count == 0:
            print("\n   ⚠️  정의된 관계가 없습니다.")
            print("   💡 데이터 무결성을 위해 관계 설정을 권장합니다.")
        else:
            print(f"\n{'='*70}")
            print(f"🔗 관계 요약: 총 {rel_count}개")
            print(f"{'='*70}")
        
        # ==================== 폼 분석 ====================
        print("\n" + "="*70)
        print("📝 폼 분석")
        print("="*70)
        
        forms = access.CurrentProject.AllForms
        if forms.Count > 0:
            for i in range(forms.Count):
                form_obj = forms.Item(i)
                print(f"\n📄 폼 #{i+1}: {form_obj.Name}")
                print(f"   상태: {'로드됨' if form_obj.IsLoaded else '언로드'}")
        else:
            print("\n   폼이 없습니다.")
        
        print(f"\n{'='*70}")
        print(f"📝 폼 요약: 총 {forms.Count}개")
        print(f"{'='*70}")
        
        # ==================== 리포트 분석 ====================
        print("\n" + "="*70)
        print("📊 리포트 분석")
        print("="*70)
        
        reports = access.CurrentProject.AllReports
        if reports.Count > 0:
            for i in range(reports.Count):
                report_obj = reports.Item(i)
                print(f"\n📑 리포트 #{i+1}: {report_obj.Name}")
                print(f"   상태: {'로드됨' if report_obj.IsLoaded else '언로드'}")
        else:
            print("\n   리포트가 없습니다.")
        
        print(f"\n{'='*70}")
        print(f"📊 리포트 요약: 총 {reports.Count}개")
        print(f"{'='*70}")
        
        # ==================== VBA 분석 ====================
        print("\n" + "="*70)
        print("💻 VBA 코드 분석")
        print("="*70)
        
        try:
            vb_project = access.VBE.ActiveVBProject
            module_count = 0
            total_lines = 0
            
            for component in vb_project.VBComponents:
                module_count += 1
                line_count = component.CodeModule.CountOfLines
                total_lines += line_count
                
                print(f"\n💻 모듈 #{module_count}: {component.Name}")
                print(f"   유형: {get_vba_type_name(component.Type)}")
                print(f"   코드 라인: {line_count}줄")
                
                # 프로시저 찾기
                procedures = []
                code_module = component.CodeModule
                for i in range(1, min(line_count + 1, 500)):  # 처음 500줄만 검사
                    try:
                        line = code_module.Lines(i, 1).strip()
                        if any(line.startswith(kw) for kw in ['Sub ', 'Function ', 'Private Sub ', 'Public Sub ', 'Private Function ', 'Public Function ']):
                            proc_name = line.split('(')[0].split()[-1]
                            if proc_name not in procedures:
                                procedures.append(proc_name)
                    except:
                        break
                
                if procedures:
                    print(f"   프로시저: {len(procedures)}개")
                    for proc in procedures[:5]:  # 처음 5개만
                        print(f"     • {proc}()")
                    if len(procedures) > 5:
                        print(f"     ... 외 {len(procedures)-5}개")
            
            print(f"\n{'='*70}")
            print(f"💻 VBA 요약: {module_count}개 모듈, 총 {total_lines}줄")
            print(f"{'='*70}")
            
        except Exception as e:
            print("\n⚠️  VBA 프로젝트에 접근할 수 없습니다.")
            print(f"   원인: {str(e)[:100]}")
            print("   💡 Access에서 [파일] → [옵션] → [보안 센터] → [매크로 설정]에서")
            print("      'VBA 프로젝트 개체 모델에 안전하게 액세스' 체크 필요")
        
        # ==================== 개선 제안 ====================
        print("\n" + "="*70)
        print("💡 Claude의 개선 제안")
        print("="*70)
        
        suggestions = []
        
        # 인덱스 체크
        for tdf in db.TableDefs:
            if not tdf.Name.startswith("MSys") and not tdf.Name.startswith("~"):
                if len(tdf.Indexes) == 0:
                    suggestions.append(f"🟡 테이블 '{tdf.Name}'에 인덱스가 없습니다. 검색 성능 향상을 위해 주요 필드에 인덱스를 추가하세요.")
        
        # 관계 체크
        if rel_count == 0 and table_count > 1:
            suggestions.append(f"🟡 테이블 간 관계가 정의되지 않았습니다. 데이터 무결성을 위해 관계를 설정하세요.")
        
        # 쿼리 체크
        if query_count == 0:
            suggestions.append(f"🟢 저장된 쿼리가 없습니다. 자주 사용하는 검색은 쿼리로 저장하면 편리합니다.")
        
        if suggestions:
            for i, sugg in enumerate(suggestions, 1):
                print(f"\n{i}. {sugg}")
        else:
            print("\n✅ 특별한 개선 사항이 발견되지 않았습니다!")
        
        # ==================== 최종 요약 ====================
        print("\n" + "="*70)
        print("✅ 분석 완료!")
        print("="*70)
        print(f"📊 전체 요약:")
        print(f"   • 테이블: {table_count}개 ({total_records:,}개 레코드)")
        print(f"   • 쿼리: {query_count}개")
        print(f"   • 관계: {rel_count}개")
        print(f"   • 폼: {forms.Count}개")
        print(f"   • 리포트: {reports.Count}개")
        try:
            print(f"   • VBA 모듈: {module_count}개 ({total_lines}줄)")
        except:
            print(f"   • VBA 모듈: 접근 불가")
        
        print(f"\n분석 완료 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70)
        
        # Access 종료
        access.CloseCurrentDatabase()
        access.Quit()
        
    except Exception as e:
        print(f"\n❌ 오류 발생: {e}")
        print(f"\n상세 오류 정보:")
        import traceback
        traceback.print_exc()
        return False
    
    return True


def get_field_type_name(type_code):
    """필드 타입 코드를 이름으로 변환"""
    types = {
        1: "YESNO",
        2: "BYTE",
        3: "INTEGER",
        4: "LONG",
        5: "CURRENCY",
        6: "SINGLE",
        7: "DOUBLE",
        8: "DATETIME",
        10: "TEXT",
        12: "MEMO",
        16: "BIGINT",
        20: "BIGINT"
    }
    return types.get(type_code, f"Unknown({type_code})")


def get_vba_type_name(type_code):
    """VBA 컴포넌트 타입을 이름으로 변환"""
    types = {
        1: "표준 모듈",
        2: "클래스 모듈",
        3: "폼 모듈",
        100: "문서 모듈"
    }
    return types.get(type_code, f"기타({type_code})")


if __name__ == "__main__":
    print("\n" + "🚀 " + "="*66 + " 🚀")
    print("   Database1.accdb 완전 분석 도구")
    print("🚀 " + "="*66 + " 🚀\n")
    
    success = analyze_database()
    
    if success:
        print("\n✨ 분석이 성공적으로 완료되었습니다!")
    else:
        print("\n⚠️  분석 중 문제가 발생했습니다.")
    
    input("\n계속하려면 Enter를 누르세요...")