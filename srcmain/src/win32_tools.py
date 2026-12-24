# -*- coding: utf-8 -*-
"""Win32 窗口操作：查找游戏窗口、调整分辨率、检测进程、手动捕获窗口"""

import os
import time
import ctypes
import ctypes.wintypes

from PyQt5.QtWidgets import QMessageBox
from PyQt5.QtCore import QTimer

from .constants import GAME_PROCESS_NAMES, GAME_WINDOW_TITLES
from .debug import debug_log
from .i18n import t

try:
    import ctypes
    import ctypes.wintypes
    HAS_WIN32 = True
except ImportError:
    HAS_WIN32 = False

user32 = ctypes.windll.user32 if HAS_WIN32 else None

if HAS_WIN32:
    _HWND = ctypes.wintypes.HWND
    user32.SetWindowPos.restype = ctypes.c_bool
    user32.SetWindowPos.argtypes = [
        _HWND, _HWND,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_uint
    ]
    user32.MoveWindow.restype = ctypes.c_bool
    user32.MoveWindow.argtypes = [
        _HWND, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, ctypes.c_bool
    ]
    user32.GetWindowLongW.restype = ctypes.c_long
    user32.GetWindowLongW.argtypes = [_HWND, ctypes.c_int]
    user32.SetWindowLongW.restype = ctypes.c_long
    user32.SetWindowLongW.argtypes = [_HWND, ctypes.c_int, ctypes.c_long]
    user32.ShowWindow.restype = ctypes.c_bool
    user32.ShowWindow.argtypes = [_HWND, ctypes.c_int]
    user32.GetWindowRect.restype = ctypes.c_bool
    user32.GetWindowRect.argtypes = [_HWND, ctypes.POINTER(ctypes.wintypes.RECT)]
    user32.GetAncestor.restype = _HWND
    user32.GetAncestor.argtypes = [_HWND, ctypes.c_uint]
    user32.IsWindow.restype = ctypes.c_bool
    user32.IsWindow.argtypes = [_HWND]
    user32.WindowFromPoint.restype = _HWND
    user32.WindowFromPoint.argtypes = [ctypes.wintypes.POINT]
    user32.GetCursorPos.restype = ctypes.c_bool
    user32.GetCursorPos.argtypes = [ctypes.POINTER(ctypes.wintypes.POINT)]
    user32.GetAsyncKeyState.restype = ctypes.c_short
    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextLengthW.argtypes = [_HWND]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [_HWND, ctypes.c_wchar_p, ctypes.c_int]
    user32.GetWindowThreadProcessId.restype = ctypes.c_uint32
    user32.GetWindowThreadProcessId.argtypes = [_HWND, ctypes.POINTER(ctypes.wintypes.DWORD)]
    user32.GetClassNameW.restype = ctypes.c_int
    user32.GetClassNameW.argtypes = [_HWND, ctypes.c_wchar_p, ctypes.c_int]
    user32.SendMessageTimeoutW.restype = ctypes.c_ssize_t
    user32.SendMessageTimeoutW.argtypes = [
        _HWND, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t,
        ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t)
    ]
    user32.IsWindowVisible.restype = ctypes.c_bool
    user32.IsWindowVisible.argtypes = [_HWND]


def _window_class_name(hwnd):
    if not HAS_WIN32:
        return ''
    buf = ctypes.create_unicode_buffer(256)
    try:
        user32.GetClassNameW(hwnd, buf, 256)
        return buf.value
    except Exception:
        return ''


# 进程名 TTL 缓存：每 3 秒轮询窗口时避免重复调用 psutil 查询同一批进程
_PROC_NAME_CACHE = {}
_PROC_NAME_TTL = 10.0


def _get_process_name_lower(pid_val):
    now = time.time()
    cached = _PROC_NAME_CACHE.get(pid_val)
    if cached is not None and now - cached[1] < _PROC_NAME_TTL:
        return cached[0]
    name = None
    try:
        import psutil
        name = psutil.Process(pid_val).name().lower()
    except Exception:
        # 高权限/已退出进程静默跳过，避免 debug 模式下每 3 秒刷大量 AccessDenied 日志
        name = None
    if len(_PROC_NAME_CACHE) > 512:
        # 防止长期运行缓存无限增长
        stale = [k for k, v in _PROC_NAME_CACHE.items() if now - v[1] >= _PROC_NAME_TTL]
        for k in stale:
            _PROC_NAME_CACHE.pop(k, None)
    _PROC_NAME_CACHE[pid_val] = (name, now)
    return name


def find_game_window():
    """查找游戏进程的窗口句柄，优先匹配已知标题，其次按进程名匹配"""
    if not HAS_WIN32:
        return 0, ''
    result = [0, '']

    def enum_callback(hwnd, _):
        try:
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            pid = ctypes.wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            pname = _get_process_name_lower(pid.value)
            if pname and pname in GAME_PROCESS_NAMES:
                if buf.value in GAME_WINDOW_TITLES:
                    result[0] = hwnd
                    result[1] = buf.value
                    return False
                elif result[0] == 0:
                    result[0] = hwnd
                    result[1] = buf.value
        except Exception:
            # ctypes 回调若抛异常会被吞并向 C 返回 0 导致提前结束枚举，必须兜底返回 True
            return True
        return True

    callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)
    cb = callback_type(enum_callback)
    try:
        user32.EnumWindows(cb, 0)
    except Exception as e:
        debug_log(f"EnumWindows 异常: {e}")
    return result[0], result[1]


def set_game_window_resolution(hwnd, width, height, scale_percent=100):
    """修改游戏窗口分辨率和缩放，并移动到左上角"""
    if not HAS_WIN32 or not hwnd:
        return False

    actual_w = int(width * scale_percent / 100)
    actual_h = int(height * scale_percent / 100)
    # WM_SIZE lParam 高低字各 16 位，超限会截断或 ctypes 溢出
    if not (1 <= actual_w <= 65535 and 1 <= actual_h <= 65535):
        debug_log(f"set_game_window_resolution: 尺寸超出合法范围 {actual_w}x{actual_h}")
        return False

    try:
        GWL_STYLE = -16
        WS_POPUP = 0x80000000
        WS_OVERLAPPEDWINDOW = 0x00CF0000
        WS_VISIBLE = 0x10000000
        SWP_NOZORDER = 0x0004
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_FRAMECHANGED = 0x0020

        current_style = user32.GetWindowLongW(hwnd, GWL_STYLE)
        style_changed = False

        if current_style & WS_POPUP:
            # 在保留原有 CLIP 等标志位的基础上切换为带边框窗口，而非直接整体覆盖常量
            new_style = (current_style & ~WS_POPUP) | WS_OVERLAPPEDWINDOW | WS_VISIBLE
            user32.SetWindowLongW(hwnd, GWL_STYLE, new_style)
            style_changed = True

        moved = user32.MoveWindow(hwnd, 0, 0, actual_w, actual_h, True)
        if not moved:
            moved = user32.SetWindowPos(hwnd, 0, 0, 0, actual_w, actual_h,
                                        SWP_NOZORDER | SWP_FRAMECHANGED)

        if not moved:
            debug_log(f"set_game_window_resolution: 窗口调整失败 hwnd={hwnd}, {actual_w}x{actual_h}")
            return False

        if style_changed:
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
                                SWP_NOZORDER | SWP_NOMOVE | SWP_NOSIZE | SWP_FRAMECHANGED)

        # 跨进程发送 WM_SIZE 使用带超时的 SendMessageTimeoutW，游戏卡死时不会拖死本工具 UI
        WM_SIZE = 0x0005
        SIZE_RESTORED = 0
        SMTO_NORMAL = 0x0000
        SMTO_ABORTIFHUNG = 0x0002
        lparam = ((actual_h & 0xFFFF) << 16) | (actual_w & 0xFFFF)
        result_buf = ctypes.c_size_t(0)
        user32.SendMessageTimeoutW(
            hwnd, WM_SIZE, SIZE_RESTORED, lparam,
            SMTO_NORMAL | SMTO_ABORTIFHUNG, 1000, ctypes.byref(result_buf)
        )
        return True
    except Exception as e:
        debug_log(f"set_game_window_resolution 异常: {e}")
        return False


def is_game_running():
    """检查游戏进程是否在运行"""
    try:
        import psutil
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] and proc.info['name'].lower() in GAME_PROCESS_NAMES:
                return True
    except Exception as e:
        debug_log(f"检测游戏进程失败: {e}")
    return False


class WindowCapture:
    """管理手动捕获游戏窗口的交互流程

    Captured callback signature: on_captured(hwnd, window_title, process_name, pid)
    """

    _SHELL_CLASSES = {'Shell_TrayWnd', 'Progman', 'WorkerW'}

    def __init__(self, parent_widget):
        self._parent = parent_widget
        self._capturing = False
        self._mouse_ready = False
        self._timer = None
        self._was_maximized = False
        self.on_captured = None
        self.on_cancel = None

    @property
    def is_capturing(self):
        return self._capturing

    def _restore_parent_window(self):
        if self._was_maximized:
            self._parent.showMaximized()
        else:
            self._parent.showNormal()
        self._parent.activateWindow()
        self._parent.raise_()

    def start(self, btn_capture_window):
        if not HAS_WIN32:
            QMessageBox.warning(self._parent, t('tip'), t('warning'))
            return
        debug_log("开始手动捕获游戏窗口")
        self._capturing = True
        self._mouse_ready = False
        self._was_maximized = self._parent.isMaximized()
        btn_capture_window.setEnabled(False)
        btn_capture_window.setText(t('capture_prompt'))
        btn_capture_window.setToolTip(t('tooltip_capture'))
        self._parent.showMinimized()

        if self._timer is None:
            self._timer = QTimer(self._parent)
            self._timer.timeout.connect(self._poll)
        self._timer.start(100)

    def _poll(self):
        if not self._capturing:
            self.cancel()
            return
        if not HAS_WIN32:
            self.cancel()
            return

        vk_escape = 0x1B
        if user32.GetAsyncKeyState(vk_escape) & 0x8000:
            self.cancel()
            return

        vk_lbutton = 0x01
        lbutton_down = user32.GetAsyncKeyState(vk_lbutton) & 0x8000
        if not self._mouse_ready:
            if not lbutton_down:
                self._mouse_ready = True
            return

        if lbutton_down:
            self._timer.stop()
            point = ctypes.wintypes.POINT()
            user32.GetCursorPos(ctypes.byref(point))
            hwnd = user32.WindowFromPoint(point)
            if hwnd:
                GA_ROOT = 2
                root_hwnd = user32.GetAncestor(hwnd, GA_ROOT)
                if root_hwnd:
                    hwnd = root_hwnd
            if hwnd and hwnd != int(self._parent.winId()):
                pid = ctypes.wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value == os.getpid() or _window_class_name(hwnd) in self._SHELL_CLASSES:
                    debug_log(f"忽略无效捕获目标(本进程或系统Shell): hwnd={hwnd}")
                    self.cancel()
                    return
                self._confirm(hwnd)
            else:
                self.cancel()

    def _confirm(self, hwnd):
        self._capturing = False
        self._restore_parent_window()
        debug_log(f"捕获到窗口: hwnd={hwnd}")

        length = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(max(1, length + 1))
        user32.GetWindowTextW(hwnd, buf, length + 1)
        window_title = buf.value

        pid = ctypes.wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        try:
            import psutil
            p = psutil.Process(pid.value)
            process_name = p.name()
        except Exception:
            process_name = t('capture_pid_label').format(pid.value)

        if not window_title:
            window_title = t('no_title')

        info_text = t('capture_confirm_text').format(
            window_title, process_name, pid.value, hwnd
        )
        reply = QMessageBox.question(
            self._parent, t('capture_confirm_title'), info_text,
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.on_captured:
                self.on_captured(hwnd, window_title, process_name, pid.value)
        else:
            self.cancel()

    def cancel(self):
        self._capturing = False
        if self._timer and self._timer.isActive():
            self._timer.stop()
        self._restore_parent_window()
        if self.on_cancel:
            self.on_cancel()
