
import chardet

def detect_encoding(file_path):
    # 파일을 바이너리 모드로 읽기
    with open(file_path, 'rb') as f:
        raw_data = f.read()
    
    # 인코딩 감지
    result = chardet.detect(raw_data)
    encoding = result['encoding']
    confidence = result['confidence']
    
    print(f"파일: {file_path}")
    print(f"감지된 인코딩: {encoding}")
    print(f"신뢰도: {confidence:.2f}")

# 사용 예시
detect_encoding("F:/onedrive/kmtfile/my/내 CYON/MobileSync/최정화/SMS.Dat")
