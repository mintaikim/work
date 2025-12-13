import os
import shutil
import hashlib
from pathlib import Path
from datetime import datetime

# --------------------------------------------------------
# 설정
# --------------------------------------------------------
SOURCE_DIRS = [
    Path("i:/지식"),
    Path("i:/화장품")
]

DEST_ROOT = Path("k:/정리완료")
REPORT_FILE = Path("k:/정리_리포트.txt")

DEST_ROOT.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------
# 리포트 기록
# --------------------------------------------------------
def write_report(msg):
    with open(REPORT_FILE, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


# --------------------------------------------------------
# 파일 해시(내용 기반 중복)
# --------------------------------------------------------
def file_hash(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------
# 1단계: 각 폴더 내부 중복 제거
# --------------------------------------------------------
def remove_internal_duplicates(source_root, global_hash_map):
    local_hash_map = {}   # 폴더 내부 전용

    for root, dirs, files in os.walk(source_root):
        for file in files:
            src_path = Path(root) / file
            try:
                h = file_hash(src_path)
            except Exception as e:
                write_report(f"[오류] {src_path}: {e}")
                continue

            if h in local_hash_map:
                # 내부 중복
                write_report(f"[내부 중복 제거] {src_path} == {local_hash_map[h]}")
                continue
            else:
                local_hash_map[h] = src_path
                global_hash_map[h].append(src_path)  # 전체 목록에도 추가


# --------------------------------------------------------
# 2단계: 폴더 간 중복 처리
# --------------------------------------------------------
def detect_cross_duplicates(global_hash_map):
    # 같은 해시가 2개 이상이면 폴더 간 중복 가능성
    for h, paths in global_hash_map.items():
        if len(paths) > 1:
            write_report("[폴더간 중복] " + " , ".join(str(p) for p in paths))


# --------------------------------------------------------
# 3단계: 정리폴더에 원본 구조 유지하여 복사
# --------------------------------------------------------
def copy_to_dest(source_root):
    folder_name = source_root.name                     # 지식 / 화장품
    target_base = DEST_ROOT / folder_name             # k:/정리완료/지식

    for root, dirs, files in os.walk(source_root):
        for file in files:
            src_path = Path(root) / file
            relative = src_path.relative_to(source_root)
            dest_path = target_base / relative

            dest_path.parent.mkdir(parents=True, exist_ok=True)

            if dest_path.exists():
                write_report(f"[스킵:이미존재] {dest_path}")
                continue

            shutil.copy2(src_path, dest_path)
            write_report(f"[복사됨] {src_path} → {dest_path}")


# --------------------------------------------------------
# 메인 실행
# --------------------------------------------------------
def main():
    write_report("\n==========================")
    write_report(f"실행: {datetime.now()}")
    write_report("==========================\n")

    from collections import defaultdict
    global_hash_map = defaultdict(list)

    # 1단계: 각 폴더 내부 중복 제거
    for src in SOURCE_DIRS:
        write_report(f"\n--- 내부 중복 검사: {src} ---")
        remove_internal_duplicates(src, global_hash_map)

    # 2단계: 폴더 간 중복 검사
    write_report("\n--- 폴더 간 중복 검사 ---")
    detect_cross_duplicates(global_hash_map)

    # 3단계: 결과 복사
    write_report("\n--- 파일 복사 ---")
    for src in SOURCE_DIRS:
        copy_to_dest(src)

    write_report("\n=== 작업 완료 ===\n")
    print("정리 완료! 리포트를 확인하세요.")


if __name__ == "__main__":
    main()
