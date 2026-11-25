# -*- coding: utf-8 -*-
"""
Hệ Thống Tối Ưu & Dọn Dữ Liệu Edit - AudioYT Studio
Quản lý, sao lưu và dọn dẹp dung lượng rác của các dự án CapCut & phần mềm dựng phim.
Tác giả / Bản quyền: Lâm Chủ Bảo Toàn (lamchubaotoan@gmail.com)
"""

import os
import shutil
import subprocess
import time
import json
import sys
import re
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QGridLayout, QLabel, QLineEdit, QPushButton, QGroupBox, 
    QTextEdit, QFileDialog, QMessageBox, QDialog, QScrollArea, QFrame,
    QSizePolicy, QTreeWidget, QTreeWidgetItem, QHeaderView
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QGuiApplication

try:
    import quick_input_helper
    quick_input_helper.enable_quick_input_buttons()
except Exception:
    pass


# Xác định đường dẫn file cấu hình
_current_dir = os.path.dirname(os.path.abspath(__file__))
if os.path.basename(_current_dir) == 'audioYTexe':
    _base_dir = os.path.dirname(_current_dir)
else:
    _base_dir = _current_dir

_caidataudio_dir = os.path.join(_base_dir, 'caidataudio')
if not os.path.exists(_caidataudio_dir):
    os.makedirs(_caidataudio_dir, exist_ok=True)
CONFIG_FILE = os.path.join(_caidataudio_dir, 'config_capcut_tool.json')

class GuideDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Hướng Dẫn Cài Đặt CapCut Chuẩn (Tối Ưu & Dọn Rác)")
        self.resize(800, 700)
        self.setStyleSheet("""
            QDialog { background-color: #1c1c1c; color: #ffffff; }
            QLabel { color: #ffffff; }
            QFrame { background-color: #1c1c1c; border: none; }
            QLineEdit { background-color: #2d2d2d; color: #ffffff; border: 1px solid #3d3d3d; padding: 5px; }
            QPushButton { background-color: #3d3d3d; color: #ffffff; border: 1px solid #555555; padding: 5px 15px; border-radius: 4px; }
            QPushButton:hover { background-color: #4d4d4d; }
            QScrollArea { border: none; background-color: #1c1c1c; }
            QWidget#scrollAreaWidgetContents { background-color: #1c1c1c; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        layout.addWidget(scroll_area)
        
        scroll_content = QWidget()
        scroll_content.setObjectName("scrollAreaWidgetContents")
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(15, 15, 15, 15)
        scroll_area.setWidget(scroll_content)
        
        # Tiêu đề chính
        title_lbl = QLabel("HƯỚNG DẪN CẤU HÌNH CAPCUT (TRONG PHẦN CÀI ĐẶT)")
        font_title = QFont("Arial", 14, QFont.Weight.Bold)
        title_lbl.setFont(font_title)
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scroll_layout.addWidget(title_lbl)
        scroll_layout.addSpacing(10)
        
        # Phần I
        p1_lbl = QLabel("⚙️ I. BẢN NHÁP (DRAFTS)")
        font_p = QFont("Arial", 12, QFont.Weight.Bold)
        p1_lbl.setFont(font_p)
        scroll_layout.addWidget(p1_lbl)
        scroll_layout.addSpacing(5)
        
        self.add_setting_item(scroll_layout, "Lưu vào: Ổ C (Mặc định)", "➔ Giúp mở project cực nhanh, không phải chờ đợi. (KHÔNG THAY ĐỔI)")
        self.add_setting_item(scroll_layout, "Ghi màn hình: Ổ E", "➔ File quay màn hình cực nặng, tống sang ổ lưu trữ để trống ổ C. (THAY ĐỔI)", r"E:\file app\pc\appcaichay\Cap Cut\VideoRecord")
        self.add_setting_item(scroll_layout, "Tải về: Ổ E", "➔ Nhạc, nhãn dán, hiệu ứng... lưu ở đây để cài lại máy không phải tải lại từ đầu. (THAY ĐỔI)", r"E:\file app\pc\appcaichay\Cap Cut\Cloud files")
        self.add_setting_item(scroll_layout, "Bộ nhớ đệm: Chọn Tự động xóa từ 30 ngày trước", "➔ Lưu ý: Click thẳng vào dấu chấm tròn của dòng này để kích hoạt. (THAY ĐỔI)")
        self.add_setting_item(scroll_layout, "Đường dẫn lưu cài đặt sẵn: Ổ E", "➔ Giữ an toàn cho các preset text, hiệu ứng tự chế. (THAY ĐỔI)", r"E:\file app\pc\appcaichay\Cap Cut\Presets")
        
        scroll_layout.addSpacing(15)
        
        # Phần II
        p2_lbl = QLabel("🚀 II. HIỆU SUẤT (PERFORMANCE)")
        p2_lbl.setFont(font_p)
        scroll_layout.addWidget(p2_lbl)
        scroll_layout.addSpacing(5)
        
        self.add_setting_item(scroll_layout, "Tăng tốc mã hóa / Giải mã phần cứng: Tích bật", "➔ Bắt card đồ họa phải cày để xuất file nhanh nhất. (THAY ĐỔI)")
        self.add_setting_item(scroll_layout, "Kết xuất giao diện bằng GPU: Tích bật", "➔ Giảm tải cho CPU. (THAY ĐỔI)")
        self.add_setting_item(scroll_layout, "Lưu tệp vào (Remux/Tự động sao chép): Ổ E", "➔ Khu vực chứa video chuyển đổi, không cần tốc độ cao. (THAY ĐỔI)", r"E:\file app\pc\appcaichay\Cap Cut\RemuxCache")
        self.add_setting_item(scroll_layout, "Proxy (Lưu proxy vào): Tích bật & chọn Ổ C", "➔ Trái tim của độ mượt! Bắt buộc để ở SSD thì kéo Timeline video dài mới không bị khựng. (KHÔNG THAY ĐỔI)")
        self.add_setting_item(scroll_layout, "Kết xuất vị trí bộ nhớ đệm (Pre-render): Ổ C", "➔ Giúp xem trước các hiệu ứng, text trơn tru, không rớt khung hình. (KHÔNG THAY ĐỔI)")
        self.add_setting_item(scroll_layout, "Tự động xóa: Giới hạn 10 GB", "➔ Chốt chặn an toàn cuối cùng, ổ C cứ phình ra hơn 10GB là nó tự động dọn. (THAY ĐỔI)")
        
        scroll_layout.addSpacing(15)
        footer_lbl = QLabel("* Tool này sinh ra để đóng vai trò dọn dẹp các thư mục rác (Cache/Remux/Proxy) ở trên chỉ với 1 click!")
        font_footer = QFont("Arial", 9)
        font_footer.setItalic(True)
        footer_lbl.setFont(font_footer)
        scroll_layout.addWidget(footer_lbl)
        
        scroll_layout.addStretch()

    def add_setting_item(self, parent_layout, title, desc, path_to_copy=None):
        frame = QWidget()
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 5, 0, 5)
        layout.setSpacing(2)
        
        lbl_title = QLabel(title)
        lbl_title.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(lbl_title)
        
        lbl_desc = QLabel(desc)
        lbl_desc.setFont(QFont("Arial", 9))
        lbl_desc.setWordWrap(True)
        layout.addWidget(lbl_desc)
        
        if path_to_copy:
            path_frame = QWidget()
            path_layout = QHBoxLayout(path_frame)
            path_layout.setContentsMargins(10, 0, 0, 5)
            
            entry = QLineEdit(path_to_copy)
            entry.setFont(QFont("Consolas", 9))
            entry.setReadOnly(True)
            path_layout.addWidget(entry)
            
            btn_copy = QPushButton("Copy")
            btn_copy.clicked.connect(lambda _, p=path_to_copy: self.copy_text(p))
            path_layout.addWidget(btn_copy)
            
            layout.addWidget(path_frame)
            
        parent_layout.addWidget(frame)

    def copy_text(self, text):
        QApplication.clipboard().setText(text)
        QMessageBox.information(self, "Đã Copy", f"Đã copy đường dẫn:\n{text}")

class BackupWorker(QThread):
    log_msg = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str)

    def __init__(self, src, dst):
        super().__init__()
        self.src = src
        self.dst = dst

    def run(self):
        try:
            if not self.src or not os.path.exists(self.src):
                self.log_msg.emit(f"[LỖI] Không tìm thấy thư mục gốc Drafts: {self.src}")
                self.finished_signal.emit(False, "Không tìm thấy thư mục gốc Drafts")
                return
                
            os.makedirs(self.dst, exist_ok=True)

            self.log_msg.emit(f"[*] Đang đồng bộ Drafts (Incremental Backup) từ C sang E...")
            self.log_msg.emit(f"    - Nguồn: {self.src}")
            self.log_msg.emit(f"    - Đích : {self.dst}")
            
            copied_files = 0
            total_size_copied = 0
            
            for root, dirs, files in os.walk(self.src):
                rel_path = os.path.relpath(root, self.src)
                target_dir = os.path.join(self.dst, rel_path) if rel_path != '.' else self.dst
                os.makedirs(target_dir, exist_ok=True)
                
                for file in files:
                    src_file = os.path.join(root, file)
                    dst_file = os.path.join(target_dir, file)
                    
                    try:
                        if not os.path.exists(dst_file) or os.path.getmtime(src_file) > os.path.getmtime(dst_file):
                            shutil.copy2(src_file, dst_file)
                            copied_files += 1
                            total_size_copied += os.path.getsize(src_file)
                    except Exception as e:
                        self.log_msg.emit(f"  -> Lỗi copy file {file}: {e}")
                            
            size_mb = total_size_copied / (1024 * 1024)
            self.log_msg.emit(f"[+] Hoàn tất Backup! Đã copy {copied_files} file mới/thay đổi ({size_mb:.2f} MB).")
            self.finished_signal.emit(True, "Backup thành công")
        except Exception as e:
            self.log_msg.emit(f"[-] Lỗi trong quá trình backup: {str(e)}")
            self.finished_signal.emit(False, str(e))

class CleanWorker(QThread):
    log_msg = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str)

    def __init__(self, user_data_dir, temp_dir):
        super().__init__()
        self.user_data_dir = user_data_dir
        self.temp_dir = temp_dir

    def run(self):
        try:
            # 1. Clean CapCut
            if not self.user_data_dir or not os.path.exists(self.user_data_dir):
                self.log_msg.emit(f"[LỖI] Không tìm thấy thư mục User Data: {self.user_data_dir}")
                self.finished_signal.emit(False, "Không tìm thấy thư mục User Data")
                return

            self.log_msg.emit(f"[*] Đang quét dọn các thư mục rác khủng khiếp của Capcut...")
            self.log_msg.emit(f"    Mục tiêu: Cache, Prerender, Proxy, AgencyCache, RemuxCache")
            
            deleted_size = 0
            deleted_files = 0
            
            junk_folders = ['cache', 'prerender', 'proxy', 'agencycache', 'remuxcache']
            
            for root, dirs, files in os.walk(self.user_data_dir, topdown=False):
                dir_name = os.path.basename(root).lower()
                if dir_name in junk_folders:
                    for f_name in files:
                        filepath = os.path.join(root, f_name)
                        try:
                            size = os.path.getsize(filepath)
                            os.remove(filepath)
                            deleted_size += size
                            deleted_files += 1
                        except Exception:
                            pass
                    
                    for d_name in dirs:
                        dirpath = os.path.join(root, d_name)
                        try:
                            shutil.rmtree(dirpath)
                        except Exception:
                            pass
                            
            size_gb = deleted_size / (1024**3)
            self.log_msg.emit(f"[+] Dọn dẹp xong ổ C! Đã xóa {deleted_files} file rác, giải phóng {size_gb:.2f} GB.")
            
            # 2. Clean Temp
            if os.path.exists(self.temp_dir):
                self.log_msg.emit(f"[*] Đang dọn dẹp thư mục Temp hệ thống ({self.temp_dir})...")
                deleted_size_temp = 0
                deleted_files_temp = 0
                
                for root, dirs, files in os.walk(self.temp_dir, topdown=False):
                    for f_name in files:
                        filepath = os.path.join(root, f_name)
                        try:
                            size = os.path.getsize(filepath)
                            os.remove(filepath)
                            deleted_size_temp += size
                            deleted_files_temp += 1
                        except Exception:
                            pass
                    for d_name in dirs:
                        dirpath = os.path.join(root, d_name)
                        try:
                            shutil.rmtree(dirpath)
                        except Exception:
                            pass
                            
                size_mb_temp = deleted_size_temp / (1024 * 1024)
                self.log_msg.emit(f"[+] Dọn dẹp Temp xong! Đã xóa {deleted_files_temp} file, giải phóng {size_mb_temp:.2f} MB.")
            
            self.finished_signal.emit(True, "Dọn rác thành công")
        except Exception as e:
            self.log_msg.emit(f"[-] Lỗi trong quá trình dọn dẹp: {str(e)}")
            self.finished_signal.emit(False, str(e))

class AudioScanWorker(QThread):
    log_msg = pyqtSignal(str)
    scan_result = pyqtSignal(list)
    finished_signal = pyqtSignal()

    def __init__(self, master_dir):
        super().__init__()
        self.master_dir = master_dir

    def run(self):
        self.log_msg.emit(f"[*] Đang quét tìm các thư mục truyện trong: {self.master_dir}")
        results = []
        try:
            for item in os.listdir(self.master_dir):
                story_dir = os.path.join(self.master_dir, item)
                if os.path.isdir(story_dir):
                    log_file = os.path.join(story_dir, "dulieuedit", "luu_tru.txt")
                    if os.path.exists(log_file):
                        try:
                            with open(log_file, "r", encoding="utf-8") as f:
                                lines = f.readlines()
                                
                            wav_files = [f for f in os.listdir(story_dir) if f.lower().endswith(".wav")]
                            if not wav_files:
                                continue
                                
                            def natural_sort_key(s):
                                return [int(text) if text.isdigit() else text.lower() for text in re.split(r'(\d+)', s)]
                                
                            wav_files.sort(key=natural_sort_key)
                            
                            pattern = re.compile(r"([a-zA-Z0-9_-]+\.wav) đến ([a-zA-Z0-9_-]+\.wav)")
                            chunks_to_delete = []
                            total_size = 0
                            seen_files = set()
                            
                            for line in lines:
                                line = line.strip()
                                match = pattern.search(line)
                                if match and "Đã xóa thành công" not in line:
                                    start_wav = match.group(1)
                                    end_wav = match.group(2)
                                    
                                    try:
                                        start_idx = wav_files.index(start_wav)
                                        end_idx = wav_files.index(end_wav)
                                        
                                        if start_idx <= end_idx:
                                            to_delete_files = wav_files[start_idx:end_idx+1]
                                            valid_files = []
                                            for wf in to_delete_files:
                                                wf_path = os.path.join(story_dir, wf)
                                                if os.path.exists(wf_path) and wf_path not in seen_files:
                                                    size = os.path.getsize(wf_path)
                                                    valid_files.append((wf_path, wf))
                                                    total_size += size
                                                    seen_files.add(wf_path)
                                            
                                            if valid_files:
                                                chunks_to_delete.append({
                                                    'start': start_wav,
                                                    'end': end_wav,
                                                    'files': valid_files
                                                })
                                    except ValueError:
                                        pass
                                        
                            if chunks_to_delete:
                                total_files = sum(len(chunk['files']) for chunk in chunks_to_delete)
                                results.append({
                                    "story_name": item,
                                    "story_dir": story_dir,
                                    "log_file": log_file,
                                    "chunks": chunks_to_delete,
                                    "total_size": total_size,
                                    "total_files": total_files
                                })
                        except Exception as e:
                            self.log_msg.emit(f"[-] Lỗi đọc log truyện {item}: {e}")
                            
            self.scan_result.emit(results)
        except Exception as e:
            self.log_msg.emit(f"[-] Lỗi quét thư mục: {e}")
        self.finished_signal.emit()

class AudioCleanWorker(QThread):
    log_msg = pyqtSignal(str)
    finished_signal = pyqtSignal(int, float)

    def __init__(self, items_to_clean):
        super().__init__()
        self.items_to_clean = items_to_clean

    def run(self):
        total_deleted_count = 0
        total_deleted_size = 0
        
        for item in self.items_to_clean:
            story_name = item['story_name']
            log_file = item['log_file']
            chunks = item['chunks']
            
            self.log_msg.emit(f"[*] Đang xóa audio truyện: {story_name}...")
            
            new_logs = []
            
            for chunk in chunks:
                start_wav = chunk['start']
                end_wav = chunk['end']
                files = chunk['files']
                
                deleted_this_chunk = 0
                
                for file_path, file_name in files:
                    try:
                        if os.path.exists(file_path):
                            size = os.path.getsize(file_path)
                            os.remove(file_path)
                            total_deleted_size += size
                            total_deleted_count += 1
                            deleted_this_chunk += 1
                    except Exception as e:
                        self.log_msg.emit(f"  -> Lỗi xóa {file_name}: {e}")
                
                if deleted_this_chunk > 0:
                    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
                    log_msg = f"[{now_str}] Đã xóa dọn dẹp thành công {deleted_this_chunk} file wav từ {start_wav} đến {end_wav}."
                    new_logs.append(log_msg)
                    self.log_msg.emit(f"[+] Đã xóa chuỗi: {start_wav} -> {end_wav} ({deleted_this_chunk} file)")
                    
            if new_logs:
                try:
                    with open(log_file, "a", encoding="utf-8") as f:
                        for log_msg in new_logs:
                            f.write(log_msg + "\n")
                except Exception as e:
                    self.log_msg.emit(f"[-] Lỗi ghi nhật ký cho {story_name}: {e}")
                    
        self.finished_signal.emit(total_deleted_count, total_deleted_size)


class CapCutToolApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dọn Dữ Liệu - Tác giả: Lâm Chủ Bảo Toàn")
        self.setMinimumSize(850, 800)
        self.setStyleSheet("""
            QMainWindow { background-color: #1c1c1c; }
            QWidget { background-color: #1c1c1c; color: #ffffff; }
            QLabel { color: #ffffff; }
            QGroupBox { font-weight: bold; border: 1px solid #444; border-radius: 4px; margin-top: 10px; padding-top: 15px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 3px 0 3px; }
            QLineEdit { background-color: #2d2d2d; color: #ffffff; border: 1px solid #3d3d3d; padding: 5px; }
            QPushButton { background-color: #3d3d3d; color: #ffffff; border: 1px solid #555555; padding: 6px 15px; border-radius: 4px; }
            QPushButton:hover { background-color: #4d4d4d; }
            QPushButton:disabled { background-color: #2d2d2d; color: #777777; border: 1px solid #3d3d3d; }
            QPushButton#accentButton { background-color: #005fb8; border: none; font-weight: bold; }
            QPushButton#accentButton:hover { background-color: #0078d4; }
            QTextEdit { background-color: #1e1e1e; color: #ffffff; font-family: Consolas; border: 1px solid #3d3d3d; }
            QTreeWidget { background-color: #2d2d2d; color: #ffffff; border: 1px solid #3d3d3d; }
            QTreeWidget::item:hover { background-color: #3d3d3d; }
            QHeaderView::section { background-color: #3d3d3d; color: #ffffff; padding: 5px; border: 1px solid #1c1c1c; }
        """)
        
        self.user_profile = os.environ.get('USERPROFILE', 'C:\\')
        self.capcut_user_data = os.path.join(self.user_profile, 'AppData', 'Local', 'CapCut', 'User Data')
        
        self.default_draft_src = os.path.join(self.capcut_user_data, 'Projects', 'com.lveditor.draft')
        self.default_draft_dst = r"E:\file app\pc\appcaichay\Cap Cut\CapCut Drafts"
        self.default_user_data = self.capcut_user_data
        
        self.load_config()
        self.setup_ui()
        
        QTimer.singleShot(500, self.check_paths_status)

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.current_draft_src = config.get('draft_src', self.default_draft_src)
                    self.current_draft_dst = config.get('draft_dst', self.default_draft_dst)
                    self.current_user_data = config.get('user_data', self.default_user_data)
                    self.current_audio_dir = config.get('audio_dir', "")
            except Exception:
                self.current_draft_src = self.default_draft_src
                self.current_draft_dst = self.default_draft_dst
                self.current_user_data = self.default_user_data
                self.current_audio_dir = ""
        else:
            self.current_draft_src = self.default_draft_src
            self.current_draft_dst = self.default_draft_dst
            self.current_user_data = self.default_user_data
            self.current_audio_dir = ""

    def save_config(self):
        config = {
            'draft_src': self.entry_draft_src.text().strip(),
            'draft_dst': self.entry_draft_dst.text().strip(),
            'user_data': self.entry_user_data.text().strip(),
            'audio_dir': getattr(self, 'entry_audio_dir', QLineEdit()).text().strip()
        }
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            self.log(f"[-] Lỗi lưu cấu hình: {e}")

    def check_paths_status(self):
        dst = self.entry_draft_dst.text().strip()
        if not os.path.exists(dst):
            try:
                os.makedirs(dst, exist_ok=True)
                self.log(f"[+] Đã tự động tạo thư mục backup đích: {dst}")
            except Exception as e:
                self.log(f"[-] Lỗi tạo thư mục backup đích: {e}")

        src = self.entry_draft_src.text().strip()
        if not os.path.exists(src):
            self.log("[-] Không tìm thấy đường dẫn Project mặc định của CapCut.")
            QMessageBox.warning(
                self,
                "Không tìm thấy đường dẫn", 
                f"Không tìm thấy đường dẫn CapCut Draft:\n{src}\n\nVui lòng chọn thủ công."
            )
            self.browse_folder(self.entry_draft_src)
        else:
            self.log("[+] Đã tải thành công các đường dẫn (Được lưu từ trước hoặc mặc định).")

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(15, 15, 15, 15)

        frame_title = QWidget()
        layout_title = QHBoxLayout(frame_title)
        layout_title.setContentsMargins(0, 0, 0, 0)
        
        lbl_title = QLabel("AUDIO-YT: DỌN RÁC & BACKUP CAPCUT")
        lbl_title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout_title.addWidget(lbl_title)
        
        layout_title.addStretch()
        
        btn_guide = QPushButton("⚙️ Hướng Dẫn Setup CapCut Chuẩn")
        btn_guide.clicked.connect(self.open_capcut_settings_guide)
        layout_title.addWidget(btn_guide)
        
        main_layout.addWidget(frame_title)

        frame_paths = QGroupBox(" Cấu Hình Đường Dẫn (Sẽ tự động lưu lại) ")
        layout_paths = QGridLayout(frame_paths)
        layout_paths.setSpacing(10)
        layout_paths.setContentsMargins(10, 20, 10, 10)

        layout_paths.addWidget(QLabel("Thư mục Draft (Nguồn C):"), 0, 0)
        self.entry_draft_src = QLineEdit(self.current_draft_src)
        layout_paths.addWidget(self.entry_draft_src, 0, 1)
        btn_browse_src = QPushButton("Chọn")
        btn_browse_src.clicked.connect(lambda: self.browse_folder(self.entry_draft_src))
        layout_paths.addWidget(btn_browse_src, 0, 2)

        layout_paths.addWidget(QLabel("Thư mục Backup (Đích E):"), 1, 0)
        self.entry_draft_dst = QLineEdit(self.current_draft_dst)
        layout_paths.addWidget(self.entry_draft_dst, 1, 1)
        btn_browse_dst = QPushButton("Chọn")
        btn_browse_dst.clicked.connect(lambda: self.browse_folder(self.entry_draft_dst))
        layout_paths.addWidget(btn_browse_dst, 1, 2)

        layout_paths.addWidget(QLabel("Thư mục User Data (Dọn rác):"), 2, 0)
        self.entry_user_data = QLineEdit(self.current_user_data)
        layout_paths.addWidget(self.entry_user_data, 2, 1)
        btn_browse_user = QPushButton("Chọn")
        btn_browse_user.clicked.connect(lambda: self.browse_folder(self.entry_user_data))
        layout_paths.addWidget(btn_browse_user, 2, 2)
        
        layout_paths.setColumnStretch(1, 1)
        main_layout.addWidget(frame_paths)
        
        frame_audio = QGroupBox(" Dọn Dẹp File Âm Thanh Đã Render (Theo luu_tru.txt) ")
        layout_audio = QGridLayout(frame_audio)
        layout_audio.setSpacing(10)
        layout_audio.setContentsMargins(10, 20, 10, 10)
        
        layout_audio.addWidget(QLabel("Thư mục tổng (Chứa các thư mục truyện):"), 0, 0)
        self.entry_audio_dir = QLineEdit(self.current_audio_dir)
        layout_audio.addWidget(self.entry_audio_dir, 0, 1)
        btn_browse_audio = QPushButton("Chọn")
        btn_browse_audio.clicked.connect(lambda: self.browse_folder(self.entry_audio_dir))
        layout_audio.addWidget(btn_browse_audio, 0, 2)
        
        self.btn_scan_audio = QPushButton("🔍 QUÉT TÌM AUDIO THỪA")
        self.btn_scan_audio.setObjectName("accentButton")
        self.btn_scan_audio.clicked.connect(self.action_scan_audio)
        layout_audio.addWidget(self.btn_scan_audio, 1, 0, 1, 3)

        self.lbl_audio_status = QLabel("Trạng thái: Sẵn sàng quét.")
        self.lbl_audio_status.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        layout_audio.addWidget(self.lbl_audio_status, 2, 0, 1, 3)

        self.audio_tree = QTreeWidget()
        self.audio_tree.setHeaderLabels(["Truyện / File", "Kích thước"])
        self.audio_tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.audio_tree.setMinimumHeight(150)
        self.audio_tree.setMaximumHeight(250)
        layout_audio.addWidget(self.audio_tree, 3, 0, 1, 3)

        audio_btn_layout = QHBoxLayout()
        self.btn_audio_select_all = QPushButton("Chọn Tất Cả")
        self.btn_audio_select_all.clicked.connect(self.audio_select_all)
        audio_btn_layout.addWidget(self.btn_audio_select_all)

        self.btn_audio_deselect_all = QPushButton("Bỏ Chọn Tất Cả")
        self.btn_audio_deselect_all.clicked.connect(self.audio_deselect_all)
        audio_btn_layout.addWidget(self.btn_audio_deselect_all)
        
        audio_btn_layout.addStretch()

        self.btn_audio_delete = QPushButton("🗑 XÓA CÁC MỤC ĐÃ CHỌN")
        self.btn_audio_delete.setStyleSheet("QPushButton { background-color: #d32f2f; border: none; font-weight: bold; } QPushButton:hover { background-color: #f44336; } QPushButton:disabled { background-color: #2d2d2d; color: #777777; }")
        self.btn_audio_delete.clicked.connect(self.audio_delete_selected)
        self.btn_audio_delete.setEnabled(False)
        audio_btn_layout.addWidget(self.btn_audio_delete)

        layout_audio.addLayout(audio_btn_layout, 4, 0, 1, 3)
        layout_audio.setColumnStretch(1, 1)
        main_layout.addWidget(frame_audio)

        frame_actions = QWidget()
        layout_actions = QHBoxLayout(frame_actions)
        layout_actions.setContentsMargins(0, 0, 0, 0)

        btn_backup = QPushButton("1. Đồng Bộ Drafts (C -> E)")
        btn_backup.clicked.connect(self.action_backup)
        layout_actions.addWidget(btn_backup)

        btn_clean = QPushButton("2. Dọn Rác (Cache/Proxy/Temp)")
        btn_clean.clicked.connect(self.action_clean)
        layout_actions.addWidget(btn_clean)

        layout_actions.addStretch()

        btn_all = QPushButton("3. 1-CLICK TẤT CẢ")
        btn_all.setObjectName("accentButton")
        btn_all.clicked.connect(self.action_all)
        layout_actions.addWidget(btn_all)

        main_layout.addWidget(frame_actions)

        lbl_log = QLabel("Nhật ký hoạt động:")
        lbl_log.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        main_layout.addWidget(lbl_log)
        
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setFont(QFont("Consolas", 9))
        self.log_area.setMinimumHeight(150)
        main_layout.addWidget(self.log_area)
        
        self.log("=== HỆ THỐNG SẴN SÀNG ===")
        self.log("Vui lòng lưu project CapCut trước khi thực hiện.")

    def browse_folder(self, entry_widget):
        current_path = entry_widget.text()
        
        if entry_widget == getattr(self, 'entry_audio_dir', None) and current_path:
            parent_dir = os.path.dirname(current_path)
            if os.path.exists(parent_dir):
                current_path = parent_dir
                
        folder_selected = QFileDialog.getExistingDirectory(self, "Chọn thư mục", current_path)
        if folder_selected:
            entry_widget.setText(folder_selected.replace("/", "\\"))
            self.save_config()
            self.log("[+] Đã lưu cấu hình đường dẫn mới.")

    def open_capcut_settings_guide(self):
        dialog = GuideDialog(self)
        dialog.exec()

    def log(self, message):
        self.log_area.append(message)
        scrollbar = self.log_area.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        QApplication.processEvents()

    def close_capcut(self):
        self.log("\n[-] Đang tắt CapCut để tránh lỗi mất/hỏng file...")
        subprocess.run('taskkill /F /IM CapCut.exe /T', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)

    def action_backup(self):
        reply = QMessageBox.question(self, "Xác nhận Backup", "Tắt CapCut và bắt đầu COPY THÔNG MINH (chỉ copy file mới)?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.close_capcut()
            self.log("\n--- BẮT ĐẦU ĐỒNG BỘ ---")
            src = self.entry_draft_src.text().strip()
            dst = self.entry_draft_dst.text().strip()
            self.save_config()
            
            self.backup_worker = BackupWorker(src, dst)
            self.backup_worker.log_msg.connect(self.log)
            self.backup_worker.finished_signal.connect(lambda success, msg: QMessageBox.information(self, "Thành công" if success else "Lỗi", msg))
            self.backup_worker.start()

    def action_clean(self):
        reply = QMessageBox.question(self, "Xác nhận Dọn dẹp", "Tắt CapCut và XÓA SẠCH file rác làm chậm máy?\n(Gồm: Cache CapCut và Temp hệ thống)",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.close_capcut()
            self.log("\n--- BẮT ĐẦU DỌN DẸP RÁC ---")
            user_data_dir = self.entry_user_data.text().strip()
            temp_dir = os.environ.get('TEMP', os.path.join(self.user_profile, 'AppData', 'Local', 'Temp'))
            self.save_config()
            
            self.clean_worker = CleanWorker(user_data_dir, temp_dir)
            self.clean_worker.log_msg.connect(self.log)
            self.clean_worker.finished_signal.connect(lambda success, msg: QMessageBox.information(self, "Thành công" if success else "Lỗi", msg))
            self.clean_worker.start()

    def action_all(self):
        reply = QMessageBox.question(self, "Xác nhận 1-Click", "Sẽ thực hiện:\n1. Tắt CapCut.\n2. Backup Drafts sang ổ E.\n3. Dọn sạch rác CapCut & Temp Windows.\n\nBắt đầu?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.close_capcut()
            self.log("\n--- BẮT ĐẦU QUÁ TRÌNH 1-CLICK TẤT CẢ ---")
            
            src = self.entry_draft_src.text().strip()
            dst = self.entry_draft_dst.text().strip()
            user_data_dir = self.entry_user_data.text().strip()
            temp_dir = os.environ.get('TEMP', os.path.join(self.user_profile, 'AppData', 'Local', 'Temp'))
            self.save_config()
            
            self.backup_worker = BackupWorker(src, dst)
            self.backup_worker.log_msg.connect(self.log)
            
            self.clean_worker = CleanWorker(user_data_dir, temp_dir)
            self.clean_worker.log_msg.connect(self.log)
            
            def on_clean_finished(success, msg):
                if success:
                    self.log("\n[+] XONG TOÀN BỘ QUÁ TRÌNH. BẠN CÓ THỂ MỞ LẠI CAPCUT!")
                    QMessageBox.information(self, "Hoàn tất", "Đã đồng bộ và dọn dẹp thành công!")
                else:
                    self.log(f"\n[-] Dọn dẹp lỗi: {msg}")
                    QMessageBox.warning(self, "Hoàn tất với lỗi", "Có lỗi xảy ra trong quá trình dọn dẹp, vui lòng xem log.")
            
            def on_backup_finished(success, msg):
                if success:
                    self.clean_worker.start()
                else:
                    self.log(f"\n[-] Backup lỗi: {msg}")
                    QMessageBox.warning(self, "Lỗi", "Backup thất bại, dừng quá trình.")
            
            self.backup_worker.finished_signal.connect(on_backup_finished)
            self.clean_worker.finished_signal.connect(on_clean_finished)
            
            self.backup_worker.start()

    # --- TÍCH HỢP QUÉT DỌN AUDIO VÀO GIAO DIỆN CHÍNH ---
    def action_scan_audio(self):
        audio_dir = self.entry_audio_dir.text().strip()
        self.save_config()
        
        if not audio_dir or not os.path.exists(audio_dir):
            self.log(f"[LỖI] Không tìm thấy thư mục tổng: {audio_dir}")
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn thư mục tổng chứa các thư mục truyện hợp lệ.")
            return
            
        self.lbl_audio_status.setText("Trạng thái: Đang quét thư mục...")
        self.btn_scan_audio.setEnabled(False)
        self.btn_audio_delete.setEnabled(False)
        self.audio_tree.clear()
        
        self.scan_worker = AudioScanWorker(audio_dir)
        self.scan_worker.log_msg.connect(self.log)
        self.scan_worker.scan_result.connect(self.on_scan_audio_result)
        self.scan_worker.finished_signal.connect(self.on_scan_audio_finished)
        self.scan_worker.start()

    def on_scan_audio_result(self, results):
        self.audio_tree.clear()
        
        for item in results:
            story_item = QTreeWidgetItem(self.audio_tree)
            size_mb = item['total_size'] / (1024 * 1024)
            story_item.setText(0, f"{item['story_name']} ({item['total_files']} files)")
            story_item.setText(1, f"{size_mb:.2f} MB")
            story_item.setFlags(story_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            story_item.setCheckState(0, Qt.CheckState.Checked)
            
            story_item.setData(0, Qt.ItemDataRole.UserRole, item)

        self.audio_tree.expandAll()
        
        if results:
            self.lbl_audio_status.setText(f"Trạng thái: Tìm thấy {len(results)} truyện có thể dọn dẹp.")
            self.btn_audio_delete.setEnabled(True)
        else:
            self.lbl_audio_status.setText("Trạng thái: Không tìm thấy dữ liệu nào cần dọn dẹp.")

    def on_scan_audio_finished(self):
        self.btn_scan_audio.setEnabled(True)

    def audio_select_all(self):
        for i in range(self.audio_tree.topLevelItemCount()):
            self.audio_tree.topLevelItem(i).setCheckState(0, Qt.CheckState.Checked)

    def audio_deselect_all(self):
        for i in range(self.audio_tree.topLevelItemCount()):
            self.audio_tree.topLevelItem(i).setCheckState(0, Qt.CheckState.Unchecked)

    def audio_delete_selected(self):
        items_to_clean = []
        for i in range(self.audio_tree.topLevelItemCount()):
            story_item = self.audio_tree.topLevelItem(i)
            if story_item.checkState(0) == Qt.CheckState.Checked:
                data = story_item.data(0, Qt.ItemDataRole.UserRole)
                if data:
                    items_to_clean.append(data)
                    
        if not items_to_clean:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn ít nhất một truyện để dọn dẹp.")
            return
            
        reply = QMessageBox.question(self, "Xác nhận", f"Bạn có chắc chắn muốn xóa dữ liệu của {len(items_to_clean)} truyện đã chọn?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                                     
        if reply == QMessageBox.StandardButton.Yes:
            self.btn_audio_delete.setEnabled(False)
            self.btn_scan_audio.setEnabled(False)
            self.lbl_audio_status.setText("Trạng thái: Đang xóa dữ liệu...")
            
            self.clean_worker = AudioCleanWorker(items_to_clean)
            self.clean_worker.log_msg.connect(self.log)
            self.clean_worker.finished_signal.connect(self.on_audio_clean_finished)
            self.clean_worker.start()

    def on_audio_clean_finished(self, deleted_count, deleted_size):
        size_mb = deleted_size / (1024 * 1024)
        QMessageBox.information(self, "Thành công", f"Đã xóa {deleted_count} file, giải phóng {size_mb:.2f} MB!")
        self.lbl_audio_status.setText("Trạng thái: Đã dọn dẹp xong.")
        self.btn_scan_audio.setEnabled(True)
        self.audio_tree.clear()

def main():
    app = QApplication(sys.argv)
    window = CapCutToolApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
