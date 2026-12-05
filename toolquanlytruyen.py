# -*- coding: utf-8 -*-

"""
Công cụ Quản Lý & Kiểm Soát Kịch Bản Truyện Audio - AudioYT All-In-One
Đồng bộ từ AudioTY_Workspace_C++/tools/quanlytruyen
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
Thiết lập cấu hình hệ thống & đường dẫn của Tool Quản Lý Truyện
AudioYT Workspace
"""
import os
import sys
import re
import json

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = CURRENT_DIR                                           # AudioTY_All_In_One
PROJECT_ROOT = os.path.dirname(WORKSPACE_ROOT)                         # e:\Code\audioYT

# Đường dẫn thư mục cài đặt & cache
CAIDATAUDIO_DIR = os.path.join(WORKSPACE_ROOT, "caidataudio")
if not os.path.exists(CAIDATAUDIO_DIR):
    CAIDATAUDIO_DIR = os.path.join(PROJECT_ROOT, "caidataudio")
os.makedirs(CAIDATAUDIO_DIR, exist_ok=True)

CONFIG_FILE_PATH = os.path.join(CAIDATAUDIO_DIR, "quanlytruyen_config.json")
if not os.path.exists(CONFIG_FILE_PATH):
    alt_cfg = os.path.join(PROJECT_ROOT, "caidataudio", "quanlytruyen_config.json")
    if os.path.exists(alt_cfg):
        CONFIG_FILE_PATH = alt_cfg

# Dữ liệu kịch bản & bộ đệm lưu trữ trực tiếp trong caidataudio
DB_FILE = os.path.join(CAIDATAUDIO_DIR, "truyen_database.json")
if not os.path.exists(DB_FILE):
    alt_db = os.path.join(PROJECT_ROOT, "caidataudio", "truyen_database.json")
    if os.path.exists(alt_db):
        DB_FILE = alt_db

YT_DATA_FILE = os.path.join(CAIDATAUDIO_DIR, "yt_data.json")
if not os.path.exists(YT_DATA_FILE):
    alt_yt = os.path.join(PROJECT_ROOT, "caidataudio", "yt_data.json")
    if os.path.exists(alt_yt):
        YT_DATA_FILE = alt_yt

YT_VIDEO_DATA_FILE = os.path.join(CAIDATAUDIO_DIR, "yt_video_data.json")
if not os.path.exists(YT_VIDEO_DATA_FILE):
    alt_v = os.path.join(PROJECT_ROOT, "caidataudio", "yt_video_data.json")
    if os.path.exists(alt_v):
        YT_VIDEO_DATA_FILE = alt_v

STV_CACHE_FILE = os.path.join(CAIDATAUDIO_DIR, "stv_cache.json")
if not os.path.exists(STV_CACHE_FILE):
    alt_stv = os.path.join(PROJECT_ROOT, "caidataudio", "stv_cache.json")
    if os.path.exists(alt_stv):
        STV_CACHE_FILE = alt_stv

CHANNEL_COLOR_PALETTE = [
    "#f43f5e", "#c084fc", "#38bdf8", "#34d399", "#fbbf24", "#fb923c"
]

DEFAULT_CONFIG = {
    "base_audio_dir": r"E:\dulieu edit\audioYT\KichBanAudio",
    "exported_audio_dir": r"E:\dulieu edit\audioYT\Audioxuatkichban",
    "excel_export_path": r"E:\dulieu edit\audioYT\Danh_Sach_Kiem_Soat_Truyen_KichBanAudio.xlsx",
    "csv_export_path": r"E:\dulieu edit\audioYT\Danh_Sach_Kiem_Soat_Truyen_KichBanAudio.csv",
    "channels_sync": [
        {"name": "@ShuShuneAudio", "url": "https://www.youtube.com/channel/UC_aJ0zd0x6vvX1PppZZ_Bfg/playlists", "color": "#f43f5e", "enabled": True},
        {"name": "@Shu.otaku.t", "url": "https://www.youtube.com/@Shu.otaku.t/playlists", "color": "#c084fc", "enabled": True}
    ],
    "exclude_keywords": [
        'manhwa', 'manga', 'manhua', 'genshin impact', 'genshin', 
        'list bài dài', 'bài hát hay', 'anime'
    ],
    "stv_config": {
        "server_ip": "103.82.20.93",
        "host": "sangtacviet.pro",
        "timeout": 10,
        "max_workers": 8,
        "cache_ttl_days": 7
    },
    "last_sync_yt": "",
    "last_sync_stv": ""
}

def extract_yt_channel_name(raw_url: str) -> str:
    """Trích xuất tên hiển thị ngắn gọn từ link hoặc handle kênh YouTube."""
    u = (raw_url or "").strip()
    if not u:
        return ""
    if u.startswith("@") and " " not in u:
        return u.split("/")[0].split("?")[0]
    m_handle = re.search(r"youtube\.com/(@[^/?#]+)", u, re.IGNORECASE)
    if m_handle:
        return m_handle.group(1)
    m_id = re.search(r"youtube\.com/(?:channel|c|user)/([^/?#]+)", u, re.IGNORECASE)
    if m_id:
        return m_id.group(1)
    clean = re.sub(r"^https?://(?:www\.|m\.)?", "", u, flags=re.IGNORECASE).strip("/")
    return clean.split("/")[0] or u

def normalize_yt_channel_url(raw_url: str) -> str:
    """Chuẩn hóa link kênh YouTube về dạng /playlists để quét danh sách phát ổn định."""
    u = (raw_url or "").strip()
    if not u:
        return ""
    if u.startswith("@") and " " not in u and "://" not in u:
        handle = u.split("/")[0].split("?")[0]
        return f"https://www.youtube.com/{handle}/playlists"
    if not re.match(r"^https?://", u, re.IGNORECASE):
        if "youtube.com" in u.lower() or "youtu.be" in u.lower():
            u = "https://" + u.lstrip("/")
        else:
            return u
    # Giữ nguyên nếu là link playlist cụ thể
    if "/playlist" in u.lower() and "list=" in u.lower():
        return u
    u_no_query = re.split(r"[?#]", u, maxsplit=1)[0].rstrip("/")
    if re.search(r"youtube\.com/(?:@[^/]+|channel/[^/]+|c/[^/]+|user/[^/]+)", u_no_query, re.IGNORECASE):
        u_base = re.sub(
            r"/(?:featured|videos|shorts|streams|live|community|about|playlists)$",
            "",
            u_no_query,
            flags=re.IGNORECASE,
        )
        return f"{u_base}/playlists"
    return u

def normalize_channels_list(channels) -> list:
    """Chuẩn hóa danh sách cấu hình kênh YouTube (bổ sung enabled, color, name)."""
    if not isinstance(channels, list):
        return []
    result = []
    for idx, ch in enumerate(channels):
        if not isinstance(ch, dict):
            continue
        url = normalize_yt_channel_url(ch.get("url", ""))
        name = (ch.get("name") or "").strip() or extract_yt_channel_name(url)
        if not url and not name:
            continue
        result.append({
            "name": name,
            "url": url,
            "color": ch.get("color") or CHANNEL_COLOR_PALETTE[idx % len(CHANNEL_COLOR_PALETTE)],
            "enabled": bool(ch.get("enabled", True)),
        })
    return result

def get_enabled_channels(cfg=None) -> list:
    """Trả về danh sách các kênh YouTube đang được bật quét và có link hợp lệ."""
    source = cfg if cfg is not None else APP_CONFIG
    return [
        ch for ch in source.get("channels_sync", [])
        if isinstance(ch, dict) and ch.get("enabled", True) and str(ch.get("url", "")).strip()
    ]

def load_config():
    if os.path.exists(CONFIG_FILE_PATH):
        try:
            with open(CONFIG_FILE_PATH, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
                res = dict(DEFAULT_CONFIG)
                res.update(cfg)
                res["channels_sync"] = normalize_channels_list(res.get("channels_sync", []))
                return res
        except Exception:
            pass
    res = dict(DEFAULT_CONFIG)
    res["channels_sync"] = normalize_channels_list(res.get("channels_sync", []))
    return res

def save_config(cfg):
    try:
        os.makedirs(os.path.dirname(CONFIG_FILE_PATH), exist_ok=True)
        with open(CONFIG_FILE_PATH, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Lỗi lưu cấu hình: {e}")

APP_CONFIG = load_config()


def get_quanlytruyen_qss(theme_name=None):
    """Sinh QSS đồng bộ hoàn chỉnh cho Tool Quản Lý Truyện (hỗ trợ Dark & Light)"""
    t = get_tokens(theme_name)
    base_qss = get_tool_common_qss(theme_name)
    is_dark = (theme_name or get_current_theme()) != "light"

    custom_qss = f"""
    QFrame#HeaderCard {{
        background-color: {t['bg_card']};
        border: 1px solid {t['border']};
        border-radius: 8px;
        padding: 10px;
    }}
    QFrame#HeaderCard:hover {{
        border-color: {t['accent']};
        background-color: {t['bg_card_hover']};
    }}
    QLabel#CardTitle {{
        color: {t['text_secondary']};
        font-size: 11px;
        font-weight: bold;
        text-transform: uppercase;
    }}
    QLabel#CardValue {{
        font-size: 22px;
        font-weight: bold;
    }}
    QPushButton#BtnQuickAll, QPushButton#BtnQuickPending, QPushButton#BtnQuickDone, QPushButton#BtnQuickDropped, QPushButton#BtnQuickPlanned {{
        padding: 8px 18px;
        font-size: 13px;
        border-radius: 6px;
        font-weight: bold;
    }}
    QPushButton#BtnQuickPlanned {{
        background-color: rgba(96, 165, 250, 0.15);
        border: 1px solid #60a5fa;
        color: #60a5fa;
    }}
    QPushButton#BtnQuickPlanned:hover {{
        background-color: #3b82f6;
        color: #ffffff;
    }}
    QPushButton#BtnQuickPending {{
        background-color: {t['warning_bg_subtle']};
        border: 1px solid {t['warning']};
        color: {t['warning']};
    }}
    QPushButton#BtnQuickPending:hover {{
        background-color: {t['warning']};
        color: #ffffff;
    }}
    QPushButton#BtnQuickDone {{
        background-color: {t['accent_bg_subtle']};
        border: 1px solid {t['accent']};
        color: {t['accent']};
    }}
    QPushButton#BtnQuickDone:hover {{
        background-color: {t['accent']};
        color: {'#0d0e12' if is_dark else '#ffffff'};
    }}
    QPushButton#BtnQuickDropped {{
        background-color: rgba(148, 163, 184, 0.15);
        border: 1px solid {t['border_light']};
        color: {t['text_secondary']};
    }}
    QPushButton#BtnQuickDropped:hover {{
        background-color: {t['border_light']};
        color: {t['text_primary']};
    }}
    QPushButton#BtnMarkPublished {{
        background-color: {t['success']};
        border: 1px solid {t['success']};
        color: #ffffff;
        font-weight: bold;
        padding: 6px 14px;
        border-radius: 6px;
    }}
    QPushButton#BtnMarkPublished:hover {{
        background-color: {t['success_hover']};
    }}
    QPushButton#BtnMarkDropped {{
        background-color: {t['warning']};
        border: 1px solid {t['warning']};
        color: #ffffff;
        font-weight: bold;
        padding: 6px 14px;
        border-radius: 6px;
    }}
    QPushButton#BtnMarkDropped:hover {{
        background-color: {t['warning_hover']};
    }}
    QPushButton#BtnDeleteDirect {{
        background-color: {t['danger']};
        border: 1px solid {t['danger']};
        color: #ffffff;
        font-weight: bold;
        padding: 6px 14px;
        border-radius: 6px;
    }}
    QPushButton#BtnDeleteDirect:hover {{
        background-color: {t['danger_hover']};
    }}
    """
    return base_qss + "\n" + custom_qss

DARK_THEME_CSS = get_quanlytruyen_qss("dark")


# =====================================================================
# MODULE: xuly_du_lieu/yt_matcher.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Thuật toán chuẩn hóa & đối soát tên truyện với YouTube
AudioYT Workspace
"""
import re
import unicodedata
from difflib import SequenceMatcher

RE_CLEAN_PREFIX = re.compile(r'^[\[(]?(?:hoàn\s*thành|đang\s*ra|tạm\s*ngưng|chưa\s*rõ|full|lấp\s*hố)[\])]?\s*[-|:]\s*', re.I)
RE_CLEAN_SUFFIX = re.compile(r'\s*[\[(]\s*(?:cả\s*bộ|full|lấp\s*hố)[^\])]*[\])]', re.I)
RE_YT_KEYWORDS = re.compile(r'\b(?:tập|chap|chapter|phần|audio|truyện|full|mới nhất|review|cực hay|hay nhất)\b', re.I)
RE_NON_WORDS = re.compile(r'[^\w\s]', re.UNICODE)
RE_MULTISPACE = re.compile(r'\s+')

def strip_accents(s):
    if not s: return ""
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn').replace('đ', 'd').replace('Đ', 'D')

def clean_display_title(s):
    if not s: return ""
    s = RE_CLEAN_PREFIX.sub('', s)
    s = RE_CLEAN_SUFFIX.sub('', s)
    return s.strip()

def normalize_for_matching(s):
    if not s: return ""
    s = clean_display_title(s)
    # Khử các từ khóa YouTube giật tít phổ biến
    s = RE_YT_KEYWORDS.sub(' ', s)
    s = RE_NON_WORDS.sub(' ', s)
    s = strip_accents(s).lower()
    return RE_MULTISPACE.sub(' ', s).strip()

def compute_similarity_fast(n1, n2):
    """
    Tính độ tương đồng chuẩn xác cao giữa 2 chuỗi ĐÃ ĐƯỢC CHUẨN HÓA (n1, n2).
    Ngăn chặn tuyệt đối hiện tượng nhận nhầm truyện khác có chung thể loại
    (như 'Thánh Nữ', 'Biến Thân', 'Nữ Đế', 'Tu Tiên').
    """
    if not n1 or not n2: return 0.0
    if n1 == n2: return 1.0

    len1 = len(n1)
    len2 = len(n2)

    # Substring check chặt chẽ: chỉ chấp nhận khi độ dài tương đồng cao (>= 80%)
    if n1 in n2 or n2 in n1:
        len_ratio = min(len1, len2) / max(len1, len2)
        if len_ratio >= 0.80:
            return 0.90 + 0.10 * len_ratio

    w1 = set(n1.split())
    w2 = set(n2.split())
    if not w1 or not w2:
        return 0.0

    overlap = len(w1 & w2)
    if overlap == 0:
        return 0.0

    # Lọc qua Jaccard similarity (phải giao nhau ít nhất 50% tổng số từ khóa)
    jaccard = overlap / len(w1 | w2)
    if jaccard < 0.50:
        return 0.0

    # Đối soát trực tiếp theo thứ tự từ gốc trong chuỗi
    return SequenceMatcher(None, n1, n2).ratio()

def compute_similarity(str1, str2):
    n1 = normalize_for_matching(str1)
    n2 = normalize_for_matching(str2)
    return compute_similarity_fast(n1, n2)

def is_valid_novel_playlist(title, exclude_keywords):
    t = title.strip().lower()
    for ex in exclude_keywords:
        ex_l = ex.strip().lower()
        if ex_l and (t == ex_l or (ex_l in t and len(t) <= len(ex_l) + 6)):
            return False
    return True



# =====================================================================
# MODULE: tientrinh/don_audio.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Đối chiếu Audio Đã Xuất & Lịch Sử Xuất (dulieuedit/luu_tru.txt) với Video Đã Đăng YouTube,
và luồng xóa an toàn để giải phóng bộ nhớ.
AudioYT Workspace
"""
import os
import re
import time
from PyQt6.QtCore import QThread, pyqtSignal

try:
    pass
except ImportError:
    from xuly_du_lieu.yt_matcher import strip_accents, clean_display_title

AUDIO_EXTENSIONS = (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac")
RE_RENDER_RANGE = re.compile(r"([a-zA-Z0-9_.-]+\.wav) đến ([a-zA-Z0-9_.-]+\.wav)")
RE_PART_NUM = re.compile(r"Đã\s*xuất\s*Phần\s*(\d+)", re.IGNORECASE)


def natural_sort_key(s: str):
    """Sắp xếp tự nhiên theo số cho tên file âm thanh"""
    return [int(text) if text.isdigit() else text.lower() for text in re.split(r'(\d+)', s)]


def format_audio_size(num_bytes: int) -> str:
    if num_bytes <= 0:
        return "0 MB"
    if num_bytes >= 1024 * 1024 * 1024:
        return f"{num_bytes / (1024 * 1024 * 1024):.2f} GB"
    return f"{num_bytes / (1024 * 1024):.1f} MB"


def scan_story_audio_and_history(story_dir: str) -> dict:
    """
    Quét nhanh file audio đã xuất và đọc lịch sử xuất video (dulieuedit/luu_tru.txt)
    trong 1 thư mục truyện.
    """
    all_audio_files = []  # [(path, name, size)]
    wav_names = []
    total_audio_size = 0

    try:
        with os.scandir(story_dir) as it:
            for fe in it:
                if not fe.is_file():
                    continue
                fn_lower = fe.name.lower()
                if fn_lower.endswith(AUDIO_EXTENSIONS):
                    try:
                        sz = fe.stat().st_size
                    except OSError:
                        sz = 0
                    all_audio_files.append((fe.path, fe.name, sz))
                    total_audio_size += sz
                    if fn_lower.endswith(".wav"):
                        wav_names.append(fe.name)
    except Exception:
        pass

    all_audio_files.sort(key=lambda x: natural_sort_key(x[1]))
    wav_names.sort(key=natural_sort_key)
    wav_size_map = {name: sz for _, name, sz in all_audio_files if name.lower().endswith(".wav")}

    log_file = os.path.join(story_dir, "dulieuedit", "luu_tru.txt")
    exported_parts = []
    exported_parts_total = 0

    if os.path.isfile(log_file):
        try:
            with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()

            seen_parts = set()
            part_map = {}
            unnumbered_parts = []
            for raw_line in lines:
                line = raw_line.strip()
                if not line:
                    continue
                m_part = RE_PART_NUM.search(line)
                part_num = int(m_part.group(1)) if m_part else 0
                if part_num > 0 and "Đã xuất Phần" in line:
                    seen_parts.add(part_num)

                m_range = RE_RENDER_RANGE.search(line)
                if m_range and "Đã xóa" not in line and wav_names:
                    start_wav = m_range.group(1)
                    end_wav = m_range.group(2)
                    try:
                        s_idx = wav_names.index(start_wav)
                        e_idx = wav_names.index(end_wav)
                        if s_idx <= e_idx:
                            part_files = []
                            part_size = 0
                            for wf in wav_names[s_idx:e_idx + 1]:
                                wf_path = os.path.join(story_dir, wf)
                                if os.path.exists(wf_path):
                                    sz = wav_size_map.get(wf, 0)
                                    part_files.append((wf_path, wf, sz))
                                    part_size += sz
                            if part_files:
                                part_obj = {
                                    "part": part_num,
                                    "start": start_wav,
                                    "end": end_wav,
                                    "files": part_files,
                                    "size": part_size,
                                }
                                if part_num > 0:
                                    part_map[part_num] = part_obj
                                else:
                                    unnumbered_parts.append(part_obj)
                    except ValueError:
                        pass

            exported_parts = list(part_map.values()) + unnumbered_parts
            exported_parts_total = max(len(seen_parts), len(exported_parts))
        except Exception:
            pass

    exported_parts.sort(key=lambda p: (p["part"] if p["part"] > 0 else 999999, natural_sort_key(p["start"])))

    return {
        "audio_count": len(all_audio_files),
        "audio_size": total_audio_size,
        "all_audio_files": all_audio_files,
        "log_file": log_file,
        "exported_parts": exported_parts,
        "exported_parts_total": exported_parts_total,
    }


def _normalize_folder_key(name: str) -> str:
    """Chuẩn hóa tên thư mục (loại dấu tiếng Việt, giữ chữ-số ASCII) để đối chiếu chính xác."""
    s = strip_accents((name or "").strip()).lower()
    return re.sub(r"[^a-z0-9]+", "", s)


def _dir_has_audio(dir_path: str) -> bool:
    """Kiểm tra nhanh thư mục có chứa ít nhất 1 file audio hay không."""
    if not dir_path or not os.path.isdir(dir_path):
        return False
    try:
        with os.scandir(dir_path) as it:
            for fe in it:
                if fe.is_file() and fe.name.lower().endswith(AUDIO_EXTENSIONS):
                    return True
    except Exception:
        pass
    return False


def build_audio_folder_index(exported_audio_dir: str) -> dict:
    """Lập chỉ mục tên thư mục trong thư mục Audio đã xuất để ghép nhanh với truyện."""
    index = {"exact": {}, "norm": {}, "clean_norm": {}}
    if not exported_audio_dir or not os.path.isdir(exported_audio_dir):
        return index
    try:
        with os.scandir(exported_audio_dir) as it:
            for e in it:
                if e.is_dir():
                    index["exact"][e.name] = e.path
                    norm_key = _normalize_folder_key(e.name)
                    if norm_key:
                        index["norm"].setdefault(norm_key, []).append(e.path)
                    clean_key = _normalize_folder_key(clean_display_title(e.name))
                    if clean_key:
                        index["clean_norm"].setdefault(clean_key, []).append(e.path)
    except Exception:
        pass
    return index


def resolve_story_audio_dir(story: dict, base_dir: str = "", exported_audio_dir: str = "", audio_index: dict = None) -> str:
    """
    Tìm thư mục chứa audio đã xuất của truyện:
    1. Thư mục khớp trong exported_audio_dir (Audioxuatkichban) — ưu tiên thư mục có chứa file audio
    2. audio_folder_path đã lưu (nếu tồn tại và có file audio)
    3. Thư mục trong base_dir (KichBanAudio - dự phòng)
    """
    saved_p = (story.get("audio_folder_path") or "").strip()
    folder = (story.get("folder") or "").strip()
    title = (story.get("title") or "").strip()
    translated_title = (story.get("translated_title") or "").strip()

    candidates = []
    seen_cands = set()

    def _add_cand(p: str):
        if p and p not in seen_cands:
            seen_cands.add(p)
            candidates.append(p)

    if exported_audio_dir and os.path.isdir(exported_audio_dir):
        idx = audio_index if audio_index is not None else build_audio_folder_index(exported_audio_dir)
        if folder and folder in idx["exact"]:
            _add_cand(idx["exact"][folder])
        for cand in (folder, title, translated_title):
            if not cand:
                continue
            nk = _normalize_folder_key(cand)
            if nk:
                for p in idx["norm"].get(nk, []):
                    _add_cand(p)
            ck = _normalize_folder_key(clean_display_title(cand))
            if ck:
                for p in idx["clean_norm"].get(ck, []):
                    _add_cand(p)

        for p in candidates:
            if _dir_has_audio(p):
                return p

    if saved_p and os.path.isdir(saved_p) and _dir_has_audio(saved_p):
        return saved_p

    if candidates:
        return candidates[0]

    if saved_p and os.path.isdir(saved_p):
        return saved_p

    if base_dir and folder:
        fallback = os.path.join(base_dir, folder)
        if os.path.isdir(fallback):
            return fallback

    return ""


def analyze_story_audio_vs_yt(story: dict, base_dir: str = "", exported_audio_dir: str = "", audio_index: dict = None) -> dict:
    """
    So sánh lịch sử xuất (luu_tru.txt) và file audio hiện có với số tập đã đăng trên YouTube.
    Trả về dict phân tích:
    - status: 'none' | 'yt_matched' | 'yt_partial' | 'yt_published_no_log' | 'dropped' | 'rendered_not_yt' | 'audio_only'
    - label: Chuỗi hiển thị ngắn gọn trên bảng chính
    - deletable_files: [(path, name, size)] các file được xác nhận an toàn để xóa
    - deletable_chunks: [{'part', 'start', 'end', 'files'}] để ghi log vào luu_tru.txt
    - deletable_size: int (bytes)
    - all_audio_files: [(path, name, size)]
    - audio_count, audio_size
    """
    story_dir = resolve_story_audio_dir(
        story, base_dir=base_dir, exported_audio_dir=exported_audio_dir, audio_index=audio_index
    )

    if story_dir and os.path.isdir(story_dir):
        disk = scan_story_audio_and_history(story_dir)
        disk["audio_folder_path"] = story_dir
    else:
        disk = {
            "audio_folder_path": "",
            "audio_count": story.get("audio_count", 0),
            "audio_size": story.get("audio_size", 0),
            "all_audio_files": [],
            "log_file": "",
            "exported_parts": [],
            "exported_parts_total": story.get("exported_parts_total", 0),
        }

    audio_count = disk["audio_count"]
    audio_size = disk["audio_size"]
    all_audio_files = disk["all_audio_files"]
    exported_parts = disk["exported_parts"]
    exported_total = disk["exported_parts_total"]

    is_pub = bool(story.get("is_published", False))
    is_drop = bool(story.get("is_dropped", False))
    yt_cnt = int(story.get("yt_video_count") or 0)

    if audio_count == 0:
        return {
            **disk,
            "status": "none",
            "label": "—",
            "deletable_files": [],
            "deletable_chunks": [],
            "deletable_size": 0,
            "can_clean_yt": False,
        }

    if is_drop:
        return {
            **disk,
            "status": "dropped",
            "label": "🚫 Bỏ đăng • Dọn được",
            "deletable_files": list(all_audio_files),
            "deletable_chunks": [],
            "deletable_size": audio_size,
            "can_clean_yt": True,
        }

    if is_pub and yt_cnt > 0:
        if exported_parts:
            matched_chunks = []
            matched_files = []
            seen_paths = set()
            for idx, p in enumerate(exported_parts, 1):
                p_num = p["part"] if p["part"] > 0 else idx
                if p_num <= yt_cnt:
                    matched_chunks.append(p)
                    for fp, fn, sz in p["files"]:
                        if fp not in seen_paths:
                            seen_paths.add(fp)
                            matched_files.append((fp, fn, sz))

            del_size = sum(x[2] for x in matched_files)
            if len(matched_chunks) == len(exported_parts) and yt_cnt >= max(exported_total, len(exported_parts)):
                label = f"✅ Đủ YT ({yt_cnt}/{max(exported_total, len(exported_parts))}) • Dọn được"
                status = "yt_matched"
                # Đã đăng đủ tất cả các phần lên YT -> dọn sạch toàn bộ file audio trong thư mục truyện
                matched_files = list(all_audio_files)
                del_size = audio_size
            elif matched_chunks:
                label = f"⚠️ Đã đăng {yt_cnt}/{max(exported_total, len(exported_parts))} phần YT"
                status = "yt_partial"
            else:
                label = f"⏳ Chưa khớp phần YT ({yt_cnt} tập)"
                status = "rendered_not_yt"

            return {
                **disk,
                "status": status,
                "label": label,
                "deletable_files": matched_files,
                "deletable_chunks": matched_chunks,
                "deletable_size": del_size,
                "can_clean_yt": bool(matched_files),
            }

        return {
            **disk,
            "status": "yt_published_no_log",
            "label": f"✅ Đã đăng YT ({yt_cnt} tập) • Dọn được",
            "deletable_files": list(all_audio_files),
            "deletable_chunks": [],
            "deletable_size": audio_size,
            "can_clean_yt": True,
        }

    if is_pub and yt_cnt == 0:
        return {
            **disk,
            "status": "yt_published_no_log",
            "label": "✅ Đã đánh dấu Đăng YT • Dọn được",
            "deletable_files": list(all_audio_files),
            "deletable_chunks": list(exported_parts),
            "deletable_size": audio_size,
            "can_clean_yt": True,
        }

    if exported_parts:
        return {
            **disk,
            "status": "rendered_not_yt",
            "label": f"🎬 Đã xuất {len(exported_parts)} phần (Chưa YT)",
            "deletable_files": [],
            "deletable_chunks": [],
            "deletable_size": 0,
            "can_clean_yt": False,
        }

    return {
        **disk,
        "status": "audio_only",
        "label": f"🎵 Chưa xuất video ({audio_count} file)",
        "deletable_files": [],
        "deletable_chunks": [],
        "deletable_size": 0,
        "can_clean_yt": False,
    }


class MainAudioCleanThread(QThread):
    """
    Luồng xóa audio đã xác nhận (đối chiếu luu_tru.txt & YouTube hoặc xóa toàn bộ audio).
    Giữ nguyên file kịch bản .txt và metadata .json.
    """
    progress = pyqtSignal(int, str)
    finished_clean = pyqtSignal(int, float, list)  # deleted_count, deleted_bytes, logs

    def __init__(self, jobs: list, clean_all_audio: bool = False, parent=None):
        super().__init__(parent)
        self.jobs = jobs
        self.clean_all_audio = clean_all_audio

    def run(self):
        deleted_count = 0
        deleted_bytes = 0
        logs = []
        total_jobs = max(len(self.jobs), 1)

        for idx, job in enumerate(self.jobs, 1):
            story = job["story"]
            analysis = job["analysis"]
            title = story.get("title") or story.get("folder", "")
            log_file = analysis.get("log_file", "")

            self.progress.emit(int((idx - 1) * 100 / total_jobs), f"Đang dọn audio: {title}...")

            if self.clean_all_audio:
                files_to_del = analysis.get("all_audio_files", [])
                chunks = []
            else:
                files_to_del = analysis.get("deletable_files", [])
                chunks = analysis.get("deletable_chunks", [])

            if chunks and not self.clean_all_audio:
                new_log_lines = []
                for ch in chunks:
                    cnt_ch = 0
                    for fp, fn, _sz in ch["files"]:
                        try:
                            if os.path.exists(fp):
                                sz = os.path.getsize(fp)
                                os.remove(fp)
                                deleted_bytes += sz
                                deleted_count += 1
                                cnt_ch += 1
                        except Exception as e:
                            logs.append(f"[-] Lỗi xóa {fn}: {e}")
                    if cnt_ch > 0:
                        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
                        new_log_lines.append(
                            f"[{now_str}] Đã xóa dọn dẹp thành công {cnt_ch} file wav từ {ch['start']} đến {ch['end']}."
                        )
                        logs.append(f"[+] {title}: Đã xóa Phần {ch['part']} ({ch['start']} -> {ch['end']}, {cnt_ch} file)")
                if new_log_lines and log_file:
                    try:
                        os.makedirs(os.path.dirname(log_file), exist_ok=True)
                        with open(log_file, "a", encoding="utf-8") as f:
                            for line in new_log_lines:
                                f.write(line + "\n")
                    except Exception as e:
                        logs.append(f"[-] Lỗi ghi luu_tru.txt ({title}): {e}")
            else:
                cnt_story = 0
                for fp, fn, _sz in files_to_del:
                    try:
                        if os.path.exists(fp):
                            sz = os.path.getsize(fp)
                            os.remove(fp)
                            deleted_bytes += sz
                            deleted_count += 1
                            cnt_story += 1
                    except Exception as e:
                        logs.append(f"[-] Lỗi xóa {fn}: {e}")
                if cnt_story > 0:
                    logs.append(f"[+] {title}: Đã xóa {cnt_story} file audio đã xuất.")
                    if log_file and os.path.isdir(os.path.dirname(log_file)):
                        try:
                            now_str = time.strftime("%Y-%m-%d %H:%M:%S")
                            with open(log_file, "a", encoding="utf-8") as f:
                                f.write(f"[{now_str}] Đã xóa dọn dẹp {cnt_story} file audio đã xuất.\n")
                        except Exception:
                            pass

        self.progress.emit(100, "Hoàn tất dọn audio!")
        self.finished_clean.emit(deleted_count, float(deleted_bytes), logs)


# =====================================================================
# MODULE: xuly_du_lieu/stv_fetcher.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Module bóc tách thông tin SangTacViet qua IP máy chủ 103.82.20.93
Hỗ trợ lấy link truyện SangTacViet và tự động tái tạo Link Truyện Gốc (Fanqie, Qidian, Faloo, SFACG...)
AudioYT Workspace
"""
import os
import sys
import re
import json
import time
import threading
import urllib.parse
import requests
import urllib3
from bs4 import BeautifulSoup

try:
    pass
    pass
except ImportError:
    pass
    from xuly_du_lieu.yt_matcher import clean_display_title

urllib3.disable_warnings()

_thread_local = threading.local()

def get_thread_session():
    if not hasattr(_thread_local, "session"):
        s = requests.Session()
        s.headers.update({
            'Host': APP_CONFIG.get("stv_config", {}).get("host", "sangtacviet.pro"),
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'vi,en-US;q=0.9,en;q=0.8',
        })
        _thread_local.session = s
    return _thread_local.session

def load_stv_cache():
    if os.path.exists(STV_CACHE_FILE):
        try:
            with open(STV_CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_stv_cache(cache):
    try:
        with open(STV_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def build_original_novel_url(host, book_id):
    """Tạo đường link gốc của các trang truyện Trung Quốc từ host và ID truyện"""
    if not host or not book_id:
        return ""
    h = str(host).lower().strip()
    bid = str(book_id).strip()
    if h == 'fanqie':
        return f"https://fanqienovel.com/page/{bid}"
    elif h == 'qidian':
        return f"https://www.qidian.com/book/{bid}/"
    elif h == 'faloo':
        return f"https://b.faloo.com/{bid}.html"
    elif h == 'sfacg':
        return f"https://book.sfacg.com/Novel/{bid}/"
    elif h in ['69shu', '69shuba']:
        return f"https://www.69shuba.com/book/{bid}.htm"
    elif h == 'uukanshu':
        return f"https://www.uukanshu.com/b/{bid}/"
    elif h == 'ciweimao':
        return f"https://www.ciweimao.com/book/{bid}"
    elif h == 'qimao':
        return f"https://www.qimao.com/shuku/{bid}/"
    elif h == 'zongheng':
        return f"https://www.zongheng.com/detail/{bid}"
    elif h == 'jjwxc':
        return f"https://www.jjwxc.net/onebook.php?novelid={bid}"
    return ""

def normalize_stv_url(url):
    """Chuẩn hóa link SangTacViet, chuyển slug thành URL đầy đủ"""
    if not url:
        return ""
    u = str(url).strip()
    if not u:
        return ""
    if u.startswith('http://') or u.startswith('https://'):
        return u
    # Nếu là dạng slug như: 7715-xuyen-thanh-... hoặc truyen/7715-...
    clean_slug = u.lstrip('/')
    if clean_slug.startswith('truyen/'):
        return f"https://sangtacviet.pro/{clean_slug}"
    return f"https://sangtacviet.pro/truyen/{clean_slug}/"

def convert_cn_url_to_stv_url(url):
    """Chuyển đổi URL truyện từ các trang web Trung Quốc sang URL nội bộ SangTacViet tương ứng"""
    if not url:
        return ""
    u = str(url).strip()
    if 'sangtacviet' in u or 'sitruyencv' in u:
        return u
    m_fq = re.search(r'fanqienovel\.com/(?:reader|page)/(\d+)', u)
    if m_fq:
        return f"https://sangtacviet.pro/truyen/fanqie/1/{m_fq.group(1)}/"
    m_sf = re.search(r'sfacg\.com/(?:Novel|c)/(\d+)', u, re.IGNORECASE)
    if m_sf:
        return f"https://sangtacviet.pro/truyen/sfacg/1/{m_sf.group(1)}/"
    m_fl = re.search(r'faloo\.com/(\d+)', u)
    if m_fl:
        return f"https://sangtacviet.pro/truyen/faloo/1/{m_fl.group(1)}/"
    m_cwm = re.search(r'ciweimao\.com/book/(\d+)', u)
    if m_cwm:
        return f"https://sangtacviet.pro/truyen/ciweimao/1/{m_cwm.group(1)}/"
    m_qd = re.search(r'qidian\.com/book/(\d+)', u)
    if m_qd:
        return f"https://sangtacviet.pro/truyen/qidian/1/{m_qd.group(1)}/"
    m_69 = re.search(r'69shu(?:ba)?\.com/book/(\d+)', u)
    if m_69:
        return f"https://sangtacviet.pro/truyen/69shu/1/{m_69.group(1)}/"
    return ""

def extract_origin_from_url(url):
    """Tự động phát hiện và sinh link gốc Trung Quốc từ link STV hoặc link truyện TQ"""
    if not url:
        return ""
    u = str(url).strip()
    
    # 1. Nếu là link Fanqie dạng reader -> đổi sang page
    m_fq = re.search(r'fanqienovel\.com/(?:reader|page)/(\d+)', u)
    if m_fq:
        return f"https://fanqienovel.com/page/{m_fq.group(1)}"
        
    # 2. Nếu đã là link các trang TQ phổ biến
    cn_domains = [
        'fanqienovel.com', 'book.sfacg.com', 'sfacg.com', 'qidian.com',
        'b.faloo.com', 'faloo.com', '69shu', '69shuba', 'qimao.com',
        'ciweimao.com', 'uukanshu', 'zongheng.com', 'jjwxc.net',
        'piaotia.com', 'ptwxz.com', 'biquge', 'bqg', 'shuquge', 'paoshu8',
        'twbook.cc', 'czbooks.net', 'feilu.com', '17k.com', 'shubaow',
        'soxscc.com', 'xsw.im', 'hetushu.com', 'kanshushenzhan.com', 'dxsxs.com'
    ]
    if any(d in u.lower() for d in cn_domains):
        return u
        
    # 3. Nếu là link SangTacViet có host và ID: sangtacviet.pro/truyen/{host}/{s1}/{id}/
    m_stv = re.search(r'sangtacviet\.(?:pro|vip|com)/truyen/([^/]+)/\d+/([^/]+)', u)
    if m_stv:
        h, bid = m_stv.group(1), m_stv.group(2)
        orig = build_original_novel_url(h, bid)
        if orig:
            return orig
            
    return ""

def get_china_source_badge(url):
    """Trả về nhãn nhận diện nguồn truyện Trung Quốc ngắn gọn kèm icon"""
    if not url:
        return ""
    u = str(url).lower()
    if 'fanqie' in u:
        bid = re.search(r'(\d+)', url)
        return f"🍅 Fanqie ({bid.group(1)[:6]}...)" if bid else "🍅 Fanqie Novel"
    elif 'sfacg' in u:
        bid = re.search(r'Novel/(\d+)', url, re.IGNORECASE)
        return f"📚 SFACG ({bid.group(1)})" if bid else "📚 SF Khinh Tiểu Thuyết"
    elif 'qidian' in u:
        bid = re.search(r'(\d+)', url)
        return f"📖 Qidian ({bid.group(1)})" if bid else "📖 Khởi Điểm (Qidian)"
    elif 'faloo' in u:
        return "⚡ Phi Lư (Faloo)"
    elif 'qimao' in u:
        bid = re.search(r'(\d+)', url)
        return f"🐱 Qimao ({bid.group(1)})" if bid else "🐱 Thất Miêu (Qimao)"
    elif '69shu' in u or '69shuba' in u:
        return "📕 69 Thư Ba"
    elif 'piaotia' in u:
        return "📑 Phiêu Thiên"
    elif 'biquge' in u or 'bqg' in u:
        return "📖 Bút Thú Các"
    elif 'ciweimao' in u:
        return "🦔 Thứ Vị Miêu"
    elif 'uukanshu' in u:
        return "📘 UUkanShu"
    elif 'czbooks' in u:
        return "📘 CZBooks"
    elif 'sangtacviet' in u or 'sitruyencv' in u:
        return "🌐 SangTacViet"
    elif url.startswith('http'):
        return "🇨🇳 Web Gốc TQ"
    return ""

def fetch_stv_by_url(url, session=None):
    if not url: return None
    s = session or get_thread_session()
    stv_cfg = APP_CONFIG.get("stv_config", {})
    stv_ip = stv_cfg.get("server_ip", "103.82.20.93")
    timeout = stv_cfg.get("timeout", 10)

    # Chuyển đổi link truyện Trung Quốc sang link STV nếu cần
    conv = convert_cn_url_to_stv_url(url)
    target_url = conv if conv else url

    parsed = urllib.parse.urlparse(target_url)
    path = parsed.path
    if parsed.query:
        path += f"?{parsed.query}"
    if not path.startswith('/'):
        path = '/' + path
    req_url = f"https://{stv_ip}{path}"

    for attempt in range(3):
        try:
            resp = s.get(req_url, verify=False, timeout=timeout)
            resp.encoding = 'utf-8'
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'html.parser')

                # 1. Tên hiển thị (h1 hoặc meta book_name)
                h1 = soup.find('h1', class_='cap')
                translated_title = h1.get_text(strip=True) if h1 else ''

                # 2. Meta tags
                m_author = soup.find('meta', {'property': 'og:novel:author'}) or soup.find('meta', {'name': 'og:novel:author'})
                author = m_author['content'].strip() if m_author else ''

                m_cat = soup.find('meta', {'property': 'og:novel:category'}) or soup.find('meta', {'name': 'og:novel:category'})
                category = m_cat['content'].strip() if m_cat else ''

                # 3. Ưu tiên lấy tóm tắt đầy đủ 100% từ thẻ div#book-sumary
                sum_div = soup.find('div', id='book-sumary') or soup.find(id='book-sumary')
                if sum_div:
                    desc = sum_div.get_text(separator='\n', strip=True)
                    desc = re.sub(r'\n{3,}', '\n\n', desc).strip()
                else:
                    m_desc = soup.find('meta', {'property': 'og:description'}) or soup.find('meta', {'name': 'description'})
                    desc = m_desc['content'].strip() if m_desc else ''

                # 4. Trích xuất bookinfo JSON
                cn_title = ''
                cn_author = ''
                origin_url = ''
                thumb = ''
                namevi = ''

                m_bi = re.search(r'var\s+bookinfo\s*=\s*(\{.*?\});', resp.text)
                if m_bi:
                    try:
                        bi = json.loads(m_bi.group(1))
                        cn_title = bi.get('name', '').strip()
                        cn_author = bi.get('author', '').strip()
                        namevi = bi.get('namevi', '').strip()
                        b_host = bi.get('host', '')
                        b_id = bi.get('id', '')
                        thumb = bi.get('thumb', '')
                        origin_url = build_original_novel_url(b_host, b_id)
                    except Exception:
                        pass

                if not translated_title:
                    translated_title = namevi

                # 5. Phân tích chi tiết khối Thông Tin (Hán việt, Tên gốc, Tác giả, Thể loại)
                hanviet_title = ''
                origin_name = ''
                author_info = ''
                category_info = ''

                for div in soup.find_all('div', class_='blk-body'):
                    txt = div.get_text(' ', strip=True)
                    if 'Hán việt:' in txt and not hanviet_title:
                        hanviet_title = re.sub(r'^Hán\s*việt\s*:\s*', '', txt, flags=re.I).strip()
                    elif 'Tên gốc:' in txt and not origin_name:
                        origin_name = re.sub(r'^Tên\s*gốc\s*:\s*', '', txt, flags=re.I).strip()
                    elif 'Tác giả:' in txt and not author_info:
                        author_info = re.sub(r'^Tác\s*giả\s*:\s*', '', txt, flags=re.I).strip()
                    elif 'Thể loại:' in txt and not category_info:
                        category_info = re.sub(r'^Thể\s*loại\s*:\s*', '', txt, flags=re.I).strip()

                # 6. Trạng thái truyện (ưu tiên bookstep logic chuẩn SangTacViet)
                status_clean = ''
                m_step = re.search(r'var\s+bookstep\s*=\s*(\d+)', resp.text) or re.search(r'bookstep\s*=\s*(\d+)', resp.text)
                if m_step:
                    step_val = int(m_step.group(1))
                    if step_val == 1:
                        status_clean = 'Đang ra'
                    elif step_val == 2:
                        status_clean = 'Tạm ngưng'
                    elif step_val == 3:
                        status_clean = 'Hoàn thành'

                if not status_clean:
                    m_st = soup.find('meta', {'property': 'og:novel:status'}) or soup.find('meta', {'name': 'og:novel:status'})
                    raw_st = m_st['content'].strip() if m_st else ''
                    if raw_st.lower() in ['còn tiếp', 'đang ra', 'tiếp tục']:
                        status_clean = 'Đang ra'
                    elif raw_st.lower() in ['hoàn thành', 'đã hoàn thành', 'toàn bản']:
                        status_clean = 'Hoàn thành'
                    elif raw_st.lower() in ['tạm ngưng']:
                        status_clean = 'Tạm ngưng'
                    else:
                        status_clean = raw_st

                # Chuẩn hóa link SangTacViet
                clean_stv_url = url
                if not clean_stv_url.startswith('http'):
                    clean_stv_url = f"https://sangtacviet.pro{path}"

                if not origin_url and clean_stv_url:
                    origin_url = extract_origin_from_url(clean_stv_url)

                final_cn_title = cn_title or origin_name
                final_author = author_info or author or cn_author
                final_category = category_info or category

                return {
                    'title': hanviet_title if hanviet_title else (translated_title or final_cn_title),
                    'hanviet_title': hanviet_title,
                    'translated_title': translated_title,
                    'author': final_author,
                    'cn_title': final_cn_title,
                    'cn_author': cn_author,
                    'status': status_clean,
                    'category': final_category,
                    'description': desc,
                    'source_link': clean_stv_url,
                    'origin_link': origin_url,
                    'thumb': thumb
                }
        except Exception:
            time.sleep(0.5)
    return None

def search_stv_by_title(title, session=None):
    clean_t = clean_display_title(title)
    if not clean_t: return None
    s = session or get_thread_session()
    stv_cfg = APP_CONFIG.get("stv_config", {})
    stv_ip = stv_cfg.get("server_ip", "103.82.20.93")
    stv_host = stv_cfg.get("host", "sangtacviet.pro")
    timeout = stv_cfg.get("timeout", 10)

    q = urllib.parse.quote(clean_t)
    url = f"https://{stv_ip}/io/searchtp/searchBooks?findinname={q}"
    post_headers = {
        'X-Requested-With': 'XMLHttpRequest',
        'Content-Type': 'application/x-www-form-urlencoded'
    }

    try:
        resp = s.post(url, data='ignores=', headers=post_headers, verify=False, timeout=timeout)
        resp.encoding = 'utf-8'
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, 'html.parser')
            book_links = soup.find_all('a', class_='booksearch')
            if not book_links:
                words = clean_t.split()
                if len(words) > 4:
                    short_q = urllib.parse.quote(' '.join(words[:4]))
                    short_url = f"https://{stv_ip}/io/searchtp/searchBooks?findinname={short_q}"
                    resp2 = s.post(short_url, data='ignores=', headers=post_headers, verify=False, timeout=timeout)
                    resp2.encoding = 'utf-8'
                    soup2 = BeautifulSoup(resp2.text, 'html.parser')
                    book_links = soup2.find_all('a', class_='booksearch')

            if book_links:
                first_a = book_links[0]
                href = first_a.get('href')
                if href:
                    full_url = f"https://{stv_host}{href}"
                    return fetch_stv_by_url(full_url, session=s)
    except Exception:
        pass
    return None

def get_novel_info_stv(url=None, title=None, cache=None, force_refresh=False):
    key = url or title
    if not key: return None
    if not force_refresh and cache is not None and key in cache:
        cached_item = cache[key]
        cached_time = cached_item.get('cached_at', 0)
        ttl = APP_CONFIG.get("stv_config", {}).get("cache_ttl_days", 7) * 86400
        # Kiểm tra cache có đầy đủ mô tả không
        desc_val = cached_item.get('description', '')
        has_full_desc = bool(desc_val)
        if has_full_desc and len(desc_val) < 150 and desc_val.endswith('...'):
            has_full_desc = False
        if time.time() - cached_time < ttl and has_full_desc:
            return cached_item

    s = get_thread_session()
    res = None
    target_url = convert_cn_url_to_stv_url(url) if url else ""
    if not target_url and url and ('sangtacviet' in url or 'sitruyencv' in url or url.startswith('/truyen/')):
        target_url = url

    if target_url:
        res = fetch_stv_by_url(target_url, session=s)
        if not (res and (res.get('author') or res.get('cn_title'))):
            res = None

    if not res and title:
        res = search_stv_by_title(title, session=s)

    if res:
        res['cached_at'] = time.time()
        if cache is not None:
            cache[key] = res
            if res.get('source_link') and res['source_link'] != key:
                cache[res['source_link']] = res
    return res


# =====================================================================
# MODULE: xuly_du_lieu/bo_loc_truyen.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Bộ lọc & tìm kiếm truyện nâng cao
Tự động tối ưu hóa tốc độ tìm kiếm siêu tốc với Search Cache và Accent Stripping
AudioYT Workspace
"""

def prepare_story_search_keys(story):
    """Tạo chỉ mục tìm kiếm siêu tốc cho 1 bộ truyện"""
    raw = (
        f"{story.get('title', '')} {story.get('translated_title', '')} "
        f"{story.get('author', '')} {story.get('cn_title', '')} "
        f"{story.get('folder', '')} {story.get('source_link', '')} "
        f"{story.get('origin_link', '')}"
    ).lower()
    story['_search_raw'] = raw
    story['_search_stripped'] = strip_accents(raw)
    return raw, story['_search_stripped']

def index_all_stories(stories):
    """Đánh chỉ mục trước toàn bộ danh sách truyện"""
    for s in stories:
        prepare_story_search_keys(s)

def filter_stories(stories, keyword="", yt_mode=0, channel_filter="Tất cả kênh", status_filter="Tất cả tiến độ"):
    """
    Lọc danh sách truyện theo các tiêu chí:
    - keyword: tìm kiếm theo tên, tác giả, tên tiếng Trung, thư mục, link nguồn (hỗ trợ cả có dấu & không dấu)
    - yt_mode: 0 = Tất cả, 1 = Chỉ truyện CHƯA ĐĂNG (Cần làm), 2 = Đã đăng YouTube, 3 = BỎ KHÔNG ĐĂNG, 4 = Chuẩn bị cào
    - channel_filter: Lọc theo kênh cụ thể hoặc Chưa đăng
    - status_filter: Lọc theo trạng thái Hoàn thành / Đang ra / Tạm ngưng
    """
    kw = keyword.strip().lower()
    kw_stripped = strip_accents(kw) if kw else ""
    results = []

    for s in stories:
        if kw:
            raw = s.get('_search_raw')
            stripped = s.get('_search_stripped')
            if raw is None or stripped is None:
                raw, stripped = prepare_story_search_keys(s)

            if kw not in raw and kw_stripped not in stripped:
                continue

        is_pub = s.get('is_published', False)
        is_drop = s.get('is_dropped', False)
        is_planned = s.get('is_planned', False)
        has_audio = int(s.get('audio_count') or 0) > 0

        # yt_mode: 0 = Tất cả, 1 = Chỉ chưa làm (loại bỏ đã đăng, bỏ đăng, chuẩn bị cào),
        # 2 = Đã đăng, 3 = Bỏ không đăng, 4 = Chuẩn bị cào,
        # 5 = Có audio đã xuất, 6 = Có audio & Đã đăng/Bỏ đăng (Dọn được)
        if yt_mode == 1 and (is_pub or is_drop or is_planned):
            continue
        if yt_mode == 2 and not is_pub:
            continue
        if yt_mode == 3 and not is_drop:
            continue
        if yt_mode == 4 and not is_planned:
            continue
        if yt_mode == 5 and not has_audio:
            continue
        if yt_mode == 6 and not (has_audio and (is_pub or is_drop)):
            continue

        if channel_filter != "Tất cả kênh":
            if channel_filter == "Chưa đăng" and is_pub:
                continue
            elif channel_filter != "Chưa đăng" and s.get('channel') != channel_filter:
                continue

        if status_filter != "Tất cả tiến độ":
            if status_filter.lower() not in s.get('status', '').lower():
                continue

        results.append(s)

    return results


def _norm_url_key(url: str) -> str:
    return (url or "").strip().rstrip("/").lower()


def _norm_title_key(title: str) -> str:
    return strip_accents((title or "").strip().lower())


def merge_scanned_with_existing(scanned: list, existing_stories: list) -> tuple:
    """
    Hợp nhất kết quả quét thư mục cục bộ với danh sách truyện hiện có:
    - Bảo toàn thông tin YT / metadata đã lưu cho các thư mục cũ.
    - Tự động ghép nối & nâng cấp truyện 'Chuẩn bị cào' (is_planned) khi phát hiện
      thư mục tương ứng đã xuất hiện trên ổ đĩa (khớp theo link hoặc tên truyện).
    - Giữ lại các truyện 'Chuẩn bị cào' chưa có thư mục trên ổ đĩa.
    Trả về: (merged_stories, new_count, promoted_count)
    """
    old_map = {s['folder']: s for s in existing_stories if s.get('folder')}
    planned_list = [s for s in existing_stories if s.get('is_planned') and not s.get('folder')]

    matched_planned_ids = set()
    new_count = 0
    promoted_count = 0
    merged = []

    def _find_matching_planned(story_dict):
        s_src = _norm_url_key(story_dict.get('source_link', ''))
        s_orig = _norm_url_key(story_dict.get('origin_link', ''))
        s_title = _norm_title_key(story_dict.get('title', ''))
        s_folder = _norm_title_key(story_dict.get('folder', ''))

        for idx, p in enumerate(planned_list):
            if idx in matched_planned_ids:
                continue
            p_src = _norm_url_key(p.get('source_link', ''))
            p_orig = _norm_url_key(p.get('origin_link', ''))
            p_title = _norm_title_key(p.get('title', ''))
            p_trans = _norm_title_key(p.get('translated_title', ''))

            if s_src and p_src and s_src == p_src:
                return idx, p
            if s_orig and p_orig and s_orig == p_orig:
                return idx, p
            if s_title and (s_title == p_title or (p_trans and s_title == p_trans)):
                return idx, p
            if s_folder and p_title and (p_title in s_folder or s_folder in p_title):
                return idx, p
        return None, None

    def _copy_preserved_fields(dst, src):
        dst['is_published'] = src.get('is_published', False)
        dst['is_dropped'] = src.get('is_dropped', False)
        dst['channel'] = src.get('channel', '—')
        dst['playlist_link'] = src.get('playlist_link', '')
        dst['playlist_title'] = src.get('playlist_title', '')
        dst['yt_video_count'] = src.get('yt_video_count', 0)
        for field in (
            'translated_title', 'upload_title', 'author', 'cn_title',
            'category', 'description', 'source_link', 'origin_link'
        ):
            if not dst.get(field) and src.get(field):
                dst[field] = src[field]

    for s in scanned:
        f = s.get('folder', '')
        if f in old_map:
            _copy_preserved_fields(s, old_map[f])
        else:
            p_idx, p_story = _find_matching_planned(s)
            if p_story is not None:
                matched_planned_ids.add(p_idx)
                _copy_preserved_fields(s, p_story)
                s['is_planned'] = False
                s['is_new'] = True
                promoted_count += 1
            else:
                new_count += 1
                s['is_new'] = True
        merged.append(s)

    # Giữ lại các truyện chuẩn bị cào chưa có thư mục
    for idx, p in enumerate(planned_list):
        if idx not in matched_planned_ids:
            merged.append(p)

    return merged, new_count, promoted_count



# =====================================================================
# MODULE: xuly_du_lieu/mota_generator.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Module sinh mô tả chuẩn hóa cho Video YouTube và Danh Sách Phát (Playlist & Phân Tích REA)
AudioYT Workspace
"""
import os
import re

DEFAULT_VIDEO_DESC_TEMPLATE = """🎧 THÔNG TIN NỘI DUNG (AUDIO TRUYỆN):
► Tên truyện: [ {title} ]
► Tác giả: [ {author} ]
► Thể loại: [ {category} ]
► Nhóm dịch/công cụ dịch: [ Convert ]
► Giọng đọc / Audio: [Tool tự phát triển và các giọng đọc được chia sẻ]
► Danh Sách Phát: [ {playlist_info} ]
...

♬ Chào mừng các bạn đến với Sɦυ｡
* Nơi mang đến những cuốn tiểu thuyết và audio truyện đầy cảm xúc.
* Nếu các bạn thấy hay và yêu thích những câu chuyện này, hãy nhấn Like, Share, Subscribe để ủng hộ mình nhé. Đừng quên nhấn vào Chuông 🔔 bên cạnh để không bỏ lỡ những video và chương truyện mới nhất!

✨ Chúc các bạn có những phút giây đắm chìm vào thế giới truyện thật thư giãn!

☕ ỦNG HỘ KÊNH (DONATE):
Nếu yêu thích nội dung, bạn có thể donate ủng hộ mình một cốc nước để kênh có thêm động lực duy trì và ra nhiều video hay hơn nhé:
► Ngân hàng: MB Bank
► Số tài khoản: 31403112004

🎨 NGUỒN:
→ [ {origin_link} ]

💻 ĐỘI NGŨ THỰC HIỆN:
* Video Editor By: Sɦυ｡
* Program: Tool tự phát triển

🌐 KẾT NỐI VỚI MÌNH:
* YouTube: [https://www.youtube.com/@Shu.otaku.t]
* YouTube: [https://www.youtube.com/@ShuShuneAudio]
* TikTok: [https://www.tiktok.com/@shu.otaku.t]
* Cộng đồng: [https://www.facebook.com/share/g/1CJMaiccRP/]
* Nhận đề xuất: [https://docs.google.com/forms/d/e/1FAIpQLSeknPAmEwzoP3aKJiuNvJr2bo-y4mqZMtREn7DcJUkPr-_5cg/viewform]

⚠️ ĐIỀU KHOẢN BẢN QUYỀN / COPYRIGHT DISCLAIMER:
Eng:
© This is a channel created for relaxation, sharing audio stories. If any author, producer, or label has an issue with any of the uploads (including the audio, stories, or images used), please contact us, and it will be deleted immediately.
🚫 Copyright belongs to Sɦυ｡ - Please do NOT reup content from this channel in any form.
✔️ Thanks for listening!
✉ For More Information Please Contact Via Email: nho.macarong@gmail.com

Vi:
© Đây là kênh được tạo ra với mục đích thư giãn, chia sẻ truyện audio. Nếu bất kỳ tác giả, nhà sản xuất nào có vấn đề với bất kỳ nội dung tải lên nào (bao gồm âm thanh, cốt truyện và hình ảnh), vui lòng liên hệ với chúng tôi và nội dung sẽ bị xóa ngay lập tức.
🚫 BẢN QUYỀN THUỘC VỀ Sɦυ｡ - VUI LÒNG KHÔNG REUP NỘI DUNG TỪ KÊNH CỦA TÔI DƯỚI MỌI HÌNH THỨC.
✔️ Cảm ơn các bạn đã lắng nghe!
✉ Mọi Thông Tin Chi Tiết Vui Lòng Liên Hệ Qua Email: nho.macarong@gmail.com

📌 TAGS:
► #shuSɦυ｡ #audiotruyen #truyenaudio #tieuthuyet #xh #shost"""

DEFAULT_PLAYLIST_DESC_TEMPLATE = """- Tóm tắt truyện:
{description}
------------------
- Thông tin truyện:
Tên gốc:   {cn_title}
Hán việt:      {title}
{translated_info}Tác giả:       {author}
Thể loại:     {category}"""

DEFAULT_PROMPT_TRANSLATE_TITLE_TEMPLATE = """- Tóm tắt truyện:
{description}
------------------
- Thông tin truyện:
Tên gốc:   {cn_title}
Hán việt:      {title}
{translated_info}Tác giả:       {author}
Thể loại:     {category}
------------------
dịch tên truyện hay làm tiêu đề cho audio bám sát nghĩa gốc"""

DEFAULT_PROMPT_COVER_IMAGE_TEMPLATE = """- Tóm tắt truyện:
{description}
------------------
- Thông tin truyện:
Tên gốc:   {cn_title}
Hán việt:      {title}
{translated_info}Tác giả:       {author}
Thể loại:     {category}
-----------------------
An official anime light novel cover art, expanded strictly into a 16:9 widescreen format. Strictly preserve the exact character poses, designs, background composition, and unique visual style of the reference image, naturally extending the canvas to 16:9. Completely remove all original text, titles, author names, logos, watermarks, and typography from the reference image. In the exact same position as the original title, add the new Vietnamese title: "{cover_title}".

DYNAMIC TYPOGRAPHY INSTRUCTIONS:
- The font type, artistic style, brush strokes, curves, and layout of the new title must automatically match and mimic the specific typography style found in the reference image.
- The color scheme (fill color, gradients, outlines, and glow effects) of the new text must dynamically adapt to and strictly match the exact color palette of the original title in the reference image.
- Absolutely NO other text, sub-text, authors, or secondary characters anywhere else on the image.

High-resolution, polished official anime cover aesthetic, pristine YouTube background composition.
------------------
tạo ảnh bìa dựa vào Tóm tắt truyện để xây dựng bố cục ảnh (ảnh đúng dắn không hở hang, 16+)"""


def _get_configured_prompt_template(key: str, default_value: str) -> str:
    """Lấy mẫu prompt tùy chỉnh từ APP_CONFIG nếu có, ngược lại dùng mặc định."""
    try:
        pass
    except ImportError:
        try:
            pass
        except ImportError:
            return default_value
    custom = (APP_CONFIG.get("ai_prompts") or {}).get(key, "")
    return custom.strip() if isinstance(custom, str) and custom.strip() else default_value


def _extract_story_meta(story: dict) -> dict:
    """Chuẩn hóa các trường metadata chung dùng cho mô tả Playlist và Prompt AI."""
    story = story or {}
    title_hv = (story.get('title') or '').strip()
    trans_title = (story.get('translated_title') or '').strip()
    upload_title = (story.get('upload_title') or '').strip()
    cn_title = (story.get('cn_title') or '').strip()
    author = (story.get('author') or '').strip()
    category = (story.get('category') or '').strip()
    description = (story.get('description') or '').strip()
    if not description:
        description = "(Đang cập nhật tóm tắt nội dung)"

    trans_line = (
        f"Tên dịch:      {trans_title}\n"
        if (trans_title and trans_title.lower() != title_hv.lower())
        else ""
    )
    cover_title = upload_title or trans_title or get_clean_search_title(story) or title_hv or "<Điền tên truyện dịch>"

    return {
        'title': title_hv,
        'translated_title': trans_title,
        'upload_title': upload_title,
        'translated_info': trans_line,
        'cn_title': cn_title,
        'author': author,
        'category': category,
        'description': description,
        'cover_title': cover_title,
    }


def _render_story_template(template: str, meta: dict) -> str:
    """Điền các placeholder thông tin truyện vào mẫu văn bản."""
    res = template
    for k, v in meta.items():
        res = res.replace(f"{{{k}}}", v)
    return res

def get_clean_search_title(story: dict) -> str:
    """
    Trả về tên truyện sạch nhất để phục vụ tìm kiếm bên các tool khác (analysis_stv, caotruyenSTV, Google...)
    Loại bỏ các tiền tố trạng thái [Hoàn Thành] |, Hoàn thành -, etc.
    Ưu tiên Tên Truyện Dịch hoặc Tên Hán Việt.
    """
    if not story:
        return ""
    t_trans = (story.get('translated_title') or '').strip()
    t_raw = (story.get('title') or '').strip()
    t_folder = (story.get('folder') or '').strip()

    t = t_trans if t_trans else (t_raw if t_raw else t_folder)
    # Xóa các tiền tố trạng thái phổ biến
    t = re.sub(r'^[\[(]?(?:hoàn\s*thành|đang\s*ra|tạm\s*ngưng|chưa\s*rõ|full)[\])]?\s*[-|:]\s*', '', t, flags=re.IGNORECASE).strip()
    return t

def build_video_description(story: dict, template: str = None) -> str:
    """
    Tạo nội dung mô tả video YouTube theo mẫu chuẩn kênh Shu.
    Hỗ trợ hiển thị tên truyện dịch và tên Hán Việt nếu khác nhau.
    Đọc template từ config nếu có (ai_prompts.video_desc_template).
    """
    tpl = template or _get_configured_prompt_template(
        "video_desc_template", DEFAULT_VIDEO_DESC_TEMPLATE
    )
    title_hv = (story.get('title') or '').strip()
    trans_title = (story.get('translated_title') or '').strip()
    author = (story.get('author') or '').strip()
    
    # Chỉ dùng Tên Hán Việt ở dòng Tên truyện trong mô tả video (nếu trống mới fallback sang tên dịch)
    display_title = title_hv if title_hv else trans_title
    
    pl_link = (story.get('playlist_link') or '').strip()
    pl_info = pl_link if (pl_link and pl_link.startswith('http')) else "Tôi tự thêm"
    
    orig = (story.get('origin_link') or '').strip()
    if not orig:
        orig = (story.get('source_link') or '').strip()
    if not orig:
        orig = "Đang cập nhật"

    # Định dạng lại trường Tác giả & Thể loại nếu rỗng
    author_str = author if author else ""
    category_str = (story.get('category') or '').strip()

    desc = tpl.replace("{title}", display_title)
    desc = desc.replace("{author}", author_str)
    desc = desc.replace("{category}", category_str)
    desc = desc.replace("{playlist_info}", pl_info)
    desc = desc.replace("{origin_link}", orig)
    return desc

def build_playlist_description(story: dict, template: str = None) -> str:
    """
    Tạo nội dung mô tả Danh sách phát YouTube và Phân tích đọc truyện với REA (E:\\Code\\rea-main).
    Hỗ trợ hiển thị riêng biệt Tên Gốc, Tên Hán Việt và Tên Dịch.
    Đọc template từ config nếu có (ai_prompts.playlist_desc_template).
    """
    tpl = template or _get_configured_prompt_template(
        "playlist_desc_template", DEFAULT_PLAYLIST_DESC_TEMPLATE
    )
    return _render_story_template(tpl, _extract_story_meta(story))


def build_prompt_translate_title(story: dict, template: str = None) -> str:
    """
    Tạo sẵn Prompt AI dịch tên truyện làm tiêu đề audio bám sát nghĩa gốc,
    tự động điền Tóm tắt và Thông tin truyện (Tên gốc, Hán Việt, Tên dịch, Tác giả, Thể loại).
    """
    tpl = template or _get_configured_prompt_template(
        "translate_title_template", DEFAULT_PROMPT_TRANSLATE_TITLE_TEMPLATE
    )
    return _render_story_template(tpl, _extract_story_meta(story))


_RE_CHAPTER_SEP = re.compile(r'\n-{10,}\n')


def read_first_chapter(story: dict, max_chars: int = None) -> str:
    """
    Đọc toàn bộ nội dung Chương 1 từ file kịch bản .txt đầu tiên của truyện.
    Các chương phân cách bằng dòng '---...---' (>=10 gạch).
    Trả về chuỗi rỗng nếu không tìm thấy thư mục / file.
    """
    try:
        pass
    except ImportError:
        try:
            pass
        except ImportError:
            return ""

    base_dir = APP_CONFIG.get("base_audio_dir", "")
    folder = (story.get("folder") or "").strip()
    if not base_dir or not folder:
        return ""

    story_dir = os.path.join(base_dir, folder)
    if not os.path.isdir(story_dir):
        return ""

    try:
        txt_files = sorted(
            f for f in os.listdir(story_dir) if f.lower().endswith(".txt")
        )
    except Exception:
        return ""

    if not txt_files:
        return ""

    # Ưu tiên file ch1 / chuong1 nếu có, ngược lại lấy file đầu tiên theo alphabet
    priority_patterns = [
        re.compile(r'^(?:ch|chuong|chương)\s*0*1[^0-9]', re.IGNORECASE),
        re.compile(r'0*1', re.IGNORECASE),
    ]
    chosen_file = txt_files[0]
    for pat in priority_patterns:
        matched = [f for f in txt_files if pat.search(f)]
        if matched:
            chosen_file = sorted(matched)[0]
            break

    file_path = os.path.join(story_dir, chosen_file)
    try:
        with open(file_path, encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except Exception:
        return ""

    # Tách thành các chương; chương đầu là index 0 sau khi split
    parts = _RE_CHAPTER_SEP.split(raw)
    # Phần đầu (trước dấu ngăn đầu tiên) thường là header rỗng hoặc chapter 1
    # Lọc bỏ phần rỗng ở đầu
    chapters = [p.strip() for p in parts if p.strip()]
    if not chapters:
        return ""

    chapter_text = chapters[0]
    if max_chars and len(chapter_text) > max_chars:
        chapter_text = chapter_text[:max_chars] + "\n[...cắt bớt...]"
    return chapter_text


def build_prompt_cover_image(story: dict, template: str = None, custom_title: str = None) -> str:
    """
    Tạo sẵn Prompt AI dựng ảnh bìa Light Novel 16:9 bám sát tóm tắt truyện,
    tự động điền thông tin truyện và Tên Truyện Dịch vào vị trí tiêu đề tiếng Việt.
    """
    tpl = template or _get_configured_prompt_template(
        "cover_image_template", DEFAULT_PROMPT_COVER_IMAGE_TEMPLATE
    )
    meta = _extract_story_meta(story)
    if custom_title and custom_title.strip():
        meta['cover_title'] = custom_title.strip()
    return _render_story_template(tpl, meta)

def build_playlist_title(story: dict) -> str:
    """
    Sinh tiêu đề Danh sách phát YouTube theo chuẩn: 'Trạng thái | Tên truyện'
    Ưu tiên Tên Truyện Dịch nếu có, sau đó đến Tên Hán Việt hoặc tên thư mục.
    """
    if not story:
        return ""
    custom_pl = (story.get('playlist_title') or '').strip()
    if custom_pl:
        return custom_pl

    status = (story.get('status') or '').strip()
    trans_title = (story.get('translated_title') or '').strip()
    title = trans_title if trans_title else (story.get('title') or '').strip()
    folder = (story.get('folder') or '').strip()

    if (not status or status in ['Chưa rõ', '—', '']) and folder:
        m = re.match(r'^(Hoàn [Tt]hành|Đang [Rr]a|Tạm [Nn]gưng|[Ff]ull|Chưa [Rr]õ)\s*[-_:]\s*(.+)$', folder, re.IGNORECASE)
        if m:
            raw_st = m.group(1).strip().lower()
            if raw_st in ('hoàn thành', 'full'):
                status = 'Hoàn thành'
            elif raw_st == 'đang ra':
                status = 'Đang ra'
            elif raw_st == 'tạm ngưng':
                status = 'Tạm ngưng'
            else:
                status = raw_st.capitalize()
            if not title:
                title = m.group(2).strip()

    if not title and folder:
        title = folder

    if status:
        return f"{status} | {title}"
    return title


# =====================================================================
# MODULE: xuly_du_lieu/xuat_excel.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Module xuất báo cáo kiểm soát kịch bản ra Excel nhiều tab (.xlsx), CSV
và xuất/nhập gói dữ liệu di động (.json) để chuyển sang máy khác.
AudioYT Workspace
"""
import os
import csv
import json
import datetime
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

try:
    pass
    pass
except ImportError:
    pass
    pass


def _get_pub_status_text(s: dict) -> str:
    if s.get("is_dropped"):
        return "Bỏ không đăng"
    if s.get("is_planned"):
        return "Chuẩn bị cào"
    if s.get("is_published"):
        return "Đã đăng"
    return "Chưa làm"


def _write_story_sheet(ws, stories_subset: list, headers: list, header_font, header_fill, thin_border):
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A2"
    ws.append(headers)

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for r_idx, s in enumerate(stories_subset, 2):
        pub_text = _get_pub_status_text(s)
        a_cnt = int(s.get("audio_count") or 0)
        a_sz = int(s.get("audio_size") or 0)
        audio_text = f"{a_cnt} file ({format_audio_size(a_sz)})" if a_cnt > 0 else "—"

        row_data = [
            r_idx - 1,
            s.get("crawl_date", ""),
            s.get("title", ""),
            s.get("translated_title", ""),
            s.get("chapters", 0),
            s.get("yt_video_count", 0),
            audio_text,
            s.get("status", "Chưa rõ"),
            pub_text,
            s.get("channel", "—"),
            s.get("author", ""),
            s.get("cn_title", ""),
            s.get("category", ""),
            s.get("source_link", ""),
            s.get("origin_link", ""),
            s.get("playlist_link", ""),
            s.get("folder", ""),
        ]
        ws.append(row_data)

        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=col_idx)
            cell.font = Font(name="Segoe UI", size=10)
            cell.border = thin_border
            cell.alignment = Alignment(vertical="center")

            if col_idx in (1, 2, 5, 6, 7, 8, 9):
                cell.alignment = Alignment(horizontal="center", vertical="center")

            if col_idx == 9:  # Trạng thái
                if pub_text == "Bỏ không đăng":
                    cell.font = Font(name="Segoe UI", size=10, bold=True, color="6B7280")
                elif pub_text == "Chuẩn bị cào":
                    cell.font = Font(name="Segoe UI", size=10, bold=True, color="2563EB")
                elif pub_text == "Đã đăng":
                    cell.font = Font(name="Segoe UI", size=10, bold=True, color="059669")
                else:
                    cell.font = Font(name="Segoe UI", size=10, bold=True, color="DC2626")

    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 10), 45)


def get_default_portable_json_path(excel_path: str = None) -> str:
    ex_path = excel_path or APP_CONFIG.get(
        "excel_export_path", r"E:\dulieu edit\audioYT\Danh_Sach_Kiem_Soat_Truyen_KichBanAudio.xlsx"
    )
    base_dir = os.path.dirname(ex_path) or "."
    return os.path.join(base_dir, "AudioYT_Data_Backup.json")


def export_portable_data(stories: list, json_path: str = None, cfg: dict = None) -> str:
    """Xuất toàn bộ database truyện & cấu hình kênh ra file JSON để nhập sang máy khác."""
    target_path = json_path or get_default_portable_json_path()
    os.makedirs(os.path.dirname(target_path) or ".", exist_ok=True)
    source_cfg = cfg if cfg is not None else APP_CONFIG

    # Loại bỏ các key cache tìm kiếm tạm (_search_raw, _search_stripped)
    clean_stories = []
    for s in stories:
        if not isinstance(s, dict):
            continue
        clean_stories.append({k: v for k, v in s.items() if not str(k).startswith("_search_")})

    payload = {
        "version": 1,
        "exported_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_stories": len(clean_stories),
        "channels_sync": source_cfg.get("channels_sync", []),
        "stories": clean_stories,
    }
    with open(target_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return target_path


def export_excel_and_csv(stories, excel_path=None, csv_path=None, json_path=None):
    cfg = APP_CONFIG
    ex_path = excel_path or cfg.get("excel_export_path", r"E:\dulieu edit\audioYT\Danh_Sach_Kiem_Soat_Truyen_KichBanAudio.xlsx")
    c_path = csv_path or cfg.get("csv_export_path", r"E:\dulieu edit\audioYT\Danh_Sach_Kiem_Soat_Truyen_KichBanAudio.csv")
    j_path = json_path or get_default_portable_json_path(ex_path)

    headers = [
        "STT", "Ngày Cào", "Tên Truyện", "Tên Truyện Dịch", "Số Chương", "Số Tập YT",
        "Audio Đã Xuất", "Tiến Độ", "Trạng Thái", "Kênh YouTube", "Tác Giả",
        "Tên Tiếng Trung", "Thể Loại", "Link Nguồn STV", "Link Gốc CN (TQ)",
        "Link Playlist YouTube", "Tên Thư Mục Máy"
    ]

    header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin", color="E5E7EB"),
        right=Side(style="thin", color="E5E7EB"),
        top=Side(style="thin", color="E5E7EB"),
        bottom=Side(style="thin", color="E5E7EB"),
    )

    try:
        os.makedirs(os.path.dirname(ex_path) or ".", exist_ok=True)
        wb = openpyxl.Workbook()

        sheets_spec = [
            ("Tong_Hop_Tat_Ca", stories),
            ("Chua_Lam", [s for s in stories if not s.get("is_published") and not s.get("is_dropped") and not s.get("is_planned")]),
            ("Da_Dang_YT", [s for s in stories if s.get("is_published")]),
            ("Chuan_Bi_Cao", [s for s in stories if s.get("is_planned")]),
            ("Bo_Khong_Dang", [s for s in stories if s.get("is_dropped")]),
            ("Co_Audio_Da_Xuat", [s for s in stories if int(s.get("audio_count") or 0) > 0]),
        ]

        ws_first = wb.active
        ws_first.title = sheets_spec[0][0]
        _write_story_sheet(ws_first, sheets_spec[0][1], headers, header_font, header_fill, thin_border)

        for title, subset in sheets_spec[1:]:
            ws = wb.create_sheet(title=title)
            _write_story_sheet(ws, subset, headers, header_font, header_fill, thin_border)

        wb.save(ex_path)
    except Exception as e:
        print(f"Lỗi xuất Excel: {e}")

    try:
        os.makedirs(os.path.dirname(c_path) or ".", exist_ok=True)
        with open(c_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "STT", "Ngay_Cao", "Ten_Truyen", "Ten_Truyen_Dich", "So_Chuong", "So_Tap_YT",
                "Audio_Da_Xuat", "Tien_Do", "Trang_Thai", "Kenh", "Tac_Gia",
                "Ten_Tieng_Trung", "The_Loai", "Link_Nguon", "Link_Goc_China", "Playlist_YT", "Thu_Muc"
            ])
            for idx, s in enumerate(stories, 1):
                pub_str = _get_pub_status_text(s)
                a_cnt = int(s.get("audio_count") or 0)
                a_sz = int(s.get("audio_size") or 0)
                audio_str = f"{a_cnt} file ({format_audio_size(a_sz)})" if a_cnt > 0 else "—"

                writer.writerow([
                    idx,
                    s.get("crawl_date", ""),
                    s.get("title", ""),
                    s.get("translated_title", ""),
                    s.get("chapters", 0),
                    s.get("yt_video_count", 0),
                    audio_str,
                    s.get("status", ""),
                    pub_str,
                    s.get("channel", ""),
                    s.get("author", ""),
                    s.get("cn_title", ""),
                    s.get("category", ""),
                    s.get("source_link", ""),
                    s.get("origin_link", ""),
                    s.get("playlist_link", ""),
                    s.get("folder", ""),
                ])
    except Exception as e:
        print(f"Lỗi xuất CSV: {e}")

    try:
        export_portable_data(stories, json_path=j_path, cfg=cfg)
    except Exception as e:
        print(f"Lỗi xuất file data JSON: {e}")

    return {"excel_path": ex_path, "csv_path": c_path, "json_path": j_path}


def _norm_import_url(u: str) -> str:
    return (u or "").strip().rstrip("/").lower()


def merge_imported_stories(existing_stories: list, imported_stories: list) -> tuple:
    """
    Hợp nhất dữ liệu truyện nhập từ máy khác vào danh sách hiện có.
    Trả về: (merged_stories, added_count, updated_count)
    """
    merged = list(existing_stories or [])
    by_folder = {}
    by_url = {}
    by_title = {}

    for idx, s in enumerate(merged):
        f = (s.get("folder") or "").strip()
        if f:
            by_folder[f] = idx
        for u in (s.get("source_link"), s.get("origin_link")):
            nu = _norm_import_url(u)
            if nu:
                by_url[nu] = idx
        t = (s.get("title") or "").strip().lower()
        if t:
            by_title[t] = idx

    added_count = 0
    updated_count = 0

    for imp in (imported_stories or []):
        if not isinstance(imp, dict):
            continue
        imp_clean = {k: v for k, v in imp.items() if not str(k).startswith("_search_")}
        match_idx = None

        f = (imp_clean.get("folder") or "").strip()
        if f and f in by_folder:
            match_idx = by_folder[f]
        if match_idx is None:
            for u in (imp_clean.get("source_link"), imp_clean.get("origin_link")):
                nu = _norm_import_url(u)
                if nu and nu in by_url:
                    match_idx = by_url[nu]
                    break
        if match_idx is None:
            t = (imp_clean.get("title") or "").strip().lower()
            if t and t in by_title:
                match_idx = by_title[t]

        if match_idx is not None:
            dst = merged[match_idx]
            changed = False
            for field in (
                "translated_title", "upload_title", "author", "cn_title",
                "category", "description", "source_link", "origin_link",
                "playlist_link", "playlist_title",
            ):
                if not dst.get(field) and imp_clean.get(field):
                    dst[field] = imp_clean[field]
                    changed = True
            if imp_clean.get("is_published") and not dst.get("is_published"):
                dst["is_published"] = True
                dst["is_dropped"] = False
                if imp_clean.get("channel") and imp_clean.get("channel") != "—":
                    dst["channel"] = imp_clean["channel"]
                if imp_clean.get("yt_video_count"):
                    dst["yt_video_count"] = imp_clean["yt_video_count"]
                changed = True
            elif imp_clean.get("is_dropped") and not dst.get("is_dropped") and not dst.get("is_published"):
                dst["is_dropped"] = True
                changed = True
            if changed:
                updated_count += 1
        else:
            new_idx = len(merged)
            merged.append(imp_clean)
            if f:
                by_folder[f] = new_idx
            for u in (imp_clean.get("source_link"), imp_clean.get("origin_link")):
                nu = _norm_import_url(u)
                if nu:
                    by_url[nu] = new_idx
            t = (imp_clean.get("title") or "").strip().lower()
            if t:
                by_title[t] = new_idx
            added_count += 1

    return merged, added_count, updated_count


def load_portable_data_file(file_path: str) -> tuple:
    """
    Đọc file dữ liệu (.json hoặc .xlsx) để nhập sang máy khác.
    Trả về: (stories_list, channels_sync_list)
    """
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".json":
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data, []
        if isinstance(data, dict):
            return data.get("stories", []), data.get("channels_sync", [])
        return [], []

    if ext in (".xlsx", ".xlsm"):
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        ws = wb["Tong_Hop_Tat_Ca"] if "Tong_Hop_Tat_Ca" in wb.sheetnames else wb.active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return [], []
        headers = [str(h or "").strip() for h in rows[0]]
        col_idx = {h: i for i, h in enumerate(headers)}

        def _val(r, name, default=""):
            i = col_idx.get(name)
            if i is None or i >= len(r) or r[i] is None:
                return default
            return r[i]

        imported = []
        for r in rows[1:]:
            title = str(_val(r, "Tên Truyện", "")).strip()
            if not title:
                continue
            status_txt = str(_val(r, "Trạng Thái", _val(r, "Đăng YouTube", ""))).strip().lower()
            imported.append({
                "crawl_date": str(_val(r, "Ngày Cào", "")).strip(),
                "title": title,
                "translated_title": str(_val(r, "Tên Truyện Dịch", "")).strip(),
                "chapters": int(_val(r, "Số Chương", 0) or 0),
                "yt_video_count": int(_val(r, "Số Tập YT", 0) or 0),
                "status": str(_val(r, "Tiến Độ", "Chưa rõ")).strip(),
                "is_published": "đã đăng" in status_txt,
                "is_dropped": "bỏ" in status_txt,
                "is_planned": "chuẩn bị cào" in status_txt,
                "channel": str(_val(r, "Kênh YouTube", "—")).strip() or "—",
                "author": str(_val(r, "Tác Giả", "")).strip(),
                "cn_title": str(_val(r, "Tên Tiếng Trung", "")).strip(),
                "category": str(_val(r, "Thể Loại", "")).strip(),
                "source_link": str(_val(r, "Link Nguồn STV", "")).strip(),
                "origin_link": str(_val(r, "Link Gốc CN (TQ)", "")).strip(),
                "playlist_link": str(_val(r, "Link Playlist YouTube", "")).strip(),
                "folder": str(_val(r, "Tên Thư Mục Máy", "")).strip(),
            })
        return imported, []

    raise ValueError(f"Định dạng file không hỗ trợ: {ext}")


# =====================================================================
# MODULE: tientrinh/quet_local.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Tiến trình quét thư mục cục bộ KichBanAudio siêu tốc
- Tối ưu I/O với os.scandir và Caching mtime thư mục (quét lại chỉ 0.05 giây)
- Ưu tiên bóc tách trạng thái từ chính Tên Thư Mục và Lấy Thẳng Link Truyện Gốc Trung Quốc
- Chạy ngầm trong QThread bảo vệ giao diện không bị giật lag
AudioYT Workspace
"""
import os
import re
import json
import datetime
from PyQt6.QtCore import QThread, pyqtSignal

try:
    pass
    pass
    pass
    pass
except ImportError:
    pass
    from xuly_du_lieu.yt_matcher import clean_display_title
    from xuly_du_lieu.stv_fetcher import build_original_novel_url, extract_origin_from_url, normalize_stv_url, load_stv_cache
    pass

RE_DIGITS = re.compile(r'\d+')
RE_PREFIX = re.compile(r'^[\[(]?(hoàn\s*thành|đang\s*ra|tạm\s*ngưng|chưa\s*rõ|full)[\])]?\s*[-|:]\s*(.+)$', re.IGNORECASE)

SCAN_CACHE_FILE = os.path.join(CAIDATAUDIO_DIR, "local_scan_cache.json")

def load_scan_cache():
    if os.path.exists(SCAN_CACHE_FILE):
        try:
            with open(SCAN_CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_scan_cache(cache):
    try:
        os.makedirs(os.path.dirname(SCAN_CACHE_FILE), exist_ok=True)
        with open(SCAN_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def parse_single_folder(folder_entry, stv_cache):
    """Phân tích chi tiết 1 thư mục truyện cục bộ"""
    full_path = folder_entry.path
    folder_name = folder_entry.name

    txt_files = []
    json_files = {}

    try:
        with os.scandir(full_path) as it:
            for entry in it:
                if entry.is_file():
                    fn_lower = entry.name.lower()
                    if fn_lower.endswith('.txt'):
                        txt_files.append(entry.name)
                    elif fn_lower in ('thong_tin_truyen.json', 'lich_su_cao.json', '.scrape_meta.json'):
                        json_files[fn_lower] = entry.path
    except Exception:
        return None

    if not txt_files and not json_files:
        # Vẫn nhận diện thư mục nếu có file audio đã xuất
        has_audio = False
        try:
            with os.scandir(full_path) as it:
                for entry in it:
                    if entry.is_file() and entry.name.lower().endswith((".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac")):
                        has_audio = True
                        break
        except Exception:
            pass
        if not has_audio:
            return None

    # 1. Đếm số chương nhanh
    max_c = 0
    for f in txt_files:
        nums = [int(n) for n in RE_DIGITS.findall(f)]
        if nums:
            max_c = max(max_c, max(nums))

    # 2. Đọc metadata JSON
    j_info = {}
    for jf_key in ('thong_tin_truyen.json', 'lich_su_cao.json', '.scrape_meta.json'):
        if jf_key in json_files:
            try:
                with open(json_files[jf_key], 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        j_info.update(data)
            except Exception:
                pass

    # 3. ƯU TIÊN 1: Bóc tách trạng thái từ TÊN THƯ MỤC
    fn_clean = folder_name.strip()
    status = ""
    clean_title = fn_clean

    match_prefix = RE_PREFIX.match(fn_clean)
    if match_prefix:
        raw_status = match_prefix.group(1).lower().strip()
        clean_title = match_prefix.group(2).strip()
        if raw_status in ('hoàn thành', 'full'):
            status = "Hoàn thành"
        elif raw_status == 'đang ra':
            status = "Đang ra"
        elif raw_status == 'tạm ngưng':
            status = "Tạm ngưng"
        elif raw_status == 'chưa rõ':
            status = "Chưa rõ"

    if not status:
        if j_info.get('trang_thai'):
            status = str(j_info['trang_thai']).title()
        elif j_info.get('status'):
            status = str(j_info['status']).title()
        else:
            fn_lower = fn_clean.lower()
            if "hoàn thành" in fn_lower or "full" in fn_lower:
                status = "Hoàn thành"
            elif "đang ra" in fn_lower:
                status = "Đang ra"
            elif "tạm ngưng" in fn_lower:
                status = "Tạm ngưng"
            else:
                status = "Chưa rõ"

    if j_info.get('ten_truyen'):
        clean_title = j_info['ten_truyen']
    elif j_info.get('novel_name'):
        clean_title = j_info['novel_name']
    else:
        clean_title = clean_display_title(clean_title)

    crawl_date = ""
    if j_info.get('ngay_quet'):
        crawl_date = str(j_info['ngay_quet'])[:10]
    elif j_info.get('crawl_date'):
        crawl_date = str(j_info['crawl_date'])[:10]
    elif j_info.get('created_at') or j_info.get('updated_at'):
        crawl_date = str(j_info.get('created_at') or j_info.get('updated_at'))[:10]
    else:
        try:
            mtime = folder_entry.stat().st_mtime
            crawl_date = datetime.datetime.fromtimestamp(mtime).strftime('%Y-%m-%d')
        except Exception:
            crawl_date = datetime.date.today().strftime('%Y-%m-%d')

    author = j_info.get('author') or j_info.get('tac_gia') or ""
    cn_title = j_info.get('cn_title') or j_info.get('original_name') or ""
    category = j_info.get('category') or j_info.get('the_loai') or ""
    description = j_info.get('description') or j_info.get('tom_tat') or j_info.get('intro') or ""

    # 4. LẤY THẲNG LINK TRUYỆN GỐC & LINK SANGTACVIET
    raw_source = (
        j_info.get('link_nguon') or
        j_info.get('novel_url') or
        j_info.get('source_url') or
        j_info.get('url') or
        j_info.get('link_truyen') or
        j_info.get('book_url') or ""
    )

    origin_link = j_info.get('origin_link') or j_info.get('link_goc') or ""
    host_name = j_info.get('nguon') or j_info.get('host') or ""
    book_id = j_info.get('bookid') or j_info.get('book_id') or j_info.get('id') or ""

    if host_name and book_id:
        if not raw_source:
            raw_source = f"https://sangtacviet.pro/truyen/{host_name}/1/{book_id}/"
        if not origin_link:
            origin_link = build_original_novel_url(host_name, book_id)

    source_link = normalize_stv_url(raw_source) if raw_source else ""

    if not origin_link and source_link:
        origin_link = extract_origin_from_url(source_link)

    if not origin_link and raw_source:
        origin_link = extract_origin_from_url(raw_source)

    if not source_link or not author or not cn_title or not origin_link or not category or not description:
        cached = stv_cache.get(clean_title) or stv_cache.get(source_link)
        if cached:
            if not source_link and cached.get('source_link'):
                source_link = normalize_stv_url(cached['source_link'])
            if not origin_link and cached.get('origin_link'):
                origin_link = cached['origin_link']
            if not author and cached.get('author'):
                author = cached['author']
            if not cn_title and cached.get('cn_title'):
                cn_title = cached['cn_title']
            if not category and cached.get('category'):
                category = cached['category']
            if not description and cached.get('description'):
                description = cached['description']

    audio_info = scan_story_audio_and_history(full_path)

    return {
        "folder": folder_name,
        "title": clean_title,
        "chapters": max(max_c, len(txt_files)),
        "txt_count": len(txt_files),
        "audio_count": audio_info["audio_count"],
        "audio_size": audio_info["audio_size"],
        "exported_parts_total": audio_info["exported_parts_total"],
        "exported_active_parts": len(audio_info["exported_parts"]),
        "status": status,
        "crawl_date": crawl_date,
        "author": author,
        "cn_title": cn_title,
        "category": category,
        "description": description,
        "source_link": source_link,
        "origin_link": origin_link,
        "is_published": False,
        "is_dropped": False,
        "channel": "—",
        "playlist_link": "",
        "playlist_title": "",
        "yt_video_count": 0
    }

def scan_local_audio_dir(base_dir, known_folders=None, progress_callback=None):
    """
    Quét siêu tốc kịch bản audio bằng os.scandir và bộ đệm mtime
    """
    stories = []
    if not os.path.exists(base_dir):
        return stories

    stv_cache = load_stv_cache()
    scan_cache = load_scan_cache()
    known_set = set(known_folders) if known_folders else set()
    exported_audio_dir = APP_CONFIG.get("exported_audio_dir", "")
    audio_index = build_audio_folder_index(exported_audio_dir)

    # Lấy danh sách sub-folder bằng os.scandir
    folder_entries = []
    try:
        with os.scandir(base_dir) as it:
            for entry in it:
                if entry.is_dir():
                    folder_entries.append(entry)
    except Exception:
        return stories

    total = len(folder_entries)
    cache_updated = False

    for idx, f_entry in enumerate(folder_entries, 1):
        f_name = f_entry.name
        try:
            curr_mtime = f_entry.stat().st_mtime
        except Exception:
            curr_mtime = 0

        # Kiểm tra Cache mtime
        cached_item = scan_cache.get(f_name)
        if cached_item and abs(cached_item.get('mtime', 0) - curr_mtime) < 0.001:
            story = dict(cached_item['data'])
        else:
            story = parse_single_folder(f_entry, stv_cache)
            if story:
                scan_cache[f_name] = {
                    "mtime": curr_mtime,
                    "data": dict(story)
                }
                cache_updated = True

        if story:
            # Luôn cập nhật thông tin audio mới nhất từ thư mục Audio Đã Xuất (Audioxuatkichban) hoặc thư mục truyện
            audio_dir_path = resolve_story_audio_dir(
                story, base_dir=base_dir, exported_audio_dir=exported_audio_dir, audio_index=audio_index
            )
            if audio_dir_path:
                audio_info = scan_story_audio_and_history(audio_dir_path)
                story["audio_folder_path"] = audio_dir_path
                story["audio_count"] = audio_info["audio_count"]
                story["audio_size"] = audio_info["audio_size"]
                story["exported_parts_total"] = audio_info["exported_parts_total"]
                story["exported_active_parts"] = len(audio_info["exported_parts"])
            else:
                story["audio_folder_path"] = ""
                story["audio_count"] = 0
                story["audio_size"] = 0
                story["exported_parts_total"] = 0
                story["exported_active_parts"] = 0
            story['is_new'] = bool(known_set and f_name not in known_set)
            stories.append(story)

        if progress_callback and (idx % 25 == 0 or idx == total):
            pct = int((idx / max(total, 1)) * 90)
            progress_callback(pct, f"Đang quét thư mục kịch bản: {idx}/{total}...")

    if cache_updated:
        save_scan_cache(scan_cache)

    return stories

class LocalScanThread(QThread):
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(list, str)
    error = pyqtSignal(str)

    def __init__(self, base_dir=None, known_folders=None, parent=None):
        super().__init__(parent)
        self.base_dir = base_dir or APP_CONFIG.get("base_audio_dir", "")
        self.known_folders = known_folders or []

    def run(self):
        try:
            self.progress.emit(5, "Bắt đầu quét thư mục kịch bản...")
            stories = scan_local_audio_dir(
                self.base_dir,
                known_folders=self.known_folders,
                progress_callback=lambda pct, msg: self.progress.emit(pct, msg)
            )
            new_count = sum(1 for s in stories if s.get('is_new'))
            msg = f"Đã quét thành công {len(stories)} bộ truyện!"
            if new_count > 0:
                msg += f" (Phát hiện {new_count} truyện MỚI ✨)"
            self.progress.emit(100, msg)
            self.finished.emit(stories, msg)
        except Exception as e:
            self.error.emit(str(e))


# =====================================================================
# MODULE: tientrinh/dong_bo_yt.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Tiến trình quét & đồng bộ playlist YouTube bằng yt_dlp và Fast Video Counter
- Quét nhanh danh sách phát
- Lấy chính xác 100% số tập thực tế của tất cả playlist
- Bóc tách Link Gốc Trung Quốc và Tác Giả từ mô tả video
AudioYT Workspace
"""
import os
import re
import json
import time
import datetime
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from PyQt6.QtCore import QThread, pyqtSignal
import yt_dlp

try:
    pass
    pass
    pass
    pass
    pass
    pass
except ImportError:
    pass
    from xuly_du_lieu.yt_matcher import is_valid_novel_playlist, compute_similarity, compute_similarity_fast, normalize_for_matching
    from xuly_du_lieu.bo_loc_truyen import merge_scanned_with_existing
    from xuly_du_lieu.xuat_excel import export_excel_and_csv
    from xuly_du_lieu.stv_fetcher import extract_origin_from_url, normalize_stv_url
    pass

_FAST_HTTP_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Accept-Language': 'vi,en-US;q=0.9,en;q=0.8'
}

def fetch_single_pl_count_fast(pl_id):
    """Lấy số lượng video của playlist nhanh qua HTTP nhẹ nhàng"""
    url = f"https://www.youtube.com/playlist?list={pl_id}"
    try:
        req = urllib.request.Request(url, headers=_FAST_HTTP_HEADERS)
        with urllib.request.urlopen(req, timeout=5) as resp:
            html = resp.read().decode('utf-8', errors='ignore')
        
        m = re.search(r'\"stats\":\s*\[\s*\{\"runs\":\s*\[\{\"text\":\s*\"(\d+)\"\}', html)
        if m:
            return pl_id, int(m.group(1))
        m2 = re.search(r'\"videoCount\":\"(\d+)\"', html)
        if m2:
            return pl_id, int(m2.group(1))
        m3 = re.search(r'\"text\":\s*\"(\d+)\s*(?:video|tập|video clip)\"', html, re.IGNORECASE)
        if m3:
            return pl_id, int(m3.group(1))
    except Exception:
        pass
    return pl_id, None

class SyncYouTubeThread(QThread):
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(list, str)
    error = pyqtSignal(str)

    def __init__(self, current_stories=None, parent=None):
        super().__init__(parent)
        self.current_stories = current_stories or []

    def run(self):
        try:
            cfg = APP_CONFIG
            channels = get_enabled_channels(cfg)
            exclude_keywords = cfg.get("exclude_keywords", [])

            if not channels:
                self.error.emit("Chưa có kênh YouTube nào đang bật quét. Vui lòng vào ⚙️ Cài Đặt để thêm hoặc bật quét kênh!")
                return

            self.progress.emit(5, f"Đang kết nối YouTube lấy danh sách playlist từ {len(channels)} kênh...")
            all_stubs = []
            failed_channels = []
            ydl_opts = {'extract_flat': True, 'quiet': True, 'no_warnings': True}

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                for idx_ch, ch in enumerate(channels):
                    ch_url = normalize_yt_channel_url(ch.get('url', ''))
                    ch_name = (ch.get('name') or '').strip() or extract_yt_channel_name(ch_url)
                    pct_ch = 8 + int((idx_ch / max(len(channels), 1)) * 22)
                    self.progress.emit(pct_ch, f"Đang quét danh sách phát của {ch_name}...")
                    try:
                        res = ydl.extract_info(ch_url, download=False)
                        entries = (res or {}).get('entries') or []
                        for e in entries:
                            if not isinstance(e, dict):
                                continue
                            e['channel_name'] = ch_name
                            all_stubs.append(e)
                    except Exception as ex:
                        failed_channels.append(ch_name)
                        print(f"Lỗi quét {ch_name} ({ch_url}): {ex}")

            valid_stubs = [s for s in all_stubs if is_valid_novel_playlist(s.get('title', ''), exclude_keywords)]
            active_ids = {s.get('id') for s in valid_stubs if s.get('id')}
            tot = len(valid_stubs)
            self.progress.emit(35, f"Tìm thấy {tot} playlist hợp lệ từ {len(channels)} kênh. Đang kiểm tra chi tiết...")

            cache = {}
            if os.path.exists(YT_DATA_FILE):
                try:
                    with open(YT_DATA_FILE, 'r', encoding='utf-8') as f:
                        cache = json.load(f)
                except Exception:
                    pass

            ydl_detail_opts = {'quiet': True, 'no_warnings': True, 'extract_flat': 'in_playlist', 'playlist_items': '1'}
            with yt_dlp.YoutubeDL(ydl_detail_opts) as ydl:
                for idx, s in enumerate(valid_stubs, 1):
                    pl_id = s.get('id')
                    pl_url = s.get('url') or f"https://www.youtube.com/playlist?list={pl_id}"

                    if pl_id not in cache or not cache[pl_id].get('description'):
                        try:
                            info = ydl.extract_info(pl_url, download=False)
                            if info:
                                desc = info.get('description', '')
                                entries = info.get('entries', [])
                                first_vid = entries[0].get('url') if entries else None
                                v_cnt = info.get('playlist_count') or len(entries) or 0
                                cache[pl_id] = {
                                    'id': pl_id,
                                    'url': pl_url,
                                    'title': s.get('title', ''),
                                    'description': desc,
                                    'first_video_url': first_vid,
                                    'channel': s.get('channel_name', ''),
                                    'video_count': v_cnt
                                }
                        except Exception:
                            pass
                    else:
                        cache[pl_id]['channel'] = s.get('channel_name', cache[pl_id].get('channel', ''))
                        if s.get('title'):
                            cache[pl_id]['title'] = s.get('title')

                    if idx % 20 == 0:
                        pct = 35 + int((idx / max(tot, 1)) * 30)
                        self.progress.emit(pct, f"Đang đồng bộ playlist: {idx}/{tot}...")

            # Quét số tập chính xác bằng Fast Counter cho các playlist còn thiếu video_count
            missing_counts = [
                pid for pid in active_ids
                if pid in cache and (not cache[pid].get('video_count') or cache[pid].get('video_count') == 0)
            ]
            if missing_counts:
                self.progress.emit(70, f"Đang lấy chính xác số tập cho {len(missing_counts)} playlist...")
                with ThreadPoolExecutor(max_workers=16) as pool:
                    futures = [pool.submit(fetch_single_pl_count_fast, pid) for pid in missing_counts]
                    for fut in as_completed(futures):
                        pid, cnt = fut.result()
                        if cnt:
                            cache[pid]['video_count'] = cnt

            with open(YT_DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(cache, f, ensure_ascii=False, indent=2)

            # Tải thêm cache chi tiết video
            video_cache = {}
            if os.path.exists(YT_VIDEO_DATA_FILE):
                try:
                    with open(YT_VIDEO_DATA_FILE, 'r', encoding='utf-8') as f:
                        video_cache = json.load(f)
                except Exception:
                    pass

            self.progress.emit(85, "Đang đối soát thông minh với kịch bản máy & bóc tách Link Gốc...")

            scanned_stories = scan_local_audio_dir(cfg.get("base_audio_dir", ""))
            stories, _, _ = merge_scanned_with_existing(scanned_stories, self.current_stories)

            # Match với danh sách playlist của các kênh ĐANG BẬT bằng thuật toán đối soát 1-1, ngưỡng chuẩn xác cao (>= 0.84)
            norm_stories = [(s, normalize_for_matching(s['title'])) for s in stories if not s.get('is_planned')]
            norm_cache = [
                (cache[pid], normalize_for_matching(cache[pid].get('title', '')))
                for pid in active_ids if pid in cache
            ]

            potential_matches = []
            for s_idx, (s, n_story) in enumerate(norm_stories):
                for pl_idx, (pl_data, n_pl) in enumerate(norm_cache):
                    score = compute_similarity_fast(n_story, n_pl)
                    if score >= 0.84:
                        potential_matches.append((score, s_idx, pl_idx))

            # Ưu tiên khớp các cặp có độ tương đồng cao nhất trước (1-1 matching)
            potential_matches.sort(key=lambda x: x[0], reverse=True)

            assigned_stories = set()
            assigned_playlists = set()

            for score, s_idx, pl_idx in potential_matches:
                if s_idx in assigned_stories or pl_idx in assigned_playlists:
                    continue
                assigned_stories.add(s_idx)
                assigned_playlists.add(pl_idx)

                s = norm_stories[s_idx][0]
                best_match = norm_cache[pl_idx][0]

                s['is_published'] = True
                s['is_dropped'] = False
                s['channel'] = best_match.get('channel', '—')
                s['playlist_link'] = best_match.get('url', '')
                s['playlist_title'] = best_match.get('title', '')
                s['yt_video_count'] = best_match.get('video_count', 0)

                # Bóc tách thông tin từ Playlist & Video Description chỉ khi tương đồng rất cao (>= 0.88)
                if score >= 0.88:
                    pl_desc = best_match.get('description', '')
                    if not s.get('cn_title'):
                        m_cn = re.search(r'Tên\s*gốc\s*:\s*([^\r\n]+)', pl_desc, re.IGNORECASE)
                        if m_cn:
                            s['cn_title'] = m_cn.group(1).strip()

                    if not s.get('author'):
                        m_au = re.search(r'Tác\s*giả\s*:\s*([^\r\n]+)', pl_desc, re.IGNORECASE)
                        if m_au:
                            s['author'] = m_au.group(1).strip()

                    furl = best_match.get('first_video_url')
                    v_info = video_cache.get(furl) if furl else None
                    if not v_info and best_match.get('id'):
                        for vk, vv in video_cache.items():
                            if best_match['id'] in vv.get('description', ''):
                                v_info = vv
                                break

                    if v_info:
                        v_desc = v_info.get('description', '')
                        v_source = v_info.get('parsed_source', '')
                        v_origin = v_info.get('parsed_origin', '')
                        v_author = v_info.get('parsed_author', '')

                        if not s.get('author'):
                            if v_author:
                                s['author'] = v_author
                            else:
                                m_vau = re.search(r'►\s*Tác\s*giả\s*:\s*\[\s*([^\]]+?)\s*\]', v_desc)
                                if m_vau:
                                    s['author'] = m_vau.group(1).strip()

                        if v_origin and not s.get('origin_link'):
                            s['origin_link'] = v_origin

                        if not v_source:
                            m_src = re.search(r'🎨\s*NGUỒN\s*:\s*(?:\r?\n)?(?:[•→\-–—\s]*\[?\s*)?(https?://[^\s\]\)\r\n]+)', v_desc, re.IGNORECASE)
                            if m_src:
                                v_source = m_src.group(1).strip().rstrip(']').rstrip(')')
                            else:
                                pat_src = re.search(r'NGUỒN\s*:[^\r\n]*?(?:(https?://[^\s\]\)\r\n]+)|\r?\n[^\r\n]*?(https?://[^\s\]\)\r\n]+))', v_desc, re.IGNORECASE)
                                if pat_src:
                                    raw_u = pat_src.group(1) or pat_src.group(2)
                                    if raw_u:
                                        v_source = re.sub(r'[\s\]\)\>\"\']+$', '', raw_u.strip())

                        if v_source:
                            orig = extract_origin_from_url(v_source)
                            if orig and not s.get('origin_link'):
                                s['origin_link'] = orig
                            if ('sangtacviet' in v_source.lower() or 'sitruyencv' in v_source.lower()) and not s.get('source_link'):
                                s['source_link'] = normalize_stv_url(v_source)

                if s.get('source_link'):
                    s['source_link'] = normalize_stv_url(s['source_link'])
                    if not s.get('origin_link'):
                        s['origin_link'] = extract_origin_from_url(s['source_link'])

            with open(DB_FILE, 'w', encoding='utf-8') as f:
                json.dump(stories, f, ensure_ascii=False, indent=2)

            cfg['last_sync_yt'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            save_config(cfg)

            self.progress.emit(100, "Đồng bộ YouTube hoàn tất!")
            summary_msg = (
                f"Đã đồng bộ thành công {len(active_ids)} danh sách phát từ {len(channels)} kênh "
                f"và đối soát {len(stories)} bộ truyện!"
            )
            if failed_channels:
                summary_msg += f"\n\n⚠️ Không thể quét các kênh sau (vui lòng kiểm tra link): {', '.join(failed_channels)}"
            self.finished.emit(stories, summary_msg)

        except Exception as e:
            self.error.emit(str(e))


# =====================================================================
# MODULE: tientrinh/dong_bo_stv.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Tiến trình cào thông tin hàng loạt từ SangTacViet
AudioYT Workspace
"""
import os
import json
import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from PyQt6.QtCore import QThread, pyqtSignal

try:
    pass
    pass
    pass
except ImportError:
    pass
    from xuly_du_lieu.stv_fetcher import get_novel_info_stv, load_stv_cache, save_stv_cache
    from xuly_du_lieu.xuat_excel import export_excel_and_csv

class SyncSTVThread(QThread):
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(list, int, str)
    error = pyqtSignal(str)

    def __init__(self, stories, parent=None):
        super().__init__(parent)
        self.stories = stories

    def run(self):
        try:
            cache = load_stv_cache()
            cfg = APP_CONFIG
            max_workers = cfg.get("stv_config", {}).get("max_workers", 8)
            updated_count = 0

            to_process = []
            for idx, story in enumerate(self.stories):
                desc = story.get('description', '')
                is_truncated = bool(desc and len(desc) < 150 and desc.endswith('...'))
                need_info = (
                    not story.get('author') or
                    not story.get('cn_title') or
                    not story.get('origin_link') or
                    not story.get('category') or
                    not desc or
                    is_truncated
                )
                if need_info:
                    to_process.append((idx, story))

            if not to_process:
                self.finished.emit(self.stories, 0, "Tất cả các bộ truyện đều đã có đầy đủ thông tin Tác giả, Tên tiếng Trung, Thể loại & Tóm tắt!")
                return

            completed = 0
            def worker(item):
                i, st = item
                u = st.get('source_link', '') or st.get('origin_link', '')
                t = st.get('title', '')
                info = get_novel_info_stv(url=u, title=t, cache=cache)
                return i, st, info

            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = [executor.submit(worker, it) for it in to_process]
                for fut in as_completed(futures):
                    completed += 1
                    idx, story, info = fut.result()
                    if info:
                        if info.get('author') and not story.get('author'):
                            story['author'] = info['author']
                        if info.get('cn_title') and not story.get('cn_title'):
                            story['cn_title'] = info['cn_title']
                        if info.get('source_link') and not story.get('source_link'):
                            story['source_link'] = info['source_link']
                        if info.get('origin_link') and not story.get('origin_link'):
                            story['origin_link'] = info['origin_link']
                        if info.get('status') and story.get('status') in ['Chưa rõ', '']:
                            story['status'] = info['status']
                        if info.get('category'):
                            story['category'] = info['category']
                        if info.get('description') and (not story.get('description') or story.get('description', '').endswith('...')):
                            story['description'] = info['description']
                        updated_count += 1

                    pct = int((completed / max(len(to_process), 1)) * 100)
                    t_name = story.get('title', '')[:20]
                    self.progress.emit(pct, f"STV ({completed}/{len(to_process)}): {t_name}...")

            save_stv_cache(cache)

            with open(DB_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.stories, f, ensure_ascii=False, indent=2)

            alt_db = r"AudioTY_All_In_One/caidataudio/truyen_database.json"
            if os.path.exists(os.path.dirname(alt_db)):
                try:
                    with open(alt_db, 'w', encoding='utf-8') as f:
                        json.dump(self.stories, f, ensure_ascii=False, indent=2)
                except Exception:
                    pass
            alt_cache = r"AudioTY_All_In_One/caidataudio/stv_cache.json"
            if os.path.exists(os.path.dirname(alt_cache)):
                try:
                    with open(alt_cache, 'w', encoding='utf-8') as f:
                        json.dump(cache, f, ensure_ascii=False, indent=2)
                except Exception:
                    pass

            cfg['last_sync_stv'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            save_config(cfg)

            try:
                export_excel_and_csv(self.stories)
            except Exception:
                pass

            self.finished.emit(self.stories, updated_count, f"Đã cập nhật thành công thông tin & tóm tắt SangTacViet cho {updated_count} bộ truyện!")
        except Exception as e:
            self.error.emit(str(e))

class SingleSTVFetchThread(QThread):
    finished = pyqtSignal(dict, dict)  # info, story
    failed = pyqtSignal(dict, str)     # story, error_msg

    def __init__(self, story, parent=None, override_url=None, override_title=None, force_refresh=True):
        super().__init__(parent)
        self.story = story
        self.override_url = override_url
        self.override_title = override_title
        self.force_refresh = force_refresh

    def run(self):
        try:
            cache = load_stv_cache()
            u = self.override_url if self.override_url else self.story.get('source_link')
            t = self.override_title if self.override_title else self.story.get('title')
            info = get_novel_info_stv(url=u, title=t, cache=cache, force_refresh=self.force_refresh)
            if info:
                save_stv_cache(cache)
                self.finished.emit(info, self.story)
            else:
                self.failed.emit(self.story, f"Không tìm thấy thông tin trên SangTacViet cho: {t or u}")
        except Exception as e:
            self.failed.emit(self.story, str(e))



# =====================================================================
# MODULE: giaodien/the_kpi.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Widget hiển thị thẻ KPI thống kê
AudioYT Workspace
"""
from PyQt6.QtWidgets import QFrame, QVBoxLayout, QLabel

def create_metric_card(title, val_str, color_hex):
    frame = QFrame()
    frame.setObjectName("HeaderCard")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(10, 8, 10, 8)
    layout.setSpacing(2)

    lbl_t = QLabel(title)
    lbl_t.setObjectName("CardTitle")
    layout.addWidget(lbl_t)

    lbl_v = QLabel(val_str)
    lbl_v.setObjectName("CardValue")
    lbl_v.setStyleSheet(f"color: {color_hex}; font-size: 22px; font-weight: bold;")
    layout.addWidget(lbl_v)
    frame.lbl_val = lbl_v
    return frame


# =====================================================================
# MODULE: giaodien/bang_truyen.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Bảng danh sách truyện tối ưu, gọn gàng (8 cột trọng tâm):
- Hiển thị thông tin quan trọng: Ngày cào, Tên truyện, Chương/Tập YT, Audio đã xuất, Tiến độ, Trạng thái, Kênh, Link
- Thông tin chi tiết (Tác giả, Tên tiếng Trung, Tóm tắt, tất cả Link) xem khi click đúp hoặc chuột phải
- Tối ưu hiệu năng cao: Interactive column sizing, item reuse, batch rendering
AudioYT Workspace
"""
import os
from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor

try:
    pass
    pass
except ImportError:
    pass
    pass

# Cache sẵn các đối tượng màu sắc và font chữ
COLOR_MUTED = QColor("#94a3b8")
COLOR_CYAN = QColor("#38bdf8")
COLOR_GREEN = QColor("#34d399")
COLOR_AMBER = QColor("#fbbf24")
COLOR_ORANGE = QColor("#fb923c")
COLOR_RED = QColor("#ef4444")
COLOR_ROSE = QColor("#f43f5e")
COLOR_PURPLE = QColor("#c084fc")
COLOR_BLUE = QColor("#60a5fa")
COLOR_DEFAULT = QColor("#e2e8f0")


def _sync_table_theme_colors():
    """Đồng bộ màu chữ bảng theo chế độ Sáng/Tối hiện tại."""
    global COLOR_MUTED, COLOR_CYAN, COLOR_GREEN, COLOR_AMBER, COLOR_ORANGE
    global COLOR_RED, COLOR_ROSE, COLOR_PURPLE, COLOR_BLUE, COLOR_DEFAULT
    is_light = False
    try:
        pass
        is_light = (get_current_theme() == "light")
    except Exception:
        pass
    if is_light:
        COLOR_MUTED = QColor("#475569")
        COLOR_CYAN = QColor("#0369a1")
        COLOR_GREEN = QColor("#047857")
        COLOR_AMBER = QColor("#b45309")
        COLOR_ORANGE = QColor("#c2410c")
        COLOR_RED = QColor("#dc2626")
        COLOR_ROSE = QColor("#be123c")
        COLOR_PURPLE = QColor("#7e22ce")
        COLOR_BLUE = QColor("#1d4ed8")
        COLOR_DEFAULT = QColor("#0f172a")
    else:
        COLOR_MUTED = QColor("#94a3b8")
        COLOR_CYAN = QColor("#38bdf8")
        COLOR_GREEN = QColor("#34d399")
        COLOR_AMBER = QColor("#fbbf24")
        COLOR_ORANGE = QColor("#fb923c")
        COLOR_RED = QColor("#ef4444")
        COLOR_ROSE = QColor("#f43f5e")
        COLOR_PURPLE = QColor("#c084fc")
        COLOR_BLUE = QColor("#60a5fa")
        COLOR_DEFAULT = QColor("#e2e8f0")

FONT_BOLD = QFont("Segoe UI", 9, QFont.Weight.Bold)
FONT_NORMAL = QFont("Segoe UI", 9, QFont.Weight.Normal)
FONT_ITALIC = QFont("Segoe UI", 9, QFont.Weight.Normal, italic=True)


class BangTruyenWidget(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_table()

    def init_table(self):
        self.setColumnCount(7)
        self.setHorizontalHeaderLabels([
            "Ngày Cào",
            "Tên Truyện",
            "Chương / Tập YT",
            "Audio Đã Xuất",
            "Tiến Độ",
            "Trạng Thái",
            "Kênh YT",
        ])
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        self.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.setWordWrap(False)

        h_header = self.horizontalHeader()
        for col in range(7):
            if col != 1:
                h_header.setSectionResizeMode(col, QHeaderView.ResizeMode.Interactive)
        h_header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        self.setColumnWidth(0, 92)   # Ngày Cào
        self.setColumnWidth(2, 115)  # Chương / Tập YT
        self.setColumnWidth(3, 130)  # Audio Đã Xuất
        self.setColumnWidth(4, 92)   # Tiến Độ
        self.setColumnWidth(5, 145)  # Trạng Thái
        self.setColumnWidth(6, 125)  # Kênh YT

        self.verticalHeader().setVisible(False)

    def _get_or_create_item(self, row_idx, col_idx, align=None):
        it = self.item(row_idx, col_idx)
        if it is None:
            it = QTableWidgetItem()
            if align is not None:
                it.setTextAlignment(align)
            self.setItem(row_idx, col_idx, it)
        elif align is not None:
            it.setTextAlignment(align)
        return it

    def _sync_theme_colors(self):
        """Đồng bộ bảng màu chữ theo theme Sáng/Tối để luôn dễ đọc trên nền bảng."""
        global COLOR_MUTED, COLOR_CYAN, COLOR_GREEN, COLOR_AMBER, COLOR_ORANGE, COLOR_RED, COLOR_ROSE, COLOR_PURPLE, COLOR_BLUE, COLOR_DEFAULT
        try:
            pass
            is_light = (get_current_theme() == "light")
        except Exception:
            is_light = False

        if is_light:
            COLOR_MUTED = QColor("#475569")
            COLOR_CYAN = QColor("#0369a1")
            COLOR_GREEN = QColor("#047857")
            COLOR_AMBER = QColor("#b45309")
            COLOR_ORANGE = QColor("#c2410c")
            COLOR_RED = QColor("#dc2626")
            COLOR_ROSE = QColor("#be123c")
            COLOR_PURPLE = QColor("#7e22ce")
            COLOR_BLUE = QColor("#1d4ed8")
            COLOR_DEFAULT = QColor("#0f172a")
        else:
            COLOR_MUTED = QColor("#94a3b8")
            COLOR_CYAN = QColor("#38bdf8")
            COLOR_GREEN = QColor("#34d399")
            COLOR_AMBER = QColor("#fbbf24")
            COLOR_ORANGE = QColor("#fb923c")
            COLOR_RED = QColor("#ef4444")
            COLOR_ROSE = QColor("#f43f5e")
            COLOR_PURPLE = QColor("#c084fc")
            COLOR_BLUE = QColor("#60a5fa")
            COLOR_DEFAULT = QColor("#e2e8f0")

    def render_stories(self, stories):
        """Render danh sách truyện tối ưu hiệu năng."""
        self._sync_theme_colors()
        self.setUpdatesEnabled(False)
        self.blockSignals(True)
        try:
            curr_row_count = self.rowCount()
            new_row_count = len(stories)
            if curr_row_count != new_row_count:
                self.setRowCount(new_row_count)

            align_center = Qt.AlignmentFlag.AlignCenter
            channel_colors = {
                ch.get('name', ''): QColor(ch.get('color'))
                for ch in APP_CONFIG.get('channels_sync', [])
                if ch.get('name') and ch.get('color')
            }

            for row_idx, s in enumerate(stories):
                # 0. Ngày cào
                it_date = self._get_or_create_item(row_idx, 0, align_center)
                it_date.setText(s.get('crawl_date', ''))
                it_date.setForeground(COLOR_DEFAULT)
                it_date.setFont(FONT_NORMAL)

                # 1. Tên truyện
                raw_title = s.get('title', '')
                trans_title = (s.get('translated_title') or '').strip()
                is_drop = s.get('is_dropped', False)
                is_new = s.get('is_new', False)
                is_planned = s.get('is_planned', False)

                title_text = trans_title or raw_title

                if is_drop:
                    title_text = f"🚫 [BỎ] {title_text}"
                elif is_planned:
                    title_text = f"📝 [CHUẨN BỊ CÀO] {title_text}"
                elif is_new:
                    title_text = f"✨ [MỚI] {title_text}"

                it_title = self._get_or_create_item(row_idx, 1)
                it_title.setText(title_text)
                tip_parts = []
                if trans_title:
                    tip_parts.append(f"📖 Tên Dịch: {trans_title}")
                tip_parts.append(f"🀄 Tên Hán Việt: {raw_title}")
                if s.get('author'):
                    tip_parts.append(f"✍️ Tác giả: {s.get('author')}")
                if s.get('cn_title'):
                    tip_parts.append(f"🇨🇳 Tên gốc: {s.get('cn_title')}")
                tip_parts.append("💡 Click đúp để xem & sửa toàn bộ thông tin chi tiết")
                it_title.setToolTip("\n".join(tip_parts))

                if is_drop:
                    it_title.setForeground(COLOR_MUTED)
                    it_title.setFont(FONT_ITALIC)
                elif is_planned:
                    it_title.setForeground(COLOR_BLUE)
                    it_title.setFont(FONT_BOLD)
                elif is_new:
                    it_title.setForeground(COLOR_CYAN)
                    it_title.setFont(FONT_BOLD)
                else:
                    it_title.setForeground(COLOR_DEFAULT)
                    it_title.setFont(FONT_BOLD)

                # 2. Chương / Tập YT
                ch_count = int(s.get('chapters') or 0)
                yt_cnt = int(s.get('yt_video_count') or 0)
                it_ch = self._get_or_create_item(row_idx, 2, align_center)
                if ch_count > 0 and yt_cnt > 0:
                    it_ch.setText(f"{ch_count} ch • {yt_cnt} tập")
                    it_ch.setForeground(COLOR_GREEN if yt_cnt >= ch_count else COLOR_AMBER)
                elif ch_count > 0:
                    it_ch.setText(f"{ch_count} ch")
                    it_ch.setForeground(COLOR_DEFAULT)
                elif yt_cnt > 0:
                    it_ch.setText(f"{yt_cnt} tập YT")
                    it_ch.setForeground(COLOR_CYAN)
                else:
                    it_ch.setText("—")
                    it_ch.setForeground(COLOR_MUTED)
                it_ch.setFont(FONT_NORMAL)

                # 3. Audio Đã Xuất (kèm tooltip đối chiếu YT / luu_tru)
                a_cnt = int(s.get('audio_count') or 0)
                a_sz = int(s.get('audio_size') or 0)
                exp_active = int(s.get('exported_active_parts') or 0)
                exp_total = int(s.get('exported_parts_total') or 0)
                is_pub = bool(s.get('is_published', False))

                it_audio = self._get_or_create_item(row_idx, 3, align_center)
                if a_cnt > 0:
                    it_audio.setText(f"{a_cnt} file ({format_audio_size(a_sz)})")
                    if is_pub or is_drop:
                        it_audio.setForeground(COLOR_ORANGE)
                        it_audio.setToolTip(f"🧹 Có thể dọn bộ nhớ ({format_audio_size(a_sz)}) • Đã đăng/bỏ đăng YT")
                    elif exp_active > 0:
                        it_audio.setForeground(COLOR_AMBER)
                        it_audio.setToolTip(f"🎬 Đã xuất {exp_active}/{max(exp_total, exp_active)} phần video (Chưa đăng YT)")
                    else:
                        it_audio.setForeground(COLOR_CYAN)
                        it_audio.setToolTip(f"🎵 Có {a_cnt} file audio chưa xuất video")
                    it_audio.setFont(FONT_BOLD)
                else:
                    it_audio.setText("—")
                    it_audio.setForeground(COLOR_MUTED)
                    it_audio.setFont(FONT_NORMAL)
                    it_audio.setToolTip("")

                # 4. Tiến độ
                status = s.get('status', 'Chưa rõ')
                it_st = self._get_or_create_item(row_idx, 4, align_center)
                it_st.setText(status)
                it_st.setFont(FONT_NORMAL)
                st_lower = status.lower()
                if "hoàn thành" in st_lower:
                    it_st.setForeground(COLOR_GREEN)
                elif "đang ra" in st_lower:
                    it_st.setForeground(COLOR_AMBER)
                elif "tạm ngưng" in st_lower:
                    it_st.setForeground(COLOR_ORANGE)
                else:
                    it_st.setForeground(COLOR_DEFAULT)

                # 5. Trạng thái
                if is_drop:
                    yt_txt = "🚫 BỎ ĐĂNG"
                    yt_color = COLOR_MUTED
                elif is_planned:
                    yt_txt = "📝 CHUẨN BỊ CÀO"
                    yt_color = COLOR_BLUE
                elif is_pub:
                    if a_cnt > 0:
                        yt_txt = "✅ ĐÃ ĐĂNG • DỌN"
                        yt_color = COLOR_ORANGE
                    else:
                        yt_txt = "✅ ĐÃ ĐĂNG"
                        yt_color = COLOR_GREEN
                else:
                    yt_txt = "⏳ CHƯA LÀM"
                    yt_color = COLOR_RED

                it_yt = self._get_or_create_item(row_idx, 5, align_center)
                it_yt.setText(yt_txt)
                it_yt.setForeground(yt_color)
                it_yt.setFont(FONT_BOLD)

                # 6. Kênh YT
                ch = s.get('channel', '—')
                it_ch_name = self._get_or_create_item(row_idx, 6, align_center)
                it_ch_name.setText(ch)
                it_ch_name.setFont(FONT_NORMAL)
                if ch in channel_colors:
                    it_ch_name.setForeground(channel_colors[ch])
                elif ch == "@ShuShuneAudio":
                    it_ch_name.setForeground(COLOR_ROSE)
                elif ch == "@Shu.otaku.t":
                    it_ch_name.setForeground(COLOR_PURPLE)
                else:
                    it_ch_name.setForeground(COLOR_DEFAULT)

        finally:
            self.blockSignals(False)
            self.setUpdatesEnabled(True)


# =====================================================================
# MODULE: giaodien/hopthoai_caidat.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Hộp thoại cài đặt cấu hình & đường dẫn
AudioYT Workspace
"""
import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFormLayout, QFileDialog, QGroupBox,
    QAbstractItemView, QTabWidget, QWidget, QTextEdit,
    QCheckBox, QTableWidget, QHeaderView, QMessageBox
)
from PyQt6.QtCore import Qt

try:
    pass
    pass
except ImportError:
    pass
    from xuly_du_lieu.mota_generator import (
        DEFAULT_PROMPT_TRANSLATE_TITLE_TEMPLATE,
        DEFAULT_PROMPT_COVER_IMAGE_TEMPLATE,
        DEFAULT_VIDEO_DESC_TEMPLATE,
        DEFAULT_PLAYLIST_DESC_TEMPLATE,
    )

class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚙️ Cài Đặt Hệ Thống Quản Lý Truyện")
        self.setMinimumSize(760, 520)
        self.resize(800, 560)
        try:
            pass
            apply_dialog_theme(self)
        except Exception:
            pass

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        tabs = QTabWidget()
        layout.addWidget(tabs, stretch=1)

        # ---- TAB 1: CÀI ĐẶT CHUNG ----
        tab_general = QWidget()
        gen_layout = QVBoxLayout(tab_general)
        gen_layout.setContentsMargins(10, 12, 10, 10)
        gen_layout.setSpacing(12)

        form = QFormLayout()
        form.setSpacing(12)

        cfg = APP_CONFIG

        # Base audio dir (Thư mục kịch bản)
        box_dir = QHBoxLayout()
        self.txt_dir = QLineEdit(cfg.get("base_audio_dir", ""))
        box_dir.addWidget(self.txt_dir)
        btn_browse_dir = QPushButton("📂 Chọn")
        btn_browse_dir.clicked.connect(self.browse_dir)
        box_dir.addWidget(btn_browse_dir)
        form.addRow("Thư Mục Kịch Bản:", box_dir)

        # Exported audio dir (Thư mục Audio đã xuất)
        box_aud = QHBoxLayout()
        self.txt_exported_audio_dir = QLineEdit(cfg.get("exported_audio_dir", DEFAULT_CONFIG.get("exported_audio_dir", "")))
        box_aud.addWidget(self.txt_exported_audio_dir)
        btn_browse_aud = QPushButton("📂 Chọn")
        btn_browse_aud.clicked.connect(self.browse_exported_audio_dir)
        box_aud.addWidget(btn_browse_aud)
        form.addRow("Thư Mục Audio Đã Xuất:", box_aud)

        # Excel export path
        box_ex = QHBoxLayout()
        self.txt_excel = QLineEdit(cfg.get("excel_export_path", ""))
        box_ex.addWidget(self.txt_excel)
        btn_browse_ex = QPushButton("💾 Chọn")
        btn_browse_ex.clicked.connect(self.browse_excel)
        box_ex.addWidget(btn_browse_ex)
        form.addRow("Đường Dẫn Excel:", box_ex)

        # STV Server IP
        stv_cfg = cfg.get("stv_config", {})
        self.txt_stv_ip = QLineEdit(stv_cfg.get("server_ip", "103.82.20.93"))
        form.addRow("IP Máy Chủ STV:", self.txt_stv_ip)

        gen_layout.addLayout(form)

        # Quản lý danh sách kênh YouTube (nhập link + bật/tắt quét từng kênh)
        self._grp_channels = QGroupBox("📺 Kênh YouTube Quét & Đồng Bộ")
        ch_layout = QVBoxLayout(self._grp_channels)
        ch_layout.setSpacing(8)

        add_ch_row = QHBoxLayout()
        add_ch_row.setSpacing(6)
        self.txt_new_ch_url = QLineEdit()
        self.txt_new_ch_url.setPlaceholderText("Nhập link kênh YouTube (vd: https://www.youtube.com/@TenKenh hoặc @TenKenh)...")
        self.txt_new_ch_url.returnPressed.connect(self.add_channel_from_inputs)
        add_ch_row.addWidget(self.txt_new_ch_url, stretch=3)

        self.txt_new_ch_name = QLineEdit()
        self.txt_new_ch_name.setPlaceholderText("Tên kênh (tự lấy nếu trống)")
        self.txt_new_ch_name.setMaximumWidth(170)
        self.txt_new_ch_name.returnPressed.connect(self.add_channel_from_inputs)
        add_ch_row.addWidget(self.txt_new_ch_name, stretch=1)

        btn_add_ch = QPushButton("➕ Thêm Kênh")
        btn_add_ch.clicked.connect(self.add_channel_from_inputs)
        add_ch_row.addWidget(btn_add_ch)
        ch_layout.addLayout(add_ch_row)

        self.tbl_channels = QTableWidget(0, 4)
        self.tbl_channels.setHorizontalHeaderLabels(["Quét", "Tên Kênh", "Link Kênh YouTube", "Xóa"])
        self.tbl_channels.verticalHeader().setVisible(False)
        self.tbl_channels.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.tbl_channels.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.tbl_channels.setMinimumHeight(150)
        self.tbl_channels.setMaximumHeight(240)
        ch_header = self.tbl_channels.horizontalHeader()
        ch_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        ch_header.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        ch_header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        ch_header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.tbl_channels.setColumnWidth(0, 52)
        self.tbl_channels.setColumnWidth(1, 155)
        self.tbl_channels.setColumnWidth(3, 52)
        ch_layout.addWidget(self.tbl_channels)

        ch_footer = QHBoxLayout()
        lbl_ch_hint = QLabel("💡 Tick 'Quét' để bật đồng bộ kênh; bỏ tick để tạm tắt mà không cần xóa link.")
        lbl_ch_hint.setStyleSheet("color: #94a3b8; font-size: 11px;")
        lbl_ch_hint.setWordWrap(True)
        ch_footer.addWidget(lbl_ch_hint, stretch=1)

        btn_reset_ch = QPushButton("🔄 Kênh Mặc Định")
        btn_reset_ch.setToolTip("Khôi phục lại danh sách kênh YouTube mặc định ban đầu")
        btn_reset_ch.clicked.connect(self.restore_default_channels)
        ch_footer.addWidget(btn_reset_ch)
        ch_layout.addLayout(ch_footer)

        for ch in normalize_channels_list(cfg.get("channels_sync", [])):
            self._append_channel_row(
                name=ch.get("name", ""),
                url=ch.get("url", ""),
                enabled=ch.get("enabled", True),
                color=ch.get("color", ""),
            )
        self._update_channels_group_title()

        gen_layout.addWidget(self._grp_channels, stretch=1)
        tabs.addTab(tab_general, "⚙️ Đường Dẫn & Hệ Thống")

        # ---- TAB 2: MẪU PROMPT AI ----
        tab_prompts = QWidget()
        prompt_layout = QVBoxLayout(tab_prompts)
        prompt_layout.setContentsMargins(10, 12, 10, 10)
        prompt_layout.setSpacing(8)

        lbl_vars = QLabel(
            "Biến tự động điền: {description}, {cn_title}, {title}, {translated_info}, "
            "{author}, {category}, {cover_title} | Video: {playlist_info}, {origin_link}"
        )
        lbl_vars.setStyleSheet("color: #38bdf8; font-size: 11px;")
        lbl_vars.setWordWrap(True)
        prompt_layout.addWidget(lbl_vars)

        # --- Tab con bên trong Tab Prompt AI ---
        inner_tabs = QTabWidget()
        prompt_layout.addWidget(inner_tabs, stretch=1)

        ai_cfg = cfg.get("ai_prompts") or {}

        # ---- Sub-tab: Prompt AI ----
        sub_prompt = QWidget()
        sp_layout = QVBoxLayout(sub_prompt)
        sp_layout.setContentsMargins(6, 8, 6, 6)
        sp_layout.setSpacing(6)

        lbl_pt1 = QLabel("🤖 Mẫu Prompt AI Dịch Tên Truyện:")
        lbl_pt1.setStyleSheet("font-weight: bold;")
        sp_layout.addWidget(lbl_pt1)

        self.txt_prompt_title = QTextEdit()
        self.txt_prompt_title.setPlainText(
            ai_cfg.get("translate_title_template") or DEFAULT_PROMPT_TRANSLATE_TITLE_TEMPLATE
        )
        self.txt_prompt_title.setMinimumHeight(130)
        sp_layout.addWidget(self.txt_prompt_title, stretch=1)

        lbl_pt2 = QLabel("🎨 Mẫu Prompt AI Tạo Ảnh Bìa (16:9):")
        lbl_pt2.setStyleSheet("font-weight: bold;")
        sp_layout.addWidget(lbl_pt2)

        self.txt_prompt_cover = QTextEdit()
        self.txt_prompt_cover.setPlainText(
            ai_cfg.get("cover_image_template") or DEFAULT_PROMPT_COVER_IMAGE_TEMPLATE
        )
        self.txt_prompt_cover.setMinimumHeight(160)
        sp_layout.addWidget(self.txt_prompt_cover, stretch=2)

        inner_tabs.addTab(sub_prompt, "🤖 Prompt AI")

        # ---- Sub-tab: Mô tả Video & Playlist ----
        sub_desc = QWidget()
        sd_layout = QVBoxLayout(sub_desc)
        sd_layout.setContentsMargins(6, 8, 6, 6)
        sd_layout.setSpacing(6)

        lbl_vd = QLabel("📹 Mẫu Mô Tả Video YouTube:")
        lbl_vd.setStyleSheet("font-weight: bold;")
        sd_layout.addWidget(lbl_vd)

        lbl_vd_hint = QLabel("Biến: {title}, {author}, {category}, {playlist_info}, {origin_link}")
        lbl_vd_hint.setStyleSheet("color: #94a3b8; font-size: 11px;")
        sd_layout.addWidget(lbl_vd_hint)

        self.txt_video_desc = QTextEdit()
        self.txt_video_desc.setPlainText(
            ai_cfg.get("video_desc_template") or DEFAULT_VIDEO_DESC_TEMPLATE
        )
        self.txt_video_desc.setMinimumHeight(150)
        sd_layout.addWidget(self.txt_video_desc, stretch=1)

        lbl_pld = QLabel("📋 Mẫu Mô Tả Danh Sách Phát (Playlist):")
        lbl_pld.setStyleSheet("font-weight: bold;")
        sd_layout.addWidget(lbl_pld)

        lbl_pld_hint = QLabel("Biến: {description}, {cn_title}, {title}, {translated_info}, {author}, {category}")
        lbl_pld_hint.setStyleSheet("color: #94a3b8; font-size: 11px;")
        sd_layout.addWidget(lbl_pld_hint)

        self.txt_playlist_desc = QTextEdit()
        self.txt_playlist_desc.setPlainText(
            ai_cfg.get("playlist_desc_template") or DEFAULT_PLAYLIST_DESC_TEMPLATE
        )
        self.txt_playlist_desc.setMinimumHeight(120)
        sd_layout.addWidget(self.txt_playlist_desc, stretch=1)

        inner_tabs.addTab(sub_desc, "📺 Mô Tả Video & Playlist")

        row_reset = QHBoxLayout()
        btn_reset_tpl = QPushButton("🔄 Khôi Phục Mẫu Mặc Định")
        btn_reset_tpl.clicked.connect(self.reset_prompt_templates)
        row_reset.addWidget(btn_reset_tpl)
        row_reset.addStretch()
        prompt_layout.addLayout(row_reset)

        tabs.addTab(tab_prompts, "🤖 Mẫu Prompt AI")

        btn_box = QHBoxLayout()
        btn_box.addStretch()

        btn_cancel = QPushButton("Hủy")
        btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancel)

        btn_save = QPushButton("💾 Lưu Cài Đặt")
        btn_save.setObjectName("BtnSave")
        btn_save.clicked.connect(self.save_settings)
        btn_box.addWidget(btn_save)

        layout.addLayout(btn_box)

    def _append_channel_row(self, name: str, url: str, enabled: bool = True, color: str = ""):
        row = self.tbl_channels.rowCount()
        self.tbl_channels.insertRow(row)
        self.tbl_channels.setRowHeight(row, 34)

        chk_wrap = QWidget()
        chk_lay = QHBoxLayout(chk_wrap)
        chk_lay.setContentsMargins(0, 0, 0, 0)
        chk_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        chk = QCheckBox()
        chk.setChecked(bool(enabled))
        chk.setToolTip("Bật / tắt quét kênh YouTube này khi Đồng Bộ")
        chk.toggled.connect(self._update_channels_group_title)
        chk_lay.addWidget(chk)
        self.tbl_channels.setCellWidget(row, 0, chk_wrap)

        txt_name = QLineEdit(name)
        txt_name.setPlaceholderText("Tự lấy từ link...")
        self.tbl_channels.setCellWidget(row, 1, txt_name)

        txt_url = QLineEdit(url)
        txt_url.setPlaceholderText("https://www.youtube.com/@TenKenh/playlists")
        txt_url.setProperty("channel_color", color or CHANNEL_COLOR_PALETTE[row % len(CHANNEL_COLOR_PALETTE)])
        self.tbl_channels.setCellWidget(row, 2, txt_url)

        btn_del = QPushButton("🗑️")
        btn_del.setToolTip("Xóa kênh này khỏi danh sách")
        btn_del.setFixedWidth(38)
        btn_del.clicked.connect(self._remove_channel_row_by_button)
        del_wrap = QWidget()
        del_lay = QHBoxLayout(del_wrap)
        del_lay.setContentsMargins(0, 0, 0, 0)
        del_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        del_lay.addWidget(btn_del)
        self.tbl_channels.setCellWidget(row, 3, del_wrap)

    def _remove_channel_row_by_button(self):
        btn = self.sender()
        if not btn:
            return
        target_wrap = btn.parentWidget()
        for r in range(self.tbl_channels.rowCount()):
            if self.tbl_channels.cellWidget(r, 3) is target_wrap:
                self.tbl_channels.removeRow(r)
                break
        self._update_channels_group_title()

    def _update_channels_group_title(self):
        total = self.tbl_channels.rowCount()
        enabled_cnt = 0
        for r in range(total):
            wrap = self.tbl_channels.cellWidget(r, 0)
            chk = wrap.findChild(QCheckBox) if wrap else None
            if chk and chk.isChecked():
                enabled_cnt += 1
        self._grp_channels.setTitle(f"📺 Kênh YouTube Quét & Đồng Bộ ({enabled_cnt}/{total} kênh đang bật quét)")

    def add_channel_from_inputs(self):
        raw_url = self.txt_new_ch_url.text().strip()
        if not raw_url:
            QMessageBox.warning(self, "Thiếu Link Kênh", "Vui lòng nhập link kênh YouTube hoặc @handle trước khi thêm!")
            self.txt_new_ch_url.setFocus()
            return
        norm_url = normalize_yt_channel_url(raw_url)
        name = self.txt_new_ch_name.text().strip() or extract_yt_channel_name(norm_url)

        for r in range(self.tbl_channels.rowCount()):
            existing_url_w = self.tbl_channels.cellWidget(r, 2)
            if existing_url_w and normalize_yt_channel_url(existing_url_w.text()) == norm_url:
                QMessageBox.information(self, "Kênh Đã Tồn Tại", f"Kênh '{name}' với link này đã có trong danh sách.")
                return

        color = CHANNEL_COLOR_PALETTE[self.tbl_channels.rowCount() % len(CHANNEL_COLOR_PALETTE)]
        self._append_channel_row(name=name, url=norm_url, enabled=True, color=color)
        self._update_channels_group_title()
        self.txt_new_ch_url.clear()
        self.txt_new_ch_name.clear()

    def restore_default_channels(self):
        self.tbl_channels.setRowCount(0)
        for ch in normalize_channels_list(DEFAULT_CONFIG.get("channels_sync", [])):
            self._append_channel_row(
                name=ch.get("name", ""),
                url=ch.get("url", ""),
                enabled=ch.get("enabled", True),
                color=ch.get("color", ""),
            )
        self._update_channels_group_title()

    def browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục KichBanAudio", self.txt_dir.text())
        if d: self.txt_dir.setText(os.path.normpath(d))

    def browse_exported_audio_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Audio Đã Xuất", self.txt_exported_audio_dir.text())
        if d: self.txt_exported_audio_dir.setText(os.path.normpath(d))

    def browse_excel(self):
        f, _ = QFileDialog.getSaveFileName(self, "Chọn Nơi Lưu Báo Cáo Excel", self.txt_excel.text(), "Excel Files (*.xlsx)")
        if f: self.txt_excel.setText(os.path.normpath(f))

    def reset_prompt_templates(self):
        self.txt_prompt_title.setPlainText(DEFAULT_PROMPT_TRANSLATE_TITLE_TEMPLATE)
        self.txt_prompt_cover.setPlainText(DEFAULT_PROMPT_COVER_IMAGE_TEMPLATE)
        self.txt_video_desc.setPlainText(DEFAULT_VIDEO_DESC_TEMPLATE)
        self.txt_playlist_desc.setPlainText(DEFAULT_PLAYLIST_DESC_TEMPLATE)

    def save_settings(self):
        if self.txt_new_ch_url.text().strip():
            self.add_channel_from_inputs()

        channels_sync = []
        for r in range(self.tbl_channels.rowCount()):
            wrap = self.tbl_channels.cellWidget(r, 0)
            chk = wrap.findChild(QCheckBox) if wrap else None
            txt_name = self.tbl_channels.cellWidget(r, 1)
            txt_url = self.tbl_channels.cellWidget(r, 2)

            raw_url = txt_url.text().strip() if txt_url else ""
            raw_name = txt_name.text().strip() if txt_name else ""
            if not raw_url and not raw_name:
                continue
            if not raw_url:
                QMessageBox.warning(self, "Thiếu Link Kênh", f"Kênh '{raw_name}' chưa có link YouTube. Vui lòng nhập link hoặc xóa dòng đó.")
                if txt_url:
                    txt_url.setFocus()
                return

            norm_url = normalize_yt_channel_url(raw_url)
            name = raw_name or extract_yt_channel_name(norm_url)
            color = (txt_url.property("channel_color") if txt_url else "") or CHANNEL_COLOR_PALETTE[len(channels_sync) % len(CHANNEL_COLOR_PALETTE)]
            channels_sync.append({
                "name": name,
                "url": norm_url,
                "color": color,
                "enabled": bool(chk.isChecked()) if chk else True,
            })

        APP_CONFIG["base_audio_dir"] = self.txt_dir.text().strip()
        APP_CONFIG["exported_audio_dir"] = self.txt_exported_audio_dir.text().strip()
        APP_CONFIG["excel_export_path"] = self.txt_excel.text().strip()
        if "stv_config" not in APP_CONFIG: APP_CONFIG["stv_config"] = {}
        APP_CONFIG["stv_config"]["server_ip"] = self.txt_stv_ip.text().strip()
        APP_CONFIG["channels_sync"] = channels_sync
        APP_CONFIG["ai_prompts"] = {
            "translate_title_template": self.txt_prompt_title.toPlainText().strip(),
            "cover_image_template": self.txt_prompt_cover.toPlainText().strip(),
            "video_desc_template": self.txt_video_desc.toPlainText().strip(),
            "playlist_desc_template": self.txt_playlist_desc.toPlainText().strip(),
        }
        save_config(APP_CONFIG)
        self.accept()


# =====================================================================
# MODULE: giaodien/hopthoai_them_truyen.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Hộp thoại thêm truyện Chuẩn Bị Cào từ link (SangTacViet, Fanqie, Qidian, Faloo, SFACG...)
Hỗ trợ:
- Nhập nhiều link cách nhau bởi dấu phẩy / xuống dòng, nhập từ file .txt
- Dán (nút Dán / Ctrl+V) tự động nhận diện link & đường dẫn file .txt
- Quét trùng link thông minh & thông báo rõ nếu truyện đã đăng YouTube hoặc đã cào trên máy
AudioYT Workspace
"""
import os
import re
import datetime
import urllib.parse
from PyQt6.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QLineEdit,
    QPushButton, QProgressBar, QFileDialog, QApplication, QMessageBox, QCheckBox
)
from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtGui import QFont

try:
    pass
except ImportError:
    from xuly_du_lieu.stv_fetcher import (
        get_novel_info_stv, load_stv_cache, save_stv_cache,
        normalize_stv_url, convert_cn_url_to_stv_url, extract_origin_from_url
    )

RE_URL = re.compile(r"https?://[^\s,;\"'<>\]\)]+", re.IGNORECASE)


def _norm_link(url: str) -> str:
    u = (url or "").strip().rstrip("/").lower()
    if not u:
        return ""
    u = re.sub(r"^https?://(?:www\.|m\.)?", "", u)
    u = re.sub(r"^sangtacviet\.(?:vip|com)/", "sangtacviet.pro/", u)
    return u


def _story_status_label(story: dict) -> str:
    if story.get("is_published"):
        ch = (story.get("channel") or "").strip()
        return f"✅ ĐÃ ĐĂNG YOUTUBE ({ch})" if ch and ch != "—" else "✅ ĐÃ ĐĂNG YOUTUBE"
    if story.get("is_dropped"):
        return "🚫 ĐÃ BỎ ĐĂNG"
    if story.get("is_planned"):
        return "📝 ĐÃ CÓ TRONG CHUẨN BỊ CÀO"
    return "📂 ĐÃ CÀO TRÊN MÁY"


def find_duplicate_story(raw_url: str, existing_stories: list, info: dict = None) -> tuple:
    """
    Kiểm tra link (hoặc info STV vừa lấy) có trùng với truyện đã có trong danh sách không.
    Trả về (matched_story, status_label) hoặc (None, "").
    """
    cand_urls = set()
    for u in (
        raw_url,
        convert_cn_url_to_stv_url(raw_url),
        extract_origin_from_url(raw_url),
        (info or {}).get("source_link", ""),
        (info or {}).get("origin_link", ""),
    ):
        nu = _norm_link(u)
        if nu:
            cand_urls.add(nu)

    cand_titles = set()
    if info:
        for t in (info.get("hanviet_title"), info.get("translated_title"), info.get("cn_title")):
            nt = (t or "").strip().lower()
            if nt:
                cand_titles.add(nt)

    for s in (existing_stories or []):
        s_urls = {
            _norm_link(s.get("source_link", "")),
            _norm_link(s.get("origin_link", "")),
            _norm_link(convert_cn_url_to_stv_url(s.get("origin_link", ""))),
            _norm_link(extract_origin_from_url(s.get("source_link", ""))),
        }
        s_urls.discard("")
        if cand_urls & s_urls:
            return s, _story_status_label(s)

        if cand_titles:
            s_titles = {
                (s.get("title") or "").strip().lower(),
                (s.get("translated_title") or "").strip().lower(),
                (s.get("cn_title") or "").strip().lower(),
            }
            s_titles.discard("")
            if cand_titles & s_titles:
                return s, _story_status_label(s)

    return None, ""


def parse_links_from_text(raw_text: str) -> list:
    """
    Tách danh sách link từ chuỗi văn bản hoặc nội dung file .txt:
    - Hỗ trợ cách nhau bằng dấu phẩy (,), chấm phẩy (;), xuống dòng, hoặc khoảng trắng.
    - Hỗ trợ trích xuất URL lẫn trong đoạn text.
    - Loại bỏ trùng lặp, giữ nguyên thứ tự.
    """
    if not raw_text:
        return []

    found = []
    seen = set()

    for token in re.split(r"[\r\n,;]+", raw_text):
        chunk = token.strip().strip('"').strip("'")
        if not chunk:
            continue
        urls = RE_URL.findall(chunk)
        if urls:
            for u in urls:
                u_clean = u.strip()
                key = _norm_link(u_clean)
                if u_clean and key not in seen:
                    seen.add(key)
                    found.append(u_clean)
        elif "." in chunk and " " not in chunk:
            u_clean = "https://" + chunk.lstrip("/")
            key = _norm_link(u_clean)
            if key not in seen:
                seen.add(key)
                found.append(u_clean)

    return found


def build_planned_story_from_link(raw_url: str, info: dict = None, manual_title: str = "") -> dict:
    """Tạo bản ghi truyện chuẩn bị cào (chưa có thư mục trên ổ đĩa)."""
    url = (raw_url or "").strip()
    if "sangtacviet" in url.lower() or "sitruyencv" in url.lower():
        stv_url = normalize_stv_url(url)
    else:
        stv_url = convert_cn_url_to_stv_url(url)

    origin_url = extract_origin_from_url(url) or extract_origin_from_url(stv_url)
    info = info or {}

    if info.get("source_link"):
        stv_url = normalize_stv_url(info["source_link"])
    if info.get("origin_link"):
        origin_url = info["origin_link"]

    hv_title = (info.get("hanviet_title") or "").strip()
    trans_title = (info.get("translated_title") or "").strip()
    title = hv_title or trans_title or (manual_title or "").strip()
    if not title:
        parsed = urllib.parse.urlparse(url)
        slug = parsed.path.strip("/").split("/")[-1] if parsed.path else ""
        title = slug or url

    return {
        "folder": "",
        "is_planned": True,
        "title": title,
        "translated_title": trans_title if trans_title and trans_title.lower() != title.lower() else "",
        "chapters": 0,
        "txt_count": 0,
        "status": info.get("status") or "Chưa rõ",
        "crawl_date": datetime.date.today().strftime("%Y-%m-%d"),
        "author": info.get("author", ""),
        "cn_title": info.get("cn_title", ""),
        "category": info.get("category", ""),
        "description": info.get("description", ""),
        "source_link": stv_url,
        "origin_link": origin_url,
        "is_published": False,
        "is_dropped": False,
        "channel": "—",
        "playlist_link": "",
        "playlist_title": "",
        "yt_video_count": 0,
    }


class SmartLinksTextEdit(QTextEdit):
    """Ô nhập link thông minh: khi Ctrl+V (dán text nhiều link hoặc dán file .txt) tự động tách & lọc trùng."""

    links_pasted = pyqtSignal(list, str)  # links, source_desc

    def insertFromMimeData(self, source):
        if source.hasUrls():
            collected = []
            for url in source.urls():
                local_p = url.toLocalFile()
                if local_p and os.path.isfile(local_p):
                    try:
                        with open(local_p, "r", encoding="utf-8", errors="ignore") as f:
                            collected.extend(parse_links_from_text(f.read()))
                    except Exception:
                        pass
            if collected:
                self.links_pasted.emit(collected, "file vừa dán")
                return

        if source.hasText():
            txt = source.text().strip()
            clean_path = txt.strip('"').strip("'")
            if os.path.isfile(clean_path) and clean_path.lower().endswith((".txt", ".csv")):
                try:
                    with open(clean_path, "r", encoding="utf-8", errors="ignore") as f:
                        links = parse_links_from_text(f.read())
                    if links:
                        self.links_pasted.emit(links, f"file {os.path.basename(clean_path)}")
                        return
                except Exception:
                    pass

            links = parse_links_from_text(txt)
            if links:
                self.links_pasted.emit(links, "clipboard")
                return

        super().insertFromMimeData(source)


class FetchPlannedLinksThread(QThread):
    progress = pyqtSignal(int, str)
    finished_fetch = pyqtSignal(list, list)  # added_stories, logs

    def __init__(self, links: list, manual_title: str = "", existing_stories: list = None, allow_recrawl: bool = False, parent=None):
        super().__init__(parent)
        self.links = links
        self.manual_title = manual_title
        self.existing_stories = existing_stories or []
        self.allow_recrawl = allow_recrawl

    def run(self):
        cache = load_stv_cache()
        working_existing = list(self.existing_stories)
        added = []
        logs = []
        total = max(len(self.links), 1)

        for idx, raw_link in enumerate(self.links, 1):
            link = raw_link.strip()
            if not link:
                continue

            self.progress.emit(int((idx - 1) * 100 / total), f"Đang kiểm tra & lấy thông tin ({idx}/{total})...")

            dup_story, dup_label = find_duplicate_story(link, working_existing)
            if dup_story is not None and not self.allow_recrawl:
                logs.append(f"⚠️ Bỏ qua [{dup_label}]: {dup_story.get('title')} ({link})")
                continue

            info = None
            try:
                info = get_novel_info_stv(url=link, title=self.manual_title if len(self.links) == 1 else "", cache=cache)
            except Exception as e:
                logs.append(f"⚠️ Lỗi tra cứu STV cho {link}: {e}")

            # Kiểm tra trùng lần 2 sau khi có tên truyện / link đầy đủ từ STV
            dup_story2, dup_label2 = find_duplicate_story(link, working_existing, info=info)
            if dup_story2 is not None and not self.allow_recrawl:
                logs.append(f"⚠️ Bỏ qua [{dup_label2}]: {dup_story2.get('title')} ({link})")
                continue

            story = build_planned_story_from_link(
                link,
                info=info,
                manual_title=self.manual_title if len(self.links) == 1 else "",
            )
            if dup_story is not None or dup_story2 is not None:
                story["is_recrawl"] = True

            working_existing.append(story)
            added.append(story)
            if info:
                tag = "🔄 Cào lại" if story.get("is_recrawl") else "✅ Đã lấy info"
                logs.append(f"{tag}: {story.get('title')} ({story.get('author') or 'Chưa rõ tác giả'})")
            else:
                logs.append(f"📝 Đã thêm (chưa lấy được info STV, giữ nguyên link): {story.get('title')}")

        if added:
            save_stv_cache(cache)

        self.progress.emit(100, "Hoàn tất!")
        self.finished_fetch.emit(added, logs)


class AddPlannedStoryWidget(QWidget):
    """Trang thêm truyện chuẩn bị cào (nhúng trực tiếp vào view_stack thay cho popup)."""

    stories_added = pyqtSignal(list)
    back_requested = pyqtSignal()

    def __init__(self, existing_stories=None, parent=None):
        super().__init__(parent)
        self.existing_stories = existing_stories or []
        self.added_stories = []
        self.worker = None
        self._setup_ui()

    def reset_view(self, existing_stories=None):
        if existing_stories is not None:
            self.existing_stories = existing_stories
        self.added_stories = []
        self.txt_links.clear()
        self.txt_manual_title.clear()
        self.txt_log.clear()
        self.progress_bar.setVisible(False)
        self._update_link_count()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        # Header giống trang chi tiết
        header_row = QHBoxLayout()
        self.btn_back = QPushButton("⬅️ Quay Lại Danh Sách Truyện")
        self.btn_back.clicked.connect(self.back_requested.emit)
        header_row.addWidget(self.btn_back)

        lbl_title = QLabel("📝 THÊM TRUYỆN CHUẨN BỊ CÀO (TỪ LINK / FILE TEXT)")
        lbl_title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        header_row.addWidget(lbl_title)
        header_row.addStretch()
        layout.addLayout(header_row)

        lbl_hint = QLabel(
            "Nhập hoặc dán nhiều link truyện (cách nhau bằng dấu phẩy `,` hoặc xuống dòng), hoặc chọn file `.txt`.\n"
            "Hệ thống tự động quét trùng và bỏ qua nếu truyện đã đăng YouTube hoặc đã cào trên máy."
        )
        lbl_hint.setWordWrap(True)
        layout.addWidget(lbl_hint)

        quick_row = QHBoxLayout()
        self.btn_paste = QPushButton("📋 Dán Link (Tự Nhận Diện)")
        self.btn_paste.clicked.connect(self.paste_from_clipboard)
        quick_row.addWidget(self.btn_paste)

        self.btn_import_file = QPushButton("📂 Nhập Từ File .txt")
        self.btn_import_file.clicked.connect(self.import_from_txt_file)
        quick_row.addWidget(self.btn_import_file)

        self.btn_clear = QPushButton("🧹 Xóa Trắng")
        self.btn_clear.clicked.connect(lambda: self.txt_links.clear())
        quick_row.addWidget(self.btn_clear)

        quick_row.addStretch()

        self.lbl_link_count = QLabel("🔗 Đã nhận diện: 0 link")
        self.lbl_link_count.setStyleSheet("color: #38bdf8; font-weight: bold;")
        quick_row.addWidget(self.lbl_link_count)
        layout.addLayout(quick_row)

        self.txt_links = SmartLinksTextEdit()
        self.txt_links.setPlaceholderText(
            "https://sangtacviet.pro/truyen/fanqie/1/..., https://fanqienovel.com/page/...\n"
            "Hoặc mỗi dòng 1 link, hoặc Ctrl+V nội dung / file .txt vào đây..."
        )
        self.txt_links.setMinimumHeight(180)
        self.txt_links.textChanged.connect(self._update_link_count)
        self.txt_links.links_pasted.connect(self._ingest_links)
        layout.addWidget(self.txt_links, stretch=2)

        row_title = QHBoxLayout()
        row_title.addWidget(QLabel("Tên truyện (tùy chọn, dùng nếu nhập 1 link):"))
        self.txt_manual_title = QLineEdit()
        self.txt_manual_title.setPlaceholderText("Để trống để tự động lấy từ SangTacViet...")
        row_title.addWidget(self.txt_manual_title, stretch=1)
        layout.addLayout(row_title)

        self.chk_allow_recrawl = QCheckBox("🔄 Cho phép thêm lại để CÀO LẠI nếu truyện đã đăng YouTube / đã cào")
        self.chk_allow_recrawl.setToolTip("Tick nếu bạn muốn đưa cả truyện đã đăng hoặc đã cào vào lại danh sách Chuẩn Bị Cào")
        layout.addWidget(self.chk_allow_recrawl)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setMinimumHeight(120)
        self.txt_log.setPlaceholderText("Kết quả quét trùng và lấy thông tin sẽ hiển thị tại đây...")
        layout.addWidget(self.txt_log, stretch=1)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.btn_cancel = QPushButton("⬅️ Quay Lại")
        self.btn_cancel.clicked.connect(self.back_requested.emit)
        btn_row.addWidget(self.btn_cancel)

        self.btn_fetch = QPushButton("🔍 Lấy Thông Tin + Thêm")
        self.btn_fetch.setStyleSheet(
            "QPushButton { background-color: #2563eb; color: #ffffff; font-weight: bold; padding: 8px 18px; border-radius: 6px; }"
            "QPushButton:hover { background-color: #1d4ed8; }"
        )
        self.btn_fetch.clicked.connect(self.start_fetch)
        btn_row.addWidget(self.btn_fetch)

        layout.addLayout(btn_row)

    def _update_link_count(self):
        links = parse_links_from_text(self.txt_links.toPlainText())
        self.lbl_link_count.setText(f"🔗 Đã nhận diện: {len(links)} link")

    def _ingest_links(self, links: list, source_desc: str):
        """Lọc trùng ngay khi dán hoặc nhập file .txt và thông báo rõ nếu đã đăng/đã cào."""
        current = parse_links_from_text(self.txt_links.toPlainText())
        seen_in_box = {_norm_link(u) for u in current}

        allow_recrawl = self.chk_allow_recrawl.isChecked()
        new_links = []
        dup_links = []
        dup_logs = []

        for u in links:
            nu = _norm_link(u)
            if nu in seen_in_box:
                continue
            dup_story, dup_label = find_duplicate_story(u, self.existing_stories)
            if dup_story is not None and not allow_recrawl:
                dup_links.append(u)
                dup_logs.append(f"⚠️ [{dup_label}]: {dup_story.get('title')} ({u})")
                continue
            seen_in_box.add(nu)
            new_links.append(u)

        if dup_links and not allow_recrawl:
            reply = QMessageBox.question(
                self,
                "Phát Hiện Truyện Đã Đăng / Đã Cào",
                f"Phát hiện {len(dup_links)} link truyện đã có trong danh sách:\n\n"
                + "\n".join(dup_logs[:6])
                + ("\n..." if len(dup_logs) > 6 else "")
                + "\n\nBạn có muốn chọn CÀO LẠI và thêm vào danh sách Chuẩn Bị Cào không?\n"
                "(Chọn 'Yes' để thêm vào danh sách cào lại, 'No' để bỏ qua các link trùng.)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.chk_allow_recrawl.setChecked(True)
                for u in dup_links:
                    nu = _norm_link(u)
                    if nu not in seen_in_box:
                        seen_in_box.add(nu)
                        new_links.append(u)
                dup_logs = []

        if new_links:
            merged = current + new_links
            self.txt_links.setPlainText("\n".join(merged))

        summary = [f"ℹ️ Nguồn {source_desc}: thêm {len(new_links)} link, bỏ qua {len(dup_logs)} link trùng."]
        summary.extend(dup_logs[:10])
        if len(dup_logs) > 10:
            summary.append(f"... và {len(dup_logs) - 10} link trùng khác.")
        self.txt_log.setPlainText("\n".join(summary))

    def paste_from_clipboard(self):
        cb = QApplication.clipboard()
        if not cb:
            return
        mime = cb.mimeData()
        if mime:
            self.txt_links.insertFromMimeData(mime)
        else:
            txt = cb.text()
            if txt:
                links = parse_links_from_text(txt)
                if links:
                    self._ingest_links(links, "clipboard")

    def import_from_txt_file(self):
        fpath, _ = QFileDialog.getOpenFileName(
            self, "Chọn File Text Chứa Link Truyện", "", "Text Files (*.txt *.csv);;All Files (*.*)"
        )
        if not fpath:
            return
        try:
            with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            links = parse_links_from_text(content)
            if not links:
                self.txt_log.setPlainText(f"⚠️ Không tìm thấy link hợp lệ nào trong file: {os.path.basename(fpath)}")
                return
            self._ingest_links(links, f"file '{os.path.basename(fpath)}'")
        except Exception as e:
            self.txt_log.setPlainText(f"❌ Lỗi đọc file: {e}")

    def start_fetch(self):
        links = parse_links_from_text(self.txt_links.toPlainText())
        if not links:
            self.txt_log.setPlainText("⚠️ Vui lòng nhập hoặc dán ít nhất 1 link truyện hợp lệ!")
            return

        self.btn_fetch.setEnabled(False)
        self.btn_cancel.setEnabled(False)
        self.btn_back.setEnabled(False)
        self.btn_paste.setEnabled(False)
        self.btn_import_file.setEnabled(False)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.txt_log.clear()

        manual_title = self.txt_manual_title.text().strip()
        allow_recrawl = self.chk_allow_recrawl.isChecked()
        self.worker = FetchPlannedLinksThread(
            links, manual_title, self.existing_stories, allow_recrawl=allow_recrawl, parent=self
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.finished_fetch.connect(self._on_finished)
        self.worker.start()

    def _on_progress(self, pct: int, msg: str):
        self.progress_bar.setValue(pct)
        self.txt_log.append(msg)

    def _on_finished(self, added: list, logs: list):
        self.progress_bar.setVisible(False)
        self.btn_fetch.setEnabled(True)
        self.btn_cancel.setEnabled(True)
        self.btn_back.setEnabled(True)
        self.btn_paste.setEnabled(True)
        self.btn_import_file.setEnabled(True)
        self.txt_log.setPlainText("\n".join(logs) if logs else "Không có truyện mới nào được thêm.")
        if added:
            self.added_stories = added
            self.stories_added.emit(added)
        elif logs:
            QMessageBox.information(
                self,
                "Không Có Truyện Mới",
                "Không có truyện mới nào được thêm (tất cả link đã tồn tại hoặc bị trùng):\n\n"
                + "\n".join(logs[:6]),
            )


class AddPlannedStoryDialog(QDialog):
    """Wrapper QDialog giữ tương thích ngược nếu cần mở dạng hộp thoại."""

    def __init__(self, existing_stories=None, parent=None):
        super().__init__(parent)
        self.added_stories = []
        self.setWindowTitle("📝 Thêm Truyện Chuẩn Bị Cào (Từ Link / File Text)")
        self.setMinimumSize(680, 480)
        try:
            pass
            apply_dialog_theme(self)
        except Exception:
            pass
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.widget = AddPlannedStoryWidget(existing_stories=existing_stories, parent=self)
        self.widget.stories_added.connect(self._on_added)
        self.widget.back_requested.connect(self.reject)
        lay.addWidget(self.widget)

    def _on_added(self, added: list):
        self.added_stories = added
        self.accept()


# =====================================================================
# MODULE: giaodien/hopthoai_chinhsua.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Giao diện Chỉnh sửa thông tin truyện & Sinh mô tả Video / Playlist (Phân tích REA)
Hỗ trợ Kiến trúc 2 Lớp (Hiển thị đè lên giao diện chính, thoát thì mở lớp dưới)
Hỗ trợ Link Gốc Trung Quốc (China), chuẩn hóa Link SangTacViet và 1-Click Copy mô tả
AudioYT Workspace
"""
import os
import re
import json
import time
import webbrowser
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QFormLayout, QMessageBox, QTextEdit,
    QTabWidget, QWidget, QApplication, QFrame, QScrollArea,
    QCheckBox, QSplitter
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QCursor, QFont

try:
    pass
except ImportError:
    def show_info_box(parent, title, text, detail=""):
        return QMessageBox.information(parent, title, text)
    def show_warning_box(parent, title, text, detail=""):
        return QMessageBox.warning(parent, title, text)
    def show_confirm_box(parent, title, text, detail="", default_yes=True):
        res = QMessageBox.question(
            parent, title, text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes if default_yes else QMessageBox.StandardButton.No
        )
        return res == QMessageBox.StandardButton.Yes

try:
    pass
    pass
    pass
    pass
except ImportError:
    pass
    from xuly_du_lieu.stv_fetcher import (
        normalize_stv_url, extract_origin_from_url, load_stv_cache, convert_cn_url_to_stv_url
    )
    from xuly_du_lieu.mota_generator import (
        build_video_description, build_playlist_description, build_playlist_title,
        get_clean_search_title, build_prompt_translate_title, build_prompt_cover_image,
        read_first_chapter
    )
    pass


class EditStoryWidget(QWidget):
    """
    Giao diện Chỉnh sửa Truyện dạng Lớp Trên (Upper Layer View)
    Hiển thị đè lên bảng danh sách truyện, khi lưu hoặc thoát sẽ mở lại lớp dưới.
    """
    saved = pyqtSignal(dict)
    auto_saved = pyqtSignal(dict)
    cancelled = pyqtSignal()
    deleted = pyqtSignal(dict)

    def __init__(self, story=None, parent=None):
        super().__init__(parent)
        self.story = story or {}
        self._fetch_thread = None
        self._is_loading = False
        self._autosave_timer = QTimer(self)
        self._autosave_timer.setSingleShot(True)
        self._autosave_timer.setInterval(800)
        self._autosave_timer.timeout.connect(self._perform_autosave)
        self.init_ui()
        if story:
            self.load_story(story)

    def init_ui(self):
        main_vbox = QVBoxLayout(self)
        main_vbox.setContentsMargins(10, 10, 10, 10)
        main_vbox.setSpacing(8)

        # ───────── HEADER BAR ─────────
        header_bar = QHBoxLayout()
        header_bar.setSpacing(12)

        self.btn_back = QPushButton("⬅ Quay Lại Danh Sách (Esc)")
        self.btn_back.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_back.setToolTip("Quay lại bảng danh sách truyện (Phím tắt: ESC)")
        self.btn_back.setStyleSheet("""
            QPushButton {
                background-color: #1e1e2d; border: 1px solid #3b3b54;
                color: #e2e8f0; font-weight: bold; font-size: 12px;
                padding: 7px 16px; border-radius: 6px;
            }
            QPushButton:hover { background-color: #2d2d42; border-color: #38bdf8; color: #38bdf8; }
        """)
        self.btn_back.clicked.connect(self.on_cancel_clicked)
        header_bar.addWidget(self.btn_back)

        self.lbl_header_title = QLabel("✏️ CHỈNH SỬA THÔNG TIN TRUYỆN & MÔ TẢ ĐĂNG VIDEO")
        self.lbl_header_title.setStyleSheet("color: #38bdf8; font-size: 14px; font-weight: bold;")
        header_bar.addWidget(self.lbl_header_title)
        header_bar.addStretch()

        self.lbl_header_badge = QLabel("")
        self.lbl_header_badge.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: bold;")
        header_bar.addWidget(self.lbl_header_badge)

        self.lbl_autosave_status = QLabel("")
        self.lbl_autosave_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")
        header_bar.addWidget(self.lbl_autosave_status)

        self.chk_autosave = QCheckBox("⚡ Tự Động Lưu")
        self.chk_autosave.setChecked(bool(APP_CONFIG.get("auto_save_edit", True)))
        self.chk_autosave.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.chk_autosave.setToolTip("Tự động lưu thay đổi xuống database ngay sau khi bạn nhập liệu (~0.8s)")
        self.chk_autosave.setStyleSheet("""
            QCheckBox { color: #34d399; font-size: 11px; font-weight: bold; spacing: 6px; padding: 4px 8px; }
            QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #3b3b54; border-radius: 3px; background-color: #101118; }
            QCheckBox::indicator:checked { background-color: #059669; border-color: #34d399; }
        """)
        self.chk_autosave.toggled.connect(self._on_autosave_toggled)
        header_bar.addWidget(self.chk_autosave)

        self.btn_header_save = QPushButton("💾 Lưu Thay Đổi")
        self.btn_header_save.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_header_save.setStyleSheet("""
            QPushButton {
                background-color: #0284c7; border: 1px solid #38bdf8;
                color: #ffffff; font-weight: bold; font-size: 12px;
                padding: 7px 18px; border-radius: 6px;
            }
            QPushButton:hover { background-color: #0369a1; }
        """)
        self.btn_header_save.clicked.connect(self.save_data)
        header_bar.addWidget(self.btn_header_save)
        main_vbox.addLayout(header_bar)

        # ───────── SPLITTER (LEFT: form | RIGHT: copy+preview) ─────────
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(6)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #282a3a;
                border-radius: 3px;
            }
            QSplitter::handle:hover {
                background-color: #38bdf8;
            }
        """)

        # ═══ BÊN TRÁI: Form nhập liệu (scrollable) ═══
        left_widget = QWidget()
        left_vbox = QVBoxLayout(left_widget)
        left_vbox.setContentsMargins(0, 0, 4, 0)
        left_vbox.setSpacing(0)

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.left_scroll = left_scroll

        form_frame = QFrame()
        self.form_frame = form_frame
        form_wrapper = QVBoxLayout(form_frame)
        form_wrapper.setContentsMargins(10, 10, 10, 10)
        form_wrapper.setSpacing(6)

        form = QFormLayout()
        form.setSpacing(7)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self._copy_inline_btns = []

        def _copy_row(widget, label_txt):
            btn = QPushButton("📋 Copy")
            btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            btn.clicked.connect(lambda: self._quick_copy_text(widget.text(), label_txt))
            self._copy_inline_btns.append(btn)
            row = QHBoxLayout()
            row.addWidget(widget, stretch=1)
            row.addWidget(btn)
            return row

        # 1. Tên HV
        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("Tên truyện Hán Việt / Tiếng Việt...")
        self.txt_title.textChanged.connect(self.update_previews)
        self.txt_title.textChanged.connect(self.on_status_or_title_changed)
        self.txt_title.textChanged.connect(self._schedule_autosave)
        form.addRow("Tên HV:", _copy_row(self.txt_title, "TÊN TRUYỆN (HÁN VIỆT)"))

        # 1b. Tên Dịch
        self.txt_translated_title = QLineEdit()
        self.txt_translated_title.setPlaceholderText("Tên dịch thuần Việt mượt (nếu khác tên HV)...")
        self.txt_translated_title.textChanged.connect(self.update_previews)
        self.txt_translated_title.textChanged.connect(self.on_status_or_title_changed)
        self.txt_translated_title.textChanged.connect(self._schedule_autosave)
        form.addRow("Tên Dịch:", _copy_row(self.txt_translated_title, "TÊN TRUYỆN DỊCH"))

        # 1c. Tên Video Đăng (áp dụng cho Prompt AI Tạo Ảnh Bìa)
        self.txt_upload_title = QLineEdit()
        self.txt_upload_title.setPlaceholderText("Tên video đăng YouTube (áp dụng vào chữ trên Ảnh Bìa)...")
        self.txt_upload_title.setToolTip("Nhập tên video muốn đặt khi đăng; nếu điền, Prompt AI Tạo Ảnh Bìa sẽ ưu tiên dùng tên này làm tiêu đề trên bìa.")
        self.txt_upload_title.textChanged.connect(self.update_previews)
        self.txt_upload_title.textChanged.connect(self._schedule_autosave)
        form.addRow("Tên Video Đăng:", _copy_row(self.txt_upload_title, "TÊN VIDEO ĐĂNG"))

        # 2. Tác Giả
        self.txt_author = QLineEdit()
        self.txt_author.setPlaceholderText("Tên tác giả truyện...")
        self.txt_author.textChanged.connect(self.update_previews)
        self.txt_author.textChanged.connect(self._schedule_autosave)
        form.addRow("Tác Giả:", self.txt_author)

        # 3. Tên Tiếng Trung
        self.txt_cn_title = QLineEdit()
        self.txt_cn_title.setPlaceholderText("Tên gốc tiếng Trung...")
        self.txt_cn_title.textChanged.connect(self.update_previews)
        self.txt_cn_title.textChanged.connect(self._schedule_autosave)
        btn_copy_cn = QPushButton("📋 Copy")
        btn_copy_cn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._copy_inline_btns.append(btn_copy_cn)
        btn_copy_cn.setToolTip("Copy Tên tiếng Trung → tìm trên Fanqie, SFACG, Qidian...")
        btn_copy_cn.clicked.connect(lambda: self._quick_copy_text(self.txt_cn_title.text(), "TÊN TIẾNG TRUNG"))
        h_cn = QHBoxLayout()
        h_cn.addWidget(self.txt_cn_title, stretch=1)
        h_cn.addWidget(btn_copy_cn)
        form.addRow("Tên Tiếng Trung:", h_cn)

        # 4. Thể Loại
        self.txt_category = QLineEdit()
        self.txt_category.setPlaceholderText("Huyền huyễn, Tiên hiệp, Đô thị, Hệ thống...")
        self.txt_category.textChanged.connect(self.update_previews)
        self.txt_category.textChanged.connect(self._schedule_autosave)
        form.addRow("Thể Loại:", self.txt_category)

        # 5. Link STV
        self.txt_source = QLineEdit()
        self.txt_source.setPlaceholderText("https://sangtacviet.pro/truyen/...")
        self.txt_source.editingFinished.connect(self.on_source_changed)
        self.txt_source.textChanged.connect(self._schedule_autosave)

        self.btn_fetch_stv = QPushButton("🌐 Lấy STV")
        self.btn_fetch_stv.setObjectName("BtnSTV")
        self.btn_fetch_stv.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_fetch_stv.setToolTip("Kết nối SangTacViet lấy Tác giả, Tên gốc, Thể loại, Tóm tắt & Link gốc TQ")
        self.btn_fetch_stv.setStyleSheet("""
            QPushButton { background-color: #0369a1; border: 1px solid #38bdf8;
                color: #fff; font-weight: bold; padding: 5px 10px; border-radius: 4px; }
            QPushButton:hover { background-color: #0284c7; }
        """)
        self.btn_fetch_stv.clicked.connect(self.fetch_stv_data)

        btn_open_source = QPushButton("🔗 Mở")
        btn_open_source.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_open_source.setStyleSheet("background-color: #1e1e2d; border: 1px solid #3b3b54; color: #e2e8f0; padding: 5px 10px; border-radius: 4px;")
        btn_open_source.clicked.connect(self.open_source_url)
        h_source = QHBoxLayout()
        h_source.addWidget(self.txt_source, stretch=1)
        h_source.addWidget(self.btn_fetch_stv)
        h_source.addWidget(btn_open_source)
        form.addRow("Link STV:", h_source)

        # 6. Link Gốc TQ
        self.txt_origin = QLineEdit()
        self.txt_origin.setPlaceholderText("https://fanqienovel.com/page/... hoặc https://book.sfacg.com/...")
        self.txt_origin.editingFinished.connect(self.on_origin_changed)
        self.txt_origin.textChanged.connect(self.update_previews)
        self.txt_origin.textChanged.connect(self._schedule_autosave)

        btn_detect_origin = QPushButton("🔍 Tự Tìm")
        btn_detect_origin.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_detect_origin.setStyleSheet("background-color: #0f766e; border: 1px solid #14b8a6; color: #fff; font-weight: bold; padding: 5px 10px; border-radius: 4px;")
        btn_detect_origin.setToolTip("Tự động trích xuất link gốc từ STV hoặc mô tả YouTube")
        btn_detect_origin.clicked.connect(self.auto_detect_origin)

        btn_open_origin = QPushButton("🇨🇳 Mở")
        btn_open_origin.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_open_origin.setStyleSheet("background-color: #1e1e2d; border: 1px solid #3b3b54; color: #e2e8f0; padding: 5px 10px; border-radius: 4px;")
        btn_open_origin.clicked.connect(self.open_origin_url)
        h_origin = QHBoxLayout()
        h_origin.addWidget(self.txt_origin, stretch=1)
        h_origin.addWidget(btn_detect_origin)
        h_origin.addWidget(btn_open_origin)
        form.addRow("Link Gốc TQ:", h_origin)

        # 7. Tóm Tắt
        self.txt_desc = QTextEdit()
        self.txt_desc.setPlaceholderText("Nội dung tóm tắt cốt truyện...")
        self.txt_desc.setMinimumHeight(72)
        self.txt_desc.setMaximumHeight(120)
        self.txt_desc.textChanged.connect(self.update_previews)
        self.txt_desc.textChanged.connect(self._schedule_autosave)
        form.addRow("Tóm Tắt:", self.txt_desc)

        # 8. Tiến Độ
        self.combo_status = QComboBox()
        self.combo_status.addItems(["Hoàn thành", "Đang ra", "Tạm ngưng", "Chưa rõ"])
        self.combo_status.currentTextChanged.connect(self.on_status_or_title_changed)
        self.combo_status.currentIndexChanged.connect(self._schedule_autosave)
        form.addRow("Tiến Độ:", self.combo_status)

        # 9. Trạng thái đăng YT
        self.combo_publish = QComboBox()
        self.combo_publish.addItems(["⏳ Chưa làm / Chưa đăng", "✅ Đã đăng YouTube", "🚫 Bỏ không đăng"])
        self.combo_publish.currentIndexChanged.connect(self._schedule_autosave)
        form.addRow("Trạng Thái YT:", self.combo_publish)

        # 10. Tên DS Phát
        self.txt_playlist_title = QLineEdit()
        self.txt_playlist_title.setPlaceholderText("Hoàn thành | Tên truyện")
        self.txt_playlist_title.setStyleSheet("color: #38bdf8; font-weight: bold; background-color: #101118;")
        self.txt_playlist_title.textChanged.connect(self._schedule_autosave)

        btn_copy_pl_title = QPushButton("📋 Copy Tên")
        btn_copy_pl_title.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_copy_pl_title.setStyleSheet("background-color: #0369a1; border: 1px solid #38bdf8; color: #fff; font-weight: bold; padding: 5px 10px; border-radius: 4px;")
        btn_copy_pl_title.setToolTip("Copy tên danh sách phát 'Trạng thái | Tên truyện'")
        btn_copy_pl_title.clicked.connect(self.copy_playlist_title)
        h_pl_title = QHBoxLayout()
        h_pl_title.addWidget(self.txt_playlist_title, stretch=1)
        h_pl_title.addWidget(btn_copy_pl_title)
        form.addRow("Tên DS Phát:", h_pl_title)

        # 11. Playlist YT
        self.txt_playlist = QLineEdit()
        self.txt_playlist.setPlaceholderText("https://www.youtube.com/playlist?list=...")
        self.txt_playlist.textChanged.connect(self.update_previews)
        self.txt_playlist.textChanged.connect(self._schedule_autosave)

        btn_open_yt = QPushButton("▶ Mở YT")
        btn_open_yt.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_open_yt.setStyleSheet("background-color: #1e1e2d; border: 1px solid #3b3b54; color: #e2e8f0; padding: 5px 10px; border-radius: 4px;")
        btn_open_yt.clicked.connect(self.open_yt_url)
        h_yt = QHBoxLayout()
        h_yt.addWidget(self.txt_playlist, stretch=1)
        h_yt.addWidget(btn_open_yt)
        form.addRow("Playlist YT:", h_yt)

        # 12. Thư Mục Máy
        self.txt_folder = QLineEdit()
        self.txt_folder.setReadOnly(True)
        self.txt_folder.setStyleSheet("color: #94a3b8; background-color: #101118;")

        btn_open_dir = QPushButton("📁 Mở Thư Mục")
        btn_open_dir.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_open_dir.clicked.connect(self.open_local_folder)
        self.btn_open_dir = btn_open_dir
        h_folder = QHBoxLayout()
        h_folder.addWidget(self.txt_folder, stretch=1)
        h_folder.addWidget(btn_open_dir)
        form.addRow("Thư Mục Máy:", h_folder)

        form_wrapper.addLayout(form)
        left_scroll.setWidget(form_frame)
        left_vbox.addWidget(left_scroll)
        splitter.addWidget(left_widget)

        # ═══ BÊN PHẢI: Nút Copy + Tabs Preview (toàn bộ chiều cao) ═══
        right_widget = QWidget()
        right_vbox = QVBoxLayout(right_widget)
        right_vbox.setContentsMargins(4, 0, 0, 0)
        right_vbox.setSpacing(6)

        right_frame = QFrame()
        self.right_frame = right_frame
        right_inner = QVBoxLayout(right_frame)
        right_inner.setContentsMargins(10, 10, 10, 10)
        right_inner.setSpacing(7)

        # ── Hàng 1: Copy nhanh ──
        h_copy1 = QHBoxLayout()
        h_copy1.setSpacing(6)

        self.btn_copy_playlist_title_main = QPushButton("🏷️ Copy Tên Danh Sách Phát")
        self.btn_copy_playlist_title_main.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_playlist_title_main.setToolTip("Copy tên danh sách phát 'Trạng thái | Tên truyện'")
        self.btn_copy_playlist_title_main.setStyleSheet("background-color: #0284c7; border: 1px solid #38bdf8; color: #fff; font-weight: bold; font-size: 11px; padding: 7px 10px; border-radius: 6px;")
        self.btn_copy_playlist_title_main.clicked.connect(self.copy_playlist_title)
        h_copy1.addWidget(self.btn_copy_playlist_title_main, stretch=1)

        self.btn_copy_playlist = QPushButton("📋 Copy Mô Tả Playlist (REA)")
        self.btn_copy_playlist.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_playlist.setToolTip("Copy Tóm tắt + Thông tin truyện → dán vào Playlist YT hoặc REA")
        self.btn_copy_playlist.setStyleSheet("background-color: #4c1d95; border: 1px solid #8b5cf6; color: #fff; font-weight: bold; font-size: 11px; padding: 7px 10px; border-radius: 6px;")
        self.btn_copy_playlist.clicked.connect(self.copy_playlist_desc)
        h_copy1.addWidget(self.btn_copy_playlist, stretch=1)

        self.btn_copy_video = QPushButton("📋 Copy Mô Tả Video (YT)")
        self.btn_copy_video.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_video.setToolTip("Copy mô tả video chuẩn kênh Shu vào Clipboard")
        self.btn_copy_video.setStyleSheet("background-color: #065f46; border: 1px solid #10b981; color: #fff; font-weight: bold; font-size: 11px; padding: 7px 10px; border-radius: 6px;")
        self.btn_copy_video.clicked.connect(self.copy_video_desc)
        h_copy1.addWidget(self.btn_copy_video, stretch=1)
        right_inner.addLayout(h_copy1)

        # ── Hàng 2: Prompt AI ──
        h_copy2 = QHBoxLayout()
        h_copy2.setSpacing(6)

        self.btn_copy_prompt_title = QPushButton("🤖 Copy Prompt AI Dịch Tên")
        self.btn_copy_prompt_title.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_prompt_title.setToolTip("Tạo sẵn Prompt AI điền đủ Tóm tắt & Thông tin để dịch tên hay làm tiêu đề audio")
        self.btn_copy_prompt_title.setStyleSheet("background-color: #1e3a8a; border: 1px solid #60a5fa; color: #fff; font-weight: bold; font-size: 11px; padding: 7px 10px; border-radius: 6px;")
        self.btn_copy_prompt_title.clicked.connect(self.copy_prompt_translate_title)
        h_copy2.addWidget(self.btn_copy_prompt_title, stretch=1)

        self.btn_copy_prompt_cover = QPushButton("🎨 Copy Prompt AI Tạo Ảnh Bìa (16:9)")
        self.btn_copy_prompt_cover.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_prompt_cover.setToolTip("Tạo sẵn Prompt AI dựng ảnh bìa Light Novel 16:9 với Tên dịch & Tóm tắt")
        self.btn_copy_prompt_cover.setStyleSheet("background-color: #831843; border: 1px solid #f472b6; color: #fff; font-weight: bold; font-size: 11px; padding: 7px 10px; border-radius: 6px;")
        self.btn_copy_prompt_cover.clicked.connect(self.copy_prompt_cover_image)
        h_copy2.addWidget(self.btn_copy_prompt_cover, stretch=1)

        self.btn_reset_prompts = QPushButton("🔄 Tạo Lại Prompt")
        self.btn_reset_prompts.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_reset_prompts.setToolTip("Điền lại nội dung Prompt AI từ thông tin truyện hiện tại")
        self.btn_reset_prompts.setStyleSheet("background-color: #1e1e2d; border: 1px solid #3b3b54; color: #cbd5e1; font-weight: bold; font-size: 11px; padding: 7px 10px; border-radius: 6px;")
        self.btn_reset_prompts.clicked.connect(self.reset_prompt_previews)
        h_copy2.addWidget(self.btn_reset_prompts)
        right_inner.addLayout(h_copy2)

        # ── Checkbox: Thêm Chương 1 ──
        h_chapter_opt = QHBoxLayout()
        h_chapter_opt.setSpacing(10)
        self.chk_include_chapter = QCheckBox("📖 Thêm Chương 1 vào đầu Prompt Ảnh Bìa (khi mô tả quá ít dữ kiện)")
        self.chk_include_chapter.setChecked(False)
        self.chk_include_chapter.setStyleSheet("""
            QCheckBox { color: #94a3b8; font-size: 11px; font-weight: bold; spacing: 8px; }
            QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid #3b3b54; border-radius: 3px; background-color: #101118; }
            QCheckBox::indicator:checked { background-color: #0284c7; border-color: #38bdf8; }
            QCheckBox:hover { color: #e2e8f0; }
        """)
        self.chk_include_chapter.setToolTip(
            "Tích vào để đọc nội dung Chương 1 từ file kịch bản .txt và chèn lên đầu Prompt AI Tạo Ảnh Bìa.\n"
            "Hữu ích khi mô tả truyện quá ngắn, cần thêm ngữ cảnh cho AI.\n"
            "Chương cách nhau bằng dòng '---...---' trong file .txt."
        )
        self.chk_include_chapter.stateChanged.connect(self._on_chapter_toggle)
        h_chapter_opt.addWidget(self.chk_include_chapter, stretch=1)

        self.lbl_chapter_status = QLabel("")
        self.lbl_chapter_status.setStyleSheet("color: #60a5fa; font-size: 10px;")
        h_chapter_opt.addWidget(self.lbl_chapter_status)
        right_inner.addLayout(h_chapter_opt)

        # ── Trạng thái copy ──
        self.lbl_copy_status = QLabel("")
        self.lbl_copy_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_copy_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")
        right_inner.addWidget(self.lbl_copy_status)

        # ── Tabs Preview (chiếm toàn bộ phần còn lại của cột phải) ──
        self.tabs_preview = QTabWidget()

        self.preview_video = QTextEdit()
        self.preview_video.setReadOnly(True)
        self.tabs_preview.addTab(self.preview_video, "👁️ Mô Tả Video (YT)")

        self.preview_playlist = QTextEdit()
        self.preview_playlist.setReadOnly(True)
        self.tabs_preview.addTab(self.preview_playlist, "👁️ Mô Tả Playlist / REA")

        self.preview_prompt_title = QTextEdit()
        self.preview_prompt_title.setToolTip("Đã điền sẵn thông tin truyện. Sửa trực tiếp rồi bấm Copy Prompt AI Dịch Tên.")
        self.tabs_preview.addTab(self.preview_prompt_title, "🤖 Prompt Dịch Tên")

        self.preview_prompt_cover = QTextEdit()
        self.preview_prompt_cover.setToolTip("Đã điền sẵn thông tin & Tên dịch. Sửa trực tiếp rồi bấm Copy.")
        self.tabs_preview.addTab(self.preview_prompt_cover, "🎨 Prompt Ảnh Bìa")

        right_inner.addWidget(self.tabs_preview, stretch=1)

        right_vbox.addWidget(right_frame, stretch=1)
        splitter.addWidget(right_widget)

        # Tỉ lệ mặc định 45:55
        splitter.setSizes([450, 550])
        main_vbox.addWidget(splitter, stretch=1)

        # ───────── FOOTER ─────────
        btn_box = QHBoxLayout()
        btn_box.setSpacing(10)

        btn_delete = QPushButton("🗑️ Xóa Khỏi Danh Sách")
        btn_delete.setObjectName("BtnDeleteStory")
        btn_delete.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_delete.setToolTip("Gỡ bỏ bộ truyện này khỏi danh sách quản lý")
        btn_delete.setStyleSheet("""
            QPushButton#BtnDeleteStory {
                background-color: #450a0a; border: 1px solid #ef4444;
                color: #fee2e2; font-weight: bold; padding: 7px 14px; border-radius: 6px;
            }
            QPushButton#BtnDeleteStory:hover { background-color: #991b1b; border-color: #f87171; }
        """)
        btn_delete.clicked.connect(self.on_delete_clicked)
        btn_box.addWidget(btn_delete)
        btn_box.addStretch()

        pipeline_btn_style = """
            QPushButton {{
                background-color: {bg}; border: 1px solid {bd};
                color: {fg}; font-weight: bold; padding: 7px 12px; border-radius: 6px;
            }}
            QPushButton:hover {{ background-color: {hv}; color: #ffffff; }}
        """
        pipeline_actions = [
            ("📥 Cào / Cào Tiếp", "Truyền Link STV sang tool Cào STV để cào truyện / cào tiếp",
             "#064e3b", "#10b981", "#d1fae5", "#047857", self._on_crawl_stv_clicked),
            ("🔧 Sửa Lỗi Truyện", "Truyền Tên Dịch sang tool Sửa Lỗi vào ô tìm kiếm",
             "#451a03", "#f59e0b", "#fef3c7", "#b45309",
             lambda: self._send_translated_title_to_tool("sua", "Sửa Lỗi", "TextCleanerApp", "Sửa Lỗi")),
            ("🔊 Xuất Âm Thanh", "Truyền Tên Dịch sang tool Xuất Âm Thanh vào ô tìm kiếm",
             "#083344", "#06b6d4", "#cffafe", "#0e7490",
             lambda: self._send_translated_title_to_tool("youtube", "Xuất Âm Thanh", "UltimateWorkflowGUI", "Xuất Âm Thanh")),
            ("🎬 Xuất Video", "Truyền Tên Dịch sang tool Xuất Video vào ô tìm kiếm",
             "#1e1b4b", "#818cf8", "#e0e7ff", "#4338ca",
             lambda: self._send_translated_title_to_tool("advanced_render", "Render Video", "AdvancedBatchUI", "Xuất Video")),
        ]
        for label, tip, bg, bd, fg, hv, handler in pipeline_actions:
            btn = QPushButton(label)
            btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            btn.setToolTip(tip)
            btn.setStyleSheet(pipeline_btn_style.format(bg=bg, bd=bd, fg=fg, hv=hv))
            btn.clicked.connect(handler)
            btn_box.addWidget(btn)

        btn_box.addStretch()

        btn_cancel = QPushButton("⬅ Quay Lại (Esc)")
        btn_cancel.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #1e1e2d; border: 1px solid #3b3b54;
                color: #cbd5e1; font-weight: bold; padding: 7px 16px; border-radius: 6px;
            }
            QPushButton:hover { background-color: #2d2d42; color: #fff; }
        """)
        btn_cancel.clicked.connect(self.on_cancel_clicked)
        btn_box.addWidget(btn_cancel)

        btn_save = QPushButton("💾 Lưu Thay Đổi")
        btn_save.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_save.setStyleSheet("""
            QPushButton {
                background-color: #0284c7; border: 1px solid #38bdf8;
                color: #fff; font-weight: bold; padding: 7px 22px; border-radius: 6px;
            }
            QPushButton:hover { background-color: #0369a1; }
        """)
        btn_save.clicked.connect(self.save_data)
        btn_box.addWidget(btn_save)
        main_vbox.addLayout(btn_box)

        self.left_scroll = left_scroll
        self.form_frame = form_frame
        self.right_frame = right_frame
        self.btn_open_dir = btn_open_dir
        self.btn_cancel_footer = btn_cancel
        self._apply_theme()

    def _apply_theme(self, theme_name=None):
        """Áp dụng bảng màu Sáng/Tối đồng bộ cho giao diện chi tiết truyện."""
        try:
            pass
            t = get_tokens(theme_name)
            is_light = ((theme_name or get_current_theme()) == "light")
        except Exception:
            return

        neutral_btn = f"""
            QPushButton {{
                background-color: {t['bg_card']}; border: 1px solid {t['border']};
                color: {t['text_primary']}; font-weight: bold; padding: 7px 14px; border-radius: 6px;
            }}
            QPushButton:hover {{ background-color: {t['bg_hover']}; border-color: {t['accent']}; color: {t['accent']}; }}
        """
        if hasattr(self, 'btn_back'):
            self.btn_back.setStyleSheet(neutral_btn)
        if hasattr(self, 'btn_cancel_footer'):
            self.btn_cancel_footer.setStyleSheet(neutral_btn)
        if hasattr(self, 'btn_reset_prompts'):
            self.btn_reset_prompts.setStyleSheet(
                f"QPushButton {{ background-color: {t['bg_card']}; border: 1px solid {t['border']}; "
                f"color: {t['text_primary']}; font-weight: bold; font-size: 11px; padding: 7px 10px; border-radius: 6px; }} "
                f"QPushButton:hover {{ background-color: {t['bg_hover']}; border-color: {t['accent']}; }}"
            )
        if hasattr(self, 'btn_open_dir'):
            self.btn_open_dir.setStyleSheet(
                f"QPushButton {{ background-color: {t['bg_card']}; border: 1px solid {t['border']}; "
                f"color: {t['text_primary']}; padding: 5px 10px; border-radius: 4px; }} "
                f"QPushButton:hover {{ background-color: {t['bg_hover']}; border-color: {t['accent']}; }}"
            )
        if hasattr(self, 'lbl_header_title'):
            self.lbl_header_title.setStyleSheet(f"color: {t['accent']}; font-size: 14px; font-weight: bold;")
        if hasattr(self, 'lbl_header_badge'):
            self.lbl_header_badge.setStyleSheet(f"color: {t['text_secondary']}; font-size: 12px; font-weight: bold;")
        if hasattr(self, 'left_scroll'):
            self.left_scroll.setStyleSheet(f"""
                QScrollArea {{ background-color: transparent; border: none; }}
                QScrollBar:vertical {{ border: none; background-color: {t['scrollbar_track']}; width: 8px; }}
                QScrollBar::handle:vertical {{ background-color: {t['scrollbar_thumb']}; min-height: 20px; border-radius: 4px; }}
                QScrollBar::handle:vertical:hover {{ background-color: {t['accent']}; }}
            """)
        if hasattr(self, 'form_frame'):
            self.form_frame.setStyleSheet(f"""
                QFrame {{
                    background-color: {t['bg_panel']};
                    border: 1px solid {t['border']};
                    border-radius: 8px;
                }}
                QLabel {{ color: {t['text_primary']}; font-weight: 600; font-size: 11px; border: none; background: transparent; }}
                QLineEdit, QTextEdit, QComboBox {{
                    background-color: {t['bg_input']}; border: 1px solid {t['border']};
                    border-radius: 5px; padding: 5px 8px; color: {t['text_primary']}; font-size: 11px;
                }}
                QLineEdit:focus, QTextEdit:focus, QComboBox:focus {{ border: 1px solid {t['border_focus']}; }}
            """)
        if hasattr(self, 'txt_folder'):
            self.txt_folder.setStyleSheet(f"color: {t['text_secondary']}; background-color: {t['bg_card_hover']};")
        if hasattr(self, 'right_frame'):
            self.right_frame.setStyleSheet(f"""
                QFrame {{
                    background-color: {t['bg_panel']};
                    border: 1px solid {t['border']};
                    border-radius: 8px;
                }}
            """)
        if hasattr(self, 'chk_include_chapter'):
            self.chk_include_chapter.setStyleSheet(f"""
                QCheckBox {{ color: {t['text_secondary']}; font-size: 11px; font-weight: bold; spacing: 8px; }}
                QCheckBox::indicator {{ width: 14px; height: 14px; border: 1px solid {t['border']}; border-radius: 3px; background-color: {t['bg_input']}; }}
                QCheckBox::indicator:checked {{ background-color: {t['accent']}; border-color: {t['accent']}; }}
                QCheckBox:hover {{ color: {t['text_primary']}; }}
            """)
        if hasattr(self, 'tabs_preview'):
            self.tabs_preview.setStyleSheet(f"""
                QTabWidget::pane {{ border: 1px solid {t['border']}; background-color: {t['bg_panel']}; border-radius: 4px; }}
                QTabBar::tab {{ background-color: {t['tab_inactive_bg']}; color: {t['text_secondary']}; padding: 5px 12px; margin-right: 3px;
                    border-top-left-radius: 4px; border-top-right-radius: 4px; border: 1px solid {t['border']}; font-size: 11px; }}
                QTabBar::tab:selected {{ background-color: {t['tab_active_bg']}; color: {t['accent']}; font-weight: bold; }}
            """)
        preview_bg = "#f8fafc" if is_light else "#0e0f15"
        preview_fg = "#0f172a" if is_light else "#cbd5e1"
        preview_style = f"background-color: {preview_bg}; color: {preview_fg}; border: 1px solid {t['border']}; font-family: Consolas, monospace; font-size: 11px;"
        for pw in (getattr(self, 'preview_video', None), getattr(self, 'preview_playlist', None),
                   getattr(self, 'preview_prompt_title', None), getattr(self, 'preview_prompt_cover', None)):
            if pw is not None:
                pw.setStyleSheet(preview_style)

        copy_inline_style = f"""
            QPushButton {{
                background-color: {t['bg_card']}; border: 1px solid {t['border']};
                color: {t['accent']}; font-weight: bold; font-size: 10px;
                padding: 5px 10px; border-radius: 4px;
            }}
            QPushButton:hover {{ background-color: {t['bg_hover']}; border-color: {t['accent']}; }}
        """
        for btn in self.findChildren(QPushButton):
            if btn.text() == "📋 Copy":
                btn.setStyleSheet(copy_inline_style)

    def _quick_copy_text(self, text, label):
        val = (text or '').strip()
        if not val:
            self.lbl_copy_status.setText(f"⚠️ {label} đang trống, không có gì để sao chép!")
            self.lbl_copy_status.setStyleSheet("color: #f59e0b; font-size: 11px; font-weight: bold;")
            return
        QApplication.clipboard().setText(val)
        self.lbl_copy_status.setText(f"✅ Đã sao chép {label}: '{val}' vào Clipboard!")
        self.lbl_copy_status.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: bold;")

    def copy_search_title(self):
        st = self.build_current_story_dict()
        search_t = get_clean_search_title(st)
        if not search_t:
            search_t = self.txt_title.text().strip()
        if not search_t:
            self.lbl_copy_status.setText("⚠️ Chưa có tên truyện để sao chép tìm kiếm!")
            self.lbl_copy_status.setStyleSheet("color: #f59e0b; font-size: 11px; font-weight: bold;")
            return
        QApplication.clipboard().setText(search_t)
        self.lbl_copy_status.setText(f"🔍 Đã sao chép TÊN TÌM KIẾM: '{search_t}' (Sẵn sàng dán vào analysis_stv, caotruyen...)")
        self.lbl_copy_status.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: bold;")

    def _get_translated_or_title(self) -> str:
        return (self.txt_translated_title.text() or "").strip() or (self.txt_title.text() or "").strip()

    def _on_crawl_stv_clicked(self):
        raw_src = (self.txt_source.text() or "").strip()
        orig = (self.txt_origin.text() or "").strip()
        stv_url = normalize_stv_url(raw_src) if raw_src else convert_cn_url_to_stv_url(orig)
        if not stv_url:
            show_warning_box(
                self, "Chưa Có Link STV",
                "Truyện này chưa có Link SangTacViet (hoặc Link Gốc hỗ trợ).\n"
                "Vui lòng nhập Link STV hoặc bấm '🌐 Lấy STV' trước."
            )
            return

        QApplication.clipboard().setText(stv_url)
        story_title = self._get_translated_or_title()

        if os.environ.get("AUDIOYT_HOSTED") == "1":
            print(
                f"CMD_OPEN_STV_URL:{json.dumps({'url': stv_url, 'title': story_title}, ensure_ascii=False)}",
                flush=True,
            )
            self.lbl_copy_status.setText(f"⚡ Đã gửi link sang tab Cào STV: {stv_url}")
            self.lbl_copy_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")
            return

        try:
            from toolcaotruyenSTV import TruyenScraperApp as CaoTruyenSTVApp
            win = CaoTruyenSTVApp()
            win.show()
            if hasattr(win, "url_entry"):
                win.url_entry.setText(stv_url)
            if hasattr(win, "novel_name_entry") and story_title:
                win.novel_name_entry.setText(story_title)
            if not hasattr(self, "_opened_tool_windows"):
                self._opened_tool_windows = []
            self._opened_tool_windows.append(win)
            self.lbl_copy_status.setText(f"⚡ Đã mở Cào STV và dán link: {stv_url}")
            self.lbl_copy_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")
        except Exception as e:
            show_warning_box(self, "Lỗi Mở Cào STV", f"Không thể mở tool Cào STV:\n{e}")

    def _send_translated_title_to_tool(self, tab_id: str, title: str, app_class_name: str, tool_label: str):
        search_name = self._get_translated_or_title()
        if not search_name:
            show_warning_box(self, "Thiếu Tên Truyện", "Vui lòng nhập Tên Dịch (hoặc Tên HV) trước khi chuyển sang tool khác!")
            return

        QApplication.clipboard().setText(search_name)

        if os.environ.get("AUDIOYT_HOSTED") == "1":
            print(
                f"CMD_OPEN_TOOL_SEARCH:{json.dumps({'tab_id': tab_id, 'title': title, 'app_class_name': app_class_name, 'search_text': search_name}, ensure_ascii=False)}",
                flush=True,
            )
            self.lbl_copy_status.setText(f"⚡ Đã truyền '{search_name}' sang {tool_label}!")
            self.lbl_copy_status.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: bold;")
            return

        try:
            import importlib
            from AudioYT import TOOL_CONFIGS
            mod_name, cls_name, _ = TOOL_CONFIGS[app_class_name]
            cls = getattr(importlib.import_module(mod_name), cls_name)
            win = cls()
            win.show()
            if hasattr(win, "apply_search_text"):
                win.apply_search_text(search_name)
            if not hasattr(self, "_opened_tool_windows"):
                self._opened_tool_windows = []
            self._opened_tool_windows.append(win)
            self.lbl_copy_status.setText(f"⚡ Đã mở {tool_label} và điền '{search_name}'!")
            self.lbl_copy_status.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: bold;")
        except Exception as e:
            show_warning_box(self, f"Lỗi Mở {tool_label}", f"Không thể mở {tool_label}:\n{e}")


    def load_story(self, story: dict):
        """Nạp dữ liệu truyện vào form hiển thị, tự động bổ sung từ bộ đệm STV nếu thiếu"""
        self._autosave_timer.stop()
        self._is_loading = True
        try:
            self.story = story
            self.lbl_autosave_status.setText("")
            
            # 1. Tự động kiểm tra và đồng bộ từ STV cache nếu story đang thiếu các thông tin quan trọng
            raw_source = story.get('source_link', '')
            norm_source = normalize_stv_url(raw_source) if raw_source else ''
            raw_title = story.get('title', '')
            
            cache = load_stv_cache()
            cached_info = cache.get(norm_source) or cache.get(raw_source) or cache.get(raw_title)
            auto_filled_from_cache = False
            if cached_info:
                if cached_info.get('hanviet_title'):
                    if story.get('title') == cached_info.get('translated_title') or not story.get('title'):
                        story['title'] = cached_info['hanviet_title']
                        if not story.get('translated_title'):
                            story['translated_title'] = cached_info.get('translated_title', '')
                        auto_filled_from_cache = True
                if cached_info.get('translated_title') and not story.get('translated_title'):
                    story['translated_title'] = cached_info['translated_title']
                    auto_filled_from_cache = True
                if not story.get('author') and cached_info.get('author'):
                    story['author'] = cached_info['author']
                    auto_filled_from_cache = True
                if not story.get('cn_title') and cached_info.get('cn_title'):
                    story['cn_title'] = cached_info['cn_title']
                    auto_filled_from_cache = True
                if not story.get('category') and cached_info.get('category'):
                    story['category'] = cached_info['category']
                    auto_filled_from_cache = True
                if (not story.get('description') or story.get('description', '').endswith('...')) and cached_info.get('description'):
                    story['description'] = cached_info['description']
                    auto_filled_from_cache = True
                if not story.get('origin_link') and cached_info.get('origin_link'):
                    story['origin_link'] = cached_info['origin_link']
                    auto_filled_from_cache = True
                if not story.get('source_link') and cached_info.get('source_link'):
                    story['source_link'] = cached_info['source_link']
                    auto_filled_from_cache = True
                if story.get('status') in ['Chưa rõ', ''] and cached_info.get('status'):
                    story['status'] = cached_info['status']
                    auto_filled_from_cache = True

            self.txt_title.setText(story.get('title', ''))
            self.txt_translated_title.setText(story.get('translated_title', ''))
            self.txt_upload_title.setText(story.get('upload_title', ''))
            self.txt_author.setText(story.get('author', ''))
            self.txt_cn_title.setText(story.get('cn_title', ''))
            self.txt_category.setText(story.get('category', ''))
            
            curr_src = story.get('source_link', '')
            self.txt_source.setText(normalize_stv_url(curr_src) if curr_src else '')
            self.txt_origin.setText(story.get('origin_link', ''))
            self.txt_desc.setPlainText(story.get('description', ''))

            curr_st = story.get('status', 'Chưa rõ')
            idx = self.combo_status.findText(curr_st)
            if idx >= 0:
                self.combo_status.setCurrentIndex(idx)
            else:
                self.combo_status.setCurrentIndex(3)

            if story.get('is_dropped'):
                self.combo_publish.setCurrentIndex(2)
            elif story.get('is_published'):
                self.combo_publish.setCurrentIndex(1)
            else:
                self.combo_publish.setCurrentIndex(0)

            pl_title_default = story.get('playlist_title', '')
            if not pl_title_default:
                pl_title_default = build_playlist_title(story)
            self.txt_playlist_title.setText(pl_title_default)

            self.txt_playlist.setText(story.get('playlist_link', ''))
            self.txt_folder.setText(story.get('folder', ''))

            self._refresh_header_labels()

            if auto_filled_from_cache:
                self.lbl_copy_status.setText("⚡ Đã tự động điền đầy đủ dữ liệu từ bộ đệm STV!")
                self.lbl_copy_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")
            else:
                self.lbl_copy_status.setText("")
            self.update_previews()
        finally:
            self._is_loading = False

    def build_current_story_dict(self):
        return {
            'title': self.txt_title.text().strip(),
            'translated_title': self.txt_translated_title.text().strip(),
            'upload_title': self.txt_upload_title.text().strip(),
            'cn_title': self.txt_cn_title.text().strip(),
            'author': self.txt_author.text().strip(),
            'category': self.txt_category.text().strip(),
            'description': self.txt_desc.toPlainText().strip(),
            'source_link': self.txt_source.text().strip(),
            'origin_link': self.txt_origin.text().strip(),
            'playlist_title': self.txt_playlist_title.text().strip(),
            'playlist_link': self.txt_playlist.text().strip(),
            'status': self.combo_status.currentText(),
            'folder': self.txt_folder.text().strip()
        }

    def on_status_or_title_changed(self):
        curr_pl = self.txt_playlist_title.text().strip()
        if not curr_pl or ' | ' in curr_pl:
            st = self.combo_status.currentText().strip()
            trans_t = self.txt_translated_title.text().strip()
            t = trans_t if trans_t else self.txt_title.text().strip()
            self.txt_playlist_title.setText(f"{st} | {t}")
        self.update_previews()

    def copy_playlist_title(self):
        val = self.txt_playlist_title.text().strip()
        if not val:
            val = f"{self.combo_status.currentText()} | {self.txt_title.text().strip()}"
        QApplication.clipboard().setText(val)
        self.lbl_copy_status.setText(f"✅ Đã copy TÊN DANH SÁCH PHÁT: '{val}' vào Clipboard!")
        self.lbl_copy_status.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: bold;")

    def _get_chapter_prefix(self, story_dict: dict) -> str:
        """Đọc Chương 1 từ file kịch bản để chèn lên đầu Prompt AI (nếu checkbox được tích)."""
        if not self.chk_include_chapter.isChecked():
            return ""
        chapter_text = read_first_chapter(story_dict)
        if chapter_text:
            return f"{chapter_text}\n--------------------\n"
        return ""

    def _on_chapter_toggle(self, state):
        """Callback khi người dùng tích / bỏ tích checkbox Chương 1."""
        st = self.build_current_story_dict()
        if state == 2:  # Qt.CheckState.Checked
            chapter_text = read_first_chapter(st)
            if chapter_text:
                chars = len(chapter_text)
                self.lbl_chapter_status.setText(f"✅ Đọc được Chương 1 ({chars} ký tự)")
                self.lbl_chapter_status.setStyleSheet("color: #34d399; font-size: 10px;")
            else:
                self.lbl_chapter_status.setText("⚠️ Không tìm thấy file kịch bản .txt")
                self.lbl_chapter_status.setStyleSheet("color: #f59e0b; font-size: 10px;")
        else:
            self.lbl_chapter_status.setText("")
        self._rebuild_prompt_previews(st)

    def _rebuild_prompt_previews(self, st: dict):
        """Tái tạo nội dung tab Prompt AI.
        Chương 1 chỉ được chèn vào Prompt Tạo Ảnh Bìa, KHÔNG chèn vào Prompt Dịch Tên."""
        prefix = self._get_chapter_prefix(st)
        self.preview_prompt_title.setPlainText(build_prompt_translate_title(st))   # không prefix
        self.preview_prompt_cover.setPlainText(prefix + build_prompt_cover_image(st))  # có prefix

    def update_previews(self):
        st = self.build_current_story_dict()
        self.preview_video.setPlainText(build_video_description(st))
        self.preview_playlist.setPlainText(build_playlist_description(st))
        self._rebuild_prompt_previews(st)

    def reset_prompt_previews(self):
        st = self.build_current_story_dict()
        self._rebuild_prompt_previews(st)
        self.lbl_copy_status.setText("🔄 Đã tạo lại cả 2 Prompt AI theo thông tin truyện hiện tại!")
        self.lbl_copy_status.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: bold;")

    def _copy_preview_tab(self, tab_idx: int, editor: QTextEdit, fallback_builder, status_msg: str, color: str,
                          use_chapter_prefix: bool = False):
        txt = editor.toPlainText().strip()
        if not txt:
            st = self.build_current_story_dict()
            prefix = self._get_chapter_prefix(st) if use_chapter_prefix else ""
            txt = prefix + fallback_builder(st)
        QApplication.clipboard().setText(txt)
        if not self.tabs_preview.isHidden():
            self.tabs_preview.setCurrentIndex(tab_idx)
        self.lbl_copy_status.setText(status_msg)
        self.lbl_copy_status.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: bold;")

    def copy_video_desc(self):
        self._copy_preview_tab(
            0, self.preview_video, build_video_description,
            "✅ Đã sao chép MÔ TẢ VIDEO YOUTUBE vào Clipboard!", "#34d399"
        )

    def copy_playlist_desc(self):
        self._copy_preview_tab(
            1, self.preview_playlist, build_playlist_description,
            "✅ Đã sao chép MÔ TẢ PLAYLIST (PHÂN TÍCH REA) vào Clipboard!", "#a78bfa"
        )

    def copy_prompt_translate_title(self):
        self._copy_preview_tab(
            2, self.preview_prompt_title, build_prompt_translate_title,
            "🤖 Đã sao chép PROMPT AI DỊCH TÊN TRUYỆN vào Clipboard!", "#60a5fa"
        )

    def copy_prompt_cover_image(self):
        self._copy_preview_tab(
            3, self.preview_prompt_cover, build_prompt_cover_image,
            "🎨 Đã sao chép PROMPT AI TẠO ẢNH BÌA (16:9) vào Clipboard!", "#f472b6",
            use_chapter_prefix=True
        )

    def fetch_stv_data(self):
        """Kết nối SangTacViet cào dữ liệu và tự động điền form"""
        url = self.txt_source.text().strip()
        title = self.txt_title.text().strip()
        if not url and not title:
            show_warning_box(self, "Thiếu Thông Tin", "Vui lòng nhập Link Nguồn STV hoặc Tên Truyện để lấy dữ liệu!")
            return

        self.btn_fetch_stv.setEnabled(False)
        self.btn_fetch_stv.setText("⏳ Đang lấy...")
        self.lbl_copy_status.setText("⏳ Đang kết nối máy chủ SangTacViet...")
        self.lbl_copy_status.setStyleSheet("color: #38bdf8; font-size: 11px;")

        self._fetch_thread = SingleSTVFetchThread(self.story, parent=self, override_url=url, override_title=title)
        self._fetch_thread.finished.connect(self._on_fetch_stv_success)
        self._fetch_thread.failed.connect(self._on_fetch_stv_failed)
        self._fetch_thread.start()

    def _on_fetch_stv_success(self, info, story):
        self.btn_fetch_stv.setEnabled(True)
        self.btn_fetch_stv.setText("🌐 Lấy Dữ Liệu STV")

        if info.get('hanviet_title'):
            self.txt_title.setText(info['hanviet_title'])
        elif info.get('title') and not self.txt_title.text().strip():
            self.txt_title.setText(info['title'])

        if info.get('translated_title'):
            self.txt_translated_title.setText(info['translated_title'])

        if info.get('author'):
            self.txt_author.setText(info['author'])
        if info.get('cn_title'):
            self.txt_cn_title.setText(info['cn_title'])
        if info.get('category'):
            self.txt_category.setText(info['category'])
        if info.get('description'):
            self.txt_desc.setPlainText(info['description'])
        if info.get('source_link') and not self.txt_source.text().strip():
            self.txt_source.setText(info['source_link'])
        if info.get('origin_link'):
            self.txt_origin.setText(info['origin_link'])
        if info.get('status'):
            idx = self.combo_status.findText(info['status'])
            if idx >= 0:
                self.combo_status.setCurrentIndex(idx)

        self.update_previews()
        self.lbl_copy_status.setText("✅ Đã điền đầy đủ dữ liệu từ SangTacViet thành công!")
        self.lbl_copy_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")

    def _on_fetch_stv_failed(self, story, err_msg):
        self.btn_fetch_stv.setEnabled(True)
        self.btn_fetch_stv.setText("🌐 Lấy Dữ Liệu STV")
        self.lbl_copy_status.setText(f"❌ Không tìm thấy: {err_msg}")
        self.lbl_copy_status.setStyleSheet("color: #f87171; font-size: 11px;")
        show_warning_box(self, "Không Tìm Thấy STV", f"{err_msg}")

    def on_delete_clicked(self):
        if show_confirm_box(
            self, "Xác Nhận Xóa Truyện",
            f"Bạn có chắc muốn XÓA THẲNG bộ truyện '{self.story.get('title')}'?\n\n"
            f"⚠️ Thao tác này sẽ xóa thư mục truyện trong thư mục gốc trên ổ đĩa\n"
            f"và gỡ khỏi danh sách quản lý (nếu cào lại và quét ổ đĩa sẽ cập nhật lại).",
            default_yes=False
        ):
            self.deleted.emit(self.story)

    def on_cancel_clicked(self):
        if self.chk_autosave.isChecked() and self._autosave_timer.isActive():
            self._autosave_timer.stop()
            self._perform_autosave()
        self.cancelled.emit()

    def on_source_changed(self):
        src = self.txt_source.text().strip()
        if src:
            norm = normalize_stv_url(src)
            if norm != src:
                self.txt_source.setText(norm)
            if not self.txt_origin.text().strip():
                auto_orig = extract_origin_from_url(norm)
                if auto_orig:
                    self.txt_origin.setText(auto_orig)
        self.update_previews()

    def on_origin_changed(self):
        orig = self.txt_origin.text().strip()
        if orig:
            clean = extract_origin_from_url(orig)
            if clean and clean != orig:
                self.txt_origin.setText(clean)
        self.update_previews()

    def auto_detect_origin(self):
        """Tự động trích xuất Link Gốc từ link STV hoặc mô tả Video trên YouTube"""
        src = self.txt_source.text().strip()
        if src:
            orig = extract_origin_from_url(src)
            if orig:
                self.txt_origin.setText(orig)
                self.update_previews()
                show_info_box(self, "Thành Công", f"Đã tìm thấy link gốc từ nguồn STV:\n{orig}")
                return

        pl = self.txt_playlist.text().strip()
        if pl and 'youtube.com' in pl:
            m = re.search(r'list=([a-zA-Z0-9_-]+)', pl)
            pl_id = m.group(1) if m else None

            try:
                pass
            except ImportError:
                pass

            found_origin = None
            for v_path in [YT_VIDEO_DATA_FILE, os.path.join(CAIDATAUDIO_DIR, "yt_video_data.json")]:
                if os.path.exists(v_path):
                    try:
                        import json
                        with open(v_path, 'r', encoding='utf-8') as f:
                            v_data = json.load(f)
                        for vk, vv in v_data.items():
                            if pl_id and (pl_id in vk or pl_id in vv.get('description', '')):
                                cached_orig = vv.get('parsed_origin') or vv.get('parsed_source')
                                if cached_orig:
                                    found_origin = cached_orig
                                    break
                                v_desc = vv.get('description', '')
                                m_src = re.search(r'🎨\s*NGUỒN\s*:\s*(?:\r?\n)?(?:[•→\-–—\s]*\[?\s*)?(https?://[^\s\]\)\r\n]+)', v_desc, re.I)
                                if m_src:
                                    raw_u = m_src.group(1).strip().rstrip(']').rstrip(')')
                                    found_origin = extract_origin_from_url(raw_u) or raw_u
                                    break
                    except Exception:
                        pass
                if found_origin:
                    break

            if found_origin:
                self.txt_origin.setText(found_origin)
                self.update_previews()
                show_info_box(self, "Thành Công", f"Đã tìm thấy link gốc từ mô tả YouTube:\n{found_origin}")
                return

        show_info_box(
            self, "Chưa Tìm Thấy",
            "Không tìm thấy link gốc tự động trong nguồn STV hoặc mô tả YouTube.\n"
            "Bạn có thể dán thủ công link truyện gốc (Fanqienovel, Sfacg, ...) vào ô này."
        )

    def open_source_url(self):
        url = self.txt_source.text().strip()
        if url:
            if not url.startswith('http'):
                url = normalize_stv_url(url)
            webbrowser.open(url)
        else:
            show_info_box(self, "Thông Báo", "Chưa có Link Nguồn SangTacViet để mở!")

    def open_origin_url(self):
        url = self.txt_origin.text().strip()
        if url:
            webbrowser.open(url)
        else:
            show_info_box(self, "Thông Báo", "Chưa có Link Truyện Gốc Trung Quốc để mở!")

    def open_yt_url(self):
        url = self.txt_playlist.text().strip()
        if url and url.startswith('http'):
            webbrowser.open(url)
        else:
            show_info_box(self, "Thông Báo", "Chưa có Playlist YouTube để mở!")

    def open_local_folder(self):
        folder_name = self.txt_folder.text().strip()
        base_dir = APP_CONFIG.get("base_audio_dir", "")
        if folder_name and base_dir:
            full_path = os.path.join(base_dir, folder_name)
            if os.path.exists(full_path):
                os.startfile(full_path)
                return
        show_warning_box(self, "Không Tìm Thấy", f"Không tìm thấy thư mục trên máy:\n{folder_name}")

    def _refresh_header_labels(self):
        t_title = self.story.get('translated_title') or self.story.get('title', 'Chưa đặt tên')
        self.lbl_header_title.setText(f"✏️ CHỈNH SỬA: {t_title[:45]}...")
        pub_tag = "✅ ĐÃ ĐĂNG" if self.story.get('is_published') else ("🚫 BỎ ĐĂNG" if self.story.get('is_dropped') else "⏳ CHƯA LÀM")
        self.lbl_header_badge.setText(f"[{pub_tag}]")

    def _on_autosave_toggled(self, checked: bool):
        APP_CONFIG["auto_save_edit"] = bool(checked)
        save_config(APP_CONFIG)
        if checked:
            self.lbl_autosave_status.setText("⚡ Tự động lưu: BẬT")
            self.lbl_autosave_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")
            if self.story:
                self._schedule_autosave()
        else:
            self._autosave_timer.stop()
            self.lbl_autosave_status.setText("Tự động lưu: TẮT")
            self.lbl_autosave_status.setStyleSheet("color: #94a3b8; font-size: 11px;")

    def _schedule_autosave(self, *args):
        """Lên lịch tự động lưu sau 800ms ngừng nhập liệu."""
        if self._is_loading or not self.chk_autosave.isChecked() or not self.story:
            return
        self.lbl_autosave_status.setText("⏳ Đang nhập...")
        self.lbl_autosave_status.setStyleSheet("color: #f59e0b; font-size: 11px;")
        self._autosave_timer.start()

    def _apply_form_to_story(self):
        """Ghi toàn bộ giá trị từ form hiện tại vào dict self.story."""
        self.story['title'] = self.txt_title.text().strip()
        self.story['translated_title'] = self.txt_translated_title.text().strip()
        self.story['upload_title'] = self.txt_upload_title.text().strip()
        self.story['author'] = self.txt_author.text().strip()
        self.story['cn_title'] = self.txt_cn_title.text().strip()
        self.story['category'] = self.txt_category.text().strip()
        self.story['description'] = self.txt_desc.toPlainText().strip()

        src = self.txt_source.text().strip()
        if src:
            src = normalize_stv_url(src)
        self.story['source_link'] = src

        orig = self.txt_origin.text().strip()
        if orig:
            cleaned_orig = extract_origin_from_url(orig)
            self.story['origin_link'] = cleaned_orig if cleaned_orig else orig
        else:
            self.story['origin_link'] = ""

        self.story['status'] = self.combo_status.currentText()

        pub_idx = self.combo_publish.currentIndex()
        if pub_idx == 0:
            self.story['is_published'] = False
            self.story['is_dropped'] = False
        elif pub_idx == 1:
            self.story['is_published'] = True
            self.story['is_dropped'] = False
            if not self.story.get('channel') or self.story.get('channel') == 'Chưa đăng':
                self.story['channel'] = 'Đã đăng'
        elif pub_idx == 2:
            self.story['is_published'] = False
            self.story['is_dropped'] = True

        self.story['playlist_title'] = self.txt_playlist_title.text().strip()
        pl = self.txt_playlist.text().strip()
        self.story['playlist_link'] = pl
        if pl and not self.story.get('is_dropped'):
            self.story['is_published'] = True
            if not self.story.get('channel') or self.story.get('channel') == 'Chưa đăng':
                self.story['channel'] = 'Đã đăng'
            if self.combo_publish.currentIndex() == 0:
                prev_loading = self._is_loading
                self._is_loading = True
                try:
                    self.combo_publish.setCurrentIndex(1)
                finally:
                    self._is_loading = prev_loading

        self._refresh_header_labels()

    def _perform_autosave(self):
        if self._is_loading or not self.chk_autosave.isChecked() or not self.story:
            return
        self._apply_form_to_story()
        now_str = time.strftime("%H:%M:%S")
        self.lbl_autosave_status.setText(f"⚡ Tự động lưu lúc {now_str}")
        self.lbl_autosave_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")
        self.auto_saved.emit(self.story)

    def save_data(self):
        self._autosave_timer.stop()
        self._apply_form_to_story()
        now_str = time.strftime("%H:%M:%S")
        self.lbl_autosave_status.setText(f"✓ Đã lưu lúc {now_str}")
        self.lbl_autosave_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")
        self.lbl_copy_status.setText(f"💾 Đã lưu thay đổi lúc {now_str} (giữ nguyên trang sửa)")
        self.lbl_copy_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")
        self.saved.emit(self.story)


class EditStoryDialog(QDialog):
    """
    Lớp bọc tương thích ngược (Backwards compatibility)
    Cho phép gọi EditStoryDialog như một dialog nếu cần
    """
    def __init__(self, story, parent=None):
        super().__init__(parent)
        self.story = story
        self.story_deleted = False
        self.setWindowTitle("Chỉnh Sửa Thông Tin Truyện & Mô Tả Đăng Video")
        self.resize(850, 820)
        self.setMinimumSize(750, 700)

        dlg_layout = QVBoxLayout(self)
        dlg_layout.setContentsMargins(0, 0, 0, 0)

        self.edit_widget = EditStoryWidget(story, parent=self)
        self.edit_widget.saved.connect(self._on_saved)
        self.edit_widget.cancelled.connect(self.reject)
        self.edit_widget.deleted.connect(self._on_deleted)
        dlg_layout.addWidget(self.edit_widget)

    def _on_saved(self, story):
        self.accept()

    def _on_deleted(self, story):
        self.story_deleted = True
        self.accept()


# =====================================================================
# MODULE: giaodien/cuasochinh.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Cửa sổ chính QuanLyTruyenApp (Main Window)
Tự động quét kịch bản, ưu tiên trạng thái thư mục, lấy link truyện gốc,
đối soát trực quan với YouTube để không bỏ sót bộ nào.
AudioYT Workspace
"""
import os
import json
import shutil
import threading
import webbrowser
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QComboBox, QMessageBox, QProgressBar, QMenu, QApplication, QDialog,
    QButtonGroup, QStackedWidget, QFileDialog
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QCursor

try:
    pass
except ImportError:
    # Fallback nếu chạy độc lập mà chưa nạp core
    def show_info_box(parent, title, text, detail=""):
        return QMessageBox.information(parent, title, text)
    def show_warning_box(parent, title, text, detail=""):
        return QMessageBox.warning(parent, title, text)
    def show_error_box(parent, title, text, detail=""):
        return QMessageBox.critical(parent, title, text)
    def show_confirm_box(parent, title, text, detail="", default_yes=True):
        res = QMessageBox.question(
            parent, title, text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes if default_yes else QMessageBox.StandardButton.No
        )
        return res == QMessageBox.StandardButton.Yes

try:
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass
except ImportError:
    pass
    from xuly_du_lieu.bo_loc_truyen import filter_stories, index_all_stories, merge_scanned_with_existing
    from xuly_du_lieu.xuat_excel import (
        export_excel_and_csv, load_portable_data_file, merge_imported_stories
    )
    from xuly_du_lieu.stv_fetcher import (
        get_novel_info_stv, load_stv_cache, save_stv_cache, normalize_stv_url, convert_cn_url_to_stv_url
    )
    from xuly_du_lieu.mota_generator import (
        build_video_description, build_playlist_description, build_playlist_title,
        get_clean_search_title, build_prompt_translate_title, build_prompt_cover_image
    )
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass
    pass

class QuanLyTruyenApp(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.stories = []
        self.filtered_stories = []
        self.init_ui()
        self.load_data()

    def init_ui(self):
        self.setWindowTitle("Quản Lý & Kiểm Soát Kịch Bản Truyện Audio (Story Manager Pro)")
        self.resize(1380, 840)
        self.setStyleSheet(get_quanlytruyen_qss())

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.view_stack = QStackedWidget(self)
        root_layout.addWidget(self.view_stack)

        # ---------------- LỚP DƯỚI (PAGE 0): BẢNG DANH SÁCH TRUYỆN ----------------
        self.page_list = QWidget()
        main_layout = QVBoxLayout(self.page_list)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # 1. TOP HEADER & METRIC CARDS (Bấm vào thẻ để lọc nhanh)
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(12)

        self.card_total = create_metric_card("📚 TỔNG TRUYỆN TRÊN MÁY", "0", "#38bdf8")
        self.card_total.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_total.setToolTip("Click để xem toàn bộ danh sách truyện")
        self.card_total.mousePressEvent = lambda e: self.set_quick_filter(0)
        cards_layout.addWidget(self.card_total)

        self.card_published = create_metric_card("✅ ĐÃ ĐĂNG YOUTUBE", "0", "#34d399")
        self.card_published.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_published.setToolTip("Click để lọc các truyện ĐÃ ĐĂNG lên YouTube")
        self.card_published.mousePressEvent = lambda e: self.set_quick_filter(2)
        cards_layout.addWidget(self.card_published)

        self.card_pending = create_metric_card("⏳ CHƯA LÀM (CẦN LÀM)", "0", "#f59e0b")
        self.card_pending.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_pending.setToolTip("Click để lọc ngay các truyện CHƯA ĐĂNG để làm video khỏi sót")
        self.card_pending.mousePressEvent = lambda e: self.set_quick_filter(1)
        cards_layout.addWidget(self.card_pending)

        self.card_dropped = create_metric_card("🚫 BỎ KHÔNG ĐĂNG", "0", "#94a3b8")
        self.card_dropped.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_dropped.setToolTip("Click để lọc các truyện BỎ KHÔNG ĐĂNG video")
        self.card_dropped.mousePressEvent = lambda e: self.set_quick_filter(3)
        cards_layout.addWidget(self.card_dropped)

        self.card_planned = create_metric_card("📝 CHUẨN BỊ CÀO", "0", "#60a5fa")
        self.card_planned.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_planned.setToolTip("Click để lọc danh sách truyện Chuẩn Bị Cào (chưa có thư mục)")
        self.card_planned.mousePressEvent = lambda e: self.set_quick_filter(4)
        cards_layout.addWidget(self.card_planned)

        self.card_audio_cleanable = create_metric_card("🧹 AUDIO ĐÃ ĐĂNG YT", "0", "#fb923c")
        self.card_audio_cleanable.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_audio_cleanable.setToolTip("Click để lọc các truyện còn file audio nhưng đã đăng/bỏ đăng YouTube (có thể xóa dọn bộ nhớ)")
        self.card_audio_cleanable.mousePressEvent = lambda e: self.set_quick_filter(6)
        cards_layout.addWidget(self.card_audio_cleanable)

        self.channel_cards = []
        self.channel_cards_layout = QHBoxLayout()
        self.channel_cards_layout.setSpacing(12)
        cards_layout.addLayout(self.channel_cards_layout)

        main_layout.addLayout(cards_layout)

        # 2. QUICK FILTER BAR (4 nút: Tất cả | Chưa làm | Đã đăng | Bỏ không đăng)
        quick_bar = QHBoxLayout()
        quick_bar.setSpacing(10)

        lbl_quick = QLabel("⚡ LỌC NHANH:")
        lbl_quick.setStyleSheet("color: #94a3b8; font-weight: bold;")
        quick_bar.addWidget(lbl_quick)

        self.btn_quick_all = QPushButton("📚 Tất Cả Truyện")
        self.btn_quick_all.setObjectName("BtnQuickAll")
        self.btn_quick_all.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_quick_all.clicked.connect(lambda: self.set_quick_filter(0))
        quick_bar.addWidget(self.btn_quick_all)

        self.btn_quick_pending = QPushButton("⏳ CHƯA LÀM (CHƯA ĐĂNG YT) 🔥")
        self.btn_quick_pending.setObjectName("BtnQuickPending")
        self.btn_quick_pending.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_quick_pending.setToolTip("Lọc nhanh toàn bộ những truyện chưa có trên YouTube để làm video khỏi sót")
        self.btn_quick_pending.clicked.connect(lambda: self.set_quick_filter(1))
        quick_bar.addWidget(self.btn_quick_pending)

        self.btn_quick_done = QPushButton("✅ ĐÃ ĐĂNG YOUTUBE")
        self.btn_quick_done.setObjectName("BtnQuickDone")
        self.btn_quick_done.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_quick_done.clicked.connect(lambda: self.set_quick_filter(2))
        quick_bar.addWidget(self.btn_quick_done)

        self.btn_quick_dropped = QPushButton("🚫 BỎ KHÔNG ĐĂNG")
        self.btn_quick_dropped.setObjectName("BtnQuickDropped")
        self.btn_quick_dropped.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_quick_dropped.setToolTip("Lọc danh sách các truyện bạn đã đánh dấu bỏ không làm video")
        self.btn_quick_dropped.clicked.connect(lambda: self.set_quick_filter(3))
        quick_bar.addWidget(self.btn_quick_dropped)

        self.btn_quick_planned = QPushButton("📝 CHUẨN BỊ CÀO")
        self.btn_quick_planned.setObjectName("BtnQuickPlanned")
        self.btn_quick_planned.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_quick_planned.setToolTip("Lọc danh sách truyện chuẩn bị cào (nhập từ link, chưa có thư mục)")
        self.btn_quick_planned.clicked.connect(lambda: self.set_quick_filter(4))
        quick_bar.addWidget(self.btn_quick_planned)

        self.btn_quick_audio = QPushButton("🧹 Có Audio (0)")
        self.btn_quick_audio.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_quick_audio.setToolTip("Lọc các truyện đang còn file audio đã xuất trên ổ đĩa")
        self.btn_quick_audio.clicked.connect(lambda: self.set_quick_filter(5))
        quick_bar.addWidget(self.btn_quick_audio)

        quick_bar.addStretch()

        self.btn_add_planned = QPushButton("➕ Chuẩn Bị Cào (Link)")
        self.btn_add_planned.setToolTip("Nhập link truyện để lấy thông tin và đưa vào danh sách Chuẩn Bị Cào")
        self.btn_add_planned.setStyleSheet("""
            QPushButton {
                background-color: #1d4ed8;
                border: 1px solid #60a5fa;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #1e40af;
            }
        """)
        self.btn_add_planned.clicked.connect(self.open_add_planned_dialog)
        quick_bar.addWidget(self.btn_add_planned)

        self.btn_audio_cleanup = QPushButton("🧹 Dọn Audio Đã Đăng YT")
        self.btn_audio_cleanup.setToolTip("Đối chiếu lịch sử xuất (luu_tru.txt) với số tập trên kênh YouTube và xóa audio đã đăng")
        self.btn_audio_cleanup.setStyleSheet("""
            QPushButton {
                background-color: #b45309;
                border: 1px solid #f59e0b;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #d97706;
            }
        """)
        self.btn_audio_cleanup.clicked.connect(lambda: self.clean_audio_for_selected_stories(clean_all=False, scan_all_published=True))
        quick_bar.addWidget(self.btn_audio_cleanup)

        self.btn_find_missing_links = QPushButton("🔍 Tự Động Lấy Link Gốc & Info STV")
        self.btn_find_missing_links.setObjectName("BtnSTV")
        self.btn_find_missing_links.setToolTip("Quét tìm trên SangTacViet và lấy link truyện gốc cho các bộ còn thiếu")
        self.btn_find_missing_links.clicked.connect(self.start_sync_stv)
        quick_bar.addWidget(self.btn_find_missing_links)

        main_layout.addLayout(quick_bar)

        # 3. FILTER & ACTION TOOLBAR
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Tìm theo tên truyện, tác giả, tiếng Trung, link nguồn, thư mục...")
        self.search_timer = QTimer(self)
        self.search_timer.setSingleShot(True)
        self.search_timer.setInterval(120)  # Debounce 120ms chống giật lag khi gõ phím nhanh
        self.search_timer.timeout.connect(self.apply_filter)
        self.search_input.textChanged.connect(lambda: self.search_timer.start())
        self.search_input.returnPressed.connect(self.apply_filter)
        toolbar.addWidget(self.search_input, stretch=3)

        self.combo_yt_status = QComboBox()
        self.combo_yt_status.addItems([
            "Tất cả trạng thái",
            "Chỉ truyện CHƯA ĐĂNG (Cần làm)",
            "Đã đăng YouTube",
            "BỎ KHÔNG ĐĂNG",
            "📝 Chuẩn bị cào",
            "🧹 Có audio đã xuất",
            "✅ Audio đã đăng YT (Dọn được)",
        ])
        self.combo_yt_status.currentIndexChanged.connect(self.apply_filter)
        toolbar.addWidget(self.combo_yt_status, stretch=1)

        self.combo_channel = QComboBox()
        self.combo_channel.currentIndexChanged.connect(self.apply_filter)
        toolbar.addWidget(self.combo_channel, stretch=1)

        self.combo_story_status = QComboBox()
        self.combo_story_status.addItems(["Tất cả tiến độ", "Hoàn thành", "Đang ra", "Tạm ngưng", "Chưa rõ"])
        self.combo_story_status.currentIndexChanged.connect(self.apply_filter)
        toolbar.addWidget(self.combo_story_status, stretch=1)

        self.btn_sync_yt = QPushButton("🔄 Đồng Bộ YT")
        self.btn_sync_yt.setObjectName("BtnPrimary")
        self.btn_sync_yt.clicked.connect(self.start_sync_youtube)
        toolbar.addWidget(self.btn_sync_yt)
        self._refresh_channel_ui()

        self.btn_reload_data = QPushButton("🔄 Tải Lại & Cập Nhật Data")
        self.btn_reload_data.setObjectName("BtnReloadData")
        self.btn_reload_data.setToolTip("Nạp lại dữ liệu từ đĩa và tự động đồng bộ tất cả tóm tắt, thể loại từ STV Cache vào dữ liệu")
        self.btn_reload_data.setStyleSheet("""
            QPushButton#BtnReloadData {
                background-color: #0f766e;
                border: 1px solid #14b8a6;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 5px;
            }
            QPushButton#BtnReloadData:hover {
                background-color: #115e59;
            }
        """)
        self.btn_reload_data.clicked.connect(lambda: self.reload_and_sync_all_data(show_msg=True))
        toolbar.addWidget(self.btn_reload_data)

        self.btn_rescan_local = QPushButton("📂 Quét Ổ Đĩa")
        self.btn_rescan_local.setToolTip("Quét lại thư mục KichBanAudio, tự động nhận diện truyện mới & lấy trạng thái từ tên thư mục")
        self.btn_rescan_local.clicked.connect(lambda: self.rescan_local(show_msg=True))
        toolbar.addWidget(self.btn_rescan_local)

        self.btn_export = QPushButton("💾 Xuất Báo Cáo & Data")
        self.btn_export.setObjectName("BtnSuccess")
        self.btn_export.setToolTip("Xuất Excel nhiều tab (.xlsx), CSV và file Data JSON để mang sang máy khác")
        self.btn_export.clicked.connect(self.export_excel)
        toolbar.addWidget(self.btn_export)

        self.btn_import_data = QPushButton("📥 Nhập Data")
        self.btn_import_data.setToolTip("Nhập file Data (.json) hoặc Excel (.xlsx) từ máy khác")
        self.btn_import_data.clicked.connect(self.import_data_from_file)
        toolbar.addWidget(self.btn_import_data)

        self.btn_settings = QPushButton("⚙️ Cài Đặt")
        self.btn_settings.setToolTip("Cấu hình thư mục kịch bản, IP SangTacViet, kênh YouTube")
        self.btn_settings.clicked.connect(self.open_settings)
        toolbar.addWidget(self.btn_settings)

        main_layout.addLayout(toolbar)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #1e1e2d;
                border-radius: 4px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #38bdf8;
                border-radius: 4px;
            }
        """)
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)

        self.lbl_status = QLabel("Sẵn sàng")
        self.lbl_status.setStyleSheet("color: #64748b; font-size: 11px;")
        main_layout.addWidget(self.lbl_status)

        # 4. MAIN TABLE WIDGET
        self.table = BangTruyenWidget()
        self.table.customContextMenuRequested.connect(self.show_context_menu)
        self.table.doubleClicked.connect(self.on_table_double_clicked)
        main_layout.addWidget(self.table)

        # 5. BOTTOM BAR (Chia 2 hàng gọn gàng: Hàng 1 quản lý & mở nhanh, Hàng 2 copy & Prompt AI)
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(8)

        self.btn_edit_direct = QPushButton("✏️ Chỉnh Sửa")
        self.btn_edit_direct.setToolTip("Chỉnh sửa thông tin chi tiết của truyện")
        self.btn_edit_direct.clicked.connect(self.edit_selected_story)
        bottom_bar.addWidget(self.btn_edit_direct)

        self.btn_mark_published = QPushButton("✅ Xác Nhận Đã Đăng")
        self.btn_mark_published.setObjectName("BtnMarkPublished")
        self.btn_mark_published.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_mark_published.setToolTip("Xác nhận bộ truyện đã đăng lên YouTube (chuyển sang trạng thái ĐÃ ĐĂNG)")
        self.btn_mark_published.clicked.connect(self.mark_selected_as_published)
        bottom_bar.addWidget(self.btn_mark_published)

        self.btn_mark_dropped = QPushButton("🚫 Bỏ Không Đăng")
        self.btn_mark_dropped.setObjectName("BtnMarkDropped")
        self.btn_mark_dropped.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_mark_dropped.setToolTip("Đánh dấu truyện bỏ không làm video (loại khỏi danh sách CHƯA LÀM)")
        self.btn_mark_dropped.clicked.connect(self.mark_selected_as_dropped)
        bottom_bar.addWidget(self.btn_mark_dropped)

        self.btn_delete_direct = QPushButton("🗑️ Xóa Truyện")
        self.btn_delete_direct.setObjectName("BtnDeleteDirect")
        self.btn_delete_direct.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_delete_direct.setToolTip("Gỡ bỏ bộ truyện khỏi danh sách quản lý (Phím tắt: Delete)")
        self.btn_delete_direct.clicked.connect(self.delete_selected_story)
        bottom_bar.addWidget(self.btn_delete_direct)

        bottom_bar.addStretch()

        self.btn_crawl_now = QPushButton("⚡ Cào Truyện Này")
        self.btn_crawl_now.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_crawl_now.setToolTip("Mở công cụ Cào Truyện STV và tự động dán link truyện này vào")
        self.btn_crawl_now.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                border: 1px solid #38bdf8;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)
        self.btn_crawl_now.clicked.connect(self.crawl_selected_story)
        bottom_bar.addWidget(self.btn_crawl_now)

        self.btn_open_stv_direct = QPushButton("🌐 Mở Link STV")
        self.btn_open_stv_direct.setToolTip("Mở trang truyện trên SangTacViet trong trình duyệt")
        self.btn_open_stv_direct.clicked.connect(self.open_selected_stv)
        bottom_bar.addWidget(self.btn_open_stv_direct)

        self.btn_open_origin_direct = QPushButton("🇨🇳 Mở Link Gốc TQ")
        self.btn_open_origin_direct.setToolTip("Mở trang truyện gốc Trung Quốc (Fanqie, SFACG, Qidian...) trong trình duyệt")
        self.btn_open_origin_direct.clicked.connect(self.open_selected_origin)
        bottom_bar.addWidget(self.btn_open_origin_direct)

        self.btn_open_folder_direct = QPushButton("📂 Mở Thư Mục Kịch Bản")
        self.btn_open_folder_direct.clicked.connect(self.open_selected_folder)
        bottom_bar.addWidget(self.btn_open_folder_direct)

        self.btn_open_audio_folder_direct = QPushButton("🎵 Mở Thư Mục Audio")
        self.btn_open_audio_folder_direct.setToolTip("Mở thư mục chứa file audio đã xuất của truyện đang chọn (nếu có)")
        self.btn_open_audio_folder_direct.setEnabled(False)
        self.btn_open_audio_folder_direct.clicked.connect(self.open_selected_audio_folder)
        bottom_bar.addWidget(self.btn_open_audio_folder_direct)
        self.table.itemSelectionChanged.connect(self._update_audio_folder_button_state)

        self.btn_open_yt_direct = QPushButton("▶️ Mở YouTube Playlist")
        self.btn_open_yt_direct.clicked.connect(self.open_selected_yt)
        bottom_bar.addWidget(self.btn_open_yt_direct)

        main_layout.addLayout(bottom_bar)

        copy_bar = QHBoxLayout()
        copy_bar.setSpacing(8)

        self.btn_copy_search_direct = QPushButton("🔍 Copy Tên Tìm Kiếm")
        self.btn_copy_search_direct.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_search_direct.setToolTip("Sao chép tên truyện sạch nhất (không dính tiền tố trạng thái) để dán tìm kiếm bên tool khác (analysis_stv, caotruyenSTV, Google...)")
        self.btn_copy_search_direct.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                border: 1px solid #38bdf8;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)
        self.btn_copy_search_direct.clicked.connect(self.copy_selected_search_title)
        copy_bar.addWidget(self.btn_copy_search_direct)

        self.btn_copy_video_direct = QPushButton("📋 Copy Mô Tả Video")
        self.btn_copy_video_direct.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_video_direct.setToolTip("Sao chép nhanh Mô tả Video YouTube chuẩn kênh Shu cho truyện được chọn")
        self.btn_copy_video_direct.setStyleSheet("""
            QPushButton {
                background-color: #065f46;
                border: 1px solid #10b981;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #047857;
            }
        """)
        self.btn_copy_video_direct.clicked.connect(self.copy_selected_video_desc)
        copy_bar.addWidget(self.btn_copy_video_direct)

        self.btn_copy_title_direct = QPushButton("🏷️ Copy Tên Playlist")
        self.btn_copy_title_direct.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_title_direct.setToolTip("Sao chép tên Danh Sách Phát theo chuẩn 'Trạng thái | Tên truyện'")
        self.btn_copy_title_direct.setStyleSheet("""
            QPushButton {
                background-color: #0369a1;
                border: 1px solid #38bdf8;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #0284c7;
            }
        """)
        self.btn_copy_title_direct.clicked.connect(self.copy_selected_playlist_title)
        copy_bar.addWidget(self.btn_copy_title_direct)

        self.btn_copy_pl_direct = QPushButton("📋 Copy Mô Tả Playlist (REA)")
        self.btn_copy_pl_direct.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_pl_direct.setToolTip("Sao chép nhanh Mô tả Playlist & Phân tích đọc truyện REA cho truyện được chọn")
        self.btn_copy_pl_direct.setStyleSheet("""
            QPushButton {
                background-color: #4c1d95;
                border: 1px solid #8b5cf6;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #5b21b6;
            }
        """)
        self.btn_copy_pl_direct.clicked.connect(self.copy_selected_playlist_desc)
        copy_bar.addWidget(self.btn_copy_pl_direct)

        self.btn_copy_prompt_title_direct = QPushButton("🤖 Copy Prompt Dịch Tên")
        self.btn_copy_prompt_title_direct.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_prompt_title_direct.setToolTip("Tạo sẵn Prompt AI điền đủ thông tin để dịch tên truyện làm tiêu đề audio")
        self.btn_copy_prompt_title_direct.setStyleSheet("""
            QPushButton {
                background-color: #1e3a8a;
                border: 1px solid #60a5fa;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #1d4ed8;
            }
        """)
        self.btn_copy_prompt_title_direct.clicked.connect(self.copy_selected_prompt_translate_title)
        copy_bar.addWidget(self.btn_copy_prompt_title_direct)

        self.btn_copy_prompt_cover_direct = QPushButton("🎨 Copy Prompt Tạo Ảnh Bìa")
        self.btn_copy_prompt_cover_direct.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_prompt_cover_direct.setToolTip("Tạo sẵn Prompt AI dựng ảnh bìa Light Novel 16:9 với Tên dịch & Tóm tắt đã điền sẵn")
        self.btn_copy_prompt_cover_direct.setStyleSheet("""
            QPushButton {
                background-color: #831843;
                border: 1px solid #f472b6;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 12px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #9d174d;
            }
        """)
        self.btn_copy_prompt_cover_direct.clicked.connect(self.copy_selected_prompt_cover_image)
        copy_bar.addWidget(self.btn_copy_prompt_cover_direct)

        copy_bar.addStretch()
        main_layout.addLayout(copy_bar)
        self.view_stack.addWidget(self.page_list)

        # ---------------- LỚP TRÊN (PAGE 1): CHỈNH SỬA THÔNG TIN & MÔ TẢ ----------------
        self._edit_dirty = False
        self.page_edit = EditStoryWidget(parent=self)
        self.page_edit.saved.connect(self.on_edit_story_saved)
        self.page_edit.auto_saved.connect(self.on_edit_story_auto_saved)
        self.page_edit.cancelled.connect(self.on_edit_story_cancelled)
        self.page_edit.deleted.connect(self.on_edit_story_deleted)
        self.view_stack.addWidget(self.page_edit)

        # ---------------- LỚP 3 (PAGE 2): THÊM TRUYỆN CHUẨN BỊ CÀO ----------------
        self.page_add_planned = AddPlannedStoryWidget(parent=self)
        self.page_add_planned.stories_added.connect(self._on_planned_stories_added)
        self.page_add_planned.back_requested.connect(lambda: self.view_stack.setCurrentIndex(0))
        self.view_stack.addWidget(self.page_add_planned)

        self.view_stack.setCurrentIndex(0)

    def set_quick_filter(self, mode):
        # mode: 0 = Tất cả, 1 = Chưa làm, 2 = Đã đăng, 3 = Bỏ không đăng
        self.combo_yt_status.setCurrentIndex(mode)
        self.combo_channel.setCurrentIndex(0)
        self.apply_filter()

    def _rebuild_channel_cards(self):
        while self.channel_cards_layout.count():
            item = self.channel_cards_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self.channel_cards = []

        channels = APP_CONFIG.get("channels_sync", [])
        for idx, ch in enumerate(channels):
            name = (ch.get("name") or "").strip()
            if not name:
                continue
            enabled = ch.get("enabled", True)
            color = ch.get("color") or CHANNEL_COLOR_PALETTE[idx % len(CHANNEL_COLOR_PALETTE)]
            title = f"📺 {name}" if enabled else f"⏸️ {name} (Tắt)"
            card_color = color if enabled else "#64748b"
            card = create_metric_card(title, "0", card_color)
            card.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            state_txt = "Đang bật quét" if enabled else "Đang tắt quét"
            card.setToolTip(f"Click để lọc truyện kênh {name}\nTrạng thái: {state_txt}\nLink: {ch.get('url', '')}")
            card.mousePressEvent = lambda e, cname=name: self.filter_by_channel(cname)
            self.channel_cards_layout.addWidget(card)
            self.channel_cards.append((name, card))

    def _refresh_channel_combo(self):
        if not hasattr(self, "combo_channel"):
            return
        current_text = self.combo_channel.currentText()
        seen = set()
        channel_names = []
        for ch in APP_CONFIG.get("channels_sync", []):
            name = (ch.get("name") or "").strip()
            if name and name not in seen:
                seen.add(name)
                channel_names.append(name)
        for s in self.stories:
            ch = (s.get("channel") or "").strip()
            if ch and ch not in ("—", "Chưa đăng") and ch not in seen:
                seen.add(ch)
                channel_names.append(ch)

        items = ["Tất cả kênh"] + channel_names + ["Chưa đăng"]
        self.combo_channel.blockSignals(True)
        self.combo_channel.clear()
        self.combo_channel.addItems(items)
        idx = self.combo_channel.findText(current_text)
        self.combo_channel.setCurrentIndex(idx if idx >= 0 else 0)
        self.combo_channel.blockSignals(False)

    def _refresh_channel_ui(self):
        self._rebuild_channel_cards()
        self._refresh_channel_combo()
        if hasattr(self, "btn_sync_yt"):
            enabled = get_enabled_channels(APP_CONFIG)
            if enabled:
                names = ", ".join(c.get("name", "") for c in enabled)
                self.btn_sync_yt.setToolTip(f"Quét danh sách phát các kênh đang bật ({names}) và đối soát với kịch bản máy")
            else:
                self.btn_sync_yt.setToolTip("Chưa có kênh YouTube nào được bật quét — mở ⚙️ Cài Đặt để nhập link và bật quét kênh")
        self.update_kpi_metrics()

    def filter_by_channel(self, channel_name):
        idx = self.combo_channel.findText(channel_name)
        if idx >= 0:
            self.combo_channel.setCurrentIndex(idx)
        self.combo_yt_status.setCurrentIndex(0)
        self.apply_filter()

    def _merge_stv_cache_to_stories(self, save_if_updated=True):
        """Tự động hợp nhất dữ liệu từ bộ đệm stv_cache.json vào danh sách stories"""
        cache = load_stv_cache()
        if not cache:
            return 0
        updated_count = 0
        for s in self.stories:
            raw_u = s.get('source_link', '')
            u = normalize_stv_url(raw_u) if raw_u else ''
            t = s.get('title', '')
            info = cache.get(u) or cache.get(raw_u) or cache.get(t)
            if info:
                changed = False
                if info.get('hanviet_title'):
                    if s.get('title') == info.get('translated_title') or not s.get('title'):
                        s['title'] = info['hanviet_title']
                        if not s.get('translated_title'):
                            s['translated_title'] = info.get('translated_title', '')
                        changed = True
                if info.get('translated_title') and not s.get('translated_title'):
                    s['translated_title'] = info['translated_title']
                    changed = True
                if not s.get('author') and info.get('author'):
                    s['author'] = info['author']; changed = True
                if not s.get('cn_title') and info.get('cn_title'):
                    s['cn_title'] = info['cn_title']; changed = True
                if not s.get('category') and info.get('category'):
                    s['category'] = info['category']; changed = True
                if (not s.get('description') or s.get('description', '').endswith('...')) and info.get('description'):
                    s['description'] = info['description']; changed = True
                if not s.get('origin_link') and info.get('origin_link'):
                    s['origin_link'] = info['origin_link']; changed = True
                if not s.get('source_link') and info.get('source_link'):
                    s['source_link'] = info['source_link']; changed = True
                if s.get('status') in ['Chưa rõ', ''] and info.get('status'):
                    s['status'] = info['status']; changed = True
                if changed:
                    updated_count += 1
        if updated_count > 0 and save_if_updated:
            try:
                with open(DB_FILE, 'w', encoding='utf-8') as f:
                    json.dump(self.stories, f, ensure_ascii=False, indent=2)
            except Exception:
                pass
        return updated_count

    def reload_and_sync_all_data(self, show_msg=True):
        """Nạp lại database từ đĩa và cập nhật bổ sung từ STV Cache"""
        if not os.path.exists(DB_FILE):
            self.rescan_local(show_msg=True)
            return
        try:
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                self.stories = json.load(f)
            updated = self._merge_stv_cache_to_stories(save_if_updated=True)
            self.stories.sort(key=lambda s: str(s.get('crawl_date') or '9999-99-99'))
            index_all_stories(self.stories)
            self._refresh_channel_combo()
            self.apply_filter()
            self.update_kpi_metrics()
            msg = f"Đã nạp lại {len(self.stories)} bộ truyện và cập nhật bổ sung {updated} bộ từ STV cache."
            self.lbl_status.setText(f"✅ {msg}")
            if show_msg:
                show_info_box(self, "Tải & Cập Nhật Dữ Liệu", msg)
        except Exception as e:
            self.lbl_status.setText(f"Lỗi nạp dữ liệu: {e}")
            if show_msg:
                show_error_box(self, "Lỗi Nạp Dữ Liệu", str(e))

    def load_data(self):
        if not os.path.exists(DB_FILE):
            self.lbl_status.setText("Chưa tìm thấy database lưu trữ, đang quét thư mục máy...")
            self.rescan_local(show_msg=False)
            return

        try:
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                self.stories = json.load(f)
            self._merge_stv_cache_to_stories(save_if_updated=True)
            self.stories.sort(key=lambda s: str(s.get('crawl_date') or '9999-99-99'))
            index_all_stories(self.stories)
            self.lbl_status.setText(f"Đã tải {len(self.stories)} bộ truyện từ dữ liệu lưu trữ.")
            self._refresh_channel_combo()
            self.apply_filter()
            self.update_kpi_metrics()
        except Exception as e:
            self.lbl_status.setText(f"Lỗi tải dữ liệu: {e}")

    def update_kpi_metrics(self):
        total = len(self.stories)
        published = sum(1 for s in self.stories if s.get('is_published'))
        dropped = sum(1 for s in self.stories if s.get('is_dropped'))
        planned = sum(1 for s in self.stories if s.get('is_planned'))
        pending = sum(1 for s in self.stories if not s.get('is_published') and not s.get('is_dropped') and not s.get('is_planned'))

        self.card_total.lbl_val.setText(str(total))
        self.card_published.lbl_val.setText(str(published))
        self.card_pending.lbl_val.setText(str(pending))
        if hasattr(self, 'card_dropped'):
            self.card_dropped.lbl_val.setText(str(dropped))
        if hasattr(self, 'card_planned'):
            self.card_planned.lbl_val.setText(str(planned))
        audio_total_cnt = sum(1 for s in self.stories if int(s.get('audio_count') or 0) > 0)
        audio_cleanable_cnt = sum(
            1 for s in self.stories
            if int(s.get('audio_count') or 0) > 0 and (s.get('is_published') or s.get('is_dropped'))
        )
        if hasattr(self, 'card_audio_cleanable'):
            self.card_audio_cleanable.lbl_val.setText(str(audio_cleanable_cnt))
        for ch_name, card in getattr(self, 'channel_cards', []):
            cnt = sum(1 for s in self.stories if s.get('channel') == ch_name)
            card.lbl_val.setText(str(cnt))

        self.btn_quick_all.setText(f"📚 Tất Cả ({total})")
        self.btn_quick_pending.setText(f"⏳ CHƯA LÀM ({pending}) 🔥")
        self.btn_quick_done.setText(f"✅ ĐÃ ĐĂNG ({published})")
        if hasattr(self, 'btn_quick_dropped'):
            self.btn_quick_dropped.setText(f"🚫 BỎ ĐĂNG ({dropped})")
        if hasattr(self, 'btn_quick_planned'):
            self.btn_quick_planned.setText(f"📝 CHUẨN BỊ CÀO ({planned})")
        if hasattr(self, 'btn_quick_audio'):
            self.btn_quick_audio.setText(f"🧹 Có Audio ({audio_total_cnt})")

    def apply_filter(self):
        kw = self.search_input.text().strip()
        yt_mode = self.combo_yt_status.currentIndex()
        ch_filter = self.combo_channel.currentText()
        st_filter = self.combo_story_status.currentText()

        self.filtered_stories = filter_stories(
            self.stories,
            keyword=kw,
            yt_mode=yt_mode,
            channel_filter=ch_filter,
            status_filter=st_filter
        )
        self.table.render_stories(self.filtered_stories)

        mode_text = "Tất cả"
        if yt_mode == 1: mode_text = "CHƯA LÀM (CHƯA ĐĂNG YT)"
        elif yt_mode == 2: mode_text = "ĐÃ ĐĂNG YOUTUBE"
        elif yt_mode == 3: mode_text = "BỎ KHÔNG ĐĂNG"
        elif yt_mode == 4: mode_text = "📝 CHUẨN BỊ CÀO"
        elif yt_mode == 5: mode_text = "🧹 CÓ AUDIO ĐÃ XUẤT"
        elif yt_mode == 6: mode_text = "✅ AUDIO ĐÃ ĐĂNG YT (DỌN ĐƯỢC)"

        self.lbl_status.setText(f"Đang xem: [{mode_text}] • Hiển thị {len(self.filtered_stories)} / {len(self.stories)} bộ truyện.")

    def get_selected_story(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.filtered_stories):
            return self.filtered_stories[row]
        return None

    def get_selected_stories(self):
        rows = sorted({idx.row() for idx in self.table.selectionModel().selectedRows()})
        return [self.filtered_stories[r] for r in rows if 0 <= r < len(self.filtered_stories)]

    def on_table_double_clicked(self, index):
        self.edit_selected_story()

    def edit_selected_story(self):
        story = self.get_selected_story()
        if not story: return
        self._edit_dirty = False
        self.page_edit.load_story(story)
        self.view_stack.setCurrentIndex(1)

    def _write_stories_to_disk(self):
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.stories, f, ensure_ascii=False, indent=2)

    def on_edit_story_saved(self, updated_story):
        # Lưu thay đổi và giữ nguyên trang chỉnh sửa (không tự quay về danh sách chính)
        self._edit_dirty = False
        self.save_and_refresh_after_change(f"Đã cập nhật thông tin truyện '{updated_story.get('title')}'.")

    def on_edit_story_auto_saved(self, updated_story):
        try:
            self._write_stories_to_disk()
            self._edit_dirty = True
        except Exception:
            pass

    def on_edit_story_cancelled(self):
        if getattr(self, '_edit_dirty', False):
            self._edit_dirty = False
            self.apply_filter()
            self.update_kpi_metrics()
        self.view_stack.setCurrentIndex(0)

    def on_edit_story_deleted(self, story):
        self.view_stack.setCurrentIndex(0)
        self.delete_story_direct(story)

    def mark_selected_as_published(self):
        """Xác nhận truyện đã đăng video lên YouTube"""
        story = self.get_selected_story()
        if not story:
            show_warning_box(self, "Chưa chọn truyện", "Vui lòng chọn một bộ truyện trên bảng để xác nhận Đã Đăng!")
            return

        if story.get('is_published'):
            if show_confirm_box(
                self, "Trạng Thái Đã Đăng",
                f"Bộ truyện '{story.get('title')}' hiện ĐÃ ĐƯỢC ĐÁNH DẤU LÀ ĐÃ ĐĂNG.\n\n"
                f"Bạn có muốn chuyển lại về trạng thái 'CHƯA LÀM' không?",
                default_yes=False
            ):
                story['is_published'] = False
                story['is_dropped'] = False
                self.save_and_refresh_after_change(f"Đã chuyển bộ truyện '{story.get('title')}' về Chưa Làm.")
            return

        if show_confirm_box(
            self, "Xác Nhận Đã Đăng",
            f"Xác nhận bộ truyện '{story.get('title')}' ĐÃ ĐĂNG lên YouTube?\n\n"
            f"Trạng thái sẽ được chuyển sang '✅ ĐÃ ĐĂNG' và cập nhật vào thống kê.",
            default_yes=True
        ):
            story['is_published'] = True
            story['is_dropped'] = False
            if not story.get('channel') or story.get('channel') == 'Chưa đăng' or story.get('channel') == '—':
                story['channel'] = 'Đã đăng'
            self.save_and_refresh_after_change(f"Đã xác nhận '{story.get('title')}' là ĐÃ ĐĂNG YOUTUBE.")

    def mark_selected_as_dropped(self):
        """Đánh dấu truyện bỏ không làm video (loại khỏi danh sách Chưa Làm)"""
        story = self.get_selected_story()
        if not story:
            show_warning_box(self, "Chưa chọn truyện", "Vui lòng chọn một bộ truyện trên bảng để đánh dấu Bỏ Không Đăng!")
            return

        if story.get('is_dropped'):
            if show_confirm_box(
                self, "Khôi Phục Trạng Thái",
                f"Bộ truyện '{story.get('title')}' hiện đang BỎ KHÔNG ĐĂNG.\n\n"
                f"Bạn có muốn KHÔI PHỤC lại trạng thái 'CHƯA LÀM' không?",
                default_yes=True
            ):
                story['is_dropped'] = False
                self.save_and_refresh_after_change(f"Đã khôi phục bộ truyện '{story.get('title')}' về Chưa Làm.")
            return

        if show_confirm_box(
            self, "Xác Nhận Bỏ Không Đăng",
            f"Bạn có chắc muốn đánh dấu bộ truyện '{story.get('title')}' là BỎ KHÔNG ĐĂNG?\n\n"
            f"• Truyện sẽ được loại bỏ khỏi danh sách '⏳ CHƯA LÀM' để bạn không bị vướng mắt khi làm video.\n"
            f"• Bạn có thể xem lại bất cứ lúc nào qua bộ lọc '🚫 BỎ KHÔNG ĐĂNG'.",
            default_yes=True
        ):
            story['is_dropped'] = True
            story['is_published'] = False
            self.save_and_refresh_after_change(f"Đã đánh dấu '{story.get('title')}' là BỎ KHÔNG ĐĂNG.")

    def delete_selected_story(self):
        """Xóa bộ truyện được chọn khỏi danh sách quản lý"""
        story = self.get_selected_story()
        if not story:
            show_warning_box(self, "Chưa chọn truyện", "Vui lòng chọn một bộ truyện trên bảng để xóa!")
            return

        title = story.get('title', 'Truyện')
        f_dir = story.get('folder', '')
        base_dir = APP_CONFIG.get('base_audio_dir', '')
        target_path = os.path.join(base_dir, f_dir) if (base_dir and f_dir) else (f_dir or '—')
        if show_confirm_box(
            self, "Xác Nhận Xóa Truyện",
            f"Bạn có chắc chắn muốn XÓA THẲNG bộ truyện sau?\n\n"
            f"📖 Tên truyện: {title}\n"
            f"📂 Thư mục: {target_path}\n\n"
            f"⚠️ Cảnh báo: Thao tác này sẽ XÓA VĨNH VIỄN thư mục truyện trên ổ đĩa\n"
            f"và gỡ khỏi danh sách quản lý. Khi quét lại ổ đĩa, nếu thư mục được\n"
            f"cào/tạo lại thì sẽ tự động cập nhật vào danh sách.",
            default_yes=False
        ):
            self.delete_story_direct(story)

    def delete_story_direct(self, story):
        title = story.get('title', 'Truyện')
        f_dir = story.get('folder')
        base_dir = APP_CONFIG.get('base_audio_dir', '')

        if f_dir and base_dir:
            base_abs = os.path.abspath(base_dir)
            target_abs = os.path.abspath(os.path.join(base_abs, f_dir))
            if os.path.dirname(target_abs) == base_abs and os.path.isdir(target_abs):
                try:
                    shutil.rmtree(target_abs)
                except Exception as e:
                    show_error_box(self, "Lỗi Xóa Thư Mục", f"Không thể xóa thư mục trên ổ đĩa:\n{target_abs}\n\nChi tiết: {e}")
                    return

        if f_dir:
            self.stories = [s for s in self.stories if s is not story and s.get('folder') != f_dir]
            self.save_and_refresh_after_change(f"Đã xóa truyện '{title}' và thư mục trên ổ đĩa.")
        else:
            self.stories = [s for s in self.stories if s is not story]
            self.save_and_refresh_after_change(f"Đã xóa truyện chuẩn bị cào '{title}' khỏi danh sách.")

    def save_and_refresh_after_change(self, msg=None):
        try:
            self._write_stories_to_disk()
            self.apply_filter()
            self.update_kpi_metrics()
            if msg:
                self.lbl_status.setText(msg)
        except Exception as e:
            show_warning_box(self, "Lỗi Lưu", f"Không thể lưu thay đổi: {e}")

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if hasattr(self, 'view_stack'):
                if self.view_stack.currentIndex() == 1:
                    self.page_edit.on_cancel_clicked()
                    return
                if self.view_stack.currentIndex() == 2:
                    self.view_stack.setCurrentIndex(0)
                    return
        if hasattr(self, 'view_stack') and self.view_stack.currentIndex() == 0:
            if event.key() == Qt.Key.Key_Delete:
                self.delete_selected_story()
                return
        super().keyPressEvent(event)

    def open_selected_folder(self):
        story = self.get_selected_story()
        if not story: return
        f_name = (story.get('folder') or '').strip()
        if story.get('is_planned') or not f_name:
            show_info_box(
                self, "Truyện Chuẩn Bị Cào",
                f"Truyện '{story.get('title')}' đang ở trạng thái Chuẩn Bị Cào nên chưa có thư mục trên ổ đĩa.\n"
                f"Sau khi cào xong, hãy nhấn '📂 Quét Ổ Đĩa' để tự động ghép nối."
            )
            return
        base_dir = APP_CONFIG.get("base_audio_dir", "")
        full_p = os.path.join(base_dir, f_name)
        if os.path.exists(full_p):
            os.startfile(full_p)
        else:
            show_warning_box(self, "Không tìm thấy", f"Thư mục không tồn tại: {full_p}")

    def _update_audio_folder_button_state(self):
        if not hasattr(self, 'btn_open_audio_folder_direct'):
            return
        story = self.get_selected_story()
        has_audio = bool(story and int(story.get('audio_count') or 0) > 0)
        self.btn_open_audio_folder_direct.setEnabled(has_audio)

    def open_selected_audio_folder(self):
        story = self.get_selected_story()
        if not story:
            return
        base_dir = APP_CONFIG.get("base_audio_dir", "")
        exported_audio_dir = APP_CONFIG.get("exported_audio_dir", "")
        audio_dir = resolve_story_audio_dir(
            story, base_dir=base_dir, exported_audio_dir=exported_audio_dir
        )
        if audio_dir and os.path.isdir(audio_dir) and int(story.get('audio_count') or 0) > 0:
            os.startfile(audio_dir)
        elif audio_dir and os.path.isdir(audio_dir) and exported_audio_dir and os.path.normcase(audio_dir).startswith(os.path.normcase(exported_audio_dir)):
            os.startfile(audio_dir)
        else:
            show_info_box(
                self, "Chưa Có Thư Mục Audio",
                f"Truyện '{story.get('title')}' hiện chưa có thư mục audio đã xuất."
            )

    def open_selected_yt(self):
        story = self.get_selected_story()
        if not story: return
        pl_url = story.get('playlist_link', '')
        if pl_url and pl_url.startswith('http'):
            webbrowser.open(pl_url)
        else:
            show_info_box(self, "Chưa Làm Video", f"Bộ truyện '{story.get('title')}' hiện CHƯA ĐĂNG trên YouTube!\nBạn có thể đưa bộ này vào quy trình làm video.")

    def crawl_selected_story(self):
        """Mở tool Cào STV và tự động dán link truyện đang chọn vào ô URL."""
        story = self.get_selected_story()
        if not story:
            show_warning_box(self, "Chưa chọn truyện", "Vui lòng chọn một bộ truyện trên bảng để cào!")
            return

        raw_src = (story.get("source_link") or "").strip()
        orig = (story.get("origin_link") or "").strip()
        stv_url = normalize_stv_url(raw_src) if raw_src else convert_cn_url_to_stv_url(orig)
        if not stv_url:
            show_warning_box(
                self, "Chưa Có Link STV",
                f"Truyện '{story.get('title')}' chưa có Link SangTacViet (hoặc Link Gốc hỗ trợ).\n"
                f"Vui lòng nhấn '✏️ Chỉnh Sửa' hoặc '🔍 Tự Động Lấy Link Gốc & Info STV' trước."
            )
            return

        QApplication.clipboard().setText(stv_url)
        story_title = (story.get("title") or "").strip()

        # Nếu đang chạy bên trong AudioYTLauncher (IsolatedTabContainer), gửi lệnh IPC để tái sử dụng tab Cào STV đang mở
        if os.environ.get("AUDIOYT_HOSTED") == "1":
            print(
                f"CMD_OPEN_STV_URL:{json.dumps({'url': stv_url, 'title': story_title}, ensure_ascii=False)}",
                flush=True,
            )
            self.lbl_status.setText(f"⚡ Đã gửi link sang tab Cào STV: {stv_url}")
            return

        # Chạy độc lập: mở cửa sổ CaoTruyenSTVApp trực tiếp
        try:
            from toolcaotruyenSTV import TruyenScraperApp as CaoTruyenSTVApp
            win = CaoTruyenSTVApp()
            win.show()
            if hasattr(win, "url_entry"):
                win.url_entry.setText(stv_url)
            if hasattr(win, "novel_name_entry") and story_title:
                win.novel_name_entry.setText(story_title)
            if not hasattr(self, "_stv_crawl_windows"):
                self._stv_crawl_windows = []
            self._stv_crawl_windows.append(win)
            self.lbl_status.setText(f"⚡ Đã mở Cào STV và dán link: {stv_url}")
        except Exception as e:
            show_error_box(self, "Lỗi Mở Tool Cào STV", f"Đã copy link vào Clipboard:\n{stv_url}\n\nLỗi mở tool: {e}")

    def open_selected_stv(self):
        story = self.get_selected_story()
        if not story: return
        raw_src = story.get('source_link', '')
        src = normalize_stv_url(raw_src) if raw_src else ''
        if src and src.startswith('http'):
            webbrowser.open(src)
        else:
            show_info_box(self, "Chưa Có Link STV", f"Bộ truyện '{story.get('title')}' hiện chưa có Link SangTacViet!")

    def open_selected_origin(self):
        story = self.get_selected_story()
        if not story: return
        orig = story.get('origin_link', '')
        if orig and orig.startswith('http'):
            webbrowser.open(orig)
        else:
            show_info_box(self, "Chưa Có Link Gốc", f"Bộ truyện '{story.get('title')}' hiện chưa có Link Gốc Trung Quốc!\nBạn có thể nhấn '🔍 Tự Động Lấy Link Gốc & Info STV' hoặc click đúp để chỉnh sửa và dán link.")

    def show_context_menu(self, pos):
        story = self.get_selected_story()
        if not story: return

        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #1e1e2d;
                border: 1px solid #3b3b54;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 20px;
                color: #e2e8f0;
            }
            QMenu::item:selected {
                background-color: #0284c7;
                color: #ffffff;
            }
        """)

        act_edit = QAction("✏️ Chỉnh sửa thông tin truyện", self)
        act_edit.triggered.connect(self.edit_selected_story)
        menu.addAction(act_edit)

        act_crawl_now = QAction("⚡ Cào Truyện Này (Mở STV & Dán Link)", self)
        act_crawl_now.triggered.connect(self.crawl_selected_story)
        menu.addAction(act_crawl_now)

        # 1. Xác nhận ĐÃ ĐĂNG
        if not story.get('is_published'):
            act_pub = QAction("✅ Xác nhận ĐÃ ĐĂNG video YouTube", self)
            act_pub.triggered.connect(self.mark_selected_as_published)
            menu.addAction(act_pub)
        else:
            act_unpub = QAction("↩️ Bỏ đánh dấu Đã Đăng (chuyển về Chưa Làm)", self)
            act_unpub.triggered.connect(self.mark_selected_as_published)
            menu.addAction(act_unpub)

        # 2. Xác nhận BỎ KHÔNG ĐĂNG
        if not story.get('is_dropped'):
            act_drop = QAction("🚫 Xác nhận BỎ KHÔNG ĐĂNG (loại khỏi Chưa Làm)", self)
            act_drop.triggered.connect(self.mark_selected_as_dropped)
            menu.addAction(act_drop)
        else:
            act_undrop = QAction("🔄 Khôi phục lại trạng thái Chưa Làm (Hủy Bỏ đăng)", self)
            act_undrop.triggered.connect(self.mark_selected_as_dropped)
            menu.addAction(act_undrop)

        # 3. XÓA TRUYỆN
        act_del = QAction("🗑️ Xóa truyện khỏi danh sách quản lý", self)
        act_del.setShortcut("Delete")
        act_del.triggered.connect(self.delete_selected_story)
        menu.addAction(act_del)

        menu.addSeparator()

        act_clean_yt = QAction("🧹 Dọn Audio Đã Đăng YT (Đối chiếu luu_tru & Kênh)", self)
        act_clean_yt.triggered.connect(lambda: self.clean_audio_for_selected_stories(clean_all=False))
        menu.addAction(act_clean_yt)

        act_clean_all = QAction("🗑️ Xóa Toàn Bộ Audio Truyện Đã Chọn (Giữ .txt/.json)", self)
        act_clean_all.triggered.connect(lambda: self.clean_audio_for_selected_stories(clean_all=True))
        menu.addAction(act_clean_all)

        menu.addSeparator()

        act_stv_single = QAction("🌐 Tìm & Lấy Link Gốc STV cho truyện này", self)
        act_stv_single.triggered.connect(self.fetch_stv_for_selected_story)
        menu.addAction(act_stv_single)

        menu.addSeparator()

        act_folder = QAction("📂 Mở thư mục trên máy", self)
        act_folder.triggered.connect(self.open_selected_folder)
        menu.addAction(act_folder)

        if int(story.get('audio_count') or 0) > 0:
            act_audio_folder = QAction("🎵 Mở thư mục Audio đã xuất", self)
            act_audio_folder.triggered.connect(self.open_selected_audio_folder)
            menu.addAction(act_audio_folder)

        if story.get('playlist_link'):
            act_yt = QAction("▶️ Mở Danh sách phát YouTube", self)
            act_yt.triggered.connect(self.open_selected_yt)
            menu.addAction(act_yt)

        if story.get('source_link'):
            act_src = QAction("🌐 Mở link truyện SangTacViet", self)
            act_src.triggered.connect(lambda: webbrowser.open(story.get('source_link')))
            menu.addAction(act_src)

        if story.get('origin_link'):
            act_orig = QAction("🇨🇳 Mở link trang truyện gốc Trung Quốc", self)
            act_orig.triggered.connect(lambda: webbrowser.open(story.get('origin_link')))
            menu.addAction(act_orig)

        menu.addSeparator()

        act_copy_search = QAction("🔍 Sao chép tên sạch để tìm kiếm", self)
        act_copy_search.setToolTip("Sao chép tên sạch để tìm kiếm bên analysis_stv, caotruyenSTV, Google...")
        act_copy_search.triggered.connect(self.copy_selected_search_title)
        menu.addAction(act_copy_search)

        if story.get('translated_title'):
            act_copy_trans = QAction(f"📋 Sao chép tên dịch: {story.get('translated_title')}", self)
            act_copy_trans.triggered.connect(lambda: QApplication.clipboard().setText(story.get('translated_title', '')))
            menu.addAction(act_copy_trans)

        act_copy_title = QAction("📋 Sao chép tên truyện (Hán Việt)", self)
        act_copy_title.triggered.connect(lambda: QApplication.clipboard().setText(story.get('title', '')))
        menu.addAction(act_copy_title)

        if story.get('cn_title'):
            act_copy_cn = QAction("📋 Sao chép tên tiếng Trung", self)
            act_copy_cn.triggered.connect(lambda: QApplication.clipboard().setText(story.get('cn_title', '')))
            menu.addAction(act_copy_cn)

        if story.get('origin_link'):
            act_copy_orig = QAction("📋 Sao chép Link Gốc Trung Quốc", self)
            act_copy_orig.triggered.connect(lambda: QApplication.clipboard().setText(story.get('origin_link', '')))
            menu.addAction(act_copy_orig)

        if story.get('source_link'):
            act_copy_stv = QAction("📋 Sao chép Link SangTacViet", self)
            act_copy_stv.triggered.connect(lambda: QApplication.clipboard().setText(story.get('source_link', '')))
            menu.addAction(act_copy_stv)

        if story.get('playlist_link'):
            act_copy_pl = QAction("📋 Sao chép link Playlist", self)
            act_copy_pl.triggered.connect(lambda: QApplication.clipboard().setText(story.get('playlist_link', '')))
            menu.addAction(act_copy_pl)

        menu.addSeparator()

        act_copy_pltitle = QAction("🏷️ Sao chép Tên Playlist (\"Trạng thái | Tên truyện\")", self)
        act_copy_pltitle.triggered.connect(self.copy_selected_playlist_title)
        menu.addAction(act_copy_pltitle)

        act_copy_pldesc = QAction("📋 Sao chép Mô Tả Playlist (Phân tích REA)", self)
        act_copy_pldesc.triggered.connect(self.copy_selected_playlist_desc)
        menu.addAction(act_copy_pldesc)

        act_copy_vdesc = QAction("📋 Sao chép Mô Tả Video YouTube", self)
        act_copy_vdesc.triggered.connect(self.copy_selected_video_desc)
        menu.addAction(act_copy_vdesc)

        menu.addSeparator()

        act_copy_prompt_title = QAction("🤖 Sao chép Prompt AI Dịch Tên Truyện", self)
        act_copy_prompt_title.triggered.connect(self.copy_selected_prompt_translate_title)
        menu.addAction(act_copy_prompt_title)

        act_copy_prompt_cover = QAction("🎨 Sao chép Prompt AI Tạo Ảnh Bìa (16:9)", self)
        act_copy_prompt_cover.triggered.connect(self.copy_selected_prompt_cover_image)
        menu.addAction(act_copy_prompt_cover)

        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _copy_selected_story_text(self, builder, empty_action_label: str, status_builder):
        story = self.get_selected_story()
        if not story:
            show_warning_box(self, "Chưa chọn truyện", f"Vui lòng chọn một bộ truyện trên bảng để {empty_action_label}!")
            return
        txt = builder(story)
        QApplication.clipboard().setText(txt)
        self.lbl_status.setText(status_builder(story, txt))

    def copy_selected_search_title(self):
        self._copy_selected_story_text(
            lambda s: get_clean_search_title(s) or s.get('title', ''),
            "copy tên tìm kiếm",
            lambda _s, t: f"🔍 Đã copy TÊN TÌM KIẾM: '{t}' vào Clipboard (Sẵn sàng dán vào analysis_stv, caotruyen...)!"
        )

    def copy_selected_playlist_title(self):
        self._copy_selected_story_text(
            build_playlist_title,
            "copy tên danh sách phát",
            lambda _s, t: f"✅ Đã copy TÊN DANH SÁCH PHÁT: '{t}' vào Clipboard!"
        )

    def copy_selected_video_desc(self):
        self._copy_selected_story_text(
            build_video_description,
            "copy mô tả video",
            lambda s, _t: f"✅ Đã copy MÔ TẢ VIDEO YOUTUBE của truyện '{s.get('title')}' vào Clipboard!"
        )

    def copy_selected_playlist_desc(self):
        self._copy_selected_story_text(
            build_playlist_description,
            "copy mô tả playlist",
            lambda s, _t: f"✅ Đã copy MÔ TẢ PLAYLIST (PHÂN TÍCH REA) của truyện '{s.get('title')}' vào Clipboard!"
        )

    def copy_selected_prompt_translate_title(self):
        self._copy_selected_story_text(
            build_prompt_translate_title,
            "copy Prompt AI dịch tên truyện",
            lambda s, _t: f"🤖 Đã copy PROMPT AI DỊCH TÊN của truyện '{s.get('title')}' vào Clipboard!"
        )

    def copy_selected_prompt_cover_image(self):
        self._copy_selected_story_text(
            build_prompt_cover_image,
            "copy Prompt AI tạo ảnh bìa",
            lambda s, _t: f"🎨 Đã copy PROMPT AI TẠO ẢNH BÌA (16:9) của truyện '{s.get('title')}' vào Clipboard!"
        )

    def fetch_stv_for_selected_story(self):
        story = self.get_selected_story()
        if not story: return
        self.lbl_status.setText(f"⏳ Đang tra cứu SangTacViet cho '{story.get('title')}' (chạy ngầm không đơ máy)...")
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)

        self._single_stv_thread = SingleSTVFetchThread(story, self)
        self._single_stv_thread.finished.connect(self._on_single_stv_success)
        self._single_stv_thread.failed.connect(self._on_single_stv_failed)
        self._single_stv_thread.start()

    def _on_single_stv_success(self, info, story):
        self.progress_bar.setVisible(False)
        if info.get('author'): story['author'] = info['author']
        if info.get('cn_title'): story['cn_title'] = info['cn_title']
        if info.get('category'): story['category'] = info['category']
        if info.get('description'): story['description'] = info['description']
        if info.get('source_link') and not story.get('source_link'): story['source_link'] = info['source_link']
        if info.get('origin_link'): story['origin_link'] = info['origin_link']
        if info.get('status') and story.get('status') in ['Chưa rõ', '']: story['status'] = info['status']
        
        self.save_and_refresh_after_change(f"Đã cập nhật STV cho '{story.get('title')}'.")
        QApplication.processEvents()
        show_info_box(
            self, "Cập Nhật Thành Công",
            f"Đã cập nhật thông tin từ SangTacViet:\n\n"
            f"• Tên truyện: {story.get('title')}\n"
            f"• Tác giả: {story.get('author')}\n"
            f"• Tên tiếng Trung: {story.get('cn_title')}\n"
            f"• Thể loại: {story.get('category', '—')}\n"
            f"• Nguồn STV: {story.get('source_link')}\n"
            f"• Nguồn gốc TQ: {story.get('origin_link')}"
        )

    def _on_single_stv_failed(self, story, err_msg):
        self.progress_bar.setVisible(False)
        self.lbl_status.setText(f"Không tìm thấy STV cho '{story.get('title')}'.")
        show_warning_box(self, "Không Tìm Thấy", f"{err_msg}")

    def start_sync_stv(self):
        if not show_confirm_box(
            self, "Xác Nhận Lấy Info & Link Gốc STV",
            "Công cụ sẽ tự động kết nối SangTacViet (qua IP máy chủ để tránh bị chặn)\n"
            "và tìm kiếm Link Nguồn, Link Gốc Trung Quốc, Tác giả & Tên tiếng Trung cho tất cả các bộ còn thiếu.\n\n"
            "Bạn có muốn tiếp tục?",
            default_yes=True
        ):
            return

        self.btn_find_missing_links.setEnabled(False)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)

        self.stv_thread = SyncSTVThread(self.stories)
        self.stv_thread.progress.connect(self.on_sync_progress)
        self.stv_thread.finished.connect(self.on_sync_stv_finished)
        self.stv_thread.error.connect(self.on_sync_error)
        self.stv_thread.start()

    def on_sync_stv_finished(self, updated_db, count, msg):
        self.progress_bar.setVisible(False)
        self.btn_find_missing_links.setEnabled(True)
        self.stories = updated_db
        index_all_stories(self.stories)
        self.apply_filter()
        self.update_kpi_metrics()
        QApplication.processEvents()
        show_info_box(self, "Hoàn Tất Cập Nhật STV", msg)

    def clean_audio_for_selected_stories(self, clean_all=False, scan_all_published=False):
        """
        Quét và dọn audio của toàn bộ các truyện ĐÃ ĐĂNG YT / BỎ ĐĂNG (khi bấm nút tổng),
        hoặc đối chiếu cho các truyện đang chọn (khi bấm từ menu chuột phải).
        """
        base_dir = APP_CONFIG.get("base_audio_dir", "")
        exported_audio_dir = APP_CONFIG.get("exported_audio_dir", "")
        audio_index = build_audio_folder_index(exported_audio_dir)

        if scan_all_published:
            targets = [
                s for s in self.stories
                if (s.get("is_published") or s.get("is_dropped")) and not s.get("is_planned")
            ]
        else:
            targets = self.get_selected_stories()
            if not targets and not clean_all:
                targets = [
                    s for s in self.stories
                    if (s.get("is_published") or s.get("is_dropped")) and not s.get("is_planned")
                ]

        if not targets:
            show_info_box(
                self, "Không Có Mục Phù Hợp",
                "Chưa có truyện nào ở trạng thái Đã Đăng YT / Bỏ Đăng để dọn audio."
            )
            return

        jobs = []
        preview_lines = []
        total_files = 0
        total_bytes = 0

        for s in targets:
            analysis = analyze_story_audio_vs_yt(
                s, base_dir=base_dir, exported_audio_dir=exported_audio_dir, audio_index=audio_index
            )
            if analysis.get("audio_folder_path"):
                s["audio_folder_path"] = analysis["audio_folder_path"]
            s["audio_count"] = analysis["audio_count"]
            s["audio_size"] = analysis["audio_size"]
            s["exported_parts_total"] = analysis["exported_parts_total"]
            s["exported_active_parts"] = len(analysis["exported_parts"])
            if clean_all:
                files = analysis.get("all_audio_files", [])
                sz = analysis.get("audio_size", 0)
            else:
                files = analysis.get("deletable_files", [])
                sz = analysis.get("deletable_size", 0)

            if files:
                jobs.append({"story": s, "analysis": analysis})
                total_files += len(files)
                total_bytes += sz
                if len(preview_lines) < 10:
                    preview_lines.append(
                        f"• {s.get('title')}: {len(files)} file ({format_audio_size(sz)}) — {analysis.get('label')}"
                    )

        if not jobs:
            show_info_box(
                self, "Chưa Đủ Điều Kiện Dọn",
                "Các truyện được chọn chưa có file audio nào khớp điều kiện đã đăng YouTube (hoặc không có file audio)."
            )
            return

        if len(jobs) > 10:
            preview_lines.append(f"... và {len(jobs) - 10} truyện khác.")

        mode_title = "Xóa Toàn Bộ Audio" if clean_all else "Dọn Audio Đã Đăng YT (Đối Chiếu luu_tru & Kênh)"
        msg = (
            f"Chuẩn bị xóa {total_files} file audio ({format_audio_size(total_bytes)}) "
            f"của {len(jobs)} truyện:\n\n"
            + "\n".join(preview_lines)
            + "\n\n(File kịch bản .txt và metadata .json sẽ được giữ nguyên.)\nTiếp tục?"
        )
        if not show_confirm_box(self, mode_title, msg, default_yes=not clean_all):
            return

        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.btn_audio_cleanup.setEnabled(False)

        self._audio_clean_thread = MainAudioCleanThread(jobs, clean_all_audio=clean_all, parent=self)
        self._audio_clean_thread.progress.connect(self.on_sync_progress)
        self._audio_clean_thread.finished_clean.connect(
            lambda cnt, sz, logs: self._on_main_audio_clean_finished(jobs, cnt, sz)
        )
        self._audio_clean_thread.start()

    def _on_main_audio_clean_finished(self, jobs, deleted_count, deleted_bytes):
        self.progress_bar.setVisible(False)
        self.btn_audio_cleanup.setEnabled(True)

        base_dir = APP_CONFIG.get("base_audio_dir", "")
        exported_audio_dir = APP_CONFIG.get("exported_audio_dir", "")
        for job in jobs:
            s = job["story"]
            refreshed = analyze_story_audio_vs_yt(s, base_dir=base_dir, exported_audio_dir=exported_audio_dir)
            if refreshed.get("audio_folder_path"):
                s["audio_folder_path"] = refreshed["audio_folder_path"]
            s["audio_count"] = refreshed["audio_count"]
            s["audio_size"] = refreshed["audio_size"]
            s["exported_parts_total"] = refreshed["exported_parts_total"]
            s["exported_active_parts"] = len(refreshed["exported_parts"])

        self.save_and_refresh_after_change(
            f"🧹 Đã xóa {deleted_count} file audio, giải phóng {format_audio_size(int(deleted_bytes))}!"
        )
        show_info_box(
            self, "Dọn Audio Hoàn Tất",
            f"Đã xóa {deleted_count} file audio, giải phóng {format_audio_size(int(deleted_bytes))}!"
        )

    def open_add_planned_dialog(self):
        self.page_add_planned.reset_view(self.stories)
        self.view_stack.setCurrentIndex(2)

    def _on_planned_stories_added(self, added_stories: list):
        if added_stories:
            self.stories = added_stories + self.stories
            index_all_stories(self.stories)
            self.save_and_refresh_after_change(
                f"Đã thêm {len(added_stories)} truyện vào danh sách Chuẩn Bị Cào."
            )
            self.view_stack.setCurrentIndex(0)
            self.set_quick_filter(4)

    def rescan_local(self, show_msg=True):
        self.btn_rescan_local.setEnabled(False)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.lbl_status.setText("Đang quét thư mục kịch bản máy (siêu tốc)...")

        base_dir = APP_CONFIG.get("base_audio_dir", "")
        known_folders = [s['folder'] for s in self.stories if s.get('folder')]

        self.scan_thread = LocalScanThread(base_dir=base_dir, known_folders=known_folders)
        self.scan_thread.progress.connect(self.on_scan_progress)
        self.scan_thread.finished.connect(lambda stories, msg: self.on_scan_finished(stories, msg, show_msg))
        self.scan_thread.error.connect(self.on_scan_error)
        self.scan_thread.start()

    def on_scan_progress(self, val, msg):
        self.progress_bar.setValue(val)
        self.lbl_status.setText(msg)

    def on_scan_finished(self, scanned, msg, show_msg):
        self.progress_bar.setVisible(False)
        self.btn_rescan_local.setEnabled(True)

        merged, new_count, promoted_count = merge_scanned_with_existing(scanned, self.stories)
        merged.sort(key=lambda s: str(s.get('crawl_date') or '9999-99-99'))
        self.stories = merged
        index_all_stories(self.stories)
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.stories, f, ensure_ascii=False, indent=2)

        self.apply_filter()
        self.update_kpi_metrics()

        status_msg = f"Đã quét xong: Tìm thấy {len(self.stories)} bộ truyện."
        if new_count > 0:
            status_msg += f" (Phát hiện {new_count} truyện MỚI ✨)"
        if promoted_count > 0:
            status_msg += f" (Đã ghép {promoted_count} truyện Chuẩn Bị Cào 📝)"
        self.lbl_status.setText(status_msg)

        if show_msg:
            QApplication.processEvents()
            info_text = (
                f"Đã quét xong ổ đĩa siêu tốc!\n\n"
                f"• Tổng số truyện: {len(self.stories)}\n"
                f"• Truyện mới phát hiện: {new_count}\n"
                f"• Chuẩn bị cào đã ghép thư mục: {promoted_count}"
            )
            show_info_box(
                self, "Quét Thành Công",
                info_text
            )

    def on_scan_error(self, err_msg):
        self.progress_bar.setVisible(False)
        self.btn_rescan_local.setEnabled(True)
        self.lbl_status.setText(f"Lỗi quét thư mục: {err_msg}")
        show_error_box(self, "Lỗi Quét", f"Xảy ra lỗi khi quét thư mục:\n{err_msg}")

    def start_sync_youtube(self):
        enabled_channels = get_enabled_channels(APP_CONFIG)
        if not enabled_channels:
            show_warning_box(
                self, "Chưa Bật Kênh YouTube",
                "Hiện chưa có kênh YouTube nào được bật quét.\n\n"
                "Vui lòng mở ⚙️ Cài Đặt để nhập link kênh YouTube và tick bật quét kênh!"
            )
            return

        ch_lines = "\n".join(f"• {c.get('name', '')} ({c.get('url', '')})" for c in enabled_channels)
        if not show_confirm_box(
            self, "Xác Nhận Đồng Bộ YouTube",
            f"Công cụ sẽ quét danh sách phát của {len(enabled_channels)} kênh đang bật:\n{ch_lines}\n\n"
            "Sau khi quét, bạn có thể lọc ngay những bộ CHƯA LÀM để sản xuất video.\n"
            "Quá trình chạy ngầm mất khoảng 20-40 giây. Bạn có muốn tiếp tục?",
            default_yes=True
        ):
            return

        self.btn_sync_yt.setEnabled(False)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)

        self.yt_thread = SyncYouTubeThread(self.stories)
        self.yt_thread.progress.connect(self.on_sync_progress)
        self.yt_thread.finished.connect(self.on_sync_yt_finished)
        self.yt_thread.error.connect(self.on_sync_error)
        self.yt_thread.start()

    def on_sync_progress(self, val, msg):
        self.progress_bar.setValue(val)
        self.lbl_status.setText(msg)

    def on_sync_yt_finished(self, updated_db, msg):
        self.progress_bar.setVisible(False)
        self.btn_sync_yt.setEnabled(True)
        updated_db.sort(key=lambda s: str(s.get('crawl_date') or '9999-99-99'))
        self.stories = updated_db
        index_all_stories(self.stories)
        self.apply_filter()
        self.update_kpi_metrics()
        QApplication.processEvents()
        show_info_box(self, "Hoàn Tất Đồng Bộ YouTube", msg)

    def on_sync_error(self, err_msg):
        self.progress_bar.setVisible(False)
        self.btn_sync_yt.setEnabled(True)
        self.btn_find_missing_links.setEnabled(True)
        show_error_box(self, "Lỗi Đồng Bộ", f"Xảy ra lỗi: {err_msg}")

    def export_excel(self):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            paths = export_excel_and_csv(self.stories)
        finally:
            QApplication.restoreOverrideCursor()
        ex_p = paths.get("excel_path") or APP_CONFIG.get("excel_export_path", "")
        js_p = paths.get("json_path", "")
        show_info_box(
            self, "Xuất Thành Công",
            f"Đã xuất báo cáo Excel nhiều tab & file dữ liệu chuyển máy:\n\n"
            f"📊 Excel (6 tab): {ex_p}\n"
            f"📦 File Data (chuyển máy khác): {js_p}"
        )

    def import_data_from_file(self):
        fpath, _ = QFileDialog.getOpenFileName(
            self, "Chọn File Dữ Liệu Để Nhập (.json / .xlsx)", "",
            "Data Files (*.json *.xlsx);;JSON Files (*.json);;Excel Files (*.xlsx)"
        )
        if not fpath:
            return
        try:
            imported_stories, imported_channels = load_portable_data_file(fpath)
            if not imported_stories:
                show_warning_box(self, "Không Có Dữ Liệu", "File vừa chọn không chứa dữ liệu truyện hợp lệ.")
                return

            merged, added_cnt, updated_cnt = merge_imported_stories(self.stories, imported_stories)
            self.stories = merged
            index_all_stories(self.stories)

            if imported_channels:
                existing_urls = {c.get("url") for c in APP_CONFIG.get("channels_sync", []) if isinstance(c, dict)}
                new_chs = [c for c in imported_channels if isinstance(c, dict) and c.get("url") not in existing_urls]
                if new_chs:
                    APP_CONFIG.setdefault("channels_sync", []).extend(new_chs)
                    save_config(APP_CONFIG)
                    self._refresh_channel_ui()

            self.save_and_refresh_after_change(
                f"📥 Đã nhập data: thêm mới {added_cnt} truyện, cập nhật {updated_cnt} truyện."
            )
            show_info_box(
                self, "Nhập Data Thành Công",
                f"Đã nhập dữ liệu từ:\n{fpath}\n\n"
                f"• Truyện thêm mới: {added_cnt}\n"
                f"• Truyện cập nhật bổ sung: {updated_cnt}\n"
                f"• Tổng truyện hiện có: {len(self.stories)}"
            )
        except Exception as e:
            show_error_box(self, "Lỗi Nhập Data", f"Không thể đọc file dữ liệu:\n{e}")

    def open_settings(self):
        dlg = SettingsDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._refresh_channel_ui()
            self.load_data()

    def on_theme_changed(self, theme_name: str):
        """Đồng bộ giao diện khi đổi Theme Sáng/Tối"""
        self.setStyleSheet(get_quanlytruyen_qss(theme_name))

    def _get_running_bg_threads(self):
        names_and_attrs = [
            ("Đồng bộ STV", "stv_thread"),
            ("Đồng bộ YouTube", "yt_thread"),
            ("Quét thư mục cục bộ", "scan_thread"),
            ("Dọn dẹp Audio", "audio_clean_thread"),
        ]
        running = []
        for label, attr in names_and_attrs:
            th = getattr(self, attr, None)
            if th is not None and hasattr(th, "isRunning") and th.isRunning():
                running.append((label, th))
        return running

    def get_close_status(self):
        """Trả về (can_close, title, message, block_close) cho AudioYT Launcher khi hỏi đóng tab."""
        running = self._get_running_bg_threads()
        if running:
            tasks = ", ".join(lbl for lbl, _ in running)
            return (
                False,
                "Xác nhận đóng Quản Lý Truyện",
                f"⚠️ Công cụ đang chạy tác vụ nền ({tasks})!\n\nNếu đóng tab lúc này, tác vụ đang chạy sẽ bị dừng.\n\nBạn có chắc chắn muốn DỪNG và ĐÓNG TAB không?",
                False,
            )
        return (True, "", "", False)

    def shutdown(self):
        """Dọn dẹp các luồng đồng bộ / quét ngầm trước khi đóng tab."""
        for _, th in self._get_running_bg_threads():
            try:
                if hasattr(th, "stop"):
                    th.stop()
                elif hasattr(th, "requestInterruption"):
                    th.requestInterruption()
                th.wait(1500)
            except Exception:
                pass


# =====================================================================
# MODULE: main.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
Điểm khởi động chính của Tool Quản Lý & Kiểm Soát Kịch Bản Truyện Audio
Đường dẫn: tools/quanlytruyen/main.py
Hỗ trợ cả chế độ chạy độc lập, Command line và chạy qua Master Launcher (Process Isolation).
"""
import sys
import os
from PyQt6.QtWidgets import QApplication

_current_dir = os.path.dirname(os.path.abspath(__file__))               # tools/quanlytruyen
_tools_dir = os.path.dirname(_current_dir)                             # tools
_root_dir = os.path.dirname(_tools_dir)                                # AudioTY_Workspace
_core_dir = os.path.join(_root_dir, "core")

for p in [_root_dir, _tools_dir, _current_dir, _core_dir]:
    if os.path.exists(p) and p not in sys.path:
        sys.path.insert(0, p)

try:
    pass
except ImportError:
    pass

def main(argv=None):
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass

    app = QApplication.instance()
    is_new_app = False
    if not app:
        app = QApplication(sys.argv if argv is None else argv)
        app.setStyle("Fusion")
        is_new_app = True

    window = QuanLyTruyenApp()
    window.show()

    if is_new_app:
        sys.exit(app.exec())
    return window

if __name__ == "__main__":
    main()
