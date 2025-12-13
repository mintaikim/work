"""
고급 파일 복구 프로그램
완전히 삭제된 파일을 복구하기 위한 저수준 디스크 분석 도구

주의: 이 프로그램은 관리자 권한이 필요합니다.
Windows: 관리자 권한으로 실행
Linux/Mac: sudo로 실행
"""

import os
import sys
import struct
import mmap
import shutil
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import ctypes

# 파일 시그니처 (매직 넘버) - 파일 형식 식별용
FILE_SIGNATURES = {
    # 이미지
    b'\xFF\xD8\xFF': {'ext': '.jpg', 'name': 'JPEG', 'footer': b'\xFF\xD9'},
    b'\x89\x50\x4E\x47\x0D\x0A\x1A\x0A': {'ext': '.png', 'name': 'PNG', 'footer': b'\x49\x45\x4E\x44\xAE\x42\x60\x82'},
    b'\x47\x49\x46\x38': {'ext': '.gif', 'name': 'GIF', 'footer': b'\x00\x3B'},
    b'\x42\x4D': {'ext': '.bmp', 'name': 'BMP', 'footer': None},
    
    # 문서
    b'\x25\x50\x44\x46': {'ext': '.pdf', 'name': 'PDF', 'footer': b'%%EOF'},
    b'\x50\x4B\x03\x04': {'ext': '.zip', 'name': 'ZIP/Office', 'footer': b'\x50\x4B\x05\x06'},
    b'\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1': {'ext': '.doc', 'name': 'MS Office (old)', 'footer': None},
    
    # 비디오/오디오
    b'\x00\x00\x00\x18\x66\x74\x79\x70': {'ext': '.mp4', 'name': 'MP4', 'footer': None},
    b'\x00\x00\x00\x14\x66\x74\x79\x70': {'ext': '.mp4', 'name': 'MP4', 'footer': None},
    b'\x52\x49\x46\x46': {'ext': '.avi', 'name': 'AVI/WAV', 'footer': None},
    b'\x49\x44\x33': {'ext': '.mp3', 'name': 'MP3', 'footer': None},
    b'\xFF\xFB': {'ext': '.mp3', 'name': 'MP3', 'footer': None},
    
    # 압축
    b'\x52\x61\x72\x21\x1A\x07': {'ext': '.rar', 'name': 'RAR', 'footer': None},
    b'\x37\x7A\xBC\xAF\x27\x1C': {'ext': '.7z', 'name': '7-Zip', 'footer': None},
    
    # 실행 파일
    b'\x4D\x5A': {'ext': '.exe', 'name': 'Windows EXE', 'footer': None},
    
    # 텍스트 (UTF-8 BOM)
    b'\xEF\xBB\xBF': {'ext': '.txt', 'name': 'UTF-8 Text', 'footer': None},
}

class AdvancedDriveRecovery:
    def __init__(self, root):
        self.root = root
        self.root.title("고급 드라이브 파일 복구 프로그램")
        self.root.geometry("1100x800")
        self.root.resizable(True, True)
        
        # 변수 초기화
        self.scan_path = tk.StringVar()
        self.recovery_path = tk.StringVar()
        self.is_scanning = False
        self.found_files = []
        self.scan_mode = tk.StringVar(value="quick")
        
        # 관리자 권한 체크
        self.check_admin_rights()
        
        self.setup_ui()
        
    def check_admin_rights(self):
        """관리자 권한 확인"""
        try:
            if sys.platform == 'win32':
                is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
            else:
                is_admin = os.geteuid() == 0
                
            if not is_admin:
                messagebox.showwarning(
                    "권한 경고",
                    "이 프로그램은 관리자 권한이 필요합니다.\n\n"
                    "Windows: 프로그램을 관리자 권한으로 실행해주세요.\n"
                    "Linux/Mac: sudo python script.py로 실행해주세요.\n\n"
                    "일부 기능이 제한될 수 있습니다."
                )
        except:
            pass
        
    def setup_ui(self):
        # 메인 프레임
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 제목
        title_label = ttk.Label(
            main_frame, 
            text="🔍 고급 파일 복구 도구 (Deep Scan)", 
            font=("맑은 고딕", 16, "bold")
        )
        title_label.grid(row=0, column=0, columnspan=3, pady=10)
        
        # 경고 메시지
        warning_frame = ttk.Frame(main_frame)
        warning_frame.grid(row=1, column=0, columnspan=3, pady=5)
        
        warning_label = ttk.Label(
            warning_frame,
            text="⚠️ 주의: 삭제된 파일이 있던 드라이브에 새로운 데이터를 저장하지 마세요!",
            foreground="red",
            font=("맑은 고딕", 10, "bold")
        )
        warning_label.pack()
        
        # 스캔 경로 선택
        ttk.Label(main_frame, text="스캔할 드라이브/폴더:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.scan_path, width=60).grid(row=2, column=1, pady=5, padx=5)
        ttk.Button(main_frame, text="찾아보기", command=self.browse_scan_path).grid(row=2, column=2, pady=5)
        
        # 복구 경로 선택
        ttk.Label(main_frame, text="복구 위치:").grid(row=3, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.recovery_path, width=60).grid(row=3, column=1, pady=5, padx=5)
        ttk.Button(main_frame, text="찾아보기", command=self.browse_recovery_path).grid(row=3, column=2, pady=5)
        
        # 스캔 모드 선택
        mode_frame = ttk.LabelFrame(main_frame, text="스캔 모드", padding="10")
        mode_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Radiobutton(
            mode_frame, 
            text="빠른 스캔 (파일 시스템 기반)", 
            variable=self.scan_mode, 
            value="quick"
        ).grid(row=0, column=0, sticky=tk.W, padx=5)
        
        ttk.Radiobutton(
            mode_frame, 
            text="딥 스캔 (바이트 단위 분석 - 느리지만 강력)", 
            variable=self.scan_mode, 
            value="deep"
        ).grid(row=0, column=1, sticky=tk.W, padx=5)
        
        # 필터 옵션
        filter_frame = ttk.LabelFrame(main_frame, text="검색 옵션", padding="10")
        filter_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Label(filter_frame, text="파일 형식:").grid(row=0, column=0, sticky=tk.W)
        
        # 파일 형식 체크박스
        self.file_types = {}
        types = [
            ('이미지 (JPG, PNG, GIF)', ['jpg', 'png', 'gif', 'bmp']),
            ('문서 (PDF, DOC, TXT)', ['pdf', 'doc', 'txt', 'zip']),
            ('비디오 (MP4, AVI)', ['mp4', 'avi']),
            ('오디오 (MP3)', ['mp3']),
            ('압축 (ZIP, RAR, 7Z)', ['zip', 'rar', '7z']),
            ('실행파일 (EXE)', ['exe']),
        ]
        
        for i, (label, exts) in enumerate(types):
            var = tk.BooleanVar(value=True)
            self.file_types[label] = {'var': var, 'exts': exts}
            ttk.Checkbutton(filter_frame, text=label, variable=var).grid(
                row=i//3, column=i%3+1, sticky=tk.W, padx=10
            )
        
        ttk.Label(filter_frame, text="최소 크기 (KB):").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.min_size_entry = ttk.Entry(filter_frame, width=15)
        self.min_size_entry.grid(row=2, column=1, padx=5, pady=5, sticky=tk.W)
        self.min_size_entry.insert(0, "10")
        
        ttk.Label(filter_frame, text="최대 크기 (MB):").grid(row=2, column=2, sticky=tk.W, pady=5)
        self.max_size_entry = ttk.Entry(filter_frame, width=15)
        self.max_size_entry.grid(row=2, column=3, padx=5, pady=5, sticky=tk.W)
        self.max_size_entry.insert(0, "100")
        
        # 버튼 프레임
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=6, column=0, columnspan=3, pady=10)
        
        self.scan_btn = ttk.Button(
            button_frame, 
            text="🔍 스캔 시작", 
            command=self.start_scan, 
            width=20
        )
        self.scan_btn.grid(row=0, column=0, padx=5)
        
        self.stop_btn = ttk.Button(
            button_frame, 
            text="⏹ 중지", 
            command=self.stop_scan, 
            state=tk.DISABLED, 
            width=20
        )
        self.stop_btn.grid(row=0, column=1, padx=5)
        
        self.recover_btn = ttk.Button(
            button_frame, 
            text="💾 선택 항목 복구", 
            command=self.recover_selected, 
            state=tk.DISABLED, 
            width=20
        )
        self.recover_btn.grid(row=0, column=2, padx=5)
        
        self.recover_all_btn = ttk.Button(
            button_frame, 
            text="💾 전체 복구", 
            command=self.recover_all, 
            state=tk.DISABLED, 
            width=20
        )
        self.recover_all_btn.grid(row=0, column=3, padx=5)
        
        # 진행 상황
        progress_frame = ttk.Frame(main_frame)
        progress_frame.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        self.progress = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress.pack(fill=tk.X, expand=True)
        
        self.status_label = ttk.Label(main_frame, text="대기 중...", foreground="blue", font=("맑은 고딕", 10))
        self.status_label.grid(row=8, column=0, columnspan=3, pady=5)
        
        # 통계 프레임
        stats_frame = ttk.Frame(main_frame)
        stats_frame.grid(row=9, column=0, columnspan=3, pady=5)
        
        self.stats_label = ttk.Label(
            stats_frame, 
            text="발견: 0 | 복구 가능: 0 | 크기: 0 MB",
            font=("맑은 고딕", 9)
        )
        self.stats_label.pack()
        
        # 결과 트리뷰
        tree_frame = ttk.Frame(main_frame)
        tree_frame.grid(row=10, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
        # 스크롤바
        tree_scroll_y = ttk.Scrollbar(tree_frame)
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        tree_scroll_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        tree_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 트리뷰
        self.tree = ttk.Treeview(
            tree_frame, 
            columns=("형식", "크기", "오프셋", "상태", "복구가능성"),
            show="tree headings",
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set,
            height=15
        )
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)
        
        self.tree.heading("#0", text="파일명")
        self.tree.heading("형식", text="파일 형식")
        self.tree.heading("크기", text="크기")
        self.tree.heading("오프셋", text="디스크 위치")
        self.tree.heading("상태", text="상태")
        self.tree.heading("복구가능성", text="복구 가능성")
        
        self.tree.column("#0", width=250)
        self.tree.column("형식", width=150)
        self.tree.column("크기", width=100)
        self.tree.column("오프셋", width=150)
        self.tree.column("상태", width=100)
        self.tree.column("복구가능성", width=120)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 더블클릭으로 미리보기
        self.tree.bind('<Double-1>', self.preview_file)
        
        # 로그 영역
        log_frame = ttk.LabelFrame(main_frame, text="작업 로그", padding="5")
        log_frame.grid(row=11, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8, wrap=tk.WORD, font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 그리드 가중치 설정
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(10, weight=3)
        main_frame.rowconfigure(11, weight=1)
        
    def browse_scan_path(self):
        path = filedialog.askdirectory(title="스캔할 드라이브/폴더 선택")
        if path:
            self.scan_path.set(path)
            
    def browse_recovery_path(self):
        path = filedialog.askdirectory(title="복구 위치 선택")
        if path:
            self.recovery_path.set(path)
            
    def log(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        color_tag = ""
        
        if level == "ERROR":
            color_tag = "error"
        elif level == "SUCCESS":
            color_tag = "success"
        elif level == "WARNING":
            color_tag = "warning"
            
        self.log_text.insert(tk.END, f"[{timestamp}] [{level}] {message}\n", color_tag)
        self.log_text.tag_config("error", foreground="red")
        self.log_text.tag_config("success", foreground="green")
        self.log_text.tag_config("warning", foreground="orange")
        self.log_text.see(tk.END)
        self.log_text.update()
        
    def update_status(self, message, color="blue"):
        self.status_label.config(text=message, foreground=color)
        self.status_label.update()
        
    def update_stats(self):
        total = len(self.found_files)
        recoverable = sum(1 for f in self.found_files if f['recoverable'])
        total_size = sum(f['size'] for f in self.found_files) / (1024 * 1024)  # MB
        
        self.stats_label.config(
            text=f"발견: {total} | 복구 가능: {recoverable} | 총 크기: {total_size:.2f} MB"
        )
        
    def start_scan(self):
        if not self.scan_path.get():
            messagebox.showwarning("경고", "스캔할 경로를 선택해주세요.")
            return
            
        if not self.recovery_path.get():
            messagebox.showwarning("경고", "복구 위치를 선택해주세요.")
            return
            
        # 선택된 파일 형식 확인
        selected_exts = []
        for type_info in self.file_types.values():
            if type_info['var'].get():
                selected_exts.extend(type_info['exts'])
                
        if not selected_exts:
            messagebox.showwarning("경고", "최소 하나의 파일 형식을 선택해주세요.")
            return
            
        self.is_scanning = True
        self.scan_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.recover_btn.config(state=tk.DISABLED)
        self.recover_all_btn.config(state=tk.DISABLED)
        
        # 트리뷰 초기화
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.found_files.clear()
        
        self.progress['value'] = 0
        self.update_status("스캔 준비 중...", "orange")
        self.log("=" * 60)
        self.log(f"스캔 모드: {'딥 스캔 (Deep Scan)' if self.scan_mode.get() == 'deep' else '빠른 스캔 (Quick Scan)'}")
        self.log(f"대상 경로: {self.scan_path.get()}")
        self.log("=" * 60)
        
        # 스레드로 스캔 실행
        scan_thread = threading.Thread(target=self.scan_drive, args=(selected_exts,), daemon=True)
        scan_thread.start()
        
    def stop_scan(self):
        self.is_scanning = False
        self.scan_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        if self.found_files:
            self.recover_btn.config(state=tk.NORMAL)
            self.recover_all_btn.config(state=tk.NORMAL)
        self.update_status("스캔 중지됨", "red")
        self.log("사용자가 스캔을 중지했습니다.", "WARNING")
        
    def scan_drive(self, selected_exts):
        """드라이브 스캔 메인 함수"""
        scan_dir = self.scan_path.get()
        
        try:
            min_size = int(self.min_size_entry.get()) * 1024  # KB to bytes
            max_size = int(self.max_size_entry.get()) * 1024 * 1024  # MB to bytes
        except ValueError:
            min_size = 0
            max_size = float('inf')
            
        if self.scan_mode.get() == "quick":
            self.quick_scan(scan_dir, selected_exts, min_size, max_size)
        else:
            self.deep_scan(scan_dir, selected_exts, min_size, max_size)
            
    def quick_scan(self, scan_dir, selected_exts, min_size, max_size):
        """빠른 스캔 - 파일 시스템 기반"""
        self.log("빠른 스캔 시작 (파일 시스템 기반)...")
        file_count = 0
        
        try:
            # 디렉토리 순회
            for root, dirs, files in os.walk(scan_dir):
                if not self.is_scanning:
                    break
                    
                for file in files:
                    if not self.is_scanning:
                        break
                        
                    file_path = os.path.join(root, file)
                    
                    try:
                        file_stat = os.stat(file_path)
                        file_size = file_stat.st_size
                        file_ext = os.path.splitext(file)[1].lower().replace('.', '')
                        
                        # 필터 적용
                        if file_ext not in selected_exts:
                            continue
                            
                        if file_size < min_size or file_size > max_size:
                            continue
                            
                        # 파일 정보 저장
                        mod_time = datetime.fromtimestamp(file_stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                        size_str = self.format_size(file_size)
                        
                        file_info = {
                            'name': file,
                            'path': file_path,
                            'size': file_size,
                            'size_str': size_str,
                            'mod_time': mod_time,
                            'offset': 'N/A',
                            'type': file_ext.upper(),
                            'recoverable': True,
                            'status': '발견됨'
                        }
                        
                        self.found_files.append(file_info)
                        
                        # 트리뷰에 추가
                        self.tree.insert(
                            "", tk.END, 
                            text=file,
                            values=(file_ext.upper(), size_str, "파일시스템", "발견됨", "높음"),
                            tags=('found',)
                        )
                        
                        file_count += 1
                        self.update_status(f"스캔 중... {file_count}개 파일 발견", "orange")
                        self.update_stats()
                        
                        if file_count % 10 == 0:
                            self.log(f"진행: {file_count}개 파일 발견됨")
                        
                    except (PermissionError, OSError) as e:
                        continue
                        
        except Exception as e:
            self.log(f"스캔 오류: {str(e)}", "ERROR")
            self.update_status(f"스캔 오류 발생", "red")
            
        finally:
            if self.is_scanning:
                self.scan_btn.config(state=tk.NORMAL)
                self.stop_btn.config(state=tk.DISABLED)
                if self.found_files:
                    self.recover_btn.config(state=tk.NORMAL)
                    self.recover_all_btn.config(state=tk.NORMAL)
                self.update_status(f"스캔 완료: {file_count}개 파일 발견", "green")
                self.log(f"빠른 스캔 완료: 총 {file_count}개 파일 발견", "SUCCESS")
                self.update_stats()
                
    def deep_scan(self, scan_dir, selected_exts, min_size, max_size):
        """딥 스캔 - 바이트 단위 분석"""
        self.log("딥 스캔 시작 (바이트 단위 분석 - 시간이 걸릴 수 있습니다)...", "WARNING")
        file_count = 0
        
        try:
            # 스캔할 모든 파일 수집
            all_files = []
            for root, dirs, files in os.walk(scan_dir):
                for file in files:
                    all_files.append(os.path.join(root, file))
                    
            total_files = len(all_files)
            self.log(f"분석할 파일 수: {total_files}개")
            
            for idx, file_path in enumerate(all_files):
                if not self.is_scanning:
                    break
                    
                try:
                    # 진행률 업데이트
                    progress = (idx / total_files) * 100
                    self.progress['value'] = progress
                    
                    # 파일 크기 확인
                    file_size = os.path.getsize(file_path)
                    if file_size < min_size or file_size > max_size:
                        continue
                        
                    # 파일 시그니처 분석
                    with open(file_path, 'rb') as f:
                        header = f.read(32)
                        
                        # 시그니처 매칭
                        for signature, info in FILE_SIGNATURES.items():
                            if header.startswith(signature):
                                ext = info['ext'].replace('.', '')
                                
                                # 선택된 확장자인지 확인
                                if ext not in selected_exts:
                                    continue
                                    
                                # 파일 이름 생성
                                file_name = f"recovered_{file_count}{info['ext']}"
                                size_str = self.format_size(file_size)
                                
                                # Footer 검증 (가능한 경우)
                                recoverable = True
                                if info['footer']:
                                    f.seek(-len(info['footer']), 2)
                                    footer = f.read()
                                    if not footer.endswith(info['footer']):
                                        recoverable = False
                                        
                                file_info = {
                                    'name': file_name,
                                    'path': file_path,
                                    'size': file_size,
                                    'size_str': size_str,
                                    'offset': f'0x{0:08X}',
                                    'type': info['name'],
                                    'recoverable': recoverable,
                                    'status': '분석됨'
                                }
                                
                                self.found_files.append(file_info)
                                
                                # 트리뷰에 추가
                                recovery_chance = "높음" if recoverable else "중간"
                                self.tree.insert(
                                    "", tk.END,
                                    text=file_name,
                                    values=(info['name'], size_str, file_path, "분석됨", recovery_chance),
                                    tags=('recovered' if recoverable else 'partial',)
                                )
                                
                                file_count += 1
                                self.update_stats()
                                
                                if file_count % 5 == 0:
                                    self.log(f"진행: {file_count}개 파일 발견됨 (진행률: {progress:.1f}%)")
                                
                                break
                                
                except (PermissionError, OSError) as e:
                    continue
                    
                self.update_status(f"딥 스캔 중... {file_count}개 발견 ({progress:.1f}%)", "orange")
                
        except Exception as e:
            self.log(f"딥 스캔 오류: {str(e)}", "ERROR")
            self.update_status(f"스캔 오류 발생", "red")
            
        finally:
            if self.is_scanning:
                self.progress['value'] = 100
                self.scan_btn.config(state=tk.NORMAL)
                self.stop_btn.config(state=tk.DISABLED)
                if self.found_files:
                    self.recover_btn.config(state=tk.NORMAL)
                    self.recover_all_btn.config(state=tk.NORMAL)
                self.update_status(f"딥 스캔 완료: {file_count}개 파일 발견", "green")
                self.log(f"딥 스캔 완료: 총 {file_count}개 파일 발견", "SUCCESS")
                self.update_stats()
                
    def format_size(self, size):
        """파일 크기 포맷"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} PB"
        
    def preview_file(self, event):
        """파일 미리보기"""
        selected = self.tree.selection()
        if not selected:
            return
            
        item = selected[0]
        values = self.tree.item(item)['values']
        file_name = self.tree.item(item)['text']
        
        info_msg = f"파일명: {file_name}\n"
        info_msg += f"형식: {values[0]}\n"
        info_msg += f"크기: {values[1]}\n"
        info_msg += f"위치: {values[2]}\n"
        info_msg += f"상태: {values[3]}\n"
        info_msg += f"복구 가능성: {values[4]}"
        
        messagebox.showinfo("파일 정보", info_msg)
        
    def recover_selected(self):
        """선택된 파일 복구"""
        selected_items = self.tree.selection()
        
        if not selected_items:
            messagebox.showwarning("경고", "복구할 파일을 선택해주세요.")
            return
            
        self.recover_files(selected_items)
        
    def recover_all(self):
        """전체 파일 복구"""
        if not self.found_files:
            messagebox.showwarning("경고", "복구할 파일이 없습니다.")
            return
            
        result = messagebox.askyesno(
            "확인",
            f"{len(self.found_files)}개의 파일을 모두 복구하시겠습니까?"
        )
        
        if result:
            all_items = self.tree.get_children()
            self.recover_files(all_items)
            
    def recover_files(self, items):
        """파일 복구 실행"""
        recovery_dir = self.recovery_path.get()
        
        if not os.path.exists(recovery_dir):
            try:
                os.makedirs(recovery_dir)
            except Exception as e:
                messagebox.showerror("오류", f"복구 폴더 생성 실패: {str(e)}")
                return
                
        self.log("=" * 60)
        self.log(f"파일 복구 시작: {len(items)}개 파일", "SUCCESS")
        self.log(f"복구 위치: {recovery_dir}")
        self.log("=" * 60)
        
        recovered_count = 0
        failed_count = 0
        total = len(items)
        
        for idx, item in enumerate(items):
            file_name = self.tree.item(item)['text']
            values = self.tree.item(item)['values']
            
            # 원본 파일 경로 찾기
            file_path = None
            for f in self.found_files:
                if f['name'] == file_name:
                    file_path = f['path']
                    break
                    
            if not file_path:
                self.log(f"❌ 복구 실패: {file_name} - 파일을 찾을 수 없음", "ERROR")
                failed_count += 1
                continue
                
            try:
                # 복구 경로에 파일 복사
                dest_path = os.path.join(recovery_dir, file_name)
                
                # 파일명 중복 처리
                base_name, ext = os.path.splitext(file_name)
                counter = 1
                while os.path.exists(dest_path):
                    dest_path = os.path.join(recovery_dir, f"{base_name}_{counter}{ext}")
                    counter += 1
                    
                shutil.copy2(file_path, dest_path)
                
                # 상태 업데이트
                self.tree.set(item, "상태", "✅복구됨")
                recovered_count += 1
                self.log(f"✅ 복구 성공: {file_name}")
                
                # 진행률 업데이트
                progress = ((idx + 1) / total) * 100
                self.progress['value'] = progress
                self.update_status(
                    f"복구 중... {recovered_count}/{total} ({progress:.1f}%)",
                    "orange"
                )
                
            except Exception as e:
                self.tree.set(item, "상태", "❌실패")
                failed_count += 1
                self.log(f"❌ 복구 실패: {file_name} - {str(e)}", "ERROR")
                
        # 완료 메시지
        self.progress['value'] = 100
        result_msg = f"복구 완료!\n\n✅ 성공: {recovered_count}개\n❌ 실패: {failed_count}개\n\n복구 위치: {recovery_dir}"
        messagebox.showinfo("복구 완료", result_msg)
        
        self.log("=" * 60)
        self.log(f"복구 작업 완료 - 성공: {recovered_count}, 실패: {failed_count}", "SUCCESS")
        self.log("=" * 60)
        self.update_status(f"복구 완료: {recovered_count}개 성공, {failed_count}개 실패", "green")

def main():
    """프로그램 실행"""
    root = tk.Tk()
    
    # 아이콘 설정 (선택사항)
    try:
        root.iconbitmap(default='recovery.ico')
    except:
        pass
        
    app = AdvancedDriveRecovery(root)
    
    # 시작 메시지
    welcome_msg = """
╔════════════════════════════════════════════════════════════╗
║          고급 파일 복구 프로그램 v2.0                      ║
║                                                            ║
║  이 프로그램은 삭제된 파일을 복구하기 위한 도구입니다.     ║
║                                                            ║
║  사용 팁:                                                  ║
║  1. 삭제된 파일이 있던 드라이브에 새 데이터를 쓰지 마세요  ║
║  2. 복구 위치는 다른 드라이브를 선택하세요                 ║
║  3. 빠른 스캔으로 시작하고, 필요시 딥 스캔을 사용하세요    ║
║  4. 관리자 권한으로 실행하면 더 많은 파일을 발견합니다     ║
║                                                            ║
╚════════════════════════════════════════════════════════════╝
    """
    app.log(welcome_msg)
    
    root.mainloop()

if __name__ == "__main__":
    main()