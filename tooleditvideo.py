# -*- coding: utf-8 -*-
"""
AudioYT Video Background & Typography Editor Pro (CapCut Mini)
Hệ thống biên tập Video Nền & Intro Chuyên Nghiệp - AudioYT Studio
Phiên bản 3.9 Ultra-Smooth (Multi-Track Timeline, Zero Black-Bar & Strict Boundary Lock):
  - TIMELINE ĐA DÒNG (MULTI-ROW TRACKS): Hiển thị đầy đủ từng lớp chữ trên từng dòng riêng biệt
    (Dòng 1: Video Nền, Dòng 2: Chữ 1, Dòng 3: Chữ 2...), không còn bị đè khuất chỉ hiện 2 dòng.
  - KHUNG VIDEO KHÔNG VIỀN ĐEN (ZERO BLACK BARS): Tự động khớp khít khung 16:9 và Center-Crop
    tràn viền 100% cả trên màn hình Preview lẫn khi xuất FFmpeg.
  - KHÓA GIỚI HẠN VIỀN VIDEO (BOUNDARY CLAMPING): Chặn tuyệt đối việc kéo chữ hoặc kéo giãn khung chữ
    vượt ra ngoài 4 cạnh Cố Định (Trái, Phải, Trên, Dưới) của khung video.
Tác giả / Bản quyền: Lâm Chủ Bảo Toàn (lamchubaotoan@gmail.com)
"""

import sys
import os
import re
import time
import math
import json
import shutil
import tempfile
import subprocess
import threading
import concurrent.futures
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Tuple, Dict, Any

# Cấu hình UTF-8 cho Windows
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
        sys.stderr.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    except Exception:
        pass

import cv2
import numpy as np

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QProgressBar, QMessageBox, QToolTip,
    QLineEdit, QTextEdit, QComboBox, QCheckBox, QSlider, QSpinBox,
    QDoubleSpinBox, QFileDialog, QGroupBox, QSplitter, QFrame,
    QScrollArea, QTabWidget, QDialog, QColorDialog, QRadioButton, QButtonGroup,
    QCompleter, QSizePolicy
)
from PyQt6.QtCore import (
    Qt, QTimer, QSize, QPoint, QPointF, QRect, QRectF, pyqtSignal, QObject, QThread,
    QSettings, QElapsedTimer, QEvent, QFileSystemWatcher
)
from PyQt6.QtGui import (
    QFont, QFontDatabase, QFontMetrics, QPixmap, QImage, QColor,
    QPainter, QPen, QBrush, QPainterPath, QCursor, QGuiApplication
)

try:
    import quick_input_helper
    quick_input_helper.enable_quick_input_buttons()
except Exception:
    pass

# =====================================================================
# CONSTANTS & CONFIGURATION
# =====================================================================

WARNING_TEXT_CONTENT = (
    "⚠️ CẢNH BÁO NỘI DUNG & LƯU Ý\n\n"
    "Độ tuổi khuyến nghị: Video chứa các yếu tố và hình ảnh giả tưởng, phù hợp nhất với khán giả từ 16 tuổi trở lên.\n\n"
    "Tính chất hư cấu: Toàn bộ cốt truyện, nhân vật, bối cảnh và sự kiện đều được tạo ra bởi AI, hoàn toàn mang tính chất giải trí và nghệ thuật hư cấu.\n\n"
    "Miễn trừ trách nhiệm: Mọi chi tiết trong video không nhằm phản ánh, ám chỉ hay mô phỏng bất kỳ cá nhân, tổ chức hay sự kiện có thật nào. Mọi sự trùng hợp nếu có đều hoàn toàn là ngẫu nhiên.\n\n"
    "📌 Chú thích:\n\n"
    "Nội dung cốt truyện gốc được giữ nguyên vẹn, các hình ảnh minh họa đi kèm chỉ mang tính bổ trợ trực quan cho trải nghiệm xem.\n\n"
    "Toàn bộ các phần của câu chuyện đều nằm trong danh sách phát (Playlist) đính kèm dưới phần mô tả.\n\n"
    "Chúc bạn có những phút giây trải nghiệm thật thư giãn và tuyệt vời!"
)

CHANNEL_WATERMARK_DEFAULT = "Sɦυ。"

RESOLUTION_RULES = {
    "480P": {"width": 854, "height": 480, "duration": 300.0, "duration_label": "5 phút", "loops": "12 lần/h", "size": "~28 MB", "speed": ">700 FPS"},
    "576P": {"width": 1024, "height": 576, "duration": 240.0, "duration_label": "4 phút", "loops": "15 lần/h", "size": "~30 MB", "speed": "~550 FPS"},
    "720P": {"width": 1280, "height": 720, "duration": 180.0, "duration_label": "3 phút", "loops": "20 lần/h", "size": "~36 MB", "speed": "~450 FPS"},
    "900P": {"width": 1600, "height": 900, "duration": 120.0, "duration_label": "2 phút", "loops": "30 lần/h", "size": "~23 MB", "speed": "~400 FPS"},
    "1080P": {"width": 1920, "height": 1080, "duration": 120.0, "duration_label": "2 phút", "loops": "30 lần/h", "size": "~27 MB", "speed": "~300 FPS"},
    "1440P": {"width": 2560, "height": 1440, "duration": 60.0, "duration_label": "1 phút", "loops": "60 lần/h", "size": "~40 MB", "speed": "~180 FPS"},
    "2160P": {"width": 3840, "height": 2160, "duration": 60.0, "duration_label": "1 phút (30s – 1p)", "loops": "60-120 lần/h", "size": "~60 MB", "speed": "~80 FPS"}
}

BITRATE_MAP = {
    "480P": {"Siêu nhẹ (Ultra Low)": 350, "Rất thấp (Very Low)": 500, "Thấp (Lower)": 750, "Khuyến nghị (Recommended)": 1000, "Cao (Higher)": 1500},
    "576P": {"Siêu nhẹ (Ultra Low)": 450, "Rất thấp (Very Low)": 650, "Thấp (Lower)": 1000, "Khuyến nghị (Recommended)": 1400, "Cao (Higher)": 2000},
    "720P": {"Siêu nhẹ (Ultra Low)": 700, "Rất thấp (Very Low)": 1100, "Thấp (Lower)": 1600, "Khuyến nghị (Recommended)": 2200, "Cao (Higher)": 3200},
    "900P": {"Siêu nhẹ (Ultra Low)": 1000, "Rất thấp (Very Low)": 1500, "Thấp (Lower)": 2200, "Khuyến nghị (Recommended)": 3000, "Cao (Higher)": 4500},
    "1080P": {"Siêu nhẹ (Ultra Low)": 1200, "Rất thấp (Very Low)": 1800, "Thấp (Lower)": 2600, "Khuyến nghị (Recommended)": 3800, "Cao (Higher)": 6000},
    "1440P": {"Siêu nhẹ (Ultra Low)": 2500, "Rất thấp (Very Low)": 3800, "Thấp (Lower)": 5500, "Khuyến nghị (Recommended)": 8000, "Cao (Higher)": 12000},
    "2160P": {"Siêu nhẹ (Ultra Low)": 5000, "Rất thấp (Very Low)": 8000, "Thấp (Lower)": 12000, "Khuyến nghị (Recommended)": 18000, "Cao (Higher)": 26000}
}


# =====================================================================
# CÔNG CỤ CHẤM MÀU TRỰC TIẾP TRÊN MÀN HÌNH (SCREEN EYEDROPPER OVERLAY)
# =====================================================================

class ScreenColorPickerOverlay(QWidget):
    """Lớp phủ toàn màn hình kèm kính lúp phóng đại 7x giúp chấm màu bất kỳ điểm nào trên màn hình."""
    color_picked = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(None)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(True)

        screen = QGuiApplication.primaryScreen()
        if screen:
            v_rect = screen.virtualGeometry()
            self.setGeometry(v_rect)
            self.desktop_pixmap = screen.grabWindow(0, v_rect.x(), v_rect.y(), v_rect.width(), v_rect.height())
            self.desktop_image = self.desktop_pixmap.toImage()
        else:
            self.desktop_pixmap = QPixmap()
            self.desktop_image = QImage()

        self.cursor_pos = self.mapFromGlobal(QCursor.pos())
        self.current_hex = "#ffffff"
        self._update_color_at(self.cursor_pos)

    def _update_color_at(self, pt: QPoint):
        if not self.desktop_image.isNull():
            dpr = self.desktop_pixmap.devicePixelRatio()
            ix = int(max(0, min(self.desktop_image.width() - 1, pt.x() * dpr)))
            iy = int(max(0, min(self.desktop_image.height() - 1, pt.y() * dpr)))
            col = self.desktop_image.pixelColor(ix, iy)
            self.current_hex = col.name()

    def mouseMoveEvent(self, event):
        self.cursor_pos = event.pos()
        self._update_color_at(self.cursor_pos)
        self.update()

    def mousePressEvent(self, event):
        if not (self.project and self.project.bg_path and os.path.exists(self.project.bg_path)):
            event.ignore()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self._update_color_at(event.pos())
            picked = self.current_hex
            self.close()
            self.color_picked.emit(picked)
        elif event.button() == Qt.MouseButton.RightButton:
            self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if not self.desktop_pixmap.isNull():
            painter.drawPixmap(0, 0, self.desktop_pixmap)

        mx, my = self.cursor_pos.x(), self.cursor_pos.y()
        lens_size = 126
        lx = mx + 24
        ly = my + 24
        if lx + lens_size + 20 > self.width():
            lx = mx - lens_size - 24
        if ly + lens_size + 40 > self.height():
            ly = my - lens_size - 45

        lens_rect = QRectF(lx, ly, lens_size, lens_size)
        dpr = self.desktop_pixmap.devicePixelRatio() if not self.desktop_pixmap.isNull() else 1.0
        grab_r = 9
        src_rect = QRect(
            int((mx - grab_r) * dpr),
            int((my - grab_r) * dpr),
            int((grab_r * 2 + 1) * dpr),
            int((grab_r * 2 + 1) * dpr)
        )

        painter.save()
        clip_path = QPainterPath()
        clip_path.addEllipse(lens_rect)
        painter.setClipPath(clip_path)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        painter.drawPixmap(lens_rect.toRect(), self.desktop_pixmap, src_rect)
        painter.restore()

        cx = lens_rect.center().x()
        cy = lens_rect.center().y()
        painter.setPen(QPen(QColor("#ffffff"), 2))
        painter.drawEllipse(lens_rect)
        painter.setPen(QPen(QColor("#38bdf8"), 2))
        painter.drawRect(QRectF(cx - 4, cy - 4, 8, 8))

        badge_rect = QRectF(lx, ly + lens_size + 6, lens_size, 28)
        painter.setPen(QPen(QColor("#3f3f46"), 1))
        painter.setBrush(QColor("#18181b"))
        painter.drawRoundedRect(badge_rect, 6, 6)

        swatch_rect = QRectF(lx + 8, ly + lens_size + 11, 18, 18)
        painter.setPen(QPen(QColor("#ffffff"), 1))
        painter.setBrush(QColor(self.current_hex))
        painter.drawRoundedRect(swatch_rect, 3, 3)

        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        painter.drawText(
            QRectF(lx + 32, ly + lens_size + 6, lens_size - 36, 28),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            self.current_hex.upper()
        )


# =====================================================================
# QCOMPLETER CHO TÌM KIẾM TRUYỆN (CHUẨN TOOLXUATVIDEO.PY)
# =====================================================================

class StoryCompleter(QCompleter):
    def splitPath(self, path):
        clean = re.sub(r'[\\/:*?"<>|\r\n\t]', '', path).strip()
        clean = re.sub(r'\s+', ' ', clean)
        return [clean] if clean else []


# =====================================================================
# DATA MODELS
# =====================================================================

@dataclass
class TextClip:
    id: str
    text: str = "Văn bản mới"
    start_time: float = 0.0
    end_time: float = 5.0
    x: int = 150
    y: int = 150
    font_family: str = "Segoe UI"
    font_size: int = 14
    color: str = "#ffffff"
    bold: bool = False
    italic: bool = False
    underline: bool = False
    casing: str = "normal"
    alignment: str = "center"
    opacity: float = 1.0
    max_width: int = 0
    box_height: int = 0
    
    stroke_enabled: bool = True
    stroke_color: str = "#000000"
    stroke_width: int = 2
    
    shadow_enabled: bool = True
    shadow_color: str = "#000000"
    shadow_blur: int = 6
    shadow_offset_x: int = 2
    shadow_offset_y: int = 2
    
    bg_box_enabled: bool = False
    bg_box_color: str = "#000000"
    bg_box_opacity: float = 0.6
    bg_box_radius: int = 8


@dataclass
class ShapeClip:
    id: str
    shape_type: str = "solid_bar"  # "solid_bar", "rect"
    name: str = "Thanh màu"
    x: int = 0
    y: int = 0
    width: int = 213  # 1/9 của 1920
    height: int = 1080  # 100% của 1080
    color: str = "#0d0e12"
    opacity: float = 0.92
    border_width: int = 0
    border_color: str = "#000000"
    radius: int = 0


@dataclass
class ProjectData:
    mode: str = "intro"  # "intro", "bg", hoặc "gameplay"
    bg_path: str = ""
    media_type: str = "none"
    duration: float = 10.0
    fps: int = 24
    width: int = 1920
    height: int = 1080
    audio_path: str = ""
    
    story_folder: str = ""
    clean_story_title: str = ""
    videonen_folder: str = ""
    is_completed: bool = False
    extracted_theme_color: str = "#2b4c7e"
    
    brightness: int = 0
    exposure: int = 0
    contrast: int = 0
    highlights: int = 0
    saturation: int = 0
    blur: int = 0
    vignette: int = 0
    
    text_clips: List[TextClip] = field(default_factory=list)
    shapes: List[ShapeClip] = field(default_factory=list)
    gameplay_source_path: str = ""
    gameplay_total_dur: float = 0.0
    template_id: str = "gameplay_dual_bars"


def clone_project_data(src: ProjectData) -> ProjectData:
    raw = asdict(src)
    clips_raw = raw.pop("text_clips", [])
    shapes_raw = raw.pop("shapes", [])
    cloned_clips = [TextClip(**c) if isinstance(c, dict) else TextClip(**asdict(c)) for c in clips_raw]
    cloned_shapes = [ShapeClip(**s) if isinstance(s, dict) else ShapeClip(**asdict(s)) for s in shapes_raw]
    return ProjectData(**raw, text_clips=cloned_clips, shapes=cloned_shapes)


def get_bridge_blueprint_file(story_folder: str = "") -> str:
    """Xác định đường dẫn file bridge_blueprint_to_edit.json trong caidataudio hoặc thư mục truyện."""
    if story_folder and os.path.exists(story_folder):
        local_bridge = os.path.join(story_folder, "dulieuedit", "kehoach_phan_bridge.json")
        if os.path.exists(local_bridge):
            return local_bridge

    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidate_dirs = [
        os.path.join(base_dir, "caidataudio"),
        os.path.join(base_dir, "AudioTY_Workspace", "caidataudio"),
        os.path.join(r"C:\audioYT", "caidataudio"),
    ]
    for c_dir in candidate_dirs:
        bridge_file = os.path.join(c_dir, "bridge_blueprint_to_edit.json")
        if os.path.exists(bridge_file):
            return bridge_file

    return os.path.join(candidate_dirs[0], "bridge_blueprint_to_edit.json")


def load_bridge_blueprint(story_folder: str = "") -> dict:
    """Đọc dữ liệu Kế Hoạch Ảo do Tool Xuất Video truyền sang."""
    fpath = get_bridge_blueprint_file(story_folder)
    if os.path.exists(fpath):
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[Bridge] Lỗi đọc {fpath}: {e}")
    return {}


TEMPLATE_PRESETS = {
    "gameplay_dual_bars": {
        "id": "gameplay_dual_bars",
        "name": "🎮 Mẫu 1: 2 Cột Trụ Đứng Viền Trái Phải (1/9 màn hình)",
        "desc": "Tạo 2 thanh màu đứng 100% chiều cao ở 2 bên mép viền, giữ trọn 7/9 tâm điểm màn hình cho gameplay."
    },
    "gameplay_side_stack": {
        "id": "gameplay_side_stack",
        "name": "🎮 Mẫu 2: Thanh Thông Tin Ghép Đôi Lệch Trái (1/9 + 1/9)",
        "desc": "Tạo 2 thanh màu đứng 1/9 xếp liền kề nhau bên trái: 1 cột nền tối + 1 cột nhấn dải màu chủ đề."
    },
    "gameplay_horizontal_dual": {
        "id": "gameplay_horizontal_dual",
        "name": "📺 Mẫu 3: 2 Thanh Ngang Tràn Viền Trên - Dưới (Top/Bottom 1/9)",
        "desc": "Tạo 2 thanh màu ngang tràn viền: Trên chứa tên truyện nằm ngang, Dưới chứa số phần và watermark."
    },
    "gameplay_horizontal_bottom": {
        "id": "gameplay_horizontal_bottom",
        "name": "📺 Mẫu 4: Dải Ngang Đáy Tràn Viền (Chân Trang 1/9)",
        "desc": "Tạo 1 dải banner ngang dưới đáy: Tên truyện nằm ngang bên trái, Số phần & Watermark bên phải."
    },
    "gameplay_horizontal_top": {
        "id": "gameplay_horizontal_top",
        "name": "📺 Mẫu 5: Dải Ngang Đỉnh Tràn Viền (Đầu Trang 1/9)",
        "desc": "Tạo 1 dải banner ngang trên đỉnh: Tên truyện nằm ngang trải dài, Số phần & Watermark góc phải."
    },
    "classic": {
        "id": "classic",
        "name": "✨ Mẫu Cổ Điển: Chữ Tự Do (Không thanh màu)",
        "desc": "Chỉ đắp chữ số phần và watermark tự do trên nền gameplay không dùng thanh màu."
    }
}


# =====================================================================
# UTILITIES: CLEAN TITLE, CAPCUT FONT SIZING, COLOR EXTRACTION, LUT
# =====================================================================

def format_time_code(seconds: float) -> str:
    if seconds < 0: seconds = 0
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 100)
    if hrs > 0:
        return f"{hrs:02d}:{mins:02d}:{secs:02d}.{ms:02d}"
    return f"{mins:02d}:{secs:02d}.{ms:02d}"


def clean_story_title(folder_name: str) -> str:
    clean = str(folder_name).strip()
    clean = re.sub(r'^\s*(?:hoàn\s*thành|hoanthanh|đang\s*ra|dang\s*ra|tạm\s*ngưng|tam\s*ngung|drop|full)\s*[-_–—:]\s*', '', clean, flags=re.I)
    clean = re.sub(r'\s*[-_–—:]\s*(?:hoàn\s*thành|hoanthanh|đang\s*ra|dang\s*ra|tạm\s*ngưng|tam\s*ngung|drop|full)\s*$', '', clean, flags=re.I)
    clean = re.sub(r'\[\s*(?:hoàn\s*thành|hoanthanh|đang\s*ra|dang\s*ra|tạm\s*ngưng|tam\s*ngung)\s*\]', '', clean, flags=re.I)
    clean = re.sub(r'\(\s*(?:hoàn\s*thành|hoanthanh|đang\s*ra|dang\s*ra|tạm\s*ngưng|tam\s*ngung)\s*\)', '', clean, flags=re.I)
    clean = re.sub(r'\s+', ' ', clean).strip(' -_–—')
    return clean or folder_name


def is_story_completed(*names) -> bool:
    """Kiểm tra xem truyện có được đánh dấu 'Hoàn Thành' / 'Full' hay không."""
    for name in names:
        if not name:
            continue
        s = str(name).strip()
        if re.search(r'(?:^|[\\/_\-\s(\[|–—])(?:hoàn\s*thành|hoan\s*thanh|hoanthanh|full)(?:[\\/_\-\s)\]|–—]|$)', s, re.I):
            return True
        base = os.path.basename(s.rstrip('/\\'))
        if base and re.search(r'(?:^|[\\/_\-\s(\[|–—])(?:hoàn\s*thành|hoan\s*thanh|hoanthanh|full)(?:[\\/_\-\s)\]|–—]|$)', base, re.I):
            return True
    return False


def format_output_filename(*args, **kwargs) -> str:
    """
    Tạo tên file xuất video an toàn cho Windows và tối ưu hóa SEO YouTube:
    Mẫu: [Thể Loại] [Phần X] - Tên Truyện.mp4
    Tự động đặt [Phần Cuối] nếu truyện Hoàn Thành.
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

    clean_prefix = clean_story_title(str(prefix))
    clean_prefix = re.sub(r'\(.*?\)', '', clean_prefix)
    clean_prefix = re.sub(r'\[.*?\]', '', clean_prefix)
    clean_prefix = re.sub(r'\s+', ' ', clean_prefix).strip(' -_–—')
    if not clean_prefix:
        clean_prefix = "AudioBook"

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
    safe_name = full_name.replace('|', '｜').replace(':', '：')
    safe_name = re.sub(r'[\/\\*?\"<>]', '', safe_name)
    safe_name = re.sub(r'\s+', ' ', safe_name).strip()

    return os.path.join(out_dir, safe_name) if out_dir else safe_name


def detect_audio_bitrate_from_file(filepath):
    """Nhận diện bitrate (kbps) thực tế và thông tin chi tiết của file âm thanh đầu vào."""
    import wave
    if not filepath or not os.path.exists(filepath):
        return None, ""
    ext = os.path.splitext(filepath)[1].lower()

    if ext == ".wav":
        try:
            with wave.open(filepath, 'rb') as wf:
                sr = wf.getframerate()
                sw = wf.getsampwidth()
                ch = wf.getnchannels()
                kbps = int(round((sr * sw * 8 * ch) / 1000.0))
                ch_str = "Mono" if ch == 1 else ("Stereo" if ch == 2 else f"{ch}ch")
                return kbps, f"WAV {sr}Hz {ch_str} {sw*8}-bit"
        except Exception:
            pass

    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "stream=sample_rate,channels,bit_rate:format=bit_rate",
            "-of", "json", filepath
        ]
        flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        out_raw = subprocess.check_output(cmd, creationflags=flags, timeout=5).decode('utf-8', errors='ignore')
        data = json.loads(out_raw)
        st_list = data.get('streams', [])
        st = st_list[0] if st_list else {}
        br = st.get('bit_rate') or data.get('format', {}).get('bit_rate')
        if br and str(br).isdigit():
            kbps = int(round(int(br) / 1000.0))
            sr = st.get('sample_rate', '')
            ext_tag = ext.replace('.', '').upper()
            return kbps, f"{ext_tag} ~{kbps}kbps" + (f" ({sr}Hz)" if sr else "")
    except Exception:
        pass

    return None, ""


def map_audio_bitrate_to_preset(detected_kbps):
    """Ánh xạ bitrate thực tế (kbps) sang preset chuỗi tương ứng."""
    if not detected_kbps or detected_kbps <= 0:
        return "320 kbps (Tối đa / Phòng thu - Khuyên dùng)"
    if detected_kbps >= 300:
        return "320 kbps (Tối đa / Phòng thu - Khuyên dùng)"
    elif detected_kbps >= 220:
        return "256 kbps (Rất cao - Trong trẻo)"
    elif detected_kbps >= 170:
        return "192 kbps (Chất lượng cao)"
    elif detected_kbps >= 140:
        return "160 kbps (Tối ưu truyện dài)"
    elif detected_kbps >= 110:
        return "128 kbps (Cơ bản - Tiết kiệm)"
    else:
        return "96 kbps (Siêu nhẹ - Tiết kiệm)"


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
    """Trích xuất thông số kỹ thuật thực tế của video bằng ffprobe."""
    if not filepath or not os.path.exists(filepath):
        return None
    try:
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height,r_frame_rate,avg_frame_rate,bit_rate:format=bit_rate",
            "-of", "json", filepath
        ]
        flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        out_raw = subprocess.check_output(cmd, creationflags=flags, timeout=5).decode('utf-8', errors='ignore')
        data = json.loads(out_raw)
        st_list = data.get('streams', [])
        if not st_list:
            return None
        st = st_list[0]
        w = int(st.get('width', 0))
        h = int(st.get('height', 0))
        if w <= 0 or h <= 0:
            return None

        fps_str_raw = st.get('avg_frame_rate') or st.get('r_frame_rate') or '24/1'
        if '/' in str(fps_str_raw):
            num, den = fps_str_raw.split('/', 1)
            fps = float(num) / float(den) if float(den) != 0 else 24.0
        else:
            fps = float(fps_str_raw)

        supported_fps = [24, 25, 30, 50, 60, 120]
        closest_fps = min(supported_fps, key=lambda x: abs(x - fps))
        matched_fps_str = str(closest_fps) if abs(closest_fps - fps) <= 1.5 else str(int(round(fps)))

        if h <= 500: res_label = "480P"
        elif h <= 600: res_label = "576P"
        elif h <= 800: res_label = "720P"
        elif h <= 950: res_label = "900P"
        elif h <= 1200: res_label = "1080P"
        elif h <= 1600: res_label = "1440P"
        else: res_label = "2160P"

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


def make_capcut_font(clip: TextClip, canvas_height: int) -> QFont:
    font = QFont(clip.font_family)
    font.setBold(clip.bold)
    font.setItalic(clip.italic)
    font.setUnderline(clip.underline)
    scale_h = max(0.25, canvas_height / 1080.0)
    pixel_sz = max(8, int(round(clip.font_size * 1.92 * scale_h)))
    font.setPixelSize(pixel_sz)
    return font


ICON_EMOJI_REGEX = re.compile(r'(\u26a0\ufe0f|\u26a0|\U0001f4cc)')

def split_text_and_icons(text: str) -> List[Tuple[str, str]]:
    tokens = []
    last_idx = 0
    for match in ICON_EMOJI_REGEX.finditer(text):
        if match.start() > last_idx:
            tokens.append(('text', text[last_idx:match.start()]))
        val = match.group(0)
        if val in ('\u26a0\ufe0f', '\u26a0'):
            tokens.append(('icon_warning', '⚠️'))
        elif val == '\U0001f4cc':
            tokens.append(('icon_pushpin', '📌'))
        last_idx = match.end()
    if last_idx < len(text):
        tokens.append(('text', text[last_idx:]))
    return tokens

def get_line_visual_width(line: str, font: QFont) -> float:
    fm = QFontMetrics(font)
    icon_size = fm.height() * 0.88
    tokens = split_text_and_icons(line)
    total_w = 0.0
    for kind, val in tokens:
        if kind.startswith('icon_'):
            total_w += icon_size + max(3.0, fm.height() * 0.16)
        else:
            total_w += fm.horizontalAdvance(val)
    return total_w

def draw_capcut_warning_badge(painter: QPainter, x: float, y: float, size: float, alpha: float = 1.0, is_shadow: bool = False):
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    
    tri_path = QPainterPath()
    top = QPointF(x + size * 0.5, y + size * 0.08)
    bl = QPointF(x + size * 0.06, y + size * 0.94)
    br = QPointF(x + size * 0.94, y + size * 0.94)
    tri_path.moveTo(top)
    tri_path.lineTo(br)
    tri_path.lineTo(bl)
    tri_path.closeSubpath()
    
    if is_shadow:
        sh_col = QColor(0, 0, 0, int(180 * alpha))
        painter.fillPath(tri_path, QBrush(sh_col))
        painter.restore()
        return

    bg_col = QColor("#f59e0b")
    bg_col.setAlphaF(alpha)
    painter.fillPath(tri_path, QBrush(bg_col))
    
    border_col = QColor("#b45309")
    border_col.setAlphaF(alpha)
    painter.strokePath(tri_path, QPen(border_col, max(1.0, size * 0.06), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    
    pen_ex = QPen(QColor(24, 24, 27, int(255 * alpha)), max(1.5, size * 0.13), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    painter.setPen(pen_ex)
    painter.drawLine(QPointF(x + size * 0.5, y + size * 0.38), QPointF(x + size * 0.5, y + size * 0.65))
    
    dot_r = max(1.0, size * 0.075)
    painter.setBrush(QColor(24, 24, 27, int(255 * alpha)))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(QRectF(x + size * 0.5 - dot_r, y + size * 0.78, dot_r * 2, dot_r * 2))
    painter.restore()

def draw_capcut_pushpin_badge(painter: QPainter, x: float, y: float, size: float, alpha: float = 1.0, is_shadow: bool = False):
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    
    cx, cy = x + size * 0.5, y + size * 0.5
    painter.translate(cx, cy)
    painter.rotate(-45)
    
    if is_shadow:
        sh_col = QColor(0, 0, 0, int(180 * alpha))
        pin_full = QPainterPath()
        pin_full.moveTo(-size * 0.25, -size * 0.04)
        pin_full.lineTo(-size * 0.12, -size * 0.34)
        pin_full.lineTo(size * 0.12, -size * 0.34)
        pin_full.lineTo(size * 0.25, -size * 0.04)
        pin_full.closeSubpath()
        painter.fillPath(pin_full, QBrush(sh_col))
        painter.restore()
        return

    painter.setPen(QPen(QColor(229, 231, 235, int(255 * alpha)), max(1.2, size * 0.10), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(QPointF(0, 0), QPointF(0, size * 0.50))
    
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(185, 28, 28, int(255 * alpha)))
    painter.drawEllipse(QRectF(-size * 0.15, -size * 0.46, size * 0.30, size * 0.15))
    
    pin_body = QPainterPath()
    pin_body.moveTo(-size * 0.12, -size * 0.34)
    pin_body.lineTo(size * 0.12, -size * 0.34)
    pin_body.lineTo(size * 0.20, -size * 0.04)
    pin_body.lineTo(-size * 0.20, -size * 0.04)
    pin_body.closeSubpath()
    painter.fillPath(pin_body, QBrush(QColor(239, 68, 68, int(255 * alpha))))
    
    painter.setBrush(QColor(185, 28, 28, int(255 * alpha)))
    painter.drawRoundedRect(QRectF(-size * 0.25, -size * 0.04, size * 0.50, size * 0.10), 2, 2)
    painter.restore()

def _split_long_word_to_fit(word: str, font: QFont, max_width: int) -> List[str]:
    if max_width <= 0 or get_line_visual_width(word, font) <= max_width or len(word) <= 1:
        return [word]
    parts = []
    cur = ""
    for ch in word:
        test = cur + ch
        if get_line_visual_width(test, font) <= max_width or not cur:
            cur = test
        else:
            parts.append(cur)
            cur = ch
    if cur:
        parts.append(cur)
    return parts

def wrap_text_lines(text: str, font: QFont, max_width: int) -> List[str]:
    result_lines = []
    paragraphs = text.split('\n')
    for p in paragraphs:
        if not p.strip():
            result_lines.append("")
            continue
        if max_width <= 0:
            result_lines.append(p)
            continue
        raw_words = p.split(' ')
        words = []
        for rw in raw_words:
            words.extend(_split_long_word_to_fit(rw, font, max_width))

        current_line = []
        for word in words:
            test_line = " ".join(current_line + [word])
            if get_line_visual_width(test_line, font) <= max_width or not current_line:
                current_line.append(word)
            else:
                result_lines.append(" ".join(current_line))
                current_line = [word]
        if current_line:
            result_lines.append(" ".join(current_line))
    return result_lines


def generate_adjustment_lut(brightness: int = 0, exposure: int = 0, contrast: int = 0, highlights: int = 0) -> np.ndarray:
    x = np.linspace(0, 1, 256)
    y = x.copy()

    if exposure != 0:
        exp_factor = 2.0 ** (exposure / 50.0)
        y = y * exp_factor

    if highlights != 0:
        hl_weight = np.clip((x - 0.25) / 0.75, 0, 1) ** 1.5
        hl_factor = 1.0 + (highlights / 100.0) * 0.65 * hl_weight
        y = y * hl_factor

    if contrast != 0:
        c_factor = 1.0 + (contrast / 100.0)
        y = (y - 0.5) * c_factor + 0.5

    if brightness != 0:
        y = y + (brightness / 200.0)

    return np.clip(y * 255.0, 0, 255).astype(np.uint8)


def extract_story_title_color(media_path: str) -> str:
    if not media_path or not os.path.exists(media_path):
        return '#2b4c7e'
    try:
        ext = os.path.splitext(media_path)[1].lower()
        bgr = None
        if ext in ('.mp4', '.mkv', '.mov', '.avi', '.ts', '.webm'):
            cap = cv2.VideoCapture(media_path)
            ret, frame = cap.read()
            cap.release()
            if ret and frame is not None:
                bgr = frame
        else:
            data = np.fromfile(media_path, dtype=np.uint8)
            bgr = cv2.imdecode(data, cv2.IMREAD_COLOR)

        if bgr is None:
            return '#2b4c7e'

        h, w, _ = bgr.shape
        roi = bgr[int(h * 0.18):int(h * 0.82), int(w * 0.12):int(w * 0.88)]
        small = cv2.resize(roi, (200, 120), interpolation=cv2.INTER_AREA)

        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 60, 160)
        kernel = np.ones((5, 5), np.uint8)
        stroke_zone = cv2.dilate(edges, kernel, iterations=1) > 0

        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        candidate_bgr = small[stroke_zone]
        candidate_hsv = hsv[stroke_zone]

        if len(candidate_bgr) < 50:
            candidate_bgr = small.reshape(-1, 3)
            candidate_hsv = hsv.reshape(-1, 3)

        not_white_glow = ~((candidate_hsv[:, 2] > 225) & (candidate_hsv[:, 1] < 50))
        filtered_bgr = candidate_bgr[not_white_glow]
        if len(filtered_bgr) < 30:
            filtered_bgr = candidate_bgr

        pixels = np.float32(filtered_bgr)
        k = min(5, len(pixels))
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 15, 1.0)
        _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)

        counts = np.bincount(labels.flatten(), minlength=k)
        best_score = -1e9
        best_col = centers[0]

        for idx_c, c in enumerate(centers):
            b, g, r = float(c[0]), float(c[1]), float(c[2])
            pix_hsv = cv2.cvtColor(np.uint8([[[b, g, r]]]), cv2.COLOR_BGR2HSV)[0][0]
            hue, sat, val = float(pix_hsv[0]), float(pix_hsv[1]), float(pix_hsv[2])
            weight = counts[idx_c] / max(1.0, float(len(labels)))

            score = sat * 1.4 + weight * 120.0
            if 25 <= val <= 145 and sat >= 45:
                score += 85.0
            if 12 <= hue <= 45 and sat >= 80 and val >= 140:
                score += 75.0
            if val > 200 and sat < 60:
                score -= 120.0

            if score > best_score:
                best_score = score
                best_col = c

        b, g, r = int(np.clip(best_col[0], 0, 255)), int(np.clip(best_col[1], 0, 255)), int(np.clip(best_col[2], 0, 255))
        return f'#{r:02x}{g:02x}{b:02x}'
    except Exception:
        return '#2b4c7e'


def detect_gpu_encoder() -> str:
    creation_flag = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    for enc in ('h264_nvenc', 'h264_qsv', 'h264_amf'):
        try:
            test_cmd = [
                'ffmpeg', '-hide_banner', '-loglevel', 'error',
                '-f', 'lavfi', '-i', 'color=c=black:s=256x256:d=0.1',
                '-frames:v', '1', '-c:v', enc, '-f', 'null', '-'
            ]
            res = subprocess.run(test_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3, creationflags=creation_flag)
            if res.returncode == 0:
                return enc
        except Exception:
            pass
    return 'libx264'


# =====================================================================
# BỘ DỰNG & CACHE BITMAP VĂN BẢN SIÊU TỐC (CHUẨN CAPCUT 16:9)
# =====================================================================

class _TextRenderCache:
    __slots__ = ("key", "pixmap", "content_w", "content_h", "pad")

    def __init__(self):
        self.key = None
        self.pixmap: Optional[QPixmap] = None
        self.content_w: int = 100
        self.content_h: int = 50
        self.pad: int = 16


def build_clip_style_key(clip: TextClip, canvas_w: int = 1920, canvas_h: int = 1080) -> tuple:
    return (
        clip.text,
        clip.font_family,
        clip.font_size,
        clip.color,
        clip.bold,
        clip.italic,
        clip.underline,
        clip.casing,
        clip.alignment,
        round(clip.opacity, 3),
        clip.max_width,
        clip.box_height,
        clip.stroke_enabled,
        clip.stroke_color,
        clip.stroke_width,
        clip.shadow_enabled,
        clip.shadow_color,
        clip.shadow_offset_x,
        clip.shadow_offset_y,
        clip.bg_box_enabled,
        clip.bg_box_color,
        round(clip.bg_box_opacity, 3),
        clip.bg_box_radius,
        canvas_w,
        canvas_h,
    )


def render_clip_to_cache_entry(clip: TextClip, canvas_w: int = 1920, canvas_h: int = 1080) -> _TextRenderCache:
    entry = _TextRenderCache()
    entry.key = build_clip_style_key(clip, canvas_w, canvas_h)

    scale_h = max(0.25, canvas_h / 1080.0)
    font = make_capcut_font(clip, canvas_h)
    fm = QFontMetrics(font)

    display_text = clip.text
    if clip.casing == "upper": display_text = display_text.upper()
    elif clip.casing == "lower": display_text = display_text.lower()
    elif clip.casing == "title": display_text = display_text.title()

    # Nếu max_width vượt quá chiều rộng video thì kẹp lại bằng chiều rộng video
    wrap_limit = min(clip.max_width, canvas_w) if clip.max_width > 0 else canvas_w
    lines = wrap_text_lines(display_text, font, wrap_limit)

    base_line_h = max(10, int(round(fm.height() * 1.06)))
    base_empty_h = max(4, int(round(fm.height() * 0.42)))

    non_empty_count = sum(1 for l in lines if l.strip())
    empty_count = sum(1 for l in lines if not l.strip())
    natural_h = non_empty_count * base_line_h + empty_count * base_empty_h

    avail_h = int(canvas_h * 0.88) - max(0, clip.y)
    if len(lines) >= 6 and avail_h > 80 and natural_h > avail_h:
        compress_ratio = max(0.68, avail_h / float(natural_h))
        line_height = max(9, int(round(base_line_h * compress_ratio)))
        empty_line_height = max(2, int(round(base_empty_h * compress_ratio * 0.85)))
        natural_h = non_empty_count * line_height + empty_count * empty_line_height
    else:
        line_height = base_line_h
        empty_line_height = base_empty_h

    ascent = fm.ascent()

    max_w = 0.0
    for l in lines:
        if l.strip():
            w = get_line_visual_width(l, font)
            if w > max_w:
                max_w = w
    natural_h = max(line_height, natural_h)

    effective_w = min(canvas_w, clip.max_width) if clip.max_width > 0 else min(canvas_w, max(20, int(math.ceil(max_w))))
    effective_h = min(canvas_h, max(natural_h, clip.box_height)) if clip.box_height > 0 else min(canvas_h, natural_h)

    scaled_stroke_w = max(1.0, clip.stroke_width * scale_h) if clip.stroke_enabled else 0.0
    scaled_sh_x = clip.shadow_offset_x * scale_h
    scaled_sh_y = clip.shadow_offset_y * scale_h

    pad = max(16, int(math.ceil(scaled_stroke_w * 2 + abs(scaled_sh_x) + abs(scaled_sh_y) + 10)))
    pix_w = max(1, effective_w + pad * 2)
    pix_h = max(1, effective_h + pad * 2)

    img = QImage(pix_w, pix_h, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)

    painter = QPainter(img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    clip_alpha = max(0.0, min(1.0, clip.opacity))

    if clip.bg_box_enabled:
        pad_x, pad_y = int(16 * scale_h), int(10 * scale_h)
        box_r = QRectF(pad - pad_x, pad - pad_y, effective_w + pad_x * 2, effective_h + pad_y * 2)
        bg_col = QColor(clip.bg_box_color)
        bg_col.setAlphaF(clip.bg_box_opacity * clip_alpha)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(bg_col)
        painter.drawRoundedRect(box_r, clip.bg_box_radius * scale_h, clip.bg_box_radius * scale_h)

    v_offset = max(0.0, (effective_h - natural_h) * 0.5) if clip.box_height > natural_h else 0.0
    curr_y_offset = int(v_offset)
    render_w = effective_w

    icon_gap = max(3.0, fm.height() * 0.16)
    icon_size = fm.height() * 0.88

    for line in lines:
        if not line.strip():
            curr_y_offset += empty_line_height
            continue

        line_w = get_line_visual_width(line, font)
        if clip.alignment == "center":
            curr_x = pad + (render_w - line_w) / 2.0
        elif clip.alignment == "right":
            curr_x = pad + (render_w - line_w)
        else:
            curr_x = float(pad)

        curr_y = pad + curr_y_offset + ascent
        curr_y_offset += line_height

        tokens = split_text_and_icons(line)

        for kind, val in tokens:
            if kind == 'icon_warning':
                icon_y = curr_y - ascent + (ascent - icon_size) / 2.0
                if clip.shadow_enabled:
                    draw_capcut_warning_badge(painter, curr_x + scaled_sh_x, icon_y + scaled_sh_y, icon_size, alpha=0.6 * clip_alpha, is_shadow=True)
                draw_capcut_warning_badge(painter, curr_x, icon_y, icon_size, alpha=clip_alpha)
                curr_x += icon_size + icon_gap
            elif kind == 'icon_pushpin':
                icon_y = curr_y - ascent + (ascent - icon_size) / 2.0
                if clip.shadow_enabled:
                    draw_capcut_pushpin_badge(painter, curr_x + scaled_sh_x, icon_y + scaled_sh_y, icon_size, alpha=0.6 * clip_alpha, is_shadow=True)
                draw_capcut_pushpin_badge(painter, curr_x, icon_y, icon_size, alpha=clip_alpha)
                curr_x += icon_size + icon_gap
            else:
                path = QPainterPath()
                path.addText(curr_x, curr_y, font, val)

                if clip.shadow_enabled:
                    sh_col = QColor(clip.shadow_color)
                    sh_col.setAlphaF(0.85 * clip_alpha)
                    sh_path = path.translated(scaled_sh_x, scaled_sh_y)
                    if clip.stroke_enabled and scaled_stroke_w > 0:
                        sh_pen = QPen(sh_col, scaled_stroke_w * 2)
                        sh_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                        sh_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                        painter.strokePath(sh_path, sh_pen)
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(sh_col)
                    painter.fillPath(sh_path, QBrush(sh_col))

                if clip.stroke_enabled and scaled_stroke_w > 0:
                    s_col = QColor(clip.stroke_color)
                    s_col.setAlphaF(clip_alpha)
                    pen = QPen(s_col, scaled_stroke_w * 2)
                    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                    painter.strokePath(path, pen)

                t_col = QColor(clip.color)
                t_col.setAlphaF(clip_alpha)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(t_col)
                painter.fillPath(path, QBrush(t_col))

                curr_x += fm.horizontalAdvance(val)

    painter.end()
    entry.pixmap = QPixmap.fromImage(img)
    entry.content_w = effective_w
    entry.content_h = effective_h
    entry.pad = pad
    return entry


# =====================================================================
# BỘ KHUNG GIỮ TỶ LỆ 16:9 KHÔNG VIỀN ĐEN & PREVIEW CANVAS KÈM KHÓA BIÊN
# =====================================================================

class AspectRatioPreviewContainer(QWidget):
    """Giữ widget con (VideoPreviewCanvas) luôn vừa khít tỷ lệ 16:9 tuyệt đối, không có viền đen bên trong Canvas."""
    def __init__(self, child_canvas: QWidget, parent=None):
        super().__init__(parent)
        self.child_canvas = child_canvas
        self.child_canvas.setParent(self)
        self.aspect_w = 16.0
        self.aspect_h = 9.0
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background: transparent;")

    def set_aspect_ratio(self, w: int, h: int):
        if w > 0 and h > 0:
            self.aspect_w = float(w)
            self.aspect_h = float(h)
            self._update_child_geometry()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_child_geometry()

    def _update_child_geometry(self):
        avail_w = max(1, self.width())
        avail_h = max(1, self.height())
        scale = min(avail_w / self.aspect_w, avail_h / self.aspect_h)
        target_w = max(1, int(round(self.aspect_w * scale)))
        target_h = max(1, int(round(self.aspect_h * scale)))
        off_x = (avail_w - target_w) // 2
        off_y = (avail_h - target_h) // 2
        self.child_canvas.setGeometry(off_x, off_y, target_w, target_h)


class VideoPreviewCanvas(QWidget):
    clip_selected = pyqtSignal(str)
    clip_moved = pyqtSignal(str, int, int)
    clip_geometry_changed = pyqtSignal(str, int, int, int, int)

    def canvas_to_screen_pt(self, pt: QPointF) -> QPointF:
        sx = self.canvas_rect.left() + pt.x() * self.scale_x
        sy = self.canvas_rect.top() + pt.y() * self.scale_y
        return QPointF(sx, sy)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setMinimumSize(320, 180)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

        self.project: ProjectData = ProjectData()
        self.current_time: float = 0.0
        self.selected_clip_id: Optional[str] = None
        self.is_playing: bool = False

        self.active_drag_mode: Optional[str] = None
        self.active_drag_handle: Optional[str] = None
        self.drag_start_mouse = QPoint()
        self.drag_start_clip_pos = (0, 0)
        self.drag_orig_box = QRectF()
        self.drag_start_font = 14
        self._live_resize_box: Optional[QRectF] = None

        self._inspector_throttle = QElapsedTimer()
        self._inspector_throttle.start()

        self.show_snap_x = False
        self.show_snap_y = False
        self.snap_line_x = 0
        self.snap_line_y = 0

        # Cờ báo hiệu chạm viền giới hạn khi đang kéo chữ
        self.hit_border_left = False
        self.hit_border_right = False
        self.hit_border_top = False
        self.hit_border_bottom = False

        self._cached_bg_pixmap: Optional[QPixmap] = None
        self._cached_bg_raw_frame: Optional[np.ndarray] = None
        self._cached_bg_time: float = -999.0
        self._cached_bg_adjust_key = ""
        self._frame_cache: Dict[int, np.ndarray] = {}
        self._text_caches: Dict[str, _TextRenderCache] = {}

        self._preview_proxy_w = 960
        self._preview_proxy_h = 540

        self.video_cap: Optional[cv2.VideoCapture] = None
        self.video_orig_dur: float = 0.0
        self.video_fps: float = 24.0
        self.video_last_frame_idx: int = -1
        self.canvas_rect = QRect()
        self.scale = 1.0
        self.scale_x = 1.0
        self.scale_y = 1.0

    def clamp_clip_to_video_bounds(self, clip: TextClip):
        """Khóa chặt tọa độ và kích thước chữ nằm trọn bên trong 4 viền cố định của khung video."""
        if clip.max_width > self.project.width:
            clip.max_width = self.project.width
        if clip.box_height > self.project.height:
            clip.box_height = self.project.height

        entry = self._get_or_build_text_cache(clip)
        box_w = min(entry.content_w, self.project.width)
        box_h = min(entry.content_h, self.project.height)

        max_x = max(0, self.project.width - box_w)
        max_y = max(0, self.project.height - box_h)

        clip.x = max(0, min(int(clip.x), max_x))
        clip.y = max(0, min(int(clip.y), max_y))

    def set_project(self, project: ProjectData):
        self.project = project
        self._text_caches.clear()
        for c in self.project.text_clips:
            self.clamp_clip_to_video_bounds(c)
        self.reload_background()
        self.invalidate_bg_cache()
        self.update()

    def set_current_time(self, t: float, is_seeking: bool = False):
        old_t = self.current_time
        self.current_time = max(0.0, min(t, self.project.duration))
        if self.project.media_type == "video":
            if abs(self.current_time - old_t) > 0.015:
                self._cached_bg_pixmap = None
        self.update()

    def invalidate_bg_cache(self):
        self._cached_bg_pixmap = None
        self._cached_bg_time = -999.0

    def invalidate_text_cache(self, clip_id: Optional[str] = None):
        if clip_id:
            self._text_caches.pop(clip_id, None)
        else:
            self._text_caches.clear()

    def _get_or_build_text_cache(self, clip: TextClip) -> _TextRenderCache:
        style_key = build_clip_style_key(clip, self.project.width, self.project.height)
        cached = self._text_caches.get(clip.id)
        if cached is None or cached.key != style_key or cached.pixmap is None:
            cached = render_clip_to_cache_entry(clip, self.project.width, self.project.height)
            self._text_caches[clip.id] = cached
        return cached

    def _crop_and_resize_to_16_9(self, bgr: np.ndarray, target_w: int, target_h: int) -> np.ndarray:
        """Center-crop và resize ảnh/frame video lấp kín 100% tỷ lệ khung hình, loại bỏ mọi viền đen."""
        h, w = bgr.shape[:2]
        if w <= 0 or h <= 0:
            return bgr
        target_ratio = target_w / float(target_h)
        src_ratio = w / float(h)
        if abs(src_ratio - target_ratio) > 0.01:
            if src_ratio > target_ratio:
                new_w = int(round(h * target_ratio))
                x0 = (w - new_w) // 2
                bgr = bgr[:, x0:x0 + new_w]
            else:
                new_h = int(round(w / target_ratio))
                y0 = (h - new_h) // 2
                bgr = bgr[y0:y0 + new_h, :]
        return cv2.resize(bgr, (target_w, target_h), interpolation=cv2.INTER_AREA)

    def reload_background(self):
        if self.video_cap:
            try:
                self.video_cap.release()
            except Exception:
                pass
            self.video_cap = None
        self._cached_bg_raw_frame = None
        self._frame_cache.clear()
        self.video_orig_dur = 0.0
        self.video_last_frame_idx = -1

        if not self.project.bg_path or not os.path.exists(self.project.bg_path):
            self.project.media_type = "none"
            return

        ext = os.path.splitext(self.project.bg_path)[1].lower()
        if ext in ('.jpg', '.jpeg', '.png', '.webp', '.bmp'):
            self.project.media_type = "image"
            try:
                img_data = np.fromfile(self.project.bg_path, dtype=np.uint8)
                bgr = cv2.imdecode(img_data, cv2.IMREAD_COLOR)
                if bgr is not None:
                    bgr = self._crop_and_resize_to_16_9(bgr, 1280, 720)
                    self._cached_bg_raw_frame = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            except Exception as e:
                print(f"[Canvas] Lỗi nạp ảnh nền: {e}")
        elif ext in ('.mp4', '.mkv', '.mov', '.avi', '.ts', '.webm'):
            self.project.media_type = "video"
            try:
                self.video_cap = cv2.VideoCapture(self.project.bg_path)
                fps = self.video_cap.get(cv2.CAP_PROP_FPS) or 24.0
                fc = self.video_cap.get(cv2.CAP_PROP_FRAME_COUNT)
                self.video_fps = fps if fps > 0 else 24.0
                if fps > 0 and fc > 0:
                    self.video_orig_dur = fc / fps
            except Exception as e:
                print(f"[Canvas] Lỗi mở video: {e}")

    def _get_or_render_bg_pixmap(self) -> Optional[QPixmap]:
        cur_adjust_key = f"{self.project.brightness}_{self.project.exposure}_{self.project.contrast}_{self.project.highlights}_{self.project.saturation}_{self.project.blur}_{self.project.bg_path}"
        if self._cached_bg_pixmap is not None and cur_adjust_key == self._cached_bg_adjust_key:
            if self.project.media_type == "image":
                return self._cached_bg_pixmap
            elif self.project.media_type == "video" and abs(self.current_time - self._cached_bg_time) < 0.025:
                return self._cached_bg_pixmap

        raw_rgb = None
        if self.project.media_type == "image":
            raw_rgb = self._cached_bg_raw_frame
        elif self.project.media_type == "video" and self.video_cap and self.video_cap.isOpened():
            target_t = self.current_time
            if self.video_orig_dur > 0:
                target_t = self.current_time % self.video_orig_dur
            frame_idx = int(target_t * self.video_fps)

            if frame_idx in self._frame_cache:
                raw_rgb = self._frame_cache[frame_idx]
            else:
                if self.video_last_frame_idx < 0 or frame_idx < self.video_last_frame_idx or (frame_idx - self.video_last_frame_idx) > 4:
                    self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                    self.video_last_frame_idx = frame_idx

                ret, frame = self.video_cap.read()
                if not ret:
                    self.video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = self.video_cap.read()
                    self.video_last_frame_idx = 0
                else:
                    self.video_last_frame_idx += 1

                if ret and frame is not None:
                    frame = self._crop_and_resize_to_16_9(frame, self._preview_proxy_w, self._preview_proxy_h)
                    raw_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    if len(self._frame_cache) < 600:
                        self._frame_cache[frame_idx] = raw_rgb

        if raw_rgb is None:
            return None

        b = self.project.brightness
        exp = self.project.exposure
        c = self.project.contrast
        hl = self.project.highlights
        s = self.project.saturation
        blur_val = self.project.blur

        out = raw_rgb
        if b != 0 or exp != 0 or c != 0 or hl != 0:
            lut = generate_adjustment_lut(b, exp, c, hl)
            out = cv2.LUT(out, lut)

        if s != 0:
            hsv = cv2.cvtColor(out, cv2.COLOR_RGB2HSV).astype(np.float32)
            sat_factor = 1.0 + (s / 100.0)
            hsv[:, :, 1] = np.clip(hsv[:, :, 1] * sat_factor, 0, 255)
            out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)

        if blur_val > 0:
            k = max(1, (blur_val // 2)) * 2 + 1
            out = cv2.GaussianBlur(out, (k, k), 0)

        h, w, ch = out.shape
        qimg = QImage(out.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
        self._cached_bg_pixmap = QPixmap.fromImage(qimg)
        self._cached_bg_time = self.current_time
        self._cached_bg_adjust_key = cur_adjust_key
        return self._cached_bg_pixmap

    def get_canvas_bounds(self) -> Tuple[QRect, float]:
        """Khung Video lấp đầy 100% diện tích của chính Widget này (0px viền đen thừa)."""
        cw, ch = max(1, self.width()), max(1, self.height())
        target_w, target_h = max(1, self.project.width), max(1, self.project.height)
        self.scale_x = cw / float(target_w)
        self.scale_y = ch / float(target_h)
        self.scale = min(self.scale_x, self.scale_y)
        return QRect(0, 0, cw, ch), self.scale

    def screen_to_canvas(self, sx: int, sy: int) -> Tuple[int, int]:
        if self.scale_x <= 0 or self.scale_y <= 0:
            return 0, 0
        cx = int((sx - self.canvas_rect.left()) / self.scale_x)
        cy = int((sy - self.canvas_rect.top()) / self.scale_y)
        return cx, cy

    def get_clip_rect_on_canvas(self, clip: TextClip) -> QRect:
        entry = self._get_or_build_text_cache(clip)
        return QRect(int(clip.x), int(clip.y), int(entry.content_w), int(entry.content_h))

    def paintEvent(self, event):
        painter = QPainter(self)
        fast_mode = self.is_playing or (self.active_drag_mode is not None)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, not fast_mode)

        self.canvas_rect, self.scale = self.get_canvas_bounds()

        # 1. Vẽ nền Video / Ảnh lấp kín 100% khung hình (Không viền đen)
        bg_pix = self._get_or_render_bg_pixmap()
        if bg_pix is not None:
            painter.drawPixmap(self.canvas_rect, bg_pix)
        else:
            painter.fillRect(self.canvas_rect, QColor("#101014"))
            painter.setPen(QColor("#71717a"))
            f_warn = QFont("Segoe UI", 13, QFont.Weight.Bold)
            painter.setFont(f_warn)
            warn_msg = "⚠️ CHƯA CÓ DỮ LIỆU ĐỂ BIÊN TẬP\n\nVui lòng chọn một thư mục truyện có chứa video hoặc ảnh nền trong 'dulieuedit'."
            painter.drawText(self.canvas_rect, Qt.AlignmentFlag.AlignCenter, warn_msg)

        # 2. Vẽ các lớp Shape và Text Clip
        painter.save()
        painter.setClipRect(self.canvas_rect)
        painter.translate(self.canvas_rect.left(), self.canvas_rect.top())
        painter.scale(self.scale_x, self.scale_y)

        # 2.1. Vẽ Shapes (Thanh màu 1/9 tràn viền)
        for shape in getattr(self.project, 'shapes', []):
            show_shape_sel = (shape.id == getattr(self, 'selected_shape_id', None)) and (not self.is_playing)
            self._draw_shape_clip(painter, shape, is_selected=show_shape_sel)

        # 2.2. Vẽ Text Clips
        for clip in self.project.text_clips:
            if clip.start_time <= self.current_time <= clip.end_time:
                show_sel = (clip.id == self.selected_clip_id) and (not self.is_playing)
                self._draw_text_clip(painter, clip, is_selected=show_sel)

        # 3. Trục Căn Giữa Từ Tính & Viền Cảnh Báo Giới Hạn Khung Video
        if self.active_drag_mode in ('move_pos', 'free_handle'):
            guide_pen = QPen(QColor("#00f0ff"), max(1.2, 1.8 / self.scale), Qt.PenStyle.DashLine)
            painter.setPen(guide_pen)
            if self.show_snap_x:
                painter.drawLine(self.snap_line_x, 0, self.snap_line_x, self.project.height)
            if self.show_snap_y:
                painter.drawLine(0, self.snap_line_y, self.project.width, self.snap_line_y)

            # Viền sáng báo hiệu khi kéo chữ chạm sát ranh giới khung cố định của video
            border_pen = QPen(QColor("#f59e0b"), max(2.5, 3.5 / self.scale), Qt.PenStyle.SolidLine)
            painter.setPen(border_pen)
            if self.hit_border_left:
                painter.drawLine(1, 0, 1, self.project.height)
            if self.hit_border_right:
                painter.drawLine(self.project.width - 1, 0, self.project.width - 1, self.project.height)
            if self.hit_border_top:
                painter.drawLine(0, 1, self.project.width, 1)
            if self.hit_border_bottom:
                painter.drawLine(0, self.project.height - 1, self.project.width, self.project.height - 1)

        painter.restore()

    def _draw_shape_clip(self, painter: QPainter, shape, is_selected: bool = False):
        sc = QColor(shape.color)
        sc.setAlphaF(max(0.0, min(1.0, shape.opacity)))
        r = QRectF(float(shape.x), float(shape.y), float(shape.width), float(shape.height))
        painter.fillRect(r, sc)
        if shape.border_width > 0:
            b_pen = QPen(QColor(shape.border_color), shape.border_width)
            painter.setPen(b_pen)
            painter.drawRect(r)
        if is_selected:
            inv_s = 1.0 / max(0.05, getattr(self, 'scale', 1.0))
            sel_pen = QPen(QColor("#38bdf8"), 2.0 * inv_s, Qt.PenStyle.DashLine)
            painter.setPen(sel_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(r)
            dot_r = max(4.0, 5.5 * inv_s)
            painter.setBrush(QColor("#ffffff"))
            painter.setPen(QColor("#000000"))
            painter.drawEllipse(QPointF(r.left(), r.center().y()), dot_r, dot_r)
            painter.drawEllipse(QPointF(r.right(), r.center().y()), dot_r, dot_r)


    def _draw_text_clip(self, painter: QPainter, clip: TextClip, is_selected: bool = False):
        entry = self._get_or_build_text_cache(clip)
        pad = entry.pad

        is_live_resizing = (
            is_selected
            and self.active_drag_mode in ("free_handle",)
            and self._live_resize_box is not None
        )

        if is_live_resizing:
            box_c = self._live_resize_box
            scale_fx = box_c.width() / max(1.0, float(entry.content_w))
            scale_fy = box_c.height() / max(1.0, float(entry.content_h))
            target_r = QRectF(
                box_c.left() - pad * scale_fx,
                box_c.top() - pad * scale_fy,
                entry.pixmap.width() * scale_fx,
                entry.pixmap.height() * scale_fy,
            )
            painter.drawPixmap(target_r.toRect(), entry.pixmap)
            box_r = QRectF(box_c.left() - 4, box_c.top() - 4, box_c.width() + 8, box_c.height() + 8)
        else:
            painter.drawPixmap(int(clip.x - pad), int(clip.y - pad), entry.pixmap)
            box_r = QRectF(clip.x - 4, clip.y - 4, entry.content_w + 8, entry.content_h + 8)

        if is_selected:
            inv_s = 1.0 / max(0.05, self.scale)
            white_pen = QPen(QColor("#ffffff"), 1.5 * inv_s, Qt.PenStyle.SolidLine)
            painter.setPen(white_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(box_r)

            mid_x = box_r.center().x()
            mid_y = box_r.center().y()
            handles = {
                'tl': box_r.topLeft(),
                'tr': box_r.topRight(),
                'bl': box_r.bottomLeft(),
                'br': box_r.bottomRight(),
                'tm': QPointF(mid_x, box_r.top()),
                'bm': QPointF(mid_x, box_r.bottom()),
                'lm': QPointF(box_r.left(), mid_y),
                'rm': QPointF(box_r.right(), mid_y)
            }

            dot_r = max(4.5, 6.0 * inv_s)
            painter.setPen(QPen(QColor("#18181b"), 1.3 * inv_s))
            painter.setBrush(QColor("#ffffff"))
            for k, pt in handles.items():
                if k in ('tl', 'tr', 'bl', 'br'):
                    painter.drawEllipse(QRectF(pt.x() - dot_r, pt.y() - dot_r, dot_r * 2, dot_r * 2))
                elif k in ('lm', 'rm'):
                    w_pill, h_pill = dot_r * 1.1, dot_r * 2.4
                    painter.drawRoundedRect(QRectF(pt.x() - w_pill / 2, pt.y() - h_pill / 2, w_pill, h_pill), w_pill / 2, w_pill / 2)
                else:
                    w_pill, h_pill = dot_r * 2.4, dot_r * 1.1
                    painter.drawRoundedRect(QRectF(pt.x() - w_pill / 2, pt.y() - h_pill / 2, w_pill, h_pill), h_pill / 2, h_pill / 2)

    # =================================================================
    # MOUSE EVENTS: KÉO TỰ DO 4 GÓC & 4 CẠNH (KÈM KHÓA BIÊN VIDEO)
    # =================================================================

    def _get_clip_handles(self, clip: TextClip) -> dict:
        entry = self._get_or_build_text_cache(clip)
        content_r = QRectF(float(clip.x), float(clip.y), float(entry.content_w), float(entry.content_h))
        box_r = QRectF(clip.x - 4, clip.y - 4, entry.content_w + 8, entry.content_h + 8)
        mid_x = box_r.center().x()
        mid_y = box_r.center().y()
        return {
            'content_box': content_r,
            'box': box_r,
            'tl': box_r.topLeft(),
            'tr': box_r.topRight(),
            'bl': box_r.bottomLeft(),
            'br': box_r.bottomRight(),
            'lm': QPointF(box_r.left(), mid_y),
            'rm': QPointF(box_r.right(), mid_y),
            'tm': QPointF(mid_x, box_r.top()),
            'bm': QPointF(mid_x, box_r.bottom())
        }

    def _detect_handle_at_screen_pos(self, m_pos: QPoint, hd: dict) -> Optional[str]:
        for key in ('tl', 'tr', 'bl', 'br', 'lm', 'rm', 'tm', 'bm'):
            s_pt = self.canvas_to_screen_pt(hd[key])
            if math.hypot(m_pos.x() - s_pt.x(), m_pos.y() - s_pt.y()) <= 18.0:
                return key

        tl_s = self.canvas_to_screen_pt(hd['box'].topLeft())
        br_s = self.canvas_to_screen_pt(hd['box'].bottomRight())
        s_rect = QRectF(tl_s, br_s)
        tol = 7.0
        in_x = (s_rect.left() - tol) <= m_pos.x() <= (s_rect.right() + tol)
        in_y = (s_rect.top() - tol) <= m_pos.y() <= (s_rect.bottom() + tol)
        if in_y and abs(m_pos.x() - s_rect.left()) <= tol:
            return 'lm'
        if in_y and abs(m_pos.x() - s_rect.right()) <= tol:
            return 'rm'
        if in_x and abs(m_pos.y() - s_rect.top()) <= tol:
            return 'tm'
        if in_x and abs(m_pos.y() - s_rect.bottom()) <= tol:
            return 'bm'
        return None

    def _apply_cursor_for_handle(self, handle_key: Optional[str]):
        cursor_map = {
            'tl': Qt.CursorShape.SizeFDiagCursor,
            'br': Qt.CursorShape.SizeFDiagCursor,
            'tr': Qt.CursorShape.SizeBDiagCursor,
            'bl': Qt.CursorShape.SizeBDiagCursor,
            'lm': Qt.CursorShape.SizeHorCursor,
            'rm': Qt.CursorShape.SizeHorCursor,
            'tm': Qt.CursorShape.SizeVerCursor,
            'bm': Qt.CursorShape.SizeVerCursor,
        }
        if handle_key in cursor_map:
            self.setCursor(cursor_map[handle_key])

    def _reset_border_hit_flags(self):
        self.hit_border_left = False
        self.hit_border_right = False
        self.hit_border_top = False
        self.hit_border_bottom = False

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            m_pos = event.pos()
            cx, cy = self.screen_to_canvas(m_pos.x(), m_pos.y())
            self._reset_border_hit_flags()

            if self.selected_clip_id:
                cur_clip = next((c for c in self.project.text_clips if c.id == self.selected_clip_id), None)
                if cur_clip and (cur_clip.start_time <= self.current_time <= cur_clip.end_time):
                    hd = self._get_clip_handles(cur_clip)
                    hit_handle = self._detect_handle_at_screen_pos(m_pos, hd)
                    if hit_handle:
                        self.active_drag_mode = "free_handle"
                        self.active_drag_handle = hit_handle
                        self.drag_start_mouse = QPoint(cx, cy)
                        self.drag_orig_box = QRectF(hd['content_box'])
                        self._live_resize_box = QRectF(hd['content_box'])
                        self.drag_start_font = cur_clip.font_size
                        self._apply_cursor_for_handle(hit_handle)
                        return

            hit_clip = None
            for clip in reversed(self.project.text_clips):
                if clip.start_time <= self.current_time <= clip.end_time:
                    r = self.get_clip_rect_on_canvas(clip)
                    if r.adjusted(-8, -8, 8, 8).contains(cx, cy):
                        hit_clip = clip
                        break

            if hit_clip:
                self.selected_clip_id = hit_clip.id
                self.active_drag_mode = "move_pos"
                self.drag_start_mouse = QPoint(cx, cy)
                self.drag_start_clip_pos = (hit_clip.x, hit_clip.y)
                self.drag_orig_box = QRectF(self.get_clip_rect_on_canvas(hit_clip))
                self.clip_selected.emit(hit_clip.id)
                self.setCursor(Qt.CursorShape.SizeAllCursor)
            else:
                self.selected_clip_id = None
                self.active_drag_mode = None
                self._live_resize_box = None
                self.show_snap_x = False
                self.show_snap_y = False
                self.clip_selected.emit("")
                self.setCursor(Qt.CursorShape.ArrowCursor)

            self.update()

    def mouseMoveEvent(self, event):
        m_pos = event.pos()
        cx, cy = self.screen_to_canvas(m_pos.x(), m_pos.y())
        mode = self.active_drag_mode

        if mode and self.selected_clip_id:
            target_clip = next((c for c in self.project.text_clips if c.id == self.selected_clip_id), None)
            if not target_clip:
                return

            dx = cx - self.drag_start_mouse.x()
            dy = cy - self.drag_start_mouse.y()
            self._reset_border_hit_flags()

            # TH 1: Kéo 4 góc hoặc 4 cạnh nhưng KHÔNG CHO VƯỢT RA NGOÀI KHUNG VIDEO (0..width, 0..height)
            if mode == "free_handle":
                orig = self.drag_orig_box
                left = orig.left()
                right = orig.right()
                top = orig.top()
                bottom = orig.bottom()
                h_key = self.active_drag_handle or ""

                min_w = 40.0
                min_h = 24.0
                max_vw = float(self.project.width)
                max_vh = float(self.project.height)

                if 'l' in h_key:
                    left = min(right - min_w, left + dx)
                    if left <= 0.0:
                        left = 0.0
                        self.hit_border_left = True
                if 'r' in h_key:
                    right = max(left + min_w, right + dx)
                    if right >= max_vw:
                        right = max_vw
                        self.hit_border_right = True
                if 't' in h_key:
                    top = min(bottom - min_h, top + dy)
                    if top <= 0.0:
                        top = 0.0
                        self.hit_border_top = True
                if 'b' in h_key:
                    bottom = max(top + min_h, bottom + dy)
                    if bottom >= max_vh:
                        bottom = max_vh
                        self.hit_border_bottom = True

                new_box = QRectF(QPointF(left, top), QPointF(right, bottom))
                self._live_resize_box = new_box

                target_clip.x = int(round(new_box.left()))
                target_clip.y = int(round(new_box.top()))
                target_clip.max_width = int(round(new_box.width()))
                target_clip.box_height = int(round(new_box.height()))

                if h_key in ('tl', 'tr', 'bl', 'br'):
                    scale_r = ((new_box.width() / max(1.0, orig.width())) + (new_box.height() / max(1.0, orig.height()))) * 0.5
                    target_clip.font_size = max(6, min(240, int(round(self.drag_start_font * scale_r))))

                if self._inspector_throttle.elapsed() > 45:
                    self.clip_geometry_changed.emit(target_clip.id, target_clip.x, target_clip.y, target_clip.font_size, target_clip.max_width)
                    self._inspector_throttle.restart()

                self.update()
                return

            # TH 2: Kéo di chuyển chữ nhưng KHÓA CHẶT TRONG 4 VIỀN CỐ ĐỊNH CỦA VIDEO
            elif mode == "move_pos":
                new_x = self.drag_start_clip_pos[0] + dx
                new_y = self.drag_start_clip_pos[1] + dy

                box_w = min(int(self.drag_orig_box.width()), self.project.width)
                box_h = min(int(self.drag_orig_box.height()), self.project.height)
                clip_cx = new_x + box_w // 2
                clip_cy = new_y + box_h // 2
                canvas_cx = self.project.width // 2
                canvas_cy = self.project.height // 2
                SNAP_THRESHOLD = 14

                if abs(clip_cx - canvas_cx) <= SNAP_THRESHOLD:
                    new_x = canvas_cx - box_w // 2
                    self.show_snap_x = True
                    self.snap_line_x = canvas_cx
                else:
                    self.show_snap_x = False

                if abs(clip_cy - canvas_cy) <= SNAP_THRESHOLD:
                    new_y = canvas_cy - box_h // 2
                    self.show_snap_y = True
                    self.snap_line_y = canvas_cy
                else:
                    self.show_snap_y = False

                # Giới hạn tuyệt đối quanh 4 cạnh video
                max_x = max(0, self.project.width - box_w)
                max_y = max(0, self.project.height - box_h)

                if new_x <= 0:
                    new_x = 0
                    self.hit_border_left = True
                elif new_x >= max_x:
                    new_x = max_x
                    self.hit_border_right = True

                if new_y <= 0:
                    new_y = 0
                    self.hit_border_top = True
                elif new_y >= max_y:
                    new_y = max_y
                    self.hit_border_bottom = True

                target_clip.x = new_x
                target_clip.y = new_y
                if self._inspector_throttle.elapsed() > 45:
                    self.clip_moved.emit(target_clip.id, target_clip.x, target_clip.y)
                    self._inspector_throttle.restart()
                self.update()
                return

        if self.selected_clip_id:
            cur_clip = next((c for c in self.project.text_clips if c.id == self.selected_clip_id), None)
            if cur_clip and (cur_clip.start_time <= self.current_time <= cur_clip.end_time):
                hd = self._get_clip_handles(cur_clip)
                hit_h = self._detect_handle_at_screen_pos(m_pos, hd)
                if hit_h:
                    self._apply_cursor_for_handle(hit_h)
                    return
                if hd['box'].contains(cx, cy):
                    self.setCursor(Qt.CursorShape.SizeAllCursor)
                    return

        for clip in reversed(self.project.text_clips):
            if clip.start_time <= self.current_time <= clip.end_time:
                r = self.get_clip_rect_on_canvas(clip)
                if r.contains(cx, cy):
                    self.setCursor(Qt.CursorShape.SizeAllCursor)
                    return

        self.setCursor(Qt.CursorShape.ArrowCursor)

    def mouseReleaseEvent(self, event):
        was_resizing = (self.active_drag_mode == "free_handle")
        self.active_drag_mode = None
        self.active_drag_handle = None
        self._live_resize_box = None
        self.show_snap_x = False
        self.show_snap_y = False
        self._reset_border_hit_flags()
        self.setCursor(Qt.CursorShape.ArrowCursor)

        if self.selected_clip_id:
            target_clip = next((c for c in self.project.text_clips if c.id == self.selected_clip_id), None)
            if target_clip:
                if was_resizing:
                    self.invalidate_text_cache(target_clip.id)
                self.clamp_clip_to_video_bounds(target_clip)
                self.clip_geometry_changed.emit(target_clip.id, target_clip.x, target_clip.y, target_clip.font_size, target_clip.max_width)
                self.clip_moved.emit(target_clip.id, target_clip.x, target_clip.y)

        self.update()

    def center_active_clip_h(self):
        if not self.selected_clip_id: return
        clip = next((c for c in self.project.text_clips if c.id == self.selected_clip_id), None)
        if not clip: return
        r = self.get_clip_rect_on_canvas(clip)
        clip.x = max(0, (self.project.width - r.width()) // 2)
        self.clamp_clip_to_video_bounds(clip)
        self.clip_moved.emit(clip.id, clip.x, clip.y)
        self.update()

    def center_active_clip_v(self):
        if not self.selected_clip_id: return
        clip = next((c for c in self.project.text_clips if c.id == self.selected_clip_id), None)
        if not clip: return
        r = self.get_clip_rect_on_canvas(clip)
        clip.y = max(0, (self.project.height - r.height()) // 2)
        self.clamp_clip_to_video_bounds(clip)
        self.clip_moved.emit(clip.id, clip.x, clip.y)
        self.update()

    def center_active_clip_both(self):
        self.center_active_clip_h()
        self.center_active_clip_v()


# =====================================================================
# MULTI-TRACK TIMELINE (HIỂN THỊ TẤT CẢ CÁC DÒNG TRACK RIÊNG BIỆT)
# =====================================================================

class ModernTimelineWidget(QWidget):
    """Hiển thị mỗi lớp chữ trên 1 dòng (track) riêng biệt thay vì đè lên nhau, hỗ trợ lăn chuột cuộn dọc."""
    time_changed = pyqtSignal(float)
    clip_selected = pyqtSignal(str)
    clip_duration_changed = pyqtSignal(str, float, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(168)
        self.setMaximumHeight(210)
        self.setMouseTracking(True)
        self.project: Optional[ProjectData] = None
        self.current_time: float = 0.0
        self.selected_clip_id: Optional[str] = None
        
        self.pixels_per_second = 50.0
        self.header_height = 26
        self.track_height = 36
        self.track_gap = 5
        self.label_col_w = 92
        self.scroll_y = 0

        self.drag_mode = None
        self.drag_clip_id = None
        self.drag_start_x = 0
        self.drag_orig_start = 0.0
        self.drag_orig_end = 0.0

    def set_project(self, project: ProjectData):
        self.project = project
        self.scroll_y = 0
        self._update_scale()
        self.update()

    def set_current_time(self, t: float):
        if not self.project: return
        self.current_time = max(0.0, min(t, self.project.duration))
        self.update()

    def set_selected_clip(self, clip_id: Optional[str]):
        self.selected_clip_id = clip_id
        self.update()

    def _update_scale(self):
        if not self.project or self.project.duration <= 0: return
        avail_w = max(100, self.width() - (self.label_col_w + 18))
        self.pixels_per_second = max(0.5, avail_w / self.project.duration)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_scale()

    def wheelEvent(self, event):
        if not self.project:
            return
        total_tracks = 1 + len(self.project.text_clips)
        content_h = total_tracks * (self.track_height + self.track_gap) + 8
        avail_h = max(1, self.height() - self.header_height)
        max_scroll = max(0, content_h - avail_h)
        delta = event.angleDelta().y()
        self.scroll_y = max(0, min(max_scroll, self.scroll_y - int(delta * 0.25)))
        self.update()

    def time_to_x(self, t: float) -> int:
        return int(self.label_col_w + t * self.pixels_per_second)

    def x_to_time(self, x: int) -> float:
        return max(0.0, (x - self.label_col_w) / max(0.00001, self.pixels_per_second))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.fillRect(self.rect(), QColor("#111116"))
        if not self.project: return

        # 1. Vùng các dòng Track (Nền Video + Từng lớp Văn Bản trên 1 dòng riêng)
        tracks_area = QRect(0, self.header_height, self.width(), self.height() - self.header_height)
        painter.save()
        painter.setClipRect(tracks_area)

        # Dòng 1: Track Video / Ảnh Nền
        t1_y = self.header_height + 5 - self.scroll_y
        painter.fillRect(QRect(0, t1_y, self.label_col_w - 4, self.track_height), QColor("#1c1c24"))
        painter.setPen(QColor("#38bdf8"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(QRect(6, t1_y, self.label_col_w - 10, self.track_height), Qt.AlignmentFlag.AlignVCenter, "🎬 Video Nền")

        bg_w = int(self.project.duration * self.pixels_per_second)
        bg_rect = QRect(self.label_col_w, t1_y + 2, bg_w, self.track_height - 4)
        painter.fillRect(bg_rect, QColor("#0e7490"))
        painter.setPen(QColor("#22d3ee"))
        painter.drawRoundedRect(bg_rect, 4, 4)
        painter.setPen(QColor("#ffffff"))
        fn = os.path.basename(self.project.bg_path) if self.project.bg_path else "Trống (Không có nền)"
        painter.drawText(bg_rect.adjusted(10, 0, -10, 0), Qt.AlignmentFlag.AlignVCenter, fn)

        # Các dòng tiếp theo: Mỗi lớp TextClip nằm trên 1 dòng riêng biệt
        for idx, clip in enumerate(self.project.text_clips):
            row_y = t1_y + (idx + 1) * (self.track_height + self.track_gap)
            is_sel = (clip.id == self.selected_clip_id)

            # Cột tên dòng bên trái
            lbl_bg = QColor("#272733") if is_sel else QColor("#1c1c24")
            painter.fillRect(QRect(0, row_y, self.label_col_w - 4, self.track_height), lbl_bg)
            painter.setPen(QColor("#38bdf8") if is_sel else QColor("#e4e4e7"))
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.drawText(
                QRect(6, row_y, self.label_col_w - 10, self.track_height),
                Qt.AlignmentFlag.AlignVCenter,
                f"📝 Chữ {idx + 1}"
            )

            # Thanh thời lượng của lớp chữ đó
            x1 = self.time_to_x(clip.start_time)
            x2 = self.time_to_x(clip.end_time)
            c_w = max(10, x2 - x1)
            c_rect = QRect(x1, row_y + 2, c_w, self.track_height - 4)

            if is_sel:
                c_fill = QColor("#0284c7")
                c_border = QColor("#38bdf8")
            else:
                c_fill = QColor("#1e3a8a") if idx % 2 == 0 else QColor("#0369a1")
                c_border = QColor("#1d4ed8")

            painter.fillRect(c_rect, c_fill)
            painter.setPen(QPen(c_border, 2 if is_sel else 1))
            painter.drawRoundedRect(c_rect, 4, 4)

            painter.setPen(QColor("#ffffff"))
            first_line = clip.text.replace('\n', ' ').strip()
            clip_title = f"{first_line[:65]}..." if len(first_line) > 65 else first_line
            painter.drawText(c_rect.adjusted(10, 0, -10, 0), Qt.AlignmentFlag.AlignVCenter, clip_title)

        painter.restore()

        # 2. Header Ruler (vẽ đè lên trên cùng để khi cuộn các dòng không tràn lên thước thời gian)
        ruler_r = QRect(0, 0, self.width(), self.header_height)
        painter.fillRect(ruler_r, QColor("#18181f"))
        painter.setPen(QColor("#2d2d38"))
        painter.drawLine(0, self.header_height, self.width(), self.header_height)

        total_rows = 1 + len(self.project.text_clips)
        painter.setPen(QColor("#38bdf8"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(QRect(6, 0, self.label_col_w - 8, self.header_height), Qt.AlignmentFlag.AlignVCenter, f"📚 {total_rows} Dòng")

        # Tính toán bước nhảy thông minh thích ứng theo tỷ lệ zoom / thời lượng thực tế
        # Đảm bảo giữa 2 nhãn thời gian luôn cách nhau ít nhất 85 pixel, không bao giờ đè chữ
        min_label_px = 85
        pps = max(0.00001, getattr(self, 'pixels_per_second', 1.0))
        raw_step = min_label_px / pps

        candidate_steps = [
            1, 2, 5, 10, 15, 30,
            60, 120, 300, 600, 900, 1800,
            3600, 7200, 10800, 14400, 21600, 28800, 43200, 86400
        ]
        step_sec = candidate_steps[-1]
        for cs in candidate_steps:
            if cs >= raw_step:
                step_sec = cs
                break

        cur_s = 0.0
        last_drawn_x = -999999
        painter.setFont(QFont("Segoe UI", 8))
        while cur_s <= self.project.duration:
            x = self.time_to_x(cur_s)
            if self.label_col_w <= x <= self.width() and (x - last_drawn_x >= min_label_px or last_drawn_x < 0):
                painter.setPen(QColor("#3f3f46"))
                painter.drawLine(x, self.header_height - 8, x, self.header_height)
                painter.setPen(QColor("#a1a1aa"))

                # Format nhãn thời gian gọn gàng theo độ dài tổng
                if self.project.duration >= 3600:
                    h_val = int(cur_s // 3600)
                    m_val = int((cur_s % 3600) // 60)
                    s_val = int(cur_s % 60)
                    if step_sec >= 3600:
                        lbl_t = f"{h_val}h00" if m_val == 0 else f"{h_val}h{m_val:02d}"
                    elif step_sec >= 60:
                        lbl_t = f"{h_val:02d}:{m_val:02d}"
                    else:
                        lbl_t = f"{h_val:02d}:{m_val:02d}:{s_val:02d}"
                else:
                    m_val = int(cur_s // 60)
                    s_val = int(cur_s % 60)
                    lbl_t = f"{m_val:02d}:{s_val:02d}"

                painter.drawText(x + 4, self.header_height - 6, lbl_t)
                last_drawn_x = x
            cur_s += step_sec

        # 3. Playhead
        ph_x = self.time_to_x(self.current_time)
        painter.setPen(QPen(QColor("#ef4444"), 2))
        painter.drawLine(ph_x, 0, ph_x, self.height())

        head_poly = QPainterPath()
        head_poly.moveTo(ph_x - 6, 0)
        head_poly.lineTo(ph_x + 6, 0)
        head_poly.lineTo(ph_x, 11)
        head_poly.closeSubpath()
        painter.fillPath(head_poly, QBrush(QColor("#ef4444")))

    def mousePressEvent(self, event):
        if not self.project: return
        x = event.pos().x()
        y = event.pos().y()

        if y < self.header_height + 4:
            self.drag_mode = "scrub"
            self._update_time_from_x(x)
            return

        t1_y = self.header_height + 5 - self.scroll_y
        for idx, clip in enumerate(self.project.text_clips):
            row_y = t1_y + (idx + 1) * (self.track_height + self.track_gap)
            if row_y <= y <= row_y + self.track_height:
                self.selected_clip_id = clip.id
                self.clip_selected.emit(clip.id)
                x1 = self.time_to_x(clip.start_time)
                x2 = self.time_to_x(clip.end_time)
                if x >= self.label_col_w:
                    if abs(x - x1) <= 8:
                        self.drag_mode = "trim_start"
                    elif abs(x - x2) <= 8:
                        self.drag_mode = "trim_end"
                    else:
                        self.drag_mode = "scrub"
                        self._update_time_from_x(x)
                    self.drag_clip_id = clip.id
                    self.drag_start_x = x
                    self.drag_orig_start = clip.start_time
                    self.drag_orig_end = clip.end_time
                self.update()
                return

        self.drag_mode = "scrub"
        self._update_time_from_x(x)

    def mouseMoveEvent(self, event):
        x = event.pos().x()
        if self.drag_mode == "scrub":
            self._update_time_from_x(x)
        elif self.drag_mode in ("trim_start", "trim_end") and self.drag_clip_id:
            clip = next((c for c in self.project.text_clips if c.id == self.drag_clip_id), None)
            if not clip: return
            dt = (x - self.drag_start_x) / max(0.00001, self.pixels_per_second)

            if self.drag_mode == "trim_start":
                new_s = max(0.0, min(self.drag_orig_start + dt, clip.end_time - 0.2))
                clip.start_time = new_s
                self.clip_duration_changed.emit(clip.id, clip.start_time, clip.end_time)
            elif self.drag_mode == "trim_end":
                new_e = max(clip.start_time + 0.2, min(self.drag_orig_end + dt, self.project.duration))
                clip.end_time = new_e
                self.clip_duration_changed.emit(clip.id, clip.start_time, clip.end_time)

            self.update()

    def mouseReleaseEvent(self, event):
        self.drag_mode = None
        self.drag_clip_id = None

    def _update_time_from_x(self, x: int):
        new_t = self.x_to_time(x)
        new_t = max(0.0, min(new_t, self.project.duration))
        self.current_time = new_t
        self.time_changed.emit(new_t)
        self.update()


# =====================================================================
# CLIP & BACKGROUND PROPERTIES INSPECTOR
# =====================================================================

class ClipPropertiesInspector(QWidget):
    property_changed = pyqtSignal()
    delete_clip_requested = pyqtSignal(str)
    duplicate_clip_requested = pyqtSignal(str)

    def __init__(self, canvas: VideoPreviewCanvas, parent=None):
        super().__init__(parent)
        self.canvas = canvas
        self.setMinimumWidth(345)
        self.setMaximumWidth(520)
        self.project: Optional[ProjectData] = None
        self.active_clip: Optional[TextClip] = None
        self._block_signals = False
        self._screen_picker: Optional[ScreenColorPickerOverlay] = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #2d2d38; background: #18181f; border-radius: 6px; }
            QTabBar::tab { background: #141419; color: #a1a1aa; padding: 7px 14px; font-weight: bold; border-top-left-radius: 6px; border-top-right-radius: 6px; }
            QTabBar::tab:selected { background: #272733; color: #38bdf8; border-bottom: 2px solid #38bdf8; }
        """)

        self.tab_adjust = QWidget()
        self.init_adjust_tab()
        self.tabs.addTab(self.tab_adjust, "🎨 Nền Video")

        self.tab_text = QWidget()
        self.init_text_tab()
        self.tabs.addTab(self.tab_text, "📝 Văn Bản")

        layout.addWidget(self.tabs)

    def init_adjust_tab(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        grp_light = QGroupBox("MÀU SẮC & ÁNH SÁNG NỀN (CHUẨN CAPCUT)")
        grp_light.setStyleSheet("QGroupBox { font-weight: bold; color: #38bdf8; border: 1px solid #2d2d38; border-radius: 6px; margin-top: 10px; padding-top: 12px; }")
        l_layout = QVBoxLayout(grp_light)

        l_layout.addWidget(QLabel("Phơi Sáng (Exposure):"))
        h_exp = QHBoxLayout()
        self.slider_exposure = QSlider(Qt.Orientation.Horizontal)
        self.slider_exposure.setRange(-100, 100)
        self.spin_exposure = QSpinBox()
        self.spin_exposure.setRange(-100, 100)
        self.slider_exposure.valueChanged.connect(self.spin_exposure.setValue)
        self.spin_exposure.valueChanged.connect(self.slider_exposure.setValue)
        self.slider_exposure.valueChanged.connect(self._on_adjust_changed)
        h_exp.addWidget(self.slider_exposure)
        h_exp.addWidget(self.spin_exposure)
        l_layout.addLayout(h_exp)

        l_layout.addWidget(QLabel("Vùng Sáng (Highlights):"))
        h_hl = QHBoxLayout()
        self.slider_highlights = QSlider(Qt.Orientation.Horizontal)
        self.slider_highlights.setRange(-100, 100)
        self.spin_highlights = QSpinBox()
        self.spin_highlights.setRange(-100, 100)
        self.slider_highlights.valueChanged.connect(self.spin_highlights.setValue)
        self.spin_highlights.valueChanged.connect(self.slider_highlights.setValue)
        self.slider_highlights.valueChanged.connect(self._on_adjust_changed)
        h_hl.addWidget(self.slider_highlights)
        h_hl.addWidget(self.spin_highlights)
        l_layout.addLayout(h_hl)

        l_layout.addWidget(QLabel("Tương Phản (Contrast):"))
        h_c = QHBoxLayout()
        self.slider_contrast = QSlider(Qt.Orientation.Horizontal)
        self.slider_contrast.setRange(-100, 100)
        self.spin_contrast = QSpinBox()
        self.spin_contrast.setRange(-100, 100)
        self.slider_contrast.valueChanged.connect(self.spin_contrast.setValue)
        self.spin_contrast.valueChanged.connect(self.slider_contrast.setValue)
        self.slider_contrast.valueChanged.connect(self._on_adjust_changed)
        h_c.addWidget(self.slider_contrast)
        h_c.addWidget(self.spin_contrast)
        l_layout.addLayout(h_c)

        l_layout.addWidget(QLabel("Độ Sáng (Brightness):"))
        h_b = QHBoxLayout()
        self.slider_bright = QSlider(Qt.Orientation.Horizontal)
        self.slider_bright.setRange(-100, 100)
        self.spin_bright = QSpinBox()
        self.spin_bright.setRange(-100, 100)
        self.slider_bright.valueChanged.connect(self.spin_bright.setValue)
        self.spin_bright.valueChanged.connect(self.slider_bright.setValue)
        self.slider_bright.valueChanged.connect(self._on_adjust_changed)
        h_b.addWidget(self.slider_bright)
        h_b.addWidget(self.spin_bright)
        l_layout.addLayout(h_b)

        l_layout.addWidget(QLabel("Độ Bão Hòa (Saturation):"))
        h_s = QHBoxLayout()
        self.slider_sat = QSlider(Qt.Orientation.Horizontal)
        self.slider_sat.setRange(-100, 100)
        self.spin_sat = QSpinBox()
        self.spin_sat.setRange(-100, 100)
        self.slider_sat.valueChanged.connect(self.spin_sat.setValue)
        self.spin_sat.valueChanged.connect(self.slider_sat.setValue)
        self.slider_sat.valueChanged.connect(self._on_adjust_changed)
        h_s.addWidget(self.slider_sat)
        h_s.addWidget(self.spin_sat)
        l_layout.addLayout(h_s)

        l_layout.addWidget(QLabel("Làm Mờ Nền (Blur):"))
        h_blur = QHBoxLayout()
        self.slider_blur = QSlider(Qt.Orientation.Horizontal)
        self.slider_blur.setRange(0, 50)
        self.spin_blur = QSpinBox()
        self.spin_blur.setRange(0, 50)
        self.slider_blur.valueChanged.connect(self.spin_blur.setValue)
        self.spin_blur.valueChanged.connect(self.slider_blur.setValue)
        self.slider_blur.valueChanged.connect(self._on_adjust_changed)
        h_blur.addWidget(self.slider_blur)
        h_blur.addWidget(self.spin_blur)
        l_layout.addLayout(h_blur)

        layout.addWidget(grp_light)

        btn_reset = QPushButton("↺ Đặt Lại Ánh Sáng Mặc Định")
        btn_reset.setStyleSheet("background: #3f3f46; color: #ffffff; padding: 6px; border-radius: 4px;")
        btn_reset.clicked.connect(self._reset_adjustments)
        layout.addWidget(btn_reset)

        layout.addStretch()
        scroll.setWidget(content)
        v = QVBoxLayout(self.tab_adjust)
        v.setContentsMargins(0, 0, 0, 0)
        v.addWidget(scroll)

    def init_text_tab(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        layout.addWidget(QLabel("Nội Dung Chữ:"))
        self.txt_content = QTextEdit()
        self.txt_content.setMaximumHeight(90)
        self.txt_content.textChanged.connect(self._on_text_content_changed)
        layout.addWidget(self.txt_content)

        h_align_row1 = QHBoxLayout()
        h_align_row1.setSpacing(6)
        btn_center_h = QPushButton("⬌ Giữa Ngang")
        btn_center_h.setStyleSheet("background: #272733; color: #38bdf8; padding: 5px 6px; border-radius: 4px; font-weight: bold;")
        btn_center_h.clicked.connect(self.canvas.center_active_clip_h)
        h_align_row1.addWidget(btn_center_h)

        btn_center_v = QPushButton("⬍ Giữa Dọc")
        btn_center_v.setStyleSheet("background: #272733; color: #38bdf8; padding: 5px 6px; border-radius: 4px; font-weight: bold;")
        btn_center_v.clicked.connect(self.canvas.center_active_clip_v)
        h_align_row1.addWidget(btn_center_v)
        layout.addLayout(h_align_row1)

        h_align_row2 = QHBoxLayout()
        h_align_row2.setSpacing(6)
        btn_center_both = QPushButton("✛ Giữa Màn Hình")
        btn_center_both.setStyleSheet("background: #0284c7; color: #ffffff; padding: 5px 6px; border-radius: 4px; font-weight: bold;")
        btn_center_both.clicked.connect(self.canvas.center_active_clip_both)
        h_align_row2.addWidget(btn_center_both)

        btn_snap_16_9 = QPushButton("📐 Chuẩn Khung 16:9")
        btn_snap_16_9.setStyleSheet("background: #1e293b; color: #34d399; padding: 5px 6px; border-radius: 4px; font-weight: bold; border: 1px solid #059669;")
        btn_snap_16_9.setToolTip("Tự động căn chỉnh độ rộng khung chữ, cỡ chữ 14 và khoảng cách dòng chuẩn CapCut 16:9")
        btn_snap_16_9.clicked.connect(self._snap_active_clip_16_9)
        h_align_row2.addWidget(btn_snap_16_9)
        layout.addLayout(h_align_row2)

        h_font = QHBoxLayout()
        h_font.setSpacing(6)
        self.combo_font = QComboBox()
        self.combo_font.setMinimumWidth(120)
        sys_fonts = QFontDatabase.families()
        common_fonts = ["Constantia", "Calibri", "Allura", "Segoe UI", "Arial", "Brush Script MT", "Times New Roman"]
        added = set()
        for cf in common_fonts:
            if cf in sys_fonts:
                self.combo_font.addItem(cf)
                added.add(cf)
        for f in sys_fonts:
            if f not in added:
                self.combo_font.addItem(f)
        self.combo_font.currentTextChanged.connect(self._on_font_changed)
        h_font.addWidget(self.combo_font, 2)

        self.spin_font_size = QSpinBox()
        self.spin_font_size.setRange(6, 250)
        self.spin_font_size.setValue(14)
        self.spin_font_size.setToolTip("Cỡ chữ đồng bộ theo thang đo chuẩn 16:9 của CapCut (Mặc định cảnh báo Intro: 14)")
        self.spin_font_size.valueChanged.connect(self._on_font_size_changed)
        h_font.addWidget(self.spin_font_size, 1)
        layout.addLayout(h_font)

        h_op = QHBoxLayout()
        h_op.setSpacing(6)
        h_op.addWidget(QLabel("Độ Mờ:"))
        self.slider_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_opacity.setRange(0, 100)
        self.slider_opacity.setValue(100)
        self.spin_opacity = QSpinBox()
        self.spin_opacity.setRange(0, 100)
        self.spin_opacity.setValue(100)
        self.spin_opacity.setSuffix("%")
        self.slider_opacity.valueChanged.connect(self.spin_opacity.setValue)
        self.spin_opacity.valueChanged.connect(self.slider_opacity.setValue)
        self.slider_opacity.valueChanged.connect(self._on_opacity_changed)
        h_op.addWidget(self.slider_opacity, 1)
        h_op.addWidget(self.spin_opacity)
        layout.addLayout(h_op)

        h_styles = QHBoxLayout()
        h_styles.setSpacing(4)
        self.btn_bold = QPushButton("B")
        self.btn_bold.setCheckable(True)
        self.btn_bold.setStyleSheet("font-weight: bold; padding: 5px;")
        self.btn_bold.toggled.connect(self._on_style_toggled)

        self.btn_italic = QPushButton("I")
        self.btn_italic.setCheckable(True)
        self.btn_italic.setStyleSheet("font-style: italic; padding: 5px;")
        self.btn_italic.toggled.connect(self._on_style_toggled)

        self.btn_underline = QPushButton("U")
        self.btn_underline.setCheckable(True)
        self.btn_underline.setStyleSheet("padding: 5px;")
        self.btn_underline.toggled.connect(self._on_style_toggled)

        self.btn_upper = QPushButton("TT")
        self.btn_upper.setStyleSheet("padding: 5px;")
        self.btn_upper.clicked.connect(lambda: self._set_casing("upper"))
        self.btn_title = QPushButton("Tt")
        self.btn_title.setStyleSheet("padding: 5px;")
        self.btn_title.clicked.connect(lambda: self._set_casing("title"))
        self.btn_lower = QPushButton("tt")
        self.btn_lower.setStyleSheet("padding: 5px;")
        self.btn_lower.clicked.connect(lambda: self._set_casing("lower"))

        for b in (self.btn_bold, self.btn_italic, self.btn_underline, self.btn_upper, self.btn_title, self.btn_lower):
            h_styles.addWidget(b, 1)
        layout.addLayout(h_styles)

        h_col = QHBoxLayout()
        h_col.setSpacing(6)
        h_col.addWidget(QLabel("Màu:"))
        self.btn_text_color = QPushButton()
        self.btn_text_color.setFixedHeight(26)
        self.btn_text_color.setStyleSheet("background: #ffffff; border: 1px solid #71717a; border-radius: 4px;")
        self.btn_text_color.clicked.connect(self._choose_text_color)
        h_col.addWidget(self.btn_text_color, 1)

        self.btn_eyedropper = QPushButton("💉 Chấm Màu")
        self.btn_eyedropper.setStyleSheet("background: #0f766e; color: #ffffff; font-size: 11px; padding: 5px 8px; border-radius: 4px; font-weight: bold;")
        self.btn_eyedropper.setToolTip("Chấm chọn trực tiếp bất kỳ màu nào đang hiển thị trên màn hình (kèm kính lúp 7x)")
        self.btn_eyedropper.clicked.connect(self._pick_screen_color_for_text)
        h_col.addWidget(self.btn_eyedropper)

        self.btn_theme_color = QPushButton("🎨 Màu Bìa")
        self.btn_theme_color.setStyleSheet("background: #1e293b; color: #38bdf8; font-size: 11px; padding: 5px 8px; border-radius: 4px; font-weight: bold;")
        self.btn_theme_color.setToolTip("Áp dụng màu chủ đạo tự động nhận diện từ tên truyện trong ảnh bìa/video")
        self.btn_theme_color.clicked.connect(self._apply_theme_color_direct)
        h_col.addWidget(self.btn_theme_color)
        layout.addLayout(h_col)

        h_align_select = QHBoxLayout()
        h_align_select.setSpacing(6)
        h_align_select.addWidget(QLabel("Căn Lề Chữ:"))
        self.combo_align = QComboBox()
        self.combo_align.addItems(["Căn Giữa", "Căn Trái", "Căn Phải"])
        self.combo_align.currentTextChanged.connect(self._on_align_changed)
        h_align_select.addWidget(self.combo_align, 1)
        layout.addLayout(h_align_select)

        grp_st = QGroupBox("VIỀN CHỮ (STROKE)")
        grp_st.setStyleSheet("QGroupBox { font-weight: bold; color: #a1a1aa; border: 1px solid #2d2d38; border-radius: 6px; margin-top: 6px; padding-top: 8px; }")
        st_layout = QVBoxLayout(grp_st)
        h_st1 = QHBoxLayout()
        self.chk_stroke = QCheckBox("Bật Viền")
        self.chk_stroke.setChecked(True)
        self.chk_stroke.toggled.connect(self._on_stroke_toggled)
        h_st1.addWidget(self.chk_stroke)

        self.btn_stroke_color = QPushButton()
        self.btn_stroke_color.setFixedSize(28, 22)
        self.btn_stroke_color.setStyleSheet("background: #000000; border: 1px solid #71717a; border-radius: 4px;")
        self.btn_stroke_color.clicked.connect(self._choose_stroke_color)
        h_st1.addWidget(self.btn_stroke_color)

        btn_pick_stroke = QPushButton("💉")
        btn_pick_stroke.setFixedSize(28, 22)
        btn_pick_stroke.setToolTip("Chấm màu trên màn hình cho Viền chữ")
        btn_pick_stroke.setStyleSheet("background: #272733; padding: 2px; border-radius: 4px;")
        btn_pick_stroke.clicked.connect(self._pick_screen_color_for_stroke)
        h_st1.addWidget(btn_pick_stroke)

        self.spin_stroke_w = QSpinBox()
        self.spin_stroke_w.setRange(1, 30)
        self.spin_stroke_w.setValue(2)
        self.spin_stroke_w.valueChanged.connect(self._on_stroke_w_changed)
        h_st1.addWidget(self.spin_stroke_w)
        st_layout.addLayout(h_st1)
        layout.addWidget(grp_st)

        grp_sh = QGroupBox("ĐỔ BÓNG (SHADOW)")
        grp_sh.setStyleSheet("QGroupBox { font-weight: bold; color: #a1a1aa; border: 1px solid #2d2d38; border-radius: 6px; margin-top: 6px; padding-top: 8px; }")
        sh_layout = QVBoxLayout(grp_sh)
        h_sh1 = QHBoxLayout()
        self.chk_shadow = QCheckBox("Bật Đổ Bóng")
        self.chk_shadow.setChecked(True)
        self.chk_shadow.toggled.connect(self._on_shadow_toggled)
        h_sh1.addWidget(self.chk_shadow)

        self.btn_shadow_color = QPushButton()
        self.btn_shadow_color.setFixedSize(28, 22)
        self.btn_shadow_color.setStyleSheet("background: #000000; border: 1px solid #71717a; border-radius: 4px;")
        self.btn_shadow_color.clicked.connect(self._choose_shadow_color)
        h_sh1.addWidget(self.btn_shadow_color)

        btn_pick_shadow = QPushButton("💉")
        btn_pick_shadow.setFixedSize(28, 22)
        btn_pick_shadow.setToolTip("Chấm màu trên màn hình cho Đổ bóng")
        btn_pick_shadow.setStyleSheet("background: #272733; padding: 2px; border-radius: 4px;")
        btn_pick_shadow.clicked.connect(self._pick_screen_color_for_shadow)
        h_sh1.addWidget(btn_pick_shadow)
        h_sh1.addStretch()
        sh_layout.addLayout(h_sh1)
        layout.addWidget(grp_sh)

        h_pos = QHBoxLayout()
        h_pos.setSpacing(6)
        h_pos.addWidget(QLabel("X:"))
        self.spin_pos_x = QSpinBox()
        self.spin_pos_x.setRange(0, 5000)
        self.spin_pos_x.valueChanged.connect(self._on_pos_changed)
        h_pos.addWidget(self.spin_pos_x, 1)

        h_pos.addWidget(QLabel("Y:"))
        self.spin_pos_y = QSpinBox()
        self.spin_pos_y.setRange(0, 5000)
        self.spin_pos_y.valueChanged.connect(self._on_pos_changed)
        h_pos.addWidget(self.spin_pos_y, 1)
        layout.addLayout(h_pos)

        h_wrap = QHBoxLayout()
        h_wrap.setSpacing(6)
        h_wrap.addWidget(QLabel("Rộng Khung (Wrap px):"))
        self.spin_max_w = QSpinBox()
        self.spin_max_w.setRange(0, 5000)
        self.spin_max_w.setValue(0)
        self.spin_max_w.valueChanged.connect(self._on_max_w_changed)
        h_wrap.addWidget(self.spin_max_w, 1)
        layout.addLayout(h_wrap)

        h_act = QHBoxLayout()
        h_act.setSpacing(6)
        self.btn_duplicate = QPushButton("📋 Nhân Bản")
        self.btn_duplicate.setStyleSheet("background: #272733; color: #38bdf8; padding: 6px; border-radius: 4px;")
        self.btn_duplicate.clicked.connect(self._on_duplicate_clicked)
        h_act.addWidget(self.btn_duplicate)

        self.btn_delete = QPushButton("🗑️ Xóa Chữ")
        self.btn_delete.setStyleSheet("background: #451a1a; color: #f87171; padding: 6px; border-radius: 4px;")
        self.btn_delete.clicked.connect(self._on_delete_clicked)
        h_act.addWidget(self.btn_delete)
        layout.addLayout(h_act)

        layout.addStretch()
        scroll.setWidget(content)
        v = QVBoxLayout(self.tab_text)
        v.setContentsMargins(0, 0, 0, 0)
        v.addWidget(scroll)

    def _pick_screen_color_for_text(self):
        if not self.active_clip:
            QMessageBox.information(self, "Chấm Màu", "Vui lòng bấm chọn một lớp chữ trước khi chấm màu!")
            return
        self._screen_picker = ScreenColorPickerOverlay()
        self._screen_picker.color_picked.connect(self._set_text_color_direct)
        self._screen_picker.show()

    def _pick_screen_color_for_stroke(self):
        if not self.active_clip:
            return
        self._screen_picker = ScreenColorPickerOverlay()
        def _apply_stroke_col(hex_col: str):
            if not self.active_clip:
                return
            self.active_clip.stroke_color = hex_col
            self.btn_stroke_color.setStyleSheet(f"background: {hex_col}; border: 1px solid #71717a; border-radius: 4px;")
            self.canvas.invalidate_text_cache(self.active_clip.id)
            self.property_changed.emit()
        self._screen_picker.color_picked.connect(_apply_stroke_col)
        self._screen_picker.show()

    def _pick_screen_color_for_shadow(self):
        if not self.active_clip:
            return
        self._screen_picker = ScreenColorPickerOverlay()
        def _apply_shadow_col(hex_col: str):
            if not self.active_clip:
                return
            self.active_clip.shadow_color = hex_col
            self.btn_shadow_color.setStyleSheet(f"background: {hex_col}; border: 1px solid #71717a; border-radius: 4px;")
            self.canvas.invalidate_text_cache(self.active_clip.id)
            self.property_changed.emit()
        self._screen_picker.color_picked.connect(_apply_shadow_col)
        self._screen_picker.show()

    def set_project(self, project: ProjectData):
        self._block_signals = True
        self.project = project
        self.slider_bright.setValue(project.brightness)
        self.spin_bright.setValue(project.brightness)
        self.slider_exposure.setValue(project.exposure)
        self.spin_exposure.setValue(project.exposure)
        self.slider_contrast.setValue(project.contrast)
        self.spin_contrast.setValue(project.contrast)
        self.slider_highlights.setValue(project.highlights)
        self.spin_highlights.setValue(project.highlights)
        self.slider_sat.setValue(project.saturation)
        self.spin_sat.setValue(project.saturation)
        self.slider_blur.setValue(project.blur)
        self.spin_blur.setValue(project.blur)
        self._block_signals = False

    def set_active_clip(self, clip: Optional[TextClip]):
        self._block_signals = True
        self.active_clip = clip
        if clip:
            self.tabs.setCurrentIndex(1)
            if self.txt_content.toPlainText() != clip.text:
                self.txt_content.setPlainText(clip.text)
            idx = self.combo_font.findText(clip.font_family)
            if idx >= 0: self.combo_font.setCurrentIndex(idx)
            self.spin_font_size.setValue(clip.font_size)
            self.slider_opacity.setValue(int(clip.opacity * 100))
            self.spin_opacity.setValue(int(clip.opacity * 100))
            self.btn_bold.setChecked(clip.bold)
            self.btn_italic.setChecked(clip.italic)
            self.btn_underline.setChecked(clip.underline)
            self.btn_text_color.setStyleSheet(f"background: {clip.color}; border: 1px solid #71717a; border-radius: 4px;")

            align_map = {"center": "Căn Giữa", "left": "Căn Trái", "right": "Căn Phải"}
            self.combo_align.setCurrentText(align_map.get(clip.alignment, "Căn Giữa"))

            self.chk_stroke.setChecked(clip.stroke_enabled)
            self.btn_stroke_color.setStyleSheet(f"background: {clip.stroke_color}; border: 1px solid #71717a; border-radius: 4px;")
            self.spin_stroke_w.setValue(clip.stroke_width)

            self.chk_shadow.setChecked(clip.shadow_enabled)
            self.btn_shadow_color.setStyleSheet(f"background: {clip.shadow_color}; border: 1px solid #71717a; border-radius: 4px;")

            self.spin_pos_x.setValue(clip.x)
            self.spin_pos_y.setValue(clip.y)
            self.spin_max_w.setValue(clip.max_width)
        self._block_signals = False

    def update_clip_pos(self, x: int, y: int):
        self._block_signals = True
        self.spin_pos_x.setValue(x)
        self.spin_pos_y.setValue(y)
        self._block_signals = False

    def update_clip_geometry(self, x: int, y: int, font_size: int, max_width: int):
        self._block_signals = True
        self.spin_pos_x.setValue(x)
        self.spin_pos_y.setValue(y)
        self.spin_font_size.setValue(font_size)
        self.spin_max_w.setValue(max_width)
        self._block_signals = False

    def _on_adjust_changed(self):
        if self._block_signals or not self.project: return
        self.project.brightness = self.slider_bright.value()
        self.project.exposure = self.slider_exposure.value()
        self.project.contrast = self.slider_contrast.value()
        self.project.highlights = self.slider_highlights.value()
        self.project.saturation = self.slider_sat.value()
        self.project.blur = self.slider_blur.value()
        self.canvas.invalidate_bg_cache()
        self.property_changed.emit()

    def _reset_adjustments(self):
        if not self.project: return
        if self.project.mode == "intro":
            self.slider_bright.setValue(0)
            self.slider_exposure.setValue(-50)
            self.slider_contrast.setValue(0)
            self.slider_highlights.setValue(-50)
            self.slider_sat.setValue(0)
            self.slider_blur.setValue(0)
        else:
            self.slider_bright.setValue(0)
            self.slider_exposure.setValue(0)
            self.slider_contrast.setValue(0)
            self.slider_highlights.setValue(0)
            self.slider_sat.setValue(0)
            self.slider_blur.setValue(0)
        self.canvas.invalidate_bg_cache()

    def _on_text_content_changed(self):
        if self._block_signals or not self.active_clip: return
        self.active_clip.text = self.txt_content.toPlainText()
        if self.project and self.project.mode == "intro" and self.active_clip.id == "clip_intro_warning" and self.active_clip.max_width <= 0:
            self.active_clip.max_width = int(self.project.width * 0.88)
            self.active_clip.x = (self.project.width - self.active_clip.max_width) // 2
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.canvas.clamp_clip_to_video_bounds(self.active_clip)
        self._block_signals = True
        self.spin_max_w.setValue(self.active_clip.max_width)
        self.spin_pos_x.setValue(self.active_clip.x)
        self.spin_pos_y.setValue(self.active_clip.y)
        self._block_signals = False
        self.property_changed.emit()

    def _on_font_changed(self, fn):
        if self._block_signals or not self.active_clip: return
        self.active_clip.font_family = fn
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.canvas.clamp_clip_to_video_bounds(self.active_clip)
        self.property_changed.emit()

    def _on_font_size_changed(self, sz):
        if self._block_signals or not self.active_clip: return
        self.active_clip.font_size = sz
        if self.project and self.project.mode == "intro" and (self.active_clip.id == "clip_intro_warning" or len(self.active_clip.text) > 40):
            if self.active_clip.max_width <= 0 or self.active_clip.max_width > int(self.project.width * 0.94):
                self.active_clip.max_width = int(self.project.width * 0.88)
                self.active_clip.x = (self.project.width - self.active_clip.max_width) // 2
            self.active_clip.box_height = 0
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.canvas.clamp_clip_to_video_bounds(self.active_clip)
        self._block_signals = True
        self.spin_max_w.setValue(self.active_clip.max_width)
        self.spin_pos_x.setValue(self.active_clip.x)
        self.spin_pos_y.setValue(self.active_clip.y)
        self._block_signals = False
        self.property_changed.emit()

    def _on_opacity_changed(self, val):
        if self._block_signals or not self.active_clip: return
        self.active_clip.opacity = val / 100.0
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.property_changed.emit()

    def _on_style_toggled(self):
        if self._block_signals or not self.active_clip: return
        self.active_clip.bold = self.btn_bold.isChecked()
        self.active_clip.italic = self.btn_italic.isChecked()
        self.active_clip.underline = self.btn_underline.isChecked()
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.property_changed.emit()

    def _set_casing(self, casing):
        if not self.active_clip: return
        self.active_clip.casing = casing
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.property_changed.emit()

    def _choose_text_color(self):
        if not self.active_clip: return
        col = QColorDialog.getColor(QColor(self.active_clip.color), self, "Chọn Màu Chữ")
        if col.isValid():
            self._set_text_color_direct(col.name())

    def _set_text_color_direct(self, hex_color: str):
        if not self.active_clip: return
        self.active_clip.color = hex_color
        self.btn_text_color.setStyleSheet(f"background: {hex_color}; border: 1px solid #71717a; border-radius: 4px;")
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.property_changed.emit()

    def _apply_theme_color_direct(self):
        if self.project and self.project.extracted_theme_color:
            self._set_text_color_direct(self.project.extracted_theme_color)

    def _choose_stroke_color(self):
        if not self.active_clip: return
        col = QColorDialog.getColor(QColor(self.active_clip.stroke_color), self, "Chọn Màu Viền")
        if col.isValid():
            self.active_clip.stroke_color = col.name()
            self.btn_stroke_color.setStyleSheet(f"background: {col.name()}; border: 1px solid #71717a; border-radius: 4px;")
            self.canvas.invalidate_text_cache(self.active_clip.id)
            self.property_changed.emit()

    def _choose_shadow_color(self):
        if not self.active_clip: return
        col = QColorDialog.getColor(QColor(self.active_clip.shadow_color), self, "Chọn Màu Bóng")
        if col.isValid():
            self.active_clip.shadow_color = col.name()
            self.btn_shadow_color.setStyleSheet(f"background: {col.name()}; border: 1px solid #71717a; border-radius: 4px;")
            self.canvas.invalidate_text_cache(self.active_clip.id)
            self.property_changed.emit()

    def _on_align_changed(self, txt):
        if self._block_signals or not self.active_clip: return
        align_map = {"Căn Giữa": "center", "Căn Trái": "left", "Căn Phải": "right"}
        self.active_clip.alignment = align_map.get(txt, "center")
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.property_changed.emit()

    def _on_stroke_toggled(self, checked):
        if self._block_signals or not self.active_clip: return
        self.active_clip.stroke_enabled = checked
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.property_changed.emit()

    def _on_stroke_w_changed(self, val):
        if self._block_signals or not self.active_clip: return
        self.active_clip.stroke_width = val
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.property_changed.emit()

    def _on_shadow_toggled(self, checked):
        if self._block_signals or not self.active_clip: return
        self.active_clip.shadow_enabled = checked
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.property_changed.emit()

    def _on_pos_changed(self):
        if self._block_signals or not self.active_clip: return
        self.active_clip.x = self.spin_pos_x.value()
        self.active_clip.y = self.spin_pos_y.value()
        self.canvas.clamp_clip_to_video_bounds(self.active_clip)
        self._block_signals = True
        self.spin_pos_x.setValue(self.active_clip.x)
        self.spin_pos_y.setValue(self.active_clip.y)
        self._block_signals = False
        self.property_changed.emit()

    def _on_max_w_changed(self, val):
        if self._block_signals or not self.active_clip: return
        if self.project:
            val = min(val, self.project.width)
        self.active_clip.max_width = val
        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.canvas.clamp_clip_to_video_bounds(self.active_clip)
        self._block_signals = True
        self.spin_max_w.setValue(self.active_clip.max_width)
        self.spin_pos_x.setValue(self.active_clip.x)
        self._block_signals = False
        self.property_changed.emit()

    def _snap_active_clip_16_9(self):
        if not self.active_clip or not self.project:
            return
        w = self.project.width
        h = self.project.height
        self.active_clip.box_height = 0

        if self.active_clip.id == "clip_intro_warning":
            parent_win = self.window()
            if hasattr(parent_win, '_auto_fit_warning_to_frame'):
                parent_win._auto_fit_warning_to_frame(self.active_clip, w, h)
        elif self.active_clip.id == "clip_watermark":
            self.active_clip.x = int((w - 80 * (w / 1920.0)) // 2)
            self.active_clip.y = int(h * 0.915)
            self.active_clip.font_size = 13
        else:
            self.active_clip.max_width = int(w * 0.88)
            self.active_clip.x = (w - self.active_clip.max_width) // 2

        self.canvas.invalidate_text_cache(self.active_clip.id)
        self.canvas.clamp_clip_to_video_bounds(self.active_clip)
        self.set_active_clip(self.active_clip)
        self.canvas.update()
        self.property_changed.emit()

    def _on_duplicate_clicked(self):
        if self.active_clip: self.duplicate_clip_requested.emit(self.active_clip.id)

    def _on_delete_clicked(self):
        if self.active_clip: self.delete_clip_requested.emit(self.active_clip.id)


# =====================================================================
# BATCH FFMPEG RENDER WORKER (KHÔNG VIỀN ĐEN & TỰ ĐỘNG FALLBACK CPU)
# =====================================================================

@dataclass
class BatchTaskItem:
    output_path: str
    project: ProjectData
    part_label_display: str = ""
    label: str = ""
    part_num: int = 1


class HardwareDevicePool:
    """
    Quản lý cấp phát luồng và token GPU/CPU tương tự như AdvancedRenderWorker ở toolxuatvideo.
    Hỗ trợ chạy đồng thời cả NVENC, QSV, AMF và CPU mà không xung đột tài nguyên.
    """
    def __init__(self, limits: Dict[str, int]):
        self.limits = {}
        for k, v in limits.items():
            if v and v > 0:
                self.limits[k.upper()] = int(v)
        if not self.limits:
            self.limits = {"CPU": 1}

        self.active = {k: 0 for k in self.limits}
        self.lock = threading.Lock()
        self.cond = threading.Condition(self.lock)

    def acquire(self, is_cancelled_func) -> str:
        """
        Cấp phát thiết bị phần cứng thông minh chia đều tải:
        1. Ưu tiên cấp ngay cho thiết bị đang rảnh rỗi (active == 0) để mọi GPU (NVENC, QSV...) đều có việc làm ngay (VD: 1.1 cho NVENC, 1.2 cho QSV).
        2. Sau đó cân bằng tải đều theo tỷ lệ tải hiện tại (active / limit).
        """
        prio_order = ["NVENC", "QSV", "AMF", "CPU"]
        with self.cond:
            while not is_cancelled_func():
                available = [
                    dev for dev in prio_order
                    if dev in self.limits and self.active[dev] < self.limits[dev]
                ]
                if not available:
                    self.cond.wait(timeout=0.05)
                    continue

                # 1. Bắt buộc mọi GPU đều có việc làm ngay từ đầu (active == 0)
                idle = [d for d in available if self.active[d] == 0]
                if idle:
                    chosen = idle[0]
                    self.active[chosen] += 1
                    return chosen

                # 2. Cân bằng tải đều đặn theo tỷ lệ luồng cấu hình
                chosen = min(
                    available,
                    key=lambda d: (self.active[d] / float(self.limits[d]), prio_order.index(d))
                )
                self.active[chosen] += 1
                return chosen
            return "CPU"

    def release(self, dev: str):
        with self.cond:
            dev_u = dev.upper()
            if dev_u in self.active:
                self.active[dev_u] = max(0, self.active[dev_u] - 1)
            self.cond.notify_all()


def disable_windows_power_throttling(pid_or_handle=None) -> bool:
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes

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
            throttle.Version = 1
            throttle.ControlMask = 0x1 | 0x4
            throttle.StateMask = 0

            ret = kernel32.SetProcessInformation(
                h_proc,
                4, # ProcessPowerThrottling
                ctypes.byref(throttle),
                ctypes.sizeof(throttle)
            )
            return bool(ret)
        finally:
            if need_close and h_proc:
                kernel32.CloseHandle(h_proc)
    except Exception:
        return False

FFMPEG_PROCESS_CREATION_FLAGS = (
    (subprocess.CREATE_NO_WINDOW | getattr(subprocess, "ABOVE_NORMAL_PRIORITY_CLASS", 0x00008000))
    if sys.platform == "win32" else 0
)

class BatchFFmpegWorker(QThread):
    """
    Tiến trình nền render video bằng FFmpeg:
    - Điều phối đa GPU song song (NVIDIA NVENC + Intel QSV + CPU) siêu tốc
    - Chuẩn hóa nền 1 lần duy nhất (giảm tải 100% CPU filter cho các phần sau)
    - Tự động điều chỉnh tỷ lệ 16:9 không viền đen
    - Ghi file an toàn không sinh xung đột moov atom
    - Chạy ở chế độ ABOVE_NORMAL_PRIORITY_CLASS và vô hiệu hóa triệt để Windows 11 Power Throttling
    """
    overall_progress = pyqtSignal(int, int, str)
    task_progress = pyqtSignal(float, str)
    batch_finished = pyqtSignal(bool, list, str)
    stats_progress = pyqtSignal(dict)

    def __init__(
        self,
        tasks: List[BatchTaskItem],
        encoder: str = "multi_gpu",
        bitrate_kbps: int = 2800,
        fps: int = 24,
        threads_config: Optional[Dict[str, int]] = None,
        preset: str = "p1"
    ):
        super().__init__()
        self.tasks = tasks
        self.encoder = encoder
        self.bitrate_kbps = bitrate_kbps
        self.fps = fps
        self.preset = preset
        self.threads_config = threads_config or {}
        self._is_cancelled = False
        self.temp_dir = ""
        self.normalized_bg_cache = {}
        self._active_procs = []
        self._procs_lock = threading.Lock()
        self._completed_count = 0
        self._count_lock = threading.Lock()

    def cancel(self):
        """Yêu cầu hủy quá trình render."""
        self._is_cancelled = True
        try:
            import audioyt_core_rs
            audioyt_core_rs.cancel_edit_video_batch_native()
        except Exception:
            pass
        with self._procs_lock:
            for proc in self._active_procs:
                try:
                    proc.terminate()
                except Exception:
                    pass

    def run(self):
        exported = []
        try:
            self.temp_dir = tempfile.mkdtemp(prefix="audioyt_render_")
            total = len(self.tasks)
            if total == 0:
                self.batch_finished.emit(True, [], "Không có tác vụ nào cần xuất.")
                return

            # 1. Chuẩn hóa video nền 1 lần duy nhất nếu có nhiều hơn 1 task và cùng dùng 1 video nền
            if total > 1:
                first_p = self.tasks[0].project
                if first_p.bg_path and os.path.exists(first_p.bg_path) and first_p.media_type != "image":
                    self._normalize_base_background(first_p)

            # 2. Render trước tất cả các layer Overlay PNG trong suốt
            for idx, task in enumerate(self.tasks, 1):
                if self._is_cancelled:
                    self.batch_finished.emit(False, exported, "Người dùng đã hủy quá trình render!")
                    return
                combined_png = os.path.join(self.temp_dir, f"overlay_combined_{idx}.png")
                self._render_all_clips_to_single_png(task.project, combined_png)
                setattr(task, '_overlay_png', combined_png)

            # --- THỬ NGHIỆM GỌI NATIVE TẦNG 1 & TẦNG 2: RUST CORE -> C++ ENGINE (Pure RAM Pipeline) ---
            try:
                try:
                    from core.cxx_bridge import ensure_cxx_dll_directories
                    ensure_cxx_dll_directories()
                except Exception:
                    pass
                import audioyt_core_rs
                if hasattr(audioyt_core_rs, "export_edit_video_batch_native"):
                    p0 = self.tasks[0].project
                    cfg_dict = {
                        "width": (p0.width // 2) * 2,
                        "height": (p0.height // 2) * 2,
                        "fps": self.fps,
                        "video_bitrate_kbps": self.bitrate_kbps,
                        "encoder": self.encoder,
                        "preset": self.preset or "p1",
                        "parallel_slots": max(1, sum(self.threads_config.values())) if self.threads_config else (2 if total > 1 else 1),
                        "use_nvenc": self.threads_config.get("nvenc", 1) > 0,
                        "use_qsv": self.threads_config.get("qsv", 1) > 0,
                        "use_amf": self.threads_config.get("amf", 0) > 0,
                        "low_priority": False,
                    }
                    jobs_data = []
                    for idx, task in enumerate(self.tasks, 1):
                        p = task.project
                        overlay = getattr(task, '_overlay_png', '')
                        jobs_data.append({
                            "job_id": idx,
                            "label": task.label or os.path.basename(task.output_path),
                            "bg_path": p.bg_path or "",
                            "overlay_path": overlay,
                            "output_path": task.output_path,
                            "start_sec": 0.0,
                            "duration_sec": max(0.1, float(p.duration)),
                            "is_image": (p.media_type == "image"),
                            "loop_video": True,
                            "brightness": float(p.brightness),
                            "exposure": float(p.exposure),
                            "contrast": float(p.contrast),
                            "highlights": float(p.highlights),
                            "saturation": float(p.saturation),
                            "blur": int(p.blur),
                        })

                    def native_cb(evt):
                        if not isinstance(evt, dict):
                            return
                        etype = evt.get("event")
                        if etype == "overall":
                            pct = evt.get("percent", 0)
                            st = evt.get("status", "")
                            self.overall_progress.emit(pct, total, st)
                            self.task_progress.emit(float(pct), st)
                        elif etype == "slot_stats" and hasattr(self, "stats_progress"):
                            self.stats_progress.emit(evt)

                    ok = audioyt_core_rs.export_edit_video_batch_native(
                        {"jobs": jobs_data},
                        cfg_dict,
                        native_cb
                    )
                    if ok:
                        for task in self.tasks:
                            if os.path.exists(task.output_path) and os.path.getsize(task.output_path) > 1024:
                                exported.append(task.output_path)
                        if len(exported) == total:
                            self.batch_finished.emit(True, exported, f"🎉 Đã xuất thành công {len(exported)} video nền siêu tốc (Pure RAM Pipeline)!")
                            return
            except Exception:
                pass

            # 3. Phân nhánh xử lý: Đơn lẻ (1 task) hoặc Đa GPU song song (N tasks)
            if total == 1:
                task = self.tasks[0]
                self.overall_progress.emit(1, 1, task.label)
                enc_choice = self._determine_single_encoder()
                success_task, err_log = self._run_ffmpeg_with_fallback(task, getattr(task, '_overlay_png'), enc_choice)
                if success_task and os.path.exists(task.output_path):
                    exported.append(task.output_path)
                    self.batch_finished.emit(True, exported, f"🎉 Đã xuất thành công 1 video!")
                elif self._is_cancelled:
                    self.batch_finished.emit(False, exported, "Người dùng đã hủy quá trình render!")
                else:
                    self.batch_finished.emit(False, exported, f"Lỗi render file {task.output_path}\nChi tiết FFmpeg:\n{err_log}")
                return

            # Chế độ Nhiều Video: Điều phối Đa GPU song song (NVENC + QSV + AMF + CPU)
            pool = HardwareDevicePool(self.threads_config)
            max_workers = sum(pool.limits.values())
            max_workers = max(1, min(max_workers, 32))

            errors = []
            exported_lock = threading.Lock()

            def execute_single_task(task: BatchTaskItem):
                if self._is_cancelled:
                    return

                dev = pool.acquire(lambda: self._is_cancelled)
                if self._is_cancelled:
                    pool.release(dev)
                    return

                enc = self._map_device_to_encoder(dev)
                try:
                    success, err_log = self._run_ffmpeg_with_fallback(task, getattr(task, '_overlay_png'), enc)
                    if success and os.path.exists(task.output_path):
                        with exported_lock:
                            exported.append(task.output_path)
                    elif not self._is_cancelled:
                        errors.append(f"• {os.path.basename(task.output_path)}: {err_log}")
                finally:
                    pool.release(dev)
                    with self._count_lock:
                        self._completed_count += 1
                        cur = self._completed_count
                    self.overall_progress.emit(cur, total, f"{task.label} [{dev}]")

            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = [executor.submit(execute_single_task, t) for t in self.tasks]
                concurrent.futures.wait(futures)

            if self._is_cancelled:
                self.batch_finished.emit(False, exported, "Người dùng đã hủy quá trình render!")
            elif errors:
                err_summary = "\n".join(errors[:5])
                self.batch_finished.emit(False, exported, f"Có lỗi xảy ra trong quá trình xuất:\n{err_summary}")
            else:
                self.batch_finished.emit(True, exported, f"🎉 Đã xuất thành công {len(exported)} video nền siêu tốc!")

        except Exception as e:
            self.batch_finished.emit(False, [], str(e))
        finally:
            if self.temp_dir and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _determine_single_encoder(self) -> str:
        if self.encoder and self.encoder != "multi_gpu":
            return self.encoder
        if self.threads_config.get("nvenc", 0) > 0:
            return "h264_nvenc"
        if self.threads_config.get("qsv", 0) > 0:
            return "h264_qsv"
        if self.threads_config.get("amf", 0) > 0:
            return "h264_amf"
        return "libx264"

    def _map_device_to_encoder(self, dev: str) -> str:
        d = dev.upper()
        if d == "NVENC":
            return "h264_nvenc"
        if d == "QSV":
            return "h264_qsv"
        if d == "AMF":
            return "h264_amf"
        return "libx264"

    def _normalize_base_background(self, p: ProjectData):
        """Chuẩn hóa video nền 1 lần duy nhất về đúng (width, height, fps, curves, color) vào cache_dir."""
        w = (p.width // 2) * 2
        h = (p.height // 2) * 2
        dur = max(1.0, p.duration)
        norm_file = os.path.join(self.temp_dir, "normalized_base_bg.mp4")

        v_base_filters = [
            f"scale={w}:{h}:force_original_aspect_ratio=increase",
            f"crop={w}:{h}",
            "setsar=1",
            f"fps={self.fps}",
            "setpts=N/FRAME_RATE/TB"
        ]
        if p.brightness != 0 or p.exposure != 0 or p.contrast != 0 or p.highlights != 0:
            lut = generate_adjustment_lut(p.brightness, p.exposure, p.contrast, p.highlights)
            pts = f"0/{lut[0]/255.0:.3f} 0.25/{lut[64]/255.0:.3f} 0.5/{lut[128]/255.0:.3f} 0.75/{lut[192]/255.0:.3f} 1/{lut[255]/255.0:.3f}"
            v_base_filters.append(f"curves=all='{pts}'")
        if p.saturation != 0:
            s_val = max(0.0, 1.0 + (p.saturation / 100.0))
            v_base_filters.append(f"eq=saturation={s_val:.3f}")
        if p.blur > 0:
            v_base_filters.append(f"gblur=sigma={max(1, p.blur // 2)}")

        cmd = [
            'ffmpeg', '-y', '-hide_banner',
            '-stream_loop', '-1',
            '-i', p.bg_path,
            '-vf', ','.join(v_base_filters),
            '-t', f"{dur:.2f}",
            '-an'
        ]

        if self.threads_config.get('nvenc', 0) > 0 or self.encoder == 'h264_nvenc':
            cmd.extend(['-c:v', 'h264_nvenc', '-preset', 'p1', '-tune', 'll', '-rc', 'vbr', '-b:v', f'{self.bitrate_kbps}k', '-pix_fmt', 'yuv420p'])
        elif self.threads_config.get('qsv', 0) > 0 or self.encoder == 'h264_qsv':
            cmd.extend(['-c:v', 'h264_qsv', '-low_power', '1', '-preset', 'veryfast', '-b:v', f'{self.bitrate_kbps}k', '-pix_fmt', 'nv12'])
        else:
            cmd.extend(['-c:v', 'libx264', '-preset', 'ultrafast', '-tune', 'fastdecode', '-b:v', f'{self.bitrate_kbps}k', '-pix_fmt', 'yuv420p'])

        cmd.append(norm_file)

        p_flags = FFMPEG_PROCESS_CREATION_FLAGS
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=p_flags)
            disable_windows_power_throttling(proc.pid)
            proc.wait()
            if os.path.exists(norm_file) and os.path.getsize(norm_file) > 1024:
                self.normalized_bg_cache[p.bg_path] = norm_file
        except Exception:
            pass

    def _run_ffmpeg_with_fallback(self, task: BatchTaskItem, overlay_png: str, initial_encoder: str) -> Tuple[bool, str]:
        encoders_to_try = [initial_encoder]
        if initial_encoder != "libx264":
            encoders_to_try.append("libx264")

        last_err = ""

        for enc in encoders_to_try:
            if self._is_cancelled:
                self._safe_remove(task.output_path)
                return False, "Đã hủy"

            # Pure RAM Pipeline: Render thẳng ra file đích, không sinh file .tmp.mp4 trung gian
            cmd = self._build_ffmpeg_cmd(task, overlay_png, enc, task.output_path)
            p_flags = FFMPEG_PROCESS_CREATION_FLAGS

            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding='utf-8',
                errors='replace',
                creationflags=p_flags
            )
            disable_windows_power_throttling(proc.pid)

            with self._procs_lock:
                self._active_procs.append(proc)

            time_pattern = re.compile(r"time=(\d+):(\d+):(\d+\.\d+)")
            total_dur = max(0.1, task.project.duration)
            log_tail = []

            while True:
                if self._is_cancelled:
                    proc.terminate()
                    break
                line = proc.stdout.readline()
                if not line and proc.poll() is not None:
                    break
                if line:
                    s_line = line.strip()
                    if s_line:
                        log_tail.append(s_line)
                        if len(log_tail) > 15:
                            log_tail.pop(0)
                    m = time_pattern.search(line)
                    if m and len(self.tasks) == 1:
                        h, mn, s = float(m.group(1)), float(m.group(2)), float(m.group(3))
                        cur_sec = h * 3600 + mn * 60 + s
                        pct = min(100.0, (cur_sec / total_dur) * 100.0)
                        self.task_progress.emit(pct, f"{cur_sec:.1f}s / {total_dur:.1f}s")

            proc.wait()
            with self._procs_lock:
                if proc in self._active_procs:
                    self._active_procs.remove(proc)

            if proc.returncode == 0 and os.path.exists(task.output_path) and os.path.getsize(task.output_path) > 1024:
                return True, ""
            else:
                self._safe_remove(task.output_path)
                last_err = "\n".join(log_tail[-6:])

        return False, last_err

    def _safe_remove(self, path: str):
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass

    def _render_all_clips_to_single_png(self, project: ProjectData, save_path: str):
        w = (project.width // 2) * 2
        h = (project.height // 2) * 2
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)

        painter = QPainter(img)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        # 1. Vẽ các thanh màu Solid Bars (nếu có trong project)
        for shape in getattr(project, 'shapes', []):
            sc = QColor(shape.color)
            sc.setAlphaF(max(0.0, min(1.0, shape.opacity)))
            sr = QRectF(float(shape.x), float(shape.y), float(shape.width), float(shape.height))
            painter.fillRect(sr, sc)
            if shape.border_width > 0:
                painter.setPen(QPen(QColor(shape.border_color), shape.border_width))
                painter.drawRect(sr)

        # 2. Vẽ các Text Clip
        for clip in project.text_clips:
            entry = render_clip_to_cache_entry(clip, w, h)
            painter.drawPixmap(int(clip.x - entry.pad), int(clip.y - entry.pad), entry.pixmap)

        painter.end()
        img.save(save_path, "PNG")

    def _build_ffmpeg_cmd(self, task: BatchTaskItem, overlay_png: str, encoder: str, out_path: str) -> List[str]:
        p = task.project
        w = (p.width // 2) * 2
        h = (p.height // 2) * 2
        dur_str = f"{p.duration:.2f}"

        cmd = ['ffmpeg', '-y', '-hide_banner']
        has_bg = bool(p.bg_path and os.path.exists(p.bg_path))
        is_normalized = p.bg_path in self.normalized_bg_cache

        if has_bg:
            bg_input_file = self.normalized_bg_cache[p.bg_path] if is_normalized else p.bg_path
            if p.media_type == "image":
                cmd.extend(['-loop', '1', '-thread_queue_size', '4096', '-i', bg_input_file])
            else:
                cmd.extend([
                    '-fflags', '+genpts+discardcorrupt',
                    '-thread_queue_size', '4096',
                    '-stream_loop', '-1',
                    '-i', bg_input_file
                ])
        else:
            cmd.extend(['-f', 'lavfi', '-i', f'color=c=black:s={w}x{h}:r={self.fps}'])

        cmd.extend(['-thread_queue_size', '4096', '-i', overlay_png])

        if is_normalized:
            filter_complex = "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v_out]"
        else:
            v_base_filters = [
                f"scale={w}:{h}:force_original_aspect_ratio=increase",
                f"crop={w}:{h}",
                "setsar=1",
                f"fps={self.fps}",
                "setpts=N/FRAME_RATE/TB"
            ]
            if p.brightness != 0 or p.exposure != 0 or p.contrast != 0 or p.highlights != 0:
                lut = generate_adjustment_lut(p.brightness, p.exposure, p.contrast, p.highlights)
                pts = f"0/{lut[0]/255.0:.3f} 0.25/{lut[64]/255.0:.3f} 0.5/{lut[128]/255.0:.3f} 0.75/{lut[192]/255.0:.3f} 1/{lut[255]/255.0:.3f}"
                v_base_filters.append(f"curves=all='{pts}'")
            if p.saturation != 0:
                s_val = max(0.0, 1.0 + (p.saturation / 100.0))
                v_base_filters.append(f"eq=saturation={s_val:.3f}")
            if p.blur > 0:
                v_base_filters.append(f"gblur=sigma={max(1, p.blur // 2)}")

            filter_complex = f"[0:v]{','.join(v_base_filters)}[v_base];[v_base][1:v]overlay=0:0:format=auto,format=yuv420p[v_out]"

        cmd.extend(['-filter_complex', filter_complex])
        cmd.extend(['-map', '[v_out]', '-an', '-t', dur_str])

        br = self.bitrate_kbps
        buf_size = f"{br * 2}k"
        gop_size = str(self.fps * 2)
        keyint_min = str(self.fps)

        if encoder in ('h264_nvenc', 'hevc_nvenc'):
            cmd.extend([
                '-c:v', encoder,
                '-preset', self.preset or 'p1',
                '-tune', 'll',
                '-rc', 'vbr',
                '-cq', '23',
                '-b:v', f'{br}k',
                '-maxrate', f'{int(br*1.4)}k',
                '-bufsize', buf_size,
                '-spatial_aq', '1',
                '-surfaces', '8'
            ])
            if encoder == 'h264_nvenc':
                cmd.extend(['-profile:v', 'high', '-pix_fmt', 'yuv420p'])
        elif encoder in ('h264_qsv', 'hevc_qsv'):
            cmd.extend([
                '-c:v', encoder,
                '-low_power', '1',
                '-preset', 'veryfast',
                '-async_depth', '4',
                '-global_quality', '23',
                '-b:v', f'{br}k',
                '-maxrate', f'{int(br*1.3)}k',
                '-bufsize', buf_size,
                '-pix_fmt', 'nv12'
            ])
        elif encoder in ('h264_amf', 'hevc_amf'):
            cmd.extend([
                '-c:v', encoder,
                '-quality', 'speed',
                '-rc', 'vbr_peak',
                '-qp_p', '23',
                '-qp_i', '23',
                '-b:v', f'{br}k',
                '-bufsize', buf_size
            ])
        else:
            cmd.extend([
                '-c:v', 'libx264',
                '-preset', 'ultrafast',
                '-tune', 'fastdecode,zerolatency',
                '-crf', '23',
                '-threads', '0',
                '-b:v', f'{br}k',
                '-maxrate', f'{int(br*1.3)}k',
                '-bufsize', buf_size,
                '-profile:v', 'high',
                '-pix_fmt', 'yuv420p'
            ])

        common_flags = [
            '-fps_mode', 'cfr',
            '-r', str(self.fps),
            '-g', gop_size,
            '-keyint_min', keyint_min,
            '-flags', '+cgop',
            '-avoid_negative_ts', 'make_zero',
            '-movflags', '+faststart'
        ]
        cmd.extend(common_flags)
        cmd.append(out_path)
        return cmd


class ExportIntroDialog(QDialog):
    def __init__(self, main_app, parent=None):
        super().__init__(parent)
        self.main_app = main_app
        self.project: ProjectData = getattr(main_app, 'intro_project', main_app.project)
        self.setWindowTitle("Xuất Video Intro (Cố Định 10 Giây)")
        self.resize(520, 420)
        self.setStyleSheet("""
            QDialog { background: #141419; color: #f4f4f5; font-family: 'Segoe UI', Arial; font-size: 12px; }
            QGroupBox { font-weight: bold; color: #34d399; border: 1px solid #2d2d38; border-radius: 6px; margin-top: 10px; padding-top: 12px; }
            QLineEdit, QSpinBox, QComboBox { background: #1c1c24; border: 1px solid #2d2d38; border-radius: 4px; padding: 5px 8px; color: #ffffff; }
        """)
        self.worker: Optional[BatchFFmpegWorker] = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        lbl_header = QLabel("🎬 XUẤT VIDEO INTRO CẢNH BÁO (10 GIÂY)")
        lbl_header.setStyleSheet("font-size: 13px; font-weight: bold; color: #34d399;")
        layout.addWidget(lbl_header)

        h_file = QHBoxLayout()
        h_file.addWidget(QLabel("File xuất:"))
        out_dir = self.project.videonen_folder or "Videonen"
        title = self.project.clean_story_title or "Truyen"
        default_fn = os.path.join(out_dir, f"{title} 0.mp4")
        self.txt_out_file = QLineEdit(default_fn)
        h_file.addWidget(self.txt_out_file, 2)
        btn_browse = QPushButton("Duyệt...")
        btn_browse.setStyleSheet("background: #272733; padding: 5px 12px;")
        btn_browse.clicked.connect(self._browse_file)
        h_file.addWidget(btn_browse)
        layout.addLayout(h_file)

        gb_cfg = QGroupBox("THÔNG SỐ RENDER (KHÓA THEO BẢN DỰNG)")
        c_layout = QVBoxLayout(gb_cfg)

        lbl_locked = QLabel(f"• Độ phân giải: <b>{self.project.width} x {self.project.height}</b> (🔒 Tràn viền 16:9 không viền đen)\n• Thời lượng: <b>10.0 giây</b> cố định (Chữ phủ đủ 10s)\n• Phơi sáng: <b>{self.project.exposure}</b> | Vùng sáng: <b>{self.project.highlights}</b>")
        lbl_locked.setStyleSheet("color: #38bdf8; font-size: 11px;")
        c_layout.addWidget(lbl_locked)

        h_enc = QHBoxLayout()
        h_enc.addWidget(QLabel("Bộ mã hóa:"))
        self.combo_encoder = QComboBox()
        det_gpu = detect_gpu_encoder()
        self.combo_encoder.addItem("GPU NVIDIA NVENC (h264_nvenc)", "h264_nvenc")
        self.combo_encoder.addItem("GPU Intel QSV (h264_qsv)", "h264_qsv")
        self.combo_encoder.addItem("GPU AMD AMF (h264_amf)", "h264_amf")
        self.combo_encoder.addItem("CPU libx264 (Chuẩn phổ biến)", "libx264")
        
        # Nạp cài đặt xuất đã lưu
        exp_cfg = getattr(self.main_app, 'saved_export_intro_settings', {})
        saved_enc = exp_cfg.get("encoder", det_gpu)
        idx = self.combo_encoder.findData(saved_enc)
        if idx >= 0: self.combo_encoder.setCurrentIndex(idx)
        else:
            idx = self.combo_encoder.findData(det_gpu)
            if idx >= 0: self.combo_encoder.setCurrentIndex(idx)
        h_enc.addWidget(self.combo_encoder, 2)
        c_layout.addLayout(h_enc)

        h_br = QHBoxLayout()
        h_br.addWidget(QLabel("Bitrate:"))
        self.combo_br_preset = QComboBox()
        self.combo_br_preset.addItems(["Khuyến nghị (Recommended)", "Thấp (Lower)", "Cao (Higher)", "Siêu nhẹ (Ultra Low)", "Tùy chỉnh (Custom)"])
        h_br.addWidget(self.combo_br_preset, 1)

        self.spin_bitrate = QSpinBox()
        self.spin_bitrate.setRange(200, 50000)
        self.spin_bitrate.setSuffix(" kbps")
        h_br.addWidget(self.spin_bitrate, 1)

        saved_preset = exp_cfg.get("bitrate_preset", "Khuyến nghị (Recommended)")
        self.combo_br_preset.setCurrentText(saved_preset)
        self.combo_br_preset.currentTextChanged.connect(self._on_br_preset_changed)

        saved_br_val = exp_cfg.get("bitrate_kbps", 0)
        if saved_br_val > 0:
            self.spin_bitrate.setValue(saved_br_val)
        else:
            self._on_br_preset_changed(self.combo_br_preset.currentText())
        c_layout.addLayout(h_br)

        layout.addWidget(gb_cfg)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("QProgressBar { height: 16px; text-align: center; background: #0a0a0c; border: 1px solid #2d2d38; border-radius: 4px; } QProgressBar::chunk { background: #10b981; }")
        layout.addWidget(self.progress_bar)

        self.lbl_status = QLabel("")
        self.lbl_status.setStyleSheet("color: #34d399; font-weight: bold;")
        self.lbl_status.setVisible(False)
        layout.addWidget(self.lbl_status)

        h_btn = QHBoxLayout()
        self.btn_cancel = QPushButton("Hủy")
        self.btn_cancel.setStyleSheet("background: #272733; color: #a1a1aa; padding: 7px 16px; border-radius: 4px;")
        self.btn_cancel.clicked.connect(self._cancel_or_close)
        h_btn.addWidget(self.btn_cancel)

        self.btn_start = QPushButton("🚀 Bắt Đầu Xuất Intro")
        self.btn_start.setStyleSheet("background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #059669, stop:1 #10b981); color: #ffffff; font-weight: bold; padding: 7px 22px; border-radius: 4px;")
        self.btn_start.clicked.connect(self._start_render)
        h_btn.addWidget(self.btn_start)
        layout.addLayout(h_btn)

    def _browse_file(self):
        f, _ = QFileDialog.getSaveFileName(self, "Chọn Nơi Lưu Intro", self.txt_out_file.text(), "MP4 Video (*.mp4)")
        if f: self.txt_out_file.setText(f)

    def _on_br_preset_changed(self, preset):
        if not hasattr(self, 'spin_bitrate'):
            return
        res_key = "1080P"
        for k, info in RESOLUTION_RULES.items():
            if info["width"] == self.project.width and info["height"] == self.project.height:
                res_key = k
                break
        if preset != "Tùy chỉnh (Custom)":
            val = BITRATE_MAP.get(res_key, {}).get(preset, 1000)
            self.spin_bitrate.setValue(val)

    def _save_dialog_settings(self):
        if hasattr(self.main_app, 'saved_export_intro_settings'):
            self.main_app.saved_export_intro_settings = {
                "encoder": self.combo_encoder.currentData(),
                "bitrate_preset": self.combo_br_preset.currentText(),
                "bitrate_kbps": self.spin_bitrate.value(),
                "fps": 24
            }
            self.main_app._save_settings()

    def closeEvent(self, event):
        self._save_dialog_settings()
        super().closeEvent(event)

    def _start_render(self):
        self._save_dialog_settings()
        out_path = self.txt_out_file.text().strip()
        if not out_path: return
        os.makedirs(os.path.dirname(out_path), exist_ok=True)

        if os.path.exists(out_path):
            res = QMessageBox.question(
                self, "File Đã Tồn Tại",
                f"File video intro sau đã tồn tại:\n<b>{os.path.basename(out_path)}</b>\n\nBạn có muốn <b>Ghi Đè (Overwrite)</b> không?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes
            )
            if res != QMessageBox.StandardButton.Yes:
                return

        self.btn_start.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.lbl_status.setVisible(True)
        self.lbl_status.setText("Đang khởi tạo FFmpeg render Intro...")

        encoder = self.combo_encoder.currentData()
        bitrate = self.spin_bitrate.value()
        fps = 24

        p_copy = clone_project_data(self.project)
        p_copy.duration = 10.0
        for c in p_copy.text_clips:
            c.start_time = 0.0
            c.end_time = 10.0

        task = BatchTaskItem(
            output_path=out_path,
            project=p_copy,
            part_label_display="Intro 0",
            label=f"Intro: {os.path.basename(out_path)}"
        )

        self.worker = BatchFFmpegWorker([task], encoder, bitrate, fps)

        def on_prog(pct, msg):
            self.progress_bar.setValue(int(pct))
            self.lbl_status.setText(f"Đang xuất: {int(pct)}% ({msg})")

        def on_done(success, exported, msg):
            self.btn_start.setEnabled(True)
            self.progress_bar.setValue(100)
            if success:
                res = QMessageBox.information(
                    self, "Hoàn Tất Xuất Intro",
                    f"{msg}\nĐã lưu tại:\n{out_path}\n\nBạn có muốn mở thư mục chứa video không?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if res == QMessageBox.StandardButton.Yes:
                    if os.name == 'nt':
                        os.system(f'explorer /select,"{os.path.abspath(out_path)}"')
                self.accept()
            else:
                QMessageBox.critical(self, "Lỗi Render", msg)

        self.worker.task_progress.connect(on_prog)
        self.worker.batch_finished.connect(on_done)
        self.worker.start()

    def _cancel_or_close(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(1000)
        self.reject()


class GameplayBatchWorker(QThread):
    """
    Tiến trình nền FFmpeg cắt video gameplay dài theo Kế Hoạch Ảo và đắp Template Layer.
    Tự động điều phối Đa GPU song song (NVENC + QSV + CPU) và fallback an toàn.
    """
    overall_progress = pyqtSignal(int, int, str)
    task_progress = pyqtSignal(float, str)
    batch_finished = pyqtSignal(bool, list, str)
    stats_progress = pyqtSignal(dict)

    def __init__(
        self,
        gameplay_video_path: str,
        slice_tasks: List[Dict[str, Any]],
        base_project: ProjectData,
        threads_config: Optional[Dict[str, int]] = None,
        bitrate_kbps: int = 2800,
        fps: int = 24,
        preset: str = "p1"
    ):
        super().__init__()
        self.gameplay_video_path = gameplay_video_path
        self.slice_tasks = slice_tasks
        self.base_project = base_project
        self.threads_config = threads_config or {}
        self.bitrate_kbps = bitrate_kbps
        self.fps = fps
        self.preset = preset
        self._is_cancelled = False
        self.temp_dir = ""
        self._active_procs = []
        self._procs_lock = threading.Lock()
        self._completed_count = 0
        self._count_lock = threading.Lock()

    def cancel(self):
        """Hủy tiến trình render."""
        self._is_cancelled = True
        try:
            import audioyt_core_rs
            audioyt_core_rs.cancel_edit_video_batch_native()
        except Exception:
            pass
        with self._procs_lock:
            for proc in self._active_procs:
                try:
                    proc.terminate()
                except Exception:
                    pass

    def run(self):
        exported = []
        try:
            self.temp_dir = tempfile.mkdtemp(prefix="audioyt_gameplay_slice_")
            total = len(self.slice_tasks)
            if total == 0:
                self.batch_finished.emit(True, [], "Không có đoạn gameplay nào cần xuất.")
                return

            # 1. Chuẩn bị trước các Overlay PNG cho từng phần
            for idx, task in enumerate(self.slice_tasks, 1):
                if self._is_cancelled:
                    self.batch_finished.emit(False, exported, "Người dùng đã hủy quá trình cắt video!")
                    return

                part_text = task.get("part_label_text") or f"Phần {task.get('part_num', 1)}"
                p_part = clone_project_data(self.base_project)
                for clip in p_part.text_clips:
                    if clip.id == "clip_part" or re.search(r'phần', clip.text, re.I):
                        clip.text = part_text

                overlay_png = os.path.join(self.temp_dir, f"overlay_gameplay_{idx}.png")
                self._render_template_to_png(p_part, overlay_png)
                task['_overlay_png'] = overlay_png

            # --- THỬ NGHIỆM GỌI NATIVE TẦNG 1 & TẦNG 2: RUST CORE -> C++ ENGINE (Pure RAM Pipeline) ---
            try:
                try:
                    from core.cxx_bridge import ensure_cxx_dll_directories
                    ensure_cxx_dll_directories()
                except Exception:
                    pass
                import audioyt_core_rs
                if hasattr(audioyt_core_rs, "export_edit_video_batch_native"):
                    p0 = self.base_project
                    cfg_dict = {
                        "width": (p0.width // 2) * 2,
                        "height": (p0.height // 2) * 2,
                        "fps": self.fps,
                        "video_bitrate_kbps": self.bitrate_kbps,
                        "encoder": "multi_gpu",
                        "preset": self.preset or "p1",
                        "parallel_slots": max(1, sum(self.threads_config.values())) if self.threads_config else (2 if total > 1 else 1),
                        "use_nvenc": self.threads_config.get("nvenc", 1) > 0,
                        "use_qsv": self.threads_config.get("qsv", 1) > 0,
                        "use_amf": self.threads_config.get("amf", 0) > 0,
                        "low_priority": False,
                    }
                    jobs_data = []
                    for idx, task in enumerate(self.slice_tasks, 1):
                        part_label = task.get("part_display", f"Phần {idx}")
                        jobs_data.append({
                            "job_id": idx,
                            "label": part_label,
                            "bg_path": self.gameplay_video_path,
                            "overlay_path": task.get('_overlay_png', ''),
                            "output_path": task["output_path"],
                            "start_sec": float(task.get("start_sec", 0.0)),
                            "duration_sec": max(0.1, float(task.get("dur_sec", 10.0))),
                            "is_image": False,
                            "loop_video": False,
                            "brightness": float(p0.brightness),
                            "exposure": float(p0.exposure),
                            "contrast": float(p0.contrast),
                            "highlights": float(p0.highlights),
                            "saturation": float(p0.saturation),
                            "blur": int(p0.blur),
                        })

                    def native_cb(evt):
                        if not isinstance(evt, dict):
                            return
                        etype = evt.get("event")
                        if etype == "overall":
                            pct = evt.get("percent", 0)
                            st = evt.get("status", "")
                            self.overall_progress.emit(pct, total, st)
                            self.task_progress.emit(float(pct), st)
                        elif etype == "slot_stats" and hasattr(self, "stats_progress"):
                            self.stats_progress.emit(evt)

                    ok = audioyt_core_rs.export_edit_video_batch_native(
                        {"jobs": jobs_data},
                        cfg_dict,
                        native_cb
                    )
                    if ok:
                        for task in self.slice_tasks:
                            if os.path.exists(task["output_path"]) and os.path.getsize(task["output_path"]) > 1024:
                                exported.append(task["output_path"])
                        if len(exported) == total:
                            self.batch_finished.emit(True, exported, f"🎉 Đã cắt thành công {len(exported)} video nền gameplay siêu tốc (Pure RAM Pipeline)!")
                            return
            except Exception:
                pass

            # 2. Xử lý đơn lẻ (1 task)
            if total == 1:
                task = self.slice_tasks[0]
                fn = os.path.basename(task.get("output_path", "1,1.mp4"))
                part_label = task.get("part_display", "Phần 1")
                self.overall_progress.emit(1, 1, f"{part_label}: {fn}")

                enc = self._determine_single_encoder()
                success, err_log = self._run_ffmpeg_slice_task(task, task['_overlay_png'], enc)
                if success and os.path.exists(task["output_path"]):
                    exported.append(task["output_path"])
                    self.batch_finished.emit(True, exported, f"🎉 Đã cắt thành công 1 video nền gameplay!")
                elif self._is_cancelled:
                    self.batch_finished.emit(False, exported, "Người dùng đã hủy quá trình cắt video!")
                else:
                    self.batch_finished.emit(False, exported, f"Lỗi khi xử lý {fn}\nChi tiết FFmpeg:\n{err_log}")
                return

            # 3. Xử lý nhiều đoạn song song Đa GPU (NVENC + QSV + CPU)
            pool = HardwareDevicePool(self.threads_config)
            max_workers = sum(pool.limits.values())
            max_workers = max(1, min(max_workers, 32))

            errors = []
            exported_lock = threading.Lock()

            def execute_slice_task(task: Dict[str, Any]):
                if self._is_cancelled:
                    return

                dev = pool.acquire(lambda: self._is_cancelled)
                if self._is_cancelled:
                    pool.release(dev)
                    return

                enc = self._map_device_to_encoder(dev)
                fn = os.path.basename(task.get("output_path", ""))
                try:
                    success, err_log = self._run_ffmpeg_slice_task(task, task['_overlay_png'], enc)
                    if success and os.path.exists(task["output_path"]):
                        with exported_lock:
                            exported.append(task["output_path"])
                    elif not self._is_cancelled:
                        errors.append(f"• {fn}: {err_log}")
                finally:
                    pool.release(dev)
                    with self._count_lock:
                        self._completed_count += 1
                        cur = self._completed_count
                    part_label = task.get("part_display", fn)
                    self.overall_progress.emit(cur, total, f"{part_label} [{dev}]")

            with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = [executor.submit(execute_slice_task, t) for t in self.slice_tasks]
                concurrent.futures.wait(futures)

            if self._is_cancelled:
                self.batch_finished.emit(False, exported, "Người dùng đã hủy quá trình cắt video!")
            elif errors:
                err_summary = "\n".join(errors[:5])
                self.batch_finished.emit(False, exported, f"Có lỗi xảy ra trong quá trình cắt video:\n{err_summary}")
            else:
                self.batch_finished.emit(True, exported, f"🎉 Đã cắt thành công {len(exported)} video nền gameplay!")

        except Exception as e:
            self.batch_finished.emit(False, [], str(e))
        finally:
            if self.temp_dir and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _determine_single_encoder(self) -> str:
        if self.threads_config.get("nvenc", 0) > 0:
            return "h264_nvenc"
        if self.threads_config.get("qsv", 0) > 0:
            return "h264_qsv"
        if self.threads_config.get("amf", 0) > 0:
            return "h264_amf"
        return "libx264"

    def _map_device_to_encoder(self, dev: str) -> str:
        d = dev.upper()
        if d == "NVENC":
            return "h264_nvenc"
        if d == "QSV":
            return "h264_qsv"
        if d == "AMF":
            return "h264_amf"
        return "libx264"

    def _render_template_to_png(self, project: ProjectData, save_path: str):
        w = (project.width // 2) * 2
        h = (project.height // 2) * 2
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)

        painter = QPainter(img)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        # 1. Vẽ các shape solid bars (nếu có)
        for shape in getattr(project, 'shapes', []):
            sc = QColor(shape.color)
            sc.setAlphaF(max(0.0, min(1.0, shape.opacity)))
            sr = QRectF(float(shape.x), float(shape.y), float(shape.width), float(shape.height))
            painter.fillRect(sr, sc)
            if shape.border_width > 0:
                painter.setPen(QPen(QColor(shape.border_color), shape.border_width))
                painter.drawRect(sr)

        # 2. Vẽ các Text Clip
        for clip in project.text_clips:
            entry = render_clip_to_cache_entry(clip, w, h)
            painter.drawPixmap(int(clip.x - entry.pad), int(clip.y - entry.pad), entry.pixmap)

        painter.end()
        img.save(save_path, "PNG")

    def _run_ffmpeg_slice_task(self, task: Dict[str, Any], overlay_png: str, initial_encoder: str) -> Tuple[bool, str]:
        encoders_to_try = [initial_encoder]
        if initial_encoder != "libx264":
            encoders_to_try.append("libx264")

        out_path = task["output_path"]
        last_err = ""

        for enc in encoders_to_try:
            if self._is_cancelled:
                self._safe_remove(out_path)
                return False, "Đã hủy"

            # Pure RAM Pipeline: Render thẳng ra file đích, không sinh file .tmp.mp4 trung gian
            cmd = self._build_ffmpeg_cmd(task, overlay_png, enc, out_path)
            p_flags = FFMPEG_PROCESS_CREATION_FLAGS

            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding='utf-8',
                errors='replace',
                creationflags=p_flags
            )
            disable_windows_power_throttling(proc.pid)

            with self._procs_lock:
                self._active_procs.append(proc)

            time_pattern = re.compile(r"time=(\d+):(\d+):(\d+\.\d+)")
            dur_target = max(0.1, float(task.get("dur_sec", 10.0)))
            log_tail = []

            while True:
                if self._is_cancelled:
                    proc.terminate()
                    break
                line = proc.stdout.readline()
                if not line and proc.poll() is not None:
                    break
                if line:
                    s_line = line.strip()
                    if s_line:
                        log_tail.append(s_line)
                        if len(log_tail) > 15:
                            log_tail.pop(0)
                    m = time_pattern.search(line)
                    if m and len(self.slice_tasks) == 1:
                        h, mn, s = float(m.group(1)), float(m.group(2)), float(m.group(3))
                        cur_sec = h * 3600 + mn * 60 + s
                        pct = min(100.0, (cur_sec / dur_target) * 100.0)
                        self.task_progress.emit(pct, f"{cur_sec:.1f}s / {dur_target:.1f}s")

            proc.wait()
            with self._procs_lock:
                if proc in self._active_procs:
                    self._active_procs.remove(proc)

            if proc.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 1024:
                return True, ""
            else:
                self._safe_remove(out_path)
                last_err = "\n".join(log_tail[-6:])

        return False, last_err

    def _safe_remove(self, path: str):
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass

    def _build_ffmpeg_cmd(self, task: Dict[str, Any], overlay_png: str, encoder: str, out_path: str) -> List[str]:
        p = self.base_project
        w = (p.width // 2) * 2
        h = (p.height // 2) * 2
        start_sec = float(task.get("start_sec", 0.0))
        dur_sec = float(task.get("dur_sec", 10.0))

        # Tối ưu tua nhanh siêu tốc: -ss đặt TRƯỚC -i để seek ở tầng demuxer
        cmd = [
            'ffmpeg', '-y', '-hide_banner',
            '-ss', f"{start_sec:.2f}",
            '-t', f"{dur_sec:.2f}",
            '-stream_loop', '-1',
            '-thread_queue_size', '4096',
            '-i', self.gameplay_video_path,
            '-thread_queue_size', '4096',
            '-i', overlay_png
        ]

        v_base_filters = [
            f"scale={w}:{h}:force_original_aspect_ratio=increase",
            f"crop={w}:{h}",
            "setsar=1",
            f"fps={self.fps}",
            "setpts=N/FRAME_RATE/TB"
        ]

        if p.brightness != 0 or p.exposure != 0 or p.contrast != 0 or p.highlights != 0:
            lut = generate_adjustment_lut(p.brightness, p.exposure, p.contrast, p.highlights)
            pts = f"0/{lut[0]/255.0:.3f} 0.25/{lut[64]/255.0:.3f} 0.5/{lut[128]/255.0:.3f} 0.75/{lut[192]/255.0:.3f} 1/{lut[255]/255.0:.3f}"
            v_base_filters.append(f"curves=all='{pts}'")

        if p.saturation != 0:
            s_val = max(0.0, 1.0 + (p.saturation / 100.0))
            v_base_filters.append(f"eq=saturation={s_val:.3f}")

        if p.blur > 0:
            v_base_filters.append(f"gblur=sigma={max(1, p.blur // 2)}")

        filter_complex = f"[0:v]{','.join(v_base_filters)}[v_base];[v_base][1:v]overlay=0:0:format=auto,format=yuv420p[v_out]"
        cmd.extend(['-filter_complex', filter_complex])
        cmd.extend(['-map', '[v_out]', '-an'])

        br = self.bitrate_kbps
        buf_size = f"{br * 2}k"
        gop_size = str(self.fps * 2)
        keyint_min = str(self.fps)

        if encoder in ('h264_nvenc', 'hevc_nvenc'):
            cmd.extend([
                '-c:v', encoder,
                '-preset', self.preset or 'p1',
                '-tune', 'll',
                '-rc', 'vbr',
                '-cq', '23',
                '-b:v', f'{br}k',
                '-maxrate', f'{int(br*1.4)}k',
                '-bufsize', buf_size,
                '-spatial_aq', '1',
                '-surfaces', '8'
            ])
            if encoder == 'h264_nvenc':
                cmd.extend(['-profile:v', 'high', '-pix_fmt', 'yuv420p'])
        elif encoder in ('h264_qsv', 'hevc_qsv'):
            cmd.extend([
                '-c:v', encoder,
                '-low_power', '1',
                '-preset', 'veryfast',
                '-async_depth', '4',
                '-global_quality', '23',
                '-b:v', f'{br}k',
                '-maxrate', f'{int(br*1.3)}k',
                '-bufsize', buf_size,
                '-pix_fmt', 'nv12'
            ])
        elif encoder in ('h264_amf', 'hevc_amf'):
            cmd.extend([
                '-c:v', encoder,
                '-quality', 'speed',
                '-rc', 'vbr_peak',
                '-qp_p', '23',
                '-qp_i', '23',
                '-b:v', f'{br}k',
                '-bufsize', buf_size
            ])
        else:
            cmd.extend([
                '-c:v', 'libx264',
                '-preset', 'ultrafast',
                '-tune', 'fastdecode,zerolatency',
                '-crf', '23',
                '-threads', '0',
                '-b:v', f'{br}k',
                '-maxrate', f'{int(br*1.3)}k',
                '-bufsize', buf_size,
                '-profile:v', 'high',
                '-pix_fmt', 'yuv420p'
            ])

        common_flags = [
            '-fps_mode', 'cfr',
            '-r', str(self.fps),
            '-g', gop_size,
            '-keyint_min', keyint_min,
            '-flags', '+cgop',
            '-avoid_negative_ts', 'make_zero',
            '-movflags', '+faststart'
        ]
        cmd.extend(common_flags)
        cmd.append(out_path)
        return cmd


class ExportGameplayBatchDialog(QDialog):
    def __init__(self, main_app, parent=None):
        super().__init__(parent)
        self.main_app = main_app
        self.project: ProjectData = getattr(main_app, 'gameplay_project', main_app.project)
        self.setWindowTitle("Cắt & Render Video Nền Gameplay Hàng Loạt - AudioYT")
        self.resize(620, 600)
        self.setStyleSheet("""
            QDialog { background: #141419; color: #f4f4f5; font-family: 'Segoe UI', Arial; font-size: 12px; }
            QGroupBox { font-weight: bold; color: #a855f7; border: 1px solid #2d2d38; border-radius: 6px; margin-top: 10px; padding-top: 12px; }
            QLineEdit, QSpinBox, QComboBox { background: #1c1c24; border: 1px solid #2d2d38; border-radius: 4px; padding: 5px 8px; color: #ffffff; }
        """)
        self.worker: Optional[GameplayBatchWorker] = None
        self.slice_tasks = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        lbl_header = QLabel("🎮 CẮT VIDEO GAMEPLAY DÀI THEO KẾ HOẠCH ẢO & ĐẮP TEMPLATE")
        lbl_header.setStyleSheet("font-size: 13px; font-weight: bold; color: #c084fc;")
        layout.addWidget(lbl_header)

        h_src = QHBoxLayout()
        h_src.addWidget(QLabel("Video game gốc:"))
        src_path = getattr(self.project, 'gameplay_source_path', '')
        self.txt_src = QLineEdit(src_path)
        self.txt_src.setReadOnly(True)
        h_src.addWidget(self.txt_src, 2)
        layout.addLayout(h_src)

        h_out = QHBoxLayout()
        h_out.addWidget(QLabel("Thư mục xuất:"))
        self.txt_out_dir = QLineEdit(self.project.videonen_folder or "Videonen")
        h_out.addWidget(self.txt_out_dir, 2)
        btn_browse_out = QPushButton("Duyệt...")
        btn_browse_out.clicked.connect(self._browse_dir)
        h_out.addWidget(btn_browse_out)
        layout.addLayout(h_out)

        gb_plan = QGroupBox("KẾ HOẠCH CẮT NỐI TIẾP (TỪ TOOL XUẤT VIDEO)")
        p_layout = QVBoxLayout(gb_plan)
        self.lbl_plan_summary = QLabel()
        self.lbl_plan_summary.setStyleSheet("color: #38bdf8; font-weight: bold; font-size: 11px;")
        p_layout.addWidget(self.lbl_plan_summary)

        self.txt_plan_details = QLineEdit()
        self.txt_plan_details.setReadOnly(True)
        self.txt_plan_details.setStyleSheet("background: #0f1015; color: #94a3b8; font-family: 'Consolas', monospace;")
        p_layout.addWidget(self.txt_plan_details)
        layout.addWidget(gb_plan)

        gb_encode = QGroupBox(f"THÔNG SỐ MÃ HÓA (ĐỘ PHÂN GIẢI {self.project.width}x{self.project.height})")
        e_layout = QVBoxLayout(gb_encode)

        h_enc = QHBoxLayout()
        h_enc.addWidget(QLabel("Bộ mã hóa (GPU/CPU):"))
        self.combo_encoder = QComboBox()
        det_gpu = detect_gpu_encoder()
        self.combo_encoder.addItem("GPU NVIDIA NVENC (h264_nvenc)", "h264_nvenc")
        self.combo_encoder.addItem("GPU Intel QSV (h264_qsv)", "h264_qsv")
        self.combo_encoder.addItem("GPU AMD AMF (h264_amf)", "h264_amf")
        self.combo_encoder.addItem("CPU libx264 (Chuẩn phổ biến)", "libx264")
        idx_e = self.combo_encoder.findData(det_gpu)
        if idx_e >= 0:
            self.combo_encoder.setCurrentIndex(idx_e)
        h_enc.addWidget(self.combo_encoder, 2)
        e_layout.addLayout(h_enc)

        h_br = QHBoxLayout()
        h_br.addWidget(QLabel("Bitrate:"))
        self.spin_bitrate = QSpinBox()
        self.spin_bitrate.setRange(200, 50000)
        self.spin_bitrate.setValue(2800)
        self.spin_bitrate.setSuffix(" kbps")
        h_br.addWidget(self.spin_bitrate)
        e_layout.addLayout(h_br)
        layout.addWidget(gb_encode)

        self.progress_overall = QProgressBar()
        self.progress_overall.setValue(0)
        self.progress_overall.setStyleSheet("QProgressBar { background: #1c1c24; border: 1px solid #2d2d38; border-radius: 4px; text-align: center; color: white; font-weight: bold; height: 18px; } QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9333ea, stop:1 #c084fc); }")
        self.progress_overall.setVisible(False)
        layout.addWidget(self.progress_overall)

        self.lbl_status = QLabel("")
        self.lbl_status.setStyleSheet("color: #cbd5e1; font-weight: bold; font-size: 11px;")
        self.lbl_status.setVisible(False)
        layout.addWidget(self.lbl_status)

        h_btn = QHBoxLayout()
        self.btn_start = QPushButton("⚡ Bắt Đầu Cắt & Render")
        self.btn_start.setStyleSheet("background: #7c3aed; color: #ffffff; font-weight: bold; padding: 8px 18px; border-radius: 5px;")
        self.btn_start.clicked.connect(self._start_render)
        h_btn.addWidget(self.btn_start)

        self.btn_cancel = QPushButton("Đóng / Hủy")
        self.btn_cancel.clicked.connect(self._cancel_or_close)
        h_btn.addWidget(self.btn_cancel)
        layout.addLayout(h_btn)

        self._build_slice_tasks()

    def _browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Xuất Videonen", self.txt_out_dir.text())
        if d:
            self.txt_out_dir.setText(d)
            self._build_slice_tasks()

    def _build_slice_tasks(self):
        blueprint = getattr(self.main_app, 'loaded_blueprint', {})
        parts = blueprint.get("parts", [])
        out_dir = self.txt_out_dir.text().strip() or "Videonen"

        self.slice_tasks = []
        cur_start = 0.0
        total_audio_sec = 0.0

        for idx, p in enumerate(parts, 1):
            p_num = p.get("part_num", idx)
            dur = float(p.get("duration_seconds", 0.0))
            if dur <= 0.0:
                dur = 120.0
            total_audio_sec += dur

            fn = f"1,{p_num}.mp4"
            out_path = os.path.join(out_dir, fn)
            part_display = f"Phần {p_num}"

            self.slice_tasks.append({
                "part_num": p_num,
                "start_sec": cur_start,
                "dur_sec": dur,
                "time_str": p.get("duration_formatted", ""),
                "output_path": out_path,
                "part_display": part_display
            })
            cur_start += dur

        h_tot, m_tot = int(total_audio_sec // 3600), int((total_audio_sec % 3600) // 60)
        self.lbl_plan_summary.setText(f"📋 {len(self.slice_tasks)} phần cần cắt • Tổng thời lượng: {h_tot}h {m_tot}p")

        plan_str = " ➔ ".join([f"P{t['part_num']} ({os.path.basename(t['output_path'])})" for t in self.slice_tasks[:6]])
        if len(self.slice_tasks) > 6:
            plan_str += f" ... (+{len(self.slice_tasks) - 6} phần)"
        self.txt_plan_details.setText(plan_str)

    def _start_render(self):
        src_path = self.txt_src.text().strip()
        if not src_path or not os.path.exists(src_path):
            QMessageBox.warning(self, "Thiếu Video Game", "Vui lòng chọn video gameplay gốc trước khi bắt đầu!")
            return

        if not self.slice_tasks:
            QMessageBox.warning(self, "Thiếu Kế Hoạch Ảo", "Chưa có danh sách phần nào từ Tool Xuất Video để cắt!")
            return

        out_dir = self.txt_out_dir.text().strip()
        os.makedirs(out_dir, exist_ok=True)

        encoder = self.combo_encoder.currentData()
        bitrate = self.spin_bitrate.value()
        fps = 24

        self.btn_start.setEnabled(False)
        self.progress_overall.setVisible(True)
        self.lbl_status.setVisible(True)

        self.worker = GameplayBatchWorker(
            gameplay_video_path=src_path,
            slice_tasks=self.slice_tasks,
            base_project=self.project,
            encoder=encoder,
            bitrate_kbps=bitrate,
            fps=fps
        )

        def on_overall(cur, total, label):
            pct = int(((cur - 1) / total) * 100)
            self.progress_overall.setValue(pct)
            self.lbl_status.setText(f"Đang render: {label}")

        def on_task_prog(pct, msg):
            self.lbl_status.setText(f"{self.lbl_status.text().split(' - ')[0]} - {int(pct)}% ({msg})")

        def on_batch_done(success, exported_list, msg):
            self.btn_start.setEnabled(True)
            self.progress_overall.setValue(100)
            if success:
                res = QMessageBox.information(
                    self, "Hoàn Tất Cắt Video Gameplay",
                    f"{msg}\nĐã lưu vào:\n{out_dir}\n\nBạn có muốn mở thư mục 'Videonen' không?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if res == QMessageBox.StandardButton.Yes:
                    if os.name == 'nt':
                        os.system(f'explorer "{os.path.abspath(out_dir)}"')
                self.accept()
            else:
                QMessageBox.critical(self, "Lỗi Render", msg)

        self.worker.overall_progress.connect(on_overall)
        self.worker.task_progress.connect(on_task_prog)
        self.worker.batch_finished.connect(on_batch_done)
        self.worker.start()

    def _cancel_or_close(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(1000)
        self.reject()



# =====================================================================
# POPUP XUẤT 2: CHUYÊN BIỆT CHO VIDEO NỀN HÀNG LOẠT
# =====================================================================

class ExportVideoNenDialog(QDialog):
    def __init__(self, main_app, parent=None):
        super().__init__(parent)
        self.main_app = main_app
        self.project: ProjectData = getattr(main_app, 'bg_project', main_app.project)
        self.setWindowTitle("Xuất Video Nền Hàng Loạt - AudioYT Studio")
        self.resize(580, 560)
        self.setStyleSheet("""
            QDialog { background: #141419; color: #f4f4f5; font-family: 'Segoe UI', Arial; font-size: 12px; }
            QGroupBox { font-weight: bold; color: #f59e0b; border: 1px solid #2d2d38; border-radius: 6px; margin-top: 10px; padding-top: 12px; }
            QLineEdit, QSpinBox, QComboBox { background: #1c1c24; border: 1px solid #2d2d38; border-radius: 4px; padding: 5px 8px; color: #ffffff; }
        """)
        self.worker: Optional[BatchFFmpegWorker] = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        status_text = "ĐÃ HOÀN THÀNH (Phần cuối sẽ tự đổi thành 'Phần Cuối')" if self.project.is_completed else "ĐANG RA / TẠM NGƯNG (Các phần giữ nguyên số thứ tự)"
        lbl_status_banner = QLabel(f"🎞️ XUẤT VIDEO NỀN • Trạng Thái: <span style='color: {'#34d399' if self.project.is_completed else '#f59e0b'};'>{status_text}</span>")
        lbl_status_banner.setStyleSheet("font-size: 12px; font-weight: bold; padding: 4px 0px;")
        layout.addWidget(lbl_status_banner)

        h_out = QHBoxLayout()
        h_out.addWidget(QLabel("Thư mục xuất:"))
        self.txt_out_dir = QLineEdit(self.project.videonen_folder or "Videonen")
        h_out.addWidget(self.txt_out_dir, 2)
        btn_browse = QPushButton("Duyệt...")
        btn_browse.setStyleSheet("background: #272733; padding: 5px 12px;")
        btn_browse.clicked.connect(self._browse_dir)
        h_out.addWidget(btn_browse)
        layout.addLayout(h_out)

        gb_batch = QGroupBox("PHẠM VI KẾT XUẤT & TỰ ĐỘNG SỬA SỐ PHẦN")
        b_layout = QVBoxLayout(gb_batch)

        exp_cfg = getattr(self.main_app, 'saved_export_bg_settings', {})

        h_range = QHBoxLayout()
        h_range.addWidget(QLabel("Từ phần:"))
        self.spin_from = QSpinBox()
        self.spin_from.setRange(1, 9999)
        self.spin_from.setValue(exp_cfg.get("from_part", 1))
        self.spin_from.valueChanged.connect(self._update_preview)
        h_range.addWidget(self.spin_from)

        h_range.addWidget(QLabel("Đến phần:"))
        self.spin_to = QSpinBox()
        self.spin_to.setRange(1, 9999)
        self.spin_to.setValue(exp_cfg.get("to_part", 10))
        self.spin_to.valueChanged.connect(self._update_preview)
        h_range.addWidget(self.spin_to)
        b_layout.addLayout(h_range)

        self.chk_last_final = QCheckBox("Tự động sửa chữ trên video thành 'Phần Cuối' cho tập cuối (nếu Hoàn Thành)")
        self.chk_last_final.setChecked(exp_cfg.get("chk_last_final", self.project.is_completed))
        self.chk_last_final.toggled.connect(self._update_preview)
        b_layout.addWidget(self.chk_last_final)

        h_layer = QHBoxLayout()
        h_layer.addWidget(QLabel("Lớp chữ số phần trên Canvas:"))
        self.combo_part_clip = QComboBox()
        sel_idx = 0
        for i, c in enumerate(self.project.text_clips):
            self.combo_part_clip.addItem(f"[Chữ {i + 1}] {c.text}", c.id)
            if re.search(r'phần', c.text, re.I):
                sel_idx = i
        if self.combo_part_clip.count() > 0:
            self.combo_part_clip.setCurrentIndex(sel_idx)
        h_layer.addWidget(self.combo_part_clip, 2)
        b_layout.addLayout(h_layer)

        self.lbl_preview_files = QLabel()
        self.lbl_preview_files.setStyleSheet("color: #b0bec5; font-size: 11px;")
        b_layout.addWidget(self.lbl_preview_files)
        layout.addWidget(gb_batch)

        gb_encode = QGroupBox(f"THÔNG SỐ RENDER (KHÓA THEO ĐỘ PHÂN GIẢI {self.project.width}x{self.project.height})")
        enc_layout = QVBoxLayout(gb_encode)

        lbl_res_info = QLabel(f"• Độ phân giải: <b>{self.project.width} x {self.project.height}</b> • Thời lượng: <b>{format_time_code(self.project.duration)}</b> (🔒 Tràn viền 16:9 & Chữ phủ đủ thời lượng)")
        lbl_res_info.setStyleSheet("color: #38bdf8; font-size: 11px;")
        enc_layout.addWidget(lbl_res_info)

        h_e1 = QHBoxLayout()
        h_e1.addWidget(QLabel("Bộ mã hóa (GPU/CPU):"))
        self.combo_encoder = QComboBox()
        det_gpu = detect_gpu_encoder()
        self.combo_encoder.addItem("GPU NVIDIA NVENC (h264_nvenc)", "h264_nvenc")
        self.combo_encoder.addItem("GPU Intel QSV (h264_qsv)", "h264_qsv")
        self.combo_encoder.addItem("GPU AMD AMF (h264_amf)", "h264_amf")
        self.combo_encoder.addItem("CPU libx264 (Chuẩn phổ biến)", "libx264")
        saved_enc = exp_cfg.get("encoder", det_gpu)
        idx_e = self.combo_encoder.findData(saved_enc)
        if idx_e >= 0: self.combo_encoder.setCurrentIndex(idx_e)
        else:
            idx_e = self.combo_encoder.findData(det_gpu)
            if idx_e >= 0: self.combo_encoder.setCurrentIndex(idx_e)
        h_e1.addWidget(self.combo_encoder, 2)
        enc_layout.addLayout(h_e1)

        h_e2 = QHBoxLayout()
        h_e2.addWidget(QLabel("Mức Bitrate:"))
        self.combo_br_preset = QComboBox()
        self.combo_br_preset.addItems(["Khuyến nghị (Recommended)", "Thấp (Lower)", "Cao (Higher)", "Siêu nhẹ (Ultra Low)", "Tùy chỉnh (Custom)"])
        h_e2.addWidget(self.combo_br_preset, 1)

        self.spin_bitrate = QSpinBox()
        self.spin_bitrate.setRange(200, 50000)
        self.spin_bitrate.setSuffix(" kbps")
        h_e2.addWidget(self.spin_bitrate, 1)

        saved_preset = exp_cfg.get("bitrate_preset", "Khuyến nghị (Recommended)")
        self.combo_br_preset.setCurrentText(saved_preset)
        self.combo_br_preset.currentTextChanged.connect(self._on_br_preset_changed)

        saved_br_val = exp_cfg.get("bitrate_kbps", 0)
        if saved_br_val > 0:
            self.spin_bitrate.setValue(saved_br_val)
        else:
            self._on_br_preset_changed(self.combo_br_preset.currentText())
        enc_layout.addLayout(h_e2)

        layout.addWidget(gb_encode)

        self.progress_overall = QProgressBar()
        self.progress_overall.setValue(0)
        self.progress_overall.setVisible(False)
        self.progress_overall.setStyleSheet("QProgressBar { height: 16px; text-align: center; background: #0a0a0c; border: 1px solid #2d2d38; border-radius: 4px; } QProgressBar::chunk { background: #f59e0b; }")
        layout.addWidget(self.progress_overall)

        self.lbl_render_status = QLabel("")
        self.lbl_render_status.setStyleSheet("color: #f59e0b; font-weight: bold;")
        self.lbl_render_status.setVisible(False)
        layout.addWidget(self.lbl_render_status)

        h_btn = QHBoxLayout()
        self.btn_cancel = QPushButton("Hủy")
        self.btn_cancel.setStyleSheet("background: #272733; color: #a1a1aa; padding: 7px 16px; border-radius: 4px;")
        self.btn_cancel.clicked.connect(self._cancel_or_close)
        h_btn.addWidget(self.btn_cancel)

        self.btn_start = QPushButton("🚀 Bắt Đầu Render Hàng Loạt")
        self.btn_start.setStyleSheet("background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #d97706, stop:1 #f59e0b); color: #ffffff; font-weight: bold; padding: 7px 22px; border-radius: 4px;")
        self.btn_start.clicked.connect(self._start_batch_render)
        h_btn.addWidget(self.btn_start)
        layout.addLayout(h_btn)

        self._update_preview()

    def _browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Xuất", self.txt_out_dir.text())
        if d:
            self.txt_out_dir.setText(d)
            self._update_preview()

    def _on_br_preset_changed(self, preset):
        if not hasattr(self, "spin_bitrate"):
            return
        res_key = "1080P"
        for k, info in RESOLUTION_RULES.items():
            if info["width"] == self.project.width and info["height"] == self.project.height:
                res_key = k
                break
        if preset != "Tùy chỉnh (Custom)":
            val = BITRATE_MAP.get(res_key, {}).get(preset, 1000)
            self.spin_bitrate.setValue(val)

    def _update_preview(self):
        f_p = self.spin_from.value()
        t_p = self.spin_to.value()
        if t_p < f_p: t_p = f_p
        count = t_p - f_p + 1
        title = self.project.clean_story_title or "Truyen"
        is_completed_active = self.chk_last_final.isChecked() and self.project.is_completed
        note_final = f" (Tập {t_p} hiển thị chữ 'Phần Cuối')" if is_completed_active else ""
        self.lbl_preview_files.setText(
            f"Sẽ render <b>{count} video</b>: {title} {f_p}.mp4 ➜ {title} {t_p}.mp4{note_final}"
        )

    def _save_dialog_settings(self):
        if hasattr(self.main_app, 'saved_export_bg_settings'):
            self.main_app.saved_export_bg_settings = {
                "encoder": self.combo_encoder.currentData(),
                "bitrate_preset": self.combo_br_preset.currentText(),
                "bitrate_kbps": self.spin_bitrate.value(),
                "from_part": self.spin_from.value(),
                "to_part": self.spin_to.value(),
                "chk_last_final": self.chk_last_final.isChecked(),
                "fps": 24
            }
            self.main_app._save_settings()

    def closeEvent(self, event):
        self._save_dialog_settings()
        super().closeEvent(event)

    def _start_batch_render(self):
        self._save_dialog_settings()
        out_dir = self.txt_out_dir.text().strip()
        if not out_dir: return
        os.makedirs(out_dir, exist_ok=True)

        f_p = self.spin_from.value()
        t_p = self.spin_to.value()
        if t_p < f_p: t_p = f_p

        part_clip_id = self.combo_part_clip.currentData()
        title = self.project.clean_story_title or "Truyen"
        encoder = self.combo_encoder.currentData()
        bitrate = self.spin_bitrate.value()
        fps = 24

        tasks: List[BatchTaskItem] = []
        is_completed_active = self.chk_last_final.isChecked() and self.project.is_completed

        for p_num in range(f_p, t_p + 1):
            is_last = (p_num == t_p and is_completed_active)
            part_display = "Phần Cuối" if is_last else f"Phần {p_num}"
            # LƯU Ý QUAN TRỌNG: Tên file luôn giữ đúng số đếm phần (1-10), không đổi thành "Cuối.mp4"
            fn = f"{title} {p_num}.mp4"

            p_copy = clone_project_data(self.project)
            for c in p_copy.text_clips:
                if c.id == part_clip_id or (not part_clip_id and re.search(r'phần', c.text, re.I)):
                    c.text = part_display
                c.start_time = 0.0
                c.end_time = p_copy.duration

            tasks.append(BatchTaskItem(
                output_path=os.path.join(out_dir, fn),
                project=p_copy,
                part_label_display=part_display,
                label=f"{part_display}: {fn}"
            ))

        # Kiểm tra file đã tồn tại và hỏi người dùng ghi đè hay bỏ qua
        existing_tasks = [t for t in tasks if os.path.exists(t.output_path)]
        if existing_tasks:
            sample_names = "\n".join([f"• {os.path.basename(t.output_path)}" for t in existing_tasks[:5]])
            if len(existing_tasks) > 5:
                sample_names += f"\n... và {len(existing_tasks) - 5} file khác."

            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("Phát Hiện File Trùng Lặp")
            msg_box.setIcon(QMessageBox.Icon.Question)
            msg_box.setText(
                f"Phát hiện <b>{len(existing_tasks)} file</b> đã tồn tại trong thư mục xuất:\n\n"
                f"{sample_names}\n\n"
                f"Bạn muốn <b>Ghi Đè (Overwrite)</b> hay <b>Bỏ Qua (Skip)</b> các file đã tồn tại này?"
            )
            btn_overwrite = msg_box.addButton("Ghi Đè", QMessageBox.ButtonRole.AcceptRole)
            btn_skip = msg_box.addButton("Bỏ Qua File Trùng", QMessageBox.ButtonRole.DestructiveRole)
            btn_cancel = msg_box.addButton("Hủy Render", QMessageBox.ButtonRole.RejectRole)
            msg_box.setDefaultButton(btn_overwrite)
            msg_box.exec()

            clicked = msg_box.clickedButton()
            if clicked == btn_cancel:
                return
            elif clicked == btn_skip:
                tasks = [t for t in tasks if not os.path.exists(t.output_path)]
                if not tasks:
                    QMessageBox.information(self, "Thông Báo", "Tất cả các file đều đã có sẵn trong thư mục xuất và bạn đã chọn Bỏ Qua. Không có file nào cần render thêm!")
                    return

        self.btn_start.setEnabled(False)
        self.progress_overall.setVisible(True)
        self.lbl_render_status.setVisible(True)

        self.worker = BatchFFmpegWorker(tasks, encoder, bitrate, fps)

        def on_overall(cur, total, label):
            pct = int(((cur - 1) / total) * 100)
            self.progress_overall.setValue(pct)
            self.lbl_render_status.setText(f"Đang render: {label}")

        def on_task_prog(pct, msg):
            self.lbl_render_status.setText(f"{self.lbl_render_status.text().split(' - ')[0]} - {int(pct)}% ({msg})")

        def on_batch_done(success, exported_list, msg):
            self.btn_start.setEnabled(True)
            self.progress_overall.setValue(100)
            if success:
                res = QMessageBox.information(
                    self, "Hoàn Tất Xuất Video Nền",
                    f"{msg}\nĐã lưu vào:\n{out_dir}\n\nBạn có muốn mở thư mục 'Videonen' không?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if res == QMessageBox.StandardButton.Yes:
                    if os.name == 'nt':
                        os.system(f'explorer "{os.path.abspath(out_dir)}"')
                self.accept()
            else:
                QMessageBox.critical(self, "Lỗi Render", msg)

        self.worker.overall_progress.connect(on_overall)
        self.worker.task_progress.connect(on_task_prog)
        self.worker.batch_finished.connect(on_batch_done)
        self.worker.start()

    def _cancel_or_close(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(1000)
        self.reject()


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

    m = re.search(r'(?:phần|phan|tập|tap|part|p|ch|chap)[_\s-]*(\d+)', name_only, re.IGNORECASE)
    if m:
        return int(m.group(1)), 0, False

    m_tail = re.search(r'(\d+)(?:[^\d]*)$', name_only)
    if m_tail:
        return int(m_tail.group(1)), 0, False

    return None, 0, False


_HARDWARE_INFO_CACHE = None

def detect_system_hardware_info():
    """Phát hiện chi tiết GPU NVIDIA, Intel QSV, AMD AMF và CPU threads (có cơ chế cache để popup mở tức thì)."""
    global _HARDWARE_INFO_CACHE
    if _HARDWARE_INFO_CACHE is not None:
        return _HARDWARE_INFO_CACHE

    creation_flag = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    gpus_detected = {'nvenc': False, 'qsv': False, 'amf': False}
    gpu_names = []

    # 1. Quét WMI PowerShell để nhận diện tất cả các GPU trong máy (NVIDIA, Intel, AMD)
    try:
        out_wmi = subprocess.check_output(
            ['powershell', '-Command', 'Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name'],
            creationflags=creation_flag,
            timeout=5
        ).decode('utf-8', errors='ignore')

        for line in out_wmi.strip().splitlines():
            line_str = line.strip()
            if not line_str:
                continue
            line_lower = line_str.lower()
            if 'nvidia' in line_lower:
                gpus_detected['nvenc'] = True
                gpu_names.append(line_str)
            elif 'intel' in line_lower:
                gpus_detected['qsv'] = True
                gpu_names.append(line_str)
            elif 'amd' in line_lower or 'radeon' in line_lower:
                gpus_detected['amf'] = True
                gpu_names.append(line_str)
    except Exception:
        pass

    # 2. Quét bổ sung nvidia-smi nếu chưa thấy tên GPU NVIDIA
    if not gpus_detected['nvenc']:
        try:
            out_smi = subprocess.check_output(
                ['nvidia-smi', '-L'],
                stderr=subprocess.DEVNULL,
                creationflags=creation_flag,
                timeout=3
            ).decode('utf-8', errors='ignore')
            for line in out_smi.strip().splitlines():
                if line.startswith('GPU '):
                    gpus_detected['nvenc'] = True
                    gpu_names.append(line.split('(UUID:')[0].strip())
        except Exception:
            pass

    # Fallback an toàn nếu WMI bị chặn
    if not any(gpus_detected.values()):
        gpus_detected['nvenc'] = True
        gpus_detected['qsv'] = True

    if not gpu_names:
        gpu_names.append("GPU 0 (Mặc định)")

    default_enc = "h264_nvenc" if gpus_detected['nvenc'] else ("h264_qsv" if gpus_detected['qsv'] else "libx264")

    _HARDWARE_INFO_CACHE = {
        "gpus": gpu_names,
        "flags": gpus_detected,
        "default_encoder": default_enc
    }
    return _HARDWARE_INFO_CACHE


# =====================================================================
# HỘP THOẠI CẢNH BÁO ĐỘ PHÂN GIẢI VIDEO NỀN (HỌC HỎI TỪ THIETLAPXUAT.PY)
# =====================================================================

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

    def __init__(self, bg_info: dict, export_res: str, parent=None):
        super().__init__(parent)
        self.result_choice = self.CHOICE_MANUAL
        self.setWindowTitle("⚠️ Cảnh Báo Độ Phân Giải Video Nền")
        self.setFixedSize(580, 340)
        self.setStyleSheet("""
            QDialog { background-color: #141419; color: #ffffff; font-family: 'Segoe UI', Arial; font-size: 12px; }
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


# =====================================================================
# HỘP THOẠI XUẤT ĐỒNG BỘ ĐA GPU (UNIFIED VIDEO EXPORT DIALOG)
# ẨN / HIỆN THÔNG MINH CHO TỪNG CHẾ ĐỘ: INTRO / NỀN DIY / GAMEPLAY DÀI
# =====================================================================

class UnifiedVideoExportDialog(QDialog):
    """
    Hộp thoại kết xuất video thống nhất & thông minh cho cả 3 chế độ:
    - Mode 1 (Intro): Gọn gàng, xuất 10s bằng 1 GPU duy nhất
    - Mode 2 (Video Nền): Bỏ đặt tên SEO, render song song Đa GPU (NVENC + QSV), tên 1.mp4..N.mp4
    - Mode 3 (Gameplay Dài): Cắt nền song song Đa GPU siêu tốc (1,1.mp4..1,N.mp4)
    """
    def __init__(self, main_app, parent=None):
        super().__init__(parent)
        self.main_app = main_app
        self.mode = getattr(main_app, 'current_mode', 'bg')
        if self.mode == 'intro':
            self.project: ProjectData = getattr(main_app, 'intro_project', main_app.project)
        elif self.mode == 'gameplay':
            self.project: ProjectData = getattr(main_app, 'gameplay_project', main_app.project)
        else:
            self.project: ProjectData = getattr(main_app, 'bg_project', main_app.project)

        self.setWindowTitle("🚀 Cỗ Máy Kết Xuất Video Đa GPU & Đa Luồng - AudioYT Pro")
        top_window = self.main_app.window() if (self.main_app and hasattr(self.main_app, 'window')) else (parent.window() if parent else None)
        if top_window:
            geo = top_window.frameGeometry()
            pw = geo.width()
            ph = geo.height()
            target_w = max(980, min(1360, int(pw * 0.95)))
            target_h = max(680, min(860, int(ph * 0.92)))
            self.resize(target_w, target_h)
            self.setMinimumSize(940, 640)

            # Cố định căn chính giữa khung Launcher, luôn đè lên trên tool
            cx = geo.x() + (pw - target_w) // 2
            cy = geo.y() + (ph - target_h) // 2
            self.move(max(geo.x(), cx), max(geo.y(), cy))
        else:
            self.resize(1120, 780)
            self.setMinimumSize(980, 700)

        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setStyleSheet("""
            QDialog { background: #141419; color: #f4f4f5; font-family: 'Segoe UI', Arial; font-size: 12px; }
            QGroupBox { font-weight: bold; border: 1px solid #2d2d38; border-radius: 6px; margin-top: 8px; padding-top: 10px; }
            QLineEdit, QSpinBox, QComboBox { background: #1c1c24; border: 1px solid #2d2d38; border-radius: 4px; padding: 5px 8px; color: #ffffff; }
            QPushButton { background: #272733; color: #ffffff; padding: 6px 14px; border-radius: 4px; font-weight: bold; }
            QPushButton:hover { background: #3f3f46; }
            QCheckBox { color: #e4e4e7; font-size: 12px; }
            QScrollArea { background: #141419; border: none; }
        """)
        self.worker = None
        self.hw_info = detect_system_hardware_info()
        self.detected_bg_info = None
        self._populate_initial_metadata()
        self.init_ui()

    def _populate_initial_metadata(self):
        """Tự động trích xuất thư mục truyện, tên truyện và đường dẫn xuất an toàn."""
        story_dir = getattr(self.main_app, 'loaded_story_dir', '')
        if not story_dir:
            cur_text = self.main_app.combo_stories.currentText().strip() if hasattr(self.main_app, 'combo_stories') else ''
            if cur_text and hasattr(self.main_app, 'master_dir') and self.main_app.master_dir:
                cand = os.path.join(self.main_app.master_dir, cur_text)
                if os.path.isdir(cand):
                    story_dir = cand
        if not story_dir and hasattr(self.main_app, 'loaded_blueprint'):
            bp_folder = self.main_app.loaded_blueprint.get('story_folder', '')
            if bp_folder and os.path.isdir(bp_folder):
                story_dir = bp_folder

        self.story_dir = story_dir

        title = self.project.clean_story_title or getattr(self.main_app, 'clean_story_title', '') or ''
        if not title and hasattr(self.main_app, 'loaded_blueprint'):
            title = self.main_app.loaded_blueprint.get('story_title', '')
        if not title and story_dir:
            title = clean_story_title(os.path.basename(story_dir))
        self.clean_story_title = title or "AudioBook"

        if self.story_dir:
            self.default_out_dir = os.path.join(self.story_dir, "Videonen")
        else:
            m_dir = getattr(self.main_app, 'master_dir', '') or os.path.expanduser("~")
            self.default_out_dir = os.path.join(m_dir, "Videonen")

        try:
            os.makedirs(self.default_out_dir, exist_ok=True)
        except Exception:
            pass

        # Quét video nền thực tế nếu có
        bg_p = getattr(self.project, 'bg_path', '')
        if bg_p and os.path.exists(bg_p):
            self.detected_bg_info = probe_video_file(bg_p)

    def init_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(10, 10, 10, 10)
        root_layout.setSpacing(8)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        content_w = QWidget()
        layout = QVBoxLayout(content_w)
        layout.setContentsMargins(4, 4, 12, 4)
        layout.setSpacing(10)

        # =====================================================================
        # 1. HEADER CARD (CHỈ BÁO CHẾ ĐỘ & HUY HIỆU TRUYỆN)
        # =====================================================================
        is_comp = is_story_completed(self.clean_story_title, self.story_dir)
        mode_titles = {
            "intro": ("🎬 CHẾ ĐỘ: XUẤT VIDEO INTRO CẢNH BÁO (10S CỐ ĐỊNH)", "#34d399"),
            "bg": ("🎞️ CHẾ ĐỘ: XUẤT VIDEO NỀN DIY (LẶP THEO ĐỘ PHÂN GIẢI)", "#f59e0b"),
            "gameplay": ("🎮 CHẾ ĐỘ: CẮT & RENDER NỀN GAMEPLAY DÀI (KẾ HOẠCH ẢO)", "#c084fc")
        }
        m_txt, m_col = mode_titles.get(self.mode, mode_titles["bg"])

        self.header_box = QFrame()
        self.header_box.setStyleSheet(f"background: #181822; border-left: 4px solid {m_col}; border-radius: 4px; padding: 6px 12px;")
        h_box_layout = QVBoxLayout(self.header_box)
        h_box_layout.setContentsMargins(0, 0, 0, 0)
        h_box_layout.setSpacing(3)

        lbl_header = QLabel(m_txt)
        lbl_header.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {m_col};")
        h_box_layout.addWidget(lbl_header)

        comp_badge = "<span style='color: #34d399; font-weight: bold;'>[ĐÃ HOÀN THÀNH]</span>" if is_comp else "<span style='color: #f59e0b; font-weight: bold;'>[ĐANG RA / TẠM DỪNG]</span>"
        lbl_sub = QLabel(f"Truyện: <b>{self.clean_story_title}</b> • Trạng thái: {comp_badge}")
        lbl_sub.setStyleSheet("font-size: 11px; color: #a1a1aa;")
        h_box_layout.addWidget(lbl_sub)
        layout.addWidget(self.header_box)

        # =====================================================================
        # 2. KHUNG THƯ MỤC LƯU
        # =====================================================================
        self.gb_path = QGroupBox("📁 THƯ MỤC XUẤT VIDEO")
        self.gb_path.setStyleSheet("QGroupBox { color: #10b981; }")
        p_layout = QVBoxLayout(self.gb_path)
        p_layout.setSpacing(6)

        row_dir = QHBoxLayout()
        row_dir.addWidget(QLabel("Lưu vào thư mục:"))
        self.txt_out_dir = QLineEdit(self.default_out_dir)
        row_dir.addWidget(self.txt_out_dir, 1)
        btn_browse_dir = QPushButton("📁 Duyệt Thư Mục...")
        btn_browse_dir.setFixedWidth(140)
        btn_browse_dir.clicked.connect(self._browse_out_dir)
        row_dir.addWidget(btn_browse_dir)
        p_layout.addLayout(row_dir)

        self.lbl_destination_summary = QLabel()
        self.lbl_destination_summary.setStyleSheet("color: #94a3b8; font-size: 11px;")
        self.lbl_destination_summary.setWordWrap(True)
        p_layout.addWidget(self.lbl_destination_summary)
        layout.addWidget(self.gb_path)

        # =====================================================================
        # 3. KHUNG PHẠM VI XUẤT THEO CHẾ ĐỘ (ẨN / HIỆN ĐỘC LẬP TỪNG CHẾ ĐỘ)
        # =====================================================================
        # Scope 1: INTRO (10S KHÓA)
        self.gb_intro_info = QGroupBox("🎬 THÔNG SỐ KHÓA INTRO (CỐ ĐỊNH 10 GIÂY)")
        self.gb_intro_info.setStyleSheet("QGroupBox { color: #34d399; }")
        i_layout = QVBoxLayout(self.gb_intro_info)
        lbl_intro_details = QLabel(
            "• Thời lượng: <b>10.0 giây cố định</b> (Chữ cảnh báo và watermark phủ đủ 10s)<br>"
            "• Hiệu ứng ánh sáng: Phơi sáng: -50 | Vùng sáng: -50 (Chuẩn CapCut 16:9 không viền đen)"
        )
        lbl_intro_details.setStyleSheet("color: #a7f3d0; font-size: 11px;")
        lbl_intro_details.setWordWrap(True)
        i_layout.addWidget(lbl_intro_details)
        layout.addWidget(self.gb_intro_info)

        # Scope 2: NỀN DIY LẶP
        self.gb_bg_scope = QGroupBox("🎞️ PHẠM VI KẾT XUẤT TẬP (VIDEO NỀN LẶP THEO ĐỘ PHÂN GIẢI)")
        self.gb_bg_scope.setStyleSheet("QGroupBox { color: #f59e0b; }")
        s_layout = QVBoxLayout(self.gb_bg_scope)
        s_layout.setSpacing(6)

        row_range = QHBoxLayout()
        row_range.addWidget(QLabel("Từ phần:"))
        self.spin_from = QSpinBox()
        self.spin_from.setRange(1, 9999)
        self.spin_from.setValue(1)
        self.spin_from.valueChanged.connect(self._update_file_preview)
        row_range.addWidget(self.spin_from)

        row_range.addWidget(QLabel("Đến phần:"))
        self.spin_to = QSpinBox()
        self.spin_to.setRange(1, 9999)
        self.spin_to.setValue(10)
        self.spin_to.valueChanged.connect(self._update_file_preview)
        row_range.addWidget(self.spin_to)
        s_layout.addLayout(row_range)

        # Đọc blueprint nếu có để tự điền số tập chính xác
        bp = getattr(self.main_app, 'loaded_blueprint', {})
        if bp and "parts" in bp and bp["parts"]:
            parts = bp["parts"]
            self.spin_from.blockSignals(True)
            self.spin_to.blockSignals(True)
            self.spin_from.setValue(parts[0].get("part_num", 1))
            self.spin_to.setValue(parts[-1].get("part_num", len(parts)))
            self.spin_from.blockSignals(False)
            self.spin_to.blockSignals(False)

        self.chk_last_final = QCheckBox("Tự động đổi chữ trên video thành 'Phần Cuối' cho tập cuối (nếu Hoàn Thành)")
        self.chk_last_final.setChecked(is_comp)
        self.chk_last_final.stateChanged.connect(self._update_file_preview)
        s_layout.addWidget(self.chk_last_final)
        layout.addWidget(self.gb_bg_scope)

        # Scope 3: GAMEPLAY DÀI (CẮT LIÊN TỤC TOÀN BỘ VIDEO GAME GỐC)
        self.gb_gameplay_plan = QGroupBox("🎮 CẮT LIÊN TỤC VIDEO GAME GỐC THEO ĐỘ PHÂN GIẢI")
        self.gb_gameplay_plan.setStyleSheet("QGroupBox { color: #c084fc; }")
        g_layout = QVBoxLayout(self.gb_gameplay_plan)
        g_layout.setSpacing(6)

        row_gp_part = QHBoxLayout()
        row_gp_part.addWidget(QLabel("Đánh số Phần truyện:"))
        self.spin_gameplay_part = QSpinBox()
        self.spin_gameplay_part.setRange(1, 9999)
        self.spin_gameplay_part.setValue(1)
        self.spin_gameplay_part.valueChanged.connect(self._update_file_preview)
        row_gp_part.addWidget(self.spin_gameplay_part)
        row_gp_part.addStretch()
        g_layout.addLayout(row_gp_part)

        self.lbl_gameplay_summary = QLabel()
        self.lbl_gameplay_summary.setStyleSheet("color: #e9d5ff; font-weight: bold; font-size: 11px;")
        self.lbl_gameplay_summary.setWordWrap(True)
        g_layout.addWidget(self.lbl_gameplay_summary)
        layout.addWidget(self.gb_gameplay_plan)

        # =====================================================================
        # 4. KHUNG CẤU HÌNH RENDER, BITRATE & TÍNH DUNG LƯỢNG
        # =====================================================================
        self.gb_render = QGroupBox("⚙️ THÔNG SỐ RENDER & BITRATE THEO ĐỘ PHÂN GIẢI")
        self.gb_render.setStyleSheet("QGroupBox { color: #a78bfa; }")
        r_layout = QVBoxLayout(self.gb_render)
        r_layout.setSpacing(6)

        row_res = QHBoxLayout()
        row_res.addWidget(QLabel("Độ phân giải:"))
        self.combo_res = QComboBox()
        for k in RESOLUTION_RULES:
            r = RESOLUTION_RULES[k]
            self.combo_res.addItem(f"{k} ({r['width']}x{r['height']}) - {r['duration_label']}", k)

        combo_main = getattr(self.main_app, 'combo_res_main', None)
        main_res = combo_main.currentData() if combo_main else "1080P"
        idx_r = self.combo_res.findData(main_res)
        if idx_r >= 0:
            self.combo_res.setCurrentIndex(idx_r)
        self.combo_res.currentIndexChanged.connect(self._on_res_changed)
        row_res.addWidget(self.combo_res, 1)

        row_res.addSpacing(16)
        row_res.addWidget(QLabel("Tốc độ khung hình (FPS):"))
        self.combo_fps = QComboBox()
        self.combo_fps.addItems(["24", "25", "30", "50", "60"])
        self.combo_fps.setCurrentText("24")
        self.combo_fps.setFixedWidth(100)
        self.combo_fps.currentIndexChanged.connect(self._update_file_preview)
        row_res.addWidget(self.combo_fps)
        r_layout.addLayout(row_res)

        self.lbl_bg_suggest = QLabel("")
        self.lbl_bg_suggest.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")
        self.lbl_bg_suggest.setWordWrap(True)
        self.lbl_bg_suggest.setVisible(False)
        r_layout.addWidget(self.lbl_bg_suggest)

        row_br = QHBoxLayout()
        row_br.addWidget(QLabel("Mức Bitrate:"))
        self.combo_bitrate_preset = QComboBox()
        self.combo_bitrate_preset.addItems([
            "Khuyến nghị (Recommended)",
            "Cao (Higher)",
            "Thấp (Lower)",
            "Rất thấp (Very Low)",
            "Siêu nhẹ (Ultra Low)",
            "Tùy chỉnh (Custom)"
        ])
        self.combo_bitrate_preset.setCurrentText("Khuyến nghị (Recommended)")
        self.combo_bitrate_preset.currentTextChanged.connect(self._on_bitrate_preset_changed)
        row_br.addWidget(self.combo_bitrate_preset, 1)

        row_br.addSpacing(16)
        row_br.addWidget(QLabel("Video Bitrate:"))
        self.spin_bitrate = QSpinBox()
        self.spin_bitrate.setRange(100, 100000)
        self.spin_bitrate.setSingleStep(50)
        self.spin_bitrate.setSuffix(" kbps")
        self.spin_bitrate.setFixedWidth(140)
        self.spin_bitrate.valueChanged.connect(self._on_bitrate_spin_changed)
        row_br.addWidget(self.spin_bitrate)
        r_layout.addLayout(row_br)

        self.lbl_est_rate = QLabel("💡 Ước tính: ~0 MB / 1 giờ")
        self.lbl_est_rate.setStyleSheet("color: #38bdf8; font-size: 11px; font-style: italic;")
        self.lbl_est_rate.setWordWrap(True)
        r_layout.addWidget(self.lbl_est_rate)

        # Hộp Mẹo tối ưu Video Nền 5-3-2-2 (chỉ hiện ở mode Nền DIY)
        self.lbl_bg_tip = QLabel()
        self.lbl_bg_tip.setWordWrap(True)
        self.lbl_bg_tip.setStyleSheet("background-color: #16242f; color: #81c784; border: 1px dashed #2e7d32; border-radius: 5px; padding: 6px 10px; font-size: 11px;")
        r_layout.addWidget(self.lbl_bg_tip)

        layout.addWidget(self.gb_render)

        # =====================================================================
        # 5. KHUNG TĂNG TỐC PHẦN CỨNG & ĐIỀU PHỐI ĐA GPU
        # =====================================================================
        self.gb_hardware = QGroupBox("⚡ TĂNG TỐC PHẦN CỨNG & ĐIỀU PHỐI ĐA GPU")
        self.gb_hardware.setStyleSheet("QGroupBox { color: #10b981; }")
        hw_layout = QVBoxLayout(self.gb_hardware)
        hw_layout.setSpacing(8)

        # Dòng 1 chung: Preset tốc độ
        row_hw_common = QHBoxLayout()
        row_hw_common.addWidget(QLabel("Preset tốc độ:"))
        self.combo_preset = QComboBox()
        self.combo_preset.addItem("p1 (Fastest - Xuất siêu tốc)", "p1")
        self.combo_preset.addItem("p2 (Faster - Tốc độ cao)", "p2")
        self.combo_preset.addItem("p4 (Medium - Cân bằng)", "p4")
        self.combo_preset.addItem("p7 (Slowest - Đẹp nhất)", "p7")
        self.combo_preset.setCurrentIndex(0)
        row_hw_common.addWidget(self.combo_preset, 1)
        hw_layout.addLayout(row_hw_common)

        # Phân nhánh 1: Cấu hình đơn GPU cho chế độ Intro (10s gọn gàng)
        self.box_hw_intro = QFrame()
        box_intro_layout = QHBoxLayout(self.box_hw_intro)
        box_intro_layout.setContentsMargins(0, 0, 0, 0)
        box_intro_layout.setSpacing(10)

        box_intro_layout.addWidget(QLabel("Bộ mã hóa Intro:"))
        self.combo_encoder_intro = QComboBox()
        self.combo_encoder_intro.addItem("🟢 GPU NVIDIA NVENC (h264_nvenc) - Siêu tốc", "h264_nvenc")
        self.combo_encoder_intro.addItem("🔵 GPU Intel QuickSync (h264_qsv)", "h264_qsv")
        self.combo_encoder_intro.addItem("🔴 GPU AMD AMF (h264_amf)", "h264_amf")
        self.combo_encoder_intro.addItem("⚪ CPU libx264 (Đa luồng CPU)", "libx264")
        def_enc = self.hw_info.get("default_encoder", "h264_nvenc")
        idx_e = self.combo_encoder_intro.findData(def_enc)
        if idx_e >= 0:
            self.combo_encoder_intro.setCurrentIndex(idx_e)
        box_intro_layout.addWidget(self.combo_encoder_intro, 2)

        box_intro_layout.addWidget(QLabel("Thiết bị GPU:"))
        self.combo_gpu_intro = QComboBox()
        for g in self.hw_info.get("gpus", []):
            self.combo_gpu_intro.addItem(g)
        box_intro_layout.addWidget(self.combo_gpu_intro, 2)
        hw_layout.addWidget(self.box_hw_intro)

        # Phân nhánh 2: Cấu hình Đa GPU song song (NVIDIA + Intel QSV + CPU) cho Nền DIY và Gameplay
        self.box_hw_multi = QFrame()
        box_multi_layout = QVBoxLayout(self.box_hw_multi)
        box_multi_layout.setContentsMargins(0, 0, 0, 0)
        box_multi_layout.setSpacing(6)

        row_spins = QHBoxLayout()
        row_spins.setSpacing(8)

        flags = self.hw_info.get("flags", {})
        has_nvenc = flags.get("nvenc", False)
        has_qsv = flags.get("qsv", False)
        has_amf = flags.get("amf", False)

        # Spin NVENC
        row_spins.addWidget(QLabel("🟢 NVIDIA NVENC:"))
        self.spin_nvenc_th = QSpinBox()
        self.spin_nvenc_th.setRange(0, 16)
        self.spin_nvenc_th.setValue(8 if has_nvenc else 0)
        self.spin_nvenc_th.setFixedWidth(52)
        self.spin_nvenc_th.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_nvenc_th.valueChanged.connect(self._update_thread_summary)
        row_spins.addWidget(self.spin_nvenc_th)

        # Spin Intel QSV
        row_spins.addWidget(QLabel("🔵 Intel QSV:"))
        self.spin_qsv_th = QSpinBox()
        self.spin_qsv_th.setRange(0, 12)
        self.spin_qsv_th.setValue(4 if has_qsv else 0)
        self.spin_qsv_th.setFixedWidth(52)
        self.spin_qsv_th.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_qsv_th.valueChanged.connect(self._update_thread_summary)
        row_spins.addWidget(self.spin_qsv_th)

        # Spin AMD AMF
        row_spins.addWidget(QLabel("🔴 AMD AMF:"))
        self.spin_amf_th = QSpinBox()
        self.spin_amf_th.setRange(0, 8)
        self.spin_amf_th.setValue(2 if has_amf else 0)
        self.spin_amf_th.setFixedWidth(52)
        self.spin_amf_th.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_amf_th.valueChanged.connect(self._update_thread_summary)
        row_spins.addWidget(self.spin_amf_th)

        # Spin CPU
        row_spins.addWidget(QLabel("⚪ CPU libx264:"))
        self.spin_cpu_th = QSpinBox()
        self.spin_cpu_th.setRange(0, 16)
        self.spin_cpu_th.setValue(0 if (has_nvenc or has_qsv) else 2)
        self.spin_cpu_th.setFixedWidth(52)
        self.spin_cpu_th.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.spin_cpu_th.valueChanged.connect(self._update_thread_summary)
        row_spins.addWidget(self.spin_cpu_th)

        row_spins.addStretch()
        box_multi_layout.addLayout(row_spins)

        self.lbl_thread_summary = QLabel()
        self.lbl_thread_summary.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: bold;")
        box_multi_layout.addWidget(self.lbl_thread_summary)
        hw_layout.addWidget(self.box_hw_multi)

        layout.addWidget(self.gb_hardware)

        # =====================================================================
        # 6. TIẾN ĐỘ RENDER & NÚT ĐIỀU KHIỂN
        # =====================================================================
        self.gb_prog = QGroupBox("📊 TIẾN ĐỘ KẾT XUẤT ĐA GPU")
        self.gb_prog.setStyleSheet("QGroupBox { color: #a1a1aa; font-weight: bold; }")
        pr_layout = QVBoxLayout(self.gb_prog)
        pr_layout.setSpacing(6)

        self.progress_overall = QProgressBar()
        self.progress_overall.setValue(0)
        self.progress_overall.setStyleSheet("""
            QProgressBar { height: 16px; text-align: center; font-size: 11px; font-weight: bold; background: #1c1c24; border-radius: 4px; color: #ffffff; }
            QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #38bdf8); border-radius: 4px; }
        """)
        pr_layout.addWidget(self.progress_overall)

        info_row = QHBoxLayout()
        self.lbl_status = QLabel("Sẵn sàng kết xuất video...")
        self.lbl_status.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: bold;")
        info_row.addWidget(self.lbl_status, 1)

        self.lbl_speed_eta = QLabel("")
        self.lbl_speed_eta.setStyleSheet("color: #4ade80; font-size: 11px; font-weight: bold;")
        info_row.addWidget(self.lbl_speed_eta)
        pr_layout.addLayout(info_row)

        self.lbl_active_slots = QLabel("")
        self.lbl_active_slots.setStyleSheet("color: #cbd5e1; font-size: 11px; background: #18181f; border: 1px solid #272733; border-radius: 4px; padding: 5px 8px; font-family: Consolas, monospace;")
        self.lbl_active_slots.setWordWrap(True)
        self.lbl_active_slots.setVisible(False)
        pr_layout.addWidget(self.lbl_active_slots)

        layout.addWidget(self.gb_prog)

        scroll.setWidget(content_w)
        root_layout.addWidget(scroll, 1)

        # Thanh nút hành động ghim cố định ở đáy hộp thoại
        footer_frame = QFrame()
        footer_frame.setStyleSheet("border-top: 1px solid #272733; padding-top: 6px;")
        btn_row = QHBoxLayout(footer_frame)
        btn_row.setContentsMargins(0, 4, 0, 0)
        btn_row.addStretch()

        self.btn_cancel = QPushButton("Đóng / Hủy")
        self.btn_cancel.setStyleSheet("background: #272733; color: #a1a1aa; padding: 8px 22px; border-radius: 5px; font-weight: bold;")
        self.btn_cancel.clicked.connect(self._cancel_or_close)
        btn_row.addWidget(self.btn_cancel)

        self.btn_start = QPushButton("🚀 BẮT ĐẦU XUẤT NGAY")
        self.btn_start.setStyleSheet("background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #38bdf8); color: white; font-weight: bold; padding: 8px 30px; border-radius: 5px;")
        self.btn_start.clicked.connect(self._on_start_clicked)
        btn_row.addWidget(self.btn_start)

        root_layout.addWidget(footer_frame)

        # Cài đặt ban đầu
        self._update_thread_summary()
        self._on_res_changed()
        self._update_visibility()
        self._load_dialog_settings()
        if self.mode == "gameplay":
            self._scan_and_update_slice_start()

    def _update_thread_summary(self):
        n = self.spin_nvenc_th.value()
        q = self.spin_qsv_th.value()
        a = self.spin_amf_th.value()
        c = self.spin_cpu_th.value()
        tot = n + q + a + c
        if tot == 0:
            self.lbl_thread_summary.setText("⚠️ Cảnh báo: Bạn chưa cấp luồng cho bất kỳ GPU/CPU nào! (Sẽ tự động fallback 1 luồng CPU)")
        else:
            active_devs = []
            if n > 0: active_devs.append(f"NVENC ({n})")
            if q > 0: active_devs.append(f"QSV ({q})")
            if a > 0: active_devs.append(f"AMF ({a})")
            if c > 0: active_devs.append(f"CPU ({c})")

            if n > 0 and q > 0:
                distrib_msg = " ⇄ Phân chia xen kẽ đều Round-Robin (Phần 1: NVENC, Phần 2: QSV, Phần 3: NVENC...)"
            elif len(active_devs) > 1:
                distrib_msg = f" ⇄ Phân chia xen kẽ đều Round-Robin ({' ➜ '.join(active_devs)})"
            else:
                distrib_msg = ""
            self.lbl_thread_summary.setText(f"⚡ Tổng cộng: {tot} luồng song song | {' | '.join(active_devs)}{distrib_msg}")
        self._update_file_preview()

    def _update_visibility(self):
        """Ẩn/hiện linh hoạt các chức năng cho từng chế độ để giao diện gọn gàng, không rối."""
        if self.mode == "intro":
            self.gb_bg_scope.setVisible(False)
            self.gb_gameplay_plan.setVisible(False)
            self.gb_intro_info.setVisible(True)
            self.lbl_bg_tip.setVisible(False)
            self.box_hw_intro.setVisible(True)
            self.box_hw_multi.setVisible(False)

        elif self.mode == "bg":
            self.gb_bg_scope.setVisible(True)
            self.gb_gameplay_plan.setVisible(False)
            self.gb_intro_info.setVisible(False)
            self.lbl_bg_tip.setVisible(True)
            self.box_hw_intro.setVisible(False)
            self.box_hw_multi.setVisible(True)

        else: # gameplay
            self.gb_bg_scope.setVisible(False)
            self.gb_intro_info.setVisible(False)
            self.gb_gameplay_plan.setVisible(True)
            self.lbl_bg_tip.setVisible(False)
            self.box_hw_intro.setVisible(False)
            self.box_hw_multi.setVisible(True)

        self._update_file_preview()

    def _load_dialog_settings(self):
        """Nạp các cài đặt kết xuất video (bitrate, fps, luồng GPU, encoder...) đã lưu lần trước từ JSON"""
        saved = getattr(self.main_app, f'saved_export_{self.mode}_settings', {})
        if not saved and hasattr(self.main_app, 'saved_export_bg_settings'):
            saved = getattr(self.main_app, 'saved_export_bg_settings', {})
        if not saved or not isinstance(saved, dict):
            return

        # 1. Preset tốc độ render
        saved_preset = saved.get("preset") or saved.get("speed_preset")
        if saved_preset and hasattr(self, 'combo_preset'):
            idx = self.combo_preset.findData(saved_preset)
            if idx >= 0:
                self.combo_preset.setCurrentIndex(idx)

        # 2. FPS
        saved_fps = saved.get("fps")
        if saved_fps and hasattr(self, 'combo_fps'):
            idx = self.combo_fps.findText(str(saved_fps))
            if idx >= 0:
                self.combo_fps.setCurrentIndex(idx)

        # 3. Bitrate preset & Bitrate kbps
        saved_bitrate_preset = saved.get("bitrate_preset")
        saved_bitrate_kbps = saved.get("bitrate_kbps")
        if saved_bitrate_preset and hasattr(self, 'combo_bitrate_preset'):
            idx = self.combo_bitrate_preset.findText(saved_bitrate_preset)
            if idx >= 0:
                self.combo_bitrate_preset.setCurrentIndex(idx)
        if saved_bitrate_kbps and hasattr(self, 'spin_bitrate'):
            self.spin_bitrate.blockSignals(True)
            self.spin_bitrate.setValue(int(saved_bitrate_kbps))
            self.spin_bitrate.blockSignals(False)

        # 4. Phân bổ luồng Đa GPU
        threads = saved.get("threads_config", {})
        if isinstance(threads, dict) and threads:
            if "nvenc" in threads and hasattr(self, 'spin_nvenc_th'):
                self.spin_nvenc_th.setValue(int(threads["nvenc"]))
            if "qsv" in threads and hasattr(self, 'spin_qsv_th'):
                self.spin_qsv_th.setValue(int(threads["qsv"]))
            if "amf" in threads and hasattr(self, 'spin_amf_th'):
                self.spin_amf_th.setValue(int(threads["amf"]))
            if "cpu" in threads and hasattr(self, 'spin_cpu_th'):
                self.spin_cpu_th.setValue(int(threads["cpu"]))

        # 5. Bộ mã hóa intro
        if self.mode == "intro" and hasattr(self, 'combo_encoder_intro'):
            saved_enc = saved.get("encoder")
            if saved_enc:
                idx = self.combo_encoder_intro.findData(saved_enc)
                if idx >= 0:
                    self.combo_encoder_intro.setCurrentIndex(idx)

    def _save_dialog_settings(self):
        """Lưu lại các thông số kết xuất vào JSON cấu hình của tool để dùng cho lần sau"""
        threads_cfg = {
            'nvenc': self.spin_nvenc_th.value() if hasattr(self, 'spin_nvenc_th') else 0,
            'qsv': self.spin_qsv_th.value() if hasattr(self, 'spin_qsv_th') else 0,
            'amf': self.spin_amf_th.value() if hasattr(self, 'spin_amf_th') else 0,
            'cpu': self.spin_cpu_th.value() if hasattr(self, 'spin_cpu_th') else 1,
        }
        cfg = {
            "encoder": (self.combo_encoder_intro.currentData() if (self.mode == "intro" and hasattr(self, 'combo_encoder_intro')) else "multi_gpu"),
            "bitrate_preset": self.combo_bitrate_preset.currentText() if hasattr(self, 'combo_bitrate_preset') else "Khuyến nghị (Recommended)",
            "bitrate_kbps": self.spin_bitrate.value() if hasattr(self, 'spin_bitrate') else 2200,
            "fps": int(self.combo_fps.currentText()) if hasattr(self, 'combo_fps') else 24,
            "preset": self.combo_preset.currentData() if hasattr(self, 'combo_preset') else "p1",
            "threads_config": threads_cfg
        }
        if self.mode == "intro":
            self.main_app.saved_export_intro_settings = cfg
        else:
            self.main_app.saved_export_bg_settings = cfg

        if hasattr(self.main_app, '_save_settings'):
            try:
                self.main_app._save_settings()
            except Exception:
                pass

    def _scan_and_update_slice_start(self):
        """Quét thư mục Videonen để tự động phát hiện số đoạn lớn nhất hiện có của Phần này."""
        out_dir = self.txt_out_dir.text().strip() if hasattr(self, 'txt_out_dir') else self.default_out_dir
        p_num = self.spin_gameplay_part.value() if hasattr(self, 'spin_gameplay_part') else 1
        max_existing_idx = 0

        if os.path.exists(out_dir):
            try:
                for f in os.listdir(out_dir):
                    if not f.lower().endswith(('.mp4', '.mov', '.mkv', '.webm', '.ts')):
                        continue
                    if f.endswith('.tmp.mp4'):
                        continue
                    p_val, s_idx, is_slice = parse_bg_filename(f)
                    if is_slice and p_val == p_num:
                        if s_idx > max_existing_idx:
                            max_existing_idx = s_idx
            except Exception:
                pass

        if hasattr(self, 'spin_gameplay_start_slice'):
            self.spin_gameplay_start_slice.blockSignals(True)
            if max_existing_idx > 0:
                next_idx = max_existing_idx + 1
                self.spin_gameplay_start_slice.setValue(next_idx)
                if hasattr(self, 'lbl_existing_slice_info'):
                    self.lbl_existing_slice_info.setText(
                        f"⚡ <b>Tự động nối tiếp:</b> Đã có <b>{max_existing_idx} đoạn</b> của Phần {p_num} trong thư mục Videonen. "
                        f"Video game này sẽ được cắt tiếp từ đoạn <b>{p_num},{next_idx}</b>."
                    )
                    self.lbl_existing_slice_info.setVisible(True)
            else:
                self.spin_gameplay_start_slice.setValue(1)
                if hasattr(self, 'lbl_existing_slice_info'):
                    self.lbl_existing_slice_info.setText(
                        f"ℹ️ Chưa có đoạn nào của Phần {p_num} trong Videonen. Cắt mới bắt đầu từ đoạn <b>{p_num},1</b>."
                    )
                    self.lbl_existing_slice_info.setVisible(True)
            self.spin_gameplay_start_slice.blockSignals(False)

        self._update_file_preview()

    def _browse_out_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Xuất Video", self.txt_out_dir.text())
        if d:
            self.txt_out_dir.setText(d)
            self._update_file_preview()

    def _on_res_changed(self):
        res_key = self.combo_res.currentData() or "1080P"

        tips = {
            "480P": ("5 phút", "854 x 480", "12 lần/h", "~28 MB", ">700 FPS"),
            "576P": ("4 phút", "1024 x 576", "15 lần/h", "~30 MB", "~550 FPS"),
            "720P": ("3 phút", "1280 x 720", "20 lần/h", "~36 MB", "~450 FPS"),
            "900P": ("2 phút", "1600 x 900", "30 lần/h", "~23 MB", "~400 FPS"),
            "1080P": ("2 phút", "1920 x 1080", "30 lần/h", "~27 MB", "~300 FPS"),
            "1440P": ("1 phút", "2560 x 1440", "60 lần/h", "~40 MB", "~180 FPS"),
            "2160P": ("30s – 1p", "3840 x 2160", "60-120 lần/h", "~60 MB", "~80 FPS")
        }
        if res_key in tips:
            dur, dim, loops, sz, speed = tips[res_key]
            self.lbl_bg_tip.setText(
                f"⚡ <b>Tối ưu Video Nền ({res_key}):</b> Thời lượng chuẩn <b>{dur}</b> | Kích thước <b>{dim}</b> @ <b>24fps</b><br>"
                f"<span style='color: #b0bec5;'>• Loop: ~{loops} • File nhẹ: ~{sz} (nạp trọn RAM) • Tốc độ NVENC: {speed}</span>"
            )

        cur_preset = self.combo_bitrate_preset.currentText()
        if cur_preset != "Tùy chỉnh (Custom)":
            val = BITRATE_MAP.get(res_key, {}).get(cur_preset, 2800)
            self.spin_bitrate.blockSignals(True)
            self.spin_bitrate.setValue(val)
            self.spin_bitrate.blockSignals(False)

        if self.detected_bg_info:
            bg_res = self.detected_bg_info.get('res_label', '')
            bg_disp = self.detected_bg_info.get('display', '')
            self.lbl_bg_suggest.setText(f"🎯 Gợi ý từ Video Nền gốc: {bg_disp} ({bg_res}) - Khuyên dùng để render nhanh và nét nhất")
            self.lbl_bg_suggest.setVisible(True)

        self._update_est_rate()
        self._update_file_preview()

    def _on_bitrate_preset_changed(self, preset):
        if preset != "Tùy chỉnh (Custom)":
            res_key = self.combo_res.currentData() or "1080P"
            val = BITRATE_MAP.get(res_key, {}).get(preset, 2800)
            self.spin_bitrate.blockSignals(True)
            self.spin_bitrate.setValue(val)
            self.spin_bitrate.blockSignals(False)
        self._update_est_rate()

    def _on_bitrate_spin_changed(self, val):
        res_key = self.combo_res.currentData() or "1080P"
        presets = BITRATE_MAP.get(res_key, {})
        matched = None
        for p_name, p_val in presets.items():
            if p_val == val:
                matched = p_name
                break
        self.combo_bitrate_preset.blockSignals(True)
        if matched:
            self.combo_bitrate_preset.setCurrentText(matched)
        else:
            self.combo_bitrate_preset.setCurrentText("Tùy chỉnh (Custom)")
        self.combo_bitrate_preset.blockSignals(False)
        self._update_est_rate()

    def _update_est_rate(self):
        if not hasattr(self, 'spin_bitrate') or not hasattr(self, 'lbl_est_rate'):
            return
        v_kbps = self.spin_bitrate.value()
        mb_per_hour = (v_kbps * 3600) / 8192
        if mb_per_hour >= 1024:
            self.lbl_est_rate.setText(f"💡 Ước tính dung lượng: ~{mb_per_hour/1024:.2f} GB / 1 giờ ({v_kbps}k video nền câm)")
        else:
            self.lbl_est_rate.setText(f"💡 Ước tính dung lượng: ~{int(mb_per_hour)} MB / 1 giờ ({v_kbps}k video nền câm)")

    def _update_file_preview(self):
        if not hasattr(self, 'txt_out_dir') or not hasattr(self, 'lbl_destination_summary'):
            return
        out_dir = self.txt_out_dir.text().strip()
        story_title = self.clean_story_title
        is_comp = is_story_completed(story_title, self.story_dir)

        if self.mode == "intro":
            fn = f"{story_title} 0.mp4"
            self.lbl_destination_summary.setText(f"Đầu ra: <b>{os.path.join(out_dir, fn)}</b> (Thời lượng 10.0s cố định)")

        elif self.mode == "bg":
            f_p = self.spin_from.value()
            t_p = self.spin_to.value()
            total_v = max(1, t_p - f_p + 1)
            is_last_comp = self.chk_last_final.isChecked() and is_comp

            sample_first = f"{story_title} {f_p}.mp4"
            sample_last = f"{story_title} {t_p}.mp4"

            if is_last_comp:
                self.lbl_destination_summary.setText(
                    f"Xuất <b>{total_v} video nền</b> (Từ <b>{sample_first}</b> đến <b>{sample_last}</b>) vào <b>{out_dir}</b><br>"
                    f"<span style='color: #ffa726;'>🏆 Truyện Hoàn Thành: Chữ trên video tập {t_p} tự động hiển thị <b>'Phần Cuối'</b> (Tên file vẫn lưu là <b>{sample_last}</b>)</span>"
                )
            else:
                self.lbl_destination_summary.setText(
                    f"Xuất <b>{total_v} video nền</b> (Từ <b>{sample_first}</b> đến <b>{sample_last}</b>) vào <b>{out_dir}</b>"
                )

        else: # gameplay
            src_path = getattr(self.project, 'gameplay_source_path', '')
            if not src_path or not os.path.exists(src_path):
                self.lbl_gameplay_summary.setText("⚠️ Chưa chọn video game gốc! Vui lòng nạp video game trước khi xuất.")
                self.lbl_destination_summary.setText("Chưa có video game gốc để xuất.")
                return

            total_dur = getattr(self.project, 'gameplay_total_dur', 0.0)
            if total_dur <= 0.0:
                try:
                    total_dur = probe_video_file(src_path).get("duration", 0.0)
                except Exception:
                    total_dur = 0.0
            if total_dur <= 0.0:
                total_dur = 120.0

            cur_res = self.combo_res.currentData() or "1080P"
            r_info = RESOLUTION_RULES.get(cur_res, RESOLUTION_RULES["1080P"])
            seg_dur = r_info.get("duration", 120.0)
            num_slices = max(1, math.ceil(total_dur / max(1.0, seg_dur)))

            p_num = self.spin_gameplay_part.value() if hasattr(self, 'spin_gameplay_part') else 1
            h_gp, m_gp = int(total_dur // 3600), int((total_dur % 3600) // 60)
            fn_src = os.path.basename(src_path)
            if len(fn_src) > 32:
                fn_src = fn_src[:29] + "..."

            self.lbl_gameplay_summary.setText(
                f"✓ Nguồn: <b>{fn_src}</b> ({h_gp}h {m_gp:02d}p)<br>"
                f"• Cắt liên tục từ đầu đến cuối theo chuẩn <b>{cur_res} ({r_info['duration_label']}/đoạn)</b><br>"
                f"• Tự động chia thành: <b>{num_slices} video nền</b> (Đánh số: <b>{p_num},1.mp4 ➜ {p_num},{num_slices}.mp4</b>)"
            )
            self.lbl_destination_summary.setText(
                f"Cắt nối tiếp <b>{num_slices} video nền gameplay ({r_info['duration_label']}/đoạn)</b> "
                f"từ <b>{p_num},1.mp4</b> đến <b>{p_num},{num_slices}.mp4</b> vào: <b>{out_dir}</b>"
            )

    def _on_start_clicked(self):
        """Kiểm tra độ phân giải nền trước khi tiến hành xuất."""
        cur_res = self.combo_res.currentData() or "1080P"
        export_h = RES_HEIGHT_MAP.get(cur_res, 1080)

        # Kiểm tra video nền gốc
        if self.detected_bg_info and self.detected_bg_info.get('height', 0) > 0:
            bg_h = self.detected_bg_info['height']
            if bg_h < export_h:
                warn_dlg = BgResolutionWarningDialog(self.detected_bg_info, cur_res, self)
                warn_dlg.exec()
                if warn_dlg.result_choice == BgResolutionWarningDialog.CHOICE_APPLY_BG:
                    bg_res_lbl = self.detected_bg_info.get('res_label', '')
                    idx = self.combo_res.findData(bg_res_lbl)
                    if idx >= 0:
                        self.combo_res.setCurrentIndex(idx)
                    self._start_export()
                    return
                elif warn_dlg.result_choice == BgResolutionWarningDialog.CHOICE_CONTINUE:
                    self._start_export()
                    return
                else:
                    return

        self._start_export()

    def _check_existing_files_and_prompt(self, items_to_export):
        """
        Kiểm tra các video đầu ra đã tồn tại trong thư mục xuất hay chưa:
        - Hỏi người dùng Bỏ Qua (chỉ render phần thiếu) hay Ghi Đè (render lại) hay Hủy Bỏ.
        """
        if not items_to_export:
            return []

        existing_items = []
        for it in items_to_export:
            p = it.output_path if hasattr(it, 'output_path') else it.get('output_path', '')
            if p and os.path.exists(p) and os.path.getsize(p) > 1024:
                existing_items.append((it, os.path.basename(p)))

        if not existing_items:
            return items_to_export

        if len(existing_items) > 5:
            f_str = ", ".join([fn for _, fn in existing_items[:5]]) + f" ... và {len(existing_items)-5} video khác"
        else:
            f_str = ", ".join([fn for _, fn in existing_items])

        msgBox = QMessageBox(self)
        msgBox.setIcon(QMessageBox.Icon.Question)
        msgBox.setWindowTitle("[Edit Video] Phát Hiện Video Đã Tồn Tại")
        msgBox.setText(
            f"Phát hiện <b>{len(existing_items)} / {len(items_to_export)} video</b> đã có sẵn trong thư mục xuất:\n\n"
            f"• {f_str}\n\n"
            f"👉 Bạn muốn <b>BỎ QUA</b> (chỉ xuất các video còn thiếu) hay <b>GHI ĐÈ</b> (render lại toàn bộ)?"
        )
        btn_skip = msgBox.addButton("⏩ Bỏ Qua (Chỉ xuất file thiếu)", QMessageBox.ButtonRole.AcceptRole)
        btn_overwrite = msgBox.addButton("🔄 Ghi Đè Toàn Bộ", QMessageBox.ButtonRole.DestructiveRole)
        btn_cancel = msgBox.addButton("🛑 Hủy Bỏ", QMessageBox.ButtonRole.RejectRole)

        msgBox.exec()
        clicked = msgBox.clickedButton()
        if clicked == btn_cancel:
            return None
        elif clicked == btn_overwrite:
            return items_to_export
        else:
            existing_paths = set(
                os.path.normpath(it.output_path if hasattr(it, 'output_path') else it.get('output_path', ''))
                for it, _ in existing_items
            )
            remaining = [
                it for it in items_to_export
                if os.path.normpath(it.output_path if hasattr(it, 'output_path') else it.get('output_path', '')) not in existing_paths
            ]
            return remaining

    def _start_export(self):
        out_dir = self.txt_out_dir.text().strip()
        os.makedirs(out_dir, exist_ok=True)

        bitrate = self.spin_bitrate.value()
        fps = int(self.combo_fps.currentText())
        preset = self.combo_preset.currentData() or "p1"
        story_title = self.clean_story_title
        is_comp = is_story_completed(story_title, self.story_dir)

        # Thu thập cấu hình phân bổ luồng Đa GPU
        threads_config = {
            'nvenc': self.spin_nvenc_th.value(),
            'qsv': self.spin_qsv_th.value(),
            'amf': self.spin_amf_th.value(),
            'cpu': self.spin_cpu_th.value()
        }
        if sum(threads_config.values()) == 0:
            threads_config['cpu'] = 1

        if self.mode == "intro":
            # Xuất 1 file Intro 10s duy nhất
            encoder_intro = self.combo_encoder_intro.currentData() or "h264_nvenc"
            out_file = os.path.join(out_dir, f"{story_title} 0.mp4")
            task = BatchTaskItem(
                output_path=out_file,
                label=f"Intro: {os.path.basename(out_file)}",
                part_label_display="Intro",
                part_num=0,
                project=self.project
            )
            tasks = [task]
            checked_tasks = self._check_existing_files_and_prompt(tasks)
            if checked_tasks is None:
                return
            if not checked_tasks:
                QMessageBox.information(self, "[Edit Video] Hoàn Tất", "Video Intro đã tồn tại sẵn trong thư mục xuất!")
                return

            self.btn_start.setEnabled(False)
            self.btn_start.setText("⏳ ĐANG XUẤT...")
            self.btn_start.setStyleSheet("background: #475569; color: #cbd5e1; font-weight: bold; padding: 8px 30px; border-radius: 5px;")
            self.btn_cancel.setText("🛑 HỦY XUẤT")
            self.progress_overall.setValue(0)
            self._save_dialog_settings()

            intro_threads = {
                'nvenc': 1 if 'nvenc' in encoder_intro else 0,
                'qsv': 1 if 'qsv' in encoder_intro else 0,
                'amf': 1 if 'amf' in encoder_intro else 0,
                'cpu': 1 if encoder_intro == 'libx264' else 0
            }
            self.worker = BatchFFmpegWorker(
                checked_tasks,
                encoder=encoder_intro,
                bitrate_kbps=bitrate,
                fps=fps,
                threads_config=intro_threads,
                preset=preset
            )

        elif self.mode == "bg":
            # Xuất video nền DIY: đặt tên {story_title} {p_num}.mp4, chạy song song Đa GPU
            from_p = self.spin_from.value()
            to_p = self.spin_to.value()
            is_last_comp = self.chk_last_final.isChecked() and is_comp
            tasks = []

            for p_num in range(from_p, to_p + 1):
                p_copy = clone_project_data(self.project)
                is_last_part = (p_num == to_p) and is_last_comp
                part_display_text = "Phần Cuối" if is_last_part else f"Phần {p_num}"

                # Cập nhật chữ trên video
                for clip in p_copy.text_clips:
                    if clip.id == "clip_part" or re.search(r'phần', clip.text, re.I):
                        clip.text = part_display_text

                # Tên file trên đĩa có tên truyện: {story_title} {p_num}.mp4
                out_file_name = f"{story_title} {p_num}.mp4"
                out_path = os.path.join(out_dir, out_file_name)

                tasks.append(BatchTaskItem(
                    output_path=out_path,
                    label=part_display_text,
                    part_label_display=part_display_text,
                    part_num=p_num,
                    project=p_copy
                ))

            checked_tasks = self._check_existing_files_and_prompt(tasks)
            if checked_tasks is None:
                return
            if not checked_tasks:
                QMessageBox.information(self, "[Edit Video] Hoàn Tất", "Tất cả các video nền đã tồn tại sẵn trong thư mục xuất!")
                return

            self.btn_start.setEnabled(False)
            self.btn_start.setText("⏳ ĐANG XUẤT...")
            self.btn_start.setStyleSheet("background: #475569; color: #cbd5e1; font-weight: bold; padding: 8px 30px; border-radius: 5px;")
            self.btn_cancel.setText("🛑 HỦY XUẤT")
            self.progress_overall.setValue(0)
            self._save_dialog_settings()

            self.worker = BatchFFmpegWorker(
                checked_tasks,
                encoder="multi_gpu",
                bitrate_kbps=bitrate,
                fps=fps,
                threads_config=threads_config,
                preset=preset
            )

        else: # gameplay
            # Cắt liên tục toàn bộ video game gốc từ 00:00:00 đến hết theo chuẩn độ phân giải
            src_path = getattr(self.project, 'gameplay_source_path', '')
            if not src_path or not os.path.exists(src_path):
                QMessageBox.warning(self, "Thiếu Video Game", "Vui lòng chọn video game gốc trước khi kết xuất!")
                self.btn_start.setEnabled(True)
                return

            total_dur = getattr(self.project, 'gameplay_total_dur', 0.0)
            if total_dur <= 0.0:
                try:
                    total_dur = probe_video_file(src_path).get("duration", 0.0)
                except Exception:
                    total_dur = 0.0
            if total_dur <= 0.0:
                total_dur = 120.0

            cur_res = self.combo_res.currentData() or "1080P"
            r_info = RESOLUTION_RULES.get(cur_res, RESOLUTION_RULES["1080P"])
            seg_dur = r_info.get("duration", 120.0)
            num_slices = max(1, math.ceil(total_dur / max(1.0, seg_dur)))

            p_num = self.spin_gameplay_part.value() if hasattr(self, 'spin_gameplay_part') else 1

            slice_tasks = []
            for idx in range(1, num_slices + 1):
                start_sec = (idx - 1) * seg_dur
                dur_sec = min(seg_dur, total_dur - start_sec)
                out_name = f"{p_num},{idx}.mp4"

                slice_tasks.append({
                    "part_num": p_num,
                    "sub_idx": idx,
                    "part_label_text": f"Phần {p_num}",
                    "part_display": f"Phần {p_num} ({p_num},{idx})",
                    "start_sec": start_sec,
                    "dur_sec": dur_sec,
                    "output_path": os.path.join(out_dir, out_name)
                })

            if not slice_tasks:
                QMessageBox.warning(self, "Không Có Tác Vụ", "Tất cả các đoạn đã bị đưa vào danh sách bỏ qua, không có đoạn nào để kết xuất!")
                self.btn_start.setEnabled(True)
                return

            checked_slices = self._check_existing_files_and_prompt(slice_tasks)
            if checked_slices is None:
                return
            if not checked_slices:
                QMessageBox.information(self, "[Edit Video] Hoàn Tất", "Tất cả các đoạn video gameplay đã tồn tại sẵn trong thư mục xuất!")
                return

            self.btn_start.setEnabled(False)
            self.btn_start.setText("⏳ ĐANG XUẤT...")
            self.btn_start.setStyleSheet("background: #475569; color: #cbd5e1; font-weight: bold; padding: 8px 30px; border-radius: 5px;")
            self.btn_cancel.setText("🛑 HỦY XUẤT")
            self.progress_overall.setValue(0)
            self._save_dialog_settings()

            self.worker = GameplayBatchWorker(
                gameplay_video_path=src_path,
                slice_tasks=checked_slices,
                base_project=self.project,
                threads_config=threads_config,
                bitrate_kbps=bitrate,
                fps=fps,
                preset=preset
            )

        def on_overall(cur, total, label):
            if total > 0:
                pct = int(((cur - 1) / total) * 100) if cur <= total else min(100, cur)
                self.progress_overall.setValue(pct)
            self.lbl_status.setText(f"[{cur}/{total}] {label}")

        def on_task_prog(pct, msg):
            self.lbl_status.setText(msg)

        def on_stats_progress(stats: dict):
            pct = int(stats.get("percent", 0))
            self.progress_overall.setValue(pct)
            cur = stats.get("completed_count", 0)
            tot = stats.get("total_count", 1)
            tot_fps = stats.get("total_fps", 0.0)
            speed_mult = stats.get("speed_mult", 0.0)
            eta = stats.get("eta_str", "")

            self.lbl_status.setText(f"🚀 Tiến độ: {cur}/{tot} file ({pct}%)")
            if tot_fps > 0 or speed_mult > 0:
                self.lbl_speed_eta.setText(f"⚡ Tốc độ: ~{int(tot_fps)} FPS ({speed_mult:.1f}x) | Còn lại: ~{eta}")
            else:
                self.lbl_speed_eta.setText(f"Còn lại: ~{eta}")

            slots = stats.get("slots", [])
            if slots:
                slot_badges = []
                for s in slots[:6]:
                    dev = s.get("dev", "GPU")
                    col = "#10b981" if "NVENC" in dev else ("#38bdf8" if "QSV" in dev else "#f59e0b")
                    fn = s.get("fn", "")
                    p = int(s.get("pct", 0))
                    slot_badges.append(f"<span style='color:{col}; font-weight:bold;'>[{dev}]</span> {fn}: <b>{p}%</b>")
                self.lbl_active_slots.setText(" • ".join(slot_badges))
                self.lbl_active_slots.setVisible(True)

        def on_batch_done(success, exported_list, msg):
            self.btn_start.setEnabled(True)
            self.btn_start.setText("🚀 BẮT ĐẦU XUẤT NGAY")
            self.btn_start.setStyleSheet("background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #38bdf8); color: white; font-weight: bold; padding: 8px 30px; border-radius: 5px;")
            self.btn_cancel.setText("Đóng / Hủy")
            self.progress_overall.setValue(100)
            self.lbl_active_slots.setVisible(False)
            self.lbl_speed_eta.setText("✅ Hoàn tất!")
            self._save_dialog_settings()
            if success:
                res = QMessageBox.information(
                    self, "Hoàn Tất Xuất Video",
                    f"{msg}\nĐã lưu {len(exported_list)} video vào:\n{out_dir}\n\nBạn có muốn mở thư mục này không?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if res == QMessageBox.StandardButton.Yes:
                    if os.name == 'nt':
                        os.system(f'explorer "{os.path.abspath(out_dir)}"')
                self.accept()
            else:
                QMessageBox.critical(self, "Lỗi Render", msg)

        self.worker.overall_progress.connect(on_overall)
        self.worker.task_progress.connect(on_task_prog)
        if hasattr(self.worker, 'stats_progress'):
            self.worker.stats_progress.connect(on_stats_progress)
        self.worker.batch_finished.connect(on_batch_done)
        self.worker.start()

    def _cancel_or_close(self):
        if self.worker and self.worker.isRunning():
            reply = QMessageBox.question(
                self,
                "[Edit Video] Xác Nhận Hủy Render",
                "⚠️ Tiến trình xuất video đang chạy!\n\nBạn có chắc chắn muốn HỦY TIẾN TRÌNH XUẤT và đóng không?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
            self.lbl_status.setText("🛑 Đang hủy tiến trình render...")
            self.worker.cancel()
            self.worker.wait(2000)
        self._save_dialog_settings()
        self.reject()

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            reply = QMessageBox.question(
                self,
                "[Edit Video] Đang Kết Xuất",
                "⚠️ Tiến trình xuất video đang chạy!\n\nBạn có chắc chắn muốn HỦY TIẾN TRÌNH XUẤT và đóng cửa sổ không?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.lbl_status.setText("🛑 Đang hủy tiến trình render...")
                if self.worker:
                    self.worker.cancel()
                    self.worker.wait(2000)
                self._save_dialog_settings()
                event.accept()
            else:
                event.ignore()
        else:
            self._save_dialog_settings()
            event.accept()


# =====================================================================
# CÁC HỘP THOẠI CŨ (GIỮ NGUYÊN ĐỂ BẢO VỆ TÍNH TƯƠNG THÍCH NGƯỢC)
# =====================================================================

class ExportIntroDialog(QDialog):
    def __init__(self, main_app, parent=None):
        super().__init__(parent)
        self.main_app = main_app
        self.project: ProjectData = getattr(main_app, 'intro_project', main_app.project)
        self.setWindowTitle("Xuất Video Intro (Cố Định 10 Giây)")
        self.resize(520, 420)
        self.worker = None

    def exec(self):
        # Chuyển hướng sang hộp thoại hợp nhất
        dlg = UnifiedVideoExportDialog(self.main_app, self.parent())
        return dlg.exec()


class ExportVideoNenDialog(QDialog):
    def __init__(self, main_app, parent=None):
        super().__init__(parent)
        self.main_app = main_app

    def exec(self):
        dlg = UnifiedVideoExportDialog(self.main_app, self.parent())
        return dlg.exec()


class ExportGameplayBatchDialog(QDialog):
    def __init__(self, main_app, parent=None):
        super().__init__(parent)
        self.main_app = main_app

    def exec(self):
        dlg = UnifiedVideoExportDialog(self.main_app, self.parent())
        return dlg.exec()


# =====================================================================
# MAIN APPLICATION WINDOW
# =====================================================================

class VideoBgEditorApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AudioYT - Biên Tập Video Nền & Intro")
        self.resize(1460, 880)
        self.setStyleSheet("""
            QMainWindow { background-color: #121214; }
            QWidget { font-family: 'Segoe UI', Arial, sans-serif; font-size: 12px; color: #f4f4f5; }
            QLineEdit, QComboBox, QSpinBox, QTextEdit {
                background: #18181f; border: 1px solid #272733; border-radius: 4px; padding: 5px 8px; color: #ffffff;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QTextEdit:focus {
                border: 1px solid #38bdf8;
            }
            QPushButton {
                background: #272733; border: none; border-radius: 4px; padding: 6px 12px; color: #ffffff; font-weight: bold;
            }
            QPushButton:hover { background: #38bdf8; color: #000000; }
            QSlider::groove:horizontal { height: 4px; background: #272733; border-radius: 2px; }
            QSlider::sub-page:horizontal { background: #38bdf8; border-radius: 2px; }
            QSlider::handle:horizontal { background: #ffffff; width: 14px; margin-top: -5px; margin-bottom: -5px; border-radius: 7px; }
        """)

        # TÁCH BIỆT DỰ ÁN
        self.current_mode = "intro"
        self.intro_project = ProjectData(mode="intro", duration=10.0, width=1920, height=1080)
        self.bg_project = ProjectData(mode="bg", duration=120.0, width=1920, height=1080)
        self.gameplay_project = ProjectData(mode="gameplay", duration=120.0, width=1920, height=1080)
        self.project: ProjectData = self.intro_project

        self._all_subfolders = []
        self._is_loading_folders = False
        self.loaded_blueprint = {}

        self.saved_export_intro_settings = {}
        self.saved_export_bg_settings = {}
        self._save_debounce_timer = QTimer(self)
        self._save_debounce_timer.setSingleShot(True)
        self._save_debounce_timer.setInterval(300)
        self._save_debounce_timer.timeout.connect(self._save_settings)

        self.is_playing = False
        self.play_timer = QTimer(self)
        self.play_timer.setInterval(33)
        self.play_timer.timeout.connect(self._on_play_tick)
        self._play_wall_timer = QElapsedTimer()
        self._play_base_time = 0.0

        self.bridge_watcher = QFileSystemWatcher(self)

        self.init_ui()
        self._setup_default_intro_project()
        self._setup_default_bg_project()
        self._setup_default_gameplay_project()
        self._init_bridge_watcher()
        self._restore_settings()

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(10, 8, 10, 8)
        main_layout.setSpacing(6)

        # 1. TOP BAR QUẢN LÝ THƯ MỤC & TÌM TRUYỆN
        top_bar = QFrame()
        top_bar.setStyleSheet("QFrame { background: #18181f; border: 1px solid #272733; border-radius: 8px; padding: 5px 10px; }")
        t_layout = QVBoxLayout(top_bar)
        t_layout.setContentsMargins(4, 3, 4, 3)
        t_layout.setSpacing(5)

        h_row1 = QHBoxLayout()
        h_row1.addWidget(QLabel("📁 Thư Mục Tổng:"))
        self.master_dir_input = QLineEdit()
        self.master_dir_input.setPlaceholderText("Chọn thư mục gốc chứa các truyện...")
        self.master_dir_input.textChanged.connect(self._on_master_dir_changed)
        h_row1.addWidget(self.master_dir_input, 2)

        btn_browse_master = QPushButton("Duyệt Thư Mục...")
        btn_browse_master.setStyleSheet("background: #272733; padding: 5px 12px; border-radius: 4px;")
        btn_browse_master.clicked.connect(self._browse_master_dir)
        h_row1.addWidget(btn_browse_master)

        h_row1.addSpacing(15)
        h_row1.addWidget(QLabel("🔍 Tìm Truyện:"))
        self.combo_stories = QComboBox()
        self.combo_stories.setEditable(True)
        self.combo_stories.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        if self.combo_stories.lineEdit():
            le = self.combo_stories.lineEdit()
            le.setPlaceholderText("Nhập tên truyện để tìm (Click vào tự động chọn/xóa nhanh)...")
            le.setClearButtonEnabled(True)
            le.returnPressed.connect(self._on_combo_enter)
            le.installEventFilter(self)
        self.combo_stories.activated.connect(self._on_story_activated)
        h_row1.addWidget(self.combo_stories, 2)

        btn_refresh = QPushButton("↻")
        btn_refresh.setToolTip("Làm mới danh sách truyện và xóa trống ô tìm kiếm")
        btn_refresh.setStyleSheet("background: #272733; font-weight: bold; padding: 5px 10px;")
        btn_refresh.clicked.connect(self.load_subfolders)
        h_row1.addWidget(btn_refresh)

        self.btn_check_bg = QPushButton("🔍 Kiểm Tra Nền")
        self.btn_check_bg.setToolTip("Quét và kiểm tra lại video nền / ảnh nền trong thư mục 'dulieuedit' của truyện đang chọn")
        self.btn_check_bg.setStyleSheet("background: #1e293b; color: #38bdf8; font-weight: bold; padding: 5px 12px; border-radius: 4px; border: 1px solid #0284c7;")
        self.btn_check_bg.clicked.connect(self.check_story_bg)
        h_row1.addWidget(self.btn_check_bg)

        self.btn_clear_ram = QPushButton("🧹 Dọn Dẹp RAM")
        self.btn_clear_ram.setToolTip("Xóa toàn bộ dữ liệu video/ảnh đang nạp, giải phóng bộ nhớ RAM và khóa các chức năng biên tập")
        self.btn_clear_ram.setStyleSheet("background: #3f1d1d; color: #fca5a5; font-weight: bold; padding: 5px 12px; border-radius: 4px; border: 1px solid #7f1d1d;")
        self.btn_clear_ram.clicked.connect(self._clear_data_and_free_ram)
        h_row1.addWidget(self.btn_clear_ram)
        t_layout.addLayout(h_row1)

        # HÀNG 2: TRẠNG THÁI & CHỌN ĐỘ PHÂN GIẢI TRỰC TIẾP
        h_row2 = QHBoxLayout()
        self.lbl_story_status = QLabel("Chưa chọn truyện")
        self.lbl_story_status.setStyleSheet("color: #38bdf8; font-size: 11px; font-weight: bold;")
        h_row2.addWidget(self.lbl_story_status, 2)

        h_row2.addWidget(QLabel("📐 Độ Phân Giải:"))
        self.combo_res_main = QComboBox()
        for k in RESOLUTION_RULES:
            r = RESOLUTION_RULES[k]
            self.combo_res_main.addItem(f"{k} ({r['width']}x{r['height']}) - {r['duration_label']}", k)
        self.combo_res_main.setCurrentIndex(4)  # Mặc định 1080P
        self.combo_res_main.currentIndexChanged.connect(self._on_main_res_changed)
        h_row2.addWidget(self.combo_res_main)

        h_row2.addSpacing(10)
        h_row2.addWidget(QLabel("CHẾ ĐỘ:"))
        self.btn_mode_intro = QRadioButton("🎬 1. EDIT INTRO (10s)")
        self.btn_mode_intro.setStyleSheet("font-weight: bold; color: #34d399;")
        self.btn_mode_intro.setChecked(True)
        self.btn_mode_intro.toggled.connect(lambda ch: self._confirm_switch_mode("intro") if ch else None)
        h_row2.addWidget(self.btn_mode_intro)

        self.btn_mode_bg = QRadioButton("🎞️ 2. EDIT VIDEO NỀN")
        self.btn_mode_bg.setStyleSheet("font-weight: bold; color: #f59e0b;")
        self.btn_mode_bg.toggled.connect(lambda ch: self._confirm_switch_mode("bg") if ch else None)
        h_row2.addWidget(self.btn_mode_bg)

        self.btn_mode_gameplay = QRadioButton("🎮 3. NỀN GAMEPLAY DÀI")
        self.btn_mode_gameplay.setStyleSheet("font-weight: bold; color: #c084fc;")
        self.btn_mode_gameplay.toggled.connect(lambda ch: self._confirm_switch_mode("gameplay") if ch else None)
        h_row2.addWidget(self.btn_mode_gameplay)

        h_row2.addSpacing(10)
        self.btn_export = QPushButton("🚀 XUẤT VIDEO (FFmpeg)")
        self.btn_export.setStyleSheet("background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #38bdf8); color: #ffffff; font-weight: bold; padding: 6px 18px; border-radius: 6px;")
        self.btn_export.clicked.connect(self._open_export_dialog)
        h_row2.addWidget(self.btn_export)

        t_layout.addLayout(h_row2)
        main_layout.addWidget(top_bar)

        # 2. MAIN 3-PANEL SPLITTER
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left Asset panel with CapCut Presets wrapped in QScrollArea (chống co ép giao diện)
        left_widget = QWidget()
        l_layout = QVBoxLayout(left_widget)
        l_layout.setContentsMargins(4, 4, 6, 4)
        l_layout.setSpacing(6)

        self.lbl_mode_info = QLabel("Chế độ: INTRO (10s)")
        self.lbl_mode_info.setStyleSheet("background: #18181f; padding: 8px; border-radius: 6px; color: #34d399; font-weight: bold;")
        l_layout.addWidget(self.lbl_mode_info)

        # Bảng điều khiển dành riêng cho Chế độ Gameplay
        self.grp_gameplay = QGroupBox("🎮 CẤU HÌNH NỀN GAMEPLAY DÀI")
        self.grp_gameplay.setStyleSheet("QGroupBox { font-weight: bold; color: #c084fc; border: 1px solid #6b21a8; border-radius: 6px; margin-top: 6px; padding-top: 8px; }")
        g_layout = QVBoxLayout(self.grp_gameplay)
        g_layout.setSpacing(6)

        self.btn_pick_gameplay = QPushButton("📁 Nạp Video Game Gốc...")
        self.btn_pick_gameplay.setStyleSheet("background: #1e1b4b; color: #a5b4fc; font-weight: bold; min-height: 32px; padding: 6px; border-radius: 4px; border: 1px solid #4338ca;")
        self.btn_pick_gameplay.clicked.connect(self._pick_gameplay_video)
        g_layout.addWidget(self.btn_pick_gameplay)

        self.lbl_gameplay_file_info = QLabel("Chưa chọn video game")
        self.lbl_gameplay_file_info.setStyleSheet("color: #94a3b8; font-size: 11px;")
        self.lbl_gameplay_file_info.setWordWrap(True)
        g_layout.addWidget(self.lbl_gameplay_file_info)

        self.lbl_blueprint_info = QLabel()
        self.lbl_blueprint_info.setVisible(False)
        self.btn_reload_blueprint = QPushButton()
        self.btn_reload_blueprint.setVisible(False)

        self.grp_gameplay.setVisible(False)
        l_layout.addWidget(self.grp_gameplay)

        # Cụm Presets phân tách thông minh tự động ẩn/hiện theo 3 Chế độ (Intro / Nền Thường / Gameplay)
        self.grp_presets = QGroupBox("⭐ MẪU CÀI ĐẶT SẴN (PRESETS)")
        self.grp_presets.setStyleSheet("""
            QGroupBox { font-weight: bold; color: #38bdf8; border: 1px solid #272733; border-radius: 6px; margin-top: 6px; padding-top: 8px; }
        """)
        p_main_layout = QVBoxLayout(self.grp_presets)
        p_main_layout.setContentsMargins(6, 8, 6, 6)
        p_main_layout.setSpacing(5)

        # 1. CỤM PRESET CHO CHẾ ĐỘ 1: INTRO (10S)
        self.box_presets_intro = QWidget()
        b_intro_layout = QVBoxLayout(self.box_presets_intro)
        b_intro_layout.setContentsMargins(0, 0, 0, 0)
        b_intro_layout.setSpacing(5)

        self.btn_pre_intro = QPushButton("⚠️ Cảnh Báo Intro (Constantia 14)")
        self.btn_pre_intro.setStyleSheet("background: #1e293b; color: #f8fafc; border: 1px solid #334155; min-height: 32px; padding: 4px 8px; border-radius: 5px; text-align: left; font-weight: bold; font-size: 11px;")
        self.btn_pre_intro.setToolTip("Cỡ chữ 14 chuẩn CapCut 16:9, Phơi Sáng -50, Vùng Sáng -50, phủ kín 10s")
        self.btn_pre_intro.clicked.connect(self._apply_preset_intro)
        b_intro_layout.addWidget(self.btn_pre_intro)

        self.btn_pre_watermark_intro = QPushButton("💧 Watermark Kênh (Sɦυ。)")
        self.btn_pre_watermark_intro.setStyleSheet("background: #1e293b; color: #94a3b8; border: 1px solid #334155; min-height: 32px; padding: 4px 8px; border-radius: 5px; text-align: left; font-weight: bold; font-size: 11px;")
        self.btn_pre_watermark_intro.setToolTip("Áp dụng ký hiệu watermark kênh: Sɦυ。, Calibri, Mờ 45%, tự do kéo thả")
        self.btn_pre_watermark_intro.clicked.connect(self._apply_preset_watermark)
        b_intro_layout.addWidget(self.btn_pre_watermark_intro)
        p_main_layout.addWidget(self.box_presets_intro)

        # 2. CỤM PRESET CHO CHẾ ĐỘ 2: VIDEO NỀN (LOOP)
        self.box_presets_bg = QWidget()
        b_bg_layout = QVBoxLayout(self.box_presets_bg)
        b_bg_layout.setContentsMargins(0, 0, 0, 0)
        b_bg_layout.setSpacing(5)

        self.btn_pre_part = QPushButton("✒️ Tiêu Đề Số Phần (Allura)")
        self.btn_pre_part.setStyleSheet("background: #1e293b; color: #fde047; border: 1px solid #334155; min-height: 32px; padding: 4px 8px; border-radius: 5px; text-align: left; font-weight: bold; font-size: 11px;")
        self.btn_pre_part.setToolTip("Áp dụng mẫu Phần Phim uốn lượn nghệ thuật, tự đổi màu theo tên truyện trong ảnh bìa")
        self.btn_pre_part.clicked.connect(self._apply_preset_part)
        b_bg_layout.addWidget(self.btn_pre_part)

        self.btn_pre_watermark_bg = QPushButton("💧 Watermark Kênh (Sɦυ。)")
        self.btn_pre_watermark_bg.setStyleSheet("background: #1e293b; color: #94a3b8; border: 1px solid #334155; min-height: 32px; padding: 4px 8px; border-radius: 5px; text-align: left; font-weight: bold; font-size: 11px;")
        self.btn_pre_watermark_bg.setToolTip("Áp dụng ký hiệu watermark kênh: Sɦυ。, Calibri, Mờ 45%, tự do kéo thả")
        self.btn_pre_watermark_bg.clicked.connect(self._apply_preset_watermark)
        b_bg_layout.addWidget(self.btn_pre_watermark_bg)

        shape_bg_layout = QHBoxLayout()
        shape_bg_layout.setSpacing(4)
        self.btn_add_shape_h_bg = QPushButton("➕ Thanh Ngang")
        self.btn_add_shape_h_bg.setStyleSheet("background: #1f2937; color: #38bdf8; min-height: 28px; padding: 4px; border-radius: 4px; font-size: 11px;")
        self.btn_add_shape_h_bg.clicked.connect(self._add_horizontal_shape)
        shape_bg_layout.addWidget(self.btn_add_shape_h_bg)
        self.btn_add_shape_v_bg = QPushButton("➕ Thanh Dọc")
        self.btn_add_shape_v_bg.setStyleSheet("background: #1f2937; color: #38bdf8; min-height: 28px; padding: 4px; border-radius: 4px; font-size: 11px;")
        self.btn_add_shape_v_bg.clicked.connect(self._add_vertical_shape)
        shape_bg_layout.addWidget(self.btn_add_shape_v_bg)
        b_bg_layout.addLayout(shape_bg_layout)
        p_main_layout.addWidget(self.box_presets_bg)

        # 3. CỤM PRESET CHO CHẾ ĐỘ 3: NỀN GAMEPLAY DÀI (5 MẪU 1/9 & BANNER ĐỘNG)
        self.box_presets_gameplay = QWidget()
        b_game_layout = QVBoxLayout(self.box_presets_gameplay)
        b_game_layout.setContentsMargins(0, 0, 0, 0)
        b_game_layout.setSpacing(5)

        self.btn_pre_gameplay_dual = QPushButton("🎮 Mẫu 1 (Dọc): 2 Cột Trụ 1/9")
        self.btn_pre_gameplay_dual.setStyleSheet("background: #2e1065; color: #d8b4fe; border: 1px solid #581c87; min-height: 32px; padding: 4px 8px; border-radius: 5px; text-align: left; font-weight: bold; font-size: 11px;")
        self.btn_pre_gameplay_dual.setToolTip("Tạo 2 thanh màu đứng 1/9 chiều rộng ở 2 mép: Trái chứa tên truyện, Phải chứa số phần")
        self.btn_pre_gameplay_dual.clicked.connect(lambda: self._apply_gameplay_template("gameplay_dual_bars"))
        b_game_layout.addWidget(self.btn_pre_gameplay_dual)

        self.btn_pre_gameplay_stack = QPushButton("🎮 Mẫu 2 (Dọc): Cột Đôi Lệch Trái")
        self.btn_pre_gameplay_stack.setStyleSheet("background: #2e1065; color: #c4b5fd; border: 1px solid #581c87; min-height: 32px; padding: 4px 8px; border-radius: 5px; text-align: left; font-weight: bold; font-size: 11px;")
        self.btn_pre_gameplay_stack.setToolTip("Tạo 2 thanh màu đứng 1/9 xếp liền kề nhau bên trái: Cột nền chính + Cột phụ")
        self.btn_pre_gameplay_stack.clicked.connect(lambda: self._apply_gameplay_template("gameplay_side_stack"))
        b_game_layout.addWidget(self.btn_pre_gameplay_stack)

        self.btn_pre_gameplay_h_dual = QPushButton("📺 Mẫu 3 (Ngang): 2 Thanh Trên-Dưới")
        self.btn_pre_gameplay_h_dual.setStyleSheet("background: #064e3b; color: #6ee7b7; border: 1px solid #047857; min-height: 32px; padding: 4px 8px; border-radius: 5px; text-align: left; font-weight: bold; font-size: 11px;")
        self.btn_pre_gameplay_h_dual.setToolTip("Tạo 2 thanh ngang tràn viền: Trên chứa tên truyện nằm ngang, Dưới chứa số phần và watermark")
        self.btn_pre_gameplay_h_dual.clicked.connect(lambda: self._apply_gameplay_template("gameplay_horizontal_dual"))
        b_game_layout.addWidget(self.btn_pre_gameplay_h_dual)

        self.btn_pre_gameplay_h_bottom = QPushButton("📺 Mẫu 4 (Ngang): Dải Chân Trang Đáy")
        self.btn_pre_gameplay_h_bottom.setStyleSheet("background: #064e3b; color: #a7f3d0; border: 1px solid #047857; min-height: 32px; padding: 4px 8px; border-radius: 5px; text-align: left; font-weight: bold; font-size: 11px;")
        self.btn_pre_gameplay_h_bottom.setToolTip("Tạo 1 dải banner ngang dưới đáy: Tên truyện nằm ngang bên trái, Số phần & Watermark bên phải")
        self.btn_pre_gameplay_h_bottom.clicked.connect(lambda: self._apply_gameplay_template("gameplay_horizontal_bottom"))
        b_game_layout.addWidget(self.btn_pre_gameplay_h_bottom)

        self.btn_pre_gameplay_h_top = QPushButton("📺 Mẫu 5 (Ngang): Dải Đầu Trang Đỉnh")
        self.btn_pre_gameplay_h_top.setStyleSheet("background: #064e3b; color: #a7f3d0; border: 1px solid #047857; min-height: 32px; padding: 4px 8px; border-radius: 5px; text-align: left; font-weight: bold; font-size: 11px;")
        self.btn_pre_gameplay_h_top.setToolTip("Tạo 1 dải banner ngang trên đỉnh: Tên truyện nằm ngang trải dài, Số phần & Watermark góc phải")
        self.btn_pre_gameplay_h_top.clicked.connect(lambda: self._apply_gameplay_template("gameplay_horizontal_top"))
        b_game_layout.addWidget(self.btn_pre_gameplay_h_top)

        shape_btn_layout = QHBoxLayout()
        shape_btn_layout.setSpacing(4)
        self.btn_add_shape_h = QPushButton("➕ Thanh Ngang")
        self.btn_add_shape_h.setStyleSheet("background: #1f2937; color: #38bdf8; min-height: 28px; padding: 4px; border-radius: 4px; font-size: 11px;")
        self.btn_add_shape_h.setToolTip("Thêm 1 thanh màu nằm ngang tự do vào màn hình")
        self.btn_add_shape_h.clicked.connect(self._add_horizontal_shape)
        shape_btn_layout.addWidget(self.btn_add_shape_h)

        self.btn_add_shape_v = QPushButton("➕ Thanh Dọc")
        self.btn_add_shape_v.setStyleSheet("background: #1f2937; color: #38bdf8; min-height: 28px; padding: 4px; border-radius: 4px; font-size: 11px;")
        self.btn_add_shape_v.setToolTip("Thêm 1 thanh màu đứng tự do vào màn hình")
        self.btn_add_shape_v.clicked.connect(self._add_vertical_shape)
        shape_btn_layout.addWidget(self.btn_add_shape_v)
        b_game_layout.addLayout(shape_btn_layout)

        self.btn_pre_watermark_game = QPushButton("💧 Watermark Kênh (Sɦυ。)")
        self.btn_pre_watermark_game.setStyleSheet("background: #1e293b; color: #94a3b8; border: 1px solid #334155; min-height: 32px; padding: 4px 8px; border-radius: 5px; text-align: left; font-weight: bold; font-size: 11px;")
        self.btn_pre_watermark_game.setToolTip("Áp dụng ký hiệu watermark kênh: Sɦυ。, Calibri, Mờ 45%, tự do kéo thả")
        self.btn_pre_watermark_game.clicked.connect(self._apply_preset_watermark)
        b_game_layout.addWidget(self.btn_pre_watermark_game)

        p_main_layout.addWidget(self.box_presets_gameplay)

        # Tham chiếu tương thích ngược
        self.btn_pre_watermark = self.btn_pre_watermark_intro

        # CÁC CÔNG CỤ TÙY CHỈNH THỦ CÔNG
        self.btn_add_text = QPushButton("➕ Thêm Văn Bản Trống")
        self.btn_add_text.setStyleSheet("background: #272733; color: #ffffff; min-height: 28px; padding: 5px; border-radius: 4px;")
        self.btn_add_text.clicked.connect(self._add_plain_text)
        p_main_layout.addWidget(self.btn_add_text)

        row_preset_act = QHBoxLayout()
        row_preset_act.setSpacing(4)
        self.btn_save_preset = QPushButton("💾 Lưu Mẫu")
        self.btn_save_preset.setStyleSheet("background: #134e4a; color: #2dd4bf; min-height: 28px; padding: 5px; border-radius: 4px; font-weight: bold;")
        self.btn_save_preset.clicked.connect(self._save_custom_preset)
        row_preset_act.addWidget(self.btn_save_preset)

        self.btn_reset_mode_text = QPushButton("🔄 Mặc Định")
        self.btn_reset_mode_text.setStyleSheet("background: #1e1e28; color: #71717a; min-height: 28px; padding: 5px; border-radius: 4px;")
        self.btn_reset_mode_text.clicked.connect(self._reset_current_mode_texts)
        row_preset_act.addWidget(self.btn_reset_mode_text)
        p_main_layout.addLayout(row_preset_act)

        l_layout.addWidget(self.grp_presets)

        self.lbl_source_files = QLabel("File trong dulieuedit:")
        self.lbl_source_files.setStyleSheet("color: #a1a1aa; font-size: 11px; background: #141419; padding: 8px; border-radius: 4px;")
        self.lbl_source_files.setWordWrap(True)
        l_layout.addWidget(self.lbl_source_files)
        l_layout.addStretch()

        # Bọc toàn bộ cột trái vào QScrollArea mượt mà
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        left_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        left_scroll.setMaximumWidth(340)
        left_scroll.setMinimumWidth(280)
        left_scroll.setFrameShape(QFrame.Shape.NoFrame)
        left_scroll.setStyleSheet("""
            QScrollArea { background: #141419; border: none; }
            QScrollBar:vertical {
                background: #141419;
                width: 6px;
                margin: 0;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical {
                background: #3f3f46;
                min-height: 24px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical:hover {
                background: #71717a;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        left_scroll.setMinimumWidth(320)
        left_scroll.setWidget(left_widget)
        self.main_splitter.addWidget(left_scroll)

        # Center Preview Canvas (Bọc trong AspectRatioPreviewContainer để không bao giờ có viền đen)
        center_widget = QWidget()
        c_layout = QVBoxLayout(center_widget)
        c_layout.setContentsMargins(0, 0, 0, 0)
        c_layout.setSpacing(4)

        self.canvas = VideoPreviewCanvas()
        self.canvas.clip_selected.connect(self._on_canvas_clip_selected)
        self.canvas.clip_moved.connect(self._on_canvas_clip_moved)
        self.canvas.clip_geometry_changed.connect(self._on_canvas_clip_geometry_changed)

        self.preview_container = AspectRatioPreviewContainer(self.canvas)
        c_layout.addWidget(self.preview_container, 1)

        # Controller bar
        ctrl_bar = QFrame()
        ctrl_bar.setStyleSheet("background: #18181f; border-radius: 6px; padding: 3px 10px;")
        ctrl_layout = QHBoxLayout(ctrl_bar)
        ctrl_layout.setContentsMargins(6, 3, 6, 3)

        self.lbl_timecode = QLabel("00:00.00 / 00:10.00")
        self.lbl_timecode.setStyleSheet("font-family: monospace; font-size: 13px; font-weight: bold; color: #38bdf8;")
        ctrl_layout.addWidget(self.lbl_timecode)
        ctrl_layout.addStretch()

        self.btn_play = QPushButton("▶ Phát")
        self.btn_play.setStyleSheet("background: #0284c7; color: #ffffff; font-weight: bold; padding: 5px 22px; border-radius: 6px;")
        self.btn_play.clicked.connect(self._toggle_play)
        ctrl_layout.addWidget(self.btn_play)
        ctrl_layout.addStretch()

        lbl_lock_16_9 = QLabel("🔒 Khung 16:9 Tràn Viền & Khóa Biên Chữ")
        lbl_lock_16_9.setStyleSheet("color: #34d399; font-weight: bold; font-size: 11px; padding-right: 6px;")
        ctrl_layout.addWidget(lbl_lock_16_9)

        btn_deselect = QPushButton("Bỏ Chọn Chữ")
        btn_deselect.setStyleSheet("background: #272733; color: #a1a1aa; padding: 4px 10px; font-size: 11px;")
        btn_deselect.clicked.connect(lambda: self._select_clip_by_id(""))
        ctrl_layout.addWidget(btn_deselect)

        c_layout.addWidget(ctrl_bar)
        self.main_splitter.addWidget(center_widget)

        # Right Inspector
        self.inspector = ClipPropertiesInspector(self.canvas)
        self.inspector.property_changed.connect(self._on_inspector_property_changed)
        self.inspector.delete_clip_requested.connect(self._delete_text_clip)
        self.inspector.duplicate_clip_requested.connect(self._duplicate_text_clip)
        self.main_splitter.addWidget(self.inspector)

        self.main_splitter.setStretchFactor(0, 3)
        self.main_splitter.setStretchFactor(1, 6)
        self.main_splitter.setStretchFactor(2, 3)
        self.main_splitter.setSizes([330, 780, 350])
        main_layout.addWidget(self.main_splitter, 1)

        # 3. BOTTOM TIMELINE (HIỂN THỊ ĐẦY ĐỦ CÁC DÒNG TRACK)
        self.timeline = ModernTimelineWidget()
        self.timeline.time_changed.connect(self._on_timeline_time_changed)
        self.timeline.clip_selected.connect(self._on_timeline_clip_selected)
        self.timeline.clip_duration_changed.connect(self._on_timeline_duration_changed)
        main_layout.addWidget(self.timeline)

        # Cập nhật trạng thái khóa các nút edit & xuất nếu chưa có dữ liệu hợp lệ
        self._update_edit_state()
        self._update_left_panel_visibility(getattr(self, 'current_mode', 'intro'))

    def eventFilter(self, obj, event):
        if hasattr(self, 'combo_stories') and self.combo_stories.lineEdit() and obj == self.combo_stories.lineEdit():
            if event.type() == QEvent.Type.MouseButtonPress:
                QTimer.singleShot(0, self.combo_stories.lineEdit().selectAll)
        return super().eventFilter(obj, event)

    # =================================================================
    # ĐỒNG BỘ THỜI LƯỢNG CHỮ PHỦ KÍN 100% VIDEO INTRO & VIDEO NỀN
    # =================================================================

    def _enforce_full_duration_for_clips(self):
        self.intro_project.duration = 10.0
        for c in self.intro_project.text_clips:
            c.start_time = 0.0
            c.end_time = 10.0

        res_key = self.combo_res_main.currentData() or "1080P"
        bg_dur = RESOLUTION_RULES.get(res_key, RESOLUTION_RULES["1080P"])["duration"]
        self.bg_project.duration = bg_dur
        for c in self.bg_project.text_clips:
            c.start_time = 0.0
            c.end_time = bg_dur

        self.gameplay_project.duration = bg_dur
        for c in self.gameplay_project.text_clips:
            c.start_time = 0.0
            c.end_time = bg_dur
        for s in getattr(self.gameplay_project, 'shapes', []):
            s.start_time = 0.0
            s.end_time = bg_dur

    # =================================================================
    # SETUP CHẾ ĐỘ INTRO & VIDEO NỀN (CHUẨN CỠ CHỮ 14 CAPCUT)
    # =================================================================

    def _setup_default_intro_project(self):
        self.intro_project.duration = 10.0
        self.intro_project.brightness = 0
        self.intro_project.exposure = -50
        self.intro_project.highlights = -50
        self.intro_project.contrast = 0

        warning_clip = TextClip(
            id="clip_intro_warning",
            text=WARNING_TEXT_CONTENT,
            start_time=0.0,
            end_time=10.0,
            font_family="Constantia" if "Constantia" in QFontDatabase.families() else "Segoe UI",
            font_size=14,
            bold=True,
            italic=True,
            color="#ffffff",
            alignment="center",
            opacity=1.0,
            stroke_enabled=True,
            stroke_color="#000000",
            stroke_width=2,
            shadow_enabled=True,
            shadow_color="#000000",
            shadow_blur=6,
            shadow_offset_x=2,
            shadow_offset_y=2,
            bg_box_enabled=False
        )
        self._auto_fit_warning_to_frame(warning_clip, self.intro_project.width, self.intro_project.height)

        watermark_clip = TextClip(
            id="clip_watermark",
            text=CHANNEL_WATERMARK_DEFAULT,
            start_time=0.0,
            end_time=10.0,
            x=int((self.intro_project.width - 80 * (self.intro_project.width / 1920.0)) // 2),
            y=int(self.intro_project.height * 0.915),
            font_family="Calibri" if "Calibri" in QFontDatabase.families() else "Segoe UI",
            font_size=13,
            bold=False,
            italic=False,
            color="#ffffff",
            opacity=0.45,
            alignment="center",
            stroke_enabled=False,
            shadow_enabled=True,
            shadow_color="#000000",
            shadow_blur=4
        )

        self.intro_project.text_clips = [warning_clip, watermark_clip]

    def _auto_fit_warning_to_frame(self, clip: TextClip, width: int, height: int):
        clip.max_width = int(width * 0.88)
        clip.box_height = 0
        clip.x = (width - clip.max_width) // 2
        clip.y = int(height * 0.042)
        clip.font_size = 14
        clip.stroke_width = 2
        clip.shadow_offset_x = 2
        clip.shadow_offset_y = 2

    def _setup_default_bg_project(self):
        res_key = self.combo_res_main.currentData() or "1080P"
        dur = RESOLUTION_RULES.get(res_key, RESOLUTION_RULES["1080P"])["duration"]
        self.bg_project.duration = dur
        self.bg_project.brightness = 0
        self.bg_project.exposure = 0
        self.bg_project.highlights = 0
        self.bg_project.contrast = 0

        part_color = self.bg_project.extracted_theme_color or "#2b4c7e"

        part_clip = TextClip(
            id="clip_part",
            text="Phần 1",
            start_time=0.0,
            end_time=dur,
            x=int(self.bg_project.width * 0.22),
            y=int(self.bg_project.height * 0.44),
            font_family="Allura" if "Allura" in QFontDatabase.families() else "Segoe UI",
            font_size=40,
            color=part_color,
            bold=False,
            italic=False,
            alignment="center",
            stroke_enabled=True,
            stroke_color="#000000",
            stroke_width=3,
            shadow_enabled=True,
            shadow_color="#000000",
            shadow_blur=8,
            shadow_offset_x=3,
            shadow_offset_y=3,
            bg_box_enabled=False
        )

        watermark_clip = TextClip(
            id="clip_watermark",
            text=CHANNEL_WATERMARK_DEFAULT,
            start_time=0.0,
            end_time=dur,
            x=int(self.bg_project.width * 0.90),
            y=int(self.bg_project.height * 0.055),
            font_family="Calibri" if "Calibri" in QFontDatabase.families() else "Segoe UI",
            font_size=14,
            color="#ffffff",
            opacity=0.45,
            alignment="center",
            stroke_enabled=False,
            shadow_enabled=True,
            shadow_color="#000000",
            shadow_blur=4
        )

        self.bg_project.text_clips = [part_clip, watermark_clip]

    def _init_bridge_watcher(self):
        """Khởi tạo bộ theo dõi file bridge JSON từ Tool Xuất Video"""
        bridge_file = get_bridge_blueprint_file()
        bridge_dir = os.path.dirname(os.path.abspath(bridge_file))
        if os.path.exists(bridge_dir):
            try:
                self.bridge_watcher.addPath(bridge_dir)
                if os.path.exists(bridge_file):
                    self.bridge_watcher.addPath(bridge_file)
                self.bridge_watcher.fileChanged.connect(self._on_bridge_file_changed)
                self.bridge_watcher.directoryChanged.connect(self._on_bridge_file_changed)
            except Exception as e:
                print(f"[BridgeWatcher] Lỗi gắn watcher: {e}")
        self._load_initial_bridge()

    def _on_bridge_file_changed(self, path=""):
        self._load_initial_bridge(notify=True)

    def _load_initial_bridge(self, notify=False):
        bp = load_bridge_blueprint()
        if bp and "parts" in bp and bp["parts"]:
            self.loaded_blueprint = bp
            tot_parts = len(bp["parts"])
            st_title = bp.get("story_title", "")
            first_p = bp["parts"][0]
            info_str = f"✓ Kế Hoạch: {tot_parts} phần • '{st_title}' (P1: {first_p.get('duration_formatted', '')})"
            self.lbl_blueprint_info.setText(info_str)
            self.lbl_blueprint_info.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold; background: #0f1015; padding: 6px; border-radius: 4px;")

            if notify:
                QMessageBox.information(
                    self, "Nhận Kế Hoạch Mới",
                    f"🔔 Đã nhận Kế Hoạch Ảo mới từ Tool Xuất Video!\n\n"
                    f"• Truyện: {st_title}\n"
                    f"• Tổng số phần: {tot_parts} phần\n"
                    f"• Thời lượng P1: {first_p.get('duration_formatted', '')}\n\n"
                    f"Bạn có thể nạp video gameplay để cắt các đoạn tương ứng ngay bây giờ."
                )

    def _setup_default_gameplay_project(self, template_id="gameplay_dual_bars"):
        """Khởi tạo dự án chế độ Gameplay với Template 2 thanh màu 1/9 tràn viền theo độ phân giải"""
        res_key = self.combo_res_main.currentData() or "1080P"
        dur = RESOLUTION_RULES.get(res_key, RESOLUTION_RULES["1080P"])["duration"]

        self.gameplay_project.duration = max(10.0, dur)
        self.gameplay_project.brightness = 0
        self.gameplay_project.exposure = 0
        self.gameplay_project.highlights = 0
        self.gameplay_project.contrast = 0
        self.gameplay_project.template_id = template_id

        w = self.gameplay_project.width
        h = self.gameplay_project.height
        theme_color = self.gameplay_project.extracted_theme_color or "#38bdf8"
        bar_w = int(w / 9)

        title_text = self.gameplay_project.clean_story_title or "TÊN TRUYỆN AUDIO"
        if self.loaded_blueprint and "story_title" in self.loaded_blueprint and self.loaded_blueprint["story_title"]:
            title_text = self.loaded_blueprint["story_title"]

        if template_id == "gameplay_dual_bars":
            bar_left = ShapeClip(
                id="bar_left",
                name="Thanh Viền Trái",
                x=0,
                y=0,
                width=bar_w,
                height=h,
                color="#0d0e12",
                opacity=0.92
            )
            bar_right = ShapeClip(
                id="bar_right",
                name="Thanh Viền Phải",
                x=w - bar_w,
                y=0,
                width=bar_w,
                height=h,
                color="#0d0e12",
                opacity=0.92
            )
            self.gameplay_project.shapes = [bar_left, bar_right]

            title_clip = TextClip(
                id="clip_story_title",
                text=title_text,
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=12,
                y=int(h * 0.40),
                font_family="Segoe UI",
                font_size=20,
                color="#ffffff",
                bold=True,
                max_width=bar_w - 24,
                alignment="center",
                stroke_enabled=True,
                stroke_color="#000000",
                stroke_width=2
            )

            part_clip = TextClip(
                id="clip_part",
                text="Phần 1",
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=w - bar_w + 12,
                y=int(h * 0.42),
                font_family="Allura" if "Allura" in QFontDatabase.families() else "Segoe UI",
                font_size=38,
                color=theme_color,
                max_width=bar_w - 24,
                alignment="center",
                stroke_enabled=True,
                stroke_color="#000000",
                stroke_width=3
            )

            wm_clip = TextClip(
                id="clip_watermark",
                text=CHANNEL_WATERMARK_DEFAULT,
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=w - bar_w + 12,
                y=int(h * 0.92),
                font_family="Calibri" if "Calibri" in QFontDatabase.families() else "Segoe UI",
                font_size=13,
                color="#ffffff",
                opacity=0.6,
                max_width=bar_w - 24,
                alignment="center"
            )

            self.gameplay_project.text_clips = [title_clip, part_clip, wm_clip]

        elif template_id == "gameplay_side_stack":
            bar_main = ShapeClip(
                id="bar_main",
                name="Cột Chính Trái",
                x=0,
                y=0,
                width=bar_w,
                height=h,
                color="#121217",
                opacity=0.95
            )
            bar_accent = ShapeClip(
                id="bar_accent",
                name="Cột Phụ Theme",
                x=bar_w,
                y=0,
                width=bar_w,
                height=h,
                color=theme_color,
                opacity=0.30
            )
            self.gameplay_project.shapes = [bar_main, bar_accent]

            title_clip = TextClip(
                id="clip_story_title",
                text=title_text,
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=12,
                y=int(h * 0.38),
                font_family="Segoe UI",
                font_size=20,
                color="#f8fafc",
                bold=True,
                max_width=bar_w - 24,
                alignment="center"
            )

            part_clip = TextClip(
                id="clip_part",
                text="Phần 1",
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=bar_w + 12,
                y=int(h * 0.44),
                font_family="Segoe UI",
                font_size=28,
                color="#ffffff",
                bold=True,
                max_width=bar_w - 24,
                alignment="center"
            )

            wm_clip = TextClip(
                id="clip_watermark",
                text=CHANNEL_WATERMARK_DEFAULT,
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=12,
                y=int(h * 0.92),
                font_family="Calibri" if "Calibri" in QFontDatabase.families() else "Segoe UI",
                font_size=13,
                color="#ffffff",
                opacity=0.6,
                max_width=bar_w - 24,
                alignment="center"
            )

            self.gameplay_project.text_clips = [title_clip, part_clip, wm_clip]

        elif template_id == "gameplay_horizontal_dual":
            # Mẫu 3 (Ngang): 2 Thanh Ngang Tràn Viền (Trên - Dưới)
            bar_h = int(h / 9)  # 1/9 chiều cao màn hình (120px trên 1080P)
            bar_top = ShapeClip(
                id="bar_top",
                name="Thanh Ngang Đỉnh",
                x=0,
                y=0,
                width=w,
                height=bar_h,
                color="#0d0e12",
                opacity=0.92
            )
            bar_line_top = ShapeClip(
                id="bar_line_top",
                name="Chỉ Màu Đỉnh",
                x=0,
                y=bar_h - 3,
                width=w,
                height=3,
                color=theme_color,
                opacity=0.85
            )
            bar_bottom = ShapeClip(
                id="bar_bottom",
                name="Thanh Ngang Đáy",
                x=0,
                y=h - bar_h,
                width=w,
                height=bar_h,
                color="#0d0e12",
                opacity=0.92
            )
            bar_line_bottom = ShapeClip(
                id="bar_line_bottom",
                name="Chỉ Màu Đáy",
                x=0,
                y=h - bar_h,
                width=w,
                height=3,
                color=theme_color,
                opacity=0.85
            )
            self.gameplay_project.shapes = [bar_top, bar_line_top, bar_bottom, bar_line_bottom]

            # Text Tên truyện nằm ngang trải rộng trên thanh đỉnh
            title_clip = TextClip(
                id="clip_story_title",
                text=title_text,
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=40,
                y=int(bar_h * 0.18),
                font_family="Segoe UI",
                font_size=max(20, int(bar_h * 0.32)),
                color="#ffffff",
                bold=True,
                max_width=w - 80,
                alignment="center",
                stroke_enabled=True,
                stroke_color="#000000",
                stroke_width=2
            )

            # Text Số phần nằm ngang trên thanh đáy
            part_clip = TextClip(
                id="clip_part",
                text="Phần 1",
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=60,
                y=h - bar_h + int(bar_h * 0.14),
                font_family="Allura" if "Allura" in QFontDatabase.families() else "Segoe UI",
                font_size=max(24, int(bar_h * 0.40)),
                color=theme_color,
                bold=True,
                alignment="left",
                stroke_enabled=True,
                stroke_color="#000000",
                stroke_width=3
            )

            # Watermark nằm góc phải thanh đáy
            wm_clip = TextClip(
                id="clip_watermark",
                text=CHANNEL_WATERMARK_DEFAULT,
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=w - 260,
                y=h - bar_h + int(bar_h * 0.34),
                font_family="Calibri" if "Calibri" in QFontDatabase.families() else "Segoe UI",
                font_size=14,
                color="#ffffff",
                opacity=0.6,
                alignment="right"
            )

            self.gameplay_project.text_clips = [title_clip, part_clip, wm_clip]

        elif template_id == "gameplay_horizontal_bottom":
            # Mẫu 4 (Ngang): Dải Ngang Đáy Tràn Viền (Chân Trang)
            bar_h_thick = int(h / 8)  # ~135px trên 1080P
            bar_bottom = ShapeClip(
                id="bar_bottom",
                name="Dải Chân Trang Đáy",
                x=0,
                y=h - bar_h_thick,
                width=w,
                height=bar_h_thick,
                color="#0f1117",
                opacity=0.94
            )
            bar_accent = ShapeClip(
                id="bar_accent",
                name="Chỉ Màu Theme Đáy",
                x=0,
                y=h - bar_h_thick,
                width=w,
                height=4,
                color=theme_color,
                opacity=0.85
            )
            self.gameplay_project.shapes = [bar_bottom, bar_accent]

            title_clip = TextClip(
                id="clip_story_title",
                text=title_text,
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=50,
                y=h - bar_h_thick + int(bar_h_thick * 0.22),
                font_family="Segoe UI",
                font_size=28,
                color="#ffffff",
                bold=True,
                max_width=int(w * 0.60),
                alignment="left",
                stroke_enabled=True,
                stroke_color="#000000",
                stroke_width=2
            )

            part_clip = TextClip(
                id="clip_part",
                text="Phần 1",
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=int(w * 0.66),
                y=h - bar_h_thick + int(bar_h_thick * 0.16),
                font_family="Allura" if "Allura" in QFontDatabase.families() else "Segoe UI",
                font_size=38,
                color=theme_color,
                bold=True,
                alignment="center",
                stroke_enabled=True,
                stroke_color="#000000",
                stroke_width=3
            )

            wm_clip = TextClip(
                id="clip_watermark",
                text=CHANNEL_WATERMARK_DEFAULT,
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=w - 220,
                y=h - bar_h_thick + int(bar_h_thick * 0.35),
                font_family="Calibri" if "Calibri" in QFontDatabase.families() else "Segoe UI",
                font_size=13,
                color="#ffffff",
                opacity=0.6,
                alignment="right"
            )

            self.gameplay_project.text_clips = [title_clip, part_clip, wm_clip]

        elif template_id == "gameplay_horizontal_top":
            # Mẫu 5 (Ngang): Dải Ngang Đỉnh Tràn Viền (Đầu Trang)
            bar_h_thick = int(h / 8)  # ~135px trên 1080P
            bar_top = ShapeClip(
                id="bar_top",
                name="Dải Đầu Trang Đỉnh",
                x=0,
                y=0,
                width=w,
                height=bar_h_thick,
                color="#0f1117",
                opacity=0.94
            )
            bar_accent = ShapeClip(
                id="bar_accent",
                name="Chỉ Màu Theme Đỉnh",
                x=0,
                y=bar_h_thick - 4,
                width=w,
                height=4,
                color=theme_color,
                opacity=0.85
            )
            self.gameplay_project.shapes = [bar_top, bar_accent]

            title_clip = TextClip(
                id="clip_story_title",
                text=title_text,
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=50,
                y=int(bar_h_thick * 0.22),
                font_family="Segoe UI",
                font_size=28,
                color="#ffffff",
                bold=True,
                max_width=int(w * 0.60),
                alignment="left",
                stroke_enabled=True,
                stroke_color="#000000",
                stroke_width=2
            )

            part_clip = TextClip(
                id="clip_part",
                text="Phần 1",
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=int(w * 0.66),
                y=int(bar_h_thick * 0.16),
                font_family="Allura" if "Allura" in QFontDatabase.families() else "Segoe UI",
                font_size=38,
                color=theme_color,
                bold=True,
                alignment="center",
                stroke_enabled=True,
                stroke_color="#000000",
                stroke_width=3
            )

            wm_clip = TextClip(
                id="clip_watermark",
                text=CHANNEL_WATERMARK_DEFAULT,
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=w - 220,
                y=int(bar_h_thick * 0.35),
                font_family="Calibri" if "Calibri" in QFontDatabase.families() else "Segoe UI",
                font_size=13,
                color="#ffffff",
                opacity=0.6,
                alignment="right"
            )

            self.gameplay_project.text_clips = [title_clip, part_clip, wm_clip]
        else:
            self.gameplay_project.shapes = []
            part_clip = TextClip(
                id="clip_part",
                text="Phần 1",
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=int(w * 0.22),
                y=int(h * 0.44),
                font_family="Allura" if "Allura" in QFontDatabase.families() else "Segoe UI",
                font_size=40,
                color=theme_color,
                alignment="center"
            )
            wm_clip = TextClip(
                id="clip_watermark",
                text=CHANNEL_WATERMARK_DEFAULT,
                start_time=0.0,
                end_time=self.gameplay_project.duration,
                x=int(w * 0.90),
                y=int(h * 0.055),
                font_family="Calibri" if "Calibri" in QFontDatabase.families() else "Segoe UI",
                font_size=14,
                color="#ffffff",
                opacity=0.45,
                alignment="center"
            )
            self.gameplay_project.text_clips = [part_clip, wm_clip]

    def _apply_gameplay_template(self, template_id: str):
        if self.current_mode != "gameplay":
            self._switch_mode_execute("gameplay")
            self.btn_mode_gameplay.setChecked(True)
        self._setup_default_gameplay_project(template_id)
        self.canvas.invalidate_bg_cache()
        self.canvas.invalidate_text_cache()
        self._sync_all_views()

    def _update_gameplay_label_info(self):
        if not hasattr(self, 'lbl_gameplay_file_info'):
            return
        src = getattr(self.gameplay_project, 'gameplay_source_path', '')
        if not src or not os.path.exists(src):
            self.lbl_gameplay_file_info.setText("Chưa chọn video game")
            self.lbl_gameplay_file_info.setStyleSheet("color: #94a3b8; font-size: 11px;")
            return

        dur = getattr(self.gameplay_project, 'gameplay_total_dur', 0.0)
        h_gp, m_gp = int(dur // 3600), int((dur % 3600) // 60)
        fn_short = os.path.basename(src)
        if len(fn_short) > 28:
            fn_short = fn_short[:25] + "..."

        res_key = self.combo_res_main.currentData() or "1080P"
        r_info = RESOLUTION_RULES.get(res_key, RESOLUTION_RULES["1080P"])
        seg_dur = r_info.get("duration", 120.0)
        num_slices = max(1, math.ceil(dur / max(1.0, seg_dur)))

        self.lbl_gameplay_file_info.setText(
            f"✓ {fn_short} ({h_gp}h{m_gp:02d}p)\n"
            f"• Tự động chia thành {num_slices} đoạn ({r_info['duration_label']}/đoạn)\n"
            f"• File xuất: 1,1.mp4 ➜ 1,{num_slices}.mp4"
        )
        self.lbl_gameplay_file_info.setStyleSheet("color: #34d399; font-size: 11px; font-weight: bold;")

    def _pick_gameplay_video(self):
        f, _ = QFileDialog.getOpenFileName(
            self, "Chọn Video Gameplay Gốc Thời Lượng Dài",
            "", "Video Files (*.mp4 *.mkv *.mov *.ts *.webm *.avi)"
        )
        if not f:
            return

        self.gameplay_project.gameplay_source_path = f
        self.gameplay_project.bg_path = f
        self.gameplay_project.media_type = "video"

        cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", f]
        dur = 0.0
        try:
            dur = float(subprocess.check_output(cmd, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0).decode('utf-8').strip())
        except Exception:
            dur = 0.0

        self.gameplay_project.gameplay_total_dur = dur
        self._update_gameplay_label_info()

        self.canvas.reload_background()
        self.canvas.invalidate_bg_cache()
        self._sync_all_views()

    # =================================================================
    # HỆ THỐNG ÁP DỤNG CÀI ĐẶT SẴN (CAPCUT PRESETS)
    # =================================================================

    def _apply_preset_intro(self):
        self._setup_default_intro_project()
        if self.current_mode == "intro":
            self.canvas.invalidate_bg_cache()
            self.canvas.invalidate_text_cache()
            self._sync_all_views()
            self._select_clip_by_id("clip_intro_warning")
        else:
            QMessageBox.information(self, "Cài Đặt Sẵn", "Đã áp dụng mẫu Cảnh Báo Intro (cỡ chữ 14 chuẩn CapCut) vào dữ liệu chế độ Intro!")

    def _apply_preset_part(self):
        p = self.project
        part_clip = next((c for c in p.text_clips if "phần" in c.text.lower() or c.id == "clip_part"), None)
        if not part_clip:
            part_clip = TextClip(
                id=f"clip_part_{int(time.time())}",
                text="Phần 1",
                start_time=0.0,
                end_time=p.duration
            )
            p.text_clips.append(part_clip)

        part_clip.start_time = 0.0
        part_clip.end_time = p.duration
        part_clip.font_family = "Allura" if "Allura" in QFontDatabase.families() else "Segoe UI"
        part_clip.font_size = 40
        part_clip.color = p.extracted_theme_color or "#2b4c7e"
        part_clip.bold = False
        part_clip.italic = False
        part_clip.alignment = "center"
        part_clip.x = int(p.width * 0.22)
        part_clip.y = int(p.height * 0.44)
        part_clip.stroke_enabled = True
        part_clip.stroke_color = "#000000"
        part_clip.stroke_width = 3
        part_clip.shadow_enabled = True
        part_clip.shadow_color = "#000000"
        part_clip.shadow_blur = 8
        part_clip.bg_box_enabled = False

        self.canvas.invalidate_text_cache(part_clip.id)
        self.canvas.clamp_clip_to_video_bounds(part_clip)
        self._sync_all_views()
        self._select_clip_by_id(part_clip.id)

    def _apply_preset_watermark(self):
        p = self.project
        wm_clip = next((c for c in p.text_clips if c.id == "clip_watermark" or c.text == CHANNEL_WATERMARK_DEFAULT), None)
        if not wm_clip:
            wm_clip = TextClip(
                id="clip_watermark",
                text=CHANNEL_WATERMARK_DEFAULT,
                start_time=0.0,
                end_time=p.duration
            )
            p.text_clips.append(wm_clip)

        wm_clip.start_time = 0.0
        wm_clip.end_time = p.duration
        wm_clip.font_family = "Calibri" if "Calibri" in QFontDatabase.families() else "Segoe UI"
        wm_clip.font_size = 14
        wm_clip.color = "#ffffff"
        wm_clip.opacity = 0.45
        wm_clip.alignment = "center"
        wm_clip.stroke_enabled = False
        wm_clip.shadow_enabled = True
        wm_clip.shadow_color = "#000000"
        wm_clip.shadow_blur = 4

        if self.current_mode == "intro":
            wm_clip.x = int((p.width - 80 * (p.width / 1920.0)) // 2)
            wm_clip.y = int(p.height * 0.915)
        else:
            wm_clip.x = int(p.width * 0.90)
            wm_clip.y = int(p.height * 0.055)

        self.canvas.invalidate_text_cache(wm_clip.id)
        self.canvas.clamp_clip_to_video_bounds(wm_clip)
        self._sync_all_views()
        self._select_clip_by_id(wm_clip.id)

    def _save_custom_preset(self):
        clip = self.inspector.active_clip
        if not clip:
            QMessageBox.warning(self, "Lưu Mẫu", "Vui lòng bấm chọn một lớp chữ trên màn hình trước khi lưu mẫu!")
            return

        settings = QSettings("AudioYT", "VideoBgEditor")
        custom_data = {
            "font_family": clip.font_family,
            "font_size": clip.font_size,
            "color": clip.color,
            "bold": clip.bold,
            "italic": clip.italic,
            "stroke_enabled": clip.stroke_enabled,
            "stroke_color": clip.stroke_color,
            "stroke_width": clip.stroke_width,
            "shadow_enabled": clip.shadow_enabled,
            "shadow_color": clip.shadow_color,
            "shadow_blur": clip.shadow_blur,
            "opacity": clip.opacity,
            "alignment": clip.alignment
        }
        settings.setValue("user_custom_preset", json.dumps(custom_data))
        QMessageBox.information(self, "Lưu Mẫu Thành Công", f"Đã lưu kiểu dáng của chữ '{clip.text[:20]}' làm Mẫu Cài Đặt Sẵn của bạn!")

    # =================================================================
    # QSETTINGS & TÌM KIẾM TRUYỆN
    # =================================================================

    def _get_config_path(self) -> str:
        """Đường dẫn tệp cấu hình JSON cố định trong thư mục caidataudio"""
        base_dir = os.path.dirname(os.path.abspath(__file__))
        cai_dir = os.path.join(base_dir, "caidataudio")
        os.makedirs(cai_dir, exist_ok=True)
        return os.path.join(cai_dir, "config_videobg_editor.json")

    def _save_settings_debounced(self):
        """Tự động lưu cấu hình với độ trễ 300ms tránh nghẽn I/O khi kéo thanh trượt"""
        if hasattr(self, '_save_debounce_timer'):
            self._save_debounce_timer.start(300)

    def _save_settings(self):
        """Lưu toàn bộ thông số đã điều chỉnh (cỡ chữ, màu, kích thước, tọa độ, thông số xuất, v.v.) vào file JSON trong caidataudio"""
        cfg_path = self._get_config_path()
        try:
            existing_data = {}
            if os.path.exists(cfg_path):
                try:
                    with open(cfg_path, "r", encoding="utf-8") as f:
                        existing_data = json.load(f)
                except Exception:
                    pass

            def serialize_clip(c: TextClip) -> dict:
                d = asdict(c)
                # Loại trừ các thuộc tính runtime không cần lưu tĩnh nếu có
                return d

            def serialize_adjustments(p: ProjectData) -> dict:
                return {
                    "brightness": p.brightness,
                    "exposure": p.exposure,
                    "contrast": p.contrast,
                    "highlights": p.highlights,
                    "saturation": p.saturation,
                    "blur": p.blur
                }

            # 1. Thu thập dữ liệu Intro (Cảnh báo, Watermark, chữ thêm mới & phơi sáng/vùng sáng)
            intro_clips = [serialize_clip(c) for c in self.intro_project.text_clips]
            intro_adj = serialize_adjustments(self.intro_project)

            # 2. Thu thập dữ liệu Video Nền (Phần X, Watermark, chữ thêm mới & phơi sáng/vùng sáng)
            bg_clips = [serialize_clip(c) for c in self.bg_project.text_clips]
            bg_adj = serialize_adjustments(self.bg_project)

            # 3. Thu thập thông số xuất (Export Settings)
            export_intro_cfg = getattr(self, 'saved_export_intro_settings', {})
            if not export_intro_cfg:
                export_intro_cfg = {
                    "encoder": detect_gpu_encoder(),
                    "bitrate_preset": "Khuyến nghị (Recommended)",
                    "bitrate_kbps": 3800,
                    "fps": 24
                }

            export_bg_cfg = getattr(self, 'saved_export_bg_settings', {})
            if not export_bg_cfg:
                export_bg_cfg = {
                    "encoder": detect_gpu_encoder(),
                    "bitrate_preset": "Khuyến nghị (Recommended)",
                    "bitrate_kbps": 2200,
                    "from_part": 1,
                    "to_part": 10,
                    "chk_last_final": True,
                    "fps": 24
                }

            cur_master = self.master_dir_input.text().strip()
            cur_res = self.combo_res_main.currentData() or "1080P"

            data = {
                "root_stories_dir": cur_master or existing_data.get("root_stories_dir", ""),
                "resolution": cur_res,
                "mode": "intro",
                "intro_settings": {
                    "adjustments": intro_adj,
                    "clips": intro_clips
                },
                "bg_settings": {
                    "adjustments": bg_adj,
                    "clips": bg_clips
                },
                "export_intro_settings": export_intro_cfg,
                "export_bg_settings": export_bg_cfg
            }

            with open(cfg_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            # Đồng thời sao lưu vào QSettings cho tương thích hệ thống
            settings = QSettings("AudioYT", "VideoBgEditor")
            settings.setValue("last_master_dir", cur_master)
            settings.setValue("last_resolution", cur_res)
        except Exception as e:
            print(f"[Config] Lỗi lưu cấu hình vào {cfg_path}: {e}")

    def _restore_settings(self):
        """Khôi phục chính xác toàn bộ cấu hình từ file JSON trong caidataudio"""
        cfg_path = self._get_config_path()
        cfg_data = {}
        if os.path.exists(cfg_path):
            try:
                with open(cfg_path, "r", encoding="utf-8") as f:
                    cfg_data = json.load(f)
            except Exception as e:
                print(f"[Config] Lỗi đọc cấu hình từ {cfg_path}: {e}")

        # 1. Thư mục tổng (Master Directory)
        master_dir = cfg_data.get("root_stories_dir", "")
        if not master_dir or not os.path.exists(master_dir):
            settings = QSettings("AudioYT", "VideoBgEditor")
            master_dir = settings.value("last_master_dir", "")
        if not master_dir or not os.path.exists(master_dir):
            fallback_settings = QSettings("AudioYT", "RenderUI")
            master_dir = fallback_settings.value("last_master_dir", "")
        if not master_dir or not os.path.exists(master_dir):
            if os.path.exists(r"E:\dulieu edit\audioYT\Audioxuatkichban"):
                master_dir = r"E:\dulieu edit\audioYT\Audioxuatkichban"

        if master_dir and os.path.exists(master_dir):
            self.master_dir_input.setText(master_dir)
            self.load_subfolders()

        # 2. Độ phân giải (Resolution)
        saved_res = cfg_data.get("resolution", "")
        if not saved_res:
            settings = QSettings("AudioYT", "VideoBgEditor")
            saved_res = settings.value("last_resolution", "1080P")
        if saved_res in RESOLUTION_RULES:
            idx = self.combo_res_main.findData(saved_res)
            if idx >= 0:
                self.combo_res_main.blockSignals(True)
                self.combo_res_main.setCurrentIndex(idx)
                self.combo_res_main.blockSignals(False)
                r_info = RESOLUTION_RULES[saved_res]
                for p in (self.intro_project, self.bg_project):
                    p.width = r_info["width"]
                    p.height = r_info["height"]
                self.bg_project.duration = r_info["duration"]

        def deserialize_clip(d: dict, dur: float) -> TextClip:
            valid_fields = set(TextClip.__dataclass_fields__.keys())
            filtered = {k: v for k, v in d.items() if k in valid_fields}
            filtered["start_time"] = 0.0
            filtered["end_time"] = dur
            return TextClip(**filtered)

        # 3. Phục hồi cài đặt Intro (Clips & Điều chỉnh màu/sáng)
        intro_sec = cfg_data.get("intro_settings", {})
        if "adjustments" in intro_sec and isinstance(intro_sec["adjustments"], dict):
            adj = intro_sec["adjustments"]
            self.intro_project.brightness = adj.get("brightness", 0)
            self.intro_project.exposure = adj.get("exposure", -50)
            self.intro_project.contrast = adj.get("contrast", 0)
            self.intro_project.highlights = adj.get("highlights", -50)
            self.intro_project.saturation = adj.get("saturation", 0)
            self.intro_project.blur = adj.get("blur", 0)

        if "clips" in intro_sec and isinstance(intro_sec["clips"], list) and len(intro_sec["clips"]) > 0:
            loaded_intro_clips = [deserialize_clip(c, 10.0) for c in intro_sec["clips"]]
            self.intro_project.text_clips = loaded_intro_clips

        # 4. Phục hồi cài đặt Video Nền (Clips & Điều chỉnh màu/sáng)
        bg_sec = cfg_data.get("bg_settings", {})
        if "adjustments" in bg_sec and isinstance(bg_sec["adjustments"], dict):
            adj = bg_sec["adjustments"]
            self.bg_project.brightness = adj.get("brightness", 0)
            self.bg_project.exposure = adj.get("exposure", 0)
            self.bg_project.contrast = adj.get("contrast", 0)
            self.bg_project.highlights = adj.get("highlights", 0)
            self.bg_project.saturation = adj.get("saturation", 0)
            self.bg_project.blur = adj.get("blur", 0)

        if "clips" in bg_sec and isinstance(bg_sec["clips"], list) and len(bg_sec["clips"]) > 0:
            loaded_bg_clips = [deserialize_clip(c, self.bg_project.duration) for c in bg_sec["clips"]]
            self.bg_project.text_clips = loaded_bg_clips

        # 5. Phục hồi thông số xuất (Export Settings)
        det_gpu = detect_gpu_encoder()
        self.saved_export_intro_settings = cfg_data.get("export_intro_settings", {
            "encoder": det_gpu,
            "bitrate_preset": "Khuyến nghị (Recommended)",
            "bitrate_kbps": 3800,
            "fps": 24
        })
        self.saved_export_bg_settings = cfg_data.get("export_bg_settings", {
            "encoder": det_gpu,
            "bitrate_preset": "Khuyến nghị (Recommended)",
            "bitrate_kbps": 2200,
            "from_part": 1,
            "to_part": 10,
            "chk_last_final": True,
            "fps": 24
        })

        # 6. Chế độ (Mode): Mặc định luôn luôn mở Chế độ Video Intro (10s) mỗi lần khởi động
        self.btn_mode_intro.blockSignals(True)
        self.btn_mode_intro.setChecked(True)
        self.btn_mode_intro.blockSignals(False)
        self.btn_mode_bg.blockSignals(True)
        self.btn_mode_bg.setChecked(False)
        self.btn_mode_bg.blockSignals(False)
        self._switch_mode_execute("intro")

    def closeEvent(self, event):
        """Tự động lưu toàn bộ cài đặt trước khi đóng ứng dụng"""
        self._save_settings()
        self.shutdown()
        super().closeEvent(event)

    def _browse_master_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn Thư Mục Gốc Chứa Các Truyện", self.master_dir_input.text())
        if d:
            self.master_dir_input.setText(d)
            self.load_subfolders()

    def _on_master_dir_changed(self, text):
        pass

    def load_subfolders(self):
        path = self.master_dir_input.text().strip()
        if not path or not os.path.exists(path) or getattr(self, '_is_loading_folders', False):
            return

        self._is_loading_folders = True
        self.combo_stories.blockSignals(True)
        self.combo_stories.clear()
        self._all_subfolders = []
        try:
            dirs = []
            with os.scandir(path) as it:
                for entry in it:
                    if entry.is_dir() and not entry.name.startswith('.'):
                        try:
                            dirs.append((entry.name, entry.stat().st_mtime))
                        except Exception:
                            dirs.append((entry.name, 0))
            dirs.sort(key=lambda x: x[1], reverse=True)
            self._all_subfolders = [d[0] for d in dirs]
            self.combo_stories.addItems(self._all_subfolders)
        except Exception as e:
            print(f"[Editor] Lỗi quét thư mục: {e}")

        self.combo_stories.setCurrentIndex(-1)
        if self.combo_stories.lineEdit():
            self.combo_stories.lineEdit().clear()
            self.combo_stories.lineEdit().setPlaceholderText("Nhập tên truyện để tìm (Click vào tự động chọn/xóa nhanh)...")
        self.combo_stories.blockSignals(False)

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

    def _on_story_selected_by_text(self, text: str):
        raw_text = text.strip() if text else ""
        clean_text = re.sub(r'[\\/:*?"<>|\r\n\t]', '', raw_text).strip()
        clean_text = re.sub(r'\s+', ' ', clean_text)
        if not raw_text and not clean_text:
            return

        master_dir = self.master_dir_input.text().strip()
        story_dir = ""
        matched_text = ""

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

        if not story_dir and hasattr(self, '_all_subfolders') and self._all_subfolders and master_dir:
            match = next((f for f in self._all_subfolders if (clean_text and f.lower() == clean_text.lower()) or f.lower() == raw_text.lower()), None)
            if not match and clean_text:
                match = next((f for f in self._all_subfolders if clean_text.lower() in f.lower()), None)
            if not match and raw_text:
                match = next((f for f in self._all_subfolders if raw_text.lower() in f.lower()), None)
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
            idx = self.combo_stories.findText(matched_text)
            if idx >= 0:
                self.combo_stories.setCurrentIndex(idx)
            if self.combo_stories.lineEdit():
                self.combo_stories.lineEdit().setText(matched_text)
            self.combo_stories.blockSignals(False)

            self._load_story_folder(matched_text, story_dir)

    def _on_story_activated(self, index: int):
        if index < 0 or index >= self.combo_stories.count():
            return
        text = self.combo_stories.itemText(index)
        self._on_story_selected_by_text(text)

    def _on_combo_enter(self):
        if not hasattr(self, 'combo_stories') or not self.combo_stories.lineEdit():
            return
        text = self.combo_stories.lineEdit().text()
        clean = re.sub(r'[\\/:*?"<>|\r\n\t]', '', text).strip()
        if not clean:
            return
        self._on_story_selected_by_text(clean)

    def check_story_bg(self):
        """Quét và kiểm tra lại video nền / ảnh nền trong thư mục 'dulieuedit' của truyện đang chọn"""
        target_dir = getattr(self, 'story_dir', '')
        if not target_dir or not os.path.exists(target_dir):
            txt = self.combo_stories.currentText().strip() if hasattr(self, 'combo_stories') else ""
            if not txt and hasattr(self, 'combo_stories') and self.combo_stories.lineEdit():
                txt = self.combo_stories.lineEdit().text().strip()

            if txt:
                clean = re.sub(r'[\\/:*?"<>|\r\n\t]', '', txt).strip()
                master_dir = self.master_dir_input.text().strip() if hasattr(self, 'master_dir_input') else ""
                if master_dir and os.path.isdir(master_dir):
                    cand = os.path.normpath(os.path.join(master_dir, clean))
                    if os.path.isdir(cand):
                        target_dir = cand
                    elif hasattr(self, '_all_subfolders') and self._all_subfolders:
                        match = next((f for f in self._all_subfolders if (clean and f.lower() == clean.lower()) or clean.lower() in f.lower() or f.lower() in clean.lower()), None)
                        if match:
                            cand2 = os.path.normpath(os.path.join(master_dir, match))
                            if os.path.isdir(cand2):
                                target_dir = cand2

        if not target_dir or not os.path.exists(target_dir):
            tip_msg = "⚠️ Chưa chọn truyện! Vui lòng chọn một truyện trước khi kiểm tra nền."
            if hasattr(self, 'btn_check_bg') and self.btn_check_bg.isVisible():
                QToolTip.showText(self.btn_check_bg.mapToGlobal(QPoint(0, self.btn_check_bg.height())), tip_msg, self.btn_check_bg)
            return

        folder_name = os.path.basename(target_dir)
        self._load_story_folder(folder_name, target_dir)

        bg_path = getattr(self.project, 'bg_path', '')
        dulieu_dir = os.path.join(target_dir, "dulieuedit")

        if bg_path and os.path.exists(bg_path):
            file_name = os.path.basename(bg_path)
            ext = os.path.splitext(file_name)[1].lower()
            kind = "Video nền" if ext in ('.mp4', '.mkv', '.mov', '.ts', '.webm') else "Ảnh nền"
            theme_col = getattr(self.project, 'extracted_theme_color', '#ffffff')
            tip_msg = (
                f"✅ Đã quét lại nền thành công!\n"
                f"• Loại file: {kind}\n"
                f"• Tên file: {file_name}\n"
                f"• Màu chủ đạo: {theme_col}\n"
                f"👉 Đã cập nhật khung hình xem trước!"
            )
        else:
            tip_msg = (
                f"⚠️ Thư mục 'dulieuedit' vẫn chưa có video hoặc ảnh nền!\n"
                f"👉 Đường dẫn: {dulieu_dir}\n"
                f"💡 Hãy chép video (.mp4, .mkv) hoặc ảnh (.jpg, .png) vào thư mục trên rồi bấm lại nút này."
            )

        if hasattr(self, 'btn_check_bg') and self.btn_check_bg.isVisible():
            QToolTip.showText(self.btn_check_bg.mapToGlobal(QPoint(0, self.btn_check_bg.height())), tip_msg, self.btn_check_bg)

    def _has_valid_data(self) -> bool:
        """Kiểm tra xem dự án hiện tại đã có file video/ảnh nền hợp lệ trong dulieuedit hay chưa."""
        return bool(self.project and self.project.bg_path and os.path.exists(self.project.bg_path))

    def _update_edit_state(self):
        """Làm xám toàn bộ các nút chức năng liên quan đến edit và xuất nếu chưa có dữ liệu."""
        has_data = self._has_valid_data()

        # 1. Nút Xuất Video (FFmpeg)
        self.btn_export.setEnabled(has_data)
        if has_data:
            if self.current_mode == "intro":
                self.btn_export.setStyleSheet("background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #059669, stop:1 #10b981); color: #ffffff; font-weight: bold; padding: 6px 18px; border-radius: 6px;")
            else:
                self.btn_export.setStyleSheet("background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #d97706, stop:1 #f59e0b); color: #ffffff; font-weight: bold; padding: 6px 18px; border-radius: 6px;")
            self.btn_export.setToolTip("Mở hộp thoại kết xuất video bằng FFmpeg")
        else:
            self.btn_export.setStyleSheet("background: #272733; color: #52525b; font-weight: bold; padding: 6px 18px; border-radius: 6px; border: 1px solid #3f3f46;")
            self.btn_export.setToolTip("⚠️ Chưa có dữ liệu video/ảnh nền trong dulieuedit. Vui lòng chọn truyện hợp lệ trước khi xuất!")

        # 2. Khóa/Mở các nút Mẫu Cài Đặt Sẵn (Presets bên trái)
        for btn in (getattr(self, 'btn_pre_intro', None),
                    getattr(self, 'btn_pre_part', None),
                    getattr(self, 'btn_pre_watermark', None),
                    getattr(self, 'btn_add_text', None),
                    getattr(self, 'btn_save_preset', None),
                    getattr(self, 'btn_reset_mode_text', None)):
            if btn is not None:
                btn.setEnabled(has_data)

        # 3. Khóa/Mở thanh điều khiển phát & Timeline
        if hasattr(self, 'btn_play'):
            self.btn_play.setEnabled(has_data)
            if not has_data:
                self.btn_play.setStyleSheet("background: #272733; color: #52525b; font-weight: bold; padding: 5px 22px; border-radius: 6px;")
            else:
                self.btn_play.setStyleSheet("background: #0284c7; color: #ffffff; font-weight: bold; padding: 5px 22px; border-radius: 6px;")

        if hasattr(self, 'timeline'):
            self.timeline.setEnabled(has_data)

        # 4. Khóa/Mở bảng Inspector chỉnh sửa (Cả tab Điều chỉnh nền và Văn bản)
        if hasattr(self, 'inspector'):
            self.inspector.setEnabled(has_data)

    def _clear_data_and_free_ram(self):
        """Xóa toàn bộ dữ liệu đang nạp trên giao diện, giải phóng bộ nhớ RAM và khóa các chức năng edit."""
        # 1. Dừng phát video preview nếu đang chạy
        if getattr(self, 'is_playing', False):
            self._toggle_play()

        # 2. Đóng video capture và dọn sạch toàn bộ cache khung hình & pixmap trên RAM
        if self.canvas.video_cap:
            try:
                self.canvas.video_cap.release()
            except Exception:
                pass
            self.canvas.video_cap = None

        self.canvas._cached_bg_pixmap = None
        self.canvas._cached_bg_raw_frame = None
        self.canvas._cached_bg_adjust_key = ""
        self.canvas._frame_cache.clear()
        self.canvas._text_caches.clear()
        self.canvas.video_orig_dur = 0.0
        self.canvas.video_last_frame_idx = -1
        self.canvas.selected_clip_id = None

        # 3. Đặt lại đường dẫn dữ liệu của các project
        for p in (self.intro_project, self.bg_project):
            p.bg_path = ""
            p.media_type = "none"
            p.story_folder = ""
            p.clean_story_title = ""
            p.videonen_folder = ""
            p.extracted_theme_color = ""

        # 4. Xóa lựa chọn trên combobox truyện
        self.combo_stories.blockSignals(True)
        self.combo_stories.setCurrentIndex(-1)
        if self.combo_stories.lineEdit():
            self.combo_stories.lineEdit().clear()
            self.combo_stories.lineEdit().setPlaceholderText("Nhập tên truyện để tìm...")
        self.combo_stories.blockSignals(False)

        # 5. Cập nhật nhãn trạng thái
        self.lbl_story_status.setText("Chưa chọn truyện (Bộ nhớ RAM đã được dọn sạch)")
        self.lbl_story_status.setStyleSheet("color: #71717a; font-size: 11px; font-weight: bold;")
        self.lbl_source_files.setText("📁 dulieuedit: (Đã dọn sạch khỏi RAM)")

        # 6. Ép bộ thu gom rác Garbage Collector thu hồi toàn bộ bộ nhớ RAM ngay lập tức
        import gc
        gc.collect()

        # 7. Đồng bộ các khung nhìn & làm xám các nút chức năng
        self._sync_all_views()
        self._update_edit_state()
        self.canvas.update()

        QMessageBox.information(
            self, "Đã Dọn Dẹp RAM",
            "Đã giải phóng toàn bộ video, ảnh nền và các vùng nhớ đệm (Cache) trên RAM thành công!\n"
            "Giao diện đã trở về trạng thái chờ nạp truyện mới."
        )

    def _load_story_folder(self, folder_name: str, story_path: str):
        if not folder_name or not os.path.exists(story_path):
            return
        self._save_settings()

        clean_title = clean_story_title(folder_name)
        is_completed = is_story_completed(folder_name)

        dulieu_dir = os.path.join(story_path, "dulieuedit")
        videonen_dir = os.path.join(story_path, "Videonen")
        os.makedirs(videonen_dir, exist_ok=True)

        video_file = ""
        image_file = ""
        if os.path.exists(dulieu_dir):
            try:
                for f in os.listdir(dulieu_dir):
                    ext = os.path.splitext(f)[1].lower()
                    fp = os.path.join(dulieu_dir, f)
                    if not video_file and ext in ('.mp4', '.mkv', '.mov', '.ts', '.webm'):
                        video_file = fp
                    if not image_file and ext in ('.jpg', '.jpeg', '.png', '.webp'):
                        image_file = fp
            except Exception: pass

        theme_col = extract_story_title_color(image_file or video_file)

        for p in (self.intro_project, self.bg_project, self.gameplay_project):
            p.story_folder = story_path
            p.clean_story_title = clean_title
            p.is_completed = is_completed
            p.videonen_folder = videonen_dir
            if p.mode != "gameplay" or not p.bg_path:
                p.bg_path = video_file or image_file or ""
            p.extracted_theme_color = theme_col

        for c in self.bg_project.text_clips:
            if "phần" in c.text.lower() or c.id == "clip_part":
                c.color = theme_col

        for c in self.gameplay_project.text_clips:
            if "phần" in c.text.lower() or c.id == "clip_part":
                c.color = theme_col
            elif c.id == "clip_story_title":
                c.text = clean_title

        self._enforce_full_duration_for_clips()

        status_col = "#34d399" if is_completed else "#f59e0b"
        status_tag = "[Hoàn Thành]" if is_completed else "[Đang Ra/Tạm Ngưng]"
        self.lbl_story_status.setText(
            f"Truyện: <b>{clean_title}</b> <span style='color: {status_col};'><b>{status_tag}</b></span> | Màu tên: <span style='color: {theme_col}; font-weight: bold;'>{theme_col}</span> | Nền: <b>{os.path.basename(self.project.bg_path) if self.project.bg_path else 'Không có'}</b>"
        )
        self.lbl_source_files.setText(
            f"📁 dulieuedit:\n- Video: {os.path.basename(video_file) if video_file else 'Không có'}\n- Ảnh: {os.path.basename(image_file) if image_file else 'Không có'}\n- Màu chủ đạo ảnh: {theme_col}"
        )

        self.canvas.reload_background()
        self.canvas.invalidate_bg_cache()
        self.canvas.invalidate_text_cache()
        self._sync_all_views()
        if self.project.text_clips:
            target_id = self.project.text_clips[0].id
            if self.current_mode == "bg":
                part_clip = next((c for c in self.project.text_clips if 'phần' in c.text.lower() or c.id == 'clip_part'), None)
                if part_clip:
                    target_id = part_clip.id
            self._select_clip_by_id(target_id)

        # Cập nhật trạng thái cho phép edit/xuất dựa trên sự tồn tại của dữ liệu
        self._update_edit_state()

    # =================================================================
    # TÁCH BIỆT 2 CHẾ ĐỘ & ĐỒNG BỘ ĐỘ PHÂN GIẢI / THỜI LƯỢNG
    # =================================================================

    def _confirm_switch_mode(self, new_mode: str):
        if new_mode == self.current_mode: return

        mode_names = {"intro": "Intro (10s)", "bg": "Video Nền Thường", "gameplay": "Nền Gameplay Dài"}
        mode_name_old = mode_names.get(self.current_mode, self.current_mode)
        mode_name_new = mode_names.get(new_mode, new_mode)

        res = QMessageBox.question(
            self, "Chuyển Đổi Chế Độ Dựng",
            f"Bạn có muốn chuyển từ <b>{mode_name_old}</b> sang <b>{mode_name_new}</b> không?\n"
            f"Dữ liệu timeline, thanh màu và lớp chữ của mỗi chế độ được lưu riêng biệt để tối ưu hiệu năng tốt nhất.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if res == QMessageBox.StandardButton.Yes:
            self._switch_mode_execute(new_mode)
        else:
            self.btn_mode_intro.blockSignals(True)
            self.btn_mode_bg.blockSignals(True)
            self.btn_mode_gameplay.blockSignals(True)
            if self.current_mode == "intro":
                self.btn_mode_intro.setChecked(True)
            elif self.current_mode == "bg":
                self.btn_mode_bg.setChecked(True)
            else:
                self.btn_mode_gameplay.setChecked(True)
            self.btn_mode_intro.blockSignals(False)
            self.btn_mode_bg.blockSignals(False)
            self.btn_mode_gameplay.blockSignals(False)

    def _update_left_panel_visibility(self, mode: str):
        """Tự động ẩn/hiện các khối chức năng và presets tương ứng theo từng chế độ dựng để giao diện tinh gọn, không rối mắt"""
        is_intro = (mode == "intro")
        is_bg = (mode == "bg")
        is_gameplay = (mode == "gameplay")

        if hasattr(self, 'grp_gameplay'):
            self.grp_gameplay.setVisible(is_gameplay)
        if hasattr(self, 'box_presets_intro'):
            self.box_presets_intro.setVisible(is_intro)
        if hasattr(self, 'box_presets_bg'):
            self.box_presets_bg.setVisible(is_bg)
        if hasattr(self, 'box_presets_gameplay'):
            self.box_presets_gameplay.setVisible(is_gameplay)

        if hasattr(self, 'grp_presets'):
            if is_intro:
                self.grp_presets.setTitle("⭐ MẪU INTRO (PRESETS)")
            elif is_bg:
                self.grp_presets.setTitle("⭐ MẪU VIDEO NỀN (PRESETS)")
            else:
                self.grp_presets.setTitle("🎮 MẪU NỀN GAMEPLAY (PRESETS)")

    def _switch_mode_execute(self, new_mode: str):
        self.current_mode = new_mode
        res_key = self.combo_res_main.currentData() or "1080P"
        r_info = RESOLUTION_RULES[res_key]

        self._enforce_full_duration_for_clips()

        if new_mode == "intro":
            self.project = self.intro_project
            self.project.width = r_info["width"]
            self.project.height = r_info["height"]
            self.lbl_mode_info.setText("🎬 Chế độ: INTRO (10 Giây Cố Định)")
            self.lbl_mode_info.setStyleSheet("background: #18181f; padding: 8px; border-radius: 6px; color: #34d399; font-weight: bold;")
        elif new_mode == "bg":
            self.project = self.bg_project
            self.project.width = r_info["width"]
            self.project.height = r_info["height"]
            self.project.duration = r_info["duration"]
            self.lbl_mode_info.setText(f"🎞️ Chế độ: VIDEO NỀN ({res_key} - {r_info['duration_label']})")
            self.lbl_mode_info.setStyleSheet("background: #18181f; padding: 8px; border-radius: 6px; color: #f59e0b; font-weight: bold;")
        else:
            self.project = self.gameplay_project
            self.project.width = r_info["width"]
            self.project.height = r_info["height"]
            self.project.duration = r_info["duration"]
            self.lbl_mode_info.setText(f"🎮 Chế độ: NỀN GAMEPLAY DÀI ({res_key} - {r_info['duration_label']})")
            self.lbl_mode_info.setStyleSheet("background: #18181f; padding: 8px; border-radius: 6px; color: #c084fc; font-weight: bold;")
            if self.project.gameplay_source_path:
                self.project.bg_path = self.project.gameplay_source_path
            self._update_gameplay_label_info()

        # Ẩn hiện các chức năng và presets tương ứng theo từng chế độ dựng
        self._update_left_panel_visibility(new_mode)

        self.preview_container.set_aspect_ratio(self.project.width, self.project.height)
        self.canvas.set_current_time(0.0, is_seeking=True)
        self.timeline.set_current_time(0.0)
        self.canvas.reload_background()
        self.canvas.invalidate_bg_cache()
        self.canvas.invalidate_text_cache()
        self._sync_all_views()
        if self.project.text_clips:
            target_id = self.project.text_clips[0].id
            if new_mode in ("bg", "gameplay"):
                part_clip = next((c for c in self.project.text_clips if 'phần' in c.text.lower() or c.id == 'clip_part'), None)
                if part_clip:
                    target_id = part_clip.id
            self._select_clip_by_id(target_id)

        self._update_edit_state()

    def _on_main_res_changed(self, idx):
        res_key = self.combo_res_main.currentData()
        if not res_key or res_key not in RESOLUTION_RULES: return
        r = RESOLUTION_RULES[res_key]
        new_w, new_h = r["width"], r["height"]
        old_w, old_h = self.project.width, self.project.height

        scale_x = new_w / float(max(1, old_w))
        scale_y = new_h / float(max(1, old_h))

        for p in (self.intro_project, self.bg_project, self.gameplay_project):
            p.width = new_w
            p.height = new_h
            if new_w != old_w or new_h != old_h:
                for clip in p.text_clips:
                    if clip.id == "clip_intro_warning":
                        clip.max_width = int(new_w * 0.88)
                        clip.x = (new_w - clip.max_width) // 2
                        clip.y = int(new_h * 0.042)
                    else:
                        clip.x = int(round(clip.x * scale_x))
                        clip.y = int(round(clip.y * scale_y))
                        if clip.max_width > 0:
                            clip.max_width = int(round(clip.max_width * scale_x))
                        if clip.box_height > 0:
                            clip.box_height = int(round(clip.box_height * scale_y))

        self._enforce_full_duration_for_clips()
        self.preview_container.set_aspect_ratio(new_w, new_h)

        if self.current_mode == "bg":
            self.lbl_mode_info.setText(f"🎞️ Chế độ: VIDEO NỀN ({res_key} - {r['duration_label']})")
        elif self.current_mode == "gameplay":
            self.lbl_mode_info.setText(f"🎮 Chế độ: NỀN GAMEPLAY DÀI ({res_key} - {r['duration_label']})")
            self._update_gameplay_label_info()
        else:
            self.lbl_mode_info.setText("🎬 Chế độ: INTRO (10s Cố Định)")

        self._save_settings()
        self.canvas.invalidate_bg_cache()
        self.canvas.invalidate_text_cache()
        self._sync_all_views()
        if hasattr(self, 'inspector') and self.inspector.active_clip:
            self.inspector.set_active_clip(self.inspector.active_clip)

    def _reset_current_mode_texts(self):
        if self.current_mode == "intro":
            self._setup_default_intro_project()
        else:
            self._setup_default_bg_project()
        self._enforce_full_duration_for_clips()
        self.canvas.invalidate_text_cache()
        self._sync_all_views()

    def _add_plain_text(self):
        new_id = f"text_{int(time.time() * 1000)}"
        max_w_default = int(self.project.width * 0.88) if self.current_mode == "intro" else 0
        x_default = (self.project.width - max_w_default) // 2 if max_w_default > 0 else (self.project.width // 2 - 100)
        clip = TextClip(
            id=new_id,
            text="Văn bản mới",
            start_time=0.0,
            end_time=self.project.duration,
            x=x_default,
            y=self.project.height // 2 - 30,
            font_size=24,
            max_width=max_w_default
        )
        self.project.text_clips.append(clip)
        self.canvas.clamp_clip_to_video_bounds(clip)
        self._sync_all_views()
        self._select_clip_by_id(new_id)

    def _add_horizontal_shape(self):
        """Thêm 1 thanh màu nằm ngang (1/9 chiều cao màn hình) tự do"""
        proj = self.project
        w = proj.width
        h = proj.height
        bar_h = int(h / 9)
        sh_id = f"shape_h_{int(time.time() * 1000) % 100000}"
        sh = ShapeClip(
            id=sh_id,
            name=f"Thanh Ngang {len(getattr(proj, 'shapes', [])) + 1}",
            x=0,
            y=int(h * 0.78),
            width=w,
            height=bar_h,
            color="#0d0e12",
            opacity=0.90
        )
        if not hasattr(proj, 'shapes'):
            proj.shapes = []
        proj.shapes.append(sh)
        self.canvas.invalidate_bg_cache()
        self.canvas.selected_shape_id = sh_id
        self.canvas.selected_clip_id = None
        self.canvas.update()
        self._sync_all_views()

    def _add_vertical_shape(self):
        """Thêm 1 thanh màu đứng (1/9 chiều rộng màn hình) tự do"""
        proj = self.project
        w = proj.width
        h = proj.height
        bar_w = int(w / 9)
        sh_id = f"shape_v_{int(time.time() * 1000) % 100000}"
        sh = ShapeClip(
            id=sh_id,
            name=f"Thanh Dọc {len(getattr(proj, 'shapes', [])) + 1}",
            x=0,
            y=0,
            width=bar_w,
            height=h,
            color="#0d0e12",
            opacity=0.90
        )
        if not hasattr(proj, 'shapes'):
            proj.shapes = []
        proj.shapes.append(sh)
        self.canvas.invalidate_bg_cache()
        self.canvas.selected_shape_id = sh_id
        self.canvas.selected_clip_id = None
        self.canvas.update()
        self._sync_all_views()

    def _select_clip_by_id(self, clip_id: str):
        clip = next((c for c in self.project.text_clips if c.id == clip_id), None)
        self.canvas.selected_clip_id = clip_id if clip else None
        self.canvas.update()
        self.inspector.set_active_clip(clip)
        self.timeline.set_selected_clip(clip_id if clip else None)

    def _sync_all_views(self):
        self._enforce_full_duration_for_clips()
        self.preview_container.set_aspect_ratio(self.project.width, self.project.height)
        self.canvas.set_project(self.project)
        self.timeline.set_project(self.project)
        self.inspector.set_project(self.project)
        self._update_time_display()

    def _update_time_display(self):
        cur = format_time_code(self.canvas.current_time)
        tot = format_time_code(self.project.duration)
        self.lbl_timecode.setText(f"{cur} / {tot}")

    def _on_canvas_clip_selected(self, clip_id: str):
        self._select_clip_by_id(clip_id)

    def _on_canvas_clip_moved(self, clip_id: str, x: int, y: int):
        self.inspector.update_clip_pos(x, y)
        self._save_settings_debounced()

    def _on_canvas_clip_geometry_changed(self, clip_id: str, x: int, y: int, font_size: int, max_width: int):
        self.inspector.update_clip_geometry(x, y, font_size, max_width)
        self._save_settings_debounced()

    def _on_timeline_time_changed(self, new_t: float):
        if self.is_playing:
            self._play_base_time = new_t
            self._play_wall_timer.restart()
        self.canvas.set_current_time(new_t, is_seeking=True)
        self._update_time_display()

    def _on_timeline_clip_selected(self, clip_id: str):
        self._select_clip_by_id(clip_id)

    def _on_timeline_duration_changed(self, clip_id: str, s: float, e: float):
        self.canvas.update()

    def _on_inspector_property_changed(self):
        self.canvas.update()
        self.timeline.update()
        self._save_settings_debounced()

    def _delete_text_clip(self, clip_id: str):
        self.project.text_clips = [c for c in self.project.text_clips if c.id != clip_id]
        self.canvas.invalidate_text_cache(clip_id)
        self._select_clip_by_id("")
        self._sync_all_views()

    def _duplicate_text_clip(self, clip_id: str):
        clip = next((c for c in self.project.text_clips if c.id == clip_id), None)
        if clip:
            new_id = f"text_{int(time.time() * 1000)}"
            d = asdict(clip)
            d["id"] = new_id
            d["x"] += 20
            d["y"] += 20
            d["start_time"] = 0.0
            d["end_time"] = self.project.duration
            new_clip = TextClip(**d)
            self.project.text_clips.append(new_clip)
            self.canvas.clamp_clip_to_video_bounds(new_clip)
            self._sync_all_views()
            self._select_clip_by_id(new_id)

    def _toggle_play(self):
        if self.is_playing:
            self.play_timer.stop()
            self.is_playing = False
            self.canvas.is_playing = False
            self.btn_play.setText("▶ Phát")
            self.btn_play.setStyleSheet("background: #0284c7; color: #ffffff; font-weight: bold; padding: 5px 22px; border-radius: 6px;")
            self.canvas.update()
        else:
            if self.canvas.current_time >= self.project.duration:
                self.canvas.set_current_time(0.0, is_seeking=True)
            self.is_playing = True
            self.canvas.is_playing = True
            self._play_base_time = self.canvas.current_time
            self._play_wall_timer.start()
            self.play_timer.start()
            self.btn_play.setText("⏸ Tạm Dừng")
            self.btn_play.setStyleSheet("background: #e11d48; color: #ffffff; font-weight: bold; padding: 5px 22px; border-radius: 6px;")
            self.canvas.update()

    def _on_play_tick(self):
        elapsed_sec = self._play_wall_timer.elapsed() / 1000.0
        new_t = self._play_base_time + elapsed_sec
        if new_t >= self.project.duration:
            new_t = self.project.duration
            self.canvas.set_current_time(new_t, is_seeking=False)
            self.timeline.set_current_time(new_t)
            self._update_time_display()
            self._toggle_play()
            return
        self.canvas.set_current_time(new_t, is_seeking=False)
        self.timeline.set_current_time(new_t)
        self._update_time_display()

    def _open_export_dialog(self):
        self._enforce_full_duration_for_clips()
        if self.current_mode == "gameplay":
            if not getattr(self.gameplay_project, 'gameplay_source_path', ''):
                QMessageBox.warning(
                    self, "Thiếu Video Gameplay",
                    "Vui lòng bấm nút '📁 Nạp Video Game Gốc...' để chọn tệp video gameplay trước khi xuất!"
                )
                return

        # Tự động tạm dừng phát video xem trước khi mở popup xuất (giảm tải CPU/GPU và chống lag)
        if hasattr(self, 'pause_preview'):
            self.pause_preview()
        elif hasattr(self, 'is_playing') and self.is_playing:
            if hasattr(self, 'toggle_play'):
                self.toggle_play()

        # Sử dụng hộp thoại UnifiedVideoExportDialog đồng bộ cho cả 3 chế độ (Intro, Nền DIY, Gameplay Dài)
        dialog = UnifiedVideoExportDialog(self, self)
        dialog.exec()

    def shutdown(self):
        try:
            if self.is_playing: self.play_timer.stop()
            if self.canvas.video_cap: self.canvas.video_cap.release()
        except Exception:
            pass


# =====================================================================
# ENTRY POINT
# =====================================================================

try:
    _ws_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AudioTY_Workspace")
    if _ws_path not in sys.path:
        sys.path.insert(0, _ws_path)
    from tools.editvideo.giaodien.cuasochinh import VideoBgEditorApp
except Exception as _e:
    pass

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = VideoBgEditorApp()
    win.show()
    sys.exit(app.exec())