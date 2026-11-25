# -*- coding: utf-8 -*-
"""
Phòng Thử Nghiệm Giọng Đọc Piper Studio - AudioYT Studio
Kiểm tra trực tiếp mô hình Piper ONNX / Sherpa-ONNX trong bộ nhớ (In-Memory playback).
Đồng bộ 100% logic ngắt nghỉ câu, ngắt đoạn và chuẩn hóa âm lượng từ toolxuatamthanh.
Tối ưu lưu trữ bản thu trên RAM: Nghe đi nghe lại tức thì (0ms trễ), chỉ khi ấn Xóa mới xóa.
Tác giả / Bản quyền: Lâm Chủ Bảo Toàn (lamchubaotoan@gmail.com)
"""

import os
import re
import json
import sys
import numpy as np
import sounddevice as sd
import sherpa_onnx
import onnx
import gc
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QTextEdit,
    QDoubleSpinBox, QCheckBox, QFileDialog, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont

try:
    import quick_input_helper
    quick_input_helper.enable_quick_input_buttons()
except Exception:
    pass


PAUSE_PRESETS = [
    "Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)",
    "Thư Thái / Truyền Cảm (0.65s | 1.00s)",
    "Mặc định AI (Nguyên bản Piper)",
    "Nhịp Nhanh / Tin Tức (0.30s | 0.45s)"
]


# ==========================================
# CACHE MODEL TTS TRÊN RAM (IN-MEMORY ENGINE CACHE)
# ==========================================
_TTS_ENGINES_CACHE = {}


def convert_piper_to_sherpa(model_path):
    """Tự động chuyển đổi mô hình Piper sang định dạng tương thích sherpa-onnx"""
    json_path = model_path + ".json"
    tokens_path = model_path + ".tokens"
    sherpa_model_path = model_path + ".sherpa.onnx"
    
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


def get_cached_tts_engine(model_path, espeak_data_dir):
    """Lấy engine sherpa_onnx từ cache RAM hoặc nạp mới nếu chưa có"""
    norm_path = os.path.normpath(model_path)
    if norm_path in _TTS_ENGINES_CACHE:
        return _TTS_ENGINES_CACHE[norm_path]

    sherpa_model_path, tokens_path = convert_piper_to_sherpa(norm_path)
    model_config = sherpa_onnx.OfflineTtsModelConfig(
        vits=sherpa_onnx.OfflineTtsVitsModelConfig(
            model=sherpa_model_path,
            tokens=tokens_path,
            data_dir=espeak_data_dir
        ),
        num_threads=2,
        debug=False,
        provider="cpu"
    )
    tts_config = sherpa_onnx.OfflineTtsConfig(model=model_config)
    engine = sherpa_onnx.OfflineTts(tts_config)
    _TTS_ENGINES_CACHE[norm_path] = engine
    return engine


def clear_tts_engine_cache(model_path=None):
    """Giải phóng model TTS khỏi cache RAM để tránh lock file khi xóa hoặc dọn bộ nhớ"""
    global _TTS_ENGINES_CACHE
    if model_path:
        norm_path = os.path.normpath(model_path)
        keys_to_del = [k for k in _TTS_ENGINES_CACHE if norm_path in k or k in norm_path]
        for k in keys_to_del:
            del _TTS_ENGINES_CACHE[k]
    else:
        _TTS_ENGINES_CACHE.clear()
    gc.collect()


def parse_pause_config(val_str):
    """
    Trích xuất thông số nhịp nghỉ (giây) từ chuỗi thiết lập hoặc nhập tay:
    - Nếu nhập 2 số (VD: '0.50s | 0.80s' hoặc '0.5, 0.8'): [nghỉ_hết_câu, nghỉ_xuống_đoạn]
    - Nếu nhập 3 số (VD: '0.25s | 0.50s | 0.80s'): [nghỉ_dấu_phẩy, nghỉ_hết_câu, nghỉ_xuống_đoạn]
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
    """
    Tiền xử lý làm sạch văn bản chuẩn ngữ âm tiếng Việt, bảo toàn dấu câu và nối âm:
    - Khử các ký tự unicode tàng hình, kaomoji, markdown header
    - Bảo toàn dấu ba chấm '...' và dấu ngắt câu
    - Đảm bảo ngắt dòng \\n được giữ nguyên để phân tách đoạn văn
    """
    if not text:
        return ""
    text = re.sub(r'[\u200b\ufeff\u00a0\u3000]', ' ', text)

    # 1. Dọn khung thẻ đánh dấu chương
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

    # 2. Xóa các dòng kẻ phân cách chương
    text = re.sub(r'^[ \t]*[-=_. ~*#]{5,}[ \t]*$', '\n', text, flags=re.MULTILINE)

    # 3. Đảm bảo có dấu chấm ngắt câu trước khi xuống dòng sang đoạn văn mới
    text = re.sub(r'([^\.,!\?:;\s“”«»‘’\'"])\s*\n+', r'\1.\n', text)
    text = re.sub(r'([,;:—\-])\s*\n+', r'.\n', text)

    # 4. Xử lý dấu ba chấm chuẩn
    text = text.replace('…', '...')
    text = re.sub(r'(?:\.\s*){2,}\.', '...', text)
    text = re.sub(r'(?<!\.)\.\.(?!\.)', '...', text)

    # 5. Loại bỏ ký tự dị biệt, dấu thanh lẻ và kaomoji
    text = re.sub(r'[“”«»‘’\'"`ˋ´ˊˆˇ~^|\\*#@$%&+=<>{}\[\]]', ' ', text)
    text = re.sub(r'[—–\-]+', ', ', text)

    # Dọn dẹp ngoặc đơn rỗng
    text = re.sub(r'\(\s*[,;:?!.\s]*\)', ' ', text)

    # Dọn dẹp các cụm dấu câu trùng lặp
    text = re.sub(r'([.?!])\s*[.]+', r'\1', text)
    text = text.replace('.?', '?').replace('?.', '?').replace('?!', '?').replace('!?', '!')
    text = text.replace(',.', '.').replace('.,', '.')
    text = text.replace(';.', '.').replace('.;', '.')
    text = text.replace(',;', ';').replace(';,', ';')
    text = re.sub(r'\s*,\s*', ', ', text)
    text = re.sub(r',\s*,+', ', ', text)
    text = re.sub(r';\s*;+', '; ', text)

    # 6. Tách dấu câu khỏi chữ liền sau nó
    text = re.sub(r'(?<!\.)([,.:;?!])(?=[^\s\d.])', r'\1 ', text)
    text = re.sub(r'\.{3,}\s*', '... ', text)

    # Xóa khoảng trắng thừa trước dấu câu
    text = re.sub(r'\s+([,.:;?!])', r'\1', text)

    # Dọn dấu ngắt câu mồ côi ở đầu dòng
    text = re.sub(r'^[ \t]*[,;:?!]+[ \t]*', '', text, flags=re.MULTILINE)

    # 7. Chuẩn hóa khoảng trắng và giữ dấu xuống dòng \\n
    lines = []
    for line in text.splitlines():
        clean_l = re.sub(r'[ \t]+', ' ', line).strip()
        if clean_l and re.search(r'\w', clean_l):
            lines.append(clean_l)
    return '\n'.join(lines)


def chunk_text(text, max_chars=400):
    """
    Cắt văn bản thành các chunk tối ưu cho Piper TTS, đồng thời bảo toàn vị trí xuống đoạn (\\n)
    bằng ký hiệu '\\n' ở cuối chunk để bộ xử lý âm thanh chèn đúng nhịp nghỉ chuyển đoạn.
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

                if is_last_in_para and len(current_chunk) >= min(220, max_chars * 0.4):
                    chunks.append(current_chunk.strip() + "\n")
                    current_chunk = ""

    if current_chunk.strip():
        chunks.append(current_chunk.strip() + "\n")
    return chunks


def adjust_audio_pauses(wav_data, sample_rate=22050, pause_cfg_str="Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)", is_para_end=False):
    """
    Điều chỉnh khoảng nghỉ (ngắt nhịp) chính xác trên sóng âm theo dấu câu:
    - Bảo toàn 100% ngữ âm và nối âm tự nhiên trong câu.
    - Tự động nhận diện ranh giới hết câu bên trong audio (>= 165ms) và chuẩn hóa về đúng period_sec.
    - Đệm khoảng nghỉ kết câu (period_sec) hoặc chuyển đoạn (para_sec) mượt mà ở cuối đoạn kèm micro-fade.
    """
    if wav_data is None or len(wav_data) == 0:
        return wav_data

    comma_sec, period_sec, para_sec, active_custom = parse_pause_config(pause_cfg_str)
    if not active_custom:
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

        min_sentence_pause = int(sample_rate * 0.165)

        padded = np.concatenate(([False], silent_mask, [False]))
        starts = np.where(padded[1:] & ~padded[:-1])[0]
        ends = np.where(~padded[1:] & padded[:-1])[0]

        pieces = []
        last_pos = 0
        fade_len = min(int(sample_rate * 0.005), 120)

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
    5. Điều chỉnh nhịp nghỉ dấu câu / xuống đoạn theo pause_cfg_str.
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


class AudioPlayThread(QThread):
    finished_signal = pyqtSignal()
    error_signal = pyqtSignal(str)
    audio_ready_signal = pyqtSignal(object, int)  # (audio_data_int16, samplerate)

    def __init__(self, text, voice_file, voice_dir, espeak_data_dir, speed_val=1.0,
                 pause_cfg_str="Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)", stabilize_on=True):
        super().__init__()
        self.text = text
        self.voice_file = voice_file
        self.voice_dir = voice_dir
        self.espeak_data_dir = espeak_data_dir
        self.speed_val = float(speed_val) if speed_val else 1.0
        self.pause_cfg_str = str(pause_cfg_str) if pause_cfg_str else "Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)"
        self.stabilize_on = bool(stabilize_on)
        self.is_stopped = False

    def stop(self):
        """Dừng khẩn cấp tiến trình đọc và phát âm thanh"""
        self.is_stopped = True
        try:
            sd.stop()
        except Exception:
            pass

    def run(self):
        try:
            if self.is_stopped:
                return

            # 1. Tiền xử lý làm sạch văn bản
            clean_text = sanitize_text(self.text)
            if not clean_text or not re.search(r'\w', clean_text):
                if not self.is_stopped:
                    self.error_signal.emit("Văn bản trống hoặc không chứa ký tự hợp lệ để phát âm!")
                return

            # 2. Phân đoạn câu/đoạn tối ưu
            chunks = chunk_text(clean_text, max_chars=400)
            if not chunks:
                return

            model_path = os.path.join(self.voice_dir, self.voice_file)
            tts = get_cached_tts_engine(model_path, self.espeak_data_dir)
            
            if tts is None or self.is_stopped:
                return

            audio_pieces = []
            sr = 22050

            # 3. Tổng hợp từng đoạn và áp dụng logic ngắt nghỉ chuẩn xưởng âm thanh
            for chunk in chunks:
                if self.is_stopped:
                    break

                is_para = chunk.endswith('\n')
                c_text = chunk.strip()
                if not c_text:
                    continue

                audio_res = tts.generate(c_text, speed=self.speed_val)
                if self.is_stopped or not audio_res:
                    continue

                sr = audio_res.sample_rate
                wav_chunk = np.array(audio_res.samples, dtype=np.float32)

                # Chuẩn hóa âm lượng & điều chỉnh khoảng lặng ngắt nghỉ câu/đoạn
                norm_chunk = normalize_audio(
                    wav_chunk,
                    stabilize=self.stabilize_on,
                    sample_rate=sr,
                    pause_cfg_str=self.pause_cfg_str,
                    is_para_end=is_para
                )
                if len(norm_chunk) > 0:
                    audio_pieces.append(norm_chunk)

            # 4. Ghép toàn bộ sóng âm, phát trực tiếp và lưu vào RAM
            if audio_pieces and not self.is_stopped:
                full_wav = np.concatenate(audio_pieces) if len(audio_pieces) > 1 else audio_pieces[0]
                audio_data_int16 = np.clip(full_wav * 32767.0, -32768, 32767).astype(np.int16)

                # Lưu bản thu lên RAM thông qua signal về Main thread
                self.audio_ready_signal.emit(audio_data_int16, sr)

                sd.stop()
                sd.play(audio_data_int16, samplerate=sr)

        except Exception as e:
            if not self.is_stopped:
                self.error_signal.emit(str(e))
        finally:
            self.finished_signal.emit()


class TestVoiceApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Thử Giọng - Tác giả: Lâm Chủ Bảo Toàn")
        self.resize(650, 480)
        
        self.espeak_data_dir = self.detect_espeak_dir()
        self.voice_dir = self.detect_voice_dir()
        self.thread = None

        # Dữ liệu âm thanh lưu trực tiếp trên RAM để nghe đi nghe lại
        self.cached_audio_data = None
        self.cached_sample_rate = 22050
        self.cached_key = None
        self.current_request_key = None
        
        self.setStyleSheet("""
            QMainWindow { background-color: #36393F; }
            QWidget { background-color: #36393F; color: #F2F3F5; font-family: Arial; }
            QLabel { color: #F2F3F5; }
            QLineEdit { background-color: #202225; color: #F2F3F5; border: 1px solid #202225; padding: 4px; border-radius: 3px; }
            QTextEdit { background-color: #202225; color: #F2F3F5; border: 1px solid #202225; padding: 5px; border-radius: 3px; }
            QComboBox { background-color: #202225; color: #F2F3F5; border: 1px solid #202225; padding: 3px; border-radius: 3px; }
            QComboBox QAbstractItemView { background-color: #202225; color: #F2F3F5; selection-background-color: #4F545C; }
            QDoubleSpinBox { background-color: #202225; color: #F2F3F5; border: 1px solid #202225; padding: 3px; border-radius: 3px; }
            QCheckBox { color: #F2F3F5; spacing: 5px; }
            QPushButton { background-color: #4F545C; color: #F2F3F5; border: none; padding: 6px 15px; border-radius: 4px; }
            QPushButton:hover { background-color: #5d6269; }
            QPushButton#btnPlay { background-color: #3BA55C; color: white; font-weight: bold; }
            QPushButton#btnPlay:hover { background-color: #47c66f; }
            QPushButton#btnPlay:disabled { background-color: #2c7a44; color: #aaaaaa; }
            QPushButton#btnStop { background-color: #ED4245; color: white; font-weight: bold; }
            QPushButton#btnStop:hover { background-color: #ff4a4e; }
            QPushButton#btnDelete { background-color: #ED4245; color: white; }
            QPushButton#btnDelete:hover { background-color: #ff4a4e; }
            QPushButton#btnClearCache, QPushButton#btnClearText {
                background-color: #2f3136;
                color: #b9bbbe;
                border: 1px solid #202225;
                font-size: 11px;
                padding: 3px 8px;
                border-radius: 4px;
            }
            QPushButton#btnClearCache:hover {
                background-color: #ED4245;
                color: #ffffff;
            }
            QPushButton#btnClearText:hover {
                background-color: #4f545c;
                color: #ffffff;
            }
        """)
        
        self.setup_ui()
        self.load_voices()

    def detect_voice_dir(self):
        candidates = [
            "C:/audioYT/Piper_Voices",
            "C:/audioYT/piper",
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "Piper_Voices"),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "piper"),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "onnx", "Piper_Voices")
        ]
        for c in candidates:
            if os.path.exists(c):
                try:
                    if any(f.endswith('.onnx') and not f.endswith('.sherpa.onnx') for f in os.listdir(c)):
                        return os.path.normpath(c)
                except Exception:
                    pass
        return "C:/audioYT/Piper_Voices"

    def detect_espeak_dir(self):
        candidates = [
            "C:/audioYT/piper/espeak-ng-data",
            "C:/audioYT/espeak-ng-data",
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "piper", "espeak-ng-data"),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "espeak-ng-data")
        ]
        for c in candidates:
            if os.path.exists(c):
                return os.path.normpath(c)
        return "C:/audioYT/piper/espeak-ng-data"

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(15, 15, 15, 15)

        # Top Frame
        frame_top = QWidget()
        layout_top = QHBoxLayout(frame_top)
        layout_top.setContentsMargins(0, 0, 0, 0)
        
        layout_top.addWidget(QLabel("Thư mục Voice:"))
        self.dir_entry = QLineEdit(self.voice_dir)
        layout_top.addWidget(self.dir_entry, stretch=1)
        
        btn_browse = QPushButton("Chọn")
        btn_browse.clicked.connect(self.browse_dir)
        layout_top.addWidget(btn_browse)
        main_layout.addWidget(frame_top)

        # Mid Frame
        frame_mid = QWidget()
        layout_mid = QHBoxLayout(frame_mid)
        layout_mid.setContentsMargins(0, 0, 0, 0)
        
        layout_mid.addWidget(QLabel("Chọn giọng (.onnx):"))
        self.voice_combo = QComboBox()
        self.voice_combo.setMinimumWidth(250)
        layout_mid.addWidget(self.voice_combo, stretch=1)
        
        btn_reload = QPushButton("Load lại")
        btn_reload.clicked.connect(self.load_voices)
        layout_mid.addWidget(btn_reload)
        
        btn_delete = QPushButton("❌ Xóa Giọng")
        btn_delete.setObjectName("btnDelete")
        btn_delete.clicked.connect(self.delete_voice)
        layout_mid.addWidget(btn_delete)
        main_layout.addWidget(frame_mid)

        # Text Area: Văn bản thử nghiệm & Thanh điều khiển Cache RAM
        row_text_lbl = QHBoxLayout()
        row_text_lbl.addWidget(QLabel("Nhập văn bản cần test:"))
        row_text_lbl.addStretch()

        self.lbl_cache_status = QLabel("⚡ Chưa có bản thu trong RAM")
        self.lbl_cache_status.setStyleSheet("color: #8e9297; font-size: 11px;")
        row_text_lbl.addWidget(self.lbl_cache_status)

        self.btn_clear_cache = QPushButton("🗑️ Xóa Bản Thu (RAM)")
        self.btn_clear_cache.setObjectName("btnClearCache")
        self.btn_clear_cache.setToolTip("Xóa bản âm thanh đang lưu trong RAM để tổng hợp lại từ đầu")
        self.btn_clear_cache.setEnabled(False)
        self.btn_clear_cache.clicked.connect(self.clear_audio_cache)
        row_text_lbl.addWidget(self.btn_clear_cache)

        self.btn_clear_text = QPushButton("🧹 Xóa Chữ")
        self.btn_clear_text.setObjectName("btnClearText")
        self.btn_clear_text.setToolTip("Xóa toàn bộ văn bản trong ô nhập và giải phóng bản thu RAM")
        self.btn_clear_text.clicked.connect(self.clear_text)
        row_text_lbl.addWidget(self.btn_clear_text)

        main_layout.addLayout(row_text_lbl)

        self.text_area = QTextEdit()
        self.text_area.setPlainText(
            "Xin chào, đây là công cụ kiểm tra giọng nói trực tiếp trên RAM.\n"
            "Thuật toán ngắt nghỉ câu và đoạn văn đã được đồng bộ chuẩn xác với xưởng xuất âm thanh."
        )
        main_layout.addWidget(self.text_area, stretch=1)

        # Bottom Frame: Cấu hình & Điều khiển
        frame_bot = QWidget()
        layout_bot = QVBoxLayout(frame_bot)
        layout_bot.setContentsMargins(0, 5, 0, 0)
        layout_bot.setSpacing(8)

        # Hàng 1: Tốc độ + Ngắt nghỉ + Ổn định âm lượng
        row_settings = QHBoxLayout()
        row_settings.setSpacing(10)

        row_settings.addWidget(QLabel("Tốc độ:"))
        self.speed_spin = QDoubleSpinBox()
        self.speed_spin.setRange(0.1, 5.0)
        self.speed_spin.setSingleStep(0.05)
        self.speed_spin.setValue(1.0)
        self.speed_spin.setFixedWidth(65)
        self.speed_spin.setToolTip("Tốc độ phát âm thanh của giọng đọc AI (1.00 = chuẩn, 1.10 = đọc nhanh hơn, 0.90 = đọc chậm hơn)")
        row_settings.addWidget(self.speed_spin)

        lbl_pause = QLabel("Ngắt nghỉ:")
        lbl_pause.setToolTip(
            "⏱️ Căn chỉnh thời gian ngắt nghỉ (giây):\n"
            "• Hết câu (. ? !)\n"
            "• Xuống đoạn (chuyển đoạn văn)\n"
            "*(Dấu phẩy giữ nhịp thở tự nhiên theo AI để đọc mượt, chống khựng nối âm)*"
        )
        row_settings.addWidget(lbl_pause)

        self.pause_combo = QComboBox()
        self.pause_combo.setEditable(True)
        self.pause_combo.addItems(PAUSE_PRESETS)
        self.pause_combo.setCurrentText("Chuẩn Truyện Audio ⭐ (0.50s | 0.80s)")
        self.pause_combo.setFixedHeight(26)
        self.pause_combo.setToolTip(
            "⏱️ Cân chỉnh khoảng nghỉ theo dấu câu: [Dấu chấm .?!] | [Xuống đoạn ↵]\n"
            "• Chuẩn Truyện Audio ⭐ (0.50s | 0.80s): Nhịp đọc truyền cảm, ngắt câu rõ ràng.\n"
            "• Thư Thái / Truyền Cảm (0.65s | 1.00s): Dành cho truyện đêm khuya, tản văn, tiên hiệp chậm rãi.\n"
            "• Mặc định AI (Nguyên bản Piper): Giữ nguyên 100% nhịp đọc và khoảng lặng gốc của mô hình.\n"
            "• Nhịp Nhanh / Tin Tức (0.30s | 0.45s): Đọc nhanh, dồn dập, tiết kiệm thời gian.\n"
            "• Hoặc tự gõ dạng: 0.50 | 0.80"
        )
        self.pause_cb = self.pause_combo  # Alias tương thích
        row_settings.addWidget(self.pause_combo, stretch=1)

        self.chk_stable_vol = QCheckBox("🎚️ Ổn định âm lượng")
        self.chk_stable_vol.setChecked(True)
        self.chk_stable_vol.setToolTip(
            "Tự động cân bằng âm lượng giọng đọc (RMS Loudness Stabilization + Soft Limiter)\n"
            "giúp âm lượng đều tiếng, triệt tiêu âm chói gắt và tiếng 'bụp' giữa các câu."
        )
        row_settings.addWidget(self.chk_stable_vol)

        layout_bot.addLayout(row_settings)

        # Hàng 2: Nút Dừng & Nút Nghe Thử
        row_actions = QHBoxLayout()
        row_actions.addStretch()

        self.btn_stop = QPushButton("⏹ Dừng")
        self.btn_stop.setObjectName("btnStop")
        self.btn_stop.clicked.connect(self.stop_audio)
        row_actions.addWidget(self.btn_stop)

        self.btn_play = QPushButton("🔊 Nghe Thử")
        self.btn_play.setObjectName("btnPlay")
        self.btn_play.clicked.connect(self.play_audio)
        row_actions.addWidget(self.btn_play)

        layout_bot.addLayout(row_actions)
        main_layout.addWidget(frame_bot)

    def browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn thư mục", self.voice_dir)
        if d:
            self.dir_entry.setText(d)
            self.voice_dir = d
            self.load_voices()

    def load_voices(self):
        self.voice_dir = self.dir_entry.text().strip()
        if not os.path.exists(self.voice_dir):
            return
        
        onnx_files = [
            f for f in os.listdir(self.voice_dir)
            if f.endswith('.onnx') and not f.endswith('.sherpa.onnx') and '_sherpa.onnx' not in f
        ]
        self.voice_combo.clear()
        self.voice_combo.addItems(onnx_files)
        if onnx_files:
            self.voice_combo.setCurrentIndex(0)

    def on_audio_ready(self, audio_data, sr):
        """Lưu bản thu vào RAM để phục vụ nghe đi nghe lại tức thì"""
        self.cached_audio_data = audio_data
        self.cached_sample_rate = sr
        self.cached_key = self.current_request_key
        self.lbl_cache_status.setText("⚡ Đã lưu trên RAM (nghe tức thì)")
        self.lbl_cache_status.setStyleSheet("color: #3BA55C; font-size: 11px; font-weight: bold;")
        self.btn_clear_cache.setEnabled(True)

    def clear_audio_cache(self):
        """Chỉ khi người dùng ấn nút Xóa mới xóa bản thu khỏi RAM"""
        try:
            sd.stop()
        except Exception:
            pass
        self.cached_audio_data = None
        self.cached_key = None
        self.current_request_key = None
        self.lbl_cache_status.setText("⚡ Đã xóa bản thu khỏi RAM")
        self.lbl_cache_status.setStyleSheet("color: #ED4245; font-size: 11px;")
        self.btn_clear_cache.setEnabled(False)
        gc.collect()

    def clear_text(self):
        """Xóa văn bản trong ô nhập và giải phóng bản thu trong RAM"""
        self.text_area.clear()
        self.clear_audio_cache()

    def delete_voice(self):
        voice_file = self.voice_combo.currentText()
        if not voice_file:
            return
            
        reply = QMessageBox.question(
            self, "Xác nhận", f"Bạn có chắc muốn xóa giọng: {voice_file}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        # Dừng phát và dọn cache RAM trước khi xóa file để tránh lock file trên Windows
        self.clear_audio_cache()
        base_path = os.path.join(self.voice_dir, voice_file)
        clear_tts_engine_cache(base_path)
        gc.collect()
        
        base_name = voice_file[:-5] if voice_file.endswith('.onnx') else voice_file
        
        files_to_delete = [
            base_path,
            base_path + ".json",
            base_path + ".tokens",
            base_path + ".sherpa.onnx"
        ]
        
        try:
            for f in os.listdir(self.voice_dir):
                if f.startswith(base_name) and 'sherpa' in f.lower():
                    files_to_delete.append(os.path.join(self.voice_dir, f))
        except Exception:
            pass
        
        deleted = False
        errors = []
        for f in files_to_delete:
            if os.path.exists(f):
                try:
                    os.remove(f)
                    deleted = True
                except Exception as e:
                    errors.append(f"Không thể xóa {os.path.basename(f)}: {e}")
                    
        if errors:
            QMessageBox.warning(self, "Lỗi xóa file", "\n".join(errors))
        elif deleted:
            QMessageBox.information(self, "Thành công", f"Đã xóa {voice_file} và các file liên quan.")
            
        self.load_voices()

    def play_audio(self):
        text = self.text_area.toPlainText().strip()
        voice_file = self.voice_combo.currentText()
        
        if not text or not voice_file:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng nhập chữ và chọn giọng!")
            return

        speed_val = self.speed_spin.value()
        pause_cfg_str = self.pause_combo.currentText().strip()
        stabilize_on = self.chk_stable_vol.isChecked()
        current_key = (text, voice_file, round(speed_val, 2), pause_cfg_str, stabilize_on)

        # 1. NẾU ĐÃ LƯU TRÊN RAM -> PHÁT TỨC THÌ (0ms trễ, nghe đi nghe lại thoải mái)
        if self.cached_audio_data is not None and self.cached_key == current_key:
            self.lbl_cache_status.setText("▶ Đang phát lại từ RAM (tức thì)...")
            self.lbl_cache_status.setStyleSheet("color: #3BA55C; font-size: 11px; font-weight: bold;")
            try:
                sd.stop()
                sd.play(self.cached_audio_data, samplerate=self.cached_sample_rate)
            except Exception as e:
                self.show_error(f"Lỗi phát âm thanh: {e}")
            return

        # 2. NẾU CHƯA CÓ HOẶC CẤU HÌNH THAY ĐỔI -> TỔNG HỢP MỚI VÀ LƯU VÀO RAM
        self.btn_play.setEnabled(False)
        self.btn_play.setText("⏳ Đang xử lý...")
        self.lbl_cache_status.setText("⏳ Đang tạo âm thanh mới vào RAM...")
        self.lbl_cache_status.setStyleSheet("color: #FAA61A; font-size: 11px;")

        self.current_request_key = current_key
        self.thread = AudioPlayThread(
            text=text,
            voice_file=voice_file,
            voice_dir=self.voice_dir,
            espeak_data_dir=self.espeak_data_dir,
            speed_val=speed_val,
            pause_cfg_str=pause_cfg_str,
            stabilize_on=stabilize_on
        )
        self.thread.audio_ready_signal.connect(self.on_audio_ready)
        self.thread.error_signal.connect(self.show_error)
        self.thread.finished_signal.connect(self.on_play_finished)
        self.thread.start()

    def show_error(self, message):
        QMessageBox.critical(self, "Lỗi", message)

    def on_play_finished(self):
        self.btn_play.setEnabled(True)
        self.btn_play.setText("🔊 Nghe Thử")

    def stop_audio(self):
        if self.thread and self.thread.isRunning():
            self.thread.stop()
        else:
            try:
                sd.stop()
            except Exception:
                pass
        self.on_play_finished()

    def closeEvent(self, event):
        self.stop_audio()
        super().closeEvent(event)


# Alias tương thích ngược
ThuGiongNoiApp = TestVoiceApp


def main():
    os.environ["ONNXRUNTIME_INTEROP_NUM_THREADS"] = "1"
    app = QApplication.instance()
    is_created_app = False
    if app is None:
        app = QApplication(sys.argv)
        is_created_app = True

    window = TestVoiceApp()
    window.show()

    if is_created_app:
        sys.exit(app.exec())
    return window


if __name__ == "__main__":
    main()
