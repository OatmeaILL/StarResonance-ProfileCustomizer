# -*- coding: utf-8 -*-
"""全局界面主题（浅色 Win11 风格 + 克制的功能色体系）

集中定义配色令牌、字体、控件 QSS 与少量运行时生成的小图标（勾选/单选/下拉箭头），
由 app.run() 在创建 QApplication 后调用 apply_theme() 统一安装。
按钮通过 theme.set_variant() 设置语义变体：
- 实心（纯色扁平）：primary（蓝）/ success（绿）/ purple（紫）/ teal（青）/ orange（橙）/ danger（红）
- 浅底：blue-soft / purple-soft / teal-soft / green-soft / orange-soft / gray-soft / danger-ghost
- 其它：small（R/-/+ 小按钮）、set_compact()（紧凑内边距）
默认按钮为白底描边，工具栏次要操作保持中性，避免满屏彩色药丸按钮的廉价感。
"""

import os
from string import Template

from PyQt5.QtCore import QPointF, Qt
from PyQt5.QtGui import (
    QColor, QFont, QFontDatabase, QPainter, QPalette, QPen, QPixmap,
)

from .paths import cache_dir

# ---- 中性色令牌 ----
BG = '#EEF2F7'              # 窗口底色（微冷浅灰，衬托白色卡片）
SURFACE = '#FFFFFF'         # 卡片/输入框底色
SURFACE_ALT = '#EDF1F6'     # 缩略图/图片占位底色
CANVAS = '#E7EDF4'          # 裁剪编辑区底色
BORDER = '#DFE6EF'          # 卡片边框
BORDER_STRONG = '#CBD5E1'   # 输入框/次级按钮边框
DIVIDER = '#E7EDF4'         # 分隔线
TEXT = '#111827'            # 主文字
TEXT_SECONDARY = '#4B5563'  # 次要文字
TEXT_TERTIARY = '#7C8798'   # 提示/弱化文字
TEXT_DISABLED = '#A3AEBD'
ACCENT = '#0067C0'          # 强调蓝
ACCENT_HOVER = '#0B74CE'
ACCENT_PRESSED = '#005A9E'
ACCENT_SOFT = '#E8F2FC'     # 浅强调底
ACCENT_SOFT_HOVER = '#D7E9FA'
ACCENT_BORDER = '#B3D3F1'
DANGER = '#C42B1C'          # 危险操作红
DANGER_HOVER = '#D2392A'
DANGER_SOFT = '#FDECEA'
DANGER_BORDER = '#F0BDB7'
SUCCESS = '#107C10'         # 成功/已连接绿
WARNING = '#B45309'         # 警告/待处理橙
HOVER = '#F4F7FB'
PRESSED = '#E8EEF6'

# ---- 功能色板：纯色实心 + 浅底（tinted）成对定义，统一明度/饱和度 ----
_COLORS = {
    'blue': dict(
        base='#0067C0', hover='#0B74CE', pressed='#005A9E', border='#005BAE',
        soft_bg='#E9F2FC', soft_hover='#D9E9FA', soft_pressed='#C7DFF6',
        soft_border='#B3D3F1', soft_text='#0057A3',
    ),
    'green': dict(
        base='#0F7B0F', hover='#148A14', pressed='#0C650C', border='#0D6B0D',
        soft_bg='#E7F5E7', soft_hover='#D6EED6', soft_pressed='#C3E5C3',
        soft_border='#AEDBAE', soft_text='#0C650C',
    ),
    'purple': dict(
        base='#6D4AC4', hover='#7A57D0', pressed='#5C3CAB', border='#6240B5',
        soft_bg='#F2EEFB', soft_hover='#E6DFF8', soft_pressed='#D9CEF4',
        soft_border='#CFC0EE', soft_text='#5A38AE',
    ),
    'teal': dict(
        base='#0A7F76', hover='#0E9086', pressed='#086B63', border='#09756D',
        soft_bg='#E2F4F1', soft_hover='#CFEDE8', soft_pressed='#BCE4DD',
        soft_border='#9FD8CF', soft_text='#006E65',
    ),
    'orange': dict(
        base='#C25E00', hover='#D06A05', pressed='#A64F00', border='#B05700',
        soft_bg='#FDF2E4', soft_hover='#FBE5CC', soft_pressed='#F7D8B4',
        soft_border='#F0C898', soft_text='#9A4B00',
    ),
    'gray': dict(
        soft_bg='#EDF1F6', soft_hover='#E2E8F0', soft_pressed='#D6DEE9',
        soft_border='#CFD8E3', soft_text='#334155',
    ),
    'red': dict(
        base='#C42B1C', hover='#D2392A', pressed='#A82316', border='#B02517',
        soft_bg='#FDECEA', soft_hover='#FADBD8', soft_pressed='#F5C9C5',
        soft_border='#F0BDB7', soft_text='#A82316',
    ),
}

_SOLID_VARIANTS = {
    'primary': 'blue',
    'success': 'green',
    'purple': 'purple',
    'teal': 'teal',
    'orange': 'orange',
    'danger': 'red',
}
_SOFT_VARIANTS = {
    'blue-soft': 'blue',
    'green-soft': 'green',
    'purple-soft': 'purple',
    'teal-soft': 'teal',
    'orange-soft': 'orange',
    'gray-soft': 'gray',
}

_FONT_CANDIDATES = ('Microsoft YaHei', 'Microsoft YaHei UI', 'Segoe UI')
_font_family = None


def font_family():
    """当前主题选用的字体族（优先微软雅黑，找不到时回退 Qt 默认）"""
    global _font_family
    if _font_family is None:
        families = set(QFontDatabase().families())
        for name in _FONT_CANDIDATES:
            if name in families:
                _font_family = name
                break
        else:
            _font_family = QFont().family()
    return _font_family


# ---- 运行时小图标（避免仓库塞二进制资源，也不依赖 QtSvg） ----

def _draw_check(painter, w, h):
    pen = QPen(QColor('#FFFFFF'), 2.0)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.drawPolyline(QPointF(3.4, 8.4), QPointF(6.4, 11.4), QPointF(12.4, 4.8))


def _draw_radio_dot(painter, w, h):
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(ACCENT))
    painter.drawEllipse(QPointF(w / 2.0, h / 2.0), 4.0, 4.0)


def _draw_chevron_down(painter, w, h):
    pen = QPen(QColor(TEXT_SECONDARY), 1.7)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.drawPolyline(QPointF(2.5, 4.3), QPointF(6.0, 7.8), QPointF(9.5, 4.3))


def _draw_chevron_up(painter, w, h):
    pen = QPen(QColor(TEXT_SECONDARY), 1.7)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.drawPolyline(QPointF(2.5, 7.7), QPointF(6.0, 4.2), QPointF(9.5, 7.7))


_ICON_SPECS = (
    ('check.png', 16, 16, _draw_check),
    ('radio_dot.png', 16, 16, _draw_radio_dot),
    ('chevron_down.png', 12, 12, _draw_chevron_down),
    ('chevron_up.png', 12, 12, _draw_chevron_up),
)


def _ensure_icons():
    """在临时缓存目录生成 QSS 用的小图标，返回 {文件名: 正斜杠绝对路径}"""
    icon_dir = os.path.join(cache_dir(), 'ui')
    try:
        os.makedirs(icon_dir, exist_ok=True)
    except OSError:
        pass
    paths = {}
    for name, w, h, draw in _ICON_SPECS:
        path = os.path.join(icon_dir, name)
        paths[name] = path.replace('\\', '/')
        if os.path.exists(path):
            continue
        pm = QPixmap(w, h)
        pm.fill(Qt.transparent)
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.Antialiasing)
        draw(painter, w, h)
        painter.end()
        try:
            pm.save(path, 'PNG')
        except OSError:
            pass
    return paths


def _build_palette():
    p = QPalette()
    p.setColor(QPalette.Window, QColor(BG))
    p.setColor(QPalette.WindowText, QColor(TEXT))
    p.setColor(QPalette.Base, QColor(SURFACE))
    p.setColor(QPalette.AlternateBase, QColor('#F8FAFC'))
    p.setColor(QPalette.Text, QColor(TEXT))
    p.setColor(QPalette.Button, QColor(SURFACE))
    p.setColor(QPalette.ButtonText, QColor(TEXT))
    p.setColor(QPalette.Highlight, QColor(ACCENT))
    p.setColor(QPalette.HighlightedText, QColor('#FFFFFF'))
    p.setColor(QPalette.ToolTipBase, QColor(SURFACE))
    p.setColor(QPalette.ToolTipText, QColor(TEXT))
    p.setColor(QPalette.PlaceholderText, QColor(TEXT_TERTIARY))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, QColor(TEXT_DISABLED))
    return p


def _solid_rules():
    out = []
    for variant, color in _SOLID_VARIANTS.items():
        c = _COLORS[color]
        out.append(f"""
QPushButton[variant="{variant}"] {{
    background-color: {c['base']}; color: #FFFFFF;
    border: 1px solid {c['border']}; font-weight: bold;
}}
QPushButton[variant="{variant}"]:hover {{ background-color: {c['hover']}; border-color: {c['hover']}; }}
QPushButton[variant="{variant}"]:pressed {{ background-color: {c['pressed']}; border-color: {c['pressed']}; }}
QPushButton[variant="{variant}"]:disabled {{
    background-color: #E3E9F1; color: {TEXT_DISABLED}; border-color: {BORDER};
}}""")
    return "\n".join(out)


def _soft_rules():
    out = []
    for variant, color in _SOFT_VARIANTS.items():
        c = _COLORS[color]
        out.append(f"""
QPushButton[variant="{variant}"] {{
    background-color: {c['soft_bg']};
    color: {c['soft_text']};
    border: 1px solid {c['soft_border']};
    font-weight: bold;
}}
QPushButton[variant="{variant}"]:hover {{ background-color: {c['soft_hover']}; }}
QPushButton[variant="{variant}"]:pressed {{ background-color: {c['soft_pressed']}; }}
QPushButton[variant="{variant}"]:disabled {{
    background-color: #EDF1F6; color: {TEXT_DISABLED}; border-color: {BORDER};
}}""")
    return "\n".join(out)


_QSS_TEMPLATE = Template("""
QMainWindow, QDialog, QMessageBox { background-color: $BG; }
QToolTip {
    background-color: $SURFACE; color: $TEXT;
    border: 1px solid $BORDER_STRONG; padding: 6px 9px; border-radius: 6px;
}

/* 卡片容器 */
QFrame#card, QFrame#topbar {
    background-color: $SURFACE; border: 1px solid $BORDER; border-radius: 10px;
}

/* 统一消息弹窗 / 无边框功能对话框 */
QDialog#msgDialog { background-color: $SURFACE; border: 1px solid #D5DEE9; }
QDialog[framelessCard="true"] { background-color: $BG; border: 1px solid #C9D8EA; }

/* 分组框：标题位于白色卡片上方 */
QGroupBox {
    background-color: $SURFACE;
    border: 1px solid $BORDER;
    border-radius: 10px;
    margin-top: 20px;
    padding: 12px 14px 14px 14px;
    font-weight: bold;
    color: $TEXT;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 2px;
    padding: 0 0 5px 0;
    color: $TEXT;
    background-color: transparent;
}

/* 按钮：默认白底描边（中性次要操作），功能色由 variant 规则提供 */
QPushButton {
    background-color: $SURFACE;
    color: #243042;
    border: 1px solid #CFD9E6;
    border-radius: 8px;
    padding: 6px 12px;
}
QPushButton:hover { background-color: $HOVER; border-color: #B9C8DA; }
QPushButton:pressed { background-color: $PRESSED; }
QPushButton:disabled {
    background-color: #E9EEF5; color: $TEXT_DISABLED; border-color: $BORDER;
}
$SOLID_RULES
$SOFT_RULES

QPushButton[variant="danger-ghost"] {
    background-color: $SURFACE; color: $DANGER; border: 1px solid $DANGER_BORDER; font-weight: bold;
}
QPushButton[variant="danger-ghost"]:hover { background-color: $DANGER_SOFT; border-color: $DANGER; }
QPushButton[variant="danger-ghost"]:pressed { background-color: #F5C9C5; }
QPushButton[variant="danger-ghost"]:disabled {
    background-color: #E9EEF5; color: $TEXT_DISABLED; border-color: $BORDER;
}
QPushButton[variant="ghost"] {
    background-color: transparent; color: $TEXT_SECONDARY;
    border: 1px solid transparent; padding: 0; font-weight: normal;
}
QPushButton[variant="ghost"]:hover { background-color: #EDF1F6; color: $TEXT; }
QPushButton[variant="ghost"]:pressed { background-color: #E2E8F0; }
/* 设置页左侧分类导航与分段选项（参考 MaiCopy 设置界面） */
QPushButton[variant="nav"] {
    background-color: transparent; color: $TEXT_SECONDARY;
    border: 1px solid transparent; border-radius: 6px;
    padding: 0 10px; text-align: left; font-weight: normal;
}
QPushButton[variant="nav"]:hover { background-color: #E3EAF3; color: $TEXT; }
QPushButton[variant="nav"]:checked { background-color: $ACCENT_SOFT; color: $ACCENT; font-weight: bold; }
QPushButton[variant="segment"] {
    background-color: $SURFACE; color: $TEXT;
    border: 1px solid $BORDER_STRONG; border-radius: 6px;
    padding: 0 12px; font-weight: normal;
}
QPushButton[variant="segment"]:hover { background-color: $HOVER; }
QPushButton[variant="segment"]:checked {
    background-color: $ACCENT_SOFT; border-color: $ACCENT; color: $TEXT; font-weight: bold;
}
QPushButton[variant="small"] {
    padding: 0; border-radius: 5px; font-weight: bold; font-size: 8pt;
}
/* 紧凑按钮：编辑页首行按钮较多，窄窗口（800px）下日文也能完整显示 */
QPushButton[density="compact"] { padding: 5px 8px; }

/* 输入类控件 */
QLineEdit, QPlainTextEdit, QTextEdit, QTextBrowser, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: $SURFACE;
    color: $TEXT;
    border: 1px solid $BORDER_STRONG;
    border-radius: 8px;
    padding: 4px 9px;
    selection-background-color: $ACCENT;
    selection-color: #FFFFFF;
}
QPlainTextEdit { padding: 8px 10px; }
QTextBrowser { padding: 10px 12px; }
QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QComboBox:focus, QComboBox:on {
    border-color: $ACCENT;
}
QLineEdit:disabled, QPlainTextEdit:disabled, QSpinBox:disabled,
QDoubleSpinBox:disabled, QComboBox:disabled {
    background-color: #EDF1F6; color: $TEXT_DISABLED; border-color: $BORDER;
}
/* 只读控件（游戏路径、教程/步骤正文）保持中性边框，不显示输入态蓝框 */
QLineEdit:read-only { background-color: #F7F9FC; border-color: $BORDER_STRONG; }
QTextBrowser:focus { border-color: $BORDER; }

QComboBox { padding-right: 28px; }
QComboBox::drop-down {
    subcontrol-origin: padding; subcontrol-position: top right;
    width: 26px; border: none; background: transparent;
}
QComboBox::down-arrow { image: url($CHEV_DOWN); width: 12px; height: 12px; }
QComboBox QAbstractItemView {
    background-color: $SURFACE; color: $TEXT;
    border: 1px solid $BORDER_STRONG; border-radius: 8px; padding: 4px; outline: none;
    selection-background-color: $ACCENT_SOFT; selection-color: $TEXT;
}

QSpinBox, QDoubleSpinBox { padding-right: 24px; }
QSpinBox::up-button, QDoubleSpinBox::up-button {
    subcontrol-origin: border; subcontrol-position: top right;
    width: 22px; border: none; border-left: 1px solid $DIVIDER;
    background: transparent; border-top-right-radius: 8px;
}
QSpinBox::down-button, QDoubleSpinBox::down-button {
    subcontrol-origin: border; subcontrol-position: bottom right;
    width: 22px; border: none; border-left: 1px solid $DIVIDER;
    background: transparent; border-bottom-right-radius: 8px;
}
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover { background-color: $HOVER; }
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow { image: url($CHEV_UP); width: 10px; height: 10px; }
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow { image: url($CHEV_DOWN); width: 10px; height: 10px; }

/* 勾选框 / 单选框 */
QCheckBox, QRadioButton { spacing: 6px; color: $TEXT; background: transparent; }
QCheckBox:disabled, QRadioButton:disabled { color: $TEXT_DISABLED; }
QCheckBox::indicator {
    width: 16px; height: 16px; border: 1px solid #94A3B8; border-radius: 4px;
    background-color: $SURFACE;
}
QCheckBox::indicator:hover { border-color: $ACCENT; }
QCheckBox::indicator:checked {
    background-color: $ACCENT; border-color: $ACCENT; image: url($CHECK);
}
QCheckBox::indicator:disabled { background-color: #EDF1F6; border-color: #CBD5E1; }
QCheckBox::indicator:checked:disabled { background-color: #B9CCE0; border-color: #B9CCE0; image: url($CHECK); }
QRadioButton::indicator {
    width: 16px; height: 16px; border: 1px solid #94A3B8; border-radius: 9px;
    background-color: $SURFACE;
}
QRadioButton::indicator:hover { border-color: $ACCENT; }
QRadioButton::indicator:checked { border-color: $ACCENT; background-color: $SURFACE; image: url($RADIO_DOT); }
QRadioButton::indicator:disabled { background-color: #EDF1F6; border-color: #CBD5E1; }
QRadioButton::indicator:checked:disabled { border-color: #B9CCE0; image: url($RADIO_DOT); }

/* 滑块：手柄 16px（12 内容 + 2px 描边），由控件固定高度 22px 保证完整显示 */
QSlider { background: transparent; }
QSlider::groove:horizontal { height: 4px; background: #D2DCE8; border-radius: 2px; }
QSlider::sub-page:horizontal { background-color: $ACCENT; border-radius: 2px; }
QSlider::add-page:horizontal { background: #D2DCE8; border-radius: 2px; }
QSlider::handle:horizontal {
    width: 12px; height: 12px; margin: -6px 0; border-radius: 8px;
    border: 2px solid $ACCENT; background: $SURFACE;
}
QSlider::handle:horizontal:hover { background: $ACCENT; }
QSlider::handle:horizontal:pressed { background: $ACCENT_PRESSED; border-color: $ACCENT_PRESSED; }
QSlider::handle:horizontal:disabled { border-color: #BFBFBF; background: #F2F2F2; }

/* 进度条 */
QProgressBar {
    background-color: #E1E8F1; border: none; border-radius: 5px;
    text-align: center; color: $TEXT; font-size: 8pt;
}
QProgressBar::chunk { background-color: $ACCENT; border-radius: 5px; }

/* 选项卡：下划线指示器 + 细分隔线 */
QTabWidget::pane { border: none; border-top: 1px solid $BORDER; background: transparent; }
QTabBar { background: transparent; }
QTabBar::tab {
    background: transparent; color: $TEXT_SECONDARY;
    padding: 8px 16px; margin-right: 2px;
    border: none; border-bottom: 3px solid transparent;
}
QTabBar::tab:hover { color: $TEXT; }
QTabBar::tab:selected { color: $TEXT; font-weight: bold; border-bottom: 3px solid $ACCENT; }
QTabBar::tab:disabled { color: #B8C2D0; }

/* 表格 */
QTableWidget, QTableView {
    background-color: $SURFACE; alternate-background-color: #F8FAFC;
    border: 1px solid $BORDER; border-radius: 10px;
    gridline-color: #EDF1F6;
    selection-background-color: $ACCENT_SOFT; selection-color: $TEXT;
    outline: none;
}
QTableWidget::item, QTableView::item { padding: 7px 8px; border: none; }
QTableWidget::item:selected, QTableView::item:selected { background-color: $ACCENT_SOFT; color: $TEXT; }
QHeaderView { background-color: transparent; }
QHeaderView::section {
    background-color: #F4F7FB; color: $TEXT_SECONDARY;
    border: none; border-bottom: 1px solid $BORDER;
    padding: 8px 8px; font-weight: bold;
}
QTableCornerButton::section {
    background-color: #F4F7FB; border: none; border-bottom: 1px solid $BORDER;
}

/* 滚动条 */
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px 2px 2px 0; }
QScrollBar::handle:vertical { background: #C3CEDC; border-radius: 4px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #9FAEC0; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; border: none; background: none; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 0 2px 2px 2px; }
QScrollBar::handle:horizontal { background: #C3CEDC; border-radius: 4px; min-width: 28px; }
QScrollBar::handle:horizontal:hover { background: #9FAEC0; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; border: none; background: none; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }
QAbstractScrollArea::corner { background: transparent; }
""")


def _build_qss(icons):
    return _QSS_TEMPLATE.substitute(
        BG=BG, SURFACE=SURFACE, SURFACE_ALT=SURFACE_ALT,
        BORDER=BORDER, BORDER_STRONG=BORDER_STRONG, DIVIDER=DIVIDER,
        TEXT=TEXT, TEXT_SECONDARY=TEXT_SECONDARY, TEXT_TERTIARY=TEXT_TERTIARY,
        TEXT_DISABLED=TEXT_DISABLED,
        ACCENT=ACCENT, ACCENT_HOVER=ACCENT_HOVER, ACCENT_PRESSED=ACCENT_PRESSED,
        ACCENT_SOFT=ACCENT_SOFT, ACCENT_SOFT_HOVER=ACCENT_SOFT_HOVER, ACCENT_BORDER=ACCENT_BORDER,
        DANGER=DANGER, DANGER_HOVER=DANGER_HOVER, DANGER_SOFT=DANGER_SOFT, DANGER_BORDER=DANGER_BORDER,
        HOVER=HOVER, PRESSED=PRESSED,
        SOLID_RULES=_solid_rules(),
        SOFT_RULES=_soft_rules(),
        CHECK=icons['check.png'],
        RADIO_DOT=icons['radio_dot.png'],
        CHEV_DOWN=icons['chevron_down.png'],
        CHEV_UP=icons['chevron_up.png'],
    )


def set_variant(widget, variant):
    """给控件设置 QSS 语义样式（primary/success/purple/teal/orange/danger、*-soft、danger-ghost、small）"""
    widget.setProperty('variant', variant)
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)


def set_compact(widget):
    """紧凑内边距（可与 set_variant 叠加使用）"""
    widget.setProperty('density', 'compact')
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)


def apply_theme(app):
    """安装全局字体、调色板与控件样式（在创建任何窗口前调用一次）"""
    font = QFont(font_family())
    font.setPointSize(9)
    app.setFont(font)
    app.setPalette(_build_palette())
    app.setStyleSheet(_build_qss(_ensure_icons()))
