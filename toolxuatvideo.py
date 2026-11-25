# -*- coding: utf-8 -*-
"""
Cỗ Máy Render Video GPU Hàng Loạt - AudioYT Studio
Hệ thống kết xuất video đa luồng tăng tốc phần cứng GPU (NVENC / QuickSync / CPU), tự động ghép nền, sóng nhạc và phụ đề.
Tác giả / Bản quyền: Lâm Chủ Bảo Toàn (lamchubaotoan@gmail.com)
"""

import sys
import os
import glob
import subprocess
import time
import datetime
import psutil
import multiprocessing
import json
import shutil
import queue
import concurrent.futures
import threading
from threading import Lock, Condition
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QFileDialog, QRadioButton,
    QMessageBox, QTextEdit, QSpinBox, QDoubleSpinBox, QSlider, QProgressBar, QGroupBox, QCheckBox, QComboBox, QDialog, QSplitter,
    QStackedWidget, QFormLayout, QListWidget, QCompleter, QFrame, QToolTip
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QUrl, QPoint
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtMultimediaWidgets import QVideoWidget

try:
    import quick_input_helper
    quick_input_helper.enable_quick_input_buttons()
except Exception:
    pass

import re

_RE_DIGITS = re.compile(r'(\d+)')
_RE_PART_SUFFIX = re.compile(r'[-_]p(?:art)?(\d+)(?:\.[a-zA-Z0-9]+)?$', re.IGNORECASE)
_RE_CHAP_RANGE = re.compile(r'ch(?:ương|ap)?(\d+)(?:-ch(?:ương|ap)?(\d+))?', re.IGNORECASE)
_RE_COMPLETED = re.compile(r'(?:^|[\\/_\-\s(\[|–—])(?:hoàn\s*thành|hoan\s*thanh|hoanthanh)(?:[\\/_\-\s)\]|–—]|$)', re.IGNORECASE)


def is_story_completed(*names):
    """
    Kiểm tra xem truyện có được đánh dấu 'Hoàn Thành' / 'Hoan Thanh' hay không.
    Kiểm tra trên một hoặc nhiều chuỗi (tên truyện, tên thư mục, prefix, v.v.).
    Hỗ trợ kiểm tra cả đường dẫn đầy đủ và basename thư mục trên Windows/Linux.
    """
    for name in names:
        if not name:
            continue
        s = str(name).strip()
        if _RE_COMPLETED.search(s):
            return True
        base = os.path.basename(s.rstrip('/\\'))
        if base and _RE_COMPLETED.search(base):
            return True
    return False


def export_blueprint_bridge_json(calculated_parts, story_folder="", story_title="", start_part=1):
    """
    Xuất Kế Hoạch Ảo sang file JSON cầu nối (Bridge) để tool edit video đọc và cắt video gameplay.
    """
    payload = {
        "story_folder": story_folder,
        "story_title": story_title or (os.path.basename(story_folder) if story_folder else "Truyen"),
        "total_parts": len(calculated_parts),
        "start_part": start_part,
        "timestamp": time.time(),
        "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "parts": []
    }
    for p in calculated_parts:
        payload["parts"].append({
            "part_num": p.get("part_num", 1),
            "duration_seconds": round(float(p.get("duration", p.get("time", 0.0))), 2),
            "duration_formatted": p.get("duration_formatted", p.get("dur_str", p.get("time_str", ""))),
            "file_count": p.get("file_count", len(p.get("files", []))),
            "f_start": p.get("f_start", ""),
            "f_end": p.get("f_end", ""),
            "bg_name": p.get("bg_name", ""),
            "files": p.get("files", [])
        })

    # 1. Ghi vào caidataudio/bridge_blueprint_to_edit.json
    cfg_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "caidataudio")
    os.makedirs(cfg_dir, exist_ok=True)
    bridge_file = os.path.join(cfg_dir, "bridge_blueprint_to_edit.json")
    tmp_bridge = bridge_file + ".tmp"
    with open(tmp_bridge, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    os.replace(tmp_bridge, bridge_file)

    # 2. Ghi bản sao cục bộ vào dulieuedit
    if story_folder and os.path.exists(story_folder):
        edit_dir = os.path.join(story_folder, "dulieuedit")
        os.makedirs(edit_dir, exist_ok=True)
        local_bridge = os.path.join(edit_dir, "kehoach_phan_bridge.json")
        try:
            with open(local_bridge, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    return bridge_file
    return False


def format_output_filename(*args, **kwargs):
    """
    Tạo tên file xuất video an toàn cho Windows và tối ưu hóa hiển thị SEO YouTube.
    Hỗ trợ mẫu: [Thể Loại] [Phần X] - Tên Truyện.mp4
    Hỗ trợ tự động đặt [Phần Cuối] nếu truyện có dấu hiệu Hoàn Thành.
    """
    out_dir = args[0] if len(args) > 0 else kwargs.get('out_dir', '')
    prefix = args[1] if len(args) > 1 else kwargs.get('prefix', kwargs.get('name_prefix', kwargs.get('story_name', 'AudioBook')))
    part_num = args[2] if len(args) > 2 else kwargs.get('part_num', 1)
    ext = args[3] if len(args) > 3 else kwargs.get('ext', kwargs.get('fmt', 'mp4'))
    if isinstance(ext, str):
        ext = ext.lower().lstrip('.')
    else:
        ext = 'mp4'
    part_label = kwargs.get('part_label', 'Phần')
    bracket_style = kwargs.get('bracket_style', 'none')
    separator = kwargs.get('separator', ' - ')
    genre = kwargs.get('genre', '')
    include_genre = kwargs.get('include_genre', False)
    is_last_part = kwargs.get('is_last_part', False)
    is_completed = kwargs.get('is_completed', None)

    # 1. Làm sạch tiền tố và hậu tố trạng thái (Hoàn Thành, Tạm Ngưng, Đang Ra...)
    clean_prefix = str(prefix)
    clean_prefix = re.sub(r'^\s*(?:hoàn\s*thành|hoanthanh|tạm\s*ngưng|tam\s*ngung|đang\s*ra|dang\s*ra)\s*[-_–—:]\s*', '', clean_prefix, flags=re.IGNORECASE)
    clean_prefix = re.sub(r'\s*[-_–—:]\s*(?:hoàn\s*thành|hoanthanh|tạm\s*ngưng|tam\s*ngung|đang\s*ra|dang\s*ra)\s*$', '', clean_prefix, flags=re.IGNORECASE)
    clean_prefix = re.sub(r'\(.*?\)', '', clean_prefix)
    clean_prefix = re.sub(r'\[.*?\]', '', clean_prefix)
    clean_prefix = re.sub(r'\s+', ' ', clean_prefix).strip(' -_–—')
    if not clean_prefix:
        clean_prefix = "AudioBook"

    # 2. Xác định xem có phải là Phần Cuối hay không
    if not is_last_part:
        last_num = kwargs.get('last_story_part_num') or kwargs.get('total_story_parts') or kwargs.get('total_parts')
        if last_num is not None:
            try:
                is_last_part = (int(part_num) == int(last_num))
            except Exception:
                pass

    if is_completed is None:
        is_completed = is_story_completed(
            prefix,
            kwargs.get('source_dir', ''),
            kwargs.get('folder_name', ''),
            kwargs.get('raw_name_input', '')
        )

    part_num_str = str(part_num).strip().lower()
    is_part_final = (part_num_str in ('cuối', 'cuoi', 'final', 'end')) or (bool(is_last_part) and bool(is_completed))

    label_str = part_label.strip() if part_label else ""
    if is_part_final:
        part_core = f"{label_str} Cuối" if label_str else "Cuối"
    else:
        part_core = f"{label_str} {part_num}" if label_str else str(part_num)

    brackets = {
        "square": ("[", "]"),
        "round": ("(", ")"),
        "curly": ("{", "}"),
        "japanese": ("【", "】"),
        "none": ("", "")
    }
    b_left, b_right = brackets.get(bracket_style, ("", ""))
    part_token = f"{b_left}{part_core}{b_right}".strip()

    components = []
    if include_genre and genre and genre.strip():
        components.append(f"[{genre.strip()}]")
    components.append(part_token)
    prefix_block = " ".join(components)

    full_name = f"{prefix_block}{separator}{clean_prefix}.{ext}"

    # An toàn cho Windows filesystem: chuyển ký tự cấm | và : sang ký tự toàn chiều
    safe_name = full_name.replace('|', '｜').replace(':', '：')
    safe_name = re.sub(r'[\/\\*?\"<>]', '', safe_name)
    safe_name = re.sub(r'\s+', ' ', safe_name).strip()

    return os.path.join(out_dir, safe_name)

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
        
    fallback = [int(t) if t.isdigit() else t.replace(" ", "").lower() for t in _RE_DIGITS.split(name)]
    return (folder, part_num, start_ch, end_ch, fallback)

def free_process_memory():
    """Giải phóng toàn bộ bộ nhớ thừa của tiến trình mà không ép ghi xuống pagefile SSD."""
    import gc
    gc.collect()

def detect_audio_bitrate_from_file(filepath):
    """
    Nhận diện bitrate (kbps) thực tế và thông tin chi tiết của file âm thanh đầu vào.
    Trả về: (kbps, info_str) hoặc (None, "")
    Ví dụ: (256, "WAV 16000Hz Mono 16-bit") hoặc (320, "MP3 ~320kbps (44100Hz)")
    """
    if not filepath or not os.path.exists(filepath):
        return None, ""
    ext = os.path.splitext(filepath)[1].lower()
    
    # 1. Thử đọc nhanh header WAV bằng module wave tiêu chuẩn (< 1ms, cực nhẹ)
    if ext == ".wav":
        try:
            import wave
            with wave.open(filepath, 'rb') as wf:
                sr = wf.getframerate()
                sw = wf.getsampwidth()
                ch = wf.getnchannels()
                kbps = int(round((sr * sw * 8 * ch) / 1000.0))
                ch_str = "Mono" if ch == 1 else ("Stereo" if ch == 2 else f"{ch}ch")
                info = f"WAV {sr}Hz {ch_str} {sw*8}-bit"
                return kbps, info
        except Exception:
            pass
            
    # 2. Với file MP3 / M4A / AAC hoặc WAV định dạng đặc biệt: dùng ffprobe
    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "stream=sample_rate,channels,bit_rate:format=bit_rate",
            "-of", "json", filepath
        ]
        out_raw = subprocess.check_output(cmd, creationflags=subprocess.CREATE_NO_WINDOW, timeout=5).decode('utf-8', errors='ignore')
        data = json.loads(out_raw)
        st_list = data.get('streams', [])
        st = st_list[0] if st_list else {}
        br = st.get('bit_rate') or data.get('format', {}).get('bit_rate')
        if br and str(br).isdigit():
            kbps = int(round(int(br) / 1000.0))
            sr = st.get('sample_rate', '')
            ext_tag = ext.replace('.', '').upper()
            info = f"{ext_tag} ~{kbps}kbps" + (f" ({sr}Hz)" if sr else "")
            return kbps, info
    except Exception:
        pass
        
    return None, ""

def map_audio_bitrate_to_preset(detected_kbps):
    """
    Ánh xạ bitrate thực tế (kbps) sang preset chuỗi tương ứng trong combo_audio_bitrate.
    """
    if not detected_kbps or detected_kbps <= 0:
        return "320 kbps (Tối đa / Phòng thu - Khuyên dùng)"
    
    # 352 kbps của Piper WAV 22050Hz -> map sang 320 kbps AAC (chuẩn tối đa của AAC stereo)
    if detected_kbps >= 300:
        return "320 kbps (Tối đa / Phòng thu - Khuyên dùng)"
    elif detected_kbps >= 220: # 256 kbps (WAV 16000Hz)
        return "256 kbps (Rất cao - Trong trẻo)"
    elif detected_kbps >= 170: # 192 kbps (WAV 12000Hz)
        return "192 kbps (Chất lượng cao)"
    elif detected_kbps >= 140: # 160 kbps (WAV 10000Hz)
        return "160 kbps (Tối ưu truyện dài)"
    elif detected_kbps >= 110: # 128 kbps (WAV 8000Hz)
        return "128 kbps (Cơ bản - Tiết kiệm)"
    else: # 96 kbps hoặc thấp hơn (WAV 6000Hz)
        return "96 kbps (Siêu nhẹ - Tiết kiệm)"

def parse_bg_filename(filename: str):
    """
    Phân tích tên file video nền:
    - Dạng slice gameplay: '1,1.mp4', '1,2.mp4', 'Phần 1,1.mp4' -> (part_num=1, slice_idx=2, is_slice=True)
    - Dạng thường: 'Biến thân... 1.mp4', '1.mp4' -> (part_num=1, slice_idx=0, is_slice=False)
    """
    if not filename:
        return None, 0, False
    name_only = os.path.splitext(os.path.basename(filename))[0]

    # Kiểm tra dạng slice: {part_num},{slice_idx} (ví dụ 1,1 hoặc 1_1 hoặc 1,24)
    m_slice = re.search(r'(?:^|[^\d])(\d+)[,_](\d+)(?:[^\d]|$)', name_only)
    if m_slice:
        p_num = int(m_slice.group(1))
        s_idx = int(m_slice.group(2))
        return p_num, s_idx, True

    # Dạng thường: tìm từ khóa phần/tập/part
    m = re.search(r'(?:phần|phan|tập|tap|part|p|ch|chap)[_\s-]*(\d+)', name_only, re.IGNORECASE)
    if m:
        return int(m.group(1)), 0, False

    nums = re.findall(r'\d+', name_only)
    if nums:
        return int(nums[-1]), 0, False

    return None, 0, False


def extract_part_num_from_bg(filename: str):
    p_num, _, _ = parse_bg_filename(filename)
    return p_num


def concat_video_slices(slice_paths: list, output_path: str) -> bool:
    """
    Ghép các file video nền gameplay (1,1.mp4, 1,2.mp4...) thành 1 file duy nhất bằng stream copy (-c copy).
    Thời gian ghép siêu tốc chỉ 1-2 giây vì cùng codec/độ phân giải.
    """
    if not slice_paths:
        return False
    if len(slice_paths) == 1:
        if slice_paths[0] != output_path and not os.path.exists(output_path):
            import shutil
            shutil.copyfile(slice_paths[0], output_path)
        return True

    # Kiểm tra nếu output_path đã tồn tại và mới hơn tất cả các slice_paths -> tái sử dụng
    if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
        try:
            out_mtime = os.path.getmtime(output_path)
            newest_slice = max(os.path.getmtime(p) for p in slice_paths if os.path.exists(p))
            if out_mtime >= newest_slice:
                return True
        except Exception:
            pass

    import tempfile
    import time
    temp_dir = tempfile.gettempdir()
    list_txt = os.path.join(temp_dir, f"concat_bg_{os.getpid()}_{time.time_ns()}.txt")
    with open(list_txt, "w", encoding="utf-8") as f:
        for p in slice_paths:
            escaped_p = os.path.abspath(p).replace('\\', '/')
            f.write(f"file '{escaped_p}'\n")

    tmp_out = f"{output_path}.tmp.mp4"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0",
        "-i", list_txt,
        "-c", "copy",
        tmp_out
    ]
    p_flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    try:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=p_flags)
        if res.returncode == 0 and os.path.exists(tmp_out) and os.path.getsize(tmp_out) > 1024:
            if os.path.exists(output_path):
                try: os.remove(output_path)
                except Exception: pass
            os.rename(tmp_out, output_path)
            return True
    finally:
        if os.path.exists(list_txt):
            try: os.remove(list_txt)
            except Exception: pass
        if os.path.exists(tmp_out):
            try: os.remove(tmp_out)
            except Exception: pass
    return False


def match_bg_for_part(part_num, bg_videos, preferred_bg_name=None):
    """
    Khớp Video Nền thông minh cho từng phần:
    1. Ưu tiên 0: Trùng khớp chính xác preferred_bg_name (nếu có từ lịch sử).
    2. Ưu tiên 1 (Chế độ Slice Gameplay):
       - Nếu phát hiện các file dạng slice (1,1.mp4, 1,2.mp4...):
       - Tự động gom toàn bộ các đoạn của part_num, ghép nối lần lượt (1,1 -> 1,2 -> 1,3...) thành 1 video nền liền mạch!
       - Video này sẽ được lặp lại tự nhiên đến khi hết phần nếu thời lượng audio dài hơn video game.
    3. Ưu tiên 2: Khớp theo SỐ PHẦN đơn lẻ trong tên file video nền (VD: ...1.mp4, ...2.mp4).
    4. Ưu tiên 3: Nếu các file nền KHÔNG ĐÁNH SỐ:
       - Nếu chỉ có 1 video nền duy nhất: dùng chung cho mọi phần.
       - Nếu có nhiều video nền không số: fallback theo index (part_num - 1).
    5. Nếu có đánh số nhưng không tìm thấy file nào khớp: trả về ('', '❌ THIẾU NỀN').
    """
    if not bg_videos:
        return "", "❌ THIẾU NỀN"

    # 1. Khớp theo preferred_bg_name nếu có
    if preferred_bg_name and preferred_bg_name != "❌ THIẾU NỀN":
        for bg in bg_videos:
            if os.path.basename(bg) == preferred_bg_name:
                return bg, os.path.basename(bg)

    # 2. Phân loại các file nền: Slices vs Regular
    slices_for_part = []
    regular_map = {}

    for bg in bg_videos:
        p_val, s_idx, is_slice = parse_bg_filename(bg)
        if is_slice and p_val == part_num:
            slices_for_part.append((s_idx, bg))
        elif not is_slice and p_val is not None:
            regular_map[p_val] = bg

    # Nếu phần này có các đoạn slice (1,1.mp4, 1,2.mp4...):
    if slices_for_part:
        slices_for_part.sort(key=lambda x: x[0])
        slice_paths = [path for _, path in slices_for_part]
        if len(slice_paths) == 1:
            return slice_paths[0], os.path.basename(slice_paths[0])

        first_dir = os.path.dirname(slice_paths[0])
        concat_file = os.path.join(first_dir, f".concat_gameplay_p{part_num}.mp4")
        ok = concat_video_slices(slice_paths, concat_file)
        if ok and os.path.exists(concat_file):
            label = f"Ghép {len(slice_paths)} đoạn (P{part_num},1 ➜ P{part_num},{len(slice_paths)})"
            return concat_file, label
        else:
            return slice_paths[0], os.path.basename(slice_paths[0])

    # 3. Khớp theo số phần dạng thường (Biến thân... 1.mp4, 1.mp4...)
    if regular_map:
        if part_num in regular_map:
            matched_f = regular_map[part_num]
            return matched_f, os.path.basename(matched_f)
        else:
            return "", "❌ THIẾU NỀN"

    # 4. Các file nền KHÔNG ĐÁNH SỐ
    if len(bg_videos) == 1:
        return bg_videos[0], os.path.basename(bg_videos[0])

    bg_idx = part_num - 1
    if 0 <= bg_idx < len(bg_videos):
        return bg_videos[bg_idx], os.path.basename(bg_videos[bg_idx])

    return "", "❌ THIẾU NỀN"


RES_HEIGHT_MAP = {
    "480P": 480,
    "576P": 576,
    "720P": 720,
    "900P": 900,
    "1080P": 1080,
    "1440P": 1440,
    "2160P": 2160
}


def probe_video_file(filepath):
    """
    Trích xuất thông số kỹ thuật thực tế của video nền hoặc intro bằng ffprobe:
    - width, height
    - fps (float và fps_str tròn: 24, 25, 30, 50, 60, 120)
    - res_label (480P, 576P, 720P, 900P, 1080P, 1440P, 2160P)
    - bitrate_kbps
    - display (ví dụ: '1280x720 @ 24fps')
    """
    if not filepath or not os.path.exists(filepath):
        return None
    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height,r_frame_rate,avg_frame_rate,bit_rate:format=bit_rate",
            "-of", "json", filepath
        ]
        out_raw = subprocess.check_output(cmd, creationflags=subprocess.CREATE_NO_WINDOW, timeout=5).decode('utf-8', errors='ignore')
        data = json.loads(out_raw)
        st_list = data.get('streams', [])
        if not st_list:
            return None
        st = st_list[0]
        w = int(st.get('width', 0))
        h = int(st.get('height', 0))
        if w <= 0 or h <= 0:
            return None

        # Tính FPS
        fps_str_raw = st.get('avg_frame_rate') or st.get('r_frame_rate') or '24/1'
        if '/' in str(fps_str_raw):
            num, den = fps_str_raw.split('/', 1)
            fps = float(num) / float(den) if float(den) != 0 else 24.0
        else:
            fps = float(fps_str_raw)

        supported_fps = [24, 25, 30, 50, 60, 120]
        closest_fps = min(supported_fps, key=lambda x: abs(x - fps))
        matched_fps_str = str(closest_fps) if abs(closest_fps - fps) <= 1.5 else str(int(round(fps)))

        # Nhận diện res_label tương ứng chuẩn
        if h <= 500:
            res_label = "480P"
        elif h <= 600:
            res_label = "576P"
        elif h <= 800:
            res_label = "720P"
        elif h <= 950:
            res_label = "900P"
        elif h <= 1200:
            res_label = "1080P"
        elif h <= 1600:
            res_label = "1440P"
        else:
            res_label = "2160P"

        br_raw = st.get('bit_rate') or data.get('format', {}).get('bit_rate')
        bitrate_kbps = int(round(int(br_raw) / 1000.0)) if br_raw and str(br_raw).isdigit() else 0

        return {
            'filepath': filepath,
            'filename': os.path.basename(filepath),
            'width': w,
            'height': h,
            'fps': fps,
            'fps_str': matched_fps_str,
            'res_label': res_label,
            'bitrate_kbps': bitrate_kbps,
            'display': f"{w}x{h} @ {matched_fps_str}fps"
        }
    except Exception:
        return None


class BgResolutionWarningDialog(QDialog):
    """
    Hộp thoại cảnh báo khi phát hiện Video Nền có độ phân giải nhỏ hơn độ phân giải xuất.
    Cung cấp 3 lựa chọn:
    1. Chỉnh về độ phân giải của nền & xuất luôn (Khuyên dùng)
    2. Tiếp tục xuất giữ nguyên cấu hình (Upscale)
    3. Chỉnh thủ công (Quay lại thiết lập)
    """
    CHOICE_APPLY_BG = 1
    CHOICE_CONTINUE = 2
    CHOICE_MANUAL = 3

    def __init__(self, bg_info, export_res, parent=None):
        super().__init__(parent)
        self.result_choice = self.CHOICE_MANUAL
        self.setWindowTitle("⚠️ Cảnh Báo Độ Phân Giải Video Nền")
        self.setFixedSize(560, 330)
        self.setStyleSheet("""
            QDialog { background-color: #1e1e1e; color: #ffffff; font-family: 'Segoe UI'; }
            QLabel { color: #dddddd; font-size: 13px; }
            QPushButton {
                padding: 10px 14px; border-radius: 6px; font-weight: bold; font-size: 13px; text-align: left;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        lbl_title = QLabel("⚠️ ĐỘ PHÂN GIẢI VIDEO NỀN NHỎ HƠN ĐỘ PHÂN GIẢI XUẤT!")
        lbl_title.setStyleSheet("color: #ffa726; font-size: 14px; font-weight: bold;")
        layout.addWidget(lbl_title)

        bg_res_label = bg_info.get('res_label', 'Nền')
        bg_display = bg_info.get('display', '')
        msg = (
            f"• Video nền hiện tại: <b>{bg_display} ({bg_res_label})</b><br>"
            f"• Độ phân giải bạn chọn xuất: <b>{export_res}</b><br><br>"
            f"<span style='color: #ef5350;'>⚠️ Cảnh báo:</span> Xuất video ở độ phân giải cao hơn nền (Upscale) sẽ khiến "
            f"hình ảnh bị <b>mờ / vỡ nét</b>, đồng thời làm <b>tăng thời gian render</b> và tốn dung lượng không cần thiết!"
        )
        lbl_msg = QLabel(msg)
        lbl_msg.setWordWrap(True)
        lbl_msg.setStyleSheet("background-color: #2b1f1d; border: 1px solid #d32f2f; border-radius: 6px; padding: 10px;")
        layout.addWidget(lbl_msg)

        layout.addSpacing(4)

        btn_apply = QPushButton(f"1. ⚡ Chỉnh về {bg_res_label} ({bg_display}) & Xuất luôn (Khuyên dùng)")
        btn_apply.setStyleSheet("background-color: #00897b; color: white; border: 1px solid #4db6ac;")
        btn_apply.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_apply.clicked.connect(self.choose_apply)
        layout.addWidget(btn_apply)

        btn_continue = QPushButton(f"2. ⚠️ Giữ nguyên {export_res} và tiếp tục xuất (Chấp nhận mờ)")
        btn_continue.setStyleSheet("background-color: #37474f; color: #ffa726; border: 1px solid #546e7a;")
        btn_continue.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_continue.clicked.connect(self.choose_continue)
        layout.addWidget(btn_continue)

        btn_manual = QPushButton("3. ✏️ Chỉnh sửa thủ công (Quay lại bảng thiết lập)")
        btn_manual.setStyleSheet("background-color: #263238; color: #b0bec5; border: 1px solid #37474f;")
        btn_manual.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_manual.clicked.connect(self.choose_manual)
        layout.addWidget(btn_manual)

    def choose_apply(self):
        self.result_choice = self.CHOICE_APPLY_BG
        self.accept()

    def choose_continue(self):
        self.result_choice = self.CHOICE_CONTINUE
        self.accept()

    def choose_manual(self):
        self.result_choice = self.CHOICE_MANUAL
        self.reject()


class ExportDialog(QDialog):
    def __init__(self, default_dir, default_name, parent=None, is_edit=False, folder_name=""):
        super().__init__(parent)
        self.detected_bg_info = None
        self.setWindowTitle("Thiết Lập Thông Số Xuất")
        self.setFixedSize(680, 700)
        self.setStyleSheet("""
            QDialog { background-color: #1e1e1e; color: #ffffff; font-family: 'Segoe UI'; }
            QLabel { color: #cccccc; font-size: 13px; }
            QLineEdit, QComboBox, QSpinBox { background-color: #2d2d2d; color: #ffffff; border: 1px solid #444; border-radius: 4px; padding: 6px; font-size: 13px; }
            QPushButton { background-color: #333333; color: #ffffff; padding: 8px 16px; border-radius: 4px; font-weight: bold; border: 1px solid #555;}
            QPushButton:hover { background-color: #444444; }
            QPushButton#btn_export { background-color: #00bcd4; color: white; }
            QPushButton#btn_export:hover { background-color: #00acc1; }
            QGroupBox { font-weight: bold; border: 1px solid #444; border-radius: 6px; margin-top: 10px; padding: 12px 10px 10px 10px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; color: #00bcd4; }
            QCheckBox { color: #cccccc; font-size: 13px; }
        """)
        
        self.default_folder_name = folder_name if folder_name else (default_name if default_name else "AudioBook")
        
        self.br_map = {
            "480P": {
                "Siêu nhẹ (Ultra Low)": 350,
                "Rất thấp (Very Low)": 500,
                "Thấp (Lower)": 750,
                "Khuyến nghị (Recommended)": 1000,
                "Cao (Higher)": 1500
            },
            "576P": {
                "Siêu nhẹ (Ultra Low)": 450,
                "Rất thấp (Very Low)": 650,
                "Thấp (Lower)": 1000,
                "Khuyến nghị (Recommended)": 1400,
                "Cao (Higher)": 2000
            },
            "720P": {
                "Siêu nhẹ (Ultra Low)": 700,
                "Rất thấp (Very Low)": 1100,
                "Thấp (Lower)": 1600,
                "Khuyến nghị (Recommended)": 2200,
                "Cao (Higher)": 3200
            },
            "900P": {
                "Siêu nhẹ (Ultra Low)": 1000,
                "Rất thấp (Very Low)": 1500,
                "Thấp (Lower)": 2200,
                "Khuyến nghị (Recommended)": 3000,
                "Cao (Higher)": 4500
            },
            "1080P": {
                "Siêu nhẹ (Ultra Low)": 1200,
                "Rất thấp (Very Low)": 1800,
                "Thấp (Lower)": 2600,
                "Khuyến nghị (Recommended)": 3800,
                "Cao (Higher)": 6000
            },
            "1440P": {
                "Siêu nhẹ (Ultra Low)": 2500,
                "Rất thấp (Very Low)": 3800,
                "Thấp (Lower)": 5500,
                "Khuyến nghị (Recommended)": 8000,
                "Cao (Higher)": 12000
            },
            "2160P": {
                "Siêu nhẹ (Ultra Low)": 5000,
                "Rất thấp (Very Low)": 8000,
                "Thấp (Lower)": 12000,
                "Khuyến nghị (Recommended)": 18000,
                "Cao (Higher)": 26000
            }
        }
        
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        
        # --- BỘ CẤU HÌNH ĐẶT TÊN & THỂ LOẠI ---
        gb_name = QGroupBox("Cấu Trúc Tên Video & Metadata")
        gb_name_layout = QVBoxLayout(gb_name)
        gb_name_layout.setSpacing(8)
        
        lbl_dw = 105
        
        row1 = QHBoxLayout()
        lbl_t = QLabel("Tên truyện:")
        lbl_t.setFixedWidth(lbl_dw)
        row1.addWidget(lbl_t)
        self.name_input = QLineEdit(default_name if default_name else "")
        self.name_input.setPlaceholderText(f"Bỏ trống = dùng tên thư mục: '{self.default_folder_name}'")
        self.name_input.setToolTip("Nhập tên truyện thủ công. Nếu bỏ trống, công cụ sẽ lấy tên thư mục nguồn.")
        row1.addWidget(self.name_input)
        gb_name_layout.addLayout(row1)
        
        row_genre = QHBoxLayout()
        lbl_g = QLabel("Thể loại:")
        lbl_g.setFixedWidth(lbl_dw)
        row_genre.addWidget(lbl_g)
        self.combo_genre = QComboBox()
        self.combo_genre.setEditable(True)
        self.combo_genre.addItems(["", "Tiên Hiệp", "Huyền Huyễn", "Đô Thị", "Kiếm Hiệp", "Khoa Huyễn", "Võng Du", "Dị Giới", "Ngôn Tình", "Trinh Thám", "Linh Dị - Kinh Dị", "Lịch Sử - Quân Sự", "Hệ Thống", "Xuyên Không"])
        self.combo_genre.lineEdit().setPlaceholderText("Chọn hoặc nhập thể loại...")
        row_genre.addWidget(self.combo_genre, stretch=2)
        
        self.chk_include_genre = QCheckBox("Gắn vào tên file")
        self.chk_include_genre.setToolTip("Nếu tích chọn, tên file video sẽ chèn thêm [Thể Loại] ở đầu (VD: [Tiên Hiệp] ...)")
        row_genre.addWidget(self.chk_include_genre, stretch=1)
        gb_name_layout.addLayout(row_genre)
        
        row_custom_part = QHBoxLayout()
        lbl_p = QLabel("Đổi chữ 'Phần':")
        lbl_p.setFixedWidth(lbl_dw)
        row_custom_part.addWidget(lbl_p)
        self.combo_part_label = QComboBox()
        self.combo_part_label.setEditable(True)
        self.combo_part_label.addItems(["Phần", "P", "Tập", "Vol", "Hồi", "Chương", "Episode"])
        self.combo_part_label.setCurrentText("Phần")
        self.combo_part_label.setToolTip("Đổi chữ 'Phần' theo ý muốn (vd: 'P', 'Tập', 'Vol'...). Số thứ tự phần giữ nguyên.")
        row_custom_part.addWidget(self.combo_part_label, stretch=1)
        
        row_custom_part.addSpacing(10)
        lbl_b = QLabel("Dấu ngoặc:")
        row_custom_part.addWidget(lbl_b)
        self.combo_bracket = QComboBox()
        self.combo_bracket.addItem("Không dùng ngoặc (VD: Phần 1)", "none")
        self.combo_bracket.addItem("[ ... ] Ngoặc vuông (VD: [Phần 1])", "square")
        self.combo_bracket.addItem("( ... ) Ngoặc tròn (VD: (Phần 1))", "round")
        self.combo_bracket.addItem("{ ... } Ngoặc nhọn (VD: {Phần 1})", "curly")
        self.combo_bracket.addItem("【 ... 】 Ngoặc đậm (VD: 【Phần 1】)", "japanese")
        self.combo_bracket.setCurrentIndex(0)
        self.combo_bracket.setToolTip("Chọn kiểu ngoặc bọc quanh phần (hoặc không ngoặc).")
        row_custom_part.addWidget(self.combo_bracket, stretch=2)
        gb_name_layout.addLayout(row_custom_part)
        
        row_sep = QHBoxLayout()
        lbl_s = QLabel("Ký tự nối:")
        lbl_s.setFixedWidth(lbl_dw)
        row_sep.addWidget(lbl_s)
        self.combo_separator = QComboBox()
        self.combo_separator.setEditable(True)
        self.combo_separator.addItems([" - ", " | ", " _ ", " ", ".", " ~ ", " : "])
        self.combo_separator.setCurrentText(" - ")
        self.combo_separator.setToolTip("Ký tự phân cách giữa Phần và Tên truyện (VD: ' - ', ' | '...). Ký tự cấm trên Windows sẽ được xử lý an toàn.")
        row_sep.addWidget(self.combo_separator)
        gb_name_layout.addLayout(row_sep)
        
        # Xem trước tên file (Live Preview)
        self.lbl_preview = QLabel("👁️ Xem trước: Phần 1 - AudioBook.mp4")
        self.lbl_preview.setStyleSheet("background-color: #1a2632; color: #4fc3f7; border: 1px dashed #0288d1; border-radius: 4px; padding: 6px 10px; font-weight: bold; font-size: 13px;")
        gb_name_layout.addWidget(self.lbl_preview)

        self.lbl_completed_badge = QLabel("")
        self.lbl_completed_badge.setStyleSheet("color: #ffa726; font-size: 12px; font-weight: bold; margin-top: 2px;")
        self.lbl_completed_badge.setVisible(False)
        gb_name_layout.addWidget(self.lbl_completed_badge)
        
        layout.addWidget(gb_name)
        
        # --- THƯ MỤC LƯU ---
        path_layout = QVBoxLayout()
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Lưu vào thư mục:"))
        self.path_input = QLineEdit(default_dir if default_dir else os.path.join(os.path.expanduser("~"), "Videos"))
        btn_browse = QPushButton("📁")
        btn_browse.setFixedWidth(40)
        btn_browse.clicked.connect(self.browse_path)
        row2.addWidget(self.path_input)
        row2.addWidget(btn_browse)
        path_layout.addLayout(row2)
        layout.addLayout(path_layout)
        
        # --- CẤU HÌNH RENDER ---
        settings_layout = QVBoxLayout()
        row_res = QHBoxLayout()
        row_res.addWidget(QLabel("Độ phân giải:"))
        self.combo_res = QComboBox()
        self.combo_res.addItems(["480P", "576P", "720P", "900P", "1080P", "1440P", "2160P"])
        self.combo_res.setCurrentText("1080P")
        row_res.addWidget(self.combo_res)
        settings_layout.addLayout(row_res)

        self.lbl_bg_suggest = QLabel("")
        self.lbl_bg_suggest.setStyleSheet("color: #81c784; font-size: 11px; font-weight: bold; margin-left: 5px;")
        self.lbl_bg_suggest.setVisible(False)
        settings_layout.addWidget(self.lbl_bg_suggest)
        
        row_bitrate = QHBoxLayout()
        row_bitrate.addWidget(QLabel("Tốc độ bit (Bitrate):"))
        self.combo_bitrate = QComboBox()
        self.combo_bitrate.addItems([
            "Siêu nhẹ (Ultra Low)",
            "Rất thấp (Very Low)",
            "Thấp (Lower)",
            "Khuyến nghị (Recommended)",
            "Cao (Higher)",
            "Tùy chỉnh (Custom)"
        ])
        self.combo_bitrate.setCurrentText("Khuyến nghị (Recommended)")
        row_bitrate.addWidget(self.combo_bitrate, 3)
        
        self.spin_bitrate = QSpinBox()
        self.spin_bitrate.setRange(100, 100000)
        self.spin_bitrate.setSingleStep(50)
        self.spin_bitrate.setSuffix(" kbps")
        self.spin_bitrate.setToolTip("Nhập số kbps tùy ý. Càng thấp file càng nhẹ (Audiobook chỉ cần 300 - 800 kbps)")
        row_bitrate.addWidget(self.spin_bitrate, 2)
        settings_layout.addLayout(row_bitrate)
        
        row_est = QHBoxLayout()
        row_est.addSpacing(130)
        self.lbl_est_rate = QLabel("💡 Dung lượng ước tính: ~0 MB/giờ")
        self.lbl_est_rate.setStyleSheet("color: #4fc3f7; font-size: 12px; font-style: italic;")
        row_est.addWidget(self.lbl_est_rate)
        row_est.addStretch()
        settings_layout.addLayout(row_est)
        
        row_audio = QHBoxLayout()
        row_audio.addWidget(QLabel("Chất lượng âm thanh (Audio):"))
        self.combo_audio_bitrate = QComboBox()
        self.combo_audio_bitrate.addItems([
            "320 kbps (Tối đa / Phòng thu - Khuyên dùng)",
            "256 kbps (Rất cao - Trong trẻo)",
            "192 kbps (Chất lượng cao)",
            "160 kbps (Tối ưu truyện dài)",
            "128 kbps (Cơ bản - Tiết kiệm)",
            "96 kbps (Siêu nhẹ - Tiết kiệm)"
        ])
        self.combo_audio_bitrate.setCurrentText("320 kbps (Tối đa / Phòng thu - Khuyên dùng)")
        row_audio.addWidget(self.combo_audio_bitrate)
        settings_layout.addLayout(row_audio)
        
        self.lbl_audio_detected_info = QLabel("")
        self.lbl_audio_detected_info.setStyleSheet("color: #4caf50; font-size: 11px; font-weight: bold; margin-left: 5px;")
        self.lbl_audio_detected_info.setVisible(False)
        settings_layout.addWidget(self.lbl_audio_detected_info)
        
        row_codec = QHBoxLayout()
        row_codec.addWidget(QLabel("Bộ mã hóa (Codec):"))
        self.combo_codec = QComboBox()
        self.combo_codec.addItems(["H.264 (NVENC)", "HEVC (NVENC)", "H.264 (CPU)"])
        row_codec.addWidget(self.combo_codec)
        settings_layout.addLayout(row_codec)
        
        row_fmt = QHBoxLayout()
        row_fmt.addWidget(QLabel("Định dạng:"))
        self.combo_fmt = QComboBox()
        self.combo_fmt.addItems(["MP4", "MOV", "AVI"])
        row_fmt.addWidget(self.combo_fmt)
        
        row_fmt.addSpacing(15)
        row_fmt.addWidget(QLabel("Tỷ lệ khung hình (FPS):"))
        self.combo_fps = QComboBox()
        self.combo_fps.addItems(["24", "25", "30", "50", "60", "120"])
        self.combo_fps.setCurrentText("24")
        row_fmt.addWidget(self.combo_fps)
        settings_layout.addLayout(row_fmt)
        layout.addLayout(settings_layout)
        
        # Ghi chú tối ưu thời lượng Video Nền đạt max tốc độ (5 - 3 - 2 - 2)
        self.lbl_bg_tip = QLabel()
        self.lbl_bg_tip.setWordWrap(True)
        self.lbl_bg_tip.setStyleSheet("background-color: #16242f; color: #81c784; border: 1px dashed #2e7d32; border-radius: 5px; padding: 8px 12px; font-size: 12px; margin-top: 6px;")
        layout.addWidget(self.lbl_bg_tip)

        layout.addStretch()
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        btn_export = QPushButton("Lưu Thiết Lập" if is_edit else "Xuất Ngay")
        btn_export.setObjectName("btn_export")
        btn_export.clicked.connect(self.on_export_btn_clicked)
        btn_layout.addWidget(btn_export)
        layout.addLayout(btn_layout)

        self.combo_res.currentTextChanged.connect(self.on_res_changed)
        self.combo_bitrate.currentTextChanged.connect(self.on_bitrate_combo_changed)
        self.spin_bitrate.valueChanged.connect(self.on_bitrate_spin_changed)
        self.combo_audio_bitrate.currentTextChanged.connect(self.update_bitrate_est)
        self.on_bitrate_combo_changed(self.combo_bitrate.currentText())
        self.update_bg_tip(self.combo_res.currentText())

        # Kết nối sự kiện cập nhật Live Preview
        self.name_input.textChanged.connect(self.update_live_preview)
        self.combo_genre.currentTextChanged.connect(self.update_live_preview)
        self.chk_include_genre.stateChanged.connect(self.update_live_preview)
        self.combo_part_label.currentTextChanged.connect(self.update_live_preview)
        self.combo_bracket.currentIndexChanged.connect(self.update_live_preview)
        self.combo_separator.currentTextChanged.connect(self.update_live_preview)
        self.combo_fmt.currentTextChanged.connect(self.update_live_preview)
        self.update_live_preview()
        
    def get_bracket_style(self):
        return self.combo_bracket.currentData() or "none"
        
    def update_live_preview(self):
        ext = self.combo_fmt.currentText().lower()
        raw_name = self.name_input.text().strip()
        name = raw_name if raw_name else self.default_folder_name
        part_label = self.combo_part_label.currentText().strip()
        bracket_style = self.get_bracket_style()
        separator = self.combo_separator.currentText()
        genre = self.combo_genre.currentText().strip()
        include_genre = self.chk_include_genre.isChecked()

        is_comp = is_story_completed(name, self.default_folder_name, getattr(self, 'source_dir', ''))

        sample_file = format_output_filename(
            "", name, 1, ext,
            part_label=part_label,
            bracket_style=bracket_style,
            separator=separator,
            genre=genre,
            include_genre=include_genre,
            is_last_part=False,
            is_completed=is_comp
        )
        if is_comp:
            sample_final = format_output_filename(
                "", name, 2, ext,
                part_label=part_label,
                bracket_style=bracket_style,
                separator=separator,
                genre=genre,
                include_genre=include_genre,
                is_last_part=True,
                is_completed=True
            )
            self.lbl_preview.setText(f"👁️ Xem trước: {os.path.basename(sample_file)}  ➜  {os.path.basename(sample_final)}")
            if hasattr(self, 'lbl_completed_badge'):
                label_txt = part_label.strip() if part_label else "Phần"
                self.lbl_completed_badge.setText(f"🏆 Đã nhận diện truyện HOÀN THÀNH: File phần cuối cùng sẽ tự động đặt là '[{label_txt} Cuối]'")
                self.lbl_completed_badge.setVisible(True)
        else:
            self.lbl_preview.setText(f"👁️ Xem trước: {os.path.basename(sample_file)}")
            if hasattr(self, 'lbl_completed_badge'):
                self.lbl_completed_badge.setVisible(False)
        
    def set_naming_options(self, genre="", part_label="Phần", bracket_style="none", separator=" - ", include_genre=False, custom_name=None):
        if custom_name is not None:
            self.name_input.setText(custom_name)
        if genre:
            self.combo_genre.setCurrentText(genre)
        if part_label:
            self.combo_part_label.setCurrentText(part_label)
        if bracket_style:
            idx = self.combo_bracket.findData(bracket_style)
            if idx >= 0:
                self.combo_bracket.setCurrentIndex(idx)
        if separator:
            self.combo_separator.setCurrentText(separator)
        self.chk_include_genre.setChecked(bool(include_genre))
        self.update_live_preview()
        
    def on_res_changed(self, new_res):
        cur_preset = self.combo_bitrate.currentText()
        if cur_preset != "Tùy chỉnh (Custom)":
            res_key = "1080P"
            for k in self.br_map:
                if k in new_res.upper():
                    res_key = k
                    break
            if res_key in self.br_map and cur_preset in self.br_map[res_key]:
                val = self.br_map[res_key][cur_preset]
                self.spin_bitrate.blockSignals(True)
                self.spin_bitrate.setValue(val)
                self.spin_bitrate.blockSignals(False)
        self.update_bitrate_est()
        self.update_bg_tip(new_res)

    def update_bg_tip(self, res_text):
        res_upper = res_text.upper()
        tips = {
            "480P": ("5 phút", "854 x 480", "12 lần/h", "~28 MB", ">700 FPS"),
            "576P": ("4 phút", "1024 x 576", "15 lần/h", "~30 MB", "~550 FPS"),
            "720P": ("3 phút", "1280 x 720", "20 lần/h", "~36 MB", "~450 FPS"),
            "900P": ("2 phút", "1600 x 900", "30 lần/h", "~23 MB", "~400 FPS"),
            "1080P": ("2 phút", "1920 x 1080", "30 lần/h", "~27 MB", "~300 FPS"),
            "1440P": ("1 phút", "2560 x 1440", "60 lần/h", "~40 MB", "~180 FPS"),
            "2160P": ("30s – 1p", "3840 x 2160", "60-120 lần/h", "~60 MB", "~80 FPS")
        }
        res_key = None
        for k in tips:
            if k in res_upper:
                res_key = k
                break
        
        if res_key:
            dur, dim, loops, sz, speed = tips[res_key]
            text = (
                f"⚡ <b>Tối ưu Video Nền ({res_key}):</b> Thời lượng chuẩn <b>{dur}</b> | Kích thước <b>{dim}</b> @ <b>24fps</b><br>"
                f"<span style='color: #b0bec5;'>• Loop: ~{loops} • File nhẹ: ~{sz} (nạp trọn RAM) • Tốc độ NVENC: {speed}</span><br>"
                f"<span style='color: #4fc3f7;'>📌 <i>Mẹo: Chuẩn kích thước pixel & 24fps giúp bỏ qua scale/pad, tăng tốc thêm 30% - 50%!</i></span>"
            )
        else:
            text = (
                "⚡ <b>Chuẩn thời lượng nền tối ưu (5-3-2-2):</b> 480P (5p) • 720P (3p) • 900P (2p) • 1080P (2p) @ 24fps.<br>"
                "<span style='color: #4fc3f7;'>📌 <i>Mẹo: Chuẩn kích thước pixel & 24fps giúp bỏ qua scale/pad, tăng tốc thêm 30% - 50%!</i></span>"
            )
        if hasattr(self, 'lbl_bg_tip'):
            self.lbl_bg_tip.setText(text)

    def on_bitrate_combo_changed(self, preset):
        if preset != "Tùy chỉnh (Custom)":
            res_text = self.combo_res.currentText().upper()
            res_key = "1080P"
            for k in self.br_map:
                if k in res_text:
                    res_key = k
                    break
            if res_key in self.br_map and preset in self.br_map[res_key]:
                val = self.br_map[res_key][preset]
                self.spin_bitrate.blockSignals(True)
                self.spin_bitrate.setValue(val)
                self.spin_bitrate.blockSignals(False)
        self.update_bitrate_est()

    def on_bitrate_spin_changed(self, val):
        res_text = self.combo_res.currentText().upper()
        res_key = "1080P"
        for k in self.br_map:
            if k in res_text:
                res_key = k
                break
        presets_for_res = self.br_map.get(res_key, {})
        matched_preset = None
        for p_name, p_val in presets_for_res.items():
            if p_val == val:
                matched_preset = p_name
                break
        
        self.combo_bitrate.blockSignals(True)
        if matched_preset:
            self.combo_bitrate.setCurrentText(matched_preset)
        else:
            self.combo_bitrate.setCurrentText("Tùy chỉnh (Custom)")
        self.combo_bitrate.blockSignals(False)
        self.update_bitrate_est()

    def update_bitrate_est(self):
        val = self.spin_bitrate.value()
        a_text = self.combo_audio_bitrate.currentText()
        try:
            a_kbps = int(a_text.split()[0])
        except:
            a_kbps = 320
        total_kbps = val + a_kbps
        mb_per_hour = (total_kbps * 3600) / 8192
        if mb_per_hour >= 1024:
            self.lbl_est_rate.setText(f"💡 Ước tính: ~{mb_per_hour/1024:.2f} GB / 1 giờ ({val}k video + {a_kbps}k audio)")
        else:
            self.lbl_est_rate.setText(f"💡 Ước tính: ~{int(mb_per_hour)} MB / 1 giờ ({val}k video + {a_kbps}k audio)")

    def set_bitrate(self, preset_name, kbps_val=None):
        valid_presets = [self.combo_bitrate.itemText(i) for i in range(self.combo_bitrate.count())]
        if kbps_val and int(kbps_val) > 0:
            self.spin_bitrate.setValue(int(kbps_val))
            if preset_name in valid_presets:
                self.combo_bitrate.setCurrentText(preset_name)
            else:
                self.combo_bitrate.setCurrentText("Tùy chỉnh (Custom)")
        else:
            if preset_name in valid_presets:
                self.combo_bitrate.setCurrentText(preset_name)
            else:
                self.combo_bitrate.setCurrentText("Khuyến nghị (Recommended)")

    def set_detected_audio_bitrate(self, kbps, info_text="", force_override=True):
        """Tự động nhận diện và đồng bộ thông số Bitrate âm thanh theo file nguồn."""
        if kbps and int(kbps) > 0:
            target_preset = map_audio_bitrate_to_preset(int(kbps))
            if force_override:
                idx = self.combo_audio_bitrate.findText(target_preset)
                if idx >= 0:
                    self.combo_audio_bitrate.setCurrentIndex(idx)
            if hasattr(self, 'lbl_audio_detected_info'):
                detail = f" ({info_text})" if info_text else ""
                self.lbl_audio_detected_info.setText(f"🎯 Đã tự nhận diện từ file nguồn: ~{kbps} kbps{detail}")
                self.lbl_audio_detected_info.setVisible(True)
            self.update_bitrate_est()

    def set_detected_bg_info(self, bg_info, auto_apply=True):
        """Tự động nhận diện video nền và gợi ý độ phân giải & FPS tối ưu."""
        self.detected_bg_info = bg_info
        if not bg_info:
            if hasattr(self, 'lbl_bg_suggest'):
                self.lbl_bg_suggest.setVisible(False)
            return
        res_lbl = bg_info.get('res_label', '')
        disp = bg_info.get('display', '')
        fps_s = bg_info.get('fps_str', '')
        if hasattr(self, 'lbl_bg_suggest'):
            self.lbl_bg_suggest.setText(f"🎯 Gợi ý từ Video Nền: {disp} ({res_lbl}) - Khuyên dùng để render nhanh nhất và nét nhất")
            self.lbl_bg_suggest.setVisible(True)
        if auto_apply:
            if res_lbl:
                idx = self.combo_res.findText(res_lbl)
                if idx >= 0:
                    self.combo_res.setCurrentIndex(idx)
            if fps_s:
                idx_fps = self.combo_fps.findText(fps_s)
                if idx_fps >= 0:
                    self.combo_fps.setCurrentIndex(idx_fps)

    def on_export_btn_clicked(self):
        """Kiểm tra độ phân giải video nền trước khi chấp nhận xuất."""
        cur_res = self.combo_res.currentText().upper()
        export_h = RES_HEIGHT_MAP.get(cur_res, 1080)
        bg_info = getattr(self, 'detected_bg_info', None)
        if bg_info and bg_info.get('height', 0) > 0:
            bg_h = bg_info['height']
            if bg_h < export_h:
                warn_dlg = BgResolutionWarningDialog(bg_info, cur_res, self)
                warn_dlg.exec()
                if warn_dlg.result_choice == BgResolutionWarningDialog.CHOICE_APPLY_BG:
                    bg_res_lbl = bg_info.get('res_label', '')
                    if bg_res_lbl:
                        idx_res = self.combo_res.findText(bg_res_lbl)
                        if idx_res >= 0:
                            self.combo_res.setCurrentIndex(idx_res)
                    bg_fps_s = bg_info.get('fps_str', '')
                    if bg_fps_s:
                        idx_fps = self.combo_fps.findText(bg_fps_s)
                        if idx_fps >= 0:
                            self.combo_fps.setCurrentIndex(idx_fps)
                    self.accept()
                    return
                elif warn_dlg.result_choice == BgResolutionWarningDialog.CHOICE_CONTINUE:
                    self.accept()
                    return
                else:
                    # Chỉnh thủ công -> ở lại hộp thoại
                    return
        self.accept()

    def browse_path(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu")
        if d: self.path_input.setText(d)
            
    def get_settings(self):
        res_map = {
            "480P": "854:480", "576P": "1024:576", "720P": "1280:720", 
            "900P": "1600:900", "1080P": "1920:1080", "1440P": "2560:1440", "2160P": "3840:2160"
        }
        codec_text = self.combo_codec.currentText()
        if "HEVC" in codec_text: c = "hevc_nvenc"
        elif "NVENC" in codec_text: c = "h264_nvenc"
        else: c = "libx264"
        
        res_text = self.combo_res.currentText().upper()
        res_key = "1080P"
        for k in res_map:
            if k in res_text:
                res_key = k
                break
                
        bitrate_kbps = self.spin_bitrate.value()
        a_text = self.combo_audio_bitrate.currentText()
        try:
            a_kbps = int(a_text.split()[0])
        except:
            a_kbps = 320
            
        raw_name = self.name_input.text().strip()
        effective_name = raw_name if raw_name else self.default_folder_name
        part_label = self.combo_part_label.currentText().strip()
        separator = self.combo_separator.currentText()
        genre = self.combo_genre.currentText().strip()
        
        is_comp = is_story_completed(effective_name, self.default_folder_name, raw_name, getattr(self, 'source_dir', ''))

        return {
            'out_dir': self.path_input.text(),
            'name_prefix': effective_name,
            'raw_name_input': raw_name,
            'ext': self.combo_fmt.currentText().lower(),
            'resolution': res_map.get(res_key, "1920:1080"),
            'fps': self.combo_fps.currentText(),
            'codec': c,
            'bitrate': f"{bitrate_kbps}k",
            'audio_bitrate': f"{a_kbps}k",
            'part_label': part_label if part_label else "Phần",
            'bracket_style': self.get_bracket_style(),
            'separator': separator if separator else " - ",
            'genre': genre,
            'include_genre': self.chk_include_genre.isChecked(),
            'is_completed': is_comp,
            'folder_name': self.default_folder_name
        }

FFMPEG_PROCESS_CREATION_FLAGS = (
    subprocess.CREATE_NO_WINDOW | getattr(subprocess, "ABOVE_NORMAL_PRIORITY_CLASS", 0x00008000)
    if sys.platform == "win32"
    else 0
)


def disable_windows_power_throttling(pid_or_handle=None):
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes

        PROCESS_POWER_THROTTLING_CURRENT_VERSION = 1
        PROCESS_POWER_THROTTLING_EXECUTION_SPEED = 0x1
        PROCESS_POWER_THROTTLING_IGNORE_TIMER_RESOLUTION = 0x4
        ProcessPowerThrottling = 4

        class PROCESS_POWER_THROTTLING_STATE(ctypes.Structure):
            _fields_ = [
                ("Version", wintypes.DWORD),
                ("ControlMask", wintypes.DWORD),
                ("StateMask", wintypes.DWORD),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        kernel32.SetProcessInformation.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD
        ]
        kernel32.SetProcessInformation.restype = wintypes.BOOL

        need_close = False
        if pid_or_handle is None:
            h_proc = kernel32.GetCurrentProcess()
        elif isinstance(pid_or_handle, int):
            h_proc = kernel32.OpenProcess(0x0200, False, pid_or_handle)
            if not h_proc:
                return False
            need_close = True
        else:
            h_proc = pid_or_handle

        try:
            throttle = PROCESS_POWER_THROTTLING_STATE()
            throttle.Version = PROCESS_POWER_THROTTLING_CURRENT_VERSION
            throttle.ControlMask = (
                PROCESS_POWER_THROTTLING_EXECUTION_SPEED |
                PROCESS_POWER_THROTTLING_IGNORE_TIMER_RESOLUTION
            )
            throttle.StateMask = 0

            ret = kernel32.SetProcessInformation(
                h_proc,
                ProcessPowerThrottling,
                ctypes.byref(throttle),
                ctypes.sizeof(throttle)
            )
            if ret:
                target_str = f"PID {pid_or_handle}" if isinstance(pid_or_handle, int) else f"PID {os.getpid()}"
                print(f"[RenderWorker] Đã vô hiệu hóa Windows 11 Power Throttling / EcoQoS thành công ({target_str})", flush=True)
                return True
            else:
                return False
        finally:
            if need_close and h_proc:
                kernel32.CloseHandle(h_proc)
    except Exception as e:
        print(f"[RenderWorker] Không thể thiết lập Power Throttling: {e}", flush=True)
        return False


class AdvancedRenderWorker(QThread):
    progress_signal = pyqtSignal(int, str, str) # percent, log_msg, eta_str
    finished_signal = pyqtSignal(bool, str)
    
    def __init__(self, parts, intro_path, cpu_cores, max_ram_gb, render_mode, export_settings, source_dir, cpu_threads, nvenc_threads, qsv_threads, amf_threads=0, limit_active_parts=True, max_active_parts=1, parent=None):
        super().__init__(parent)
        self.parts = parts
        self.intro_path = intro_path
        self.cpu_cores = cpu_cores
        self.max_ram_gb = max_ram_gb
        self.render_mode = render_mode
        self.cpu_threads = cpu_threads
        self.nvenc_threads = nvenc_threads
        self.qsv_threads = qsv_threads
        self.amf_threads = amf_threads
        self.limit_active_parts = limit_active_parts
        self.max_active_parts = max(0, max_active_parts)
        self.parallel_jobs = cpu_threads + nvenc_threads + qsv_threads + amf_threads
        self.use_nvenc = nvenc_threads > 0
        self.use_qsv = qsv_threads > 0
        self.use_amf = amf_threads > 0
            
        self.export_settings = export_settings
        self.out_dir = export_settings['out_dir']
        self.source_dir = source_dir
        self.last_story_part_num = max([p.get('last_story_part_num', 0) for p in self.parts] + [p.get('part_num', 0) for p in self.parts]) if self.parts else 0
        folder_base = os.path.basename(self.source_dir.rstrip('/\\'))
        self.is_story_completed_flag = self.export_settings.get('is_completed') or is_story_completed(
            self.export_settings.get('name_prefix', ''),
            self.source_dir,
            folder_base
        )
        self.render_queue = []
        self.is_rendering_queue = False
        self.detected_gpus = self.detect_system_gpus()
        self.is_cancelled = False
        
        # Chuẩn hóa out_dir, chống trường hợp bị nối trùng lặp 2 lần thư mục truyện
        norm_out = os.path.normpath(self.out_dir)
        parent_out = os.path.dirname(norm_out)
        if parent_out and os.path.basename(norm_out).lower() == os.path.basename(parent_out).lower():
            self.out_dir = parent_out
            self.export_settings['out_dir'] = parent_out
        else:
            self.out_dir = norm_out

        # Đảm bảo thư mục xuất tồn tại trước
        os.makedirs(self.out_dir, exist_ok=True)
        
        # Dọn dẹp cache cũ do tắt đột ngột ở cả out_dir và source_dir
        cleanup_dirs = set(filter(None, [getattr(self, 'out_dir', None), getattr(self, 'source_dir', None)]))
        for cdir in cleanup_dirs:
            if os.path.exists(cdir):
                try:
                    for item in os.listdir(cdir):
                        if item.startswith("cache_"):
                            full_c = os.path.join(cdir, item)
                            if os.path.isdir(full_c):
                                self._safe_cleanup_cache_dir(full_c)
                except Exception:
                    pass
            
        # Không lặp lại folder_base vì self.out_dir đã nằm trong thư mục truyện
        self.cache_dir = os.path.join(self.out_dir, f"cache_{int(time.time())}")
        os.makedirs(self.cache_dir, exist_ok=True)
        
        self.progress_dict = {}
        self.progress_lock = Lock()
        self.part_progress = {}
        self.part_durs = {p.get('part_num', idx+1): p.get('time', 0.0) for idx, p in enumerate(self.parts)}
        self.memory_chunks = {} # RAM Buffer

        # Tối ưu: Cache thời lượng và cache video nền chuẩn hóa
        self.duration_cache = {}
        for p in self.parts:
            f_durs = p.get('file_durations', {})
            if isinstance(f_durs, dict):
                self.duration_cache.update(f_durs)
        self.normalized_bg_cache = {}
        self.bg_cache_lock = Lock()
        
        intro_dur = 0.0
        if self.intro_path and os.path.exists(self.intro_path):
            intro_dur = self._get_duration(self.intro_path)
        self.intro_duration = intro_dur
        self.total_batch_dur = sum(p.get('time', 0.0) for p in parts)
        if self.total_batch_dur <= 0:
            self.total_batch_dur = 1.0
            
        self.start_time = 0
        self.total_paused_time = 0.0
        self.pause_start_time = 0.0
        
        fps = self.export_settings.get('fps', '60')
        resolution = self.export_settings.get('resolution', '1920:1080')
        bitrate = self.export_settings.get('bitrate', 'VBR')
        res_display = str(resolution).replace(':', 'x')
        self.format_info = f"{res_display} - {fps}fps - {bitrate}"
        
        self.cached_files = {}
        self.copy_lock = Lock()
        
        self.is_paused = False
        self.active_processes = []
        self.processes_lock = Lock()
        
        self.device_limits = {}
        if self.nvenc_threads > 0: self.device_limits["NVENC"] = self.nvenc_threads
        if self.amf_threads > 0: self.device_limits["AMF"] = self.amf_threads
        if self.qsv_threads > 0: self.device_limits["QSV"] = self.qsv_threads
        if self.cpu_threads > 0: self.device_limits["CPU"] = self.cpu_threads
        if not self.device_limits:
            self.device_limits["CPU"] = max(1, self.cpu_threads)
        self.device_active = {dev: 0 for dev in self.device_limits}
        self.device_lock = Lock()
        self.device_cond = threading.Condition(self.device_lock)

        
        self.part_remaining_chunks = {idx: len(p.get('files', [])) for idx, p in enumerate(self.parts)}
        
    def acquire_device_token(self, part_idx, total_chunks):
        """
        Cấp phát thiết bị thông minh:
        1. Khi phần còn nhiều seg (> 2 seg):
           - Bắt buộc KHÔNG để bất kỳ GPU hay CPU nào ngồi chơi (active == 0).
           - Tự động cân bằng tải theo tỷ lệ số luồng (active / limit).
        2. Khi phần chỉ còn 1 hoặc 2 seg cuối:
           - Ưu tiên dGPU (NVENC/AMF) > iGPU (QSV) > CPU.
        """
        has_gpu = any(dev in self.device_limits for dev in ("NVENC", "AMF", "QSV"))
        prio_order = ["NVENC", "AMF", "QSV", "CPU"]

        with self.device_cond:
            start_wait = time.time()
            while not self.is_cancelled:
                rem = self.part_remaining_chunks.get(part_idx, total_chunks)
                available = [dev for dev in prio_order if dev in self.device_limits and self.device_active[dev] < self.device_limits[dev]]

                if not available:
                    self.device_cond.wait(timeout=0.2)
                    continue

                # Trường hợp 1: 1 hoặc 2 seg cuối cùng của phần và có bật GPU
                if rem <= 2 and has_gpu:
                    gpu_available = [dev for dev in available if dev != "CPU"]
                    if gpu_available:
                        chosen = gpu_available[0]
                        self.device_active[chosen] += 1
                        return chosen
                    else:
                        gpu_running = any(self.device_active.get(dev, 0) > 0 for dev in ("NVENC", "AMF", "QSV"))
                        if gpu_running and (time.time() - start_wait < 10.0):
                            self.device_cond.wait(timeout=0.2)
                            continue
                        chosen = available[0]
                        self.device_active[chosen] += 1
                        return chosen

                # Trường hợp 2: Còn nhiều seg (> 2)
                # 2.1: Cấp việc ngay cho thiết bị nào đang hoàn toàn rảnh rỗi (active == 0)
                idle_devices = [dev for dev in available if self.device_active[dev] == 0]
                if idle_devices:
                    chosen = idle_devices[0]
                    self.device_active[chosen] += 1
                    return chosen

                # 2.2: Cân bằng tải theo tỷ lệ số luồng cấu hình (active / limit)
                chosen = min(
                    available,
                    key=lambda dev: (
                        self.device_active[dev] / float(self.device_limits[dev]),
                        prio_order.index(dev)
                    )
                )
                self.device_active[chosen] += 1
                return chosen

            return "CPU"

    def release_device_token(self, gpu_token, part_idx=None):
        with self.device_cond:
            if part_idx is not None and part_idx in self.part_remaining_chunks:
                self.part_remaining_chunks[part_idx] -= 1
            if gpu_token in self.device_active:
                self.device_active[gpu_token] = max(0, self.device_active[gpu_token] - 1)
            self.device_cond.notify_all()

    def detect_system_gpus(self):
        gpus = []
        try:
            output = subprocess.check_output(
                ["ffmpeg", "-hide_banner", "-encoders"],
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
                timeout=60
            ).decode('utf-8', errors='ignore')
            if "h264_nvenc" in output: gpus.append("NVENC")
            if "h264_qsv" in output: gpus.append("QSV")
            if "h264_amf" in output: gpus.append("AMF")
        except:
            pass
        return gpus

    def _get_duration(self, filepath):
        if not filepath:
            return 0.0
        if not hasattr(self, 'duration_cache'):
            self.duration_cache = {}
        if filepath in self.duration_cache:
            return self.duration_cache[filepath]
        if not os.path.exists(filepath):
            return 0.0
        if filepath.lower().endswith(".wav"):
            try:
                import wave
                with wave.open(filepath, 'rb') as wf:
                    dur = wf.getnframes() / float(wf.getframerate())
                    self.duration_cache[filepath] = dur
                    return dur
            except Exception:
                pass
        cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", filepath]
        try:
            dur = float(subprocess.check_output(cmd, creationflags=subprocess.CREATE_NO_WINDOW, timeout=60).decode('utf-8').strip())
            self.duration_cache[filepath] = dur
            return dur
        except:
            return 0.0



    def _kill_all_subprocesses(self):
        """Cưỡng chế dừng và giải phóng file lock toàn bộ tiến trình FFmpeg subprocess đang chạy."""
        with self.processes_lock:
            for p in list(self.active_processes):
                try:
                    p.kill()
                except Exception:
                    pass
                try:
                    p.poll()
                except Exception:
                    pass
            self.active_processes.clear()

    def _safe_cleanup_cache_dir(self, target_dir):
        """Xóa an toàn thư mục cache với cơ chế retry và gỡ thuộc tính Read-Only."""
        if not target_dir or not os.path.exists(target_dir):
            return
        import shutil, stat
        def _onerror(func, path, exc_info):
            try:
                os.chmod(path, stat.S_IWRITE)
                func(path)
            except Exception:
                pass
        for attempt in range(5):
            try:
                shutil.rmtree(target_dir, onerror=_onerror)
                if not os.path.exists(target_dir):
                    break
            except Exception:
                pass
            time.sleep(0.3)

    def cancel(self):
        """Hủy an toàn tiến trình render và đóng tất cả subprocess."""
        self.is_cancelled = True
        self._kill_all_subprocesses()

    def pause(self):
        self.is_paused = True
        self.pause_start_time = time.time()
        with self.processes_lock:
            for p in self.active_processes:
                try: psutil.Process(p.pid).suspend()
                except: pass

    def resume(self):
        self.is_paused = False
        if getattr(self, 'pause_start_time', 0.0) > 0:
            self.total_paused_time = getattr(self, 'total_paused_time', 0.0) + (time.time() - self.pause_start_time)
            self.pause_start_time = 0.0
        with self.processes_lock:
            for p in self.active_processes:
                try: psutil.Process(p.pid).resume()
                except: pass

    def get_progress_info(self):
        with self.progress_lock:
            total_done = sum(self.progress_dict.values())
        
        if total_done > self.total_batch_dur:
            self.total_batch_dur = total_done
            
        total_batch = max(1.0, self.total_batch_dur)
        percent = min(100, max(0, int((total_done / total_batch) * 100)))

        now = time.time()
        current_pause = (now - self.pause_start_time) if (self.is_paused and getattr(self, 'pause_start_time', 0.0) > 0) else 0.0
        elapsed = max(0.001, (now - self.start_time) - getattr(self, 'total_paused_time', 0.0) - current_pause)

        format_info = getattr(self, 'format_info', '')

        done_h = int(total_done // 3600)
        done_m = int((total_done % 3600) // 60)
        done_s = int(total_done % 60)

        tot_h = int(total_batch // 3600)
        tot_m = int((total_batch % 3600) // 60)
        tot_s = int(total_batch % 60)

        done_str = f"{done_h}h {done_m}p {done_s}s" if done_h > 0 else f"{done_m}p {done_s}s"
        tot_str = f"{tot_h}h {tot_m}p {tot_s}s" if tot_h > 0 else f"{tot_m}p {tot_s}s"

        batch_pct_val = min(100.0, max(0.0, (total_done / total_batch * 100.0)))
        batch_pct_str = f"({batch_pct_val:.1f}%) "

        if total_done >= total_batch:
            eta_str = f"Tổng ETA: Hoàn tất | Đã xuất: {tot_str} / {tot_str} (100.0%) Video | {format_info}"
        elif elapsed >= 3.0 and total_done >= 5.0:
            speed = total_done / elapsed
            if speed > 0:
                rem_seconds = max(0.0, (total_batch - total_done) / speed)
                rem_h = int(rem_seconds // 3600)
                rem_m = int((rem_seconds % 3600) // 60)
                rem_s = int(rem_seconds % 60)
                if rem_h > 0:
                    eta_time_str = f"{rem_h}h {rem_m:02d}p {rem_s:02d}s"
                else:
                    eta_time_str = f"{rem_m}p {rem_s:02d}s"
                eta_str = f"Tổng ETA: {eta_time_str} ({speed:.1f}x) | Đã xuất: {done_str} / {tot_str} {batch_pct_str}Video | {format_info}"
            else:
                eta_str = f"Tổng ETA: Tính toán... | Đã xuất: {done_str} / {tot_str} {batch_pct_str}Video | {format_info}"
        else:
            eta_str = f"Tổng ETA: Tính toán... | Đã xuất: {done_str} / {tot_str} {batch_pct_str}Video | {format_info}"

        return percent, eta_str, total_done

    def _has_audio(self, filepath):
        if not filepath or not os.path.exists(filepath): return False
        cmd = ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "default=nw=1:nk=1", filepath]
        try:
            return "audio" in subprocess.check_output(cmd, creationflags=subprocess.CREATE_NO_WINDOW, timeout=60).decode('utf-8').strip()
        except:
            return False

    def _read_audio_to_ram(self, src_path):
        if not src_path or not os.path.exists(src_path): return None
        if self.is_cancelled: return None
        # Khóa chống phân mảnh HDD (chỉ cho 1 luồng đọc tuần tự)
        with self.copy_lock:
            if self.is_cancelled: return None
            try:
                with open(src_path, 'rb') as f:
                    return f.read()
            except Exception:
                return None
    def get_normalized_bg(self, bg_path, resolution, fps):
        """
        Chuẩn hóa Video Nền 1 lần duy nhất về đúng (Resolution, FPS, SAR 1:1) vào cache_dir.
        Sau đó tất cả các Segments dùng trực tiếp luồng khung hình chuẩn này,
        loại bỏ hoàn toàn bộ lọc scale/pad/fps ngốn 100% CPU trên từng chunk!
        """
        if not bg_path or not os.path.exists(bg_path):
            return bg_path

        # Xác định bitrate chuẩn hóa đồng bộ với bitrate xuất
        exp_br = self.export_settings.get('bitrate')
        if exp_br:
            exp_br_str = str(exp_br).strip()
            bg_br = exp_br_str if exp_br_str.endswith('k') else f"{exp_br_str}k"
        else:
            try:
                h_val = int(str(resolution).split(':')[-1])
                if h_val <= 480: bg_br = "2500k"
                elif h_val <= 720: bg_br = "4000k"
                elif h_val <= 1080: bg_br = "6000k"
                else: bg_br = "10000k"
            except:
                bg_br = "3500k"

        cache_key = (os.path.abspath(bg_path), resolution, str(fps), str(bg_br))
        lock = getattr(self, 'bg_cache_lock', None) or Lock()
        with lock:
            if cache_key in self.normalized_bg_cache:
                cached_f = self.normalized_bg_cache[cache_key]
                if os.path.exists(cached_f):
                    return cached_f

        # Kiểm tra xem video nền gốc đã đúng chuẩn chưa (nếu đúng rồi thì dùng luôn, không encode lại)
        try:
            target_w, target_h = [int(x) for x in resolution.split(':')]
            target_fps = float(fps)
            probe_cmd = [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=width,height,r_frame_rate,sample_aspect_ratio",
                "-of", "json", bg_path
            ]
            raw_meta = subprocess.check_output(probe_cmd, creationflags=subprocess.CREATE_NO_WINDOW, timeout=10).decode('utf-8', errors='ignore')
            import json
            meta = json.loads(raw_meta)
            streams = meta.get('streams', [])
            if streams:
                s0 = streams[0]
                w = s0.get('width', 0)
                h = s0.get('height', 0)
                sar = s0.get('sample_aspect_ratio', '1:1')
                rfps = s0.get('r_frame_rate', '0/0')
                if '/' in rfps:
                    num, den = rfps.split('/')
                    actual_fps = float(num) / float(den) if float(den) > 0 else 0
                else:
                    actual_fps = float(rfps)
                if w == target_w and h == target_h and sar in ('1:1', '0:1', '') and abs(actual_fps - target_fps) < 0.05:
                    with lock:
                        self.normalized_bg_cache[cache_key] = bg_path
                    return bg_path
        except Exception:
            pass

        # Tạo file video nền đã chuẩn hóa trong thư mục cache
        import hashlib
        bg_hash = hashlib.md5(os.path.basename(bg_path).encode('utf-8', errors='ignore')).hexdigest()[:8]
        norm_name = f"norm_bg_{bg_hash}_{resolution.replace(':', 'x')}_{fps}fps_{bg_br}.mp4"
        norm_path = os.path.join(self.cache_dir, norm_name)

        with lock:
            if os.path.exists(norm_path) and os.path.getsize(norm_path) > 1024:
                self.normalized_bg_cache[cache_key] = norm_path
                return norm_path

            self.progress_signal.emit(0, f"⚡ Đang chuẩn hóa Video Nền ({resolution} @ {fps}fps - {bg_br}) 1 lần duy nhất...", "")

            enc_args = []
            if getattr(self, 'use_nvenc', False) or (getattr(self, 'detected_gpus', None) and "NVENC" in self.detected_gpus):
                enc_args = ["-c:v", "h264_nvenc", "-preset", "p1", "-tune", "ll", "-bf", "0", "-pix_fmt", "yuv420p", "-b:v", bg_br, "-g", "48"]
            elif getattr(self, 'use_qsv', False) or (getattr(self, 'detected_gpus', None) and "QSV" in self.detected_gpus):
                enc_args = ["-c:v", "h264_qsv", "-preset", "veryfast", "-low_power", "1", "-bf", "0", "-pix_fmt", "nv12", "-b:v", bg_br, "-g", "48"]
            else:
                enc_args = ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "fastdecode", "-pix_fmt", "yuv420p", "-b:v", bg_br, "-g", "48"]

            cmd = [
                "ffmpeg", "-y", "-i", bg_path,
                "-vf", f"scale={resolution}:force_original_aspect_ratio=decrease,pad={resolution}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}",
                "-an"
            ] + enc_args + [norm_path]

            try:
                subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
                self.normalized_bg_cache[cache_key] = norm_path
                return norm_path
            except Exception as e:
                print(f"Lỗi chuẩn hóa Video Nền, dùng nền gốc: {e}")
                return bg_path

    def get_normalized_intro(self, intro_path, resolution, fps):
        """Chuẩn hóa Intro 1 lần duy nhất vào cache_dir."""
        if not intro_path or not os.path.exists(intro_path):
            return intro_path

        # Xác định bitrate chuẩn hóa đồng bộ với bitrate xuất
        exp_br = self.export_settings.get('bitrate')
        if exp_br:
            exp_br_str = str(exp_br).strip()
            intro_br = exp_br_str if exp_br_str.endswith('k') else f"{exp_br_str}k"
        else:
            try:
                h_val = int(str(resolution).split(':')[-1])
                if h_val <= 480: intro_br = "2500k"
                elif h_val <= 720: intro_br = "4000k"
                elif h_val <= 1080: intro_br = "6000k"
                else: intro_br = "10000k"
            except:
                intro_br = "3500k"

        cache_key = (os.path.abspath(intro_path), resolution, str(fps), str(intro_br))
        lock = getattr(self, 'bg_cache_lock', None) or Lock()
        with lock:
            if cache_key in self.normalized_bg_cache:
                cached_f = self.normalized_bg_cache[cache_key]
                if os.path.exists(cached_f):
                    return cached_f

        # Kiểm tra xem video intro gốc đã đúng chuẩn chưa (nếu đúng rồi thì dùng luôn, không encode lại)
        try:
            target_w, target_h = [int(x) for x in resolution.split(':')]
            target_fps = float(fps)
            probe_cmd = [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=width,height,r_frame_rate,sample_aspect_ratio",
                "-of", "json", intro_path
            ]
            raw_meta = subprocess.check_output(probe_cmd, creationflags=subprocess.CREATE_NO_WINDOW, timeout=10).decode('utf-8', errors='ignore')
            import json
            meta = json.loads(raw_meta)
            streams = meta.get('streams', [])
            if streams:
                s0 = streams[0]
                w = s0.get('width', 0)
                h = s0.get('height', 0)
                sar = s0.get('sample_aspect_ratio', '1:1')
                rfps = s0.get('r_frame_rate', '0/0')
                if '/' in rfps:
                    num, den = rfps.split('/')
                    actual_fps = float(num) / float(den) if float(den) > 0 else 0
                else:
                    actual_fps = float(rfps)
                if w == target_w and h == target_h and sar in ('1:1', '0:1', '') and abs(actual_fps - target_fps) < 0.05:
                    with lock:
                        self.normalized_bg_cache[cache_key] = intro_path
                    return intro_path
        except Exception:
            pass

        import hashlib
        intro_hash = hashlib.md5(os.path.basename(intro_path).encode('utf-8', errors='ignore')).hexdigest()[:8]
        norm_name = f"norm_intro_{intro_hash}_{resolution.replace(':', 'x')}_{fps}fps_{intro_br}.mp4"
        norm_path = os.path.join(self.cache_dir, norm_name)

        with lock:
            if os.path.exists(norm_path) and os.path.getsize(norm_path) > 1024:
                self.normalized_bg_cache[cache_key] = norm_path
                return norm_path

            self.progress_signal.emit(0, f"⚡ Đang chuẩn hóa Video Intro ({resolution} @ {fps}fps - {intro_br}) 1 lần duy nhất...", "")

            enc_args = []
            if getattr(self, 'use_nvenc', False) or (getattr(self, 'detected_gpus', None) and "NVENC" in self.detected_gpus):
                enc_args = ["-c:v", "h264_nvenc", "-preset", "p1", "-tune", "ll", "-bf", "0", "-pix_fmt", "yuv420p", "-b:v", intro_br, "-g", "48"]
            elif getattr(self, 'use_qsv', False) or (getattr(self, 'detected_gpus', None) and "QSV" in self.detected_gpus):
                enc_args = ["-c:v", "h264_qsv", "-preset", "veryfast", "-low_power", "1", "-bf", "0", "-pix_fmt", "nv12", "-b:v", intro_br, "-g", "48"]
            else:
                enc_args = ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "fastdecode", "-pix_fmt", "yuv420p", "-b:v", intro_br, "-g", "48"]

            cmd = [
                "ffmpeg", "-y", "-i", intro_path,
                "-vf", f"scale={resolution}:force_original_aspect_ratio=decrease,pad={resolution}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}",
                "-an"
            ] + enc_args + [norm_path]

            try:
                subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
                self.normalized_bg_cache[cache_key] = norm_path
                return norm_path
            except Exception as e:
                print(f"Lỗi chuẩn hóa Video Intro, dùng intro gốc: {e}")
                return intro_path

    def render_chunk(self, part_idx, part_num, chunk_idx, audio_file, bg_path, is_first, total_chunks):
        max_retries = 3
        
        # === PHÒNG THỦ SÂU: Validate file đầu vào TRƯỚC KHI render ===
        # Nếu file không tồn tại thì retry cũng vô ích, báo lỗi rõ ràng ngay
        if not audio_file or not os.path.exists(audio_file):
            self.progress_signal.emit(0, f"❌ Lỗi Seg {chunk_idx+1} [Phần {part_num}]: File Audio không tồn tại: '{audio_file}'", "")
            raise Exception(f"File Audio không tồn tại: '{audio_file}'")
        if not bg_path or not os.path.exists(bg_path):
            self.progress_signal.emit(0, f"❌ Lỗi Seg {chunk_idx+1} [Phần {part_num}]: Video Nền không tồn tại: '{bg_path}'", "")
            raise Exception(f"Video Nền không tồn tại: '{bg_path}'. Hãy kiểm tra thư mục Videonen!")
        if is_first and self.intro_path and not os.path.exists(self.intro_path):
            self.progress_signal.emit(0, f"❌ Lỗi Seg {chunk_idx+1} [Phần {part_num}]: File Intro không tồn tại: '{self.intro_path}'", "")
            raise Exception(f"File Intro không tồn tại: '{self.intro_path}'")
        
        for attempt in range(max_retries):
            fps = self.export_settings.get('fps', '60')
            resolution = self.export_settings.get('resolution', '1920:1080')
            bitrate = self.export_settings.get('bitrate', 'VBR')
            res_display = resolution.replace(':', 'x')
            self.format_info = f"{res_display} - {fps}fps - {bitrate}"

            if self.is_cancelled:
                return False
                
            is_first_chunk_of_part = False
            with self.progress_lock:
                if part_idx not in getattr(self, 'part_start_times', {}):
                    if not hasattr(self, 'part_start_times'): self.part_start_times = {}
                    self.part_start_times[part_idx] = time.time()
                    
                    part_time = self.parts[part_idx].get('time', 0)
                    h = int(part_time // 3600)
                    m = int((part_time % 3600) // 60)
                    
                    self.progress_signal.emit(0, f"🎬 Bắt đầu xuất [Phần {part_num}] Dài {h}h {m}p, {total_chunks} file  - Phân rã {total_chunks} Segment vào hàng chờ LPT...", "")
                    is_first_chunk_of_part = True

            # Đưa việc đọc Video vào cache RAM ra ngoài, và chỉ đọc 1 lần lúc bắt đầu Phần
            if is_first_chunk_of_part:
                with self.copy_lock:
                    self.progress_signal.emit(0, f"⏳ Đang nạp Video Nền và Intro vào RAM Cache cho Phần {part_num}...", "")
                    if bg_path and os.path.exists(bg_path):
                        try:
                            with open(bg_path, 'rb') as f_bg:
                                while f_bg.read(16 * 1024 * 1024): pass
                        except: pass
                    if hasattr(self, 'intro_path') and self.intro_path and os.path.exists(self.intro_path):
                        try:
                            with open(self.intro_path, 'rb') as f_in:
                                while f_in.read(16 * 1024 * 1024): pass
                        except: pass

            log_key = f"{part_num}_{chunk_idx}"
            temp_chunk_fallback = os.path.join(self.cache_dir, f"temp_chunk_{part_num}_{chunk_idx}.ts")

            # Bỏ qua nếu đã render
            if log_key in self.memory_chunks:
                return True
                
            # Nếu có file rác từ lần fail trước của chính chunk này trong run này, hãy xóa nó
            if os.path.exists(temp_chunk_fallback):
                try: os.remove(temp_chunk_fallback)
                except: pass

            # Cấp phát thiết bị thông minh không để GPU nào ngồi chơi


            gpu_token = self.acquire_device_token(part_idx, total_chunks)
            try:
                temp_intro = self.get_normalized_intro(self.intro_path, resolution, fps) if (is_first and self.intro_path) else ""
                temp_bg = self.get_normalized_bg(bg_path, resolution, fps)

                if self.is_cancelled: return False
                
                cmd = ["ffmpeg", "-y"]

                codec = self.export_settings['codec']
                if gpu_token == "NVENC":
                    cmd.extend(["-hwaccel", "auto"])
                elif gpu_token == "QSV":
                    # Tránh d3d11va xung đột thiết bị GPU cross-adapter giữa Intel và NVIDIA
                    pass
                elif "nvenc" in codec:
                    cmd.extend(["-hwaccel", "auto"])

                # Phân bổ luồng hợp lý cho từng instance: GPU chỉ cần 1 luồng demux/filter, CPU cần 2 luồng
                job_threads = "1" if gpu_token in ("NVENC", "QSV", "AMF") else "2"
                cmd.extend(["-threads", job_threads, "-filter_threads", job_threads, "-filter_complex_threads", job_threads])

                ram_per_thread_mb = (self.max_ram_gb * 1024) / max(1, self.parallel_jobs)
                num_inputs = 3 if (is_first and temp_intro) else 2
                rtbuf_mb = int(ram_per_thread_mb / num_inputs)
                rtbuf_mb = max(32, min(rtbuf_mb, 128))

                tq_size = "512"

                if is_first and temp_intro:
                    cmd.extend(["-thread_queue_size", tq_size, "-rtbufsize", f"{rtbuf_mb}M", "-i", temp_intro])

                cmd.extend(["-thread_queue_size", tq_size, "-rtbufsize", f"{rtbuf_mb}M", "-stream_loop", "-1", "-i", temp_bg])
                
                # Audio truyền trực tiếp từ file (tránh quá tải pipe và memory buffer)
                cmd.extend(["-thread_queue_size", tq_size, "-rtbufsize", f"{rtbuf_mb}M", "-i", audio_file])

                audio_dur = self._get_duration(audio_file)
                total_dur = audio_dur

                is_bg_normalized = bool(temp_bg and os.path.exists(temp_bg))
                is_intro_normalized = bool(not temp_intro or os.path.exists(temp_intro))

                if is_first and temp_intro:
                    fc = []
                    if is_intro_normalized and is_bg_normalized:
                        fc.append(f"[0:v][1:v]concat=n=2:v=1:a=0,setpts=PTS-STARTPTS[v_out]")
                    else:
                        fc.append(f"[0:v]scale={resolution}:force_original_aspect_ratio=decrease,pad={resolution}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}[v0]")
                        fc.append(f"[1:v]scale={resolution}:force_original_aspect_ratio=decrease,pad={resolution}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}[v1]")
                        fc.append(f"[v0][v1]concat=n=2:v=1:a=0,setpts=PTS-STARTPTS[v_out]")
                    # Giọng đọc phát ngay từ giây 0, không trễ
                    fc.append(f"[2:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,asetpts=PTS-STARTPTS,apad[a_out]")
                    cmd.extend(["-filter_complex", ";".join(fc).replace("acopy", "anull")])
                    cmd.extend(["-map", "[v_out]", "-map", "[a_out]"])
                else:
                    if is_bg_normalized:
                        # Tối ưu hóa cực hạn CPU: Bỏ filter_complex cho Video, map trực tiếp stream 0:v:0
                        cmd.extend(["-map", "0:v:0", "-map", "1:a:0"])
                        cmd.extend(["-af", "aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,asetpts=PTS-STARTPTS,apad"])
                    else:
                        fc = [
                            f"[0:v]scale={resolution}:force_original_aspect_ratio=decrease,pad={resolution}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},setpts=PTS-STARTPTS[v_out]",
                            f"[1:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo,asetpts=PTS-STARTPTS,apad[a_out]"
                        ]
                        cmd.extend(["-filter_complex", ";".join(fc).replace("acopy", "anull")])
                        cmd.extend(["-map", "[v_out]", "-map", "[a_out]"])

                if gpu_token == "QSV":
                    cmd.extend(["-pix_fmt", "nv12"])
                else:
                    cmd.extend(["-pix_fmt", "yuv420p"])
                cmd.extend(["-profile:v", "main"]) # Đồng bộ Profile để gộp concat không lỗi

                is_hevc = "hevc" in codec.lower()
                target_bitrate = self.export_settings.get('bitrate', '2000k')
                try:
                    br_val = int(target_bitrate.replace('k', ''))
                    bufsize = f"{br_val * 2}k"
                except:
                    bufsize = "4000k"
                
                # Cấu hình GOP (Group of Pictures): Ép chèn Keyframe (I-frame) chuẩn mỗi 2 giây
                # Giúp trình phát (VLC, Media Player, CapCut, Premiere) tua nhanh tức thì, không bị đơ giật
                gop_size = str(max(24, int(float(fps) * 2)))
                keyint_min = str(max(12, int(float(fps))))

                if gpu_token == "NVENC" and self.use_nvenc:
                    c_v = "hevc_nvenc" if is_hevc else "h264_nvenc"
                    cmd.extend([
                        "-c:v", c_v, 
                        "-preset", "p1", 
                        "-tune", "ll", 
                        "-rc", "vbr", 
                        "-b:v", target_bitrate, 
                        "-maxrate", target_bitrate, 
                        "-bufsize", bufsize,
                        "-g", gop_size,
                        "-keyint_min", keyint_min,
                        "-surfaces", "8"
                    ])
                elif gpu_token == "QSV" and self.use_qsv:
                    c_v = "hevc_qsv" if is_hevc else "h264_qsv"
                    cmd.extend([
                        "-c:v", c_v, 
                        "-low_power", "1",
                        "-preset", "veryfast", 
                        "-async_depth", "4",
                        "-b:v", target_bitrate, 
                        "-maxrate", target_bitrate, 
                        "-bufsize", bufsize,
                        "-g", gop_size,
                        "-keyint_min", keyint_min
                    ])
                elif gpu_token == "AMF" and self.use_amf:
                    c_v = "hevc_amf" if is_hevc else "h264_amf"
                    cmd.extend([
                        "-c:v", c_v, 
                        "-quality", "speed", 
                        "-rc", "vbr_peak", 
                        "-b:v", target_bitrate, 
                        "-maxrate", target_bitrate, 
                        "-bufsize", bufsize,
                        "-g", gop_size,
                        "-keyint_min", keyint_min
                    ])
                elif gpu_token == "CPU":
                    c_v = "libx265" if is_hevc else "libx264"
                    cmd.extend([
                        "-c:v", c_v, 
                        "-preset", "ultrafast", 
                        "-tune", "fastdecode,zerolatency", 
                        "-b:v", target_bitrate, 
                        "-maxrate", target_bitrate, 
                        "-bufsize", bufsize,
                        "-g", gop_size,
                        "-keyint_min", keyint_min
                    ])
                else:
                    c_v = "hevc_nvenc" if is_hevc else "h264_nvenc"
                    cmd.extend([
                        "-c:v", c_v, 
                        "-preset", "p1", 
                        "-tune", "ll", 
                        "-rc", "vbr", 
                        "-b:v", target_bitrate, 
                        "-maxrate", target_bitrate, 
                        "-bufsize", bufsize,
                        "-g", gop_size,
                        "-keyint_min", keyint_min,
                        "-surfaces", "8"
                    ])

                cmd.extend(["-max_delay", "500000"])

                # Đặt -t TRƯỚC output file (pipe:1)
                cmd.extend(["-t", str(total_dur)])
                
                audio_bitrate = self.export_settings.get('audio_bitrate', '320k')
                cmd.extend(["-c:a", "aac", "-b:a", audio_bitrate, "-muxdelay", "0", "-f", "mpegts", "pipe:1"])

                # Chạy với BELOW_NORMAL_PRIORITY_CLASS (0x00004000) để giữ CPU mượt mà, không giật lag máy
                p_flags = subprocess.CREATE_NO_WINDOW
                if sys.platform == "win32":
                    p_flags |= 0x00004000

                start_time = time.time()
                process = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=p_flags)

                with self.processes_lock:
                    self.active_processes.append(process)

                import threading
                import psutil
                from collections import deque
                out_chunks = []
                disk_error = []
                used_disk_file = []
                
                # Giới hạn an toàn RAM: Tối đa hóa RAM buffer để chống ghi hại ổ cứng SSD
                safe_ram_threshold_gb = max(8.0, self.max_ram_gb * 0.85)

                def read_stdout():
                    try:
                        is_writing_to_disk = False
                        f_disk = None
                        chunks_read_count = 0
                        CHUNK_SIZE = 524288 # 512 KB buffer (tăng tốc x64 lần so với 8KB)
                        
                        while True:
                            chunk = process.stdout.read(CHUNK_SIZE)
                            if not chunk: break
                            
                            chunks_read_count += 1
                            if not is_writing_to_disk:
                                if chunks_read_count % 256 == 0:
                                    ram_used_mb = psutil.Process().memory_info().rss / (1024 * 1024)
                                    ram_used_gb = ram_used_mb / 1024
                                    sys_ram_pct = psutil.virtual_memory().percent
                                    if ram_used_gb >= safe_ram_threshold_gb or sys_ram_pct >= 90.0:
                                        is_writing_to_disk = True
                                        try:
                                            f_disk = open(temp_chunk_fallback, 'wb')
                                            for c in out_chunks:
                                                f_disk.write(c)
                                            out_chunks.clear()
                                            used_disk_file.append(temp_chunk_fallback)
                                        except OSError as e:
                                            if getattr(e, 'errno', 0) == 28:
                                                disk_error.append(str(e))
                                                break
                            
                            if is_writing_to_disk and f_disk:
                                try:
                                    f_disk.write(chunk)
                                except OSError as e:
                                    if getattr(e, 'errno', 0) == 28:
                                        disk_error.append(str(e))
                                        break
                            else:
                                out_chunks.append(chunk)
                    except Exception: 
                        pass
                    finally:
                        if f_disk:
                            try:
                                f_disk.flush()
                                f_disk.close()
                            except:
                                pass

                t_out = threading.Thread(target=read_stdout)
                t_out.start()

                err_chunks = deque(maxlen=20)
                line_buf = bytearray()
                last_emit_time = 0
                
                while True:
                    chunk = process.stderr.read1(4096)
                    if not chunk:
                        if line_buf:
                            err_chunks.append(line_buf.decode('utf-8', errors='ignore'))
                        break

                    line_buf.extend(chunk)
                    while b'\r' in line_buf or b'\n' in line_buf:
                        idx_r = line_buf.find(b'\r')
                        idx_n = line_buf.find(b'\n')
                        if idx_r != -1 and idx_n != -1:
                            idx = min(idx_r, idx_n)
                        else:
                            idx = idx_r if idx_r != -1 else idx_n
                            
                        raw_line = line_buf[:idx]
                        del line_buf[:idx+1]
                        
                        if not raw_line:
                            continue
                            
                        line = raw_line.decode('utf-8', errors='ignore')
                        err_chunks.append(line)

                        while self.is_paused and not self.is_cancelled:
                            time.sleep(0.5)
                        if self.is_cancelled:
                            process.kill()
                            break

                        if "time=" in line:
                            current_time = time.time()
                            # Rate limit: Chỉ bắn tín hiệu cập nhật UI tối đa 1 lần/2 giây để chống Not Responding
                            if current_time - last_emit_time > 2.0:
                                last_emit_time = current_time
                                try:
                                    time_str = line.split("time=")[1].split(" ")[0]
                                    h, m, s = time_str.split(":")
                                    curr_time = float(h)*3600 + float(m)*60 + float(s)

                                    chunk_key = f"{part_num}_{chunk_idx}"
                                    with self.progress_lock:
                                        self.progress_dict[chunk_key] = min(curr_time, total_dur)
                                        part_dur = getattr(self, 'part_durs', {}).get(part_num, 0.0)
                                        if part_dur > 0:
                                            part_done = sum(self.progress_dict.get(f"{part_num}_{c}", 0.0) for c in range(total_chunks))
                                            if not hasattr(self, 'part_progress'):
                                                self.part_progress = {}
                                            self.part_progress[part_num] = min(100.0, max(0.0, (part_done / part_dur * 100.0)))

                                    percent, eta_str, _ = self.get_progress_info()

                                    audio_name = os.path.basename(audio_file)
                                    td_h = int(total_dur // 3600)
                                    td_m = int((total_dur % 3600) // 60)
                                    td_s = total_dur % 60
                                    total_dur_str = f"{td_h:02d}:{td_m:02d}:{td_s:05.2f}"
                                    seg_pct = min(100.0, max(0.0, (curr_time / total_dur * 100.0))) if total_dur > 0 else 0.0
                                    log_msg = f"Đang render [Phần {part_num}] Seg {chunk_idx+1}: {audio_name} - {time_str} / {total_dur_str} ({seg_pct:.1f}%) ({gpu_token})"
                                    self.progress_signal.emit(percent, log_msg, eta_str)
                                except:
                                    pass

                process.wait()
                t_out.join()

                if disk_error:
                    self.progress_signal.emit(0, f"❌ Lỗi: Ổ đĩa bị đầy (No space left on device) tại Seg {chunk_idx+1}. Vui lòng dọn dẹp ổ đĩa lưu trữ!", "")
                    self.is_cancelled = True
                    raise Exception(f"Lỗi: Ổ đĩa bị đầy tại Seg {chunk_idx+1}")
                    
                if self.is_cancelled:
                    return False

                if process.returncode != 0:
                    err_msg = "".join(list(err_chunks)[-5:])
                    if attempt < max_retries - 1:
                        self.progress_signal.emit(0, f"⚠️ Lỗi Seg {chunk_idx+1} trên {gpu_token}. Thử lại (Lần {attempt+1}/3)...", "")
                        with self.processes_lock:
                            if process in self.active_processes:
                                self.active_processes.remove(process)
                        continue
                    else:
                        self.progress_signal.emit(0, f"❌ Lỗi Seg {chunk_idx+1} sau 3 lần thử: {err_msg}", "")
                        raise Exception(f"Lỗi Seg {chunk_idx+1} sau 3 lần thử: {err_msg}")

                # LƯU RAM Buffer: Lưu danh sách block 512KB
                if used_disk_file:
                    self.memory_chunks[log_key] = temp_chunk_fallback
                else:
                    ram_used_mb = psutil.Process().memory_info().rss / (1024 * 1024)
                    ram_used_gb = ram_used_mb / 1024
                    sys_ram_pct = psutil.virtual_memory().percent
                    if ram_used_gb >= safe_ram_threshold_gb or sys_ram_pct >= 90.0:
                        try:
                            with open(temp_chunk_fallback, 'wb') as f:
                                for chunk in out_chunks:
                                    f.write(chunk)
                            out_chunks.clear()
                            self.memory_chunks[log_key] = temp_chunk_fallback
                        except OSError as e:
                            if getattr(e, 'errno', 0) == 28:
                                self.progress_signal.emit(0, f"❌ Lỗi: Ổ đĩa bị đầy (No space left on device) tại Seg {chunk_idx+1}. Vui lòng dọn dẹp ổ đĩa lưu trữ!", "")
                                self.is_cancelled = True
                                raise Exception(f"Lỗi: Ổ đĩa bị đầy tại Seg {chunk_idx+1}")
                            self.memory_chunks[log_key] = out_chunks
                    else:
                        self.memory_chunks[log_key] = out_chunks

                with self.progress_lock:
                    self.progress_dict[log_key] = total_dur
                    part_dur = getattr(self, 'part_durs', {}).get(part_num, 0.0)
                    if part_dur > 0:
                        part_done = sum(self.progress_dict.get(f"{part_num}_{c}", 0.0) for c in range(total_chunks))
                        if not hasattr(self, 'part_progress'):
                            self.part_progress = {}
                        self.part_progress[part_num] = min(100.0, max(0.0, (part_done / part_dur * 100.0)))

                td_h = int(total_dur // 3600)
                td_m = int((total_dur % 3600) // 60)
                td_s = total_dur % 60
                total_dur_str = f"{td_h:02d}:{td_m:02d}:{td_s:05.2f}"
                audio_name = os.path.basename(audio_file)
                percent, eta_str, _ = self.get_progress_info()
                self.progress_signal.emit(percent, f"Đang render [Phần {part_num}] Seg {chunk_idx+1}: {audio_name} - {total_dur_str} / {total_dur_str} (100.0%) ({gpu_token})", eta_str)

                with self.processes_lock:
                    if process in self.active_processes:
                        self.active_processes.remove(process)

                return True
            finally:

                if gpu_token:

                    self.release_device_token(gpu_token, part_idx)

    def run(self):
        self.start_time = time.time()
        self.ssd_temp_files = [] # Lưu danh sách file tạm trên SSD để xóa
        
        try:
            p = psutil.Process()
            # Mở khóa toàn bộ số luồng của CPU (Intel Thread Director tự động điều phối P-cores & E-cores)
            total_cpus = psutil.cpu_count() or 16
            p.cpu_affinity(list(range(total_cpus)))
            p.nice(psutil.ABOVE_NORMAL_PRIORITY_CLASS)
            print(f"[RenderWorker] Đã nâng Priority tiến trình PID {os.getpid()} lên ABOVE_NORMAL", flush=True)
        except Exception as e:
            print(f"Không thể cấu hình CPU affinity / priority: {e}")

        disable_windows_power_throttling()
            
        try:
            if self.render_mode == 2:
                # Chế độ 3: Render nhiều phần cùng lúc (Mỗi thiết bị ôm 1 phần)
                with concurrent.futures.ThreadPoolExecutor(max_workers=self.parallel_jobs) as executor:
                    futures = []
                    for part_idx, part in enumerate(self.parts):
                        if self.is_cancelled:
                            break
                        futures.append(executor.submit(self.render_part_classic, part_idx, part))
                    
                    for f in concurrent.futures.as_completed(futures):
                        f.result()
            else:
                # Chế độ SDR (Từng phần một, chia nhỏ Segment) - Hàng chờ toàn cục để không GPU nào phải "ngồi chơi"
                self.progress_signal.emit(0, f"🚀 Kích hoạt HYBRID: {self.nvenc_threads} NVENC + {self.qsv_threads} QSV + {self.amf_threads} AMF + {self.cpu_threads} CPU trợ lực!", "")
                
                with concurrent.futures.ThreadPoolExecutor(max_workers=self.parallel_jobs) as executor:
                    active_futures = set()
                    future_to_chunk = {}
                    part_completions = {p_idx: 0 for p_idx in range(len(self.parts))}
                    self.part_start_times = {}
                    
                    active_parts = set()
                    next_part_idx = 0
                    
                    def submit_part(p_idx):
                        part = self.parts[p_idx]
                        part_num = part.get('part_num', p_idx + 1)
                        audio_files = part['files']
                        bg_path = part.get('bg_path', '')
                        
                        chunks_with_dur = []
                        for chunk_idx, audio_file in enumerate(audio_files):
                            dur = self._get_duration(audio_file)
                            chunks_with_dur.append((chunk_idx, audio_file, dur))
                            
                        # Thuật toán LPT (Longest Processing Time first)
                        chunks_with_dur.sort(key=lambda x: x[2], reverse=True)
                        
                        for chunk_idx, audio_file, dur in chunks_with_dur:
                            f = executor.submit(self.render_chunk, p_idx, part_num, chunk_idx, audio_file, bg_path, (chunk_idx == 0), len(audio_files))
                            future_to_chunk[f] = (p_idx, part_num, len(audio_files), audio_files)
                            active_futures.add(f)
                        active_parts.add(p_idx)
                        
                    while (active_futures or next_part_idx < len(self.parts)) and not self.is_cancelled:
                        
                        # Điều phối nạp phần mới theo giới hạn:
                        # - Nếu nhập 0 (hoặc tắt giới hạn): Thả ga theo luồng, các luồng lấy seg liên tục, không để luồng nào dừng
                        # - Nếu nhập 1: Chỉ render duy nhất 1 phần, xong hẳn phần đó mới chuyển sang phần khác
                        # - Nếu nhập > 1: Giới hạn tối đa N phần chạy song song, các luồng tự do lấy seg trong N phần đó
                        is_unlimited = (not self.limit_active_parts) or (self.max_active_parts <= 0)
                        effective_limit = 0 if is_unlimited else self.max_active_parts

                        while next_part_idx < len(self.parts):
                            if not is_unlimited:
                                # Nghiêm ngặt theo giới hạn số phần (vd: 1 thì chỉ 1 phần duy nhất, không gối đầu phần khác)
                                if len(active_parts) >= effective_limit:
                                    break
                            submit_part(next_part_idx)
                            next_part_idx += 1
                            
                        if not active_futures:
                            break
                            
                        # Chờ bất kỳ 1 luồng nào hoàn thành xong 1 đoạn Segment
                        done, active_futures = concurrent.futures.wait(active_futures, return_when=concurrent.futures.FIRST_COMPLETED)
                        
                        for f in done:
                            if self.is_cancelled:
                                break
                                
                            part_idx, part_num, total_chunks, audio_files = future_to_chunk.pop(f)
                            f.result() # Quăng exception nếu có lỗi
                            
                            part_completions[part_idx] += 1
                            if part_completions[part_idx] == total_chunks and not self.is_cancelled:
                                # Concat trực tiếp các Segments của Phần này ngay tại đây
                                p_pct, p_eta, _ = self.get_progress_info()
                                self.progress_signal.emit(p_pct, f"⏳ [Phần {part_num}] Đang Concat các Segments thành phẩm...", p_eta)
                                
                                start_t = self.part_start_times.get(part_idx, time.time())
                                self.concat_chunks(part_num, total_chunks, audio_files)
                                
                                # FIX MEMORY LEAK & TIẾT KIỆM Ổ CỨNG: Dọn sạch RAM và file fallback còn sót của phần đã concat xong
                                chunk_keys_to_del = [k for k in list(self.memory_chunks.keys()) if k.startswith(f"{part_num}_")]
                                for k in chunk_keys_to_del:
                                    val = self.memory_chunks.pop(k, None)
                                    if isinstance(val, str) and os.path.exists(val):
                                        try: os.remove(val)
                                        except Exception: pass
                                    elif isinstance(val, list):
                                        val.clear()
                                        
                                free_process_memory()
                                
                                elapsed = time.time() - start_t
                                pm, ps = divmod(int(elapsed), 60)
                                ph, pm = divmod(pm, 60)
                                p_pct, p_eta, _ = self.get_progress_info()
                                self.progress_signal.emit(p_pct, f"🎉 [Phần {part_num}] Đã xuất xong! Thời gian render: {ph:02d}h {pm:02d}p {ps:02d}s", p_eta)
                                
                                # Gạch tên khỏi danh sách Active, mở đường cho phần tiếp theo nạp vào RAM
                                active_parts.remove(part_idx)
                
            if not self.is_cancelled:
                tot_h = int(self.total_batch_dur // 3600)
                tot_m = int((self.total_batch_dur % 3600) // 60)
                tot_s = int(self.total_batch_dur % 60)
                tot_str = f"{tot_h}h {tot_m}p {tot_s}s" if tot_h > 0 else f"{tot_m}p {tot_s}s"
                self.progress_signal.emit(100, f"🎉 Hoàn tất toàn bộ {len(self.parts)} phần!", f"Tổng ETA: Hoàn tất | Đã xuất: {tot_str} / {tot_str} Video | {self.format_info}")
                self.finished_signal.emit(True, "✅ Hoàn tất Render toàn bộ các phần!")
            else:
                self.finished_signal.emit(False, "🛑 Đã hủy bởi người dùng.")
                
        except Exception as e:
            self.is_cancelled = True
            self._kill_all_subprocesses()
            self.finished_signal.emit(False, str(e))
        finally:
            self.memory_chunks.clear()
            self._kill_all_subprocesses()
            self._safe_cleanup_cache_dir(self.cache_dir)
            cleanup_dirs = set(filter(None, [getattr(self, 'out_dir', None), getattr(self, 'source_dir', None)]))
            for cdir in cleanup_dirs:
                if os.path.exists(cdir):
                    try:
                        for item in os.listdir(cdir):
                            if item.startswith("cache_"):
                                full_c = os.path.join(cdir, item)
                                if os.path.isdir(full_c):
                                    self._safe_cleanup_cache_dir(full_c)
                    except Exception:
                        pass
            free_process_memory()

    def concat_chunks(self, part_num, num_chunks, audio_files):
        prefix = self.export_settings['name_prefix']
        ext = self.export_settings['ext']
        is_last = False
        for p in self.parts:
            if p.get('part_num') == part_num and p.get('is_last_part'):
                is_last = True
                break
        if not is_last and getattr(self, 'last_story_part_num', 0) > 0:
            is_last = (part_num == self.last_story_part_num)
        if not is_last:
            is_last = (part_num == max(p.get('part_num', 0) for p in self.parts))

        is_completed = getattr(self, 'is_story_completed_flag', None)
        call_settings = dict(self.export_settings)
        call_settings.update({
            'is_last_part': is_last,
            'is_completed': is_completed,
            'source_dir': getattr(self, 'source_dir', ''),
            'folder_name': os.path.basename(getattr(self, 'source_dir', '').rstrip('/\\'))
        })
        out_file = format_output_filename(
            self.out_dir, prefix, part_num, ext,
            **call_settings
        )
        
        # BƯỚC 1: KIỂM TRA TOÀN VẸN RAM
        for i in range(num_chunks):
            chunk_key = f"{part_num}_{i}"
            if chunk_key not in self.memory_chunks:
                raise Exception(f"Thiếu dữ liệu segment {i} của Phần {part_num} trong RAM. Không thể ghép file!")
            
            chunk_data = self.memory_chunks[chunk_key]
            if isinstance(chunk_data, str) and not os.path.exists(chunk_data):
                raise Exception(f"File tạm fallback của segment {i} đã bị xóa hoặc không tồn tại: {chunk_data}")

        try:
            # BƯỚC 2: MỞ ĐƯỜNG ỐNG ĐÓN DỮ LIỆU TỪ PYTHON
            # -fflags +genpts+igndts: Ép FFmpeg phớt lờ sự đứt gãy mốc thời gian giữa các mối nối byte
            # -movflags +faststart: Giúp file MP4 có thể xem được ngay cả khi chưa tải xong (rất tốt cho YouTube)
            cmd = [
                "ffmpeg", "-y", 
                "-f", "mpegts", 
                "-fflags", "+genpts+igndts", 
                "-i", "pipe:0", 
                "-map", "0:v:0", 
                "-map", "0:a?", 
                "-c", "copy", 
                "-movflags", "+faststart"
            ]
            if self.export_settings.get('genre'):
                cmd.extend(["-metadata", f"genre={self.export_settings['genre']}"])
            cmd.append(out_file)
            
            process = subprocess.Popen(
                cmd, 
                stdin=subprocess.PIPE, 
                stderr=subprocess.PIPE, 
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            with self.processes_lock:
                self.active_processes.append(process)

            err_log = []
            
            # Hàm chạy ngầm (Luồng phụ) để hút sạch log lỗi của FFmpeg, tránh bị nghẽn ống (Deadlock)
            def log_reader():
                for line in process.stderr:
                    err_log.append(line.decode('utf-8', errors='ignore'))
                    if getattr(self, 'is_cancelled', False):
                        process.kill()
                        break

            import threading
            import shutil
            t_log = threading.Thread(target=log_reader)
            t_log.start()

            # BƯỚC 3: BƠM TRỰC TIẾP TOÀN BỘ CHUNKS TỪ RAM VÀO FFMPEG
            for i in range(num_chunks):
                if getattr(self, 'is_cancelled', False):
                    break
                    
                chunk_key = f"{part_num}_{i}"
                chunk_data = self.memory_chunks.pop(chunk_key, None)
                if chunk_data is None:
                    continue
                
                if isinstance(chunk_data, str):
                    # Nếu chunk này trước đó làm tràn RAM và bị kích hoạt chế độ Fallback xuống đĩa
                    with open(chunk_data, 'rb') as f_in:
                        shutil.copyfileobj(f_in, process.stdin, length=1024*1024)
                    try: os.remove(chunk_data) # Hút xong thì xóa ngay rác ổ cứng
                    except: pass
                elif isinstance(chunk_data, list):
                    # NẾU CHUNK ĐANG NẰM TRÊN RAM (Các block 512KB)
                    for byte_chunk in chunk_data:
                        process.stdin.write(byte_chunk)
                    chunk_data.clear()
                    
                del chunk_data

            # Khóa van vòi lại, báo cho FFmpeg biết đã truyền xong luồng Video
            process.stdin.close()
            process.wait()
            t_log.join()
            
            with self.processes_lock:
                if process in self.active_processes:
                    self.active_processes.remove(process)
            
            # Ép Python dọn rác bộ nhớ sau khi bơm
            free_process_memory()
            
            # Xử lý lỗi nếu Muxing thất bại
            if process.returncode != 0:
                err_file = os.path.join(self.out_dir, f"concat_error_Phan_{part_num}.txt")
                with open(err_file, "w", encoding="utf-8") as err_f:
                    err_f.writelines(err_log)
                err_msg = "".join(err_log[-5:])
                raise Exception(f"Lỗi khi Concat Phần {part_num} (Mã lỗi {process.returncode}): {err_msg}")
                    
            with self.processes_lock:
                if process in self.active_processes:
                    self.active_processes.remove(process)
                    
        except Exception as e:
            err_file = os.path.join(self.out_dir, f"concat_error_Phan_{part_num}.txt")
            with open(err_file, "w", encoding="utf-8") as err_f:
                err_f.write(f"Exception during RAM-Only concat: {str(e)}\n")
            raise
        finally:
            pass

        # BƯỚC 5: GHI NHẬN THÀNH CÔNG VÀO LỊCH SỬ
        with self.progress_lock:
            dulieuedit_dir = os.path.join(self.source_dir, "dulieuedit")
            os.makedirs(dulieuedit_dir, exist_ok=True)
            log_file = os.path.join(dulieuedit_dir, "luu_tru.txt")
            with open(log_file, "a", encoding="utf-8") as lf:
                first_f = os.path.basename(audio_files[0])
                last_f = os.path.basename(audio_files[-1])
                mode_str = "SDR Mode (Pure RAM Concat)"
                if self.render_mode == 2:
                    mode_str = "Classic Mode"
                now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                lf.write(f"[{now_str}] Đã xuất Phần {part_num} (Tên: {os.path.basename(out_file)}): {first_f} đến {last_f} [{mode_str}]\n")

    def render_part_classic(self, part_idx, part):
        fps = self.export_settings['fps']
        resolution = self.export_settings['resolution']
        
        if self.is_cancelled:
            return
            
        part_num = part.get('part_num', part_idx + 1)
        self.progress_signal.emit(0, f"[Phần {part_num}] Bắt đầu render đa luồng (Chế độ 3)", "")
        part_start_time = time.time()
        
        audio_files = part['files']
        bg_path = part.get('bg_path', '')
        
        gpu_token = self.acquire_device_token(part_idx, len(self.parts))
        try:
            # ========================================================
            # 1. CHUẨN HÓA VIDEO NỀN & INTRO VÀO RAM/CACHE
            # ========================================================
            self.progress_signal.emit(0, f"[Phần {part_num}] Đang chuẩn hóa Video Nền...", "")
            temp_intro = self.get_normalized_intro(self.intro_path, resolution, fps) if getattr(self, 'intro_path', None) else ""
            temp_bg = self.get_normalized_bg(bg_path, resolution, fps)
            
            with self.copy_lock:
                if temp_bg and os.path.exists(temp_bg):
                    try:
                        with open(temp_bg, 'rb') as f_bg:
                            while f_bg.read(16 * 1024 * 1024): pass
                    except: pass
                if temp_intro and os.path.exists(temp_intro):
                    try:
                        with open(temp_intro, 'rb') as f_in:
                            while f_in.read(16 * 1024 * 1024): pass
                    except: pass
            
            # ========================================================
            # 2. GOM AUDIO TỪ ĐƯỜNG DẪN GỐC (Bỏ _cache_audio_local)
            # ========================================================
            list_file = os.path.join(self.cache_dir, f"temp_audio_list_{part_num}.txt")
            merged_audio = os.path.join(self.cache_dir, f"cache_audio_{part_num}.wav")
            
            with open(list_file, 'w', encoding='utf-8') as f:
                for a in audio_files:
                    # Ghi trực tiếp đường dẫn gốc vào file list
                    f.write(f"file '{a.replace(chr(92), '/')}'\n")
                    
            self.progress_signal.emit(0, f"[Phần {part_num}] Đang gom Audio...", "")
            subprocess.run([
                "ffmpeg", "-f", "concat", "-safe", "0", "-i", list_file, 
                "-c", "copy", "-y", merged_audio
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
            
            total_audio_dur = part['time'] + (self._get_duration(self.intro_path) if getattr(self, 'intro_path', None) else 0)
            prefix = self.export_settings['name_prefix']
            ext = self.export_settings['ext']
            is_last = part.get('is_last_part', False) or (getattr(self, 'last_story_part_num', 0) > 0 and part_num == self.last_story_part_num) or (part_num == max(p.get('part_num', 0) for p in self.parts))
            is_completed = getattr(self, 'is_story_completed_flag', None)
            call_settings = dict(self.export_settings)
            call_settings.update({
                'is_last_part': is_last,
                'is_completed': is_completed,
                'source_dir': getattr(self, 'source_dir', ''),
                'folder_name': os.path.basename(getattr(self, 'source_dir', '').rstrip('/\\'))
            })
            out_file = format_output_filename(
                self.out_dir, prefix, part_num, ext,
                **call_settings
            )
            
            # ========================================================
            # 3. LỆNH RENDER CHÍNH (Giữ nguyên)
            # ========================================================
            cmd = ["ffmpeg", "-y"]
            codec = self.export_settings['codec']
            if gpu_token == "NVENC":
                cmd.extend(["-hwaccel", "auto"])
            elif gpu_token == "QSV":
                pass
            elif "nvenc" in codec:
                cmd.extend(["-hwaccel", "auto"])
            
            threads_str = str(self.cpu_cores)
            cmd.extend(["-threads", threads_str, "-filter_threads", threads_str, "-filter_complex_threads", threads_str])
            
            if temp_intro:
                cmd.extend(["-thread_queue_size", "4096", "-rtbufsize", "2048M", "-i", temp_intro])
            cmd.extend(["-thread_queue_size", "4096", "-rtbufsize", "2048M", "-stream_loop", "-1", "-i", temp_bg])
            cmd.extend(["-thread_queue_size", "4096", "-rtbufsize", "2048M", "-i", merged_audio])
            
            is_bg_normalized = bool(temp_bg and os.path.exists(temp_bg))
            is_intro_normalized = bool(not temp_intro or os.path.exists(temp_intro))

            fc = []
            if temp_intro:
                if is_intro_normalized and is_bg_normalized:
                    fc.append(f"[0:v][1:v]concat=n=2:v=1:a=0[v_out]")
                else:
                    fc.append(f"[0:v]scale={resolution}:force_original_aspect_ratio=decrease,pad={resolution}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}[v0]")
                    fc.append(f"[1:v]scale={resolution}:force_original_aspect_ratio=decrease,pad={resolution}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}[v1]")
                    fc.append(f"[v0][v1]concat=n=2:v=1:a=0[v_out]")
                fc.append(f"[2:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[a_main]")
                fc.append(f"[a_main]apad[a_out]")
            else:
                if is_bg_normalized:
                    fc.append(f"[0:v]setpts=PTS-STARTPTS[v_out]")
                else:
                    fc.append(f"[0:v]scale={resolution}:force_original_aspect_ratio=decrease,pad={resolution}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}[v_out]")
                fc.append(f"[1:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[a_main]")
                fc.append(f"[a_main]apad[a_out]")
                
            cmd.extend(["-filter_complex", ";".join(fc).replace("acopy", "anull")])
            cmd.extend(["-map", "[v_out]", "-map", "[a_out]"])
            if gpu_token == "QSV":
                cmd.extend(["-pix_fmt", "nv12"])
            else:
                cmd.extend(["-pix_fmt", "yuv420p"])
            
            is_hevc = "hevc" in codec.lower()
            # Sử dụng bitrate từ export_settings để giới hạn dung lượng đầu ra
            target_bitrate = self.export_settings.get('bitrate', '2000k')
            try:
                br_val = int(target_bitrate.replace('k', ''))
                bufsize = f"{br_val * 2}k"
            except:
                bufsize = "4000k"
            # Cấu hình GOP (Group of Pictures): Ép chèn Keyframe (I-frame) chuẩn mỗi 2 giây
            gop_size = str(max(24, int(float(fps) * 2)))
            keyint_min = str(max(12, int(float(fps))))

            if gpu_token == "NVENC":
                c_v = "hevc_nvenc" if is_hevc else "h264_nvenc"
                cmd.extend([
                    "-c:v", c_v, 
                    "-preset", "p1", 
                    "-tune", "ll", 
                    "-rc", "vbr", 
                    "-b:v", target_bitrate, 
                    "-maxrate", target_bitrate, 
                    "-bufsize", bufsize,
                    "-g", gop_size,
                    "-keyint_min", keyint_min,
                    "-surfaces", "8"
                ])
            elif gpu_token == "QSV":
                c_v = "hevc_qsv" if is_hevc else "h264_qsv"
                cmd.extend([
                    "-c:v", c_v, 
                    "-low_power", "1",
                    "-preset", "veryfast", 
                    "-async_depth", "4", 
                    "-b:v", target_bitrate, 
                    "-maxrate", target_bitrate, 
                    "-bufsize", bufsize,
                    "-g", gop_size,
                    "-keyint_min", keyint_min
                ])
            elif gpu_token == "AMF":
                c_v = "hevc_amf" if is_hevc else "h264_amf"
                cmd.extend([
                    "-c:v", c_v, 
                    "-quality", "speed", 
                    "-rc", "vbr_peak", 
                    "-b:v", target_bitrate, 
                    "-maxrate", target_bitrate, 
                    "-bufsize", bufsize,
                    "-g", gop_size,
                    "-keyint_min", keyint_min
                ])
            elif gpu_token == "CPU":
                c_v = "libx265" if is_hevc else "libx264"
                cmd.extend([
                    "-c:v", c_v, 
                    "-preset", "ultrafast", 
                    "-tune", "fastdecode,zerolatency", 
                    "-b:v", target_bitrate, 
                    "-maxrate", target_bitrate, 
                    "-bufsize", bufsize,
                    "-g", gop_size,
                    "-keyint_min", keyint_min
                ])
            else:
                c_v = "hevc_nvenc" if is_hevc else "h264_nvenc"
                cmd.extend([
                    "-c:v", c_v, 
                    "-preset", "p1", 
                    "-tune", "ll", 
                    "-rc", "vbr", 
                    "-b:v", target_bitrate, 
                    "-maxrate", target_bitrate, 
                    "-bufsize", bufsize,
                    "-g", gop_size,
                    "-keyint_min", keyint_min,
                    "-surfaces", "8"
                ])
                
            cmd.extend(["-max_delay", "500000"])
            audio_bitrate = self.export_settings.get('audio_bitrate', '320k')
            cmd.extend(["-c:a", "aac", "-b:a", audio_bitrate])
            cmd.extend(["-t", str(total_audio_dur)])
            if self.export_settings.get('genre'):
                cmd.extend(["-metadata", f"genre={self.export_settings['genre']}"])
            cmd.extend([out_file])
                    
            start_time = time.time()
            process = subprocess.Popen(cmd, stderr=subprocess.PIPE, universal_newlines=True, encoding='utf-8', errors='replace', creationflags=subprocess.CREATE_NO_WINDOW)
            
            with self.processes_lock:
                self.active_processes.append(process)
                
            last_emit_time = 0
                
            for line in process.stderr:
                while self.is_paused and not self.is_cancelled:
                    time.sleep(0.5)
                if self.is_cancelled:
                    process.kill()
                    break
                    
                if "time=" in line:
                    current_time = time.time()
                    # Giảm tải Main Thread: Cập nhật mỗi 2 giây
                    if current_time - last_emit_time > 2.0:
                        last_emit_time = current_time
                        try:
                            time_str = line.split("time=")[1].split(" ")[0]
                            h, m, s = time_str.split(":")
                            curr_time = float(h)*3600 + float(m)*60 + float(s)
                            
                            log_key = str(part_num)
                            part_pct = min(100.0, max(0.0, (curr_time / total_audio_dur * 100.0))) if total_audio_dur > 0 else 0.0
                            with self.progress_lock:
                                self.progress_dict[log_key] = min(curr_time, total_audio_dur)
                                if not hasattr(self, 'part_progress'):
                                    self.part_progress = {}
                                self.part_progress[part_num] = part_pct
                                
                            percent, eta_str, _ = self.get_progress_info()
                            td_h = int(total_audio_dur // 3600)
                            td_m = int((total_audio_dur % 3600) // 60)
                            td_s = total_audio_dur % 60
                            total_dur_str = f"{td_h:02d}:{td_m:02d}:{td_s:05.2f}"
                            log_msg = f"Đang render [Phần {part_num}]: {time_str} / {total_dur_str} ({part_pct:.1f}%) ({gpu_token})"
                            self.progress_signal.emit(percent, log_msg, eta_str)
                        except:
                            pass
            process.wait()
            
            with self.processes_lock:
                if process in self.active_processes:
                    self.active_processes.remove(process)
            
            # ========================================================
            # 4. DỌN DẸP RÁC TẠM (Chỉ xóa list_file và merged_audio)
            # ========================================================
            if os.path.exists(list_file): os.remove(list_file)
            if os.path.exists(merged_audio): os.remove(merged_audio)
            
            with self.progress_lock:
                dulieuedit_dir = os.path.join(self.source_dir, "dulieuedit")
                os.makedirs(dulieuedit_dir, exist_ok=True)
                log_file = os.path.join(dulieuedit_dir, "luu_tru.txt")
                with open(log_file, "a", encoding="utf-8") as lf:
                    first_f = os.path.basename(audio_files[0])
                    last_f = os.path.basename(audio_files[-1])
                    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    lf.write(f"[{now_str}] Đã xuất Phần {part_num} (Tên: {os.path.basename(out_file)}): {first_f} đến {last_f} [GPU: {gpu_token} - Classic Mode]\n")
        finally:
            free_process_memory()
            log_key = str(part_num)
            with self.progress_lock:
                self.progress_dict[log_key] = total_audio_dur
            elapsed = time.time() - part_start_time
            pm, ps = divmod(int(elapsed), 60)
            ph, pm = divmod(pm, 60)
            if not self.is_cancelled:
                p_pct, p_eta, _ = self.get_progress_info()
                self.progress_signal.emit(p_pct, f"[Phần {part_num}] Đã xuất xong! Thời gian render: {ph:02d}h {pm:02d}p {ps:02d}s", p_eta)
            if gpu_token:

                self.release_device_token(gpu_token, part_idx)

class PreviewGeneratorWorker(QThread):
    finished_signal = pyqtSignal(str, str, str) # audio_path, bg_path, intro_path
    
    def __init__(self, audio_files, bg_path, temp_dir, intro_path, parent=None):
        super().__init__(parent)
        self.audio_files = audio_files
        self.bg_path = bg_path
        self.temp_dir = temp_dir
        self.intro_path = intro_path
        
    def run(self):
        try:
            list_file = os.path.join(self.temp_dir, "preview_list.txt")
            merged_audio = os.path.join(self.temp_dir, "preview_audio.wav")
            
            with open(list_file, 'w', encoding='utf-8') as f:
                for a in self.audio_files:
                    f.write(f"file '{a.replace(chr(92), '/')}'\n")
                    
            subprocess.run([
                "ffmpeg", "-f", "concat", "-safe", "0", "-i", list_file, 
                "-c", "copy", "-y", merged_audio
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
            
            if os.path.exists(list_file): os.remove(list_file)
            self.finished_signal.emit(merged_audio, self.bg_path, self.intro_path)
        except Exception as e:
            self.finished_signal.emit("", "", "")


class BenchmarkWorker(QThread):
    progress_signal = pyqtSignal(int, str)
    finished_signal = pyqtSignal(dict)
    
    def __init__(self, audio_file, bg_path, out_dir, res, fps_val, hw_list, max_threads=8, parent=None):
        super().__init__(parent)
        self.audio_file = audio_file
        self.bg_path = bg_path
        self.out_dir = out_dir
        self.res = res
        self.fps_val = fps_val
        self.hw_list = hw_list
        self.max_threads = max_threads
        self.is_cancelled = False
        
    def measure_throughput(self, hw_type, num_threads, norm_bg=None):
        if self.is_cancelled: return 0
        
        procs = []
        temp_outs = []
        bg_to_use = norm_bg if norm_bg and os.path.exists(norm_bg) else self.bg_path
        is_normalized = (norm_bg is not None and bg_to_use == norm_bg)
        
        for i in range(num_threads):
            out_file = os.path.join(self.out_dir, f"bench_{hw_type}_{i}.mp4")
            temp_outs.append(out_file)
            
            cmd = ["ffmpeg", "-y"]
            if hw_type == "NVENC":
                cmd.extend(["-hwaccel", "auto"])
            elif hw_type == "QSV":
                pass
            
            # Limit to 10 seconds of output to measure quickly
            cmd.extend(["-t", "10", "-stream_loop", "-1", "-i", bg_to_use])
            cmd.extend(["-t", "10", "-i", self.audio_file])
            
            if is_normalized:
                fc = [
                    "[0:v]setpts=PTS-STARTPTS[v_out]",
                    "[1:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[a_out]"
                ]
            else:
                fc = [
                    f"[0:v]scale={self.res}:force_original_aspect_ratio=decrease,pad={self.res}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={self.fps_val}[v_out]",
                    "[1:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[a_out]"
                ]
            cmd.extend(["-filter_complex", ";".join(fc)])
            if hw_type == "QSV":
                cmd.extend(["-map", "[v_out]", "-map", "[a_out]", "-pix_fmt", "nv12"])
            else:
                cmd.extend(["-map", "[v_out]", "-map", "[a_out]", "-pix_fmt", "yuv420p"])
            
            if hw_type == "NVENC":
                cmd.extend(["-c:v", "h264_nvenc", "-preset", "p1", "-tune", "ll", "-rc", "vbr", "-b:v", "2000k"])
            elif hw_type == "QSV":
                cmd.extend(["-c:v", "h264_qsv", "-low_power", "1", "-preset", "veryfast", "-async_depth", "4", "-b:v", "2000k"])
            else:
                cmd.extend(["-c:v", "libx264", "-preset", "ultrafast", "-threads", "2", "-b:v", "2000k"])
                
            cmd.extend(["-c:a", "aac", "-b:a", "128k", out_file])
            
            p = subprocess.Popen(cmd, stderr=subprocess.PIPE, universal_newlines=True, encoding='utf-8', errors='replace', creationflags=subprocess.CREATE_NO_WINDOW)
            procs.append(p)
            
        total_fps = 0
        def read_fps(p):
            import time
            start_t = time.time()
            final_frames = 0
            full_log = []
            for line in p.stderr:
                full_log.append(line)
                if self.is_cancelled:
                    p.kill()
                    break
                import re
                match = re.search(r'frame=\s*(\d+)', line)
                if match:
                    final_frames = int(match.group(1))
            p.wait()
            elapsed = time.time() - start_t
            local_fps = (final_frames / elapsed) if elapsed > 0 else 0
            
            if final_frames == 0: # Lỗi thực sự
                with open(os.path.join(self.out_dir, f"benchmark_error.log"), "w", encoding='utf-8') as f:
                    f.writelines(full_log)
                return 0
                
            return local_fps
            
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
            fps_results = list(executor.map(read_fps, procs))
            total_fps = sum(fps_results)
            
        for f in temp_outs:
            if os.path.exists(f):
                try: os.remove(f)
                except: pass
                
        return total_fps

    def run(self):
        best_config = {"NVENC": 0, "QSV": 0, "CPU": 0}
        total_steps = len(self.hw_list) * self.max_threads
        current_step = 0
        
        norm_bg = None
        norm_temp = None
        if self.bg_path and os.path.exists(self.bg_path):
            norm_temp = os.path.join(self.out_dir, f"bench_norm_bg_{self.res.replace(':', 'x')}_{self.fps_val}fps.mp4")
            try:
                self.progress_signal.emit(2, "Chuẩn hóa video mẫu để đo tốc độ chính xác...")
                cmd_norm = [
                    "ffmpeg", "-y", "-i", self.bg_path,
                    "-vf", f"scale={self.res}:force_original_aspect_ratio=decrease,pad={self.res}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={self.fps_val}",
                    "-an", "-pix_fmt", "yuv420p", "-c:v", "h264_nvenc", "-preset", "p1", "-b:v", "10000k", norm_temp
                ]
                subprocess.run(cmd_norm, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
                norm_bg = norm_temp
            except Exception:
                norm_bg = None
                
        for hw in self.hw_list:
            if self.is_cancelled: break
            self.progress_signal.emit(int(current_step/total_steps*100), f"Đang Benchmark {hw}...")
            
            prev_fps = 0
            best_threads = 0
            
            for th in range(1, self.max_threads + 1):
                if self.is_cancelled: break
                
                self.progress_signal.emit(int(current_step/total_steps*100), f"Thử {hw} với {th} luồng song song...")
                fps = self.measure_throughput(hw, th, norm_bg=norm_bg)
                
                if fps == 0:
                    self.progress_signal.emit(int(current_step/total_steps*100), f"{hw} gặp lỗi hoặc không hỗ trợ, bỏ qua.")
                    best_threads = 0
                    current_step += (self.max_threads - th + 1)
                    break
                elif fps < prev_fps * 1.05: 
                    self.progress_signal.emit(int(current_step/total_steps*100), f"{hw} đạt giới hạn ở {th-1} luồng ({prev_fps:.1f} fps).")
                    best_threads = th - 1 if th > 1 else 1
                    current_step += (self.max_threads - th + 1)
                    break
                else:
                    prev_fps = fps
                    best_threads = th
                    current_step += 1
                    
            best_config[hw] = best_threads
            
        if not self.is_cancelled:
            self.progress_signal.emit(100, "Hoàn tất Benchmark!")
            self.finished_signal.emit(best_config)
        else:
            self.progress_signal.emit(0, "Đã hủy Benchmark.")

        if norm_temp and os.path.exists(norm_temp):
            try: os.remove(norm_temp)
            except: pass


class BenchmarkDialog(QDialog):
    def __init__(self, main_ui):
        super().__init__(main_ui)
        self.main_ui = main_ui
        self.setWindowTitle("Đo lường Hệ thống tự động")
        self.resize(500, 250)
        
        layout = QVBoxLayout(self)
        
        lbl = QLabel("Tool sẽ chạy thử tải ngắn để tìm số luồng song song mang lại tốc độ tối ưu nhất.\nLưu ý: Bạn cần có ít nhất 1 file Audio và Video nền trong UI.")
        lbl.setWordWrap(True)
        layout.addWidget(lbl)
        
        form = QFormLayout()
        
        self.combo_res = QComboBox()
        self.combo_res.addItems(["480P (SD)", "576P", "720P (HD)", "900P", "1080P (FHD)", "1440P (2K)", "2160P (4K)"])
        self.combo_res.setCurrentText(getattr(self.main_ui, 'last_export_res', "1080P (FHD)"))
        form.addRow("Độ phân giải:", self.combo_res)
        
        self.combo_fps = QComboBox()
        self.combo_fps.addItems(["24", "25", "30", "50", "60", "120"])
        self.combo_fps.setCurrentText(getattr(self.main_ui, 'last_export_fps', "60"))
        form.addRow("Tỷ lệ khung hình (FPS):", self.combo_fps)
        
        self.spin_max = QSpinBox()
        self.spin_max.setRange(2, 16)
        self.spin_max.setValue(8)
        form.addRow("Giới hạn số luồng (Max Test):", self.spin_max)
        layout.addLayout(form)
        
        self.lbl_progress = QLabel("Sẵn sàng...")
        layout.addWidget(self.lbl_progress)
        
        self.pbar = QProgressBar()
        layout.addWidget(self.pbar)
        
        btn_layout = QHBoxLayout()
        self.btn_start = QPushButton("Bắt đầu Benchmark")
        self.btn_start.clicked.connect(self.start_benchmark)
        btn_layout.addWidget(self.btn_start)
        
        self.btn_cancel = QPushButton("Hủy")
        self.btn_cancel.clicked.connect(self.cancel_benchmark)
        self.btn_cancel.setEnabled(False)
        btn_layout.addWidget(self.btn_cancel)
        
        layout.addLayout(btn_layout)
        
        self.worker = None

    def start_benchmark(self):
        audio_files = getattr(self.main_ui, 'audio_files', [])
        if not audio_files:
            QMessageBox.warning(self, "Lỗi", "Vui lòng Nạp Dữ Liệu Audio trước khi Benchmark!")
            return
            
        audio_file = audio_files[0]
        
        bg_videos = getattr(self.main_ui, 'bg_videos', [])
        if not bg_videos:
            QMessageBox.warning(self, "Lỗi", "Vui lòng Nạp Dữ Liệu Video Nền trước khi Benchmark!")
            return
            
        bg_path = bg_videos[0]
        
        out_dir = getattr(self.main_ui, 'out_dir', '')
        if not out_dir: out_dir = getattr(self.main_ui, 'source_dir', '')
        
        res_text = self.combo_res.currentText().split(" ")[0]
        res_map = {
            "480P": "854:480", "576P": "1024:576", "720P": "1280:720", 
            "900P": "1600:900", "1080P": "1920:1080", "1440P": "2560:1440", "2160P": "3840:2160"
        }
        res = res_map.get(res_text, "1920:1080")
        fps = self.combo_fps.currentText()
        
        # Lưu lại thiết lập cho lần xuất sau
        self.main_ui.last_export_res = self.combo_res.currentText()
        self.main_ui.last_export_fps = fps
        
        hw_list = ["CPU"]
        if self.main_ui.chk_nvenc.isChecked(): hw_list.insert(0, "NVENC")
        if self.main_ui.chk_qsv.isChecked(): hw_list.insert(0 if "NVENC" not in hw_list else 1, "QSV")
        
        if hasattr(self, 'worker') and self.worker and self.worker.isRunning():
            self.worker.wait(2000)
        self.worker = BenchmarkWorker(audio_file, bg_path, out_dir, res, fps, hw_list, self.spin_max.value(), parent=self)
        self.worker.progress_signal.connect(self.update_progress)
        self.worker.finished_signal.connect(self.on_finished)
        
        self.btn_start.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.worker.start()

    def update_progress(self, val, text):
        self.pbar.setValue(val)
        self.lbl_progress.setText(text)

    def cancel_benchmark(self):
        if self.worker:
            self.worker.is_cancelled = True
            self.lbl_progress.setText("Đang hủy...")
            self.btn_cancel.setEnabled(False)

    def on_finished(self, results):
        if results:
            if "NVENC" in results and results["NVENC"] > 0: self.main_ui.spin_nvenc_th.setValue(results["NVENC"])
            if "QSV" in results and results["QSV"] > 0: self.main_ui.spin_qsv_th.setValue(results["QSV"])
            if "CPU" in results and results["CPU"] > 0: self.main_ui.spin_cpu_th.setValue(results["CPU"])
            QMessageBox.information(self, "Hoàn tất", f"Đã tìm ra cấu hình tối ưu!\nNVENC: {results.get('NVENC', 0)}\nQSV: {results.get('QSV', 0)}\nCPU: {results.get('CPU', 0)}")
            self.accept()
        else:
            self.btn_start.setEnabled(True)
            self.btn_cancel.setEnabled(False)

class SpeedVideoWorker(QThread):
    progress_signal = pyqtSignal(int, str, str)
    finished_signal = pyqtSignal(bool, str)
    
    def __init__(self, input_file, output_file, speed, cpu_threads=8, res_mode="Giữ nguyên (Gốc)", parent=None):
        super().__init__(parent)
        self.input_file = input_file
        self.output_file = output_file
        self.speed = speed
        self.cpu_threads = cpu_threads
        self.res_mode = res_mode
        self.is_cancelled = False
        
    def _get_duration(self, filepath):
        cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", filepath]
        try:
            return float(subprocess.check_output(cmd, creationflags=subprocess.CREATE_NO_WINDOW, timeout=60).decode('utf-8').strip())
        except:
            return 0.0

    def run(self):
        try:
            dur = self._get_duration(self.input_file)
            if dur <= 0:
                self.finished_signal.emit(False, "Không thể đọc thời lượng video gốc.")
                return
                
            est_dur = dur / self.speed
            
            speed_temp = self.speed
            atempo_filters = []
            while speed_temp < 0.5:
                atempo_filters.append("atempo=0.5")
                speed_temp /= 0.5
            while speed_temp > 100.0:
                atempo_filters.append("atempo=2.0")
                speed_temp /= 2.0
            if speed_temp != 1.0:
                atempo_filters.append(f"atempo={speed_temp}")
            
            atempo_str = ",".join(atempo_filters) if atempo_filters else "anull"
            pts_factor = 1.0 / self.speed
            
            res_map = {
                "480P": "854:480", 
                "720P": "1280:720", 
                "1080P": "1920:1080", 
                "1440P": "2560:1440", 
                "2160P": "3840:2160"
            }
            v_filter = f"[0:v]setpts={pts_factor}*PTS"
            if self.res_mode in res_map:
                v_filter += f",scale={res_map[self.res_mode]}:force_original_aspect_ratio=decrease,pad={res_map[self.res_mode]}:(ow-iw)/2:(oh-ih)/2,setsar=1"
            v_filter += "[v]"
            
            cmd = [
                "ffmpeg", "-y",
                "-i", self.input_file,
                "-filter_complex", f"{v_filter};[0:a]{atempo_str}[a]",
                "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                "-c:a", "aac", "-b:a", "128k",
                "-threads", str(self.cpu_threads),
                self.output_file
            ]
            
            process = subprocess.Popen(cmd, stderr=subprocess.PIPE, universal_newlines=True, encoding='utf-8', errors='replace', creationflags=subprocess.CREATE_NO_WINDOW)
            
            import time
            start_time = time.time()
            
            for line in process.stderr:
                if self.is_cancelled:
                    process.kill()
                    break
                    
                import re
                if "time=" in line:
                    match = re.search(r"time=(\d+):(\d+):(\d+\.\d+)", line)
                    if match:
                        h, m, s = float(match.group(1)), float(match.group(2)), float(match.group(3))
                        curr_time = h * 3600 + m * 60 + s
                        percent = min(100, int((curr_time / est_dur) * 100))
                        
                        elapsed = time.time() - start_time
                        if curr_time > 0:
                            speed_process = curr_time / elapsed
                            rem_time = (est_dur - curr_time) / speed_process
                            rem_m = int(rem_time // 60)
                            rem_s = int(rem_time % 60)
                            eta_str = f"ETA: {rem_m}p {rem_s}s"
                        else:
                            eta_str = "ETA: Tính toán..."
                            
                        self.progress_signal.emit(percent, f"Đang xử lý: {int(curr_time)}s / {int(est_dur)}s", eta_str)
            
            process.wait()
            
            if self.is_cancelled:
                self.finished_signal.emit(False, "Đã hủy bởi người dùng.")
            elif process.returncode == 0:
                self.finished_signal.emit(True, "Hoàn tất thay đổi tốc độ video!")
            else:
                self.finished_signal.emit(False, "Lỗi trong quá trình xử lý FFmpeg.")
                
        except Exception as e:
            self.finished_signal.emit(False, str(e))

class SpeedVideoDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Công Cụ Tăng/Giảm Tốc Độ Video")
        self.resize(550, 250)
        self.setStyleSheet('''
            QDialog { background-color: #1e1e1e; color: #ffffff; font-family: 'Segoe UI'; }
            QLabel { color: #cccccc; font-size: 13px; }
            QLineEdit, QDoubleSpinBox { background-color: #2d2d2d; color: #ffffff; border: 1px solid #444; border-radius: 4px; padding: 6px; font-size: 13px; }
            QPushButton { background-color: #333333; color: #ffffff; padding: 8px 16px; border-radius: 4px; font-weight: bold; border: 1px solid #555;}
            QPushButton:hover { background-color: #444444; }
            QPushButton#btn_run { background-color: #9c27b0; color: white; }
            QPushButton#btn_run:hover { background-color: #ab47bc; }
            QProgressBar { text-align: center; color: white; font-weight: bold; border: 1px solid #555; border-radius: 4px; background: #222; }
            QProgressBar::chunk { background-color: #9c27b0; }
        ''')
        
        layout = QVBoxLayout(self)
        
        row_input = QHBoxLayout()
        row_input.addWidget(QLabel("Video Gốc:"))
        self.input_file = QLineEdit()
        self.input_file.setReadOnly(True)
        btn_browse_in = QPushButton("Chọn File")
        btn_browse_in.clicked.connect(self.browse_input)
        row_input.addWidget(self.input_file)
        row_input.addWidget(btn_browse_in)
        layout.addLayout(row_input)
        
        row_speed = QHBoxLayout()
        row_speed.addWidget(QLabel("Tốc độ (Speed):"))
        self.spin_speed = QDoubleSpinBox()
        self.spin_speed.setDecimals(3)
        self.spin_speed.setRange(0.100, 10.000)
        self.spin_speed.setSingleStep(0.001)
        self.spin_speed.setValue(1.000)
        self.spin_speed.valueChanged.connect(self.update_est_duration)
        row_speed.addWidget(self.spin_speed)
        row_speed.addStretch()
        layout.addLayout(row_speed)
        
        row_res = QHBoxLayout()
        row_res.addWidget(QLabel("Độ phân giải:"))
        self.combo_res = QComboBox()
        self.combo_res.addItems(["Giữ nguyên (Gốc)", "480P", "720P", "1080P", "1440P", "2160P"])
        row_res.addWidget(self.combo_res)
        row_res.addStretch()
        layout.addLayout(row_res)
        
        self.lbl_dur_orig = QLabel("Thời lượng hiện tại: 00:00:00")
        self.lbl_dur_est = QLabel("Thời lượng sau khi đổi tốc độ: 00:00:00")
        self.lbl_dur_est.setStyleSheet("color: #00bcd4; font-weight: bold;")
        layout.addWidget(self.lbl_dur_orig)
        layout.addWidget(self.lbl_dur_est)
        
        self.original_duration = 0.0
        
        row_output = QHBoxLayout()
        row_output.addWidget(QLabel("Lưu thành:"))
        self.output_file = QLineEdit()
        btn_browse_out = QPushButton("Lưu Ở...")
        btn_browse_out.clicked.connect(self.browse_output)
        row_output.addWidget(self.output_file)
        row_output.addWidget(btn_browse_out)
        layout.addLayout(row_output)
        
        self.pbar = QProgressBar()
        layout.addWidget(self.pbar)
        self.lbl_status = QLabel("Sẵn sàng.")
        layout.addWidget(self.lbl_status)
        
        btn_layout = QHBoxLayout()
        self.btn_run = QPushButton("▶ Bắt Đầu")
        self.btn_run.setObjectName("btn_run")
        self.btn_run.clicked.connect(self.start_process)
        self.btn_cancel = QPushButton("Hủy")
        self.btn_cancel.clicked.connect(self.cancel_process)
        self.btn_cancel.setEnabled(False)
        btn_layout.addWidget(self.btn_run)
        btn_layout.addWidget(self.btn_cancel)
        layout.addLayout(btn_layout)
        
        self.worker = None

    def _get_duration(self, filepath):
        cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", filepath]
        try:
            return float(subprocess.check_output(cmd, creationflags=subprocess.CREATE_NO_WINDOW, timeout=60).decode('utf-8').strip())
        except:
            return 0.0
            
    def _get_resolution(self, filepath):
        cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", filepath]
        try:
            res = subprocess.check_output(cmd, creationflags=subprocess.CREATE_NO_WINDOW, timeout=60).decode('utf-8').strip()
            if "x" in res:
                w, h = map(int, res.split("x")[:2])
                if h <= 480: return "480P"
                elif h <= 720: return "720P"
                elif h <= 1080: return "1080P"
                elif h <= 1440: return "1440P"
                else: return "2160P"
        except:
            pass
        return "Giữ nguyên (Gốc)"
            
    def format_time(self, seconds):
        s = int(seconds)
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

    def browse_input(self):
        f, _ = QFileDialog.getOpenFileName(self, "Chọn Video", "", "Video Files (*.mp4 *.mkv *.avi *.mov)")
        if f:
            self.input_file.setText(f)
            self.original_duration = self._get_duration(f)
            self.lbl_dur_orig.setText(f"Thời lượng hiện tại: {self.format_time(self.original_duration)}")
            
            res = self._get_resolution(f)
            if res:
                idx = self.combo_res.findText(res)
                if idx >= 0:
                    self.combo_res.setCurrentIndex(idx)
            
            out = os.path.splitext(f)[0] + "_speedup.mp4"
            self.output_file.setText(out)
            self.update_est_duration()

    def browse_output(self):
        f, _ = QFileDialog.getSaveFileName(self, "Lưu Video", self.output_file.text(), "Video Files (*.mp4)")
        if f:
            self.output_file.setText(f)

    def update_est_duration(self):
        if self.original_duration > 0:
            est = self.original_duration / self.spin_speed.value()
            self.lbl_dur_est.setText(f"Thời lượng sau khi đổi tốc độ: {self.format_time(est)}")

    def start_process(self):
        if not self.input_file.text() or not os.path.exists(self.input_file.text()):
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn video đầu vào hợp lệ.")
            return
            
        self.btn_run.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.spin_speed.setEnabled(False)
        self.pbar.setValue(0)
        self.lbl_status.setText("Đang khởi tạo...")
        
        if hasattr(self, 'worker') and self.worker and self.worker.isRunning():
            self.worker.wait(2000)
        self.worker = SpeedVideoWorker(self.input_file.text(), self.output_file.text(), self.spin_speed.value(), res_mode=self.combo_res.currentText(), parent=self)
        self.worker.progress_signal.connect(self.update_progress)
        self.worker.finished_signal.connect(self.on_finished)
        self.worker.start()

    def update_progress(self, percent, msg, eta):
        self.pbar.setValue(percent)
        self.lbl_status.setText(f"{msg} | {eta}")

    def cancel_process(self):
        if self.worker:
            self.worker.is_cancelled = True
            self.lbl_status.setText("Đang hủy...")
            self.btn_cancel.setEnabled(False)

    def on_finished(self, success, msg):
        self.btn_run.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        self.spin_speed.setEnabled(True)
        
        if success:
            self.pbar.setValue(100)
            self.lbl_status.setText(msg)
            QMessageBox.information(self, "Thành công", msg)
        else:
            self.lbl_status.setText(f"Lỗi/Hủy: {msg}")
            QMessageBox.warning(self, "Thông báo", msg)

# ==========================================
# AUTOCOMPLETE CHO TÌM KIẾM TRUYỆN
# ==========================================
class StoryCompleter(QCompleter):
    """QCompleter tối ưu cho danh sách thư mục truyện:
    - Tự động lọc bỏ các ký tự cấm đặt tên trên Windows: \\ / : * ? " < > |
    - Tự động xóa khoảng trống đầu đuôi câu (strip) khi tìm kiếm để không bị trượt kết quả
    - Chuẩn hóa khoảng trắng liên tiếp
    """
    def splitPath(self, path):
        clean = re.sub(r'[\\/:*?"<>|\r\n\t]', '', path).strip()
        clean = re.sub(r'\s+', ' ', clean)
        return [clean] if clean else []

class AdvancedBatchUI(QMainWindow):
    def detect_system_gpus(self):
        gpus = {'nvenc': False, 'qsv': False, 'amf': False}
        try:
            import subprocess
            output = subprocess.check_output(
                ['powershell', '-Command', 'Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name'],
                creationflags=subprocess.CREATE_NO_WINDOW
            ).decode('utf-8').lower()
            if 'nvidia' in output: gpus['nvenc'] = True
            if 'intel' in output: gpus['qsv'] = True
            if 'amd' in output or 'radeon' in output: gpus['amf'] = True
        except:
            gpus = {'nvenc': True, 'qsv': True, 'amf': True}
            
        if not gpus['nvenc'] and not gpus['qsv'] and not gpus['amf']:
            gpus['none'] = True
        else:
            gpus['none'] = False
            
        return gpus

    def __init__(self):
        super().__init__()
        self.render_queue = []
        self._current_render_task = None  # Task đang render dở (để lưu lịch sử khi thoát giữa chừng)
        self.is_rendering_queue = False
        self.detected_gpus = self.detect_system_gpus()
        self.setWindowTitle("Render Video - Tác giả: Lâm Chủ Bảo Toàn")
        self.resize(1300, 850)
        self.setStyleSheet("""
            QMainWindow { background-color: #121212; color: #ffffff; font-family: 'Segoe UI'; }
            QGroupBox { font-weight: bold; border: 1px solid #333336; border-radius: 4px; margin-top: 5px; padding-top: 8px; padding-bottom: 4px; color: #00bcd4; font-size: 9pt; }
            QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 4px; color: #00bcd4; }
            QLabel { color: #cccccc; font-size: 9pt; }
            QLineEdit, QComboBox { background-color: #222224; color: #fff; border: 1px solid #444448; padding: 3px 6px; border-radius: 4px; font-size: 9pt; }
            QLineEdit:focus, QComboBox:focus { border: 1px solid #00bcd4; }
            QSpinBox, QDoubleSpinBox { background-color: #222224; color: #fff; border: 1px solid #444448; padding: 2px 4px; border-radius: 4px; font-size: 9pt; }
            QSpinBox:focus, QDoubleSpinBox:focus { border: 1px solid #00bcd4; }
            QPushButton { background-color: #2e7d32; color: #fff; font-weight: bold; padding: 4px 10px; border-radius: 4px; border: 1px solid #2e7d32; font-size: 9pt; }
            QPushButton:hover { background-color: #388e3c; border-color: #388e3c; }
            QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }
            QPushButton#btn_danger { background-color: #c62828; color: #fff; border: 1px solid #c62828; }
            QPushButton#btn_danger:hover { background-color: #d32f2f; border-color: #d32f2f; }
            QPushButton#btn_danger:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }
            QPushButton#btn_blue { background-color: #1976d2; color: #fff; border: 1px solid #1976d2; }
            QPushButton#btn_blue:hover { background-color: #1565c0; border-color: #1565c0; }
            QPushButton#btn_blue:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }
            QPushButton#btn_warning { background-color: #f57c00; color: #fff; border: 1px solid #f57c00; }
            QPushButton#btn_warning:hover { background-color: #fb8c00; border-color: #fb8c00; }
            QPushButton#btn_warning:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }
            QTextEdit { background-color: #0d0d0d; color: #4caf50; font-family: Consolas; border: 1px solid #333333; border-radius: 4px; }
            QProgressBar { text-align: center; color: white; font-weight: bold; border: 1px solid #444448; border-radius: 4px; background: #222; }
            QProgressBar::chunk { background-color: #00bcd4; }
            QSlider::groove:horizontal { border: 1px solid #555555; height: 5px; background: #222; margin: 2px 0; border-radius: 2px; }
            QSlider::handle:horizontal { background: #00bcd4; border: 1px solid #5c5c5c; width: 14px; margin: -5px 0; border-radius: 3px; }
        """)
        
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(8)
        
        # --- SPLITTER TRÁI/PHẢI ---
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # ==========================================
        # PANEL TRÁI: ĐIỀU KHIỂN & CẤU HÌNH
        # ==========================================
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(4)
        
        # BƯỚC 1: INPUT (LỌC THƯ MỤC BÊN TRÁI, THƯ MỤC TỔNG BÊN PHẢI, TRẠNG THÁI RỘNG RÃI)
        gb_input = QGroupBox("Bước 1: Nguồn Dữ Liệu")
        il = QGridLayout(gb_input)
        il.setContentsMargins(10, 8, 10, 8)
        il.setHorizontalSpacing(8)
        il.setVerticalSpacing(6)
        il.setColumnStretch(1, 1)
        il.setColumnStretch(4, 1)
        il.setColumnStretch(5, 0)
        il.setColumnStretch(6, 0)
        
        # Row 0: 📂 Lọc Thư Mục (Trái) & Thư Mục Tổng (Phải)
        il.addWidget(QLabel("📂 Lọc Thư Mục:"), 0, 0)
        self.combo_stories = QComboBox()
        self.combo_stories.setEditable(True)
        self.combo_stories.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.combo_stories.lineEdit().setPlaceholderText("Nhập để tìm...")
        self.combo_stories.lineEdit().setClearButtonEnabled(True)
        self._all_subfolders = []
        self._is_filtering = False
        self._is_loading_folders = False
        self.combo_stories.lineEdit().returnPressed.connect(self._on_combo_enter)
        self.combo_stories.lineEdit().editingFinished.connect(self._on_combo_enter)
        self.combo_stories.activated.connect(self._on_story_activated)
        self.combo_stories.currentIndexChanged.connect(self._on_combo_index_changed)
        il.addWidget(self.combo_stories, 0, 1)
        
        btn_refresh_folders = QPushButton("🔄 Quét Lại")
        btn_refresh_folders.setObjectName("btn_blue")
        btn_refresh_folders.setMinimumWidth(90)
        btn_refresh_folders.setToolTip("Quét lại danh sách thư mục truyện trong Thư Mục Tổng")
        btn_refresh_folders.clicked.connect(self.load_subfolders)
        il.addWidget(btn_refresh_folders, 0, 2)
        
        il.addWidget(QLabel("Thư Mục Tổng:"), 0, 3)
        self.master_dir_input = QLineEdit()
        self.master_dir_input.setPlaceholderText("Thư mục chứa tất cả các truyện...")
        self.master_dir_input.textChanged.connect(self.load_subfolders)
        il.addWidget(self.master_dir_input, 0, 4)
        
        btn_master = QPushButton("Chọn")
        btn_master.setMinimumWidth(55)
        btn_master.clicked.connect(self.browse_master_dir)
        il.addWidget(btn_master, 0, 5)
        
        self.btn_open_story = QPushButton("📂 Mở TM")
        self.btn_open_story.setMinimumWidth(90)
        self.btn_open_story.setToolTip("Mở thư mục truyện đã chọn trên Explorer (hoặc mở Thư Mục Tổng nếu chưa chọn truyện)")
        self.btn_open_story.clicked.connect(self.open_story_folder)
        il.addWidget(self.btn_open_story, 0, 6)
        
        # Row 1: Trạng Thái (Rộng rãi toàn hàng) & Nút Kiểm Tra Thư Mục Truyện
        il.addWidget(QLabel("Trạng Thái:"), 1, 0)
        self.lbl_status = QLabel("Chưa chọn truyện. Nhập để tìm truyện ở trên.")
        self.lbl_status.setFixedHeight(26)
        self.lbl_status.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_status.setStyleSheet("color: #ffa726; font-weight: bold; background-color: #1a1a1c; border: 1px solid #4a3b20; border-radius: 4px; padding: 2px 8px; font-size: 9pt;")
        self.lbl_status.installEventFilter(self)
        il.addWidget(self.lbl_status, 1, 1, 1, 5)
        
        self.btn_check_story = QPushButton("Kiểm tra TM truyện")
        self.btn_check_story.setMinimumWidth(90)
        self.btn_check_story.setToolTip("Kiểm tra và quét lại video nền, intro trong thư mục truyện đã chọn")
        self.btn_check_story.clicked.connect(self.check_story_folder)
        il.addWidget(self.btn_check_story, 1, 6)
        
        # Popup chi tiết khi click vào trạng thái
        self._status_popup = QFrame(self, Qt.WindowType.ToolTip)
        self._status_popup.setStyleSheet("background-color: #1e1e24; color: #e0e0e0; border: 1px solid #00bcd4; border-radius: 5px; padding: 8px;")
        sp_layout = QVBoxLayout(self._status_popup)
        sp_layout.setContentsMargins(8, 8, 8, 8)
        sp_layout.setSpacing(4)
        self._status_popup_lbl = QLabel(self._status_popup)
        self._status_popup_lbl.setTextFormat(Qt.TextFormat.RichText)
        self._status_popup_lbl.setStyleSheet("font-size: 9pt; line-height: 140%;")
        sp_layout.addWidget(self._status_popup_lbl)
        self._status_popup.hide()
        
        # Giữ biến dir_input và search_story_input headless để không ảnh hưởng code cũ
        self.dir_input = QLineEdit()
        self.dir_input.setVisible(False)
        self.search_story_input = QLineEdit()
        self.search_story_input.setVisible(False)
        
        left_layout.addWidget(gb_input)
        
        # --- BƯỚC 2 & BƯỚC 3 XẾP THÀNH MỘT HÀNG NGANG ---
        step23_layout = QHBoxLayout()
        step23_layout.setSpacing(8)
        
        # NỬA TRÁI: Bước 2: Thiết lập tính phần
        gb_logic_config = QGroupBox("Bước 2: Cấu Hình Chia Phần")
        ll_config = QVBoxLayout(gb_logic_config)
        ll_config.setContentsMargins(10, 8, 10, 8)
        ll_config.setSpacing(6)
        
        # Row 0: Tham số cấu hình
        row_files = QHBoxLayout()
        row_files.setSpacing(6)
        row_files.addWidget(QLabel("Audio/Phần:"))
        self.spin_files = QSpinBox()
        self.spin_files.setRange(1, 1000)
        self.spin_files.setValue(10)
        self.spin_files.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_files.setFixedWidth(65)
        row_files.addWidget(self.spin_files)
        
        row_files.addSpacing(6)
        row_files.addWidget(QLabel("Giới hạn:"))
        self.spin_max_time = QDoubleSpinBox()
        self.spin_max_time.setRange(1.0, 24.0)
        self.spin_max_time.setSingleStep(0.1)
        self.spin_max_time.setValue(11.9)
        self.spin_max_time.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_max_time.setFixedWidth(75)
        row_files.addWidget(self.spin_max_time)
        row_files.addWidget(QLabel("h"))
        
        row_files.addSpacing(6)
        row_files.addWidget(QLabel("Phần BĐ:"))
        self.spin_start_part = QSpinBox()
        self.spin_start_part.setRange(1, 1000)
        self.spin_start_part.setValue(1)
        self.spin_start_part.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_start_part.setFixedWidth(60)
        row_files.addWidget(self.spin_start_part)
        
        row_files.addSpacing(6)
        row_files.addWidget(QLabel("Lọc phần:"))
        self.txt_specific_parts = QLineEdit()
        self.txt_specific_parts.setPlaceholderText("VD: 1,3,5 (Trống=Tất cả)")
        row_files.addWidget(self.txt_specific_parts, stretch=1)
        ll_config.addLayout(row_files)
        
        # Row 1: Phạm vi chương & Nút tính toán
        row_status = QHBoxLayout()
        row_status.setSpacing(6)
        row_status.addWidget(QLabel("Từ:"))
        self.combo_start = QComboBox()
        self.combo_start.setMinimumWidth(160)
        row_status.addWidget(self.combo_start, stretch=1)
        
        row_status.addWidget(QLabel("➜ Đến:"))
        self.combo_end = QComboBox()
        self.combo_end.setMinimumWidth(160)
        row_status.addWidget(self.combo_end, stretch=1)
        
        self.btn_load = QPushButton("📜 Load Lịch Sử")
        self.btn_load.setStyleSheet("QPushButton { background-color: #ff9800; color: white; font-weight: bold; border-radius: 4px; padding: 4px 10px; } QPushButton:hover { background-color: #ffa726; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
        self.btn_load.clicked.connect(self.load_history_parts_only)
        row_status.addWidget(self.btn_load)
        
        self.btn_calc = QPushButton("⚡ Tính Phần Mới")
        self.btn_calc.setObjectName("btn_blue")
        self.btn_calc.setStyleSheet("QPushButton { background-color: #1976d2; color: white; font-weight: bold; padding: 4px 12px; border-radius: 4px; } QPushButton:hover { background-color: #1565c0; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
        self.btn_calc.clicked.connect(self.calculate_parts)
        row_status.addWidget(self.btn_calc)

        self.btn_send_to_edit = QPushButton("🚀 Truyền Sang Edit Video")
        self.btn_send_to_edit.setStyleSheet("QPushButton { background-color: #7c3aed; color: white; font-weight: bold; padding: 4px 12px; border-radius: 4px; } QPushButton:hover { background-color: #6d28d9; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
        self.btn_send_to_edit.setEnabled(False)
        self.btn_send_to_edit.setToolTip("Gửi Kế Hoạch Ảo và thời lượng các phần sang Tool Edit Video để cắt video Gameplay")
        self.btn_send_to_edit.clicked.connect(self.send_blueprint_to_edit_tool)
        row_status.addWidget(self.btn_send_to_edit)
        ll_config.addLayout(row_status)
        
        step23_layout.addWidget(gb_logic_config, stretch=1)
        
        # NỬA PHẢI: BƯỚC 3: HARDWARE
        gb_hw = QGroupBox("Bước 3: Ép Xung Phần Cứng")
        hl = QVBoxLayout(gb_hw)
        hl.setContentsMargins(10, 8, 10, 8)
        hl.setSpacing(6)
        
        # Row 0: Sliders CPU & RAM song song
        row_hw_sliders = QHBoxLayout()
        row_hw_sliders.setSpacing(8)
        
        row_hw_sliders.addWidget(QLabel("CPU:"))
        self.slider_cpu = QSlider(Qt.Orientation.Horizontal)
        max_cpu = multiprocessing.cpu_count()
        self.slider_cpu.setRange(1, max_cpu)
        self.slider_cpu.setValue(8 if max_cpu >= 8 else max_cpu)
        self.lbl_cpu = QLabel(f"{self.slider_cpu.value()}/{max_cpu} lõi")
        self.lbl_cpu.setFixedWidth(65)
        self.slider_cpu.valueChanged.connect(lambda v: self.lbl_cpu.setText(f"{v}/{max_cpu} lõi"))
        row_hw_sliders.addWidget(self.slider_cpu, stretch=1)
        row_hw_sliders.addWidget(self.lbl_cpu)
        
        row_hw_sliders.addSpacing(12)
        
        row_hw_sliders.addWidget(QLabel("RAM:"))
        self.slider_ram = QSlider(Qt.Orientation.Horizontal)
        sys_ram_gb = int(psutil.virtual_memory().total / (1024**3))
        self.slider_ram.setRange(2, sys_ram_gb)
        self.slider_ram.setValue(min(20, sys_ram_gb))
        self.lbl_ram = QLabel(f"{self.slider_ram.value()} GB")
        self.lbl_ram.setFixedWidth(55)
        self.slider_ram.valueChanged.connect(lambda v: self.lbl_ram.setText(f"{v} GB"))
        row_hw_sliders.addWidget(self.slider_ram, stretch=1)
        row_hw_sliders.addWidget(self.lbl_ram)
        hl.addLayout(row_hw_sliders)
        
        # Row 1: Luồng song song & Phân luồng
        row_threads = QHBoxLayout()
        row_threads.setSpacing(6)
        row_threads.addWidget(QLabel("Luồng chạy:"))
        self.slider_jobs = QSlider(Qt.Orientation.Horizontal)
        self.slider_jobs.setRange(1, 16)
        self.slider_jobs.setValue(2)
        self.lbl_jobs = QLabel("2 luồng")
        self.lbl_jobs.setFixedWidth(60)
        self.slider_jobs.valueChanged.connect(self.on_slider_jobs_changed)
        row_threads.addWidget(self.slider_jobs, stretch=1)
        row_threads.addWidget(self.lbl_jobs)
        
        row_threads.addSpacing(8)
        
        row_threads.addWidget(QLabel("CPU:"))
        self.spin_cpu_th = QSpinBox()
        self.spin_cpu_th.setRange(0, 16)
        self.spin_cpu_th.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_cpu_th.setFixedWidth(52)
        self.spin_cpu_th.valueChanged.connect(self.on_manual_thread_changed)
        row_threads.addWidget(self.spin_cpu_th)
        
        if self.detected_gpus.get('nvenc'):
            row_threads.addWidget(QLabel("NVENC:"))
            self.spin_nvenc_th = QSpinBox()
            self.spin_nvenc_th.setRange(0, 8)
            self.spin_nvenc_th.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.spin_nvenc_th.setFixedWidth(52)
            self.spin_nvenc_th.valueChanged.connect(self.on_manual_thread_changed)
            row_threads.addWidget(self.spin_nvenc_th)
        else:
            self.spin_nvenc_th = None
            
        if self.detected_gpus.get('qsv'):
            row_threads.addWidget(QLabel("QSV:"))
            self.spin_qsv_th = QSpinBox()
            self.spin_qsv_th.setRange(0, 6)
            self.spin_qsv_th.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.spin_qsv_th.setFixedWidth(52)
            self.spin_qsv_th.valueChanged.connect(self.on_manual_thread_changed)
            row_threads.addWidget(self.spin_qsv_th)
        else:
            self.spin_qsv_th = None
            
        if self.detected_gpus.get('amf'):
            row_threads.addWidget(QLabel("AMF:"))
            self.spin_amf_th = QSpinBox()
            self.spin_amf_th.setRange(0, 4)
            self.spin_amf_th.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.spin_amf_th.setFixedWidth(52)
            self.spin_amf_th.valueChanged.connect(self.on_manual_thread_changed)
            row_threads.addWidget(self.spin_amf_th)
        else:
            self.spin_amf_th = None
            
        row_threads.addSpacing(6)
        self.btn_benchmark = QPushButton("🔥 Đo Tốc Độ")
        self.btn_benchmark.setStyleSheet("background-color: #ff9800; color: white; font-weight: bold; padding: 4px 10px; border-radius: 4px;")
        self.btn_benchmark.setMinimumWidth(95)
        self.btn_benchmark.clicked.connect(self.on_benchmark_clicked)
        row_threads.addWidget(self.btn_benchmark)
        hl.addLayout(row_threads)
        
        # Row 2: Chế độ Render, Tăng tốc GPU & Giới hạn RAM
        row_mode = QHBoxLayout()
        row_mode.setSpacing(8)
        row_mode.addWidget(QLabel("Chế độ:"))
        self.combo_mode = QComboBox()
        self.combo_mode.addItems([
            "Chế độ 1: SDR làm từng Phần một (Đa GPU: NVENC + QSV + CPU)", 
            "Chế độ 2: SDR làm từng Phần một (Chỉ NVENC + CPU)",
            "Chế độ 3: Gộp Toàn Bộ, làm Nhiều Phần cùng lúc (Đa GPU)"
        ])
        self.combo_mode.currentIndexChanged.connect(self.on_mode_changed)
        row_mode.addWidget(self.combo_mode, stretch=1)
        
        row_mode.addSpacing(8)
        row_mode.addWidget(QLabel("GPU:"))
        if self.detected_gpus.get('nvenc'):
            self.chk_nvenc = QCheckBox("NVIDIA")
            self.chk_nvenc.setChecked(True)
            self.chk_nvenc.stateChanged.connect(self.on_gpu_toggled)
            row_mode.addWidget(self.chk_nvenc)
        else:
            self.chk_nvenc = None
            
        if self.detected_gpus.get('qsv'):
            self.chk_qsv = QCheckBox("Intel")
            self.chk_qsv.setChecked(True)
            self.chk_qsv.stateChanged.connect(self.on_gpu_toggled)
            row_mode.addWidget(self.chk_qsv)
        else:
            self.chk_qsv = None
            
        if self.detected_gpus.get('amf'):
            self.chk_amf = QCheckBox("AMD")
            self.chk_amf.setChecked(True)
            self.chk_amf.stateChanged.connect(self.on_gpu_toggled)
            row_mode.addWidget(self.chk_amf)
        else:
            self.chk_amf = None
            
        row_mode.addSpacing(8)
        self.chk_limit_parts = QCheckBox("Giới hạn:")
        self.chk_limit_parts.setChecked(True)
        self.chk_limit_parts.setStyleSheet("color: #4caf50; font-weight: bold;")
        self.spin_limit_parts = QSpinBox()
        self.spin_limit_parts.setRange(0, 100)
        self.spin_limit_parts.setToolTip("Nhập 0: Tắt giới hạn (thả ga theo luồng, liên tục lấy segment giữa các phần)\nNhập 1: Render duy nhất 1 phần đến khi xong hẳn mới chuyển phần khác\nNhập > 1: Giới hạn tối đa N phần chạy song song")
        self.spin_limit_parts.setValue(1)
        self.spin_limit_parts.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_limit_parts.setFixedWidth(52)
        self.spin_limit_parts.setEnabled(True)
        self.chk_limit_parts.stateChanged.connect(lambda state: self.spin_limit_parts.setEnabled(self.chk_limit_parts.isChecked()))
        row_mode.addWidget(self.chk_limit_parts)
        row_mode.addWidget(self.spin_limit_parts)
        row_mode.addWidget(QLabel("Phần"))
        hl.addLayout(row_mode)
        
        step23_layout.addWidget(gb_hw, stretch=1)
        left_layout.addLayout(step23_layout)
        
        # ==========================================
        # TẦNG GIỮA: KẾ HOẠCH ẢO & HÀNG ĐỢI RENDER
        # ==========================================
        middle_layout = QHBoxLayout()
        middle_layout.setSpacing(8)

        # Kế Hoạch Ảo (Kết Quả Tính Toán)
        self.gb_logic_result = QGroupBox("Kế Hoạch Ảo (Kết Quả Tính Toán)")
        self.gb_logic_result.setMinimumHeight(110)
        ll_result = QVBoxLayout(self.gb_logic_result)
        ll_result.setContentsMargins(8, 8, 8, 8)
        self.txt_parts = QTextEdit()
        self.txt_parts.setReadOnly(True)
        self.txt_parts.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        ll_result.addWidget(self.txt_parts)
        middle_layout.addWidget(self.gb_logic_result, stretch=6)

        # Hàng Đợi Render (Treo Máy)
        self.gb_queue = QGroupBox("Hàng Đợi Render (Treo Máy)")
        self.gb_queue.setMinimumHeight(110)
        ql_layout = QVBoxLayout(self.gb_queue)
        ql_layout.setContentsMargins(6, 4, 6, 4)
        ql_layout.setSpacing(4)
        
        queue_header_layout = QHBoxLayout()
        queue_header_layout.addWidget(QLabel("Danh sách chờ:"))
        queue_header_layout.addStretch()
        self.lbl_queue_info = QLabel("Tổng: 0h | ~ 0 GB")
        self.lbl_queue_info.setStyleSheet("color: #00bcd4; font-weight: bold; padding: 2px 8px; background-color: #222; border: 1px solid #444; border-radius: 3px;")
        queue_header_layout.addWidget(self.lbl_queue_info)
        ql_layout.addLayout(queue_header_layout)

        self.list_queue = QListWidget()
        self.list_queue.setMinimumHeight(90)
        self.list_queue.setStyleSheet("background-color: #1a1a1a; color: #4caf50; border: 1px solid #444; border-radius: 4px;")
        self.list_queue.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list_queue.customContextMenuRequested.connect(self.show_queue_context_menu)
        ql_layout.addWidget(self.list_queue, stretch=1)
        middle_layout.addWidget(self.gb_queue, stretch=4)
        
        left_layout.addLayout(middle_layout, stretch=1)

        # ==========================================
        # BƯỚC 4: RENDER & LOG (100% BỀ RỘNG ĐÁY)
        # ==========================================
        gb_progress = QGroupBox("Tiến Độ Xuất • Nhật Ký Log FFmpeg")
        gb_progress.setMinimumHeight(300)
        pl_layout = QVBoxLayout(gb_progress)
        pl_layout.setContentsMargins(8, 6, 8, 6)
        pl_layout.setSpacing(5)
        
        row_prog = QHBoxLayout()
        row_prog.setSpacing(8)
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(22)
        self.progress_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row_prog.addWidget(self.progress_bar, stretch=1)
        
        self.lbl_eta = QLabel("ETA: --:--")
        self.lbl_eta.setFixedHeight(22)
        self.lbl_eta.setStyleSheet("font-weight: bold; color: #ffeb3b; padding: 2px 8px; background-color: #1a1a1c; border: 1px solid #38383a; border-radius: 3px;")
        row_prog.addWidget(self.lbl_eta)
        pl_layout.addLayout(row_prog)
        
        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.document().setMaximumBlockCount(2000)
        pl_layout.addWidget(self.txt_log, stretch=1)
        
        left_layout.addWidget(gb_progress, stretch=2)
        
        # ==========================================
        # DÀN NÚT ĐIỀU KHIỂN DƯỚI ĐÁY
        # ==========================================
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        
        self.btn_add_queue = QPushButton("➕ THÊM VÀO HÀNG ĐỢI")
        self.btn_add_queue.setObjectName("btn_blue")
        self.btn_add_queue.setFixedHeight(34)
        self.btn_add_queue.setStyleSheet("QPushButton { background-color: #1976d2; color: white; font-weight: bold; border-radius: 4px; padding: 4px 12px; } QPushButton:hover { background-color: #1565c0; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
        self.btn_add_queue.clicked.connect(self.add_to_queue)
        
        self.btn_render = QPushButton("▶ RENDER PHẦN Ở TRÊN")
        self.btn_render.setFixedHeight(34)
        self.btn_render.setStyleSheet("QPushButton { background-color: #2e7d32; color: white; font-weight: bold; border-radius: 4px; padding: 4px 12px; } QPushButton:hover { background-color: #388e3c; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
        self.btn_render.clicked.connect(self.on_render_btn_clicked)
        
        self.btn_pause = QPushButton("⏸ TẠM DỪNG")
        self.btn_pause.setObjectName("btn_warning")
        self.btn_pause.setFixedHeight(34)
        self.btn_pause.setStyleSheet("QPushButton { background-color: #f57c00; color: white; font-weight: bold; border-radius: 4px; padding: 4px 12px; } QPushButton:hover { background-color: #fb8c00; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
        self.btn_pause.setEnabled(False)
        self.btn_pause.clicked.connect(self.toggle_pause)
        
        self.btn_cancel = QPushButton("⏹ HỦY ĐANG CHẠY")
        self.btn_cancel.setObjectName("btn_danger")
        self.btn_cancel.setFixedHeight(34)
        self.btn_cancel.setStyleSheet("QPushButton { background-color: #c62828; color: white; font-weight: bold; border-radius: 4px; padding: 4px 12px; } QPushButton:hover { background-color: #d32f2f; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel_render)

        self.btn_toggle_queue = QPushButton("📋 Ẩn/Hiện Hàng Đợi")
        self.btn_toggle_queue.setCheckable(True)
        self.btn_toggle_queue.setChecked(True)
        self.btn_toggle_queue.setFixedHeight(34)
        self.btn_toggle_queue.setStyleSheet("QPushButton { background-color: #283593; color: white; font-weight: bold; border: 1px solid #3949ab; border-radius: 4px; padding: 4px 10px; } QPushButton:hover { background-color: #303f9f; } QPushButton:checked { background-color: #1a237e; border-color: #3f51b5; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
        self.btn_toggle_queue.setToolTip("Bật/Tắt hiển thị danh sách Hàng Đợi Render để mở rộng Kế Hoạch Ảo.")
        self.btn_toggle_queue.clicked.connect(self.toggle_queue_panel)
        
        self.btn_toggle_preview = QPushButton("👁️ Ẩn/Hiện Preview")
        self.btn_toggle_preview.setCheckable(True)
        self.btn_toggle_preview.setChecked(False)
        self.btn_toggle_preview.setFixedHeight(34)
        self.btn_toggle_preview.setStyleSheet("QPushButton { background-color: #37474f; color: #b0bec5; font-weight: bold; border: 1px solid #546e7a; border-radius: 4px; padding: 4px 10px; } QPushButton:hover { background-color: #455a64; color: white; } QPushButton:checked { background-color: #00838f; color: white; border-color: #00acc1; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
        self.btn_toggle_preview.setToolTip("Bật/Tắt khung xem trước video. Mặc định ẩn để tối ưu diện tích và hiệu năng.")
        self.btn_toggle_preview.clicked.connect(self.toggle_preview_panel)
        
        self.btn_speed_tool = QPushButton("⏩ TĂNG TỐC VIDEO")
        self.btn_speed_tool.setFixedHeight(34)
        self.btn_speed_tool.setStyleSheet("QPushButton { background-color: #7b1fa2; color: white; font-weight: bold; border-radius: 4px; padding: 4px 12px; } QPushButton:hover { background-color: #8e24aa; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
        self.btn_speed_tool.clicked.connect(self.open_speed_tool)
        
        btn_row.addWidget(self.btn_add_queue, stretch=2)
        btn_row.addWidget(self.btn_render, stretch=2)
        btn_row.addWidget(self.btn_pause, stretch=1)
        btn_row.addWidget(self.btn_cancel, stretch=1)
        btn_row.addWidget(self.btn_toggle_queue, stretch=1)
        btn_row.addWidget(self.btn_toggle_preview, stretch=1)
        btn_row.addWidget(self.btn_speed_tool, stretch=1)
        
        left_layout.addLayout(btn_row)
        
        # ==========================================
        # PANEL PHẢI: VIDEO PREVIEW
        # ==========================================
        self.right_panel = QWidget()
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        gb_preview = QGroupBox("Xem Trước Nhanh (Preview)")
        pl = QVBoxLayout(gb_preview)
        
        # ComboBox chọn Phần để xem trước
        row_pcombo = QHBoxLayout()
        row_pcombo.addWidget(QLabel("Chọn Phần Preview:"))
        self.combo_preview = QComboBox()
        self.combo_preview.currentIndexChanged.connect(self.on_preview_part_changed)
        row_pcombo.addWidget(self.combo_preview, stretch=1)
        self.lbl_preview_status = QLabel("")
        self.lbl_preview_status.setStyleSheet("color: #ff9800;")
        row_pcombo.addWidget(self.lbl_preview_status)
        
        self.btn_clear_preview = QPushButton("🗑 Xóa Dữ Liệu")
        self.btn_clear_preview.clicked.connect(self.clear_preview)
        row_pcombo.addWidget(self.btn_clear_preview)
        
        pl.addLayout(row_pcombo)
        
        # Màn hình Video (Hỗ trợ Intro + Nền)
        self.video_stack = QStackedWidget()
        
        self.video_widget_intro = QVideoWidget()
        self.video_widget_intro.setStyleSheet("background-color: #000; border: 1px solid #555;")
        
        self.video_widget_bg = QVideoWidget()
        self.video_widget_bg.setStyleSheet("background-color: #000; border: 1px solid #555;")
        
        self.video_stack.addWidget(self.video_widget_intro)
        self.video_stack.addWidget(self.video_widget_bg)
        pl.addWidget(self.video_stack, stretch=1)
        
        # Thanh Timeline & Nút Play
        row_timeline = QHBoxLayout()
        
        self.btn_rewind = QPushButton("⏪ -10s")
        self.btn_rewind.setFixedWidth(60)
        self.btn_rewind.clicked.connect(lambda: self.seek_preview(-10000))
        row_timeline.addWidget(self.btn_rewind)
        
        self.btn_play_preview = QPushButton("▶")
        self.btn_play_preview.setFixedWidth(50)
        self.btn_play_preview.clicked.connect(self.toggle_preview_play)
        row_timeline.addWidget(self.btn_play_preview)
        
        self.btn_forward = QPushButton("⏩ +10s")
        self.btn_forward.setFixedWidth(60)
        self.btn_forward.clicked.connect(lambda: self.seek_preview(10000))
        row_timeline.addWidget(self.btn_forward)
        
        self.timeline_slider = QSlider(Qt.Orientation.Horizontal)
        self.timeline_slider.setRange(0, 0)
        self.timeline_slider.sliderMoved.connect(self.on_timeline_scrub)
        row_timeline.addWidget(self.timeline_slider)
        
        self.lbl_timeline = QLabel("00:00 / 00:00")
        row_timeline.addWidget(self.lbl_timeline)
        pl.addLayout(row_timeline)
        
        lbl_preview_bg_note = QLabel("💡 Chuẩn nền tối ưu (5-3-2-2): 480P: 5p (854x480) • 720P: 3p (1280x720) • 900P: 2p (1600x900) • 1080P: 2p (1920x1080) @ 24fps")
        lbl_preview_bg_note.setStyleSheet("color: #81c784; font-size: 11px; font-style: italic; padding: 4px 0;")
        pl.addWidget(lbl_preview_bg_note)
        
        right_layout.addWidget(gb_preview)
        
        # Lắp 2 Panel vào Splitter
        self.splitter.addWidget(left_panel)
        self.splitter.addWidget(self.right_panel)
        self.right_panel.hide() # Mặc định ẩn Preview khi mở tool
        self.splitter.setSizes([1300, 0]) # Dành toàn bộ diện tích cho bảng điều khiển
        main_layout.addWidget(self.splitter)
        
        # Internal State
        self.audio_files = []
        self.detected_audio_bitrate = None
        self.detected_audio_info = ""
        self.intro_path = ""
        self.bg_videos = []
        self.calculated_parts = []
        self.worker = None
        self.preview_worker = None
        self.folder_name = "AudioBook"
        self.render_logs = {}
        
        # Multimedia Players
        self.audio_player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.audio_player.setAudioOutput(self.audio_output)
        self.audio_player.positionChanged.connect(self.update_timeline_pos)
        self.audio_player.durationChanged.connect(self.update_timeline_duration)
        
        self.video_player_intro = QMediaPlayer()
        self.video_audio_output_intro = QAudioOutput()
        self.video_audio_output_intro.setVolume(0.0) # Tắt âm thanh video intro
        self.video_player_intro.setAudioOutput(self.video_audio_output_intro)
        self.video_player_intro.setVideoOutput(self.video_widget_intro)
        
        self.video_player_bg = QMediaPlayer()
        self.video_audio_output_bg = QAudioOutput()
        self.video_audio_output_bg.setVolume(0.0) # Tắt âm thanh video nền
        self.video_player_bg.setAudioOutput(self.video_audio_output_bg)
        self.video_player_bg.setVideoOutput(self.video_widget_bg)
        self.video_player_bg.setLoops(-1) # Lặp vô hạn Video nền
        
        self.thread_configs = {}
        self.load_settings()
        self.on_mode_changed(self.combo_mode.currentIndex())
        self.load_initial_settings()
        self.update_queue_ui()

    def open_speed_tool(self):
        dialog = SpeedVideoDialog(self)
        dialog.exec()

    def load_initial_settings(self):
        from PyQt6.QtCore import QSettings
        settings = QSettings("AudioYT", "RenderUI")
        last_master = settings.value("last_master_dir", "")
        if last_master:
            self.master_dir_input.setText(last_master)
            # load_subfolders is triggered by textChanged automatically

        # Khôi phục hàng đợi render từ lần làm việc trước (giống load_session của local_youtube_tool)
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(200, self._try_restore_render_queue)

    def _try_restore_render_queue(self):
        """Hỏi người dùng có muốn tải lại hàng đợi render từ phiên trước không."""
        settings_file = self.get_settings_file()
        if not os.path.exists(settings_file):
            return
        try:
            with open(settings_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            saved_queue = data.get("render_queue", [])
            if not saved_queue:
                return

            # Xác thực dữ liệu: loại bỏ task nào bị thiếu file
            valid_queue = self._deserialize_render_queue(saved_queue)
            if not valid_queue:
                return

            # Tính tổng thông tin để hiển thị
            total_parts = sum(len(t.get('parts_to_render', [])) for t in valid_queue)
            novel_names = [t.get('novel_name', '?') for t in valid_queue]
            names_str = ", ".join(novel_names[:3])
            if len(novel_names) > 3:
                names_str += f" và {len(novel_names) - 3} truyện khác"

            msg = (f"Phát hiện hàng đợi render từ lần làm việc trước:\n"
                   f"• {len(valid_queue)} truyện ({names_str})\n"
                   f"• Tổng cộng {total_parts} phần chờ render\n\n"
                   f"Bạn có muốn tải lại hàng đợi để render tiếp không?")

            if QMessageBox.question(self, "Phục hồi Hàng Đợi", msg) == QMessageBox.StandardButton.Yes:
                self.render_queue = valid_queue
                self.list_queue.clear()
                for task in self.render_queue:
                    total_dur = sum(p.get('time', 0) for p in task.get('parts_to_render', []))
                    try:
                        bitrate_kbps = int(task.get('settings', {}).get('bitrate', '10000k').replace('k', ''))
                    except:
                        bitrate_kbps = 10000
                    est_size_gb = (total_dur * bitrate_kbps) / 8192 / 1024
                    ui_s = task.get('ui_settings', {})
                    res_text = ui_s.get('res', '1080P')
                    genre_str = task.get('settings', {}).get('genre', '')
                    genre_tag = f"[{genre_str}] " if genre_str else ""
                    item_text = f"{genre_tag}[{task.get('novel_name', '?')}] {len(task.get('parts_to_render', []))} Phần | Dài {total_dur/3600:.1f}h | {res_text} | Ước tính: ~{est_size_gb:.2f} GB"
                    self.list_queue.addItem(item_text)
                self.update_queue_ui()
                self.txt_log.append(f"🔄 Đã khôi phục {len(self.render_queue)} truyện ({total_parts} phần) từ lần làm việc trước.")
        except Exception as e:
            print(f"Lỗi khi khôi phục hàng đợi: {e}")

    def on_gpu_toggled(self, _):
        self.spin_nvenc_th.setEnabled(self.chk_nvenc.isChecked())
        self.spin_qsv_th.setEnabled(self.chk_qsv.isChecked())
        self.update_mode3_slider()
        if not getattr(self, '_is_updating_threads', False):
            self.auto_distribute_threads(self.slider_jobs.value())

    def on_mode_changed(self, idx):
        self._is_updating_threads = True
        if idx == 0:
            if self.chk_nvenc: self.chk_nvenc.setChecked(True); self.chk_nvenc.setEnabled(False)
            if self.chk_qsv: self.chk_qsv.setChecked(True); self.chk_qsv.setEnabled(False)
            if hasattr(self, 'chk_amf') and self.chk_amf: self.chk_amf.setChecked(True); self.chk_amf.setEnabled(False)
        elif idx == 1:
            if self.chk_nvenc: self.chk_nvenc.setChecked(True); self.chk_nvenc.setEnabled(False)
            if self.chk_qsv: self.chk_qsv.setChecked(False); self.chk_qsv.setEnabled(False)
            if hasattr(self, 'chk_amf') and self.chk_amf: self.chk_amf.setChecked(False); self.chk_amf.setEnabled(False)
        elif idx == 2:
            if self.chk_nvenc: self.chk_nvenc.setEnabled(True)
            if self.chk_qsv: self.chk_qsv.setEnabled(True)
            if hasattr(self, 'chk_amf') and self.chk_amf: self.chk_amf.setEnabled(True)
            self.update_mode3_slider()
            
        self._is_updating_threads = False
        
        idx_str = str(idx)
        if idx_str in self.thread_configs:
            cfg = self.thread_configs[idx_str]
            self._is_updating_threads = True
            if self.spin_cpu_th: self.spin_cpu_th.setValue(cfg.get("cpu", 1))
            if self.spin_nvenc_th: self.spin_nvenc_th.setValue(cfg.get("nvenc", 0))
            if self.spin_qsv_th: self.spin_qsv_th.setValue(cfg.get("qsv", 0))
            if hasattr(self, 'spin_amf_th') and self.spin_amf_th: self.spin_amf_th.setValue(cfg.get("amf", 0))
            self._is_updating_threads = False
            self.on_manual_thread_changed(None)
        else:
            self.auto_distribute_threads(self.slider_jobs.value())

    def on_slider_jobs_changed(self, value):
        self.lbl_jobs.setText(f"{value} luồng")
        self.auto_distribute_threads(value)
        
    def on_manual_thread_changed(self, _):
        if getattr(self, '_is_updating_threads', False): return
        
        self._is_updating_threads = True
        total = self.spin_cpu_th.value()
        if self.spin_nvenc_th: total += self.spin_nvenc_th.value()
        if self.spin_qsv_th: total += self.spin_qsv_th.value()
        if hasattr(self, 'spin_amf_th') and self.spin_amf_th: total += self.spin_amf_th.value()
        
        if total == 0:
            self.spin_cpu_th.setValue(1)
            total = 1
            
        if total > 16:
            self.slider_jobs.setRange(1, total)
        else:
            self.slider_jobs.setRange(1, 16)
            
        self.slider_jobs.setValue(total)
        self.lbl_jobs.setText(f"{total} luồng")
        
        idx_str = str(self.combo_mode.currentIndex())
        self.thread_configs[idx_str] = {
            "cpu": self.spin_cpu_th.value(),
            "nvenc": self.spin_nvenc_th.value() if self.spin_nvenc_th else 0,
            "qsv": self.spin_qsv_th.value() if self.spin_qsv_th else 0,
            "amf": self.spin_amf_th.value() if hasattr(self, 'spin_amf_th') and self.spin_amf_th else 0
        }
        
        self._is_updating_threads = False

    def auto_distribute_threads(self, total_jobs):
        if getattr(self, '_is_updating_threads', False): return
        
        self._is_updating_threads = True
        c = 0; n = 0; q = 0; a = 0
        mode = self.combo_mode.currentIndex()
        use_nvenc = self.chk_nvenc and self.chk_nvenc.isChecked()
        use_qsv = self.chk_qsv and self.chk_qsv.isChecked()
        use_amf = hasattr(self, 'chk_amf') and self.chk_amf and self.chk_amf.isChecked()
        
        if self.detected_gpus.get('none'):
            c = total_jobs
        elif mode == 1:
            for i in range(total_jobs):
                if i % 2 == 0 and use_nvenc: n += 1
                else: c += 1
        elif mode == 0:
            rem = total_jobs
            if use_nvenc and use_qsv:
                # Phân bổ tối ưu khi có cả NVIDIA (NVENC) và Intel iGPU (QSV) và Intel CPU trợ lực:
                n = min(8, max(1, int(round(rem * 0.5))))
                rem -= n
                q = min(4, max(1, int(round(rem * 0.5)))) if rem > 1 else rem
                rem -= q
                c = rem
            elif use_nvenc: 
                n = min(8, max(1, rem // 2))
                rem -= n
                c = rem
            elif use_qsv:
                q = min(4, max(1, rem // 2))
                rem -= q
                c = rem
            else:
                c = rem
        elif mode == 2:
            rem = total_jobs
            if use_nvenc and use_qsv:
                n = min(8, max(1, int(round(rem * 0.5))))
                rem -= n
                q = min(4, max(1, int(round(rem * 0.5)))) if rem > 1 else rem
                rem -= q
                c = rem
            elif use_nvenc:
                n = min(8, max(1, rem // 2))
                rem -= n
                c = rem
            elif use_qsv:
                q = min(4, max(1, rem // 2))
                rem -= q
                c = rem
            else:
                c = rem
            
        self.spin_cpu_th.setValue(c)
        if self.spin_nvenc_th: self.spin_nvenc_th.setValue(n)
        if self.spin_qsv_th: self.spin_qsv_th.setValue(q)
        if hasattr(self, 'spin_amf_th') and self.spin_amf_th: self.spin_amf_th.setValue(a)
        
        idx_str = str(self.combo_mode.currentIndex())
        self.thread_configs[idx_str] = {
            "cpu": c,
            "nvenc": n,
            "qsv": q,
            "amf": a
        }
        
        self._is_updating_threads = False

    def update_mode3_slider(self, *args):
        if self.combo_mode.currentIndex() != 2: return
        max_jobs = 16 # CPU allowed
        
        self.slider_jobs.setRange(1, max_jobs)
        self.lbl_jobs.setText(f"{self.slider_jobs.value()} luồng")

    def get_settings_file(self):
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "caidataudio", "audioYT_settings.json")

    def load_settings(self):
        settings_file = self.get_settings_file()
        if os.path.exists(settings_file):
            try:
                with open(settings_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    
                # Không tự động load source_dir để tránh render nhầm thư mục cũ
                    
                if "max_files" in data:
                    self.spin_files.setValue(data["max_files"])
                if "max_time_hours" in data:
                    self.spin_max_time.setValue(data["max_time_hours"])
                if "cpu" in data:
                    self.slider_cpu.setValue(data["cpu"])
                if "ram" in data:
                    self.slider_ram.setValue(data["ram"])
                if "jobs" in data:
                    self.slider_jobs.setValue(data["jobs"])
                
                self.thread_configs = data.get("thread_configs", {})
                if "render_mode" in data:
                    self.combo_mode.setCurrentIndex(data["render_mode"])
                    
                if "gpu_nvenc" in data:
                    self.chk_nvenc.setChecked(data["gpu_nvenc"])
                elif "gpu" in data: # backward compat
                    self.chk_nvenc.setChecked(data["gpu"])
                    
                if "gpu_qsv" in data:
                    self.chk_qsv.setChecked(data["gpu_qsv"])
                elif "gpu" in data: # backward compat
                    self.chk_qsv.setChecked(data["gpu"])
                    
                if "limit_active_parts" in data:
                    self.chk_limit_parts.setChecked(data["limit_active_parts"])
                else:
                    self.chk_limit_parts.setChecked(True)
                if "max_active_parts" in data:
                    self.spin_limit_parts.setValue(data["max_active_parts"])
                else:
                    self.spin_limit_parts.setValue(1)
                    
                self.last_export_dir = data.get("export_dir", "")
                self.last_export_res = data.get("export_res", "1080P")
                self.last_export_bitrate = data.get("export_bitrate", "Khuyến nghị (Recommended)")
                self.last_export_bitrate_kbps = data.get("export_bitrate_kbps", 0)
                self.last_export_audio_bitrate = data.get("export_audio_bitrate", "320 kbps (Tối đa / Phòng thu - Khuyên dùng)")
                self.last_export_codec = data.get("export_codec", "H.264 (NVENC)")
                self.last_export_fmt = data.get("export_fmt", "MP4")
                self.last_export_genre = data.get("export_genre", "")
                self.last_export_part_label = data.get("export_part_label", "Phần")
                self.last_export_bracket_style = data.get("export_bracket_style", "none")
                self.last_export_separator = data.get("export_separator", " - ")
                self.last_export_include_genre = data.get("export_include_genre", False)
            except Exception as e:
                print(f"Error loading settings: {e}")
        else:
            self.last_export_dir = ""
            self.last_export_res = "1080P"
            self.last_export_bitrate = "Khuyến nghị (Recommended)"
            self.last_export_bitrate_kbps = 0
            self.last_export_audio_bitrate = "320 kbps (Tối đa / Phòng thu - Khuyên dùng)"
            self.last_export_codec = "H.264 (NVENC)"
            self.last_export_fmt = "MP4"

    def save_settings(self):
        settings_file = self.get_settings_file()
        data = {
            "max_files": self.spin_files.value(),
            "max_time_hours": self.spin_max_time.value(),
            "cpu": self.slider_cpu.value(),
            "ram": self.slider_ram.value(),
            "jobs": self.slider_jobs.value(),
            "limit_active_parts": self.chk_limit_parts.isChecked(),
            "max_active_parts": self.spin_limit_parts.value(),
            "gpu_nvenc": self.chk_nvenc.isChecked(),
            "gpu_qsv": self.chk_qsv.isChecked(),
            "export_dir": getattr(self, 'last_export_dir', ""),
            "export_res": getattr(self, 'last_export_res', "1080P"),
            "export_bitrate": getattr(self, 'last_export_bitrate', "Khuyến nghị (Recommended)"),
            "export_bitrate_kbps": getattr(self, 'last_export_bitrate_kbps', 0),
            "export_audio_bitrate": getattr(self, 'last_export_audio_bitrate', "320 kbps (Tối đa / Phòng thu - Khuyên dùng)"),
            "export_codec": getattr(self, 'last_export_codec', "H.264 (NVENC)"),
            "export_fmt": getattr(self, 'last_export_fmt', "MP4"),
            "export_genre": getattr(self, 'last_export_genre', ""),
            "export_part_label": getattr(self, 'last_export_part_label', "Phần"),
            "export_bracket_style": getattr(self, 'last_export_bracket_style', "none"),
            "export_separator": getattr(self, 'last_export_separator', " - "),
            "export_include_genre": getattr(self, 'last_export_include_genre', False),
            "thread_configs": getattr(self, 'thread_configs', {}),
            "render_mode": self.combo_mode.currentIndex(),
            "render_queue": self._serialize_render_queue()
        }
        try:
            with open(settings_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def _serialize_one_task(self, task):
        """Chuyển 1 task thành dict JSON-safe."""
        return {
            "novel_name": task.get('novel_name', ''),
            "source_dir": task.get('source_dir', ''),
            "intro_path": task.get('intro_path', ''),
            "settings": task.get('settings', {}),
            "ui_settings": task.get('ui_settings', {}),
            "cpu_val": task.get('cpu_val', 1),
            "nvenc_val": task.get('nvenc_val', 0),
            "qsv_val": task.get('qsv_val', 0),
            "amf_val": task.get('amf_val', 0),
            "mode": task.get('mode', 0),
            "cpu_cores": task.get('cpu_cores', 8),
            "ram_gb": task.get('ram_gb', 20),
            "limit_active_parts": task.get('limit_active_parts', True),
            "max_active_parts": task.get('max_active_parts', 1),
            "parts_to_render": [
                {
                    "part_num": p.get('part_num', 0),
                    "files": p.get('files', []),
                    "bg_path": p.get('bg_path', ''),
                    "time": p.get('time', 0),
                    "file_durations": p.get('file_durations', {})
                } for p in task.get('parts_to_render', [])
            ]
        }

    def _serialize_render_queue(self):
        """Chuyển render_queue thành dạng JSON-safe để lưu xuống ổ cứng.
        Bao gồm cả task đang render dở (nếu có) ở đầu danh sách."""
        serialized = []
        # Lưu task đang render dở vào đầu danh sách để khôi phục khi thoát giữa chừng
        if self._current_render_task:
            try:
                serialized.append(self._serialize_one_task(self._current_render_task))
            except Exception as e:
                print(f"Lỗi khi serialize task đang render: {e}")
        for task in self.render_queue:
            try:
                serialized.append(self._serialize_one_task(task))
            except Exception as e:
                print(f"Lỗi khi serialize task: {e}")
        return serialized

    def _deserialize_render_queue(self, data_list):
        """Khôi phục render_queue từ dữ liệu JSON, loại bỏ task nào thiếu file."""
        restored = []
        for task_data in data_list:
            try:
                source_dir = task_data.get('source_dir', '')
                if not os.path.exists(source_dir):
                    continue

                # Chuẩn bị danh sách Video Nền từ thư mục gốc để sửa bg_path nếu cần
                v_dir = os.path.join(source_dir, "Videonen")
                available_bg_videos = []
                if os.path.exists(v_dir):
                    import re as _re
                    bg_list = []
                    for fname in os.listdir(v_dir):
                        if fname.lower().endswith(".mp4") and not fname.lower().endswith("intro.mp4"):
                            name_only = os.path.splitext(fname)[0]
                            numbers = _re.findall(r'\d+', name_only)
                            if numbers and int(numbers[-1]) == 0:
                                continue  # Đây là file Intro
                            bg_list.append(fname)
                    def _bg_sort_key(filename):
                        name_only = os.path.splitext(filename)[0]
                        numbers = _re.findall(r'\d+', name_only)
                        return int(numbers[-1]) if numbers else 0
                    bg_list.sort(key=_bg_sort_key)
                    available_bg_videos = [os.path.join(v_dir, b) for b in bg_list]

                parts_valid = []
                all_valid = True
                for p in task_data.get('parts_to_render', []):
                    files = p.get('files', [])
                    # Kiểm tra xem tất cả file audio còn tồn tại không
                    missing = [f for f in files if not os.path.exists(f)]
                    if missing:
                        all_valid = False
                        break
                    
                    # Kiểm tra và sửa bg_path nếu nó bị mất hoặc rỗng
                    bg_path = p.get('bg_path', '')
                    if not bg_path or not os.path.exists(bg_path):
                        # Thử tự động tìm lại bg_path từ thư mục Videonen
                        part_num = p.get('part_num', 0)
                        matched_bg, _ = match_bg_for_part(part_num, available_bg_videos, preferred_bg_name=p.get('bg_name'))
                        if matched_bg and os.path.exists(matched_bg):
                            p['bg_path'] = matched_bg
                        else:
                            print(f"⚠️ Không tìm thấy Video Nền cho Phần {part_num} của '{task_data.get('novel_name', '?')}'. bg_path='{bg_path}'")
                            all_valid = False
                            break
                    
                    parts_valid.append(p)

                if not all_valid or not parts_valid:
                    continue
                
                # Kiểm tra và sửa intro_path
                intro_path = task_data.get('intro_path', '')
                if intro_path and not os.path.exists(intro_path):
                    # Thử tìm lại intro từ thư mục Videonen
                    if os.path.exists(v_dir):
                        for fname in os.listdir(v_dir):
                            if fname.lower().endswith("intro.mp4"):
                                task_data['intro_path'] = os.path.join(v_dir, fname)
                                break

                # Chuẩn hóa out_dir nếu bị lặp 2 lần thư mục con
                if 'settings' in task_data and 'out_dir' in task_data['settings']:
                    out_d = os.path.normpath(task_data['settings']['out_dir'])
                    parent_d = os.path.dirname(out_d)
                    if parent_d and os.path.basename(out_d).lower() == os.path.basename(parent_d).lower():
                        task_data['settings']['out_dir'] = parent_d

                if "limit_active_parts" not in task_data:
                    task_data["limit_active_parts"] = True
                if "max_active_parts" not in task_data:
                    task_data["max_active_parts"] = 1

                restored.append(task_data)
            except Exception as e:
                print(f"Lỗi khi deserialize task: {e}")
        return restored

    def shutdown(self):
        self.save_settings()
        if hasattr(self, 'worker') and self.worker and self.worker.isRunning():
            self.worker.is_cancelled = True
            self.worker.resume()
            self.worker.wait(2000)
            
        try:
            self.audio_player.stop()
            self.video_player_intro.stop()
            self.video_player_bg.stop()
        except:
            pass

    def eventFilter(self, obj, event):
        if obj == getattr(self, 'lbl_status', None):
            from PyQt6.QtCore import QEvent, QPoint
            if event.type() == QEvent.Type.MouseButtonPress:
                if hasattr(self, '_status_popup'):
                    if self._status_popup.isVisible():
                        self._status_popup.hide()
                    else:
                        tip = getattr(self, '_status_detail_text', '')
                        if tip:
                            self._status_popup_lbl.setText(tip)
                            self._status_popup.adjustSize()
                            pos = self.lbl_status.mapToGlobal(QPoint(0, self.lbl_status.height() + 2))
                            self._status_popup.move(pos)
                            self._status_popup.show()
                return True
            elif event.type() == QEvent.Type.Leave:
                if hasattr(self, '_status_popup') and self._status_popup.isVisible():
                    self._status_popup.hide()
                return False
        return super().eventFilter(obj, event)

    def closeEvent(self, event):
        if self.is_rendering_queue and hasattr(self, 'worker') and self.worker and self.worker.isRunning():
            msg = "Phần mềm đang RENDER VIDEO. Thoát lúc này có thể làm hỏng file đang xuất dở.\n\nBạn có chắc chắn muốn thoát ngay lập tức?"
        elif self.render_queue:
            msg = f"Bạn đang có {len(self.render_queue)} truyện trong hàng đợi.\nHàng đợi sẽ được lưu lại để render tiếp vào lần sau.\n\nBạn có muốn thoát không?"
        else:
            msg = None

        if msg:
            if QMessageBox.question(self, "Xác nhận thoát", msg) != QMessageBox.StandardButton.Yes:
                event.ignore()
                return

        self.shutdown()
        event.accept()

    def format_time(self, ms):
        s = ms // 1000
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        return f"{h:02d}:{m:02d}:{s:02d}"

    def update_timeline_duration(self, duration):
        self.timeline_slider.setRange(0, duration)
        self.lbl_timeline.setText(f"00:00:00 / {self.format_time(duration)}")

    def update_timeline_pos(self, position):
        if not self.timeline_slider.isSliderDown():
            self.timeline_slider.setValue(position)
            self.sync_video_to_position(position, force_seek=False)
        dur = self.audio_player.duration()
        self.lbl_timeline.setText(f"{self.format_time(position)} / {self.format_time(dur)}")

    def on_timeline_scrub(self, position):
        self.audio_player.setPosition(position)
        self.sync_video_to_position(position, force_seek=True)

    def sync_video_to_position(self, position, force_seek=False):
        intro_dur = self.video_player_intro.duration()
        
        if intro_dur > 0 and position < intro_dur:
            if self.video_stack.currentWidget() != self.video_widget_intro:
                self.video_stack.setCurrentWidget(self.video_widget_intro)
                self.video_player_bg.pause()
                if self.audio_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
                    self.video_player_intro.play()
                force_seek = True
                
            if force_seek:
                self.video_player_intro.setPosition(position)
        else:
            if self.video_stack.currentWidget() != self.video_widget_bg:
                self.video_stack.setCurrentWidget(self.video_widget_bg)
                self.video_player_intro.pause()
                if self.audio_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
                    self.video_player_bg.play()
                force_seek = True
                
            if force_seek:
                bg_dur = self.video_player_bg.duration()
                if bg_dur > 0:
                    self.video_player_bg.setPosition((position - intro_dur) % bg_dur)

    def toggle_preview_play(self):
        if self.audio_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.audio_player.pause()
            if self.video_stack.currentWidget() == self.video_widget_intro:
                self.video_player_intro.pause()
            else:
                self.video_player_bg.pause()
            self.btn_play_preview.setText("▶")
        else:
            self.audio_player.play()
            if self.video_stack.currentWidget() == self.video_widget_intro:
                self.video_player_intro.play()
            else:
                self.video_player_bg.play()
            self.btn_play_preview.setText("⏸")

    def seek_preview(self, delta_ms):
        dur = self.audio_player.duration()
        if dur <= 0: return
        new_pos = self.audio_player.position() + delta_ms
        if new_pos < 0: new_pos = 0
        elif new_pos > dur: new_pos = dur
        self.on_timeline_scrub(new_pos)

    def toggle_preview_panel(self):
        if self.btn_toggle_preview.isChecked():
            self.right_panel.show()
            self.splitter.setSizes([450, 850])
        else:
            self.right_panel.hide()
            self.splitter.setSizes([1300, 0])

    def toggle_queue_panel(self):
        """Bật / Tắt hiển thị khung Hàng Đợi Render"""
        is_visible = self.btn_toggle_queue.isChecked()
        self.gb_queue.setVisible(is_visible)

    def on_preview_part_changed(self, index):
        if index <= 0 or index - 1 >= len(self.calculated_parts):
            return
            
        self.audio_player.stop()
        self.video_player_intro.stop()
        self.video_player_bg.stop()
        self.btn_play_preview.setText("▶")
        
        real_index = index - 1
        part = self.calculated_parts[real_index]
        audio_files = part['files']
        bg_path = part.get('bg_path', '')
        
        temp_dir = os.environ.get("TEMP", os.path.expanduser("~"))
        
        self.lbl_preview_status.setText("⏳ Đang chuẩn bị Audio...")
        self.combo_preview.setEnabled(False)
        
        if hasattr(self, 'preview_worker') and self.preview_worker and self.preview_worker.isRunning():
            self.preview_worker.wait(2000)
            
        self.preview_worker = PreviewGeneratorWorker(audio_files, bg_path, temp_dir, self.intro_path, parent=self)
        self.preview_worker.finished_signal.connect(self.on_preview_ready)
        self.preview_worker.start()

    def on_preview_ready(self, audio_path, bg_path, intro_path):
        self.combo_preview.setEnabled(True)
        if not audio_path:
            self.lbl_preview_status.setText("❌ Lỗi Preview")
            return
            
        self.lbl_preview_status.setText("✅ Sẵn sàng")
        self.audio_player.setSource(QUrl.fromLocalFile(audio_path))
        
        if intro_path:
            self.video_player_intro.setSource(QUrl.fromLocalFile(intro_path))
        if bg_path:
            self.video_player_bg.setSource(QUrl.fromLocalFile(bg_path))
            
        # Tự động play luôn khi chuẩn bị xong
        self.audio_player.play()
        if intro_path and self.video_stack.currentWidget() == self.video_widget_intro:
            self.video_player_intro.play()
        else:
            self.video_stack.setCurrentWidget(self.video_widget_bg)
            self.video_player_bg.play()
        self.btn_play_preview.setText("⏸")

    def clear_preview(self):
        if not self.btn_clear_preview.isEnabled():
            return
            
        self.btn_clear_preview.setEnabled(False)
        try:
            self.audio_player.stop()
            self.video_player_intro.stop()
            self.video_player_bg.stop()
            
            from PyQt6.QtCore import QUrl
            self.audio_player.setSource(QUrl())
            self.video_player_intro.setSource(QUrl())
            self.video_player_bg.setSource(QUrl())
            
            self.combo_preview.blockSignals(True)
            self.combo_preview.setCurrentIndex(0)
            self.combo_preview.blockSignals(False)
            
            self.lbl_preview_status.setText("🧹 Đã dọn dẹp")
            self.lbl_timeline.setText("00:00:00 / 00:00:00")
            self.timeline_slider.setValue(0)
            self.btn_play_preview.setText("▶")
        finally:
            # Cho phép bấm lại sau 1 giây để chống spam
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(1000, lambda: self.btn_clear_preview.setEnabled(True))

    def browse_master_dir(self):
        from PyQt6.QtCore import QSettings
        settings = QSettings("AudioYT", "RenderUI")
        last_master = settings.value("last_master_dir", "")
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Tổng", last_master)
        if d:
            settings.setValue("last_master_dir", d)
            self.master_dir_input.setText(d)
            
    def load_subfolders(self):
        self._is_loading_folders = True
        master_dir = self.master_dir_input.text().strip()
        self.combo_stories.blockSignals(True)
        self.combo_stories.clear()
        self._all_subfolders = []
        if master_dir and os.path.exists(master_dir):
            try:
                # Lấy danh sách thư mục cùng thời gian chỉnh sửa
                dirs = []
                for f in os.scandir(master_dir):
                    if f.is_dir():
                        dirs.append((f.name, f.stat().st_mtime))
                # Sắp xếp mới nhất lên đầu
                dirs.sort(key=lambda x: x[1], reverse=True)
                self._all_subfolders = [d[0] for d in dirs]
                # Nạp toàn bộ vào combobox để khi ấn mũi tên ▼ sẽ xổ xuống danh sách đầy đủ
                self.combo_stories.addItems(self._all_subfolders)
            except Exception:
                pass
        self.combo_stories.blockSignals(False)
        self.combo_stories.setCurrentIndex(-1)
        if self.combo_stories.lineEdit():
            self.combo_stories.lineEdit().clear()
            self.combo_stories.lineEdit().setPlaceholderText("Nhập để tìm...")
            
        # Tạo StoryCompleter tự động gợi ý mượt mà theo ký tự gõ, tự lọc ký tự cấm Windows và strip khoảng trống
        completer = StoryCompleter(self._all_subfolders, self.combo_stories)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        if completer.popup():
            completer.popup().setStyleSheet("background-color: #1e1e24; color: #ffffff; border: 1px solid #444448; font-size: 9pt;")
        completer.activated[str].connect(self._on_story_selected_by_text)
        self.combo_stories.setCompleter(completer)
        self.story_completer = completer
        self._is_loading_folders = False
        
        # Ban đầu không tự chọn truyện ngẫu nhiên, nhắc người dùng nhập để tìm
        if not getattr(self, 'folder_name', ''):
            self.lbl_status.setText("Chưa chọn truyện. Nhập để tìm truyện ở trên.")
            self.lbl_status.setStyleSheet("color: #ffa726; font-weight: bold; background-color: #1a1a1c; border: 1px solid #4a3b20; border-radius: 4px; padding: 2px 8px; font-size: 9pt;")
            self.lbl_status.setToolTip("Gõ từ khóa vào ô 'Lọc Thư Mục' hoặc ấn mũi tên ▼ để xem danh sách và bấm chọn truyện.")

    def _on_story_selected_by_text(self, text):
        """Khi chọn truyện từ QCompleter hoặc từ dropdown."""
        raw_text = text.strip() if text else ""
        clean_text = re.sub(r'[\\/:*?"<>|\r\n\t]', '', raw_text).strip()
        clean_text = re.sub(r'\s+', ' ', clean_text)
        if not raw_text and not clean_text or raw_text == "Nhập để tìm..." or clean_text == "Nhập để tìm...":
            return
            
        master_dir = self.master_dir_input.text().strip() if hasattr(self, 'master_dir_input') else ""
        story_dir = ""
        matched_text = ""
        
        # 1. Thử trực tiếp master_dir + clean_text hoặc raw_text
        for cand_name in [clean_text, raw_text]:
            if cand_name and master_dir and os.path.isdir(master_dir):
                try:
                    cand = os.path.normpath(os.path.join(master_dir, cand_name))
                    if os.path.isdir(cand):
                        story_dir = cand
                        matched_text = cand_name
                        break
                except Exception:
                    pass
                
        # 2. Thử tìm khớp trong _all_subfolders (không phân biệt hoa thường / so khớp mờ)
        if not story_dir and hasattr(self, '_all_subfolders') and self._all_subfolders and master_dir:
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

            if match:
                try:
                    cand = os.path.normpath(os.path.join(master_dir, match))
                    if os.path.isdir(cand):
                        story_dir = cand
                        matched_text = match
                except Exception:
                    pass

        if story_dir and os.path.isdir(story_dir):
            self.combo_stories.blockSignals(True)
            if self.combo_stories.lineEdit():
                self.combo_stories.lineEdit().setText(matched_text)
            idx = self.combo_stories.findText(matched_text)
            if idx >= 0:
                self.combo_stories.setCurrentIndex(idx)
            self.combo_stories.blockSignals(False)
            
            self.set_story_dir(story_dir)
        elif clean_text and hasattr(self, 'combo_stories') and self.combo_stories.lineEdit():
            self.combo_stories.blockSignals(True)
            self.combo_stories.lineEdit().setText(clean_text)
            self.combo_stories.blockSignals(False)

    def _on_story_activated(self, index):
        """Chỉ khi người dùng chọn (click) một item từ combobox dropdown."""
        if index < 0 or index >= self.combo_stories.count():
            return
        text = self.combo_stories.itemText(index)
        self._on_story_selected_by_text(text)

    def _on_combo_index_changed(self, index):
        """Khi người dùng thay đổi item bằng phím mũi tên hoặc cuộn chuột."""
        if getattr(self, '_is_loading_folders', False):
            return
        if index >= 0 and self.combo_stories.count() > 0:
            text = self.combo_stories.itemText(index)
            if text and text != "Nhập để tìm...":
                self._on_story_selected_by_text(text)

    def _on_combo_enter(self):
        """Khi bấm Enter hoặc kết thúc nhập ở ô Lọc Thư Mục."""
        if not hasattr(self, 'combo_stories') or not self.combo_stories.lineEdit():
            return
        text = self.combo_stories.lineEdit().text()
        clean = re.sub(r'[\\/:*?"<>|\r\n\t]', '', text).strip()
        if not clean or clean == "Nhập để tìm...":
            return
        self._on_story_selected_by_text(clean)

    def open_story_folder(self):
        """Mở thư mục truyện đã chọn trên Windows Explorer.
        Nếu chưa chọn truyện, thử giải quyết từ tên đang gõ trong ô tìm kiếm.
        Nếu vẫn chưa chọn truyện, mở Thư Mục Tổng.
        """
        target_dir = ""
        
        # 1. Thử lấy từ dir_input hiện tại
        if hasattr(self, 'dir_input') and self.dir_input.text().strip():
            candidate = os.path.normpath(self.dir_input.text().strip())
            if os.path.isdir(candidate):
                target_dir = candidate
                
        # 2. Nếu dir_input chưa có hoặc không hợp lệ, thử lấy từ combo_stories
        if not target_dir and hasattr(self, 'combo_stories'):
            combo_text = self.combo_stories.currentText().strip()
            if not combo_text and self.combo_stories.lineEdit():
                combo_text = self.combo_stories.lineEdit().text().strip()
            clean_combo = re.sub(r'[\\/:*?"<>|\r\n\t]', '', combo_text).strip()
            if clean_combo and clean_combo != "Nhập để tìm...":
                master = self.master_dir_input.text().strip() if hasattr(self, 'master_dir_input') else ""
                if master and os.path.isdir(master):
                    for t in [clean_combo, combo_text]:
                        try:
                            cand = os.path.normpath(os.path.join(master, t))
                            if os.path.isdir(cand):
                                target_dir = cand
                                self.set_story_dir(target_dir)
                                break
                        except Exception:
                            pass
                    if not target_dir and hasattr(self, '_all_subfolders'):
                        match = next((f for f in self._all_subfolders if (clean_combo and f.lower() == clean_combo.lower()) or f.lower() == combo_text.lower()), None)
                        if not match and clean_combo:
                            match = next((f for f in self._all_subfolders if clean_combo.lower() in f.lower()), None)
                        if not match and combo_text:
                            match = next((f for f in self._all_subfolders if combo_text.lower() in f.lower()), None)
                        if not match and clean_combo:
                            words = [w for w in clean_combo.lower().split() if len(w) > 1]
                            if words:
                                match = next((f for f in self._all_subfolders if all(w in f.lower() for w in words)), None)
                        if match:
                            try:
                                cand2 = os.path.normpath(os.path.join(master, match))
                                if os.path.isdir(cand2):
                                    target_dir = cand2
                                    self.set_story_dir(target_dir)
                            except Exception:
                                pass

        # 3. Nếu vẫn chưa có truyện nào được chọn, mở Thư Mục Tổng
        if not target_dir and hasattr(self, 'master_dir_input'):
            master = self.master_dir_input.text().strip()
            if master and os.path.isdir(master):
                target_dir = os.path.normpath(master)

        # 4. Thực hiện mở trên Explorer
        if target_dir and os.path.isdir(target_dir):
            try:
                os.startfile(target_dir)
            except Exception:
                try:
                    from PyQt6.QtGui import QDesktopServices
                    from PyQt6.QtCore import QUrl
                    QDesktopServices.openUrl(QUrl.fromLocalFile(target_dir))
                except Exception:
                    try:
                        import subprocess
                        subprocess.Popen(f'explorer "{target_dir}"')
                    except Exception as e:
                        QMessageBox.warning(self, "Lỗi Mở Thư Mục", f"Không thể mở thư mục:\n{target_dir}\n\nLỗi: {e}")
        else:
            QMessageBox.information(
                self, 
                "Chưa Chọn Thư Mục", 
                "Chưa có thư mục nào được chọn để mở!\n\n"
                "Vui lòng chọn hoặc gõ tên truyện vào ô 'Lọc Thư Mục' (hoặc chọn 'Thư Mục Tổng') trước khi bấm Mở."
            )

    def check_story_folder(self):
        """Kiểm tra và quét lại nền, intro, audio của thư mục truyện."""
        target_dir = ""
        
        # 1. Thử lấy từ dir_input hiện tại
        if hasattr(self, 'dir_input') and self.dir_input.text().strip():
            candidate = os.path.normpath(self.dir_input.text().strip())
            if os.path.isdir(candidate):
                target_dir = candidate
                
        # 2. Nếu dir_input chưa có hoặc không hợp lệ, thử lấy từ combo_stories
        if not target_dir and hasattr(self, 'combo_stories'):
            combo_text = self.combo_stories.currentText().strip()
            if not combo_text and self.combo_stories.lineEdit():
                combo_text = self.combo_stories.lineEdit().text().strip()
            clean_combo = re.sub(r'[\\/:*?"<>|\r\n\t]', '', combo_text).strip()
            if clean_combo and clean_combo != "Nhập để tìm...":
                master = self.master_dir_input.text().strip() if hasattr(self, 'master_dir_input') else ""
                if master and os.path.isdir(master):
                    for t in [clean_combo, combo_text]:
                        try:
                            cand = os.path.normpath(os.path.join(master, t))
                            if os.path.isdir(cand):
                                target_dir = cand
                                break
                        except Exception:
                            pass
                    if not target_dir and hasattr(self, '_all_subfolders'):
                        match = next((f for f in self._all_subfolders if (clean_combo and f.lower() == clean_combo.lower()) or f.lower() == combo_text.lower()), None)
                        if not match and clean_combo:
                            match = next((f for f in self._all_subfolders if clean_combo.lower() in f.lower()), None)
                        if not match and combo_text:
                            match = next((f for f in self._all_subfolders if combo_text.lower() in f.lower()), None)
                        if not match and clean_combo:
                            words = [w for w in clean_combo.lower().split() if len(w) > 1]
                            if words:
                                match = next((f for f in self._all_subfolders if all(w in f.lower() for w in words)), None)
                        if match:
                            try:
                                cand2 = os.path.normpath(os.path.join(master, match))
                                if os.path.isdir(cand2):
                                    target_dir = cand2
                            except Exception:
                                pass

        if not target_dir or not os.path.isdir(target_dir):
            QMessageBox.information(
                self, 
                "Chưa Chọn Truyện", 
                "Chưa có thư mục truyện nào được chọn để kiểm tra!\n\n"
                "Vui lòng chọn hoặc gõ tên truyện vào ô 'Lọc Thư Mục' trước khi bấm Kiểm tra."
            )
            return

        # Giữ lại giá trị spin_start_part nếu thư mục hiện tại không đổi
        is_same_dir = (hasattr(self, 'dir_input') and os.path.normpath(self.dir_input.text().strip()) == target_dir)
        saved_start_part = self.spin_start_part.value() if (is_same_dir and hasattr(self, 'spin_start_part')) else None
        
        # Giữ lại selection của combo_start và combo_end nếu có
        cur_start = self.combo_start.currentText() if (is_same_dir and hasattr(self, 'combo_start')) else ""
        cur_end = self.combo_end.currentText() if (is_same_dir and hasattr(self, 'combo_end')) else ""

        # Nạp thư mục và quét lại nền, audio, intro
        self.set_story_dir(target_dir)

        if saved_start_part is not None and hasattr(self, 'spin_start_part'):
            self.spin_start_part.setValue(saved_start_part)

        if cur_start and hasattr(self, 'combo_start'):
            idx = self.combo_start.findText(cur_start)
            if idx >= 0:
                self.combo_start.setCurrentIndex(idx)
        if cur_end and hasattr(self, 'combo_end'):
            idx = self.combo_end.findText(cur_end)
            if idx >= 0:
                self.combo_end.setCurrentIndex(idx)

        # Cập nhật lại bg_path cho calculated_parts nếu đang có
        if getattr(self, 'calculated_parts', None) and getattr(self, 'bg_videos', None):
            for p in self.calculated_parts:
                part_num = p.get('part_num', 0)
                matched_bg, bg_name_res = match_bg_for_part(part_num, self.bg_videos, preferred_bg_name=p.get('bg_name'))
                if matched_bg and os.path.exists(matched_bg):
                    p['bg_path'] = matched_bg
                    p['bg_name'] = bg_name_res
                elif not matched_bg:
                    p['bg_path'] = ""
                    p['bg_name'] = "❌ THIẾU NỀN"

        # Hiển thị tooltip thông báo kết quả quét tại nút bấm
        tip_msg = f"Đã quét lại TM truyện: {len(getattr(self, 'bg_videos', []))} nền, {len(getattr(self, 'audio_files', []))} audio"
        if not getattr(self, 'bg_videos', []):
            tip_msg += "\n⚠️ Thiếu Video Nền!"
        if not getattr(self, 'intro_path', ""):
            tip_msg += "\n⚠️ Thiếu File Intro!"
        if hasattr(self, 'btn_check_story') and self.btn_check_story.isVisible():
            QToolTip.showText(self.btn_check_story.mapToGlobal(QPoint(0, self.btn_check_story.height())), tip_msg, self.btn_check_story)

    def _filter_stories(self, search_text):
        """Hỗ trợ tương thích ngược và tìm kiếm trực tiếp."""
        clean = re.sub(r'[\\/:*?"<>|\r\n\t]', '', search_text).strip()
        if hasattr(self, 'story_completer') and self.story_completer:
            self.story_completer.setCompletionPrefix(clean)
            self.story_completer.complete()

    def _on_search_enter(self):
        """Hỗ trợ tương thích ngược."""
        self._on_combo_enter()

    def browse_dir(self):
        from PyQt6.QtCore import QSettings
        settings = QSettings("AudioYT", "RenderUI")
        last_dir = settings.value("last_browse_dir", "")
        
        # Lùi ra 1 cấp nếu last_dir là thư mục truyện
        if last_dir and os.path.exists(last_dir):
            if os.path.basename(last_dir) != "Audioxuatkichban":
                last_dir = os.path.dirname(last_dir)
                
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Gốc", last_dir)
        if d:
            d = os.path.normpath(d)
            settings.setValue("last_browse_dir", d)
            self.set_story_dir(d)
            
    def set_story_dir(self, d):
        d = os.path.normpath(d)
        missing = []
        if not os.path.exists(os.path.join(d, "Videonen")): missing.append("Videonen")
        if not os.path.exists(os.path.join(d, "dulieuedit")): missing.append("dulieuedit")
        if missing:
            reply = QMessageBox.question(self, "Thư Mục Định Dạng Cũ", f"Thư mục này chưa có cấu trúc chuẩn, thiếu:\n- {', '.join(missing)}\n\nBạn có muốn tự động tạo chúng không?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                for m in missing:
                    os.makedirs(os.path.join(d, m), exist_ok=True)
        
        self.dir_input.setText(d)
        self.folder_name = os.path.basename(d.rstrip('/\\'))
        self.scan_directory(d)
            
    def scan_directory(self, d):
        self.audio_files = []
        self.detected_audio_bitrate = None
        self.detected_audio_info = ""
        self.detected_bg_info = None
        for ext in ['*.wav', '*.mp3', '*.m4a']:
            self.audio_files.extend(glob.glob(os.path.join(d, ext)))
            
        import re
        def natural_sort_key(s):
            return smart_story_sort_key(s)
        if False:
            return [int(text) if text.isdigit() else text.replace(" ", "").lower() for text in re.split(r'(\d+)', os.path.basename(s))]
        self.audio_files.sort(key=smart_story_sort_key)
        
        if self.audio_files:
            kbps, info = detect_audio_bitrate_from_file(self.audio_files[0])
            self.detected_audio_bitrate = kbps
            self.detected_audio_info = info
        
        self.combo_start.clear()
        self.combo_end.clear()
        basenames = [os.path.basename(f) for f in self.audio_files]
        if basenames:
            self.combo_start.addItems(basenames)
            self.combo_end.addItems(basenames)
            self.combo_start.setCurrentIndex(0)
            self.combo_end.setCurrentIndex(len(basenames)-1)
        
        v_dir = os.path.join(d, "Videonen")
        self.intro_path = ""
        self.bg_videos = []
        intro_candidates = []
        if os.path.exists(v_dir):
            bg_list = []
            for f in os.listdir(v_dir):
                f_lower = f.lower()
                ext = os.path.splitext(f_lower)[1]
                if ext not in ['.mp4', '.mov', '.mkv', '.webm', '.avi', '.ts']:
                    continue
                name_only = os.path.splitext(f)[0]
                if name_only.startswith('.') or name_only.startswith('tmp_concat_'):
                    continue
                numbers = re.findall(r'\d+', name_only)
                p_val, s_idx, is_slice = parse_bg_filename(f)
                # Phát hiện Intro: có chữ 'intro' HOẶC số cuối cùng là 0 (và không phải dạng slice)
                if "intro" in f_lower or (not is_slice and numbers and int(numbers[-1]) == 0):
                    intro_candidates.append(f)
                else:
                    bg_list.append(f)

            def bg_sort_key(filename):
                p_val, s_idx, is_slice = parse_bg_filename(filename)
                if is_slice and p_val is not None:
                    return (p_val, s_idx)
                if p_val is not None:
                    return (p_val, 0)
                return (0, 0)

            bg_list.sort(key=bg_sort_key)
            self.bg_videos = [os.path.join(v_dir, b) for b in bg_list]
            if self.bg_videos:
                self.detected_bg_info = probe_video_file(self.bg_videos[0])

            # Gán Intro Path chuẩn xác
            if len(intro_candidates) == 1:
                self.intro_path = os.path.join(v_dir, intro_candidates[0])
            elif len(intro_candidates) > 1:
                explicit_intro = [c for c in intro_candidates if "intro" in c.lower()]
                if explicit_intro:
                    self.intro_path = os.path.join(v_dir, explicit_intro[0])
                else:
                    self.intro_path = os.path.join(v_dir, intro_candidates[0])

        def get_short_tail(filename, max_chars=8):
            name, ext = os.path.splitext(filename)
            if len(name) > max_chars:
                return "..." + name[-max_chars:] + ext
            return filename

        audio_info_suffix = f" [{self.detected_audio_info}]" if self.detected_audio_info else ""

        # Xử lý Intro
        if self.intro_path:
            short_intro = get_short_tail(os.path.basename(self.intro_path))
            intro_str = f"✓ Có ({short_intro})"
        elif len(intro_candidates) > 1:
            intro_str = f"⚠️ Lỗi {len(intro_candidates)} Intro"
        else:
            intro_str = "❌ Thiếu Intro"

        # Xử lý Video Nền
        bg_details = []
        if self.bg_videos:
            bg_parts = []
            slice_counts = {}
            for b in bg_list:
                p_val, s_idx, is_slice = parse_bg_filename(b)
                if is_slice and p_val is not None:
                    slice_counts[p_val] = slice_counts.get(p_val, 0) + 1
                else:
                    nums = re.findall(r'\d+', os.path.splitext(b)[0])
                    p_label = f"P{nums[-1]}" if nums else b
                    bg_parts.append(p_label)
                    bg_details.append(f"• {p_label}: {get_short_tail(b)}")

            for p_val, cnt in sorted(slice_counts.items()):
                p_label = f"P{p_val}"
                bg_parts.append(f"{p_label} ({cnt} đoạn)")
                bg_details.append(f"• {p_label}: Ghép {cnt} đoạn gameplay (P{p_val},1 ➜ P{p_val},{cnt})")
                bg_details.append(f"• {p_label}: {get_short_tail(b)}")
                
            if len(bg_parts) > 6:
                bg_summary = f"{bg_parts[0]} ➜ {bg_parts[-1]}"
            else:
                bg_summary = ", ".join(bg_parts)
            bg_probe_txt = f" [{self.detected_bg_info['display']}]" if getattr(self, 'detected_bg_info', None) else ""
            bg_str = f"✓ {len(self.bg_videos)} nền ({bg_summary}){bg_probe_txt}"
        else:
            bg_str = "❌ Thiếu Nền"
            
        status_msg = f"✓ {len(self.audio_files)} Audio{audio_info_suffix}   |   Intro: {intro_str}   |   Nền: {bg_str}"
        self.lbl_status.setText(status_msg)
        
        # Tooltip gọn gàng, hiển thị 5 chữ đuôi .mp4 và danh sách phần
        bg_detail_lines = "\n  ".join(bg_details) if bg_details else "Không có video nền"
        bg_probe_detail = f"Thông số: {self.detected_bg_info['display']}\n  " if getattr(self, 'detected_bg_info', None) else ""
        tip_text = (
            f"📁 Thư mục: {os.path.basename(d)}\n"
            f"🎵 Audio: {len(self.audio_files)} file{audio_info_suffix}\n"
            f"🎬 Intro: {intro_str}\n"
            f"🎞️ Video Nền ({len(self.bg_videos)} file):\n  {bg_probe_detail}{bg_detail_lines}"
        )
        self.lbl_status.setToolTip(tip_text)
        
        intro_detail_html = f"<span style='color: #81c784;'>✓ Có ({short_intro})</span>" if self.intro_path else f"<span style='color: #ef5350;'>{intro_str}</span>"
        bg_html_lines = "<br>&nbsp;&nbsp;".join(bg_details) if bg_details else "<span style='color: #ef5350;'>Không có video nền</span>"
        bg_probe_html = f"<br>&nbsp;&nbsp;<span style='color: #4fc3f7;'>🎯 Thông số: {self.detected_bg_info['display']}</span>" if getattr(self, 'detected_bg_info', None) else ""
        self._status_detail_text = (
            f"📁 <b>Thư mục:</b> {os.path.basename(d)}<br>"
            f"🎵 <b>Audio:</b> {len(self.audio_files)} file{audio_info_suffix}<br>"
            f"🎬 <b>Intro:</b> {intro_detail_html}<br>"
            f"🎞️ <b>Video Nền ({len(self.bg_videos)} phần):</b>{bg_probe_html}<br>&nbsp;&nbsp;{bg_html_lines}"
        )
        
        if not self.intro_path or not self.bg_videos or not self.audio_files:
            self.lbl_status.setStyleSheet("color: #ff5252; font-weight: bold; background-color: #1a1a1c; border: 1px solid #4a2020; border-radius: 4px; padding: 2px 8px; font-size: 9pt;")
        else:
            self.lbl_status.setStyleSheet("color: #81c784; font-weight: bold; background-color: #1a1a1c; border: 1px solid #204a25; border-radius: 4px; padding: 2px 8px; font-size: 9pt;")
            
        next_part = 1
        log_file = os.path.join(d, "dulieuedit", "luu_tru.txt")
        if os.path.exists(log_file):
            try:
                with open(log_file, "r", encoding="utf-8") as f:
                    content = f.read()
                import re
                parts = re.findall(r"Đã xuất Phần (\d+)", content)
                if parts:
                    next_part = max(int(p) for p in parts) + 1
            except:
                pass
        if hasattr(self, 'spin_start_part'):
            self.spin_start_part.setValue(next_part)

    def _format_blueprint_display_line(self, part_info, is_loaded=None):
        p_num = part_info.get('part_num', 1)
        f_s = part_info.get('f_start', '')
        f_e = part_info.get('f_end', '')
        t_s = part_info.get('time_str', '')
        c_f = part_info.get('file_count', len(part_info.get('files', [])))
        bg_n = part_info.get('bg_name', '')
        
        # Rút gọn tên nền nếu quá dài để hiển thị gọn gàng trên 1 dòng
        if len(bg_n) > 28:
            bg_display = "..." + bg_n[-24:]
        else:
            bg_display = bg_n
            
        status_tag = ""
        if is_loaded is True:
            status_tag = "  --> [✓ ĐÃ NẠP AUDIO]"
        elif is_loaded is False:
            status_tag = "  --> [📁 Đã xóa/chưa có audio]"
            
        return f"Phần {p_num:02d} [Nền: {bg_display}]: {f_s} ➜ {f_e} (Dài {t_s}, {c_f} file){status_tag}"

    def calculate_parts(self):
        # Tự động đồng bộ và kiểm tra lại thư mục truyện trước khi tính toán (tối ưu hóa quy trình sau khi edit nền)
        if hasattr(self, 'check_story_folder'):
            self.check_story_folder()

        if not self.audio_files:
            QMessageBox.warning(self, "Lỗi", "Không có file Audio nào để chia!")
            return
            
        self.txt_parts.clear()
        self.combo_preview.blockSignals(True)
        self.combo_preview.clear()
        self.combo_preview.addItem("-- Chọn phần để Xem trước --")
        self.combo_preview.blockSignals(False)
        
        self.txt_parts.append("Đang thiết lập Kế Hoạch Ảo (Virtual Blueprint)... Vui lòng đợi!")
        QApplication.processEvents()
        
        start_idx = self.combo_start.currentIndex()
        end_idx = self.combo_end.currentIndex()
        
        if start_idx > end_idx:
            QMessageBox.warning(self, "Lỗi", "File bắt đầu phải đứng trước file kết thúc!")
            return
            
        selected_audio = self.audio_files[start_idx:end_idx+1]
        start_part = self.spin_start_part.value() if hasattr(self, 'spin_start_part') else 1
        
        calc_log_path = ""
        if hasattr(self, 'dir_input'):
            calc_log_path = os.path.join(self.dir_input.text(), "dulieuedit", "lich_su_chia_phan.txt")
            
        history_parts = {}
        max_history_part = 0
        last_history_file = ""
        
        # Bước 1: Khôi phục Kế hoạch từ Lịch sử (Mỏ neo)
        if start_part == 1 and calc_log_path and os.path.exists(calc_log_path):
            try:
                with open(calc_log_path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                    if len(lines) > 2:
                        reply = QMessageBox.question(self, "Xác nhận xóa Kế Hoạch Ảo", 
                            "Bạn đã chọn Phần BĐ = 1.\nThao tác này sẽ XÓA TOÀN BỘ lịch sử các phần trước đó.\nBạn có chắc chắn muốn làm mới hoàn toàn không?", 
                            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                        if reply == QMessageBox.StandardButton.No:
                            self.txt_parts.clear()
                            return
            except:
                pass
                
        if start_part > 1 and calc_log_path and os.path.exists(calc_log_path):
            with open(calc_log_path, "r", encoding="utf-8") as f:
                import re
                for line in f:
                    m = re.search(r"Phần\s+(\d+)\s*\[Nền:\s*(.*?)\]:\s*(.*?)\s*(?:->|➜)\s*(.*?)\s*\(Dài\s*(.*?),\s*(\d+)\s*file\)", line, re.IGNORECASE)
                    if m:
                        p_num = int(m.group(1))
                        history_parts[p_num] = {
                            'part_num': p_num,
                            'bg_name': m.group(2).strip(),
                            'f_start': m.group(3).strip(),
                            'f_end': m.group(4).strip(),
                            'time_str': m.group(5).strip(),
                            'file_count': int(m.group(6)),
                            'is_history': True,
                            'line_str': line.strip()
                        }
            if history_parts:
                # LỌC BỎ CÁC PHẦN LỚN HƠN HOẶC BẰNG start_part (Khóa Lịch Sử Động)
                keys_to_remove = [k for k in history_parts.keys() if k >= start_part]
                for k in keys_to_remove:
                    del history_parts[k]
                    
            if history_parts:
                max_history_part = max(history_parts.keys())
                last_history_file = history_parts[max_history_part]['f_end']
            else:
                max_history_part = 0
                last_history_file = ""
                
        # Bước 2: Quét ổ cứng và Lọc File Mới
        def natural_sort_key(s):
            return smart_story_sort_key(s)
        if False:
            import re
            return [int(text) if text.isdigit() else text.replace(" ", "").lower() for text in re.split(r'(\d+)', s)]
            
        history_set = set()
        for p_info in history_parts.values():
            k_start = natural_sort_key(p_info['f_start'])
            k_end = natural_sort_key(p_info['f_end'])
            for f in self.audio_files:
                f_name = os.path.basename(f)
                k_f = natural_sort_key(f_name)
                if k_start <= k_f <= k_end:
                    history_set.add(f_name)
                    
        new_files = [f for f in selected_audio if os.path.basename(f) not in history_set]
            
        # Bước 3: Chia Phần Tiếp Nối (Append Mode)
        max_files = self.spin_files.value()
        max_time = self.spin_max_time.value() * 3600 
        
        if not hasattr(self, 'file_duration_cache'):
            self.file_duration_cache = {}

        new_parts = []
        current_part_files = []
        current_part_durations = {}
        current_part_time = 0.0
        
        for idx, f in enumerate(new_files):
            dur = self.file_duration_cache.get(f, 0.0)
            if dur <= 0.0 and self.worker:
                dur = self.worker._get_duration(f)
            if dur <= 0.0:
                if f.lower().endswith(".wav"):
                    try:
                        import wave
                        with wave.open(f, 'rb') as wf:
                            dur = wf.getnframes() / float(wf.getframerate())
                    except: dur = 0.0
                if dur <= 0.0:
                    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", f]
                    try: dur = float(subprocess.check_output(cmd, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW, timeout=60).decode('utf-8').strip())
                    except: dur = 0.0
            if dur > 0.0:
                self.file_duration_cache[f] = dur
                
            if (current_part_time + dur > max_time and len(current_part_files) > 0) or len(current_part_files) >= max_files:
                new_parts.append({'files': current_part_files, 'time': current_part_time, 'file_durations': current_part_durations})
                current_part_files = []
                current_part_durations = {}
                current_part_time = 0.0
                
            current_part_files.append(f)
            current_part_durations[f] = dur
            current_part_time += dur
            
            if idx % 5 == 0:
                QApplication.processEvents()
                
        if current_part_files:
            new_parts.append({'files': current_part_files, 'time': current_part_time, 'file_durations': current_part_durations})
            
        # Đánh số cho các phần mới
        for i, part in enumerate(new_parts):
            p_num = max_history_part + 1 + i
            bg_path, bg_name = match_bg_for_part(p_num, self.bg_videos)
                
            f_start = os.path.basename(part['files'][0])
            f_end = os.path.basename(part['files'][-1])
            t = part['time']
            h = int(t // 3600)
            m = int((t % 3600) // 60)
            line_str = f"Phần {p_num} [Nền: {bg_name}]: {f_start} -> {f_end} (Dài {h}h {m}p, {len(part['files'])} file)"
            
            history_parts[p_num] = {
                'part_num': p_num,
                'bg_name': bg_name,
                'bg_path': bg_path,
                'f_start': f_start,
                'f_end': f_end,
                'time_str': f"{h}h {m}p",
                'file_count': len(part['files']),
                'is_history': False,
                'line_str': line_str,
                'files': part['files'],
                'time': t
            }
            
        # Lưu trữ Blueprint vào biến tạm (Chỉ ghi ra file khi Thêm vào Hàng Đợi)
        self.pending_blueprint_lines = []
        if calc_log_path:
            sorted_keys = sorted(history_parts.keys())
            if sorted_keys:
                self.pending_blueprint_lines = [f"Tổng số phần (Lịch sử + Hiện tại): {len(sorted_keys)}"]
                for k in sorted_keys:
                    self.pending_blueprint_lines.append(history_parts[k]['line_str'])
                
        # Bước 4: Xuất Hàng Đợi dựa trên "Phần Bắt Đầu"
        self.calculated_parts = []
        missing_bg = False
        blueprint_keys = sorted(history_parts.keys())
        
        target_keys = [k for k in blueprint_keys if k >= start_part]
        
        # In ra UI text box toàn bộ Blueprint
        self.txt_parts.clear()
        self.txt_parts.append(f"📋 KẾ HOẠCH ẢO — Tổng {len(blueprint_keys)} phần (Render từ Phần {start_part}):")
        for k in blueprint_keys:
            is_target = k >= start_part
            line = self._format_blueprint_display_line(history_parts[k], is_loaded=is_target)
            self.txt_parts.append(line)
            
        available_filenames = [os.path.basename(f) for f in self.audio_files]
        
        for k in target_keys:
            part_info = history_parts[k]
            if part_info['is_history']:
                f_start = part_info['f_start']
                f_end = part_info['f_end']
                if f_start not in available_filenames or f_end not in available_filenames:
                    QMessageBox.warning(self, "Thiếu File", f"Không tìm thấy file audio gốc cho Phần {k} trên ổ cứng.\nVui lòng kiểm tra lại hoặc nhập Phần BĐ khác lớn hơn!")
                    self.calculated_parts = []
                    return
                    
                idx_start = available_filenames.index(f_start)
                idx_end = available_filenames.index(f_end)
                if idx_end < idx_start or (idx_end - idx_start + 1) != part_info['file_count']:
                    QMessageBox.warning(self, "Lệch File", f"Số lượng file audio của Phần {k} trên ổ cứng bị thiếu sót so với lịch sử.\nVui lòng kiểm tra lại!")
                    self.calculated_parts = []
                    return
                    
                part_files = self.audio_files[idx_start:idx_end+1]
                part_info['files'] = part_files
                
                t_str = part_info['time_str']
                import re
                m_t = re.match(r"(\d+)h (\d+)p", t_str)
                if m_t:
                    part_info['time'] = int(m_t.group(1)) * 3600 + int(m_t.group(2)) * 60
                else:
                    part_info['time'] = self.spin_max_time.value() * 3600
                    
                bg_path_res, bg_name_res = match_bg_for_part(k, self.bg_videos, preferred_bg_name=part_info.get('bg_name'))
                part_info['bg_path'] = bg_path_res
                part_info['bg_name'] = bg_name_res
                    
            if part_info.get('bg_name') == "❌ THIẾU NỀN" or not part_info.get('bg_path'):
                missing_bg = True
                
            self.calculated_parts.append(part_info)

        if self.calculated_parts:
            story_total_parts = max(history_parts.keys()) if history_parts else self.calculated_parts[-1]['part_num']
            for p in self.calculated_parts:
                p['is_last_part'] = (p['part_num'] == story_total_parts)
                p['last_story_part_num'] = story_total_parts
            
        self.combo_preview.blockSignals(True)
        for part in self.calculated_parts:
            self.combo_preview.addItem(f"Phần {part['part_num']}")
        self.combo_preview.blockSignals(False)
        
        self.txt_parts.append("\n" + "─"*55)
        if len(self.calculated_parts) > 0:
            self.txt_parts.append(f"✅ SẴN SÀNG: Đưa {len(self.calculated_parts)} phần (từ Phần {start_part} ➜ Phần {self.calculated_parts[-1]['part_num']}) vào Hàng Đợi.")
        else:
            self.txt_parts.append(f"⚠️ Không có phần nào được chọn để render. Vui lòng kiểm tra Phần BĐ.")

        if hasattr(self, 'btn_send_to_edit'):
            self.btn_send_to_edit.setEnabled(len(self.calculated_parts) > 0)
        
        # Chỉ kiểm tra cảnh báo cho các phần nằm trong phạm vi 'Chỉ render phần' (nếu có)
        specific_parts_text = self.txt_specific_parts.text().strip() if hasattr(self, 'txt_specific_parts') else ""
        allowed_parts = set()
        if specific_parts_text:
            try:
                for p_str in specific_parts_text.split(','):
                    p_str = p_str.strip()
                    if not p_str: continue
                    if '-' in p_str:
                        s_p, e_p = map(int, p_str.split('-'))
                        allowed_parts.update(range(s_p, e_p + 1))
                    else:
                        allowed_parts.add(int(p_str))
            except:
                pass

        parts_to_check = [p for p in self.calculated_parts if (not allowed_parts or p['part_num'] in allowed_parts)]
        missing_bg_parts = [p['part_num'] for p in parts_to_check if not p.get('bg_path')]

        if (missing_bg_parts or not self.intro_path) and parts_to_check:
            err_msgs = []
            if not self.intro_path:
                err_msgs.append("- Thiếu file intro.mp4 trong thư mục Videonen")
            if missing_bg_parts:
                if len(missing_bg_parts) <= 10:
                    err_msgs.append(f"- Thiếu Video Nền cho: Phần {', Phần '.join(map(str, missing_bg_parts))}")
                else:
                    err_msgs.append(f"- Thiếu Video Nền ở {len(missing_bg_parts)} phần (VD: Phần {', Phần '.join(map(str, missing_bg_parts[:5]))}...)")
                
            QMessageBox.warning(self, "Cảnh Báo Thiếu Dữ Liệu", "Phát hiện thiếu dữ liệu nền/intro:\n" + "\n".join(err_msgs) + "\n\nBạn sẽ KHÔNG THỂ render cho đến khi bổ sung đủ file vào thư mục Videonen và Tính Toán lại.")

    def load_history_parts_only(self):
        if not hasattr(self, 'dir_input') or not self.dir_input.text():
            QMessageBox.warning(self, "Lỗi", "Vui lòng chọn Thư mục trước khi Load!")
            return
            
        source_dir = self.dir_input.text()
        calc_log_path = os.path.join(source_dir, "dulieuedit", "lich_su_chia_phan.txt")
        if not os.path.exists(calc_log_path):
            QMessageBox.warning(self, "Trống", "Không tìm thấy Kế Hoạch Ảo (lịch sử) nào trong thư mục này!")
            return
            
        history_parts = {}
        with open(calc_log_path, "r", encoding="utf-8") as f:
            import re
            for line in f:
                m = re.search(r"Phần\s+(\d+)\s*\[Nền:\s*(.*?)\]:\s*(.*?)\s*(?:->|➜)\s*(.*?)\s*\(Dài\s*(.*?),\s*(\d+)\s*file\)", line, re.IGNORECASE)
                if m:
                    p_num = int(m.group(1))
                    history_parts[p_num] = {
                        'part_num': p_num,
                        'bg_name': m.group(2).strip(),
                        'f_start': m.group(3).strip(),
                        'f_end': m.group(4).strip(),
                        'time_str': m.group(5).strip(),
                        'file_count': int(m.group(6)),
                        'is_history': True,
                        'line_str': line.strip()
                    }
                    
        if not history_parts:
            QMessageBox.warning(self, "Lỗi", "File lịch sử trống hoặc không đúng định dạng!")
            return
            
        # Luôn quét lại thư mục để cập nhật danh sách file Audio & Videonen mới nhất trên ổ cứng
        saved_start_part = self.spin_start_part.value() if hasattr(self, 'spin_start_part') else 1
        self.scan_directory(source_dir)
        if hasattr(self, 'spin_start_part'):
            self.spin_start_part.setValue(saved_start_part)
            
        available_filenames = [os.path.basename(f) for f in getattr(self, 'audio_files', [])]
        
        # 1. Phân tích tùy chọn 'Chỉ render phần'
        specific_parts_text = self.txt_specific_parts.text().strip() if hasattr(self, 'txt_specific_parts') else ""
        allowed_parts = set()
        if specific_parts_text:
            try:
                for p_str in specific_parts_text.split(','):
                    p_str = p_str.strip()
                    if not p_str: continue
                    if '-' in p_str:
                        s, e = map(int, p_str.split('-'))
                        allowed_parts.update(range(s, e + 1))
                    else:
                        allowed_parts.add(int(p_str))
            except:
                pass
                
        # 2. Xác định các phần mục tiêu cần nạp
        if allowed_parts:
            target_keys = sorted([k for k in history_parts.keys() if k in allowed_parts])
            if not target_keys:
                min_p, max_p = min(history_parts.keys()), max(history_parts.keys())
                QMessageBox.warning(self, "Lỗi", f"Không tìm thấy phần nào trong '{specific_parts_text}' thuộc lịch sử lưu trữ!\n(Lịch sử hiện có từ Phần {min_p} đến Phần {max_p})")
                return
        else:
            start_part = self.spin_start_part.value() if hasattr(self, 'spin_start_part') else 1
            target_keys = sorted([k for k in history_parts.keys() if k >= start_part])
            if not target_keys:
                target_keys = sorted(history_parts.keys())

        # 3. Quét khớp file audio cho từng phần
        valid_parts = []
        missing_audio_parts = []
        missing_bg = False
        
        for k in target_keys:
            part_info = history_parts[k].copy()
            f_start = part_info['f_start']
            f_end = part_info['f_end']
            expected_count = part_info['file_count']
            
            # Kiểm tra xem file audio có trên ổ cứng không
            has_files = (f_start in available_filenames and f_end in available_filenames)
            if not has_files:
                # Tìm kiếm mờ thông minh theo số thứ tự chương (nếu người dùng đổi đuôi/prefix nhẹ)
                import re
                nums_s = re.findall(r'\d+', f_start)
                nums_e = re.findall(r'\d+', f_end)
                if nums_s and nums_e:
                    s_num = nums_s[0]
                    e_num = nums_e[-1]
                    f_start_match = next((f for f in available_filenames if s_num in re.findall(r'\d+', f)), None)
                    f_end_match = next((f for f in available_filenames if e_num in re.findall(r'\d+', f)), None)
                    if f_start_match and f_end_match:
                        f_start = f_start_match
                        f_end = f_end_match
                        has_files = True

            if not has_files:
                missing_audio_parts.append(k)
                continue
                
            idx_start = available_filenames.index(f_start)
            idx_end = available_filenames.index(f_end)
            if idx_end < idx_start:
                missing_audio_parts.append(k)
                continue
                
            part_files = self.audio_files[idx_start:idx_end+1]
            actual_count = len(part_files)
            
            part_info['files'] = part_files
            part_info['part_num'] = k
            
            # Tính thời lượng
            t_str = part_info['time_str']
            import re
            m_t = re.match(r"(\d+)h\s*(\d+)p", t_str)
            if m_t:
                part_info['time'] = int(m_t.group(1)) * 3600 + int(m_t.group(2)) * 60
            else:
                part_info['time'] = self.spin_max_time.value() * 3600
                
            # Khớp Video Nền (ưu tiên theo đúng tên file nền trong lịch sử hoặc theo số phần)
            bg_name = part_info.get('bg_name', '')
            bg_path_matched, bg_name_matched = match_bg_for_part(k, self.bg_videos, preferred_bg_name=bg_name)
            part_info['bg_path'] = bg_path_matched
            part_info['bg_name'] = bg_name_matched
                    
            if not part_info.get('bg_path'):
                missing_bg = True
                
            valid_parts.append(part_info)
            
        # 4. Kiểm tra kết quả nạp
        if not valid_parts:
            err_msg = "Không tìm thấy file audio trên ổ cứng cho các phần yêu cầu!\n"
            if allowed_parts:
                err_msg += f"\nBạn đang chọn 'Chỉ render phần': {specific_parts_text}"
                err_msg += f"\nThiếu audio cho Phần: {', '.join(map(str, missing_audio_parts))}"
            else:
                err_msg += "\nToàn bộ các phần trong lịch sử đều không tìm thấy file audio tương ứng trên ổ cứng."
            err_msg += "\n\nVui lòng copy/xuất lại file audio của phần bạn muốn render vào thư mục truyện."
            QMessageBox.warning(self, "Thiếu File Audio", err_msg)
            self.calculated_parts = []
            return
            
        self.calculated_parts = valid_parts
        if self.calculated_parts:
            story_total_parts = max(history_parts.keys()) if history_parts else self.calculated_parts[-1]['part_num']
            for p in self.calculated_parts:
                p['is_last_part'] = (p['part_num'] == story_total_parts)
                p['last_story_part_num'] = story_total_parts
        
        # Nếu người dùng chưa điền 'Chỉ render phần' nhưng chỉ có 1 số phần có file audio trên ổ cứng,
        # tự động điền 'Chỉ render phần' để người dùng nhìn thấy rõ ràng
        if not specific_parts_text and len(valid_parts) < len(history_parts):
            auto_parts_str = ", ".join(str(p['part_num']) for p in valid_parts)
            self.txt_specific_parts.setText(auto_parts_str)

        # 5. Cập nhật UI Preview và Kế Hoạch Ảo
        self.combo_preview.blockSignals(True)
        self.combo_preview.clear()
        self.combo_preview.addItem("-- Chọn phần để Xem trước --")
        for part in self.calculated_parts:
            self.combo_preview.addItem(f"Phần {part['part_num']}")
        self.combo_preview.blockSignals(False)
        
        self.txt_parts.clear()
        self.txt_parts.append(f"📋 LỊCH SỬ KẾ HOẠCH ẢO GỐC ({len(history_parts)} phần):")
        for k in sorted(history_parts.keys()):
            is_loaded = any(p['part_num'] == k for p in self.calculated_parts)
            line = self._format_blueprint_display_line(history_parts[k], is_loaded=is_loaded)
            self.txt_parts.append(line)
            
        self.txt_parts.append("\n" + "═"*55)
        loaded_str = ", ".join(f"Phần {p['part_num']}" for p in self.calculated_parts)
        self.txt_parts.append(f"🎉 SẴN SÀNG RENDER: {len(self.calculated_parts)} phần ({loaded_str})")
        if missing_audio_parts:
            skip_str = ", ".join(f"Phần {p}" for p in missing_audio_parts)
            self.txt_parts.append(f"ℹ️ Đã chủ động bỏ qua các phần thiếu audio trên ổ cứng: {skip_str}")
            
        # Khôi phục Blueprint để khi thêm vào Hàng Đợi vẫn bảo tồn trọn vẹn lịch sử gốc
        self.pending_blueprint_lines = [f"Tổng số phần (Lịch sử + Hiện tại): {len(history_parts)}"]
        for k in sorted(history_parts.keys()):
            self.pending_blueprint_lines.append(history_parts[k]['line_str'])
            
        if missing_bg or not getattr(self, 'intro_path', ""):
            err_msgs = []
            if not getattr(self, 'intro_path', ""):
                err_msgs.append("- Thiếu file intro.mp4 trong thư mục Videonen")
            if missing_bg:
                err_msgs.append("- Một số phần được chọn bị thiếu Video Nền trong thư mục Videonen")
            QMessageBox.warning(self, "Cảnh Báo Thiếu Nền/Intro", "\n".join(err_msgs) + "\n\nVui lòng bổ sung file vào thư mục Videonen trước khi Render.")

        if hasattr(self, 'btn_send_to_edit'):
            self.btn_send_to_edit.setEnabled(len(self.calculated_parts) > 0)

    def send_blueprint_to_edit_tool(self):
        """Gửi thông tin Kế Hoạch Ảo sang Tool Edit Video qua file JSON bridge"""
        parts = getattr(self, 'calculated_parts', [])
        if not parts:
            QMessageBox.warning(self, "Chưa Có Dữ Liệu", "Vui lòng bấm '⚡ Tính Phần Mới' hoặc '📜 Load Lịch Sử' trước khi truyền dữ liệu sang Tool Edit Video!")
            return

        story_folder = self.dir_input.text().strip() if hasattr(self, 'dir_input') else ""
        story_title = getattr(self, 'story_title', '') or (os.path.basename(story_folder) if story_folder else "Truyen")
        start_part = self.spin_start_part.value() if hasattr(self, 'spin_start_part') else 1

        try:
            bridge_file = export_blueprint_bridge_json(parts, story_folder, story_title, start_part)

            QMessageBox.information(
                self, "Truyền Dữ Liệu Thành Công",
                f"🎉 Đã truyền thành công Kế Hoạch Ảo sang Tool Edit Video!\n\n"
                f"• Truyện: {story_title}\n"
                f"• Tổng số phần: {len(parts)} phần (bắt đầu từ Phần {parts[0].get('part_num', start_part)})\n"
                f"• Thời lượng Phần 1: {parts[0].get('time_str', 'N/A')}\n"
                f"• Tệp đồng bộ: {os.path.basename(bridge_file)}\n\n"
                f"👉 Hãy chuyển sang Tool Edit Video (chọn Chế độ 'Nền Gameplay Dài') để cắt video và áp dụng Template!"
            )
        except Exception as e:
            QMessageBox.critical(self, "Lỗi Truyền Dữ Liệu", f"Không thể xuất file cầu nối:\n{e}")


    def show_queue_context_menu(self, pos):
        item = self.list_queue.itemAt(pos)
        if not item: return
        
        row = self.list_queue.row(item)
        
        from PyQt6.QtWidgets import QMenu
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background-color: #2d2d2d; color: white; border: 1px solid #555; }
            QMenu::item:selected { background-color: #00bcd4; color: white; }
        """)
        action_up = menu.addAction("⬆️ Di chuyển Lên")
        action_down = menu.addAction("⬇️ Di chuyển Xuống")
        action_top = menu.addAction("⏫ Lên Trên cùng")
        action_bottom = menu.addAction("⏬ Xuống Dưới cùng")
        menu.addSeparator()
        action_edit = menu.addAction("✏️ Sửa Thiết Lập")
        action_delete = menu.addAction("❌ Xóa khỏi hàng đợi")
        
        if row == 0:
            action_up.setEnabled(False)
            action_top.setEnabled(False)
        if row == self.list_queue.count() - 1:
            action_down.setEnabled(False)
            action_bottom.setEnabled(False)
        
        action = menu.exec(self.list_queue.mapToGlobal(pos))
        
        if action == action_delete:
            self.list_queue.takeItem(row)
            self.render_queue.pop(row)
            self.update_queue_ui()
        elif action == action_up:
            self.render_queue[row], self.render_queue[row-1] = self.render_queue[row-1], self.render_queue[row]
            item = self.list_queue.takeItem(row)
            self.list_queue.insertItem(row - 1, item)
            self.list_queue.setCurrentRow(row - 1)
            self.update_queue_ui()
        elif action == action_down:
            self.render_queue[row], self.render_queue[row+1] = self.render_queue[row+1], self.render_queue[row]
            item = self.list_queue.takeItem(row)
            self.list_queue.insertItem(row + 1, item)
            self.list_queue.setCurrentRow(row + 1)
            self.update_queue_ui()
        elif action == action_top:
            task = self.render_queue.pop(row)
            self.render_queue.insert(0, task)
            item = self.list_queue.takeItem(row)
            self.list_queue.insertItem(0, item)
            self.list_queue.setCurrentRow(0)
            self.update_queue_ui()
        elif action == action_bottom:
            task = self.render_queue.pop(row)
            self.render_queue.append(task)
            item = self.list_queue.takeItem(row)
            self.list_queue.insertItem(self.list_queue.count(), item)
            self.list_queue.setCurrentRow(self.list_queue.count() - 1)
            self.update_queue_ui()
        elif action == action_edit:
            if getattr(self, 'is_rendering_queue', False):
                QMessageBox.warning(self, "Cảnh Báo", "Đang render, không thể sửa thiết lập của hàng đợi.")
                return
            
            task = self.render_queue[row]
            
            out_dir_display = task['settings']['out_dir']
            import re
            old_safe_name = re.sub(r'[\\/*?:"<>|]', "", task['novel_name']).strip()
            if old_safe_name and out_dir_display.replace('\\', '/').rstrip('/').endswith(old_safe_name):
                out_dir_display = os.path.dirname(out_dir_display)
                
            source_folder = os.path.basename(task.get('source_dir', '').rstrip('/\\'))
            dialog = ExportDialog(out_dir_display, task['novel_name'], parent=self, is_edit=True, folder_name=source_folder)
            
            task_src = task.get('source_dir', '')
            task_audio_kbps = None
            task_audio_info = ""
            task_bg_info = None
            if task_src and os.path.exists(task_src):
                sample_audios = []
                for ext in ['*.wav', '*.mp3', '*.m4a']:
                    sample_audios.extend(glob.glob(os.path.join(task_src, ext)))
                if sample_audios:
                    task_audio_kbps, task_audio_info = detect_audio_bitrate_from_file(sample_audios[0])
                v_dir = os.path.join(task_src, "Videonen")
                if os.path.exists(v_dir):
                    bg_candidates = [
                        os.path.join(v_dir, f) for f in os.listdir(v_dir)
                        if os.path.splitext(f.lower())[1] in ('.mp4', '.mkv', '.mov', '.webm', '.avi', '.ts')
                        and 'intro' not in f.lower()
                    ]
                    if bg_candidates:
                        task_bg_info = probe_video_file(bg_candidates[0])

            if task_bg_info:
                dialog.set_detected_bg_info(task_bg_info, auto_apply=False)

            if 'ui_settings' in task:
                ui_s = task['ui_settings']
                dialog.combo_res.setCurrentText(ui_s.get('res', "1080P"))
                dialog.set_bitrate(ui_s.get('bitrate', "Khuyến nghị (Recommended)"), ui_s.get('bitrate_kbps', None))
                dialog.combo_audio_bitrate.setCurrentText(ui_s.get('audio_bitrate', "320 kbps (Tối đa / Phòng thu - Khuyên dùng)"))
                dialog.combo_codec.setCurrentText(ui_s.get('codec', "H.264 (NVENC)"))
                dialog.combo_fmt.setCurrentText(ui_s.get('fmt', "MP4"))
                dialog.combo_fps.setCurrentText(ui_s.get('fps', "24"))
                dialog.name_input.setText(ui_s.get('raw_name_input', ui_s.get('prefix', task['novel_name'])))
                dialog.set_naming_options(
                    genre=ui_s.get('genre', task['settings'].get('genre', '')),
                    part_label=ui_s.get('part_label', task['settings'].get('part_label', 'Phần')),
                    bracket_style=ui_s.get('bracket_style', task['settings'].get('bracket_style', 'none')),
                    separator=ui_s.get('separator', task['settings'].get('separator', ' - ')),
                    include_genre=ui_s.get('include_genre', task['settings'].get('include_genre', False))
                )
                if task_audio_kbps:
                    dialog.set_detected_audio_bitrate(task_audio_kbps, task_audio_info, force_override=False)
            elif task_audio_kbps:
                dialog.set_detected_audio_bitrate(task_audio_kbps, task_audio_info, force_override=True)
            
            if dialog.exec():
                new_settings = dialog.get_settings()
                effective_novel_name = new_settings['name_prefix']
                source_folder = os.path.basename(task.get('source_dir', '').rstrip('/\\'))
                folder_to_use = source_folder if source_folder else task['novel_name']
                safe_folder_name = re.sub(r'[\\/*?:"<>|]', "", folder_to_use).strip()
                if not safe_folder_name: safe_folder_name = "AudioBook"
                
                if not new_settings['out_dir'].replace('\\', '/').rstrip('/').endswith(safe_folder_name):
                    new_settings['out_dir'] = os.path.join(new_settings['out_dir'], safe_folder_name)
                    
                task['settings'] = new_settings
                task['novel_name'] = folder_to_use
                task['is_completed'] = new_settings.get('is_completed', False) or is_story_completed(folder_to_use, task.get('source_dir', ''), effective_novel_name)
                task['ui_settings'] = {
                    "res": dialog.combo_res.currentText(),
                    "bitrate": dialog.combo_bitrate.currentText(),
                    "bitrate_kbps": dialog.spin_bitrate.value(),
                    "audio_bitrate": dialog.combo_audio_bitrate.currentText(),
                    "codec": dialog.combo_codec.currentText(),
                    "fmt": dialog.combo_fmt.currentText(),
                    "fps": dialog.combo_fps.currentText(),
                    "prefix": effective_novel_name,
                    "raw_name_input": dialog.name_input.text().strip(),
                    "genre": new_settings.get('genre', ''),
                    "part_label": new_settings.get('part_label', 'Phần'),
                    "bracket_style": new_settings.get('bracket_style', 'none'),
                    "separator": new_settings.get('separator', ' - '),
                    "include_genre": new_settings.get('include_genre', False)
                }
                
                total_dur = sum(p['time'] for p in task['parts_to_render'])
                try:
                    bitrate_kbps = int(new_settings['bitrate'].replace('k', ''))
                except:
                    bitrate_kbps = 1000
                try:
                    a_kbps = int(new_settings.get('audio_bitrate', '320k').replace('k', ''))
                except:
                    a_kbps = 320
                est_size_gb = (total_dur * (bitrate_kbps + a_kbps)) / 8192 / 1024
                
                genre_tag = f"[{new_settings['genre']}] " if new_settings.get('genre') else ""
                item_text = f"{genre_tag}[{effective_novel_name}] {len(task['parts_to_render'])} Phần | Dài {total_dur/3600:.1f}h | {dialog.combo_res.currentText()} | Ước tính: ~{est_size_gb:.2f} GB"
                self.list_queue.item(row).setText(item_text)
                self.update_queue_ui()

    def update_queue_ui(self):
        total_dur = 0.0
        total_size_gb = 0.0
        for task in self.render_queue:
            dur = sum(p['time'] for p in task['parts_to_render'])
            total_dur += dur
            try:
                bitrate_kbps = int(task['settings']['bitrate'].replace('k', ''))
            except:
                bitrate_kbps = 1000
            try:
                a_kbps = int(task['settings'].get('audio_bitrate', '320k').replace('k', ''))
            except:
                a_kbps = 320
            total_size_gb += (dur * (bitrate_kbps + a_kbps)) / 8192 / 1024
            
        self.lbl_queue_info.setText(f"Tổng: {total_dur/3600:.1f}h | ~ {total_size_gb:.2f} GB")
        
        if len(self.render_queue) > 0:
            self.btn_render.setText("▶ RENDER DANH SÁCH HÀNG ĐỢI")
        else:
            self.btn_render.setText("▶ RENDER PHẦN Ở TRÊN")

    def on_render_btn_clicked(self):
        if not self.render_queue:
            self.add_to_queue()
            if not self.render_queue:
                return # Người dùng hủy dialog
        self.start_queue_render()

    def add_to_queue(self):
        if not self.calculated_parts:
            # Tự động hỗ trợ nạp Lịch Sử Cũ nếu có sẵn
            calc_log_path = ""
            if hasattr(self, 'dir_input') and self.dir_input.text():
                calc_log_path = os.path.join(self.dir_input.text(), "dulieuedit", "lich_su_chia_phan.txt")
            if calc_log_path and os.path.exists(calc_log_path):
                reply = QMessageBox.question(
                    self, "Chưa Phân Phần",
                    "Bạn chưa bấm Tính Toán, nhưng truyện này đã có 'Lịch Sử Cũ'!\n\nBạn có muốn tự động Tải Lịch Sử Cũ để đưa vào Hàng Đợi không?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply == QMessageBox.StandardButton.Yes:
                    self.load_history_parts_only()
                    if not self.calculated_parts:
                        return
                else:
                    return
            else:
                QMessageBox.warning(self, "Lỗi", "Vui lòng bấm 'Tính Toán Phân Phần' hoặc 'Load Lịch Sử Cũ' trước!")
                return
            
        for task in self.render_queue:
            if task['source_dir'] == self.dir_input.text():
                QMessageBox.warning(self, "Lỗi", "Truyện này đã có trong hàng đợi!")
                return
        
        # === RE-SCAN Videonen MỖI LẦN THÊM VÀO HÀNG ĐỢI ===
        source_dir = self.dir_input.text()
        saved_start_spin = self.spin_start_part.value() if hasattr(self, 'spin_start_part') else 1
        self.scan_directory(source_dir)
        if hasattr(self, 'spin_start_part'):
            self.spin_start_part.setValue(saved_start_spin)
        
        if not self.intro_path:
            QMessageBox.warning(self, "Lỗi Render", "Vui lòng bổ sung file intro.mp4 vào thư mục Videonen!")
            return
            
        # Parse 'Chỉ render phần' sớm
        specific_parts_text = self.txt_specific_parts.text().strip() if hasattr(self, 'txt_specific_parts') else ""
        allowed_parts = set()
        if specific_parts_text:
            try:
                for p_str in specific_parts_text.split(','):
                    p_str = p_str.strip()
                    if not p_str: continue
                    if '-' in p_str:
                        start, end = map(int, p_str.split('-'))
                        allowed_parts.update(range(start, end + 1))
                    else:
                        allowed_parts.add(int(p_str))
            except:
                QMessageBox.warning(self, "Lỗi", "Định dạng 'Chỉ render phần' không hợp lệ! Vui lòng nhập định dạng đúng, VD: 1,3,5-7")
                return

        # Chỉ kiểm tra nền cho các phần THỰC SỰ ĐƯỢC CHỌN RENDER
        target_render_parts = [p for i, p in enumerate(self.calculated_parts)
                               if not allowed_parts or p.get('part_num', i + 1) in allowed_parts]
        if not target_render_parts:
            QMessageBox.warning(self, "Lỗi", f"Không có phần nào được chọn để render khớp với 'Chỉ render phần': {specific_parts_text}!")
            return

        missing_bg_parts = []
        for p in target_render_parts:
            part_num = p.get('part_num', 1)
            bg_name = p.get('bg_name', '')
            bg_path_m, bg_name_m = match_bg_for_part(part_num, self.bg_videos, preferred_bg_name=bg_name)
            p['bg_path'] = bg_path_m
            p['bg_name'] = bg_name_m
            if not bg_path_m:
                missing_bg_parts.append(part_num)

        if missing_bg_parts:
            QMessageBox.warning(self, "Lỗi Render", f"Thiếu Video Nền cho Phần: {', '.join(map(str, missing_bg_parts))}.\n\nVui lòng bổ sung vào thư mục Videonen.")
            return
            
        # Dừng Preview nếu đang phát
        self.audio_player.stop()
        self.video_player_intro.stop()
        self.video_player_bg.stop()
        
        default_export_dir = getattr(self, 'last_export_dir', "")
        if default_export_dir:
            import re
            cur_safe_name = re.sub(r'[\\/*?:"<>|]', "", self.folder_name).strip()
            norm_last = os.path.normpath(default_export_dir)
            if cur_safe_name and os.path.basename(norm_last).lower() == cur_safe_name.lower():
                default_export_dir = os.path.dirname(norm_last)
        if not default_export_dir:
            # Lấy thư mục cha (Thư mục tổng) thay vì thư mục truyện con để không bị lồng 2 lần
            default_export_dir = os.path.dirname(self.dir_input.text().rstrip('/\\')) or self.dir_input.text()
            
        initial_genre = getattr(self, 'last_export_genre', "")
        
        dialog = ExportDialog(default_export_dir, "", self, folder_name=self.folder_name)
        
        # Thiết lập các lựa chọn đã lưu
        dialog.combo_res.setCurrentText(getattr(self, 'last_export_res', "1080P"))
        dialog.set_bitrate(getattr(self, 'last_export_bitrate', "Khuyến nghị (Recommended)"), getattr(self, 'last_export_bitrate_kbps', None))
        dialog.combo_audio_bitrate.setCurrentText(getattr(self, 'last_export_audio_bitrate', "320 kbps (Tối đa / Phòng thu - Khuyên dùng)"))
        dialog.combo_codec.setCurrentText(getattr(self, 'last_export_codec', "H.264 (NVENC)"))
        dialog.combo_fmt.setCurrentText(getattr(self, 'last_export_fmt', "MP4"))
        
        # Tự động đồng bộ Bitrate âm thanh nhận diện từ thư mục nguồn
        if getattr(self, 'detected_audio_bitrate', None):
            dialog.set_detected_audio_bitrate(self.detected_audio_bitrate, getattr(self, 'detected_audio_info', ""), force_override=True)
        if getattr(self, 'detected_bg_info', None):
            dialog.set_detected_bg_info(self.detected_bg_info, auto_apply=True)
        dialog.set_naming_options(
            genre=initial_genre,
            part_label=getattr(self, 'last_export_part_label', "Phần"),
            bracket_style=getattr(self, 'last_export_bracket_style', "none"),
            separator=getattr(self, 'last_export_separator', " - "),
            include_genre=getattr(self, 'last_export_include_genre', False)
        )
        
        if not dialog.exec():
            return
            
        settings = dialog.get_settings()
        
        # Lưu lại thiết lập xuất
        self.last_export_dir = settings['out_dir']
        self.last_export_res = dialog.combo_res.currentText()
        self.last_export_bitrate = dialog.combo_bitrate.currentText()
        self.last_export_bitrate_kbps = dialog.spin_bitrate.value()
        self.last_export_audio_bitrate = dialog.combo_audio_bitrate.currentText()
        self.last_export_codec = dialog.combo_codec.currentText()
        self.last_export_fmt = dialog.combo_fmt.currentText()
        self.last_export_genre = settings.get('genre', '')
        self.last_export_part_label = settings.get('part_label', 'Phần')
        self.last_export_bracket_style = settings.get('bracket_style', 'none')
        self.last_export_separator = settings.get('separator', ' - ')
        self.last_export_include_genre = settings.get('include_genre', False)
        self.save_settings()
        
        effective_novel_name = settings['name_prefix']
        
        # Tạo thư mục con theo tên truyện (chỉ nối nếu out_dir chưa kết thúc bằng tên truyện)
        import re
        safe_folder_name = re.sub(r'[\\/*?:"<>|]', "", self.folder_name).strip()
        if not safe_folder_name:
            safe_folder_name = "AudioBook"
        norm_out = os.path.normpath(settings['out_dir'])
        if os.path.basename(norm_out).lower() != safe_folder_name.lower():
            settings['out_dir'] = os.path.join(norm_out, safe_folder_name)
        else:
            settings['out_dir'] = norm_out
        
        # Tự động tạo thư mục xuất nếu chưa tồn tại
        try:
            os.makedirs(settings['out_dir'], exist_ok=True)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi Export", f"Không thể tạo thư mục xuất: {e}")
            return
        
        # 2. Filter parts and skip existing files
        prefix = settings['name_prefix']
        total_calc_parts = self.calculated_parts[-1].get('last_story_part_num', self.calculated_parts[-1]['part_num']) if self.calculated_parts else len(self.calculated_parts)
        is_story_comp = settings.get('is_completed') or is_story_completed(self.folder_name, self.dir_input.text(), prefix)
        existing_parts = []
        for i, part in enumerate(self.calculated_parts):
            part_num = part.get('part_num', i + 1)
            if allowed_parts and part_num not in allowed_parts:
                continue
            ext = settings['ext']
            is_last = part.get('is_last_part', (part_num == total_calc_parts))
            call_settings = dict(settings)
            call_settings.update({
                'is_last_part': is_last,
                'is_completed': is_story_comp,
                'source_dir': self.dir_input.text(),
                'folder_name': self.folder_name
            })
            out_file = format_output_filename(
                settings['out_dir'], prefix, part_num, ext,
                **call_settings
            )
            if os.path.exists(out_file):
                existing_parts.append(part_num)
                
        skip_existing = True
        if existing_parts:
            msgBox = QMessageBox(self)
            msgBox.setIcon(QMessageBox.Icon.Question)
            msgBox.setWindowTitle("File Đã Tồn Tại")
            
            if len(existing_parts) > 5:
                parts_str = ", ".join(map(str, existing_parts[:5])) + f", và {len(existing_parts)-5} phần khác"
            else:
                parts_str = ", ".join(map(str, existing_parts))
                
            msgBox.setText(f"Phát hiện {len(existing_parts)} Phần đã có file thành phẩm trong ổ cứng (Phần: {parts_str}).\n\nBạn muốn BỎ QUA (Skip) hay GHI ĐÈ (Render lại từ đầu)?")
            btn_skip = msgBox.addButton("Bỏ Qua", QMessageBox.ButtonRole.AcceptRole)
            btn_overwrite = msgBox.addButton("Ghi Đè", QMessageBox.ButtonRole.DestructiveRole)
            btn_cancel = msgBox.addButton("Hủy", QMessageBox.ButtonRole.RejectRole)
            
            msgBox.exec()
            if msgBox.clickedButton() == btn_cancel:
                return
            elif msgBox.clickedButton() == btn_overwrite:
                skip_existing = False

        parts_to_render = []
        skipped_count = 0
        
        for i, part in enumerate(self.calculated_parts):
            part_num = part.get('part_num', i + 1)
            
            if allowed_parts and part_num not in allowed_parts:
                continue
                
            ext = settings['ext']
            is_last = part.get('is_last_part', (part_num == total_calc_parts))
            call_settings = dict(settings)
            call_settings.update({
                'is_last_part': is_last,
                'is_completed': is_story_comp,
                'source_dir': self.dir_input.text(),
                'folder_name': self.folder_name
            })
            out_file = format_output_filename(
                settings['out_dir'], prefix, part_num, ext,
                **call_settings
            )
            
            if os.path.exists(out_file) and skip_existing:
                continue
                
            parts_to_render.append(part)
            
        if not parts_to_render:
            QMessageBox.information(self, "Trống", "Không có phần nào để render (đã bỏ qua các phần tồn tại)!")
            return
            
        amf_val = self.spin_amf_th.value() if hasattr(self, 'spin_amf_th') and self.spin_amf_th else 0
        nvenc_val = self.spin_nvenc_th.value() if self.spin_nvenc_th else 0
        qsv_val = self.spin_qsv_th.value() if self.spin_qsv_th else 0
        cpu_val = self.spin_cpu_th.value()
        
        if nvenc_val == 0 and qsv_val == 0 and amf_val == 0 and cpu_val == 0:
            QMessageBox.warning(self, "Lỗi Render", "Tất cả luồng render đều bằng 0. Vui lòng tăng luồng trước khi Xuất.")
            return

        total_dur = sum(p['time'] for p in parts_to_render)
        try:
            bitrate_kbps = int(settings['bitrate'].replace('k', ''))
        except:
            bitrate_kbps = 1000
        try:
            a_kbps = int(settings.get('audio_bitrate', '320k').replace('k', ''))
        except:
            a_kbps = 320
            
        est_size_mb = (total_dur * (bitrate_kbps + a_kbps)) / 8192
        est_size_gb = est_size_mb / 1024
        
        task = {
            "novel_name": self.folder_name,
            "source_dir": self.dir_input.text(),
            "parts_to_render": parts_to_render,
            "intro_path": self.intro_path,
            "settings": settings,
            "is_completed": settings.get('is_completed', False) or is_story_comp,
            "last_story_part_num": total_calc_parts,
            "ui_settings": {
                "res": dialog.combo_res.currentText(),
                "bitrate": dialog.combo_bitrate.currentText(),
                "bitrate_kbps": dialog.spin_bitrate.value(),
                "audio_bitrate": dialog.combo_audio_bitrate.currentText(),
                "codec": dialog.combo_codec.currentText(),
                "fmt": dialog.combo_fmt.currentText(),
                "fps": dialog.combo_fps.currentText(),
                "prefix": effective_novel_name,
                "raw_name_input": dialog.name_input.text().strip(),
                "genre": settings.get('genre', ''),
                "part_label": settings.get('part_label', 'Phần'),
                "bracket_style": settings.get('bracket_style', 'none'),
                "separator": settings.get('separator', ' - '),
                "include_genre": settings.get('include_genre', False)
            },
            "cpu_val": cpu_val,
            "nvenc_val": nvenc_val,
            "qsv_val": qsv_val,
            "amf_val": amf_val,
            "mode": self.combo_mode.currentIndex(),
            "cpu_cores": self.slider_cpu.value(),
            "ram_gb": self.slider_ram.value(),
            "limit_active_parts": self.chk_limit_parts.isChecked(),
            "max_active_parts": self.spin_limit_parts.value()
        }
        
        self.render_queue.append(task)
        
        # Ghi Blueprint xuống ổ cứng (Lúc này mới chính thức chốt)
        if hasattr(self, 'pending_blueprint_lines') and self.pending_blueprint_lines:
            calc_log_path = os.path.join(self.dir_input.text(), "dulieuedit", "lich_su_chia_phan.txt")
            try:
                os.makedirs(os.path.dirname(calc_log_path), exist_ok=True)
                with open(calc_log_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(self.pending_blueprint_lines) + "\n")
                self.pending_blueprint_lines = []
            except:
                pass
        
        genre_tag = f"[{settings['genre']}] " if settings.get('genre') else ""
        item_text = f"{genre_tag}[{effective_novel_name}] {len(parts_to_render)} Phần | Dài {total_dur/3600:.1f}h | {dialog.combo_res.currentText()} | Ước tính: ~{est_size_gb:.2f} GB"
        self.list_queue.addItem(item_text)
        
        self.calculated_parts = []
        self.txt_parts.clear()
        self.txt_parts.append("✅ Đã thêm vào hàng đợi (Đã cập nhật Kế Hoạch Ảo)! Chọn thư mục truyện khác và tính toán tiếp.")
        self.update_queue_ui()
        if hasattr(self, 'btn_toggle_queue') and not self.btn_toggle_queue.isChecked():
            self.btn_toggle_queue.setChecked(True)
            if hasattr(self, 'gb_queue'):
                self.gb_queue.setVisible(True)

    def start_queue_render(self):
        if not self.render_queue:
            QMessageBox.warning(self, "Trống", "Hàng đợi đang trống. Vui lòng bấm 'Tính Toán' và 'Thêm vào Hàng Đợi' trước!")
            return
            
        self.is_rendering_queue = True
        self.btn_add_queue.setEnabled(False)
        self.btn_render.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.btn_pause.setEnabled(True)
        self.btn_pause.setText("⏸ TẠM DỪNG")
        if hasattr(self, 'btn_calc'): self.btn_calc.setEnabled(False)
        if hasattr(self, 'btn_load'): self.btn_load.setEnabled(False)
        
        self.process_next_queue_item()

    def process_next_queue_item(self):
        if not self.render_queue or not self.is_rendering_queue:
            self.btn_add_queue.setEnabled(True)
            self.btn_render.setEnabled(True)
            self.btn_cancel.setEnabled(False)
            self.btn_pause.setEnabled(False)
            self.btn_pause.setText("⏸ TẠM DỪNG")
            if hasattr(self, 'btn_calc'): self.btn_calc.setEnabled(True)
            if hasattr(self, 'btn_load'): self.btn_load.setEnabled(True)
            self.progress_bar.setValue(100)
            self.lbl_eta.setText("Trạng thái: Hoàn tất tất cả")
            self.save_settings()
            QMessageBox.information(self, "Xong Tất Cả", "🎉 Đã hoàn tất TOÀN BỘ danh sách hàng đợi!")
            self.update_queue_ui()
            return
            
        task = self.render_queue.pop(0)
        self._current_render_task = task  # Giữ lại task đang render để lưu lịch sử khi thoát giữa chừng
        
        if self.list_queue.count() > 0:
            self.list_queue.takeItem(0)
            
        self.update_queue_ui()
        self.save_settings()  # Lưu ngay sau khi pop để bảo vệ task đang render dở
            
        self.folder_name = task['novel_name']
        self.dir_input.setText(task['source_dir'])
        self.intro_path = task['intro_path']
        
        parts_to_render = task['parts_to_render']
        source_name = os.path.basename(task.get('source_dir', '').rstrip('/\\'))
        
        # Lọc bỏ các phần đã xuất xong trên ổ cứng (Fix bug: render lại từ phần 1 khi load hàng đợi cũ)
        settings = task['settings']
        task_is_completed = task.get('is_completed', False) or settings.get('is_completed', False) or is_story_completed(task.get('novel_name', ''), task.get('source_dir', ''))
        task_last_part = task.get('last_story_part_num', 0)
        original_count = len(parts_to_render)
        filtered_parts = []
        skipped_parts = []
        for p in parts_to_render:
            part_num = p.get('part_num', 0)
            is_last = p.get('is_last_part', False) or (task_last_part > 0 and part_num == task_last_part) or (part_num == len(parts_to_render))
            call_settings = dict(settings)
            call_settings.update({
                'is_last_part': is_last,
                'is_completed': task_is_completed,
                'source_dir': task.get('source_dir', ''),
                'folder_name': task.get('novel_name', '')
            })
            out_file = format_output_filename(
                settings['out_dir'], settings['name_prefix'], part_num, settings['ext'],
                **call_settings
            )
            if os.path.exists(out_file):
                skipped_parts.append(part_num)
            else:
                filtered_parts.append(p)
        
        if skipped_parts:
            self.txt_log.append(f"⏭️ Bỏ qua {len(skipped_parts)} phần đã xuất: {', '.join(map(str, skipped_parts))}")
            parts_to_render = filtered_parts
            task['parts_to_render'] = parts_to_render
        
        if not parts_to_render:
            self.txt_log.append(f"✅ [{task['novel_name']}] Tất cả các phần đã được xuất trước đó. Bỏ qua!")
            self._current_render_task = None
            self.process_next_queue_item()
            return
        
        # === VALIDATE DỮ LIỆU TRƯỚC KHI RENDER (Chặn lỗi "Error opening input file .") ===
        # Quét lại Videonen để sửa bg_path bị mất (do tắt mở launcher hoặc di chuyển thư mục)
        source_dir = task.get('source_dir', '')
        v_dir = os.path.join(source_dir, "Videonen")
        available_bg_videos = []
        available_intro = ""
        if os.path.exists(v_dir):
            import re as _re
            bg_list_names = []
            for fname in os.listdir(v_dir):
                if fname.lower().endswith(".mp4"):
                    if fname.lower().endswith("intro.mp4"):
                        available_intro = os.path.join(v_dir, fname)
                    else:
                        name_only = os.path.splitext(fname)[0]
                        numbers = _re.findall(r'\d+', name_only)
                        if numbers and int(numbers[-1]) == 0:
                            available_intro = os.path.join(v_dir, fname)
                        else:
                            bg_list_names.append(fname)
            def _bg_sort_key(filename):
                name_only = os.path.splitext(filename)[0]
                numbers = _re.findall(r'\d+', name_only)
                return int(numbers[-1]) if numbers else 0
            bg_list_names.sort(key=_bg_sort_key)
            available_bg_videos = [os.path.join(v_dir, b) for b in bg_list_names]
        
        # Sửa intro_path nếu cần
        intro_path = task.get('intro_path', '')
        if not intro_path or not os.path.exists(intro_path):
            if available_intro:
                task['intro_path'] = available_intro
                intro_path = available_intro
                self.txt_log.append(f"🔧 Đã tự động tìm lại Intro: {os.path.basename(intro_path)}")
        
        # Sửa bg_path cho từng part nếu cần
        invalid_parts = []
        for p in parts_to_render:
            bg_path = p.get('bg_path', '')
            part_num = p.get('part_num', 0)
            if not bg_path or not os.path.exists(bg_path):
                bg_path_found, bg_name_found = match_bg_for_part(part_num, available_bg_videos, preferred_bg_name=p.get('bg_name'))
                if bg_path_found and os.path.exists(bg_path_found):
                    p['bg_path'] = bg_path_found
                    p['bg_name'] = bg_name_found
                    self.txt_log.append(f"🔧 Đã tự động tìm lại Video Nền cho Phần {part_num}: {os.path.basename(p['bg_path'])}")
                else:
                    invalid_parts.append(part_num)
            # Kiểm tra audio files
            for f_audio in p.get('files', []):
                if not os.path.exists(f_audio):
                    invalid_parts.append(part_num)
                    break
        
        if invalid_parts:
            err_msg = f"❌ [{task['novel_name']}] Thiếu dữ liệu cho Phần: {', '.join(map(str, set(invalid_parts)))}. Bỏ qua truyện này!"
            self.txt_log.append(err_msg)
            print(err_msg)
            self._current_render_task = None
            self.render_finished(False, err_msg)
            return
        # === HẾT VALIDATE ===
        
        # Log terminal
        if skipped_parts:
            print(f"\nbắt đầu xuất : {source_name} - {len(parts_to_render)} phần (đã bỏ qua {len(skipped_parts)} phần xuất rồi)")
        else:
            print(f"\nbắt đầu xuất : {source_name} - {len(parts_to_render)} phần")
        
        self.txt_log.append(f"\n==========================================")
        self.txt_log.append(f"🚀 BẮT ĐẦU RENDER: {self.folder_name} ({len(parts_to_render)} phần)")
        self.txt_log.append(f"==========================================")
            
        self.progress_bar.setValue(0)
        self.render_logs = {}
        self._current_render_source_name = source_name  # Lưu tên thư mục gốc cho live block
        self._live_block_start = -1  # anchor vị trí block tiến độ động
        free_process_memory()
        
        if hasattr(self, 'worker') and self.worker and self.worker.isRunning():
            self.worker.wait(5000)
            
        self.worker = AdvancedRenderWorker(
            parts_to_render,
            task['intro_path'],
            task['cpu_cores'],
            task['ram_gb'],
            task['mode'],
            task['settings'],
            task['source_dir'],
            task['cpu_val'],
            task['nvenc_val'],
            task['qsv_val'],
            task['amf_val'],
            task.get('limit_active_parts', True),
            task.get('max_active_parts', 1),
            parent=self
        )
        self.worker.last_story_part_num = task.get('last_story_part_num', 0)
        self.worker.is_story_completed_flag = task_is_completed
        self.worker.progress_signal.connect(self.update_progress)
        self.worker.finished_signal.connect(self.render_finished)
        self.worker.start()
        
    def _refresh_live_block(self):
        """Xóa block tiến độ động cũ và ghi lại, không đụng static history."""
        from PyQt6.QtGui import QTextCursor
        lines = [self.render_logs[k] for k in sorted(self.render_logs.keys())]
        source_name = getattr(self, '_current_render_source_name', '')
        part_tags = []
        if hasattr(self, 'worker') and self.worker and hasattr(self.worker, 'part_progress'):
            try:
                active_parts = sorted(list(set(int(k.split('_')[0]) for k in self.render_logs.keys() if '_' in k)))
                for p_num in active_parts:
                    p_pct = self.worker.part_progress.get(p_num, 0.0)
                    part_tags.append(f"Phần {p_num}: {p_pct:.1f}%")
            except Exception:
                pass
                    
        part_info = f" [{' | '.join(part_tags)}]" if part_tags else ""
        header = f"--- Tiến độ Trực tiếp | đang xuất: {source_name}{part_info} ---" if source_name else f"--- Tiến độ Trực tiếp{part_info} ---"
        new_block = "\n\n" + header + "\n" + "\n".join(lines) if lines else ""

        cursor = self.txt_log.textCursor()
        doc = self.txt_log.document()
        doc_len = doc.characterCount()

        if self._live_block_start >= 0 and self._live_block_start <= doc_len:
            # Chọn từ vị trí đầu block đến hết tài liệu rồi thay thế
            cursor.setPosition(self._live_block_start)
            cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
            cursor.removeSelectedText()
        else:
            # Lần đầu tiên: ghi anchor vào cuối document hiện tại
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self._live_block_start = cursor.position()

        if new_block:
            cursor.insertText(new_block)

        # Giữ scroll bar ở cuối mà không re-render toàn bộ
        scroll = self.txt_log.verticalScrollBar()
        scroll.setValue(scroll.maximum())

    def update_progress(self, percent, log_msg, eta):
        if percent > 0 or (percent == 0 and eta):
            self.progress_bar.setValue(min(100, max(0, percent)))
        if eta:
            self.lbl_eta.setText(eta)
        
        if not log_msg:
            return
            
        now = datetime.datetime.now().strftime("%H:%M:%S")
        prefix = f"[{now}]"
        
        # In log ra terminal có thêm thông tin RAM
        import psutil
        ram_mb = psutil.Process().memory_info().rss / (1024 * 1024)
        term_prefix = f"[{now}] [RAM: {ram_mb:.1f}MB]"
        
        if "Đang render" in log_msg and "[Phần " in log_msg:
            try:
                part_num = int(log_msg.split("[Phần ")[1].split("]")[0])
                
                # Cập nhật riêng từng Segment nếu có
                if "Seg" in log_msg:
                    seg_num = int(log_msg.split("Seg ")[1].split(":")[0])
                    log_key = f"{part_num:03d}_{seg_num:03d}"
                else:
                    log_key = f"{part_num:03d}_999"
                    
                self.render_logs[log_key] = f"{term_prefix}  {log_msg}"
                self._refresh_live_block()
                # Không in ra terminal để giữ terminal sạch sẽ như bản V28 cũ
                return
            except:
                pass
                
        # Các log trạng thái khác (Chuẩn bị, Gom Audio, Đã xuất xong) -> append thẳng vào history
        print(f"{term_prefix}  {log_msg}")
        
        # Nếu đã xong 1 phần, dọn dẹp các dòng tiến độ động của phần đó cho đỡ rối mắt
        if "Đã xuất xong!" in log_msg:
            try:
                part_num = int(log_msg.split("[Phần ")[1].split("]")[0])
                keys_to_delete = [k for k in self.render_logs.keys() if k.startswith(f"{part_num:03d}_")]
                for k in keys_to_delete:
                    del self.render_logs[k]
            except:
                pass

        # Xóa live block trước, append log tĩnh vào history, rồi vẽ lại live block
        from PyQt6.QtGui import QTextCursor
        cursor = self.txt_log.textCursor()
        doc_len = self.txt_log.document().characterCount()
        if self._live_block_start >= 0 and self._live_block_start <= doc_len:
            cursor.setPosition(self._live_block_start)
            cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
            cursor.removeSelectedText()
            self._live_block_start = -1  # reset, sẽ được đặt lại sau append

        # Append dòng log tĩnh
        self.txt_log.append(f"{prefix}  {log_msg}")

        # Cập nhật anchor sau khi append
        cursor2 = self.txt_log.textCursor()
        cursor2.movePosition(QTextCursor.MoveOperation.End)
        self._live_block_start = cursor2.position()

        # Vẽ lại live block nếu còn dòng động
        self._refresh_live_block()
        
        scroll = self.txt_log.verticalScrollBar()
        scroll.setValue(scroll.maximum())
        
    def cancel_render(self):
        if self.worker:
            self.is_rendering_queue = False
            self.worker.is_cancelled = True
            self.txt_log.append("ĐANG HỦY... Đợi FFmpeg dừng lại.")
            self.btn_cancel.setEnabled(False)
            self.btn_pause.setEnabled(False)
            
            # Ép ngắt toàn bộ tiến trình để chống deadlock read(1)
            if self.worker.is_paused:
                self.worker.resume()
            with self.worker.processes_lock:
                for p in self.worker.active_processes:
                    try: p.kill() 
                    except: pass

    def toggle_pause(self):
        if not self.worker: return
        
        if self.worker.is_paused:
            self.worker.resume()
            self.btn_pause.setText("⏸ TẠM DỪNG")
            self.btn_pause.setStyleSheet("QPushButton { background-color: #f57c00; color: white; font-weight: bold; border-radius: 4px; padding: 4px 12px; } QPushButton:hover { background-color: #fb8c00; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
            self.txt_log.append("▶ Đã tiếp tục tiến trình.")
        else:
            self.worker.pause()
            self.btn_pause.setText("▶ TIẾP TỤC")
            self.btn_pause.setStyleSheet("QPushButton { background-color: #0288d1; color: white; font-weight: bold; border-radius: 4px; padding: 4px 12px; } QPushButton:hover { background-color: #039be5; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
            self.txt_log.append("⏸ Đã tạm dừng tiến trình (tất cả GPU đang tạm nghỉ).")
            
    def render_finished(self, success, msg):
        if hasattr(self, 'worker') and self.worker:
            if self.worker.isRunning():
                self.worker.wait(5000)
            self.worker = None
        self._current_render_task = None  # Xóa task đang render vì đã xong
        self._current_render_source_name = ''
        self.render_logs.clear()
        self._live_block_start = -1
        free_process_memory()
        if success:
            self.progress_bar.setValue(100)
            self.lbl_eta.setText("Trạng thái: Hoàn tất tác vụ")
            self.txt_log.append(f"✅ HOÀN TẤT: {msg}")
            print(f"✅ HOÀN TẤT: {msg}")
            self.save_settings()  # Lưu trạng thái hàng đợi sau mỗi truyện xong
            # Tự động render truyện tiếp theo trong hàng đợi
            self.process_next_queue_item()
        else:
            self.is_rendering_queue = False
            self.btn_add_queue.setEnabled(True)
            self.btn_render.setEnabled(True)
            self.btn_cancel.setEnabled(False)
            self.btn_pause.setEnabled(False)
            self.btn_pause.setText("⏸ TẠM DỪNG")
            self.btn_pause.setStyleSheet("QPushButton { background-color: #f57c00; color: white; font-weight: bold; border-radius: 4px; padding: 4px 12px; } QPushButton:hover { background-color: #fb8c00; } QPushButton:disabled { background-color: #262628; color: #5a5a60; border: 1px solid #38383a; }")
            if hasattr(self, 'btn_calc'): self.btn_calc.setEnabled(True)
            if hasattr(self, 'btn_load'): self.btn_load.setEnabled(True)
            self.lbl_eta.setText("Trạng thái: Đã dừng hoặc lỗi")
            self.txt_log.append(f"❌ DỪNG/LỖI: {msg}")
            print(f"❌ DỪNG/LỖI: {msg}")
            QMessageBox.critical(self, "Lỗi hoặc Bị Hủy", msg)

    def on_benchmark_clicked(self):
        dialog = BenchmarkDialog(self)
        dialog.exec()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AdvancedBatchUI()
    window.show()
    sys.exit(app.exec())
