import os
import hashlib
from pathlib import Path
from datetime import datetime

# ================================================
# 사용자 설정 영역
# ================================================

# 원본 디렉토리 (이 경로의 파일들은 삭제되지 않고 기준이 됩니다)
SOURCE_DIRS = [
    "C:Users/kim/Downloads",
    # "c:/program",
    # 추가 경로를 여기에 입력하세요
]

# 대상 디렉토리 (이 경로에서 중복 파일이 삭제됩니다)
TARGET_DIRS = [
    "H:/정리드라이브/d/다운로드",
    # "d:/program2",
    # 추가 경로를 여기에 입력하세요
]

# 보고서 파일 경로
REPORT_FILE = Path(r"h:/삭제_보고서.txt")

# ================================================

# ------------------------------------------------
# 해시 계산 (중복 판단)
# ------------------------------------------------
def file_hash(path: Path, block_size=65536):
    hasher = hashlib.md5()
    with open(path, "rb") as f:
        buf = f.read(block_size)
        while buf:
            hasher.update(buf)
            buf = f.read(block_size)
    return hasher.hexdigest()

# ------------------------------------------------
# 리포트 기록
# ------------------------------------------------
def log(msg: str):
    print(msg)
    with open(REPORT_FILE, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

# ------------------------------------------------
# 메인 처리
# 1) 원본 드라이브 파일 해시 수집
# 2) 대상 드라이브 파일 중 원본에 있는 것 삭제
# ------------------------------------------------
def main():
    print("=" * 60)
    print("중복 파일 삭제 프로그램")
    print("=" * 60)
    
    # 설정 확인
    print("\n현재 설정:")
    print(f"\n원본 디렉토리 ({len(SOURCE_DIRS)}개):")
    for d in SOURCE_DIRS:
        print(f"  - {d}")
    print(f"\n대상 디렉토리 ({len(TARGET_DIRS)}개):")
    for d in TARGET_DIRS:
        print(f"  - {d}")
    print(f"\n보고서: {REPORT_FILE}")
    print("=" * 60)
    
    # 경로 유효성 검사
    if not SOURCE_DIRS:
        print("\n오류: 원본 디렉토리가 설정되지 않았습니다.")
        return
    
    if not TARGET_DIRS:
        print("\n오류: 대상 디렉토리가 설정되지 않았습니다.")
        return
    
    # 최종 확인
    response = input("\n대상 디렉토리의 중복 파일이 영구 삭제됩니다. 계속하시겠습니까? (yes/no): ")
    if response.lower() != 'yes':
        print("작업이 취소되었습니다.")
        return
    
    # 작업 시작
    log("\n========================================")
    log(f"실행 시각: {datetime.now()}")
    log("========================================\n")
    
    source_hash_map = {}  # 원본 파일의 해시 : 경로

    # -------------------------------
    # 1) 원본 드라이브 파일 스캔
    # -------------------------------
    log("=== 원본 디렉토리 파일 스캔 중 ===\n")
    
    for src_dir in SOURCE_DIRS:
        if not os.path.exists(src_dir):
            log(f"[경고] 경로가 존재하지 않음: {src_dir}")
            continue
            
        for root, dirs, files in os.walk(src_dir):
            for file in files:
                src_path = Path(root) / file
                
                try:
                    print(f"스캔 중: {src_path}")
                    h = file_hash(src_path)
                    source_hash_map[h] = src_path
                except Exception as e:
                    log(f"[ERROR] {src_path} : {e}")
                    continue

    log(f"\n원본 파일 총 {len(source_hash_map)}개 스캔 완료\n")

    # -------------------------------
    # 2) 대상 드라이브 파일 스캔 및 삭제
    # -------------------------------
    log("=== 대상 디렉토리 중복 파일 확인 및 삭제 ===\n")
    
    deleted_count = 0
    error_count = 0
    
    for tgt_dir in TARGET_DIRS:
        if not os.path.exists(tgt_dir):
            log(f"[경고] 경로가 존재하지 않음: {tgt_dir}")
            continue
            
        for root, dirs, files in os.walk(tgt_dir):
            for file in files:
                tgt_path = Path(root) / file
                
                try:
                    print(f"확인 중: {tgt_path}")
                    h = file_hash(tgt_path)
                    
                    # 원본에 동일한 파일이 있으면 삭제
                    if h in source_hash_map:
                        os.remove(tgt_path)
                        deleted_count += 1
                        log(f"[삭제됨] {tgt_path}")
                        log(f"   → 원본: {source_hash_map[h]}\n")
                        
                except Exception as e:
                    error_count += 1
                    log(f"[ERROR] {tgt_path} : {e}")
                    continue

    # -------------------------------
    # 3) 결과 요약
    # -------------------------------
    log("\n========================================")
    log("=== 작업 완료 ===")
    log(f"원본 파일 수: {len(source_hash_map)}개")
    log(f"대상에서 삭제된 파일 수: {deleted_count}개")
    log(f"오류 발생: {error_count}개")
    log("========================================\n")

    print(f"\n정리가 완료되었습니다. 삭제된 파일: {deleted_count}개")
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