# -*- coding: utf-8 -*-
"""
Xưởng Âm Thanh Piper TTS Studio Pro - AudioYT Studio
Bộ chuyển đổi kịch bản văn bản thành giọng đọc trí tuệ nhân tạo (Piper ONNX / Sherpa) tốc độ cao.
Tác giả / Bản quyền: Lâm Chủ Bảo Toàn (lamchubaotoan@gmail.com)
"""

import os
import sys

# Tối ưu thiết lập luồng C++ (OpenMP & ONNX) ngay trước khi nạp thư viện
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("ONNXRUNTIME_INTEROP_NUM_THREADS", "1")

# Auto-add NVIDIA DLLs to PATH for CUDA without needing 3GB CUDA Toolkit
try:
    import site
    for sp in site.getsitepackages():
        nvidia_path = os.path.join(sp, 'nvidia')
        if os.path.exists(nvidia_path):
            for lib in ['cublas', 'cudnn', 'cuda_nvrtc', 'cufft', 'curand', 'cusolver', 'cusparse', 'cuda_runtime']:
                bin_path = os.path.join(nvidia_path, lib, 'bin')
                if os.path.exists(bin_path):
                    if hasattr(os, 'add_dll_directory'):
                        os.add_dll_directory(bin_path)
                    os.environ["PATH"] = bin_path + os.pathsep + os.environ.get("PATH", "")
except Exception:
    pass

import threading
import time
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *

try:
    import quick_input_helper
    quick_input_helper.enable_quick_input_buttons()
except Exception:
    pass


class MockVar:
    def __init__(self, value=''): self._value = value; self.callbacks = []
    def set(self, value):
        self._value = value
        for cb in self.callbacks: cb()
    def get(self): return self._value
    def trace_add(self, mode, callback): self.callbacks.append(callback)
    def trace(self, mode, callback): self.callbacks.append(callback)


def askyesnocancel(parent, title, msg):
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(msg)
    box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel)
    res = box.exec()
    if res == QMessageBox.StandardButton.Yes: return True
    elif res == QMessageBox.StandardButton.No: return False
    return None

def safe_invoke(func, *args):
    QTimer.singleShot(0, lambda: func(*args))

import subprocess
import unicodedata
import re
import gc
import json
import shutil
import io
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import datetime

try:
    import psutil
except ImportError:
    psutil = None

def debug_log(msg):
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    mem_info = ""
    if psutil:
        mem = psutil.Process().memory_info().rss / 1024 / 1024
        mem_info = f"[RAM: {mem:.1f}MB]"
    print(f"[{ts}] {mem_info} {msg}")

def purge_process_memory():
    """
    Thu hồi và giải phóng triệt để RAM không sử dụng về cho Windows OS:
    1. Thu gom rác Python qua các thế hệ.
    2. Giải phóng C runtime heap qua msvcrt._heapmin().
    3. Thu hồi toàn bộ Working Set không hoạt động về cho hệ điều hành qua EmptyWorkingSet API.
    """
    gc.collect()
    gc.collect()
    try:
        import ctypes
        try: ctypes.cdll.msvcrt._heapmin()
        except Exception: pass
        ctypes.windll.psapi.EmptyWorkingSet(ctypes.windll.kernel32.GetCurrentProcess())
    except Exception:
        pass

# ==========================================
# AUTO-INSTALL THƯ VIỆN CƠ BẢN & LAZY LOADER
# ==========================================
import sys
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
print("\n" + "="*60)
print("⚙️ KHỞI ĐỘNG HỆ THỐNG PIPER...")
print("="*60)

def install_dependencies():
    required_packages = {
        "scipy": "scipy",
        "numpy": "numpy",
        "sounddevice": "sounddevice",
        "sherpa_onnx": "sherpa-onnx",
        "onnx": "onnx",
        "psutil": "psutil"
    }
    missing = []
    for module, package in required_packages.items():
        try: __import__(module)
        except ImportError: missing.append(package)
    if missing:
        print(f"⏳ Cài đặt thư viện xử lý âm thanh: {', '.join(missing)}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", *missing])
        print("✅ Xong!\n")

install_dependencies()

class _LazyModule:
    """Nạp thư viện nặng chỉ khi thực sự cần dùng (on-demand), giúp tăng tốc khởi động app."""
    def __init__(self, name):
        self._name = name
        self._mod = None
    def __getattr__(self, attr):
        if self._mod is None:
            self._mod = __import__(self._name, fromlist=['*'])
        return getattr(self._mod, attr)

sd = _LazyModule('sounddevice')
sherpa_onnx = _LazyModule('sherpa_onnx')
onnx = _LazyModule('onnx')
wavfile = _LazyModule('scipy.io.wavfile')

# ==========================================
# CẤU HÌNH THƯ MỤC, BẢO MẬT & CONFIG Ổ ĐĨA
# ==========================================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if os.path.basename(SCRIPT_DIR) == "code":
    BASE_DIR = os.path.dirname(SCRIPT_DIR)
else:
    BASE_DIR = SCRIPT_DIR
CONFIG_FILE = os.path.join(SCRIPT_DIR, "caidataudio", "system_config.json")

def detect_piper_voices_dir(candidate=""):
    """Tự động tìm thư mục chứa các file mô hình Piper (.onnx)"""
    if candidate and os.path.exists(candidate):
        try:
            if any(f.endswith('.onnx') and not f.endswith('.sherpa.onnx') and '_sherpa.onnx' not in f
                   for f in os.listdir(candidate) if os.path.isfile(os.path.join(candidate, f))):
                return candidate
            for sub in ["Piper_Voices", "piper", "voices", "models", "onnx"]:
                subp = os.path.join(candidate, sub)
                if os.path.exists(subp) and any(f.endswith('.onnx') and not f.endswith('.sherpa.onnx') and '_sherpa.onnx' not in f
                                                for f in os.listdir(subp) if os.path.isfile(os.path.join(subp, f))):
                    return subp
        except: pass

    search_paths = []
    if candidate: search_paths.append(candidate)
    search_paths.extend([
        "C:/audioYT/Piper_Voices",
        "C:/audioYT/piper",
        os.path.join(BASE_DIR, "Piper_Voices"),
        os.path.join(BASE_DIR, "piper"),
        os.path.join(BASE_DIR, "onnx", "Piper_Voices"),
        os.path.join(BASE_DIR, "onnx"),
        "C:/audioYT/onnx"
    ])

    for p in search_paths:
        if os.path.exists(p):
            try:
                if any(f.endswith('.onnx') and not f.endswith('.sherpa.onnx') and '_sherpa.onnx' not in f
                       for f in os.listdir(p) if os.path.isfile(os.path.join(p, f))):
                    return p
                for sub in ["Piper_Voices", "piper", "voices", "models"]:
                    subp = os.path.join(p, sub)
                    if os.path.exists(subp) and any(f.endswith('.onnx') and not f.endswith('.sherpa.onnx') and '_sherpa.onnx' not in f
                                                    for f in os.listdir(subp) if os.path.isfile(os.path.join(subp, f))):
                        return subp
            except: pass
    return candidate or "C:/audioYT/Piper_Voices"

def detect_core_dir(candidate=""):
    """Tự động tìm thư mục lõi chứa piper, Piper_Voices, TempAudio"""
    # Nếu có candidate, kiểm tra trực tiếp
    if candidate and os.path.exists(candidate):
        subs = [d for d in os.listdir(candidate) if os.path.isdir(os.path.join(candidate, d))]
        known = {"piper", "Piper_Voices", "TempAudio"}
        if known & set(subs):
            return candidate
    # Tìm tự động trên các ổ đĩa
    for search_root in [candidate, "C:/audioYT", BASE_DIR, os.path.dirname(BASE_DIR)]:
        if not search_root or not os.path.exists(search_root):
            continue
        try:
            subs = set(d for d in os.listdir(search_root) if os.path.isdir(os.path.join(search_root, d)))
            known = {"piper", "Piper_Voices", "TempAudio"}
            if known & subs:
                return search_root
        except: pass
    return candidate or "C:/audioYT"

def detect_piper_bin_dir(candidate=""):
    """Tự động tìm thư mục chứa piper.exe và espeak-ng-data"""
    if candidate and os.path.exists(candidate):
        if os.path.exists(os.path.join(candidate, "piper.exe")) or os.path.exists(os.path.join(candidate, "espeak-ng-data")):
            return candidate
        for sub in ["piper", "onnx/piper", "bin"]:
            subp = os.path.join(candidate, sub)
            if os.path.exists(os.path.join(subp, "piper.exe")) or os.path.exists(os.path.join(subp, "espeak-ng-data")):
                return subp

    search_paths = []
    if candidate: search_paths.append(candidate)
    search_paths.extend([
        "C:/audioYT/piper",
        os.path.join(BASE_DIR, "piper"),
        os.path.join(BASE_DIR, "onnx", "piper")
    ])

    for p in search_paths:
        if os.path.exists(p) and (os.path.exists(os.path.join(p, "piper.exe")) or os.path.exists(os.path.join(p, "espeak-ng-data"))):
            return p
    return candidate or "C:/audioYT/piper"

def load_system_config():
    cfg = {}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        except Exception: pass

    # Tận dụng cấu hình đã lưu nếu thư mục tồn tại, tránh quét ổ đĩa đa đường dẫn
    piper_voices = cfg.get("PIPER", "")
    if not piper_voices or not os.path.exists(piper_voices):
        piper_voices = detect_piper_voices_dir(piper_voices)

    piper_bin = cfg.get("PIPER_BIN", "")
    if not piper_bin or not os.path.exists(piper_bin):
        piper_bin = detect_piper_bin_dir(piper_bin)

    raw_temp = str(cfg.get("TEMP") or "").strip()
    if not raw_temp:
        raw_temp = "C:/audioYT/TempAudio" if os.path.exists("C:/audioYT") else os.path.join(BASE_DIR, "TempAudio")
    cfg["TEMP"] = raw_temp

    cfg["PIPER"] = piper_voices
    cfg["PIPER_BIN"] = piper_bin
    cfg["INPUT"] = str(cfg.get("INPUT") or "").strip() or os.path.join(BASE_DIR, "KichBanAudio")
    cfg["OUTPUT"] = str(cfg.get("OUTPUT") or "").strip() or os.path.join(BASE_DIR, "Audioxuatkichban")
    return cfg

def save_system_config(new_cfg):
    global SYS_CFG, DIRS
    # Phòng thủ: Tuyệt đối không cho phép ghi đè chuỗi rỗng vào các đường dẫn cốt lõi
    sanitized_cfg = {}
    for k, v in new_cfg.items():
        if k in ("TEMP", "INPUT", "OUTPUT", "PIPER", "PIPER_BIN", "CORE_DIR"):
            if v and str(v).strip():
                sanitized_cfg[k] = str(v).strip()
        else:
            sanitized_cfg[k] = v

    SYS_CFG.update(sanitized_cfg)
    for k, d_key in [("INPUT", "INPUT"), ("OUTPUT", "OUTPUT"), ("TEMP", "TEMP"), ("PIPER", "PIPER"), ("PIPER_BIN", "PIPER_BIN")]:
        if k in sanitized_cfg and sanitized_cfg[k]:
            DIRS[d_key] = sanitized_cfg[k]
    os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(SYS_CFG, f, ensure_ascii=False, indent=4)
    except Exception as e:
        debug_log(f"Lỗi save_system_config: {e}")

SYS_CFG = load_system_config()

DIRS = {
    "INPUT": str(SYS_CFG.get("INPUT") or "").strip() or os.path.join(BASE_DIR, "KichBanAudio"),
    "OUTPUT": str(SYS_CFG.get("OUTPUT") or "").strip() or os.path.join(BASE_DIR, "Audioxuatkichban"),
    "TEMP": str(SYS_CFG.get("TEMP") or "").strip() or ("C:/audioYT/TempAudio" if os.path.exists("C:/audioYT") else os.path.join(BASE_DIR, "TempAudio")),
    "PIPER": str(SYS_CFG.get("PIPER") or "").strip() or "C:/audioYT/Piper_Voices",
    "PIPER_BIN": str(SYS_CFG.get("PIPER_BIN") or "").strip() or "C:/audioYT/piper"
}
try:
    os.makedirs(DIRS["TEMP"], exist_ok=True)
except Exception:
    pass

# Không tự động tạo trước các thư mục rỗng khi khởi động (chỉ tạo khi người dùng xuất file hoặc thao tác)
PIPER_EXE = os.path.join(DIRS["PIPER_BIN"], "piper.exe")
SESSION_FILE = os.path.join(SCRIPT_DIR, "caidataudio", "session_data.json")
EXPORT_HISTORY_FILE = os.path.join(SCRIPT_DIR, "caidataudio", "lich_su_xuat_audio.json")

# ==========================================
# HÀM TIỆN ÍCH TỐI ƯU HÓA
# ==========================================
def convert_piper_to_sherpa(model_path):
    json_path = model_path + ".json"
    tokens_path = model_path + ".tokens"
    sherpa_model_path = model_path + ".sherpa.onnx"

    # 1. Tạo tokens.txt nếu chưa có
    if not os.path.exists(tokens_path) and os.path.exists(json_path):
        with open(json_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        id_map = config.get("phoneme_id_map", {})
        token_to_id = {}
        for token, ids in id_map.items():
            token_to_id[token] = ids[0]

        with open(tokens_path, 'w', encoding='utf-8') as f:
            for token, idx in sorted(token_to_id.items(), key=lambda x: x[1]):
                f.write(f"{token} {idx}\n")

    # 2. Thêm Metadata vào model .onnx (nếu chưa convert)
    if not os.path.exists(sherpa_model_path) and os.path.exists(model_path):
        with open(json_path, 'r', encoding='utf-8') as f:
            config = json.load(f)

        mdl = onnx.load(model_path)
        metadata = {
            "model_type": "vits",
            "comment": "piper",
            "sample_rate": str(config.get("audio", {}).get("sample_rate", 22050)),
            "n_speakers": str(config.get("num_speakers", 1)),
            "language": "Vietnamese",
            "voice": config.get("espeak", {}).get("voice", "vi"),
            "has_espeak": "1"
        }
        for key, value in metadata.items():
            meta = mdl.metadata_props.add()
            meta.key = key
            meta.value = value
        onnx.save(mdl, sherpa_model_path)

    return sherpa_model_path, tokens_path

_RE_DIGITS = re.compile(r'(\d+)')
_RE_PART_SUFFIX = re.compile(r'[-_]p(?:art)?(\d+)(?:\.[a-zA-Z0-9]+)?$', re.IGNORECASE)
_RE_CHAP_RANGE = re.compile(r'ch(?:ương|ap)?(\d+)(?:-ch(?:ương|ap)?(\d+))?', re.IGNORECASE)

def natural_sort_key(s):
    """
    Sắp xếp chuẩn xác tuyệt đối cho cả:
    1. Chế độ chia theo phần: ch1-ch10.txt, ch1-ch10-p2.txt, ch1-ch5-p5.txt...
    2. Chế độ tuần tự liên tục: ch1-ch10.txt, ch11-ch20.txt, ch241-ch250.txt...
    3. Hỗ trợ mọi định dạng: .txt, .wav, .mp3, .m4a, .mp4, .mkv.
    """
    if not s:
        return ("", 0, 0, 0, [])
    s_str = str(s)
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

smart_story_sort_key = natural_sort_key

def compact_rel_path(rel_path, max_folder_len=48):
    """
    Rút gọn tên thư mục truyện dài để hiển thị tiến trình trực tiếp gọn gàng không bị tràn màn hình.
    VD: 'Hoàn Thành - Ta, nhân vật phản diện pháo hôi, chuyên trêu chọc nữ chính\\ch211-ch220.txt'
    -> 'Hoàn Thành - Ta, nhân vật phản ... chọc nữ chính\\ch211-ch220.txt'
    """
    if not rel_path:
        return ""
    norm = rel_path.replace("/", "\\")
    folder, fname = os.path.split(norm)
    if not folder:
        if len(fname) > 38 and "..." not in fname:
            base, ext = os.path.splitext(fname)
            return f"{base[:22]}...{base[-10:]}{ext}"
        return fname
    if " ... " in folder:
        return f"{folder}\\{fname}" if fname else folder
    if len(folder) > max_folder_len:
        head_len = 30
        tail_len = 14
        compact_folder = f"{folder[:head_len].rstrip()} ... {folder[-tail_len:].lstrip()}"
    else:
        compact_folder = folder
    return f"{compact_folder}\\{fname}" if fname else compact_folder

PAUSE_PRESETS = [
    "Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)",
    "Thư Thái / Truyền Cảm (0.65s | 1.00s)",
    "Mặc định AI (Nguyên bản Piper)",
    "Nhịp Nhanh / Tin Tức (0.30s | 0.45s)"
]

def parse_pause_config(val_str):
    """
    Trích xuất thông số nhịp nghỉ (giây) từ chuỗi thiết lập hoặc nhập tay:
    - Nếu nhập 2 số (VD: '0.50s | 0.80s' hoặc '0.5, 0.8'): [nghỉ_hết_câu, nghỉ_xuống_đoạn]
    - Nếu nhập 3 số (VD: '0.25s | 0.50s | 0.80s'): [nghỉ_dấu_phẩy, nghỉ_hết_câu, nghỉ_xuống_đoạn] (tương thích cũ)
    - Nếu là 'Mặc định AI...' -> trả về (0.20, 0.40, 0.60, False)
    """
    s = str(val_str).strip()
    nums = [float(x) for x in re.findall(r'\d+(?:\.\d+)?', s)]
    is_default_ai = s.startswith("Mặc định AI")
    if is_default_ai:
        return 0.20, 0.40, 0.60, False

    if len(nums) >= 3:
        c_sec = max(0.05, min(2.0, nums[0]))
        p_sec = max(0.10, min(3.0, nums[1]))
        para_sec = max(0.15, min(5.0, nums[2]))
        return c_sec, p_sec, para_sec, True
    elif len(nums) == 2:
        p_sec = max(0.10, min(3.0, nums[0]))
        para_sec = max(0.15, min(5.0, nums[1]))
        return 0.20, p_sec, para_sec, True
    elif len(nums) == 1:
        p_sec = max(0.10, min(3.0, nums[0]))
        return 0.20, p_sec, round(p_sec * 1.5, 2), True
    return 0.20, 0.50, 0.80, True

def sanitize_text(text):
    text = re.sub(r'[\u200b\ufeff\u00a0\u3000]', ' ', text)

    # 1. Tự động dọn khung thẻ đánh dấu chương (tương thích hoàn toàn với toolsualoi.py)
    text = re.sub(
        r'^[ \t]*={20,}\s*\r?\n[\s\S]*?^[ \t]*={20,}\s*\r?\n+',
        '\n',
        text,
        flags=re.MULTILINE
    )
    text = re.sub(
        r'^[ \t]*===\s*\[ĐÁNH DẤU CHƯƠNG:[^\]]+\]\s*===[ \t]*\r?\n'
        r'(?:^[ \t]*(?:Tiêu đề|Số chương|Lý do|Độ dài|URL|Thời gian|Gợi ý|Ghi chú)[^\n]*\r?\n)*',
        '\n',
        text,
        flags=re.MULTILINE
    )

    # 2. Xóa các dòng kẻ phân cách chương (------, ======, ******) để không bị biến thành dấu phẩy
    text = re.sub(r'^[ \t]*[-=_. ~*#]{5,}[ \t]*$', '\n', text, flags=re.MULTILINE)

    # 3. Đảm bảo có dấu chấm ngắt câu trước khi xuống dòng sang đoạn văn mới (bỏ qua nếu đã có dấu hoặc ngoặc)
    text = re.sub(r'([^\.,!\?:;\s“”«»‘’\'"])\s*\n+', r'\1.\n', text)
    text = re.sub(r'([,;:—\-])\s*\n+', r'.\n', text)

    # 4. Xử lý dấu ba chấm chuẩn (bảo vệ nguyên vẹn '...' không bị tách thành '. ..')
    text = text.replace('…', '...')
    text = re.sub(r'(?:\.\s*){2,}\.', '...', text)
    text = re.sub(r'(?<!\.)\.\.(?!\.)', '...', text)

    # 5. Xóa ngoặc kép/đơn và chuyển gạch ngang trong câu thành dấu phẩy ngắt nhịp
    text = re.sub(r'[“”«»‘’\'"]', ' ', text)
    text = re.sub(r'[—–\-]+', ', ', text)
    text = re.sub(r'([.?!])\s*[.]+', r'\1', text)
    text = text.replace('.?', '?').replace('?.', '?').replace('?!', '?').replace('!?', '!')
    text = text.replace(',.', '.').replace('.,', '.')
    text = re.sub(r'\s+,', ',', text)
    text = re.sub(r',\s*,+', ', ', text)

    # 6. Tách dấu câu khỏi chữ liền sau nó (BẢO VỆ dấu ba chấm '...')
    text = re.sub(r'(?<!\.)([,.:;?!])(?=[^\s\d.])', r'\1 ', text)
    text = re.sub(r'\.{3,}\s*', '... ', text)

    # 7. Chuẩn hóa khoảng trắng và giữ dấu xuống dòng \n để đánh dấu ngắt đoạn
    lines = []
    for line in text.splitlines():
        clean_l = re.sub(r'[ \t]+', ' ', line).strip()
        if clean_l and re.search(r'\w', clean_l):
            lines.append(clean_l)
    return '\n'.join(lines)

def chunk_text(text, max_chars=800):
    """
    Cắt văn bản thành các chunk tối ưu cho Piper TTS, đồng thời bảo toàn vị trí xuống đoạn (\n)
    bằng ký hiệu '\n' ở cuối chunk để bộ xử lý âm thanh chèn đúng nhịp nghỉ chuyển đoạn.
    """
    paragraphs = [p.strip() for p in text.split('\n') if p.strip()]
    chunks = []
    current_chunk = ""

    for p in paragraphs:
        sentences = re.split(r'(?<=[.!?])\s+', p)
        for s_idx, s in enumerate(sentences):
            s = s.strip()
            if not s or not re.search(r'\w', s):
                continue
            if not re.search(r'[.!?,:;\-]$', s):
                s += "."

            is_last_in_para = (s_idx == len(sentences) - 1)

            if len(s) > max_chars:
                sub_parts = re.split(r'(?<=[,;:])\s+', s)
                for p_idx, part in enumerate(sub_parts):
                    part = part.strip()
                    is_last_part = is_last_in_para and (p_idx == len(sub_parts) - 1)
                    if len(part) > max_chars:
                        words = part.split(' ')
                        for w in words:
                            if len(current_chunk) + len(w) + 1 < max_chars:
                                current_chunk += w + " "
                            else:
                                if current_chunk:
                                    chunks.append(current_chunk.strip())
                                current_chunk = w + " "
                        if is_last_part and current_chunk:
                            chunks.append(current_chunk.strip() + "\n")
                            current_chunk = ""
                    else:
                        if len(current_chunk) + len(part) + 1 < max_chars:
                            current_chunk += part + " "
                        else:
                            if current_chunk:
                                chunks.append(current_chunk.strip())
                            current_chunk = part + " "
                        if is_last_part and len(current_chunk) >= max_chars * 0.65:
                            chunks.append(current_chunk.strip() + "\n")
                            current_chunk = ""
            else:
                if len(current_chunk) + len(s) + 1 < max_chars:
                    current_chunk += s + " "
                else:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    current_chunk = s + " "

                # Nếu kết thúc đoạn văn và chunk đã đủ độ dài tương đối -> ngắt chunk kèm cờ '\n' để nghỉ chuyển đoạn rõ ràng
                if is_last_in_para and len(current_chunk) >= min(220, max_chars * 0.4):
                    chunks.append(current_chunk.strip() + "\n")
                    current_chunk = ""

    if current_chunk.strip():
        chunks.append(current_chunk.strip() + "\n")
    return chunks

def adjust_audio_pauses(wav_data, sample_rate=22050, pause_cfg_str="Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)", is_para_end=False):
    """
    Điều chỉnh khoảng nghỉ (ngắt nhịp) chính xác trên sóng âm theo dấu câu:
    - Bảo toàn 100% ngữ âm và nối âm tự nhiên trong câu (các phụ âm tắc -p, -t, -c và âm nối thanh môn [ʔ]
      như 'hà tất ép', 'phát âm', 'Diệp Bất Phàm' không bao giờ bị cắt chém gây khựng).
    - Tự động nhận diện ranh giới hết câu bên trong audio (>= 165ms) và chuẩn hóa về đúng `period_sec`.
    - Đệm khoảng nghỉ kết câu (`period_sec`) hoặc chuyển đoạn (`para_sec`) mượt mà ở cuối đoạn kèm micro-fade.
    """
    if wav_data is None or len(wav_data) == 0:
        return wav_data

    comma_sec, period_sec, para_sec, active_custom = parse_pause_config(pause_cfg_str)
    if not active_custom:
        # Chế độ Mặc định AI: chỉ đệm nhẹ khoảng nghỉ chuyển đoạn nếu kết thúc đoạn văn
        if is_para_end:
            pad_samples = int(sample_rate * 0.20)
            return np.concatenate([wav_data, np.zeros(pad_samples, dtype=np.float32)])
        return wav_data

    abs_w = np.abs(wav_data)
    non_silent = np.where(abs_w > 0.012)[0]
    if len(non_silent) == 0:
        return wav_data

    pad_edge = int(sample_rate * 0.025)
    start_idx = max(0, non_silent[0] - pad_edge)
    end_idx = min(len(wav_data), non_silent[-1] + pad_edge)
    trimmed = wav_data[start_idx:end_idx]

    win = max(1, int(sample_rate * 0.015))
    if len(trimmed) > win * 2:
        abs_trim = np.abs(trimmed)
        cs = np.cumsum(np.insert(abs_trim, 0, 0.0))
        env = (cs[win:] - cs[:-win]) / float(win)
        silent_mask = env < 0.008

        # Ngưỡng an toàn tuyệt đối: Phụ âm tắc tiếng Việt tối đa ~130ms.
        # Chỉ những khoảng lặng >= 165ms mới là ranh giới ngắt câu (dấu chấm/hỏi/than).
        min_sentence_pause = int(sample_rate * 0.165)

        padded = np.concatenate(([False], silent_mask, [False]))
        starts = np.where(padded[1:] & ~padded[:-1])[0]
        ends = np.where(~padded[1:] & padded[:-1])[0]

        pieces = []
        last_pos = 0
        fade_len = min(int(sample_rate * 0.005), 120)  # 5ms micro fade chống bụp/click

        for s, e in zip(starts, ends):
            dur_samples = e - s
            if dur_samples >= min_sentence_pause:
                seg = trimmed[last_pos:s].copy()
                if len(seg) > fade_len:
                    seg[-fade_len:] *= np.linspace(1.0, 0.0, fade_len, dtype=np.float32)
                pieces.append(seg)

                target_len = int(sample_rate * period_sec)
                if target_len > 0:
                    pieces.append(np.zeros(target_len, dtype=np.float32))

                next_start = e
                last_pos = next_start
                if next_start < len(trimmed) and fade_len > 0:
                    rem_len = min(fade_len, len(trimmed) - next_start)
                    trimmed[next_start:next_start+rem_len] *= np.linspace(0.0, 1.0, rem_len, dtype=np.float32)

        pieces.append(trimmed[last_pos:])
    else:
        pieces = [trimmed]

    tail_sec = para_sec if is_para_end else period_sec
    if tail_sec > 0:
        pieces.append(np.zeros(int(sample_rate * tail_sec), dtype=np.float32))

    return np.concatenate(pieces) if len(pieces) > 1 else pieces[0]

def normalize_audio(audio_array, stabilize=True, sample_rate=22050, pause_cfg_str=None, is_para_end=False):
    """
    Chuẩn hóa & Ổn định âm lượng thông minh kết hợp Điều chỉnh nhịp nghỉ dấu câu:
    1. Khử DC Offset (loại bỏ độ lệch pha gây tiếng "bụp" khi ghép câu).
    2. Cân bằng độ lớn cảm nhận (Active Speech RMS Normalization ~ -17.5 dBFS).
    3. Bộ nén mềm (Soft-Knee Limiter) chống chói gắt.
    4. Micro Fade-In/Out (8ms đầu & cuối đoạn).
    5. Điều chỉnh nhịp nghỉ dấu phẩy / dấu chấm / xuống đoạn theo thiết lập `pause_cfg_str`.
    """
    if audio_array is None or len(audio_array) == 0:
        return np.zeros(0, dtype=np.float32)

    arr = np.asarray(audio_array, dtype=np.float32)
    arr = arr - np.mean(arr)

    if not stabilize:
        arr = np.tanh(arr)
        max_amp = np.max(np.abs(arr))
        arr = (arr / max_amp) * 0.95 if max_amp > 0 else arr
    else:
        abs_arr = np.abs(arr)
        active_mask = abs_arr > 0.015
        if np.any(active_mask):
            active_rms = float(np.sqrt(np.mean(np.square(arr[active_mask]))))
        else:
            active_rms = float(np.sqrt(np.mean(np.square(arr))))

        target_rms = 0.135
        if active_rms > 1e-4:
            gain = target_rms / active_rms
            gain = max(0.45, min(2.8, gain))
            arr = arr * gain

        threshold = 0.65
        ceiling = 0.92
        over_mask = np.abs(arr) > threshold
        if np.any(over_mask):
            sign = np.sign(arr[over_mask])
            excess = np.abs(arr[over_mask]) - threshold
            headroom = ceiling - threshold
            arr[over_mask] = sign * (threshold + headroom * np.tanh(excess / headroom))

        fade_len = min(int(sample_rate * 0.008), len(arr) // 4)
        if fade_len > 1:
            arr[:fade_len] *= np.linspace(0.0, 1.0, fade_len, dtype=np.float32)
            arr[-fade_len:] *= np.linspace(1.0, 0.0, fade_len, dtype=np.float32)

    if pause_cfg_str:
        arr = adjust_audio_pauses(arr, sample_rate=sample_rate, pause_cfg_str=pause_cfg_str, is_para_end=is_para_end)

    return arr


BITRATE_PRESETS = [
    "352 kbps (WAV 22050Hz - Gốc Không Nén)",
    "256 kbps (WAV 16000Hz - Khuyên Dùng ⭐)",
    "192 kbps (WAV 12000Hz - Rõ Nét & Nhẹ)",
    "160 kbps (WAV 10000Hz - Tối Ưu Truyện Dài)",
    "128 kbps (WAV 8000Hz - Siêu Nhẹ Tiết Kiệm)",
    "96 kbps (WAV 6000Hz - Cực Nhẹ)"
]

def parse_bitrate_kbps(val_str):
    """Trích xuất số kbps từ chuỗi thiết lập hoặc nhập tay (VD: '256 kbps...' hoặc '192' -> 192)"""
    m = re.search(r'(\d+)\s*kbps', str(val_str), re.IGNORECASE)
    if not m:
        m = re.search(r'(\d+)', str(val_str))
    if m:
        kbps = int(m.group(1))
        return max(32, min(1536, kbps))
    return 352

def write_audio_with_bitrate(base_out_path, orig_sr, audio_int16, bitrate_str):
    """
    Xuất 100% định dạng chuẩn WAV (.wav) ở mọi dải Bitrate:
    - Công thức chuẩn WAV 16-bit PCM Mono: Bitrate (kbps) = (Sample_Rate * 16) / 1000
      => Sample_Rate (Hz) = (kbps * 1000) / 16
      + 352 kbps -> 22050 Hz (Chuẩn gốc Piper)
      + 256 kbps -> 16000 Hz (Chuẩn giọng đọc HD)
      + 192 kbps -> 12000 Hz
      + 160 kbps -> 10000 Hz
      + 128 kbps -> 8000 Hz
      + 96 kbps  -> 6000 Hz
    Trả về: (đường_dẫn_file_wav, định_dạng_hiển_thị)
    """
    kbps = parse_bitrate_kbps(bitrate_str)
    base_no_ext = os.path.splitext(base_out_path)[0]
    out_wav = base_no_ext + ".wav"

    if kbps in (352, 353) and orig_sr == 22050:
        target_sr = 22050
        display_kbps = 352
    else:
        target_sr = int(round((kbps * 1000.0) / 16.0))
        target_sr = max(4000, min(96000, target_sr))
        display_kbps = int(target_sr * 16 // 1000)

    if target_sr != orig_sr and len(audio_int16) > 1:
        duration = len(audio_int16) / float(orig_sr)
        new_len = max(1, int(round(duration * target_sr)))
        old_indices = np.linspace(0, len(audio_int16) - 1, num=len(audio_int16))
        new_indices = np.linspace(0, len(audio_int16) - 1, num=new_len)
        resampled = np.interp(new_indices, old_indices, audio_int16.astype(np.float32))
        audio_to_write = np.clip(resampled, -32768, 32767).astype(np.int16)
    else:
        audio_to_write = audio_int16

    wavfile.write(out_wav, target_sr, audio_to_write)
    return out_wav, f"WAV {display_kbps}kbps ({target_sr}Hz)"

def format_time(seconds):
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    if h > 0: return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"

# ==========================================
# GIAO DIỆN PHẦN MỀM V28 CẢI TIẾN
# ==========================================
class UltimateWorkflowGUI(QMainWindow):
    signal_log = pyqtSignal(str, str)
    signal_progress = pyqtSignal(float)
    signal_eta = pyqtSignal(str)
    signal_queue_update = pyqtSignal()
    signal_reset_ui = pyqtSignal()
    signal_preview_btn = pyqtSignal(bool, str)
    signal_bench_lbl = pyqtSignal(str)
    signal_bench_prog = pyqtSignal(int)
    signal_bench_done = pyqtSignal(object)
    signal_ask_retry = pyqtSignal(str, str)
    signal_finish = pyqtSignal(str)
    signal_run_on_main = pyqtSignal(object)
    signal_live_task = pyqtSignal(str, str, str, str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Xuất Audio - Tác giả: Lâm Chủ Bảo Toàn")
        self.resize(1200, 850)
        self._apply_dark_style()


        self.is_running = False
        self.is_cancelled = False

        self.is_paused = False

        self.signal_log.connect(self._do_log)
        self.signal_progress.connect(self._do_progress)
        self.signal_eta.connect(self._do_eta)
        self.signal_queue_update.connect(self._do_queue_update)
        self.signal_reset_ui.connect(self._do_reset_ui)
        self.signal_preview_btn.connect(self._do_preview_btn)
        self.signal_bench_lbl.connect(self._do_bench_lbl)
        self.signal_bench_prog.connect(self._do_bench_prog)
        self.signal_bench_done.connect(self._do_bench_done)
        self.signal_ask_retry.connect(self._do_ask_retry)
        self.signal_finish.connect(self._do_finish)
        self.signal_run_on_main.connect(self._do_run_on_main)
        self.signal_live_task.connect(self._do_live_task)

        self.live_tasks = {}
        self._live_timer = QTimer(self)
        self._live_timer.setInterval(120)
        self._live_timer.timeout.connect(self._render_live_tasks)
        self._live_tasks_dirty = False

        self.avail_items = []
        self.queue_items = []
        self.filtered_avail_indices = []
        self.available_folders = []
        self._folder_cache = {}
        self.drag_start_idx = None

        self.pause_event = threading.Event()
        self.user_choice = None
        self.corrected_chunk = ""

        self.auto_rename_piper_models()
        self.setup_ui()
        self.load_session_settings()
        self.refresh_voices()
        self.refresh_input_dir()

        QTimer.singleShot(100, self.check_restore_queue)

    def _apply_dark_style(self):
        self.setStyleSheet('''
            QMainWindow, QWidget { background-color: #1e1e2e; color: #cdd6f4; font-family: "Segoe UI"; font-size: 10pt; }
            QGroupBox { border: 1px solid #45475a; margin-top: 10px; padding-top: 15px; border-radius: 6px; }
            QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 6px; color: #89b4fa; }
            QLabel { color: #cdd6f4; }
            QLineEdit { background-color: #313244; color: #cdd6f4; border: 1px solid #45475a; padding: 5px; border-radius: 4px; }
            QLineEdit:focus { border: 1px solid #89b4fa; }
            QComboBox { background-color: #313244; color: #cdd6f4; border: 1px solid #45475a; padding: 4px; border-radius: 4px; }
            QComboBox QAbstractItemView { background-color: #313244; color: #cdd6f4; selection-background-color: #45475a; }
            QComboBox::drop-down { border: none; }
            QPushButton { background-color: #45475a; color: #cdd6f4; border: 1px solid #585b70; padding: 4px 8px; border-radius: 5px; font-weight: 500; }
            QPushButton:hover { background-color: #585b70; color: #ffffff; }
            QPushButton:disabled { background-color: #313244; color: #6c7086; border: 1px solid #45475a; }
            QPushButton#accent { background-color: #89b4fa; color: #11111b; border: none; font-weight: bold; border-radius: 5px; }
            QPushButton#accent:hover { background-color: #b4befe; }
            QPushButton#accent:disabled { background-color: #313244; color: #6c7086; border: 1px solid #45475a; }
            QPushButton#btn_run { background-color: #89b4fa; color: #11111b; font-weight: bold; border-radius: 6px; font-size: 10pt; border: none; }
            QPushButton#btn_run:hover { background-color: #b4befe; }
            QPushButton#btn_run:disabled { background-color: #45475a; color: #6c7086; }
            QPushButton#btn_pause { background-color: #fab387; color: #11111b; font-weight: bold; border-radius: 6px; font-size: 10pt; border: none; }
            QPushButton#btn_pause:hover { background-color: #f9e2af; }
            QPushButton#btn_pause:disabled { background-color: #313244; color: #6c7086; border: 1px solid #45475a; }
            QPushButton#btn_cancel { background-color: #f38ba8; color: #11111b; font-weight: bold; border-radius: 6px; font-size: 10pt; border: none; }
            QPushButton#btn_cancel:hover { background-color: #eba0ac; }
            QPushButton#btn_cancel:disabled { background-color: #313244; color: #6c7086; border: 1px solid #45475a; }
            QCheckBox { spacing: 5px; color: #cdd6f4; font-size: 9pt; }
            QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #585b70; border-radius: 3px; background-color: #313244; }
            QCheckBox::indicator:checked { background-color: #89b4fa; border-color: #89b4fa; }
            QListWidget { background-color: #181825; color: #cdd6f4; border: 1px solid #45475a; border-radius: 4px; }
            QListWidget::item { padding: 3px 6px; }
            QListWidget::item:selected { background-color: #45475a; }
            QListWidget::item:hover { background-color: #313244; }
            QSplitter::handle { background-color: #45475a; }
            QProgressBar { border: 1px solid #45475a; border-radius: 4px; text-align: center; background-color: #313244; color: #ffffff; font-weight: bold; font-size: 8.5pt; min-height: 16px; max-height: 18px; }
            QProgressBar::chunk { background-color: #89b4fa; border-radius: 3px; }
            QSlider::groove:horizontal { background: #313244; height: 6px; border-radius: 3px; }
            QSlider::handle:horizontal { background: #89b4fa; width: 14px; height: 14px; margin: -4px 0; border-radius: 7px; }
            QSlider::sub-page:horizontal { background: #89b4fa; border-radius: 3px; }
            QSpinBox { background-color: #313244; color: #cdd6f4; border: 1px solid #45475a; padding: 2px 4px; border-radius: 4px; }
            QSpinBox:focus { border: 1px solid #89b4fa; }
            QSpinBox::up-button, QSpinBox::down-button { background-color: #3b3e52; border: none; width: 14px; border-radius: 2px; margin: 1px; }
            QSpinBox::up-button:hover, QSpinBox::down-button:hover { background-color: #585b70; }
            QSpinBox::up-arrow { image: none; border-left: 3px solid transparent; border-right: 3px solid transparent; border-bottom: 4px solid #cdd6f4; }
            QSpinBox::down-arrow { image: none; border-left: 3px solid transparent; border-right: 3px solid transparent; border-top: 4px solid #cdd6f4; }
            QToolTip { background-color: #181825; color: #cdd6f4; border: 1px solid #45475a; border-radius: 4px; padding: 6px; font-family: "Segoe UI"; font-size: 9.5pt; }
        ''')

    def auto_rename_piper_models(self):
        piper_dir = DIRS["PIPER"]
        if not os.path.exists(piper_dir): return
        def clean_name(name):
            if '.sherpa.onnx' in name or '_sherpa.onnx' in name:
                return name
            if name.endswith('.onnx.json'): base, ext = name[:-10], '.onnx.json'
            elif name.endswith('.onnx'): base, ext = name[:-5], '.onnx'
            else: return name
            base = unicodedata.normalize('NFD', base).encode('ascii', 'ignore').decode('utf-8')
            return re.sub(r'_+', '_', re.sub(r'[^a-zA-Z0-9]', '_', base)).strip('_') + ext
        for filename in os.listdir(piper_dir):
            if filename.endswith('.onnx') or filename.endswith('.onnx.json'):
                clean_fn = clean_name(filename)
                if filename != clean_fn:
                    try: os.rename(os.path.join(piper_dir, filename), os.path.join(piper_dir, clean_fn))
                    except: pass

    def setup_ui(self):
        self.in_dir_var = MockVar(DIRS["INPUT"])
        self.out_dir_var = MockVar(DIRS["OUTPUT"])
        self.search_var = MockVar("")
        self.voice_var = MockVar(str(SYS_CFG.get("VOICE", "")))
        self.speed_var = MockVar(str(SYS_CFG.get("SPEED", "1.00")))
        self.use_gpu_var = MockVar(bool(SYS_CFG.get("USE_GPU", False)))
        self.cpu_threads_var = MockVar(str(SYS_CFG.get("CPU_THREADS", "4")))
        self.gpu_threads_var = MockVar(str(SYS_CFG.get("GPU_THREADS", "1")))
        self.max_ram_var = MockVar(str(SYS_CFG.get("MAX_RAM", "28")))
        self.chunk_size_var = MockVar(str(SYS_CFG.get("CHUNK_SIZE", "800")))
        self.process_mode_var = MockVar(str(SYS_CFG.get("PROCESS_MODE", "1. Băng Chuyền Tốc Độ Cao")))
        self.auto_clean_var = MockVar(str(SYS_CFG.get("AUTO_CLEAN", "50")))
        self.auto_clean_files_var = MockVar(str(SYS_CFG.get("AUTO_CLEAN_FILES", "1")))
        self.batch_gpu_var = MockVar(str(SYS_CFG.get("BATCH_GPU", SYS_CFG.get("BATCH_SENTENCES", "8"))))
        self.batch_sentences_var = self.batch_gpu_var
        self.batch_cpu_var = MockVar(str(SYS_CFG.get("BATCH_CPU", "2")))
        self.bitrate_var = MockVar(str(SYS_CFG.get("BITRATE", "256 kbps (WAV 16000Hz - Khuyên Dùng ⭐)")))
        self.stable_vol_var = MockVar(bool(SYS_CFG.get("STABLE_VOL", True)))
        self.pause_cfg_var = MockVar(str(SYS_CFG.get("PAUSE_CFG", "Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)")))
        self._file_char_cache = {}
        self.chk_all_avail_var = MockVar(False)
        self.chk_all_queue_var = MockVar(False)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(6, 4, 6, 4)
        main_layout.setSpacing(4)

        # --- 1. ĐƯỜNG DẪN HỆ THỐNG (3 Cột Cân Đối, Có Đầy Đủ Duyệt & Mở) ---
        path_frame = QGroupBox("1. Thư Mục Hệ Thống")
        path_frame.setStyleSheet("""
            QGroupBox { 
                border: 1px solid #45475a; 
                margin-top: 6px; 
                padding-top: 9px; 
                padding-bottom: 4px; 
                padding-left: 6px; 
                padding-right: 6px; 
                border-radius: 6px; 
            }
            QGroupBox::title { 
                subcontrol-origin: margin; 
                subcontrol-position: top left; 
                padding: 0 6px; 
                color: #89b4fa; 
                font-weight: bold; 
                font-size: 9pt;
            }
            QLineEdit { 
                padding: 2px 6px; 
                height: 24px; 
                font-size: 9pt; 
                border-radius: 4px;
            }
            QPushButton { 
                padding: 2px 8px; 
                height: 24px; 
                font-size: 9pt; 
                border-radius: 4px; 
            }
            QLabel { 
                font-size: 9pt; 
                font-weight: bold;
            }
        """)
        path_layout = QHBoxLayout(path_frame)
        path_layout.setContentsMargins(6, 4, 6, 4)
        path_layout.setSpacing(6)

        # 1. Kịch Bản
        lbl_in = QLabel("📂 Kịch Bản:")
        lbl_in.setStyleSheet("color: #89b4fa;")
        path_layout.addWidget(lbl_in)
        self.in_dir_entry = QLineEdit(DIRS["INPUT"])
        self.in_dir_entry.setFixedHeight(24)
        self.in_dir_entry.setToolTip(DIRS["INPUT"])
        self.in_dir_entry.textChanged.connect(lambda t: (self.in_dir_var.set(t), self.in_dir_entry.setToolTip(t)))
        def update_in_dir():
            d = self.in_dir_entry.text().strip()
            self.in_dir_var.set(d)
            DIRS["INPUT"] = d
            save_system_config({"INPUT": d})
            self.save_session()
            if os.path.exists(d): self.refresh_input_dir()
        self.in_dir_entry.editingFinished.connect(update_in_dir)
        path_layout.addWidget(self.in_dir_entry, stretch=1)
        btn_in_browse = QPushButton("Duyệt")
        btn_in_browse.setMinimumWidth(50)
        btn_in_browse.setFixedHeight(24)
        btn_in_browse.clicked.connect(self.browse_input)
        path_layout.addWidget(btn_in_browse)
        btn_open_in = QPushButton("Mở")
        btn_open_in.setMinimumWidth(44)
        btn_open_in.setFixedHeight(24)
        btn_open_in.setToolTip("Mở thư mục Kịch Bản trên Explorer")
        def open_in_folder():
            p = self.in_dir_var.get().strip()
            if p and os.path.exists(p):
                os.startfile(os.path.normpath(p))
            else:
                QMessageBox.information(self, "Thông Báo", "Thư mục Kịch Bản chưa tồn tại.")
        btn_open_in.clicked.connect(open_in_folder)
        path_layout.addWidget(btn_open_in)

        path_layout.addSpacing(8)

        # 2. Xuất Audio
        lbl_out = QLabel("📤 Xuất Audio:")
        lbl_out.setStyleSheet("color: #a6e3a1;")
        path_layout.addWidget(lbl_out)
        self.out_dir_entry = QLineEdit(DIRS["OUTPUT"])
        self.out_dir_entry.setFixedHeight(24)
        self.out_dir_entry.setToolTip(DIRS["OUTPUT"])
        self.out_dir_entry.textChanged.connect(lambda t: (self.out_dir_var.set(t), self.out_dir_entry.setToolTip(t)))
        def update_out_dir():
            d = self.out_dir_entry.text().strip()
            self.out_dir_var.set(d)
            DIRS["OUTPUT"] = d
            save_system_config({"OUTPUT": d})
            self.save_session()
        self.out_dir_entry.editingFinished.connect(update_out_dir)
        path_layout.addWidget(self.out_dir_entry, stretch=1)
        btn_out_browse = QPushButton("Duyệt")
        btn_out_browse.setMinimumWidth(50)
        btn_out_browse.setFixedHeight(24)
        btn_out_browse.clicked.connect(self.browse_output)
        path_layout.addWidget(btn_out_browse)
        btn_open_out = QPushButton("Mở")
        btn_open_out.setMinimumWidth(44)
        btn_open_out.setFixedHeight(24)
        btn_open_out.setToolTip("Mở thư mục Xuất Audio trên Explorer")
        def open_out_folder():
            p = self.out_dir_var.get().strip()
            if p:
                os.makedirs(p, exist_ok=True)
                os.startfile(os.path.normpath(p))
        btn_open_out.clicked.connect(open_out_folder)
        path_layout.addWidget(btn_open_out)

        path_layout.addSpacing(8)

        # 3. Thư mục lõi
        lbl_core = QLabel("⚙️ Lõi Piper:")
        lbl_core.setStyleSheet("color: #f9e2af;")
        lbl_core.setToolTip("Thư mục lõi chứa piper, Piper_Voices, TempAudio")
        path_layout.addWidget(lbl_core)
        detected_core = detect_core_dir(SYS_CFG.get("CORE_DIR", ""))
        self.core_dir_entry = QLineEdit(detected_core)
        self.core_dir_entry.setFixedHeight(24)
        self.core_dir_entry.setToolTip(f"Thư mục gốc chứa piper, Piper_Voices, TempAudio: {detected_core}")
        self.core_dir_entry.textChanged.connect(lambda t: self.core_dir_entry.setToolTip(f"Thư mục gốc: {t}"))
        def update_core_dir():
            d = self.core_dir_entry.text().strip()
            if d and os.path.exists(d):
                self._apply_core_dir(d)
        self.core_dir_entry.editingFinished.connect(update_core_dir)
        path_layout.addWidget(self.core_dir_entry, stretch=1)
        btn_core_browse = QPushButton("Duyệt")
        btn_core_browse.setMinimumWidth(50)
        btn_core_browse.setFixedHeight(24)
        btn_core_browse.clicked.connect(self.browse_core_dir)
        path_layout.addWidget(btn_core_browse)
        btn_open_core = QPushButton("Mở")
        btn_open_core.setMinimumWidth(44)
        btn_open_core.setFixedHeight(24)
        btn_open_core.setToolTip("Mở thư mục Lõi trên Explorer")
        def open_core_folder():
            p = self.core_dir_entry.text().strip()
            if p and os.path.exists(p):
                os.startfile(os.path.normpath(p))
            else:
                QMessageBox.information(self, "Thông Báo", "Thư mục Lõi chưa tồn tại.")
        btn_open_core.clicked.connect(open_core_folder)
        path_layout.addWidget(btn_open_core)

        main_layout.addWidget(path_frame)

        # --- 2 & 3. QUẢN LÝ KỊCH BẢN & HÀNG ĐỢI (Đồng Bộ 2 Hàng Toolbar, Thẳng Hàng Hoàn Hảo) ---
        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter, stretch=1)

        # 2. Danh Sách Kịch Bản Có Sẵn
        self.avail_frame = QGroupBox("2. Danh sách Kịch bản có sẵn")
        avail_layout = QVBoxLayout(self.avail_frame)
        avail_layout.setContentsMargins(8, 8, 8, 8)
        avail_layout.setSpacing(6)

        # Hàng 1: Lọc TM + Quét
        toolbar_filter = QHBoxLayout()
        toolbar_filter.setSpacing(6)
        toolbar_filter.addWidget(QLabel("📂 Lọc TM:"))
        self.folder_filter_cb = QComboBox()
        self.folder_filter_cb.setFixedHeight(26)
        self.folder_filter_cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.folder_filter_cb.setMinimumContentsLength(10)
        self.folder_filter_cb.currentTextChanged.connect(self.filter_available_files)
        toolbar_filter.addWidget(self.folder_filter_cb, stretch=1)
        
        btn_refresh = QPushButton("🔄 Quét")
        btn_refresh.setMinimumWidth(75)
        btn_refresh.setFixedHeight(26)
        btn_refresh.clicked.connect(self.refresh_input_dir)
        toolbar_filter.addWidget(btn_refresh)
        avail_layout.addLayout(toolbar_filter)

        # Hàng 2: Tìm Kiếm + Chọn Tất Cả (Gộp chung để tiết kiệm hàng & căn đều hàng đợi bên phải)
        toolbar_search = QHBoxLayout()
        toolbar_search.setSpacing(6)
        toolbar_search.addWidget(QLabel("🔍 Tìm:"))
        self.search_entry = QLineEdit()
        self.search_entry.setFixedHeight(26)
        self.search_entry.setPlaceholderText("Nhập từ khóa tìm kiếm chương / truyện...")
        self.search_entry.setClearButtonEnabled(True)
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.setInterval(120)
        self.search_timer.timeout.connect(self.filter_available_files)
        self.search_entry.textChanged.connect(lambda t: (self.search_var.set(t), self.search_timer.start()))
        toolbar_search.addWidget(self.search_entry, stretch=1)

        self.chk_all_avail = QCheckBox("Chọn Tất Cả")
        self.chk_all_avail.setFixedHeight(26)
        self.chk_all_avail.stateChanged.connect(self.toggle_all_avail)
        toolbar_search.addWidget(self.chk_all_avail)
        avail_layout.addLayout(toolbar_search)

        self.avail_listbox = QListWidget()
        self.avail_listbox.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.avail_listbox.itemClicked.connect(self.on_avail_item_clicked)
        avail_layout.addWidget(self.avail_listbox)
        splitter.addWidget(self.avail_frame)

        # Cột Nút Chuyển Kịch Bản Ở Giữa (Gọn Gàng 115px)
        action_frame = QWidget()
        action_frame.setFixedWidth(115)
        action_layout = QVBoxLayout(action_frame)
        action_layout.setContentsMargins(2, 0, 2, 0)
        action_layout.setSpacing(8)
        action_layout.addStretch()
        
        btn_add = QPushButton("➕ Thêm >>")
        btn_add.setObjectName("accent")
        btn_add.setFixedHeight(32)
        btn_add.clicked.connect(self.add_to_queue)
        
        btn_remove = QPushButton("<< ➖ Hủy")
        btn_remove.setFixedHeight(30)
        btn_remove.clicked.connect(self.remove_from_queue)
        
        btn_clear = QPushButton("<< 🗑️ Xóa Hết")
        btn_clear.setFixedHeight(30)
        btn_clear.clicked.connect(self.remove_all_queue)
        
        action_layout.addWidget(btn_add)
        action_layout.addWidget(btn_remove)
        action_layout.addWidget(btn_clear)
        action_layout.addStretch()
        splitter.addWidget(action_frame)

        # 3. Hàng Đợi Đang Chờ Xuất
        queue_frame = QGroupBox("3. Hàng đợi Đang Chờ Xuất")
        queue_layout = QVBoxLayout(queue_frame)
        queue_layout.setContentsMargins(8, 8, 8, 8)
        queue_layout.setSpacing(6)
        
        # Hàng 1: Chọn Tất Cả + Tạo Thư Mục Rỗng
        queue_top_layout = QHBoxLayout()
        queue_top_layout.setSpacing(6)
        self.chk_all_queue = QCheckBox("Chọn Tất Cả")
        self.chk_all_queue.setFixedHeight(26)
        self.chk_all_queue.stateChanged.connect(self.toggle_all_queue)
        queue_top_layout.addWidget(self.chk_all_queue)
        
        queue_top_layout.addStretch()
        
        btn_create_folders = QPushButton("📁 Tạo Thư Mục Rỗng")
        btn_create_folders.setFixedHeight(26)
        btn_create_folders.clicked.connect(self.create_empty_folders)
        queue_top_layout.addWidget(btn_create_folders)
        queue_layout.addLayout(queue_top_layout)

        # Hàng 2: Thời lượng & Dung lượng ước tính (Badge đẹp mắt, cân bằng hoàn hảo với hàng Tìm Kiếm)
        self.queue_duration_label = QLabel("⏱️ Tổng Audio: 00:00 | 💾 Ước tính: 0 MB | ⌛ Xử lý: 00:00")
        self.queue_duration_label.setFixedHeight(26)
        self.queue_duration_label.setStyleSheet("color: #fab387; font-weight: bold; font-size: 8.5pt; background-color: #24273a; border: 1px solid #363a4f; border-radius: 4px; padding: 2px 8px;")
        queue_layout.addWidget(self.queue_duration_label)

        self.queue_listbox = QListWidget()
        self.queue_listbox.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.queue_listbox.itemClicked.connect(self.on_queue_item_clicked)
        queue_layout.addWidget(self.queue_listbox)
        splitter.addWidget(queue_frame)

        splitter.setSizes([450, 115, 450])

        # --- 4 & 5. CẤU HÌNH (Trái) | TIẾN TRÌNH (Phải) ---
        bottom_splitter = QSplitter(Qt.Orientation.Horizontal)
        bottom_splitter.setChildrenCollapsible(False)

        # ══════ CỘT TRÁI: 4. Cấu Hình Âm Thanh & Tăng Tốc ══════
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(4)

        settings_frame = QGroupBox("4. Cấu Hình Âm Thanh && Tăng Tốc")
        sf_layout = QVBoxLayout(settings_frame)
        sf_layout.setContentsMargins(10, 10, 10, 8)
        sf_layout.setSpacing(6)

        LABEL_W = 65

        # ── HÀNG 1: Giọng đọc + Tốc độ ──
        row_voice = QHBoxLayout()
        row_voice.setSpacing(6)
        lbl_v = QLabel("Giọng:")
        lbl_v.setFixedWidth(LABEL_W)
        row_voice.addWidget(lbl_v)
        self.voice_combobox = QComboBox()
        self.voice_combobox.setFixedHeight(26)
        self.voice_combobox.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.voice_combobox.setMinimumContentsLength(8)
        def on_voice_changed(v):
            if getattr(self, '_is_loading_settings', False): return
            if v and v != "Trống!":
                self.voice_var.set(v)
                self._saved_voice = v
                save_system_config({"VOICE": v})
                self.save_session()
        self.voice_combobox.currentTextChanged.connect(on_voice_changed)
        row_voice.addWidget(self.voice_combobox, stretch=1)

        btn_refresh_voice = QPushButton("🔄 Quét lại")
        btn_refresh_voice.setToolTip("Quét lại danh sách giọng Piper (.onnx)")
        btn_refresh_voice.setMinimumWidth(85)
        btn_refresh_voice.setFixedHeight(26)
        btn_refresh_voice.clicked.connect(self.refresh_voices)
        row_voice.addWidget(btn_refresh_voice)

        lbl_sp = QLabel("Tốc Độ:")
        lbl_sp.setFixedWidth(50)
        row_voice.addWidget(lbl_sp)
        self.speed_entry = QLineEdit(str(SYS_CFG.get("SPEED", "1.00")))
        self.speed_entry.setFixedWidth(48)
        self.speed_entry.setFixedHeight(26)
        self.speed_entry.setAlignment(Qt.AlignmentFlag.AlignCenter)
        def update_speed(txt=None):
            if getattr(self, '_is_loading_settings', False): return
            try:
                v = float(self.speed_entry.text())
                if v > 0:
                    val_str = f"{v:.2f}"
                    self.speed_var.set(val_str)
                    self.calculate_queue_duration()
                    save_system_config({"SPEED": val_str})
                    self.save_session()
            except ValueError: pass
        self.speed_entry.textChanged.connect(update_speed)
        self.speed_entry.editingFinished.connect(update_speed)
        row_voice.addWidget(self.speed_entry)
        sf_layout.addLayout(row_voice)

        # ── HÀNG 2: Bitrate + Ổn định âm lượng ──
        row_bitrate = QHBoxLayout()
        row_bitrate.setSpacing(6)
        lbl_bit = QLabel("Bitrate:")
        lbl_bit.setFixedWidth(LABEL_W)
        lbl_bit.setToolTip("Chọn mức Bitrate có sẵn hoặc tự gõ số kbps bất kỳ (VD: 96, 128, 160, 192, 256, 352)")
        row_bitrate.addWidget(lbl_bit)
        self.bitrate_cb = QComboBox()
        self.bitrate_cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.bitrate_cb.setMinimumContentsLength(8)
        self.bitrate_cb.setEditable(True)
        self.bitrate_cb.addItems(BITRATE_PRESETS)
        self.bitrate_cb.setCurrentText("256 kbps (WAV 16000Hz - Khuyên Dùng ⭐)")
        self.bitrate_cb.setFixedHeight(26)
        self.bitrate_cb.setToolTip(
            "💡 Chọn thiết lập sẵn hoặc NHẬP THỦ CÔNG số kbps (Tất cả đều xuất file .WAV chuẩn):\n"
            "• 352 kbps: WAV 22050Hz (Bản gốc Piper - Không nén)\n"
            "• 256 kbps: WAV 16000Hz (Chuẩn Giọng Đọc YouTube - Khuyên dùng ⭐, nhẹ hơn 28%)\n"
            "• 192 kbps: WAV 12000Hz (Giọng đọc rõ nét, nhẹ hơn 45%)\n"
            "• 160 kbps: WAV 10000Hz (Tối ưu cho truyện dài nhiều giờ)\n"
            "• 128 kbps: WAV 8000Hz (Siêu nhẹ, tiết kiệm 64% dung lượng)\n"
            "• 96 kbps: WAV 6000Hz (Cực nhẹ tiết kiệm ổ cứng)"
        )
        def on_bitrate_changed(t=None):
            val_txt = self.bitrate_cb.currentText() if t is None else str(t)
            self.bitrate_var.set(val_txt)
            self.calculate_queue_duration()
            self.save_session()
        self.bitrate_cb.currentTextChanged.connect(on_bitrate_changed)
        self.bitrate_cb.currentIndexChanged.connect(lambda _: on_bitrate_changed())
        if self.bitrate_cb.lineEdit():
            self.bitrate_cb.lineEdit().textChanged.connect(on_bitrate_changed)
            self.bitrate_cb.lineEdit().editingFinished.connect(on_bitrate_changed)
        row_bitrate.addWidget(self.bitrate_cb, stretch=1)

        self.chk_stable_vol = QCheckBox("🎚️ Âm lượng ổn định")
        self.chk_stable_vol.setChecked(True)
        self.chk_stable_vol.setFixedHeight(26)
        self.chk_stable_vol.setToolTip(
            "Khuyên bật: Tự động cân bằng âm lượng giọng đọc (RMS Loudness Stabilization + Soft Limiter)\n"
            "giúp các câu ngắn/dài đều tiếng, triệt tiêu âm chói gắt và tiếng 'bụp' giữa các câu, người nghe đeo tai nghe lâu rất êm tai."
        )
        def on_stable_vol_changed(state):
            self.stable_vol_var.set(state == Qt.CheckState.Checked.value)
            self.save_session()
        self.chk_stable_vol.stateChanged.connect(on_stable_vol_changed)
        row_bitrate.addWidget(self.chk_stable_vol)
        sf_layout.addLayout(row_bitrate)

        # ── HÀNG 3: Nhịp nghỉ theo câu/đoạn ──
        row_pause = QHBoxLayout()
        row_pause.setSpacing(6)
        lbl_pause = QLabel("Nhịp nghỉ:")
        lbl_pause.setFixedWidth(LABEL_W)
        lbl_pause.setToolTip(
            "⏱️ Căn chỉnh thời gian ngắt nghỉ (giây):\n"
            "• Hết câu (. ? !)\n"
            "• Xuống đoạn (chuyển đoạn văn)\n"
            "*(Dấu phẩy giữ nhịp thở tự nhiên theo AI để đọc mượt, chống khựng nối âm)*"
        )
        row_pause.addWidget(lbl_pause)
        self.pause_cb = QComboBox()
        self.pause_cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.pause_cb.setMinimumContentsLength(8)
        self.pause_cb.setEditable(True)
        self.pause_cb.addItems(PAUSE_PRESETS)
        self.pause_cb.setCurrentText("Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)")
        self.pause_cb.setFixedHeight(26)
        self.pause_cb.setToolTip(
            "⏱️ Cân chỉnh khoảng nghỉ theo dấu câu: [Dấu chấm .?!] | [Xuống đoạn ↵]\n"
            "*(Dấu phẩy giữ nhịp thở tự nhiên của AI để đọc mượt, chống khựng nối âm)*\n\n"
            "• Bạn có thể chọn thiết lập sẵn hoặc TỰ NHẬP 2 số giây (VD: 0.50 | 0.80):\n"
            "  + Chuẩn Truyện Audio ⭐ (0.50s | 0.80s): Nhịp đọc truyền cảm, ngắt câu rõ ràng, không bị đọc vội.\n"
            "  + Thư Thái / Truyền Cảm (0.65s | 1.00s): Dành cho truyện đêm khuya, tản văn, tiên hiệp chậm rãi.\n"
            "  + Mặc định AI (Nguyên bản Piper): Giữ nguyên 100% nhịp đọc và khoảng lặng gốc của mô hình.\n"
            "  + Nhịp Nhanh / Tin Tức (0.30s | 0.45s): Đọc nhanh, dồn dập, tiết kiệm thời gian."
        )
        def on_pause_changed(t=None):
            val_p = self.pause_cb.currentText() if t is None else str(t)
            self.pause_cfg_var.set(val_p)
            self.calculate_queue_duration()
            self.save_session()
        self.pause_cb.currentTextChanged.connect(on_pause_changed)
        self.pause_cb.currentIndexChanged.connect(lambda _: on_pause_changed())
        if self.pause_cb.lineEdit():
            self.pause_cb.lineEdit().textChanged.connect(on_pause_changed)
            self.pause_cb.lineEdit().editingFinished.connect(on_pause_changed)
        row_pause.addWidget(self.pause_cb, stretch=1)
        sf_layout.addLayout(row_pause)

        # ── HÀNG 4: Nghe thử âm thanh (Căn Thẳng Cột Tuyệt Đối) ──
        row_preview = QHBoxLayout()
        row_preview.setSpacing(6)
        lbl_prev = QLabel("Nghe thử:")
        lbl_prev.setFixedWidth(LABEL_W)
        row_preview.addWidget(lbl_prev)
        self.preview_text = QLineEdit("Hôm nay trời đẹp, gió thổi nhẹ... Lý Mặc bước đi, lòng đầy suy tư.")
        self.preview_text.setFixedHeight(26)
        row_preview.addWidget(self.preview_text, stretch=1)
        self.btn_preview = QPushButton("🔊 Nghe")
        self.btn_preview.setMinimumWidth(80)
        self.btn_preview.setFixedHeight(26)
        self.btn_preview.clicked.connect(self.preview_voice)
        row_preview.addWidget(self.btn_preview)
        self.btn_stop = QPushButton("⏹ Dừng")
        self.btn_stop.setMinimumWidth(75)
        self.btn_stop.setFixedHeight(26)
        self.btn_stop.clicked.connect(self.stop_preview)
        row_preview.addWidget(self.btn_stop)
        sf_layout.addLayout(row_preview)

        # Đường phân cách mỏng
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setFrameShadow(QFrame.Shadow.Sunken)
        sep.setStyleSheet("background-color: #363a4f; max-height: 1px;")
        sf_layout.addWidget(sep)

        # ── HÀNG 5: Cấu hình tăng tốc chính (GPU / Luồng / Cắt câu / Auto-Tune) ──
        row_perf = QHBoxLayout()
        row_perf.setSpacing(6)
        lbl_perf = QLabel("Hiệu năng:")
        lbl_perf.setFixedWidth(LABEL_W)
        row_perf.addWidget(lbl_perf)

        self.chk_gpu = QCheckBox("⚡ Dùng GPU")
        self.chk_gpu.setChecked(bool(SYS_CFG.get("USE_GPU", False)))
        self.chk_gpu.setStyleSheet("QCheckBox { font-weight: bold; color: #89b4fa; }")
        def on_gpu_toggle(state):
            if getattr(self, '_is_loading_settings', False): return
            val = (state == Qt.CheckState.Checked.value)
            self.use_gpu_var.set(val)
            self.toggle_gpu_options()
            save_system_config({"USE_GPU": val})
            self.save_session()
        self.chk_gpu.stateChanged.connect(on_gpu_toggle)
        row_perf.addWidget(self.chk_gpu)

        self.cpu_threads_lbl = QLabel("Tổng luồng:" if self.chk_gpu.isChecked() else "Luồng CPU:")
        row_perf.addWidget(self.cpu_threads_lbl)
        self.cpu_threads_spin = QSpinBox()
        self.cpu_threads_spin.setRange(1, 128)
        self.cpu_threads_spin.setValue(int(SYS_CFG.get("CPU_THREADS", 4)))
        self.cpu_threads_spin.setFixedWidth(54)
        self.cpu_threads_spin.setFixedHeight(26)
        self.cpu_threads_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        def on_cpu_threads_changed(v):
            if getattr(self, '_is_loading_settings', False): return
            self.cpu_threads_var.set(str(v))
            self.calculate_queue_duration()
            save_system_config({"CPU_THREADS": str(v)})
            self.save_session()
        self.cpu_threads_spin.valueChanged.connect(on_cpu_threads_changed)
        row_perf.addWidget(self.cpu_threads_spin)

        row_perf.addWidget(QLabel("Cắt câu:"))
        self.chunk_size_entry = QLineEdit(str(SYS_CFG.get("CHUNK_SIZE", "800")))
        self.chunk_size_entry.setFixedWidth(50)
        self.chunk_size_entry.setFixedHeight(26)
        self.chunk_size_entry.setAlignment(Qt.AlignmentFlag.AlignCenter)
        def on_chunk_size_changed(v=None):
            if getattr(self, '_is_loading_settings', False): return
            txt = self.chunk_size_entry.text().strip()
            if txt:
                self.chunk_size_var.set(txt)
                save_system_config({"CHUNK_SIZE": txt})
                self.save_session()
        self.chunk_size_entry.textChanged.connect(on_chunk_size_changed)
        self.chunk_size_entry.editingFinished.connect(on_chunk_size_changed)
        row_perf.addWidget(self.chunk_size_entry)

        row_perf.addStretch()

        btn_bench = QPushButton("🎯 Auto-Tune")
        btn_bench.setStyleSheet("padding: 2px 5px; font-size: 8.5pt;")
        btn_bench.setFixedHeight(26)
        btn_bench.clicked.connect(self.run_benchmark)
        row_perf.addWidget(btn_bench)
        sf_layout.addLayout(row_perf)

        # ── HÀNG 6: Khung thông số GPU nâng cao (ẩn/hiện) ──
        self.mid_set_widget = QWidget()
        self.mid_set_widget.setObjectName("mid_set_widget")
        self.mid_set_widget.setStyleSheet("""
            QWidget#mid_set_widget {
                background-color: #24273a;
                border: 1px solid #363a4f;
                border-radius: 6px;
            }
        """)
        mid_vbox = QVBoxLayout(self.mid_set_widget)
        mid_vbox.setContentsMargins(8, 6, 8, 6)
        mid_vbox.setSpacing(6)

        # Hàng 6a: Luồng GPU | Batch GPU | Batch CPU | RAM
        row_gpu_a = QHBoxLayout()
        row_gpu_a.setSpacing(6)
        lbl_gt = QLabel("Luồng GPU:")
        lbl_gt.setToolTip("Khuyên dùng 1 luồng GPU (kết hợp batching tự động) cho card 4GB VRAM để chống tràn VRAM")
        row_gpu_a.addWidget(lbl_gt)
        self.gpu_threads_spin = QSpinBox()
        self.gpu_threads_spin.setRange(1, 64)
        self.gpu_threads_spin.setValue(int(SYS_CFG.get("GPU_THREADS", 1)))
        self.gpu_threads_spin.setFixedWidth(52)
        self.gpu_threads_spin.setFixedHeight(24)
        self.gpu_threads_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        def on_gpu_threads_changed(v):
            if getattr(self, '_is_loading_settings', False): return
            self.gpu_threads_var.set(str(v))
            save_system_config({"GPU_THREADS": str(v)})
            self.save_session()
        self.gpu_threads_spin.valueChanged.connect(on_gpu_threads_changed)
        row_gpu_a.addWidget(self.gpu_threads_spin)

        lbl_bg = QLabel("Batch GPU:")
        lbl_bg.setToolTip("Số câu gom vào 1 mẻ suy luận trên GPU (Mặc định: 8 giúp tăng tốc 4x). Card mạnh có thể đặt 10-16. Card 4GB nên để 4-8.")
        row_gpu_a.addWidget(lbl_bg)
        self.batch_gpu_spin = QSpinBox()
        self.batch_gpu_spin.setRange(1, 32)
        self.batch_gpu_spin.setValue(int(SYS_CFG.get("BATCH_GPU", SYS_CFG.get("BATCH_SENTENCES", 8))))
        self.batch_gpu_spin.setFixedWidth(52)
        self.batch_gpu_spin.setFixedHeight(24)
        self.batch_gpu_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        def on_batch_gpu_changed(v):
            if getattr(self, '_is_loading_settings', False): return
            self.batch_gpu_var.set(str(v))
            self.batch_sentences_var.set(str(v))
            save_system_config({"BATCH_GPU": str(v), "BATCH_SENTENCES": str(v)})
            self.save_session()
        self.batch_gpu_spin.valueChanged.connect(on_batch_gpu_changed)
        self.batch_sentences_spin = self.batch_gpu_spin
        row_gpu_a.addWidget(self.batch_gpu_spin)

        lbl_bc = QLabel("Batch CPU:")
        lbl_bc.setToolTip("Số câu gom vào 1 mẻ suy luận trên CPU (Khuyên dùng: 2).\n⚠️ Đặt > 2 thường gây nghẽn Cache L2/L3 và làm giảm tốc độ!")
        row_gpu_a.addWidget(lbl_bc)
        self.batch_cpu_spin = QSpinBox()
        self.batch_cpu_spin.setRange(1, 8)
        self.batch_cpu_spin.setValue(int(SYS_CFG.get("BATCH_CPU", 2)))
        self.batch_cpu_spin.setFixedWidth(48)
        self.batch_cpu_spin.setFixedHeight(24)
        self.batch_cpu_spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        def on_batch_cpu_changed(v):
            if getattr(self, '_is_loading_settings', False): return
            self.batch_cpu_var.set(str(v))
            save_system_config({"BATCH_CPU": str(v)})
            self.save_session()
            if v > 2:
                QMessageBox.warning(self, "⚠️ Cảnh Báo Hiệu Năng CPU", 
                    f"Bạn đang đặt Batch CPU = {v} (lớn hơn mức khuyên dùng 2)!\n\n"
                    "⚠️ Khác với GPU, các nhân CPU có bộ nhớ đệm Cache L2/L3 giới hạn.\n"
                    "Đặt Batch CPU > 2 thường gây nghẽn Cache và làm chậm 15% - 30% tốc độ kết xuất trên hầu hết CPU!\n\n"
                    "👉 Khuyên dùng: Giữ Batch CPU = 2 để đạt tốc độ mượt nhất!")
        self.batch_cpu_spin.valueChanged.connect(on_batch_cpu_changed)
        row_gpu_a.addWidget(self.batch_cpu_spin)

        row_gpu_a.addWidget(QLabel("RAM:"))
        self.max_ram_entry = QLineEdit(str(SYS_CFG.get("MAX_RAM", "28")))
        self.max_ram_entry.setFixedWidth(40)
        self.max_ram_entry.setFixedHeight(24)
        self.max_ram_entry.setAlignment(Qt.AlignmentFlag.AlignCenter)
        def on_max_ram_changed(v=None):
            if getattr(self, '_is_loading_settings', False): return
            txt = self.max_ram_entry.text().strip()
            if txt:
                self.max_ram_var.set(txt)
                save_system_config({"MAX_RAM": txt})
                self.save_session()
        self.max_ram_entry.textChanged.connect(on_max_ram_changed)
        self.max_ram_entry.editingFinished.connect(on_max_ram_changed)
        row_gpu_a.addWidget(self.max_ram_entry)
        row_gpu_a.addWidget(QLabel("GB"))
        row_gpu_a.addStretch()
        mid_vbox.addLayout(row_gpu_a)

        # Hàng 6b: Chế độ xuất + Xả chunk
        row_gpu_b = QHBoxLayout()
        row_gpu_b.setSpacing(6)
        row_gpu_b.addWidget(QLabel("Chế độ:"))
        self.process_mode_cb = QComboBox()
        self.process_mode_cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.process_mode_cb.setMinimumContentsLength(8)
        self.process_mode_cb.addItems(["1. Băng Chuyền Tốc Độ Cao", "2. Cuốn Chiếu An Toàn"])
        self.process_mode_cb.setFixedHeight(24)
        saved_mode = str(SYS_CFG.get("PROCESS_MODE", "1. Băng Chuyền Tốc Độ Cao"))
        if saved_mode in ["1. Băng Chuyền Tốc Độ Cao", "2. Cuốn Chiếu An Toàn"]:
            self.process_mode_cb.setCurrentText(saved_mode)
        else:
            self.process_mode_cb.setCurrentIndex(0)
        def on_process_mode_changed(text):
            if getattr(self, '_is_loading_settings', False): return
            self.process_mode_var.set(text)
            self._on_process_mode_changed(text)
            save_system_config({"PROCESS_MODE": text})
            self.save_session()
        self.process_mode_cb.currentTextChanged.connect(on_process_mode_changed)
        row_gpu_b.addWidget(self.process_mode_cb, stretch=1)

        self.auto_clean_widget = QWidget()
        _ac_layout = QHBoxLayout(self.auto_clean_widget)
        _ac_layout.setContentsMargins(0, 0, 0, 0)
        _ac_layout.setSpacing(3)
        _ac_layout.addWidget(QLabel("Xả Model:"))
        self.auto_clean_entry = QLineEdit(str(SYS_CFG.get("AUTO_CLEAN", "50")))
        self.auto_clean_entry.setPlaceholderText("0 = Tắt")
        self.auto_clean_entry.setToolTip("Chu kỳ dọn dẹp RAM/VRAM theo số chunk (Băng chuyền) hoặc số file (Cuốn chiếu).\n👉 Nhập 0 = TẮT HOÀN TOÀN.")
        self.auto_clean_entry.setFixedWidth(50)
        self.auto_clean_entry.setFixedHeight(24)
        self.auto_clean_entry.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.auto_clean_unit_lbl = QLabel("chunk")
        def on_auto_clean_changed(v=None):
            if getattr(self, '_is_loading_settings', False) or getattr(self, '_is_switching_mode', False): return
            txt = self.auto_clean_entry.text().strip()
            if txt != "":
                mode = getattr(self, 'process_mode_var', MockVar("1. Băng Chuyền Tốc Độ Cao")).get()
                if mode.startswith("1."):
                    self.auto_clean_var.set(txt)
                    save_system_config({"AUTO_CLEAN": txt})
                else:
                    self.auto_clean_files_var.set(txt)
                    save_system_config({"AUTO_CLEAN_FILES": txt})
                self.save_session()
        self.auto_clean_entry.textChanged.connect(on_auto_clean_changed)
        self.auto_clean_entry.editingFinished.connect(on_auto_clean_changed)
        _ac_layout.addWidget(self.auto_clean_entry)
        _ac_layout.addWidget(self.auto_clean_unit_lbl)
        row_gpu_b.addWidget(self.auto_clean_widget)
        mid_vbox.addLayout(row_gpu_b)

        sf_layout.addWidget(self.mid_set_widget)

        settings_frame.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        left_layout.addWidget(settings_frame)
        left_layout.addStretch()

        # ── NÚT HÀNH ĐỘNG CHÍNH (ĐẶT LẠI DƯỚI CÙNG CỘT TRÁI) ──
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        btn_row.setContentsMargins(0, 4, 0, 0)
        self.btn_run = QPushButton("🚀 BẮT ĐẦU XUẤT")
        self.btn_run.setObjectName("btn_run")
        self.btn_run.setFixedHeight(36)
        self.btn_run.clicked.connect(self.start_processing)
        btn_row.addWidget(self.btn_run, stretch=4)

        self.btn_pause = QPushButton("⏸ TẠM DỪNG")
        self.btn_pause.setObjectName("btn_pause")
        self.btn_pause.setFixedHeight(36)
        self.btn_pause.setEnabled(False)
        self.btn_pause.clicked.connect(self.toggle_pause)
        btn_row.addWidget(self.btn_pause, stretch=3)

        self.btn_cancel = QPushButton("🛑 HỦY")
        self.btn_cancel.setObjectName("btn_cancel")
        self.btn_cancel.setFixedHeight(36)
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel_processing)
        btn_row.addWidget(self.btn_cancel, stretch=3)
        left_layout.addLayout(btn_row)

        bottom_splitter.addWidget(left_panel)

        # ══════ CỘT PHẢI: 5. Tiến trình & Nhật Ký ══════
        right_panel = QWidget()
        right_vbox = QVBoxLayout(right_panel)
        right_vbox.setContentsMargins(0, 0, 0, 0)
        right_vbox.setSpacing(4)

        progress_frame = QGroupBox("5. Tiến Trình && Nhật Ký")
        pf = QVBoxLayout(progress_frame)
        pf.setSpacing(6)
        pf.setContentsMargins(10, 10, 10, 8)

        progress_bar_row = QHBoxLayout()
        progress_bar_row.setSpacing(8)
        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.progress.setFixedHeight(18)
        progress_bar_row.addWidget(self.progress, stretch=1)
        self.progress_percent = QLabel("0%")
        self.progress_percent.setStyleSheet("font-weight: bold; font-size: 9.5pt;")
        progress_bar_row.addWidget(self.progress_percent)
        self.eta_label = QLabel("⏳ Còn lại: --:--")
        self.eta_label.setStyleSheet("color: #bb86fc; font-weight: bold; font-size: 9.5pt;")
        progress_bar_row.addWidget(self.eta_label)
        pf.addLayout(progress_bar_row)

        self.status_label = QLabel("✅ Hệ thống V28 - Ultimate Workflow đã sẵn sàng.")
        self.status_label.setStyleSheet("color: #4caf50; font-weight: bold; font-family: Consolas; font-size: 9pt;")
        pf.addWidget(self.status_label)

        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        self.txt_log.setStyleSheet("background-color: #181825; color: #a6e3a1; font-family: Consolas; font-size: 9pt; border: 1px solid #313244; border-radius: 4px;")
        self.txt_log.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        self.txt_log.setMinimumHeight(80)
        pf.addWidget(self.txt_log, stretch=1)

        right_vbox.addWidget(progress_frame)
        bottom_splitter.addWidget(right_panel)
        self.bottom_splitter = bottom_splitter
        bottom_splitter.setSizes([450, 750])
        bottom_splitter.setStretchFactor(0, 0)
        bottom_splitter.setStretchFactor(1, 1)

        main_layout.addWidget(bottom_splitter)

        QTimer.singleShot(50, self.toggle_gpu_options)
        QTimer.singleShot(80, lambda: self.bottom_splitter.setSizes([450, 850]))


    def toggle_gpu_options(self):
        if self.use_gpu_var.get():
            self.cpu_threads_lbl.setText("Tổng luồng:")
            self.mid_set_widget.show()
        else:
            self.cpu_threads_lbl.setText("Luồng CPU:")
            self.mid_set_widget.hide()
        if hasattr(self, 'queue_items'):
            self.calculate_queue_duration()




    def _on_process_mode_changed(self, text):
        """Cập nhật nhãn đơn vị và giá trị ô 'Xả Model' theo chế độ xử lý (Băng chuyền: chunk, Cuốn chiếu: file)."""
        self._is_switching_mode = True
        try:
            if hasattr(self, 'auto_clean_unit_lbl') and hasattr(self, 'auto_clean_entry'):
                if text.startswith("1."):
                    self.auto_clean_unit_lbl.setText("chunk")
                    val = str(self.auto_clean_var.get() or SYS_CFG.get("AUTO_CLEAN", "50"))
                    self.auto_clean_entry.setText(val)
                    self.auto_clean_entry.setToolTip("Chu kỳ dọn dẹp RAM/VRAM theo số chunk đã xuất (Băng chuyền).\n👉 Nhập 0 = TẮT HOÀN TOÀN.")
                else:
                    self.auto_clean_unit_lbl.setText("file")
                    val = str(self.auto_clean_files_var.get() or SYS_CFG.get("AUTO_CLEAN_FILES", "1"))
                    self.auto_clean_entry.setText(val)
                    self.auto_clean_entry.setToolTip("Chu kỳ xả & nạp lại lõi TTS theo số file đã xuất (Cuốn chiếu).\n👉 Nhập 1 = Mỗi file xả 1 lần (Khuyên dùng - chống tràn RAM).\n👉 Nhập 2 = Cứ 2 file xả 1 lần.\n👉 Nhập 0 = TẮT (Không xả lõi giữa các file).")
            if hasattr(self, 'auto_clean_widget'):
                self.auto_clean_widget.show()
        finally:
            self._is_switching_mode = False

    # ==========================================
    # CỬA SỔ CÀI ĐẶT TỐI ƯU Ổ ĐĨA
    # ==========================================

    def browse_core_dir(self):
        """Chọn thư mục lõi (chứa piper, Piper_Voices, TempAudio) và lưu vào JSON"""
        current = self.core_dir_entry.text() if hasattr(self, 'core_dir_entry') else ""
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Lõi (chứa piper, Piper_Voices...)", current)
        if d:
            self.core_dir_entry.setText(d)
            self._apply_core_dir(d)

    def _apply_core_dir(self, base_dir):
        """Áp dụng thư mục lõi: tự nhận diện các thư mục con và lưu config JSON"""
        base_dir = base_dir.strip()
        if not base_dir or not os.path.exists(base_dir):
            return

        # Tự động nhận diện các thư mục con
        new_temp = os.path.join(base_dir, "TempAudio")
        new_voices = detect_piper_voices_dir(base_dir)
        new_bin = detect_piper_bin_dir(base_dir)

        # Cập nhật DIRS global
        DIRS["TEMP"] = new_temp
        DIRS["PIPER"] = new_voices
        DIRS["PIPER_BIN"] = new_bin
        global PIPER_EXE
        PIPER_EXE = os.path.join(DIRS["PIPER_BIN"], "piper.exe")

        # Tạo thư mục nếu chưa có
        for p in [new_temp, new_voices, new_bin]:
            try: os.makedirs(p, exist_ok=True)
            except: pass

        # Lưu vào JSON config
        save_system_config({"CORE_DIR": base_dir, "TEMP": new_temp, "PIPER": new_voices, "PIPER_BIN": new_bin})

        self.auto_rename_piper_models()
        self.refresh_voices()

    # ==========================================
    # QUẢN LÝ LƯU/TẢI TIẾN TRÌNH & THOÁT
    # ==========================================
    def shutdown(self):
        self.is_cancelled = True
        self.is_running = False
        self.save_session()
        import gc
        gc.collect()

    def closeEvent(self, event):
        is_standalone = self.parent() is None and not any(
            w.inherits("QMainWindow") and hasattr(w, "tabs") for w in QApplication.topLevelWidgets()
        )

        if self.is_running and not self.is_paused:
            msg = "Phần mềm đang XUẤT AUDIO. Thoát lúc này có thể làm hỏng file đang xuất dở.\n\nBạn có chắc chắn muốn dừng và thoát ngay lập tức?"
            if QMessageBox.question(self, "Xác nhận đóng", msg, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
                self.shutdown()
                event.accept()
                if is_standalone:
                    import os
                    os._exit(0)
            else:
                event.ignore()
                return

        elif self.queue_items:
            box = QMessageBox(self)
            box.setWindowTitle("Lưu Hàng Đợi Xuất")
            box.setText(
                f"Còn {len(self.queue_items)} kịch bản đang chờ xuất trong hàng đợi.\n\n"
                "Bạn có muốn lưu lại danh sách này để tiếp tục vào lần sau không?"
            )
            btn_yes = box.addButton("Lưu & Thoát", QMessageBox.ButtonRole.YesRole)
            btn_no = box.addButton("Không lưu & Thoát", QMessageBox.ButtonRole.NoRole)
            btn_cancel = box.addButton("Hủy", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(btn_yes)
            box.exec()

            clicked = box.clickedButton()
            if clicked == btn_cancel:
                event.ignore()
                return
            elif clicked == btn_no:
                self.queue_items = []
                self.shutdown()
                event.accept()
            else:  # btn_yes
                self.shutdown()
                event.accept()

            if is_standalone:
                import os
                os._exit(0)
        else:
            if QMessageBox.question(self, "Xác nhận đóng", "Bạn có chắc chắn muốn đóng tab này?") == QMessageBox.StandardButton.Yes:
                self.shutdown()
                event.accept()
                if is_standalone:
                    import os
                    os._exit(0)
            else:
                event.ignore()

    def save_session(self):
        try:
            in_d = self.in_dir_var.get().strip() if hasattr(self, 'in_dir_var') else ""
            if not in_d and hasattr(self, 'in_dir_entry'): in_d = self.in_dir_entry.text().strip()
            
            out_d = self.out_dir_var.get().strip() if hasattr(self, 'out_dir_var') else ""
            if not out_d and hasattr(self, 'out_dir_entry'): out_d = self.out_dir_entry.text().strip()
            
            core_d = self.core_dir_entry.text().strip() if hasattr(self, 'core_dir_entry') else ""
            voice_val = self.voice_combobox.currentText() if hasattr(self, 'voice_combobox') else ""
            speed_val = self.speed_var.get() if hasattr(self, 'speed_var') else "1.00"

            # Bảo vệ hàng đợi chưa kịp khôi phục: Nếu queue_items đang rỗng và chưa qua bước check_restore_queue,
            # giữ nguyên queue cũ trong session_data.json thay vì ghi đè bằng rỗng!
            saved_queue = getattr(self, 'queue_items', [])
            if not saved_queue and not getattr(self, '_restore_queue_handled', False) and os.path.exists(SESSION_FILE):
                try:
                    with open(SESSION_FILE, "r", encoding="utf-8") as old_f:
                        old_state = json.load(old_f)
                        old_q = old_state.get("queue", [])
                        if isinstance(old_q, list) and old_q:
                            saved_queue = old_q
                except Exception:
                    pass

            state = {
                "in_dir": in_d,
                "out_dir": out_d,
                "core_dir": core_d,
                "voice": voice_val,
                "speed": speed_val,
                "use_gpu": getattr(self, 'use_gpu_var', MockVar(False)).get(),
                "gpu_threads": getattr(self, 'gpu_threads_var', MockVar("1")).get(),
                "cpu_threads": getattr(self, 'cpu_threads_var', MockVar("4")).get(),
                "max_ram": getattr(self, 'max_ram_var', MockVar("28")).get(),
                "chunk_size": getattr(self, 'chunk_size_var', MockVar("800")).get(),
                "bitrate": getattr(self, 'bitrate_var', MockVar("256 kbps (WAV 16000Hz - Khuyên Dùng ⭐)")).get(),
                "stable_vol": getattr(self, 'stable_vol_var', MockVar(True)).get(),
                "pause_cfg": getattr(self, 'pause_cfg_var', MockVar("Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)")).get(),
                "process_mode": getattr(self, 'process_mode_var', MockVar("1. Băng Chuyền Tốc Độ Cao")).get(),
                "auto_clean": getattr(self, 'auto_clean_var', MockVar("50")).get(),
                "auto_clean_files": getattr(self, 'auto_clean_files_var', MockVar("1")).get(),
                "batch_gpu": getattr(self, 'batch_gpu_var', MockVar("8")).get(),
                "batch_sentences": getattr(self, 'batch_sentences_var', MockVar("8")).get(),
                "batch_cpu": getattr(self, 'batch_cpu_var', MockVar("2")).get(),
                "queue": saved_queue,
                "history_speed": getattr(self, 'export_history_speed', []),
                "export_history": getattr(self, 'export_history_files', [])
            }
            os.makedirs(os.path.dirname(SESSION_FILE), exist_ok=True)
            with open(SESSION_FILE, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=4)

            # Đồng bộ toàn diện vào system_config.json
            save_system_config({
                "INPUT": in_d,
                "OUTPUT": out_d,
                "CORE_DIR": core_d,
                "VOICE": voice_val,
                "SPEED": speed_val,
                "BITRATE": state["bitrate"],
                "STABLE_VOL": state["stable_vol"],
                "PAUSE_CFG": state["pause_cfg"],
                "AUTO_CLEAN": state["auto_clean"],
                "AUTO_CLEAN_FILES": state.get("auto_clean_files", "1"),
                "BATCH_GPU": state["batch_gpu"],
                "BATCH_SENTENCES": state["batch_sentences"],
                "BATCH_CPU": state["batch_cpu"],
                "CHUNK_SIZE": state["chunk_size"],
                "PROCESS_MODE": state["process_mode"],
                "CPU_THREADS": state["cpu_threads"],
                "GPU_THREADS": state["gpu_threads"],
                "MAX_RAM": state["max_ram"],
                "USE_GPU": state["use_gpu"]
            })

            # Lưu file lịch sử xuất riêng biệt
            if hasattr(self, 'export_history_files') and self.export_history_files:
                try:
                    with open(EXPORT_HISTORY_FILE, "w", encoding="utf-8") as hf:
                        json.dump(self.export_history_files, hf, ensure_ascii=False, indent=4)
                except Exception:
                    pass
        except Exception as e:
            print(f"Lỗi khi lưu phiên làm việc: {e}")

    def load_session_settings(self):
        """Khôi phục các cài đặt phiên trước (đường dẫn, giọng, tốc độ...) nhanh chóng không quét đĩa"""
        self._is_loading_settings = True
        try:
            state = {}
            if os.path.exists(SESSION_FILE):
                try:
                    with open(SESSION_FILE, "r", encoding="utf-8") as f:
                        state = json.load(f)
                except Exception:
                    state = {}

            # Input dir - sync cả MockVar lẫn widget và DIRS
            in_dir = state.get("in_dir", SYS_CFG.get("INPUT", DIRS["INPUT"]))
            self.in_dir_var.set(in_dir)
            self.in_dir_entry.setText(in_dir)
            DIRS["INPUT"] = in_dir

            # Output dir - sync cả MockVar lẫn widget và DIRS
            out_dir = state.get("out_dir", SYS_CFG.get("OUTPUT", DIRS["OUTPUT"]))
            self.out_dir_var.set(out_dir)
            self.out_dir_entry.setText(out_dir)
            DIRS["OUTPUT"] = out_dir

            # Core dir
            core_dir = state.get("core_dir", SYS_CFG.get("CORE_DIR", ""))
            if core_dir and os.path.exists(core_dir) and hasattr(self, 'core_dir_entry'):
                self.core_dir_entry.setText(core_dir)

            # Lịch sử các file đã xuất
            self.export_history_files = state.get("export_history", [])
            if not self.export_history_files and os.path.exists(EXPORT_HISTORY_FILE):
                try:
                    with open(EXPORT_HISTORY_FILE, "r", encoding="utf-8") as hf:
                        self.export_history_files = json.load(hf)
                except Exception:
                    pass

            # Voice đã lưu
            self._saved_voice = state.get("voice", SYS_CFG.get("VOICE", ""))

            # Speed - sync entry và MockVar
            speed = float(state.get("speed", SYS_CFG.get("SPEED", 1.0)))
            self.speed_var.set(f"{speed:.2f}")
            self.speed_entry.setText(f"{speed:.2f}")

            # GPU checkbox
            use_gpu = state.get("use_gpu", SYS_CFG.get("USE_GPU", False))
            self.use_gpu_var.set(use_gpu)
            self.chk_gpu.setChecked(bool(use_gpu))
            self.toggle_gpu_options()

            # GPU threads
            gpu_t = str(state.get("gpu_threads", SYS_CFG.get("GPU_THREADS", "1")))
            self.gpu_threads_var.set(gpu_t)
            self.gpu_threads_spin.setValue(int(gpu_t))

            # CPU threads
            cpu_t = str(state.get("cpu_threads", SYS_CFG.get("CPU_THREADS", "4")))
            self.cpu_threads_var.set(cpu_t)
            self.cpu_threads_spin.setValue(int(cpu_t))

            # Max RAM
            ram = str(state.get("max_ram", SYS_CFG.get("MAX_RAM", "28")))
            self.max_ram_var.set(ram)
            self.max_ram_entry.setText(str(ram))

            # Chunk size
            chunk = str(state.get("chunk_size", SYS_CFG.get("CHUNK_SIZE", "800")))
            self.chunk_size_var.set(chunk)
            self.chunk_size_entry.setText(str(chunk))

            # Bitrate (chuyển đổi mượt nếu cấu hình cũ đang lưu nhãn MP3 sang WAV tương ứng)
            saved_bitrate = str(state.get("bitrate", SYS_CFG.get("BITRATE", "256 kbps (WAV 16000Hz - Khuyên Dùng ⭐)")))
            if "MP3" in saved_bitrate:
                kb_val = parse_bitrate_kbps(saved_bitrate)
                matched_preset = next((p for p in BITRATE_PRESETS if p.startswith(f"{kb_val} ")), f"{kb_val} kbps (WAV)")
                saved_bitrate = matched_preset
            if hasattr(self, 'bitrate_var'):
                self.bitrate_var.set(saved_bitrate)
            if hasattr(self, 'bitrate_cb'):
                self.bitrate_cb.blockSignals(True)
                self.bitrate_cb.setCurrentText(saved_bitrate)
                self.bitrate_cb.blockSignals(False)

            # Âm lượng ổn định
            stable_vol = state.get("stable_vol", SYS_CFG.get("STABLE_VOL", True))
            if hasattr(self, 'stable_vol_var'):
                self.stable_vol_var.set(bool(stable_vol))
            if hasattr(self, 'chk_stable_vol'):
                self.chk_stable_vol.blockSignals(True)
                self.chk_stable_vol.setChecked(bool(stable_vol))
                self.chk_stable_vol.blockSignals(False)

            # Nhịp nghỉ dấu câu
            saved_pause = str(state.get("pause_cfg", SYS_CFG.get("PAUSE_CFG", "Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)")))
            if hasattr(self, 'pause_cfg_var'):
                self.pause_cfg_var.set(saved_pause)
            if hasattr(self, 'pause_cb'):
                self.pause_cb.blockSignals(True)
                self.pause_cb.setCurrentText(saved_pause)
                self.pause_cb.blockSignals(False)

            # Process mode
            mode = str(state.get("process_mode", SYS_CFG.get("PROCESS_MODE", "1. Băng Chuyền Tốc Độ Cao")))
            if hasattr(self, 'process_mode_var'):
                self.process_mode_var.set(mode)
                self.process_mode_cb.setCurrentText(mode)
                self._on_process_mode_changed(mode)

            auto_clean = str(state.get("auto_clean", SYS_CFG.get("AUTO_CLEAN", "50")))
            if hasattr(self, 'auto_clean_var'):
                self.auto_clean_var.set(auto_clean)

            auto_clean_files = str(state.get("auto_clean_files", SYS_CFG.get("AUTO_CLEAN_FILES", "1")))
            if hasattr(self, 'auto_clean_files_var'):
                self.auto_clean_files_var.set(auto_clean_files)

            if hasattr(self, 'process_mode_var'):
                self._on_process_mode_changed(self.process_mode_var.get())

            batch_gpu = str(state.get("batch_gpu", state.get("batch_sentences", SYS_CFG.get("BATCH_GPU", SYS_CFG.get("BATCH_SENTENCES", "8")))))
            if hasattr(self, 'batch_gpu_var'):
                self.batch_gpu_var.set(batch_gpu)
                self.batch_sentences_var.set(batch_gpu)
                if hasattr(self, 'batch_gpu_spin'):
                    try: self.batch_gpu_spin.setValue(int(batch_gpu))
                    except: pass

            batch_cpu = str(state.get("batch_cpu", SYS_CFG.get("BATCH_CPU", "2")))
            if hasattr(self, 'batch_cpu_var'):
                self.batch_cpu_var.set(batch_cpu)
                if hasattr(self, 'batch_cpu_spin'):
                    try: self.batch_cpu_spin.setValue(int(batch_cpu))
                    except: pass

            self.export_history_speed = state.get("history_speed", [])
        except Exception as e:
            print(f"Lỗi khi tải cài đặt phiên làm việc: {e}")
        finally:
            self._is_loading_settings = False

    def check_restore_queue(self):
        """
        Kiểm tra danh sách kịch bản chưa xuất dở dang từ phiên trước khi khởi động.
        Quy tắc:
        - CHỈ khôi phục các file CHƯA RENDER còn nằm trong hàng đợi (session_data.json).
        - Tuyệt đối không nạp lại các file đã render xong.
        - File render xong đã được xóa ngay lập tức khỏi queue trong JSON khi xuất.
        """
        if not os.path.exists(SESSION_FILE):
            return

        try:
            with open(SESSION_FILE, "r", encoding="utf-8") as f:
                state = json.load(f)
            queue = state.get("queue", [])
            if not isinstance(queue, list) or not queue:
                return

            in_dir = self.in_dir_var.get().strip() if hasattr(self, 'in_dir_var') else ""
            valid_queue = []
            seen_fulls = set()
            folders = []

            for it in queue:
                rel = it.get("rel", "")
                full_path = it.get("full", "")
                if not full_path or not os.path.exists(full_path):
                    if in_dir and rel:
                        cand = os.path.normpath(os.path.join(in_dir, rel))
                        if os.path.exists(cand):
                            full_path = cand

                if full_path and os.path.exists(full_path) and full_path not in seen_fulls:
                    seen_fulls.add(full_path)
                    rel_clean = rel or os.path.basename(full_path)
                    rel_dir = os.path.dirname(rel_clean)
                    f_name = rel_dir if rel_dir else "[Thư mục gốc]"
                    if f_name not in folders:
                        folders.append(f_name)

                    valid_queue.append({
                        "full": full_path,
                        "rel": rel_clean,
                        "rel_dir": rel_dir,
                        "rel_lower": rel_clean.lower(),
                        "checked": False
                    })

            if not valid_queue:
                self.queue_items = []
                self.save_session()
                return

            summary_folders = ", ".join(folders[:3])
            if len(folders) > 3:
                summary_folders += f" và {len(folders) - 3} truyện khác"

            msg = (
                f"Phát hiện danh sách <b>{len(valid_queue)} kịch bản CHƯA XUẤT</b> dở dang từ phiên trước:\n"
                f"• Truyện: <b>{summary_folders}</b>\n"
                f"• Tổng cộng: <b>{len(valid_queue)} kịch bản đang chờ</b>\n\n"
                f"👉 Bạn có muốn khôi phục lại danh sách này vào Hàng đợi để tiếp tục xuất không?"
            )

            reply = QMessageBox.question(
                self,
                "[Xuất Âm Thanh] Tiếp Tục Hàng Đợi Chưa Xuất",
                msg,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes
            )

            if reply == QMessageBox.StandardButton.Yes:
                self.queue_items = valid_queue
                self.update_queue_listbox_view()
                self.filter_available_files()
                self.save_session()
                self.update_log(f"🔄 Đã khôi phục {len(self.queue_items)} kịch bản chưa xuất ({len(folders)} truyện) vào hàng đợi.", "#bb86fc")
            else:
                self.queue_items = []
                self.save_session()
                self.update_queue_listbox_view()
                self.filter_available_files()
                self.update_log("ℹ️ Đã làm mới hàng đợi theo yêu cầu.", "#7f849c")

        except Exception as e:
            debug_log(f"Lỗi khi khôi phục hàng đợi: {e}")

    def load_session(self):
        self.load_session_settings()
        self.refresh_voices()
        self.refresh_input_dir()
        self.check_restore_queue()

    # ==========================================
    # CÁC HÀM UI, FILTER & DRAG-DROP
    # ==========================================
    def browse_input(self):
        d = QFileDialog.getExistingDirectory(self, 'Chọn thư mục Kịch Bản', self.in_dir_var.get())
        if d:
            self.in_dir_var.set(d)
            self.in_dir_entry.setText(d)
            DIRS["INPUT"] = d
            save_system_config({"INPUT": d})
            self.save_session()
            self.refresh_input_dir()

    def browse_output(self):
        d = QFileDialog.getExistingDirectory(self, 'Chọn thư mục Xuất Audio', self.out_dir_var.get())
        if d: 
            self.out_dir_var.set(d)
            self.out_dir_entry.setText(d)
            DIRS["OUTPUT"] = d
            save_system_config({"OUTPUT": d})
            self.save_session()

    def set_piper_dir(self, d):
        d = d.strip()
        if not d: return
        resolved_voices = detect_piper_voices_dir(d)
        DIRS["PIPER"] = resolved_voices
        
        resolved_bin = detect_piper_bin_dir(d)
        DIRS["PIPER_BIN"] = resolved_bin
        global PIPER_EXE
        PIPER_EXE = os.path.join(DIRS["PIPER_BIN"], "piper.exe")
        
        save_system_config({"PIPER": DIRS["PIPER"], "PIPER_BIN": DIRS["PIPER_BIN"]})
        self.auto_rename_piper_models()
        self.refresh_voices()

    def on_speed_change(self, val):
        try:
            if hasattr(self, 'speed_var'):
                current_val = float(self.speed_var.get())
                new_val = float(val)
                if abs(current_val - new_val) > 0.01:
                    self.speed_var.set(f"{new_val:.2f}")
        except ValueError:
            if hasattr(self, 'speed_var'):
                self.speed_var.set(f"{float(val):.2f}")
        self.calculate_queue_duration()

    def _load_folder_scripts(self, folder_name):
        """Tải các file .txt của một thư mục truyện cụ thể khi được chọn (On-demand/Lazy Loading)"""
        if not folder_name:
            return []
        if folder_name in self._folder_cache:
            return self._folder_cache[folder_name]

        in_dir = self.in_dir_var.get().strip() if hasattr(self, 'in_dir_var') else ""
        if not in_dir or not os.path.exists(in_dir):
            return []

        items = []
        try:
            if folder_name == "[Thư mục gốc]":
                with os.scandir(in_dir) as entries:
                    for entry in entries:
                        if entry.is_file() and entry.name.lower().endswith('.txt'):
                            full = os.path.normpath(entry.path)
                            rel = entry.name
                            items.append({
                                "full": full,
                                "rel": rel,
                                "rel_dir": "",
                                "rel_lower": rel.lower(),
                                "checked": False
                            })
            else:
                target_dir = os.path.join(in_dir, folder_name)
                if os.path.exists(target_dir):
                    for root, _, files in os.walk(target_dir):
                        for file in files:
                            if file.lower().endswith('.txt'):
                                full = os.path.normpath(os.path.join(root, file))
                                rel = os.path.relpath(full, in_dir)
                                rel_dir = os.path.dirname(rel)
                                items.append({
                                    "full": full,
                                    "rel": rel,
                                    "rel_dir": rel_dir,
                                    "rel_lower": rel.lower(),
                                    "checked": False
                                })
        except Exception as e:
            debug_log(f"Lỗi đọc thư mục {folder_name}: {e}")

        items.sort(key=lambda x: natural_sort_key(x["rel"]))
        self._folder_cache[folder_name] = items
        return items

    def refresh_input_dir(self):
        in_dir = self.in_dir_var.get().strip() if hasattr(self, 'in_dir_var') else ""
        self.avail_items.clear()
        self._folder_cache.clear()
        self.available_folders.clear()

        folder_entries = []
        has_root_txt = False

        if in_dir and os.path.exists(in_dir):
            try:
                with os.scandir(in_dir) as it:
                    for entry in it:
                        try:
                            if entry.is_dir():
                                mtime = entry.stat().st_mtime
                                folder_entries.append((entry.name, mtime))
                            elif entry.is_file() and entry.name.lower().endswith('.txt'):
                                has_root_txt = True
                        except Exception:
                            pass
            except Exception as e:
                debug_log(f"Lỗi scandir input_dir: {e}")

        # Sắp xếp thư mục theo thời gian sửa đổi gần nhất (mới nhất lên đầu)
        folder_entries.sort(key=lambda x: x[1], reverse=True)
        sorted_folders = [f[0] for f in folder_entries]
        if has_root_txt:
            sorted_folders.insert(0, "[Thư mục gốc]")

        self.available_folders = sorted_folders

        # Khóa tín hiệu để tránh ComboBox kích hoạt filter_available_files liên tục gây giật lag
        self.folder_filter_cb.blockSignals(True)
        self.folder_filter_cb.clear()
        self.folder_filter_cb.addItems(["-- Chọn Thư mục để xem chương --", "Tất cả"] + self.available_folders)
        self.folder_filter_cb.setCurrentIndex(0)
        self.folder_filter_cb.blockSignals(False)

        if hasattr(self, 'search_entry') and self.search_entry.text():
            self.search_entry.blockSignals(True)
            self.search_entry.clear()
            self.search_entry.blockSignals(False)
            self.search_var.set("")

        self.filter_available_files()
        if hasattr(self, 'update_log'):
            self.update_log(f"📁 Đã tải nhanh danh sách {len(self.available_folders)} thư mục truyện.", "cyan")

    def filter_available_files(self, *args):
        import re
        search_term = re.sub(r'[\\/:*?"<>|]', '', self.search_var.get()).strip().lower()
        folder_term = self.folder_filter_cb.currentText().strip()

        self.filtered_avail_indices.clear()

        # Đặt lại trạng thái checkbox "Chọn tất cả" khi bộ lọc thay đổi
        if hasattr(self, 'chk_all_avail'):
            self.chk_all_avail.blockSignals(True)
            self.chk_all_avail.setChecked(False)
            self.chk_all_avail.blockSignals(False)

        queue_paths = set(q["full"] for q in self.queue_items)

        is_folder_filtered = bool(folder_term and folder_term not in ["-- Chọn Thư mục --", "-- Chọn Thư mục để xem chương --", "Tất cả"])
        is_all_selected = (folder_term == "Tất cả")

        # 1. TRƯỜNG HỢP: ĐÃ CHỌN MỘT THƯ MỤC CỤ THỂ
        if is_folder_filtered:
            folder_items = self._load_folder_scripts(folder_term)
            self.avail_items = folder_items

            for i, item in enumerate(self.avail_items):
                if item["full"] in queue_paths:
                    continue
                if search_term:
                    rel_lower = item.get("rel_lower")
                    if rel_lower is None:
                        rel_lower = item["rel"].lower()
                        item["rel_lower"] = rel_lower
                    if search_term not in rel_lower:
                        continue
                self.filtered_avail_indices.append(i)

            self.update_avail_listbox_view()
            return

        # 2. TRƯỜNG HỢP: CHỌN "TẤT CẢ" NHƯNG CHƯA TÌM KIẾM
        if is_all_selected and not search_term:
            self.avail_items = []
            self.update_avail_listbox_view(warning_too_many=True)
            return

        # 3. TRƯỜNG HỢP: CHƯA CHỌN THƯ MỤC VÀ CHƯA TÌM KIẾM
        if not search_term:
            self.avail_items = []
            self.update_avail_listbox_view()
            return

        # 4. TRƯỜNG HỢP: NGƯỜI DÙNG NHẬP TỪ KHÓA TÌM KIẾM KHI CHƯA CHỌN THƯ MỤC
        matched_folders = [f for f in self.available_folders if search_term in f.lower()]

        if not matched_folders:
            self.avail_items = []
            self.update_avail_listbox_view(not_found=True)
            return

        if len(matched_folders) > 10:
            self.avail_items = []
            self.update_avail_listbox_view(matched_folders_count=len(matched_folders))
            return

        # Khớp từ 1 đến 10 thư mục truyện -> Nạp các kịch bản của các thư mục khớp này
        combined_items = []
        for f_name in matched_folders:
            combined_items.extend(self._load_folder_scripts(f_name))

        self.avail_items = combined_items
        for i, item in enumerate(self.avail_items):
            if item["full"] in queue_paths:
                continue
            self.filtered_avail_indices.append(i)

        self.update_avail_listbox_view()

    def update_avail_listbox_view(self, warning_too_many=False, not_found=False, matched_folders_count=0):
        self.avail_listbox.setUpdatesEnabled(False)
        self.avail_listbox.clear()

        # Cập nhật tiêu đề hiển thị số lượng chương / tổng file
        if hasattr(self, 'avail_frame'):
            if self.filtered_avail_indices:
                self.avail_frame.setTitle(f"2. Danh sách Kịch bản có sẵn ({len(self.filtered_avail_indices)} chương)")
            elif hasattr(self, 'avail_items') and self.avail_items:
                self.avail_frame.setTitle(f"2. Danh sách Kịch bản có sẵn ({len(self.avail_items)} file)")
            else:
                self.avail_frame.setTitle("2. Danh sách Kịch bản có sẵn")

        if warning_too_many:
            hint_item = QListWidgetItem(f"⚠️ Có {len(self.available_folders)} thư mục truyện. Hãy chọn Thư mục cụ thể hoặc Nhập từ khóa tìm kiếm để tránh đơ máy.")
            hint_item.setFlags(Qt.ItemFlag.NoItemFlags)
            hint_item.setForeground(QColor('#f9e2af'))
            self.avail_listbox.addItem(hint_item)
            self.chk_all_avail.setEnabled(False)
            self.avail_listbox.setUpdatesEnabled(True)
            return

        if matched_folders_count > 0:
            hint_item = QListWidgetItem(f"🔍 Tìm thấy {matched_folders_count} thư mục truyện khớp. Vui lòng gõ cụ thể hơn hoặc chọn thư mục từ dropdown bên trên.")
            hint_item.setFlags(Qt.ItemFlag.NoItemFlags)
            hint_item.setForeground(QColor('#f9e2af'))
            self.avail_listbox.addItem(hint_item)
            self.chk_all_avail.setEnabled(False)
            self.avail_listbox.setUpdatesEnabled(True)
            return

        if not_found:
            search_term = self.search_var.get().strip()
            hint_item = QListWidgetItem(f"🔍 Không tìm thấy thư mục truyện nào khớp với '{search_term}'.")
            hint_item.setFlags(Qt.ItemFlag.NoItemFlags)
            hint_item.setForeground(QColor('#7f849c'))
            self.avail_listbox.addItem(hint_item)
            self.chk_all_avail.setEnabled(False)
            self.avail_listbox.setUpdatesEnabled(True)
            return

        if not self.filtered_avail_indices:
            folder_term = self.folder_filter_cb.currentText().strip()
            search_term = self.search_var.get().strip()
            is_folder_filtered = bool(folder_term and folder_term not in ["-- Chọn Thư mục --", "-- Chọn Thư mục để xem chương --", "Tất cả"])
            
            if not is_folder_filtered and not search_term:
                hint_item = QListWidgetItem("💡 Hãy chọn Thư mục (Lọc TM) hoặc Nhập từ khóa tìm kiếm để hiển thị chương...")
                hint_item.setFlags(Qt.ItemFlag.NoItemFlags)
                hint_item.setForeground(QColor('#89b4fa'))
                self.avail_listbox.addItem(hint_item)
            else:
                hint_item = QListWidgetItem("🔍 Không tìm thấy kịch bản nào phù hợp (hoặc tất cả đã được thêm vào hàng đợi).")
                hint_item.setFlags(Qt.ItemFlag.NoItemFlags)
                hint_item.setForeground(QColor('#7f849c'))
                self.avail_listbox.addItem(hint_item)

            self.chk_all_avail.setEnabled(False)
            self.avail_listbox.setUpdatesEnabled(True)
            return

        self.chk_all_avail.setEnabled(True)
        batch_items = []
        checked_indices = []
        for row, i in enumerate(self.filtered_avail_indices):
            item = self.avail_items[i]
            prefix = "[x] " if item["checked"] else "[ ] "
            batch_items.append(prefix + item["rel"])
            if item["checked"]:
                checked_indices.append(row)

        self.avail_listbox.addItems(batch_items)
        if checked_indices:
            hl_color = QColor('#334e68')
            for row in checked_indices:
                it = self.avail_listbox.item(row)
                if it: it.setBackground(hl_color)
        self.avail_listbox.setUpdatesEnabled(True)

    def update_queue_listbox_view(self):
        self.queue_listbox.setUpdatesEnabled(False)
        self.queue_listbox.clear()

        batch_items = []
        checked_indices = []
        for row, item in enumerate(self.queue_items):
            prefix = "[x] " if item["checked"] else "[ ] "
            num = f"{row+1:02d}. "
            batch_items.append(num + prefix + item["rel"])
            if item["checked"]:
                checked_indices.append(row)

        self.queue_listbox.addItems(batch_items)
        if checked_indices:
            hl_color = QColor('#4a3b2c')
            for row in checked_indices:
                it = self.queue_listbox.item(row)
                if it: it.setBackground(hl_color)
        self.queue_listbox.setUpdatesEnabled(True)

        self.calculate_queue_duration()
        self.save_session()

    def _get_file_clean_char_count(self, full_path):
        """Ước tính siêu tốc 0ms số ký tự văn bản dựa trên kích thước file và cache (không gây đơ GUI)"""
        if not hasattr(self, '_file_char_cache'):
            self._file_char_cache = {}
        cached = self._file_char_cache.get(full_path)
        if cached is not None:
            return cached
        try:
            # Tiếng Việt UTF-8 trung bình ~1.35 bytes / ký tự sau sanitize (chuẩn xác ~99.5%, tức thì 0ms)
            clean_len = int(os.path.getsize(full_path) / 1.35)
            self._file_char_cache[full_path] = clean_len
            return clean_len
        except Exception:
            return 0

    def calculate_queue_duration(self):
        total_chars = 0
        for item in self.queue_items:
            total_chars += self._get_file_clean_char_count(item["full"])

        # Thực tế chuẩn giọng đọc tiếng Việt Piper TTS: ~22.25 ký tự (đã sanitize) = 1 giây âm thanh ở tốc độ 1.0x
        # (Khớp thực tế 100%: Kịch bản ch1-ch10 ~91,500 ký tự -> xuất ra đúng ~01:08:33 = 4,113 giây)
        # Điều chỉnh nhẹ tốc độ ký tự/giây dự kiến theo thiết lập Nhịp nghỉ dấu câu
        pause_str = self.pause_cb.currentText() if hasattr(self, 'pause_cb') else getattr(self, 'pause_cfg_var', MockVar("")).get()
        c_sec, p_sec, para_sec, active_custom = parse_pause_config(pause_str)
        if not active_custom:
            base_speed_chars_per_sec = 22.25
        else:
            # So với nhịp gốc AI (0.40s | 0.60s), tính độ giãn thời gian trung bình trên mỗi câu (~85 ký tự)
            extra_sec_per_85_chars = (p_sec - 0.40) * 0.8 + (para_sec - 0.60) * 0.25
            base_sec_for_85 = 85.0 / 22.25
            adj_sec_for_85 = max(2.5, base_sec_for_85 + extra_sec_per_85_chars)
            base_speed_chars_per_sec = 85.0 / adj_sec_for_85
        try:
            current_speed = max(0.1, float(self.speed_var.get()))
        except ValueError:
            current_speed = 1.0

        # Lấy chuỗi Bitrate trực tiếp từ combobox (nếu đã khởi tạo) để luôn nhạy tức thì khi gõ phím
        if hasattr(self, 'bitrate_cb'):
            br_str = self.bitrate_cb.currentText()
        else:
            br_str = getattr(self, 'bitrate_var', MockVar("256")).get()
        kbps = parse_bitrate_kbps(br_str)

        if kbps in (352, 353):
            target_sr = 22050
            disp_kbps = 352
        else:
            target_sr = max(4000, min(96000, int(round((kbps * 1000.0) / 16.0))))
            disp_kbps = int(target_sr * 16 // 1000)

        if total_chars > 0:
            est_seconds = total_chars / base_speed_chars_per_sec / current_speed
            # Dung lượng WAV 16-bit PCM Mono thực tế = Thời lượng (giây) * Tần số mẫu (Hz) * 2 bytes + 44 bytes header
            est_size_bytes = est_seconds * target_sr * 2.0 + 44.0
            if est_size_bytes > 1024**3:
                size_str = f"{est_size_bytes / (1024**3):.2f} GB"
            else:
                size_str = f"{est_size_bytes / (1024**2):.1f} MB"

            history_speed = getattr(self, 'export_history_speed', [])
            if history_speed and len(history_speed) > 0:
                # Lọc bỏ các giá trị lịch sử quá cũ/thấp bất thường (< 150 chars/s)
                valid_hist = [s for s in history_speed if s > 150]
                avg_speed = (sum(valid_hist) / len(valid_hist)) if valid_hist else (sum(history_speed) / len(history_speed))
            else:
                # Ước tính sát thực tế theo số luồng và chế độ GPU/CPU khi chạy lần đầu
                try:
                    t_cnt = int(self.cpu_threads_var.get())
                except Exception:
                    t_cnt = 4
                use_g = getattr(self, 'use_gpu_var', MockVar(False)).get()
                avg_speed = (450.0 + t_cnt * 75.0) if use_g else (t_cnt * 95.0)

            est_export_seconds = max(1.0, total_chars / max(1.0, avg_speed))
            est_rt_factor = est_seconds / est_export_seconds if est_export_seconds > 0 else 0.0

            self.queue_duration_label.setText(
                f"⏱️ Tổng Audio: ~ {format_time(est_seconds)} | 💾 Ước tính ({disp_kbps}kbps): ~ {size_str} | ⌛ Xử lý: ~ {format_time(est_export_seconds)} (⚡~{est_rt_factor:.1f}x)"
            )
        else:
            self.queue_duration_label.setText(
                f"⏱️ Tổng Audio: 00:00 | 💾 Ước tính ({disp_kbps}kbps): 0 MB | ⌛ Xử lý: 00:00"
            )


    def on_avail_item_clicked(self, item):
        if not self.filtered_avail_indices:
            return
        idx_view = self.avail_listbox.row(item)
        if 0 <= idx_view < len(self.filtered_avail_indices):
            real_idx = self.filtered_avail_indices[idx_view]
            new_state = not self.avail_items[real_idx]["checked"]
            self.avail_items[real_idx]["checked"] = new_state
            prefix = "[x] " if new_state else "[ ] "
            item.setText(prefix + self.avail_items[real_idx]["rel"])
            if new_state:
                item.setBackground(QColor('#334e68'))
            else:
                item.setBackground(QColor('transparent'))

    def on_queue_item_clicked(self, item):
        idx = self.queue_listbox.row(item)
        if 0 <= idx < len(self.queue_items):
            new_state = not self.queue_items[idx]["checked"]
            self.queue_items[idx]["checked"] = new_state
            prefix = "[x] " if new_state else "[ ] "
            num = f"{idx+1:02d}. "
            item.setText(num + prefix + self.queue_items[idx]["rel"])
            if new_state:
                item.setBackground(QColor('#4a3b2c'))
            else:
                item.setBackground(QColor('transparent'))

    def toggle_all_avail(self, state=None):
        if not self.filtered_avail_indices:
            return
        is_checked = self.chk_all_avail.isChecked()
        for i in self.filtered_avail_indices:
            self.avail_items[i]["checked"] = is_checked
        self.update_avail_listbox_view()

    def toggle_all_queue(self, state=None):
        is_checked = self.chk_all_queue.isChecked()
        for item in self.queue_items:
            item["checked"] = is_checked
        self.update_queue_listbox_view()

    def add_to_queue(self):
        if not self.filtered_avail_indices:
            return
        to_add = [self.avail_items[i] for i in self.filtered_avail_indices if self.avail_items[i]["checked"]]
        for item in to_add:
            item["checked"] = False
            self.queue_items.append(item)
        self.chk_all_avail.setChecked(False)
        self.filter_available_files()
        self.update_queue_listbox_view()

    def remove_from_queue(self):
        to_keep = [item for item in self.queue_items if not item["checked"]]
        self.queue_items = to_keep
        self.chk_all_queue.setChecked(False)
        self.filter_available_files()
        self.update_queue_listbox_view()

    def remove_all_queue(self):
        self.queue_items.clear()
        self.chk_all_queue.setChecked(False)
        self.filter_available_files()
        self.update_queue_listbox_view()

    def create_empty_folders(self):
        if not self.queue_items:
            QMessageBox.warning(self, "Cảnh báo", "Hàng đợi trống! Hãy thêm truyện vào hàng đợi trước.")
            return

        out_dir_base = self.out_dir_var.get()
        created_folders = set()
        
        for item in self.queue_items:
            target_out_dir = os.path.join(out_dir_base, os.path.dirname(item["rel"]))
            if target_out_dir not in created_folders:
                os.makedirs(target_out_dir, exist_ok=True)
                os.makedirs(os.path.join(target_out_dir, "Videonen"), exist_ok=True)
                os.makedirs(os.path.join(target_out_dir, "dulieuedit"), exist_ok=True)
                created_folders.add(target_out_dir)
                
        QMessageBox.information(self, "Hoàn Tất", f"Đã tạo cấu trúc thư mục rỗng cho {len(created_folders)} truyện trong hàng đợi.")
        
        # Mở thư mục đầu tiên để người dùng dễ kiểm tra
        if created_folders:
            try:
                os.startfile(list(created_folders)[0])
            except:
                pass


    def refresh_voices(self):
        # Tự động nhận diện và sửa đường dẫn nếu chưa có file .onnx
        has_onnx = False
        piper_path = DIRS.get("PIPER", "")
        if piper_path and os.path.exists(piper_path):
            try:
                has_onnx = any(f.endswith('.onnx') and not f.endswith('.sherpa.onnx') and '_sherpa.onnx' not in f
                               for f in os.listdir(piper_path) if os.path.isfile(os.path.join(piper_path, f)))
            except: pass

        if not has_onnx:
            auto_p = detect_piper_voices_dir()
            if auto_p and auto_p != piper_path:
                DIRS["PIPER"] = auto_p
                if hasattr(self, 'core_dir_entry'):
                    self.core_dir_entry.setText(os.path.dirname(DIRS["PIPER"]))
                auto_bin = detect_piper_bin_dir()
                DIRS["PIPER_BIN"] = auto_bin
                global PIPER_EXE
                PIPER_EXE = os.path.join(DIRS["PIPER_BIN"], "piper.exe")
                save_system_config({"PIPER": DIRS["PIPER"], "PIPER_BIN": DIRS["PIPER_BIN"]})
                self.update_log(f"🔍 Tự động phát hiện thư mục Piper: {DIRS['PIPER']}", "blue")

        display_list = []
        target_dir = DIRS.get("PIPER", "")
        if target_dir and os.path.exists(target_dir):
            try:
                display_list = [f for f in sorted(os.listdir(target_dir))
                               if f.endswith('.onnx')
                               and not f.endswith('.sherpa.onnx')
                               and '_sherpa.onnx' not in f
                               and not f.endswith('.onnx.json')]
            except: pass

        self.voice_combobox.blockSignals(True)
        self.voice_combobox.clear()
        if display_list:
            self.voice_combobox.addItems(display_list)
            saved_v = getattr(self, '_saved_voice', '')
            if saved_v and saved_v in display_list:
                self.voice_combobox.setCurrentText(saved_v)
            else:
                self.voice_combobox.setCurrentIndex(0)
            self.voice_var.set(self.voice_combobox.currentText())
            self.update_log(f"🎙️ Đã quét được {len(display_list)} giọng đọc trong thư mục Piper: {os.path.basename(target_dir)}", "green")
        else:
            self.voice_combobox.addItems(["Trống!"])
            self.voice_combobox.setCurrentIndex(0)
            self.voice_var.set("Trống!")
            self.update_log(f"⚠️ Không tìm thấy file .onnx nào trong: {target_dir}. Vui lòng bấm '📂 Duyệt...' để chọn lại thư mục Piper!", "orange")
        self.voice_combobox.blockSignals(False)


    def _do_log(self, msg, color):
        color_map = {'black': '#ffffff', 'blue': '#89b4fa', 'purple': '#cba6f7', 'red': '#f38ba8', 'green': '#a6e3a1', 'orange': '#fab387'}
        c = color_map.get(color, color)
        self.status_label.setStyleSheet(f"color: {c}; font-weight: bold; font-family: Consolas;")
        self.status_label.setText(msg.strip())
        debug_log(msg)

    def _do_live_task(self, action, task_id, msg, color):
        if action == "update":
            self.live_tasks[task_id] = (msg, color)
            self._live_tasks_dirty = True
        elif action == "remove":
            if task_id in self.live_tasks:
                del self.live_tasks[task_id]
                self._live_tasks_dirty = True
        elif action == "clear":
            self.live_tasks.clear()
            self._live_tasks_dirty = True
            self._render_live_tasks()
            return
                
        if not hasattr(self, '_live_timer') or not self._live_timer.isActive():
            if hasattr(self, '_live_timer'):
                self._live_timer.start()

    def _render_live_tasks(self):
        if not hasattr(self, 'txt_log') or not getattr(self, '_live_tasks_dirty', False):
            if not self.live_tasks and hasattr(self, '_live_timer') and self._live_timer.isActive():
                self._live_timer.stop()
            return
        self._live_tasks_dirty = False
        
        color_map = {'black': '#cdd6f4', 'blue': '#89b4fa', 'purple': '#cba6f7', 'red': '#f38ba8', 'green': '#a6e3a1', 'orange': '#fab387'}
        
        lines = ["<span style='color: #cba6f7; font-weight: bold;'>--- Tiến độ Trực tiếp ---</span>"]
        for tid, (m, c) in self.live_tasks.items():
            hex_c = color_map.get(c, c)
            ts = datetime.datetime.now().strftime("%H:%M:%S")
            mem_info = ""
            if psutil:
                mem = psutil.Process().memory_info().rss / 1024 / 1024
                mem_info = f"[RAM: {mem:.1f}MB] "
            msg_text = m.strip()
            for kw in ("đang xuất:", "đã xong:"):
                if kw in msg_text:
                    prefix, rest = msg_text.split(kw, 1)
                    rest_clean = rest.strip()
                    r_idx = rest_clean.rfind(" ")
                    if r_idx != -1 and "/" in rest_clean[r_idx:]:
                        path_p = rest_clean[:r_idx].strip()
                        counter_p = rest_clean[r_idx:].strip()
                        msg_text = f"{prefix}{kw} {compact_rel_path(path_p)} {counter_p}"
                    else:
                        msg_text = f"{prefix}{kw} {compact_rel_path(rest_clean)}"
                    break
            lines.append(f"<span style='color: {hex_c};'>[{ts}] {mem_info}{msg_text}</span>")
            
        self.txt_log.setHtml("<br>".join(lines))
        self.txt_log.document().adjustSize()
        doc_height = self.txt_log.document().size().height()
        self.txt_log.setMinimumHeight(max(80, int(doc_height) + 12))

    def _do_progress(self, percent):
        self.progress.setValue(int(percent))
        self.progress_percent.setText(f"{int(percent)}%")

    def _do_eta(self, msg):
        self.eta_label.setText(msg)

    def _do_queue_update(self):
        self.update_queue_listbox_view()
        self.save_session()

    def _do_reset_ui(self):
        self.btn_run.setEnabled(True)
        self.btn_run.setText("🚀 BẮT ĐẦU XUẤT")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.setText("🛑 HỦY & DỪNG")
        self.btn_pause.setEnabled(False)
        self.btn_pause.setText("⏸ TẠM DỪNG")
        self.btn_pause.setObjectName("")
        self.btn_pause.style().unpolish(self.btn_pause)
        self.btn_pause.style().polish(self.btn_pause)
        self.eta_label.setText("⏳ Còn lại: --:--")

    def _do_run_on_main(self, func):
        try:
            func()
        except Exception as e:
            print(f"Error in _do_run_on_main: {e}")

    def _do_preview_btn(self, enabled, text):
        self.btn_preview.setEnabled(enabled)
        self.btn_preview.setText(text)

    def _do_bench_lbl(self, text):
        if hasattr(self, 'bench_lbl'): self.bench_lbl.setText(text)

    def _do_bench_prog(self, val):
        if hasattr(self, 'bench_prog'): self.bench_prog.setValue(val)

    def _do_bench_done(self, res_data):
        if hasattr(self, 'bench_top'):
            self._bench_done(self.bench_top, res_data)

    def _do_ask_retry(self, f, c):
        self.show_retry_dialog(f, c)

    def _do_finish(self, target_folder):
        def show_ask_dialog():
            if QMessageBox.question(self, "Hoàn Tất", "Đã xuất xong toàn bộ Audio! Bạn có muốn mở thư mục chứa file không?") == QMessageBox.StandardButton.Yes:
                try: os.startfile(target_folder)
                except: pass
        QTimer.singleShot(500, show_ask_dialog)

    def update_log(self, msg, color="#ffffff"):
        self.signal_log.emit(msg, color)

    def set_progress(self, percent):
        self.signal_progress.emit(percent)

    # ==========================================
    # LÕI NGHE THỬ
    # ==========================================
    def get_piper_length_scale(self):
        return str(round(1.0 / float(self.speed_var.get()), 2))

    def get_tts_engine(self, model_path, use_gpu, num_threads, batch_size=None):
        sherpa_model_path, tokens_path = convert_piper_to_sherpa(model_path)
        
        def try_init(provider="cpu"):
            if batch_size is not None:
                max_sentences = max(1, min(32, int(batch_size)))
            elif provider == "cuda":
                user_b = 8
                if hasattr(self, 'batch_gpu_var'):
                    try: user_b = int(self.batch_gpu_var.get())
                    except: user_b = 8
                elif hasattr(self, 'batch_sentences_var'):
                    try: user_b = int(self.batch_sentences_var.get())
                    except: user_b = 8
                max_sentences = max(1, min(32, user_b))
            else:
                user_cpu_b = 2
                if hasattr(self, 'batch_cpu_var'):
                    try: user_cpu_b = int(self.batch_cpu_var.get())
                    except: user_cpu_b = 2
                max_sentences = max(1, min(8, user_cpu_b))
            model_config = sherpa_onnx.OfflineTtsModelConfig(
                vits=sherpa_onnx.OfflineTtsVitsModelConfig(
                    model=sherpa_model_path,
                    tokens=tokens_path,
                    data_dir=os.path.join(DIRS["PIPER_BIN"], "espeak-ng-data")
                ),
                num_threads=int(num_threads),
                debug=False,
                provider=provider
            )
            tts_config = sherpa_onnx.OfflineTtsConfig(
                model=model_config,
                max_num_sentences=max_sentences
            )
            return sherpa_onnx.OfflineTts(tts_config)

        provider = "cuda" if use_gpu else "cpu"
        try:
            return try_init(provider)
        except Exception as e:
            err_str = str(e)
            # Nếu lỗi CUDA → fallback sang CPU thay vì xóa model
            if use_gpu and ("cuda" in err_str.lower() or "provider" in err_str.lower() or "dll" in err_str.lower()):
                debug_log(f"⚠️ GPU CUDA lỗi, tự động chuyển sang CPU: {e}")
                self.signal_log.emit(f"⚠️ GPU CUDA lỗi, tự động chuyển sang CPU", "yellow")
                try:
                    return try_init("cpu")
                except Exception as e2:
                    debug_log(f"Thất bại cả CPU fallback: {e2}")

            # Lỗi model → xóa sherpa model rồi thử lại
            debug_log(f"Lỗi khởi tạo sherpa-onnx, đang xóa model cache: {e}")
            if os.path.exists(sherpa_model_path):
                try: os.remove(sherpa_model_path)
                except: pass
            
            try:
                sherpa_model_path2, tokens_path2 = convert_piper_to_sherpa(model_path)
                return try_init("cpu")
            except Exception as e2:
                debug_log(f"Thất bại hoàn toàn khi nạp model: {e2}")
                return None


    def preview_voice(self):
        text = self.preview_text.text().strip()
        selected_file = self.voice_combobox.currentText()
        if not text or "Trống" in selected_file: return

        text = sanitize_text(text)
        self.btn_preview.setEnabled(False)
        self.btn_preview.setText("⏳...")
        use_gpu = getattr(self, 'use_gpu_var', MockVar(False)).get()
        threading.Thread(target=self._play_audio_thread, args=(text, selected_file, use_gpu), daemon=True).start()

    def _play_audio_thread(self, text, filename, use_gpu=False):
        try:
            speed_val = float(self.speed_var.get())
            model_path = os.path.join(DIRS["PIPER"], filename)

            tts = self.get_tts_engine(model_path, use_gpu, 2)
            if tts is None:
                self.update_log("❌ Lỗi: Không thể tải mô hình TTS sherpa-onnx.", "red")
                return

            audio = tts.generate(text, speed=speed_val)
            if not audio:
                self.update_log("❌ Lỗi: Không tạo được âm thanh.", "red")
                return

            wav_data = np.array(audio.samples)
            sr = audio.sample_rate
            stabilize_on = getattr(self, 'stable_vol_var', MockVar(True)).get()
            pause_cfg_str = getattr(self, 'pause_cfg_var', MockVar("Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)")).get()
            norm_wav = normalize_audio(wav_data, stabilize=stabilize_on, sample_rate=sr, pause_cfg_str=pause_cfg_str, is_para_end=True)
            audio_data_int16 = np.clip(norm_wav * 32767.0, -32768, 32767).astype(np.int16)
            self.stop_preview()
            sd.play(audio_data_int16, samplerate=sr)
            del tts
            gc.collect()
        except Exception as e:
            self.update_log(f"❌ Exception Preview: {e}", "red")
        finally:
            self.signal_preview_btn.emit(True, "🔊 Nghe")

    def stop_preview(self):
        sd.stop()

    def run_benchmark(self):
        selected_file = self.voice_combobox.currentText()
        if "Trống" in selected_file:
            QMessageBox.warning(self, "Cảnh báo", "Hãy chọn giọng trước khi test!")
            return

        from PyQt6.QtWidgets import QInputDialog
        target_chars, ok = QInputDialog.getInt(
            self, 
            "Cấu hình Auto-Tune Benchmark", 
            "Số lượng ký tự trung bình mỗi tệp của bạn?\n(Mặc định: 400.000 ký tự ~ 100.000 từ tiếng Việt)", 
            400000, 1000, 10000000
        )
        if not ok: return

        top = QDialog(self)
        top.setWindowTitle("🎯 Đang Auto-Tune Benchmark Toàn Diện...")
        top.resize(480, 160)
        top.setModal(True)
        top_layout = QVBoxLayout(top)

        lbl = QLabel("Khởi tạo cấu hình Benchmark toàn diện...")
        lbl.setStyleSheet("font-weight: bold; font-size: 10.5pt; color: #89b4fa;")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.bench_lbl = lbl
        top_layout.addWidget(lbl)

        bench_progress = QProgressBar()
        bench_progress.setValue(0)
        self.bench_prog = bench_progress
        top_layout.addWidget(bench_progress)

        lbl_sub = QLabel("Đo kiểm đa chiều: Cắt câu | Batch GPU | Batch CPU (theo Bitrate, Nhịp nghỉ, Tốc độ, Luồng của bạn)")
        lbl_sub.setStyleSheet("font-size: 8.5pt; color: #a6adc8;")
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top_layout.addWidget(lbl_sub)

        self.bench_top = top
        top.show()

        # Thu thập các thiết lập cố định do người dùng đã chọn
        speed_val = float(self.speed_var.get())
        pause_cfg_str = getattr(self, 'pause_cfg_var', MockVar("Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)")).get()
        bitrate_cfg = getattr(self, 'bitrate_var', MockVar("352")).get()
        stabilize_on = getattr(self, 'stable_vol_var', MockVar(True)).get()
        use_gpu = getattr(self, 'use_gpu_var', MockVar(False)).get()

        try: total_threads = int(self.cpu_threads_var.get())
        except: total_threads = 4

        try: gpu_t = int(self.gpu_threads_var.get()) if use_gpu else 0
        except: gpu_t = 1
        if gpu_t > total_threads: gpu_t = total_threads
        cpu_t = total_threads - gpu_t if use_gpu else total_threads
        if cpu_t < 0: cpu_t = 0
        main_threads = min(total_threads, gpu_t) if use_gpu else total_threads

        def _bench_thread():
            import time
            from concurrent.futures import ThreadPoolExecutor

            model_path = os.path.join(DIRS["PIPER"], selected_file)
            
            # Chuỗi văn bản mẫu chuẩn giàu ngữ điệu, thoại, dấu câu, ngắt dòng
            test_text_block = (
                "Diệp Bất Phàm vừa bước ra khỏi đại điện, sắc mặt hắn liền trầm xuống. "
                "Gió lạnh rít từng cơn qua khe núi như tiếng gào thét của dã thú hung tợn. "
                "Hắn siết chặt thanh kiếm trong tay, ánh mắt lộ ra vẻ kiên định phi thường. "
                "— Ngươi dám sao? Hắn lạnh lùng hỏi. "
                "Bỗng nhiên từ trong bóng tối, một bóng đen lao vút ra với tốc độ kinh hoàng. "
                "Kẻ tập kích hụt đòn, lập tức quay người tung ra ba đạo hàn quang sắc lạnh. "
                "Mọi chuyện xảy ra quá nhanh khiến hắn không kịp trở tay, nhưng hắn vẫn quyết chiến đến cùng.\n"
            ) * 5 # ~1700 chars

            def evaluate_config(chunk_s, test_bg, test_bc):
                tts_main = self.get_tts_engine(model_path, use_gpu, main_threads, batch_size=test_bg if use_gpu else test_bc)
                tts_cpu_sub = self.get_tts_engine(model_path, False, max(1, cpu_t), batch_size=test_bc) if (use_gpu and cpu_t > 0) else None
                gpu_sem_local = threading.Semaphore(gpu_t) if (use_gpu and gpu_t > 0) else None
                
                chunks = chunk_text(test_text_block, max_chars=chunk_s)
                total_chars = sum(len(c) for c in chunks)
                sr = getattr(tts_main, 'sample_rate', 22050)
                
                def _worker_gen(c_text):
                    if tts_cpu_sub is not None and gpu_sem_local is not None:
                        if gpu_sem_local.acquire(blocking=False):
                            try: res = tts_main.generate(c_text, speed=speed_val)
                            finally: gpu_sem_local.release()
                        else:
                            res = tts_cpu_sub.generate(c_text, speed=speed_val)
                    else:
                        res = tts_main.generate(c_text, speed=speed_val)
                    if res:
                        wav = np.array(res.samples, dtype=np.float32)
                        wav = normalize_audio(wav, stabilize=stabilize_on, sample_rate=sr, pause_cfg_str=pause_cfg_str, is_para_end=c_text.endswith('\n'))
                        return len(wav)
                    return 0

                start_t = time.perf_counter()
                with ThreadPoolExecutor(max_workers=total_threads) as executor:
                    list(executor.map(_worker_gen, chunks))
                elapsed_t = time.perf_counter() - start_t

                del tts_main
                if tts_cpu_sub: del tts_cpu_sub
                gc.collect()

                speed_val_cps = total_chars / elapsed_t if elapsed_t > 0 else 0
                return speed_val_cps

            best_gpu_batch = 8
            best_cpu_batch = 2
            best_chunk = 800
            best_speed = 0

            # Xây dựng danh sách bài test đa chiều
            if use_gpu:
                gpu_batches = [4, 8, 12, 16]
                cpu_batches = [1, 2, 3] if cpu_t > 0 else [2]
                chunk_sizes = [600, 800, 1000, 1200]
                total_steps = len(gpu_batches) + (len(cpu_batches) if cpu_t > 0 else 0) + len(chunk_sizes)
                current_step = 0

                # Bước 1: Dò Batch GPU tối ưu
                best_bg_spd = 0
                for bg in gpu_batches:
                    current_step += 1
                    self.signal_bench_lbl.emit(f"Đo Batch GPU = {bg}... ({current_step}/{total_steps})")
                    self.signal_bench_prog.emit(int((current_step / total_steps) * 100))
                    spd = evaluate_config(chunk_s=800, test_bg=bg, test_bc=2)
                    if spd > best_bg_spd:
                        best_bg_spd = spd
                        best_gpu_batch = bg

                # Bước 2: Dò Batch CPU tối ưu (nếu có luồng CPU trợ lực)
                if cpu_t > 0:
                    best_bc_spd = 0
                    for bc in cpu_batches:
                        current_step += 1
                        self.signal_bench_lbl.emit(f"Đo Batch CPU trợ lực = {bc}... ({current_step}/{total_steps})")
                        self.signal_bench_prog.emit(int((current_step / total_steps) * 100))
                        spd = evaluate_config(chunk_s=800, test_bg=best_gpu_batch, test_bc=bc)
                        if spd > best_bc_spd:
                            best_bc_spd = spd
                            best_cpu_batch = bc
                else:
                    best_cpu_batch = 2

                # Bước 3: Dò Cắt câu tối ưu với Batch GPU & Batch CPU đã tìm được
                for cs in chunk_sizes:
                    current_step += 1
                    self.signal_bench_lbl.emit(f"Đo Cắt câu = {cs} ký tự... ({current_step}/{total_steps})")
                    self.signal_bench_prog.emit(int((current_step / total_steps) * 100))
                    spd = evaluate_config(chunk_s=cs, test_bg=best_gpu_batch, test_bc=best_cpu_batch)
                    if spd > best_speed:
                        best_speed = spd
                        best_chunk = cs

            else:
                # Chạy thuần CPU
                best_gpu_batch = 8
                cpu_batches = [1, 2, 3, 4]
                chunk_sizes = [600, 800, 1000, 1200]
                total_steps = len(cpu_batches) + len(chunk_sizes)
                current_step = 0

                # Bước 1: Dò Batch CPU
                best_bc_spd = 0
                for bc in cpu_batches:
                    current_step += 1
                    self.signal_bench_lbl.emit(f"Đo Batch CPU = {bc}... ({current_step}/{total_steps})")
                    self.signal_bench_prog.emit(int((current_step / total_steps) * 100))
                    spd = evaluate_config(chunk_s=800, test_bg=8, test_bc=bc)
                    if spd > best_bc_spd:
                        best_bc_spd = spd
                        best_cpu_batch = bc

                # Bước 2: Dò Cắt câu tối ưu
                for cs in chunk_sizes:
                    current_step += 1
                    self.signal_bench_lbl.emit(f"Đo Cắt câu = {cs} ký tự... ({current_step}/{total_steps})")
                    self.signal_bench_prog.emit(int((current_step / total_steps) * 100))
                    spd = evaluate_config(chunk_s=cs, test_bg=8, test_bc=best_cpu_batch)
                    if spd > best_speed:
                        best_speed = spd
                        best_chunk = cs

            result_dict = {
                'best_chunk': best_chunk,
                'best_gpu_batch': best_gpu_batch,
                'best_cpu_batch': best_cpu_batch,
                'best_speed': best_speed,
                'target_chars': target_chars,
                'total_threads': total_threads,
                'gpu_threads': gpu_t,
                'use_gpu': use_gpu,
                'speed': speed_val,
                'pause_cfg': pause_cfg_str,
                'bitrate': bitrate_cfg
            }
            self.signal_bench_done.emit(result_dict)

        threading.Thread(target=_bench_thread, daemon=True).start()

    def _bench_done(self, top, res):
        # Đóng dialog benchmark trước
        try:
            top.accept()
        except Exception:
            pass

        if not isinstance(res, dict): return

        best_chunk = res['best_chunk']
        best_gpu_batch = res['best_gpu_batch']
        best_cpu_batch = res['best_cpu_batch']
        best_speed = res['best_speed']
        target_chars = res['target_chars']
        total_threads = res['total_threads']
        gpu_threads = res['gpu_threads']
        use_gpu = res['use_gpu']
        speed = res['speed']
        pause_cfg = res['pause_cfg']
        bitrate = res['bitrate']

        # 1. Tự động điền các thông số tối ưu vào giao diện
        self.chunk_size_var.set(str(best_chunk))
        self.chunk_size_entry.setText(str(best_chunk))

        if hasattr(self, 'batch_gpu_spin'):
            self.batch_gpu_var.set(str(best_gpu_batch))
            self.batch_sentences_var.set(str(best_gpu_batch))
            self.batch_gpu_spin.setValue(best_gpu_batch)

        if hasattr(self, 'batch_cpu_spin'):
            self.batch_cpu_var.set(str(best_cpu_batch))
            self.batch_cpu_spin.blockSignals(True)
            self.batch_cpu_spin.setValue(best_cpu_batch)
            self.batch_cpu_spin.blockSignals(False)

        QApplication.processEvents()
        self.save_session()

        # 2. Tính toán thời gian cho tập truyện 100k từ (~400.000 ký tự)
        estimated_seconds = target_chars / best_speed if best_speed > 0 else 0
        est_time_str = format_time(estimated_seconds)
        words_est = target_chars // 4

        device_str = f"GPU ({gpu_threads} luồng) + CPU ({total_threads - gpu_threads} luồng)" if use_gpu else f"CPU ({total_threads} luồng)"
        rt_factor = best_speed / 22.25

        log_msg = f"🎯 Auto-Tune Hoàn Tất! Tốc độ: {best_speed:.0f} ký tự/s (⚡{rt_factor:.1f}x) | Cắt câu: {best_chunk} | Batch GPU: {best_gpu_batch} | Batch CPU: {best_cpu_batch}"
        self.update_log(log_msg, "green")

        detail_msg = (
            f"🎉 ĐÃ TÌM THẤY CẤU HÌNH XUẤT AUDIO NHANH NHẤT CHO MÁY BẠN!\n\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"⚡ TỐC ĐỘ THỰC TẾ: {best_speed:.0f} ký tự/giây (Tương đương ⚡{rt_factor:.1f}x Real-time)\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"👉 HỆ THỐNG ĐÃ TỰ ĐỘNG ĐIỀN CÁC THÔNG SỐ TỐI ƯU:\n"
            f"  • Cắt câu tối ưu: {best_chunk} ký tự\n"
            f"  • Batch GPU tối ưu: {best_gpu_batch} câu/mẻ\n"
            f"  • Batch CPU tối ưu: {best_cpu_batch} câu/mẻ\n\n"
            f"📋 CÁC THÔNG SỐ GIỮ NGUYÊN THEO CÀI ĐẶT CỦA BẠN:\n"
            f"  • Thiết bị xử lý: {device_str}\n"
            f"  • Tốc độ đọc: {speed:.2f}x\n"
            f"  • Nhịp nghỉ dấu câu: {pause_cfg}\n"
            f"  • Định dạng Bitrate: {bitrate}\n\n"
            f"⏳ ƯỚC TÍNH THỜI GIAN CHO TẬP TRUYỆN ({target_chars:,} ký tự ~ {words_est:,} từ):\n"
            f"👉 Xuất xong toàn bộ trong: ⏱️ {est_time_str}!\n\n"
            f"Toàn bộ cấu hình đã được tự động áp dụng và lưu vào hệ thống!"
        )
        QMessageBox.information(self, "Auto-Tune Hoàn Tất", detail_msg)



    def show_retry_dialog(self, filename, bad_text):
        top = QDialog(self)
        top.setWindowTitle("⚠️ Cảnh Báo Lỗi Ký Tự Dị Biệt")
        top.resize(600, 400)
        top.setModal(True)
        layout = QVBoxLayout(top)

        lbl = QLabel(f"Lỗi Piper tại file: {filename}")
        lbl.setStyleSheet("color: red; font-weight: bold; font-size: 11pt;")
        layout.addWidget(lbl)
        layout.addWidget(QLabel("Vui lòng xóa/sửa các ký tự lạ trong đoạn dưới đây rồi ấn Tiếp tục:"))

        text_box = QTextEdit()
        text_box.setPlainText(bad_text)
        layout.addWidget(text_box, stretch=1)

        def on_continue():
            self.corrected_chunk = text_box.toPlainText().strip()
            self.user_choice = "retry"
            top.accept()
            self.pause_event.set()

        def on_cancel():
            self.user_choice = "cancel"
            top.reject()
            self.pause_event.set()

        btn_frame = QHBoxLayout()
        btn_cont = QPushButton("✅ SỬA XONG & TIẾP TỤC")
        btn_cont.setObjectName("accent")
        btn_cont.clicked.connect(on_continue)
        btn_cancel = QPushButton("🛑 HỦY BỎ TIẾN TRÌNH")
        btn_cancel.clicked.connect(on_cancel)
        btn_frame.addWidget(btn_cont)
        btn_frame.addWidget(btn_cancel)
        layout.addLayout(btn_frame)

        top.rejected.connect(on_cancel)
        top.exec()

    # ==========================================
    # CỐT LÕI XỬ LÝ (TÍCH HỢP PAUSE & AUTO-SAVE)
    # ==========================================
    def toggle_pause(self):
        if not self.is_running: return
        self.is_paused = not self.is_paused

        if self.is_paused:
            self.btn_pause.setText("▶ TIẾP TỤC")
            self.btn_pause.setObjectName("accent")
            self.btn_pause.style().unpolish(self.btn_pause)
            self.btn_pause.style().polish(self.btn_pause)
            self.update_log("⏸ ĐÃ TẠM DỪNG. Bạn có thể tắt app lúc này, tiến trình sẽ được lưu lại.", "orange")
            self.save_session()
        else:
            self.btn_pause.setText("⏸ TẠM DỪNG")
            self.btn_pause.setObjectName("")
            self.btn_pause.style().unpolish(self.btn_pause)
            self.btn_pause.style().polish(self.btn_pause)
            self.update_log("▶ Tiếp tục chạy quá trình xuất Audio...", "blue")

    def cancel_processing(self):
        if self.is_running:
            self.is_cancelled = True
            self.is_paused = False
            if hasattr(self, 'current_piper_process') and self.current_piper_process:
                try: self.current_piper_process.terminate()
                except: pass
            self.update_log("🛑 Đã nhận lệnh Hủy. Đang chờ tiến trình hiện tại dừng lại...", "red")
            self.btn_cancel.setEnabled(False)
            self.btn_cancel.setText("⏳ ĐANG HỦY...")
            self.btn_pause.setEnabled(False)

    def start_processing(self):
        if not self.queue_items: return QMessageBox.warning(self, "Cảnh báo", "Hàng đợi trống!")
        if not os.path.exists(PIPER_EXE): return QMessageBox.critical(self, "Lỗi", "Không tìm thấy piper.exe")
        selected_file = self.voice_combobox.currentText()
        if "Trống" in selected_file: return

        out_dir_base = self.out_dir_var.get()
        existing_count = 0
        for item in self.queue_items:
            target_out_dir = os.path.join(out_dir_base, os.path.dirname(item["rel"]))
            base_name = os.path.splitext(os.path.basename(item['full']))[0]
            out_wav = os.path.join(target_out_dir, f"{base_name}.wav")
            out_mp3 = os.path.join(target_out_dir, f"{base_name}.mp3")
            if os.path.exists(out_wav) or os.path.exists(out_mp3):
                existing_count += 1

        skip_existing = False
        if existing_count > 0:
            msg = f"Phát hiện {existing_count} file Audio đã tồn tại trong thư mục xuất.\nBạn có muốn BỎ QUA những file này để tiết kiệm thời gian (Khuyên dùng) không?\n\n- Yes: Bỏ qua và chạy tiếp các file chưa có.\n- No: Ghi đè xuất lại từ đầu."
            ans = askyesnocancel(self, "Phát Hiện File Cũ", msg)
            if ans is None:
                return
            elif ans is True:
                skip_existing = True

        self.is_running = True
        self.is_cancelled = False
        self.is_paused = False
        
        self.signal_live_task.emit("clear", "", "", "")

        self.btn_run.setEnabled(False)
        self.btn_run.setText("⏳ ĐANG XUẤT AUDIO...")
        self.btn_pause.setEnabled(True)
        self.btn_pause.setText("⏸ TẠM DỪNG")
        self.btn_cancel.setEnabled(True)
        self.btn_cancel.setText("🛑 HỦY & DỪNG")

        self.eta_label.setText("⏳ Đang tính toán...")
        self.set_progress(0)
        self.save_session()

        threading.Thread(target=self.process_pipeline, args=(selected_file, skip_existing), daemon=True).start()

    def process_pipeline(self, filename, skip_existing=False):
        import concurrent.futures
        import traceback
        import queue
        out_dir_base = self.out_dir_var.get()
        model_path = os.path.join(DIRS["PIPER"], filename)
        scale = self.get_piper_length_scale()
        
        try:
            user_threads = int(getattr(self, 'cpu_threads_var', MockVar("4")).get())
            user_chunk_size = int(getattr(self, 'chunk_size_var', MockVar("800")).get())
            process_mode = getattr(self, 'process_mode_var', MockVar("1. Băng Chuyền Tốc Độ Cao")).get()
            auto_clean_limit = int(getattr(self, 'auto_clean_var', MockVar("50")).get())
            auto_clean_files_limit = int(getattr(self, 'auto_clean_files_var', MockVar("1")).get())
        except:
            user_threads = 4
            user_chunk_size = 800
            process_mode = "1. Băng Chuyền Tốc Độ Cao"
            auto_clean_limit = 50
            auto_clean_files_limit = 1

        os.environ["OMP_NUM_THREADS"] = str(user_threads)
        os.environ["ONNXRUNTIME_INTEROP_NUM_THREADS"] = "1"

        start_time_proc = time.time()
        total_processed_chars = 0

        try:
            final_folder_to_open = out_dir_base
            queue_snapshot = list(self.queue_items)

            use_gpu = getattr(self, 'use_gpu_var', MockVar(False)).get()
            speed_val = float(self.speed_var.get())

            try:
                gpu_threads_limit = int(getattr(self, 'gpu_threads_var', MockVar("2")).get())
            except:
                gpu_threads_limit = 2

            main_threads = min(user_threads, gpu_threads_limit) if use_gpu else user_threads
            gpu_sem = threading.Semaphore(gpu_threads_limit)

            try:
                max_ram_limit = float(getattr(self, 'max_ram_var', MockVar("28")).get())
            except:
                max_ram_limit = 28.0

            total_files = 0
            total_chars_in_queue = 0
            
            valid_items = []
            stabilize_on = getattr(self, 'stable_vol_var', MockVar(True)).get()
            pause_cfg_str = getattr(self, 'pause_cfg_var', MockVar("Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)")).get()

            for item in queue_snapshot:
                target_out_dir = os.path.join(out_dir_base, os.path.dirname(item["rel"]))
                base_name = os.path.splitext(os.path.basename(item['full']))[0]
                out_file = os.path.join(target_out_dir, f"{base_name}.wav")
                out_mp3 = os.path.join(target_out_dir, f"{base_name}.mp3")
                
                if skip_existing and (os.path.exists(out_file) or os.path.exists(out_mp3)):
                    self.update_log(f"⏭️ Bỏ qua (Đã tồn tại): {item['rel']}", "purple")
                    target_full = os.path.normpath(item.get("full", ""))
                    self.queue_items = [q for q in self.queue_items if os.path.normpath(q.get("full", "")) != target_full]
                    self.signal_queue_update.emit()
                    continue
                    
                try:
                    with open(item["full"], 'r', encoding='utf-8') as f:
                        txt = sanitize_text(f.read())
                        total_chars_in_queue += len(txt)
                        valid_items.append({'item': item, 'out_file': out_file, 'target_out_dir': target_out_dir})
                except: pass

            if not valid_items:
                if not self.is_cancelled:
                    self.finish_processing(final_folder_to_open)
                return

            # Chuẩn thực tế Piper tiếng Việt: 22.25 ký tự = 1 giây audio ở tốc độ 1.0x
            base_speed = 22.25
            total_estimated_audio_seconds = total_chars_in_queue / base_speed / speed_val if total_chars_in_queue > 0 else 0
            total_generated_audio_seconds = 0.0
            overall_completed_chunks = 0
            
            if "2." in process_mode:
                # ==========================================
                # CHẾ ĐỘ 2: TUẦN TỰ (AN TOÀN TUYỆT ĐỐI)
                # ==========================================
                tts = None
                tts_cpu_hybrid = None
                
                def init_tts_if_needed():
                    nonlocal tts, tts_cpu_hybrid
                    if tts is not None:
                        return tts, tts_cpu_hybrid
                        
                    tts = self.get_tts_engine(model_path, use_gpu, main_threads)
                    if tts is None:
                        return None, None
                        
                    if use_gpu and user_threads > gpu_threads_limit:
                        cpu_workers = user_threads - gpu_threads_limit
                        # Số luồng nội bộ mỗi lệnh ONNX giữ tối ưu (1-2) để tránh nghẽn khi chạy song song cpu_workers luồng
                        onnx_intra_threads = max(1, (os.cpu_count() or 8) // max(1, cpu_workers))
                        tts_cpu_hybrid = self.get_tts_engine(model_path, False, min(2, onnx_intra_threads))
                        self.update_log(f"🚀 Kích hoạt HYBRID: {gpu_threads_limit} luồng GPU + {cpu_workers} luồng CPU trợ lực (Tổng {user_threads} luồng - chống tràn VRAM)!", "blue")
                    else:
                        self.update_log(f"⚡ Đang xuất {'GPU' if use_gpu else 'CPU'} ({user_threads} luồng)", "blue")
                        
                    return tts, tts_cpu_hybrid

                def cleanup_tts():
                    nonlocal tts, tts_cpu_hybrid
                    try: del tts
                    except: pass
                    try: del tts_cpu_hybrid
                    except: pass
                    tts = None
                    tts_cpu_hybrid = None
                    purge_process_memory()

                # Tính tổng chunk để chạy progress chính xác mà không tốn RAM
                total_chunks_actual = 0
                for v_item in valid_items:
                    try:
                        with open(v_item['item']["full"], 'r', encoding='utf-8') as _scan_f:
                            _scan_t = sanitize_text(_scan_f.read())
                        total_chunks_actual += len(chunk_text(_scan_t, max_chars=user_chunk_size))
                        del _scan_t
                    except: pass

                for v_item in valid_items:
                    if self.is_cancelled: break
                    
                    # Cuốn chiếu: Khởi tạo hoặc tái tạo sạch sẽ lõi TTS cho file này
                    tts, tts_cpu_hybrid = init_tts_if_needed()
                    if tts is None:
                        self.update_log("❌ Lỗi: Không thể tải mô hình TTS", "red")
                        self.reset_ui_state()
                        return
                    
                    item = v_item['item']
                    out_file = v_item['out_file']
                    target_out_dir = v_item['target_out_dir']
                    
                    # Cuốn Chiếu: Chỉ đọc nội dung và cắt chunk đúng file hiện tại (không lưu trước lên RAM)
                    try:
                        with open(item["full"], 'r', encoding='utf-8') as f:
                            text = sanitize_text(f.read())
                        chunks = chunk_text(text, max_chars=user_chunk_size)
                    except Exception as e:
                        self.update_log(f"❌ Không thể đọc file {item['rel']}: {e}", "red")
                        continue

                    os.makedirs(target_out_dir, exist_ok=True)
                    os.makedirs(os.path.join(target_out_dir, "Videonen"), exist_ok=True)
                    os.makedirs(os.path.join(target_out_dir, "dulieuedit"), exist_ok=True)
                    if total_files == 0: final_folder_to_open = target_out_dir
                    total_files += 1

                    self.update_log(f"🎙️ Đang xuất: {item['rel']}", "blue")

                    file_audio_buffers = [None] * len(chunks)
                    sample_rate = getattr(tts, 'sample_rate', 22050)

                    def hybrid_generate_with_retry(task_info):
                        chunk_index, chunk_text_val = task_info
                        tid_sys = threading.get_ident()
                        with getattr(self, '_t_lock', threading.Lock()):
                            if not hasattr(self, '_t_map'): self._t_map = {}; self._t_c = 0
                            if tid_sys not in self._t_map:
                                self._t_c += 1
                                self._t_map[tid_sys] = self._t_c
                        tid = self._t_map[tid_sys]
                        rel_name = compact_rel_path(item['rel'])
                        total_c = len(chunks)
                        
                        used_device_lbl = "(GPU)" if self.use_gpu_var.get() else "(CPU)"

                        for attempt in range(3):
                            if self.is_cancelled: return None
                            while self.is_paused and not self.is_cancelled: time.sleep(0.5)
                            if self.is_cancelled: return None
                            
                            try:
                                if tts_cpu_hybrid is not None:
                                    if gpu_sem.acquire(blocking=False):
                                        try:
                                            used_device_lbl = "(GPU)"
                                            self.signal_live_task.emit("update", f"T{tid}", f"Luồng {tid} (GPU) đang xuất: {rel_name} {chunk_index+1}/{total_c}", "blue")
                                            audio_res = tts.generate(chunk_text_val.strip(), speed=speed_val)
                                        finally:
                                            gpu_sem.release()
                                    else:
                                        used_device_lbl = "(CPU)"
                                        self.signal_live_task.emit("update", f"T{tid}", f"Luồng {tid} (CPU) đang xuất: {rel_name} {chunk_index+1}/{total_c}", "blue")
                                        audio_res = tts_cpu_hybrid.generate(chunk_text_val.strip(), speed=speed_val)
                                else:
                                    used_device_lbl = "(GPU)" if self.use_gpu_var.get() else "(CPU)"
                                    self.signal_live_task.emit("update", f"T{tid}", f"Luồng {tid} {used_device_lbl} đang xuất: {rel_name} {chunk_index+1}/{total_c}", "blue")
                                    audio_res = tts.generate(chunk_text_val.strip(), speed=speed_val)
                                
                                if audio_res:
                                    self.signal_live_task.emit("update", f"T{tid}", f"Luồng {tid} {used_device_lbl} đã xong: {rel_name} {chunk_index+1}/{total_c}", "green")
                                    return chunk_index, audio_res
                            except Exception as e:
                                debug_log(f"Lỗi generate attempt {attempt + 1}: {e}")
                                gc.collect()
                                time.sleep(0.5)
                                
                        return chunk_index, None

                    with concurrent.futures.ThreadPoolExecutor(max_workers=user_threads) as executor:
                        tasks = [(i, c) for i, c in enumerate(chunks)]
                        future_to_task = {}
                        for t in tasks:
                            future = executor.submit(hybrid_generate_with_retry, t)
                            future_to_task[future] = t

                        for future in concurrent.futures.as_completed(future_to_task):
                            if self.is_cancelled: break
                            
                            task = future_to_task.pop(future)
                            chunk_index, chunk_text_val = task
                            
                            res = future.result()
                            if not res: continue
                            idx, audio_res = res
                            
                            if not audio_res:
                                if self.is_cancelled: break
                                self.update_log(f"⚠️ Ký tự dị biệt tại: {item['rel']}. Đang chờ xử lý...", "red")
                                self.pause_event.clear()
                                self.signal_ask_retry.emit(item['rel'], chunk_text_val)
                                self.pause_event.wait()

                                if self.user_choice == "retry":
                                    self.update_log("🔄 Đang kết xuất lại đoạn này...", "blue")
                                    try:
                                        audio_res = tts.generate(getattr(self, 'corrected_chunk', chunk_text_val), speed=speed_val)
                                    except: audio_res = None
                                    if not audio_res:
                                        self.is_cancelled = True
                                        break
                                else:
                                    self.is_cancelled = True
                                    break

                            is_para = chunk_text_val.endswith('\n')
                            wav_data = np.array(audio_res.samples, dtype=np.float32)
                            wav_data = normalize_audio(wav_data, stabilize=stabilize_on, sample_rate=sample_rate, pause_cfg_str=pause_cfg_str, is_para_end=is_para)
                            chunk_len = len(wav_data)
                            chunk_max = float(np.max(np.abs(wav_data))) if chunk_len > 0 else 0.0
                            
                            if psutil is not None:
                                proc_mem = psutil.Process().memory_info().rss / (1024**3)
                                sys_mem = psutil.virtual_memory()
                                sys_pct = sys_mem.percent
                                # Kích hoạt xả đĩa khi process vượt 85% hạn mức hoặc RAM toàn máy > 92%
                                need_disk_cache = (proc_mem >= (max_ram_limit * 0.85)) or (sys_pct >= 92.0)
                                if need_disk_cache:
                                    temp_dir = str(getattr(self, 'temp_dir_var', MockVar(DIRS.get("TEMP", "C:/temp"))).get() or "").strip()
                                    if not temp_dir:
                                        temp_dir = str(DIRS.get("TEMP") or "").strip() or ("C:/audioYT/TempAudio" if os.path.exists("C:/audioYT") else os.path.join(DIRS.get("OUTPUT", "C:/temp"), "TempAudio"))
                                    try:
                                        os.makedirs(temp_dir, exist_ok=True)
                                        chunk_file = os.path.join(temp_dir, f"temp_chunk_seq_{total_files}_{chunk_index}.npy")
                                        np.save(chunk_file, wav_data)
                                        file_audio_buffers[chunk_index] = (chunk_file, chunk_len, chunk_max)
                                        del wav_data
                                    except Exception as disk_err:
                                        debug_log(f"Cảnh báo lưu file tạm SSD thất bại, giữ trong RAM: {disk_err}")
                                        file_audio_buffers[chunk_index] = (wav_data, chunk_len, chunk_max)
                                        del wav_data
                                else:
                                    file_audio_buffers[chunk_index] = (wav_data, chunk_len, chunk_max)
                                    del wav_data
                            else:
                                file_audio_buffers[chunk_index] = (wav_data, chunk_len, chunk_max)
                                del wav_data

                            duration = chunk_len / sample_rate if sample_rate else chunk_len / 22050
                            total_generated_audio_seconds += duration
                            
                            del audio_res
                            overall_completed_chunks += 1
                            
                            current_progress = (overall_completed_chunks / total_chunks_actual) * 100 if total_chunks_actual > 0 else 100
                            self.set_progress(current_progress)

                            done_c = sum(1 for c in file_audio_buffers if c is not None)

                            if current_progress > 0:
                                elapsed = max(0.1, time.time() - start_time_proc)
                                total_est_time = elapsed / (current_progress / 100.0)
                                remaining = max(0, total_est_time - elapsed)
                                rt_factor = total_generated_audio_seconds / elapsed
                                # Tự động hiệu chỉnh tổng thời lượng dự kiến theo tiến độ thực tế để sát 99.9%
                                dynamic_total_audio = (total_generated_audio_seconds / (current_progress / 100.0)) if current_progress >= 5.0 else total_estimated_audio_seconds
                                self.signal_eta.emit(f"⏳ Còn lại: {format_time(remaining)} (⚡{rt_factor:.1f}x) | Đã xuất: {format_time(total_generated_audio_seconds)} / {format_time(dynamic_total_audio)}")

                    if self.is_cancelled:
                        break

                    max_amp = 0.0
                    total_len = 0
                    for buf_item in file_audio_buffers:
                        if buf_item is None: continue
                        total_len += buf_item[1]
                        if buf_item[2] > max_amp: max_amp = buf_item[2]

                    final_audio = np.empty(total_len, dtype=np.int16)

                    if max_amp > 0:
                        scale_val = (32767.0 if max_amp <= 0.98 else (32767.0 * 0.95) / max_amp) if stabilize_on else ((32767.0 * 0.95) / max_amp)
                        offset = 0
                        for buf_item in file_audio_buffers:
                            if buf_item is None: continue
                            c_data_or_path = buf_item[0]
                            chunk_len = buf_item[1]
                            if isinstance(c_data_or_path, str):
                                c_data = np.load(c_data_or_path)
                                final_audio[offset:offset+chunk_len] = (c_data * scale_val).astype(np.int16)
                                del c_data
                                try: os.remove(c_data_or_path)
                                except: pass
                            else:
                                final_audio[offset:offset+chunk_len] = (c_data_or_path * scale_val).astype(np.int16)
                            offset += chunk_len
                    else:
                        final_audio.fill(0)
                        for buf_item in file_audio_buffers:
                            if buf_item and isinstance(buf_item[0], str):
                                try: os.remove(buf_item[0])
                                except: pass

                    bitrate_cfg = getattr(self, 'bitrate_var', MockVar("352")).get()
                    actual_out_file, fmt_info = write_audio_with_bitrate(out_file, sample_rate, final_audio, bitrate_cfg)
                    actual_duration_sec = len(final_audio) / sample_rate
                    del final_audio
                    
                    elapsed_now = max(0.1, time.time() - start_time_proc)
                    rt_done = total_generated_audio_seconds / elapsed_now
                    vol_tag = " | 🎚️Ổn định âm" if stabilize_on else ""
                    self.update_log(f"✅ Xong: {os.path.basename(actual_out_file)} [{fmt_info}{vol_tag}] (Thời lượng: {format_time(actual_duration_sec)} | Tốc độ: ⚡{rt_done:.1f}x)", "green")
                    self.signal_live_task.emit("clear", "", "", "")
                    total_processed_chars += len(text)
                    
                    if not hasattr(self, 'export_history_files'):
                        self.export_history_files = []
                    self.export_history_files.append({
                        "full": item.get('full', ''),
                        "rel": item['rel'],
                        "out_file": actual_out_file,
                        "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "duration": format_time(actual_duration_sec),
                        "speed": f"{rt_done:.1f}x",
                        "chars": len(text)
                    })
                    self.export_history_files = self.export_history_files[-100:]

                    # Cuốn Chiếu: Xóa sạch toàn bộ text, chunks và mảng âm thanh của file vừa xuất khỏi RAM
                    del text
                    del chunks
                    del file_audio_buffers
                    
                    target_full = os.path.normpath(item.get("full", ""))
                    self.queue_items = [q for q in self.queue_items if os.path.normpath(q.get("full", "")) != target_full]
                    self.signal_queue_update.emit()
                        
                    # [Cuốn Chiếu An Toàn]: Kiểm tra chu kỳ xả & nạp lại lõi TTS theo cài đặt người dùng
                    should_reload = (auto_clean_files_limit > 0) and (total_files % auto_clean_files_limit == 0)
                    if should_reload:
                        cleanup_tts()
                        purge_process_memory()
                        self.update_log(f"🧹 [Cuốn Chiếu] Đã xả model và thu hồi sạch sẽ RAM về Windows sau file {total_files} (Chu kỳ cài đặt: {auto_clean_files_limit} file)!", "purple")
                    else:
                        purge_process_memory()

                cleanup_tts()

            else:
                # ==========================================
                # CHẾ ĐỘ 1: HÀNG ĐỢI PHẲNG (SHARED ENGINE + AUTO CLEAN KÉP)
                # ==========================================
                self.update_log("🚀 Bắt đầu chế độ HÀNG ĐỢI PHẲNG (Shared Engine + Auto Clean Kép)...", "blue")
                
                # Cài đặt lại maxsize để chống nghẽn RAM (Vừa đủ để luồng chạy mượt)
                task_queue = queue.Queue(maxsize=user_threads * 5)
                result_queue = queue.Queue()
                ask_retry_lock = threading.Lock()
                global_tts_lock = threading.Lock()
                
                # KHỞI TẠO MÔ HÌNH DÙNG CHUNG BẰNG DICT
                shared_models = {
                    'main': self.get_tts_engine(model_path, use_gpu, main_threads),
                    'cpu': None,
                    'counter': 0,
                    'clean_cooldown': 0  # tránh clean liên hoàn khi RAM cao
                }
                
                if shared_models['main'] is None:
                    self.update_log("❌ Lỗi: Không thể tải mô hình TTS", "red")
                    self.reset_ui_state()
                    return
                sample_rate = getattr(shared_models['main'], 'sample_rate', 22050)
                
                cpu_workers = 0
                if use_gpu and user_threads > gpu_threads_limit:
                    cpu_workers = user_threads - gpu_threads_limit
                    onnx_intra_threads = max(1, (os.cpu_count() or 8) // max(1, cpu_workers))
                    shared_models['cpu'] = self.get_tts_engine(model_path, False, min(2, onnx_intra_threads))
                    self.update_log(f"🚀 Kích hoạt HYBRID: {gpu_threads_limit} luồng GPU + {cpu_workers} luồng CPU trợ lực (Tổng {user_threads} luồng - chống tràn VRAM)!", "purple")
                else:
                    self.update_log(f"⚡ Đang xuất {'GPU' if use_gpu else 'CPU'} ({user_threads} luồng)", "blue")

                # PRE-SCAN & CACHE: Đọc & cắt chunk một lần duy nhất, tái sử dụng cho producer
                precomputed_file_chunks = []
                total_chunks_all = 0
                for file_idx, v_item in enumerate(valid_items):
                    try:
                        with open(v_item['item']['full'], 'r', encoding='utf-8') as _f:
                            _text = sanitize_text(_f.read())
                        _chunks = chunk_text(_text, max_chars=user_chunk_size)
                        total_chunks_all += len(_chunks)
                        precomputed_file_chunks.append({
                            'file_idx': file_idx,
                            'v_item': v_item,
                            'text_len': len(_text),
                            'chunks': _chunks
                        })
                        del _text
                    except Exception as _e:
                        debug_log(f"Lỗi pre-scan: {_e}")

                shared_state = {
                    'total_chunks_all': total_chunks_all,
                    'total_chunks_completed': 0,
                    'total_files_discovered': 0,
                    'printed_files': set()
                }

                def producer_worker():
                    for item_data in precomputed_file_chunks:
                        if self.is_cancelled: break
                        
                        file_idx = item_data['file_idx']
                        v_item = item_data['v_item']
                        item = v_item['item']
                        out_file = v_item['out_file']
                        target_out_dir = v_item['target_out_dir']
                        chunks = item_data['chunks']
                        text_len = item_data['text_len']
                        
                        os.makedirs(target_out_dir, exist_ok=True)
                        os.makedirs(os.path.join(target_out_dir, "Videonen"), exist_ok=True)
                        os.makedirs(os.path.join(target_out_dir, "dulieuedit"), exist_ok=True)
                        
                        if file_idx == 0:
                            nonlocal final_folder_to_open
                            final_folder_to_open = target_out_dir
                            
                        file_info = {
                            'file_idx': file_idx,
                            'item': item,
                            'out_file': out_file,
                            'text_len': text_len,
                            'total_chunks': len(chunks)
                        }
                        
                        shared_state['total_files_discovered'] += 1

                        for chunk_idx, chunk_text_val in enumerate(chunks):
                            if self.is_cancelled: break
                            while not self.is_cancelled:
                                try:
                                    task_queue.put((file_info, chunk_idx, chunk_text_val), timeout=1.0)
                                    break
                                except queue.Full:
                                    pass
                            
                        del chunks
                            
                    for _ in range(user_threads):
                        while not self.is_cancelled:
                            try:
                                task_queue.put(None, timeout=1.0)
                                break
                            except queue.Full:
                                pass
                
                def consumer_worker(thread_id):
                    self.signal_live_task.emit("update", f"T{thread_id}", f"Luồng {thread_id} đang chờ việc...", "black")
                    while not self.is_cancelled:
                        try:
                            task = task_queue.get(timeout=1.0)
                        except queue.Empty:
                            continue
                        if task is None:
                            task_queue.task_done()
                            break
                        
                        file_info, chunk_idx, chunk_text_val = task
                        
                        # CHỈ IN LOG "ĐANG XUẤT" KHI THỰC SỰ BẮT ĐẦU CHẠY FILE NÀY
                        if chunk_idx == 0:
                            with global_tts_lock:
                                if file_info['file_idx'] not in shared_state['printed_files']:
                                    shared_state['printed_files'].add(file_info['file_idx'])
                                    self.update_log(f"🎙️ Đang xuất: {file_info['item']['rel']}", "blue")

                        current_text = chunk_text_val
                        rel_name = compact_rel_path(file_info['item']['rel'])
                        total_c = file_info['total_chunks']
                        
                        audio_res = None
                        used_device_lbl = "(GPU)" if self.use_gpu_var.get() else "(CPU)"
                        
                        for attempt in range(3):
                            if self.is_cancelled: break
                            while self.is_paused and not self.is_cancelled: time.sleep(0.5)
                            if self.is_cancelled: break
                            
                            try:
                                current_main = shared_models.get('main')
                                
                                while current_main is None and not self.is_cancelled:
                                    time.sleep(0.2)
                                    current_main = shared_models.get('main')
                                
                                current_cpu = shared_models.get('cpu')

                                if self.is_cancelled: break

                                if current_cpu is not None:
                                    if gpu_sem.acquire(blocking=False):
                                        try:
                                            used_device_lbl = "(GPU)"
                                            self.signal_live_task.emit("update", f"T{thread_id}", f"Luồng {thread_id} (GPU) đang xuất: {rel_name} {chunk_idx+1}/{total_c}", "blue")
                                            audio_res = current_main.generate(current_text.strip(), speed=speed_val)
                                        finally:
                                            gpu_sem.release()
                                    else:
                                        used_device_lbl = "(CPU)"
                                        self.signal_live_task.emit("update", f"T{thread_id}", f"Luồng {thread_id} (CPU) đang xuất: {rel_name} {chunk_idx+1}/{total_c}", "blue")
                                        audio_res = current_cpu.generate(current_text.strip(), speed=speed_val)
                                else:
                                    used_device_lbl = "(GPU)" if self.use_gpu_var.get() else "(CPU)"
                                    self.signal_live_task.emit("update", f"T{thread_id}", f"Luồng {thread_id} {used_device_lbl} đang xuất: {rel_name} {chunk_idx+1}/{total_c}", "blue")
                                    audio_res = current_main.generate(current_text.strip(), speed=speed_val)
                                
                                if audio_res:
                                    with global_tts_lock:
                                        shared_models['counter'] += 1
                                        # Xả RAM/VRAM:
                                        # - Nếu auto_clean_limit > 0: Dọn rác theo đúng chu kỳ chunk người dùng cài đặt.
                                        # - Nếu auto_clean_limit <= 0: TẮT HOÀN TOÀN dọn rác theo chu kỳ chunk (tránh Stop-The-World, RAM vẫn được bảo vệ tự động).
                                        if auto_clean_limit > 0 and (shared_models['counter'] % auto_clean_limit == 0):
                                            purge_process_memory()
                                    break
                            except Exception as e:
                                debug_log(f"Lỗi generate attempt {attempt + 1}: {e}")
                                time.sleep(0.5)
                        
                        if not audio_res and not self.is_cancelled:
                            with ask_retry_lock:
                                item_rel = file_info['item']['rel']
                                self.update_log(f"⚠️ Ký tự dị biệt tại đoạn {chunk_idx} của: {item_rel}. Đang chờ xử lý...", "red")
                                self.pause_event.clear()
                                self.signal_ask_retry.emit(item_rel, current_text)
                                self.pause_event.wait()
                                
                                if getattr(self, 'user_choice', '') == "retry":
                                    self.update_log("🔄 Đang kết xuất lại đoạn sửa...", "blue")
                                    try:
                                        corrected = getattr(self, 'corrected_chunk', current_text)
                                        latest_engine = shared_models.get('main')
                                        if latest_engine is not None:
                                            audio_res = latest_engine.generate(corrected, speed=speed_val)
                                    except: pass
                                else:
                                    self.is_cancelled = True
                        
                        if not audio_res:
                            wav_data = np.zeros(100, dtype=np.float32)
                        else:
                            is_para = current_text.endswith('\n')
                            wav_data = np.array(audio_res.samples, dtype=np.float32)
                            wav_data = normalize_audio(wav_data, stabilize=stabilize_on, sample_rate=sample_rate, pause_cfg_str=pause_cfg_str, is_para_end=is_para)
                            del audio_res
                            
                        result_queue.put((file_info, chunk_idx, wav_data))
                        
                        del current_text
                        del task
                        
                        self.signal_live_task.emit("update", f"T{thread_id}", f"Luồng {thread_id} {used_device_lbl} đã xong: {rel_name} {chunk_idx+1}/{total_c}", "green")
                        
                        task_queue.task_done()
                    self.signal_live_task.emit("remove", f"T{thread_id}", "", "")

                prod_thread = threading.Thread(target=producer_worker, daemon=True)
                prod_thread.start()
                
                consumer_threads = []
                for i in range(user_threads):
                    t = threading.Thread(target=consumer_worker, args=(i+1,), daemon=True)
                    t.start()
                    consumer_threads.append(t)
                    
                def wait_and_poison():
                    for t in consumer_threads: t.join()
                    result_queue.put(None)
                
                threading.Thread(target=wait_and_poison, daemon=True).start()
                
                active_files = {}
                
                while True:
                    try:
                        res = result_queue.get(timeout=1.0)
                    except queue.Empty:
                        continue
                    if res is None:
                        break
                    
                    if self.is_cancelled:
                        continue
                        
                    file_info, chunk_idx, wav_data = res
                    del res
                    file_idx = file_info['file_idx']
                    
                    if file_idx not in active_files:
                        active_files[file_idx] = {
                            'info': file_info,
                            'buffers': [None] * file_info['total_chunks']
                        }
                    
                    chunk_len = len(wav_data)
                    chunk_max = float(np.max(np.abs(wav_data))) if chunk_len > 0 else 0.0
                        
                    if psutil is not None:
                        mem_info = psutil.Process().memory_info()
                        ram_used_gb = mem_info.rss / (1024**3)
                        
                        if ram_used_gb >= (max_ram_limit * 0.9):
                            temp_dir = str(getattr(self, 'temp_dir_var', MockVar(DIRS.get("TEMP", "C:/temp"))).get() or "").strip()
                            if not temp_dir:
                                temp_dir = str(DIRS.get("TEMP") or "").strip() or ("C:/audioYT/TempAudio" if os.path.exists("C:/audioYT") else os.path.join(DIRS.get("OUTPUT", "C:/temp"), "TempAudio"))
                            try:
                                os.makedirs(temp_dir, exist_ok=True)
                                chunk_file = os.path.join(temp_dir, f"temp_chunk_flat_{file_idx}_{chunk_idx}.npy")
                                np.save(chunk_file, wav_data)
                                active_files[file_idx]['buffers'][chunk_idx] = (chunk_file, chunk_len, chunk_max)
                                del wav_data
                            except Exception as disk_err:
                                debug_log(f"Cảnh báo lưu file tạm SSD thất bại, giữ trong RAM: {disk_err}")
                                active_files[file_idx]['buffers'][chunk_idx] = (wav_data, chunk_len, chunk_max)
                                del wav_data
                        else:
                            active_files[file_idx]['buffers'][chunk_idx] = (wav_data, chunk_len, chunk_max)
                            del wav_data
                    else:
                        active_files[file_idx]['buffers'][chunk_idx] = (wav_data, chunk_len, chunk_max)
                        del wav_data
                        
                    duration = chunk_len / sample_rate if sample_rate else chunk_len / 22050
                    total_generated_audio_seconds += duration
                    
                    shared_state['total_chunks_completed'] += 1
                    comp = shared_state['total_chunks_completed']
                    total_all = shared_state['total_chunks_all']
                    
                    current_progress = (comp / total_all) * 100 if total_all > 0 else 100
                    self.set_progress(current_progress)
                    
                    info_rel = active_files[file_idx]['info']['item']['rel']
                    total_c = active_files[file_idx]['info']['total_chunks']
                    done_c = sum(1 for c in active_files[file_idx]['buffers'] if c is not None)

                    if current_progress > 0:
                        elapsed = max(0.1, time.time() - start_time_proc)
                        total_est_time = elapsed / (current_progress / 100.0)
                        remaining = max(0, total_est_time - elapsed)
                        rt_factor = total_generated_audio_seconds / elapsed
                        dynamic_total_audio = (total_generated_audio_seconds / (current_progress / 100.0)) if current_progress >= 5.0 else total_estimated_audio_seconds
                        self.signal_eta.emit(f"⏳ Còn lại: {format_time(remaining)} (⚡{rt_factor:.1f}x) | Đã xuất: {format_time(total_generated_audio_seconds)} / {format_time(dynamic_total_audio)}")
                        
                    # LẮP RÁP KHI HOÀN THÀNH FILE
                    if all(c is not None for c in active_files[file_idx]['buffers']):
                        info = active_files[file_idx]['info']
                        out_file = info['out_file']
                        file_buffers = active_files[file_idx]['buffers']
                        
                        max_amp = 0.0
                        total_len = 0
                        for buf_item in file_buffers:
                            c_len = buf_item[1]
                            c_max = buf_item[2]
                            total_len += c_len
                            if c_max > max_amp: max_amp = c_max

                        final_audio = np.empty(total_len, dtype=np.int16)

                        if max_amp > 0:
                            scale_val = (32767.0 if max_amp <= 0.98 else (32767.0 * 0.95) / max_amp) if stabilize_on else ((32767.0 * 0.95) / max_amp)
                            offset = 0
                            for buf_item in file_buffers:
                                c_data_or_path = buf_item[0]
                                chunk_len = buf_item[1]
                                if isinstance(c_data_or_path, str):
                                    c_data = np.load(c_data_or_path)
                                    final_audio[offset:offset+chunk_len] = (c_data * scale_val).astype(np.int16)
                                    del c_data
                                    try: os.remove(c_data_or_path)
                                    except: pass
                                else:
                                    final_audio[offset:offset+chunk_len] = (c_data_or_path * scale_val).astype(np.int16)
                                offset += chunk_len
                        else:
                            final_audio.fill(0)
                            for buf_item in file_buffers:
                                if isinstance(buf_item[0], str):
                                    try: os.remove(buf_item[0])
                                    except: pass

                        bitrate_cfg = getattr(self, 'bitrate_var', MockVar("352")).get()
                        actual_out_file, fmt_info = write_audio_with_bitrate(out_file, sample_rate, final_audio, bitrate_cfg)
                        actual_duration_sec = len(final_audio) / sample_rate
                        del final_audio
                        
                        elapsed_now = max(0.1, time.time() - start_time_proc)
                        rt_done = total_generated_audio_seconds / elapsed_now
                        vol_tag = " | 🎚️Ổn định âm" if stabilize_on else ""
                        self.update_log(f"✅ Xong: {os.path.basename(actual_out_file)} [{fmt_info}{vol_tag}] (Thời lượng: {format_time(actual_duration_sec)} | Tốc độ: ⚡{rt_done:.1f}x)", "green")
                        total_processed_chars += info['text_len']
                        
                        del active_files[file_idx]
                        shared_state['printed_files'].discard(file_idx)
                        
                        # Ghi nhận vào lịch sử xuất thành công
                        if not hasattr(self, 'export_history_files'):
                            self.export_history_files = []
                        self.export_history_files.append({
                            "full": info['item'].get('full', ''),
                            "rel": info['item']['rel'],
                            "out_file": actual_out_file,
                            "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "duration": format_time(actual_duration_sec),
                            "speed": f"{rt_done:.1f}x",
                            "chars": info['text_len']
                        })
                        self.export_history_files = self.export_history_files[-100:]

                        target_full = os.path.normpath(info['item'].get("full", ""))
                        self.queue_items = [q for q in self.queue_items if os.path.normpath(q.get("full", "")) != target_full]
                        self.signal_queue_update.emit()
                            
                        purge_process_memory()

                try:
                    old_main = shared_models.get('main')
                    old_cpu = shared_models.get('cpu')
                    shared_models['main'] = None
                    shared_models['cpu'] = None
                    if old_main is not None: del old_main
                    if old_cpu is not None: del old_cpu
                except: pass
                purge_process_memory()

                try:
                    for _ in range(user_threads):
                        task_queue.put_nowait(None)
                except: pass

            if total_processed_chars > 0:
                elapsed_total = max(0.1, time.time() - start_time_proc)
                speed = total_processed_chars / elapsed_total
                if not hasattr(self, 'export_history_speed') or not isinstance(self.export_history_speed, list):
                    self.export_history_speed = []
                self.export_history_speed.append(speed)
                self.export_history_speed = self.export_history_speed[-5:]
                self.signal_queue_update.emit()

            if not self.is_cancelled:
                self.finish_processing(final_folder_to_open)

        except Exception as e:
            debug_log(f"LỖI CHÍNH TRONG TIẾN TRÌNH: {e}")
            traceback.print_exc()
            self.update_log(f"❌ Lỗi: {e}", "red")
        finally:
            self.reset_ui_state()
            self.is_running = False

    def reset_ui_state(self):
        self.is_running = False
        self.is_cancelled = False
        self.is_paused = False

        self.signal_reset_ui.emit()
        self.signal_run_on_main.emit(self.save_session)

    def finish_processing(self, target_folder):
        self.update_log("🎉 TIẾN TRÌNH KẾT THÚC THÀNH CÔNG!", "purple")
        self.reset_ui_state()
        self.signal_finish.emit(target_folder)

if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    window = UltimateWorkflowGUI()
    window.show()
    sys.exit(app.exec())
