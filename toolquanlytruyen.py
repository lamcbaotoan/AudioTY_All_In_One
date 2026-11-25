# -*- coding: utf-8 -*-
"""
Công cụ Quản Lý & Kiểm Soát Kịch Bản Truyện Audio (Story Manager Pro All-In-One)
AudioYT Studio
Bản quyền: AudioYT Studio / Lâm Chu Bảo Toàn
Tính năng All-in-One:
- Tự động quét kịch bản cục bộ, ưu tiên bóc tách trạng thái từ Tên Thư Mục
- Lấy thẳng Link Truyện Gốc (SangTacViet & Web gốc Trung Quốc: Fanqie, Qidian, Faloo, SFACG...)
- Đối soát trực quan với YouTube để lọc ngay các bộ CHƯA LÀM làm video không bị sót
- Tự động phát hiện truyện mới thêm vào máy (huy hiệu ✨ MỚI)
- Xuất báo cáo Excel & CSV chuẩn hóa trực tiếp bằng openpyxl
- Cấu hình JSON linh hoạt lưu tại caidataudio/quanlytruyen_config.json
"""

import os
import sys
import re
import json
import time
import datetime
import webbrowser
import subprocess
import unicodedata
import threading
from difflib import SequenceMatcher
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.parse

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFrame, QSplitter, QMenu, QProgressBar,
    QFileDialog, QDialog, QFormLayout, QTextEdit, QSpinBox, QTabWidget,
    QStackedWidget, QScrollArea
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize, QTimer
from PyQt6.QtGui import QFont, QColor, QIcon, QAction, QCursor

import requests
import urllib3
import yt_dlp
from bs4 import BeautifulSoup
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

urllib3.disable_warnings()

# =====================================================================
# ĐƯỜNG DẪN & CẤU HÌNH HỆ THỐNG
# =====================================================================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

def find_config_file():
    candidates = [
        os.path.join(CURRENT_DIR, "caidataudio", "quanlytruyen_config.json"),
        os.path.join(CURRENT_DIR, "..", "caidataudio", "quanlytruyen_config.json"),
        os.path.join(CURRENT_DIR, "AudioTY_Workspace", "caidataudio", "quanlytruyen_config.json"),
    ]
    for p in candidates:
        if os.path.exists(p):
            return os.path.abspath(p)
    return os.path.join(CURRENT_DIR, "caidataudio", "quanlytruyen_config.json")

CONFIG_FILE_PATH = find_config_file()

DEFAULT_CONFIG = {
    "base_audio_dir": r"E:\dulieu edit\audioYT\KichBanAudio",
    "excel_export_path": r"E:\dulieu edit\audioYT\Danh_Sach_Kiem_Soat_Truyen_KichBanAudio.xlsx",
    "csv_export_path": r"E:\dulieu edit\audioYT\Danh_Sach_Kiem_Soat_Truyen_KichBanAudio.csv",
    "channels_sync": [
        {"name": "@ShuShuneAudio", "url": "https://www.youtube.com/channel/UC_aJ0zd0x6vvX1PppZZ_Bfg/playlists", "color": "#f43f5e"},
        {"name": "@Shu.otaku.t", "url": "https://www.youtube.com/@Shu.otaku.t/playlists", "color": "#c084fc"}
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

def load_config():
    if os.path.exists(CONFIG_FILE_PATH):
        try:
            with open(CONFIG_FILE_PATH, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
                res = dict(DEFAULT_CONFIG)
                res.update(cfg)
                return res
        except Exception:
            pass
    return dict(DEFAULT_CONFIG)

def save_config(cfg):
    try:
        os.makedirs(os.path.dirname(CONFIG_FILE_PATH), exist_ok=True)
        with open(CONFIG_FILE_PATH, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Lỗi lưu config: {e}")

APP_CONFIG = load_config()

# Đường dẫn Database và Cache lưu trữ trong caidataudio
CAIDATAUDIO_DIR = os.path.join(CURRENT_DIR, "caidataudio")
if not os.path.exists(CAIDATAUDIO_DIR):
    alt_cd = os.path.join(CURRENT_DIR, "AudioTY_Workspace", "caidataudio")
    if os.path.exists(alt_cd):
        CAIDATAUDIO_DIR = alt_cd
os.makedirs(CAIDATAUDIO_DIR, exist_ok=True)

DB_FILE = os.path.join(CAIDATAUDIO_DIR, "truyen_database.json")
YT_DATA_FILE = os.path.join(CAIDATAUDIO_DIR, "yt_data.json")
YT_VIDEO_DATA_FILE = os.path.join(CAIDATAUDIO_DIR, "yt_video_data.json")
STV_CACHE_FILE = os.path.join(CAIDATAUDIO_DIR, "stv_cache.json")

# =====================================================================
# TEMPLATES & SINH MÔ TẢ YOUTUBE / PLAYLIST (PHÂN TÍCH REA)
# =====================================================================
DEFAULT_VIDEO_DESC_TEMPLATE = """🎧 THÔNG TIN NỘI DUNG (AUDIO TRUYỆN):
► Tên truyện: [ {title} ]
► Tác giả: [ {author} ]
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
Tác giả:       {author}
Thể loại:     {category}"""

def build_video_description(story: dict, template: str = None) -> str:
    tpl = template or DEFAULT_VIDEO_DESC_TEMPLATE
    title = (story.get('title') or '').strip()
    author = (story.get('author') or '').strip()
    pl_link = (story.get('playlist_link') or '').strip()
    pl_info = pl_link if (pl_link and pl_link.startswith('http')) else "Tôi tự thêm"
    orig = (story.get('origin_link') or '').strip() or (story.get('source_link') or '').strip() or "Đang cập nhật"
    author_str = author if author else ""
    desc = tpl.replace("{title}", title)
    desc = desc.replace("{author}", author_str)
    desc = desc.replace("{playlist_info}", pl_info)
    desc = desc.replace("{origin_link}", orig)
    return desc

def build_playlist_description(story: dict, template: str = None) -> str:
    tpl = template or DEFAULT_PLAYLIST_DESC_TEMPLATE
    title = (story.get('title') or '').strip()
    cn_title = (story.get('cn_title') or '').strip()
    author = (story.get('author') or '').strip()
    category = (story.get('category') or '').strip()
    description = (story.get('description') or '').strip()
    if not description:
        description = "(Đang cập nhật tóm tắt nội dung)"
    desc = tpl.replace("{description}", description)
    desc = desc.replace("{cn_title}", cn_title)
    desc = desc.replace("{title}", title)
    desc = desc.replace("{author}", author)
    desc = desc.replace("{category}", category)
    return desc

def build_playlist_title(story: dict) -> str:
    """
    Sinh tiêu đề Danh sách phát YouTube theo chuẩn: 'Trạng thái | Tên truyện'
    Ưu tiên lấy trạng thái từ story, nếu 'Chưa rõ' thì trích xuất từ tên thư mục (folder).
    """
    if not story:
        return ""
    custom_pl = (story.get('playlist_title') or '').strip()
    if custom_pl:
        return custom_pl

    status = (story.get('status') or '').strip()
    title = (story.get('title') or '').strip()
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
# CÁC TIỆN ÍCH CHUẨN HÓA VĂN BẢN & MATCHING THÔNG MINH
# =====================================================================
def strip_accents(s):
    if not s: return ""
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn').replace('đ', 'd').replace('Đ', 'D')

def clean_display_title(s):
    if not s: return ""
    s = re.sub(r'^[\[(]?(?:hoàn\s*thành|đang\s*ra|tạm\s*ngưng|chưa\s*rõ|full)[\])]?\s*[-|:]\s*', '', s, flags=re.I)
    s = re.sub(r'^[\[(]?(?:full|lấp\s*hố)[\])]?\s*[-|:]\s*', '', s, flags=re.I)
    s = re.sub(r'\s*\(\s*(?:cả\s*bộ|full|lấp\s*hố)[^)]*\)', '', s, flags=re.I)
    s = re.sub(r'\s*\[\s*(?:cả\s*bộ|full|lấp\s*hố)[^\]]*\]', '', s, flags=re.I)
    return s.strip()

def normalize_for_matching(s):
    if not s: return ""
    s = clean_display_title(s)
    s = re.sub(r'\b(?:tập|chap|chapter|phần|audio|truyện|full|mới nhất|review|cực hay|hay nhất)\b', ' ', s, flags=re.I)
    s = re.sub(r'[^\w\s]', ' ', s, flags=re.UNICODE)
    s = strip_accents(s).lower()
    return re.sub(r'\s+', ' ', s).strip()

def compute_similarity(str1, str2):
    n1 = normalize_for_matching(str1)
    n2 = normalize_for_matching(str2)
    if not n1 or not n2: return 0.0
    if n1 == n2: return 1.0
    if n1 in n2 or n2 in n1:
        len_ratio = min(len(n1), len(n2)) / max(len(n1), len(n2))
        if len_ratio > 0.6: return 0.9 + 0.1 * len_ratio

    t1 = " ".join(sorted(n1.split()))
    t2 = " ".join(sorted(n2.split()))
    if t1 == t2: return 0.95
    
    sm = SequenceMatcher(None, n1, n2).ratio()
    sm_tokens = SequenceMatcher(None, t1, t2).ratio()
    return max(sm, sm_tokens)

def is_valid_novel_playlist(title, exclude_keywords):
    t = title.strip().lower()
    for ex in exclude_keywords:
        ex_l = ex.strip().lower()
        if ex_l and (t == ex_l or (ex_l in t and len(t) <= len(ex_l) + 6)):
            return False
    return True

def build_original_novel_url(host, book_id):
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

# =====================================================================
# ENGINE LẤY THÔNG TIN SANGTACVIET (STV FETCHING ENGINE)
# =====================================================================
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
                m_author = soup.find('meta', {'property': 'og:novel:author'}) or soup.find('meta', {'name': 'og:novel:author'})
                author = m_author['content'].strip() if m_author else ''

                m_st = soup.find('meta', {'property': 'og:novel:status'}) or soup.find('meta', {'name': 'og:novel:status'})
                status = m_st['content'].strip() if m_st else ''
                if status.lower() in ['còn tiếp', 'đang ra', 'tiếp tục']:
                    status_clean = 'Đang ra'
                elif status.lower() in ['hoàn thành', 'đã hoàn thành', 'toàn bản']:
                    status_clean = 'Hoàn thành'
                else:
                    status_clean = status

                m_cat = soup.find('meta', {'property': 'og:novel:category'}) or soup.find('meta', {'name': 'og:novel:category'})
                category = m_cat['content'].strip() if m_cat else ''

                # Ưu tiên lấy tóm tắt đầy đủ 100% từ thẻ div#book-sumary (thay vì og:description bị cắt bằng dấu ...)
                sum_div = soup.find('div', id='book-sumary') or soup.find(id='book-sumary')
                if sum_div:
                    desc = sum_div.get_text(separator='\n', strip=True)
                    desc = re.sub(r'\n{3,}', '\n\n', desc).strip()
                else:
                    m_desc = soup.find('meta', {'property': 'og:description'}) or soup.find('meta', {'name': 'description'})
                    desc = m_desc['content'].strip() if m_desc else ''

                cn_title = ''
                cn_author = ''
                origin_url = ''
                thumb = ''

                m_bi = re.search(r'var\s+bookinfo\s*=\s*(\{.*?\});', resp.text)
                if m_bi:
                    try:
                        bi = json.loads(m_bi.group(1))
                        cn_title = bi.get('name', '').strip()
                        cn_author = bi.get('author', '').strip()
                        b_host = bi.get('host', '')
                        b_id = bi.get('id', '')
                        thumb = bi.get('thumb', '')
                        origin_url = build_original_novel_url(b_host, b_id)
                    except Exception:
                        pass

                clean_stv_url = url
                if not clean_stv_url.startswith('http'):
                    clean_stv_url = f"https://sangtacviet.pro{path}"

                if not origin_url and clean_stv_url:
                    origin_url = extract_origin_from_url(clean_stv_url)

                return {
                    'author': author or cn_author,
                    'cn_title': cn_title,
                    'cn_author': cn_author,
                    'status': status_clean,
                    'category': category,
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
# ENGINE QUÉT THƯ MỤC CỤC BỘ & ĐỐI SOÁT LOCAL (SIÊU TỐC VỚI SCANDIR & CACHE MTIME)
# =====================================================================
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
        return None

    # 1. Đếm số chương nhanh
    max_c = 0
    for f in txt_files:
        nums = [int(n) for n in re.findall(r'\d+', f)]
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

    match_prefix = re.match(
        r'^[\[(]?(hoàn\s*thành|đang\s*ra|tạm\s*ngưng|chưa\s*rõ|full)[\])]?\s*[-|:]\s*(.+)$',
        fn_clean,
        re.IGNORECASE
    )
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

    return {
        "folder": folder_name,
        "title": clean_title,
        "chapters": max(max_c, len(txt_files)),
        "txt_count": len(txt_files),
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
    Quét siêu tốc kịch bản audio bằng os.scandir và bộ đệm mtime (0.012s)
    """
    stories = []
    if not os.path.exists(base_dir):
        return stories

    stv_cache = load_stv_cache()
    scan_cache = load_scan_cache()
    known_set = set(known_folders) if known_folders else set()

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

        cached_item = scan_cache.get(f_name)
        if cached_item and abs(cached_item.get('mtime', 0) - curr_mtime) < 0.001:
            story = dict(cached_item['data'])
        else:
            story = parse_single_folder(f_entry, stv_cache)
            if story:
                scan_cache[f_name] = {
                    "mtime": curr_mtime,
                    "data": story
                }
                cache_updated = True

        if story:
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
            self.progress.emit(5, "Bắt đầu quét thư mục kịch bản máy...")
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
# ENGINE XUẤT EXCEL & CSV BÁO CÁO TRỰC TIẾP
# =====================================================================
def export_excel_and_csv(stories, excel_path=None, csv_path=None):
    cfg = APP_CONFIG
    ex_path = excel_path or cfg.get("excel_export_path", r"E:\dulieu edit\audioYT\Danh_Sach_Kiem_Soat_Truyen_KichBanAudio.xlsx")
    c_path = csv_path or cfg.get("csv_export_path", r"E:\dulieu edit\audioYT\Danh_Sach_Kiem_Soat_Truyen_KichBanAudio.csv")

    try:
        os.makedirs(os.path.dirname(ex_path), exist_ok=True)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Kiem_Soat_Kich_Ban"
        ws.views.sheetView[0].showGridLines = True

        headers = [
            "STT", "Ngày Cào", "Tên Truyện", "Số Chương", "Số Tập YT",
            "Tiến Độ", "Trạng Thái YT", "Kênh YouTube", "Tác Giả",
            "Tên Tiếng Trung", "Thể Loại", "Link Nguồn STV", "Link Gốc CN", "Playlist YouTube", "Thư Mục Máy"
        ]
        ws.append(headers)

        header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
        thin_border = Border(
            left=Side(style='thin', color='E5E7EB'),
            right=Side(style='thin', color='E5E7EB'),
            top=Side(style='thin', color='E5E7EB'),
            bottom=Side(style='thin', color='E5E7EB')
        )

        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for r_idx, s in enumerate(stories, 2):
            is_pub = s.get('is_published', False)
            is_drop = s.get('is_dropped', False)
            if is_drop:
                pub_txt = "BỎ ĐĂNG"
            elif is_pub:
                pub_txt = "ĐÃ ĐĂNG"
            else:
                pub_txt = "CHƯA LÀM"

            row_data = [
                r_idx - 1,
                s.get('crawl_date', ''),
                s.get('title', ''),
                s.get('chapters', 0),
                s.get('yt_video_count', 0),
                s.get('status', 'Chưa rõ'),
                pub_txt,
                s.get('channel', '—'),
                s.get('author', ''),
                s.get('cn_title', ''),
                s.get('category', ''),
                s.get('source_link', ''),
                s.get('origin_link', ''),
                s.get('playlist_link', ''),
                s.get('folder', '')
            ]
            ws.append(row_data)

            for col_idx in range(1, len(headers) + 1):
                cell = ws.cell(row=r_idx, column=col_idx)
                cell.font = Font(name="Segoe UI", size=10)
                cell.border = thin_border
                cell.alignment = Alignment(vertical="center")

                if col_idx in [1, 2, 4, 5, 6, 7, 8]:
                    cell.alignment = Alignment(horizontal="center", vertical="center")

                if col_idx == 7: # Đăng YouTube
                    if is_drop:
                        cell.font = Font(name="Segoe UI", size=10, bold=True, color="6B7280")
                    elif is_pub:
                        cell.font = Font(name="Segoe UI", size=10, bold=True, color="059669")
                    else:
                        cell.font = Font(name="Segoe UI", size=10, bold=True, color="DC2626")

        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = min(max(max_len + 3, 10), 45)

        wb.save(ex_path)
    except Exception as e:
        print(f"Lỗi xuất Excel: {e}")

    try:
        os.makedirs(os.path.dirname(c_path), exist_ok=True)
        import csv
        with open(c_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                "STT", "Ngay_Cao", "Ten_Truyen", "So_Chuong", "So_Tap_YT",
                "Tien_Do", "Trang_Thai_YT", "Kenh", "Tac_Gia",
                "Ten_Tieng_Trung", "The_Loai", "Link_STV", "Link_Goc_CN", "Playlist_YT", "Thu_Muc"
            ])
            for idx, s in enumerate(stories, 1):
                is_pub = s.get('is_published', False)
                is_drop = s.get('is_dropped', False)
                if is_drop:
                    pub_str = "BỎ ĐĂNG"
                elif is_pub:
                    pub_str = "ĐÃ ĐĂNG"
                else:
                    pub_str = "CHƯA LÀM"

                writer.writerow([
                    idx,
                    s.get('crawl_date', ''),
                    s.get('title', ''),
                    s.get('chapters', 0),
                    s.get('yt_video_count', 0),
                    s.get('status', ''),
                    pub_str,
                    s.get('channel', ''),
                    s.get('author', ''),
                    s.get('cn_title', ''),
                    s.get('category', ''),
                    s.get('source_link', ''),
                    s.get('origin_link', ''),
                    s.get('playlist_link', ''),
                    s.get('folder', '')
                ])
    except Exception as e:
        print(f"Lỗi xuất CSV: {e}")

# =====================================================================
# THREAD TIẾN TRÌNH: ĐỒNG BỘ YOUTUBE (YOUTUBE SYNC THREAD SIÊU TỐC)
# =====================================================================
_FAST_HTTP_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Accept-Language': 'vi,en-US;q=0.9,en;q=0.8'
}

def fetch_single_pl_count_fast(pl_id):
    """Lấy số lượng video của playlist nhanh qua HTTP nhẹ nhàng"""
    url = f"https://www.youtube.com/playlist?list={pl_id}"
    try:
        import urllib.request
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
            channels = cfg.get("channels_sync", DEFAULT_CONFIG["channels_sync"])
            exclude_keywords = cfg.get("exclude_keywords", DEFAULT_CONFIG["exclude_keywords"])

            self.progress.emit(5, "Đang kết nối YouTube lấy danh sách playlist...")
            all_stubs = []
            ydl_opts = {'extract_flat': True, 'quiet': True, 'no_warnings': True}

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                for ch in channels:
                    self.progress.emit(12, f"Đang quét danh sách phát của {ch['name']}...")
                    try:
                        res = ydl.extract_info(ch['url'], download=False)
                        for e in res.get('entries', []):
                            e['channel_name'] = ch['name']
                            all_stubs.append(e)
                    except Exception as ex:
                        print(f"Lỗi quét kênh {ch['name']}: {ex}")

            valid_stubs = [s for s in all_stubs if is_valid_novel_playlist(s.get('title', ''), exclude_keywords)]
            tot = len(valid_stubs)
            self.progress.emit(35, f"Tìm thấy {tot} playlist truyện hợp lệ. Đang kiểm tra chi tiết...")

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

                    if idx % 20 == 0:
                        pct = 35 + int((idx / max(tot, 1)) * 30)
                        self.progress.emit(pct, f"Đang đồng bộ playlist: {idx}/{tot}...")

            # Quét số tập chính xác bằng Fast Counter cho các playlist còn thiếu video_count
            missing_counts = [pid for pid, pl in cache.items() if not pl.get('video_count') or pl.get('video_count') == 0]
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

            video_cache = {}
            if os.path.exists(YT_VIDEO_DATA_FILE):
                try:
                    with open(YT_VIDEO_DATA_FILE, 'r', encoding='utf-8') as f:
                        video_cache = json.load(f)
                except Exception:
                    pass

            self.progress.emit(85, "Đang đối soát thông minh với kịch bản máy & bóc tách Link Gốc...")

            stories = scan_local_audio_dir(cfg.get("base_audio_dir", DEFAULT_CONFIG["base_audio_dir"]))
            
            old_info_map = {s['folder']: s for s in self.current_stories}
            for s in stories:
                f_name = s['folder']
                if f_name in old_info_map:
                    old = old_info_map[f_name]
                    if not s['author'] and old.get('author'): s['author'] = old['author']
                    if not s['cn_title'] and old.get('cn_title'): s['cn_title'] = old['cn_title']
                    if not s['source_link'] and old.get('source_link'): s['source_link'] = old['source_link']
                    if not s.get('origin_link') and old.get('origin_link'): s['origin_link'] = old['origin_link']
                    if old.get('is_dropped'): s['is_dropped'] = True

            for s in stories:
                best_match = None
                best_score = 0.0
                st_name = s['title']

                for pl_id, pl_data in cache.items():
                    pl_title = pl_data.get('title', '')
                    score = compute_similarity(st_name, pl_title)
                    if score > best_score and score >= 0.70:
                        best_score = score
                        best_match = pl_data

                if best_match:
                    s['is_published'] = True
                    s['is_dropped'] = False
                    s['channel'] = best_match.get('channel', '—')
                    s['playlist_link'] = best_match.get('url', '')
                    s['playlist_title'] = best_match.get('title', '')
                    s['yt_video_count'] = best_match.get('video_count', 0)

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
                            if any(dom in v_source.lower() for dom in ['fanqie', 'sfacg', 'qidian', 'piaotia', 'biquge']) and not s.get('origin_link'):
                                s['origin_link'] = v_source
                            if ('sangtacviet' in v_source.lower() or 'sitruyencv' in v_source.lower()) and not s.get('source_link'):
                                s['source_link'] = normalize_stv_url(v_source)

                if s.get('source_link'):
                    s['source_link'] = normalize_stv_url(s['source_link'])
                    if not s.get('origin_link'):
                        s['origin_link'] = extract_origin_from_url(s['source_link'])

            with open(DB_FILE, 'w', encoding='utf-8') as f:
                json.dump(stories, f, ensure_ascii=False, indent=2)

            alt_db = r"AudioTY_Workspace/caidataudio/truyen_database.json"
            if os.path.exists(os.path.dirname(alt_db)):
                try:
                    with open(alt_db, 'w', encoding='utf-8') as f:
                        json.dump(stories, f, ensure_ascii=False, indent=2)
                except Exception:
                    pass

            cfg['last_sync_yt'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            save_config(cfg)

            export_excel_and_csv(stories)

            self.progress.emit(100, "Đồng bộ YouTube hoàn tất!")
            self.finished.emit(stories, f"Đã đồng bộ thành công {len(cache)} danh sách phát và đối soát {len(stories)} bộ truyện!")

        except Exception as e:
            self.error.emit(str(e))

# =====================================================================
# THREAD TIẾN TRÌNH: ĐỒNG BỘ SANGTACVIET (STV SYNC THREAD)
# =====================================================================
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

            alt_db = r"AudioTY_Workspace/caidataudio/truyen_database.json"
            if os.path.exists(os.path.dirname(alt_db)):
                try:
                    with open(alt_db, 'w', encoding='utf-8') as f:
                        json.dump(self.stories, f, ensure_ascii=False, indent=2)
                except Exception:
                    pass
            alt_cache = r"AudioTY_Workspace/caidataudio/stv_cache.json"
            if os.path.exists(os.path.dirname(alt_cache)):
                try:
                    with open(alt_cache, 'w', encoding='utf-8') as f:
                        json.dump(cache, f, ensure_ascii=False, indent=2)
                except Exception:
                    pass

            cfg['last_sync_stv'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            save_config(cfg)

            export_excel_and_csv(self.stories)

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
# HỘP THOẠI CHỈNH SỬA THÔNG TIN TRUYỆN (EDIT STORY DIALOG)
# =====================================================================
class EditStoryWidget(QWidget):
    """
    Giao diện Chỉnh sửa Truyện dạng Lớp Trên (Upper Layer View)
    Hiển thị đè lên bảng danh sách truyện, khi lưu hoặc thoát sẽ mở lại lớp dưới.
    """
    saved = pyqtSignal(dict)
    cancelled = pyqtSignal()
    deleted = pyqtSignal(dict)

    def __init__(self, story=None, parent=None):
        super().__init__(parent)
        self.story = story or {}
        self._fetch_thread = None
        self.init_ui()
        if story:
            self.load_story(story)

    def init_ui(self):
        main_vbox = QVBoxLayout(self)
        main_vbox.setContentsMargins(12, 12, 12, 12)
        main_vbox.setSpacing(10)

        # ---------------- 1. HEADER BAR TRÊN CÙNG ----------------
        header_bar = QHBoxLayout()
        header_bar.setSpacing(12)

        self.btn_back = QPushButton("⬅ Quay Lại Danh Sách (Esc)")
        self.btn_back.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_back.setToolTip("Quay lại bảng danh sách truyện (Phím tắt: ESC)")
        self.btn_back.setStyleSheet("""
            QPushButton {
                background-color: #1e1e2d;
                border: 1px solid #3b3b54;
                color: #e2e8f0;
                font-weight: bold;
                font-size: 12px;
                padding: 7px 16px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #2d2d42;
                border-color: #38bdf8;
                color: #38bdf8;
            }
        """)
        self.btn_back.clicked.connect(self.on_cancel_clicked)
        header_bar.addWidget(self.btn_back)

        self.lbl_header_title = QLabel("✏️ CHỈNH SỬA THÔNG TIN TRUYỆN & MÔ TẢ ĐĂNG VIDEO")
        self.lbl_header_title.setStyleSheet("color: #38bdf8; font-size: 15px; font-weight: bold;")
        header_bar.addWidget(self.lbl_header_title)

        header_bar.addStretch()

        self.lbl_header_badge = QLabel("")
        self.lbl_header_badge.setStyleSheet("color: #94a3b8; font-size: 12px; font-weight: bold;")
        header_bar.addWidget(self.lbl_header_badge)

        self.btn_header_save = QPushButton("💾 Lưu Thay Đổi")
        self.btn_header_save.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_header_save.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                border: 1px solid #38bdf8;
                color: #ffffff;
                font-weight: bold;
                font-size: 12px;
                padding: 7px 18px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)
        self.btn_header_save.clicked.connect(self.save_data)
        header_bar.addWidget(self.btn_header_save)

        main_vbox.addLayout(header_bar)

        # ---------------- 2. KHUNG CUỘN CHỨA NỘI DUNG ----------------
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea {
                background-color: transparent;
                border: none;
            }
            QScrollBar:vertical {
                border: none;
                background-color: #12131a;
                width: 10px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background-color: #2d2d42;
                min-height: 25px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #38bdf8;
            }
        """)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(4, 4, 4, 4)
        content_layout.setSpacing(10)

        # ---------------- FORM NHẬP LIỆU CHÍNH ----------------
        form_frame = QFrame()
        form_frame.setStyleSheet("""
            QFrame {
                background-color: #171822;
                border: 1px solid #282a3a;
                border-radius: 8px;
                padding: 8px;
            }
            QLabel {
                color: #cbd5e1;
                font-weight: 600;
                font-size: 12px;
            }
            QLineEdit, QTextEdit, QComboBox {
                background-color: #101118;
                border: 1px solid #323548;
                border-radius: 6px;
                padding: 6px 10px;
                color: #ffffff;
                font-size: 12px;
            }
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus {
                border: 1px solid #38bdf8;
            }
        """)
        form_vbox = QVBoxLayout(form_frame)
        form = QFormLayout()
        form.setSpacing(8)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        # 1. Tên Truyện Hán Việt
        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("Tên truyện Hán Việt / Tiếng Việt...")
        self.txt_title.textChanged.connect(self.update_previews)
        self.txt_title.textChanged.connect(self.on_status_or_title_changed)
        form.addRow("Tên Truyện (Hán Việt):", self.txt_title)

        # 2. Tác Giả
        self.txt_author = QLineEdit()
        self.txt_author.setPlaceholderText("Tên tác giả truyện...")
        self.txt_author.textChanged.connect(self.update_previews)
        form.addRow("Tác Giả:", self.txt_author)

        # 3. Tên Tiếng Trung (Gốc)
        self.txt_cn_title = QLineEdit()
        self.txt_cn_title.setPlaceholderText("Tên gốc tiếng Trung...")
        self.txt_cn_title.textChanged.connect(self.update_previews)
        form.addRow("Tên Tiếng Trung:", self.txt_cn_title)

        # 4. Thể Loại (Category)
        self.txt_category = QLineEdit()
        self.txt_category.setPlaceholderText("Ví dụ: Huyền huyễn, Tiên hiệp, Đô thị, Hệ thống, Xuyên qua...")
        self.txt_category.textChanged.connect(self.update_previews)
        form.addRow("Thể Loại:", self.txt_category)

        # 5. Link Nguồn STV
        self.txt_source = QLineEdit()
        self.txt_source.setPlaceholderText("https://sangtacviet.pro/truyen/...")
        self.txt_source.editingFinished.connect(self.on_source_changed)

        self.btn_fetch_stv = QPushButton("🌐 Lấy Dữ Liệu STV")
        self.btn_fetch_stv.setObjectName("BtnSTV")
        self.btn_fetch_stv.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_fetch_stv.setToolTip("Kết nối SangTacViet lấy Tác giả, Tên gốc, Thể loại, Tóm tắt & Link gốc TQ")
        self.btn_fetch_stv.setStyleSheet("""
            QPushButton {
                background-color: #0369a1;
                border: 1px solid #38bdf8;
                color: #ffffff;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #0284c7;
            }
        """)
        self.btn_fetch_stv.clicked.connect(self.fetch_stv_data)

        btn_open_source = QPushButton("🔗 Mở STV")
        btn_open_source.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_open_source.setStyleSheet("background-color: #1e1e2d; border: 1px solid #3b3b54; color: #e2e8f0; padding: 6px 12px; border-radius: 5px;")
        btn_open_source.clicked.connect(self.open_source_url)

        h_source = QHBoxLayout()
        h_source.addWidget(self.txt_source, stretch=1)
        h_source.addWidget(self.btn_fetch_stv)
        h_source.addWidget(btn_open_source)
        form.addRow("Link Nguồn STV:", h_source)

        # 6. Link Gốc China
        self.txt_origin = QLineEdit()
        self.txt_origin.setPlaceholderText("https://fanqienovel.com/page/... hoặc https://book.sfacg.com/...")
        self.txt_origin.editingFinished.connect(self.on_origin_changed)
        self.txt_origin.textChanged.connect(self.update_previews)

        btn_detect_origin = QPushButton("🔍 Tự Tìm Link Gốc")
        btn_detect_origin.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_detect_origin.setStyleSheet("background-color: #0f766e; border: 1px solid #14b8a6; color: #ffffff; font-weight: bold; padding: 6px 12px; border-radius: 5px;")
        btn_detect_origin.setToolTip("Tự động trích xuất link truyện gốc từ SangTacViet hoặc mô tả video trên YouTube")
        btn_detect_origin.clicked.connect(self.auto_detect_origin)

        btn_open_origin = QPushButton("🇨🇳 Mở Gốc TQ")
        btn_open_origin.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_open_origin.setStyleSheet("background-color: #1e1e2d; border: 1px solid #3b3b54; color: #e2e8f0; padding: 6px 12px; border-radius: 5px;")
        btn_open_origin.clicked.connect(self.open_origin_url)

        h_origin = QHBoxLayout()
        h_origin.addWidget(self.txt_origin, stretch=1)
        h_origin.addWidget(btn_detect_origin)
        h_origin.addWidget(btn_open_origin)
        form.addRow("Link Gốc China (TQ):", h_origin)

        # 7. Tóm Tắt Truyện
        self.txt_desc = QTextEdit()
        self.txt_desc.setPlaceholderText("Nội dung tóm tắt cốt truyện bóc tách từ SangTacViet hoặc nhập chỉnh sửa...")
        self.txt_desc.setFixedHeight(85)
        self.txt_desc.textChanged.connect(self.update_previews)
        form.addRow("Tóm Tắt Truyện:", self.txt_desc)

        # 8. TIẾN ĐỘ TRUYỆN (Tách dòng riêng biệt - Không bị đè chữ!)
        self.combo_status = QComboBox()
        self.combo_status.addItems(["Hoàn thành", "Đang ra", "Tạm ngưng", "Chưa rõ"])
        self.combo_status.currentTextChanged.connect(self.on_status_or_title_changed)
        form.addRow("Tiến Độ Truyện:", self.combo_status)

        # 9. TRẠNG THÁI ĐĂNG YOUTUBE (Tách dòng riêng biệt - Rõ ràng!)
        self.combo_publish = QComboBox()
        self.combo_publish.addItems(["⏳ Chưa làm / Chưa đăng", "✅ Đã đăng YouTube", "🚫 Bỏ không đăng"])
        form.addRow("Trạng Thái Đăng YT:", self.combo_publish)

        # 10. Tên Danh Sách Phát (trạng thái | tên truyện)
        self.txt_playlist_title = QLineEdit()
        self.txt_playlist_title.setPlaceholderText("trạng thái | tên truyện (Ví dụ: Hoàn thành | Tên truyện)")
        self.txt_playlist_title.setStyleSheet("color: #38bdf8; font-weight: bold; background-color: #101118;")

        btn_copy_title_small = QPushButton("📋 Copy Tên")
        btn_copy_title_small.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_copy_title_small.setStyleSheet("background-color: #0369a1; border: 1px solid #38bdf8; color: #ffffff; font-weight: bold; padding: 6px 14px; border-radius: 5px;")
        btn_copy_title_small.setToolTip("Sao chép tên danh sách phát dạng 'Trạng thái | Tên truyện'")
        btn_copy_title_small.clicked.connect(self.copy_playlist_title)

        h_pl_title = QHBoxLayout()
        h_pl_title.addWidget(self.txt_playlist_title, stretch=1)
        h_pl_title.addWidget(btn_copy_title_small)
        form.addRow("Tên DS Phát (YT):", h_pl_title)

        # 11. Playlist YouTube
        self.txt_playlist = QLineEdit()
        self.txt_playlist.setPlaceholderText("https://www.youtube.com/playlist?list=...")
        self.txt_playlist.textChanged.connect(self.update_previews)

        btn_open_yt = QPushButton("▶ Mở YT")
        btn_open_yt.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_open_yt.setStyleSheet("background-color: #1e1e2d; border: 1px solid #3b3b54; color: #e2e8f0; padding: 6px 12px; border-radius: 5px;")
        btn_open_yt.clicked.connect(self.open_yt_url)

        h_yt = QHBoxLayout()
        h_yt.addWidget(self.txt_playlist, stretch=1)
        h_yt.addWidget(btn_open_yt)
        form.addRow("Playlist YouTube:", h_yt)

        # 12. Thư Mục Máy
        self.txt_folder = QLineEdit()
        self.txt_folder.setReadOnly(True)
        self.txt_folder.setStyleSheet("color: #94a3b8; background-color: #101118;")

        btn_open_dir = QPushButton("📁 Mở Thư Mục")
        btn_open_dir.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_open_dir.setStyleSheet("background-color: #1e1e2d; border: 1px solid #3b3b54; color: #e2e8f0; padding: 6px 12px; border-radius: 5px;")
        btn_open_dir.clicked.connect(self.open_local_folder)

        h_folder = QHBoxLayout()
        h_folder.addWidget(self.txt_folder, stretch=1)
        h_folder.addWidget(btn_open_dir)
        form.addRow("Thư Mục Máy:", h_folder)

        form_vbox.addLayout(form)
        content_layout.addWidget(form_frame)

        # ---------------- KHU VỰC COPY MÔ TẢ & PREVIEW ----------------
        copy_box = QFrame()
        copy_box.setStyleSheet("""
            QFrame {
                background-color: #171822;
                border: 1px solid #282a3a;
                border-radius: 8px;
                padding: 8px;
            }
        """)
        copy_layout = QVBoxLayout(copy_box)
        copy_layout.setContentsMargins(10, 8, 10, 8)
        copy_layout.setSpacing(8)

        # Hàng nút Copy 1-Click
        h_copy_btns = QHBoxLayout()
        h_copy_btns.setSpacing(10)

        self.btn_copy_pl_title_btn = QPushButton("🏷️ Copy Tên DS Phát")
        self.btn_copy_pl_title_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_pl_title_btn.setToolTip("Sao chép tên danh sách phát chuẩn: 'Trạng thái | Tên truyện'")
        self.btn_copy_pl_title_btn.setStyleSheet("""
            QPushButton {
                background-color: #0369a1;
                border: 1px solid #38bdf8;
                color: #ffffff;
                font-weight: bold;
                font-size: 11px;
                padding: 8px 14px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #0284c7;
            }
        """)
        self.btn_copy_pl_title_btn.clicked.connect(self.copy_playlist_title)
        h_copy_btns.addWidget(self.btn_copy_pl_title_btn, stretch=1)

        self.btn_copy_playlist = QPushButton("📋 Copy Mô Tả Playlist (REA)")
        self.btn_copy_playlist.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_playlist.setToolTip("Ghép Tóm tắt + Thông tin truyện (Tên gốc, Hán Việt, Tác giả, Thể loại) để dán vào Playlist YT hoặc REA (E:\\Code\\rea-main)")
        self.btn_copy_playlist.setStyleSheet("""
            QPushButton {
                background-color: #4c1d95;
                border: 1px solid #8b5cf6;
                color: #ffffff;
                font-weight: bold;
                font-size: 11px;
                padding: 8px 14px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #5b21b6;
            }
        """)
        self.btn_copy_playlist.clicked.connect(self.copy_playlist_desc)
        h_copy_btns.addWidget(self.btn_copy_playlist, stretch=1)

        self.btn_copy_video = QPushButton("📋 Copy Mô Tả Video (YT)")
        self.btn_copy_video.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_video.setToolTip("Tự động điền dữ liệu vào mẫu mô tả video chuẩn kênh Shu và copy vào Clipboard")
        self.btn_copy_video.setStyleSheet("""
            QPushButton {
                background-color: #065f46;
                border: 1px solid #10b981;
                color: #ffffff;
                font-weight: bold;
                font-size: 11px;
                padding: 8px 14px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #047857;
            }
        """)
        self.btn_copy_video.clicked.connect(self.copy_video_desc)
        h_copy_btns.addWidget(self.btn_copy_video, stretch=1)

        copy_layout.addLayout(h_copy_btns)

        # Thông báo trạng thái copy
        self.lbl_copy_status = QLabel("")
        self.lbl_copy_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_copy_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")
        copy_layout.addWidget(self.lbl_copy_status)

        # Tab xem trước
        self.tabs_preview = QTabWidget()
        self.tabs_preview.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #282a3a;
                background-color: #12131a;
                border-radius: 4px;
            }
            QTabBar::tab {
                background-color: #1e1e2d;
                color: #94a3b8;
                padding: 5px 14px;
                margin-right: 4px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #282a3a;
                color: #38bdf8;
                font-weight: bold;
            }
        """)

        # Tab 1: Video Preview
        self.preview_video = QTextEdit()
        self.preview_video.setReadOnly(True)
        self.preview_video.setFixedHeight(130)
        self.preview_video.setStyleSheet("background-color: #0e0f15; color: #cbd5e1; font-family: Consolas, monospace; font-size: 11px;")
        self.tabs_preview.addTab(self.preview_video, "👁️ Xem trước Mô Tả Video (YouTube)")

        # Tab 2: Playlist & REA Preview
        self.preview_playlist = QTextEdit()
        self.preview_playlist.setReadOnly(True)
        self.preview_playlist.setFixedHeight(130)
        self.preview_playlist.setStyleSheet("background-color: #0e0f15; color: #cbd5e1; font-family: Consolas, monospace; font-size: 11px;")
        self.tabs_preview.addTab(self.preview_playlist, "👁️ Xem trước Mô Tả Playlist / Phân Tích REA")

        copy_layout.addWidget(self.tabs_preview)
        content_layout.addWidget(copy_box)

        scroll.setWidget(content_widget)
        main_vbox.addWidget(scroll, stretch=1)

        # ---------------- 3. FOOTER ACTIONS ----------------
        btn_box = QHBoxLayout()
        btn_box.setSpacing(12)

        btn_delete = QPushButton("🗑️ Xóa Khỏi Danh Sách")
        btn_delete.setObjectName("BtnDeleteStory")
        btn_delete.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_delete.setToolTip("Gỡ bỏ bộ truyện này khỏi danh sách quản lý")
        btn_delete.setStyleSheet("""
            QPushButton#BtnDeleteStory {
                background-color: #450a0a;
                border: 1px solid #ef4444;
                color: #fee2e2;
                font-weight: bold;
                padding: 8px 16px;
                border-radius: 6px;
            }
            QPushButton#BtnDeleteStory:hover {
                background-color: #991b1b;
                border-color: #f87171;
            }
        """)
        btn_delete.clicked.connect(self.on_delete_clicked)
        btn_box.addWidget(btn_delete)

        btn_box.addStretch()

        btn_cancel = QPushButton("Hủy Bỏ (Esc)")
        btn_cancel.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #1e1e2d;
                border: 1px solid #3b3b54;
                color: #cbd5e1;
                font-weight: bold;
                padding: 8px 18px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #2d2d42;
                color: #ffffff;
            }
        """)
        btn_cancel.clicked.connect(self.on_cancel_clicked)
        btn_box.addWidget(btn_cancel)

        btn_save = QPushButton("💾 Lưu Thay Đổi")
        btn_save.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        btn_save.setStyleSheet("""
            QPushButton {
                background-color: #0284c7;
                border: 1px solid #38bdf8;
                color: #ffffff;
                font-weight: bold;
                padding: 8px 24px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """)
        btn_save.clicked.connect(self.save_data)
        btn_box.addWidget(btn_save)

        main_vbox.addLayout(btn_box)

    def load_story(self, story: dict):
        """Nạp dữ liệu truyện vào form hiển thị"""
        self.story = story
        self.txt_title.setText(story.get('title', ''))
        self.txt_author.setText(story.get('author', ''))
        self.txt_cn_title.setText(story.get('cn_title', ''))
        self.txt_category.setText(story.get('category', ''))
        
        raw_source = story.get('source_link', '')
        self.txt_source.setText(normalize_stv_url(raw_source) if raw_source else '')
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

        t_title = story.get('title', 'Chưa đặt tên')
        self.lbl_header_title.setText(f"✏️ CHỈNH SỬA: {t_title[:45]}...")
        pub_tag = "✅ ĐÃ ĐĂNG" if story.get('is_published') else ("🚫 BỎ ĐĂNG" if story.get('is_dropped') else "⏳ CHƯA LÀM")
        self.lbl_header_badge.setText(f"[{pub_tag}]")

        self.lbl_copy_status.setText("")
        self.update_previews()

    def build_current_story_dict(self):
        return {
            'title': self.txt_title.text().strip(),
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
            t = self.txt_title.text().strip()
            self.txt_playlist_title.setText(f"{st} | {t}")
        self.update_previews()

    def copy_playlist_title(self):
        val = self.txt_playlist_title.text().strip()
        if not val:
            val = f"{self.combo_status.currentText()} | {self.txt_title.text().strip()}"
        QApplication.clipboard().setText(val)
        self.lbl_copy_status.setText(f"✅ Đã copy TÊN DANH SÁCH PHÁT: '{val}' vào Clipboard!")
        self.lbl_copy_status.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: bold;")

    def update_previews(self):
        st = self.build_current_story_dict()
        v_desc = build_video_description(st)
        p_desc = build_playlist_description(st)
        self.preview_video.setPlainText(v_desc)
        self.preview_playlist.setPlainText(p_desc)

    def copy_video_desc(self):
        st = self.build_current_story_dict()
        txt = build_video_description(st)
        QApplication.clipboard().setText(txt)
        self.lbl_copy_status.setText("✅ Đã sao chép MÔ TẢ VIDEO YOUTUBE vào Clipboard!")
        self.lbl_copy_status.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")

    def copy_playlist_desc(self):
        st = self.build_current_story_dict()
        txt = build_playlist_description(st)
        QApplication.clipboard().setText(txt)
        self.lbl_copy_status.setText("✅ Đã sao chép MÔ TẢ PLAYLIST (PHÂN TÍCH REA) vào Clipboard!")
        self.lbl_copy_status.setStyleSheet("color: #a78bfa; font-size: 11px; font-weight: bold;")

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
        show_info_box(
            self, "Cập Nhật STV Thành Công",
            f"Đã lấy thông tin thành công từ SangTacViet:\n\n"
            f"• Tác giả: {self.txt_author.text()}\n"
            f"• Tên tiếng Trung: {self.txt_cn_title.text()}\n"
            f"• Thể loại: {self.txt_category.text()}\n"
            f"• Nguồn gốc TQ: {self.txt_origin.text()}"
        )

    def _on_fetch_stv_failed(self, story, err_msg):
        self.btn_fetch_stv.setEnabled(True)
        self.btn_fetch_stv.setText("🌐 Lấy Dữ Liệu STV")
        self.lbl_copy_status.setText(f"❌ Không tìm thấy: {err_msg}")
        self.lbl_copy_status.setStyleSheet("color: #f87171; font-size: 11px;")
        show_warning_box(self, "Không Tìm Thấy STV", f"{err_msg}")

    def on_delete_clicked(self):
        if show_confirm_box(
            self, "Xác Nhận Xóa Truyện",
            f"Bạn có chắc muốn xóa bộ truyện '{self.story.get('title')}' khỏi danh sách quản lý không?\n\n"
            f"(File kịch bản audio trên máy tính vẫn được giữ nguyên an toàn).",
            default_yes=False
        ):
            self.deleted.emit(self.story)

    def on_cancel_clicked(self):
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
                from tools.quanlytruyen.cauhinh.thietlap import YT_VIDEO_DATA_FILE, YT_DATA_FILE, CAIDATAUDIO_DIR
            except ImportError:
                from cauhinh.thietlap import YT_VIDEO_DATA_FILE, YT_DATA_FILE, CAIDATAUDIO_DIR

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

    def save_data(self):
        self.story['title'] = self.txt_title.text().strip()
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
# HỘP THOẠI CÀI ĐẶT ĐƯỜNG DẪN & KÊNH (SETTINGS DIALOG)
# =====================================================================
class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚙️ Cài Đặt Hệ Thống Quản Lý Truyện")
        self.setFixedSize(620, 420)
        self.setStyleSheet("""
            QDialog {
                background-color: #12131a;
                color: #e2e8f0;
                font-family: 'Segoe UI', Arial;
            }
            QLabel {
                color: #94a3b8;
                font-weight: bold;
                font-size: 12px;
            }
            QLineEdit {
                background-color: #1e1f2b;
                border: 1px solid #323548;
                border-radius: 6px;
                padding: 6px 10px;
                color: #ffffff;
            }
            QPushButton {
                background-color: #262838;
                border: 1px solid #3a3d54;
                border-radius: 6px;
                padding: 7px 16px;
                color: #ffffff;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #373b52;
            }
            QPushButton#BtnSave {
                background-color: #0284c7;
                border: 1px solid #38bdf8;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        form = QFormLayout()
        form.setSpacing(12)

        cfg = APP_CONFIG

        box_dir = QHBoxLayout()
        self.txt_dir = QLineEdit(cfg.get("base_audio_dir", ""))
        box_dir.addWidget(self.txt_dir)
        btn_browse_dir = QPushButton("📂 Chọn")
        btn_browse_dir.clicked.connect(self.browse_dir)
        box_dir.addWidget(btn_browse_dir)
        form.addRow("Thư Mục Kịch Bản:", box_dir)

        box_ex = QHBoxLayout()
        self.txt_excel = QLineEdit(cfg.get("excel_export_path", ""))
        box_ex.addWidget(self.txt_excel)
        btn_browse_ex = QPushButton("💾 Chọn")
        btn_browse_ex.clicked.connect(self.browse_excel)
        box_ex.addWidget(btn_browse_ex)
        form.addRow("Đường Dẫn Excel:", box_ex)

        stv_cfg = cfg.get("stv_config", {})
        self.txt_stv_ip = QLineEdit(stv_cfg.get("server_ip", "103.82.20.93"))
        form.addRow("IP Máy Chủ STV:", self.txt_stv_ip)

        ch_list = cfg.get("channels_sync", [])
        ch_text = ", ".join(c.get('name', '') for c in ch_list)
        lbl_ch = QLabel(f"Đang đồng bộ: {ch_text}")
        lbl_ch.setStyleSheet("color: #38bdf8;")
        form.addRow("Kênh YouTube:", lbl_ch)

        layout.addLayout(form)
        layout.addStretch()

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

    def browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục KichBanAudio", self.txt_dir.text())
        if d: self.txt_dir.setText(os.path.normpath(d))

    def browse_excel(self):
        f, _ = QFileDialog.getSaveFileName(self, "Chọn Nơi Lưu Báo Cáo Excel", self.txt_excel.text(), "Excel Files (*.xlsx)")
        if f: self.txt_excel.setText(os.path.normpath(f))

    def save_settings(self):
        APP_CONFIG["base_audio_dir"] = self.txt_dir.text().strip()
        APP_CONFIG["excel_export_path"] = self.txt_excel.text().strip()
        if "stv_config" not in APP_CONFIG: APP_CONFIG["stv_config"] = {}
        APP_CONFIG["stv_config"]["server_ip"] = self.txt_stv_ip.text().strip()
        save_config(APP_CONFIG)
        self.accept()

# =====================================================================
# GIAO DIỆN CHÍNH (MAIN APP WINDOW)
# =====================================================================
class QuanLyTruyenApp(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.stories = []
        self.filtered_stories = []
        self.init_ui()
        self.load_data()

    def init_ui(self):
        self.setWindowTitle("Quản Lý & Kiểm Soát Kịch Bản Truyện Audio (Story Manager Pro All-In-One)")
        self.resize(1380, 840)
        self.setStyleSheet("""
            QWidget {
                background-color: #0f1015;
                color: #e2e8f0;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 13px;
            }
            QFrame#HeaderCard {
                background-color: #181822;
                border: 1px solid #2d2d3f;
                border-radius: 8px;
                padding: 10px;
            }
            QLabel#CardTitle {
                color: #94a3b8;
                font-size: 11px;
                font-weight: bold;
                text-transform: uppercase;
            }
            QLabel#CardValue {
                font-size: 22px;
                font-weight: bold;
            }
            QLineEdit, QComboBox {
                background-color: #1e1e2d;
                border: 1px solid #3b3b54;
                border-radius: 6px;
                padding: 6px 12px;
                color: #ffffff;
                font-size: 13px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #38bdf8;
            }
            QPushButton {
                background-color: #27273a;
                border: 1px solid #3e3e58;
                border-radius: 6px;
                padding: 7px 14px;
                color: #ffffff;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3b3b55;
                border-color: #60a5fa;
            }
            QPushButton#BtnQuickPending {
                background-color: rgba(245, 158, 11, 0.15);
                border: 1px solid #f59e0b;
                color: #fbbf24;
                padding: 8px 18px;
            }
            QPushButton#BtnQuickPending:hover {
                background-color: rgba(245, 158, 11, 0.3);
            }
            QPushButton#BtnQuickDone {
                background-color: rgba(56, 189, 248, 0.15);
                border: 1px solid #38bdf8;
                color: #38bdf8;
                padding: 8px 18px;
            }
            QPushButton#BtnQuickDone:hover {
                background-color: rgba(56, 189, 248, 0.3);
            }
            QPushButton#BtnQuickDropped {
                background-color: rgba(148, 163, 184, 0.15);
                border: 1px solid #94a3b8;
                color: #cbd5e1;
                padding: 8px 18px;
            }
            QPushButton#BtnQuickDropped:hover {
                background-color: rgba(148, 163, 184, 0.3);
            }
            QPushButton#BtnMarkPublished {
                background-color: #065f46;
                border: 1px solid #34d399;
                color: #ffffff;
            }
            QPushButton#BtnMarkPublished:hover {
                background-color: #047857;
            }
            QPushButton#BtnMarkDropped {
                background-color: #334155;
                border: 1px solid #64748b;
                color: #ffffff;
            }
            QPushButton#BtnMarkDropped:hover {
                background-color: #475569;
            }
            QPushButton#BtnDeleteDirect {
                background-color: #450a0a;
                border: 1px solid #ef4444;
                color: #fee2e2;
            }
            QPushButton#BtnDeleteDirect:hover {
                background-color: #991b1b;
                border-color: #f87171;
            }
            QPushButton#BtnPrimary {
                background-color: #0284c7;
                border: 1px solid #38bdf8;
                color: #ffffff;
            }
            QPushButton#BtnPrimary:hover {
                background-color: #0369a1;
            }
            QPushButton#BtnSuccess {
                background-color: #059669;
                border: 1px solid #34d399;
                color: #ffffff;
            }
            QPushButton#BtnSuccess:hover {
                background-color: #047857;
            }
            QPushButton#BtnSTV {
                background-color: #0d9488;
                border: 1px solid #2dd4bf;
                color: #ffffff;
            }
            QPushButton#BtnSTV:hover {
                background-color: #0f766e;
            }
            QTableWidget {
                background-color: #13131c;
                alternate-background-color: #181824;
                border: 1px solid #28283c;
                border-radius: 8px;
                gridline-color: #232334;
                selection-background-color: #1e3a5f;
                selection-color: #ffffff;
            }
            QHeaderView::section {
                background-color: #1a1a28;
                color: #94a3b8;
                padding: 8px;
                font-weight: bold;
                border: 1px solid #232334;
            }
        """)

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

        self.card_total = self.create_metric_card("📚 TỔNG TRUYỆN TRÊN MÁY", "0", "#38bdf8")
        self.card_total.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_total.setToolTip("Click để xem toàn bộ danh sách truyện")
        self.card_total.mousePressEvent = lambda e: self.set_quick_filter(0)
        cards_layout.addWidget(self.card_total)

        self.card_published = self.create_metric_card("✅ ĐÃ ĐĂNG YOUTUBE", "0", "#34d399")
        self.card_published.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_published.setToolTip("Click để lọc các truyện ĐÃ ĐĂNG lên YouTube")
        self.card_published.mousePressEvent = lambda e: self.set_quick_filter(2)
        cards_layout.addWidget(self.card_published)

        self.card_pending = self.create_metric_card("⏳ CHƯA LÀM (CẦN LÀM)", "0", "#f59e0b")
        self.card_pending.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_pending.setToolTip("Click để lọc ngay các truyện CHƯA ĐĂNG để làm video khỏi sót")
        self.card_pending.mousePressEvent = lambda e: self.set_quick_filter(1)
        cards_layout.addWidget(self.card_pending)

        self.card_dropped = self.create_metric_card("🚫 BỎ KHÔNG ĐĂNG", "0", "#94a3b8")
        self.card_dropped.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_dropped.setToolTip("Click để lọc các truyện BỎ KHÔNG ĐĂNG video")
        self.card_dropped.mousePressEvent = lambda e: self.set_quick_filter(3)
        cards_layout.addWidget(self.card_dropped)

        self.card_ch1 = self.create_metric_card("🔴 @ShuShuneAudio", "0", "#f43f5e")
        self.card_ch1.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_ch1.setToolTip("Click để lọc truyện kênh @ShuShuneAudio")
        self.card_ch1.mousePressEvent = lambda e: self.filter_by_channel("@ShuShuneAudio")
        cards_layout.addWidget(self.card_ch1)

        self.card_ch2 = self.create_metric_card("🟣 @Shu.otaku.t", "0", "#c084fc")
        self.card_ch2.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.card_ch2.setToolTip("Click để lọc truyện kênh @Shu.otaku.t")
        self.card_ch2.mousePressEvent = lambda e: self.filter_by_channel("@Shu.otaku.t")
        cards_layout.addWidget(self.card_ch2)

        main_layout.addLayout(cards_layout)

        # 2. QUICK FILTER BAR (4 nút: Tất cả | Chưa làm | Đã đăng | Bỏ không đăng)
        quick_bar = QHBoxLayout()
        quick_bar.setSpacing(10)

        lbl_quick = QLabel("⚡ LỌC NHANH:")
        lbl_quick.setStyleSheet("color: #94a3b8; font-weight: bold;")
        quick_bar.addWidget(lbl_quick)

        self.btn_quick_all = QPushButton("📚 Tất Cả Truyện")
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

        quick_bar.addStretch()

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
        self.search_input.textChanged.connect(self.apply_filter)
        toolbar.addWidget(self.search_input, stretch=3)

        self.combo_yt_status = QComboBox()
        self.combo_yt_status.addItems(["Tất cả trạng thái", "⏳ Chỉ truyện CHƯA ĐĂNG", "✅ Đã đăng YouTube", "🚫 Bỏ không đăng"])
        self.combo_yt_status.currentIndexChanged.connect(self.apply_filter)
        toolbar.addWidget(self.combo_yt_status, stretch=1)

        self.combo_channel = QComboBox()
        self.combo_channel.addItems(["Tất cả kênh", "@ShuShuneAudio", "@Shu.otaku.t", "Chưa đăng"])
        self.combo_channel.currentIndexChanged.connect(self.apply_filter)
        toolbar.addWidget(self.combo_channel, stretch=1)

        self.combo_story_status = QComboBox()
        self.combo_story_status.addItems(["Tất cả tiến độ", "Hoàn thành", "Đang ra", "Tạm ngưng", "Chưa rõ"])
        self.combo_story_status.currentIndexChanged.connect(self.apply_filter)
        toolbar.addWidget(self.combo_story_status, stretch=1)

        self.btn_sync_yt = QPushButton("🔄 Đồng Bộ YT")
        self.btn_sync_yt.setObjectName("BtnPrimary")
        self.btn_sync_yt.setToolTip("Quét playlist YouTube và đối soát thông minh với truyện trên máy")
        self.btn_sync_yt.clicked.connect(self.start_sync_youtube)
        toolbar.addWidget(self.btn_sync_yt)

        self.btn_rescan_local = QPushButton("📂 Quét Ổ Đĩa")
        self.btn_rescan_local.setToolTip("Quét lại thư mục KichBanAudio, tự động nhận diện truyện mới & lấy trạng thái từ tên thư mục")
        self.btn_rescan_local.clicked.connect(lambda: self.rescan_local(show_msg=True))
        toolbar.addWidget(self.btn_rescan_local)

        self.btn_export = QPushButton("💾 Xuất Báo Cáo")
        self.btn_export.setObjectName("BtnSuccess")
        self.btn_export.setToolTip("Xuất bảng kiểm soát ra Excel & CSV")
        self.btn_export.clicked.connect(self.export_excel)
        toolbar.addWidget(self.btn_export)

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

        # 4. MAIN TABLE WIDGET (12 Cột, Ngày Cào mới nhất lên đầu, Link Gốc CN & Clickable)
        self.table = QTableWidget()
        self.table.setColumnCount(12)
        self.table.setHorizontalHeaderLabels([
            "Ngày Cào", "Tên Truyện", "Số Chương", "Số Tập YT",
            "Tiến Độ", "Trạng Thái YT", "Kênh", "Tác Giả", 
            "Tên Tiếng Trung", "Link Nguồn STV", "Link Gốc CN", "Playlist YT"
        ])
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)
        self.table.doubleClicked.connect(self.on_table_double_clicked)
        self.table.cellClicked.connect(self.on_cell_clicked)

        h_header = self.table.horizontalHeader()
        h_header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents) # Date
        h_header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)          # Title
        h_header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents) # Chapters
        h_header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents) # YT Videos
        h_header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents) # Status
        h_header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents) # YT Status
        h_header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents) # Channel
        h_header.setSectionResizeMode(7, QHeaderView.ResizeMode.Interactive)      # Author
        h_header.setSectionResizeMode(8, QHeaderView.ResizeMode.Interactive)      # CN Title
        h_header.setSectionResizeMode(9, QHeaderView.ResizeMode.Interactive)      # Source STV
        h_header.setSectionResizeMode(10, QHeaderView.ResizeMode.Interactive)     # Origin Link CN
        h_header.setSectionResizeMode(11, QHeaderView.ResizeMode.Interactive)     # Playlist
        self.table.verticalHeader().setVisible(False)

        main_layout.addWidget(self.table)

        # 5. BOTTOM BAR
        bottom_bar = QHBoxLayout()
        hint_label = QLabel("💡 Mẹo: Bấm vào Link Nguồn / Link Gốc CN / Playlist để mở ngay web | Chuột phải để mở thư mục kịch bản hoặc chỉnh sửa.")
        hint_label.setStyleSheet("color: #64748b; font-size: 12px; font-style: italic;")
        bottom_bar.addWidget(hint_label)

        self.btn_edit_direct = QPushButton("✏️ Chỉnh Sửa Truyện")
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

        bottom_bar.addSpacing(10)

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
        bottom_bar.addWidget(self.btn_copy_video_direct)

        self.btn_copy_title_direct = QPushButton("🏷️ Copy Tên Playlist")
        self.btn_copy_title_direct.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.btn_copy_title_direct.setToolTip("Sao chép nhanh Tên Playlist dạng 'Trạng thái | Tên truyện' (Ví dụ: Hoàn thành | Tên truyện)")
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
        bottom_bar.addWidget(self.btn_copy_title_direct)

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
        bottom_bar.addWidget(self.btn_copy_pl_direct)

        bottom_bar.addSpacing(10)

        self.btn_open_origin_direct = QPushButton("🇨🇳 Mở Link Gốc TQ")
        self.btn_open_origin_direct.setToolTip("Mở trang truyện gốc Trung Quốc (Fanqie, SFACG, Qidian...) trong trình duyệt")
        self.btn_open_origin_direct.clicked.connect(self.open_selected_origin)
        bottom_bar.addWidget(self.btn_open_origin_direct)

        self.btn_open_folder_direct = QPushButton("📂 Mở Thư Mục Kịch Bản")
        self.btn_open_folder_direct.clicked.connect(self.open_selected_folder)
        bottom_bar.addWidget(self.btn_open_folder_direct)

        self.btn_open_yt_direct = QPushButton("▶️ Mở YouTube Playlist")
        self.btn_open_yt_direct.clicked.connect(self.open_selected_yt)
        bottom_bar.addWidget(self.btn_open_yt_direct)

        main_layout.addLayout(bottom_bar)
        self.view_stack.addWidget(self.page_list)

        # ---------------- LỚP TRÊN (PAGE 1): CHỈNH SỬA THÔNG TIN & MÔ TẢ ----------------
        self.page_edit = EditStoryWidget(parent=self)
        self.page_edit.saved.connect(self.on_edit_story_saved)
        self.page_edit.cancelled.connect(self.on_edit_story_cancelled)
        self.page_edit.deleted.connect(self.on_edit_story_deleted)
        self.view_stack.addWidget(self.page_edit)

        self.view_stack.setCurrentIndex(0)

    def create_metric_card(self, title, val_str, color_hex):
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

    def set_quick_filter(self, mode):
        self.combo_yt_status.setCurrentIndex(mode)
        self.combo_channel.setCurrentIndex(0)
        self.apply_filter()

    def filter_by_channel(self, channel_name):
        idx = self.combo_channel.findText(channel_name)
        if idx >= 0:
            self.combo_channel.setCurrentIndex(idx)
        self.combo_yt_status.setCurrentIndex(0)
        self.apply_filter()

    def on_cell_clicked(self, row, col):
        if col in [9, 10, 11]:
            item = self.table.item(row, col)
            if item:
                target_url = item.data(Qt.ItemDataRole.UserRole) or item.text()
                if target_url and str(target_url).startswith('http'):
                    webbrowser.open(str(target_url))

    def load_data(self):
        if not os.path.exists(DB_FILE):
            self.lbl_status.setText("Chưa tìm thấy database lưu trữ, đang quét thư mục máy...")
            self.rescan_local(show_msg=False)
            return

        try:
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                self.stories = json.load(f)
            # Luôn sắp xếp Ngày Cào mới nhất lên trên đầu
            self.stories.sort(key=lambda s: str(s.get('crawl_date') or ''), reverse=True)
            self.lbl_status.setText(f"Đã tải {len(self.stories)} bộ truyện từ dữ liệu lưu trữ.")
            self.apply_filter()
            self.update_kpi_metrics()
        except Exception as e:
            self.lbl_status.setText(f"Lỗi tải dữ liệu: {e}")

    def update_kpi_metrics(self):
        total = len(self.stories)
        published = sum(1 for s in self.stories if s.get('is_published'))
        dropped = sum(1 for s in self.stories if s.get('is_dropped'))
        pending = sum(1 for s in self.stories if not s.get('is_published') and not s.get('is_dropped'))
        ch1 = sum(1 for s in self.stories if s.get('channel') == "@ShuShuneAudio")
        ch2 = sum(1 for s in self.stories if s.get('channel') == "@Shu.otaku.t")

        self.card_total.lbl_val.setText(str(total))
        self.card_published.lbl_val.setText(str(published))
        self.card_pending.lbl_val.setText(str(pending))
        if hasattr(self, 'card_dropped'):
            self.card_dropped.lbl_val.setText(str(dropped))
        self.card_ch1.lbl_val.setText(str(ch1))
        self.card_ch2.lbl_val.setText(str(ch2))

        self.btn_quick_all.setText(f"📚 Tất Cả Truyện ({total})")
        self.btn_quick_pending.setText(f"⏳ CHƯA LÀM ({pending}) 🔥")
        self.btn_quick_done.setText(f"✅ ĐÃ ĐĂNG YOUTUBE ({published})")
        if hasattr(self, 'btn_quick_dropped'):
            self.btn_quick_dropped.setText(f"🚫 BỎ ĐĂNG ({dropped})")

    def apply_filter(self):
        kw = self.search_input.text().strip().lower()
        yt_mode = self.combo_yt_status.currentIndex()
        ch_filter = self.combo_channel.currentText()
        st_filter = self.combo_story_status.currentText()

        self.filtered_stories = []
        for s in self.stories:
            if kw:
                t_str = f"{s.get('title','')} {s.get('author','')} {s.get('cn_title','')} {s.get('folder','')} {s.get('source_link','')} {s.get('origin_link','')}".lower()
                if kw not in t_str and kw not in strip_accents(t_str):
                    continue

            is_pub = s.get('is_published', False)
            is_drop = s.get('is_dropped', False)
            # yt_mode: 0: Tất cả, 1: Chưa làm, 2: Đã đăng, 3: Bỏ không đăng
            if yt_mode == 1 and (is_pub or is_drop):
                continue
            if yt_mode == 2 and not is_pub:
                continue
            if yt_mode == 3 and not is_drop:
                continue

            if ch_filter != "Tất cả kênh":
                if ch_filter == "Chưa đăng" and is_pub:
                    continue
                elif ch_filter != "Chưa đăng" and s.get('channel') != ch_filter:
                    continue

            if st_filter != "Tất cả tiến độ":
                if st_filter.lower() not in s.get('status', '').lower():
                    continue

            self.filtered_stories.append(s)

        # Luôn sắp xếp Ngày Cào mới nhất xuống dần ở TẤT CẢ các bộ lọc
        self.filtered_stories.sort(key=lambda s: str(s.get('crawl_date') or ''), reverse=True)

        self.render_table()

    def render_table(self):
        self.table.setRowCount(len(self.filtered_stories))
        for row_idx, s in enumerate(self.filtered_stories):
            # 0. Date (Cột đầu tiên)
            it_date = QTableWidgetItem(s.get('crawl_date', ''))
            it_date.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row_idx, 0, it_date)

            # 1. Title
            title_text = s.get('title', '')
            is_drop = s.get('is_dropped', False)
            if is_drop:
                title_text = f"🚫 [BỎ] {title_text}"
            elif s.get('is_new'):
                title_text = f"✨ [MỚI] {title_text}"
            it_title = QTableWidgetItem(title_text)
            it_title.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            if is_drop:
                it_title.setForeground(QColor("#94a3b8"))
                it_title.setFont(QFont("Segoe UI", 9, italic=True))
            elif s.get('is_new'):
                it_title.setForeground(QColor("#38bdf8"))
            self.table.setItem(row_idx, 1, it_title)

            # 2. Chapters
            ch_count = s.get('chapters', 0)
            ch_str = str(ch_count) if ch_count > 0 else "—"
            it_ch = QTableWidgetItem(ch_str)
            it_ch.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row_idx, 2, it_ch)

            # 3. YT Video Count
            yt_cnt = s.get('yt_video_count', 0)
            it_yt_cnt = QTableWidgetItem(str(yt_cnt) if yt_cnt > 0 else "—")
            it_yt_cnt.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if yt_cnt > 0 and ch_count > 0:
                if yt_cnt < ch_count:
                    it_yt_cnt.setForeground(QColor("#fbbf24"))
                else:
                    it_yt_cnt.setForeground(QColor("#34d399"))
            self.table.setItem(row_idx, 3, it_yt_cnt)

            # 4. Status
            status = s.get('status', 'Chưa rõ')
            it_st = QTableWidgetItem(status)
            it_st.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if "hoàn thành" in status.lower():
                it_st.setForeground(QColor("#34d399"))
            elif "đang ra" in status.lower():
                it_st.setForeground(QColor("#fbbf24"))
            elif "tạm ngưng" in status.lower():
                it_st.setForeground(QColor("#fb923c"))
            self.table.setItem(row_idx, 4, it_st)

            # 5. YT Status
            is_pub = s.get('is_published', False)
            if is_drop:
                yt_txt = "🚫 BỎ ĐĂNG"
                it_yt = QTableWidgetItem(yt_txt)
                it_yt.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                it_yt.setForeground(QColor("#94a3b8"))
                it_yt.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            elif is_pub:
                yt_txt = "✅ ĐÃ ĐĂNG"
                it_yt = QTableWidgetItem(yt_txt)
                it_yt.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                it_yt.setForeground(QColor("#34d399"))
                it_yt.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            else:
                yt_txt = "⏳ CHƯA LÀM"
                it_yt = QTableWidgetItem(yt_txt)
                it_yt.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                it_yt.setForeground(QColor("#ef4444"))
                it_yt.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
            self.table.setItem(row_idx, 5, it_yt)

            # 6. Channel
            ch = s.get('channel', '—')
            it_ch_name = QTableWidgetItem(ch)
            it_ch_name.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if ch == "@ShuShuneAudio":
                it_ch_name.setForeground(QColor("#f43f5e"))
            elif ch == "@Shu.otaku.t":
                it_ch_name.setForeground(QColor("#c084fc"))
            self.table.setItem(row_idx, 6, it_ch_name)

            # 7. Author
            self.table.setItem(row_idx, 7, QTableWidgetItem(s.get('author', '')))

            # 8. Chinese Title
            self.table.setItem(row_idx, 8, QTableWidgetItem(s.get('cn_title', '')))

            # 9. Source link STV
            raw_src = s.get('source_link', '')
            full_src = normalize_stv_url(raw_src) if raw_src else ''
            display_src = full_src
            if full_src:
                if 'sangtacviet.pro/truyen/' in full_src:
                    display_src = "🌐 STV: " + full_src.split('sangtacviet.pro/truyen/')[-1].strip('/')
                elif 'sitruyencv.com' in full_src:
                    display_src = "🌐 SiTruyen: " + full_src.split('sitruyencv.com/')[-1].strip('/')
            else:
                display_src = "—"

            it_src = QTableWidgetItem(display_src)
            it_src.setData(Qt.ItemDataRole.UserRole, full_src)
            if full_src.startswith('http'):
                it_src.setForeground(QColor("#60a5fa"))
                it_src.setToolTip(f"🌐 Click chuột để mở SangTacViet:\n{full_src}")
            self.table.setItem(row_idx, 9, it_src)

            # 10. Origin link CN (Link Gốc Trung Quốc)
            orig = s.get('origin_link', '')
            badge = get_china_source_badge(orig) if orig else ""
            display_orig = badge if badge else (orig if orig else "—")
            
            it_orig = QTableWidgetItem(display_orig)
            it_orig.setData(Qt.ItemDataRole.UserRole, orig)
            if orig.startswith('http'):
                it_orig.setForeground(QColor("#34d399"))
                it_orig.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
                it_orig.setToolTip(f"🇨🇳 Click chuột để mở trang truyện gốc Trung Quốc:\n{orig}")
            self.table.setItem(row_idx, 10, it_orig)

            # 11. Playlist YT link
            pl = s.get('playlist_link', '')
            display_pl = "▶ Playlist" if pl.startswith('http') else "—"
            it_pl = QTableWidgetItem(display_pl)
            it_pl.setData(Qt.ItemDataRole.UserRole, pl)
            it_pl.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if pl.startswith('http'):
                it_pl.setForeground(QColor("#38bdf8"))
                it_pl.setToolTip(f"▶ Click chuột để mở YouTube Playlist:\n{pl}")
            self.table.setItem(row_idx, 11, it_pl)

        yt_mode = self.combo_yt_status.currentIndex()
        mode_text = "Tất cả"
        if yt_mode == 1: mode_text = "CHƯA LÀM (CHƯA ĐĂNG YT)"
        elif yt_mode == 2: mode_text = "ĐÃ ĐĂNG YOUTUBE"
        self.lbl_status.setText(f"Đang xem: [{mode_text}] • Hiển thị {len(self.filtered_stories)} / {len(self.stories)} bộ truyện.")

    def get_selected_story(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.filtered_stories):
            return self.filtered_stories[row]
        return None

    def on_table_double_clicked(self, index):
        self.edit_selected_story()

    def edit_selected_story(self):
        story = self.get_selected_story()
        if not story: return
        self.page_edit.load_story(story)
        self.view_stack.setCurrentIndex(1)

    def on_edit_story_saved(self, updated_story):
        self.view_stack.setCurrentIndex(0)
        self.save_and_refresh_after_change(f"Đã cập nhật thông tin truyện '{updated_story.get('title')}'.")

    def on_edit_story_cancelled(self):
        self.view_stack.setCurrentIndex(0)

    def on_edit_story_deleted(self, story):
        self.view_stack.setCurrentIndex(0)
        self.delete_story_direct(story)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if hasattr(self, 'view_stack') and self.view_stack.currentIndex() == 1:
                self.on_edit_story_cancelled()
                return
        if hasattr(self, 'view_stack') and self.view_stack.currentIndex() == 0:
            if event.key() == Qt.Key.Key_Delete:
                self.delete_selected_story()
                return
        super().keyPressEvent(event)

    def mark_selected_as_published(self):
        """Xác nhận truyện đã đăng video lên YouTube"""
        story = self.get_selected_story()
        if not story:
            QMessageBox.warning(self, "Chưa chọn truyện", "Vui lòng chọn một bộ truyện trên bảng để xác nhận Đã Đăng!")
            return

        if story.get('is_published'):
            reply = QMessageBox.question(
                self, "Trạng Thái Đã Đăng",
                f"Bộ truyện '{story.get('title')}' hiện ĐÃ ĐƯỢC ĐÁNH DẤU LÀ ĐÃ ĐĂNG.\n\n"
                f"Bạn có muốn chuyển lại về trạng thái 'CHƯA LÀM' không?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                story['is_published'] = False
                story['is_dropped'] = False
                self.save_and_refresh_after_change(f"Đã chuyển bộ truyện '{story.get('title')}' về Chưa Làm.")
            return

        story['is_published'] = True
        story['is_dropped'] = False
        if not story.get('channel') or story.get('channel') == 'Chưa đăng':
            story['channel'] = 'Đã đăng'
        self.save_and_refresh_after_change(f"Đã xác nhận ĐÃ ĐĂNG cho bộ truyện '{story.get('title')}'.")

    def mark_selected_as_dropped(self):
        """Xác nhận truyện bỏ không đăng (loại khỏi danh sách Chưa Làm)"""
        story = self.get_selected_story()
        if not story:
            QMessageBox.warning(self, "Chưa chọn truyện", "Vui lòng chọn một bộ truyện trên bảng để đánh dấu Bỏ Không Đăng!")
            return

        if story.get('is_dropped'):
            reply = QMessageBox.question(
                self, "Khôi Phục Trạng Thái",
                f"Bộ truyện '{story.get('title')}' hiện đang ở trạng thái 'BỎ KHÔNG ĐĂNG'.\n\n"
                f"Bạn có muốn khôi phục lại trạng thái 'CHƯA LÀM' không?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                story['is_dropped'] = False
                self.save_and_refresh_after_change(f"Đã khôi phục bộ truyện '{story.get('title')}' về Chưa Làm.")
            return

        reply = QMessageBox.question(
            self, "Xác Nhận Bỏ Không Đăng",
            f"Bạn có chắc muốn đánh dấu BỎ KHÔNG ĐĂNG bộ truyện:\n'{story.get('title')}'?\n\n"
            f"• Truyện sẽ tự động loại khỏi danh sách '⏳ CHƯA LÀM'.\n"
            f"• Bạn có thể xem lại bất kỳ lúc nào bằng nút lọc '🚫 BỎ KHÔNG ĐĂNG'.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes
        )
        if reply == QMessageBox.StandardButton.Yes:
            story['is_dropped'] = True
            story['is_published'] = False
            self.save_and_refresh_after_change(f"Đã đánh dấu BỎ KHÔNG ĐĂNG cho bộ truyện '{story.get('title')}'.")

    def delete_selected_story(self):
        """Xóa truyện được chọn trên bảng"""
        story = self.get_selected_story()
        if not story:
            QMessageBox.warning(self, "Chưa chọn truyện", "Vui lòng chọn một bộ truyện trên bảng để xóa!")
            return

        reply = QMessageBox.question(
            self, "Xác Nhận Xóa Truyện",
            f"Bạn có chắc chắn muốn xóa bộ truyện:\n'{story.get('title')}' khỏi danh sách quản lý không?\n\n"
            f"(Lưu ý: File kịch bản audio trên máy tính vẫn được giữ nguyên an toàn).",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.delete_story_direct(story)

    def delete_story_direct(self, story):
        """Thực hiện xóa truyện khỏi danh sách quản lý và ghi nhớ folder để không bị quét lại"""
        folder = story.get('folder', '')
        if folder:
            deleted_folders = APP_CONFIG.get("deleted_folders", [])
            if folder not in deleted_folders:
                deleted_folders.append(folder)
                APP_CONFIG["deleted_folders"] = deleted_folders
                save_config(APP_CONFIG)

        self.stories = [s for s in self.stories if s.get('folder') != folder]
        self.save_and_refresh_after_change(f"Đã xóa bộ truyện '{story.get('title')}' khỏi danh sách quản lý.")

    def save_and_refresh_after_change(self, msg=None):
        """Lưu database, xuất báo cáo và làm mới giao diện ngay lập tức"""
        try:
            with open(DB_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.stories, f, ensure_ascii=False, indent=2)

            alt_db = r"AudioTY_Workspace/caidataudio/truyen_database.json"
            if os.path.exists(os.path.dirname(alt_db)):
                try:
                    with open(alt_db, 'w', encoding='utf-8') as f:
                        json.dump(self.stories, f, ensure_ascii=False, indent=2)
                except Exception:
                    pass

            self.apply_filter()
            self.update_kpi_metrics()
            export_excel_and_csv(self.stories)
            if msg:
                self.lbl_status.setText(msg)
        except Exception as e:
            QMessageBox.warning(self, "Lỗi Lưu", f"Không thể lưu thay đổi: {e}")

    def open_selected_folder(self):
        story = self.get_selected_story()
        if not story: return
        base_dir = APP_CONFIG.get("base_audio_dir", DEFAULT_CONFIG["base_audio_dir"])
        f_name = story.get('folder', '')
        full_p = os.path.join(base_dir, f_name)
        if os.path.exists(full_p):
            os.startfile(full_p)
        else:
            QMessageBox.warning(self, "Không tìm thấy", f"Thư mục không tồn tại: {full_p}")

    def open_selected_yt(self):
        story = self.get_selected_story()
        if not story: return
        pl_url = story.get('playlist_link', '')
        if pl_url and pl_url.startswith('http'):
            webbrowser.open(pl_url)
        else:
            QMessageBox.information(self, "Chưa Làm Video", f"Bộ truyện '{story.get('title')}' hiện CHƯA ĐĂNG trên YouTube!\nBạn có thể đưa bộ này vào quy trình làm video.")

    def open_selected_origin(self):
        story = self.get_selected_story()
        if not story: return
        orig = story.get('origin_link', '')
        if orig and orig.startswith('http'):
            webbrowser.open(orig)
        else:
            QMessageBox.information(self, "Chưa Có Link Gốc", f"Bộ truyện '{story.get('title')}' hiện chưa có Link Gốc Trung Quốc!\nBạn có thể nhấn '🔍 Tự Động Lấy Link Gốc & Info STV' hoặc click đúp để chỉnh sửa và dán link.")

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

        act_pub = QAction("✅ Xác nhận ĐÃ ĐĂNG lên YouTube", self)
        act_pub.triggered.connect(self.mark_selected_as_published)
        menu.addAction(act_pub)

        act_drop = QAction("🚫 Xác nhận BỎ KHÔNG ĐĂNG (Bỏ qua)", self)
        act_drop.triggered.connect(self.mark_selected_as_dropped)
        menu.addAction(act_drop)

        act_del = QAction("🗑️ Xóa bộ truyện này khỏi danh sách", self)
        act_del.triggered.connect(self.delete_selected_story)
        menu.addAction(act_del)

        menu.addSeparator()

        act_stv_single = QAction("🌐 Tìm & Lấy Link Gốc STV cho truyện này", self)
        act_stv_single.triggered.connect(self.fetch_stv_for_selected_story)
        menu.addAction(act_stv_single)

        menu.addSeparator()

        act_folder = QAction("📂 Mở thư mục trên máy", self)
        act_folder.triggered.connect(self.open_selected_folder)
        menu.addAction(act_folder)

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

        act_copy_title = QAction("📋 Sao chép tên truyện", self)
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

        act_copy_vdesc = QAction("📋 Sao chép Mô Tả Video YouTube", self)
        act_copy_vdesc.triggered.connect(self.copy_selected_video_desc)
        menu.addAction(act_copy_vdesc)

        act_copy_pldesc = QAction("📋 Sao chép Mô Tả Playlist (Phân tích REA)", self)
        act_copy_pldesc.triggered.connect(self.copy_selected_playlist_desc)
        menu.addAction(act_copy_pldesc)

        menu.exec(self.table.viewport().mapToGlobal(pos))

    def copy_selected_playlist_title(self):
        story = self.get_selected_story()
        if not story:
            QMessageBox.warning(self, "Chưa chọn truyện", "Vui lòng chọn một bộ truyện trên bảng để copy tên playlist!")
            return
        title = story.get('playlist_title') or build_playlist_title(story)
        QApplication.clipboard().setText(title)
        self.lbl_status.setText(f"🏷️ Đã sao chép TÊN PLAYLIST: '{title}' vào Clipboard!")

    def copy_selected_video_desc(self):
        story = self.get_selected_story()
        if not story:
            QMessageBox.warning(self, "Chưa chọn truyện", "Vui lòng chọn một bộ truyện trên bảng để copy mô tả video!")
            return
        txt = build_video_description(story)
        QApplication.clipboard().setText(txt)
        self.lbl_status.setText(f"✅ Đã copy MÔ TẢ VIDEO YOUTUBE của truyện '{story.get('title')}' vào Clipboard!")

    def copy_selected_playlist_desc(self):
        story = self.get_selected_story()
        if not story:
            QMessageBox.warning(self, "Chưa chọn truyện", "Vui lòng chọn một bộ truyện trên bảng để copy mô tả playlist!")
            return
        txt = build_playlist_description(story)
        QApplication.clipboard().setText(txt)
        self.lbl_status.setText(f"✅ Đã copy MÔ TẢ PLAYLIST (PHÂN TÍCH REA) của truyện '{story.get('title')}' vào Clipboard!")

    def fetch_stv_for_selected_story(self):
        story = self.get_selected_story()
        if not story: return
        self.lbl_status.setText(f"Đang tra cứu SangTacViet cho '{story.get('title')}'...")
        
        cache = load_stv_cache()
        info = get_novel_info_stv(url=story.get('source_link'), title=story.get('title'), cache=cache, force_refresh=True)
        if info:
            if info.get('author'): story['author'] = info['author']
            if info.get('cn_title'): story['cn_title'] = info['cn_title']
            if info.get('category'): story['category'] = info['category']
            if info.get('description'): story['description'] = info['description']
            if info.get('source_link') and not story.get('source_link'): story['source_link'] = info['source_link']
            if info.get('origin_link'): story['origin_link'] = info['origin_link']
            if info.get('status') and story.get('status') in ['Chưa rõ', '']: story['status'] = info['status']
            
            save_stv_cache(cache)
            try:
                with open(DB_FILE, 'w', encoding='utf-8') as f:
                    json.dump(self.stories, f, ensure_ascii=False, indent=2)
                self.render_table()
                export_excel_and_csv(self.stories)
                QMessageBox.information(
                    self, "Cập Nhật Thành Công",
                    f"Đã cập nhật thông tin từ SangTacViet:\n\n"
                    f"• Tên truyện: {story.get('title')}\n"
                    f"• Tác giả: {story.get('author')}\n"
                    f"• Tên tiếng Trung: {story.get('cn_title')}\n"
                    f"• Thể loại: {story.get('category', '—')}\n"
                    f"• Nguồn STV: {story.get('source_link')}\n"
                    f"• Nguồn gốc TQ: {story.get('origin_link')}"
                )
            except Exception as e:
                QMessageBox.warning(self, "Lỗi Lưu", f"Lỗi lưu dữ liệu: {e}")
        else:
            QMessageBox.warning(self, "Không Tìm Thấy", f"Không tìm thấy thông tin trên SangTacViet cho bộ truyện: {story.get('title')}")

    def start_sync_stv(self):
        res = QMessageBox.question(
            self, "Xác Nhận Lấy Info & Link Gốc STV",
            "Công cụ sẽ tự động kết nối SangTacViet (qua IP máy chủ để tránh bị chặn)\n"
            "và tìm kiếm Link Nguồn, Link Gốc Trung Quốc, Tác giả & Tên tiếng Trung cho tất cả các bộ còn thiếu.\n\n"
            "Bạn có muốn tiếp tục?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if res != QMessageBox.StandardButton.Yes: return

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
        self.apply_filter()
        self.update_kpi_metrics()
        QMessageBox.information(self, "Hoàn Tất Cập Nhật STV", msg)

    def rescan_local(self, show_msg=True):
        self.btn_rescan_local.setEnabled(False)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.lbl_status.setText("Đang quét thư mục kịch bản máy (siêu tốc)...")

        base_dir = APP_CONFIG.get("base_audio_dir", DEFAULT_CONFIG["base_audio_dir"])
        known_folders = [s['folder'] for s in self.stories]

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

        deleted_set = set(APP_CONFIG.get("deleted_folders", []))
        scanned = [s for s in scanned if s.get('folder') not in deleted_set]

        old_map = {s['folder']: s for s in self.stories}
        new_count = 0
        for s in scanned:
            f = s['folder']
            if f in old_map:
                old = old_map[f]
                s['is_published'] = old.get('is_published', False)
                s['is_dropped'] = old.get('is_dropped', False)
                s['channel'] = old.get('channel', '—')
                s['playlist_link'] = old.get('playlist_link', '')
                s['playlist_title'] = old.get('playlist_title', '')
                s['yt_video_count'] = old.get('yt_video_count', 0)
                if not s['author'] and old.get('author'): s['author'] = old['author']
                if not s['cn_title'] and old.get('cn_title'): s['cn_title'] = old['cn_title']
                if not s.get('category') and old.get('category'): s['category'] = old['category']
                if not s.get('description') and old.get('description'): s['description'] = old['description']
                if not s['source_link'] and old.get('source_link'): s['source_link'] = old['source_link']
                if not s['origin_link'] and old.get('origin_link'): s['origin_link'] = old['origin_link']
            else:
                new_count += 1
                s['is_new'] = True

        self.stories = scanned
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.stories, f, ensure_ascii=False, indent=2)

        alt_db = r"AudioTY_Workspace/caidataudio/truyen_database.json"
        if os.path.exists(os.path.dirname(alt_db)):
            try:
                with open(alt_db, 'w', encoding='utf-8') as f:
                    json.dump(self.stories, f, ensure_ascii=False, indent=2)
            except Exception:
                pass

        self.apply_filter()
        self.update_kpi_metrics()

        status_msg = f"Đã quét xong: Tìm thấy {len(self.stories)} bộ truyện."
        if new_count > 0:
            status_msg += f" (Phát hiện {new_count} truyện MỚI ✨)"
        self.lbl_status.setText(status_msg)

        if show_msg:
            QMessageBox.information(self, "Quét Thành Công", f"Đã quét xong ổ đĩa siêu tốc!\n\n• Tổng số truyện: {len(self.stories)}\n• Truyện mới phát hiện: {new_count}")

    def on_scan_error(self, err_msg):
        self.progress_bar.setVisible(False)
        self.btn_rescan_local.setEnabled(True)
        self.lbl_status.setText(f"Lỗi quét thư mục: {err_msg}")
        QMessageBox.critical(self, "Lỗi Quét", f"Xảy ra lỗi khi quét thư mục:\n{err_msg}")

    def start_sync_youtube(self):
        res = QMessageBox.question(
            self, "Xác Nhận Đồng Bộ YouTube",
            "Công cụ sẽ quét danh sách phát của các kênh YouTube đã cấu hình và đối soát kịch bản.\n"
            "Sau khi quét, bạn có thể lọc ngay những bộ CHƯA LÀM để sản xuất video.\n"
            "Quá trình chạy ngầm mất khoảng 20-40 giây. Bạn có muốn tiếp tục?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if res != QMessageBox.StandardButton.Yes: return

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
        self.stories = updated_db
        self.apply_filter()
        self.update_kpi_metrics()
        QMessageBox.information(self, "Hoàn Tất Đồng Bộ YouTube", msg)

    def on_sync_error(self, err_msg):
        self.progress_bar.setVisible(False)
        self.btn_sync_yt.setEnabled(True)
        self.btn_find_missing_links.setEnabled(True)
        QMessageBox.critical(self, "Lỗi Đồng Bộ", f"Xảy ra lỗi: {err_msg}")

    def export_excel(self):
        export_excel_and_csv(self.stories)
        cfg = APP_CONFIG
        p = cfg.get("excel_export_path", "")
        QMessageBox.information(self, "Xuất Thành Công", f"Đã xuất báo cáo kiểm soát thành công tại:\n{p}")

    def open_settings(self):
        dlg = SettingsDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.load_data()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = QuanLyTruyenApp()
    window.show()
    sys.exit(app.exec())
