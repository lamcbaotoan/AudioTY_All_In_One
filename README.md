# 🎧 AudioYT Workspace - Hệ Sinh Thái Tự Động Hóa Audio Truyện & Video YouTube

> **AudioYT Studio Pro** - Phát triển bởi **Lâm Chủ Bảo Toàn** (lamchubaotoan@gmail.com)
> 
> **AudioYT Workspace** là giải pháp phần mềm toàn diện phục vụ quy trình tự động hóa sản xuất nội dung Audio Truyện và Video YouTube: từ cào dữ liệu truyện chữ, dịch thuật, chuẩn hóa kịch bản, tổng hợp giọng nói trí tuệ nhân tạo (Piper TTS), biên tập video nền & intro typography cho đến render video đa luồng tăng tốc phần cứng GPU/CPU.
> 
> Hệ thống được xây dựng trên nền tảng **Python & PyQt6** với kiến trúc **Đa tiến trình cô lập (Process Isolation Architecture)**, đảm bảo hiệu năng cao, ổn định tuyệt đối và loại bỏ hoàn toàn tình trạng treo lag hoặc crash chéo khi chạy nhiều tác vụ nặng.

---

## 🌟 Tính Năng Nổi Bật

### 1. ⚡ Kiến Trúc Đa Tiến Trình Cô Lập (Process Isolation)
- Mỗi công cụ (Tab) được khởi chạy trong một tiến trình con (Process) độc lập thông qua Windows HWND embedding.
- Không gây nghẽn luồng giao diện chính (Zero-blocking GUI).
- Tự động cách ly sự cố: Nếu một công cụ gặp lỗi hoặc render quá tải, các công cụ khác và Launcher chính vẫn hoạt động bình thường 100%.

### 2. 📊 Giám Sát Phần Cứng Siêu Tốc Thời Gian Thực (<2ms, Zero Micro-Stutter)
Chạy ngầm hoàn toàn trên `QThread` độc lập, theo dõi chi tiết tình trạng máy tính mà không làm khựng giao diện:
- **CPU & RAM:** % Tải CPU toàn hệ thống, dung lượng RAM sử dụng và % chiếm dụng.
- **Ổ ĐĨA (Multi-Disk Monitor):**
  - Tự động quét và tổng hợp dung lượng của **tất cả các ổ cứng cố định** (`C:`, `D:`, `E:`, `H:`, ...).
  - Tooltip chi tiết hiển thị dung lượng used/total/free và % của từng ổ.
  - **Hỗ trợ Click chuột trực tiếp** vào dòng Ổ đĩa để xoay vòng xem riêng từng ổ đĩa hoặc xem tổng hợp toàn hệ thống.
- **GPU rời (Dedicated NVIDIA GPU):** % Tải, Nhiệt độ (°C) với cơ chế đổi màu cảnh báo trực quan (Xanh mát <65°C, Vàng cam 65-79°C, Đỏ báo động $\ge$80°C) qua C API `nvml.dll` / `GPUtil`.
- **iGPU (Card tích hợp Intel Iris Xe / AMD Radeon):** Giám sát % tải 3D Engine thời gian thực qua DirectX Graphics (DXGI) & Windows PDH theo LUID.
- **VRAM:** Dung lượng bộ nhớ đồ họa chuyên dụng đang sử dụng / tổng dung lượng VRAM.

### 3. 🎯 11 Công Cụ Chuyên Dụng Tích Hợp
1. **⚡ Cào STV (`toolcaotruyenSTV.py` / `tools/caotruyenSTV`):**
   - Cào chương truyện SangTacViet thông minh chống Captcha.
   - Cơ chế tự động bù chương lỗi, điều hướng menu chương, tự động nhận diện và phân chia kịch bản theo quyển/phần.
   - Hỗ trợ giải mã font PUA glyph, quét mục lục các nguồn truyện lớn (VIP, Fanqie, SFACG).
2. **📖 Cào Truyện (`toolcaotruyen.py` / `tools/caotruyen`):**
   - Cào truyện chữ đa nguồn (TruyenFull, Novel543, TangThuVien,...).
3. **🌐 Dịch Truyện (`tooldichtruyen.py` / `tools/dichtruyen`):**
   - Dịch kịch bản Hán Việt, VietPhrase, tích hợp máy chủ QuickTranslator .NET offline siêu tốc.
4. **🔧 Sửa Lỗi Kịch Bản (`toolsualoi.py` / `tools/sualoi`):**
   - Chuẩn hóa chính tả, danh từ riêng, đại từ xưng hô, dọn sạch ký tự rác bằng bộ lọc Regex chuyên sâu.
5. **🎬 Xuất Audio YT (`toolxuatamthanh.py` / `tools/xuatamthanh`):**
   - Chuyển đổi văn bản thành Audio giọng đọc tự nhiên định dạng WAV 22050Hz chuẩn bằng mô hình Piper ONNX.
   - Tích hợp Auto-Tune âm lượng, ghép nối file audio hàng loạt đa luồng.
6. **🎨 Biên Tập Video Nền & Intro Typography Pro (`tooleditvideo.py` / `tools/editvideo`):**
   - Trình biên tập Video Nền & Intro nghệ thuật đa năng (CapCut Mini) chuẩn tỷ lệ 16:9 tràn viền tuyệt đối (**Zero Black Bars**).
   - Tách biệt 2 chế độ dựng chuyên nghiệp:
     - **Chế độ Intro (10s cố định):** Trình bày cảnh báo bản quyền & nội dung, watermark kênh, phơi sáng/vùng sáng dịu mắt.
     - **Chế độ Video Nền (Looping Video Background):** Tự động lặp video nền mượt mà, đồng bộ tiêu đề số phần ("Phần 1", "Phần 2", ..., "Phần Cuối").
   - **Timeline đa dòng (Multi-Track Timeline):** Hiển thị riêng biệt từng rãnh video nền và các lớp chữ typography trực quan, hỗ trợ scrubbing playhead thời gian thực và kéo thả mượt mà.
   - **Khóa biên an toàn (Strict Boundary Clamping):** Chặn tuyệt đối việc kéo chữ hoặc co giãn khung chữ vượt ra ngoài 4 cạnh an toàn của khung video.
   - **Trích xuất màu thông minh (Color Theme Extraction):** Tự động nhận diện màu chủ đạo của tựa đề từ ảnh bìa (KMeans OpenCV) để đồng điệu màu sắc văn bản; tự động nhận diện trạng thái truyện (`[Hoàn Thành]` / `[Đang Ra]`) để đổi nhãn `Phần Cuối`.
   - **Bộ công cụ Typography & Bộ lọc màu chuyên sâu:** Tùy biến font chữ hệ thống, kích thước, độ mờ đục, đổ bóng (shadow), viền chữ (stroke), bo góc hộp nền; tích hợp kính lúp chấm màu pixel màn hình (Screen Color Picker 7x) và bộ lọc sáng (Phơi sáng, Vùng sáng, Độ tương phản, Bão hòa, Làm mờ).
   - **Render hàng loạt siêu tốc qua FFmpeg:** Tận dụng card đồ họa GPU (NVIDIA NVENC, Intel QSV, AMD AMF) hoặc CPU x264, xuất tự động hàng loạt từ Phần A đến Phần B theo bảng Bitrate thông minh (480P đến 4K, tốc độ lên tới >700 FPS).
   - **Cơ chế Dọn Dẹp RAM & Tự động lưu cấu hình:** Giải phóng bộ nhớ đệm cache và pixmap chỉ với 1 click, tự động lưu toàn bộ thông số dự án vào `caidataudio/config_videobg_editor.json`.
7. **🚀 Cỗ Máy Render (`toolxuatvideo.py` / `tools/xuatvideo`):**
   - Render video hàng loạt tốc độ cao, tận dụng tối đa card đồ họa GPU (NVENC, Intel QuickSync, CPU).
   - Tự động ghép nối video nền, ảnh nền, hiệu ứng sóng nhạc và phụ đề tự động.
8. **🧹 Dọn Dữ Liệu Edit (`tooldondulieuedit.py` / `tools/dondulieu`):**
   - Phân tích và dọn sạch bộ nhớ cache, file rác tạm thời của các phần mềm edit video (CapCut, Premiere,...).
9. **✨ Xóa Logo Gemini (`toolxoalogogemini.py` / `tools/xoalogogemini`):**
   - Xóa watermark Google Gemini (V1, 3.5, 3.6, 3.8 Flash, 2K) trên ảnh và video.
   - Tự động cân chỉnh độ sâu Alpha và hòa trộn môi trường xung quanh không để lại dấu vết.
10. **🎙️ Thử Giọng Nói (`toolthugiongnoi.py` / `tools/thugiongnoi`):**
    - Kiểm tra, nghe thử và tinh chỉnh các tham số mô hình giọng đọc Piper ONNX (speed, pitch, volume).
11. **🎧 AudioYT Command Center (`AudioYT.py`):**
    - Trung tâm chỉ huy tích hợp quản lý toàn bộ hệ thống tab, sidebar thu gọn (58px) / mở rộng (220px) mượt mà.

---

## 📂 Cấu Trúc Dự Án

```text
audioYT/
├── AudioYT.py                      # [LAUNCHER CHÍNH] Khởi động trung tâm điều khiển
├── requirements.txt                # Danh sách thư viện toàn dự án
├── README.md                       # Tài liệu hướng dẫn dự án
├── .gitignore                      # Cấu hình bỏ qua file tạm, cache và dữ liệu âm thanh
│
├── toolcaotruyen.py                # Tool Cào truyện đa nguồn
├── toolcaotruyenSTV.py             # Tool Cào truyện SangTacViet
├── tooldichtruyen.py               # Tool Dịch truyện QuickTranslator
├── tooldondulieuedit.py            # Tool Dọn dữ liệu edit CapCut
├── tooleditvideo.py                # Tool Biên tập Video Nền & Intro
├── toolsualoi.py                   # Tool Chuẩn hóa & Sửa lỗi kịch bản
├── toolthugiongnoi.py              # Tool Thử nghiệm giọng nói ONNX
├── toolxoalogogemini.py            # Tool Xóa Watermark Google Gemini
├── toolxuatamthanh.py              # Tool Xuất Audio Piper TTS
├── toolxuatvideo.py                # Tool Cỗ máy Render Video đa luồng
│
└── AudioTY_Workspace/             # Phiên bản kiến trúc tái cấu trúc Module hóa
    ├── AudioYT.py                  # Launcher phiên bản module hóa
    ├── requirements.txt            # Thư viện cho bản module
    ├── baocaocautruc/              # Tài liệu kiến trúc và bảo trì chi tiết (11 tools)
    ├── core/                       # Thư viện hàm tiện ích dùng chung
    ├── khoidongriengtool/          # Các tệp khởi chạy độc lập từng công cụ (tooleditvideo.py,...)
    └── tools/                      # 11 công cụ con đã được module hóa sạch sẽ (editvideo, audioyt, caotruyen,...)
```

---

## ⚠️ Lưu Ý Quan Trọng Về Dữ Liệu Âm Thanh (`caidataudio`)

> [!IMPORTANT]
> Do kích thước lớn của các mô hình học sâu Piper ONNX (`.onnx`), trọng số mạng nơ-ron và tệp cấu hình âm thanh, thư mục **`caidataudio/`** được thiết lập **không đẩy lên Git** để đảm bảo kho lưu trữ luôn nhẹ và tải về nhanh chóng.
> 
> **Cách thiết lập trước khi sử dụng tính năng Xuất Audio:**
> - Đảm bảo bạn đã có thư mục `caidataudio` chứa các mô hình giọng đọc (ví dụ: `giongdoc/`, `piper/`, `models/`).
> - Đặt thư mục `caidataudio` trực tiếp tại thư mục gốc dự án: `audioYT/caidataudio/` (hoặc `AudioTY_Workspace/caidataudio/`).

---

## 🚀 Hướng Dẫn Cài Đặt & Sử Dụng

### 1. Yêu cầu hệ thống
- **Hệ điều hành:** Windows 10 / Windows 11 (64-bit).
- **Python:** Phiên bản 3.10 trở lên (Khuyến nghị Python 3.11 hoặc 3.12).
- **Phần cứng:** Tối thiểu 8GB RAM (Khuyến nghị 16GB - 32GB RAM). Card đồ họa rời NVIDIA (hỗ trợ CUDA / NVENC) để tối ưu hóa tốc độ render video và AI.

### 2. Cài đặt môi trường
Mở PowerShell hoặc Command Prompt tại thư mục dự án và chạy:

```bash
pip install -r requirements.txt
```

### 3. Khởi chạy ứng dụng

**Cách 1: Chạy Launcher trung tâm (Khuyến nghị):**
```bash
python AudioYT.py
```

**Cách 2: Chạy phiên bản Module hóa:**
```bash
cd "AudioTY_Workspace"
python AudioYT.py
```

**Cách 3: Chạy độc lập từng công cụ:**
Bạn có thể khởi chạy trực tiếp bất kỳ tệp công cụ nào khi cần làm việc riêng lẻ:
```bash
python toolcaotruyenSTV.py      # Mở riêng tool Cào STV
python toolsualoi.py             # Mở riêng tool Sửa Lỗi Truyện
python toolxuatamthanh.py        # Mở riêng tool Xuất Audio
python tooleditvideo.py          # Mở riêng tool Biên tập Video Nền & Intro
python toolxuatvideo.py          # Mở riêng Cỗ Máy Render Video
python toolxoalogogemini.py      # Mở riêng tool Xóa Logo Gemini
```

---

## 📜 Giấy Phép & Bản Quyền
Dự án được phát triển phục vụ tự động hóa sản xuất nội dung Audio & Video sáng tạo. Mọi quyền được bảo lưu.
