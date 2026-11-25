# -*- coding: utf-8 -*-
"""
Trợ Lý Chuẩn Hóa & Sửa Lỗi Kịch Bản TTS Pro - AudioYT Studio
Chuẩn hóa văn bản, xưng hô, ngữ cảnh, dọn dẹp ký tự rác và tối ưu trước khi nạp vào TTS Piper.
Tác giả / Bản quyền: Lâm Chủ Bảo Toàn (lamchubaotoan@gmail.com)
"""

import os
import re
import sys
try:
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

_ws_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AudioTY_Workspace")
if _ws_path not in sys.path:
    sys.path.insert(0, _ws_path)

import difflib
import uuid
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QLineEdit, QPushButton, QComboBox, QCheckBox, 
    QTableWidget, QTableWidgetItem, QHeaderView, QProgressBar,
    QFileDialog, QMessageBox, QDialog, QTextEdit, QPlainTextEdit, QSplitter, QSpinBox,
    QAbstractItemView, QStyledItemDelegate, QInputDialog, QMenu, QFrame,
    QCompleter
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QTextCharFormat, QTextFormat, QTextCursor, QColor, QTextDocument, QAbstractTextDocumentLayout

try:
    from tools.sualoi.xulyvanban.nhandienten import extract_named_entities, replace_name_in_all_files, make_vietnamese_word_regex, capitalize_name
    from tools.sualoi.tientrinh.quettenrieng import chay_quet_ten_rieng
    from tools.sualoi.giaodien.hopthoai import SentenceNameEditDialog
except Exception as e:
    pass

try:
    import quick_input_helper
    quick_input_helper.enable_quick_input_buttons()
except Exception:
    pass


try:
    import emoji
    HAS_EMOJI_LIB = True
except ImportError:
    HAS_EMOJI_LIB = False

_RE_DIGITS = re.compile(r'(\d+)')
_RE_PART_SUFFIX = re.compile(r'[-_]p(?:art)?(\d+)(?:\.[a-zA-Z0-9]+)?$', re.IGNORECASE)
_RE_CHAP_RANGE = re.compile(r'ch(?:ương|ap)?(\d+)(?:-ch(?:ương|ap)?(\d+))?', re.IGNORECASE)

def smart_story_sort_key(file_or_path):
    """
    Sắp xếp chuẩn xác tuyệt đối cho cả:
    1. Chế độ chia theo phần: ch1-ch10.txt, ch1-ch10-p2.txt, ch1-ch5-p5.txt...
    2. Chế độ tuần tự liên tục: ch1-ch10.txt, ch11-ch20.txt, ch241-ch250.txt...
    3. Hỗ trợ mọi định dạng: .txt, .wav, .mp3, .m4a, .mp4, .mkv.
    """
    if not file_or_path:
        return ("", 0, 0, 0, [])
    s_str = str(file_or_path)
    folder = os.path.dirname(s_str).lower()
    name = os.path.basename(s_str)
    
    m_part = _RE_PART_SUFFIX.search(name)
    part_num = int(m_part.group(1)) if m_part else 1
    
    m_range = _RE_CHAP_RANGE.search(name)
    if m_range:
        start_ch = int(m_range.group(1))
        end_ch = int(m_range.group(2)) if m_range.group(2) else start_ch
    else:
        digits = _RE_DIGITS.findall(name)
        start_ch = int(digits[0]) if digits else 0
        end_ch = int(digits[1]) if len(digits) > 1 else start_ch
        
    fallback = [int(t) if t.isdigit() else t.lower() for t in _RE_DIGITS.split(name)]
    return (folder, part_num, start_ch, end_ch, fallback)

# ==========================================
# CÁC HÀM TIỆN ÍCH CHUẨN HÓA CHO PIPER TTS
# ==========================================
def number_to_vietnamese_words(n: int) -> str:
    if n == 0:
        return "không"
    digits = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
    units = ["", "nghìn", "triệu", "tỷ", "nghìn tỷ", "triệu tỷ"]

    def read_three_digits(num, is_highest=False):
        h = num // 100
        t = (num % 100) // 10
        u = num % 10
        res = []
        if h > 0 or not is_highest:
            res.append(digits[h] + " trăm")
        if t == 0:
            if u > 0 and (h > 0 or not is_highest):
                res.append("lẻ " + digits[u])
            elif u > 0 and is_highest:
                res.append(digits[u])
        elif t == 1:
            res.append("mười")
            if u == 1:
                res.append("một")
            elif u == 5:
                res.append("lăm")
            elif u > 0:
                res.append(digits[u])
        else:
            res.append(digits[t] + " mươi")
            if u == 1:
                res.append("mốt")
            elif u == 4:
                res.append("tư")
            elif u == 5:
                res.append("lăm")
            elif u > 0:
                res.append(digits[u])
        return " ".join(res)

    chunks = []
    temp = abs(n)
    while temp > 0:
        chunks.append(temp % 1000)
        temp //= 1000

    parts = []
    for i in range(len(chunks) - 1, -1, -1):
        c = chunks[i]
        if c == 0:
            continue
        words = read_three_digits(c, is_highest=(i == len(chunks) - 1))
        unit = units[i] if i < len(units) else ""
        if unit:
            parts.append(f"{words} {unit}")
        else:
            parts.append(words)

    prefix = "âm " if n < 0 else ""
    return prefix + " ".join(parts).strip()


def format_num_to_vietnamese(num_str: str) -> str:
    num_str = num_str.replace(',', '.')
    try:
        val = float(num_str)
        if val.is_integer():
            return number_to_vietnamese_words(int(val))
        parts = num_str.split('.')
        int_part = number_to_vietnamese_words(int(parts[0]))
        digit_names = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]
        dec_part = " ".join([digit_names[int(d)] for d in parts[1]])
        return f"{int_part} phẩy {dec_part}"
    except Exception:
        return num_str


# Pre-compiled regexes & constants cho làm sạch tốc độ cao
_BRACKET_CHARS = frozenset('([{<【《（〔）〕】》]}>)')
_NOISE_KEYWORDS = (
    'lão sáu', 'phun nhẹ', 'cười', 'khóc', 'đùa', 'chú thích', 'tác giả', 'dg', 'trans',
    'cv', 'converter', 'ảnh', 'xem lại', 'spoil', 'chương sau', 'nguồn', 'note', 'p/s', 'ps',
    'edit', 'haha', 'he he', 'nghỉ phép', 'bận việc', 'khen thưởng', 'minh chủ', 'cầu hoa',
    'cầu phiếu', 'mọi người', 'báo cáo', 'chấm than', 'mặt cười', 'mặt khóc', 'đại não',
    'kho chứa đồ', 'chớ vào', 'biến gả', 'đơn nữ chính', 'không hệ thống', 'tiểu lễ vật',
    'lễ vật', 'dặn dò', 'nhắc nhở', 'phía trước dặn dò', 'thủy nhiều',
    'thời gian hoạt động', 'vé điểm', 'sangtacviet', 'tải ảnh'
)
_NOISE_SIGNS = ('——', '~~', '***', '===', '---')
_STORY_KEYWORDS = ('tu vi', 'cảnh giới', 'tuổi', 'năm', 'thực chất', 'thầm nghĩ', 'nội tâm')

_RE_FULL_BRACKET = re.compile(r'^\s*[\(\{（\[](.*?)[\)\}）\]]\s*$')
_RE_NOISE_INSIDE = re.compile(r'[\d\*\#\s\.\-]+')
_RE_SYSTEM_BRACKETS_1 = re.compile(r'【(.*?)】')
_RE_SYSTEM_BRACKETS_2 = re.compile(r'《(.*?)》')
_RE_INNER_BRACKET = re.compile(r'[\(\{（\[](.*?)[\)\}）\]]')
_RE_EMPTY_BRACKET = re.compile(r'[\(\{（\[]\s*[\)\}）\]]')
_RE_OPEN_BRACKET_END = re.compile(r'\s*[\(\{（\[]\s*$')
_RE_CLOSE_BRACKET_START = re.compile(r'^\s*[\)\}）\]]\s*')
_RE_COMMAS_MULTI = re.compile(r',\s*,+')
_RE_COMMAS_SPACE = re.compile(r'\s+,')
_RE_MULTIPLE_SPACES = re.compile(r'\s+')
_RE_PUNCT_ONLY_LINE = re.compile(r'^[\s"\'\.,!\?\-:\(\)\[\]\{\}«»“”‘’\/\\%+=<>@#$*&^~`|—–…]+$')

_RE_CHAP_HEADER_SKIP = re.compile(r'^\s*(?:===\s*\[ĐÁNH DẤU CHƯƠNG|Tiêu đề:|Số chương:|Lý do:|Độ dài:|URL:|Thời gian:|Gợi ý:|Ghi chú:)')
_RE_TIME_HMS = re.compile(r'(?<![\d:])(\d{1,2}):(\d{2}):(\d{2})(?![\d:])')
_RE_TIME_HM = re.compile(r'(?<![\d:])(\d{1,2}):(\d{2})(?![\d:])')
_RE_DATE_ISO = re.compile(r'\b(\d{4})[/.-](\d{1,2})[/.-](\d{1,2})\b')
_RE_DATE_FULL = re.compile(r'(?i)(\bngày\s+)?\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b')
_RE_DATE_SHORT = re.compile(r'(?i)\b(ngày\s+)(\d{1,2})[/.-](\d{1,2})\b')
_RE_FRAC_TEXT = re.compile(r'\b(nam|anh|đúng|có|thắng|sống)\s*/\s*(nữ|em|sai|không|thua|chết)\b', re.IGNORECASE)
_RE_FRAC_SLASH = re.compile(r'(?<!\d)(\d+)/(\d+)(?!\d)')
_RE_PERCENT = re.compile(r'(^|[\s,.:;\'"“‘\(\[{<【])([+−\-±]?)\s*(\d+(?:[.,]\d+)?)\s*%')
_RE_TEMP_NEG = re.compile(r'(^|[\s,.:;\'"“‘\(\[{<【])[-−]\s*(\d+(?:[.,]\d+)?)\s*(?:°C|độ\s*C|độ\b)', re.IGNORECASE)
_RE_PLUS_MINUS = re.compile(r'(^|[\s,.:;\'"“‘\(\[{<【])±\s*(\d+(?:[.,]\d+)?)(?=$|[\s,.:;!?"”’\)\]}>】])')
_RE_RANGE = re.compile(r'(?<![\d\-/.])(\d+)\s*[-~–—]\s*(\d+)(?=\s+[a-zA-Z\u00C0-\u1EF9])')
_RE_MULT_BETWEEN = re.compile(r'(?<![a-zA-Z0-9\u00C0-\u1EF9])(\d+)\s*[xX*×]\s*(\d+)(?![a-zA-Z0-9\u00C0-\u1EF9])')
_RE_MULT_BEFORE = re.compile(r'(?i)(^|[\s,.:;!?\'"“”‘’\(\[{<【\)\]}>】])[xX×]\s*(\d+(?:[.,]\d+)?)(?=$|[\s,.:;!?"”’\)\]}>】])')
_RE_PLUS_BEFORE = re.compile(r'(^|[\s,.:;\'"“‘\(\[{<【])\+\s*(\d+(?:[.,]\d+)?)(?=$|[\s,.:;!?"”’\)\]}>】])')
_RE_MINUS_BEFORE = re.compile(r'(^|[\s,.:;\'"“‘\(\[{<【])[-−](\s*)(\d+(?:[.,]\d+)?)(?=$|[\s,.:;!?"”’\)\]}>】])')
_RE_REST_WORD = re.compile(r'^\s+[a-zA-Z\u00C0-\u1EF9]')
_COMPILED_ROMAN_MAP = [
    (re.compile(r'\bQuyển\s+I\b', re.IGNORECASE), 'Quyển một'),
    (re.compile(r'\bQuyển\s+II\b', re.IGNORECASE), 'Quyển hai'),
    (re.compile(r'\bQuyển\s+III\b', re.IGNORECASE), 'Quyển ba'),
    (re.compile(r'\bQuyển\s+IV\b', re.IGNORECASE), 'Quyển bốn'),
    (re.compile(r'\bQuyển\s+V\b', re.IGNORECASE), 'Quyển năm'),
    (re.compile(r'\bQuyển\s+VI\b', re.IGNORECASE), 'Quyển sáu'),
    (re.compile(r'\bTập\s+I\b', re.IGNORECASE), 'Tập một'),
    (re.compile(r'\bTập\s+II\b', re.IGNORECASE), 'Tập hai'),
    (re.compile(r'\bTập\s+III\b', re.IGNORECASE), 'Tập ba')
]
_COMPILED_FRACTION_MAP = [
    (re.compile(rf'(?<!\d){re.escape(frac)}(?!\d)'), word)
    for frac, word in {
        '1/2': 'một phần hai', '1/3': 'một phần ba', '1/4': 'một phần tư',
        '2/3': 'hai phần ba', '3/4': 'ba phần tư', '1/5': 'một phần năm'
    }.items()
]

# Fast regexes cho các tác vụ làm sạch tổng hợp
_RE_SEPARATOR = re.compile(r'^[-=_. ~*#]{5,}$')
_SEP_CHARS = frozenset('-=_. ~*#')
_CJK_CHARS = frozenset('，。！？：；（）【】《》「」『』〔〕──——……')
_CJK_PUNCT = {
    '，': ', ', '。': '. ', '！': '! ', '？': '? ',
    '：': ': ', '；': '; ', '（': ' (', '）': ') ',
    '【': ' "', '】': '" ', '《': ' "', '》': '" ',
    '「': ' "', '」': '" ', '『': ' "', '』': '" ',
    '〔': ' (', '〕': ') ', '──': ', ', '——': ', ', '……': '... '
}
_RE_ATTR_SEMICOLON_1 = re.compile(r'(["\'”’]);\s*')
_RE_ATTR_SEMICOLON_2 = re.compile(r'(?<=\w);\s*(?=\d|không|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)')

_AUTHOR_NOTE_INSIDE_STR = (
    r'ps|p\/s|lời\s*tác\s*giả|tác\s*giả|chú\s*thích|chú\s*:|ghi\s*chú|thông\s*báo|'
    r'lão\s*sáu|phun\s*nhẹ|đại\s*não|biến\s*gả|kho\s*chứa\s*đồ|chớ\s*vào|nhắc\s*nhở|dặn\s*dò|'
    r'cầu\s*(?:hoa|phiếu|tiểu\s*lễ|buff|đánh\s*giá|nguyệt\s*phiếu)|ủng\s*hộ\s*tác\s*giả'
)
_RE_AUTHOR_NOTE_FULL = re.compile(r'^\s*[\(\{（【\[].*?(?:' + _AUTHOR_NOTE_INSIDE_STR + r').*?[\)\}）】\]]\s*$', re.IGNORECASE)
_RE_AUTHOR_NOTE_INLINE = re.compile(r'(?i)[\(\{（【\[]\s*(?:' + _AUTHOR_NOTE_INSIDE_STR + r').*?[\)\}）】\]]')
_RE_AUTHOR_NOTE_LINE = re.compile(r'(?i)^\s*(?:ps|p\/s|lời\s*tác\s*giả|tác\s*giả\s*(?:có\s*lời|nói|nhắc|tự\s*thuật)|ghi\s*chú|chú\s*thích|thông\s*báo)\s*[:：\-].*$')
_RE_AUTHOR_NOTE_WORD = re.compile(r'(?i)\b(?:ps|p\/s)\s*[:：\-].*$')

_RE_WM_BAN_DANG_DOC = re.compile(r'(?i)^\s*@?Bạn đang đọc(?: bản lưu trong hệ thống)?.*$')
_RE_WM_NGUOI_MUA = re.compile(r'(?i)^\s*Người mua\s*[:：].*$')
_RE_WM_DOC_TRUYEN = re.compile(r'(?i)^\s*(?:Đọc\s*(?:truyện\s*)?tại|nguồn\s*[:：]?)\s*.*$')
_RE_WM_STV = re.compile(r'(?i)^.*sangtacviet(?:\.tk|\.pro|\.com|\.vip|\.org|\.net|\b).*$')
_RE_WM_SCAN_ANH = re.compile(r'(?i)^\s*(?:Tải\s*ảnh|Scan)\s*[:：].*$|^.*Tải\s*ảnh\s*[:：].*Scan\s*[:：].*$')
_RE_WM_VIP = re.compile(r'(?i)^\s*(?:.*đọc\s*sách[!！]|.*(?:Mạo\s*xưng|nạp)\s*\d+.*tặng\s*\d+.*(?:VIP|vé\s*điểm)|.*VIP\s*vé\s*điểm[!！]?).*$')
_RE_WM_TIME = re.compile(r'(?i)^\s*[\(\{（【\[]?\s*Thời\s*gian\s*hoạt\s*động\s*[:：].*$')
_RE_WM_CAU = re.compile(r'(?i)^\s*(?:Cầu nguyệt phiếu|Cầu hoa tươi|Cầu buff|Ủng hộ tác giả|Đánh giá 5 sao).*$')

_RE_CLEAN_NON_VIET = re.compile(r'[^\w\s\.,!\?"\'\-:;—–…\(\)\[\]\{\}«»“”‘’\/\\%+=<>@#$*&^~`|]')
_RE_CLEAN_STANDALONE_CHARS = re.compile(r'\b[oOwQvTpxX]\b')
_RE_ELLIPSIS_SPACED = re.compile(r'(?:\.\s*){2,}\.')
_RE_DOUBLE_DOT = re.compile(r'(?<!\.)\.\.(?!\.)')
_RE_TRAILING_DOT_AFTER_NUM = re.compile(r'(?<=\d)\.\s*$')
_RE_MULTI_PUNCT = re.compile(r'([?!])\s*(?:\1\s*)+')

_RE_SPACE_BEFORE_PUNCT = re.compile(r'\s+([.,!?:;])')
_RE_SPACE_AFTER_PUNCT = re.compile(r'(?<!\.)([,.:;?!])(?=[^\s\d"\'”’\]\).])')
_RE_ELLIPSIS_SPACE = re.compile(r'\.{3,}\s*')

_RE_QUOTES = re.compile(r'[“”«»]')
_RE_MULTI_QUOTES = re.compile(r'""+')
_RE_INSIDE_QUOTES = re.compile(r'"\s*([^"]*?)\s*"')
_RE_QUOTE_SPACE_AFTER = re.compile(r'"([^"]*)"(?=[a-zA-Z0-9\u00C0-\u1EF9])')
_RE_END_SENTENCE_CHECK = re.compile(r'[.!?:;…"\'”’\)\]\}]$')
_RE_CHAP_START_CHECK = re.compile(r'^(?:#ch:|#vol:|Chương|Hồi|Quyển|Tập|\d+)', re.IGNORECASE)

_RE_TITLE_PATTERN = re.compile(
    r'^\s*["\'“‘]?(?:'
    r'(?:Thứ|Thu)\s*[-:.]?\s*(?:\d+|[a-zA-Z\u00C0-\u1EF9]+)\s*[-:.]?\s*(?:chương|chuong)|'
    r'(?:Chương|Chapter|Hồi|Tiết|Quyển|Tập)\s*[-:.]?\s*(?:\d+|[IVXLCDM]+|mở\s*đầu|kết|cuối|vĩ\s*thanh|phiên\s*ngoại|đặc\s*biệt)\b|'
    r'第\s*\d+\s*[章回节]|'
    r'#ch:\s*\d+|'
    r'(?:Ngoại\s*truyện|Phiên\s*ngoại)(?:\s*[-:.]?\s*\d+|\b)'
    r')',
    re.IGNORECASE
)
_RE_PS_OR_WM = re.compile(
    r'(?i)(?:^\s*@?Bạn đang đọc|^\s*Người mua\s*[:：]|Đọc\s*(?:truyện\s*)?tại|sangtacviet|'
    r'Tải\s*ảnh\s*[:：]|Scan\s*[:：]|'
    r'đọc\s*sách[!！]|(?:Mạo\s*xưng|nạp)\s*\d+.*(?:VIP|vé\s*điểm)|VIP\s*vé\s*điểm|'
    r'[\(\{（【\[]?\s*Thời\s*gian\s*hoạt\s*động\s*[:：]|'
    r'Convert by|Ủng hộ tác giả|Cầu nguyệt phiếu|Cầu hoa tươi|Cầu buff|Đánh giá 5 sao|'
    r'[\(\{（【\[]?\s*(?:ps|p\/s|lời\s*tác\s*giả|tác\s*giả\s*(?:có\s*lời|nhắc|nói)|chú\s*thích\s*tác\s*giả|ghi\s*chú)\s*[:：\-]|(?:ps|p\/s)\s*[:：\-])'
)
_RE_HAS_BRACKETS = re.compile(r'[\(\{（【\[].*?[\)\}）】\]]')
_RE_NUM_SYMBOLS = re.compile(
    r'(?<!\d)\d{1,2}:\d{2}(?!\d)|\b\d{1,2}[/.-]\d{1,2}[/.-]\d{4}\b|\bngày\s+\d{1,2}[/.-]\d{1,2}\b|%|\b\d+/\d+\b|'
    r'(?<!\w)[xX*×]\s*\d+|\d+\s*[xX*×]\s*\d+|'
    r'(?<!\w)[+−\-±]\s*\d+|'
    r'(["\'”’]);\s*\d+|(?<=\w);\s*(?=\d)',
    re.IGNORECASE
)

def convert_time_date_symbols(text: str) -> str:
    # Bỏ qua nhanh nếu dòng không có số hoặc các ký tự đặc biệt liên quan (tăng tốc độ 90% dòng truyện)
    if not (any(c.isdigit() for c in text) or any(c in text for c in '%±°×/I') or 'Quyển' in text or 'Tập' in text or 'quyển' in text or 'tập' in text or 'nam' in text or 'đúng' in text):
        return text

    # Bỏ qua không biến đổi số nếu đây là dòng thông tin của thẻ ĐÁNH DẤU CHƯƠNG
    if _RE_CHAP_HEADER_SKIP.match(text):
        return text

    # 1a. Giờ phút giây (HH:MM:SS): 11:16:38 -> mười một giờ mười sáu phút ba mươi tám giây
    def repl_time_hms(m):
        h, minute, sec = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 0 <= h <= 24 and 0 <= minute < 60 and 0 <= sec < 60:
            h_str = number_to_vietnamese_words(h)
            m_str = number_to_vietnamese_words(minute)
            s_str = number_to_vietnamese_words(sec)
            return f"{h_str} giờ {m_str} phút {s_str} giây"
        return m.group(0)

    text = _RE_TIME_HMS.sub(repl_time_hms, text)

    # 1b. Giờ phút: 12:00 -> mười hai giờ, 08:30 -> tám giờ ba mươi phút
    def repl_time(m):
        h = int(m.group(1))
        minute = int(m.group(2))
        if 0 <= h <= 24 and 0 <= minute < 60:
            h_str = number_to_vietnamese_words(h)
            if minute == 0:
                return f"{h_str} giờ"
            elif minute == 30:
                return f"{h_str} giờ rưỡi"
            else:
                m_str = number_to_vietnamese_words(minute)
                return f"{h_str} giờ {m_str} phút"
        return m.group(0)

    text = _RE_TIME_HM.sub(repl_time, text)

    # 2a. Ngày tháng năm chuẩn ISO (YYYY-MM-DD hoặc YYYY/MM/DD) -> đọc đúng thứ tự ngày tháng năm
    def repl_date_iso(m):
        y, mth, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1900 <= y <= 2100 and 1 <= mth <= 12 and 1 <= d <= 31:
            return f"ngày {number_to_vietnamese_words(d)} tháng {number_to_vietnamese_words(mth)} năm {number_to_vietnamese_words(y)}"
        return m.group(0)

    text = _RE_DATE_ISO.sub(repl_date_iso, text)

    # 2b. Ngày tháng năm đầy đủ (25/10/2026) hoặc rút gọn (ngày 25/10)
    def repl_date(m):
        has_prefix = bool(m.group(1))
        prefix = m.group(1) if has_prefix else "ngày "
        d = int(m.group(2))
        mth = int(m.group(3))
        y = int(m.group(4)) if len(m.groups()) >= 4 and m.group(4) else None
        if 1 <= d <= 31 and 1 <= mth <= 12:
            d_str = number_to_vietnamese_words(d)
            m_str = number_to_vietnamese_words(mth)
            if y and 1900 <= y <= 2100:
                return f"{prefix}{d_str} tháng {m_str} năm {number_to_vietnamese_words(y)}"
            elif not y and has_prefix:
                return f"{prefix}{d_str} tháng {m_str}"
        return m.group(0)

    text = _RE_DATE_FULL.sub(repl_date, text)
    text = _RE_DATE_SHORT.sub(repl_date, text)

    # 3. Phân số / tỷ lệ / tiến độ / điểm số (Hỗ trợ toàn diện chỉ số RPG: 901/1000, 20/100, 20/8)
    text = _RE_FRAC_TEXT.sub(r'\1 hoặc \2', text)
    for frac_re, word in _COMPILED_FRACTION_MAP:
        text = frac_re.sub(word, text)

    def repl_frac(m):
        num = int(m.group(1))
        den = int(m.group(2))
        if 0 < den <= 100_000_000:
            return f"{number_to_vietnamese_words(num)} trên {number_to_vietnamese_words(den)}"
        return m.group(0)
    text = _RE_FRAC_SLASH.sub(repl_frac, text)

    # 4. Phần trăm % (kèm dấu +, -, ± nếu có)
    def repl_pct(m):
        prefix_space = m.group(1)
        sign = m.group(2)
        val_str = m.group(3)
        words = format_num_to_vietnamese(val_str)
        if sign == '+':
            return f"{prefix_space}cộng {words} phần trăm"
        elif sign in ('-', '−'):
            return f"{prefix_space}trừ {words} phần trăm"
        elif sign == '±':
            return f"{prefix_space}cộng trừ {words} phần trăm"
        return f"{prefix_space}{words} phần trăm"

    text = _RE_PERCENT.sub(repl_pct, text)

    # 5. Nhiệt độ âm: -10°C, -5 độ C, -5 độ
    text = _RE_TEMP_NEG.sub(
        lambda m: f"{m.group(1)}âm {format_num_to_vietnamese(m.group(2))} độ C",
        text
    )

    # 6. Dấu cộng trừ ± trước số: ±5 -> cộng trừ năm
    text = _RE_PLUS_MINUS.sub(
        lambda m: f"{m.group(1)}cộng trừ {format_num_to_vietnamese(m.group(2))}",
        text
    )

    # 7. Khoảng giá trị số: 5-10 con, 3~5 ngày (phải có chữ tiếng Việt sau đó, không cắt nhầm chuỗi có gạch nối phía trước)
    text = _RE_RANGE.sub(
        lambda m: f"{format_num_to_vietnamese(m.group(1))} đến {format_num_to_vietnamese(m.group(2))}",
        text
    )

    # 8. Phép nhân giữa 2 số: 10x20, 5 x 10, 2*3, 2×3
    text = _RE_MULT_BETWEEN.sub(
        lambda m: f"{format_num_to_vietnamese(m.group(1))} nhân {format_num_to_vietnamese(m.group(2))}",
        text
    )

    # 9. Dấu nhân / số lượng x, X, × trước số: "Tê!" ×2, x50, X50, x 1, X 2, ×100, x1.5
    text = _RE_MULT_BEFORE.sub(
        lambda m: f"{m.group(1)}nhân {format_num_to_vietnamese(m.group(2))}" if (m.group(1) == '' or m.group(1).endswith(' ')) else f"{m.group(1)} nhân {format_num_to_vietnamese(m.group(2))}",
        text
    )

    # 10. Dấu cộng + trước số: +1, + 1, +10, +20!
    text = _RE_PLUS_BEFORE.sub(
        lambda m: f"{m.group(1)}cộng {format_num_to_vietnamese(m.group(2))}",
        text
    )

    # 11. Dấu trừ - hoặc − trước số (trừ / âm)
    def repl_minus(m):
        prefix = m.group(1)
        space_after = m.group(2)
        num_str = m.group(3)
        if not prefix and m.start() == 0 and space_after:
            rest = text[m.end():]
            if _RE_REST_WORD.match(rest):
                return m.group(0) # Giữ nguyên thoại
        return f"{prefix}trừ {format_num_to_vietnamese(num_str)}"

    text = _RE_MINUS_BEFORE.sub(
        repl_minus,
        text
    )

    # 12. Số La Mã
    for r_pat, r_repl in _COMPILED_ROMAN_MAP:
        text = r_pat.sub(r_repl, text)

    return text


def clean_smart_brackets(line: str) -> tuple[str, str | None]:
    # Fast check: Nếu dòng không có bất kỳ ký tự ngoặc nào, bỏ qua luôn trong 1 nano-giây
    if not any(c in _BRACKET_CHARS for c in line):
        return line, None

    original = line
    stripped = line.strip()

    # 1. Trường hợp cả dòng là một cặp ngoặc đơn / vuông chú thích: ( ... ), [ ... ], { ... }
    m_full = _RE_FULL_BRACKET.fullmatch(stripped)
    if m_full:
        inside = m_full.group(1).lower()
        is_noise = any(k in inside for k in _NOISE_KEYWORDS) or any(s in inside for s in _NOISE_SIGNS)
        if is_noise or _RE_NOISE_INSIDE.fullmatch(inside):
            return "", "Ngoặc Chú thích (Xóa dòng)"
        words = inside.split()
        if len(words) <= 5 and not any(kw in inside for kw in ('tu vi', 'cảnh giới', 'tuổi', 'năm')):
            return "", "Ngoặc Chú thích (Xóa dòng)"
        # Nếu không có từ khóa nội dung truyện trong ngoặc đơn cả dòng -> xóa bỏ
        if not any(kw in inside for kw in _STORY_KEYWORDS):
            return "", "Ngoặc Chú thích (Xóa dòng)"

    # 2. Xử lý ngoặc vuông hệ thống 【...】 và sách 《...》: chuyển thành dấu ngoặc kép "" để Piper TTS đọc tự nhiên
    new_line = _RE_SYSTEM_BRACKETS_1.sub(r'"\1"', line)
    new_line = _RE_SYSTEM_BRACKETS_2.sub(r'"\1"', new_line)

    # 3. Xử lý các cặp ngoặc chú thích nằm bên trong câu văn: ( ... ), [ ... ]
    def repl_bracket(match):
        inside = match.group(1).strip()
        inside_lower = inside.lower()
        if any(k in inside_lower for k in _NOISE_KEYWORDS) or any(s in inside for s in _NOISE_SIGNS):
            return ""
        if _RE_NOISE_INSIDE.fullmatch(inside):
            return ""
        if any(kw in inside_lower for kw in _STORY_KEYWORDS):
            return f", {inside}, "
        return ""

    new_line = _RE_INNER_BRACKET.sub(repl_bracket, new_line)

    # Dọn dẹp ngoặc rỗng và mồ côi
    new_line = _RE_EMPTY_BRACKET.sub('', new_line)
    new_line = _RE_OPEN_BRACKET_END.sub('', new_line)
    new_line = _RE_CLOSE_BRACKET_START.sub('', new_line)

    new_line = _RE_COMMAS_MULTI.sub(',', new_line)
    new_line = _RE_COMMAS_SPACE.sub(',', new_line)
    new_line = _RE_MULTIPLE_SPACES.sub(' ', new_line).strip()

    if _RE_PUNCT_ONLY_LINE.fullmatch(new_line):
        return "", "Ngoặc Chú thích (Xóa dòng)"

    if new_line != original.strip():
        return new_line, "Ngoặc Chú thích"
    return original, None


# ==========================================
# CỬA SỔ XEM NGỮ CẢNH (10 DÒNG TRƯỚC/SAU)
# ==========================================
class ContextDialog(QDialog):
    def __init__(self, parent, lines, target_idx):
        super().__init__(parent)
        self.setWindowTitle("Ngữ Cảnh Câu (10 dòng trước và sau)")
        self.resize(800, 500)
        self.setStyleSheet("""
            QDialog { background-color: #1c1c1c; }
            QTextEdit { background-color: #1e1e1e; color: #ffffff; font-family: Arial; font-size: 11pt; border: 1px solid #3d3d3d; }
        """)
        
        layout = QVBoxLayout(self)
        self.text_widget = QTextEdit(self)
        self.text_widget.setReadOnly(True)
        layout.addWidget(self.text_widget)

        start_idx = max(0, target_idx - 10)
        end_idx = min(len(lines), target_idx + 11)

        cursor = self.text_widget.textCursor()
        
        fmt_context = QTextCharFormat()
        fmt_context.setForeground(QColor("gray"))
        
        fmt_highlight = QTextCharFormat()
        fmt_highlight.setFontWeight(QFont.Weight.Bold)
        fmt_highlight.setForeground(QColor("blue"))
        fmt_highlight.setBackground(QColor("#e6f2ff"))

        target_position = 0

        for i in range(start_idx, end_idx):
            line_text = lines[i].strip()
            display_text = f"[Dòng {i+1}] {line_text}\n\n"
            
            if i == target_idx:
                target_position = cursor.position()
                cursor.insertText(display_text, fmt_highlight)
            else:
                cursor.insertText(display_text, fmt_context)

        # Scroll to target
        cursor.setPosition(target_position)
        self.text_widget.setTextCursor(cursor)
        self.text_widget.ensureCursorVisible()

# ==========================================
# CỬA SỔ SỬA THỦ CÔNG / HÀNG LOẠT
# ==========================================
class CustomEditDialog(QDialog):
    def __init__(self, parent, title, label_text, initial_text=""):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setStyleSheet("""
            QDialog { background-color: #1c1c1c; color: #ffffff; }
            QLabel { color: #ffffff; font-weight: bold; }
            QTextEdit { background-color: #1e1e1e; color: #ffffff; font-family: Arial; font-size: 11pt; border: 1px solid #3d3d3d; }
            QPushButton { background-color: #3d3d3d; color: #ffffff; border: 1px solid #555555; padding: 6px 15px; border-radius: 4px; }
            QPushButton:hover { background-color: #4d4d4d; }
            QPushButton#accent { background-color: #005fb8; border: none; font-weight: bold; }
            QPushButton#accent:hover { background-color: #0078d4; }
        """)
        self.result = None

        layout = QVBoxLayout(self)
        
        lbl = QLabel(label_text)
        layout.addWidget(lbl)
        
        text_length = len(initial_text)
        if text_length < 50:
            box_width, box_height = 400, 100
        elif text_length < 200:
            box_width, box_height = 500, 150
        elif text_length < 500:
            box_width, box_height = 600, 200
        else:
            box_width, box_height = 700, 300
            
        self.resize(box_width, box_height + 100)

        self.text_widget = QTextEdit(self)
        self.text_widget.setPlainText(initial_text)
        layout.addWidget(self.text_widget)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        btn_ok = QPushButton("Xác nhận")
        btn_ok.setObjectName("accent")
        btn_ok.clicked.connect(self.on_ok)
        btn_layout.addWidget(btn_ok)
        
        btn_cancel = QPushButton("Hủy")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.text_widget.setFocus()

    def on_ok(self):
        self.result = self.text_widget.toPlainText()
        self.accept()

# ==========================================
# CỬA SỔ XEM TỔNG THỂ & CHỈNH SỬA FILE
# ==========================================
# ==========================================
# CỬA SỔ XEM TỔNG THỂ & CHỈNH SỬA FILE (DUAL SIDE-BY-SIDE EDITOR ĐA CẤP ĐỘ)
# ==========================================
class DualSideBySideEditorWidget(QWidget):
    def __init__(self, main_app, parent=None):
        super().__init__(parent)
        self.main_app = main_app
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)
        
        # State variables
        self.current_scope = 'file'  # 'file' | 'chapter' | 'all'
        self.all_chapters = []
        self.current_chapter_idx = -1
        self.current_specific_file = None
        self.file_paths_map = {}
        self.matches = []
        self.current_match_idx = -1
        self._is_syncing_scroll = False

        # --- HÀNG CÔNG CỤ 1: CHỌN PHẠM VI & ĐIỀU HƯỚNG ---
        nav_bar = QHBoxLayout()
        
        lbl_scope = QLabel("🔍 Phạm vi xem:")
        lbl_scope.setStyleSheet("font-weight: bold; color: #4FC3F7; font-size: 10pt;")
        nav_bar.addWidget(lbl_scope)
        
        self.combo_scope = QComboBox()
        self.combo_scope.addItem("📁 Xem Từng File", "file")
        self.combo_scope.addItem("📖 Xem Từng Chương", "chapter")
        self.combo_scope.addItem("📚 Xem Tất Cả Truyện", "all")
        self.combo_scope.currentIndexChanged.connect(self.on_scope_changed)
        nav_bar.addWidget(self.combo_scope)
        
        nav_bar.addSpacing(10)

        # Điều hướng File
        self.lbl_file = QLabel("File:")
        self.lbl_file.setStyleSheet("color: #FFD54F; font-weight: bold;")
        nav_bar.addWidget(self.lbl_file)

        self.btn_prev_file = QPushButton("⬅")
        self.btn_prev_file.setToolTip("File trước đó (Ctrl+PageUp)")
        self.btn_prev_file.setFixedWidth(32)
        self.btn_prev_file.clicked.connect(self.select_prev_file)
        nav_bar.addWidget(self.btn_prev_file)

        self.combo_editor_file = QComboBox()
        self.combo_editor_file.setMinimumWidth(220)
        self.combo_editor_file.currentIndexChanged.connect(self.on_combo_editor_file_changed)
        nav_bar.addWidget(self.combo_editor_file)

        self.btn_next_file = QPushButton("➡")
        self.btn_next_file.setToolTip("File tiếp theo (Ctrl+PageDown)")
        self.btn_next_file.setFixedWidth(32)
        self.btn_next_file.clicked.connect(self.select_next_file)
        nav_bar.addWidget(self.btn_next_file)

        # Điều hướng Chương
        self.lbl_chapter = QLabel("Chương:")
        self.lbl_chapter.setStyleSheet("color: #FFD54F; font-weight: bold;")
        nav_bar.addWidget(self.lbl_chapter)

        self.btn_prev_chapter = QPushButton("⬅")
        self.btn_prev_chapter.setToolTip("Chương trước đó (Alt+Left)")
        self.btn_prev_chapter.setFixedWidth(32)
        self.btn_prev_chapter.clicked.connect(self.select_prev_chapter)
        nav_bar.addWidget(self.btn_prev_chapter)

        self.combo_editor_chapter = QComboBox()
        self.combo_editor_chapter.setMinimumWidth(280)
        self.combo_editor_chapter.currentIndexChanged.connect(self.on_combo_editor_chapter_changed)
        nav_bar.addWidget(self.combo_editor_chapter)

        self.btn_next_chapter = QPushButton("➡")
        self.btn_next_chapter.setToolTip("Chương tiếp theo (Alt+Right)")
        self.btn_next_chapter.setFixedWidth(32)
        self.btn_next_chapter.clicked.connect(self.select_next_chapter)
        nav_bar.addWidget(self.btn_next_chapter)

        nav_bar.addStretch()

        # Tác vụ nhanh cho chương có đánh dấu
        self.btn_chap_keep = QPushButton("✅ Bóc Thẻ & Giữ Chữ")
        self.btn_chap_keep.setStyleSheet("QPushButton { background-color: #1B5E20; color: #ffffff; font-weight: bold; } QPushButton:hover { background-color: #2E7D32; }")
        self.btn_chap_keep.setToolTip("Gỡ bỏ toàn bộ khung banner thẻ đánh dấu, giữ lại nội dung chương")
        self.btn_chap_keep.clicked.connect(self.action_keep_current_chapter)
        nav_bar.addWidget(self.btn_chap_keep)

        self.btn_chap_delete = QPushButton("✂️ Xóa Chương Này")
        self.btn_chap_delete.setStyleSheet("QPushButton { background-color: #B71C1C; color: #ffffff; font-weight: bold; } QPushButton:hover { background-color: #D32F2F; }")
        self.btn_chap_delete.setToolTip("Xóa bỏ hoàn toàn chương này khỏi file truyện")
        self.btn_chap_delete.clicked.connect(self.action_delete_current_chapter)
        nav_bar.addWidget(self.btn_chap_delete)

        layout.addLayout(nav_bar)

        # --- HÀNG CÔNG CỤ 2: TÌM KIẾM & THAY THẾ ---
        search_bar = QHBoxLayout()
        self.lbl_view_info = QLabel("📄 Đang xem:")
        self.lbl_view_info.setStyleSheet("font-weight: bold; color: #4FC3F7; font-size: 10pt;")
        search_bar.addWidget(self.lbl_view_info)

        search_bar.addSpacing(15)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Tìm kiếm trong bản sửa...")
        self.search_input.textChanged.connect(self.on_search_changed)
        search_bar.addWidget(self.search_input)

        self.lbl_matches = QLabel("0 of 0")
        search_bar.addWidget(self.lbl_matches)

        self.btn_prev = QPushButton("↑")
        self.btn_prev.clicked.connect(self.find_prev)
        search_bar.addWidget(self.btn_prev)

        self.btn_next = QPushButton("↓")
        self.btn_next.clicked.connect(self.find_next)
        search_bar.addWidget(self.btn_next)

        self.replace_input = QLineEdit()
        self.replace_input.setPlaceholderText("Thay thế thành...")
        search_bar.addWidget(self.replace_input)

        self.btn_replace = QPushButton("Thay thế")
        self.btn_replace.clicked.connect(self.replace_current)
        search_bar.addWidget(self.btn_replace)

        self.btn_replace_all = QPushButton("Thay thế tất cả")
        self.btn_replace_all.clicked.connect(self.replace_all)
        search_bar.addWidget(self.btn_replace_all)

        layout.addLayout(search_bar)

        # --- KHUNG SO SÁNH TOÀN VĂN SONG SONG ---
        from PyQt6.QtWidgets import QPlainTextEdit
        editors_layout = QHBoxLayout()
        editors_layout.setSpacing(8)

        # Cột Trái: Bản Gốc
        left_layout = QVBoxLayout()
        lbl_left = QLabel("📌 [VĂN BẢN GỐC] (Đối chiếu - Chỉ đọc)")
        lbl_left.setStyleSheet("color: #FF8A80; font-weight: bold; font-size: 10pt;")
        left_layout.addWidget(lbl_left)

        self.left_edit = QPlainTextEdit()
        self.left_edit.setReadOnly(True)
        self.left_edit.setStyleSheet("background-color: #1a1a1a; color: #d0d0d0; font-family: Consolas, Arial; font-size: 11pt; border: 1px solid #4a2a2a;")
        left_layout.addWidget(self.left_edit)
        editors_layout.addLayout(left_layout, stretch=1)

        # Cột Phải: Bản Sửa / Xem Trước
        right_layout = QVBoxLayout()
        lbl_right = QLabel("✨ [BẢN ĐÃ LÀM SẠCH / XEM TRƯỚC (CÓ THỂ SỬA TRỰC TIẾP)]")
        lbl_right.setStyleSheet("color: #69F0AE; font-weight: bold; font-size: 10pt;")
        right_layout.addWidget(lbl_right)

        self.right_edit = QPlainTextEdit()
        self.right_edit.setStyleSheet("background-color: #1e1e1e; color: #ffffff; font-family: Consolas, Arial; font-size: 11pt; border: 1px solid #2a4a2a;")
        right_layout.addWidget(self.right_edit)
        editors_layout.addLayout(right_layout, stretch=1)

        layout.addLayout(editors_layout, stretch=1)

        # Đồng bộ cuộn 2 khung (Synchronized Scrolling)
        self.left_edit.verticalScrollBar().valueChanged.connect(self.sync_scroll_to_right)
        self.right_edit.verticalScrollBar().valueChanged.connect(self.sync_scroll_to_left)

        # --- THANH NÚT HÀNH ĐỘNG DƯỚI CÙNG ---
        bottom_bar = QHBoxLayout()

        self.lbl_warn = QLabel("💡 Khung trái: Bản gốc | Khung phải: Bản xem trước/sửa trực tiếp.")
        self.lbl_warn.setStyleSheet("color: #ffcc00; font-style: italic;")
        bottom_bar.addWidget(self.lbl_warn)

        bottom_bar.addStretch()

        self.btn_save = QPushButton("💾 Lưu Thay Đổi Vào Bộ Nhớ")
        self.btn_save.setObjectName("accent")
        self.btn_save.clicked.connect(self.on_save)
        bottom_bar.addWidget(self.btn_save)

        self.btn_close = QPushButton("📊 Đóng (Quay Lại Bảng Lưới)")
        self.btn_close.clicked.connect(self.on_close)
        bottom_bar.addWidget(self.btn_close)

        layout.addLayout(bottom_bar)

        self.update_scope_visibility()

    def sync_scroll_to_right(self, val):
        if self._is_syncing_scroll: return
        self._is_syncing_scroll = True
        self.right_edit.verticalScrollBar().setValue(val)
        self._is_syncing_scroll = False

    def sync_scroll_to_left(self, val):
        if self._is_syncing_scroll: return
        self._is_syncing_scroll = True
        self.left_edit.verticalScrollBar().setValue(val)
        self._is_syncing_scroll = False

    def keyPressEvent(self, event):
        from PyQt6.QtCore import Qt
        if self.search_input.hasFocus():
            if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
                if event.modifiers() == Qt.KeyboardModifier.ShiftModifier:
                    self.find_prev()
                else:
                    self.find_next()
                return
        super().keyPressEvent(event)

    def on_scope_changed(self, index):
        new_scope = self.combo_scope.currentData()
        self.current_scope = new_scope or 'file'
        self.update_scope_visibility()
        self.reload_current_view()

    def update_scope_visibility(self):
        is_file = (self.current_scope == 'file')
        is_chap = (self.current_scope == 'chapter')
        is_all = (self.current_scope == 'all')

        self.lbl_file.setVisible(is_file)
        self.combo_editor_file.setVisible(is_file)
        self.btn_prev_file.setVisible(is_file)
        self.btn_next_file.setVisible(is_file)

        self.lbl_chapter.setVisible(is_chap)
        self.combo_editor_chapter.setVisible(is_chap)
        self.btn_prev_chapter.setVisible(is_chap)
        self.btn_next_chapter.setVisible(is_chap)

        show_chap_actions = False
        if is_chap and 0 <= self.current_chapter_idx < len(self.all_chapters):
            ch = self.all_chapters[self.current_chapter_idx]
            if ch.get('is_marked'):
                show_chap_actions = True
        self.btn_chap_keep.setVisible(show_chap_actions)
        self.btn_chap_delete.setVisible(show_chap_actions)

    def reload_current_view(self):
        if self.current_scope == 'file':
            self.load_file_view(self.current_specific_file)
        elif self.current_scope == 'chapter':
            if not self.all_chapters:
                self.parse_all_chapters()
                self.populate_chapter_combo()
            self.load_chapter_view(self.current_chapter_idx)
        elif self.current_scope == 'all':
            self.load_all_view()

    def select_prev_file(self):
        curr = self.combo_editor_file.currentIndex()
        if curr > 0:
            self.combo_editor_file.setCurrentIndex(curr - 1)

    def select_next_file(self):
        curr = self.combo_editor_file.currentIndex()
        if curr < self.combo_editor_file.count() - 1:
            self.combo_editor_file.setCurrentIndex(curr + 1)

    def on_combo_editor_file_changed(self, index):
        selected_file = self.combo_editor_file.currentData()
        if selected_file and os.path.exists(selected_file):
            self.current_specific_file = selected_file
            if self.current_scope == 'file':
                self.load_file_view(selected_file)

    def select_prev_chapter(self):
        curr = self.combo_editor_chapter.currentIndex()
        if curr > 0:
            self.combo_editor_chapter.setCurrentIndex(curr - 1)

    def select_next_chapter(self):
        curr = self.combo_editor_chapter.currentIndex()
        if curr < self.combo_editor_chapter.count() - 1:
            self.combo_editor_chapter.setCurrentIndex(curr + 1)

    def on_combo_editor_chapter_changed(self, index):
        chap_idx = self.combo_editor_chapter.currentData()
        if chap_idx is not None and isinstance(chap_idx, int):
            self.current_chapter_idx = chap_idx
            if self.current_scope == 'chapter':
                self.load_chapter_view(chap_idx)

    def parse_all_chapters(self):
        self.all_chapters = []
        selected_files = getattr(self.main_app, 'selected_files', list(self.main_app.files_data.keys()))
        delim_pattern = re.compile(r'^[ \t]*-{25,}[ \t]*$', re.MULTILINE)

        for fpath in selected_files:
            if fpath not in self.main_app.files_data:
                try:
                    with open(fpath, 'r', encoding='utf-8', errors='ignore') as fp:
                        self.main_app.files_data[fpath] = fp.readlines()
                except Exception:
                    continue
            full_text = "".join(self.main_app.files_data[fpath])
            fname = os.path.basename(fpath)

            matches = list(delim_pattern.finditer(full_text))
            segments = []
            last_idx = 0
            for m in matches:
                seg = full_text[last_idx:m.start()].strip()
                if seg: segments.append(seg)
                last_idx = m.end()
            if last_idx < len(full_text):
                tail = full_text[last_idx:].strip()
                if tail: segments.append(tail)

            for seg_idx, seg_text in enumerate(segments):
                is_marked = False
                tag_type = ""
                if "=== [ĐÁNH DẤU CHƯƠNG:" in seg_text or "[ĐÁNH DẤU CHƯƠNG" in seg_text:
                    is_marked = True
                elif "CANH_BAO_NGAN" in seg_text or "LOI_TAI_CHUONG" in seg_text:
                    is_marked = True
                elif "⚠️ CẢNH BÁO:" in seg_text or "❌ CẢNH BÁO:" in seg_text:
                    is_marked = True
                elif "[Ảnh minh họa" in seg_text or "[NỘI DUNG CHƯƠNG CHƯA TẢI ĐƯỢC" in seg_text:
                    is_marked = True
                elif "canh_bao_ngan" in fname.lower() or "loi_tai_chuong" in fname.lower():
                    is_marked = True

                if "TRANH MINH HỌA" in seg_text or "[Ảnh minh họa" in seg_text:
                    tag_type = "🖼️ Tranh minh họa"
                elif "NHẠY CẢM" in seg_text:
                    tag_type = "🔒 Khóa nhạy cảm"
                elif "THÔNG BÁO" in seg_text or "CHƯƠNG NGẮN" in seg_text or "QUÁ NGẮN" in seg_text:
                    tag_type = "⚠️ Thông báo/Ngắn"
                elif "LỖI TẢI" in seg_text or "LOI_TAI" in seg_text or "CHƯA TẢI ĐƯỢC" in seg_text:
                    tag_type = "❌ Lỗi tải nguồn"
                elif is_marked:
                    m_tag = re.search(r'\[ĐÁNH DẤU CHƯƠNG:\s*([^\]]+)\]', seg_text)
                    tag_type = f"🚩 {m_tag.group(1).strip()}" if m_tag else "🚩 Chương đánh dấu"

                clean_text = re.sub(
                    r'^[ \t]*={20,}\s*\r?\n[\s\S]*?^[ \t]*={20,}\s*\r?\n+',
                    '', seg_text, flags=re.MULTILINE
                ).strip()
                if clean_text == seg_text:
                    clean_text = re.sub(
                        r'^[ \t]*===\s*\[ĐÁNH DẤU CHƯƠNG:[^\]]+\]\s*===[ \t]*\r?\n'
                        r'(?:^[ \t]*(?:Tiêu đề|Số chương|Lý do|Độ dài|URL|Thời gian|Gợi ý|Ghi chú)[^\n]*\r?\n)*'
                        r'(?:^[ \t]*={20,}[^\n]*\r?\n)?',
                        '', seg_text, flags=re.MULTILINE
                    ).strip()
                clean_text = re.sub(r'^[ \t]*={20,}[^\n]*\r?\n', '', clean_text).strip()

                m_part = _RE_PART_SUFFIX.search(fname)
                part_num = int(m_part.group(1)) if m_part else 1
                if not m_part:
                    m_p_meta = re.search(r'(?:Phần|Quyển):\s*(?:Phần|Quyển)?\s*(\d+)', seg_text, re.IGNORECASE)
                    if m_p_meta:
                        part_num = int(m_p_meta.group(1))

                chap_num = None
                m_sc = re.search(r'Số chương(?:\s*liên\s*tục)?:\s*(\d+)', seg_text)
                if m_sc:
                    chap_num = int(m_sc.group(1))
                else:
                    m_c = re.search(r'(?:^|\n)(?:#ch:\s*)?(?:Chương|Chapter|Thứ|Thu)\s*(\d+)', clean_text or seg_text, re.IGNORECASE)
                    if m_c:
                        chap_num = int(m_c.group(1))
                    else:
                        m_fn = re.search(r'ch(\d+)', fname, re.IGNORECASE)
                        if m_fn:
                            chap_num = int(m_fn.group(1)) + seg_idx
                        else:
                            chap_num = len(self.all_chapters) + 1

                m_ti = re.search(r'Tiêu đề:\s*([^\r\n]+)', seg_text)
                if m_ti:
                    title = m_ti.group(1).strip()
                else:
                    title = ""
                    for l in (clean_text or seg_text).splitlines():
                        cl = l.strip()
                        if cl and not cl.startswith("="):
                            title = cl
                            break
                    if not title:
                        title = f"Chương {chap_num}"

                self.all_chapters.append({
                    'filepath': fpath,
                    'filename': fname,
                    'seg_idx': seg_idx,
                    'part': part_num,
                    'chap_num': chap_num,
                    'title': title,
                    'is_marked': is_marked,
                    'tag_type': tag_type,
                    'raw_text': seg_text,
                    'clean_text': clean_text
                })

    def populate_chapter_combo(self):
        self.combo_editor_chapter.blockSignals(True)
        self.combo_editor_chapter.clear()
        for idx, ch in enumerate(self.all_chapters):
            tag_info = f" [{ch['tag_type']}]" if ch.get('is_marked') else ""
            title_short = ch['title'][:32] + ("..." if len(ch['title']) > 32 else "")
            part_prefix = f"[P{ch.get('part', 1)}] " if ch.get('part', 1) > 1 else ""
            display_str = f"📖 {part_prefix}Ch.{ch['chap_num']}{tag_info}: {title_short} ({ch['filename']})"
            self.combo_editor_chapter.addItem(display_str, idx)

        if self.all_chapters:
            if not (0 <= self.current_chapter_idx < len(self.all_chapters)):
                self.current_chapter_idx = 0
            self.combo_editor_chapter.setCurrentIndex(self.current_chapter_idx)
        self.combo_editor_chapter.blockSignals(False)

    def load_data(self, files_data, specific_file=None, initial_search=""):
        if not files_data and getattr(self.main_app, 'selected_files', []):
            for f in self.main_app.selected_files:
                if f not in files_data:
                    try:
                        with open(f, 'r', encoding='utf-8', errors='ignore') as fp:
                            files_data[f] = fp.readlines()
                    except:
                        pass

        selected_files = getattr(self.main_app, 'selected_files', list(files_data.keys()))
        if not selected_files:
            return

        self.combo_editor_file.blockSignals(True)
        self.combo_editor_file.clear()
        for f in selected_files:
            self.combo_editor_file.addItem(f"📄 {os.path.basename(f)}", f)

        target_file = specific_file
        if not target_file or not os.path.exists(target_file):
            target_file = getattr(self.main_app, 'current_filtered_file', None)
        if (not target_file or not os.path.exists(target_file)) and selected_files:
            target_file = selected_files[0]

        self.current_specific_file = target_file
        idx = self.combo_editor_file.findData(target_file)
        if idx >= 0:
            self.combo_editor_file.setCurrentIndex(idx)
        self.combo_editor_file.blockSignals(False)

        self.parse_all_chapters()
        self.populate_chapter_combo()

        self.update_scope_visibility()
        self.reload_current_view()

        if initial_search:
            self.search_input.setText(initial_search)
            self.on_search_changed()

    def load_file_view(self, target_file):
        if not target_file or target_file not in self.main_app.files_data:
            self.left_edit.setPlainText("")
            self.right_edit.setPlainText("")
            return

        fname = os.path.basename(target_file)
        self.lbl_view_info.setText(f"📁 So sánh File: {fname}")
        self.lbl_warn.setText("💡 Khung trái: Bản gốc (đỏ = đã xóa/sửa) | Khung phải: Bản xem trước (xanh = đã sửa). Có thể sửa trực tiếp rồi ấn 'Lưu Thay Đổi Vào Bộ Nhớ'!")

        if hasattr(self.main_app, '_initial_orig_files_data') and self.main_app._initial_orig_files_data and target_file in self.main_app._initial_orig_files_data:
            orig_lines = list(self.main_app._initial_orig_files_data[target_file])
        elif hasattr(self.main_app, '_backup_files_data') and self.main_app._backup_files_data and target_file in self.main_app._backup_files_data:
            orig_lines = list(self.main_app._backup_files_data[target_file])
        else:
            orig_lines = list(self.main_app.files_data.get(target_file, []))

        mod_lines = list(orig_lines)
        for iss in getattr(self.main_app, 'issues_found', []):
            if iss.get('filepath') == target_file:
                l_idx = iss.get('line_idx', -1)
                if 0 <= l_idx < len(mod_lines):
                    mod_text = iss.get('modified', '')
                    if mod_text:
                        mod_lines[l_idx] = mod_text if mod_text.endswith('\n') else (mod_text + '\n')
                    else:
                        mod_lines[l_idx] = ""

        self.left_edit.setPlainText("".join(orig_lines))
        self.right_edit.setPlainText("".join(mod_lines))
        self.update_diff_highlights()
        if self.search_input.text():
            self.on_search_changed()

    def load_all_view(self):
        selected_files = getattr(self.main_app, 'selected_files', list(self.main_app.files_data.keys()))
        if not selected_files:
            self.left_edit.setPlainText("")
            self.right_edit.setPlainText("")
            return

        self.lbl_view_info.setText(f"📚 So sánh Toàn Bộ Truyện ({len(selected_files)} file)")
        self.lbl_warn.setText("⚠️ Chế độ Toàn Bộ: Không xóa các dòng 'BẮT ĐẦU FILE...' / 'KẾT THÚC FILE...' để tool lưu chính xác vào từng file!")

        orig_all = []
        mod_all = []
        self.file_paths_map = {}

        for fpath in selected_files:
            fname = os.path.basename(fpath)
            self.file_paths_map[fname] = fpath

            if hasattr(self.main_app, '_initial_orig_files_data') and self.main_app._initial_orig_files_data and fpath in self.main_app._initial_orig_files_data:
                o_lines = list(self.main_app._initial_orig_files_data[fpath])
            elif hasattr(self.main_app, '_backup_files_data') and self.main_app._backup_files_data and fpath in self.main_app._backup_files_data:
                o_lines = list(self.main_app._backup_files_data[fpath])
            else:
                o_lines = list(self.main_app.files_data.get(fpath, []))

            m_lines = list(o_lines)
            for iss in getattr(self.main_app, 'issues_found', []):
                if iss.get('filepath') == fpath:
                    l_idx = iss.get('line_idx', -1)
                    if 0 <= l_idx < len(m_lines):
                        mod_text = iss.get('modified', '')
                        if mod_text:
                            m_lines[l_idx] = mod_text if mod_text.endswith('\n') else (mod_text + '\n')
                        else:
                            m_lines[l_idx] = ""

            header = f"==================== [BẮT ĐẦU FILE: {fname}] ====================\n"
            footer = f"\n==================== [KẾT THÚC FILE: {fname}] ====================\n\n"

            orig_all.append(header)
            orig_all.extend(o_lines)
            orig_all.append(footer)

            mod_all.append(header)
            mod_all.extend(m_lines)
            mod_all.append(footer)

        self.left_edit.setPlainText("".join(orig_all))
        self.right_edit.setPlainText("".join(mod_all))
        self.update_diff_highlights()
        if self.search_input.text():
            self.on_search_changed()

    def load_chapter_view(self, chap_idx):
        if not self.all_chapters:
            self.parse_all_chapters()
            self.populate_chapter_combo()

        if not (0 <= chap_idx < len(self.all_chapters)):
            self.left_edit.setPlainText("")
            self.right_edit.setPlainText("")
            self.lbl_view_info.setText("Không có chương nào để hiển thị.")
            return

        self.current_chapter_idx = chap_idx
        ch = self.all_chapters[chap_idx]
        tag_str = f" [{ch['tag_type']}]" if ch.get('is_marked') else ""
        self.lbl_view_info.setText(f"📖 Chương {ch['chap_num']}{tag_str}: {ch['title']} ({ch['filename']})")

        self.left_edit.setPlainText(ch['raw_text'])
        if ch.get('is_marked'):
            self.right_edit.setPlainText(ch['clean_text'])
            self.lbl_warn.setText(f"🚩 Chương này có đánh dấu {ch['tag_type']}. Khung phải là bản xem trước đã bóc thẻ banner. Bạn có thể bấm '✅ Bóc Thẻ & Giữ Chữ' hoặc '✂️ Xóa Chương Này'!")
        else:
            self.right_edit.setPlainText(ch['raw_text'])
            self.lbl_warn.setText("💡 Chế độ Từng Chương: Xem và chỉnh sửa độc lập từng chương của truyện.")

        self.update_scope_visibility()
        self.update_diff_highlights()
        if self.search_input.text():
            self.on_search_changed()

    def on_search_changed(self):
        text = self.search_input.text()
        if not text:
            self.lbl_matches.setText("0 of 0")
            self.matches = []
            self.current_match_idx = -1
            self.clear_highlights()
            return
            
        content = self.right_edit.toPlainText()
        self.matches = [m.span() for m in re.finditer(re.escape(text), content, re.IGNORECASE)]
        
        if self.matches:
            self.current_match_idx = 0
            self.update_match_label()
            self.highlight_matches()
            self.goto_match(0)
        else:
            self.current_match_idx = -1
            self.lbl_matches.setText("0 of 0")
            self.clear_highlights()

    def clear_highlights(self):
        if hasattr(self, '_diff_right_selections') and self._diff_right_selections:
            self.right_edit.setExtraSelections(self._diff_right_selections)
        else:
            self.right_edit.setExtraSelections([])

    def highlight_matches(self):
        from PyQt6.QtWidgets import QTextEdit
        from PyQt6.QtGui import QTextCursor, QTextCharFormat, QColor
        extra_selections = []
        fmt = QTextCharFormat()
        fmt.setBackground(QColor("#4a4a4a"))
        
        active_fmt = QTextCharFormat()
        active_fmt.setBackground(QColor("#005fb8"))
        
        for i, (start, end) in enumerate(self.matches):
            selection = QTextEdit.ExtraSelection()
            if i == self.current_match_idx:
                selection.format = active_fmt
            else:
                selection.format = fmt
            
            cursor = self.right_edit.textCursor()
            cursor.setPosition(start)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            selection.cursor = cursor
            extra_selections.append(selection)
            
        self.right_edit.setExtraSelections(extra_selections)

    def goto_match(self, idx):
        if not self.matches or idx < 0 or idx >= len(self.matches): return
        from PyQt6.QtGui import QTextCursor
        start, end = self.matches[idx]
        cursor = self.right_edit.textCursor()
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        self.right_edit.setTextCursor(cursor)
        self.right_edit.centerCursor()

    def find_next(self):
        if not self.matches: return
        self.current_match_idx = (self.current_match_idx + 1) % len(self.matches)
        self.update_match_label()
        self.highlight_matches()
        self.goto_match(self.current_match_idx)

    def find_prev(self):
        if not self.matches: return
        self.current_match_idx = (self.current_match_idx - 1) % len(self.matches)
        self.update_match_label()
        self.highlight_matches()
        self.goto_match(self.current_match_idx)

    def update_match_label(self):
        if self.matches:
            self.lbl_matches.setText(f"{self.current_match_idx + 1} of {len(self.matches)}")
        else:
            self.lbl_matches.setText("0 of 0")

    def update_diff_highlights(self):
        import difflib
        from PyQt6.QtWidgets import QTextEdit
        from PyQt6.QtGui import QTextCursor, QTextFormat, QColor

        left_text = self.left_edit.toPlainText()
        right_text = self.right_edit.toPlainText()

        left_lines = left_text.splitlines(keepends=True)
        right_lines = right_text.splitlines(keepends=True)

        if len(left_lines) > 25000 or len(right_lines) > 25000:
            return

        sm = difflib.SequenceMatcher(None, left_lines, right_lines)
        
        left_selections = []
        right_selections = []

        del_color = QColor("#4A1515")
        ins_color = QColor("#1B4332")

        left_doc = self.left_edit.document()
        right_doc = self.right_edit.document()

        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag in ('delete', 'replace'):
                for line_idx in range(i1, min(i2, left_doc.blockCount())):
                    block = left_doc.findBlockByLineNumber(line_idx)
                    sel = QTextEdit.ExtraSelection()
                    sel.format.setBackground(del_color)
                    sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
                    sel.cursor = QTextCursor(block)
                    left_selections.append(sel)
            if tag in ('insert', 'replace'):
                for line_idx in range(j1, min(j2, right_doc.blockCount())):
                    block = right_doc.findBlockByLineNumber(line_idx)
                    sel = QTextEdit.ExtraSelection()
                    sel.format.setBackground(ins_color)
                    sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
                    sel.cursor = QTextCursor(block)
                    right_selections.append(sel)

        self.left_edit.setExtraSelections(left_selections)
        self._diff_right_selections = right_selections
        if not getattr(self, 'matches', []):
            self.right_edit.setExtraSelections(right_selections)

    def goto_line(self, line_number):
        if self.current_scope != 'file':
            self.combo_scope.blockSignals(True)
            self.combo_scope.setCurrentIndex(0)
            self.current_scope = 'file'
            self.combo_scope.blockSignals(False)
            self.update_scope_visibility()
            self.load_file_view(self.current_specific_file)

        from PyQt6.QtGui import QTextCursor
        doc = self.right_edit.document()
        if 0 <= line_number < doc.blockCount():
            block = doc.findBlockByLineNumber(line_number)
            cursor = QTextCursor(block)
            self.right_edit.setTextCursor(cursor)
            self.right_edit.centerCursor()
            left_doc = self.left_edit.document()
            if 0 <= line_number < left_doc.blockCount():
                l_block = left_doc.findBlockByLineNumber(line_number)
                l_cursor = QTextCursor(l_block)
                self.left_edit.setTextCursor(l_cursor)
                self.left_edit.centerCursor()

    def replace_current(self):
        if not self.matches or self.current_match_idx < 0: return
        from PyQt6.QtGui import QTextCursor
        start, end = self.matches[self.current_match_idx]
        cursor = self.right_edit.textCursor()
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        
        replace_text = self.replace_input.text()
        cursor.insertText(replace_text)
        self.on_search_changed()

    def replace_all(self):
        if not self.matches: return
        replace_text = self.replace_input.text()
        search_text = self.search_input.text()
        
        content = self.right_edit.toPlainText()
        new_content = re.sub(re.escape(search_text), replace_text, content, flags=re.IGNORECASE)
        self.right_edit.setPlainText(new_content)
        self.on_search_changed()

    def action_keep_current_chapter(self):
        if not (0 <= self.current_chapter_idx < len(self.all_chapters)):
            return
        ch = self.all_chapters[self.current_chapter_idx]
        new_clean_text = self.right_edit.toPlainText().strip()
        self._replace_chapter_in_file(ch['filepath'], ch['raw_text'], new_clean_text)
        ch['raw_text'] = new_clean_text
        ch['clean_text'] = new_clean_text
        ch['is_marked'] = False
        self.populate_chapter_combo()
        self.update_scope_visibility()
        self.lbl_warn.setText(f"✅ Đã làm sạch thẻ đánh dấu và giữ lại Chương {ch['chap_num']} vào bộ nhớ!")
        QMessageBox.information(self, "Đã làm sạch thẻ", f"Đã làm sạch thẻ đánh dấu và giữ lại Chương {ch['chap_num']} ({ch['filename']})!")

    def action_delete_current_chapter(self):
        if not (0 <= self.current_chapter_idx < len(self.all_chapters)):
            return
        ch = self.all_chapters[self.current_chapter_idx]
        ret = QMessageBox.question(
            self, "Xác nhận xóa chương",
            f"Bạn có chắc muốn xóa hẳn Chương {ch['chap_num']} ({ch['title']}) ra khỏi file {ch['filename']}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if ret != QMessageBox.StandardButton.Yes:
            return
        self._remove_chapter_from_file(ch['filepath'], ch['raw_text'])
        deleted_idx = self.current_chapter_idx
        self.all_chapters.pop(deleted_idx)
        self.populate_chapter_combo()
        if self.all_chapters:
            new_idx = min(deleted_idx, len(self.all_chapters) - 1)
            self.combo_editor_chapter.setCurrentIndex(new_idx)
        else:
            self.left_edit.setPlainText("")
            self.right_edit.setPlainText("")
            self.lbl_view_info.setText("Không còn chương nào.")
        QMessageBox.information(self, "Đã xóa chương", f"Đã xóa Chương {ch['chap_num']} khỏi file {ch['filename']}!")

    def on_save(self):
        if self.current_scope == 'file':
            if not self.current_specific_file:
                return
            content = self.right_edit.toPlainText()
            lines = content.splitlines(keepends=True)
            self.main_app.files_data[self.current_specific_file] = lines
            if not hasattr(self.main_app, 'manually_edited_files'):
                self.main_app.manually_edited_files = set()
            self.main_app.manually_edited_files.add(self.current_specific_file)

            self.main_app.issues_found = [iss for iss in self.main_app.issues_found if iss.get('filepath') != self.current_specific_file]
            self.main_app.refresh_table()
            self.main_app.btn_save.setEnabled(True)
            QMessageBox.information(
                self,
                "Đã lưu vào bộ nhớ",
                f"Đã cập nhật thay đổi cho file '{os.path.basename(self.current_specific_file)}' vào bộ nhớ thành công!\n\n"
                "Vui lòng nhấn nút '💾 Xác nhận & Lưu File' ở màn hình chính để lưu đè xuống ổ cứng!"
            )
        elif self.current_scope == 'chapter':
            if not (0 <= self.current_chapter_idx < len(self.all_chapters)):
                return
            ch = self.all_chapters[self.current_chapter_idx]
            new_text = self.right_edit.toPlainText().strip()
            self._replace_chapter_in_file(ch['filepath'], ch['raw_text'], new_text)
            ch['raw_text'] = new_text
            ch['clean_text'] = new_text
            ch['is_marked'] = False
            self.populate_chapter_combo()
            self.update_scope_visibility()
            QMessageBox.information(
                self,
                "Đã lưu chương",
                f"Đã cập nhật nội dung cho Chương {ch['chap_num']} vào bộ nhớ thành công!\n\n"
                "Vui lòng nhấn nút '💾 Xác nhận & Lưu File' ở màn hình chính để lưu đè xuống ổ cứng!"
            )
        elif self.current_scope == 'all':
            content = self.right_edit.toPlainText()
            pattern = re.compile(
                r'==================== \[BẮT ĐẦU FILE: ([^\]]+)\] ====================\r?\n'
                r'([\s\S]*?)'
                r'(?:\r?\n==================== \[KẾT THÚC FILE: \1\] ====================|\Z)'
            )
            matches = list(pattern.finditer(content))
            if not matches:
                QMessageBox.warning(self, "Lỗi phân tích", "Không tìm thấy các khối ranh giới file. Vui lòng đảm bảo các dòng '[BẮT ĐẦU FILE:...]' không bị xóa!")
                return
            saved_count = 0
            if not hasattr(self.main_app, 'manually_edited_files'):
                self.main_app.manually_edited_files = set()
            for m in matches:
                fname = m.group(1).strip()
                fbody = m.group(2)
                fpath = self.file_paths_map.get(fname)
                if not fpath:
                    for p in getattr(self.main_app, 'selected_files', []):
                        if os.path.basename(p) == fname:
                            fpath = p
                            break
                if fpath:
                    lines = fbody.splitlines(keepends=True)
                    self.main_app.files_data[fpath] = lines
                    self.main_app.manually_edited_files.add(fpath)
                    saved_count += 1
            self.main_app.issues_found.clear()
            self.main_app.refresh_table()
            self.main_app.btn_save.setEnabled(True)
            QMessageBox.information(
                self,
                "Đã lưu toàn bộ",
                f"Đã cập nhật thay đổi cho {saved_count} file vào bộ nhớ thành công!\n\n"
                "Vui lòng nhấn nút '💾 Xác nhận & Lưu File' ở màn hình chính để lưu đè xuống ổ cứng!"
            )

    def on_close(self):
        if hasattr(self.main_app, 'switch_view_mode'):
            self.main_app.switch_view_mode(0)
        else:
            self.main_app.toggle_view_mode(force_mode=0)

    def _remove_chapter_from_file(self, filepath, raw_text):
        if filepath in self.main_app.files_data:
            full_text = "".join(self.main_app.files_data[filepath])
        else:
            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    full_text = f.read()
            except Exception:
                return

        delim_pattern = re.compile(r'^[ \t]*-{25,}[ \t]*$', re.MULTILINE)
        matches = list(delim_pattern.finditer(full_text))
        segments = []
        last_idx = 0
        for m in matches:
            seg = full_text[last_idx:m.start()].strip()
            if seg: segments.append(seg)
            last_idx = m.end()
        if last_idx < len(full_text):
            tail = full_text[last_idx:].strip()
            if tail: segments.append(tail)

        new_segments = [s for s in segments if s.strip() != raw_text.strip()]

        if not new_segments:
            new_file_text = ""
        else:
            new_file_text = "\n\n--------------------------------------------------\n\n".join(new_segments) + "\n\n--------------------------------------------------\n\n"

        self.main_app.files_data[filepath] = new_file_text.splitlines(keepends=True)
        if not hasattr(self.main_app, 'manually_edited_files'):
            self.main_app.manually_edited_files = set()
        self.main_app.manually_edited_files.add(filepath)
        if hasattr(self.main_app, 'btn_save'):
            self.main_app.btn_save.setEnabled(True)
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_file_text)
        except Exception as e:
            QMessageBox.warning(self, "Lỗi ghi đĩa", f"Không thể lưu file {os.path.basename(filepath)}: {e}")

    def _replace_chapter_in_file(self, filepath, old_raw_text, new_text):
        if filepath in self.main_app.files_data:
            full_text = "".join(self.main_app.files_data[filepath])
        else:
            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    full_text = f.read()
            except Exception:
                return

        delim_pattern = re.compile(r'^[ \t]*-{25,}[ \t]*$', re.MULTILINE)
        matches = list(delim_pattern.finditer(full_text))
        segments = []
        last_idx = 0
        for m in matches:
            seg = full_text[last_idx:m.start()].strip()
            if seg: segments.append(seg)
            last_idx = m.end()
        if last_idx < len(full_text):
            tail = full_text[last_idx:].strip()
            if tail: segments.append(tail)

        new_segments = []
        replaced = False
        for s in segments:
            if not replaced and s.strip() == old_raw_text.strip():
                new_segments.append(new_text.strip())
                replaced = True
            else:
                new_segments.append(s)

        if not replaced and segments:
            for idx, s in enumerate(segments):
                if old_raw_text[:50] in s:
                    new_segments[idx] = new_text.strip()
                    break

        new_file_text = "\n\n--------------------------------------------------\n\n".join(new_segments) + "\n\n--------------------------------------------------\n\n"

        self.main_app.files_data[filepath] = new_file_text.splitlines(keepends=True)
        if not hasattr(self.main_app, 'manually_edited_files'):
            self.main_app.manually_edited_files = set()
        self.main_app.manually_edited_files.add(filepath)
        if hasattr(self.main_app, 'btn_save'):
            self.main_app.btn_save.setEnabled(True)
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_file_text)
        except Exception as e:
            QMessageBox.warning(self, "Lỗi ghi đĩa", f"Không thể lưu file {os.path.basename(filepath)}: {e}")


# ==========================================
# CỬA SỔ DUYỆT & XỬ LÝ CHƯƠNG ĐÁNH DẤU (TOÀN VĂN SONG SONG DÙNG CHUNG CỬA SỔ)
# ==========================================
class MarkedChaptersInspectorWidget(QWidget):
    def __init__(self, main_app, parent=None):
        super().__init__(parent)
        self.main_app = main_app
        self.setStyleSheet("""
            QWidget { background-color: #1a1a1a; color: #ffffff; font-family: 'Segoe UI', Arial; font-size: 10pt; }
            QLabel { color: #ffffff; }
            QTableWidget { background-color: #222222; color: #ffffff; gridline-color: #383838; border: 1px solid #3d3d3d; }
            QTableWidget::item:selected { background-color: #005fb8; color: #ffffff; }
            QHeaderView::section { background-color: #2b2b2b; color: #4FC3F7; font-weight: bold; border: 1px solid #383838; padding: 4px; }
            QPushButton { background-color: #2d2d2d; color: #ffffff; border: 1px solid #484848; padding: 6px 14px; border-radius: 4px; font-weight: 500; }
            QPushButton:hover { background-color: #3d3d3d; border-color: #666666; }
            QComboBox { background-color: #2b2b2b; color: #ffffff; border: 1px solid #484848; padding: 4px 8px; border-radius: 4px; }
            QPlainTextEdit { font-family: Consolas, 'Courier New', monospace; font-size: 11pt; line-height: 1.5; }
        """)

        self.chapters_data = []
        self.filtered_chapters = []
        self.current_selected_idx = -1
        self._is_syncing_scroll = False

        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(6)

        splitter = QSplitter(Qt.Orientation.Vertical)

        # --- NỬA TRÊN: DANH SÁCH CHƯƠNG ĐÁNH DẤU ---
        top_widget = QWidget()
        top_layout = QVBoxLayout(top_widget)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(6)

        tool_bar = QHBoxLayout()
        self.lbl_summary = QLabel("📊 Đang quét các chương có đánh dấu...")
        self.lbl_summary.setStyleSheet("font-weight: bold; color: #4FC3F7; font-size: 11pt;")
        tool_bar.addWidget(self.lbl_summary)

        tool_bar.addSpacing(15)
        tool_bar.addWidget(QLabel("Lọc loại:"))
        self.combo_type_filter = QComboBox()
        self.combo_type_filter.addItems([
            "Tất cả loại đánh dấu",
            "🖼️ Tranh minh họa",
            "⚠️ Thông báo / Ngắn",
            "❌ Lỗi tải nguồn",
            "🔒 Khóa nhạy cảm"
        ])
        self.combo_type_filter.currentIndexChanged.connect(self.filter_chapters)
        tool_bar.addWidget(self.combo_type_filter)

        tool_bar.addSpacing(10)
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Tìm theo tên chương, tiêu đề...")
        self.txt_search.textChanged.connect(self.filter_chapters)
        self.txt_search.setMinimumWidth(200)
        tool_bar.addWidget(self.txt_search)

        tool_bar.addStretch()

        self.btn_rescan = QPushButton("🔄 Quét Lại")
        self.btn_rescan.clicked.connect(self.scan_chapters)
        tool_bar.addWidget(self.btn_rescan)

        top_layout.addLayout(tool_bar)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["STT", "Số Chương", "Loại Đánh Dấu", "Tiêu Đề Chương", "File Chứa", "Ký Tự"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.itemSelectionChanged.connect(self.on_table_selection_changed)
        top_layout.addWidget(self.table)

        splitter.addWidget(top_widget)

        # --- NỬA DƯỚI: KHUNG SO SÁNH TOÀN VĂN SONG SONG ---
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.setSpacing(6)

        self.lbl_current_chap = QLabel("📌 Chọn một chương ở bảng trên để xem toàn văn song song")
        self.lbl_current_chap.setStyleSheet("color: #FFD54F; font-weight: bold; font-size: 11pt;")
        bottom_layout.addWidget(self.lbl_current_chap)

        editors_layout = QHBoxLayout()
        editors_layout.setSpacing(8)

        # Cột trái: Văn bản hiện tại trong file (có thẻ đánh dấu)
        left_box = QVBoxLayout()
        lbl_left = QLabel("📌 [VĂN BẢN HIỆN TẠI TRONG FILE (CÓ THẺ ĐÁNH DẤU)]")
        lbl_left.setStyleSheet("color: #FF8A80; font-weight: bold; font-size: 10pt;")
        left_box.addWidget(lbl_left)

        self.left_edit = QPlainTextEdit()
        self.left_edit.setReadOnly(True)
        self.left_edit.setStyleSheet("background-color: #181818; color: #cfcfcf; border: 1px solid #4a2a2a; border-radius: 4px;")
        left_box.addWidget(self.left_edit)
        editors_layout.addLayout(left_box, stretch=1)

        # Cột phải: Bản xem trước làm sạch / sửa trực tiếp
        right_box = QVBoxLayout()
        lbl_right = QLabel("✨ [BẢN XEM TRƯỚC LÀM SẠCH / SỬA TRỰC TIẾP (GIỮ NỘI DUNG)]")
        lbl_right.setStyleSheet("color: #69F0AE; font-weight: bold; font-size: 10pt;")
        right_box.addWidget(lbl_right)

        self.right_edit = QPlainTextEdit()
        self.right_edit.setStyleSheet("background-color: #1e1e1e; color: #ffffff; border: 1px solid #2a4a2a; border-radius: 4px;")
        right_box.addWidget(self.right_edit)
        editors_layout.addLayout(right_box, stretch=1)

        bottom_layout.addLayout(editors_layout, stretch=1)

        # Đồng bộ cuộn giữa 2 khung
        self.left_edit.verticalScrollBar().valueChanged.connect(self.sync_scroll_to_right)
        self.right_edit.verticalScrollBar().valueChanged.connect(self.sync_scroll_to_left)

        # Thanh nút hành động cho chương đang chọn
        action_bar = QHBoxLayout()
        self.btn_delete_chap = QPushButton("✂️ Xóa Khoảng Đánh Dấu (Xóa Chương Khỏi File)")
        self.btn_delete_chap.setStyleSheet("QPushButton { background-color: #B71C1C; color: #ffffff; font-weight: bold; } QPushButton:hover { background-color: #D32F2F; }")
        self.btn_delete_chap.setToolTip("Xóa hẳn khối chương được đánh dấu này ra khỏi file trên ổ cứng và bộ nhớ")
        self.btn_delete_chap.clicked.connect(self.action_delete_current_chapter)
        action_bar.addWidget(self.btn_delete_chap)

        self.btn_keep_chap = QPushButton("✅ Giữ Khoảng Đánh Dấu (Làm Sạch Thẻ)")
        self.btn_keep_chap.setStyleSheet("QPushButton { background-color: #1B5E20; color: #ffffff; font-weight: bold; } QPushButton:hover { background-color: #2E7D32; }")
        self.btn_keep_chap.setToolTip("Xóa bỏ khung thẻ đánh dấu === [ĐÁNH DẤU CHƯƠNG...], giữ lại toàn bộ chữ/nội dung chương vào file")
        self.btn_keep_chap.clicked.connect(self.action_keep_current_chapter)
        action_bar.addWidget(self.btn_keep_chap)

        self.btn_save_manual = QPushButton("💾 Lưu Sửa Thủ Công (Khung Phải)")
        self.btn_save_manual.setStyleSheet("QPushButton { background-color: #0D47A1; color: #ffffff; font-weight: bold; } QPushButton:hover { background-color: #1565C0; }")
        self.btn_save_manual.setToolTip("Lưu lại bất kỳ thay đổi nào bạn vừa chỉnh sửa ở Khung Phải vào file")
        self.btn_save_manual.clicked.connect(self.action_save_manual_current_chapter)
        action_bar.addWidget(self.btn_save_manual)

        action_bar.addSpacing(20)
        self.btn_prev_chap = QPushButton("⬅ Chương Trước")
        self.btn_prev_chap.clicked.connect(self.select_prev_chapter)
        action_bar.addWidget(self.btn_prev_chap)

        self.btn_next_chap = QPushButton("Chương Tiếp ➡")
        self.btn_next_chap.clicked.connect(self.select_next_chapter)
        action_bar.addWidget(self.btn_next_chap)

        action_bar.addStretch()
        bottom_layout.addLayout(action_bar)

        splitter.addWidget(bottom_widget)
        splitter.setSizes([260, 480])
        main_layout.addWidget(splitter, stretch=1)

        # --- KHUNG CUỐI CÙNG ---
        footer = QHBoxLayout()
        self.btn_batch_delete = QPushButton("🗑️ Xóa Tất Cả Chương Đã Chọn Trên Bảng")
        self.btn_batch_delete.setStyleSheet("QPushButton { color: #FF8A80; font-weight: bold; } QPushButton:hover { color: #FF5252; }")
        self.btn_batch_delete.clicked.connect(self.action_batch_delete)
        footer.addWidget(self.btn_batch_delete)

        self.btn_batch_keep = QPushButton("✨ Giữ & Làm Sạch Tất Cả Chương Đang Chọn")
        self.btn_batch_keep.setStyleSheet("QPushButton { color: #69F0AE; font-weight: bold; } QPushButton:hover { color: #00E676; }")
        self.btn_batch_keep.clicked.connect(self.action_batch_keep)
        footer.addWidget(self.btn_batch_keep)

        footer.addStretch()
        self.lbl_status = QLabel("Sẵn sàng.")
        self.lbl_status.setStyleSheet("color: #888888; font-style: italic;")
        footer.addWidget(self.lbl_status)

        self.btn_close = QPushButton("📊 Đóng (Quay Lại Bảng Lưới)")
        self.btn_close.clicked.connect(self.on_close_clicked)
        footer.addWidget(self.btn_close)

        main_layout.addLayout(footer)

    def on_close_clicked(self):
        if hasattr(self.main_app, 'switch_view_mode'):
            self.main_app.switch_view_mode(0)

    def scan_chapters(self):
        self.chapters_data.clear()
        files = getattr(self.main_app, 'selected_files', [])
        if not files and hasattr(self.main_app, 'files_data'):
            files = list(self.main_app.files_data.keys())

        if not files:
            self.lbl_summary.setText("❌ Không có file nào được nạp.")
            self.refresh_table_view()
            return

        self.btn_rescan.setEnabled(False)
        self.lbl_summary.setText("⏳ Đang quét các chương có đánh dấu...")

        def task(progress_emit, status_emit):
            delim_pattern = re.compile(r'^[ \t]*-{25,}[ \t]*$', re.MULTILINE)
            re_banner_1 = re.compile(r'^[ \t]*={20,}\s*\r?\n[\s\S]*?^[ \t]*={20,}\s*\r?\n+', re.MULTILINE)
            re_banner_2 = re.compile(
                r'^[ \t]*===\s*\[ĐÁNH DẤU CHƯƠNG:[^\]]+\]\s*===[ \t]*\r?\n'
                r'(?:^[ \t]*(?:Tiêu đề|Số chương|Lý do|Độ dài|URL|Thời gian|Gợi ý|Ghi chú)[^\n]*\r?\n)*'
                r'(?:^[ \t]*={20,}[^\n]*\r?\n)?',
                re.MULTILINE
            )
            re_banner_3 = re.compile(r'^[ \t]*={20,}[^\n]*\r?\n')
            re_p_meta = re.compile(r'(?:Phần|Quyển):\s*(?:Phần|Quyển)?\s*(\d+)', re.IGNORECASE)
            re_sc = re.compile(r'Số chương(?:\s*liên\s*tục)?:\s*(\d+)')
            re_c = re.compile(r'(?:^|\n)(?:#ch:\s*)?(?:Chương|Chapter|Thứ|Thu)\s*(\d+)', re.IGNORECASE)
            re_fn = re.compile(r'ch(\d+)', re.IGNORECASE)
            re_ti = re.compile(r'Tiêu đề:\s*([^\r\n]+)')

            chapters_found = []
            total = len(files)

            for f_idx, filepath in enumerate(files):
                if filepath in self.main_app.files_data:
                    full_text = "".join(self.main_app.files_data[filepath])
                else:
                    try:
                        with open(filepath, 'r', encoding='utf-8', errors='ignore') as fp:
                            full_text = fp.read()
                            self.main_app.files_data[filepath] = full_text.splitlines(keepends=True)
                    except Exception:
                        continue

                filename = os.path.basename(filepath)
                matches = list(delim_pattern.finditer(full_text))
                segments = []
                last_idx = 0
                for m in matches:
                    seg_text = full_text[last_idx:m.start()].strip()
                    if seg_text:
                        segments.append(seg_text)
                    last_idx = m.end()
                if last_idx < len(full_text):
                    tail = full_text[last_idx:].strip()
                    if tail:
                        segments.append(tail)

                for seg_idx, seg_text in enumerate(segments):
                    is_marked = False
                    tag_type = ""

                    if "=== [ĐÁNH DẤU CHƯƠNG:" in seg_text or "[ĐÁNH DẤU CHƯƠNG" in seg_text:
                        is_marked = True
                    elif "CANH_BAO_NGAN" in seg_text or "LOI_TAI_CHUONG" in seg_text:
                        is_marked = True
                    elif "⚠️ CẢNH BÁO:" in seg_text or "❌ CẢNH BÁO:" in seg_text:
                        is_marked = True
                    elif "[Ảnh minh họa" in seg_text:
                        is_marked = True
                    elif "[NỘI DUNG CHƯƠNG CHƯA TẢI ĐƯỢC" in seg_text:
                        is_marked = True
                    elif "canh_bao_ngan" in filename.lower() or "loi_tai_chuong" in filename.lower():
                        is_marked = True

                    if not is_marked:
                        continue

                    if "TRANH MINH HỌA" in seg_text or "[Ảnh minh họa" in seg_text:
                        tag_type = "🖼️ Tranh minh họa"
                    elif "NHẠY CẢM" in seg_text:
                        tag_type = "🔒 Khóa nhạy cảm"
                    elif "THÔNG BÁO" in seg_text or "CHƯƠNG NGẮN" in seg_text or "QUÁ NGẮN" in seg_text or "canh_bao_ngan" in filename.lower():
                        tag_type = "⚠️ Thông báo / Ngắn"
                    elif "LỖI TẢI" in seg_text or "LOI_TAI" in seg_text or "CHƯA TẢI ĐƯỢC" in seg_text or "loi_tai_chuong" in filename.lower():
                        tag_type = "❌ Lỗi tải nguồn"
                    else:
                        m_tag = re.search(r'\[ĐÁNH DẤU CHƯƠNG:\s*([^\]]+)\]', seg_text)
                        tag_type = f"🚩 {m_tag.group(1).strip()}" if m_tag else "🚩 Chương đánh dấu"

                    clean_text = re_banner_1.sub('', seg_text).strip()
                    if clean_text == seg_text:
                        clean_text = re_banner_2.sub('', seg_text).strip()
                    clean_text = re_banner_3.sub('', clean_text).strip()

                    m_part = _RE_PART_SUFFIX.search(filename)
                    part_num = int(m_part.group(1)) if m_part else 1
                    if not m_part:
                        m_p = re_p_meta.search(seg_text)
                        if m_p:
                            part_num = int(m_p.group(1))

                    chap_num = None
                    m_sc_val = re_sc.search(seg_text)
                    if m_sc_val:
                        chap_num = int(m_sc_val.group(1))
                    else:
                        m_c_val = re_c.search(clean_text or seg_text)
                        if m_c_val:
                            chap_num = int(m_c_val.group(1))
                        else:
                            m_fn_val = re_fn.search(filename)
                            if m_fn_val:
                                chap_num = int(m_fn_val.group(1)) + seg_idx
                            else:
                                chap_num = seg_idx + 1

                    m_ti_val = re_ti.search(seg_text)
                    if m_ti_val:
                        title_display = m_ti_val.group(1).strip()
                    else:
                        title_display = ""
                        for l in (clean_text or seg_text).splitlines():
                            cl = l.strip()
                            if cl and not cl.startswith("="):
                                title_display = cl
                                break
                        if not title_display:
                            title_display = f"Chương {chap_num}"

                    part_prefix = f"[P{part_num}] " if part_num > 1 else ""
                    chapters_found.append({
                        'filepath': filepath,
                        'filename': filename,
                        'seg_idx': seg_idx,
                        'part': part_num,
                        'chap_num': chap_num,
                        'chap_num_display': f"{part_prefix}Chương {chap_num}",
                        'title': title_display,
                        'tag_type': tag_type,
                        'raw_text': seg_text,
                        'clean_text': clean_text,
                        'char_count': len(clean_text)
                    })

                if f_idx % 25 == 0:
                    import time
                    time.sleep(0.0005)
                    progress_emit(int((f_idx + 1) / max(1, total) * 100))

            return chapters_found

        self._worker_marked = WorkerThread(task)
        self._worker_marked.finished.connect(self._on_scan_chapters_done)
        self._worker_marked.start()

    def _on_scan_chapters_done(self, chapters):
        self.btn_rescan.setEnabled(True)
        if chapters is not None:
            self.chapters_data = chapters
            self.filter_chapters()
        else:
            self.lbl_summary.setText("❌ Lỗi trong quá trình quét chương đánh dấu.")

    def filter_chapters(self):
        selected_type = self.combo_type_filter.currentText()
        query = self.txt_search.text().strip().lower()

        self.filtered_chapters = []
        for ch in self.chapters_data:
            if selected_type != "Tất cả loại đánh dấu" and ch['tag_type'] != selected_type:
                continue
            if query:
                combined = f"{ch['chap_num_display']} {ch['title']} {ch['filename']}".lower()
                if query not in combined:
                    continue
            self.filtered_chapters.append(ch)

        self.lbl_summary.setText(f"📊 Tìm thấy {len(self.filtered_chapters)} / {len(self.chapters_data)} chương được đánh dấu")
        self.refresh_table_view()

    def refresh_table_view(self):
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.filtered_chapters))
        for row, ch in enumerate(self.filtered_chapters):
            self.table.setItem(row, 0, QTableWidgetItem(str(row + 1)))
            self.table.setItem(row, 1, QTableWidgetItem(ch['chap_num_display']))
            self.table.setItem(row, 2, QTableWidgetItem(ch['tag_type']))
            self.table.setItem(row, 3, QTableWidgetItem(ch['title']))
            self.table.setItem(row, 4, QTableWidgetItem(ch['filename']))
            self.table.setItem(row, 5, QTableWidgetItem(str(ch['char_count'])))
            for col in range(6):
                it = self.table.item(row, col)
                if it:
                    it.setTextAlignment(Qt.AlignmentFlag.AlignCenter if col in [0, 1, 2, 4, 5] else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.table.blockSignals(False)

        if self.filtered_chapters:
            target_row = max(0, min(self.current_selected_idx, len(self.filtered_chapters) - 1))
            self.table.selectRow(target_row)
            self.load_chapter_into_editors(target_row)
        else:
            self.left_edit.setPlainText("")
            self.right_edit.setPlainText("")
            self.lbl_current_chap.setText("✨ Tuyệt vời! Không còn chương nào bị đánh dấu trong danh sách.")

    def load_chapter_into_editors(self, row):
        if not (0 <= row < len(self.filtered_chapters)):
            return
        self.current_selected_idx = row
        ch = self.filtered_chapters[row]

        self.lbl_current_chap.setText(f"📌 Đang xem: {ch['chap_num_display']} ({ch['tag_type']}) - File: {ch['filename']} - Tiêu đề: {ch['title']}")
        self.left_edit.setPlainText(ch['raw_text'])
        self.right_edit.setPlainText(ch['clean_text'])

    def sync_scroll_to_right(self, val):
        if self._is_syncing_scroll: return
        self._is_syncing_scroll = True
        self.right_edit.verticalScrollBar().setValue(val)
        self._is_syncing_scroll = False

    def sync_scroll_to_left(self, val):
        if self._is_syncing_scroll: return
        self._is_syncing_scroll = True
        self.left_edit.verticalScrollBar().setValue(val)
        self._is_syncing_scroll = False

    def on_table_selection_changed(self):
        sel_rows = self.table.selectionModel().selectedRows()
        if sel_rows:
            self.load_chapter_into_editors(sel_rows[0].row())

    def select_prev_chapter(self):
        if self.current_selected_idx > 0:
            self.table.selectRow(self.current_selected_idx - 1)

    def select_next_chapter(self):
        if self.current_selected_idx < len(self.filtered_chapters) - 1:
            self.table.selectRow(self.current_selected_idx + 1)

    def action_delete_current_chapter(self):
        if not (0 <= self.current_selected_idx < len(self.filtered_chapters)):
            return
        ch = self.filtered_chapters[self.current_selected_idx]
        chap_num_str = ch['chap_num_display']
        fname = ch['filename']
        filepath = ch['filepath']

        self._remove_chapter_from_file(filepath, ch['raw_text'])
        if ch in self.chapters_data:
            self.chapters_data.remove(ch)
        self.lbl_status.setText(f"✅ Đã xóa {chap_num_str} khỏi file {fname} thành công!")
        self.filter_chapters()

    def action_keep_current_chapter(self):
        if not (0 <= self.current_selected_idx < len(self.filtered_chapters)):
            return
        ch = self.filtered_chapters[self.current_selected_idx]
        chap_num_str = ch['chap_num_display']
        fname = ch['filename']
        filepath = ch['filepath']
        new_clean_text = self.right_edit.toPlainText().strip()

        self._replace_chapter_in_file(filepath, ch['raw_text'], new_clean_text)
        if ch in self.chapters_data:
            self.chapters_data.remove(ch)
        self.lbl_status.setText(f"✅ Đã làm sạch thẻ đánh dấu và giữ lại {chap_num_str} trong {fname}!")
        self.filter_chapters()

    def action_save_manual_current_chapter(self):
        if not (0 <= self.current_selected_idx < len(self.filtered_chapters)):
            return
        ch = self.filtered_chapters[self.current_selected_idx]
        filepath = ch['filepath']
        new_text = self.right_edit.toPlainText().strip()
        self._replace_chapter_in_file(filepath, ch['raw_text'], new_text)
        ch['clean_text'] = new_text
        ch['raw_text'] = new_text
        self.lbl_status.setText(f"💾 Đã lưu thay đổi chỉnh sửa thủ công vào {ch['filename']}!")
        QMessageBox.information(self, "Đã Lưu", f"Đã lưu nội dung chỉnh sửa của {ch['chap_num_display']} vào file!")

    def action_batch_delete(self):
        selected_rows = [index.row() for index in self.table.selectionModel().selectedRows()]
        if not selected_rows:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn ít nhất một chương trên bảng để xóa!")
            return

        ret = QMessageBox.question(
            self,
            "Xác nhận xóa hàng loạt",
            f"Bạn có chắc chắn muốn xóa {len(selected_rows)} chương đã chọn ra khỏi file truyện?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if ret != QMessageBox.StandardButton.Yes:
            return

        targets = [self.filtered_chapters[r] for r in sorted(selected_rows, reverse=True)]
        for ch in targets:
            self._remove_chapter_from_file(ch['filepath'], ch['raw_text'])
            if ch in self.chapters_data:
                self.chapters_data.remove(ch)

        self.lbl_status.setText(f"✅ Đã xóa {len(targets)} chương thành công!")
        self.filter_chapters()

    def action_batch_keep(self):
        selected_rows = [index.row() for index in self.table.selectionModel().selectedRows()]
        if not selected_rows:
            targets = list(self.filtered_chapters)
        else:
            targets = [self.filtered_chapters[r] for r in selected_rows]

        if not targets:
            return

        ret = QMessageBox.question(
            self,
            "Xác nhận làm sạch thẻ hàng loạt",
            f"Bạn có chắc muốn giữ lại nội dung và gỡ bỏ toàn bộ thẻ đánh dấu của {len(targets)} chương?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if ret != QMessageBox.StandardButton.Yes:
            return

        for ch in targets:
            self._replace_chapter_in_file(ch['filepath'], ch['raw_text'], ch['clean_text'])
            if ch in self.chapters_data:
                self.chapters_data.remove(ch)

        self.lbl_status.setText(f"✅ Đã làm sạch thẻ đánh dấu cho {len(targets)} chương!")
        self.filter_chapters()

    def _remove_chapter_from_file(self, filepath, raw_text):
        if filepath in self.main_app.files_data:
            full_text = "".join(self.main_app.files_data[filepath])
        else:
            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    full_text = f.read()
            except Exception:
                return

        delim_pattern = re.compile(r'^[ \t]*-{25,}[ \t]*$', re.MULTILINE)
        matches = list(delim_pattern.finditer(full_text))
        segments = []
        last_idx = 0
        for m in matches:
            seg = full_text[last_idx:m.start()].strip()
            if seg: segments.append(seg)
            last_idx = m.end()
        if last_idx < len(full_text):
            tail = full_text[last_idx:].strip()
            if tail: segments.append(tail)

        new_segments = [s for s in segments if s.strip() != raw_text.strip()]

        if not new_segments:
            new_file_text = ""
        else:
            new_file_text = "\n\n--------------------------------------------------\n\n".join(new_segments) + "\n\n--------------------------------------------------\n\n"

        self.main_app.files_data[filepath] = new_file_text.splitlines(keepends=True)
        if not hasattr(self.main_app, 'manually_edited_files'):
            self.main_app.manually_edited_files = set()
        self.main_app.manually_edited_files.add(filepath)
        if hasattr(self.main_app, 'btn_save'):
            self.main_app.btn_save.setEnabled(True)
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_file_text)
        except Exception as e:
            QMessageBox.warning(self, "Lỗi ghi đĩa", f"Không thể lưu file {os.path.basename(filepath)}: {e}")

    def _replace_chapter_in_file(self, filepath, old_raw_text, new_text):
        if filepath in self.main_app.files_data:
            full_text = "".join(self.main_app.files_data[filepath])
        else:
            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    full_text = f.read()
            except Exception:
                return

        delim_pattern = re.compile(r'^[ \t]*-{25,}[ \t]*$', re.MULTILINE)
        matches = list(delim_pattern.finditer(full_text))
        segments = []
        last_idx = 0
        for m in matches:
            seg = full_text[last_idx:m.start()].strip()
            if seg: segments.append(seg)
            last_idx = m.end()
        if last_idx < len(full_text):
            tail = full_text[last_idx:].strip()
            if tail: segments.append(tail)

        new_segments = []
        replaced = False
        for s in segments:
            if not replaced and s.strip() == old_raw_text.strip():
                new_segments.append(new_text.strip())
                replaced = True
            else:
                new_segments.append(s)

        if not replaced and segments:
            for idx, s in enumerate(segments):
                if old_raw_text[:50] in s:
                    new_segments[idx] = new_text.strip()
                    break

        new_file_text = "\n\n--------------------------------------------------\n\n".join(new_segments) + "\n\n--------------------------------------------------\n\n"

        self.main_app.files_data[filepath] = new_file_text.splitlines(keepends=True)
        if not hasattr(self.main_app, 'manually_edited_files'):
            self.main_app.manually_edited_files = set()
        self.main_app.manually_edited_files.add(filepath)
        if hasattr(self.main_app, 'btn_save'):
            self.main_app.btn_save.setEnabled(True)
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(new_file_text)
        except Exception as e:
            QMessageBox.warning(self, "Lỗi ghi đĩa", f"Không thể lưu file {os.path.basename(filepath)}: {e}")

# Backward compatibility alias
MarkedChaptersInspectorDialog = MarkedChaptersInspectorWidget


# ==========================================
class RenameDialog(QDialog):
    def __init__(self, parent=None, initial_folder=""):
        super().__init__(parent)
        self.setWindowTitle("Tool Đổi Tên Chương Hàng Loạt")
        self.resize(750, 550)
        self.setStyleSheet('''
            QDialog { background-color: #1c1c1c; }
            QWidget { background-color: #1c1c1c; color: #ffffff; font-family: Arial; font-size: 10pt; }
            QLabel { color: #ffffff; }
            QLineEdit { background-color: #2d2d2d; color: #ffffff; border: 1px solid #3d3d3d; padding: 5px; }
            QPushButton { background-color: #3d3d3d; color: #ffffff; border: 1px solid #555555; padding: 6px 12px; border-radius: 4px; }
            QPushButton:hover { background-color: #4d4d4d; }
            QPushButton#accent { background-color: #005fb8; border: none; font-weight: bold; }
            QPushButton#accent:hover { background-color: #0078d4; }
            QTableWidget { background-color: #1e1e1e; color: #ffffff; border: 1px solid #3d3d3d; gridline-color: #333333; }
            QHeaderView::section { background-color: #2d2d2d; color: #ffffff; padding: 4px; border: 1px solid #3d3d3d; }
            QCheckBox { spacing: 5px; }
            QCheckBox::indicator { width: 15px; height: 15px; }
        ''')
        
        self.folder_path = initial_folder
        self.file_list = []
        
        self.setup_ui()
        if self.folder_path:
            self.folder_entry.setText(self.folder_path)
            self.preview_changes()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Chọn thư mục
        folder_layout = QHBoxLayout()
        folder_layout.addWidget(QLabel("Thư mục chứa File:"))
        self.folder_entry = QLineEdit()
        self.folder_entry.setReadOnly(True)
        folder_layout.addWidget(self.folder_entry)
        btn_browse = QPushButton("Chọn Thư Mục")
        btn_browse.clicked.connect(self.choose_folder)
        folder_layout.addWidget(btn_browse)
        layout.addLayout(folder_layout)
        
        # Nhập số bắt đầu
        start_layout = QHBoxLayout()
        start_layout.addWidget(QLabel("Đổi tên, bắt đầu lại từ chương số:"))
        self.start_input = QLineEdit("1")
        self.start_input.setMaximumWidth(100)
        self.start_input.textChanged.connect(self.preview_changes)
        start_layout.addWidget(self.start_input)
        
        self.chk_modify_content = QCheckBox("Sửa luôn số Chương bên trong nội dung file (Thử nghiệm)")
        start_layout.addWidget(self.chk_modify_content)
        
        start_layout.addStretch()
        layout.addLayout(start_layout)
        
        # Bảng preview
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Tên File Cũ", "Tên File Mới (Dự kiến)"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)
        
        # Nút thực hiện
        self.btn_execute = QPushButton("THỰC HIỆN ĐỔI TÊN")
        self.btn_execute.setObjectName("accent")
        self.btn_execute.clicked.connect(self.execute_rename)
        layout.addWidget(self.btn_execute)

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục truyện cần đổi tên", self.folder_path)
        if folder:
            self.folder_path = folder
            self.folder_entry.setText(folder)
            self.preview_changes()

    def preview_changes(self):
        if not self.folder_path:
            return
            
        start_str = self.start_input.text().strip()
        if not start_str.isdigit():
            return
            
        new_start = int(start_str)
        
        files = []
        try:
            for f in os.listdir(self.folder_path):
                if f.endswith(".txt"):
                    m = re.search(r'\d+', f)
                    if m:
                        first_num = int(m.group(0))
                        files.append((first_num, f))
        except Exception:
            return
                    
        self.file_list = []
        self.table.setRowCount(0)
        
        if not files:
            return
            
        files.sort(key=lambda x: x[0])
        
        offset = new_start - files[0][0]
        
        for first_num, f in files:
            def repl(match):
                val = int(match.group(0))
                return str(max(0, val + offset))
                
            new_name = re.sub(r'\d+', repl, f)
            
            self.file_list.append((f, new_name, offset))
            
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(f))
            self.table.setItem(row, 1, QTableWidgetItem(new_name))

    def execute_rename(self):
        if not self.file_list:
            QMessageBox.warning(self, "Trống", "Không có file nào để đổi tên!")
            return
            
        modify_content = self.chk_modify_content.isChecked()
        msg = f"Bạn có chắc chắn muốn đổi tên {len(self.file_list)} file không?"
        if modify_content:
            msg += "\n\nCẢNH BÁO: Tool sẽ thay đổi cả số Chương bên trong nội dung file!"
            
        reply = QMessageBox.question(self, "Xác nhận", msg, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
            
        temp_files = []
        
        try:
            for old_name, new_name, offset in self.file_list:
                old_path = os.path.join(self.folder_path, old_name)
                temp_name = f"temp_{uuid.uuid4().hex}.txt"
                temp_path = os.path.join(self.folder_path, temp_name)
                
                if modify_content:
                    try:
                        with open(old_path, 'r', encoding='utf-8', errors='ignore') as file:
                            content = file.read()
                            
                        def repl_content(match):
                            prefix = match.group(1)
                            val = int(match.group(2))
                            return f"{prefix}{max(0, val + offset)}"
                            
                        new_content = re.sub(r'(#ch:\s*Chương\s*|Chương\s*)(\d+)', repl_content, content, flags=re.IGNORECASE)
                        
                        with open(temp_path, 'w', encoding='utf-8') as file:
                            file.write(new_content)
                            
                        os.remove(old_path)
                    except Exception as e:
                        print(f"Lỗi sửa file {old_name}: {e}")
                        os.rename(old_path, temp_path)
                else:
                    os.rename(old_path, temp_path)
                    
                temp_files.append((temp_path, os.path.join(self.folder_path, new_name)))
                
            for temp_path, new_path in temp_files:
                if os.path.exists(new_path):
                    os.remove(new_path)
                os.rename(temp_path, new_path)
                
            QMessageBox.information(self, "Thành công", f"Đã thực hiện xong cho {len(temp_files)} file!")
            self.preview_changes()
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Có lỗi xảy ra trong quá trình xử lý: {e}")


# ==========================================
# WORKER THREADS
# ==========================================
class WorkerThread(QThread):
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    finished = pyqtSignal(object)
    
    def __init__(self, target_func):
        super().__init__()
        self.target_func = target_func
        self._is_running = True

    def run(self):
        try:
            result = self.target_func(self.progress.emit, self.status.emit)
            if self._is_running:
                self.finished.emit(result)
        except Exception as e:
            print(f"WorkerThread Error: {e}")
            if self._is_running:
                self.finished.emit(None)

    def stop(self):
        self._is_running = False

# ==========================================
# RICH TEXT DELEGATE CHO QTABLEWIDGET
# ==========================================
class RichTextDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.doc = QTextDocument()

    def paint(self, painter, option, index):
        data = index.data()
        if not data:
            return

        # Fast path: Nếu cell là văn bản thuần không chứa thẻ HTML, vẽ mặc định siêu nhanh
        if '<' not in data:
            super().paint(painter, option, index)
            return
            
        painter.save()
        from PyQt6.QtWidgets import QStyle
        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
            self.doc.setDefaultStyleSheet("body { color: white; margin: 2px; white-space: nowrap; }")
        else:
            self.doc.setDefaultStyleSheet("body { color: #E0E0E0; margin: 2px; white-space: nowrap; }")
            
        self.doc.setDefaultFont(option.font)
        self.doc.setHtml(data)
        
        painter.translate(option.rect.topLeft())
        clip = option.rect.translated(-option.rect.topLeft())
        painter.setClipRect(clip)
        
        y_offset = (clip.height() - self.doc.size().height()) / 2
        painter.translate(0, max(0, y_offset))
        
        self.doc.drawContents(painter)
        painter.restore()

    def sizeHint(self, option, index):
        from PyQt6.QtCore import QSize
        return QSize(50, 26)

# ==========================================
# AUTOCOMPLETE CHO TÌM KIẾM TRUYỆN
# ==========================================
class StoryCompleter(QCompleter):
    """QCompleter tối ưu cho tìm kiếm thư mục truyện:
    - Tự động lọc bỏ các ký tự cấm đặt tên trên Windows: \\ / : * ? " < > |
    - Xóa khoảng trống đầu đuôi câu (strip) khi tìm kiếm để không bị trượt kết quả
    - Chuẩn hóa khoảng trắng liên tiếp
    """
    def splitPath(self, path):
        clean = re.sub(r'[\\/:*?"<>|\r\n\t]', '', path).strip()
        clean = re.sub(r'\s+', ' ', clean)
        return [clean] if clean else []

# ==========================================
# ỨNG DỤNG CHÍNH
# ==========================================
class TextCleanerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        # Luôn đảm bảo không tự động tắt tool khi đóng Popup Completer, Combobox hay Dialog
        app_inst = QApplication.instance()
        if app_inst:
            app_inst.setQuitOnLastWindowClosed(False)

        self.setWindowTitle("Sửa Lỗi - Tác giả: Lâm Chủ Bảo Toàn")
        self.resize(1300, 750)
        self.setStyleSheet("""
            QMainWindow { background-color: #1c1c1c; }
            QWidget { background-color: #1c1c1c; color: #ffffff; }
            QLabel { color: #ffffff; }
            QLineEdit { background-color: #2d2d2d; color: #ffffff; border: 1px solid #3d3d3d; padding: 4px 6px; border-radius: 4px; }
            QLineEdit:focus { border: 1px solid #0078d4; }
            QComboBox { background-color: #2d2d2d; color: #ffffff; border: 1px solid #3d3d3d; padding: 3px 6px; border-radius: 4px; }
            QComboBox:focus { border: 1px solid #0078d4; }
            QComboBox QAbstractItemView { background-color: #2d2d2d; color: #ffffff; selection-background-color: #005fb8; }
            QPushButton { background-color: #383838; color: #ffffff; border: 1px solid #505050; padding: 4px 8px; border-radius: 4px; font-weight: 500; font-size: 9.5pt; }
            QPushButton:hover { background-color: #4a4a4a; border-color: #666666; }
            QPushButton:disabled { background-color: #262626; color: #707070; border: 1px solid #333333; }
            QPushButton#accent { background-color: #005fb8; border: none; font-weight: bold; color: #ffffff; }
            QPushButton#accent:hover { background-color: #0078d4; }
            QPushButton#accent:disabled { background-color: #003366; color: #888888; }
            QTableWidget { background-color: #1e1e1e; color: #ffffff; alternate-background-color: #242424; border: 1px solid #333333; selection-background-color: #005fb8; }
            QHeaderView::section { background-color: #2a2a2a; color: #dddddd; padding: 4px; border: 1px solid #1c1c1c; font-weight: bold; }
            QProgressBar { border: 1px solid #3d3d3d; border-radius: 3px; text-align: center; }
            QProgressBar::chunk { background-color: #0078d4; }
            QCheckBox { spacing: 5px; color: #dddddd; }
        """)

        self.folder_path = ""
        self.selected_files = []
        self.files_data = {}  
        self.issues_found = []  
        self.current_filtered_file = None
        self.manually_edited_files = set()
        self._initial_orig_files_data = {}

        self.kaomoji_dict = {
            r'Σ\([°0oO⊙△]+[|]*\)': ' ngạc nhiên ',
            r'Σ\([^\)]+\)': ' ngạc nhiên ',
            r'\([⊙oO0]+_[⊙oO0]+\)': ' ngạc nhiên ',
            r'\([⊙oO0]+[oO0]+[⊙oO0]+\)': ' ngạc nhiên ',
            r'\(ΩДΩ\)': ' chấn kinh ',
            r'\(O_O\)': ' ngạc nhiên ',
            r'\(°△°[|]*\)': ' ngạc nhiên ',
            r'\([⊙oO0]_[⊙oO0]\)': ' ngạc nhiên ',
            r'\(o_o\)': ' ngạc nhiên ',
            r'\(＠_＠;\)': ' bối rối ',
            r'\(T_T\)': ' khóc ', 
            r'\(T__T\)': ' khóc lớn ',
            r'\(ToT\)': ' khóc ',
            r'\(ಥ_ಥ\)': ' khóc ',
            r'\(>_<\)': ' đau khổ ', 
            r'\(>_<\+\)': ' đau khổ ',
            r'\(╥_╥\)': ' khóc ',
            r'\(;_;\)': ' khóc ',
            r'\(T▽T\)': ' dở khóc dở cười ',
            r'\(〒_〒\)': ' khóc ',
            r'\(\^_\^\)': ' cười ', 
            r'\(\^ \^\)': ' cười ',
            r'\(\^▽\^\)': ' cười ',
            r'\(\*\^▽\^\*\)': ' cười ',
            r'\(\*￣︶￣\)': ' cười ',
            r'\(￣▽￣\)': ' cười ',
            r'\(\*´∀｀\*\)': ' cười ',
            r'\(~_~\)': ' cười mỉm ',
            r'\(≧▽≦\)': ' cười lớn ',
            r'\(✿◠‿◠\)': ' cười ',
            r'\(´・ω・\)': ' dễ thương ',
            r'\(-\_-\)': ' cạn lời ', 
            r'\(￣ ￣\)': ' cạn lời ',
            r'\(￣\.￣\)': ' cạn lời ',
            r'\(ーー;\)': ' cạn lời ',
            r'\(¬_¬\)': ' khinh bỉ ',
            r'╮\(╯▽╰\)╭': ' bất đắc dĩ ',
            r'╮\(╯_╰\)╭': ' bất đắc dĩ ',
            r'\(ー_ー\)': ' cạn lời ',
            r'\(#\^.\^#\)': ' đỏ mặt ',
            r'\(\? \? \?\)': ' chấm hỏi ',
            r'\([^\w\s\.,!\?"\'\-:]+_[^\w\s\.,!\?"\'\-:]+\)': ' ' 
        }

        self.is_xoa_ngoac = False

        self.load_config()

        self.setup_ui()
        self.refresh_truyen_list()
        QTimer.singleShot(100, self.focus_ten_truyen)

    def load_config(self):
        import json
        self.root_dir = ""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_file = os.path.join(script_dir, "caidataudio", "toolsualoi_config.json")
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.root_dir = data.get("root_dir", "")
            except:
                pass

    def save_config(self):
        import json
        os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump({"root_dir": self.root_dir}, f, ensure_ascii=False, indent=4)
        except:
            pass

    def refresh_truyen_list(self):
        if not hasattr(self, 'combo_truyen'):
            return
        self.combo_truyen.blockSignals(True)
        self.combo_truyen.clear()
        self._all_subfolders = []
        if os.path.isdir(self.root_dir):
            try:
                items = [d for d in os.listdir(self.root_dir) if os.path.isdir(os.path.join(self.root_dir, d))]
                items.sort(key=lambda x: os.path.getmtime(os.path.join(self.root_dir, x)), reverse=True)
                self._all_subfolders = items
                self.combo_truyen.addItems(self._all_subfolders)
            except:
                pass
        self.combo_truyen.blockSignals(False)
        self.combo_truyen.setCurrentIndex(-1)
        if self.combo_truyen.lineEdit():
            self.combo_truyen.lineEdit().clear()
            self.combo_truyen.lineEdit().setPlaceholderText("Nhập tên truyện để tìm...")

        completer = StoryCompleter(self._all_subfolders, self.combo_truyen)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        if completer.popup():
            completer.popup().setStyleSheet("background-color: #1e1e24; color: #ffffff; border: 1px solid #444448; font-size: 9pt;")
        completer.activated[str].connect(self._on_truyen_selected_by_text)
        self.combo_truyen.setCompleter(completer)
        self.truyen_completer = completer

    def choose_root_dir(self):
        folder = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Tổng", self.root_dir)
        if folder:
            self.entry_root_dir.setText(folder)
            self.on_root_dir_changed(folder)
            
    def on_root_dir_changed(self, text):
        self.root_dir = text
        self.save_config()
        self.refresh_truyen_list()
        
    def _filter_truyen(self, search_text):
        """Hỗ trợ tương thích ngược và tìm kiếm trực tiếp."""
        clean = re.sub(r'[\\/:*?"<>|\r\n\t]', '', search_text).strip()
        if hasattr(self, 'truyen_completer') and self.truyen_completer:
            self.truyen_completer.setCompletionPrefix(clean)
            self.truyen_completer.complete()

    def _on_truyen_selected_by_text(self, text):
        # Trì hoãn 1 tick để popup completer hoàn tất đóng êm ái trước khi nạp file đĩa (chống văng tiến trình)
        QTimer.singleShot(0, lambda: self._do_on_truyen_selected_by_text(text))

    def _do_on_truyen_selected_by_text(self, text):
        if getattr(self, '_is_loading_story', False):
            return
        self._is_loading_story = True
        try:
            raw_text = text.strip() if text else ""
            clean_text = re.sub(r'[\\/:*?"<>|\r\n\t]', '', raw_text).strip()
            clean_text = re.sub(r'\s+', ' ', clean_text)
            if not raw_text and not clean_text:
                return
                
            truyen_path = ""
            matched_text = ""
            
            # 1. Kiểm tra trực tiếp trên đĩa với clean_text hoặc raw_text
            for cand_name in [clean_text, raw_text]:
                if cand_name and self.root_dir and os.path.isdir(self.root_dir):
                    try:
                        cand = os.path.join(self.root_dir, cand_name)
                        if os.path.isdir(cand):
                            truyen_path = cand
                            matched_text = cand_name
                            break
                    except Exception:
                        pass
                        
            # 2. Tìm kiếm trong danh sách _all_subfolders
            if not truyen_path and hasattr(self, '_all_subfolders') and self._all_subfolders:
                # 2a. Khớp chính xác không phân biệt hoa thường
                match = next((f for f in self._all_subfolders if (clean_text and f.lower() == clean_text.lower()) or f.lower() == raw_text.lower()), None)
                
                # 2b. Khớp chứa chuỗi (substring)
                if not match and clean_text:
                    match = next((f for f in self._all_subfolders if clean_text.lower() in f.lower()), None)
                if not match and raw_text:
                    match = next((f for f in self._all_subfolders if raw_text.lower() in f.lower()), None)
                    
                # 2c. Khớp tất cả từ khóa
                if not match and clean_text:
                    words = [w for w in clean_text.lower().split() if len(w) > 1]
                    if words:
                        match = next((f for f in self._all_subfolders if all(w in f.lower() for w in words)), None)
                        
                if match and self.root_dir and os.path.isdir(self.root_dir):
                    try:
                        c2 = os.path.join(self.root_dir, match)
                        if os.path.isdir(c2):
                            truyen_path = c2
                            matched_text = match
                    except Exception:
                        pass

            if truyen_path and os.path.isdir(truyen_path):
                # Nếu đang mở chính thư mục này và dữ liệu đã nạp đầy đủ thì không nạp lại
                if (getattr(self, 'folder_path', '') == truyen_path and 
                    getattr(self, 'selected_files', []) and 
                    len(getattr(self, 'files_data', {})) == len(self.selected_files)):
                    return

                self.combo_truyen.blockSignals(True)
                if self.combo_truyen.lineEdit():
                    self.combo_truyen.lineEdit().setText(matched_text)
                idx = self.combo_truyen.findText(matched_text)
                if idx >= 0:
                    self.combo_truyen.setCurrentIndex(idx)
                self.combo_truyen.blockSignals(False)

                self.folder_path = truyen_path
                self._reset_scan_state()
                files_list = [os.path.normpath(os.path.join(truyen_path, f)) for f in os.listdir(truyen_path) if f.endswith('.txt')]
                self.selected_files = sorted(files_list, key=smart_story_sort_key)
                self.files_data.clear()
                if hasattr(self, 'ai_refined_lines'):
                    self.ai_refined_lines.clear()
                if hasattr(self, 'manually_edited_files'):
                    self.manually_edited_files.clear()
                for filepath in self.selected_files:
                    try:
                        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                            self.files_data[filepath] = f.readlines()
                    except Exception:
                        pass
                self._restore_buttons_state()
                
                if hasattr(self, 'lbl_path'):
                    self.lbl_path.setText(f"Thư mục: {matched_text} ({len(self.selected_files)} file)")
                self.populate_file_filter()
            elif clean_text and hasattr(self, 'combo_truyen') and self.combo_truyen.lineEdit():
                self.combo_truyen.blockSignals(True)
                self.combo_truyen.lineEdit().setText(clean_text)
                self.combo_truyen.blockSignals(False)
        finally:
            self._is_loading_story = False

    def _on_truyen_activated(self, index):
        if index < 0 or index >= self.combo_truyen.count():
            return
        text = self.combo_truyen.itemText(index)
        self._on_truyen_selected_by_text(text)

    def _on_truyen_enter(self):
        if not hasattr(self, 'combo_truyen') or not self.combo_truyen.lineEdit():
            return
        text = self.combo_truyen.lineEdit().text()
        clean = re.sub(r'[\\/:*?"<>|\r\n\t]', '', text).strip()
        if not clean:
            return
        self._on_truyen_selected_by_text(clean)


    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(8, 8, 8, 8)

        # --- KHUNG ĐIỀU KHIỂN TOP (TỐI ƯU GỌN GÀNG) ---
        top_frame = QWidget()
        top_frame.setObjectName("top_control_bar")
        top_frame.setStyleSheet("""
            QWidget#top_control_bar {
                background-color: #222225;
                border: 1px solid #36363c;
                border-radius: 6px;
            }
        """)
        top_layout = QVBoxLayout(top_frame)
        top_layout.setContentsMargins(6, 6, 6, 6)
        top_layout.setSpacing(5)

        # Hàng 1 (Nguồn Thư Mục & Quản Lý File)
        row1 = QWidget()
        row1_layout = QHBoxLayout(row1)
        row1_layout.setContentsMargins(0, 0, 0, 0)
        row1_layout.setSpacing(5)

        lbl_root = QLabel("📂 Thư Mục:")
        lbl_root.setFixedWidth(68)
        row1_layout.addWidget(lbl_root)

        self.entry_root_dir = QLineEdit()
        self.entry_root_dir.setFocusPolicy(Qt.FocusPolicy.ClickFocus)  # Chỉ nhận focus khi click chuột, chống dán nhầm làm mất thư mục nguồn
        self.entry_root_dir.setText(self.root_dir)
        self.entry_root_dir.setToolTip(self.root_dir)
        self.entry_root_dir.textChanged.connect(lambda t: (self.on_root_dir_changed(t), self.entry_root_dir.setToolTip(t)))
        self.entry_root_dir.setFixedHeight(26)
        row1_layout.addWidget(self.entry_root_dir, stretch=2)

        btn_choose_root = QPushButton("Duyệt")
        btn_choose_root.setToolTip("Chọn thư mục kịch bản tổng")
        btn_choose_root.setFixedWidth(52)
        btn_choose_root.setFixedHeight(26)
        btn_choose_root.clicked.connect(self.choose_root_dir)
        row1_layout.addWidget(btn_choose_root)

        btn_refresh_root = QPushButton("🔄")
        btn_refresh_root.setToolTip("Làm mới danh sách truyện trong thư mục tổng")
        btn_refresh_root.setFixedWidth(34)
        btn_refresh_root.setFixedHeight(26)
        btn_refresh_root.clicked.connect(self.refresh_truyen_list)
        row1_layout.addWidget(btn_refresh_root)

        row1_layout.addSpacing(6)

        lbl_tr = QLabel("📖 Truyện:")
        lbl_tr.setFixedWidth(58)
        row1_layout.addWidget(lbl_tr)

        self.combo_truyen = QComboBox()
        self.combo_truyen.setMinimumWidth(180)
        self.combo_truyen.setFixedHeight(26)
        self.combo_truyen.setEditable(True)
        self.combo_truyen.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.combo_truyen.lineEdit().setPlaceholderText("Nhập tên truyện để tìm...")
        self.combo_truyen.lineEdit().setClearButtonEnabled(True)
        self.combo_truyen.lineEdit().setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.combo_truyen.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._all_subfolders = []
        self._is_filtering = False
        self.combo_truyen.activated.connect(self._on_truyen_activated)
        self.combo_truyen.lineEdit().returnPressed.connect(self._on_truyen_enter)
        row1_layout.addWidget(self.combo_truyen, stretch=2)

        self.btn_select_folder = QPushButton("📁 Khác")
        self.btn_select_folder.setToolTip("Chọn một thư mục truyện ngoài danh sách")
        self.btn_select_folder.setFixedHeight(26)
        self.btn_select_folder.clicked.connect(self.select_folder_action)
        row1_layout.addWidget(self.btn_select_folder)

        self.btn_select_files = QPushButton("📄 File Lẻ")
        self.btn_select_files.setToolTip("Chọn từng file .txt lẻ để sửa")
        self.btn_select_files.setFixedHeight(26)
        self.btn_select_files.clicked.connect(self.select_files)
        row1_layout.addWidget(self.btn_select_files)

        row1_layout.addSpacing(6)

        lbl_fl = QLabel("Lọc:")
        lbl_fl.setFixedWidth(28)
        row1_layout.addWidget(lbl_fl)

        self.combo_file_filter = QComboBox()
        self.combo_file_filter.setMinimumWidth(170)
        self.combo_file_filter.setFixedHeight(26)
        self.combo_file_filter.addItem("📁 Tất cả các file trong truyện", None)
        self.combo_file_filter.currentIndexChanged.connect(self.on_file_filter_changed)
        row1_layout.addWidget(self.combo_file_filter, stretch=1)

        # Nút đổi tên được chuyển vào menu 'Công Cụ Khác' để giao diện thông thoáng
        self.btn_rename_tool = QPushButton("🏷️ Đổi Tên")
        self.btn_rename_tool.setToolTip("Công cụ đổi tên file hàng loạt")
        self.btn_rename_tool.setFixedHeight(26)
        self.btn_rename_tool.clicked.connect(self.action_rename_tool)
        self.btn_rename_tool.setVisible(False)

        self.btn_clear_table = QPushButton("🗑️ Xóa Bảng")
        self.btn_clear_table.setToolTip("Xóa dữ liệu bảng và giải phóng bộ nhớ RAM")
        self.btn_clear_table.setFixedHeight(26)
        self.btn_clear_table.setStyleSheet("QPushButton { color: #FF8A80; font-weight: bold; } QPushButton:hover { color: #FF5252; }")
        self.btn_clear_table.clicked.connect(self.action_clear_table_and_free_ram)
        row1_layout.addWidget(self.btn_clear_table)

        top_layout.addWidget(row1)

        # Hàng 2 (Chế Độ Xem & Bộ Quy Tắc Làm Sạch)
        row2 = QWidget()
        row2_layout = QHBoxLayout(row2)
        row2_layout.setContentsMargins(0, 0, 0, 0)
        row2_layout.setSpacing(5)

        self.btn_view_table = QPushButton("📊 Bảng Lưới Chi Tiết")
        self.btn_view_table.setToolTip("Xem danh sách lỗi chi tiết theo từng dòng")
        self.btn_view_table.setFixedHeight(26)
        self.btn_view_table.setStyleSheet("QPushButton { background-color: #005fb8; font-weight: bold; color: #ffffff; }")
        self.btn_view_table.clicked.connect(lambda: self.switch_view_mode(0))
        row2_layout.addWidget(self.btn_view_table)

        self.btn_toggle_view = QPushButton("📄 Xem Toàn Văn Song Song")
        self.btn_toggle_view.setToolTip("Chuyển đổi sang chế độ So Sánh Toàn Văn Song Song (Tất cả / Từng file / Từng chương)")
        self.btn_toggle_view.setFixedHeight(26)
        self.btn_toggle_view.clicked.connect(self.toggle_view_mode)
        row2_layout.addWidget(self.btn_toggle_view)

        sep_view = QFrame()
        sep_view.setFrameShape(QFrame.Shape.VLine)
        sep_view.setFrameShadow(QFrame.Shadow.Sunken)
        sep_view.setStyleSheet("background-color: #444444; max-width: 1px;")
        row2_layout.addWidget(sep_view)
        # === 4 BƯỚC QUY TRÌNH CHUẨN (GỌN GÀNG, KHÔNG TRÀN MÀN HÌNH) ===
        # Bước 1: Duyệt chương đánh dấu
        self.btn_inspect_marked = QPushButton("🚩 1. Đánh Dấu")
        self.btn_inspect_marked.setStyleSheet("QPushButton { color: #FFB74D; font-weight: bold; border: 1px solid #FFB74D; border-radius: 3px; padding: 2px 6px; } QPushButton:hover { background-color: #332610; color: #FFA726; }")
        self.btn_inspect_marked.setToolTip("Bước 1: Quét các chương có đánh dấu từ tool cào (tranh ảnh, thông báo ngắn, lỗi tải nguồn...) để kiểm tra & duyệt lại")
        self.btn_inspect_marked.setFixedHeight(26)
        self.btn_inspect_marked.clicked.connect(self.action_inspect_marked_chapters)
        row2_layout.addWidget(self.btn_inspect_marked)

        # Bước 2: Tự động làm sạch / tinh chỉnh lại (1-Click)
        self.btn_auto_clean_all = QPushButton("⚡ 2. Tinh Chỉnh Nhanh")
        self.btn_auto_clean_all.setEnabled(False)
        self.btn_auto_clean_all.setObjectName("accent")
        self.btn_auto_clean_all.setFixedHeight(26)
        self.btn_auto_clean_all.setStyleSheet("QPushButton#accent { background-color: #0078d4; font-weight: bold; color: #ffffff; padding: 2px 8px; border-radius: 3px; } QPushButton#accent:hover { background-color: #1084d8; }")
        self.btn_auto_clean_all.setToolTip("Bước 2: Chạy liên hoàn tất cả quy tắc làm sạch văn bản (Xóa watermark, rác lặp, lọc ngoặc, sửa dấu câu CJK, dấu chấm cuối dòng, chuẩn hóa số)")
        self.btn_auto_clean_all.clicked.connect(self.scan_auto_clean_all)
        row2_layout.addWidget(self.btn_auto_clean_all)

        # Bước 3: Quét tên riêng
        self.btn_scan_names = QPushButton("👤 3. Tên Riêng")
        self.btn_scan_names.setEnabled(False)
        self.btn_scan_names.setFixedHeight(26)
        self.btn_scan_names.setStyleSheet("QPushButton { background-color: #5E35B1; color: #ffffff; font-weight: bold; padding: 2px 8px; border-radius: 3px; } QPushButton:hover { background-color: #7E57C2; }")
        self.btn_scan_names.setToolTip("Bước 3: Nhận diện danh từ riêng, tên nhân vật lặp lại (2-4 từ) và các lỗi dịch thô / viết thường")
        self.btn_scan_names.clicked.connect(self.action_scan_names)
        row2_layout.addWidget(self.btn_scan_names)

        lbl_freq = QLabel("Lặp≥")
        lbl_freq.setStyleSheet("color: #B39DDB; font-size: 11px; font-weight: bold;")
        row2_layout.addWidget(lbl_freq)

        self.spin_min_name_freq = QSpinBox()
        self.spin_min_name_freq.setRange(2, 9999)
        self.spin_min_name_freq.setValue(20)
        self.spin_min_name_freq.setFixedHeight(26)
        self.spin_min_name_freq.setFixedWidth(46)
        self.spin_min_name_freq.setStyleSheet("""
            QSpinBox {
                background-color: #1e1e24;
                color: #00E676;
                border: 1px solid #5E35B1;
                border-radius: 3px;
                padding: 1px 2px;
                font-weight: bold;
            }
            QSpinBox::up-button, QSpinBox::down-button { width: 12px; }
        """)
        self.spin_min_name_freq.setToolTip("Số lần lặp tối thiểu trong toàn truyện để công nhận là tên riêng")
        row2_layout.addWidget(self.spin_min_name_freq)

        # Bước 4: Sửa câu văn bằng AI
        self.btn_scan_convert = QPushButton("🤖 4. Sửa Câu AI")
        self.btn_ai_refine = self.btn_scan_convert
        self.btn_scan_convert.setEnabled(False)
        self.btn_scan_convert.setFixedHeight(26)
        self.btn_scan_convert.setStyleSheet("QPushButton { background-color: #00695C; color: #ffffff; font-weight: bold; padding: 2px 8px; border-radius: 3px; } QPushButton:hover { background-color: #00897B; }")
        self.btn_scan_convert.setToolTip("Bước 4: Quét phát hiện và chọn dòng cần sửa rồi ấn nút này để AI (PyTorch GPU) sửa câu văn mượt mà")
        self.btn_scan_convert.clicked.connect(self.action_ai_refine_flow)
        row2_layout.addWidget(self.btn_scan_convert)

        # Nút Bật/Tắt AI tích hợp RAM/VRAM
        self.btn_ai_power = QPushButton("⚡ Bật AI (0MB)")
        self.btn_ai_power.setFixedHeight(26)
        self.btn_ai_power.setToolTip("Bật / Tắt mô hình AI để giải phóng 100% RAM và VRAM GPU khi không sử dụng")
        self.btn_ai_power.clicked.connect(self.action_toggle_ai_power)
        row2_layout.addWidget(self.btn_ai_power)

        # Nhãn RAM ẩn/dự phòng
        self.lbl_ai_ram = QLabel("")
        self.lbl_ai_ram.setVisible(False)

        # Nút Quản Lý Model gọn
        self.btn_ai_manage = QPushButton("⚙️ Model")
        self.btn_ai_manage.setFixedHeight(26)
        self.btn_ai_manage.setStyleSheet("QPushButton { background-color: #4527A0; color: #ffffff; font-weight: bold; padding: 2px 6px; border-radius: 3px; } QPushButton:hover { background-color: #5E35B1; }")
        self.btn_ai_manage.setToolTip("Xem danh sách mô hình, quét lại model, đổi model hoặc xóa model khỏi ổ cứng")
        self.btn_ai_manage.clicked.connect(self.action_open_ai_model_manager)
        row2_layout.addWidget(self.btn_ai_manage)

        # Phân cách sang các chức năng quét con
        sep_sub = QFrame()
        sep_sub.setFrameShape(QFrame.Shape.VLine)
        sep_sub.setFrameShadow(QFrame.Shadow.Sunken)
        sep_sub.setStyleSheet("background-color: #444444; max-width: 1px;")
        row2_layout.addWidget(sep_sub)

        # === MENU GOM CÔNG CỤ PHỤ (TIẾT KIỆM KHÔNG GIAN) ===
        self.btn_sub_tools = QPushButton("🛠️ Công Cụ Khác ▾")
        self.btn_sub_tools.setEnabled(True)
        self.btn_sub_tools.setFixedHeight(26)
        self.btn_sub_tools.setStyleSheet("""
            QPushButton {
                background-color: #2D3748;
                color: #E2E8F0;
                font-weight: bold;
                padding: 2px 10px;
                border: 1px solid #4A5568;
                border-radius: 3px;
            }
            QPushButton:hover { background-color: #4A5568; }
        """)
        self.btn_sub_tools.setToolTip("Các tiện ích làm sạch con: Đổi tên file hàng loạt, xóa tiêu đề chương, quét PS rác lặp, lọc ngoặc, chuẩn hóa số")

        menu_sub = QMenu(self)
        menu_sub.setStyleSheet("""
            QMenu { background-color: #1A202C; color: #ffffff; border: 1px solid #4A5568; font-size: 9.5pt; }
            QMenu::item { padding: 6px 20px 6px 12px; }
            QMenu::item:selected { background-color: #0078D4; }
        """)

        act_rename = menu_sub.addAction("🏷️ Đổi Tên File Hàng Loạt")
        act_rename.triggered.connect(self.action_rename_tool)

        act_xoa = menu_sub.addAction("✂️ Xóa Tên Chương (Tiêu Đề)")
        act_xoa.triggered.connect(self.action_xoa_ten_chuong)

        act_ad = menu_sub.addAction("🗑️ Quét PS & Rác Lặp")
        act_ad.triggered.connect(self.scan_ps_and_repeats)

        act_ngoac = menu_sub.addAction("🧹 Lọc Ngoặc Chú Thích Tác Giả")
        act_ngoac.triggered.connect(self.scan_smart_brackets)

        act_so = menu_sub.addAction("🔢 Chuẩn Hóa Số & Giờ Đọc Piper")
        act_so.triggered.connect(self.scan_convert_numbers)

        self.btn_sub_tools.setMenu(menu_sub)
        row2_layout.addWidget(self.btn_sub_tools)

        # Giữ lại các biến nút con để tương thích mã nguồn và kiểm thử
        self.btn_xoa_ten_chuong = QPushButton("✂️ Xóa Tên Chương")
        self.btn_scan_ad = QPushButton("🗑️ Quét PS && Rác Lặp")
        self.btn_smart_bracket = QPushButton("🧹 Lọc Ngoặc Chú Thích")
        self.btn_convert_numbers = QPushButton("🔢 Chuẩn Hóa Số && Giờ")
        self.btn_xoa_ten_chuong.clicked.connect(self.action_xoa_ten_chuong)
        self.btn_scan_ad.clicked.connect(self.scan_ps_and_repeats)
        self.btn_smart_bracket.clicked.connect(self.scan_smart_brackets)
        self.btn_convert_numbers.clicked.connect(self.scan_convert_numbers)
        # Ẩn các nút con rời rạc vì đã có Menu
        for btn in [self.btn_xoa_ten_chuong, self.btn_scan_ad, self.btn_smart_bracket, self.btn_convert_numbers]:
            btn.setVisible(False)
        row2_layout.addStretch()
        top_layout.addWidget(row2)

        # Hàng 3 (Tìm kiếm & Bộ lọc)
        row3 = QWidget()
        row3_layout = QHBoxLayout(row3)
        row3_layout.setContentsMargins(0, 0, 0, 0)
        row3_layout.setSpacing(6)

        row3_layout.addWidget(QLabel("🔍 Tìm:"))
        self.entry_find = QLineEdit()
        self.entry_find.setMaximumWidth(150)
        self.entry_find.setFixedHeight(26)
        self.entry_find.setPlaceholderText("Từ cần tìm...")
        row3_layout.addWidget(self.entry_find)

        row3_layout.addWidget(QLabel("➜ Thay:"))
        self.entry_replace = QLineEdit()
        self.entry_replace.setMaximumWidth(150)
        self.entry_replace.setFixedHeight(26)
        self.entry_replace.setPlaceholderText("Thay bằng...")
        row3_layout.addWidget(self.entry_replace)

        btn_tim_kiem = QPushButton("Tìm / Thay")
        btn_tim_kiem.setFixedHeight(26)
        btn_tim_kiem.clicked.connect(self.action_tim_kiem)
        row3_layout.addWidget(btn_tim_kiem)

        self.chk_xoa_ca_dong = QCheckBox("Xóa cả dòng")
        row3_layout.addWidget(self.chk_xoa_ca_dong)

        row3_layout.addSpacing(10)

        sep3 = QFrame()
        sep3.setFrameShape(QFrame.Shape.VLine)
        sep3.setFrameShadow(QFrame.Shadow.Sunken)
        sep3.setStyleSheet("background-color: #444444; max-width: 1px;")
        row3_layout.addWidget(sep3)

        row3_layout.addWidget(QLabel("Lọc lỗi:"))
        self.combo_filter = QComboBox()
        self.combo_filter.addItems([
            "Tất cả",
            "👤 Tên Riêng / Nhân Vật",
            "📖 Câu Từ Convert / Dịch Thô",
            "🤖 Đề xuất bởi AI",
            "✏️ Đã sửa thủ công",
            "✨ Đã sửa tự động",
            "Tách/Xóa Tên Chương",
            "Quét PS / Quảng cáo lặp",
            "Ngoặc Chú thích",
            "Chuẩn hóa Số / Ngày giờ / Ký hiệu",
            "Chỉnh dấu bù chữ & Ngắt nghỉ",
            "⚠️ Cần duyệt (Thay đổi lớn)",
            "Tìm kiếm tùy chỉnh"
        ])
        self.combo_filter.setFixedHeight(26)
        self.combo_filter.currentTextChanged.connect(self.refresh_table)
        row3_layout.addWidget(self.combo_filter)

        self.chk_xoa_ngoac = QCheckBox("Lọc ngoặc ngoài lề")
        self.chk_xoa_ngoac.setChecked(False)
        self.chk_xoa_ngoac.stateChanged.connect(self.on_xoa_ngoac_change)
        row3_layout.addWidget(self.chk_xoa_ngoac)

        row3_layout.addSpacing(10)

        self.lbl_path = QLabel("")
        self.lbl_path.setStyleSheet("color: #4FC3F7; font-weight: bold;")
        row3_layout.addWidget(self.lbl_path)

        row3_layout.addStretch()
        top_layout.addWidget(row3)
        main_layout.addWidget(top_frame)

        # --- KHU VỰC TRUNG TÂM (STACKED WIDGET) ---
        from PyQt6.QtWidgets import QStackedWidget
        self.stack = QStackedWidget()
        
        # Page 0: Bảng hiển thị dạng Lưới (Grid View)
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Tên File", "Dòng", "Bản Gốc (Nháy đúp xem ngữ cảnh)", "Bản Sửa (Nháy đúp sửa tay)", "Phân Loại"])
        
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(0, 160)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(1, 60)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(4, 180)
        
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(26)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self.table.cellDoubleClicked.connect(self.on_cell_double_click)
        self.table.cellClicked.connect(self.on_cell_clicked)
        self.table.itemSelectionChanged.connect(self.on_table_select)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_table_context_menu)
        
        # Cài đặt Delegate cho cột Bản Gốc và Bản Sửa để render HTML bôi màu
        self.rich_text_delegate = RichTextDelegate(self.table)
        self.table.setItemDelegateForColumn(2, self.rich_text_delegate)
        self.table.setItemDelegateForColumn(3, self.rich_text_delegate)
        
        # Page 0: Bảng Lưới Chi Tiết (Table)
        self.stack.addWidget(self.table)
        
        # Page 1: Trình sửa toàn bộ song song (Dual Side-by-Side View đa cấp độ)
        self.dual_editor_widget = DualSideBySideEditorWidget(self)
        self.stack.addWidget(self.dual_editor_widget)
        
        # Page 2: Duyệt & Xử lý chương đánh dấu từ tool cào (Marked Chapters Widget)
        self.marked_inspector_widget = MarkedChaptersInspectorWidget(self)
        self.stack.addWidget(self.marked_inspector_widget)
        
        main_layout.addWidget(self.stack, stretch=1)

        # --- KHUNG HÀNH ĐỘNG CUỐI CÙNG (GỌN GÀNG) ---
        bottom_frame = QWidget()
        bottom_layout = QHBoxLayout(bottom_frame)
        bottom_layout.setContentsMargins(0, 4, 0, 4)
        bottom_layout.setSpacing(6)

        # Gán alias btn_scan sang btn_auto_clean_all (loại bỏ nút quét trùng lặp ở thanh dưới)
        self.btn_scan = self.btn_auto_clean_all

        self.btn_auto_fix = QPushButton("✨ Sửa Tự Động (Đã chọn)")
        self.btn_auto_fix.setEnabled(False)
        self.btn_auto_fix.setFixedHeight(30)
        self.btn_auto_fix.setStyleSheet("QPushButton { background-color: #2E7D32; font-weight: bold; color: #ffffff; } QPushButton:hover { background-color: #388E3C; }")
        self.btn_auto_fix.clicked.connect(self.auto_fix_selected)
        bottom_layout.addWidget(self.btn_auto_fix)

        self.btn_bulk_edit = QPushButton("✏️ Sửa Hàng Loạt (Đã chọn)")
        self.btn_bulk_edit.setEnabled(False)
        self.btn_bulk_edit.setFixedHeight(30)
        self.btn_bulk_edit.clicked.connect(self.bulk_edit_selected)
        bottom_layout.addWidget(self.btn_bulk_edit)

        self.btn_ignore = QPushButton("🚫 Bỏ Qua Dòng")
        self.btn_ignore.setEnabled(False)
        self.btn_ignore.setFixedHeight(30)
        self.btn_ignore.clicked.connect(self.ignore_selected)
        bottom_layout.addWidget(self.btn_ignore)

        bottom_layout.addStretch()

        self.btn_save = QPushButton("💾 Xác nhận && Lưu File")
        self.btn_save.setObjectName("accent")
        self.btn_save.setEnabled(False)
        self.btn_save.setFixedHeight(30)
        self.btn_save.setStyleSheet("QPushButton#accent { background-color: #0078d4; font-weight: bold; color: #ffffff; padding: 4px 14px; } QPushButton#accent:hover { background-color: #1084d8; }")
        self.btn_save.clicked.connect(self.save_files)
        bottom_layout.addWidget(self.btn_save)

        self.btn_undo = QPushButton("↩ Hoàn tác Lưu")
        self.btn_undo.setEnabled(False)
        self.btn_undo.setFixedHeight(30)
        self.btn_undo.clicked.connect(self.undo_last_save)
        bottom_layout.addWidget(self.btn_undo)

        main_layout.addWidget(bottom_frame)

        # --- THANH TRẠNG THÁI & TIẾN ĐỘ ---
        status_frame = QWidget()
        status_layout = QHBoxLayout(status_frame)
        status_layout.setContentsMargins(0, 0, 0, 0)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        status_layout.addWidget(self.progress_bar, stretch=1)
        
        self.lbl_status = QLabel("Sẵn sàng")
        self.lbl_status.setMinimumWidth(300)
        status_layout.addWidget(self.lbl_status)

        status_layout.addSpacing(10)
        self.btn_load_more = QPushButton("➕ Hiển thị thêm 1,500 dòng")
        self.btn_load_more.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_load_more.setStyleSheet("""
            QPushButton {
                background-color: #0288D1;
                color: #FFFFFF;
                font-weight: bold;
                padding: 3px 12px;
                border-radius: 4px;
                border: 1px solid #0277BD;
            }
            QPushButton:hover {
                background-color: #039BE5;
            }
            QPushButton:pressed {
                background-color: #01579B;
            }
        """)
        self.btn_load_more.clicked.connect(lambda: self.load_more_items(1500))
        self.btn_load_more.setVisible(False)
        status_layout.addWidget(self.btn_load_more)

        self.btn_load_all = QPushButton("Hiển thị tất cả")
        self.btn_load_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_load_all.setStyleSheet("""
            QPushButton {
                background-color: #455A64;
                color: #FFFFFF;
                font-weight: bold;
                padding: 3px 10px;
                border-radius: 4px;
                border: 1px solid #37474F;
            }
            QPushButton:hover {
                background-color: #546E7A;
            }
            QPushButton:pressed {
                background-color: #263238;
            }
        """)
        self.btn_load_all.clicked.connect(self.load_all_items)
        self.btn_load_all.setVisible(False)
        status_layout.addWidget(self.btn_load_all)
        
        main_layout.addWidget(status_frame)
        
        self.worker = None
        self._is_ai_running = False

    def is_ai_busy(self):
        """Kiểm tra xem AI hoặc tiến trình ngầm có đang chạy hay không để ngăn gửi trùng lặp"""
        return bool(
            getattr(self, '_is_ai_running', False)
            or (hasattr(self, 'worker') and self.worker is not None and self.worker.isRunning())
        )

    def populate_file_filter(self):
        if not hasattr(self, 'combo_file_filter'): return
        self.combo_file_filter.blockSignals(True)
        self.combo_file_filter.clear()
        self.combo_file_filter.addItem(f"📁 Tất cả các file trong truyện ({len(self.selected_files)} file)", None)
        for f in self.selected_files:
            fname = os.path.basename(f)
            self.combo_file_filter.addItem(f"📄 {fname}", f)
        self.combo_file_filter.blockSignals(False)
        if hasattr(self, "spin_min_name_freq") and hasattr(self, "selected_files"):
            self.spin_min_name_freq.setValue(self.calculate_default_min_freq(len(self.selected_files)))

    def on_file_filter_changed(self, index):
        if not hasattr(self, 'combo_file_filter') or self.combo_file_filter.count() == 0:
            return
        self.current_filtered_file = self.combo_file_filter.currentData()
        self.refresh_table()
        if self.stack.currentIndex() == 1:
            self.dual_editor_widget.load_data(self.files_data, specific_file=self.current_filtered_file)
        elif self.stack.currentIndex() == 2:
            self.marked_inspector_widget.scan_chapters()

    def switch_view_mode(self, mode_idx):
        """
        Chuyển đổi linh hoạt giữa 3 chế độ xem trong cùng 1 cửa sổ:
        mode_idx = 0: Bảng Lưới Chi Tiết
        mode_idx = 1: Xem Toàn Văn Song Song (Tất cả / Từng file / Từng chương)
        mode_idx = 2: Duyệt & Xử Lý Chương Đánh Dấu
        """
        if mode_idx == 1:
            if not getattr(self, 'selected_files', []):
                QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file/thư mục truyện trước!")
                return
            search_text = self.entry_find.text() if hasattr(self, 'entry_find') else ""
            target_file = getattr(self, 'current_filtered_file', None)
            target_line = None
            if not target_file and hasattr(self, 'table') and self.table.selectionModel():
                sel_rows = self.table.selectionModel().selectedRows()
                if sel_rows:
                    row = sel_rows[0].row()
                    item_file = self.table.item(row, 0)
                    if item_file:
                        issue_id = item_file.data(Qt.ItemDataRole.UserRole)
                        for iss in getattr(self, 'issues_found', []):
                            if iss.get('id') == issue_id:
                                target_file = iss.get('filepath')
                                target_line = iss.get('line_idx')
                                break
            self.dual_editor_widget.load_data(self.files_data, specific_file=target_file, initial_search=search_text)
            self.stack.setCurrentIndex(1)
            if target_line is not None:
                self.dual_editor_widget.goto_line(target_line)
        elif mode_idx == 2:
            if not getattr(self, 'selected_files', []):
                folder = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Truyện Cần Duyệt Chương Đánh Dấu", self.root_dir)
                if folder:
                    self.folder_path = folder
                    files_list = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith('.txt')]
                    self.selected_files = sorted(files_list, key=smart_story_sort_key)
                    self.files_data.clear()
                    for filepath in self.selected_files:
                        try:
                            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                                self.files_data[filepath] = f.readlines()
                        except Exception:
                            pass
                    self.populate_file_filter()
                    self._restore_buttons_state()
                else:
                    return
            self.marked_inspector_widget.scan_chapters()
            self.stack.setCurrentIndex(2)
        else:
            self.stack.setCurrentIndex(0)

        # Cập nhật giao diện nút điều hướng
        curr = self.stack.currentIndex()
        if hasattr(self, 'btn_view_table'):
            self.btn_view_table.setStyleSheet("QPushButton { background-color: #005fb8; font-weight: bold; color: #ffffff; }" if curr == 0 else "")
        if hasattr(self, 'btn_toggle_view'):
            if curr == 1:
                self.btn_toggle_view.setText("📊 Quay Lại Bảng Lưới")
                self.btn_toggle_view.setStyleSheet("QPushButton { background-color: #005fb8; font-weight: bold; color: #ffffff; }")
            else:
                self.btn_toggle_view.setText("📄 Xem Toàn Văn Song Song")
                self.btn_toggle_view.setStyleSheet("")
        if hasattr(self, 'btn_inspect_marked'):
            if curr == 2:
                self.btn_inspect_marked.setText("📊 Quay Lại Bảng Lưới")
                self.btn_inspect_marked.setStyleSheet("QPushButton { background-color: #FF8F00; font-weight: bold; color: #ffffff; }")
            else:
                self.btn_inspect_marked.setText("🚩 Duyệt Chương Đánh Dấu")
                self.btn_inspect_marked.setStyleSheet("QPushButton { color: #FFB74D; font-weight: bold; } QPushButton:hover { color: #FFA726; }")

    def toggle_view_mode(self, *args, force_mode=None):
        if force_mode is not None:
            self.switch_view_mode(force_mode)
        else:
            self.switch_view_mode(0 if self.stack.currentIndex() == 1 else 1)

    def action_inspect_marked_chapters(self):
        """
        Quét và hiển thị toàn bộ các chương có thẻ đánh dấu trực tiếp trong cửa sổ chính (không mở popup).
        """
        if self.stack.currentIndex() == 2:
            self.switch_view_mode(0)
            return

        if not getattr(self, 'selected_files', []):
            folder = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Truyện Cần Duyệt Chương Đánh Dấu", self.root_dir)
            if folder:
                self.folder_path = folder
                files_list = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith('.txt')]
                self.selected_files = sorted(files_list, key=smart_story_sort_key)
                self.files_data.clear()
                for filepath in self.selected_files:
                    try:
                        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                            self.files_data[filepath] = f.readlines()
                    except Exception:
                        pass
                self.populate_file_filter()
                self._restore_buttons_state()
            else:
                return

        self.switch_view_mode(2)

    def on_xoa_ngoac_change(self, state):
        self.is_xoa_ngoac = (state == 2) # Qt.CheckState.Checked == 2

    # --- LOGIC XỬ LÝ ---
    def calculate_default_min_freq(self, total_files: int) -> int:
        """
        Tính số lần lặp tối thiểu thông minh dựa trên số lượng file/chương:
        - Dưới 10 file: 20-30 lần (theo yêu cầu: dưới 10 file cũng ít nhất 20-40 lần)
        - 10 đến 30 file: 30 lần
        - 30 đến 50 file: 40 lần
        - Trên 50 file: 40-50+ lần
        """
        if total_files <= 3:
            return 10
        elif total_files <= 10:
            return 20
        elif total_files <= 30:
            return 30
        elif total_files <= 50:
            return 40
        else:
            return min(80, max(40, total_files))

    def _reset_scan_state(self):
        """Xóa sạch bảng kết quả và giải phóng trạng thái khi người dùng đổi thư mục/truyện khác"""
        self.issues_found = []
        self.name_entities = []
        if hasattr(self, 'all_issues'):
            self.all_issues = []
        if hasattr(self, 'current_filtered_issues'):
            self.current_filtered_issues = []
        if hasattr(self, 'modified_files'):
            self.modified_files.clear()
        if hasattr(self, 'selected_issues_indices'):
            self.selected_issues_indices.clear()
        if hasattr(self, 'manually_edited_files'):
            self.manually_edited_files.clear()
        if hasattr(self, '_initial_orig_files_data'):
            self._initial_orig_files_data.clear()
        if hasattr(self, 'table'):
            self.table.setRowCount(0)
            self.table.clearSelection()
        if hasattr(self, 'lbl_total_issues'):
            self.lbl_total_issues.setText("0 dòng")
        if hasattr(self, 'btn_save'):
            self.btn_save.setEnabled(False)
        if hasattr(self, 'btn_undo'):
            self.btn_undo.setEnabled(False)

    def select_folder_action(self):
        folder = QFileDialog.getExistingDirectory(self, "Chọn một thư mục", self.root_dir)
        if folder:
            self.folder_path = folder
            self._reset_scan_state()
            files_list = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith('.txt')]
            import re
            self.selected_files = sorted(files_list, key=smart_story_sort_key)
            
            if hasattr(self, 'lbl_path'):
                self.lbl_path.setText(f"Thư mục: {os.path.basename(folder)} ({len(self.selected_files)} file)")
                
            # Đồng bộ combobox truyện
            if hasattr(self, 'combo_truyen'):
                folder_name = os.path.basename(folder)
                index = self.combo_truyen.findText(folder_name)
                self.combo_truyen.blockSignals(True)
                if index >= 0:
                    self.combo_truyen.setCurrentIndex(index)
                else:
                    self.combo_truyen.setCurrentText(folder_name)
                self.combo_truyen.blockSignals(False)
                
            self.populate_file_filter()
            self._restore_buttons_state()
            
            self.files_data.clear()
            for filepath in self.selected_files:
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        self.files_data[filepath] = f.readlines()
                except Exception as e:
                    print(f"Lỗi đọc file {filepath}: {e}")

    def select_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Chọn một hoặc nhiều file", self.root_dir, "Text files (*.txt);;All files (*.*)")
        if files:
            self.folder_path = ""
            self._reset_scan_state()
            import re
            self.selected_files = sorted([os.path.normpath(f) for f in files], key=smart_story_sort_key)
            
            if hasattr(self, 'lbl_path'):
                if len(files) == 1:
                    self.lbl_path.setText(f"File: {os.path.basename(files[0])}")
                else:
                    self.lbl_path.setText(f"Đã chọn {len(files)} file")
                
            self.populate_file_filter()
            self._restore_buttons_state()
            
            self.files_data.clear()
            for filepath in self.selected_files:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    self.files_data[filepath] = f.readlines()

    def action_rename_tool(self):
        folder = self.folder_path if hasattr(self, 'folder_path') and self.folder_path else self.root_dir
        dialog = RenameDialog(self, folder)
        if dialog.exec():
            if hasattr(self, 'combo_truyen') and self.combo_truyen.currentIndex() > 0:
                self.on_truyen_selected(self.combo_truyen.currentIndex())

    def _is_widget_alive(self):
        try:
            from PyQt6.sip import isdeleted
            if isdeleted(self):
                return False
            if hasattr(self, 'combo_truyen') and isdeleted(self.combo_truyen):
                return False
            return True
        except Exception:
            return False

    def shutdown(self):
        # 1. Dừng các worker quét văn bản ngầm
        if hasattr(self, 'worker') and self.worker:
            self.worker.stop()
            try:
                self.worker.finished.disconnect()
            except Exception:
                pass
            try:
                self.worker.progress.disconnect()
            except Exception:
                pass
            try:
                self.worker.status.disconnect()
            except Exception:
                pass
            if self.worker.isRunning():
                self.worker.wait(300)

        # 2. Giải phóng hoàn toàn mô hình AI khỏi VRAM GPU LM Studio (0 MB VRAM)
        try:
            from tools.sualoi.xulyvanban.quanly_ai import quick_unload_lm_studio
            quick_unload_lm_studio(timeout=1.0)
        except Exception:
            pass

    def focus_ten_truyen(self):
        """Tự động focus trỏ chuột vào ô nhập tên truyện để tìm kiếm/dán nhanh, tránh dán nhầm vào ô nguồn."""
        if hasattr(self, 'combo_truyen') and self.combo_truyen:
            le = self.combo_truyen.lineEdit()
            if le:
                le.setFocus()
                le.selectAll()

    def focus_default_input(self):
        self.focus_ten_truyen()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(100, self.focus_ten_truyen)

    def closeEvent(self, event):
        self.shutdown()
        event.accept()

    def _confirm_rescan(self, function_name="chức năng này"):
        """
        Mỗi lần người dùng bấm quét tính năng mới:
        Tự động xóa sạch bảng cũ và reset trạng thái hoàn toàn, không bảo lưu kết quả quét cũ.
        Không hiển thị hộp thoại xác nhận làm phiền.
        """
        if self.is_ai_busy():
            QMessageBox.warning(self, "Đang Xử Lý", "⚠️ Tiến trình đang chạy, vui lòng đợi hoàn tất trước khi quét lại!")
            return False
        self._reset_scan_state()
        return True

    def sync_and_merge_issues(self, new_issues):
        """
        Đồng bộ và hợp nhất danh sách lỗi giữa các bộ lọc:
        - Giữ nguyên trạng thái đã sửa (is_auto_fixed, is_manual_edited) của các dòng trước đó.
        - Hợp nhất đa chiều categories cho các dòng trùng lặp (filepath, line_idx).
        - Đảm bảo khi người dùng chuyển đổi giữa các bộ lọc lỗi không bao giờ bị mất hoặc đè mất kết quả sửa.
        """
        if not hasattr(self, 'issues_found') or not self.issues_found:
            self.issues_found = list(new_issues) if new_issues else []
            return

        if not new_issues:
            return

        def _make_key(fpath, l_idx=None):
            if isinstance(fpath, dict):
                if fpath.get('is_name_entity'):
                    return ('__ENTITY__', fpath.get('original', ''))
                l_idx = fpath.get('line_idx')
                fpath = fpath.get('filepath')
            norm_p = os.path.normcase(os.path.abspath(fpath)) if fpath else ''
            return (norm_p, l_idx)

        existing_map = {_make_key(iss): iss for iss in self.issues_found}

        for new_iss in new_issues:
            key = _make_key(new_iss)
            if key in existing_map:
                existing_iss = existing_map[key]
                existing_cats = set(existing_iss.get('categories', []))
                if existing_iss.get('category'):
                    existing_cats.add(existing_iss['category'])
                if existing_iss.get('orig_category'):
                    existing_cats.add(existing_iss['orig_category'])

                new_cats = set(new_iss.get('categories', []))
                if new_iss.get('category'):
                    new_cats.add(new_iss['category'])
                if new_iss.get('orig_category'):
                    new_cats.add(new_iss['orig_category'])

                combined_cats = list(existing_cats.union(new_cats))
                existing_iss['categories'] = combined_cats

                # Nếu dòng này đã sửa thủ công: tuyệt đối giữ nguyên
                if existing_iss.get('is_manual_edited'):
                    continue

                # Nếu dòng này đã sửa tự động:
                # - Tuyệt đối không cho scan mới đè xóa bỏ (modified='')
                # - Nếu scan mới có cải tiến nội dung hợp lệ (khác rỗng và khác original) -> tích lũy tiếp
                if existing_iss.get('is_auto_fixed'):
                    new_mod = new_iss.get('modified')
                    if new_mod and new_mod != existing_iss.get('original') and new_mod != existing_iss.get('modified'):
                        existing_iss['modified'] = new_mod
                        o_html, m_html = self.get_diff_html(existing_iss['original'], new_mod)
                        existing_iss['orig_html'] = o_html
                        existing_iss['mod_html'] = m_html
                        fpath = existing_iss.get('filepath')
                        l_idx = existing_iss.get('line_idx')
                        if fpath and fpath in getattr(self, 'files_data', {}) and 0 <= l_idx < len(self.files_data[fpath]):
                            self.files_data[fpath][l_idx] = new_mod.rstrip('\r\n') + '\n'
                    continue

                # Nếu dòng này CHƯA được sửa thủ công hay sửa tự động, cập nhật bản sửa mới
                existing_iss['modified'] = new_iss.get('modified', '')
                existing_iss['orig_html'] = new_iss.get('orig_html')
                existing_iss['mod_html'] = new_iss.get('mod_html')
                existing_iss['type'] = new_iss.get('type')
                existing_iss['category'] = new_iss.get('category')
                existing_iss['is_warning'] = new_iss.get('is_warning', False)
            else:
                self.issues_found.append(new_iss)
                existing_map[key] = new_iss

    def action_clear_table_and_free_ram(self):
        if self.is_ai_busy():
            QMessageBox.warning(self, "Đang Xử Lý", "⚠️ Tiến trình đang chạy, không thể xóa bảng lúc này!")
            return
        has_data = bool(getattr(self, 'issues_found', [])) or self.table.rowCount() > 0 or bool(getattr(self, 'files_data', {}))
        if not has_data:
            QMessageBox.information(self, "Thông Báo", "Bảng dữ liệu hiện đang trống, không có dữ liệu cần xóa.")
            return

        count = len(getattr(self, 'issues_found', []))
        reply = QMessageBox.question(
            self,
            "Xác Nhận Xóa Dữ Liệu Bảng & Giải Phóng RAM",
            f"Bảng hiện đang có {count} dòng kết quả quét.\n\n"
            "Bạn có chắc chắn muốn xóa toàn bộ dữ liệu trên bảng để giải phóng bộ nhớ (RAM)?\n\n"
            "• Bảng dữ liệu sẽ được làm trống hoàn toàn.\n"
            "• Bộ nhớ tạm nạp file sẽ được giải phóng khỏi RAM.\n"
            "• File truyện gốc trên máy tính KHÔNG bị ảnh hưởng.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.issues_found = []
        self.name_entities = []
        if hasattr(self, 'all_issues'):
            self.all_issues = []
        if hasattr(self, 'files_data'):
            self.files_data.clear()
        if hasattr(self, 'modified_files'):
            self.modified_files.clear()
        if hasattr(self, 'selected_issues_indices'):
            self.selected_issues_indices.clear()
        if hasattr(self, 'manually_edited_files'):
            self.manually_edited_files.clear()
        if hasattr(self, '_initial_orig_files_data'):
            self._initial_orig_files_data.clear()

        self.table.setRowCount(0)
        self.table.clearSelection()

        if hasattr(self, 'dual_editor_widget') and self.dual_editor_widget:
            try:
                self.dual_editor_widget.orig_edit.clear()
                self.dual_editor_widget.mod_edit.clear()
            except Exception:
                pass

        if hasattr(self, 'lbl_issue_count'):
            self.lbl_issue_count.setText("Tổng lỗi: 0")
        if hasattr(self, 'lbl_status'):
            self.lbl_status.setText("Đã xóa sạch dữ liệu bảng và giải phóng bộ nhớ RAM.")
        if hasattr(self, 'btn_load_more'):
            self.btn_load_more.setVisible(False)
        if hasattr(self, 'btn_load_all'):
            self.btn_load_all.setVisible(False)
        if hasattr(self, 'progress_bar'):
            self.progress_bar.setValue(0)

        self.btn_save.setEnabled(False)
        if hasattr(self, 'btn_auto_fix'):
            self.btn_auto_fix.setEnabled(False)
        self.btn_bulk_edit.setEnabled(False)
        self.btn_ignore.setEnabled(False)

        import gc
        gc.collect()

        QMessageBox.information(self, "Thành Công", "Đã xóa toàn bộ dữ liệu trên bảng và giải phóng RAM thành công!")

    def _disable_all_buttons(self):
        if not self._is_widget_alive():
            return
        try:
            self.btn_scan.setEnabled(False)
            self.btn_scan_ad.setEnabled(False)
            self.btn_save.setEnabled(False)
            if hasattr(self, 'btn_auto_fix'): self.btn_auto_fix.setEnabled(False)
            self.btn_bulk_edit.setEnabled(False)
            self.btn_ignore.setEnabled(False)
            self.combo_truyen.setEnabled(False)
            self.btn_select_files.setEnabled(False)
            if hasattr(self, 'btn_clear_table'): self.btn_clear_table.setEnabled(False)
            self.combo_filter.setEnabled(False)
            if hasattr(self, 'btn_xoa_ten_chuong'): self.btn_xoa_ten_chuong.setEnabled(False)
            if hasattr(self, 'btn_smart_bracket'): self.btn_smart_bracket.setEnabled(False)
            if hasattr(self, 'btn_convert_numbers'): self.btn_convert_numbers.setEnabled(False)
            if hasattr(self, 'btn_auto_clean_all'): self.btn_auto_clean_all.setEnabled(False)
            if hasattr(self, 'btn_scan_names'): self.btn_scan_names.setEnabled(False)
            if hasattr(self, 'btn_scan_convert'): self.btn_scan_convert.setEnabled(False)
            if hasattr(self, 'btn_ai_refine'): self.btn_ai_refine.setEnabled(False)
            if hasattr(self, 'btn_inspect_marked'): self.btn_inspect_marked.setEnabled(False)
            if hasattr(self, 'btn_sub_tools'): self.btn_sub_tools.setEnabled(False)
            if hasattr(self, 'btn_ai_power'): self.btn_ai_power.setEnabled(False)
            if hasattr(self, 'btn_ai_manage'): self.btn_ai_manage.setEnabled(False)
        except RuntimeError:
            pass

    def _restore_buttons_state(self):
        if not self._is_widget_alive():
            return
        if self.is_ai_busy():
            return
        try:
            self.combo_truyen.setEnabled(True)
            self.btn_select_files.setEnabled(True)
            if hasattr(self, 'btn_clear_table'): self.btn_clear_table.setEnabled(True)
            self.combo_filter.setEnabled(True)
            
            has_files = bool(getattr(self, 'selected_files', []))
            self.btn_scan.setEnabled(has_files)
            self.btn_scan_ad.setEnabled(has_files)
            if hasattr(self, 'btn_xoa_ten_chuong'): self.btn_xoa_ten_chuong.setEnabled(has_files)
            if hasattr(self, 'btn_smart_bracket'): self.btn_smart_bracket.setEnabled(has_files)
            if hasattr(self, 'btn_convert_numbers'): self.btn_convert_numbers.setEnabled(has_files)
            if hasattr(self, 'btn_auto_clean_all'): self.btn_auto_clean_all.setEnabled(has_files)
            if hasattr(self, 'btn_scan_names'): self.btn_scan_names.setEnabled(has_files)
            if hasattr(self, 'btn_scan_convert'): self.btn_scan_convert.setEnabled(has_files)
            if hasattr(self, 'btn_sub_tools'): self.btn_sub_tools.setEnabled(has_files)
            if hasattr(self, 'btn_ai_power'): self.btn_ai_power.setEnabled(True)
            if hasattr(self, 'btn_ai_manage'): self.btn_ai_manage.setEnabled(True)
            if hasattr(self, 'btn_ai_refine'): self.btn_ai_refine.setEnabled(has_files)
            if hasattr(self, 'btn_inspect_marked'): self.btn_inspect_marked.setEnabled(True)
            if hasattr(self, 'btn_auto_fix'): self.btn_auto_fix.setEnabled(len(self.table.selectionModel().selectedRows()) > 0)
                
            if getattr(self, 'issues_found', []) or getattr(self, 'manually_edited_files', set()):
                self.btn_save.setEnabled(True)
            else:
                self.btn_save.setEnabled(False)
                
            self.on_table_select()
        except RuntimeError:
            pass

    def _sync_initial_files_backup(self):
        # Tối ưu hóa: Thay thế copy.deepcopy chậm chạp bằng dict/list comprehension (nhanh gấp 100 lần)
        self._initial_orig_files_data = {k: list(v) for k, v in self.files_data.items()}
        if hasattr(self, 'manually_edited_files'):
            self.manually_edited_files.clear()
        else:
            self.manually_edited_files = set()

    def load_files_to_memory(self, progress_emit, status_emit):
        valid_files = [f for f in self.selected_files if os.path.exists(f)]
        if len(valid_files) != len(self.selected_files):
            self.selected_files = valid_files
            
        # Nếu bộ nhớ đã nạp đầy đủ các file thì không cần đọc lại từ ổ đĩa
        if self.files_data and len(self.files_data) == len(self.selected_files):
            status_emit("Dữ liệu truyện đã có sẵn trong bộ nhớ...")
            progress_emit(100)
            return

        self.files_data.clear()
        total_files = len(self.selected_files)
        for i, filepath in enumerate(self.selected_files):
            filename = os.path.basename(filepath)
            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    self.files_data[filepath] = f.readlines()
            except Exception as e:
                print(f"Lỗi đọc file {filepath}: {e}")
                continue
            
            if total_files > 0 and i % max(1, total_files // 20) == 0:
                progress_emit(int((i / total_files) * 100))
                status_emit(f"Đang đọc: {filename}")
        self._sync_initial_files_backup()

    def is_separator(self, text):
        clean_text = text.strip()
        if len(clean_text) < 5 or clean_text[0] not in _SEP_CHARS:
            return False
        return bool(_RE_SEPARATOR.fullmatch(clean_text))

    def get_all_issue_categories(self, text, original_text=None, modified_text=None):
        import unicodedata
        text = unicodedata.normalize('NFC', text)
        if self.is_separator(text): return None, [], False

        categories = []

        # 1. Tiêu đề chương
        if _RE_TITLE_PATTERN.search(text):
            categories.append("Tách/Xóa Tên Chương")

        # 2. PS / Watermark / Ghi chú tác giả / Quảng cáo banner
        if _RE_PS_OR_WM.search(text):
            categories.append("Quét PS / Quảng cáo lặp")

        is_warning = False
        if original_text is not None and modified_text is not None:
            len_orig = len(original_text)
            len_mod = len(modified_text)
            if len_orig >= 60 and not modified_text.strip():
                is_warning = True
            elif len_orig >= 50:
                if len_mod < len_orig * 0.35:
                    is_warning = True
                else:
                    if difflib.SequenceMatcher(None, original_text, modified_text).quick_ratio() < 0.35:
                        is_warning = True

        # 3. Ngoặc Chú thích
        if _RE_HAS_BRACKETS.search(text):
            categories.append("Ngoặc Chú thích")

        # 4. Số / Ngày giờ / Ký hiệu toán học
        if _RE_NUM_SYMBOLS.search(text) or self.convert_time_date_symbols(text) != text:
            categories.append("Chuẩn hóa Số / Ngày giờ / Ký hiệu")

        # 5. Chỉnh dấu bù chữ & Ngắt nghỉ
        if not categories or (original_text is not None and modified_text is not None and original_text != modified_text):
            categories.append("Chỉnh dấu bù chữ & Ngắt nghỉ")

        primary_cat = categories[0] if categories else "Chỉnh dấu bù chữ & Ngắt nghỉ"
        return primary_cat, categories, is_warning

    def categorize_issue(self, text, original_text=None, modified_text=None):
        primary_cat, _, is_warning = self.get_all_issue_categories(text, original_text=original_text, modified_text=modified_text)
        return primary_cat, is_warning

    def apply_cleaning_rules(self, text):
        import unicodedata
        text = unicodedata.normalize('NFC', text)
        text = text.replace('\u200b', ' ').replace('\ufeff', ' ').replace('\u00a0', ' ').replace('\u3000', ' ')
        if self.is_separator(text): return text.strip()

        # 1. Emoji & Kaomoji (Fast path)
        if HAS_EMOJI_LIB and any(ord(c) > 0x1F000 for c in text):
            text = emoji.replace_emoji(text, replace='')

        if '(' in text or 'Σ' in text:
            if not hasattr(self, '_compiled_kaomojis'):
                self._compiled_kaomojis = [(re.compile(p), r) for p, r in self.kaomoji_dict.items()]
            for re_pat, replacement in self._compiled_kaomojis:
                text = re_pat.sub(replacement, text)

        # 2. Xóa watermark scraper & PS
        text_lower = text.lower()
        has_bracket = any(c in _BRACKET_CHARS for c in text)
        if has_bracket:
            if _RE_AUTHOR_NOTE_FULL.fullmatch(text):
                return ""
            text = _RE_AUTHOR_NOTE_INLINE.sub('', text)

        if any(kw in text_lower for kw in ('ps', 'p/s', 'tác giả', 'ghi chú', 'chú thích', 'thông báo')):
            text = _RE_AUTHOR_NOTE_LINE.sub('', text)
            text = _RE_AUTHOR_NOTE_WORD.sub('', text)

        if any(kw in text_lower for kw in ('bạn đang đọc', 'người mua', 'đọc truyện', 'sangtacviet', 'tải ảnh', 'scan', 'đọc sách', 'vip', 'thời gian hoạt động', 'cầu', 'ủng hộ', 'đánh giá', 'nguồn')):
            text = _RE_WM_BAN_DANG_DOC.sub('', text)
            text = _RE_WM_NGUOI_MUA.sub('', text)
            text = _RE_WM_DOC_TRUYEN.sub('', text)
            text = _RE_WM_STV.sub('', text)
            text = _RE_WM_SCAN_ANH.sub('', text)
            text = _RE_WM_VIP.sub('', text)
            text = _RE_WM_TIME.sub('', text)
            text = _RE_WM_CAU.sub('', text)

        # 3. Chuyển đổi dấu câu toàn giác CJK sang ASCII (Fast path)
        if any(c in _CJK_CHARS for c in text):
            for k, v in _CJK_PUNCT.items():
                text = text.replace(k, v)

        # Chuẩn hóa thuộc tính bảng trạng thái: "; -> ":
        if ';' in text:
            text = _RE_ATTR_SEMICOLON_1.sub(r'\1: ', text)
            text = _RE_ATTR_SEMICOLON_2.sub(': ', text)

        # 4. Lọc ngoặc thông minh
        if self.is_xoa_ngoac and has_bracket:
            text, _ = clean_smart_brackets(text)

        # 5. Chuẩn hóa ngày giờ, số, toán học
        text = convert_time_date_symbols(text)

        # 6. Loại bỏ ký tự lạ
        text = _RE_CLEAN_NON_VIET.sub(' ', text)
        text = text.replace('_', ' ')
        text = _RE_CLEAN_STANDALONE_CHARS.sub('', text)

        # 7. Thu gọn dấu chấm lửng bị vỡ
        text = _RE_ELLIPSIS_SPACED.sub('...', text)
        text = _RE_DOUBLE_DOT.sub('...', text)
        text = text.replace('…', '...')
        text = _RE_TRAILING_DOT_AFTER_NUM.sub('', text)
        text = _RE_MULTI_PUNCT.sub(r'\1', text)
        text = text.replace('?!', '?').replace('!?', '!')

        # 8. Dọn dẹp ngoặc rỗng và ngoặc mồ côi
        if has_bracket:
            text = _RE_EMPTY_BRACKET.sub('', text)
            text = _RE_OPEN_BRACKET_END.sub('', text)
            text = _RE_CLOSE_BRACKET_START.sub('', text)

        # 9. Xóa khoảng trắng trước dấu câu & sau dấu câu
        text = _RE_SPACE_BEFORE_PUNCT.sub(r'\1', text)
        text = _RE_SPACE_AFTER_PUNCT.sub(r'\1 ', text)
        text = _RE_ELLIPSIS_SPACE.sub('... ', text)

        # 10. Lời thoại ngoặc kép
        text = _RE_QUOTES.sub('"', text)
        text = _RE_MULTI_QUOTES.sub('"', text)
        text = _RE_INSIDE_QUOTES.sub(r'"\1"', text)
        text = _RE_QUOTE_SPACE_AFTER.sub(r'"\1" ', text)

        # 11. Khoảng trắng thừa
        text = _RE_MULTIPLE_SPACES.sub(' ', text).strip()
        
        # Bổ sung dấu chấm kết câu nếu dòng kể chuyện không có dấu
        if len(text) > 15 and not _RE_END_SENTENCE_CHECK.search(text):
            if not _RE_CHAP_START_CHECK.match(text):
                text += '.'

        if _RE_PUNCT_ONLY_LINE.fullmatch(text):
            return ""
        return text.strip()

        # 1. Emoji & Kaomoji
        if HAS_EMOJI_LIB and emoji.emoji_count(text) > 0:
            text = emoji.replace_emoji(text, replace='')

        for pattern, replacement in self.kaomoji_dict.items():
            text = re.sub(pattern, replacement, text)

        # 2. Xóa các watermark scraper cố định & PS (kể cả trong ngoặc)
        author_note_inside = (
            r'ps|p\/s|lời\s*tác\s*giả|tác\s*giả|chú\s*thích|chú\s*:|ghi\s*chú|thông\s*báo|'
            r'lão\s*sáu|phun\s*nhẹ|đại\s*não|biến\s*gả|kho\s*chứa\s*đồ|chớ\s*vào|nhắc\s*nhở|dặn\s*dò|'
            r'cầu\s*(?:hoa|phiếu|tiểu\s*lễ|buff|đánh\s*giá|nguyệt\s*phiếu)|ủng\s*hộ\s*tác\s*giả'
        )
        # Xóa cả dòng nếu cả dòng là ngoặc chứa chú thích
        if re.fullmatch(r'^\s*[\(\{（【\[].*?(?:' + author_note_inside + r').*?[\)\}）】\]]\s*$', text, re.IGNORECASE):
            return ""

        # Xóa cụm ngoặc chứa PS / ghi chú trong câu
        text = re.sub(r'(?i)[\(\{（【\[]\s*(?:' + author_note_inside + r').*?[\)\}）】\]]', '', text)

        # Xóa PS dạng dòng
        text = re.sub(r'(?i)^\s*(?:ps|p\/s|lời\s*tác\s*giả|tác\s*giả\s*(?:có\s*lời|nói|nhắc|tự\s*thuật)|ghi\s*chú|chú\s*thích|thông\s*báo)\s*[:：\-].*$', '', text)
        text = re.sub(r'(?i)\b(?:ps|p\/s)\s*[:：\-].*$', '', text)

        # Xóa watermark scraper & quảng cáo banner cố định
        text = re.sub(r'(?i)^\s*@?Bạn đang đọc(?: bản lưu trong hệ thống)?.*$', '', text)
        text = re.sub(r'(?i)^\s*Người mua\s*[:：].*$', '', text)
        text = re.sub(r'(?i)^\s*(?:Đọc\s*(?:truyện\s*)?tại|nguồn\s*[:：]?)\s*.*$', '', text)
        text = re.sub(r'(?i)^.*sangtacviet(?:\.tk|\.pro|\.com|\.vip|\.org|\.net|\b).*$', '', text)
        text = re.sub(r'(?i)^\s*(?:Tải\s*ảnh|Scan)\s*[:：].*$|^.*Tải\s*ảnh\s*[:：].*Scan\s*[:：].*$', '', text)
        text = re.sub(r'(?i)^\s*(?:.*đọc\s*sách[!！]|.*(?:Mạo\s*xưng|nạp)\s*\d+.*tặng\s*\d+.*(?:VIP|vé\s*điểm)|.*VIP\s*vé\s*điểm[!！]?).*$', '', text)
        text = re.sub(r'(?i)^\s*[\(\{（【\[]?\s*Thời\s*gian\s*hoạt\s*động\s*[:：].*$', '', text)
        text = re.sub(r'(?i)^\s*(?:Cầu nguyệt phiếu|Cầu hoa tươi|Cầu buff|Ủng hộ tác giả|Đánh giá 5 sao).*$', '', text)

        # 3. Chuyển đổi dấu câu toàn giác CJK sang ASCII
        cjk_punct = {
            '，': ', ', '。': '. ', '！': '! ', '？': '? ',
            '：': ': ', '；': '; ', '（': ' (', '）': ') ',
            '【': ' "', '】': '" ', '《': ' "', '》': '" ',
            '「': ' "', '」': '" ', '『': ' "', '』': '" ',
            '〔': ' (', '〕': ') ', '──': ', ', '——': ', ', '……': '... '
        }
        for k, v in cjk_punct.items():
            text = text.replace(k, v)

        # Chuẩn hóa thuộc tính bảng trạng thái: "; -> ":
        text = re.sub(r'([\"\'”’]);\s*', r'\1: ', text)
        text = re.sub(r'(?<=\w);\s*(?=\d|không|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)', ': ', text)

        # 4. Lọc ngoặc thông minh
        if self.is_xoa_ngoac:
            text, _ = clean_smart_brackets(text)

        # 5. Chuẩn hóa ngày giờ, số, toán học
        text = convert_time_date_symbols(text)

        # 6. Loại bỏ ký tự lạ không thuộc bảng chữ cái tiếng Việt và dấu thông dụng
        text = re.sub(r'[^\w\s\.,!\?"\'\-:;—–…\(\)\[\]\{\}«»“”‘’\/\\%+=<>@#$*&^~`|]', ' ', text)
        text = text.replace('_', ' ')
        text = re.sub(r'\b[oOwQvTpxX]\b', '', text)

        # 7. Thu gọn dấu chấm lửng bị vỡ (. .., . . ., ...) và dấu hỏi than
        text = re.sub(r'(?:\.\s*){2,}\.', '...', text)
        text = re.sub(r'(?<!\.)\.\.(?!\.)', '...', text)
        text = text.replace('…', '...')
        text = re.sub(r'(?<=\d)\.\s*$', '', text) # Xóa dấu chấm thừa sau số ở cuối dòng
        text = re.sub(r'([?!])\s*(?:\1\s*)+', r'\1', text)
        text = text.replace('?!', '?').replace('!?', '!')

        # 8. Dọn dẹp ngoặc rỗng và ngoặc mồ côi
        text = re.sub(r'[\(\{（【\[]\s*[\)\}）】\]]', '', text)
        text = re.sub(r'\s*[\(\{（【\[]\s*$', '', text)
        text = re.sub(r'^\s*[\)\}）】\]]\s*', '', text)

        # 9. Xóa khoảng trắng trước dấu câu & đảm bảo khoảng trắng sau dấu câu (Bảo vệ dấu ...)
        text = re.sub(r'\s+([.,!?:;])', r'\1', text)
        text = re.sub(r'(?<!\.)([,.:;?!])(?=[^\s\d"\'”’\]\).])', r'\1 ', text)
        text = re.sub(r'\.{3,}\s*', '... ', text)

        # 10. Lời thoại ngoặc kép (chỉ thu gọn khoảng trắng thừa bên trong cặp ngoặc kép)
        text = re.sub(r'[“”«»]', '"', text)
        text = re.sub(r'""+', '"', text)
        text = re.sub(r'"\s*([^"]*?)\s*"', r'"\1"', text)
        text = re.sub(r'"([^"]*)"(?=[a-zA-Z0-9\u00C0-\u1EF9])', r'"\1" ', text)

        # 11. Khoảng trắng thừa
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Bổ sung dấu chấm kết câu nếu dòng kể chuyện không có dấu
        if len(text) > 15 and not re.search(r'[.!?:;…"\'”’\)\]\}]$', text):
            if not re.match(r'^(?:#ch:|#vol:|Chương|Hồi|Quyển|Tập|\d+)', text, re.IGNORECASE):
                text += '.'

        # Nếu dòng chỉ chứa dấu câu, ngoặc, ký tự đặc biệt -> làm trống hoàn toàn
        if re.fullmatch(r'[\s"\'\.,!\?\-:\(\)\[\]\{\}«»“”‘’\/\\%+=<>@#$*&^~`|—–…]+', text):
            return ""
        return text.strip()

    # ==========================================
    # TÌM KIẾM TÙY CHỈNH & QUÉT TOÀN BỘ LỖI
    # ==========================================
    def action_tim_kiem(self):
        query = self.entry_find.text().strip()
        if not query:
            QMessageBox.warning(self, "Lỗi", "Vui lòng nhập từ khóa tìm kiếm!")
            return
            
        if not getattr(self, 'selected_files', []):
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn thư mục truyện hoặc file trước!")
            return

        replace_val = self.entry_replace.text()
        delete_line = self.chk_xoa_ca_dong.isChecked()

        self._disable_all_buttons()
        def task(progress_emit, status_emit):
            status_emit(f"Đang tìm kiếm: '{query}'...")
            if not self.files_data:
                self.load_files_to_memory(progress_emit, status_emit)

            found_issues = []
            pattern = re.compile(re.escape(query), re.IGNORECASE)
            total_files = len(self.files_data)

            for file_idx, (filepath, lines) in enumerate(self.files_data.items()):
                filename = os.path.basename(filepath)
                for idx, line in enumerate(lines):
                    original = line.strip('\n')
                    if pattern.search(original):
                        if delete_line:
                            modified = ""
                            issue_type = "⚠️ Cần duyệt (Thay đổi lớn)" if len(original) >= 50 else "Tìm kiếm tùy chỉnh"
                        else:
                            modified = pattern.sub(replace_val, original)
                            issue_type = "Tìm kiếm tùy chỉnh"

                        _, all_cats, _ = self.get_all_issue_categories(original, original_text=original, modified_text=modified)
                        if "Tìm kiếm tùy chỉnh" not in all_cats:
                            all_cats.insert(0, "Tìm kiếm tùy chỉnh")
                        found_issues.append({
                            'id': f"{filename}_{idx}",
                            'filepath': filepath,
                            'filename': filename,
                            'line_idx': idx,
                            'original': original,
                            'modified': modified,
                            'category': "Tìm kiếm tùy chỉnh",
                            'orig_category': "Tìm kiếm tùy chỉnh",
                            'categories': all_cats,
                            'is_warning': (issue_type == "⚠️ Cần duyệt (Thay đổi lớn)"),
                            'type': issue_type,
                            'orig_html': None,
                            'mod_html': None
                        })
                    if idx % 300 == 0:
                        import time
                        time.sleep(0.0005)
                progress_emit(int(((file_idx + 1) / max(1, total_files)) * 100))
            return found_issues

        self.worker = WorkerThread(task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(lambda issues: self._on_tim_kiem_done(issues, query))
        self.worker.start()

    def _on_tim_kiem_done(self, issues, query):
        self._restore_buttons_state()
        if not issues:
            QMessageBox.information(self, "Kết quả", f"Không tìm thấy dòng nào chứa: '{query}'")
            return

        self.sync_and_merge_issues(issues)
        idx = self.combo_filter.findText("Tìm kiếm tùy chỉnh")
        if idx >= 0:
            self.combo_filter.setCurrentIndex(idx)
        else:
            self.combo_filter.setCurrentIndex(0)
            
        self.refresh_table()
        self.btn_save.setEnabled(True)
        QMessageBox.information(self, "Tìm thấy", f"Đã tìm thấy {len(self.issues_found)} dòng khớp với '{query}'.")

    def scan_errors(self):
        """Giờ chuyển hướng sang scan_auto_clean_all cho đồng bộ"""
        self.scan_auto_clean_all()

def _scan_native_safe_aio(files_data, scan_type, progress_emit=None, status_emit=None):
    try:
        import sys, os
        base_dir = os.path.dirname(os.path.abspath(__file__))
        for cand in [
            os.path.join(os.path.dirname(base_dir), "AudioTY_Workspace_C++", "core"),
            os.path.join(os.path.dirname(base_dir), "AudioTY_Workspace", "core"),
            os.path.join(base_dir, "core"),
        ]:
            if os.path.isdir(cand) and cand not in sys.path:
                sys.path.insert(0, cand)
        import audioyt_core_rs
        if hasattr(audioyt_core_rs, "scan_text_issues_native"):
            if status_emit:
                status_emit(f"🚀 Đang quét siêu tốc bằng Rust Engine (Rayon): {scan_type}...")
            res = audioyt_core_rs.scan_text_issues_native(files_data, scan_type)
            if progress_emit:
                progress_emit(100)
            return res
    except Exception:
        pass
    return None


    # ==========================================
    # 1. NÂNG CẤP: XÓA BỎ TÊN CHƯƠNG (BẢN XEM TRƯỚC DEMO TRỰC TIẾP)
    # ==========================================
    def action_xoa_ten_chuong(self):
        if not getattr(self, 'selected_files', []): 
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file/thư mục truyện!")
            return

        if not self._confirm_rescan("Xóa Tên Chương"):
            return

        self._disable_all_buttons()
        def task(progress_emit, status_emit):
            status_emit("Đang quét tiêu đề chương...")
            if not self.files_data:
                self.load_files_to_memory(progress_emit, status_emit)

            native_res = _scan_native_safe_aio(self.files_data, "title", progress_emit, status_emit)
            if native_res is not None:
                return native_res

            new_issues = []
            total_files = len(self.files_data)

            for file_idx, (filepath, lines) in enumerate(self.files_data.items()):
                filename = os.path.basename(filepath)
                status_emit(f"Đang quét tiêu đề chương: {filename}")
                for idx, line in enumerate(lines):
                    original = line.strip('\n')
                    if not original or self.is_separator(original): continue
                    if _RE_TITLE_PATTERN.match(original):
                        escaped_orig = original.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                        _, all_cats, _ = self.get_all_issue_categories(original, original_text=original, modified_text='')
                        if "Tách/Xóa Tên Chương" not in all_cats:
                            all_cats.insert(0, "Tách/Xóa Tên Chương")
                        new_issues.append({
                            'id': f"{filename}_{idx}",
                            'filepath': filepath,
                            'filename': filename,
                            'line_idx': idx,
                            'original': original,
                            'modified': '',
                            'category': "Tách/Xóa Tên Chương",
                            'orig_category': "Tách/Xóa Tên Chương",
                            'categories': all_cats,
                            'is_warning': False,
                            'type': "Tách/Xóa Tên Chương",
                            'orig_html': f"<span style='background-color: #C62828; color: #FFFFFF;'>{escaped_orig}</span>",
                            'mod_html': "<span style='color: #888888; font-style: italic;'>[Đã xóa dòng tiêu đề chương]</span>"
                        })
                    if idx % 300 == 0:
                        import time
                        time.sleep(0.0005)
                progress_emit(int(((file_idx + 1) / max(1, total_files)) * 100))
            return new_issues

        self.worker = WorkerThread(task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(self._on_xoa_ten_chuong_done)
        self.worker.start()

    def _on_xoa_ten_chuong_done(self, new_issues):
        self._restore_buttons_state()
        if not new_issues:
            QMessageBox.information(self, "Kết quả", "Không tìm thấy dòng tiêu đề chương nào trong truyện.")
            return

        self.sync_and_merge_issues(new_issues)
        idx = self.combo_filter.findText("Tách/Xóa Tên Chương")
        if idx >= 0:
            self.combo_filter.setCurrentIndex(idx)
        self.refresh_table()
        self.btn_save.setEnabled(True)

        QMessageBox.information(
            self,
            "Bản Xem Trước Xóa Tên Chương",
            f"Đã phát hiện và tạo bản DEMO xem trước cho {len(new_issues)} dòng tên chương!\n\n"
            "• Cột 'Bản Sửa' đã hiển thị trạng thái '[Đã xóa dòng tiêu đề chương]'.\n"
            "• Bạn có thể kiểm tra danh sách bên dưới hoặc bấm 'Xem Toàn Văn Song Song'.\n"
            "• Khi ưng ý, nhấn '💾 Xác nhận & Lưu File' để xóa thực tế."
        )

    # ==========================================
    # 2. NÂNG CẤP: QUÉT PS & RÁC LẶP LIÊN CHƯƠNG (CROSS-CHAPTER REPEATS)
    # ==========================================
    def scan_ps_and_repeats(self):
        if not getattr(self, 'selected_files', []):
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file/thư mục truyện!")
            return

        if not self._confirm_rescan("Quét PS & Rác Lặp Liên Chương"):
            return

        self._disable_all_buttons()

        def task(progress_emit, status_emit):
            status_emit("Đang tải file vào bộ nhớ...")
            self.load_files_to_memory(progress_emit, status_emit)

            native_res = _scan_native_safe_aio(self.files_data, "ps_rac", progress_emit, status_emit)
            if native_res is not None:
                return native_res

            issues = []
            total_files = len(self.files_data)
            progress_emit(0)

            from collections import defaultdict
            line_file_map = defaultdict(set)
            
            watermark_pattern = _RE_PS_OR_WM
            common_story_transitions = {
                'sau đó', 'cuối cùng', 'một lát sau', 'chết', 'đông hải', 'lúc này', 'ngày hôm sau', 
                'sáng sớm', 'nửa tháng sau', 'mấy ngày sau', 'thời gian thấm thoát', 'chớp mắt',
                'sau một hồi', 'đồng thời', 'ngay sau đó', 'thế nhưng'
            }

            def is_dialogue_or_narrative(text):
                t = text.strip()
                if not t: return True
                if t[0] in '\"“‘\'「『' or t[-1] in '\"”’\'」』':
                    return True
                if '“' in t or '”' in t or '"' in t:
                    return True
                norm = _RE_MULTIPLE_SPACES.sub(' ', re.sub(r'[.,!?:;\-\s]+', ' ', t)).strip().lower()
                if norm in common_story_transitions:
                    return True
                return False

            for filepath, lines in self.files_data.items():
                for idx, line in enumerate(lines):
                    clean_l = line.strip()
                    if not clean_l or len(clean_l) < 15 or self.is_separator(clean_l):
                        continue
                    if idx < 5 or idx >= len(lines) - 10:
                        if not is_dialogue_or_narrative(clean_l):
                            line_file_map[clean_l].add(filepath)

            total_file_count = len(self.files_data)
            repeated_lines = set()
            for l, files in line_file_map.items():
                file_count = len(files)
                if watermark_pattern.search(l) or l.startswith('@'):
                    repeated_lines.add(l)
                elif file_count >= max(5, int(total_file_count * 0.3)) and len(l) >= 20:
                    repeated_lines.add(l)

            ps_pattern = re.compile(
                r'(?i)(?:^\s*[\(\{（【\[]?\s*(?:ps|p\/s|lời\s*(?:của\s*)?tác\s*giả|tác\s*giả\s*(?:có\s*lời|nhắc\s*nhở|nói|tự\s*thuật)?|ghi\s*chú|chú\s*thích\s*tác\s*giả|thông\s*báo)\s*[:：\-]|^\s*[\(\{（【\[].*?(?:ps|p\/s|lời\s*tác\s*giả|lão\s*sáu|phun\s*nhẹ|đại\s*não|biến\s*gả|kho\s*chứa\s*đồ|chớ\s*vào).*?[\)\}）】\]]\s*$)',
                re.IGNORECASE
            )

            for file_idx, (filepath, lines) in enumerate(self.files_data.items()):
                filename = os.path.basename(filepath)
                status_emit(f"Đang quét PS & Rác lặp: {filename}")
                total_lines = len(lines)
                i = 0
                while i < total_lines:
                    line = lines[i]
                    stripped = line.strip()

                    # 1. Phát hiện khối PS
                    if ps_pattern.search(stripped):
                        ps_start = i
                        ps_end = None
                        for j in range(ps_start + 1, min(ps_start + 30, total_lines)):
                            if self.is_separator(lines[j]):
                                ps_end = j
                                break
                        if ps_end is None:
                            ps_end = min(ps_start + 10, total_lines - 1)

                        for k in range(ps_start, ps_end + 1):
                            original = lines[k].strip('\n')
                            escaped_orig = original.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                            _, all_cats, _ = self.get_all_issue_categories(original, original_text=original, modified_text='')
                            if "Quét PS / Quảng cáo lặp" not in all_cats:
                                all_cats.insert(0, "Quét PS / Quảng cáo lặp")
                            issues.append({
                                'id': f"{filename}_{k}",
                                'filepath': filepath,
                                'filename': filename,
                                'line_idx': k,
                                'original': original,
                                'modified': '',
                                'category': "Quét PS / Quảng cáo lặp",
                                'orig_category': "Quét PS / Quảng cáo lặp",
                                'categories': all_cats,
                                'is_warning': False,
                                'type': "Quét PS / Quảng cáo lặp",
                                'orig_html': f"<span style='background-color: #C62828; color: #FFFFFF;'>{escaped_orig}</span>",
                                'mod_html': "<span style='color: #888888; font-style: italic;'>[Đã xóa dòng PS / quảng cáo]</span>"
                            })
                        i = ps_end + 1
                        continue

                    # 2. Phát hiện Watermark cố định
                    is_watermark = bool(watermark_pattern.search(stripped)) or stripped.startswith('@')
                    
                    # 3. Rác lặp liên chương (chỉ ở 5 dòng đầu / 10 dòng cuối)
                    is_repeat = (stripped in repeated_lines and (i < 5 or i >= total_lines - 10))

                    if is_watermark or is_repeat:
                        original = line.strip('\n')
                        escaped_orig = original.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                        _, all_cats, _ = self.get_all_issue_categories(original, original_text=original, modified_text='')
                        if "Quét PS / Quảng cáo lặp" not in all_cats:
                            all_cats.insert(0, "Quét PS / Quảng cáo lặp")
                        issues.append({
                            'id': f"{filename}_{i}",
                            'filepath': filepath,
                            'filename': filename,
                            'line_idx': i,
                            'original': original,
                            'modified': '',
                            'category': "Quét PS / Quảng cáo lặp",
                            'orig_category': "Quét PS / Quảng cáo lặp",
                            'categories': all_cats,
                            'is_warning': False,
                            'type': "Quét PS / Quảng cáo lặp",
                            'orig_html': f"<span style='background-color: #C62828; color: #FFFFFF;'>{escaped_orig}</span>",
                            'mod_html': "<span style='color: #888888; font-style: italic;'>[Đã xóa dòng PS / quảng cáo]</span>"
                        })

                    i += 1
                    if i % 300 == 0:
                        import time
                        time.sleep(0.0005)

                progress_emit(int(((file_idx + 1) / max(1, total_files)) * 100))

            return issues

        self.worker = WorkerThread(task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(self._on_scan_ad_done)
        self.worker.start()

    def _on_scan_ad_done(self, issues):
        if not self._is_widget_alive():
            return
        if target_filter == "Tất cả":
            self._step2_completed = True
        try:
            if issues is not None:
                self.sync_and_merge_issues(issues)
                self._restore_buttons_state()
                idx = self.combo_filter.findText("Quét PS / Quảng cáo lặp")
                if idx >= 0: self.combo_filter.setCurrentIndex(idx)
                self.refresh_table()
                QMessageBox.information(self, "Quét Xong", f"Đã phát hiện và tạo bản xem trước cho {len(self.issues_found)} dòng PS, Watermark và Rác lặp liên chương.")
        except RuntimeError:
            pass

    # ==========================================
    # 3. NÂNG CẤP: QUÉT & LỌC NGOẶC CHÚ THÍCH THÔNG MINH
    # ==========================================
    def scan_smart_brackets(self):
        if not getattr(self, 'selected_files', []):
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file/thư mục truyện!")
            return
        if not self._confirm_rescan("Quét & Lọc Ngoặc Chú Thích"):
            return
        self._disable_all_buttons()

        def task(progress_emit, status_emit):
            self.load_files_to_memory(progress_emit, status_emit)

            native_res = _scan_native_safe_aio(self.files_data, "so_ngay_gio", progress_emit, status_emit)
            if native_res is not None:
                return native_res

            issues = []
            total_files = len(self.files_data)
            for file_idx, (filepath, lines) in enumerate(self.files_data.items()):
                filename = os.path.basename(filepath)
                status_emit(f"Đang quét ngoặc: {filename}")
                for idx, line in enumerate(lines):
                    original = line.strip('\n')
                    if not original or self.is_separator(original): continue
                    if _RE_CHAP_HEADER_SKIP.match(original):
                        continue
                    
                    cleaned, cat = clean_smart_brackets(original)
                    if cleaned != original:
                        is_warn = (len(original) >= 50 and not cleaned)
                        disp_type = "⚠️ [Cần duyệt] Ngoặc Chú thích" if is_warn else "Ngoặc Chú thích"
                        _, all_cats, _ = self.get_all_issue_categories(original, original_text=original, modified_text=cleaned)
                        if "Ngoặc Chú thích" not in all_cats:
                            all_cats.append("Ngoặc Chú thích")
                        issues.append({
                            'id': f"{filename}_{idx}", 'filepath': filepath, 'filename': filename,
                            'line_idx': idx, 'original': original, 'modified': cleaned,
                            'category': "Ngoặc Chú thích",
                            'orig_category': "Ngoặc Chú thích",
                            'categories': all_cats,
                            'is_warning': is_warn,
                            'type': disp_type,
                            'orig_html': None,
                            'mod_html': None
                        })
                    if idx % 300 == 0:
                        import time
                        time.sleep(0.0005)
                progress_emit(int(((file_idx + 1) / max(1, total_files)) * 100))
            return issues

        self.worker = WorkerThread(task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(lambda issues: self._on_generic_scan_done(issues, "Ngoặc Chú thích"))
        self.worker.start()

    # ==========================================
    # 4. NÂNG CẤP: QUÉT & CHUẨN HÓA SỐ, NGÀY GIỜ, KÝ HIỆU
    # ==========================================
    def scan_convert_numbers(self):
        if not getattr(self, 'selected_files', []):
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file/thư mục truyện!")
            return
        if not self._confirm_rescan("Chuẩn Hóa Số & Ngày Giờ"):
            return
        self._disable_all_buttons()

        def task(progress_emit, status_emit):
            self.load_files_to_memory(progress_emit, status_emit)

            native_res = _scan_native_safe_aio(self.files_data, "so_ngay_gio", progress_emit, status_emit)
            if native_res is not None:
                return native_res

            issues = []
            total_files = len(self.files_data)
            for file_idx, (filepath, lines) in enumerate(self.files_data.items()):
                filename = os.path.basename(filepath)
                status_emit(f"Đang chuẩn hóa số: {filename}")
                for idx, line in enumerate(lines):
                    original = line.strip('\n')
                    if not original or self.is_separator(original): continue
                    if _RE_CHAP_HEADER_SKIP.match(original):
                        continue
                    
                    converted = convert_time_date_symbols(original)
                    if converted != original:
                        _, all_cats, _ = self.get_all_issue_categories(original, original_text=original, modified_text=converted)
                        if "Chuẩn hóa Số / Ngày giờ / Ký hiệu" not in all_cats:
                            all_cats.append("Chuẩn hóa Số / Ngày giờ / Ký hiệu")
                        issues.append({
                            'id': f"{filename}_{idx}", 'filepath': filepath, 'filename': filename,
                            'line_idx': idx, 'original': original, 'modified': converted,
                            'category': "Chuẩn hóa Số / Ngày giờ / Ký hiệu",
                            'orig_category': "Chuẩn hóa Số / Ngày giờ / Ký hiệu",
                            'categories': all_cats,
                            'is_warning': False,
                            'type': "Chuẩn hóa Số / Ngày giờ / Ký hiệu",
                            'orig_html': None,
                            'mod_html': None
                        })
                    if idx % 300 == 0:
                        import time
                        time.sleep(0.0005)
                progress_emit(int(((file_idx + 1) / max(1, total_files)) * 100))
            return issues

        self.worker = WorkerThread(task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(lambda issues: self._on_generic_scan_done(issues, "Chuẩn hóa Số / Ngày giờ / Ký hiệu"))
        self.worker.start()

    # ==========================================
    # 5. NÂNG CẤP: TỰ ĐỘNG LÀM SẠCH PIPER TTS TỔNG THỂ (1-CLICK)
    # ==========================================
    def scan_auto_clean_all(self):
        if not getattr(self, 'selected_files', []):
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file/thư mục truyện!")
            return
        if not self._confirm_rescan("Tự Động Làm Sạch Piper TTS"):
            return
        self._disable_all_buttons()

        def task(progress_emit, status_emit):
            status_emit("Đang nạp và phân tích toàn bộ dữ liệu...")
            self.load_files_to_memory(progress_emit, status_emit)
            issues = []
            total_files = len(self.files_data)

            # Phát hiện câu lặp liên chương (bảo vệ tuyệt đối lời thoại)
            from collections import defaultdict
            line_file_map = defaultdict(set)
            watermark_re = _RE_PS_OR_WM
            common_story_transitions = {
                'sau đó', 'cuối cùng', 'một lát sau', 'chết', 'đông hải', 'lúc này', 'ngày hôm sau', 
                'sáng sớm', 'nửa tháng sau', 'mấy ngày sau', 'thời gian thấm thoát', 'chớp mắt',
                'sau một hồi', 'đồng thời', 'ngay sau đó', 'thế nhưng'
            }

            def is_dialogue_or_narrative(text):
                t = text.strip()
                if not t: return True
                if t[0] in '\"“‘\'「『' or t[-1] in '\"”’\'」』':
                    return True
                if '“' in t or '”' in t or '"' in t:
                    return True
                norm = _RE_MULTIPLE_SPACES.sub(' ', re.sub(r'[.,!?:;\-\s]+', ' ', t)).strip().lower()
                if norm in common_story_transitions:
                    return True
                return False

            for filepath, lines in self.files_data.items():
                for idx, line in enumerate(lines):
                    clean_l = line.strip()
                    if clean_l and len(clean_l) >= 15 and not self.is_separator(clean_l):
                        if idx < 5 or idx >= len(lines) - 10:
                            if not is_dialogue_or_narrative(clean_l):
                                line_file_map[clean_l].add(filepath)

            total_file_count = len(self.files_data)
            repeated_lines = set()
            for l, files in line_file_map.items():
                fc = len(files)
                if watermark_re.search(l) or l.startswith('@'):
                    repeated_lines.add(l)
                elif fc >= max(5, int(total_file_count * 0.3)) and len(l) >= 20:
                    repeated_lines.add(l)

            ps_pattern = re.compile(
                r'(?i)(?:^\s*[\(\{（【\[]?\s*(?:ps|p\/s|lời\s*(?:của\s*)?tác\s*giả|tác\s*giả\s*(?:có\s*lời|nhắc\s*nhở|nói|tự\s*thuật)?|ghi\s*chú|chú\s*thích\s*tác\s*giả|thông\s*báo)\s*[:：\-]|^\s*[\(\{（【\[].*?(?:ps|p\/s|lời\s*tác\s*giả|lão\s*sáu|phun\s*nhẹ|đại\s*não|biến\s*gả|kho\s*chứa\s*đồ|chớ\s*vào).*?[\)\}）】\]]\s*$)',
                re.IGNORECASE
            )
            title_pattern = _RE_TITLE_PATTERN

            for file_idx, (filepath, lines) in enumerate(self.files_data.items()):
                filename = os.path.basename(filepath)
                status_emit(f"Đang làm sạch Piper TTS: {filename}")
                for idx, line in enumerate(lines):
                    original = line.strip('\n')
                    if not original or self.is_separator(original): continue
                    if _RE_CHAP_HEADER_SKIP.match(original):
                        continue

                    # 1. Tiêu đề chương
                    if title_pattern.match(original):
                        escaped_orig = original.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                        _, all_cats, _ = self.get_all_issue_categories(original, original_text=original, modified_text='')
                        if "Tách/Xóa Tên Chương" not in all_cats:
                            all_cats.insert(0, "Tách/Xóa Tên Chương")
                        issues.append({
                            'id': f"{filename}_{idx}", 'filepath': filepath, 'filename': filename,
                            'line_idx': idx, 'original': original, 'modified': '',
                            'category': "Tách/Xóa Tên Chương",
                            'orig_category': "Tách/Xóa Tên Chương",
                            'categories': all_cats,
                            'is_warning': False,
                            'type': "Tách/Xóa Tên Chương",
                            'orig_html': f"<span style='background-color: #C62828; color: #FFFFFF;'>{escaped_orig}</span>",
                            'mod_html': "<span style='color: #888888; font-style: italic;'>[Đã xóa dòng tiêu đề chương]</span>"
                        })
                        continue

                    # 2. Xóa PS / Watermark / Rác lặp
                    is_ps = bool(ps_pattern.search(original))
                    is_wm = bool(watermark_re.search(original)) or original.strip().startswith('@')
                    is_repeat = (original.strip() in repeated_lines and (idx < 5 or idx >= len(lines) - 10))
                    if is_ps or is_wm or is_repeat:
                        escaped_orig = original.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                        _, all_cats, _ = self.get_all_issue_categories(original, original_text=original, modified_text='')
                        if "Quét PS / Quảng cáo lặp" not in all_cats:
                            all_cats.insert(0, "Quét PS / Quảng cáo lặp")
                        issues.append({
                            'id': f"{filename}_{idx}", 'filepath': filepath, 'filename': filename,
                            'line_idx': idx, 'original': original, 'modified': '',
                            'category': "Quét PS / Quảng cáo lặp",
                            'orig_category': "Quét PS / Quảng cáo lặp",
                            'categories': all_cats,
                            'is_warning': False,
                            'type': "Quét PS / Quảng cáo lặp",
                            'orig_html': f"<span style='background-color: #C62828; color: #FFFFFF;'>{escaped_orig}</span>",
                            'mod_html': "<span style='color: #888888; font-style: italic;'>[Đã xóa dòng PS / quảng cáo]</span>"
                        })
                        continue

                    # 3. Áp dụng bộ quy tắc làm sạch tổng hợp
                    cleaned = self.apply_cleaning_rules(original)
                    if cleaned != original:
                        primary_cat, all_cats, is_warn = self.get_all_issue_categories(original, original_text=original, modified_text=cleaned)
                        disp_type = f"⚠️ [Cần duyệt] {primary_cat}" if is_warn else primary_cat
                        # Tối ưu hóa: Trì hoãn tính get_diff_html khi quét để tiết kiệm 50% CPU
                        issues.append({
                            'id': f"{filename}_{idx}", 'filepath': filepath, 'filename': filename,
                            'line_idx': idx, 'original': original, 'modified': cleaned,
                            'category': primary_cat,
                            'orig_category': primary_cat,
                            'categories': all_cats,
                            'is_warning': is_warn,
                            'type': disp_type,
                            'orig_html': None,
                            'mod_html': None
                        })

                    if idx % 300 == 0:
                        import time
                        time.sleep(0.0005)

                progress_emit(int(((file_idx + 1) / max(1, total_files)) * 100))
            return issues

        self.worker = WorkerThread(task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(lambda issues: self._on_generic_scan_done(issues, "Tất cả"))
        self.worker.start()

    def _on_generic_scan_done(self, issues, target_filter="Tất cả"):
        if not self._is_widget_alive():
            return
        if target_filter == "Tất cả":
            self._step2_completed = True
        try:
            if issues is not None:
                # Đảm bảo danh sách lỗi quét thường sạch 100%, không chứa tên riêng
                if hasattr(self, "issues_found"):
                    self.issues_found = [iss for iss in self.issues_found if not iss.get("is_name_entity")]
                self.sync_and_merge_issues(issues)
                self._restore_buttons_state()
                idx = self.combo_filter.findText(target_filter)
                if idx >= 0: self.combo_filter.setCurrentIndex(idx)
                self.refresh_table()
                clean_count = len([x for x in getattr(self, 'issues_found', []) if not x.get('is_name_entity')])
                QMessageBox.information(self, "Hoàn Tất Quét", f"Đã xử lý xong! Phát hiện {clean_count:,} dòng cần chuẩn hóa cho Piper TTS.")
        except RuntimeError:
            pass

    def action_scan_convert_issues(self):
        """Quét và phát hiện các lỗi convert câu từ / dịch thô tiếng Trung sang tiếng Việt"""
        if not getattr(self, 'selected_files', []):
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file/thư mục truyện!")
            return
        if not self._confirm_rescan("Quét Câu Từ Convert / Dịch Thô"):
            return
        self._disable_all_buttons()

        def task(progress_emit, status_emit):
            if not self.files_data:
                self.load_files_to_memory(progress_emit, status_emit)
            from tools.sualoi.tientrinh.quetcautu import chay_quet_cau_tu_convert
            return chay_quet_cau_tu_convert(self.files_data, progress_emit, status_emit)

        self.worker = WorkerThread(task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(lambda issues: self._on_generic_scan_done(issues, "📖 Câu Từ Convert / Dịch Thô"))
        self.worker.start()


    def action_toggle_ai_power(self):
        """Bật / Tắt mô hình AI LM Studio trực tiếp trên thanh công cụ để giải phóng RAM/VRAM cho Render Video (Chạy luồng ngầm, không đơ)"""
        if self.is_ai_busy():
            QMessageBox.warning(self, "AI Đang Xử Lý", "⚠️ AI đang thực hiện sửa lỗi! Vui lòng không bật/tắt AI lúc này.")
            return

        from tools.sualoi.xulyvanban.quanly_ai import get_local_ai_manager
        mgr = get_local_ai_manager()

        ok, msg, models = mgr.check_lm_studio_connection()
        # Nếu đang có mô hình nạp trong VRAM -> Tắt kết nối & Giải phóng 100% VRAM GPU
        if ok and models:
            self.btn_ai_power.setEnabled(False)
            self.btn_ai_power.setText("⏳ Đang giải phóng...")
            self.lbl_status.setText("⏳ Đang dỡ mô hình khỏi LM Studio để giải phóng RAM/VRAM GPU...")
            QApplication.processEvents()

            unloaded, unload_msg = mgr.unload_model()
            self.btn_ai_power.setEnabled(True)
            self.lbl_status.setText(f"✨ {unload_msg}")
            self.update_ai_toolbar_status()
            QMessageBox.information(
                self, "Giải Phóng VRAM GPU Thành Công",
                "🎉 Đã ngắt kết nối và giải phóng 100% mô hình AI khỏi GPU VRAM (0 MB)!\n\n"
                "• GPU và RAM hiện đã hoàn toàn trống trải để phục vụ Render Video & Xuất Audio.\n"
                "• Khi cần sửa câu lại, bạn chỉ cần bấm nút này hoặc bấm '🤖 Sửa Bằng AI' để nạp lại tự động."
            )
            return

        # Nếu chưa nạp model hoặc server chưa bật -> Bật và nạp model
        self.btn_ai_power.setEnabled(False)
        self.btn_ai_power.setText("⏳ Đang nạp AI...")
        self.lbl_status.setText("⏳ Đang kích hoạt Server và nạp mô hình AI vào GPU qua LM Studio...")
        from tools.sualoi.giaodien.hopthoai import ModelWorkerThread, _active_model_threads
        self.ai_load_worker = ModelWorkerThread(mgr.ensure_model_loaded)
        worker = self.ai_load_worker
        _active_model_threads.add(worker)
        worker.finished.connect(lambda w=worker: _active_model_threads.discard(w))

        def on_lm_done(ok_load, load_msg):
            self.btn_ai_power.setEnabled(True)
            if ok_load:
                self.lbl_status.setText(f"✨ {load_msg}")
            else:
                self.lbl_status.setText("⚠️ Chưa kết nối LM Studio")
                QMessageBox.information(
                    self, "LM Studio Local Server",
                    f"{load_msg}\n\n👉 Hãy mở app LM Studio, vào tab Developer (biểu tượng <->) và bấm 'Start Server' (Port 1234)."
                )
            self.update_ai_toolbar_status()

        self.ai_load_worker.finished_signal.connect(on_lm_done)
        self.ai_load_worker.start()

    def action_open_ai_model_manager(self):
        """Mở hộp thoại Quản Lý Mô Hình AI (Quét, Chọn, Xóa, Bật/Tắt LM Studio)"""
        if self.is_ai_busy():
            QMessageBox.warning(self, "AI Đang Xử Lý", "⚠️ AI đang thực hiện sửa lỗi! Vui lòng đợi hoàn tất trước khi mở trình quản lý mô hình.")
            return

        from tools.sualoi.giaodien.hopthoai import HopThoaiQuanLyModelAI
        from tools.sualoi.xulyvanban.quanly_ai import get_local_ai_manager
        mgr = get_local_ai_manager()
        dlg = HopThoaiQuanLyModelAI(self, mgr)
        dlg.exec()
        self.update_ai_toolbar_status()

    def update_ai_toolbar_status(self):
        """Cập nhật nút Bật/Tắt AI LM Studio tích hợp hiển thị RAM/VRAM gọn gàng"""
        if not hasattr(self, 'btn_ai_power'):
            return
        from tools.sualoi.xulyvanban.quanly_ai import get_local_ai_manager
        mgr = get_local_ai_manager()

        ok, msg, models = mgr.check_lm_studio_connection()
        if ok and models:
            loaded_name = models[0]
            short_m = loaded_name.split("/")[-1][:12]
            self.btn_ai_power.setText(f"🛑 Tắt AI (Giải phóng RAM)")
            self.btn_ai_power.setStyleSheet("""
                QPushButton {
                    background-color: #B71C1C;
                    color: #FFFFFF;
                    font-weight: bold;
                    padding: 2px 10px;
                    border-radius: 3px;
                    font-size: 8.5pt;
                    border: 1px solid #D32F2F;
                }
                QPushButton:hover {
                    background-color: #DC2626;
                    border: 1px solid #EF4444;
                }
            """)
            self.btn_ai_power.setToolTip(f"Mô hình '{loaded_name}' đang nạp trong GPU. Bấm vào đây để TẮT mô hình AI và giải phóng 100% RAM/VRAM GPU cho Render Video!")
        elif ok:
            self.btn_ai_power.setText("⚡ Bật AI (0MB)")
            self.btn_ai_power.setStyleSheet("""
                QPushButton {
                    background-color: #37474F;
                    color: #80CBC4;
                    font-weight: bold;
                    padding: 2px 8px;
                    border-radius: 3px;
                    font-size: 8.5pt;
                }
                QPushButton:hover {
                    background-color: #455A64;
                }
            """)
            self.btn_ai_power.setToolTip("Server LM Studio đang chạy nhưng chưa nạp model (0 MB VRAM). Bấm để nạp AI.")
        else:
            self.btn_ai_power.setText("⚡ Bật AI (Offline)")
            self.btn_ai_power.setStyleSheet("""
                QPushButton {
                    background-color: #263238;
                    color: #78909C;
                    font-weight: bold;
                    padding: 2px 8px;
                    border-radius: 3px;
                    font-size: 8.5pt;
                }
                QPushButton:hover {
                    background-color: #37474F;
                }
            """)
            self.btn_ai_power.setToolTip("LM Studio chưa bật Server (0 MB RAM). Bấm để kích hoạt Server và nạp model.")

        if hasattr(self, 'lbl_ai_ram') and self.lbl_ai_ram.isVisible():
            self.lbl_ai_ram.setText(f"🟢 {vram_mb:.0f}MB" if is_loaded else "⚪ 0MB")

    def action_ai_refine_flow(self):
        """
        Nút gộp thông minh: '🤖 4. Sửa Câu Bằng AI'
        - Nếu chọn dòng (1 hoặc nhiều dòng): Dùng AI (PyTorch GPU) sửa câu văn trực tiếp.
        - Nếu chưa chọn dòng nào:
          + Chưa quét: Tự động quét phát hiện các câu convert thô.
          + Đã quét: Hướng dẫn người dùng chọn dòng cần sửa hoặc làm mượt tất cả.
        """
        if self.is_ai_busy():
            QMessageBox.warning(
                self, "AI Đang Xử Lý",
                "⚠️ Tiến trình AI sửa lỗi đang chạy!\n\nVui lòng đợi lượt sửa hiện tại hoàn tất trước khi gửi tiếp."
            )
            return

        if not getattr(self, 'selected_files', []):
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file/thư mục truyện trước!")
            return

        if not hasattr(self, 'ai_manager') or not self.ai_manager:
            from tools.sualoi.xulyvanban.quanly_ai import get_local_ai_manager
            self.ai_manager = get_local_ai_manager()

        selected_rows = self.table.selectionModel().selectedRows()

        # TRƯỜNG HỢP 1: Người dùng đang chọn đúng 1 dòng -> Mở HopThoaiQuyetDinhAI
        if len(selected_rows) == 1:
            row_idx = selected_rows[0].row()
            id_item = self.table.item(row_idx, 0)
            if not id_item or id_item.data(Qt.ItemDataRole.UserRole) == '__LOAD_MORE__':
                return
            item_id = id_item.data(Qt.ItemDataRole.UserRole)
            from tools.sualoi.giaodien.bangloi import find_issue_by_id, get_diff_html
            issue = find_issue_by_id(self, item_id)
            if not issue:
                return

            from tools.sualoi.giaodien.hopthoai import HopThoaiQuyetDinhAI
            dlg = HopThoaiQuyetDinhAI(self, issue, self.files_data, self.ai_manager)

            # Nếu câu này chưa được AI làm mượt, tự động kích hoạt luồng AI ngầm làm mượt (không đơ UI)
            if not issue.get('ai_refined'):
                QTimer.singleShot(50, dlg.on_retry_ai)

            if dlg.exec():
                new_text = issue.get('modified', issue['original'])
                is_revert = issue.get('is_reverted', False)
                disp_type = "↩️ Giữ bản gốc" if is_revert else "🤖 Đã duyệt AI"
                type_color = "#E0E0E0" if is_revert else "#CE93D8"

                issue['type'] = disp_type
                o_html, m_html = get_diff_html(issue['original'], new_text)
                issue['orig_html'] = o_html
                issue['mod_html'] = m_html

                orig_item = self.table.item(row_idx, 2)
                if orig_item: orig_item.setText(o_html)
                mod_item = self.table.item(row_idx, 3)
                if mod_item:
                    mod_item.setText(m_html)
                    mod_item.setData(Qt.ItemDataRole.UserRole, new_text)
                type_item = self.table.item(row_idx, 4)
                if type_item:
                    type_item.setText(disp_type)
                    type_item.setForeground(QColor(type_color))
                    type_item.setFont(QFont("Arial", 9, QFont.Weight.Bold))

                self.btn_save.setEnabled(True)
            return

        # TRƯỜNG HỢP 2: Người dùng đang chọn nhiều dòng -> AI làm mượt hàng loạt cho các dòng đã chọn
        if len(selected_rows) > 1:
            from tools.sualoi.giaodien.bangloi import find_issue_by_id
            target_issues = []
            for s_idx in selected_rows:
                id_it = self.table.item(s_idx.row(), 0)
                if id_it and id_it.data(Qt.ItemDataRole.UserRole) != '__LOAD_MORE__':
                    iss = find_issue_by_id(self, id_it.data(Qt.ItemDataRole.UserRole))
                    if iss:
                        target_issues.append(iss)

            if target_issues:
                self._run_ai_batch_refine(target_issues)
            return

        # TRƯỜNG HỢP 3: Chưa chọn dòng nào
        existing_convert = [
            iss for iss in getattr(self, 'issues_found', [])
            if "Convert" in iss.get('category', '') or "Convert" in iss.get('type', '')
        ]

        if not existing_convert:
            if getattr(self, '_step2_completed', False) and (bool(getattr(self, 'issues_found', [])) or self.table.rowCount() > 0):
                reply = QMessageBox.question(
                    self,
                    "[Sửa Lỗi] Xác Nhận Chuyển Sang Bước 4",
                    f"⚠️ Bảng hiện đang lưu kết quả từ 'Bước 2: Tinh Chỉnh Nhanh' ({len(self.issues_found):,} dòng kết quả).\n\n"
                    "Nếu tiếp tục chạy 'Bước 4: Sửa Câu AI', toàn bộ bảng kết quả của Bước 2 sẽ bị xóa để nạp danh sách câu AI mới!\n\n"
                    "Bạn có chắc chắn muốn tiếp tục không?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
                self._step2_completed = False

            # Chưa quét -> Chạy quét phát hiện câu convert
            self._disable_all_buttons()
            def task(progress_emit, status_emit):
                if not self.files_data:
                    self.load_files_to_memory(progress_emit, status_emit)
                from tools.sualoi.tientrinh.quetcautu import chay_quet_cau_tu_convert
                return chay_quet_cau_tu_convert(self.files_data, progress_emit, status_emit)

            self.worker = WorkerThread(task)
            self.worker.progress.connect(self.progress_bar.setValue)
            self.worker.status.connect(self.lbl_status.setText)
            self.worker.finished.connect(lambda issues: self._on_generic_scan_done(issues, "📖 Câu Từ Convert / Dịch Thô"))
            self.worker.start()
        else:
            # Đã có danh sách câu -> Hỏi người dùng muốn làm mượt toàn bộ hay chọn dòng
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("Sửa Câu Bằng AI")
            msg_box.setText(
                f"Đang có {len(existing_convert)} câu convert cần xử lý.\n\n"
                f"Bạn muốn thực hiện thao tác nào?"
            )
            btn_batch_all = msg_box.addButton("🤖 AI Làm Mượt Tất Cả", QMessageBox.ButtonRole.YesRole)
            btn_choose = msg_box.addButton("👉 Tôi Sẽ Chọn Dòng Cần Sửa", QMessageBox.ButtonRole.NoRole)
            msg_box.exec()

            if msg_box.clickedButton() == btn_batch_all:
                self._run_ai_batch_refine(existing_convert)
            else:
                self.lbl_status.setText("👉 Hãy chọn 1 hoặc nhiều dòng trên bảng, sau đó bấm '🤖 4. Sửa Câu Bằng AI'!")

    def _run_ai_batch_refine(self, target_issues):
        """Chạy luồng AI làm mượt hàng loạt (Tự động kết nối LM Studio & Dỡ giải phóng VRAM ngay khi xong)"""
        if self.is_ai_busy():
            QMessageBox.warning(
                self, "AI Đang Xử Lý",
                "⚠️ Tiến trình AI sửa lỗi đang chạy!\n\nVui lòng đợi lượt sửa hiện tại hoàn tất trước khi gửi tiếp."
            )
            return

        if not target_issues:
            return

        self._is_ai_running = True
        self._disable_all_buttons()
        if hasattr(self, 'btn_scan_convert'):
            self.btn_scan_convert.setEnabled(False)
            self.btn_scan_convert.setText("⏳ Đang gửi AI...")
        if hasattr(self, 'btn_ai_refine'):
            self.btn_ai_refine.setEnabled(False)
        self.lbl_status.setText("Đang chuẩn bị mô hình AI trên LM Studio...")

        def ai_batch_task(progress_emit, status_emit):
            status_emit("⏳ Đang tự động kiểm tra và kết nối LM Studio Local API...")
            ok, msg = self.ai_manager.ensure_model_loaded()
            if not ok:
                return False, 0, f"Không thể kết nối LM Studio: {msg}"

            status_emit(f"✨ {msg}. Bắt đầu làm mượt câu...")

            from tools.sualoi.giaodien.bangloi import get_diff_html
            total = len(target_issues)
            success_count = 0

            try:
                for idx, iss in enumerate(target_issues):
                    if hasattr(self, 'worker') and self.worker and not getattr(self.worker, '_is_running', True):
                        break
                    status_emit(f"AI đang làm mượt ({idx + 1}/{total}): {iss.get('filename', '')} [Dòng {iss.get('line_idx', 0) + 1}]")
                    orig_sentence = iss.get('original', '')
                    ok_refine, rewritten, note = self.ai_manager.refine_sentence(orig_sentence)
                    if ok_refine and rewritten and rewritten != orig_sentence:
                        iss['modified'] = rewritten
                        iss['ai_refined'] = True
                        iss['is_ai_fixed'] = True
                        iss['is_manual_edited'] = True
                        iss['type'] = "🤖 Đã sửa AI"
                        iss['category'] = "🤖 Đề xuất bởi AI"
                        o_html, m_html = get_diff_html(orig_sentence, rewritten)
                        iss['orig_html'] = o_html
                        iss['mod_html'] = m_html
                        iss['details'] = f"AI ({note}) đã làm mượt câu"
                        success_count += 1

                    progress_emit(int((idx + 1) / total * 100))
            finally:
                # Tự động giải phóng mô hình AI khỏi VRAM GPU ngay lập tức theo yêu cầu (On-Demand Zero VRAM)
                status_emit("⏳ Đang tự động dỡ AI giải phóng 100% VRAM GPU...")
                try:
                    self.ai_manager.unload_model()
                except Exception:
                    pass

            return True, success_count, "Thành công"

        def on_ai_done(res):
            try:
                self._is_ai_running = False
                self._restore_buttons_state()
                if hasattr(self, 'btn_scan_convert'):
                    self.btn_scan_convert.setText("🤖 4. Sửa Câu AI")
                self.update_ai_toolbar_status()

                if not isinstance(res, tuple):
                    is_ok, success_count, err_msg = True, res or 0, ""
                else:
                    is_ok, success_count, err_msg = res

                self.refresh_table()

                if not is_ok:
                    self.lbl_status.setText(f"⚠️ {err_msg}")
                    QMessageBox.warning(self, "Lỗi AI", err_msg)
                    return

                if success_count > 0 and hasattr(self, 'btn_save'):
                    self.btn_save.setEnabled(True)

                self.lbl_status.setText(f"✨ Hoàn tất: AI đã làm mượt {success_count}/{len(target_issues)} câu! (Đã tự động giải phóng 100% GPU VRAM - 0 MB)")
                QMessageBox.information(
                    self, "Hoàn tất Sửa Bằng AI",
                    f"🎉 Đã làm mượt {success_count}/{len(target_issues)} câu bằng AI thành công!\n\n"
                    f"⚡ Mô hình AI đã được TỰ ĐỘNG TẮT để giải phóng 100% RAM / GPU VRAM (0 MB) cho các tác vụ khác (Render Video / Xuất Audio).\n"
                    f"• Khi nào cần sửa tiếp, bạn chỉ cần bấm nút AI lại, hệ thống sẽ tự nạp lại tức thì.\n\n"
                    f"• Các dòng đã sửa được cập nhật trên cột 'Bản Sửa' và phân loại '🤖 Đã sửa AI'.\n"
                    f"• Bấm '💾 Xác nhận & Lưu File' để ghi đè các thay đổi xuống các file truyện gốc."
                )
            finally:
                self._is_ai_running = False
                if hasattr(self, 'btn_scan_convert') and self.btn_scan_convert.text().startswith("⏳"):
                    self.btn_scan_convert.setText("🤖 4. Sửa Câu AI")

        self.worker = WorkerThread(ai_batch_task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(on_ai_done)
        self.worker.start()

    def action_scan_convert_issues(self):
        """Alias chuyển tiếp sang action_ai_refine_flow"""
        return self.action_ai_refine_flow()

    def action_scan_names(self):
        """Quét và nhận diện danh từ riêng / tên nhân vật trong toàn bộ truyện"""
        if not getattr(self, 'selected_files', []):
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn file/thư mục truyện!")
            return

        if getattr(self, '_step2_completed', False) and (bool(getattr(self, 'issues_found', [])) or self.table.rowCount() > 0):
            reply = QMessageBox.question(
                self,
                "[Sửa Lỗi] Xác Nhận Chuyển Sang Bước 3",
                f"⚠️ Bảng hiện đang lưu kết quả từ 'Bước 2: Tinh Chỉnh Nhanh' ({len(self.issues_found):,} dòng kết quả).\n\n"
                "Nếu tiếp tục chạy 'Bước 3: Quét Tên Riêng', toàn bộ bảng kết quả của Bước 2 sẽ bị xóa để nạp tên riêng mới!\n\n"
                "Bạn có chắc chắn muốn quét Bước 3 không?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
            self._step2_completed = False

        if not self._confirm_rescan("Quét Tên Riêng & Nhân Vật"):
            return
        self._disable_all_buttons()

        min_freq = self.spin_min_name_freq.value() if hasattr(self, "spin_min_name_freq") else 20
        def task(progress_emit, status_emit):
            status_emit("Đang nạp và phân tích tên riêng trên toàn bộ dữ liệu...")
            if not self.files_data:
                self.load_files_to_memory(progress_emit, status_emit)
            from tools.sualoi.tientrinh.quettenrieng import chay_quet_ten_rieng
            return chay_quet_ten_rieng(self.files_data, progress_emit, status_emit, min_freq=min_freq)

        self.worker = WorkerThread(task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(self._on_scan_names_done)
        self.worker.start()

    def _on_scan_names_done(self, new_issues):
        if not self._is_widget_alive():
            return
        try:
            self._restore_buttons_state()
            # TÁCH BIỆT HOÀN TOÀN: Lưu riêng vào self.name_entities, không đưa vào issues_found
            self.name_entities = list(new_issues) if new_issues else []
            if hasattr(self, "issues_found"):
                self.issues_found = [iss for iss in self.issues_found if not iss.get("is_name_entity")]
            if new_issues:
                idx = self.combo_filter.findText("👤 Tên Riêng / Nhân Vật")
                if idx >= 0:
                    self.combo_filter.setCurrentIndex(idx)
                else:
                    self.refresh_table()
                QMessageBox.information(
                    self, "Quét Tên Riêng Hoàn Tất",
                    f"Đã nhận diện được {len(new_issues)} tên riêng / nhân vật trong truyện!\n\n"
                    f"💡 Hướng dẫn thao tác:\n"
                    f"- Nháy đúp vào cột 'Bản Sửa': Sửa 1 tên ➜ Thay thế cho TẤT CẢ các câu trong truyện.\n"
                    f"- Nháy đúp vào cột 'Bản Gốc': Xem và duyệt sửa theo từng câu ngữ cảnh riêng biệt.\n"
                    f"- Chuột phải: Menu thao tác nhanh (Đổi tên toàn bộ, viết hoa chuẩn, sao chép...)."
                )
            else:
                min_freq = self.spin_min_name_freq.value() if hasattr(self, "spin_min_name_freq") else 20
                QMessageBox.information(self, "Thông Báo", f"Không phát hiện thêm tên riêng mới nào lặp lại từ {min_freq} lần trở lên.")
        except RuntimeError:
            pass

    def get_diff_html(self, orig, mod):
        def esc(t):
            return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

        if orig == mod:
            return esc(orig), esc(mod)
        if not mod:
            return f"<span style='background-color: #C62828; color: #FFFFFF;'>{esc(orig)}</span>", "<span style='color: #888888; font-style: italic;'>[Đã xóa dòng]</span>"
        if not orig:
            return "", f"<span style='background-color: #2E7D32; color: #FFFFFF;'>{esc(mod)}</span>"

        # Nếu dòng quá dài (> 250 ký tự), diff theo từng từ để tránh difflib bị O(N^2)
        if len(orig) > 250 or len(mod) > 250:
            words_a = re.findall(r'\S+|\s+', orig)
            words_b = re.findall(r'\S+|\s+', mod)
            sm = difflib.SequenceMatcher(None, words_a, words_b)
            orig_html = []
            mod_html = []
            for opcode, a0, a1, b0, b1 in sm.get_opcodes():
                piece_a = esc("".join(words_a[a0:a1]))
                piece_b = esc("".join(words_b[b0:b1]))
                if opcode == 'equal':
                    orig_html.append(piece_a)
                    mod_html.append(piece_b)
                elif opcode == 'insert':
                    mod_html.append(f"<span style='background-color: #2E7D32; color: #FFFFFF;'>{piece_b}</span>")
                elif opcode == 'delete':
                    orig_html.append(f"<span style='background-color: #C62828; color: #FFFFFF;'>{piece_a}</span>")
                elif opcode == 'replace':
                    orig_html.append(f"<span style='background-color: #C62828; color: #FFFFFF;'>{piece_a}</span>")
                    mod_html.append(f"<span style='background-color: #2E7D32; color: #FFFFFF;'>{piece_b}</span>")
            return "".join(orig_html), "".join(mod_html)

        sm = difflib.SequenceMatcher(None, orig, mod)
        orig_html = []
        mod_html = []
        for opcode, a0, a1, b0, b1 in sm.get_opcodes():
            piece_a = esc(orig[a0:a1])
            piece_b = esc(mod[b0:b1])
            if opcode == 'equal':
                orig_html.append(piece_a)
                mod_html.append(piece_b)
            elif opcode == 'insert':
                mod_html.append(f"<span style='background-color: #2E7D32; color: #FFFFFF;'>{piece_b}</span>")
            elif opcode == 'delete':
                orig_html.append(f"<span style='background-color: #C62828; color: #FFFFFF;'>{piece_a}</span>")
            elif opcode == 'replace':
                orig_html.append(f"<span style='background-color: #C62828; color: #FFFFFF;'>{piece_a}</span>")
                mod_html.append(f"<span style='background-color: #2E7D32; color: #FFFFFF;'>{piece_b}</span>")
                
        return "".join(orig_html), "".join(mod_html)


    def find_files_data_key(self, filepath):
        """Tìm key chuẩn xác trong files_data, chống lệch dấu gạch chéo (/ vs \\) hoặc chữ hoa thường trên Windows"""
        if not filepath or not hasattr(self, 'files_data') or not self.files_data:
            return None
        if filepath in self.files_data:
            return filepath
        norm_p = os.path.normpath(filepath)
        if norm_p in self.files_data:
            return norm_p
        abs_p = os.path.abspath(filepath)
        if abs_p in self.files_data:
            return abs_p
        norm_case = os.path.normcase(norm_p)
        for k in self.files_data:
            if os.path.normcase(os.path.normpath(k)) == norm_case:
                return k
        return None

    def get_file_lines(self, filepath):
        """Lấy danh sách dòng của file trong bộ nhớ an toàn 100%, tự động nạp từ đĩa nếu chưa có, không bao giờ KeyError"""
        key = self.find_files_data_key(filepath)
        if key is not None and key in self.files_data:
            return self.files_data[key]
        for cand in [filepath, os.path.normpath(filepath) if filepath else None]:
            if cand and os.path.isfile(cand):
                try:
                    with open(cand, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()
                        norm_k = os.path.normpath(cand)
                        self.files_data[norm_k] = lines
                        return lines
                except Exception as e:
                    print(f"Lỗi đọc file {cand}: {e}")
        return []

    def update_file_line(self, filepath, line_idx, new_text):
        """Cập nhật nội dung một dòng trong files_data an toàn tuyệt đối chống lệch đường dẫn"""
        if not filepath or not hasattr(self, 'files_data'):
            return
        key = self.find_files_data_key(filepath)
        if key is None and os.path.isfile(filepath):
            self.get_file_lines(filepath)
            key = self.find_files_data_key(filepath)
        if key is not None and key in self.files_data:
            lines = self.files_data[key]
            if 0 <= line_idx < len(lines):
                lines[line_idx] = (new_text.rstrip('\r\n') + '\n') if new_text != '' else ''

    def _create_row_items(self, issue):
        item_file = QTableWidgetItem(issue['filename'])
        item_file.setData(Qt.ItemDataRole.UserRole, issue['id'])

        item_line = QTableWidgetItem(issue.get('line_num_str') or str(issue['line_idx'] + 1))

        o_html = issue.get('orig_html')
        m_html = issue.get('mod_html')
        if o_html is None:
            if issue.get('is_name_entity'):
                escaped_orig = issue['original'].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                escaped_mod = issue.get('modified', '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                if issue.get('modified') != issue['original']:
                    o_html, m_html = self.get_diff_html(issue['original'], issue['modified'])
                else:
                    o_html = f"<span style='color: #FFD54F; font-weight: bold;'>{escaped_orig}</span>"
                    m_html = f"<span style='color: #E0E0E0;'>{escaped_mod}</span>"
            elif not issue.get('modified'):
                escaped_orig = issue['original'].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                o_html = f"<span style='background-color: #C62828; color: #FFFFFF;'>{escaped_orig}</span>"
                m_html = "<span style='color: #888888; font-style: italic;'>[Đã xóa dòng]</span>"
            else:
                o_html, m_html = self.get_diff_html(issue['original'], issue['modified'])
            issue['orig_html'] = o_html
            issue['mod_html'] = m_html

        item_orig = QTableWidgetItem(o_html)
        item_orig.setData(Qt.ItemDataRole.UserRole, issue['original'])

        item_mod = QTableWidgetItem(m_html)
        item_mod.setData(Qt.ItemDataRole.UserRole, issue.get('modified', ''))

        disp_type = issue.get('type', issue.get('category', ''))
        if issue.get('is_manual_edited'):
            orig_cat = issue.get('orig_category', '')
            disp_type = f"✏️ Đã sửa thủ công ({orig_cat})" if orig_cat else "✏️ Đã sửa thủ công"
        elif issue.get('is_auto_fixed') or issue.get('category') == "Đã sửa tự động":
            orig_cat = issue.get('orig_category', '')
            disp_type = f"✨ Đã sửa tự động ({orig_cat})" if orig_cat else "✨ Đã sửa tự động"

        item_type = QTableWidgetItem(disp_type)
        if issue.get('is_manual_edited'):
            item_type.setForeground(QColor("#00E676"))
            item_type.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        elif issue.get('is_auto_fixed') or issue.get('category') == "Đã sửa tự động":
            item_type.setForeground(QColor("#66BB6A"))
            item_type.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        elif issue.get('is_name_entity'):
            if issue.get('is_warning'):
                item_type.setForeground(QColor("#FF7043"))
            else:
                item_type.setForeground(QColor("#BA68C8"))
            item_type.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        elif issue.get('is_warning'):
            item_type.setForeground(QColor("#FFA726"))

        return item_file, item_line, item_orig, item_mod, item_type

    def _set_load_more_footer_row(self, row_idx, remaining):
        item_file = QTableWidgetItem("➕")
        item_file.setData(Qt.ItemDataRole.UserRole, '__LOAD_MORE__')
        item_file.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item_file.setForeground(QColor("#0288D1"))
        item_file.setFont(QFont("Arial", 9, QFont.Weight.Bold))

        item_line = QTableWidgetItem("...")
        item_line.setData(Qt.ItemDataRole.UserRole, '__LOAD_MORE__')
        item_line.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item_line.setForeground(QColor("#888888"))

        item_orig = QTableWidgetItem(f"<span style='color: #0288D1; font-weight: bold; font-size: 10pt;'>👉 BẤM VÀO ĐÂY ĐỂ HIỂN THỊ THÊM 1,500 DÒNG TIẾP THEO (Còn {remaining:,} dòng)...</span>")
        item_orig.setData(Qt.ItemDataRole.UserRole, '__LOAD_MORE__')

        item_mod = QTableWidgetItem("<span style='color: #0288D1; font-weight: bold;'>[ ➕ Bấm vào đây hoặc nút 'Hiển thị thêm' ]</span>")
        item_mod.setData(Qt.ItemDataRole.UserRole, '__LOAD_MORE__')

        item_type = QTableWidgetItem(f"➕ Còn {remaining:,} dòng")
        item_type.setData(Qt.ItemDataRole.UserRole, '__LOAD_MORE__')
        item_type.setForeground(QColor("#0288D1"))
        item_type.setFont(QFont("Arial", 9, QFont.Weight.Bold))

        self.table.setItem(row_idx, 0, item_file)
        self.table.setItem(row_idx, 1, item_line)
        self.table.setItem(row_idx, 2, item_orig)
        self.table.setItem(row_idx, 3, item_mod)
        self.table.setItem(row_idx, 4, item_type)

    def _update_display_status_ui(self, current_count, total_count, has_more, remaining):
        filter_val = self.combo_filter.currentText()
        if has_more:
            status_text = f"Đang xem trước {current_count:,} / {total_count:,} dòng ({filter_val})  |  💡 Yên tâm: Nút 'Lưu File' luôn lưu đầy đủ 100% {total_count:,} dòng"
            if hasattr(self, 'btn_load_more'):
                self.btn_load_more.setText(f"➕ Xem thêm (+1,500 dòng)")
                self.btn_load_more.setToolTip(f"Còn {remaining:,} dòng chưa hiển thị trên bảng")
                self.btn_load_more.setVisible(True)
            if hasattr(self, 'btn_load_all'):
                self.btn_load_all.setText("Hiển thị tất cả" if remaining <= 3000 else "Xem thêm (+3,000 dòng)")
                self.btn_load_all.setVisible(True)
        else:
            status_text = f"Hiển thị đầy đủ {total_count:,} dòng ({filter_val})"
            if hasattr(self, 'btn_load_more'):
                self.btn_load_more.setVisible(False)
            if hasattr(self, 'btn_load_all'):
                self.btn_load_all.setVisible(False)
        self.lbl_status.setText(status_text)

    def find_issue_by_id(self, item_id):
        if not item_id:
            return None
        for iss in getattr(self, 'issues_found', []):
            if iss.get('id') == item_id:
                return iss
        for iss in getattr(self, 'name_entities', []):
            if iss.get('id') == item_id:
                return iss
        return None

    def refresh_table(self, reset_limit=True):
        self.table.blockSignals(True)
        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(0)
        filter_val = self.combo_filter.currentText()
        filtered_file = getattr(self, 'current_filtered_file', None)

        # TÁCH BIỆT HOÀN TOÀN GIỮA QUÉT THƯỜNG VÀ QUÉT TÊN RIÊNG:
        if "Tên Riêng" in filter_val or "Nhân Vật" in filter_val:
            source_issues = getattr(self, 'name_entities', [])
        elif "Đã sửa thủ công" in filter_val:
            source_issues = [x for x in getattr(self, 'issues_found', []) if x.get('is_manual_edited')] + \
                            [x for x in getattr(self, 'name_entities', []) if x.get('is_manual_edited')]
        else:
            source_issues = [x for x in getattr(self, 'issues_found', []) if not x.get('is_name_entity')]

        filtered_issues = []
        for issue in source_issues:
            if filtered_file is not None and issue.get('filepath') != filtered_file:
                continue

            cat = issue.get('category', issue.get('type', ''))
            orig_cat = issue.get('orig_category', cat)
            cats = issue.get('categories', [])
            is_warn = issue.get('is_warning', False) or "⚠️" in issue.get('type', '')
            is_manual = issue.get('is_manual_edited', False)
            is_auto = issue.get('is_auto_fixed', False) or (cat == "Đã sửa tự động")

            if filter_val == "Tất cả":
                filtered_issues.append(issue)
            elif "Tên Riêng" in filter_val or "Nhân Vật" in filter_val:
                filtered_issues.append(issue)
            elif "Đã sửa thủ công" in filter_val:
                if is_manual:
                    filtered_issues.append(issue)
            elif "Đã sửa tự động" in filter_val:
                if is_auto:
                    filtered_issues.append(issue)
            elif filter_val == "⚠️ Cần duyệt (Thay đổi lớn)":
                if is_warn:
                    filtered_issues.append(issue)
            elif (
                (filter_val in cat) or (cat in filter_val) or
                (filter_val in orig_cat) or (orig_cat in filter_val) or
                (issue.get('type') == filter_val) or
                any((filter_val in c or c in filter_val) for c in cats)
            ):
                filtered_issues.append(issue)

        self.current_filtered_issues = filtered_issues
        total_matched = len(filtered_issues)

        if reset_limit or not hasattr(self, 'display_limit'):
            self.display_limit = 1500

        current_display = min(self.display_limit, total_matched)
        has_more = current_display < total_matched
        remaining = total_matched - current_display

        self.table.setRowCount(current_display + (1 if has_more else 0))
        for row in range(current_display):
            issue = filtered_issues[row]
            items = self._create_row_items(issue)
            for col, item in enumerate(items):
                self.table.setItem(row, col, item)
            if row % 300 == 0:
                QApplication.processEvents()

        if has_more:
            self._set_load_more_footer_row(current_display, remaining)

        self.table.setUpdatesEnabled(True)
        self.table.blockSignals(False)
        self._update_display_status_ui(current_display, total_matched, has_more, remaining)
        self.progress_bar.setValue(100)

    def load_more_items(self, count=1500):
        if not hasattr(self, 'current_filtered_issues'):
            return
        total_matched = len(self.current_filtered_issues)
        if getattr(self, 'display_limit', 1500) >= total_matched:
            return

        MAX_SAFE_TABLE_ROWS = 15000
        if getattr(self, 'display_limit', 1500) >= MAX_SAFE_TABLE_ROWS:
            QMessageBox.information(
                self,
                "Giới Hạn Xem Trước An Toàn",
                f"Bảng hiện đã hiển thị {self.display_limit:,} dòng xem trước!\n\n"
                f"Để bảo vệ giao diện luôn mượt mà và không giật lag khi cuộn, ứng dụng giới hạn hiển thị tối đa {MAX_SAFE_TABLE_ROWS:,} dòng trên một bảng.\n\n"
                f"💡 Yên tâm: Khi bấm '💾 Xác nhận Lưu File' hoặc '✨ Tự Động Làm Sạch', tool luôn lưu đầy đủ 100% tất cả {total_matched:,} dòng của các file truyện!\n\n"
                f"👉 Để kiểm tra chi tiết các file khác, bạn hãy dùng menu 'Lọc File / Chương' ở thanh trên cùng."
            )
            return

        old_count = min(self.display_limit, total_matched)
        target_count = min(self.display_limit + count, total_matched)
        if target_count > MAX_SAFE_TABLE_ROWS:
            target_count = MAX_SAFE_TABLE_ROWS

        self.display_limit = target_count
        new_count = self.display_limit

        has_more = new_count < total_matched
        remaining = total_matched - new_count

        self.table.blockSignals(True)
        self.table.setUpdatesEnabled(False)

        self.table.setRowCount(new_count + (1 if has_more else 0))
        for row_idx in range(old_count, new_count):
            issue = self.current_filtered_issues[row_idx]
            items = self._create_row_items(issue)
            for col, item in enumerate(items):
                self.table.setItem(row_idx, col, item)
            if (row_idx - old_count) % 250 == 0:
                QApplication.processEvents()

        if has_more:
            self._set_load_more_footer_row(new_count, remaining)

        self.table.setUpdatesEnabled(True)
        self.table.blockSignals(False)

        self._update_display_status_ui(new_count, total_matched, has_more, remaining)

    def load_all_items(self):
        if not hasattr(self, 'current_filtered_issues'):
            return
        total_matched = len(self.current_filtered_issues)
        current_displayed = getattr(self, 'display_limit', 1500)
        remaining = total_matched - current_displayed

        if remaining <= 0:
            return

        # Nếu còn hơn 3.000 dòng chưa hiển thị, hiển thị hộp thoại cảnh báo an toàn
        if remaining > 3000:
            reply = QMessageBox.question(
                self,
                "Số Lượng Dòng Quá Lớn",
                f"Danh sách hiện có tới {total_matched:,} dòng (còn {remaining:,} dòng chưa hiển thị)!\n\n"
                f"💡 LƯU Ý QUAN TRỌNG:\n"
                f"• Bảng lưới này chỉ dùng để XEM TRƯỚC (Preview) một số mẫu dòng.\n"
                f"• Nút '💾 Xác nhận Lưu File' và '✨ Tự Động Làm Sạch' LUÔN LƯU VÀ XỬ LÝ 100% TOÀN BỘ {total_matched:,} DÒNG của cả {len(getattr(self, 'selected_files', []))} file, không cần phải mở hết lên bảng!\n\n"
                f"Tải cùng lúc {total_matched:,} dòng lên bảng sẽ làm đơ giao diện Windows và tràn bộ nhớ RAM.\n\n"
                f"👉 Bạn có muốn tải thêm 3,000 dòng nữa để xem tiếp không?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.load_more_items(count=3000)
            return

        # Nếu số dòng còn lại <= 3.000 dòng thì tải bình thường
        self.load_more_items(count=remaining)

    def on_cell_clicked(self, row, col):
        item = self.table.item(row, 0)
        if item and item.data(Qt.ItemDataRole.UserRole) == '__LOAD_MORE__':
            self.load_more_items(1500)

    def preview_fixes(self):
        self._disable_all_buttons()
        
        def task(progress_emit, status_emit):
            total = len(self.issues_found)
            progress_emit(0)
            status_emit("Đang xử lý xem trước bản sửa...")
            
            for i, issue in enumerate(self.issues_found):
                cat = issue.get('category', issue.get('type', ''))
                # Không ghi đè các dòng cố ý xóa: Tiêu đề chương, PS, Watermark, Rác lặp
                if cat not in ["Tìm kiếm tùy chỉnh", "Tách/Xóa Tên Chương", "Quét PS / Quảng cáo lặp"]:
                    if issue.get('modified') != '':
                        issue['modified'] = self.apply_cleaning_rules(issue['original'])
                        o_html, m_html = self.get_diff_html(issue['original'], issue['modified'])
                        issue['orig_html'] = o_html
                        issue['mod_html'] = m_html
                    
                if i % 500 == 0:
                    progress_emit(int((i / max(1, total)) * 100))
            return True
            
        self.worker = WorkerThread(task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(self._on_preview_fixes_done)
        self.worker.start()

    def _on_preview_fixes_done(self, result):
        if result:
            self._restore_buttons_state()
            self.refresh_table()
            QMessageBox.information(self, "Xem trước", "Đã mô phỏng sửa lỗi. Bạn có thể nháy đúp để tinh chỉnh thủ công trước khi lưu.")

    def on_table_select(self):
        if self.is_ai_busy():
            if hasattr(self, 'btn_auto_fix'): self.btn_auto_fix.setEnabled(False)
            if hasattr(self, 'btn_bulk_edit'): self.btn_bulk_edit.setEnabled(False)
            if hasattr(self, 'btn_ignore'): self.btn_ignore.setEnabled(False)
            if hasattr(self, 'btn_scan_convert'): self.btn_scan_convert.setEnabled(False)
            if hasattr(self, 'btn_ai_refine'): self.btn_ai_refine.setEnabled(False)
            return

        selected_indexes = self.table.selectionModel().selectedRows()
        valid_selection = False
        for index in selected_indexes:
            item = self.table.item(index.row(), 0)
            if item and item.data(Qt.ItemDataRole.UserRole) not in (None, '__LOAD_MORE__'):
                valid_selection = True
                break
        if hasattr(self, 'btn_auto_fix'): self.btn_auto_fix.setEnabled(valid_selection)
        self.btn_bulk_edit.setEnabled(valid_selection)
        self.btn_ignore.setEnabled(valid_selection)

    def clean_content_preserve(self, text: str) -> str:
        """
        Làm sạch và chuẩn hóa nội dung cho Piper TTS nhưng BẢO VỆ TUYỆT ĐỐI NỘI DUNG DÒNG,
        không bao giờ xóa bỏ dòng (dù dòng có chứa từ khóa chú thích, nhắc nhở hay ghi chú).
        """
        import unicodedata
        text = unicodedata.normalize('NFC', text)
        text = text.replace('\u200b', ' ').replace('\ufeff', ' ').replace('\u00a0', ' ').replace('\u3000', ' ')

        # 1. Emoji & Kaomoji (Fast path)
        if HAS_EMOJI_LIB and any(ord(c) > 0x1F000 for c in text):
            text = emoji.replace_emoji(text, replace='')

        if '(' in text or 'Σ' in text:
            if not hasattr(self, '_compiled_kaomojis'):
                self._compiled_kaomojis = [(re.compile(p), r) for p, r in self.kaomoji_dict.items()]
            for re_pat, replacement in self._compiled_kaomojis:
                text = re_pat.sub(replacement, text)

        # 2. Chuyển đổi ngoặc CJK & dấu CJK sang dạng ASCII/thoại (Fast path)
        if any(c in _CJK_CHARS for c in text):
            for k, v in _CJK_PUNCT.items():
                text = text.replace(k, v)

        # Chuẩn hóa thuộc tính bảng trạng thái: "; -> ":
        if ';' in text:
            text = _RE_ATTR_SEMICOLON_1.sub(r'\1: ', text)
            text = _RE_ATTR_SEMICOLON_2.sub(': ', text)

        # 3. Chuẩn hóa ngày giờ, số, toán học
        text = convert_time_date_symbols(text)

        # 4. Loại bỏ ký tự lạ
        text = _RE_CLEAN_NON_VIET.sub(' ', text)
        text = text.replace('_', ' ')
        text = _RE_CLEAN_STANDALONE_CHARS.sub('', text)

        # 5. Thu gọn dấu chấm lửng bị vỡ
        text = _RE_ELLIPSIS_SPACED.sub('...', text)
        text = _RE_DOUBLE_DOT.sub('...', text)
        text = text.replace('…', '...')
        text = _RE_TRAILING_DOT_AFTER_NUM.sub('', text)
        text = _RE_MULTI_PUNCT.sub(r'\1', text)
        text = text.replace('?!', '?').replace('!?', '!')

        # 6. Dọn dẹp khoảng trắng trước và sau dấu câu
        text = _RE_SPACE_BEFORE_PUNCT.sub(r'\1', text)
        text = _RE_SPACE_AFTER_PUNCT.sub(r'\1 ', text)
        text = _RE_ELLIPSIS_SPACE.sub('... ', text)

        # 7. Chuẩn hóa dấu ngoặc kép
        text = _RE_QUOTES.sub('"', text)
        text = _RE_MULTI_QUOTES.sub('"', text)
        text = _RE_INSIDE_QUOTES.sub(r'"\1"', text)
        text = _RE_QUOTE_SPACE_AFTER.sub(r'"\1" ', text)

        # 8. Thu gọn khoảng trắng thừa
        text = _RE_MULTIPLE_SPACES.sub(' ', text).strip()
        return text

    def auto_fix_selected(self):
        if self.is_ai_busy():
            QMessageBox.warning(self, "Đang Xử Lý", "⚠️ Tiến trình đang chạy, vui lòng đợi hoàn tất trước khi thực hiện thao tác khác!")
            return

        selected_indexes = self.table.selectionModel().selectedRows()
        selected_rows = sorted(set(index.row() for index in selected_indexes))
        if not selected_rows:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn ít nhất một dòng trong bảng để sửa tự động.")
            return

        count_rows = len(selected_rows)
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Xác Nhận Sửa Tự Động")
        msg_box.setIcon(QMessageBox.Icon.Question)
        msg_box.setText(
            f"Bạn có chắc chắn muốn áp dụng Sửa Tự Động cho {count_rows:,} dòng đã chọn không?\n\n"
            f"💡 Lưu ý: Các dòng được sửa sẽ tự động đồng bộ tức thì vào bộ nhớ và cập nhật trên mọi bộ lọc lỗi."
        )
        btn_yes = msg_box.addButton("Sửa Ngay", QMessageBox.ButtonRole.YesRole)
        btn_no = msg_box.addButton("Hủy Bỏ", QMessageBox.ButtonRole.NoRole)
        msg_box.setDefaultButton(btn_yes)
        msg_box.setWindowFlags(msg_box.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        msg_box.exec()
        if msg_box.clickedButton() != btn_yes:
            return

        count = 0
        for row in selected_rows:
            item = self.table.item(row, 0)
            if not item: continue
            item_id = item.data(Qt.ItemDataRole.UserRole)
            issue = self.find_issue_by_id(item_id)
            if not issue: continue

            fpath = issue.get('filepath')
            l_idx = issue.get('line_idx')
            orig_text = issue['original']

            # Lấy nội dung hiện thời trong bộ nhớ files_data nếu có
            current_mem_text = None
            f_lines = self.get_file_lines(fpath)
            if 0 <= l_idx < len(f_lines):
                current_mem_text = f_lines[l_idx].rstrip('\r\n')

            # Xác định văn bản nguồn cần làm sạch:
            # Nếu dòng đang là rỗng '' (do scanner đề xuất [Đã xóa dòng]): BẮT BUỘC dùng base_text / orig_text
            # để tính năng 'Sửa Tự Động' khôi phục và chuẩn hóa nội dung cho TTS thay vì xóa mất dòng!
            candidate = issue.get('modified')
            if candidate and candidate != orig_text:
                source_to_clean = candidate
            elif current_mem_text and current_mem_text != orig_text:
                source_to_clean = current_mem_text
            else:
                source_to_clean = orig_text

            cleaned = self.clean_content_preserve(source_to_clean)

            issue['modified'] = cleaned
            issue['is_auto_fixed'] = True
            if 'orig_category' not in issue:
                issue['orig_category'] = issue.get('category', '')
            issue['category'] = "Đã sửa tự động"
            orig_cat = issue.get('orig_category', '')
            disp_type = f"✨ Đã sửa tự động ({orig_cat})" if orig_cat else "✨ Đã sửa tự động"
            issue['type'] = disp_type
            issue['is_warning'] = False

            # Đồng bộ và cập nhật đa chiều categories cho dòng này
            _, all_cats, _ = self.get_all_issue_categories(orig_text, original_text=orig_text, modified_text=cleaned)
            cats_set = set(issue.get('categories', []))
            cats_set.update(all_cats)
            if orig_cat:
                cats_set.add(orig_cat)
            cats_set.add("Đã sửa tự động")
            issue['categories'] = list(cats_set)

            o_html, m_html = self.get_diff_html(orig_text, cleaned)
            issue['orig_html'] = o_html
            issue['mod_html'] = m_html

            orig_item = self.table.item(row, 2)
            if orig_item:
                orig_item.setText(o_html)

            mod_item = self.table.item(row, 3)
            if mod_item:
                mod_item.setText(m_html)
                mod_item.setData(Qt.ItemDataRole.UserRole, cleaned)

            type_item = self.table.item(row, 4)
            if type_item:
                type_item.setText(disp_type)
                type_item.setForeground(QColor("#66BB6A"))
                type_item.setFont(QFont("Arial", 9, QFont.Weight.Bold))

            # Đồng bộ ngay lập tức vào files_data trong bộ nhớ
            fpath = issue.get('filepath')
            l_idx = issue.get('line_idx')
            if fpath and fpath in getattr(self, 'files_data', {}) and 0 <= l_idx < len(self.files_data[fpath]):
                self.files_data[fpath][l_idx] = (cleaned.rstrip('\r\n') + '\n') if cleaned != '' else ''

            # Đồng bộ mọi issue khác cùng file và dòng này trong issues_found
            for other in getattr(self, 'issues_found', []):
                if other.get('filepath') == fpath and other.get('line_idx') == l_idx and other is not issue:
                    other['modified'] = cleaned
                    other['is_auto_fixed'] = True
                    if 'orig_category' not in other:
                        other['orig_category'] = other.get('category', '')
                    other['category'] = "Đã sửa tự động"
                    other_orig = other.get('orig_category', '')
                    other['type'] = f"✨ Đã sửa tự động ({other_orig})" if other_orig else "✨ Đã sửa tự động"
                    other['is_warning'] = False
                    other['orig_html'] = o_html
                    other['mod_html'] = m_html
                    other_cats = set(other.get('categories', []))
                    other_cats.update(cats_set)
                    other['categories'] = list(other_cats)

            count += 1

        self.btn_save.setEnabled(True)
        self.lbl_status.setText(f"Đã sửa tự động và đồng bộ thành công {count} dòng vào bộ nhớ!")

    def show_table_context_menu(self, pos):
        selected_indexes = self.table.selectionModel().selectedRows()
        clicked_row = self.table.rowAt(pos.y())
        if clicked_row < 0:
            return

        item = self.table.item(clicked_row, 0)
        if item and item.data(Qt.ItemDataRole.UserRole) == '__LOAD_MORE__':
            self.load_more_items(1500)
            return

        selected_rows = set()
        for index in selected_indexes:
            it = self.table.item(index.row(), 0)
            if it and it.data(Qt.ItemDataRole.UserRole) not in (None, '__LOAD_MORE__'):
                selected_rows.add(index.row())

        if clicked_row not in selected_rows:
            self.table.selectRow(clicked_row)
            selected_rows = {clicked_row}

        count = len(selected_rows)
        if count == 0:
            return

        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #2b2b2b;
                color: #ffffff;
                border: 1px solid #444444;
                padding: 5px;
            }
            QMenu::item {
                padding: 6px 20px 6px 25px;
                border-radius: 3px;
            }
            QMenu::item:selected {
                background-color: #1976D2;
            }
            QMenu::separator {
                height: 1px;
                background-color: #444444;
                margin: 4px 10px;
            }
        """)

        it_first = self.table.item(clicked_row, 0)
        item_id = it_first.data(Qt.ItemDataRole.UserRole) if it_first else None
        iss_target = self.find_issue_by_id(item_id)
        is_name_entity = bool(iss_target and iss_target.get('is_name_entity'))

        action_auto_fix = None
        action_bulk_edit = None
        action_context = None
        action_edit_name = None
        action_sentence_name = None
        action_cap_name = None

        if is_name_entity:
            name_orig = iss_target['original']
            action_edit_name = menu.addAction(f"⚡ Thay thế '{name_orig}' cho TOÀN BỘ truyện...")
            action_sentence_name = menu.addAction(f"🔍 Duyệt & Sửa từng câu chứa '{name_orig}'...")
            action_cap_name = menu.addAction(f"✨ Viết hoa chuẩn tên này cho toàn bộ truyện")
            action_ignore = menu.addAction(f"🚫 Bỏ qua tên này")
            menu.addSeparator()
            action_copy_orig = menu.addAction("📋 Sao chép tên gốc")
            action_copy_mod = menu.addAction("📋 Sao chép tên sửa")
        else:
            action_auto_fix = menu.addAction(f"✨ Sửa tự động {count} dòng đã chọn (Làm sạch TTS)")
            action_bulk_edit = menu.addAction(f"✏️ Sửa thủ công hàng loạt ({count} dòng)...")
            action_ignore = menu.addAction(f"🚫 Bỏ qua {count} dòng này (Không sửa, giữ nguyên gốc)")

            menu.addSeparator()
            action_context = menu.addAction("🔍 Xem ngữ cảnh (10 dòng trước/sau)")
            action_copy_orig = menu.addAction("📋 Sao chép nội dung Bản Gốc")
            action_copy_mod = menu.addAction("📋 Sao chép nội dung Bản Sửa")

        if self.is_ai_busy():
            if action_auto_fix: action_auto_fix.setEnabled(False)
            if action_bulk_edit: action_bulk_edit.setEnabled(False)
            if action_edit_name: action_edit_name.setEnabled(False)
            if action_sentence_name: action_sentence_name.setEnabled(False)
            if action_cap_name: action_cap_name.setEnabled(False)

        action = menu.exec(self.table.viewport().mapToGlobal(pos))
        if not action:
            return

        if action == action_edit_name:
            self.on_cell_double_click(clicked_row, 3)
        elif action == action_sentence_name:
            self.on_cell_double_click(clicked_row, 2)
        elif action == action_cap_name:
            if iss_target:
                old_name = iss_target['original']
                new_name = capitalize_name(old_name)
                if new_name != old_name:
                    rep_lines = replace_name_in_all_files(self.files_data, old_name, new_name)
                    iss_target['modified'] = new_name
                    iss_target['is_manual_edited'] = True
                    disp_type = "✏️ Đã sửa (Viết hoa)"
                    iss_target['type'] = disp_type
                    o_html, m_html = self.get_diff_html(old_name, new_name)
                    iss_target['orig_html'] = o_html
                    iss_target['mod_html'] = m_html
                    orig_item = self.table.item(clicked_row, 2)
                    if orig_item: orig_item.setText(o_html)
                    mod_item = self.table.item(clicked_row, 3)
                    if mod_item:
                        mod_item.setText(m_html)
                        mod_item.setData(Qt.ItemDataRole.UserRole, new_name)
                    type_item = self.table.item(clicked_row, 4)
                    if type_item:
                        type_item.setText(disp_type)
                        type_item.setForeground(QColor("#00E676"))
                        type_item.setFont(QFont("Arial", 9, QFont.Weight.Bold))
                    self.btn_save.setEnabled(True)
                    self.lbl_status.setText(f"Đã chuẩn hóa viết hoa '{old_name}' ➜ '{new_name}' cho toàn bộ truyện ({rep_lines} dòng)!")
        elif action == action_auto_fix:
            self.auto_fix_selected()
        elif action == action_bulk_edit:
            self.bulk_edit_selected()
        elif action == action_ignore:
            self.ignore_selected()
        elif action == action_context:
            item = self.table.item(clicked_row, 0)
            if item:
                item_id = item.data(Qt.ItemDataRole.UserRole)
                issue = self.find_issue_by_id(item_id)
                if issue:
                    lines = self.get_file_lines(issue['filepath'])
                    idx = issue['line_idx']
                    dlg = ContextDialog(self, lines, idx)
                    dlg.exec()
        elif action == action_copy_orig:
            orig_item = self.table.item(clicked_row, 2)
            if orig_item:
                raw_text = orig_item.data(Qt.ItemDataRole.UserRole) or orig_item.text()
                QApplication.clipboard().setText(raw_text)
                self.lbl_status.setText("Đã sao chép nội dung Bản Gốc vào clipboard!")
        elif action == action_copy_mod:
            mod_item = self.table.item(clicked_row, 3)
            if mod_item:
                raw_text = mod_item.data(Qt.ItemDataRole.UserRole) or mod_item.text()
                QApplication.clipboard().setText(raw_text)
                self.lbl_status.setText("Đã sao chép nội dung Bản Sửa vào clipboard!")

    def ignore_selected(self):
        selected_indexes = self.table.selectionModel().selectedRows()
        selected_rows = []
        for index in selected_indexes:
            it = self.table.item(index.row(), 0)
            if it and it.data(Qt.ItemDataRole.UserRole) not in (None, '__LOAD_MORE__'):
                selected_rows.append(index.row())
        selected_rows = sorted(set(selected_rows), reverse=True)
        if not selected_rows: return

        ids_to_remove = []
        for row in selected_rows:
            item = self.table.item(row, 0)
            if item:
                val = item.data(Qt.ItemDataRole.UserRole)
                if val and val != '__LOAD_MORE__':
                    ids_to_remove.append(val)

        if not ids_to_remove: return

        # Khôi phục dữ liệu gốc trong files_data cho các dòng bị bỏ qua
        for issue in self.issues_found:
            if issue["id"] in ids_to_remove:
                fpath = issue.get('filepath')
                l_idx = issue.get('line_idx')
                orig = issue.get('original', '')
                self.update_file_line(fpath, l_idx, orig)

        self.issues_found = [issue for issue in self.issues_found if issue["id"] not in ids_to_remove]

        for row in selected_rows:
            self.table.removeRow(row)

        self.on_table_select()

        if not self.issues_found:
            self.btn_save.setEnabled(False)

    def bulk_edit_selected(self):
        selected_rows = set(index.row() for index in self.table.selectionModel().selectedRows())
        if not selected_rows: return
        
        dialog = CustomEditDialog(
            self, 
            "Sửa Hàng Loạt", 
            f"Bạn đang sửa {len(selected_rows)} dòng.\nNhập nội dung thay thế chung (Để trống = Xóa cả {len(selected_rows)} dòng này):"
        )
        if dialog.exec():
            new_text = dialog.result
            for row in selected_rows:
                item = self.table.item(row, 0)
                item_id = item.data(Qt.ItemDataRole.UserRole)
                issue = self.find_issue_by_id(item_id)
                if issue:
                    issue['modified'] = new_text
                    issue['is_manual_edited'] = True
                    if 'orig_category' not in issue:
                        issue['orig_category'] = issue.get('category', '')
                    orig_cat = issue.get('orig_category', '')
                    disp_type = f"✏️ Đã sửa thủ công ({orig_cat})" if orig_cat else "✏️ Đã sửa thủ công"
                    issue['type'] = disp_type

                    orig_item = self.table.item(row, 2)
                    orig_text = orig_item.data(Qt.ItemDataRole.UserRole)
                    if not orig_text: orig_text = orig_item.text()
                    if not new_text:
                        escaped_orig = orig_text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                        o_html = f"<span style='background-color: #C62828; color: #FFFFFF;'>{escaped_orig}</span>"
                        m_html = "<span style='color: #888888; font-style: italic;'>[Đã xóa dòng]</span>"
                    else:
                        o_html, m_html = self.get_diff_html(orig_text, new_text)
                    
                    issue['orig_html'] = o_html
                    issue['mod_html'] = m_html
                    orig_item.setText(o_html)
                    
                    mod_item = self.table.item(row, 3)
                    mod_item.setText(m_html)
                    mod_item.setData(Qt.ItemDataRole.UserRole, new_text)

                    type_item = self.table.item(row, 4)
                    if type_item:
                        type_item.setText(disp_type)
                        type_item.setForeground(QColor("#00E676"))
                        type_item.setFont(QFont("Arial", 9, QFont.Weight.Bold))

                    # Cập nhật đa chiều categories sau khi sửa
                    _, all_cats, _ = self.get_all_issue_categories(orig_text, original_text=orig_text, modified_text=new_text)
                    cats_set = set(issue.get('categories', []))
                    cats_set.update(all_cats)
                    if orig_cat:
                        cats_set.add(orig_cat)
                    cats_set.add("Đã sửa thủ công")
                    issue['categories'] = list(cats_set)

                    # Đồng bộ ngay lập tức vào files_data trong bộ nhớ
                    fpath = issue.get('filepath')
                    l_idx = issue.get('line_idx')
                    self.update_file_line(fpath, l_idx, new_text)

                    # Đồng bộ mọi issue khác cùng file và dòng này trong issues_found
                    for other in getattr(self, 'issues_found', []):
                        if other.get('filepath') == fpath and other.get('line_idx') == l_idx and other is not issue:
                            other['modified'] = new_text
                            other['is_manual_edited'] = True
                            if 'orig_category' not in other:
                                other['orig_category'] = other.get('category', '')
                            other_orig = other.get('orig_category', '')
                            other['type'] = f"✏️ Đã sửa thủ công ({other_orig})" if other_orig else "✏️ Đã sửa thủ công"
                            other['orig_html'] = o_html
                            other['mod_html'] = m_html
            
            self.btn_save.setEnabled(True)


    def on_cell_double_click(self, row, col):
        if self.is_ai_busy() and col in (2, 3, 4):
            QMessageBox.warning(self, "Đang Xử Lý", "⚠️ Tiến trình AI sửa lỗi đang chạy!\n\nVui lòng đợi hoàn tất trước khi chỉnh sửa dòng.")
            return

        id_item = self.table.item(row, 0)
        if not id_item: return
        item_id = id_item.data(Qt.ItemDataRole.UserRole)
        if item_id == '__LOAD_MORE__':
            self.load_more_items(1500)
            return
        
        issue = self.find_issue_by_id(item_id)
        if not issue: return

        if col in (0, 1): # Tên file hoặc dòng -> Xem toàn văn song song tại đúng dòng đó!
            filepath = issue['filepath']
            line_idx = issue['line_idx']
            if hasattr(self, 'combo_file_filter'):
                idx = self.combo_file_filter.findData(filepath)
                if idx >= 0:
                    self.combo_file_filter.setCurrentIndex(idx)
                else:
                    self.current_filtered_file = filepath
            else:
                self.current_filtered_file = filepath
            self.toggle_view_mode(force_mode=1)
            self.dual_editor_widget.goto_line(line_idx)
            return

        elif col == 2: # Bản gốc
            if issue.get('is_name_entity'):
                dlg = SentenceNameEditDialog(self, issue, self.files_data)
                if dlg.exec() and getattr(dlg, 'applied_count', 0) > 0:
                    new_text = dlg.entry_replace.text().strip()
                    issue['modified'] = new_text
                    issue['is_manual_edited'] = True
                    orig_cat = issue.get('orig_category', '')
                    disp_type = f"✏️ Đã sửa ({orig_cat})" if orig_cat else "✏️ Đã sửa"
                    issue['type'] = disp_type
                    o_html, m_html = self.get_diff_html(issue['original'], new_text)
                    issue['orig_html'] = o_html
                    issue['mod_html'] = m_html
                    orig_item = self.table.item(row, 2)
                    if orig_item: orig_item.setText(o_html)
                    mod_item = self.table.item(row, 3)
                    if mod_item:
                        mod_item.setText(m_html)
                        mod_item.setData(Qt.ItemDataRole.UserRole, new_text)
                    type_item = self.table.item(row, 4)
                    if type_item:
                        type_item.setText(disp_type)
                        type_item.setForeground(QColor("#00E676"))
                        type_item.setFont(QFont("Arial", 9, QFont.Weight.Bold))
                    self.btn_save.setEnabled(True)
                    self.lbl_status.setText(f"Đã thay thế '{issue['original']}' ➜ '{new_text}' trên {dlg.applied_count} câu!")
                return

            lines = self.get_file_lines(issue['filepath'])
            idx = issue['line_idx']
            dlg = ContextDialog(self, lines, idx)
            dlg.exec()

        elif col == 3: # Bản sửa
            if issue.get('is_name_entity'):
                old_name = issue['original']
                current_mod = issue.get('modified', old_name)
                initial_val = current_mod if current_mod != old_name else issue.get('suggested_fix', old_name)
                dialog = CustomEditDialog(self, "Sửa Tên Nhân Vật / Tên Riêng", f"Nhập tên sửa thay thế cho '{old_name}':", initial_val)
                if dialog.exec():
                    new_text = dialog.result.strip() if dialog.result else ""
                    if not new_text or new_text == old_name:
                        return
                    count = issue.get('count', len(issue.get('occurrences', [])))
                    msg_box = QMessageBox(self)
                    msg_box.setWindowTitle("Xác Nhận Thay Thế Tên Riêng")
                    msg_box.setIcon(QMessageBox.Icon.Question)
                    msg_box.setText(
                        f"Bạn vừa sửa tên riêng:\n"
                        f"👉 '{old_name}' ➜ '{new_text}'\n\n"
                        f"Bạn có muốn áp dụng thay thế cho TẤT CẢ các câu trong TOÀN BỘ truyện không?\n"
                        f"(Tìm thấy trong {count} lần lặp)"
                    )
                    btn_all = msg_box.addButton("Thay Thế Toàn Bộ", QMessageBox.ButtonRole.YesRole)
                    btn_single = msg_box.addButton("Chỉ Sửa Dòng Này", QMessageBox.ButtonRole.NoRole)
                    btn_cancel = msg_box.addButton("Hủy Bỏ", QMessageBox.ButtonRole.RejectRole)
                    msg_box.setDefaultButton(btn_all)
                    msg_box.exec()

                    clicked = msg_box.clickedButton()
                    if clicked == btn_cancel:
                        return

                    if clicked == btn_all:
                        rep_lines = replace_name_in_all_files(self.files_data, old_name, new_text)
                        self.lbl_status.setText(f"Đã thay thế '{old_name}' ➜ '{new_text}' cho toàn bộ truyện ({rep_lines} dòng)!")
                    else:
                        rep_lines = 1

                    issue['modified'] = new_text
                    issue['is_manual_edited'] = True
                    orig_cat = issue.get('orig_category', '')
                    disp_type = f"✏️ Đã sửa ({orig_cat})" if orig_cat else "✏️ Đã sửa"
                    issue['type'] = disp_type
                    o_html, m_html = self.get_diff_html(old_name, new_text)
                    issue['orig_html'] = o_html
                    issue['mod_html'] = m_html

                    orig_item = self.table.item(row, 2)
                    if orig_item: orig_item.setText(o_html)
                    mod_item = self.table.item(row, 3)
                    if mod_item:
                        mod_item.setText(m_html)
                        mod_item.setData(Qt.ItemDataRole.UserRole, new_text)
                    type_item = self.table.item(row, 4)
                    if type_item:
                        type_item.setText(disp_type)
                        type_item.setForeground(QColor("#00E676"))
                        type_item.setFont(QFont("Arial", 9, QFont.Weight.Bold))

                    self.btn_save.setEnabled(True)
                return
            mod_item = self.table.item(row, col)
            raw_text = mod_item.data(Qt.ItemDataRole.UserRole)
            if raw_text is None: raw_text = issue['modified']
                
            dialog = CustomEditDialog(self, "Chỉnh sửa thủ công", "Sửa lại nội dung:", raw_text)
            if dialog.exec():
                new_text = dialog.result
                issue['modified'] = new_text
                issue['is_manual_edited'] = True
                if 'orig_category' not in issue:
                    issue['orig_category'] = issue.get('category', '')
                orig_cat = issue.get('orig_category', '')
                disp_type = f"✏️ Đã sửa thủ công ({orig_cat})" if orig_cat else "✏️ Đã sửa thủ công"
                issue['type'] = disp_type
                
                # Cập nhật HTML bôi vàng
                orig_item = self.table.item(row, 2)
                orig_text = orig_item.data(Qt.ItemDataRole.UserRole)
                if not orig_text: orig_text = orig_item.text()
                if not new_text:
                    escaped_orig = orig_text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    o_html = f"<span style='background-color: #C62828; color: #FFFFFF;'>{escaped_orig}</span>"
                    m_html = "<span style='color: #888888; font-style: italic;'>[Đã xóa dòng]</span>"
                else:
                    o_html, m_html = self.get_diff_html(orig_text, new_text)
                
                issue['orig_html'] = o_html
                issue['mod_html'] = m_html
                orig_item.setText(o_html)
                mod_item.setText(m_html)
                mod_item.setData(Qt.ItemDataRole.UserRole, new_text)

                type_item = self.table.item(row, 4)
                if type_item:
                    type_item.setText(disp_type)
                    type_item.setForeground(QColor("#00E676"))
                    type_item.setFont(QFont("Arial", 9, QFont.Weight.Bold))

                # Đồng bộ ngay lập tức vào files_data trong bộ nhớ
                fpath = issue.get('filepath')
                l_idx = issue.get('line_idx')
                self.update_file_line(fpath, l_idx, new_text)

                # Đồng bộ mọi issue khác cùng file và dòng này trong issues_found
                for other in getattr(self, 'issues_found', []):
                    if other.get('filepath') == fpath and other.get('line_idx') == l_idx and other is not issue:
                        other['modified'] = new_text
                        other['is_manual_edited'] = True
                        if 'orig_category' not in other:
                            other['orig_category'] = other.get('category', '')
                        other_orig = other.get('orig_category', '')
                        other['type'] = f"✏️ Đã sửa thủ công ({other_orig})" if other_orig else "✏️ Đã sửa thủ công"
                        other['orig_html'] = o_html
                        other['mod_html'] = m_html

                self.btn_save.setEnabled(True)

    def save_files(self):
        if self.is_ai_busy():
            QMessageBox.warning(self, "Đang Xử Lý", "⚠️ Tiến trình AI sửa lỗi đang chạy! Vui lòng đợi hoàn tất trước khi lưu file.")
            return

        if not self.issues_found and not getattr(self, 'manually_edited_files', set()):
            QMessageBox.information(self, "Thông báo", "Không có nội dung thay đổi nào để lưu!")
            return

        total_files = len(self.files_data)
        count_issues = len(self.issues_found)

        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Xác Nhận Lưu File")
        msg_box.setIcon(QMessageBox.Icon.Question)
        msg_box.setText(
            f"Bạn có chắc chắn muốn lưu đè các nội dung đã chuẩn hóa vào {total_files} file truyện gốc không?\n\n"
            f"• Tổng số dòng phát hiện/xử lý: {count_issues:,} dòng\n"
            f"⚠️ Lưu ý: Thao tác này sẽ ghi đè trực tiếp các thay đổi xuống các file trên ổ đĩa.\n"
            f"(Sau khi lưu, bạn vẫn có thể nhấn nút '↩ Hoàn tác Lưu' để khôi phục lại file gốc nếu muốn)."
        )
        btn_yes = msg_box.addButton("Lưu Ngay", QMessageBox.ButtonRole.YesRole)
        btn_no = msg_box.addButton("Hủy Bỏ", QMessageBox.ButtonRole.NoRole)
        msg_box.setDefaultButton(btn_no)
        msg_box.setWindowFlags(msg_box.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        msg_box.exec()
        if msg_box.clickedButton() != btn_yes:
            return

        self._disable_all_buttons()
        
        # Sao lưu nhanh bằng comprehension (không dùng deepcopy ngốn RAM)
        self._backup_files_data = {k: list(v) for k, v in self.files_data.items()}
        
        def task(progress_emit, status_emit):
            status_emit("Đang áp dụng thay đổi vào bộ nhớ...")
            # Gom nhóm theo (filepath, line_idx) với độ ưu tiên tuyệt đối:
            # is_manual_edited (ưu tiên 1) > is_auto_fixed (ưu tiên 2) > unedited issue (ưu tiên 3)
            final_mods = {}
            for issue in self.issues_found:
                fpath = issue.get('filepath')
                l_idx = issue.get('line_idx')
                if not fpath or l_idx is None:
                    continue
                if fpath in getattr(self, 'manually_edited_files', set()):
                    continue
                norm_p = os.path.normcase(os.path.abspath(fpath))
                key = (norm_p, l_idx)
                if key not in final_mods:
                    final_mods[key] = (fpath, l_idx, issue)
                else:
                    _, _, curr_iss = final_mods[key]
                    if issue.get('is_manual_edited') and not curr_iss.get('is_manual_edited'):
                        final_mods[key] = (fpath, l_idx, issue)
                    elif issue.get('is_auto_fixed') and not (curr_iss.get('is_manual_edited') or curr_iss.get('is_auto_fixed')):
                        final_mods[key] = (fpath, l_idx, issue)

            for (norm_p, l_idx), (fpath, line_idx, issue) in final_mods.items():
                if fpath in self.files_data and 0 <= line_idx < len(self.files_data[fpath]):
                    mod = issue.get('modified', '')
                    if mod == '':
                        self.files_data[fpath][line_idx] = ''
                    else:
                        self.files_data[fpath][line_idx] = mod.rstrip('\r\n') + '\n'

            success = 0
            total_files = len(self.files_data)
            progress_emit(0)
            
            for file_idx, (filepath, lines) in enumerate(self.files_data.items()):
                filename = os.path.basename(filepath)
                status_emit(f"Đang lưu file: {filename}")
                try:
                    cleaned_lines = []
                    prev_blank = False
                    for l in lines:
                        if l == '':
                            continue
                        is_blank = (l.strip() == '')
                        if is_blank and prev_blank:
                            continue
                        cleaned_lines.append(l)
                        prev_blank = is_blank

                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.writelines(cleaned_lines)
                    success += 1
                except Exception as e:
                    print(f"Lỗi lưu: {e}")
                    
                progress_emit(((file_idx + 1) / max(1, total_files)) * 100)
            return success
            
        self.worker = WorkerThread(task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(self._on_save_files_done)
        self.worker.start()

    def _on_save_files_done(self, success):
        if success is not None:
            QMessageBox.information(self, "Thành công", f"Đã lưu đè thay đổi lên {success} file gốc thành công!")
            self.issues_found.clear()
            self._restore_buttons_state()
            if hasattr(self, 'btn_undo'):
                self.btn_undo.setEnabled(True)
            self.refresh_table()

    def undo_last_save(self):
        if not hasattr(self, '_backup_files_data') or not self._backup_files_data:
            QMessageBox.warning(self, "Lỗi", "Không có dữ liệu để hoàn tác!")
            return
            
        self._disable_all_buttons()
        def task(progress_emit, status_emit):
            status_emit("Đang khôi phục dữ liệu từ bản sao lưu...")
            import copy
            self.files_data = {k: list(v) for k, v in self._backup_files_data.items()}
            
            success = 0
            total_files = len(self.files_data)
            progress_emit(0)
            
            for file_idx, (filepath, lines) in enumerate(self.files_data.items()):
                filename = os.path.basename(filepath)
                status_emit(f"Đang khôi phục file: {filename}")
                try:
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.writelines(lines)
                    success += 1
                except Exception as e:
                    print(f"Lỗi khôi phục: {e}")
                progress_emit(((file_idx + 1) / max(1, total_files)) * 100)
            return success
            
        self.worker = WorkerThread(task)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished.connect(self._on_undo_done)
        self.worker.start()

    def _on_undo_done(self, success):
        if success is not None:
            QMessageBox.information(self, "Thành công", f"Đã hoàn tác và khôi phục {success} file gốc!")
            self._backup_files_data = None
            self._restore_buttons_state()
            if hasattr(self, 'btn_undo'):
                self.btn_undo.setEnabled(False)
            self.issues_found.clear()
            self.refresh_table()

def main():
    app = QApplication(sys.argv)
    window = TextCleanerApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
