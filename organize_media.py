#!/usr/bin/env python3
# organize_media_fixed.py
# Python 3.8+
# Dependencies:
# pip install pillow imagehash pandas openpyxl python-magic-bin tqdm

import os
import shutil
import hashlib
import subprocess
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import imagehash
from PIL import Image, UnidentifiedImageError
import magic
import pandas as pd
from tqdm import tqdm

# -----------------------------
# 설정 (경로는 슬래시 / 사용)
# -----------------------------
# 실제로 파일이 들어있는 폴더들로 편집하세요.
SOURCE_FOLDERS = [
    "i:/지식",
    "i:/화장품"
    
    # "E:/YourOtherFolder",
]

# 최종 결과 root (예: F:/정리완료)
DEST = "k:/정리완료"

# 동작 옵션
DRY_RUN = False                # True: 복사/삭제 수행하지 않음 (리포트만 생성)
PHASH_THRESHOLD = 4
KEEP_LARGER_IF_SIMILAR = True
REMOVE_ZERO_SIZE = True
CLEAN_EMPTY_FOLDERS = True

# -----------------------------
# 리포트 파일 이름 (자동 생성)
# -----------------------------
now_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
REPORT_DIR = os.path.join(DEST, "report")
REPORT_XLSX = os.path.join(REPORT_DIR, f"duplicate_report_{now_str}.xlsx")
REPORT_HTML = os.path.join(REPORT_DIR, f"duplicate_report_{now_str}.html")

# -----------------------------
# 유틸 함수
# -----------------------------
def is_image(path):
    try:
        m = magic.from_file(path, mime=True)
        return m and m.startswith("image")
    except:
        return False

def is_video(path):
    try:
        m = magic.from_file(path, mime=True)
        return m and m.startswith("video")
    except:
        return False

def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

def compute_phash(path):
    try:
        with Image.open(path) as img:
            return imagehash.phash(img)
    except UnidentifiedImageError:
        return None
    except Exception:
        return None

def get_image_size(path):
    try:
        with Image.open(path) as img:
            return img.size  # (width, height)
    except:
        return (0,0)

def ffprobe_info(path):
    """ffprobe로 비디오 메타 정보(해상도, bitrate) 추출."""
    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height,bit_rate",
            "-of", "default=noprint_wrappers=1:nokey=1",
            path
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
        out = res.stdout.strip().splitlines()
        if len(out) >= 2:
            width = int(out[0]) if out[0].isdigit() else 0
            height = int(out[1]) if out[1].isdigit() else 0
            bitrate = int(out[2]) if len(out) >=3 and out[2].isdigit() else 0
            return {"width": width, "height": height, "bitrate": bitrate}
    except Exception:
        pass
    return {"width":0,"height":0,"bitrate":0}

def get_year_for_file(path):
    try:
        if is_image(path):
            with Image.open(path) as img:
                exif = img._getexif()
                if exif:
                    dto = exif.get(36867) or exif.get(306)
                    if dto:
                        try:
                            return str(int(dto.split(":")[0]))
                        except:
                            pass
    except:
        pass
    try:
        mtime = os.path.getmtime(path)
        return str(datetime.fromtimestamp(mtime).year)
    except:
        return "unknown"

def normalize_name(name):
    import re
    base, ext = os.path.splitext(name)
    patterns = [
        r"\s*\(\d+\)$",
        r"\s*\(\d+\)\.\w+$",
        r"\s*-\s*copy$",
        r"\s*\(복사본\)$",
        r"\s*copy\s*\d*$",
        r"\s*\-\s*복사본$",
    ]
    new = base
    for p in patterns:
        new = re.sub(p, "", new, flags=re.IGNORECASE)
    return new.strip() + ext.lower()

def make_dest_path(kind, year, src_path):
    base_name = os.path.basename(src_path)
    base_name = normalize_name(base_name)
    dest_dir = os.path.join(DEST, kind, year)
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, base_name)
    counter = 1
    name_only, ext = os.path.splitext(base_name)
    final = dest_path
    while os.path.exists(final):
        final = os.path.join(dest_dir, f"{name_only}_{counter}{ext}")
        counter += 1
    return final

# -----------------------------
# (1) 스캔: 모든 파일 수집 및 용량0 삭제
# -----------------------------
print("1) 스캔 중... (용량 0 파일 삭제 옵션 =", REMOVE_ZERO_SIZE, ")")
all_files = []
for root in SOURCE_FOLDERS:
    if not os.path.exists(root):
        print(f"  경고: 경로가 존재하지 않음 -> {root}")
        continue
    for dirpath, dirnames, filenames in os.walk(root):
        for fname in filenames:
            full = os.path.join(dirpath, fname)
            try:
                if REMOVE_ZERO_SIZE and os.path.getsize(full) == 0:
                    print("  - 용량0 파일 삭제:", full)
                    if not DRY_RUN:
                        try: os.remove(full)
                        except: pass
                    continue
            except:
                continue
            all_files.append(full)

print(f"  총 파일 수집: {len(all_files)}")

# -----------------------------
# (2) 유형 판별 및 메타 추출
# -----------------------------
images = []
videos = []
docs = []

print("2) 유형 분류 및 해시/메타 추출...")
for p in tqdm(all_files):
    try:
        if is_image(p):
            ph = compute_phash(p)
            sha = file_sha256(p)
            w,h = get_image_size(p)
            size = os.path.getsize(p)
            images.append({"path":p, "phash":ph, "sha":sha, "width":w, "height":h, "size":size, "year":get_year_for_file(p)})
        elif is_video(p):
            info = ffprobe_info(p)
            sha = file_sha256(p)
            size = os.path.getsize(p)
            videos.append({"path":p, "sha":sha, "width":info["width"], "height":info["height"], "bitrate":info["bitrate"], "size":size, "year":get_year_for_file(p)})
        else:
            sha = file_sha256(p)
            size = os.path.getsize(p)
            docs.append({"path":p, "sha":sha, "size":size, "year":get_year_for_file(p)})
    except Exception as e:
        print("  [메타추출 실패]", p, e)

# -----------------------------
# (3) 이미지 phash 그룹화
# -----------------------------
print("3) 이미지 유사도 그룹화 (phash 기준)...")
phash_groups = []
used = set()

for i, item in enumerate(images):
    if item["path"] in used:
        continue
    group = [item]
    used.add(item["path"])
    if item["phash"] is None:
        phash_groups.append(group)
        continue
    for j in range(i+1, len(images)):
        other = images[j]
        if other["path"] in used:
            continue
        if other["phash"] is None:
            continue
        dist = (item["phash"] - other["phash"])
        if dist <= PHASH_THRESHOLD:
            group.append(other)
            used.add(other["path"])
    phash_groups.append(group)

print(f"  이미지 그룹 수: {len(phash_groups)}")

# -----------------------------
# (4) 비디오 그룹화 (sha 기준)
# -----------------------------
print("4) 동영상 그룹화 (sha 우선)...")
video_groups = []
sha_map = defaultdict(list)
for v in videos:
    sha_map[v["sha"]].append(v)
for sha, lst in sha_map.items():
    video_groups.append(lst)

# -----------------------------
# (5) 문서 그룹화 (sha 동일 기준)
# -----------------------------
print("5) 문서 그룹화 (sha 동일 기준)...")
doc_groups = []
sha_map2 = defaultdict(list)
for d in docs:
    sha_map2[d["sha"]].append(d)
for sha,lst in sha_map2.items():
    doc_groups.append(lst)

# -----------------------------
# (6) 대표본 선택 규칙 및 복사 (또는 dry-run)
# -----------------------------
records = []

def choose_best_image(group):
    sha_groups = defaultdict(list)
    for it in group:
        sha_groups[it["sha"]].append(it)
    same_sha_candidates = [item for sha,lst in sha_groups.items() for item in lst if len(lst) > 1]
    cand = same_sha_candidates if same_sha_candidates else group
    cand_sorted = sorted(cand, key=lambda x: (x["width"]*x["height"], x["size"]), reverse=True)
    return cand_sorted[0]

def choose_best_video(group):
    sha_groups = defaultdict(list)
    for it in group:
        sha_groups[it["sha"]].append(it)
    cand = group
    for sha,lst in sha_groups.items():
        if len(lst) > 1:
            cand = lst
            break
    cand_sorted = sorted(cand, key=lambda x: (x["width"]*x["height"], x.get("bitrate",0), x["size"]), reverse=True)
    return cand_sorted[0]

def choose_best_doc(group):
    if len(group) == 1:
        return group[0]
    sorted_docs = sorted(group, key=lambda x: (x["size"]), reverse=True)
    return sorted_docs[0]

print("6) 대표본 선택 및 복사(또는 dry-run 기록)...")

for group in tqdm(phash_groups):
    best = choose_best_image(group)
    dest = make_dest_path("Photos", best["year"], best["path"])
    for it in group:
        records.append({
            "type":"image",
            "group_size": len(group),
            "chosen": best["path"],
            "candidate": it["path"],
            "chosen_dest": dest if it["path"]==best["path"] else "",
            "width": it.get("width",0),
            "height": it.get("height",0),
            "size": it.get("size",0),
        })
    if not DRY_RUN:
        try:
            shutil.copy2(best["path"], dest)
        except Exception as e:
            print("  복사 실패:", best["path"], e)
    else:
        print("DRY RUN: 복사 예정:", best["path"], "->", dest)

for group in tqdm(video_groups):
    best = choose_best_video(group)
    dest = make_dest_path("Videos", best["year"], best["path"])
    for it in group:
        records.append({
            "type":"video",
            "group_size": len(group),
            "chosen": best["path"],
            "candidate": it["path"],
            "chosen_dest": dest if it["path"]==best["path"] else "",
            "width": it.get("width",0),
            "height": it.get("height",0),
            "bitrate": it.get("bitrate",0),
            "size": it.get("size",0),
        })
    if not DRY_RUN:
        try:
            shutil.copy2(best["path"], dest)
        except Exception as e:
            print("  복사 실패:", best["path"], e)
    else:
        print("DRY RUN: 복사 예정:", best["path"], "->", dest)

for group in tqdm(doc_groups):
    best = choose_best_doc(group)
    dest = make_dest_path("Docs", best["year"], best["path"])
    for it in group:
        records.append({
            "type":"doc",
            "group_size": len(group),
            "chosen": best["path"],
            "candidate": it["path"],
            "chosen_dest": dest if it["path"]==best["path"] else "",
            "size": it.get("size",0),
        })
    if not DRY_RUN:
        try:
            shutil.copy2(best["path"], dest)
        except Exception as e:
            print("  복사 실패:", best["path"], e)
    else:
        print("DRY RUN: 복사 예정:", best["path"], "->", dest)

# -----------------------------
# (7) 빈 폴더 정리
# -----------------------------
if CLEAN_EMPTY_FOLDERS:
    print("7) 빈 폴더 정리...")
    for root in SOURCE_FOLDERS:
        for dirpath, dirnames, filenames in os.walk(root, topdown=False):
            try:
                if not dirnames and not filenames:
                    print("  빈 폴더 삭제:", dirpath)
                    if not DRY_RUN:
                        try:
                            os.rmdir(dirpath)
                        except:
                            pass
            except:
                pass

# -----------------------------
# (8) 리포트 생성 (항목 없어도 기본 파일 생성)
# -----------------------------
print("8) 리포트 생성...")
os.makedirs(REPORT_DIR, exist_ok=True)
df = pd.DataFrame(records)
if not df.empty:
    df.to_excel(REPORT_XLSX, index=False)
    df.to_html(REPORT_HTML, index=False)
    print("  리포트 생성:", REPORT_XLSX)
    print("  리포트 생성:", REPORT_HTML)
else:
    # 빈 리포트라도 최소한의 파일 생성
    df_empty = pd.DataFrame([{"note":"No groups found - check SOURCE_FOLDERS or PHASH_THRESHOLD/DRY_RUN"}])
    df_empty.to_excel(REPORT_XLSX, index=False)
    df_empty.to_html(REPORT_HTML, index=False)
    print("  (빈) 리포트 생성:", REPORT_XLSX)
    print("  (빈) 리포트 생성:", REPORT_HTML)

print("완료. DRY_RUN =", DRY_RUN)
print("리포트 위치:", REPORT_DIR)
