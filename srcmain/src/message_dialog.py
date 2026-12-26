# -*- coding: utf-8 -*-
"""统一风格的消息 / 确认 / 输入弹窗（替代系统 QMessageBox、QInputDialog）

标题条复用主窗口同款浅色渐变样式（title_bar.DialogTitleBar，可拖动），
白色内容区放自绘浅色圆底状态图标与正文，右下角为操作按钮。
弹窗宽度按按钮/标题文本自动扩展，保证中/英/日文本都不被截断。
"""

from PyQt5.QtCore import QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QPainter
from PyQt5.QtWidgets import (
    QApplication, QDialog, QHBoxLayout, QLabel, QLayout, QLineEdit,
    QPushButton, QVBoxLayout, QWidget,
)

from . import theme
from .i18n import t
from .title_bar import DialogTitleBar, apply_native_window_frame

_KIND_STYLE = {
    'info': dict(bg='#E8F2FC', fg='#0067C0', glyph='i'),
    'question': dict(bg='#E8F2FC', fg='#0067C0', glyph='?'),
    'warning': dict(bg='#FDF2E4', fg='#C25E00', glyph='!'),
    'error': dict(bg='#FDECEA', fg='#C42B1C', glyph='×'),
}

_MSG_WIDTH = 400
_INPUT_WIDTH = 400
_HEADER_HEIGHT = 36


def _text_width(text, pixel_size=13, bold=False):
    font = QFont(theme.font_family())
    font.setPixelSize(pixel_size)
    font.setBold(bold)
    return QFontMetrics(font).horizontalAdvance(text or '')


def _buttons_required_width(buttons):
    """按钮行所需宽度（按钮最小 84px，文本过长时按文字宽度扩展）"""
    total = 20 + 20 + 12
    for idx, (label, variant, _result) in enumerate(buttons):
        bold = variant not in (None, '')
        total += max(84, _text_width(label, 13, bold) + 30)
        if idx:
            total += 8
    return total


def _header_required_width(title):
    return _text_width(title, 13, True) + 14 + 6 + 38 + 8 + 12


class _StatusIcon(QWidget):
    """自绘类型图标：浅色圆形底 + 符号"""

    def __init__(self, kind, parent=None):
        super().__init__(parent)
        self._style = _KIND_STYLE.get(kind, _KIND_STYLE['info'])
        self.setFixedSize(32, 32)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(self._style['bg']))
        painter.drawEllipse(QRectF(0, 0, 32, 32))
        font = QFont(theme.font_family())
        font.setPixelSize(15)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(self._style['fg']))
        painter.drawText(QRectF(0, 0, 32, 32), Qt.AlignCenter, self._style['glyph'])
        painter.end()


class _CardDialog(QDialog):
    """无边框卡片弹窗基类：浅色标题条（可拖动）+ 内容区 + 右下按钮"""

    def __init__(self, parent, title, width):
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setModal(True)
        self.setObjectName('msgDialog')
        self.setWindowTitle(title or '')
        self.setFixedWidth(width)

        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(0, 0, 0, 0)
        self._root.setSpacing(0)
        self._root.setSizeConstraint(QLayout.SetFixedSize)

        self._title_bar = DialogTitleBar(self, title or '')
        self._title_bar.setFixedHeight(_HEADER_HEIGHT)
        self._root.addWidget(self._title_bar)

        self._press_global = None
        self._drag_pending = False

        # 显示前创建原生窗口并应用 DWM 阴影/圆角，避免首帧透明
        self.winId()
        apply_native_window_frame(self)

    def _add_buttons(self, buttons, default_index=None):
        self._buttons = []
        self._default_btn = None
        row = QHBoxLayout()
        row.setContentsMargins(20, 16, 20, 18)
        row.setSpacing(8)
        row.addStretch(1)
        for idx, (label, variant, result) in enumerate(buttons):
            btn = QPushButton(label)
            if variant:
                theme.set_variant(btn, variant)
            btn.setMinimumWidth(84)
            btn.setFixedHeight(32)
            btn.setAutoDefault(False)
            btn.setDefault(idx == default_index)
            if result == QDialog.Accepted:
                btn.clicked.connect(self.accept)
            else:
                btn.clicked.connect(self.reject)
            row.addWidget(btn)
            self._buttons.append(btn)
            if idx == default_index:
                self._default_btn = btn
        self._root.addLayout(row)

    def _center_on_parent(self):
        screen = QApplication.primaryScreen()
        parent = self.parentWidget()
        x = y = None
        if parent is not None and parent.isVisible() and not parent.isMinimized():
            frame = parent.window().frameGeometry()
            x = frame.x() + (frame.width() - self.width()) // 2
            y = frame.y() + (frame.height() - self.height()) // 2
        if screen is not None:
            avail = screen.availableGeometry()
            if x is None:
                x = avail.x() + (avail.width() - self.width()) // 2
                y = avail.y() + (avail.height() - self.height()) // 2
            # 保证弹窗完整落在当前屏幕工作区内
            x = max(avail.x() + 8, min(x, avail.x() + avail.width() - self.width() - 8))
            y = max(avail.y() + 8, min(y, avail.y() + avail.height() - self.height() - 8))
        if x is not None and y is not None:
            self.move(x, y)

    # ---- 拖动弹窗：按住标题条或空白处拖动 ----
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
                wh = self.windowHandle()
                if wh is not None:
                    wh.startSystemMove()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_pending = False
        self._press_global = None
        super().mouseReleaseEvent(event)

    def exec_(self):
        # 先完成布局与居中，再显示窗口，避免在 showEvent 里移动窗口导致首帧未绘制
        self._root.activate()
        self.adjustSize()
        self._center_on_parent()
        return super().exec_()

    def showEvent(self, event):
        super().showEvent(event)
        if self._default_btn is not None:
            self._default_btn.setFocus()
        # 无边框窗口偶发只画出局部控件，显示后补一次完整重绘
        QTimer.singleShot(0, self.repaint)


class MessageDialog(_CardDialog):
    """消息 / 确认弹窗。

    buttons: [(按钮文字, 主题变体或 None, QDialog.Accepted / QDialog.Rejected), ...]
    """

    def __init__(self, parent, title, text, kind='info', buttons=None, default_index=None):
        if buttons is None:
            buttons = [(t('ok'), 'primary', QDialog.Accepted)]
        if default_index is None:
            default_index = len(buttons) - 1
        width = max(_MSG_WIDTH, _buttons_required_width(buttons), _header_required_width(title))
        super().__init__(parent, title, width)

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(20, 18, 20, 4)
        body_layout.setSpacing(14)
        self._icon = _StatusIcon(kind)
        body_layout.addWidget(self._icon, 0, Qt.AlignTop)

        text = text or ''
        text_width = width - 20 - 20 - 32 - 14
        font = QFont(theme.font_family())
        font.setPixelSize(13)
        fm = QFontMetrics(font)
        rect = fm.boundingRect(0, 0, text_width, 10000, Qt.TextWordWrap, text)
        self._text_label = QLabel(text)
        self._text_label.setTextFormat(Qt.PlainText)
        self._text_label.setWordWrap(True)
        self._text_label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self._text_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self._text_label.setFixedSize(text_width, rect.height() + 2)
        self._text_label.setStyleSheet(
            f"color: {theme.TEXT}; font-size: 13px; background: transparent;")
        body_layout.addWidget(self._text_label, 0, Qt.AlignTop)
        self._root.addWidget(body)

        self._add_buttons(buttons, default_index)


class InputDialog(_CardDialog):
    """单行文本输入弹窗（替代 QInputDialog.getText）"""

    def __init__(self, parent, title, label, default=''):
        buttons = [(t('cancel'), None, QDialog.Rejected), (t('ok'), 'primary', QDialog.Accepted)]
        width = max(_INPUT_WIDTH, _buttons_required_width(buttons), _header_required_width(title))
        super().__init__(parent, title, width)

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(20, 16, 20, 2)
        body_layout.setSpacing(8)
        lbl = QLabel(label or '')
        lbl.setStyleSheet(f"color: {theme.TEXT_SECONDARY}; font-size: 12px; background: transparent;")
        body_layout.addWidget(lbl)
        self._edit = QLineEdit(default or '')
        self._edit.setFixedHeight(34)
        self._edit.setFixedWidth(width - 40)
        self._edit.returnPressed.connect(self.accept)
        body_layout.addWidget(self._edit)
        self._root.addWidget(body)

        self._add_buttons(buttons, default_index=1)

    def showEvent(self, event):
        super().showEvent(event)
        self._edit.setFocus()
        self._edit.selectAll()

    def value(self):
        return self._edit.text()


def show_info(parent, title, text):
    MessageDialog(parent, title, text, kind='info').exec_()


def show_warning(parent, title, text):
    MessageDialog(parent, title, text, kind='warning').exec_()


def show_error(parent, title, text):
    MessageDialog(parent, title, text, kind='error').exec_()


def ask_confirm(parent, title, text, yes_text=None, no_text=None, danger=False):
    """是/否确认；danger=True 时确认按钮为红色（删除等破坏性操作）"""
    dlg = MessageDialog(
        parent, title, text, kind='question',
        buttons=[
            (no_text or t('cancel'), None, QDialog.Rejected),
            (yes_text or t('ok'), 'danger' if danger else 'primary', QDialog.Accepted),
        ],
        default_index=1,
    )
    return dlg.exec_() == QDialog.Accepted


def ask_text(parent, title, label, default=''):
    dlg = InputDialog(parent, title, label, default=default)
    ok = dlg.exec_() == QDialog.Accepted
    return dlg.value(), ok
