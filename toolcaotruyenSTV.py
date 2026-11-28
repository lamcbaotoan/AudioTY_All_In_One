# -*- coding: utf-8 -*-

"""
Bộ Cào Truyện Sáng Tác Việt VIP (STV Scraper VIP) - AudioYT All-In-One
Đồng bộ từ AudioTY_Workspace_C++/tools/caotruyenSTV
"""


# =====================================================================
# FALLBACK CORE HELPERS FOR AUDIOYT ALL-IN-ONE
# =====================================================================
try:
    from core.theme_manager import get_current_theme, get_tokens, get_tool_common_qss, apply_dialog_theme
except ImportError:
    def get_current_theme():
        return "dark"

    def get_tokens(theme_name=None):
        return {
            "bg_app": "#0f1117", "bg_panel": "#141722", "bg_card": "#181b28", "bg_card_hover": "#1e2335",
            "bg_input": "#161926", "bg_hover": "#22273b", "bg_selected": "#283049",
            "border": "#23283c", "border_light": "#2e3550", "border_focus": "#38bdf8",
            "text_primary": "#f1f5f9", "text_secondary": "#94a3b8", "text_muted": "#64748b", "text_disabled": "#475569",
            "accent": "#38bdf8", "accent_hover": "#7dd3fc", "accent_active": "#0284c7",
            "accent_bg_subtle": "rgba(56, 189, 248, 0.10)", "accent_border_subtle": "rgba(56, 189, 248, 0.28)",
            "success": "#10b981", "success_hover": "#34d399", "success_bg_subtle": "rgba(16, 185, 129, 0.12)",
            "warning": "#f59e0b", "warning_hover": "#fbbf24", "warning_bg_subtle": "rgba(245, 158, 11, 0.12)",
            "danger": "#ef4444", "danger_hover": "#f87171", "danger_bg_subtle": "rgba(239, 68, 68, 0.12)",
            "scrollbar_track": "#0f1117", "scrollbar_thumb": "#282f46", "scrollbar_thumb_hover": "#3a4465",
            "tab_active_bg": "#0f1117", "tab_inactive_bg": "#151824", "sys_frame_bg": "#141722",
            "tooltip_bg": "#1a1e2e", "tooltip_text": "#f8fafc", "tooltip_border": "#38bdf8",
        }

    def get_tool_common_qss(theme_name=None):
        t = get_tokens(theme_name)
        return f"""
        QMainWindow, QWidget {{ background-color: {t['bg_app']}; color: {t['text_primary']}; font-family: "Segoe UI"; }}
        QGroupBox {{ border: 1px solid {t['border']}; border-radius: 6px; margin-top: 8px; padding-top: 10px; font-weight: bold; }}
        QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {t['accent']}; }}
        QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox {{
            background-color: {t['bg_input']}; color: {t['text_primary']}; border: 1px solid {t['border']};
            border-radius: 5px; padding: 4px 8px;
        }}
        QPushButton {{
            background-color: {t['bg_card']}; color: {t['text_primary']}; border: 1px solid {t['border']};
            border-radius: 5px; padding: 5px 12px; font-weight: 600;
        }}
        QPushButton:hover {{ background-color: {t['bg_hover']}; }}
        QTableWidget {{ background-color: {t['bg_app']}; alternate-background-color: {t['bg_panel']}; color: {t['text_primary']}; gridline-color: {t['border']}; }}
        QHeaderView::section {{ background-color: {t['bg_card']}; color: {t['text_primary']}; padding: 5px; border: 1px solid {t['border']}; font-weight: bold; }}
        """

    def apply_dialog_theme(dialog, theme_name=None):
        if dialog is not None:
            dialog.setStyleSheet(get_tool_common_qss(theme_name))

try:
    from core.utils import center_popup_on_tool, show_info_box, show_warning_box, show_error_box, show_confirm_box
except ImportError:
    from PyQt6.QtWidgets import QMessageBox as _AIO_QMessageBox

    def center_popup_on_tool(popup, parent=None):
        if popup is not None and parent is not None:
            try:
                pg = parent.frameGeometry()
                popup.move(pg.center() - popup.rect().center())
            except Exception:
                pass

    def show_info_box(parent, title, text):
        return _AIO_QMessageBox.information(parent, title, text)

    def show_warning_box(parent, title, text):
        return _AIO_QMessageBox.warning(parent, title, text)

    def show_error_box(parent, title, text):
        return _AIO_QMessageBox.critical(parent, title, text)

    def show_confirm_box(parent, title, text, default_no=True):
        default_btn = _AIO_QMessageBox.StandardButton.No if default_no else _AIO_QMessageBox.StandardButton.Yes
        res = _AIO_QMessageBox.question(
            parent, title, text,
            _AIO_QMessageBox.StandardButton.Yes | _AIO_QMessageBox.StandardButton.No,
            default_btn
        )
        return res == _AIO_QMessageBox.StandardButton.Yes


# =====================================================================
# MODULE: cauhinh/thietlap.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Cấu hình & Thiết lập Công Cụ Cào Truyện SangTacViet (caotruyenSTV)
Đường dẫn: tools/caotruyenSTV/cauhinh/thietlap.py
"""
import os
import sys
from PyQt6.QtCore import pyqtSignal, QObject, QThread
from PyQt6.QtWidgets import QApplication

_current_dir = os.path.dirname(os.path.abspath(__file__))        # tools/caotruyenSTV/cauhinh
_caotruyen_dir = os.path.dirname(_current_dir)                  # tools/caotruyenSTV
_tools_dir = os.path.dirname(_caotruyen_dir)                    # tools
_root_dir = os.path.dirname(_tools_dir)                         # AudioTY root
_parent_project_dir = os.path.abspath(os.path.join(_root_dir, "..", "..")) # e:\Code\audioYT


def get_caidataudio_dir() -> str:
    """Xác định thư mục cài đặt caidataudio chứa cấu hình và profile (Ưu tiên thư mục nội bộ AudioTY)"""
    if getattr(sys, 'frozen', False):
        base_dir = os.path.dirname(sys.executable)
        if os.path.exists(os.path.join(base_dir, "datacode", "caidataudio")):
            return os.path.join(base_dir, "datacode", "caidataudio")
        cand_frozen = os.path.join(base_dir, "caidataudio")
        os.makedirs(cand_frozen, exist_ok=True)
        return cand_frozen

    candidates = [
        os.path.join(_root_dir, "caidataudio"),             # Ưu tiên số 1: caidataudio riêng của AudioTY
        os.path.join(_parent_project_dir, "caidataudio"),   # Dự phòng 2: thư mục gốc project cha
        os.path.join(r"C:\audioYT", "caidataudio")          # Dự phòng 3: ổ C
    ]
    for c in candidates:
        if os.path.exists(c):
            return c

    # Mặc định luôn khởi tạo trong thư mục gốc AudioTY
    target = os.path.join(_root_dir, "caidataudio")
    os.makedirs(target, exist_ok=True)
    return target


def get_browser_profiles_parent_dir() -> str:
    """Thư mục cha chứa các Profile trình duyệt"""
    p = os.path.join(get_caidataudio_dir(), "Profile trình duyệt")
    os.makedirs(p, exist_ok=True)
    return p


class ThreadDispatcher(QObject):
    """Bộ điều phối chuyển luồng gọi callback an toàn về MainThread GUI"""
    sig = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.sig.connect(self._run)

    def _run(self, func):
        try:
            func()
        except Exception:
            pass


_global_thread_dispatcher = None


def get_thread_dispatcher():
    global _global_thread_dispatcher
    if _global_thread_dispatcher is None:
        try:
            app = QApplication.instance()
            if app and QThread.currentThread() == app.thread():
                _global_thread_dispatcher = ThreadDispatcher()
        except Exception:
            pass
    return _global_thread_dispatcher


def run_on_main_thread(func):
    """Đảm bảo callback cập nhật giao diện luôn chạy trên luồng chính GUI (PyQt6 MainThread)"""
    try:
        app = QApplication.instance()
        if app and QThread.currentThread() != app.thread():
            disp = get_thread_dispatcher()
            if disp:
                disp.sig.emit(func)
                return
            for w in app.topLevelWidgets():
                if hasattr(w, 'signal_run_on_main'):
                    w.signal_run_on_main.emit(func)
                    return
    except Exception:
        pass
    try:
        func()
    except Exception:
        pass


class MockVar:
    """Lớp giả lập Tkinter StringVar/IntVar để tương thích ngược 100% logic"""
    def __init__(self, value=None):
        self._value = value
        self.callbacks = []

    def set(self, val):
        self._value = val
        for cb in list(self.callbacks):
            run_on_main_thread(cb)

    def get(self):
        return self._value

    def trace_add(self, mode, callback):
        self.callbacks.append(callback)


class LogAreaWrapper:
    """Wrapper cho QTextEdit để tương thích với các lệnh insert/delete/see của Tkinter Text"""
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
        if scrollbar:
            scrollbar.setValue(scrollbar.maximum())


def get_installed_browsers() -> list:
    """Tự động kiểm tra các trình duyệt có sẵn trên hệ thống Windows"""
    browsers = []
    local_app_data = os.environ.get('LOCALAPPDATA', '')
    program_files = os.environ.get('ProgramFiles', 'C:\\Program Files')
    program_files_x86 = os.environ.get('ProgramFiles(x86)', 'C:\\Program Files (x86)')

    chrome_paths = [
        os.path.join(program_files, 'Google', 'Chrome', 'Application', 'chrome.exe'),
        os.path.join(program_files_x86, 'Google', 'Chrome', 'Application', 'chrome.exe'),
        os.path.join(local_app_data, 'Google', 'Chrome', 'Application', 'chrome.exe')
    ]
    if any(os.path.exists(p) for p in chrome_paths):
        browsers.append("Chrome")

    edge_paths = [
        os.path.join(program_files_x86, 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
        os.path.join(program_files, 'Microsoft', 'Edge', 'Application', 'msedge.exe')
    ]
    if any(os.path.exists(p) for p in edge_paths):
        browsers.append("Edge")

    coccoc_paths = [
        os.path.join(local_app_data, 'CocCoc', 'Browser', 'Application', 'browser.exe'),
        os.path.join(program_files, 'CocCoc', 'Browser', 'Application', 'browser.exe')
    ]
    if any(os.path.exists(p) for p in coccoc_paths):
        browsers.append("Cốc Cốc")

    brave_paths = [
        os.path.join(program_files, 'BraveSoftware', 'Brave-Browser', 'Application', 'brave.exe'),
        os.path.join(local_app_data, 'BraveSoftware', 'Brave-Browser', 'Application', 'brave.exe')
    ]
    if any(os.path.exists(p) for p in brave_paths):
        browsers.append("Brave")

    if not browsers:
        browsers = ["Chrome"]

    return browsers



# =====================================================================
# MODULE: cauhinh/giaimafont.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Giải Mã Font PUA Chống Cào Dữ Liệu SangTacViet
Đường dẫn: tools/caotruyenSTV/cauhinh/giaimafont.py
"""
import os
import tempfile
import hashlib
import urllib.request

_sangtacviet_font_cache = {}
_warned_missing_font_libs = False


def decode_sangtacviet_font(driver, text: str, logger=None) -> str:
    """
    Giải mã các ký tự font mã hóa PUA (Unicode 0xE000 - 0xF8FF) của SangTacViet
    bằng cách trích xuất font TTF từ performance entries, tính mã băm Glyph và đối chiếu font chuẩn.
    """
    global _warned_missing_font_libs
    if not text:
        return ""

    has_pua = any(0xe000 <= ord(c) <= 0xf8ff for c in text)
    if not has_pua:
        return text

    try:
        import fontTools
        import brotli
    except ImportError:
        if not _warned_missing_font_libs:
            _warned_missing_font_libs = True
            msg = "⚠️ Phát hiện ký tự font mã hóa STV nhưng máy chưa cài đặt thư viện 'fonttools' hoặc 'brotli'. Vui lòng chạy lệnh: pip install fonttools brotli"
            if logger:
                logger(msg)
            else:
                print(msg)
        return text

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
            except Exception:
                pass

            _sangtacviet_font_cache[font_url] = decode_map

        res = list(text)
        for i, c in enumerate(res):
            if c in decode_map:
                res[i] = decode_map[c]

        return "".join(res)
    except Exception as e:
        if logger:
            logger(f"Lỗi giải mã font sangtacviet: {e}")
        return text



# =====================================================================
# MODULE: xulychuong/sochuong.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Xử Lý Số Tiếng Việt, Ngoặc & Chuẩn Hóa Tiêu Đề Chương
Đường dẫn: tools/caotruyenSTV/xulychuong/sochuong.py
"""
import re
import difflib

# Nhận diện các loại ngoặc mở / đóng và cụm ngoặc
OPEN_BRACKETS = r'[\[\(\{<【「『［（〔〖]'
CLOSE_BRACKETS = r'[\]\)\}>】」』］）〕〗]'
ALL_BRACKETS = r'\[[^\]]*\]|\([^)]*\)|\{[^}]*\}|<[^>]*>|【[^】]*】|「[^」]*」|『[^』]*』|［[^］]*］|（[^）]*）|〔[^〕]*〕|〖[^〗]*〗'

VALID_NUM_WORDS = {
    'không', 'một', 'mốt', 'nhất', 'hai', 'nhị', 'ba', 'tam', 'bốn', 'tư', 'tứ',
    'năm', 'lăm', 'nhăm', 'ngũ', 'sáu', 'lục', 'bảy', 'bẩy', 'thất', 'tám', 'bát',
    'chín', 'cửu', 'mười', 'mươi', 'chục', 'thập', 'trăm', 'bách', 'nghìn', 'ngàn', 'vạn', 'linh', 'lẻ'
}

UNITS_MAP = {
    'không': 0, 'một': 1, 'mốt': 1, 'nhất': 1, 'hai': 2, 'nhị': 2, 'ba': 3, 'tam': 3,
    'bốn': 4, 'tư': 4, 'tứ': 4, 'năm': 5, 'lăm': 5, 'nhăm': 5, 'ngũ': 5, 'sáu': 6,
    'lục': 6, 'bảy': 7, 'bẩy': 7, 'thất': 7, 'tám': 8, 'bát': 8, 'chín': 9, 'cửu': 9,
    '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9
}

INVALID_STARTERS = {'mốt', 'mươi', 'chục', 'thập', 'linh', 'lẻ', 'lăm', 'nhăm'}


def parse_vietnamese_number_sequence(words):
    """
    Phân tích một chuỗi các từ tiếng Việt xem có tạo thành số hợp lệ theo ngữ pháp tiếng Việt hay không.
    Trả về (value, words_consumed). Nếu không phải số hợp lệ, trả về (None, 0).
    """
    if not words:
        return None, 0

    w0 = words[0].lower().strip(',.:-~')
    if w0 not in VALID_NUM_WORDS or w0 in INVALID_STARTERS:
        return None, 0

    n = len(words)

    def read_under_1000(start_idx):
        if start_idx >= n:
            return None, start_idx

        cur = start_idx
        w_cur = words[cur].lower().strip(',.:-~')
        if w_cur not in VALID_NUM_WORDS or w_cur in INVALID_STARTERS:
            return None, start_idx

        h = 0
        t = 0
        u = 0
        has_val = False

        # 1. Hàng trăm: [1..9] trăm
        if w_cur in UNITS_MAP and w_cur != 'không':
            if cur + 1 < n and words[cur + 1].lower().strip(',.:-~') in ['trăm', 'bách', '百']:
                h = UNITS_MAP[w_cur] * 100
                has_val = True
                cur += 2
                if cur < n:
                    w_cur = words[cur].lower().strip(',.:-~')
                else:
                    return h, cur

        # Sau hàng trăm:
        if cur < n:
            w_cur = words[cur].lower().strip(',.:-~')
            # 2a. linh / lẻ [1..9]
            if w_cur in ['linh', 'lẻ']:
                if cur + 1 < n:
                    w_next = words[cur + 1].lower().strip(',.:-~')
                    if w_next in UNITS_MAP:
                        u = UNITS_MAP[w_next]
                        has_val = True
                        cur += 2
                        return h + u, cur
                return (h, cur) if has_val else (None, start_idx)

            # 2b. mười [1..9]
            elif w_cur == 'mười':
                t = 10
                has_val = True
                cur += 1
                if cur < n:
                    w_next = words[cur].lower().strip(',.:-~')
                    if w_next in UNITS_MAP and w_next not in ['không', 'mốt']:
                        u = UNITS_MAP[w_next]
                        cur += 1
                return h + t + u, cur

            # 2c. [2..9] mươi [1..9]
            elif w_cur in UNITS_MAP and w_cur != 'không':
                if cur + 1 < n and words[cur + 1].lower().strip(',.:-~') in ['mươi', 'chục', 'thập', '十']:
                    t = UNITS_MAP[w_cur] * 10
                    has_val = True
                    cur += 2
                    if cur < n:
                        w_next = words[cur].lower().strip(',.:-~')
                        if w_next in UNITS_MAP and w_next != 'không':
                            u = UNITS_MAP[w_next]
                            cur += 1
                    return h + t + u, cur
                elif not has_val:
                    u = UNITS_MAP[w_cur]
                    has_val = True
                    cur += 1
                    return u, cur
            elif w_cur == 'không' and not has_val:
                cur += 1
                return 0, cur

        if has_val:
            return h + t + u, cur
        return None, start_idx

    first_part, cur_idx = read_under_1000(0)
    if first_part is None:
        return None, 0

    if cur_idx < n and words[cur_idx].lower().strip(',.:-~') in ['nghìn', 'ngàn', '千']:
        thousands = first_part * 1000
        cur_idx += 1
        second_part, final_idx = read_under_1000(cur_idx)
        if second_part is not None:
            return thousands + second_part, final_idx
        return thousands, cur_idx

    return first_part, cur_idx


def parse_vn_text_num(s):
    if not s:
        return None
    words = s.lower().strip().split()
    val, _ = parse_vietnamese_number_sequence(words)
    return val


def extract_vietnamese_spelled_number(clean):
    """Bóc tách số thứ tự chương được viết bằng chữ tiếng Việt (VD: Thứ mười sáu, Chương một)"""
    if not clean:
        return None, None
    clean_strip = clean.strip()

    # 1. Có tiền tố rõ ràng
    m_pfx = re.match(r'^(?:Thứ|Thu|Đệ|De|Chương|Chapter|Hồi|Tiết|Tập)\s+', clean_strip, flags=re.IGNORECASE)
    if m_pfx:
        rem = clean_strip[m_pfx.end():].strip()
        m_dig = re.match(r'^(\d+)\s*(?:chương\b|chuong\b|[:：\-\–\—~～,，.]|\s+|$)', rem, flags=re.IGNORECASE)
        if m_dig:
            num = int(m_dig.group(1))
            prefix = clean_strip[:m_pfx.end() + m_dig.end()]
            return num, prefix
        words = rem.split()
        val, consumed = parse_vietnamese_number_sequence(words)
        if val is not None and val > 0:
            consumed_str = ' '.join(words[:consumed])
            pat = r'^(?:Thứ|Thu|Đệ|De|Chương|Chapter|Hồi|Tiết|Tập)\s+(?:' + r'\s+'.join([re.escape(w) for w in words[:consumed]]) + r')(?:\s*chương)?(?:\s*[:：\-\–\—~～,，.]|\s+|$)'
            m_full = re.match(pat, clean_strip, flags=re.IGNORECASE)
            prefix = m_full.group(0) if m_full else clean_strip[:m_pfx.end() + len(consumed_str)]
            return val, prefix

    # 2. Không có tiền tố (chỉ chấp nhận khi có từ 'chương', hoặc dấu phân cách, hoặc đứng một mình)
    words = clean_strip.split()
    if words:
        w0 = words[0].lower().strip(',.:-~')
        if w0 in VALID_NUM_WORDS and w0 not in INVALID_STARTERS:
            val, consumed = parse_vietnamese_number_sequence(words)
            if val is not None and val > 0:
                has_chap_word = len(words) > consumed and words[consumed].lower().startswith('chương')
                last_word = words[consumed - 1]
                rem_after = clean_strip[len(' '.join(words[:consumed])):].lstrip()
                has_punct = (last_word[-1] in ':：-–—~～,，.') or bool(re.match(r'^[:：\-\–\—~～,，.]', rem_after))
                is_standalone = (consumed == len(words))

                if has_chap_word or has_punct or is_standalone:
                    consumed_str = ' '.join(words[:consumed])
                    pat = r'^(?:' + r'\s+'.join([re.escape(w) for w in words[:consumed]]) + r')(?:\s*chương)?(?:\s*[:：\-\–\—~～,，.]|\s+|$)'
                    m_full = re.match(pat, clean_strip, flags=re.IGNORECASE)
                    prefix = m_full.group(0) if m_full else clean_strip[:len(consumed_str)]
                    return val, prefix

    return None, None


def clean_chapter_header(lines, chapter_title, organizer=None):
    """Làm sạch tiêu đề chương lặp lại ở đầu văn bản nội dung chương truyện."""
    if lines is None:
        return "" if isinstance(lines, str) else []

    try:
        pass
    except (ImportError, ValueError):
        pass
    org = organizer or NovelChapterOrganizer()
    is_str_input = isinstance(lines, str)
    raw_lines = lines.splitlines() if is_str_input else lines

    cleaned_lines = []
    content_started = False
    watermark_re = re.compile(
        r'(?i)(?:^@?Bạn đang đọc|Đọc\s*(?:truyện\s*)?tại|sangtacviet|'
        r'Tải\s*ảnh\s*[:：]|Scan\s*[:：]|'
        r'đọc\s*sách[!！]|(?:Mạo\s*xưng|nạp)\s*\d+.*(?:VIP|vé\s*điểm)|VIP\s*vé\s*điểm|'
        r'[\(\{（【\[]?\s*Thời\s*gian\s*hoạt\s*động\s*[:：])'
    )
    for i, line in enumerate(raw_lines):
        line_strip = line.strip()
        if not line_strip:
            if content_started:
                cleaned_lines.append(line)
            continue
        if watermark_re.search(line_strip):
            continue
        if not content_started and i < 8:
            line_lower = line.lower()
            if '[convert]' in line_lower:
                continue

            is_hdr_match = False
            line_num = org.extract_main_number(line_strip)
            title_num = org.extract_main_number(chapter_title) if chapter_title else None
            clean_l = org.clean_title_for_display(line_strip).lower()
            clean_t = org.clean_title_for_display(chapter_title).lower() if chapter_title else ""

            # 1. Trùng số chương và có dấu hiệu tiêu đề
            if line_num is not None and title_num is not None and line_num == title_num:
                if (clean_l and clean_t and (clean_l == clean_t or clean_l in clean_t or clean_t in clean_l)) or \
                   re.match(r'^(?:' + ALL_BRACKETS + r'|\s*)*(?:chương|chapter|thứ|thu|hồi|tiết|第)', line_lower) or \
                   re.match(r'^\s*(?:' + OPEN_BRACKETS + r'|\d+\s*[,~.:：\-\–\—\)])', line_strip):
                    is_hdr_match = True

            # 2. Hoặc trùng tiêu đề sạch sau khi bóc tách
            if not is_hdr_match and clean_l and clean_t:
                if clean_l == clean_t or (len(clean_l) >= 4 and clean_l in clean_t) or (len(clean_t) >= 4 and clean_t in clean_l):
                    is_hdr_match = True

            # 3. Hoặc cả hai đều là Notice hoặc Prologue trùng nhau
            if not is_hdr_match:
                if (org.is_notice(line_strip) and (not chapter_title or org.is_notice(chapter_title))) or \
                   (org.is_prologue(line_strip) and (not chapter_title or org.is_prologue(chapter_title))):
                    if not clean_t or clean_l == clean_t or clean_l in clean_t or clean_t in clean_l:
                        is_hdr_match = True

            if is_hdr_match:
                continue
            content_started = True
            cleaned_lines.append(line)
        else:
            content_started = True
            cleaned_lines.append(line)

    if is_str_input:
        return "\n".join(cleaned_lines)
    return cleaned_lines


def get_canonical_chapter_title(current_chap, raw_title="", stv_canonical_chapters=None, organizer=None, cur_cid=None, force_seq=False):
    """
    Đối soát và chuẩn hóa tiêu đề chương giữa raw_title (DOM reader) và STV Canonical TOC.
    Chuẩn hóa các định dạng [36] Chương 82:, Thứ 1 chương, 1~, 1,, 「1」 về định dạng chuẩn 'Chương {num}: {tên}'.
    """
    try:
        pass
    except (ImportError, ValueError):
        pass
    org = organizer or NovelChapterOrganizer()
    canon_list = stv_canonical_chapters
    canon_title = ""
    if canon_list and isinstance(canon_list, list):
        canon_item = None
        has_ch0 = isinstance(canon_list[0], dict) and (canon_list[0].get('chap_num') == 0)

        # 1. Ưu tiên tuyệt đối khớp theo CID thực tế (chính xác 100% dù có phần, trùng số hay khuyết chương)
        cid_str = str(cur_cid).strip() if cur_cid else ""
        if cid_str and cid_str not in ('0', '1'):
            for item in canon_list:
                if isinstance(item, dict) and str(item.get('cid', '')).strip() == cid_str:
                    canon_item = item
                    break

        # 2. Nếu bật force_seq (truyện có phần / đánh số tuần tự), ưu tiên tra theo chỉ số mảng trước
        if not canon_item and force_seq and current_chap is not None:
            idx = current_chap if has_ch0 else (current_chap - 1)
            if 0 <= idx < len(canon_list):
                canon_item = canon_list[idx]

        # 3. Truyện không phần: tìm theo chap_num khớp current_chap
        if not canon_item:
            for item in canon_list:
                if isinstance(item, dict):
                    num = item.get('chap_num')
                    if num is None:
                        num = org.extract_main_number(item.get('title', ''))
                        item['chap_num'] = num
                    if num == current_chap:
                        canon_item = item
                        break

        if not canon_item and current_chap is not None:
            if current_chap == 0 and len(canon_list) > 0 and isinstance(canon_list[0], dict) and canon_list[0].get('chap_num') in (0, None):
                canon_item = canon_list[0]
            elif 1 <= current_chap <= len(canon_list):
                if has_ch0:
                    if current_chap < len(canon_list):
                        canon_item = canon_list[current_chap]
                else:
                    canon_item = canon_list[current_chap - 1]

        if canon_item:
            if isinstance(canon_item, dict):
                canon_title = canon_item.get('title', '').strip()
            elif isinstance(canon_item, str):
                canon_title = canon_item.strip()

    if not raw_title or raw_title in ["_", "...", ""] or "đang tải" in raw_title.lower():
        return canon_title if canon_title else f"Chương {current_chap}"

    is_notice_or_phu = org.is_notice(raw_title)

    if not is_notice_or_phu:
        raw_num = org.extract_main_number(raw_title)

        if raw_num is not None and current_chap > 10 and raw_num != current_chap:
            sub_raw = org.clean_title_for_display(raw_title).strip()
            sub_canon = org.clean_title_for_display(canon_title).strip() if canon_title else ""
            c_num = org.extract_main_number(canon_title) if canon_title else None

            # Trường hợp A: Tác giả reset số chương về 1 (hoặc <= 3) ở Quyển/Phần mới
            if raw_num <= 3:
                # Giữ nguyên đúng tiêu đề chương gốc của tác giả để nhận biết
                return f"Chương {raw_num}: {sub_raw}" if sub_raw else raw_title

            # Trường hợp B: Số chương lệch do tác giả gõ nhầm 1 số hoặc lệch chương 0
            is_adjacent = abs(raw_num - current_chap) == 1
            is_similar_subtitle = False
            if sub_raw and sub_canon:
                sr_low = sub_raw.lower()
                sc_low = sub_canon.lower()
                if sr_low in sc_low or sc_low in sr_low:
                    is_similar_subtitle = True
                else:
                    if difflib.SequenceMatcher(None, sr_low, sc_low).ratio() >= 0.5:
                        is_similar_subtitle = True

            if canon_title and (c_num is None or c_num == current_chap) and (is_adjacent or is_similar_subtitle):
                return canon_title

            # Trường hợp C: Lệch từ 2 chương trở lên và subtitle KHÔNG tương đồng
            return f"Chương {raw_num}: {sub_raw}" if sub_raw else raw_title

        if raw_num is not None:
            sub_title = org.clean_title_for_display(raw_title)
            return f"Chương {raw_num}: {sub_title}" if sub_title else f"Chương {raw_num}"

    return raw_title



# =====================================================================
# MODULE: xulychuong/tochuctruyen.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Bộ Tổ Chức & Phân Tích Cấu Trúc Chương Truyện (NovelChapterOrganizer)
Đường dẫn: tools/caotruyenSTV/xulychuong/tochuctruyen.py
"""
import os
import re
import json
import unicodedata

try:
    pass
except (ImportError, ValueError):
    pass


class NovelChapterOrganizer:
    """Bộ máy phân tích, gom nhóm 10 chương và quản lý phân chia Phần/Quyển cho truyện"""

    def __init__(self, start_chap=1, directory=None, force_sequence=False, auto_part=False):
        self.force_sequence = force_sequence
        self.auto_part = False  # Khóa cứng không phân chia phần (luôn cào liên tục)
        self.current_part = 1
        self.chap_in_part = max(0, start_chap - 1)
        self.last_global_chap = None
        self.last_result = None
        self.has_seen_numbered = (start_chap > 1)
        self.fallback_counter = max(0, start_chap - 1)
        self.start_chap = start_chap
        self.directory = directory
        self.last_title = ""

        # Nếu có thư mục sẵn, kiểm tra xem đã có part nào trước đó không (chỉ quét khi không ép tuần tự)
        if not self.force_sequence and directory and os.path.exists(directory):
            self.scan_existing_parts(directory, start_chap)

    def set_current_part(self, new_part):
        """Khóa cứng không phân chia phần: Số chương luôn đếm tăng dần liên tục, không bao giờ reset về 1."""
        self.current_part = 1

    def scan_existing_parts(self, directory=None, start_chap=None):
        target_dir = directory or getattr(self, 'directory', None)
        target_start = start_chap if start_chap is not None else getattr(self, 'start_chap', 1)
        if not target_dir or not os.path.exists(target_dir):
            return

        if target_start <= 1:
            self.current_part = 1
            self.chap_in_part = 0
            return

        # 1. Đọc lịch sử từ file JSON nếu có
        hist_file = os.path.join(target_dir, "lich_su_cao.json")
        if os.path.exists(hist_file):
            try:
                with open(hist_file, 'r', encoding='utf-8') as f:
                    hdata = json.load(f)
                if hdata.get("last_part"):
                    self.current_part = hdata.get("last_part", 1)
                if hdata.get("last_chap_in_part") is not None:
                    self.chap_in_part = hdata.get("last_chap_in_part", 0)
            except Exception:
                pass

        # 2. Quét thực tế các file để đối soát số phần & số chương lớn nhất
        max_p = self.current_part
        max_chap_in_latest = self.chap_in_part
        try:
            for f in os.listdir(target_dir):
                bname = f.lower()
                if "phu" in bname or "ch0-ch0" in bname:
                    continue
                m_new = re.search(r'-p(\d+)\.txt$', f, re.IGNORECASE)
                m_old = re.match(r'^P(\d+)\-', f)
                p_num = int(m_new.group(1)) if m_new else (int(m_old.group(1)) if m_old else 1)

                if p_num > max_p:
                    max_p = p_num
                    max_chap_in_latest = 0
                if p_num == max_p:
                    m_ch = re.search(r'ch\d+\-ch(\d+)(?:-p\d+)?\.txt$', f, re.IGNORECASE)
                    if m_ch:
                        max_chap_in_latest = max(max_chap_in_latest, int(m_ch.group(1)))
            self.current_part = max_p
            if target_start > 1 and max_chap_in_latest > 0:
                self.chap_in_part = max(self.chap_in_part, max_chap_in_latest)
        except Exception:
            pass

    def is_opening_prologue(self, title):
        """Phân biệt Chương mở đầu / Tiết tử (đầu phần mới) với các loại chương phụ/kết thúc khác."""
        if not title:
            return False
        t = unicodedata.normalize('NFC', title.strip().lower())
        opening_kws = [
            'chương mở đầu', 'mở đầu', 'tiết tử', 'lời nói đầu',
            'lời tựa', 'dẫn nhập', 'prologue', 'chương 0', 'quyển mở đầu'
        ]
        clean = re.sub(rf'^(?:{ALL_BRACKETS})\s*', '', t).strip()
        if any(clean == kw or clean.startswith(kw) for kw in opening_kws):
            return True
        if re.match(r'^0\s*[,，~～.。．:：\-\–\—\s]', clean):
            return True
        return False

    def is_prologue(self, title):
        if not title:
            return False
        t = unicodedata.normalize('NFC', title.strip().lower())
        prologue_keywords = [
            'chương mở đầu', 'mở đầu', 'tiết tử', 'lời nói đầu',
            'lời tựa', 'dẫn nhập', 'prologue', 'chương 0', 'quyển mở đầu',
            'giới thiệu', 'lời giới thiệu', 'bối cảnh', 'nhân vật',
            'màn cuối cùng', 'màn cuối', 'hồi cuối', 'vĩ thanh', 'epilogue', 'hậu ký'
        ]
        clean = re.sub(rf'^(?:{ALL_BRACKETS})\s*', '', t).strip()
        if any(kw == clean or clean.startswith(kw) for kw in prologue_keywords):
            return True
        if re.match(r'^0\s*[,，~～.。．:：\-\–\—\s]', clean):
            return True
        return False

    def is_notice(self, title, has_chapter_number=False):
        """Nhận diện chương phụ/thông báo/ngoại truyện."""
        if not title:
            return False
        t = unicodedata.normalize('NFC', title.strip().lower())
        if re.match(r'^(?:' + ALL_BRACKETS + r')?\s*(?:phụ\s*[:\-\s~～]|phụ\s*chương|phụ\s*lục|phiên\s*ngoại|ngoại\s*truyện|tiết\s*tử|nhân\s*vật\s*biểu|thiết\s*lập)', t, re.IGNORECASE):
            return True

        clean = re.sub(rf'^(?:{ALL_BRACKETS})\s*', '', t).strip()
        clean_body = re.sub(r'^(?:(?:chương|chapter|thứ|thu|hồi|tiết)\s*\d+\s*(?:chương)?|\d+)\s*[:：\-\–\—\s~～.,，]*', '', clean, flags=re.IGNORECASE).strip()

        if re.search(r'\bnhập\s*v(?:ip)?\b', clean, re.IGNORECASE):
            if not has_chapter_number or re.search(r'^(?:thông\s*báo\s*)?nhập\s*v(?:ip)?\b', clean_body, re.IGNORECASE):
                return True

        if not has_chapter_number:
            if re.search(r'(?:tranh|ảnh|hình)\s*minh\s*h[oọ]a', clean, re.IGNORECASE) or \
               re.search(r'\b(?:ai\s*tranh|tập\s*ảnh|tập\s*tranh|bản\s*đồ|map)\b', clean, re.IGNORECASE) or \
               re.search(r'\d+\s*(?:chương|tấm|bức|trang|bản)?\s*(?:ai\s*)?(?:tranh|ảnh|hình)\s*(?:minh\s*h[oọ]a)?', clean, re.IGNORECASE):
                return True

        if has_chapter_number:
            numbered_notice_keywords = [
                'thông báo', 'lên khung cảm ngôn', 'thượng giá cảm ngôn', 'cảm ngôn',
                'lên khung cảm nghĩ', 'cảm nghĩ', 'lên khung', 'thuyết minh', 'kết thúc cảm nghĩ',
                'tác giả có lời', 'hoãn càng', 'tập thể nghỉ', 'nghỉ phép', 'đẩy sách',
                'không nên nhìn', 'phụ chương', 'phụ lục', 'phiên ngoại', 'ngoại truyện'
            ]
            if any(clean_body == kw or clean_body.startswith(kw) for kw in numbered_notice_keywords):
                return True
            return False

        unnum_anywhere_keywords = [
            'lên khung', 'thông báo', 'cảm ngôn', 'kẹt văn',
            'cầu phiếu', 'cầu hoa', 'cầu đề cử', 'cầu ủng hộ', 'nguyệt phiếu',
            'thượng giá', 'tác giả có lời', 'cuối năm tổng kết', 'tổng kết',
            'hoãn càng', 'tập thể nghỉ', 'đẩy sách', 'hạn miễn',
            'không nên nhìn', 'phụ chương', 'phụ lục',
            'ngoại truyện', 'phiên ngoại', 'hậu ký',
            'cảm nghĩ', 'lẩm bẩm', 'sách mới',
            'nghỉ phép', 'cảm tạ', 'đôi lời', 'xin lỗi', 'thư xin lỗi', 'tạ lỗi',
            'thông cáo', 'thông tri', 'trì hoãn', 'tạm dừng', 'xin nghỉ', 'nghỉ càng',
            'nhân vật biểu', 'thiết lập', 'độc giả', 'thuyết minh',
            'đổi mới', 'truyền sai', 'nhãn hiệu', 'treo thưởng',
            'số liệu tư liệu', 'tư liệu', 'biến động', 'sơ đồ', 'tiến giai',
            'tổng võ', 'quảng cáo', 'giới thiệu vắn tắt', 'mở hố',
            'tranh minh hoạ', 'tranh minh họa', 'ảnh minh hoạ', 'ảnh minh họa',
            'hình minh hoạ', 'hình minh họa', 'ai tranh', 'ai minh hoạ', 'ai minh họa',
            'bản đồ', 'tập ảnh', 'tập tranh', 'thiết lập nhân vật', 'nhân vật đồ giám'
        ]
        if any(kw in clean for kw in unnum_anywhere_keywords):
            return True

        return False

    def extract_main_number(self, title):
        if not title:
            return None
        t = unicodedata.normalize('NFC', title.strip())

        if ' / ' in t:
            t = t.split(' / ')[-1].strip()
        elif '/' in t and not t.startswith('http'):
            parts = t.split('/')
            if len(parts) == 2 and len(parts[0]) > 3:
                t = parts[1].strip()

        clean = re.sub(
            rf'^(?:(?:{ALL_BRACKETS})\s*)+(?=(?:Chương|Chuong|Chapter|Thứ|Thu|Đệ|De|Hồi|Tiết|Tập|第|\d+\s*[,，~～.。．:：\-\–\—\)]|{OPEN_BRACKETS}\s*\d+\s*{CLOSE_BRACKETS}))',
            '', t, flags=re.IGNORECASE
        ).strip()

        clean_sub = re.sub(r'^(?:' + OPEN_BRACKETS + r'|\s*)?(?:\b(?:Phần|Quyển|Volume|Vol\.?)\b|\bP\.?|卷)\s*\d+[\s:.\-~～' + CLOSE_BRACKETS[1:-1] + r']*', '', clean, flags=re.IGNORECASE).strip()
        if clean_sub and (re.search(r'\d+', clean_sub) or any(clean_sub.lower().startswith(w) for w in VALID_NUM_WORDS)):
            clean = clean_sub

        m_pn_num = re.match(r'^(?:Phiên\s+ngoại|Ngoại\s+truyện|Phụ\s+chương|Tiền\s+truyện|Hậu\s+truyện|Trứng\s+màu|PN)\s*(\d+)[\s:.\-~～\–\—]', clean, flags=re.IGNORECASE)
        if m_pn_num and int(m_pn_num.group(1)) < 10000:
            return int(m_pn_num.group(1))

        clean_pn = re.sub(r'^(?:(?:Phiên\s+ngoại|Ngoại\s+truyện|Phụ\s+chương|Tiền\s+truyện|Hậu\s+truyện|Trứng\s+màu|PN)\b[\s:.\-~～\–\—]*)+', '', clean, flags=re.IGNORECASE).strip()
        if clean_pn and (re.search(r'\d+', clean_pn) or any(clean_pn.lower().startswith(w) for w in VALID_NUM_WORDS)):
            clean = clean_pn

        m_vol_chap = re.match(r'^\d+\s+(?:Chương|Chapter|Chuong)\s*(\d+)', clean, flags=re.IGNORECASE)
        if m_vol_chap:
            return int(m_vol_chap.group(1))

        val_spelled, _ = extract_vietnamese_spelled_number(clean)
        if val_spelled is not None and val_spelled < 10000:
            return val_spelled

        m = re.match(r'^(?:Chương|Chuong|Chapter|Thứ|Thu|Đệ|De|Hồi|Tiết|Tập|Thiết lập lại|Đặt lại|Reset)\s*(\d+)', clean, flags=re.IGNORECASE)
        if m:
            return int(m.group(1))

        m = re.match(r'^(?:' + ALL_BRACKETS + r'|\s*)*(?:Chương|Chuong|Chapter|Thứ|Thu|Đệ|De|Hồi|Tiết|Tập)\s*(\d+)', clean, flags=re.IGNORECASE)
        if m:
            return int(m.group(1))

        # Các tiêu đề phụ / thông báo / tranh minh họa không có tiền tố Chương rõ ràng -> Bỏ qua không bóc tách số
        if self.is_notice(title, has_chapter_number=False):
            return None

        m = re.match(r'^' + OPEN_BRACKETS + r'\s*(\d+)\s*' + CLOSE_BRACKETS, clean)
        if m and int(m.group(1)) < 10000:
            return int(m.group(1))

        m = re.match(r'^\s*(\d+)\s*[,，~～.。．:：\-\–\—\)]\s*', clean)
        if m and int(m.group(1)) < 10000:
            return int(m.group(1))

        m = re.search(r'第\s*(\d+)\s*[章回节]', clean)
        if m:
            return int(m.group(1))

        m = re.match(r'^\s*(\d+)\s+[^\d\s]', clean)
        if m and int(m.group(1)) < 10000:
            rest = clean[m.end(1):].strip()
            # Bỏ qua nếu sau số là 'chương/chuong' nhưng lại là tranh minh họa, cảm nghĩ, cảm ngôn, thông báo...
            if re.match(r'^(?:chương|chuong)\s+(?:ai|tranh|ảnh|hình|cảm\s*ngôn|cảm\s*nghĩ|tổng\s*kết|thông\s*báo|ngoại\s*truyện|phụ|tiết\s*tử|lên\s*khung|đổi\s*mới)', rest, re.IGNORECASE):
                return None
            if self.is_notice(clean, has_chapter_number=False):
                return None
            return int(m.group(1))

        m = re.match(r'^\s*(\d+)\s*$', clean)
        if m and int(m.group(1)) < 10000:
            return int(m.group(1))

        return None

    def clean_title_for_display(self, title, full=False):
        if not title:
            return ""
        t = unicodedata.normalize('NFC', title.strip())

        if ' / ' in t:
            t = t.split(' / ')[-1].strip()

        t = re.sub(
            rf'^(?:(?:{ALL_BRACKETS})\s*)+(?=(?:Chương|Chuong|Chapter|Thứ|Thu|Đệ|De|Hồi|Tiết|Tập|第|\d+\s*[,，~～.。．:：\-\–\—\)]|{OPEN_BRACKETS}\s*\d+\s*{CLOSE_BRACKETS}))',
            '', t, flags=re.IGNORECASE
        ).strip()

        clean_sub = re.sub(r'^(?:' + OPEN_BRACKETS + r'|\s*)?(?:\b(?:Phần|Quyển|Volume|Vol\.?)\b|\bP\.?|卷)\s*\d+[\s:.\-~～' + CLOSE_BRACKETS[1:-1] + r']*', '', t, flags=re.IGNORECASE).strip()
        if clean_sub:
            t = clean_sub

        t = re.sub(r'^' + OPEN_BRACKETS + r'\s*\d+\s*' + CLOSE_BRACKETS + r'[\s:.\-~～,，]*', '', t).strip()
        t = re.sub(rf'^(?:(?:{ALL_BRACKETS})\s*)+', '', t).strip()

        m_pn_chap = re.match(r'^(?:Phiên\s+ngoại|Ngoại\s+truyện|Phụ\s+chương|Tiền\s+truyện|Hậu\s+truyện|Trứng\s+màu|PN)\s*(?:Chương|Chapter|Thứ|Thu)\s*\d+\s*(?:chương)?\s*[:：\-\–\—\s~～,，.]*', t, flags=re.IGNORECASE)
        if m_pn_chap:
            t = 'Phiên ngoại: ' + t[m_pn_chap.end():].strip()
        else:
            m_pn_num = re.match(r'^(?:Phiên\s+ngoại|Ngoại\s+truyện|Phụ\s+chương|Tiền\s+truyện|Hậu\s+truyện|Trứng\s+màu|PN)\s*(\d+)\s*[:：\-\–\—\s~～,，.]*', t, flags=re.IGNORECASE)
            if m_pn_num:
                t = f'Phiên ngoại {m_pn_num.group(1)}: ' + t[m_pn_num.end():].strip()
            else:
                m_vc = re.match(r'^\d+\s+(?:Chương|Chapter|Chuong)\s*\d+\s*[:：\-\–\—\s~～,，.]*', t, flags=re.IGNORECASE)
                if m_vc:
                    t = t[m_vc.end():].strip()
                else:
                    _, prefix_spelled = extract_vietnamese_spelled_number(t)
                    if prefix_spelled:
                        t = t[len(prefix_spelled):].strip()
                    else:
                        t = re.sub(r'^(?:Chương|Chapter|Thứ|Thu|Hồi|Tiết|Tập|Thiết lập lại|Đặt lại|Reset)\s*\d+\s*(?:chương)?\s*[:：\-\–\—\s~～,，.]*', '', t, flags=re.IGNORECASE).strip()

        t = re.sub(r'^第\s*\d+\s*[章回节]\s*[:：\-\–\—\s~～,，.]*', '', t).strip()
        t = re.sub(r'^\d+\s*[,，~～.:：\-\–\—/|｜\)]+\s*', '', t).strip()
        t = re.sub(r'^\d+\s+', '', t).strip()
        t = re.sub(r'^[:：\-\–\—\s~～.,，/|｜\)]+', '', t).strip()
        t = re.sub(r'\s*[\-–—|｜]\s*(?:sangtacviet(?:\.pro|\.com)?|stv|đọc truyện(?:\s*online)?|bản cv|convert|truyencv)\s*$', '', t, flags=re.IGNORECASE).strip()

        if full:
            num = self.extract_main_number(title)
            if num is not None:
                return f"Chương {num}: {t}" if t else f"Chương {num}"
        return t

    def process(self, title, current_chap=None):
        title = (title or "").strip()

        if (
            current_chap is not None
            and current_chap == self.last_global_chap
            and title == getattr(self, 'last_title', '')
            and self.last_result
        ):
            return self.last_result

        missing_chaps = []
        is_no_num = False
        main_num = self.extract_main_number(title)
        if self.force_sequence:
            is_no_num = (main_num is None and not self.is_prologue(title) and (current_chap is None or current_chap > 0))
            if current_chap is not None and isinstance(current_chap, int) and current_chap >= 0:
                cur_seq = current_chap
            else:
                cur_seq = self.chap_in_part + 1
            if cur_seq > 0:
                self.chap_in_part = max(self.chap_in_part, cur_seq)
        else:
            is_no_num = (main_num is None and not self.is_prologue(title))
            if current_chap == 0 or (self.chap_in_part == 0 and (main_num is None or main_num == 0) and not self.has_seen_numbered):
                cur_seq = 0
                self.chap_in_part = 0
            elif main_num is not None and main_num > 0:
                self.has_seen_numbered = True

                if main_num <= self.chap_in_part:
                    # Gặp truyện chia phần (web đánh số lại từ chương 1) hoặc trùng số: cứ đếm tiếp tục, không reset về 1!
                    if current_chap is not None and isinstance(current_chap, int) and current_chap > self.chap_in_part:
                        cur_seq = current_chap
                    else:
                        cur_seq = self.chap_in_part + 1
                    self.chap_in_part = max(self.chap_in_part, cur_seq)

                elif main_num > self.chap_in_part + 1:
                    gap = main_num - (self.chap_in_part + 1)
                    last_t = getattr(self, 'last_title', '')
                    clean_cur = self.clean_title_for_display(title)
                    clean_last = self.clean_title_for_display(last_t)
                    stem_cur = re.sub(r'[\s\d~～.:：\-\–\—]+$', '', clean_cur).strip()
                    stem_last = re.sub(r'[\s\d~～.:：\-\–\—]+$', '', clean_last).strip()
                    is_same_series = bool(stem_cur and stem_last and (stem_cur == stem_last or stem_cur in stem_last or stem_last in stem_cur))

                    if is_same_series or gap > 5:
                        cur_seq = self.chap_in_part + 1
                        self.chap_in_part = cur_seq
                    else:
                        missing_chaps = list(range(max(1, self.chap_in_part + 1), main_num))
                        cur_seq = main_num
                        self.chap_in_part = cur_seq
                else:
                    cur_seq = main_num
                    self.chap_in_part = cur_seq
            else:
                cur_seq = max(1, self.chap_in_part)

        self.last_title = title

        if cur_seq == 0:
            group_start = 0
        else:
            group_start = ((cur_seq - 1) // 10) * 10 + 1

        # Khóa cứng không sinh hậu tố -pX
        part_suffix = ""

        if cur_seq == 0:
            filename = f"ch0-ch0{part_suffix}.txt"
        else:
            filename = f"ch{group_start}-ch{cur_seq}{part_suffix}.txt"

        t = self.clean_title_for_display(title)
        if cur_seq == 0:
            disp_title = f'Chương 0: {t}' if t else 'Chương 0'
        elif is_no_num:
            disp_title = t if t else title
        elif t and re.match(r'^(?:chương|chapter|thứ|thu|hồi|tiết|\d+)', t, re.IGNORECASE):
            disp_title = t
        elif main_num is not None:
            # Giữ đúng tiêu đề chương gốc của tác giả (vd: Chương 1: Sự khởi đầu mới) để người đọc/nghe nhận biết chính xác
            disp_title = f'Chương {main_num}: {t}' if t else f'Chương {main_num}'
        else:
            disp_title = f'Chương {cur_seq}: {t}' if t else f'Chương {cur_seq}'

        res = {
            'type': 'phu' if is_no_num else 'main',
            'is_no_num': is_no_num,
            'file': filename,
            'title': disp_title,
            'part': self.current_part,
            'part_suffix': part_suffix,
            'chap_in_part': cur_seq,
            'chap_num': cur_seq,
            'group_start': group_start,
            'missing_chaps': missing_chaps
        }

        self.last_global_chap = current_chap
        self.last_result = res
        return res

    @classmethod
    def analyze_novel_parts(cls, chapters_list):
        """
        Phân tích danh sách chương (Mục lục) để phát hiện truyện có chia phần/quyển trên SangTacViet.
        Quy luật thực tế theo kiến trúc analysis_stv:
        - Bỏ qua các chương thông báo / cảm ngôn / tranh minh họa (is_notice).
        - Phát hiện Chương 1 lặp lại (seen_c1 >= 2) sau khi đã cào từ 10 chương trở lên.
        - Hoặc số chương giảm đột ngột từ > 15 xuống <= 3.
        - Tuyệt đối không dùng regex từ khóa Quyển/Phần/Tập/Volume.
        """
        if not chapters_list or not isinstance(chapters_list, list) or len(chapters_list) < 2:
            return False, "Không đủ dữ liệu chương để phân tích (mặc định truyện thường)"

        organizer = cls() if isinstance(cls, type) else cls

        seen_c1 = 0
        prev_num = None
        highest_chap_num = 0

        for i, item in enumerate(chapters_list):
            title = ""
            num = None
            if isinstance(item, dict):
                title = (item.get('title') or '').strip()
                num = item.get('chap_num')
            elif isinstance(item, str):
                title = item.strip()

            title = unicodedata.normalize('NFC', title)
            if organizer.is_notice(title):
                continue

            if num is None and title:
                num = organizer.extract_main_number(title)

            if num is not None and num > 0:
                if num == 1:
                    seen_c1 += 1
                    if i >= 10 and seen_c1 >= 2:
                        reason = f"Phát hiện Chương 1 lặp lại ở vị trí thứ #{i + 1} (sau khi đã đạt Chương {highest_chap_num}): '{title[:50]}'"
                        return True, reason

                if prev_num is not None:
                    if prev_num > 15 and num <= 3:
                        reason = f"Phát hiện số chương giảm đột ngột từ {prev_num} xuống {num} tại vị trí thứ #{i + 1}: '{title[:50]}'"
                        return True, reason

                prev_num = num
                highest_chap_num = max(highest_chap_num, num)

        return False, f"Mục lục đánh số tăng dần liên tục ({len(chapters_list)} chương, không có chia phần)"



# =====================================================================
# MODULE: mangstv/phanthichhost.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Hồ sơ phân tích cấu trúc và đặc tính kỹ thuật của từng nguồn truyện trên SangTacViet.
"""

import urllib.parse


class STVHostProfile:
    """Hồ sơ phân tích cấu trúc và đặc tính kỹ thuật của từng nguồn truyện trên SangTacViet"""
    def __init__(
        self,
        host_code: str,
        name: str,
        vietnamese_name: str,
        dynamic_next: bool = False,
        has_pua_font: bool = False,
        min_content_length: int = 150,
        check_gotox_button: bool = False,
        trusted_click_required: bool = False,
        reversed_chapter_list: bool = False,
        special_tags: list = None,
        custom_font_family: str = "",
        general_mechanisms: list = None,
        specific_mechanisms: list = None,
        limitations_and_bugs: list = None,
        solutions_and_fixes: list = None,
    ):
        self.host_code = host_code
        self.name = name
        self.vietnamese_name = vietnamese_name
        self.dynamic_next = dynamic_next
        self.has_pua_font = has_pua_font
        self.min_content_length = min_content_length
        self.check_gotox_button = check_gotox_button
        self.trusted_click_required = trusted_click_required
        self.reversed_chapter_list = reversed_chapter_list
        self.special_tags = special_tags or []
        self.custom_font_family = custom_font_family
        self.general_mechanisms = general_mechanisms or [
            "Đọc nội dung chương qua AJAX nội bộ (sajax=readchapter).",
            "Mã hóa dynamic container ID thành [cld-bookid-cid] khi tải xong.",
            "Chuyển chương mượt mà in-page bằng nút [#navnextbot] (blinkloadnextchap).",
            "Bắt lỗi máy chủ 4002 tự khắc phục bằng giãn cách F5."
        ]
        self.specific_mechanisms = specific_mechanisms or []
        self.limitations_and_bugs = limitations_and_bugs or []
        self.solutions_and_fixes = solutions_and_fixes or []


class STVHostAnalyzer:
    """Bộ máy tự động đọc hiểu và phân tích cấu trúc từng nguồn truyện trên SangTacViet"""
    
    PROFILES = {
        'dich': STVHostProfile(
            host_code='dich',
            name='Truyện Dịch / Nhúng Riêng',
            vietnamese_name='Nguồn Dịch (SangTacViet)',
            has_pua_font=True,
            custom_font_family='nunito',
            min_content_length=80,
            specific_mechanisms=[
                "Bảo vệ bản quyền bằng font chữ Nunito mã hóa bảng mã PUA (Unicode 0xE000 - 0xF8FF).",
                "STV tải ngầm font /fenc/ để hiển thị chữ tiếng Việt chính xác trên trình duyệt.",
                "Khóa sự kiện copy (oncopy leaking report) gửi về server."
            ],
            limitations_and_bugs=[
                "Lỗi hiển thị / cào: Ký tự bị biến thành ô vuông hoặc mã lạ nếu không giải mã font PUA.",
                "Thẻ HTML có dạng <[^i\\/] và khoảng cách dấu câu đặc thù."
            ],
            solutions_and_fixes=[
                "Kích hoạt giải mã font PUA tự động (decode_sangtacviet_font) qua TTFont & brotli.",
                "Giữ nguyên phân đoạn văn bản và xóa bỏ các thẻ lạ."
            ]
        ),
        'fanqie': STVHostProfile(
            host_code='fanqie',
            name='Cà Chua (Fanqie / 番茄小说)',
            vietnamese_name='Fanqie Trung Quốc',
            dynamic_next=True,
            special_tags=['article', 'volumePicture'],
            min_content_length=120,
            specific_mechanisms=[
                "Khi tải chương, STV cố tình gán x.next = 0 và x.prev = 0 trong mã nguồn JavaScript.",
                "Chương tiếp theo phải được cập nhật qua hàm bất đồng bộ updatenewlink() gọi /io/novel/updateOldLink.",
                "Nội dung chứa các thẻ cấu trúc của Fanqie: <article>, _i_ (thay thế bằng ~), .volumePicture."
            ],
            limitations_and_bugs=[
                "Lỗi dừng sớm (False Exit): Tool thấy href='/0/' ở nút 'Chương sau' ngay khi vừa mở trang và kết luận nhầm là 'Hết truyện'.",
                "Rác văn bản từ các thẻ đánh dấu chương của app Fanqie."
            ],
            solutions_and_fixes=[
                "Cơ chế Dynamic Next Link: Khi thấy /0/ hoặc !newlinkupdated, tự động gọi updatenewlink và chờ tối đa 6s nạp CID thực sự.",
                "Tự động thanh lọc các thẻ <article>, _i_, .volumePicture."
            ]
        ),
        'sfacg': STVHostProfile(
            host_code='sfacg',
            name='Bồ Đào (SF Light Novel / 菠萝包)',
            vietnamese_name='SFACG Light Novel',
            trusted_click_required=True,
            check_gotox_button=False,
            min_content_length=150,
            specific_mechanisms=[
                "Chặn Click Selenium: Mã JavaScript Mục lục có dòng: 'if(!v.isTrusted && b!=fid && b!=rd) return;' loại bỏ synthetic click từ Selenium trừ khi là chương 1.",
                "STV giám sát độ dài: Nếu < 150 ký tự sẽ tự nạp lại nội dung."
            ],
            limitations_and_bugs=[
                "Không thể mở trực tiếp chương giữa (từ chương 2 trở đi) bằng item.click() trên trang Mục lục.",
                "Nội dung thỉnh thoảng bị tải thiếu chữ hoặc kẹt màn hình trắng."
            ],
            solutions_and_fixes=[
                "Tự động giải mã Canonical URL dạng /truyen/sfacg/{subid}/{bookid}/{cid}/ và điều hướng trực tiếp bằng driver.get().",
                "Theo dõi và tự động F5 nạp lại khi nội dung chưa đầy đủ."
            ]
        ),
        'faloo': STVHostProfile(
            host_code='faloo',
            name='Phi Lư (Faloo / 飞卢小说)',
            vietnamese_name='Faloo Trung Quốc',
            dynamic_next=True,
            check_gotox_button=False,
            custom_font_family='stvarial',
            min_content_length=150,
            specific_mechanisms=[
                "STV gán x.next = 0 và x.prev = 0, bắt buộc cập nhật qua updatenewlink.",
                "Áp dụng font stvarial và CSS word-break: keep-all chống quét ký tự.",
                "Kiểm tra nội dung chương dưới 150 ký tự để kích hoạt F5 nạp lại."
            ],
            limitations_and_bugs=[
                "Dừng sớm do nút chuyển chương mang href='/0/'.",
                "Chương bị thiếu chữ hoặc dính mã lỗi 4002 máy chủ tự khắc phục do cơ chế bảo vệ của Faloo."
            ],
            solutions_and_fixes=[
                "Tự động yêu cầu máy chủ nạp CID chương tiếp theo qua updatenewlink trước khi quyết định.",
                "Tự động F5 nạp lại chương khi phát hiện nội dung dưới 150 chữ."
            ]
        ),
        'qimao': STVHostProfile(
            host_code='qimao',
            name='Thất Mao (Qimao / 七猫中文网)',
            vietnamese_name='Qimao Web',
            min_content_length=120,
            specific_mechanisms=[
                "Tải chương nhanh qua giao diện Swiftload không reload.",
                "ID container động: Khối nội dung đổi ID liên tục thành cld-{bookid}-{cid} ngay sau khi hiển thị.",
                "Tự động nạp trước (prefetch) chương sau khi cuộn chuột qua 50% trang."
            ],
            limitations_and_bugs=[
                "Tìm kiếm theo #maincontent cố định có thể trả về rỗng sau khi đã chuyển chương.",
                "Cuộn chuột quá nhanh có thể gây xung đột prefetch."
            ],
            solutions_and_fixes=[
                "Quét nội dung đa lớp: #content-container .contentbox, [id^='cld-'], #maincontent.",
                "Đảm bảo chương mới tải xong hoàn toàn và text khác đoạn trích chương cũ trước khi lưu."
            ]
        ),
        'qidian': STVHostProfile(
            host_code='qidian',
            name='Khởi Điểm (Qidian / 起点中文网)',
            vietnamese_name='Khởi Điểm (Tencent Literature)',
            check_gotox_button=False,
            min_content_length=150,
            specific_mechanisms=[
                "Logic đặc thù chống đảo chương: 'if(x.next < x.prev && bookhost != 'qidian')' -> Qidian không đảo thứ tự.",
                "Kiểm soát tải thiếu nội dung với cơ chế F5 tự động."
            ],
            limitations_and_bugs=[
                "Lỗi máy chủ 4002 khi STV chưa kịp đồng bộ chương từ Khởi Điểm.",
                "Thiếu chữ ở các chương VIP mới phát hành."
            ],
            solutions_and_fixes=[
                "Tự động bắt mạch và F5 nạp lại.",
                "Bắt lỗi 4002 và retry với thời gian chờ thông minh 3-7s."
            ]
        ),
        'idejian': STVHostProfile(
            host_code='idejian',
            name='Ái Đích Gian (Idejian / 爱得间)',
            vietnamese_name='Idejian Novel',
            dynamic_next=True,
            min_content_length=120,
            specific_mechanisms=[
                "Nạp nội dung AJAX phân đoạn tương thích kiến trúc Fanqie/Qimao.",
                "Đổi container ID sang cld-{bookid}-{cid} và cập nhật CID kế tiếp."
            ],
            solutions_and_fixes=[
                "Kiểm tra updatenewlink khi thấy /0/.",
                "Đảm bảo text container > 30 chữ và không chứa thông báo 'đang tải' trước khi lưu."
            ]
        ),
        'uukanshu': STVHostProfile(
            host_code='uukanshu',
            name='UU Khán Thư (UUkanShu / UU看书)',
            vietnamese_name='UUkanShu',
            reversed_chapter_list=True,
            specific_mechanisms=[
                "Mã JS STV xử lý: 'var i = (\"sfacg\"==\"uukanshu\") ? cachechapter.length - 1 : 0;'",
                "API trả danh sách chương đảo ngược (chương mới nhất ở đầu mảng, chương 1 ở cuối mảng)."
            ],
            solutions_and_fixes=[
                "Tự động nhận diện 'uukanshu' và đảo ngược danh sách chương trước khi cào."
            ]
        ),
        'biquge': STVHostProfile(
            host_code='biquge',
            name='Bút Thú Các (Biquge)',
            vietnamese_name='Bút Thú Các',
            dynamic_next=True,
            min_content_length=150,
            specific_mechanisms=["STV gán x.next = 0; x.prev = 0; -> Bắt buộc dùng updatenewlink."],
            solutions_and_fixes=["Tự động kích hoạt updatenewlink."]
        ),
        'trxs': STVHostProfile(
            host_code='trxs',
            name='Trxs (Đồng Nhân)',
            vietnamese_name='Trxs Đồng Nhân',
            dynamic_next=True,
            min_content_length=150,
            specific_mechanisms=["STV gán x.next = 0; x.prev = 0; -> Bắt buộc dùng updatenewlink."],
            solutions_and_fixes=["Tự động kích hoạt updatenewlink."]
        ),
        'bxwxorg': STVHostProfile(
            host_code='bxwxorg',
            name='Bxwxorg (Bút Hạ Văn Học)',
            vietnamese_name='Bxwxorg',
            dynamic_next=True,
            min_content_length=150,
            specific_mechanisms=["STV gán x.next = 0; x.prev = 0; -> Bắt buộc dùng updatenewlink."],
            solutions_and_fixes=["Tự động kích hoạt updatenewlink."]
        ),
        'sangtac': STVHostProfile(
            host_code='sangtac',
            name='Truyện Sáng Tác Việt (Sangtac)',
            vietnamese_name='Cộng đồng Sáng Tác Việt',
            has_pua_font=True,
            custom_font_family='nunito',
            min_content_length=80,
            specific_mechanisms=[
                "Font Nunito mã hóa PUA chống copy.",
                "Hình ảnh minh họa được mã hóa bằng token [[...]]."
            ],
            solutions_and_fixes=["Giải mã font PUA tự động và lọc token hình ảnh."]
        ),
        'ciweimao': STVHostProfile(
            host_code='ciweimao',
            name='Thư Kháp Miêu (Ciweimao / 刺猬猫)',
            vietnamese_name='Ciweimao (Himecoto)',
            min_content_length=150,
            specific_mechanisms=["Chương VIP được đánh dấu class 'vip d-none'."],
            solutions_and_fixes=["Nhận diện chương VIP và thông báo đăng nhập."]
        ),
        'zongheng': STVHostProfile(
            host_code='zongheng',
            name='Túng Hoành (Zongheng / 纵横中文网)',
            vietnamese_name='Zongheng',
            check_gotox_button=False,
            min_content_length=150,
            solutions_and_fixes=["Hỗ trợ tự động F5 nạp lại."]
        ),
        'jjwxc': STVHostProfile(
            host_code='jjwxc',
            name='Tấn Giang (Jinjiang / 晋江文学城)',
            vietnamese_name='Tấn Giang Ngôn Tình',
            check_gotox_button=False,
            min_content_length=150,
            solutions_and_fixes=["Hỗ trợ tự động F5 nạp lại."]
        ),
        '69shu': STVHostProfile(
            host_code='69shu',
            name='69 Thư Ba (69shu / 69书吧)',
            vietnamese_name='69 Thư Ba',
            check_gotox_button=False,
            min_content_length=150,
            solutions_and_fixes=["Hỗ trợ tự động F5 nạp lại."]
        )
    }

    @classmethod
    def get_profile(cls, host_code: str) -> STVHostProfile:
        code = (host_code or '').strip().lower()
        if code in cls.PROFILES:
            return cls.PROFILES[code]
        return STVHostProfile(
            host_code=code or 'other',
            name=f"Nguồn SangTacViet ({code.upper() if code else 'Mặc định'})",
            vietnamese_name=f"Nguồn {code.capitalize() if code else 'Tổng Hợp'}",
            dynamic_next=False,
            has_pua_font=False,
            min_content_length=120,
            check_gotox_button=False,
            trusted_click_required=False,
            reversed_chapter_list=False,
            specific_mechanisms=["Sử dụng kiến trúc nạp truyện chuẩn của SangTacViet."],
            solutions_and_fixes=["Chạy theo cơ chế chung tự động thích ứng của tool."]
        )

    @classmethod
    def analyze(cls, url: str, driver=None) -> tuple[STVHostProfile, dict]:
        if isinstance(url, (tuple, list)):
            url = url[0] if url else ""
        url = str(url).strip()
        details = {
            'host_code': 'other',
            'sub_id': '1',
            'book_id': '',
            'cid': None,
            'menu_url': url,
            'is_chapter_url': False,
            'detected_via': 'url'
        }
        
        if url and 'sangtacviet' in url.lower():
            try:
                parsed = urllib.parse.urlparse(url)
                path = parsed.path.strip('/')
                parts = [p for p in path.split('/') if p]
                if len(parts) >= 4 and parts[0] in ['truyen', 'ttruyen']:
                    details['host_code'] = parts[1].lower()
                    details['sub_id'] = parts[2]
                    details['book_id'] = parts[3]
                    details['menu_url'] = f"{parsed.scheme}://{parsed.netloc}/{parts[0]}/{parts[1]}/{parts[2]}/{parts[3]}/"
                    if len(parts) >= 5 and parts[4].isdigit() and parts[4] != '0':
                        details['is_chapter_url'] = True
                        details['cid'] = parts[4]
            except Exception:
                pass
                
        if driver:
            try:
                js_info = driver.execute_script("""
                    try {
                        let h = window.bookhost || (window.bookinfo && window.bookinfo.host) || '';
                        let b = window.bookid || (window.bookinfo && window.bookinfo.id) || '';
                        let c = window.currentid || '';
                        let page = window.thispage || '';
                        let title = (window.bookinfo && window.bookinfo.namevi) || document.title || '';
                        return { host: h, bookid: b, cid: c, thispage: page, title: title };
                    } catch(e) { return null; }
                """)
                if js_info and isinstance(js_info, dict):
                    if js_info.get('host') and details['host_code'] in ['other', '']:
                        details['host_code'] = str(js_info['host']).lower()
                        details['detected_via'] = 'js_window'
                    if js_info.get('bookid') and not details['book_id']:
                        details['book_id'] = str(js_info['bookid'])
                    if js_info.get('cid') and not details['cid']:
                        details['cid'] = str(js_info['cid'])
                    details['page_title'] = js_info.get('title', '')
                    details['thispage'] = js_info.get('thispage', '')
            except Exception:
                pass
                
        profile = cls.get_profile(details['host_code'])
        return profile, details

    @classmethod
    def format_banner(cls, profile: STVHostProfile, details: dict, book_title=None, total_chapters=None) -> str:
        host_tag = f"[{profile.host_code.upper()}] - {profile.name}"
        book_id_str = details.get('book_id', 'Chưa rõ')
        sub_id_str = details.get('sub_id', '1')
        title_str = book_title or details.get('page_title') or "Chưa rõ tiêu đề"
        total_str = f"{total_chapters} chương" if total_chapters else "Đang phân tích"
        
        banner_lines = [
            "╔═════════════════════════════════════════════════════════════════════════════════════════════════╗",
            "║  🔍 HỆ THỐNG ĐỌC HIỂU & PHÂN TÍCH TỰ ĐỘNG CẤU TRÚC NGUỒN TRUYỆN SANGTACVIET (AUTO ANALYZER)     ║",
            "╠═════════════════════════════════════════════════════════════════════════════════════════════════╣",
            f"║ 📌 NGUỒN PHÁT HIỆN  : {host_tag:<70} ║",
            f"║ 📖 TRUYỆN           : {title_str[:65]:<70} ║",
            f"║ 🆔 MÃ TRUYỆN (ID)   : {book_id_str} (Nhánh {sub_id_str}) | Quy mô: {total_str:<45} ║",
            "╟─────────────────────────────────────────────────────────────────────────────────────────────────╢",
            "║ ⚙️ CƠ CHẾ CHUNG CỦA WEB SANGTACVIET:                                                             ║"
        ]
        for gm in profile.general_mechanisms:
            banner_lines.append(f"║    • {gm:<91} ║")
            
        banner_lines.append("╟─────────────────────────────────────────────────────────────────────────────────────────────────╢")
        banner_lines.append(f"║ 🔬 CƠ CHẾ ĐẶC THÙ CỦA NGUỒN [{profile.host_code.upper()}]:                                                     ║")
        for sm in profile.specific_mechanisms:
            banner_lines.append(f"║    • {sm:<91} ║")
            
        banner_lines.append("╟─────────────────────────────────────────────────────────────────────────────────────────────────╢")
        banner_lines.append("║ 🛡️ CƠ CHẾ CHẠY & GIẢI PHÁP TỰ ĐỘNG KÍCH HOẠT:                                                   ║")
        for sf in profile.solutions_and_fixes:
            banner_lines.append(f"║    • {sf:<91} ║")
            
        banner_lines.append("╚═════════════════════════════════════════════════════════════════════════════════════════════════╝")
        return "\n".join(banner_lines)



# =====================================================================
# MODULE: mangstv/phantichurl.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Các hàm phân tích, chuẩn hóa URL và trích xuất thông tin trạng thái truyện trên SangTacViet.
"""

import urllib.parse


def normalize_stv_url(url) -> str:
    """
    Chuẩn hóa URL SangTacViet thành chuỗi URL hợp lệ (string):
    - Đảm bảo scheme https:// và domain sangtacviet.pro nếu thiếu
    - Đảm bảo subid /1/ nếu thiếu
    - Đảm bảo có dấu '/' ở cuối
    - Luôn trả về chuỗi URL (str)
    """
    if not url:
        return ""
    if isinstance(url, (tuple, list)):
        url = url[0] if url else ""
    url = str(url).strip()
    if not url:
        return ""

    if not url.startswith("http://") and not url.startswith("https://"):
        if url.startswith("/"):
            url = f"https://sangtacviet.pro{url}"
        elif "sangtacviet" in url.lower() or "stviet" in url.lower():
            url = f"https://{url}"
        else:
            url = f"https://sangtacviet.pro/{url.lstrip('/')}"

    try:
        parsed = urllib.parse.urlparse(url)
        path = parsed.path.strip('/')
        parts = [p for p in path.split('/') if p]
        if len(parts) >= 3 and parts[0] in ['truyen', 'ttruyen']:
            prefix = parts[0]
            host = parts[1]
            # Nếu dạng /truyen/<host>/<bookid>/ (thiếu subid) -> chèn '1'
            if len(parts) == 3 and len(parts[2]) > 3:
                new_path = f"/{prefix}/{host}/1/{parts[2]}/"
                url = urllib.parse.urlunparse((parsed.scheme, parsed.netloc, new_path, '', '', ''))
            elif not url.endswith('/'):
                url = f"{url}/"
    except Exception:
        pass
    return url


def parse_stv_url(url: str):
    """
    Phân tích chi tiết URL SangTacViet:
    Trả về tuple: (menu_url, is_chapter, cid)
    """
    norm = normalize_stv_url(url)
    try:
        parsed = urllib.parse.urlparse(norm)
        parts = [p for p in parsed.path.strip('/').split('/') if p]
        if len(parts) >= 4 and parts[0] in ['truyen', 'ttruyen']:
            menu_url = f"{parsed.scheme}://{parsed.netloc}/{parts[0]}/{parts[1]}/{parts[2]}/{parts[3]}/"
            if len(parts) >= 5 and parts[4].isdigit() and parts[4] != '0':
                return menu_url, True, parts[4]
            return menu_url, False, None
    except Exception:
        pass
    return norm, False, None


def extract_stv_novel_identity(url: str) -> dict:
    """
    Trích xuất toàn diện thông tin nhận diện nguồn truyện SangTacViet người dùng chỉ định:
    Trả về dict: {
        'host': str,        # vd: 'fanqie'
        'subid': str,       # vd: '1'
        'bookid': str,      # vd: '7444769623334980670'
        'cid': str|None,    # cid nếu là URL đọc chương
        'menu_url': str,    # URL trang menu chuẩn của đúng nguồn này
        'raw_url': str
    }
    """
    norm = normalize_stv_url(url)
    identity = {
        'host': '',
        'subid': '1',
        'bookid': '',
        'cid': None,
        'menu_url': norm,
        'raw_url': str(url or '')
    }
    if not norm:
        return identity
    try:
        parsed = urllib.parse.urlparse(norm)
        parts = [p for p in parsed.path.strip('/').split('/') if p]
        if len(parts) >= 3 and parts[0] in ['truyen', 'ttruyen']:
            identity['host'] = parts[1].lower()
            scheme = parsed.scheme or 'https'
            netloc = parsed.netloc or 'sangtacviet.pro'
            if len(parts) >= 4:
                identity['subid'] = parts[2]
                identity['bookid'] = parts[3]
                identity['menu_url'] = f"{scheme}://{netloc}/{parts[0]}/{parts[1]}/{parts[2]}/{parts[3]}/"
                if len(parts) >= 5 and parts[4] and parts[4] != '0':
                    identity['cid'] = parts[4]
            elif len(parts) == 3:
                identity['bookid'] = parts[2]
                identity['menu_url'] = f"{scheme}://{netloc}/{parts[0]}/{parts[1]}/1/{parts[2]}/"
    except Exception:
        pass
    return identity


def is_valid_stv_novel_url(url: str) -> tuple[bool, dict, str]:
    """
    Kiểm tra toàn diện tính hợp lệ của link truyện SangTacViet.
    Trả về tuple: (is_valid: bool, identity: dict, message: str)
    """
    if not url:
        return False, {}, "Vui lòng nhập link truyện SangTacViet"

    if isinstance(url, (tuple, list)):
        url = url[0] if url else ""
    raw = str(url).strip()
    if not raw:
        return False, {}, "Link truyện không được để trống"

    # Loại trừ các link thuộc nền tảng khác phổ biến
    invalid_keywords = [
        "youtube.com", "youtu.be", "facebook.com", "fb.com", "tiktok.com",
        "google.com", "metruyencv.com", "truyenfull.vn", "tangthuvien.net",
        "wattpad.com", "truyencv.com", "wikidich", "truyenchu.vn", "bachngocsach.com"
    ]
    raw_lower = raw.lower()
    for kw in invalid_keywords:
        if kw in raw_lower:
            return False, {}, f"Link thuộc trang web khác ({kw}), không phải hệ thống SangTacViet!"

    norm = normalize_stv_url(raw)
    try:
        parsed = urllib.parse.urlparse(norm)
    except Exception as e:
        return False, {}, f"Định dạng URL không hợp lệ: {e}"

    # Kiểm tra domain
    netloc = (parsed.netloc or "").lower().split(':')[0]
    valid_domains = [
        "sangtacviet", "stviet", "103.82.20.93"
    ]
    is_stv_domain = any(d in netloc for d in valid_domains)
    if not is_stv_domain:
        return False, {}, f"Tên miền '{netloc}' không thuộc hệ thống SangTacViet (sangtacviet.pro, stviet.org,...)"

    # Kiểm tra cấu trúc đường dẫn
    path = parsed.path.strip('/')
    parts = [p for p in path.split('/') if p]

    if not parts or parts[0] not in ['truyen', 'ttruyen']:
        return False, {}, "Link SangTacViet phải có dạng /truyen/<nguồn>/<id_truyện>/ (VD: https://sangtacviet.pro/truyen/fanqie/1/12345/)"

    identity = extract_stv_novel_identity(raw)
    host = identity.get('host', '').strip()
    bookid = identity.get('bookid', '').strip()

    if not host or not bookid:
        return False, identity, "Link thiếu mã định danh truyện (BookID) hoặc tên nguồn truyện (Host)"

    return True, identity, "Link truyện SangTacViet hợp lệ"


def get_stv_meta_and_tab_status(d):
    """
    Hàm đọc đồng thời trạng thái truyện từ Giao Diện (UI / DOM) và thẻ Meta của SangTacViet.
    ƯU TIÊN TUYỆT ĐỐI TRẠNG THÁI HIỂN THỊ TRÊN GIAO DIỆN (tab) trước thẻ Meta.
    Trả về dict: {'meta': str, 'tab': str, 'loading': bool}
    """
    if not d:
        return {'meta': '', 'tab': '', 'loading': False}
    try:
        return d.execute_script(r"""
            function norm(s) {
                if (!s) return '';
                let low = s.trim().toLowerCase();
                if (/(?:hoàn thành|toàn bản|toàn bổn|đã xong|kết thúc|full|完结|completed)/i.test(low)) return 'Hoàn Thành';
                if (/(?:tạm ngưng|tạm dừng|ngừng ra|pause|暂停)/i.test(low)) return 'Tạm Ngưng';
                if (/(?:còn tiếp|đang ra|tiếp tục|ongoing|连载)/i.test(low)) return 'Đang Ra';
                return '';
            }

            // 1. Nguồn B (ƯU TIÊN CAO NHẤT): Đọc trạng thái hiển thị trực tiếp trên GIAO DIỆN (UI / DOM)
            let tabVal = '';
            
            // Kích hoạt hàm recogending() nếu có để cập nhật DOM
            if (typeof recogending === 'function') {
                try { recogending(); } catch(e) {}
            }
            
            let bsEl = document.querySelector('#bookstatus, #bookstatusholder, .bookstatus, .tag-status');
            if (bsEl) {
                let text = (bsEl.innerText || bsEl.textContent || '').trim();
                let html = (bsEl.innerHTML || '');
                let parsed = norm(text);
                if (parsed) {
                    tabVal = parsed;
                } else if (html.includes('fa-star"') || html.includes('fa-star ')) {
                    tabVal = 'Hoàn Thành';
                } else if (html.includes('fa-star-half-alt')) {
                    tabVal = 'Đang Ra';
                } else if (html.includes('fa-star-half')) {
                    tabVal = 'Tạm Ngưng';
                }
            }

            if (!tabVal) {
                if (window.bookstep === 3) tabVal = 'Hoàn Thành';
                else if (window.bookstep === 2) tabVal = 'Tạm Ngưng';
                else if (window.bookstep === 1) tabVal = 'Đang Ra';
            }

            if (!tabVal) {
                let uiElements = document.querySelectorAll('.tag, .badge, .label, .tag-item, .blk-item, .bookinfo span, .bookinfo div, .bookinfo a');
                for (let el of uiElements) {
                    let parsed = norm(el.innerText || el.textContent || '');
                    if (parsed) {
                        tabVal = parsed;
                        break;
                    }
                }
            }

            if (!tabVal) {
                let infoText = (document.querySelector('.bookinfo, #bookinfo, .info-holder, .book-detail')?.innerText || '');
                let mStatus = infoText.match(/(?:trạng thái|tình trạng)\s*[:：]\s*([^\n\r,，.]+)/i);
                if (mStatus) {
                    tabVal = norm(mStatus[1]);
                }
            }

            if (!tabVal) {
                let allLinks = Array.from(document.querySelectorAll('a.listchapitem'));
                if (allLinks.length > 0) {
                    let endrgx = /hoàn thành|toàn bổn|toàn bản|đại kết cục|chương cuối|phiên ngoại xong|xong bổn|xong bản|chung chương|kết thúc|trọn bộ|toàn văn xong/i;
                    for (let i = allLinks.length - 1; i >= Math.max(0, allLinks.length - 7); i--) {
                        let t = (allLinks[i].innerText || allLinks[i].textContent || '');
                        if (endrgx.test(t)) {
                            tabVal = 'Hoàn Thành';
                            break;
                        }
                    }
                }
            }

            // 2. Nguồn A (FALLBACK DỰ PHÒNG): Đọc từ thẻ meta og:novel:status trong <head>
            let metaVal = '';
            let meta = document.querySelector('meta[property="og:novel:status"]');
            if (meta && meta.content) {
                metaVal = norm(meta.content);
            }

            let isLoading = !!(document.querySelector('.loading, .fa-spin, #chapterlist .loading') || 
                               (document.body.innerText && document.body.innerText.includes('Đang tải danh sách chương...')));

            return {
                meta: metaVal,
                tab: tabVal,
                loading: isLoading
            };
        """) or {'meta': '', 'tab': '', 'loading': False}
    except Exception:
        return {'meta': '', 'tab': '', 'loading': False}



# =====================================================================
# MODULE: trinhduyet/khoitao.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Mixin quản lý vòng đời và cấu hình trình duyệt (Selenium / Edge / Chrome / Firefox).
"""

import os
import sys
import json
import socket
import shutil
import threading
# Lazy-load Selenium khi khởi động trình duyệt để tối ưu tốc độ mở ứng dụng tức thì
webdriver = None
ChromeOptions = None
EdgeOptions = None

def _ensure_selenium():
    global webdriver, ChromeOptions, EdgeOptions
    if webdriver is None:
        from selenium import webdriver as _wd
        from selenium.webdriver.chrome.options import Options as _CO
        from selenium.webdriver.edge.options import Options as _EO
        webdriver, ChromeOptions, EdgeOptions = _wd, _CO, _EO
from PyQt6.QtWidgets import (
    QFileDialog,
    QMessageBox,
    QInputDialog,
    QDialog,
    QVBoxLayout,
    QLabel,
    QListWidget,
    QHBoxLayout,
    QPushButton,
)



class BrowserManagerMixin:
    """Mixin quản lý kết nối, cấu hình profile, khởi động và reconnect trình duyệt."""
    DEBUGGER_PORT = 9222

    def on_browser_selected(self, event=None):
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
            
        self.current_browser = self.browser_var.get()
        target_prof = getattr(self, 'browser_profiles', {}).get(self.current_browser, "")
        if not target_prof:
            target_prof = "edge" if "edge" in self.current_browser.lower() else ("chrome" if "chrome" in self.current_browser.lower() else "custom")
        self.profile_var.set(target_prof)
        self.refresh_profile_list()
        if hasattr(self, 'save_settings'):
            try:
                self.save_settings()
            except Exception:
                pass

    def get_active_profile_path(self, browser_name="Chrome"):
        """
        Trả về đường dẫn tuyệt đối đến thư mục profile trình duyệt:
        caidataudio/Profile trình duyệt/<tên_profile>
        """
        cur_prof = (self.profile_var.get() or "").strip()
        b_low = (browser_name or "").lower()
        default_folder = "chrome" if "chrome" in b_low else ("edge" if "edge" in b_low else ("firefox" if "firefox" in b_low else "custom"))
        
        # Nếu profile rỗng, mặc định, hoặc profile thuộc về trình duyệt khác (vd đang chạy Edge mà profile là 'chrome')
        # thì tự động đổi về đúng default_folder của trình duyệt đó để tránh xung đột dữ liệu profile giữa các trình duyệt
        if not cur_prof or cur_prof in ["Mặc Định", "Default"]:
            folder_name = default_folder
        elif "edge" in b_low and cur_prof.lower() in ["chrome", "firefox"]:
            folder_name = default_folder
        elif "chrome" in b_low and cur_prof.lower() in ["edge", "firefox"]:
            folder_name = default_folder
        elif "firefox" in b_low and cur_prof.lower() in ["chrome", "edge"]:
            folder_name = default_folder
        else:
            folder_name = cur_prof
            
        parent = get_browser_profiles_parent_dir()
        target_dir = os.path.abspath(os.path.join(parent, folder_name))
        os.makedirs(target_dir, exist_ok=True)
        return target_dir

    def refresh_profile_list(self):
        """
        Quét thư mục 'caidataudio/Profile trình duyệt' và nạp danh sách tên thư mục thực tế vào self.profile_combo.
        Tự động tạo và ưu tiên hiển thị profile khớp với trình duyệt hiện tại.
        """
        parent_dir = get_browser_profiles_parent_dir()
        cur_browser = getattr(self, 'current_browser', self.browser_var.get()).lower()
        default_folder = "chrome" if "chrome" in cur_browser else ("edge" if "edge" in cur_browser else ("firefox" if "firefox" in cur_browser else "custom"))
        
        # Luôn đảm bảo cả hai thư mục profile cơ bản 'chrome' và 'edge' đều sẵn sàng trên đĩa
        os.makedirs(os.path.join(parent_dir, "chrome"), exist_ok=True)
        os.makedirs(os.path.join(parent_dir, "edge"), exist_ok=True)
        if default_folder not in ["chrome", "edge"]:
            os.makedirs(os.path.join(parent_dir, default_folder), exist_ok=True)
        
        subfolders = []
        try:
            for item in os.listdir(parent_dir):
                item_path = os.path.join(parent_dir, item)
                if os.path.isdir(item_path):
                    subfolders.append(item)
        except Exception:
            pass
            
        if default_folder not in subfolders:
            subfolders.insert(0, default_folder)
            
        # Phân loại danh sách: Profile phù hợp với trình duyệt hiện tại lên đầu
        matching = []
        other = []
        for sf in subfolders:
            sf_l = sf.lower()
            if "edge" in cur_browser:
                if sf_l == "edge" or sf_l.startswith("edge_"):
                    matching.append(sf)
                elif not (sf_l == "chrome" or sf_l.startswith("chrome_") or sf_l == "firefox" or sf_l.startswith("firefox_")):
                    matching.append(sf)
                else:
                    other.append(sf)
            elif "chrome" in cur_browser:
                if sf_l == "chrome" or sf_l.startswith("chrome_"):
                    matching.append(sf)
                elif not (sf_l == "edge" or sf_l.startswith("edge_") or sf_l == "firefox" or sf_l.startswith("firefox_")):
                    matching.append(sf)
                else:
                    other.append(sf)
            else:
                matching.append(sf)
                
        matching.sort(key=lambda x: (0 if x == default_folder else 1, x))
        display_profiles = matching + other
        if not display_profiles:
            display_profiles = [default_folder]
            
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        self.profile_combo.addItems(display_profiles)
        
        cur_val = (self.profile_var.get() or "").strip()
        should_switch = False
        if not cur_val or cur_val not in display_profiles:
            should_switch = True
        elif "edge" in cur_browser and (cur_val.lower() == "chrome" or cur_val.lower().startswith("chrome_")):
            should_switch = True
        elif "chrome" in cur_browser and (cur_val.lower() == "edge" or cur_val.lower().startswith("edge_")):
            should_switch = True
            
        if should_switch:
            target_profile = default_folder
            if target_profile in display_profiles:
                self.profile_combo.setCurrentText(target_profile)
                self.profile_var.set(target_profile)
            else:
                self.profile_combo.setCurrentIndex(0)
                self.profile_var.set(self.profile_combo.currentText())
        else:
            self.profile_combo.setCurrentText(cur_val)
            
        self.profile_combo.blockSignals(False)

    def open_current_profile_dir(self):
        """Mở thư mục Profile đang chọn trong Windows Explorer."""
        p_dir = self.get_active_profile_path(self.current_browser)
        try:
            os.makedirs(p_dir, exist_ok=True)
            os.startfile(p_dir)
            self.log(f"📂 Đã mở thư mục Profile trong Explorer: {p_dir}")
        except Exception as e:
            QMessageBox.warning(self, "Lỗi", f"Không thể mở thư mục:\n{e}")

    def add_new_profile(self):
        """Tạo thêm thư mục profile mới."""
        cur_browser = getattr(self, 'current_browser', self.browser_var.get()).lower()
        prefix = "chrome" if "chrome" in cur_browser else ("edge" if "edge" in cur_browser else "profile")
        text, ok = QInputDialog.getText(
            self,
            "Tạo Profile Mới",
            f"Nhập tên thư mục Profile mới (VD: {prefix}_acc2):"
        )
        if ok and text:
            name = text.strip().replace(" ", "_")
            parent_dir = get_browser_profiles_parent_dir()
            new_p_dir = os.path.join(parent_dir, name)
            try:
                os.makedirs(new_p_dir, exist_ok=True)
                self.refresh_profile_list()
                self.profile_combo.setCurrentText(name)
                self.profile_var.set(name)
                self.log(f"✅ Đã tạo thư mục Profile mới: {new_p_dir}")
            except Exception as e:
                QMessageBox.warning(self, "Lỗi", f"Không thể tạo thư mục:\n{e}")

    def delete_current_profile(self):
        """Xóa thư mục profile đang chọn."""
        p_dir = self.get_active_profile_path(self.current_browser)
        p_name = os.path.basename(p_dir)
        reply = QMessageBox.question(
            self,
            "Xác nhận xóa Profile",
            f"Bạn có chắc chắn muốn xóa vĩnh viễn thư mục Profile:\n'{p_name}'\n({p_dir})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                shutil.rmtree(p_dir, ignore_errors=True)
                self.log(f"🗑️ Đã xóa thư mục Profile: {p_dir}")
                self.refresh_profile_list()
                QMessageBox.information(self, "Thành công", f"Đã xóa Profile '{p_name}'!")
            except Exception as e:
                QMessageBox.warning(self, "Lỗi", f"Không thể xóa thư mục (có thể trình duyệt đang mở?):\n{e}")

    def clean_profile_locks(self, profile_dir):
        """Xóa sạch các file khóa SingletonLock của Chrome/Edge khi bị crash hoặc máy ngủ dậy."""
        if not profile_dir or not os.path.exists(profile_dir):
            return
        for lock_name in ['SingletonLock', 'SingletonCookie', 'SingletonSocket', 'lockfile']:
            lp = os.path.join(profile_dir, lock_name)
            if os.path.exists(lp):
                try:
                    os.remove(lp)
                except Exception:
                    pass

    def free_debugging_port_and_lock(self, port, profile_dir=None, browser_name="chrome"):
        """Giải phóng cổng debugging và dọn tiến trình zombie giữ lock profile."""
        import subprocess
        if profile_dir:
            self.clean_profile_locks(profile_dir)
        try:
            res = subprocess.run(f"netstat -ano | findstr :{port}", shell=True, capture_output=True, text=True)
            pids = set()
            for line in res.stdout.strip().splitlines():
                parts = line.split()
                if len(parts) >= 5 and f":{port}" in parts[1] and parts[3] in ("LISTENING", "ESTABLISHED", "CLOSE_WAIT"):
                    pids.add(parts[-1])
            for pid in pids:
                if pid and pid != "0":
                    # Dùng cờ /T để diệt toàn bộ process tree (renderer, gpu, utility), tránh đọng zombie treo máy
                    subprocess.run(f"taskkill /F /T /PID {pid}", shell=True, capture_output=True)
        except Exception:
            pass
        if profile_dir:
            self.clean_profile_locks(profile_dir)

    def safe_quit_driver(self, driver=None, timeout=2.5):
        """Đóng trình duyệt an toàn trong luồng riêng kèm timeout, chống tuyệt đối treo đơ giao diện."""
        target_driver = driver if driver is not None else getattr(self, 'driver', None)
        if driver is None or target_driver == getattr(self, 'driver', None):
            self.driver = None

        if not target_driver:
            self.clear_browser_session()
            return

        debug_port = getattr(self, 'current_debug_port', None) or getattr(self, 'DEBUGGER_PORT', 9222)
        profile_dir = getattr(self, 'current_profile_dir', None)
        if not profile_dir and hasattr(self, 'get_active_profile_path'):
            try:
                b_name = getattr(self, 'current_browser', 'Edge')
                profile_dir = self.get_active_profile_path(b_name)
            except Exception:
                pass

        service_pid = None
        try:
            if hasattr(target_driver, 'service') and getattr(target_driver.service, 'process', None):
                service_pid = target_driver.service.process.pid
        except Exception:
            pass

        def _do_quit():
            try:
                target_driver.quit()
            except Exception:
                pass

        t = threading.Thread(target=_do_quit, daemon=True)
        t.start()
        t.join(timeout=timeout)

        # Nếu driver.quit() bị treo quá timeout, cưỡng chế đóng service process
        if t.is_alive() and service_pid:
            try:
                import subprocess
                subprocess.run(f"taskkill /F /T /PID {service_pid}", shell=True, capture_output=True)
            except Exception:
                pass

        # Giải phóng port và dọn dẹp lock/zombie
        try:
            self.free_debugging_port_and_lock(debug_port, profile_dir)
        except Exception:
            pass

        self.clear_browser_session()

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
            _ensure_selenium()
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
            self._inject_cdp_evasions(driver)
            return driver, session
        except Exception:
            self.clear_browser_session()
            return None, None

    def _inject_cdp_evasions(self, driver):
        """Tiêm script CDP ẩn webdriver và bắt/ghi đè window.alert để tránh bị đơ trình duyệt và bắt mã lỗi 4002/captcha."""
        if not driver:
            return
        cdp_script = """
            try {
                Object.defineProperty(navigator, "webdriver", {get: () => undefined});
            } catch(e) {}
            window.lastAlertMsg = '';
            window.__stvLastReadResp = null;
            if (!window.originalAlert) {
                window.originalAlert = window.alert;
                window.alert = function(msg) {
                    window.lastAlertMsg = String(msg || '');
                    console.log('[Intercepted Alert]', msg);
                };
            }
            if (!window.__stvXhrHooked && window.XMLHttpRequest) {
                window.__stvXhrHooked = true;
                const origOpen = XMLHttpRequest.prototype.open;
                XMLHttpRequest.prototype.open = function(method, url) {
                    try {
                        const u = String(url || '');
                        if (u.indexOf('sajax=readchapter') !== -1) {
                            window.__stvLastReadResp = null;
                            this.addEventListener('load', function() {
                                try {
                                    let txt = this.responseText || '';
                                    let idx = txt.indexOf('{"');
                                    if (idx > 0) txt = txt.substring(idx);
                                    let j = JSON.parse(txt);
                                    if (j && j.code !== undefined) {
                                        window.__stvLastReadResp = {
                                            code: String(j.code),
                                            err: String(j.err || ''),
                                            info: String(j.info || ''),
                                            url: String(j.url || '')
                                        };
                                    }
                                } catch(e) {}
                            });
                        }
                    } catch(e) {}
                    return origOpen.apply(this, arguments);
                };
            }
        """
        try:
            driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': cdp_script
            })
        except Exception:
            pass

    def create_driver(self):
        _ensure_selenium()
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
            
            profile_dir = self.get_active_profile_path("Custom")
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
            # Tắt hoàn toàn tính năng Prerender / Background New Tab của Edge để không tự sinh tab ntp.msn.com ngầm
            options.add_argument("--disable-features=msEdgeNewTabPagePrerender,msEdgePreloadNewTabPage,msEdgePreloadTab,msEdgeStartupBoost")
            options.add_argument("--no-first-run")
            options.add_argument("--no-default-browser-check")
            options.add_argument("--disable-backgrounding-occluded-windows")
            driver = webdriver.Chrome(options=options)
            self._inject_cdp_evasions(driver)
            self.save_browser_session(debug_port, self.current_browser)
            return driver
        elif self.current_browser == "Chrome":
            options = ChromeOptions()
            options.page_load_strategy = 'eager'
            
            profile_dir = self.get_active_profile_path("Chrome")
            self.clean_profile_locks(profile_dir)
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
            # Tắt hoàn toàn tính năng Prerender / Background New Tab của Edge để không tự sinh tab ntp.msn.com ngầm
            options.add_argument("--disable-features=msEdgeNewTabPagePrerender,msEdgePreloadNewTabPage,msEdgePreloadTab,msEdgeStartupBoost")
            options.add_argument("--no-first-run")
            options.add_argument("--no-default-browser-check")
            options.add_argument("--disable-backgrounding-occluded-windows")
            try:
                driver = webdriver.Chrome(options=options)
            except Exception as e:
                err_str = str(e).lower()
                if "session not created" in err_str or "instance exited" in err_str or "singletonlock" in err_str:
                    self.log("⚠️ Phát hiện tiến trình Chrome cũ đang khóa Profile/Port. Đang tự động giải phóng và thử lại...")
                    self.free_debugging_port_and_lock(debug_port, profile_dir, "chrome")
                    import time
                    time.sleep(1.2)
                    debug_port = self._find_free_port(self.DEBUGGER_PORT + 1)
                    for arg in list(options.arguments):
                        if arg.startswith("--remote-debugging-port="):
                            options.arguments.remove(arg)
                    options.add_argument(f"--remote-debugging-port={debug_port}")
                    driver = webdriver.Chrome(options=options)
                else:
                    raise e
            self._inject_cdp_evasions(driver)
            self.save_browser_session(debug_port, self.current_browser)
            return driver
        elif self.current_browser == "Firefox":
            from selenium.webdriver.firefox.options import Options as FirefoxOptions
            options = FirefoxOptions()
            options.page_load_strategy = 'eager'
            
            profile_dir = self.get_active_profile_path("Firefox")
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
            
            profile_dir = self.get_active_profile_path("Edge")
            self.clean_profile_locks(profile_dir)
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
            # Tắt hoàn toàn tính năng Prerender / Background New Tab của Edge để không tự sinh tab ntp.msn.com ngầm
            options.add_argument("--disable-features=msEdgeNewTabPagePrerender,msEdgePreloadNewTabPage,msEdgePreloadTab,msEdgeStartupBoost")
            options.add_argument("--no-first-run")
            options.add_argument("--no-default-browser-check")
            options.add_argument("--disable-backgrounding-occluded-windows")
            try:
                driver = webdriver.Edge(options=options)
            except Exception as e:
                err_str = str(e).lower()
                if "session not created" in err_str or "instance exited" in err_str or "singletonlock" in err_str:
                    self.log("⚠️ Phát hiện tiến trình Edge cũ đang khóa Profile/Port. Đang tự động giải phóng và thử lại...")
                    self.free_debugging_port_and_lock(debug_port, profile_dir, "edge")
                    import time
                    time.sleep(1.2)
                    debug_port = self._find_free_port(self.DEBUGGER_PORT + 1)
                    for arg in list(options.arguments):
                        if arg.startswith("--remote-debugging-port="):
                            options.arguments.remove(arg)
                    options.add_argument(f"--remote-debugging-port={debug_port}")
                    driver = webdriver.Edge(options=options)
                else:
                    raise e
            self._inject_cdp_evasions(driver)
            self.save_browser_session(debug_port, self.current_browser)
            return driver

    def get_or_create_driver(self, is_initial=False):
        """Lấy trình duyệt hiện tại, thử reconnect trình duyệt cũ, hoặc tạo mới"""
        # 1. Nếu driver hiện tại còn sống → kiểm tra xem có khớp cấu hình không, dùng luôn nếu khớp
        if self.driver:
            # Kiểm tra xem user có đổi trình duyệt trên UI không
            if getattr(self, 'current_browser', '') == 'Edge':
                ui_browser = "msedge"
            else:
                ui_browser = getattr(self, 'current_browser', self.browser_var.get()).lower()
                if "edge" in ui_browser: ui_browser = "msedge"
                elif "tùy chỉnh" in ui_browser: ui_browser = "chrome"
            
            try:
                driver_name = self.driver.name.lower()
                if "edge" in driver_name: driver_name = "msedge"
                if driver_name != ui_browser:
                    self.log(f"🔄 Đã phát hiện đổi trình duyệt sang {self.browser_var.get()}. Đang đóng trình duyệt cũ...")
                    self.safe_quit_driver()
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
                    _ensure_selenium()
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
                            self._inject_cdp_evasions(reconnected_driver)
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
            self.log(f"❌ Lỗi khởi động {self.current_browser}: {e}. Đang dọn dẹp và thử lại...")
            p_path = self.get_active_profile_path(self.current_browser)
            self.free_debugging_port_and_lock(self.DEBUGGER_PORT, p_path, self.current_browser.lower())
            import time
            time.sleep(1.5)
            try:
                self.driver = self.create_driver()
            except Exception as e_retry:
                self.log(f"❌ Thử lại {self.current_browser} thất bại: {e_retry}. Thử chuyển qua Edge...")
                prev_b = self.current_browser
                self.current_browser = "Edge"
                if hasattr(self, 'browser_var'):
                    self.browser_var.set("Edge")
                if hasattr(self, 'browser_combo'):
                    self.safe_emit_run_on_main(lambda: self.browser_combo.setCurrentText("Edge"))
                
                # Tự động đồng bộ profile sang edge
                edge_prof = getattr(self, 'browser_profiles', {}).get("Edge", "edge")
                if hasattr(self, 'profile_var'):
                    self.profile_var.set(edge_prof)
                self.safe_emit_run_on_main(self.refresh_profile_list)
                if hasattr(self, 'save_settings'):
                    try:
                        self.save_settings()
                    except Exception:
                        pass
                
                try:
                    self.driver = self.create_driver()
                except Exception as e2:
                    self.log(f"❌ Lỗi: Không thể khởi chạy trình duyệt: {e2}")
                    self.current_browser = prev_b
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
        if hasattr(self, 'safe_emit_run_on_main'):
            self.safe_emit_run_on_main(lambda: self.refresh_btn.setEnabled(False))
            self.safe_emit_run_on_main(lambda: self.run_btn.setEnabled(False))
        else:
            self.refresh_btn.setEnabled(False)
            self.run_btn.setEnabled(False)

        self.safe_quit_driver()
        
        self.get_or_create_driver()
        self.log("✅ Đã làm mới trình duyệt thành công! Bạn có thể cào tiếp.")
        if hasattr(self, 'safe_emit_run_on_main'):
            self.safe_emit_run_on_main(lambda: self.refresh_btn.setEnabled(True))
            self.safe_emit_run_on_main(lambda: self.run_btn.setEnabled(True))
        else:
            self.refresh_btn.setEnabled(True)
            self.run_btn.setEnabled(True)

    def clear_browser_login(self):
        if not self.driver:
            QMessageBox.information(self, "Thông báo", "Trình duyệt chưa được khởi chạy!")
            return
        try:
            self.driver.delete_all_cookies()
            try:
                self.driver.execute_script("window.localStorage.clear(); window.sessionStorage.clear();")
            except: pass
            self.driver.refresh()
            self.log("🗑 Đã xóa toàn bộ trạng thái đăng nhập, Cookie và làm mới trang web!")
            QMessageBox.information(self, "Thành công", "Đã đăng xuất & xóa sạch dữ liệu duyệt web hiện tại!")
        except Exception as e:
            self.log(f"❌ Lỗi khi xóa cookie: {e}")



# =====================================================================
# MODULE: trinhduyet/giaicaptcha.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Mixin xử lý tự động giải Captcha và thoát tạm dừng thông minh cho SangTacViet.
"""

import time
import json
import random
import threading
import base64
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains


class CaptchaSolverMixin:
    """Mixin giải mã captcha Cloudflare Turnstile, STV Directed Graph Captcha, và tự động resume sau pause."""

    def try_solve_stv_captcha(self, driver):
        """Cơ chế thoát Captcha bậc thang (Cloudflare Turnstile -> STV Captcha OpenCV/OCR -> Kiểm tra tự động sau F5)."""
        try:
            # Luôn dọn sạch alert Javascript đang treo (nếu có) để Selenium không bị UnexpectedAlertPresentException
            try:
                if hasattr(self, 'check_and_dismiss_stv_alert'):
                    self.check_and_dismiss_stv_alert(driver)
            except Exception:
                pass
            # Kiểm tra xem có đang hiện Captcha hay bị chặn không
            has_captcha = driver.execute_script(r"""
                let pList = document.querySelectorAll('.captcha-window, #captchadiv, .captcha-container, img.captcha-image, iframe[src*="turnstile"], iframe[src*="challenges"], .cf-turnstile, [id*="captcha-modal"]');
                for (let p of pList) {
                    let st = window.getComputedStyle(p);
                    if (st.display !== 'none' && st.visibility !== 'hidden' && st.opacity !== '0') {
                        let r = p.getBoundingClientRect();
                        if (r.width > 0 && r.height > 0) return true;
                    }
                }
                let txt = document.body ? document.body.innerText.toLowerCase() : '';
                if ((txt.includes('xác thực') && (txt.includes('captcha') || txt.includes('cloudflare') || txt.includes('turnstile'))) && !document.getElementById('content-container')?.querySelector('.contentbox')) return true;
                if (document.title && (document.title.toLowerCase().includes('just a moment') || document.title.toLowerCase().includes('cloudflare'))) return true;
                let alertMsg = (window.lastAlertMsg || '').toLowerCase();
                if (alertMsg.includes('xác thực') || alertMsg.includes('captcha') || alertMsg.includes('21')) return true;
                return false;
            """)
            if not has_captcha:
                return self.is_stv_chapter_ready(driver)

            # Thử mở modal nếu phát hiện yêu cầu captcha nhưng modal chưa hiển thị
            try:
                driver.execute_script(r"""
                    let isOpen = false;
                    let pList = document.querySelectorAll('.captcha-window, #captchadiv, .captcha-container, [id*="captcha-modal"]');
                    for (let p of pList) {
                        let st = window.getComputedStyle(p);
                        if (st.display !== 'none' && st.visibility !== 'hidden' && st.opacity !== '0') { isOpen = true; break; }
                    }
                    if (!isOpen && window.ui && window.ui.captcha && typeof window.ui.captcha.open === 'function') {
                        try { window.ui.captcha.open('read', 'sangtacviet'); } catch(e) {}
                    }
                """)
                time.sleep(0.8)
            except Exception:
                pass

            self.log("🛡️ Phát hiện hộp thoại Captcha! Đang kích hoạt thuật toán thoát Captcha...")

            # BƯỚC 1: ƯU TIÊN CLOUDFLARE TURNSTILE (DẤU TICK)
            try:
                cf_tab = driver.find_elements(By.CSS_SELECTOR, ".captcha-provider.cloudflare")
                if cf_tab and cf_tab[0].is_displayed():
                    self.log("   👉 [Bậc 1] Chuyển sang tab Cloudflare Turnstile...")
                    driver.execute_script("arguments[0].click();", cf_tab[0])
                    time.sleep(1.5)

                # Chờ và tìm iframe Turnstile để tick hoặc xem web đã tự tick chưa
                for wait_sec in range(8):
                    if self.is_stv_chapter_ready(driver):
                        self.log("   ✅ Cloudflare Turnstile đã tự động xác thực và mở nội dung!")
                        return True
                    iframes = driver.find_elements(By.CSS_SELECTOR, "iframe[src*='turnstile'], iframe[src*='challenges']")
                    if iframes:
                        for iframe in iframes:
                            if iframe.is_displayed():
                                self.log("   🖱️ Đang tự động click vào ô xác thực Cloudflare Turnstile...")
                                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", iframe)
                                time.sleep(0.3)
                                try:
                                    ActionChains(driver).move_to_element_with_offset(iframe, 30, 30).click().perform()
                                except Exception:
                                    try:
                                        ActionChains(driver).move_to_element(iframe).click().perform()
                                    except Exception:
                                        pass
                                break
                    time.sleep(1.5)
                    if self.is_stv_chapter_ready(driver):
                        self.log("   ✅ Đã vượt qua Cloudflare Turnstile thành công!")
                        return True
            except Exception as e_cf:
                self.log(f"   ⚠️ Lỗi thử Cloudflare Turnstile: {e_cf}")

            # BƯỚC 2: THỬ GIẢI STV CAPTCHA NỘI BỘ (ĐỒ THỊ MŨI TÊN VÒNG TRÒN ĐỎ) BẰNG OPENCV + OCR (NẾU CÓ)
            try:
                stv_tab = driver.find_elements(By.CSS_SELECTOR, ".captcha-provider.sangtacviet")
                if stv_tab and stv_tab[0].is_displayed():
                    self.log("   👉 [Bậc 2] Chuyển sang STV Captcha nội bộ (Đồ thị mũi tên)...")
                    driver.execute_script("arguments[0].click();", stv_tab[0])
                    time.sleep(1.5)

                captcha_imgs = driver.find_elements(By.CSS_SELECTOR, "img.captcha-image")
                if captcha_imgs and captcha_imgs[0].is_displayed():
                    solved_str = self.solve_stv_directed_graph_captcha(driver, captcha_imgs[0])
                    if solved_str:
                        self.log(f"   🤖 Giải mã đồ thị STV Captcha: '{solved_str}' -> Đang gửi xác thực...")
                        driver.execute_script(f"""
                            let inp = document.querySelector('textarea.captcha-input, input.captcha-input');
                            if (inp) {{
                                inp.value = {json.dumps(solved_str)};
                                inp.dispatchEvent(new Event('input', {{bubbles: true}}));
                            }}
                            let btn = document.querySelector('button.captcha-button');
                            if (btn) btn.click();
                        """)
                        time.sleep(2.5)
                        if self.is_stv_chapter_ready(driver):
                            self.log("   ✅ Đã giải thành công STV Captcha nội bộ!")
                            return True
            except Exception as e_stv:
                self.log(f"   ⚠️ Bỏ qua giải tự động STV Captcha: {e_stv}")

            return self.is_stv_chapter_ready(driver)
        except Exception:
            return False

    def solve_stv_directed_graph_captcha(self, driver, img_element):
        """Giải ảnh STV Captcha đồ thị có hướng xuất phát từ vòng tròn đỏ bằng OpenCV + OCR (nếu môi trường có cài đặt)."""
        try:
            try:
                import cv2
                import numpy as np
            except (ImportError, AttributeError, Exception):
                return None

            img_b64 = driver.execute_script("""
                let img = arguments[0];
                let canvas = document.createElement('canvas');
                canvas.width = img.naturalWidth || img.width || 250;
                canvas.height = img.naturalHeight || img.height || 120;
                let ctx = canvas.getContext('2d');
                ctx.drawImage(img, 0, 0);
                return canvas.toDataURL('image/png').split(',')[1];
            """, img_element)
            if not img_b64:
                return None
            img_bytes = base64.b64decode(img_b64)
            nparr = np.frombuffer(img_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                return None

            # Tìm tâm vòng tròn màu đỏ (Start Node)
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            mask1 = cv2.inRange(hsv, np.array([0, 100, 100]), np.array([12, 255, 255]))
            mask2 = cv2.inRange(hsv, np.array([165, 100, 100]), np.array([180, 255, 255]))
            red_mask = cv2.bitwise_or(mask1, mask2)
            contours, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                return None
            largest_red = max(contours, key=cv2.contourArea)
            M = cv2.moments(largest_red)
            if M["m00"] == 0:
                return None
            start_x = int(M["m10"] / M["m00"])
            start_y = int(M["m01"] / M["m00"])

            # Thử dùng EasyOCR nếu có
            try:
                import easyocr
                if not hasattr(self, '_easyocr_reader'):
                    self._easyocr_reader = easyocr.Reader(['en'], gpu=False, verbose=False)
                ocr_res = self._easyocr_reader.readtext(img)
            except (ImportError, Exception):
                return None
            if not ocr_res:
                return None
            nodes = []
            for (bbox, text, prob) in ocr_res:
                clean_t = text.strip()
                if not clean_t:
                    continue
                cx = int(sum(p[0] for p in bbox) / 4)
                cy = int(sum(p[1] for p in bbox) / 4)
                nodes.append({'char': clean_t[0], 'pos': (cx, cy)})
            if not nodes:
                return None
            # Sắp xếp bắt đầu từ node gần vòng tròn đỏ nhất và nối theo khoảng cách gần nhất
            nodes.sort(key=lambda n: (n['pos'][0] - start_x)**2 + (n['pos'][1] - start_y)**2)
            ordered = [nodes.pop(0)]
            while nodes:
                last_pos = ordered[-1]['pos']
                nodes.sort(key=lambda n: (n['pos'][0] - last_pos[0])**2 + (n['pos'][1] - last_pos[1])**2)
                ordered.append(nodes.pop(0))
            return "".join(n['char'] for n in ordered)
        except Exception:
            return None

    def auto_resume_after_pause(self, min_minutes=3, max_minutes=5, driver=None, current_chap=None):
        """
        Tự động kiểm tra định kỳ mỗi 10 giây một lần trong lúc tạm dừng (3-5 phút):
        - Nếu phát hiện nội dung đúng chương cần cào đã hiển thị (do người dùng giải, hoặc sau F5 web tự tick xác thực),
          LẬP TỨC tự động tiếp tục cào ngay mà không cần đợi hết 3-5 phút!
        - Nếu hết 3-5 phút mà chưa hiện, tự động tiếp tục để chu trình thử F5/kiểm tra lại.
        """
        if hasattr(self, '_auto_resume_timer') and self._auto_resume_timer is not None:
            self._auto_resume_timer.cancel()
            self._auto_resume_timer = None

        self._stop_smart_poll = False
        self.play_alert_sound()

        delay_seconds = random.uniform(min_minutes * 60, max_minutes * 60)
        delay_minutes = delay_seconds / 60
        chap_label = f"Chương {current_chap}" if current_chap is not None else "chương hiện tại"
        self.log(f"⏱️ Đang tạm dừng đợi thoát Captcha (tối đa {delay_minutes:.1f} phút). Tự động kiểm tra mỗi 10s/lần xem {chap_label} đã hiện nội dung chưa...")

        def _smart_poll_worker():
            start_wait = time.time()
            check_count = 0
            while self.is_paused and not getattr(self, 'is_stopped', False) and not getattr(self, '_stop_smart_poll', False):
                # Đợi 10 giây (chia nhỏ 1s để phản hồi ngay nếu bấm nút Tiếp tục thủ công)
                for _ in range(10):
                    if not self.is_paused or getattr(self, 'is_stopped', False) or getattr(self, '_stop_smart_poll', False):
                        return
                    time.sleep(1)

                if not self.is_paused or getattr(self, 'is_stopped', False) or getattr(self, '_stop_smart_poll', False):
                    return

                check_count += 1
                elapsed = time.time() - start_wait
                active_driver = getattr(self, 'driver', None) or driver

                if active_driver:
                    try:
                        # Dọn sạch alert Javascript đang treo trước khi truy cập DOM
                        try:
                            if hasattr(self, 'check_and_dismiss_stv_alert'):
                                self.check_and_dismiss_stv_alert(active_driver)
                        except Exception:
                            pass

                        # Thử kích hoạt click nếu chương đang ở trạng thái "Nhấp vào để tải chương" hoặc tự động tick Turnstile
                        try:
                            active_driver.execute_script(r"""
                                let c = document.getElementById('content-container');
                                let cText = c ? (c.innerText || '').toLowerCase() : '';
                                let alertMsg = (window.lastAlertMsg || '').toLowerCase();
                                let is4002 = alertMsg.includes('4002') || cText.includes('4002') || alertMsg.includes('quá tải');
                                if (!is4002 && cText.includes('nhấp vào để tải chương')) {
                                    try { c.click(); } catch(e) {}
                                }
                            """)
                            # Thử xem có iframe Cloudflare Turnstile để hỗ trợ tự động tick không
                            iframes = active_driver.find_elements(By.CSS_SELECTOR, "iframe[src*='turnstile'], iframe[src*='challenges'], iframe[src*='cloudflare']")
                            for ifr in iframes:
                                try:
                                    if ifr.is_displayed():
                                        # Thử click tọa độ tiêu chuẩn của ô checkbox Turnstile
                                        ActionChains(active_driver).move_to_element_with_offset(ifr, 35, 35).click().perform()
                                        break
                                except Exception:
                                    pass
                        except Exception:
                            pass

                        # Kiểm tra xem nội dung đúng chương cần cào đã hiển thị chưa
                        status = self.get_stv_chapter_status(active_driver, current_chap=current_chap)
                        if status.get('status') == 'paywall' or getattr(self, '_paywall_detected', False):
                            self.log(f"🛑 [Kiểm tra sau {int(elapsed)}s] Phát hiện chương khóa / yêu cầu nạp điểm SFPoint ({status.get('reason')}). DỪNG CÀO HOÀN TOÀN!")
                            self.is_stopped = True
                            self._stop_smart_poll = True
                            self.safe_emit_run_on_main(self.toggle_pause)
                            return
                        elif status.get('ready'):
                            title_found = status.get('title', '')
                            self.log(f"✅ [Kiểm tra lần {check_count} - sau {int(elapsed)}s] Phát hiện nội dung {chap_label} ({title_found}) đã hiển thị đầy đủ! Tự động tiếp tục cào ngay!")
                            self.safe_emit_run_on_main(self.toggle_pause)
                            return
                        elif status.get('status') == 'wrong_chapter':
                            remaining = max(0, int(delay_seconds - elapsed))
                            self.log(f"   ⚠️ [Kiểm tra lần {check_count} - {int(elapsed)}s] Phát hiện SAI CHƯƠNG: {status.get('reason')}")
                            # Tự động điều hướng URL chuẩn của chương cần cào (ưu tiên expected_url từ status nếu có)
                            target_u = status.get('expected_url') or ''
                            if not target_u:
                                canon_t = self.find_canonical_chapter(current_chap)
                                target_u = canon_t.get('url', '') if canon_t else ''
                            if target_u:
                                if not target_u.startswith('http'):
                                    import urllib.parse
                                    target_u = urllib.parse.urljoin(active_driver.current_url, target_u)
                                self.log(f"   👉 Tự động điều hướng lại URL chuẩn của {chap_label}: {target_u}")
                                try:
                                    active_driver.get(target_u)
                                except Exception:
                                    pass
                        elif status.get('status') == 'stv_load_failed':
                            remaining = max(0, int(delay_seconds - elapsed))
                            self.log(f"   🔍 [Kiểm tra lần {check_count} - {int(elapsed)}s] Máy chủ STV báo lỗi tải ({status.get('reason')}). Đang kích hoạt Rescan và đợi tải lại... (Còn ~{remaining}s)")
                            try:
                                self.trigger_stv_rescan(active_driver)
                            except Exception:
                                pass
                        elif status.get('status') == 'too_short':
                            self.log(f"✅ [Kiểm tra sau {int(elapsed)}s] Phát hiện {chap_label} có nội dung ngắn thực tế ({status.get('reason')}). Tự động tiếp tục cào ngay!")
                            self._chapter_allow_short = True
                            self.safe_emit_run_on_main(self.toggle_pause)
                            return
                        elif status.get('status') in ['error_4002', 'loading'] or any(kw in str(status.get('reason', '')).lower() for kw in ['tiêu đề đang nạp', 'đang tải nội dung', 'tải chương thất bại']):
                            remaining = max(0, int(delay_seconds - elapsed))
                            r_info = status.get('reason') or "máy chủ STV quá tải / chưa nạp nội dung"
                            self.log(f"   🔍 [Kiểm tra lần {check_count} - {int(elapsed)}s] {chap_label} chưa hiển thị ({r_info}), đợi thêm 10s... (Còn ~{remaining}s sẽ tự thả)")
                            # THĂM DÒ TÍCH CỰC (ACTIVE SMART-POLL): Cứ mỗi 30-40s chủ động kích hoạt AJAX rescan & clear cache để đánh thức máy chủ STV
                            if check_count % 3 == 0:
                                try:
                                    self.trigger_stv_rescan(active_driver)
                                except Exception:
                                    pass
                            if check_count % 6 == 0:
                                try:
                                    active_driver.refresh()
                                    self.try_solve_stv_captcha(active_driver)
                                except Exception:
                                    pass
                        else:
                            remaining = max(0, int(delay_seconds - elapsed))
                            fail_reason = status.get('reason', status.get('status', 'Chưa mở'))
                            err_str = str(fail_reason).lower()
                            if "invalid session id" in err_str or "disconnected" in err_str or "not connected" in err_str or "no such window" in err_str:
                                self.log(f"   ⚠️ [Phát hiện mất kết nối trình duyệt (máy ngủ dậy/văng socket)] Đang tự động khôi phục lại trình duyệt...")
                                try:
                                    if hasattr(self, 'safe_quit_driver'):
                                        self.safe_quit_driver(active_driver)
                                    else:
                                        active_driver.quit()
                                except Exception:
                                    pass
                                self.driver = None
                                new_driver = self.get_or_create_driver()
                                if new_driver:
                                    active_driver = new_driver
                                    self.driver = new_driver
                                    canon_t = self.find_canonical_chapter(current_chap)
                                    target_u = (canon_t.get('url') if canon_t else None) or getattr(self, '_current_crawling_url', None)
                                    if target_u and target_u.startswith('http'):
                                        try:
                                            active_driver.get(target_u)
                                            self.log(f"   🌐 Đã nạp lại {chap_label} trên trình duyệt mới: {target_u}")
                                        except Exception:
                                            pass
                                continue
                            self.log(f"   🔍 [Kiểm tra lần {check_count} - {int(elapsed)}s] {chap_label} chưa mở ({fail_reason}), đợi thêm 10s... (Còn ~{remaining}s sẽ tự thả)")
                    except Exception:
                        pass

                # Nếu đã hết 3-5 phút chờ thì thả để thử tải lại/cào tiếp
                if elapsed >= delay_seconds:
                    if self.is_paused and not getattr(self, 'is_stopped', False):
                        self.log(f"⏱️ Đã hết thời gian đợi ({delay_minutes:.1f} phút). Tự động tiếp tục để tải lại {chap_label}...")
                        self.safe_emit_run_on_main(self.toggle_pause)
                    return

        poll_thread = threading.Thread(target=_smart_poll_worker, daemon=True)
        poll_thread.start()



# =====================================================================
# MODULE: tientrinh/luutru.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Mixin quản lý ghi file đầu ra, lưu lịch sử cào và đổi tên thư mục hoàn thành.
"""

import os
import re
import json
import time
import glob



class OutputWriterMixin:
    """Mixin cung cấp logic ghi file text, chống trùng lặp, tạo slot rỗng và đổi tên hoàn thành."""

    def resolve_chapter_url(self, chap_num, fallback_url="", driver=None):
        """
        Truy xuất link chương chuẩn (chap_url) và link truyện (menu_url) cho một số chương.
        Trả về tuple: (chap_url: str, menu_url: str)
        """
        chap_url = ""
        menu_url = getattr(self, "stv_menu_url", "") or ""

        ident = getattr(self, "target_source_identity", None) or {}
        if not menu_url and ident.get("menu_url"):
            menu_url = ident["menu_url"]

        if not menu_url and hasattr(self, "url_entry"):
            try:
                raw_entry = self.url_entry.text().strip()
                if raw_entry:
                    e_ident = extract_stv_novel_identity(raw_entry)
                    menu_url = e_ident.get("menu_url") or normalize_stv_url(raw_entry)
                    if not ident.get("host"):
                        ident = e_ident
            except Exception:
                pass

        def _is_valid_chap_url(u):
            if not u or not isinstance(u, str):
                return False
            u_s = u.strip()
            if not u_s or u_s.startswith(("about:", "data:", "chrome:", "javascript:")):
                return False
            u_id = extract_stv_novel_identity(u_s)
            cid = u_id.get("cid")
            return bool(cid and str(cid) != "0")

        def _to_abs(u):
            if not u:
                return ""
            u = str(u).strip()
            if u.startswith(("http://", "https://")):
                return u
            import urllib.parse
            base = menu_url or "https://sangtacviet.pro"
            return urllib.parse.urljoin(base, u)

        # 1. Kiểm tra fallback_url
        if _is_valid_chap_url(fallback_url):
            chap_url = _to_abs(fallback_url)

        # 2. Kiểm tra mục lục chuẩn (Canonical TOC) nếu chưa có hoặc fallback chỉ là menu
        if not chap_url and chap_num is not None and hasattr(self, "find_canonical_chapter"):
            try:
                canon_item = self.find_canonical_chapter(chap_num)
                if canon_item and canon_item.get("url"):
                    cand = _to_abs(canon_item["url"])
                    if _is_valid_chap_url(cand):
                        chap_url = cand
            except Exception:
                pass

        # 3. Kiểm tra driver hiện tại nếu có
        drv = driver or getattr(self, "driver", None)
        if not chap_url and drv:
            try:
                cur_u = drv.current_url or ""
                if _is_valid_chap_url(cur_u):
                    # Chỉ dùng driver.current_url nếu khớp mục tiêu hoặc không tìm được từ TOC
                    chap_url = _to_abs(cur_u)
                else:
                    cur_cid = str(drv.execute_script("return window.currentid || '';") or "").strip()
                    if cur_cid and cur_cid not in ("0", "1") and menu_url:
                        chap_url = f"{menu_url.rstrip('/')}/{cur_cid}/"
            except Exception:
                pass

        # 4. Dự phòng cho nguồn dich (cid == chap_num)
        if not chap_url and ident.get("host") == "dich" and menu_url and chap_num is not None:
            try:
                c_int = int(chap_num)
                if c_int >= 0:
                    chap_url = f"{menu_url.rstrip('/')}/{c_int}/"
            except Exception:
                pass

        return chap_url, menu_url

    def save_crawl_history(self, directory, current_chap, chap_info, title_text, filename, content="", chapter_url=None, cid=None, status=None):
        try:
            if not directory or not os.path.exists(directory):
                return
            hist_file = os.path.join(directory, "lich_su_cao.json")
            data = {}
            if os.path.exists(hist_file):
                try:
                    with open(hist_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                except Exception:
                    data = {}

            global_num = current_chap if isinstance(current_chap, int) else (chap_info.get('chap_num', 0) if isinstance(chap_info, dict) else 0)

            data["novel_name"] = self.novel_name_var.get().strip() if hasattr(self, 'novel_name_var') else ""
            if hasattr(self, 'url_entry') and self.url_entry.text().strip():
                data["novel_url"] = self.url_entry.text().strip()
            data["last_global_chap"] = global_num
            data["last_title"] = title_text
            data["last_file"] = filename
            if content:
                data["last_preview"] = content[:500].strip()

            if chap_info and isinstance(chap_info, dict):
                data["last_part"] = chap_info.get("part", 1)
                data["last_chap_in_part"] = chap_info.get("chap_in_part", 0)
                data["last_type"] = chap_info.get("type", "main")

            cur_u = chapter_url or (getattr(self, 'driver', None) and getattr(self.driver, 'current_url', '')) or ""
            if cur_u and ('/truyen/' in cur_u or '/ttruyen/' in cur_u):
                data["last_chapter_url"] = cur_u
            
            cur_cid = cid or (chap_info.get('cid') if isinstance(chap_info, dict) else None)
            if not cur_cid and cur_u:
                m_c = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', cur_u)
                if m_c: cur_cid = m_c.group(1)
            if cur_cid:
                data["last_cid"] = str(cur_cid)

            if status:
                data["status"] = status
            elif hasattr(self, 'novel_status_var') and self.novel_status_var.get():
                data["status"] = self.novel_status_var.get()

            data["total_scraped"] = max(data.get("total_scraped", 0), global_num)
            data["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")

            with open(hist_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def check_and_apply_completion_rename(self, driver, directory, last_title="", is_crawling_next=None):
        """
        Đối soát trạng thái online và tự động đổi tên thư mục sang 'Hoàn Thành - ...' khi cào xong hoặc hết truyện.
        CHỈ KÍCH HOẠT KHI 'CÀO TIẾP' (Resume), cào từ đầu thì bỏ qua.
        """
        if is_crawling_next is None:
            is_crawling_next = getattr(self, 'is_crawling_next', False)

        if not is_crawling_next:
            self.log("ℹ️ Chế độ 'Cào từ đầu' -> Bỏ qua đối soát đổi tên thư mục và banner hoàn thành.")
            return directory

        if not directory or not os.path.exists(directory):
            return directory
            
        try:
            self.log("🔍 [Đối soát hoàn thành]: Đang kiểm tra trạng thái bộ truyện trên trang SangTacViet...")
            cur_status_info = get_stv_meta_and_tab_status(driver)
            ui_status = cur_status_info.get('tab', '').strip()
            meta_status = cur_status_info.get('meta', '').strip()
            
            online_status = ui_status if ui_status else meta_status
            if ui_status:
                self.log(f"   🌐 Trạng thái từ GIAO DIỆN web (UI): [{ui_status}]")
            elif meta_status:
                self.log(f"   ℹ️ Giao diện chưa có, sử dụng thẻ Meta: [{meta_status}]")
            
            last_t = str(last_title or '')
            has_end_keyword = bool(re.search(r'đại kết cục|toàn văn xong|toàn bổn xong|chương cuối|phiên ngoại xong|chung chương|kết thúc|trọn bộ|hoàn thành', last_t, re.IGNORECASE))
            
            is_completed = (online_status == "Hoàn Thành") or (has_end_keyword and online_status != "Tạm Ngưng")
            
            if is_completed:
                self.log(f"   ✅ Xác nhận trạng thái online: [Hoàn Thành]{' (Tiêu đề có từ khóa kết thúc)' if has_end_keyword else ''}!")
                cur_folder_name = os.path.basename(directory)
                parent_dir = os.path.dirname(directory)
                
                m_prefix = re.match(r'^(Đang Ra|Tạm Ngưng|Chưa Rõ) - (.*)$', cur_folder_name)
                if m_prefix:
                    pure_name = m_prefix.group(2)
                    new_folder_name = f"Hoàn Thành - {pure_name}"
                elif not cur_folder_name.startswith("Hoàn Thành - "):
                    pure_name = cur_folder_name
                    new_folder_name = f"Hoàn Thành - {pure_name}"
                else:
                    new_folder_name = None
                
                if new_folder_name and new_folder_name != cur_folder_name:
                    new_dir_path = os.path.join(parent_dir, new_folder_name)
                    if os.path.exists(new_dir_path):
                        self.log(f"   ⚠️ Thư mục '{new_folder_name}' đã tồn tại sẵn, chuyển hướng sang thư mục này.")
                        directory = new_dir_path
                        self.save_dir.set(new_dir_path)
                    else:
                        try:
                            os.rename(directory, new_dir_path)
                            self.log("\n╔═════════════════════════════════════════════════════════════════════════════════════════╗")
                            self.log(f"║ 🎉 CHÚC MỪNG: BỘ TRUYỆN ĐÃ HOÀN THÀNH ONLINE!                                           ║")
                            self.log(f"║ 🏁 ĐÃ CÀO TRỌN VẸN ĐẾN HẾT CHƯƠNG CUỐI CÙNG CỦA TÁC GIẢ!                                ║")
                            self.log(f"║ 📁 TỰ ĐỘNG ĐỔI TÊN THƯ MỤC:                                                             ║")
                            self.log(f"║    '{cur_folder_name}' -> '{new_folder_name}'")
                            self.log("╚═════════════════════════════════════════════════════════════════════════════════════════╝\n")
                            directory = new_dir_path
                            self.save_dir.set(new_dir_path)
                        except Exception as e_ren:
                            self.log(f"   ⚠️ Không thể đổi tên thư mục: {e_ren}")
                
                self.safe_emit_run_on_main(lambda: self.combo_status.setCurrentText("Hoàn Thành"))
                if hasattr(self, 'novel_status_var'):
                    self.novel_status_var.set("Hoàn Thành")
            else:
                st_display = online_status if online_status else "Đang Ra"
                self.log(f"   📌 Truyện hiện tại trên web: [{st_display}] (Tác giả đang ra tiếp hoặc chưa đánh dấu kết thúc).")
            
            hist_f = os.path.join(directory, "lich_su_cao.json")
            if os.path.exists(hist_f):
                try:
                    with open(hist_f, 'r', encoding='utf-8') as hf:
                        h_data = json.load(hf)
                    h_data["status"] = "Hoàn Thành" if is_completed else (online_status or "Đang Ra")
                    h_data["is_completed"] = bool(is_completed)
                    if is_completed:
                        h_data["completed_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                    with open(hist_f, 'w', encoding='utf-8') as hf:
                        json.dump(h_data, hf, ensure_ascii=False, indent=2)
                except Exception:
                    pass
        except Exception as e_stat:
            self.log(f"   ⚠️ Lỗi khi đối soát trạng thái hoàn thành: {e_stat}")
            
        return directory

    def is_chapter_already_saved(self, directory, chap_num):
        """
        Kiểm tra xem số chương chap_num đã có nội dung hợp lệ (không phải slot rỗng)
        trong các file txt của thư mục cào hay chưa để tránh ghi đè slot rỗng bừa bãi.
        """
        if not directory or not os.path.exists(directory):
            return False
        try:
            m_chap = int(chap_num)
            group_start = ((m_chap - 1) // 10) * 10 + 1
            patterns = [
                os.path.join(directory, f"ch{group_start}-ch*.txt"),
                os.path.join(directory, "Truyen_Gop.txt")
            ]
            for pat in patterns:
                for fpath in glob.glob(pat):
                    try:
                        with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                        chunks = content.split('--------------------------------------------------')
                        for chk in chunks:
                            chk_s = chk.strip()
                            if not chk_s: continue
                            if '[ĐÁNH DẤU CHƯƠNG: KHUYẾT CHƯƠNG / CHƯƠNG RỖNG]' in chk_s:
                                continue
                            lines = chk_s.splitlines()
                            for l in lines[:5]:
                                if re.search(rf'\b(Chương|Chapter|Thứ|Thu)\s*0*{m_chap}\b', l, re.IGNORECASE):
                                    return True
                    except Exception:
                        pass
        except Exception:
            pass
        return False

    def write_empty_chapter_slot(self, directory, missing_chap, overwrite_mode=False, out_format="Cũ", cleared_files=None):
        """Ghi một slot chương rỗng cho chương bị khuyết (ví dụ mất chương 2 khi nhảy từ 1 lên 3)."""
        try:
            m_chap = int(missing_chap)
            if cleared_files is None:
                cleared_files = set()

            if "Mới" in out_format:
                filepath = os.path.join(directory, "Truyen_Gop.txt")
                mode_write = 'a'
                if "Truyen_Gop.txt" not in cleared_files:
                    cleared_files.add("Truyen_Gop.txt")
                    if overwrite_mode:
                        mode_write = 'w'
                        with open(filepath, mode_write, encoding='utf-8') as f:
                            f.write("#vol: Tập 1\n")
                    elif not os.path.exists(filepath):
                        with open(filepath, 'w', encoding='utf-8') as f:
                            f.write("#vol: Tập 1\n")

                chap_url, menu_url = self.resolve_chapter_url(m_chap)
                url_lines = ""
                if chap_url:
                    url_lines = f"URL đọc: {chap_url}\n"
                elif menu_url:
                    url_lines = f"Link truyện: {menu_url}\n"

                marked_block = (
                    f"#ch: Chương {m_chap}\n"
                    f"==================================================\n"
                    f"=== [ĐÁNH DẤU CHƯƠNG: KHUYẾT CHƯƠNG / CHƯƠNG RỖNG] ===\n"
                    f"Tiêu đề: Chương {m_chap}\n"
                    f"Số chương: {m_chap}\n"
                    f"Lý do: Nguồn truyện khuyết số chương (tác giả nhảy cóc)\n"
                    f"{url_lines}"
                    f"Thời gian: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                    f"==================================================\n\n"
                    f"[NỘI DUNG CHƯƠNG RỖNG - TÁC GIẢ NHẢY CÓC KHÔNG ĐĂNG CHƯƠNG NÀY]\n\n"
                    f"--------------------------------------------------\n\n"
                )
                with open(filepath, mode_write, encoding='utf-8') as f:
                    f.write(marked_block)
                self.last_saved_chap = m_chap
                self.last_saved_filename = "Truyen_Gop.txt"
                return "Truyen_Gop.txt"
            else:
                group_start = ((m_chap - 1) // 10) * 10 + 1
                part_suffix = ""  # Khóa cứng không sinh đuôi -pX

                filename = f"ch{group_start}-ch{m_chap}{part_suffix}.txt"
                filepath = os.path.join(directory, filename)

                search_pattern = os.path.join(directory, f"ch{group_start}-ch*{part_suffix}.txt")
                for e_file in glob.glob(search_pattern):
                    b_name = os.path.basename(e_file)
                    if b_name != filename:
                        if part_suffix:
                            if not b_name.endswith(f"{part_suffix}.txt"):
                                continue
                        else:
                            if re.search(r'-p\d+\.txt$', b_name, re.IGNORECASE):
                                continue
                        try:
                            os.replace(e_file, filepath)
                        except Exception:
                            pass

                mode_write = 'a'
                group_key = f"group_{group_start}{part_suffix}"
                if group_key not in cleared_files:
                    cleared_files.add(group_key)
                    if overwrite_mode:
                        mode_write = 'w'

                chap_url, menu_url = self.resolve_chapter_url(m_chap)
                url_lines = ""
                if chap_url:
                    url_lines = f"URL đọc: {chap_url}\n"
                elif menu_url:
                    url_lines = f"Link truyện: {menu_url}\n"

                body_to_write = (
                    f"==================================================\n"
                    f"=== [ĐÁNH DẤU CHƯƠNG: KHUYẾT CHƯƠNG / CHƯƠNG RỖNG] ===\n"
                    f"Tiêu đề: Chương {m_chap}\n"
                    f"Số chương: {m_chap}\n"
                    f"Lý do: Nguồn truyện khuyết số chương (tác giả nhảy cóc)\n"
                    f"{url_lines}"
                    f"Thời gian: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                    f"==================================================\n\n"
                    f"Chương {m_chap}\n\n"
                    f"[NỘI DẤU CHƯƠNG RỖNG - TÁC GIẢ NHẢY CÓC KHÔNG ĐĂNG CHƯƠNG NÀY]\n\n"
                    f"--------------------------------------------------\n\n"
                )

                with open(filepath, mode_write, encoding='utf-8') as file:
                    file.write(body_to_write)

                self.last_saved_chap = m_chap
                self.last_saved_filename = filename
                self.log(f"   ⚠️ Phát hiện khuyết Chương {m_chap} trong nguồn -> Đã tạo slot rỗng trong {filename} (phân tách bởi --------------------------------------------------).")
                return filename
        except Exception as e:
            self.log(f"   ❌ Lỗi ghi slot rỗng cho Chương {missing_chap}: {e}")
            return None

    def write_short_chapter_output(self, directory, current_chap, title_text, content, overwrite_mode=False, out_format="Cũ", cleared_files=None, start_chap=1, url=""):
        """Ghi chương ngắn / thông báo có gắn thẻ đánh dấu vào file 10 chương tuần tự."""
        try:
            target_chap = current_chap if (isinstance(current_chap, int) and current_chap >= 0) else 1
            if cleared_files is None:
                cleared_files = set()

            chap_url, menu_url = self.resolve_chapter_url(target_chap, fallback_url=url)
            url_lines = ""
            if chap_url:
                url_lines = f"URL đọc: {chap_url}\n"
            elif menu_url:
                url_lines = f"Link truyện: {menu_url}\n"

            marked_block = (
                f"==================================================\n"
                f"=== [ĐÁNH DẤU CHƯƠNG: THÔNG BÁO / CHƯƠNG NGẮN] ===\n"
                f"Tiêu đề: {title_text}\n"
                f"Số chương: {target_chap}\n"
                f"Độ dài: {len(content.strip())} ký tự (Chuẩn audio: >= 1500 ký tự)\n"
                f"Phân loại: Chương nội dung ngắn / Thông báo tác giả\n"
                f"{url_lines}"
                f"Thời gian: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"==================================================\n\n"
                f"{title_text}\n\n"
                f"{content.strip()}"
            )
            saved_file = self.write_output(directory, target_chap, title_text, marked_block, overwrite_mode, out_format, cleared_files, start_chap)
            return saved_file
        except Exception as e:
            self.log(f"   ❌ Lỗi ghi chương ngắn đánh dấu: {e}")
            return None

    def write_sub_chapter_output(self, directory, current_chap, title_text, content, overwrite_mode=False, out_format="Cũ", cleared_files=None, start_chap=1, url=""):
        """Ghi chương phụ / thông báo không có số chương vào file 10 chương với thẻ đánh dấu rõ ràng."""
        try:
            target_chap = current_chap if (isinstance(current_chap, int) and current_chap >= 0) else 1
            if cleared_files is None:
                cleared_files = set()

            chap_url, menu_url = self.resolve_chapter_url(target_chap, fallback_url=url)
            url_lines = ""
            if chap_url:
                url_lines = f"URL đọc: {chap_url}\n"
            elif menu_url:
                url_lines = f"Link truyện: {menu_url}\n"

            marked_block = (
                f"==================================================\n"
                f"=== [ĐÁNH DẤU CHƯƠNG: THÔNG BÁO / CHƯƠNG PHỤ KHÔNG SỐ] ===\n"
                f"Tiêu đề: {title_text}\n"
                f"Số chương: {target_chap}\n"
                f"Độ dài: {len(content.strip())} ký tự\n"
                f"Phân loại: Chương phụ / Ngoại truyện / Thông báo không đánh số\n"
                f"{url_lines}"
                f"Thời gian: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"==================================================\n\n"
                f"{title_text}\n\n"
                f"{content.strip()}"
            )
            saved_file = self.write_output(directory, target_chap, title_text, marked_block, overwrite_mode, out_format, cleared_files, start_chap, is_sub_chapter=True)
            return saved_file
        except Exception as e:
            self.log(f"   ❌ Lỗi ghi chương phụ đánh dấu: {e}")
            return None

    def write_failed_chapter_output(self, directory, current_chap, title_text, reason, url="", overwrite_mode=False, out_format="Cũ", cleared_files=None, start_chap=1):
        """Ghi chương bị lỗi tải vào file 10 chương với thẻ đánh dấu rõ ràng."""
        try:
            org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
            force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
            real_num = None
            if not force_seq and title_text:
                real_num = org.extract_main_number(title_text)
            if real_num is not None:
                target_chap = real_num
            else:
                target_chap = current_chap if (isinstance(current_chap, int) and current_chap >= 0) else 1

            # Chuẩn hóa title_text: Nếu title_text là placeholder ('_', '-', '...') hoặc không có số chương,
            # gắn số chương target_chap vào tiêu đề để NovelChapterOrganizer nhận diện đúng số chương và không bị gán nhầm về chương 0 / chương phụ!
            t_clean = (title_text or '').strip()
            if not t_clean or t_clean in ['-', '_', '...', 'đang tải'] or real_num is None:
                clean_suffix = f": {t_clean}" if t_clean and t_clean not in ['-', '_', '...', 'đang tải'] else ""
                title_text = f"Chương {target_chap}{clean_suffix}"

            if cleared_files is None:
                cleared_files = set()

            chap_url, menu_url = self.resolve_chapter_url(target_chap, fallback_url=url)
            resolved_url_display = chap_url or (str(url).strip() if url and str(url).strip() not in ("about:blank", "data:,") else "") or menu_url
            extra_menu_line = f"Link truyện: {menu_url}\n" if (not chap_url and menu_url and resolved_url_display != menu_url) else ""

            is_sensitive = any(kw in str(reason).lower() for kw in ['nhạy cảm', 'chỉnh sửa'])
            is_paywall = any(kw in str(reason).lower() for kw in ['sfpoint', 'napsf', 'mua chương', 'vip'])
            if is_sensitive:
                tag_name = "NỘI DUNG NHẠY CẢM BỊ KHÓA"
                hint_msg = "Nội dung chương bị hệ thống khóa do có từ ngữ nhạy cảm, đang chờ tác giả chỉnh sửa lại."
            elif is_paywall:
                tag_name = "CHƯƠNG VIP CẦN MUA"
                hint_msg = "Nguồn gốc yêu cầu nạp điểm/VIP coin để mua chương."
            else:
                tag_name = "LỖI TẢI TỪ NGUỒN"
                hint_msg = "Máy chủ STV tải chậm hoặc chưa kịp đồng bộ từ nguồn gốc (F5 hoặc dùng toolsualoi để quét bù)."

            marked_block = (
                f"==================================================\n"
                f"=== [ĐÁNH DẤU CHƯƠNG: {tag_name}] ===\n"
                f"Tiêu đề: {title_text}\n"
                f"Số chương: {target_chap}\n"
                f"Lý do: {reason}\n"
                f"URL đọc: {resolved_url_display}\n"
                f"{extra_menu_line}"
                f"Gợi ý: {hint_msg}\n"
                f"Thời gian ghi nhận: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"==================================================\n\n"
                f"{title_text}\n\n"
                f"[NỘI DUNG CHƯƠNG CHƯA TẢI ĐƯỢC TỪ MÁY CHỦ SANGTACVIET - VUI LÒNG KIỂM TRA TRÊN WEB]"
            )
            saved_file = self.write_output(directory, target_chap, title_text, marked_block, overwrite_mode, out_format, cleared_files, start_chap)
            return saved_file
        except Exception as e:
            self.log(f"   ❌ Lỗi ghi chương lỗi đánh dấu: {e}")
            return None

    def write_output(self, directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap, is_sub_chapter=False):
        self.last_chapter_content = content
        target_chap_num = current_chap if (isinstance(current_chap, int) and current_chap >= 0) else 1

        chap_info = None
        if hasattr(self, 'chapter_organizer') and self.chapter_organizer:
            chap_info = self.chapter_organizer.process(title_text, current_chap=target_chap_num)
            title_text = chap_info.get('title', title_text)
            target_chap_num = chap_info.get('chap_num', target_chap_num)

            if not is_sub_chapter:
                missing_chaps = chap_info.get('missing_chaps', [])
                if missing_chaps and not getattr(self.chapter_organizer, 'force_sequence', False) and not getattr(self.chapter_organizer, 'auto_part', False):
                    for m_chap in missing_chaps:
                        if not self.is_chapter_already_saved(directory, m_chap):
                            self.write_empty_chapter_slot(directory, m_chap, overwrite_mode=False, out_format=out_format, cleared_files=cleared_files)

        self.last_saved_title = title_text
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

            chap_title = title_text if title_text else f"Chương {target_chap_num}"
            title_block = f"#ch: {chap_title}\n" if self.add_title_var.get() else ""

            if mode_write == 'a' and os.path.exists(filepath):
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as ef:
                        existing_data = ef.read()
                    is_dup = False
                    clean_t = (title_text or '').strip()
                    story_lines = [l.strip() for l in content.strip().splitlines() if l.strip() and not l.strip().startswith(('=', '#', '[ĐÁNH DẤU'))]
                    story_sample = " ".join(story_lines)[:80] if story_lines else ""
                    title_matched = False
                    if clean_t and len(clean_t) >= 4 and (f"#ch: {clean_t}\n" in existing_data or f"\n{clean_t}\n" in existing_data or f"Tiêu đề: {clean_t}\n" in existing_data):
                        title_matched = True
                    if title_matched:
                        if story_sample and len(story_sample) >= 30:
                            if story_sample in existing_data:
                                is_dup = True
                        else:
                            is_dup = True
                    elif story_sample and len(story_sample) >= 40 and story_sample in existing_data:
                        is_dup = True
                    if is_dup:
                        self.log(f"   ⚠️ [Chương {target_chap_num}] '{clean_t}' đã có sẵn trong Truyen_Gop.txt -> Bỏ qua ghi lặp (Deduplication Guard)!")
                        self.last_saved_chap = target_chap_num
                        self.last_saved_filename = "Truyen_Gop.txt"
                        return "Truyen_Gop.txt"
                except Exception:
                    pass

            with open(filepath, mode_write, encoding='utf-8') as file:
                file.write(f"{title_block}{content}\n\n")
            if not is_sub_chapter:
                self.last_saved_chap = target_chap_num
            self.last_saved_filename = "Truyen_Gop.txt"
            self.save_crawl_history(directory, target_chap_num, chap_info, title_text, "Truyen_Gop.txt", content)
            return "Truyen_Gop.txt"
        else:
            part_suffix = ''  # Khóa cứng không sinh đuôi -pX

            if is_sub_chapter and self.last_saved_filename and os.path.exists(os.path.join(directory, self.last_saved_filename)):
                filename = self.last_saved_filename
                filepath = os.path.join(directory, filename)
                group_start = ((target_chap_num - 1) // 10) * 10 + 1 if target_chap_num > 0 else 1
                group_key = f"group_{group_start}{part_suffix}"
            else:
                if target_chap_num <= 0:
                    group_start = 1
                    filename = f"ch1-ch1{part_suffix}.txt"
                    group_key = f"group_1{part_suffix}"
                else:
                    group_start = ((target_chap_num - 1) // 10) * 10 + 1
                    filename = f"ch{group_start}-ch{target_chap_num}{part_suffix}.txt"
                    group_key = f"group_{group_start}{part_suffix}"
                filepath = os.path.join(directory, filename)

                if not is_sub_chapter and target_chap_num > 0:
                    search_pattern = os.path.join(directory, f"ch{group_start}-ch*{part_suffix}.txt")
                    for e_file in glob.glob(search_pattern):
                        b_name = os.path.basename(e_file)
                        if b_name != filename:
                            if part_suffix:
                                if not b_name.endswith(f"{part_suffix}.txt"):
                                    continue
                            else:
                                if re.search(r'-p\d+\.txt$', b_name, re.IGNORECASE):
                                    continue
                            try:
                                os.replace(e_file, filepath)
                            except Exception:
                                pass

            mode_write = 'a'
            if group_key not in cleared_files:
                cleared_files.add(group_key)
                if not is_sub_chapter and (overwrite_mode or (start_chap <= 1 and target_chap_num <= 1 and not os.path.exists(filepath))):
                    mode_write = 'w'

            content_clean = content.strip()
            if content_clean.startswith("===") or content_clean.startswith("[ĐÁNH DẤU CHƯƠNG") or content_clean.startswith("="):
                body_to_write = f"{content_clean}\n\n--------------------------------------------------\n\n"
            else:
                title_block = f"{title_text}\n\n" if self.add_title_var.get() else ""
                body_to_write = f"{title_block}{content_clean}\n\n--------------------------------------------------\n\n"

            if mode_write == 'a' and os.path.exists(filepath):
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as ef:
                        existing_data = ef.read()
                    
                    is_dup = False
                    clean_t = (title_text or '').strip()
                    story_lines = [
                        l.strip() for l in content_clean.splitlines() 
                        if l.strip() and not l.strip().startswith((
                            '=', '#', '[ĐÁNH DẤU', 'Tiêu đề:', 'Số chương:', 'Độ dài:',
                            'Phân loại:', 'Thời gian:', 'Thời gian ghi nhận:', 'URL đọc:',
                            'Link truyện:', 'Lý do:', 'Gợi ý:'
                        ))
                    ]
                    story_sample = " ".join(story_lines)[:80] if story_lines else ""
                    title_matched = False
                    if clean_t and len(clean_t) >= 4:
                        if (f"\n{clean_t}\n" in existing_data or 
                            existing_data.startswith(f"{clean_t}\n") or 
                            f"Tiêu đề: {clean_t}\n" in existing_data or
                            f"#ch: {clean_t}\n" in existing_data):
                            title_matched = True
                    if title_matched:
                        if story_sample and len(story_sample) >= 30:
                            if story_sample in existing_data:
                                is_dup = True
                        else:
                            is_dup = True
                    elif story_sample and len(story_sample) >= 40 and story_sample in existing_data:
                        is_dup = True
                    
                    if is_dup:
                        self.log(f"   ⚠️ [Chương {target_chap_num}] '{clean_t}' đã có sẵn trong {filename} -> Bỏ qua ghi lặp (Deduplication Guard)!")
                        if not is_sub_chapter:
                            self.last_saved_chap = target_chap_num
                        self.last_saved_filename = filename
                        return filename
                except Exception:
                    pass

            with open(filepath, mode_write, encoding='utf-8') as file:
                file.write(body_to_write)

            if not is_sub_chapter:
                self.last_saved_chap = target_chap_num
            self.last_saved_filename = filename
            self.save_crawl_history(directory, target_chap_num, chap_info, title_text, filename, content)
            return filename

    def scan_novel_missing_and_marked_chapters(self, directory, out_format="Cũ"):
        """
        Quét toàn bộ các file .txt trong thư mục truyện để tìm:
        1. Các chương được đánh dấu lỗi / khuyết (thẻ [ĐÁNH DẤU CHƯƠNG: ...])
        2. Các chương rỗng / chưa tải được nội dung
        3. Các chương bị ngắt quãng (Gap) trong chuỗi số 1..max_chap
        Trả về danh sách các dict chứa thông tin chương cần cào bù.
        """
        if not directory or not os.path.exists(directory):
            return []

        results = []
        found_chap_nums = set()
        max_chap = 0
        error_tags = [
            'KHUYẾT CHƯƠNG', 'CHƯƠNG RỖNG', 'LỖI TẢI TỪ NGUỒN', 'LỖI MÁY CHỦ',
            'LỖI BỊ CHẶN', 'CAPTCHA KHÔNG THỂ VƯỢT QUA', 'THIẾU NỘI DUNG',
            'NỘI DUNG NHẠY CẢM BỊ KHÓA', 'CHƯƠNG VIP CẦN MUA',
            'CHƯƠNG CHƯA TẢI ĐƯỢC', 'NỘI DUNG CHƯƠNG RỖNG'
        ]

        def _extract_urls_from_chunk(chk_text):
            c_url = ""
            n_url = ""
            m_u = re.search(r'^(?:URL đọc|URL|Link chương):\s*(\S+)', chk_text, re.MULTILINE | re.IGNORECASE)
            if m_u:
                cand = m_u.group(1).strip()
                if cand and not cand.startswith(('(', '<', 'about:', 'data:', 'N/A')):
                    if cand.startswith('/'):
                        cand = f"https://sangtacviet.pro{cand}"
                    if cand.startswith(('http://', 'https://')):
                        c_url = cand
            m_nu = re.search(r'^Link truyện:\s*(\S+)', chk_text, re.MULTILINE | re.IGNORECASE)
            if m_nu:
                cand_n = m_nu.group(1).strip()
                if cand_n.startswith('/'):
                    cand_n = f"https://sangtacviet.pro{cand_n}"
                if cand_n.startswith(('http://', 'https://')):
                    n_url = cand_n
            return c_url, n_url

        meta_prefixes = (
            '=', '#', '-', '[ĐÁNH DẤU', 'Tiêu đề:', 'Số chương:', 'Độ dài:',
            'Phân loại:', 'Thời gian:', 'Thời gian ghi nhận:', 'URL đọc:',
            'URL:', 'Link chương:', 'Link truyện:', 'Lý do:', 'Gợi ý:'
        )

        # 1. Format Mới: Truyen_Gop.txt
        gop_path = os.path.join(directory, "Truyen_Gop.txt")
        if os.path.exists(gop_path):
            try:
                with open(gop_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                chunks = re.split(r'(?=(?:^|\n)#ch:\s*)', content)
                for chunk in chunks:
                    chunk_s = chunk.strip()
                    if not chunk_s or not chunk_s.startswith('#ch:'):
                        continue
                    m_ch = re.search(r'#ch:\s*(?:Chương|Chapter|Thứ|Thu)?\s*(\d+)', chunk_s, re.IGNORECASE)
                    chap_num = int(m_ch.group(1)) if m_ch else None

                    m_title = re.search(r'#ch:\s*([^\r\n]+)', chunk_s)
                    title = m_title.group(1).strip() if m_title else (f"Chương {chap_num}" if chap_num else "")

                    is_err = False
                    reason = ""
                    for tag in error_tags:
                        if tag in chunk_s:
                            is_err = True
                            reason = tag
                            break

                    if not is_err:
                        lines = [l.strip() for l in chunk_s.splitlines() if l.strip() and not l.strip().startswith(meta_prefixes)]
                        body_len = sum(len(l) for l in lines)
                        if body_len < 60 and not any(kw in title.lower() for kw in ['thông báo', 'tranh minh họa', 'minh họa', 'ảnh']):
                            is_err = True
                            reason = "Nội dung quá ngắn / rỗng (< 60 ký tự)"

                    if chap_num is not None:
                        found_chap_nums.add(chap_num)
                        if chap_num > max_chap:
                            max_chap = chap_num

                    if is_err and chap_num is not None:
                        c_url, n_url = _extract_urls_from_chunk(chunk_s)
                        results.append({
                            'chap_num': chap_num,
                            'title': title,
                            'file': "Truyen_Gop.txt",
                            'reason': reason,
                            'type': 'marked',
                            'url': c_url,
                            'novel_url': n_url
                        })

                for c in range(1, max_chap + 1):
                    if c not in found_chap_nums:
                        results.append({
                            'chap_num': c,
                            'title': f"Chương {c}",
                            'file': "Truyen_Gop.txt",
                            'reason': "Khuyết số chương trong Truyen_Gop.txt (Bị ngắt quãng)",
                            'type': 'gap',
                            'url': '',
                            'novel_url': ''
                        })
                results.sort(key=lambda x: x['chap_num'])
                return results
            except Exception as e:
                if hasattr(self, 'log'):
                    self.log(f"⚠️ Lỗi quét Truyen_Gop.txt: {e}")

        # 2. Format Cũ: chX-chY.txt
        try:
            all_txt = [f for f in os.listdir(directory) if f.endswith('.txt') and not f.startswith('.') and f != 'Truyen_Gop.txt']
        except Exception:
            all_txt = []

        def file_sort_key(fn):
            m = re.search(r'ch(\d+)-ch(\d+)', fn)
            return (int(m.group(1)), int(m.group(2))) if m else (999999, 999999)

        all_txt.sort(key=file_sort_key)
        delim_pattern = re.compile(r'^[ \t]*-{25,}[ \t]*$', re.MULTILINE)

        for fn in all_txt:
            fpath = os.path.join(directory, fn)
            try:
                with open(fpath, 'r', encoding='utf-8', errors='ignore') as fl:
                    full_text = fl.read()
            except Exception:
                continue

            matches = list(delim_pattern.finditer(full_text))
            chunks = []
            last_idx = 0
            for m in matches:
                seg = full_text[last_idx:m.start()].strip()
                if seg: chunks.append(seg)
                last_idx = m.end()
            if last_idx < len(full_text):
                seg = full_text[last_idx:].strip()
                if seg: chunks.append(seg)

            for chunk in chunks:
                chap_num = None
                m_sc = re.search(r'Số chương(?:\s*liên\s*tục)?:\s*(\d+)', chunk)
                if m_sc:
                    chap_num = int(m_sc.group(1))
                else:
                    m_c = re.search(r'(?:^|\n)(?:Chương|Chapter|Thứ|Thu)\s*0*(\d+)', chunk, re.IGNORECASE)
                    if m_c:
                        chap_num = int(m_c.group(1))

                m_title = re.search(r'^Tiêu đề:\s*([^\r\n]+)', chunk, re.MULTILINE)
                if m_title:
                    title = m_title.group(1).strip()
                else:
                    lines = [l.strip() for l in chunk.splitlines() if l.strip() and not l.strip().startswith(('=', '-'))]
                    title = lines[0] if lines else f"Chương {chap_num}"

                is_err = False
                reason = ""
                for tag in error_tags:
                    if tag in chunk:
                        is_err = True
                        reason = tag
                        break

                if not is_err:
                    lines = [l.strip() for l in chunk.splitlines() if l.strip() and not l.strip().startswith(meta_prefixes)]
                    body_len = sum(len(l) for l in lines)
                    if body_len < 60 and not any(kw in title.lower() for kw in ['thông báo', 'tranh minh họa', 'minh họa', 'ảnh']):
                        is_err = True
                        reason = "Nội dung quá ngắn / rỗng (< 60 ký tự)"

                if chap_num is not None:
                    found_chap_nums.add(chap_num)
                    if chap_num > max_chap:
                        max_chap = chap_num

                if is_err and chap_num is not None:
                    c_url, n_url = _extract_urls_from_chunk(chunk)
                    results.append({
                        'chap_num': chap_num,
                        'title': title,
                        'file': fn,
                        'reason': reason,
                        'type': 'marked',
                        'url': c_url,
                        'novel_url': n_url
                    })

        # Quét gap (ngắt quãng / nhảy cóc) trong dải 1..max_chap
        for c in range(1, max_chap + 1):
            if c not in found_chap_nums:
                g_start = ((c - 1) // 10) * 10 + 1
                results.append({
                    'chap_num': c,
                    'title': f"Chương {c}",
                    'file': f"ch{g_start}-ch*.txt",
                    'reason': "Khuyết số chương trong chuỗi tuần tự (Chưa cào / Bị nhảy cóc)",
                    'type': 'gap',
                    'url': '',
                    'novel_url': ''
                })

        results.sort(key=lambda x: x['chap_num'])
        return results

    def attach_url_to_chapter_marker(self, directory, chap_num, chap_url, out_format="Cũ", file_hint=None):
        """Gắn bổ sung 'URL đọc: ...' vào thẻ đánh dấu chương lỗi nếu thẻ đó chưa có link chương."""
        if not directory or not chap_url or not os.path.exists(directory):
            return False
        try:
            chap_num = int(chap_num)
            chap_url = str(chap_url).strip()
            if not chap_url.startswith(("http://", "https://")):
                return False

            if "Mới" in out_format or os.path.exists(os.path.join(directory, "Truyen_Gop.txt")):
                fpath = os.path.join(directory, "Truyen_Gop.txt")
                if not os.path.exists(fpath):
                    return False
                with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
                    full_text = f.read()
                pattern = rf'(?:^|\n)(#ch:\s*(?:Chương|Chapter|Thứ|Thu)?\s*0*{chap_num}\b[^\n]*\n[\s\S]*?)(?=(?:\n#ch:|\Z))'
                match = re.search(pattern, full_text, re.IGNORECASE)
                if not match:
                    return False
                block = match.group(1)
                if "[ĐÁNH DẤU CHƯƠNG:" not in block:
                    return False
                if re.search(r'^URL đọc:\s*https?://', block, re.MULTILINE | re.IGNORECASE):
                    return False
                if re.search(r'^URL đọc:.*$', block, re.MULTILINE):
                    new_block = re.sub(r'^URL đọc:.*$', f"URL đọc: {chap_url}", block, count=1, flags=re.MULTILINE)
                else:
                    new_block = re.sub(r'^(Lý do:[^\n]*\n)', rf'\1URL đọc: {chap_url}\n', block, count=1, flags=re.MULTILINE)
                    if new_block == block:
                        new_block = re.sub(r'^(Số chương:[^\n]*\n)', rf'\1URL đọc: {chap_url}\n', block, count=1, flags=re.MULTILINE)
                if new_block != block:
                    start, end = match.span(1)
                    with open(fpath, 'w', encoding='utf-8') as f:
                        f.write(full_text[:start] + new_block + full_text[end:])
                    return True
                return False

            candidates = []
            if file_hint and '*' not in str(file_hint):
                hp = os.path.join(directory, str(file_hint))
                if os.path.exists(hp):
                    candidates.append(hp)
            group_start = ((chap_num - 1) // 10) * 10 + 1 if chap_num > 0 else 0
            for pat in [os.path.join(directory, f"ch{group_start}-ch*.txt"), os.path.join(directory, "ch1-ch*.txt")]:
                for fp in glob.glob(pat):
                    if fp not in candidates:
                        candidates.append(fp)

            delim_line = "\n\n--------------------------------------------------\n\n"
            delim = re.compile(r'^[ \t]*-{25,}[ \t]*$', re.MULTILINE)
            for fp in candidates:
                with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
                    full_text = f.read()
                matches = list(delim.finditer(full_text))
                raw_chunks = []
                last_idx = 0
                for m in matches:
                    seg = full_text[last_idx:m.start()].strip()
                    if seg: raw_chunks.append(seg)
                    last_idx = m.end()
                if last_idx < len(full_text):
                    seg = full_text[last_idx:].strip()
                    if seg: raw_chunks.append(seg)

                modified = False
                for idx, chk in enumerate(raw_chunks):
                    m_sc = re.search(r'Số chương(?:\s*liên\s*tục)?:\s*(\d+)', chk)
                    c_num = int(m_sc.group(1)) if m_sc else None
                    if c_num == chap_num and "[ĐÁNH DẤU CHƯƠNG:" in chk:
                        if re.search(r'^URL đọc:\s*https?://', chk, re.MULTILINE | re.IGNORECASE):
                            return False
                        if re.search(r'^URL đọc:.*$', chk, re.MULTILINE):
                            new_chk = re.sub(r'^URL đọc:.*$', f"URL đọc: {chap_url}", chk, count=1, flags=re.MULTILINE)
                        else:
                            new_chk = re.sub(r'^(Lý do:[^\n]*\n)', rf'\1URL đọc: {chap_url}\n', chk, count=1, flags=re.MULTILINE)
                            if new_chk == chk:
                                new_chk = re.sub(r'^(Số chương:[^\n]*\n)', rf'\1URL đọc: {chap_url}\n', chk, count=1, flags=re.MULTILINE)
                        if new_chk != chk:
                            raw_chunks[idx] = new_chk
                            modified = True
                        break
                if modified:
                    with open(fp, 'w', encoding='utf-8') as f:
                        f.write(delim_line.join(raw_chunks) + delim_line)
                    return True
        except Exception:
            pass
        return False

    def update_or_replace_chapter_in_file(self, directory, chap_num, title_text, content, out_format="Cũ", add_title=True, file_hint=None):
        """
        Thay thế slot chương bị lỗi/đánh dấu hoặc chèn chương bị khuyết vào đúng file txt hiện có
        mà TUYỆT ĐỐI KHÔNG làm mất hoặc ghi đè các chương khác trong file.
        """
        try:
            chap_num = int(chap_num)
            clean_content = content.strip()
            title_block = f"{title_text}\n\n" if add_title else ""
            delim_line = "\n\n--------------------------------------------------\n\n"

            # 1. Format Mới (Truyen_Gop.txt)
            if "Mới" in out_format or os.path.exists(os.path.join(directory, "Truyen_Gop.txt")):
                filepath = os.path.join(directory, "Truyen_Gop.txt")
                if not os.path.exists(filepath):
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(f"#vol: Tập 1\n#ch: {title_text}\n{clean_content}\n\n")
                    return "Truyen_Gop.txt"

                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    full_text = f.read()

                pattern = rf'(?:^|\n)(#ch:\s*(?:Chương|Chapter|Thứ|Thu)?\s*0*{chap_num}\b[^\n]*\n[\s\S]*?)(?=(?:\n#ch:|\Z))'
                match = re.search(pattern, full_text, re.IGNORECASE)

                if match:
                    start, end = match.span(1)
                    updated_text = full_text[:start] + f"#ch: {title_text}\n{clean_content}\n\n" + full_text[end:]
                else:
                    chunks = re.split(r'(?=(?:^|\n)#ch:\s*)', full_text)
                    inserted = False
                    for idx, chk in enumerate(chunks):
                        m = re.search(r'#ch:\s*(?:Chương|Chapter|Thứ|Thu)?\s*0*(\d+)', chk, re.IGNORECASE)
                        if m and int(m.group(1)) > chap_num:
                            chunks.insert(idx, f"#ch: {title_text}\n{clean_content}\n\n")
                            inserted = True
                            break
                    if not inserted:
                        chunks.append(f"#ch: {title_text}\n{clean_content}\n\n")
                    updated_text = "".join(chunks)

                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(updated_text)
                return "Truyen_Gop.txt"

            # 2. Format Cũ: chX-chY.txt
            group_start = ((chap_num - 1) // 10) * 10 + 1 if chap_num > 0 else 1
            pattern = os.path.join(directory, f"ch{group_start}-ch*.txt")
            matching_files = [f for f in glob.glob(pattern) if not re.search(r'-p\d+\.txt$', f, re.IGNORECASE)]

            target_filepath = None
            if file_hint and '*' not in str(file_hint):
                hint_path = os.path.join(directory, str(file_hint))
                if os.path.exists(hint_path):
                    target_filepath = hint_path
            if not target_filepath and matching_files:
                target_filepath = matching_files[0]
            if not target_filepath:
                if chap_num == 0 and os.path.exists(os.path.join(directory, "ch0-ch0.txt")):
                    target_filepath = os.path.join(directory, "ch0-ch0.txt")
                else:
                    target_filepath = os.path.join(directory, f"ch{group_start}-ch{chap_num}.txt")

            new_chunk_body = f"{title_block}{clean_content}"

            if not os.path.exists(target_filepath):
                with open(target_filepath, 'w', encoding='utf-8') as f:
                    f.write(new_chunk_body + delim_line)
                return os.path.basename(target_filepath)

            with open(target_filepath, 'r', encoding='utf-8', errors='ignore') as f:
                full_text = f.read()

            delim = re.compile(r'^[ \t]*-{25,}[ \t]*$', re.MULTILINE)
            matches = list(delim.finditer(full_text))
            raw_chunks = []
            last_idx = 0
            for m in matches:
                seg = full_text[last_idx:m.start()].strip()
                if seg: raw_chunks.append(seg)
                last_idx = m.end()
            if last_idx < len(full_text):
                seg = full_text[last_idx:].strip()
                if seg: raw_chunks.append(seg)

            chunk_items = []
            for chk in raw_chunks:
                m_sc = re.search(r'Số chương(?:\s*liên\s*tục)?:\s*(\d+)', chk)
                c_num = int(m_sc.group(1)) if m_sc else None
                if c_num is None:
                    m_c = re.search(r'(?:^|\n)(?:#ch:\s*)?(?:Chương|Chapter|Thứ|Thu)\s*0*(\d+)', chk, re.IGNORECASE)
                    if m_c: c_num = int(m_c.group(1))
                chunk_items.append((c_num, chk))

            found_idx = None
            for idx, (c_num, chk) in enumerate(chunk_items):
                if c_num == chap_num:
                    found_idx = idx
                    break

            if found_idx is not None:
                chunk_items[found_idx] = (chap_num, new_chunk_body)
            else:
                inserted = False
                for idx, (c_num, chk) in enumerate(chunk_items):
                    if c_num is not None and c_num > chap_num:
                        chunk_items.insert(idx, (chap_num, new_chunk_body))
                        inserted = True
                        break
                if not inserted:
                    chunk_items.append((chap_num, new_chunk_body))

            final_chunks = [chk for (c_num, chk) in chunk_items]
            final_text = delim_line.join(final_chunks) + delim_line

            with open(target_filepath, 'w', encoding='utf-8') as f:
                f.write(final_text)

            valid_nums = [c_num for (c_num, _) in chunk_items if c_num is not None]
            max_in_file = max(valid_nums) if valid_nums else chap_num
            cur_bname = os.path.basename(target_filepath)
            expected_bname = f"ch{group_start}-ch{max_in_file}.txt"
            if chap_num > 0 and re.match(r'^ch\d+-ch\d+\.txt$', cur_bname, re.IGNORECASE) and cur_bname != expected_bname and cur_bname != "ch0-ch0.txt":
                new_filepath = os.path.join(directory, expected_bname)
                try:
                    os.replace(target_filepath, new_filepath)
                    target_filepath = new_filepath
                except Exception:
                    pass

            return os.path.basename(target_filepath)
        except Exception as e:
            if hasattr(self, 'log'):
                self.log(f"   ❌ Lỗi cập nhật chương {chap_num} vào file: {e}")
            return None




# =====================================================================
# MODULE: tientrinh/dieuhuongchuong.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Mixin điều hướng, duyệt chương, phân tích trạng thái DOM và TOC SangTacViet.
"""

import re
import os
import time
import threading
import urllib.parse
import winsound
from PyQt6.QtCore import Qt, QTimer



class STVNavigatorMixin:
    """Mixin cung cấp logic điều hướng chương, quản lý tab/alert, kiểm tra DOM, và xử lý canonical TOC."""

    def play_alert_sound(self):
        try:
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except Exception:
            pass

    def get_stv_source_chapter_count(self, driver):
        r"""
        Lấy số chương thực tế khả dụng của nguồn đang chọn trên SangTacViet:
        1. Ưu tiên số 1: <span id="noofchapter"> (VD: <span id="noofchapter">75</span> chương)
        2. Ưu tiên số 2: Thẻ nguồn active (.rd-tag có style chứa #eeeeee hoặc class active: 'sfacg 75 chương')
        3. Ưu tiên số 3: Quét các thẻ .rd-tag chứa '\d+ chương'
        """
        try:
            val = driver.execute_script(r'''
                let spanNo = document.getElementById('noofchapter');
                if (spanNo) {
                    let n = parseInt((spanNo.innerText || spanNo.textContent || '').trim());
                    if (!isNaN(n) && n > 0) return n;
                }
                let activeTag = document.querySelector('.rd-tag[style*="background-color: #eeeeee"], .rd-tag[style*="background-color:#eeeeee"], .rd-tag.active');
                if (activeTag) {
                    let m = (activeTag.innerText || activeTag.textContent || '').match(/(\d+)\s*chương/i);
                    if (m) return parseInt(m[1]);
                }
                let allTags = Array.from(document.querySelectorAll('.rd-tag'));
                for (let t of allTags) {
                    let m = (t.innerText || t.textContent || '').match(/(\d+)\s*chương/i);
                    if (m) return parseInt(m[1]);
                }
                return 0;
            ''')
            if val and isinstance(val, int) and val > 0:
                return val
        except Exception:
            pass
        return 0

    def check_and_close_extra_tabs(self, driver):
        """
        Kiểm tra xem trình duyệt có tự động mở thêm tab mới (popup, napsf.php, tab nạp tiền, quảng cáo...) hay không.
        Trả về: (has_new_tab, closed_tabs_list, is_paywall)
        """
        try:
            handles = driver.window_handles
        except Exception:
            return False, [], False

        if len(handles) <= 1:
            return False, [], False

        main_handle = getattr(self, "main_window_handle", None)
        if not main_handle or main_handle not in handles:
            main_handle = None
            for h in handles:
                try:
                    driver.switch_to.window(h)
                    cur_u = (driver.current_url or '').lower()
                    if ('/truyen/' in cur_u or '/ttruyen/' in cur_u or 'sangtacviet' in cur_u) and not any(kw in cur_u for kw in ['napsf', 'nap.php', 'paypal', 'momo']):
                        main_handle = h
                        break
                except Exception:
                    pass
            if not main_handle:
                main_handle = handles[0]
            self.main_window_handle = main_handle

        closed_tabs = []
        is_paywall = False

        for h in handles:
            if h != main_handle:
                tab_url = ""
                tab_title = ""
                try:
                    driver.switch_to.window(h)
                    tab_url = (driver.current_url or "").strip()
                    tab_title = (driver.title or "").strip()
                except Exception:
                    pass

                u_lower = tab_url.lower()
                t_lower = tab_title.lower()
                tab_is_pw = any(kw in u_lower or kw in t_lower for kw in [
                    'napsf', 'sfpoint', 'nạp', 'nap', 'mua chương', 'pay', 'coin', 'vip', 'diem'
                ])
                if tab_is_pw:
                    is_paywall = True

                # Nhận diện tab trang chủ / tab trắng nội bộ của trình duyệt (Edge New Tab, MSN, about:blank...)
                is_internal = any(kw in u_lower for kw in [
                    'ntp.msn.com', 'edge://newtab', 'chrome://newtab', 'about:blank', 'edge://', 'chrome://'
                ]) and not any(kw in u_lower for kw in ['sangtacviet', '/truyen/', '/ttruyen/'])

                closed_tabs.append({
                    "url": tab_url,
                    "title": tab_title,
                    "is_paywall": tab_is_pw,
                    "is_internal": is_internal
                })

                try:
                    driver.close()
                except Exception:
                    pass

        try:
            driver.switch_to.window(main_handle)
        except Exception:
            try:
                if driver.window_handles:
                    driver.switch_to.window(driver.window_handles[0])
                    self.main_window_handle = driver.window_handles[0]
            except Exception:
                pass

        if is_paywall:
            self._paywall_detected = True
        else:
            self._extra_tab_closed = True

        return True, closed_tabs, is_paywall

    def check_and_dismiss_stv_alert(self, driver):
        """
        Kiểm tra và tự động đóng hộp thoại alert() của trình duyệt,
        đồng thời kiểm tra và tắt các tab mới tự động mở nếu có.
        """
        has_tab, closed_tabs, is_pw = self.check_and_close_extra_tabs(driver)
        if has_tab:
            self._extra_tab_closed = True
            if is_pw:
                self._paywall_detected = True

        try:
            alert = driver.switch_to.alert
            alert_text = (alert.text or '').strip()
            alert.accept()
            is_fail = bool(alert_text)
            if alert_text:
                a_lower = alert_text.lower()
                if any(kw in a_lower for kw in ['sfpoint', 'napsf', 'mua chương', 'nạp thêm để mua', 'không đủ sfpoint', 'chương vip']) or ('không đủ' in a_lower and 'nạp' in a_lower):
                    self._paywall_detected = True
            return alert_text, is_fail
        except Exception:
            pass

        try:
            intercepted = driver.execute_script("let s = window.lastAlertMsg || ''; window.lastAlertMsg = ''; return s;")
            if intercepted:
                i_lower = intercepted.lower()
                if any(kw in i_lower for kw in ['sfpoint', 'napsf', 'mua chương', 'nạp thêm để mua', 'không đủ sfpoint', 'chương vip']) or ('không đủ' in i_lower and 'nạp' in i_lower):
                    self._paywall_detected = True
                return intercepted.strip(), True
        except Exception:
            pass
        return None, False

    def get_stv_chapter_status(self, driver, current_chap=None, expected_canon_idx=None):
        """
        Phân tích chính xác trạng thái DOM của trang đọc SangTacViet:
        - ready: True/False
        - status: 'ready', 'captcha', 'error_4002', 'stv_load_failed', 'paywall', 'extra_tab_opened', 'loading', 'stale', 'too_short', 'not_loaded', 'error'
        - reason: Mô tả chi tiết lý do (phục vụ log và chẩn đoán chính xác)
        """
        has_new_tab, closed_tabs, is_pw = self.check_and_close_extra_tabs(driver)
        if has_new_tab:
            detail_tabs = ", ".join(f"'{t['title']}' ({t['url']})" for t in closed_tabs if t.get('url') or t.get('title'))
            if is_pw:
                self._paywall_detected = True
                return {
                    "ready": False,
                    "status": "paywall",
                    "reason": f"Phát hiện mở tab nạp tiền/SFPoint: {detail_tabs}",
                    "closed_tabs": closed_tabs,
                    "is_paywall": True
                }
            else:
                self._extra_tab_closed = False
                self.log(f"   ℹ️ Đã tự động đóng tab phụ/quảng cáo: {detail_tabs}")

        alert_text, is_fail = self.check_and_dismiss_stv_alert(driver)
        if getattr(self, '_paywall_detected', False):
            return {
                "ready": False,
                "status": "paywall",
                "reason": "Phát hiện mở tab nạp tiền khi tải chương",
                "is_paywall": True
            }

        try:
            res = driver.execute_script(r"""
                let pathParts = window.location.pathname.split('/').filter(x => x);
                let isReaderUrl = pathParts.length >= 5 && pathParts[4] !== '0' && pathParts[4] !== '1';
                let hasMenuDom = !!(document.getElementById('chapterlist') || 
                                    document.getElementById('chaptercontainerinner') || 
                                    document.querySelector('.listchapitem'));
                let isMenu = (!isReaderUrl && hasMenuDom) || (pathParts.length <= 4 && hasMenuDom);
                if (isMenu) {
                    return {ready: false, status: 'on_menu_page', reason: 'Trình duyệt đang ở trang Menu (chưa vào trang đọc chương)', title: '', text: ''};
                }

                let titleEl = document.getElementById('bookchapnameholder');
                let title = titleEl ? (titleEl.innerText || titleEl.textContent || '').trim() : '';

                let container = document.getElementById('content-container');
                let box = container ? (container.querySelector('.contentbox') || container.querySelector('[id^="cld-"]') || container) : null;
                let text = box ? (box.innerText || box.textContent || '').trim() : '';
                let lower = text.toLowerCase();

                // 0. KIỂM TRA ALERT INTERCEPTOR
                let alertMsg = (window.lastAlertMsg || '').toLowerCase();
                if (alertMsg.includes('sfpoint') || alertMsg.includes('napsf') || alertMsg.includes('mua chương') || (alertMsg.includes('không đủ') && alertMsg.includes('nạp'))) {
                    return {ready: false, status: 'paywall', reason: 'Chương VIP yêu cầu nạp SFPoint / mua chương: ' + (window.lastAlertMsg || ''), title: title, text: text};
                }
                if (alertMsg.includes('bị khóa') || alertMsg.includes('đã khóa') || alertMsg.includes('锁定') || alertMsg.includes('屏蔽')) {
                    return {ready: false, status: 'stv_load_failed', is_permanent: true, reason: 'Chương này đã bị khóa trên nguồn: ' + (window.lastAlertMsg || ''), title: title, text: text};
                }
                if (alertMsg.includes('4002') || alertMsg.includes('quá tải') || alertMsg.includes('vui lòng thử lại sau')) {
                    return {ready: false, status: 'error_4002', reason: 'Máy chủ phản hồi mã lỗi 4002 / Quá tải', title: title, text: text};
                }
                if (alertMsg.includes('xác thực') || alertMsg.includes('captcha') || alertMsg.includes('21')) {
                    return {ready: false, status: 'captcha', reason: 'Phát hiện yêu cầu xác thực Captcha trên trang', title: title, text: text};
                }

                // 1. KIỂM TRA CAPTCHA
                let captchaSelector = '.captcha-window, #captchadiv, .captcha-container, [id*="captcha-modal"], [class*="captcha-modal"], .captcha-provider, img.captcha-image, textarea.captcha-input, input.captcha-input, button.captcha-button, iframe[src*="turnstile"], iframe[src*="challenges"], .cf-turnstile, div[class*="turnstile"]';
                let captchaNodes = document.querySelectorAll(captchaSelector);
                for (let cn of captchaNodes) {
                    let st = window.getComputedStyle(cn);
                    if (st.display !== 'none' && st.visibility !== 'hidden' && st.opacity !== '0') {
                        let r = cn.getBoundingClientRect();
                        if (r.width > 0 && r.height > 0) {
                            return {ready: false, status: 'captcha', reason: 'Hộp thoại Captcha đang mở (Cloudflare Turnstile / STV Captcha)', title: title, text: text};
                        }
                    }
                }
                let pageTitle = document.title ? document.title.toLowerCase() : '';
                if (pageTitle.includes('just a moment') || pageTitle.includes('cloudflare') || document.getElementById('challenge-stage') || document.querySelector('#cf-wrapper')) {
                    return {ready: false, status: 'captcha', reason: 'Cloudflare Challenge Shield đang bảo vệ trang', title: title, text: text};
                }
                let bodyText = document.body ? (document.body.innerText || '').toLowerCase() : '';
                if ((bodyText.includes('xác thực') && (bodyText.includes('mã xác thực') || bodyText.includes('nhập mã xác nhận') || bodyText.includes('cloudflare turnstile') || bodyText.includes('turnstile'))) && (!container || text.length < 50)) {
                    return {ready: false, status: 'captcha', reason: 'Phát hiện yêu cầu xác thực Captcha trên trang', title: title, text: text};
                }

                // 2. KIỂM TRA LỖI NỘI DUNG NHẠY CẢM / BỊ KHÓA / TẢI THẤT BẠI
                if (text.length < 250) {
                    if (lower.includes('sfpoint') || lower.includes('napsf') || (lower.includes('không đủ') && lower.includes('mua chương')) || (lower.includes('tài khoản không đủ') && lower.includes('nạp'))) {
                        return {ready: false, status: 'paywall', reason: 'Nội dung yêu cầu nạp SFPoint để mở khóa chương', title: title, text: text};
                    }

                    let isSensitiveOrCensored = lower.includes('từ ngữ nhạy cảm') || 
                                                (lower.includes('nhạy cảm') && lower.includes('chỉnh sửa')) || 
                                                (lower.includes('nhạy cảm') && lower.includes('chờ tác giả')) || 
                                                lower.includes('chờ tác giả chỉnh sửa');
                    if (isSensitiveOrCensored) {
                        return {ready: false, status: 'stv_load_failed', reason: 'Nội dung có từ ngữ nhạy cảm, đang chờ tác giả chỉnh sửa lại', title: title, text: text};
                    }

                    let isLocked = lower.includes('chương này đã bị khóa') ||
                                   lower.includes('chương bị khóa') ||
                                   lower.includes('chương đã bị khóa') ||
                                   lower.includes('nội dung bị khóa') ||
                                   lower.includes('nội dung đã bị khóa') ||
                                   lower.includes('đang bị khóa') ||
                                   lower.includes('tạm thời bị khóa') ||
                                   lower.includes('bị khóa bởi') ||
                                   lower.includes('chương bị ẩn') ||
                                   lower.includes('chương này đã bị ẩn') ||
                                   lower.includes('nội dung đã bị ẩn') ||
                                   lower.includes('chờ kiểm duyệt') ||
                                   lower.includes('đang kiểm duyệt') ||
                                   lower.includes('chờ xét duyệt') ||
                                   lower.includes('đang xét duyệt') ||
                                   lower.includes('chương vip chưa mở') ||
                                   lower.includes('chương vip chưa được mở khóa') ||
                                   lower.includes('章节已锁定') ||
                                   lower.includes('该章节已被锁定') ||
                                   lower.includes('章节被锁定') ||
                                   lower.includes('章节锁定') ||
                                   lower.includes('内容已锁定') ||
                                   lower.includes('本章已锁定') ||
                                   lower.includes('章节审核中') ||
                                   lower.includes('内容审核中') ||
                                   lower.includes('该章节未通过审核') ||
                                   lower.includes('已被屏蔽') ||
                                   lower.includes('章节已屏蔽');
                    if (isLocked) {
                        return {ready: false, status: 'stv_load_failed', is_permanent: true, reason: 'Chương này đã bị khóa bởi tác giả hoặc nhà phát hành (Ciweimao/Nguồn)', title: title, text: text};
                    }

                    // Đặc thù Ciweimao / nguồn VIP: nội dung ngắn kèm thông báo chương VIP chưa mở khóa
                    let hasVipNotice = (lower.includes('chương vip') || lower.includes('đây là chương vip') || lower.includes('nội dung vip')) &&
                                       (lower.includes('mở khóa') || lower.includes('đăng nhập') || lower.includes('chưa mua') || lower.includes('trả phí'));
                    if (hasVipNotice) {
                        return {ready: false, status: 'stv_load_failed', is_permanent: true, reason: 'Chương VIP bị khóa / chưa được mở khóa trên nguồn', title: title, text: text};
                    }

                    let isDeletedOrNonexistent = lower.includes('nội dung đã bị xóa') || lower.includes('chương không tồn tại') || lower.includes('chương này chưa ra');
                    if (isDeletedOrNonexistent) {
                        return {ready: false, status: 'stv_load_failed', is_permanent: true, reason: 'Chương không tồn tại hoặc nội dung đã bị xóa từ nguồn gốc', title: title, text: text};
                    }

                    let isFailedLoad = lower.includes('tải chương thất bại') || 
                                       lower.includes('thử rescan') || 
                                       (lower.includes('chưa có nội dung') && text.length < 100);
                    if (isFailedLoad) {
                        return {ready: false, status: 'stv_load_failed', can_rescan: true, reason: 'Máy chủ STV báo: Tải chương thất bại (thử rescan)', title: title, text: text};
                    }

                    if (lower.includes('không cần báo lỗi này') || 
                        lower.includes('máy chủ tự khắc phục') || 
                        lower.includes('4002') || 
                        lower.includes('504 gateway time-out') ||
                        (lower.includes('có lỗi phát sinh') && text.length < 100)) {
                        return {ready: false, status: 'error_4002', reason: 'Máy chủ phản hồi mã lỗi 4002 / Quá tải', title: title, text: text};
                    }

                    if (lower.includes('đang tải nội dung') || lower.includes('nhấp vào để tải chương')) {
                        return {ready: false, status: 'loading', reason: 'Đang tải nội dung / Chờ click nạp', title: title, text: text};
                    }
                }

                // 3. Kiểm tra Tiêu Đề Chương & phản hồi readchapter / loginmodal (Ciweimao VIP/Khóa)
                let isTitlePlaceholder = !title || title === '_' || title === '-' || title === '...' || title.toLowerCase().includes('đang tải');
                if (isTitlePlaceholder && text.length < 80) {
                    let lr = window.__stvLastReadResp;
                    if (lr && lr.code && lr.code !== '0') {
                        let c = String(lr.code);
                        let msg = (lr.err || lr.info || '').trim();
                        let msgLow = msg.toLowerCase();
                        if (c === '21') {
                            return {ready: false, status: 'captcha', reason: 'Máy chủ yêu cầu Captcha (code 21)', title: title, text: text};
                        }
                        if (c === '4002') {
                            return {ready: false, status: 'error_4002', reason: 'Máy chủ quá tải (code 4002)', title: title, text: text};
                        }
                        if (msgLow.includes('sfpoint') || msgLow.includes('napsf') || (msgLow.includes('không đủ') && msgLow.includes('nạp'))) {
                            return {ready: false, status: 'paywall', reason: 'Chương VIP yêu cầu nạp SFPoint: ' + msg, title: title, text: text};
                        }
                        if (c === '12' || c === '13' || c === '5' || c === '15' || c === '18' || c === '19') {
                            return {ready: false, status: 'stv_load_failed', is_permanent: true, reason: 'Chương VIP/Khóa trên nguồn (Mã ' + c + (msg ? ': ' + msg : ' - Yêu cầu đăng nhập / chưa mở khóa') + ')', title: title, text: text};
                        }
                    }
                    let loginModal = document.getElementById('loginmodal');
                    if (loginModal) {
                        let lmStyle = window.getComputedStyle(loginModal);
                        if (loginModal.classList.contains('show') || (lmStyle.display !== 'none' && lmStyle.visibility !== 'hidden')) {
                            return {ready: false, status: 'stv_load_failed', is_permanent: true, reason: 'Chương VIP yêu cầu đăng nhập / chưa được mở khóa trên nguồn (Ciweimao/STV)', title: title, text: text};
                        }
                    }
                    return {ready: false, status: 'loading', reason: 'Tiêu đề đang nạp (_/...)', title: title, text: ''};
                }

                if (!container) {
                    return {ready: false, status: 'not_loaded', reason: 'Chưa có khung content-container', title: title, text: ''};
                }

                // 4. KIỂM TRA TRẠNG THÁI NỘI DUNG
                let hasImg = !!(container && (container.querySelector('img') || container.querySelector('.comicpage')));
                if (hasImg) {
                    let curCid = (window.currentid || '').toString();
                    return {
                        ready: true, 
                        status: 'ready', 
                        reason: 'Sẵn sàng (Chương có ảnh minh họa)', 
                        title: title, 
                        sample: text.substring(0, 150) || '[Ảnh minh họa]', 
                        length: text.length,
                        has_img: true,
                        cid: curCid,
                        url: window.location.href || ''
                    };
                }

                if (text.length < 15) {
                    return {ready: false, status: 'too_short', reason: `Nội dung quá ngắn (${text.length} ký tự)`, title: title, text: text, has_img: false};
                }

                let curCid = (window.currentid || '').toString();
                return {
                    ready: true, 
                    status: 'ready', 
                    reason: 'Sẵn sàng', 
                    title: title, 
                    sample: text.substring(0, 150), 
                    length: text.length,
                    has_img: false,
                    cid: curCid,
                    url: window.location.href || ''
                };
            """)

            if not res:
                if alert_text and is_fail:
                    canon_title = ""
                    canon_list = getattr(self, 'stv_canonical_chapters', None)
                    if canon_list and current_chap and 1 <= current_chap <= len(canon_list):
                        canon_title = (canon_list[current_chap - 1].get('title') or '').strip()
                    alert_lower = alert_text.lower()
                    if '4002' in alert_lower or 'quá tải' in alert_lower or 'vui lòng thử lại sau' in alert_lower:
                        return {"ready": False, "status": "error_4002", "reason": f"Máy chủ phản hồi: {alert_text}", "alert_text": alert_text, "title": canon_title}
                    if 'xác nhận' in alert_lower or 'captcha' in alert_lower or '21' in alert_lower:
                        return {"ready": False, "status": "captcha", "reason": f"Yêu cầu xác thực Captcha: {alert_text}", "alert_text": alert_text, "title": canon_title}
                    if any(kw in alert_lower for kw in ['sfpoint', 'napsf', 'mua chương', 'nạp thêm để mua', 'không đủ sfpoint', 'chương vip']) or ('không đủ' in alert_lower and 'nạp' in alert_lower):
                        self._paywall_detected = True
                        return {"ready": False, "status": "paywall", "reason": f"Chương VIP yêu cầu nạp điểm/SFPoint: {alert_text}", "alert_text": alert_text, "title": canon_title, "is_paywall": True}
                    return {"ready": False, "status": "stv_load_failed", "reason": f"Web báo lỗi: {alert_text}", "alert_text": alert_text, "title": canon_title}
                return {"ready": False, "status": "error", "reason": "Không lấy được phản hồi DOM"}

            if res.get('ready') and res.get('length', 0) >= 250:
                pass
            elif alert_text and is_fail:
                canon_title = res.get('title') or ""
                if not canon_title or canon_title in ['-', '_', '...']:
                    canon_list = getattr(self, 'stv_canonical_chapters', None)
                    if canon_list and current_chap and 1 <= current_chap <= len(canon_list):
                        canon_title = (canon_list[current_chap - 1].get('title') or '').strip()
                alert_lower = alert_text.lower()
                if '4002' in alert_lower or 'quá tải' in alert_lower or 'vui lòng thử lại sau' in alert_lower:
                    return {"ready": False, "status": "error_4002", "reason": f"Máy chủ phản hồi mã lỗi 4002 / Quá tải ({alert_text})", "alert_text": alert_text, "title": canon_title}
                if 'xác nhận' in alert_lower or 'captcha' in alert_lower or '21' in alert_lower:
                    return {"ready": False, "status": "captcha", "reason": f"Yêu cầu xác thực Captcha: {alert_text}", "alert_text": alert_text, "title": canon_title}
                if any(kw in alert_lower for kw in ['sfpoint', 'napsf', 'mua chương', 'nạp thêm để mua', 'không đủ sfpoint', 'chương vip']) or ('không đủ' in alert_lower and 'nạp' in alert_lower):
                    self._paywall_detected = True
                    return {"ready": False, "status": "paywall", "reason": f"Chương VIP yêu cầu nạp điểm/SFPoint ({alert_text})", "alert_text": alert_text, "title": canon_title, "is_paywall": True}
                return {"ready": False, "status": "stv_load_failed", "reason": f"Web báo lỗi: {alert_text}", "alert_text": alert_text, "title": canon_title}

            if res.get('status') in ('paywall', 'stv_load_failed'):
                raw_t = (res.get('title') or '').strip()
                if not raw_t or raw_t in ['-', '_', '...']:
                    canon_list = getattr(self, 'stv_canonical_chapters', None)
                    eff_idx = expected_canon_idx if expected_canon_idx is not None else getattr(self, 'canon_cursor_idx', -1)
                    if canon_list and eff_idx is not None and 0 <= eff_idx < len(canon_list):
                        res['title'] = (canon_list[eff_idx].get('title') or '').strip()
                    elif canon_list and current_chap is not None:
                        c_fallback = self.find_canonical_chapter(current_chap, prefer_unvisited=False)
                        if c_fallback:
                            res['title'] = (c_fallback.get('title') or '').strip()
                if res.get('status') == 'paywall':
                    res['is_paywall'] = True
                    self._paywall_detected = True
                return res

            if not res.get("ready"):
                return res

            # Kiểm tra chống Stale DOM
            last_info = getattr(self, 'stv_last_read_info', None)
            if last_info:
                last_chap_saved = last_info.get('chap_num')
                if current_chap is None or last_chap_saved is None or current_chap != last_chap_saved:
                    cur_title = res.get('title', '').strip()
                    last_title = last_info.get('title', '').strip()
                    cur_sample = res.get('sample', '').strip()
                    last_sample = last_info.get('sample', '').strip()
                    cur_cid = str(res.get('cid', '') or '').strip()
                    last_cid = str(last_info.get('cid', '') or '').strip()
                    
                    is_same_sample = False
                    if cur_sample and last_sample and len(cur_sample) >= 50 and len(last_sample) >= 50:
                        min_len = min(len(cur_sample), len(last_sample), 100)
                        if cur_sample[:min_len] == last_sample[:min_len]:
                            is_same_sample = True
                    
                    is_same_title = bool(cur_title and last_title and cur_title == last_title)
                    is_same_cid = bool(cur_cid and last_cid and cur_cid == last_cid)
                    has_distinct_cids = bool(
                        cur_cid and last_cid
                        and cur_cid not in ('0', '1') and last_cid not in ('0', '1')
                        and cur_cid != last_cid
                    )

                    is_expected_title = False
                    canon_list = getattr(self, 'stv_canonical_chapters', None)
                    eff_idx_stale = expected_canon_idx if expected_canon_idx is not None else getattr(self, 'canon_cursor_idx', -1)
                    if canon_list and eff_idx_stale is not None and 0 <= eff_idx_stale < len(canon_list):
                        exp_entry = canon_list[eff_idx_stale]
                        exp_title = (exp_entry.get('title') or '').strip()
                        if exp_title and (exp_title == cur_title or exp_title in cur_title or cur_title in exp_title):
                            is_expected_title = True
                    elif canon_list and current_chap:
                        exp_entry = self.find_canonical_chapter(current_chap)
                        if exp_entry:
                            exp_title = (exp_entry.get('title') or '').strip()
                            if exp_title and (exp_title == cur_title or exp_title in cur_title or cur_title in exp_title):
                                is_expected_title = True

                    is_stale = False
                    if is_same_cid and not is_expected_title:
                        is_stale = True
                    elif not has_distinct_cids:
                        if is_same_title and not is_expected_title:
                            is_stale = True
                        elif is_same_sample and (is_same_title or is_same_cid or not is_expected_title):
                            is_stale = True

                    if is_stale:
                        return {"ready": False, "status": "stale", "reason": f"Nội dung trùng lặp chương cũ ({cur_title})", "title": cur_title}

            # 5. KIỂM TRA ĐÚNG CHƯƠNG CẦN CÀO
            if current_chap is not None and current_chap >= 0:
                cur_title = res.get('title', '').strip()
                cur_cid = str(res.get('cid', '') or '').strip()
                if not cur_cid or cur_cid in ['0', '1']:
                    u = res.get('url', '')
                    m_cid = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', u)
                    if m_cid:
                        cur_cid = m_cid.group(1)

                org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
                canon_list = getattr(self, 'stv_canonical_chapters', None)

                if canon_list and not getattr(self, '_active_lap_ho_chap', None):
                    visited_set = getattr(self, 'visited_cids', None) or set()
                    cur_canon_idx = -1
                    if cur_cid and cur_cid not in ['0', '1']:
                        cur_canon_idx = next((i for i, it in enumerate(canon_list) if str(it.get('cid', '')).strip() == cur_cid), -1)

                    if cur_cid and cur_cid in visited_set:
                        return {
                            "ready": False,
                            "status": "stale",
                            "reason": f"Trang hiện tại mang CID cũ ({cur_cid}) đã cào trước đó",
                            "title": cur_title,
                            "visited_cid": cur_cid
                        }

                    # Tự động nạp thêm mục lục nếu tiến trình cào vượt quá số chương trong cache cũ
                    if canon_list and current_chap is not None and current_chap > len(canon_list):
                        try:
                            tgt_h = (self.target_source_identity or {}).get('host')
                            tgt_b = (self.target_source_identity or {}).get('bookid')
                            tgt_s = (self.target_source_identity or {}).get('subid', '1')
                            if tgt_h and tgt_b:
                                fresh_toc = self.get_stv_canonical_chapters(driver, tgt_h, tgt_b, tgt_s)
                                if fresh_toc and len(fresh_toc) > len(canon_list):
                                    old_len = len(canon_list)
                                    self.stv_canonical_chapters = fresh_toc
                                    canon_list = fresh_toc
                                    self.log(f"📚 [MỤC LỤC TỰ ĐỘNG CẬP NHẬT]: Đã nạp thêm {len(fresh_toc) - old_len} chương mới (Tổng: {len(fresh_toc)} chương)!")
                                    if cur_cid and cur_cid not in ['0', '1']:
                                        cur_canon_idx = next((i for i, it in enumerate(canon_list) if str(it.get('cid', '')).strip() == cur_cid), -1)
                        except Exception:
                            pass

                    eff_idx = expected_canon_idx if expected_canon_idx is not None else getattr(self, 'canon_cursor_idx', -1)
                    if eff_idx is not None and 0 <= eff_idx < len(canon_list):
                        exp_idx = eff_idx
                    else:
                        canon_target = self.find_canonical_chapter(current_chap)
                        force_seq_st = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
                        has_ch0 = (canon_list[0].get('chap_num') == 0) and (not force_seq_st or getattr(self, '_has_ch0_on_disk', False)) if len(canon_list) > 0 else False
                        exp_idx = -1
                        if canon_target and canon_target in canon_list:
                            exp_idx = canon_list.index(canon_target)
                        elif 0 <= (current_chap if has_ch0 else (current_chap - 1)) < len(canon_list):
                            exp_idx = current_chap if has_ch0 else (current_chap - 1)

                    first_unvisited_idx = next(
                        (i for i, it in enumerate(canon_list) 
                         if str(it.get('cid', '')).strip() and str(it.get('cid', '')).strip() not in ('0', '1') and str(it.get('cid', '')).strip() not in visited_set), 
                        -1
                    )
                    # Ưu tiên first_unvisited_idx nếu có chương chưa cào nằm trước exp_idx để không nhảy cóc
                    if first_unvisited_idx != -1 and (exp_idx == -1 or first_unvisited_idx < exp_idx):
                        target_idx = first_unvisited_idx
                    else:
                        target_idx = exp_idx if exp_idx != -1 else first_unvisited_idx

                    if cur_canon_idx != -1 and target_idx != -1:
                        if cur_canon_idx == target_idx or (first_unvisited_idx != -1 and cur_canon_idx == first_unvisited_idx):
                            pass
                        elif cur_canon_idx < target_idx:
                            if cur_cid and cur_cid in visited_set:
                                return {
                                    "ready": False,
                                    "status": "stale",
                                    "reason": f"Trang hiện tại mang CID cũ ({cur_cid}) đã cào trước đó",
                                    "title": cur_title,
                                    "visited_cid": cur_cid
                                }
                            else:
                                pass
                        elif cur_canon_idx > target_idx:
                            skipped_t = canon_list[target_idx].get('title', f'Chương #{target_idx + 1}')
                            return {
                                "ready": False,
                                "status": "wrong_chapter",
                                "reason": f"Trang hiện tại bị NHẢY CÓC sang Chương #{cur_canon_idx + 1} ('{cur_title}'), bỏ qua Chương #{target_idx + 1} ('{skipped_t}') chưa cào!",
                                "title": cur_title,
                                "expected_title": skipped_t,
                                "expected_chap": target_idx + 1,
                                "actual_chap": cur_canon_idx + 1,
                                "expected_cid": str(canon_list[target_idx].get('cid', '') or ''),
                                "expected_url": str(canon_list[target_idx].get('url', '') or ''),
                                "actual_cid": cur_cid
                            }
                    elif cur_canon_idx == -1 and cur_title:
                        dom_num = org.extract_main_number(cur_title)
                        exp_num = canon_target.get('chap_num') if canon_target else None
                        if exp_num is None and canon_target:
                            exp_num = org.extract_main_number(canon_target.get('title', ''))
                        if exp_num is None:
                            exp_num = current_chap
                        force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
                        if force_seq:
                            # Đang bật Ép số chương tuần tự: Tiêu đề DOM (vd: Chương 45) không nhất thiết phải bằng current_chap (vd: 240)
                            # vì tác giả chia nhiều quyển đánh số lại. Miễn là CID mới chưa từng cào và có nội dung -> Hợp lệ!
                            pass
                        else:
                            if dom_num is not None and exp_num is not None:
                                if dom_num < exp_num:
                                    return {
                                        "ready": False,
                                        "status": "stale",
                                        "reason": f"Tiêu đề trang là Chương {dom_num} ('{cur_title}'), chưa chuyển sang Chương {exp_num}!",
                                        "title": cur_title
                                    }
                                elif abs(dom_num - exp_num) >= 2:
                                    return {
                                        "ready": False,
                                        "status": "wrong_chapter",
                                        "reason": f"Tiêu đề trang là Chương {dom_num} ('{cur_title}'), không khớp Chương {current_chap} (số {exp_num})!",
                                        "title": cur_title,
                                        "expected_chap": current_chap,
                                        "actual_chap": dom_num
                                    }
                else:
                    dom_num = org.extract_main_number(cur_title)
                    force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
                    if not force_seq and dom_num is not None and current_chap > 0:
                        is_part_reset = (dom_num <= 3 and current_chap > 10)
                        if not is_part_reset:
                            if dom_num < current_chap:
                                return {
                                    "ready": False,
                                    "status": "stale",
                                    "reason": f"Tiêu đề trang là Chương {dom_num} ('{cur_title}'), chưa chuyển sang Chương {current_chap}!",
                                    "title": cur_title
                                }
                            elif abs(dom_num - current_chap) >= 2:
                                return {
                                    "ready": False,
                                    "status": "wrong_chapter",
                                    "reason": f"Tiêu đề trang là Chương {dom_num} ('{cur_title}'), lệch so với tiến trình cào Chương {current_chap}!",
                                    "title": cur_title,
                                    "expected_chap": current_chap,
                                    "actual_chap": dom_num
                                }

            return res
        except Exception as e:
            alert_text, is_fail = self.check_and_dismiss_stv_alert(driver)
            if alert_text:
                canon_title = ""
                canon_list = getattr(self, 'stv_canonical_chapters', None)
                eff_idx_err = expected_canon_idx if expected_canon_idx is not None else getattr(self, 'canon_cursor_idx', -1)
                if canon_list and eff_idx_err is not None and 0 <= eff_idx_err < len(canon_list):
                    canon_title = (canon_list[eff_idx_err].get('title') or '').strip()
                elif canon_list and current_chap and 1 <= current_chap <= len(canon_list):
                    canon_title = (canon_list[current_chap - 1].get('title') or '').strip()
                return {"ready": False, "status": "stv_load_failed", "reason": f"Web báo: {alert_text}", "alert_text": alert_text, "title": canon_title}
            return {"ready": False, "status": "error", "reason": f"Lỗi JS: {e}"}

    def is_stv_chapter_ready(self, driver, current_chap=None, expected_canon_idx=None):
        """Kiểm tra nội dung chương STV đã thực sự hiển thị đầy đủ và không bị Stale DOM (lặp chương cũ)."""
        try:
            st = self.get_stv_chapter_status(driver, current_chap=current_chap, expected_canon_idx=expected_canon_idx)
            return bool(st.get("ready", False))
        except Exception:
            return False

    def trigger_stv_rescan(self, driver):
        """
        Kích hoạt cơ chế Rescan / Xóa cache nạp lại chương trên Sangtacviet:
        1. Tìm và click tất cả element có chữ 'rescan' hoặc 'thử rescan' hoặc onclick/href/title chứa 'rescan'.
        2. Gọi trực tiếp các lệnh AJAX nạp lại của STV (clearchaptercache, rescan, readchapter).
        3. Gọi window.rescan() nếu có.
        """
        try:
            rescan_script = r"""
                let rescanTriggered = false;
                // 1. Thử click trực tiếp vào nút hoặc link 'rescan' trên giao diện
                let candidates = Array.from(document.querySelectorAll('a, button, span, i, b, div, p'));
                for (let el of candidates) {
                    let txt = (el.innerText || '').toLowerCase().trim();
                    let oc = (el.getAttribute('onclick') || '').toLowerCase();
                    let href = (el.getAttribute('href') || '').toLowerCase();
                    let title = (el.getAttribute('title') || '').toLowerCase();
                    if (txt === 'rescan' || txt === 'thử rescan' || oc.includes('rescan') || title.includes('rescan') || href.includes('rescan')) {
                        try {
                            el.click();
                            rescanTriggered = true;
                            break;
                        } catch(e) {}
                    }
                }
                // 2. Thử gọi trực tiếp các hàm AJAX nội bộ của STV
                try {
                    let host = window.bookhost || '';
                    let bid = window.bookid || '';
                    let cid = window.currentid || '';
                    if (!cid) {
                        let m = window.location.pathname.match(/\\/(\\d+)\\/?$/);
                        if (m) cid = m[1];
                    }
                    if (!host || !bid) {
                        let parts = window.location.pathname.split('/').filter(Boolean);
                        if (parts.length >= 4) {
                            host = parts[1];
                            bid = parts[3];
                        }
                    }
                    if (window.ajax && host && bid && cid) {
                        window.ajax("ajax=clearchaptercache&host=" + host + "&bookid=" + bid + "&c=" + cid);
                        window.ajax("ajax=rescan&host=" + host + "&bookid=" + bid + "&c=" + cid);
                        window.ajax("ajax=readchapter&host=" + host + "&bookid=" + bid + "&c=" + cid);
                        rescanTriggered = true;
                    }
                } catch(e) {}
                // 3. Gọi hàm window.rescan() nếu có
                try {
                    if (typeof window.rescan === 'function') {
                        window.rescan();
                        rescanTriggered = true;
                    }
                } catch(e) {}
                return rescanTriggered;
            """
            return bool(driver.execute_script(rescan_script))
        except Exception:
            return False

    def reopen_chapter_from_menu(self, driver, current_chap, canon_target=None):
        """
        Quay về Menu Mục Lục (TOC) để tìm và click mở lại chương bị lỗi tải:
        1. Tìm URL Menu Mục Lục (stv_menu_url, target_source_identity, hoặc nút #navcenterbot).
        2. Tải trang Menu.
        3. Dùng navigate_stv_chapter_from_menu để tìm link Chương current_chap và click mở lại.
        Trả về tuple: (success: bool, new_url: str)
        """
        toc_url = getattr(self, "stv_menu_url", None)
        if not toc_url:
            ident = getattr(self, "target_source_identity", {}) or {}
            toc_url = ident.get('menu_url')
        if not toc_url:
            try:
                from selenium.webdriver.common.by import By
                center_btn = driver.find_element(By.ID, "navcenterbot")
                toc_url = center_btn.get_attribute("href")
            except Exception:
                pass

        if not toc_url:
            self.log(f"   ⚠️ Không xác định được URL Menu Mục Lục để quay về.")
            return False, driver.current_url

    def prompt_user_on_chapter_failed(self, current_chap, fail_msg, url=""):
        """
        Xử lý khi một chương bị lỗi tải từ máy chủ STV:
        Hỗ trợ cả chế độ Treo Máy (Unattended / Auto-Pilot) lẫn Hộp thoại tương tác có Đếm Ngược (Countdown Timer).
        - Thử Lại (Rescan & F5): Tiếp tục thử cào lại chương này
        - Về Menu Chọn Lại: Mở lại từ TOC (Mục lục)
        - Hoãn vào Hàng Đợi (Cào tiếp): Tạm hoãn chương, tiếp tục cào và quét lại ở Pass 2 cuối ca
        - Dán & Lưu: Mở hộp thoại dán chữ nếu người dùng copy được từ nguồn khác
        - Bỏ Qua (Cào tiếp): Người dùng chủ động bỏ qua chương này
        - Tạm Dừng: Giữ nguyên tạm dừng để người dùng tự xử lý trên web
        """
        is_hosted = (os.environ.get("AUDIOYT_HOSTED") == "1")
        is_unattended = getattr(self, "unattended_mode", False)
        if hasattr(self, "unattended_mode_var") and self.unattended_mode_var:
            try:
                is_unattended = bool(self.unattended_mode_var.get())
            except Exception:
                pass

        # Khi chạy nhúng Launcher (AUDIOYT_HOSTED) hoặc Treo Máy / Batch / Tự động:
        # Tuyệt đối không bật modal dialog (dlg.exec()) để chống triệt để crash Qt6Core 0xc0000409 / 0xc0000005.
        # Tự động tạm hoãn chương vào Hàng Đợi Thử Lại (Pass 2) để tiếp tục cào không ngắt quãng!
        if is_hosted or getattr(self, "is_headless_unattended", False) or is_unattended or getattr(self, "is_running_batch", False):
            mode_tag = "MÔI TRƯỜNG LAUNCHER" if is_hosted else "CHẾ ĐỘ TREO MÁY"
            self.log(f"   ⏳ [{mode_tag}]: Tự động tạm hoãn Chương {current_chap} vào Hàng Đợi Thử Lại (Pass 2) để tiếp tục cào an toàn...")
            return {"action": "defer", "content": ""}

        res = {"action": "defer", "content": ""}
        ev = threading.Event()

        def _ask_dialog():
            try:
                from PyQt6.QtWidgets import (
                    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                    QTextEdit, QPushButton, QMessageBox
                )
                from PyQt6.QtCore import Qt, QTimer
                
                dlg = QDialog(self)
                dlg.setWindowTitle(f"⚠️ Cảnh Báo Lỗi Tải - Chương {current_chap}")
                dlg.resize(700, 460)
                dlg.setStyleSheet("""
                    QDialog { background-color: #2b2b2b; color: #ffffff; }
                    QLabel { color: #e0e0e0; }
                    QPushButton { border-radius: 4px; padding: 8px 12px; font-weight: bold; }
                """)

                layout = QVBoxLayout(dlg)
                layout.setSpacing(10)
                layout.setContentsMargins(15, 15, 15, 15)
                
                header_lbl = QLabel(f"🛑 CHƯƠNG {current_chap} CHƯA TẢI ĐƯỢC TỪ MÁY CHỦ SANGTACVIET")
                header_lbl.setStyleSheet("color: #FF5252; font-size: 14px; font-weight: bold;")
                layout.addWidget(header_lbl)

                info_txt = (
                    f"<b>Chi tiết:</b> {fail_msg}<br>"
                    f"<b>URL:</b> <a href='{url}' style='color: #40C4FF;'>{url}</a><br><br>"
                    f"<i>Tool đang bảo vệ nội dung bộ truyện. Bạn có thể chọn thử lại, mở từ Menu, dán tay, hoặc hoãn lại.<br>"
                    f"<b>Lưu ý:</b> Nếu bạn đang treo máy, sau 30 giây tool sẽ tự động hoãn chương này và cào tiếp các chương sau!</i>"
                )
                info_lbl = QLabel(info_txt)
                info_lbl.setOpenExternalLinks(True)
                info_lbl.setWordWrap(True)
                layout.addWidget(info_lbl)

                # NHÃN ĐẾM NGƯỢC TỰ ĐỘNG CHO TOOL TREO
                remaining_countdown = [30]
                countdown_lbl = QLabel(f"⏱️ Tự động tạm hoãn vào Hàng Đợi sau: {remaining_countdown[0]} giây...")
                countdown_lbl.setStyleSheet("color: #FFB300; font-weight: bold; font-size: 13px;")
                layout.addWidget(countdown_lbl)

                paste_lbl = QLabel("<b>Hoặc dán nội dung chữ thủ công (nếu lấy từ nguồn khác):</b>")
                layout.addWidget(paste_lbl)

                text_area = QTextEdit()
                text_area.setPlaceholderText(f"Dán nội dung văn bản Chương {current_chap} vào đây nếu muốn lưu ngay...")
                text_area.setStyleSheet("background-color: #1e1e1e; color: #dcdcdc; border: 1px solid #555555; padding: 6px; font-size: 12px;")
                layout.addWidget(text_area)

                btn_layout = QHBoxLayout()
                btn_layout.setSpacing(8)

                timer = QTimer(dlg)

                def _set_res(action):
                    try:
                        timer.stop()
                    except: pass
                    if action == "save":
                        p_txt = text_area.toPlainText().strip()
                        if p_txt:
                            res["action"] = action
                            res["content"] = p_txt
                            dlg.accept()
                            ev.set()
                        else:
                            QMessageBox.warning(dlg, "Trống", "Vui lòng dán nội dung chữ vào ô trước khi bấm Lưu!")
                    else:
                        res["action"] = action
                        dlg.reject()
                        ev.set()

                def _on_tick():
                    remaining_countdown[0] -= 1
                    if remaining_countdown[0] <= 0:
                        countdown_lbl.setText("⏱️ Hết thời gian chờ! Tự động tạm hoãn chương và cào tiếp...")
                        self.log(f"   ⏱️ [HẾT GIỜ CHỜ]: Tự động tạm hoãn Chương {current_chap} vào Hàng Đợi Thử Lại (Pass 2)...")
                        _set_res("defer")
                    else:
                        countdown_lbl.setText(f"⏱️ Tự động tạm hoãn vào Hàng Đợi sau: {remaining_countdown[0]} giây...")

                timer.timeout.connect(_on_tick)
                timer.start(1000)

                # Dừng đếm ngược nếu người dùng bắt đầu gõ vào text_area
                text_area.textChanged.connect(lambda: (
                    timer.stop() if timer.isActive() else None,
                    countdown_lbl.setText("⏸️ Đã tạm dừng đếm ngược (đang nhập nội dung thủ công)...")
                ))

                btn_defer = QPushButton("⏳ Hoãn & Cào Tiếp")
                btn_defer.setStyleSheet("background-color: #0288D1; color: white;")
                btn_defer.setToolTip("Tạm hoãn chương này vào Hàng Đợi, tiếp tục cào các chương sau và tự động quét lại ở Pass 2 cuối ca")
                btn_defer.clicked.connect(lambda: _set_res("defer"))
                btn_layout.addWidget(btn_defer)

                btn_retry = QPushButton("🔄 Thử Lại (F5)")
                btn_retry.setStyleSheet("background-color: #2E7D32; color: white;")
                btn_retry.clicked.connect(lambda: _set_res("retry"))
                btn_layout.addWidget(btn_retry)

                btn_menu = QPushButton("📑 Về Menu Chọn Lại")
                btn_menu.setStyleSheet("background-color: #E65100; color: white;")
                btn_menu.clicked.connect(lambda: _set_res("menu"))
                btn_layout.addWidget(btn_menu)

                btn_save = QPushButton("💾 Dán && Lưu Tiếp")
                btn_save.setStyleSheet("background-color: #00838F; color: white;")
                btn_save.clicked.connect(lambda: _set_res("save"))
                btn_layout.addWidget(btn_save)

                btn_skip = QPushButton("⏩ Bỏ Qua")
                btn_skip.setStyleSheet("background-color: #D32F2F; color: white;")
                btn_skip.clicked.connect(lambda: _set_res("skip"))
                btn_layout.addWidget(btn_skip)

                btn_pause = QPushButton("⏸️ Tạm Dừng")
                btn_pause.setStyleSheet("background-color: #616161; color: white;")
                btn_pause.clicked.connect(lambda: _set_res("pause"))
                btn_layout.addWidget(btn_pause)

                layout.addLayout(btn_layout)
                dlg.exec()
            except Exception as e:
                res["action"] = "defer"
            finally:
                ev.set()

        self.log(f"   ⏳ [CHỜ PHẢN HỒI]: Mở hộp thoại xử lý Chương {current_chap} (tự động hoãn sau 30 giây nếu treo máy)...")
        self.safe_emit_run_on_main(_ask_dialog)
        ev.wait()
        return res

    def validate_and_filter_canonical_chapters(self, chapters, target_host=None, target_bookid=None):
        """
        LỚP BỌC BẢO VỆ NGUỒN CHỈ ĐỊNH:
        Lọc sạch 100% mục lục chương, loại bỏ hoàn toàn các nút chuyển nguồn.
        """
        if not chapters or not isinstance(chapters, list):
            return []
        
        identity = getattr(self, 'target_source_identity', {}) or {}
        t_host = (target_host or identity.get('host') or '').lower().strip()
        t_bookid = str(target_bookid or identity.get('bookid') or '').strip()
        
        clean_list = []
        source_tag_rgx = re.compile(r'^[a-zA-Z0-9_\-]{2,15}\s*\(\s*\d+\s*\)$', re.IGNORECASE)
        
        for item in chapters:
            if not isinstance(item, dict):
                continue
            title = str(item.get('title', '') or '').strip()
            url = str(item.get('url', '') or '').strip()
            cid = str(item.get('cid', '') or '').strip()
            
            if source_tag_rgx.match(title):
                continue
                
            if url:
                try:
                    parsed = urllib.parse.urlparse(url)
                    parts = [p for p in parsed.path.strip('/').split('/') if p]
                    if len(parts) >= 3 and parts[0] in ['truyen', 'ttruyen']:
                        item_host = parts[1].lower()
                        item_bid = parts[3] if len(parts) >= 4 else ''
                        if len(parts) <= 4 and not cid:
                            continue
                        if t_host and item_host and item_host != t_host:
                            continue
                        if t_bookid and item_bid and item_bid != t_bookid:
                            continue
                except Exception:
                    pass
            
            clean_list.append(item)
            
        return clean_list

    def ensure_driver_on_target_source(self, driver):
        """
        Đảm bảo trình duyệt đang ở đúng nguồn truyện người dùng chỉ định.
        Nếu bị chuyển hướng sang nguồn khác, tự động điều hướng lại!
        """
        identity = getattr(self, 'target_source_identity', None)
        if not identity or not identity.get('host') or not identity.get('bookid'):
            return True
        
        target_host = identity['host'].lower()
        target_bookid = str(identity['bookid'])
        target_menu = identity.get('menu_url')
        
        cur_url = driver.current_url or ""
        cur_id = extract_stv_novel_identity(cur_url)
        
        if cur_id.get('host') and cur_id.get('bookid'):
            if cur_id['host'].lower() != target_host or cur_id['bookid'] != target_bookid:
                self.log(f"⚠️ Phát hiện trình duyệt bị chuyển nhầm sang nguồn khác ({cur_url})! "
                         f"Đang tự động điều hướng lại về đúng nguồn chỉ định: [{target_host}] - {target_menu}")
                driver.get(target_menu)
                self.wait_for_page(3.0)
                return False
        return True

    def wait_and_ensure_stv_chapterlist(self, driver, max_wait=20, max_f5=3, host='', bookid=''):
        """Đợi danh sách chương trong chaptercontainerinner nạp xong hoàn toàn."""
        if getattr(self, 'stv_canonical_chapters', None) and len(self.stv_canonical_chapters) > 0:
            try:
                has_any = driver.execute_script(r"""
                    let anyLinks = document.querySelectorAll('#chaptercontainerinner a, #chapterlist a, .chapterlist a, a.listchapitem');
                    let isReader = !!(document.getElementById('bookchapnameholder') || document.getElementById('chaptercontent') || document.getElementById('contentbox'));
                    return (anyLinks && anyLinks.length > 0) || isReader;
                """)
                if has_any:
                    return True
            except Exception:
                pass

        for f5_attempt in range(max_f5):
            logged_waiting = False
            start_t = time.time()
            while time.time() - start_t < max_wait:
                if getattr(self, 'is_stopped', False):
                    return False
                try:
                    alert_text, _ = self.check_and_dismiss_stv_alert(driver)
                    if alert_text and ("không tồn tại" in alert_text.lower() or "hỏng" in alert_text.lower() or "thất bại" in alert_text.lower() or "bị chặn" in alert_text.lower()):
                        self.log(f"⚠️ Web hiện thông báo: '{alert_text}' -> Tự động F5 tải lại trang...")
                        break

                    target_h = (host or (getattr(self, 'target_source_identity', {}) or {}).get('host', '')).lower()
                    target_b = str(bookid or (getattr(self, 'target_source_identity', {}) or {}).get('bookid', ''))
                    st_info = driver.execute_script(r'''
                        let targetHost = (arguments[0] || '').toLowerCase();
                        let targetBookid = String(arguments[1] || '');

                        let isReader = !!(document.getElementById('bookchapnameholder') || document.getElementById('chaptercontent') || document.getElementById('contentbox'));
                        if (isReader) {
                            return { status: 'ready', count: 1, text: 'reader' };
                        }

                        let inner = document.getElementById('chaptercontainerinner');
                        let rawLinks = inner ? Array.from(inner.querySelectorAll('a.listchapitem, a')) : [];
                        if (rawLinks.length === 0) {
                            rawLinks = Array.from(document.querySelectorAll('a.listchapitem'));
                        }

                        let validLinks = rawLinks.filter(a => {
                            if (!a) return false;
                            if (a.classList && (a.classList.contains('rd-tag') || a.classList.contains('tag-source') || a.classList.contains('nav-link') || a.classList.contains('btn'))) return false;
                            let p = a.closest('.flex, .blk-top, .blk-bot');
                            if (p) {
                                let pt = p.innerText || '';
                                if (pt.includes('Nguồn:') || pt.includes('Source:') || pt.includes('Mở rộng') || pt.includes('Cập nhật')) return false;
                            }
                            let txt = (a.innerText || a.textContent || '').trim();
                            if (/^[a-zA-Z0-9_\-]{2,15}\s*\(\s*\d+\s*\)$/i.test(txt)) return false;
                            let href = (a.getAttribute('href') || '').trim();
                            if (href && href !== '#' && href !== 'about:blank' && !href.startsWith('javascript:')) {
                                let parts = href.split('?')[0].split('#')[0].split('/').filter(x => x);
                                if (parts.length >= 3 && (parts[0] === 'truyen' || parts[0] === 'ttruyen')) {
                                    let h = parts[1].toLowerCase();
                                    let bid = parts.length >= 4 ? parts[3] : '';
                                    if (parts.length <= 4 && !a.getAttribute('id')) return false;
                                    if (targetHost && h && h !== targetHost) return false;
                                    if (targetBookid && bid && bid !== targetBookid) return false;
                                }
                            }
                            return true;
                        });

                        let totalLinks = validLinks.length;
                        if (totalLinks > 0) {
                            return { status: 'ready', count: totalLinks, text: '' };
                        }

                        let cEl = document.getElementById('chaptercontainerinner') || document.getElementById('chapterlist');
                        if (!cEl) {
                            return { status: 'loading', count: 0, text: '' };
                        }
                        let txt = (cEl.innerText || cEl.textContent || '').trim();
                        let html = cEl.innerHTML || '';

                        if (txt.includes('Tải danh sách chương thất bại') || 
                            txt.includes('nguồn đã hỏng') || 
                            txt.includes('Không có nội dung') || 
                            txt.includes('bị xóa') || 
                            txt.includes('bị chặn')) {
                            return { status: 'failed', count: 0, text: txt };
                        }

                        if (html.includes('spinner-border') || txt.includes('Đang tải danh sách chương') || html.includes('fa-spin')) {
                            return { status: 'loading', count: 0, text: txt };
                        }

                        return { status: 'loading', count: 0, text: txt };
                    ''', target_h, target_b)

                    st = st_info.get('status')
                    count = st_info.get('count', 0)
                    msg_txt = st_info.get('text', '')

                    if st == 'ready' and count > 0:
                        try:
                            driver.execute_script('''
                                let expandBtn = document.getElementById('clicktoexp') || 
                                                Array.from(document.querySelectorAll('div, a, span')).find(el => el.innerText && el.innerText.includes('Mở rộng'));
                                if (expandBtn && expandBtn.offsetParent !== null) {
                                    expandBtn.click();
                                }
                            ''')
                            time.sleep(0.6)
                        except Exception:
                            pass
                        return True

                    elif st == 'failed':
                        self.log(f"⚠️ Trạng thái mục lục: '{msg_txt}' -> Tự động F5 nạp lại ({f5_attempt + 1}/{max_f5})...")
                        break
                    else:
                        if not logged_waiting:
                            self.log("⏳ Máy chủ đang tải danh sách chương (spinner-border)... Đang đợi web tải xong rồi mới thao tác...")
                            logged_waiting = True
                        if time.time() - start_t > 2.0:
                            try:
                                driver.execute_script("""
                                    window.scrollTo(0, 400);
                                    let tab = document.querySelector('a[href*="chapter"], a[data-target*="chapter"], #nav-chapter-tab, a.tab-chapter');
                                    if (tab && !tab.classList.contains('active')) tab.click();
                                """)
                            except Exception:
                                pass
                        time.sleep(0.6)

                except Exception:
                    time.sleep(0.6)

            if getattr(self, 'stv_canonical_chapters', None) and len(self.stv_canonical_chapters) > 0:
                self.log("💡 Đã có sẵn mục lục chuẩn trong bộ nhớ -> Bỏ qua F5 nạp lại trang!")
                return True

            if f5_attempt < max_f5 - 1:
                self.log(f"🔄 Đang F5 nạp lại danh sách chương... (Lần {f5_attempt + 1}/{max_f5})")
                try:
                    driver.refresh()
                    self.wait_for_page(2.5)
                    driver.execute_script("window.scrollTo(0, 300);")
                    time.sleep(1.0)
                except Exception:
                    time.sleep(2.0)

        has_any = driver.execute_script("return document.querySelectorAll('#chaptercontainerinner a, #chapterlist a, .chapterlist a, a.listchapitem').length > 0;")
        return bool(has_any)

    def get_stv_canonical_chapters(self, driver, host, bookid, subid='1', force_rescan=False):
        """
        Lấy danh sách chương chuẩn (Canonical TOC) từ API nội bộ sajax hoặc DOM của STV.
        ƯU TIÊN TUYỆT ĐỐI API SAJAX=GETCHAPTERLIST để chống sót 100% chương (Tiết tử, Ngoại truyện, v.v.).
        """
        if not force_rescan and getattr(self, 'stv_canonical_chapters', None) and len(self.stv_canonical_chapters) > 0:
            cleaned = self.validate_and_filter_canonical_chapters(self.stv_canonical_chapters, host, bookid)
            if cleaned and len(cleaned) > 0:
                self.stv_canonical_chapters = cleaned
                return self.stv_canonical_chapters

        try:
            expected_total = self.get_stv_source_chapter_count(driver)
            if expected_total <= 0:
                expected_total = getattr(self, 'total_chapters', 0) or 0
            if expected_total <= 0:
                try:
                    cur_t = driver.title or ""
                    m_tc = re.search(r'[-–—]\s*(\d+)\s*chương', cur_t, re.IGNORECASE)
                    if m_tc:
                        expected_total = int(m_tc.group(1))
                except Exception:
                    pass

            # =========================================================================
            # BƯỚC 1: ƯU TIÊN SỐ 1 - TRÍCH XUẤT TRỰC TIẾP TỪ API NỘI BỘ STV (CHỐNG SÓT 100%)
            # =========================================================================
            api_res = None
            try:
                driver.set_script_timeout(50)
            except Exception:
                pass

            for attempt in range(2):
                try:
                    api_js = r"""
                        let host = (arguments[0] || '').toLowerCase();
                        let bookid = String(arguments[1] || '');
                        let defSubid = arguments[2] || '1';
                        let done = arguments[arguments.length - 1];
                        
                        let timer = setTimeout(() => { done(null); }, 40000);
                        try {
                            let xhr = new XMLHttpRequest();
                            xhr.open('GET', '/index.php?ngmar=chapterlist&h=' + host + '&bookid=' + bookid + '&sajax=getchapterlist', true);
                            xhr.timeout = 35000;
                            xhr.onload = function() {
                                clearTimeout(timer);
                                try {
                                    let data = JSON.parse(xhr.responseText);
                                    if (data && data.enckey) {
                                        try { eval(atob(data.enckey)); } catch(e_enc) {}
                                    }
                                    if (data && data.data) {
                                        let unlockedMap = (data.unlocked && typeof data.unlocked === 'object') ? data.unlocked : {};
                                        let items = data.data.split('-//-');
                                        let list = [];
                                        for (let i = 0; i < items.length; i++) {
                                            let p = items[i].split('-/-');
                                            let sid = defSubid;
                                            let cid = '';
                                            let title = '';
                                            let vipFlag = '';
                                            if (p.length >= 3) {
                                                sid = p[0] || defSubid;
                                                cid = (p[1] || '').trim();
                                                title = (p[2] || '').trim();
                                                if (p.length >= 4 && p[3] != null) {
                                                    vipFlag = String(p[3]).trim().toLowerCase();
                                                }
                                            } else if (p.length === 2) {
                                                cid = (p[0] || '').trim();
                                                title = (p[1] || '').trim();
                                            } else if (p.length === 1) {
                                                title = (p[0] || '').trim();
                                            }
                                            
                                            if (!cid || cid === '0') {
                                                if (host === 'dich') cid = String(i + 1);
                                            }
                                            let hasLockIcon = (title.indexOf('icon-lock') !== -1);
                                            // Chuẩn hóa tiêu đề: loại bỏ icon khóa, tab, xuống dòng, thẻ br rác
                                            title = title.replace(/<i[^>]*icon-lock[^>]*>\s*<\/i>/gi, '').replace(/([\t\n\r]+|<br>|&nbsp;)/g, ' ').trim();
                                            let isUnlocked = (cid && Object.prototype.hasOwnProperty.call(unlockedMap, cid)) || vipFlag === 'unvip';
                                            let isVip = Boolean((vipFlag && !isUnlocked) || hasLockIcon);
                                            let chapUrl = (cid && bookid) ? ('/truyen/' + host + '/' + sid + '/' + bookid + '/' + cid + '/') : '';
                                            if (chapUrl && !chapUrl.startsWith('http')) {
                                                chapUrl = window.location.origin + chapUrl;
                                            }
                                            list.push({
                                                index: i + 1,
                                                cid: String(cid || ''),
                                                subid: String(sid),
                                                url: chapUrl,
                                                title: title,
                                                is_vip: isVip,
                                                is_locked: hasLockIcon
                                            });
                                        }
                                        // ĐẶC THÙ NGUỒN UUKANSHU: Server STV lưu danh sách đảo ngược từ mới nhất về cũ nhất, cần đảo lại đúng thứ tự đọc
                                        if (host === 'uukanshu' && list.length > 1) {
                                            list.reverse();
                                            for (let idx = 0; idx < list.length; idx++) {
                                                list[idx].index = idx + 1;
                                            }
                                        }
                                        done(list.length > 0 ? list : null);
                                        return;
                                    }
                                } catch(e) {}
                                done(null);
                            };
                            xhr.onerror = function() { clearTimeout(timer); done(null); };
                            xhr.ontimeout = function() { clearTimeout(timer); done(null); };
                            xhr.send();
                        } catch(e) {
                            clearTimeout(timer);
                            done(null);
                        }
                    """
                    api_res = driver.execute_async_script(api_js, host, bookid, subid)
                    if api_res and isinstance(api_res, list) and len(api_res) > 0:
                        break
                except Exception:
                    if attempt == 0:
                        time.sleep(1.2)

            dom_res = None
            if not api_res or len(api_res) == 0:
                # =========================================================================
                # BƯỚC 2: FALLBACK QUÉT DOM NẾU API THẤT BẠI HOẶC BỊ CHẶN XHR
                # =========================================================================
                has_dom_links = False
                try:
                    has_dom_links = driver.execute_script("return document.querySelectorAll('#chaptercontainerinner a, #chapterlist a, .chapterlist a, a.listchapitem').length > 0;")
                except Exception:
                    pass
                if not has_dom_links:
                    self.wait_and_ensure_stv_chapterlist(driver, max_wait=10, max_f5=1)

                dom_js = r"""
                    let host = (arguments[0] || '').toLowerCase();
                    let bookid = String(arguments[1] || '');
                    let defSubid = arguments[2] || '1';
                    
                    let inner = document.getElementById('chaptercontainerinner') || document.getElementById('chaptercontainer');
                    let rawLinks = inner ? Array.from(inner.querySelectorAll('a.listchapitem, a')) : [];
                    if (rawLinks.length === 0) {
                        rawLinks = Array.from(document.querySelectorAll('a.listchapitem'));
                    }
                    if (rawLinks.length === 0) {
                        rawLinks = Array.from(document.querySelectorAll('#chapterlist a, .chapterlist a, a.chapitem'));
                    }

                    let domItems = rawLinks.filter(a => {
                        if (!a) return false;
                        if (a.classList && (a.classList.contains('rd-tag') || a.classList.contains('tag-source') || a.classList.contains('nav-link') || a.classList.contains('btn'))) return false;
                        let p = a.closest('.flex, .blk-top, .blk-bot');
                        if (p) {
                            let pt = p.innerText || '';
                            if (pt.includes('Nguồn:') || pt.includes('Source:') || pt.includes('Mở rộng') || pt.includes('Cập nhật')) return false;
                        }
                        let txt = (a.innerText || a.textContent || '').trim();
                        if (/^[a-zA-Z0-9_\-]{2,15}\s*\(\s*\d+\s*\)$/i.test(txt)) return false;
                        let href = (a.getAttribute('href') || '').trim();
                        if (href && href !== '#' && href !== 'about:blank' && !href.startsWith('javascript:')) {
                            let parts = href.split('?')[0].split('#')[0].split('/').filter(x => x);
                            if (parts.length >= 3 && (parts[0] === 'truyen' || parts[0] === 'ttruyen')) {
                                let itemHost = parts[1].toLowerCase();
                                let itemBid = parts.length >= 4 ? parts[3] : '';
                                if (parts.length <= 4 && !a.getAttribute('id')) return false;
                                if (host && itemHost && itemHost !== host) return false;
                                if (bookid && itemBid && itemBid !== bookid) return false;
                            }
                        }
                        return true;
                    });
                    if (domItems.length > 0) {
                        let capturedUrl = '';
                        let origShow = window.ui ? window.ui.showMenu : null;
                        let origCopy = window.ui ? window.ui.copy : null;
                        if (window.ui) {
                            window.ui.showMenu = function(mn) {
                                if (mn && mn.item) {
                                    let cp = mn.item.find(it => it.text && it.text.includes('Sao chép'));
                                    if (cp && typeof cp.onclick === 'function') {
                                        try { cp.onclick(); } catch(e) {}
                                    }
                                }
                            };
                            window.ui.copy = function(v) {
                                if (typeof v === 'string' && v.includes('/truyen/')) capturedUrl = v;
                            };
                        }

                        let res = domItems.map((a, i) => {
                            capturedUrl = '';
                            let cid = a.getAttribute('id') || a.id || '';
                            let href = a.getAttribute('href') || '';
                            let realUrl = '';
                            
                            try {
                                a.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, view: window }));
                                if (capturedUrl) realUrl = capturedUrl;
                            } catch(e) {}

                            if (!realUrl && a.parentElement) {
                                let p = a.parentElement;
                                let propNames = Object.getOwnPropertyNames(p).concat(Object.keys(p));
                                for (let k of propNames) {
                                    try {
                                        let v = p[k];
                                        if (typeof v === 'string' && v.includes('/truyen/')) {
                                            realUrl = v;
                                            break;
                                        }
                                    } catch(e) {}
                                }
                            }
                            
                            if (!realUrl && href && href.startsWith('/truyen/') && !href.includes('about:blank') && !href.endsWith('//') && !href.endsWith('/0/')) {
                                realUrl = href;
                            }
                            
                            if (realUrl) {
                                let parts = realUrl.split('/').filter(x => x);
                                if (parts.length >= 4 && !cid) {
                                    cid = parts[parts.length - 1];
                                }
                            }
                            
                            if (!realUrl && cid && cid !== '0' && cid !== '1') {
                                realUrl = '/truyen/' + host + '/' + defSubid + '/' + bookid + '/' + cid + '/';
                            }
                            
                            if (host === 'dich') {
                                cid = String(i + 1);
                                realUrl = '/truyen/' + host + '/' + defSubid + '/' + bookid + '/' + cid + '/';
                            }
                            
                            if (realUrl && !realUrl.startsWith('http')) {
                                realUrl = window.location.origin + realUrl;
                            }
                            
                            let isVipDom = Boolean(a.classList && (a.classList.contains('vip') || a.classList.contains('d-none')));
                            let isLockedDom = Boolean(a.classList && a.classList.contains('d-none')) || Boolean(a.querySelector && a.querySelector('.icon-lock'));
                            return {
                                index: i + 1,
                                cid: String(cid || ''),
                                subid: String(defSubid),
                                url: realUrl,
                                title: (a.innerText || a.textContent || a.getAttribute('title') || '').trim(),
                                is_vip: isVipDom,
                                is_locked: isLockedDom
                            };
                        });

                        if (window.ui) {
                            if (origShow) window.ui.showMenu = origShow;
                            if (origCopy) window.ui.copy = origCopy;
                        }
                        return res;
                    }
                    return null;
                """
                dom_res = driver.execute_script(dom_js, host, bookid, subid)

            final_list = None
            if api_res and isinstance(api_res, list) and len(api_res) > 0:
                self.log(f"⚡ [Mục Lục Chuẩn - API STV]: Đã trích xuất thành công {len(api_res)} chương trực tiếp từ API nội bộ STV (Chống sót 100% Tiết tử / Ngoại truyện / Chương không số)!")
                final_list = api_res
            elif dom_res and isinstance(dom_res, list) and len(dom_res) > 0:
                self.log(f"⚠️ [Mục Lục Fallback DOM]: Sử dụng mục lục quét từ DOM ({len(dom_res)} chương)!")
                final_list = dom_res

            if final_list and expected_total > 20 and len(final_list) < min(expected_total * 0.7, 50):
                self.log(f"⚠️ Mục lục quét được chỉ có {len(final_list)} chương trong khi truyện có ~{expected_total} chương -> Bỏ qua mục lục thiếu để tránh dừng nhầm!")
                final_list = None

            if final_list and isinstance(final_list, list) and len(final_list) > 0:
                final_list = self.validate_and_filter_canonical_chapters(final_list, host, bookid)
                org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
                for item in final_list:
                    item['chap_num'] = org.extract_main_number(item.get('title', ''))
                    u = item.get('url', '')
                    if u and not u.startswith('http'):
                        item['url'] = urllib.parse.urljoin(driver.current_url, u)

                if len(final_list) > 0:
                    first_num = final_list[0].get('chap_num')
                    first_t = final_list[0].get('title', '')
                    if first_num is None or first_num != 1:
                        if not re.search(r'^[a-zA-Z0-9_\-]{2,15}\s*\(\s*\d+\s*\)$', first_t):
                            has_ch1_later = any(x.get('chap_num') == 1 for x in final_list[1:])
                            if has_ch1_later or first_num is None:
                                final_list[0]['chap_num'] = 0

                return final_list

        except Exception as e:
            self.log(f"⚠️ Lỗi nạp mục lục chuẩn: {e}")
        return None

    def find_canonical_chapter(self, chap_num, prefer_unvisited=True):
        """Tìm kiếm chương trong mục lục chuẩn (Canonical TOC) theo số chương chuẩn xác."""
        canon_list = getattr(self, 'stv_canonical_chapters', None)
        if not canon_list:
            return None
        org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
        force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
        has_ch0 = (canon_list[0].get('chap_num') == 0) and (not force_seq or getattr(self, '_has_ch0_on_disk', False))
        if force_seq:
            idx = chap_num if has_ch0 else (chap_num - 1)
            if 0 <= idx < len(canon_list):
                return canon_list[idx]

        force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
        if force_seq:
            idx = chap_num if has_ch0 else (chap_num - 1)
            if 0 <= idx < len(canon_list):
                return canon_list[idx]

        matching_unvisited = None
        matching_first = None
        visited_set = getattr(self, 'visited_cids', None) or set()
        for item in canon_list:
            num = item.get('chap_num')
            if num is None:
                num = org.extract_main_number(item.get('title', ''))
                item['chap_num'] = num
            if num is not None and num == chap_num:
                if matching_first is None:
                    matching_first = item
                it_cid = str(item.get('cid', '')).strip()
                if not (visited_set and it_cid and it_cid in visited_set):
                    matching_unvisited = item
                    break
        if matching_unvisited:
            return matching_unvisited
        if matching_first:
            return matching_first

        if chap_num == 0 and len(canon_list) > 0:
            first = canon_list[0]
            first_t = str(first.get('title', '') or '').strip()
            if re.search(r'^[a-zA-Z0-9_\-]{2,15}\s*\(\s*\d+\s*\)$', first_t):
                return None
            first_num = first.get('chap_num')
            if first_num is None:
                first_num = org.extract_main_number(first_t)
                first['chap_num'] = first_num
            if first_num != 1:
                first['chap_num'] = 0
                return first

        best_prev_idx = -1
        best_prev_num = -1
        for i, item in enumerate(canon_list):
            num = item.get('chap_num')
            if num is None:
                num = org.extract_main_number(item.get('title', ''))
                item['chap_num'] = num
            if num is not None and num < chap_num:
                if num >= best_prev_num:
                    best_prev_num = num
                    best_prev_idx = i

        if best_prev_idx != -1:
            offset = chap_num - best_prev_num
            target_idx = best_prev_idx + offset
            if 0 <= target_idx < len(canon_list):
                return canon_list[target_idx]
            if chap_num > len(canon_list):
                return None
            elif best_prev_idx + 1 < len(canon_list):
                return canon_list[best_prev_idx + 1]

        idx = chap_num if has_ch0 else (chap_num - 1)
        if 0 <= idx < len(canon_list):
            return canon_list[idx]

        return None

    def get_next_canonical_entry(self, current_cid=None, current_url=None, current_chap=None, current_title=None, visited_cids=None):
        """Tìm chính xác chương kế tiếp trong mục lục chuẩn (Canonical TOC)."""
        canon_list = getattr(self, 'stv_canonical_chapters', None)
        if not canon_list:
            return None

        def find_first_unvisited(start_idx):
            for idx in range(start_idx, len(canon_list)):
                cand = canon_list[idx]
                c_cid = str(cand.get('cid', '')).strip()
                if visited_cids and c_cid and c_cid in visited_cids:
                    continue
                return cand
            return None

        cur_cid_str = str(current_cid).strip() if current_cid else ""
        if cur_cid_str and cur_cid_str not in ['0', '1']:
            for i, item in enumerate(canon_list):
                if str(item.get('cid', '')).strip() == cur_cid_str:
                    return find_first_unvisited(i + 1)

        if current_url:
            norm_u = current_url.split('?')[0].split('#')[0].rstrip('/')
            for i, item in enumerate(canon_list):
                u = (item.get('url') or '').split('?')[0].split('#')[0].rstrip('/')
                if u and u == norm_u:
                    return find_first_unvisited(i + 1)

        force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
        has_ch0 = (canon_list[0].get('chap_num') == 0)
        if force_seq and current_chap is not None:
            cur_idx = current_chap if has_ch0 else (current_chap - 1)
            return find_first_unvisited(cur_idx + 1)

        org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
        if current_title:
            clean_t = org.clean_title_for_display(current_title).lower()
            for i, item in enumerate(canon_list):
                it_t = org.clean_title_for_display(item.get('title', '')).lower()
                if it_t and (it_t == clean_t or it_t in clean_t or clean_t in it_t):
                    return find_first_unvisited(i + 1)

        if current_chap is not None:
            for i, item in enumerate(canon_list):
                num = item.get('chap_num')
                if num is None:
                    num = org.extract_main_number(item.get('title', ''))
                    item['chap_num'] = num
                if num == current_chap:
                    return find_first_unvisited(i + 1)

            cur_idx = current_chap if has_ch0 else (current_chap - 1)
            return find_first_unvisited(cur_idx + 1)

        return None

    def navigate_stv_chapter_from_menu(self, driver, chap_num, canon_target=None):
        """Quy trình chuẩn mở chương từ trang Menu / Mục Lục (TOC)."""
        if not canon_target:
            canon_target = self.find_canonical_chapter(chap_num)

        expected_title = canon_target.get('title', f'Chương {chap_num}') if canon_target else f'Chương {chap_num}'
        expected_cid = str(canon_target.get('cid', '') or '') if canon_target else ''
        canon_url = canon_target.get('url', '') if canon_target else ''
        if canon_url and not canon_url.startswith('http'):
            canon_url = urllib.parse.urljoin(driver.current_url, canon_url)

        has_dom_links = False
        try:
            has_dom_links = driver.execute_script("return document.querySelectorAll('#chaptercontainerinner a, #chapterlist a, .chapterlist a, a.listchapitem').length > 0;")
        except Exception:
            pass
        if not has_dom_links:
            self.wait_and_ensure_stv_chapterlist(driver, max_wait=10, max_f5=1)

        identity = getattr(self, 'target_source_identity', {}) or {}
        target_h = identity.get('host', '').lower()
        target_b = str(identity.get('bookid', ''))
        dom_target_info = driver.execute_script(r'''
            let chapNum = arguments[0];
            let expCid = arguments[1] || '';
            let targetHost = (arguments[2] || '').toLowerCase();
            let targetBookid = String(arguments[3] || '');
            
            let inner = document.getElementById('chaptercontainerinner') || document.getElementById('chaptercontainer');
            let rawLinks = inner ? Array.from(inner.querySelectorAll('a.listchapitem, a')) : [];
            if (rawLinks.length === 0) rawLinks = Array.from(document.querySelectorAll('a.listchapitem'));
            if (rawLinks.length === 0) rawLinks = Array.from(document.querySelectorAll('#chapterlist a, .chapterlist a, a.chapitem'));

            let allLinks = rawLinks.filter(a => {
                if (!a) return false;
                if (a.classList && (a.classList.contains('rd-tag') || a.classList.contains('tag-source') || a.classList.contains('nav-link') || a.classList.contains('btn'))) return false;
                let p = a.closest('.flex, .blk-top, .blk-bot');
                if (p) {
                    let pt = p.innerText || '';
                    if (pt.includes('Nguồn:') || pt.includes('Source:') || pt.includes('Mở rộng') || pt.includes('Cập nhật')) return false;
                }
                let txt = (a.innerText || a.textContent || '').trim();
                if (/^[a-zA-Z0-9_\-]{2,15}\s*\(\s*\d+\s*\)$/i.test(txt)) return false;
                let href = (a.getAttribute('href') || '').trim();
                if (href && href !== '#' && href !== 'about:blank' && !href.startsWith('javascript:')) {
                    let parts = href.split('?')[0].split('#')[0].split('/').filter(x => x);
                    if (parts.length >= 3 && (parts[0] === 'truyen' || parts[0] === 'ttruyen')) {
                        let h = parts[1].toLowerCase();
                        let bid = parts.length >= 4 ? parts[3] : '';
                        if (parts.length <= 4 && !a.getAttribute('id')) return false;
                        if (targetHost && h && h !== targetHost) return false;
                        if (targetBookid && bid && bid !== targetBookid) return false;
                    }
                }
                return true;
            });
            if (allLinks.length === 0) return null;

            function matchChapter(raw, num) {
                if (!raw || !num) return false;
                let clean = raw.replace(/^[\s\[\({<【「『［（〔〖][^\]\)}>】」』］）〕〗]*[\]\)}>】」』］）〕〗]\s*/, '');
                let p1 = new RegExp('(^|\\D)(Chương|Chapter|Thứ|Thu|Hồi|Tiết|Thiết lập lại|Đặt lại)\\s*0*' + num + '($|\\D| chương)', 'i');
                let p2 = new RegExp('^0*' + num + '\\s*[,，~～.:\\-\\–\\—/|｜\\)\\s]');
                let p3 = new RegExp('^[\\[(【「『［（〔〖]\\s*0*' + num + '\\s*[\\])】」』］）〕〗]');
                let p4 = new RegExp('第\\s*0*' + num + '\\s*[章回节]');
                if (p1.test(raw) || p2.test(raw) || p3.test(raw) || p4.test(raw) ||
                    p1.test(clean) || p2.test(clean) || p3.test(clean) || p4.test(clean)) return true;
                return false;
            }

            let target = null;
            let targetIdx = -1;

            if (expCid) {
                targetIdx = allLinks.findIndex(a => (a.getAttribute('id') || a.id || '') === expCid);
                if (targetIdx !== -1) target = allLinks[targetIdx];
            }

            if (!target) {
                targetIdx = allLinks.findIndex(a => {
                    let text = (a.innerText || a.textContent || '').trim();
                    if (matchChapter(text, chapNum)) return true;
                    let title = (a.getAttribute('title') || '').trim();
                    if (matchChapter(title, chapNum)) return true;
                    return false;
                });
                if (targetIdx !== -1) target = allLinks[targetIdx];
            }

            if (!target && chapNum === 0 && allLinks.length > 0) {
                targetIdx = 0;
                target = allLinks[0];
            }

            if (!target && chapNum - 1 >= 0 && chapNum - 1 < allLinks.length) {
                targetIdx = chapNum - 1;
                target = allLinks[targetIdx];
            }

            if (!target) return null;

            return {
                index: targetIdx,
                title: (target.innerText || target.getAttribute('title') || '').trim(),
                cid: target.getAttribute('id') || target.id || '',
                href: target.getAttribute('href') || ''
            };
        ''', chap_num, expected_cid, target_h, target_b)

        pre_url = driver.current_url

        if dom_target_info:
            t_idx = dom_target_info.get('index', -1)
            t_title = dom_target_info.get('title', expected_title)
            self.log(f"   👉 [Thử nhấn trước] Thử click chuột trái vào Chương {chap_num} ({t_title})...")
            try:
                driver.execute_script(r'''
                    let idx = arguments[0];
                    let cLinks = Array.from(document.querySelectorAll('#chaptercontainerinner a, #chapterlist a, .chapterlist a, #chaptercontainer a'));
                    let lLinks = Array.from(document.querySelectorAll('a.listchapitem'));
                    let allLinks = (cLinks.length >= lLinks.length && cLinks.length > 0) ? cLinks : lLinks;
                    if (allLinks.length === 0) {
                        allLinks = Array.from(document.querySelectorAll('a.chapitem, a')).filter(a => {
                            let h = a.getAttribute('href') || '';
                            return h.includes('/truyen/');
                        });
                    }
                    if (idx >= 0 && idx < allLinks.length) {
                        let el = allLinks[idx];
                        el.scrollIntoView({block: 'center', inline: 'nearest'});
                        el.click();
                    }
                ''', t_idx)
                time.sleep(2.0)
            except Exception as e_clk:
                self.log(f"   ⚠️ Lỗi click chuột trái: {e_clk}")

            cur_u = driver.current_url
            is_reader_active = driver.execute_script(r'''
                let pathParts = window.location.pathname.split('/').filter(x => x);
                let isReaderUrl = pathParts.length >= 5 && pathParts[4] !== '0' && pathParts[4] !== '1';
                if (window.currentid && window.currentid !== '0' && window.currentid !== '1') return true;
                return isReaderUrl && !document.getElementById('chapterlist');
            ''')
            if is_reader_active and cur_u != pre_url:
                self.log(f"   ✅ [Nhấn chuột trái thành công] Đã vào trang đọc Chương {chap_num}!")
                return True, cur_u

        self.log(f"   👉 Nhấn chuột trái không chuyển trang (bị chặn click) -> Kích hoạt Chuột Phải (Context Menu)...")
        right_click_res = None
        if dom_target_info:
            t_idx = dom_target_info.get('index', -1)
            try:
                right_click_res = driver.execute_script(r'''
                    let idx = arguments[0];
                    let allLinks = Array.from(document.querySelectorAll('a.listchapitem'));
                    if (allLinks.length === 0) {
                        allLinks = Array.from(document.querySelectorAll('#chaptercontainerinner a, .chapterlist a, #chapterlist a, a.chapitem'));
                    }
                    if (idx < 0 || idx >= allLinks.length) return null;
                    let target = allLinks[idx];
                    
                    let capturedUrl = "";
                    let origShow = window.ui ? window.ui.showMenu : null;
                    let origCopy = window.ui ? window.ui.copy : null;
                    if (window.ui) {
                        window.ui.showMenu = function(mn) {
                            if (mn && mn.item) {
                                let cp = mn.item.find(it => it.text && (it.text.includes("Sao chép") || it.text.includes("Sao chep")));
                                if (cp && typeof cp.onclick === 'function') {
                                    try { cp.onclick(); } catch(e) {}
                                }
                                let mo = mn.item.find(it => it.text && (it.text.includes("Mở chương") || it.text.includes("Mo chuong")));
                                if (mo && mo.url) capturedUrl = mo.url;
                                if (mo && mo.href) capturedUrl = mo.href;
                            }
                        };
                        window.ui.copy = function(v) {
                            if (typeof v === 'string' && v.includes('/truyen/')) capturedUrl = v;
                        };
                    }

                    target.scrollIntoView({block: 'center', inline: 'nearest'});
                    let rect = target.getBoundingClientRect();
                    let clientX = rect.left + rect.width / 2;
                    let clientY = rect.top + rect.height / 2;
                    
                    target.dispatchEvent(new MouseEvent('contextmenu', {
                        bubbles: true,
                        cancelable: true,
                        view: window,
                        clientX: clientX,
                        clientY: clientY,
                        button: 2,
                        buttons: 2
                    }));

                    if (window.ui) {
                        if (origShow) window.ui.showMenu = origShow;
                        if (origCopy) window.ui.copy = origCopy;
                    }

                    if (!capturedUrl) {
                        let menuItems = Array.from(document.querySelectorAll('.contextmenuitem, .menu-item, [class*="menu"] div, [class*="menu"] a, .dropdown-menu a, [id*="menu"] div'));
                        for (let el of menuItems) {
                            let txt = (el.innerText || el.textContent || '').trim();
                            if (txt.includes('Sao chép')) {
                                try { el.click(); } catch(e) {}
                            }
                        }
                    }

                    if (!capturedUrl && target.parentElement) {
                        let p = target.parentElement;
                        let propNames = Object.getOwnPropertyNames(p).concat(Object.keys(p));
                        for (let k of propNames) {
                            try {
                                let val = p[k];
                                if (typeof val === 'string' && val.includes('/truyen/')) {
                                    capturedUrl = val;
                                    break;
                                }
                            } catch(e) {}
                        }
                    }

                    if (!capturedUrl) {
                        let href = target.getAttribute('href') || '';
                        if (href && href.startsWith('/truyen/') && !href.includes('about:blank') && !href.endsWith('//') && !href.endsWith('/0/')) {
                            capturedUrl = href;
                        }
                    }

                    let cid = target.getAttribute('id') || target.id || '';
                    let title = (target.innerText || target.getAttribute('title') || '').trim();

                    let overlay = document.getElementById('ctxoverlay') || document.querySelector('.contextmenu-overlay');
                    if (overlay) overlay.remove();

                    return {
                        url: capturedUrl,
                        cid: cid,
                        title: title
                    };
                ''', t_idx)
            except Exception as e_rc:
                self.log(f"   ⚠️ Lỗi kích hoạt chuột phải: {e_rc}")

        target_url = None
        if right_click_res and right_click_res.get('url'):
            target_url = right_click_res['url'].strip()
            self.log(f"   ✅ [Chuột phải] Bắt được link: {target_url}")
        elif canon_url:
            target_url = canon_url
            self.log(f"   👉 [Mục lục chuẩn] Sử dụng link chuẩn: {target_url}")
        elif dom_target_info and dom_target_info.get('href') and (dom_target_info['href'].startswith('/truyen/') or dom_target_info['href'].startswith('/ttruyen/')):
            target_url = dom_target_info['href'].strip()

        if target_url:
            if not target_url.startswith('http'):
                full_url = urllib.parse.urljoin(driver.current_url, target_url)
                self.log(f"   🔗 Đã chuẩn hóa link tương đối -> {full_url}")
            else:
                full_url = target_url

            self.log(f"🚀 Đang điều hướng trình duyệt vào: {full_url}")
            driver.get(full_url)
            self.wait_for_page(2.5)
            return True, driver.current_url

        cid_val = (right_click_res.get('cid') if right_click_res else None) or (dom_target_info.get('cid') if dom_target_info else None) or expected_cid
        if cid_val and cid_val not in ['0', '1', '']:
            p_info = driver.execute_script(r'''
                let b = window.bookinfo || {};
                let p = window.location.pathname.split('/').filter(x => x);
                return {
                    host: b.host || (p.length > 1 ? p[1] : 'sfacg'),
                    subid: b.subid || (p.length > 2 ? p[2] : '1'),
                    bookid: b.id || (p.length > 3 ? p[3] : (p.length > 2 ? p[2] : ''))
                };
            ''')
            if p_info and p_info.get('bookid'):
                prefix = 'ttruyen' if '/ttruyen/' in driver.current_url else 'truyen'
                c_path = f"/{prefix}/{p_info['host']}/{p_info['subid']}/{p_info['bookid']}/{cid_val}/"
                full_url = urllib.parse.urljoin(driver.current_url, c_path)
                self.log(f"   🔗 Tạo canonical link từ CID {cid_val} -> {full_url}")
                driver.get(full_url)
                self.wait_for_page(2.5)
                return True, driver.current_url

        return False, driver.current_url

    def find_first_unvisited_canonical(self, visited_cids=None):
        """Tìm chương đầu tiên chưa cào trong mục lục chuẩn. Trả về (entry, idx, chap_num) hoặc (None, -1, None)."""
        canon_list = getattr(self, 'stv_canonical_chapters', None)
        if not canon_list:
            return None, -1, None
        v_set = visited_cids if visited_cids is not None else (getattr(self, 'visited_cids', None) or set())
        org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
        force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
        has_ch0 = (canon_list[0].get('chap_num') == 0) and (not force_seq or getattr(self, '_has_ch0_on_disk', False))

        for idx, item in enumerate(canon_list):
            c_cid = str(item.get('cid', '')).strip()
            if c_cid and c_cid not in ('0', '1') and c_cid not in v_set:
                if force_seq:
                    c_num = idx if has_ch0 else (idx + 1)
                else:
                    c_num = item.get('chap_num')
                    if c_num is None:
                        c_num = org.extract_main_number(item.get('title', ''))
                    if c_num is None:
                        c_num = idx if has_ch0 else (idx + 1)
                return item, idx, c_num
        return None, -1, None

    @staticmethod
    def _normalize_lap_ho_book_title(title):
        """Chuẩn hóa tên truyện để đối chiếu bản gốc và bản (Lấp hố)."""
        t = (title or "").strip()
        t = re.sub(r'^[\(\[\{【「『（]\s*(?:lấp\s*hố|lap\s*ho|convert|dịch|dich|full|hoàn)\s*[\)\]\}】」』）]\s*', '', t, flags=re.IGNORECASE)
        t = re.sub(r'\s*[-–—]\s*\d+\s*chương.*$', '', t, flags=re.IGNORECASE)
        t = re.sub(r'\s*[-–—]\s*sáng tác việt.*$', '', t, flags=re.IGNORECASE)
        t = re.sub(r'[^\w\s]', ' ', t.lower())
        return re.sub(r'\s+', ' ', t).strip()

    def find_stv_lap_ho_source(self, driver, book_name, current_host='', current_bookid=''):
        """Tìm nguồn (Lấp hố) / dich cùng tên trên STV khi nguồn chính bị khóa VIP."""
        self._lap_ho_lookup_done = True
        if not driver or not book_name:
            return None
        clean_name = self._normalize_lap_ho_book_title(book_name)
        if not clean_name or len(clean_name) < 3:
            return None
        try:
            import difflib
            import urllib.parse
            raw_query = re.sub(r'^[\(\[\{【「『（]\s*(?:lấp\s*hố|lap\s*ho|convert|dịch|dich|full|hoàn)\s*[\)\]\}】」』）]\s*', '', book_name, flags=re.IGNORECASE).strip()
            raw_query = re.sub(r'\s*[-–—]\s*\d+\s*chương.*$', '', raw_query, flags=re.IGNORECASE).strip()
            q_enc = urllib.parse.quote(raw_query)

            search_js = r"""
                let urls = arguments[0];
                let done = arguments[arguments.length - 1];
                let idx = 0;
                function tryNext() {
                    if (idx >= urls.length) { done([]); return; }
                    let xhr = new XMLHttpRequest();
                    xhr.open('GET', urls[idx++], true);
                    xhr.timeout = 15000;
                    xhr.onload = function() {
                        try {
                            let doc = new DOMParser().parseFromString(xhr.responseText || '', 'text/html');
                            let links = Array.from(doc.querySelectorAll('.booksearch a[href*="/truyen/dich/"], a.booksearch[href*="/truyen/dich/"], a[href*="/truyen/dich/"]'));
                            let out = [];
                            let seen = new Set();
                            for (let a of links) {
                                let href = a.getAttribute('href') || '';
                                let m = href.match(/\/truyen\/dich\/(\d+)\/(\d+)/);
                                if (!m) continue;
                                let bid = m[2];
                                if (seen.has(bid)) continue;
                                seen.add(bid);
                                let card = a.closest('.booksearch') || a.parentElement;
                                let tEl = card ? (card.querySelector('.searchbooktitle, b, h4, h3') || a) : a;
                                let title = (tEl.innerText || tEl.textContent || a.getAttribute('title') || '').trim();
                                if (title) {
                                    out.push({ subid: m[1], bookid: bid, url: href, title: title });
                                }
                            }
                            if (out.length > 0) { done(out); return; }
                        } catch(e) {}
                        tryNext();
                    };
                    xhr.onerror = tryNext;
                    xhr.ontimeout = tryNext;
                    xhr.send();
                }
                tryNext();
            """
            urls_to_try = [
                f"/?findinname={q_enc}&minc=0&type=dich",
                f"/?find={q_enc}&minc=0&type=dich"
            ]
            cands = driver.execute_async_script(search_js, urls_to_try) or []
            best = None
            best_score = 0.0
            for c in cands:
                if str(c.get('bookid', '')) == str(current_bookid) and current_host == 'dich':
                    continue
                c_norm = self._normalize_lap_ho_book_title(c.get('title', ''))
                if not c_norm:
                    continue
                score = difflib.SequenceMatcher(None, clean_name, c_norm).ratio()
                if clean_name in c_norm or c_norm in clean_name:
                    score = max(score, 0.88)
                if score > best_score:
                    best_score = score
                    best = c

            if best and best_score >= 0.78:
                lh_url = best['url']
                if not lh_url.startswith('http'):
                    lh_url = urllib.parse.urljoin(driver.current_url, lh_url)
                lh_chapters = self.get_stv_canonical_chapters(driver, 'dich', best['bookid'], best.get('subid', '1'), force_rescan=True)
                if lh_chapters:
                    self._lap_ho_source = {
                        'host': 'dich',
                        'bookid': best['bookid'],
                        'subid': best.get('subid', '1'),
                        'url': lh_url,
                        'title': best['title'],
                        'chapters': lh_chapters
                    }
                    self.log(f"🔗 [LẤP HỐ CHÉO NGUỒN]: Tìm thấy bản '{best['title']}' ({len(lh_chapters)} chương) -> {lh_url}")
                    return self._lap_ho_source
        except Exception as e_lh:
            self.log(f"⚠️ Lỗi tìm nguồn (Lấp hố): {e_lh}")
        return None

    def match_lap_ho_chapter(self, current_chap, expected_title=''):
        """Đối chiếu chương bị khóa sang danh sách chương của nguồn (Lấp hố)."""
        src = getattr(self, '_lap_ho_source', None)
        if not src or not src.get('chapters'):
            return None
        chapters = src['chapters']
        used = getattr(self, '_lap_ho_used_cids', None) or set()
        org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()

        exp_sub = org.clean_title_for_display(expected_title).lower().strip() if expected_title else ''
        if exp_sub and len(exp_sub) >= 3:
            import difflib
            best_it = None
            best_r = 0.0
            for it in chapters:
                cid = str(it.get('cid', '')).strip()
                if cid and cid in used:
                    continue
                sub = org.clean_title_for_display(it.get('title', '')).lower().strip()
                if not sub:
                    continue
                r = difflib.SequenceMatcher(None, exp_sub, sub).ratio()
                if exp_sub in sub or sub in exp_sub:
                    r = max(r, 0.85)
                if r > best_r:
                    best_r = r
                    best_it = it
            if best_it and best_r >= 0.72:
                return best_it

        if current_chap is not None and 1 <= current_chap <= len(chapters):
            cand = chapters[current_chap - 1]
            cid = str(cand.get('cid', '')).strip()
            if not (cid and cid in used):
                return cand
        return None

    def try_fill_from_lap_ho(self, driver, current_chap, current_url, visited_cids=None):
        """Thử lấy chương thay thế từ nguồn (Lấp hố) khi nguồn chính bị khóa VIP."""
        if getattr(self, '_active_lap_ho_chap', None):
            return None
        tgt_h = (getattr(self, 'target_source_identity', None) or {}).get('host', '')
        tgt_b = (getattr(self, 'target_source_identity', None) or {}).get('bookid', '')
        if tgt_h == 'dich':
            return None

        if not getattr(self, '_lap_ho_lookup_done', False):
            book_name = ''
            try:
                if hasattr(self, 'novel_name_entry') and self.novel_name_entry:
                    book_name = self.novel_name_entry.text().strip()
            except Exception:
                pass
            if not book_name:
                try:
                    book_name = str(driver.execute_script("return (window.bookinfo && window.bookinfo.name) || document.title || '';") or '').strip()
                except Exception:
                    pass
            self.find_stv_lap_ho_source(driver, book_name, current_host=tgt_h, current_bookid=tgt_b)

        if not getattr(self, '_lap_ho_source', None):
            return None

        canon_target = self.find_canonical_chapter(current_chap) if hasattr(self, 'find_canonical_chapter') else None
        exp_title = canon_target.get('title', '') if canon_target else ''
        lh_chap = self.match_lap_ho_chapter(current_chap, expected_title=exp_title)
        if not lh_chap or not lh_chap.get('url'):
            return None

        if not hasattr(self, '_lap_ho_used_cids') or self._lap_ho_used_cids is None:
            self._lap_ho_used_cids = set()
        lh_cid = str(lh_chap.get('cid', '')).strip()
        if lh_cid:
            self._lap_ho_used_cids.add(lh_cid)
        if visited_cids is not None and canon_target and canon_target.get('cid'):
            visited_cids.add(str(canon_target['cid']).strip())

        self._active_lap_ho_chap = lh_chap
        self.log(f"🔄 [LẤP HỐ]: Chương {current_chap} bị khóa bên nguồn chính -> Tự động lấy từ bản (Lấp hố): {lh_chap.get('title', '')} ({lh_chap['url']})")
        return lh_chap



# =====================================================================
# MODULE: tientrinh/caodulieu.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Mixin động cơ cào truyện chính (Scraper Engine) cho SangTacViet.
"""

import os
import sys
import time
import random
import re
import json
import socket
import threading
import urllib.parse
import urllib3
import gc
from bs4 import BeautifulSoup

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    WebDriverException,
    TimeoutException,
    NoSuchElementException,
    InvalidSessionIdException,
)

from PyQt6.QtWidgets import (
    QMessageBox,
    QDialog,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QGroupBox,
    QLineEdit,
    QHBoxLayout,
    QTextEdit,
)
from PyQt6.QtCore import Qt, QTimer



class ScraperEngineMixin:
    """Mixin chứa toàn bộ thuật toán cào, giải mã font, phân tích chương và điều phối tiến trình STV."""

    def set_scraping_ui_state(self, is_scraping: bool):
        """Cập nhật trạng thái hiển thị của nút Bắt đầu cào khi đang chạy hoặc kết thúc."""
        if hasattr(self, 'run_btn') and self.run_btn:
            if is_scraping:
                self.run_btn.setEnabled(False)
                self.run_btn.setText("⏳ ĐANG CÀO...")
            else:
                self.run_btn.setEnabled(True)
                self.run_btn.setText("🚀 BẮT ĐẦU CÀO")

    @staticmethod
    def build_transmode_js(raw_chinese: bool) -> str:
        """Tạo đoạn JS thiết lập cookie transmode ('chinese' để tắt dịch, 'vietphrase' để bật dịch)."""
        mode = "chinese" if raw_chinese else "vietphrase"
        return (
            f"let targetMode = '{mode}';"
            "let curMatch = document.cookie.match(/(?:^|;\\s*)transmode=([^;]*)/);"
            "let curMode = curMatch ? curMatch[1] : '';"
            "if (typeof settransmode === 'function') { settransmode(targetMode, true); }"
            "else {"
            "  let d = new Date(); d.setTime(d.getTime() + 365*24*60*60*1000);"
            "  document.cookie = 'transmode=' + targetMode + ';expires=' + d.toUTCString() + ';path=/';"
            "}"
            "return curMode !== targetMode;"
        )

    def apply_stv_transmode(self, driver, raw_chinese=None):
        """Áp dụng chế độ tắt dịch Raw Trung (transmode=chinese) hoặc dịch Vietphrase trên SangTacViet."""
        if not driver:
            return False
        if raw_chinese is None:
            raw_chinese = bool(getattr(self, 'raw_chinese_var', None) and self.raw_chinese_var.get())
        try:
            cur_u = (driver.current_url or '').lower()
            if 'sangtacviet' not in cur_u:
                return False
            changed = bool(driver.execute_script(self.build_transmode_js(raw_chinese)))
            if raw_chinese:
                self.log("🇨🇳 Chế độ: [X] 'Cào Raw Trung (tắt dịch STV)' BẬT (transmode=chinese) -> Giữ nguyên văn bản tiếng Trung gốc.")
                if changed:
                    try:
                        if driver.execute_script("return !!document.getElementById('bookchapnameholder');"):
                            driver.refresh()
                            self.wait_for_page(2.0)
                    except Exception:
                        pass
            return changed
        except Exception:
            return False

    def wait_for_page(self, default_duration=1.5):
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
        return clean_chapter_header(lines, chapter_title, getattr(self, 'chapter_organizer', None))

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
        if current_chap == 0:
            return True
        pattern = r'(?<!\d)' + str(current_chap) + r'(?!\d)'
        
        # Bỏ qua cảnh báo nếu là chương ngoại truyện (番外 / fanwai)
        if "番外" in title_text or "ngoại truyện" in title_text.lower():
            return True
            
        if re.search(pattern, title_text) or re.search(pattern, page_title):
            return True
        return False

    def simulate_human_reading(self, driver):
        if not self.sim_scroll_var.get() and not self.sim_random_var.get():
            return
            
        if self.sim_random_var.get():
            on_max = int(self.sim_scroll_on_var.get())
            off_max = int(self.sim_scroll_off_var.get())
            
            if off_max == 0:
                pass
            elif on_max == 0:
                return
            else:
                if not hasattr(self, "sim_scroll_state"):
                    self.sim_scroll_state = {
                        'count': 0, 
                        'is_on': True, 
                        'target': random.randint(1, max(1, on_max))
                    }
                    
                self.sim_scroll_state['count'] += 1
                
                if self.sim_scroll_state['is_on']:
                    if self.sim_scroll_state['count'] > self.sim_scroll_state['target']:
                        self.sim_scroll_state['is_on'] = False
                        self.sim_scroll_state['count'] = 1
                        self.sim_scroll_state['target'] = random.randint(1, max(1, off_max))
                else:
                    if self.sim_scroll_state['count'] > self.sim_scroll_state['target']:
                        self.sim_scroll_state['is_on'] = True
                        self.sim_scroll_state['count'] = 1
                        self.sim_scroll_state['target'] = random.randint(1, max(1, on_max))
                        
                if not self.sim_scroll_state['is_on']:
                    self.log(f"⏩ Bỏ qua giả lập đọc (Chu kỳ ngẫu nhiên: Lướt nhanh {self.sim_scroll_state['target']} chương)")
                    return
        elif not self.sim_scroll_var.get():
            return
                
        min_time = float(self.sim_scroll_time_min_var.get())
        max_time = float(self.sim_scroll_time_max_var.get())
        if min_time > max_time:
            min_time, max_time = max_time, min_time
            
        scroll_time = random.uniform(min_time, max_time)
        self.log(f"📖 Đang đọc từ từ... (Cuộn ngẫu nhiên trong {scroll_time:.1f}s)")
        
        start_time = time.time()
        while time.time() - start_time < scroll_time:
            self.pause_event.wait()
            if getattr(self, "is_stopped", False): break
            elapsed = time.time() - start_time
            fraction = elapsed / scroll_time
            if fraction > 1.0: fraction = 1.0
            try:
                driver.execute_script(f"window.scrollTo(0, document.body.scrollHeight * {fraction});")
            except: pass
            time.sleep(0.5)



    def start_scraping_thread(self):
        if getattr(self, 'is_refilling', False):
            self.log("⚠️ Đang chạy tiến trình Cào Bù Chương Thiếu -> Không kích hoạt cào bình thường song song!")
            return
        if hasattr(self, 'url_debounce_timer') and self.url_debounce_timer.isActive():
            self.url_debounce_timer.stop()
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
            
        self.start_chap_entry.setStyleSheet("")
        safe_name = re.sub(r'[\\\\/*?:"<>|]', "", novel_name).strip().rstrip('.')
        directory = os.path.join(root_dir, f"{novel_status} - {safe_name}")
        
        # Nếu đã có save_dir hợp lệ từ trước khớp với tên truyện (vd: chọn truyện cũ hoặc nạp thông tin)
        cur_save_dir = getattr(self, 'save_dir', None)
        if cur_save_dir and hasattr(cur_save_dir, 'get'):
            cs_val = cur_save_dir.get().strip()
            if cs_val and os.path.exists(cs_val):
                d_name = os.path.basename(cs_val)
                m = re.match(r'^(?:Hoàn Thành|Đang Ra|Tạm Ngưng|Chưa Rõ) - (.*)$', d_name)
                ex_name = m.group(1).strip() if m else d_name.strip()
                import unicodedata
                if unicodedata.normalize('NFC', safe_name).lower() == unicodedata.normalize('NFC', ex_name).lower():
                    directory = cs_val

        # --- KIỂM TRA THƯ MỤC TƯƠNG TỰ ---
        similar_folders = []
        try:
            for d in os.listdir(root_dir):
                d_path = os.path.join(root_dir, d)
                if os.path.isdir(d_path) and os.path.normpath(d_path).lower() != os.path.normpath(directory).lower():
                    # Nếu tên truyện trùng khớp hoàn toàn với tên thư mục (bỏ qua trạng thái và không phân biệt hoa thường)
                    import unicodedata
                    match = re.match(r'^(?:Hoàn Thành|Đang Ra|Tạm Ngưng|Chưa Rõ) - (.*)$', d)
                    existing_name = match.group(1).strip() if match else d.strip()
                    if unicodedata.normalize('NFC', safe_name).lower() == unicodedata.normalize('NFC', existing_name).lower():
                        # Kiểm tra xem có file chương bên trong không
                        files = [f for f in os.listdir(d_path) if os.path.isfile(os.path.join(d_path, f))]
                        has_txt = any(f.endswith('.txt') for f in files)
                        if not has_txt:
                            # Thư mục rác/rỗng không có file chương txt -> tự dọn dẹp
                            try:
                                for f in files:
                                    os.remove(os.path.join(d_path, f))
                                os.rmdir(d_path)
                                self.log(f"🧹 Đã tự động dọn dẹp thư mục rác rỗng cũ: '{d}'")
                            except Exception:
                                pass
                        else:
                            similar_folders.append(f"• {d} (chứa {len(files)} file)")
        except Exception:
            pass
        
        if similar_folders:
            msg = "Phát hiện thư mục có tên truyện tương tự/trùng lặp đã tồn tại và ĐANG CÓ FILE:\n\n"
            msg += "\n".join(similar_folders)
            msg += f"\n\nThư mục đích bạn đang muốn lưu vào là:\n'{novel_status} - {safe_name}'\n\nBạn có chắc chắn muốn tiếp tục không?"
            
            if getattr(self, 'is_running_batch', False) or getattr(self, 'is_auto_start_mode', False) or getattr(self, 'is_auto_run', False) or (getattr(self, 'unattended_mode_var', None) and self.unattended_mode_var.get()):
                self.log(f"⚠️ {msg}\n👉 [Tự Động / Batch] Tự động tiếp tục lưu vào '{novel_status} - {safe_name}'...")
            else:
                reply = QMessageBox.question(self, "Cảnh báo thư mục", msg, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
                if reply == QMessageBox.StandardButton.No:
                    self.set_scraping_ui_state(False)
                    return
                
        os.makedirs(directory, exist_ok=True)
        self.save_dir.set(directory)
        try:
            from datetime import datetime
            meta_path = os.path.join(directory, "thong_tin_truyen.json")
            if not os.path.exists(meta_path):
                story_meta = {
                    "ten_truyen": novel_name,
                    "trang_thai": novel_status,
                    "link_nguon": url,
                    "ngay_tao": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                with open(meta_path, 'w', encoding='utf-8') as f_meta:
                    json.dump(story_meta, f_meta, ensure_ascii=False, indent=2)
        except Exception:
            pass
            
        try:
            start_chap = int(start_chap)
            if end_chap:
                end_chap = int(end_chap)
            else:
                end_chap = 999999  # Chạy đến hết
        except ValueError:
            QMessageBox.critical(self, "Lỗi", "Số chương phải là số nguyên!")
            return



        # KIỂM TRA VÀ CHUẨN HÓA LINK SANGTACVIET
        url_lower = url.lower()
        non_stv_domains = ["sitruyencv", "truyendich", "hako", "docln", "fenrirrealm", "novel543", "metruyenchu", "vivutruyen"]
        for domain in non_stv_domains:
            if domain in url_lower:
                QMessageBox.warning(
                    self,
                    "Tool Chuyên Dụng SangTacViet",
                    f"Phát hiện bạn đang nhập link của {domain}!\n\n"
                    "Đây là công cụ CHUYÊN DỤNG TỐI ƯU RIÊNG CHO SANGTACVIET (STV) "
                    "với các thuật toán chống Captcha và giải mã font đặc thù.\n\n"
                    "Vui lòng sử dụng tab 'CÀO TRUYỆN' (Chung) trên thanh menu AudioYT để cào trang này!"
                )
                return

        self.target_source_identity = extract_stv_novel_identity(url)
        normalized_url = normalize_stv_url(url)
        self.launch_scrape_logic(normalized_url, start_chap, end_chap, directory, out_format)

    def reset_crawler_session_state(self, clear_organizer=True):
        """
        Dọn sạch toàn bộ biến nhớ tạm thời giữa các phiên cào truyện.
        Được gọi khi: Kết thúc truyện, Dừng cào, hoặc Bắt đầu truyện mới để cào liên tục mượt mà.
        """
        self.last_scraped_sample_15 = ""
        self.last_scraped_chap_num = None
        self.stv_last_read_info = None
        self._toc_reentry_attempted = False
        self.canon_cursor_idx = -1
        if clear_organizer:
            self.stv_canonical_chapters = None
        self.last_saved_title = ""
        self.last_saved_chap = None
        self.last_saved_filename = None
        self.is_crawling_next = None
        self.fast_forward_mode = False
        self.resume_chap = None
        self.deferred_retry_chapters = []
        self._has_ch0_on_disk = False
        self._lap_ho_lookup_done = False
        self._lap_ho_source = None
        self._lap_ho_used_cids = set()
        self._active_lap_ho_chap = None
        self.visited_cids = set()
        self.visited_urls = set()
        self.visited_titles = set()
        self.stv_menu_url = None
        if clear_organizer:
            self.chapter_organizer = None
            self.target_source_identity = None
            self.total_chapters = 0
            if hasattr(self, 'force_sequence_var') and self.force_sequence_var:
                try:
                    self.force_sequence_var.set(False)
                except Exception:
                    pass

    def launch_scrape_logic(self, url, start_chap, end_chap, directory, out_format):
        prev_canon = getattr(self, 'stv_canonical_chapters', None)
        self.reset_crawler_session_state(clear_organizer=False)
        if prev_canon:
            self.stv_canonical_chapters = prev_canon
        if isinstance(url, (tuple, list)):
            url = url[0] if url else ""
        url = str(url).strip()
        overwrite_mode = False
        self.target_end_chap = end_chap
        self.deferred_retry_chapters = []
        
        self.fast_forward_mode = False
        self.resume_chap = start_chap
        
        # --- TÌM CHƯƠNG LỚN NHẤT ĐÃ LƯU (HỖ TRỢ CẢ CÁCH CHIA CŨ VÀ CÁCH CHIA MỚI THEO PHẦN) ---
        max_existing_chap, latest_chap_title, _, meta = self.get_novel_history(directory, out_format)
                    
        if max_existing_chap > start_chap:
            if getattr(self, 'is_running_batch', False) or getattr(self, 'is_auto_start_mode', False) or getattr(self, 'is_auto_run', False) or (getattr(self, 'unattended_mode_var', None) and self.unattended_mode_var.get()):
                self.log(f"📚 Phát hiện dữ liệu cũ đến Chương {max_existing_chap}. Chế độ Tự Động: Tự động tiếp tục cào nối tiếp từ Chương {max_existing_chap + 1}...")
                overwrite_mode = False
                self.fast_forward_mode = False  # Đặt False vì start_chap đã nhảy thẳng đến chương mới cần cào
                self.resume_chap = max_existing_chap + 1
                start_chap = max_existing_chap + 1
            else:
                dlg = QDialog(self)
                dlg.setWindowTitle("Phát hiện dữ liệu cũ")
                dlg.resize(550, 200)
                layout = QVBoxLayout(dlg)
                part_str = f" (Đến Phần {meta.get('latest_part')}: {latest_chap_title})" if meta.get('has_parts') and meta.get('latest_part') else (f" ({latest_chap_title})" if latest_chap_title else "")
                layout.addWidget(QLabel(f"Thư mục đã có dữ liệu đến Chương {max_existing_chap}{part_str}."))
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
                
                btn_clear = QPushButton("Xóa trắng TOÀN BỘ thư mục && Cào lại từ đầu")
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
                    # Xóa luôn file lịch sử cũ để cào sạch 100%
                    hist_f = __import__('os').path.join(directory, "lich_su_cao.json")
                    if __import__('os').path.exists(hist_f):
                        try:
                            __import__('os').remove(hist_f)
                        except Exception:
                            pass
                    overwrite_mode = True
                elif ans == "overwrite":
                    overwrite_mode = True
                elif ans == "resume":
                    overwrite_mode = False
                    self.fast_forward_mode = False  # Đặt False vì start_chap đã nhảy thẳng đến chương mới cần cào
                    self.resume_chap = max_existing_chap + 1
                    start_chap = max_existing_chap + 1
                else:
                    self.set_scraping_ui_state(False)
                    return
        else:
            # Fallback normal check
            if "Cũ" in out_format:
                files_to_touch = set()
                if end_chap == 999999:
                    g_s = max(0, ((max(start_chap, 1) - 1) // 10) * 10 + 1) if start_chap > 0 else 0
                    g_e = g_s + 9
                    files_to_touch.add(f"ch{g_s}-ch{g_e}.txt")
                else:
                    for c in range(start_chap, end_chap + 1):
                        g_s = max(0, ((max(c, 1) - 1) // 10) * 10 + 1) if c > 0 else 0
                        g_e = g_s + 9
                        if g_e > end_chap:
                            g_e = end_chap
                        files_to_touch.add(f"ch{g_s}-ch{g_e}.txt")
                existing_files = [f for f in files_to_touch if __import__('os').path.exists(__import__('os').path.join(directory, f))]
                if existing_files:
                    if getattr(self, 'is_running_batch', False) or getattr(self, 'is_auto_start_mode', False) or getattr(self, 'is_auto_run', False):
                        ans = False
                        self.log("🤖 [Tự động hóa]: Phát hiện file cũ -> Tự động chọn Ghi nối tiếp.")
                    else:
                        ans = (QMessageBox.question(self, "Phát hiện File Cũ", f"Có {len(existing_files)} file txt đã tồn tại. Xóa trắng ghi lại (Yes) hay Ghi nối tiếp (No)?") == QMessageBox.StandardButton.Yes)
                    overwrite_mode = ans
            else:
                merged_file = __import__('os').path.join(directory, "Truyen_Gop.txt")
                if __import__('os').path.exists(merged_file):
                    if getattr(self, 'is_running_batch', False) or getattr(self, 'is_auto_start_mode', False) or getattr(self, 'is_auto_run', False):
                        ans = False
                        self.log("🤖 [Tự động hóa]: Phát hiện Truyen_Gop.txt cũ -> Tự động chọn Ghi nối tiếp.")
                    else:
                        ans = (QMessageBox.question(self, "Phát hiện File Cũ", f"File 'Truyen_Gop.txt' đã tồn tại. Xóa trắng ghi lại (Yes) hay Ghi nối tiếp (No)?") == QMessageBox.StandardButton.Yes)
                    overwrite_mode = ans

        # Xác định chế độ cào: Cào Tiếp (Resume) vs Cào Từ Đầu (Start Fresh)
        is_crawling_next = bool(
            start_chap > 1 or 
            self.fast_forward_mode or 
            getattr(self, 'is_resume_mode', False)
        )
        if overwrite_mode or start_chap <= 1:
            if not self.fast_forward_mode and not getattr(self, 'is_resume_mode', False):
                is_crawling_next = False
        self.is_crawling_next = is_crawling_next

        self.set_scraping_ui_state(True)
        self.is_crawling = True
        self.refresh_btn.setEnabled(False) # Khóa nút làm mới khi đang cào
        self.pause_btn.setEnabled(True)
        self.is_stopped = False
        if hasattr(self, 'stop_btn'): self.stop_btn.setEnabled(True)
        self.log_area.delete(None, None)
        self.live_area.delete(None, None)
        
        self.is_paused = False
        self.pause_event.set()
        self.pause_btn.setText("⏸ TẠM DỪNG")
        
        threading.Thread(target=self.scrape_logic, args=(url, start_chap, end_chap, directory, overwrite_mode, out_format), daemon=True).start()

    def get_canonical_chapter_title(self, current_chap, raw_title="", cur_cid=None, force_seq=None):
        if force_seq is None:
            force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
        return get_canonical_chapter_title(
            current_chap, raw_title,
            getattr(self, 'stv_canonical_chapters', None),
            getattr(self, 'chapter_organizer', None),
            cur_cid=cur_cid,
            force_seq=force_seq
        )

    def analyze_novel_parts(self, chapters_list):
        return NovelChapterOrganizer.analyze_novel_parts(chapters_list)

    def apply_auto_sequence_mode(self, canonical_list, directory=None, start_chap=1, is_initial_scan=False):
        """
        Cập nhật chế độ cào truyện:
        - Mặc định: [ ] 'Ép số chương tuần tự' TẮT (cào theo số chương DOM, tự động điền slot rỗng nếu khuyết chương).
        - Tự động phát hiện truyện chia phần / nhiều quyển: Nếu phát hiện tác giả chia nhiều quyển hoặc reset số chương về 1 sau chương 10:
          -> Tự động BẬT [X] 'Ép số chương tuần tự' để lưu nối tiếp 1..N (ch1-ch10.txt, ch71-ch80.txt...), chống nhồi đè file!
        - Trong nội dung file text, tiêu đề chương gốc của tác giả vẫn được giữ nguyên 100%.
        """
        if is_initial_scan and canonical_list:
            if hasattr(self, 'auto_part_var'):
                self.auto_part_var.set(False)
            self.log("📋 [Mục lục truyện]: Đã đồng bộ mục lục chuẩn (chống sót chương 100%).")

        # Tự động phân tích mục lục phát hiện truyện có chia phần / nhiều quyển theo quy luật số học STV
        org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
        has_multi_parts, part_reason = org.analyze_novel_parts(canonical_list)

        if has_multi_parts:
            force_seq = True
            if hasattr(self, 'force_sequence_var') and self.force_sequence_var:
                try:
                    self.force_sequence_var.set(True)
                except Exception:
                    pass
            self.log(f"📚 [PHÁT HIỆN TRUYỆN CÓ CHIA PHẦN/QUYỂN]: {part_reason}")
            self.log("   👉 Tự động kích hoạt [X] 'Ép số chương tuần tự' để lưu liên tục 1..N (ch1-ch10.txt, ch71-ch80.txt...), chống nhồi đè file!")
        else:
            force_seq = False
            if hasattr(self, 'force_sequence_var') and self.force_sequence_var:
                try:
                    self.force_sequence_var.set(False)
                except Exception:
                    pass

        if hasattr(self, 'auto_part_var'):
            self.auto_part_var.set(False)
        if hasattr(self, 'chapter_organizer') and self.chapter_organizer:
            self.chapter_organizer.force_sequence = force_seq
            self.chapter_organizer.auto_part = False

        if force_seq:
            self.log("⚙️ Chế độ: [X] 'Ép số chương tuần tự' BẬT -> Tự đếm liên tục 1..N theo tiến trình cào (ch1-ch10.txt, ch11-ch20.txt...).")
        else:
            self.log("⚙️ Chế độ: [ ] 'Ép số chương tuần tự' TẮT -> Đánh số theo tên chương DOM, tự động điền slot rỗng nếu khuyết chương (10 chương/file).")

    def scrape_logic(self, start_url, start_chap, end_chap, directory, overwrite_mode, out_format):
        # Làm sạch trạng thái phiên cào cũ trước khi bắt đầu
        self.reset_crawler_session_state(clear_organizer=False)
        if isinstance(start_url, (tuple, list)):
            start_url = start_url[0] if start_url else ""
        start_url = str(start_url).strip()
        driver = self.get_or_create_driver(is_initial=True)
        if not driver:
            self.safe_emit_run_on_main(lambda: self.set_scraping_ui_state(False))
            self.safe_emit_run_on_main(lambda: self.refresh_btn.setEnabled(True))
            self.safe_emit_run_on_main(lambda: self.pause_btn.setEnabled(False))
            return

        try:
            # Dọn sạch các tab thừa lúc ban đầu nếu có nhiều tab
            handles = driver.window_handles
            if len(handles) > 1:
                main_h = handles[0]
                for h in handles:
                    try:
                        driver.switch_to.window(h)
                        if 'sangtacviet' in (driver.current_url or '').lower():
                            main_h = h
                            break
                    except Exception: pass
                for h in handles:
                    if h != main_h:
                        try:
                            driver.switch_to.window(h)
                            driver.close()
                        except Exception: pass
                driver.switch_to.window(main_h)
            self.main_window_handle = driver.current_window_handle
        except Exception:
            self.main_window_handle = None
        self._extra_tab_closed = False
        self._paywall_detected = False
        self.apply_stv_transmode(driver)

        is_crawling_next = getattr(self, 'is_crawling_next', None)
        if is_crawling_next is None:
            is_crawling_next = bool(start_chap > 1 and not overwrite_mode)
            self.is_crawling_next = is_crawling_next

        if is_crawling_next:
            self.log(f"\n--- BẮT ĐẦU CÀO SANGTACVIET (STV) [CÀO TIẾP] TỪ CHƯƠNG {start_chap} ĐẾN {end_chap} ---")
            self.log("🚀 Chế độ hoạt động: [CÀO TIẾP] -> Sẽ tự động đối soát và đổi tên thư mục sang 'Hoàn Thành' nếu phát hiện hết truyện.")
        else:
            self.log(f"\n--- BẮT ĐẦU CÀO SANGTACVIET (STV) [CÀO TỪ ĐẦU] TỪ CHƯƠNG {start_chap} ĐẾN {end_chap} ---")
            self.log("📖 Chế độ hoạt động: [CÀO TỪ ĐẦU] -> Giữ nguyên trạng thái và tên thư mục ban đầu khi cào xong.")

        cleared_files = set()
        current_chap = start_chap
        current_url = start_url
        force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
        auto_part = False
        if force_seq:
            self.log("⚙️ Chế độ: [X] 'Ép số chương tuần tự' BẬT -> Tự đếm liên tục 1..N theo tiến trình cào (ch1-ch10.txt, ch11-ch20.txt...).")
        else:
            self.log("⚙️ Chế độ: [ ] 'Ép số chương tuần tự' TẮT -> Đánh số theo tên chương DOM, tự động điền slot rỗng nếu khuyết chương (10 chương/file).")
        self.chapter_organizer = NovelChapterOrganizer(start_chap=start_chap, directory=directory, force_sequence=force_seq, auto_part=False)
        
        multipart_buffer = []
        multipart_title = ""

        net_mode = getattr(self, 'network_mode_var', MockVar("")).get()
        needs_pause = False
        pause_msg = ""
        
        if "Cài Sẵn" in net_mode:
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
                        self.safe_emit_run_on_main(lambda: self.set_scraping_ui_state(False))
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
        else:
            # Kiểm tra xem trình duyệt có đang ở sẵn trang truyện và đã nạp sẵn DOM/mục lục chưa
            already_on_page = False
            try:
                cur_browser_url = driver.current_url or ""
                clean_cur = cur_browser_url.split('?')[0].split('#')[0].rstrip('/')
                clean_start = start_url.split('?')[0].split('#')[0].rstrip('/')
                
                dom_has_chapters = driver.execute_script(r"""
                    let anyLinks = document.querySelectorAll('#chaptercontainerinner a, #chapterlist a, .chapterlist a, a.listchapitem');
                    let isReader = !!(document.getElementById('bookchapnameholder') || document.getElementById('chaptercontent'));
                    return (anyLinks && anyLinks.length > 0) || isReader;
                """)
                
                if (clean_cur == clean_start or (clean_start in clean_cur) or (clean_cur in clean_start)) and (dom_has_chapters or (getattr(self, 'stv_canonical_chapters', None) and len(self.stv_canonical_chapters) > 0)):
                    already_on_page = True
            except Exception:
                already_on_page = False

            if already_on_page:
                self.log(f"🌐 Trình duyệt đã mở sẵn trang truyện với đầy đủ mục lục -> Bỏ qua tải lại trang, cào ngay!")
            else:
                self.log(f"🌐 Đang mở trang truyện: {start_url}")
                # Chỉ làm sạch ngữ cảnh JavaScript STV khi mở truyện mới
                try:
                    driver.execute_script("""
                        try {
                            window.currentid = null;
                            window.bookinfo = null;
                            window.chapterlist = null;
                        } catch(e) {}
                    """)
                except Exception:
                    pass
                for _attempt in range(3):
                    try:
                        driver.get(start_url)
                        self.wait_for_page(3.0)
                        self.try_solve_stv_captcha(driver)
                        break
                    except Exception as e:
                        self.log(f"⚠️ Đang thử mở lại trang ({_attempt+1}/3)... Lỗi: {e}")
                        time.sleep(2)

        # --- PHÂN TÍCH NGUỒN TRUYỆN SANGTACVIET & IN BANNER CẤU HÌNH TỐI ƯU ---
        try:
            profile, details = STVHostAnalyzer.analyze(start_url, driver)
            self.current_host_profile = profile
            banner = STVHostAnalyzer.format_banner(profile, details)
            self.log(f"\n{banner}\n")
        except Exception:
            pass

        # Lưu lại URL trang Menu (TOC) ban đầu để làm phương án dự phòng khi nút Next bị lỗi
        parts_init = [p for p in start_url.split('/') if p]
        if len(parts_init) <= 6 and ("truyen" in start_url or "ttruyen" in start_url):
            self.stv_menu_url = start_url
        else:
            m_toc = re.search(r'(https?://[^/]+/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/?)', start_url)
            if m_toc:
                self.stv_menu_url = m_toc.group(1)
            else:
                self.stv_menu_url = start_url

        self.stv_last_read_info = None

        # Đảm bảo danh tính nguồn truyện được khóa chặt chẽ
        if not getattr(self, 'target_source_identity', None):
            self.target_source_identity = extract_stv_novel_identity(start_url)
        self.ensure_driver_on_target_source(driver)

        # Tự động nạp danh sách mục lục chuẩn (Canonical TOC) để kiểm soát thứ tự và phát hiện nút Next lỗi
        if getattr(self, 'stv_canonical_chapters', None) and len(self.stv_canonical_chapters) > 0:
            tgt_h = (self.target_source_identity or {}).get('host')
            tgt_b = (self.target_source_identity or {}).get('bookid')
            self.stv_canonical_chapters = self.validate_and_filter_canonical_chapters(self.stv_canonical_chapters, tgt_h, tgt_b)
            self.log(f"📚 Sử dụng mục lục chuẩn đã nạp sẵn ({len(self.stv_canonical_chapters)} chương) -> Bỏ qua quét lại mục lục!")
            try:
                self.apply_auto_sequence_mode(self.stv_canonical_chapters, directory=directory, start_chap=start_chap)
            except Exception:
                pass
        else:
            self.stv_canonical_chapters = None
            try:
                b_info = driver.execute_script(r'''
                    let b = window.bookinfo || {};
                    let p = window.location.pathname.split('/').filter(x => x);
                    return {
                        host: b.host || (p.length > 1 ? p[1] : ''),
                        subid: b.subid || (p.length > 2 ? p[2] : '1'),
                        bookid: b.id || (p.length > 3 ? p[3] : (p.length > 2 ? p[2] : ''))
                    };
                ''')
                h = b_info.get('host')
                bid = b_info.get('bookid')
                sid = b_info.get('subid', '1')
                if not h or not bid:
                    m_url = re.search(r'/(?:ttruyen|truyen)/([^/]+)/([^/]+)/([^/]+)/?', start_url)
                    if m_url:
                        h = m_url.group(1)
                        sid = m_url.group(2)
                        bid = m_url.group(3)
                if h and bid:
                    self.stv_canonical_chapters = self.get_stv_canonical_chapters(driver, h, bid, sid)
                    if self.stv_canonical_chapters:
                        self.log(f"📚 Đã nạp mục lục chuẩn ({len(self.stv_canonical_chapters)} chương) - Kích hoạt cơ chế khóa thứ tự chống nhảy cóc/vòng lặp!")
                        self.apply_auto_sequence_mode(self.stv_canonical_chapters, directory=directory, start_chap=start_chap)
            except Exception as e_can:
                self.log(f"⚠️ Không thể khởi tạo mục lục chuẩn: {e_can}")

        # Xác định số chương thực tế khả dụng của nguồn (ví dụ: 'sfacg 75 chương')
        src_count = self.get_stv_source_chapter_count(driver)
        # CHỈ giới hạn nếu số chương trong mục lục vượt quá xa số chương nguồn (chênh lệch > 50% và > 20 chương, vd: 1146 vs 75).
        # Tuyệt đối KHÔNG cắt nếu chỉ chênh lệch vài chương do STV cập nhật trễ hoặc phiên ngoại (vd: 97 vs 96).
        if src_count > 0 and self.stv_canonical_chapters and len(self.stv_canonical_chapters) > int(src_count * 1.5) and (len(self.stv_canonical_chapters) - src_count) > 20:
            self.log(f"📚 Nguồn: Giới hạn theo {src_count} chương khả dụng của nguồn (bỏ qua {len(self.stv_canonical_chapters)} chương lý thuyết bên Trung Quốc/VIP).")
            self.stv_canonical_chapters = self.stv_canonical_chapters[:src_count]

        # Kiểm tra xem người dùng có chỉ định số chương kết thúc cụ thể hay không
        user_specified_end = bool(end_chap and int(end_chap) < 9999)
        self.user_specified_end = user_specified_end

        # Xác định giới hạn Đến chương (end_chap) an toàn và chuẩn xác
        max_avail = 0
        if self.stv_canonical_chapters:
            max_avail = len(self.stv_canonical_chapters)
        elif src_count > 0:
            max_avail = src_count
        else:
            detected_total = None
            try:
                cur_p_title = driver.title or ""
                m_tc = re.search(r'[-–—]\s*(\d+)\s*chương', cur_p_title, re.IGNORECASE)
                detected_total = int(m_tc.group(1)) if m_tc else None
                if not detected_total and getattr(self, 'total_chapters', None) and isinstance(self.total_chapters, int) and self.total_chapters > 0:
                    detected_total = self.total_chapters
            except Exception:
                pass
            if detected_total and detected_total > 0:
                max_avail = detected_total

        if max_avail > 0:
            if start_chap > max_avail:
                self.log(f"\n╔═════════════════════════════════════════════════════════════════════════════════════════╗")
                self.log(f"║ 🏁 [XÁC NHẬN HOÀN THÀNH / ĐÃ CÀO HẾT]:                                                   ║")
                self.log(f"║    Mục lục truyện có {max_avail} chương. Bạn yêu cầu cào từ Chương {start_chap}.                        ║")
                self.log(f"║    => KẾT LUẬN: TOÀN BỘ TRUYỆN ĐÃ ĐƯỢC CÀO XONG HOÀN TẤT, CHƯA CÓ CHƯƠNG MỚI!           ║")
                self.log(f"╚═════════════════════════════════════════════════════════════════════════════════════════╝")
                if is_crawling_next:
                    directory = self.check_and_apply_completion_rename(driver, directory, last_title=getattr(self, 'last_saved_title', ''), is_crawling_next=True)
                self.log("✅ Quá trình đối soát hoàn tất. Không cần cào thêm.")
                if not getattr(self, 'is_stopped', False) and getattr(self, 'is_running_batch', False):
                    if hasattr(self, 'check_and_run_next_in_batch'):
                        self.safe_emit_run_on_main(self.check_and_run_next_in_batch)
                if hasattr(self, 'start_btn'):
                    self.safe_emit_run_on_main(lambda: (
                        self.start_btn.setEnabled(True),
                        self.pause_btn.setEnabled(False),
                        self.stop_btn.setEnabled(False)
                    ))
                return
            if user_specified_end:
                if end_chap > max_avail:
                    self.log(f"📚 Phát hiện truyện có {max_avail} chương online. Bạn yêu cầu cào đến Chương {end_chap}.")
            else:
                self.log(f"📚 Phát hiện truyện hiện có ~{max_avail} chương online. Chế độ: Cào đến hết truyện (tự động nhận diện kết thúc bằng 3 bước kiểm tra)!")

        # Bảo vệ: end_chap không bao giờ nhỏ hơn start_chap khi user chỉ định start_chap
        if user_specified_end and end_chap < start_chap:
            end_chap = max(start_chap, max_avail)

        visited_cids = set()
        visited_urls = set()
        visited_titles = set()
        self.visited_cids = visited_cids
        self.visited_urls = visited_urls
        self.visited_titles = visited_titles
        has_ch0_on_disk = False
        if directory and os.path.exists(directory):
            try:
                has_ch0_on_disk = any('ch0-ch0' in f.lower() and f.lower().endswith('.txt') for f in os.listdir(directory))
            except Exception:
                pass
        self._has_ch0_on_disk = has_ch0_on_disk

        if self.stv_canonical_chapters and start_chap > 1:
            has_ch0 = (self.stv_canonical_chapters[0].get('chap_num') == 0) and (not force_seq or has_ch0_on_disk)
            cutoff = min(start_chap if has_ch0 else (start_chap - 1), len(self.stv_canonical_chapters))
            for item in self.stv_canonical_chapters[:cutoff]:
                c_cid = str(item.get('cid', '')).strip()
                if c_cid and c_cid not in ('0', '1'):
                    visited_cids.add(c_cid)
                u = item.get('url', '')
                if u:
                    visited_urls.add(u.split('?')[0].split('#')[0].rstrip('/'))
        sensitive_error_chapters = []

        current_part_num = 1
        scraped_in_part = 0
        highest_raw_in_part = 0

        # Nếu cào tiếp (start_chap > 1) và auto_part bật, tính toán part hiện tại từ mục lục chuẩn
        if auto_part and start_chap > 1 and self.stv_canonical_chapters:
            try:
                calc_p = 1
                h_raw = 0
                s_count = 0
                org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
                for c_idx, itm in enumerate(self.stv_canonical_chapters[:start_chap - 1]):
                    c_title = itm.get('title', '')
                    if org.is_notice(c_title): continue
                    c_num = org.extract_main_number(c_title)
                    is_pro = org.is_prologue(c_title)
                    if s_count >= 5 and is_pro and org.is_opening_prologue(c_title):
                        calc_p += 1
                        s_count = 0
                        h_raw = 0
                    elif c_num is not None:
                        s_count += 1
                        if h_raw >= 5 and c_num == 1:
                            calc_p += 1
                            s_count = 0
                            h_raw = 1
                        elif h_raw >= 20 and c_num <= 3 and c_num < (h_raw - 15):
                            calc_p += 1
                            s_count = 0
                            h_raw = c_num
                        else:
                            h_raw = max(h_raw, c_num)
                current_part_num = calc_p
                scraped_in_part = s_count
                highest_raw_in_part = h_raw
            except Exception:
                pass

        while current_chap <= end_chap:
            if getattr(self, 'is_stopped', False): break
            self.pause_event.wait()
            if getattr(self, "is_stopped", False): break
            if getattr(self, 'is_stopped', False): break
            success = False
            cur_cid_val = ""
            retry_count = 0
            max_retries = 4
            is_no_num = False

            while retry_count < max_retries and not success:
                try:
                    self.pause_event.wait()
                    if getattr(self, "is_stopped", False): break
                    
                    # Cập nhật lại trình duyệt nếu người dùng bấm "Làm mới browser"
                    if getattr(self, "driver", None) and driver != self.driver:
                        driver = self.driver
                    
                    if not driver or not getattr(self, "driver", None):
                        driver = self.get_or_create_driver()
                        if not driver:
                            self.log("⚠️ Chưa thể kết nối tới trình duyệt. Đang thử lại sau 3s...")
                            time.sleep(3)
                            retry_count += 1
                            if retry_count >= max_retries:
                                break
                            continue

                    try:
                        if driver:
                            driver.set_page_load_timeout(60)
                        
                        # TỰ ĐỘNG MỞ CHƯƠNG TỪ TRANG MENU (TOC)
                        clean_u = current_url.split('?')[0].split('#')[0].rstrip('/')
                        parts = [p for p in clean_u.split('/') if p]
                        is_menu_url = (len(parts) <= 6 and ("truyen" in current_url or "ttruyen" in current_url)) or (len(parts) == 7 and parts[6] in ['0'])
                        is_menu_in_dom = driver.execute_script("""
                            return !document.getElementById('bookchapnameholder') && 
                                   !!(document.getElementById('chapterlist') || 
                                      document.getElementById('chaptercontainerinner') || 
                                      document.querySelector('.listchapitem'));
                        """)
                        
                        if (is_menu_url or is_menu_in_dom) and current_chap == start_chap:
                            self.log(f"🔗 Đang từ trang Menu tự động tìm và mở Chương {start_chap}...")
                            if current_url != driver.current_url and not is_menu_in_dom:
                                driver.get(current_url)
                                self.wait_for_page(3.0)
                            
                            # Đợi danh sách chương nạp xong nếu DOM chưa có link chương
                            has_dom_links = False
                            try:
                                has_dom_links = driver.execute_script("return document.querySelectorAll('#chaptercontainerinner a, #chapterlist a, .chapterlist a, a.listchapitem').length > 0;")
                            except Exception:
                                pass
                            if not has_dom_links:
                                self.wait_and_ensure_stv_chapterlist(driver, max_wait=10, max_f5=1)
                            
                            # Thu thập mục lục chuẩn từ Menu DOM nếu chưa có
                            if not self.stv_canonical_chapters:
                                try:
                                    menu_can_list = driver.execute_script(r'''
                                        let cLinks = Array.from(document.querySelectorAll('#chaptercontainerinner a, #chapterlist a, .chapterlist a, #chaptercontainer a'));
                                        let lLinks = Array.from(document.querySelectorAll('a.listchapitem'));
                                        let allA = (cLinks.length >= lLinks.length && cLinks.length > 0) ? cLinks : lLinks;
                                        if (allA.length === 0) {
                                            allA = Array.from(document.querySelectorAll('a.chapitem, a')).filter(a => {
                                                let h = a.getAttribute('href') || '';
                                                return h.includes('/truyen/') || h.includes('/ttruyen/');
                                            });
                                        }
                                        let b = window.bookinfo || {};
                                        let p = window.location.pathname.split('/').filter(x => x);
                                        let host = b.host || (p.length > 1 ? p[1] : 'sfacg');
                                        let subid = b.subid || (p.length > 2 ? p[2] : '1');
                                        let bookid = b.id || (p.length > 3 ? p[3] : (p.length > 2 ? p[2] : ''));
                                        
                                        if (allA.length > 0) {
                                            let capturedUrl = "";
                                            let origShow = window.ui ? window.ui.showMenu : null;
                                            let origCopy = window.ui ? window.ui.copy : null;
                                            if (window.ui) {
                                                window.ui.showMenu = function(mn) {
                                                    if (mn && mn.item) {
                                                        let cp = mn.item.find(it => it.text && it.text.includes("Sao chép"));
                                                        if (cp && typeof cp.onclick === 'function') {
                                                            try { cp.onclick(); } catch(e) {}
                                                        }
                                                    }
                                                };
                                                window.ui.copy = function(v) {
                                                    if (typeof v === 'string' && v.includes('/truyen/')) capturedUrl = v;
                                                };
                                            }

                                            let list = allA.map((a, i) => {
                                                capturedUrl = "";
                                                let cid = a.getAttribute('id') || a.id || '';
                                                let href = a.getAttribute('href') || '';
                                                let realUrl = '';
                                                
                                                // 1. Hook contextmenu
                                                try {
                                                    a.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, view: window }));
                                                    if (capturedUrl) realUrl = capturedUrl;
                                                } catch(e) {}

                                                // 2. Trích xuất từ parentElement
                                                if (!realUrl && a.parentElement) {
                                                    let pa = a.parentElement;
                                                    let propNames = Object.getOwnPropertyNames(pa).concat(Object.keys(pa));
                                                    for (let k of propNames) {
                                                        try {
                                                            let v = pa[k];
                                                            if (typeof v === 'string' && v.includes('/truyen/')) {
                                                                realUrl = v;
                                                                break;
                                                            }
                                                        } catch(e) {}
                                                    }
                                                }
                                                
                                                // 3. Trích xuất từ href hợp lệ
                                                if (!realUrl && href && href.startsWith('/truyen/') && !href.includes('about:blank') && !href.endsWith('//') && !href.endsWith('/0/')) {
                                                    realUrl = href;
                                                }
                                                
                                                // 4. Lấy CID từ realUrl nếu có
                                                if (realUrl) {
                                                    let parts = realUrl.split('/').filter(x => x);
                                                    if (parts.length >= 4 && !cid) {
                                                        cid = parts[parts.length - 1];
                                                    }
                                                }
                                                
                                                // 5. Nếu có CID hợp lệ
                                                if (!realUrl && cid && cid !== '0' && cid !== '1') {
                                                    realUrl = '/truyen/' + host + '/' + subid + '/' + bookid + '/' + cid + '/';
                                                }
                                                
                                                // 6. Chỉ fallback theo index nếu là nguồn dich
                                                if (host === 'dich') {
                                                    cid = String(i + 1);
                                                    realUrl = '/truyen/' + host + '/' + subid + '/' + bookid + '/' + cid + '/';
                                                }
                                                
                                                return {
                                                    index: i + 1,
                                                    cid: String(cid || ''),
                                                    subid: String(subid),
                                                    url: realUrl,
                                                    title: (a.innerText || a.textContent || a.getAttribute('title') || '').trim()
                                                };
                                            });

                                            if (window.ui) {
                                                if (origShow) window.ui.showMenu = origShow;
                                                if (origCopy) window.ui.copy = origCopy;
                                            }
                                            return list;
                                        }
                                        return null;
                                    ''')
                                    if menu_can_list and isinstance(menu_can_list, list) and len(menu_can_list) > 0:
                                        exp_tot = getattr(self, 'total_chapters', 0) or 0
                                        if exp_tot > 20 and len(menu_can_list) < min(exp_tot * 0.7, 50):
                                            self.log(f"⚠️ Mục lục Menu chỉ quét được {len(menu_can_list)} chương (chưa nạp hết ~{exp_tot} chương) -> Bỏ qua mục lục thiếu để tránh giới hạn nhầm!")
                                        else:
                                            import urllib.parse
                                            org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
                                            for item in menu_can_list:
                                                item['chap_num'] = org.extract_main_number(item.get('title', ''))
                                                u = item.get('url', '')
                                                if u and not u.startswith('http'):
                                                    item['url'] = urllib.parse.urljoin(driver.current_url, u)
                                            if len(menu_can_list) > 0:
                                                first_num = menu_can_list[0].get('chap_num')
                                                if first_num is None or first_num != 1:
                                                    has_ch1_later = any(x.get('chap_num') == 1 for x in menu_can_list[1:])
                                                    if has_ch1_later or first_num is None:
                                                        menu_can_list[0]['chap_num'] = 0
                                            self.stv_canonical_chapters = menu_can_list
                                            self.log(f"📚 Đã trích xuất mục lục chuẩn từ Menu DOM ({len(self.stv_canonical_chapters)} chương)!")
                                            self.apply_auto_sequence_mode(self.stv_canonical_chapters, directory=directory, start_chap=start_chap)
                                            if user_specified_end and end_chap > len(self.stv_canonical_chapters):
                                                self.log(f"   👉 Mục lục chuẩn có {len(self.stv_canonical_chapters)} chương. Bạn yêu cầu cào đến chương {end_chap}.")
                                            elif not user_specified_end:
                                                self.log(f"   👉 Mục lục chuẩn có {len(self.stv_canonical_chapters)} chương. Chế độ: Cào đến hết truyện.")
                                except Exception:
                                    pass

                            try:
                                target_info = None
                                canon_target = self.find_canonical_chapter(start_chap)
                                if canon_target and canon_target.get('url'):
                                    target_info = {
                                        'url': canon_target['url'],
                                        'text': canon_target.get('title', f'Chương {start_chap}'),
                                        'cid': str(canon_target.get('cid', '') or '')
                                    }

                                if not target_info:
                                    target_info = driver.execute_script(r'''
                                        let chapNum = arguments[0];
                                        let rawLinks = Array.from(document.querySelectorAll('a.listchapitem, .chapterlist a, #chapterlist a, a.chapitem, #chaptercontainerinner a'));
                                        let allLinks = rawLinks.filter(a => {
                                            if (!a) return false;
                                            if (a.classList && (a.classList.contains('rd-tag') || a.classList.contains('tag-source') || a.classList.contains('nav-link') || a.classList.contains('btn'))) return false;
                                            let txt = (a.innerText || a.textContent || '').trim();
                                            if (!txt) return false;
                                            if (/^[a-zA-Z0-9_\-]{2,15}\s*\(\s*\d+\s*\)$/i.test(txt)) return false;
                                            let p = a.closest('.flex, .blk-top, .blk-bot');
                                            if (p) {
                                                let pt = p.innerText || '';
                                                if (pt.includes('Nguồn:') || pt.includes('Source:') || pt.includes('Mở rộng') || pt.includes('Cập nhật')) return false;
                                            }
                                            return true;
                                        });

                                        function matchChapter(raw, num) {
                                            if (!raw || !num) return false;
                                            let clean = raw.replace(/^[\s\[\({<【「『［（〔〖][^\]\)}>】」』］）〕〗]*[\]\)}>】」』］）〕〗]\s*/, '');
                                            let p1 = new RegExp('(^|\\D)(Chương|Chapter|Thứ|Thu|Hồi|Tiết|Thiết lập lại|Đặt lại)\\s*0*' + num + '($|\\D| chương)', 'i');
                                            let p2 = new RegExp('^0*' + num + '\\s*[,，~～.:\\-\\–\\—/|｜\\)\\s]');
                                            let p3 = new RegExp('^[\\[(【「『［（〔〖]\\s*0*' + num + '\\s*[\\])】」』］）〕〗]');
                                            let p4 = new RegExp('第\\s*0*' + num + '\\s*[章回节]');
                                            if (p1.test(raw) || p2.test(raw) || p3.test(raw) || p4.test(raw) ||
                                                p1.test(clean) || p2.test(clean) || p3.test(clean) || p4.test(clean)) return true;
                                            return false;
                                        }

                                        let target = null;
                                        if (chapNum === 0 && allLinks.length > 0) {
                                            let t0 = (allLinks[0].innerText || allLinks[0].textContent || '').trim();
                                            if (!matchChapter(t0, 1)) {
                                                target = allLinks[0];
                                            }
                                        }
                                        if (!target) {
                                            target = allLinks.find(a => {
                                                let text = (a.innerText || a.textContent || '').trim();
                                                if (matchChapter(text, chapNum)) return true;
                                                let title = (a.getAttribute('title') || '').trim();
                                                if (matchChapter(title, chapNum)) return true;
                                                return false;
                                            });
                                        }
                                        if (!target && allLinks.length > 0) {
                                            function extractNum(str) {
                                                let m = str.match(/(?:chương|chapter|thứ|thu|hồi|tiết|\b)\s*0*(\d+)/i);
                                                return m ? parseInt(m[1]) : null;
                                            }
                                            target = allLinks.find(a => {
                                                let text = (a.innerText || a.textContent || a.getAttribute('title') || '').trim();
                                                let n = extractNum(text);
                                                return n !== null && n >= chapNum;
                                            });
                                        }
                                        if (!target && allLinks.length > 0 && chapNum - 1 >= 0 && chapNum - 1 < allLinks.length) {
                                            target = allLinks[chapNum - 1];
                                        }
                                        if (!target && allLinks.length > 0) {
                                            target = allLinks[allLinks.length - 1];
                                        }

                                        let realUrl = "";
                                        let cid = "";

                                        // Cách 1: Contextmenu Interceptor
                                        if (target) {
                                            try {
                                                let capturedUrl = "";
                                                let origShow = window.ui ? window.ui.showMenu : null;
                                                let origCopy = window.ui ? window.ui.copy : null;
                                                if (window.ui) {
                                                    window.ui.showMenu = function(mn) {
                                                        if (mn && mn.item) {
                                                            let cp = mn.item.find(it => it.text && it.text.includes("Sao chép"));
                                                            if (cp && typeof cp.onclick === 'function') {
                                                                try { cp.onclick(); } catch(e) {}
                                                            }
                                                        }
                                                    };
                                                    window.ui.copy = function(v) {
                                                        if (typeof v === 'string' && (v.includes('/truyen/') || v.includes('/ttruyen/'))) capturedUrl = v;
                                                    };
                                                }
                                                target.dispatchEvent(new MouseEvent('contextmenu', {
                                                    bubbles: true, cancelable: true, view: window, clientX: 100, clientY: 100
                                                }));
                                                if (window.ui) {
                                                    if (origShow) window.ui.showMenu = origShow;
                                                    if (origCopy) window.ui.copy = origCopy;
                                                }
                                                if (capturedUrl) realUrl = capturedUrl;
                                            } catch(e_ctx) {}
                                        }

                                        // Cách 2: Trích xuất từ parentElement
                                        if (!realUrl && target && target.parentElement) {
                                            let p = target.parentElement;
                                            let propNames = Object.getOwnPropertyNames(p).concat(Object.keys(p));
                                            for (let k of propNames) {
                                                try {
                                                    let val = p[k];
                                                    if (typeof val === 'string' && (val.includes('/truyen/') || val.includes('/ttruyen/'))) {
                                                        realUrl = val;
                                                        break;
                                                    }
                                                } catch(e) {}
                                            }
                                        }

                                        // Cách 3: Href trực tiếp
                                        let href = target ? (target.getAttribute('href') || "") : "";
                                        if (!realUrl && href && (href.startsWith('/truyen/') || href.startsWith('/ttruyen/')) && !href.includes('about:blank') && !href.endsWith('//') && !href.endsWith('/0/')) {
                                            realUrl = href;
                                        }

                                        if (realUrl) {
                                            let parts = realUrl.split('/').filter(x => x);
                                            if (parts.length >= 4) {
                                                cid = parts[parts.length - 1];
                                            }
                                        }

                                        let b = window.bookinfo || {};
                                        let host = b.host || (window.location.pathname.split('/')[2]) || 'fanqie';
                                        let subid = b.subid || '1';
                                        let bookid = b.id || (window.location.pathname.split('/')[4]) || '';

                                        if (!realUrl && target) {
                                            cid = target.getAttribute('id') || target.id || '';
                                            if (cid && cid !== '0' && cid !== '1') {
                                                realUrl = `/truyen/${host}/${subid}/${bookid}/${cid}/`;
                                            } else if (host === 'dich') {
                                                cid = String(chapNum);
                                                realUrl = `/truyen/${host}/${subid}/${bookid}/${cid}/`;
                                            }
                                        }

                                        if (!realUrl && !target) return null;

                                        return {
                                            url: realUrl,
                                            text: target ? (target.innerText || target.getAttribute('title') || '').trim() : `Chương ${chapNum}`,
                                            cid: cid,
                                            target_found: !!target,
                                            target_index: target ? allLinks.indexOf(target) : -1
                                        };
                                    ''', start_chap)

                                if target_info and target_info.get('url'):
                                    real_path = target_info['url']
                                    if not real_path.startswith('http'):
                                        import urllib.parse
                                        real_path = urllib.parse.urljoin(driver.current_url, real_path)
                                    if real_path.endswith('//') or real_path.endswith('/0/'):
                                        cid_fix = target_info.get('cid')
                                        if cid_fix and cid_fix != '0' and cid_fix != '1':
                                            real_path = re.sub(r'/(?:0/)?$', f'/{cid_fix}/', real_path)
                                    self.log(f"   ✅ Tìm thấy link Chương {start_chap} ({target_info.get('text', '')}) -> {real_path}")
                                    self.log(f"🚀 Đang điều hướng trình duyệt vào trang đọc chương...")
                                    driver.get(real_path)
                                    self.wait_for_page(3.0)
                                    current_url = driver.current_url
                                elif target_info and target_info.get('target_found'):
                                    t_idx = target_info.get('target_index', 0)
                                    self.log(f"   👉 Đang kích hoạt mở trực tiếp Chương {start_chap} ({target_info.get('text', '')}) qua thẻ DOM...")
                                    driver.execute_script(r"""
                                        let rawLinks = Array.from(document.querySelectorAll('a.listchapitem, .chapterlist a, #chapterlist a, a.chapitem, #chaptercontainerinner a'));
                                        let allLinks = rawLinks.filter(a => {
                                            if (!a) return false;
                                            if (a.classList && (a.classList.contains('rd-tag') || a.classList.contains('tag-source') || a.classList.contains('nav-link') || a.classList.contains('btn'))) return false;
                                            let txt = (a.innerText || a.textContent || '').trim();
                                            if (!txt) return false;
                                            if (/^[a-zA-Z0-9_\-]{2,15}\s*\(\s*\d+\s*\)$/i.test(txt)) return false;
                                            let p = a.closest('.flex, .blk-top, .blk-bot');
                                            if (p) {
                                                let pt = p.innerText || '';
                                                if (pt.includes('Nguồn:') || pt.includes('Source:') || pt.includes('Mở rộng') || pt.includes('Cập nhật')) return false;
                                            }
                                            return true;
                                        });
                                        let idx = arguments[0];
                                        if (idx >= 0 && idx < allLinks.length) {
                                            allLinks[idx].click();
                                        }
                                    """, t_idx)
                                    self.wait_for_page(3.0)
                                    current_url = driver.current_url
                                else:
                                    raise Exception(f"Không thể tìm link Chương {start_chap} từ Menu")
                                    
                                # Kiểm tra xem đã thực sự vào trang đọc chương chưa
                                is_still_menu = driver.execute_script("""
                                    return !document.getElementById('bookchapnameholder') && 
                                           !!(document.getElementById('chapterlist') || document.getElementById('chaptercontainerinner'));
                                """)
                                if is_still_menu:
                                    # Kế hoạch dự phòng: chỉ áp dụng nếu là nguồn dich
                                    parts = [p for p in driver.current_url.split('?')[0].split('#')[0].split('/') if p]
                                    if len(parts) >= 6 and parts[2] in ['truyen', 'ttruyen'] and parts[3] == 'dich':
                                        direct_url = f"{parts[0]}//{parts[1]}/{parts[2]}/{parts[3]}/{parts[4]}/{parts[5]}/{start_chap}/"
                                        self.log(f"   🔄 Thử mở theo URL chuẩn: {direct_url}")
                                        driver.get(direct_url)
                                        self.wait_for_page(3.0)
                                        is_still_menu = driver.execute_script("""
                                            return !document.getElementById('bookchapnameholder') && 
                                                   !!(document.getElementById('chapterlist') || document.getElementById('chaptercontainerinner'));
                                        """)
                                        if not is_still_menu:
                                            current_url = driver.current_url

                                if is_still_menu:
                                    raise Exception(f"Trình duyệt chưa vào được trang đọc (vẫn ở Menu: {driver.current_url})")
                                    
                            except Exception as e:
                                is_alert_err = "unexpected alert" in str(e).lower() or "alert text" in str(e).lower()
                                if is_alert_err:
                                    alert_text, _ = self.check_and_dismiss_stv_alert(driver)
                                    if not alert_text:
                                        alert_text = str(e).split('\n')[0]
                                    self.log(f"⚠️ Phát hiện thông báo từ web: {alert_text}")
                                    current_url = driver.current_url
                                else:
                                    self.log(f"❌ Không thể tự động mở Chương {start_chap} từ Menu: {e}")
                                    
                                    # =========================================================================
                                    # CƠ CHẾ: TÌM KHÔNG RA CHƯƠNG THÌ QUÉT LẠI CHO ĐÚNG, CÒN QUÉT LẠI MÀ CŨNG
                                    # KHÔNG ĐƯỢC NỮA MỚI ĐI HỎI NGƯỜI DÙNG!
                                    # =========================================================================
                                    ident = getattr(self, 'target_source_identity', {}) or {}
                                    t_host = ident.get('host') or 'fanqie'
                                    t_bookid = ident.get('bookid') or ''
                                    t_subid = ident.get('subid', '1')
                                    t_menu = getattr(self, 'stv_menu_url', None) or ident.get('menu_url')
                                    
                                    self.log(f"🔄 Đang thực hiện QUÉT LẠI (Rescan) mục lục chuẩn cho nguồn [{t_host}] để tìm link Chương {start_chap}...")
                                    
                                    # 1. Đưa trình duyệt về đúng URL Menu của nguồn chỉ định
                                    if t_menu:
                                        driver.get(t_menu)
                                        self.wait_for_page(3.0)
                                        
                                    # 2. Đợi nạp danh sách chương
                                    self.wait_and_ensure_stv_chapterlist(driver, max_wait=12, max_f5=1, host=t_host, bookid=t_bookid)
                                    
                                    # 3. Quét lại mục lục chuẩn độc quyền nguồn này (force_rescan=True)
                                    self.stv_canonical_chapters = None
                                    rescanned = self.get_stv_canonical_chapters(driver, t_host, t_bookid, t_subid, force_rescan=True)
                                    
                                    rescan_success = False
                                    if rescanned and len(rescanned) > 0:
                                        self.stv_canonical_chapters = rescanned
                                        self.log(f"📚 Đã quét lại thành công: tìm thấy {len(self.stv_canonical_chapters)} chương thuộc nguồn [{t_host}]!")
                                        
                                        # 4. Nếu trước đó nhầm lẫn bắt đầu từ Chương 0, nhưng mục lục chuẩn bắt đầu từ Chương 1
                                        if start_chap == 0 and len(self.stv_canonical_chapters) > 0:
                                            first_chap_num = self.stv_canonical_chapters[0].get('chap_num')
                                            if first_chap_num == 1:
                                                self.log("👉 Mục lục chuẩn sau khi quét lại bắt đầu từ Chương 1 (không có Chương 0) -> Tự động chuyển sang Chương 1!")
                                                start_chap = 1
                                                current_chap = 1
                                                
                                        # 5. Tìm lại link chương cần mở
                                        c_target = self.find_canonical_chapter(start_chap)
                                        if c_target and c_target.get('url'):
                                            res_url = c_target['url']
                                            if not res_url.startswith('http'):
                                                import urllib.parse
                                                res_url = urllib.parse.urljoin(driver.current_url, res_url)
                                            self.log(f"   ✅ [Quét lại] Tìm thấy link Chương {start_chap} ({c_target.get('title', '')}) -> {res_url}")
                                            driver.get(res_url)
                                            self.wait_for_page(3.0)
                                            
                                        # 6. Kiểm tra xem đã thực sự vào trang đọc chưa
                                        is_still_menu = driver.execute_script("""
                                            return !document.getElementById('bookchapnameholder') && 
                                                   !!(document.getElementById('chapterlist') || document.getElementById('chaptercontainerinner'));
                                        """)
                                        if is_still_menu and c_target:
                                            # Thử navigate qua tương tác DOM Menu
                                            self.log(f"   👉 [Quét lại] Đang thử mở lại Chương {start_chap} qua tương tác DOM...")
                                            nav_ok, nav_url = self.navigate_stv_chapter_from_menu(driver, start_chap, canon_target=c_target)
                                            if nav_ok:
                                                current_url = nav_url
                                                is_still_menu = False
                                                
                                        if not is_still_menu:
                                            rescan_success = True
                                            current_url = driver.current_url
                                            self.log(f"🎉 Đã quét lại và mở thành công Chương {start_chap}!")
                                            
                                    # 7. Phương án dự phòng: nếu start_chap == 0 và vẫn chưa mở được, tự động thử Chương 1
                                    if not rescan_success and start_chap == 0:
                                        self.log("💡 Phương án dự phòng: Tự động chuyển sang Chương 1...")
                                        start_chap = 1
                                        current_chap = 1
                                        c_target_1 = self.find_canonical_chapter(1)
                                        if c_target_1 and c_target_1.get('url'):
                                            driver.get(c_target_1['url'])
                                            self.wait_for_page(3.0)
                                            is_still_menu = driver.execute_script("""
                                                return !document.getElementById('bookchapnameholder') && 
                                                       !!(document.getElementById('chapterlist') || document.getElementById('chaptercontainerinner'));
                                            """)
                                            if not is_still_menu:
                                                rescan_success = True
                                                current_url = driver.current_url
                                                self.log(f"✅ Đã tự động mở thành công Chương 1!")

                                    # 8. CÒN QUÉT LẠI MÀ CŨNG KHÔNG ĐƯỢC NỮA -> MỚI ĐI HỎI NGƯỜI DÙNG!
                                    if not rescan_success:
                                        if getattr(self, 'is_auto_run', False) or os.environ.get('AUDIOYT_HOSTED') == '1':
                                            self.log(f"🛑 [Auto-Run] Đã quét lại nhưng vẫn không thể mở Chương {start_chap}. Dừng tiến trình để tránh vòng lặp!")
                                            break
                                            
                                        self.log(f"❓ Quét lại mục lục vẫn không thể mở Chương {start_chap} -> Hỏi người dùng đường dẫn trực tiếp...")
                                        user_url = ""
                                        ev = threading.Event()
                                        def ask_url():
                                            from PyQt6.QtWidgets import QInputDialog
                                            text, ok = QInputDialog.getText(
                                                self, 
                                                "Không tìm thấy chương", 
                                                (f"Hệ thống đã quét lại mục lục nhưng vẫn không thể tự động mở Chương {start_chap}!\n\n" +
                                                 f"Nguồn chỉ định: [{t_host}] - ID: {t_bookid}\n" +
                                                 f"Vui lòng dán trực tiếp link đọc của Chương {start_chap} vào đây để tiếp tục:")
                                            )
                                            nonlocal user_url
                                            if ok and text:
                                                user_url = text.strip()
                                            ev.set()
                                            
                                        self.safe_emit_run_on_main(ask_url)
                                        ev.wait()
                                        
                                        if user_url and user_url.startswith("http"):
                                            current_url = user_url
                                            driver.get(current_url)
                                            self.wait_for_page(2.5)
                                            continue
                                        else:
                                            self.log("⚠️ Bạn đã hủy hoặc không nhập link hợp lệ. Dừng cào!")
                                            break
                        else:
                            if getattr(self, "just_ajax_navigated", False):
                                # Đã chuyển chương tự nhiên bằng nút #navnextbot (blinkloadnextchap), không reload lại trang để giữ tốc độ & tránh lỗi 4002
                                self.just_ajax_navigated = False
                            elif current_url != driver.current_url:
                                driver.get(current_url)
                            elif retry_count > 0:
                                driver.refresh()
                    except Exception as e:
                        err_msg = str(e).split('\n')[0]
                        # Bắt hộp thoại alert xuất hiện ngay khi mở / reload trang (ví dụ: nội dung nhạy cảm, tải chương thất bại)
                        is_alert_err = "unexpected alert" in str(e).lower() or "alert text" in str(e).lower()
                        if is_alert_err:
                            alert_text, _ = self.check_and_dismiss_stv_alert(driver)
                            if not alert_text:
                                alert_text = err_msg
                            self.log(f"⚠️ Phát hiện thông báo từ web: {alert_text}")
                            # Không retry F5 để tiến trình rơi xuống get_stv_chapter_status xử lý tạo file báo lỗi & sang chương tiếp theo
                            pass
                        elif "ERR_TUNNEL_CONNECTION_FAILED" in err_msg or "ERR_PROXY" in err_msg:
                            self.log("🔴 Cảnh báo: Lỗi mạng (Tunnel/Proxy). Tự động thử lại sau 5 giây...")
                            time.sleep(5)
                            current_url = driver.current_url
                            continue
                        else:
                            is_dead_browser = "invalid session id" in str(e).lower() or "disconnected" in str(e).lower() or "not connected" in str(e).lower() or "no such window" in str(e).lower()
                            if is_dead_browser:
                                try:
                                    if hasattr(self, 'safe_quit_driver'):
                                        self.safe_quit_driver(driver)
                                    else:
                                        driver.quit()
                                except: pass
                                self.driver = None
                                driver = self.get_or_create_driver()
                            else:
                                self.log(f"⚠️ Lỗi tải trang sangtacviet (Timeout/Network): {err_msg}")
                                self.log("⏳ Mạng chậm hoặc rớt mạng. Đang tự động thử lại (F5)...")
                                time.sleep(3)
                            retry_count += 1
                            continue
                    
                    # --- CHỜ NỘI DUNG CHƯƠNG SẴN SÀNG & CHỐNG STALE DOM (THEO PHẦN 2, 3, 4 BÁO CÁO) ---
                    try:
                        from selenium.webdriver.support.ui import WebDriverWait
                        from selenium.webdriver.common.action_chains import ActionChains
                        
                        last_click_time = [0]

                        def try_click_load(d):
                            try:
                                container = d.find_element(By.ID, "content-container")
                                text_lower = container.text.lower()
                                if "nhấp vào để tải chương" in text_lower:
                                    now = time.time()
                                    if now - last_click_time[0] < 2.5:
                                        return
                                    last_click_time[0] = now
                                    try:
                                        d.execute_script("""
                                            let textEl = document.querySelector('#content-container center, #maincontent center, #content-container');
                                            if (textEl) { try { textEl.click(); } catch(e) {} }
                                        """)
                                    except Exception:
                                        pass
                                    try:
                                        text_el = d.find_element(By.XPATH, "//*[contains(translate(text(), 'NHẤPVÀOĐỂTẢICHƯƠNG', 'nhấpvàođểtảichương'), 'nhấp vào để tải chương')]")
                                        d.execute_script("arguments[0].click();", text_el)
                                        try:
                                            ActionChains(d).move_to_element(text_el).click().perform()
                                        except: pass
                                    except Exception:
                                        d.execute_script("arguments[0].click();", container)
                            except: pass

                        def chapter_content_ready(d):
                            try:
                                has_tab, closed_tabs, is_pw = self.check_and_close_extra_tabs(d)
                                if has_tab and is_pw:
                                    self._paywall_detected = True
                                    return True
                                try_click_load(d)
                                st = self.get_stv_chapter_status(d, current_chap=current_chap)
                                if st.get('ready') or st.get('status') in ['stv_load_failed', 'error_4002', 'captcha', 'paywall', 'extra_tab_opened']:
                                    return True
                                # Kích hoạt nhẹ scroll nếu đang kẹt "đang tải nội dung"
                                c = d.find_element(By.ID, "content-container")
                                if "đang tải nội dung" in c.text.lower():
                                    d.execute_script("window.scrollBy(0, 150); setTimeout(() => window.scrollBy(0, -150), 100);")
                                return False
                            except:
                                return False
                        
                        WebDriverWait(driver, 18).until(chapter_content_ready)
                    except Exception:
                        pass
                        
                    # Ép CSS chống vỡ chữ cho nguồn Faloo (theo Phần 3.2 báo cáo)
                    try:
                        driver.execute_script("""
                            if (!document.getElementById('stv-keepall-style')) {
                                let st = document.createElement('style');
                                st.id = 'stv-keepall-style';
                                st.innerHTML = '.contentbox, [id^="cld-"] { word-break: keep-all !important; }';
                                document.head.appendChild(st);
                            }
                        """)
                    except: pass

                    self.wait_for_page(0.4)
                    
                    try:
                        if self.scroll_down_var.get():
                            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                            self.wait_for_page(0.3)
                    except: pass
                    
                    html = driver.page_source
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # 1. Lấy Tiêu Đề Chương
                    title_tag = soup.find(id='bookchapnameholder')
                    raw_title = title_tag.text.strip() if title_tag else ""
                    _pre_cid = ""
                    try:
                        _pre_cid = str(driver.execute_script("return window.currentid || '';") or '')
                        if not _pre_cid:
                            _m_pre = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url)
                            if _m_pre: _pre_cid = _m_pre.group(1)
                    except Exception:
                        pass
                    title_text = self.get_canonical_chapter_title(current_chap, raw_title, cur_cid=_pre_cid)
                    
                    # 2. Lấy Nội Dung (Hỗ trợ cả .contentbox, #maincontent và ID động cld-{bookid}-{cid})
                    content_container = soup.find('div', id='content-container')
                    content_block = None
                    if content_container:
                        content_block = (
                            content_container.find('div', class_='contentbox') or
                            content_container.find('div', id=re.compile(r'^cld-')) or
                            content_container.find('div', id='maincontent') or
                            content_container
                        )
                    
                    page_text = content_block.get_text(separator=" ", strip=True) if content_block else ""
                    page_text_lower = page_text.lower()

                    # --- CƠ CHẾ XỬ LÝ MÃ LỖI 4002 / CAPTCHA CODE 21 / 3 LẦN F5 & ĐỢI THÔNG MINH 10S/LẦN ---
                    chap_status = self.get_stv_chapter_status(driver, current_chap=current_chap)
                    is_error_or_captcha = not chap_status.get('ready', False)

                    # KIỂM TRA PHÁT HIỆN MỞ TAB MỚI / CHƯƠNG VIP CẦN NẠP SFPOINT -> TẮT TAB & DỪNG CÀO NGAY LẬP TỨC
                    status_val = chap_status.get('status')
                    reason_val = chap_status.get('reason', '')
                    r_low = reason_val.lower()

                    if status_val == 'loading' and getattr(self, 'stv_canonical_chapters', None):
                        _cur_cid_chk = ""
                        try:
                            _cur_cid_chk = str(driver.execute_script("return window.currentid || '';") or '').strip()
                            if not _cur_cid_chk:
                                _m_c = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url or '')
                                if _m_c: _cur_cid_chk = _m_c.group(1)
                        except Exception:
                            pass
                        _canon_chk = None
                        if _cur_cid_chk:
                            _canon_chk = next((it for it in self.stv_canonical_chapters if str(it.get('cid', '')).strip() == _cur_cid_chk), None)
                        if not _canon_chk and current_chap is not None:
                            _canon_chk = self.find_canonical_chapter(current_chap)
                        if _canon_chk and (_canon_chk.get('is_vip') or _canon_chk.get('is_locked')):
                            status_val = 'stv_load_failed'
                            reason_val = 'Chương VIP đã bị khóa / chưa được mở khóa trên nguồn'
                            r_low = reason_val.lower()
                            chap_status['status'] = 'stv_load_failed'
                            chap_status['is_permanent'] = True
                            chap_status['reason'] = reason_val

                    is_pw = (status_val == 'paywall') or chap_status.get('is_paywall', False) or getattr(self, '_paywall_detected', False)
                    is_sensitive_early = any(kw in r_low for kw in ['từ ngữ nhạy cảm', 'chờ tác giả chỉnh sửa']) or ('nhạy cảm' in r_low and 'chỉnh sửa' in r_low)
                    is_locked_stop = (not is_sensitive_early) and (
                        bool(chap_status.get('is_permanent')) or
                        any(kw in r_low for kw in ['bị khóa', 'đã bị xóa', 'không tồn tại', 'chưa ra', 'kiểm duyệt', 'bị ẩn', 'chưa được mở khóa', 'chương vip'])
                    )
                    if not is_pw:
                        if any(kw in r_low for kw in ['sfpoint', 'napsf', 'mua chương', 'không đủ sfpoint', 'nạp thêm để mua', 'chương vip']) or ('không đủ' in r_low and 'nạp' in r_low):
                            is_pw = True

                    if is_pw or is_locked_stop:
                        pw_url, pw_menu = self.resolve_chapter_url(current_chap, fallback_url=current_url, driver=driver)
                        self.log("\n" + "="*85)
                        if is_pw:
                            self.log(f"🛑 [CHƯƠNG VIP KHÓA - CẦN NẠP SFPOINT / TIỀN] (Chương {current_chap})")
                            self.log(f"   👉 Lý do: {reason_val or 'Tài khoản không đủ SFPoint để mua chương / Mở tab nạp tiền napsf.php'}")
                        else:
                            self.log(f"🛑 [GẶP CHƯƠNG BỊ KHÓA / VIP - DỪNG CÀO] (Chương {current_chap})")
                            self.log(f"   👉 Lý do: {reason_val or 'Chương bị khóa hoặc chưa được mở khóa trên nguồn'}")
                        if pw_url or pw_menu:
                            self.log(f"   🔗 Link chương bị lỗi: {pw_url or pw_menu}")
                        self._extra_tab_closed = False
                        self._paywall_detected = False
                        if getattr(self, 'is_running_batch', False):
                            self.log("   ⏭️ [Cào hàng loạt]: Dừng truyện hiện tại và tự động chuyển sang truyện tiếp theo...")
                            self.log("="*85 + "\n")
                        else:
                            self.log("   🔒 ĐÃ DỪNG CÀO TRUYỆN NGAY LẬP TỨC!")
                            self.log("="*85 + "\n")
                            self.is_stopped = True
                            self.pause_event.set()
                            self.safe_emit_run_on_main(lambda: (
                                self.set_scraping_ui_state(False),
                                self.pause_btn.setEnabled(False),
                                self.stop_btn.setEnabled(False) if hasattr(self, 'stop_btn') else None,
                                self.refresh_btn.setEnabled(True)
                            ))
                        break

                    if getattr(self, '_extra_tab_closed', False):
                        self._extra_tab_closed = False
                        self.log(f"   ℹ️ Đã tự động đóng tab phụ/quảng cáo ngoài ý muốn và tiếp tục cào Chương {current_chap}...")

                    if is_error_or_captcha:
                        fail_status = chap_status.get('status')
                        fail_reason = chap_status.get('reason', 'Chưa sẵn sàng')

                        if fail_status == 'wrong_chapter':
                            self.log(f"\n⚠️ CẢNH BÁO SAI CHƯƠNG: {fail_reason}")
                            exp_cid_st = str(chap_status.get('expected_cid', '') or '').strip()
                            canon_target = None
                            if exp_cid_st and getattr(self, 'stv_canonical_chapters', None):
                                canon_target = next(
                                    (it for it in self.stv_canonical_chapters
                                     if str(it.get('cid', '')).strip() == exp_cid_st and exp_cid_st not in visited_cids),
                                    None
                                )
                            if not canon_target:
                                canon_target = self.find_canonical_chapter(current_chap)

                            check_chap = current_chap
                            if canon_target:
                                if getattr(self, 'stv_canonical_chapters', None) and canon_target in self.stv_canonical_chapters:
                                    self.canon_cursor_idx = self.stv_canonical_chapters.index(canon_target)
                                force_seq_wc = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
                                if force_seq_wc and getattr(self, 'stv_canonical_chapters', None) and canon_target in self.stv_canonical_chapters:
                                    has_ch0_wc = (self.stv_canonical_chapters[0].get('chap_num') == 0) and (not force_seq_wc or getattr(self, '_has_ch0_on_disk', False))
                                    t_idx_wc = self.stv_canonical_chapters.index(canon_target)
                                    check_chap = t_idx_wc if has_ch0_wc else (t_idx_wc + 1)
                                elif canon_target.get('chap_num') is not None:
                                    check_chap = canon_target.get('chap_num')

                            recovered = False
                            if canon_target and canon_target.get('url'):
                                target_u = canon_target['url']
                                if not target_u.startswith('http'):
                                    import urllib.parse
                                    target_u = urllib.parse.urljoin(driver.current_url, target_u)
                                self.log(f"   👉 Tự động điều hướng lại URL chuẩn của Chương {check_chap}: {target_u}")
                                current_url = target_u
                                try:
                                    driver.get(target_u)
                                    self.wait_for_page(2.5)
                                    if self.is_stv_chapter_ready(driver, current_chap=check_chap):
                                        recovered = True
                                        current_chap = check_chap
                                        self.log(f"   ✅ Đã vào đúng Chương {current_chap} theo URL chuẩn!")
                                except Exception as e_nav:
                                    self.log(f"   ⚠️ Lỗi điều hướng lại: {e_nav}")

                            if not recovered:
                                self.log(f"   🔄 Đang mở Menu Mục Lục (TOC) để chọn lại đúng Chương {check_chap}...")
                                toc_url = getattr(self, "stv_menu_url", None)
                                if not toc_url:
                                    try:
                                        center_btn = driver.find_element(By.ID, "navcenterbot")
                                        toc_url = center_btn.get_attribute("href")
                                    except Exception:
                                        pass
                                if toc_url:
                                    try:
                                        driver.get(toc_url)
                                        self.wait_for_page(3.0)
                                        nav_ok, current_url = self.navigate_stv_chapter_from_menu(driver, check_chap, canon_target=canon_target)
                                        if nav_ok:
                                            self.wait_for_page(2.0)
                                            if self.is_stv_chapter_ready(driver, current_chap=check_chap):
                                                recovered = True
                                                current_chap = check_chap
                                                self.log(f"   ✅ Đã nạp lại đúng Chương {current_chap} từ Menu TOC!")
                                    except Exception as e_toc:
                                        self.log(f"   ⚠️ Lỗi nạp lại từ Menu: {e_toc}")

                            if recovered:
                                self.just_ajax_navigated = False
                                retry_count = 0
                                continue
                            else:
                                cur_st_wc = self.get_stv_chapter_status(driver, current_chap=check_chap)
                                if cur_st_wc.get('visited_cid') or (cur_st_wc.get('status') == 'stale' and 'CID cũ' in cur_st_wc.get('reason', '')):
                                    unv_entry, unv_idx_wc, unv_chap = self.find_first_unvisited_canonical(visited_cids)
                                    if unv_entry and unv_entry.get('url'):
                                        u_t = unv_entry['url']
                                        if not u_t.startswith('http'):
                                            import urllib.parse
                                            u_t = urllib.parse.urljoin(driver.current_url, u_t)
                                        self.log(f"   👉 Phát hiện trang hiện tại là CID cũ đã cào -> Chuyển thẳng tới chương chưa cào: {unv_entry.get('title', '')} ({u_t})")
                                        current_url = u_t
                                        driver.get(u_t)
                                        self.wait_for_page(2.5)
                                        self.canon_cursor_idx = unv_idx_wc
                                        if unv_chap is not None:
                                            current_chap = unv_chap
                                        self.just_ajax_navigated = False
                                        retry_count = 0
                                        continue
                                    elif getattr(self, 'stv_canonical_chapters', None):
                                        self.log("   🏁 Toàn bộ chương trong mục lục chuẩn đã cào xong -> HẾT TRUYỆN!")
                                        self._all_canon_done = True
                                        success = True
                                        break

                                self.log(f"🛑 Không thể tự động mở đúng Chương {check_chap} ({fail_reason}). Tạm dừng để bạn kiểm tra...")
                                self.is_paused = True
                                self.pause_event.clear()
                                self.safe_emit_run_on_main(lambda: (
                                    self.pause_btn.setText("▶ TIẾP TỤC"),
                                    self.refresh_btn.setEnabled(True)
                                ))
                                self.auto_resume_after_pause(3, 5, driver=driver, current_chap=check_chap)
                                self.pause_event.wait()
                                if getattr(self, "is_stopped", False): break
                                continue

                        elif fail_status == 'on_menu_page':
                            self.log(f"⚠️ Trình duyệt đang ở trang Menu (chưa vào trang đọc chương) -> Đang mở Chương {current_chap}...")
                            try:
                                time.sleep(1.0)
                                nav_ok, current_url = self.navigate_stv_chapter_from_menu(driver, current_chap)
                                if nav_ok:
                                    self.wait_for_page(2.5)
                                    is_error_or_captcha = not self.is_stv_chapter_ready(driver, current_chap=current_chap)
                                    if not is_error_or_captcha:
                                        self.just_ajax_navigated = False
                                        continue
                            except Exception as e_menu_nav:
                                self.log(f"   ❌ Lỗi điều hướng từ Menu vào Chương {current_chap}: {e_menu_nav}")

                        elif fail_status == 'captcha':
                            # Thử giải Captcha tự động ngay nếu phát hiện hộp thoại Captcha đang mở
                            if self.try_solve_stv_captcha(driver):
                                html = driver.page_source
                                soup = BeautifulSoup(html, 'html.parser')
                                content_container = soup.find('div', id='content-container')
                                content_block = (
                                    content_container.find('div', class_='contentbox') or
                                    content_container.find('div', id=re.compile(r'^cld-')) or
                                    content_container.find('div', id='maincontent') or
                                    content_container
                                ) if content_container else None
                                is_error_or_captcha = not self.is_stv_chapter_ready(driver, current_chap=current_chap)
                        
                        if is_error_or_captcha:
                            cur_st = self.get_stv_chapter_status(driver, current_chap=current_chap)
                            if cur_st.get('status') == 'on_menu_page':
                                self.log(f"🛑 Trình duyệt vẫn đang ở trang Menu, chưa vào được trang đọc Chương {current_chap}. Tạm dừng để bạn mở chương...")
                                self.is_paused = True
                                self.pause_event.clear()
                                self.safe_emit_run_on_main(lambda: (
                                    self.pause_btn.setText("▶ TIẾP TỤC"),
                                    self.refresh_btn.setEnabled(True)
                                ))
                                self.pause_event.wait()
                                if getattr(self, "is_stopped", False): break
                                continue
                            elif cur_st.get('status') == 'stv_load_failed':
                                reason_lower = cur_st.get('reason', '').lower()
                                if any(kw in reason_lower for kw in ['sfpoint', 'napsf', 'mua chương', 'không đủ sfpoint', 'nạp thêm để mua', 'chương vip']) or ('không đủ' in reason_lower and 'nạp' in reason_lower):
                                    self.log(f"\n🛑 [CHƯƠNG VIP KHÓA - CẦN NẠP SFPOINT]: {cur_st.get('reason')}. Đã tắt tab và DỪNG CÀO HOÀN TOÀN NGAY LẬP TỨC!")
                                    self.is_stopped = True
                                    self.pause_event.set()
                                    self.safe_emit_run_on_main(lambda: (
                                        self.set_scraping_ui_state(False),
                                        self.pause_btn.setEnabled(False),
                                        self.stop_btn.setEnabled(False) if hasattr(self, 'stop_btn') else None,
                                        self.refresh_btn.setEnabled(True)
                                    ))
                                    break
                                is_sensitive = any(kw in reason_lower for kw in ['từ ngữ nhạy cảm', 'chờ tác giả chỉnh sửa']) or ('nhạy cảm' in reason_lower and 'chỉnh sửa' in reason_lower)
                                is_permanent_block = is_sensitive or bool(cur_st.get('is_permanent')) or any(kw in reason_lower for kw in ['bị khóa', 'đã bị xóa', 'không tồn tại', 'chưa ra', 'kiểm duyệt', 'bị ẩn', 'chưa được mở khóa'])
                                if is_permanent_block:
                                    self.log(f"\n⚠️ CẢNH BÁO: Chương {current_chap} bị khóa nội dung ({cur_st.get('reason')}).")
                                    cur_cid_val = ""
                                    try:
                                        cur_cid_val = driver.execute_script("return window.currentid || '';")
                                        if not cur_cid_val:
                                            m_cid = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url)
                                            if m_cid: cur_cid_val = m_cid.group(1)
                                    except Exception:
                                        pass

                                    fail_title = cur_st.get('title')
                                    if not fail_title or fail_title in ['-', '_', '...']:
                                        canon_list = getattr(self, 'stv_canonical_chapters', None)
                                        if canon_list and cur_cid_val:
                                            c_item = next((it for it in canon_list if str(it.get('cid', '')).strip() == str(cur_cid_val).strip()), None)
                                            if c_item and c_item.get('title'):
                                                fail_title = c_item.get('title')
                                        if (not fail_title or fail_title in ['-', '_', '...']) and canon_list:
                                            cand = self.find_canonical_chapter(current_chap)
                                            if cand and cand.get('title'):
                                                fail_title = cand.get('title')
                                    if not fail_title or fail_title in ['-', '_', '...']:
                                        fail_title = f"Chương {current_chap}"

                                    safe_err_url = ""
                                    try:
                                        safe_err_url = driver.current_url or ""
                                    except Exception:
                                        pass
                                    fail_chap_url, fail_menu_url = self.resolve_chapter_url(current_chap, fallback_url=safe_err_url or current_url, driver=driver)
                                    saved_fail_file = self.write_failed_chapter_output(
                                        directory, current_chap, fail_title, cur_st.get('reason'), fail_chap_url or safe_err_url or current_url,
                                        overwrite_mode=overwrite_mode, out_format=out_format, cleared_files=cleared_files, start_chap=start_chap
                                    )
                                    if saved_fail_file:
                                        self.log(f"   💾 ĐÃ GHI CHƯƠNG LỖI CÓ ĐÁNH DẤU VÀO: {saved_fail_file}")
                                        if fail_chap_url or fail_menu_url:
                                            self.log(f"   🔗 Link chương bị lỗi đã lưu: {fail_chap_url or fail_menu_url}")
                                        if hasattr(self, 'last_saved_chap') and self.last_saved_chap is not None:
                                            current_chap = self.last_saved_chap

                                    # Cập nhật danh sách chương nhạy cảm nếu dính lỗi nhạy cảm
                                    if is_sensitive and current_chap not in sensitive_error_chapters:
                                        sensitive_error_chapters.append(current_chap)

                                    # KIỂM TRA QUY TẮC DỪNG: Nếu gặp quá 2 lần (tổng cộng từ lần thứ 3 trở đi)
                                    if is_sensitive and len(sensitive_error_chapters) > 2:
                                        chaps_str = ", ".join(f"Chương {c}" for c in sensitive_error_chapters)
                                        self.log(f"\n🛑 PHÁT HIỆN LỖI NỘI DUNG NHẠY CẢM QUÁ 2 LẦN!")
                                        self.log(f"   👉 Tổng cộng đã có {len(sensitive_error_chapters)} chương bị khóa nhạy cảm ({chaps_str}).")
                                        self.log(f"⛔ DỪNG CÀO HOÀN TOÀN THEO YÊU CẦU ĐỂ BẠN KIỂM TRA LẠI BỘ TRUYỆN TRÊN WEB!")
                                        self.is_stopped = True
                                        self.pause_event.set()
                                        self.safe_emit_run_on_main(lambda: (
                                            self.start_btn.setEnabled(True),
                                            self.pause_btn.setEnabled(False),
                                            self.stop_btn.setEnabled(False)
                                        ))
                                        break

                                    if is_sensitive:
                                        self.log(f"   ℹ️ Đã ghi nhận {len(sensitive_error_chapters)}/2 chương bị lỗi nội dung nhạy cảm. Tiếp tục cào sang Chương {current_chap + 1}...")
                                    else:
                                        self.log(f"   👉 Tự động tạo file riêng cảnh báo lỗi cho Chương {current_chap} và tiếp tục cào chương tiếp theo...")

                                    # Cập nhật stv_last_read_info & chuyển tiếp sang chương sau
                                    cur_cid_val = ""
                                    try:
                                        cur_cid_val = driver.execute_script("return window.currentid || '';")
                                        if not cur_cid_val:
                                            m_cid = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url)
                                            if m_cid: cur_cid_val = m_cid.group(1)
                                    except Exception:
                                        pass
                                    self.stv_last_read_info = {
                                        "title": fail_title,
                                        "sample": f"Lỗi tải chương {cur_st.get('reason')}",
                                        "chap_num": current_chap,
                                        "cid": str(cur_cid_val) if cur_cid_val else str(current_chap)
                                    }
                                    if cur_cid_val:
                                        visited_cids.add(str(cur_cid_val))
                                    norm_u = driver.current_url.split('?')[0].split('#')[0].rstrip('/')
                                    visited_urls.add(norm_u)

                                    self.log(f"   👉 Tự động chuyển tiếp sang cào Chương {current_chap + 1}...")
                                    success = True
                                    break

                            if fail_status == 'loading' and getattr(self, 'stv_canonical_chapters', None):
                                _cur_cid_chk = ""
                                try:
                                    _cur_cid_chk = str(driver.execute_script("return window.currentid || '';") or '').strip()
                                    if not _cur_cid_chk:
                                        _m_c = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url or '')
                                        if _m_c: _cur_cid_chk = _m_c.group(1)
                                except Exception:
                                    pass
                                _canon_chk = None
                                if _cur_cid_chk:
                                    _canon_chk = next((it for it in self.stv_canonical_chapters if str(it.get('cid', '')).strip() == _cur_cid_chk), None)
                                if not _canon_chk and current_chap is not None:
                                    _canon_chk = self.find_canonical_chapter(current_chap)
                                if _canon_chk and (_canon_chk.get('is_vip') or _canon_chk.get('is_locked')):
                                    fail_status = 'stv_load_failed'
                                    fail_reason = 'Chương VIP đã bị khóa / chưa được mở khóa trên nguồn'
                                    chap_status['status'] = 'stv_load_failed'
                                    chap_status['is_permanent'] = True
                                    chap_status['reason'] = fail_reason

                            max_f5_retries = 0 if ((fail_status == 'stale' and chap_status.get('visited_cid')) or chap_status.get('is_permanent')) else 3
                            server_fixed = False
                            try:
                                if driver: driver.set_page_load_timeout(20)
                            except: pass

                            for f5_attempt in range(1, max_f5_retries + 1):
                                if getattr(self, "is_stopped", False): break
                                self.pause_event.wait()

                                # Kiểm tra xem có tab mới tự động mở khi F5 không
                                has_tab, closed_tabs, is_pw_f5 = self.check_and_close_extra_tabs(driver)
                                if has_tab and is_pw_f5:
                                    self._paywall_detected = True
                                    break

                                wait_time = random.uniform(3.2, 4.5)
                                if fail_status == 'captcha':
                                    self.log(f"🛡️ Chương {current_chap} yêu cầu Captcha -> Đang F5 lần {f5_attempt}/{max_f5_retries} (giãn cách {wait_time:.1f}s)...")
                                elif fail_status == 'error_4002':
                                    wait_time = [4.5, 9.0, 16.0][min(f5_attempt - 1, 2)] + random.uniform(0.5, 2.0)
                                    self.log(f"🔄 Chương {current_chap} gặp lỗi máy chủ 4002 -> Đang F5 lần {f5_attempt}/{max_f5_retries} (giãn cách thích ứng {wait_time:.1f}s)...")
                                    try:
                                        self.trigger_stv_rescan(driver)
                                    except Exception:
                                        pass
                                cur_chk = self.get_stv_chapter_status(driver, current_chap=current_chap)
                                is_stv_failed_now = (fail_status == 'stv_load_failed') or (cur_chk.get('status') == 'stv_load_failed')
                                if is_stv_failed_now:
                                    self.log(f"🔄 Chương {current_chap} gặp lỗi tải từ nguồn -> Đang kích hoạt Rescan & xóa cache STV (lần {f5_attempt}/{max_f5_retries})...")
                                    self.trigger_stv_rescan(driver)
                                    time.sleep(3.5)

                                time.sleep(wait_time)
                                try:
                                    driver.refresh()
                                except Exception:
                                    try:
                                        driver.execute_script("window.stop(); location.reload();")
                                    except: pass
                                
                                self.wait_for_page(2.5)
                                # Sau khi ấn F5, web có xác suất tự động tick vào ô Cloudflare Turnstile và mở nội dung, hoặc ta hỗ trợ click
                                self.try_solve_stv_captcha(driver)

                                try:
                                    from selenium.webdriver.support.ui import WebDriverWait
                                    def f5_ready_check(d):
                                        try:
                                            try_click_load(d)
                                            return self.is_stv_chapter_ready(d, current_chap=current_chap)
                                        except:
                                            return False
                                    WebDriverWait(driver, 12).until(f5_ready_check)
                                    server_fixed = True
                                    self.log(f"   ✅ Đã tải xong nội dung Chương {current_chap} sau lần F5 thứ {f5_attempt}!")
                                    break
                                except Exception:
                                    if self.try_solve_stv_captcha(driver) and self.is_stv_chapter_ready(driver, current_chap=current_chap):
                                        server_fixed = True
                                        self.log(f"   ✅ Đã vượt qua Captcha và tải xong Chương {current_chap} sau lần F5 thứ {f5_attempt}!")
                                        break
                                    cur_st = self.get_stv_chapter_status(driver, current_chap=current_chap)
                                    self.log(f"   ❌ Lần F5 thứ {f5_attempt}/{max_f5_retries} chưa hiện nội dung ({cur_st.get('reason', 'Chưa xong')}).")

                            try:
                                if driver: driver.set_page_load_timeout(60)
                            except: pass

                            if getattr(self, '_paywall_detected', False):
                                pw_url, pw_menu = self.resolve_chapter_url(current_chap, fallback_url=current_url, driver=driver)
                                self.log(f"\n🛑 [DỪNG CÀO]: Phát hiện yêu cầu nạp điểm SFPoint trong lúc F5 Chương {current_chap}. Đã dừng cào!")
                                if pw_url or pw_menu:
                                    self.log(f"   🔗 Link chương bị lỗi: {pw_url or pw_menu}")
                                self._extra_tab_closed = False
                                self._paywall_detected = False
                                self.is_stopped = True
                                self.pause_event.set()
                                self.safe_emit_run_on_main(lambda: (
                                    self.set_scraping_ui_state(False),
                                    self.pause_btn.setEnabled(False),
                                    self.stop_btn.setEnabled(False) if hasattr(self, 'stop_btn') else None,
                                    self.refresh_btn.setEnabled(True)
                                ))
                                break

                            if not server_fixed:
                                cur_st = self.get_stv_chapter_status(driver, current_chap=current_chap)
                                # KIỂM TRA LỖI NGUỒN TẢI THẤT BẠI
                                is_failed_source = (cur_st.get('status') == 'stv_load_failed') or (fail_status == 'stv_load_failed')
                                if is_failed_source:
                                    fail_msg = cur_st.get('reason') if cur_st.get('status') == 'stv_load_failed' else fail_reason
                                    r_lower = (fail_msg or '').lower()
                                    if any(kw in r_lower for kw in ['sfpoint', 'napsf', 'mua chương', 'không đủ sfpoint', 'nạp thêm để mua', 'chương vip']) or ('không đủ' in r_lower and 'nạp' in r_lower):
                                        pw_url, pw_menu = self.resolve_chapter_url(current_chap, fallback_url=current_url, driver=driver)
                                        self.log(f"\n🛑 [CHƯƠNG VIP KHÓA - CẦN NẠP SFPOINT]: {fail_msg}. Đã tắt tab và DỪNG CÀO HOÀN TOÀN NGAY LẬP TỨC!")
                                        if pw_url or pw_menu:
                                            self.log(f"   🔗 Link chương bị lỗi: {pw_url or pw_menu}")
                                        self.is_stopped = True
                                        self.pause_event.set()
                                        self.safe_emit_run_on_main(lambda: (
                                            self.set_scraping_ui_state(False),
                                            self.pause_btn.setEnabled(False),
                                            self.stop_btn.setEnabled(False) if hasattr(self, 'stop_btn') else None,
                                            self.refresh_btn.setEnabled(True)
                                        ))
                                        break

                                    reason_lower = (fail_msg or '').lower()
                                    is_sensitive = any(kw in reason_lower for kw in ['từ ngữ nhạy cảm', 'chờ tác giả chỉnh sửa']) or ('nhạy cảm' in reason_lower and 'chỉnh sửa' in reason_lower)
                                    is_locked_or_deleted = bool(cur_st.get('is_permanent') or chap_status.get('is_permanent')) or any(kw in reason_lower for kw in ['bị khóa', 'đã bị xóa', 'không tồn tại', 'chưa ra', 'kiểm duyệt', 'bị ẩn', 'chưa được mở khóa'])

                                    # Nếu là chương bị khóa / VIP / xóa từ nguồn (không phải nhạy cảm tạm thời) -> Dừng cào ngay
                                    if is_locked_or_deleted and not is_sensitive:
                                        self.log(f"\n🛑 [GẶP CHƯƠNG BỊ KHÓA / VIP - DỪNG CÀO] (Chương {current_chap}): {fail_msg}")
                                        if getattr(self, 'is_running_batch', False):
                                            self.log("   ⏭️ [Cào hàng loạt]: Dừng truyện hiện tại và tự động chuyển sang truyện tiếp theo...")
                                        else:
                                            self.is_stopped = True
                                            self.pause_event.set()
                                            self.safe_emit_run_on_main(lambda: (
                                                self.set_scraping_ui_state(False),
                                                self.pause_btn.setEnabled(False),
                                                self.stop_btn.setEnabled(False) if hasattr(self, 'stop_btn') else None,
                                                self.refresh_btn.setEnabled(True)
                                            ))
                                        break

                                    # CHỈ TỰ ĐỘNG BỎ QUA NẾU LÀ NỘI DUNG NHẠY CẢM (TỐI ĐA 2 CHƯƠNG)
                                    if is_sensitive:
                                        self.log(f"\n⚠️ CẢNH BÁO: Chương {current_chap} bị khóa nội dung từ nguồn ({fail_msg}).")
                                        cur_cid_val = ""
                                        try:
                                            cur_cid_val = driver.execute_script("return window.currentid || '';")
                                            if not cur_cid_val:
                                                m_cid = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url)
                                                if m_cid: cur_cid_val = m_cid.group(1)
                                        except Exception:
                                            pass

                                        fail_title = cur_st.get('title')
                                        if not fail_title or fail_title in ['-', '_', '...']:
                                            canon_list = getattr(self, 'stv_canonical_chapters', None)
                                            if canon_list and cur_cid_val:
                                                c_item = next((it for it in canon_list if str(it.get('cid', '')).strip() == str(cur_cid_val).strip()), None)
                                                if c_item and c_item.get('title'):
                                                    fail_title = c_item.get('title')
                                            if (not fail_title or fail_title in ['-', '_', '...']) and canon_list:
                                                cand = self.find_canonical_chapter(current_chap)
                                                if cand and cand.get('title'):
                                                    fail_title = cand.get('title')
                                        if not fail_title or fail_title in ['-', '_', '...']:
                                            fail_title = f"Chương {current_chap}"

                                        safe_err_url = ""
                                        try:
                                            safe_err_url = driver.current_url or ""
                                        except Exception:
                                            pass
                                        fail_chap_url, fail_menu_url = self.resolve_chapter_url(current_chap, fallback_url=safe_err_url or current_url, driver=driver)
                                        saved_fail_file = self.write_failed_chapter_output(
                                            directory, current_chap, fail_title, fail_msg, fail_chap_url or safe_err_url or current_url,
                                            overwrite_mode=overwrite_mode, out_format=out_format, cleared_files=cleared_files, start_chap=start_chap
                                        )
                                        if saved_fail_file:
                                            self.log(f"   💾 ĐÃ GHI CHƯƠNG LỖI CÓ ĐÁNH DẤU VÀO: {saved_fail_file}")
                                            if fail_chap_url or fail_menu_url:
                                                self.log(f"   🔗 Link chương bị lỗi đã lưu: {fail_chap_url or fail_menu_url}")
                                            if hasattr(self, 'last_saved_chap') and self.last_saved_chap is not None and self.last_saved_chap >= current_chap:
                                                current_chap = self.last_saved_chap

                                        if is_sensitive and current_chap not in sensitive_error_chapters:
                                            sensitive_error_chapters.append(current_chap)

                                        if is_sensitive and len(sensitive_error_chapters) > 2:
                                            chaps_str = ", ".join(f"Chương {c}" for c in sensitive_error_chapters)
                                            self.log(f"\n🛑 PHÁT HIỆN LỖI NỘI DUNG NHẠY CẢM QUÁ 2 LẦN!")
                                            self.log(f"   👉 Tổng cộng đã có {len(sensitive_error_chapters)} chương bị khóa nhạy cảm ({chaps_str}).")
                                            self.log(f"⛔ DỪNG CÀO HOÀN TOÀN THEO YÊU CẦU ĐỂ BẠN KIỂM TRA LẠI BỘ TRUYỆN TRÊN WEB!")
                                            self.is_stopped = True
                                            self.pause_event.set()
                                            self.safe_emit_run_on_main(lambda: (
                                                self.start_btn.setEnabled(True),
                                                self.pause_btn.setEnabled(False),
                                                self.stop_btn.setEnabled(False)
                                            ))
                                            break

                                        if is_sensitive:
                                            self.log(f"   ℹ️ Đã ghi nhận {len(sensitive_error_chapters)}/2 chương bị lỗi nội dung nhạy cảm. Tiếp tục cào sang Chương {current_chap + 1}...")
                                        else:
                                            self.log(f"   👉 Tự động tạo file riêng cảnh báo lỗi cho Chương {current_chap} và tiếp tục cào chương tiếp theo...")

                                        cur_cid_val = ""
                                        try:
                                            cur_cid_val = driver.execute_script("return window.currentid || '';")
                                            if not cur_cid_val:
                                                m_cid = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url)
                                                if m_cid: cur_cid_val = m_cid.group(1)
                                        except Exception:
                                            pass
                                        self.stv_last_read_info = {
                                            "title": fail_title,
                                            "sample": f"Lỗi tải chương {fail_msg}",
                                            "chap_num": current_chap,
                                            "cid": str(cur_cid_val) if cur_cid_val else str(current_chap)
                                        }
                                        if cur_cid_val:
                                            visited_cids.add(str(cur_cid_val))
                                        norm_u = driver.current_url.split('?')[0].split('#')[0].rstrip('/')
                                        visited_urls.add(norm_u)

                                        self.log(f"   👉 Tự động chuyển tiếp sang cào Chương {current_chap + 1}...")
                                        success = True
                                        break
                                    else:
                                        # LỖI TẢI TẠM THỜI (Tải chương thất bại / thử rescan) -> TUYỆT ĐỐI KHÔNG TỰ Ý BỎ QUA!
                                        self.log(f"\n⚠️ Chương {current_chap} máy chủ STV báo lỗi tải ({fail_msg}).")
                                        self.log(f"   🔒 KHÔNG tự ý bỏ qua chương. Chuyển sang cơ chế Tạm dừng để bạn kiểm tra / Rescan...")

                                # TỐI ƯU CỨU NGUY NGUỒN (LỚP 2): Nếu bị 'stv_load_failed' HOẶC 'error_4002' (Quá tải máy chủ STV):
                                # Tự động quay về Menu Mục Lục (TOC) để chọn và mở lại chương (mô phỏng thao tác ấn thủ công của độc giả)!
                                is_server_load_issue = (
                                    (fail_status in ['stv_load_failed', 'error_4002', 'loading']) or 
                                    (cur_st.get('status') in ['stv_load_failed', 'error_4002', 'loading']) or
                                    any(kw in str(cur_st.get('reason', '')).lower() for kw in ['tiêu đề đang nạp', 'đang tải', 'tải chương thất bại'])
                                )
                                if not server_fixed and is_server_load_issue:
                                    self.log(f"   📑 [TOC RESCUE]: Chương {current_chap} gặp lỗi ({cur_st.get('status') or fail_status}) sau các lần F5 -> Kích hoạt cơ chế Quay về Menu Mục Lục (TOC) để chọn và nạp lại chương...")
                                    canon_target = self.find_canonical_chapter(current_chap)
                                    reopened, current_url = self.reopen_chapter_from_menu(driver, current_chap, canon_target=canon_target)
                                    if reopened:
                                        try_click_load(driver)
                                        if self.is_stv_chapter_ready(driver, current_chap=current_chap):
                                            server_fixed = True
                                            self.log(f"   ✅ Đã nạp thành công Chương {current_chap} sau khi chọn lại từ Menu Mục Lục!")
                                        else:
                                            self.log(f"   🔄 Đã nạp lại từ Menu, đang kích hoạt Rescan chương...")
                                            self.trigger_stv_rescan(driver)
                                            self.wait_for_page(3.5)
                                            driver.refresh()
                                            self.wait_for_page(2.5)
                                            try_click_load(driver)
                                            if self.is_stv_chapter_ready(driver, current_chap=current_chap):
                                                server_fixed = True
                                                self.log(f"   ✅ Đã nạp thành công Chương {current_chap} sau khi chọn từ Menu và Rescan!")

                                # TỐI ƯU CHỐNG KẸT 1: Nếu bị 'too_short' sau 3 lần F5: Đây là chương ngắn thực tế
                                if cur_st.get('status') == 'too_short':
                                    self.log(f"   ℹ️ Phát hiện Chương {current_chap} có nội dung ngắn thực tế ({cur_st.get('reason')}). Cho phép trích xuất để tạo file riêng...")
                                    server_fixed = True

                                # TỐI ƯU CHỐNG KẸT 2: Nếu bị 'stale' (kẹt DOM cũ): Mở lại theo mục lục chuẩn hoặc điều hướng URL chuẩn
                                if not server_fixed and (fail_status == 'stale' or cur_st.get('status') == 'stale'):
                                    self.log(f"   🔄 Chương {current_chap} có dấu hiệu kẹt DOM cũ sau 3 lần F5 -> Kích hoạt cơ chế thoát kẹt mục lục chuẩn...")
                                    canon_target = self.find_canonical_chapter(current_chap)
                                    unv_first, unv_first_idx, unv_first_chap = self.find_first_unvisited_canonical(visited_cids)
                                    canon_list_st = getattr(self, 'stv_canonical_chapters', None) or []
                                    if unv_first and canon_target and canon_target in canon_list_st:
                                        if unv_first_idx < canon_list_st.index(canon_target):
                                            canon_target = unv_first
                                            if unv_first_chap is not None:
                                                current_chap = unv_first_chap
                                    elif unv_first and not canon_target:
                                        canon_target = unv_first
                                        if unv_first_chap is not None:
                                            current_chap = unv_first_chap
                                    if canon_target and canon_target.get('url'):
                                        target_u = canon_target['url']
                                        if not target_u.startswith('http'):
                                            import urllib.parse
                                            target_u = urllib.parse.urljoin(driver.current_url, target_u)
                                        self.log(f"   👉 Điều hướng trực tiếp URL chuẩn: {target_u}")
                                        current_url = target_u
                                        driver.get(target_u)
                                        self.wait_for_page(2.5)
                                        if self.is_stv_chapter_ready(driver, current_chap=current_chap):
                                            server_fixed = True
                                    
                                    if not server_fixed:
                                        toc_url = getattr(self, "stv_menu_url", None)
                                        if toc_url:
                                            try:
                                                driver.get(toc_url)
                                                self.wait_for_page(3.0)
                                                nav_ok, current_url = self.navigate_stv_chapter_from_menu(driver, current_chap, canon_target=canon_target)
                                                if nav_ok:
                                                    self.wait_for_page(2.0)
                                                    if self.is_stv_chapter_ready(driver, current_chap=current_chap):
                                                        server_fixed = True
                                            except Exception:
                                                pass

                                    # Nếu vẫn kẹt ở CID cũ đã cào trong visited_cids -> Chuyển thẳng tới chương chưa cào tiếp theo trong mục lục chuẩn
                                    if not server_fixed:
                                        c_cid = str(cur_st.get('visited_cid') or driver.execute_script("return window.currentid || '';") or '')
                                        if c_cid and c_cid in visited_cids:
                                            unv_entry, unv_idx_st, unv_chap = self.find_first_unvisited_canonical(visited_cids)
                                            if unv_entry and unv_entry.get('url'):
                                                u_t = unv_entry['url']
                                                if not u_t.startswith('http'):
                                                    import urllib.parse
                                                    u_t = urllib.parse.urljoin(driver.current_url, u_t)
                                                self.log(f"   👉 Trang hiện tại mang CID cũ ({c_cid}) đã cào trước đó -> Chuyển thẳng tới chương chưa cào: {unv_entry.get('title', '')} ({u_t})")
                                                current_url = u_t
                                                driver.get(u_t)
                                                self.wait_for_page(2.5)
                                                self.canon_cursor_idx = unv_idx_st
                                                if unv_chap is not None:
                                                    current_chap = unv_chap
                                                self.just_ajax_navigated = False
                                                retry_count = 0
                                                self._jumped_unvisited = True
                                                success = True
                                                break
                                            elif getattr(self, 'stv_canonical_chapters', None):
                                                self.log(f"   🏁 Trang hiện tại mang CID cũ ({c_cid}) và toàn bộ mục lục chuẩn đã cào xong -> HẾT TRUYỆN!")
                                                self._all_canon_done = True
                                                success = True
                                                break
                                            else:
                                                self.log(f"   👉 Trang hiện tại mang CID cũ ({c_cid}) đã cào trước đó. Tự động chuyển tiếp sang Chương {current_chap + 1}...")
                                                cur_cid_val = c_cid
                                                success = True
                                                break

                            if server_fixed:
                                html = driver.page_source
                                soup = BeautifulSoup(html, 'html.parser')
                                title_tag = soup.find(id='bookchapnameholder')
                                raw_title = title_tag.text.strip() if title_tag else ""
                                _sf_cid = ""
                                try:
                                    _sf_cid = str(driver.execute_script("return window.currentid || '';") or '')
                                    if not _sf_cid:
                                        _m_sf = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url)
                                        if _m_sf: _sf_cid = _m_sf.group(1)
                                except Exception:
                                    pass
                                title_text = self.get_canonical_chapter_title(current_chap, raw_title, cur_cid=_sf_cid)
                                content_container = soup.find('div', id='content-container')
                                content_block = (
                                    content_container.find('div', class_='contentbox') or
                                    content_container.find('div', id=re.compile(r'^cld-')) or
                                    content_container.find('div', id='maincontent') or
                                    content_container
                                ) if content_container else None
                                if not content_block:
                                    content_block = content_container or soup.find('body') or soup
                            else:
                                self.log(f"🛑 Sau {max_f5_retries} lần F5 Chương {current_chap} vẫn chưa mở ({fail_reason}). Tạm dừng 3-5 phút (kiểm tra tự động mỗi 10s/lần hoặc bấm '▶ TIẾP TỤC' sau khi vượt Captcha)...")
                                self.is_paused = True
                                self.pause_event.clear()
                                self.safe_emit_run_on_main(lambda: (
                                    self.pause_btn.setText("▶ TIẾP TỤC"),
                                    self.refresh_btn.setEnabled(True)
                                ))
                                self.auto_resume_after_pause(3, 5, driver=driver, current_chap=current_chap)
                                self.pause_event.wait()
                                if getattr(self, "is_stopped", False): break

                                self._chapter_confirmed_failed = False
                                if self.is_stv_chapter_ready(driver, current_chap=current_chap):
                                    server_fixed = True
                                    self.log(f"   ✅ Đã tải xong nội dung Chương {current_chap} sau khi tiếp tục!")
                                else:
                                    cur_st = self.get_stv_chapter_status(driver, current_chap=current_chap)
                                    fail_msg = cur_st.get('reason') or "Tải chương thất bại từ máy chủ STV"
                                    self.log(f"\n⚠️ CẢNH BÁO: Chương {current_chap} chưa hiển thị nội dung ({fail_msg}).")
                                    self.log(f"   🔒 KHÔNG tự ý bỏ qua chương để tránh mất nội dung truyện.")

                                    safe_driver_url = ""
                                    try:
                                        if driver:
                                            safe_driver_url = driver.current_url
                                    except Exception:
                                        pass

                                    try:
                                        user_res = self.prompt_user_on_chapter_failed(current_chap, fail_msg, safe_driver_url)
                                    except Exception as e_prompt:
                                        self.log(f"   ⚠️ Lỗi kích hoạt phản hồi: {e_prompt}")
                                        user_res = {"action": "defer", "content": ""}
                                    u_act = user_res.get("action", "retry")
                                    u_content = user_res.get("content", "").strip()

                                    if u_act == "defer":
                                        fail_title = cur_st.get('title', '').strip()
                                        if not fail_title or fail_title in ['-', '_', '...', 'đang tải']:
                                            canon_list = getattr(self, 'stv_canonical_chapters', None)
                                            if canon_list:
                                                cand = self.find_canonical_chapter(current_chap)
                                                if cand and cand.get('title'):
                                                    fail_title = cand.get('title')
                                        if not fail_title or fail_title in ['-', '_', '...']:
                                            fail_title = f"Chương {current_chap}"

                                        fail_chap_url, fail_menu_url = self.resolve_chapter_url(current_chap, fallback_url=safe_driver_url or current_url, driver=driver)
                                        saved_err_url = fail_chap_url or safe_driver_url or current_url or fail_menu_url
                                        self.log(f"   ⏳ [HOÃN CÀO]: Tạm hoãn Chương {current_chap} ('{fail_title}') vào Hàng Đợi Thử Lại (Pass 2 cuối ca)...")
                                        if not hasattr(self, 'deferred_retry_chapters'):
                                            self.deferred_retry_chapters = []
                                        self.deferred_retry_chapters.append({
                                            "chap_num": current_chap,
                                            "title": fail_title,
                                            "url": saved_err_url,
                                            "fail_msg": fail_msg,
                                            "directory": directory,
                                            "out_format": out_format
                                        })
                                        saved_fail_file = self.write_failed_chapter_output(
                                            directory, current_chap, fail_title, f"Tạm hoãn do quá tải STV (mã 4002): {fail_msg}", saved_err_url,
                                            overwrite_mode=overwrite_mode, out_format=out_format, cleared_files=cleared_files, start_chap=start_chap
                                        )
                                        if saved_fail_file:
                                            self.log(f"   💾 Đã ghi file tạm đánh dấu: {saved_fail_file}")
                                            if saved_err_url:
                                                self.log(f"   🔗 Link chương bị lỗi đã lưu: {saved_err_url}")
                                            if hasattr(self, 'last_saved_chap') and self.last_saved_chap is not None and self.last_saved_chap >= current_chap:
                                                current_chap = self.last_saved_chap

                                        target_next_chap = current_chap + 1
                                        self.log(f"   ⏩ [HOÃN CÀO THÀNH CÔNG]: Đang điều hướng chuyển sang Chương {target_next_chap} để đảm bảo tiến trình treo máy...")
                                        next_target = self.find_canonical_chapter(target_next_chap)
                                        nav_ok = False
                                        if next_target and next_target.get('url'):
                                            try:
                                                next_u = next_target['url']
                                                if not next_u.startswith('http'):
                                                    import urllib.parse
                                                    next_u = urllib.parse.urljoin(driver.current_url, next_u)
                                                driver.get(next_u)
                                                self.wait_for_page(2.0)
                                                current_url = driver.current_url
                                                self.just_ajax_navigated = False
                                                nav_ok = True
                                            except Exception:
                                                pass
                                        if not nav_ok:
                                            nav_ok, cur_u = self.navigate_stv_chapter_from_menu(driver, target_next_chap, canon_target=next_target)
                                            if nav_ok:
                                                current_url = cur_u
                                                self.just_ajax_navigated = False
                                        self._deferred_navigated = True
                                        success = True
                                        break
                                    elif u_act == "save" and u_content:
                                        fail_title = cur_st.get('title') or f"Chương {current_chap}"
                                        saved_file = self.write_output(
                                            directory, current_chap, fail_title, u_content,
                                            overwrite_mode=overwrite_mode, out_format=out_format,
                                            cleared_files=cleared_files, start_chap=start_chap
                                        )
                                        self.log(f"   💾 ĐÃ LƯU NỘI DUNG DÁN THỦ CÔNG: {saved_file} ({len(u_content)} ký tự)")
                                        success = True
                                        break
                                    elif u_act == "skip":
                                        fail_title = cur_st.get('title', '').strip()
                                        if not fail_title or fail_title in ['-', '_', '...', 'đang tải']:
                                            canon_list = getattr(self, 'stv_canonical_chapters', None)
                                            if canon_list:
                                                cand = self.find_canonical_chapter(current_chap)
                                                if cand and cand.get('title'):
                                                    fail_title = cand.get('title')
                                        if not fail_title or fail_title in ['-', '_', '...']:
                                            fail_title = f"Chương {current_chap}"

                                        self.log(f"   ⏩ Người dùng đã CHỦ ĐỘNG XÁC NHẬN BỎ QUA Chương {current_chap} ('{fail_title}')...")
                                        safe_err_url = ""
                                        try:
                                            safe_err_url = driver.current_url or ""
                                        except Exception:
                                            pass
                                        fail_chap_url, fail_menu_url = self.resolve_chapter_url(current_chap, fallback_url=safe_err_url or current_url, driver=driver)
                                        saved_fail_file = self.write_failed_chapter_output(
                                            directory, current_chap, fail_title, fail_msg, fail_chap_url or safe_err_url or current_url,
                                            overwrite_mode=overwrite_mode, out_format=out_format, cleared_files=cleared_files, start_chap=start_chap
                                        )
                                        if saved_fail_file:
                                            self.log(f"   💾 ĐÃ GHI CHƯƠNG LỖI CÓ ĐÁNH DẤU VÀO: {saved_fail_file}")
                                            if fail_chap_url or fail_menu_url:
                                                self.log(f"   🔗 Link chương bị lỗi đã lưu: {fail_chap_url or fail_menu_url}")
                                            if hasattr(self, 'last_saved_chap') and self.last_saved_chap is not None and self.last_saved_chap >= current_chap:
                                                current_chap = self.last_saved_chap

                                        target_next_chap = current_chap + 1
                                        self.log(f"   ⏩ [BỎ QUA THÀNH CÔNG]: Đang điều hướng chuyển sang Chương {target_next_chap} theo yêu cầu...")
                                        next_target = self.find_canonical_chapter(target_next_chap)
                                        nav_ok = False
                                        if next_target and next_target.get('url'):
                                            try:
                                                next_u = next_target['url']
                                                if not next_u.startswith('http'):
                                                    import urllib.parse
                                                    next_u = urllib.parse.urljoin(driver.current_url, next_u)
                                                driver.get(next_u)
                                                self.wait_for_page(2.0)
                                                current_url = driver.current_url
                                                self.just_ajax_navigated = False
                                                nav_ok = True
                                            except Exception:
                                                pass
                                        if not nav_ok:
                                            nav_ok, cur_u = self.navigate_stv_chapter_from_menu(driver, target_next_chap, canon_target=next_target)
                                            if nav_ok:
                                                current_url = cur_u
                                                self.just_ajax_navigated = False
                                        self._deferred_navigated = True
                                        success = True
                                        break
                                    elif u_act == "retry":
                                        self.log(f"   🔄 Người dùng chọn THỬ LẠI Chương {current_chap}. Đang gửi Rescan và tải lại...")
                                        self.trigger_stv_rescan(driver)
                                        time.sleep(3.5)
                                        driver.refresh()
                                        retry_count = 0
                                        continue
                                    elif u_act == "menu":
                                        self.log(f"   📑 Người dùng chọn VỀ MENU MỤC LỤC để mở lại Chương {current_chap}...")
                                        canon_target = self.find_canonical_chapter(current_chap)
                                        reopened, current_url = self.reopen_chapter_from_menu(driver, current_chap, canon_target=canon_target)
                                        retry_count = 0
                                        continue
                                    else:
                                        self.log(f"   ⏸️ Tiếp tục tạm dừng Chương {current_chap} để bạn kiểm tra web. Bấm '▶ TIẾP TỤC' khi sẵn sàng...")
                                        self.is_paused = True
                                        self.pause_event.clear()
                                        self.safe_emit_run_on_main(lambda: (
                                            self.pause_btn.setText("▶ TIẾP TỤC"),
                                            self.refresh_btn.setEnabled(True)
                                        ))
                                        self.auto_resume_after_pause(3, 5, driver=driver, current_chap=current_chap)
                                        self.pause_event.wait()
                                        if getattr(self, "is_stopped", False): break
                                        continue

                                if self.is_stv_chapter_ready(driver, current_chap=current_chap):
                                    self.just_ajax_navigated = True
                                    retry_count = 0
                                else:
                                    retry_count += 1
                                    if retry_count >= max_retries:
                                        cur_st = self.get_stv_chapter_status(driver, current_chap=current_chap)
                                        fail_msg = cur_st.get('reason') or "Không thể tải nội dung sau tối đa lần thử"
                                        self.log(f"\n⚠️ CẢNH BÁO: Chương {current_chap} đã thử {max_retries} chu kỳ nhưng chưa thể tải từ máy chủ STV ({fail_msg}).")
                                        self.log(f"   🔒 KHÔNG tự ý bỏ qua chương để tránh mất nội dung truyện.")

                                        safe_driver_url = ""
                                        try:
                                            if driver:
                                                safe_driver_url = driver.current_url
                                        except Exception:
                                            pass

                                        try:
                                            user_res = self.prompt_user_on_chapter_failed(current_chap, fail_msg, safe_driver_url)
                                        except Exception as e_prompt:
                                            self.log(f"   ⚠️ Lỗi kích hoạt phản hồi: {e_prompt}")
                                            user_res = {"action": "defer", "content": ""}
                                        u_act = user_res.get("action", "retry")
                                        u_content = user_res.get("content", "").strip()

                                        if u_act == "defer":
                                            fail_title = cur_st.get('title', '').strip()
                                            if not fail_title or fail_title in ['-', '_', '...', 'đang tải']:
                                                canon_list = getattr(self, 'stv_canonical_chapters', None)
                                                if canon_list:
                                                    cand = self.find_canonical_chapter(current_chap)
                                                    if cand and cand.get('title'):
                                                        fail_title = cand.get('title')
                                            if not fail_title or fail_title in ['-', '_', '...']:
                                                fail_title = f"Chương {current_chap}"

                                            fail_chap_url, fail_menu_url = self.resolve_chapter_url(current_chap, fallback_url=safe_driver_url or current_url, driver=driver)
                                            saved_err_url = fail_chap_url or safe_driver_url or current_url or fail_menu_url
                                            self.log(f"   ⏳ [HOÃN CÀO]: Tạm hoãn Chương {current_chap} ('{fail_title}') vào Hàng Đợi Thử Lại (Pass 2 cuối ca)...")
                                            if not hasattr(self, 'deferred_retry_chapters'):
                                                self.deferred_retry_chapters = []
                                            self.deferred_retry_chapters.append({
                                                "chap_num": current_chap,
                                                "title": fail_title,
                                                "url": saved_err_url,
                                                "fail_msg": fail_msg,
                                                "directory": directory,
                                                "out_format": out_format
                                            })
                                            saved_fail_file = self.write_failed_chapter_output(
                                                directory, current_chap, fail_title, f"Tạm hoãn do lỗi tải STV: {fail_msg}", saved_err_url,
                                                overwrite_mode=overwrite_mode, out_format=out_format, cleared_files=cleared_files, start_chap=start_chap
                                            )
                                            if saved_fail_file:
                                                self.log(f"   💾 Đã ghi file tạm đánh dấu: {saved_fail_file}")
                                                if saved_err_url:
                                                    self.log(f"   🔗 Link chương bị lỗi đã lưu: {saved_err_url}")
                                                if hasattr(self, 'last_saved_chap') and self.last_saved_chap is not None and self.last_saved_chap >= current_chap:
                                                    current_chap = self.last_saved_chap

                                            target_next_chap = current_chap + 1
                                            self.log(f"   ⏩ [HOÃN CÀO THÀNH CÔNG]: Đang điều hướng chuyển sang Chương {target_next_chap} để đảm bảo tiến trình treo máy...")
                                            next_target = self.find_canonical_chapter(target_next_chap)
                                            nav_ok = False
                                            if next_target and next_target.get('url'):
                                                try:
                                                    next_u = next_target['url']
                                                    if not next_u.startswith('http'):
                                                        import urllib.parse
                                                        next_u = urllib.parse.urljoin(driver.current_url, next_u)
                                                    driver.get(next_u)
                                                    self.wait_for_page(2.0)
                                                    current_url = driver.current_url
                                                    self.just_ajax_navigated = False
                                                    nav_ok = True
                                                except Exception:
                                                    pass
                                            if not nav_ok:
                                                nav_ok, cur_u = self.navigate_stv_chapter_from_menu(driver, target_next_chap, canon_target=next_target)
                                                if nav_ok:
                                                    current_url = cur_u
                                                    self.just_ajax_navigated = False
                                            self._deferred_navigated = True
                                            success = True
                                            break
                                        elif u_act == "save" and u_content:
                                            fail_title = cur_st.get('title') or f"Chương {current_chap}"
                                            saved_file = self.write_output(
                                                directory, current_chap, fail_title, u_content,
                                                overwrite_mode=overwrite_mode, out_format=out_format,
                                                cleared_files=cleared_files, start_chap=start_chap
                                            )
                                            self.log(f"   💾 ĐÃ LƯU NỘI DUNG DÁN THỦ CÔNG: {saved_file} ({len(u_content)} ký tự)")
                                            success = True
                                            break
                                        elif u_act == "skip":
                                            fail_title = cur_st.get('title', '').strip()
                                            if not fail_title or fail_title in ['-', '_', '...', 'đang tải']:
                                                canon_list = getattr(self, 'stv_canonical_chapters', None)
                                                if canon_list:
                                                    cand = self.find_canonical_chapter(current_chap)
                                                    if cand and cand.get('title'):
                                                        fail_title = cand.get('title')
                                            if not fail_title or fail_title in ['-', '_', '...']:
                                                fail_title = f"Chương {current_chap}"

                                            self.log(f"   ⏩ Người dùng đã CHỦ ĐỘNG XÁC NHẬN BỎ QUA Chương {current_chap} ('{fail_title}')...")
                                            fail_chap_url, fail_menu_url = self.resolve_chapter_url(current_chap, fallback_url=safe_driver_url or current_url, driver=driver)
                                            saved_err_url = fail_chap_url or safe_driver_url or current_url or fail_menu_url
                                            saved_fail_file = self.write_failed_chapter_output(
                                                directory, current_chap, fail_title, fail_msg, saved_err_url,
                                                overwrite_mode=overwrite_mode, out_format=out_format, cleared_files=cleared_files, start_chap=start_chap
                                            )
                                            if saved_fail_file:
                                                self.log(f"   💾 ĐÃ GHI CHƯƠNG LỖI CÓ ĐÁNH DẤU VÀO: {saved_fail_file}")
                                                if saved_err_url:
                                                    self.log(f"   🔗 Link chương bị lỗi đã lưu: {saved_err_url}")
                                                if hasattr(self, 'last_saved_chap') and self.last_saved_chap is not None and self.last_saved_chap >= current_chap:
                                                    current_chap = self.last_saved_chap

                                            target_next_chap = current_chap + 1
                                            self.log(f"   ⏩ [BỎ QUA THÀNH CÔNG]: Đang điều hướng chuyển sang Chương {target_next_chap} theo yêu cầu...")
                                            next_target = self.find_canonical_chapter(target_next_chap)
                                            nav_ok = False
                                            if next_target and next_target.get('url'):
                                                try:
                                                    next_u = next_target['url']
                                                    if not next_u.startswith('http'):
                                                        import urllib.parse
                                                        next_u = urllib.parse.urljoin(driver.current_url, next_u)
                                                    driver.get(next_u)
                                                    self.wait_for_page(2.0)
                                                    current_url = driver.current_url
                                                    self.just_ajax_navigated = False
                                                    nav_ok = True
                                                except Exception:
                                                    pass
                                            if not nav_ok:
                                                nav_ok, cur_u = self.navigate_stv_chapter_from_menu(driver, target_next_chap, canon_target=next_target)
                                                if nav_ok:
                                                    current_url = cur_u
                                                    self.just_ajax_navigated = False
                                            self._deferred_navigated = True
                                            success = True
                                            break
                                        elif u_act == "retry":
                                            self.log(f"   🔄 Người dùng chọn THỬ LẠI Chương {current_chap}. Đang gửi Rescan và nạp lại...")
                                            self.trigger_stv_rescan(driver)
                                            time.sleep(3.5)
                                            driver.refresh()
                                            retry_count = 0
                                            continue
                                        elif u_act == "menu":
                                            self.log(f"   📑 Người dùng chọn VỀ MENU MỤC LỤC để mở lại Chương {current_chap}...")
                                            canon_target = self.find_canonical_chapter(current_chap)
                                            reopened, current_url = self.reopen_chapter_from_menu(driver, current_chap, canon_target=canon_target)
                                            retry_count = 0
                                            continue
                                        else:
                                            self.log(f"   ⏸️ Tiếp tục tạm dừng Chương {current_chap} để bạn kiểm tra web. Bấm '▶ TIẾP TỤC' khi sẵn sàng...")
                                            self.is_paused = True
                                            self.pause_event.clear()
                                            self.safe_emit_run_on_main(lambda: (
                                                self.pause_btn.setText("▶ TIẾP TỤC"),
                                                self.refresh_btn.setEnabled(True)
                                            ))
                                            self.auto_resume_after_pause(3, 5, driver=driver, current_chap=current_chap)
                                            self.pause_event.wait()
                                            if getattr(self, "is_stopped", False): break
                                            retry_count = 0
                                            continue
                                continue

                    # --- XỬ LÝ VĂN BẢN ĐẶC THÙ TỪNG NGUỒN VÀ TRIỆT TIÊU BẪY CHỐNG CÀO CỦA STV ---
                    for tag in content_block(['script', 'style', 'nav', 'article', 'iframe', 'ins', 'button', 'noscript']):
                        tag.decompose()

                    # 1. TRIỆT TIÊU BẪY TÀNG HÌNH HONEY-TRAP (ielement, [hd], [tag], [hidden], style font-size:1px, color:transparent...)
                    for decoy in content_block.find_all(True):
                        if not decoy or not decoy.name:
                            continue
                        if decoy.has_attr('hd') or decoy.has_attr('tag') or decoy.has_attr('hidden'):
                            decoy.decompose()
                            continue
                        c_list = decoy.get('class') or []
                        if any(c in ['ielement', 'hidden-text', 'decoy', 'noise'] for c in c_list):
                            decoy.decompose()
                            continue
                        st_val = (decoy.get('style') or '').lower().replace(' ', '')
                        if ('font-size:1px' in st_val or 'font-size:0' in st_val or 
                            'color:transparent' in st_val or 'rgba(0,0,0,0)' in st_val or
                            'display:none' in st_val or 'visibility:hidden' in st_val or
                            'opacity:0' in st_val or 'width:1px;overflow:hidden' in st_val):
                            decoy.decompose()
                            continue

                    # 2. Giữ lại thông tin ảnh minh họa trước khi lọc
                    has_illustrations = False
                    for img in content_block.find_all('img'):
                        has_illustrations = True
                        img_alt = (img.get('alt') or img.get('title') or '').strip()
                        desc = img_alt if img_alt else "Tranh minh họa"
                        img.replace_with(f"\n[Ảnh minh họa: {desc}]\n")

                    # 3. Xóa ảnh minh họa Fanqie .volumePicture và khối quảng cáo .ad_content (69shu/Biquge)
                    for junk in content_block.select('.volumePicture, .ad_content, a[href*="uukanshu"], a[href*="aikanshu"], a[href*="69shu"], a[href*="biquge"]'):
                        junk.decompose()
                    # 4. Xóa các thẻ <a> chứa link rác
                    for a_tag in content_block.find_all('a'):
                        a_txt = a_tag.get_text(strip=True).lower()
                        if 'http' in a_txt or 'www.' in a_txt or '.com' in a_txt or 'nhấp vào' in a_txt or 'nội dung không đầy đủ' in a_txt:
                            a_tag.decompose()
                        else:
                            a_tag.unwrap()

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
                    # Thay thế ký hiệu ngắt nhịp _i_ của Fanqie thành ~ (theo Phần 3.1 báo cáo)
                    raw_text = raw_text.replace("_i_", "~")
                    # Loại bỏ URL rác còn sót trong văn bản (69shu, biquge, uukanshu...)
                    raw_text = re.sub(r'https?://\S+|www\.\S+', '', raw_text)
                    # Loại bỏ chuỗi đóng dấu bản quyền / watermark chống cào của STV
                    raw_text = re.sub(r'Truyện được (?:đăng|dịch) tại\s+\S+', '', raw_text, flags=re.IGNORECASE)
                    raw_text = re.sub(r'Đọc truyện tại\s+\S+', '', raw_text, flags=re.IGNORECASE)
                    raw_text = re.sub(r'Đọc trên web để có chất lượng dịch cao và ủng hộ website\.?', '', raw_text, flags=re.IGNORECASE)
                    
                    lines = []
                    for line in raw_text.split('\n'):
                        clean_line = " ".join(line.split())
                        if clean_line:
                            lower_l = clean_line.lower()
                            if "nội dung không đầy đủ? nhấp vào đây" in lower_l or "nhấp vào để tải chương" in lower_l:
                                continue
                            lines.append(clean_line)
                    
                    cleaned_lines = self.clean_chapter_header(lines, title_text)
                    content = "\n\n".join(cleaned_lines)
                    
                    # Giải mã font chữ chống cào PUA (Faloo / STV font)
                    content = decode_sangtacviet_font(driver, content, logger=self.log)
                    title_text = decode_sangtacviet_font(driver, title_text, logger=None)
                    
                    len_c = len(content.strip())

                    # --- KIỂM TRA ĐỐI SOÁT MỤC LỤC & SỐ CHƯƠNG VỚI FILE (TOC VALIDATION) ---
                    # Nếu sau khi ấn next không ra chương hoặc chưa load kịp, sai so với lúc đầu quét hoặc số chương không trùng với file
                    is_toc_mismatch = False
                    mismatch_msg = ""
                    canon_list = None if getattr(self, '_active_lap_ho_chap', None) else getattr(self, 'stv_canonical_chapters', None)
                    if canon_list and current_chap is not None and current_chap > len(canon_list):
                        try:
                            tgt_h = (self.target_source_identity or {}).get('host')
                            tgt_b = (self.target_source_identity or {}).get('bookid')
                            tgt_s = (self.target_source_identity or {}).get('subid', '1')
                            if tgt_h and tgt_b:
                                fresh_toc = self.get_stv_canonical_chapters(driver, tgt_h, tgt_b, tgt_s)
                                if fresh_toc and len(fresh_toc) > len(canon_list):
                                    old_len = len(canon_list)
                                    self.stv_canonical_chapters = fresh_toc
                                    canon_list = fresh_toc
                                    self.log(f"📚 [MỤC LỤC TỰ ĐỘNG CẬP NHẬT]: Đã nạp thêm {len(fresh_toc) - old_len} chương mới (Tổng: {len(fresh_toc)} chương)!")
                        except Exception:
                            pass
                    canon_target = self.find_canonical_chapter(current_chap)

                    cur_cid_val = ""
                    try:
                        cur_cid_val = str(driver.execute_script("return window.currentid || '';") or '')
                        if not cur_cid_val:
                            m_cid = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url)
                            if m_cid: cur_cid_val = m_cid.group(1)
                    except Exception:
                        pass

                    # 1. Kiểm tra CID nếu trang hiện tại mang CID cũ đã cào trước đó (chống Loopback)
                    if cur_cid_val and cur_cid_val in visited_cids:
                        unvisited_entry = None
                        if canon_list:
                            for item in canon_list:
                                it_cid = str(item.get('cid', '')).strip()
                                if it_cid and it_cid not in visited_cids:
                                    unvisited_entry = item
                                    break

                        if canon_list and not unvisited_entry:
                            self.log(f"\n╔═════════════════════════════════════════════════════════════════════════════════════════╗")
                            self.log(f"║ 🏁 [XÁC NHẬN HOÀN THÀNH]:                                                                ║")
                            self.log(f"║    Trang hiện tại mang CID {cur_cid_val} đã cào, và toàn bộ {len(canon_list)} chương trong mục lục chuẩn đã cào xong!║")
                            self.log(f"║    => KẾT LUẬN: HẾT TRUYỆN!                                                             ║")
                            self.log(f"╚═════════════════════════════════════════════════════════════════════════════════════════╝")
                            if is_crawling_next:
                                directory = self.check_and_apply_completion_rename(driver, directory, last_title=getattr(self, 'last_saved_title', '') or title_text, is_crawling_next=True)
                            else:
                                self.log("ℹ️ Chế độ 'Cào từ đầu' -> Bỏ qua đối soát đổi tên thư mục và banner hoàn thành.")
                            break
                        elif canon_list and unvisited_entry:
                            u_target = unvisited_entry.get('url')
                            target_title = unvisited_entry.get('title', '')
                            target_idx = canon_list.index(unvisited_entry) if unvisited_entry in canon_list else -1
                            self.log(f"   ⚠️ Trang hiện tại mang CID cũ ({cur_cid_val}) -> Tự động chuyển tiếp đến chương chưa cào: {target_title} ({u_target})")
                            if u_target:
                                if not u_target.startswith('http'):
                                    import urllib.parse
                                    u_target = urllib.parse.urljoin(driver.current_url, u_target)
                                current_url = u_target
                                driver.get(u_target)
                                self.wait_for_page(2.5)
                                if target_idx != -1:
                                    force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
                                    has_ch0 = (canon_list[0].get('chap_num') == 0) and (not force_seq or getattr(self, '_has_ch0_on_disk', False))
                                    if force_seq:
                                        current_chap = target_idx if has_ch0 else (target_idx + 1)
                                    else:
                                        t_num = canon_list[target_idx].get('chap_num')
                                        if t_num is None:
                                            org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
                                            t_num = org.extract_main_number(target_title)
                                        current_chap = t_num if t_num is not None else (target_idx if has_ch0 else (target_idx + 1))
                                retry_count = 0
                                continue
                        else:
                            is_toc_mismatch = True
                            mismatch_msg = f"Trang hiện tại mang CID cũ ({cur_cid_val}) đã cào trước đó"
                    
# 2. Đối soát với Mục Lục Chuẩn (nếu có)
                    elif canon_list:
                        cur_canon_idx = -1
                        if cur_cid_val and cur_cid_val not in ['0', '1']:
                            cur_canon_idx = next((i for i, it in enumerate(canon_list) if str(it.get('cid', '')).strip() == cur_cid_val), -1)

                        force_seq_toc = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
                        has_ch0 = (canon_list[0].get('chap_num') == 0) and (not force_seq_toc or getattr(self, '_has_ch0_on_disk', False)) if len(canon_list) > 0 else False
                        exp_idx = -1
                        if canon_target and canon_target in canon_list:
                            exp_idx = canon_list.index(canon_target)
                        elif 0 <= (current_chap if has_ch0 else (current_chap - 1)) < len(canon_list):
                            exp_idx = current_chap if has_ch0 else (current_chap - 1)

                        first_unvisited_idx = next(
                            (i for i, it in enumerate(canon_list) 
                             if str(it.get('cid', '')).strip() and str(it.get('cid', '')).strip() not in ('0', '1') and str(it.get('cid', '')).strip() not in visited_cids), 
                            -1
                        )
                        target_idx = exp_idx if exp_idx != -1 else first_unvisited_idx

                        if cur_canon_idx != -1 and target_idx != -1:
                            if cur_canon_idx == target_idx or cur_canon_idx == exp_idx or cur_canon_idx == first_unvisited_idx:
                                is_toc_mismatch = False
                                # Tự động đồng bộ current_chap theo vị trí chương thực tế
                                force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
                                if force_seq:
                                    current_chap = cur_canon_idx if has_ch0 else (cur_canon_idx + 1)
                                else:
                                    org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
                                    dom_num = org.extract_main_number(raw_title if raw_title else title_text)
                                    act_num = canon_list[cur_canon_idx].get('chap_num')
                                    if dom_num is not None:
                                        if current_chap > 10 and dom_num <= 3:
                                            self.log(f"   📚 [PHÁT HIỆN CHUYỂN QUYỂN / PHẦN MỚI]: DOM mang số Chương {dom_num} sau khi đã cào đến Chương {current_chap} -> Tự động kích hoạt 'Ép số chương tuần tự' đếm tiếp!")
                                            if hasattr(self, 'force_sequence_var') and self.force_sequence_var:
                                                try:
                                                    self.force_sequence_var.set(True)
                                                except Exception:
                                                    pass
                                            if hasattr(self, 'chapter_organizer') and self.chapter_organizer:
                                                self.chapter_organizer.force_sequence = True
                                            current_chap = max(current_chap + 1, cur_canon_idx if has_ch0 else (cur_canon_idx + 1))
                                        else:
                                            current_chap = dom_num
                                    elif act_num is not None:
                                        if current_chap > 10 and act_num <= 3:
                                            self.log(f"   📚 [PHÁT HIỆN CHUYỂN QUYỂN / PHẦN MỚI]: Mục lục mang số Chương {act_num} sau khi đã cào đến Chương {current_chap} -> Tự động kích hoạt 'Ép số chương tuần tự' đếm tiếp!")
                                            if hasattr(self, 'force_sequence_var') and self.force_sequence_var:
                                                try:
                                                    self.force_sequence_var.set(True)
                                                except Exception:
                                                    pass
                                            if hasattr(self, 'chapter_organizer') and self.chapter_organizer:
                                                self.chapter_organizer.force_sequence = True
                                            current_chap = max(current_chap + 1, cur_canon_idx if has_ch0 else (cur_canon_idx + 1))
                                        else:
                                            current_chap = act_num
                                    else:
                                        current_chap = cur_canon_idx if has_ch0 else (cur_canon_idx + 1)
                            elif cur_canon_idx > target_idx:
                                is_toc_mismatch = True
                                skipped_t = canon_list[target_idx].get('title', f'Chương #{target_idx + 1}')
                                cur_t = canon_list[cur_canon_idx].get('title', f'Chương #{cur_canon_idx + 1}')
                                mismatch_msg = f"Trang hiện tại bị NHẢY CÓC sang Chương #{cur_canon_idx + 1} ('{cur_t}'), bỏ qua Chương #{target_idx + 1} ('{skipped_t}') chưa cào!"
                            elif cur_canon_idx < target_idx:
                                if cur_cid_val and cur_cid_val in visited_cids:
                                    is_toc_mismatch = True
                                    mismatch_msg = f"Trang hiện tại mang CID cũ ({cur_cid_val}) đã cào trước đó"
                                else:
                                    # CID chưa từng cào (do truyện có chương trùng số hoặc phụ lục) -> Chương hợp lệ!
                                    is_toc_mismatch = False
                                    force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
                                    if force_seq:
                                        current_chap = cur_canon_idx if has_ch0 else (cur_canon_idx + 1)
                                    else:
                                        org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
                                        dom_num = org.extract_main_number(raw_title if raw_title else title_text)
                                        act_num = canon_list[cur_canon_idx].get('chap_num')
                                        if dom_num is not None:
                                            if current_chap > 10 and dom_num <= 3:
                                                self.log(f"   📚 [PHÁT HIỆN CHUYỂN QUYỂN / PHẦN MỚI]: DOM mang số Chương {dom_num} sau khi đã cào đến Chương {current_chap} -> Tự động kích hoạt 'Ép số chương tuần tự' đếm tiếp!")
                                                if hasattr(self, 'force_sequence_var') and self.force_sequence_var:
                                                    try:
                                                        self.force_sequence_var.set(True)
                                                    except Exception:
                                                        pass
                                                if hasattr(self, 'chapter_organizer') and self.chapter_organizer:
                                                    self.chapter_organizer.force_sequence = True
                                                current_chap = cur_canon_idx if has_ch0 else (cur_canon_idx + 1)
                                            else:
                                                current_chap = dom_num
                                        elif act_num is not None:
                                            if current_chap > 10 and act_num <= 3:
                                                self.log(f"   📚 [PHÁT HIỆN CHUYỂN QUYỂN / PHẦN MỚI]: Mục lục mang số Chương {act_num} sau khi đã cào đến Chương {current_chap} -> Tự động kích hoạt 'Ép số chương tuần tự' đếm tiếp!")
                                                if hasattr(self, 'force_sequence_var') and self.force_sequence_var:
                                                    try:
                                                        self.force_sequence_var.set(True)
                                                    except Exception:
                                                        pass
                                                if hasattr(self, 'chapter_organizer') and self.chapter_organizer:
                                                    self.chapter_organizer.force_sequence = True
                                                current_chap = cur_canon_idx if has_ch0 else (cur_canon_idx + 1)
                                            else:
                                                current_chap = act_num
                                        else:
                                            current_chap = cur_canon_idx if has_ch0 else (cur_canon_idx + 1)

                    # 3. Đối soát tiêu đề DOM (Khi không có mục lục chuẩn)
                    if not is_toc_mismatch and not canon_list:
                        org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
                        dom_chap_num = org.extract_main_number(raw_title if raw_title else title_text)
                        force_seq = getattr(self.chapter_organizer, 'force_sequence', False)
                        auto_part = getattr(self.chapter_organizer, 'auto_part', False)

                        if dom_chap_num is not None and current_chap > 0:
                            is_part_reset = (dom_chap_num <= 3 and current_chap > 10)
                            if is_part_reset:
                                self.log(f"   📚 [PHÁT HIỆN CHUYỂN QUYỂN / PHẦN MỚI]: Tiêu đề DOM là Chương {dom_chap_num} sau khi đã cào đến Chương {current_chap} -> Tự động kích hoạt 'Ép số chương tuần tự' đếm tiếp!")
                                if hasattr(self, 'force_sequence_var') and self.force_sequence_var:
                                    try:
                                        self.force_sequence_var.set(True)
                                    except Exception:
                                        pass
                                if hasattr(self, 'chapter_organizer') and self.chapter_organizer:
                                    self.chapter_organizer.force_sequence = True
                                current_chap = current_chap + 1
                            elif not force_seq:
                                if abs(dom_chap_num - current_chap) >= 2:
                                    is_toc_mismatch = True
                                    mismatch_msg = f"Số chương trong tiêu đề DOM ({dom_chap_num} - '{raw_title}') lệch so với Chương {current_chap}"
                                elif dom_chap_num < current_chap - 1:
                                    is_toc_mismatch = True
                                    mismatch_msg = f"Số chương tiêu đề ({dom_chap_num}) bị thụt lùi so với tiến trình cào (Chương {current_chap})"

                    if is_toc_mismatch:
                        self.log(f"⚠️ PHÁT HIỆN LỆCH CHƯƠNG SO VỚI MỤC LỤC: {mismatch_msg}!")
                        recovered = False

                        # 1. Thử điều hướng trực tiếp bằng URL chuẩn của canon_target
                        if canon_target and canon_target.get('url'):
                            target_u = canon_target['url']
                            if not target_u.startswith('http'):
                                import urllib.parse
                                target_u = urllib.parse.urljoin(driver.current_url, target_u)
                            self.log(f"   👉 Điều hướng trực tiếp URL chuẩn của Chương {current_chap}: {target_u}")
                            current_url = target_u
                            try:
                                driver.get(target_u)
                                self.wait_for_page(2.5)
                                if self.is_stv_chapter_ready(driver, current_chap=current_chap):
                                    recovered = True
                                    self.log(f"   ✅ Đã vào đúng Chương {current_chap} theo URL chuẩn!")
                            except Exception as e_direct:
                                self.log(f"   ⚠️ Lỗi điều hướng trực tiếp: {e_direct}")

                        # 2. Thử quay về Menu Mục Lục (TOC)
                        if not recovered:
                            self.log(f"🔄 Đang trở lại Menu Mục Lục (TOC) để vào lại đúng Chương {current_chap}...")
                            toc_url = getattr(self, "stv_menu_url", None)
                            if not toc_url:
                                try:
                                    center_btn = driver.find_element(By.ID, "navcenterbot")
                                    toc_url = center_btn.get_attribute("href")
                                except Exception:
                                    pass
                            if toc_url:
                                try:
                                    driver.get(toc_url)
                                    self.wait_for_page(3.0)
                                    nav_ok, current_url = self.navigate_stv_chapter_from_menu(driver, current_chap, canon_target=canon_target)
                                    if nav_ok:
                                        self.wait_for_page(2.0)
                                        if self.is_stv_chapter_ready(driver, current_chap=current_chap):
                                            recovered = True
                                            self.log(f"   ✅ Đã nạp lại đúng Chương {current_chap} từ Menu TOC!")
                                except Exception as e_toc_fix:
                                    self.log(f"   ⚠️ Lỗi quay về Menu nạp lại: {e_toc_fix}")

                        if recovered:
                            retry_count = 0
                            continue
                        else:
                            # TUYỆT ĐỐI KHÔNG ĐƯỢC LƯU NỘI DUNG SAI VÀO FILE!
                            self.log(f"🛑 CẢNH BÁO: Không thể tải đúng nội dung Chương {current_chap}. ĐỂ TRÁNH LƯU NHẦM NỘI DUNG, tạm dừng để bạn kiểm tra...")
                            self.is_paused = True
                            self.pause_event.clear()
                            self.safe_emit_run_on_main(lambda: (
                                self.pause_btn.setText("▶ TIẾP TỤC"),
                                self.refresh_btn.setEnabled(True)
                            ))
                            self.auto_resume_after_pause(3, 5, driver=driver, current_chap=current_chap)
                            self.pause_event.wait()
                            if getattr(self, "is_stopped", False): break
                            continue

                    # --- KIỂM TRA CHỐNG TRÙNG LẶP 15% NỘI DUNG VỚI CHƯƠNG TRƯỚC ---
                    is_content_duplicate = False
                    is_first_session_chap = (current_chap == start_chap)
                    last_guard_chap = getattr(self, 'last_scraped_chap_num', None)
                    is_adjacent_chap = (last_guard_chap is not None and (current_chap == last_guard_chap + 1 or current_chap == last_guard_chap))
                    last_cid_val = (getattr(self, 'stv_last_read_info', {}) or {}).get('cid')

                    # Nếu cur_cid_val khác với last_cid_val rõ ràng -> Đây là 2 chương khác nhau, không kiểm tra trùng lặp
                    if cur_cid_val and last_cid_val and str(cur_cid_val).strip() != str(last_cid_val).strip():
                        pass
                    elif not is_first_session_chap and is_adjacent_chap and hasattr(self, 'last_scraped_sample_15') and self.last_scraped_sample_15 and len(content.strip()) >= 50:
                        old_sample = self.last_scraped_sample_15
                        new_text_strip = content.strip()
                        new_sample_len = max(50, int(len(new_text_strip) * 0.15))
                        new_sample = new_text_strip[:new_sample_len]
                        
                        # 1. So khớp mẫu 15% trực tiếp
                        if (old_sample in new_text_strip[:len(old_sample) + 120]) or (new_sample in old_sample):
                            is_content_duplicate = True
                        else:
                            # 2. So khớp độ tương đồng theo SequenceMatcher
                            import difflib
                            sim_ratio = difflib.SequenceMatcher(None, old_sample[:250], new_sample[:250]).ratio()
                            if sim_ratio >= 0.70:
                                is_content_duplicate = True

                    if is_content_duplicate and not getattr(self, "fast_forward_mode", False):
                        self.log(f"   ⚠️ Phát hiện nội dung Chương {current_chap} trùng lặp >15% với chương trước (web chưa chuyển trang)!")
                        if retry_count < 2:
                            retry_count += 1
                            self.log(f"   🔄 Thử F5 nạp lại chương... (Lần {retry_count}/2)")
                            try:
                                driver.refresh()
                            except Exception:
                                pass
                            self.wait_for_page(2.5)
                            continue
                        else:
                            # Nếu đã F5 mà vẫn trùng lặp -> Quay về Menu Mục Lục để nạp lại đúng chương
                            toc_dup_attempts = getattr(self, '_toc_dup_attempts', 0)
                            if toc_dup_attempts >= 1:
                                self.log(f"   ⚠️ Đã F5 và vào lại từ Menu nhưng nội dung Chương {current_chap} vẫn trùng lặp hoàn toàn với chương trước.")
                                unvisited_entry = None
                                if canon_list:
                                    for item in canon_list:
                                        it_cid = str(item.get('cid', '')).strip()
                                        if it_cid and it_cid not in visited_cids:
                                            unvisited_entry = item
                                            break
                                if canon_list and not unvisited_entry:
                                    self.log(f"   🏁 Toàn bộ {len(canon_list)} chương trong mục lục chuẩn đã được cào -> HẾT TRUYỆN!")
                                    break
                                elif unvisited_entry:
                                    u_target = unvisited_entry.get('url')
                                    target_title = unvisited_entry.get('title', '')
                                    target_idx = canon_list.index(unvisited_entry) if unvisited_entry in canon_list else -1
                                    self.log(f"   👉 Tự động nhảy qua chương trùng và cào chương tiếp theo: {target_title} ({u_target})")
                                    if u_target:
                                        if not u_target.startswith('http'):
                                            import urllib.parse
                                            u_target = urllib.parse.urljoin(driver.current_url, u_target)
                                        current_url = u_target
                                        driver.get(u_target)
                                        self.wait_for_page(2.5)
                                        if target_idx != -1:
                                            has_ch0 = (canon_list[0].get('chap_num') == 0)
                                            force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
                                            if force_seq:
                                                current_chap = target_idx if has_ch0 else (target_idx + 1)
                                            else:
                                                t_num = canon_list[target_idx].get('chap_num')
                                                if t_num is None:
                                                    org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
                                                    t_num = org.extract_main_number(target_title)
                                                current_chap = t_num if t_num is not None else (target_idx if has_ch0 else (target_idx + 1))
                                        self._toc_dup_attempts = 0
                                        retry_count = 0
                                        continue
                                else:
                                    self.log(f"   👉 Bỏ qua chương trùng lặp và tiến sang Chương {current_chap + 1}...")
                                    current_chap += 1
                                    self._toc_dup_attempts = 0
                                    retry_count = 0
                                    continue

                            self._toc_dup_attempts = toc_dup_attempts + 1
                            self.log(f"   🔄 Nội dung vẫn bị trùng lặp sau F5 -> Quay về Menu Mục Lục (TOC) để mở lại Chương {current_chap}...")
                            toc_url = getattr(self, "stv_menu_url", None)
                            if not toc_url:
                                try:
                                    center_btn = driver.find_element(By.ID, "navcenterbot")
                                    toc_url = center_btn.get_attribute("href")
                                except Exception:
                                    pass
                            if toc_url:
                                try:
                                    driver.get(toc_url)
                                    self.wait_for_page(3.0)
                                    canon_target = self.find_canonical_chapter(current_chap)
                                    nav_ok, current_url = self.navigate_stv_chapter_from_menu(driver, current_chap, canon_target=canon_target)
                                    if nav_ok:
                                        retry_count = 2
                                        continue
                                except Exception as e_retry_toc:
                                    self.log(f"   ⚠️ Lỗi quay về TOC nạp lại chương: {e_retry_toc}")

                    # TỰ ĐỘNG ĐỒNG BỘ NẾU DOM CÓ SỐ CHƯƠNG HỢP LỆ MÀ current_chap ĐANG Ở 0
                    force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
                    canon_list = getattr(self, 'stv_canonical_chapters', None) or []
                    has_ch0 = (canon_list[0].get('chap_num') == 0) if len(canon_list) > 0 else False

                    if not force_seq and not has_ch0 and hasattr(self, 'chapter_organizer') and self.chapter_organizer:
                        is_not = self.chapter_organizer.is_notice(raw_title if raw_title else title_text)
                        is_pro = self.chapter_organizer.is_prologue(raw_title if raw_title else title_text)
                        dom_num = self.chapter_organizer.extract_main_number(raw_title if raw_title else title_text)
                        # Chỉ đồng bộ từ 0 lên 1 nếu DOM thực sự là Chương 1 và không phải chương phụ/mở đầu
                        if current_chap == 0 and dom_num == 1 and not is_not and not is_pro:
                            self.log(f"   🔄 Phát hiện DOM mang số Chương 1 -> Đồng bộ current_chap từ 0 thành 1!")
                            current_chap = 1

                    chap_info = None
                    if hasattr(self, 'chapter_organizer') and self.chapter_organizer:
                        chap_info = self.chapter_organizer.process(title_text, current_chap=current_chap)

                    chap_type = chap_info.get('type', 'main') if chap_info else 'main'
                    is_no_num = bool(chap_info and chap_info.get('is_no_num'))

                    # Tự động hủy cờ fast_forward_mode nếu đã cào đến hoặc vượt qua resume_chap
                    if getattr(self, "fast_forward_mode", False) and current_chap >= getattr(self, "resume_chap", 1):
                        self.fast_forward_mode = False

                    # 1. KIỂM TRA LỖI TẢI RỖNG / CỤT VĂN BẢN DO MẠNG (< 20 ký tự)
                    if not getattr(self, "fast_forward_mode", False) and len_c < 20 and not (has_illustrations or "[Ảnh minh họa" in content):
                        if retry_count < 1:
                            retry_count += 1
                            self.log(f"   ⚠️ Chương {current_chap} có ít chữ ({len_c} ký tự). Đang F5 kiểm tra lại 1 lần...")
                            try:
                                driver.refresh()
                            except Exception:
                                pass
                            self.wait_for_page(2.5)
                            continue

                    # 2. GIẢ LẬP ĐỌC TỪ TỪ (NẾU BẬT)
                    self.simulate_human_reading(driver)


                    # 3. GHI FILE VỚI CƠ CHẾ ĐÁNH DẤU CHƯƠNG TỰ ĐỘNG (VẪN CÀO BÌNH THƯỜNG)
                    SHORT_CHAPTER_THRESHOLD = 1500
                    if not getattr(self, "fast_forward_mode", False):
                        try:
                            safe_cur_url = ""
                            try:
                                if driver:
                                    safe_cur_url = driver.current_url or ""
                            except Exception:
                                pass
                            chap_err_url, chap_menu_url = self.resolve_chapter_url(current_chap, fallback_url=safe_cur_url or current_url, driver=driver)
                            marker_url = chap_err_url or safe_cur_url or current_url or chap_menu_url

                            if has_illustrations or "[Ảnh minh họa" in content:
                                # DẠNG 1: CHƯƠNG TRANH MINH HỌA
                                url_line = f"URL đọc: {marker_url}\n" if marker_url else ""
                                marked_block = (
                                    f"==================================================\n"
                                    f"=== [ĐÁNH DẤU CHƯƠNG: TRANH MINH HỌA] ===\n"
                                    f"Tiêu đề: {title_text}\n"
                                    f"Số chương: {current_chap}\n"
                                    f"{url_line}"
                                    f"Thời gian: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                                    f"==================================================\n\n"
                                    f"{title_text}\n\n"
                                    f"{content.strip()}"
                                )
                                saved_filename = self.write_output(directory, current_chap, title_text, marked_block, overwrite_mode, out_format, cleared_files, start_chap)
                                disp_chap = getattr(self, 'last_saved_chap', current_chap)
                                self.log(f"   🖼️ [Chương {disp_chap}] Có tranh minh họa -> Đã gắn thẻ đánh dấu vào {saved_filename}")

                            elif is_no_num:
                                # DẠNG 2: CHƯƠNG PHỤ / NGOẠI TRUYỆN / TIÊU ĐỀ KHÔNG CÓ SỐ CHƯƠNG (Lên khung cảm nghĩ, Binh chủng biến động...)
                                saved_filename = self.write_sub_chapter_output(
                                    directory, current_chap, title_text, content,
                                    overwrite_mode=overwrite_mode, out_format=out_format, cleared_files=cleared_files, start_chap=start_chap,
                                    url=marker_url
                                )
                                disp_chap = getattr(self, 'last_saved_chap', current_chap)
                                self.log(f"   ⚠️ [Chương {disp_chap}] Tiêu đề không có số chương ('{title_text}') -> Đã gắn thẻ [CHƯƠNG PHỤ KHÔNG SỐ] vào {saved_filename} để toolsualoi nhận diện!")

                            elif len_c < SHORT_CHAPTER_THRESHOLD:
                                # DẠNG 3: CHƯƠNG NGẮN HƠN BÌNH THƯỜNG (< 1500 ký tự) -> VẪN CÀO BÌNH THƯỜNG NHƯNG GẮN THẺ ĐÁNH DẤU
                                saved_filename = self.write_short_chapter_output(
                                    directory, current_chap, title_text, content,
                                    overwrite_mode=overwrite_mode, out_format=out_format, cleared_files=cleared_files, start_chap=start_chap,
                                    url=marker_url
                                )
                                disp_chap = getattr(self, 'last_saved_chap', current_chap)
                                self.log(f"   ⚠️ [Chương {disp_chap}] Nội dung ngắn ({len_c} ký tự < {SHORT_CHAPTER_THRESHOLD}) -> Đã gắn thẻ [THÔNG BÁO / CHƯƠNG NGẮN] vào {saved_filename} để toolsualoi nhận diện!")

                            else:
                                # DẠNG 4: CHƯƠNG CHUẨN HOÀN CHỈNH ĐẠT ĐỘ DÀI
                                saved_filename = self.write_output(directory, current_chap, title_text, content, overwrite_mode, out_format, cleared_files, start_chap)
                                disp_chap = getattr(self, 'last_saved_chap', current_chap)
                                log_title = getattr(self, "last_saved_title", title_text)
                                self.log(f"   ✔️ Lưu Xong [Chương {disp_chap}] ({log_title}) vào {saved_filename} ({len_c} ký tự)")
                        except Exception as e_write:
                            self.log(f"   ❌ Lỗi ghi file Chương {current_chap}: {e_write}")

                    # Lưu mẫu 15% nội dung để so sánh chống trùng lặp với chương tiếp theo
                    if len_c >= 50:
                        s_len = max(50, int(len_c * 0.15))
                        self.last_scraped_sample_15 = content.strip()[:s_len]
                        self.last_scraped_chap_num = current_chap
                    else:
                        self.last_scraped_sample_15 = ""
                        self.last_scraped_chap_num = None
                        
                    # Lưu thông tin Stale DOM CHỈ SAU KHI ĐÃ LƯU THÀNH CÔNG (lưu chính xác raw sample từ DOM)
                    cur_cid_val = ""
                    try:
                        cur_cid_val = driver.execute_script("return window.currentid || '';")
                        if not cur_cid_val:
                            m_cid = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url)
                            if m_cid:
                                cur_cid_val = m_cid.group(1)
                    except: pass

                    actual_saved_chap = current_chap
                    if chap_info and chap_info.get('chap_num') is not None and not is_no_num:
                        actual_saved_chap = chap_info.get('chap_num')
                    force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())
                    if not force_seq and not is_no_num and actual_saved_chap is not None:
                        current_chap = actual_saved_chap
                    elif not getattr(self, "force_continuous_sequence", False) and not is_no_num and actual_saved_chap > current_chap:
                        current_chap = actual_saved_chap

                    self.stv_last_read_info = {
                        "title": raw_title if raw_title else title_text,
                        "sample": chap_status.get('sample', '') if isinstance(chap_status, dict) else content[:150],
                        "chap_num": current_chap,
                        "cid": str(cur_cid_val) if cur_cid_val else str(chap_status.get('cid', '') if isinstance(chap_status, dict) else '')
                    }
                    self._toc_reentry_attempted = False
                    self._toc_dup_attempts = 0
                    success = True

                    # Cập nhật danh sách chương đã cào để chống lỗi STV lặp chương (Loopback)
                    try:
                        cur_cid_val = driver.execute_script("return window.currentid || '';")
                        if not cur_cid_val:
                            m_cid = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url)
                            if m_cid:
                                cur_cid_val = m_cid.group(1)
                        if cur_cid_val:
                            visited_cids.add(str(cur_cid_val))
                        # CHỈ thêm CID của chương hiện tại trên mục lục chuẩn (tuyệt đối không thêm canon_target chưa cào)
                        if canon_list and 0 <= cur_canon_idx < len(canon_list):
                            c_cid_cur = str(canon_list[cur_canon_idx].get('cid', '')).strip()
                            if c_cid_cur and c_cid_cur not in ('0', '1'):
                                visited_cids.add(c_cid_cur)
                        norm_u = driver.current_url.split('?')[0].split('#')[0].rstrip('/')
                        visited_urls.add(norm_u)
                        clean_t = re.sub(r'^(chương\s*\d+[:\s]*)', '', title_text.strip(), flags=re.IGNORECASE).strip().lower()
                        if len(clean_t) > 3:
                            visited_titles.add(clean_t)
                    except Exception:
                        pass
                    
                except (WebDriverException, InvalidSessionIdException, urllib3.exceptions.MaxRetryError, urllib3.exceptions.NewConnectionError, ConnectionRefusedError, ConnectionError):
                    self.log("⚠️ Mất kết nối trình duyệt. Đang khôi phục lại...")
                    try:
                        if hasattr(self, 'safe_quit_driver'):
                            self.safe_quit_driver(driver)
                        else:
                            driver.quit()
                    except: pass
                    self.driver = None
                    driver = self.get_or_create_driver()
                    retry_count += 1

            if getattr(self, "is_stopped", False):
                break

            if not success:
                self.log(f"❌ Lỗi: Không thể cào chương {current_chap}. Dừng cào để KHÔNG BỎ QUA chương nào!")
                break

            if getattr(self, "_all_canon_done", False):
                self._all_canon_done = False
                break

            if getattr(self, "_jumped_unvisited", False):
                self._jumped_unvisited = False
                continue

            # --- BẢN ĐỒ THAO TÁC CHUYỂN CHƯƠNG, TỐC ĐỘ VÀNG & DỰ PHÒNG VỀ MENU (PHẦN 4, 5, 7 BÁO CÁO) ---
            if getattr(self, "is_stopped", False):
                break

            if user_specified_end and current_chap >= end_chap:
                self.log(f"   🏁 Đã cào xong chương cuối cùng theo yêu cầu của bạn (Đến chương = {end_chap}). Kết thúc phiên cào!")
                break

            if (not user_specified_end) or current_chap < end_chap:
                if getattr(self, "is_stopped", False):
                    break

                # Tốc độ vàng (Golden Pacing): 1.2s - 1.8s kèm Jitter ±0.3s (~1800-2200 chương/giờ, tránh lỗi 4002 & Captcha Code 21)
                if not self.sim_scroll_var.get():
                    golden_delay = random.uniform(1.2, 1.8) + random.uniform(-0.2, 0.3)
                    g_wait = max(1.0, golden_delay)
                    t_start = time.time()
                    while time.time() - t_start < g_wait:
                        if getattr(self, "is_stopped", False):
                            break
                        time.sleep(0.1)

                if getattr(self, "is_stopped", False):
                    break

                next_found = False
                max_next_retries = 3

                if getattr(self, '_deferred_navigated', False):
                    self._deferred_navigated = False
                    next_found = True

                # HÀM KIỂM TRA XEM URL CÓ PHẢI LÀ TRANG TỔNG QUAN TRUYỆN HAY KHÔNG
                def is_overview_link(u):
                    if not u:
                        return True
                    u_clean = u.split('?')[0].split('#')[0].rstrip('/')
                    if u_clean.endswith('/0') or u.startswith('javascript:') or u.endswith('#'):
                        return True
                    menu_u = getattr(self, "stv_menu_url", "") or ""
                    if menu_u:
                        clean_m = menu_u.split('?')[0].split('#')[0].rstrip('/')
                        if u_clean == clean_m:
                            return True
                    parts = [p for p in u_clean.split('/') if p]
                    try:
                        idx_t = parts.index('truyen') if 'truyen' in parts else (parts.index('ttruyen') if 'ttruyen' in parts else -1)
                        if idx_t != -1:
                            rem = parts[idx_t + 1:]
                            if len(rem) <= 3:
                                return True
                    except ValueError:
                        pass
                    return False

                # LẤY THÔNG TIN CHƯƠNG KẾ TIẾP THEO MỤC LỤC CHUẨN (NẾU CÓ ĐẦY ĐỦ)
                expected_next = None
                expected_cid = None
                expected_url = None
                expected_next_idx = -1
                if self.stv_canonical_chapters:
                    expected_next = self.get_next_canonical_entry(
                        current_cid=cur_cid_val,
                        current_url=driver.current_url,
                        current_chap=current_chap,
                        current_title=title_text,
                        visited_cids=visited_cids
                    )
                    if not expected_next:
                        cand = self.find_canonical_chapter(current_chap + 1)
                        if cand:
                            c_cid = str(cand.get('cid', '')).strip()
                            if not (visited_cids and c_cid and c_cid in visited_cids):
                                expected_next = cand
                    if expected_next:
                        if expected_next in self.stv_canonical_chapters:
                            expected_next_idx = self.stv_canonical_chapters.index(expected_next)
                        expected_cid = str(expected_next.get('cid', '') or '')
                        expected_url = expected_next.get('url', '')
                        if expected_url and not expected_url.startswith('http'):
                            import urllib.parse
                            expected_url = urllib.parse.urljoin(driver.current_url, expected_url)

                for next_attempt in range(max_next_retries):
                    if getattr(self, "is_stopped", False):
                        break
                    if getattr(self, "driver", None) and driver != self.driver:
                        driver = self.driver
                        try:
                            driver.get(current_url)
                            self.wait_for_page(2.5)
                        except: pass
                    try:
                        from selenium.webdriver.support.ui import WebDriverWait
                        # Cuộn xuống đáy để kích hoạt updatenewlink() của STV
                        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                        time.sleep(0.4)

                        next_btn = driver.find_element(By.ID, "navnextbot")
                        next_url = next_btn.get_attribute('href') or ""

                        # Kích hoạt enableswiftload trực tiếp trong runtime trang STV để chuyển chương siêu tốc
                        try:
                            driver.execute_script("window.setting = window.setting || {}; window.setting.enableswiftload = true;")
                        except Exception:
                            pass

                        # Nếu href là /0/ hoặc # và chưa có expected_url, chờ 1.2s để STV cập nhật
                        if (next_url.endswith("/0/") or next_url.endswith("#") or "javascript:" in next_url) and not expected_url:
                            try:
                                WebDriverWait(driver, 1.2).until(
                                    lambda d: not (d.find_element(By.ID, "navnextbot").get_attribute("href") or "").endswith("/0/")
                                )
                                next_url = next_btn.get_attribute('href') or ""
                            except Exception:
                                pass

                        is_overview = is_overview_link(next_url)
                        st_cid = ""
                        if not is_overview:
                            m_ncid = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', next_url)
                            if m_ncid:
                                st_cid = m_ncid.group(1)

                        norm_next_u = next_url.split('?')[0].split('#')[0].rstrip('/')

                        # Kiểm tra xem có bị vòng lặp ngược về chương cũ không
                        is_looping_back = False
                        if st_cid and st_cid in visited_cids:
                            is_looping_back = True
                        elif norm_next_u and norm_next_u in visited_urls:
                            is_looping_back = True

                        if is_looping_back:
                            self.log(f"   ⚠️ Nút Next của STV trỏ về chương đã cào trước đó (CID: {st_cid}) -> Phát hiện VÒNG LẶP (Loopback)!")
                            is_st_next_correct = False
                        elif is_overview:
                            # Nút Next trỏ về trang tổng quan truyện (dấu hiệu hết truyện hoặc cần F5 kích hoạt)
                            is_st_next_correct = False
                        elif expected_cid:
                            if expected_cid in next_url or (st_cid and st_cid == expected_cid):
                                is_st_next_correct = True
                            else:
                                self.log(f"   ⚠️ Nút Next của STV trỏ sai chương (STV: CID {st_cid} | Mục lục chuẩn: CID {expected_cid}) -> Không click Next mà ưu tiên điều hướng URL chuẩn.")
                                is_st_next_correct = False
                        else:
                            is_st_next_correct = bool(st_cid and st_cid not in visited_cids)

                        if is_st_next_correct:
                            # Nhấp trực tiếp vào nút Next
                            try:
                                old_url = driver.current_url
                                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_btn)
                                time.sleep(0.1)
                                driver.execute_script("arguments[0].click();", next_btn)
                            except (InvalidSessionIdException, WebDriverException):
                                self.log("⚠️ Trình duyệt Chrome đã bị đóng hoặc mất kết nối.")
                                self.is_stopped = True
                                break

                            nav_success = False
                            for _w in range(25):
                                if getattr(self, "is_stopped", False):
                                    break
                                time.sleep(0.3)
                                try:
                                    cur_u = driver.current_url
                                except (InvalidSessionIdException, WebDriverException):
                                    self.log("⚠️ Trình duyệt Chrome đã bị đóng hoặc mất kết nối.")
                                    self.is_stopped = True
                                    break
                                if is_overview_link(cur_u):
                                    break
                                if self.is_stv_chapter_ready(driver, current_chap=current_chap + 1, expected_canon_idx=expected_next_idx if expected_next_idx != -1 else None):
                                    nav_success = True
                                    break
                                if cur_u != old_url and not is_overview_link(cur_u):
                                    nav_success = True
                                    break

                            if getattr(self, 'is_stopped', False):
                                break

                            try:
                                cur_u = driver.current_url
                            except (InvalidSessionIdException, WebDriverException):
                                self.log("⚠️ Trình duyệt Chrome đã bị đóng hoặc mất kết nối.")
                                self.is_stopped = True
                                break
                            is_cid_ok = True
                            if expected_cid:
                                is_cid_ok = (expected_cid in cur_u) or (st_cid and st_cid == expected_cid)
                            elif st_cid:
                                is_cid_ok = (st_cid not in visited_cids)

                            if nav_success and is_cid_ok:
                                current_url = cur_u
                                self.just_ajax_navigated = True
                                next_found = True
                                break
                            elif expected_url:
                                exp_cid_str = str(expected_cid).strip() if expected_cid else ""
                                norm_exp_u = expected_url.split('?')[0].split('#')[0].rstrip('/')
                                if (exp_cid_str and exp_cid_str in visited_cids) or (norm_exp_u in visited_urls):
                                    self.log(f"   ℹ️ Chương tiếp theo theo mục lục chuẩn (CID: {exp_cid_str}) cũng đã được cào trước đó -> Không điều hướng để tránh vòng lặp!")
                                else:
                                    self.log(f"   👉 Điều hướng chuẩn vào: {expected_url}")
                                    swift_ok = False
                                    try:
                                        swift_ok = driver.execute_script(r'''
                                            let targetUrl = arguments[0];
                                            try {
                                                if (window.ui && typeof window.ui.swiftload === 'function') {
                                                    window.setting = window.setting || {};
                                                    window.setting.enableswiftload = true;
                                                    window.ui.swiftload(targetUrl, "naviga", function() {
                                                        if (typeof loadConfig === 'function') try { loadConfig(); } catch(e) {}
                                                        if (typeof defineSys === 'function') try { defineSys(); } catch(e) {}
                                                    });
                                                    return true;
                                                }
                                            } catch(e) {}
                                            return false;
                                        ''', expected_url)
                                    except Exception:
                                        swift_ok = False

                                    if swift_ok:
                                        for _sw in range(25):
                                            if getattr(self, "is_stopped", False):
                                                break
                                            time.sleep(0.15)
                                            try:
                                                cur_u = driver.current_url
                                            except (InvalidSessionIdException, WebDriverException):
                                                self.log("⚠️ Trình duyệt Chrome đã bị đóng hoặc mất kết nối.")
                                                self.is_stopped = True
                                                break
                                            if is_overview_link(cur_u):
                                                break
                                            if self.is_stv_chapter_ready(driver, current_chap=current_chap + 1, expected_canon_idx=expected_next_idx if expected_next_idx != -1 else None):
                                                current_url = cur_u if cur_u != old_url else expected_url
                                                self.just_ajax_navigated = True
                                                next_found = True
                                                break
                                            if cur_u != old_url and not is_overview_link(cur_u):
                                                current_url = cur_u
                                                self.just_ajax_navigated = True
                                                next_found = True
                                                break

                                    if not next_found:
                                        current_url = expected_url
                                        driver.get(expected_url)
                                        self.just_ajax_navigated = False
                                        next_found = True
                                    break
                            elif next_url and not is_overview_link(next_url) and next_url != old_url:
                                current_url = next_url
                                self.just_ajax_navigated = False
                                next_found = True
                                break
                        else:
                            # Nếu có expected_url thì ưu tiên điều hướng theo expected_url
                            if expected_url:
                                exp_cid_str = str(expected_cid).strip() if expected_cid else ""
                                norm_exp_u = expected_url.split('?')[0].split('#')[0].rstrip('/')
                                if (exp_cid_str and exp_cid_str in visited_cids) or (norm_exp_u in visited_urls):
                                    self.log(f"   ℹ️ Chương tiếp theo theo mục lục chuẩn (CID: {exp_cid_str}) cũng đã được cào trước đó -> Không điều hướng để tránh vòng lặp!")
                                else:
                                    exp_disp_num = expected_next.get('chap_num') if (not force_seq and expected_next and expected_next.get('chap_num') is not None) else (current_chap + 1)
                                    self.log(f"   👉 Tự động chuyển tiếp theo mục lục chuẩn: Chương {exp_disp_num} ({expected_next['title']}) -> {expected_url}")
                                    # Thử Swiftload siêu tốc trước khi reload toàn trang (Tốc độ cao nhất)
                                    swift_ok = False
                                    try:
                                        swift_ok = driver.execute_script(r'''
                                            let targetUrl = arguments[0];
                                            try {
                                                if (window.ui && typeof window.ui.swiftload === 'function') {
                                                    window.setting = window.setting || {};
                                                    window.setting.enableswiftload = true;
                                                    window.ui.swiftload(targetUrl, "naviga", function() {
                                                        if (typeof loadConfig === 'function') try { loadConfig(); } catch(e) {}
                                                        if (typeof defineSys === 'function') try { defineSys(); } catch(e) {}
                                                    });
                                                    return true;
                                                }
                                            } catch(e) {}
                                            return false;
                                        ''', expected_url)
                                    except Exception:
                                        swift_ok = False

                                    if swift_ok:
                                        for _sw in range(25):
                                            if getattr(self, "is_stopped", False):
                                                break
                                            time.sleep(0.15)
                                            cur_u = driver.current_url
                                            if is_overview_link(cur_u):
                                                break
                                            if self.is_stv_chapter_ready(driver, current_chap=current_chap + 1, expected_canon_idx=expected_next_idx if expected_next_idx != -1 else None):
                                                current_url = cur_u if cur_u != old_url else expected_url
                                                self.just_ajax_navigated = True
                                                next_found = True
                                                break
                                            if cur_u != old_url and not is_overview_link(cur_u):
                                                current_url = cur_u
                                                self.just_ajax_navigated = True
                                                next_found = True
                                                break

                                    if not next_found:
                                        current_url = expected_url
                                        driver.get(expected_url)
                                        self.just_ajax_navigated = False
                                        next_found = True
                                    break
                            else:
                                if next_attempt < max_next_retries - 1:
                                    if is_overview:
                                        self.log(f"   🔄 Nút Next trỏ về trang tổng quan truyện, thử F5 kích hoạt link... (Lần {next_attempt + 1}/{max_next_retries - 1})")
                                    else:
                                        self.log(f"   🔄 Nút Next chưa sẵn sàng, thử F5... (Lần {next_attempt + 1}/{max_next_retries - 1})")
                                    driver.refresh()
                                    self.wait_for_page(2.5)
                    except Exception:
                        if next_attempt < max_next_retries - 1:
                            try:
                                driver.refresh()
                                self.wait_for_page(2.5)
                            except Exception:
                                break

                if next_found and getattr(self, 'stv_canonical_chapters', None):
                    if expected_next_idx != -1:
                        self.canon_cursor_idx = expected_next_idx
                    else:
                        _m_nxt = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', str(current_url or ''))
                        if _m_nxt:
                            _nc = _m_nxt.group(1)
                            _nidx = next((i for i, it in enumerate(self.stv_canonical_chapters) if str(it.get('cid', '')).strip() == _nc), -1)
                            if _nidx != -1:
                                self.canon_cursor_idx = _nidx

                # BỌC NHIỀU LỚP KIỂM TRA ĐỂ XÁC NHẬN HẾT TRUYỆN (THEO YÊU CẦU NGƯỜI DÙNG):
                # 1. Nút Next trỏ về trang tổng quan truyện (đã đối soát qua 2-3 lần thử cuộn/F5 ở trên).
                # 2. Mở trực tiếp trang Menu Mục Lục (TOC) để kiểm tra xem đã là chương cuối cùng của danh sách chưa!
                if not next_found and not getattr(self, "is_stopped", False):
                    self.log(f"🔍 [Đối soát hết truyện]: Nút Next trỏ về trang tổng quan truyện hoặc /0/.")
                    self.log(f"   👉 Đang mở Menu Mục Lục để kiểm tra xem đã là chương cuối cùng của truyện chưa (xác nhận lại cho chắc)...")
                    try:
                        toc_url = getattr(self, "stv_menu_url", None)
                        if not toc_url:
                            try:
                                center_btn = driver.find_element(By.ID, "navcenterbot")
                                toc_url = center_btn.get_attribute("href")
                            except Exception:
                                pass
                        if toc_url:
                            driver.get(toc_url)
                            self.wait_for_page(3.5)
                            # Đợi danh sách chương nạp xong nếu DOM chưa có link chương
                            has_dom = False
                            try:
                                has_dom = driver.execute_script("return document.querySelectorAll('#chaptercontainerinner a, #chapterlist a, .chapterlist a, a.listchapitem').length > 0;")
                            except Exception:
                                pass
                            if not has_dom:
                                self.wait_and_ensure_stv_chapterlist(driver, max_wait=10, max_f5=1)

                            # Trích xuất toàn bộ danh sách chương từ Menu DOM (lọc sạch nguồn khác)
                            ident = getattr(self, 'target_source_identity', {}) or {}
                            t_h = (ident.get('host') or '').lower()
                            t_bid = str(ident.get('bookid') or '')
                            toc_chapters = driver.execute_script(r'''
                                let targetHost = (arguments[0] || '').toLowerCase();
                                let targetBookid = String(arguments[1] || '');
                                
                                let inner = document.getElementById('chaptercontainerinner') || document.getElementById('chaptercontainer');
                                let rawLinks = inner ? Array.from(inner.querySelectorAll('a.listchapitem, a')) : [];
                                if (rawLinks.length === 0) rawLinks = Array.from(document.querySelectorAll('a.listchapitem'));
                                if (rawLinks.length === 0) rawLinks = Array.from(document.querySelectorAll('#chapterlist a, .chapterlist a, a.chapitem'));

                                let allLinks = rawLinks.filter(a => {
                                    if (!a) return false;
                                    if (a.classList && (a.classList.contains('rd-tag') || a.classList.contains('tag-source') || a.classList.contains('nav-link') || a.classList.contains('btn'))) return false;
                                    let p = a.closest('.flex, .blk-top, .blk-bot');
                                    if (p) {
                                        let pt = p.innerText || '';
                                        if (pt.includes('Nguồn:') || pt.includes('Source:') || pt.includes('Mở rộng') || pt.includes('Cập nhật')) return false;
                                    }
                                    let txt = (a.innerText || a.textContent || '').trim();
                                    if (/^[a-zA-Z0-9_\-]{2,15}\s*\(\s*\d+\s*\)$/i.test(txt)) return false;
                                    let href = (a.getAttribute('href') || '').trim();
                                    if (href && href !== '#' && href !== 'about:blank' && !href.startsWith('javascript:')) {
                                        let parts = href.split('?')[0].split('#')[0].split('/').filter(x => x);
                                        if (parts.length >= 3 && (parts[0] === 'truyen' || parts[0] === 'ttruyen')) {
                                            let h = parts[1].toLowerCase();
                                            let bid = parts.length >= 4 ? parts[3] : '';
                                            if (parts.length <= 4 && !a.getAttribute('id')) return false;
                                            if (targetHost && h && h !== targetHost) return false;
                                            if (targetBookid && bid && bid !== targetBookid) return false;
                                        }
                                    }
                                    return true;
                                });
                                let b = window.bookinfo || {};
                                let p = window.location.pathname.split('/').filter(x => x);
                                let host = targetHost || b.host || (p.length > 1 ? p[1] : 'fanqie');
                                let subid = b.subid || (p.length > 2 ? p[2] : '1');
                                let bookid = targetBookid || b.id || (p.length > 3 ? p[3] : (p.length > 2 ? p[2] : ''));

                                return allLinks.map((a, i) => {
                                    let cid = a.getAttribute('id') || a.id || '';
                                    let href = a.getAttribute('href') || '';
                                    if (!cid && href) {
                                        let m_cid = href.match(/loadchapter\((\d+)\)/i) || href.match(/\/(\d+)\/?$/);
                                        if (m_cid) cid = m_cid[1];
                                    }
                                    let realUrl = '';
                                    if (href && (href.startsWith('/truyen/') || href.startsWith('/ttruyen/') || href.startsWith('http')) && !href.includes('javascript:') && !href.startsWith('#')) {
                                        realUrl = href;
                                    } else if (cid && cid !== '0') {
                                        realUrl = '/truyen/' + host + '/' + subid + '/' + bookid + '/' + cid + '/';
                                    }
                                    if (realUrl && !realUrl.startsWith('http')) {
                                        realUrl = window.location.origin + (realUrl.startsWith('/') ? realUrl : '/' + realUrl);
                                    }
                                    return {
                                        index: i,
                                        cid: String(cid || ''),
                                        url: realUrl,
                                        title: (a.innerText || a.textContent || a.getAttribute('title') || '').trim()
                                    };
                                });
                            ''', t_h, t_bid)

                            if toc_chapters and isinstance(toc_chapters, list) and len(toc_chapters) > 0:
                                toc_chapters = self.validate_and_filter_canonical_chapters(toc_chapters, t_h, t_bid)
                                # Đồng bộ lại canonical chapters nếu trước đó bị thiếu
                                if not self.stv_canonical_chapters or len(self.stv_canonical_chapters) < len(toc_chapters):
                                    import urllib.parse
                                    org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()
                                    for item in toc_chapters:
                                        item['chap_num'] = org.extract_main_number(item.get('title', ''))
                                        u = item.get('url', '')
                                        if u and not u.startswith('http'):
                                            item['url'] = urllib.parse.urljoin(driver.current_url, u)
                                    if len(toc_chapters) > 0:
                                        first_n = toc_chapters[0].get('chap_num')
                                        if first_n is None or first_n != 1:
                                            has_c1 = any(x.get('chap_num') == 1 for x in toc_chapters[1:])
                                            if has_c1 or first_n is None:
                                                toc_chapters[0]['chap_num'] = 0
                                    self.stv_canonical_chapters = toc_chapters
                                    self.log(f"📚 Đã đồng bộ lại mục lục chuẩn từ Menu ({len(self.stv_canonical_chapters)} chương)!")

                                # Tìm vị trí chương vừa cào trên danh sách Menu
                                cur_item_idx = -1
                                if cur_cid_val:
                                    for idx_c, it in enumerate(toc_chapters):
                                        if it.get('cid') == str(cur_cid_val):
                                            cur_item_idx = idx_c
                                            break
                                if cur_item_idx == -1:
                                    for idx_c, it in enumerate(toc_chapters):
                                        if it.get('chap_num') == current_chap:
                                            cur_item_idx = idx_c
                                            break

                                # Kiểm tra xem sau chương vừa cào có còn chương nào chưa cào không
                                if cur_item_idx != -1 and cur_item_idx < len(toc_chapters) - 1:
                                    next_toc_item = toc_chapters[cur_item_idx + 1]
                                    target_u = next_toc_item.get('url', '')
                                    t_cid = next_toc_item.get('cid', '')
                                    if target_u and (not t_cid or t_cid not in visited_cids):
                                        self.log(f"   👉 [Menu đối soát]: Danh sách mục lục VẪN CÒN chương tiếp theo: '{next_toc_item['title']}' (CID: {t_cid}) -> Tiếp tục cào!")
                                        current_url = target_u
                                        try:
                                            driver.get(current_url)
                                            self.wait_for_page(2.5)
                                            self.just_ajax_navigated = False
                                            next_found = True
                                        except Exception as e_nav:
                                            self.log(f"   ⚠️ Lỗi tải URL chương mới ({current_url}): {e_nav}. Đang thử click chuyển chương qua menu...")
                                            if self.navigate_stv_chapter_from_menu(driver, current_chap + 1, canon_target=next_toc_item):
                                                next_found = True
                                elif cur_item_idx == len(toc_chapters) - 1:
                                    self.log(f"   ✅ [Xác nhận Menu]: Chương {current_chap} chính là CHƯƠNG CUỐI CÙNG của danh sách ({len(toc_chapters)}/{len(toc_chapters)})!")
                                elif cur_item_idx != -1 and all(str(it.get('cid', '')).strip() in visited_cids for it in toc_chapters[cur_item_idx:] if it.get('cid')):
                                    self.log(f"   ✅ [Xác nhận Menu]: Tất cả các chương còn lại trong mục lục ({cur_item_idx + 1}/{len(toc_chapters)}) đều đã được cào xong!")
                                else:
                                    # Thử tìm theo số chương tiếp theo
                                    next_chap_num = current_chap + 1
                                    exp_target = self.find_canonical_chapter(next_chap_num)
                                    exp_c = str(exp_target.get('cid', '')).strip() if exp_target else ""
                                    if exp_c and exp_c in visited_cids:
                                        self.log(f"   ℹ️ Chương tiếp theo {next_chap_num} (CID: {exp_c}) đã nằm trong danh sách đã cào -> Tránh vòng lặp.")
                                    else:
                                        nav_ok, cur_u = self.navigate_stv_chapter_from_menu(driver, next_chap_num, canon_target=exp_target)
                                        if nav_ok:
                                            # Kiểm tra không loopback
                                            cur_cid_val = ""
                                            try:
                                                cur_cid_val = str(driver.execute_script("return window.currentid || '';") or '')
                                                if not cur_cid_val:
                                                    m_cid = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', cur_u)
                                                    if m_cid: cur_cid_val = m_cid.group(1)
                                            except Exception: pass
                                            norm_u = cur_u.split('?')[0].split('#')[0].rstrip('/')
                                            if not ((cur_cid_val and cur_cid_val in visited_cids) or (norm_u in visited_urls)):
                                                current_url = cur_u
                                                self.just_ajax_navigated = False
                                                next_found = True
                                                self.log(f"   ✅ Đã vào thành công Chương {next_chap_num} từ Mục Lục!")
                    except Exception as e_toc_check:
                        self.log(f"   ⚠️ Lỗi khi đối chiếu Menu: {e_toc_check}")

                if not next_found:
                    self.log("\n╔═════════════════════════════════════════════════════════════════════════════════════════╗")
                    self.log("║ 🏁 ĐÃ XÁC NHẬN CHÍNH XÁC (3 LẦN):                                                       ║")
                    self.log("║    1. Nút Next trên trang đọc trỏ về trang tổng quan truyện.                            ║")
                    self.log("║    2. Đã F5 và cuộn trang xác nhận không có thêm link chương mới.                       ║")
                    self.log("║    3. Menu Mục Lục xác nhận đây đã là chương cuối cùng của danh sách.                   ║")
                    self.log("║    => KẾT LUẬN: HẾT TRUYỆN!                                                             ║")
                    self.log("╚═════════════════════════════════════════════════════════════════════════════════════════╝")
                    # Chỉ có 'Cào tiếp' mới kích hoạt đối soát và tự động đổi tên thư mục hoàn thành; 'Cào từ đầu' thì thôi
                    if is_crawling_next:
                        directory = self.check_and_apply_completion_rename(driver, directory, last_title=title_text, is_crawling_next=True)
                    else:
                        self.log("ℹ️ Chế độ 'Cào từ đầu' -> Bỏ qua đối soát đổi tên thư mục và banner hoàn thành.")
                    break

            if getattr(self, "is_stopped", False):
                break

            self._active_lap_ho_chap = None
            force_seq = bool(getattr(self, 'force_sequence_var', None) and self.force_sequence_var.get())

            if current_chap == 0:
                current_chap = 1
            elif force_seq or not is_no_num:
                current_chap += 1
            else:
                self.log(f"   ℹ️ [Chương phụ không số] Giữ nguyên bộ đếm chương chính: current_chap = {current_chap}")

            if user_specified_end and current_chap > end_chap:
                self.log(f"   🏁 Đã cào xong chương cuối cùng theo yêu cầu (Đến chương = {end_chap}). Kết thúc phiên cào!")
                break

        # --- PASS 2: QUÉT LẠI CÁC CHƯƠNG ĐÃ TẠM HOÃN (DEFERRED RETRY SWEEP) ---
        deferred_list = getattr(self, 'deferred_retry_chapters', []) or []
        if deferred_list and not getattr(self, 'is_stopped', False) and driver:
            self.canon_cursor_idx = -1
            self.log("\n" + "="*70)
            self.log(f"🔄 [PASS 2]: Bắt đầu cào quét vét {len(deferred_list)} chương đã tạm hoãn do lỗi quá tải 4002...")
            self.log("="*70)
            fixed_count = 0
            remaining_deferred = []
            
            for item in list(deferred_list):
                if getattr(self, 'is_stopped', False): break
                d_chap = item["chap_num"]
                d_url = item["url"]
                d_title = item.get("title", f"Chương {d_chap}")
                self.log(f"\n🔍 [PASS 2] Đang thử cào lại Chương {d_chap}...")
                try:
                    canon_target = self.find_canonical_chapter(d_chap)
                    reopened = False
                    if canon_target and canon_target.get('url'):
                        try:
                            target_u = canon_target['url']
                            if not target_u.startswith('http'):
                                import urllib.parse
                                target_u = urllib.parse.urljoin(driver.current_url, target_u)
                            driver.get(target_u)
                            self.wait_for_page(2.5)
                            reopened = True
                        except Exception:
                            pass
                    if not reopened:
                        reopened, _ = self.reopen_chapter_from_menu(driver, d_chap, canon_target=canon_target)
                    
                    try:
                        driver.execute_script("let c = document.getElementById('content-container'); if (c && c.innerText.includes('nhấp vào để tải')) c.click();")
                    except Exception:
                        pass
                    
                    if not self.is_stv_chapter_ready(driver, current_chap=d_chap):
                        self.trigger_stv_rescan(driver)
                        self.wait_for_page(3.0)
                        driver.refresh()
                        self.wait_for_page(2.5)
                        try:
                            driver.execute_script("let c = document.getElementById('content-container'); if (c && c.innerText.includes('nhấp vào để tải')) c.click();")
                        except Exception:
                            pass

                    if self.is_stv_chapter_ready(driver, current_chap=d_chap):
                        html = driver.page_source
                        soup = BeautifulSoup(html, 'html.parser')
                        c_container = soup.find('div', id='content-container')
                        c_block = (c_container.find('div', class_='contentbox') or c_container.find('div', id=re.compile(r'^cld-')) or c_container.find('div', id='maincontent') or c_container) if c_container else soup
                        
                        for tag in c_block(['script', 'style', 'nav', 'article', 'iframe', 'ins', 'button', 'noscript']):
                            tag.decompose()

                        for decoy in c_block.find_all(True):
                            if not decoy or not decoy.name: continue
                            if decoy.has_attr('hd') or decoy.has_attr('tag') or decoy.has_attr('hidden'):
                                decoy.decompose()
                                continue
                            c_list = decoy.get('class') or []
                            if any(c in ['ielement', 'hidden-text', 'decoy', 'noise'] for c in c_list):
                                decoy.decompose()
                                continue
                            st_val = (decoy.get('style') or '').lower().replace(' ', '')
                            if ('font-size:1px' in st_val or 'font-size:0' in st_val or 
                                'color:transparent' in st_val or 'rgba(0,0,0,0)' in st_val or
                                'display:none' in st_val or 'visibility:hidden' in st_val or
                                'opacity:0' in st_val or 'width:1px;overflow:hidden' in st_val):
                                decoy.decompose()
                                continue

                        for br in c_block.find_all('br'): br.replace_with('\n')
                        for p in c_block.find_all('p'):
                            p.insert_before('\n')
                            p.insert_after('\n')
                            p.unwrap()
                        for div in c_block.find_all('div'):
                            div.insert_before('\n')
                            div.insert_after('\n')
                            div.unwrap()

                        body_text = c_block.get_text(separator=" ", strip=True)
                        body_text = re.sub(r'https?://\S+|www\.\S+', '', body_text)
                        body_text = re.sub(r'Truyện được (?:đăng|dịch) tại\s+\S+', '', body_text, flags=re.IGNORECASE)
                        body_text = re.sub(r'Đọc truyện tại\s+\S+', '', body_text, flags=re.IGNORECASE)
                        body_text = decode_sangtacviet_font(driver, body_text, logger=None)
                        if len(body_text) >= 150:
                            saved_path = self.update_or_replace_chapter_in_file(
                                directory=directory,
                                chap_num=d_chap,
                                title_text=d_title,
                                content=body_text,
                                out_format=out_format,
                                add_title=self.add_title_var.get() if hasattr(self, 'add_title_var') else True
                            )
                            fixed_count += 1
                            self.log(f"   ✅ [PASS 2 THÀNH CÔNG] Đã phục hồi và thay thế Chương {d_chap}: {saved_path}")
                            continue
                    
                    res_chap_u, res_menu_u = self.resolve_chapter_url(d_chap, fallback_url=d_url, driver=driver)
                    final_fail_u = res_chap_u or d_url or res_menu_u
                    if final_fail_u:
                        item["url"] = final_fail_u
                        self.attach_url_to_chapter_marker(directory, d_chap, final_fail_u, out_format=out_format)
                    remaining_deferred.append(item)
                    self.log(f"   ❌ [PASS 2] Chương {d_chap} vẫn chưa thể tải được sau khi quét vét.{f' (Link: {final_fail_u})' if final_fail_u else ''}")
                except Exception as e:
                    res_chap_u, res_menu_u = self.resolve_chapter_url(d_chap, fallback_url=d_url, driver=driver)
                    final_fail_u = res_chap_u or d_url or res_menu_u
                    if final_fail_u:
                        item["url"] = final_fail_u
                        self.attach_url_to_chapter_marker(directory, d_chap, final_fail_u, out_format=out_format)
                    remaining_deferred.append(item)
                    self.log(f"   ⚠️ [PASS 2] Lỗi khi thử lại Chương {d_chap}: {e}{f' (Link: {final_fail_u})' if final_fail_u else ''}")
            
            self.deferred_retry_chapters = remaining_deferred
            self.log(f"\n📊 [KẾT QUẢ PASS 2]: Đã cứu thành công {fixed_count}/{len(deferred_list)} chương tạm hoãn.")
            if remaining_deferred:
                rem_chaps_str = ", ".join(
                    f"Chương {it['chap_num']} ({it['url']})" if it.get('url') else f"Chương {it['chap_num']}"
                    for it in remaining_deferred
                )
                self.log(f"⚠️ Vẫn còn {len(remaining_deferred)} chương cần kiểm tra: {rem_chaps_str}")

        # Nếu cào xong bình thường (không bị dừng), chỉ cào tiếp mới đối soát đổi tên hoàn thành
        if not getattr(self, 'is_stopped', False) and driver and is_crawling_next:
            try:
                directory = self.check_and_apply_completion_rename(driver, directory, last_title=getattr(self, 'last_saved_title', '') or title_text, is_crawling_next=True)
            except Exception:
                pass

        # Đổi tên file cuối cùng nếu dừng sớm (ví dụ ch81-ch84.txt hoặc ch81-ch84-p2.txt)
        try:
            if "Cũ" in out_format and hasattr(self, 'last_saved_chap') and hasattr(self, 'last_saved_filename') and self.last_saved_filename:
                old_filepath = os.path.join(directory, str(self.last_saved_filename))
                m_part_suf = re.search(r'(-p\d+)\.txt$', str(self.last_saved_filename), re.IGNORECASE)
                part_suf = m_part_suf.group(1) if m_part_suf else ""
                group_start = max(1, ((max(self.last_saved_chap, 1) - 1) // 10) * 10 + 1)
                if self.last_saved_chap < (group_start + 9):
                    new_filename = f"ch{group_start}-ch{self.last_saved_chap}{part_suf}.txt"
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

            if should_close and getattr(self, 'driver', None):
                if hasattr(self, 'safe_quit_driver'):
                    self.safe_quit_driver()
                else:
                    try:
                        self.driver.quit()
                    except:
                        pass
                    self.driver = None
                    self.clear_browser_session()
                self.log("🌐 Đã đóng trình duyệt.")
            else:
                self.log("🌐 Trình duyệt vẫn đang mở để bạn có thể cào tiếp truyện khác.")
            
            # Tự động làm sạch bộ nhớ phiên cũ để sẵn sàng cào tiếp truyện khác mà không cần khởi động lại tool
            if hasattr(self, 'reset_crawler_session_state'):
                self.reset_crawler_session_state(clear_organizer=True)
            try:
                import gc
                gc.collect()
            except Exception:
                pass

            # Tự động kích hoạt chuyển sang truyện tiếp theo nếu đang chạy hàng loạt theo danh sách TXT
            if not getattr(self, 'is_stopped', False) and getattr(self, 'is_running_batch', False):
                if hasattr(self, 'check_and_run_next_in_batch'):
                    self.safe_emit_run_on_main(self.check_and_run_next_in_batch)
        except RuntimeError:
            # Qt widget đã bị xóa (cửa sổ đã đóng) — bỏ qua cleanup
            pass
        finally:
            self.is_stopped = True
            self.is_crawling = False
            self.is_paused = False
            self.is_auto_start_mode = False
            self.safe_emit_run_on_main(lambda: self.set_scraping_ui_state(False))
            self.safe_emit_run_on_main(lambda: self.refresh_btn.setEnabled(True) if hasattr(self, 'refresh_btn') else None)
            self.safe_emit_run_on_main(lambda: self.stop_btn.setEnabled(False) if hasattr(self, 'stop_btn') else None)
            self.safe_emit_run_on_main(lambda: self.pause_btn.setEnabled(False) if hasattr(self, 'pause_btn') else None)
            self.safe_emit_run_on_main(lambda: self.pause_btn.setText("⏸ TẠM DỪNG") if hasattr(self, 'pause_btn') else None)

    def extract_chapter_content_from_page(self, driver, expected_chap_num=None):
        """
        Trích xuất và làm sạch nội dung cùng tiêu đề của chương đang mở trên trình duyệt.
        Bóc tách các bẫy tàng hình, giải mã font STV và trả về (title_text, content).
        """
        from bs4 import BeautifulSoup
        pass
        
        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')
        
        title_tag = soup.find(id='bookchapnameholder')
        raw_title = title_tag.text.strip() if title_tag else ""
        _ex_cid = ""
        try:
            _ex_cid = str(driver.execute_script("return window.currentid || '';") or '')
            if not _ex_cid:
                _m_ex = re.search(r'/(?:ttruyen|truyen)/[^/]+/[^/]+/[^/]+/(\d+)/?', driver.current_url)
                if _m_ex: _ex_cid = _m_ex.group(1)
        except Exception:
            pass
        title_text = self.get_canonical_chapter_title(expected_chap_num or 1, raw_title, cur_cid=_ex_cid)
        
        content_container = soup.find('div', id='content-container')
        content_block = None
        if content_container:
            content_block = (
                content_container.find('div', class_='contentbox') or
                content_container.find('div', id=re.compile(r'^cld-')) or
                content_container.find('div', id='maincontent') or
                content_container
            )
        if not content_block:
            content_block = content_container or soup.find('body') or soup

        for tag in content_block(['script', 'style', 'nav', 'article', 'iframe', 'ins', 'button', 'noscript']):
            tag.decompose()

        for decoy in content_block.find_all(True):
            if not decoy or not decoy.name: continue
            if decoy.has_attr('hd') or decoy.has_attr('tag') or decoy.has_attr('hidden'):
                decoy.decompose()
                continue
            c_list = decoy.get('class') or []
            if any(c in ['ielement', 'hidden-text', 'decoy', 'noise'] for c in c_list):
                decoy.decompose()
                continue
            st_val = (decoy.get('style') or '').lower().replace(' ', '')
            if ('font-size:1px' in st_val or 'font-size:0' in st_val or 
                'color:transparent' in st_val or 'rgba(0,0,0,0)' in st_val or
                'display:none' in st_val or 'visibility:hidden' in st_val or
                'opacity:0' in st_val or 'width:1px;overflow:hidden' in st_val):
                decoy.decompose()
                continue

        for img in content_block.find_all('img'):
            img_alt = (img.get('alt') or img.get('title') or '').strip()
            desc = img_alt if img_alt else "Tranh minh họa"
            img.replace_with(f"\n[Ảnh minh họa: {desc}]\n")

        for junk in content_block.select('.volumePicture, .ad_content, a[href*="uukanshu"], a[href*="aikanshu"], a[href*="69shu"], a[href*="biquge"]'):
            junk.decompose()
        for a_tag in content_block.find_all('a'):
            a_txt = a_tag.get_text(strip=True).lower()
            if 'http' in a_txt or 'www.' in a_txt or '.com' in a_txt or 'nhấp vào' in a_txt or 'nội dung không đầy đủ' in a_txt:
                a_tag.decompose()
            else:
                a_tag.unwrap()

        for br in content_block.find_all('br'): br.replace_with('\n')
        for p in content_block.find_all('p'):
            p.insert_before('\n'); p.insert_after('\n'); p.unwrap()
        for div in content_block.find_all('div'):
            div.insert_before('\n'); div.insert_after('\n'); div.unwrap()
            
        raw_text = content_block.get_text(separator=" ")
        raw_text = raw_text.replace("_i_", "~")
        raw_text = re.sub(r'https?://\S+|www\.\S+', '', raw_text)
        raw_text = re.sub(r'Truyện được (?:đăng|dịch) tại\s+\S+', '', raw_text, flags=re.IGNORECASE)
        raw_text = re.sub(r'Đọc truyện tại\s+\S+', '', raw_text, flags=re.IGNORECASE)
        raw_text = re.sub(r'Đọc trên web để có chất lượng dịch cao và ủng hộ website\.?', '', raw_text, flags=re.IGNORECASE)
        
        lines = []
        for line in raw_text.split('\n'):
            clean_line = " ".join(line.split())
            if clean_line:
                lower_l = clean_line.lower()
                if "nội dung không đầy đủ? nhấp vào đây" in lower_l or "nhấp vào để tải chương" in lower_l:
                    continue
                lines.append(clean_line)
        
        cleaned_lines = self.clean_chapter_header(lines, title_text)
        content = "\n\n".join(cleaned_lines)
        
        content = decode_sangtacviet_font(driver, content, logger=self.log)
        title_text = decode_sangtacviet_font(driver, title_text, logger=None)
        return title_text, content

    def start_refill_missing_chapters(self, missing_items, directory=None):
        """Khởi động luồng chạy cào bù các chương bị thiếu / đánh dấu lỗi (độc lập với cào bình thường)."""
        if getattr(self, 'is_refilling', False):
            self.log("⚠️ Tiến trình cào bù đang chạy rồi!")
            return
        if getattr(self, 'is_crawling', False):
            self.log("⚠️ Đang có tiến trình cào bình thường đang chạy, không thể chạy cào bù song song!")
            return
        if not missing_items:
            self.log("⚠️ Không có chương nào được chọn để cào bù.")
            return

        if hasattr(self, 'url_debounce_timer') and self.url_debounce_timer.isActive():
            self.url_debounce_timer.stop()

        if not directory:
            directory = self.save_dir.get().strip() if hasattr(self, 'save_dir') else ""
        if not directory or not os.path.exists(directory):
            QMessageBox.warning(self, "Lỗi Thư Mục", "Không tìm thấy thư mục truyện hợp lệ để cào bù!")
            return

        url = self.url_entry.text().strip() if hasattr(self, 'url_entry') else ""
        if not url:
            thong_tin_file = os.path.join(directory, "thong_tin_truyen.json")
            if os.path.exists(thong_tin_file):
                try:
                    with open(thong_tin_file, 'r', encoding='utf-8') as f:
                        url = json.load(f).get("link_nguon", "")
                except Exception:
                    pass
            if not url:
                hist_file = os.path.join(directory, "lich_su_cao.json")
                if os.path.exists(hist_file):
                    try:
                        with open(hist_file, 'r', encoding='utf-8') as f:
                            url = json.load(f).get("novel_url", "")
                    except Exception:
                        pass
            if not url:
                for it in missing_items:
                    cand_u = (it.get('novel_url') or it.get('url') or '').strip()
                    if cand_u:
                        ident_c = extract_stv_novel_identity(cand_u)
                        url = ident_c.get('menu_url') or cand_u
                        break

        if not url:
            QMessageBox.warning(
                self,
                "Thiếu Link Truyện",
                "Hệ thống không tìm thấy Link truyện SangTacViet của bộ truyện này.\n"
                "Vui lòng dán Link truyện vào ô 'Link truyện' rồi bấm lại nút '🩹 Cào Bù Chương Thiếu'!"
            )
            if hasattr(self, 'url_entry'):
                self.url_entry.setFocus()
            return

        if hasattr(self, 'set_url_entry_silently'):
            if hasattr(self, 'url_entry') and not self.url_entry.text().strip():
                self.set_url_entry_silently(url)
            else:
                self._last_checked_url = extract_stv_novel_identity(url).get('menu_url') or normalize_stv_url(url)
        elif hasattr(self, 'url_entry') and not self.url_entry.text().strip():
            self.url_entry.blockSignals(True)
            self.url_entry.setText(url)
            self.url_entry.blockSignals(False)

        out_format = self.format_var.get() if hasattr(self, 'format_var') else "Cũ"

        # Khóa cờ tự động / cào nối tiếp để chỉ chạy cào bù, tuyệt đối không kích hoạt cào bình thường
        self.is_refilling = True
        self.is_auto_start_mode = False
        self.is_running_batch = False
        self.is_crawling_next = False
        self.is_stopped = False
        self.is_paused = False
        self.pause_event.set()
        self.set_scraping_ui_state(True)
        if hasattr(self, 'run_btn') and self.run_btn:
            self.run_btn.setEnabled(False)
            self.run_btn.setText("🩹 ĐANG CÀO BÙ...")
        self.pause_btn.setEnabled(True)
        if hasattr(self, 'stop_btn'):
            self.stop_btn.setEnabled(True)
        if hasattr(self, 'btn_refill_missing'):
            self.btn_refill_missing.setEnabled(False)

        threading.Thread(
            target=self._run_refill_missing_chapters_thread,
            args=(missing_items, directory, url, out_format),
            daemon=True
        ).start()

    def _refill_try_click_load(self, driver):
        """Click nút 'Nhấp vào để tải chương' nếu trang STV yêu cầu bấm để nạp nội dung."""
        try:
            driver.execute_script(r"""
                let c = document.getElementById('content-container');
                if (c && (c.innerText || '').toLowerCase().includes('nhấp vào để tải chương')) {
                    let target = c.querySelector('center, a, button') || c;
                    target.click();
                }
            """)
        except Exception:
            pass

    def _refill_check_page_entered(self, driver, expected_host="", expected_bookid=""):
        """
        Kiểm tra sau khi truy cập link chương xem trình duyệt có vào được trang đọc hợp lệ không.
        Trả về tuple: (entered: bool, fail_reason: str)
        """
        try:
            cur_u = (driver.current_url or "").strip()
        except Exception as e:
            return False, f"Không đọc được URL trình duyệt ({e})"

        if not cur_u or cur_u.startswith(("about:", "data:", "chrome:", "chrome-error:")):
            return False, f"Không vào được trang ({cur_u or 'trống'})"

        try:
            page_diag = driver.execute_script(r"""
                let title = (document.title || '').toLowerCase();
                let bodyText = (document.body ? (document.body.innerText || '') : '').trim();
                let bodyLower = bodyText.toLowerCase();
                let pathParts = window.location.pathname.split('/').filter(Boolean);
                let hasReader = !!(document.getElementById('content-container') || document.getElementById('bookchapnameholder'));
                let hasMenu = !!(document.getElementById('chapterlist') || document.getElementById('chaptercontainerinner') || document.querySelector('.listchapitem'));
                let isReaderPath = pathParts.length >= 5 && pathParts[4] !== '0' && pathParts[4] !== '1';
                return {
                    title: title,
                    bodyLen: bodyText.length,
                    bodyHead: bodyLower.slice(0, 300),
                    hasReader: hasReader,
                    hasMenu: hasMenu,
                    isReaderPath: isReaderPath,
                    pathParts: pathParts
                };
            """)
        except Exception as e:
            return False, f"Không kiểm tra được DOM trang ({e})"

        if not page_diag:
            return False, "Trang trả về DOM rỗng"

        body_head = page_diag.get("bodyHead", "")
        page_title = page_diag.get("title", "")
        if any(err in body_head for err in ("this site can’t be reached", "this site can't be reached", "err_connection", "err_name_not_resolved", "502 bad gateway", "503 service", "504 gateway", "404 not found")) or "404" in page_title and page_diag.get("bodyLen", 0) < 300:
            return False, "Trang báo lỗi kết nối / HTTP (404/502/503/504)"

        cur_ident = extract_stv_novel_identity(cur_u)
        if expected_host and cur_ident.get("host") and cur_ident["host"].lower() != expected_host.lower():
            return False, f"Bị chuyển hướng sang nguồn khác ({cur_ident['host']})"
        if expected_bookid and cur_ident.get("bookid") and str(cur_ident["bookid"]) != str(expected_bookid):
            return False, f"Bị chuyển hướng sang truyện khác (ID {cur_ident['bookid']})"

        if not page_diag.get("hasReader") and page_diag.get("hasMenu") and not page_diag.get("isReaderPath"):
            return False, "Link chuyển hướng về trang Mục Lục (không vào được trang đọc chương)"

        return True, "Đã vào được trang chương"

    def _refill_try_load_chapter(self, driver, target_url, target_chap, is_direct_link=True, expected_host="", expected_bookid=""):
        """
        Truy cập link chương, kiểm tra xem có vào được không, có load được nội dung không,
        và bóc tách nội dung trả về (ok: bool, title_text: str, content: str, reason: str, is_permanent: bool).
        """
        if target_url:
            try:
                driver.get(target_url)
                self.wait_for_page(2.0)
            except Exception as e_nav:
                return False, "", "", f"Không vào được link ({str(e_nav).splitlines()[0]})", False

        entered, enter_reason = self._refill_check_page_entered(driver, expected_host=expected_host, expected_bookid=expected_bookid)
        if not entered:
            return False, "", "", enter_reason, False

        self.try_solve_stv_captcha(driver)
        self._refill_try_click_load(driver)

        check_chap = None if is_direct_link else target_chap
        is_ready = False
        last_status = {}

        for _ in range(7):
            if getattr(self, 'is_stopped', False):
                return False, "", "", "Đã dừng bởi người dùng", False
            self._refill_try_click_load(driver)
            cur_st = self.get_stv_chapter_status(driver, current_chap=check_chap)
            last_status = cur_st
            if cur_st.get('ready'):
                is_ready = True
                break
            st_code = cur_st.get('status')
            if st_code == 'paywall' or cur_st.get('is_permanent'):
                return False, "", "", cur_st.get('reason') or "Chương bị khóa / yêu cầu VIP", True
            if st_code == 'stv_load_failed':
                r_low = (cur_st.get('reason') or '').lower()
                if any(kw in r_low for kw in ('nhạy cảm', 'bị khóa', 'đã bị xóa', 'không tồn tại', 'chưa ra')):
                    return False, "", "", cur_st.get('reason') or "Nội dung bị khóa từ nguồn", True
                break
            if st_code == 'error_4002':
                break
            if st_code == 'captcha':
                self.try_solve_stv_captcha(driver)
            time.sleep(1.2)

        # Nếu gặp 4002 / loading / tải thất bại tạm thời -> thử Rescan + F5 tối đa 2 lần
        if not is_ready and not getattr(self, 'is_stopped', False):
            for retry_idx in range(1, 3):
                st_code = last_status.get('status')
                self.log(f"   🔄 Thử nạp lại & Rescan lần {retry_idx}/2 ({last_status.get('reason', 'Chưa sẵn sàng')})...")
                try:
                    if st_code in ('error_4002', 'stv_load_failed', 'loading'):
                        self.trigger_stv_rescan(driver)
                        time.sleep(2.5 if st_code == 'stv_load_failed' else 4.0)
                    driver.refresh()
                    self.wait_for_page(2.5)
                    self.try_solve_stv_captcha(driver)
                    self._refill_try_click_load(driver)
                    for _ in range(4):
                        cur_st = self.get_stv_chapter_status(driver, current_chap=check_chap)
                        last_status = cur_st
                        if cur_st.get('ready'):
                            is_ready = True
                            break
                        if cur_st.get('status') == 'paywall' or cur_st.get('is_permanent'):
                            return False, "", "", cur_st.get('reason') or "Chương bị khóa / yêu cầu VIP", True
                        time.sleep(1.0)
                    if is_ready:
                        break
                except Exception:
                    pass

        if not is_ready:
            return False, "", "", last_status.get('reason') or "Không load được nội dung chương", False

        try:
            title_text, content = self.extract_chapter_content_from_page(driver, expected_chap_num=target_chap)
        except Exception as e_ext:
            return False, "", "", f"Lỗi bóc tách nội dung: {e_ext}", False

        clean_c = content.strip()
        len_c = len(clean_c)
        if len_c < 20 and "[Ảnh minh họa" not in clean_c:
            return False, title_text, clean_c, f"Nội dung quá ngắn/rỗng ({len_c} ký tự)", False

        low_c = clean_c.lower()
        if any(err_marker in low_c for err_marker in ("[nội dung chương chưa tải được", "tải chương thất bại", "mã lỗi 4002", "nhấp vào để tải chương")) and len_c < 250:
            return False, title_text, clean_c, "Trang vẫn chỉ hiển thị thông báo lỗi tải chương", False

        return True, title_text, clean_c, "OK", False

    def _run_refill_missing_chapters_thread(self, missing_items, directory, url, out_format):
        try:
            self.log("\n" + "="*80)
            self.log(f"🩹 BẮT ĐẦU CÀO BÙ {len(missing_items)} CHƯƠNG THIẾU / ĐÁNH DẤU LỖI")
            self.log(f"📁 Thư mục lưu: {directory}")
            self.log(f"🔗 Link truyện: {url}")
            self.log("="*80 + "\n")

            driver = self.get_or_create_driver(is_initial=True)
            if not driver:
                self.log("❌ Không thể kết nối hoặc khởi tạo trình duyệt Chrome!")
                return

            # Làm sạch trạng thái đối soát cũ để cào bù không bị chặn bởi visited_cids / stale DOM
            self.visited_cids = set()
            self.visited_urls = set()
            self.stv_last_read_info = None
            self.chapter_organizer = None

            ident = extract_stv_novel_identity(url)
            host = ident.get('host', '')
            bookid = ident.get('bookid', '')
            subid = ident.get('subid', '1')
            menu_url = ident.get('menu_url') or normalize_stv_url(url)
            self.target_source_identity = ident
            self.stv_menu_url = menu_url

            # Kiểm tra xem mục lục hiện tại có khớp bộ truyện đang cào bù không
            canon_list = getattr(self, 'stv_canonical_chapters', None)
            if canon_list and host and bookid:
                canon_list = self.validate_and_filter_canonical_chapters(canon_list, host, bookid)
                self.stv_canonical_chapters = canon_list if canon_list else None
            else:
                canon_list = None

            def _ensure_canon_list():
                nonlocal canon_list
                if canon_list:
                    return canon_list
                self.log("⏳ Đang nạp danh sách mục lục chuẩn từ SangTacViet...")
                if host and bookid:
                    canon_list = self.get_stv_canonical_chapters(driver, host, bookid, subid)
                    if canon_list:
                        canon_list = self.validate_and_filter_canonical_chapters(canon_list, host, bookid)
                    self.stv_canonical_chapters = canon_list
                if not canon_list and menu_url:
                    try:
                        driver.get(menu_url)
                        self.wait_for_page(3.0)
                        canon_list = self.get_stv_canonical_chapters(driver, host, bookid, subid)
                        if canon_list:
                            canon_list = self.validate_and_filter_canonical_chapters(canon_list, host, bookid)
                        self.stv_canonical_chapters = canon_list
                    except Exception:
                        pass
                if canon_list:
                    self.log(f"📚 Mục lục chuẩn STV có {len(canon_list)} chương.")
                else:
                    self.log("⚠️ Không lấy được mục lục qua API STV, sẽ điều hướng từ Menu DOM của web.")
                return canon_list

            # Chỉ nạp mục lục ngay từ đầu nếu có ít nhất 1 chương chưa có link chỉ định sẵn
            has_unlinked_item = any(not (it.get('url') or '').strip() for it in missing_items)
            if has_unlinked_item and not canon_list:
                _ensure_canon_list()

            total_missing = len(missing_items)
            success_count = 0

            for idx, item in enumerate(missing_items, 1):
                if getattr(self, 'is_stopped', False):
                    self.log("\n⏹ QUÁ TRÌNH CÀO BÙ ĐÃ BỊ DỪNG!")
                    break
                self.pause_event.wait()

                target_chap = item.get('chap_num')
                orig_title = item.get('title', f"Chương {target_chap}")
                file_name = item.get('file', '')
                direct_url = (item.get('url') or '').strip()
                if direct_url and not direct_url.startswith(('http://', 'https://')):
                    direct_url = urllib.parse.urljoin(menu_url or "https://sangtacviet.pro", direct_url)

                self.log(f"\n👉 [{idx}/{total_missing}] Đang cào bù: Chương {target_chap} ({orig_title}) -> {file_name}")

                ok = False
                title_text = ""
                content = ""
                fail_reason = ""
                is_perm = False
                used_url = direct_url

                # --- BƯỚC 1: ƯU TIÊN TRUY CẬP LINK CHỈ ĐỊNH SẴN NẾU CÓ ---
                if direct_url:
                    self.log(f"   🔗 [Link chỉ định sẵn] Truy cập: {direct_url}")
                    ok, title_text, content, fail_reason, is_perm = self._refill_try_load_chapter(
                        driver, direct_url, target_chap,
                        is_direct_link=True, expected_host=host, expected_bookid=bookid
                    )
                    if not ok:
                        self.log(f"   ⚠️ Link chỉ định chưa lấy được nội dung ({fail_reason}).")

                # --- BƯỚC 2: DỰ PHÒNG QUA MỤC LỤC CHUẨN / MENU NẾU CHƯA CÓ LINK HOẶC LINK CŨ LỖI TẠM THỜI ---
                if not ok and not is_perm and not getattr(self, 'is_stopped', False):
                    _ensure_canon_list()
                    canon_item = None
                    if canon_list:
                        canon_item = self.find_canonical_chapter(target_chap)
                        if not canon_item:
                            for c_it in canon_list:
                                if c_it.get('chap_num') == target_chap:
                                    canon_item = c_it
                                    break
                        if not canon_item and target_chap is not None:
                            has_ch0 = (canon_list[0].get('chap_num') == 0) if canon_list else False
                            c_idx = target_chap if has_ch0 else (target_chap - 1)
                            if 0 <= c_idx < len(canon_list):
                                canon_item = canon_list[c_idx]

                    toc_url = None
                    if canon_item and canon_item.get('url'):
                        toc_url = canon_item['url']
                        if not toc_url.startswith('http'):
                            toc_url = urllib.parse.urljoin(menu_url or "https://sangtacviet.pro", toc_url)

                    if toc_url and toc_url.rstrip('/') != direct_url.rstrip('/'):
                        used_url = toc_url
                        self.log(f"   🔗 Điều hướng URL từ mục lục: {toc_url}")
                        ok, title_text, content, fail_reason, is_perm = self._refill_try_load_chapter(
                            driver, toc_url, target_chap,
                            is_direct_link=False, expected_host=host, expected_bookid=bookid
                        )
                    elif not direct_url:
                        self.log(f"   🔄 Thử mở Chương {target_chap} từ Menu Mục Lục...")
                        if menu_url:
                            try:
                                driver.get(menu_url)
                                self.wait_for_page(2.5)
                            except Exception:
                                pass
                        nav_ok, cur_u = self.navigate_stv_chapter_from_menu(driver, target_chap, canon_target=canon_item)
                        if nav_ok:
                            used_url = cur_u or used_url
                            ok, title_text, content, fail_reason, is_perm = self._refill_try_load_chapter(
                                driver, None, target_chap,
                                is_direct_link=False, expected_host=host, expected_bookid=bookid
                            )
                        else:
                            fail_reason = f"Không tìm thấy Chương {target_chap} trong Menu Mục Lục"

                if not ok:
                    self.log(f"   ❌ Bỏ qua Chương {target_chap}: {fail_reason}")
                    if used_url and hasattr(self, 'attach_url_to_chapter_marker'):
                        if self.attach_url_to_chapter_marker(directory, target_chap, used_url, out_format=out_format, file_hint=file_name):
                            self.log(f"   🔗 Đã gán link chương bị lỗi vào file để tiện cào lại: {used_url}")
                    continue

                # --- BƯỚC 3: ĐỔ NỘI DUNG LẤY ĐƯỢC TRẢ VÀO CHỖ BỊ KHUYẾT ---
                saved_file = self.update_or_replace_chapter_in_file(
                    directory=directory,
                    chap_num=target_chap,
                    title_text=title_text or orig_title,
                    content=content,
                    out_format=out_format,
                    add_title=self.add_title_var.get() if hasattr(self, 'add_title_var') else True,
                    file_hint=file_name
                )

                if saved_file:
                    success_count += 1
                    self.log(f"   ✅ [CÀO BÙ THÀNH CÔNG]: Đã điền Chương {target_chap}: '{title_text}' vào {saved_file} ({len(content)} ký tự)!")
                    try:
                        self.update_live_preview(f"[Cào bù] {title_text}", content)
                    except Exception:
                        pass
                else:
                    self.log(f"   ❌ Lỗi ghi file khi lưu Chương {target_chap}!")

                time.sleep(0.8)

            self.log("\n" + "="*80)
            self.log(f"🎉 TỔNG KẾT: Đã cào bù thành công {success_count}/{total_missing} chương thiếu!")
            self.log("="*80 + "\n")

            # Cập nhật thời gian trong lich_su_cao.json mà KHÔNG ghi đè lùi last_global_chap
            if success_count > 0:
                try:
                    hist_file = os.path.join(directory, "lich_su_cao.json")
                    if os.path.exists(hist_file):
                        with open(hist_file, 'r', encoding='utf-8') as hf:
                            h_data = json.load(hf)
                        h_data["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                        with open(hist_file, 'w', encoding='utf-8') as hf:
                            json.dump(h_data, hf, ensure_ascii=False, indent=2)
                except Exception:
                    pass

        except Exception as e_refill:
            self.log(f"❌ Lỗi trong quá trình cào bù: {e_refill}")
        finally:
            self.is_refilling = False
            self.is_stopped = True
            self.is_paused = False
            self.safe_emit_run_on_main(lambda: self.set_scraping_ui_state(False))
            self.safe_emit_run_on_main(lambda: self.run_btn.setEnabled(True))
            self.safe_emit_run_on_main(lambda: self.pause_btn.setEnabled(False))
            self.safe_emit_run_on_main(lambda: self.stop_btn.setEnabled(False) if hasattr(self, 'stop_btn') else None)
            if hasattr(self, 'btn_refill_missing'):
                self.safe_emit_run_on_main(lambda: self.btn_refill_missing.setEnabled(True))




# =====================================================================
# MODULE: giaodien/hopthoai.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Mixin các hộp thoại tương tác người dùng và nhận diện lịch sử truyện cũ trên SangTacViet.
"""

import os
import re
import json
import time
import threading

from PyQt6.QtWidgets import (
    QWidget,
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QTextEdit,
    QGroupBox,
    QMessageBox,
    QFileDialog,
    QTableWidget,
    QTableWidgetItem,
    QCheckBox,
    QHeaderView,
)
from PyQt6.QtCore import Qt



class DialogsMixin:
    """Mixin cung cấp các hộp thoại xác nhận truyện cũ, duyệt lịch sử cào, chọn thư mục và nhập thủ công."""

    def prompt_confirm_old_novel_chapter(self, max_scraped, latest_title, meta, directory=None):
        """
        Hỏi người dùng xác nhận link truyện và số chương khi phát hiện thư mục truyện cũ chưa có lich_su_cao.json.
        Hiển thị hộp thoại cho phép đối soát/sửa lại link truyện và số chương cào tiếp.
        """
        auto_start = max_scraped + 1
        part_info = f" (Phần {meta.get('latest_part')})" if meta.get('has_parts') and meta.get('latest_part') else ""
        folder_name = os.path.basename(directory) if directory else (self.novel_name_var.get() if hasattr(self, 'novel_name_var') else "Truyện cũ")
        
        # Lấy link hiện có trên giao diện
        current_url = self.url_entry.text().strip() if hasattr(self, 'url_entry') else ""
        
        dlg = QDialog(self)
        dlg.setWindowTitle("🔍 Nhận định & Xác nhận Link Truyện Cũ")
        dlg.resize(640, 360)
        center_popup_on_tool(dlg, self)
        
        layout = QVBoxLayout(dlg)
        layout.setSpacing(10)
        
        lbl_header = QLabel(
            "<b>⚠️ PHÁT HIỆN THƯ MỤC TRUYỆN CŨ (CHƯA CÓ FILE DỮ LIỆU JSON)</b><br>"
            "<span style='color: #bbb;'>Hệ thống đã quét các file .txt cũ. Để tránh cào nhầm vào truyện khác, "
            "vui lòng kiểm tra kỹ Link truyện và Số chương cào tiếp:</span>"
        )
        lbl_header.setWordWrap(True)
        layout.addWidget(lbl_header)
        
        grp_info = QGroupBox("Kết quả nhận diện từ file .txt cũ:")
        grp_layout = QVBoxLayout(grp_info)
        
        lbl_folder = QLabel(f"📁 <b>Thư mục:</b> {folder_name}")
        lbl_chap = QLabel(f"📖 <b>Đã cào đến:</b> Chương {max_scraped}{part_info} — <i>{latest_title or 'Chưa rõ tiêu đề'}</i>")
        lbl_next = QLabel(f"🚀 <b>Dự kiến cào tiếp từ:</b> <span style='color: #4CAF50; font-weight: bold;'>Chương {auto_start}</span>")
        
        grp_layout.addWidget(lbl_folder)
        grp_layout.addWidget(lbl_chap)
        grp_layout.addWidget(lbl_next)
        layout.addWidget(grp_info)
        
        lbl_url_title = QLabel("🔗 <b>Link truyện SangTacViet (URL) cào tiếp:</b>")
        layout.addWidget(lbl_url_title)
        
        txt_url = QLineEdit(dlg)
        txt_url.setPlaceholderText("Dán link truyện SangTacViet tại đây (ví dụ: https://sangtacviet.pro/truyen/...)")
        txt_url.setText(current_url)
        txt_url.setStyleSheet("padding: 6px; font-size: 12px; border: 1px solid #555; border-radius: 4px;")
        layout.addWidget(txt_url)
        
        lbl_url_note = QLabel(
            "<span style='color: #FF9800; font-size: 11px;'>* Chú ý: Nếu ô trên đang là link của truyện khác hoặc đang trống, hãy dán lại link truyện đúng vào đây.</span>"
        )
        lbl_url_note.setWordWrap(True)
        layout.addWidget(lbl_url_note)
        
        btn_layout = QHBoxLayout()
        btn_cancel = QPushButton("✏️ Không đúng (Để tôi tự nhập lại)")
        btn_confirm = QPushButton(f"✅ Đúng Link && Bắt đầu từ Chương {auto_start}")
        btn_confirm.setObjectName("accent")
        btn_confirm.setStyleSheet("background-color: #2E7D32; color: white; font-weight: bold; padding: 8px 16px; border-radius: 4px;")
        
        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_confirm)
        layout.addLayout(btn_layout)
        
        confirmed = [False]
        final_url = [""]
        
        def on_confirm():
            u = txt_url.text().strip()
            if not u:
                QMessageBox.warning(dlg, "Thiếu Link truyện", "Vui lòng dán Link truyện SangTacViet vào ô trên trước khi xác nhận!")
                txt_url.setFocus()
                return
            confirmed[0] = True
            final_url[0] = u
            dlg.accept()
            
        def on_cancel():
            confirmed[0] = False
            dlg.reject()
            
        btn_confirm.clicked.connect(on_confirm)
        btn_cancel.clicked.connect(on_cancel)
        
        dlg.exec()
        
        if confirmed[0]:
            confirmed_link = final_url[0]
            if hasattr(self, 'url_entry'):
                self.url_entry.setText(confirmed_link)
            if hasattr(self, 'start_chap_entry'):
                self.start_chap_entry.setText(str(auto_start))
                self.start_chap_entry.setStyleSheet("")
                
            hint_text = f"✅ Đã xác nhận: Link chuẩn & Cào tiếp từ Chương {auto_start} (Đã cào {max_scraped} chương cũ)."
            if hasattr(self, 'lbl_detect_hint'):
                self.lbl_detect_hint.setText(hint_text)
                self.lbl_detect_hint.setStyleSheet("color: #4CAF50; font-size: 11px; font-weight: bold; padding: 2px;")
                self.lbl_detect_hint.show()
            self.log(f"[*] {hint_text}")
            self.log(f"[*] Link truyện đã xác nhận: {confirmed_link}")
            
            # Tự động tạo và lưu lich_su_cao.json để biến truyện cũ thành dạng mới
            if directory and os.path.exists(directory):
                self.save_crawl_history(
                    directory=directory,
                    current_chap=max_scraped,
                    chap_info={'part': meta.get('latest_part', 1), 'chap_in_part': max_scraped, 'type': 'main'},
                    title_text=latest_title,
                    filename=meta.get('latest_file', '')
                )
                self.log("💾 Đã khởi tạo 'lich_su_cao.json' chuẩn hóa cho thư mục này (lần sau sẽ tự động nhận diện 100%)!")
            return True
        else:
            hint_text = "⚠️ Vui lòng kiểm tra lại Link truyện và nhập số chương bạn muốn bắt đầu cào vào ô 'Từ chương số'!"
            if hasattr(self, 'lbl_detect_hint'):
                self.lbl_detect_hint.setText(hint_text)
                self.lbl_detect_hint.setStyleSheet("color: #FF9800; font-size: 11px; font-weight: bold; padding: 2px;")
                self.lbl_detect_hint.show()
            if hasattr(self, 'start_chap_entry'):
                self.start_chap_entry.setStyleSheet("border: 2px solid #FF9800; font-weight: bold; background-color: #332b1a;")
                self.start_chap_entry.setFocus()
                self.start_chap_entry.selectAll()
            self.log(f"⚠️ {hint_text}")
            return False


    def get_novel_history(self, directory, out_format=None):
        if not directory:
            return 0, "", "", {}
        directory = os.path.normpath(str(directory).strip())
        if not os.path.exists(directory):
            return 0, "", "", {}

        hist_file = os.path.join(directory, "lich_su_cao.json")
        hist_data = None
        if os.path.exists(hist_file):
            try:
                with open(hist_file, 'r', encoding='utf-8') as f:
                    hist_data = json.load(f)
            except Exception:
                pass

        # 1. Kiểm tra Truyen_Gop.txt (Format Mới)
        merged_file = os.path.join(directory, "Truyen_Gop.txt")
        if os.path.exists(merged_file):
            try:
                with open(merged_file, 'r', encoding='utf-8', errors='ignore') as mf:
                    m_content = mf.read()
                    matches = list(re.finditer(r'(?:#ch:\s*)?(?:Chương|Chapter)\s*(\d+)', m_content, re.IGNORECASE))
                    if matches:
                        last_match = max(matches, key=lambda m: int(m.group(1)))
                        max_scraped = int(last_match.group(1))
                        start_pos = last_match.start()
                        text_after = m_content[start_pos + len(last_match.group(0)):]
                        next_match = re.search(r'(?:#ch:\s*)?(?:Chương|Chapter)\s*\d+', text_after, re.IGNORECASE)
                        if next_match:
                            end_pos = start_pos + len(last_match.group(0)) + next_match.start()
                            latest_content = m_content[start_pos:end_pos]
                        else:
                            latest_content = m_content[start_pos:]
                        return max_scraped, f"Chương {max_scraped}", latest_content.strip()[:1000], {
                            'format': 'gop', 
                            'has_parts': False,
                            'history_json': hist_data,
                            'is_old_unstructured': (hist_data is None and max_scraped > 0)
                        }
            except Exception:
                pass

        # 2. Quét các file .txt (Format Cũ: chia 10 chương/file)
        try:
            all_txt = [f for f in os.listdir(directory) if f.endswith('.txt') and not f.startswith('.') and f != 'Truyen_Gop.txt']
        except Exception:
            all_txt = []
        if not all_txt:
            if hist_data:
                return hist_data.get('last_global_chap', 0), hist_data.get('last_title', ''), hist_data.get('last_preview', ''), hist_data
            return 0, "", "", {}

        has_parts = any(re.match(r'^P\d+\-', f) or re.search(r'-p\d+\.txt$', f, re.IGNORECASE) for f in all_txt)
        total_chapters = 0
        max_chap_num = 0
        latest_file_path = None
        latest_file_time = 0
        parts_max = {}
        special_count = 0
        max_part_found = 1

        for f in all_txt:
            fpath = os.path.join(directory, f)
            mtime = os.path.getmtime(fpath)
            
            try:
                with open(fpath, 'r', encoding='utf-8', errors='ignore') as fl:
                    content = fl.read()
                raw_chunks = [c.strip() for c in content.split('-' * 50) if c.strip()]
                notice_tags = [
                    "[ĐÁNH DẤU CHƯƠNG: THÔNG BÁO",
                    "[CHƯƠNG PHỤ KHÔNG SỐ]",
                    "[ĐÁNH DẤU CHƯƠNG: CHƯƠNG PHỤ",
                    "[THÔNG BÁO / CHƯƠNG PHỤ KHÔNG SỐ]"
                ]
                main_chunks = [c for c in raw_chunks if not any(tag in c for tag in notice_tags)]
                sub_notice_count = len(raw_chunks) - len(main_chunks)
                num_chunks = len(main_chunks) if main_chunks else (0 if sub_notice_count > 0 else (1 if content.strip() else 0))
            except Exception:
                num_chunks = 0
                sub_notice_count = 0

            bname = f.lower()

            m_p_legacy = re.match(r'^P(\d+)\-', f)
            m_p_new = re.search(r'-p(\d+)\.txt$', f, re.IGNORECASE)
            p_num = int(m_p_legacy.group(1)) if m_p_legacy else (int(m_p_new.group(1)) if m_p_new else 1)
            if p_num > max_part_found:
                max_part_found = p_num

            if 'phu' in bname or 'ch0-ch0' in bname:
                special_count += num_chunks + sub_notice_count
            else:
                total_chapters += num_chunks
                m_ch = re.search(r'ch\d+-ch(\d+)(?:-p\d+)?\.txt$', f, re.IGNORECASE)
                if m_ch:
                    ch_num = int(m_ch.group(1))
                    parts_max[p_num] = max(parts_max.get(p_num, 0), ch_num)
                    if not has_parts:
                        max_chap_num = max(max_chap_num, ch_num)

            if mtime > latest_file_time:
                latest_file_time = mtime
                latest_file_path = fpath

        if not has_parts:
            final_total = max_chap_num if max_chap_num > 0 else total_chapters
        else:
            part_sum = sum(parts_max.values())
            final_total = max(part_sum, total_chapters)

        # Tự động sửa lỗi nếu lich_su_cao.json bị độn số do đếm nhầm chunk thông báo
        if hist_data:
            lf = hist_data.get('last_file', '')
            if lf:
                m_lf = re.search(r'ch\d+-ch(\d+)(?:-p\d+)?\.txt$', lf, re.IGNORECASE)
                if m_lf and not has_parts:
                    lf_max = int(m_lf.group(1))
                    if hist_data.get('last_global_chap', 0) > lf_max:
                        hist_data['last_global_chap'] = lf_max

        if hist_data and hist_data.get('last_global_chap', 0) >= final_total:
            final_total = hist_data['last_global_chap']
            if hist_data.get('last_file') and os.path.exists(os.path.join(directory, hist_data['last_file'])):
                latest_file_path = os.path.join(directory, hist_data['last_file'])

        latest_title = ""
        latest_content = ""
        if latest_file_path and os.path.exists(latest_file_path):
            try:
                with open(latest_file_path, 'r', encoding='utf-8', errors='ignore') as fl:
                    content = fl.read()
                chunks = [c.strip() for c in content.split('-' * 50) if c.strip()]
                if chunks:
                    latest_chunk = chunks[-1]
                    m_title = re.search(r'^Tiêu đề:\s*(.+)$', latest_chunk, re.MULTILINE)
                    if m_title:
                        latest_title = m_title.group(1).strip()
                    else:
                        cand_lines = [l.strip() for l in latest_chunk.splitlines() if l.strip() and not l.strip().startswith(('=', '-', '['))]
                        latest_title = cand_lines[0] if cand_lines else f"Chương {final_total}"
                    latest_content = latest_chunk
            except Exception:
                pass

        if not latest_title and hist_data:
            latest_title = hist_data.get('last_title', f"Chương {final_total}")
        if not latest_content and hist_data:
            latest_content = hist_data.get('last_preview', '')

        is_old_unstructured = (hist_data is None and final_total > 0)

        # Chỉ tự động cập nhật nếu ĐÃ CÓ sẵn file lịch sử json và có thay đổi
        if hist_data and final_total > 0 and hist_data.get("last_global_chap") != final_total:
            try:
                hist_data["last_global_chap"] = final_total
                hist_data["last_title"] = latest_title
                hist_data["last_file"] = os.path.basename(latest_file_path) if latest_file_path else ""
                hist_data["total_scraped"] = final_total
                hist_data["has_parts"] = has_parts
                hist_data["latest_part"] = max_part_found if has_parts else 1
                hist_data["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                with open(hist_file, 'w', encoding='utf-8') as f:
                    json.dump(hist_data, f, ensure_ascii=False, indent=2)
            except Exception:
                pass

        has_ch0_crawled = any('ch0-ch0' in f.lower() for f in all_txt)
        meta = {
            'has_parts': has_parts,
            'latest_part': max_part_found if has_parts else 1,
            'latest_file': os.path.basename(latest_file_path) if latest_file_path else '',
            'history_json': hist_data,
            'is_old_unstructured': is_old_unstructured,
            'has_ch0_crawled': has_ch0_crawled
        }
        return final_total, latest_title, latest_content, meta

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
                self.save_dir.set(folder_selected)
                if parent_dir != self.root_dir.get():
                    self.root_dir.set(parent_dir)
                    self.save_settings()
            else:
                self.log(f"[*] Tên thư mục không chứa trạng thái, sẽ tự điền tên: {folder_name}")
                self.novel_name_var.set(folder_name)
                self.novel_name_entry.setText(folder_name)
                self.save_dir.set(folder_selected)
                if parent_dir != self.root_dir.get():
                    self.root_dir.set(parent_dir)
                    self.save_settings()
                    
            # Quét tìm chương lớn nhất đã cào (hỗ trợ cả cách chia cũ tuần tự và cách chia mới theo phần)
            out_format = self.format_var.get()
            max_existing_chap, latest_chap_title, latest_chap_content, meta = self.get_novel_history(folder_selected, out_format)
            
            # Khôi phục URL và trạng thái chuẩn từ lịch sử JSON
            if meta.get("history_json") and isinstance(meta["history_json"], dict):
                saved_url = meta["history_json"].get("novel_url", "")
                if saved_url:
                    if hasattr(self, 'set_url_entry_silently'):
                        self.set_url_entry_silently(saved_url)
                    else:
                        self.url_entry.blockSignals(True)
                        self.url_entry.setText(saved_url)
                        self.url_entry.blockSignals(False)
                    self.log(f"[*] Đã tự động nạp link truyện chuẩn từ lịch sử JSON: {saved_url}")
                saved_status = meta["history_json"].get("status", "")
                if saved_status:
                    self.novel_status_var.set(saved_status)
                    self.combo_status.setCurrentText(saved_status)
                self.last_chapter_url_from_history = meta["history_json"].get("last_chapter_url", "")
                self.last_cid_from_history = meta["history_json"].get("last_cid", "")

            # Khôi phục URL từ thong_tin_truyen.json nếu chưa có
            if not self.url_entry.text().strip():
                thong_tin_file = os.path.join(folder_selected, "thong_tin_truyen.json")
                if os.path.exists(thong_tin_file):
                    try:
                        with open(thong_tin_file, 'r', encoding='utf-8') as f_tt:
                            tt_data = json.load(f_tt)
                            tt_url = tt_data.get("link_nguon", "")
                            if tt_url:
                                if hasattr(self, 'set_url_entry_silently'):
                                    self.set_url_entry_silently(tt_url)
                                else:
                                    self.url_entry.blockSignals(True)
                                    self.url_entry.setText(tt_url)
                                    self.url_entry.blockSignals(False)
                                self.log(f"[*] Đã tự động nạp link truyện từ thong_tin_truyen.json: {tt_url}")
                    except Exception:
                        pass

            # Tự động quét và phát hiện các chương bị thiếu / đánh dấu lỗi
            missing_chaps = self.scan_novel_missing_and_marked_chapters(folder_selected, out_format)
            if missing_chaps:
                self.log(f"\n⚠️ [Phát hiện chương thiếu/lỗi]: Tìm thấy {len(missing_chaps)} chương bị đánh dấu lỗi hoặc thiếu trong thư mục!")
                action_choice, selected_chaps = self.show_missing_chapters_dialog(missing_chaps, folder_selected)
                if action_choice == "refill":
                    if selected_chaps:
                        self.start_refill_missing_chapters(selected_chaps, folder_selected)
                        return
                elif action_choice == "cancel":
                    self.log("[*] Người dùng đã hủy thao tác sau khi kiểm tra chương thiếu.")
                    return

            if max_existing_chap > 0 or latest_chap_content or meta.get('has_ch0_crawled'):
                next_chap = max_existing_chap + 1
                part_info = f" (Phần {meta.get('latest_part')})" if meta.get('has_parts') and meta.get('latest_part') else ""
                done_desc = f"chương {max_existing_chap}" if max_existing_chap > 0 else "Chương 0"
                self.log(f"[*] Phát hiện đã cào đến {done_desc}{part_info}: {latest_chap_title}.")
                if latest_chap_content:
                    self.update_live_preview(f"[Đã cào] {latest_chap_title}", latest_chap_content.strip())
                self.lbl_info.setText(f"Đã Cào: {max_existing_chap if max_existing_chap > 0 else (1 if meta.get('has_ch0_crawled') else 0)} | Online: ?")

                if meta.get("is_old_unstructured"):
                    self.is_resume_mode = True
                    self.is_crawling_next = True
                    self.prompt_confirm_old_novel_chapter(max_existing_chap, latest_chap_title, meta, directory=folder_selected)
                else:
                    self.is_resume_mode = True
                    self.is_crawling_next = True
                    self.start_chap_entry.setText(str(next_chap))
                    self.start_chap_entry.setStyleSheet("")
                    self.lbl_detect_hint.setText(f"📌 Nhận diện từ lịch sử: Đã cào đến {done_desc}. Tiếp tục cào từ Chương {next_chap}.")
                    self.lbl_detect_hint.setStyleSheet("color: #4CAF50; font-size: 11px; font-weight: bold; padding: 2px;")
                    self.lbl_detect_hint.show()
            else:
                self.is_resume_mode = False
                self.is_crawling_next = False
                self.log(f"[*] Chưa quét được dữ liệu chương cũ trong thư mục này.")
                self.lbl_detect_hint.hide()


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
                    
            btn_save = QPushButton("Dán && Lưu")
            btn_save.clicked.connect(lambda: set_res("save"))
            btn_save.setObjectName("accent")
            btn_layout.addWidget(btn_save)
            
            btn_save_end = QPushButton("Dán && End")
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
            center_popup_on_tool(dlg, self)
            dlg.finished.connect(lambda: dialog_event.set())
            dlg.show()
            dlg.raise_()

        self.safe_emit_run_on_main(create_dialog)
        dialog_event.wait()
        return result

    def show_missing_chapters_dialog(self, missing_items, directory, show_skip_button=True):
        """
        Hiển thị hộp thoại danh sách các chương bị thiếu, lỗi tải hoặc đánh dấu rỗng.
        Cho phép người dùng chọn các chương cần cào bù, xem/sửa link chương chỉ định và quyết định cào bù ngay hay cào tiếp.
        Trả về: (action, selected_items) trong đó action có thể là 'refill', 'skip', hoặc 'cancel'.
        """
        if not missing_items:
            return "skip", []

        dlg = QDialog(self)
        dlg.setWindowTitle("🩹 Phát Hiện & Cào Bù Chương Thiếu / Đánh Dấu Lỗi")
        dlg.resize(980, 540)
        center_popup_on_tool(dlg, self)

        layout = QVBoxLayout(dlg)
        layout.setSpacing(10)

        folder_name = os.path.basename(directory)
        marked_count = sum(1 for x in missing_items if x.get('type') == 'marked')
        gap_count = sum(1 for x in missing_items if x.get('type') == 'gap')
        linked_count = sum(1 for x in missing_items if x.get('url'))

        lbl_header = QLabel(
            f"<b>📁 Thư mục truyện:</b> <span style='color: #4CAF50;'>{folder_name}</span><br>"
            f"<b>⚠️ Phát hiện:</b> <span style='color: #FF9800; font-weight: bold;'>{len(missing_items)} chương</span> cần cào bù "
            f"(Gồm <b>{marked_count}</b> chương đánh dấu lỗi/rỗng, <b>{gap_count}</b> chương ngắt quãng, "
            f"<b>{linked_count}</b> chương đã có sẵn link chỉ định).<br>"
            f"<span style='color: #aaa; font-size: 9.5pt;'>💡 Bạn có thể nhấp đúp vào cột <b>Link Chương (Chỉ định)</b> để dán hoặc sửa link chương cần cào bù trực tiếp.</span>"
        )
        lbl_header.setWordWrap(True)
        lbl_header.setStyleSheet("font-size: 10.5pt; padding: 4px;")
        layout.addWidget(lbl_header)

        table = QTableWidget(dlg)
        table.setColumnCount(6)
        table.setHorizontalHeaderLabels(["Chọn", "Số Chương", "Tiêu Đề", "Lý Do / Phân Loại", "File Chứa", "Link Chương (Chỉ định)"])
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        table.setColumnWidth(2, 200)
        table.setAlternatingRowColors(True)

        table.setRowCount(len(missing_items))
        checkboxes = []
        readonly_flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable

        for row, item in enumerate(missing_items):
            chk = QCheckBox()
            chk.setChecked(True)
            checkboxes.append(chk)

            cell_widget = QWidget()
            cell_layout = QHBoxLayout(cell_widget)
            cell_layout.addWidget(chk)
            cell_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            table.setCellWidget(row, 0, cell_widget)

            c_num = str(item.get('chap_num', ''))
            item_c = QTableWidgetItem(f"Chương {c_num}")
            item_c.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_c.setFlags(readonly_flags)
            table.setItem(row, 1, item_c)

            item_t = QTableWidgetItem(item.get('title', ''))
            item_t.setFlags(readonly_flags)
            table.setItem(row, 2, item_t)

            reason = item.get('reason', '')
            t_type = item.get('type', '')
            type_label = "❌ Đánh dấu lỗi" if t_type == 'marked' else "🔲 Ngắt quãng"
            item_r = QTableWidgetItem(f"[{type_label}] {reason}")
            item_r.setFlags(readonly_flags)
            table.setItem(row, 3, item_r)

            item_f = QTableWidgetItem(item.get('file', ''))
            item_f.setFlags(readonly_flags)
            table.setItem(row, 4, item_f)

            item_u = QTableWidgetItem(item.get('url', ''))
            item_u.setToolTip("Link chương SangTacViet chỉ định để cào bù trực tiếp (có thể nhấp đúp để dán/sửa)")
            table.setItem(row, 5, item_u)

        layout.addWidget(table)

        btn_sel_layout = QHBoxLayout()
        btn_sel_all = QPushButton("Chọn Tất Cả")
        btn_desel_all = QPushButton("Bỏ Chọn Tất Cả")
        btn_sel_all.clicked.connect(lambda: [c.setChecked(True) for c in checkboxes])
        btn_desel_all.clicked.connect(lambda: [c.setChecked(False) for c in checkboxes])
        btn_sel_layout.addWidget(btn_sel_all)
        btn_sel_layout.addWidget(btn_desel_all)
        btn_sel_layout.addStretch()
        layout.addLayout(btn_sel_layout)

        action_res = ["cancel"]
        btn_action_layout = QHBoxLayout()

        btn_cancel = QPushButton("❌ Hủy Bỏ")
        btn_cancel.setStyleSheet("padding: 8px 14px;")

        btn_skip = QPushButton("⏩ Bỏ Qua (Tiếp tục cào nối tiếp)")
        btn_skip.setStyleSheet("padding: 8px 14px;")

        btn_refill = QPushButton("🩹 CÀO BÙ CÁC CHƯƠNG ĐÃ CHỌN NGAY")
        btn_refill.setObjectName("accent")
        btn_refill.setStyleSheet("background-color: #2E7D32; color: white; font-weight: bold; padding: 8px 18px;")

        def _sync_edited_urls():
            for r, it in enumerate(missing_items):
                cell = table.item(r, 5)
                if cell is not None:
                    it['url'] = cell.text().strip()

        def on_refill():
            _sync_edited_urls()
            action_res[0] = "refill"
            dlg.accept()

        def on_skip():
            action_res[0] = "skip"
            dlg.accept()

        def on_cancel():
            action_res[0] = "cancel"
            dlg.reject()

        btn_refill.clicked.connect(on_refill)
        btn_skip.clicked.connect(on_skip)
        btn_cancel.clicked.connect(on_cancel)

        btn_action_layout.addWidget(btn_cancel)
        if show_skip_button:
            btn_action_layout.addWidget(btn_skip)
        else:
            btn_skip.hide()
        btn_action_layout.addWidget(btn_refill)
        layout.addLayout(btn_action_layout)

        dlg.exec()

        selected_items = [item for chk, item in zip(checkboxes, missing_items) if chk.isChecked()]
        return action_res[0], selected_items



# =====================================================================
# MODULE: giaodien/cuasochinh.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Cửa sổ giao diện chính (PyQt6 MainWindow) cho công cụ Cào Truyện SangTacViet.
Kế thừa các Mixin để tạo nên TruyenScraperApp / CaoTruyenSTVApp / SangTacVietApp hoàn chỉnh.
"""

import os
import sys
import time
import re
import json
import threading
import winsound

from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QSize
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QCheckBox,
    QTextEdit,
    QGroupBox,
    QFileDialog,
    QMessageBox,
    QSplitter,
    QFrame,
    QScrollArea,
    QDialog,
    QSpinBox,
    QAbstractItemView,
    QApplication,
)
from PyQt6.QtGui import QFont, QIcon, QColor, QCloseEvent




class TruyenScraperApp(
    QMainWindow,
    BrowserManagerMixin,
    CaptchaSolverMixin,
    STVNavigatorMixin,
    OutputWriterMixin,
    ScraperEngineMixin,
    DialogsMixin,
):
    signal_log = pyqtSignal(str)
    signal_warn = pyqtSignal(str)
    signal_live = pyqtSignal(str, str)
    signal_run_on_main = pyqtSignal(object)

    _CACHED_BROWSERS = None

    def get_installed_browsers(self):
        if TruyenScraperApp._CACHED_BROWSERS is not None:
            return TruyenScraperApp._CACHED_BROWSERS.copy()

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
        TruyenScraperApp._CACHED_BROWSERS = browsers
        return browsers.copy()

    def load_settings(self):
        import json
        settings_path = os.path.join(get_caidataudio_dir(), "settings.json")
        try:
            if os.path.exists(settings_path):
                with open(settings_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if "browser" in data and data["browser"] in self.installed_browsers:
                        self.browser_var.set(data["browser"])
                        self.current_browser = data["browser"]
                    if "browser_profiles" in data and isinstance(data["browser_profiles"], dict):
                        self.browser_profiles.update(data["browser_profiles"])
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
                    if "sim_scroll" in data:
                        self.sim_scroll_var.set(data["sim_scroll"])
                    if "sim_random" in data:
                        self.sim_random_var.set(data["sim_random"])
                    if "sim_scroll_time_min" in data:
                        self.sim_scroll_time_min_var.set(data["sim_scroll_time_min"])
                    if "sim_scroll_time_max" in data:
                        self.sim_scroll_time_max_var.set(data["sim_scroll_time_max"])
                    if "sim_scroll_on" in data:
                        self.sim_scroll_on_var.set(data["sim_scroll_on"])
                    if "profile" in data and data["profile"]:
                        self.profile_var.set(data["profile"])
                    if "sim_scroll_off" in data:
                        self.sim_scroll_off_var.set(data["sim_scroll_off"])
                    if "force_sequence" in data:
                        self.force_sequence_var.set(data["force_sequence"])
                    if "unattended_mode" in data:
                        self.unattended_mode_var.set(data["unattended_mode"])
                    if "raw_chinese" in data:
                        self.raw_chinese_var.set(data["raw_chinese"])
        except Exception:
            pass

    def save_settings(self, *args):
        import json
        cur_b = self.browser_var.get()
        if hasattr(self, 'browser_profiles') and hasattr(self, 'profile_var'):
            self.browser_profiles[cur_b] = self.profile_var.get()
        data = {
            "browser": self.browser_var.get(),
            "custom_path": self.custom_browser_path_var.get(),
            "root_dir": self.root_dir.get(),
            "proxy": self.proxy_var.get(),
            "dns": self.dns_var.get(),
            "custom_dns": self.custom_dns_var.get(),
            "network_mode": self.network_mode_var.get(),
            "sim_scroll": self.sim_scroll_var.get(),
            "sim_random": self.sim_random_var.get(),
            "sim_scroll_time_min": self.sim_scroll_time_min_var.get(),
            "sim_scroll_time_max": self.sim_scroll_time_max_var.get(),
            "sim_scroll_on": self.sim_scroll_on_var.get(),
            "profile": self.profile_var.get(),
            "browser_profiles": getattr(self, "browser_profiles", {}),
            "sim_scroll_off": self.sim_scroll_off_var.get(),
            "force_sequence": self.force_sequence_var.get(),
            "unattended_mode": self.unattended_mode_var.get(),
            "raw_chinese": self.raw_chinese_var.get()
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
        get_thread_dispatcher()
        
        self.signal_log.connect(self._do_log)
        self.signal_warn.connect(self._do_warn)
        self.signal_live.connect(self._do_live)
        self.signal_run_on_main.connect(self._do_run_on_main)
        
        self.installed_browsers = self.get_installed_browsers()
        self.setWindowTitle("Phần Mềm Cào Truyện SangTacViet (STV) Siêu Tốc & Tự Động Thoát Captcha - PyQt6")
        self.resize(1100, 780)
        self.setStyleSheet(get_tool_common_qss())

        # Variables
        self.save_dir = MockVar("")
        self.root_dir = MockVar("")
        self.novel_name_var = MockVar("")
        self.novel_status_var = MockVar("Đang Ra")
        self.browser_var = MockVar(self.installed_browsers[0])
        self.custom_browser_path_var = MockVar("")
        self.browser_profiles = {
            "Chrome": "chrome",
            "Edge": "edge",
            "Firefox": "firefox",
            "Tùy chỉnh (.exe)": "custom"
        }
        
        self.proxy_var = MockVar("")
        self.dns_var = MockVar("Google (8.8.8.8, 8.8.4.4)")
        self.custom_dns_var = MockVar("")
        
        # VPN Extension variables
        self.network_mode_var = MockVar("🌐 Mạng Mặc Định (Trực tiếp)")
        
        self.headless_var = MockVar(False)
        self.format_var = MockVar("Cũ (Chia 10 chương/file)")
        self.close_browser_var = MockVar(False)
        self.force_sequence_var = MockVar(False)
        self.auto_part_var = MockVar(False)
        self.unattended_mode_var = MockVar(True)
        self.raw_chinese_var = MockVar(False)
        self.profile_var = MockVar("chrome")
        
        self.sim_scroll_var = MockVar(True)
        self.sim_random_var = MockVar(False)
        self.sim_scroll_time_min_var = MockVar(2)
        self.sim_scroll_time_max_var = MockVar(4)
        self.sim_scroll_on_var = MockVar(2)
        self.sim_scroll_off_var = MockVar(2)
        self.scroll_down_var = MockVar(True)
        self.add_title_var = MockVar(True)
        self.block_ads_var = MockVar(False)
        
        self.load_settings()
        
        self.browser_var.trace_add("write", lambda: self.save_settings())
        self.custom_browser_path_var.trace_add("write", lambda: self.save_settings())
        self.proxy_var.trace_add("write", lambda: self.save_settings())
        self.dns_var.trace_add("write", lambda: self.save_settings())
        self.custom_dns_var.trace_add("write", lambda: self.save_settings())
        self.network_mode_var.trace_add("write", lambda: self.save_settings())
        self.force_sequence_var.trace_add("write", lambda: self.save_settings())
        self.auto_part_var.trace_add("write", lambda: self.save_settings())
        self.unattended_mode_var.trace_add("write", lambda: self.save_settings())
        self.raw_chinese_var.trace_add("write", lambda: self.save_settings())
        
        self.sim_scroll_var.trace_add("write", lambda: self.save_settings())
        self.sim_random_var.trace_add("write", lambda: self.save_settings())
        self.sim_scroll_time_min_var.trace_add("write", lambda: self.save_settings())
        self.sim_scroll_time_max_var.trace_add("write", lambda: self.save_settings())
        self.sim_scroll_on_var.trace_add("write", lambda: self.save_settings())
        self.sim_scroll_off_var.trace_add("write", lambda: self.save_settings())
        
        self.driver = None
        self.current_browser = self.browser_var.get()
        
        self.pause_event = threading.Event()
        self.pause_event.set()
        self.is_paused = False
        self.visited_cids = set()
        self.visited_urls = set()
        self.visited_titles = set()
        self.stv_canonical_chapters = None
        self.batch_queue = []
        self.current_batch_index = -1
        self.is_running_batch = False
        self.is_auto_start_mode = False
        self.is_refilling = False

        self.setup_ui()

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(6)
        
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(self.splitter)
        
        # --- LEFT PANEL (Controls + Console Log) ---
        self.left_panel = QWidget()
        left_layout = QVBoxLayout(self.left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(6)
        
        # =========================================================================
        # 1. GROUP: THÔNG TIN TRUYỆN & CHƯƠNG CÀO
        # =========================================================================
        group_novel = QGroupBox("📖 1. Thông Tin Truyện && Chương Cào")
        grid_novel = QGridLayout(group_novel)
        grid_novel.setContentsMargins(8, 12, 8, 8)
        grid_novel.setHorizontalSpacing(8)
        grid_novel.setVerticalSpacing(6)
        
        # Row 0: Link Menu / Link Đọc STV
        grid_novel.addWidget(QLabel("Link STV:"), 0, 0)
        
        url_layout = QVBoxLayout()
        url_layout.setSpacing(2)
        
        self.url_debounce_timer = QTimer(self)
        self.url_debounce_timer.setSingleShot(True)
        self.url_debounce_timer.timeout.connect(self._check_url_and_prompt)

        self.url_entry = QLineEdit()
        self.url_entry.setPlaceholderText("Dán link trang Menu hoặc link đọc chương SangTacViet vào đây...")
        self.url_entry.textChanged.connect(self.on_url_changed)
        self.url_entry.returnPressed.connect(self._check_url_and_prompt)
        url_layout.addWidget(self.url_entry)
        
        self.lbl_detect_hint = QLabel("")
        self.lbl_detect_hint.setWordWrap(True)
        self.lbl_detect_hint.setStyleSheet("color: #FFC107; font-size: 11px; font-weight: bold; padding: 2px;")
        self.lbl_detect_hint.hide()
        url_layout.addWidget(self.lbl_detect_hint)
        grid_novel.addLayout(url_layout, 0, 1)
        
        row0_right = QHBoxLayout()
        row0_right.setSpacing(6)
        
        self.btn_load_info = QPushButton("🔄 Tải Thông Tin")
        self.btn_load_info.setToolTip("Tải thông tin truyện lên giao diện để chỉnh sửa thủ công")
        self.btn_load_info.setObjectName("accent")
        self.btn_load_info.setMinimumWidth(110)
        self.btn_load_info.clicked.connect(lambda: self.load_st_info(auto_start_after=False))
        row0_right.addWidget(self.btn_load_info)

        self.btn_batch_file = QPushButton("📋 Nạp File Link TXT")
        self.btn_batch_file.setToolTip("Nạp file .txt chứa danh sách link (phân tách bằng dấu phẩy hoặc xuống dòng) để cào hàng loạt tự động từ A-Z")
        self.btn_batch_file.setObjectName("success")
        self.btn_batch_file.setMinimumWidth(130)
        self.btn_batch_file.clicked.connect(self.load_batch_txt_file)
        row0_right.addWidget(self.btn_batch_file)

        grid_novel.addLayout(row0_right, 0, 2)
        
        # Row 1: Tên truyện + Trạng thái + Chọn truyện cũ
        grid_novel.addWidget(QLabel("Tên truyện:"), 1, 0)
        self.novel_name_entry = QLineEdit()
        self.novel_name_entry.setPlaceholderText("Tên thư mục lưu truyện...")
        self.novel_name_entry.textChanged.connect(self.novel_name_var.set)
        grid_novel.addWidget(self.novel_name_entry, 1, 1)
        
        row1_right = QHBoxLayout()
        row1_right.setSpacing(6)
        row1_right.addWidget(QLabel("Trạng thái:"))
        self.combo_status = QComboBox()
        self.combo_status.addItems(["Hoàn Thành", "Đang Ra", "Tạm Ngưng"])
        self.combo_status.setCurrentText(self.novel_status_var.get())
        self.combo_status.currentTextChanged.connect(self.novel_status_var.set)
        self.combo_status.setMinimumWidth(110)
        row1_right.addWidget(self.combo_status)
        
        btn_resume = QPushButton("📂 Chọn Truyện Cũ (Cào tiếp)")
        btn_resume.clicked.connect(self.choose_old_novel)
        row1_right.addWidget(btn_resume)
        
        self.btn_refill_missing = QPushButton("🩹 Cào Bù Chương Thiếu")
        self.btn_refill_missing.setObjectName("success")
        self.btn_refill_missing.setToolTip("Quét và cào lại các chương bị thiếu, lỗi tải hoặc đánh dấu rỗng trong truyện này")
        self.btn_refill_missing.clicked.connect(self.on_click_refill_missing_button)
        row1_right.addWidget(self.btn_refill_missing)
        grid_novel.addLayout(row1_right, 1, 2)
        
        # Row 2: Phạm vi chương + Thống kê + Tài khoản/Mật khẩu
        grid_novel.addWidget(QLabel("Chương cào:"), 2, 0)
        
        row2_left = QHBoxLayout()
        row2_left.setSpacing(6)
        self.start_chap_entry = QLineEdit()
        self.start_chap_entry.setPlaceholderText("Từ")
        self.start_chap_entry.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.start_chap_entry.setFixedWidth(55)
        self.start_chap_entry.textChanged.connect(self.on_start_chap_changed)
        row2_left.addWidget(self.start_chap_entry)
        
        lbl_to = QLabel("➜")
        lbl_to.setStyleSheet("color: #888888; font-weight: bold;")
        row2_left.addWidget(lbl_to)
        
        self.end_chap_entry = QLineEdit()
        self.end_chap_entry.setPlaceholderText("Đến")
        self.end_chap_entry.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.end_chap_entry.setFixedWidth(55)
        row2_left.addWidget(self.end_chap_entry)
        
        self.lbl_info = QLabel("Đã Cào: ? | Online: ?")
        self.lbl_info.setObjectName("lbl_accent")
        row2_left.addWidget(self.lbl_info)
        row2_left.addStretch()
        grid_novel.addLayout(row2_left, 2, 1)
        
        auth_layout = QHBoxLayout()
        auth_layout.setSpacing(6)
        auth_layout.addWidget(QLabel("👤 TK:"))
        self.user_entry = QLineEdit("Shu.0311")
        self.user_entry.setMinimumWidth(110)
        auth_layout.addWidget(self.user_entry, stretch=1)
        
        auth_layout.addWidget(QLabel("MK:"))
        self.pwd_entry = QLineEdit("Shu.mahiru.0311")
        self.pwd_entry.setEchoMode(QLineEdit.EchoMode.Password)
        self.pwd_entry.setMinimumWidth(125)
        auth_layout.addWidget(self.pwd_entry, stretch=1)
        
        self.btn_toggle_pwd = QPushButton("👁️")
        self.btn_toggle_pwd.setFixedSize(28, 26)
        self.btn_toggle_pwd.setToolTip("Hiện / Ẩn mật khẩu")
        self.btn_toggle_pwd.clicked.connect(self.toggle_password_visibility)
        auth_layout.addWidget(self.btn_toggle_pwd)
        
        self.btn_clear_login = QPushButton("🗑 Đăng Xuất")
        self.btn_clear_login.setStyleSheet("background-color: #b71c1c; color: white; padding: 3px 8px; font-weight: bold;")
        self.btn_clear_login.clicked.connect(self.clear_browser_login)
        auth_layout.addWidget(self.btn_clear_login)
        grid_novel.addLayout(auth_layout, 2, 2)
        
        # Row 3: Thư mục tổng (Root) & Định dạng xuất
        grid_novel.addWidget(QLabel("Nơi lưu:"), 3, 0)
        
        save_path_layout = QHBoxLayout()
        save_path_layout.setSpacing(6)
        self.root_dir_label = QLabel(self.root_dir.get())
        self.root_dir_label.setStyleSheet("background-color: #1f1f22; color: #4caf50; font-family: Consolas, monospace; font-size: 9pt; border: 1px solid #35353a; border-radius: 4px; padding: 4px 8px;")
        save_path_layout.addWidget(self.root_dir_label, stretch=1)
        
        btn_root = QPushButton("📁 Chọn Thư Mục")
        btn_root.clicked.connect(self.choose_root_directory)
        save_path_layout.addWidget(btn_root)
        grid_novel.addLayout(save_path_layout, 3, 1)
        
        format_layout = QHBoxLayout()
        format_layout.setSpacing(6)
        format_layout.addWidget(QLabel("Định dạng:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(["Cũ (Chia 10 chương/file)", "Mới (Gộp 1 file có tag #vol, #ch)"])
        self.format_combo.setCurrentText(self.format_var.get())
        self.format_combo.currentTextChanged.connect(self.format_var.set)
        format_layout.addWidget(self.format_combo, stretch=1)
        grid_novel.addLayout(format_layout, 3, 2)
        
        left_layout.addWidget(group_novel)
        
        # =========================================================================
        # 2. GROUP: TRÌNH DUYỆT & KẾT NỐI MẠNG
        # =========================================================================
        group_env = QGroupBox("🌐 2. Trình Duyệt && Kết Nối Mạng")
        grid_env = QGridLayout(group_env)
        grid_env.setContentsMargins(8, 12, 8, 8)
        grid_env.setHorizontalSpacing(8)
        grid_env.setVerticalSpacing(6)
        
        # Row 0: Trình duyệt & Profile
        grid_env.addWidget(QLabel("Trình duyệt:"), 0, 0)
        
        browser_layout = QHBoxLayout()
        browser_layout.setSpacing(6)
        self.browser_combo = QComboBox()
        self.browser_combo.addItems(self.installed_browsers)
        self.browser_combo.setCurrentText(self.browser_var.get())
        self.browser_combo.currentTextChanged.connect(self.browser_var.set)
        self.browser_combo.currentTextChanged.connect(self.on_browser_selected)
        self.browser_combo.setMinimumWidth(110)
        browser_layout.addWidget(self.browser_combo)
        
        self.custom_browser_label = QLabel(self.custom_browser_path_var.get())
        self.custom_browser_label.setStyleSheet("color: gray;")
        browser_layout.addWidget(self.custom_browser_label)
        browser_layout.addStretch()
        grid_env.addLayout(browser_layout, 0, 1)
        
        profile_layout = QHBoxLayout()
        profile_layout.setSpacing(6)
        profile_layout.addWidget(QLabel("Profile:"))
        self.profile_combo = QComboBox()
        def _on_profile_changed(text):
            if text:
                self.profile_var.set(text)
                if hasattr(self, 'browser_profiles') and hasattr(self, 'current_browser'):
                    self.browser_profiles[self.current_browser] = text
                if hasattr(self, 'save_settings'):
                    try:
                        self.save_settings()
                    except Exception:
                        pass
        self.profile_combo.currentTextChanged.connect(_on_profile_changed)
        self.profile_combo.setMinimumWidth(105)
        profile_layout.addWidget(self.profile_combo, stretch=1)
        
        self.btn_open_profile = QPushButton("📁 Mở Thư Mục")
        self.btn_open_profile.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold; padding: 4px 8px;")
        self.btn_open_profile.setToolTip("Mở trực tiếp thư mục Profile trình duyệt trong Windows Explorer")
        self.btn_open_profile.clicked.connect(self.open_current_profile_dir)
        profile_layout.addWidget(self.btn_open_profile)
        
        self.btn_add_profile = QPushButton("➕ Thêm")
        self.btn_add_profile.setToolTip("Tạo thêm một thư mục Profile riêng biệt mới")
        self.btn_add_profile.clicked.connect(self.add_new_profile)
        profile_layout.addWidget(self.btn_add_profile)
        
        self.btn_del_profile = QPushButton("🗑️ Xóa")
        self.btn_del_profile.setStyleSheet("background-color: #c62828; color: white; padding: 4px 8px;")
        self.btn_del_profile.setToolTip("Xóa thư mục Profile đang chọn")
        self.btn_del_profile.clicked.connect(self.delete_current_profile)
        profile_layout.addWidget(self.btn_del_profile)
        grid_env.addLayout(profile_layout, 0, 2)
        
        # Row 1: DNS & Chế độ Mạng / Proxy
        grid_env.addWidget(QLabel("DNS Trình duyệt:"), 1, 0)
        
        dns_layout = QHBoxLayout()
        dns_layout.setSpacing(6)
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
        self.dns_combo.setMinimumWidth(150)
        dns_layout.addWidget(self.dns_combo)
        
        self.custom_dns_entry = QLineEdit()
        self.custom_dns_entry.setPlaceholderText("Nhập link DoH (VD: https://dns.google/dns-query)")
        self.custom_dns_entry.setText(self.custom_dns_var.get())
        self.custom_dns_entry.textChanged.connect(self.custom_dns_var.set)
        self.custom_dns_entry.setVisible(self.dns_var.get() == "Tùy chỉnh DoH URL...")
        def on_dns_changed(val):
            self.custom_dns_entry.setVisible(val == "Tùy chỉnh DoH URL...")
        self.dns_combo.currentTextChanged.connect(on_dns_changed)
        dns_layout.addWidget(self.custom_dns_entry, stretch=1)
        grid_env.addLayout(dns_layout, 1, 1)
        
        net_mode_layout = QHBoxLayout()
        net_mode_layout.setSpacing(6)
        net_mode_layout.addWidget(QLabel("Chế độ:"))
        self.network_mode_combo = QComboBox()
        self.network_mode_combo.addItems([
            "🌐 Mạng Mặc Định (Trực tiếp / Vượt Tường Lửa)",
            "🤖 Cài Proton VPN (Mở Tab Cài Đặt)",
            "⚙️ Proxy Thủ Công (Nhập IP:Port)"
        ])
        self.network_mode_combo.setCurrentText(self.network_mode_var.get())
        self.network_mode_combo.currentTextChanged.connect(self.network_mode_var.set)
        self.network_mode_combo.setMinimumWidth(210)
        net_mode_layout.addWidget(self.network_mode_combo, stretch=1)
        
        self.w_manual_proxy = QWidget()
        l_proxy = QHBoxLayout(self.w_manual_proxy)
        l_proxy.setContentsMargins(0, 0, 0, 0)
        l_proxy.setSpacing(4)
        l_proxy.addWidget(QLabel("IP:Port:"))
        self.proxy_entry = QLineEdit()
        self.proxy_entry.setPlaceholderText("VD: 127.0.0.1:8080")
        self.proxy_entry.setText(self.proxy_var.get())
        self.proxy_entry.textChanged.connect(self.proxy_var.set)
        self.proxy_entry.setFixedWidth(120)
        l_proxy.addWidget(self.proxy_entry)
        net_mode_layout.addWidget(self.w_manual_proxy)
        
        def update_network_ui(val):
            self.w_manual_proxy.setVisible(False)
            if "Proxy Thủ Công" in val:
                self.w_manual_proxy.setVisible(True)
                
        self.network_mode_combo.currentTextChanged.connect(update_network_ui)
        update_network_ui(self.network_mode_combo.currentText())
        grid_env.addLayout(net_mode_layout, 1, 2)
        
        left_layout.addWidget(group_env)
        
        # =========================================================================
        # 3. GROUP: TÙY CHỌN CÀO & CHỐNG CHẶN
        # =========================================================================
        opt_group = QGroupBox("⚡ 3. Tùy Chọn Cào && Chống Chặn")
        opt_layout = QGridLayout(opt_group)
        opt_layout.setContentsMargins(8, 12, 8, 8)
        opt_layout.setHorizontalSpacing(10)
        opt_layout.setVerticalSpacing(4)
        
        def make_chk(text, var):
            chk = QCheckBox(text)
            chk.setChecked(bool(var.get()))
            def on_state(state):
                v = (state == 2)
                if var.get() != v:
                    var.set(v)
            chk.stateChanged.connect(on_state)
            def on_var_change():
                v = bool(var.get())
                if chk.isChecked() != v:
                    chk.blockSignals(True)
                    chk.setChecked(v)
                    chk.blockSignals(False)
            if hasattr(var, 'trace_add'):
                var.trace_add("write", on_var_change)
            return chk
            
        opt_layout.addWidget(make_chk("Chạy ẩn trình duyệt", self.headless_var), 0, 0)
        opt_layout.addWidget(make_chk("Tự động kéo xuống cuối", self.scroll_down_var), 0, 1)
        opt_layout.addWidget(make_chk("Thêm tên chương vào đầu", self.add_title_var), 0, 2)
        
        chk_seq = make_chk("Ép số chương tuần tự", self.force_sequence_var)
        chk_seq.setToolTip("Tự động BẬT khi phát hiện truyện chia phần (reset về chương 1) để lưu nối tiếp liên tục (1..N), chống nhồi đè file. Tự động TẮT với truyện thường.")
        opt_layout.addWidget(chk_seq, 1, 0)
        opt_layout.addWidget(make_chk("Đóng trình duyệt khi xong", self.close_browser_var), 1, 1)
        chk_raw = make_chk("Cào Raw Trung (tắt dịch)", self.raw_chinese_var)
        chk_raw.setToolTip("Đặt cookie transmode=chinese trên SangTacViet để tắt dịch Vietphrase và giữ nguyên văn bản tiếng Trung gốc.")
        opt_layout.addWidget(chk_raw, 1, 2)
        
        opt_layout.addWidget(make_chk("Chế độ treo máy (Tự vượt 4002 && hoãn cào)", self.unattended_mode_var), 2, 0, 1, 3)
        
        sep_sim = QFrame()
        sep_sim.setFrameShape(QFrame.Shape.VLine)
        sep_sim.setFrameShadow(QFrame.Shadow.Sunken)
        sep_sim.setStyleSheet("color: #444444;")
        opt_layout.addWidget(sep_sim, 0, 3, 3, 1)
        
        sim_cont_widget = QWidget()
        sim_cont_layout = QHBoxLayout(sim_cont_widget)
        sim_cont_layout.setContentsMargins(0, 0, 0, 0)
        sim_cont_layout.setSpacing(4)
        sim_cont_chk = make_chk("Lướt chậm liên tục", self.sim_scroll_var)
        sim_cont_layout.addWidget(sim_cont_chk)
        sim_cont_layout.addWidget(QLabel("(Từ:"))
        spin_time_min = QSpinBox()
        spin_time_min.setRange(1, 999)
        spin_time_min.setValue(int(self.sim_scroll_time_min_var.get()))
        spin_time_min.valueChanged.connect(self.sim_scroll_time_min_var.set)
        sim_cont_layout.addWidget(spin_time_min)
        sim_cont_layout.addWidget(QLabel("-"))
        spin_time_max = QSpinBox()
        spin_time_max.setRange(1, 999)
        spin_time_max.setValue(int(self.sim_scroll_time_max_var.get()))
        spin_time_max.valueChanged.connect(self.sim_scroll_time_max_var.set)
        sim_cont_layout.addWidget(spin_time_max)
        sim_cont_layout.addWidget(QLabel("s)"))
        sim_cont_layout.addStretch()
        opt_layout.addWidget(sim_cont_widget, 0, 4)
        
        sim_rand_widget = QWidget()
        sim_rand_layout = QHBoxLayout(sim_rand_widget)
        sim_rand_layout.setContentsMargins(0, 0, 0, 0)
        sim_rand_layout.setSpacing(4)
        sim_rand_chk = make_chk("Lướt ngẫu nhiên", self.sim_random_var)
        sim_rand_layout.addWidget(sim_rand_chk)
        
        lbl_on = QLabel("(Bật:")
        sim_rand_layout.addWidget(lbl_on)
        spin_on = QSpinBox()
        spin_on.setRange(0, 999)
        spin_on.setValue(int(self.sim_scroll_on_var.get()))
        spin_on.valueChanged.connect(self.sim_scroll_on_var.set)
        sim_rand_layout.addWidget(spin_on)
        
        lbl_off = QLabel("Tắt:")
        sim_rand_layout.addWidget(lbl_off)
        spin_off = QSpinBox()
        spin_off.setRange(0, 999)
        spin_off.setValue(int(self.sim_scroll_off_var.get()))
        spin_off.valueChanged.connect(self.sim_scroll_off_var.set)
        sim_rand_layout.addWidget(spin_off)
        lbl_close = QLabel(")")
        sim_rand_layout.addWidget(lbl_close)
        sim_rand_layout.addStretch()
        opt_layout.addWidget(sim_rand_widget, 1, 4)
        
        def toggle_sim_config(state):
            is_checked = (state == 2)
            lbl_on.setVisible(is_checked)
            spin_on.setVisible(is_checked)
            lbl_off.setVisible(is_checked)
            spin_off.setVisible(is_checked)
            lbl_close.setVisible(is_checked)
            if is_checked:
                self.sim_scroll_var.set(False)
            
        sim_rand_chk.stateChanged.connect(toggle_sim_config)
        toggle_sim_config(2 if self.sim_random_var.get() else 0)
        
        left_layout.addWidget(opt_group)
        
        # =========================================================================
        # 4. ACTION BAR
        # =========================================================================
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)
        self.run_btn = QPushButton("🚀 BẮT ĐẦU CÀO")
        self.run_btn.setObjectName("accent")
        self.run_btn.setFixedHeight(34)
        self.run_btn.clicked.connect(self.start_scraping_thread)
        btn_layout.addWidget(self.run_btn, stretch=2)
        
        self.pause_btn = QPushButton("⏸ TẠM DỪNG")
        self.pause_btn.setEnabled(False)
        self.pause_btn.setFixedHeight(34)
        self.pause_btn.clicked.connect(self.toggle_pause)
        btn_layout.addWidget(self.pause_btn, stretch=1)
        
        self.stop_btn = QPushButton("⏹ DỪNG HẲN")
        self.stop_btn.setEnabled(False)
        self.stop_btn.setFixedHeight(34)
        self.stop_btn.setStyleSheet("QPushButton:enabled { background-color: #8b0000; border-color: #b22222; font-weight: bold; }")
        self.stop_btn.clicked.connect(self.stop_scraping)
        btn_layout.addWidget(self.stop_btn, stretch=1)
        
        self.refresh_btn = QPushButton("🔄 LÀM MỚI BROWSER")
        self.refresh_btn.setFixedHeight(34)
        self.refresh_btn.clicked.connect(self.refresh_browser_thread)
        btn_layout.addWidget(self.refresh_btn, stretch=1)
        
        self.btn_toggle_preview = QPushButton("👁️ Ẩn Xem Trước")
        self.btn_toggle_preview.setFixedHeight(34)
        self.btn_toggle_preview.setToolTip("Bật / Ẩn khung xem trước (Cố định tỷ lệ 1/4 màn hình)")
        self.btn_toggle_preview.setStyleSheet("QPushButton { background-color: #2b2b32; color: #4daafc; font-weight: bold; border: 1px solid #3d3d45; } QPushButton:hover { background-color: #383842; border-color: #4daafc; }")
        self.btn_toggle_preview.clicked.connect(self.toggle_preview)
        btn_layout.addWidget(self.btn_toggle_preview, stretch=1)
        left_layout.addLayout(btn_layout)
        
        # =========================================================================
        # 5. LOG CONSOLE (STRETCH = 1)
        # =========================================================================
        self.log_widget = QTextEdit()
        self.log_widget.setReadOnly(True)
        self.log_area = LogAreaWrapper(self.log_widget)
        self.warn_area = self.log_area
        left_layout.addWidget(self.log_widget, stretch=1)
        
        self.splitter.addWidget(self.left_panel)
        
        # --- RIGHT PANEL (Live Preview - Khóa cố định 1/4) ---
        self.right_panel = QWidget()
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)
        
        right_header = QHBoxLayout()
        right_header.setContentsMargins(0, 0, 0, 0)
        lbl_preview_title = QLabel("👁️ Xem trước (1/4):")
        lbl_preview_title.setStyleSheet("font-weight: bold; color: #4daafc;")
        right_header.addWidget(lbl_preview_title)
        right_header.addStretch()
        
        self.btn_close_preview = QPushButton("✕ Ẩn")
        self.btn_close_preview.setToolTip("Ẩn khung xem trước để lấy toàn bộ không gian cho phần điều khiển và log")
        self.btn_close_preview.clicked.connect(self.toggle_preview)
        right_header.addWidget(self.btn_close_preview)
        right_layout.addLayout(right_header)
        
        self.live_widget = QTextEdit()
        self.live_widget.setReadOnly(True)
        self.live_area = LogAreaWrapper(self.live_widget)
        right_layout.addWidget(self.live_widget, stretch=1)
        
        self.splitter.addWidget(self.right_panel)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setCollapsible(0, False)
        self.splitter.setCollapsible(1, True)
        
        # Sync label to variable change
        self.root_dir.trace_add("write", lambda: self.safe_emit_run_on_main(lambda: self.root_dir_label.setText(self.root_dir.get())))
        self.custom_browser_path_var.trace_add("write", lambda: self.safe_emit_run_on_main(lambda: self.custom_browser_label.setText(self.custom_browser_path_var.get())))
        self.refresh_profile_list()
        self._update_theme_components(get_current_theme())

    def _update_theme_components(self, theme_name=None):
        """Cập nhật đồng bộ các widget động theo bảng màu theme"""
        t = get_tokens(theme_name)
        if hasattr(self, 'root_dir_label'):
            self.root_dir_label.setStyleSheet(
                f"background-color: {t['bg_input']}; color: {t['success']}; font-family: Consolas, monospace; font-size: 9pt; border: 1px solid {t['border']}; border-radius: 4px; padding: 4px 8px;"
            )
        if hasattr(self, 'btn_toggle_preview'):
            is_visible = getattr(self, 'right_panel', None) and self.right_panel.isVisible()
            if is_visible:
                self.btn_toggle_preview.setStyleSheet(
                    f"QPushButton {{ background-color: {t['bg_card']}; color: {t['accent']}; font-weight: bold; border: 1px solid {t['border']}; }} QPushButton:hover {{ background-color: {t['bg_hover']}; border-color: {t['accent']}; }}"
                )
            else:
                self.btn_toggle_preview.setStyleSheet(
                    f"QPushButton {{ background-color: {t['accent_bg_subtle']}; color: {t['accent']}; font-weight: bold; border: 1px solid {t['accent_border_subtle']}; }} QPushButton:hover {{ background-color: {t['accent']}; color: #ffffff; }}"
                )
        if hasattr(self, 'btn_close_preview'):
            self.btn_close_preview.setStyleSheet(
                f"QPushButton {{ background-color: {t['bg_card']}; color: {t['text_secondary']}; border: 1px solid {t['border']}; padding: 2px 8px; font-size: 8.5pt; border-radius: 3px; }} QPushButton:hover {{ background-color: {t['danger']}; color: #ffffff; border-color: {t['danger']}; }}"
            )

    def toggle_password_visibility(self):
        """Hiện hoặc ẩn ký tự mật khẩu."""
        if not hasattr(self, 'pwd_entry') or not hasattr(self, 'btn_toggle_pwd'):
            return
        if self.pwd_entry.echoMode() == QLineEdit.EchoMode.Password:
            self.pwd_entry.setEchoMode(QLineEdit.EchoMode.Normal)
            self.btn_toggle_pwd.setText("🙈")
            self.btn_toggle_pwd.setToolTip("Ẩn mật khẩu (dạng chấm •••)")
        else:
            self.pwd_entry.setEchoMode(QLineEdit.EchoMode.Password)
            self.btn_toggle_pwd.setText("👁️")
            self.btn_toggle_pwd.setToolTip("Hiện mật khẩu")

    def toggle_preview(self):
        """Bật / Ẩn cửa sổ xem trước (Khóa tỷ lệ 1/4)."""
        if not hasattr(self, 'right_panel'):
            return
        is_visible = self.right_panel.isVisible()
        if is_visible:
            self.right_panel.hide()
            self.btn_toggle_preview.setText("👁️ Xem Trước (1/4)")
        else:
            self.right_panel.show()
            self.btn_toggle_preview.setText("👁️ Ẩn Xem Trước")
            self.apply_preview_1_4()
        self._update_theme_components(get_current_theme())

    def apply_preview_1_4(self):
        """Khóa cố định tỷ lệ khung Xem Trước chiếm đúng 1/4 chiều rộng màn hình."""
        if hasattr(self, 'splitter') and hasattr(self, 'right_panel') and self.right_panel.isVisible():
            total_w = self.splitter.width()
            if total_w > 100:
                right_w = max(180, total_w // 4)
                left_w = total_w - right_w
                self.splitter.setSizes([left_w, right_w])

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.apply_preview_1_4()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(50, self.apply_preview_1_4)

    def get_close_status(self):
        """Trả về (can_close, title, message, block_close) cho AudioYT Launcher khi hỏi đóng tab."""
        is_busy = bool(
            getattr(self, 'is_running', False)
            or getattr(self, 'is_crawling', False)
            or getattr(self, 'is_refilling', False)
            or getattr(self, 'is_running_batch', False)
        )
        if is_busy:
            return (
                False,
                "Xác nhận đóng Cào Truyện STV",
                "⚠️ Tool Cào Truyện STV đang trong tiến trình cào dữ liệu!\n\nNếu đóng tab lúc này, quá trình cào đang dở sẽ bị dừng.\n\nBạn có chắc chắn muốn DỪNG và ĐÓNG TAB không?",
                False,
            )
        return (True, "", "", False)

    def shutdown(self):
        """Dọn dẹp triệt để luồng cào, timer và trình duyệt khi đóng tab từ Launcher."""
        self.is_stopped = True
        self.is_running = False
        self.is_crawling = False
        self.is_running_batch = False
        self.is_paused = False
        if hasattr(self, 'pause_event'):
            try:
                self.pause_event.set()
            except Exception:
                pass
        if hasattr(self, '_auto_resume_timer') and self._auto_resume_timer is not None:
            try:
                self._auto_resume_timer.cancel()
            except Exception:
                pass
            self._auto_resume_timer = None
        self._stop_smart_poll = True
        drv = getattr(self, 'driver', None)
        if drv is not None:
            self.driver = None
            try:
                drv.quit()
            except Exception:
                pass

    def closeEvent(self, event: QCloseEvent):
        # Đánh dấu dừng cào ngay lập tức để luồng ngầm dừng vòng lặp và không truy cập UI
        self.is_stopped = True
        self.is_paused = False
        if hasattr(self, 'pause_event'):
            self.pause_event.set()
        if hasattr(self, '_auto_resume_timer') and self._auto_resume_timer is not None:
            try:
                self._auto_resume_timer.cancel()
            except Exception:
                pass
            self._auto_resume_timer = None
        self._stop_smart_poll = True

        # Tuyệt đối không gọi self.driver.current_url hay mở QMessageBox.exec() trên Main GUI Thread
        # vì sẽ gây treo cứng (deadlock Win32 / modal container) khi chạy trong AudioYT Launcher.
        should_close = bool(getattr(self, 'close_browser_var', None) and self.close_browser_var.get())
        keep_browser = not should_close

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

    def on_start_chap_changed(self, text):
        val = text.strip()
        if hasattr(self, 'lbl_detect_hint'):
            if val:
                self.lbl_detect_hint.setText(f"✏️ Đang cấu hình bắt đầu cào từ Chương {val}.")
                self.lbl_detect_hint.setStyleSheet("color: #00BCD4; font-size: 11px; font-weight: bold; padding: 2px;")
                self.lbl_detect_hint.show()
            else:
                self.lbl_detect_hint.setText("⚠️ Vui lòng nhập số chương bạn muốn bắt đầu cào vào ô 'Từ chương số' bên dưới!")
                self.lbl_detect_hint.setStyleSheet("color: #FF9800; font-size: 11px; font-weight: bold; padding: 2px;")
                self.lbl_detect_hint.show()
        if hasattr(self, 'start_chap_entry') and val:
            self.start_chap_entry.setStyleSheet("")

    def on_click_refill_missing_button(self):
        """Xử lý sự kiện bấm nút '🩹 Cào Bù Chương Thiếu'."""
        if getattr(self, 'is_refilling', False):
            QMessageBox.information(self, "Đang Cào Bù", "Tiến trình cào bù chương thiếu đang chạy!")
            return
        if getattr(self, 'is_crawling', False) or (hasattr(self, 'run_btn') and not self.run_btn.isEnabled()):
            QMessageBox.warning(self, "Đang Bận", "Tool đang chạy tiến trình cào dữ liệu. Vui lòng đợi xong hoặc bấm '⏹ DỪNG HẲN' trước khi cào bù!")
            return

        if hasattr(self, 'url_debounce_timer') and self.url_debounce_timer.isActive():
            self.url_debounce_timer.stop()

        directory = self.save_dir.get().strip() if hasattr(self, 'save_dir') else ""
        if not directory or not os.path.exists(directory):
            root = self.root_dir.get() if os.path.exists(self.root_dir.get()) else ""
            folder_selected = QFileDialog.getExistingDirectory(self, "Chọn thư mục truyện cần quét và cào bù chương thiếu", root)
            if not folder_selected:
                return
            directory = folder_selected
            self.save_dir.set(directory)
            folder_name = os.path.basename(folder_selected)
            match = re.match(r'^(Hoàn Thành|Đang Ra|Tạm Ngưng|Chưa Rõ) - (.*)$', folder_name)
            if match:
                self.novel_status_var.set(match.group(1))
                self.combo_status.setCurrentText(match.group(1))
                self.novel_name_var.set(match.group(2))
                self.novel_name_entry.setText(match.group(2))
            else:
                self.novel_name_var.set(folder_name)
                self.novel_name_entry.setText(folder_name)

        out_format = self.format_var.get() if hasattr(self, 'format_var') else "Cũ"
        missing = self.scan_novel_missing_and_marked_chapters(directory, out_format)
        if not missing:
            QMessageBox.information(
                self,
                "Không Có Chương Thiếu",
                f"🎉 Tuyệt vời!\n\nThư mục truyện:\n'{os.path.basename(directory)}'\n\n"
                "Đã kiểm tra toàn bộ các file: Đầy đủ 100% chương tuần tự và không có chương nào bị đánh dấu lỗi hoặc rỗng!"
            )
            return

        action, selected_missing = self.show_missing_chapters_dialog(missing, directory, show_skip_button=False)
        if action == "refill" and selected_missing:
            self.start_refill_missing_chapters(selected_missing, directory)


    def switch_tool(self, target_script):
        from PyQt6.QtWidgets import QApplication, QMessageBox
        import subprocess, sys, os
        
        # Nếu đang chạy bên trong AudioYT Launcher (qua tool_host hoặc in-process)
        if os.environ.get("AUDIOYT_HOSTED") == "1":
            app_class_name = "SangTacVietApp" if "STV" in target_script else "TruyenScraperApp"
            print(f"CMD_SWITCH_TOOL:{app_class_name}", flush=True)
            if getattr(self, 'driver', None):
                if hasattr(self, 'safe_quit_driver'):
                    self.safe_quit_driver()
                else:
                    try: self.driver.quit()
                    except: pass
                    self.driver = None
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
                    if hasattr(self, 'safe_quit_driver'):
                        self.safe_quit_driver()
                    else:
                        try: self.driver.quit()
                        except: pass
                        self.driver = None
                
                audio_yt_app.close_tab(current_idx)
                audio_yt_app.open_tool(tab_id, tab_title, app_class_name, insert_index=current_idx)
                return
                
        script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), target_script)
        if os.path.exists(script_path):
            subprocess.Popen([sys.executable, script_path])
            if getattr(self, 'driver', None):
                if hasattr(self, 'safe_quit_driver'):
                    self.safe_quit_driver()
                else:
                    try: self.driver.quit()
                    except: pass
                    self.driver = None
            self.close()
        else:
            QMessageBox.warning(self, "Lỗi", f"Không tìm thấy file {target_script}")

    def stop_scraping(self):
        if getattr(self, 'is_stopped', True):
            return

        # 1. Đánh dấu dừng ngay lập tức 100% không chờ đợi (Zero-blocking)
        self.is_stopped = True
        self.is_paused = False
        if hasattr(self, 'pause_event'):
            self.pause_event.set()
        self.batch_queue = []
        self.current_batch_index = -1
        self.is_running_batch = False
        self.is_auto_start_mode = False
        self.is_refilling = False
        self.is_auto_run = False
        if hasattr(self, '_auto_resume_timer') and self._auto_resume_timer is not None:
            try:
                self._auto_resume_timer.cancel()
            except Exception:
                pass
            self._auto_resume_timer = None
        self._stop_smart_poll = True

        self.stop_btn.setEnabled(False)
        self.pause_btn.setEnabled(False)
        self.pause_btn.setText("⏸ TẠM DỪNG")
        self.log("⏹ ĐANG DỪNG CÀO... Đang ngắt ngay lập tức tác vụ hiện tại.")

        # 2. Xử lý đóng hoặc giữ trình duyệt an toàn:
        # Tuyệt đối không mở modal QMessageBox.exec() vì sẽ gây khóa Win32 làm treo cứng hệ thống.
        # Thay vào đó tự động tôn trọng cấu hình [X] 'Đóng trình duyệt khi xong' trên giao diện.
        should_close = bool(getattr(self, 'close_browser_var', None) and self.close_browser_var.get())
        self._force_close_browser_on_stop = should_close

    def on_closing(self, keep_browser=False):
        """Hàm dọn dẹp khi người dùng tắt ứng dụng"""
        self.is_stopped = True
        self.is_paused = False
        self.batch_queue = []
        self.current_batch_index = -1
        self.is_running_batch = False
        self.is_auto_start_mode = False
        self.is_refilling = False
        self.is_auto_run = False
        if hasattr(self, 'pause_event'):
            self.pause_event.set()
        if hasattr(self, '_auto_resume_timer') and self._auto_resume_timer is not None:
            try:
                self._auto_resume_timer.cancel()
            except Exception:
                pass
            self._auto_resume_timer = None
        self._stop_smart_poll = True

        if getattr(self, 'driver', None):
            if keep_browser:
                # Chỉ ngắt tham chiếu, giữ trình duyệt chạy để reconnect lần sau
                self.driver = None
            else:
                if hasattr(self, 'safe_quit_driver'):
                    self.safe_quit_driver()
                else:
                    try:
                        self.driver.quit()
                    except:
                        pass
                    self.driver = None
                    self.clear_browser_session()
        

    def toggle_pause(self):
        if not self.is_paused:
            self.is_paused = True
            self.pause_event.clear()
            self.pause_btn.setText("▶ TIẾP TỤC")
            self.refresh_btn.setEnabled(True)
            self.log("⏸️ ĐÃ TẠM DỪNG. (Hệ thống sẽ dừng lại sau khi xử lý xong tác vụ hiện tại)")
        else:
            # Hủy timer auto-resume / smart-poll nếu người dùng bấm thủ công
            if hasattr(self, '_auto_resume_timer') and self._auto_resume_timer is not None:
                self._auto_resume_timer.cancel()
                self._auto_resume_timer = None
            self._stop_smart_poll = True
            self.is_paused = False
            self.pause_event.set()
            self.pause_btn.setText("⏸ TẠM DỪNG")
            self.refresh_btn.setEnabled(False)
            self.log("▶ ĐÃ TIẾP TỤC CÀO.")


    def load_batch_txt_file(self):
        """Nạp danh sách link truyện từ file TXT (phân cách bằng dấu phẩy hoặc xuống dòng) để cào hàng loạt."""
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file TXT chứa danh sách link truyện (cách nhau bởi dấu phẩy hoặc xuống dòng)",
            "",
            "Text Files (*.txt);;All Files (*)"
        )
        if not file_path or not os.path.exists(file_path):
            return

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                raw_content = f.read()

            raw_items = re.split(r'[,;\n\r]+', raw_content)
            urls = []
            for item in raw_items:
                u = item.strip().strip('"').strip("'")
                if u:
                    is_v, ident, _ = is_valid_stv_novel_url(u)
                    if is_v:
                        can_u = ident.get('menu_url') or normalize_stv_url(u)
                        if can_u not in urls:
                            urls.append(can_u)

            if not urls:
                QMessageBox.warning(
                    self,
                    "Không tìm thấy link hợp lệ",
                    "Không tìm thấy link truyện SangTacViet hợp lệ nào trong file TXT vừa chọn!\n\n"
                    "Định dạng mẫu trong file TXT:\n"
                    "https://sangtacviet.pro/truyen/qidian/1/1051445595/,\n"
                    "https://sangtacviet.pro/truyen/fanqie/1/7081234567/"
                )
                return

            self.batch_queue = urls
            self.current_batch_index = 0
            self.is_running_batch = True

            self.log(f"\n📂 [NẠP FILE TXT THÀNH CÔNG] Đã nhận diện {len(urls)} link truyện cần cào:")
            for idx, u in enumerate(urls, 1):
                self.log(f"   {idx}. {u}")

            reply = QMessageBox.question(
                self,
                "Bắt đầu cào hàng loạt",
                f"Đã nạp thành công {len(urls)} truyện từ file TXT.\n\n"
                f"Bạn có muốn BẮT ĐẦU CÀO HÀNG LOẠT LẦN LƯỢT TỪNG TRUYỆN NGAY BÂY GIỜ KHÔNG?\n\n"
                f"(Tool sẽ tự động cào xong truyện 1 rồi tự chuyển sang truyện 2, 3... cho đến khi hoàn thành toàn bộ file).",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes
            )

            if reply == QMessageBox.StandardButton.Yes:
                self.start_batch_crawling()
            else:
                self.log("ℹ️ Đã nạp danh sách vào hàng đợi. Bạn có thể bấm 'BẮT ĐẦU CÀO' bất cứ lúc nào.")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi đọc file", f"Không thể đọc file TXT: {e}")

    def start_batch_crawling(self):
        """Khởi động cào truyện hiện tại trong hàng đợi cào hàng loạt."""
        if not getattr(self, 'batch_queue', None) or len(self.batch_queue) == 0:
            self.log("⚠️ Hàng đợi cào hàng loạt đang trống!")
            return

        idx = getattr(self, 'current_batch_index', 0)
        if idx >= len(self.batch_queue):
            self.log("🏆 Toàn bộ danh sách cào hàng loạt đã hoàn tất!")
            self.batch_queue = []
            self.current_batch_index = -1
            self.is_running_batch = False
            return

        target_url = self.batch_queue[idx]
        self.is_running_batch = True
        if hasattr(self, 'reset_crawler_session_state'):
            self.reset_crawler_session_state(clear_organizer=True)
        self.log(f"\n" + "="*85)
        self.log(f"🚀 [CÀO HÀNG LOẠT: TRUYỆN {idx + 1}/{len(self.batch_queue)}]: {target_url}")
        self.log("="*85)

        self.url_entry.blockSignals(True)
        self.url_entry.setText(target_url)
        self._last_checked_url = target_url
        self.url_entry.blockSignals(False)

        # Tự động nạp thông tin và kích hoạt cào
        self.load_st_info(auto_start_after=True)

    def check_and_run_next_in_batch(self):
        """Kiểm tra và tự động chuyển sang truyện tiếp theo khi hoàn thành truyện hiện tại."""
        if not getattr(self, 'batch_queue', None) or len(self.batch_queue) == 0:
            return

        self.current_batch_index += 1
        if self.current_batch_index < len(self.batch_queue):
            next_url = self.batch_queue[self.current_batch_index]
            self.log(f"\n" + "="*85)
            self.log(f"🎉 [CHUYỂN TRUYỆN TIẾP THEO] Hoàn thành truyện {self.current_batch_index}/{len(self.batch_queue)}!")
            self.log(f"👉 Đang tự động chuyển sang truyện {self.current_batch_index + 1}/{len(self.batch_queue)}: {next_url}")
            self.log("="*85)
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(2500, self.start_batch_crawling)
        else:
            self.log(f"\n🏆 [HOÀN TẤT CÀO HÀNG LOẠT] Đã cào xong thành công toàn bộ {len(self.batch_queue)} truyện trong file TXT!")
            total_done = len(self.batch_queue)
            self.batch_queue = []
            self.current_batch_index = -1
            self.is_running_batch = False
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.information(
                self,
                "Cào hàng loạt hoàn tất",
                f"Chúc mừng! Đã cào thành công toàn bộ {total_done} truyện trong danh sách file TXT."
            )

    def on_url_changed(self, text):
        text = text.strip()
        if not text or len(text) < 8:
            if hasattr(self, 'url_debounce_timer'):
                self.url_debounce_timer.stop()
            if hasattr(self, 'lbl_detect_hint'):
                self.lbl_detect_hint.hide()
            if hasattr(self, 'url_entry'):
                self.url_entry.setStyleSheet("")
            if not text:
                self._last_checked_url = ""
                self._last_invalid_url = ""
            return

        # Khởi động debounce timer 400ms để không gián đoạn người dùng khi đang gõ
        if hasattr(self, 'url_debounce_timer'):
            self.url_debounce_timer.start(400)
        else:
            self._check_url_and_prompt()

    def set_url_entry_silently(self, url_text):
        """Cập nhật ô Link STV mà KHÔNG kích hoạt popup hỏi tự động cào."""
        if hasattr(self, 'url_debounce_timer') and self.url_debounce_timer.isActive():
            self.url_debounce_timer.stop()
        clean_u = (url_text or "").strip()
        if clean_u:
            is_valid, identity, _ = is_valid_stv_novel_url(clean_u)
            if is_valid:
                menu_url = identity.get('menu_url') or normalize_stv_url(clean_u)
                self._last_checked_url = menu_url
                if hasattr(self, 'url_entry'):
                    self.url_entry.blockSignals(True)
                    self.url_entry.setText(clean_u)
                    self.url_entry.blockSignals(False)
                    self.url_entry.setStyleSheet("QLineEdit { border: 1.5px solid #4CAF50; border-radius: 4px; padding: 4px; }")
                if hasattr(self, 'lbl_detect_hint'):
                    host = identity.get('host', '').upper()
                    bookid = identity.get('bookid', '')
                    cid = identity.get('cid')
                    cid_txt = f" | Mở Chương ID: {cid}" if cid else ""
                    self.lbl_detect_hint.setText(f"✅ Đã nhận diện link truyện STV [Nguồn: {host} | ID: {bookid}{cid_txt}]")
                    self.lbl_detect_hint.setStyleSheet("color: #4CAF50; font-size: 11px; font-weight: bold; padding: 2px;")
                    self.lbl_detect_hint.show()
                return
            self._last_checked_url = clean_u
        if hasattr(self, 'url_entry'):
            self.url_entry.blockSignals(True)
            self.url_entry.setText(clean_u)
            self.url_entry.blockSignals(False)

    def _check_url_and_prompt(self):
        if hasattr(self, 'url_debounce_timer'):
            self.url_debounce_timer.stop()

        if getattr(self, 'is_refilling', False) or getattr(self, 'is_crawling', False):
            return

        text = self.url_entry.text().strip() if hasattr(self, 'url_entry') else ""
        if not text or len(text) < 8:
            if hasattr(self, 'lbl_detect_hint'):
                self.lbl_detect_hint.hide()
            if hasattr(self, 'url_entry'):
                self.url_entry.setStyleSheet("")
            return

        is_valid, identity, msg = is_valid_stv_novel_url(text)

        if not is_valid:
            # 1. THÔNG BÁO LINK KHÔNG HỢP LỆ
            if hasattr(self, 'url_entry'):
                self.url_entry.setStyleSheet("QLineEdit { border: 1.5px solid #FF5252; border-radius: 4px; padding: 4px; }")
            if hasattr(self, 'lbl_detect_hint'):
                self.lbl_detect_hint.setText(f"⚠️ {msg}")
                self.lbl_detect_hint.setStyleSheet("color: #FF5252; font-size: 11px; font-weight: bold; padding: 2px;")
                self.lbl_detect_hint.show()
            # Ghi log cảnh báo nếu nội dung link thay đổi
            if getattr(self, "_last_invalid_url", "") != text:
                self._last_invalid_url = text
                self.log(f"⚠️ [Kiểm tra Link]: {msg}")
            # Tuyệt đối KHÔNG hiện popup khi link chưa đúng
            return

        # 2. LINK HỢP LỆ SANGTACVIET
        self._last_invalid_url = ""
        host = identity.get('host', '').upper()
        bookid = identity.get('bookid', '')
        cid = identity.get('cid')
        menu_url = identity.get('menu_url', text)
        canon_url = normalize_stv_url(text)

        # Tự động chuẩn hóa hiển thị trên ô nhập nếu thiếu giao thức https://
        if not text.startswith("http") and canon_url:
            self.url_entry.blockSignals(True)
            self.url_entry.setText(canon_url)
            self.url_entry.blockSignals(False)

        # Viền xanh lá và thông báo nhận diện thành công
        if hasattr(self, 'url_entry'):
            self.url_entry.setStyleSheet("QLineEdit { border: 1.5px solid #4CAF50; border-radius: 4px; padding: 4px; }")
        if hasattr(self, 'lbl_detect_hint'):
            cid_txt = f" | Mở Chương ID: {cid}" if cid else ""
            self.lbl_detect_hint.setText(f"✅ Đã nhận diện link truyện STV [Nguồn: {host} | ID: {bookid}{cid_txt}]")
            self.lbl_detect_hint.setStyleSheet("color: #4CAF50; font-size: 11px; font-weight: bold; padding: 2px;")
            self.lbl_detect_hint.show()

        # 3. KIỂM TRA LINK MỚI ĐỂ HIỆN POPUP BẮT ĐẦU
        last_url = getattr(self, "_last_checked_url", "")
        # Nếu link này trùng với link đã hỏi trước đó -> không hiện lại popup làm phiền
        if last_url and (last_url == menu_url or last_url == canon_url or last_url == text):
            return

        self._last_checked_url = menu_url

        if hasattr(self, 'reset_crawler_session_state'):
            self.reset_crawler_session_state(clear_organizer=True)

        # Nếu đang trong tiến trình cào hàng loạt tự động, không hiện popup hỏi mà để hệ thống tự chạy
        if getattr(self, 'is_running_batch', False) or getattr(self, 'is_auto_start_mode', False):
            return

        # Hiện popup hỏi 1 câu duy nhất:
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle(f"🚀 Bắt đầu cào truyện SangTacViet [{host}]")
        msg_box.setIcon(QMessageBox.Icon.Question)

        detail_cid = f"\n• 📍 Chương chỉ định: ID {cid}" if cid else ""
        msg_box.setText(
            f"🎉 Đã nhận diện thành công link truyện SangTacViet:\n"
            f"• 🏷️ Nguồn truyện: {host}\n"
            f"• 🆔 Mã truyện (BookID): {bookid}{detail_cid}\n"
            f"• 🔗 Link Menu chuẩn: {menu_url}\n\n"
            f"Bạn có muốn BẮT ĐẦU CÀO TỰ ĐỘNG TỪ A-Z NGAY KHÔNG?\n\n"
            f"• 🚀 BẮT ĐẦU CÀO NGAY: Tool tự động nạp thông tin, tự kiểm tra cào mới / cào nối tiếp và cào liên tục đến khi hết truyện mà không hỏi thêm gì nữa.\n"
            f"• ✏️ SỬA THỦ CÔNG: Chỉ nạp thông tin lên giao diện để bạn chỉnh sửa rồi tự bấm 'Bắt Đầu Cào' thủ công."
        )
        btn_auto = msg_box.addButton("🚀 BẮT ĐẦU CÀO NGAY (TỰ ĐỘNG)", QMessageBox.ButtonRole.YesRole)
        btn_manual = msg_box.addButton("✏️ Sửa thủ công thông tin", QMessageBox.ButtonRole.NoRole)
        btn_cancel = msg_box.addButton("❌ Hủy", QMessageBox.ButtonRole.RejectRole)
        msg_box.setDefaultButton(btn_auto)

        msg_box.exec()
        clicked = msg_box.clickedButton()

        if clicked == btn_auto:
            self.log(f"🚀 [Chế độ tự động]: Bắt đầu cào tự động từ A-Z cho: {menu_url}")
            self.load_st_info(auto_start_after=True)
        elif clicked == btn_manual:
            self.log("✏️ [Chế độ thủ công]: Nạp thông tin truyện lên giao diện để người dùng chỉnh sửa...")
            self.load_st_info(auto_start_after=False)
        else:
            self.log("ℹ️ Đã đóng hộp thoại. Bạn có thể bấm '🔄 Tải Thông Tin' hoặc '🚀 Bắt Đầu Cào' bất cứ lúc nào.")

    def load_st_info(self, auto_start_after=False):
        url = self.url_entry.text().strip()
        is_valid, identity, err_msg = is_valid_stv_novel_url(url)
        if not is_valid:
            QMessageBox.warning(
                self,
                "Link không hợp lệ",
                f"Không thể tải thông tin truyện:\n{err_msg}\n\n"
                f"Vui lòng nhập đúng đường link truyện SangTacViet (Dạng: https://sangtacviet.pro/truyen/<nguồn>/<id>/)!"
            )
            return

        target_menu_url = identity.get('menu_url') or normalize_stv_url(url)

        def task():
            self.safe_emit_run_on_main(lambda: self.btn_load_info.setEnabled(False))
            self.safe_emit_run_on_main(lambda: self.btn_load_info.setText("Đang tải..."))
            self.log("⏳ Đang mở trình duyệt để lấy thông tin truyện...")
            try:
                # KHÓA DANH TÍNH NGUỒN TRUYỆN ĐƯỢC CHỈ ĐỊNH
                self.target_source_identity = identity or extract_stv_novel_identity(url)
                
                driver = self.get_or_create_driver(is_initial=True)
                if not driver: return
                driver.get(target_menu_url)
                time.sleep(4)
                
                # Check login status
                is_logged_in = driver.execute_script("return document.getElementById('tm-user-avatar') !== null")
                if not is_logged_in:
                    user = self.user_entry.text().strip()
                    pwd = self.pwd_entry.text().strip()
                    if user and pwd:
                        self.log(f"🔑 Chưa đăng nhập! Đang tự động đăng nhập với tài khoản {user}...")
                        driver.execute_script('''
                            if (typeof openloginmodal === 'function') {
                                openloginmodal();
                            } else {
                                let btn = document.querySelector('a[onclick*="openloginmodal"]');
                                if (btn) btn.click();
                            }
                        ''')
                        time.sleep(2)
                        driver.execute_script(f'''
                            let u = document.querySelector('input[name="user"]');
                            let p = document.querySelector('input[name="psw"]');
                            if (u && p) {{
                                u.value = "{user}";
                                p.value = "{pwd}";
                                u.dispatchEvent(new Event('input', {{bubbles:true}}));
                                p.dispatchEvent(new Event('input', {{bubbles:true}}));
                                if (typeof loginstv === "function") {{
                                    loginstv();
                                }} else {{
                                    let enterEvent = new KeyboardEvent('keyup', {{keyCode: 13}});
                                    p.dispatchEvent(enterEvent);
                                }}
                            }}
                        ''')
                        time.sleep(3)
                        is_logged_in = driver.execute_script("return document.getElementById('tm-user-avatar') !== null")
                        
                        if not is_logged_in:
                            self.log("⚠️ Đang chờ xử lý Captcha... Vui lòng tự tick Captcha trên trình duyệt nếu có! (Chờ tối đa 30s)")
                            for _ in range(30):
                                time.sleep(1)
                                if driver.execute_script("return document.getElementById('tm-user-avatar') !== null"):
                                    is_logged_in = True
                                    break
                                    
                        if is_logged_in:
                            self.log("✅ Đăng nhập thành công!")
                        else:
                            self.log("⚠️ Đăng nhập tự động thất bại (hoặc hết hạn chờ Captcha), vui lòng kiểm tra lại tài khoản!")
                else:
                    self.log("✅ Trình duyệt đã lưu trạng thái đăng nhập từ trước!")
                
                # Scroll to load JS
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1)
                
                # Đợi danh sách chương nạp xong nếu DOM chưa có link
                has_dom_links = False
                try:
                    has_dom_links = driver.execute_script("return document.querySelectorAll('#chaptercontainerinner a, #chapterlist a, .chapterlist a, a.listchapitem').length > 0;")
                except Exception:
                    pass
                if not has_dom_links:
                    self.wait_and_ensure_stv_chapterlist(driver, max_wait=10, max_f5=1)
                
                # Get total chapters, title, and status
                canonical_list = None
                try:
                    ident = getattr(self, 'target_source_identity', {}) or {}
                    b_meta = driver.execute_script(r'''
                        let b = window.bookinfo || {};
                        let p = window.location.pathname.split('/').filter(x => x);
                        return {
                            host: b.host || (p.length > 1 ? p[1] : ''),
                            subid: b.subid || (p.length > 2 ? p[2] : '1'),
                            bookid: b.id || (p.length > 3 ? p[3] : (p.length > 2 ? p[2] : ''))
                        };
                    ''')
                    tgt_h = ident.get('host') or b_meta.get('host')
                    tgt_b = ident.get('bookid') or b_meta.get('bookid')
                    tgt_s = ident.get('subid') or b_meta.get('subid', '1')
                    if tgt_h and tgt_b:
                        canonical_list = self.get_stv_canonical_chapters(driver, tgt_h, tgt_b, tgt_s)
                        if canonical_list:
                            canonical_list = self.validate_and_filter_canonical_chapters(canonical_list, tgt_h, tgt_b)
                except Exception:
                    pass

                # Lấy số chương thực tế từ thẻ nguồn (ví dụ: 'sfacg 75 chương' -> 75)
                src_chaps = self.get_stv_source_chapter_count(driver)

                if canonical_list:
                    # CHỈ giới hạn nếu số chương trong mục lục vượt quá xa số chương nguồn (chênh lệch > 50% và > 20 chương, vd: 1146 vs 75).
                    # Tuyệt đối KHÔNG cắt nếu chỉ chênh lệch vài chương do STV cập nhật trễ hoặc phiên ngoại (vd: 241 vs 239, 97 vs 96).
                    if src_chaps > 0 and len(canonical_list) > int(src_chaps * 1.5) and (len(canonical_list) - src_chaps) > 20:
                        self.log(f"ℹ️ Nguồn [{tgt_h or 'STV'}]: Nhận diện {src_chaps} chương khả dụng từ nguồn (đã lọc bỏ {len(canonical_list) - src_chaps} chương VIP khóa/chưa ra).")
                        canonical_list = canonical_list[:src_chaps]
                    total_chaps = len(canonical_list)
                    self.stv_canonical_chapters = canonical_list
                    self.apply_auto_sequence_mode(canonical_list, is_initial_scan=True)
                else:
                    dom_titles = driver.execute_script(r"""
                        let links = Array.from(document.querySelectorAll('a.listchapitem, .chapterlist a'));
                        return links.map(a => (a.innerText || a.textContent || '').trim()).filter(t => t);
                    """)
                    if dom_titles and len(dom_titles) > 0:
                        if src_chaps > 0 and src_chaps < len(dom_titles):
                            dom_titles = dom_titles[:src_chaps]
                        self.apply_auto_sequence_mode([{'title': t} for t in dom_titles], is_initial_scan=True)

                    if src_chaps > 0:
                        total_chaps = src_chaps
                    else:
                        total_chaps = driver.execute_script(r"""
                            let chaps = document.querySelectorAll('a.listchapitem');
                            if (chaps && chaps.length > 0) return chaps.length;
                            let links = Array.from(document.querySelectorAll('a')).filter(a => {
                                let t = (a.innerText || a.textContent || '').trim();
                                return /^(chương|hồi|thứ|tiết|thiết lập lại|đặt lại|chap|chapter|\d+)/i.test(t);
                            });
                            if (links.length > 0) return links.length;
                            let m = (document.title || '').match(/[-–—]\s*(\d+)\s*chương/i);
                            if (m) return parseInt(m[1]);
                            return 0;
                        """)
                
                # Kiểm tra xem Chương 1 có nằm ở đầu danh sách không.
                # Nếu Chương 1 không nằm đầu danh sách (có chương thông báo, mở đầu, ngoại truyện hoặc Chương 0 đứng trước Chương 1)
                # -> Đánh dấu truyện bắt đầu từ Chương 0 để tự động điền 'Từ chương số: 0'
                has_chapter_zero = False
                org = getattr(self, 'chapter_organizer', None) or NovelChapterOrganizer()

                # 1. Kiểm tra từ danh sách mục lục chuẩn (canonical_list) nếu có (ƯU TIÊN TUYỆT ĐỐI)
                if canonical_list and len(canonical_list) > 0:
                    first_item = canonical_list[0]
                    first_num = first_item.get('chap_num')
                    if first_num is None:
                        first_num = org.extract_main_number(first_item.get('title', ''))
                        first_item['chap_num'] = first_num

                    if first_num == 0:
                        has_chapter_zero = True
                    elif first_num != 1:
                        # Chỉ coi là có chương 0 nếu thực sự có Chương 1 ở phía sau
                        has_ch1_later = any((x.get('chap_num') == 1 or org.extract_main_number(x.get('title', '')) == 1) for x in canonical_list[1:])
                        if has_ch1_later:
                            has_chapter_zero = True
                            first_item['chap_num'] = 0
                        else:
                            has_chapter_zero = False
                    else:
                        has_chapter_zero = False

                # 2. Kiểm tra từ dom_titles nếu KHÔNG có canonical_list
                elif 'dom_titles' in locals() and dom_titles and len(dom_titles) > 0:
                    first_t = dom_titles[0]
                    first_num = org.extract_main_number(first_t)
                    if first_num == 0:
                        has_chapter_zero = True
                    elif first_num != 1:
                        has_ch1_later = any(org.extract_main_number(t) == 1 for t in dom_titles[1:])
                        if has_ch1_later:
                            has_chapter_zero = True

                # 3. Quét trực tiếp trên DOM của trình duyệt (chỉ khi không có canonical_list và dom_titles)
                elif not has_chapter_zero:
                    has_chapter_zero = driver.execute_script(r"""
                        let rawLinks = Array.from(document.querySelectorAll('a.listchapitem, .chapterlist a, #chaptercontainerinner a, #chapterlist a'));
                        let links = rawLinks.filter(a => {
                            if (!a) return false;
                            if (a.classList && (a.classList.contains('rd-tag') || a.classList.contains('tag-source') || a.classList.contains('nav-link') || a.classList.contains('btn'))) return false;
                            let txt = (a.innerText || a.textContent || '').trim();
                            if (!txt) return false;
                            if (/^[a-zA-Z0-9_\-]{2,15}\s*\(\s*\d+\s*\)$/i.test(txt)) return false;
                            let p = a.closest('.flex, .blk-top, .blk-bot');
                            if (p) {
                                let pt = p.innerText || '';
                                if (pt.includes('Nguồn:') || pt.includes('Source:') || pt.includes('Mở rộng') || pt.includes('Cập nhật')) return false;
                            }
                            return true;
                        });
                        if (links.length > 0) {
                            let firstText = (links[0].innerText || links[0].textContent || '').trim();
                            if (/^Chương\s*0\s*[:：\s$]/i.test(firstText) || /^0\s*[,~.:\-\s]/.test(firstText)) {
                                return true;
                            }
                            let isCh1First = /(?:^|\D)(?:Chương|Chapter|Thứ|Thu)\s*0*1(?:\D|$)/i.test(firstText) || /^0*1\s*[,~.:\-\s]/.test(firstText);
                            if (!isCh1First) {
                                let hasCh1Later = links.slice(1).some(a => {
                                    let t = (a.innerText || a.textContent || '').trim();
                                    return /(?:^|\D)(?:Chương|Chapter|Thứ|Thu)\s*0*1(?:\D|$)/i.test(t) || /^0*1\s*[,~.:\-\s]/.test(t);
                                });
                                if (hasCh1Later) {
                                    return true;
                                }
                            }
                        }
                        return false;
                    """)
                st_title = driver.execute_script("return document.title")
                # --- ĐỐI CHIẾU TRẠNG THÁI: META vs TAB (F5 tối đa 2 lần nếu lệch hoặc mạng chậm) ---
                st_status = ""
                s_meta = ""
                s_tab = ""
                max_f5 = 2

                for f5_idx in range(max_f5 + 1):
                    # Đợi thêm nếu mạng chậm đang tải danh sách chương
                    for _wait in range(12):
                        time.sleep(0.3)
                        cur_status_info = get_stv_meta_and_tab_status(driver)
                        if cur_status_info.get('tab') or not cur_status_info.get('loading'):
                            break

                    cur_status_info = get_stv_meta_and_tab_status(driver)
                    s_meta = cur_status_info.get('meta', '')
                    s_tab = cur_status_info.get('tab', '')

                    self.log(f"🔍 [Đối chiếu trạng thái]: Thẻ Meta = '{s_meta or 'Chưa rõ'}' | Hiển thị trên Tab = '{s_tab or 'Chưa rõ'}'")

                    # 1. ƯU TIÊN SỐ 1: Lấy trực tiếp từ GIAO DIỆN web (s_tab)
                    if s_tab:
                        st_status = s_tab
                        self.log(f"   ✅ Ưu tiên nhận diện trạng thái từ GIAO DIỆN web: [{st_status}]{f' (Thẻ Meta: {s_meta})' if s_meta and s_meta != s_tab else ''}!")
                        break

                    # 2. Dự phòng: Nếu giao diện chưa nạp được thì lấy từ thẻ Meta
                    if s_meta:
                        st_status = s_meta
                        self.log(f"   ℹ️ Giao diện chưa hiển thị rõ, lấy trạng thái từ thẻ Meta: [{st_status}]")
                        break

                    # 3. Nếu cả 2 đều chưa có => F5 lại xem thử tối đa 2 lần (đợi thêm load nếu mạng chậm)
                    if f5_idx < max_f5:
                        self.log(f"   🔄 Đang nạp danh mục trạng thái -> F5 kiểm tra lại lần {f5_idx + 1}/{max_f5}...")
                        driver.refresh()
                        time.sleep(3.0)
                        try:
                            driver.execute_script("window.scrollTo(0, 300);")
                        except Exception:
                            pass
                    else:
                        self.log(f"   ⚠️ Sau {max_f5} lần F5, chưa nhận diện được trạng thái trên giao diện!")

                # 4. Nếu vẫn chưa xác định được => Đưa ra hộp thoại hỏi người dùng lại (hoặc tự động nếu auto_start_after)
                if not st_status:
                    if auto_start_after:
                        st_status = s_tab or s_meta or "Đang Ra"
                        self.log(f"🤖 [Tự động hóa]: Tự động gán trạng thái truyện: [{st_status}]")
                    else:
                        self.log("❓ Đang hiển thị hộp thoại để bạn chọn trạng thái chuẩn xác...")
                        chosen_status = ""
                        ev_status = threading.Event()
                        def ask_mismatch_status():
                            from PyQt6.QtWidgets import QMessageBox
                            nonlocal chosen_status
                            msg = QMessageBox(self)
                            msg.setWindowTitle("Xác nhận trạng thái truyện")
                            txt_meta = s_meta if s_meta else "Chưa nhận diện"
                            txt_tab = s_tab if s_tab else "Chưa nhận diện"
                            msg.setText(
                                f"Phát hiện trạng thái truyện giữa mã nguồn và hiển thị bị lệch:\n\n"
                                f"• Thẻ Meta (Mã nguồn): {txt_meta}\n"
                                f"• Hiển thị trên Tab: {txt_tab}\n\n"
                                f"Vui lòng chọn trạng thái chính xác của truyện:"
                            )
                            msg.setIcon(QMessageBox.Icon.Question)
                            btn_ht = msg.addButton("✅ Hoàn Thành", QMessageBox.ButtonRole.AcceptRole)
                            btn_dr = msg.addButton("📖 Đang Ra", QMessageBox.ButtonRole.AcceptRole)
                            btn_tn = msg.addButton("⏸️ Tạm Ngưng", QMessageBox.ButtonRole.AcceptRole)

                            # Đặt nút mặc định theo bên có giá trị rõ ràng
                            if s_tab == "Hoàn Thành" or s_meta == "Hoàn Thành":
                                msg.setDefaultButton(btn_ht)
                            elif s_tab == "Đang Ra" or s_meta == "Đang Ra":
                                msg.setDefaultButton(btn_dr)

                            msg.exec()
                            clicked = msg.clickedButton()
                            if clicked == btn_ht:
                                chosen_status = "Hoàn Thành"
                            elif clicked == btn_dr:
                                chosen_status = "Đang Ra"
                            elif clicked == btn_tn:
                                chosen_status = "Tạm Ngưng"
                            else:
                                chosen_status = s_tab or s_meta or "Đang Ra"
                            ev_status.set()

                        self.safe_emit_run_on_main(ask_mismatch_status)
                        ev_status.wait()
                        st_status = chosen_status
                        self.log(f"👉 Trạng thái được chọn: [{st_status}]")
                
                clean_title = re.sub(r'\s*[-–—]\s*\d+\s*chương.*$', '', st_title, flags=re.IGNORECASE).strip()
                clean_title = clean_title.split(" - ")[0].strip()
                if not clean_title: clean_title = st_title
                
                # Check local scraped chapters
                import glob
                out_dir = getattr(self, "save_dir", MockVar("")).get().strip()
                
                ui_novel_name = self.novel_name_var.get().strip()
                
                # Luôn dùng tên mới lấy từ web nếu khác tên đang hiển thị trên giao diện (tránh lỗi tên cũ là chuỗi con của tên mới, vd: '( Lấp hố ) ...')
                if ui_novel_name and ui_novel_name.lower().strip() != clean_title.lower().strip():
                    self.log(f"[*] Chuyển sang truyện mới: {clean_title}")
                    novel_name = clean_title
                else:
                    novel_name = clean_title if clean_title else ui_novel_name
                    
                import unicodedata
                safe_name = re.sub(r'[\\/*?:"<>|]', "", novel_name).strip().rstrip('.')
                safe_name_norm = unicodedata.normalize('NFC', safe_name).lower()
                
                # Tìm thư mục thực sự trên đĩa (có chứa prefix trạng thái)
                # Luôn tính lại out_dir theo tên mới để không bị kẹt save_dir của truyện trước
                root_d = self.root_dir.get().strip()
                found_dir = ""
                try:
                    for d in os.listdir(root_d):
                        d_path = os.path.join(root_d, d)
                        if os.path.isdir(d_path):
                            match = re.match(r'^(?:Hoàn Thành|Đang Ra|Tạm Ngưng|Chưa Rõ) - (.*)$', d)
                            existing_name = match.group(1).strip() if match else d.strip()
                            existing_name_norm = unicodedata.normalize('NFC', existing_name).lower()
                            if safe_name_norm == existing_name_norm:
                                found_dir = d_path
                                break
                except Exception: pass
                
                out_dir = found_dir if found_dir else os.path.normpath(os.path.join(root_d, f"{st_status} - {safe_name}").strip())
                out_dir = os.path.normpath(str(out_dir).strip())
                
                if found_dir:
                    # Trùng tên -> logic như nút Chọn truyện cũ cào tiếp
                    folder_name = os.path.basename(found_dir)
                    match = re.match(r'^(Hoàn Thành|Đang Ra|Tạm Ngưng|Chưa Rõ) - (.*)$', folder_name)
                    
                    # Kiểm tra xem thư mục cũ có file chương thực tế không
                    has_scraped_files = False
                    try:
                        for f in os.listdir(found_dir):
                            if f.endswith('.txt'):
                                has_scraped_files = True
                                break
                    except Exception:
                        pass
                    
                    if not has_scraped_files:
                        # Thư mục rỗng (không có file txt nào) -> Xóa để tạo đúng theo trạng thái mới
                        try:
                            for f_item in os.listdir(found_dir):
                                os.remove(os.path.join(found_dir, f_item))
                            os.rmdir(found_dir)
                        except Exception:
                            pass
                        found_dir = ""
                        out_dir = os.path.normpath(os.path.join(root_d, f"{st_status} - {safe_name}").strip())
                        self.save_dir.set(out_dir)
                    else:
                        # Thư mục cũ có file: nếu truyện đã chuyển trạng thái sang Hoàn Thành thì cập nhật tên thư mục
                        if st_status == "Hoàn Thành" and match and match.group(1) == "Đang Ra":
                            new_folder_name = f"Hoàn Thành - {match.group(2)}"
                            new_dir_path = os.path.normpath(os.path.join(root_d, new_folder_name).strip())
                            try:
                                os.rename(found_dir, new_dir_path)
                                found_dir = new_dir_path
                                out_dir = new_dir_path
                                self.log(f"🎉 Truyện đã hoàn thành online! Tự động cập nhật tên thư mục: '{folder_name}' -> '{new_folder_name}'")
                            except Exception:
                                pass
                        elif not match and st_status:
                            # Thư mục cũ chưa có tiền tố trạng thái -> Chuẩn hóa tên thư mục cũ thêm trạng thái
                            new_folder_name = f"{st_status} - {folder_name}"
                            new_dir_path = os.path.normpath(os.path.join(root_d, new_folder_name).strip())
                            try:
                                os.rename(found_dir, new_dir_path)
                                found_dir = new_dir_path
                                out_dir = new_dir_path
                                self.log(f"📁 Chuẩn hóa tên thư mục cũ thêm trạng thái: '{folder_name}' -> '{new_folder_name}'")
                            except Exception:
                                pass
                        elif match:
                            st_status = match.group(1)
                        self.save_dir.set(found_dir)
                else:
                    self.save_dir.set(out_dir)
                    
                out_format_val = self.format_var.get()
                max_scraped, latest_chap_title, latest_chap_content, meta = self.get_novel_history(out_dir, out_format_val)
                            
                self.log(f"✅ Truyện: {clean_title}")
                if max_scraped > 0:
                    part_info = f" (Phần {meta.get('latest_part')})" if meta.get('has_parts') and meta.get('latest_part') else ""
                    self.log(f"✅ Đã quét thấy {total_chaps} chương online. Máy phát hiện lịch sử cũ đã cào được {max_scraped} chương{part_info}: {latest_chap_title}!")
                    if latest_chap_content:
                        self.update_live_preview(f"[Đã cào] {latest_chap_title}", latest_chap_content.strip())
                else:
                    self.log(f"✅ Đã quét thấy {total_chaps} chương online. Truyện mới, chưa có lịch sử cào.")
                
                # Nếu phát hiện thư mục cũ chưa có file dữ liệu cấu trúc (lich_su_cao.json), hỏi xác nhận người dùng (hoặc tự động nếu auto_start_after)
                user_confirmed_choice = [None]
                if found_dir and max_scraped > 0 and meta.get("is_old_unstructured"):
                    if auto_start_after:
                        user_confirmed_choice[0] = "yes"
                        self.log(f"🤖 [Tự động hóa]: Tự động tiếp tục cào nối tiếp từ Chương {max_scraped + 1}...")
                    else:
                        self.log("⚠️ Phát hiện thư mục truyện cũ chưa có file dữ liệu cấu trúc (lich_su_cao.json). Đang hỏi xác nhận...")
                        ev_confirm = threading.Event()
                        def ask_confirm_old():
                            try:
                                ok = self.prompt_confirm_old_novel_chapter(max_scraped, latest_chap_title, meta, directory=out_dir)
                                user_confirmed_choice[0] = "yes" if ok else "no"
                            finally:
                                ev_confirm.set()
                        self.safe_emit_run_on_main(ask_confirm_old)
                        ev_confirm.wait()
                
                # Nếu không nhận diện được trạng thái, hỏi người dùng (hoặc tự gán nếu auto_start_after)
                if not st_status:
                    if auto_start_after:
                        st_status = "Đang Ra"
                        self.log(f"🤖 [Tự động hóa]: Tự động gán trạng thái mặc định: [{st_status}]")
                    else:
                        self.log("⚠️ Không tự nhận diện được trạng thái truyện. Đang hỏi bạn...")
                        chosen_status = ""
                        ev_status = threading.Event()
                        def ask_status():
                            from PyQt6.QtWidgets import QMessageBox
                            nonlocal chosen_status
                            msg = QMessageBox(self)
                            msg.setWindowTitle("Chọn trạng thái truyện")
                            msg.setText(f"Không tự nhận diện được trạng thái của truyện:\n\"{clean_title}\"\n\nVui lòng chọn trạng thái:")
                            msg.setIcon(QMessageBox.Icon.Question)
                            btn_ht = msg.addButton("✅ Hoàn Thành", QMessageBox.ButtonRole.AcceptRole)
                            btn_dr = msg.addButton("📖 Đang Ra", QMessageBox.ButtonRole.AcceptRole)
                            btn_tn = msg.addButton("⏸️ Tạm Ngưng", QMessageBox.ButtonRole.AcceptRole)
                            msg.exec()
                            clicked = msg.clickedButton()
                            if clicked == btn_ht:
                                chosen_status = "Hoàn Thành"
                            elif clicked == btn_dr:
                                chosen_status = "Đang Ra"
                            elif clicked == btn_tn:
                                chosen_status = "Tạm Ngưng"
                            else:
                                chosen_status = "Đang Ra"
                            ev_status.set()
                        self.safe_emit_run_on_main(ask_status)
                        ev_status.wait()
                        st_status = chosen_status
                        self.log(f"📌 Đã chọn trạng thái: {st_status}")
                
                # Auto update UI
                self.safe_emit_run_on_main(lambda: self.lbl_info.setText(f"Đã Cào: {max_scraped} | Online: {total_chaps}"))
                self.safe_emit_run_on_main(lambda: self.novel_name_entry.setText(clean_title))
                self.safe_emit_run_on_main(lambda: self.combo_status.setCurrentText(st_status))
                
                if user_confirmed_choice[0] == "no":
                    # Người dùng bấm "Không đúng" -> prompt_confirm_old_novel_chapter đã highlight & focus start_chap_entry để người dùng tự nhập
                    pass
                elif user_confirmed_choice[0] == "yes":
                    # prompt_confirm_old_novel_chapter đã tự điền start_chap_entry và cập nhật nhãn xanh
                    pass
                else:
                    has_crawled_ch0 = meta.get('has_ch0_crawled', False)
                    if max_scraped == 0 and has_crawled_ch0:
                        auto_start = 1
                        self.log(f"📌 Đã cào Chương 0 ({latest_chap_title}) -> Tự động điền 'Từ chương số: 1' để cào nối tiếp.")
                    elif max_scraped == 0 and has_chapter_zero:
                        auto_start = 0
                        self.log("📌 Phát hiện Chương 1 không nằm đầu danh sách (có chương thông báo/mở đầu) -> Tự động điền 'Từ chương số: 0'!")
                    else:
                        auto_start = max_scraped + 1
                    self.safe_emit_run_on_main(lambda: self.start_chap_entry.setText(str(auto_start)))
                    self.safe_emit_run_on_main(lambda: self.start_chap_entry.setStyleSheet(""))
                    if max_scraped > 0 or has_crawled_ch0:
                        done_desc = f"Chương {max_scraped}" if max_scraped > 0 else "Chương 0"
                        self.safe_emit_run_on_main(lambda: (
                            self.lbl_detect_hint.setText(f"📌 Nhận diện từ lịch sử: Đã cào đến {done_desc}. Cào tiếp từ Chương {auto_start}."),
                            self.lbl_detect_hint.setStyleSheet("color: #4CAF50; font-size: 11px; font-weight: bold; padding: 2px;"),
                            self.lbl_detect_hint.show()
                        ))
                    elif has_chapter_zero:
                        self.safe_emit_run_on_main(lambda: (
                            self.lbl_detect_hint.setText("📌 Phát hiện Chương 1 không nằm đầu danh sách -> Tự động bắt đầu từ Chương 0."),
                            self.lbl_detect_hint.setStyleSheet("color: #4CAF50; font-size: 11px; font-weight: bold; padding: 2px;"),
                            self.lbl_detect_hint.show()
                        ))
                    else:
                        self.safe_emit_run_on_main(lambda: self.lbl_detect_hint.hide())

                # Lưu thông tin truyện chi tiết (Metadata) vào thư mục truyện nếu thư mục đã tồn tại hoặc tự động cào
                try:
                    from datetime import datetime
                    if auto_start_after or (found_dir and os.path.exists(found_dir)):
                        os.makedirs(out_dir, exist_ok=True)
                        meta_path = os.path.join(out_dir, "thong_tin_truyen.json")
                        story_meta = {
                            "ten_truyen": clean_title,
                            "trang_thai": st_status,
                            "tong_so_chuong": total_chaps,
                            "nguon": tgt_h,
                            "bookid": tgt_b,
                            "link_nguon": url,
                            "ngay_quet": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        }
                        with open(meta_path, 'w', encoding='utf-8') as f_meta:
                            json.dump(story_meta, f_meta, ensure_ascii=False, indent=2)
                        self.log("💾 Đã lưu siêu dữ liệu truyện vào thong_tin_truyen.json")
                except Exception:
                    pass

                # TỰ ĐỘNG BẮT ĐẦU CÀO NẾU ĐƯỢC KÍCH HOẠT CHẾ ĐỘ TỰ ĐỘNG
                if auto_start_after:
                    self.is_auto_start_mode = True
                    self.log("🚀 [TỰ ĐỘNG HÓA]: Toàn bộ thông tin đã sẵn sàng -> Tự động kích hoạt BẮT ĐẦU CÀO...")
                    self.safe_emit_run_on_main(lambda: QTimer.singleShot(700, self.start_scraping_thread))
                
            except Exception as e:
                self.log(f"❌ Lỗi tải thông tin: {e}")
            finally:
                self.safe_emit_run_on_main(lambda: self.btn_load_info.setEnabled(True))
                self.safe_emit_run_on_main(lambda: self.btn_load_info.setText("🔄 Tải Thông Tin && Đăng Nhập"))
                
        threading.Thread(target=task, daemon=True).start()

    def on_theme_changed(self, theme_name: str):
        """Cập nhật giao diện đồng bộ khi chuyển đổi Sáng/Tối"""
        self.setStyleSheet(get_tool_common_qss(theme_name))
        self._update_theme_components(theme_name)


# Aliases để tương thích hoàn toàn với AudioYT Launcher và các script gọi
CaoTruyenSTVApp = TruyenScraperApp
SangTacVietApp = TruyenScraperApp


# =====================================================================
# MODULE: main.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Điểm khởi động chính cho công cụ Cào Truyện SangTacViet (STV).
Hỗ trợ cả khởi động qua Launcher (nhúng / in-process), command line args và chạy độc lập.
"""

import sys
import os
import re
import argparse
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer



def main(argv=None):
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Tool cào truyện SangTacViet (STV)")
    parser.add_argument("--url", type=str, help="Link truyện hoặc link chương STV")
    parser.add_argument("--start", type=int, default=None, help="Chương bắt đầu")
    parser.add_argument("--end", type=int, default=999999, help="Chương kết thúc")
    parser.add_argument("--name", type=str, default="", help="Tên truyện")
    parser.add_argument("--status", type=str, default="Tạm Ngưng", help="Trạng thái truyện")
    parser.add_argument("--auto-run", action="store_true", help="Tự động bắt đầu cào khi mở app")
    
    if argv is not None:
        args, unknown = parser.parse_known_args(argv)
    else:
        args, unknown = parser.parse_known_args()

    app = QApplication.instance()
    is_new_app = False
    if not app:
        app = QApplication(sys.argv)
        is_new_app = True

    window = TruyenScraperApp()
    window.is_auto_run = args.auto_run

    # In log ra terminal khi chạy từ console/script
    window.signal_log.connect(lambda msg: print(msg, flush=True))
    window.signal_warn.connect(lambda msg: print(f"⚠️ {msg}", flush=True))

    if args.url:
        window.url_entry.blockSignals(True)
        window.url_entry.setText(args.url)
        window._last_checked_url = args.url
        window.url_entry.blockSignals(False)

    if args.name:
        window.novel_name_var.set(args.name)
        window.novel_name_entry.setText(args.name)

    if args.status:
        window.novel_status_var.set(args.status)
        idx = window.combo_status.findText(args.status)
        if idx >= 0:
            window.combo_status.setCurrentIndex(idx)

    if args.start is not None:
        window.start_chap_entry.setText(str(args.start))
    elif args.url and args.auto_run:
        root_dir = window.root_dir.get().strip()
        safe_name = re.sub(r'[\\/*?:"<>|]', "", window.novel_name_var.get()).strip().rstrip('.')
        novel_dir = os.path.join(root_dir, f"{window.novel_status_var.get().strip()} - {safe_name}")
        max_existing, _, _, _ = window.get_novel_history(novel_dir, window.format_var.get())
        target_start = max_existing + 1 if max_existing > 0 else 0
        window.start_chap_entry.setText(str(target_start))

    if args.end is not None:
        window.end_chap_entry.setText(str(args.end))

    window.show()

    if args.auto_run:
        QTimer.singleShot(1000, window.start_scraping_thread)

    if is_new_app:
        sys.exit(app.exec())
    return window


if __name__ == "__main__":
    main()
