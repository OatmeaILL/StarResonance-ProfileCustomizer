# -*- coding: utf-8 -*-
"""自定义标题栏与无边框窗口辅助

主窗口不再使用 Windows 原生标题栏：顶部用深蓝渐变标题栏（图标 + 程序名 + 最小化/最大化/关闭）
与浅色功能内容区区分；拖动/双击/最大化/边缘缩放由 Qt 5.15 的 startSystemMove / startSystemResize
交给系统处理，DWM 负责保留窗口阴影与 Win11 圆角。
"""

import ctypes
import os

from PyQt5.QtCore import QEvent, QObject, QPointF, QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QLinearGradient, QPainter, QPen, QPixmap, QPolygonF
from PyQt5.QtWidgets import QAbstractButton, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .constants import IMAGE_ICON
from .i18n import t
from .paths import resource_path

try:
    HAS_WIN32 = hasattr(ctypes, 'windll')
except Exception:
    HAS_WIN32 = False

TITLE_BAR_HEIGHT = 38
_BUTTON_WIDTH = 38
_BUTTON_HEIGHT = 26


class _WinButton(QAbstractButton):
    """标题栏窗口按钮：自绘最小化 / 最大化(还原) / 关闭图标"""

    def __init__(self, kind, parent=None):
        super().__init__(parent)
        self._kind = kind
        self._maximized = False
        self._hover = False
        self.setFixedSize(_BUTTON_WIDTH, _BUTTON_HEIGHT)
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)
        self._sync_tooltip()

    def _sync_tooltip(self):
        if self._kind == 'min':
            self.setToolTip(t('win_minimize'))
        elif self._kind == 'max':
            self.setToolTip(t('win_restore') if self._maximized else t('win_maximize'))
        else:
            self.setToolTip(t('win_close'))

    def set_maximized(self, maximized):
        if self._maximized == bool(maximized):
            return
        self._maximized = bool(maximized)
        self._sync_tooltip()
        self.update()

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()
        hover = self._hover
        down = self.isDown()

        # 背景：浅色标题栏上悬停为浅蓝灰圆角块，关闭按钮悬停为红色
        bg = None
        if self._kind == 'close':
            if down:
                bg = QColor('#A82316')
            elif hover:
                bg = QColor('#D93A2B')
        else:
            if down:
                bg = QColor('#C4D4E8')
            elif hover:
                bg = QColor('#D5E1F0')
        if bg is not None:
            painter.setPen(Qt.NoPen)
            painter.setBrush(bg)
            painter.drawRoundedRect(QRectF(rect).adjusted(1, 1, -1, -1), 6, 6)

        icon_color = QColor('#FFFFFF') if (self._kind == 'close' and (hover or down)) else QColor('#3B4A5E')
        pen = QPen(icon_color, 1.5)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)

        cx = rect.center().x() + 0.5
        cy = rect.center().y() + 0.5
        if self._kind == 'min':
            painter.drawLine(QPointF(cx - 5, cy), QPointF(cx + 5, cy))
        elif self._kind == 'max':
            if self._maximized:
                # 还原图标：前后两个错位方框
                painter.drawRoundedRect(QRectF(cx - 5, cy - 3, 8, 8), 1.5, 1.5)
                painter.drawPolyline(QPolygonF([
                    QPointF(cx - 3, cy - 3), QPointF(cx - 3, cy - 5),
                    QPointF(cx + 5, cy - 5), QPointF(cx + 5, cy + 3),
                    QPointF(cx + 3, cy + 3),
                ]))
            else:
                painter.drawRoundedRect(QRectF(cx - 5, cy - 5, 10, 10), 1.5, 1.5)
        else:
            painter.drawLine(QPointF(cx - 4.5, cy - 4.5), QPointF(cx + 4.5, cy + 4.5))
            painter.drawLine(QPointF(cx + 4.5, cy - 4.5), QPointF(cx - 4.5, cy + 4.5))
        painter.end()


class TitleBar(QWidget):
    """主窗口自定义标题栏：浅蓝灰渐变条（与浅色内容区区分）+ 图标 + 标题 + 窗口按钮"""

    def __init__(self, window):
        super().__init__(window)
        self._window = window
        self._press_global = None
        self._drag_pending = False
        self.setFixedHeight(TITLE_BAR_HEIGHT)
        self.setAttribute(Qt.WA_Hover, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 8, 0)
        layout.setSpacing(8)

        self._icon_label = QLabel()
        self._icon_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._icon_label.setStyleSheet('background: transparent;')
        icon_path = resource_path(os.path.join('image', IMAGE_ICON))
        pix = QPixmap(icon_path)
        if not pix.isNull():
            self._icon_label.setPixmap(
                pix.scaled(20, 20, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self._icon_label.setFixedSize(20, 20)
        layout.addWidget(self._icon_label)

        self._title_label = QLabel(window.windowTitle())
        self._title_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._title_label.setStyleSheet(
            'color: #1E293B; font-size: 13px; font-weight: bold; background: transparent;')
        layout.addWidget(self._title_label)
        layout.addStretch(1)

        self.btn_min = _WinButton('min', self)
        self.btn_max = _WinButton('max', self)
        self.btn_close = _WinButton('close', self)
        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.setSpacing(2)
        btn_layout.addWidget(self.btn_min)
        btn_layout.addWidget(self.btn_max)
        btn_layout.addWidget(self.btn_close)
        layout.addLayout(btn_layout)

        self.btn_min.clicked.connect(window.showMinimized)
        self.btn_max.clicked.connect(self.toggle_maximized)
        self.btn_close.clicked.connect(window.close)

    def set_title(self, text):
        self._title_label.setText(text)

    def set_maximized(self, maximized):
        self.btn_max.set_maximized(maximized)

    def toggle_maximized(self):
        if self._window.isMaximized():
            self._window.showNormal()
        else:
            self._window.showMaximized()

    # ---- 拖动移动与双击最大化 ----
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._press_global = event.globalPos()
            self._drag_pending = True
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_pending and (event.buttons() & Qt.LeftButton):
            moved = event.globalPos() - self._press_global
            if abs(moved.x()) >= 4 or abs(moved.y()) >= 4:
                self._drag_pending = False
                wh = self._window.windowHandle()
                if wh is not None:
                    wh.startSystemMove()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_pending = False
        self._press_global = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.toggle_maximized()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        rect = self.rect()
        # 浅蓝灰渐变：比内容区（#F1F4F8）略深一档、带冷色调，既区分功能窗体又不抢画面
        grad = QLinearGradient(0, 0, 0, rect.height())
        grad.setColorAt(0.0, QColor('#EEF4FC'))
        grad.setColorAt(0.6, QColor('#E6EEF9'))
        grad.setColorAt(1.0, QColor('#DCE7F5'))
        painter.fillRect(rect, grad)
        # 顶部微高光 + 底部细边线
        painter.setPen(QColor(255, 255, 255, 170))
        painter.drawLine(0, 0, rect.width(), 0)
        painter.setPen(QColor('#C9D8EA'))
        painter.drawLine(0, rect.height() - 1, rect.width(), rect.height() - 1)
        painter.end()


class _EdgeGrip(QWidget):
    """窗口边缘透明热区：按下左键时把缩放交给系统处理"""

    def __init__(self, window, edges):
        super().__init__(window)
        self._window = window
        self._edges = edges
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setStyleSheet('background: transparent;')

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            wh = self._window.windowHandle()
            if wh is not None:
                wh.startSystemResize(self._edges)
            event.accept()
            return
        super().mousePressEvent(event)


class WindowResizeGrips:
    """无边框窗口的 8 个边缘缩放热区（Qt 5.15 startSystemResize）"""

    def __init__(self, window, margin=6, corner=8):
        self._window = window
        self._margin = margin
        self._corner = corner
        specs = (
            ('n', Qt.TopEdge, Qt.SizeVerCursor),
            ('s', Qt.BottomEdge, Qt.SizeVerCursor),
            ('w', Qt.LeftEdge, Qt.SizeHorCursor),
            ('e', Qt.RightEdge, Qt.SizeHorCursor),
            ('nw', Qt.LeftEdge | Qt.TopEdge, Qt.SizeFDiagCursor),
            ('ne', Qt.RightEdge | Qt.TopEdge, Qt.SizeBDiagCursor),
            ('sw', Qt.LeftEdge | Qt.BottomEdge, Qt.SizeBDiagCursor),
            ('se', Qt.RightEdge | Qt.BottomEdge, Qt.SizeFDiagCursor),
        )
        self._grips = {}
        for name, edges, cursor in specs:
            grip = _EdgeGrip(window, edges)
            grip.setCursor(cursor)
            self._grips[name] = grip

    def update(self):
        w = self._window
        maximized = w.isMaximized() or w.isFullScreen()
        width, height = w.width(), w.height()
        m, c = self._margin, self._corner
        rects = {
            'n': (c, 0, max(0, width - 2 * c), m),
            's': (c, height - m, max(0, width - 2 * c), m),
            'w': (0, c, m, max(0, height - 2 * c)),
            'e': (width - m, c, m, max(0, height - 2 * c)),
            'nw': (0, 0, c, c),
            'ne': (width - c, 0, c, c),
            'sw': (0, height - c, c, c),
            'se': (width - c, height - c, c, c),
        }
        for name, grip in self._grips.items():
            grip.setVisible(not maximized)
            if not maximized:
                x, y, gw, gh = rects[name]
                grip.setGeometry(x, y, gw, gh)
                grip.raise_()


class DialogTitleBar(QWidget):
    """对话框标题条：与主窗口同款浅色渐变 + 标题 + 关闭按钮，支持拖动窗口"""

    def __init__(self, window, title=''):
        super().__init__(window)
        self._window = window
        self._press_global = None
        self._drag_pending = False
        self.setFixedHeight(36)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 8, 0)
        layout.setSpacing(6)
        self._title_label = QLabel(title or '')
        self._title_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._title_label.setStyleSheet(
            'color: #1E293B; font-size: 13px; font-weight: bold; background: transparent;')
        layout.addWidget(self._title_label)
        layout.addStretch(1)
        self.btn_close = _WinButton('close', self)
        self.btn_close.setFixedSize(38, 24)
        layout.addWidget(self.btn_close)
        self.btn_close.clicked.connect(window.close)

    def set_title(self, text):
        self._title_label.setText(text or '')

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._press_global = event.globalPos()
            self._drag_pending = True
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_pending and (event.buttons() & Qt.LeftButton):
            moved = event.globalPos() - self._press_global
            if abs(moved.x()) >= 3 or abs(moved.y()) >= 3:
                self._drag_pending = False
                wh = self._window.windowHandle()
                if wh is not None:
                    wh.startSystemMove()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_pending = False
        self._press_global = None
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        rect = self.rect()
        grad = QLinearGradient(0, 0, 0, rect.height())
        grad.setColorAt(0.0, QColor('#EEF4FC'))
        grad.setColorAt(0.6, QColor('#E6EEF9'))
        grad.setColorAt(1.0, QColor('#DCE7F5'))
        painter.fillRect(rect, grad)
        painter.setPen(QColor(255, 255, 255, 170))
        painter.drawLine(0, 0, rect.width(), 0)
        painter.setPen(QColor('#C9D8EA'))
        painter.drawLine(0, rect.height() - 1, rect.width(), rect.height() - 1)
        painter.end()


class _DialogFrameFilter(QObject):
    """在窗口标题变化时同步标题条；显示/缩放时刷新缩放热区并强制完整重绘"""

    def __init__(self, dialog, title_bar):
        super().__init__(dialog)
        self._dialog = dialog
        self._title_bar = title_bar

    def eventFilter(self, obj, event):
        if obj is self._dialog:
            if event.type() == QEvent.Show:
                grips = getattr(self._dialog, '_resize_grips', None)
                if grips is not None:
                    grips.update()
                # 无边框窗口首次显示偶发只画出局部控件，显示后补一次完整重绘
                QTimer.singleShot(0, self._dialog.repaint)
            elif event.type() == QEvent.Resize:
                grips = getattr(self._dialog, '_resize_grips', None)
                if grips is not None:
                    grips.update()
            elif event.type() == QEvent.WindowTitleChange:
                self._title_bar.set_title(self._dialog.windowTitle())
        return False


def setup_frameless_dialog(dialog, title=''):
    """把普通 QDialog 改成无边框浅色标题条窗口，返回用于放内容的 QVBoxLayout。

    需在创建对话框自身布局之前调用。
    """
    dialog.setWindowFlag(Qt.FramelessWindowHint, True)
    dialog.setProperty('framelessCard', True)
    root = QVBoxLayout(dialog)
    root.setContentsMargins(0, 0, 0, 0)
    root.setSpacing(0)
    bar = DialogTitleBar(dialog, title or dialog.windowTitle())
    root.addWidget(bar)
    body = QWidget()
    body_layout = QVBoxLayout(body)
    root.addWidget(body, 1)
    helper = _DialogFrameFilter(dialog, bar)
    dialog.installEventFilter(helper)
    dialog._dialog_title_bar = bar
    dialog._dialog_frame_filter = helper
    # 在显示前就创建原生窗口并应用 DWM 阴影/圆角，避免在 Show 事件里改动窗口样式造成首帧透明
    dialog.winId()
    apply_native_window_frame(dialog)
    return body_layout


def apply_native_window_frame(window):
    """为无边框窗口启用系统阴影与 Win11 圆角（非 Windows 或调用失败时静默跳过）"""
    if not HAS_WIN32:
        return
    try:
        hwnd = int(window.winId())
        dwmapi = ctypes.windll.dwmapi

        class _Margins(ctypes.Structure):
            _fields_ = [
                ('cxLeftWidth', ctypes.c_int), ('cxRightWidth', ctypes.c_int),
                ('cyTopHeight', ctypes.c_int), ('cyBottomHeight', ctypes.c_int),
            ]

        margins = _Margins(1, 1, 1, 1)
        dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins))
        # DWMWA_WINDOW_CORNER_PREFERENCE = 33，DWMWCP_ROUND = 2（Win11 生效，旧系统返回错误码忽略）
        corner = ctypes.c_int(2)
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(corner), ctypes.sizeof(corner))
    except Exception:
        pass
