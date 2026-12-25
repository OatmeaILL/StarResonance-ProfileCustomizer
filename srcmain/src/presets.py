# -*- coding: utf-8 -*-
"""名片/头像预设管理：保存“裁剪后未调色图 + 调色参数”与最终效果图。

存储位置：%LOCALAPPDATA%\\SRProfileCustomizer\\presets\\
- presets.json：预设索引（id/name/type/file/source_file/state/created/...）
- {id}.png：最终裁剪效果图（用于悬停预览与直接写入缓存）
- {id}_src.png：裁剪后、未调色的目标尺寸图（468x774 或 468x468），载入后恢复调色参数即可继续微调
"""

import json
import os
import time
import uuid

from PIL import Image

from .paths import user_data_dir

_VALID_TYPES = ('card', 'avatar')


def presets_dir():
    path = os.path.join(user_data_dir(), 'presets')
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        pass
    return path


def _index_path():
    return os.path.join(presets_dir(), 'presets.json')


def _read_index():
    try:
        with open(_index_path(), 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, list):
            return [
                r for r in data
                if isinstance(r, dict) and r.get('id') and r.get('file')
                and r.get('type') in _VALID_TYPES
            ]
    except (OSError, ValueError):
        pass
    return []


def _remove_quietly(path):
    try:
        os.remove(path)
    except OSError:
        pass


def _write_index(items):
    path = _index_path()
    tmp = path + '.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        _remove_quietly(tmp)
        raise


def list_presets():
    """返回全部预设记录（最新保存在最前）。"""
    return _read_index()


def preset_thumb_path(record):
    return os.path.join(presets_dir(), record['file'])


def preset_source_path(record):
    return os.path.join(presets_dir(), record.get('source_file') or record['file'])


def _save_png_atomic(pil_img, path):
    tmp = path + '.tmp'
    im = pil_img
    if im.mode not in ('RGB', 'RGBA'):
        im = im.convert('RGBA')
    try:
        im.save(tmp, 'PNG')
        os.replace(tmp, path)
    except Exception:
        _remove_quietly(tmp)
        raise


def save_preset(name, preset_type, source_img, preview_img, state=None, overwrite_id=None):
    """保存预设：裁剪后未调色图（目标尺寸）+ 调色参数 + 最终效果缩略图。"""
    if preset_type not in _VALID_TYPES:
        raise ValueError(f"invalid preset type: {preset_type}")
    items = _read_index()
    old_rec = None
    if overwrite_id:
        old_rec = next((r for r in items if r.get('id') == overwrite_id), None)
        items = [r for r in items if r.get('id') != overwrite_id]

    pid = uuid.uuid4().hex[:10]
    thumb_name = f"{pid}.png"
    source_name = f"{pid}_src.png"
    thumb_path = os.path.join(presets_dir(), thumb_name)
    source_path = os.path.join(presets_dir(), source_name)
    # 先写新文件与新索引，全部成功后再删除被覆盖的旧文件；
    # 中途失败时清理新文件，旧预设与旧文件保持可用
    try:
        _save_png_atomic(preview_img, thumb_path)
        _save_png_atomic(source_img, source_path)
        rec = {
            'id': pid,
            'name': name,
            'type': preset_type,
            'file': thumb_name,
            'source_file': source_name,
            'state': state if isinstance(state, dict) else {},
            'created': int(time.time()),
            'width': source_img.width,
            'height': source_img.height,
            'preview_width': preview_img.width,
            'preview_height': preview_img.height,
        }
        items.insert(0, rec)
        _write_index(items)
    except Exception:
        _remove_quietly(thumb_path)
        _remove_quietly(source_path)
        raise

    if old_rec is not None:
        for key in ('file', 'source_file'):
            if old_rec.get(key):
                _remove_quietly(os.path.join(presets_dir(), old_rec[key]))
    return rec


def load_preset_thumb(record):
    """读取预设最终效果图（用于悬停预览；兼容旧版仅有此图的情况）。"""
    with Image.open(preset_thumb_path(record)) as im:
        im.load()
        return im.copy()


def load_preset_source(record):
    """读取预设保存的原图（旧版预设无原图时回退为效果图）。"""
    with Image.open(preset_source_path(record)) as im:
        im.load()
        return im.copy()


def load_preset_image(record):
    """兼容旧接口：返回最终效果图。"""
    return load_preset_thumb(record)


def delete_preset(preset_id):
    """删除预设记录与相关图片，返回被删除的记录（不存在返回 None）。"""
    items = _read_index()
    removed = None
    keep = []
    for rec in items:
        if rec.get('id') == preset_id:
            removed = rec
        else:
            keep.append(rec)
    if removed is not None:
        # 先写索引再删文件：索引写入失败时记录与图片仍保持一致，不会出现空记录
        _write_index(keep)
        for key in ('file', 'source_file'):
            if removed.get(key):
                _remove_quietly(os.path.join(presets_dir(), removed[key]))
    return removed
