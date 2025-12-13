import os
import hashlib
import shutil
from pathlib import Path
import datetime

# -----------------------
# 🔧 설정 부분
# -----------------------
SOURCE_FOLDERS = [
    
    r"D:",
    r"E:"
]

TARGET_FOLDER = r"F:\정리완료"

LOG_FILE = "merge_log.txt"

# -----------------------
# 🔧 기능 함수
# -----------------------
def sha256_hash(filepath):
    """파일 내용을 SHA256으로 해싱"""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_log(msg):
    """로그 파일 저장"""
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    print(msg)


# -----------------------
# 🚀 메인 로직
# -----------------------
def merge_folders():
    write_log("\n=== 정리 시작: {} ===".format(datetime.datetime.now()))
    hash_table = {}

    for src_root in SOURCE_FOLDERS:
        write_log(f"\n▶ 스캔 중: {src_root}")
        for root, dirs, files in os.walk(src_root):

            for filename in files:
                src_path = os.path.join(root, filename)

                try:
                    file_hash = sha256_hash(src_path)
                except:
                    write_log(f"[해시 실패] {src_path}")
                    continue

                # 첫 등장한 파일
                if file_hash not in hash_table:
                    hash_table[file_hash] = src_path

                    # 상대 경로 생성
                    rel_path = os.path.relpath(src_path, start=src_root)
                    dst_path = os.path.join(TARGET_FOLDER, rel_path)

                    # 폴더 생성
                    Path(os.path.dirname(dst_path)).mkdir(parents=True, exist_ok=True)

                    # 파일 복사
                    try:
                        shutil.copy2(src_path, dst_path)
                        write_log(f"[복사] {src_path} → {dst_path}")
                    except Exception as e:
                        write_log(f"[복사 실패] {src_path} :: {e}")

                # 중복 파일 (같은 내용)
                else:
                    write_log(f"[중복 건너뜀] {src_path}")

    write_log("\n=== 정리 완료 ===")


# -----------------------
# 실행
# -----------------------
if __name__ == "__main__":
    merge_folders()
