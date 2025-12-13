import os
import shutil
from pathlib import Path
from datetime import datetime

# ================================================
# 사용자 설정 영역
# ================================================

# 검사할 디렉토리 목록
TARGET_DIRS = [
    "H:/정리     드라이브",
    # "d:/test_folder",
    # 추가 경로를 여기에 입력하세요
]

# 보고서 파일 경로
REPORT_FILE = Path(r"h:/빈폴더_삭제_보고서.txt")

# ================================================

# ------------------------------------------------
# 리포트 기록
# ------------------------------------------------
def log(msg: str):
    print(msg)
    with open(REPORT_FILE, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

# ------------------------------------------------
# 폴더가 비어있는지 확인
# ------------------------------------------------
def is_empty_folder(path: Path):
    """폴더가 완전히 비어있는지 확인 (하위 폴더도 모두 비어있어야 함)"""
    try:
        # 폴더 내용물 확인
        items = list(path.iterdir())
        
        # 아무것도 없으면 비어있음
        if not items:
            return True
        
        # 하위 항목이 모두 빈 폴더인 경우에만 True
        for item in items:
            if item.is_file():
                return False
            elif item.is_dir():
                if not is_empty_folder(item):
                    return False
        
        return True
    except PermissionError:
        return False
    except Exception as e:
        log(f"[ERROR] 폴더 확인 오류 {path}: {e}")
        return False

# ------------------------------------------------
# 빈 폴더 삭제 (재귀적으로 반복)
# ------------------------------------------------
def remove_empty_folders(root_path: Path, iteration: int = 1):
    """
    빈 폴더를 삭제하고, 삭제로 인해 새롭게 비게 된 폴더도 삭제
    """
    deleted_count = 0
    log(f"\n--- {iteration}회차 검사 시작 ---")
    
    # 하위 폴더부터 검사 (bottom-up)
    folders_to_check = []
    
    for root, dirs, files in os.walk(root_path, topdown=False):
        for dir_name in dirs:
            folder_path = Path(root) / dir_name
            folders_to_check.append(folder_path)
    
    # 각 폴더가 비어있는지 확인하고 삭제
    for folder_path in folders_to_check:
        if not folder_path.exists():
            continue
            
        if is_empty_folder(folder_path):
            try:
                shutil.rmtree(folder_path)
                deleted_count += 1
                log(f"[삭제됨] {folder_path}")
            except Exception as e:
                log(f"[ERROR] 삭제 실패 {folder_path}: {e}")
    
    log(f"--- {iteration}회차 완료: {deleted_count}개 폴더 삭제 ---")
    
    return deleted_count

# ------------------------------------------------
# 메인 처리
# ------------------------------------------------
def main():
    print("=" * 60)
    print("빈 폴더 삭제 프로그램")
    print("=" * 60)
    
    # 설정 확인
    print("\n현재 설정:")
    print(f"\n대상 디렉토리 ({len(TARGET_DIRS)}개):")
    for d in TARGET_DIRS:
        print(f"  - {d}")
    print(f"\n보고서: {REPORT_FILE}")
    print("=" * 60)
    
    # 경로 유효성 검사
    if not TARGET_DIRS:
        print("\n오류: 대상 디렉토리가 설정되지 않았습니다.")
        return
    
    # 최종 확인
    response = input("\n빈 폴더들이 영구 삭제됩니다. 계속하시겠습니까? (yes/no): ")
    if response.lower() != 'yes':
        print("작업이 취소되었습니다.")
        return
    
    # 작업 시작
    log("\n" + "=" * 60)
    log(f"실행 시각: {datetime.now()}")
    log("=" * 60)
    
    total_deleted = 0
    
    for target_dir in TARGET_DIRS:
        target_path = Path(target_dir)
        
        if not target_path.exists():
            log(f"\n[경고] 경로가 존재하지 않음: {target_dir}")
            continue
        
        if not target_path.is_dir():
            log(f"\n[경고] 폴더가 아님: {target_dir}")
            continue
        
        log(f"\n{'=' * 60}")
        log(f"처리 중: {target_dir}")
        log(f"{'=' * 60}")
        
        # 반복적으로 빈 폴더 삭제
        iteration = 1
        while True:
            deleted = remove_empty_folders(target_path, iteration)
            total_deleted += deleted
            
            # 더 이상 삭제할 폴더가 없으면 종료
            if deleted == 0:
                log(f"\n더 이상 삭제할 빈 폴더가 없습니다.")
                break
            
            iteration += 1
            
            # 무한 루프 방지 (최대 100회)
            if iteration > 100:
                log(f"\n[경고] 최대 반복 횟수 도달")
                break
    
    # 결과 요약
    log("\n" + "=" * 60)
    log("=== 작업 완료 ===")
    log(f"총 삭제된 폴더 수: {total_deleted}개")
    log("=" * 60 + "\n")
    
    print(f"\n정리가 완료되었습니다. 삭제된 폴더: {total_deleted}개")
    print(f"보고서: {REPORT_FILE}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n작업이 사용자에 의해 중단되었습니다.")
    except Exception as e:
        print(f"\n오류 발생: {e}")
        import traceback
        traceback.print_exc()