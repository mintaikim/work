import os
import shutil
import hashlib
from pathlib import Path
from datetime import datetime

# ------------------------------------------------
# 사용자 설정
# ------------------------------------------------
SOURCE_DIRS = [
    "d:/다운로드",
    "g:/",
    "h:/",
    "k:/"
    #"k:/300"
    
]

DEST_ROOT = Path(r"j:/정리드라이브")
REPORT_FILE = Path(r"j:/정리_보고서드라이브.txt")

DEST_ROOT.mkdir(parents=True, exist_ok=True)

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
# 드라이브명을 폴더명으로 사용하여 경로 변환
# 예: i:/A/B/C.txt → k:/정리완료/i/A/B/C.txt
# ------------------------------------------------
def build_dest_path(src: Path):
    drive = src.drive.replace(":", "").lower()     # i:, d: → i, d
    rel = Path(*src.parts[1:])                     # 전체 경로 유지
    return DEST_ROOT / drive / rel

# ------------------------------------------------
# 리포트 기록
# ------------------------------------------------
def log(msg: str):
    with open(REPORT_FILE, "a", encoding="utf-8") as f:
        f.write(msg + "\n")

# ------------------------------------------------
# 메인 처리
# 1) SOURCE_DIR 내부 중복 제거
# 2) SOURCE_DIR 간 중복 제거
# 3) 대표 파일 1개만 DEST로 복사
# ------------------------------------------------
def main():
    log("\n========================================")
    log(f"실행 시각: {datetime.now()}")
    log("========================================\n")

    hash_map = {}   # 해시 : 대표 파일 경로
    duplicate_map = {}  # 해시 : 중복 파일 리스트

    # -------------------------------
    # 1) 전체 파일 스캔
    # -------------------------------
    for src_dir in SOURCE_DIRS:
        for root, dirs, files in os.walk(src_dir):
            for file in files:
                src_path = Path(root) / file

                try:
                    h = file_hash(src_path)
                except Exception as e:
                    log(f"[ERROR] {src_path} : {e}")
                    continue

                if h not in hash_map:
                    hash_map[h] = src_path
                    duplicate_map[h] = [src_path]
                else:
                    duplicate_map[h].append(src_path)

    # -------------------------------
    # 2) 리포트: 중복 파일 목록 출력
    # -------------------------------
    for h, paths in duplicate_map.items():
        if len(paths) > 1:
            log("\n[중복 발견]")
            for p in paths:
                log(f"   - {p}")
            log(f" → 대표 파일: {hash_map[h]}\n")

    # -------------------------------
    # 3) 대표 파일만 DEST_ROOT 에 복사
    # -------------------------------
    log("\n=== 복사 시작 ===\n")

    for h, rep in hash_map.items():
        dest_path = build_dest_path(rep)
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            shutil.copy2(rep, dest_path)
            log(f"[복사됨] {rep} → {dest_path}")
        except Exception as e:
            log(f"[복사 실패] {rep} : {e}")

    log("\n=== 작업 완료 ===\n")

    print("정리가 완료되었습니다. 보고서를 확인하세요.")


if __name__ == "__main__":
    main()


