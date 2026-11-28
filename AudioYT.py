# -*- coding: utf-8 -*-

"""
AudioYT Command Center Pro - PyQt6 (AudioYT All-In-One)
Đồng bộ từ AudioTY_Workspace_C++/tools/audioyt
"""

def install_popup_auto_center():
    pass


# =====================================================================
# EMBEDDED THEME MANAGER
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Bộ Điều Phối & Quản Lý Giao Diện Chuẩn Hóa (Core Theme Manager)
Cung cấp Design System đồng bộ, chế độ Sáng/Tối (Dark/Light Mode),
và sinh mã QSS cho Master Launcher cùng 11 công cụ thành viên.
Đường dẫn: core/theme_manager.py
"""
import os
import sys
import json

# Đường dẫn thư mục cài đặt & cấu hình
_core_dir = os.path.dirname(os.path.abspath(__file__))
_root_dir = os.path.dirname(_core_dir)
THEME_CONFIG_FILE = os.path.join(_root_dir, "caidataudio", "ui_theme_config.json")

# =====================================================================
# BẢNG TOKEN MÀU SẮC (UNIFIED COLOR TOKENS)
# =====================================================================

DARK_TOKENS = {
    # Nền
    "bg_app": "#0f1117",
    "bg_panel": "#141722",
    "bg_card": "#181b28",
    "bg_card_hover": "#1e2335",
    "bg_input": "#161926",
    "bg_hover": "#22273b",
    "bg_selected": "#283049",
    
    # Viền
    "border": "#23283c",
    "border_light": "#2e3550",
    "border_focus": "#38bdf8",
    
    # Chữ
    "text_primary": "#f1f5f9",
    "text_secondary": "#94a3b8",
    "text_muted": "#64748b",
    "text_disabled": "#475569",
    
    # Màu nhấn nhận diện thương hiệu AudioYT Cyan
    "accent": "#38bdf8",
    "accent_hover": "#7dd3fc",
    "accent_active": "#0284c7",
    "accent_bg_subtle": "rgba(56, 189, 248, 0.10)",
    "accent_border_subtle": "rgba(56, 189, 248, 0.28)",
    
    # Trạng thái Semantic
    "success": "#10b981",
    "success_hover": "#34d399",
    "success_bg_subtle": "rgba(16, 185, 129, 0.12)",
    "warning": "#f59e0b",
    "warning_hover": "#fbbf24",
    "warning_bg_subtle": "rgba(245, 158, 11, 0.12)",
    "danger": "#ef4444",
    "danger_hover": "#f87171",
    "danger_bg_subtle": "rgba(239, 68, 68, 0.12)",
    
    # Control đặc thù
    "scrollbar_track": "#0f1117",
    "scrollbar_thumb": "#282f46",
    "scrollbar_thumb_hover": "#3a4465",
    "tab_active_bg": "#0f1117",
    "tab_inactive_bg": "#151824",
    "sys_frame_bg": "#141722",
    "tooltip_bg": "#1a1e2e",
    "tooltip_text": "#f8fafc",
    "tooltip_border": "#38bdf8",
}

LIGHT_TOKENS = {
    # Nền
    "bg_app": "#f8fafc",
    "bg_panel": "#ffffff",
    "bg_card": "#ffffff",
    "bg_card_hover": "#f1f5f9",
    "bg_input": "#ffffff",
    "bg_hover": "#f1f5f9",
    "bg_selected": "#e0f2fe",
    
    # Viền
    "border": "#cbd5e1",
    "border_light": "#e2e8f0",
    "border_focus": "#0284c7",
    
    # Chữ
    "text_primary": "#0f172a",
    "text_secondary": "#475569",
    "text_muted": "#64748b",
    "text_disabled": "#94a3b8",
    
    # Màu nhấn thương hiệu trên nền sáng
    "accent": "#0284c7",
    "accent_hover": "#0369a1",
    "accent_active": "#0c4a6e",
    "accent_bg_subtle": "rgba(2, 132, 199, 0.08)",
    "accent_border_subtle": "rgba(2, 132, 199, 0.28)",
    
    # Trạng thái Semantic
    "success": "#059669",
    "success_hover": "#10b981",
    "success_bg_subtle": "rgba(5, 150, 105, 0.10)",
    "warning": "#d97706",
    "warning_hover": "#f59e0b",
    "warning_bg_subtle": "rgba(217, 119, 6, 0.10)",
    "danger": "#dc2626",
    "danger_hover": "#ef4444",
    "danger_bg_subtle": "rgba(220, 38, 38, 0.10)",
    
    # Control đặc thù
    "scrollbar_track": "#f8fafc",
    "scrollbar_thumb": "#cbd5e1",
    "scrollbar_thumb_hover": "#94a3b8",
    "tab_active_bg": "#f8fafc",
    "tab_inactive_bg": "#f1f5f9",
    "sys_frame_bg": "#ffffff",
    "tooltip_bg": "#ffffff",
    "tooltip_text": "#0f172a",
    "tooltip_border": "#0284c7",
}


def get_current_theme():
    """Lấy tên theme hiện tại ('dark' hoặc 'light') từ môi trường hoặc file lưu."""
    env_theme = os.environ.get("AUDIOYT_THEME", "").strip().lower()
    if env_theme in ("dark", "light"):
        return env_theme

    if os.path.exists(THEME_CONFIG_FILE):
        try:
            with open(THEME_CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                theme = data.get("current_theme", "dark").strip().lower()
                if theme in ("dark", "light"):
                    return theme
        except Exception:
            pass
    return "dark"


def set_current_theme(theme_name: str):
    """Lưu theme mới vào file cấu hình và cập nhật biến môi trường."""
    theme_name = theme_name.strip().lower()
    if theme_name not in ("dark", "light"):
        theme_name = "dark"
    
    os.environ["AUDIOYT_THEME"] = theme_name
    try:
        os.makedirs(os.path.dirname(THEME_CONFIG_FILE), exist_ok=True)
        config_data = {}
        if os.path.exists(THEME_CONFIG_FILE):
            try:
                with open(THEME_CONFIG_FILE, "r", encoding="utf-8") as f:
                    config_data = json.load(f)
            except Exception:
                config_data = {}
        
        config_data["current_theme"] = theme_name
        with open(THEME_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config_data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"[ThemeManager] Không thể lưu cấu hình theme: {e}", file=sys.stderr)
    return theme_name


def get_tokens(theme_name=None):
    """Lấy từ điển màu token tương ứng."""
    if not theme_name:
        theme_name = get_current_theme()
    return LIGHT_TOKENS if theme_name == "light" else DARK_TOKENS


# =====================================================================
# BỘ SINH STYLESHEET CHO MASTER LAUNCHER
# =====================================================================

def get_launcher_qss(theme_name=None):
    """Sinh QSS đồng bộ hoàn chỉnh cho Master Launcher."""
    t = get_tokens(theme_name)
    is_dark = (theme_name or get_current_theme()) != "light"

    return f"""
    /* ===================================================
       AUDIOYT MASTER LAUNCHER STYLESHEET ({'DARK' if is_dark else 'LIGHT'})
       =================================================== */
    QMainWindow {{
        background-color: {t['bg_app']};
    }}
    QWidget#CentralHost {{
        background-color: {t['bg_app']};
        font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
        font-size: 9pt;
    }}

    /* --- SIDEBAR --- */
    QWidget#Sidebar {{
        background-color: {t['bg_panel']};
        border-right: 1px solid {t['border']};
    }}
    QWidget#Sidebar QLabel {{
        background-color: transparent;
        color: {t['text_secondary']};
        font-family: "Segoe UI", sans-serif;
    }}

    /* --- SIDEBAR BUTTONS --- */
    QPushButton.SidebarBtnHome {{
        background-color: transparent;
        border: 1px solid transparent;
        text-align: left;
        padding: 8px 12px;
        color: {t['accent']};
        font-weight: bold;
        font-size: 9pt;
        border-radius: 6px;
        margin: 2px 6px;
    }}
    QPushButton.SidebarBtnHome:hover {{
        background-color: {t['accent_bg_subtle']};
        border-color: {t['accent_border_subtle']};
        color: {t['accent_hover']};
    }}
    QPushButton.SidebarBtnHome[active="true"] {{
        background-color: {t['accent_bg_subtle']};
        border: 1px solid {t['accent_border_subtle']};
        color: {t['accent']};
        font-weight: bold;
    }}

    QPushButton.SidebarBtn {{
        background-color: transparent;
        border: 1px solid transparent;
        text-align: left;
        padding: 8px 12px;
        color: {t['text_secondary']};
        font-weight: 600;
        font-size: 9pt;
        border-radius: 6px;
        margin: 1px 6px;
    }}
    QPushButton.SidebarBtn:hover {{
        background-color: {t['bg_hover']};
        border-color: {t['border_light']};
        color: {t['text_primary']};
    }}
    QPushButton.SidebarBtn[active="true"] {{
        background-color: {t['accent_bg_subtle']};
        border: 1px solid {t['accent_border_subtle']};
        color: {t['accent']};
        font-weight: bold;
    }}

    QPushButton.SidebarBtnAccent {{
        background-color: {t['accent_bg_subtle']};
        border: 1px solid {t['accent_border_subtle']};
        text-align: left;
        padding: 8px 12px;
        color: {t['accent']};
        font-weight: bold;
        font-size: 9pt;
        border-radius: 6px;
        margin: 2px 6px;
    }}
    QPushButton.SidebarBtnAccent:hover {{
        background-color: {t['accent']};
        border-color: {t['accent']};
        color: {'#0d0e12' if is_dark else '#ffffff'};
    }}

    /* Đường phân cách nhóm chức năng menu */
    QFrame.SidebarDivider {{
        background-color: {t['border']};
        max-height: 1px;
        min-height: 1px;
        margin: 4px 12px;
        border: none;
    }}

    /* Toggle Hamburger Button */
    QPushButton#ToggleBtn {{
        background-color: {t['bg_card']};
        border: 1px solid {t['border']};
        border-radius: 6px;
        color: {t['text_secondary']};
        font-size: 13pt;
        font-weight: bold;
        min-width: 32px;
        max-width: 32px;
        min-height: 32px;
        max-height: 32px;
    }}
    QPushButton#ToggleBtn:hover {{
        background-color: {t['bg_hover']};
        border-color: {t['accent']};
        color: {t['accent']};
    }}

    /* Toggle Theme Button (Sáng / Tối) */
    QPushButton#ThemeToggleBtn {{
        background-color: {t['bg_card']};
        border: 1px solid {t['border']};
        color: {t['text_secondary']};
        font-weight: bold;
        padding: 7px 12px;
        margin: 3px 6px;
        font-size: 9pt;
        border-radius: 6px;
        text-align: left;
    }}
    QPushButton#ThemeToggleBtn:hover {{
        background-color: {t['bg_hover']};
        border-color: {t['accent']};
        color: {t['accent']};
    }}

    /* Exit Button */
    QPushButton#ExitBtn {{
        background-color: {t['danger_bg_subtle']};
        border: 1px solid rgba(239, 68, 68, 0.25);
        color: {t['danger']};
        font-weight: bold;
        padding: 7px 12px;
        margin: 3px 6px;
        font-size: 9pt;
        border-radius: 6px;
    }}
    QPushButton#ExitBtn:hover {{
        background-color: {t['danger']};
        border-color: {t['danger']};
        color: #ffffff;
    }}

    /* --- SYSTEM MONITOR FRAME --- */
    QWidget#SysFrame {{
        background-color: {t['sys_frame_bg']};
        border: 1px solid {t['border']};
        border-radius: 8px;
        margin: 4px 4px 6px 4px;
    }}

    QProgressBar.SysProg {{
        border: none;
        border-radius: 2px;
        background-color: {t['bg_app']};
        color: transparent;
        min-width: 0px;
    }}
    QProgressBar.ProgCpu::chunk {{ background-color: {t['accent']}; border-radius: 2px; }}
    QProgressBar.ProgRam::chunk {{ background-color: #a855f7; border-radius: 2px; }}
    QProgressBar.ProgDisk::chunk {{ background-color: {t['warning']}; border-radius: 2px; }}
    QProgressBar.ProgGpu::chunk {{ background-color: {t['success']}; border-radius: 2px; }}
    QProgressBar.ProgVram::chunk {{ background-color: #06b6d4; border-radius: 2px; }}
    QProgressBar.ProgIgpu::chunk {{ background-color: #ec4899; border-radius: 2px; }}

    /* --- TAB WIDGET & BAR --- */
    QTabWidget::pane {{
        border: none;
        background-color: {t['bg_app']};
    }}
    QTabBar {{
        background-color: {t['bg_panel']};
        border-bottom: 1px solid {t['border']};
    }}
    QTabBar::tab {{
        background: {t['tab_inactive_bg']};
        color: {t['text_secondary']};
        padding: 8px 16px;
        border-top-left-radius: 6px;
        border-top-right-radius: 6px;
        border: 1px solid {t['border']};
        border-bottom: none;
        margin-right: 3px;
        font-weight: 600;
        font-size: 9pt;
    }}
    QTabBar::tab:selected {{
        background: {t['tab_active_bg']};
        color: {t['accent']};
        border: 1px solid {t['border_light']};
        border-top: 2px solid {t['accent']};
        border-bottom: 1px solid {t['tab_active_bg']};
        font-weight: bold;
    }}
    QTabBar::tab:hover:!selected {{
        background: {t['bg_hover']};
        color: {t['text_primary']};
        border-color: {t['border_light']};
    }}

    /* --- DASHBOARD CARDS & BUTTONS --- */
    QFrame[class="DashboardCard"], QFrame#DashboardCard, QFrame.DashboardCard {{
        background-color: {t['bg_card']};
        border: 1px solid {t['border']};
        border-radius: 10px;
    }}
    QFrame[class="DashboardCard"]:hover, QFrame#DashboardCard:hover, QFrame.DashboardCard:hover {{
        background-color: {t['bg_card_hover']};
        border-color: {t['accent']};
    }}
    QPushButton[class="CardLaunchBtn"], QPushButton#CardLaunchBtn, QPushButton.CardLaunchBtn {{
        background-color: {t['bg_panel']};
        color: {t['accent']};
        font-weight: bold;
        border: 1px solid {t['border_light']};
        border-radius: 6px;
        padding: 8px 16px;
        font-size: 9pt;
    }}
    QPushButton[class="CardLaunchBtn"]:hover, QPushButton#CardLaunchBtn:hover, QPushButton.CardLaunchBtn:hover {{
        background-color: {t['accent']};
        color: {'#0d0e12' if is_dark else '#ffffff'};
        border-color: {t['accent']};
    }}

    /* Banner chuyển nhanh về tab đang chạy trên Dashboard */
    QFrame#DashboardActiveTabsBanner {{
        background-color: {t['accent_bg_subtle']};
        border: 1px solid {t['accent_border_subtle']};
        border-radius: 8px;
    }}
    QFrame#DashboardActiveTabsBanner:hover {{
        background-color: {t['bg_hover']};
        border-color: {t['accent']};
    }}

    /* QScrollArea Dashboard */
    QScrollArea#DashboardScroll {{
        background-color: transparent;
        border: none;
    }}
    QWidget#DashboardContent {{
        background-color: transparent;
    }}

    /* Tip Frame */
    QFrame#DashboardTipFrame {{
        background-color: {t['bg_card']};
        border: 1px solid {t['border_light']};
        border-radius: 8px;
    }}

    /* ToolTip */
    QToolTip {{
        background-color: {t['tooltip_bg']};
        color: {t['tooltip_text']};
        border: 1px solid {t['tooltip_border']};
        border-radius: 6px;
        padding: 6px 12px;
        font-family: "Segoe UI", -apple-system, sans-serif;
        font-size: 9pt;
        font-weight: 500;
    }}
    """


# =====================================================================
# BỘ SINH STYLESHEET DÙNG CHUNG CHO 11 CÔNG CỤ THÀNH VIÊN
# =====================================================================

def get_tool_common_qss(theme_name=None):
    """Sinh QSS đồng bộ toàn diện cho các công cụ con trong hệ sinh thái."""
    t = get_tokens(theme_name)
    is_dark = (theme_name or get_current_theme()) != "light"

    return f"""
    /* ===================================================
       AUDIOYT UNIFIED TOOL STYLESHEET ({'DARK' if is_dark else 'LIGHT'})
       =================================================== */
    QMainWindow, QWidget {{
        background-color: {t['bg_app']};
        color: {t['text_primary']};
        font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
        font-size: 9pt;
    }}

    /* Nhãn văn bản */
    QLabel {{
        background-color: transparent;
        color: {t['text_primary']};
    }}
    QLabel#lbl_dim, QLabel.dim {{
        color: {t['text_secondary']};
    }}
    QLabel#lbl_accent, QLabel.accent {{
        color: {t['accent']};
        font-weight: bold;
    }}

    /* Khung nhập liệu (Input Controls) */
    QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox {{
        background-color: {t['bg_input']};
        color: {t['text_primary']};
        border: 1px solid {t['border']};
        border-radius: 5px;
        padding: 5px 8px;
        selection-background-color: {t['accent']};
        selection-color: {'#0d0e12' if is_dark else '#ffffff'};
    }}
    QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
        border: 1px solid {t['border_focus']};
        background-color: {t['bg_input']};
    }}
    QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled, QSpinBox:disabled {{
        background-color: {t['bg_hover']};
        color: {t['text_disabled']};
        border-color: {t['border']};
    }}

    /* Hộp chọn ComboBox */
    QComboBox {{
        background-color: {t['bg_input']};
        color: {t['text_primary']};
        border: 1px solid {t['border']};
        border-radius: 5px;
        padding: 4px 8px;
    }}
    QComboBox:focus, QComboBox:hover {{
        border: 1px solid {t['border_focus']};
    }}
    QComboBox::drop-down {{
        subcontrol-origin: padding;
        subcontrol-position: top right;
        width: 20px;
        border-left: 1px solid {t['border']};
    }}
    QComboBox QAbstractItemView {{
        background-color: {t['bg_panel']};
        color: {t['text_primary']};
        border: 1px solid {t['border_light']};
        selection-background-color: {t['bg_hover']};
        selection-color: {t['accent']};
        outline: none;
        padding: 4px;
    }}

    /* Nhóm chức năng QGroupBox */
    QGroupBox {{
        background-color: {t['bg_panel']};
        border: 1px solid {t['border']};
        border-radius: 8px;
        margin-top: 14px;
        padding: 14px 10px 10px 10px;
        font-weight: 600;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 12px;
        padding: 1px 8px;
        color: {t['accent']};
        font-weight: bold;
        background-color: {t['bg_panel']};
        border-radius: 3px;
    }}

    /* Nút bấm QPushButton */
    QPushButton {{
        background-color: {t['bg_card']};
        color: {t['text_primary']};
        border: 1px solid {t['border']};
        border-radius: 5px;
        padding: 4px 8px;
        min-width: 0px;
        font-weight: 500;
        font-size: 9pt;
    }}
    QPushButton:hover {{
        background-color: {t['bg_hover']};
        border-color: {t['border_light']};
        color: {t['text_primary']};
    }}
    QPushButton:pressed {{
        background-color: {t['bg_selected']};
    }}
    QPushButton:disabled {{
        background-color: {t['bg_hover']};
        color: {t['text_disabled']};
        border-color: {t['border']};
    }}

    /* Nút Nhấn Nổi Bật (Accent Primary) */
    QPushButton#accent, QPushButton.btn-primary, QPushButton.btn-accent {{
        background-color: {t['accent']};
        color: {'#0d0e12' if is_dark else '#ffffff'};
        border: 1px solid {t['accent']};
        font-weight: bold;
    }}
    QPushButton#accent:hover, QPushButton.btn-primary:hover, QPushButton.btn-accent:hover {{
        background-color: {t['accent_hover']};
        border-color: {t['accent_hover']};
    }}
    QPushButton#accent:pressed, QPushButton.btn-primary:pressed {{
        background-color: {t['accent_active']};
    }}

    /* Nút Thành Công (Success Action) */
    QPushButton#success, QPushButton.btn-success {{
        background-color: {t['success']};
        color: #ffffff;
        border: 1px solid {t['success']};
        font-weight: bold;
    }}
    QPushButton#success:hover, QPushButton.btn-success:hover {{
        background-color: {t['success_hover']};
        border-color: {t['success_hover']};
    }}

    /* Nút Cảnh Báo / Xóa (Danger Action) */
    QPushButton#danger, QPushButton.btn-danger {{
        background-color: {t['danger']};
        color: #ffffff;
        border: 1px solid {t['danger']};
        font-weight: bold;
    }}
    QPushButton#danger:hover, QPushButton.btn-danger:hover {{
        background-color: {t['danger_hover']};
        border-color: {t['danger_hover']};
    }}

    /* Hộp kiểm QCheckBox & QRadioButton */
    QCheckBox, QRadioButton {{
        spacing: 6px;
        color: {t['text_primary']};
        background-color: transparent;
    }}
    QCheckBox::indicator, QRadioButton::indicator {{
        width: 16px;
        height: 16px;
        border: 1px solid {t['border_light']};
        border-radius: 3px;
        background-color: {t['bg_input']};
    }}
    QRadioButton::indicator {{
        border-radius: 8px;
    }}
    QCheckBox::indicator:hover, QRadioButton::indicator:hover {{
        border-color: {t['accent']};
    }}
    QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
        background-color: {t['accent']};
        border-color: {t['accent']};
    }}

    /* Danh Sách & Bảng Dữ Liệu QListWidget, QTableView, ... */
    QListWidget, QListView, QTableWidget, QTableView, QTreeWidget, QTreeView {{
        background-color: {t['bg_panel']};
        alternate-background-color: {t['bg_card_hover']};
        color: {t['text_primary']};
        border: 1px solid {t['border']};
        gridline-color: {t['border']};
        border-radius: 6px;
        selection-background-color: {t['bg_selected']};
        selection-color: {t['text_primary']};
    }}
    QListWidget::item:hover, QListView::item:hover {{
        background-color: {t['bg_hover']};
    }}
    QListWidget::item:selected, QListView::item:selected,
    QTableWidget::item:selected, QTableView::item:selected,
    QTreeWidget::item:selected, QTreeView::item:selected {{
        background-color: {t['bg_selected']};
        color: {t['text_primary']};
    }}
    QHeaderView::section {{
        background-color: {t['bg_card']};
        color: {t['text_secondary']};
        padding: 6px 8px;
        border: none;
        border-right: 1px solid {t['border']};
        border-bottom: 1px solid {t['border']};
        font-weight: bold;
    }}
    QTableCornerButton::section {{
        background-color: {t['bg_card']};
        border: none;
    }}

    /* Tab Widget & Bar trong công cụ */
    QTabWidget::pane {{
        border: 1px solid {t['border']};
        background-color: {t['bg_panel']};
        border-radius: 6px;
    }}
    QTabBar::tab {{
        background: {t['tab_inactive_bg']};
        color: {t['text_secondary']};
        padding: 6px 14px;
        border-top-left-radius: 6px;
        border-top-right-radius: 6px;
        border: 1px solid {t['border']};
        border-bottom: none;
        margin-right: 2px;
        font-weight: 600;
    }}
    QTabBar::tab:selected {{
        background: {t['tab_active_bg']};
        color: {t['accent']};
        border: 1px solid {t['border_light']};
        border-top: 2px solid {t['accent']};
        border-bottom: 1px solid {t['tab_active_bg']};
        font-weight: bold;
    }}
    QTabBar::tab:hover:!selected {{
        background: {t['bg_hover']};
        color: {t['text_primary']};
    }}

    /* Menu ngữ cảnh */
    QMenu {{
        background-color: {t['bg_panel']};
        color: {t['text_primary']};
        border: 1px solid {t['border_light']};
        border-radius: 6px;
        padding: 4px;
    }}
    QMenu::item {{
        padding: 6px 20px 6px 12px;
        border-radius: 4px;
    }}
    QMenu::item:selected {{
        background-color: {t['bg_hover']};
        color: {t['accent']};
    }}
    QMenu::separator {{
        height: 1px;
        background-color: {t['border']};
        margin: 4px 8px;
    }}

    /* Thanh trượt QSlider */
    QSlider::groove:horizontal {{
        height: 6px;
        background: {t['border_light']};
        border-radius: 3px;
    }}
    QSlider::sub-page:horizontal {{
        background: {t['accent']};
        border-radius: 3px;
    }}
    QSlider::handle:horizontal {{
        background: {t['accent']};
        width: 14px;
        margin-top: -4px;
        margin-bottom: -4px;
        border-radius: 7px;
    }}
    QSlider::handle:horizontal:hover {{
        background: {t['accent_hover']};
    }}

    /* Thanh Tiến Trình QProgressBar */
    QProgressBar {{
        background-color: {t['bg_card']};
        color: {t['text_primary']};
        border: 1px solid {t['border']};
        border-radius: 4px;
        text-align: center;
        font-weight: 600;
        font-size: 8.5pt;
        min-height: 14px;
    }}
    QProgressBar::chunk {{
        background-color: {t['accent']};
        border-radius: 3px;
    }}

    /* Thanh Phân Cách QSplitter */
    QSplitter::handle {{
        background-color: {t['border']};
    }}
    QSplitter::handle:hover {{
        background-color: {t['accent']};
    }}

    /* Thanh Cuộn QScrollBar Chuẩn Hóa */
    QScrollBar:vertical {{
        background-color: {t['scrollbar_track']};
        width: 8px;
        margin: 0;
        border-radius: 4px;
    }}
    QScrollBar::handle:vertical {{
        background-color: {t['scrollbar_thumb']};
        min-height: 25px;
        border-radius: 4px;
    }}
    QScrollBar::handle:vertical:hover {{
        background-color: {t['scrollbar_thumb_hover']};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QScrollBar:horizontal {{
        background-color: {t['scrollbar_track']};
        height: 8px;
        margin: 0;
        border-radius: 4px;
    }}
    QScrollBar::handle:horizontal {{
        background-color: {t['scrollbar_thumb']};
        min-width: 25px;
        border-radius: 4px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background-color: {t['scrollbar_thumb_hover']};
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0px;
    }}

    /* Hộp thoại thông báo & ToolTip */
    QDialog, QMessageBox {{
        background-color: {t['bg_panel']};
        color: {t['text_primary']};
    }}
    QToolTip {{
        background-color: {t['tooltip_bg']};
        color: {t['tooltip_text']};
        border: 1px solid {t['tooltip_border']};
        border-radius: 6px;
        padding: 6px 12px;
        font-family: "Segoe UI", -apple-system, sans-serif;
        font-size: 9pt;
        font-weight: 500;
    }}
    """


def get_popup_style(theme_name=None):
    """
    Sinh stylesheet chuẩn cho mọi QDialog / QMessageBox / Thông báo,
    hoàn toàn tương thích và đồng bộ 100% giữa Theme Sáng và Tối.
    """
    if not theme_name:
        theme_name = get_current_theme()
    t = get_tokens(theme_name)
    is_dark = (theme_name == 'dark')

    return f"""
    QMessageBox, QDialog {{
        background-color: {t['bg_panel']};
        color: {t['text_primary']};
        font-family: 'Segoe UI', Arial, sans-serif;
        font-size: 9.5pt;
        border: 1px solid {t['border']};
        border-radius: 8px;
    }}
    QMessageBox QLabel, QDialog QLabel {{
        color: {t['text_primary']};
        font-size: 9.5pt;
        line-height: 140%;
        background-color: transparent;
    }}
    QDialog QTextEdit, QDialog QPlainTextEdit {{
        background-color: {t['bg_input']};
        color: {t['text_primary']};
        border: 1px solid {t['border']};
        border-radius: 5px;
        padding: 6px;
        font-size: 9pt;
    }}
    QDialog QLineEdit, QDialog QSpinBox, QDialog QComboBox {{
        background-color: {t['bg_input']};
        color: {t['text_primary']};
        border: 1px solid {t['border']};
        border-radius: 5px;
        padding: 5px 8px;
        font-size: 9pt;
    }}
    QDialog QLineEdit:focus, QDialog QComboBox:focus, QDialog QSpinBox:focus {{
        border: 1px solid {t['accent']};
    }}
    QDialog QGroupBox {{
        font-weight: bold;
        color: {t['accent']};
        border: 1px solid {t['border']};
        border-radius: 6px;
        margin-top: 10px;
        padding-top: 12px;
        background-color: {t['bg_card']};
    }}
    QDialog QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 10px;
        padding: 1px 8px;
        background-color: {t['bg_card']};
        color: {t['accent']};
        border-radius: 3px;
    }}
    QDialog QTableWidget {{
        background-color: {t['bg_card']};
        color: {t['text_primary']};
        border: 1px solid {t['border']};
        gridline-color: {t['border']};
    }}
    QDialog QHeaderView::section {{
        background-color: {t['bg_panel']};
        color: {t['text_primary']};
        font-weight: bold;
        border: 1px solid {t['border']};
        padding: 4px;
    }}
    QPushButton {{
        background-color: {t['bg_card']};
        color: {t['text_primary']};
        border: 1px solid {t['border']};
        border-radius: 6px;
        padding: 6px 18px;
        font-weight: 600;
        font-size: 9pt;
        min-width: 80px;
        min-height: 24px;
    }}
    QPushButton:hover {{
        background-color: {t['bg_hover']};
        border-color: {t['border_light']};
        color: {t['text_primary']};
    }}
    QPushButton:pressed {{
        background-color: {t['bg_selected']};
    }}
    QPushButton#accent, QPushButton#BtnSave, QPushButton.btn-primary, QPushButton:default {{
        background-color: {t['accent']};
        color: {'#0d0e12' if is_dark else '#ffffff'};
        border: 1px solid {t['accent']};
        font-weight: bold;
    }}
    QPushButton#accent:hover, QPushButton#BtnSave:hover, QPushButton.btn-primary:hover, QPushButton:default:hover {{
        background-color: {t['accent_hover']};
        border-color: {t['accent_hover']};
    }}
    QPushButton#danger, QPushButton#btn_revert {{
        background-color: {'#7f1d1d' if is_dark else '#fee2e2'};
        color: {'#fca5a5' if is_dark else '#991b1b'};
        border: 1px solid {'#991b1b' if is_dark else '#fca5a5'};
        font-weight: bold;
    }}
    QPushButton#danger:hover, QPushButton#btn_revert:hover {{
        background-color: {'#991b1b' if is_dark else '#fecaca'};
        color: {'#ffffff' if is_dark else '#7f1d1d'};
    }}
    QPushButton#success, QPushButton#btn_keep_ai {{
        background-color: {'#14532d' if is_dark else '#dcfce7'};
        color: {'#86efac' if is_dark else '#166534'};
        border: 1px solid {'#166534' if is_dark else '#86efac'};
        font-weight: bold;
    }}
    QPushButton#success:hover, QPushButton#btn_keep_ai:hover {{
        background-color: {'#166534' if is_dark else '#bbf7d0'};
        color: {'#ffffff' if is_dark else '#14532d'};
    }}
    """


def apply_dialog_theme(dialog, theme_name=None):
    """Áp dụng theme cho một QDialog hoặc QMessageBox cụ thể."""
    if dialog is None:
        return
    style = get_popup_style(theme_name)
    dialog.setStyleSheet(style)


def apply_theme_to_app(app, theme_name=None, is_launcher=False):
    """Áp dụng theme cho QApplication tức thời."""
    if not theme_name:
        theme_name = get_current_theme()
    
    app.setStyle("Fusion")
    if is_launcher:
        qss = get_launcher_qss(theme_name)
    else:
        qss = get_tool_common_qss(theme_name)
    
    app.setStyleSheet(qss)
    return theme_name


# =====================================================================
# MODULE: cauhinh/thietlap.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Thiết lập cấu hình hệ thống & Hằng số toàn cục
Đường dẫn: tools/audioyt/cauhinh/thietlap.py
"""
import os
import sys

# Cấu hình mã hóa UTF-8 và line-buffering an toàn cho Windows
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
        sys.stderr.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    except Exception:
        pass

# Tắt các cảnh báo font nội bộ của Qt (OpenType support missing)
os.environ["QT_LOGGING_RULES"] = "qt.text.font.db=false;qt.text.font.db.warning=false;*.debug=false"

# Xác định các đường dẫn gốc của hệ thống
# thietlap.py -> cauhinh -> audioyt -> tools -> AudioTY root
BASE_DIR = os.path.dirname(os.path.abspath(__file__))                  # AudioTY_All_In_One (root)
AUDIOYT_DIR = BASE_DIR
TOOLS_DIR = BASE_DIR
CORE_DIR = os.path.join(BASE_DIR, "core")                               # core

for p in [BASE_DIR, TOOLS_DIR, AUDIOYT_DIR, CORE_DIR]:
    if os.path.exists(p) and p not in sys.path:
        sys.path.insert(0, p)

# =====================================================================
# CONSTANTS & FILTER LISTS (Giảm thiểu cấp phát bộ nhớ trong vòng lặp I/O)
# =====================================================================
BOX_DRAWING_CHARS = ('╔', '║', '╠', '╟', '╚', '═')

SKIP_CHAPTER_KEYWORDS = (
    "Đang đọc từ từ",
    "Bỏ qua giả lập đọc",
    "Lưu Xong [Chương",
    "Lưu Xong [Chapter",
    "Tự động chuyển tiếp sang cào Chương",
    "Điều hướng vào Chương",
)

IGNORE_STDERR_KEYWORDS = (
    "pkg_resources is deprecated",
    "qt.multimedia.ffmpeg",
    "qt.text.font.db",
    "OpenType support missing",
    "ffmpeg version",
    "built with gcc",
    "configuration: --",
    "libavutil",
    "libavcodec",
    "libavformat",
    "libavdevice",
    "libavfilter",
    "libswscale",
    "libswresample",
    "libpostproc",
    "UserWarning",
    "DeprecationWarning",
    "DirectWrite",
    "QWindowsWindow",
    "GoogleDriveFS",
    "ctxmenu.cc",
    "InitGoogle()",
    "shell_ipc_client",
    "Source Location Trace"
)

# Tập hợp lưu giữ tham chiếu các QProcess đang thoát ngầm để chống lỗi "Destroyed while process is still running"
_TERMINATING_PROCESSES = set()

# Bảng cấu hình công cụ: (module_name, class_name, is_heavy_render)
# Toàn bộ tool con được định tuyến chính xác vào package tools/<tentool>/main.py
TOOL_CONFIGS = {
    "TruyenScraperApp": ("toolcaotruyen", "TruyenScraperApp", False),
    "SangTacVietApp": ("toolcaotruyenSTV", "TruyenScraperApp", False),
    "DichTruyenApp": ("tooldichtruyen", "DichTruyenApp", False),
    "TextCleanerApp": ("toolsualoi", "TextCleanerApp", False),
    "UltimateWorkflowGUI": ("toolxuatamthanh", "UltimateWorkflowGUI", False),
    "AdvancedBatchUI": ("toolxuatvideo", "AdvancedBatchUI", False),
    "TestVoiceApp": ("toolthugiongnoi", "TestVoiceApp", False),
    "CapCutToolApp": ("tooldondulieuedit", "CapCutToolApp", False),
    "DonDuLieuApp": ("tooldondulieuedit", "CapCutToolApp", False),
    "GeminiRemoverApp": ("toolxoalogogemini", "GeminiRemoverGUI", False),
    "GeminiRemoverGUI": ("toolxoalogogemini", "GeminiRemoverGUI", False),
    "VideoBgEditorApp": ("tooleditvideo", "VideoBgEditorApp", False),
    "EditVideoApp": ("tooleditvideo", "VideoBgEditorApp", False),
    "QuanLyTruyenApp": ("toolquanlytruyen", "QuanLyTruyenApp", False),
    "StoryManagerApp": ("toolquanlytruyen", "QuanLyTruyenApp", False),
    "AudioYTApp": ("AudioYT", "AudioYTLauncher", False),
}


# =====================================================================
# MODULE: tientrinh/chaytientrinhcon.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Khởi chạy và lưu trữ tiến trình con độc lập (Isolated Tool Host Runner)
Chạy từng công cụ con trong một tiến trình OS riêng biệt (Process Isolation) với GIL & RAM/VRAM riêng.
"""
import os
import sys
import json
import threading
import importlib
import traceback
import psutil
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QLineEdit, QTextEdit, QPlainTextEdit,
    QAbstractSpinBox, QComboBox
)
from PyQt6.QtCore import Qt, QTimer, QEvent, QObject, pyqtSignal


def run_hosted_tool(module_name: str, class_name: str, low_priority: bool = False, startup_theme: str = None):
    """
    Host runner chạy một công cụ con trong một tiến trình độc lập (Process Isolation).
    Giao diện Sáng/Tối được xác định và cố định ngay từ lúc khởi động tiến trình,
    không đổi ngang giữa chừng để chống triệt để lỗi màu, mất chữ hay gián đoạn phiên làm việc.
    """
    os.environ["AUDIOYT_HOSTED"] = "1"
    if startup_theme:
        os.environ["AUDIOYT_THEME"] = startup_theme
    os.environ["QT_LOGGING_RULES"] = "qt.text.font.db=false;qt.text.font.db.warning=false;*.debug=false"

    # Cấu hình UTF-8 và line-buffering tức thời cho tiến trình con
    if hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
            sys.stderr.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
        except Exception:
            pass

    # Đặt độ ưu tiên CPU thấp hơn nếu là tác vụ render nặng
    if low_priority:
        try:
            p = psutil.Process(os.getpid())
            p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
            print(f"[ToolHost] Da dat Priority = BELOW_NORMAL cho {module_name} (PID: {os.getpid()})", flush=True)
        except Exception as e:
            print(f"[ToolHost] Khong the dat Priority: {e}", flush=True)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    # Tắt quitOnLastWindowClosed để tránh tiến trình con tự động tắt khi đóng Popup Completer, Combobox hay Dialog
    app.setQuitOnLastWindowClosed(False)

    # Nạp giao diện cố định (Dark / Light) từ Core Theme Engine ngay khi khởi chạy
    try:
        pass
        theme_to_apply = startup_theme or get_current_theme()
        apply_theme_to_app(app, theme_name=theme_to_apply, is_launcher=False)
    except Exception:
        pass

    # Tự động căn giữa toàn diện cho mọi Popup / Dialog / QMessageBox trên khung Tool
    try:
        pass
        install_popup_auto_center()
    except Exception:
        pass

    abort_requested = threading.Event()
    close_dispatched = threading.Event()
    tool_window = None
    focus_mgr = None

    class IPCNotifier(QObject):
        trigger_close = pyqtSignal()
        trigger_can_close = pyqtSignal(str)
        trigger_focus = pyqtSignal()
        trigger_theme = pyqtSignal(str)
        trigger_fill_stv = pyqtSignal(str, str)
        trigger_fill_search = pyqtSignal(str)

    notifier = IPCNotifier()

    def _cleanup_child_processes():
        """Dọn dẹp triệt để mọi tiến trình con (FFmpeg, Piper, Chrome, Rust/C++ runner...) thuộc tool này."""
        try:
            me = psutil.Process(os.getpid())
            children = me.children(recursive=True)
            if not children:
                return
            for ch in children:
                try:
                    ch.terminate()
                except Exception:
                    pass
            _, alive = psutil.wait_procs(children, timeout=0.6)
            for ch in alive:
                try:
                    ch.kill()
                except Exception:
                    pass
        except Exception:
            pass

    def on_close_requested():
        nonlocal tool_window
        if close_dispatched.is_set():
            return
        close_dispatched.set()
        if tool_window is not None:
            if hasattr(tool_window, 'shutdown'):
                try: tool_window.shutdown()
                except Exception: pass
            elif hasattr(tool_window, 'save_session'):
                try: tool_window.save_session()
                except Exception: pass
            try:
                tool_window.closeEvent = lambda e: e.accept()
                tool_window.close()
            except Exception: pass
        _cleanup_child_processes()
        app.quit()

    def on_can_close_requested(req_id: str):
        nonlocal tool_window
        try:
            can_close = True
            title = "Xác nhận đóng tab"
            message = ""
            block_close = False

            if tool_window is not None:
                if hasattr(tool_window, "get_close_status") and callable(tool_window.get_close_status):
                    res = tool_window.get_close_status()
                    if isinstance(res, tuple) and len(res) >= 3:
                        can_close = bool(res[0])
                        title = str(res[1] or title)
                        message = str(res[2] or "")
                        block_close = bool(res[3]) if len(res) > 3 else False
                else:
                    # Fallback kiểm tra các cờ chạy ngầm phổ biến nếu tool chưa định nghĩa get_close_status
                    is_busy = bool(
                        getattr(tool_window, "is_running", False)
                        or getattr(tool_window, "is_rendering_queue", False)
                        or getattr(tool_window, "is_crawling", False)
                    )
                    if not is_busy:
                        for attr in ("worker", "batch_worker"):
                            w = getattr(tool_window, attr, None)
                            if w is not None and hasattr(w, "isRunning") and w.isRunning():
                                is_busy = True
                                break
                    if is_busy:
                        can_close = False
                        message = "Công cụ này đang chạy tác vụ trong nền.\n\nNếu đóng lúc này, tiến trình đang làm dở sẽ bị dừng đột ngột.\n\nBạn có chắc chắn muốn DỪNG và ĐÓNG TAB không?"

            if can_close:
                print(f"CLOSE_OK:{req_id}", flush=True)
            else:
                payload = json.dumps({
                    "title": title,
                    "message": message,
                    "block_close": block_close,
                }, ensure_ascii=False)
                print(f"CLOSE_BUSY:{req_id}:{payload}", flush=True)
        except Exception:
            print(f"CLOSE_OK:{req_id}", flush=True)

    def on_focus_requested():
        nonlocal focus_mgr
        if focus_mgr is not None:
            focus_mgr.restore_focus()

    def on_theme_requested(theme_name):
        nonlocal tool_window
        try:
            pass
            apply_theme_to_app(app, theme_name=theme_name, is_launcher=False)
            if tool_window is not None:
                if hasattr(tool_window, 'on_theme_changed') and callable(tool_window.on_theme_changed):
                    try:
                        tool_window.on_theme_changed(theme_name)
                    except Exception:
                        pass
                tool_window.update()
        except Exception as e:
            print(f"[ToolHost] Lỗi áp dụng theme {theme_name}: {e}", file=sys.stderr)

    def on_fill_stv_requested(url, title):
        nonlocal tool_window
        if tool_window is None:
            return
        try:
            if hasattr(tool_window, "url_entry"):
                tool_window.url_entry.setText(url)
            if hasattr(tool_window, "novel_name_entry") and title and not tool_window.novel_name_entry.text().strip():
                tool_window.novel_name_entry.setText(title)
        except Exception:
            pass

    def on_fill_search_requested(search_text):
        nonlocal tool_window
        if tool_window is None:
            return
        try:
            if hasattr(tool_window, "apply_search_text") and callable(tool_window.apply_search_text):
                tool_window.apply_search_text(search_text)
        except Exception:
            pass

    notifier.trigger_close.connect(on_close_requested)
    notifier.trigger_can_close.connect(on_can_close_requested)
    notifier.trigger_focus.connect(on_focus_requested)
    notifier.trigger_theme.connect(on_theme_requested)
    notifier.trigger_fill_stv.connect(on_fill_stv_requested)
    notifier.trigger_fill_search.connect(on_fill_search_requested)

    # Watchdog kiểm tra định kỳ Launcher cha còn sống hay không (chống Orphaned HWND 0xc0000409)
    def parent_watchdog():
        import time
        ppid = os.getppid()
        while True:
            time.sleep(1.0)
            try:
                if not psutil.pid_exists(ppid):
                    abort_requested.set()
                    notifier.trigger_close.emit()
                    break
            except Exception:
                break

    watchdog_t = threading.Thread(target=parent_watchdog, daemon=True)
    watchdog_t.start()

    if abort_requested.is_set():
        sys.exit(0)

    try:
        mod = importlib.import_module(module_name)
        tool_cls = getattr(mod, class_name)
    except Exception as e:
        print(f"ERROR_IMPORT:{e}", flush=True)
        traceback.print_exc()
        sys.exit(1)

    # Lắng nghe lệnh đóng và focus bàn phím từ Launcher qua stdin
    # Khởi động sau khi import module hoàn tất để tránh CRT stdin deadlock với OpenCV/C-extensions
    def stdin_listener():
        try:
            while True:
                line = sys.stdin.readline()
                if not line:
                    break
                cmd = line.strip()
                if cmd == "CMD_CLOSE":
                    abort_requested.set()
                    notifier.trigger_close.emit()
                    return
                elif cmd.startswith("CMD_CAN_CLOSE:"):
                    req_id = cmd.split(":", 1)[1].strip()
                    notifier.trigger_can_close.emit(req_id)
                elif cmd == "CMD_FOCUS":
                    notifier.trigger_focus.emit()
                elif cmd.startswith("CMD_THEME:"):
                    # Theme cố định suốt vòng đời phiên làm việc của tool, bỏ qua đổi ngang
                    pass
                elif cmd.startswith("CMD_FILL_STV:"):
                    try:
                        import json as _json
                        payload = _json.loads(cmd.split(":", 1)[1])
                        notifier.trigger_fill_stv.emit(
                            payload.get("url", ""), payload.get("title", "")
                        )
                    except Exception:
                        pass
                elif cmd.startswith("CMD_FILL_SEARCH:"):
                    try:
                        import json as _json
                        payload = _json.loads(cmd.split(":", 1)[1])
                        notifier.trigger_fill_search.emit(payload.get("text", ""))
                    except Exception:
                        pass
        except Exception:
            pass
        # Khi stdin pipe đóng do Launcher chính đóng hoặc gặp sự cố
        try:
            abort_requested.set()
            notifier.trigger_close.emit()
        except Exception:
            pass

    t = threading.Thread(target=stdin_listener, daemon=True)
    t.start()

    if abort_requested.is_set():
        sys.exit(0)

    try:
        tool_window = tool_cls()

        if abort_requested.is_set():
            on_close_requested()
            sys.exit(0)

        # Bỏ viền và thanh tiêu đề OS để nhúng vừa vặn vào Tab
        tool_window.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        tool_window.show()
        tool_window.activateWindow()
        tool_window.raise_()
        tool_window.setFocus()

        # In HWND để Launcher bắt được và nhúng ngay lập tức
        hwnd = int(tool_window.winId())
        print(f"TOOL_HWND:{hwnd}", flush=True)

        class ChildAppFocusManager(QObject):
            """
            Quản lý và ghi nhớ widget nhập liệu đang thao tác trong tiến trình con.
            Khi chuyển đổi giữa các Tab và click chuột quay lại, tự động phục hồi focus
            vào đúng ô đang gõ dở hoặc ô nhập liệu đầu tiên.
            """
            def __init__(self, main_win):
                super().__init__()
                self.main_win = main_win
                self.last_focused_widget = None

            def eventFilter(self, obj, event):
                try:
                    if event.type() in (QEvent.Type.FocusIn, QEvent.Type.MouseButtonPress):
                        target = obj
                        if isinstance(target, QAbstractSpinBox):
                            target = target.lineEdit()
                        elif isinstance(target, QComboBox) and target.isEditable():
                            target = target.lineEdit()
                        elif not isinstance(target, (QLineEdit, QTextEdit, QPlainTextEdit)):
                            parent = getattr(target, 'parent', lambda: None)()
                            if isinstance(parent, (QTextEdit, QPlainTextEdit)):
                                target = parent

                        # Chỉ ghi nhớ các ô nhập văn bản thực sự và có thể chỉnh sửa (không phải ReadOnly).
                        # Bỏ qua hoàn toàn QPushButton, QFrame, QLabel, QHeaderView...
                        if isinstance(target, (QLineEdit, QTextEdit, QPlainTextEdit)):
                            if not getattr(target, 'isReadOnly', lambda: False)():
                                self.last_focused_widget = target
                except Exception:
                    pass
                return super().eventFilter(obj, event)

            def restore_focus(self):
                try:
                    # Nếu người dùng đang nhấn giữ chuột (ví dụ đang bấm nút), không cướp focus hay activateWindow
                    # để tránh cắt ngang nhịp MouseButtonPress -> MouseButtonRelease.
                    if QApplication.mouseButtons() != Qt.MouseButton.NoButton:
                        return

                    # 1. Nếu có Modal Dialog (như hộp thoại xác nhận, phục hồi hàng đợi, chọn tệp):
                    # Ưu tiên kích hoạt và giữ focus cho Modal Dialog, không cướp focus
                    active_modal = QApplication.activeModalWidget()
                    if active_modal:
                        try:
                            if not active_modal.isActiveWindow():
                                active_modal.activateWindow()
                            fw = active_modal.focusWidget()
                            if fw and fw.isVisible() and fw.isEnabled():
                                fw.setFocus(Qt.FocusReason.OtherFocusReason)
                            else:
                                for child in active_modal.findChildren((QLineEdit, QTextEdit, QPlainTextEdit)):
                                    if child.isVisible() and child.isEnabled() and not getattr(child, 'isReadOnly', lambda: False)():
                                        child.setFocus(Qt.FocusReason.OtherFocusReason)
                                        return
                                active_modal.setFocus()
                        except Exception:
                            pass
                        return

                    # Kích hoạt cửa sổ chính của Tool con trong QApplication nội bộ để Qt bật trạng thái active và hiển thị con trỏ Caret nhấp nháy
                    try:
                        if not self.main_win.isActiveWindow():
                            self.main_win.activateWindow()
                            self.main_win.raise_()
                    except Exception:
                        pass

                    # 2. Khôi phục lại ô nhập liệu đang thao tác dở (bảo vệ đối tượng C++ đã bị hủy)
                    target = self.last_focused_widget
                    if target is not None:
                        try:
                            if (not target.isVisible() 
                                or not target.isEnabled() 
                                or target.focusPolicy() == Qt.FocusPolicy.NoFocus
                                or getattr(target, 'isReadOnly', lambda: False)()):
                                target = None
                        except RuntimeError:
                            self.last_focused_widget = None
                            target = None

                    if target is not None:
                        target.setFocus(Qt.FocusReason.OtherFocusReason)
                        return

                    # 3. Nếu tool con có định nghĩa ô nhập liệu ưu tiên mặc định (ví dụ: ô tên truyện trong toolsualoi)
                    if hasattr(self.main_win, 'focus_default_input') and callable(self.main_win.focus_default_input):
                        try:
                            self.main_win.focus_default_input()
                            return
                        except Exception:
                            pass

                    # 4. Tự động đưa bàn phím vào ô nhập liệu có thể chỉnh sửa đầu tiên (không phải ReadOnly)
                    # Ưu tiên ô có StrongFocus hoặc TabFocus (bỏ qua ClickFocus như ô thư mục nguồn)
                    for child in self.main_win.findChildren((QLineEdit, QTextEdit, QPlainTextEdit)):
                        if child.isVisible() and child.isEnabled() and not getattr(child, 'isReadOnly', lambda: False)():
                            if child.focusPolicy() not in (Qt.FocusPolicy.NoFocus, Qt.FocusPolicy.ClickFocus):
                                child.setFocus(Qt.FocusReason.OtherFocusReason)
                                return

                    # Fallback 4b: Nếu chỉ có ô ClickFocus có thể chỉnh sửa
                    for child in self.main_win.findChildren((QLineEdit, QTextEdit, QPlainTextEdit)):
                        if child.isVisible() and child.isEnabled() and not getattr(child, 'isReadOnly', lambda: False)():
                            if child.focusPolicy() != Qt.FocusPolicy.NoFocus:
                                child.setFocus(Qt.FocusReason.OtherFocusReason)
                                return

                    self.main_win.setFocus(Qt.FocusReason.OtherFocusReason)
                except Exception:
                    pass

        focus_mgr = ChildAppFocusManager(tool_window)
        app.installEventFilter(focus_mgr)
        QTimer.singleShot(100, focus_mgr.restore_focus)

        sys.exit(app.exec())
    except Exception as e:
        print(f"ERROR_RUN:{e}", flush=True)
        traceback.print_exc()
        sys.exit(2)



# =====================================================================
# MODULE: tientrinh/giamsattainguyen.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Giám sát tài nguyên hệ thống toàn diện (System Monitor Worker)
Chạy ngầm trên QThread độc lập (Zero Micro-Stutter):
- CPU, RAM, DISK (psutil)
- Dedicated GPU (dGPU NVIDIA / AMD): % Tải, Nhiệt độ (°C), VRAM (Dung lượng & %)
- Integrated GPU (iGPU Intel Iris Xe / AMD Radeon): % Tải 3D Engine qua PDH / DXGI
"""
import os
import sys
import time
import ctypes
from ctypes import wintypes
import psutil
from PyQt6.QtCore import QThread, pyqtSignal

# =============================================================================
# CẤU TRÚC DỮ LIỆU DXGI & PDH CHO WINDOWS
# =============================================================================
try:
    dxgi = ctypes.windll.dxgi
    pdh = ctypes.windll.pdh
except Exception:
    dxgi = None
    pdh = None

class LUID(ctypes.Structure):
    _fields_ = [('LowPart', wintypes.DWORD), ('HighPart', wintypes.LONG)]

class DXGI_ADAPTER_DESC(ctypes.Structure):
    _fields_ = [
        ('Description', wintypes.WCHAR * 128),
        ('VendorId', wintypes.UINT),
        ('DeviceId', wintypes.UINT),
        ('SubSysId', wintypes.UINT),
        ('Revision', wintypes.UINT),
        ('DedicatedVideoMemory', ctypes.c_size_t),
        ('DedicatedSystemMemory', ctypes.c_size_t),
        ('SharedSystemMemory', ctypes.c_size_t),
        ('AdapterLuid', LUID),
    ]

class GUID(ctypes.Structure):
    _fields_ = [
        ('Data1', wintypes.DWORD),
        ('Data2', wintypes.WORD),
        ('Data3', wintypes.WORD),
        ('Data4', ctypes.c_byte * 8)
    ]

IID_IDXGIFactory1 = GUID(
    0x770aae78, 0xf26f, 0x4dba,
    (ctypes.c_byte * 8)(0xa8, 0x29, 0x25, 0x3c, 0x83, 0xd1, 0xb3, 0x87)
)

class PDH_FMT_COUNTERVALUE_DOUBLE(ctypes.Structure):
    _fields_ = [('CStatus', wintypes.DWORD), ('dummy', wintypes.DWORD), ('doubleValue', ctypes.c_double)]

class PDH_FMT_COUNTERVALUE_ITEM(ctypes.Structure):
    # Dùng c_void_p thay vì LPCWSTR để ngăn ctypes tự động dereference con trỏ không an toàn,
    # chống triệt để lỗi Access Violation 0xc0000005 khi hệ thống tải nặng hoặc vùng nhớ PDH biến động.
    _fields_ = [('szName', ctypes.c_void_p), ('FmtValue', PDH_FMT_COUNTERVALUE_DOUBLE)]

class NVMLMemory(ctypes.Structure):
    _fields_ = [('total', ctypes.c_ulonglong), ('free', ctypes.c_ulonglong), ('used', ctypes.c_ulonglong)]

class NVMLUtilization(ctypes.Structure):
    _fields_ = [('gpu', ctypes.c_uint), ('memory', ctypes.c_uint)]


class SystemMonitorWorker(QThread):
    """
    Luồng chạy ngầm thu thập tài nguyên hệ thống cực nhanh (< 2ms):
    Phát tín hiệu stats_updated(dict) định kỳ tới giao diện chính.
    """
    stats_updated = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = True
        self.adapters = []
        self.dgpu = None
        self.igpu = None

        # Khởi tạo NVML (NVIDIA C API tốc độ cao)
        self.nvml = None
        self.nvml_handle = None
        self._init_nvml()

        # Nhận diện các card đồ họa (dGPU & iGPU) qua DirectX DXGI
        self._detect_gpu_adapters()

        # Khởi tạo Windows PDH query đo iGPU
        self.h_query = wintypes.HANDLE()
        self.h_counter = wintypes.HANDLE()
        self.pdh_ready = False
        self._pdh_slow_skip = 0
        self._nvml_cooldown = 0
        self._reinit_requested = False
        self._cached_disk_data = None
        self._disk_poll_counter = 0
        self._init_pdh()

    def _init_nvml(self):
        for p in [r'C:\Windows\System32\nvml.dll', r'C:\Program Files\NVIDIA Corporation\NVSMI\nvml.dll']:
            if os.path.exists(p):
                try:
                    lib = ctypes.CDLL(p)
                    if lib.nvmlInit_v2() == 0:
                        self.nvml = lib
                        h = ctypes.c_void_p()
                        if self.nvml.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(h)) == 0:
                            self.nvml_handle = h
                            break
                        try:
                            self.nvml.nvmlShutdown()
                        except Exception:
                            pass
                        self.nvml = None
                        self.nvml_handle = None
                except Exception:
                    self.nvml = None
                    self.nvml_handle = None

    def _reinit_nvml(self):
        """Khôi phục handle NVML sau khi card rời restart driver (tránh đóng băng VRAM = 0%)."""
        if self.nvml:
            try:
                self.nvml.nvmlShutdown()
            except Exception:
                pass
        self.nvml = None
        self.nvml_handle = None
        self._init_nvml()

    def _detect_gpu_adapters(self):
        if not dxgi:
            return
        try:
            pFactory = ctypes.c_void_p()
            if dxgi.CreateDXGIFactory1(ctypes.byref(IID_IDXGIFactory1), ctypes.byref(pFactory)) == 0:
                vtable = ctypes.cast(pFactory.value, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
                EnumAdapters1 = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p))(vtable[12])
                Release = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtable[2])

                i = 0
                while True:
                    pAdapter = ctypes.c_void_p()
                    if EnumAdapters1(pFactory, i, ctypes.byref(pAdapter)) != 0:
                        break
                    avtable = ctypes.cast(pAdapter.value, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
                    GetDesc1_fn = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(DXGI_ADAPTER_DESC))(avtable[10])
                    desc = DXGI_ADAPTER_DESC()
                    GetDesc1_fn(pAdapter, ctypes.byref(desc))

                    # Bỏ qua card ảo Microsoft Basic Render Driver
                    if desc.VendorId != 0x1414:
                        luid_str = f"0x{desc.AdapterLuid.HighPart:08x}_0x{desc.AdapterLuid.LowPart:08x}".lower()
                        is_nvidia = (desc.VendorId == 0x10DE)
                        is_intel = (desc.VendorId == 0x8086)
                        is_amd = (desc.VendorId == 0x1002)
                        # iGPU thường là Intel hoặc có VRAM chuyên dụng < 1.5GB
                        is_igpu = (is_intel and desc.DedicatedVideoMemory < 2 * 1024**3) or (desc.DedicatedVideoMemory < 1024**3 and not is_nvidia)
                        self.adapters.append({
                            'index': i,
                            'name': str(desc.Description).strip(),
                            'vendor_id': desc.VendorId,
                            'vram_total_gb': desc.DedicatedVideoMemory / (1024**3),
                            'luid': luid_str,
                            'is_igpu': is_igpu,
                            'is_nvidia': is_nvidia
                        })
                    ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(avtable[2])(pAdapter)
                    i += 1
                Release(pFactory)

            self.dgpu = next((a for a in self.adapters if not a['is_igpu']), None)
            self.igpu = next((a for a in self.adapters if a['is_igpu']), None)
        except Exception:
            pass

    def _init_pdh(self):
        if not pdh or not self.igpu:
            return
        try:
            if pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.h_query)) == 0:
                # Thu thập tất cả 3D engine utilization của GPU
                if pdh.PdhAddEnglishCounterW(self.h_query, r"\GPU Engine(*_engtype_3D)\Utilization Percentage", 0, ctypes.byref(self.h_counter)) == 0:
                    pdh.PdhCollectQueryData(self.h_query)
                    self.pdh_ready = True
        except Exception:
            pass

    def _reinit_pdh(self):
        """Khôi phục lại PDH query sau khi driver hiển thị / GPU vừa restart."""
        if self.pdh_ready and pdh and self.h_query:
            try:
                pdh.PdhCloseQuery(self.h_query)
            except Exception:
                pass
        self.h_query = wintypes.HANDLE()
        self.h_counter = wintypes.HANDLE()
        self.pdh_ready = False
        self._init_pdh()

    def request_reinit(self):
        """Đánh dấu yêu cầu làm mới handle NVML + PDH ở chu kỳ kế tiếp (khi màn hình/driver vừa đổi)."""
        self._reinit_requested = True

    def _read_gpu_metrics(self):
        gpu_pct = 0
        gpu_temp = 0
        vram_used_gb = 0.0
        vram_total_gb = self.dgpu['vram_total_gb'] if self.dgpu else 0.0
        vram_pct = 0
        gpu_name = self.dgpu['name'] if self.dgpu else "GPU"

        if self._reinit_requested:
            self._reinit_requested = False
            self._nvml_cooldown = 0
            self._pdh_slow_skip = 0
            self._reinit_nvml()
            self._reinit_pdh()

        # 1. dGPU qua NVML C API (có cooldown khi driver đang restart để không kẹt luồng)
        if self._nvml_cooldown > 0:
            self._nvml_cooldown -= 1
        else:
            if (not self.nvml or not self.nvml_handle) and self.dgpu and self.dgpu.get('is_nvidia'):
                self._init_nvml()

            nvml_ok = False
            for attempt in range(2):
                if not (self.nvml and self.nvml_handle):
                    break
                try:
                    util = NVMLUtilization()
                    rc_util = self.nvml.nvmlDeviceGetUtilizationRates(self.nvml_handle, ctypes.byref(util))
                    if rc_util == 0:
                        gpu_pct = int(util.gpu)

                    temp = ctypes.c_uint()
                    if self.nvml.nvmlDeviceGetTemperature(self.nvml_handle, 0, ctypes.byref(temp)) == 0:
                        gpu_temp = int(temp.value)

                    mem = NVMLMemory()
                    rc_mem = self.nvml.nvmlDeviceGetMemoryInfo(self.nvml_handle, ctypes.byref(mem))
                    if rc_mem == 0 and mem.total > 0:
                        vram_used_gb = mem.used / (1024**3)
                        vram_total_gb = mem.total / (1024**3)
                        vram_pct = int((vram_used_gb / vram_total_gb) * 100)
                        nvml_ok = True
                        break

                    # Handle NVML bị mất hiệu lực sau khi restart card rời -> tái khởi tạo lại
                    if attempt == 0:
                        self._reinit_nvml()
                        continue
                except Exception:
                    if attempt == 0:
                        self._reinit_nvml()
                        continue
                break

            if not nvml_ok and self.dgpu and self.dgpu.get('is_nvidia'):
                # Card rời đang trong quá trình restart PnP -> tạm nghỉ 2 chu kỳ (3s) tránh spam nvmlInit
                self._nvml_cooldown = 2

        # 2. iGPU qua Windows PDH (Đo an toàn chống triệt để crash Access Violation 0xc0000005)
        igpu_pct = 0
        igpu_name = self.igpu['name'] if self.igpu else "iGPU"
        if self.pdh_ready and self.igpu:
            if self._pdh_slow_skip > 0:
                self._pdh_slow_skip -= 1
            else:
                try:
                    t_pdh0 = time.perf_counter()
                    pdh.PdhCollectQueryData(self.h_query)
                    buf_size = wintypes.DWORD(0)
                    item_count = wintypes.DWORD(0)
                    pdh.PdhGetFormattedCounterArrayW(self.h_counter, 0x00000200, ctypes.byref(buf_size), ctypes.byref(item_count), None)
                    if buf_size.value > 0:
                        # Thêm đệm 4096 bytes để chống xung đột khi các engine GPU động xuất hiện/mất đi giữa 2 lệnh gọi
                        alloc_size = buf_size.value + 4096
                        alloc_buf_size = wintypes.DWORD(alloc_size)
                        buffer = (ctypes.c_byte * alloc_size)()
                        if pdh.PdhGetFormattedCounterArrayW(self.h_counter, 0x00000200, ctypes.byref(alloc_buf_size), ctypes.byref(item_count), buffer) == 0:
                            item_size = ctypes.sizeof(PDH_FMT_COUNTERVALUE_ITEM)
                            max_items = alloc_buf_size.value // item_size
                            valid_items = min(item_count.value, max_items)
                            buf_addr = ctypes.addressof(buffer)
                            buf_end = buf_addr + alloc_buf_size.value

                            items = ctypes.cast(buffer, ctypes.POINTER(PDH_FMT_COUNTERVALUE_ITEM))
                            target_luid = self.igpu['luid']
                            total_load = 0.0
                            for idx in range(valid_items):
                                try:
                                    ptr = items[idx].szName
                                    # Kiểm tra con trỏ nghiêm ngặt: khác NULL và nằm trọn trong buffer được cấp phát
                                    if not ptr or not (buf_addr <= ptr < buf_end):
                                        continue
                                    name = ctypes.wstring_at(ptr).lower()
                                    if target_luid in name:
                                        val = items[idx].FmtValue.doubleValue
                                        if 0.0 <= val <= 100.0:
                                            total_load += val
                                except Exception:
                                    continue
                            igpu_pct = min(100, int(total_load))
                    if (time.perf_counter() - t_pdh0) > 0.25:
                        self._pdh_slow_skip = 3
                except Exception:
                    pass

        return {
            'gpu_pct': gpu_pct,
            'gpu_temp': gpu_temp,
            'vram_used_gb': vram_used_gb,
            'vram_total_gb': vram_total_gb,
            'vram_pct': vram_pct,
            'gpu_name': gpu_name,
            'igpu_pct': igpu_pct,
            'igpu_name': igpu_name,
            'has_igpu': (self.igpu is not None)
        }

    def _read_disk_metrics(self):
        """Thu thập dung lượng của TẤT CẢ các ổ đĩa cố định trên máy (C:, D:, E:, ...)"""
        app_drive = os.path.splitdrive(BASE_DIR)[0].upper()
        if not app_drive.endswith('\\'):
            app_drive += '\\'

        drives = []
        total_used = 0
        total_size = 0
        total_free = 0

        try:
            partitions = psutil.disk_partitions(all=False)
            for p in partitions:
                if 'cdrom' in p.opts or not p.fstype:
                    continue
                try:
                    u = psutil.disk_usage(p.mountpoint)
                    used_gb = u.used / (1024**3)
                    total_gb = u.total / (1024**3)
                    free_gb = u.free / (1024**3)
                    pct = u.percent
                    is_app = p.mountpoint.upper().startswith(app_drive.upper())

                    drives.append({
                        'mount': p.mountpoint,
                        'device': p.device,
                        'fstype': p.fstype,
                        'used_gb': used_gb,
                        'total_gb': total_gb,
                        'free_gb': free_gb,
                        'percent': pct,
                        'is_app': is_app
                    })
                    total_used += u.used
                    total_size += u.total
                    total_free += u.free
                except Exception:
                    pass
        except Exception:
            pass

        if not drives:
            try:
                disk = psutil.disk_usage(app_drive)
                used_gb = disk.used / (1024**3)
                total_gb = disk.total / (1024**3)
                free_gb = disk.free / (1024**3)
                pct = disk.percent
                drives.append({
                    'mount': app_drive,
                    'device': app_drive,
                    'fstype': 'NTFS',
                    'used_gb': used_gb,
                    'total_gb': total_gb,
                    'free_gb': free_gb,
                    'percent': pct,
                    'is_app': True
                })
                total_used = disk.used
                total_size = disk.total
                total_free = disk.free
            except Exception:
                total_used, total_size, total_free = 0, 1024**3, 1024**3

        total_used_gb = total_used / (1024**3)
        total_size_gb = total_size / (1024**3)
        total_free_gb = total_free / (1024**3)
        total_pct = (total_used / total_size * 100) if total_size > 0 else 0.0

        return {
            'disk_used': total_used_gb,
            'disk_total': total_size_gb,
            'disk_free': total_free_gb,
            'disk_pct': total_pct,
            'disk_drives': drives
        }

    def run(self):
        # Lần đọc cpu đầu tiên
        try:
            psutil.cpu_percent()
        except Exception:
            pass

        while self._running:
            try:
                # 1. CPU
                cpu = psutil.cpu_percent()

                # 2. RAM
                ram = psutil.virtual_memory()
                ram_used = ram.used / (1024**3)
                ram_total = ram.total / (1024**3)
                ram_pct = ram.percent

                # 3. DISK (Cache mỗi 6 giây / 4 chu kỳ để tránh nghẽn I/O khi đang ghi file hàng loạt)
                if self._cached_disk_data is None or self._disk_poll_counter >= 4:
                    self._cached_disk_data = self._read_disk_metrics()
                    self._disk_poll_counter = 0
                else:
                    self._disk_poll_counter += 1
                disk_data = self._cached_disk_data

                # 4. GPU, iGPU, VRAM, Nhiệt độ
                gpu_data = self._read_gpu_metrics()

                data = {
                    'cpu': cpu,
                    'ram_used': ram_used,
                    'ram_total': ram_total,
                    'ram_pct': ram_pct,
                    'disk_used': disk_data['disk_used'],
                    'disk_total': disk_data['disk_total'],
                    'disk_free': disk_data.get('disk_free', 0.0),
                    'disk_pct': disk_data['disk_pct'],
                    'disk_drives': disk_data.get('disk_drives', []),
                    'gpu_pct': gpu_data['gpu_pct'],
                    'gpu_temp': gpu_data['gpu_temp'],
                    'vram_used_gb': gpu_data['vram_used_gb'],
                    'vram_total_gb': gpu_data['vram_total_gb'],
                    'vram_pct': gpu_data['vram_pct'],
                    'gpu_name': gpu_data['gpu_name'],
                    'igpu_pct': gpu_data['igpu_pct'],
                    'igpu_name': gpu_data['igpu_name'],
                    'has_igpu': gpu_data['has_igpu']
                }

                if self._running:
                    self.stats_updated.emit(data)
            except Exception:
                pass

            # Nghỉ 1.5 giây (chia nhỏ 15 x 100ms)
            for _ in range(15):
                if not self._running:
                    break
                self.msleep(100)

    def stop(self):
        self._running = False
        # Chờ luồng worker dừng an toàn trước khi đóng handle PDH / NVML,
        # ngăn chặn triệt để race condition gây Access Violation giữa luồng chính và luồng giám sát
        self.wait(500)
        if self.isRunning():
            self.terminate()
            self.wait(100)
        if self.pdh_ready and pdh:
            try:
                pdh.PdhCloseQuery(self.h_query)
            except Exception:
                pass
        if self.nvml:
            try:
                self.nvml.nvmlShutdown()
            except Exception:
                pass


# =====================================================================
# MODULE: giaodien/bolocsukien.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Bộ lọc sự kiện giao diện (Event Filters)
Xử lý hiển thị ToolTip khi thu gọn Sidebar và chuyển giao Focus bàn phím an toàn.
"""
from PyQt6.QtWidgets import QToolTip
from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtGui import QCursor


class ToolTipFilter(QObject):
    """Hiển thị Tooltip khi Sidebar bị thu gọn"""
    def __init__(self, tooltip_text, parent=None):
        super().__init__(parent)
        self.tooltip_text = tooltip_text
        self.parent_widget = parent
        if parent:
            parent.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Enter:
            if getattr(obj.window(), 'is_expanded', True) is False:
                QToolTip.showText(QCursor.pos(), self.tooltip_text, obj)
        elif event.type() == QEvent.Type.Leave:
            QToolTip.hideText()
        return super().eventFilter(obj, event)


class ChildMouseFocusFilter(QObject):
    """
    Bộ lọc sự kiện an toàn cho Tab Container.
    Khi người dùng click chuột (MouseButtonPress) vào vùng container của tab con,
    đảm bảo Win32 focus và bàn phím được chuyển giao ngay lập tức một cách Idempotent.
    Tuyệt đối không can thiệp MouseButtonRelease để loại bỏ 100% hiện tượng chớp giật (Zero-flicker).
    """
    def __init__(self, tab_container=None, parent=None):
        super().__init__(parent)
        self.tab_container = tab_container

    def eventFilter(self, obj, event):
        try:
            if event.type() == QEvent.Type.MouseButtonPress:
                if self.tab_container and hasattr(self.tab_container, 'activate_tab_focus'):
                    has_focus_fn = getattr(self.tab_container, 'has_child_focus', None)
                    if not (callable(has_focus_fn) and has_focus_fn()):
                        self.tab_container.activate_tab_focus()
        except Exception:
            pass
        return super().eventFilter(obj, event)




# =====================================================================
# MODULE: tientrinh/tabdoclap.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Khung chứa Tab Độc Lập (Isolated Tab Container)
Quản lý vòng đời tiến trình con của từng Tab qua QProcess, nhúng HWND bằng QWindow,
và điều phối giao tiếp IPC bất đồng bộ (Zero-blocking & Zero-flicker).
"""
import os
import sys
import ctypes
from ctypes import wintypes

try:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.GetFocus.argtypes = []
    user32.GetFocus.restype = wintypes.HWND
    user32.SetFocus.argtypes = [wintypes.HWND]
    user32.SetFocus.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
    user32.AttachThreadInput.restype = wintypes.BOOL
    user32.IsWindow.argtypes = [wintypes.HWND]
    user32.IsWindow.restype = wintypes.BOOL
    kernel32.GetCurrentThreadId.argtypes = []
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD
except Exception:
    user32 = None
    kernel32 = None
import threading
import urllib.request
import json
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QStackedLayout, QFrame, QProgressBar
)
from PyQt6.QtCore import Qt, QTimer, QProcess, QProcessEnvironment
from PyQt6.QtGui import QFont, QWindow
try:
    from PyQt6 import sip
except ImportError:
    import sip



class IsolatedTabContainer(QWidget):
    """
    Vỏ bọc tiến trình độc lập cho từng Tab trong Launcher.
    - Chạy công cụ con trong một QProcess riêng biệt (Khóa GIL riêng, RAM/VRAM riêng).
    - Nhúng cửa sổ bằng QWindow.fromWinId + QWidget.createWindowContainer.
    - Tự động bắt sự cố nếu tiến trình con văng và cho phép Khởi động lại tab ngay lập tức.
    - Khởi tạo & Dọn dẹp bất đồng bộ (Async Zero-Blocking) giúp chuyển và đóng tab cực mượt.
    """
    def __init__(self, tab_id, title, module_name, class_name, is_heavy=False, on_close_callback=None, parent_launcher=None):
        super().__init__()
        self.tab_id = tab_id
        self.title = title
        self.module_name = module_name
        self.class_name = class_name
        self.is_heavy = is_heavy
        self.on_close_callback = on_close_callback
        self.parent_launcher = parent_launcher

        self.process = None
        self.container_widget = None
        self.child_hwnd = None
        self._attached_child_thread = None
        self._init_focus_timer = None
        self._mouse_filter = None
        self.is_closing = False
        self.is_switching = False

        # Bộ đệm luồng I/O chống vỡ gói tin IPC
        self._stdout_buf = ""
        self._stderr_buf = ""
        self._pending_ipc_lines = []
        self._close_req_counter = 0
        self._pending_close_req = None

        self.main_layout = QStackedLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)

        # 1. Widget Loading
        self.loading_widget = self._create_loading_widget()
        self.main_layout.addWidget(self.loading_widget)

        # 2. Widget Host chứa cửa sổ nhúng
        self.host_widget = QWidget()
        self.host_layout = QVBoxLayout(self.host_widget)
        self.host_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.addWidget(self.host_widget)

        # 3. Widget Báo cáo sự cố khi tab văng
        self.crash_widget = self._create_crash_widget()
        self.main_layout.addWidget(self.crash_widget)

        # Khởi động tiến trình con bất đồng bộ
        self.start_process()

    def _create_loading_widget(self):
        w = QWidget()
        w.setObjectName("LoadingContainer")
        root_layout = QVBoxLayout(w)
        root_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root_layout.setContentsMargins(20, 20, 20, 20)

        # Card trung tâm hiện đại, thanh thoát
        self.loading_card = QFrame()
        self.loading_card.setObjectName("LoadingCard")
        self.loading_card.setFixedWidth(440)
        card_layout = QVBoxLayout(self.loading_card)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.setContentsMargins(36, 32, 36, 32)
        card_layout.setSpacing(14)

        lbl_icon = QLabel("🚀" if self.is_heavy else "⚡")
        lbl_icon.setFont(QFont("Segoe UI Emoji", 38))
        lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(lbl_icon)

        self.lbl_loading_title = QLabel(f"Đang khởi tạo {self.title}...")
        self.lbl_loading_title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        self.lbl_loading_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.lbl_loading_title)

        self.lbl_loading_sub = QLabel("Tiến trình độc lập (Process Isolation) — Chống lag & chống văng hệ thống")
        self.lbl_loading_sub.setFont(QFont("Segoe UI", 9))
        self.lbl_loading_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_loading_sub.setWordWrap(True)
        card_layout.addWidget(self.lbl_loading_sub)

        # Thanh tiến trình mượt mà (Indeterminate Loading Bar)
        self.loading_bar = QProgressBar()
        self.loading_bar.setFixedHeight(4)
        self.loading_bar.setTextVisible(False)
        self.loading_bar.setRange(0, 0)
        card_layout.addWidget(self.loading_bar)

        root_layout.addWidget(self.loading_card)
        self._apply_theme_to_loading()
        return w

    def _apply_theme_to_loading(self, theme_name=None):
        """Cập nhật giao diện màn hình tải/sự cố theo đúng theme hiện hành (Sáng/Tối)"""
        if not theme_name:
            if self.parent_launcher and hasattr(self.parent_launcher, 'current_theme'):
                theme_name = self.parent_launcher.current_theme
            else:
                theme_name = get_current_theme()
        t = get_tokens(theme_name)

        if hasattr(self, 'loading_widget') and self.loading_widget:
            self.loading_widget.setStyleSheet(f"QWidget#LoadingContainer {{ background-color: {t['bg_app']}; }}")
        if hasattr(self, 'loading_card') and self.loading_card:
            self.loading_card.setStyleSheet(f"""
                QFrame#LoadingCard {{
                    background-color: {t['bg_card']};
                    border: 1px solid {t['border']};
                    border-radius: 12px;
                }}
            """)
        if hasattr(self, 'lbl_loading_title') and self.lbl_loading_title:
            self.lbl_loading_title.setStyleSheet(f"color: {t['text_primary']};")
        if hasattr(self, 'lbl_loading_sub') and self.lbl_loading_sub:
            self.lbl_loading_sub.setStyleSheet(f"color: {t['text_secondary']};")
        if hasattr(self, 'loading_bar') and self.loading_bar:
            self.loading_bar.setStyleSheet(f"""
                QProgressBar {{
                    border: none;
                    background-color: {t['bg_input']};
                    border-radius: 2px;
                }}
                QProgressBar::chunk {{
                    background-color: {t['accent']};
                    border-radius: 2px;
                }}
            """)

        # Cập nhật crash widget nếu tồn tại
        if hasattr(self, 'crash_widget') and self.crash_widget:
            self.crash_widget.setStyleSheet(f"QWidget#CrashContainer {{ background-color: {t['bg_app']}; }}")
        if hasattr(self, 'crash_card') and self.crash_card:
            self.crash_card.setStyleSheet(f"""
                QFrame#CrashCard {{
                    background-color: {t['bg_card']};
                    border: 1px solid {t['danger']};
                    border-radius: 12px;
                }}
            """)
        if hasattr(self, 'lbl_crash_desc') and self.lbl_crash_desc:
            self.lbl_crash_desc.setStyleSheet(f"color: {t['text_secondary']}; line-height: 150%;")

    def _create_crash_widget(self):
        w = QWidget()
        w.setObjectName("CrashContainer")
        root_layout = QVBoxLayout(w)
        root_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root_layout.setContentsMargins(20, 20, 20, 20)

        self.crash_card = QFrame()
        self.crash_card.setObjectName("CrashCard")
        self.crash_card.setFixedWidth(480)
        card_layout = QVBoxLayout(self.crash_card)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.setContentsMargins(36, 32, 36, 32)
        card_layout.setSpacing(16)

        lbl_icon = QLabel("⚠️")
        lbl_icon.setFont(QFont("Segoe UI Emoji", 42))
        lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(lbl_icon)

        self.lbl_crash_title = QLabel(f"Công cụ {self.title} đã gặp sự cố!")
        self.lbl_crash_title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self.lbl_crash_title.setStyleSheet("color: #ef4444;")
        self.lbl_crash_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.lbl_crash_title)

        self.lbl_crash_desc = QLabel(
            "Tiến trình con này đã dừng lại.\n"
            "Nhờ cơ chế bọc riêng (Process Isolation), AudioYT Launcher và các Tab khác\n"
            "vẫn HOẠT ĐỘNG AN TOÀN 100%, không bị ảnh hưởng hay văng dây chuyền!"
        )
        self.lbl_crash_desc.setFont(QFont("Segoe UI", 10))
        self.lbl_crash_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.lbl_crash_desc)

        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_layout.setSpacing(15)

        btn_restart = QPushButton("🔄 KHỞI ĐỘNG LẠI TAB")
        btn_restart.setObjectName("accent")
        btn_restart.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_restart.clicked.connect(self.start_process)
        btn_layout.addWidget(btn_restart)

        if self.on_close_callback:
            btn_close = QPushButton("✕ ĐÓNG TAB")
            btn_close.setObjectName("danger")
            btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_close.clicked.connect(self.on_close_callback)
            btn_layout.addWidget(btn_close)

        card_layout.addLayout(btn_layout)
        root_layout.addWidget(self.crash_card)
        self._apply_theme_to_loading()
        return w

    def start_process(self):
        """Khởi động tiến trình con hoàn toàn bất đồng bộ (Zero-blocking)"""
        self.close_process()
        self.is_closing = False
        self._stdout_buf = ""
        self._stderr_buf = ""

        self.lbl_loading_title.setText(f"Đang khởi tạo {self.title}...")
        self.main_layout.setCurrentWidget(self.loading_widget)

        self.process = QProcess(self)

        # Đảm bảo môi trường unbuffered và utf-8 để mọi log hiển thị ngay lập tức lên Terminal
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONUNBUFFERED", "1")
        env.insert("PYTHONIOENCODING", "utf-8")
        env.insert("PYTHONUTF8", "1")
        env.insert("QT_LOGGING_RULES", "qt.text.font.db=false;qt.text.font.db.warning=false;*.debug=false")
        
        # Truyền Theme & Hồ sơ phần cứng tĩnh từ Launcher xuống tiến trình con
        startup_theme = "dark"
        try:
            pass
            startup_theme = get_current_theme()
            env.insert("AUDIOYT_THEME", startup_theme)
        except Exception:
            pass
        for hw_key in ("AUDIOYT_HW_PROFILE", "AUDIOYT_DEFAULT_ENCODER"):
            hw_val = os.environ.get(hw_key)
            if hw_val:
                env.insert(hw_key, hw_val)

        self.process.setProcessEnvironment(env)

        self.process.readyReadStandardOutput.connect(self._on_stdout)
        self.process.readyReadStandardError.connect(self._on_stderr)
        self.process.started.connect(self._on_started)
        self.process.finished.connect(self._on_finished)
        self.process.errorOccurred.connect(self._on_process_error)

        # Chạy điểm khởi chạy hệ thống AudioYT.py với cờ --host-tool
        entry_script = os.path.join(BASE_DIR, "AudioYT.py")

        args = ["-u", entry_script, "--host-tool", "--module", self.module_name, "--cls", self.class_name, "--theme", startup_theme]
        if self.is_heavy:
            args.append("--low-priority")

        # Khởi chạy non-blocking, GUI phản hồi tức thì 100%
        self.process.start(sys.executable, args)

    def _on_started(self):
        if self.process:
            print(f"🚀 [KHỞI CHẠY] Tab [{self.title}] (PID: {self.process.processId()})", flush=True)

    def _on_process_error(self, error):
        if not self.is_closing:
            print(f"⚠️ [{self.title}] Lỗi tiến trình QProcess: {error}", flush=True)

    def _on_stdout(self):
        if not self.process:
            return
        try:
            raw = self.process.readAllStandardOutput().data().decode("utf-8", errors="replace")
        except Exception:
            return

        self._stdout_buf += raw
        if "\n" not in self._stdout_buf:
            return

        lines = self._stdout_buf.split("\n")
        self._stdout_buf = lines.pop()  # Giữ lại mẩu dòng chưa hoàn chỉnh

        # Giới hạn xử lý tối đa 50 dòng mỗi chu kỳ để tránh nghẽn Main UI Thread khi log dội về quá nhanh
        if len(lines) > 50:
            important = [l for l in lines if l.strip().startswith(("TOOL_HWND:", "CMD_SWITCH_TOOL:", "CMD_OPEN_STV_URL:", "CLOSE_OK:", "CLOSE_BUSY:", "ERROR_"))]
            lines = lines[-20:] + important

        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("CLOSE_OK:"):
                req_id = line.split(":", 1)[1].strip()
                self._resolve_close_request(req_id, can_close=True)
            elif line.startswith("CLOSE_BUSY:"):
                parts = line.split(":", 2)
                req_id = parts[1].strip() if len(parts) > 1 else ""
                payload = {}
                if len(parts) > 2:
                    try:
                        payload = json.loads(parts[2])
                    except Exception:
                        payload = {"message": parts[2]}
                self._resolve_close_request(req_id, can_close=False, payload=payload)
            elif line.startswith("TOOL_HWND:"):
                try:
                    hwnd = int(line.split(":")[1])
                    self._embed_window(hwnd)
                except Exception as e:
                    print(f"⚠️ [{self.title}] Lỗi chuyển đổi cửa sổ: {e}")
            elif line.startswith("CMD_SWITCH_TOOL:"):
                target_app = line.split(":", 1)[1].strip()
                self._handle_switch_tool(target_app)
            elif line.startswith("CMD_OPEN_STV_URL:"):
                try:
                    import json as _json
                    payload = _json.loads(line.split(":", 1)[1])
                    if self.parent_launcher and hasattr(self.parent_launcher, "open_or_reuse_stv_tab"):
                        self.parent_launcher.open_or_reuse_stv_tab(
                            payload.get("url", ""), payload.get("title", "")
                        )
                except Exception:
                    pass
            elif line.startswith("CMD_OPEN_TOOL_SEARCH:"):
                try:
                    import json as _json
                    payload = _json.loads(line.split(":", 1)[1])
                    if self.parent_launcher and hasattr(self.parent_launcher, "open_tool_with_search"):
                        self.parent_launcher.open_tool_with_search(
                            payload.get("tab_id", ""),
                            payload.get("title", ""),
                            payload.get("app_class_name", ""),
                            payload.get("search_text", ""),
                        )
                except Exception:
                    pass
            elif line.startswith("ERROR_"):
                print(f"❌ [{self.title}] Lỗi: {line[6:]}")
            elif "Da dat Priority = BELOW_NORMAL" in line or "[TỐI ƯU]" in line:
                print(f"⚡ [TỐI ƯU] Tab [{self.title}] đã bật chế độ ưu tiên thấp (chống giật lag khi render).")
            elif any(line.startswith(c) for c in BOX_DRAWING_CHARS):
                print(line)
            else:
                # Ẩn các log lặp lại từng chương để Terminal gọn gàng
                if any(k in line for k in SKIP_CHAPTER_KEYWORDS):
                    continue
                print(f"[{self.title}] {line}")

    def _handle_switch_tool(self, target_app):
        self.is_switching = True
        target_name = "Sáng Tác Việt" if target_app == "SangTacVietApp" else "Cào Truyện Chung"
        print(f"🔄 [{self.title}] Đang chuyển đổi sang Tool {target_name}...", flush=True)

        if target_app == "SangTacVietApp":
            self.module_name = "toolcaotruyenSTV"
            self.class_name = "TruyenScraperApp"
            self.is_heavy = False
            if "STV" not in self.title:
                self.title = self.title.replace("Cào Truyện", "Cào Truyện STV")
        elif target_app == "TruyenScraperApp":
            self.module_name = "toolcaotruyen"
            self.class_name = "TruyenScraperApp"
            self.is_heavy = False
            self.title = self.title.replace("Cào Truyện STV", "Cào Truyện")

        if self.parent_launcher and hasattr(self.parent_launcher, 'tabs'):
            idx = self.parent_launcher.tabs.indexOf(self)
            if idx != -1:
                self.parent_launcher.tabs.setTabText(idx, self.title)

        self.lbl_loading_title.setText(f"Đang chuyển sang {self.title}...")
        self.main_layout.setCurrentWidget(self.loading_widget)

    def _on_stderr(self):
        if not self.process:
            return
        try:
            raw = self.process.readAllStandardError().data().decode("utf-8", errors="replace")
        except Exception:
            return

        self._stderr_buf += raw
        if "\n" not in self._stderr_buf:
            return

        lines = self._stderr_buf.split("\n")
        self._stderr_buf = lines.pop()

        if len(lines) > 30:
            lines = lines[-20:]

        for line in lines:
            line = line.strip()
            if not line:
                continue
            if any(k in line for k in IGNORE_STDERR_KEYWORDS):
                continue
            print(f"⚠️ [{self.title}] {line}")

    def _embed_window(self, hwnd):
        if self.is_closing:
            return

        self.child_hwnd = hwnd
        if self.container_widget:
            self.host_layout.removeWidget(self.container_widget)
            self.container_widget.deleteLater()
            self.container_widget = None

        self.child_qwindow = QWindow.fromWinId(hwnd)
        self.container_widget = QWidget.createWindowContainer(self.child_qwindow, self.host_widget)
        self.container_widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._mouse_filter = ChildMouseFocusFilter(self, self.container_widget)
        self.container_widget.installEventFilter(self._mouse_filter)
        self.host_layout.addWidget(self.container_widget)

        self.main_layout.setCurrentWidget(self.host_widget)

        # Kích hoạt bàn phím một lần khi vừa nạp xong tab và sau khi layout hoàn tất
        self.activate_tab_focus()
        def safe_initial_focus(w_self=self):
            try:
                if not sip.isdeleted(w_self) and not getattr(w_self, 'is_closing', False):
                    w_self.activate_tab_focus()
            except Exception:
                pass
        self._init_focus_timer = QTimer(self.host_widget)
        self._init_focus_timer.setSingleShot(True)
        self._init_focus_timer.timeout.connect(safe_initial_focus)
        self._init_focus_timer.start(120)
        print(f"✅ [{self.title}] Giao diện đã sẵn sàng hoạt động.", flush=True)
        for pending_line in getattr(self, "_pending_ipc_lines", []):
            self.send_ipc_line(pending_line)
        self._pending_ipc_lines = []

    def send_ipc_line(self, line: str):
        """Gửi một dòng lệnh IPC tới tiến trình con (hoặc xếp hàng đợi nếu chưa sẵn sàng)."""
        if self.child_hwnd and self.process and self.process.state() != self.process.ProcessState.NotRunning:
            try:
                self.process.write((line + "\n").encode("utf-8"))
                return
            except Exception:
                pass
        self._pending_ipc_lines.append(line)

    def attach_input_queue(self):
        """
        Gắn Dynamic Scoped Win32 Input Queue giữa GUI thread của Launcher và tiến trình con.
        Chỉ gắn cho duy nhất Tab đang active để chia sẻ trạng thái bàn phím/focus Win32,
        tránh bị Windows thu hồi Focus khi nhúng cửa sổ WS_CHILD.
        """
        if getattr(self, 'is_closing', False) or not self.child_hwnd:
            return
        try:
            if not user32 or not kernel32:
                return
            child_h = int(self.child_hwnd)
            parent_tid = kernel32.GetCurrentThreadId()
            child_tid = user32.GetWindowThreadProcessId(child_h, None)
            if child_tid and child_tid != parent_tid:
                if self._attached_child_thread != child_tid:
                    if self._attached_child_thread:
                        user32.AttachThreadInput(self._attached_child_thread, parent_tid, False)
                    res = user32.AttachThreadInput(child_tid, parent_tid, True)
                    if res:
                        self._attached_child_thread = child_tid
        except Exception:
            pass

    def detach_input_queue(self):
        """
        Ngắt kết nối Win32 Input Queue khi chuyển tab khác, quay về Dashboard hoặc đóng tab.
        Ngăn chặn hoàn toàn hiện tượng lag/đơ Sidebar khi tab nền chạy tác vụ nặng.
        """
        if self._attached_child_thread:
            try:
                if user32 and kernel32:
                    parent_tid = kernel32.GetCurrentThreadId()
                    user32.AttachThreadInput(self._attached_child_thread, parent_tid, False)
            except Exception:
                pass
            finally:
                self._attached_child_thread = None

    def has_child_focus(self) -> bool:
        """Kiểm tra Win32 focus hiện tại đã thuộc về thread của cửa sổ con hay chưa"""
        if not getattr(self, 'child_hwnd', None) or not user32:
            return False
        try:
            child_h = int(self.child_hwnd)
            if not user32.IsWindow(child_h):
                return False
            cur_focus = user32.GetFocus()
            if not cur_focus:
                return False
            if cur_focus == child_h:
                return True
            child_tid = user32.GetWindowThreadProcessId(child_h, None)
            cur_tid = user32.GetWindowThreadProcessId(cur_focus, None)
            return bool(child_tid and cur_tid == child_tid)
        except Exception:
            return False

    def activate_tab_focus(self):
        """
        Kích hoạt bàn phím vào Tab con (Zero-blocking & Zero-flicker):
        1. Gắn Dynamic Scoped Win32 Input Queue
        2. Chuyển giao Win32 OS Focus một cách Idempotent (chỉ gọi khi Win32 Focus chưa thuộc về child thread / child_hwnd)
        3. Đưa focus của Container vào cửa sổ con
        4. Yêu cầu QWindow nhận active
        5. Gửi lệnh IPC CMD_FOCUS qua stdin để tiến trình con khôi phục bàn phím và con trỏ
        """
        try:
            if sip.isdeleted(self):
                return
        except Exception:
            pass

        if getattr(self, 'is_closing', False):
            return

        # Nếu tiến trình con đã giữ Win32 focus và QWindow đã active thì không ép kích hoạt lại
        already_focused = self.has_child_focus()
        if already_focused and getattr(self, 'child_qwindow', None):
            try:
                if not sip.isdeleted(self.child_qwindow) and self.child_qwindow.isActive():
                    return
            except Exception:
                pass

        # 1. Chuyển giao Win32 OS Focus an toàn (chỉ gắn AttachThreadInput tạm thời trong khoảnh khắc SetFocus rồi nhả ngay)
        # Tuyệt đối không giữ AttachThreadInput dai dẳng vì sẽ làm GUI Launcher bị đơ dây chuyền khi tool con bận.
        if getattr(self, 'child_hwnd', None) and user32 and not already_focused:
            try:
                child_h = int(self.child_hwnd)
                if user32.IsWindow(child_h):
                    self.attach_input_queue()
                    try:
                        user32.SetFocus(child_h)
                    finally:
                        self.detach_input_queue()
            except Exception:
                self.detach_input_queue()

        # 2. Kích hoạt Qt Container Widget
        if self.container_widget:
            try:
                if not sip.isdeleted(self.container_widget):
                    self.container_widget.setFocus(Qt.FocusReason.MouseFocusReason)
            except Exception:
                pass

        # 3. Yêu cầu QWindow nhận active
        if hasattr(self, 'child_qwindow') and self.child_qwindow:
            try:
                if not sip.isdeleted(self.child_qwindow):
                    self.child_qwindow.requestActivate()
            except Exception:
                pass

        # 4. Gửi lệnh IPC CMD_FOCUS bất đồng bộ qua stdin (không gọi waitForBytesWritten để tránh block GUI thread)
        if self.process:
            try:
                if not sip.isdeleted(self.process) and self.process.state() == QProcess.ProcessState.Running:
                    self.process.write(b"CMD_FOCUS\n")
            except Exception:
                pass

    def send_theme(self, theme_name: str):
        """Cập nhật giao diện khung chờ (loading widget); tiến trình con giữ nguyên theme cố định theo phiên."""
        self._apply_theme_to_loading(theme_name)
        # Lưu ý: Không gửi lệnh đổi theme ngang tới tiến trình con để bảo toàn giao diện ổn định và chống lỗi màu.

    def _activate_child_focus(self):
        """Alias tương thích ngược"""
        self.activate_tab_focus()

    def _on_finished(self, exit_code, exit_status):
        self.detach_input_queue()
        if self.is_closing:
            return

        # Tháo dỡ an toàn container widget và tách foreign window (không gọi destroy() trên foreign HWND để tránh deadlock Win32)
        if self.container_widget is not None:
            try:
                self.container_widget.clearFocus()
                if hasattr(self, '_mouse_filter') and self._mouse_filter is not None:
                    self.container_widget.removeEventFilter(self._mouse_filter)
                self.host_layout.removeWidget(self.container_widget)
                self.container_widget.hide()
                self.container_widget.setParent(None)
                self.container_widget.deleteLater()
            except Exception:
                pass
            self.container_widget = None

        if hasattr(self, 'child_qwindow') and self.child_qwindow is not None:
            try:
                self.child_qwindow.setParent(None)
            except Exception:
                pass
            self.child_qwindow = None

        self.child_hwnd = None

        # Dọn dẹp tiến trình cũ an toàn
        if self.process is not None:
            old_p = self.process
            self.process = None
            for sig in [old_p.readyReadStandardOutput, old_p.readyReadStandardError, old_p.started, old_p.finished, old_p.errorOccurred]:
                try:
                    sig.disconnect()
                except Exception:
                    pass
            try:
                if not sip.isdeleted(old_p):
                    old_p.deleteLater()
            except Exception:
                pass

        if self.is_switching:
            print(f"🔄 [{self.title}] Công cụ cũ đã thoát êm ái. Đang nạp công cụ mới...", flush=True)
            self.is_switching = False
            QTimer.singleShot(60, self.start_process)
            return

        if exit_code == 0 and exit_status == QProcess.ExitStatus.NormalExit:
            print(f"ℹ️ [{self.title}] Đã dừng hoạt động an toàn.", flush=True)
            self.lbl_crash_title.setText(f"Công cụ {self.title} đã đóng.")
            self.lbl_crash_title.setStyleSheet("color: #7289DA;")
        else:
            print(f"⚠️ [SỰ CỐ] Công cụ {self.title} dừng đột ngột (Mã lỗi: {exit_code}).", flush=True)
            self.lbl_crash_title.setText(f"Công cụ {self.title} đã gặp sự cố! (Mã lỗi: {exit_code})")
            self.lbl_crash_title.setStyleSheet("color: #ED4245;")
        self.main_layout.setCurrentWidget(self.crash_widget)

    def request_close(self, callback, timeout_ms: int = 1800):
        """
        Hỏi tiến trình con trước khi đóng tab:
        - Nếu tiến trình đã dừng hoặc đang đóng -> cho phép đóng ngay.
        - Nếu đang chờ phản hồi của một lần bấm trước -> bỏ qua tránh spam.
        - Nếu tiến trình đang chạy -> gửi CMD_CAN_CLOSE:<req_id> và chờ CLOSE_OK / CLOSE_BUSY.
        """
        if self.is_closing or not self.process or self.process.state() == QProcess.ProcessState.NotRunning:
            callback(True, None, False)
            return

        if self._pending_close_req is not None:
            return

        self._close_req_counter += 1
        req_id = str(self._close_req_counter)

        timeout_timer = QTimer(self)
        timeout_timer.setSingleShot(True)
        timeout_timer.timeout.connect(lambda rid=req_id: self._resolve_close_request(rid, can_close=False, payload=None, timed_out=True))
        self._pending_close_req = (req_id, callback, timeout_timer)
        timeout_timer.start(timeout_ms)

        try:
            self.process.write(f"CMD_CAN_CLOSE:{req_id}\n".encode("utf-8"))
        except Exception:
            self._resolve_close_request(req_id, can_close=True)

    def _resolve_close_request(self, req_id: str, can_close: bool, payload=None, timed_out: bool = False):
        pending = self._pending_close_req
        if not pending:
            return
        expected_id, callback, timeout_timer = pending
        if req_id and expected_id != req_id:
            return

        self._pending_close_req = None
        try:
            if timeout_timer and not sip.isdeleted(timeout_timer):
                timeout_timer.stop()
                timeout_timer.deleteLater()
        except Exception:
            pass

        try:
            callback(can_close, payload, timed_out)
        except Exception:
            pass

    def close_process(self):
        """
        Đóng tiến trình con bất đồng bộ (Async Graceful Termination).
        Hoàn toàn không chặn UI (Zero-blocking GUI), đóng tab tức thì 0ms.
        Tháo dỡ an toàn QWindowContainer trước để chống lỗi Access Violation Win32,
        và tách biệt QProcess khỏi widget (setParent(None)) với bộ đệm theo dõi
        đảm bảo QProcess không bao giờ bị hủy khi còn đang chạy.
        """
        self.is_closing = True
        self.child_hwnd = None
        if self._pending_close_req is not None:
            _, _, t_timer = self._pending_close_req
            self._pending_close_req = None
            try:
                if t_timer and not sip.isdeleted(t_timer):
                    t_timer.stop()
                    t_timer.deleteLater()
            except Exception:
                pass

        self.detach_input_queue()

        if hasattr(self, '_init_focus_timer') and self._init_focus_timer is not None:
            try:
                self._init_focus_timer.stop()
            except Exception:
                pass
            self._init_focus_timer = None

        if self.container_widget is not None:
            try:
                self.container_widget.clearFocus()
                if hasattr(self, '_mouse_filter') and self._mouse_filter is not None:
                    self.container_widget.removeEventFilter(self._mouse_filter)
                self._mouse_filter = None
            except Exception:
                pass

        # 1. Tháo dỡ hoàn toàn container cửa sổ ngoại vi trước khi process dừng (chống lỗi focusObjectChanged / Win32 deadlock)
        if self.container_widget is not None:
            try:
                self.host_layout.removeWidget(self.container_widget)
                self.container_widget.hide()
                self.container_widget.setParent(None)
                self.container_widget.deleteLater()
            except Exception:
                pass
            self.container_widget = None

        if hasattr(self, 'child_qwindow') and self.child_qwindow is not None:
            try:
                if not sip.isdeleted(self.child_qwindow):
                    self.child_qwindow.setParent(None)
                    self.child_qwindow.deleteLater()
            except Exception:
                pass
            self.child_qwindow = None

        # 2. Xử lý đóng an toàn QProcess
        if self.process is not None:
            proc = self.process
            self.process = None

            for sig in [proc.readyReadStandardOutput, proc.readyReadStandardError, proc.started, proc.finished, proc.errorOccurred]:
                try:
                    sig.disconnect()
                except Exception:
                    pass

            # Tách biệt QProcess khỏi widget cha để không bị hủy khi tab container deleteLater()
            proc.setParent(None)

            if proc.state() != QProcess.ProcessState.NotRunning:
                _TERMINATING_PROCESSES.add(proc)

                def cleanup_proc(*args, target=proc):
                    def do_discard():
                        try:
                            _TERMINATING_PROCESSES.discard(target)
                            if not sip.isdeleted(target):
                                target.deleteLater()
                        except Exception:
                            pass
                    # Trì hoãn một nhịp event loop để Qt hoàn tất dọn dẹp nội bộ C++ trước khi GC thu hồi
                    QTimer.singleShot(150, do_discard)

                try:
                    proc.finished.connect(cleanup_proc)
                except Exception:
                    pass

                # Trì hoãn 80ms trước khi gửi CMD_CLOSE để QWindowContainer & QWindow kịp hủy hoàn toàn
                # trên Launcher trước khi tiến trình con gọi DestroyWindow(hwnd) (tránh Win32 deadlock / Access Violation).
                def send_close_cmd(*args, target=proc):
                    try:
                        if not sip.isdeleted(target) and target.state() != QProcess.ProcessState.NotRunning:
                            target.write(b"CMD_CLOSE\n")
                            target.closeWriteChannel()
                    except Exception:
                        pass

                QTimer.singleShot(80, send_close_cmd)

                # Tự động cưỡng chế kill cả cây tiến trình sau 5.0s nếu tiến trình con bị treo hoặc không kịp thoát
                def force_kill_if_stuck(*args, target=proc):
                    try:
                        if not sip.isdeleted(target) and target.state() != QProcess.ProcessState.NotRunning:
                            pid = target.processId()
                            if pid:
                                try:
                                    import psutil
                                    parent_p = psutil.Process(pid)
                                    for ch in parent_p.children(recursive=True):
                                        try:
                                            ch.kill()
                                        except Exception:
                                            pass
                                except Exception:
                                    pass
                            target.kill()
                    except Exception:
                        pass

                QTimer.singleShot(5000, force_kill_if_stuck)
            else:
                try:
                    if not sip.isdeleted(proc):
                        proc.deleteLater()
                except Exception:
                    pass



# =====================================================================
# MODULE: giaodien/cuasochinh.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Cửa sổ chính & Trung tâm điều khiển (Command Center Launcher)
Quản lý giao diện Master Dashboard, Sidebar điều hướng, Tab động và tích hợp đa tiến trình.
"""
import os
import sys
import time
import psutil
import urllib.request
import json
import encodings.idna
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QProgressBar, QTabWidget, QMessageBox,
    QStackedWidget, QFrame, QGridLayout, QScrollArea, QToolTip
)
from PyQt6.QtCore import Qt, QSize, QEvent, QProcess, QThread, QTimer
from PyQt6.QtGui import QFont, QIcon, QPixmap, QPainter, QColor, QCursor
try:
    from PyQt6 import sip
except ImportError:
    import sip



class AudioYTLauncher(QMainWindow):
    def __init__(self):
        super().__init__()

        # Ngăn Qt tự ý thoát khi có cửa sổ con hoặc dialog đóng
        QApplication.instance().setQuitOnLastWindowClosed(False)

        self.setWindowTitle("AudioYT Command Center Pro - Phát triển bởi Lâm Chu Bảo Toàn")
        self.resize(1280, 720)
        self.current_theme = get_current_theme()
        self.open_apps = {}
        self.buttons = []
        self.setup_ui()
        self.apply_theme_style()
        self.start_system_monitor()

    def setup_ui(self):
        central_widget = QWidget()
        central_widget.setObjectName("CentralHost")
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ==========================================
        # SIDEBAR
        # ==========================================
        self.sidebar = QWidget()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.sidebar_layout.setContentsMargins(0, 14, 0, 0)
        self.sidebar_layout.setSpacing(4)

        # Header
        self.header_layout = QHBoxLayout()
        self.header_layout.setContentsMargins(12, 0, 12, 12)
        self.btn_toggle = QPushButton("≡")
        self.btn_toggle.setObjectName("ToggleBtn")
        self.btn_toggle.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle.clicked.connect(self.toggle_sidebar)
        self.header_layout.addWidget(self.btn_toggle)

        self.logo_container = QWidget()
        self.logo_container.setCursor(Qt.CursorShape.PointingHandCursor)
        self.logo_container.mousePressEvent = lambda e: self.go_home()
        self.logo_container.setToolTip("Về Trang Chủ / Dashboard")
        logo_layout = QHBoxLayout(self.logo_container)
        logo_layout.setContentsMargins(8, 0, 0, 0)
        logo_layout.setSpacing(6)

        self.lbl_logo = QLabel("AUDIO YT")
        self.lbl_logo.setFont(QFont("Segoe UI Black", 12, QFont.Weight.Bold))
        self.lbl_logo.setStyleSheet("color: #38bdf8; letter-spacing: 1px;")
        logo_layout.addWidget(self.lbl_logo)

        lbl_badge = QLabel("Shu")
        lbl_badge.setToolTip("Tác giả & Nhà phát triển: Lâm Chu Bảo Toàn")
        lbl_badge.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        lbl_badge.setStyleSheet("background-color: #0284c7; color: #ffffff; border-radius: 3px; padding: 2px 4px;")
        logo_layout.addWidget(lbl_badge)
        logo_layout.addStretch()

        self.header_layout.addWidget(self.logo_container)
        self.header_layout.addStretch()
        self.sidebar_layout.addLayout(self.header_layout)

        # Buttons & Navigation
        self.buttons = []
        self.sidebar_dividers = []
        self.tool_buttons = {}

        def add_btn(icon, text, style, cmd, tooltip=None, tool_key=None):
            btn = QPushButton(f"{icon}    {text}")
            btn.setProperty("class", style)
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(cmd)
            self.sidebar_layout.addWidget(btn)
            self.buttons.append((btn, icon, text))
            if tool_key:
                self.tool_buttons[tool_key] = btn
            ToolTipFilter(tooltip or text, btn)
            return btn

        def add_divider():
            div = QFrame()
            div.setProperty("class", "SidebarDivider")
            div.setFixedHeight(1)
            t_tok = get_tokens(self.current_theme)
            div.setStyleSheet(f"background-color: {t_tok['border']}; margin: 3px 10px;")
            self.sidebar_layout.addWidget(div)
            self.sidebar_dividers.append(div)
            return div

        # --- 1. TRANG CHỦ (DASHBOARD) ---
        self.btn_home = add_btn("🏠", "TRANG CHỦ", "SidebarBtnHome", self.go_home, "Về trang chủ tổng quan hệ thống (Dashboard)", "home")
        self.btn_home.setProperty("active", True)

        add_divider()

        # --- 2. QUY TRÌNH CHÍNH (7 CÔNG CỤ THEO THỨ TỰ THAO TÁC) ---
        add_btn("📚", "QUẢN LÝ TRUYỆN", "SidebarBtn", lambda: self.open_tool("quan_ly_truyen", "Quản Lý Truyện", "QuanLyTruyenApp"), "Bước 1: Kiểm soát kịch bản truyện và đồng bộ YouTube", "quan_ly_truyen")
        add_btn("📥", "CÀO STV", "SidebarBtn", self.open_new_stv_tab, "Bước 2: Cào truyện SangTacViet tự động vượt Captcha và điều hướng chương", "stv")
        add_btn("🌐", "DỊCH TRUYỆN", "SidebarBtn", lambda: self.open_tool("dich", "Dịch Truyện", "DichTruyenApp"), "Bước 3: Dịch truyện Hán - Việt & VietPhrase", "dich")
        add_btn("🔧", "SỬA LỖI", "SidebarBtn", lambda: self.open_tool("sua", "Sửa Lỗi", "TextCleanerApp"), "Bước 4: Sửa lỗi chính tả & chuẩn hóa kịch bản", "sua")
        add_btn("🔊", "XUẤT ÂM THANH", "SidebarBtn", lambda: self.open_tool("youtube", "Xuất Âm Thanh", "UltimateWorkflowGUI"), "Bước 5: Tạo âm thanh giọng đọc Piper TTS", "youtube")
        add_btn("🎬", "RENDER VIDEO", "SidebarBtn", lambda: self.open_tool("advanced_render", "Render Video", "AdvancedBatchUI"), "Bước 6: Render video hàng loạt đa luồng GPU / CPU", "advanced_render")
        add_btn("🎞️", "EDIT VIDEO", "SidebarBtn", lambda: self.open_tool("editvideo", "Edit Video", "VideoBgEditorApp"), "Bước 7: Biên tập video nền và Intro chữ CapCut", "editvideo")

        add_divider()

        # --- 3. CÔNG CỤ PHỤ (ẨN MẶC ĐỊNH, BẤM ĐỂ MỞ RỘNG) ---
        self.sidebar_secondary_expanded = False
        self.btn_sidebar_secondary = add_btn(
            "🧰",
            "CÔNG CỤ PHỤ ▸",
            "SidebarBtn",
            self.toggle_sidebar_secondary,
            "Hiện / Ẩn các công cụ phụ (Cào đa nguồn, Xóa logo)",
            None,
        )
        self.sidebar_secondary_buttons = [
            add_btn("🔍", "CÀO TRUYỆN", "SidebarBtn", self.open_new_cao_tab, "Cào truyện chữ đa nguồn (TruyenFull, Novel543,...)", "cao"),
            add_btn("🪄", "XÓA LOGO", "SidebarBtn", lambda: self.open_tool("xoa_logo", "Xóa Logo", "GeminiRemoverApp"), "Xóa logo & watermark ảnh Gemini", "xoa_logo"),
        ]
        for s_btn in self.sidebar_secondary_buttons:
            s_btn.hide()

        self.sidebar_layout.addStretch()

        # Theme Toggle Button (Sáng / Tối)
        is_dark = self.current_theme != "light"
        theme_icon = "☀️" if is_dark else "🌙"
        theme_text = "CHẾ ĐỘ SÁNG" if is_dark else "CHẾ ĐỘ TỐI"
        self.btn_theme_toggle = QPushButton(f"{theme_icon}    {theme_text}")
        self.btn_theme_toggle.setObjectName("ThemeToggleBtn")
        self.btn_theme_toggle.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_theme_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_theme_toggle.clicked.connect(self.toggle_theme)
        self.sidebar_layout.addWidget(self.btn_theme_toggle)
        self.buttons.append((self.btn_theme_toggle, theme_icon, theme_text))
        ToolTipFilter("Chuyển đổi giao diện Sáng / Tối (Dark / Light Mode)", self.btn_theme_toggle)

        # Exit Button
        self.btn_exit = QPushButton("⏻    THOÁT")
        self.btn_exit.setObjectName("ExitBtn")
        self.btn_exit.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_exit.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_exit.clicked.connect(self.confirm_exit)
        self.sidebar_layout.addWidget(self.btn_exit)
        self.buttons.append((self.btn_exit, "⏻", "THOÁT"))
        ToolTipFilter("Thoát hệ thống AudioYT", self.btn_exit)

        self.lbl_author_credit = QLabel("© Lâm Chu Bảo Toàn")
        self.lbl_author_credit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_author_credit.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
        self.lbl_author_credit.setStyleSheet("color: #475569; padding: 4px 0px 2px 0px;")
        self.sidebar_layout.addWidget(self.lbl_author_credit)

        # ==========================================
        # SYSTEM MONITOR (DUAL VIEW: EXPANDED & COLLAPSED)
        # ==========================================
        self.sys_frame = QWidget()
        self.sys_frame.setObjectName("SysFrame")
        self.sys_outer_layout = QVBoxLayout(self.sys_frame)
        self.sys_outer_layout.setContentsMargins(10, 10, 10, 10)
        self.sys_outer_layout.setSpacing(6)

        # 1. Expanded View
        self.sys_expanded = QWidget()
        exp_layout = QVBoxLayout(self.sys_expanded)
        exp_layout.setContentsMargins(0, 0, 0, 0)
        exp_layout.setSpacing(6)

        lbl_sys_title = QLabel("📊 HỆ THỐNG")
        lbl_sys_title.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        lbl_sys_title.setStyleSheet("color: #64748b; letter-spacing: 0.5px;")
        exp_layout.addWidget(lbl_sys_title)

        def create_exp_row(name, hex_color):
            container = QWidget()
            c_layout = QVBoxLayout(container)
            c_layout.setContentsMargins(0, 0, 0, 0)
            c_layout.setSpacing(2)

            row = QHBoxLayout()
            lbl_name = QLabel(name)
            lbl_name.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            lbl_name.setStyleSheet("color: #94a3b8;")
            lbl_val = QLabel("0%")
            lbl_val.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            lbl_val.setStyleSheet(f"color: {hex_color};")
            row.addWidget(lbl_name)
            row.addStretch()
            row.addWidget(lbl_val)
            c_layout.addLayout(row)

            prog = QProgressBar()
            prog.setFixedHeight(4)
            prog.setTextVisible(False)
            prog.setRange(0, 100)
            prog.setValue(0)
            prog.setMinimumWidth(0)
            prog.setStyleSheet(f"""
                QProgressBar {{ border: none; border-radius: 2px; background-color: rgba(128, 128, 128, 0.18); min-width: 0px; }}
                QProgressBar::chunk {{ background-color: {hex_color}; border-radius: 2px; }}
            """)
            c_layout.addWidget(prog)
            exp_layout.addWidget(container)
            return lbl_name, lbl_val, prog, container

        self.lbl_cpu_name, self.lbl_cpu_val, self.prog_cpu, self.row_cpu_exp = create_exp_row("CPU", "#38bdf8")
        self.lbl_ram_name, self.lbl_ram_val, self.prog_ram, self.row_ram_exp = create_exp_row("RAM", "#a855f7")
        self.lbl_disk_name, self.lbl_disk_val, self.prog_disk, self.row_disk_exp = create_exp_row("Ổ ĐĨA", "#f59e0b")
        self.lbl_gpu_name, self.lbl_gpu_val, self.prog_gpu, self.row_gpu_exp = create_exp_row("GPU", "#10b981")
        self.lbl_vram_name, self.lbl_vram_val, self.prog_vram, self.row_vram_exp = create_exp_row("VRAM", "#06b6d4")
        self.lbl_igpu_name, self.lbl_igpu_val, self.prog_igpu, self.row_igpu_exp = create_exp_row("iGPU", "#ec4899")

        self.sys_outer_layout.addWidget(self.sys_expanded)

        # 2. Collapsed View
        self.sys_collapsed = QWidget()
        col_layout = QVBoxLayout(self.sys_collapsed)
        col_layout.setContentsMargins(0, 0, 0, 0)
        col_layout.setSpacing(4)

        lbl_col_icon = QLabel("📊")
        lbl_col_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_col_icon.setFont(QFont("Segoe UI", 9))
        col_layout.addWidget(lbl_col_icon)

        def create_col_row(name, hex_color):
            container = QWidget()
            c_layout = QVBoxLayout(container)
            c_layout.setContentsMargins(0, 0, 0, 0)
            c_layout.setSpacing(1)

            lbl = QLabel(f"{name}\n0%")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            lbl.setStyleSheet(f"color: {hex_color};")
            c_layout.addWidget(lbl)

            prog = QProgressBar()
            prog.setFixedWidth(34)
            prog.setFixedHeight(3)
            prog.setMinimumWidth(0)
            prog.setTextVisible(False)
            prog.setRange(0, 100)
            prog.setValue(0)
            prog.setStyleSheet(f"""
                QProgressBar {{
                    border: none;
                    border-radius: 1px;
                    background-color: rgba(128, 128, 128, 0.18);
                    min-width: 0px;
                    max-width: 34px;
                }}
                QProgressBar::chunk {{
                    background-color: {hex_color};
                    border-radius: 1px;
                }}
            """)
            c_layout.addWidget(prog, alignment=Qt.AlignmentFlag.AlignCenter)
            col_layout.addWidget(container)
            return lbl, prog, container

        self.lbl_cpu_col, self.prog_cpu_col, self.row_cpu_col = create_col_row("CPU", "#38bdf8")
        self.lbl_ram_col, self.prog_ram_col, self.row_ram_col = create_col_row("RAM", "#a855f7")
        self.lbl_disk_col, self.prog_disk_col, self.row_disk_col = create_col_row("DSK", "#f59e0b")
        self.lbl_gpu_col, self.prog_gpu_col, self.row_gpu_col = create_col_row("GPU", "#10b981")
        self.lbl_vram_col, self.prog_vram_col, self.row_vram_col = create_col_row("VRAM", "#06b6d4")
        self.lbl_igpu_col, self.prog_igpu_col, self.row_igpu_col = create_col_row("iGPU", "#ec4899")

        # Cho phép click vào dòng Ổ đĩa để chuyển đổi giữa xem TẤT CẢ hoặc từng ổ riêng
        self._selected_disk_index = 0
        self.row_disk_exp.setCursor(Qt.CursorShape.PointingHandCursor)
        self.row_disk_col.setCursor(Qt.CursorShape.PointingHandCursor)
        self.row_disk_exp.mousePressEvent = lambda e: self.cycle_disk_mode()
        self.row_disk_col.mousePressEvent = lambda e: self.cycle_disk_mode()

        self.sys_collapsed.hide()
        self.sys_outer_layout.addWidget(self.sys_collapsed)

        self.sidebar_layout.addWidget(self.sys_frame)
        main_layout.addWidget(self.sidebar)

        # ==========================================
        # CENTRAL STACK (DASHBOARD + TABS)
        # ==========================================
        self.content_stack = QStackedWidget()

        # 1. Dashboard khi chưa mở tab nào
        self.dashboard_view = self._create_dashboard()
        self.content_stack.addWidget(self.dashboard_view)

        # 2. Tabs Area
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.tabs.tabBarClicked.connect(self._on_tab_bar_clicked)

        # Icons đóng tab ẩn/hiện khi hover
        hidden_px = QPixmap(16, 16)
        hidden_px.fill(QColor(0, 0, 0, 0))
        self.close_icon_hidden = QIcon(hidden_px)

        visible_px = QPixmap(16, 16)
        visible_px.fill(QColor(0, 0, 0, 0))
        p = QPainter(visible_px)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QColor("#f87171"))
        p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        p.drawText(visible_px.rect(), Qt.AlignmentFlag.AlignCenter, "✕")
        p.end()
        self.close_icon_visible = QIcon(visible_px)

        self.tabs.tabBar().installEventFilter(self)
        self.tabs.tabBar().setMouseTracking(True)
        self._hovered_tab = -1

        self.content_stack.addWidget(self.tabs)
        main_layout.addWidget(self.content_stack, stretch=1)

        self._last_stats = {
            'cpu': 0.0, 'ram_used': 0.0, 'ram_total': 1.0, 'ram_pct': 0.0,
            'disk_used': 0.0, 'disk_total': 1.0, 'disk_free': 0.0, 'disk_pct': 0.0,
            'disk_drives': [],
            'gpu_pct': 0, 'gpu_temp': 0, 'vram_used_gb': 0.0, 'vram_total_gb': 0.0,
            'vram_pct': 0, 'gpu_name': 'GPU', 'igpu_pct': 0, 'igpu_name': 'iGPU',
            'has_igpu': False
        }
        self.is_expanded = True
        self.collapse_sidebar()

    def _build_dashboard_card(self, icon, title, desc, btn_txt, accent, cmd, badge_text=None, horizontal_cta=False):
        """Tạo một thẻ công cụ chuẩn hóa cho Dashboard."""
        card = QFrame()
        card.setObjectName("DashboardCard")
        card.setProperty("class", "DashboardCard")

        lbl_badge = None
        if badge_text:
            lbl_badge = QLabel(badge_text)
            lbl_badge.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            lbl_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lbl_ico = QLabel(icon)
        lbl_ico.setFont(QFont("Segoe UI Emoji", 22 if not horizontal_cta else 26))

        lbl_t = QLabel(title)
        lbl_t.setFont(QFont("Segoe UI", 12 if not horizontal_cta else 13, QFont.Weight.Bold))
        lbl_t.setStyleSheet(f"color: {accent};")

        lbl_d = QLabel(desc)
        lbl_d.setFont(QFont("Segoe UI", 9 if not horizontal_cta else 10))
        lbl_d.setWordWrap(True)

        btn_launch = QPushButton(f"➔  {btn_txt}")
        btn_launch.setObjectName("CardLaunchBtn")
        btn_launch.setProperty("class", "CardLaunchBtn")
        btn_launch.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_launch.clicked.connect(cmd)

        if horizontal_cta:
            card_layout = QHBoxLayout(card)
            card_layout.setContentsMargins(22, 18, 22, 18)
            card_layout.setSpacing(18)

            left_col = QVBoxLayout()
            left_col.setSpacing(8)
            ch = QHBoxLayout()
            ch.setSpacing(10)
            ch.addWidget(lbl_ico)
            ch.addWidget(lbl_t)
            if lbl_badge:
                ch.addWidget(lbl_badge)
            ch.addStretch()
            left_col.addLayout(ch)
            left_col.addWidget(lbl_d)
            card_layout.addLayout(left_col, stretch=1)

            btn_launch.setMinimumWidth(190)
            btn_launch.setMinimumHeight(42)
            card_layout.addWidget(btn_launch, alignment=Qt.AlignmentFlag.AlignVCenter)
        else:
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 16, 18, 16)
            card_layout.setSpacing(10)

            ch = QHBoxLayout()
            ch.setSpacing(8)
            ch.addWidget(lbl_ico)
            ch.addWidget(lbl_t)
            ch.addStretch()
            if lbl_badge:
                ch.addWidget(lbl_badge)
            card_layout.addLayout(ch)

            card_layout.addWidget(lbl_d)
            card_layout.addStretch()
            card_layout.addWidget(btn_launch)

        self.dashboard_cards.append((card, lbl_t, lbl_d, btn_launch, accent, lbl_badge))
        return card

    def _create_dashboard(self):
        scroll = QScrollArea()
        scroll.setObjectName("DashboardScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        w = QWidget()
        w.setObjectName("DashboardContent")
        scroll.setWidget(w)
        layout = QVBoxLayout(w)
        layout.setContentsMargins(36, 28, 36, 28)
        layout.setSpacing(18)

        # Banner Top
        banner = QVBoxLayout()
        banner.setSpacing(5)
        self.lbl_dashboard_title = QLabel("🎧 AUDIO YT COMMAND CENTER")
        self.lbl_dashboard_title.setFont(QFont("Segoe UI Black", 19, QFont.Weight.Bold))

        self.lbl_dashboard_desc = QLabel("Quy trình sản xuất Audio Truyện & Video YouTube tự động | Phát triển bởi Lâm Chu Bảo Toàn")
        self.lbl_dashboard_desc.setFont(QFont("Segoe UI", 10))

        banner.addWidget(self.lbl_dashboard_title)
        banner.addWidget(self.lbl_dashboard_desc)
        layout.addLayout(banner)

        # Banner chuyển nhanh về tab đang chạy (khi có tab mở)
        self.banner_active_tabs = QFrame()
        self.banner_active_tabs.setObjectName("DashboardActiveTabsBanner")
        self.banner_active_tabs.setCursor(Qt.CursorShape.PointingHandCursor)
        self.banner_active_tabs.mousePressEvent = lambda e: self.return_to_active_tab()
        
        banner_active_layout = QHBoxLayout(self.banner_active_tabs)
        banner_active_layout.setContentsMargins(14, 8, 14, 8)
        banner_active_layout.setSpacing(10)
        
        lbl_active_icon = QLabel("⚡")
        lbl_active_icon.setFont(QFont("Segoe UI Emoji", 13))
        banner_active_layout.addWidget(lbl_active_icon)
        
        self.lbl_active_tabs_info = QLabel("Đang có công cụ đang mở...")
        self.lbl_active_tabs_info.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        banner_active_layout.addWidget(self.lbl_active_tabs_info, stretch=1)
        
        self.lbl_return_hint = QLabel("Quay lại làm việc ➔")
        self.lbl_return_hint.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        banner_active_layout.addWidget(self.lbl_return_hint)
        
        self.banner_active_tabs.hide()
        layout.addWidget(self.banner_active_tabs)

        self.dashboard_cards = []

        # --- PHẦN 1: QUY TRÌNH CHÍNH (BƯỚC 1 -> BƯỚC 7) ---
        self.lbl_section_main = QLabel("⚡ QUY TRÌNH SẢN XUẤT CHÍNH")
        self.lbl_section_main.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        layout.addWidget(self.lbl_section_main)

        # Bước 1: Trung tâm Quản Lý Truyện (nổi bật toàn chiều ngang)
        hub_card = self._build_dashboard_card(
            "📚",
            "QUẢN LÝ TRUYỆN",
            "Điểm khởi đầu quy trình: kiểm soát kịch bản, tra cứu tiến độ, phân loại đã đăng / chưa đăng và đồng bộ YouTube.",
            "Vào Quản Lý",
            "#10b981",
            lambda: self.open_tool("quan_ly_truyen", "Quản Lý Truyện", "QuanLyTruyenApp"),
            badge_text="BƯỚC 1 · TRUNG TÂM",
            horizontal_cta=True,
        )
        layout.addWidget(hub_card)

        # Bước 2 -> 7: Lưới 3 cột x 2 hàng cân đối
        pipeline_grid = QGridLayout()
        pipeline_grid.setSpacing(16)

        pipeline_cards = [
            ("📥", "CÀO STV", "Cào truyện SangTacViet tự động vượt Captcha và điều hướng chương.", "Mở Cào STV", "#34d399", self.open_new_stv_tab, "BƯỚC 2"),
            ("🌐", "DỊCH TRUYỆN", "Dịch truyện Hán - Việt & VietPhrase nhanh chóng, chuẩn ngữ cảnh.", "Mở Dịch Truyện", "#38bdf8", lambda: self.open_tool("dich", "Dịch Truyện", "DichTruyenApp"), "BƯỚC 3"),
            ("🔧", "SỬA LỖI", "Chuẩn hóa xưng hô, sửa chính tả và lọc bỏ ký tự rác kịch bản.", "Mở Sửa Lỗi", "#fbbf24", lambda: self.open_tool("sua", "Sửa Lỗi", "TextCleanerApp"), "BƯỚC 4"),
            ("🔊", "XUẤT ÂM THANH", "Chuyển văn bản thành âm thanh giọng đọc chất lượng cao bằng Piper TTS.", "Mở Xuất Âm Thanh", "#06b6d4", lambda: self.open_tool("youtube", "Xuất Âm Thanh", "UltimateWorkflowGUI"), "BƯỚC 5"),
            ("🎬", "RENDER VIDEO", "Render video hàng loạt đa luồng tăng tốc phần cứng GPU / CPU.", "Mở Render Video", "#818cf8", lambda: self.open_tool("advanced_render", "Render Video", "AdvancedBatchUI"), "BƯỚC 6"),
            ("🎞️", "EDIT VIDEO", "Biên tập video nền, intro cảnh báo 10s, watermark và xuất hàng loạt FFmpeg.", "Mở Edit Video", "#f59e0b", lambda: self.open_tool("editvideo", "Edit Video", "VideoBgEditorApp"), "BƯỚC 7"),
        ]

        for i, (icon, title, desc, btn_txt, accent, cmd, step_badge) in enumerate(pipeline_cards):
            card = self._build_dashboard_card(icon, title, desc, btn_txt, accent, cmd, badge_text=step_badge)
            pipeline_grid.addWidget(card, i // 3, i % 3)

        layout.addLayout(pipeline_grid)

        # --- PHẦN 2: CÔNG CỤ PHỤ (ẨN MẶC ĐỊNH, BẤM ĐỂ LÔI RA) ---
        self.dashboard_secondary_expanded = False
        self.btn_dashboard_secondary_toggle = QPushButton("🧰  Công cụ phụ & Tiện ích mở rộng (2)   ▸   Bấm để mở rộng")
        self.btn_dashboard_secondary_toggle.setObjectName("DashboardSecondaryToggle")
        self.btn_dashboard_secondary_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_dashboard_secondary_toggle.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.btn_dashboard_secondary_toggle.clicked.connect(self.toggle_dashboard_secondary)
        layout.addWidget(self.btn_dashboard_secondary_toggle)

        self.secondary_tools_container = QWidget()
        sec_grid = QGridLayout(self.secondary_tools_container)
        sec_grid.setContentsMargins(0, 0, 0, 0)
        sec_grid.setSpacing(16)

        secondary_cards = [
            ("🔍", "CÀO TRUYỆN ĐA NGUỒN", "Cào truyện chữ từ nhiều nguồn ngoài STV (TruyenFull, Novel543,...).", "Mở Cào Truyện", "#60a5fa", self.open_new_cao_tab, "PHỤ TRỢ"),
            ("🪄", "XÓA LOGO", "Xóa sạch watermark và logo Google Gemini trên ảnh tự nhiên.", "Mở Xóa Logo", "#c084fc", lambda: self.open_tool("xoa_logo", "Xóa Logo", "GeminiRemoverApp"), "PHỤ TRỢ"),
        ]

        for i, (icon, title, desc, btn_txt, accent, cmd, badge) in enumerate(secondary_cards):
            card = self._build_dashboard_card(icon, title, desc, btn_txt, accent, cmd, badge_text=badge)
            sec_grid.addWidget(card, 0, i)

        self.secondary_tools_container.hide()
        layout.addWidget(self.secondary_tools_container)

        layout.addStretch()

        tip_frame = QFrame()
        tip_frame.setObjectName("DashboardTipFrame")
        tip_layout = QHBoxLayout(tip_frame)
        tip_layout.setContentsMargins(16, 10, 16, 10)
        tip_layout.setSpacing(10)

        lbl_tip_icon = QLabel("💡")
        lbl_tip_icon.setFont(QFont("Segoe UI Emoji", 12))
        tip_layout.addWidget(lbl_tip_icon)

        self.lbl_dashboard_tip = QLabel("Mẹo nhanh: Các bước được sắp xếp từ 1 → 7 theo đúng thứ tự làm việc. Bấm [🏠 TRANG CHỦ] bất kỳ lúc nào để về Tổng quan mà không gián đoạn các tab đang chạy.")
        self.lbl_dashboard_tip.setFont(QFont("Segoe UI", 9, QFont.Weight.Medium))
        self.lbl_dashboard_tip.setWordWrap(True)
        tip_layout.addWidget(self.lbl_dashboard_tip, stretch=1)

        self.tip_frame = tip_frame
        layout.addWidget(tip_frame)

        return scroll

    def toggle_dashboard_secondary(self):
        """Hiện / Ẩn nhóm công cụ phụ trên Trang Chủ."""
        self.dashboard_secondary_expanded = not getattr(self, "dashboard_secondary_expanded", False)
        if self.dashboard_secondary_expanded:
            self.secondary_tools_container.show()
            self.btn_dashboard_secondary_toggle.setText("🧰  Công cụ phụ & Tiện ích mở rộng (3)   ▾   Thu gọn")
        else:
            self.secondary_tools_container.hide()
            self.btn_dashboard_secondary_toggle.setText("🧰  Công cụ phụ & Tiện ích mở rộng (3)   ▸   Bấm để mở rộng")

    def toggle_sidebar_secondary(self):
        """Hiện / Ẩn nhóm công cụ phụ trên Sidebar."""
        self.sidebar_secondary_expanded = not getattr(self, "sidebar_secondary_expanded", False)
        for s_btn in getattr(self, "sidebar_secondary_buttons", []):
            s_btn.setVisible(self.sidebar_secondary_expanded)

        new_text = "CÔNG CỤ PHỤ ▾" if self.sidebar_secondary_expanded else "CÔNG CỤ PHỤ ▸"
        for i, item in enumerate(self.buttons):
            if item[0] == self.btn_sidebar_secondary:
                self.buttons[i] = (self.btn_sidebar_secondary, "🧰", new_text)
                break
        if getattr(self, "is_expanded", False):
            self.btn_sidebar_secondary.setText(f"🧰    {new_text}")
        else:
            self.btn_sidebar_secondary.setText("🧰")

    def apply_theme_style(self):
        """Áp dụng màu sắc và stylesheet đồng bộ cho Launcher theo Theme hiện tại"""
        t = get_tokens(self.current_theme)
        is_dark = (self.current_theme != "light")

        # Cập nhật Stylesheet cho Launcher
        qss = get_launcher_qss(self.current_theme)
        self.setStyleSheet(qss)
        if QApplication.instance():
            QApplication.instance().setStyleSheet(qss)

        # Cập nhật nút theme nếu đã tạo
        if hasattr(self, 'btn_theme_toggle'):
            next_icon = "☀️" if is_dark else "🌙"
            next_text = "CHẾ ĐỘ SÁNG" if is_dark else "CHẾ ĐỘ TỐI"
            for i, item in enumerate(self.buttons):
                if item[0] == self.btn_theme_toggle:
                    self.buttons[i] = (self.btn_theme_toggle, next_icon, next_text)
                    break
            if getattr(self, 'is_expanded', True):
                self.btn_theme_toggle.setText(f"{next_icon}    {next_text}")
            else:
                self.btn_theme_toggle.setText(next_icon)

        # Cập nhật màu các thành phần header / credit
        if hasattr(self, 'lbl_logo'):
            self.lbl_logo.setStyleSheet(f"color: {t['accent']}; letter-spacing: 1px;")
        if hasattr(self, 'lbl_author_credit'):
            self.lbl_author_credit.setStyleSheet(f"color: {t['text_muted']}; padding: 4px 0px 2px 0px;")

        # Cập nhật Dashboard labels
        if hasattr(self, 'lbl_dashboard_title'):
            self.lbl_dashboard_title.setStyleSheet(f"color: {t['text_primary']};")
        if hasattr(self, 'lbl_dashboard_desc'):
            self.lbl_dashboard_desc.setStyleSheet(f"color: {t['text_secondary']};")
        if hasattr(self, 'tip_frame'):
            self.tip_frame.setStyleSheet(f"""
                QFrame#DashboardTipFrame {{
                    background-color: {t['bg_card']};
                    border: 1px solid {t['border_light']};
                    border-radius: 8px;
                }}
            """)
        if hasattr(self, 'lbl_dashboard_tip'):
            self.lbl_dashboard_tip.setStyleSheet(f"color: {t['text_secondary']};")

        if hasattr(self, 'lbl_section_main'):
            self.lbl_section_main.setStyleSheet(f"color: {t['text_muted']}; letter-spacing: 0.8px;")

        if hasattr(self, 'btn_dashboard_secondary_toggle'):
            self.btn_dashboard_secondary_toggle.setStyleSheet(f"""
                QPushButton#DashboardSecondaryToggle {{
                    background-color: {t['bg_panel']};
                    color: {t['text_secondary']};
                    border: 1px dashed {t['border_light']};
                    border-radius: 8px;
                    padding: 10px 16px;
                    text-align: left;
                }}
                QPushButton#DashboardSecondaryToggle:hover {{
                    background-color: {t['bg_card_hover']};
                    color: {t['text_primary']};
                    border-color: {t['accent']};
                }}
            """)

        if hasattr(self, 'dashboard_cards'):
            for card, lbl_t, lbl_d, btn_l, accent, lbl_badge in self.dashboard_cards:
                lbl_d.setStyleSheet(f"color: {t['text_secondary']}; line-height: 140%;")
                if lbl_badge is not None:
                    lbl_badge.setStyleSheet(f"""
                        background-color: {t['bg_panel']};
                        color: {accent};
                        border: 1px solid {t['border_light']};
                        border-radius: 4px;
                        padding: 2px 7px;
                    """)
                card.setStyleSheet(f"""
                    QFrame#DashboardCard {{
                        background-color: {t['bg_card']};
                        border: 1px solid {t['border']};
                        border-radius: 10px;
                    }}
                    QFrame#DashboardCard:hover {{
                        background-color: {t['bg_card_hover']};
                        border-color: {accent};
                    }}
                """)
                btn_l.setStyleSheet(f"""
                    QPushButton#CardLaunchBtn {{
                        background-color: {t['bg_panel']};
                        color: {accent};
                        font-weight: bold;
                        border: 1px solid {t['border_light']};
                        border-radius: 6px;
                        padding: 8px 16px;
                        font-size: 9pt;
                    }}
                    QPushButton#CardLaunchBtn:hover {{
                        background-color: {accent};
                        color: {'#0d0e12' if is_dark else '#ffffff'};
                        border-color: {accent};
                    }}
                """)

        # Cập nhật dividers và banner active tabs
        for div in getattr(self, 'sidebar_dividers', []):
            div.setStyleSheet(f"background-color: {t['border']}; margin: 3px 10px;")

        if hasattr(self, 'lbl_return_hint'):
            self.lbl_return_hint.setStyleSheet(f"color: {t['accent']};")
        if hasattr(self, 'lbl_active_tabs_info'):
            self.lbl_active_tabs_info.setStyleSheet(f"color: {t['text_primary']};")

        # Cập nhật icon đóng tab
        if hasattr(self, 'close_icon_visible'):
            visible_px = QPixmap(16, 16)
            visible_px.fill(QColor(0, 0, 0, 0))
            p = QPainter(visible_px)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QColor(t['danger']))
            p.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
            p.drawText(visible_px.rect(), Qt.AlignmentFlag.AlignCenter, "✕")
            p.end()
            self.close_icon_visible = QIcon(visible_px)

        # Làm mới hiển thị system monitor
        if hasattr(self, '_refresh_sys_display'):
            self._refresh_sys_display()

    def toggle_theme(self):
        """Chuyển đổi qua lại giữa Dark Mode và Light Mode cho Launcher và lưu cấu hình cho các lần khởi chạy sau"""
        self.current_theme = "light" if self.current_theme == "dark" else "dark"
        set_current_theme(self.current_theme)
        self.apply_theme_style()

        # Cập nhật theme cho khung chờ (loading widget) của các tab đang tải
        for tab_id, container in list(self.open_apps.items()):
            if hasattr(container, 'send_theme'):
                container.send_theme(self.current_theme)

        # Nếu đang có tool mở, hiển thị tooltip nhắc nhở cơ chế cố định theme theo phiên
        if self.open_apps and hasattr(self, 'btn_theme_toggle'):
            theme_name_vn = "SÁNG" if self.current_theme == "light" else "TỐI"
            try:
                from PyQt6.QtCore import QPoint
                QToolTip.showText(
                    self.btn_theme_toggle.mapToGlobal(QPoint(self.btn_theme_toggle.width() + 10, 0)),
                    f"💡 Đã chuyển sang CHẾ ĐỘ {theme_name_vn} cho Launcher!\nCác tool đang mở giữ nguyên để tránh lỗi màu.\nHãy đóng tab và mở lại khi muốn áp dụng theme mới.",
                    self.btn_theme_toggle,
                    msecShowTime=6000
                )
            except Exception:
                pass

    def toggle_sidebar(self):
        if self.is_expanded:
            self.collapse_sidebar()
        else:
            self.expand_sidebar()

    def expand_sidebar(self):
        self.is_expanded = True
        self.sidebar.setFixedWidth(220)
        self.logo_container.show()
        self.header_layout.setContentsMargins(12, 0, 12, 12)
        t = get_tokens(self.current_theme)
        for btn, icon, text in self.buttons:
            btn.setText(f"{icon}    {text}")
            if btn.objectName() == "ExitBtn":
                btn.setStyleSheet("text-align: left; padding: 8px 12px; margin: 1px 6px; color: #ef4444; font-weight: bold;")
            elif btn.objectName() == "ThemeToggleBtn":
                btn.setStyleSheet("text-align: left; padding: 8px 12px; margin: 1px 6px; font-weight: bold;")
            elif btn.property("class") == "SidebarBtnHome":
                btn.setStyleSheet(f"text-align: left; padding: 8px 12px; margin: 2px 6px; font-weight: bold; color: {t['accent']};")
            else:
                btn.setStyleSheet("text-align: left; padding: 8px 12px; margin: 1px 6px;")

        for div in getattr(self, 'sidebar_dividers', []):
            div.show()

        self.sys_collapsed.hide()
        self.sys_expanded.show()
        self.sys_outer_layout.setContentsMargins(10, 10, 10, 10)
        if hasattr(self, "lbl_author_credit"): self.lbl_author_credit.show()
        self._refresh_sys_display()

    def collapse_sidebar(self):
        self.is_expanded = False
        self.sidebar.setFixedWidth(58)
        self.logo_container.hide()
        self.header_layout.setContentsMargins(13, 0, 13, 12)
        t = get_tokens(self.current_theme)
        for btn, icon, text in self.buttons:
            btn.setText(f"{icon}")
            if btn.objectName() == "ExitBtn":
                btn.setStyleSheet("text-align: center; padding: 8px 0px; margin: 1px 4px; font-size: 12pt; color: #ef4444; font-weight: bold;")
            elif btn.objectName() == "ThemeToggleBtn":
                btn.setStyleSheet("text-align: center; padding: 8px 0px; margin: 1px 4px; font-size: 12pt; font-weight: bold;")
            elif btn.property("class") == "SidebarBtnHome":
                btn.setStyleSheet(f"text-align: center; padding: 8px 0px; margin: 1px 4px; font-size: 12pt; font-weight: bold; color: {t['accent']};")
            else:
                btn.setStyleSheet("text-align: center; padding: 8px 0px; margin: 1px 4px; font-size: 12pt;")

        for div in getattr(self, 'sidebar_dividers', []):
            div.show()

        self.sys_expanded.hide()
        self.sys_collapsed.show()
        self.sys_outer_layout.setContentsMargins(4, 6, 4, 8)
        if hasattr(self, "lbl_author_credit"): self.lbl_author_credit.hide()
        self._refresh_sys_display()

    def cycle_disk_mode(self):
        """Chuyển đổi giữa chế độ xem Tổng hợp tất cả ổ và từng ổ riêng biệt"""
        drives = self._last_stats.get('disk_drives', []) if hasattr(self, '_last_stats') and isinstance(self._last_stats, dict) else []
        total_modes = len(drives) + 1  # 0 là Tất cả, 1..len(drives) là từng ổ
        if total_modes > 1:
            self._selected_disk_index = (getattr(self, '_selected_disk_index', 0) + 1) % total_modes
            self._refresh_sys_display()

    def _refresh_sys_display(self):
        if hasattr(self, '_last_stats'):
            self._apply_system_stats(self._last_stats)

    def _apply_system_stats(self, *args):
        try:
            if len(args) == 1 and isinstance(args[0], dict):
                stats = args[0]
            elif len(args) >= 9:
                # Tương thích ngược nếu nhận tuple cũ
                stats = {
                    'cpu': args[0], 'ram_used': args[1], 'ram_total': args[2], 'ram_pct': args[3],
                    'disk_used': args[4], 'disk_total': args[5], 'disk_pct': args[6],
                    'gpu_pct': args[8], 'gpu_temp': 0, 'vram_used_gb': 0.0, 'vram_total_gb': 0.0,
                    'vram_pct': 0, 'gpu_name': 'GPU', 'igpu_pct': 0, 'igpu_name': 'iGPU',
                    'has_igpu': False
                }
            else:
                return

            cpu = stats.get('cpu', 0.0)
            ram_used = stats.get('ram_used', 0.0)
            ram_total = stats.get('ram_total', 1.0)
            ram_pct = stats.get('ram_pct', 0.0)
            disk_used = stats.get('disk_used', 0.0)
            disk_total = stats.get('disk_total', 1.0)
            disk_pct = stats.get('disk_pct', 0.0)
            gpu_pct = stats.get('gpu_pct', 0)
            gpu_temp = stats.get('gpu_temp', 0)
            vram_used = stats.get('vram_used_gb', 0.0)
            vram_total = stats.get('vram_total_gb', 0.0)
            vram_pct = stats.get('vram_pct', 0)
            gpu_name = stats.get('gpu_name', 'GPU')
            igpu_pct = stats.get('igpu_pct', 0)
            igpu_name = stats.get('igpu_name', 'iGPU')
            has_igpu = stats.get('has_igpu', False)

            # Màu sắc nhiệt độ dGPU
            if gpu_temp >= 80:
                gpu_color = "#ef4444"   # Đỏ cảnh báo nóng
            elif gpu_temp >= 65:
                gpu_color = "#f59e0b"   # Vàng cam ấm
            else:
                gpu_color = "#10b981"   # Xanh lá mát

            # 1. Expanded View
            self.lbl_cpu_val.setText(f"{cpu:.0f}%")
            self.prog_cpu.setValue(int(cpu))

            self.lbl_ram_val.setText(f"{ram_pct:.0f}% ({ram_used:.1f}G/{ram_total:.0f}G)")
            self.prog_ram.setValue(int(ram_pct))

            # Format dung lượng ổ đĩa
            def format_cap(used, total):
                if total >= 1000:
                    return f"{used/1024:.1f}T/{total/1024:.1f}T"
                return f"{used:.0f}G/{total:.0f}G"

            disk_drives = stats.get('disk_drives', [])
            total_disk_used = stats.get('disk_used', 0.0)
            total_disk_total = stats.get('disk_total', 1.0)
            total_disk_pct = stats.get('disk_pct', 0.0)

            # Xác định ổ đĩa đang được chọn hiển thị (0: Tất cả ổ, >0: Ổ cụ thể)
            sel_idx = getattr(self, '_selected_disk_index', 0)
            if sel_idx > 0 and sel_idx <= len(disk_drives):
                cur_drive = disk_drives[sel_idx - 1]
                drv_mount = cur_drive['mount'].rstrip('\\')
                exp_disk_name = f"Ổ {drv_mount}"
                exp_disk_val = f"{cur_drive['percent']:.0f}% ({format_cap(cur_drive['used_gb'], cur_drive['total_gb'])})"
                col_disk_text = f"{drv_mount}\n{cur_drive['percent']:.0f}%"
                display_disk_pct = cur_drive['percent']
            else:
                self._selected_disk_index = 0
                exp_disk_name = "Ổ ĐĨA"
                exp_disk_val = f"{total_disk_pct:.0f}% ({format_cap(total_disk_used, total_disk_total)})"
                col_disk_text = f"DSK\n{total_disk_pct:.0f}%"
                display_disk_pct = total_disk_pct

            if hasattr(self, 'lbl_disk_name'):
                self.lbl_disk_name.setText(exp_disk_name)
            self.lbl_disk_val.setText(exp_disk_val)
            self.prog_disk.setValue(int(display_disk_pct))

            temp_text = f" · {gpu_temp}°C" if gpu_temp > 0 else ""
            self.lbl_gpu_val.setText(f"{gpu_pct}%{temp_text}")
            self.lbl_gpu_val.setStyleSheet(f"color: {gpu_color}; font-weight: bold;")
            self.prog_gpu.setValue(gpu_pct)

            vram_str = f"{vram_pct}% ({vram_used:.1f}G/{vram_total:.1f}G)" if vram_total > 0 else f"{vram_pct}%"
            self.lbl_vram_val.setText(vram_str)
            self.prog_vram.setValue(vram_pct)

            if has_igpu:
                self.row_igpu_exp.show()
                self.lbl_igpu_val.setText(f"{igpu_pct}%")
                self.prog_igpu.setValue(igpu_pct)
            else:
                self.row_igpu_exp.hide()

            # 2. Collapsed View
            self.lbl_cpu_col.setText(f"CPU\n{cpu:.0f}%")
            self.prog_cpu_col.setValue(int(cpu))

            self.lbl_ram_col.setText(f"RAM\n{ram_pct:.0f}%")
            self.prog_ram_col.setValue(int(ram_pct))

            self.lbl_disk_col.setText(col_disk_text)
            self.prog_disk_col.setValue(int(display_disk_pct))

            if gpu_temp > 0:
                self.lbl_gpu_col.setText(f"GPU\n{gpu_pct}% {gpu_temp}°")
            else:
                self.lbl_gpu_col.setText(f"GPU\n{gpu_pct}%")
            self.lbl_gpu_col.setStyleSheet(f"color: {gpu_color}; font-size: 7pt; font-weight: bold;")
            self.prog_gpu_col.setValue(gpu_pct)

            self.lbl_vram_col.setText(f"VRAM\n{vram_pct}%")
            self.prog_vram_col.setValue(vram_pct)

            if has_igpu:
                self.row_igpu_col.show()
                self.lbl_igpu_col.setText(f"iGPU\n{igpu_pct}%")
                self.prog_igpu_col.setValue(igpu_pct)
            else:
                self.row_igpu_col.hide()

            # Tooltips chi tiết
            if disk_drives:
                disk_tip_lines = [
                    f"💾 Ổ ĐĨA HỆ THỐNG (Tổng: {format_cap(total_disk_used, total_disk_total)} · {total_disk_pct:.0f}%)"
                ]
                for idx, d in enumerate(disk_drives, 1):
                    tag = " ★ [AudioYT]" if d.get('is_app') else ""
                    active_marker = " ➔ " if getattr(self, '_selected_disk_index', 0) == idx else "   "
                    line = f"{active_marker}• {d['mount']} : {d['used_gb']:.1f}GB / {d['total_gb']:.1f}GB ({d['percent']:.0f}%) [Trống: {d['free_gb']:.1f}GB]{tag}"
                    disk_tip_lines.append(line)
                disk_tip_lines.append("──────────────────────────────────────────")
                if getattr(self, '_selected_disk_index', 0) == 0:
                    disk_tip_lines.append("💡 Đang xem TỔNG HỢP tất cả ổ. Click để xem từng ổ riêng.")
                else:
                    curr_name = disk_drives[self._selected_disk_index - 1]['mount'].rstrip('\\')
                    disk_tip_lines.append(f"💡 Đang xem riêng ổ {curr_name}. Click để chuyển ổ tiếp theo.")
                disk_tooltip = "\n".join(disk_tip_lines)
            else:
                disk_tooltip = f"Ổ Đĩa: {total_disk_pct:.0f}% ({total_disk_used:.0f}G/{total_disk_total:.0f}G)"

            if hasattr(self, 'lbl_disk_name'):
                self.lbl_disk_name.setToolTip(disk_tooltip)
            self.lbl_disk_val.setToolTip(disk_tooltip)
            self.prog_disk.setToolTip(disk_tooltip)
            self.row_disk_exp.setToolTip(disk_tooltip)
            self.lbl_disk_col.setToolTip(disk_tooltip)
            self.prog_disk_col.setToolTip(disk_tooltip)
            self.row_disk_col.setToolTip(disk_tooltip)

            dgpu_tip = f"{gpu_name}\n• Tải GPU rời: {gpu_pct}%\n• Nhiệt độ: {gpu_temp}°C\n• VRAM: {vram_used:.2f}GB / {vram_total:.1f}GB ({vram_pct}%)"
            self.lbl_gpu_col.setToolTip(dgpu_tip)
            self.lbl_vram_col.setToolTip(f"Bộ nhớ đồ họa VRAM\nĐang dùng: {vram_used:.2f}GB / {vram_total:.1f}GB ({vram_pct}%)")
            if has_igpu:
                self.lbl_igpu_col.setToolTip(f"{igpu_name}\n• Tải card tích hợp: {igpu_pct}%")
        except Exception:
            pass

    # ==========================================
    # SYSTEM MONITOR (BACKGROUND WORKER THREAD)
    # ==========================================
    def start_system_monitor(self):
        """Khởi động Worker Thread cập nhật thông số hệ thống ngầm (Zero Micro-Stutter)"""
        self._last_stats_ts = time.monotonic()
        self.monitor_worker = SystemMonitorWorker(self)
        self.monitor_worker.stats_updated.connect(self._on_system_stats)
        self.monitor_worker.start(QThread.Priority.HighPriority)

        # Theo dõi thay đổi màn hình / driver hiển thị (khi tắt/bật xuất card rời)
        self._display_reinit_timer = QTimer(self)
        self._display_reinit_timer.setSingleShot(True)
        self._display_reinit_timer.timeout.connect(self._on_display_topology_changed)
        app = QApplication.instance()
        if app:
            for sig_name in ("screenAdded", "screenRemoved", "primaryScreenChanged"):
                sig = getattr(app, sig_name, None)
                if sig is not None:
                    try:
                        sig.connect(lambda *_: self._display_reinit_timer.start(450))
                    except Exception:
                        pass

        # Watchdog nhẹ 5s: tự phục hồi nếu worker bị kẹt handle NVML/PDH sau khi reset card rời
        self._monitor_watchdog = QTimer(self)
        self._monitor_watchdog.timeout.connect(self._check_monitor_alive)
        self._monitor_watchdog.start(5000)

    def _on_display_topology_changed(self):
        """Làm mới giao diện & handle đo GPU/PDH sau khi Windows đổi màn hình hoặc reset driver."""
        try:
            self.update()
            if hasattr(self, 'sys_frame') and self.sys_frame:
                self.sys_frame.update()
            if hasattr(self, 'monitor_worker') and self.monitor_worker and self.monitor_worker.isRunning():
                self.monitor_worker.request_reinit()
        except Exception:
            pass

    def _check_monitor_alive(self):
        """Tự động khởi động lại SystemMonitorWorker nếu bị treo quá 7 giây."""
        if (time.monotonic() - getattr(self, '_last_stats_ts', time.monotonic())) > 7.0:
            try:
                old_w = getattr(self, 'monitor_worker', None)
                if old_w:
                    try:
                        old_w.stats_updated.disconnect()
                    except Exception:
                        pass
                    old_w.stop()
                self._last_stats_ts = time.monotonic()
                self.monitor_worker = SystemMonitorWorker(self)
                self.monitor_worker.stats_updated.connect(self._on_system_stats)
                self.monitor_worker.start(QThread.Priority.HighPriority)
            except Exception:
                pass

    def _on_system_stats(self, data):
        """Slot nhận dữ liệu từ luồng con và cập nhật UI với chi phí < 0.05ms"""
        self._last_stats_ts = time.monotonic()
        self._last_stats = data
        self._apply_system_stats(data)

    # ==========================================
    # TOOL LOGIC (MULTI-PROCESS ISOLATION)
    # ==========================================
    def open_new_cao_tab(self):
        # Tìm số nhỏ nhất chưa dùng
        used = set()
        for i in range(self.tabs.count()):
            tip = self.tabs.tabToolTip(i)
            if tip.startswith("cao_"):
                try:
                    used.add(int(tip.split("_")[1]))
                except (ValueError, IndexError):
                    pass
        num = 1
        while num in used:
            num += 1
        tab_id = f"cao_{num}"
        self.open_tool(tab_id, f"Cào Truyện {num}", "TruyenScraperApp")

    def open_new_stv_tab(self):
        # Tìm số nhỏ nhất chưa dùng cho Cào STV
        used = set()
        for i in range(self.tabs.count()):
            tip = self.tabs.tabToolTip(i)
            if tip.startswith("stv_"):
                try:
                    used.add(int(tip.split("_")[1]))
                except (ValueError, IndexError):
                    pass
        num = 1
        while num in used:
            num += 1
        tab_id = f"stv_{num}"
        self.open_tool(tab_id, f"Cào STV {num}", "SangTacVietApp")

    def open_or_reuse_stv_tab(self, url: str, title: str = ""):
        """Nếu đã có tab Cào STV đang mở thì chuyển sang và truyền link, chưa có thì mở tab mới."""
        import json as _json
        cmd_line = f"CMD_FILL_STV:{_json.dumps({'url': url, 'title': title}, ensure_ascii=False)}"

        for i in range(self.tabs.count()):
            if self.tabs.tabToolTip(i).startswith("stv_"):
                if hasattr(self, 'content_stack'):
                    self.content_stack.setCurrentWidget(self.tabs)
                self.tabs.setCurrentIndex(i)
                self._update_active_sidebar_button(is_home=False, tab_id=self.tabs.tabToolTip(i))
                self._update_dashboard_tab_banner()
                self._activate_tab_keyboard(i)
                tab_w = self.tabs.widget(i)
                if tab_w and hasattr(tab_w, "send_ipc_line"):
                    tab_w.send_ipc_line(cmd_line)
                return

        self.open_new_stv_tab()
        tab_w = self.tabs.currentWidget()
        if tab_w and hasattr(tab_w, "send_ipc_line"):
            tab_w.send_ipc_line(cmd_line)

    def open_tool_with_search(self, tab_id: str, title: str, app_class_name: str, search_text: str = ""):
        """Mở (hoặc chuyển sang) tab tool bất kỳ và truyền từ khóa vào ô tìm kiếm của tool đó."""
        import json as _json
        self.open_tool(tab_id, title, app_class_name)
        if not search_text:
            return
        tab_w = self.tabs.currentWidget()
        if tab_w and hasattr(tab_w, "send_ipc_line"):
            cmd_line = f"CMD_FILL_SEARCH:{_json.dumps({'text': search_text}, ensure_ascii=False)}"
            tab_w.send_ipc_line(cmd_line)

    def open_tool(self, tab_id, title, app_class_name, insert_index=-1):
        # Nếu tab đã mở, chuyển sang tab đó và khôi phục ngay focus bàn phím
        for i in range(self.tabs.count()):
            if self.tabs.tabToolTip(i) == tab_id:
                if hasattr(self, 'content_stack'):
                    self.content_stack.setCurrentWidget(self.tabs)
                self.tabs.setCurrentIndex(i)
                self._update_active_sidebar_button(is_home=False, tab_id=tab_id)
                self._update_dashboard_tab_banner()
                self._activate_tab_keyboard(i)
                return

        if app_class_name not in TOOL_CONFIGS:
            QMessageBox.critical(self, "Lỗi Khởi Tạo", f"Không tìm thấy cấu hình công cụ: {app_class_name}")
            return

        module_name, class_name, is_heavy = TOOL_CONFIGS[app_class_name]

        try:
            # Tạo IsolatedTabContainer bọc tiến trình riêng biệt
            tab_container = IsolatedTabContainer(
                tab_id=tab_id,
                title=title,
                module_name=module_name,
                class_name=class_name,
                is_heavy=is_heavy,
                on_close_callback=lambda: self.close_tab_by_id(tab_id),
                parent_launcher=self
            )

            if insert_index >= 0:
                idx = self.tabs.insertTab(insert_index, tab_container, title)
            else:
                idx = self.tabs.addTab(tab_container, title)

            self.tabs.setTabToolTip(idx, tab_id)
            self.tabs.setCurrentIndex(idx)
            if hasattr(self, 'content_stack'):
                self.content_stack.setCurrentWidget(self.tabs)

            # Icon đóng ẩn mặc định (hiện lên khi rê chuột)
            close_btn = self.tabs.tabBar().tabButton(idx, self.tabs.tabBar().ButtonPosition.RightSide)
            if close_btn:
                close_btn.setIcon(self.close_icon_hidden)
                close_btn.setIconSize(QSize(14, 14))

            self.open_apps[tab_id] = tab_container
            self._update_active_sidebar_button(is_home=False, tab_id=tab_id)
            self._update_dashboard_tab_banner()

        except Exception as e:
            QMessageBox.critical(self, "Lỗi Khởi Tạo", f"Không thể mở công cụ {title}: {e}")

    def close_tab_by_id(self, tab_id):
        for i in range(self.tabs.count()):
            if self.tabs.tabToolTip(i) == tab_id:
                self.close_tab(i)
                break

    def eventFilter(self, obj, event):
        """Hiển thị/Ẩn nút đóng tab khi rê chuột trên TabBar (Không can thiệp sự kiện phím/chuột)"""
        try:
            if hasattr(self, 'tabs') and obj == self.tabs.tabBar():
                if event.type() in (QEvent.Type.MouseMove, QEvent.Type.HoverMove):
                    pos = event.position().toPoint() if hasattr(event, 'position') else event.pos()
                    tab_idx = self.tabs.tabBar().tabAt(pos)
                    if tab_idx != self._hovered_tab:
                        # Ẩn nút tab cũ an toàn
                        if 0 <= self._hovered_tab < self.tabs.count():
                            try:
                                old_btn = self.tabs.tabBar().tabButton(self._hovered_tab, self.tabs.tabBar().ButtonPosition.RightSide)
                                if old_btn:
                                    old_btn.setIcon(self.close_icon_hidden)
                            except Exception:
                                pass
                        # Hiện nút tab mới
                        self._hovered_tab = tab_idx
                        if 0 <= tab_idx < self.tabs.count():
                            try:
                                new_btn = self.tabs.tabBar().tabButton(tab_idx, self.tabs.tabBar().ButtonPosition.RightSide)
                                if new_btn:
                                    new_btn.setIcon(self.close_icon_visible)
                            except Exception:
                                pass
                elif event.type() == QEvent.Type.Leave:
                    if 0 <= self._hovered_tab < self.tabs.count():
                        try:
                            old_btn = self.tabs.tabBar().tabButton(self._hovered_tab, self.tabs.tabBar().ButtonPosition.RightSide)
                            if old_btn:
                                old_btn.setIcon(self.close_icon_hidden)
                        except Exception:
                            pass
                    self._hovered_tab = -1
        except Exception:
            pass
        return super().eventFilter(obj, event)

    @staticmethod
    def _direct_unload_lm_studio(timeout=0.8):
        """Truy vấn REST API LM Studio trực tiếp qua thư viện chuẩn urllib và dỡ toàn bộ model khỏi GPU VRAM (0 MB) siêu tốc"""
        try:
            import urllib.request
            import json
            req = urllib.request.Request("http://127.0.0.1:1234/api/v1/models")
            with urllib.request.urlopen(req, timeout=min(timeout, 0.6)) as resp:
                data = json.loads(resp.read().decode())
                for m in data.get("models", []):
                    for inst in m.get("loaded_instances", []):
                        iid = inst.get("id") or m.get("key")
                        if iid:
                            payload = json.dumps({"instance_id": iid}).encode()
                            post_req = urllib.request.Request(
                                "http://127.0.0.1:1234/api/v1/models/unload",
                                data=payload,
                                headers={"Content-Type": "application/json"}
                            )
                            try:
                                with urllib.request.urlopen(post_req, timeout=timeout) as _:
                                    pass
                            except Exception:
                                pass
        except Exception:
            pass

    def trigger_ai_unload_async(self):
        """Giải phóng hoàn toàn mô hình AI khỏi VRAM GPU trong luồng ngầm bất đồng bộ (0ms UI lag)"""
        import threading
        threading.Thread(target=lambda: self._direct_unload_lm_studio(timeout=1.2), daemon=True).start()

    def trigger_ai_unload_sync(self, timeout=0.8):
        """Dỡ AI khỏi VRAM ngay lập tức trước khi Launcher thoát hoàn toàn"""
        self._direct_unload_lm_studio(timeout=timeout)

    def go_home(self):
        """Chuyển về màn hình Trang Chủ (Dashboard) mà không làm ảnh hưởng các tab đang chạy"""
        self._cancel_delayed_tab_focus()
        if hasattr(self, 'tabs'):
            for i in range(self.tabs.count()):
                w = self.tabs.widget(i)
                if isinstance(w, IsolatedTabContainer) or hasattr(w, 'detach_input_queue'):
                    w.detach_input_queue()

        if hasattr(self, 'content_stack'):
            self.content_stack.setCurrentWidget(self.dashboard_view)
            self._update_active_sidebar_button(is_home=True)
            self._update_dashboard_tab_banner()

    def return_to_active_tab(self):
        """Quay lại tab đang làm việc từ màn hình Dashboard"""
        if hasattr(self, 'tabs') and self.tabs.count() > 0:
            if hasattr(self, 'content_stack'):
                self.content_stack.setCurrentWidget(self.tabs)
                current_idx = self.tabs.currentIndex()
                if 0 <= current_idx < self.tabs.count():
                    self._on_tab_changed(current_idx)
                    self._activate_tab_keyboard(current_idx)

    def _update_dashboard_tab_banner(self):
        """Cập nhật thông tin banner tab đang mở trên Dashboard"""
        if not hasattr(self, 'banner_active_tabs') or not hasattr(self, 'tabs'):
            return
        count = self.tabs.count()
        if count == 0:
            self.banner_active_tabs.hide()
        else:
            current_idx = self.tabs.currentIndex()
            active_name = self.tabs.tabText(current_idx) if 0 <= current_idx < count else "Đang chạy"
            if hasattr(self, 'lbl_active_tabs_info'):
                self.lbl_active_tabs_info.setText(f"Đang có {count} công cụ đang mở (Đang xem: '{active_name}'). Bấm vào đây để tiếp tục làm việc")
            self.banner_active_tabs.show()

    def _update_active_sidebar_button(self, is_home=False, tab_id=None):
        """Cập nhật trạng thái active trực quan trên thanh điều hướng sidebar"""
        if not hasattr(self, 'tool_buttons'):
            return

        if hasattr(self, 'btn_home'):
            self.btn_home.setProperty("active", is_home)
            self.btn_home.style().unpolish(self.btn_home)
            self.btn_home.style().polish(self.btn_home)

        for key, btn in self.tool_buttons.items():
            if key == "home":
                continue
            is_active = False
            if not is_home and tab_id is not None:
                if key == tab_id or (key in ("cao", "stv") and str(tab_id).startswith(f"{key}_")):
                    is_active = True
            btn.setProperty("active", is_active)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def close_tab(self, index):
        """Yêu cầu tool kiểm tra trạng thái trước khi đóng tab; nếu tool đang làm dở thì hỏi duyệt trên Launcher."""
        if index < 0 or index >= self.tabs.count():
            return

        widget = self.tabs.widget(index)
        if widget is None:
            return

        if isinstance(widget, IsolatedTabContainer):
            widget.request_close(
                lambda can_close, payload, timed_out, w=widget: self._on_close_decision(w, can_close, payload, timed_out)
            )
        else:
            self._execute_close_tab(widget)

    def _on_close_decision(self, widget, can_close: bool, payload=None, timed_out: bool = False):
        """Xử lý phản hồi từ tool sau khi hỏi đóng tab (OK -> đóng ngay, BUSY/Timeout -> hiện thông báo duyệt)."""
        try:
            if sip.isdeleted(widget):
                return
        except Exception:
            return

        index = self.tabs.indexOf(widget)
        if index < 0:
            return

        tab_title = self.tabs.tabText(index)

        if can_close:
            self._execute_close_tab(widget)
            return

        if timed_out:
            ans = QMessageBox.warning(
                self,
                "Công cụ không phản hồi",
                f"Tab '{tab_title}' không phản hồi yêu cầu đóng (có thể đang xử lý nặng hoặc bị treo).\n\nBạn có muốn đóng cưỡng bức tab này không?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ans == QMessageBox.StandardButton.Yes:
                self._execute_close_tab(widget)
            return

        payload = payload or {}
        dlg_title = payload.get("title") or f"Xác nhận đóng {tab_title}"
        dlg_msg = payload.get("message") or (
            f"Công cụ '{tab_title}' đang có tác vụ chạy dở.\n\nBạn có chắc chắn muốn dừng và đóng tab không?"
        )
        ans = QMessageBox.warning(
            self,
            dlg_title,
            dlg_msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans == QMessageBox.StandardButton.Yes:
            self._execute_close_tab(widget)

    def _execute_close_tab(self, widget):
        """Đóng tab thực sự và giải phóng tài nguyên an toàn tuyệt đối"""
        if getattr(self, '_is_closing_tab_lock', False):
            return
        self._is_closing_tab_lock = True
        self._cancel_delayed_tab_focus()
        try:
            try:
                if sip.isdeleted(widget):
                    return
            except Exception:
                return

            index = self.tabs.indexOf(widget)
            if index < 0 or index >= self.tabs.count():
                return

            tab_id = self.tabs.tabToolTip(index)
            tab_title = self.tabs.tabText(index)

            # Reset ngay lập tức trạng thái hover để tránh eventFilter gọi trên tab đang gỡ
            self._hovered_tab = -1

            # Nếu đóng tab Sửa Lỗi, kích hoạt dỡ AI model khỏi VRAM ngay lập tức
            if tab_id == "sua" or "sửa lỗi" in str(tab_title).lower():
                self.trigger_ai_unload_async()

            # Đóng tiến trình con bất đồng bộ an toàn
            if isinstance(widget, IsolatedTabContainer):
                widget.close_process()

            self.open_apps.pop(tab_id, None)

            # Khóa signals của tabs trong nhịp removeTab để chống cascade event & re-entrancy
            self.tabs.blockSignals(True)
            try:
                self.tabs.removeTab(index)
            finally:
                self.tabs.blockSignals(False)

            widget.deleteLater()
            print(f"⏹️ [AUDIO YT] Đã đóng tab '{tab_title}'.", flush=True)

            if hasattr(self, 'content_stack') and self.tabs.count() == 0:
                self.go_home()
            else:
                self._update_dashboard_tab_banner()
                if self.tabs.count() > 0:
                    current_idx = self.tabs.currentIndex()
                    if 0 <= current_idx < self.tabs.count():
                        self._update_active_sidebar_button(is_home=False, tab_id=self.tabs.tabToolTip(current_idx))
                        self._activate_tab_keyboard(current_idx)
        finally:
            self._is_closing_tab_lock = False

    def _on_tab_bar_clicked(self, index):
        """Khi bấm vào tiêu đề tab trên TabBar (kể cả tab đang chọn), lập tức kích hoạt lại bàn phím"""
        if 0 <= index < self.tabs.count():
            self._activate_tab_keyboard(index)

    def _on_tab_changed(self, index):
        """Khi chuyển tab, kích hoạt focus bất đồng bộ tức thì mà không block Launcher"""
        # 1. Ngắt Scoped Input Queue của tất cả các tab nền khác
        if hasattr(self, 'tabs'):
            for i in range(self.tabs.count()):
                if i != index:
                    w = self.tabs.widget(i)
                    if isinstance(w, IsolatedTabContainer) or hasattr(w, 'detach_input_queue'):
                        w.detach_input_queue()

        # 2. Kích hoạt tab được chọn
        if 0 <= index < self.tabs.count():
            self._activate_tab_keyboard(index)
            tab_id = self.tabs.tabToolTip(index)
            self._update_active_sidebar_button(is_home=False, tab_id=tab_id)
            self._update_dashboard_tab_banner()
        elif self.tabs.count() == 0:
            self._update_active_sidebar_button(is_home=True)
            self._update_dashboard_tab_banner()

    def _cancel_delayed_tab_focus(self):
        """Hủy timer kích hoạt focus trễ nếu người dùng đã chuyển sang thao tác khác trên Launcher"""
        timer = getattr(self, '_focus_delay_timer', None)
        if timer is not None:
            try:
                if not sip.isdeleted(timer):
                    timer.stop()
            except Exception:
                pass

    def _is_pointer_on_launcher_chrome(self) -> bool:
        """Kiểm tra con trỏ chuột có đang nằm trên Sidebar hoặc TabBar của Launcher hay không"""
        try:
            pos = QCursor.pos()
            w_under = QApplication.widgetAt(pos)
            if w_under is not None:
                if hasattr(self, 'sidebar') and (w_under is self.sidebar or self.sidebar.isAncestorOf(w_under)):
                    return True
                if hasattr(self, 'tabs'):
                    tab_bar = self.tabs.tabBar()
                    if w_under is tab_bar or tab_bar.isAncestorOf(w_under):
                        return True
        except Exception:
            pass
        return False

    def _activate_tab_keyboard(self, index):
        """Kích hoạt và đưa bàn phím vào tab được chọn tức thời (Zero-blocking & Safe SIP check)"""
        if index < 0 or index >= self.tabs.count():
            return
        self._cancel_delayed_tab_focus()
        widget = self.tabs.widget(index)
        if isinstance(widget, IsolatedTabContainer):
            widget.activate_tab_focus()

            def safe_delayed_focus(w_target=widget):
                try:
                    if sip.isdeleted(w_target) or getattr(w_target, 'is_closing', False):
                        return
                    if QApplication.mouseButtons() != Qt.MouseButton.NoButton or self._is_pointer_on_launcher_chrome():
                        return
                    if hasattr(self, 'content_stack') and self.content_stack.currentWidget() != self.tabs:
                        return
                    if self.tabs.currentWidget() is not w_target:
                        return
                    w_target.activate_tab_focus()
                except Exception:
                    pass

            if getattr(self, '_focus_delay_timer', None) is None or sip.isdeleted(self._focus_delay_timer):
                self._focus_delay_timer = QTimer(self)
                self._focus_delay_timer.setSingleShot(True)
            try:
                self._focus_delay_timer.timeout.disconnect()
            except Exception:
                pass
            self._focus_delay_timer.timeout.connect(safe_delayed_focus)
            self._focus_delay_timer.start(60)

    def changeEvent(self, event):
        """Khi Launcher nhận sự kiện thay đổi trạng thái từ OS"""
        super().changeEvent(event)
        if event.type() == QEvent.Type.ActivationChange:
            if self.isActiveWindow():
                if QApplication.mouseButtons() != Qt.MouseButton.NoButton or self._is_pointer_on_launcher_chrome():
                    return
                if hasattr(self, 'content_stack') and hasattr(self, 'tabs'):
                    if self.content_stack.currentWidget() == self.tabs and self.tabs.count() > 0:
                        curr_idx = self.tabs.currentIndex()
                        if 0 <= curr_idx < self.tabs.count():
                            self._activate_tab_keyboard(curr_idx)

    def keyPressEvent(self, event):
        """Hỗ trợ phím tắt chuyển tab bằng bàn phím (Ctrl+Tab / Ctrl+Shift+Tab)"""
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            count = self.tabs.count()
            if count > 1:
                curr = self.tabs.currentIndex()
                if event.key() == Qt.Key.Key_Tab:
                    self.tabs.setCurrentIndex((curr + 1) % count)
                    return
        elif event.modifiers() == (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier):
            count = self.tabs.count()
            if count > 1:
                curr = self.tabs.currentIndex()
                if event.key() in (Qt.Key.Key_Backtab, Qt.Key.Key_Tab):
                    self.tabs.setCurrentIndex((curr - 1 + count) % count)
                    return
        super().keyPressEvent(event)

    def confirm_exit(self):
        if self.tabs.count() > 0:
            ans = QMessageBox.warning(
                self, "CẢNH BÁO",
                f"Đang có {self.tabs.count()} công cụ đang mở.\nNếu đang chạy Auto/Xuất Audio, chúng sẽ bị dừng đột ngột!\n\nBạn có chắc chắn muốn thoát?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if ans == QMessageBox.StandardButton.No:
                return
        self._force_close = True
        self.close()

    def _query_all_tabs_close_status(self, timeout_ms: int = 1800):
        """Hỏi trạng thái đóng của tất cả các tab đang mở trước khi thoát Launcher."""
        tab_widgets = []
        for i in range(self.tabs.count()):
            w = self.tabs.widget(i)
            if isinstance(w, IsolatedTabContainer):
                tab_widgets.append((self.tabs.tabText(i), w))

        if not tab_widgets:
            return []

        from PyQt6.QtCore import QEventLoop
        results = {}
        loop = QEventLoop(self)

        def on_reply(tab_title, w_ref, can_close, payload, timed_out):
            results[w_ref] = (tab_title, can_close, payload, timed_out)
            if len(results) >= len(tab_widgets) and loop.isRunning():
                loop.quit()

        safety_timer = QTimer(self)
        safety_timer.setSingleShot(True)
        safety_timer.timeout.connect(loop.quit)
        safety_timer.start(timeout_ms + 300)

        for tab_title, w in tab_widgets:
            w.request_close(
                lambda cc, pl, to, t=tab_title, wr=w: on_reply(t, wr, cc, pl, to),
                timeout_ms=timeout_ms,
            )

        if len(results) < len(tab_widgets):
            loop.exec()
        safety_timer.stop()

        busy_tabs = []
        for tab_title, w in tab_widgets:
            if w in results:
                _, can_close, payload, timed_out = results[w]
                if not can_close:
                    busy_tabs.append((tab_title, payload or {}, timed_out))
            else:
                busy_tabs.append((tab_title, {}, True))
        return busy_tabs

    def closeEvent(self, event):
        if not getattr(self, '_force_close', False) and self.tabs.count() > 0:
            busy_tabs = self._query_all_tabs_close_status(timeout_ms=1800)
            if busy_tabs:
                lines = []
                for t_title, payload, timed_out in busy_tabs:
                    if timed_out:
                        lines.append(f"• {t_title}: Không phản hồi (đang xử lý nặng hoặc bị treo).")
                    else:
                        short_msg = (payload.get("message") or "Đang có tác vụ chạy dở.").splitlines()[0]
                        lines.append(f"• {t_title}: {short_msg}")
                ans = QMessageBox.warning(
                    self,
                    "Xác Nhận Thoát AudioYT",
                    "Các công cụ sau đang có tác vụ hoạt động:\n\n"
                    + "\n".join(lines)
                    + "\n\nBạn có chắc chắn muốn DỪNG TẤT CẢ, dọn dẹp và thoát Launcher không?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if ans == QMessageBox.StandardButton.No:
                    event.ignore()
                    return

        # Khóa UI và báo trạng thái đang dọn dẹp tất cả tool trước khi tắt Launcher
        try:
            self.setEnabled(False)
            self.setWindowTitle("⏳ Đang tắt và dọn dẹp tất cả công cụ...")
        except Exception:
            pass

        # 1. Dừng System Monitor Worker an toàn
        if hasattr(self, 'monitor_worker') and self.monitor_worker:
            self.monitor_worker.stop()

        # 2. Gửi lệnh đóng tới tất cả các tab công cụ đang mở
        for i in reversed(range(self.tabs.count())):
            widget = self.tabs.widget(i)
            if isinstance(widget, IsolatedTabContainer):
                widget.close_process()
            self.tabs.removeTab(i)

        # 3. Đợi tất cả các tiến trình con tự dọn dẹp & thoát hoàn toàn rồi mới tắt Launcher (tối đa 6s)
        import time as _time
        from PyQt6.QtCore import QEventLoop
        deadline = _time.monotonic() + 6.0
        while _time.monotonic() < deadline:
            alive_procs = [
                p for p in list(_TERMINATING_PROCESSES)
                if not sip.isdeleted(p) and p.state() != QProcess.ProcessState.NotRunning
            ]
            if not alive_procs:
                break
            QApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents, 30)
            _time.sleep(0.03)

        # 4. Cưỡng chế kết liễu cả cây tiến trình nếu còn tiến trình bị treo quá 6s
        for p in list(_TERMINATING_PROCESSES):
            try:
                if not sip.isdeleted(p):
                    for sig in (p.readyReadStandardOutput, p.readyReadStandardError, p.started, p.finished, p.errorOccurred):
                        try:
                            sig.disconnect()
                        except Exception:
                            pass
                    if p.state() != QProcess.ProcessState.NotRunning:
                        pid = p.processId()
                        if pid:
                            try:
                                import psutil
                                parent_p = psutil.Process(pid)
                                for ch in parent_p.children(recursive=True):
                                    try:
                                        ch.kill()
                                    except Exception:
                                        pass
                            except Exception:
                                pass
                        p.kill()
                        p.waitForFinished(200)
                    if not sip.isdeleted(p):
                        p.deleteLater()
            except Exception:
                pass
        _TERMINATING_PROCESSES.clear()

        # 5. Giải phóng triệt để mô hình AI khỏi VRAM GPU LM Studio (0 MB VRAM)
        self.trigger_ai_unload_sync(timeout=0.8)

        print("⏹️ [AUDIO YT] Đã tắt toàn bộ hệ thống AudioYT an toàn.", flush=True)
        event.accept()
        QApplication.instance().quit()



# =====================================================================
# MODULE: main.py
# =====================================================================

# -*- coding: utf-8 -*-
"""
AudioYT - Module Khởi Chạy Trung Tâm (AudioYT Launcher Main)
Quản lý các tool độc lập trong tiến trình cô lập (Process Isolation) trên PyQt6.
Đường dẫn: tools/audioyt/main.py
"""
import os
import sys

try:
    if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

import argparse
import psutil
from PyQt6.QtWidgets import QApplication

# Thiết lập đường dẫn tìm kiếm module
_current_dir = os.path.dirname(os.path.abspath(__file__))               # tools/audioyt
_tools_dir = os.path.dirname(_current_dir)                             # tools
_root_dir = os.path.dirname(_tools_dir)                                # AudioTY root
_core_dir = os.path.join(_root_dir, "core")

for p in [_root_dir, _tools_dir, _current_dir, _core_dir]:
    if os.path.exists(p) and p not in sys.path:
        sys.path.insert(0, p)


def main():
    # Đọc hồ sơ phần cứng tĩnh 1 lần ở Master Launcher và truyền xuống các tool con qua env
    is_host_mode = ("--host-tool" in sys.argv)
    hw_prof = {}
    try:
        from core.hw_profile import export_hw_profile_to_env, get_static_hw_profile
        hw_prof = get_static_hw_profile() if is_host_mode else export_hw_profile_to_env()
    except Exception:
        hw_prof = {}

    # Ghim tiến trình UI PyQt6 sang iGPU nếu máy có 2 GPU để tiết kiệm VRAM card rời
    try:
        from tools.xuatamthanh.cauhinh.thietlap import SYS_CFG
        if SYS_CFG.get("GPU_ISOLATE_PIN_UI_IGPU", True):
            from tools.xuatamthanh.cauhinh.gpu_display_optimizer import detect_dxgi_gpus, pin_executables_to_igpu
            has_dual = hw_prof.get("has_dual_gpu") if hw_prof else detect_dxgi_gpus().get("has_dual_gpu")
            if has_dual:
                pin_executables_to_igpu()
    except Exception:
        pass

    # 1. Chế độ chạy công cụ con độc lập (Isolated Tool Host)
    if is_host_mode:
        parser = argparse.ArgumentParser(description="AudioYT Tool Host")
        parser.add_argument("--host-tool", action="store_true", help="Chế độ host tiến trình con")
        parser.add_argument("--module", required=True, help="Tên module")
        parser.add_argument("--cls", required=True, help="Tên class")
        parser.add_argument("--theme", default=None, help="Theme khởi động cố định ('dark' hoặc 'light')")
        parser.add_argument("--low-priority", action="store_true", help="Ưu tiên CPU thấp")
        args, _ = parser.parse_known_args()
        run_hosted_tool(args.module, args.cls, args.low_priority, startup_theme=args.theme)
    else:
        # 2. Chế độ chạy Trung tâm Điều khiển Master Launcher
        try:
            p = psutil.Process(os.getpid())
            p.nice(psutil.ABOVE_NORMAL_PRIORITY_CLASS)
        except Exception:
            pass

        app = QApplication(sys.argv)
        app.setStyle("Fusion")
        try:
            pass
            apply_theme_to_app(app, is_launcher=True)
        except Exception:
            pass
        try:
            pass
            install_popup_auto_center()
        except Exception:
            pass
        window = AudioYTLauncher()
        window.show()
        sys.exit(app.exec())

if __name__ == "__main__":
    main()
