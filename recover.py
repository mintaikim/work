import os
import sys
import shutil
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading

class DriveRecoveryTool:
    def __init__(self, root):
        self.root = root
        self.root.title("드라이브 파일 복구 프로그램")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # 변수 초기화
        self.scan_path = tk.StringVar()
        self.recovery_path = tk.StringVar()
        self.is_scanning = False
        self.found_files = []
        
        self.setup_ui()
        
    def setup_ui(self):
        # 메인 프레임
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 제목
        title_label = ttk.Label(main_frame, text="드라이브 파일 복구 도구", 
                               font=("맑은 고딕", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=10)
        
        # 스캔 경로 선택
        ttk.Label(main_frame, text="스캔할 드라이브/폴더:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.scan_path, width=50).grid(row=1, column=1, pady=5, padx=5)
        ttk.Button(main_frame, text="찾아보기", command=self.browse_scan_path).grid(row=1, column=2, pady=5)
        
        # 복구 경로 선택
        ttk.Label(main_frame, text="복구 위치:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Entry(main_frame, textvariable=self.recovery_path, width=50).grid(row=2, column=1, pady=5, padx=5)
        ttk.Button(main_frame, text="찾아보기", command=self.browse_recovery_path).grid(row=2, column=2, pady=5)
        
        # 필터 옵션
        filter_frame = ttk.LabelFrame(main_frame, text="검색 옵션", padding="10")
        filter_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10)
        
        ttk.Label(filter_frame, text="파일 확장자 (쉼표로 구분):").grid(row=0, column=0, sticky=tk.W)
        self.ext_entry = ttk.Entry(filter_frame, width=40)
        self.ext_entry.grid(row=0, column=1, padx=5)
        self.ext_entry.insert(0, ".jpg,.png,.pdf,.docx,.xlsx,.txt")
        
        ttk.Label(filter_frame, text="최소 파일 크기 (KB):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.min_size_entry = ttk.Entry(filter_frame, width=20)
        self.min_size_entry.grid(row=1, column=1, padx=5, pady=5, sticky=tk.W)
        self.min_size_entry.insert(0, "1")
        
        # 버튼 프레임
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=3, pady=10)
        
        self.scan_btn = ttk.Button(button_frame, text="스캔 시작", command=self.start_scan, width=15)
        self.scan_btn.grid(row=0, column=0, padx=5)
        
        self.stop_btn = ttk.Button(button_frame, text="중지", command=self.stop_scan, state=tk.DISABLED, width=15)
        self.stop_btn.grid(row=0, column=1, padx=5)
        
        self.recover_btn = ttk.Button(button_frame, text="선택 항목 복구", command=self.recover_selected, state=tk.DISABLED, width=15)
        self.recover_btn.grid(row=0, column=2, padx=5)
        
        # 진행 상황
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        self.status_label = ttk.Label(main_frame, text="대기 중...", foreground="blue")
        self.status_label.grid(row=6, column=0, columnspan=3, pady=5)
        
        # 결과 트리뷰
        tree_frame = ttk.Frame(main_frame)
        tree_frame.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
        # 스크롤바
        tree_scroll = ttk.Scrollbar(tree_frame)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 트리뷰
        self.tree = ttk.Treeview(tree_frame, columns=("경로", "크기", "수정일", "상태"), 
                                show="tree headings", yscrollcommand=tree_scroll.set, height=15)
        tree_scroll.config(command=self.tree.yview)
        
        self.tree.heading("#0", text="파일명")
        self.tree.heading("경로", text="경로")
        self.tree.heading("크기", text="크기")
        self.tree.heading("수정일", text="수정일")
        self.tree.heading("상태", text="상태")
        
        self.tree.column("#0", width=200)
        self.tree.column("경로", width=300)
        self.tree.column("크기", width=100)
        self.tree.column("수정일", width=150)
        self.tree.column("상태", width=100)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 로그 영역
        log_frame = ttk.LabelFrame(main_frame, text="로그", padding="5")
        log_frame.grid(row=8, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 그리드 가중치 설정
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(7, weight=2)
        main_frame.rowconfigure(8, weight=1)
        
    def browse_scan_path(self):
        path = filedialog.askdirectory(title="스캔할 폴더 선택")
        if path:
            self.scan_path.set(path)
            
    def browse_recovery_path(self):
        path = filedialog.askdirectory(title="복구 위치 선택")
        if path:
            self.recovery_path.set(path)
            
    def log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.update()
        
    def update_status(self, message, color="blue"):
        self.status_label.config(text=message, foreground=color)
        self.status_label.update()
        
    def start_scan(self):
        if not self.scan_path.get():
            messagebox.showwarning("경고", "스캔할 경로를 선택해주세요.")
            return
            
        if not self.recovery_path.get():
            messagebox.showwarning("경고", "복구 위치를 선택해주세요.")
            return
            
        self.is_scanning = True
        self.scan_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.recover_btn.config(state=tk.DISABLED)
        
        # 트리뷰 초기화
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.found_files.clear()
        
        self.progress.start()
        self.update_status("스캔 중...", "orange")
        self.log("스캔 시작...")
        
        # 스레드로 스캔 실행
        scan_thread = threading.Thread(target=self.scan_drive, daemon=True)
        scan_thread.start()
        
    def stop_scan(self):
        self.is_scanning = False
        self.progress.stop()
        self.scan_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        if self.found_files:
            self.recover_btn.config(state=tk.NORMAL)
        self.update_status("스캔 중지됨", "red")
        self.log("사용자가 스캔을 중지했습니다.")
        
    def scan_drive(self):
        scan_dir = self.scan_path.get()
        extensions = [ext.strip() for ext in self.ext_entry.get().split(",")]
        
        try:
            min_size = int(self.min_size_entry.get()) * 1024  # KB to bytes
        except ValueError:
            min_size = 0
            
        file_count = 0
        
        try:
            for root, dirs, files in os.walk(scan_dir):
                if not self.is_scanning:
                    break
                    
                for file in files:
                    if not self.is_scanning:
                        break
                        
                    file_path = os.path.join(root, file)
                    
                    try:
                        # 파일 정보 가져오기
                        file_stat = os.stat(file_path)
                        file_size = file_stat.st_size
                        file_ext = os.path.splitext(file)[1].lower()
                        
                        # 필터 적용
                        if extensions and file_ext not in extensions:
                            continue
                            
                        if file_size < min_size:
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
                            'status': '발견됨'
                        }
                        
                        self.found_files.append(file_info)
                        
                        # 트리뷰에 추가
                        self.tree.insert("", tk.END, text=file, 
                                       values=(root, size_str, mod_time, "발견됨"))
                        
                        file_count += 1
                        self.update_status(f"스캔 중... {file_count}개 파일 발견", "orange")
                        
                    except (PermissionError, OSError) as e:
                        continue
                        
        except Exception as e:
            self.log(f"스캔 오류: {str(e)}")
            self.update_status(f"스캔 오류 발생", "red")
            
        finally:
            if self.is_scanning:
                self.progress.stop()
                self.scan_btn.config(state=tk.NORMAL)
                self.stop_btn.config(state=tk.DISABLED)
                if self.found_files:
                    self.recover_btn.config(state=tk.NORMAL)
                self.update_status(f"스캔 완료: {file_count}개 파일 발견", "green")
                self.log(f"스캔 완료: 총 {file_count}개 파일을 찾았습니다.")
            
    def format_size(self, size):
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} PB"
        
    def recover_selected(self):
        selected_items = self.tree.selection()
        
        if not selected_items:
            messagebox.showwarning("경고", "복구할 파일을 선택해주세요.")
            return
            
        recovery_dir = self.recovery_path.get()
        
        if not os.path.exists(recovery_dir):
            try:
                os.makedirs(recovery_dir)
            except Exception as e:
                messagebox.showerror("오류", f"복구 폴더 생성 실패: {str(e)}")
                return
                
        self.log(f"{len(selected_items)}개 파일 복구 시작...")
        recovered_count = 0
        failed_count = 0
        
        for item in selected_items:
            file_name = self.tree.item(item)['text']
            file_path = self.tree.item(item)['values'][0]
            full_path = os.path.join(file_path, file_name)
            
            try:
                # 복구 경로에 파일 복사
                dest_path = os.path.join(recovery_dir, file_name)
                
                # 파일명 중복 처리
                base_name, ext = os.path.splitext(file_name)
                counter = 1
                while os.path.exists(dest_path):
                    dest_path = os.path.join(recovery_dir, f"{base_name}_{counter}{ext}")
                    counter += 1
                    
                shutil.copy2(full_path, dest_path)
                
                # 상태 업데이트
                self.tree.set(item, "상태", "복구됨")
                recovered_count += 1
                self.log(f"복구 성공: {file_name}")
                
            except Exception as e:
                self.tree.set(item, "상태", "실패")
                failed_count += 1
                self.log(f"복구 실패: {file_name} - {str(e)}")
                
        # 완료 메시지
        result_msg = f"복구 완료!\n\n성공: {recovered_count}개\n실패: {failed_count}개"
        messagebox.showinfo("복구 완료", result_msg)
        self.log(f"복구 작업 완료 - 성공: {recovered_count}, 실패: {failed_count}")

def main():
    root = tk.Tk()
    app = DriveRecoveryTool(root)
    root.mainloop()

if __name__ == "__main__":
    main()