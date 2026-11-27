# -*- coding: utf-8 -*-
"""
Bộ Cào Truyện Đa Nguồn Pro (Story Scraper Pro) - AudioYT Studio
Hỗ trợ cào đa nền tảng truyện chữ: TruyenFull, Novel543, TangThuVien, Metruyenchu...
Tác giả / Bản quyền: Lâm Chủ Bảo Toàn (lamchubaotoan@gmail.com)
"""

import os
import re
import random
import time
import threading
import json
import socket
import zipfile
import tempfile
import shutil
from bs4 import BeautifulSoup

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QCheckBox, QGroupBox,
    QTextEdit, QFileDialog, QMessageBox, QDialog
)
# pyrefly: ignore[missing-import]
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QFont, QCloseEvent

try:
    import quick_input_helper
    quick_input_helper.enable_quick_input_buttons()
except Exception:
    pass


def get_caidataudio_dir():
    import sys
    import os
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
        # Nếu build thành thư mục (không dùng --onefile), file exe thường ở cấp ngoài, datacode ở trong
        if os.path.exists(os.path.join(base_dir, "datacode")):
            return os.path.join(base_dir, "datacode", "caidataudio")
        return os.path.join(base_dir, "caidataudio")
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if os.path.basename(script_dir).lower() == 'code':
        return os.path.join(os.path.dirname(script_dir), "caidataudio")
    return os.path.join(script_dir, "caidataudio")

# --- WRAPPER LỚP ĐỂ GIỮ NGUYÊN LOGIC CŨ CỦA TKINTER ---
class MockVar:
    def __init__(self, value=None):
        self._value = value
        self.callbacks = []
    def set(self, val):
        self._value = val
        for cb in self.callbacks: cb()
    def get(self):
        return self._value
    def trace_add(self, mode, callback):
        self.callbacks.append(callback)

class LogAreaWrapper:
    def __init__(self, qtextedit):
        self.q = qtextedit
    def config(self, state=None):
        pass 
    def insert(self, pos, text):
        from PyQt6.QtGui import QTextCursor
        cursor = self.q.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.q.setTextCursor(cursor)
        self.q.insertPlainText(text)
        self.see('end')
    def delete(self, start, end):
        self.q.clear()
    def see(self, pos):
        scrollbar = self.q.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())


# Thư viện giả lập trình duyệt
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.common.by import By
import urllib3
from selenium.common.exceptions import WebDriverException, InvalidSessionIdException

_sangtacviet_font_cache = {}

def decode_sangtacviet_font(driver, text, logger=None):
    has_pua = any(0xe000 <= ord(c) <= 0xf8ff for c in text)
    if not has_pua:
        return text
        
    try:
        import fontTools
        import brotli
    except ImportError:
        try:
            import subprocess, sys
            if logger: logger("Đang cài đặt thư viện fonttools và brotli để giải mã font (chỉ 1 lần)...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", "fonttools", "brotli"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            import fontTools
            import brotli
        except Exception as e:
            if logger: logger(f"Không thể cài đặt thư viện: {e}")
            return text

    import tempfile, os, hashlib, urllib.request
    from fontTools.ttLib import TTFont

    try:
        perfs = driver.execute_script("return window.performance.getEntriesByType('resource');")
        font_url = None
        for p in perfs:
            name = p.get('name', '')
            if '/fenc/' in name:
                font_url = name
                break
        
        if not font_url:
            return text

        if font_url in _sangtacviet_font_cache:
            decode_map = _sangtacviet_font_cache[font_url]
        else:
            f_obf = tempfile.NamedTemporaryFile(delete=False, suffix=".ttf")
            req = urllib.request.Request(font_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req) as response, open(f_obf.name, 'wb') as out_file:
                out_file.write(response.read())

            font_obf = TTFont(f_obf.name)
            glyf = font_obf['glyf']
            cmap_obf = font_obf.getBestCmap()
            
            def get_glyph_hash(gname):
                g = glyf[gname]
                if hasattr(g, 'getCoordinates'):
                    coords, endPts, flags = g.getCoordinates(glyf)
                    data = str(coords) + str(endPts) + str(flags)
                    return hashlib.md5(data.encode('utf-8')).hexdigest()
                return None

            std_keys = [k for k in cmap_obf.keys() if k < 0xe000]
            std_hashes = {}
            for k in std_keys:
                h = get_glyph_hash(cmap_obf[k])
                if h:
                    std_hashes[h] = chr(k)

            HOMOGLYPH_MAP = {
                0x0410: 'A', 0x0430: 'a', 0x0412: 'B', 0x0421: 'C', 0x0441: 'c',
                0x0415: 'E', 0x0435: 'e', 0x041d: 'H', 0x04bb: 'h', 0x0408: 'J',
                0x041c: 'M', 0x041e: 'O', 0x043e: 'o', 0x0420: 'P', 0x0440: 'p',
                0x0422: 'T', 0x0425: 'X', 0x0445: 'x', 0x0443: 'y', 0x051c: 'W',
                0x051d: 'w', 0x0455: 's', 0x0405: 'S', 0x04cf: 'l', 0x04c0: 'l',
                0x04ae: 'Y', 0x051b: 'q', 0x051a: 'Q', 0x043d: 'n',
                0x0456: 'i', 0x0406: 'I', 0x03bf: 'o', 0x039f: 'O', 0x0458: 'j',
                0x03f3: 'j', 0x044a: 'b', 0x04bd: 'c', 0x0501: 'd', 0x04d1: 'a'
            }

            pua_keys = [k for k in cmap_obf.keys() if k >= 0xe000]
            decode_map = {}
            for k in pua_keys:
                h = get_glyph_hash(cmap_obf[k])
                if h in std_hashes:
                    mapped_char = std_hashes[h]
                    mapped_ord = ord(mapped_char)
                    decode_map[chr(k)] = HOMOGLYPH_MAP.get(mapped_ord, mapped_char)
            
            font_obf.close()
            try:
                os.unlink(f_obf.name)
            except:
                pass
            
            _sangtacviet_font_cache[font_url] = decode_map

        res = list(text)
        for i, c in enumerate(res):
            if c in decode_map:
                res[i] = decode_map[c]
        
        return "".join(res)
    except Exception as e:
        if logger: logger(f"Lỗi giải mã font sangtacviet: {e}")
        return text

class TruyenScraperApp(QMainWindow):
    signal_log = pyqtSignal(str)
    signal_warn = pyqtSignal(str)
    signal_live = pyqtSignal(str, str)
    signal_run_on_main = pyqtSignal(object)

    def get_installed_browsers(self):
        browsers = []
        paths = {
            "Chrome": [
                os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
                os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
                os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe")
            ],
            "Edge": [
                os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
                os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe")
            ],
            "Firefox": [
                os.path.expandvars(r"%ProgramFiles%\Mozilla Firefox\firefox.exe"),
                os.path.expandvars(r"%ProgramFiles(x86)%\Mozilla Firefox\firefox.exe"),
                os.path.expandvars(r"%LocalAppData%\Mozilla Firefox\firefox.exe")
            ]
        }
        for name, locations in paths.items():
            for loc in locations:
                if os.path.exists(loc):
                    browsers.append(name)
                    break
        if not browsers:
            browsers = ["Chrome"]
        browsers.append("Tùy chỉnh (.exe)")
        return browsers

    def load_settings(self):
        import json
        settings_path = os.path.join(get_caidataudio_dir(), "settings.json")
        try:
            if os.path.exists(settings_path):
                with open(settings_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if "browser" in data and data["browser"] in self.installed_browsers:
                        self.browser_var.set(data["browser"])
                    if "custom_path" in data and os.path.exists(data["custom_path"]):
                        self.custom_browser_path_var.set(data["custom_path"])
                    if "root_dir" in data and os.path.exists(data["root_dir"]):
                        self.root_dir.set(data["root_dir"])
                    if "proxy" in data:
                        self.proxy_var.set(data["proxy"])
                    if "dns" in data:
                        self.dns_var.set(data["dns"])
                    if "custom_dns" in data:
                        self.custom_dns_var.set(data["custom_dns"])
                    if "network_mode" in data:
                        self.network_mode_var.set(data["network_mode"])
        except Exception:
            pass

    def save_settings(self, *args):
        import json
        data = {
            "browser": self.browser_var.get(),
            "custom_path": self.custom_browser_path_var.get(),
            "root_dir": self.root_dir.get(),
            "proxy": self.proxy_var.get(),
            "dns": self.dns_var.get(),
            "custom_dns": self.custom_dns_var.get(),
            "network_mode": self.network_mode_var.get()
        }
        settings_path = os.path.join(get_caidataudio_dir(), "settings.json")
        try:
            os.makedirs(get_caidataudio_dir(), exist_ok=True)
            with open(settings_path, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception:
            pass

    def __init__(self):
        super().__init__()
        
        self.signal_log.connect(self._do_log)
        self.signal_warn.connect(self._do_warn)
        self.signal_live.connect(self._do_live)
        self.signal_run_on_main.connect(self._do_run_on_main)
        
        self.installed_browsers = self.get_installed_browsers()
        self.setWindowTitle("Cào Truyện - Tác giả: Lâm Chủ Bảo Toàn")
        self.resize(850, 750)
        self.setStyleSheet('''
            QMainWindow { background-color: #1c1c1c; }
            QWidget { background-color: #1c1c1c; color: #ffffff; font-family: Arial; font-size: 10pt; }
            QLabel { color: #ffffff; }
            QLineEdit { background-color: #2d2d2d; color: #ffffff; border: 1px solid #3d3d3d; padding: 5px; }
            QComboBox { background-color: #2d2d2d; color: #ffffff; border: 1px solid #3d3d3d; padding: 4px; }
            QComboBox QAbstractItemView { background-color: #2d2d2d; color: #ffffff; selection-background-color: #3d3d3d; }
            QPushButton { background-color: #3d3d3d; color: #ffffff; border: 1px solid #555555; padding: 6px 12px; border-radius: 4px; }
            QPushButton:hover { background-color: #4d4d4d; }
            QPushButton:disabled { background-color: #2a2a2a; color: #777777; border: 1px solid #333333; }
            QPushButton#accent { background-color: #005fb8; border: none; font-weight: bold; }
            QPushButton#accent:hover { background-color: #0078d4; }
            QCheckBox { spacing: 5px; }
            QCheckBox::indicator { width: 15px; height: 15px; }
            QGroupBox { border: 1px solid #3d3d3d; margin-top: 10px; padding-top: 15px; }
            QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 3px; }
            QTextEdit { background-color: #1e1e1e; color: #ffffff; border: 1px solid #3d3d3d; }
        ''')

        # Variables
        self.save_dir = MockVar("")
        self.root_dir = MockVar("")
        self.novel_name_var = MockVar("")
        self.novel_status_var = MockVar("Đang Ra")
        self.browser_var = MockVar(self.installed_browsers[0])
        self.custom_browser_path_var = MockVar("")
        
        self.proxy_var = MockVar("")
        self.dns_var = MockVar("Google (8.8.8.8, 8.8.4.4)")
        self.custom_dns_var = MockVar("")
        
        # VPN Extension variables
        self.network_mode_var = MockVar("🌐 Mạng Mặc Định (Trực tiếp)")
        
        self.load_settings()
        self.browser_var.trace_add("write", lambda: self.save_settings())
        self.custom_browser_path_var.trace_add("write", lambda: self.save_settings())
        self.proxy_var.trace_add("write", lambda: self.save_settings())
        self.dns_var.trace_add("write", lambda: self.save_settings())
        self.custom_dns_var.trace_add("write", lambda: self.save_settings())
        self.network_mode_var.trace_add("write", lambda: self.save_settings())
        
        self.headless_var = MockVar(False)
        self.format_var = MockVar("Cũ (Chia 10 chương/file)")
        self.login_pause_var = MockVar(False)
        self.close_browser_var = MockVar(False)
        self.force_sequence_var = MockVar(True)
        
        self.sim_scroll_var = MockVar(True)
        self.scroll_down_var = MockVar(True)
        self.add_title_var = MockVar(True)
        self.fast_scrape_var = MockVar(False)
        self.block_ads_var = MockVar(False)
        
        self.driver = None
        self.current_browser = "Chrome"
        
        self.pause_event = threading.Event()
        self.pause_event.set()
        self.is_paused = False

        self.setup_ui()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # Grid cho thông tin cơ bản
        grid = QGridLayout()
        grid.setSpacing(10)
        
        grid.addWidget(QLabel("Link chương BẮT ĐẦU:"), 0, 0)
        self.url_entry = QLineEdit()
        grid.addWidget(self.url_entry, 0, 1, 1, 2)
        
        grid.addWidget(QLabel("Từ chương số:"), 1, 0)
        self.start_chap_entry = QLineEdit()
        grid.addWidget(self.start_chap_entry, 1, 1, 1, 2)
        
        grid.addWidget(QLabel("Đến chương số:"), 2, 0)
        self.end_chap_entry = QLineEdit()
        grid.addWidget(self.end_chap_entry, 2, 1, 1, 2)
        
        grid.addWidget(QLabel("Tên truyện:"), 3, 0)
        self.novel_name_entry = QLineEdit()
        self.novel_name_entry.textChanged.connect(self.novel_name_var.set)
        grid.addWidget(self.novel_name_entry, 3, 1)
        
        btn_resume = QPushButton("Chọn truyện cũ (Cào tiếp)")
        btn_resume.clicked.connect(self.choose_old_novel)
        grid.addWidget(btn_resume, 3, 2)
        
        grid.addWidget(QLabel("Trạng thái:"), 4, 0)
        self.combo_status = QComboBox()
        self.combo_status.addItems(["Hoàn Thành", "Đang Ra", "Tạm Ngưng", "Chưa Rõ"])
        self.combo_status.setCurrentText(self.novel_status_var.get())
        self.combo_status.currentTextChanged.connect(self.novel_status_var.set)
        grid.addWidget(self.combo_status, 4, 1, 1, 2)
        
        grid.addWidget(QLabel("Thư mục tổng (Root):"), 5, 0)
        self.root_dir_label = QLabel(self.root_dir.get())
        self.root_dir_label.setStyleSheet("color: #00ff00;")
        grid.addWidget(self.root_dir_label, 5, 1)
        btn_root = QPushButton("Chọn Thư Mục Tổng")
        btn_root.clicked.connect(self.choose_root_directory)
        grid.addWidget(btn_root, 5, 2)
        
        grid.addWidget(QLabel("Định dạng xuất:"), 6, 0)
        self.format_combo = QComboBox()
        self.format_combo.addItems(["Cũ (Chia 10 chương/file)", "Mới (Gộp 1 file có tag #vol, #ch)"])
        self.format_combo.setCurrentText(self.format_var.get())
        self.format_combo.currentTextChanged.connect(self.format_var.set)
        grid.addWidget(self.format_combo, 6, 1, 1, 2)
        
        grid.addWidget(QLabel("Trình duyệt:"), 7, 0)
        browser_layout = QHBoxLayout()
        self.browser_combo = QComboBox()
        self.browser_combo.addItems(self.installed_browsers)
        self.browser_combo.setCurrentText(self.browser_var.get())
        self.browser_combo.currentTextChanged.connect(self.browser_var.set)
        self.browser_combo.currentTextChanged.connect(self.on_browser_selected)
        browser_layout.addWidget(self.browser_combo)
        
        self.custom_browser_label = QLabel(self.custom_browser_path_var.get())
        self.custom_browser_label.setStyleSheet("color: gray;")
        browser_layout.addWidget(self.custom_browser_label)
        grid.addLayout(browser_layout, 7, 1, 1, 2)
        
        left_layout.addLayout(grid)
        
        # Khung tùy chọn
        opt_group = QGroupBox("Tùy chọn nâng cao")
        opt_layout = QGridLayout(opt_group)
        
        def make_chk(text, var):
            chk = QCheckBox(text)
            chk.setChecked(var.get())
            chk.stateChanged.connect(lambda state: var.set(state == 2))
            return chk
            
        opt_layout.addWidget(make_chk("Chạy ẩn trình duyệt", self.headless_var), 0, 0)
        opt_layout.addWidget(make_chk("Giả lập lướt (Đọc từ từ)", self.sim_scroll_var), 0, 1)
        opt_layout.addWidget(make_chk("Tự động kéo xuống cuối", self.scroll_down_var), 0, 2)
        opt_layout.addWidget(make_chk("Thêm tên chương vào đầu", self.add_title_var), 1, 0)
        opt_layout.addWidget(make_chk("Cào nhanh (Bỏ giới hạn chờ)", self.fast_scrape_var), 1, 1)
        opt_layout.addWidget(make_chk("Ép số chương tuần tự", self.force_sequence_var), 1, 2)
        opt_layout.addWidget(make_chk("Tạm dừng Đăng Nhập", self.login_pause_var), 2, 0)
        opt_layout.addWidget(make_chk("Đóng trình duyệt khi xong", self.close_browser_var), 2, 1)
        left_layout.addWidget(opt_group)
        
        # Khung Mạng & Kết nối
        net_group = QGroupBox("Mạng & Kết nối (Proxy, DNS & VPN)")
        net_layout = QGridLayout(net_group)
        
        # DNS Trình duyệt
        net_layout.addWidget(QLabel("DNS Trình duyệt:"), 0, 0)
        self.dns_combo = QComboBox()
        self.dns_combo.addItems([
            "Mặc định hệ thống", 
            "Google (8.8.8.8, 8.8.4.4)", 
            "Cloudflare (1.1.1.1)", 
            "AdGuard (Chặn QC)",
            "Tùy chỉnh DoH URL..."
        ])
        self.dns_combo.setCurrentText(self.dns_var.get())
        self.dns_combo.currentTextChanged.connect(self.dns_var.set)
        net_layout.addWidget(self.dns_combo, 0, 1)

        self.custom_dns_entry = QLineEdit()
        self.custom_dns_entry.setPlaceholderText("Nhập link DoH (VD: https://dns.google/dns-query)")
        self.custom_dns_entry.setText(self.custom_dns_var.get())
        self.custom_dns_entry.textChanged.connect(self.custom_dns_var.set)
        self.custom_dns_entry.setVisible(self.dns_var.get() == "Tùy chỉnh DoH URL...")
        def on_dns_changed(val):
            self.custom_dns_entry.setVisible(val == "Tùy chỉnh DoH URL...")
        self.dns_combo.currentTextChanged.connect(on_dns_changed)
        net_layout.addWidget(self.custom_dns_entry, 0, 2)
        
        # Chế độ Kết nối
        net_layout.addWidget(QLabel("Chế độ Mạng:"), 1, 0)
        self.network_mode_combo = QComboBox()
        self.network_mode_combo.addItems([
            "🌐 Mạng Mặc Định (Trực tiếp / Vượt Tường Lửa)",
            "🤖 Cài Proton VPN (Mở Tab Cài Đặt)",
            "⚙️ Proxy Thủ Công (Nhập IP:Port)"
        ])
        
        self.network_mode_combo.setCurrentText(self.network_mode_var.get())
        self.network_mode_combo.currentTextChanged.connect(self.network_mode_var.set)
        net_layout.addWidget(self.network_mode_combo, 1, 1, 1, 2)
        
        # Option 4: Manual Proxy
        self.w_manual_proxy = QWidget()
        l_proxy = QHBoxLayout(self.w_manual_proxy)
        l_proxy.setContentsMargins(0,0,0,0)
        l_proxy.addWidget(QLabel("IP:Port:"))
        self.proxy_entry = QLineEdit()
        self.proxy_entry.setPlaceholderText("VD: 127.0.0.1:8080")
        self.proxy_entry.setText(self.proxy_var.get())
        self.proxy_entry.textChanged.connect(self.proxy_var.set)
        l_proxy.addWidget(self.proxy_entry)
        net_layout.addWidget(self.w_manual_proxy, 4, 1, 1, 2)
        
        def update_network_ui(val):
            self.w_manual_proxy.setVisible(False)
            
            if "Proxy Thủ Công" in val:
                self.w_manual_proxy.setVisible(True)
                
        self.network_mode_combo.currentTextChanged.connect(update_network_ui)
        update_network_ui(self.network_mode_combo.currentText())
        
        left_layout.addWidget(net_group)
        
        # Khung Nút Bấm
        btn_layout = QHBoxLayout()
        self.run_btn = QPushButton("BẮT ĐẦU CÀO")
        self.run_btn.setObjectName("accent")
        self.run_btn.clicked.connect(self.start_scraping_thread)
        btn_layout.addWidget(self.run_btn)
        
        self.pause_btn = QPushButton("⏸ TẠM DỪNG")
        self.pause_btn.setEnabled(False)
        self.pause_btn.clicked.connect(self.toggle_pause)
        btn_layout.addWidget(self.pause_btn)
        
        self.stop_btn = QPushButton("⏹ DỪNG HẲN")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_scraping)
        btn_layout.addWidget(self.stop_btn)
        
        self.refresh_btn = QPushButton("🔄 LÀM MỚI BROWSER")
        self.refresh_btn.clicked.connect(self.refresh_browser_thread)
        btn_layout.addWidget(self.refresh_btn)
        left_layout.addLayout(btn_layout)
        
        # Log Area
        self.log_widget = QTextEdit()
        self.log_widget.setReadOnly(True)
        self.log_area = LogAreaWrapper(self.log_widget)
        left_layout.addWidget(self.log_widget, stretch=2)
        
        left_layout.addWidget(QLabel("Cảnh báo (Các chương bị thiếu cần xem xét):"))
        self.warn_widget = QTextEdit()
        self.warn_widget.setReadOnly(True)
        self.warn_widget.setMaximumHeight(100)
        self.warn_area = LogAreaWrapper(self.warn_widget)
        left_layout.addWidget(self.warn_widget)
        
        main_layout.addWidget(left_panel, stretch=6)
        
        # Right Panel (Live Preview)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.addWidget(QLabel("👁️ Xem trước trang web đang cào:"))
        self.live_widget = QTextEdit()
        self.live_widget.setReadOnly(True)
        self.live_area = LogAreaWrapper(self.live_widget)
        right_layout.addWidget(self.live_widget, stretch=1)
        main_layout.addWidget(right_panel, stretch=4)
        
        # Sync label to variable change
        self.root_dir.trace_add("write", lambda: self.root_dir_label.setText(self.root_dir.get()))
        self.custom_browser_path_var.trace_add("write", lambda: self.custom_browser_label.setText(self.custom_browser_path_var.get()))

    def get_close_status(self):
        """Trả về (can_close, title, message, block_close) cho AudioYT Launcher khi hỏi đóng tab."""
        is_busy = bool(
            getattr(self, 'is_running', False)
            or getattr(self, 'is_crawling', False)
            or (getattr(self, 'crawl_thread', None) and self.crawl_thread.is_alive())
            or (hasattr(self, 'stop_btn') and self.stop_btn.isEnabled())
        )
        if is_busy:
            return (
                False,
                "Xác nhận đóng Cào Truyện",
                "⚠️ Tool Cào Truyện đang trong tiến trình cào dữ liệu!\n\nNếu đóng tab lúc này, quá trình cào đang dở sẽ bị dừng.\n\nBạn có chắc chắn muốn DỪNG và ĐÓNG TAB không?",
                False,
            )
        return (True, "", "", False)

    def closeEvent(self, event: QCloseEvent):
        keep_browser = False
        if self.driver:
            try:
                _ = self.driver.current_url  # kiểm tra driver còn sống
                msg = QMessageBox(self)
                msg.setWindowTitle("Đóng ứng dụng")
                msg.setText(
                    "Trình duyệt đang mở. Bạn muốn:\n\n"
                    "• Giữ trình duyệt — để lần sau dùng lại (giữ đăng nhập/cookie)\n"
                    "• Đóng trình duyệt — tắt hoàn toàn"
                )
                msg.setIcon(QMessageBox.Icon.Question)
                keep_btn = msg.addButton("🔒 Giữ trình duyệt", QMessageBox.ButtonRole.AcceptRole)
                close_btn = msg.addButton("❌ Đóng trình duyệt", QMessageBox.ButtonRole.RejectRole)
                msg.setDefaultButton(keep_btn)
                msg.exec()
                keep_browser = (msg.clickedButton() == keep_btn)
            except:
                pass  # driver đã chết, không cần hỏi
        self.on_closing(keep_browser=keep_browser)
        event.accept()

    # Wrap .get() for entry fields so logic works unmodified
    class EntryWrapper:
        def __init__(self, qlineedit): self.q = qlineedit
        def get(self): return self.q.text()
    
    @property
    def url_entry_wrap(self): return self.EntryWrapper(self.url_entry)
    @property
    def start_chap_entry_wrap(self): return self.EntryWrapper(self.start_chap_entry)
    @property
    def end_chap_entry_wrap(self): return self.EntryWrapper(self.end_chap_entry)

    def update_live_preview(self, title, content):
        try:
            self.signal_live.emit(title, content)
        except RuntimeError:
            pass

    def _do_live(self, title, content):
        self.live_area.delete(None, None)
        preview_text = f"➤ {title}\n" + "="*40 + f"\n\n{content}"
        self.live_area.insert(None, preview_text)
        # Cuộn lên đầu thay vì xuống cuối
        scrollbar = self.live_area.q.verticalScrollBar()
        scrollbar.setValue(0)

    def warn_log(self, message):
        try:
            self.signal_warn.emit(message)
        except RuntimeError:
            pass

    def _do_warn(self, message):
        self.warn_area.insert(None, message + "\n")
        self.warn_area.see(None)
        if os.environ.get("AUDIOYT_HOSTED") == "1":
            print(message, flush=True)

    def log(self, message):
        try:
            self.signal_log.emit(message)
        except RuntimeError:
            pass

    def _do_log(self, message):
        self.log_area.insert(None, message + "\n")
        self.log_area.see(None)
        if os.environ.get("AUDIOYT_HOSTED") == "1":
            skip_chapter_keywords = (
                "Đang đọc từ từ",
                "Bỏ qua giả lập đọc",
                "Lưu Xong [Chương",
                "Lưu Xong [Chapter",
                "Tự động chuyển tiếp sang cào Chương",
                "Điều hướng vào Chương",
            )
            if not any(k in message for k in skip_chapter_keywords):
                print(message, flush=True)
        
    def _do_run_on_main(self, func):
        try:
            func()
        except Exception as e:
            print(f"Error in _do_run_on_main: {e}")

    def safe_emit_run_on_main(self, *args):
        try:
            self.signal_run_on_main.emit(*args)
        except RuntimeError:
            pass

    def choose_root_directory(self):
        folder_selected = QFileDialog.getExistingDirectory(self, "Chọn thư mục tổng (Root)")
        if folder_selected:
            self.root_dir.set(folder_selected)
            self.save_settings()

    def choose_old_novel(self):
        root = self.root_dir.get() if os.path.exists(self.root_dir.get()) else ""
        folder_selected = QFileDialog.getExistingDirectory(self, "Chọn thư mục truyện đã cào để tiếp tục", root)
        if folder_selected:
            folder_name = os.path.basename(folder_selected)
            parent_dir = os.path.dirname(folder_selected)
            
            match = re.match(r'^(Hoàn Thành|Đang Ra|Tạm Ngưng|Chưa Rõ) - (.*)$', folder_name)
            if match:
                status = match.group(1)
                name = match.group(2)
                self.novel_status_var.set(status)
                self.combo_status.setCurrentText(status)
                self.novel_name_var.set(name)
                self.novel_name_entry.setText(name)
                if parent_dir != self.root_dir.get():
                    self.root_dir.set(parent_dir)
                    self.save_settings()
            else:
                self.log(f"[*] Tên thư mục không chứa trạng thái, sẽ tự điền tên: {folder_name}")
                self.novel_name_var.set(folder_name)
                self.novel_name_entry.setText(folder_name)
                if parent_dir != self.root_dir.get():
                    self.root_dir.set(parent_dir)
                    self.save_settings()
                    
            # Quét tìm chương lớn nhất đã cào
            max_existing_chap = 0
            latest_chap_content = ""
            latest_chap_title = ""
            out_format = self.format_var.get()
            
            if "Cũ" in out_format:
                latest_file = None
                for fname in os.listdir(folder_selected):
                    if fname.endswith(".txt") and fname.startswith("ch"):
                        m = re.search(r'ch\d+-ch(\d+)\.txt', fname)
                        if m:
                            y = int(m.group(1))
                            if y > max_existing_chap:
                                max_existing_chap = y
                                latest_file = os.path.join(folder_selected, fname)
                if latest_file:
                    try:
                        with open(latest_file, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            # Tách các chương bằng chuỗi "---..."
                            parts = content.split("-" * 50)
                            parts = [p.strip() for p in parts if p.strip()]
                            if parts:
                                latest_chap_content = parts[-1]
                            else:
                                latest_chap_content = content.strip()
                            latest_chap_title = f"Chương {max_existing_chap}"
                    except: pass
            else:
                merged_file = os.path.join(folder_selected, "Truyen_Gop.txt")
                if os.path.exists(merged_file):
                    try:
                        with open(merged_file, 'r', encoding='utf-8', errors='ignore') as mf:
                            m_content = mf.read()
                            matches = list(re.finditer(r'(#ch:\s*)?Chương\s*(\d+)', m_content, re.IGNORECASE))
                            if matches:
                                last_match = max(matches, key=lambda m: int(m.group(2)))
                                max_existing_chap = int(last_match.group(2))
                                start_pos = last_match.start()
                                
                                # Lấy nội dung từ chương lớn nhất đến chương tiếp theo (nếu bị chèn sau) hoặc đến cuối
                                text_after = m_content[start_pos + len(last_match.group(0)):]
                                next_match = re.search(r'(#ch:\s*)?Chương\s*\d+', text_after, re.IGNORECASE)
                                if next_match:
                                    end_pos = start_pos + len(last_match.group(0)) + next_match.start()
                                    latest_chap_content = m_content[start_pos:end_pos]
                                else:
                                    latest_chap_content = m_content[start_pos:]
                                
                                latest_chap_title = f"Chương {max_existing_chap}"
                    except: pass
                    
            if max_existing_chap > 0:
                self.start_chap_entry.setText(str(max_existing_chap + 1))
                self.log(f"[*] Phát hiện đã cào đến chương {max_existing_chap}. Tự động điền Chương Bắt Đầu là {max_existing_chap + 1}.")
                if latest_chap_content:
                    self.update_live_preview(f"[Đã cào] {latest_chap_title}", latest_chap_content.strip())
            else:
                self.log(f"[*] Chưa quét được dữ liệu chương cũ trong thư mục này.")

    def on_browser_selected(self, event):
        if self.browser_var.get() == "Tùy chỉnh (.exe)":
            filepath, _ = QFileDialog.getOpenFileName(
                self,
                caption="Chọn file chạy của trình duyệt (.exe)",
                filter="Executable files (*.exe);;All files (*.*)"
            )
            if filepath:
                self.custom_browser_path_var.set(filepath)
            else:
                self.browser_var.set(self.installed_browsers[0])
                self.custom_browser_path_var.set("")
        else:
            self.custom_browser_path_var.set("")

    def switch_tool(self, target_script):
        from PyQt6.QtWidgets import QApplication, QMessageBox
        import subprocess, sys, os
        
        # Nếu đang chạy bên trong AudioYT Launcher (qua tool_host hoặc in-process)
        if os.environ.get("AUDIOYT_HOSTED") == "1":
            app_class_name = "SangTacVietApp" if "STV" in target_script else "TruyenScraperApp"
            print(f"CMD_SWITCH_TOOL:{app_class_name}", flush=True)
            if getattr(self, 'driver', None):
                try: self.driver.quit()
                except: pass
            self.closeEvent = lambda e: e.accept()
            self.close()
            return

        audio_yt_app = None
        for w in QApplication.topLevelWidgets():
            if w.inherits("QMainWindow") and hasattr(w, "open_tool"):
                audio_yt_app = w
                break
                
        if audio_yt_app:
            app_class_name = "SangTacVietApp" if target_script == "toolcaotruyenSTV.py" else "TruyenScraperApp"
            current_idx = audio_yt_app.tabs.indexOf(self)
            if current_idx != -1:
                tab_title = audio_yt_app.tabs.tabText(current_idx)
                tab_id = audio_yt_app.tabs.tabToolTip(current_idx)
                
                if getattr(self, 'driver', None):
                    try: self.driver.quit()
                    except: pass
                
                audio_yt_app.close_tab(current_idx)
                audio_yt_app.open_tool(tab_id, tab_title, app_class_name, insert_index=current_idx)
                return
                
        script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), target_script)
        if os.path.exists(script_path):
            subprocess.Popen([sys.executable, script_path])
            if getattr(self, 'driver', None):
                try:
                    self.driver.quit()
                except:
                    pass
            self.close()
        else:
            QMessageBox.warning(self, "Lỗi", f"Không tìm thấy file {target_script}")

    def stop_scraping(self):
        if not getattr(self, 'is_stopped', True):
            # Hỏi ý kiến người dùng
            msg = QMessageBox(self)
            msg.setWindowTitle("Dừng Cào")
            msg.setText("Bạn có muốn đóng trình duyệt hiện tại không, hay giữ lại để cào tiếp?")
            msg.setIcon(QMessageBox.Icon.Question)
            
            btn_close = msg.addButton("Đóng trình duyệt", QMessageBox.ButtonRole.AcceptRole)
            btn_keep = msg.addButton("Giữ lại cào tiếp", QMessageBox.ButtonRole.RejectRole)
            btn_cancel = msg.addButton("Hủy (Tiếp tục cào)", QMessageBox.ButtonRole.DestructiveRole)
            
            msg.exec()
            
            if msg.clickedButton() == btn_cancel:
                return  # Hủy thao tác dừng
                
            self._force_close_browser_on_stop = (msg.clickedButton() == btn_close)
            
            self.is_stopped = True
            self.pause_event.set()
            self.log("⏹ ĐANG DỪNG CÀO... Sẽ kết thúc tác vụ hiện tại và dừng lại.")
            self.stop_btn.setEnabled(False)
            self.pause_btn.setEnabled(False)

    def on_closing(self, keep_browser=False):
        """Hàm dọn dẹp khi người dùng tắt ứng dụng"""
        if self.driver:
            if keep_browser:
                # Chỉ ngắt tham chiếu, giữ trình duyệt chạy để reconnect lần sau
                self.driver = None
            else:
                try:
                    self.driver.quit()
                except:
                    pass
                self.clear_browser_session()
        

    def toggle_pause(self):
        if not self.is_paused:
            self.is_paused = True
            self.pause_event.clear()
            self.pause_btn.setText("▶ TIẾP TỤC")
            self.refresh_btn.setEnabled(True)
            self.log("⏸️ ĐÃ TẠM DỪNG. (Hệ thống sẽ dừng lại sau khi xử lý xong tác vụ hiện tại)")
        else:
            self.is_paused = False
            self.pause_event.set()
            self.pause_btn.setText("⏸ TẠM DỪNG")
            self.refresh_btn.setEnabled(False)
            self.log("▶ ĐÃ TIẾP TỤC CÀO.")

    # --- QUẢN LÝ SESSION TRÌNH DUYỆT (để reconnect khi khởi động lại tool) ---
    DEBUGGER_PORT = 9222

    def _find_free_port(self, start_port=9222):
        """Tìm port trống bắt đầu từ start_port"""
        for port in range(start_port, start_port + 100):
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(0.05)
                    result = s.connect_ex(('127.0.0.1', port))
                    if result != 0:  # Port trống
                        return port
            except:
                continue
        return start_port  # fallback

    def save_browser_session(self, port, browser_type):
        """Lưu thông tin session trình duyệt ra file để reconnect sau"""
        try:
            os.makedirs(get_caidataudio_dir(), exist_ok=True)
            data = {
                "debugger_port": port,
                "browser_type": browser_type,
            }
            session_file = os.path.join(get_caidataudio_dir(), "browser_session.json")
            with open(session_file, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception:
            pass

    def clear_browser_session(self):
        """Xóa file session khi không còn trình duyệt"""
        try:
            session_file = os.path.join(get_caidataudio_dir(), "browser_session.json")
            if os.path.exists(session_file):
                os.remove(session_file)
        except Exception:
            pass

    def _is_port_active(self, port):
        """Kiểm tra xem port có đang được sử dụng không (= trình duyệt còn chạy)"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.05)
                return s.connect_ex(('127.0.0.1', port)) == 0
        except:
            return False

    def try_reconnect_browser(self):
        """Thử kết nối lại trình duyệt cũ qua Remote Debugging Port.
        Trả về (driver, session_info) nếu thành công, (None, None) nếu thất bại."""
        session_file = os.path.join(get_caidataudio_dir(), "browser_session.json")
        if not os.path.exists(session_file):
            return None, None
        try:
            with open(session_file, "r", encoding="utf-8") as f:
                session = json.load(f)
            port = session.get("debugger_port", self.DEBUGGER_PORT)
            browser_type = session.get("browser_type", "Edge")

            # Kiểm tra port còn active không
            if not self._is_port_active(port):
                self.clear_browser_session()
                return None, None

            # Thử kết nối qua debuggerAddress
            if browser_type == "Firefox":
                # Firefox không hỗ trợ debuggerAddress kiểu Chromium
                self.clear_browser_session()
                return None, None
            elif browser_type == "Chrome" or browser_type == "Tùy chỉnh (.exe)":
                options = ChromeOptions()
                options.add_experimental_option("debuggerAddress", f"127.0.0.1:{port}")
                driver = webdriver.Chrome(options=options)
            else:  # Edge
                options = EdgeOptions()
                options.add_experimental_option("debuggerAddress", f"127.0.0.1:{port}")
                driver = webdriver.Edge(options=options)

            # Ping để chắc chắn driver hoạt động
            _ = driver.current_url
            return driver, session
        except Exception:
            self.clear_browser_session()
            return None, None

    def create_driver(self):
        # Tìm port trống cho remote debugging
        debug_port = self._find_free_port(self.DEBUGGER_PORT)
        
        # Hàm hỗ trợ áp dụng cấu hình proxy và DNS
        def apply_network_options(opt, is_firefox=False):
            # Nếu mode là Proxy Thủ Công, ta áp dụng manual proxy qua options
            mode = getattr(self, 'network_mode_var', MockVar("")).get()
            if "Proxy" in mode:
                proxy = self.proxy_var.get().strip()
                if proxy:
                    if is_firefox:
                        opt.set_preference("network.proxy.type", 1)
                        host_port = proxy.split(":")
                        if len(host_port) >= 2:
                            opt.set_preference("network.proxy.http", host_port[0])
                            opt.set_preference("network.proxy.http_port", int(host_port[1]))
                            opt.set_preference("network.proxy.ssl", host_port[0])
                            opt.set_preference("network.proxy.ssl_port", int(host_port[1]))
                    else:
                        opt.add_argument(f"--proxy-server={proxy}")
                    
            if not is_firefox:
                if "Proton VPN" not in mode:
                    opt.add_argument("--host-resolver-rules=MAP sangtacviet.pro 103.82.20.93, MAP sangtacviet.com 103.82.20.93, MAP sangtacviet.vip 103.82.20.93")

            dns_type = self.dns_var.get()
            doh_url = ""
            if dns_type == "Google (8.8.8.8, 8.8.4.4)":
                doh_url = "https://dns.google/dns-query"
            elif dns_type == "Cloudflare (1.1.1.1)":
                doh_url = "https://cloudflare-dns.com/dns-query"
            elif dns_type == "AdGuard (Chặn QC)":
                doh_url = "https://dns.adguard-dns.com/dns-query"
            elif dns_type == "Tùy chỉnh DoH URL...":
                doh_url = self.custom_dns_var.get().strip()

            if doh_url:
                if is_firefox:
                    opt.set_preference("network.trr.mode", 2)
                    opt.set_preference("network.trr.uri", doh_url)
                else:
                    opt.add_argument("--secure-dns-mode=secure")
                    opt.add_argument(f"--secure-dns-templates={doh_url}")

        if self.current_browser == "Tùy chỉnh (.exe)":
            custom_path = self.custom_browser_path_var.get()
            if not custom_path or not os.path.exists(custom_path):
                self.log("❌ Lỗi: Chưa chọn hoặc không tìm thấy file .exe của trình duyệt tùy chỉnh.")
                return None
                
            options = ChromeOptions()
            options.binary_location = custom_path
            options.page_load_strategy = 'eager'
            
            profile_name = "browser_profile_custom" if debug_port == self.DEBUGGER_PORT else f"browser_profile_custom_{debug_port}"
            profile_dir = os.path.abspath(os.path.join(get_caidataudio_dir(), profile_name))
            options.add_argument(f"--user-data-dir={profile_dir}")
            
            if self.headless_var.get(): options.add_argument("--headless") 
            apply_network_options(options)
            
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--log-level=3")
            options.add_argument("window-size=1280,720")
            options.add_argument(f"--remote-debugging-port={debug_port}")
            driver = webdriver.Chrome(options=options)
            driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
            })
            self.save_browser_session(debug_port, self.current_browser)
            return driver
        elif self.current_browser == "Chrome":
            options = ChromeOptions()
            options.page_load_strategy = 'eager'
            profile_name = "browser_profile_chrome" if debug_port == self.DEBUGGER_PORT else f"browser_profile_chrome_{debug_port}"
            profile_dir = os.path.abspath(os.path.join(get_caidataudio_dir(), profile_name))
            options.add_argument(f"--user-data-dir={profile_dir}")
            if self.headless_var.get(): options.add_argument("--headless") 
            apply_network_options(options)
            
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--log-level=3")
            options.add_argument("window-size=1280,720")
            options.add_argument(f"--remote-debugging-port={debug_port}")
            driver = webdriver.Chrome(options=options)
            driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
            })
            self.save_browser_session(debug_port, self.current_browser)
            return driver
        elif self.current_browser == "Firefox":
            from selenium.webdriver.firefox.options import Options as FirefoxOptions
            options = FirefoxOptions()
            options.page_load_strategy = 'eager'
            
            profile_name = "browser_profile_firefox" if debug_port == self.DEBUGGER_PORT else f"browser_profile_firefox_{debug_port}"
            profile_dir = os.path.abspath(os.path.join(get_caidataudio_dir(), profile_name))
            os.makedirs(profile_dir, exist_ok=True)
            options.set_preference("profile", profile_dir)
            options.add_argument("-profile")
            options.add_argument(profile_dir)
            
            if self.headless_var.get(): options.add_argument("--headless")
            apply_network_options(options, is_firefox=True)
            
            options.set_preference("dom.webdriver.enabled", False)
            options.set_preference('useAutomationExtension', False)
            driver = webdriver.Firefox(options=options)
            # Firefox không hỗ trợ reconnect qua debuggerAddress
            return driver
        else:
            options = EdgeOptions()
            options.page_load_strategy = 'eager'
            profile_name = "browser_profile_edge" if debug_port == self.DEBUGGER_PORT else f"browser_profile_edge_{debug_port}"
            profile_dir = os.path.abspath(os.path.join(get_caidataudio_dir(), profile_name))
            options.add_argument(f"--user-data-dir={profile_dir}")
            if self.headless_var.get(): options.add_argument("--headless")
            apply_network_options(options)
            
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--log-level=3")
            options.add_argument("window-size=1280,720")
            options.add_argument(f"--remote-debugging-port={debug_port}")
            driver = webdriver.Edge(options=options)
            self.save_browser_session(debug_port, self.current_browser)
            return driver

    def get_or_create_driver(self, is_initial=False):
        """Lấy trình duyệt hiện tại, thử reconnect trình duyệt cũ, hoặc tạo mới"""
        # 1. Nếu driver hiện tại còn sống → kiểm tra xem có khớp cấu hình không, dùng luôn nếu khớp
        if self.driver:
            # Kiểm tra xem user có đổi trình duyệt trên UI không
            ui_browser = getattr(self, 'current_browser', self.browser_var.get()).lower()
            if "edge" in ui_browser: ui_browser = "msedge"
            elif "tùy chỉnh" in ui_browser: ui_browser = "chrome"
            
            try:
                driver_name = self.driver.name.lower()
                if "edge" in driver_name: driver_name = "msedge"
                if driver_name != ui_browser:
                    self.log(f"🔄 Đã phát hiện đổi trình duyệt sang {self.browser_var.get()}. Đang đóng trình duyệt cũ...")
                    self.driver.quit()
                    self.driver = None
                    self.clear_browser_session()
                else:
                    _ = self.driver.current_url
                    return self.driver
            except:
                self.log("⚠️ Trình duyệt cũ đã mất kết nối hoặc bị đóng.")
                self.driver = None

        # 2. Quét các trình duyệt cũ đang chạy trên các port debugging (Chỉ khi khởi động)
        if is_initial:
            def scan_active_browsers():
                import urllib.request
                import concurrent.futures
                
                def check_port(port):
                    if self._is_port_active(port):
                        try:
                            req = urllib.request.Request(f"http://127.0.0.1:{port}/json/list", headers={'User-Agent': 'Mozilla/5.0'})
                            with urllib.request.urlopen(req, timeout=0.2) as response:
                                data = json.loads(response.read().decode('utf-8'))
                                current_url = "Tab trống"
                                for tab in data:
                                    if tab.get('type') == 'page' and tab.get('url') and not tab['url'].startswith('devtools://'):
                                        current_url = tab['url']
                                        break
                                return {"port": port, "url": current_url}
                        except:
                            pass
                    return None

                active = []
                with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
                    results = executor.map(check_port, range(self.DEBUGGER_PORT, self.DEBUGGER_PORT + 20))
                    for r in results:
                        if r: active.append(r)
                return active

            active_browsers = scan_active_browsers()
            if active_browsers:
                user_choice_event = threading.Event()
                user_choice = {"port": None}
                
                def show_browser_list_dialog():
                    from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QListWidget, QHBoxLayout, QPushButton, QMessageBox
                    dialog = QDialog(self)
                    dialog.setWindowTitle("Phát hiện trình duyệt vô chủ")
                    dialog.resize(500, 250)
                    layout = QVBoxLayout(dialog)
                    layout.addWidget(QLabel("🔍 Quét thấy các trình duyệt đang mở ở chế độ gỡ lỗi (Debugging):"))
                    
                    list_widget = QListWidget()
                    for b in active_browsers:
                        list_widget.addItem(f"Port {b['port']} - {b['url'][:60]}...")
                    layout.addWidget(list_widget)
                    if active_browsers:
                        list_widget.setCurrentRow(0)
                    
                    btn_layout = QHBoxLayout()
                    btn_use = QPushButton("🔄 Dùng trình duyệt đã chọn")
                    btn_new = QPushButton("🆕 Tạo trình duyệt mới")
                    
                    btn_use.setStyleSheet("background-color: #4CAF50; color: white; padding: 5px;")
                    btn_new.setStyleSheet("background-color: #f44336; color: white; padding: 5px;")
                    
                    btn_layout.addWidget(btn_use)
                    btn_layout.addWidget(btn_new)
                    layout.addLayout(btn_layout)
                    
                    def on_use():
                        idx = list_widget.currentRow()
                        if idx >= 0:
                            user_choice["port"] = active_browsers[idx]["port"]
                            dialog.accept()
                        else:
                            QMessageBox.warning(dialog, "Lỗi", "Vui lòng chọn 1 trình duyệt trong danh sách!")
                    
                    def on_new():
                        user_choice["port"] = None
                        dialog.reject()
                        
                    btn_use.clicked.connect(on_use)
                    btn_new.clicked.connect(on_new)
                    
                    dialog.exec()
                    user_choice_event.set()
                    
                self.safe_emit_run_on_main(show_browser_list_dialog)
                user_choice_event.wait()
                
                selected_port = user_choice["port"]
                if selected_port:
                    browser_type = getattr(self, 'current_browser', self.browser_var.get())
                    self.log(f"🔄 Đang kết nối lại trình duyệt cũ ở Port {selected_port}...")
                    try:
                        if browser_type == "Chrome" or browser_type == "Tùy chỉnh (.exe)":
                            options = ChromeOptions()
                            options.add_experimental_option("debuggerAddress", f"127.0.0.1:{selected_port}")
                            reconnected_driver = webdriver.Chrome(options=options)
                        elif browser_type == "Firefox":
                            self.log("⚠️ Firefox không hỗ trợ kết nối lại. Sẽ tạo mới.")
                            reconnected_driver = None
                        else:
                            options = EdgeOptions()
                            options.add_experimental_option("debuggerAddress", f"127.0.0.1:{selected_port}")
                            reconnected_driver = webdriver.Edge(options=options)
                            
                        if reconnected_driver:
                            self.log("✅ Đã kết nối lại trình duyệt cũ thành công!")
                            self.driver = reconnected_driver
                            self.save_browser_session(selected_port, browser_type)
                            return self.driver
                    except Exception as e:
                        self.log(f"❌ Lỗi kết nối lại: {e}")
                else:
                    self.log("🆕 Bỏ qua các trình duyệt cũ và tạo mới (không đóng để tránh ảnh hưởng tool khác)...")
                    self.clear_browser_session()

        # 3. Tạo trình duyệt mới (logic gốc)
        # LUÔN CẬP NHẬT LẠI THIẾT LẬP TỪ GIAO DIỆN TRƯỚC KHI TẠO MỚI (Trình duyệt, VPN...)
        self.current_browser = self.browser_var.get()
        vpn_active = "Proton VPN" in self.network_mode_var.get()
        
        if vpn_active:
            self.log(f"⏳ Đang khởi động trình duyệt {self.current_browser} với VPN...")
        else:
            self.log(f"⏳ Đang khởi động trình duyệt {self.current_browser}...")
        try:
            self.driver = self.create_driver()
        except Exception as e:
            self.log(f"❌ Lỗi {self.current_browser}: {e}. Thử chuyển qua Edge...")
            self.current_browser = "Edge"
            try:
                self.driver = self.create_driver()
            except Exception as e2:
                self.log(f"❌ Lỗi: Không thể khởi chạy trình duyệt. {e2}")
                return None
        
        # Mở tab cài Proton VPN nếu chọn
        if vpn_active and self.driver:
            self.log("🌐 Mở tab cài đặt Proton VPN. Vui lòng cài đặt và bật VPN, sau đó cài đặt hoàn tất thì cào tiếp!")
            try:
                self.driver.execute_script("window.open('https://chromewebstore.google.com/detail/proton-vpn-fast-secure/jplgfhpmjnbigmhklmmbgecoobifkmpa', '_blank');")
            except:
                pass
        
        return self.driver

    def refresh_browser_thread(self):
        """Khởi động luồng làm mới trình duyệt để không đơ UI"""
        threading.Thread(target=self.refresh_browser_logic, daemon=True).start()

    def refresh_browser_logic(self):
        self.log("🔄 Đang đóng trình duyệt cũ và khởi tạo lại...")
        self.refresh_btn.setEnabled(False)
        self.run_btn.setEnabled(False)
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
            self.driver = None
        self.clear_browser_session()
        
        self.get_or_create_driver()
        self.log("✅ Đã làm mới trình duyệt thành công! Bạn có thể cào tiếp.")
        self.refresh_btn.setEnabled(True)
        self.run_btn.setEnabled(True)

    # --- CÁC HÀM XỬ LÝ TEXT ---
    def wait_for_page(self, default_duration=1.5):
        if self.fast_scrape_var.get():
            time.sleep(0.3)
        else:
            time.sleep(default_duration)

    def auto_filter_pasted_text(self, raw_text):
        lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
        start_idx = 0
        
        # 1. Tìm mốc bắt đầu (Cắt header)
        for i in range(min(50, len(lines))):
            if "Tải Ebook" in lines[i]:
                start_idx = i + 1
                break
            elif "Chương tiếp" in lines[i]:
                start_idx = i + 1
                
        if start_idx == 0:
            for i in range(min(30, len(lines))):
                if lines[i].startswith("Chương "):
                    start_idx = i + 1
                    
        # 2. Tìm mốc kết thúc (Cắt footer)
        end_idx = len(lines)
        for i in range(start_idx, len(lines)):
            lower_line = lines[i].lower()
            if "bạn có thể dùng phím mũi tên" in lower_line or \
               "báo lỗi bình luận" in lower_line or \
               "truyện hot mới" in lower_line or \
               "cài đặt giao diện" in lower_line or \
               "chương trước" in lower_line or \
               "chương tiếp" in lower_line:
                end_idx = i
                break
                
        if start_idx < end_idx:
            return lines[start_idx:end_idx]
        return lines

    def clean_chapter_header(self, lines, chapter_title):
        cleaned_lines = []
        content_started = False
        for i, line in enumerate(lines):
            if not content_started and i < 8:
                line_lower = line.lower()
                if '[convert]' in line_lower: continue
                if re.match(r'^(chương|chapter)\s*\d+', line_lower): continue
                if line_lower in chapter_title.lower() or chapter_title.lower() in line_lower: continue
                content_started = True
                cleaned_lines.append(line)
            else:
                cleaned_lines.append(line)
        return cleaned_lines

    def kiem_tra_noi_dung(self, raw_lines, cleaned_lines):
        if not cleaned_lines: return False, "Cảnh báo: Bị xóa trắng hoàn toàn!"
        if len(raw_lines) - len(cleaned_lines) > 10: return False, "Cảnh báo: Cắt quá nhiều dòng."
        for i in range(1, len(cleaned_lines) + 1):
            if cleaned_lines[-i] != raw_lines[-i]:
                return False, f"Cảnh báo: Sai lệch '{cleaned_lines[-i][:30]}...' -> CÓ SÓT CHỮ!"
        return True, "Hoàn hảo 100% nguyên vẹn nội dung."

    def is_garbage_text(self, text):
        if len(text) < 100: return False 
        common_words = [
            ' không ', ' người ', ' của ', ' được ', ' một ', ' trong ', ' có ', ' thì ', ' là ', ' nhưng ', ' với ', ' đã ', ' này ',
            ' the ', ' and ', ' to ', ' of ', ' a ', ' in ', ' is ', ' you ', ' that ', ' it ', ' for ', ' on ', ' he ', ' she '
        ]
        text_lower = " " + text.lower().replace('\n', ' ') + " "
        found_count = sum(1 for word in common_words if word in text_lower)
        if len(text) > 300 and found_count < 2:
            return True
        return False

    def is_correct_chapter(self, current_chap, title_text, page_title):
        pattern = r'(?<!\d)' + str(current_chap) + r'(?!\d)'
        
        # Bỏ qua cảnh báo nếu là chương ngoại truyện (番外 / fanwai)
        if "番外" in title_text or "ngoại truyện" in title_text.lower():
            return True
            
        if re.search(pattern, title_text) or re.search(pattern, page_title):
            return True
        return False

    def simulate_human_reading(self, driver):
        if not self.sim_scroll_var.get() or self.fast_scrape_var.get():
            return
        scroll_time = random.uniform(5.0, 20.0)
        self.log(f"📖 Đang đọc từ từ... (Cuộn trang ngẫu nhiên trong {scroll_time:.1f} giây)")
        steps = int(scroll_time * 2) 
        if steps == 0: steps = 1
        sleep_time = scroll_time / steps
        try:
            for i in range(1, steps + 1):
                self.pause_event.wait()
                if getattr(self, "is_stopped", False): break
                fraction = i / steps
                driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight * {fraction});")
                time.sleep(sleep_time)
        except Exception: pass



    def show_manual_input_dialog(self, current_chap):
        result = {"action": "retry", "content": ""}
        dialog_event = threading.Event()
        
        def create_dialog():
            dlg = QDialog(self)
            dlg.setWindowTitle("CẢNH BÁO: Bắt nhập mã / Lỗi lấy chữ!")
            dlg.resize(750, 500)
            dlg.setModal(False)
            
            layout = QVBoxLayout(dlg)
            layout.addWidget(QLabel(f"Chương {current_chap} bị bắt nhập mã hoặc khuyết chữ!"))
            layout.addWidget(QLabel("Cách 1: Tự giải mã trên trình duyệt web, rồi bấm 'Đã giải mã, Thử lại'.\\nCách 2: Copy nội dung từ web khác dán vào đây rồi bấm 'Dán & Lưu'."))
            
            text_area = QTextEdit()
            layout.addWidget(text_area)
            
            btn_layout = QHBoxLayout()
            
            def set_res(action):
                if action in ["save", "save_and_end"]:
                    user_text = text_area.toPlainText().strip()
                    if user_text:
                        result["action"] = action
                        result["content"] = user_text
                        dlg.accept()
                        dialog_event.set()
                    else:
                        QMessageBox.warning(dlg, "Trống", "Vui lòng dán nội dung trước khi lưu!")
                else:
                    result["action"] = action
                    dlg.reject()
                    dialog_event.set()
                    
            btn_save = QPushButton("Dán & Lưu")
            btn_save.clicked.connect(lambda: set_res("save"))
            btn_save.setObjectName("accent")
            btn_layout.addWidget(btn_save)
            
            btn_save_end = QPushButton("Dán & End")
            btn_save_end.clicked.connect(lambda: set_res("save_and_end"))
            btn_save_end.setObjectName("accent")
            btn_layout.addWidget(btn_save_end)
            
            btn_retry = QPushButton("Đã giải mã, Thử lại")
            btn_retry.clicked.connect(lambda: set_res("retry"))
            btn_layout.addWidget(btn_retry)
            
            btn_skip = QPushButton("Bỏ qua (Cào tiếp)")
            btn_skip.clicked.connect(lambda: set_res("skip"))
            btn_layout.addWidget(btn_skip)
            
            btn_stop = QPushButton("Dừng cào (Hết)")
            btn_stop.clicked.connect(lambda: set_res("stop"))
            btn_layout.addWidget(btn_stop)
            
            layout.addLayout(btn_layout)
            dlg.finished.connect(lambda: dialog_event.set())
            dlg.show()
            dlg.raise_()

        self.safe_emit_run_on_main(create_dialog)
        dialog_event.wait()
        return result

    # --- KHỞI CHẠY LUỒNG CÀO ---
    def start_scraping_thread(self):
        url = self.url_entry.text().strip()
        start_chap = self.start_chap_entry.text().strip()
        end_chap = self.end_chap_entry.text().strip()
        
        root_dir = self.root_dir.get().strip()
        novel_name = self.novel_name_var.get().strip()
        novel_status = self.novel_status_var.get().strip()
        
        out_format = self.format_var.get()
        self.current_browser = self.browser_var.get()

        if not root_dir or not os.path.exists(root_dir):
            QMessageBox.critical(self, "Lỗi", "Vui lòng chọn Thư mục tổng (Root) hợp lệ!")
            return
            
        if not novel_name:
            QMessageBox.critical(self, "Lỗi", "Vui lòng nhập Tên truyện!")
            return
            
        if not url or not start_chap:
            QMessageBox.critical(self, "Lỗi", "Vui lòng nhập Link và Chương bắt đầu!")
            return
            
        safe_name = re.sub(r'[\\\\/*?:"<>|]', "", novel_name)
        directory = os.path.join(root_dir, f"{novel_status} - {safe_name}")
        
        # --- KIỂM TRA THƯ MỤC TƯƠNG TỰ ---
        similar_folders = []
        try:
            for d in os.listdir(root_dir):
                d_path = os.path.join(root_dir, d)
                if os.path.isdir(d_path):
                    # Nếu tên truyện trùng khớp hoàn toàn với tên thư mục (bỏ qua trạng thái và không phân biệt hoa thường)
                    match = re.match(r'^(?:Hoàn Thành|Đang Ra|Tạm Ngưng|Chưa Rõ) - (.*)$', d)
                    existing_name = match.group(1).strip() if match else d.strip()
                    if safe_name.lower() == existing_name.lower():
                        # Kiểm tra xem có file nào bên trong không
                        files = [f for f in os.listdir(d_path) if os.path.isfile(os.path.join(d_path, f))]
                        if len(files) > 0:
                            similar_folders.append(f"• {d} (chứa {len(files)} file)")
        except Exception:
            pass
            
        if similar_folders:
            msg = "Phát hiện thư mục có tên truyện tương tự/trùng lặp đã tồn tại và ĐANG CÓ FILE:\n\n"
            msg += "\n".join(similar_folders)
            msg += f"\n\nThư mục đích bạn đang muốn lưu vào là:\n'{novel_status} - {safe_name}'\n\nBạn có chắc chắn muốn tiếp tục không?"
            
            reply = QMessageBox.question(self, "Cảnh báo thư mục", msg, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.No:
                self.run_btn.setEnabled(True)
                return
                
        os.makedirs(directory, exist_ok=True)
        self.save_dir.set(directory)
            
        try:
            start_chap = int(start_chap)
            if end_chap:
                end_chap = int(end_chap)
            else:
                end_chap = 999999  # Chạy đến hết
        except ValueError:
            QMessageBox.critical(self, "Lỗi", "Số chương phải là số nguyên!")
            return



        # TỰ ĐỘNG NHẬN DIỆN WEB
        website = ""
        url_lower = url.lower()
        if "sitruyencv" in url_lower: website = "sitruyencv.com"
        elif "truyendich" in url_lower: website = "truyendich.ai"
        elif "hako" in url_lower or "docln" in url_lower: website = "ln.hako.vn"
        elif "fenrirrealm" in url_lower: website = "fenrirrealm.com"
        elif "novel543" in url_lower: website = "novel543.com"
        elif "metruyenchuvn" in url_lower: website = "metruyenchuvn.com"
        elif "vivutruyen" in url_lower: website = "vivutruyen.net"
        elif "sangtacviet" in url_lower: website = "sangtacviet.com"
        else:
            website = "custom"
            
        if website == "custom":
            self.run_btn.setEnabled(False)
            self.log("🔍 Đang phân tích website lạ (Smart Scan)... Vui lòng chờ!")
            threading.Thread(target=self.smart_scan_thread, args=(url, start_chap, end_chap, directory, out_format), daemon=True).start()
            return
            
        self.launch_scrape_logic(website, url, start_chap, end_chap, directory, out_format)

    def launch_scrape_logic(self, website, url, start_chap, end_chap, directory, out_format):
        overwrite_mode = False
        self.target_end_chap = end_chap
        
        self.fast_forward_mode = False
        self.resume_chap = start_chap
        
        # --- TÌM CHƯƠNG LỚN NHẤT ĐÃ LƯU ---
        max_existing_chap = 0
        if __import__('os').path.exists(directory):
            if "Cũ" in out_format:
                for fname in __import__('os').listdir(directory):
                    if fname.endswith(".txt") and fname.startswith("ch"):
                        import re
                        match = re.search(r'ch\d+-ch(\d+)\.txt', fname)
                        if match:
                            y = int(match.group(1))
                            if y > max_existing_chap:
                                max_existing_chap = y
            else:
                merged_file = __import__('os').path.join(directory, "Truyen_Gop.txt")
                if __import__('os').path.exists(merged_file):
                    try:
                        with open(merged_file, 'r', encoding='utf-8', errors='ignore') as mf:
                            m_content = mf.read()
                            import re
                            matches = re.findall(r'#ch:\s*Chương\s*(\d+)', m_content, re.IGNORECASE)
                            if not matches:
                                matches = re.findall(r'Chương\s*(\d+)', m_content, re.IGNORECASE)
                            if matches:
                                max_existing_chap = max([int(m) for m in matches])
                    except: pass
                    
        if max_existing_chap > start_chap:
            dlg = QDialog(self)
            dlg.setWindowTitle("Phát hiện dữ liệu cũ")
            dlg.resize(550, 200)
            layout = QVBoxLayout(dlg)
            layout.addWidget(QLabel(f"Thư mục đã có dữ liệu đến Chương {max_existing_chap}."))
            layout.addWidget(QLabel(f"Bạn đang yêu cầu bắt đầu cào từ Chương {start_chap}."))
            
            choice_var = [""]
            def on_clear_all():
                choice_var[0] = "clear_all"
                dlg.accept()
            def on_overwrite():
                choice_var[0] = "overwrite"
                dlg.accept()
            def on_resume():
                choice_var[0] = "resume"
                dlg.accept()
                
            btn_layout = QVBoxLayout()
            
            btn_clear = QPushButton("Xóa trắng TOÀN BỘ thư mục & Cào lại từ đầu")
            btn_clear.clicked.connect(on_clear_all)
            btn_layout.addWidget(btn_clear)
            
            if end_chap != 999999:
                btn_ow = QPushButton(f"Chỉ cào đè khoảng đã chọn ({start_chap} - {end_chap})")
            else:
                btn_ow = QPushButton("Chỉ cào đè các file chương bị trùng")
                
            btn_ow.clicked.connect(on_overwrite)
            btn_layout.addWidget(btn_ow)
            
            btn_res = QPushButton(f"Lướt nhanh (Nối tiếp từ Chương {max_existing_chap + 1})")
            btn_res.setObjectName("accent")
            btn_res.clicked.connect(on_resume)
            btn_layout.addWidget(btn_res)
            
            layout.addLayout(btn_layout)
            dlg.exec()
            
            ans = choice_var[0]
            if ans == "clear_all":
                import glob
                for f in glob.glob(__import__('os').path.join(directory, "*.txt")):
                    try:
                        __import__('os').remove(f)
                    except Exception:
                        pass
                overwrite_mode = True
            elif ans == "overwrite":
                overwrite_mode = True
            elif ans == "resume":
                overwrite_mode = False
                self.fast_forward_mode = True
                self.resume_chap = max_existing_chap + 1
            else:
                self.run_btn.setEnabled(True)
                return
        else:
            # Fallback normal check
            if "Cũ" in out_format:
                files_to_touch = set()
                if end_chap == 999999:
                    g_s = ((start_chap - 1) // 10) * 10 + 1
                    g_e = g_s + 9
                    files_to_touch.add(f"ch{g_s}-ch{g_e}.txt")
                else:
                    for c in range(start_chap, end_chap + 1):
                        g_s = ((c - 1) // 10) * 10 + 1
                        g_e = g_s + 9
                        if g_e > end_chap:
                            g_e = end_chap
                        files_to_touch.add(f"ch{g_s}-ch{g_e}.txt")
                existing_files = [f for f in files_to_touch if __import__('os').path.exists(__import__('os').path.join(directory, f))]
                if existing_files:
                    ans = (QMessageBox.question(self, "Phát hiện File Cũ", f"Có {len(existing_files)} file txt đã tồn tại. Xóa trắng ghi lại (Yes) hay Ghi nối tiếp (No)?") == QMessageBox.StandardButton.Yes)
                    overwrite_mode = ans
            else:
                merged_file = __import__('os').path.join(directory, "Truyen_Gop.txt")
                if __import__('os').path.exists(merged_file):
                    ans = (QMessageBox.question(self, "Phát hiện File Cũ", f"File 'Truyen_Gop.txt' đã tồn tại. Xóa trắng ghi lại (Yes) hay Ghi nối tiếp (No)?") == QMessageBox.StandardButton.Yes)
                    overwrite_mode = ans

        self.run_btn.setEnabled(False)
        self.refresh_btn.setEnabled(False) # Khóa nút làm mới khi đang cào
        self.pause_btn.setEnabled(True)
        self.is_stopped = False
        if hasattr(self, 'stop_btn'): self.stop_btn.setEnabled(True)
        self.log_area.delete(None, None)
        
        
        self.warn_area.delete(None, None)
        
        
        self.live_area.delete(None, None)
        
        self.is_paused = False
        self.pause_event.set()
        self.pause_btn.setText("⏸ TẠM DỪNG")
        
        threading.Thread(target=self.scrape_logic, args=(website, url, start_chap, end_chap, directory, overwrite_mode, out_format), daemon=True).start()

    def smart_scan_thread(self, url, start_chap, end_chap, directory, out_format):
        driver = self.get_or_create_driver(is_initial=True)
        if not driver:
            self.safe_emit_run_on_main(lambda: self.log("❌ Không thể khởi tạo trình duyệt để quét."))
            self.safe_emit_run_on_main(lambda: self.run_btn.setEnabled(True))
            return

        try:
            driver.get(url)
            self.wait_for_page(3.0)
            html = driver.page_source
            soup = BeautifulSoup(html, 'html.parser')

            # --- DỰ ĐOÁN SELECTORS ---
            title_selector = ""
            h_tags = soup.find_all(['h1', 'h2'])
            for h in h_tags:
                if str(start_chap) in h.text or "chương" in h.text.lower() or "chapter" in h.text.lower():
                    cls = h.get('class')
                    if cls:
                        title_selector = h.name + "." + ".".join(cls)
                        break
            if not title_selector: title_selector = "h1" 

            content_selector = ""
            max_p = -1
            best_div = None
            for div in soup.find_all('div'):
                p_count = len(div.find_all('p'))
                if p_count > max_p and p_count > 3:
                    max_p = p_count
                    best_div = div
            if not best_div:
                for div in soup.find_all('div'):
                    text_len = len(div.get_text(strip=True))
                    if text_len > 1000:
                        best_div = div
                        break
            
            if best_div:
                id_attr = best_div.get('id')
                if id_attr: content_selector = f"div#{id_attr}"
                else:
                    cls = best_div.get('class')
                    if cls: content_selector = "div." + ".".join(cls)
            if not content_selector: content_selector = "div.chapter-content"

            next_selector = ""
            for a in soup.find_all('a'):
                a_text = a.text.lower()
                if "chương sau" in a_text or "next" in a_text or "tiếp" in a_text or "sau" in a_text:
                    id_attr = a.get('id')
                    cls = a.get('class')
                    if id_attr: next_selector = f"a#{id_attr}"
                    elif cls: next_selector = "a." + ".".join(cls)
                    break
            if not next_selector: next_selector = "a#next_chap"

            preview_text = "Chưa quét được nội dung..."
            if best_div:
                preview_text = best_div.get_text(separator="\\n", strip=True)[:400] + "..."

            self.safe_emit_run_on_main(lambda: self.show_config_dialog(url, start_chap, end_chap, directory, out_format, title_selector, content_selector, next_selector, preview_text))
            
        except Exception as e:
            self.safe_emit_run_on_main(lambda: self.log(f"❌ Lỗi khi phân tích web: {e}"))
            self.safe_emit_run_on_main(lambda: self.run_btn.setEnabled(True))

    def show_config_dialog(self, url, start_chap, end_chap, directory, out_format, title_sel, content_sel, next_sel, preview_text):
        dialog = QDialog(self)
        dialog.setWindowTitle("Xác Nhận Cấu Hình Cào Web Lạ")
        dialog.resize(650, 550)
        
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Hệ thống đã phân tích và dự đoán các thành phần của web."))
        
        grid = QGridLayout()
        grid.addWidget(QLabel("Selector Tiêu Đề:"), 0, 0)
        title_entry = QLineEdit(title_sel)
        grid.addWidget(title_entry, 0, 1)
        
        grid.addWidget(QLabel("Selector Nội Dung:"), 1, 0)
        content_entry = QLineEdit(content_sel)
        grid.addWidget(content_entry, 1, 1)
        
        grid.addWidget(QLabel("Selector Nút Next:"), 2, 0)
        next_entry = QLineEdit(next_sel)
        grid.addWidget(next_entry, 2, 1)
        layout.addLayout(grid)
        
        layout.addWidget(QLabel("Xem trước nội dung (Preview):"))
        preview_area = QTextEdit()
        preview_area.setPlainText(preview_text)
        preview_area.setReadOnly(True)
        layout.addWidget(preview_area)
        
        btn_layout = QHBoxLayout()
        def on_confirm():
            self.custom_selectors = {
                'title': title_entry.text().strip(),
                'content': content_entry.text().strip(),
                'next': next_entry.text().strip()
            }
            dialog.accept()
            self.launch_scrape_logic("custom", url, start_chap, end_chap, directory, out_format)
            
        def on_cancel():
            dialog.reject()
            self.run_btn.setEnabled(True)
            self.log("❌ Đã hủy cào web lạ.")
            
        btn_ok = QPushButton("XÁC NHẬN & CÀO")
        btn_ok.setObjectName("accent")
        btn_ok.clicked.connect(on_confirm)
        btn_layout.addWidget(btn_ok)
        
        btn_cancel = QPushButton("HỦY BỎ")
        btn_cancel.clicked.connect(on_cancel)
        btn_layout.addWidget(btn_cancel)
        
        layout.addLayout(btn_layout)
        dialog.exec()

    def write_output(self, directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap):
        self.last_chapter_content = content
        try:
            self.update_live_preview(title_text, content)
        except Exception:
            pass
        if "Mới" in out_format:
            filepath = os.path.join(directory, "Truyen_Gop.txt")
            mode_write = 'a'
            
            if "Truyen_Gop.txt" not in cleared_files:
                cleared_files.add("Truyen_Gop.txt")
                if overwrite_mode:
                    mode_write = 'w'
                    with open(filepath, mode_write, encoding='utf-8') as f:
                        f.write("#vol: Tập 1\n")
                    mode_write = 'a'
                elif not os.path.exists(filepath):
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write("#vol: Tập 1\n")
            
            chap_title = title_text if title_text else f"Chương {current_chap}"
            title_block = f"#ch: {chap_title}\n" if self.add_title_var.get() else ""
            
            with open(filepath, mode_write, encoding='utf-8') as file:
                file.write(f"{title_block}{content}\n\n")
            self.last_saved_chap = current_chap
            self.last_saved_filename = "Truyen_Gop.txt"
            return "Truyen_Gop.txt"
        else:
            group_start = ((current_chap - 1) // 10) * 10 + 1
            filename = f"ch{group_start}-ch{current_chap}.txt"
            filepath = os.path.join(directory, filename)
            
            mode_write = 'a'
            group_key = f"group_{group_start}"
            
            if group_key not in cleared_files:
                cleared_files.add(group_key)
                if overwrite_mode: 
                    mode_write = 'w'
                else:
                    import glob
                    search_pattern = os.path.join(directory, f"ch{group_start}-ch*.txt")
                    for e_file in glob.glob(search_pattern):
                        if os.path.basename(e_file) != filename:
                            try:
                                os.replace(e_file, filepath)
                                self.log(f"🔄 Khôi phục: Đổi tên {os.path.basename(e_file)} thành {filename} để cào nối tiếp.")
                            except Exception: pass
            else:
                # Đã ghi trong phiên này rồi, chỉ cần đổi tên file cũ thành file mới (ví dụ ch1-ch1.txt -> ch1-ch2.txt)
                import glob
                search_pattern = os.path.join(directory, f"ch{group_start}-ch*.txt")
                for e_file in glob.glob(search_pattern):
                    if os.path.basename(e_file) != filename:
                        try:
                            os.replace(e_file, filepath)
                        except Exception: pass

            title_block = f"{title_text}\n\n" if self.add_title_var.get() else ""
            
            with open(filepath, mode_write, encoding='utf-8') as file:
                file.write(f"{title_block}{content}\n\n--------------------------------------------------\n\n")
            self.last_saved_chap = current_chap
            self.last_saved_filename = filename
            return filename

    def scrape_logic(self, website, start_url, start_chap, end_chap, directory, overwrite_mode, out_format):
        driver = self.get_or_create_driver(is_initial=True)
        if not driver:
            self.safe_emit_run_on_main(lambda: self.run_btn.setEnabled(True))
            self.safe_emit_run_on_main(lambda: self.refresh_btn.setEnabled(True))
            self.safe_emit_run_on_main(lambda: self.pause_btn.setEnabled(False))
            return

        self.log(f"\n--- BẮT ĐẦU CÀO [{website}] TỪ CHƯƠNG {start_chap} ĐẾN {end_chap} ---")
        cleared_files = set()
        current_chap = start_chap
        current_url = start_url
        
        multipart_buffer = []
        multipart_title = ""

        net_mode = getattr(self, 'network_mode_var', MockVar("")).get()
        needs_pause = False
        pause_msg = ""
        
        if getattr(self, 'login_pause_var', None) and self.login_pause_var.get():
            needs_pause = True
            pause_msg = "🔒 Đã vào web. Tạm dừng để bạn Đăng Nhập. Vui lòng thao tác trên trình duyệt, sau đó bấm '▶ TIẾP TỤC'."
        elif "Cài Sẵn" in net_mode:
            needs_pause = True
            pause_msg = "🔌 Bạn dùng VPN Cài Sẵn (.crx). Đã mở trình duyệt, hãy kết nối VPN trên Extension, sau đó bấm '▶ TIẾP TỤC'."

        if needs_pause:
            self.log(pause_msg)
            for _attempt in range(3):
                try:
                    driver.get(start_url)
                    break
                except WebDriverException as e:
                    err_str = str(e)
                    # Nếu có bất kỳ lỗi mạng nào (kể cả ERR_CONNECTION_RESET do bị chặn) → thử tắt proxy và kết nối trực tiếp
                    if "ERR_" in err_str:
                        self.log(f"⚠️ Lỗi kết nối (Bị chặn/Proxy hỏng): {err_str.split(chr(10))[0]}")
                        if "Proton VPN" in net_mode or "Proxy" in net_mode:
                            self.log("🔒 Đang dùng VPN/Proxy, giữ nguyên kết nối (không tự động về mạng trực tiếp).")
                        else:
                            self.log("🔄 Đang thử tải lại trang...")
                            try:
                                time.sleep(1)
                                driver.get(start_url)
                                break
                            except Exception:
                                pass
                    
                    self.log(f"⚠️ Không thể kết nối đến {start_url} (lần {_attempt+1}/3). Lỗi: {err_str.split(chr(10))[0]}. Thử lại sau 5 giây...")
                    time.sleep(5)
                    if _attempt == 2:
                        self.log(f"❌ Không thể kết nối sau 3 lần thử. Kiểm tra lại URL hoặc kết nối mạng.")
                        self.safe_emit_run_on_main(lambda: self.run_btn.setEnabled(True))
                        self.safe_emit_run_on_main(lambda: self.refresh_btn.setEnabled(True))
                        self.safe_emit_run_on_main(lambda: self.pause_btn.setEnabled(False))
                        return
            # Trực tiếp pause tại đây để đảm bảo thread cào DỪNG NGAY
            # thay vì gửi signal bất đồng bộ (có race condition)
            self.is_paused = True
            self.pause_event.clear()
            self.safe_emit_run_on_main(lambda: (
                self.pause_btn.setText("▶ TIẾP TỤC"),
                self.refresh_btn.setEnabled(True),
                self.log("⏸️ ĐÃ TẠM DỪNG. Hãy thao tác trên trình duyệt, sau đó bấm '▶ TIẾP TỤC'.")
            ))

        while current_chap <= end_chap:
            if getattr(self, 'is_stopped', False): break
            self.pause_event.wait()
            if getattr(self, "is_stopped", False): break
            if getattr(self, 'is_stopped', False): break
            success = False
            retry_count = 0
            max_retries = 4
            skip_increment = False

            # --------------------------------------------------============
            # NHÁNH 1: SITRUYENCV.COM
            # --------------------------------------------------============
            if website == "sitruyencv.com":
                while retry_count < max_retries and not success:
                    try:
                        self.pause_event.wait()
                        if getattr(self, "is_stopped", False): break
                        driver.get(current_url)
                        self.wait_for_page(1.5)
                        try:
                            if self.scroll_down_var.get():
                                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                                self.wait_for_page(0.5)
                        except: pass

                        html = driver.page_source
                        soup = BeautifulSoup(html, 'html.parser')
                        html_lower = html.lower()

                        if "giới hạn đọc chương" in html_lower or "vượt quá giới hạn đọc" in html_lower:
                            self.log("🛑 Bị chặn: GIỚI HẠN ĐỌC CHƯƠNG. Tool đang tự động Tạm Dừng...")
                            self.safe_emit_run_on_main(self.toggle_pause)
                            self.safe_emit_run_on_main(lambda: QMessageBox.warning(self, 
                                "Phát Hiện Giới Hạn", 
                                "Bạn đã vượt quá giới hạn đọc chương của Sitruyencv!\n\n"
                                "1. Vui lòng bật phần mềm VPN lên và đổi sang IP khác.\n"
                                "2. Sau khi đổi IP xong, bấm nút '▶ TIẾP TỤC' trên phần mềm để chạy tiếp."
                            ))
                            current_url = driver.current_url
                            continue 
                            
                        if "chương vip" in html_lower and "đăng nhập" in html_lower:
                            self.log(f"🛑 Phát hiện CHƯƠNG VIP (Chương {current_chap}). Tool đang tự động Tạm Dừng...")
                            self.safe_emit_run_on_main(self.toggle_pause)
                            self.safe_emit_run_on_main(lambda: QMessageBox.warning(self, 
                                "Yêu Cầu Đăng Nhập", 
                                f"Phát hiện Chương {current_chap} là CHƯƠNG VIP của Sitruyencv!\n\n"
                                "1. Vui lòng thao tác trên cửa sổ trình duyệt đang mở để Đăng Nhập hoặc Mua chương.\n"
                                "2. Sau khi xử lý xong, bấm nút '▶ TIẾP TỤC' trên phần mềm để tool cào lại chương này."
                            ))
                            current_url = driver.current_url
                            continue 

                        title_tag = soup.find('h2') or soup.find('h1')
                        title_text = title_tag.text.strip() if title_tag else f"Chương {current_chap}"
                        page_title = soup.title.text if soup.title else ""
                        
                        if not self.is_correct_chapter(current_chap, title_text, page_title):
                            self.log(f"⚠️ [Sitruyencv] Đang tải sai chương (Không có số {current_chap}). Thử lại...")
                            time.sleep(2)
                            retry_count += 1
                            continue

                        for tag in soup(['script', 'style', 'noscript', 'nav', 'footer', 'header', 'button', 'svg', 'ul', 'li', 'form', 'img', 'aside']): tag.decompose()
                        for div in soup.find_all(['div', 'section']):
                            attrs = " ".join(div.get('class', [])) + " " + str(div.get('id', ''))
                            if 'comment' in attrs.lower() or 'binh-luan' in attrs.lower(): div.decompose()
                        
                        candidates = soup.find_all(['div', 'article'])
                        max_score, best_block = -1, None
                        for block in candidates:
                            text_length = len(block.get_text(strip=True))
                            child_divs = len(block.find_all('div'))
                            if child_divs < 10 and text_length > 200:
                                score = text_length - (child_divs * 50)
                                if score > max_score:
                                    max_score, best_block = score, block

                        if best_block:
                            for br in best_block.find_all('br'): br.replace_with('\n')
                            for p in best_block.find_all('p'):
                                p.insert_before('\n\n')
                                p.insert_after('\n\n')
                                p.unwrap()
                            raw_text = best_block.get_text(separator="\n", strip=True)
                        else:
                            body = soup.find('body')
                            raw_text = body.get_text(separator="\n", strip=True) if body else soup.get_text(separator="\n", strip=True)

                        lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
                        valid_raw_lines = [l for l in lines if not ('bản tiểu chương còn chưa xong' in l.lower() or 'đọc tiếp phía sau đặc sắc' in l.lower() or 'bình luận (' in l.lower() or 'để bình luận' in l.lower() or 'chưa có bình luận nào' in l.lower())]
                        
                        cleaned_lines = self.clean_chapter_header(valid_raw_lines, title_text)
                        is_valid, check_msg = self.kiem_tra_noi_dung(valid_raw_lines, cleaned_lines)
                        
                        content = "\n\n".join(cleaned_lines)
                        
                        if not getattr(self, "fast_forward_mode", False) and (len(content) < 100 or "NHẬP MÃ ĐỂ ĐỌC" in raw_text.upper() or "HƯỚNG DẪN CÁCH LẤY MÃ" in raw_text.upper()):
                            self.log(f"🛑 Cảnh báo: Lỗi lấy chữ ở Chương {current_chap}. Hiển thị bảng dán thủ công...")
                            user_choice = self.show_manual_input_dialog(current_chap)
                            
                            if user_choice["action"] == "retry":
                                self.skip_reload = True
                                continue
                            elif user_choice["action"] == "skip":
                                self.warn_log(f"⚠️ Đã bỏ qua chương {current_chap} theo yêu cầu.")
                                self.write_output(directory, current_chap, f"Chương {current_chap}", f"(Chương {current_chap}\n\n [Nội dung chương này bị khuyết] )", overwrite_mode, out_format, cleared_files, start_chap)
                                success = True
                                break
                            elif user_choice["action"] == "save" or user_choice["action"] == "save_and_end":
                                raw_text = user_choice["content"]
                                lines = self.auto_filter_pasted_text(raw_text)
                                title_text = f"Chương {current_chap}"
                                cleaned_lines = self.clean_chapter_header(lines, title_text)
                                content = "\n\n".join(cleaned_lines)
                                self.log(f"👉 Đã dùng nội dung bạn dán cho Chương {current_chap}.")
                                if user_choice["action"] == "save_and_end":
                                    saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                                    self.log(f"   ✔️ Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                                    self.log("🛑 Đã dừng cào (người dùng chọn Dán & End).")
                                    self.is_stopped = True
                                    break
                            elif user_choice["action"] == "stop":
                                self.log("🛑 Đã dừng cào (người dùng xác nhận hết truyện).")
                                self.is_stopped = True
                                break 

                        saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                        
                        icon = "✔️" if is_valid else "❌"
                        self.log(f"   {icon} Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                        success = True
                        
                    except (WebDriverException, InvalidSessionIdException, urllib3.exceptions.MaxRetryError, urllib3.exceptions.NewConnectionError, ConnectionRefusedError, ConnectionError, OSError):
                        self.log("⚠️ Mất kết nối trình duyệt. Đang khôi phục lại...")
                        try: driver.quit()
                        except: pass
                        self.driver = None
                        driver = self.get_or_create_driver()
                        retry_count += 1

                if not success:
                    self.log(f"❌ Lỗi: Không thể cào chương {current_chap}. Dừng cào để KHÔNG BỎ QUA chương nào!")
                    break
                if current_chap < end_chap:
                    try:
                        next_btn = driver.find_element(By.XPATH, "//a[contains(., 'Chương sau')] | //button[contains(., 'Chương sau')]")
                        next_url = next_btn.get_attribute('href')
                        if next_url: 
                            current_url = next_url
                        else:
                            driver.execute_script("arguments[0].click();", next_btn)
                            time.sleep(1)
                            current_url = driver.current_url
                    except Exception:
                        self.log("⚠️ Không tìm thấy nút 'Chương sau'. Cố tự tạo URL...")
                        current_url = re.sub(r'(chương-|chuong-)\d+', rf'\g<1>{current_chap+1}', driver.current_url, flags=re.IGNORECASE)

            # --------------------------------------------------============
            # NHÁNH 2: TRUYENDICH.AI 
            # --------------------------------------------------============
            elif website == "truyendich.ai":
                if re.search(r'(chương-|chuong-)\d+', current_url, re.IGNORECASE):
                    current_url = re.sub(r'(chương-|chuong-)\d+', rf'\g<1>{current_chap}', current_url, flags=re.IGNORECASE)

                while retry_count < max_retries and not success:
                    try:
                        self.pause_event.wait()
                        if getattr(self, "is_stopped", False): break
                        driver.get(current_url)
                        self.simulate_human_reading(driver)
                        html = driver.page_source
                    except (WebDriverException, InvalidSessionIdException, urllib3.exceptions.MaxRetryError, urllib3.exceptions.NewConnectionError, ConnectionRefusedError, ConnectionError, OSError):
                        self.log("⚠️ Mất kết nối trình duyệt. Đang tự động khôi phục...")
                        try: driver.quit()
                        except: pass
                        self.driver = None
                        driver = self.get_or_create_driver()
                        retry_count += 1
                        continue
                    
                    soup = BeautifulSoup(html, 'html.parser')
                    html_lower = html.lower()

                    if "giới hạn đọc chương" in html_lower or "vượt quá giới hạn đọc" in html_lower:
                        self.log("🛑 Bị chặn: GIỚI HẠN ĐỌC CHƯƠNG. Tool đang tự động Tạm Dừng...")
                        self.safe_emit_run_on_main(self.toggle_pause)
                        self.safe_emit_run_on_main(lambda: QMessageBox.warning(self, 
                            "Phát Hiện Giới Hạn", 
                            "Bạn đã vượt quá giới hạn đọc chương của Truyendich.ai!\n\n"
                            "1. Vui lòng bật phần mềm VPN lên và đổi sang IP khác.\n"
                            "2. Bấm '▶ TIẾP TỤC' để chạy tiếp."
                        ))
                        current_url = driver.current_url
                        continue

                    if "tĩnh tâm trận" in html_lower or "tốc độ phi hành hơi nhanh" in html_lower:
                        self.log("🛑 Bị phạt 'Tĩnh Tâm Trận'. Chấp nhận ngồi thiền 2 phút rưỡi (150s)...")
                        # Anti-bot sleep always executes regardless of fast scrape
                        for _ in range(150):
                            time.sleep(1)
                            self.pause_event.wait()
                            if getattr(self, "is_stopped", False): break
                        driver.refresh()
                        continue

                    if any(keyword in html_lower for keyword in ["xác thực bảo mật", "sát ma trận", "giam giữ", "xác thực thất bại", "không thể xác thực"]):
                        self.log("🛡️ Phát hiện màn hình chặn/xác thực. Đang chờ 15s...")
                        for _ in range(15):
                            time.sleep(1)
                            self.pause_event.wait()
                            if getattr(self, "is_stopped", False): break
                        driver.refresh()
                        retry_count += 1
                        continue

                    title_tag = soup.find('h1', itemprop='name') or soup.find('h1')
                    title_text = title_tag.text.strip() if title_tag else ""
                    page_title = soup.title.text if soup.title else ""
                    
                    best_block = soup.find('section', class_=re.compile('prose-novel'))
                    if not best_block: best_block = soup.find('div', id='original-content-tab')
                    if best_block:
                        for tag in best_block(['script', 'style']): tag.decompose()

                    if not self.is_correct_chapter(current_chap, title_text, page_title):
                        retry_count += 1
                        self.log(f"⚠️ [Cảnh báo] Tải sai chương (Không có số {current_chap}). Tải lại trang (Lần {retry_count}/{max_retries})...")
                        time.sleep(3)
                        driver.refresh()
                        continue

                    if best_block:
                        for br in best_block.find_all('br'): br.replace_with('\n')
                        for p in best_block.find_all('p'):
                            p.insert_before('\n\n')
                            p.insert_after('\n\n')
                            p.unwrap()
                        raw_text = best_block.get_text(separator="\n", strip=True)
                    else:
                        body = soup.find('body')
                        raw_text = body.get_text(separator="\n", strip=True) if body else soup.get_text(separator="\n", strip=True)

                    if self.is_garbage_text(raw_text):
                        retry_count += 1
                        self.log(f"👽 [Báo động] Nội dung bị làm giả thành ký tự rác/Ai Cập! Tải lại trang (Lần {retry_count}/{max_retries})...")
                        time.sleep(5)
                        driver.refresh()
                        continue

                    lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
                    valid_raw_lines = [l for l in lines if not ('bản tiểu chương còn chưa xong' in l.lower() or 'đọc tiếp phía sau đặc sắc' in l.lower() or 'bình luận (' in l.lower() or 'để bình luận' in l.lower() or 'chưa có bình luận nào' in l.lower() or l.lower() in ['<content>', '</content>'])]
                    
                    cleaned_lines = self.clean_chapter_header(valid_raw_lines, title_text)
                    is_valid, check_msg = self.kiem_tra_noi_dung(valid_raw_lines, cleaned_lines)
                    
                    content = "\n\n".join(cleaned_lines)
                    
                    if len(content) < 50:
                        self.log(f"🛑 Cảnh báo: Lỗi lấy chữ ở Chương {current_chap}. Hiển thị bảng dán thủ công...")
                        user_choice = self.show_manual_input_dialog(current_chap)
                        
                        if user_choice["action"] == "retry":
                            self.skip_reload = True
                            continue
                        elif user_choice["action"] == "skip":
                            self.warn_log(f"⚠️ Đã bỏ qua chương {current_chap} theo yêu cầu.")
                            self.write_output(directory, current_chap, f"Chương {current_chap}", f"(Chương {current_chap}\n\n [Nội dung chương này bị khuyết] )", overwrite_mode, out_format, cleared_files, start_chap)
                            success = True
                            break
                        elif user_choice["action"] == "save" or user_choice["action"] == "save_and_end":
                            raw_text = user_choice["content"]
                            lines = self.auto_filter_pasted_text(raw_text)
                            title_text = f"Chương {current_chap}"
                            cleaned_lines = self.clean_chapter_header(lines, title_text)
                            content = "\n\n".join(cleaned_lines)
                            self.log(f"👉 Đã dùng nội dung bạn dán cho Chương {current_chap}.")
                            if user_choice["action"] == "save_and_end":
                                saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                                self.log(f"   ✔️ Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                                self.log("🛑 Đã dừng cào (người dùng chọn Dán & End).")
                                self.is_stopped = True
                                break
                        elif user_choice["action"] == "stop":
                            self.log("🛑 Đã dừng cào (người dùng xác nhận hết truyện).")
                            self.is_stopped = True
                            break

                    saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                    
                    icon = "✔️" if is_valid else "❌"
                    self.log(f"   {icon} Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                    success = True

                if not success:
                    self.log(f"❌ Lỗi: Không thể cào chương {current_chap}. Dừng cào để KHÔNG BỎ QUA chương nào!")
                    break

            # --------------------------------------------------============
            # NHÁNH 3: LN.HAKO.VN
            # --------------------------------------------------============
            elif website == "ln.hako.vn":
                while retry_count < max_retries and not success:
                    try:
                        self.pause_event.wait()
                        if getattr(self, "is_stopped", False): break
                        driver.get(current_url)
                        self.wait_for_page(3.0) 
                        try:
                            if self.scroll_down_var.get():
                                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                                self.wait_for_page(0.5)
                        except: pass

                        html = driver.page_source
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        page_title = soup.title.text.lower() if soup.title else ""
                        
                        if "just a moment" in page_title or "cloudflare" in page_title:
                            self.log("🛡️ Hako đang bị chặn bởi Cloudflare. Chờ 10s...")
                            time.sleep(10)
                            continue

                        best_block = soup.find('div', id='chapter-content')
                        
                        if not best_block:
                            self.log("⏳ Chưa thấy nội dung truyện, đang thử tải lại...")
                            time.sleep(3)
                            retry_count += 1
                            continue

                        title_tag = soup.find(lambda tag: tag.name in ['h2', 'h3', 'h4'] and 'title-item' in tag.get('class', []))
                        title_text = title_tag.text.strip() if title_tag else f"Chương {current_chap}"
                        
                        if not self.is_correct_chapter(current_chap, title_text, page_title):
                            self.log(f"⚠️ [Hako] Tiêu đề '{title_text}' không chứa số {current_chap}. Vẫn tiếp tục cào...")

                        for tag in best_block(['script', 'style']): tag.decompose()
                        for p in best_block.find_all('p', style=lambda value: value and 'display: none' in value): p.decompose()
                            
                        for br in best_block.find_all('br'): br.replace_with('\n')
                        for p in best_block.find_all('p'):
                            p.insert_before('\n\n')
                            p.insert_after('\n\n')
                            p.unwrap()
                        raw_text = best_block.get_text(separator="\n", strip=True)

                        lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
                        valid_raw_lines = lines 
                        
                        cleaned_lines = self.clean_chapter_header(valid_raw_lines, title_text)
                        is_valid, check_msg = self.kiem_tra_noi_dung(valid_raw_lines, cleaned_lines)
                        
                        content = "\n\n".join(cleaned_lines)
                        
                        if not getattr(self, "fast_forward_mode", False) and (len(content) < 100 or "NHẬP MÃ ĐỂ ĐỌC" in raw_text.upper() or "HƯỚNG DẪN CÁCH LẤY MÃ" in raw_text.upper()):
                            self.log(f"🛑 Cảnh báo: Lỗi lấy chữ ở Chương {current_chap}. Hiển thị bảng dán thủ công...")
                            user_choice = self.show_manual_input_dialog(current_chap)
                            
                            if user_choice["action"] == "retry":
                                self.skip_reload = True
                                continue
                            elif user_choice["action"] == "skip":
                                self.warn_log(f"⚠️ Đã bỏ qua chương {current_chap} theo yêu cầu.")
                                self.write_output(directory, current_chap, f"Chương {current_chap}", f"(Chương {current_chap}\n\n [Nội dung chương này bị khuyết] )", overwrite_mode, out_format, cleared_files, start_chap)
                                success = True
                                break
                            elif user_choice["action"] == "save" or user_choice["action"] == "save_and_end":
                                raw_text = user_choice["content"]
                                lines = self.auto_filter_pasted_text(raw_text)
                                title_text = f"Chương {current_chap}"
                                cleaned_lines = self.clean_chapter_header(lines, title_text)
                                content = "\n\n".join(cleaned_lines)
                                self.log(f"👉 Đã dùng nội dung bạn dán cho Chương {current_chap}.")
                                if user_choice["action"] == "save_and_end":
                                    saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                                    self.log(f"   ✔️ Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                                    self.log("🛑 Đã dừng cào (người dùng chọn Dán & End).")
                                    self.is_stopped = True
                                    break
                            elif user_choice["action"] == "stop":
                                self.log("🛑 Đã dừng cào (người dùng xác nhận hết truyện).")
                                self.is_stopped = True
                                break

                        saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                        
                        icon = "✔️" if is_valid else "❌"
                        self.log(f"   {icon} Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                        success = True
                        
                    except (WebDriverException, InvalidSessionIdException, urllib3.exceptions.MaxRetryError, urllib3.exceptions.NewConnectionError, ConnectionRefusedError, ConnectionError, OSError):
                        self.log("⚠️ Mất kết nối trình duyệt. Đang khôi phục lại...")
                        try: driver.quit()
                        except: pass
                        self.driver = None
                        driver = self.get_or_create_driver()
                        retry_count += 1

                if not success:
                    self.log(f"❌ Lỗi: Không thể cào chương {current_chap}. Dừng cào để KHÔNG BỎ QUA chương nào!")
                    break
                if current_chap < end_chap:
                    try:
                        next_btn = driver.find_element(By.XPATH, "//a[.//i[contains(@class, 'fa-forward')]]")
                        cls = next_btn.get_attribute('class')
                        if cls and 'disabled' in cls:
                            self.log("⚠️ Đã đến chương mới nhất (Hết truyện).")
                            break
                        
                        next_url = next_btn.get_attribute('href')
                        if next_url and next_url != "javascript:void(0)" and next_url != "":
                            current_url = next_url
                        else:
                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_btn)
                            driver.execute_script("arguments[0].click();", next_btn)
                            time.sleep(1)
                            current_url = driver.current_url
                    except Exception:
                        self.log("⚠️ Không tìm thấy nút 'Chương sau' của Hako.")
                        break

            # --------------------------------------------------============
            # NHÁNH 4: FENRIRREALM.COM
            # --------------------------------------------------============
            elif website == "fenrirrealm.com":
                while retry_count < max_retries and not success:
                    try:
                        self.pause_event.wait()
                        if getattr(self, "is_stopped", False): break
                        driver.get(current_url)
                        self.wait_for_page(3.0) 
                        try:
                            if self.scroll_down_var.get():
                                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                                self.wait_for_page(0.5)
                        except: pass

                        html = driver.page_source
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        page_title = soup.title.text.lower() if soup.title else ""
                        
                        if "just a moment" in page_title or "cloudflare" in page_title:
                            self.log("🛡️ Đang bị chặn bởi Cloudflare. Chờ 10s...")
                            time.sleep(10)
                            continue

                        best_block = soup.find('div', class_='reader-area')
                        
                        if not best_block:
                            self.log("⏳ Chưa thấy nội dung truyện, đang thử tải lại...")
                            time.sleep(3)
                            retry_count += 1
                            continue

                        title_tag = soup.find('h2')
                        title_text = title_tag.text.strip() if title_tag else f"Chapter {current_chap}"
                        
                        if not self.is_correct_chapter(current_chap, title_text, page_title):
                            self.log(f"⚠️ [Fenrir] Tiêu đề '{title_text}' không chứa số {current_chap}. Vẫn tiếp tục cào...")

                        for tag in best_block(['script', 'style']): tag.decompose()
                            
                        for br in best_block.find_all('br'): br.replace_with('\n')
                        for p in best_block.find_all('p'):
                            p.insert_before('\n\n')
                            p.insert_after('\n\n')
                            p.unwrap()
                        raw_text = best_block.get_text(separator="\n", strip=True)

                        lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
                        valid_raw_lines = lines 
                        
                        cleaned_lines = self.clean_chapter_header(valid_raw_lines, title_text)
                        is_valid, check_msg = self.kiem_tra_noi_dung(valid_raw_lines, cleaned_lines)
                        
                        content = "\n\n".join(cleaned_lines)
                        
                        if not getattr(self, "fast_forward_mode", False) and (len(content) < 100 or "NHẬP MÃ ĐỂ ĐỌC" in raw_text.upper() or "HƯỚNG DẪN CÁCH LẤY MÃ" in raw_text.upper()):
                            self.log(f"🛑 Cảnh báo: Lỗi lấy chữ ở Chapter {current_chap}. Hiển thị bảng dán thủ công...")
                            user_choice = self.show_manual_input_dialog(current_chap)
                            
                            if user_choice["action"] == "retry":
                                self.skip_reload = True
                                continue
                            elif user_choice["action"] == "skip":
                                self.warn_log(f"⚠️ Đã bỏ qua Chapter {current_chap} theo yêu cầu.")
                                self.write_output(directory, current_chap, f"Chapter {current_chap}", f"(Chapter {current_chap}\n\n [Nội dung chương này bị khuyết] )", overwrite_mode, out_format, cleared_files, start_chap)
                                success = True
                                break
                            elif user_choice["action"] == "save" or user_choice["action"] == "save_and_end":
                                raw_text = user_choice["content"]
                                lines = self.auto_filter_pasted_text(raw_text)
                                title_text = f"Chapter {current_chap}"
                                cleaned_lines = self.clean_chapter_header(lines, title_text)
                                content = "\n\n".join(cleaned_lines)
                                self.log(f"👉 Đã dùng nội dung bạn dán cho Chapter {current_chap}.")
                                if user_choice["action"] == "save_and_end":
                                    saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                                    self.log(f"   ✔️ Lưu Xong [Chapter {current_chap}] vào {saved_filename}")
                                    self.log("🛑 Đã dừng cào (người dùng chọn Dán & End).")
                                    self.is_stopped = True
                                    break
                            elif user_choice["action"] == "stop":
                                self.log("🛑 Đã dừng cào (người dùng xác nhận hết truyện).")
                                self.is_stopped = True
                                break

                        saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                        
                        icon = "✔️" if is_valid else "❌"
                        self.log(f"   {icon} Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                        success = True
                        
                    except (WebDriverException, InvalidSessionIdException, urllib3.exceptions.MaxRetryError, urllib3.exceptions.NewConnectionError, ConnectionRefusedError, ConnectionError, OSError):
                        self.log("⚠️ Mất kết nối trình duyệt. Đang khôi phục lại...")
                        try: driver.quit()
                        except: pass
                        self.driver = None
                        driver = self.get_or_create_driver()
                        retry_count += 1

                if not success:
                    self.log(f"❌ Lỗi: Không thể cào chương {current_chap}. Dừng cào để KHÔNG BỎ QUA chương nào!")
                    break
                if current_chap < end_chap:
                    try:
                        next_btn = driver.find_element(By.XPATH, "//button[contains(., 'Next Chapter')] | //a[contains(., 'Next Chapter')]")
                        if next_btn.get_attribute('disabled') == 'true' or next_btn.get_attribute('disabled') == '':
                            self.log("⚠️ Đã đến chương mới nhất (Nút Next bị khóa).")
                            break
                        
                        next_url = next_btn.get_attribute('href')
                        if next_url and next_url != "javascript:void(0)" and next_url != "":
                            current_url = next_url
                        else:
                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_btn)
                            driver.execute_script("arguments[0].click();", next_btn)
                            time.sleep(1.5)
                            current_url = driver.current_url
                    except Exception:
                        self.log("⚠️ Không tìm thấy nút 'Next Chapter' của Fenrir.")
                        break

            # --------------------------------------------------============
            # NHÁNH: NOVEL543.COM
            # --------------------------------------------------============
            elif website == "novel543.com":
                while retry_count < max_retries and not success:
                    try:
                        self.pause_event.wait()
                        if getattr(self, "is_stopped", False): break
                        driver.get(current_url)
                        self.wait_for_page(3.0) 
                        try:
                            if self.scroll_down_var.get():
                                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                                self.wait_for_page(0.5)
                        except: pass

                        html = driver.page_source
                        soup = BeautifulSoup(html, 'html.parser')
                        page_title = soup.title.text.lower() if soup.title else ""
                        
                        if "just a moment" in page_title or "cloudflare" in page_title:
                            self.log("🛡️ Đang bị chặn bởi Cloudflare. Chờ 15s để giải quyết (Tick capcha nếu cần)...")
                            time.sleep(15)
                            continue

                        best_block = soup.find('div', id='chapterwarp')
                        if not best_block: 
                            best_block = soup.find('div', class_=re.compile('content|chapter-content'))

                        if not best_block:
                            self.log("⏳ Chưa thấy nội dung truyện novel543, đang thử tải lại...")
                            time.sleep(3)
                            retry_count += 1
                            continue

                        title_tag = soup.find(['h1', 'h2', 'h3'])
                        title_text = title_tag.text.strip() if title_tag else f"Chương {current_chap}"
                        
                        if not self.is_correct_chapter(current_chap, title_text, page_title):
                            self.log(f"⚠️ [Novel543] Tiêu đề '{title_text}' không chứa số {current_chap}. Vẫn tiếp tục cào...")

                        # MULTIPART DETECTION
                        match = re.search(r'\(\s*(\d+)\s*/\s*(\d+)\s*\)', title_text)
                        is_multipart = False
                        is_last_part = True
                        if match:
                            is_multipart = True
                            part_curr = int(match.group(1))
                            part_total = int(match.group(2))
                            if part_curr < part_total:
                                is_last_part = False
                            
                            clean_title = re.sub(r'\s*\(\s*\d+\s*/\s*\d+\s*\)', '', title_text)
                            if not multipart_title:
                                multipart_title = clean_title
                        else:
                            if not multipart_title:
                                multipart_title = title_text

                        for tag in best_block(['script', 'style', 'nav', 'div.foot-nav']): tag.decompose()
                            
                        for br in best_block.find_all('br'): br.replace_with('\n')
                        for p in best_block.find_all('p'):
                            p.insert_before('\n\n')
                            p.insert_after('\n\n')
                            p.unwrap()
                        raw_text = best_block.get_text(separator="\n", strip=True)

                        lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
                        valid_raw_lines = []
                        
                        ad_keywords = [
                            "溫馨提示", "温馨提示", "iphone手機下", "某些版本的", 
                            "瀏覽器會卡死", "浏览器会卡死", "聯絡我們", "联络我们",
                            "例行工作", "陌生叔叔", "······", "加入書籤", "加入书签"
                        ]
                        
                        for l in lines:
                            if l in ["上一章", "目錄", "下一章", "上頁", "下頁", "|", "·", "返回目錄", "返回目录"]:
                                continue
                                
                            is_ad = False
                            for ad_k in ad_keywords:
                                if ad_k in l:
                                    is_ad = True
                                    break
                            
                            if is_ad:
                                continue
                                
                            valid_raw_lines.append(l)
                        
                        cleaned_lines = self.clean_chapter_header(valid_raw_lines, title_text)
                        is_valid, check_msg = self.kiem_tra_noi_dung(valid_raw_lines, cleaned_lines)
                        
                        part_content = "\n\n".join(cleaned_lines)
                        if len(part_content) < 50:
                            self.log(f"🛑 Cảnh báo: Lỗi lấy chữ ở Chương {current_chap}. Hiển thị bảng dán thủ công...")
                            user_choice = self.show_manual_input_dialog(current_chap)
                            
                            if user_choice["action"] == "retry":
                                self.skip_reload = True
                                continue
                            elif user_choice["action"] == "skip":
                                self.warn_log(f"⚠️ Đã bỏ qua chương {current_chap} theo yêu cầu.")
                                self.write_output(directory, current_chap, f"Chương {current_chap}", f"(Chương {current_chap}\n\n [Nội dung chương này bị khuyết] )", overwrite_mode, out_format, cleared_files, start_chap)
                                success = True
                                break
                            elif user_choice["action"] == "save" or user_choice["action"] == "save_and_end":
                                raw_text = user_choice["content"]
                                lines = self.auto_filter_pasted_text(raw_text)
                                title_text = f"Chương {current_chap}"
                                cleaned_lines = self.clean_chapter_header(lines, title_text)
                                part_content = "\n\n".join(cleaned_lines)
                                self.log(f"👉 Đã dùng nội dung bạn dán cho Chương {current_chap}.")
                                if user_choice["action"] == "save_and_end":
                                    multipart_buffer.extend(cleaned_lines)
                                    content = "\n\n".join(multipart_buffer)
                                    saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                                    self.log(f"   ✔️ Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                                    self.log("🛑 Đã dừng cào (người dùng chọn Dán & End).")
                                    self.is_stopped = True
                                    break
                            elif user_choice["action"] == "stop":
                                self.log("🛑 Đã dừng cào (người dùng xác nhận hết truyện).")
                                self.is_stopped = True
                                break

                        multipart_buffer.extend(cleaned_lines)

                        if is_multipart and not is_last_part:
                            self.log(f"   🔄 Đang gộp phần {part_curr}/{part_total} của chương {current_chap}...")
                            success = True
                            skip_increment = True
                        else:
                            content = "\n\n".join(multipart_buffer)
                            saved_filename = self.write_output(directory, current_chap, multipart_title, content, overwrite_mode, out_format, cleared_files, start_chap)
                            
                            icon = "✔️" if is_valid else "❌"
                            self.log(f"   {icon} Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                            success = True
                            multipart_buffer = []
                            multipart_title = ""
                        
                    except (WebDriverException, InvalidSessionIdException, urllib3.exceptions.MaxRetryError, urllib3.exceptions.NewConnectionError, ConnectionRefusedError, ConnectionError, OSError):
                        self.log("⚠️ Mất kết nối trình duyệt. Đang khôi phục lại...")
                        try: driver.quit()
                        except: pass
                        self.driver = None
                        driver = self.get_or_create_driver()
                        retry_count += 1

                if not success:
                    self.log(f"❌ Lỗi: Không thể cào chương {current_chap}. Dừng cào để KHÔNG BỎ QUA chương nào!")
                    break
                    multipart_buffer = []
                    multipart_title = ""
                if skip_increment or current_chap < end_chap:
                    try:
                        next_btn = driver.find_element(By.XPATH, "//a[contains(text(), '下一章') or contains(., '下一章')]")
                        next_url = next_btn.get_attribute('href')
                        if next_url and next_url != "javascript:void(0)" and next_url != "":
                            current_url = next_url
                        else:
                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_btn)
                            driver.execute_script("arguments[0].click();", next_btn)
                            time.sleep(1.5)
                            current_url = driver.current_url
                    except Exception:
                        self.log("⚠️ Không tìm thấy nút '下一章' của Novel543. Có thể đã hết truyện.")
                        break

            # --------------------------------------------------============
            # NHÁNH MỚI: METRUYENCHUVN.COM / .ORG
            # --------------------------------------------------============
            elif website == "metruyenchuvn.com":
                while retry_count < max_retries and not success:
                    try:
                        self.pause_event.wait()
                        if getattr(self, "is_stopped", False): break
                        
                        if getattr(self, "skip_reload", False):
                            self.skip_reload = False
                            current_url = driver.current_url
                        else:
                            try:
                                driver.set_page_load_timeout(60)
                                driver.get(current_url)
                            except Exception as e:
                                err_msg = str(e).split('\n')[0]
                                self.log(f"⚠️ Lỗi tải trang metruyenchuvn (Timeout/Network): {err_msg}")
                                if "ERR_TUNNEL_CONNECTION_FAILED" in err_msg or "ERR_PROXY" in err_msg:
                                    self.log("🔴 Cảnh báo: Lỗi mạng (Tunnel/Proxy). Tự động thử lại sau 5 giây...")
                                    time.sleep(5)
                                    current_url = driver.current_url
                                    continue
                                is_dead = "invalid session id" in str(e).lower() or "disconnected" in str(e).lower() or "not connected" in str(e).lower() or "no such window" in str(e).lower()
                                if is_dead:
                                    try: driver.quit()
                                    except: pass
                                    self.driver = None
                                    driver = self.get_or_create_driver()
                                else:
                                    self.log("⏳ Mạng chậm hoặc rớt mạng. Đang tự động thử lại (F5)...")
                                    time.sleep(3)
                                retry_count += 1
                                continue
                            if getattr(self, "fast_forward_mode", False):
                                self.wait_for_page(0.3) # Đợi siêu ngắn
                            else:
                                self.wait_for_page(2.0)
                        try:
                            if self.scroll_down_var.get():
                                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                                self.wait_for_page(0.5)
                        except: pass
                        
                        html = driver.page_source
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # 1. Lấy Tiêu Đề Chương
                        title_tag = soup.find('h2', class_='current-chapter')
                        if not title_tag:
                            title_tag = soup.find('h2')
                        title_text = title_tag.text.strip() if title_tag else f"Chương {current_chap}"
                        
                        # --- FAST FORWARD CHECK ---
                        import re
                        ff_match = re.search(r'(?i)chương\s*(\d+)', title_text)
                        actual_chap = int(ff_match.group(1)) if ff_match else current_chap
                        
                        if getattr(self, "fast_forward_mode", False):
                            if actual_chap < getattr(self, "resume_chap", current_chap):
                                self.update_live_preview(title_text, "⏩ Đang ở chế độ lướt nhanh, bỏ qua tải chữ...")
                                self.log(f"⏩ Lướt qua Chương {actual_chap}")
                                current_chap = actual_chap + 1
                                # Nhảy thẳng tới phần tìm nút Next (bỏ qua mọi thứ)
                                pass
                            else:
                                self.log(f"✅ Đã lướt tới Chương {actual_chap}. Tắt lướt nhanh, Bắt đầu cào bình thường!")
                                self.fast_forward_mode = False
                                current_chap = actual_chap
                                
                        if not getattr(self, "fast_forward_mode", False):
                            is_stale = False
                            import urllib.parse
                            current_path = urllib.parse.urlparse(driver.current_url).path
                            last_path = urllib.parse.urlparse(getattr(self, "last_scraped_url", "")).path if hasattr(self, "last_scraped_url") else ""
                            
                            if title_text == getattr(self, "last_scraped_title", "") and current_path == last_path and current_chap > getattr(self, "last_scraped_chap", -1):
                                is_stale = True
                                
                            if is_stale:
                                self.log(f"⏳ DOM chưa cập nhật (tiêu đề không đổi: {title_text}), chờ thêm cho Chương {current_chap}...")
                                time.sleep(2)
                                retry_count += 1
                                self.skip_reload = True
                                continue
                            
                            self.last_scraped_title = title_text
                            self.last_scraped_chap = current_chap
                            self.last_scraped_url = driver.current_url
                                
                        content = ""
                        raw_text = ""
                        if not getattr(self, "fast_forward_mode", False):
                            # 2. Lấy Nội Dung
                            content_block = soup.find('div', class_='truyen')
                            if not content_block:
                                content_block = soup.find('div', id='chapter-c') or soup.find('div', id='chapter-content') or soup.find('div', class_='chapter-c')
                                
                            if not content_block:
                                self.log("⏳ Chưa thấy nội dung truyện metruyenchuvn, đang F5 thử tải lại...")
                                try: driver.refresh()
                                except: pass
                                time.sleep(3)
                                retry_count += 1
                                self.skip_reload = True
                                continue
    
                            # 3. Lọc lấy text (Xử lý cả <p> và <br>)
                            for tag in content_block(['script', 'style', 'nav']): tag.decompose()
                            for br in content_block.find_all('br'): br.replace_with('\n')
                            for p in content_block.find_all('p'):
                                p.insert_before('\n\n')
                                p.insert_after('\n\n')
                                p.unwrap()
                                
                            raw_text = content_block.get_text(separator="\n", strip=True)
                            lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
                            
                            cleaned_lines = self.clean_chapter_header(lines, title_text)
                            content = "\n\n".join(cleaned_lines)
                        
                        if not getattr(self, "fast_forward_mode", False) and (len(content) < 100 or "NHẬP MÃ ĐỂ ĐỌC" in raw_text.upper() or "HƯỚNG DẪN CÁCH LẤY MÃ" in raw_text.upper()):
                            self.log(f"🛑 Cảnh báo: Bị bắt nhập mã ở Chương {current_chap}. Hiển thị bảng dán thủ công...")
                            user_choice = self.show_manual_input_dialog(current_chap)
                            
                            if user_choice["action"] == "retry":
                                self.skip_reload = True
                                continue
                            elif user_choice["action"] == "skip":
                                self.warn_log(f"⚠️ Đã bỏ qua chương {current_chap} theo yêu cầu.")
                                self.write_output(directory, current_chap, f"Chương {current_chap}", f"(Chương {current_chap}\n\n [Nội dung chương này bị khuyết] )", overwrite_mode, out_format, cleared_files, start_chap)
                                success = True
                                break
                            elif user_choice["action"] == "save" or user_choice["action"] == "save_and_end":
                                # Tự lọc nội dung người dùng dán vào (Full Page Paste Filter)
                                raw_text = user_choice["content"]
                                lines = self.auto_filter_pasted_text(raw_text)
                                title_text = f"Chương {current_chap}" # Gán lại tên để tránh nhảy số
                                cleaned_lines = self.clean_chapter_header(lines, title_text)
                                content = "\n\n".join(cleaned_lines)
                                self.log(f"👉 Đã dùng nội dung bạn dán cho Chương {current_chap}.")
                                if user_choice["action"] == "save_and_end":
                                    saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                                    self.log(f"   ✔️ Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                                    self.log("🛑 Đã dừng cào (người dùng chọn Dán & End).")
                                    self.is_stopped = True
                                    break
                                # Để code tiếp tục chạy xuống dưới để Cập nhật Live Preview và Ghi file
                            elif user_choice["action"] == "stop":
                                self.log("🛑 Đã dừng cào (người dùng xác nhận hết truyện).")
                                self.is_stopped = True
                                break

                        # (Live Preview sẽ được cập nhật tự động trong write_output)
                        # Kiểm tra nhảy chương
                        import re
                        match = re.search(r'(?i)chương\s*(\d+)', title_text)
                        if match and not getattr(self, "fast_forward_mode", False):
                            actual_chap = int(match.group(1))
                            if actual_chap != current_chap:
                                self.warn_log(f"⚠️ Lệch số chương: Đang lưu vị trí Chương {current_chap}, nhưng web hiển thị Chương {actual_chap}")
                                
                            if actual_chap > current_chap and not self.force_sequence_var.get():
                                missing_range = range(current_chap, actual_chap)
                                for c in missing_range:
                                    if c > end_chap: break
                                    self.warn_log(f"⚠️ KHUYẾT CHƯƠNG {c} -> Tự động chèn khoảng trống")
                                    # Ghi file trống có định dạng () để phần mềm audio xóa
                                    self.write_output(directory, c, f"Chương {c}", f"(Chương {c}\n\n [Nội dung chương này bị khuyết trên web] )", overwrite_mode, out_format, cleared_files, start_chap)
                                    self.log(f"   ⏭ Đã bỏ qua và tạo khoảng trống cho [Chương {c}]")
                                
                                current_chap = actual_chap
                                if current_chap > end_chap:
                                    self.log(f"Đã vượt quá chương kết thúc ({end_chap}). Dừng cào.")
                                    break

                        # Ghi file
                        if not getattr(self, "fast_forward_mode", False):
                            saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                            self.log(f"   ✔️ Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                        success = True
                        
                    except (WebDriverException, InvalidSessionIdException, urllib3.exceptions.MaxRetryError, urllib3.exceptions.NewConnectionError, ConnectionRefusedError, ConnectionError, OSError):
                        self.log("⚠️ Mất kết nối trình duyệt. Đang khôi phục lại...")
                        try: driver.quit()
                        except: pass
                        self.driver = None
                        driver = self.get_or_create_driver()
                        retry_count += 1

                if not success:
                    self.log(f"❌ Lỗi: Không thể cào chương {current_chap} (metruyenchuvn). Dừng cào để KHÔNG BỎ QUA chương nào!")
                    break
                    
                if current_chap < end_chap:
                    next_url = ""
                    try:
                        import urllib.parse
                        current_path = urllib.parse.urlparse(driver.current_url).path
                        menu_links = driver.find_elements(By.CSS_SELECTOR, "div.clearfix ul li a")
                        found_current = False
                        for link in menu_links:
                            href = link.get_attribute("href")
                            if href:
                                if found_current:
                                    next_url = href
                                    break
                                if current_path in href:
                                    found_current = True
                    except:
                        pass
                        
                    if not next_url:
                        try:
                            next_btn = driver.find_element(By.CSS_SELECTOR, "a.next")
                            n_url = next_btn.get_attribute('href')
                            
                            import urllib.parse
                            n_path = urllib.parse.urlparse(n_url).path if n_url else ""
                            c_path = urllib.parse.urlparse(driver.current_url).path
                            
                            if n_url and "metruyenchuvn" in n_url and n_path.rstrip('/') != c_path.rstrip('/'):
                                next_url = n_url
                            else:
                                # Click logic handling new tab ads
                                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_btn)
                                time.sleep(0.5)
                                main_window = driver.current_window_handle
                                
                                try:
                                    next_btn.click()
                                except:
                                    driver.execute_script("arguments[0].click();", next_btn)
                                time.sleep(2.5)
                                
                                if len(driver.window_handles) > 1:
                                    for handle in driver.window_handles:
                                        if handle != main_window:
                                            driver.switch_to.window(handle)
                                            driver.close()
                                    driver.switch_to.window(main_window)
                                    self.log("⚠️ Đóng tab quảng cáo. Thử click Next lần nữa...")
                                    time.sleep(1)
                                    next_btn = driver.find_element(By.CSS_SELECTOR, "a.next")
                                    driver.execute_script("arguments[0].click();", next_btn)
                                    time.sleep(2.5)
                                elif "metruyenchuvn" not in driver.current_url:
                                    self.log("⚠️ Nút Next bị nhảy sang quảng cáo. Đang back lại...")
                                    driver.back()
                                    time.sleep(2)
                                    next_btn = driver.find_element(By.CSS_SELECTOR, "a.next")
                                    driver.execute_script("arguments[0].click();", next_btn)
                                    time.sleep(2.5)
                                    
                                next_url = driver.current_url
                        except Exception:
                            self.log("⚠️ Lỗi tìm nút Next. Có thể đã hết truyện.")
                            break
                            
                    if next_url == driver.current_url or "metruyenchuvn" not in next_url:
                        import urllib.parse
                        curr_path = urllib.parse.urlparse(driver.current_url).path
                        next_path = urllib.parse.urlparse(next_url).path
                        if curr_path.rstrip('/') == next_path.rstrip('/'):
                            self.log("⚠️ Nút Next bị lỗi vòng lặp (chỉ về chính nó). Web lỗi, dừng cào.")
                            break
                        
                    current_url = next_url

            # --------------------------------------------------============
            # NHÁNH MỚI: VIVUTRUYEN.NET
            # --------------------------------------------------============
            elif website == "vivutruyen.net":
                while retry_count < max_retries and not success:
                    try:
                        self.pause_event.wait()
                        if getattr(self, "is_stopped", False): break
                        try:
                            driver.set_page_load_timeout(60)
                            driver.get(current_url)
                        except Exception as e:
                            err_msg = str(e).split('\n')[0]
                            self.log(f"⚠️ Lỗi tải trang vivutruyen (Timeout/Network): {err_msg}")
                            if "ERR_TUNNEL_CONNECTION_FAILED" in err_msg or "ERR_PROXY" in err_msg:
                                self.log("🔴 Cảnh báo: Lỗi mạng (Tunnel/Proxy). Tự động thử lại sau 5 giây...")
                                time.sleep(5)
                                current_url = driver.current_url
                                continue
                            is_dead = "invalid session id" in str(e).lower() or "disconnected" in str(e).lower() or "not connected" in str(e).lower() or "no such window" in str(e).lower()
                            if is_dead:
                                try: driver.quit()
                                except: pass
                                self.driver = None
                                driver = self.get_or_create_driver()
                            else:
                                self.log("⏳ Mạng chậm hoặc rớt mạng. Đang tự động thử lại (F5)...")
                                time.sleep(3)
                            retry_count += 1
                            continue
                        self.wait_for_page(2.0)
                        try:
                            if self.scroll_down_var.get():
                                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                                self.wait_for_page(0.5)
                        except: pass
                        
                        html = driver.page_source
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # 1. Lấy Tiêu Đề Chương (thẻ a class chapter-title)
                        title_tag = soup.find('a', class_='chapter-title')
                        if not title_tag:
                            title_tag = soup.find('h2')
                        title_text = title_tag.text.strip() if title_tag else f"Chương {current_chap}"
                        
                        # 2. Lấy Nội Dung (thẻ div class uk-width-1-1 reading)
                        content_block = soup.find('div', class_='reading')
                        
                        if not content_block:
                            self.log("⏳ Chưa thấy nội dung truyện vivutruyen, đang thử tải lại...")
                            time.sleep(3)
                            retry_count += 1
                            continue

                        self.log("🚀 Đang dùng thuật toán mới nhất chống dính chữ (version 3)...")

                        # 3. Xóa các script/style và các thẻ quảng cáo
                        for tag in content_block(['script', 'style', 'ins', 'iframe']): tag.decompose()

                        # 4. Khôi phục text từ thẻ span fake (chống copy)
                        for span in content_block.find_all('span', class_='fake'):
                            data_before = span.get('data-before')
                            if data_before:
                                span.replace_with(f" {data_before} ")
                            else:
                                span.decompose()

                        for br in content_block.find_all('br'): br.replace_with('\n')
                        
                        lines = []
                        for p in content_block.find_all('p'):
                            text = p.get_text(separator=" ", strip=True)
                            if text:
                                # Tách các dòng nếu có br được chuyển thành \n
                                for line in text.split('\n'):
                                    clean_line = " ".join(line.split())
                                    if clean_line:
                                        lines.append(clean_line)
                        
                        cleaned_lines = self.clean_chapter_header(lines, title_text)
                        is_valid, check_msg = self.kiem_tra_noi_dung(lines, cleaned_lines)
                        
                        content = "\n\n".join(cleaned_lines)
                        
                        if not getattr(self, "fast_forward_mode", False) and (len(content) < 100 or "NHẬP MÃ ĐỂ ĐỌC" in raw_text.upper() or "HƯỚNG DẪN CÁCH LẤY MÃ" in raw_text.upper()):
                            self.log(f"🛑 Cảnh báo: Lấy được quá ít chữ ở Chương {current_chap}. Đang Tạm Dừng...")
                            self.safe_emit_run_on_main(self.toggle_pause)
                            current_url = driver.current_url
                            continue

                        # Ghi file
                        if not getattr(self, "fast_forward_mode", False):
                            saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                        self.log(f"   ✔️ Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                        success = True
                        
                    except (WebDriverException, InvalidSessionIdException, urllib3.exceptions.MaxRetryError, urllib3.exceptions.NewConnectionError, ConnectionRefusedError, ConnectionError, OSError):
                        self.log("⚠️ Mất kết nối trình duyệt. Đang khôi phục lại...")
                        try: driver.quit()
                        except: pass
                        self.driver = None
                        driver = self.get_or_create_driver()
                        retry_count += 1

                if not success:
                    self.log(f"❌ Lỗi: Không thể cào chương {current_chap}. Dừng cào để KHÔNG BỎ QUA chương nào!")
                    break
                if current_chap < end_chap:
                    try:
                        # Tìm nút Next
                        next_btn = driver.find_element(By.ID, "next_chap")
                        cls = next_btn.get_attribute('class')
                        if cls and 'disabled' in cls:
                            self.log("⚠️ Đã đến chương mới nhất (Hết truyện).")
                            break

                        next_url = next_btn.get_attribute('href')
                        
                        if next_url and next_url != "javascript:void(0)" and next_url != "":
                            current_url = next_url
                        else:
                            # Nếu click button JS
                            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_btn)
                            driver.execute_script("arguments[0].click();", next_btn)
                            time.sleep(1.5)
                            current_url = driver.current_url
                    except Exception:
                        self.log("⚠️ Không tìm thấy nút 'Next' của vivutruyen. Có thể đã hết truyện.")
                        break

            # --------------------------------------------------============
            # NHÁNH MỚI: SANGTACVIET.COM
            # --------------------------------------------------============
            elif website == "sangtacviet.com":
                while retry_count < max_retries and not success:
                    try:
                        self.pause_event.wait()
                        if getattr(self, "is_stopped", False): break
                        
                        # Cập nhật lại trình duyệt nếu người dùng bấm "Làm mới browser"
                        if getattr(self, "driver", None) and driver != self.driver:
                            driver = self.driver
                        
                        try:
                            driver.set_page_load_timeout(60)
                            if current_url != driver.current_url:
                                driver.get(current_url)
                            elif retry_count == 0:
                                driver.refresh()
                        except Exception as e:
                            err_msg = str(e).split('\n')[0]
                            self.log(f"⚠️ Lỗi tải trang sangtacviet (Timeout/Network): {err_msg}")
                            if "ERR_TUNNEL_CONNECTION_FAILED" in err_msg or "ERR_PROXY" in err_msg:
                                self.log("🔴 Cảnh báo: Lỗi mạng (Tunnel/Proxy). Tự động thử lại sau 5 giây...")
                                time.sleep(5)
                                current_url = driver.current_url
                                continue
                            is_dead_browser = "invalid session id" in str(e).lower() or "disconnected" in str(e).lower() or "not connected" in str(e).lower() or "no such window" in str(e).lower()
                            if is_dead_browser:
                                try: driver.quit()
                                except: pass
                                self.driver = None
                                driver = self.get_or_create_driver()
                            else:
                                self.log("⏳ Mạng chậm hoặc rớt mạng. Đang tự động thử lại (F5)...")
                                time.sleep(3)
                            retry_count += 1
                            continue
                        
                        try:
                            from selenium.webdriver.support.ui import WebDriverWait
                            from selenium.webdriver.common.action_chains import ActionChains
                            
                            last_click_time = [0]

                            def try_click_load(d):
                                try:
                                    container = d.find_element(By.ID, "content-container")
                                    text_lower = container.text.lower()
                                    if "đang tải" in text_lower:
                                        return # Nếu đã hiện chữ đang tải thì không click nữa để tránh nhiễu
                                    if "nhấp vào để tải chương" in text_lower:
                                        now = time.time()
                                        if now - last_click_time[0] < 3:
                                            return # Chờ 3s xem có chuyển sang 'đang tải' không, nếu không mới click lại (lỗi click)
                                        last_click_time[0] = now
                                        
                                        # Tìm chính xác element chứa chữ để click
                                        try:
                                            text_el = d.find_element(By.XPATH, "//*[contains(translate(text(), 'NHẤPVÀOĐỂTẢICHƯƠNG', 'nhấpvàođểtảichương'), 'nhấp vào để tải chương')]")
                                            d.execute_script("arguments[0].click();", text_el)
                                            try:
                                                ActionChains(d).move_to_element(text_el).click().perform()
                                            except: pass
                                        except:
                                            # Fallback
                                            d.execute_script("arguments[0].click();", container)
                                            try:
                                                elbox = d.find_element(By.CSS_SELECTOR, "#content-container .contentbox")
                                                ActionChains(d).move_to_element(elbox).click().perform()
                                            except: pass
                                except: pass

                            def content_loaded(d):
                                try:
                                    try_click_load(d)
                                    el = d.find_element(By.CSS_SELECTOR, "#content-container .contentbox")
                                    text = el.text
                                    if "đang tải nội dung" in text.lower():
                                        d.execute_script("window.scrollBy(0, 150); setTimeout(() => window.scrollBy(0, -150), 100);")
                                    return "đang tải nội dung chương" not in text.lower() and "nhấp vào để tải chương" not in text.lower() and len(text.strip()) > 10
                                except: return False
                            
                            # Tăng thời gian đợi lên 20s
                            WebDriverWait(driver, 20).until(content_loaded)
                        except Exception:
                            pass
                            
                        self.wait_for_page(1.0)
                        
                        try:
                            if self.scroll_down_var.get():
                                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                                self.wait_for_page(0.5)
                        except: pass
                        
                        html = driver.page_source
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # 1. Lấy Tiêu Đề Chương
                        title_tag = soup.find(id='bookchapnameholder')
                        title_text = title_tag.text.strip() if title_tag and title_tag.text.strip() not in ["_", ""] else f"Chương {current_chap}"
                        
                        # 2. Lấy Nội Dung
                        content_container = soup.find('div', id='content-container')
                        content_block = content_container.find('div', class_='contentbox') if content_container else None
                        
                        # Kiểm tra lỗi server hoặc chưa tải xong truyện -> tự động F5 vài lần
                        page_text = content_block.text if content_block else ""
                        if "không cần báo lỗi này" in page_text or "máy chủ tự khắc phục" in page_text or "nhấp vào để tải chương" in page_text.lower():
                            max_server_retries = 5
                            server_fixed = False
                            # Lưu lại page_load_timeout gốc, giảm xuống 15s để F5 không bị treo
                            try:
                                driver.set_page_load_timeout(15)
                            except: pass
                            for f5_attempt in range(1, max_server_retries + 1):
                                if getattr(self, "is_stopped", False): break
                                self.pause_event.wait()
                                wait_time = random.uniform(3.0, 8.0)
                                self.log(f"🔄 Truyện chưa hiển thị hoặc Server bảo trì, tự động F5 lần {f5_attempt}/{max_server_retries} (chờ {wait_time:.1f}s)...")
                                time.sleep(wait_time)
                                self.log(f"   ↻ Đang F5 trang...")
                                try:
                                    driver.refresh()
                                except Exception as e_refresh:
                                    # Nếu refresh bị timeout, thử dùng JS reload
                                    self.log(f"   ⚠️ Refresh bị timeout, thử JS reload...")
                                    try:
                                        driver.execute_script("window.stop(); location.reload();")
                                    except:
                                        pass
                                self.log(f"   ⏳ Đang chờ nội dung tải lại...")
                                self.wait_for_page(3.0)
                                # Chờ content load lại
                                try:
                                    last_click_time_f5 = [0]
                                    def f5_try_click_load(d):
                                        try:
                                            container = d.find_element(By.ID, "content-container")
                                            text_lower = container.text.lower()
                                            if "đang tải" in text_lower:
                                                return
                                            if "nhấp vào để tải chương" in text_lower:
                                                now = time.time()
                                                if now - last_click_time_f5[0] < 3:
                                                    return
                                                last_click_time_f5[0] = now
                                                try:
                                                    text_el = d.find_element(By.XPATH, "//*[contains(translate(text(), 'NHẤPVÀOĐỂTẢICHƯƠNG', 'nhấpvàođểtảichương'), 'nhấp vào để tải chương')]")
                                                    d.execute_script("arguments[0].click();", text_el)
                                                    try:
                                                        ActionChains(d).move_to_element(text_el).click().perform()
                                                    except: pass
                                                except:
                                                    d.execute_script("arguments[0].click();", container)
                                                    try:
                                                        elbox = d.find_element(By.CSS_SELECTOR, "#content-container .contentbox")
                                                        ActionChains(d).move_to_element(elbox).click().perform()
                                                    except: pass
                                        except: pass
                                        
                                    from selenium.webdriver.support.ui import WebDriverWait
                                    def server_content_loaded(d):
                                        try:
                                            f5_try_click_load(d)
                                            el = d.find_element(By.CSS_SELECTOR, "#content-container .contentbox")
                                            t = el.text
                                            return len(t.strip()) > 10 and "không cần báo lỗi này" not in t and "máy chủ tự khắc phục" not in t and "nhấp vào để tải chương" not in t.lower()
                                        except: return False
                                    WebDriverWait(driver, 20).until(server_content_loaded)
                                    server_fixed = True
                                    self.log(f"   ✅ Trang đã tải xong sau {f5_attempt} lần F5!")
                                    break
                                except:
                                    self.log(f"   ❌ Lần F5 {f5_attempt} chưa khắc phục, server vẫn lỗi.")
                            # Khôi phục page_load_timeout gốc
                            try:
                                driver.set_page_load_timeout(60)
                            except: pass
                            if server_fixed:
                                # Reload lại soup để lấy nội dung mới
                                html = driver.page_source
                                soup = BeautifulSoup(html, 'html.parser')
                                content_container = soup.find('div', id='content-container')
                                content_block = content_container.find('div', class_='contentbox') if content_container else None
                                page_text = content_block.text if content_block else ""
                            else:
                                self.log("🛑 Server vẫn lỗi sau 5 lần F5. Đang Tạm Dừng để bạn xử lý...")
                                self.safe_emit_run_on_main(self.toggle_pause)
                                retry_count = 0
                                continue
                        
                        if not content_block or "Đang tải nội dung chương" in page_text or "Có lỗi phát sinh" in page_text or "504 Gateway Time-out" in html:
                            if retry_count < max_retries - 1:
                                self.log("⏳ Lỗi tải nội dung hoặc đang tải, đang thử lại...")
                                if not content_block or "Có lỗi phát sinh" in page_text or "504" in html:
                                    driver.refresh()
                                    self.wait_for_page(2.0)
                                else:
                                    driver.execute_script("window.scrollBy(0, 150); setTimeout(() => window.scrollBy(0, -150), 100);")
                                    time.sleep(3)
                                    if retry_count >= 1:
                                        driver.refresh()
                                        self.wait_for_page(2.0)
                                retry_count += 1
                                continue
                            else:
                                self.log("🛑 Cảnh báo: Web yêu cầu Captcha hoặc bị lỗi mạng. Đang Tạm Dừng...")
                                self.safe_emit_run_on_main(self.toggle_pause)
                                retry_count = 0  # Đặt lại để load lại từ đầu sau khi người dùng giải quyết
                                continue

                        # Lọc chữ
                        for tag in content_block(['script', 'style', 'nav']): tag.decompose()
                        for br in content_block.find_all('br'): br.replace_with('\n')
                        for p in content_block.find_all('p'):
                            p.insert_before('\n')
                            p.insert_after('\n')
                            p.unwrap()
                        for div in content_block.find_all('div'):
                            div.insert_before('\n')
                            div.insert_after('\n')
                            div.unwrap()
                            
                        raw_text = content_block.get_text(separator=" ")
                        
                        lines = []
                        for line in raw_text.split('\n'):
                            clean_line = " ".join(line.split())
                            if clean_line:
                                lines.append(clean_line)
                        
                        cleaned_lines = self.clean_chapter_header(lines, title_text)
                        
                        content = "\n\n".join(cleaned_lines)
                        
                        # Giải mã font chữ chống cào nếu có
                        content = decode_sangtacviet_font(driver, content, logger=self.log)
                        
                        if not getattr(self, "fast_forward_mode", False) and len(content) < 100:
                            self.log(f"🛑 Cảnh báo: Lấy được quá ít chữ ở Chương {current_chap}. Đang Tạm Dừng...")
                            self.safe_emit_run_on_main(self.toggle_pause)
                            continue
                            
                        # Giả lập đọc từ từ
                        self.simulate_human_reading(driver)

                        # Ghi file
                        if not getattr(self, "fast_forward_mode", False):
                            saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                            self.log(f"   ✔️ Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                        success = True
                        
                    except (WebDriverException, InvalidSessionIdException, urllib3.exceptions.MaxRetryError, urllib3.exceptions.NewConnectionError, ConnectionRefusedError, ConnectionError, OSError):
                        self.log("⚠️ Mất kết nối trình duyệt. Đang khôi phục lại...")
                        try: driver.quit()
                        except: pass
                        self.driver = None
                        driver = self.get_or_create_driver()
                        if getattr(self, 'login_pause_var', None) and self.login_pause_var.get():
                            self.log("⏸️ Vừa khôi phục trình duyệt. Tạm dừng để bạn Đăng Nhập lại (nếu cần). Vui lòng thao tác rồi ấn '▶ TIẾP TỤC'.")
                            self.safe_emit_run_on_main(self.toggle_pause)
                        retry_count += 1

                if not success:
                    self.log(f"❌ Lỗi: Không thể cào chương {current_chap}. Dừng cào để KHÔNG BỎ QUA chương nào!")
                    break
                if current_chap < end_chap:
                    next_found = False
                    max_next_retries = 3
                    
                    for next_attempt in range(max_next_retries + 1):
                        if getattr(self, "driver", None) and driver != self.driver:
                            driver = self.driver
                            try:
                                driver.get(current_url)
                                self.wait_for_page(3.0)
                            except: pass
                        try:
                            from selenium.webdriver.support.ui import WebDriverWait
                            def next_ready(d):
                                try:
                                    n = d.find_element(By.ID, "navnextbot").get_attribute("href")
                                    return n and not n.endswith("/0/")
                                except: return False
                            try:
                                WebDriverWait(driver, 5).until(next_ready)
                            except: pass
                            
                            next_btn = driver.find_element(By.ID, "navnextbot")
                            next_url = next_btn.get_attribute('href')
                            
                            if next_url and next_url != "javascript:void(0)" and not next_url.endswith("/0/"):
                                current_url = next_url
                                next_found = True
                                break
                            else:
                                if next_url and next_url.endswith("/0/"):
                                    self.log("⚠️ Đã đến chương cuối (link next trỏ về trang chủ /0/). Kết luận: Hết truyện.")
                                    next_found = False
                                    break # Thoát khỏi vòng lặp retry next, sẽ tự động break vòng lặp cào chương
                                    
                                # Thử click trực tiếp vào nút xem có chuyển trang không
                                try:
                                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_btn)
                                    driver.execute_script("arguments[0].click();", next_btn)
                                    time.sleep(2)
                                    new_url = driver.current_url
                                    if new_url != current_url:
                                        if new_url.endswith("/0/"):
                                            self.log("⚠️ Đã click Next nhưng bị dẫn về trang chủ (/0/). Kết luận: Hết truyện.")
                                            next_found = False
                                            break
                                            
                                        current_url = new_url
                                        next_found = True
                                        self.log(f"   ✅ Đã click nút Next thành công (chuyển trang).")
                                        break
                                except: pass
                                
                                # Nếu vẫn không được, F5 lại trang rồi thử lại
                                if next_attempt < max_next_retries:
                                    self.log(f"   🔄 Không thấy link chương tiếp, F5 lại trang... (Lần {next_attempt + 1}/{max_next_retries})")
                                    driver.refresh()
                                    self.wait_for_page(3.0)
                                    # Chờ content load lại
                                    try:
                                        def content_reloaded(d):
                                            try:
                                                el = d.find_element(By.CSS_SELECTOR, "#content-container .contentbox")
                                                return len(el.text.strip()) > 10
                                            except: return False
                                        WebDriverWait(driver, 10).until(content_reloaded)
                                    except: pass
                                    time.sleep(1)
                                    
                        except Exception as e:
                            if next_attempt < max_next_retries:
                                self.log(f"   🔄 Lỗi tìm nút Next, thử F5 lại trang... (Lần {next_attempt + 1}/{max_next_retries})")
                                try:
                                    if getattr(self, "driver", None) and driver != self.driver:
                                        driver = self.driver
                                    driver.refresh()
                                    self.wait_for_page(3.0)
                                    time.sleep(1)
                                except Exception as e2:
                                    self.log(f"⚠️ Trình duyệt mất kết nối khi tìm nút Next. Đang khôi phục...")
                                    break
                            
                    if not next_found:
                        self.log("⚠️ Đã thử lại 3 lần nhưng vẫn không tìm thấy link chương tiếp theo của sangtacviet. Kết luận: Hết truyện.")
                        break



            # --------------------------------------------------============
            # NHÁNH TÙY CHỈNH (SMART SCAN CHO WEB LẠ)
            # --------------------------------------------------============
            elif website == "custom":
                while retry_count < max_retries and not success:
                    try:
                        self.pause_event.wait()
                        if getattr(self, "is_stopped", False): break
                        driver.get(current_url)
                        self.wait_for_page(3.0)
                        try:
                            if self.scroll_down_var.get():
                                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                                self.wait_for_page(0.5)
                        except: pass
                        
                        html = driver.page_source
                        soup = BeautifulSoup(html, 'html.parser')
                        
                        # 1. Lấy Tiêu Đề Chương 
                        title_text = f"Chương {current_chap}"
                        if hasattr(self, 'custom_selectors') and self.custom_selectors.get('title'):
                            try:
                                title_tag = soup.select_one(self.custom_selectors['title'])
                                if title_tag: title_text = title_tag.text.strip()
                            except: pass
                        
                        # 2. Lấy Nội Dung 
                        content_block = None
                        if hasattr(self, 'custom_selectors') and self.custom_selectors.get('content'):
                            try:
                                content_block = soup.select_one(self.custom_selectors['content'])
                            except: pass
                        
                        if not content_block:
                            self.log("⏳ Chưa thấy nội dung web lạ theo selector đã chọn, đang thử tải lại...")
                            time.sleep(3)
                            retry_count += 1
                            continue

                        # 3. Lọc lấy text
                        for tag in content_block(['script', 'style', 'nav']): tag.decompose()
                        for br in content_block.find_all('br'): br.replace_with('\n')
                        for p in content_block.find_all('p'):
                            p.insert_before('\n\n')
                            p.insert_after('\n\n')
                            p.unwrap()
                            
                        raw_text = content_block.get_text(separator="\n", strip=True)
                        lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
                        
                        cleaned_lines = self.clean_chapter_header(lines, title_text)
                        
                        content = "\n\n".join(cleaned_lines)
                        
                        if not getattr(self, "fast_forward_mode", False) and (len(content) < 100 or "NHẬP MÃ ĐỂ ĐỌC" in raw_text.upper() or "HƯỚNG DẪN CÁCH LẤY MÃ" in raw_text.upper()):
                            self.log(f"🛑 Cảnh báo: Lấy được quá ít chữ ở Chương {current_chap}. Đang Tạm Dừng...")
                            self.safe_emit_run_on_main(self.toggle_pause)
                            current_url = driver.current_url
                            continue

                        # Ghi file
                        if not getattr(self, "fast_forward_mode", False):
                            saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                        self.log(f"   ✔️ Lưu Xong [Chương {current_chap}] vào {saved_filename}")
                        success = True
                        
                    except (WebDriverException, InvalidSessionIdException, urllib3.exceptions.MaxRetryError, urllib3.exceptions.NewConnectionError, ConnectionRefusedError, ConnectionError, OSError):
                        self.log("⚠️ Mất kết nối trình duyệt. Đang khôi phục lại...")
                        try: driver.quit()
                        except: pass
                        self.driver = None
                        driver = self.get_or_create_driver()
                        retry_count += 1

                if not success:
                    self.log(f"❌ Lỗi: Không thể cào chương {current_chap}. Dừng cào để KHÔNG BỎ QUA chương nào!")
                    break
                if current_chap < end_chap:
                    if getattr(self, "driver", None) and driver != self.driver:
                        driver = self.driver
                        try:
                            driver.get(current_url)
                            self.wait_for_page(3.0)
                        except: pass
                    try:
                        next_sel = self.custom_selectors.get('next') if hasattr(self, 'custom_selectors') else None
                        if next_sel:
                            next_btn = driver.find_element(By.CSS_SELECTOR, next_sel)
                            next_url = next_btn.get_attribute('href')
                            
                            if next_url and next_url != "javascript:void(0)" and next_url != "":
                                current_url = next_url
                            else:
                                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_btn)
                                driver.execute_script("arguments[0].click();", next_btn)
                                time.sleep(1.5)
                                current_url = driver.current_url
                        else:
                            raise Exception("Không có cấu hình Next Selector")
                    except Exception:
                        self.log("⚠️ Không tìm thấy nút chuyển chương tiếp theo của web lạ.")
                        break

            else:
                self.log("⚠️ Tên miền web chưa được hỗ trợ đúng cách trong code logic.")
                break 
                
            if not skip_increment:
                current_chap += 1

        # Đổi tên file cuối cùng nếu dừng sớm
        if "Cũ" in out_format and hasattr(self, 'last_saved_chap') and hasattr(self, 'last_saved_filename'):
            group_start = ((self.last_saved_chap - 1) // 10) * 10 + 1
            if self.last_saved_chap < (group_start + 9):
                old_filepath = os.path.join(directory, self.last_saved_filename)
                new_filename = f"ch{group_start}-ch{self.last_saved_chap}.txt"
                new_filepath = os.path.join(directory, new_filename)
                if old_filepath != new_filepath and os.path.exists(old_filepath):
                    try:
                        os.replace(old_filepath, new_filepath)
                        self.log(f"🔄 Đã đổi tên file cuối cùng thành: {new_filename}")
                    except Exception as e:
                        self.log(f"⚠️ Lỗi khi đổi tên file cuối: {e}")

        if getattr(self, 'is_stopped', False):
            self.log("\n⏹ QUÁ TRÌNH CÀO ĐÃ BỊ DỪNG!")
            should_close = getattr(self, '_force_close_browser_on_stop', False)
        else:
            self.log("\n✅ ĐÃ HOÀN THÀNH TẤT CẢ!")
            should_close = getattr(self, 'close_browser_var', None) and self.close_browser_var.get()

        if should_close and self.driver:
            try:
                self.driver.quit()
            except:
                pass
            self.driver = None
            self.clear_browser_session()
            self.log("🌐 Đã đóng trình duyệt.")
        else:
            self.log("🌐 Trình duyệt vẫn đang mở để bạn có thể cào tiếp truyện khác.")
        
        self.safe_emit_run_on_main(lambda: self.run_btn.setEnabled(True))
        self.safe_emit_run_on_main(lambda: self.refresh_btn.setEnabled(True))
        self.safe_emit_run_on_main(lambda: self.stop_btn.setEnabled(False) if hasattr(self, 'stop_btn') else None)
        self.safe_emit_run_on_main(lambda: self.pause_btn.setEnabled(False))


if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    window = TruyenScraperApp()
    window.show()
    sys.exit(app.exec())
