# -*- coding: utf-8 -*-
"""PKG 操作：多线程搜索 / 应用修改 / 备份 / 还原 / 清理"""

import os
import gc
import json
import hashlib
import shutil
import struct
import tempfile
import threading

from PyQt5.QtCore import QThread, pyqtSignal

from .debug import debug_log
from . import color_comp
from .i18n import t
from .unity import (
    get_unitypy, PkgFile, parse_pkg_spans_bytes, replace_texture_in_bytes,
    write_repacked_file,
)
from .paths import find_container_dir, user_data_dir


# ===== PKG 内存检索线程 =====

class PkgSearchThread(QThread):
    progress = pyqtSignal(int, int, str)
    found = pyqtSignal(str, str, str, str, int)

    def __init__(self, pkg_files, asset_type, asset_name_pattern, max_workers=1):
        super().__init__()
        self.pkg_files = pkg_files
        self.asset_type = asset_type
        self.asset_name_pattern = asset_name_pattern
        self.max_workers = max(1, min(max_workers, 4))
        self._stopped = False
        self._user_stopped = False
        self._found_count = 0
        self._scanned_count = 0
        self._lock = None
        # run() 结束后写入，由内置 QThread.finished（线程真正退出后）读取，生命周期最安全
        self.result_summary = (0, 0, False)

    def stop(self, by_user=False):
        self._stopped = True
        if by_user:
            self._user_stopped = True

    @staticmethod
    def calc_workers(pkg_files):
        try:
            import psutil
            cpu_count = os.cpu_count() or 2
            avail_mem_gb = psutil.virtual_memory().available / (1024 ** 3)
            usable_mem_gb = max(avail_mem_gb - 2, 1)
            mem_workers = int(usable_mem_gb / 0.35)
            return max(1, min(cpu_count, mem_workers, 4))
        except ImportError:
            return min(os.cpu_count() or 2, 2)

    def _search_single_pkg(self, pkg_path):
        results = []
        try:
            fsize = os.path.getsize(pkg_path)
            if fsize > PkgFile.MAX_PKG_SIZE:
                return results
        except OSError:
            return results
        try:
            with open(pkg_path, 'rb') as f:
                pkg_data = f.read()
        except OSError:
            return results
        try:
            _, spans, _ = parse_pkg_spans_bytes(pkg_data)
            for entry_idx, (off, size) in enumerate(spans):
                if self._stopped:
                    break
                try:
                    entry_data = pkg_data[off:off + size]
                    env = get_unitypy().load(entry_data)
                    try:
                        for obj in env.objects:
                            if self._stopped:
                                break
                            class_name = obj.type.name if hasattr(obj.type, 'name') else str(obj.type)
                            if class_name != self.asset_type:
                                continue
                            try:
                                data = obj.read()
                                name = getattr(data, 'm_Name', '') or ''
                                if not name and hasattr(data, 'name'):
                                    name = data.name
                                if not name and hasattr(data, 'm_PathName'):
                                    name = data.m_PathName
                            except Exception as e:
                                if not self._stopped:
                                    debug_log(f"搜索时读取对象失败 path_id={obj.path_id}: {e}")
                                continue
                            if self.asset_name_pattern.lower() in name.lower():
                                results.append((pkg_path, class_name, name, str(obj.path_id), entry_idx + 1))
                            del data
                    finally:
                        del env
                except Exception as e:
                    debug_log(f"搜索PKG条目失败 entry={entry_idx + 1}: {e}")
                    continue
        finally:
            del pkg_data
        return results

    def run(self):
        debug_log(f"PkgSearchThread.run: 开始搜索, {len(self.pkg_files)}个PKG, {self.max_workers}线程")
        self._lock = threading.Lock()
        self._found_count = 0
        self._scanned_count = 0
        total = len(self.pkg_files)
        pkg_index = [0]
        index_lock = threading.Lock()

        def worker():
            local_done = 0
            while not self._stopped:
                with index_lock:
                    if pkg_index[0] >= total:
                        break
                    i = pkg_index[0]
                    pkg_index[0] += 1
                pkg_path = self.pkg_files[i]
                pkg_filename = os.path.basename(pkg_path)
                skip_reason = None
                try:
                    fsize = os.path.getsize(pkg_path)
                    if fsize > PkgFile.MAX_PKG_SIZE:
                        skip_reason = f"[跳过>1G] {pkg_filename}"
                except OSError:
                    skip_reason = f"[无法读取] {pkg_filename}"
                if skip_reason is not None:
                    with self._lock:
                        self._scanned_count += 1
                        cur = self._scanned_count
                    self.progress.emit(cur, total, skip_reason)
                    continue

                results = self._search_single_pkg(pkg_path)
                with self._lock:
                    self._scanned_count += 1
                    self._found_count += len(results)
                    cur_done = self._scanned_count
                for r in results:
                    if self._stopped and self._user_stopped:
                        break
                    self.found.emit(*r)
                del results
                local_done += 1
                if local_done % 8 == 0 and not self._stopped:
                    gc.collect()
                self.progress.emit(cur_done, total, pkg_filename)

        threads = []
        for _ in range(self.max_workers):
            t = threading.Thread(target=worker, daemon=True)
            t.start()
            threads.append(t)
        for t in threads:
            t.join()
        gc.collect()
        debug_log(f"PkgSearchThread.run: 结束 found={self._found_count}, scanned={self._scanned_count}, user_stopped={self._user_stopped}")
        self.result_summary = (self._found_count, self._scanned_count, self._user_stopped)


# ===== 文件原子写入与备份清单 =====

BAK_MANIFEST_NAME = 'bak_manifest.json'


def _load_bak_manifest(bak_dir):
    path = os.path.join(bak_dir, BAK_MANIFEST_NAME)
    try:
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception as e:
        debug_log(f"读取备份清单失败: {e}")
    return {}


def _save_bak_manifest(bak_dir, manifest):
    path = os.path.join(bak_dir, BAK_MANIFEST_NAME)
    tmp_path = path + '.tmp'
    try:
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except Exception as e:
        debug_log(f"写入备份清单失败: {e}")
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass


def _atomic_replace_with_fallback(tmp_path, target_path):
    """优先原子替换；若游戏以禁止重命名共享方式打开目标（PermissionError），回退直接写入。

    返回 'rename' 或 'direct'。失败时负责清理 tmp_path。
    """
    try:
        os.replace(tmp_path, target_path)
        return 'rename'
    except PermissionError:
        # 目标被占用且未共享 delete：只能原地写（调用方必须已有有效备份）
        try:
            with open(target_path, 'wb') as dst, open(tmp_path, 'rb') as src:
                shutil.copyfileobj(src, dst, length=4 * 1024 * 1024)
                dst.flush()
                os.fsync(dst.fileno())
            # 同步元数据（mtime），保证后续签名一致
            shutil.copystat(tmp_path, target_path)
            return 'direct'
        finally:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except OSError:
                pass
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise


def _make_temp_in_dir(target_dir, prefix='.pkg_write_'):
    fd, tmp_path = tempfile.mkstemp(prefix=prefix, suffix='.tmp', dir=target_dir)
    os.close(fd)
    return tmp_path


def _atomic_copy_file(src_path, dst_path):
    """把 src 复制到 dst（优先临时文件原子替换，保留源 mtime；目录锁定时回退直写）"""
    dst_dir = os.path.dirname(os.path.abspath(dst_path))
    tmp_path = _make_temp_in_dir(dst_dir, prefix='.pkg_restore_')
    try:
        shutil.copy2(src_path, tmp_path)
        _atomic_replace_with_fallback(tmp_path, dst_path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def _file_signature(path):
    """返回 (size, mtime) 签名，失败返回 None"""
    try:
        stat = os.stat(path)
        return (stat.st_size, stat.st_mtime)
    except OSError as e:
        debug_log(f"获取文件信息失败: {path}, {e}")
        return None


def _manifest_matches(record, sig):
    if sig is None:
        return False
    return (record.get('size'), record.get('mtime')) == sig


def _record_sig_kind(record, sig):
    if _manifest_matches({'size': record.get('orig_size'), 'mtime': record.get('orig_mtime')}, sig):
        return 'orig'
    if record.get('applied_size') is not None and _manifest_matches(
            {'size': record.get('applied_size'), 'mtime': record.get('applied_mtime')}, sig):
        return 'applied'
    return None


def _find_record_for_orig_path(manifest, orig_path):
    norm = os.path.normcase(os.path.abspath(orig_path))
    for bak_name, rec in manifest.items():
        rec_orig = rec.get('orig_path') if isinstance(rec, dict) else None
        if rec_orig and os.path.normcase(os.path.abspath(rec_orig)) == norm:
            return bak_name, rec
    return None, None


def _pick_bak_name(bak_dir, manifest, abs_orig):
    """为原始路径挑选不与其他路径冲突的备份文件名"""
    pkg_name = os.path.basename(abs_orig)
    stem, ext = os.path.splitext(pkg_name)
    base_bak_name = pkg_name
    suffix = 1
    while True:
        existing_path = os.path.join(bak_dir, base_bak_name)
        existing_rec = manifest.get(base_bak_name)
        owner = existing_rec.get('orig_path') if isinstance(existing_rec, dict) else None
        same_owner = owner and os.path.normcase(os.path.abspath(owner)) == os.path.normcase(abs_orig)
        if not os.path.exists(existing_path) or same_owner:
            return base_bak_name
        digest = hashlib.sha1(abs_orig.lower().encode('utf-8')).hexdigest()[:8]
        base_bak_name = f"{stem}.{digest}{ext}" if suffix == 1 else f"{stem}.{digest}_{suffix}{ext}"
        suffix += 1


def backup_pkg(pkg_path, bak_dir):
    """备份 PKG 文件（带新鲜度校验与原始绝对路径记录），成功返回备份文件路径，失败返回 None"""
    try:
        os.makedirs(bak_dir, exist_ok=True)
    except OSError as e:
        debug_log(f"创建备份目录失败: {bak_dir}, {e}")
        return None

    abs_orig = os.path.abspath(pkg_path)
    pkg_name = os.path.basename(abs_orig)
    sig = _file_signature(abs_orig)
    if sig is None:
        return None

    manifest = _load_bak_manifest(bak_dir)
    bak_name, record = _find_record_for_orig_path(manifest, abs_orig)
    existing_bak = os.path.join(bak_dir, bak_name) if bak_name else None

    if existing_bak and os.path.isfile(existing_bak) and record:
        kind = _record_sig_kind(record, sig)
        if kind in ('orig', 'applied'):
            debug_log(f"备份有效，跳过: {bak_name} ({kind})")
            return existing_bak
        # 备份与当前文件不一致（如游戏已更新）：必须用当前文件重新覆盖备份，
        # 否则后续还原会拿旧版本备份覆盖更新后的游戏文件
        debug_log(f"备份签名与当前文件不符，重新备份: {pkg_name}")
        bak_path = existing_bak
    else:
        bak_name = _pick_bak_name(bak_dir, manifest, abs_orig)
        bak_path = os.path.join(bak_dir, bak_name)

    tmp_path = _make_temp_in_dir(bak_dir, prefix='.bak_')
    try:
        shutil.copy2(abs_orig, tmp_path)
        os.replace(tmp_path, bak_path)
    except Exception as e:
        debug_log(f"备份写入失败: {pkg_name}, {e}")
        return None
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    bak_sig = _file_signature(bak_path)
    manifest[bak_name] = {
        'orig_path': abs_orig,
        'orig_size': bak_sig[0] if bak_sig else sig[0],
        'orig_mtime': bak_sig[1] if bak_sig else sig[1],
    }
    _save_bak_manifest(bak_dir, manifest)
    debug_log(f"备份: {abs_orig} -> {bak_name}")
    return bak_path


def record_applied_signature(pkg_path, bak_dir):
    """修改成功后记录文件签名，用于区分本程序改动与游戏更新"""
    sig = _file_signature(pkg_path)
    if sig is None:
        return
    manifest = _load_bak_manifest(bak_dir)
    abs_orig = os.path.abspath(pkg_path)
    bak_name, record = _find_record_for_orig_path(manifest, abs_orig)
    if bak_name and isinstance(record, dict):
        record['applied_size'] = sig[0]
        record['applied_mtime'] = sig[1]
        _save_bak_manifest(bak_dir, manifest)


# ===== 还原 / 清理 =====

def _restore_single(bak_dir, bak_name, record, config_path, game_path, force=False):
    """还原单个备份文件。

    Returns: (status, detail) 其中 status ∈ restored / skipped / failed
      - restored: 已恢复原始文件并删除该条备份
      - skipped:  目标文件已被外部改动或无法安全确认，未覆盖，备份保留
      - failed:   尝试还原但出错（或找不到目标/备份），备份保留
    """
    bak_path = os.path.join(bak_dir, bak_name)
    manifest = _load_bak_manifest(bak_dir)
    record = manifest.get(bak_name, record if isinstance(record, dict) else {}) or {}

    try:
        target_path = record.get('orig_path') or ''
        if not target_path or not os.path.isfile(target_path):
            fallback = _find_orig_path(bak_name, config_path, game_path)
            # 若 manifest 已记录原始路径但该路径不存在，不允许 fallback 把 A 的备份写进 B
            if record.get('orig_path'):
                return ('failed', t('bak_err_orig_missing').format(record.get('orig_path')))
            target_path = fallback or ''

        if not target_path:
            return ('failed', t('bak_err_pkg_missing'))

        if not os.path.isfile(bak_path):
            # 备份文件已不在，清理残留清单项
            if bak_name in manifest:
                manifest.pop(bak_name, None)
                _save_bak_manifest(bak_dir, manifest)
            return ('failed', t('bak_err_bak_missing'))

        if not force:
            sig = _file_signature(target_path)
            if sig is None:
                return ('failed', t('bak_err_state_unreadable'))
            kind = _record_sig_kind(record, sig) if record else None
            if record and kind is None:
                return ('skipped', t('bak_err_modified'))

        target_dir = os.path.dirname(os.path.abspath(target_path))
        tmp_path = _make_temp_in_dir(target_dir, prefix='.pkg_restore_')
        try:
            shutil.copy2(bak_path, tmp_path)
            _atomic_replace_with_fallback(tmp_path, target_path)
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

        # 校验恢复后的文件与备份签名一致
        restored_sig = _file_signature(target_path)
        bak_sig = _file_signature(bak_path)
        if not _manifest_matches({'size': bak_sig[0], 'mtime': bak_sig[1]}, restored_sig):
            return ('failed', t('bak_err_verify'))

        # 已恢复：移除该条备份与清单记录，防止之后二次覆盖游戏文件
        try:
            os.remove(bak_path)
        except OSError as e:
            debug_log(f"删除已还原备份失败: {bak_path}, {e}")
        manifest.pop(bak_name, None)
        _save_bak_manifest(bak_dir, manifest)
        return ('restored', target_path)
    except Exception as e:
        debug_log(f"还原异常 {bak_name}: {e}")
        return ('failed', f"{type(e).__name__}: {e}")


def _collect_bak_items(bak_dir):
    """返回 {bak_name: record} 覆盖 manifest 与磁盘残留文件（兼容旧版无清单备份）"""
    manifest = _load_bak_manifest(bak_dir)
    items = {}
    for bak_name, rec in manifest.items():
        if isinstance(rec, dict) and os.path.exists(os.path.join(bak_dir, bak_name)):
            items[bak_name] = rec
    try:
        for f in os.listdir(bak_dir):
            full = os.path.join(bak_dir, f)
            if f == BAK_MANIFEST_NAME or f.startswith('.') or not os.path.isfile(full):
                continue
            # 只把 .pkg 备份文件视为待还原项，忽略 manifest 临时文件等残留
            if not f.lower().endswith('.pkg'):
                continue
            items.setdefault(f, {})
    except OSError:
        pass
    return items


def _cleanup_empty_bak_dir(bak_dir):
    try:
        remaining = [
            f for f in os.listdir(bak_dir)
            if not (f == BAK_MANIFEST_NAME and os.path.getsize(os.path.join(bak_dir, f)) in (0, 2))
        ]
        if not remaining:
            mf = os.path.join(bak_dir, BAK_MANIFEST_NAME)
            if os.path.exists(mf):
                os.remove(mf)
            os.rmdir(bak_dir)
            return True
    except OSError as e:
        debug_log(f"清理备份目录检查失败: {e}")
    return False


def restore_backup(bak_dir, config_path, game_path, log_callback=None, force=False):
    """还原所有备份文件。

    Returns: dict {'restored': int, 'skipped': [(bak_name, reason)], 'failed': [(bak_name, reason)]}
    """
    def _log(msg):
        if log_callback:
            log_callback(msg)

    result = {'restored': 0, 'skipped': [], 'failed': []}
    if not os.path.isdir(bak_dir):
        debug_log("还原备份: 备份目录不存在")
        return result

    items = _collect_bak_items(bak_dir)
    if not items:
        _cleanup_empty_bak_dir(bak_dir)
        debug_log("还原备份: 没有备份文件")
        return result

    debug_log(f"还原备份: 找到 {len(items)} 个备份文件, force={force}")
    for bak_name in sorted(items):
        status, detail = _restore_single(
            bak_dir, bak_name, items[bak_name], config_path, game_path, force=force
        )
        if status == 'restored':
            result['restored'] += 1
            _log(f"[还原] {bak_name}")
        elif status == 'skipped':
            result['skipped'].append((bak_name, detail))
            _log(f"[跳过还原] {bak_name}: {detail}")
        else:
            result['failed'].append((bak_name, detail))
            _log(f"[还原失败] {bak_name}: {detail}")
    _cleanup_empty_bak_dir(bak_dir)
    debug_log(f"还原完成: 成功{result['restored']} 跳过{len(result['skipped'])} 失败{len(result['failed'])}")
    return result


def _find_orig_path(bak_name, config_path, game_path):
    """兼容旧版无 orig_path 记录的备份：尽量推断其原始路径"""
    try:
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            for key in ('card_result', 'avatar_result'):
                r = config.get(key) or {}
                if os.path.basename(r.get('pkg_path', '')) == bak_name and r.get('pkg_path'):
                    return r['pkg_path']
            target_pkg = config.get('target_pkg', {})
            if target_pkg.get('name') == bak_name and target_pkg.get('path'):
                return target_pkg['path']
    except Exception as e:
        debug_log(f"读取备份配置失败: {e}")

    try:
        if game_path:
            container_dir = find_container_dir(game_path)
            if container_dir:
                candidate = os.path.join(container_dir, bak_name)
                if os.path.isfile(candidate):
                    return candidate
    except Exception as e:
        debug_log(f"推断备份原始路径异常: {e}")
    return None


def cleanup_on_exit(bak_dir, cache_dir, config_path, game_path, log_callback=None):
    """退出时尽力还原仍处于本工具修改状态的备份。

    - 还原失败或目标已被外部修改时保留备份文件，绝不删除未还原成功的备份
    - 保留用户的裁剪缓存 cache_dir，方便恢复后重贴
    Returns: (restored_count, unresolved_list) unresolved 为 [(bak_name, status, reason)]
    """
    def _log(msg):
        if log_callback:
            log_callback(msg)

    debug_log("开始退出清理")
    unresolved = []
    restored_count = 0
    try:
        if os.path.isdir(bak_dir):
            items = _collect_bak_items(bak_dir)
            for bak_name in sorted(items):
                # 无清单旧记录也仅在签名可确认（或无冲突 orig_path）时处理；旧残留默认跳过避免盖新文件
                rec = items[bak_name]
                if not rec:
                    unresolved.append((bak_name, 'skipped', t('bak_err_legacy')))
                    _log(f"[保留备份] {bak_name} 为旧版残留备份，未自动覆盖")
                    continue
                status, detail = _restore_single(
                    bak_dir, bak_name, rec, config_path, game_path, force=False
                )
                if status == 'restored':
                    restored_count += 1
                    _log(f"[退出还原] {bak_name}")
                else:
                    unresolved.append((bak_name, status, detail))
                    _log(f"[保留备份] {bak_name}: {detail}")
            _cleanup_empty_bak_dir(bak_dir)
    except Exception as e:
        debug_log(f"退出清理备份流程异常: {e}")

    debug_log(f"退出清理完成: 已还原{restored_count}，未解决{len(unresolved)}")
    return restored_count, unresolved


# ===== meta.pkg 外部偏移索引同步 =====

# 实测开关：True 时在重打包后同步修正 meta.pkg 中唯一精确匹配记录的 offset/size；
# 若实测出现异常，改为 False 即可恢复旧版仅改 PKG 的行为（PKG 尾部总长仍会保持正确）。
SYNC_META_PKG_INDEX = True

def _pkg_id_from_filename(pkg_name):
    stem, _ = os.path.splitext(pkg_name)
    if stem.lower().startswith('m') and stem[1:].isdigit():
        return int(stem[1:])
    return None


def _build_meta_record_index(snapshot, align):
    """按 15 字节定长记录网格扫描 meta.pkg，建立 {(pkg_id, off, size): pkg_id字段位置} 索引。

    重复键位置记为 -1（视为不可唯一定位）。单次扫描替代逐条全文件 find，实测 342 条从 ~660ms 降到 ~170ms。
    """
    n = len(snapshot)
    count = (n - align) // 15
    if count <= 0:
        return {}
    buf = memoryview(snapshot)[align:align + count * 15]
    index = {}
    for k, rec in enumerate(struct.iter_unpack('<IBHII', buf)):
        _key, _flag, pid, off, size = rec
        key = (pid, off, size)
        if key in index:
            index[key] = -1
        else:
            index[key] = align + k * 15 + 5
    return index


def _sync_meta_pkg_offsets(meta_path, pkg_updates, bak_dir):
    """在 meta.pkg 中原地修正匹配到的 (pkg_id, offset, size) 记录的偏移与大小。

    记录格式 15 字节: [hash/key 4B][flag 1B][pkg_id <H 2B][offset <I 4B][size <I 4B]。
    仅当 (pkg_id, old_off, old_size) 在整个 meta.pkg 中**唯一精确命中**时才改写其 offset/size，
    文件总长度不变，不触碰任何其他结构。任何匹配缺失都跳过该条并记日志。
    """
    if not SYNC_META_PKG_INDEX or not pkg_updates or not os.path.isfile(meta_path):
        return
    try:
        with open(meta_path, 'rb') as f:
            mbytes = bytearray(f.read())
    except OSError as e:
        debug_log(f"读取 meta.pkg 失败（跳过索引同步）: {e}")
        return

    orig_snapshot = bytes(mbytes)
    patched = 0
    unmatched = 0
    record_index = None
    for pkg_id, old_spans, new_spans in pkg_updates:
        for (old_off, old_size), (new_off, new_size) in zip(old_spans, new_spans):
            if old_off == new_off and old_size == new_size:
                continue  # 未变化条目无需改写
            needle = struct.pack('<HII', pkg_id, old_off, old_size)
            pos = -1
            if record_index is None:
                first = orig_snapshot.find(needle)
                if first != -1 and first >= 5 and orig_snapshot.find(needle, first + 1) == -1:
                    align = (first - 5) % 15
                    record_index = _build_meta_record_index(orig_snapshot, align)
            if record_index is not None:
                pos = record_index.get((pkg_id, old_off, old_size), -1)
            if pos == -1:
                # 索引未命中时回退到全局唯一查找（兼容非标准对齐的 meta.pkg）
                p = orig_snapshot.find(needle)
                if p == -1 or orig_snapshot.find(needle, p + 1) != -1:
                    unmatched += 1
                    continue
                pos = p
            if orig_snapshot[pos:pos + 10] != needle:
                unmatched += 1
                continue
            # needle 结构 <HII：pos 处是 pkg_id(2B)，offset 在 pos+2，size 在 pos+6
            struct.pack_into('<I', mbytes, pos + 2, new_off)
            struct.pack_into('<I', mbytes, pos + 6, new_size)
            patched += 1

    debug_log(f"meta.pkg 索引同步: 更新 {patched} 条, 未匹配跳过 {unmatched} 条")
    if patched == 0 or bytes(mbytes) == orig_snapshot:
        return

    tmp_path = _make_temp_in_dir(os.path.dirname(meta_path), prefix='.meta_write_')
    try:
        with open(tmp_path, 'wb') as f:
            f.write(mbytes)
            f.flush()
            os.fsync(f.fileno())
        # meta.pkg 原地改写：游戏占用时尽量直写（meta 本身已有备份）
        try:
            os.replace(tmp_path, meta_path)
        except PermissionError:
            with open(meta_path, 'r+b') as mf:
                mf.seek(0)
                mf.write(mbytes)
                mf.flush()
                os.fsync(mf.fileno())
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        record_applied_signature(meta_path, bak_dir)
    except Exception as e:
        debug_log(f"写入 meta.pkg 失败（保持原索引不变）: {e}")
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


# ===== 应用修改 =====

def apply_changes(tasks, progress_callback=None, log_callback=None, bak_dir=None):
    """将裁剪后的图片应用到 PKG 文件（同包多任务合并重打包一次、原子写、失败回滚备份）"""
    def _log(msg):
        if log_callback:
            log_callback(msg)

    if not tasks:
        debug_log("应用修改: 没有可应用的任务")
        return False

    if progress_callback:
        progress_callback(5)

    if not bak_dir:
        bak_dir = os.path.join(user_data_dir(), 'bak')

    # 预检（在创建目录和任何磁盘写入之前）：同一贴图目标被重复分配时拒绝
    seen_targets = {}
    pkg_tasks = {}  # norm_key -> (实际路径, [任务...])，按规范化路径分组避免大小写/写法不同被当两个包
    for label, result, cache_path in tasks:
        if not os.path.isfile(cache_path):
            _log(f"[错误] 找不到已裁剪的图片文件: {cache_path}，请重新导入并确认裁剪")
            return False
        pkg_path = os.path.abspath(result['pkg_path'])
        norm_key = os.path.normcase(pkg_path)
        target_key = (norm_key, result.get('path_id'))
        if target_key in seen_targets:
            _log(f"[错误] 名片与头像被分配到了同一个资源 ({result.get('asset_name')})，请重新分配不同的资源")
            return False
        seen_targets[target_key] = label
        if norm_key not in pkg_tasks:
            pkg_tasks[norm_key] = (pkg_path, [])
        pkg_tasks[norm_key][1].append((label, result, cache_path))

    try:
        os.makedirs(bak_dir, exist_ok=True)
    except OSError as e:
        _log(f"[错误] 无法创建备份目录 {bak_dir}: {e}")
        _log("请将程序放到有写入权限的文件夹，或以管理员身份运行")
        return False

    debug_log(f"开始应用修改: {len(tasks)}个任务, {len(pkg_tasks)}个PKG, bak_dir={bak_dir}")

    # 本次涉及的备份文件列表（绝对原始路径，去重）
    touched_orig_paths = {}
    total_tasks = max(1, len(tasks))
    done_tasks = 0
    # 补偿开关在本次写包开始时固定，避免写入过程中用户切换勾选导致不同贴图处理不一致
    compensate_all = color_comp.is_enabled()
    debug_log(f"游戏内色彩补偿: {'开启' if compensate_all else '关闭'}")

    try:
        # 1. 先备份所有相关 PKG 与 meta.pkg；任何备份失败立即中止（绝不在无备份下改包）
        container_dirs = set()
        for _norm_key, (pkg_path, _task_list) in pkg_tasks.items():
            container_dirs.add(os.path.dirname(pkg_path))
            if backup_pkg(pkg_path, bak_dir) is None:
                raise RuntimeError(f"备份失败: {os.path.basename(pkg_path)}，已中止修改")
            touched_orig_paths[_norm_key] = pkg_path

        for cdir in sorted(container_dirs):
            meta_path = os.path.join(cdir, 'meta.pkg')
            if os.path.isfile(meta_path):
                if backup_pkg(meta_path, bak_dir) is None:
                    raise RuntimeError("备份 meta.pkg 失败，已中止修改")
                meta_norm = os.path.normcase(os.path.abspath(meta_path))
                touched_orig_paths[meta_norm] = os.path.abspath(meta_path)

        progress_callback(10) if progress_callback else None

        # 2. 逐包替换（每包合并其全部任务后只重组写盘一次）
        meta_plan = {}  # meta_path -> list of (pkg_id, old_spans, new_spans)
        for pkg_idx, (_norm_key, (pkg_path, pkg_task_list)) in enumerate(pkg_tasks.items()):
            debug_log(f"处理PKG [{pkg_idx + 1}/{len(pkg_tasks)}]: {os.path.basename(pkg_path)}")
            pkg = PkgFile()
            if pkg.parse(pkg_path) == 0:
                raise RuntimeError(f"PKG 解析不到任何条目: {pkg_path}")

            with open(pkg_path, 'rb') as f:
                all_data = f.read()
            mv = memoryview(all_data)
            old_spans = [(e.offset, e.size) for e in pkg.entries]
            new_sizes = {e.index: e.size for e in pkg.entries}
            replacements = {}

            # 校验任务目标
            for label, result, cache_path in pkg_task_list:
                entry_index = result.get('entry_index')
                if not isinstance(entry_index, int) or isinstance(entry_index, bool) \
                        or not (1 <= entry_index <= len(pkg.entries)):
                    raise RuntimeError(f"无效的条目编号 {entry_index}（共 {len(pkg.entries)} 条），请重新扫描查找资源")
                entry = pkg.entries[entry_index - 1]
                path_id_str = str(result.get('path_id', ''))
                if not path_id_str.lstrip('-').isdigit():
                    raise RuntimeError(f"无效的 path_id: {path_id_str}")
                path_id = int(path_id_str)

                entry_bytes = bytes(mv[entry.offset:entry.offset + entry.size])
                compensate = compensate_all
                debug_log(f"  替换{label}: asset={result.get('asset_name')}, entry={entry_index}, path_id={path_id}, compensate={compensate}")
                new_entry_data = replace_texture_in_bytes(
                    entry_bytes, path_id, cache_path, expected_name=result.get('asset_name'),
                    compensate=compensate,
                )
                if not new_entry_data.startswith(b'UnityFS'):
                    raise RuntimeError(f"条目 {entry_index} 重打包结果头无效")
                replacements[entry_index] = new_entry_data
                new_sizes[entry_index] = len(new_entry_data)
                done_tasks += 1
                pct = 10 + int(done_tasks / total_tasks * 75)
                if progress_callback:
                    progress_callback(min(pct, 85))
                _log(f"[替换] {label}: {result.get('asset_name')} <- {os.path.basename(cache_path)}")

            # 计算新偏移并流式写入同目录临时文件（重打包后条目总是从 24 字节头之后紧密排列）
            new_spans = []
            cur_off = PkgFile.HEADER_SIZE
            for e in pkg.entries:
                sz = new_sizes[e.index]
                new_spans.append((cur_off, sz))
                cur_off += sz

            tmp_pkg = _make_temp_in_dir(os.path.dirname(pkg_path), prefix='.pkg_build_')
            try:
                with open(tmp_pkg, 'wb') as out:
                    def chunk_iter(entries=pkg.entries, repl=replacements, data_view=mv):
                        for e in entries:
                            if e.index in repl:
                                yield repl[e.index]
                            else:
                                yield data_view[e.offset:e.offset + e.size]
                    write_repacked_file(out, pkg.header, pkg.footer, chunk_iter(), len(pkg.entries))
                    os.fsync(out.fileno())
                mode = _atomic_replace_with_fallback(tmp_pkg, pkg_path)
                debug_log(f"  PKG写入完成({mode}): {os.path.basename(pkg_path)}")
            finally:
                if os.path.exists(tmp_pkg):
                    try:
                        os.remove(tmp_pkg)
                    except OSError:
                        pass

            record_applied_signature(pkg_path, bak_dir)
            pkg_id = _pkg_id_from_filename(os.path.basename(pkg_path))
            if pkg_id is not None:
                cdir = os.path.dirname(pkg_path)
                meta_path = os.path.join(cdir, 'meta.pkg')
                meta_plan.setdefault(meta_path, []).append((pkg_id, old_spans, new_spans))
                debug_log(f"  新条目尺寸就绪，条目数={len(pkg.entries)}, 首偏移={old_spans[0][0]}")

            del mv, all_data, replacements, new_sizes
            gc.collect()

        # 3. 同步 meta.pkg 外部偏移/大小索引（失败仅记录，不影响已原子完成的 PKG）
        if progress_callback:
            progress_callback(92)
        for meta_path, updates in meta_plan.items():
            _sync_meta_pkg_offsets(meta_path, updates, bak_dir)

        if progress_callback:
            progress_callback(100)
        debug_log("应用修改完成")
        return True

    except Exception as e:
        import traceback
        debug_log(f"应用修改失败: {e}\n{traceback.format_exc()}")
        _log(f"[错误] 应用修改失败: {e}")
        if touched_orig_paths:
            _log("正在从备份还原已修改的文件，请勿关闭程序...")
            for orig_path in touched_orig_paths.values():
                manifest = _load_bak_manifest(bak_dir)
                bak_name, rec = _find_record_for_orig_path(manifest, orig_path)
                if not bak_name:
                    # 兼容清单异常时按文件名查找
                    cand = os.path.join(bak_dir, os.path.basename(orig_path))
                    if os.path.isfile(cand):
                        bak_name, rec = os.path.basename(orig_path), {}
                if bak_name:
                    # 清单异常时也把已知的原始路径带上，保证回滚能定位到目标
                    st, detail = _restore_single(
                        bak_dir, bak_name, rec or {'orig_path': orig_path}, '', '', force=True
                    )
                    if st == 'restored':
                        _log(f"[已回滚] {os.path.basename(orig_path)}")
                    else:
                        _log(f"[严重] 回滚失败: {orig_path} ({detail})，备份已保留在 {bak_dir}")
            _cleanup_empty_bak_dir(bak_dir)
        return False
