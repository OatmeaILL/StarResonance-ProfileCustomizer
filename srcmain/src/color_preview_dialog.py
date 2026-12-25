# -*- coding: utf-8 -*-
"""游戏内效果预览对话框（集成到主程序）。

展示三栏：处理后源图 / 写入 pkg 的预补偿贴图 / 正向模型预测的游戏内输出，
支持调整 Bloom 强度、高光上限、开关补偿与 Bloom，并可保存预测图或写入贴图。
计算在后台线程执行并自动合并连续请求，避免界面卡顿。
"""

import os
import threading

import numpy as np
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFrame,
    QGroupBox, QHBoxLayout, QLabel, QMessageBox, QPushButton, QSizePolicy,
    QSpinBox, QVBoxLayout,
)

from .color_sim import compute_stats, preview_pipeline
from .i18n import t


_DIALOG_QSS = """
QDialog { background-color: #232323; }
QLabel { color: #e6e6e6; }
QGroupBox {
    color: #e6e6e6; font-weight: bold;
    border: 1px solid #555; border-radius: 6px;
    margin-top: 10px; padding-top: 14px;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 6px; }
QFrame#ingameBar {
    background-color: #2e2e2e; border: 1px solid #444; border-radius: 6px;
}
QFrame#ingameSummary {
    background-color: #2b2b2b; border: 1px solid #444; border-radius: 6px;
}
QCheckBox { color: #e6e6e6; spacing: 6px; }
QDoubleSpinBox, QSpinBox, QComboBox {
    background-color: #3a3a3a; color: #eeeeee;
    border: 1px solid #555; border-radius: 4px; padding: 3px 6px;
}
QComboBox QAbstractItemView {
    background-color: #2e2e2e; color: #eeeeee;
    selection-background-color: #16a085;
}
QPushButton {
    background-color: #444; color: #eee; font-weight: bold;
    padding: 6px 14px; border-radius: 4px;
}
QPushButton:hover { background-color: #5a5a5a; }
QPushButton#primary { background-color: #16a085; }
QPushButton#primary:hover { background-color: #138d75; }
"""

_PANEL_IMG_QSS = "background-color: #1c1c1c; border: 1px solid #3f3f3f; border-radius: 4px;"
_PANEL_STATS_QSS = "color: #b5b5b5; font-size: 11px;"


def _pil_to_pixmap(im):
    """PIL RGB 图像转 QPixmap（显式深拷贝，避免 numpy 缓冲被回收）。"""
    arr = np.asarray(im.convert("RGB"))
    h, w = arr.shape[:2]
    qim = QImage(arr.data, w, h, 3 * w, QImage.Format_RGB888).copy()
    return QPixmap.fromImage(qim)


def _fmt_vec(v):
    return "[" + ", ".join(f"{x:.1f}" for x in v) + "]"


class ColorPreviewDialog(QDialog):
    """游戏内效果预览对话框。"""

    def __init__(self, parent, source_img, mode, source_provider=None, initial_compensate=True):
        super().__init__(parent, Qt.Window)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setWindowTitle(t('ingame_title'))
        self.setStyleSheet(_DIALOG_QSS)
        self.setMinimumSize(900, 600)
        self.resize(1180, 760)

        self._source = source_img.convert("RGB")
        self._mode = mode if mode in ('card', 'avatar') else 'card'
        self._source_provider = source_provider
        self._processed = None
        self._written = None
        self._simulated = None
        self._initial_compensate = bool(initial_compensate)

        # 后台计算：只保留最新请求，避免连续调节时重复计算与阻塞界面
        self._job_seq = 0
        self._cv = threading.Condition()
        self._request = None
        self._result = None
        self._worker_busy = False
        self._closed = False

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._request_recompute)
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.timeout.connect(self._refresh_pixmaps)
        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(30)
        self._poll_timer.timeout.connect(self._poll_result)

        self._build_ui()
        self._update_mode_label()

        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()
        self.destroyed.connect(self._shutdown_worker)
        QTimer.singleShot(0, self._request_recompute)

    # ---------- UI ----------
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel(t('ingame_title'))
        title.setStyleSheet("font-size: 15px; font-weight: bold; color: #ffffff;")
        header.addWidget(title)
        header.addStretch(1)
        lbl_target = QLabel(t('ingame_target'))
        lbl_target.setStyleSheet("color: #cfcfcf;")
        header.addWidget(lbl_target)
        self.combo_mode = QComboBox()
        self.combo_mode.addItems([t('workflow_card'), t('workflow_avatar')])
        self.combo_mode.setMinimumWidth(110)
        self.combo_mode.setToolTip(t('ingame_mode_tip'))
        self.combo_mode.setCurrentIndex(0 if self._mode == 'card' else 1)
        self.combo_mode.currentIndexChanged.connect(self._on_mode_changed)
        header.addWidget(self.combo_mode)
        self.lbl_mode = QLabel("")
        self.lbl_mode.setStyleSheet("color: #9fd8c8; font-weight: bold;")
        header.addWidget(self.lbl_mode)
        root.addLayout(header)

        bar = QFrame()
        bar.setObjectName("ingameBar")
        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(12, 8, 12, 8)
        bar_layout.setSpacing(14)
        self.chk_comp = QCheckBox(t('ingame_chk_comp'))
        self.chk_comp.setChecked(self._initial_compensate)
        self.chk_comp.toggled.connect(self._schedule_recompute)
        bar_layout.addWidget(self.chk_comp)
        self.chk_bloom = QCheckBox(t('ingame_chk_bloom'))
        self.chk_bloom.setChecked(True)
        self.chk_bloom.toggled.connect(self._schedule_recompute)
        bar_layout.addWidget(self.chk_bloom)
        lbl_bloom = QLabel(t('ingame_bloom_scale'))
        bar_layout.addWidget(lbl_bloom)
        self.spin_bloom = QDoubleSpinBox()
        self.spin_bloom.setRange(0.0, 2.0)
        self.spin_bloom.setSingleStep(0.1)
        self.spin_bloom.setDecimals(1)
        self.spin_bloom.setValue(1.0)
        self.spin_bloom.setToolTip(t('ingame_bloom_scale_tip'))
        self.spin_bloom.valueChanged.connect(self._schedule_recompute)
        bar_layout.addWidget(self.spin_bloom)
        lbl_limit = QLabel(t('ingame_limit'))
        bar_layout.addWidget(lbl_limit)
        self.spin_limit = QSpinBox()
        self.spin_limit.setRange(180, 255)
        self.spin_limit.setValue(255)
        self.spin_limit.setToolTip(t('ingame_limit_tip'))
        self.spin_limit.valueChanged.connect(self._schedule_recompute)
        bar_layout.addWidget(self.spin_limit)
        bar_layout.addStretch(1)
        root.addWidget(bar)

        panels = QHBoxLayout()
        panels.setSpacing(10)
        self._panel_labels = []
        self._panel_stats = []
        for key in ('ingame_panel_src', 'ingame_panel_written', 'ingame_panel_sim'):
            box = QGroupBox(t(key))
            v = QVBoxLayout(box)
            v.setContentsMargins(8, 10, 8, 8)
            v.setSpacing(6)
            img_lbl = QLabel()
            img_lbl.setAlignment(Qt.AlignCenter)
            img_lbl.setMinimumSize(220, 240)
            img_lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            img_lbl.setStyleSheet(_PANEL_IMG_QSS)
            v.addWidget(img_lbl, 1)
            stat = QLabel("")
            stat.setAlignment(Qt.AlignLeft)
            stat.setStyleSheet(_PANEL_STATS_QSS)
            stat.setWordWrap(True)
            v.addWidget(stat)
            panels.addWidget(box, 1)
            self._panel_labels.append(img_lbl)
            self._panel_stats.append(stat)
        root.addLayout(panels, 1)

        summary = QFrame()
        summary.setObjectName("ingameSummary")
        sl = QVBoxLayout(summary)
        sl.setContentsMargins(12, 8, 12, 8)
        sl.setSpacing(4)
        self.lbl_summary = QLabel("")
        self.lbl_summary.setWordWrap(True)
        self.lbl_summary.setStyleSheet("color: #e6e6e6; font-weight: bold;")
        sl.addWidget(self.lbl_summary)
        note = QLabel(t('ingame_note'))
        note.setWordWrap(True)
        note.setStyleSheet("color: #a9a9a9; font-size: 11px;")
        sl.addWidget(note)
        root.addWidget(summary)

        bottom = QHBoxLayout()
        bottom.setSpacing(8)
        self.btn_save_sim = QPushButton(t('ingame_save_sim'))
        self.btn_save_sim.setObjectName("primary")
        self.btn_save_sim.setMinimumHeight(36)
        self.btn_save_sim.clicked.connect(self._save_simulated)
        bottom.addWidget(self.btn_save_sim)
        self.btn_save_written = QPushButton(t('ingame_save_written'))
        self.btn_save_written.setMinimumHeight(36)
        self.btn_save_written.clicked.connect(self._save_written)
        bottom.addWidget(self.btn_save_written)
        self.lbl_status = QLabel("")
        self.lbl_status.setStyleSheet("color: #9fd8c8;")
        # 状态文字（保存路径/异常信息）可能较长：忽略 sizeHint 以免挤压按钮，但占据中间剩余宽度以正常显示
        self.lbl_status.setSizePolicy(QSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred))
        self.lbl_status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        bottom.addWidget(self.lbl_status, 1)
        self.btn_close = QPushButton(t('close'))
        self.btn_close.setMinimumHeight(36)
        self.btn_close.clicked.connect(self.close)
        bottom.addWidget(self.btn_close)
        root.addLayout(bottom)

    def _update_mode_label(self):
        w, h = self._source.size
        self.lbl_mode.setText(f"{w}x{h}")

    def _on_mode_changed(self, index):
        """对话框内切换名片/头像：通过主窗口提供的加载器获取对应裁剪图。"""
        new_mode = 'card' if index == 0 else 'avatar'
        if new_mode == self._mode:
            return
        img = None
        if self._source_provider is not None:
            try:
                img = self._source_provider(new_mode)
            except Exception:
                img = None
        if img is None:
            name = t('workflow_card') if new_mode == 'card' else t('workflow_avatar')
            self.combo_mode.blockSignals(True)
            self.combo_mode.setCurrentIndex(0 if self._mode == 'card' else 1)
            self.combo_mode.blockSignals(False)
            QMessageBox.information(self, t('tip'), t('ingame_no_source_for_mode').format(name))
            return
        self.set_source(img, new_mode)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._resize_timer.start(60)

    def closeEvent(self, event):
        self._shutdown_worker()
        super().closeEvent(event)

    # ---------- 外部接口 ----------
    def set_source(self, source_img, mode):
        """复用对话框时更新源图与目标类型。"""
        new_mode = mode if mode in ('card', 'avatar') else self._mode
        new_source = source_img.convert("RGB")
        # 仅在目标类型或图片尺寸变化时清空旧结果，避免短暂显示另一目标的旧图造成误判；
        # 同目标刷新（例如再次点击“效果预览”）保留旧图，计算完成后直接替换，避免闪白
        reset_panels = (new_mode != self._mode) or (new_source.size != self._source.size)
        self._source = new_source
        self._mode = new_mode
        self.combo_mode.blockSignals(True)
        self.combo_mode.setCurrentIndex(0 if self._mode == 'card' else 1)
        self.combo_mode.blockSignals(False)
        self._update_mode_label()
        if reset_panels:
            self._processed = self._written = self._simulated = None
            for lab in self._panel_labels:
                lab.clear()
            for stat in self._panel_stats:
                stat.setText("")
            self.lbl_summary.setText("")
        self.lbl_status.setText("")
        self._schedule_recompute()

    def set_compensate(self, checked):
        """同步主界面「对齐游戏内色调」勾选状态。"""
        if self.chk_comp.isChecked() == bool(checked):
            return
        self.chk_comp.blockSignals(True)
        self.chk_comp.setChecked(bool(checked))
        self.chk_comp.blockSignals(False)
        self._schedule_recompute()

    # ---------- 后台计算 ----------
    def _schedule_recompute(self, *_args):
        # 立即作废旧请求：防抖等待期间即使旧任务先算完，也不会把旧参数/旧源图的结果显示出来
        self._job_seq += 1
        self._timer.start(100)

    def _request_recompute(self):
        self._timer.stop()
        if self._closed:
            return
        self._job_seq += 1
        kwargs = dict(
            im=self._source,
            compensate=self.chk_comp.isChecked(),
            k_scale=float(self.spin_bloom.value()),
            with_bloom=self.chk_bloom.isChecked(),
            highlight_limit=int(self.spin_limit.value()),
        )
        with self._cv:
            self._request = (self._job_seq, kwargs)
            self._result = None
            self._cv.notify_all()
        self.lbl_status.setText(t('ingame_computing'))
        if not self._poll_timer.isActive():
            self._poll_timer.start()

    def _worker_loop(self):
        while True:
            with self._cv:
                while self._request is None and not self._closed:
                    self._cv.wait()
                if self._closed:
                    return
                job_id, kwargs = self._request
                self._request = None
                self._worker_busy = True
            try:
                result = preview_pipeline(**kwargs)
                err = None
            except Exception as e:
                result = None
                err = f"{type(e).__name__}: {e}"
            with self._cv:
                self._result = (job_id, result, err)
                self._worker_busy = False
                self._cv.notify_all()

    def _poll_result(self):
        with self._cv:
            res = self._result
            if res is not None:
                self._result = None
            idle = (res is None and self._request is None and not self._worker_busy)
        if res is None:
            if idle:
                self._poll_timer.stop()
            return
        job_id, result, err = res
        if job_id != self._job_seq:
            return
        if err:
            self.lbl_status.setText(err)
            return
        processed, written, simulated = result
        self._processed, self._written, self._simulated = processed, written, simulated
        stats = compute_stats(processed, simulated)
        self._update_texts(stats)
        self._refresh_pixmaps()
        self.lbl_status.setText("")

    def _shutdown_worker(self, *_args):
        with self._cv:
            already_closed = self._closed
            self._closed = True
            self._cv.notify_all()
        if not already_closed:
            try:
                self._poll_timer.stop()
            except RuntimeError:
                pass

    def _update_texts(self, stats):
        imgs = (self._processed, self._written, self._simulated)
        for im, stat_lbl in zip(imgs, self._panel_stats):
            if im is None:
                continue
            a = np.asarray(im, dtype=np.float32)
            stat_lbl.setText(t('ingame_stats').format(
                im.width, im.height,
                _fmt_vec(a.mean(axis=(0, 1))),
                _fmt_vec(a.max(axis=(0, 1))),
            ))
        self.lbl_summary.setText(t('ingame_summary').format(
            _fmt_vec(stats['bias']),
            _fmt_vec(stats['mae']),
            _fmt_vec(stats['rmse']),
        ))

    def _refresh_pixmaps(self):
        imgs = (self._processed, self._written, self._simulated)
        for lab, im in zip(self._panel_labels, imgs):
            if im is None:
                continue
            tw = max(lab.width() - 8, 120)
            th = max(lab.height() - 8, 120)
            pix = _pil_to_pixmap(im).scaled(tw, th, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            lab.setPixmap(pix)

    # ---------- 保存 ----------
    def _save_image(self, im, title_key, default_name):
        if im is None:
            return
        default_path = os.path.join(os.path.expanduser("~"), default_name)
        path, _ = QFileDialog.getSaveFileName(self, t(title_key), default_path, "PNG (*.png)")
        if not path:
            return
        if not path.lower().endswith(".png"):
            path += ".png"
        try:
            im.save(path, "PNG")
            self.lbl_status.setText(t('ingame_saved').format(path))
        except Exception as e:
            self.lbl_status.setText(f"{type(e).__name__}: {e}")

    def _save_simulated(self):
        self._save_image(self._simulated, 'ingame_save_title_sim', "in_game_preview.png")

    def _save_written(self):
        self._save_image(self._written, 'ingame_save_title_written', "written_texture.png")
