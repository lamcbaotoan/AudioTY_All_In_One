# -*- coding: utf-8 -*-
"""
AudioYT - Hệ Thống Dịch Kịch Bản AI & VietPhrase Siêu Tốc
Tác giả / Bản quyền: Lâm Chủ Bảo Toàn (lamchubaotoan@gmail.com)
Đường dẫn: tooldichtruyen.py

Bản nâng cấp toàn diện:
- Tích hợp động cơ Vietphrase & QuickTranslator Thuần Python (Pure Python) siêu tốc (30.000 - 70.000 ký tự/giây).
- Không phụ thuộc bên ngoài: Chạy 100% offline không cần QTServer.exe hay .NET runtime.
- Kế thừa toàn bộ logic cốt lõi từ QuickTranslator + HachimiMT (ngocdang8311/hachimimt-colab):
  + Chuẩn hóa xưng hô Hán-Việt neo nguồn ZH (HachimiMT honorific normalization).
  + Nhận diện thể loại truyện tự động (Tiên hiệp/Cổ trang vs Đô thị/Hiện đại).
  + Chuẩn hóa tiêu đề chương (Đệ N Chương -> Chương N) chuyển đổi số Hán sang số Ả Rập.
  + Đảo ngữ tiếng Việt mượt mà (tính từ/danh từ, sở hữu cách "của", vị trí thân thể).
  + Định dạng hội thoại tiểu thuyết chuẩn (ngoặc kép thoại, ngắt đoạn, viết hoa đầu câu).
  + Hỗ trợ thêm nhanh tên riêng (Names) và nạp nóng (hot-reload) tức thời.
- Giao diện 2 Tab hiện đại chuẩn AudioYT:
  + Tab 1: 📝 Dịch Trực Tiếp (Văn bản gốc <-> Bản dịch song song, Ctrl+Enter dịch ngay)
  + Tab 2: 📁 Dịch Hàng Loạt (Quản lý hàng đợi, quét file truyện theo thư mục, xuất file hàng loạt)
"""

import os
import sys
import time
import json
import re
import requests
import warnings
from typing import Dict, List, Tuple, Optional, Set

warnings.filterwarnings("ignore", category=UserWarning)

try:
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QFileDialog,
    QMessageBox, QTextEdit, QProgressBar, QGroupBox, QCheckBox,
    QComboBox, QSplitter, QListWidget, QListWidgetItem, QInputDialog,
    QTabWidget, QPlainTextEdit, QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QIcon, QColor, QKeySequence, QShortcut

try:
    import quick_input_helper
    quick_input_helper.enable_quick_input_buttons()
except Exception:
    pass

try:
    import zhconv
    ZHCONV_AVAILABLE = True
except ImportError:
    zhconv = None
    ZHCONV_AVAILABLE = False

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def get_session_file() -> str:
    candidates = [
        os.path.join(SCRIPT_DIR, "caidataudio"),
        os.path.join(SCRIPT_DIR, "BUILD PROJECT", "AudioTY", "caidataudio"),
        os.path.join(r"C:\audioYT", "caidataudio"),
    ]
    for d in candidates:
        sess = os.path.join(d, "session_dichtruyen.json")
        if os.path.exists(sess):
            return sess
    target = os.path.join(SCRIPT_DIR, "caidataudio")
    os.makedirs(target, exist_ok=True)
    return os.path.join(target, "session_dichtruyen.json")


SESSION_FILE = get_session_file()


def natural_sort_key(s: str):
    """Sắp xếp tự nhiên theo chữ số cho tên tập tin văn bản"""
    return [int(text) if text.isdigit() else text.lower() for text in re.split(r'(\d+)', s)]


# ===========================================================================
# 1. TÍN HIỆU THỂ LOẠI & CHUẨN HÓA XƯNG HÔ HÁN-VIỆT (HACHIMIMT ENGINE)
# ===========================================================================
HARD_CLASSICAL_SIGNALS = (
    "修士", "修真", "修仙", "元婴", "金丹", "筑基", "真君", "法宝", "丹药", "灵气",
    "仙人", "仙子", "剑修", "渡劫", "结丹", "化神", "真人", "道君", "宗门", "灵根",
    "本座", "贫道", "道友", "天劫", "神识", "真元", "灵石", "符箓", "阵法", "飞剑",
    "皇帝", "王爷", "陛下", "皇后", "太后", "公主", "太子", "侯爷", "世子",
    "江湖", "武林", "内力", "剑客", "掌门", "少侠", "师尊", "师父", "前辈",
    "师兄", "师弟", "师姐", "师妹", "师叔", "师伯", "师祖", "徒儿", "斗气", "异火",
    "斗帝", "斗者", "斗尊", "斗圣", "魔兽", "斗皇", "斗王", "斗灵", "魂殿", "炼药师",
)

HARD_MODERN_SIGNALS = (
    "公司", "大学", "高中", "初中", "小学", "学校", "老师", "班主任", "同学", "学生",
    "课堂", "上课", "课程", "高一", "高二", "高三", "面试", "招生", "学费", "补习班",
    "电话", "手机", "电脑", "网络", "汽车", "地铁", "飞机", "酒店", "警察", "医院",
    "护士", "短信", "微信", "视频", "直播", "电视", "银行", "信用卡", "互联网",
    "程序", "软件", "老板", "经理", "项目", "咖啡", "贷款", "借款", "逾期",
    "财务公司", "平台", "总裁", "董事长", "办公室",
)


def classify_genre(text: str) -> str:
    """Phân loại thể loại văn bản dựa trên từ vựng tiếng Trung"""
    if not text:
        return "classical"
    classical_hits = sum(1 for term in HARD_CLASSICAL_SIGNALS if term in text)
    modern_hits = sum(1 for term in HARD_MODERN_SIGNALS if term in text)
    if classical_hits > modern_hits:
        return "classical"
    elif modern_hits > classical_hits:
        return "modern"
    elif classical_hits > 0:
        return "classical"
    return "classical"


_BOUNDARY_CHARS = r"\wÀ-ỹ"

HONORIFIC_RAW_MAP = {
    # Cụm blacklist: KHÔNG được coi là xưng hô đơn lẻ (tránh chia nhỏ nhầm)
    "哥们": {"hv": None}, "哥们儿": {"hv": None}, "哥儿们": {"hv": None},
    "大哥大": {"hv": None}, "弟媳": {"hv": None}, "弟妹": {"hv": None},
    "小姐": {"hv": None}, "大嫂": {"hv": None}, "嫂子": {"hv": None}, "嫂": {"hv": None},
    "我们": {"hv": None}, "咱们": {"hv": None}, "你们": {"hv": None},
    "他们": {"hv": None}, "她们": {"hv": None}, "我校": {"hv": None}, "我司": {"hv": None},
    "我国": {"hv": None}, "我方": {"hv": None}, "我院": {"hv": None},

    # Đồng môn tu tiên & Tông môn
    "师兄": {"hv": "sư huynh", "drift": ["sư ca", "sư anh"], "tier": "kinship"},
    "师弟": {"hv": "sư đệ", "drift": ["sư em"], "tier": "kinship"},
    "师姐": {"hv": "sư tỷ", "drift": ["sư chị"], "tier": "kinship"},
    "师妹": {"hv": "sư muội", "drift": ["sư em"], "tier": "kinship"},
    "师叔": {"hv": "sư thúc", "drift": [], "tier": "kinship"},
    "师伯": {"hv": "sư bá", "drift": [], "tier": "kinship"},
    "师祖": {"hv": "sư tổ", "drift": [], "tier": "kinship"},
    "师尊": {"hv": "sư tôn", "drift": [], "tier": "kinship"},
    "师父": {"hv": "sư phụ", "drift": [], "tier": "kinship"},
    "徒儿": {"hv": "đồ nhi", "drift": [], "tier": "kinship"},
    "前辈": {"hv": "tiền bối", "drift": [], "tier": "kinship"},
    "晚辈": {"hv": "vãn bối", "drift": [], "tier": "kinship"},
    "本座": {"hv": "bản tọa", "drift": [], "tier": "kinship"},
    "道友": {"hv": "đạo hữu", "drift": [], "tier": "kinship"},

    # Cặp danh xưng
    "姐妹": {"hv": "tỷ muội", "drift": ["chị em"], "tier": "kinship"},
    "兄弟": {"hv": "huynh đệ", "drift": ["anh em"], "tier": "kinship"},
    "兄妹": {"hv": "huynh muội", "drift": ["anh em"], "tier": "kinship"},
    "姐弟": {"hv": "tỷ đệ", "drift": ["chị em"], "tier": "kinship"},
    "师徒": {"hv": "sư đồ", "drift": [], "tier": "kinship"},

    # Thân tộc đôi
    "姐姐": {"hv": "tỷ tỷ", "drift": ["chị gái", "chị"], "tier": "kinship"},
    "妹妹": {"hv": "muội muội", "drift": ["em gái"], "tier": "kinship"},
    "哥哥": {"hv": "ca ca", "drift": ["anh trai", "anh"], "tier": "kinship"},
    "弟弟": {"hv": "đệ đệ", "drift": ["em trai"], "tier": "kinship"},

    # Titles
    "大哥": {"hv": "đại ca", "drift": ["anh cả", "anh lớn", "anh hai"], "tier": "kinship"},
    "公子": {"hv": "công tử", "drift": [], "tier": "kinship"},
    "姑娘": {"hv": "cô nương", "drift": [], "tier": "kinship"},

    # Đại từ xưng hô
    "你": {"hv": "ngươi", "drift": ["cậu", "bạn", "mày"], "tier": "pronoun"},
    "您": {"hv": "ngài", "drift": ["ông", "bác"], "tier": "pronoun"},
    "他": {"hv": "hắn", "drift": ["anh ấy", "anh ta", "cậu ấy", "cậu ta", "gã"], "tier": "pronoun"},
    "她": {"hv": "nàng", "drift": ["cô ấy", "cô ta", "ả"], "tier": "pronoun"},
    "我": {"hv": "ta", "drift": ["tôi", "tớ"], "tier": "pronoun"},
}

_HONORIFIC_TERMS_BY_LEN = sorted(HONORIFIC_RAW_MAP.keys(), key=len, reverse=True)


def normalize_honorifics(
    zh_text: str,
    vi_text: str,
    mode: str = "safe",
    genre: Optional[str] = None
) -> str:
    """Chuẩn hóa xưng hô Hán-Việt cho bản dịch dựa theo neo nguồn tiếng Trung (HachimiMT)"""
    if mode == "off" or not zh_text or not vi_text:
        return vi_text

    if genre is None or genre == "auto":
        is_classical = (classify_genre(zh_text) == "classical")
    else:
        is_classical = (genre == "classical")

    apply_kinship = True
    apply_pronouns = (mode == "strict" and is_classical)

    mentions: List[str] = []
    i = 0
    zh_len = len(zh_text)
    while i < zh_len:
        matched = ""
        for term in _HONORIFIC_TERMS_BY_LEN:
            if zh_text.startswith(term, i):
                matched = term
                break
        if matched:
            mentions.append(matched)
            i += len(matched)
        else:
            i += 1

    if not mentions:
        return vi_text

    for term in mentions:
        entry = HONORIFIC_RAW_MAP.get(term)
        if not entry:
            continue
        hv = entry.get("hv")
        if not hv:
            continue

        tier = entry.get("tier", "kinship")
        if tier == "pronoun" and not apply_pronouns:
            continue
        if tier == "kinship" and not apply_kinship:
            continue

        drifts = entry.get("drift", [])
        for d in drifts:
            pattern = rf"(?<![{_BOUNDARY_CHARS}])(" + re.escape(d) + rf")(?![{_BOUNDARY_CHARS}])"

            def _repl(m):
                orig = m.group(0)
                if orig.isupper():
                    return hv.upper()
                elif orig[0].isupper():
                    return hv.capitalize()
                return hv

            vi_text = re.sub(pattern, _repl, vi_text, flags=re.IGNORECASE)

    return vi_text


# ===========================================================================
# 2. CHUẨN HÓA VĂN BẢN TRUYỆN & ĐẢO NGỮ
# ===========================================================================
def clean_chinese_raw(text: str) -> str:
    """Dọn rác chống copy web Trung Quốc trước khi nạp vào engine dịch"""
    if not text:
        return ""

    lines = text.split('\n')
    cleaned = []
    for line in lines:
        if len(line) > 5:
            special_count = sum(1 for c in line if c in '@#$%^&*()_+-=[]{}|\\<>/¤●＊;:\'\",.!?~`')
            if special_count / len(line) > 0.10:
                continue

        if re.search(
            r'(哭象网|正版|首发|看正版|cQKhốc|Nhìn.*Đang|Đang.*Bản|Bản\s*chương.*Đoạn|Chương.*Đoạn.*bên trên|'
            r'Chánh bản|Mạng lưới|Miễn\s*Phí|Đọc\s*tiểu\s*thuyết|无弹窗|顶点小说|笔趣阁|番茄小说|起点中文网)',
            line,
            flags=re.IGNORECASE
        ):
            continue

        cleaned.append(line)
    text = '\n'.join(cleaned)
    text = re.sub(r'(?is)Ta mỗi ngày thông lệ công tác.*?lạ lẫm thúc thúc[^\n]*\n?', '', text)
    return text


def format_novel_text(text: str) -> str:
    """Định dạng văn bản truyện chuẩn: dấu câu, hội thoại, ngắt đoạn và viết hoa đầu câu"""
    if not text:
        return ""

    text = text.replace("，", ", ").replace("。", ". ").replace("：", ": ").replace("！", "! ").replace("？", "? ")
    text = text.replace("“", "\"").replace("”", "\"").replace("‘", "'").replace("’", "'").replace("（", "(").replace("）", ")").replace("；", "; ")
    text = text.replace("「", "\"").replace("」", "\"").replace("『", "\"").replace("』", "\"").replace("【", "[").replace("】", "]")
    text = text.replace("! ! !", "!!!").replace("! !", "!!").replace("? ? ?", "???").replace("? ?", "??").replace(". . .", "...")

    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\s+([,.:;!?])', r'\1', text)
    text = re.sub(r'([,.:;!?])(?=[a-zA-ZÀ-Ỹà-ỹ0-9])', r'\1 ', text)
    text = re.sub(r'([:!?.,])\s*"', r'\1 "', text)
    text = re.sub(r'([.!?,\wÀ-ỹ])\s+"', r'\1"', text)
    text = re.sub(r'([.!?])"\s+(?=[A-ZĐÁÀẢÃẠÂẤẦẨẪẬĂẮẰẲẴẶÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴ])', r'\1"\n\n', text)
    text = re.sub(r'([.!?])\s+(?="[a-zA-ZÀ-Ỹà-ỹ])', r'\1\n\n', text)

    text = re.sub(r'([.!?]) +(?=[A-ZĐÁÀẢÃẠÂẤẦẨẪẬĂẮẰẲẴẶÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴ])', r'\1\n', text)
    pars = [p.strip() for p in text.split('\n') if p.strip()]
    formatted = "\n\n".join(pars)

    formatted = re.sub(
        r'(^|[.!?:]\s*)([\s"“”\'‘\-「』『》〈《【】\[\]]*)([a-zà-ỹ])',
        lambda x: x.group(1) + x.group(2) + x.group(3).upper(),
        formatted,
        flags=re.MULTILINE
    )
    return formatted


def optimize_convert_rules(text: str) -> str:
    """Thuật toán dọn dẹp lỗi & đảo ngữ tiếng Việt sau khi dịch"""
    if not text:
        return ""

    text = re.sub(
        r'[^\n]*(Khốc.*?Tượng|Chánh bản|Mạng lưới.*?Xuất ra|首发|正版|Nhìn.*?Đang|Đang.*?Bản|Bản.*?chương.*?Đoạn)[^\n]*\n?',
        '',
        text,
        flags=re.IGNORECASE
    )

    text = text.replace("了", " rồi")
    text = text.replace("的", " của ")
    text = text.replace("着", " đang ")
    text = re.sub(r' +', ' ', text)

    # Dính chữ và số (140Chút -> 140 chút)
    text = re.sub(r'(\d+)([a-zA-ZÀ-Ỹà-ỹ])', r'\1 \2', text)

    # Đa nghĩa {nghĩa 1:nghĩa 2} -> Lấy nghĩa 1
    text = re.sub(r'\{([^}:]+):[^}]+\}', r'\1', text)
    text = re.sub(r'([a-zA-Zà-ỹ]+):([a-zA-Zà-ỹ]+)', r'\1', text)

    fixes = {
        "Nước Muội": "Thủy Muội", "nước muội": "Thủy Muội",
        "Thu Cây phong": "Thu Phong", "thu cây phong": "Thu Phong",
        "Lãnh phong": "Lãnh Phong", "lãnh phong": "Lãnh Phong",
        "làm hai người lúc": "lúc hai người",
        "Đổi vì": "Đổi thành",
        "mổ heo đại đao": "đại đao mổ heo",
        "đại đồ lười ca ca": "đại ca lười biếng",
        "vị này ta": "vị gia này",
        "lóe ra trứ": "lóe lên",
        "lóe lên trứ": "lóe lên",
        "sáng lên trứ": "sáng lên",
        "nhìn trứ": "nhìn",
        "nghe trứ": "nghe",
        "nói trứ": "nói",
        "cười trứ": "cười",
        "khóc trứ": "khóc",
        "chạy trứ": "chạy",
        "mang trứ": "mang theo",
        "tưởng không tưởng": "có muốn hay không",
        "tưởng tưởng": "nghĩ nghĩ",
        "biến cường": "mạnh lên",
        "thương lão thanh âm": "thanh âm già nua",
        "thương lão": "già nua",
        "thầm nghĩ trong lòng": "trong lòng thầm nghĩ",
    }
    for wrong, right in fixes.items():
        text = text.replace(wrong, right)

    subjects = r'(hắn|nàng|y|ngươi|ta|nó|bọn hắn|bọn họ|chúng nó|[A-ZĐÁÀẢÃẠÂẤẦẨẪẬĂẮẰẲẴẶÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴ][a-zà-ỹ]+)'
    pos_words = r'(trên tay|dưới chân|trong lòng|trong mắt|trên mặt|trên người|trong ngực|bên tai|sau lưng|trước mặt|trên đầu|bên người)'
    text = re.sub(rf'\b{subjects}\s+{pos_words}\b', r'\2 \1', text, flags=re.IGNORECASE)

    text = re.sub(
        r'(?i)(làm (?:cho )?người (?:ta )?(?:sợ hãi|kinh ngạc|rung động|tuyệt vọng|hít thở không thông|nghẹt thở|kinh tủng|ngạc nhiên|e ngại|chấn động|phát cuồng|thất sắc|sợ hãi thán phục))\s+(năng lượng|khí tức|sức mạnh|uy áp|khí thế|sát khí|ánh mắt|linh lực|âm thanh|thanh âm|khí tràng|dao động|bạo phát)',
        r'\2 \1',
        text
    )

    body_attrs = r'(thân thể|dáng người|ngữ khí|tung tích|ánh mắt|khuôn mặt|thực lực|bụng|lưng|tay|chân|đầu|miệng mũi|miệng|mắt|tai|mũi|vai|cổ|ngực|eo|tóc|da|máu|xương|linh hồn|ký ức|tâm tư|cảm xúc|tính cách|giọng nói|hơi thở|bóng dáng|dáng vẻ|vị trí|phương hướng|sức mạnh|năng lực|tu vi|cảnh giới|linh lực|lời nói|lời|hành động|suy nghĩ|câu nói|biểu tình|thần sắc|sắc mặt|mẫu thân|phụ thân|sư phụ|tỷ muội|huynh đệ)'
    obj = r'(' + body_attrs + r')'

    verbs = r'(nói|làm|đi|nhìn|nghe|cười|khóc|chạy|đánh|giết|vừa|mới|đã|đang|sẽ|vẫn|cũng|cứ)'
    text = re.sub(r'\bcủa\s+' + verbs + r'\b', r'\1', text, flags=re.IGNORECASE)
    text = re.sub(rf'\b{subjects}\s+của\s+{obj}\b', r'\2 của \1', text)

    return format_novel_text(text)


def chunk_text_overlapping(text: str, max_chars: int) -> List[str]:
    """Phân tách văn bản thành các chunk nhỏ không cắt ngang đoạn văn"""
    paragraphs = text.split('\n')
    chunks = []
    current_chunk = ""

    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        if len(current_chunk) + len(p) + 1 > max_chars and current_chunk:
            chunks.append(current_chunk.strip())
            current_chunk = p + "\n"
        else:
            current_chunk += p + "\n"

    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    return chunks


# ===========================================================================
# 3. PURE PYTHON VIETPHRASE & QUICKTRANSLATOR ENGINE
# ===========================================================================
CN_NUMS = {
    '零': 0, '〇': 0, '○': 0, '0': 0,
    '一': 1, '二': 2, '两': 2, '兩': 2, '1': 1, '2': 2,
    '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9,
    '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9
}

def is_cjk(ch: str) -> bool:
    if not ch:
        return False
    code = ord(ch)
    return (
        (0x4E00 <= code <= 0x9FFF) or
        (0x3400 <= code <= 0x4DBF) or
        (0x20000 <= code <= 0x2A6DF) or
        (0xF900 <= code <= 0xFAFF)
    )

def chinese_number_to_int(s: str) -> int:
    s = s.strip()
    if s.isdigit():
        return int(s)
    if not any(u in s for u in ('十', '拾', '百', '佰', '千', '仟', '万', '萬', '亿', '億')):
        res_str = ''.join(str(CN_NUMS.get(c, c)) for c in s)
        if res_str.isdigit():
            return int(res_str)

    section = 0
    number = 0
    temp = 0
    for ch in s:
        if ch in CN_NUMS:
            temp = CN_NUMS[ch]
        elif ch in ('十', '拾'):
            temp = 1 if temp == 0 else temp
            section += temp * 10
            temp = 0
        elif ch in ('百', '佰'):
            temp = 1 if temp == 0 else temp
            section += temp * 100
            temp = 0
        elif ch in ('千', '仟'):
            temp = 1 if temp == 0 else temp
            section += temp * 1000
            temp = 0
        elif ch in ('万', '萬'):
            section = (section + temp) * 10000
            number += section
            section = 0
            temp = 0
        elif ch in ('亿', '億'):
            section = (section + temp) * 100000000
            number += section
            section = 0
            temp = 0
    number += section + temp
    return number

def convert_chapter_headings(text: str) -> str:
    unit_map = {
        '章': 'Chương', '节': 'Tiết', '節': 'Tiết', '回': 'Hồi',
        '卷': 'Quyển', '部': 'Bộ', '集': 'Tập', '篇': 'Phần'
    }
    def _replace_heading(m):
        prefix = m.group(1) or ""
        num_str = m.group(2)
        unit = m.group(3)
        unit_vi = unit_map.get(unit, 'Chương')
        try:
            num = chinese_number_to_int(num_str)
        except Exception:
            num = num_str
        return f"{prefix}{unit_vi} {num}"

    pattern = r'(^|[ \t\n\r])第([0-9零〇一二两兩三四五六七八九十拾百佰千仟万萬]+)([章节節回卷部集篇])'
    return re.sub(pattern, _replace_heading, text)


class VietphraseEngine:
    """Động cơ dịch thuật Vietphrase & QuickTranslator Pure Python siêu tốc"""
    _instance = None

    @classmethod
    def get_instance(cls, dict_dir: Optional[str] = None):
        if cls._instance is None:
            cls._instance = VietphraseEngine(dict_dir)
        elif dict_dir and dict_dir != cls._instance.dict_dir:
            cls._instance.set_dict_dir(dict_dir)
        return cls._instance

    def __init__(self, dict_dir: Optional[str] = None):
        self.dict_dir = dict_dir or self._find_default_dict_dir()
        self.vietphrase_dict: Dict[str, str] = {}
        self.names_dict: Dict[str, str] = {}
        self.names_phu_dict: Dict[str, str] = {}
        self.phien_am_dict: Dict[str, str] = {}
        self.user_dict: Dict[str, str] = {}
        self.is_loaded = False
        self.max_phrase_len = 20

    def _find_default_dict_dir(self) -> str:
        candidates = [
            os.path.join(SCRIPT_DIR, "caidataudio", "tudien"),
            os.path.join(SCRIPT_DIR, "BUILD PROJECT", "AudioTY", "caidataudio", "tudien"),
            os.path.join(SCRIPT_DIR, "QuickTranslator-ngoctay", "QTServer"),
            os.path.join(r"C:\audioYT", "caidataudio", "tudien"),
        ]
        for c in candidates:
            if os.path.exists(c) and (os.path.exists(os.path.join(c, "Vietphrase.txt")) or os.path.exists(os.path.join(c, "VietPhrase.txt"))):
                return c
        target = os.path.join(SCRIPT_DIR, "caidataudio", "tudien")
        os.makedirs(target, exist_ok=True)
        return target

    def set_dict_dir(self, dict_dir: str):
        if dict_dir and os.path.exists(dict_dir):
            self.dict_dir = dict_dir
            self.load_dictionaries(force_reload=True)

    def _read_dict_file(self, file_path: str, is_name: bool = False) -> Dict[str, str]:
        d = {}
        if not os.path.exists(file_path):
            return d
        for enc in ['utf-8-sig', 'utf-8', 'utf-16', 'utf-16-le', 'cp1258']:
            try:
                with open(file_path, 'r', encoding=enc, errors='ignore') as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith('#'):
                            continue
                        if '=' in line:
                            parts = line.split('=', 1)
                            key = parts[0].strip()
                            if not key:
                                continue
                            val = parts[1].strip().split('/')[0].strip()
                            if is_name:
                                words = val.split()
                                val = ' '.join(w.capitalize() for w in words)
                            d[key] = val
                return d
            except Exception:
                continue
        return d

    def load_dictionaries(self, force_reload: bool = False):
        if self.is_loaded and not force_reload:
            return

        os.makedirs(self.dict_dir, exist_ok=True)

        vp_path = os.path.join(self.dict_dir, "Vietphrase.txt")
        if not os.path.exists(vp_path):
            vp_path = os.path.join(self.dict_dir, "VietPhrase.txt")
        self.vietphrase_dict = self._read_dict_file(vp_path)

        names_path = os.path.join(self.dict_dir, "Names.txt")
        self.names_dict = self._read_dict_file(names_path, is_name=True)

        names_phu_path = os.path.join(self.dict_dir, "NamesPhu.txt")
        self.names_phu_dict = self._read_dict_file(names_phu_path, is_name=True)

        pa_path = os.path.join(self.dict_dir, "ChinesePhienAmWords.txt")
        self.phien_am_dict = self._read_dict_file(pa_path)

        user_dict_path = os.path.join(self.dict_dir, "TuDienNguoiDung.txt")
        self.user_dict = self._read_dict_file(user_dict_path, is_name=True)

        all_keys = list(self.vietphrase_dict.keys()) + list(self.names_dict.keys())
        if all_keys:
            self.max_phrase_len = min(25, max(len(k) for k in all_keys[:10000]))

        self.is_loaded = True

    def add_name_quick(self, zh_name: str, vi_name: str) -> bool:
        zh_name = zh_name.strip()
        vi_name = vi_name.strip()
        if not zh_name or not vi_name:
            return False

        words = vi_name.split()
        vi_name_cap = ' '.join(w.capitalize() for w in words)

        self.names_dict[zh_name] = vi_name_cap
        self.user_dict[zh_name] = vi_name_cap

        user_dict_path = os.path.join(self.dict_dir, "TuDienNguoiDung.txt")
        try:
            with open(user_dict_path, 'a', encoding='utf-8') as f:
                f.write(f"\n{zh_name}={vi_name_cap}")
            return True
        except Exception:
            return False

    def get_stats(self) -> Dict[str, int]:
        if not self.is_loaded:
            self.load_dictionaries()
        return {
            "Vietphrase": len(self.vietphrase_dict),
            "Names": len(self.names_dict),
            "NamesPhu": len(self.names_phu_dict),
            "PhienAm": len(self.phien_am_dict),
            "UserDict": len(self.user_dict),
        }

    def translate_segment(self, segment: str, prioritize_names: bool = True) -> str:
        if not segment:
            return ""
        if not self.is_loaded:
            self.load_dictionaries()

        n = len(segment)
        res: List[str] = []
        i = 0
        max_l = self.max_phrase_len

        vp = self.vietphrase_dict
        names = self.names_dict
        names_phu = self.names_phu_dict
        phienam = self.phien_am_dict
        user_d = self.user_dict

        while i < n:
            ch = segment[i]
            if is_cjk(ch):
                matched = False
                limit = min(max_l, n - i)

                for l in range(limit, 0, -1):
                    sub = segment[i:i + l]

                    if sub in user_d:
                        res.append(user_d[sub])
                        i += l
                        matched = True
                        break

                    if prioritize_names and sub in names:
                        res.append(names[sub])
                        i += l
                        matched = True
                        break

                    if sub in vp:
                        res.append(vp[sub])
                        i += l
                        matched = True
                        break

                    if sub in names_phu:
                        res.append(names_phu[sub])
                        i += l
                        matched = True
                        break

                    if not prioritize_names and sub in names:
                        res.append(names[sub])
                        i += l
                        matched = True
                        break

                if not matched:
                    res.append(phienam.get(ch, ch))
                    i += 1
            else:
                j = i
                while j < n and not is_cjk(segment[j]):
                    j += 1
                res.append(segment[i:j])
                i = j

        raw_output = ' '.join(res)
        raw_output = re.sub(r' +([,.:;!?])', r'\1', raw_output)
        raw_output = re.sub(r'([“"「『（(\[]) +', r'\1', raw_output)
        raw_output = re.sub(r' +([”"」』）)\]])', r'\1', raw_output)
        raw_output = re.sub(r' +', ' ', raw_output)
        return raw_output.strip()

    def translate_text(self, text: str, prioritize_names: bool = True) -> str:
        if not text:
            return ""
        text = convert_chapter_headings(text)
        lines = text.split('\n')
        translated_lines = []
        for line in lines:
            line_str = line.strip()
            if not line_str:
                translated_lines.append("")
                continue
            trans = self.translate_segment(line_str, prioritize_names=prioritize_names)
            translated_lines.append(trans)
        return '\n'.join(translated_lines)


def get_vietphrase_engine(dict_dir: Optional[str] = None) -> VietphraseEngine:
    return VietphraseEngine.get_instance(dict_dir)


def find_tudien_dir() -> str:
    candidates = [
        os.path.join(SCRIPT_DIR, "caidataudio", "tudien"),
        os.path.join(SCRIPT_DIR, "BUILD PROJECT", "AudioTY", "caidataudio", "tudien"),
        os.path.join(SCRIPT_DIR, "QuickTranslator-ngoctay", "QTServer"),
        os.path.join(r"C:\audioYT", "caidataudio", "tudien"),
    ]
    for d in candidates:
        if os.path.exists(d) and (os.path.exists(os.path.join(d, "Vietphrase.txt")) or os.path.exists(os.path.join(d, "VietPhrase.txt"))):
            return d
    default_dir = os.path.join(SCRIPT_DIR, "caidataudio", "tudien")
    os.makedirs(default_dir, exist_ok=True)
    return default_dir


# ===========================================================================
# 4. LUỒNG DỊCH THUẬT (TRANSLATION WORKERS)
# ===========================================================================
class DirectTranslateWorker(QThread):
    """Luồng xử lý dịch trực tiếp cho khung soạn thảo (tránh đơ UI khi text dài)"""
    finished_signal = pyqtSignal(str, float)
    error_signal = pyqtSignal(str)

    def __init__(self, raw_text: str, config: dict):
        super().__init__()
        self.raw_text = raw_text
        self.config = config

    def run(self):
        t0 = time.time()
        try:
            current_text = self.raw_text
            current_text = clean_chinese_raw(current_text)
            if not current_text.strip():
                self.finished_signal.emit("", 0.0)
                return

            if ZHCONV_AVAILABLE and zhconv:
                try:
                    current_text = zhconv.convert(current_text, 'zh-hans')
                except Exception:
                    pass

            user_genre = self.config.get('genre', 'auto')
            genre = classify_genre(current_text) if user_genre == "auto" else user_genre

            engine = get_vietphrase_engine(self.config.get('tudien_dir'))
            prioritize_names = self.config.get('prioritize_names', True)
            translated = engine.translate_text(current_text, prioritize_names=prioritize_names)

            honorific_mode = self.config.get('honorific', 'safe')
            if honorific_mode != "off":
                translated = normalize_honorifics(
                    current_text,
                    translated,
                    mode=honorific_mode,
                    genre=genre
                )

            result = optimize_convert_rules(translated)
            t_elapsed = time.time() - t0
            self.finished_signal.emit(result, t_elapsed)
        except Exception as e:
            self.error_signal.emit(str(e))


class TranslationWorker(QThread):
    """Luồng xử lý dịch hàng loạt cho danh sách file"""
    progress_signal = pyqtSignal(int)
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()
    item_completed_signal = pyqtSignal()

    def __init__(self, state: dict):
        super().__init__()
        self.state = state
        self.is_cancelled = False
        self.is_paused = False
        self.vp_engine: Optional[VietphraseEngine] = None

    def check_pause(self):
        while self.is_paused and not self.is_cancelled:
            time.sleep(0.1)

    def process_chunk(self, chunk_text: str) -> Optional[str]:
        if not chunk_text or not chunk_text.strip():
            return ""

        current_text = clean_chinese_raw(chunk_text)
        if not current_text.strip():
            return ""

        if ZHCONV_AVAILABLE and zhconv:
            try:
                current_text = zhconv.convert(current_text, 'zh-hans')
            except Exception:
                pass

        user_genre = self.state.get('genre', 'auto')
        genre = classify_genre(current_text) if user_genre == "auto" else user_genre

        translated_text = ""
        use_qtserver = self.state.get('use_qtserver', False)

        if use_qtserver:
            try:
                res = requests.post(
                    "http://localhost:5000/convert",
                    data=current_text.encode('utf-8'),
                    headers={"Content-Type": "text/plain; charset=utf-8"},
                    timeout=5
                )
                if res.status_code == 200:
                    translated_text = res.text
            except Exception:
                pass

        if not translated_text:
            if self.vp_engine is None:
                self.vp_engine = get_vietphrase_engine(self.state.get('tudien_dir'))
            prioritize_names = self.state.get('prioritize_names', True)
            translated_text = self.vp_engine.translate_text(current_text, prioritize_names=prioritize_names)

        honorific_mode = self.state.get('honorific', 'safe')
        if honorific_mode != "off":
            translated_text = normalize_honorifics(
                current_text,
                translated_text,
                mode=honorific_mode,
                genre=genre
            )

        return optimize_convert_rules(translated_text)

    def run(self):
        t_load = time.time()
        self.vp_engine = get_vietphrase_engine(self.state.get('tudien_dir'))
        self.vp_engine.load_dictionaries()
        stats = self.vp_engine.get_stats()
        sec = time.time() - t_load

        self.log_signal.emit(
            f"📚 Đã nạp từ điển VietPhrase trong {sec:.2f}s: "
            f"{stats['Vietphrase']:,} cụm từ, {stats['Names']:,} tên riêng, {stats['PhienAm']:,} âm Hán Việt."
        )
        genre_desc = self.state.get('genre', 'auto').upper()
        h_desc = self.state.get('honorific', 'safe').upper()
        self.log_signal.emit(f"⚙️ Cấu hình: Thể loại [{genre_desc}] | Xưng hô [{h_desc}] | Ưu tiên tên riêng [BẬT].")

        chunk_limit = int(self.state.get('chunk_size', 2500) or 2500)
        in_dir = self.state.get('in_dir', '')
        out_dir_custom = self.state.get('out_dir', '')
        queue_items = self.state.get('queue_items', [])
        total_files = len(queue_items)

        for i, item in enumerate(queue_items):
            if self.is_cancelled:
                break
            self.check_pause()
            if self.is_cancelled:
                break

            file_path = item["full"]
            rel_path = item["rel"]

            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception:
                try:
                    with open(file_path, "r", encoding="gb18030", errors="ignore") as f:
                        content = f.read()
                except Exception as e:
                    self.log_signal.emit(f"❌ Lỗi đọc file {rel_path}: {e}")
                    self.item_completed_signal.emit()
                    continue

            self.log_signal.emit(f"📖 Đang xử lý: {rel_path} ({i+1}/{total_files})")
            t_file_start = time.time()

            chunks = chunk_text_overlapping(content, chunk_limit)
            translated_chunks = []
            file_failed = False
            total_chunks = len(chunks)

            for c_idx, chunk in enumerate(chunks):
                if self.is_cancelled:
                    break
                self.check_pause()

                retry_count = 0
                max_retries = 3
                chunk_done = False
                translated_chunk = None

                while retry_count < max_retries and not chunk_done and not self.is_cancelled:
                    try:
                        translated_chunk = self.process_chunk(chunk)
                        if translated_chunk is not None:
                            chunk_done = True
                        else:
                            raise Exception("Bản dịch trả về rỗng")
                    except Exception as ex:
                        retry_count += 1
                        if retry_count < max_retries:
                            time.sleep(1)
                        else:
                            self.log_signal.emit(f"❌ Thất bại khi dịch đoạn {c_idx+1}/{total_chunks}: {ex}")
                            file_failed = True

                if chunk_done and translated_chunk is not None:
                    translated_chunks.append(translated_chunk)

                file_progress = int(((c_idx + 1) / total_chunks) * 100)
                overall_progress = int(((i + (c_idx + 1) / total_chunks) / total_files) * 100)
                self.progress_signal.emit(overall_progress)

            if not file_failed and translated_chunks:
                full_translated_text = "\n\n".join(translated_chunks)
                full_translated_text = format_novel_text(full_translated_text)

                if out_dir_custom:
                    out_path = os.path.join(out_dir_custom, rel_path)
                else:
                    out_path = os.path.join(in_dir, "dich", rel_path)

                os.makedirs(os.path.dirname(out_path), exist_ok=True)
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(full_translated_text)

                t_dur = time.time() - t_file_start
                c_len = len(full_translated_text)
                speed = int(c_len / t_dur) if t_dur > 0 else 0
                self.log_signal.emit(f"✅ Đã lưu: {os.path.basename(rel_path)} ({c_len:,} ký tự trong {t_dur:.1f}s ~ {speed:,} ký tự/s)")
            elif file_failed:
                self.log_signal.emit(f"⚠️ Đã bỏ qua lưu tệp do gặp lỗi: {rel_path}")

            self.item_completed_signal.emit()

        if self.is_cancelled:
            self.log_signal.emit("🛑 ĐÃ HỦY TIẾN TRÌNH DỊCH.")
        else:
            self.progress_signal.emit(100)
            self.log_signal.emit("🎉 HOÀN THÀNH TẤT CẢ CÁC TẬP TIN TRONG HÀNG ĐỢI!")

        self.finished_signal.emit()


# ===========================================================================
# 5. GIAO DIỆN CHÍNH (DICHTRUYENAPP)
# ===========================================================================
DARK_THEME_STYLE = """
QMainWindow, QWidget {
    background-color: #121212;
    color: #e0e0e0;
    font-family: 'Segoe UI', Arial, sans-serif;
}
QGroupBox {
    border: 1px solid #2d2d2d;
    border-radius: 6px;
    margin-top: 10px;
    font-weight: bold;
    color: #4da6ff;
    padding-top: 10px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
}
QLineEdit, QComboBox, QPlainTextEdit, QTextEdit, QListWidget {
    background-color: #1e1e1e;
    border: 1px solid #333333;
    border-radius: 4px;
    color: #ffffff;
    padding: 5px;
    selection-background-color: #0d6efd;
}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus, QTextEdit:focus, QListWidget:focus {
    border: 1px solid #0d6efd;
}
QPushButton {
    background-color: #2b2b2b;
    border: 1px solid #3a3a3a;
    border-radius: 4px;
    color: #ffffff;
    padding: 6px 12px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #383838;
    border: 1px solid #4a4a4a;
}
QPushButton:pressed {
    background-color: #1a1a1a;
}
QPushButton:disabled {
    background-color: #1a1a1a;
    color: #555555;
    border: 1px solid #222222;
}
QTabWidget::pane {
    border: 1px solid #2d2d2d;
    background-color: #121212;
}
QTabBar::tab {
    background-color: #1e1e1e;
    color: #aaa;
    padding: 8px 16px;
    border: 1px solid #2d2d2d;
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    font-weight: bold;
}
QTabBar::tab:selected {
    background-color: #282828;
    color: #4da6ff;
    border-bottom: 2px solid #4da6ff;
}
QProgressBar {
    border: 1px solid #333333;
    border-radius: 4px;
    background-color: #1a1a1a;
    text-align: center;
    color: #ffffff;
}
QProgressBar::chunk {
    background-color: #28a745;
    border-radius: 3px;
}
QSplitter::handle {
    background-color: #2a2a2a;
}
"""


class DichTruyenApp(QMainWindow):
    """
    Cửa sổ chính PyQt6 điều khiển Dịch Truyện & Convert Siêu Tốc:
    - Tab 1: 📝 Dịch Trực Tiếp (Văn bản gốc <-> Bản dịch song song, Ctrl+Enter dịch ngay)
    - Tab 2: 📁 Dịch Hàng Loạt (Quản lý hàng đợi tập tin theo thư mục)
    - Động cơ Pure Python MaxMatch + HachimiMT Rules
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dịch Truyện - Tác giả: Lâm Chủ Bảo Toàn")
        self.resize(1180, 860)
        self.setStyleSheet(DARK_THEME_STYLE)

        self.avail_items = []
        self.queue_items = []
        self.worker: Optional[TranslationWorker] = None
        self.direct_worker: Optional[DirectTranslateWorker] = None
        self.vp_engine: Optional[VietphraseEngine] = None

        self.init_ui()
        self.load_session()

        # Nạp từ điển mượt mà sau 150ms để app bật tức thì
        QTimer.singleShot(150, self.async_load_dictionary)

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        # =====================================================================
        # 1. THANH TINH CHỈNH VĂN PHONG & TỪ ĐIỂN CHUNG (TOP BAR)
        # =====================================================================
        config_group = QGroupBox("⚙️ Tinh Chỉnh Văn Phong & Từ Điển (HachimiMT + Vietphrase)")
        config_layout = QVBoxLayout(config_group)
        config_layout.setSpacing(6)

        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Thể loại truyện:"))
        self.cb_genre = QComboBox()
        self.cb_genre.addItem("Tự động nhận diện (Tiên hiệp / Đô thị)", "auto")
        self.cb_genre.addItem("Tiên hiệp / Huyền huyễn / Kiếm hiệp / Cổ trang", "classical")
        self.cb_genre.addItem("Hiện đại / Đô thị / Khoa huyễn", "modern")
        r1.addWidget(self.cb_genre, 2)

        r1.addWidget(QLabel("Chuẩn hóa xưng hô (HachimiMT):"))
        self.cb_honorific = QComboBox()
        self.cb_honorific.addItem("An toàn: Thân tộc & Đồng môn (Tỷ muội, Ca ca, Sư huynh...)", "safe")
        self.cb_honorific.addItem("Tiên hiệp nghiêm ngặt: Gồm cả Đại từ (Ngươi/Hắn/Nàng/Ta)", "strict")
        self.cb_honorific.addItem("Tắt chuẩn hóa xưng hô", "off")
        r1.addWidget(self.cb_honorific, 2)

        r1.addWidget(QLabel("Chunk size:"))
        self.chunk_size_input = QLineEdit("2500")
        self.chunk_size_input.setMaximumWidth(55)
        self.chunk_size_input.setToolTip("Độ dài tối đa mỗi đoạn khi dịch file lớn (ký tự)")
        r1.addWidget(self.chunk_size_input)
        config_layout.addLayout(r1)

        r2 = QHBoxLayout()
        self.chk_names = QCheckBox("Ưu tiên viết hoa Tên Riêng (Names.txt)")
        self.chk_names.setChecked(True)
        r2.addWidget(self.chk_names)

        self.chk_headings = QCheckBox("Chuẩn hóa tiêu đề chương (Chương N)")
        self.chk_headings.setChecked(True)
        r2.addWidget(self.chk_headings)

        self.chk_qtserver = QCheckBox("Ưu tiên QTServer nếu bật (Port 5000)")
        self.chk_qtserver.setChecked(False)
        r2.addWidget(self.chk_qtserver)

        r2.addStretch()

        btn_add_name = QPushButton("➕ Thêm Tên Riêng (Names)")
        btn_add_name.setStyleSheet("background-color: #0d6efd; font-weight: bold; padding: 4px 10px;")
        btn_add_name.clicked.connect(self.quick_add_name)
        r2.addWidget(btn_add_name)

        btn_open_dict = QPushButton("📂 Thư Mục Từ Điển")
        btn_open_dict.setStyleSheet("background-color: #495057; padding: 4px 8px;")
        btn_open_dict.clicked.connect(self.open_dict_folder)
        r2.addWidget(btn_open_dict)

        btn_reload_dict = QPushButton("🔄 Nạp Lại Từ Điển")
        btn_reload_dict.setStyleSheet("background-color: #17a2b8; padding: 4px 8px;")
        btn_reload_dict.clicked.connect(self.reload_dictionaries)
        r2.addWidget(btn_reload_dict)

        config_layout.addLayout(r2)
        main_layout.addWidget(config_group)

        # =====================================================================
        # 2. KHUNG CHÍNH: TAB WIDGET (DỊCH TRỰC TIẾP <-> DỊCH HÀNG LOẠT)
        # =====================================================================
        self.tab_widget = QTabWidget()
        self.tab_widget.setFont(QFont("Segoe UI", 10))

        # --- TAB 1: DỊCH TRỰC TIẾP ---
        self.tab_direct = self.create_direct_translate_tab()
        self.tab_widget.addTab(self.tab_direct, "📝 Dịch Trực Tiếp (Live Convert)")

        # --- TAB 2: DỊCH HÀNG LOẠT ---
        self.tab_batch = self.create_batch_translate_tab()
        self.tab_widget.addTab(self.tab_batch, "📁 Dịch Hàng Loạt (Theo File)")

        main_layout.addWidget(self.tab_widget, 1)

        # =====================================================================
        # 3. THANH TRẠNG THÁI CUỐI CÙNG
        # =====================================================================
        status_bar_layout = QHBoxLayout()
        self.lbl_dict_status = QLabel("📚 Đang nạp từ điển VietPhrase...")
        self.lbl_dict_status.setStyleSheet("color: #0dcaf0; font-weight: bold;")
        status_bar_layout.addWidget(self.lbl_dict_status)

        status_bar_layout.addStretch()

        lbl_engine_info = QLabel("⚡ Động cơ: Pure Python MaxMatch + HachimiMT Rules (Siêu tốc 30k-70k ký tự/s)")
        lbl_engine_info.setStyleSheet("color: #6c757d; font-style: italic;")
        status_bar_layout.addWidget(lbl_engine_info)

        main_layout.addLayout(status_bar_layout)

    # -------------------------------------------------------------------------
    # TAB 1: GIAO DIỆN DỊCH TRỰC TIẾP
    # -------------------------------------------------------------------------
    def create_direct_translate_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(6, 8, 6, 6)
        layout.setSpacing(6)

        toolbar = QHBoxLayout()

        btn_paste = QPushButton("📋 Dán Gốc")
        btn_paste.setToolTip("Dán nội dung từ clipboard vào khung Tiếng Trung")
        btn_paste.clicked.connect(self.paste_to_source)
        toolbar.addWidget(btn_paste)

        btn_clear = QPushButton("🧹 Xóa Gốc")
        btn_clear.clicked.connect(self.clear_source)
        toolbar.addWidget(btn_clear)

        toolbar.addSpacing(10)

        self.btn_direct_translate = QPushButton("🚀 DỊCH NGAY (Ctrl+Enter)")
        self.btn_direct_translate.setStyleSheet(
            "background-color: #28a745; color: white; font-weight: bold; font-size: 11pt; padding: 6px 18px;"
        )
        self.btn_direct_translate.clicked.connect(self.start_direct_translate)
        toolbar.addWidget(self.btn_direct_translate)

        # Phím tắt Ctrl+Enter
        self.shortcut_translate = QShortcut(QKeySequence("Ctrl+Return"), self)
        self.shortcut_translate.activated.connect(self.start_direct_translate)
        self.shortcut_translate_alt = QShortcut(QKeySequence("Ctrl+Enter"), self)
        self.shortcut_translate_alt.activated.connect(self.start_direct_translate)

        toolbar.addSpacing(10)

        btn_copy = QPushButton("📋 Sao Chép Kết Quả")
        btn_copy.setToolTip("Sao chép toàn bộ bản dịch vào clipboard")
        btn_copy.clicked.connect(self.copy_target)
        toolbar.addWidget(btn_copy)

        btn_save = QPushButton("💾 Lưu File Dịch...")
        btn_save.clicked.connect(self.save_direct_result)
        toolbar.addWidget(btn_save)

        toolbar.addStretch()

        btn_add_selection = QPushButton("➕ Thêm Từ Bôi Đen Vào Names")
        btn_add_selection.setStyleSheet("background-color: #6f42c1; font-weight: bold; padding: 5px 12px;")
        btn_add_selection.setToolTip("Lấy từ tiếng Trung đang bôi đen để thêm nhanh vào từ điển Names.txt")
        btn_add_selection.clicked.connect(self.quick_add_selection_name)
        toolbar.addWidget(btn_add_selection)

        layout.addLayout(toolbar)

        # Splitter đối chiếu 2 bên
        splitter = QSplitter(Qt.Orientation.Horizontal)

        left_box = QGroupBox("🇨🇳 Văn Bản Gốc (Tiếng Trung)")
        left_layout = QVBoxLayout(left_box)
        left_layout.setContentsMargins(6, 6, 6, 6)

        self.txt_source = QPlainTextEdit()
        self.txt_source.setPlaceholderText(
            "Dán văn bản tiếng Trung (Raw) vào đây...\n\n"
            "Mẹo:\n"
            "- Nhấn Ctrl+Enter để dịch tức thời.\n"
            "- Bôi đen tên nhân vật/địa danh và bấm '➕ Thêm Từ Bôi Đen Vào Names' để cập nhật từ điển nóng."
        )
        self.txt_source.setFont(QFont("Segoe UI", 10))
        self.txt_source.textChanged.connect(self.update_source_stats)
        left_layout.addWidget(self.txt_source)

        self.lbl_src_stats = QLabel("0 ký tự | 0 dòng")
        self.lbl_src_stats.setStyleSheet("color: #888; font-size: 9pt;")
        left_layout.addWidget(self.lbl_src_stats)

        splitter.addWidget(left_box)

        right_box = QGroupBox("🇻🇳 Bản Dịch Convert (VietPhrase + HachimiMT)")
        right_layout = QVBoxLayout(right_box)
        right_layout.setContentsMargins(6, 6, 6, 6)

        self.txt_target = QPlainTextEdit()
        self.txt_target.setPlaceholderText("Kết quả dịch Convert siêu tốc sẽ xuất hiện tại đây...")
        self.txt_target.setFont(QFont("Segoe UI", 10))
        self.txt_target.textChanged.connect(self.update_target_stats)
        right_layout.addWidget(self.txt_target)

        self.lbl_dst_stats = QLabel("0 ký tự | 0 dòng | Sẵn sàng")
        self.lbl_dst_stats.setStyleSheet("color: #28a745; font-size: 9pt; font-weight: bold;")
        right_layout.addWidget(self.lbl_dst_stats)

        splitter.addWidget(right_box)

        splitter.setSizes([550, 550])
        layout.addWidget(splitter, 1)

        return tab

    # -------------------------------------------------------------------------
    # TAB 2: GIAO DIỆN DỊCH HÀNG LOẠT
    # -------------------------------------------------------------------------
    def create_batch_translate_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(6, 8, 6, 6)
        layout.setSpacing(6)

        path_box = QGroupBox("1. Thư Mục Dữ Liệu")
        path_layout = QVBoxLayout(path_box)
        path_layout.setSpacing(4)

        in_row = QHBoxLayout()
        in_row.addWidget(QLabel("Thư mục truyện gốc (Raw):"))
        self.in_dir_input = QLineEdit()
        self.in_dir_input.textChanged.connect(self.refresh_input_dir)
        in_row.addWidget(self.in_dir_input)
        btn_in = QPushButton("📁 Chọn")
        btn_in.clicked.connect(self.browse_input)
        in_row.addWidget(btn_in)
        path_layout.addLayout(in_row)

        out_row = QHBoxLayout()
        out_row.addWidget(QLabel("Thư mục xuất (Mặc định /dich):"))
        self.out_dir_input = QLineEdit()
        self.out_dir_input.setPlaceholderText("Để trống sẽ tự động tạo thư mục 'dich' nằm cạnh file gốc")
        out_row.addWidget(self.out_dir_input)
        btn_out = QPushButton("📁 Chọn")
        btn_out.clicked.connect(self.browse_output)
        out_row.addWidget(btn_out)
        path_layout.addLayout(out_row)

        layout.addWidget(path_box)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        avail_group = QGroupBox("2. Danh Sách Tệp Văn Bản Tìm Thấy")
        avail_layout = QVBoxLayout(avail_group)
        avail_layout.setContentsMargins(6, 6, 6, 6)

        avail_tools = QHBoxLayout()
        avail_tools.addWidget(QLabel("Thư mục con:"))
        self.cb_filter_folder = QComboBox()
        self.cb_filter_folder.addItem("--- Tất cả ---")
        self.cb_filter_folder.currentIndexChanged.connect(self.filter_available_files)
        avail_tools.addWidget(self.cb_filter_folder, 1)

        avail_tools.addWidget(QLabel("🔍 Tìm:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Lọc theo tên tệp...")
        self.search_input.textChanged.connect(self.filter_available_files)
        avail_tools.addWidget(self.search_input, 1)

        btn_refresh = QPushButton("🔄 Quét")
        btn_refresh.clicked.connect(self.refresh_input_dir)
        avail_tools.addWidget(btn_refresh)
        avail_layout.addLayout(avail_tools)

        self.chk_all_avail = QCheckBox("Chọn Tất cả")
        self.chk_all_avail.clicked.connect(self.toggle_all_avail)
        avail_layout.addWidget(self.chk_all_avail)

        self.avail_list = QListWidget()
        self.avail_list.itemClicked.connect(self.on_avail_item_clicked)
        avail_layout.addWidget(self.avail_list)
        splitter.addWidget(avail_group)

        action_widget = QWidget()
        action_layout = QVBoxLayout(action_widget)
        action_layout.setContentsMargins(2, 2, 2, 2)
        action_layout.addStretch()

        btn_add = QPushButton("Thêm >>")
        btn_add.setStyleSheet("font-weight: bold; padding: 6px;")
        btn_add.clicked.connect(self.add_to_queue)
        action_layout.addWidget(btn_add)

        btn_remove = QPushButton("<< Hủy")
        btn_remove.clicked.connect(self.remove_from_queue)
        action_layout.addWidget(btn_remove)

        btn_remove_all = QPushButton("<< Hủy Hết")
        btn_remove_all.clicked.connect(self.remove_all_queue)
        action_layout.addWidget(btn_remove_all)

        action_layout.addStretch()
        splitter.addWidget(action_widget)

        queue_group = QGroupBox("3. Hàng Đợi Chờ Dịch")
        queue_layout = QVBoxLayout(queue_group)
        queue_layout.setContentsMargins(6, 6, 6, 6)

        self.chk_all_queue = QCheckBox("Chọn Tất cả")
        self.chk_all_queue.clicked.connect(self.toggle_all_queue)
        queue_layout.addWidget(self.chk_all_queue)

        self.queue_list = QListWidget()
        self.queue_list.itemClicked.connect(self.on_queue_item_clicked)
        queue_layout.addWidget(self.queue_list)
        splitter.addWidget(queue_group)

        splitter.setSizes([460, 90, 460])
        layout.addWidget(splitter, 1)

        ctrl_layout = QHBoxLayout()
        self.btn_run = QPushButton("🚀 BẮT ĐẦU DỊCH HÀNG LOẠT")
        self.btn_run.setMinimumHeight(40)
        self.btn_run.setStyleSheet("background-color: #28a745; font-size: 11pt; font-weight: bold; color: white;")
        self.btn_run.clicked.connect(self.start_batch_processing)
        ctrl_layout.addWidget(self.btn_run, 2)

        self.btn_pause = QPushButton("⏸ TẠM DỪNG")
        self.btn_pause.setMinimumHeight(40)
        self.btn_pause.setStyleSheet("background-color: #ffc107; color: black; font-weight: bold;")
        self.btn_pause.setEnabled(False)
        self.btn_pause.clicked.connect(self.toggle_pause)
        ctrl_layout.addWidget(self.btn_pause, 1)

        self.btn_cancel = QPushButton("🛑 HỦY DỊCH")
        self.btn_cancel.setMinimumHeight(40)
        self.btn_cancel.setStyleSheet("background-color: #dc3545; font-weight: bold; color: white;")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel_processing)
        ctrl_layout.addWidget(self.btn_cancel, 1)
        layout.addLayout(ctrl_layout)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.progress.setTextVisible(True)
        self.progress.setStyleSheet("text-align: center; height: 22px; font-weight: bold;")
        layout.addWidget(self.progress)

        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setFont(QFont("Consolas", 9))
        self.log_area.setMaximumHeight(140)
        layout.addWidget(self.log_area)

        return tab

    # =========================================================================
    # CÁC PHƯƠNG THỨC XỬ LÝ DỊCH TRỰC TIẾP (TAB 1)
    # =========================================================================
    def paste_to_source(self):
        text = QApplication.clipboard().text()
        if text:
            self.txt_source.setPlainText(text)

    def clear_source(self):
        self.txt_source.clear()
        self.txt_target.clear()
        self.lbl_dst_stats.setText("0 ký tự | 0 dòng | Sẵn sàng")

    def copy_target(self):
        text = self.txt_target.toPlainText()
        if text:
            QApplication.clipboard().setText(text)
            self.lbl_dst_stats.setText(self.lbl_dst_stats.text() + "  [✓ Đã sao chép]")

    def save_direct_result(self):
        text = self.txt_target.toPlainText()
        if not text:
            QMessageBox.warning(self, "Thông Báo", "Chưa có nội dung dịch để lưu!")
            return
        file_path, _ = QFileDialog.getSaveFileName(self, "Lưu Bản Dịch", "", "Tệp văn bản (*.txt);;Mọi tệp (*.*)")
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(text)
                QMessageBox.information(self, "Thành Công", f"Đã lưu tệp bản dịch thành công:\n{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể lưu tệp:\n{e}")

    def update_source_stats(self):
        text = self.txt_source.toPlainText()
        chars = len(text)
        lines = text.count('\n') + 1 if text else 0
        self.lbl_src_stats.setText(f"{chars:,} ký tự | {lines:,} dòng")

    def update_target_stats(self):
        text = self.txt_target.toPlainText()
        chars = len(text)
        lines = text.count('\n') + 1 if text else 0
        self.lbl_dst_stats.setText(f"{chars:,} ký tự | {lines:,} dòng")

    def start_direct_translate(self):
        raw_text = self.txt_source.toPlainText().strip()
        if not raw_text:
            QMessageBox.information(self, "Thông Báo", "Vui lòng nhập hoặc dán văn bản tiếng Trung cần dịch.")
            return

        self.btn_direct_translate.setEnabled(False)
        self.btn_direct_translate.setText("⏳ Đang Dịch...")
        self.lbl_dst_stats.setText("⏳ Đang xử lý Convert siêu tốc...")

        config = {
            "genre": self.cb_genre.currentData(),
            "honorific": self.cb_honorific.currentData(),
            "prioritize_names": self.chk_names.isChecked(),
            "convert_headings": self.chk_headings.isChecked(),
            "tudien_dir": find_tudien_dir()
        }

        self.direct_worker = DirectTranslateWorker(raw_text, config)
        self.direct_worker.finished_signal.connect(self.on_direct_translate_finished)
        self.direct_worker.error_signal.connect(self.on_direct_translate_error)
        self.direct_worker.start()

    def on_direct_translate_finished(self, translated: str, elapsed: float):
        self.txt_target.setPlainText(translated)
        self.btn_direct_translate.setEnabled(True)
        self.btn_direct_translate.setText("🚀 DỊCH NGAY (Ctrl+Enter)")

        chars = len(translated)
        lines = translated.count('\n') + 1 if translated else 0
        speed = int(chars / elapsed) if elapsed > 0 else 0
        self.lbl_dst_stats.setText(
            f"{chars:,} ký tự | {lines:,} dòng | Hoàn thành trong {elapsed:.2f}s (~{speed:,} ký tự/s)"
        )
        self.direct_worker = None

    def on_direct_translate_error(self, err_msg: str):
        self.btn_direct_translate.setEnabled(True)
        self.btn_direct_translate.setText("🚀 DỊCH NGAY (Ctrl+Enter)")
        self.lbl_dst_stats.setText(f"❌ Lỗi: {err_msg}")
        QMessageBox.critical(self, "Lỗi Dịch Thuật", f"Đã xảy ra lỗi trong quá trình dịch:\n{err_msg}")
        self.direct_worker = None

    def quick_add_selection_name(self):
        sel_src = self.txt_source.textCursor().selectedText().strip()
        sel_dst = self.txt_target.textCursor().selectedText().strip()

        default_text = ""
        if sel_src:
            if sel_dst:
                default_text = f"{sel_src}={sel_dst}"
            else:
                engine = get_vietphrase_engine(find_tudien_dir())
                suggested_vi = engine.translate_text(sel_src, prioritize_names=False)
                default_text = f"{sel_src}={suggested_vi.title()}"

        text, ok = QInputDialog.getText(
            self,
            "Thêm Nhanh Tên Riêng Từ Vùng Chọn",
            "Nhập Tiếng Trung = Tiếng Việt:\n(Hỗ trợ nạp nóng tức thời)",
            text=default_text
        )
        if ok and text:
            if "=" in text:
                zh, vi = text.split("=", 1)
                zh = zh.strip()
                vi = vi.strip()
                if not zh or not vi:
                    QMessageBox.warning(self, "Lỗi", "Từ tiếng Trung và tiếng Việt không được để trống!")
                    return
                engine = get_vietphrase_engine(find_tudien_dir())
                success = engine.add_name_quick(zh, vi)
                if success:
                    QMessageBox.information(
                        self,
                        "Thành Công",
                        f"Đã thêm và nạp nóng tên riêng thành công:\n{zh} = {vi}"
                    )
                    self.log(f"➕ [Tab Trực Tiếp] Đã nạp tên riêng: {zh} = {vi}")
                    if self.txt_source.toPlainText().strip():
                        self.start_direct_translate()
                else:
                    QMessageBox.warning(self, "Lỗi", "Không thể ghi vào từ điển Names.txt!")
            else:
                QMessageBox.warning(
                    self,
                    "Lỗi Cú Pháp",
                    "Vui lòng nhập theo cú pháp: TiếngTrung=TiếngViệt\n(Ví dụ: 萧炎=Tiêu Viêm)"
                )

    # =========================================================================
    # CÁC PHƯƠNG THỨC XỬ LÝ TỪ ĐIỂN & TINH CHỈNH CHUNG
    # =========================================================================
    def async_load_dictionary(self):
        try:
            t0 = time.time()
            self.vp_engine = get_vietphrase_engine(find_tudien_dir())
            self.vp_engine.load_dictionaries()
            stats = self.vp_engine.get_stats()
            t_load = time.time() - t0
            total_words = stats['Vietphrase'] + stats['Names']
            self.lbl_dict_status.setText(
                f"📚 Từ điển: {total_words:,} mục từ ({stats['Vietphrase']:,} cụm từ, {stats['Names']:,} tên riêng) - Sẵn sàng!"
            )
            self.log(
                f"📚 Đã nạp từ điển VietPhrase trong {t_load:.2f}s: "
                f"{stats['Vietphrase']:,} cụm từ, {stats['Names']:,} tên riêng, {stats['PhienAm']:,} âm Hán Việt."
            )
        except Exception as e:
            self.lbl_dict_status.setText(f"⚠️ Lỗi nạp từ điển: {e}")

    def quick_add_name(self):
        text, ok = QInputDialog.getText(
            self,
            "Thêm Tên Riêng (Names)",
            "Nhập cặp Từ Tiếng Trung = Tên Tiếng Việt:\n(Ví dụ: 萧炎=Tiêu Viêm)"
        )
        if ok and text:
            if "=" in text:
                zh, vi = text.split("=", 1)
                zh = zh.strip()
                vi = vi.strip()
                engine = get_vietphrase_engine(find_tudien_dir())
                success = engine.add_name_quick(zh, vi)
                if success:
                    QMessageBox.information(
                        self,
                        "Thành Công",
                        f"Đã thêm và nạp nóng tên riêng thành công:\n{zh} = {vi}"
                    )
                    self.log(f"➕ Đã thêm tên riêng vào từ điển: {zh} = {vi}")
                else:
                    QMessageBox.warning(self, "Lỗi", "Không thể ghi vào từ điển!")
            else:
                QMessageBox.warning(
                    self,
                    "Lỗi cú pháp",
                    "Vui lòng nhập theo cú pháp: TiếngTrung=TiếngViệt\n(Ví dụ: 萧炎=Tiêu Viêm)"
                )

    def open_dict_folder(self):
        d = find_tudien_dir()
        if os.path.exists(d):
            os.startfile(d)
            self.log(f"📂 Đã mở thư mục từ điển: {d}")
        else:
            QMessageBox.warning(self, "Lỗi", f"Thư mục không tồn tại: {d}")

    def reload_dictionaries(self):
        t0 = time.time()
        engine = get_vietphrase_engine(find_tudien_dir())
        engine.load_dictionaries(force_reload=True)
        stats = engine.get_stats()
        t1 = time.time()
        self.log(
            f"🔄 Đã nạp lại từ điển trong {t1-t0:.2f}s: "
            f"{stats['Vietphrase']:,} cụm từ, {stats['Names']:,} tên riêng, {stats['PhienAm']:,} âm Hán Việt."
        )
        self.lbl_dict_status.setText(
            f"📚 Từ điển: {stats['Vietphrase'] + stats['Names']:,} mục từ - Đã nạp mới!"
        )
        QMessageBox.information(
            self,
            "Nạp Từ Điển Thành Công",
            f"Đã nạp lại toàn bộ từ điển:\n- VietPhrase: {stats['Vietphrase']:,} cụm từ\n- Names: {stats['Names']:,} tên riêng\n- Hán Việt: {stats['PhienAm']:,} âm"
        )

    def log(self, message: str):
        t = time.strftime('%H:%M:%S')
        self.log_area.append(f"[{t}] {message}")
        self.log_area.ensureCursorVisible()

    # =========================================================================
    # CÁC PHƯƠNG THỨC XỬ LÝ DỊCH HÀNG LOẠT (TAB 2)
    # =========================================================================
    def browse_input(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn thư mục truyện gốc (Raw)", self.in_dir_input.text())
        if d:
            self.in_dir_input.setText(d.replace("/", "\\"))
            self.refresh_input_dir()

    def browse_output(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn thư mục xuất", self.out_dir_input.text())
        if d:
            self.out_dir_input.setText(d.replace("/", "\\"))

    def refresh_input_dir(self):
        in_dir = self.in_dir_input.text()
        self.avail_items.clear()
        folders = set()

        if os.path.exists(in_dir):
            for root, _, files in os.walk(in_dir):
                for file in files:
                    if file.lower().endswith(".txt"):
                        full_path = os.path.join(root, file)
                        rel_path = os.path.relpath(full_path, in_dir)
                        if rel_path.startswith("dich\\") or rel_path.startswith("dich/"):
                            continue
                        subfolder = os.path.dirname(rel_path)
                        if subfolder:
                            folders.add(subfolder)
                        self.avail_items.append({
                            "rel": rel_path,
                            "full": full_path,
                            "checked": False
                        })

        self.cb_filter_folder.blockSignals(True)
        self.cb_filter_folder.clear()
        self.cb_filter_folder.addItem("--- Tất cả ---")
        for f in sorted(list(folders), key=natural_sort_key):
            self.cb_filter_folder.addItem(f)
        self.cb_filter_folder.blockSignals(False)

        self.filter_available_files()

    def filter_available_files(self):
        folder_filter = self.cb_filter_folder.currentText()
        search_filter = self.search_input.text().strip().lower()

        self.avail_list.clear()
        queue_full_paths = {item["full"] for item in self.queue_items}

        for item in self.avail_items:
            rel = item["rel"]
            if item["full"] in queue_full_paths:
                continue

            subfolder = os.path.dirname(rel)
            if folder_filter != "--- Tất cả ---" and subfolder != folder_filter:
                continue

            if search_filter and search_filter not in rel.lower():
                continue

            list_item = QListWidgetItem(rel)
            list_item.setFlags(list_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            list_item.setCheckState(Qt.CheckState.Checked if item["checked"] else Qt.CheckState.Unchecked)
            list_item.setData(Qt.ItemDataRole.UserRole, item)
            self.avail_list.addItem(list_item)

    def on_avail_item_clicked(self, list_item):
        item_data = list_item.data(Qt.ItemDataRole.UserRole)
        if item_data:
            item_data["checked"] = (list_item.checkState() == Qt.CheckState.Checked)

    def on_queue_item_clicked(self, list_item):
        item_data = list_item.data(Qt.ItemDataRole.UserRole)
        if item_data:
            item_data["checked"] = (list_item.checkState() == Qt.CheckState.Checked)

    def toggle_all_avail(self):
        check = self.chk_all_avail.isChecked()
        for i in range(self.avail_list.count()):
            list_item = self.avail_list.item(i)
            list_item.setCheckState(Qt.CheckState.Checked if check else Qt.CheckState.Unchecked)
            item_data = list_item.data(Qt.ItemDataRole.UserRole)
            if item_data:
                item_data["checked"] = check

    def toggle_all_queue(self):
        check = self.chk_all_queue.isChecked()
        for i in range(self.queue_list.count()):
            list_item = self.queue_list.item(i)
            list_item.setCheckState(Qt.CheckState.Checked if check else Qt.CheckState.Unchecked)
            item_data = list_item.data(Qt.ItemDataRole.UserRole)
            if item_data:
                item_data["checked"] = check

    def add_to_queue(self):
        to_add = []
        for item in self.avail_items:
            if item["checked"]:
                to_add.append(item)
                item["checked"] = False

        if not to_add:
            for i in range(self.avail_list.count()):
                list_item = self.avail_list.item(i)
                item = list_item.data(Qt.ItemDataRole.UserRole)
                if item:
                    to_add.append(item)
                    item["checked"] = False

        for item in to_add:
            if item not in self.queue_items:
                self.queue_items.append(dict(item))

        self.chk_all_avail.setChecked(False)
        self.filter_available_files()
        self.update_queue_listbox_view()

    def remove_from_queue(self):
        to_remove = [item for item in self.queue_items if item.get("checked", False)]
        if not to_remove and self.queue_list.currentItem():
            item = self.queue_list.currentItem().data(Qt.ItemDataRole.UserRole)
            if item:
                to_remove.append(item)

        for item in to_remove:
            if item in self.queue_items:
                self.queue_items.remove(item)

        self.chk_all_queue.setChecked(False)
        self.filter_available_files()
        self.update_queue_listbox_view()

    def remove_all_queue(self):
        self.queue_items.clear()
        self.chk_all_queue.setChecked(False)
        self.filter_available_files()
        self.update_queue_listbox_view()

    def update_queue_listbox_view(self):
        self.queue_list.clear()
        for item in self.queue_items:
            list_item = QListWidgetItem(item["rel"])
            list_item.setFlags(list_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            list_item.setCheckState(Qt.CheckState.Checked if item.get("checked", False) else Qt.CheckState.Unchecked)
            list_item.setData(Qt.ItemDataRole.UserRole, item)
            self.queue_list.addItem(list_item)

    def toggle_pause(self):
        if self.worker:
            self.worker.is_paused = not self.worker.is_paused
            if self.worker.is_paused:
                self.btn_pause.setText("▶ TIẾP TỤC")
                self.log("⏸️ ĐÃ TẠM DỪNG TIẾN TRÌNH DỊCH.")
            else:
                self.btn_pause.setText("⏸ TẠM DỪNG")
                self.log("▶ ĐÃ TIẾP TỤC DỊCH.")

    def cancel_processing(self):
        if self.worker:
            self.worker.is_cancelled = True
            self.worker.is_paused = False
            self.log("🛑 ĐANG HỦY DỊCH... Sẽ kết thúc an toàn sau khi lưu đoạn dở dang.")
            self.btn_cancel.setEnabled(False)
            self.btn_pause.setEnabled(False)

    def start_batch_processing(self):
        if not self.queue_items:
            QMessageBox.warning(self, "Lỗi Hàng Đợi", "Không có tệp nào trong hàng đợi để dịch!")
            return

        try:
            chunk_limit = int(self.chunk_size_input.text())
        except Exception:
            chunk_limit = 2500

        state = {
            "mode": "qt",
            "in_dir": self.in_dir_input.text(),
            "out_dir": self.out_dir_input.text(),
            "chunk_size": chunk_limit,
            "genre": self.cb_genre.currentData(),
            "honorific": self.cb_honorific.currentData(),
            "prioritize_names": self.chk_names.isChecked(),
            "convert_headings": self.chk_headings.isChecked(),
            "use_qtserver": self.chk_qtserver.isChecked(),
            "tudien_dir": find_tudien_dir(),
            "queue_items": list(self.queue_items)
        }

        self.btn_run.setEnabled(False)
        self.btn_pause.setEnabled(True)
        self.btn_pause.setText("⏸ TẠM DỪNG")
        self.btn_cancel.setEnabled(True)

        self.worker = TranslationWorker(state)
        self.worker.progress_signal.connect(self.progress.setValue)
        self.worker.log_signal.connect(self.log)
        self.worker.item_completed_signal.connect(self.pop_first_queue)
        self.worker.finished_signal.connect(self.finish_processing)
        self.worker.start()

    def pop_first_queue(self):
        if self.queue_items:
            self.queue_items.pop(0)
            self.update_queue_listbox_view()

    def finish_processing(self):
        self.btn_run.setEnabled(True)
        self.btn_pause.setEnabled(False)
        self.btn_cancel.setEnabled(False)
        self.progress.setValue(100)
        self.worker = None

    # =========================================================================
    # LƯU VÀ KHÔI PHỤC PHIÊN LÀM VIỆC (SESSION)
    # =========================================================================
    def save_session(self):
        sess_file = get_session_file()
        try:
            state = {
                "in_dir": self.in_dir_input.text(),
                "out_dir": self.out_dir_input.text(),
                "chunk_size": self.chunk_size_input.text(),
                "genre": self.cb_genre.currentData(),
                "honorific": self.cb_honorific.currentData(),
                "prioritize_names": self.chk_names.isChecked(),
                "convert_headings": self.chk_headings.isChecked(),
                "use_qtserver": self.chk_qtserver.isChecked(),
                "active_tab": self.tab_widget.currentIndex(),
                "queue": self.queue_items
            }
            with open(sess_file, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=4)
        except Exception:
            pass

    def load_session(self):
        sess_file = get_session_file()
        if not os.path.exists(sess_file):
            return
        try:
            with open(sess_file, "r", encoding="utf-8") as f:
                state = json.load(f)

            self.in_dir_input.setText(state.get("in_dir", ""))
            self.out_dir_input.setText(state.get("out_dir", ""))
            self.chunk_size_input.setText(state.get("chunk_size", "2500"))

            genre = state.get("genre", "auto")
            idx_g = self.cb_genre.findData(genre)
            if idx_g >= 0:
                self.cb_genre.setCurrentIndex(idx_g)

            honorific = state.get("honorific", "safe")
            idx_h = self.cb_honorific.findData(honorific)
            if idx_h >= 0:
                self.cb_honorific.setCurrentIndex(idx_h)

            self.chk_names.setChecked(state.get("prioritize_names", True))
            self.chk_headings.setChecked(state.get("convert_headings", True))
            self.chk_qtserver.setChecked(state.get("use_qtserver", False))

            if "active_tab" in state:
                self.tab_widget.setCurrentIndex(state.get("active_tab", 0))

            self.refresh_input_dir()

            if state.get("queue"):
                valid_queue = [item for item in state.get("queue", []) if os.path.exists(item["full"])]
                self.queue_items = valid_queue
                self.update_queue_listbox_view()
                self.filter_available_files()
        except Exception:
            pass

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning() and not self.worker.is_paused:
            reply = QMessageBox.question(
                self, 'Xác nhận',
                "Phần mềm đang DỊCH HÀNG LOẠT. Bạn có chắc chắn muốn thoát?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.worker.is_cancelled = True
                self.worker.wait()
            else:
                event.ignore()
                return

        self.save_session()
        event.accept()


def main():
    app = QApplication(sys.argv)
    window = DichTruyenApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
