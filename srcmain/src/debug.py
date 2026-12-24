# -*- coding: utf-8 -*-
"""Debug 日志系统：后台线程批量写盘，避免多线程搜索时主线程/worker 争抢锁并逐条 flush"""

import os
import json
import queue
import threading

from .paths import user_data_dir

_debug_enabled = False
_debug_log_file = None
_debug_queue = None
_writer_thread = None
_CLOSE_SENTINEL = object()


def _writer_loop(log_file, q):
    try:
        while True:
            try:
                line = q.get(timeout=0.5)
            except queue.Empty:
                try:
                    log_file.flush()
                except Exception:
                    pass
                continue
            if line is _CLOSE_SENTINEL:
                break
            try:
                log_file.write(line + '\n')
            except Exception:
                pass
            # 队列排空后立即 flush 一次，兼顾时效与批量吞吐
            if q.empty():
                try:
                    log_file.flush()
                except Exception:
                    pass
    finally:
        try:
            log_file.flush()
            log_file.close()
        except Exception:
            pass


def _init_debug():
    global _debug_enabled, _debug_log_file, _debug_queue, _writer_thread
    if _writer_thread is not None and _writer_thread.is_alive():
        return
    config_path = os.path.join(user_data_dir(), 'config.json')
    try:
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            _debug_enabled = bool(cfg.get('debug', False))
    except Exception:
        _debug_enabled = False
    if _debug_enabled:
        try:
            log_dir = os.path.join(user_data_dir(), 'logs')
            os.makedirs(log_dir, exist_ok=True)
            from datetime import datetime
            ts = datetime.now().strftime('%Y%m%d_%H%M%S')
            log_path = os.path.join(log_dir, f'debug_{ts}.log')
            _debug_log_file = open(log_path, 'w', encoding='utf-8')
            _debug_queue = queue.Queue()
            _writer_thread = threading.Thread(
                target=_writer_loop, args=(_debug_log_file, _debug_queue), daemon=True
            )
            _writer_thread.start()
        except Exception:
            _debug_log_file = None
            _debug_queue = None
            _writer_thread = None


def debug_log(msg):
    if not _debug_enabled or _debug_queue is None:
        return
    from datetime import datetime
    ts = datetime.now().strftime('%H:%M:%S.%f')[:-3]
    try:
        _debug_queue.put_nowait(f"[{ts}] {msg}")
    except Exception:
        pass


def _close_debug():
    global _debug_log_file, _debug_queue, _writer_thread, _debug_enabled
    t = _writer_thread
    q = _debug_queue
    if t is not None:
        try:
            q.put(_CLOSE_SENTINEL, timeout=1.0)
            t.join(timeout=2.0)
        except Exception:
            pass
    _writer_thread = None
    _debug_queue = None
    _debug_log_file = None
    _debug_enabled = False


def is_debug_enabled():
    """返回当前是否处于 debug 模式"""
    return _debug_enabled
