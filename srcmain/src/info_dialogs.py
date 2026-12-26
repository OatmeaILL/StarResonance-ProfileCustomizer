# -*- coding: utf-8 -*-
"""信息对话框：教程 / FAQ / 关于"""

import os

from PyQt5.QtWidgets import (
    QDialog, QLabel, QTextBrowser, QPushButton,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QDesktopServices

from .constants import IMAGE_ABOUT, IMAGE_FAQ, IMAGE_TUTORIAL
from .i18n import t, get_tutorial_html, get_faq_html, get_about_html
from .paths import resource_path
from .title_bar import WindowResizeGrips, setup_frameless_dialog
from . import theme

# 非模态对话框单例引用（key -> QDialog），避免反复点击堆积窗口与隐藏对象
_singletons = {}


def _open_external_url(url):
    """仅允许 http/https 协议交由系统浏览器打开"""
    try:
        if url.scheme().lower() in ('http', 'https'):
            QDesktopServices.openUrl(url)
    except Exception:
        pass


def _build_info_dialog(parent, title, html_text, image_name, min_size, variant='primary', modal=True):
    """构建带图标的信息对话框"""
    dlg = QDialog(parent, Qt.Window)
    dlg.setModal(bool(modal))
    dlg.setWindowTitle(title)
    dlg.setMinimumSize(*min_size)
    layout = setup_frameless_dialog(dlg, title)
    layout.setContentsMargins(14, 10, 14, 14)
    layout.setSpacing(10)

    img_path = resource_path(os.path.join('image', image_name))
    if os.path.exists(img_path):
        lbl_img = QLabel()
        pix = QPixmap(img_path).scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        lbl_img.setPixmap(pix)
        lbl_img.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_img)

    text = QTextBrowser()
    text.setOpenExternalLinks(False)
    # 禁止 QTextBrowser 内部跳转 setSource 导致正文被清空成白屏，链接统一交外部浏览器
    text.setOpenLinks(False)
    text.anchorClicked.connect(_open_external_url)
    text.setHtml(html_text)
    layout.addWidget(text, 1)

    btn_ok = QPushButton(t('ok'))
    theme.set_variant(btn_ok, variant)
    btn_ok.setMinimumWidth(110)
    btn_ok.clicked.connect(dlg.close if not modal else dlg.accept)
    layout.addWidget(btn_ok, alignment=Qt.AlignCenter)
    # 初始焦点给确定按钮：正文区不出现输入态高亮，回车也能直接关闭
    btn_ok.setFocus()
    # 无边框窗口保留边缘缩放能力（教程/FAQ 正文较长时可拉大）
    dlg._resize_grips = WindowResizeGrips(dlg)
    return dlg


def _show_singleton_dialog(key, parent, factory):
    existing = _singletons.get(key)
    if existing is not None:
        try:
            existing.show()
            existing.raise_()
            existing.activateWindow()
            return existing
        except RuntimeError:
            _singletons.pop(key, None)
    dlg = factory()
    dlg.setAttribute(Qt.WA_DeleteOnClose, True)
    _singletons[key] = dlg

    def _clear_ref(*_args, _k=key):
        _singletons.pop(_k, None)

    dlg.destroyed.connect(_clear_ref)
    dlg.show()
    return dlg


def show_tutorial_dialog(parent):
    """显示使用教程对话框（非模态单例）"""
    def _factory():
        return _build_info_dialog(
            parent, t('dialog_tutorial_title'), get_tutorial_html(), IMAGE_TUTORIAL,
            (580, 620), 'primary', modal=False,
        )
    return _show_singleton_dialog('tutorial', parent, _factory)


def show_faq_dialog(parent):
    """显示常见问题对话框（非模态单例）"""
    def _factory():
        return _build_info_dialog(
            parent, t('dialog_faq_title'), get_faq_html(), IMAGE_FAQ,
            (500, 550), 'orange', modal=False,
        )
    return _show_singleton_dialog('faq', parent, _factory)


def show_about_dialog(parent):
    """显示关于对话框（模态）"""
    dlg = _build_info_dialog(
        parent, t('dialog_about_title'), get_about_html(), IMAGE_ABOUT,
        (450, 450), 'purple', modal=True,
    )
    dlg.setAttribute(Qt.WA_DeleteOnClose, False)
    dlg.exec_()
    return dlg
