# -*- coding: utf-8 -*-
"""主窗口：三 Tab GUI（查找资源 / 编辑图片 / 更换操作）"""

import os
import re
import sys
import json
import time
import threading
import queue

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QFileDialog, QMessageBox, QProgressBar, QLabel, QPushButton,
    QGroupBox, QLineEdit, QAbstractItemView,
    QPlainTextEdit, QSlider, QSpinBox, QRadioButton, QButtonGroup,
    QSizePolicy, QTextBrowser, QDialog, QFrame,
    QComboBox, QCheckBox, QInputDialog, QGridLayout,
    QTextEdit, QAbstractSpinBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QRect, QPoint, QTimer, QUrl, QEvent
from PyQt5.QtGui import (
    QFont, QColor, QPixmap, QImage, QPainter, QPen, QTextCursor, QIcon,
    QDesktopServices
)
from PIL import Image

from .constants import (
    APP_VERSION,
    EXCLUDED_ASSET_NAMES, IMAGE_ICON, IMAGE_EASTEREGG,
)
from .paths import resource_path, user_data_dir, cache_dir, program_dir, find_container_dir
from .debug import debug_log, is_debug_enabled
from .debug_panel import create_debug_resize_panel, apply_debug_resize
from .win32_tools import (
    find_game_window, set_game_window_resolution, is_game_running,
    user32, HAS_WIN32, WindowCapture,
)
from .unity import PkgFile, preload_unitypy
from .pkg_ops import PkgSearchThread, apply_changes
from .image_crop import (
    ImageCropWidget, ClickableLabel,
    CARD_WIDTH, CARD_HEIGHT, AVATAR_WIDTH, AVATAR_HEIGHT,
    THUMB_MIN_SIZE, THUMB_MAX_SIZE, draw_preview_border,
)
from .info_dialogs import show_tutorial_dialog, show_faq_dialog, show_about_dialog
from .i18n import (
    t, get_card_steps, get_avatar_steps, get_language,
)
from . import pkg_ops
from . import presets as preset_store


def _btn_style(bg, hover, padding="6px 12px", font_size=None, pressed=None, disabled=False):
    """生成按钮 QSS 样式字符串，消除重复的内联样式定义"""
    parts = [f"QPushButton {{ background-color: {bg}; color: white; font-weight: bold; "
             f"padding: {padding}; border-radius: 4px;"]
    if font_size:
        parts.append(f" font-size: {font_size};")
    parts.append(" }")
    parts.append(f" QPushButton:hover {{ background-color: {hover}; }}")
    if pressed:
        parts.append(f" QPushButton:pressed {{ background-color: {pressed}; }}")
    if disabled:
        parts.append(" QPushButton:disabled { background-color: #95a5a6; }")
    return "".join(parts)


_ADJ_BTN_STYLE = (
    "QPushButton { background-color: #444; color: #ddd; font-weight: bold; "
    "padding: 1px 4px; border-radius: 2px; min-width: 16px; max-width: 20px; font-size: 11px; }"
    "QPushButton:hover { background-color: #666; }"
)

_THUMB_DEFAULT_QSS = "border: 1px solid #555; background: #333;"
_THUMB_HOVER_QSS = "border: 1px solid #16a085; background: #333;"
_CTRL_PANEL_MAX_WIDTH = 360


def _write_json_atomic(path, data):
    """原子写入 JSON：先写同目录临时文件并 fsync，再 os.replace，避免中断留下半截配置"""
    tmp_path = path + '.tmp'
    try:
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
        return True
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


class _PresetComboBox(QComboBox):
    """预设下拉框：额外发出 popup_hidden 信号，便于退出悬停预览。"""
    popup_hidden = pyqtSignal()

    def hidePopup(self):
        super().hidePopup()
        self.popup_hidden.emit()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        title = f"{t('app_title_prefix')}{APP_VERSION}"
        if is_debug_enabled():
            title += " [debug mode]"
        self.setWindowTitle(title)
        self.setWindowIcon(QIcon(resource_path(os.path.join('image', IMAGE_ICON))))
        self.setMinimumSize(800, 640)
        self.resize(800, 600)

        self._pkg_files = []
        self._presets = []
        self._edit_tab_index = 1
        self._preset_hover_active = False
        self._preset_hover_row = -1
        self._preset_thumb_cache = {}
        self._current_source_path = ''
        # 持久化数据放用户目录，裁剪缓存放系统临时目录
        data_dir = user_data_dir()
        self._config_path = os.path.join(data_dir, 'config.json')
        self._bak_dir = os.path.join(data_dir, 'bak')
        self._cache_dir = cache_dir()
        self._search_thread = None
        self._search_stage = None
        self._search_candidates_count = 0
        self._apply_thread = None
        self._apply_msg_queue = None
        self._apply_poll_timer = None
        self._preview_dialog = None
        self._color_preview_dialog = None
        self._restart_cmd = None
        self._cleanup_done = False
        self._cleanup_result = (0, [])
        self._found_results = []
        self._found_keys = set()
        self._card_result = None
        self._avatar_result = None
        self._card_cache_path = None
        self._avatar_cache_path = None
        self._target_pkg_info = {}
        self._last_preview_source = None

        # 交互状态
        self._current_steps = None
        self._current_step_index = 0
        self._game_hwnd = 0
        self._manual_game_hwnd = 0
        self._manual_process_name = ''
        self._manual_pid = 0
        self._manual_window_title = ''
        self._current_workflow_name = ''

        # 退出确认开关（_load_config 中会从配置读取覆盖）
        self._confirm_on_exit = True

        # 窗口捕获
        self._window_capture = WindowCapture(self)
        self._window_capture.on_captured = self._on_window_captured
        self._window_capture.on_cancel = self._on_capture_cancelled

        self._setup_ui()
        debug_log("UI初始化完成")
        # 应用级事件过滤器：编辑页的方向键统一用于微调蓝色选框（焦点在滑块/按钮上时也生效）
        QApplication.instance().installEventFilter(self)
        self._refresh_preset_combo()
        self._load_config()

        self._game_check_timer = QTimer(self)
        self._game_check_timer.timeout.connect(self._check_game_process)
        self._game_check_timer.start(3000)
        debug_log("游戏进程监测定时器已启动(3秒间隔)")

    # ==================== UI 构建 ====================

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(6)

        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #555;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 14px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
            }
            QTabWidget::pane {
                border: 1px solid #555;
                border-radius: 4px;
            }
            QTabBar::tab {
                padding: 6px 16px;
                margin-right: 2px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
            QTabBar::tab:selected {
                background: #3a3a3a;
                color: #fff;
            }
            QProgressBar {
                border: 1px solid #555;
                border-radius: 4px;
                text-align: center;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #3498db, stop:1 #2ecc71);
                border-radius: 3px;
            }
        """)

        top_layout = QHBoxLayout()
        top_layout.setSpacing(6)

        lbl_dir = QLabel(t('game_dir_label'))
        lbl_dir.setStyleSheet("font-weight: bold; font-size: 12px;")
        top_layout.addWidget(lbl_dir)
        self.game_path_edit = QLineEdit()
        self.game_path_edit.setPlaceholderText(t('placeholder_game_path'))
        self.game_path_edit.setReadOnly(True)
        self.game_path_edit.setStyleSheet("padding: 4px; border-radius: 4px;")
        top_layout.addWidget(self.game_path_edit, 1)

        self.btn_browse = QPushButton(t('btn_select_dir'))
        self.btn_browse.setStyleSheet(_btn_style("#34495e", "#2c3e50"))
        self.btn_browse.clicked.connect(self._browse_game_path)
        top_layout.addWidget(self.btn_browse)

        # 顶部功能按钮宽度按当前语言文本自适应（固定宽度会在英文/日文下截断文字）
        self.btn_restore = QPushButton(t('btn_restore'))
        self.btn_restore.setStyleSheet(_btn_style("#e74c3c", "#c0392b", font_size="13px", pressed="#a93226"))
        self.btn_restore.clicked.connect(self._restore_backup)
        top_layout.addWidget(self.btn_restore)

        btn_tutorial = QPushButton(t('btn_tutorial'))
        btn_tutorial.setStyleSheet(_btn_style("#3498db", "#2980b9", padding="6px 12px"))
        btn_tutorial.clicked.connect(lambda: show_tutorial_dialog(self))
        top_layout.addWidget(btn_tutorial)

        btn_faq = QPushButton(t('btn_faq'))
        btn_faq.setStyleSheet(_btn_style("#e67e22", "#d35400", padding="6px 12px"))
        btn_faq.clicked.connect(lambda: show_faq_dialog(self))
        top_layout.addWidget(btn_faq)

        self.btn_settings = QPushButton(t('btn_settings'))
        self.btn_settings.setStyleSheet(_btn_style("#9b59b6", "#8e44ad", padding="6px 12px"))
        self.btn_settings.clicked.connect(self._show_settings_dialog)
        top_layout.addWidget(self.btn_settings)

        main_layout.addLayout(top_layout)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        self._setup_search_tab()
        self._setup_image_edit_tab()
        self._setup_apply_tab()

        self.tabs.setTabEnabled(1, False)
        self.tabs.setTabEnabled(2, False)

        self.status_label = QLabel(t('status_ready'))
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(18)
        bottom_layout = QHBoxLayout()
        bottom_layout.addWidget(self.progress_bar, 1)
        bottom_layout.addWidget(self.status_label, 1)
        main_layout.addLayout(bottom_layout)

    def _create_slider_row(self, label_text, val_min, val_max, default_val, val_min_width=28):
        """创建带 +/-/R 按钮的滑块行，返回 (slider, val_label, row_layout)"""
        slider = QSlider(Qt.Horizontal)
        slider.setRange(val_min, val_max)
        slider.setValue(default_val)

        # 滑块拖动时在鼠标位置显示当前值的气泡提示
        def _show_value_tooltip(value):
            from PyQt5.QtWidgets import QToolTip
            # 在滑块手柄位置显示气泡
            # slider.rect() 中心高度，水平位置按值占比估算
            slider_rect = slider.rect()
            if val_max > val_min:
                ratio = (value - val_min) / (val_max - val_min)
            else:
                ratio = 0.5
            handle_x = int(slider_rect.x() + ratio * slider_rect.width())
            handle_y = slider.rect().y() - 10
            pos = slider.mapToGlobal(QPoint(handle_x, handle_y))
            QToolTip.showText(pos, str(value), slider)

        slider.sliderMoved.connect(_show_value_tooltip)

        row = QHBoxLayout()
        row.addWidget(QLabel(label_text))
        val_label = QLabel(str(default_val))
        val_label.setMinimumWidth(val_min_width)
        row.addWidget(val_label)
        row.addStretch()

        btn_reset = QPushButton("R")
        btn_reset.setStyleSheet(_ADJ_BTN_STYLE)
        btn_reset.setToolTip(t('tooltip_reset_default'))
        btn_reset.clicked.connect(lambda: slider.setValue(default_val))
        row.addWidget(btn_reset)

        btn_minus = QPushButton("-")
        btn_minus.setStyleSheet(_ADJ_BTN_STYLE)
        btn_minus.clicked.connect(lambda: slider.setValue(slider.value() - 1))
        row.addWidget(btn_minus)

        btn_plus = QPushButton("+")
        btn_plus.setStyleSheet(_ADJ_BTN_STYLE)
        btn_plus.clicked.connect(lambda: slider.setValue(slider.value() + 1))
        row.addWidget(btn_plus)

        return slider, val_label, row

    def _setup_search_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        mode_group = QGroupBox(t('group_search_mode'))
        mode_layout = QHBoxLayout()
        self.radio_quick = QRadioButton(t('radio_quick'))
        self.radio_deep = QRadioButton(t('radio_full'))
        self.radio_quick.setChecked(True)
        mode_btn_group = QButtonGroup(self)
        mode_btn_group.addButton(self.radio_quick)
        mode_btn_group.addButton(self.radio_deep)
        mode_layout.addWidget(self.radio_quick)
        mode_layout.addWidget(self.radio_deep)
        mode_layout.addWidget(QLabel(t('label_quick_n')))
        self.quick_n_spin = QSpinBox()
        self.quick_n_spin.setRange(1, 20)
        self.quick_n_spin.setValue(2)
        mode_layout.addWidget(self.quick_n_spin)
        mode_layout.addStretch()
        mode_group.setLayout(mode_layout)
        layout.addWidget(mode_group)

        btn_layout = QHBoxLayout()
        self.btn_scan = QPushButton(t('btn_scan'))
        self.btn_scan.setStyleSheet(_btn_style("#34495e", "#2c3e50", padding="6px 14px"))
        self.btn_scan.clicked.connect(self._scan_pkg_files)
        btn_layout.addWidget(self.btn_scan)
        self.btn_search = QPushButton(t('btn_search'))
        self.btn_search.setEnabled(False)
        self.btn_search.setStyleSheet(_btn_style("#27ae60", "#219a52", padding="6px 14px", disabled=True))
        self.btn_search.clicked.connect(self._do_search)
        btn_layout.addWidget(self.btn_search)
        self.btn_stop = QPushButton(t('btn_stop'))
        self.btn_stop.setEnabled(False)
        self.btn_stop.setStyleSheet(_btn_style("#e74c3c", "#c0392b", padding="6px 14px", disabled=True))
        self.btn_stop.clicked.connect(self._stop_search)
        btn_layout.addWidget(self.btn_stop)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        self.search_log = QPlainTextEdit()
        self.search_log.setReadOnly(True)
        self.search_log.setMaximumHeight(80)
        layout.addWidget(self.search_log)

        self.result_table = QTableWidget()
        self.result_table.setColumnCount(4)
        self.result_table.setHorizontalHeaderLabels([t('col_pkg'), t('col_type'), t('col_name'), t('col_usage')])
        self.result_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.result_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.result_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.result_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.result_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.result_table)

        assign_layout = QHBoxLayout()
        btn_assign_card = QPushButton(t('btn_assign_card'))
        btn_assign_card.clicked.connect(self._assign_card)
        assign_layout.addWidget(btn_assign_card)
        btn_assign_avatar = QPushButton(t('btn_assign_avatar'))
        btn_assign_avatar.clicked.connect(self._assign_avatar)
        assign_layout.addWidget(btn_assign_avatar)
        self.assigned_label = QLabel(t('assigned_label').format(t('not_selected'), t('not_selected')))
        self.assigned_label.setStyleSheet("font-weight: bold; color: #2c3e50;")
        assign_layout.addWidget(self.assigned_label, 1)
        layout.addLayout(assign_layout)

        self.tabs.addTab(tab, t('tab_search'))

    def _setup_image_edit_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # 第一行左半：导入/复位/色调对齐，末尾“效果预览”的右边界与下方编辑器对齐
        import_row_left = QHBoxLayout()
        import_row_left.setContentsMargins(0, 0, 0, 0)
        import_row_left.setSpacing(6)
        self.btn_import_card = QPushButton(t('btn_import_card'))
        self.btn_import_card.setToolTip(t('btn_import_card_tip'))
        self.btn_import_card.setEnabled(False)
        self.btn_import_card.setStyleSheet(_btn_style("#3498db", "#2980b9", padding="8px", font_size="13px", disabled=True))
        self.btn_import_card.clicked.connect(self._import_card_image)
        import_row_left.addWidget(self.btn_import_card)

        self.btn_import_avatar = QPushButton(t('btn_import_avatar'))
        self.btn_import_avatar.setToolTip(t('btn_import_avatar_tip'))
        self.btn_import_avatar.setEnabled(False)
        self.btn_import_avatar.setStyleSheet(_btn_style("#9b59b6", "#8e44ad", padding="8px", font_size="13px", disabled=True))
        self.btn_import_avatar.clicked.connect(self._import_avatar_image)
        import_row_left.addWidget(self.btn_import_avatar)

        small_btn_style = (
            "QPushButton { background-color: #555; color: white; font-weight: bold; "
            "padding: 6px 10px; border-radius: 4px; font-size: 12px; }"
            "QPushButton:hover { background-color: #777; }"
        )
        self.btn_reset_pos = QPushButton(t('btn_reset_pos'))
        self.btn_reset_pos.setStyleSheet(small_btn_style)
        self.btn_reset_pos.clicked.connect(self._reset_position)
        import_row_left.addWidget(self.btn_reset_pos)

        self.btn_reset_img = QPushButton(t('btn_reset_img'))
        self.btn_reset_img.setStyleSheet(small_btn_style)
        self.btn_reset_img.clicked.connect(self._reset_adjustments)
        import_row_left.addWidget(self.btn_reset_img)

        # 对齐游戏内色调：写包前是否对图片做反向色彩补偿（取消勾选则写入原图，便于对比）
        self.color_comp_check = QCheckBox(t('edit_color_comp_hint'))
        self.color_comp_check.setToolTip(t('edit_color_comp_tip'))
        self.color_comp_check.setChecked(True)
        self.color_comp_check.toggled.connect(self._on_color_comp_toggled)
        import_row_left.addWidget(self.color_comp_check)

        # 效果预览：紧贴“对齐游戏内色调”勾选框，右侧余量留在行末
        self.btn_ingame_preview = QPushButton(t('btn_ingame_preview'))
        self.btn_ingame_preview.setToolTip(t('btn_ingame_preview_tip'))
        self.btn_ingame_preview.setCursor(Qt.PointingHandCursor)
        self.btn_ingame_preview.setStyleSheet(_btn_style("#16a085", "#138d75", padding="5px 10px", font_size="12px"))
        self.btn_ingame_preview.clicked.connect(self._open_color_preview)
        import_row_left.addWidget(self.btn_ingame_preview)
        import_row_left.addStretch(1)

        # 第一行右半：保存为预设，右边界与下方控制面板（删除预设）对齐
        import_row_right = QHBoxLayout()
        import_row_right.setContentsMargins(0, 0, 0, 0)
        import_row_right.setSpacing(6)
        import_row_right.addStretch(1)
        self.btn_preset_save = QPushButton(t('preset_save'))
        self.btn_preset_save.setToolTip(t('preset_save_tip'))
        self.btn_preset_save.setStyleSheet(_btn_style("#27ae60", "#219a52", padding="5px 10px", font_size="12px"))
        self.btn_preset_save.clicked.connect(self._on_save_preset)
        import_row_right.addWidget(self.btn_preset_save)

        # 第二行：左半与下方编辑器同宽（预设下拉 + 载入），右半与保存按钮同宽（删除）
        preset_left = QWidget()
        pl = QHBoxLayout(preset_left)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(6)
        lbl_preset = QLabel(t('preset_label'))
        lbl_preset.setStyleSheet("font-weight: bold;")
        pl.addWidget(lbl_preset)
        self.preset_combo = _PresetComboBox()
        self.preset_combo.setMinimumWidth(120)
        self.preset_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.preset_combo.setToolTip(t('preset_combo_tip').format(preset_store.presets_dir()))
        self.preset_combo.currentIndexChanged.connect(self._update_preset_buttons)
        self.preset_combo.popup_hidden.connect(self._clear_preset_hover)
        pl.addWidget(self.preset_combo, 1)
        self.btn_preset_load = QPushButton(t('preset_load'))
        self.btn_preset_load.setToolTip(t('preset_load_tip'))
        self.btn_preset_load.setStyleSheet(_btn_style("#2980b9", "#1f618d", padding="5px 10px", font_size="12px", disabled=True))
        self.btn_preset_load.clicked.connect(self._on_load_preset)
        pl.addWidget(self.btn_preset_load)

        preset_right = QWidget()
        preset_right.setMaximumWidth(_CTRL_PANEL_MAX_WIDTH)
        pr = QHBoxLayout(preset_right)
        pr.setContentsMargins(0, 0, 0, 0)
        pr.setSpacing(6)
        pr.addStretch(1)
        self.btn_preset_delete = QPushButton(t('preset_delete'))
        self.btn_preset_delete.setToolTip(t('preset_delete_tip'))
        self.btn_preset_delete.setStyleSheet(_btn_style("#7f8c8d", "#606f70", padding="5px 10px", font_size="12px", disabled=True))
        self.btn_preset_delete.clicked.connect(self._on_delete_preset)
        pr.addWidget(self.btn_preset_delete)

        # 预设下拉列表悬停预览事件过滤
        self._preset_view = self.preset_combo.view()
        self._preset_view.setMouseTracking(True)
        self._preset_view.viewport().setMouseTracking(True)
        self._preset_view.setAttribute(Qt.WA_Hover, True)
        self._preset_view.installEventFilter(self)
        self._preset_view.viewport().installEventFilter(self)

        left_panel = QVBoxLayout()
        left_panel.setContentsMargins(0, 0, 0, 0)
        left_panel.setSpacing(6)
        self.crop_widget = ImageCropWidget(CARD_WIDTH, CARD_HEIGHT)
        self.crop_widget.setToolTip(t('crop_keyboard_tip'))
        self.crop_widget._zoom_callback = self._on_crop_zoom_changed
        self.crop_widget._preview_callback = self._update_preview
        left_panel.addWidget(self.crop_widget, 1)

        self.btn_next_step = QPushButton(t('btn_next_step'))
        self.btn_next_step.setEnabled(False)
        self.btn_next_step.setStyleSheet(_btn_style("#27ae60", "#219a52", padding="10px", font_size="14px", disabled=True))
        self.btn_next_step.setMaximumWidth(600)
        self.btn_next_step.clicked.connect(self._on_next_step)
        next_row = QHBoxLayout()
        next_row.addStretch(1)
        next_row.addWidget(self.btn_next_step, 100)
        next_row.addStretch(1)
        left_panel.addLayout(next_row)

        self.tip_label = QLabel(t('tip_must_enter_guild'))
        self.tip_label.setAlignment(Qt.AlignCenter)
        left_panel.addWidget(self.tip_label)

        ctrl_panel = QVBoxLayout()
        self.edit_type_label = QLabel(t('edit_type_none'))
        self.edit_type_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        ctrl_panel.addWidget(self.edit_type_label)

        # 亮度
        self.brightness_slider, self.brightness_val_label, bright_row = self._create_slider_row(
            t('label_brightness'), -100, 100, 0)
        self.brightness_slider.valueChanged.connect(self._on_brightness_changed)
        ctrl_panel.addLayout(bright_row)
        ctrl_panel.addWidget(self.brightness_slider)

        # 对比度
        self.contrast_slider, self.contrast_val_label, contrast_row = self._create_slider_row(
            t('label_contrast'), -100, 100, 0)
        self.contrast_slider.valueChanged.connect(self._on_contrast_changed)
        ctrl_panel.addLayout(contrast_row)
        ctrl_panel.addWidget(self.contrast_slider)

        # 饱和度
        self.saturation_slider, self.saturation_val_label, sat_row = self._create_slider_row(
            t('label_saturation'), -100, 100, 0)
        self.saturation_slider.valueChanged.connect(self._on_saturation_changed)
        ctrl_panel.addLayout(sat_row)
        ctrl_panel.addWidget(self.saturation_slider)

        # 色温
        self.temperature_slider, self.temperature_val_label, temp_row = self._create_slider_row(
            t('label_temperature'), -100, 100, 0)
        self.temperature_slider.valueChanged.connect(self._on_temperature_changed)
        ctrl_panel.addLayout(temp_row)
        ctrl_panel.addWidget(self.temperature_slider)

        # 缩放
        self.zoom_slider, self.zoom_val_label, zoom_row = self._create_slider_row(
            t('label_zoom'), 1, 300, 100, val_min_width=36)
        self.zoom_val_label.setText("100%")
        self.zoom_slider.valueChanged.connect(self._on_zoom_changed)
        ctrl_panel.addLayout(zoom_row)
        ctrl_panel.addWidget(self.zoom_slider)

        self.btn_crop_ok = QPushButton(t('btn_crop_ok'))
        self.btn_crop_ok.setEnabled(False)
        self.btn_crop_ok.setStyleSheet(_btn_style("#27ae60", "#219a52", padding="8px", disabled=True))
        self.btn_crop_ok.clicked.connect(self._confirm_crop)
        ctrl_panel.addWidget(self.btn_crop_ok)

        self.thumb_label = ClickableLabel(t('thumb_label'))
        self.thumb_label.setAlignment(Qt.AlignCenter)
        self.thumb_label.setMinimumSize(THUMB_MIN_SIZE, THUMB_MIN_SIZE)
        self.thumb_label.setMaximumSize(THUMB_MAX_SIZE, THUMB_MAX_SIZE)
        self.thumb_label.setStyleSheet(_THUMB_DEFAULT_QSS)
        self.thumb_label.setToolTip(t('tooltip_click_preview'))
        self.thumb_label.setCursor(Qt.PointingHandCursor)
        self.thumb_label.clicked.connect(self._show_preview_dialog)
        ctrl_panel.addWidget(self.thumb_label)
        ctrl_panel.addStretch()

        # 控制面板限宽：最大化时不再无限拉伸滑块和按钮，多余空间留给裁剪区
        ctrl_widget = QWidget()
        ctrl_widget.setLayout(ctrl_panel)
        ctrl_widget.setMaximumWidth(_CTRL_PANEL_MAX_WIDTH)

        # 用两列网格统一行1/行2/编辑区的列宽：左列=编辑器宽度，右列=控制面板/操作按钮宽度
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(6)
        grid.addLayout(import_row_left, 0, 0)
        grid.addLayout(import_row_right, 0, 1)
        grid.addWidget(preset_left, 1, 0)
        grid.addWidget(preset_right, 1, 1)
        grid.addLayout(left_panel, 2, 0)
        grid.addWidget(ctrl_widget, 2, 1)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 1)
        grid.setRowStretch(2, 1)
        layout.addLayout(grid, 1)

        self.tabs.addTab(tab, t('tab_edit'))
        self._edit_tab_index = self.tabs.indexOf(tab)
        self._current_edit_type = None
        self._sync_preset_action_widths()

    def _sync_preset_action_widths(self):
        """让“保存为预设”和“删除预设”两个按钮宽度一致（取两者文本需求较大值）。"""
        try:
            w = max(self.btn_preset_save.sizeHint().width(), self.btn_preset_delete.sizeHint().width())
            self.btn_preset_save.setFixedWidth(w)
            self.btn_preset_delete.setFixedWidth(w)
        except Exception as e:
            debug_log(f"同步预设按钮宽度失败: {e}")

    def _setup_apply_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        game_status_layout = QHBoxLayout()
        self.game_status_label = QLabel(t('game_status_not_detected'))
        self.game_status_label.setStyleSheet("font-size: 14px; font-weight: bold; padding: 5px;")
        game_status_layout.addWidget(self.game_status_label)
        self.btn_capture_window = QPushButton(t('btn_capture_window'))
        self.btn_capture_window.setStyleSheet(_btn_style("#e67e22", "#d35400", padding="5px 10px", font_size="12px"))
        self.btn_capture_window.setCursor(Qt.PointingHandCursor)
        self.btn_capture_window.setToolTip(t('tooltip_capture'))
        self.btn_capture_window.clicked.connect(self._start_capture_window)
        game_status_layout.addWidget(self.btn_capture_window)
        game_status_layout.addStretch()
        layout.addLayout(game_status_layout)

        action_layout = QHBoxLayout()
        self.btn_start_card = QPushButton(t('btn_start_card'))
        self.btn_start_card.setEnabled(False)
        self.btn_start_card.setStyleSheet(_btn_style("#3498db", "#2980b9", padding="12px", font_size="14px", disabled=True))
        self.btn_start_card.setMaximumWidth(300)
        self.btn_start_card.clicked.connect(self._start_card_workflow)
        action_layout.addWidget(self.btn_start_card)

        self.btn_start_avatar = QPushButton(t('btn_start_avatar'))
        self.btn_start_avatar.setEnabled(False)
        self.btn_start_avatar.setStyleSheet(_btn_style("#9b59b6", "#8e44ad", padding="12px", font_size="14px", disabled=True))
        self.btn_start_avatar.setMaximumWidth(300)
        self.btn_start_avatar.clicked.connect(self._start_avatar_workflow)
        action_layout.addWidget(self.btn_start_avatar)

        self.btn_step_next = QPushButton(t('btn_step_next'))
        self.btn_step_next.setEnabled(False)
        self.btn_step_next.setStyleSheet(_btn_style("#27ae60", "#219a52", padding="12px 30px", font_size="14px", disabled=True))
        self.btn_step_next.setMaximumWidth(300)
        self.btn_step_next.clicked.connect(self._advance_step)
        action_layout.addWidget(self.btn_step_next)

        action_layout.addStretch()
        layout.addLayout(action_layout)

        self.step_browser = QTextBrowser()
        self.step_browser.setFont(QFont("Microsoft YaHei", 11))
        self.step_browser.setStyleSheet("padding: 10px;")
        self.step_browser.setOpenExternalLinks(False)
        # 限宽居中：最大化时教程文字保持可读行宽，不横贯整个窗口
        self.step_browser.setMaximumWidth(900)
        browser_row = QHBoxLayout()
        browser_row.addStretch(1)
        browser_row.addWidget(self.step_browser, 100)
        browser_row.addStretch(1)
        layout.addLayout(browser_row, 1)

        # ===== DEBUG: 窗口分辨率调试面板（仅 debug 模式显示） =====
        (self._debug_resize_group, self._debug_w_spin, self._debug_h_spin,
         self._debug_scale_spin, self._debug_btn) = create_debug_resize_panel(layout)
        self._debug_resize_group.setMaximumWidth(560)
        self._debug_btn.clicked.connect(self._debug_apply_resize)
        # ===== DEBUG END =====

        self.tabs.addTab(tab, t('tab_apply'))

    # ==================== 窗口捕获 ====================

    def _start_capture_window(self):
        self._window_capture.start(self.btn_capture_window)

    def _on_window_captured(self, hwnd, window_title, process_name, pid):
        debug_log(f"确认游戏窗口: title={window_title}, process={process_name}, pid={pid}, hwnd={hwnd}")
        self._manual_game_hwnd = hwnd
        self._manual_process_name = process_name
        self._manual_pid = pid
        self._manual_window_title = window_title
        self._game_hwnd = hwnd
        display_name = window_title if window_title != t('no_title') else process_name
        self.game_status_label.setText(t('game_status_connected').format(display_name))
        self.game_status_label.setStyleSheet(
            "font-size: 14px; font-weight: bold; padding: 5px; color: #27ae60;")
        self.btn_start_card.setEnabled(self._current_steps is None)
        self.btn_start_avatar.setEnabled(self._current_steps is None)
        self.btn_capture_window.setEnabled(True)
        self.btn_capture_window.setText(t('btn_capture_window'))

    def _on_capture_cancelled(self):
        self.btn_capture_window.setEnabled(True)
        self.btn_capture_window.setText(t('btn_capture_window'))
        self.btn_capture_window.setToolTip(t('tooltip_capture'))

    def _check_game_process(self):
        if self._manual_game_hwnd and HAS_WIN32:
            if user32.IsWindow(self._manual_game_hwnd):
                self._game_hwnd = self._manual_game_hwnd
                display_name = self._manual_window_title if self._manual_window_title != t('no_title') else self._manual_process_name
                self._set_game_status('connected', display_name)
                return
            else:
                debug_log(f"手动捕获窗口已失效: hwnd={self._manual_game_hwnd}")
                self._manual_game_hwnd = 0
                self._manual_process_name = ''
                self._manual_pid = 0
                self._manual_window_title = ''
        hwnd, window_title = find_game_window()
        if hwnd:
            self._game_hwnd = hwnd
            display_name = window_title if window_title else t('window_title_default')
            self._set_game_status('connected', display_name)
        else:
            self._game_hwnd = 0
            if is_game_running():
                self._set_game_status('running_no_window')
            else:
                self._set_game_status('none')

    def _set_game_status(self, state, display_name=''):
        """按状态更新游戏连接显示；状态未变化时跳过（避免每 3 秒重复设置样式与刷日志）"""
        key = (state, display_name)
        if getattr(self, '_game_status_key', None) == key:
            return
        self._game_status_key = key
        if state == 'connected':
            self.game_status_label.setText(t('game_status_connected').format(display_name))
            self.game_status_label.setStyleSheet(
                "font-size: 14px; font-weight: bold; padding: 5px; color: #27ae60;")
            debug_log(f"检测到游戏窗口: {display_name}")
            self.btn_start_card.setEnabled(self._current_steps is None)
            self.btn_start_avatar.setEnabled(self._current_steps is None)
        elif state == 'running_no_window':
            self.game_status_label.setText(t('game_status_running_no_window'))
            self.game_status_label.setStyleSheet(
                "font-size: 14px; font-weight: bold; padding: 5px; color: #e67e22;")
            debug_log("游戏进程运行中但未找到窗口")
            self.btn_start_card.setEnabled(False)
            self.btn_start_avatar.setEnabled(False)
        else:
            self.game_status_label.setText(t('game_status_not_detected'))
            self.game_status_label.setStyleSheet(
                "font-size: 14px; font-weight: bold; padding: 5px; color: #e74c3c;")
            debug_log("未检测到游戏进程或窗口")
            self.btn_start_card.setEnabled(False)
            self.btn_start_avatar.setEnabled(False)

    # ==================== 工作流 ====================

    def _on_next_step(self):
        if self._apply_thread and self._apply_thread.is_alive():
            debug_log("应用修改正在进行中，忽略重复点击")
            return
        debug_log("点击下一步: 开始应用PKG修改")
        self._apply_changes()

    def _start_card_workflow(self):
        self._start_workflow(get_card_steps(), t('workflow_card'))

    def _start_avatar_workflow(self):
        self._start_workflow(get_avatar_steps(), t('workflow_avatar'))

    def _start_workflow(self, steps, workflow_name):
        if not self._game_hwnd:
            debug_log(f"启动{workflow_name}工作流失败: 未检测到游戏窗口")
            QMessageBox.warning(self, t('tip'), t('msg_no_game_window'))
            return

        debug_log(f"启动{workflow_name}工作流, 共{len(steps)}步")
        self._current_steps = steps
        self._current_step_index = 0
        self._current_workflow_name = workflow_name
        self.step_browser.clear()
        title = t('workflow_card_title') if workflow_name == t('workflow_card') else t('workflow_avatar_title')
        self.step_browser.append(f"<h3>{title}</h3><hr>")

        self.btn_step_next.setEnabled(True)
        self.btn_start_card.setEnabled(False)
        self.btn_start_avatar.setEnabled(False)

        self._show_current_step()

    def _show_current_step(self):
        if self._current_steps is None or self._current_step_index >= len(self._current_steps):
            return

        step = self._current_steps[self._current_step_index]
        debug_log(f"工作流步骤 [{self._current_step_index+1}/{len(self._current_steps)}]: {step.get('text', '')[:50]}")

        action = step.get('action')
        if action and action[0] == 'resize':
            _, w, h, scale = action
            if self._game_hwnd:
                debug_log(f"  调整窗口: {w}x{h}@{scale}%")
                result = set_game_window_resolution(self._game_hwnd, w, h, scale)
                if result:
                    actual_w = int(w * scale / 100)
                    actual_h = int(h * scale / 100)
                    debug_log(f"  窗口调整成功: {actual_w}x{actual_h}")
                    self.step_browser.append(
                        f"<p style='font-size:10pt; color:#888;'>{t('window_resized').format(actual_w, actual_h)}</p>"
                    )
                else:
                    debug_log(f"  窗口调整失败")
                    self.step_browser.append(
                        f"<p style='font-size:10pt; color:#e74c3c;'>{t('window_resize_failed')}</p>"
                    )

        text = step['text']
        hint = step['hint']
        hint_color = step.get('hint_color', 'green')

        self.step_browser.append(
            f"<p style='font-size:13pt;'>{text}</p>"
            f"<p style='font-size:12pt; color:{hint_color};'><b>{hint}</b></p>"
            f"<hr>"
        )
        cursor = self.step_browser.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.step_browser.setTextCursor(cursor)

    def _advance_step(self):
        if self._current_steps is None:
            return

        self._current_step_index += 1

        if self._current_step_index >= len(self._current_steps):
            wf_name = getattr(self, '_current_workflow_name', '')
            debug_log(f"{wf_name}工作流完成")
            done_text = t('workflow_done_card') if wf_name == t('workflow_card') else t('workflow_done_avatar')
            self.step_browser.append(
                f"<p style='font-size:14pt; color:#27ae60;'><b>{done_text}</b></p>"
            )
            self._current_steps = None
            self.btn_step_next.setEnabled(False)
            if self._game_hwnd:
                self.btn_start_card.setEnabled(True)
                self.btn_start_avatar.setEnabled(True)
            return

        self._show_current_step()

    # ==================== 调试面板 ====================

    def _debug_apply_resize(self):
        w = self._debug_w_spin.value()
        h = self._debug_h_spin.value()
        scale = self._debug_scale_spin.value()
        success, actual_w, actual_h = apply_debug_resize(self._game_hwnd, w, h, scale)
        if success:
            self.step_browser.append(
                f"<p style='color:#27ae60;'>{t('debug_resize_log').format(actual_w, actual_h, w, h, scale)}</p>"
            )
        elif not self._game_hwnd:
            QMessageBox.warning(self, t('tip'), t('msg_no_game_window_debug'))
        else:
            self.step_browser.append(
                f"<p style='color:#e74c3c;'>{t('debug_resize_fail')}</p>"
            )

    # ==================== 配置读写 ====================

    def _load_config(self):
        try:
            if os.path.exists(self._config_path):
                with open(self._config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                debug_log(f"加载配置: {self._config_path}")
                game_path = config.get('game_path', '')
                target_pkg = config.get('target_pkg', {})
                if target_pkg:
                    self._target_pkg_info = target_pkg
                    debug_log(f"  target_pkg: {target_pkg}")
                quick_n = config.get('quick_n', 2)
                self.quick_n_spin.setValue(quick_n)
                card_result = config.get('card_result')
                avatar_result = config.get('avatar_result')
                if card_result:
                    self._card_result = card_result
                    debug_log(f"  card_result: {card_result}")
                if avatar_result:
                    self._avatar_result = avatar_result
                    debug_log(f"  avatar_result: {avatar_result}")
                if game_path and os.path.isdir(game_path):
                    self.game_path_edit.setText(game_path)
                    self.status_label.setText(t('status_loaded_config').format(game_path))
                    debug_log(f"  game_path: {game_path} (有效)")
                    self._scan_pkg_files()
                else:
                    debug_log(f"  game_path: '{game_path}' (无效或为空)")
                debug_enabled = bool(config.get('debug', False))
                self._debug_resize_group.setVisible(debug_enabled)
                debug_log(f"  debug={debug_enabled}, 调试面板={'显示' if debug_enabled else '隐藏'}")
                self._update_assigned_label()
                # 开关类配置先独立读取，避免几何数据异常连带重置用户设置
                self._confirm_on_exit = bool(config.get('confirm_on_exit', True))
                # 游戏内色彩补偿开关（编辑页勾选框，默认开启）
                from . import color_comp
                comp_enabled = bool(config.get('color_compensation', True))
                color_comp.set_enabled(comp_enabled)
                self.color_comp_check.blockSignals(True)
                self.color_comp_check.setChecked(comp_enabled)
                self.color_comp_check.blockSignals(False)
                debug_log(f"  color_compensation={comp_enabled}")
                # 恢复上次窗口大小和位置
                try:
                    geometry = config.get('window_geometry')
                    if geometry and isinstance(geometry, list) and len(geometry) == 4 \
                            and all(isinstance(v, (int, float)) for v in geometry):
                        x, y, w, h = (int(v) for v in geometry)
                        screens = QApplication.screens()
                        in_screen = False
                        for screen in screens:
                            geo = screen.availableGeometry()
                            if geo.contains(QPoint(x + w // 2, y + h // 2)):
                                in_screen = True
                                break
                        if in_screen:
                            self.setGeometry(x, y, w, h)
                        else:
                            debug_log(f"  保存的窗口位置不在任何屏幕上，忽略: x={x}, y={y}")
                        if config.get('window_maximized'):
                            self.showMaximized()
                        debug_log(f"  恢复窗口位置: x={x}, y={y}, w={w}, h={h}, 最大化={bool(config.get('window_maximized'))}")
                except Exception as geo_err:
                    debug_log(f"恢复窗口几何异常（不影响其他配置）: {geo_err}")
            else:
                debug_log("配置文件不存在，跳过加载")
                self._confirm_on_exit = True
        except Exception as e:
            debug_log(f"加载配置异常: {e}")
            self._confirm_on_exit = True

    def _on_color_comp_toggled(self, checked):
        """编辑页“对齐游戏内色调”勾选变化：立即生效并持久化到配置。"""
        from . import color_comp
        color_comp.set_enabled(checked)
        debug_log(f"游戏内色彩补偿开关: {'开启' if checked else '关闭'}")
        if self._color_preview_dialog is not None:
            try:
                self._color_preview_dialog.set_compensate(checked)
            except RuntimeError:
                self._color_preview_dialog = None
        self._save_config()

    def _on_color_preview_destroyed(self, dlg=None):
        # 若期间已新建了对话框，旧对话框的销毁信号不要误清空新引用
        if dlg is not None and self._color_preview_dialog is not None and self._color_preview_dialog is not dlg:
            return
        self._color_preview_dialog = None

    def _resolve_preview_source(self, mode):
        """获取指定类型的预览源图：编辑器当前裁剪图优先，其次已保存的缓存图。"""
        if self._current_edit_type == mode and self.crop_widget.has_image():
            try:
                im = self.crop_widget.get_cropped_image()
                if im is not None:
                    return im
            except Exception as e:
                debug_log(f"预览游戏内结果: 获取当前裁剪图失败: {e}")
        path = self._card_cache_path if mode == 'card' else self._avatar_cache_path
        if not path:
            fname = "card_custom.png" if mode == 'card' else "avatar_custom.png"
            path = os.path.join(self._cache_dir, fname)
        if not os.path.exists(path):
            return None
        try:
            with Image.open(path) as im:
                im.load()
                return im.convert("RGB")
        except Exception as e:
            debug_log(f"预览游戏内结果: 读取缓存失败 {path}: {e}")
            return None

    def _open_color_preview(self):
        """打开「预览游戏内结果」：优先使用编辑器当前裁剪图，否则回退到已保存的缓存图。"""
        if self._warn_if_applying():
            return
        source = None
        mode = None
        order = []
        if self._current_edit_type in ('card', 'avatar'):
            order.append(self._current_edit_type)
        order += [x for x in ('card', 'avatar') if x not in order]
        for cand in order:
            source = self._resolve_preview_source(cand)
            if source is not None:
                mode = cand
                break
        if source is None:
            QMessageBox.information(self, t('tip'), t('ingame_no_image'))
            return
        from .color_preview_dialog import ColorPreviewDialog
        if self._color_preview_dialog is not None:
            try:
                if self._color_preview_dialog.isVisible():
                    self._color_preview_dialog.set_source(source, mode)
                    self._color_preview_dialog.show()
                    self._color_preview_dialog.raise_()
                    self._color_preview_dialog.activateWindow()
                    return
                # 已关闭但延迟销毁尚未完成：丢弃旧引用，重新创建
                self._color_preview_dialog = None
            except RuntimeError:
                self._color_preview_dialog = None
        dlg = ColorPreviewDialog(self, source, mode,
                                 source_provider=self._resolve_preview_source,
                                 initial_compensate=self.color_comp_check.isChecked())
        # destroyed 信号自带的参数是析构时的临时包装，用闭包捕获原对象以便正确比对
        dlg.destroyed.connect(lambda *_args, _d=dlg: self._on_color_preview_destroyed(_d))
        self._color_preview_dialog = dlg
        dlg.show()

    # ==================== 预设管理 ====================

    def _refresh_preset_combo(self, select_id=None):
        """重新读取预设列表并刷新下拉框（首项为“不选择预设”占位）。"""
        self._preset_thumb_cache.clear()
        self._clear_preset_hover()
        prev_id = select_id
        if prev_id is None:
            try:
                prev_id = self.preset_combo.currentData()
            except Exception:
                prev_id = None
        try:
            self._presets = preset_store.list_presets()
        except Exception as e:
            debug_log(f"读取预设列表失败: {e}")
            self._presets = []
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        if not self._presets:
            self.preset_combo.addItem(t('preset_none'), None)
            self.preset_combo.setEnabled(False)
        else:
            self.preset_combo.addItem(t('preset_placeholder'), None)
            select_idx = 0
            for i, rec in enumerate(self._presets, start=1):
                type_name = t('workflow_card') if rec.get('type') == 'card' else t('workflow_avatar')
                self.preset_combo.addItem(t('preset_item_format').format(type_name, rec.get('name', '')), rec.get('id'))
                if rec.get('id') == prev_id:
                    select_idx = i
            self.preset_combo.setCurrentIndex(select_idx)
            self.preset_combo.setEnabled(True)
        self.preset_combo.blockSignals(False)
        self._update_preset_buttons()

    def _update_preset_buttons(self, *_args):
        has = self._selected_preset() is not None
        self.btn_preset_load.setEnabled(has)
        self.btn_preset_delete.setEnabled(has)

    def _selected_preset(self):
        try:
            pid = self.preset_combo.currentData()
        except Exception:
            pid = None
        if not pid:
            return None
        for rec in self._presets:
            if rec.get('id') == pid:
                return rec
        return None

    def _select_preset_by_id(self, pid):
        if not pid:
            self._clear_preset_selection()
            return
        for i in range(self.preset_combo.count()):
            if self.preset_combo.itemData(i) == pid:
                self.preset_combo.blockSignals(True)
                self.preset_combo.setCurrentIndex(i)
                self.preset_combo.blockSignals(False)
                break
        self._update_preset_buttons()

    def _clear_preset_selection(self):
        self.preset_combo.blockSignals(True)
        if self.preset_combo.count() > 0:
            self.preset_combo.setCurrentIndex(0)
        self.preset_combo.blockSignals(False)
        self._update_preset_buttons()

    def _clear_preset_status(self):
        txt = self.status_label.text()
        for key in ('preset_loaded', 'preset_saved', 'preset_deleted'):
            prefix = t(key).split('{}')[0]
            if prefix and txt.startswith(prefix):
                self.status_label.setText('')
                return

    # ---------- 预设下拉悬停预览（右下角缩略图） ----------

    def eventFilter(self, obj, event):
        et = event.type()
        # 编辑页：方向键统一用于微调蓝色选框位置（焦点在滑块/按钮上时也不改变缩放或跳焦点）
        if et == QEvent.KeyPress and event.key() in (
                Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down) and self._arrows_target_crop():
            self.crop_widget.keyPressEvent(event)
            return True
        # 应用级过滤器：其余事件直接放行，仅保留预设下拉的悬停预览处理
        if et not in (QEvent.MouseMove, QEvent.HoverMove, QEvent.Leave):
            return super().eventFilter(obj, event)
        view = getattr(self, '_preset_view', None)
        if view is not None and (obj is view or obj is view.viewport()):
            if et in (QEvent.MouseMove, QEvent.HoverMove):
                pos = event.pos()
                if obj is view:
                    pos = view.viewport().mapFrom(view, pos)
                idx = view.indexAt(pos)
                self._hover_preset_row(idx.row() if idx.isValid() else -1)
            elif et == QEvent.Leave:
                self._clear_preset_hover()
        return super().eventFilter(obj, event)

    def _arrows_target_crop(self):
        """方向键是否应作用于蓝色选框：仅编辑页、有图、焦点不在文本/下拉/spin 控件时。"""
        try:
            if not self.isActiveWindow():
                return False
            if self.tabs.currentIndex() != getattr(self, '_edit_tab_index', 1):
                return False
            if not self.crop_widget.has_image():
                return False
            view = getattr(self, '_preset_view', None)
            if view is not None and view.isVisible():
                return False
            fw = QApplication.focusWidget()
            if isinstance(fw, (QLineEdit, QTextEdit, QPlainTextEdit, QAbstractSpinBox, QComboBox)):
                return False
            return True
        except RuntimeError:
            return False

    def _hover_preset_row(self, row):
        if row < 0:
            self._clear_preset_hover()
            return
        try:
            pid = self.preset_combo.itemData(row)
        except Exception:
            pid = None
        if not pid:
            self._clear_preset_hover()
            return
        if self._preset_hover_active and row == self._preset_hover_row:
            return
        rec = next((r for r in self._presets if r.get('id') == pid), None)
        if rec is None:
            self._clear_preset_hover()
            return
        pix = self._preset_thumb_cache.get(pid)
        if pix is None or pix.isNull():
            try:
                pix = QPixmap(preset_store.preset_thumb_path(rec))
            except Exception:
                pix = QPixmap()
            if pix.isNull():
                self._clear_preset_hover()
                return
            self._preset_thumb_cache[pid] = pix
        self._preset_hover_row = row
        self._preset_hover_active = True
        scaled = pix.scaled(self.thumb_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.thumb_label.setPixmap(scaled)
        self.thumb_label.setStyleSheet(_THUMB_HOVER_QSS)

    def _clear_preset_hover(self):
        if not self._preset_hover_active and self._preset_hover_row == -1:
            return
        self._preset_hover_active = False
        self._preset_hover_row = -1
        try:
            self.thumb_label.setStyleSheet(_THUMB_DEFAULT_QSS)
        except RuntimeError:
            return
        self._set_thumb_from_source(self._last_preview_source)

    def _on_save_preset(self):
        """把当前裁剪后的未调色图 + 四项调色参数保存为预设（不保存全分辨率原图）。"""
        if self._warn_if_applying():
            return
        ptype = self._current_edit_type if self._current_edit_type in ('card', 'avatar') else None
        source_img = None
        preview_img = None
        state = {}
        if ptype and self.crop_widget.has_image():
            try:
                # 预设只保存“裁剪后、未调色”的目标尺寸图 + 四项调色参数，避免保存 8K 级原图
                full_state = self.crop_widget.get_state()
                state = {k: full_state.get(k, 0) for k in ('brightness', 'contrast', 'saturation', 'temperature')}
                # 原图已是裁剪后的目标尺寸，载入时按整张图恢复，避免显示尺寸取整导致边缘偏差
                state.update({'zoom': 1.0, 'offset': [0, 0], 'sel': [0.0, 0.0, 1.0, 1.0]})
                source_img = self.crop_widget.get_cropped_image(apply_adjustments=False)
                preview_img = self.crop_widget.apply_adjustments(source_img) if source_img is not None else None
            except Exception as e:
                debug_log(f"保存预设: 获取当前编辑状态失败: {e}")
                source_img = None
                preview_img = None
                state = {}
        if preview_img is None and ptype:
            path = self._card_cache_path if ptype == 'card' else self._avatar_cache_path
            if not path:
                fname = "card_custom.png" if ptype == 'card' else "avatar_custom.png"
                path = os.path.join(self._cache_dir, fname)
            if os.path.exists(path):
                try:
                    with Image.open(path) as im:
                        im.load()
                        preview_img = im.copy()
                    source_img = preview_img.copy()
                    state = {}
                except Exception as e:
                    debug_log(f"保存预设: 读取缓存图失败 {path}: {e}")
        if preview_img is None:
            QMessageBox.information(self, t('tip'), t('preset_no_image'))
            return
        if source_img is None:
            source_img = preview_img.copy()
            state = {}
        type_name = t('workflow_card') if ptype == 'card' else t('workflow_avatar')
        default_name = f"{type_name} {time.strftime('%m-%d %H:%M')}"
        name, ok = QInputDialog.getText(self, t('preset_name_title'), t('preset_name_label'), text=default_name)
        if not ok:
            return
        name = (name or '').strip()
        if not name:
            QMessageBox.warning(self, t('tip'), t('preset_name_empty'))
            return
        if len(name) > 40:
            name = name[:40]
        existing = next(
            (r for r in self._presets if r.get('type') == ptype and r.get('name') == name), None)
        overwrite_id = None
        if existing is not None:
            ret = QMessageBox.question(self, t('tip'), t('preset_overwrite_confirm').format(name),
                                       QMessageBox.Yes | QMessageBox.No)
            if ret != QMessageBox.Yes:
                return
            overwrite_id = existing.get('id')
        try:
            rec = preset_store.save_preset(name, ptype, source_img, preview_img,
                                           state=state, overwrite_id=overwrite_id)
        except Exception as e:
            debug_log(f"保存预设失败: {e}")
            QMessageBox.critical(self, t('tip'), t('preset_save_failed').format(e))
            return
        self._refresh_preset_combo(select_id=rec.get('id'))
        self.status_label.setText(t('preset_saved').format(name))
        debug_log(f"预设已保存: {rec}")

    def _on_load_preset(self):
        """载入所选预设：恢复原图 + 调色/裁剪状态，并写入对应类型缓存。"""
        if self._warn_if_applying():
            return
        rec = self._selected_preset()
        if rec is None:
            QMessageBox.information(self, t('tip'), t('preset_no_selection'))
            return
        ptype = rec.get('type')
        target_w, target_h = (CARD_WIDTH, CARD_HEIGHT) if ptype == 'card' else (AVATAR_WIDTH, AVATAR_HEIGHT)
        try:
            thumb = preset_store.load_preset_thumb(rec)
        except Exception as e:
            debug_log(f"载入预设失败: {e}")
            QMessageBox.warning(self, t('tip'), t('preset_load_failed').format(e))
            return
        source_path = preset_store.preset_source_path(rec)
        if not os.path.exists(source_path):
            source_path = preset_store.preset_thumb_path(rec)
        # 先载入编辑器，成功后再覆盖缓存，避免载入失败却已替换了待写入的缓存图
        if not self._load_image_to_editor(source_path, target_w, target_h):
            return
        try:
            os.makedirs(self._cache_dir, exist_ok=True)
            if ptype == 'card':
                cache_path = os.path.join(self._cache_dir, "card_custom.png")
                self._card_cache_path = cache_path
            else:
                cache_path = os.path.join(self._cache_dir, "avatar_custom.png")
                self._avatar_cache_path = cache_path
            tmp_path = cache_path + '.tmp'
            thumb.save(tmp_path, 'PNG')
            os.replace(tmp_path, cache_path)
        except Exception as e:
            debug_log(f"载入预设: 写入缓存失败: {e}")
            QMessageBox.critical(self, t('tip'), t('preset_load_failed').format(e))
            return
        state = rec.get('state') if isinstance(rec.get('state'), dict) else {}
        self._apply_editor_sliders_from_state(state)
        effective_state = dict(state)
        if 'sel' not in effective_state:
            # 旧版/无选区状态预设：源图即目标尺寸裁剪图，按整张图恢复
            effective_state.setdefault('zoom', 1.0)
            effective_state.setdefault('offset', [0, 0])
            effective_state['sel'] = [0.0, 0.0, 1.0, 1.0]
        try:
            self.crop_widget.apply_state(effective_state)
        except Exception as e:
            debug_log(f"载入预设: 恢复编辑状态失败: {e}")
        self._current_edit_type = ptype
        if ptype == 'card':
            self.edit_type_label.setText(t('edit_type_card').format(CARD_WIDTH, CARD_HEIGHT))
        else:
            self.edit_type_label.setText(t('edit_type_avatar').format(AVATAR_WIDTH, AVATAR_HEIGHT))
        self.btn_crop_ok.setEnabled(True)
        # 缩略图以预设保存时的最终效果为准
        self._update_preview(QPixmap(cache_path))
        self._select_preset_by_id(rec.get('id'))
        self._update_next_button()
        self.crop_widget.setFocus()
        self.status_label.setText(t('preset_loaded').format(rec.get('name', '')))
        debug_log(f"预设已载入: {rec}")

    def _on_delete_preset(self):
        if self._warn_if_applying():
            return
        rec = self._selected_preset()
        if rec is None:
            QMessageBox.information(self, t('tip'), t('preset_no_selection'))
            return
        ret = QMessageBox.question(self, t('tip'), t('preset_delete_confirm').format(rec.get('name', '')),
                                   QMessageBox.Yes | QMessageBox.No)
        if ret != QMessageBox.Yes:
            return
        try:
            preset_store.delete_preset(rec.get('id'))
        except Exception as e:
            debug_log(f"删除预设失败: {e}")
            QMessageBox.critical(self, t('tip'), t('preset_delete_failed').format(e))
            return
        self._refresh_preset_combo()
        self.status_label.setText(t('preset_deleted').format(rec.get('name', '')))
        debug_log(f"预设已删除: {rec}")

    def _save_config(self, target_pkg=None):
        try:
            config = {}
            if os.path.exists(self._config_path):
                try:
                    with open(self._config_path, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                    if not isinstance(config, dict):
                        config = {}
                except Exception as e:
                    # 已有配置损坏/读取失败时不以空字典覆盖，避免抹掉 language/debug 等设置
                    debug_log(f"读取已有配置失败，跳过本次写入以保护原文件: {e}")
                    return
            game_path = self.game_path_edit.text().strip()
            if game_path:
                config['game_path'] = game_path
            if target_pkg is not None:
                config['target_pkg'] = target_pkg
            elif hasattr(self, '_target_pkg_info') and self._target_pkg_info:
                config['target_pkg'] = self._target_pkg_info
            config['quick_n'] = self.quick_n_spin.value()
            if hasattr(self, 'color_comp_check'):
                config['color_compensation'] = self.color_comp_check.isChecked()
            if self._card_result:
                config['card_result'] = self._card_result
            else:
                config.pop('card_result', None)
            if self._avatar_result:
                config['avatar_result'] = self._avatar_result
            else:
                config.pop('avatar_result', None)
            _write_json_atomic(self._config_path, config)
            debug_log(f"配置已保存: {self._config_path}")
        except Exception as e:
            debug_log(f"保存配置异常: {e}")

    # ==================== PKG 扫描 / 搜索 ====================

    def _is_applying(self):
        return self._apply_thread is not None and self._apply_thread.is_alive()

    def _is_search_running(self):
        return self._search_thread is not None and self._search_thread.isRunning()

    def _warn_if_applying(self):
        if self._is_applying():
            QMessageBox.information(self, t('tip'), t('msg_busy_applying'))
            return True
        return False

    def _set_searching_ui(self, searching):
        self.btn_search.setEnabled((not searching) and bool(self._pkg_files))
        self.btn_stop.setEnabled(searching)
        self.btn_scan.setEnabled(not searching)
        self.btn_browse.setEnabled(not searching)
        self.radio_quick.setEnabled(not searching)
        self.radio_deep.setEnabled(not searching)
        self.quick_n_spin.setEnabled(not searching)

    def _is_path_in_current_container(self, path):
        """校验 pkg 绝对路径位于当前界面所选游戏目录的 container 下"""
        if not path:
            return False
        try:
            cdir = find_container_dir(self.game_path_edit.text().strip())
            if not cdir:
                return False
            ncd = os.path.normcase(os.path.normpath(cdir))
            np = os.path.normcase(os.path.normpath(os.path.abspath(path)))
            return os.path.commonpath([np, ncd]) == ncd
        except (ValueError, OSError):
            return False

    def _result_identity(self, r):
        if not r:
            return None
        return (os.path.normcase(os.path.abspath(r.get('pkg_path', ''))), str(r.get('path_id')))

    def _browse_game_path(self):
        if self._warn_if_applying():
            return
        if self._is_search_running():
            QMessageBox.information(self, t('tip'), t('msg_busy_applying'))
            return
        d = QFileDialog.getExistingDirectory(self, t('msg_select_dir'))
        if d:
            debug_log(f"用户选择游戏目录: {d}")
            self.game_path_edit.setText(d)
            # 切换游戏目录后清理不属于新目录的旧搜索结果，防止写到别的客户端
            if self._card_result and not self._is_path_in_current_container(self._card_result.get('pkg_path')):
                self._card_result = None
            if self._avatar_result and not self._is_path_in_current_container(self._avatar_result.get('pkg_path')):
                self._avatar_result = None
            self._update_assigned_label()
            self.btn_import_card.setEnabled(self._card_result is not None)
            self.btn_import_avatar.setEnabled(self._avatar_result is not None)
            self._update_next_button()
            self._save_config()
            self._scan_pkg_files()

    def _scan_pkg_files(self):
        if self._warn_if_applying() or self._is_search_running():
            return
        game_path = self.game_path_edit.text().strip()
        if not game_path:
            debug_log("_scan_pkg_files: game_path为空，跳过")
            return
        container_dir = find_container_dir(game_path)
        if container_dir is None:
            debug_log(f"_scan_pkg_files: 未找到container目录, game_path={game_path}")
            QMessageBox.warning(self, t('tip'),
                t('msg_no_container').format(game_path))
            return
        debug_log(f"_scan_pkg_files: container_dir={container_dir}")
        self._pkg_files = []
        skipped = 0
        skipped_meta = 0
        try:
            names = os.listdir(container_dir)
        except OSError as e:
            debug_log(f"读取 container 目录失败: {e}")
            QMessageBox.warning(self, t('tip'), t('msg_no_container').format(game_path))
            return
        for f in names:
            if f.lower().endswith('.pkg'):
                if f.lower() in PkgFile.EXCLUDED_PKGS:
                    skipped_meta += 1
                    continue
                full_path = os.path.join(container_dir, f)
                try:
                    fsize = os.path.getsize(full_path)
                    if fsize > PkgFile.MAX_PKG_SIZE:
                        skipped += 1
                        continue
                except OSError:
                    continue
                self._pkg_files.append(full_path)
        self._pkg_files.sort()
        workers = PkgSearchThread.calc_workers(self._pkg_files)
        debug_log(f"_scan_pkg_files: 找到{len(self._pkg_files)}个PKG, 跳过{skipped}个>1G, {skipped_meta}个meta, 线程数={workers}")
        self.btn_search.setEnabled(len(self._pkg_files) > 0 and not self._is_search_running())
        self.search_log.appendPlainText(
            t('msg_scan_done').format(len(self._pkg_files), skipped, skipped_meta, workers)
        )
        self.status_label.setText(t('status_scanned').format(len(self._pkg_files)))
        self._save_config()

    def _do_search(self):
        if self._warn_if_applying() or self._is_search_running():
            return
        asset_type = "Texture2D"
        asset_name = "personalzone_player_bg"
        if not self._pkg_files:
            QMessageBox.warning(self, t('tip'), t('msg_no_pkg_scanned'))
            return
        self.result_table.setRowCount(0)
        self.search_log.clear()
        self._found_results = []
        self._found_keys = set()
        self.progress_bar.setValue(0)
        workers = PkgSearchThread.calc_workers(self._pkg_files)
        mode_str = t('radio_quick') if self.radio_quick.isChecked() else t('radio_full')
        debug_log(f"开始PKG搜索: 模式={mode_str}, 类型={asset_type}, 名称={asset_name}, PKG数={len(self._pkg_files)}, 线程={workers}")
        self.search_log.appendPlainText(
            t('msg_search_start').format(mode_str, asset_type, asset_name, len(self._pkg_files), workers)
        )
        self._set_searching_ui(True)
        self.status_label.setText(t('status_searching'))
        # 快速模式：优先尝试从上次记录的pkg路径预检测，命中则跳过全量扫描
        if self.radio_quick.isChecked():
            candidates = self._get_cached_quick_pkgs()
            if candidates:
                debug_log(f"预查找: 候选{len(candidates)}个pkg: {[os.path.basename(p) for p in candidates]}")
                self.search_log.appendPlainText(
                    t('msg_pre_search').format(len(candidates))
                )
                self._start_search_thread(candidates, asset_type, asset_name, workers, stage='pre')
                return
        self._start_search_thread(self._pkg_files, asset_type, asset_name, workers, stage='full')

    def _get_cached_quick_pkgs(self):
        """从config读取上次快速查找使用的pkg路径，且必须属于当前已扫描的 PKG 列表"""
        current_map = {
            os.path.normcase(os.path.abspath(p)): p for p in self._pkg_files
        }
        candidates = []
        seen = set()
        try:
            if os.path.exists(self._config_path):
                with open(self._config_path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                for key in ('card_result', 'avatar_result'):
                    r = cfg.get(key) or {}
                    p = r.get('pkg_path', '')
                    if not p:
                        continue
                    norm = os.path.normcase(os.path.abspath(p))
                    if norm in seen or norm not in current_map:
                        continue
                    p_real = current_map[norm]
                    if not os.path.isfile(p_real):
                        continue
                    try:
                        if os.path.getsize(p_real) > PkgFile.MAX_PKG_SIZE:
                            continue
                    except OSError:
                        continue
                    if os.path.basename(p_real).lower() in PkgFile.EXCLUDED_PKGS:
                        continue
                    candidates.append(p_real)
                    seen.add(norm)
        except Exception as e:
            debug_log(f"读取缓存的PKG路径失败: {e}")
        return candidates

    def _start_search_thread(self, pkg_files, asset_type, asset_name, workers, stage):
        """启动PkgSearchThread，stage标记预检测/全量；拒绝并发覆盖运行中的线程"""
        if self._search_thread is not None and self._search_thread.isRunning():
            debug_log("拒绝启动新搜索：已有搜索线程正在运行")
            return
        self._search_stage = stage
        self._search_candidates_count = len(pkg_files)
        # UnityPy 首次加载较重（约 75MB 内存），在主线程预热后再启动搜索线程
        preload_unitypy()
        t = PkgSearchThread(pkg_files, asset_type, asset_name, max_workers=workers)
        self._search_thread = t
        t.progress.connect(self._on_search_progress)
        t.found.connect(self._on_search_found)
        # 用 Qt 内置 finished（run 完全退出后才发射）做收尾，旧线程不会在运行中被替换销毁
        t.finished.connect(lambda _t=t: self._on_search_thread_done(_t))
        t.start()

    def _stop_search(self):
        if self._search_thread and self._search_thread.isRunning():
            self._search_thread.stop(by_user=True)
            self.btn_stop.setEnabled(False)
            debug_log("用户停止搜索")
            self.search_log.appendPlainText(t('msg_search_stopped'))

    def _on_search_progress(self, current, total, msg):
        sender = self.sender()
        if sender is not None and sender is not self._search_thread:
            return
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)
        self.status_label.setText(t('status_searching_progress').format(current, total, msg))

    def _on_search_found(self, pkg_path, class_name, asset_name, path_id, entry_index):
        sender = self.sender()
        if sender is not None and sender is not self._search_thread:
            return
        if asset_name.lower() in EXCLUDED_ASSET_NAMES:
            debug_log(f"搜索排除废弃资源: {asset_name} in {os.path.basename(pkg_path)}")
            self.search_log.appendPlainText(t('msg_search_excluded').format(asset_name, os.path.basename(pkg_path)))
            return
        dedup_key = (os.path.normcase(os.path.abspath(pkg_path)), int(entry_index), str(path_id))
        if dedup_key in self._found_keys:
            return
        self._found_keys.add(dedup_key)
        debug_log(f"搜索找到: {asset_name} ({class_name}) in {os.path.basename(pkg_path)} 条目#{entry_index}")
        row = self.result_table.rowCount()
        self.result_table.setRowCount(row + 1)
        self.result_table.setItem(row, 0, QTableWidgetItem(os.path.basename(pkg_path)))
        self.result_table.setItem(row, 1, QTableWidgetItem(class_name))
        self.result_table.setItem(row, 2, QTableWidgetItem(asset_name))
        self.result_table.setItem(row, 3, QTableWidgetItem(""))
        self._found_results.append({
            'pkg_path': pkg_path, 'class_name': class_name,
            'asset_name': asset_name, 'path_id': path_id, 'entry_index': entry_index,
        })
        self.search_log.appendPlainText(
            t('msg_search_found').format(asset_name, class_name, os.path.basename(pkg_path), entry_index)
        )
        if self.radio_quick.isChecked():
            n = self.quick_n_spin.value()
            unique_pkgs = set(r['pkg_path'] for r in self._found_results)
            if len(unique_pkgs) >= n:
                if self._search_thread and self._search_thread.isRunning():
                    # 自动达标提前停止（非用户取消）：快速模式下预查找/全量扫描都适用
                    self._search_thread.stop()
                    debug_log(f"快速查找: 已找到{n}个数据包，停止")
                    self.search_log.appendPlainText(t('msg_quick_stop').format(n))

    def _on_search_thread_done(self, thread):
        if thread is not self._search_thread:
            thread.deleteLater()
            return
        found_count, scanned_count, user_stopped = getattr(thread, 'result_summary', (0, 0, False))
        self._search_thread = None
        thread.deleteLater()

        self.progress_bar.setValue(0)
        self._set_searching_ui(False)

        actual_found = len(self._found_results)
        debug_log(f"搜索完成(stage={self._search_stage}, user_stopped={user_stopped}): 扫描{scanned_count}个PKG, 找到{actual_found}个有效匹配")
        if self._search_stage == 'pre':
            n = self.quick_n_spin.value()
            unique_pkgs = {r['pkg_path'] for r in self._found_results}
            target = min(n, self._search_candidates_count)
            # 命中目标，或用户中途停止且已有结果：直接应用已找到的结果，不再转全量
            if actual_found > 0 and (len(unique_pkgs) >= target or user_stopped):
                debug_log(f"预查找应用结果: unique={len(unique_pkgs)}/{target}, user_stopped={user_stopped}")
                if not user_stopped:
                    self.search_log.appendPlainText(t('msg_pre_search_hit'))
                self._apply_search_results(scanned_count, actual_found)
                return
            if user_stopped:
                # 用户停止且无结果：只恢复状态，不自动转全量扫描
                self.status_label.setText(t('msg_search_stopped'))
                return
            debug_log(f"预查找未命中(unique={len(unique_pkgs)}/{target})，回退全量")
            self.search_log.appendPlainText(t('msg_pre_search_miss'))
            self._set_searching_ui(True)
            self.status_label.setText(t('status_full_searching'))
            workers = PkgSearchThread.calc_workers(self._pkg_files)
            self._start_search_thread(self._pkg_files, "Texture2D", "personalzone_player_bg", workers, stage='full')
            return
        # 全量/快速全量：正常结束或用户手动停止，都应用已有结果（与旧版行为一致）
        self._apply_search_results(scanned_count, actual_found)

    def _apply_search_results(self, scanned_count, actual_found):
        """应用搜索结果：自动分配名片/头像、保存配置、提示用户"""
        self.status_label.setText(t('status_search_done').format(scanned_count, actual_found))
        if actual_found > 0:
            first_result = self._found_results[0]
            pkg_path = first_result['pkg_path']
            self._target_pkg_info = {
                'name': os.path.basename(pkg_path), 'path': pkg_path,
                'asset_name': first_result['asset_name'],
            }
            self._auto_assign()
            QMessageBox.information(self, t('tip'),
                t('msg_search_complete').format(actual_found))
            self.tabs.setCurrentIndex(1)
        else:
            self.tabs.setTabEnabled(1, False)
            self.tabs.setTabEnabled(2, False)
            QMessageBox.information(self, t('tip'),
                t('msg_search_no_result').format(scanned_count))

    def _auto_assign(self):
        # 先清空旧槽位，避免结果不足时残留上一次/配置里的旧分配
        self._card_result = None
        self._avatar_result = None
        for row in range(self.result_table.rowCount()):
            self.result_table.setItem(row, 3, QTableWidgetItem(""))
        if len(self._found_results) >= 1:
            self._card_result = self._found_results[0]
            self._update_table_assign(0, t('workflow_card'))
            debug_log(f"自动分配名片: {self._card_result['asset_name']}")
            for idx in range(1, len(self._found_results)):
                if self._result_identity(self._found_results[idx]) != self._result_identity(self._card_result):
                    self._avatar_result = self._found_results[idx]
                    self._update_table_assign(idx, t('workflow_avatar'))
                    break
            if self._avatar_result:
                debug_log(f"自动分配头像: {self._avatar_result['asset_name']}")
        self._update_assigned_label()
        self._save_config()
        self.btn_import_card.setEnabled(self._card_result is not None)
        self.btn_import_avatar.setEnabled(self._avatar_result is not None)
        self._update_next_button()
        if self._found_results:
            self.tabs.setTabEnabled(1, True)
            self.tabs.setTabEnabled(2, False)
        if self._card_result:
            self._check_asset_index_hint(self._card_result['asset_name'])
        if self._avatar_result:
            self._check_asset_index_hint(self._avatar_result['asset_name'])

    def _assign_card(self):
        if self._warn_if_applying():
            return
        result = self._get_selected_result()
        if result:
            if self._avatar_result and self._result_identity(result) == self._result_identity(self._avatar_result):
                QMessageBox.warning(self, t('tip'), t('msg_same_target_assign'))
                return
            self._card_result = result
            debug_log(f"手动分配名片: {result['asset_name']}")
            self._update_table_assign(self.result_table.currentRow(), t('workflow_card'))
            self._update_assigned_label()
            self._save_config()
            self.btn_import_card.setEnabled(True)
            self._check_asset_index_hint(result['asset_name'])

    def _assign_avatar(self):
        if self._warn_if_applying():
            return
        result = self._get_selected_result()
        if result:
            if self._card_result and self._result_identity(result) == self._result_identity(self._card_result):
                QMessageBox.warning(self, t('tip'), t('msg_same_target_assign'))
                return
            self._avatar_result = result
            debug_log(f"手动分配头像: {result['asset_name']}")
            self._update_table_assign(self.result_table.currentRow(), t('workflow_avatar'))
            self._update_assigned_label()
            self._save_config()
            self.btn_import_avatar.setEnabled(True)
            self._check_asset_index_hint(result['asset_name'])

    def _update_table_assign(self, row, assign_type):
        if 0 <= row < self.result_table.rowCount():
            self.result_table.setItem(row, 3, QTableWidgetItem(assign_type))

    def _update_assigned_label(self):
        card_name = self._card_result['asset_name'] if self._card_result else t('not_selected')
        avatar_name = self._avatar_result['asset_name'] if self._avatar_result else t('not_selected')
        self.assigned_label.setText(t('assigned_label').format(card_name, avatar_name))

    def _check_asset_index_hint(self, asset_name):
        """检查资源名末尾数字是否超过12，超过则显示提示"""
        match = re.search(r'(\d+)$', asset_name)
        if match and int(match.group(1)) > 12:
            QMessageBox.information(self, t('tip'), t('msg_asset_index_high'))

    def _get_selected_result(self):
        rows = self.result_table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.warning(self, t('tip'), t('msg_select_result'))
            return None
        row = rows[0].row()
        if row < len(self._found_results):
            return self._found_results[row]
        return None

    # ==================== 图片编辑 ====================

    def _import_card_image(self):
        if self._warn_if_applying():
            return
        in_path, _ = QFileDialog.getOpenFileName(
            self, t('file_select_card'), "", t('file_filter_image'))
        if in_path:
            debug_log(f"导入名片图片: {in_path}")
            if self._load_image_to_editor(in_path, CARD_WIDTH, CARD_HEIGHT):
                self._current_edit_type = 'card'
                self.edit_type_label.setText(t('edit_type_card').format(CARD_WIDTH, CARD_HEIGHT))
                self.btn_crop_ok.setEnabled(True)
                self._current_source_path = in_path
                self._clear_preset_selection()
                self._clear_preset_status()
                self.crop_widget.setFocus()

    def _import_avatar_image(self):
        if self._warn_if_applying():
            return
        in_path, _ = QFileDialog.getOpenFileName(
            self, t('file_select_avatar'), "", t('file_filter_image'))
        if in_path:
            debug_log(f"导入头像图片: {in_path}")
            if self._load_image_to_editor(in_path, AVATAR_WIDTH, AVATAR_HEIGHT):
                self._current_edit_type = 'avatar'
                self.edit_type_label.setText(t('edit_type_avatar').format(AVATAR_WIDTH, AVATAR_HEIGHT))
                self.btn_crop_ok.setEnabled(True)
                self._current_source_path = in_path
                self._clear_preset_selection()
                self._clear_preset_status()
                self.crop_widget.setFocus()

    def _reset_editor_sliders_ui(self, include_zoom=True):
        """批量复位滑块 UI（阻断信号，避免连发多次全图重建）"""
        sliders = [
            (self.brightness_slider, self.brightness_val_label, 0, "0"),
            (self.contrast_slider, self.contrast_val_label, 0, "0"),
            (self.saturation_slider, self.saturation_val_label, 0, "0"),
            (self.temperature_slider, self.temperature_val_label, 0, "0"),
        ]
        if include_zoom:
            sliders.append((self.zoom_slider, self.zoom_val_label, 100, "100%"))
        for slider, label, value, text in sliders:
            slider.blockSignals(True)
            slider.setValue(value)
            slider.blockSignals(False)
            label.setText(text)

    def _load_image_to_editor(self, image_path, target_w, target_h):
        """加载并转换图片到编辑器；完整成功才提交状态并返回 True，失败返回 False"""
        debug_log(f"加载图片到编辑器: path={image_path}, target={target_w}x{target_h}")
        try:
            with Image.open(image_path) as im:
                debug_log(f"图片原始: size={im.size}, mode={im.mode}, format={im.format}")
                im.load()
                if im.mode != 'RGBA':
                    im = im.convert('RGBA')
                w, h = im.size
                data = im.tobytes()
                qimg = QImage(data, w, h, w * 4, QImage.Format_RGBA8888)
                pixmap = QPixmap.fromImage(qimg)
        except (Image.DecompressionBombError, Image.DecompressionBombWarning) as e:
            debug_log(f"图片像素超限触发炸弹保护: {e}")
            QMessageBox.critical(self, t('msg_image_load_title'),
                t('msg_image_load_failed').format(image_path, t('msg_image_too_large').format(e)))
            return False
        except Exception as e:
            debug_log(f"图片加载/解码失败: {type(e).__name__}: {e}")
            QMessageBox.critical(self, t('msg_image_load_title'),
                t('msg_image_load_failed').format(image_path, e))
            return False

        try:
            if pixmap.isNull():
                QMessageBox.critical(self, t('msg_image_load_title'),
                    t('msg_image_invalid').format(image_path))
                return False
            self.crop_widget.target_w = target_w
            self.crop_widget.target_h = target_h
            self.crop_widget.aspect_ratio = target_w / target_h
            self._reset_editor_sliders_ui()
            # set_image 内部已统一清零四项调色与缩放并单次重建预览
            self.crop_widget.set_image(pixmap)
            self.tabs.setCurrentIndex(1)
            self._current_source_path = image_path
            debug_log(f"图片加载到编辑器成功: {w}x{h}")
            return True
        except Exception as e:
            debug_log(f"图片处理失败: {e}")
            QMessageBox.critical(self, t('msg_image_process_title'),
                t('msg_image_process_failed').format(image_path, e))
            return False

    def _on_brightness_changed(self, val):
        self.brightness_val_label.setText(str(val))
        self.crop_widget.set_brightness(val)

    def _on_contrast_changed(self, val):
        self.contrast_val_label.setText(str(val))
        self.crop_widget.set_contrast(val)

    def _on_saturation_changed(self, val):
        self.saturation_val_label.setText(str(val))
        self.crop_widget.set_saturation(val)

    def _on_temperature_changed(self, val):
        self.temperature_val_label.setText(str(val))
        self.crop_widget.set_temperature(val)

    def _on_zoom_changed(self, val):
        self.zoom_val_label.setText(f"{val}%")
        self.crop_widget.set_zoom(val / 100.0)

    def _reset_position(self):
        self.crop_widget.reset_position()
        self.zoom_slider.blockSignals(True)
        self.zoom_slider.setValue(100)
        self.zoom_slider.blockSignals(False)
        self.zoom_val_label.setText("100%")
        self._clear_preset_selection()
        self._clear_preset_status()

    def _reset_adjustments(self):
        # 「重置图片」只恢复四项调色参数，缩放/位置由「复位图片」负责，避免滑块与内部缩放状态不一致
        self._reset_editor_sliders_ui(include_zoom=False)
        self.crop_widget.reset_adjustments()
        self._clear_preset_selection()
        self._clear_preset_status()

    def _apply_editor_sliders_from_state(self, state):
        """载入预设恢复状态时同步四项调色滑块 UI（阻断信号避免重复计算）。"""
        def _clamp(v):
            try:
                return max(-100, min(100, int(round(float(v)))))
            except (TypeError, ValueError):
                return 0
        rows = [
            (self.brightness_slider, self.brightness_val_label, _clamp(state.get('brightness', 0))),
            (self.contrast_slider, self.contrast_val_label, _clamp(state.get('contrast', 0))),
            (self.saturation_slider, self.saturation_val_label, _clamp(state.get('saturation', 0))),
            (self.temperature_slider, self.temperature_val_label, _clamp(state.get('temperature', 0))),
        ]
        for slider, label, val in rows:
            slider.blockSignals(True)
            slider.setValue(val)
            slider.blockSignals(False)
            label.setText(str(val))

    def _on_crop_zoom_changed(self, z):
        """crop_widget 内部缩放变化（如滚轮）回写滑块：四舍五入且阻断信号防止回环"""
        pct = max(1, min(300, int(round(z * 100))))
        self.zoom_slider.blockSignals(True)
        self.zoom_slider.setValue(pct)
        self.zoom_slider.blockSignals(False)
        self.zoom_val_label.setText(f"{pct}%")

    def _set_thumb_from_source(self, pixmap):
        if pixmap is not None and not pixmap.isNull():
            scaled = pixmap.scaled(self.thumb_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            draw_preview_border(scaled)
            self.thumb_label.setPixmap(scaled)
        else:
            self.thumb_label.clear()

    def _update_preview(self, pixmap):
        if pixmap and not pixmap.isNull():
            self._last_preview_source = pixmap
            if not self._preset_hover_active:
                self._set_thumb_from_source(pixmap)
        else:
            self._last_preview_source = None
            if not self._preset_hover_active:
                self.thumb_label.clear()
        # 复用本次已生成的预览 pixmap，避免大图预览窗口再算一遍裁剪
        self._update_preview_dialog(pixmap)

    def _on_preview_dialog_destroyed(self, dlg=None):
        if dlg is not None and self._preview_dialog is not None and self._preview_dialog is not dlg:
            return
        self._preview_dialog = None

    def _show_preview_dialog(self):
        if self._preview_dialog is not None and not self._preview_dialog.isVisible():
            # 已关闭但延迟销毁尚未完成：丢弃旧引用，重新创建
            self._preview_dialog = None
        if self._preview_dialog is not None:
            # 复用已存在实例
            if self.crop_widget.has_image():
                self._update_preview_dialog()
            else:
                self._show_easter_egg()
            self._preview_dialog.show()
            self._preview_dialog.raise_()
            self._preview_dialog.activateWindow()
            return
        self._preview_dialog = QDialog(self, Qt.Window)
        self._preview_dialog.setAttribute(Qt.WA_DeleteOnClose, True)
        self._preview_dialog.destroyed.connect(
            lambda *_args, _d=self._preview_dialog: self._on_preview_dialog_destroyed(_d))
        self._preview_dialog.setWindowTitle(t('preview_title'))
        self._preview_dialog.setStyleSheet("background-color: #2B2B2B;")
        self._preview_dialog.setWindowFlags(self._preview_dialog.windowFlags() | Qt.WindowMinMaxButtonsHint)
        layout = QVBoxLayout(self._preview_dialog)
        self._preview_dialog_label = QLabel()
        self._preview_dialog_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._preview_dialog_label)
        # 彩蛋提示文本（仅在未载入图片的彩蛋状态下显示）
        self._preview_hint_label = QLabel(t('easter_egg_hint'))
        self._preview_hint_label.setAlignment(Qt.AlignCenter)
        self._preview_hint_label.setStyleSheet("color: #aaaaaa; font-size: 12px; padding: 4px;")
        self._preview_hint_label.hide()
        layout.addWidget(self._preview_hint_label)
        btn_close = QPushButton(t('close'))
        btn_close.setStyleSheet(_btn_style("#555", "#777", padding="6px 20px"))
        btn_close.clicked.connect(self._preview_dialog.close)
        layout.addWidget(btn_close, alignment=Qt.AlignCenter)
        self._preview_dialog.show()
        if self.crop_widget.has_image():
            self._update_preview_dialog()
        else:
            self._show_easter_egg()

    def _show_easter_egg(self):
        """未载入任何图片时点击预览触发的彩蛋：展示 Easteregg.jpg + 提示文本"""
        debug_log("预览彩蛋触发: 未载入任何图片")
        img_path = resource_path(os.path.join('image', IMAGE_EASTEREGG))
        if os.path.exists(img_path):
            pix = QPixmap(img_path)
            if not pix.isNull():
                # 与正常预览一致的适屏缩放（不超过图片原始尺寸）
                screen = QApplication.primaryScreen()
                if screen is not None:
                    screen_geo = screen.geometry()
                    max_w = min(pix.width(), screen_geo.width() - 100)
                    max_h = min(pix.height(), screen_geo.height() - 100)
                else:
                    # 回退：使用固定最大尺寸，避免在无屏幕环境下崩溃
                    max_w = min(pix.width(), 1600)
                    max_h = min(pix.height(), 900)
                scaled = pix.scaled(max_w, max_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self._preview_dialog_label.setPixmap(scaled)
            else:
                debug_log(f"预览彩蛋图片无效: {img_path}")
        else:
            debug_log(f"预览彩蛋图片不存在: {img_path}")
        self._preview_hint_label.setText(t('easter_egg_hint'))
        self._preview_hint_label.show()
        self._preview_dialog.setWindowTitle(t('preview_title'))

    def _update_preview_dialog(self, pixmap=None):
        if self._preview_dialog is None or not self._preview_dialog.isVisible():
            return
        # 优先复用调用方刚生成的预览 pixmap；未传入时用缓存的最近预览，避免重复裁剪计算
        if pixmap is None:
            pixmap = self._last_preview_source
        if pixmap is None or pixmap.isNull():
            pixmap = self.crop_widget.get_preview_pixmap()
        if pixmap is None or pixmap.isNull():
            return
        w, h = pixmap.width(), pixmap.height()
        hint = getattr(self, '_preview_hint_label', None)
        if hint is not None:
            hint.hide()
        screen = QApplication.primaryScreen()
        if screen is not None:
            screen_geo = screen.geometry()
            max_w = min(w, screen_geo.width() - 100)
            max_h = min(h, screen_geo.height() - 100)
        else:
            max_w = min(w, 1600)
            max_h = min(h, 900)
        scaled = pixmap.scaled(max_w, max_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        draw_preview_border(scaled)
        self._preview_dialog_label.setPixmap(scaled)
        self._preview_dialog.setWindowTitle(t('preview_title_size').format(w, h))

    def _confirm_crop(self):
        if self._warn_if_applying():
            return
        if self._current_edit_type not in ('card', 'avatar'):
            QMessageBox.warning(self, t('tip'), t('msg_no_crop_image'))
            return
        cropped = self.crop_widget.get_cropped_image()
        if cropped is None:
            debug_log("裁剪确认: 没有可裁剪的图片")
            QMessageBox.warning(self, t('tip'), t('msg_no_crop_image'))
            return
        final_path = ""
        try:
            os.makedirs(self._cache_dir, exist_ok=True)
            if self._current_edit_type == 'card':
                final_path = os.path.join(self._cache_dir, "card_custom.png")
                self._card_cache_path = final_path
                log_key = 'log_card_saved'
            else:
                final_path = os.path.join(self._cache_dir, "avatar_custom.png")
                self._avatar_cache_path = final_path
                log_key = 'log_avatar_saved'
            # 临时文件 + 原子替换，避免写包线程读取到写入一半的 PNG
            tmp_path = final_path + '.tmp'
            cropped.save(tmp_path, 'PNG')
            os.replace(tmp_path, final_path)
        except Exception as e:
            debug_log(f"保存裁剪结果失败: {e}")
            QMessageBox.critical(self, t('msg_image_process_title'),
                t('msg_image_process_failed').format(final_path, e))
            return
        debug_log(f"裁剪结果已保存: {final_path} ({cropped.width}x{cropped.height})")
        self.search_log.appendPlainText(t(log_key))
        # 确认裁剪后同步右侧预览为实际落盘效果
        self._update_preview(QPixmap(final_path))
        self._update_next_button()
        type_name = t('workflow_card') if self._current_edit_type == 'card' else t('workflow_avatar')
        QMessageBox.information(self, t('tip'),
            t('msg_crop_done').format(type_name, cropped.width, cropped.height))

    def _update_next_button(self):
        has_card = bool(self._card_cache_path and os.path.exists(self._card_cache_path) and self._card_result)
        has_avatar = bool(self._avatar_cache_path and os.path.exists(self._avatar_cache_path) and self._avatar_result)
        self.btn_next_step.setEnabled(has_card or has_avatar)

    # ==================== PKG 应用 / 备份还原 / 退出 ====================

    def _apply_changes(self):
        if self._warn_if_applying():
            return
        if self._is_search_running():
            QMessageBox.information(self, t('tip'), t('msg_busy_applying'))
            return
        tasks = []
        if self._card_cache_path and os.path.exists(self._card_cache_path) and self._card_result:
            tasks.append((t('workflow_card'), self._card_result, self._card_cache_path))
        if self._avatar_cache_path and os.path.exists(self._avatar_cache_path) and self._avatar_result:
            tasks.append((t('workflow_avatar'), self._avatar_result, self._avatar_cache_path))
        if not tasks:
            debug_log("应用修改: 没有可应用的任务")
            QMessageBox.warning(self, t('tip'), t('msg_no_task'))
            return

        # 安全边界：只允许写入当前所选游戏目录下的 container，拒绝跨客户端误改
        for _label, _result, _cp in tasks:
            if not self._is_path_in_current_container(_result.get('pkg_path')):
                debug_log(f"拒绝应用：目标包不在当前游戏 container 下: {_result.get('pkg_path')}")
                QMessageBox.warning(self, t('tip'), t('msg_cross_client_pkg'))
                return

        self.status_label.setText(t('status_applying'))
        self.progress_bar.setValue(5)
        self.btn_next_step.setEnabled(False)
        self.btn_import_card.setEnabled(False)
        self.btn_import_avatar.setEnabled(False)
        self.btn_crop_ok.setEnabled(False)
        self.btn_restore.setEnabled(False)
        self.btn_browse.setEnabled(False)
        self.btn_settings.setEnabled(False)
        self.btn_scan.setEnabled(False)
        self.btn_search.setEnabled(False)

        self._apply_msg_queue = queue.Queue()
        debug_log(f"启动应用修改子线程: {len(tasks)}个任务, bak_dir={self._bak_dir}")
        # UnityPy 首次加载较重（约 75MB 内存），在主线程预热后再启动写包线程
        preload_unitypy()

        msg_queue = self._apply_msg_queue

        def worker():
            try:
                success = apply_changes(
                    tasks,
                    progress_callback=lambda pct: msg_queue.put(('progress', pct)),
                    log_callback=lambda msg: msg_queue.put(('log', msg)),
                    bak_dir=self._bak_dir,
                )
            except Exception as e:
                import traceback
                debug_log(f"应用修改子线程异常: {e}")
                debug_log(traceback.format_exc())
                success = False
            msg_queue.put(('done', success))

        # 非 daemon：确保万一进程退出时解释器也会等写包线程完成，不会在 wb 写一半强杀
        self._apply_thread = threading.Thread(target=worker, daemon=False)
        self._apply_thread.start()

        self._apply_poll_timer = QTimer(self)
        self._apply_poll_timer.timeout.connect(self._poll_apply_queue)
        self._apply_poll_timer.start(50)

    def _poll_apply_queue(self):
        """主线程轮询子线程消息队列，安全更新UI"""
        drained = False
        while not drained:
            try:
                kind, payload = self._apply_msg_queue.get_nowait()
            except queue.Empty:
                drained = True
                break
            if kind == 'progress':
                self.progress_bar.setValue(payload)
            elif kind == 'log':
                self.search_log.appendPlainText(payload)
            elif kind == 'done':
                self._apply_poll_timer.stop()
                self._apply_poll_timer.deleteLater()
                self._apply_poll_timer = None
                self._on_apply_done(payload)
                return

    def _on_apply_done(self, success):
        if success:
            self.progress_bar.setValue(100)
            self._save_config()
            debug_log("应用修改完成")
            QMessageBox.information(self, t('tip'), t('msg_apply_done'))
            self.progress_bar.setValue(0)
            self.status_label.setText(t('status_applied'))
            self.tabs.setTabEnabled(2, True)
            self.tabs.setCurrentIndex(2)
            debug_log("PKG修改成功，跳转到更换操作选项卡")
        else:
            QMessageBox.critical(self, t('error'), t('msg_apply_error'))
            self.status_label.setText(t('status_apply_failed'))
            self.progress_bar.setValue(0)
        self._apply_thread = None
        self._update_next_button()
        self.btn_import_card.setEnabled(self._card_result is not None)
        self.btn_import_avatar.setEnabled(self._avatar_result is not None)
        self.btn_crop_ok.setEnabled(
            self.crop_widget.has_image() and self._current_edit_type in ('card', 'avatar')
        )
        self.btn_restore.setEnabled(True)
        self.btn_browse.setEnabled(True)
        self.btn_settings.setEnabled(True)
        self.btn_scan.setEnabled(True)
        self.btn_search.setEnabled(bool(self._pkg_files) and not self._is_search_running())
        debug_log("_on_apply_done: 槽函数结束")

    def _restore_backup(self):
        if self._warn_if_applying():
            return
        game_path = self.game_path_edit.text().strip()
        try:
            res = pkg_ops.restore_backup(
                self._bak_dir, self._config_path, game_path,
                log_callback=lambda msg: self.search_log.appendPlainText(msg),
                force=False,
            )
            if res['skipped']:
                names_preview = "\n".join(f"- {n} ({r})" for n, r in res['skipped'][:5])
                reply = QMessageBox.question(
                    self, t('tip'),
                    t('msg_restore_skipped_confirm').format(len(res['skipped']), names_preview),
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No
                )
                if reply == QMessageBox.Yes:
                    res2 = pkg_ops.restore_backup(
                        self._bak_dir, self._config_path, game_path,
                        log_callback=lambda msg: self.search_log.appendPlainText(msg),
                        force=True,
                    )
                    res['restored'] += res2['restored']
                    res['failed'].extend(res2['failed'])
                    res['skipped'] = res2['skipped']

            if res['failed'] or res['skipped']:
                pending = res['failed'] + res['skipped']
                detail = "\n".join(f"- {n}: {r}" for n, r in pending[:8])
                QMessageBox.warning(self, t('tip'),
                    t('msg_restore_partial_fail').format(res['restored'], len(pending), detail))
            elif res['restored'] > 0:
                self.status_label.setText(t('status_restored').format(res['restored']))
                QMessageBox.information(self, t('tip'),
                    t('msg_restore_done').format(res['restored']))
            else:
                QMessageBox.information(self, t('tip'), t('msg_no_backup'))
            self._save_config()
        except Exception as e:
            debug_log(f"还原备份异常: {e}")
            QMessageBox.warning(self, t('error'), f"{type(e).__name__}: {e}")

    def _cleanup_on_exit(self):
        """退出清理（幂等）：返回 (restored_count, unresolved_list)，备份失败保留"""
        if self._cleanup_done:
            return self._cleanup_result
        try:
            result = pkg_ops.cleanup_on_exit(
                self._bak_dir, self._cache_dir,
                self._config_path, self.game_path_edit.text().strip(),
                log_callback=lambda msg: self.search_log.appendPlainText(msg),
            )
        except Exception as e:
            debug_log(f"退出清理异常（已兜底）: {e}")
            result = (0, [('-', 'failed', str(e))])
        self._cleanup_result = result
        self._cleanup_done = True
        return result

    def _on_about_to_quit(self):
        """非 closeEvent 退出路径（如外部 quit）的兜底清理"""
        if self._cleanup_done:
            return
        if self._is_applying():
            return
        try:
            self._cleanup_on_exit()
        except Exception as e:
            debug_log(f"aboutToQuit 兜底清理异常: {e}")

    # ==================== 设置窗口 ====================

    def _open_data_dir(self):
        """在文件资源管理器中打开用户数据目录（配置、备份、日志所在位置）"""
        path = user_data_dir()
        debug_log(f"打开数据目录: {path}")
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(path)):
            debug_log(f"打开数据目录失败: {path}")
            QMessageBox.warning(self, t('tip'), t('msg_data_dir_open_fail').format(path))

    def show_migration_notice(self, items):
        """启动时静默迁移完成后的轻提示（状态栏 + 日志区，不打断用户）"""
        names = '、'.join(items)
        text = t('msg_data_migrated').format(names)
        self.status_label.setText(text)
        self.search_log.appendPlainText(text)
        debug_log(f"迁移完成提示: {names}")

    def _show_settings_dialog(self):
        """显示设置对话框"""
        if self._warn_if_applying():
            return
        from .constants import IMAGE_ABOUT
        from .i18n import get_language, set_language, SUPPORTED_LANGUAGES
        from .info_dialogs import show_about_dialog
        import json

        dlg = QDialog(self)
        dlg.setWindowTitle(t('dialog_settings_title'))
        dlg.setMinimumWidth(380)
        layout = QVBoxLayout(dlg)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # 语言设置
        lang_group = QGroupBox(t('settings_language'))
        lang_layout = QHBoxLayout(lang_group)
        lang_combo = QComboBox()
        lang_combo.addItem(t('lang_zh'), 'zh')
        lang_combo.addItem(t('lang_en'), 'en')
        lang_combo.addItem(t('lang_ja'), 'ja')
        current_lang = get_language()
        for i in range(lang_combo.count()):
            if lang_combo.itemData(i) == current_lang:
                lang_combo.setCurrentIndex(i)
                break
        lang_layout.addWidget(lang_combo)
        layout.addWidget(lang_group)

        # Debug 模式
        debug_group = QGroupBox(t('settings_debug'))
        debug_layout = QVBoxLayout(debug_group)
        debug_check = QCheckBox(t('settings_debug_hint'))
        debug_check.setChecked(is_debug_enabled())
        debug_layout.addWidget(debug_check)
        layout.addWidget(debug_group)

        # 其他设置
        other_group = QGroupBox(t('settings_other'))
        other_layout = QVBoxLayout(other_group)
        confirm_exit_check = QCheckBox(t('settings_confirm_exit_hint'))
        confirm_exit_check.setChecked(getattr(self, '_confirm_on_exit', True))
        other_layout.addWidget(confirm_exit_check)
        layout.addWidget(other_group)

        # 数据目录（配置、备份、日志所在位置）
        data_group = QGroupBox(t('settings_data_dir'))
        data_layout = QVBoxLayout(data_group)
        data_path_label = QLabel(user_data_dir())
        data_path_label.setStyleSheet("color: #7f8c8d; font-size: 11px;")
        data_path_label.setWordWrap(True)
        data_path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        data_layout.addWidget(data_path_label)
        btn_open_data = QPushButton(t('settings_open_data_dir'))
        btn_open_data.setStyleSheet(_btn_style("#3498db", "#2980b9", padding="6px 16px"))
        btn_open_data.clicked.connect(self._open_data_dir)
        data_layout.addWidget(btn_open_data)
        layout.addWidget(data_group)

        # 关于按钮
        about_layout = QHBoxLayout()
        about_layout.addStretch()
        btn_about = QPushButton(t('settings_about_btn'))
        btn_about.setStyleSheet(_btn_style("#9b59b6", "#8e44ad", padding="6px 16px"))
        btn_about.clicked.connect(lambda: show_about_dialog(dlg))
        about_layout.addWidget(btn_about)
        about_layout.addStretch()
        layout.addLayout(about_layout)

        # 提示文本
        hint_label = QLabel(t('settings_restart_hint'))
        hint_label.setStyleSheet("color: #e67e22; font-size: 11px;")
        hint_label.setWordWrap(True)
        layout.addWidget(hint_label)

        # 按钮区
        btn_layout = QHBoxLayout()
        btn_save = QPushButton(t('settings_btn_save'))
        btn_save.setStyleSheet(_btn_style("#27ae60", "#219a52", padding="8px 20px"))
        btn_close = QPushButton(t('settings_btn_close'))
        btn_close.setStyleSheet(_btn_style("#7f8c8d", "#95a5a6", padding="8px 20px"))
        btn_layout.addStretch()
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_close)
        layout.addLayout(btn_layout)

        saved = [False]

        def _save_and_restart():
            if self._warn_if_applying():
                return
            new_lang = lang_combo.currentData()
            new_debug = debug_check.isChecked()
            new_confirm_exit = confirm_exit_check.isChecked()
            config = {}
            read_ok = True
            try:
                if os.path.exists(self._config_path):
                    with open(self._config_path, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                    if not isinstance(config, dict):
                        config = {}
            except Exception as e:
                read_ok = False
                debug_log(f"读取配置用于设置合并失败: {e}")
            lang_changed = (new_lang != current_lang)
            debug_changed = (new_debug != is_debug_enabled())
            confirm_exit_changed = (new_confirm_exit != getattr(self, '_confirm_on_exit', True))
            config['language'] = new_lang
            config['debug'] = new_debug
            config['confirm_on_exit'] = new_confirm_exit
            if not read_ok and os.path.exists(self._config_path):
                QMessageBox.critical(dlg, t('error'), f"config.json 读取失败，未保存设置以避免覆盖原有配置:\n{self._config_path}")
                return
            try:
                _write_json_atomic(self._config_path, config)
                saved[0] = True
                self._confirm_on_exit = new_confirm_exit
            except Exception as e:
                QMessageBox.critical(dlg, t('error'), str(e))
                return

            if lang_changed:
                reply = QMessageBox.question(
                    dlg, t('settings_restart_title'),
                    t('settings_restart_now'),
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes
                )
                if reply == QMessageBox.Yes:
                    # 走 self.close() 触发完整 closeEvent（写包守卫 + 备份还原 + 保存几何），
                    # 清理全部完成后再启动新进程；绝不使用 QApplication.quit() 绕过清理。
                    if getattr(sys, 'frozen', False):
                        args = [sys.executable] + sys.argv[1:]
                    else:
                        args = [sys.executable, os.path.abspath(sys.argv[0])] + sys.argv[1:]
                    env = os.environ.copy()
                    for k in list(env.keys()):
                        if k.startswith('_MEI') or k.startswith('_PYI'):
                            del env[k]
                    self._restart_cmd = (args, env)
                    dlg.accept()
                    if not self.close():
                        self._restart_cmd = None
                else:
                    dlg.accept()
            elif debug_changed:
                QMessageBox.information(dlg, t('tip'), t('settings_debug_restarted'))
                dlg.accept()
            elif confirm_exit_changed:
                # 仅退出确认设置变化，无需重启，提示已保存
                QMessageBox.information(dlg, t('tip'), t('settings_saved'))
                dlg.accept()
            else:
                dlg.accept()

        btn_save.clicked.connect(_save_and_restart)
        btn_close.clicked.connect(dlg.reject)

        dlg.exec_()

    def resizeEvent(self, event):
        """窗口尺寸变化时让预览框适度放大并同步缩略图，保持整体比例协调"""
        super().resizeEvent(event)
        self._update_thumb_max_size()

    def _update_thumb_max_size(self):
        """窗口越宽预览框上限越大(180~280px)，并按新尺寸重渲染预览缩略图"""
        if not hasattr(self, 'thumb_label'):
            return
        grow = max(0.0, min(1.0, (self.width() - 960) / (1500 - 960)))
        size = int(THUMB_MAX_SIZE + (280 - THUMB_MAX_SIZE) * grow)
        self.thumb_label.setMaximumSize(size, size)
        if self._preset_hover_active:
            return
        src = self._last_preview_source
        if src is not None and not src.isNull():
            scaled = src.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            draw_preview_border(scaled)
            self.thumb_label.setPixmap(scaled)

    def closeEvent(self, event):
        # 应用修改进行中禁止退出：避免退出清理与写包线程竞态写坏游戏文件
        if self._is_applying():
            QMessageBox.warning(self, t('tip'), t('msg_exit_while_applying'))
            event.ignore()
            return
        # 根据设置决定是否弹出退出确认对话框（设置页触发的重启不再二次确认）
        if self._confirm_on_exit and not self._restart_cmd:
            ret = QMessageBox.question(self, t('msg_confirm_exit_title'),
                t('msg_confirm_exit'),
                QMessageBox.Yes | QMessageBox.No)
            if ret != QMessageBox.Yes:
                self._restart_cmd = None
                event.ignore()
                return
        try:
            was_maximized = self.isMaximized()
            geo = self.normalGeometry()
            self._save_window_geometry(geo.x(), geo.y(), geo.width(), geo.height(), was_maximized)
        except Exception as e:
            debug_log(f"保存窗口位置失败: {e}")

        # 备份还原：任何异常均兜底捕获，未还原成功的备份保留不删
        _restored, unresolved = self._cleanup_on_exit()
        event.accept()

        if unresolved:
            names = "\n".join(f"- {n}: {r}" for n, _s, r in unresolved[:8])
            debug_log(f"退出时有未解决备份: {unresolved}")
            try:
                QMessageBox.warning(self, t('tip'),
                    t('msg_exit_unrestored').format(len(unresolved), f"{self._bak_dir}\n{names}"))
            except Exception:
                pass

        if self._restart_cmd:
            args, env = self._restart_cmd
            self._restart_cmd = None
            try:
                import subprocess
                subprocess.Popen(
                    args,
                    env=env,
                    cwd=program_dir(),
                    close_fds=True,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if HAS_WIN32 else 0,
                )
            except Exception as e:
                debug_log(f"重启进程启动失败: {e}")
        # 清理与新进程启动（如有）均已完成，主动退出事件循环，避免残留非模态子窗口阻止进程退出
        QApplication.quit()

    def _save_window_geometry(self, x, y, w, h, maximized=False):
        """将窗口位置和大小写入 config.json 的 window_geometry 字段，同时记录最大化状态"""
        try:
            config = {}
            if os.path.exists(self._config_path):
                with open(self._config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                if not isinstance(config, dict):
                    return
            config['window_geometry'] = [x, y, w, h]
            config['window_maximized'] = bool(maximized)
            _write_json_atomic(self._config_path, config)
            debug_log(f"窗口位置已保存: x={x}, y={y}, w={w}, h={h}")
        except Exception as e:
            debug_log(f"保存窗口位置异常: {e}")
