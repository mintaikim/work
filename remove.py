import os
import hashlib
import shutil
from pathlib import Path
from datetime import datetime
import pandas as pd

# ------------------------------------------------------
# 사용자 설정
# ------------------------------------------------------

SOURCE_DIRS = [
    r"i:/지식",
    r"i:/화장품",
    r"i:/녹음",
    r"i:/pc"
    
    
    #r"i:/test1"
    
]

DEST_ROOT = Path(r"j:/정리완료")
#DEST_ROOT = Path(r"k:/정리test")

DRY_RUN = False  # True면 시뮬레이션만 수행 (실제 복사 X)


# ------------------------------------------------------
# 파일 해시 계산 함수 (중복 파일 판단)
# ------------------------------------------------------
def file_hash(path, block_size=1024 * 1024):
    sha = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(block_size):
            sha.update(chunk)
    return sha.hexdigest()


# ------------------------------------------------------
# 복사본 이름 정규화 → 대표 파일 우선 선택 기준
# ------------------------------------------------------
def normalize_filename(name: str):
    name_low = name.lower()
    remove_words = [
        "복사본", "(1)", "(2)", "(3)", "(4)",
        "- copy", " copy", "_copy", "(copy)"
    ]
    for w in remove_words:
        name_low = name_low.replace(w, "")
    return name_low.strip()


# ------------------------------------------------------
# 모든 파일 스캔 → 해시맵 생성
# ------------------------------------------------------
def scan_files():
    hash_map = {}

    for src in SOURCE_DIRS:
        src_path = Path(src)

        


        print(f"스캔 중: {src_path}")

        for root, dirs, files in os.walk(src_path):
            for f in files:
                
                p = Path(root) / f
                
                try:
                    h = file_hash(p)
                except Exception:
                    # 읽을 수 없는 파일은 무시
                    continue

                if h not in hash_map:
                    hash_map[h] = []
                hash_map[h].append(p)

    return hash_map


# ------------------------------------------------------
# 대표본 선택
# ------------------------------------------------------
def pick_representative(files):
    # 우선순위:
    # 1) 복사본 제거된 파일명 우선
    # 2) 가장 오래된 파일(찍힌 날짜) 우선
    files_sorted = sorted(
        files,
        key=lambda x: (
            normalize_filename(x.name),
            x.stat().st_mtime
        )
    )
    return files_sorted[0]


# ------------------------------------------------------
# 원본 폴더 구조 그대로 재생성하여 복사
# ------------------------------------------------------
def copy_with_structure(src_path: Path, representative: Path):
    """
    원본 구조 유지 복사:
    C:/A/B/C/IMG.jpg → F:/정리완료/A/B/C/IMG.jpg
    """
    
    # 어떤 SOURCE_DIR 에 속하는지 찾기
    rel = None
    for base in SOURCE_DIRS:
        
        
        
        base = Path(base)
        print("base:" , base)
        
        
        try:
            print("src_path", src_path)
            #rel = src_path.relative_to(base)
            drive = src_path.drive.replace(":","").lower() 
            rel_path = Path(*src_path.parts[1:])

            break
        except ValueError:
            continue

    # 못 찾으면 파일명만 복사
    if rel_path is None:
       rel_path = src_path.name

    dest_path = DEST_ROOT   / drive / rel_path
    
    print( "rel:", rel_path)
    

    
    print("dest_path" ,dest_path)
    print("=====")
    if not DRY_RUN:
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(representative, dest_path)

    return dest_path


# ------------------------------------------------------
# 메인 처리
# ------------------------------------------------------
def main():
    print("\n1) 파일 스캔 시작...")
    hash_map = scan_files()

    print("\n2) 중복 그룹 처리...")
    rows = []

    for h, files in hash_map.items():

        if len(files) == 1:
            rep = files[0]
        else:
            rep = pick_representative(files)

        dest = copy_with_structure(rep, rep)

        rows.append({
            "hash": h,
            "대표본": str(rep),
            "복사경로": str(dest),
            "중복수": len(files),
            "전체파일": "\n".join(str(f) for f in files)
        })

    # --------------------------------------------------
    # 리포트 생성
    # --------------------------------------------------
    report_dir = DEST_ROOT / "report"
    report_dir.mkdir(exist_ok=True)

    now = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    html_path = report_dir / f"duplicate_report_{now}.html"
    xlsx_path = report_dir / f"duplicate_report_{now}.xlsx"

    df = pd.DataFrame(rows)
    df.to_html(html_path, index=False)
    df.to_excel(xlsx_path, index=False)

    print("\n📄 리포트 생성됨:")
    print("HTML :", html_path)
    print("XLSX :", xlsx_path)

    print("\n완료. DRY_RUN =", DRY_RUN)


if __name__ == "__main__":
    main()
