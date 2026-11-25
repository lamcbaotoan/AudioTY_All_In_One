# -*- coding: utf-8 -*-
"""
=============================================================================
TẨY WATERMARK GEMINI AI SIÊU THỰC (GEMINI WATERMARK REMOVER PRO)
Tác giả / Bản quyền: Lâm Chủ Bảo Toàn (lamchubaotoan@gmail.com)
Chế độ: Độc lập hoàn toàn (All-In-One Single File - Chạy GUI và CLI)

Thuật toán & Công nghệ:
  1. Reverse Alpha Blending (Đảo ngược pha trộn kênh trong suốt toán học)
  2. Adaptive Contextual Auto-Gain (Cân chỉnh độ sâu Alpha theo môi trường)
  3. Illumination & Color Harmonization (Hòa trộn màu & ánh sáng nền tự nhiên)
  4. Telea Edge Ringing Repair (Khử viền nén JPEG rìa logo)
  5. AI Provenance Stripping (Tẩy sạch metadata C2PA / EXIF / AI markers)
  6. Embedded Alpha Masks: Tích hợp sẵn 100% bản đồ độ trong suốt Base64,
     chạy độc lập không phụ thuộc thư mục hay tập tin ảnh rời bên ngoài.

Hỗ trợ mọi thế hệ Google Gemini:
  - Gemini V1 (Sparkle 48px, 96px)
  - Gemini 3.5 (Diamond 36px)
  - Gemini 3.6 & 3.8 Flash (Diamond 48px)
  - Gemini 3.8 2K / Ảnh lớn (Diamond 96px)
=============================================================================
"""

import os
import sys
import glob
import base64
import argparse
from dataclasses import dataclass
from typing import Optional, Tuple, List, Dict, Union

# Đảm bảo mã hóa UTF-8 và line buffering an toàn trên Windows
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
        sys.stderr.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    except Exception:
        pass

import cv2
import numpy as np

try:
    from PIL import Image
except ImportError:
    Image = None

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QProgressBar, QTabWidget, QMessageBox,
    QLineEdit, QTextEdit, QComboBox, QCheckBox, QSlider, QSpinBox,
    QFileDialog, QGroupBox, QSplitter, QTableWidget, QTableWidgetItem,
    QHeaderView, QFrame, QScrollArea, QRadioButton, QButtonGroup
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QIcon, QPixmap, QImage, QColor

IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff'}


# =============================================================================
# 1. BẢN ĐỒ MẶT NẠ TRONG SUỐT NHÚNG SẴN (EMBEDDED ALPHA MASKS IN MEMORY)
# =============================================================================

EMBEDDED_MASKS = {
    'gemini_35_36.png': 'iVBORw0KGgoAAAANSUhEUgAAACQAAAAkCAAAAADEa8dEAAAB/0lEQVQ4EXXBa1NSURiG4ftZnLGQFEeSMTUnzUHtg9P//wP1IZWyHMdMTSlC0ZTzegM57c1M1yWmJIvuoEGYmJLd4+MtYSIsUti1g8suISIsUVzmvNQkRIS4uXcZezgse4JESHxjzWEXpSZBIsjldp953ONB2RMgglLbSxji4nOdABEQX3kT94BaJ99bTIiJWH4rZSBM9aOrNmNiLLqwmTUDZKh2VOkwIkZi85tZjD6TuPlW6TAkhuL517MYI6J2Um4xIJ5E4q9WUhhD5kzUTy+anj7R42JzhYWEeQEyMMmQWr/PbjseEESiL17m0hhjJvqcPVyV7ztdlExm5nMpZ4YJEyZ6DNHjOvVq5a6h95lkVGaYMGHCkAkTJsD5buNGe9lUxHnjP2Tdxp0Sydn5uXTEjDETA5KvV/7UmoJI9Hk+PyNPj4keE5gQj5XraqeL6HHR7GouhjFgok/tX5fVtgfEE5csrM6YASZMgKif/Wh6+sRQPL+ewYs+E6J2Um4xIEZiuY0sxpBuv1Y6DImxaO7tLAYyUO2o0mFETMTyW2mPCVT/ct1mTATE19ZjBrjW8VmLCRGUKi7JQD8P6wSIILe4M9PF/d2veAJESKK4DN3T4xZBIsQt7qS5/1T1BImwRHGZ81KTEBEWKeyyf9klREzJ7vGhRpiYktz2pSZh/wCIQNGbL8byfgAAAABJRU5ErkJggg==',
    'gemini_36_48.png': 'iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAAAAAByaaZbAAAC00lEQVRIDX3Bz2vkdwGA4feFCElAC0lBhVkoPcxBCs3BHpKDwqYH/2QP64I97C7UQzxU2BXcQ+dQIRuwwiTQwOv3Mz8zpfV5BAMzyQwzn/MXzIzBAANlxQAz1s6venNr7BlmyIoZZsbw2Se8/wbMGMwAU1aMwVi7PuHxz+wZG4KBSeycXyWvb9kxiUG2TGLtYgbcvY4nzAANJLYMTq9j8nIJGEjGmgxmEhsXMyZ+e4OxZhIT2TADA06fAwZvbo0NMzANMAPMjOsTY7h7ZcYBDQljzeZzwJj8418YBsZgGmDGYJ48B2Pl8dX3BhhrphnGYHZ6ecLe/VePsWFggsTeH36FsXP3CiF2ZEMgu5hxaHHDipCkSGAMfv4sjD1b/D0wBlMwM8mjL84AM8CYGN//bYkBZsqKAR/9/oSnzJjcv16aYYasmH06PwJjMNaMyT/fZZgpGx/Pz/h596+XTAxZOZ3P+H9s8W7JIJOP52cMxhPGgcXiFtDzXz87Mg4YP+X+u3/fen1irBh7JrFnEnDvl8cMEhgHjCcMeNCz3/z22NgyDhhgDI/ffvdBw7NnM37E+LG7tx8wjcnpfMZgxmAcWrxbAqYZk9OrY3aMQ3dvPzCYIDHM5/yMx7fv2ZIN4eTqmEPG5OHr/wAySZHAmJx+8UvjCTPuvv4BYzAFAwPMz2fsGZPFDWCAGbJihtnFjMEAAxY3TMwwQFbMAPPyjImx9t+/MpgBpqwYg/GLPx6z9/BqyWAMhqyYxMpHl0dgrLxcsmISg2yZMXz6OzZ895YdM0ADyVgzrs5Ye3jBimSsyZpJrJ1fgkkvl2yZxEQOGJOLGRiLG4wNMzCNHQOD0+cML5eAsWMmYGA8cXUGLG7AAGPLNAZjMIbzS+DNLRhrxmCasWNg8KcjHl4AZjxhgnFA4rNPeP8NaxJ7siEhGcP5JW8+kBlrkpCCsWVmgNe8AMwktsz/AUReh9Jw9dPEAAAAAElFTkSuQmCC',
    'gemini_38_96.png': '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',
    'gemini_v1_48.png': 'iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAAAAAByaaZbAAADHElEQVRIDZXBLZccZgFA4XvfFQ2mO65V7Mi4jIK6pIq6rYzrRoHb4PgJyMRxUBtUZHMwcSyo4KYuctKDaN0kmETkvcxkmi8g0D6PIwIMkBDCfttddgxDJ2CjkFckdoTAXH7FxWZM2RNiR5xo7JlSjML81Wc8emiCzCETwQmoE8PkwMjzBc9/L5hOJIRA5MCQMMCWZ8DFBp2DoCMi9mRMTCAMMDxdAZsLTJmCwiREAzuaEIJMxvE5e3e2Bkq8JTtjaoRjQnK6Yu+br53CKCQOHBPNkMCkxTkYcPFtTm2EECEaQqMkMzlfcLC5xw8GZCGOQqcEI5xev8FrDx8xcEpCSAiGjJc6xxy1uM0bzy++14ApIIQmgQkd1fHZgre2f3hBgoRAaoaZyc5vPuFdmz/FjoRAKoQBNuLLa7xv/SBhTEAIAQkz5HTFv1t/LYzJjoSMKWHgRzeXgPGe7+4/I2BYU00SiE9vLtgx3re9988ZmISGhPHZjSt8wN/+giaTHGWMTm4s+bDtxTMDQgxYfH6N/8b4wfryWRJiLq8v2TP+h/X6iSHLq6sr/Djbx4//4e0FP8VTby/4KbZ6cvXqgh/n+frxEx0vPVmt+P82l98SIjE+/vwaYLxlvOubyy0SaoR+fLbgwzaXTzhQIDCv3+ADXlw+4jUlMxhzceuYV4x3be9/DxISSmYGLG5+yn/a3H8BSEgoYBAgpyv2jD0J1n+mJAZRSgIBYqcrDGNPYv3giAnEYBqKpAQEnJ3wru/+iMwUZDJQJI7KnMDPfn3MnrGzvXgmTBBGLx04IJkMM6Z+8tUV3rizHUxEKwQcgIXshfziC167/CujksG0QBzxRgrMsyUH27sgc4SRITiIt8Q6OePgzlMaZOwYe8qBTGxA9OWKvfUDQF/KKxKgHMgUIfL4Nnt3ngJCvCIBDvYCA4mdbi2J9QMhdiT2JBzsxU6DEp0nt4KLJzJlR2JPwgGEsSMwGcTvPmJ7F53IRA4kHEANAgRC4otf8veHSGC8JqGAhFkOZiI/P+PeBoFpSkhIKCBBsmPQUZ1zFwTKBiEh8S9EUL9ZbOuRKgAAAABJRU5ErkJggg==',
    'gemini_v1_96.png': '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',
    'veo_68.png': 'iVBORw0KGgoAAAANSUhEUgAAAEQAAAAeCAAAAACwbef/AAADO0lEQVRIDY3Bf2jUdRzH8efr8/3e3fxVN/uBJRraKEjIQWXEsjlQkjAbRiCYP+q/pCLKxfwn6j9DAsMYRL/MFtEfLhpbFKVEo1B3VOyPkcokNFPOpg53t1/3/by73ZfD3fhaPh4SZY5anloOo0JUeGpIlDlqeWo5jApR4akhymTExI0xxAyiTEZM3BhDzCCmyagQMWMmMZtRQ2KaUSFixkxiNqOGRJnxX8RsRg3x/8RsRg2RRICBABNgxETMEFUOL5IIMEBgAoyYiBmiyuFFEiGMChNggLjGEFUOL5IIYVSYAAPENYaocnhxPdo9b2xPZGEkyL7i8x2AiBmiyuHF9QRPPKgPznmmNW7S1zlAxAxR5fAiiQC7ewdHe5GB27G8tH8YEDFDVDm8SCLA2JUtvDsmfJhpT504IMCIGaLK4UUSAcbaZvvwrAGPPDX6za+EpWDFnEI+77zzyAhuuz19eXjERU4kEWVB9qXwaA+Wjl5eWNwjXEtTGMnlO0fME0QLNyxJibC/77KJJGJasLWh+M447o4XC4PdPvvM0uDq39l6m/rogsE9W0xMpMOJ0QMFkUSAi+pWbrSPz5RofTh6/y/WrKH/21Jw34Z5Q5+VyG69deyXXLF+9crMyS6RRIBJN79qpzqNtuzI3sC3zz3eTdmy7Xxxym9aNXFoAJxf3+QOiiQCDGn7XcWO0aXP69h3Wr5Fx/IRuNTjrjvHC3ee/gSZXF276xNJBBho1ZPWNdDaqH2jE80tLkqZObyi/h7edH3fk54Etc0/J5IIMCDd5v788vX0hQ7c2pbCmYJ5XBjZ4B+8Rd8PyAj9zsWnRRIR07P3Fns3T3z1u7MHnp76dIiY83ote/KgMMjs1oBIImKpxc+l8vXaN4zSb/jfuiib81jukmndat855ME1NdcdEklEzMK2uZN1g5/LoLUxOPwj3LRtkd6+atld48WfcmTuXx9efE8kETHTukeDUm/O43xmZ72N/ZNaJP/zYZ+ZemhjUIhGFoSZyf1XRBIRMy3bxvhe88jCBS0rgijlRo/kMMM1tmTxVjrfM1wSSUTMoH4ycwnngbB0S8P86MqJcXMeZGHDkvTFs+eDyP0LC0lCEGLEGV8AAAAASUVORK5CYII=',
    'veo_99.png': 'iVBORw0KGgoAAAANSUhEUgAAAGMAAAArCAAAAABJW2lIAAAF50lEQVRYCZ3B+VPU9x3H8efr891dYLkE5VABJaCgXIJm2ubwSDxmMum0nekv+TM7zaRjOq2dtkbFKIqKF+qKICDIsbILe33f/S7UlcH1OyaPh8QmiXLMKMuB8ZZ4y6cciU0S5ZhRlsMoEW/5lCOxSZRnlCXKMkO8R2yS8Y74tQwQO4lNMt4Rv5YBYifxPvE+4x3xIQaIncQWYbwlSowyxIcY5UhsMUpEiVGG+BCjHIktxkcTH2KUI7HJ+HjiQ4xyxC8nPsQoR/xyAqNEvGPsIMBEOBEwAiJgiICxjSgxQGwjYSbCiYBRJMAQAWMbUWKA2EbCTIQTCDMCAgxRZJSIdwwQ20iYiXACYbxliCKjSOxggNhGwkyEEwhDgAGGKDJRjgFiGwkz8RHU/HmV8pdnzCRD4CpGOiyduEWRKDEQ20mYiY+g/edbqnLfP9gwyTCo2HPmsE2NX6dIlBggtpEwEx9Bu4d7mrg0seizJd5zop2rd6coEiUGiG0kzEQ4EbDKg5912t079/m/5i86dxV+nFihSJQYiO0kzEQ4ETDVnj8Smx+/UjAw5LV/s9utXpzMsYOB2E7CTIQTAYOvhhsy9/6+XgDDq+r+tiqZuDyDMEUiMr9QMAIGwsB5nsMPIDNEOBEwGBjstQf/ep2hqL3/d7wce7SMZ77b0xTLrSeTGWfIZ0tFbV2Vl06trfv4OBFObFJL30nNjN1/Y+AYHmnPP/kxmcU1tO5riDs/n03OPc4U8EFGtL1td2WFy+bzM3Ov1n2JcGKTq+g5H19L/OeVDzHv5Ejl2v0fcJHGju72Kn/DRaLp2fHplZyBItX7D7XVe853TjNTiem0L8KJLe7AqdbK5F8SeYg1nhrIzDwY9aP1n3U1ulxqKVJTQ6Hwz/urBjR+crIOUch7ES+bWb70MifCiYDwI81HBxrXLz5J+lT3HzuQv35nyhq7jjVr/tlUxlW3ftIcfXRvvACVh4favdT07PJGvKljT2Xu0YOECCc2WaS25XRb9sbEc5+GM1312X+Mp+zgbzvc67tP541YY293R/L+T2s5r32wr2Jx+uGr1XyscV/P/trV8TsinAgYIhr/fbfN3bxutPyx2Vv7233HwDexhYc3VoxAU+9p9/zyTCr65dF92dtjCUBoqP+wJsZEOBEwkLyzvbXpW//NVh24UJ9+Pjqlxv6Tbu7p3LoBqmg74b0YnUxXXDhUu3Dtdo6A067hUy4xKcKJgAHS8f6D+Ykri81HjscXrj1b9jv7juvNUsb3EVLNPs3eGU/G/3SAxOgkwpC8kfPRxXkRTgSMgA4OfGqJW487T+yPvPhrMlfo6z9KPi8MRMB//eTmcs13bemJsWmcCoCGzlWnkiKcCBhFlUPntJK4euTzytTk91nc4MCRbHIlU8BHcvJtZepJpua7ttTE+BRFctb3dUN6SYQTRUbA6/lqV2Hh6qERS9y9UUC9g8dyzyeWc2YmJ8wy6WSh5s/thcTPj9jiDZ+tWpkX4USJOka6a1L3WjsLP49Nm9g39EXh8fVnGxQpVp3KmVF9oavq9eh4zoxA3fEvvZdTIpwo8Wpbz+xjORrXv6++AUWP/cGff3wlSVGk+eizubRROdzX4d+4+SpvQKSnryf6+J4IJ96J1n97wNvwWPppPE+g63STWx57sgCKHT3Ump68lvEjzb8ZyS1MTc6soZq9Q+01G2PXRThRYlSdPVxvWp+88ZSixp6hJl5MzW64iprDbfHkxKWs72KDn9ZrberlaiFW19JZl528/VCEEyVGdLCv2/kro49fGTjfxc91xV0+84bKOs9yDycemPMKzb0n6pXxc6nKmIvkVy8msiKcKDG89uFj5Od/WMgayBRtPdjVHLO8IrHs0pPJubRhxBoPde+toFBw+KkXD6eTvggnSgzVdHSaJW+ugxFwsYaWlrpqJ8utLk4vrssMiDa2tDZUR5VdTy3Nz27kEeFEiQGxeN6x5uPMCHhGTXNTJdn07FLOJDNA5uJ799RFkkuvl3KugPsfvIKU+2TnAAMAAAAASUVORK5CYII=',
}


def get_mask(filename: str, masks_dir: Optional[str] = None) -> Optional[np.ndarray]:
    """
    Nạp bản đồ mặt nạ alpha từ file trên đĩa (nếu có) hoặc giải mã trực tiếp
    từ bộ nhớ Base64 nhúng sẵn, cho phép chạy độc lập không cần file bên ngoài.
    """
    # 1. Nếu có chỉ định masks_dir
    if masks_dir:
        p = os.path.join(masks_dir, filename)
        if os.path.exists(p):
            m = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
            if m is not None:
                return m

    # 2. Thử tìm trong các thư mục masks thông dụng lân cận
    script_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(script_dir, "gemini_watermark_remover", "masks", filename),
        os.path.join(script_dir, "masks", filename),
        os.path.join(script_dir, "cauhinh", "masks", filename),
    ]
    for cp in candidates:
        if os.path.exists(cp):
            m = cv2.imread(cp, cv2.IMREAD_GRAYSCALE)
            if m is not None:
                return m

    # 3. Giải mã trực tiếp từ bộ nhớ base64 (Bảo đảm luôn luôn có sẵn 100%)
    if filename in EMBEDDED_MASKS:
        raw = base64.b64decode(EMBEDDED_MASKS[filename])
        arr = np.frombuffer(raw, dtype=np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)

    return None


# =============================================================================
# 2. XỬ LÝ ẢNH AN TOÀN TRÊN WINDOWS & THUẬT TOÁN CORE ENGINE
# =============================================================================

def imread_unicode(path: str, flags: int = cv2.IMREAD_COLOR) -> Optional[np.ndarray]:
    """Đọc ảnh an toàn 100% trên Windows với đường dẫn chứa tiếng Việt có dấu."""
    try:
        data = np.fromfile(path, dtype=np.uint8)
        if data.size == 0:
            return None
        return cv2.imdecode(data, flags)
    except Exception:
        return None


def imwrite_unicode(path: str, img: np.ndarray, params: Optional[list] = None) -> bool:
    """Ghi ảnh an toàn 100% trên Windows với đường dẫn chứa tiếng Việt có dấu."""
    try:
        parent = os.path.dirname(os.path.abspath(path))
        if parent and not os.path.exists(parent):
            os.makedirs(parent, exist_ok=True)
        ext = os.path.splitext(path)[1]
        ret, buf = cv2.imencode(ext, img, params)
        if ret:
            buf.tofile(path)
            return True
        return False
    except Exception:
        return False


@dataclass
class WatermarkHit:
    found: bool
    template_name: str
    score: float
    x: int
    y: int
    width: int
    height: int
    preset_name: Optional[str] = None
    margin_right: Optional[int] = None
    margin_bottom: Optional[int] = None


@dataclass
class PresetInfo:
    name: str
    description: str
    template_name: str
    margin_right: int
    margin_bottom: int
    width: int
    height: int


class GeminiWatermarkEngine:
    """
    Bộ máy phân tích, phát hiện và xóa sạch watermark Gemini trên hình ảnh.
    Tối ưu hóa hòa trộn môi trường xung quanh, không để lại bất kỳ dấu vết chỉnh sửa nào.
    """

    PRESETS: Dict[str, PresetInfo] = {
        "gemini36_flash": PresetInfo(
            name="gemini36_flash",
            description="Gemini 3.6 / 3.8 Flash (48px Diamond, lề 96,96)",
            template_name="gemini_36_48.png",
            margin_right=96,
            margin_bottom=96,
            width=48,
            height=48
        ),
        "gemini38_2k": PresetInfo(
            name="gemini38_2k",
            description="Gemini 3.8 2K / Ảnh lớn (96px Diamond, lề 192,192)",
            template_name="gemini_38_96.png",
            margin_right=192,
            margin_bottom=192,
            width=96,
            height=96
        ),
        "gemini35_small": PresetInfo(
            name="gemini35_small",
            description="Gemini 3.5 (36px Diamond, lề ~84)",
            template_name="gemini_35_36.png",
            margin_right=84,
            margin_bottom=84,
            width=36,
            height=36
        ),
        "gemini_v1_small": PresetInfo(
            name="gemini_v1_small",
            description="Gemini V1 Cổ điển nhỏ (<=1024px, 48px Sparkle, lề 32,32)",
            template_name="gemini_v1_48.png",
            margin_right=32,
            margin_bottom=32,
            width=48,
            height=48
        ),
        "gemini_v1_large": PresetInfo(
            name="gemini_v1_large",
            description="Gemini V1 Cổ điển lớn (>1024px, 96px Sparkle, lề 64,64)",
            template_name="gemini_v1_96.png",
            margin_right=64,
            margin_bottom=64,
            width=96,
            height=96
        )
    }

    def __init__(self, masks_dir: Optional[str] = None):
        self.masks_dir = masks_dir
        self.templates: Dict[str, np.ndarray] = {}
        self.alpha_maps: Dict[str, np.ndarray] = {}
        self._load_masks()

    def _load_masks(self):
        mask_files = [
            "gemini_36_48.png",
            "gemini_38_96.png",
            "gemini_35_36.png",
            "gemini_v1_48.png",
            "gemini_v1_96.png"
        ]
        for mf in mask_files:
            m = get_mask(mf, self.masks_dir)
            if m is not None:
                self.templates[mf] = m
                self.alpha_maps[mf] = m.astype(np.float32) / 255.0

    def get_alpha_map(self, template_name: str, width: Optional[int] = None, height: Optional[int] = None) -> Optional[np.ndarray]:
        if template_name not in self.alpha_maps:
            return None
        amap = self.alpha_maps[template_name]
        if width and height and (amap.shape[1] != width or amap.shape[0] != height):
            return cv2.resize(amap, (width, height), interpolation=cv2.INTER_AREA)
        return amap

    @staticmethod
    def suppress_saturated_content(gray: np.ndarray) -> np.ndarray:
        """Khử bão hòa vùng sáng gắt (chữ trắng/poster) để dò mẫu NCC chính xác."""
        if gray is None or len(gray.shape) != 2:
            return gray
        med = cv2.medianBlur(gray, 21)
        diff = cv2.subtract(gray, med)
        mask = (gray > 200) & (diff > 60)
        clean = gray.copy()
        clean[mask] = med[mask]
        return clean

    def detect_image_watermark(self, image: np.ndarray, min_confidence: float = 0.40) -> WatermarkHit:
        """
        Tự động định vị watermark trên ảnh bằng kỹ thuật dò mẫu có neo (Anchored Search)
        kết hợp quét mở rộng góc dưới-phải. Chỉ bắt tương quan dương (Positive NCC) của logo trắng.
        """
        H, W = image.shape[:2]
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        clean_gray = self.suppress_saturated_content(gray)

        is_large = (W > 1024 and H > 1024)
        priority_presets = [
            "gemini38_2k",
            "gemini_v1_large",
            "gemini36_flash"
        ] if is_large else [
            "gemini36_flash",
            "gemini_v1_small",
            "gemini35_small"
        ]

        best_hit = WatermarkHit(found=False, template_name="", score=-1.0, x=0, y=0, width=0, height=0)

        # 1. Thử dò theo các vị trí neo (Anchored)
        for pname in priority_presets:
            p = self.PRESETS[pname]
            tpl = self.templates.get(p.template_name)
            if tpl is None:
                continue

            expected_x = W - p.margin_right - p.width
            expected_y = H - p.margin_bottom - p.height

            pad = 40
            rx1 = max(0, expected_x - pad)
            ry1 = max(0, expected_y - pad)
            rx2 = min(W, expected_x + p.width + pad)
            ry2 = min(H, expected_y + p.height + pad)

            if rx2 <= rx1 or ry2 <= ry1:
                continue

            roi = clean_gray[ry1:ry2, rx1:rx2]
            if roi.shape[0] < tpl.shape[0] or roi.shape[1] < tpl.shape[1]:
                continue

            res = cv2.matchTemplate(roi, tpl, cv2.TM_CCOEFF_NORMED)
            _, max_v, _, max_l = cv2.minMaxLoc(res)

            if max_v > best_hit.score:
                det_x = rx1 + max_l[0]
                det_y = ry1 + max_l[1]
                best_hit = WatermarkHit(
                    found=(max_v >= min_confidence),
                    template_name=p.template_name,
                    score=float(max_v),
                    x=det_x,
                    y=det_y,
                    width=tpl.shape[1],
                    height=tpl.shape[0],
                    preset_name=pname,
                    margin_right=W - det_x - tpl.shape[1],
                    margin_bottom=H - det_y - tpl.shape[0]
                )

        if best_hit.found and best_hit.score >= 0.60:
            return best_hit

        # 2. Quét mở rộng góc phần tư dưới-phải (Corner Search)
        corner_w = min(420, W)
        corner_h = min(420, H)
        cx1 = W - corner_w
        cy1 = H - corner_h
        corner_roi = clean_gray[cy1:H, cx1:W]

        search_templates = [
            ("gemini_38_96.png", "gemini38_2k"),
            ("gemini_v1_96.png", "gemini_v1_large"),
            ("gemini_36_48.png", "gemini36_flash"),
            ("gemini_v1_48.png", "gemini_v1_small"),
            ("gemini_35_36.png", "gemini35_small"),
        ]

        for tname, default_preset in search_templates:
            tpl = self.templates.get(tname)
            if tpl is None:
                continue
            if tpl.shape[0] > corner_roi.shape[0] or tpl.shape[1] > corner_roi.shape[1]:
                continue

            res = cv2.matchTemplate(corner_roi, tpl, cv2.TM_CCOEFF_NORMED)
            _, max_v, _, max_l = cv2.minMaxLoc(res)

            if max_v > best_hit.score:
                det_x = cx1 + max_l[0]
                det_y = cy1 + max_l[1]
                best_hit = WatermarkHit(
                    found=(max_v >= min_confidence),
                    template_name=tname,
                    score=float(max_v),
                    x=det_x,
                    y=det_y,
                    width=tpl.shape[1],
                    height=tpl.shape[0],
                    preset_name=default_preset,
                    margin_right=W - det_x - tpl.shape[1],
                    margin_bottom=H - det_y - tpl.shape[0]
                )

        best_hit.found = (best_hit.score >= min_confidence)
        return best_hit

    def remove_watermark_seamless(
        self,
        image: np.ndarray,
        alpha_map: np.ndarray,
        x: int,
        y: int,
        auto_gain: bool = True,
        manual_gain: float = 1.0,
        harmonize: bool = True,
        edge_repair: bool = True,
        border_pad: int = 20
    ) -> np.ndarray:
        """
        XÓA LOGO GEMINI TỐI ƯU THEO ĐÚNG HÌNH DẠNG NGÔI SAO / HÌNH THOI (CONTOUR-BASED):
        - Bao viền chính xác theo đường cong logo Gemini, TUYỆT ĐỐI KHÔNG dùng hình vuông.
        - Mọi pixel bên ngoài hình dáng logo được giữ nguyên bản 100% gốc (bit-exact).
        - Tự động lấy mẫu màu nền từ dải vòng bao quanh viền logo (tránh dính viền đen ảnh).
        - Khử hoàn toàn viền gợn sóng nén JPEG rìa logo và cân bằng ánh sáng không tì vết.
        """
        H, W = image.shape[:2]
        mh, mw = alpha_map.shape[:2]

        x1 = max(0, x)
        y1 = max(0, y)
        x2 = min(W, x + mw)
        y2 = min(H, y + mh)

        if x1 >= x2 or y1 >= y2:
            return image

        ax1 = x1 - x
        ay1 = y1 - y
        ax2 = ax1 + (x2 - x1)
        ay2 = ay1 + (y2 - y1)

        alpha_crop = alpha_map[ay1:ay2, ax1:ax2].copy()
        # 1. Khử sạch nhiễu nền trên mask (chỉ giữ lại hình dạng ngôi sao/hình thoi Gemini)
        alpha_crop[alpha_crop < 0.025] = 0.0

        region = image[y1:y2, x1:x2].astype(np.float32)
        channels = 3 if region.shape[2] >= 3 else 1
        rgb_region = region[:, :, :channels]

        star_mask = (alpha_crop > 0.025).astype(np.uint8)
        if np.count_nonzero(star_mask) == 0:
            return image

        # 2. Lấy mẫu màu môi trường ngay sát viền logo (Ring sampling)
        #    Tránh xa viền đen mép ảnh hoặc chi tiết xa không liên quan
        kernel_inner = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        dilated_inner = cv2.dilate(star_mask, kernel_inner)
        kernel_outer = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (10, 10))
        dilated_outer = cv2.dilate(star_mask, kernel_outer)

        ring_mask = (dilated_outer > 0) & (dilated_inner == 0)
        ring_pixels = rgb_region[ring_mask]

        if len(ring_pixels) > 0:
            p_median = np.median(ring_pixels, axis=0)
            valid_mask = np.linalg.norm(ring_pixels - p_median, axis=1) < 30.0
            valid_bg = ring_pixels[valid_mask]
            target_bg = valid_bg.mean(axis=0) if len(valid_bg) > 0 else p_median
            bg_channel_std = float(valid_bg.std(axis=0).max()) if len(valid_bg) > 0 else 50.0
        else:
            target_bg = np.array([128.0, 128.0, 128.0])
            bg_channel_std = 50.0

        # 3. Tự động tính toán Alpha Gain tối ưu theo màu môi trường liền kề
        #    Nếu nền đơn sắc đồng đều (bg_channel_std < 5.0) -> tối ưu gain để hòa màu tuyệt đối
        #    Nếu nền có chi tiết / đường nét (bg_channel_std >= 5.0) -> giữ gain chuẩn để bảo toàn chi tiết
        best_g = manual_gain
        core_star = (alpha_crop > 0.15)

        if auto_gain and np.any(core_star) and bg_channel_std < 5.0:
            best_cost = 1e9
            for g in np.linspace(0.85, 1.25, 41):
                a = np.clip(alpha_crop * g, 0.0, 0.99)[:, :, np.newaxis]
                denom = np.maximum(1e-4, 1.0 - a)
                rec = (rgb_region - a * 255.0) / denom
                cur_m = rec[core_star].mean(axis=0)
                cost = float(np.linalg.norm(cur_m - target_bg[:channels]))
                if cost < best_cost:
                    best_cost = cost
                    best_g = float(g)

        # 4. Đảo ngược pha trộn Alpha CHỈ TRÊN CÁC PIXEL HÌNH DÁNG LOGO
        a_opt = np.clip(alpha_crop * best_g, 0.0, 0.99)[:, :, np.newaxis]
        denom = np.maximum(1e-4, 1.0 - a_opt)
        rec_star = np.clip((rgb_region - a_opt * 255.0) / denom, 0.0, 255.0)

        # 5. Cân chỉnh ánh sáng & sắc độ nền mềm mại (Harmonization) cho nền đồng sắc
        if harmonize and np.any(core_star) and bg_channel_std < 5.0:
            rec_core_m = rec_star[core_star].mean(axis=0)
            dc_offset = target_bg[:channels] - rec_core_m
            max_a = max(0.01, float(alpha_crop.max()))
            w = (alpha_crop / max_a)[:, :, np.newaxis]
            rec_star = np.clip(rec_star + dc_offset * w, 0.0, 255.0)

        # 6. Khử viền nén JPEG rìa ngoài logo (Edge Ringing Repair)
        if edge_repair:
            edge_hairline = ((alpha_crop >= 0.025) & (alpha_crop <= 0.09)).astype(np.uint8) * 255
            if np.count_nonzero(edge_hairline) > 0:
                edge_hairline = cv2.dilate(edge_hairline, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
                rec_u8 = np.clip(rec_star, 0.0, 255.0).astype(np.uint8)
                repaired = cv2.inpaint(rec_u8, edge_hairline, 2, cv2.INPAINT_TELEA).astype(np.float32)
                # Chỉ lấy inpaint trên đúng dải viền mỏng
                edge_bool = (edge_hairline > 0)
                rec_star[edge_bool] = repaired[edge_bool]

        # 7. Ghép ngược vào ảnh gốc CHỈ Ở VÙNG HÌNH DẠNG LOGO (TUYỆT ĐỐI KHÔNG DÙNG HÌNH VUÔNG)
        star_3ch = (star_mask[:, :, np.newaxis] > 0)
        final_region = np.where(star_3ch, rec_star, rgb_region)

        out_img = image.copy()
        out_img[y1:y2, x1:x2, :channels] = np.clip(final_region, 0.0, 255.0).astype(image.dtype)
        return out_img

    def remove_image_auto(
        self,
        image: np.ndarray,
        preset_name: Optional[str] = None,
        custom_coords: Optional[Tuple[int, int, int, int]] = None,
        auto_gain: bool = True,
        manual_gain: float = 1.0,
        harmonize: bool = True,
        edge_repair: bool = True
    ) -> Tuple[np.ndarray, WatermarkHit]:
        """
        Giao diện xóa ảnh cao cấp:
        Tự động nhận diện hoặc nhận tọa độ tùy chỉnh, áp dụng thuật toán hòa trộn sạch 100%.
        """
        H, W = image.shape[:2]

        if custom_coords is not None:
            cx, cy, cw, ch = custom_coords
            tpl_name = "gemini_36_48.png" if cw <= 48 else "gemini_38_96.png"
            amap = self.get_alpha_map(tpl_name, cw, ch)
            if amap is None:
                amap = np.ones((ch, cw), dtype=np.float32) * 0.30
            cleaned = self.remove_watermark_seamless(
                image, amap, cx, cy,
                auto_gain=auto_gain, manual_gain=manual_gain,
                harmonize=harmonize, edge_repair=edge_repair
            )
            hit = WatermarkHit(True, tpl_name, 1.0, cx, cy, cw, ch, "custom", W - cx - cw, H - cy - ch)
            return cleaned, hit

        if preset_name and preset_name in self.PRESETS:
            p = self.PRESETS[preset_name]
            amap = self.get_alpha_map(p.template_name, p.width, p.height)
            px = W - p.margin_right - p.width
            py = H - p.margin_bottom - p.height
            cleaned = self.remove_watermark_seamless(
                image, amap, px, py,
                auto_gain=auto_gain, manual_gain=manual_gain,
                harmonize=harmonize, edge_repair=edge_repair
            )
            hit = WatermarkHit(True, p.template_name, 1.0, px, py, p.width, p.height, preset_name, p.margin_right, p.margin_bottom)
            return cleaned, hit

        # Auto Detect
        hit = self.detect_image_watermark(image)
        if not hit.found:
            fallback = "gemini38_2k" if (W > 1024 and H > 1024) else "gemini36_flash"
            return self.remove_image_auto(
                image, preset_name=fallback,
                auto_gain=auto_gain, manual_gain=manual_gain,
                harmonize=harmonize, edge_repair=edge_repair
            )

        amap = self.get_alpha_map(hit.template_name, hit.width, hit.height)
        cleaned = self.remove_watermark_seamless(
            image, amap, hit.x, hit.y,
            auto_gain=auto_gain, manual_gain=manual_gain,
            harmonize=harmonize, edge_repair=edge_repair
        )
        return cleaned, hit


def strip_image_provenance_metadata(file_path: str) -> bool:
    """Xóa sạch hoàn toàn metadata AI, C2PA, PNG text chunks và EXIF markers."""
    try:
        from PIL import Image
        img = Image.open(file_path)
        data = list(img.getdata())
        clean_img = Image.new(img.mode, img.size)
        clean_img.putdata(data)
        clean_img.save(file_path)
        return True
    except Exception:
        return False


# =============================================================================
# 3. TIẾN TRÌNH XỬ LÝ HÀNG LOẠT & GIAO DIỆN ĐỒ HỌA PYQT6
# =============================================================================

class BatchImageWorker(QThread):
    file_progress_sig = pyqtSignal(int, int, str, str)  # index, total, filename, status
    batch_finished_sig = pyqtSignal(int, int)  # success_count, fail_count

    def __init__(self, engine: GeminiWatermarkEngine, files: list, out_dir_mode: str,
                 custom_out_dir: str, preset: str, auto_gain: bool, manual_gain: float,
                 harmonize: bool, edge_repair: bool, strip_meta: bool):
        super().__init__()
        self.engine = engine
        self.files = files
        self.out_dir_mode = out_dir_mode  # 'subfolder' or 'custom'
        self.custom_out_dir = custom_out_dir
        self.preset = preset
        self.auto_gain = auto_gain
        self.manual_gain = manual_gain
        self.harmonize = harmonize
        self.edge_repair = edge_repair
        self.strip_meta = strip_meta
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        total = len(self.files)
        success = 0
        failed = 0

        for idx, fpath in enumerate(self.files):
            if self._is_cancelled:
                break

            fname = os.path.basename(fpath)
            fdir = os.path.dirname(fpath)
            base, ext = os.path.splitext(fname)

            if self.out_dir_mode == "overwrite":
                out_file = fpath
            elif self.out_dir_mode == "custom" and self.custom_out_dir:
                target_dir = self.custom_out_dir
                os.makedirs(target_dir, exist_ok=True)
                out_file = os.path.join(target_dir, f"{base}_clean{ext}")
            else:
                target_dir = os.path.join(fdir, "gemini_cleaned")
                os.makedirs(target_dir, exist_ok=True)
                out_file = os.path.join(target_dir, f"{base}_clean{ext}")

            self.file_progress_sig.emit(idx, total, fname, "Đang xử lý...")

            try:
                img = imread_unicode(fpath)
                if img is None:
                    failed += 1
                    self.file_progress_sig.emit(idx, total, fname, "Lỗi đọc ảnh")
                    continue

                cleaned, hit = self.engine.remove_image_auto(
                    img,
                    preset_name=self.preset if self.preset != "auto" else None,
                    auto_gain=self.auto_gain,
                    manual_gain=self.manual_gain,
                    harmonize=self.harmonize,
                    edge_repair=self.edge_repair
                )

                if not imwrite_unicode(out_file, cleaned):
                    failed += 1
                    self.file_progress_sig.emit(idx, total, fname, "Lỗi ghi file")
                    continue

                if self.strip_meta:
                    strip_image_provenance_metadata(out_file)

                success += 1
                self.file_progress_sig.emit(idx, total, fname, "Đã xóa sạch")
            except Exception as e:
                failed += 1
                self.file_progress_sig.emit(idx, total, fname, f"Lỗi: {str(e)[:30]}")

        self.batch_finished_sig.emit(success, failed)


class GeminiRemoverGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Xóa Logo - Tác giả: Lâm Chủ Bảo Toàn")
        self.resize(1180, 820)
        self.setMinimumSize(800, 560)

        self.engine = GeminiWatermarkEngine()
        self.current_input_path = ""
        self.current_image = None
        self.current_cleaned_image = None
        self.current_hit = None
        self.batch_worker = None
        self.batch_files = []

        self.init_ui()
        self.apply_dark_theme()

    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # Tab Widget
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # Tab 1: Xử lý 1 ảnh
        tab_single = QWidget()
        self.setup_single_tab(tab_single)
        self.tabs.addTab(tab_single, "✦ Xử lý Từng Ảnh (Preview Before / After)")

        # Tab 2: Xử lý hàng loạt
        tab_batch = QWidget()
        self.setup_batch_tab(tab_batch)
        self.tabs.addTab(tab_batch, "⚡ Xử lý Hàng loạt (Thư mục & Tập truyện)")

        # Tab 3: Giới thiệu & Thuật toán
        tab_about = QWidget()
        self.setup_about_tab(tab_about)
        self.tabs.addTab(tab_about, "ℹ Giới thiệu & Thuật toán Hòa trộn")

    # ================= TAB 1: SINGLE IMAGE =================
    def setup_single_tab(self, parent):
        layout = QVBoxLayout(parent)
        layout.setSpacing(10)

        # Top File Picker
        file_box = QGroupBox("Chọn file ảnh đầu vào (Kéo thả ảnh trực tiếp vào giao diện)")
        file_layout = QHBoxLayout(file_box)
        self.txt_input = QLineEdit()
        self.txt_input.setPlaceholderText("Kéo thả hoặc chọn file ảnh (.png, .jpg, .jpeg, .webp, .bmp)...")
        self.txt_input.setReadOnly(True)
        btn_browse = QPushButton("📁 Chọn Ảnh...")
        btn_browse.clicked.connect(self.choose_single_file)
        file_layout.addWidget(self.txt_input)
        file_layout.addWidget(btn_browse)
        layout.addWidget(file_box)

        # Splitter: Preview (Left) and Settings (Right)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter, 1)

        # Left Preview Panel
        preview_widget = QWidget()
        preview_layout = QVBoxLayout(preview_widget)
        preview_layout.setContentsMargins(0, 0, 0, 0)

        preview_header = QHBoxLayout()
        preview_header.addWidget(QLabel("<b>So sánh vùng Watermark: Gốc vs Đã hòa trộn xóa sạch:</b>"))
        self.lbl_detect_info = QLabel("Chưa nạp ảnh")
        self.lbl_detect_info.setStyleSheet("color: #89b4fa; font-weight: bold;")
        preview_header.addStretch()
        preview_header.addWidget(self.lbl_detect_info)
        preview_layout.addLayout(preview_header)

        # Preview Labels
        preview_boxes = QHBoxLayout()
        self.lbl_preview_orig = QLabel("Kéo thả ảnh vào đây để xem trước")
        self.lbl_preview_orig.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_preview_orig.setStyleSheet(
            "background: #181825; border: 1px dashed #45475a; border-radius: 8px; color: #a6adc8;"
        )
        self.lbl_preview_orig.setMinimumSize(280, 280)

        self.lbl_preview_clean = QLabel("Kết quả hòa trộn tự nhiên")
        self.lbl_preview_clean.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_preview_clean.setStyleSheet(
            "background: #181825; border: 1px dashed #a6e3a1; border-radius: 8px; color: #a6e3a1;"
        )
        self.lbl_preview_clean.setMinimumSize(280, 280)

        preview_boxes.addWidget(self.lbl_preview_orig, 1)
        preview_boxes.addWidget(self.lbl_preview_clean, 1)
        preview_layout.addLayout(preview_boxes, 1)

        # Preview view mode
        view_mode_layout = QHBoxLayout()
        view_mode_layout.addWidget(QLabel("Chế độ xem trước:"))
        self.rb_view_crop = QRadioButton("Phóng to vùng Watermark (Khuyến nghị)")
        self.rb_view_full = QRadioButton("Xem toàn bộ khung ảnh")
        self.rb_view_crop.setChecked(True)
        self.rb_view_crop.toggled.connect(self.refresh_preview_display)
        view_mode_layout.addWidget(self.rb_view_crop)
        view_mode_layout.addWidget(self.rb_view_full)
        view_mode_layout.addStretch()
        preview_layout.addLayout(view_mode_layout)

        splitter.addWidget(preview_widget)

        # Right Settings Panel
        settings_scroll = QScrollArea()
        settings_scroll.setWidgetResizable(True)
        settings_widget = QWidget()
        settings_layout = QVBoxLayout(settings_widget)
        settings_layout.setSpacing(10)

        # Group 1: Preset & Coordinates
        grp_preset = QGroupBox("Mẫu Watermark & Tọa độ")
        grp_preset_layout = QVBoxLayout(grp_preset)

        lbl_p = QLabel("Mẫu nhận diện (Preset):")
        self.cmb_preset = QComboBox()
        self.cmb_preset.addItem("🔍 Auto Detect (Tự động nhận diện)", "auto")
        for key, p in self.engine.PRESETS.items():
            self.cmb_preset.addItem(f"{p.description}", key)
        self.cmb_preset.currentIndexChanged.connect(self.on_settings_changed)
        grp_preset_layout.addWidget(lbl_p)
        grp_preset_layout.addWidget(self.cmb_preset)

        self.chk_custom_rect = QCheckBox("Chỉ định tọa độ thủ công (Custom Rect)")
        self.chk_custom_rect.toggled.connect(self.on_custom_rect_toggled)
        grp_preset_layout.addWidget(self.chk_custom_rect)

        coords_layout = QHBoxLayout()
        self.spn_x = QSpinBox(); self.spn_x.setRange(0, 10000); self.spn_x.setPrefix("X: ")
        self.spn_y = QSpinBox(); self.spn_y.setRange(0, 10000); self.spn_y.setPrefix("Y: ")
        self.spn_w = QSpinBox(); self.spn_w.setRange(10, 500); self.spn_w.setValue(48); self.spn_w.setPrefix("W: ")
        self.spn_h = QSpinBox(); self.spn_h.setRange(10, 500); self.spn_h.setValue(48); self.spn_h.setPrefix("H: ")
        for spn in [self.spn_x, self.spn_y, self.spn_w, self.spn_h]:
            spn.valueChanged.connect(self.on_settings_changed)
        coords_layout.addWidget(self.spn_x)
        coords_layout.addWidget(self.spn_y)
        coords_layout.addWidget(self.spn_w)
        coords_layout.addWidget(self.spn_h)
        grp_preset_layout.addLayout(coords_layout)
        self.enable_coords_inputs(False)

        settings_layout.addWidget(grp_preset)

        # Group 2: Seamless Blending & Optimization
        grp_tune = QGroupBox("Tối ưu hóa hòa trộn môi trường xung quanh")
        grp_tune_layout = QVBoxLayout(grp_tune)

        self.chk_auto_gain = QCheckBox("Tự động cân chỉnh Alpha Gain thích ứng (Auto-Gain)")
        self.chk_auto_gain.setChecked(True)
        self.chk_auto_gain.setToolTip("Tự động phân tích màu nền xung quanh để tính toán hệ số trừ alpha chính xác, triệt tiêu hoàn toàn bóng tối hoặc đốm mờ.")
        self.chk_auto_gain.toggled.connect(self.on_auto_gain_toggled)
        grp_tune_layout.addWidget(self.chk_auto_gain)

        # Manual Gain Slider
        gain_layout = QHBoxLayout()
        self.lbl_gain_val = QLabel("1.00x")
        self.sld_gain = QSlider(Qt.Orientation.Horizontal)
        self.sld_gain.setRange(40, 140)
        self.sld_gain.setValue(100)
        self.sld_gain.setEnabled(False)  # Disabled if auto_gain is True
        self.sld_gain.valueChanged.connect(self.on_gain_changed)
        gain_layout.addWidget(QLabel("Alpha Gain thủ công:"))
        gain_layout.addWidget(self.sld_gain)
        gain_layout.addWidget(self.lbl_gain_val)
        grp_tune_layout.addLayout(gain_layout)

        self.chk_harmonize = QCheckBox("Hòa trộn màu sắc & Ánh sáng môi trường (Harmonization)")
        self.chk_harmonize.setChecked(True)
        self.chk_harmonize.setToolTip("Cân bằng sắc độ và độ sáng DC chuyển tiếp mượt mà theo kênh alpha, không để lại bất kỳ ranh giới chỉnh sửa nào.")
        self.chk_harmonize.toggled.connect(self.on_settings_changed)
        grp_tune_layout.addWidget(self.chk_harmonize)

        self.chk_edge_repair = QCheckBox("Khử viền gợn sóng nén JPEG (Edge Ringing Repair)")
        self.chk_edge_repair.setChecked(True)
        self.chk_edge_repair.setToolTip("Sử dụng Telea inpainting trên dải biên mỏng ngoài cùng để xóa sạch hiện tượng nén artifact của ảnh gốc.")
        self.chk_edge_repair.toggled.connect(self.on_settings_changed)
        grp_tune_layout.addWidget(self.chk_edge_repair)

        self.chk_strip_meta = QCheckBox("Xóa sạch Metadata AI (C2PA, EXIF, PNG chunks)")
        self.chk_strip_meta.setChecked(True)
        self.chk_strip_meta.setToolTip("Tẩy sạch toàn bộ các dấu vết định danh ảnh do AI tạo ra.")
        grp_tune_layout.addWidget(self.chk_strip_meta)

        settings_layout.addWidget(grp_tune)

        # Output Path
        grp_out = QGroupBox("File đích lưu kết quả")
        out_layout = QHBoxLayout(grp_out)
        self.txt_output = QLineEdit()
        self.txt_output.setPlaceholderText("Tự động sinh tên file kết quả...")
        btn_use_orig = QPushButton("🔄 Dùng File Gốc")
        btn_use_orig.setToolTip("Điền đường dẫn file gốc vào ô để lưu đè")
        btn_use_orig.clicked.connect(self.set_output_as_original)
        btn_out = QPushButton("📁 Lưu thành...")
        btn_out.clicked.connect(self.choose_output_file)
        out_layout.addWidget(self.txt_output)
        out_layout.addWidget(btn_use_orig)
        out_layout.addWidget(btn_out)
        settings_layout.addWidget(grp_out)

        # Process Buttons
        action_layout = QHBoxLayout()
        action_layout.setSpacing(10)

        self.btn_overwrite = QPushButton("💾 LƯU ĐÈ FILE GỐC")
        self.btn_overwrite.setFixedHeight(46)
        self.btn_overwrite.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_overwrite.setStyleSheet(
            "background-color: #fab387; color: #11111b; font-weight: bold; font-size: 13px; border-radius: 6px;"
        )
        self.btn_overwrite.setToolTip("Xóa logo và ghi đè trực tiếp kết quả lên file ảnh gốc hiện tại.")
        self.btn_overwrite.clicked.connect(self.save_overwrite_image)

        self.btn_process = QPushButton("🚀 LƯU THÀNH FILE MỚI")
        self.btn_process.setFixedHeight(46)
        self.btn_process.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_process.setStyleSheet(
            "background-color: #89b4fa; color: #11111b; font-weight: bold; font-size: 13px; border-radius: 6px;"
        )
        self.btn_process.setToolTip("Lưu kết quả ra file mới theo đường dẫn đã chọn ở trên.")
        self.btn_process.clicked.connect(self.save_single_clean_image)

        action_layout.addWidget(self.btn_overwrite, 1)
        action_layout.addWidget(self.btn_process, 1)
        settings_layout.addLayout(action_layout)

        self.lbl_status = QLabel("Sẵn sàng. Kéo thả ảnh hoặc bấm 'Chọn Ảnh...' để bắt đầu.")
        self.lbl_status.setStyleSheet("color: #a6adc8;")
        settings_layout.addWidget(self.lbl_status)

        settings_scroll.setWidget(settings_widget)
        splitter.addWidget(settings_scroll)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        # Enable drag-drop
        parent.setAcceptDrops(True)
        parent.dragEnterEvent = self.dragEnterEvent
        parent.dropEvent = self.dropEvent

    # ================= TAB 2: BATCH PROCESSING =================
    def setup_batch_tab(self, parent):
        layout = QVBoxLayout(parent)
        layout.setSpacing(10)

        # Folder Picker
        dir_box = QGroupBox("Chọn thư mục chứa ảnh cần xử lý hàng loạt")
        dir_layout = QVBoxLayout(dir_box)

        dir_row = QHBoxLayout()
        self.txt_batch_dir = QLineEdit()
        self.txt_batch_dir.setPlaceholderText("Chọn thư mục truyện hoặc thư mục ảnh cần xóa logo...")
        btn_b_dir = QPushButton("📁 Chọn Thư Mục...")
        btn_b_dir.clicked.connect(self.choose_batch_dir)
        dir_row.addWidget(self.txt_batch_dir)
        dir_row.addWidget(btn_b_dir)
        dir_layout.addLayout(dir_row)

        opts_row = QHBoxLayout()
        self.chk_recursive = QCheckBox("Quét đệ quy các thư mục con (ví dụ: quét các tập truyện / dulieuedit)")
        self.chk_recursive.setChecked(True)
        self.chk_recursive.toggled.connect(self.on_recursive_toggled)
        opts_row.addWidget(self.chk_recursive)
        opts_row.addStretch()
        dir_layout.addLayout(opts_row)

        layout.addWidget(dir_box)

        # Output Mode
        out_mode_box = QGroupBox("Nơi lưu ảnh kết quả")
        out_mode_layout = QVBoxLayout(out_mode_box)

        self.rb_out_overwrite = QRadioButton("💾 Ghi đè trực tiếp lên các file ảnh gốc (Lưu đè - Rất tiện cho dulieuedit)")
        self.rb_out_subfolder = QRadioButton("📁 Tạo thư mục con 'gemini_cleaned' bên trong từng thư mục gốc")
        self.rb_out_custom = QRadioButton("📂 Lưu tất cả ảnh đã làm sạch vào một thư mục chung riêng biệt:")
        self.rb_out_overwrite.setChecked(True)

        self.bg_out_mode = QButtonGroup(self)
        self.bg_out_mode.addButton(self.rb_out_overwrite)
        self.bg_out_mode.addButton(self.rb_out_subfolder)
        self.bg_out_mode.addButton(self.rb_out_custom)
        self.rb_out_custom.toggled.connect(self.on_out_mode_toggled)

        out_mode_layout.addWidget(self.rb_out_overwrite)
        out_mode_layout.addWidget(self.rb_out_subfolder)
        out_mode_layout.addWidget(self.rb_out_custom)

        custom_row = QHBoxLayout()
        self.txt_batch_out_dir = QLineEdit()
        self.txt_batch_out_dir.setPlaceholderText("Chọn thư mục xuất ảnh...")
        self.txt_batch_out_dir.setEnabled(False)
        self.btn_b_out_dir = QPushButton("📁 Đổi Thư Mục...")
        self.btn_b_out_dir.setEnabled(False)
        self.btn_b_out_dir.clicked.connect(self.choose_batch_out_dir)
        custom_row.addWidget(self.txt_batch_out_dir)
        custom_row.addWidget(self.btn_b_out_dir)
        out_mode_layout.addLayout(custom_row)

        layout.addWidget(out_mode_box)

        # Table of files
        self.tbl_batch = QTableWidget(0, 4)
        self.tbl_batch.setHorizontalHeaderLabels(["Tên File", "Thư mục chứa", "Dung lượng", "Trạng thái"])
        self.tbl_batch.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.tbl_batch.horizontalHeader().resizeSection(0, 220)
        self.tbl_batch.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tbl_batch.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tbl_batch.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.tbl_batch, 1)

        # Batch actions
        batch_ctrl = QHBoxLayout()
        self.btn_batch_start = QPushButton("⚡ BẮT ĐẦU XÓA HÀNG LOẠT TOÀN BỘ ẢNH")
        self.btn_batch_start.setFixedHeight(44)
        self.btn_batch_start.setStyleSheet(
            "background-color: #a6e3a1; color: #11111b; font-weight: bold; font-size: 14px; border-radius: 6px;"
        )
        self.btn_batch_start.clicked.connect(self.start_batch_process)

        self.btn_batch_cancel = QPushButton("⛔ Dừng")
        self.btn_batch_cancel.setFixedHeight(44)
        self.btn_batch_cancel.setEnabled(False)
        self.btn_batch_cancel.setStyleSheet(
            "background-color: #f38ba8; color: #11111b; font-weight: bold; border-radius: 6px;"
        )
        self.btn_batch_cancel.clicked.connect(self.cancel_batch_process)

        batch_ctrl.addWidget(self.btn_batch_start, 3)
        batch_ctrl.addWidget(self.btn_batch_cancel, 1)
        layout.addLayout(batch_ctrl)

        self.batch_prog = QProgressBar()
        self.batch_prog.setFixedHeight(18)
        self.lbl_batch_status = QLabel("Chưa chọn danh sách ảnh.")
        self.lbl_batch_status.setStyleSheet("color: #a6adc8;")
        layout.addWidget(self.batch_prog)
        layout.addWidget(self.lbl_batch_status)

    # ================= TAB 3: ABOUT =================
    def setup_about_tab(self, parent):
        layout = QVBoxLayout(parent)
        txt = QTextEdit()
        txt.setReadOnly(True)
        txt.setHtml("""
        <div style='font-family: Segoe UI, sans-serif; line-height: 1.6; color: #cdd6f4;'>
            <h2 style='color: #89b4fa;'>Gemini Image Watermark Remover (Local Edition)</h2>
            <p>Công cụ chuyên dụng xóa vĩnh viễn watermark Google Gemini trên hình ảnh bằng kỹ thuật <b>Reverse Alpha Blending kết hợp Hòa trộn Môi trường Tự nhiên (Contextual Harmonization)</b>. Không sử dụng AI vẽ bậy, không làm mờ, không để lại bất kỳ đốm tối hay bóng mờ nào.</p>
            
            <h3 style='color: #a6e3a1;'>1. Nguyên lý Đảo ngược Kênh Trong Suốt (Reverse Alpha Blending)</h3>
            <p>Google Gemini phủ watermark trắng (giá trị pixel = 255) lên ảnh bằng công thức pha trộn:</p>
            <div style='background: #181825; padding: 10px; border-radius: 6px; font-family: Consolas;'>
                <b>Pixel_kết_quả = (α × 255) + (1 - α) × Pixel_gốc</b>
            </div>
            <p>Bằng cách đảo ngược công thức với bản đồ alpha α chuẩn hóa theo từng model:</p>
            <div style='background: #181825; padding: 10px; border-radius: 6px; font-family: Consolas; color: #a6e3a1;'>
                <b>Pixel_gốc = (Pixel_kết_quả - α × 255) / (1 - α)</b>
            </div>

            <h3 style='color: #f9e2af;'>2. Cơ chế Hòa trộn Môi trường Xung Quanh (Không để lại dấu vết)</h3>
            <ul>
                <li><b>Tự động cân chỉnh Alpha Gain thích ứng (Auto-Gain):</b> Tùy từng bức ảnh và độ sáng nền, độ mờ của logo Gemini có thể thay đổi nhẹ (~0.28 đến 0.51). Thuật toán tự động đo màu sắc biên xung quanh (15-20px) và tối ưu hóa hệ số α sao cho sai lệch màu giữa vùng xóa và nền xung quanh đạt cực tiểu.</li>
                <li><b>Hòa trộn ánh sáng DC (Illumination Harmonization):</b> Triệt tiêu triệt để hiện tượng đốm tối (dark halo) hoặc bóng trắng (ghosting) bằng cách hòa sắc mượt mà với tông màu môi trường xung quanh.</li>
                <li><b>Khử viền nén JPEG (Telea Edge Ringing Repair):</b> Vùng rìa ngoài cùng (dải alpha 0.005 - 0.14) chịu ảnh hưởng của thuật toán nén JPEG của Google, được làm mềm và nối tiếp mượt mà vào ảnh nền.</li>
                <li><b>Xóa sạch Metadata & C2PA:</b> Loại bỏ mọi dấu vết xác thực nguồn gốc AI khỏi tập tin ảnh.</li>
            </ul>

            <h3 style='color: #cba6f7;'>3. Hỗ trợ tất cả các thế hệ Gemini:</h3>
            <ul>
                <li>✓ <b>Gemini 3.6 & 3.8 Flash:</b> Logo hình thoi 48px, lề chuẩn 96,96.</li>
                <li>✓ <b>Gemini 3.8 2K / Ảnh lớn:</b> Logo hình thoi 96px, lề chuẩn 192,192.</li>
                <li>✓ <b>Gemini 3.5:</b> Logo hình thoi 36px, lề chuẩn 84,84.</li>
                <li>✓ <b>Gemini V1 Cổ điển:</b> Logo ngôi sao Sparkle 48px và 96px.</li>
            </ul>
        </div>
        """)
        layout.addWidget(txt)

    def apply_dark_theme(self):
        style = """
        QMainWindow {
            background-color: #1e1e2e;
        }
        QWidget {
            color: #cdd6f4;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            font-size: 12px;
        }
        QTabWidget::pane {
            border: 1px solid #313244;
            background-color: #1e1e2e;
            border-radius: 6px;
        }
        QTabBar::tab {
            background: #181825;
            color: #a6adc8;
            padding: 8px 16px;
            margin-right: 4px;
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
        }
        QTabBar::tab:selected {
            background: #313244;
            color: #89b4fa;
            font-weight: bold;
        }
        QGroupBox {
            border: 1px solid #313244;
            border-radius: 6px;
            margin-top: 12px;
            padding-top: 14px;
            font-weight: bold;
            color: #89b4fa;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 4px;
        }
        QLineEdit, QComboBox, QSpinBox, QTextEdit, QTableWidget {
            background-color: #181825;
            border: 1px solid #313244;
            border-radius: 4px;
            padding: 5px;
            color: #cdd6f4;
        }
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
            border: 1px solid #89b4fa;
        }
        QPushButton {
            background-color: #313244;
            border: 1px solid #45475a;
            border-radius: 4px;
            padding: 6px 14px;
            color: #cdd6f4;
            font-weight: 500;
        }
        QPushButton:hover {
            background-color: #45475a;
        }
        QPushButton:pressed {
            background-color: #585b70;
        }
        QProgressBar {
            background-color: #181825;
            border: 1px solid #313244;
            border-radius: 4px;
            text-align: center;
            color: #cdd6f4;
        }
        QProgressBar::chunk {
            background-color: #89b4fa;
            border-radius: 3px;
        }
        QSlider::groove:horizontal {
            height: 6px;
            background: #313244;
            border-radius: 3px;
        }
        QSlider::handle:horizontal {
            background: #89b4fa;
            width: 14px;
            margin-top: -4px;
            margin-bottom: -4px;
            border-radius: 7px;
        }
        QCheckBox, QRadioButton {
            color: #cdd6f4;
        }
        QCheckBox::indicator, QRadioButton::indicator {
            width: 16px;
            height: 16px;
            border-radius: 3px;
            border: 1px solid #45475a;
            background: #181825;
        }
        QRadioButton::indicator {
            border-radius: 8px;
        }
        QCheckBox::indicator:checked, QRadioButton::indicator:checked {
            background-color: #89b4fa;
            border-color: #89b4fa;
        }
        """
        self.setStyleSheet(style)

    # ================= LOGIC TAB 1 =================
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if os.path.isfile(path):
                ext = os.path.splitext(path)[1].lower()
                if ext in IMAGE_EXTS:
                    self.load_single_image(path)
                    self.tabs.setCurrentIndex(0)
                else:
                    QMessageBox.warning(self, "Thông báo", f"Chỉ hỗ trợ file ảnh ({', '.join(sorted(IMAGE_EXTS))})")
            elif os.path.isdir(path):
                self.load_batch_dir(path)
                self.tabs.setCurrentIndex(1)

    def choose_single_file(self):
        filter_str = "Ảnh (*.png *.jpg *.jpeg *.webp *.bmp *.tiff);;Tất cả (*.*)"
        path, _ = QFileDialog.getOpenFileName(self, "Chọn file ảnh", "", filter_str)
        if path:
            self.load_single_image(path)

    def load_single_image(self, path: str):
        self.current_input_path = path
        self.txt_input.setText(path)
        base, ext = os.path.splitext(path)
        out_path = f"{base}_clean{ext}"
        self.txt_output.setText(out_path)

        img = imread_unicode(path)
        if img is None:
            QMessageBox.critical(self, "Lỗi", f"Không thể đọc ảnh: {path}")
            return

        self.current_image = img
        self.update_single_preview()

    def update_single_preview(self):
        if self.current_image is None:
            return

        img = self.current_image
        H, W = img.shape[:2]

        preset_key = self.cmb_preset.currentData()
        preset_name = None if preset_key == "auto" else preset_key

        custom_coords = None
        if self.chk_custom_rect.isChecked():
            custom_coords = (self.spn_x.value(), self.spn_y.value(), self.spn_w.value(), self.spn_h.value())

        auto_gain = self.chk_auto_gain.isChecked()
        manual_gain = self.sld_gain.value() / 100.0
        harmonize = self.chk_harmonize.isChecked()
        edge_repair = self.chk_edge_repair.isChecked()

        # Thực thi xóa và hòa trộn
        cleaned, hit = self.engine.remove_image_auto(
            img,
            preset_name=preset_name,
            custom_coords=custom_coords,
            auto_gain=auto_gain,
            manual_gain=manual_gain,
            harmonize=harmonize,
            edge_repair=edge_repair
        )
        self.current_cleaned_image = cleaned
        self.current_hit = hit

        score_text = f"{hit.score*100:.1f}%" if hit.score >= 0 else "N/A"
        self.lbl_detect_info.setText(
            f"Mẫu: {hit.template_name} | Vị trí: ({hit.x}, {hit.y}) | Kích thước: {hit.width}x{hit.height} | Độ tin cậy: {score_text}"
        )
        self.lbl_status.setText(f"Đã phát hiện và làm sạch watermark: {hit.preset_name or 'Auto'}")

        self.refresh_preview_display()

    def refresh_preview_display(self):
        if self.current_image is None or self.current_cleaned_image is None or self.current_hit is None:
            return

        img = self.current_image
        cleaned = self.current_cleaned_image
        hit = self.current_hit
        H, W = img.shape[:2]

        if self.rb_view_crop.isChecked():
            # Phóng to vùng watermark + lề biên 25px
            pad = 25
            x1 = max(0, hit.x - pad)
            y1 = max(0, hit.y - pad)
            x2 = min(W, hit.x + hit.width + pad)
            y2 = min(H, hit.y + hit.height + pad)

            if x2 > x1 and y2 > y1:
                crop_orig = img[y1:y2, x1:x2].copy()
                # Bao viền trực tiếp theo đúng hình dáng ngôi sao/hình thoi Gemini (Contour-based)
                amap_preview = self.engine.get_alpha_map(hit.template_name, hit.width, hit.height)
                drew_contour = False
                if amap_preview is not None:
                    star_mask = (amap_preview > 0.025).astype(np.uint8) * 255
                    contours, _ = cv2.findContours(star_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    for cnt in contours:
                        cnt_shifted = cnt + [hit.x - x1, hit.y - y1]
                        cv2.drawContours(crop_orig, [cnt_shifted], -1, (0, 0, 255), 2, cv2.LINE_AA)
                        drew_contour = True

                if not drew_contour:
                    cv2.rectangle(
                        crop_orig,
                        (hit.x - x1, hit.y - y1),
                        (hit.x - x1 + hit.width, hit.y - y1 + hit.height),
                        (0, 0, 255), 1
                    )
                crop_clean = cleaned[y1:y2, x1:x2]

                self.show_image_on_label(crop_orig, self.lbl_preview_orig)
                self.show_image_on_label(crop_clean, self.lbl_preview_clean)
                return

        # Xem toàn bộ khung ảnh
        self.show_image_on_label(img, self.lbl_preview_orig)
        self.show_image_on_label(cleaned, self.lbl_preview_clean)

    def show_image_on_label(self, cv_img: np.ndarray, label: QLabel):
        h, w = cv_img.shape[:2]
        rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
        qimg = QImage(rgb.data, w, h, w * 3, QImage.Format.Format_RGB888)
        pix = QPixmap.fromImage(qimg)
        scaled_pix = pix.scaled(
            label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        label.setPixmap(scaled_pix)

    def on_settings_changed(self):
        if self.current_image is not None:
            self.update_single_preview()

    def on_auto_gain_toggled(self, checked: bool):
        self.sld_gain.setEnabled(not checked)
        self.on_settings_changed()

    def on_gain_changed(self, val: int):
        self.lbl_gain_val.setText(f"{val/100:.2f}x")
        if not self.chk_auto_gain.isChecked():
            self.on_settings_changed()

    def on_custom_rect_toggled(self, checked: bool):
        self.enable_coords_inputs(checked)
        self.on_settings_changed()

    def enable_coords_inputs(self, enable: bool):
        self.spn_x.setEnabled(enable)
        self.spn_y.setEnabled(enable)
        self.spn_w.setEnabled(enable)
        self.spn_h.setEnabled(enable)

    def choose_output_file(self):
        path, _ = QFileDialog.getSaveFileName(self, "Lưu file ảnh kết quả", self.txt_output.text())
        if path:
            self.txt_output.setText(path)

    def set_output_as_original(self):
        if self.current_input_path:
            self.txt_output.setText(self.current_input_path)
            self.lbl_status.setText(f"Đã đặt đường dẫn đích thành file gốc: {os.path.basename(self.current_input_path)}")
        else:
            QMessageBox.information(self, "Thông báo", "Vui lòng chọn hoặc kéo thả một file ảnh trước.")

    def save_overwrite_image(self):
        if self.current_cleaned_image is None or not self.current_input_path:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn ảnh đầu vào trước.")
            return

        if not os.path.exists(self.current_input_path):
            QMessageBox.critical(self, "Lỗi", f"Không tìm thấy file gốc:\n{self.current_input_path}")
            return

        fname = os.path.basename(self.current_input_path)
        reply = QMessageBox.question(
            self,
            "Xác nhận ghi đè file gốc",
            f"Bạn có chắc chắn muốn xóa logo và LƯU ĐÈ trực tiếp lên file gốc?\n\n📄 File: {fname}\n📁 Thư mục: {os.path.dirname(self.current_input_path)}\n\n⚠️ Lưu ý: File ảnh gốc sẽ được thay thế bằng bản sạch không còn logo.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        ok = imwrite_unicode(self.current_input_path, self.current_cleaned_image)
        if not ok:
            QMessageBox.critical(self, "Lỗi", f"Không thể ghi đè file:\n{self.current_input_path}")
            return

        if self.chk_strip_meta.isChecked():
            strip_image_provenance_metadata(self.current_input_path)

        self.current_image = self.current_cleaned_image.copy()
        self.lbl_status.setText(f"✓ Đã lưu đè thành công lên file gốc: {fname}")
        QMessageBox.information(
            self, "Thành công",
            f"Đã xóa sạch logo và LƯU ĐÈ trực tiếp lên file gốc thành công!\n\n📄 {self.current_input_path}"
        )

    def save_single_clean_image(self):
        if self.current_cleaned_image is None:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn ảnh đầu vào trước.")
            return

        outp = self.txt_output.text().strip()
        if not outp:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chỉ định đường dẫn lưu kết quả.")
            return

        ok = imwrite_unicode(outp, self.current_cleaned_image)
        if not ok:
            QMessageBox.critical(self, "Lỗi", f"Không thể lưu file tới:\n{outp}")
            return

        if self.chk_strip_meta.isChecked():
            strip_image_provenance_metadata(outp)

        self.lbl_status.setText(f"Đã lưu ảnh thành công: {os.path.basename(outp)}")
        QMessageBox.information(
            self, "Thành công",
            f"Đã xóa logo và hòa trộn môi trường tự nhiên thành công!\n\nFile lưu tại:\n{outp}"
        )

    # ================= LOGIC TAB 2: BATCH =================
    def choose_batch_dir(self):
        path = QFileDialog.getExistingDirectory(self, "Chọn thư mục chứa ảnh")
        if path:
            self.load_batch_dir(path)

    def choose_batch_out_dir(self):
        path = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu kết quả")
        if path:
            self.txt_batch_out_dir.setText(path)

    def on_recursive_toggled(self):
        d = self.txt_batch_dir.text().strip()
        if d and os.path.isdir(d):
            self.load_batch_dir(d)

    def on_out_mode_toggled(self, checked: bool):
        is_custom = self.rb_out_custom.isChecked()
        self.txt_batch_out_dir.setEnabled(is_custom)
        self.btn_b_out_dir.setEnabled(is_custom)

    def load_batch_dir(self, dir_path: str):
        self.txt_batch_dir.setText(dir_path)

        all_files = []
        is_rec = self.chk_recursive.isChecked()

        if is_rec:
            for root, _, files in os.walk(dir_path):
                # Bỏ qua thư mục kết quả đã tạo trước đó
                if "gemini_cleaned" in root:
                    continue
                for f in files:
                    ext = os.path.splitext(f)[1].lower()
                    if ext in IMAGE_EXTS:
                        all_files.append(os.path.join(root, f))
        else:
            for ext in IMAGE_EXTS:
                all_files.extend(glob.glob(os.path.join(dir_path, f"*{ext}")))
                all_files.extend(glob.glob(os.path.join(dir_path, f"*{ext.upper()}")))

        self.batch_files = all_files
        self.tbl_batch.setRowCount(len(all_files))

        for row, fpath in enumerate(all_files):
            fname = os.path.basename(fpath)
            fdir = os.path.dirname(fpath)
            sz_mb = os.path.getsize(fpath) / (1024 * 1024)

            self.tbl_batch.setItem(row, 0, QTableWidgetItem(fname))
            self.tbl_batch.setItem(row, 1, QTableWidgetItem(fdir))
            self.tbl_batch.setItem(row, 2, QTableWidgetItem(f"{sz_mb:.2f} MB"))
            status_item = QTableWidgetItem("Chờ xử lý")
            status_item.setForeground(QColor("#a6adc8"))
            self.tbl_batch.setItem(row, 3, status_item)

        self.lbl_batch_status.setText(f"Đã tìm thấy {len(all_files)} file ảnh trong thư mục.")

    def start_batch_process(self):
        if not self.batch_files:
            QMessageBox.warning(self, "Cảnh báo", "Thư mục không có file ảnh nào.")
            return

        if self.rb_out_overwrite.isChecked():
            out_mode = "overwrite"
            custom_out_dir = ""
            reply = QMessageBox.question(
                self,
                "Xác nhận ghi đè hàng loạt",
                f"Bạn đã chọn chế độ LƯU ĐÈ TRỰC TIẾP lên {len(self.batch_files)} file ảnh gốc.\n\n⚠️ Toàn bộ các file ảnh gốc sẽ được làm sạch logo và ghi đè nội dung mới.\n\nBạn có chắc chắn muốn tiếp tục?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        elif self.rb_out_custom.isChecked():
            out_mode = "custom"
            custom_out_dir = self.txt_batch_out_dir.text().strip()
            if not custom_out_dir:
                QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn thư mục lưu kết quả chung.")
                return
        else:
            out_mode = "subfolder"
            custom_out_dir = ""

        preset_key = self.cmb_preset.currentData()
        preset_name = None if preset_key == "auto" else preset_key
        auto_gain = self.chk_auto_gain.isChecked()
        manual_gain = self.sld_gain.value() / 100.0
        harmonize = self.chk_harmonize.isChecked()
        edge_repair = self.chk_edge_repair.isChecked()
        strip_meta = self.chk_strip_meta.isChecked()

        self.btn_batch_start.setEnabled(False)
        self.btn_batch_cancel.setEnabled(True)
        self.batch_prog.setValue(0)

        self.batch_worker = BatchImageWorker(
            self.engine,
            self.batch_files,
            out_mode,
            custom_out_dir,
            preset_name,
            auto_gain,
            manual_gain,
            harmonize,
            edge_repair,
            strip_meta
        )
        self.batch_worker.file_progress_sig.connect(self.on_batch_file_progress)
        self.batch_worker.batch_finished_sig.connect(self.on_batch_finished)
        self.batch_worker.start()

    def on_batch_file_progress(self, idx, total, fname, status):
        pct = int(((idx + 1) / max(1, total)) * 100)
        self.batch_prog.setValue(pct)
        self.lbl_batch_status.setText(f"Đang xử lý [{idx+1}/{total}]: {fname} - {status}")

        if idx < self.tbl_batch.rowCount():
            item = QTableWidgetItem(status)
            if "Đã xóa" in status or status == "Hoàn tất":
                item.setForeground(QColor("#a6e3a1"))
            elif "Lỗi" in status:
                item.setForeground(QColor("#f38ba8"))
            else:
                item.setForeground(QColor("#89b4fa"))
            self.tbl_batch.setItem(idx, 3, item)
            self.tbl_batch.scrollToItem(item)

    def on_batch_finished(self, success, failed):
        self.btn_batch_start.setEnabled(True)
        self.btn_batch_cancel.setEnabled(False)
        self.batch_prog.setValue(100)
        self.lbl_batch_status.setText(f"Xử lý hàng loạt hoàn tất! Thành công: {success}, Lỗi: {failed}")
        QMessageBox.information(
            self, "Hoàn tất xử lý hàng loạt",
            f"Đã xử lý xong toàn bộ danh sách ảnh!\n- Thành công: {success}\n- Lỗi / Bỏ qua: {failed}"
        )

    def cancel_batch_process(self):
        if self.batch_worker and self.batch_worker.isRunning():
            self.batch_worker.cancel()
            self.lbl_batch_status.setText("Đang dừng tiến trình xử lý...")
            self.btn_batch_cancel.setEnabled(False)

# Alias tương thích ngược cho launcher hệ thống AudioYT
GeminiRemoverApp = GeminiRemoverGUI


# =============================================================================
# 4. GIAO DIỆN DÒNG LỆNH (CLI INTERFACE)
# =============================================================================

def run_cli(args=None):
    parser = argparse.ArgumentParser(
        description="Gemini Image Watermark Remover CLI - Xóa logo Google Gemini trên ảnh bằng Reverse Alpha Blending & Contextual Harmonization."
    )
    parser.add_argument("-i", "--input", help="Đường dẫn file ảnh đầu vào")
    parser.add_argument("-o", "--output", help="Đường dẫn file lưu kết quả")
    parser.add_argument("-b", "--batch", help="Thư mục chứa danh sách ảnh cần xử lý hàng loạt")
    parser.add_argument("--output-dir", help="Thư mục lưu các ảnh xử lý hàng loạt")
    parser.add_argument(
        "-p", "--preset",
        choices=["auto", "gemini36_flash", "gemini38_2k", "gemini35_small", "gemini_v1_small", "gemini_v1_large"],
        default="auto",
        help="Chọn preset watermark cụ thể (mặc định: auto)"
    )
    parser.add_argument("-r", "--rect", help="Tọa độ tùy chỉnh: x,y,w,h (ví dụ: 2464,1248,96,96)")
    parser.add_argument("-g", "--gain", type=float, default=1.0, help="Hệ số alpha gain thủ công (nếu tắt auto-gain)")
    parser.add_argument("--no-auto-gain", action="store_true", help="Tắt tính toán độ sâu alpha tự động theo màu nền")
    parser.add_argument("--no-harmonize", action="store_true", help="Tắt cân bằng ánh sáng & tông màu nền (Harmonization)")
    parser.add_argument("--no-edge-repair", action="store_true", help="Tắt khử viền gợn sóng nén JPEG rìa logo")
    parser.add_argument("--strip-metadata", action="store_true", default=True, help="Xóa sạch metadata AI và C2PA trên ảnh đầu ra")

    parsed = parser.parse_args(args)

    if not parsed.input and not parsed.batch:
        parser.print_help()
        return

    engine = GeminiWatermarkEngine()

    preset_name = None if parsed.preset == "auto" else parsed.preset
    custom_coords = None
    if parsed.rect:
        parts = [int(v.strip()) for v in parsed.rect.split(",")]
        if len(parts) == 4:
            custom_coords = tuple(parts)

    auto_gain = not parsed.no_auto_gain
    harmonize = not parsed.no_harmonize
    edge_repair = not parsed.no_edge_repair

    def process_single(inp: str, outp: str):
        ext = os.path.splitext(inp)[1].lower()
        if ext not in IMAGE_EXTS:
            print(f"[-] Bỏ qua (không phải định dạng ảnh hỗ trợ): {ext}")
            return False

        print(f"\n[+] Đang xử lý ảnh: {inp}")
        img = imread_unicode(inp)
        if img is None:
            print(f"[-] Lỗi: Không thể đọc ảnh {inp}")
            return False

        cleaned, hit = engine.remove_image_auto(
            img,
            preset_name=preset_name,
            custom_coords=custom_coords,
            auto_gain=auto_gain,
            manual_gain=parsed.gain,
            harmonize=harmonize,
            edge_repair=edge_repair
        )
        imwrite_unicode(outp, cleaned)
        if parsed.strip_metadata:
            strip_image_provenance_metadata(outp)

        score_txt = f"{hit.score*100:.1f}%" if hit.score >= 0 else "N/A"
        print(f"[✓] Đã xóa logo sạch ({hit.template_name} tại {hit.x},{hit.y} {hit.width}x{hit.height} | Tin cậy: {score_txt}) -> {outp}")
        return True

    if parsed.batch:
        inp_dir = parsed.batch
        out_dir = parsed.output_dir or os.path.join(inp_dir, "gemini_cleaned")
        os.makedirs(out_dir, exist_ok=True)

        all_files = []
        for ext in IMAGE_EXTS:
            all_files.extend(glob.glob(os.path.join(inp_dir, f"*{ext}")))
            all_files.extend(glob.glob(os.path.join(inp_dir, f"*{ext.upper()}")))

        print(f"=== Tìm thấy {len(all_files)} ảnh cần xử lý hàng loạt ===")
        for f in all_files:
            fname = os.path.basename(f)
            base, ext = os.path.splitext(fname)
            out_file = os.path.join(out_dir, f"{base}_clean{ext}")
            process_single(f, out_file)
        print("\n=== Hoàn tất xử lý hàng loạt ảnh ===")
    else:
        inp = parsed.input
        outp = parsed.output
        if not outp:
            base, ext = os.path.splitext(inp)
            outp = f"{base}_clean{ext}"
        process_single(inp, outp)


# =============================================================================
# 5. ĐIỂM KHỞI CHẠY CHÍNH (MASTER RUNNER & ENTRY POINT)
# =============================================================================

def run_gui():
    """Khởi chạy giao diện người dùng PyQt6"""
    app = QApplication.instance()
    is_created_app = False
    if app is None:
        app = QApplication(sys.argv)
        is_created_app = True

    window = GeminiRemoverGUI()
    window.show()

    if is_created_app:
        sys.exit(app.exec())
    return window


def main():
    """Hỗ trợ tự động: Nếu có tham số dòng lệnh -> chạy CLI; không có -> mở GUI"""
    if len(sys.argv) > 1 and not (len(sys.argv) == 2 and sys.argv[1] in ("--gui", "-ui")):
        run_cli(sys.argv[1:])
    else:
        run_gui()


if __name__ == "__main__":
    main()
