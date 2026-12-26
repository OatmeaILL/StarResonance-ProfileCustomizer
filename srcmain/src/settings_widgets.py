# -*- coding: utf-8 -*-
"""设置界面用的小控件：开关、分组标题、分隔线、开关行（参考 MaiCopy 设置页布局）"""

from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QColor, QPainter
from PyQt5.QtWidgets import (
    QAbstractButton, QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget,
)

from . import theme


class ToggleSwitch(QAbstractButton):
    """40x20 胶囊开关：关闭为灰色轨道，开启为强调蓝 + 白色滑块"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(40, 20)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.toggled.connect(lambda *_: self.update())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        checked = self.isChecked()
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(theme.ACCENT if checked else '#C3CEDC'))
        painter.drawRoundedRect(QRectF(0, 0, 40, 20), 10, 10)
        painter.setBrush(QColor('#FFFFFF'))
        knob_x = 23 if checked else 3
        painter.drawEllipse(QRectF(knob_x, 3, 14, 14))
        painter.end()


def section_title(text, hint=None):
    """分组标题 + 灰色说明文字"""
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(2)
    title = QLabel(text)
    title.setStyleSheet(
        f"color: {theme.TEXT}; font-size: 13px; font-weight: bold; background: transparent;")
    lay.addWidget(title)
    if hint:
        hint_lbl = QLabel(hint)
        hint_lbl.setWordWrap(True)
        hint_lbl.setStyleSheet(
            f"color: {theme.TEXT_TERTIARY}; font-size: 11px; background: transparent;")
        lay.addWidget(hint_lbl)
    return box


def divider():
    line = QFrame()
    line.setFixedHeight(1)
    line.setStyleSheet(f"background-color: {theme.BORDER}; border: none;")
    return line


def switch_row(title, hint, switch):
    """左侧标题+说明，右侧开关"""
    row = QWidget()
    lay = QHBoxLayout(row)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(12)
    text_box = QWidget()
    tl = QVBoxLayout(text_box)
    tl.setContentsMargins(0, 0, 0, 0)
    tl.setSpacing(2)
    t_lbl = QLabel(title)
    t_lbl.setStyleSheet(
        f"color: {theme.TEXT}; font-size: 13px; font-weight: bold; background: transparent;")
    tl.addWidget(t_lbl)
    if hint:
        h_lbl = QLabel(hint)
        h_lbl.setWordWrap(True)
        h_lbl.setStyleSheet(
            f"color: {theme.TEXT_TERTIARY}; font-size: 11px; background: transparent;")
        tl.addWidget(h_lbl)
    lay.addWidget(text_box, 1)
    lay.addWidget(switch, 0, Qt.AlignVCenter)
    return row
