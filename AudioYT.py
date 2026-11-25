# -*- coding: utf-8 -*-
"""
AudioYT Command Center Pro - PyQt6
Tác giả / Bản quyền: Lâm Chu Bảo Toàn (lamchubaotoan@gmail.com)
Hệ sinh thái tự động hóa sản xuất Audio Truyện & Video YouTube chuyên nghiệp
Kiến trúc Đa tiến trình (Multi-Process / Process Isolation)
Tối ưu hóa hiệu năng cao cấp:
- Chuyển Tab mượt mà tức thì (Zero-blocking Async Execution)
- System Monitor chạy ngầm trên QThread (loại bỏ hoàn toàn micro-stutter)
- Cache Win32 API cấp Module (tối ưu hóa Focus & Event Filter)
- Bộ đệm IPC Stream chống mất gói tin và giảm thiểu cấp phát bộ nhớ
- Chống văng và cô lập sự cố 100% khi Render nặng
"""
import os
import sys
import time
import ctypes
from ctypes import wintypes

try:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.GetFocus.argtypes = []
    user32.GetFocus.restype = wintypes.HWND
    user32.SetFocus.argtypes = [wintypes.HWND]
    user32.SetFocus.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
    user32.AttachThreadInput.restype = wintypes.BOOL
    user32.IsWindow.argtypes = [wintypes.HWND]
    user32.IsWindow.restype = wintypes.BOOL
    kernel32.GetCurrentThreadId.argtypes = []
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD
except Exception:
    user32 = None
    kernel32 = None

import threading
import argparse
import importlib
import psutil
import urllib.request
import json
import encodings.idna
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QProgressBar, QTabWidget, QMessageBox, QToolTip,
    QStackedLayout, QLineEdit, QTextEdit, QPlainTextEdit,
    QStackedWidget, QFrame, QGridLayout, QAbstractSpinBox, QComboBox
)
from PyQt6.QtCore import Qt, QTimer, QSize, QEvent, QProcess, QProcessEnvironment, QObject, pyqtSignal, QThread
from PyQt6.QtGui import QFont, QIcon, QCursor, QPixmap, QPainter, QColor, QWindow

# Cấu hình mã hóa UTF-8 và line-buffering an toàn cho Windows
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
        sys.stderr.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    except Exception:
        pass

# Tắt các cảnh báo font nội bộ của Qt (OpenType support missing)
os.environ["QT_LOGGING_RULES"] = "qt.text.font.db=false;qt.text.font.db.warning=false;*.debug=false"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

WORKSPACE_DIR = os.path.join(BASE_DIR, "AudioTY_Workspace")
if os.path.exists(WORKSPACE_DIR) and WORKSPACE_DIR not in sys.path:
    sys.path.insert(0, WORKSPACE_DIR)

WORKSPACE_CORE = os.path.join(WORKSPACE_DIR, "core")
if os.path.exists(WORKSPACE_CORE) and WORKSPACE_CORE not in sys.path:
    sys.path.insert(0, WORKSPACE_CORE)

CODE_DIR = os.path.join(BASE_DIR, "code")
if os.path.exists(CODE_DIR) and CODE_DIR not in sys.path:
    sys.path.insert(0, CODE_DIR)

# =====================================================================
# WIN32 CACHING & IPC PROTOCOL (Zero-flicker & Safe Process Isolation)
# =====================================================================
# Tuyệt đối không can thiệp WM_ACTIVATE hay SetFocus giả lập để chống chớp giật 100%

# =====================================================================
# CONSTANTS & FILTER LISTS (Giảm thiểu cấp phát bộ nhớ trong vòng lặp I/O)
# =====================================================================
BOX_DRAWING_CHARS = ('╔', '║', '╠', '╟', '╚', '═')

SKIP_CHAPTER_KEYWORDS = (
    "Đang đọc từ từ",
    "Bỏ qua giả lập đọc",
    "Lưu Xong [Chương",
    "Lưu Xong [Chapter",
    "Điều hướng vào Chương",
)

IGNORE_STDERR_KEYWORDS = (
    "pkg_resources is deprecated",
    "qt.multimedia.ffmpeg",
    "qt.text.font.db",
    "OpenType support missing",
    "ffmpeg version",
    "built with gcc",
    "configuration: --",
    "libavutil",
    "libavcodec",
    "libavformat",
    "libavdevice",
    "libavfilter",
    "libswscale",
    "libswresample",
    "libpostproc",
    "UserWarning",
    "DeprecationWarning",
    "DirectWrite",
    "QWindowsWindow",
    "GoogleDriveFS",
    "ctxmenu.cc",
    "InitGoogle()",
    "shell_ipc_client",
    "Source Location Trace"
)

# Tập hợp lưu giữ tham chiếu các QProcess đang thoát ngầm để chống lỗi "Destroyed while process is still running"
_TERMINATING_PROCESSES = set()

# Bảng cấu hình công cụ: (module_name, class_name, is_heavy_render)
TOOL_CONFIGS = {
    "TruyenScraperApp": ("toolcaotruyen", "TruyenScraperApp", False),
    "SangTacVietApp": ("toolcaotruyenSTV", "TruyenScraperApp", False),
    "DichTruyenApp": ("tooldichtruyen", "DichTruyenApp", False),
    "TextCleanerApp": ("toolsualoi", "TextCleanerApp", False),
    "UltimateWorkflowGUI": ("toolxuatamthanh", "UltimateWorkflowGUI", False),  # Render audio Hybrid (giữ False để tránh Win 11 EcoQoS bóp xung CPU trợ lực)
    "AdvancedBatchUI": ("toolxuatvideo", "AdvancedBatchUI", False),         # Render video nặng (FFmpeg / GPU - giữ False để không ép --low-priority gây tụt xung Win 11)
    "TestVoiceApp": ("toolthugiongnoi", "TestVoiceApp", False),
    "CapCutToolApp": ("tooldondulieuedit", "CapCutToolApp", False),
    "GeminiRemoverApp": ("toolxoalogogemini", "GeminiRemoverGUI", False),  # Xóa logo Gemini (Ảnh AI - Tự nhiên, hòa trộn môi trường)
    "GeminiRemoverGUI": ("toolxoalogogemini", "GeminiRemoverGUI", False),  # Alias tương thích ngược
    "VideoBgEditorApp": ("tooleditvideo", "VideoBgEditorApp", False),       # Biên tập video nền & text typography (Pure RAM)
    "EditVideoApp": ("tooleditvideo", "VideoBgEditorApp", False),           # Alias tương thích
    "QuanLyTruyenApp": ("toolquanlytruyen", "QuanLyTruyenApp", False),      # Quản lý kịch bản truyện và YouTube
}

def run_hosted_tool(module_name: str, class_name: str, low_priority: bool = False):
    """
    Host runner chạy một công cụ con trong một tiến trình độc lập (Process Isolation).
    Tích hợp trực tiếp trong AudioYT.py, không cần qua file trung gian.
    """
    os.environ["AUDIOYT_HOSTED"] = "1"
    os.environ["QT_LOGGING_RULES"] = "qt.text.font.db=false;qt.text.font.db.warning=false;*.debug=false"

    # Cấu hình UTF-8 và line-buffering tức thời cho tiến trình con
    if hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
            sys.stderr.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
        except Exception:
            pass

    # Đặt độ ưu tiên CPU thấp hơn nếu là tác vụ render nặng
    if low_priority:
        try:
            p = psutil.Process(os.getpid())
            p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
            print(f"[ToolHost] Da dat Priority = BELOW_NORMAL cho {module_name} (PID: {os.getpid()})", flush=True)
        except Exception as e:
            print(f"[ToolHost] Khong the dat Priority: {e}", flush=True)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    # Tắt quitOnLastWindowClosed để tránh tiến trình con tự động tắt khi đóng Popup Completer, Combobox hay Dialog
    app.setQuitOnLastWindowClosed(False)

    try:
        from core.utils import install_popup_auto_center
        install_popup_auto_center()
    except Exception:
        pass

    try:
        mod = importlib.import_module(module_name)
        tool_cls = getattr(mod, class_name)
    except Exception as e:
        print(f"ERROR_IMPORT:{e}", flush=True)
        import traceback
        traceback.print_exc()
        sys.exit(1)

    try:
        tool_window = tool_cls()

        # Bỏ viền và thanh tiêu đề OS để nhúng vừa vặn vào Tab
        tool_window.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        tool_window.show()
        tool_window.activateWindow()
        tool_window.raise_()
        tool_window.setFocus()

        # In HWND để Launcher bắt được và nhúng ngay lập tức
        hwnd = int(tool_window.winId())
        print(f"TOOL_HWND:{hwnd}", flush=True)

        class ChildAppFocusManager(QObject):
            """
            Quản lý và ghi nhớ widget nhập liệu đang thao tác trong tiến trình con.
            Khi chuyển đổi giữa các Tab và click chuột quay lại, tự động phục hồi focus
            vào đúng ô đang gõ dở hoặc ô nhập liệu đầu tiên.
            """
            def __init__(self, main_win):
                super().__init__()
                self.main_win = main_win
                self.last_focused_widget = None

            def eventFilter(self, obj, event):
                try:
                    if event.type() in (QEvent.Type.FocusIn, QEvent.Type.MouseButtonPress):
                        target = obj
                        if isinstance(target, QAbstractSpinBox):
                            target = target.lineEdit()
                        elif isinstance(target, QComboBox) and target.isEditable():
                            target = target.lineEdit()
                        elif not isinstance(target, (QLineEdit, QTextEdit, QPlainTextEdit)):
                            parent = getattr(target, 'parent', lambda: None)()
                            if isinstance(parent, (QTextEdit, QPlainTextEdit)):
                                target = parent

                        # Chỉ ghi nhớ các ô nhập văn bản thực sự và có thể chỉnh sửa (không phải ReadOnly).
                        # Bỏ qua hoàn toàn QPushButton, QFrame, QLabel, QHeaderView...
                        if isinstance(target, (QLineEdit, QTextEdit, QPlainTextEdit)):
                            if not getattr(target, 'isReadOnly', lambda: False)():
                                self.last_focused_widget = target
                except Exception:
                    pass
                return super().eventFilter(obj, event)

            def restore_focus(self):
                try:
                    # 1. Nếu có Modal Dialog (như hộp thoại xác nhận, phục hồi hàng đợi, chọn tệp):
                    # Ưu tiên kích hoạt và giữ focus cho Modal Dialog, không cướp focus
                    active_modal = QApplication.activeModalWidget()
                    if active_modal:
                        try:
                            active_modal.activateWindow()
                            fw = active_modal.focusWidget()
                            if fw and fw.isVisible() and fw.isEnabled():
                                fw.setFocus(Qt.FocusReason.OtherFocusReason)
                            else:
                                for child in active_modal.findChildren((QLineEdit, QTextEdit, QPlainTextEdit)):
                                    if child.isVisible() and child.isEnabled() and not getattr(child, 'isReadOnly', lambda: False)():
                                        child.setFocus(Qt.FocusReason.OtherFocusReason)
                                        return
                                active_modal.setFocus()
                        except Exception:
                            pass
                        return

                    # Kích hoạt cửa sổ chính của Tool con trong QApplication nội bộ để Qt bật trạng thái active và hiển thị con trỏ Caret nhấp nháy
                    try:
                        self.main_win.activateWindow()
                        self.main_win.raise_()
                    except Exception:
                        pass

                    # 2. Khôi phục lại ô nhập liệu đang thao tác dở (bảo vệ đối tượng C++ đã bị hủy)
                    target = self.last_focused_widget
                    if target is not None:
                        try:
                            if (not target.isVisible() 
                                or not target.isEnabled() 
                                or target.focusPolicy() == Qt.FocusPolicy.NoFocus
                                or getattr(target, 'isReadOnly', lambda: False)()):
                                target = None
                        except RuntimeError:
                            self.last_focused_widget = None
                            target = None

                    if target is not None:
                        target.setFocus(Qt.FocusReason.OtherFocusReason)
                        return

                    # 3. Nếu tool con có định nghĩa ô nhập liệu ưu tiên mặc định (ví dụ: ô tên truyện trong toolsualoi)
                    if hasattr(self.main_win, 'focus_default_input') and callable(self.main_win.focus_default_input):
                        try:
                            self.main_win.focus_default_input()
                            return
                        except Exception:
                            pass

                    # 4. Tự động đưa bàn phím vào ô nhập liệu có thể chỉnh sửa đầu tiên (không phải ReadOnly)
                    # Ưu tiên ô có StrongFocus hoặc TabFocus (bỏ qua ClickFocus như ô thư mục nguồn)
                    for child in self.main_win.findChildren((QLineEdit, QTextEdit, QPlainTextEdit)):
                        if child.isVisible() and child.isEnabled() and not getattr(child, 'isReadOnly', lambda: False)():
                            if child.focusPolicy() not in (Qt.FocusPolicy.NoFocus, Qt.FocusPolicy.ClickFocus):
                                child.setFocus(Qt.FocusReason.OtherFocusReason)
                                return

                    # Fallback 4b: Nếu chỉ có ô ClickFocus có thể chỉnh sửa
                    for child in self.main_win.findChildren((QLineEdit, QTextEdit, QPlainTextEdit)):
                        if child.isVisible() and child.isEnabled() and not getattr(child, 'isReadOnly', lambda: False)():
                            if child.focusPolicy() != Qt.FocusPolicy.NoFocus:
                                child.setFocus(Qt.FocusReason.OtherFocusReason)
                                return

                    self.main_win.setFocus(Qt.FocusReason.OtherFocusReason)
                except Exception:
                    pass

        focus_mgr = ChildAppFocusManager(tool_window)
        app.installEventFilter(focus_mgr)
        QTimer.singleShot(100, focus_mgr.restore_focus)

        class IPCNotifier(QObject):
            trigger_close = pyqtSignal()
            trigger_focus = pyqtSignal()

        notifier = IPCNotifier()

        def on_close_requested():
            if hasattr(tool_window, 'shutdown'):
                try: tool_window.shutdown()
                except: pass
            elif hasattr(tool_window, 'save_session'):
                try: tool_window.save_session()
                except: pass
            tool_window.closeEvent = lambda e: e.accept()
            tool_window.close()
            app.quit()

        notifier.trigger_close.connect(on_close_requested)
        notifier.trigger_focus.connect(focus_mgr.restore_focus)

        # Lắng nghe lệnh đóng và kích hoạt focus bàn phím từ Launcher qua stdin
        def stdin_listener():
            try:
                while True:
                    line = sys.stdin.readline()
                    if not line:
                        break
                    cmd = line.strip()
                    if cmd == "CMD_CLOSE":
                        notifier.trigger_close.emit()
                        return
                    elif cmd == "CMD_FOCUS":
                        notifier.trigger_focus.emit()
            except Exception:
                pass
            # Khi pipe stdin thực sự đóng (Launcher chính đóng hoặc sự cố), tiến trình con thoát an toàn,
            # ngăn chặn lỗi Win32 Orphaned HWND 0xc0000409 trong Qt6Core
            try:
                notifier.trigger_close.emit()
            except Exception:
                pass

        t = threading.Thread(target=stdin_listener, daemon=True)
        t.start()

        # Watchdog kiểm tra định kỳ Launcher cha còn sống hay không (chống Orphaned HWND 0xc0000409)
        def parent_watchdog():
            import time
            ppid = os.getppid()
            while True:
                time.sleep(1.0)
                try:
                    if not psutil.pid_exists(ppid):
                        notifier.trigger_close.emit()
                        break
                except Exception:
                    break

        watchdog_t = threading.Thread(target=parent_watchdog, daemon=True)
        watchdog_t.start()

        sys.exit(app.exec())
    except Exception as e:
        print(f"ERROR_RUN:{e}", flush=True)
        import traceback
        traceback.print_exc()
        sys.exit(2)


# =====================================================================
# CẤU TRÚC DỮ LIỆU DXGI & PDH CHO WINDOWS
# =====================================================================
try:
    dxgi = ctypes.windll.dxgi
    pdh = ctypes.windll.pdh
except Exception:
    dxgi = None
    pdh = None

class LUID(ctypes.Structure):
    _fields_ = [('LowPart', wintypes.DWORD), ('HighPart', wintypes.LONG)]

class DXGI_ADAPTER_DESC(ctypes.Structure):
    _fields_ = [
        ('Description', wintypes.WCHAR * 128),
        ('VendorId', wintypes.UINT),
        ('DeviceId', wintypes.UINT),
        ('SubSysId', wintypes.UINT),
        ('Revision', wintypes.UINT),
        ('DedicatedVideoMemory', ctypes.c_size_t),
        ('DedicatedSystemMemory', ctypes.c_size_t),
        ('SharedSystemMemory', ctypes.c_size_t),
        ('AdapterLuid', LUID),
    ]

class GUID(ctypes.Structure):
    _fields_ = [
        ('Data1', wintypes.DWORD),
        ('Data2', wintypes.WORD),
        ('Data3', wintypes.WORD),
        ('Data4', ctypes.c_byte * 8)
    ]

IID_IDXGIFactory1 = GUID(
    0x770aae78, 0xf26f, 0x4dba,
    (ctypes.c_byte * 8)(0xa8, 0x29, 0x25, 0x3c, 0x83, 0xd1, 0xb3, 0x87)
)

class PDH_FMT_COUNTERVALUE_DOUBLE(ctypes.Structure):
    _fields_ = [('CStatus', wintypes.DWORD), ('dummy', wintypes.DWORD), ('doubleValue', ctypes.c_double)]

class PDH_FMT_COUNTERVALUE_ITEM(ctypes.Structure):
    # Dùng c_void_p thay vì LPCWSTR để ngăn ctypes tự động dereference con trỏ không an toàn,
    # chống triệt để lỗi Access Violation 0xc0000005 khi hệ thống tải nặng hoặc vùng nhớ PDH biến động.
    _fields_ = [('szName', ctypes.c_void_p), ('FmtValue', PDH_FMT_COUNTERVALUE_DOUBLE)]

class NVMLMemory(ctypes.Structure):
    _fields_ = [('total', ctypes.c_ulonglong), ('free', ctypes.c_ulonglong), ('used', ctypes.c_ulonglong)]

class NVMLUtilization(ctypes.Structure):
    _fields_ = [('gpu', ctypes.c_uint), ('memory', ctypes.c_uint)]


# =====================================================================
# SYSTEM MONITOR WORKER (Background Thread - Zero Micro-Stutter)
# =====================================================================
class SystemMonitorWorker(QThread):
    """
    Luồng chạy ngầm thu thập tài nguyên hệ thống cực nhanh (< 2ms):
    - CPU, RAM, DISK (psutil)
    - Dedicated GPU (dGPU NVIDIA / AMD): % Tải, Nhiệt độ (°C), VRAM (Dung lượng & %)
    - Integrated GPU (iGPU Intel Iris Xe / AMD Radeon): % Tải 3D Engine qua PDH / DXGI
    """
    stats_updated = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = True
        self.adapters = []
        self.dgpu = None
        self.igpu = None

        # Khởi tạo NVML (NVIDIA C API tốc độ cao)
        self.nvml = None
        self.nvml_handle = None
        self._init_nvml()

        # Nhận diện các card đồ họa (dGPU & iGPU) qua DirectX DXGI
        self._detect_gpu_adapters()

        # Khởi tạo Windows PDH query đo iGPU
        self.h_query = wintypes.HANDLE()
        self.h_counter = wintypes.HANDLE()
        self.pdh_ready = False
        self._init_pdh()

    def _init_nvml(self):
        for p in [r'C:\Windows\System32\nvml.dll', r'C:\Program Files\NVIDIA Corporation\NVSMI\nvml.dll']:
            if os.path.exists(p):
                try:
                    lib = ctypes.CDLL(p)
                    if lib.nvmlInit_v2() == 0:
                        self.nvml = lib
                        h = ctypes.c_void_p()
                        if self.nvml.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(h)) == 0:
                            self.nvml_handle = h
                        break
                except Exception:
                    pass

    def _detect_gpu_adapters(self):
        if not dxgi:
            return
        try:
            pFactory = ctypes.c_void_p()
            if dxgi.CreateDXGIFactory1(ctypes.byref(IID_IDXGIFactory1), ctypes.byref(pFactory)) == 0:
                vtable = ctypes.cast(pFactory.value, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
                EnumAdapters1 = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p))(vtable[12])
                Release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtable[2])

                i = 0
                while True:
                    pAdapter = ctypes.c_void_p()
                    if EnumAdapters1(pFactory, i, ctypes.byref(pAdapter)) != 0:
                        break
                    avtable = ctypes.cast(pAdapter.value, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
                    GetDesc1_fn = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(DXGI_ADAPTER_DESC))(avtable[10])
                    desc = DXGI_ADAPTER_DESC()
                    GetDesc1_fn(pAdapter, ctypes.byref(desc))

                    # Bỏ qua card ảo Microsoft Basic Render Driver
                    if desc.VendorId != 0x1414:
                        luid_str = f"0x{desc.AdapterLuid.HighPart:08x}_0x{desc.AdapterLuid.LowPart:08x}".lower()
                        is_nvidia = (desc.VendorId == 0x10DE)
                        is_intel = (desc.VendorId == 0x8086)
                        is_amd = (desc.VendorId == 0x1002)
                        is_igpu = (is_intel and desc.DedicatedVideoMemory < 2 * 1024**3) or (desc.DedicatedVideoMemory < 1024**3 and not is_nvidia)
                        self.adapters.append({
                            'index': i,
                            'name': str(desc.Description).strip(),
                            'vendor_id': desc.VendorId,
                            'vram_total_gb': desc.DedicatedVideoMemory / (1024**3),
                            'luid': luid_str,
                            'is_igpu': is_igpu,
                            'is_nvidia': is_nvidia
                        })
                    ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(avtable[2])(pAdapter)
                    i += 1
                Release(pFactory)

            self.dgpu = next((a for a in self.adapters if not a['is_igpu']), None)
            self.igpu = next((a for a in self.adapters if a['is_igpu']), None)
        except Exception:
            pass

    def _init_pdh(self):
        if not pdh or not self.igpu:
            return
        try:
            if pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.h_query)) == 0:
                if pdh.PdhAddEnglishCounterW(self.h_query, r"\GPU Engine(*_engtype_3D)\Utilization Percentage", 0, ctypes.byref(self.h_counter)) == 0:
                    pdh.PdhCollectQueryData(self.h_query)
                    self.pdh_ready = True
        except Exception:
            pass

    def _read_gpu_metrics(self):
        gpu_pct = 0
        gpu_temp = 0
        vram_used_gb = 0.0
        vram_total_gb = self.dgpu['vram_total_gb'] if self.dgpu else 0.0
        vram_pct = 0
        gpu_name = self.dgpu['name'] if self.dgpu else "GPU"

        # 1. dGPU qua NVML C API
        if self.nvml and self.nvml_handle:
            try:
                util = NVMLUtilization()
                if self.nvml.nvmlDeviceGetUtilizationRates(self.nvml_handle, ctypes.byref(util)) == 0:
                    gpu_pct = int(util.gpu)

                temp = ctypes.c_uint()
                if self.nvml.nvmlDeviceGetTemperature(self.nvml_handle, 0, ctypes.byref(temp)) == 0:
                    gpu_temp = int(temp.value)

                mem = NVMLMemory()
                if self.nvml.nvmlDeviceGetMemoryInfo(self.nvml_handle, ctypes.byref(mem)) == 0:
                    vram_used_gb = mem.used / (1024**3)
                    vram_total_gb = mem.total / (1024**3)
                    if vram_total_gb > 0:
                        vram_pct = int((vram_used_gb / vram_total_gb) * 100)
            except Exception:
                pass
        else:
            try:
                import GPUtil
                gpus = GPUtil.getGPUs()
                if gpus:
                    g = gpus[0]
                    gpu_pct = int(g.load * 100)
                    gpu_temp = int(g.temperature)
                    vram_used_gb = g.memoryUsed / 1024.0
                    vram_total_gb = g.memoryTotal / 1024.0
                    vram_pct = int(g.memoryUtil * 100)
                    gpu_name = g.name
            except Exception:
                pass

        # 2. iGPU qua Windows PDH (Đo an toàn chống triệt để crash Access Violation 0xc0000005)
        igpu_pct = 0
        igpu_name = self.igpu['name'] if self.igpu else "iGPU"
        if self.pdh_ready and self.igpu:
            try:
                pdh.PdhCollectQueryData(self.h_query)
                buf_size = wintypes.DWORD(0)
                item_count = wintypes.DWORD(0)
                pdh.PdhGetFormattedCounterArrayW(self.h_counter, 0x00000200, ctypes.byref(buf_size), ctypes.byref(item_count), None)
                if buf_size.value > 0:
                    # Thêm đệm 4096 bytes để chống xung đột khi các engine GPU động xuất hiện/mất đi giữa 2 lệnh gọi
                    alloc_size = buf_size.value + 4096
                    alloc_buf_size = wintypes.DWORD(alloc_size)
                    buffer = (ctypes.c_byte * alloc_size)()
                    if pdh.PdhGetFormattedCounterArrayW(self.h_counter, 0x00000200, ctypes.byref(alloc_buf_size), ctypes.byref(item_count), buffer) == 0:
                        item_size = ctypes.sizeof(PDH_FMT_COUNTERVALUE_ITEM)
                        max_items = alloc_buf_size.value // item_size
                        valid_items = min(item_count.value, max_items)
                        buf_addr = ctypes.addressof(buffer)
                        buf_end = buf_addr + alloc_buf_size.value

                        items = ctypes.cast(buffer, ctypes.POINTER(PDH_FMT_COUNTERVALUE_ITEM))
                        target_luid = self.igpu['luid']
                        total_load = 0.0
                        for idx in range(valid_items):
                            try:
                                ptr = items[idx].szName
                                # Kiểm tra con trỏ nghiêm ngặt: khác NULL và nằm trọn trong buffer được cấp phát
                                if not ptr or not (buf_addr <= ptr < buf_end):
                                    continue
                                name = ctypes.wstring_at(ptr).lower()
                                if target_luid in name:
                                    val = items[idx].FmtValue.doubleValue
                                    if 0.0 <= val <= 100.0:
                                        total_load += val
                            except Exception:
                                continue
                        igpu_pct = min(100, int(total_load))
            except Exception:
                pass

        return {
            'gpu_pct': gpu_pct,
            'gpu_temp': gpu_temp,
            'vram_used_gb': vram_used_gb,
            'vram_total_gb': vram_total_gb,
            'vram_pct': vram_pct,
            'gpu_name': gpu_name,
            'igpu_pct': igpu_pct,
            'igpu_name': igpu_name,
            'has_igpu': (self.igpu is not None)
        }

    def _read_disk_metrics(self):
        """Thu thập dung lượng của TẤT CẢ các ổ đĩa cố định trên máy (C:, D:, E:, ...)"""
        app_drive = os.path.splitdrive(BASE_DIR)[0].upper()
        if not app_drive.endswith('\\'):
            app_drive += '\\'

        drives = []
        total_used = 0
        total_size = 0
        total_free = 0

        try:
            partitions = psutil.disk_partitions(all=False)
            for p in partitions:
                if 'cdrom' in p.opts or not p.fstype:
                    continue
                try:
                    u = psutil.disk_usage(p.mountpoint)
                    used_gb = u.used / (1024**3)
                    total_gb = u.total / (1024**3)
                    free_gb = u.free / (1024**3)
                    pct = u.percent
                    is_app = p.mountpoint.upper().startswith(app_drive.upper())

                    drives.append({
                        'mount': p.mountpoint,
                        'device': p.device,
                        'fstype': p.fstype,
                        'used_gb': used_gb,
                        'total_gb': total_gb,
                        'free_gb': free_gb,
                        'percent': pct,
                        'is_app': is_app
                    })
                    total_used += u.used
                    total_size += u.total
                    total_free += u.free
                except Exception:
                    pass
        except Exception:
            pass

        if not drives:
            try:
                disk = psutil.disk_usage(app_drive)
                used_gb = disk.used / (1024**3)
                total_gb = disk.total / (1024**3)
                free_gb = disk.free / (1024**3)
                pct = disk.percent
                drives.append({
                    'mount': app_drive,
                    'device': app_drive,
                    'fstype': 'NTFS',
                    'used_gb': used_gb,
                    'total_gb': total_gb,
                    'free_gb': free_gb,
                    'percent': pct,
                    'is_app': True
                })
                total_used = disk.used
                total_size = disk.total
                total_free = disk.free
            except Exception:
                total_used, total_size, total_free = 0, 1024**3, 1024**3

        total_used_gb = total_used / (1024**3)
        total_size_gb = total_size / (1024**3)
        total_free_gb = total_free / (1024**3)
        total_pct = (total_used / total_size * 100) if total_size > 0 else 0.0

        return {
            'disk_used': total_used_gb,
            'disk_total': total_size_gb,
            'disk_free': total_free_gb,
            'disk_pct': total_pct,
            'disk_drives': drives
        }

    def run(self):
        try:
            psutil.cpu_percent()
        except Exception:
            pass

        while self._running:
            try:
                cpu = psutil.cpu_percent()
                ram = psutil.virtual_memory()
                ram_used = ram.used / (1024**3)
                ram_total = ram.total / (1024**3)
                ram_pct = ram.percent

                disk_data = self._read_disk_metrics()
                gpu_data = self._read_gpu_metrics()

                data = {
                    'cpu': cpu,
                    'ram_used': ram_used,
                    'ram_total': ram_total,
                    'ram_pct': ram_pct,
                    'disk_used': disk_data['disk_used'],
                    'disk_total': disk_data['disk_total'],
                    'disk_free': disk_data.get('disk_free', 0.0),
                    'disk_pct': disk_data['disk_pct'],
                    'disk_drives': disk_data.get('disk_drives', []),
                    'gpu_pct': gpu_data['gpu_pct'],
                    'gpu_temp': gpu_data['gpu_temp'],
                    'vram_used_gb': gpu_data['vram_used_gb'],
                    'vram_total_gb': gpu_data['vram_total_gb'],
                    'vram_pct': gpu_data['vram_pct'],
                    'gpu_name': gpu_data['gpu_name'],
                    'igpu_pct': gpu_data['igpu_pct'],
                    'igpu_name': gpu_data['igpu_name'],
                    'has_igpu': gpu_data['has_igpu']
                }

                if self._running:
                    self.stats_updated.emit(data)
            except Exception:
                pass

            for _ in range(15):
                if not self._running:
                    break
                self.msleep(100)

    def stop(self):
        self._running = False
        # Chờ luồng worker dừng an toàn trước khi đóng handle PDH / NVML,
        # ngăn chặn triệt để race condition gây Access Violation giữa luồng chính và luồng giám sát
        self.wait(500)
        if self.isRunning():
            self.terminate()
            self.wait(100)
        if self.pdh_ready and pdh:
            try:
                pdh.PdhCloseQuery(self.h_query)
            except Exception:
                pass
        if self.nvml:
            try:
                self.nvml.nvmlShutdown()
            except Exception:
                pass


class ToolTipFilter(QObject):
    """Hiển thị Tooltip khi Sidebar bị thu gọn"""
    def __init__(self, tooltip_text, parent=None):
        super().__init__(parent)
        self.tooltip_text = tooltip_text
        self.parent_widget = parent
        if parent:
            parent.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Enter:
            if getattr(obj.window(), 'is_expanded', True) is False:
                QToolTip.showText(QCursor.pos(), self.tooltip_text, obj)
        elif event.type() == QEvent.Type.Leave:
            QToolTip.hideText()
        return super().eventFilter(obj, event)


class ChildMouseFocusFilter(QObject):
    """
    Bộ lọc sự kiện an toàn cho Tab Container.
    Khi người dùng click chuột (MouseButtonPress) vào vùng container của tab con,
    đảm bảo Win32 focus và bàn phím được chuyển giao ngay lập tức một cách Idempotent.
    Tuyệt đối không can thiệp MouseButtonRelease để loại bỏ 100% hiện tượng chớp giật (Zero-flicker).
    """
    def __init__(self, tab_container=None, parent=None):
        super().__init__(parent)
        self.tab_container = tab_container

    def eventFilter(self, obj, event):
        try:
            if event.type() == QEvent.Type.MouseButtonPress:
                if self.tab_container and hasattr(self.tab_container, 'activate_tab_focus'):
                    self.tab_container.activate_tab_focus()
        except Exception:
            pass
        return super().eventFilter(obj, event)


class IsolatedTabContainer(QWidget):
    """
    Vỏ bọc tiến trình độc lập cho từng Tab trong Launcher.
    - Chạy công cụ con trong một QProcess riêng biệt (Khóa GIL riêng, RAM/VRAM riêng).
    - Nhúng cửa sổ bằng QWindow.fromWinId + QWidget.createWindowContainer.
    - Tự động bắt sự cố nếu tiến trình con văng và cho phép Khởi động lại tab ngay lập tức.
    - Khởi tạo & Dọn dẹp bất đồng bộ (Async Zero-Blocking) giúp chuyển và đóng tab cực mượt.
    """
    def __init__(self, tab_id, title, module_name, class_name, is_heavy=False, on_close_callback=None, parent_launcher=None):
        super().__init__()
        self.tab_id = tab_id
        self.title = title
        self.module_name = module_name
        self.class_name = class_name
        self.is_heavy = is_heavy
        self.on_close_callback = on_close_callback
        self.parent_launcher = parent_launcher

        self.process = None
        self.container_widget = None
        self.child_hwnd = None
        self._attached_child_thread = None
        self.is_closing = False
        self.is_switching = False

        # Bộ đệm luồng I/O chống vỡ gói tin IPC
        self._stdout_buf = ""
        self._stderr_buf = ""

        self.main_layout = QStackedLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)

        # 1. Widget Loading
        self.loading_widget = self._create_loading_widget()
        self.main_layout.addWidget(self.loading_widget)

        # 2. Widget Host chứa cửa sổ nhúng
        self.host_widget = QWidget()
        self.host_layout = QVBoxLayout(self.host_widget)
        self.host_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.addWidget(self.host_widget)

        # 3. Widget Báo cáo sự cố khi tab văng
        self.crash_widget = self._create_crash_widget()
        self.main_layout.addWidget(self.crash_widget)

        # Khởi động tiến trình con bất đồng bộ
        self.start_process()

    def _create_loading_widget(self):
        w = QWidget()
        w.setStyleSheet("background-color: #0d0e12;")
        l = QVBoxLayout(w)
        l.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.setSpacing(12)

        lbl_icon = QLabel("🚀" if self.is_heavy else "⚡")
        lbl_icon.setFont(QFont("Segoe UI Emoji", 36))
        lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(lbl_icon)

        self.lbl_loading_title = QLabel(f"Đang khởi tạo {self.title}...")
        self.lbl_loading_title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        self.lbl_loading_title.setStyleSheet("color: #f8fafc;")
        self.lbl_loading_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(self.lbl_loading_title)

        lbl_sub = QLabel("Tiến trình độc lập (Process Isolation) — Chống lag và chống văng hệ thống")
        lbl_sub.setFont(QFont("Segoe UI", 9))
        lbl_sub.setStyleSheet("color: #94a3b8;")
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(lbl_sub)

        return w

    def _create_crash_widget(self):
        w = QWidget()
        w.setStyleSheet("background-color: #14151e;")
        l = QVBoxLayout(w)
        l.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.setSpacing(16)

        lbl_icon = QLabel("⚠️")
        lbl_icon.setFont(QFont("Segoe UI Emoji", 42))
        lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(lbl_icon)

        self.lbl_crash_title = QLabel(f"Công cụ {self.title} đã gặp sự cố!")
        self.lbl_crash_title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self.lbl_crash_title.setStyleSheet("color: #f87171;")
        self.lbl_crash_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(self.lbl_crash_title)

        self.lbl_crash_desc = QLabel(
            "Tiến trình con này đã dừng lại.\n"
            "Nhờ cơ chế bọc riêng (Process Isolation), AudioYT Launcher và các Tab khác\n"
            "vẫn HOẠT ĐỘNG AN TOÀN 100%, không bị ảnh hưởng hay văng dây chuyền!"
        )
        self.lbl_crash_desc.setFont(QFont("Segoe UI", 10))
        self.lbl_crash_desc.setStyleSheet("color: #cbd5e1; line-height: 150%;")
        self.lbl_crash_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l.addWidget(self.lbl_crash_desc)

        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_layout.setSpacing(15)

        btn_restart = QPushButton("🔄 KHỞI ĐỘNG LẠI TAB NÀY")
        btn_restart.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_restart.setStyleSheet("""
            QPushButton { 
                background-color: #0284c7; color: #FFFFFF; font-weight: bold; 
                padding: 10px 22px; border-radius: 6px; font-size: 9pt;
            }
            QPushButton:hover { background-color: #0369a1; }
        """)
        btn_restart.clicked.connect(self.start_process)
        btn_layout.addWidget(btn_restart)

        if self.on_close_callback:
            btn_close = QPushButton("✕ ĐÓNG TAB")
            btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_close.setStyleSheet("""
                QPushButton { 
                    background-color: #1e293b; color: #FFFFFF; font-weight: bold; 
                    padding: 10px 18px; border-radius: 6px; font-size: 9pt;
                    border: 1px solid #334155;
                }
                QPushButton:hover { background-color: #ef4444; border-color: #ef4444; }
            """)
            btn_close.clicked.connect(self.on_close_callback)
            btn_layout.addWidget(btn_close)

        l.addLayout(btn_layout)
        return w

    def start_process(self):
        """Khởi động tiến trình con hoàn toàn bất đồng bộ (Zero-blocking)"""
        self.close_process()
        self.is_closing = False
        self._stdout_buf = ""
        self._stderr_buf = ""

        self.lbl_loading_title.setText(f"Đang khởi tạo {self.title}...")
        self.main_layout.setCurrentWidget(self.loading_widget)

        self.process = QProcess(self)

        # Đảm bảo môi trường unbuffered và utf-8 để mọi log hiển thị ngay lập tức lên Terminal
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONUNBUFFERED", "1")
        env.insert("PYTHONIOENCODING", "utf-8")
        env.insert("QT_LOGGING_RULES", "qt.text.font.db=false;qt.text.font.db.warning=false;*.debug=false")
        self.process.setProcessEnvironment(env)

        self.process.readyReadStandardOutput.connect(self._on_stdout)
        self.process.readyReadStandardError.connect(self._on_stderr)
        self.process.started.connect(self._on_started)
        self.process.finished.connect(self._on_finished)
        self.process.errorOccurred.connect(self._on_process_error)

        # Chạy trực tiếp chính AudioYT.py với cờ --host-tool (không cần file trung gian)
        main_script = os.path.join(BASE_DIR, "AudioYT.py")
        args = ["-u", main_script, "--host-tool", "--module", self.module_name, "--cls", self.class_name]
        if self.is_heavy:
            args.append("--low-priority")

        # Khởi chạy non-blocking, GUI phản hồi tức thì 100%
        self.process.start(sys.executable, args)

    def _on_started(self):
        if self.process:
            print(f"🚀 [KHỞI CHẠY] Tab [{self.title}] (PID: {self.process.processId()})", flush=True)

    def _on_process_error(self, error):
        if not self.is_closing:
            print(f"⚠️ [{self.title}] Lỗi tiến trình QProcess: {error}", flush=True)

    def _on_stdout(self):
        if not self.process:
            return
        try:
            raw = self.process.readAllStandardOutput().data().decode("utf-8", errors="replace")
        except Exception:
            return

        self._stdout_buf += raw
        if "\n" not in self._stdout_buf:
            return

        lines = self._stdout_buf.split("\n")
        self._stdout_buf = lines.pop()  # Giữ lại mẩu dòng chưa hoàn chỉnh

        # Giới hạn xử lý tối đa 50 dòng mỗi chu kỳ để tránh nghẽn Main UI Thread khi log dội về quá nhanh
        if len(lines) > 50:
            important = [l for l in lines if l.strip().startswith(("TOOL_HWND:", "CMD_SWITCH_TOOL:", "ERROR_"))]
            lines = lines[-20:] + important

        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("TOOL_HWND:"):
                try:
                    hwnd = int(line.split(":")[1])
                    self._embed_window(hwnd)
                except Exception as e:
                    print(f"⚠️ [{self.title}] Lỗi chuyển đổi cửa sổ: {e}")
            elif line.startswith("CMD_SWITCH_TOOL:"):
                target_app = line.split(":", 1)[1].strip()
                self._handle_switch_tool(target_app)
            elif line.startswith("ERROR_"):
                print(f"❌ [{self.title}] Lỗi: {line[6:]}")
            elif "Da dat Priority = BELOW_NORMAL" in line or "[TỐI ƯU]" in line:
                print(f"⚡ [TỐI ƯU] Tab [{self.title}] đã bật chế độ ưu tiên thấp (chống giật lag khi render).")
            elif any(line.startswith(c) for c in BOX_DRAWING_CHARS):
                print(line)
            else:
                # Ẩn các log lặp lại từng chương để Terminal gọn gàng
                if any(k in line for k in SKIP_CHAPTER_KEYWORDS):
                    continue
                print(f"[{self.title}] {line}")

    def _handle_switch_tool(self, target_app):
        self.is_switching = True
        target_name = "Sáng Tác Việt" if target_app == "SangTacVietApp" else "Cào Truyện Chung"
        print(f"🔄 [{self.title}] Đang chuyển đổi sang Tool {target_name}...", flush=True)

        if target_app == "SangTacVietApp":
            self.module_name = "toolcaotruyenSTV"
            self.class_name = "TruyenScraperApp"
            self.is_heavy = False
            if "STV" not in self.title:
                self.title = self.title.replace("Cào Truyện", "Cào STV")
        elif target_app == "TruyenScraperApp":
            self.module_name = "toolcaotruyen"
            self.class_name = "TruyenScraperApp"
            self.is_heavy = False
            self.title = self.title.replace("Cào STV", "Cào Truyện")

        if self.parent_launcher and hasattr(self.parent_launcher, 'tabs'):
            idx = self.parent_launcher.tabs.indexOf(self)
            if idx != -1:
                self.parent_launcher.tabs.setTabText(idx, self.title)

        self.lbl_loading_title.setText(f"Đang chuyển sang {self.title}...")
        self.main_layout.setCurrentWidget(self.loading_widget)

    def _on_stderr(self):
        if not self.process:
            return
        try:
            raw = self.process.readAllStandardError().data().decode("utf-8", errors="replace")
        except Exception:
            return

        self._stderr_buf += raw
        if "\n" not in self._stderr_buf:
            return

        lines = self._stderr_buf.split("\n")
        self._stderr_buf = lines.pop()

        if len(lines) > 30:
            lines = lines[-20:]

        for line in lines:
            line = line.strip()
            if not line:
                continue
            if any(k in line for k in IGNORE_STDERR_KEYWORDS):
                continue
            print(f"⚠️ [{self.title}] {line}")

    def _embed_window(self, hwnd):
        self.child_hwnd = hwnd
        if self.container_widget:
            self.host_layout.removeWidget(self.container_widget)
            self.container_widget.deleteLater()
            self.container_widget = None

        self.child_qwindow = QWindow.fromWinId(hwnd)
        self.container_widget = QWidget.createWindowContainer(self.child_qwindow, self.host_widget)
        self.container_widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._mouse_filter = ChildMouseFocusFilter(self, self.container_widget)
        self.container_widget.installEventFilter(self._mouse_filter)
        self.host_layout.addWidget(self.container_widget)

        self.main_layout.setCurrentWidget(self.host_widget)

        # Kích hoạt bàn phím một lần khi vừa nạp xong tab và sau khi layout hoàn tất
        self.activate_tab_focus()
        def safe_initial_focus(w_self=self):
            try:
                import sip
                if not sip.isdeleted(w_self) and not getattr(w_self, 'is_closing', False):
                    w_self.activate_tab_focus()
            except Exception:
                pass
        QTimer.singleShot(120, safe_initial_focus)
        print(f"✅ [{self.title}] Giao diện đã sẵn sàng hoạt động.", flush=True)

    def attach_input_queue(self):
        """
        Gắn Dynamic Scoped Win32 Input Queue giữa GUI thread của Launcher và tiến trình con.
        Chỉ gắn cho duy nhất Tab đang active để chia sẻ trạng thái bàn phím/focus Win32,
        tránh bị Windows thu hồi Focus khi nhúng cửa sổ WS_CHILD.
        """
        if not self.child_hwnd:
            return
        try:
            if not user32 or not kernel32:
                return
            child_h = int(self.child_hwnd)
            parent_tid = kernel32.GetCurrentThreadId()
            child_tid = user32.GetWindowThreadProcessId(child_h, None)
            if child_tid and child_tid != parent_tid:
                if self._attached_child_thread != child_tid:
                    if self._attached_child_thread:
                        user32.AttachThreadInput(self._attached_child_thread, parent_tid, False)
                    res = user32.AttachThreadInput(child_tid, parent_tid, True)
                    if res:
                        self._attached_child_thread = child_tid
        except Exception:
            pass

    def detach_input_queue(self):
        """
        Ngắt kết nối Win32 Input Queue khi chuyển tab khác, quay về Dashboard hoặc đóng tab.
        Ngăn chặn hoàn toàn hiện tượng lag/đơ Sidebar khi tab nền chạy tác vụ nặng.
        """
        if self._attached_child_thread:
            try:
                if user32 and kernel32:
                    parent_tid = kernel32.GetCurrentThreadId()
                    user32.AttachThreadInput(self._attached_child_thread, parent_tid, False)
            except Exception:
                pass
            finally:
                self._attached_child_thread = None

    def activate_tab_focus(self):
        """
        Kích hoạt bàn phím vào Tab con (Zero-blocking & Zero-flicker):
        1. Gắn Dynamic Scoped Win32 Input Queue
        2. Chuyển giao Win32 OS Focus một cách Idempotent (chỉ gọi khi Win32 Focus chưa thuộc về child thread / child_hwnd)
        3. Đưa focus của Container vào cửa sổ con
        4. Yêu cầu QWindow nhận active
        5. Gửi lệnh IPC CMD_FOCUS qua stdin để tiến trình con khôi phục bàn phím và con trỏ
        """
        try:
            import sip
            if sip.isdeleted(self):
                return
        except Exception:
            pass

        if getattr(self, 'is_closing', False):
            return

        # 1. Gắn Scoped Win32 Input Queue
        self.attach_input_queue()

        # 2. Chuyển giao Win32 OS Focus một cách Idempotent
        if getattr(self, 'child_hwnd', None) and user32:
            try:
                child_h = int(self.child_hwnd)
                if user32.IsWindow(child_h):
                    cur_focus = user32.GetFocus()
                    if cur_focus != child_h:
                        child_tid = user32.GetWindowThreadProcessId(child_h, None)
                        cur_tid = user32.GetWindowThreadProcessId(cur_focus, None) if cur_focus else 0
                        # Chỉ gán SetFocus nếu focus chưa thuộc về bất kỳ cửa sổ nào của child thread (ví dụ Modal Dialog)
                        if not cur_focus or cur_tid != child_tid:
                            user32.SetFocus(child_h)
            except Exception:
                pass

        # 3. Kích hoạt Qt Container Widget
        if self.container_widget:
            try:
                import sip
                if not sip.isdeleted(self.container_widget):
                    self.container_widget.setFocus(Qt.FocusReason.MouseFocusReason)
            except Exception:
                pass

        # 4. Yêu cầu QWindow nhận active
        if hasattr(self, 'child_qwindow') and self.child_qwindow:
            try:
                import sip
                if not sip.isdeleted(self.child_qwindow):
                    self.child_qwindow.requestActivate()
            except Exception:
                pass

        # 5. Gửi lệnh IPC CMD_FOCUS qua stdin để tiến trình con khôi phục bàn phím và con trỏ
        if self.process:
            try:
                import sip
                if not sip.isdeleted(self.process) and self.process.state() == QProcess.ProcessState.Running:
                    self.process.write(b"CMD_FOCUS\n")
                    self.process.waitForBytesWritten(50)
            except Exception:
                pass

    def _activate_child_focus(self):
        """Alias tương thích ngược"""
        self.activate_tab_focus()

    def _on_finished(self, exit_code, exit_status):
        self.detach_input_queue()
        if self.is_closing:
            return

        # Dọn dẹp tiến trình cũ an toàn
        if self.process is not None:
            old_p = self.process
            self.process = None
            try:
                old_p.readyReadStandardOutput.disconnect()
                old_p.readyReadStandardError.disconnect()
                old_p.finished.disconnect()
            except Exception:
                pass
            old_p.deleteLater()

        if self.is_switching:
            print(f"🔄 [{self.title}] Công cụ cũ đã thoát êm ái. Đang nạp công cụ mới...", flush=True)
            self.is_switching = False
            QTimer.singleShot(60, self.start_process)
            return

        if exit_code == 0 and exit_status == QProcess.ExitStatus.NormalExit:
            print(f"ℹ️ [{self.title}] Đã dừng hoạt động an toàn.", flush=True)
            self.lbl_crash_title.setText(f"Công cụ {self.title} đã đóng.")
            self.lbl_crash_title.setStyleSheet("color: #7289DA;")
        else:
            print(f"⚠️ [SỰ CỐ] Công cụ {self.title} dừng đột ngột (Mã lỗi: {exit_code}).", flush=True)
            self.lbl_crash_title.setText(f"Công cụ {self.title} đã gặp sự cố! (Mã lỗi: {exit_code})")
            self.lbl_crash_title.setStyleSheet("color: #ED4245;")
        self.main_layout.setCurrentWidget(self.crash_widget)

    def close_process(self):
        """
        Đóng tiến trình con bất đồng bộ (Async Graceful Termination).
        Hoàn toàn không chặn UI (Zero-blocking GUI), đóng tab tức thì 0ms.
        Tách biệt QProcess khỏi widget (setParent(None)) để tránh lỗi
        'QProcess: Destroyed while process is still running' khi widget.deleteLater() chạy.
        """
        self.is_closing = True
        self.detach_input_queue()

        if self.process is not None:
            proc = self.process
            self.process = None

            try:
                proc.readyReadStandardOutput.disconnect()
                proc.readyReadStandardError.disconnect()
                proc.finished.disconnect()
            except Exception:
                pass

            # Tách biệt QProcess khỏi widget cha để không bị hủy khi tab container deleteLater()
            proc.setParent(None)

            if proc.state() != QProcess.ProcessState.NotRunning:
                _TERMINATING_PROCESSES.add(proc)

                def cleanup_proc(*args, target=proc):
                    _TERMINATING_PROCESSES.discard(target)
                    try:
                        target.deleteLater()
                    except Exception:
                        pass

                proc.finished.connect(cleanup_proc)

                # 1. Gửi tín hiệu đóng lịch sự qua stdin và đóng WriteChannel để gửi EOF
                try:
                    proc.write(b"CMD_CLOSE\n")
                    proc.closeWriteChannel()
                except Exception:
                    pass

                # 2. Tự động cưỡng chế kill sau 1.2s nếu tiến trình con bị treo hoặc không kịp thoát
                def force_kill_if_stuck(*args, target=proc):
                    try:
                        if target and target.state() != QProcess.ProcessState.NotRunning:
                            target.kill()
                    except Exception:
                        pass

                QTimer.singleShot(1200, force_kill_if_stuck)
            else:
                proc.deleteLater()


class AudioYTLauncher(QMainWindow):
    def __init__(self):
        super().__init__()

        # Ngăn Qt tự ý thoát khi có cửa sổ con hoặc dialog đóng
        QApplication.instance().setQuitOnLastWindowClosed(False)

        self.setWindowTitle("AudioYT Command Center Pro - Phát triển bởi Lâm Chu Bảo Toàn")
        self.resize(1280, 720)
        self.setStyleSheet('''
            /* Master Window */
            QMainWindow { background-color: #0d0e12; }
            QWidget#CentralHost { background-color: #0d0e12; font-family: "Segoe UI", sans-serif; font-size: 9pt; }

            /* Sidebar */
            QWidget#Sidebar { 
                background-color: #14151b; 
                border-right: 1px solid #1e2029; 
            }
            QWidget#Sidebar * { 
                background-color: transparent; 
                color: #cbd5e1; 
                font-family: "Segoe UI", sans-serif;
            }

            /* Sidebar Buttons */
            QPushButton.SidebarBtn { 
                background-color: transparent; 
                border: 1px solid transparent; 
                text-align: left; 
                padding: 8px 12px; 
                color: #94a3b8; 
                font-weight: 600; 
                font-size: 9pt; 
                border-radius: 6px;
                margin: 1px 6px;
            }
            QPushButton.SidebarBtn:hover { 
                background-color: #1c1e27; 
                border-color: #2a2d3d; 
                color: #f8fafc; 
            }

            QPushButton.SidebarBtnAccent { 
                background-color: rgba(56, 189, 248, 0.08); 
                border: 1px solid rgba(56, 189, 248, 0.22); 
                text-align: left; 
                padding: 8px 12px; 
                color: #38bdf8; 
                font-weight: bold; 
                font-size: 9pt; 
                border-radius: 6px;
                margin: 2px 6px;
            }
            QPushButton.SidebarBtnAccent:hover { 
                background-color: rgba(56, 189, 248, 0.22); 
                border-color: #38bdf8; 
                color: #ffffff; 
            }

            /* Toggle Hamburger Button */
            QPushButton#ToggleBtn {
                background-color: #181922; 
                border: 1px solid #232532; 
                border-radius: 6px; 
                color: #94a3b8; 
                font-size: 13pt; 
                font-weight: bold;
                min-width: 32px; 
                max-width: 32px; 
                min-height: 32px; 
                max-height: 32px;
            }
            QPushButton#ToggleBtn:hover { 
                background-color: #222536; 
                border-color: #38bdf8; 
                color: #38bdf8; 
            }

            /* Exit Button */
            QPushButton#ExitBtn {
                background-color: rgba(239, 68, 68, 0.08); 
                border: 1px solid rgba(239, 68, 68, 0.2); 
                color: #f87171;
                font-weight: bold; 
                padding: 7px 12px; 
                margin: 3px 6px; 
                font-size: 9pt;
                border-radius: 6px;
            }
            QPushButton#ExitBtn:hover { 
                background-color: #ef4444; 
                border-color: #ef4444; 
                color: #ffffff; 
            }

            /* System Monitor Frame */
            QWidget#SysFrame { 
                background-color: #171821; 
                border: 1px solid #232533; 
                border-radius: 8px; 
                margin: 4px 4px 6px 4px;
            }

            /* Progress Bars */
            QProgressBar.SysProg {
                border: none;
                border-radius: 2px;
                background-color: #0f1016;
                color: transparent;
                min-width: 0px;
            }
            QProgressBar.ProgCpu::chunk { background-color: #38bdf8; border-radius: 2px; }
            QProgressBar.ProgRam::chunk { background-color: #a855f7; border-radius: 2px; }
            QProgressBar.ProgDisk::chunk { background-color: #f59e0b; border-radius: 2px; }
            QProgressBar.ProgGpu::chunk { background-color: #10b981; border-radius: 2px; }
            QProgressBar.ProgVram::chunk { background-color: #06b6d4; border-radius: 2px; }
            QProgressBar.ProgIgpu::chunk { background-color: #ec4899; border-radius: 2px; }

            /* Tab Widget & Bar */
            QTabWidget::pane { 
                border: none; 
                background-color: #0d0e12; 
            }
            QTabBar {
                background-color: #14151b;
                border-bottom: 1px solid #1e2029;
            }
            QTabBar::tab {
                background: #171822; 
                color: #94a3b8; 
                padding: 8px 16px;
                border-top-left-radius: 6px; 
                border-top-right-radius: 6px;
                border: 1px solid #232533;
                border-bottom: none;
                margin-right: 3px; 
                font-weight: 600;
                font-size: 9pt;
            }
            QTabBar::tab:selected { 
                background: #0d0e12; 
                color: #38bdf8; 
                border: 1px solid #2a2d3e;
                border-top: 2px solid #38bdf8;
                border-bottom: 1px solid #0d0e12;
                font-weight: bold;
            }
            QTabBar::tab:hover:!selected { 
                background: #1c1e2a; 
                color: #f1f5f9; 
                border-color: #2d3042;
            }

            /* Dashboard Cards */
            QFrame.DashboardCard {
                background-color: #14151e;
                border: 1px solid #20222f;
                border-radius: 10px;
            }
            QFrame.DashboardCard:hover {
                background-color: #181a26;
                border-color: #38bdf8;
            }
            QPushButton.CardLaunchBtn {
                background-color: #1f2232;
                color: #38bdf8;
                font-weight: bold;
                border: 1px solid #2a2e45;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 9pt;
            }
            QPushButton.CardLaunchBtn:hover {
                background-color: #38bdf8;
                color: #0d0e12;
                border-color: #38bdf8;
            }
        ''')

        self.open_apps = {}
        self.setup_ui()
        self.start_system_monitor()

    def setup_ui(self):
        central_widget = QWidget()
        central_widget.setObjectName("CentralHost")
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ==========================================
        # SIDEBAR
        # ==========================================
        self.sidebar = QWidget()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.sidebar_layout.setContentsMargins(0, 14, 0, 0)
        self.sidebar_layout.setSpacing(4)

        # Header
        self.header_layout = QHBoxLayout()
        self.header_layout.setContentsMargins(12, 0, 12, 12)
        self.btn_toggle = QPushButton("≡")
        self.btn_toggle.setObjectName("ToggleBtn")
        self.btn_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle.clicked.connect(self.toggle_sidebar)
        self.header_layout.addWidget(self.btn_toggle)

        self.logo_container = QWidget()
        logo_layout = QHBoxLayout(self.logo_container)
        logo_layout.setContentsMargins(8, 0, 0, 0)
        logo_layout.setSpacing(6)

        self.lbl_logo = QLabel("AUDIO YT")
        self.lbl_logo.setFont(QFont("Segoe UI Black", 12, QFont.Weight.Bold))
        self.lbl_logo.setStyleSheet("color: #38bdf8; letter-spacing: 1px;")
        logo_layout.addWidget(self.lbl_logo)

        lbl_badge = QLabel("Shu")
        lbl_badge.setToolTip("Tác giả & Nhà phát triển: Lâm Chu Bảo Toàn")
        lbl_badge.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        lbl_badge.setStyleSheet("background-color: #0284c7; color: #ffffff; border-radius: 3px; padding: 2px 4px;")
        logo_layout.addWidget(lbl_badge)
        logo_layout.addStretch()

        self.header_layout.addWidget(self.logo_container)
        self.header_layout.addStretch()
        self.sidebar_layout.addLayout(self.header_layout)

        # Buttons
        self.buttons = []
        def add_btn(icon, text, style, cmd, tooltip=None):
            btn = QPushButton(f"{icon}    {text}")
            btn.setProperty("class", style)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(cmd)
            self.sidebar_layout.addWidget(btn)
            self.buttons.append((btn, icon, text))
            ToolTipFilter(tooltip or text, btn)
            return btn

        add_btn("🔍", "CÀO TRUYỆN", "SidebarBtn", self.open_new_cao_tab, "Cào truyện chữ đa nguồn (TruyenFull, Novel543,...)")
        add_btn("⚡", "CÀO STV", "SidebarBtn", self.open_new_stv_tab, "Cào truyện SangTacViet (STV)")
        add_btn("📚", "QUẢN LÝ TRUYỆN", "SidebarBtnAccent", lambda: self.open_tool("quan_ly_truyen", "Quản Lý Truyện", "QuanLyTruyenApp"), "Kiểm soát kịch bản truyện và đồng bộ YouTube")
        add_btn("🌐", "DỊCH TRUYỆN", "SidebarBtn", lambda: self.open_tool("dich", "Dịch Truyện", "DichTruyenApp"), "Dịch truyện Hán - Việt & VietPhrase")
        add_btn("🔧", "SỬA LỖI", "SidebarBtn", lambda: self.open_tool("sua", "Sửa Lỗi", "TextCleanerApp"), "Sửa lỗi chính tả & chuẩn hóa kịch bản")
        add_btn("🎬", "XUẤT AUDIO", "SidebarBtnAccent", lambda: self.open_tool("youtube", "Xuất Audio", "UltimateWorkflowGUI"), "Tạo audio giọng đọc Piper TTS")
        add_btn("🎨", "EDIT VIDEO NỀN", "SidebarBtnAccent", lambda: self.open_tool("edit_video", "Edit Video Nền", "VideoBgEditorApp"), "Biên tập video nền, thêm text kéo thả mượt, chỉnh độ sáng và render FFmpeg")
        add_btn("🚀", "RENDER VIDEO", "SidebarBtnAccent", lambda: self.open_tool("advanced_render", "Render Video", "AdvancedBatchUI"), "Render video hàng loạt đa luồng GPU / CPU")
        add_btn("🎙️", "THỬ GIỌNG", "SidebarBtn", lambda: self.open_tool("testvoice", "Thử Giọng", "TestVoiceApp"), "Nghe thử mô hình giọng đọc ONNX")
        add_btn("🧹", "DỌN DỮ LIỆU", "SidebarBtn", lambda: self.open_tool("capcut", "Dọn Dữ Liệu", "CapCutToolApp"), "Dọn dẹp bộ nhớ và cache dữ liệu edit")
        add_btn("✨", "XÓA LOGO", "SidebarBtn", lambda: self.open_tool("xoa_logo", "Xóa Logo", "GeminiRemoverApp"), "Xóa logo & watermark ảnh Gemini")

        self.sidebar_layout.addStretch()

        # Exit Button
        self.btn_exit = QPushButton("⏻    THOÁT")
        self.btn_exit.setObjectName("ExitBtn")
        self.btn_exit.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_exit.clicked.connect(self.confirm_exit)
        self.sidebar_layout.addWidget(self.btn_exit)
        self.buttons.append((self.btn_exit, "⏻", "THOÁT"))
        ToolTipFilter("Thoát hệ thống AudioYT", self.btn_exit)

        self.lbl_author_credit = QLabel("© Lâm Chu Bảo Toàn")
        self.lbl_author_credit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_author_credit.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        self.lbl_author_credit.setStyleSheet("color: #475569; padding: 4px 0px 2px 0px;")
        self.sidebar_layout.addWidget(self.lbl_author_credit)

        # ==========================================
        # SYSTEM MONITOR (DUAL VIEW: EXPANDED & COLLAPSED)
        # ==========================================
        self.sys_frame = QWidget()
        self.sys_frame.setObjectName("SysFrame")
        self.sys_outer_layout = QVBoxLayout(self.sys_frame)
        self.sys_outer_layout.setContentsMargins(10, 10, 10, 10)
        self.sys_outer_layout.setSpacing(6)

        # 1. Expanded View
        self.sys_expanded = QWidget()
        exp_layout = QVBoxLayout(self.sys_expanded)
        exp_layout.setContentsMargins(0, 0, 0, 0)
        exp_layout.setSpacing(6)

        lbl_sys_title = QLabel("📊 HỆ THỐNG")
        lbl_sys_title.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        lbl_sys_title.setStyleSheet("color: #64748b; letter-spacing: 0.5px;")
        exp_layout.addWidget(lbl_sys_title)

        def create_exp_row(name, hex_color):
            container = QWidget()
            c_layout = QVBoxLayout(container)
            c_layout.setContentsMargins(0, 0, 0, 0)
            c_layout.setSpacing(2)

            row = QHBoxLayout()
            lbl_name = QLabel(name)
            lbl_name.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            lbl_name.setStyleSheet("color: #94a3b8;")
            lbl_val = QLabel("0%")
            lbl_val.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            lbl_val.setStyleSheet(f"color: {hex_color};")
            row.addWidget(lbl_name)
            row.addStretch()
            row.addWidget(lbl_val)
            c_layout.addLayout(row)

            prog = QProgressBar()
            prog.setFixedHeight(4)
            prog.setTextVisible(False)
            prog.setRange(0, 100)
            prog.setValue(0)
            prog.setMinimumWidth(0)
            prog.setStyleSheet(f"""
                QProgressBar {{ border: none; border-radius: 2px; background-color: #0f1016; min-width: 0px; }}
                QProgressBar::chunk {{ background-color: {hex_color}; border-radius: 2px; }}
            """)
            c_layout.addWidget(prog)
            exp_layout.addWidget(container)
            return lbl_name, lbl_val, prog, container

        self.lbl_cpu_name, self.lbl_cpu_val, self.prog_cpu, self.row_cpu_exp = create_exp_row("CPU", "#38bdf8")
        self.lbl_ram_name, self.lbl_ram_val, self.prog_ram, self.row_ram_exp = create_exp_row("RAM", "#a855f7")
        self.lbl_disk_name, self.lbl_disk_val, self.prog_disk, self.row_disk_exp = create_exp_row("Ổ ĐĨA", "#f59e0b")
        self.lbl_gpu_name, self.lbl_gpu_val, self.prog_gpu, self.row_gpu_exp = create_exp_row("GPU", "#10b981")
        self.lbl_vram_name, self.lbl_vram_val, self.prog_vram, self.row_vram_exp = create_exp_row("VRAM", "#06b6d4")
        self.lbl_igpu_name, self.lbl_igpu_val, self.prog_igpu, self.row_igpu_exp = create_exp_row("iGPU", "#ec4899")

        self.sys_outer_layout.addWidget(self.sys_expanded)

        # 2. Collapsed View
        self.sys_collapsed = QWidget()
        col_layout = QVBoxLayout(self.sys_collapsed)
        col_layout.setContentsMargins(0, 0, 0, 0)
        col_layout.setSpacing(4)

        lbl_col_icon = QLabel("📊")
        lbl_col_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_col_icon.setFont(QFont("Segoe UI", 9))
        col_layout.addWidget(lbl_col_icon)

        def create_col_row(name, hex_color):
            container = QWidget()
            c_layout = QVBoxLayout(container)
            c_layout.setContentsMargins(0, 0, 0, 0)
            c_layout.setSpacing(1)

            lbl = QLabel(f"{name}\n0%")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            lbl.setStyleSheet(f"color: {hex_color};")
            c_layout.addWidget(lbl)

            prog = QProgressBar()
            prog.setFixedWidth(34)
            prog.setFixedHeight(3)
            prog.setMinimumWidth(0)
            prog.setTextVisible(False)
            prog.setRange(0, 100)
            prog.setValue(0)
            prog.setStyleSheet(f"""
                QProgressBar {{
                    border: none;
                    border-radius: 1px;
                    background-color: #0b0c10;
                    min-width: 0px;
                    max-width: 34px;
                }}
                QProgressBar::chunk {{
                    background-color: {hex_color};
                    border-radius: 1px;
                }}
            """)
            c_layout.addWidget(prog, alignment=Qt.AlignmentFlag.AlignCenter)
            col_layout.addWidget(container)
            return lbl, prog, container

        self.lbl_cpu_col, self.prog_cpu_col, self.row_cpu_col = create_col_row("CPU", "#38bdf8")
        self.lbl_ram_col, self.prog_ram_col, self.row_ram_col = create_col_row("RAM", "#a855f7")
        self.lbl_disk_col, self.prog_disk_col, self.row_disk_col = create_col_row("DSK", "#f59e0b")
        self.lbl_gpu_col, self.prog_gpu_col, self.row_gpu_col = create_col_row("GPU", "#10b981")
        self.lbl_vram_col, self.prog_vram_col, self.row_vram_col = create_col_row("VRAM", "#06b6d4")
        self.lbl_igpu_col, self.prog_igpu_col, self.row_igpu_col = create_col_row("iGPU", "#ec4899")

        # Cho phép click vào dòng Ổ đĩa để chuyển đổi giữa xem TẤT CẢ hoặc từng ổ riêng
        self._selected_disk_index = 0
        self.row_disk_exp.setCursor(Qt.CursorShape.PointingHandCursor)
        self.row_disk_col.setCursor(Qt.CursorShape.PointingHandCursor)
        self.row_disk_exp.mousePressEvent = lambda e: self.cycle_disk_mode()
        self.row_disk_col.mousePressEvent = lambda e: self.cycle_disk_mode()

        self.sys_collapsed.hide()
        self.sys_outer_layout.addWidget(self.sys_collapsed)

        self.sidebar_layout.addWidget(self.sys_frame)
        main_layout.addWidget(self.sidebar)

        # ==========================================
        # CENTRAL STACK (DASHBOARD + TABS)
        # ==========================================
        self.content_stack = QStackedWidget()

        # 1. Dashboard khi chưa mở tab nào
        self.dashboard_view = self._create_dashboard()
        self.content_stack.addWidget(self.dashboard_view)

        # 2. Tabs Area
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.tabs.tabBarClicked.connect(self._on_tab_bar_clicked)

        # Icons đóng tab ẩn/hiện khi hover
        hidden_px = QPixmap(16, 16)
        hidden_px.fill(QColor(0, 0, 0, 0))
        self.close_icon_hidden = QIcon(hidden_px)

        visible_px = QPixmap(16, 16)
        visible_px.fill(QColor(0, 0, 0, 0))
        p = QPainter(visible_px)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QColor("#f87171"))
        p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        p.drawText(visible_px.rect(), Qt.AlignmentFlag.AlignCenter, "✕")
        p.end()
        self.close_icon_visible = QIcon(visible_px)

        self.tabs.tabBar().installEventFilter(self)
        self.tabs.tabBar().setMouseTracking(True)
        self._hovered_tab = -1

        self.content_stack.addWidget(self.tabs)
        main_layout.addWidget(self.content_stack, stretch=1)

        self._last_stats = {
            'cpu': 0.0, 'ram_used': 0.0, 'ram_total': 1.0, 'ram_pct': 0.0,
            'disk_used': 0.0, 'disk_total': 1.0, 'disk_free': 0.0, 'disk_pct': 0.0,
            'disk_drives': [],
            'gpu_pct': 0, 'gpu_temp': 0, 'vram_used_gb': 0.0, 'vram_total_gb': 0.0,
            'vram_pct': 0, 'gpu_name': 'GPU', 'igpu_pct': 0, 'igpu_name': 'iGPU',
            'has_igpu': False
        }
        self.is_expanded = True
        self.collapse_sidebar()

    def _create_dashboard(self):
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(25)

        # Banner Top
        banner = QVBoxLayout()
        banner.setSpacing(8)
        lbl_title = QLabel("🎧 AUDIO YT COMMAND CENTER")
        lbl_title.setFont(QFont("Segoe UI Black", 20, QFont.Weight.Bold))
        lbl_title.setStyleSheet("color: #f8fafc;")

        lbl_desc = QLabel("Hệ sinh thái tự động hóa sản xuất Audio Truyện & Video YouTube chuyên nghiệp | Phát triển bởi Lâm Chu Bảo Toàn")
        lbl_desc.setFont(QFont("Segoe UI", 11))
        lbl_desc.setStyleSheet("color: #94a3b8;")

        banner.addWidget(lbl_title)
        banner.addWidget(lbl_desc)
        layout.addLayout(banner)

        # Grid Cards (2x2)
        grid = QGridLayout()
        grid.setSpacing(20)

        cards_data = [
            ("🎬", "XUẤT AUDIO", "Chuyển văn bản thành audio giọng đọc chất lượng cao bằng Piper TTS.", "Mở Xuất Audio", "#38bdf8", lambda: self.open_tool("youtube", "Xuất Audio", "UltimateWorkflowGUI")),
            ("🎨", "EDIT VIDEO NỀN", "Biên tập video nền, thêm text kéo thả mượt, chỉnh độ sáng và render FFmpeg siêu tốc.", "Mở Edit Video Nền", "#f43f5e", lambda: self.open_tool("edit_video", "Edit Video Nền", "VideoBgEditorApp")),
            ("🚀", "RENDER VIDEO", "Render video hàng loạt đa luồng tăng tốc phần cứng GPU / CPU.", "Mở Render Video", "#818cf8", lambda: self.open_tool("advanced_render", "Render Video", "AdvancedBatchUI")),
            ("📚", "QUẢN LÝ TRUYỆN", "Kiểm soát 348 bộ truyện, tra cứu tiến độ, phân loại đã đăng/chưa đăng và đồng bộ YouTube.", "Mở Quản Lý", "#10b981", lambda: self.open_tool("quan_ly_truyen", "Quản Lý Truyện", "QuanLyTruyenApp")),
            ("⚡", "CÀO STV", "Cào truyện SangTacViet tự động vượt Captcha và điều hướng chương.", "Mở Cào STV", "#34d399", self.open_new_stv_tab),
            ("🔧", "SỬA LỖI", "Chuẩn hóa xưng hô, sửa chính tả và lọc bỏ ký tự rác kịch bản.", "Mở Sửa Lỗi", "#fbbf24", lambda: self.open_tool("sua", "Sửa Lỗi", "TextCleanerApp")),
            ("✨", "XÓA LOGO", "Xóa sạch watermark và logo Google Gemini trên ảnh tự nhiên.", "Mở Xóa Logo", "#c084fc", lambda: self.open_tool("xoa_logo", "Xóa Logo", "GeminiRemoverApp"))
        ]

        for i, (icon, title, desc, btn_txt, accent, cmd) in enumerate(cards_data):
            card = QFrame()
            card.setProperty("class", "DashboardCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(20, 20, 20, 20)
            card_layout.setSpacing(12)

            ch = QHBoxLayout()
            lbl_ico = QLabel(icon)
            lbl_ico.setFont(QFont("Segoe UI Emoji", 22))
            lbl_t = QLabel(title)
            lbl_t.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
            lbl_t.setStyleSheet(f"color: {accent};")
            ch.addWidget(lbl_ico)
            ch.addSpacing(10)
            ch.addWidget(lbl_t)
            ch.addStretch()
            card_layout.addLayout(ch)

            lbl_d = QLabel(desc)
            lbl_d.setFont(QFont("Segoe UI", 10))
            lbl_d.setStyleSheet("color: #94a3b8; line-height: 140%;")
            lbl_d.setWordWrap(True)
            card_layout.addWidget(lbl_d)
            card_layout.addStretch()

            btn_launch = QPushButton(f"➔  {btn_txt}")
            btn_launch.setProperty("class", "CardLaunchBtn")
            btn_launch.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_launch.clicked.connect(cmd)
            card_layout.addWidget(btn_launch)

            grid.addWidget(card, i // 2, i % 2)

        layout.addLayout(grid)
        layout.addStretch()

        lbl_tip = QLabel("💡 Mẹo: Sử dụng thanh bên trái để khởi chạy công cụ. Nhấn [≡] để thu gọn/mở rộng thanh điều hướng bất kỳ lúc nào.")
        lbl_tip.setFont(QFont("Segoe UI", 9))
        lbl_tip.setStyleSheet("color: #64748b;")
        layout.addWidget(lbl_tip)

        return w

    def toggle_sidebar(self):
        if self.is_expanded:
            self.collapse_sidebar()
        else:
            self.expand_sidebar()

    def expand_sidebar(self):
        self.is_expanded = True
        self.sidebar.setFixedWidth(220)
        self.logo_container.show()
        self.header_layout.setContentsMargins(12, 0, 12, 12)
        for btn, icon, text in self.buttons:
            btn.setText(f"{icon}    {text}")
            btn.setStyleSheet("text-align: left; padding: 8px 12px; margin: 1px 6px;")

        self.sys_collapsed.hide()
        self.sys_expanded.show()
        self.sys_outer_layout.setContentsMargins(10, 10, 10, 10)
        if hasattr(self, "lbl_author_credit"): self.lbl_author_credit.show()
        self._refresh_sys_display()

    def collapse_sidebar(self):
        self.is_expanded = False
        self.sidebar.setFixedWidth(58)
        self.logo_container.hide()
        self.header_layout.setContentsMargins(13, 0, 13, 12)
        for btn, icon, text in self.buttons:
            btn.setText(f"{icon}")
            btn.setStyleSheet("text-align: center; padding: 8px 0px; margin: 1px 4px; font-size: 12pt;")

        self.sys_expanded.hide()
        self.sys_collapsed.show()
        self.sys_outer_layout.setContentsMargins(4, 6, 4, 8)
        if hasattr(self, "lbl_author_credit"): self.lbl_author_credit.hide()
        self._refresh_sys_display()

    def cycle_disk_mode(self):
        """Chuyển đổi giữa chế độ xem Tổng hợp tất cả ổ và từng ổ riêng biệt"""
        drives = self._last_stats.get('disk_drives', []) if hasattr(self, '_last_stats') and isinstance(self._last_stats, dict) else []
        total_modes = len(drives) + 1  # 0 là Tất cả, 1..len(drives) là từng ổ
        if total_modes > 1:
            self._selected_disk_index = (getattr(self, '_selected_disk_index', 0) + 1) % total_modes
            self._refresh_sys_display()

    def _refresh_sys_display(self):
        if hasattr(self, '_last_stats'):
            self._apply_system_stats(self._last_stats)

    def _apply_system_stats(self, *args):
        try:
            if len(args) == 1 and isinstance(args[0], dict):
                stats = args[0]
            elif len(args) >= 9:
                # Tương thích ngược nếu nhận tuple cũ
                stats = {
                    'cpu': args[0], 'ram_used': args[1], 'ram_total': args[2], 'ram_pct': args[3],
                    'disk_used': args[4], 'disk_total': args[5], 'disk_pct': args[6],
                    'gpu_pct': args[8], 'gpu_temp': 0, 'vram_used_gb': 0.0, 'vram_total_gb': 0.0,
                    'vram_pct': 0, 'gpu_name': 'GPU', 'igpu_pct': 0, 'igpu_name': 'iGPU',
                    'has_igpu': False
                }
            else:
                return

            cpu = stats.get('cpu', 0.0)
            ram_used = stats.get('ram_used', 0.0)
            ram_total = stats.get('ram_total', 1.0)
            ram_pct = stats.get('ram_pct', 0.0)
            disk_used = stats.get('disk_used', 0.0)
            disk_total = stats.get('disk_total', 1.0)
            disk_pct = stats.get('disk_pct', 0.0)
            gpu_pct = stats.get('gpu_pct', 0)
            gpu_temp = stats.get('gpu_temp', 0)
            vram_used = stats.get('vram_used_gb', 0.0)
            vram_total = stats.get('vram_total_gb', 0.0)
            vram_pct = stats.get('vram_pct', 0)
            gpu_name = stats.get('gpu_name', 'GPU')
            igpu_pct = stats.get('igpu_pct', 0)
            igpu_name = stats.get('igpu_name', 'iGPU')
            has_igpu = stats.get('has_igpu', False)

            # Màu sắc nhiệt độ dGPU
            if gpu_temp >= 80:
                gpu_color = "#ef4444"   # Đỏ cảnh báo nóng
            elif gpu_temp >= 65:
                gpu_color = "#f59e0b"   # Vàng cam ấm
            else:
                gpu_color = "#10b981"   # Xanh lá mát

            # 1. Expanded View
            self.lbl_cpu_val.setText(f"{cpu:.0f}%")
            self.prog_cpu.setValue(int(cpu))

            self.lbl_ram_val.setText(f"{ram_pct:.0f}% ({ram_used:.1f}G/{ram_total:.0f}G)")
            self.prog_ram.setValue(int(ram_pct))

            # Format dung lượng ổ đĩa
            def format_cap(used, total):
                if total >= 1000:
                    return f"{used/1024:.1f}T/{total/1024:.1f}T"
                return f"{used:.0f}G/{total:.0f}G"

            disk_drives = stats.get('disk_drives', [])
            total_disk_used = stats.get('disk_used', 0.0)
            total_disk_total = stats.get('disk_total', 1.0)
            total_disk_pct = stats.get('disk_pct', 0.0)

            # Xác định ổ đĩa đang được chọn hiển thị (0: Tất cả ổ, >0: Ổ cụ thể)
            sel_idx = getattr(self, '_selected_disk_index', 0)
            if sel_idx > 0 and sel_idx <= len(disk_drives):
                cur_drive = disk_drives[sel_idx - 1]
                drv_mount = cur_drive['mount'].rstrip('\\')
                exp_disk_name = f"Ổ {drv_mount}"
                exp_disk_val = f"{cur_drive['percent']:.0f}% ({format_cap(cur_drive['used_gb'], cur_drive['total_gb'])})"
                col_disk_text = f"{drv_mount}\n{cur_drive['percent']:.0f}%"
                display_disk_pct = cur_drive['percent']
            else:
                self._selected_disk_index = 0
                exp_disk_name = "Ổ ĐĨA"
                exp_disk_val = f"{total_disk_pct:.0f}% ({format_cap(total_disk_used, total_disk_total)})"
                col_disk_text = f"DSK\n{total_disk_pct:.0f}%"
                display_disk_pct = total_disk_pct

            if hasattr(self, 'lbl_disk_name'):
                self.lbl_disk_name.setText(exp_disk_name)
            self.lbl_disk_val.setText(exp_disk_val)
            self.prog_disk.setValue(int(display_disk_pct))

            temp_text = f" · {gpu_temp}°C" if gpu_temp > 0 else ""
            self.lbl_gpu_val.setText(f"{gpu_pct}%{temp_text}")
            self.lbl_gpu_val.setStyleSheet(f"color: {gpu_color}; font-weight: bold;")
            self.prog_gpu.setValue(gpu_pct)

            vram_str = f"{vram_pct}% ({vram_used:.1f}G/{vram_total:.1f}G)" if vram_total > 0 else f"{vram_pct}%"
            self.lbl_vram_val.setText(vram_str)
            self.prog_vram.setValue(vram_pct)

            if has_igpu:
                self.row_igpu_exp.show()
                self.lbl_igpu_val.setText(f"{igpu_pct}%")
                self.prog_igpu.setValue(igpu_pct)
            else:
                self.row_igpu_exp.hide()

            # 2. Collapsed View
            self.lbl_cpu_col.setText(f"CPU\n{cpu:.0f}%")
            self.prog_cpu_col.setValue(int(cpu))

            self.lbl_ram_col.setText(f"RAM\n{ram_pct:.0f}%")
            self.prog_ram_col.setValue(int(ram_pct))

            self.lbl_disk_col.setText(col_disk_text)
            self.prog_disk_col.setValue(int(display_disk_pct))

            if gpu_temp > 0:
                self.lbl_gpu_col.setText(f"GPU\n{gpu_pct}% {gpu_temp}°")
            else:
                self.lbl_gpu_col.setText(f"GPU\n{gpu_pct}%")
            self.lbl_gpu_col.setStyleSheet(f"color: {gpu_color}; font-size: 7pt; font-weight: bold;")
            self.prog_gpu_col.setValue(gpu_pct)

            self.lbl_vram_col.setText(f"VRAM\n{vram_pct}%")
            self.prog_vram_col.setValue(vram_pct)

            if has_igpu:
                self.row_igpu_col.show()
                self.lbl_igpu_col.setText(f"iGPU\n{igpu_pct}%")
                self.prog_igpu_col.setValue(igpu_pct)
            else:
                self.row_igpu_col.hide()

            # Tooltips chi tiết
            if disk_drives:
                disk_tip_lines = [
                    f"💾 Ổ ĐĨA HỆ THỐNG (Tổng: {format_cap(total_disk_used, total_disk_total)} · {total_disk_pct:.0f}%)"
                ]
                for idx, d in enumerate(disk_drives, 1):
                    tag = " ★ [AudioYT]" if d.get('is_app') else ""
                    active_marker = " ➔ " if getattr(self, '_selected_disk_index', 0) == idx else "   "
                    line = f"{active_marker}• {d['mount']} : {d['used_gb']:.1f}GB / {d['total_gb']:.1f}GB ({d['percent']:.0f}%) [Trống: {d['free_gb']:.1f}GB]{tag}"
                    disk_tip_lines.append(line)
                disk_tip_lines.append("──────────────────────────────────────────")
                if getattr(self, '_selected_disk_index', 0) == 0:
                    disk_tip_lines.append("💡 Đang xem TỔNG HỢP tất cả ổ. Click để xem từng ổ riêng.")
                else:
                    curr_name = disk_drives[self._selected_disk_index - 1]['mount'].rstrip('\\')
                    disk_tip_lines.append(f"💡 Đang xem riêng ổ {curr_name}. Click để chuyển ổ tiếp theo.")
                disk_tooltip = "\n".join(disk_tip_lines)
            else:
                disk_tooltip = f"Ổ Đĩa: {total_disk_pct:.0f}% ({total_disk_used:.0f}G/{total_disk_total:.0f}G)"

            if hasattr(self, 'lbl_disk_name'):
                self.lbl_disk_name.setToolTip(disk_tooltip)
            self.lbl_disk_val.setToolTip(disk_tooltip)
            self.prog_disk.setToolTip(disk_tooltip)
            self.row_disk_exp.setToolTip(disk_tooltip)
            self.lbl_disk_col.setToolTip(disk_tooltip)
            self.prog_disk_col.setToolTip(disk_tooltip)
            self.row_disk_col.setToolTip(disk_tooltip)

            dgpu_tip = f"{gpu_name}\n• Tải GPU rời: {gpu_pct}%\n• Nhiệt độ: {gpu_temp}°C\n• VRAM: {vram_used:.2f}GB / {vram_total:.1f}GB ({vram_pct}%)"
            self.lbl_gpu_col.setToolTip(dgpu_tip)
            self.lbl_vram_col.setToolTip(f"Bộ nhớ đồ họa VRAM\nĐang dùng: {vram_used:.2f}GB / {vram_total:.1f}GB ({vram_pct}%)")
            if has_igpu:
                self.lbl_igpu_col.setToolTip(f"{igpu_name}\n• Tải card tích hợp: {igpu_pct}%")
        except Exception:
            pass

    # ==========================================
    # SYSTEM MONITOR (BACKGROUND WORKER THREAD)
    # ==========================================
    def start_system_monitor(self):
        """Khởi động Worker Thread cập nhật thông số hệ thống ngầm (Zero Micro-Stutter)"""
        self.monitor_worker = SystemMonitorWorker(self)
        self.monitor_worker.stats_updated.connect(self._on_system_stats)
        self.monitor_worker.start()

    def _on_system_stats(self, data):
        """Slot nhận dữ liệu từ luồng con và cập nhật UI với chi phí < 0.05ms"""
        self._last_stats = data
        self._apply_system_stats(data)

    # ==========================================
    # TOOL LOGIC (MULTI-PROCESS ISOLATION)
    # ==========================================
    def open_new_cao_tab(self):
        # Tìm số nhỏ nhất chưa dùng
        used = set()
        for i in range(self.tabs.count()):
            tip = self.tabs.tabToolTip(i)
            if tip.startswith("cao_"):
                try:
                    used.add(int(tip.split("_")[1]))
                except (ValueError, IndexError):
                    pass
        num = 1
        while num in used:
            num += 1
        tab_id = f"cao_{num}"
        self.open_tool(tab_id, f"Cào Truyện {num}", "TruyenScraperApp")

    def open_new_stv_tab(self):
        # Tìm số nhỏ nhất chưa dùng cho Cào STV
        used = set()
        for i in range(self.tabs.count()):
            tip = self.tabs.tabToolTip(i)
            if tip.startswith("stv_"):
                try:
                    used.add(int(tip.split("_")[1]))
                except (ValueError, IndexError):
                    pass
        num = 1
        while num in used:
            num += 1
        tab_id = f"stv_{num}"
        self.open_tool(tab_id, f"Cào STV {num}", "SangTacVietApp")

    def open_tool(self, tab_id, title, app_class_name, insert_index=-1):
        # Nếu tab đã mở, chuyển sang tab đó
        for i in range(self.tabs.count()):
            if self.tabs.tabToolTip(i) == tab_id:
                if hasattr(self, 'content_stack'):
                    self.content_stack.setCurrentWidget(self.tabs)
                self.tabs.setCurrentIndex(i)
                self._activate_tab_keyboard(i)
                return

        if app_class_name not in TOOL_CONFIGS:
            QMessageBox.critical(self, "Lỗi Khởi Tạo", f"Không tìm thấy cấu hình công cụ: {app_class_name}")
            return

        module_name, class_name, is_heavy = TOOL_CONFIGS[app_class_name]

        try:
            # Tạo IsolatedTabContainer bọc tiến trình riêng biệt
            tab_container = IsolatedTabContainer(
                tab_id=tab_id,
                title=title,
                module_name=module_name,
                class_name=class_name,
                is_heavy=is_heavy,
                on_close_callback=lambda: self.close_tab_by_id(tab_id),
                parent_launcher=self
            )

            if insert_index >= 0:
                idx = self.tabs.insertTab(insert_index, tab_container, title)
            else:
                idx = self.tabs.addTab(tab_container, title)

            self.tabs.setTabToolTip(idx, tab_id)
            self.tabs.setCurrentIndex(idx)
            if hasattr(self, 'content_stack'):
                self.content_stack.setCurrentWidget(self.tabs)

            # Icon đóng ẩn mặc định (hiện lên khi rê chuột)
            close_btn = self.tabs.tabBar().tabButton(idx, self.tabs.tabBar().ButtonPosition.RightSide)
            if close_btn:
                close_btn.setIcon(self.close_icon_hidden)
                close_btn.setIconSize(QSize(14, 14))

            self.open_apps[tab_id] = tab_container

        except Exception as e:
            QMessageBox.critical(self, "Lỗi Khởi Tạo", f"Không thể mở công cụ {title}: {e}")

    def close_tab_by_id(self, tab_id):
        for i in range(self.tabs.count()):
            if self.tabs.tabToolTip(i) == tab_id:
                self.close_tab(i)
                break

    def eventFilter(self, obj, event):
        """Hiển thị/Ẩn nút đóng tab khi rê chuột trên TabBar (Không can thiệp sự kiện phím/chuột)"""
        if obj == self.tabs.tabBar():
            if event.type() in (QEvent.Type.MouseMove, QEvent.Type.HoverMove):
                pos = event.position().toPoint() if hasattr(event, 'position') else event.pos()
                tab_idx = self.tabs.tabBar().tabAt(pos)
                if tab_idx != self._hovered_tab:
                    # Ẩn nút tab cũ
                    if 0 <= self._hovered_tab < self.tabs.count():
                        old_btn = self.tabs.tabBar().tabButton(self._hovered_tab, self.tabs.tabBar().ButtonPosition.RightSide)
                        if old_btn:
                            old_btn.setIcon(self.close_icon_hidden)
                    # Hiện nút tab mới
                    self._hovered_tab = tab_idx
                    if tab_idx >= 0:
                        new_btn = self.tabs.tabBar().tabButton(tab_idx, self.tabs.tabBar().ButtonPosition.RightSide)
                        if new_btn:
                            new_btn.setIcon(self.close_icon_visible)
            elif event.type() == QEvent.Type.Leave:
                if 0 <= self._hovered_tab < self.tabs.count():
                    old_btn = self.tabs.tabBar().tabButton(self._hovered_tab, self.tabs.tabBar().ButtonPosition.RightSide)
                    if old_btn:
                        old_btn.setIcon(self.close_icon_hidden)
                self._hovered_tab = -1
        return super().eventFilter(obj, event)

    @staticmethod
    def _direct_unload_lm_studio(timeout=0.8):
        """Truy vấn REST API LM Studio trực tiếp qua thư viện chuẩn urllib và dỡ toàn bộ model khỏi GPU VRAM (0 MB) siêu tốc"""
        try:
            import urllib.request
            import json
            req = urllib.request.Request("http://127.0.0.1:1234/api/v1/models")
            with urllib.request.urlopen(req, timeout=min(timeout, 0.6)) as resp:
                data = json.loads(resp.read().decode())
                for m in data.get("models", []):
                    for inst in m.get("loaded_instances", []):
                        iid = inst.get("id") or m.get("key")
                        if iid:
                            payload = json.dumps({"instance_id": iid}).encode()
                            post_req = urllib.request.Request(
                                "http://127.0.0.1:1234/api/v1/models/unload",
                                data=payload,
                                headers={"Content-Type": "application/json"}
                            )
                            try:
                                with urllib.request.urlopen(post_req, timeout=timeout) as _:
                                    pass
                            except Exception:
                                pass
        except Exception:
            pass

    def close_tab(self, index):
        """Đóng tab sau khi người dùng xác nhận và giải phóng tài nguyên trong nền"""
        if getattr(self, '_is_closing_tab_lock', False):
            return
        self._is_closing_tab_lock = True
        try:
            if index < 0 or index >= self.tabs.count():
                return
            widget = self.tabs.widget(index)
            if widget is None:
                return
            tab_id = self.tabs.tabToolTip(index)
            tab_title = self.tabs.tabText(index)

            # Xác nhận trước khi đóng tab để chống bấm nhầm khi đang render/xử lý
            ans = QMessageBox.question(
                self,
                "Xác Nhận Đóng Công Cụ",
                f"Bạn có chắc chắn muốn đóng tab '{tab_title}' không?\n\n⚠️ Lưu ý: Nếu công cụ đang xuất file, render video hoặc xử lý AI ngầm, tiến trình sẽ bị hủy bỏ.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if ans != QMessageBox.StandardButton.Yes:
                return

            self._hovered_tab = -1
            if tab_id == "sua" or "sửa lỗi" in str(tab_title).lower():
                threading.Thread(target=lambda: AudioYTLauncher._direct_unload_lm_studio(1.2), daemon=True).start()
            if isinstance(widget, IsolatedTabContainer):
                widget.close_process()
            self.open_apps.pop(tab_id, None)
            self.tabs.blockSignals(True)
            try:
                self.tabs.removeTab(index)
            finally:
                self.tabs.blockSignals(False)
            widget.deleteLater()
            print(f"⏹️ [AUDIO YT] Đã đóng tab '{tab_title}'.", flush=True)
            if hasattr(self, 'content_stack') and self.tabs.count() == 0:
                self.content_stack.setCurrentWidget(self.dashboard_view)
            elif self.tabs.count() > 0:
                cur = self.tabs.currentIndex()
                if 0 <= cur < self.tabs.count():
                    self._activate_tab_keyboard(cur)
        finally:
            self._is_closing_tab_lock = False

    def _on_tab_bar_clicked(self, index):
        """Khi bấm vào tiêu đề tab trên TabBar (kể cả tab đang chọn), lập tức kích hoạt lại bàn phím"""
        if 0 <= index < self.tabs.count():
            self._activate_tab_keyboard(index)

    def _on_tab_changed(self, index):
        """Khi chuyển tab, kích hoạt focus bất đồng bộ tức thì mà không block Launcher"""
        # 1. Ngắt Scoped Input Queue của tất cả các tab nền khác
        if hasattr(self, 'tabs'):
            for i in range(self.tabs.count()):
                if i != index:
                    w = self.tabs.widget(i)
                    if isinstance(w, IsolatedTabContainer) or hasattr(w, 'detach_input_queue'):
                        w.detach_input_queue()

        # 2. Kích hoạt tab được chọn
        if 0 <= index < self.tabs.count():
            self._activate_tab_keyboard(index)

    def _activate_tab_keyboard(self, index):
        """Kích hoạt và đưa bàn phím vào tab được chọn tức thời (Zero-blocking & Safe SIP check)"""
        if index < 0 or index >= self.tabs.count():
            return
        widget = self.tabs.widget(index)
        if isinstance(widget, IsolatedTabContainer):
            widget.activate_tab_focus()

            def safe_delayed_focus(w_target=widget):
                try:
                    import sip
                    if sip.isdeleted(w_target) or getattr(w_target, 'is_closing', False):
                        return
                    w_target.activate_tab_focus()
                except Exception:
                    pass
            QTimer.singleShot(60, safe_delayed_focus)

    def changeEvent(self, event):
        """Khi Launcher nhận sự kiện thay đổi trạng thái từ OS"""
        super().changeEvent(event)
        if event.type() == QEvent.Type.ActivationChange:
            if self.isActiveWindow():
                # Khi ứng dụng lấy lại active từ OS (ví dụ sau khi Alt-Tab quay lại),
                # tự động tái cấp focus cho Tab đang mở
                if hasattr(self, 'content_stack') and hasattr(self, 'tabs'):
                    if self.content_stack.currentWidget() == self.tabs and self.tabs.count() > 0:
                        curr_idx = self.tabs.currentIndex()
                        if 0 <= curr_idx < self.tabs.count():
                            self._activate_tab_keyboard(curr_idx)

    def keyPressEvent(self, event):
        """Hỗ trợ phím tắt chuyển tab bằng bàn phím (Ctrl+Tab / Ctrl+Shift+Tab)"""
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            count = self.tabs.count()
            if count > 1:
                curr = self.tabs.currentIndex()
                if event.key() == Qt.Key.Key_Tab:
                    self.tabs.setCurrentIndex((curr + 1) % count)
                    return
        elif event.modifiers() == (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier):
            count = self.tabs.count()
            if count > 1:
                curr = self.tabs.currentIndex()
                if event.key() in (Qt.Key.Key_Backtab, Qt.Key.Key_Tab):
                    self.tabs.setCurrentIndex((curr - 1 + count) % count)
                    return
        super().keyPressEvent(event)

    def confirm_exit(self):
        if self.tabs.count() > 0:
            ans = QMessageBox.warning(
                self, "CẢNH BÁO",
                f"Đang có {self.tabs.count()} công cụ đang mở.\nNếu đang chạy Auto/Xuất Audio, chúng sẽ bị dừng đột ngột!\n\nBạn có chắc chắn muốn thoát?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if ans == QMessageBox.StandardButton.No:
                return
        self._force_close = True
        self.close()

    def closeEvent(self, event):
        if not getattr(self, '_force_close', False):
            if self.tabs.count() > 0:
                _msg = QMessageBox(self)
                _msg.setIcon(QMessageBox.Icon.Warning)
                _msg.setWindowTitle("CẢNH BÁO THOÁT")
                _msg.setText(
                    f"Đang có {self.tabs.count()} công cụ đang mở.\n"
                    "Nếu đang chạy Auto/Xuất Audio/Render Video, chúng sẽ bị dừng đột ngột!\n\n"
                    "Bạn có chắc chắn muốn thoát ứng dụng không?"
                )
                _msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                _msg.setDefaultButton(QMessageBox.StandardButton.No)
                if _msg.exec() != QMessageBox.StandardButton.Yes:
                    event.ignore()
                    return

        # 1. Dừng System Monitor Worker an toàn
        if hasattr(self, 'monitor_worker') and self.monitor_worker:
            self.monitor_worker.stop()

        # 2. Dọn dẹp tất cả các tiến trình con bất đồng bộ
        for i in reversed(range(self.tabs.count())):
            widget = self.tabs.widget(i)
            if isinstance(widget, IsolatedTabContainer):
                widget.close_process()
            self.tabs.removeTab(i)

        # 3. Dỡ AI model khỏi VRAM nếu còn nạp
        AudioYTLauncher._direct_unload_lm_studio(0.6)

        # 4. Kết liễu cưỡng chế mọi tiến trình nền đang dở nếu thoát hoàn toàn app
        for p in list(_TERMINATING_PROCESSES):
            try:
                if p.state() != QProcess.ProcessState.NotRunning:
                    p.kill()
            except Exception:
                pass
        _TERMINATING_PROCESSES.clear()

        print("⏹️ [AUDIO YT] Đã tắt toàn bộ hệ thống AudioYT an toàn.", flush=True)
        event.accept()
        QApplication.instance().quit()


if __name__ == "__main__":
    # Nếu được gọi để chạy công cụ con độc lập (Isolated Tool Host)
    if "--host-tool" in sys.argv:
        parser = argparse.ArgumentParser(description="AudioYT Tool Host")
        parser.add_argument("--host-tool", action="store_true", help="Chế độ host tiến trình con")
        parser.add_argument("--module", required=True, help="Tên module")
        parser.add_argument("--cls", required=True, help="Tên class")
        parser.add_argument("--low-priority", action="store_true", help="Ưu tiên CPU thấp")
        args, _ = parser.parse_known_args()
        run_hosted_tool(args.module, args.cls, args.low_priority)
    else:
        # Tối ưu CPU Priority cho Master Launcher: đảm bảo giao diện luôn mượt mà 60 FPS,
        # không bao giờ bị CPU starvation hay "(Not Responding)" khi các tiến trình con tải nặng
        try:
            p = psutil.Process(os.getpid())
            p.nice(psutil.ABOVE_NORMAL_PRIORITY_CLASS)
        except Exception:
            pass

        # Chạy giao diện Trung tâm AudioYT Launcher
        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        try:
            from core.utils import install_popup_auto_center
            install_popup_auto_center()
        except Exception:
            pass
        window = AudioYTLauncher()
        window.show()
        sys.exit(app.exec())
