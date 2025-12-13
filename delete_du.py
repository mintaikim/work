import os
import hashlib
from pathlib import Path
from datetime import datetime

# ------------------------------------------------
# 사용자 설정
# ------------------------------------------------
C_DRIVE_DIRS = [
    "g:/2003s"
    #"c:/program"
]

D_DRIVE_DIRS = [
    "g:/2003d"
    #"d:/program2"
]

REPORT_FILE = Path(r"g:/삭제_보고서.txt")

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
# 1) C 드라이브 파일 해시 수집
# 2) D 드라이브 파일 중 C에 있는 것 삭제
# ------------------------------------------------
def main():
    log("\n========================================")
    log(f"실행 시각: {datetime.now()}")
    log("========================================\n")

    c_hash_map = {}  # C드라이브 파일의 해시 : 경로

    # -------------------------------
    # 1) C 드라이브 파일 스캔
    # -------------------------------
    log("=== C 드라이브 파일 스캔 중 ===\n")
    
    for c_dir in C_DRIVE_DIRS:
        if not os.path.exists(c_dir):
            log(f"[경고] 경로가 존재하지 않음: {c_dir}")
            continue
            
        for root, dirs, files in os.walk(c_dir):
            for file in files:
                c_path = Path(root) / file
                
                try:
                    print(f"스캔 중: {c_path}")
                    h = file_hash(c_path)
                    c_hash_map[h] = c_path
                except Exception as e:
                    log(f"[ERROR] {c_path} : {e}")
                    continue

    log(f"\nC 드라이브 파일 총 {len(c_hash_map)}개 스캔 완료\n")

    # -------------------------------
    # 2) D 드라이브 파일 스캔 및 삭제
    # -------------------------------
    log("=== D 드라이브 중복 파일 확인 및 삭제 ===\n")
    
    deleted_count = 0
    error_count = 0
    
    for d_dir in D_DRIVE_DIRS:
        if not os.path.exists(d_dir):
            log(f"[경고] 경로가 존재하지 않음: {d_dir}")
            continue
            
        for root, dirs, files in os.walk(d_dir):
            for file in files:
                d_path = Path(root) / file
                
                try:
                    print(f"확인 중: {d_path}")
                    h = file_hash(d_path)
                    
                    # C 드라이브에 동일한 파일이 있으면 삭제
                    if h in c_hash_map:
                        os.remove(d_path)
                        deleted_count += 1
                        log(f"[삭제됨] {d_path}")
                        log(f"   → C드라이브 원본: {c_hash_map[h]}\n")
                        
                except Exception as e:
                    error_count += 1
                    log(f"[ERROR] {d_path} : {e}")
                    continue

    # -------------------------------
    # 3) 결과 요약
    # -------------------------------
    log("\n========================================")
    log("=== 작업 완료 ===")
    log(f"C 드라이브 파일 수: {len(c_hash_map)}개")
    log(f"D 드라이브에서 삭제된 파일 수: {deleted_count}개")
    log(f"오류 발생: {error_count}개")
    log("========================================\n")

    print(f"\n정리가 완료되었습니다. 삭제된 파일: {deleted_count}개")
    print(f"보고서: {REPORT_FILE}")


if __name__ == "__main__":
    # 안전을 위한 확인
    response = input("D 드라이브의 중복 파일이 영구 삭제됩니다. 계속하시겠습니까? (yes/no): ")
    if response.lower() == 'yes':
        main()
    else:
        print("작업이 취소되었습니다.")