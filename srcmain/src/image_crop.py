# -*- coding: utf-8 -*-
"""图片裁剪编辑组件：选框拖拽、亮度/对比度/饱和度/色温调节、缩放平移"""

from PyQt5.QtWidgets import QLabel, QWidget, QSizePolicy
from PyQt5.QtCore import Qt, QRect, QRectF, QPoint, QSize, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QPixmap, QImage, QPainter, QPainterPath, QPen
from PIL import Image, ImageEnhance

from .debug import debug_log
from . import theme

# 图片目标尺寸常量
CARD_WIDTH = 468
CARD_HEIGHT = 774
AVATAR_WIDTH = 468
AVATAR_HEIGHT = 468

# 缩略图尺寸范围
THUMB_MIN_SIZE = 112
THUMB_MAX_SIZE = 180

# 预览/调色处理用的最大边长（仅用于屏幕预览；最终导出仍用全分辨率原图）
# 1400px 在正常缩放与 468x774 目标尺寸下清晰度足够，同时把多项调色叠加的最坏耗时压到约 50~70ms
PREVIEW_MAX_SIDE = 1400


def _scaled_size(src_w, src_h, box_w, box_h):
    """与 QPixmap.scaled(box, Qt.KeepAspectRatio) 等价的尺寸计算（纯算术，避免真的缩放整张图）"""
    if src_w <= 0 or src_h <= 0 or box_w <= 0 or box_h <= 0:
        return QSize(0, 0)
    rw = max(1, box_h * src_w // src_h)
    if rw <= box_w:
        return QSize(max(1, rw), max(1, box_h))
    return QSize(max(1, box_w), max(1, box_w * src_h // src_w))

# 选框颜色
SELECTION_COLOR = QColor(0, 180, 255)
SELECTION_PEN_WIDTH = 2
CORNER_PEN_WIDTH = 3
CORNER_LENGTH = 12


class ClickableLabel(QLabel):
    clicked = pyqtSignal()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class ImageCropWidget(QWidget):
    """带遮罩和选择框的图片裁剪组件"""

    def __init__(self, target_w, target_h, parent=None):
        super().__init__(parent)
        self.target_w = target_w
        self.target_h = target_h
        self.aspect_ratio = target_w / target_h
        self._pixmap = None
        self._processed_pixmap = None
        self._img_rect = QRect()
        self._sel_rect = QRect()
        self._dragging = False
        self._drag_start = QPoint()
        self._panning = False
        self._pan_last = QPoint()
        self._img_offset = QPoint(0, 0)
        self._brightness = 0
        self._contrast = 0
        self._saturation = 0
        self._temperature = 0
        self._zoom = 1.0
        self._zoom_callback = None
        self._preview_callback = None
        self._dirty = True
        self._pil_source = None
        self._preview_pil_src = None
        self._sel_initialized = False
        self._processed_version = 0
        self._display_pixmap = None
        self._display_key = None
        self.setMinimumSize(400, 300)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

    def set_image(self, pixmap):
        """载入图片并完整复位缩放、偏移和四项调色参数（一次性重建，避免多次刷新）"""
        self._pixmap = pixmap
        self._zoom = 1.0
        self._img_offset = QPoint(0, 0)
        self._brightness = 0
        self._contrast = 0
        self._saturation = 0
        self._temperature = 0
        self._sel_initialized = False
        self._dirty = True
        # 全分辨率 PIL 原图按需在导出时构建，编辑期间只保留降采样预览源
        self._pil_source = None
        self._preview_pil_src = self._build_preview_source(pixmap)
        self._update_layout()
        self._rebuild_processed()
        self.update()
        self._emit_preview()
        if self._zoom_callback:
            self._zoom_callback(self._zoom)

    @staticmethod
    def _extract_pil_source(pixmap):
        if pixmap is None or pixmap.isNull():
            return None
        img = pixmap.toImage().convertToFormat(QImage.Format_RGBA8888)
        w, h = img.width(), img.height()
        buf = img.bits()
        buf.setsize(img.sizeInBytes())
        return Image.frombytes("RGBA", (w, h), bytes(buf))

    @staticmethod
    def _build_preview_source(pixmap):
        """构建降采样 RGBA 预览源（最大边不超过 PREVIEW_MAX_SIDE），显著降低调色/预览开销"""
        if pixmap is None or pixmap.isNull():
            return None
        w, h = pixmap.width(), pixmap.height()
        max_side = max(w, h)
        if max_side > PREVIEW_MAX_SIDE:
            scale = PREVIEW_MAX_SIDE / max_side
            tw = max(1, int(round(w * scale)))
            th = max(1, int(round(h * scale)))
            scaled = pixmap.scaled(tw, th, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        else:
            scaled = pixmap
        img = scaled.toImage().convertToFormat(QImage.Format_RGBA8888)
        sw, sh = img.width(), img.height()
        buf = img.bits()
        buf.setsize(img.sizeInBytes())
        return Image.frombytes("RGBA", (sw, sh), bytes(buf))

    def _get_full_pil_source(self):
        """按需提取全分辨率 RGBA 原图（仅导出/确认裁剪时调用一次）"""
        if self._pil_source is None:
            self._pil_source = self._extract_pil_source(self._pixmap)
        return self._pil_source

    def _apply_adjustments(self, pil_img):
        """对 RGBA PIL 图应用当前亮度/对比度/饱和度/色温（point 的 lambda 仅生成 256 项 LUT）"""
        out = pil_img
        if self._brightness != 0:
            out = ImageEnhance.Brightness(out).enhance(1.0 + self._brightness / 100.0)
        if self._contrast != 0:
            out = ImageEnhance.Contrast(out).enhance(1.0 + self._contrast / 100.0)
        if self._saturation != 0:
            out = ImageEnhance.Color(out).enhance(1.0 + self._saturation / 100.0)
        if self._temperature != 0:
            r, g, b, a = out.split()
            shift = self._temperature / 100.0 * 30
            r = r.point(lambda x: min(255, max(0, int(x + shift))))
            b = b.point(lambda x: min(255, max(0, int(x - shift))))
            out = Image.merge("RGBA", (r, g, b, a))
        return out

    def reset_position(self):
        self._zoom = 1.0
        self._img_offset = QPoint(0, 0)
        self._update_layout()
        self.update()
        self._emit_preview()

    def reset_adjustments(self):
        self._brightness = 0
        self._contrast = 0
        self._saturation = 0
        self._temperature = 0
        self._dirty = True
        self._rebuild_processed()
        self.update()
        self._emit_preview()

    def get_source_image(self):
        """返回未调色、未裁剪的全分辨率原图（RGBA PIL）。"""
        return self._get_full_pil_source()

    def apply_adjustments(self, pil_img):
        """对给定 PIL 图应用当前四项调色（公开接口）。"""
        return self._apply_adjustments(pil_img)

    def get_state(self):
        """导出当前编辑状态（缩放、偏移、选区相对位置、四项调色），用于预设保存。"""
        state = {
            'zoom': float(self._zoom),
            'offset': [int(self._img_offset.x()), int(self._img_offset.y())],
            'brightness': int(self._brightness),
            'contrast': int(self._contrast),
            'saturation': int(self._saturation),
            'temperature': int(self._temperature),
            'sel': None,
        }
        if (not self._img_rect.isEmpty() and self._img_rect.width() > 0
                and self._img_rect.height() > 0 and not self._sel_rect.isEmpty()):
            iw, ih = self._img_rect.width(), self._img_rect.height()
            state['sel'] = [
                (self._sel_rect.x() - self._img_rect.x()) / iw,
                (self._sel_rect.y() - self._img_rect.y()) / ih,
                self._sel_rect.width() / iw,
                self._sel_rect.height() / ih,
            ]
        return state

    def apply_state(self, state):
        """恢复预设保存的编辑状态（原图载入后调用）。"""
        if not self._pixmap or not isinstance(state, dict):
            return
        def _clamp_int(v, lo, hi, default=0):
            try:
                return max(lo, min(hi, int(round(float(v)))))
            except (TypeError, ValueError):
                return default
        self._brightness = _clamp_int(state.get('brightness', 0), -100, 100)
        self._contrast = _clamp_int(state.get('contrast', 0), -100, 100)
        self._saturation = _clamp_int(state.get('saturation', 0), -100, 100)
        self._temperature = _clamp_int(state.get('temperature', 0), -100, 100)
        try:
            self._zoom = max(0.01, min(3.0, float(state.get('zoom', 1.0))))
        except (TypeError, ValueError):
            self._zoom = 1.0
        off = state.get('offset') or [0, 0]
        try:
            self._img_offset = QPoint(int(off[0]), int(off[1]))
        except (TypeError, ValueError, IndexError):
            self._img_offset = QPoint(0, 0)
        self._update_img_rect()
        sel = state.get('sel')
        if isinstance(sel, (list, tuple)) and len(sel) == 4:
            try:
                u0, v0, rw, rh = (float(x) for x in sel)
                iw, ih = self._img_rect.width(), self._img_rect.height()
                x = int(round(self._img_rect.x() + u0 * iw))
                y = int(round(self._img_rect.y() + v0 * ih))
                w = max(1, int(round(rw * iw)))
                h = max(1, int(round(rh * ih)))
                self._sel_rect = QRect(x, y, w, h)
                self._clamp_sel_rect_to_img()
            except (TypeError, ValueError):
                pass
        self._clamp_offset()
        self._sel_initialized = True
        self._dirty = True
        self._rebuild_processed()
        self.update()
        self._emit_preview()
        if self._zoom_callback:
            self._zoom_callback(self._zoom)

    def _set_adjustment(self, attr, val):
        """通用属性设置：检测变化后触发重绘和预览"""
        if getattr(self, attr) != val:
            setattr(self, attr, val)
            self._dirty = True
            self._rebuild_processed()
            self.update()
            self._emit_preview()

    def set_brightness(self, val):
        self._set_adjustment('_brightness', val)

    def set_contrast(self, val):
        self._set_adjustment('_contrast', val)

    def set_saturation(self, val):
        self._set_adjustment('_saturation', val)

    def set_temperature(self, val):
        self._set_adjustment('_temperature', val)

    def set_zoom(self, val):
        val = max(0.01, min(3.0, val))
        if abs(self._zoom - val) < 0.001:
            return
        sel_img_rx = None
        sel_img_ry = None
        if (not self._img_rect.isEmpty() and self._img_rect.width() > 0
                and self._img_rect.height() > 0 and not self._sel_rect.isEmpty()):
            sel_cx = self._sel_rect.center().x()
            sel_cy = self._sel_rect.center().y()
            sel_img_rx = (sel_cx - self._img_rect.x()) / self._img_rect.width()
            sel_img_ry = (sel_cy - self._img_rect.y()) / self._img_rect.height()
        self._zoom = val
        if sel_img_rx is not None:
            base_scaled = self._base_scaled_size()
            zoom_w = int(base_scaled.width() * self._zoom)
            zoom_h = int(base_scaled.height() * self._zoom)
            default_x = (self.width() - zoom_w) // 2
            default_y = (self.height() - zoom_h) // 2
            sel_cx = self._sel_rect.center().x()
            sel_cy = self._sel_rect.center().y()
            point_x = default_x + sel_img_rx * zoom_w
            point_y = default_y + sel_img_ry * zoom_h
            self._img_offset.setX(int(round(sel_cx - point_x)))
            self._img_offset.setY(int(round(sel_cy - point_y)))
        self._update_img_rect()
        self._clamp_offset()
        self.update()
        self._emit_preview()
        if self._zoom_callback:
            self._zoom_callback(self._zoom)

    def wheelEvent(self, event):
        # 以整数百分比为步进基准，避免浮点累加导致滑块/滚轮刻度回跳
        cur_pct = int(round(self._zoom * 100))
        delta = event.angleDelta().y()
        new_pct = min(300, cur_pct + 1) if delta > 0 else max(1, cur_pct - 1)
        self.set_zoom(new_pct / 100.0)
        event.accept()

    def _rebuild_processed(self):
        if not self._pixmap or not self._dirty:
            return
        self._dirty = False
        if self._brightness == 0 and self._contrast == 0 and self._saturation == 0 and self._temperature == 0:
            self._processed_pixmap = QPixmap(self._pixmap)
        else:
            debug_log(f"_rebuild_processed: brightness={self._brightness}, contrast={self._contrast}, saturation={self._saturation}, temperature={self._temperature}")
            # 调色在降采样预览源上进行（导出仍用全分辨率原图），避免 12MP 级全图逐项处理造成卡顿
            pil_img = self._preview_pil_src
            if pil_img is None:
                pil_img = self._build_preview_source(self._pixmap)
                self._preview_pil_src = pil_img
            if pil_img is None:
                return
            pil_img = self._apply_adjustments(pil_img)
            data = pil_img.tobytes()
            qimg = QImage(data, pil_img.width, pil_img.height, pil_img.width * 4, QImage.Format_RGBA8888)
            self._processed_pixmap = QPixmap.fromImage(qimg)
        self._processed_version += 1
        self._display_pixmap = None
        self._display_key = None

    def _base_scaled_size(self):
        """图片按控件尺寸 KeepAspectRatio 适配后的显示尺寸（纯算术，不实际缩放像素）"""
        if self._pixmap is None or self._pixmap.isNull():
            return QSize(0, 0)
        return _scaled_size(self._pixmap.width(), self._pixmap.height(), self.width(), self.height())

    def _get_display_pixmap(self):
        """缓存按 _img_rect 尺寸缩放好的显示用 pixmap，避免每帧重缩放整图"""
        if self._processed_pixmap is None or self._processed_pixmap.isNull() or self._img_rect.isEmpty():
            return None
        key = (self._processed_version, self._img_rect.width(), self._img_rect.height())
        if self._display_pixmap is None or self._display_key != key:
            self._display_pixmap = self._processed_pixmap.scaled(
                self._img_rect.size(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            self._display_key = key
        return self._display_pixmap

    def _update_img_rect(self):
        if not self._pixmap:
            return
        base_scaled = self._base_scaled_size()
        zoom_w = int(base_scaled.width() * self._zoom)
        zoom_h = int(base_scaled.height() * self._zoom)
        x = (self.width() - zoom_w) // 2 + self._img_offset.x()
        y = (self.height() - zoom_h) // 2 + self._img_offset.y()
        self._img_rect = QRect(x, y, zoom_w, zoom_h)

    def _update_layout(self):
        if not self._pixmap:
            return
        self._update_img_rect()
        img_w = self._pixmap.width()
        img_h = self._pixmap.height()
        scale_x = self.target_w / img_w if img_w > 0 else 1.0
        scale_y = self.target_h / img_h if img_h > 0 else 1.0
        scale = min(scale_x, scale_y, 1.0)
        base_scaled = self._base_scaled_size()
        sel_w = int(base_scaled.width() * scale)
        sel_h = int(sel_w / self.aspect_ratio)
        if sel_h > base_scaled.height():
            sel_h = base_scaled.height()
            sel_w = int(sel_h * self.aspect_ratio)
        sx = (self.width() - sel_w) // 2
        sy = (self.height() - sel_h) // 2
        self._sel_rect = QRect(sx, sy, sel_w, sel_h)
        self._sel_initialized = True

    def resizeEvent(self, event):
        # 调整窗口大小时保持选框在图像上的相对位置不变，而不是把选框重置回正中
        has_prev = (self._sel_initialized and self._pixmap is not None
                    and self._img_rect.width() > 0 and self._img_rect.height() > 0
                    and not self._sel_rect.isEmpty())
        if has_prev:
            iw, ih = self._img_rect.width(), self._img_rect.height()
            u0 = (self._sel_rect.x() - self._img_rect.x()) / iw
            v0 = (self._sel_rect.y() - self._img_rect.y()) / ih
            rw = self._sel_rect.width() / iw
            rh = self._sel_rect.height() / ih
            super().resizeEvent(event)
            self._update_img_rect()
            nw, nh = self._img_rect.width(), self._img_rect.height()
            new_w = max(1, int(round(nw * rw)))
            new_h = max(1, int(round(nh * rh)))
            new_x = int(round(self._img_rect.x() + u0 * nw))
            new_y = int(round(self._img_rect.y() + v0 * nh))
            self._sel_rect = QRect(new_x, new_y, new_w, new_h)
            self._clamp_sel_rect_to_img()
        else:
            self._update_layout()
            super().resizeEvent(event)

    @staticmethod
    def _clamp_range(value, lo, hi):
        if lo > hi:
            return (lo + hi) // 2
        return max(lo, min(value, hi))

    def _clamp_sel_rect_to_img(self):
        if self._img_rect.isEmpty() or self._sel_rect.isEmpty():
            return
        x = self._clamp_range(
            self._sel_rect.x(), self._img_rect.x(),
            self._img_rect.right() - self._sel_rect.width() + 1
        )
        y = self._clamp_range(
            self._sel_rect.y(), self._img_rect.y(),
            self._img_rect.bottom() - self._sel_rect.height() + 1
        )
        self._sel_rect.moveTopLeft(QPoint(x, y))

    def keyPressEvent(self, event):
        """方向键微调蓝色选框位置：1px；Shift+方向键 10px。"""
        deltas = {
            Qt.Key_Left: (-1, 0),
            Qt.Key_Right: (1, 0),
            Qt.Key_Up: (0, -1),
            Qt.Key_Down: (0, 1),
        }
        if (event.key() in deltas and self._pixmap and not self._sel_rect.isEmpty()
                and not self._img_rect.isEmpty()):
            step = 10 if (event.modifiers() & Qt.ShiftModifier) else 1
            dx, dy = deltas[event.key()]
            dx *= step
            dy *= step
            new_top_left = QPoint(
                self._clamp_range(self._sel_rect.x() + dx, self._img_rect.x(),
                                  self._img_rect.right() - self._sel_rect.width() + 1),
                self._clamp_range(self._sel_rect.y() + dy, self._img_rect.y(),
                                  self._img_rect.bottom() - self._sel_rect.height() + 1),
            )
            if new_top_left != self._sel_rect.topLeft():
                self._sel_rect.moveTopLeft(new_top_left)
                self._clamp_offset()
                self.update()
                self._emit_preview()
            event.accept()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setFocus(Qt.MouseFocusReason)
            if self._sel_rect.contains(event.pos()):
                self._dragging = True
                self._drag_start = event.pos() - self._sel_rect.topLeft()
                self.setCursor(Qt.SizeAllCursor)
            else:
                self._panning = True
                self._pan_last = event.pos()
                self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self._dragging:
            new_top_left = event.pos() - self._drag_start
            new_top_left.setX(self._clamp_range(
                new_top_left.x(), self._img_rect.x(),
                self._img_rect.right() - self._sel_rect.width() + 1
            ))
            new_top_left.setY(self._clamp_range(
                new_top_left.y(), self._img_rect.y(),
                self._img_rect.bottom() - self._sel_rect.height() + 1
            ))
            self._sel_rect.moveTopLeft(new_top_left)
            self._clamp_offset()
            self.update()
            self._emit_preview()
        elif self._panning:
            delta = event.pos() - self._pan_last
            self._img_offset += delta
            self._pan_last = event.pos()
            self._update_img_rect()
            self._clamp_offset()
            self.update()
            self._emit_preview()
        else:
            if self._sel_rect.contains(event.pos()):
                self.setCursor(Qt.SizeAllCursor)
            else:
                self.setCursor(Qt.OpenHandCursor)

    def mouseReleaseEvent(self, event):
        if self._dragging:
            self._dragging = False
            self.setCursor(Qt.SizeAllCursor if self._sel_rect.contains(event.pos()) else Qt.OpenHandCursor)
        if self._panning:
            self._panning = False
            self.setCursor(Qt.OpenHandCursor)

    def _clamp_offset(self):
        """约束图片偏移，使选框范围始终完整落在图片内（图片小于选框时居中，不产生透明黑边）"""
        if not self._pixmap or self._sel_rect.isEmpty():
            return
        base_scaled = self._base_scaled_size()
        zoom_w = max(1, int(base_scaled.width() * self._zoom))
        zoom_h = max(1, int(base_scaled.height() * self._zoom))
        default_x = (self.width() - zoom_w) // 2
        default_y = (self.height() - zoom_h) // 2
        sel_left = self._sel_rect.x()
        sel_top = self._sel_rect.y()
        sel_w = self._sel_rect.width()
        sel_h = self._sel_rect.height()

        # 图左缘 <= 选框左缘 且 图右缘 >= 选框右缘（right 用排他边界）
        min_ox = (sel_left + sel_w) - default_x - zoom_w
        max_ox = sel_left - default_x
        min_oy = (sel_top + sel_h) - default_y - zoom_h
        max_oy = sel_top - default_y
        ox = self._clamp_range(self._img_offset.x(), min_ox, max_ox)
        oy = self._clamp_range(self._img_offset.y(), min_oy, max_oy)
        self._img_offset = QPoint(int(ox), int(oy))
        self._update_img_rect()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        # 浅色圆角画布：与窗口浅灰底、白色卡片保持同一套视觉语言
        outer = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        clip_path = QPainterPath()
        clip_path.addRoundedRect(outer, 10, 10)
        painter.fillPath(clip_path, QColor(theme.CANVAS))
        painter.save()
        painter.setClipPath(clip_path)
        scaled = self._get_display_pixmap()
        if scaled is not None:
            painter.drawPixmap(self._img_rect, scaled)
            overlay = QColor(0, 0, 0, 128)
            inter = self._sel_rect.intersected(self._img_rect)
            if inter.isEmpty():
                painter.fillRect(self._img_rect, overlay)
            else:
                top_h = inter.top() - self._img_rect.top()
                if top_h > 0:
                    painter.fillRect(QRect(self._img_rect.x(), self._img_rect.y(),
                                           self._img_rect.width(), top_h), overlay)
                bottom_y = inter.bottom() + 1
                bottom_h = self._img_rect.bottom() - bottom_y + 1
                if bottom_h > 0:
                    painter.fillRect(QRect(self._img_rect.x(), bottom_y,
                                           self._img_rect.width(), bottom_h), overlay)
                left_w = inter.left() - self._img_rect.left()
                if left_w > 0:
                    painter.fillRect(QRect(self._img_rect.x(), inter.y(),
                                           left_w, inter.height()), overlay)
                right_x = inter.right() + 1
                right_w = self._img_rect.right() - right_x + 1
                if right_w > 0:
                    painter.fillRect(QRect(right_x, inter.y(),
                                           right_w, inter.height()), overlay)
            pen = QPen(SELECTION_COLOR, SELECTION_PEN_WIDTH, Qt.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(self._sel_rect)
            pen2 = QPen(SELECTION_COLOR, CORNER_PEN_WIDTH)
            painter.setPen(pen2)
            r = self._sel_rect
            painter.drawLine(r.topLeft(), r.topLeft() + QPoint(CORNER_LENGTH, 0))
            painter.drawLine(r.topLeft(), r.topLeft() + QPoint(0, CORNER_LENGTH))
            painter.drawLine(r.topRight(), r.topRight() + QPoint(-CORNER_LENGTH, 0))
            painter.drawLine(r.topRight(), r.topRight() + QPoint(0, CORNER_LENGTH))
            painter.drawLine(r.bottomLeft(), r.bottomLeft() + QPoint(CORNER_LENGTH, 0))
            painter.drawLine(r.bottomLeft(), r.bottomLeft() + QPoint(0, -CORNER_LENGTH))
            painter.drawLine(r.bottomRight(), r.bottomRight() + QPoint(-CORNER_LENGTH, 0))
            painter.drawLine(r.bottomRight(), r.bottomRight() + QPoint(0, -CORNER_LENGTH))
            painter.setFont(QFont(theme.font_family(), 9))
            label = f"{self.target_w}x{self.target_h}"
            # 兼容旧版 PyQt5（< 5.11）：horizontalAdvance 不存在时回退到 width
            fm = painter.fontMetrics()
            try:
                label_w = fm.horizontalAdvance(label)
            except AttributeError:
                label_w = fm.width(label)
            label_x = r.x() + (r.width() - label_w) // 2
            label_y = r.y() - 5
            # 半透明白底小标签：选框落在亮/暗画面上都能看清目标尺寸
            pill = QRectF(label_x - 6, label_y - fm.ascent() - 2,
                          label_w + 12, fm.height() + 2)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(255, 255, 255, 215))
            painter.drawRoundedRect(pill, 4, 4)
            painter.setPen(QColor(0x33, 0x33, 0x33))
            painter.drawText(label_x, label_y, label)
        painter.restore()
        painter.setPen(QPen(QColor(theme.BORDER), 1))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(clip_path)
        painter.end()

    def get_cropped_image(self, apply_adjustments=True):
        if not self._pixmap:
            return None
        inter = self._sel_rect.intersected(self._img_rect)
        if inter.isEmpty():
            debug_log("get_cropped_image: 选区与图片无交集")
            return None
        debug_log(f"get_cropped_image: sel_rect={self._sel_rect}, img_rect={self._img_rect}, inter={inter}, target={self.target_w}x{self.target_h}")
        base_pil = self._get_full_pil_source()
        if base_pil is None:
            return None
        pil_img = self._apply_adjustments(base_pil) if apply_adjustments else base_pil
        full = (inter == self._img_rect)
        if full:
            # 整张图都在选区内：直接使用全图，避免浮点取整误差导致多一次缩放
            crop_x = 0
            crop_y = 0
            crop_w = pil_img.width
            crop_h = pil_img.height
            if pil_img.width == self.target_w and pil_img.height == self.target_h:
                return pil_img.copy() if pil_img.mode == 'RGBA' else pil_img.convert('RGBA')
        else:
            scale_x = pil_img.width / self._img_rect.width()
            scale_y = pil_img.height / self._img_rect.height()
            crop_x = int((inter.x() - self._img_rect.x()) * scale_x)
            crop_y = int((inter.y() - self._img_rect.y()) * scale_y)
            crop_w = int(inter.width() * scale_x)
            crop_h = int(inter.height() * scale_y)
            crop_x = max(0, crop_x)
            crop_y = max(0, crop_y)
            crop_w = min(crop_w, pil_img.width - crop_x)
            crop_h = min(crop_h, pil_img.height - crop_y)
        if crop_w <= 0 or crop_h <= 0:
            return None
        cropped = pil_img.crop((crop_x, crop_y, crop_x + crop_w, crop_y + crop_h))
        canvas = Image.new("RGBA", (self.target_w, self.target_h), (0, 0, 0, 0))
        paste_x = int((inter.x() - self._sel_rect.x()) / self._sel_rect.width() * self.target_w)
        paste_y = int((inter.y() - self._sel_rect.y()) / self._sel_rect.height() * self.target_h)
        paste_w = max(1, int(inter.width() / self._sel_rect.width() * self.target_w))
        paste_h = max(1, int(inter.height() / self._sel_rect.height() * self.target_h))
        resized_part = cropped.resize((paste_w, paste_h), Image.LANCZOS)
        canvas.paste(resized_part, (paste_x, paste_y))
        return canvas

    def has_image(self):
        """是否已载入图片"""
        return self._pixmap is not None and not self._pixmap.isNull()

    def _emit_preview(self):
        if self._preview_callback and self._pixmap:
            self._preview_callback(self.get_preview_pixmap())

    def get_preview_pixmap(self):
        if not self._processed_pixmap or self._img_rect.isEmpty():
            return None
        inter = self._sel_rect.intersected(self._img_rect)
        if inter.isEmpty():
            return None
        scale_x = self._processed_pixmap.width() / self._img_rect.width()
        scale_y = self._processed_pixmap.height() / self._img_rect.height()
        sx = int((inter.x() - self._img_rect.x()) * scale_x)
        sy = int((inter.y() - self._img_rect.y()) * scale_y)
        sw = int(inter.width() * scale_x)
        sh = int(inter.height() * scale_y)
        sx = max(0, sx)
        sy = max(0, sy)
        sw = min(sw, self._processed_pixmap.width() - sx)
        sh = min(sh, self._processed_pixmap.height() - sy)
        if sw <= 0 or sh <= 0:
            return None
        canvas = QPixmap(self.target_w, self.target_h)
        canvas.fill(Qt.transparent)
        painter = QPainter(canvas)
        paste_x = int((inter.x() - self._sel_rect.x()) / self._sel_rect.width() * self.target_w)
        paste_y = int((inter.y() - self._sel_rect.y()) / self._sel_rect.height() * self.target_h)
        paste_w = max(1, int(inter.width() / self._sel_rect.width() * self.target_w))
        paste_h = max(1, int(inter.height() / self._sel_rect.height() * self.target_h))
        cropped = self._processed_pixmap.copy(sx, sy, sw, sh)
        scaled = cropped.scaled(paste_w, paste_h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        painter.drawPixmap(paste_x, paste_y, scaled)
        painter.end()
        return canvas


def draw_preview_border(pixmap):
    """在预览 pixmap 四周绘制与编辑窗口选框一致的蓝色虚线边框

    框住整个预览画布，即实际导出裁剪的区域（含无图片的透明部分）；
    仅用于显示，不写入导出的图片文件。
    """
    if pixmap is None or pixmap.isNull():
        return pixmap
    rect = pixmap.rect()
    # 内缩 1px 保证 2px 虚线不被 pixmap 边缘裁掉
    if rect.width() > 8 and rect.height() > 8:
        rect = rect.adjusted(1, 1, -1, -1)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    pen = QPen(SELECTION_COLOR, SELECTION_PEN_WIDTH, Qt.DashLine)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    painter.drawRect(rect)
    corner_len = max(1, min(CORNER_LENGTH, rect.width() // 3, rect.height() // 3))
    pen2 = QPen(SELECTION_COLOR, CORNER_PEN_WIDTH)
    painter.setPen(pen2)
    painter.drawLine(rect.topLeft(), rect.topLeft() + QPoint(corner_len, 0))
    painter.drawLine(rect.topLeft(), rect.topLeft() + QPoint(0, corner_len))
    painter.drawLine(rect.topRight(), rect.topRight() + QPoint(-corner_len, 0))
    painter.drawLine(rect.topRight(), rect.topRight() + QPoint(0, corner_len))
    painter.drawLine(rect.bottomLeft(), rect.bottomLeft() + QPoint(corner_len, 0))
    painter.drawLine(rect.bottomLeft(), rect.bottomLeft() + QPoint(0, -corner_len))
    painter.drawLine(rect.bottomRight(), rect.bottomRight() + QPoint(-corner_len, 0))
    painter.drawLine(rect.bottomRight(), rect.bottomRight() + QPoint(0, -corner_len))
    painter.end()
    return pixmap
