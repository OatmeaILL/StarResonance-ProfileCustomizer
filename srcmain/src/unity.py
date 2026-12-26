# -*- coding: utf-8 -*-
"""Unity 相关：UnityPy 兼容层 + PKG 容器解析 + 贴图替换"""

import importlib
import os
import struct

from .debug import debug_log

# ===== UnityPy 兼容层 =====
# UnityPy 改为首次使用时懒加载：它及其依赖导入会占用约 75MB 内存，
# 启动时不加载可显著降低空闲内存与启动耗时（调用方在启动搜索/写包前于主线程预热）。
# 仅在导入 UnityPy 及其懒加载子模块期间临时拦截 fmod.dll 加载失败，导入完成后立即恢复
# 全局 ctypes.CDLL，避免永久替换导致进程内其他模块拿到 _handle=None 的假 CDLL 实例。
import ctypes as _ctypes
import threading

_orig_CDLL = _ctypes.CDLL


class _FmodSafeCDLL(_orig_CDLL):
    """CDLL子类，仅在 fmod.dll 实际加载失败时静默跳过"""
    def __init__(self, name, *args, **kwargs):
        try:
            super().__init__(name, *args, **kwargs)
        except OSError:
            if name and isinstance(name, str) and 'fmod' in name.lower():
                self._name = name
                self._handle = None
                return
            raise


_UnityPy = None
_unitypy_lock = threading.Lock()


def get_unitypy():
    """懒加载 UnityPy（首次调用时加载，之后复用）；线程安全"""
    global _UnityPy
    if _UnityPy is None:
        with _unitypy_lock:
            if _UnityPy is None:
                _ctypes.CDLL = _FmodSafeCDLL
                try:
                    import UnityPy as _up  # noqa: E402
                    # UnityPy.export 在 set_image/get_image 时才懒加载，其导入链
                    # AudioClipConverter -> fmod_toolkit -> pyfmodex 会在导入期加载 fmod.dll；
                    # 必须在拦截窗口内提前导入，否则冻结版写包时才触发并报 texture_save_failed。
                    try:
                        importlib.import_module('UnityPy.export')
                    except Exception as e:
                        debug_log(f"UnityPy.export 预导入失败: {e}")
                finally:
                    _ctypes.CDLL = _orig_CDLL
                _UnityPy = _up
    return _UnityPy


def preload_unitypy():
    """在主线程预热 UnityPy（失败仅记录日志，不抛出）；返回是否成功"""
    import time
    t0 = time.time()
    try:
        get_unitypy()
    except Exception as e:
        debug_log(f"UnityPy 预热失败: {e}")
        return False
    debug_log(f"UnityPy 预热完成（耗时 {time.time() - t0:.2f}s）")
    return True


# ===== PKG 容器文件解析与重打包 =====

FS_MAGIC = b'UnityFS\x00'
# UnityFS 头：8B 签名 + 4B format(大端) + version_player\0 + version_engine\0 + 8B bundle_size(大端)
FS_MIN_HEADER = 38


def _read_fs_size_at(data, pos):
    """读取 pos 处 UnityFS 头声明的 bundle_size，并定位其字节偏移。

    变长字符串 version_player / version_engine 长度随引擎版本变化，不能写死 pos+30；
    解析失败时返回 None。
    """
    if pos < 0 or pos + FS_MIN_HEADER > len(data) or data[pos:pos + 8] != FS_MAGIC:
        return None
    # 跳过 signature(8) + format(4)，再找两个 NUL 结尾的版本字符串
    p = pos + 12
    end = data.find(b'\x00', p, pos + 64)
    if end == -1:
        return None
    p = end + 1
    end = data.find(b'\x00', p, pos + 64)
    if end == -1:
        return None
    size_off = end + 1
    if size_off + 8 > len(data):
        return None
    fs_size = struct.unpack('>Q', data[size_off:size_off + 8])[0]
    return size_off, fs_size


def _spans_from_scan(data):
    """回退方案：扫描过滤后的 UnityFS\\x00 位置（供内存切片或非常规包使用）"""
    positions = []
    idx = 0
    while True:
        pos = data.find(FS_MAGIC, idx)
        if pos == -1:
            break
        positions.append(pos)
        idx = pos + 8

    valid = []
    total_len = len(data)
    for pos in positions:
        info = _read_fs_size_at(data, pos)
        if info is None:
            continue
        _, fs_size = info
        if fs_size <= 0 or pos + fs_size > total_len:
            continue
        valid.append((pos, fs_size))
    return valid


def parse_pkg_spans_bytes(data):
    """从完整 PKG 字节中解析 (header, [(offset, size), ...], footer)。

    优先按 header[20:24] 声明的条目数顺序跳转 fs_size，避免文件内部出现伪 UnityFS 字节
    导致条目被拦腰误切；顺序校验不通过时回退到魔数扫描。
    """
    total_len = len(data)
    header = data[:PkgFile.HEADER_SIZE]
    expected = struct.unpack('<I', header[20:24])[0] if len(header) >= 24 else 0

    spans = []
    pos = PkgFile.HEADER_SIZE
    seq_ok = expected > 0
    for _ in range(expected if seq_ok else 0):
        info = _read_fs_size_at(data, pos)
        if info is None:
            seq_ok = False
            break
        _, fs_size = info
        # 条目必须完整落在文件内，且至少给尾部 FOOTER_SIZE 留出空间
        if fs_size <= 0 or pos + fs_size > total_len - PkgFile.FOOTER_SIZE:
            seq_ok = False
            break
        spans.append((pos, fs_size))
        pos += fs_size

    if seq_ok and pos == total_len - PkgFile.FOOTER_SIZE:
        footer = data[pos:pos + PkgFile.FOOTER_SIZE]
        return header, spans, footer

    valid = _spans_from_scan(data)
    entries = []
    for j, (off, fs_size) in enumerate(valid):
        if j + 1 < len(valid):
            # 与旧版行为一致：若条目紧密相连则与下一条起点一致
            next_off = valid[j + 1][0]
            size = next_off - off if 0 < next_off - off - fs_size < 4096 else fs_size
        else:
            size = min(fs_size, max(0, total_len - PkgFile.FOOTER_SIZE - off))
        if size > 0:
            entries.append((off, size))
    last_end = entries[-1][0] + entries[-1][1] if entries else PkgFile.HEADER_SIZE
    footer_start = min(max(last_end, 0), max(0, total_len - PkgFile.FOOTER_SIZE))
    footer = data[footer_start:footer_start + PkgFile.FOOTER_SIZE]
    if len(footer) < PkgFile.FOOTER_SIZE:
        footer = footer.ljust(PkgFile.FOOTER_SIZE, b'\x00')
    if expected and len(entries) != expected:
        debug_log(f"PKG条目数与头部不一致: 扫描={len(entries)}, header_count={expected}")
    return header, entries, footer


def read_pkg_layout(filepath):
    """只读 PKG 头部与各条目头解析布局，不把整包读入内存。

    Returns: (header: bytes, spans: list[(offset, size)], footer: bytes, file_size: int)
    """
    file_size = os.path.getsize(filepath)
    with open(filepath, 'rb') as f:
        header = f.read(PkgFile.HEADER_SIZE)
        expected = struct.unpack('<I', header[20:24])[0] if len(header) >= 24 else 0
        spans = []
        pos = PkgFile.HEADER_SIZE
        seq_ok = expected > 0
        for _ in range(expected if seq_ok else 0):
            f.seek(pos)
            chunk = f.read(64)
            if len(chunk) < FS_MIN_HEADER or chunk[:8] != FS_MAGIC:
                seq_ok = False
                break
            info = _read_fs_size_at(chunk, 0)
            if info is None:
                seq_ok = False
                break
            size_off, fs_size = info
            if fs_size <= 0 or pos + fs_size > file_size - PkgFile.FOOTER_SIZE:
                seq_ok = False
                break
            spans.append((pos, fs_size))
            pos += fs_size

        if seq_ok and pos == file_size - PkgFile.FOOTER_SIZE:
            f.seek(pos)
            footer = f.read(PkgFile.FOOTER_SIZE)
            return header, spans, footer, file_size

    # 回退：全量扫描一次（仅非常规文件触发）
    debug_log(f"顺序解析未通过，回退魔数扫描: {filepath}")
    with open(filepath, 'rb') as f:
        data = f.read()
    hdr, entries, footer = parse_pkg_spans_bytes(data)
    return hdr, entries, footer, file_size


class PkgEntry:
    def __init__(self, index, offset, size):
        self.index = index
        self.offset = offset
        self.size = size


class PkgFile:
    HEADER_SIZE = 24
    FOOTER_SIZE = 8
    MAX_PKG_SIZE = 1 * 1024 * 1024 * 1024
    EXCLUDED_PKGS = {'meta.pkg'}

    def __init__(self):
        self.filepath = None
        self.header = None
        self.footer = None
        self.file_size = 0
        self.entries = []

    def parse(self, filepath):
        self.filepath = filepath
        debug_log(f"PkgFile.parse: {filepath}")
        header, spans, footer, file_size = read_pkg_layout(filepath)
        self.header = header
        self.footer = footer
        self.file_size = file_size
        self.entries = [PkgEntry(i + 1, off, size) for i, (off, size) in enumerate(spans)]
        return len(self.entries)

    def extract_single(self, entry_index, output_path):
        debug_log(f"PkgFile.extract_single: entry={entry_index}, output={output_path}")
        if not isinstance(entry_index, int) or not (0 <= entry_index < len(self.entries)):
            raise IndexError(f"无效的条目序号: {entry_index} (共 {len(self.entries)} 条)")
        entry = self.entries[entry_index]
        with open(self.filepath, 'rb') as f:
            f.seek(entry.offset)
            data = f.read(entry.size)
        with open(output_path, 'wb') as f:
            f.write(data)

    @staticmethod
    def build_footer_with_length(footer, total_length):
        """PKG 末尾 8 字节为文件总长度（小端 u64），重打包后同步更新"""
        if len(footer) == PkgFile.FOOTER_SIZE:
            return struct.pack('<Q', total_length)
        return footer

    @staticmethod
    def repack_from_data(header, footer, file_data_list):
        """内存重打包（保留兼容接口；写盘请优先用流式 write_repacked_file）"""
        import io
        header_out = header[:20] + struct.pack('<I', len(file_data_list)) + header[24:]
        total_len = len(header_out) + sum(len(d) for d in file_data_list) + len(footer)
        footer_out = PkgFile.build_footer_with_length(footer, total_len)
        buf = io.BytesIO()
        buf.write(header_out)
        for d in file_data_list:
            buf.write(d)
        buf.write(footer_out)
        return buf.getvalue()


def write_repacked_file(out_stream, header, footer, data_chunks, entry_count):
    """流式重打包到可写文件对象，并在尾部写入新的文件总长度。"""
    header_out = header[:20] + struct.pack('<I', entry_count) + header[24:]
    out_stream.write(header_out)
    for chunk in data_chunks:
        out_stream.write(chunk)
    end_pos = out_stream.tell()
    if len(footer) == PkgFile.FOOTER_SIZE:
        # 尾部 <Q 记录包含自身 8 字节在内的整个 PKG 文件长度
        out_stream.write(struct.pack('<Q', end_pos + PkgFile.FOOTER_SIZE))
    else:
        out_stream.write(footer)
    out_stream.flush()


# ===== Unity3D 资源编辑 =====

def replace_texture_in_bytes(entry_bytes, path_id, image_path, expected_name=None, compensate=False):
    """在内存中替换单个 bundle 条目内的指定 Texture2D，返回重打包后的条目字节。

    - 校验目标对象的 m_Name 与搜索时一致，防止索引错位后写进同名 path_id 的错误对象
    - 使用 packer='original' 保留原 LZ4HC 压缩标志，避免默认无压缩保存导致条目体积暴涨
    - compensate=True 时在写入前对图片做游戏内色彩预补偿（见 color_comp.py）
    """
    env = get_unitypy().load(entry_bytes)
    target = None
    for obj in env.objects:
        if obj.path_id == path_id:
            target = obj
            break
    if target is None:
        raise RuntimeError(f"未找到目标对象 path_id={path_id}")
    if target.type.name != 'Texture2D':
        raise RuntimeError(f"目标对象类型不是 Texture2D: {target.type.name}")

    data = target.read()
    if expected_name is not None:
        actual_name = getattr(data, 'm_Name', '') or ''
        if actual_name != expected_name:
            raise RuntimeError(
                f"目标资源名校验不一致（期望 {expected_name}，实际 {actual_name}），已中止以防写错贴图"
            )
    img = image_path
    if compensate:
        try:
            from PIL import Image
            from . import color_comp
            with Image.open(image_path) as im:
                im.load()
                img = color_comp.apply_to_image(im)
            debug_log(f"游戏内色彩补偿已应用: {os.path.basename(str(image_path))} ({img.width}x{img.height})")
        except Exception as e:
            # 补偿失败不应阻断写包，回退原图并记录原因
            debug_log(f"游戏内色彩补偿失败，回退原图写入: {e}")
            img = image_path
    data.set_image(img)
    data.save()

    try:
        saved = env.file.save(packer='original')
    except Exception as e:
        debug_log(f"packer='original' 保存失败，回退 lz4: {e}")
        saved = env.file.save(packer='lz4')
    return saved


class Unity3DEditor:
    def __init__(self, filepath):
        self.filepath = filepath
        self.env = None
        self.assets = []
        self.modified = False

    def load(self, collect_assets=True):
        debug_log(f"Unity3DEditor.load: {self.filepath}")
        self.env = get_unitypy().load(self.filepath)
        self.assets = []
        container_map = {}
        for obj in self.env.objects:
            if obj.type.name == 'AssetBundle':
                try:
                    data = obj.read()
                    for item in data.m_Container:
                        if isinstance(item, (list, tuple)) and len(item) == 2:
                            container_path = item[0]
                            asset_info = item[1]
                            if hasattr(asset_info, 'asset') and hasattr(asset_info.asset, 'm_PathID'):
                                container_map[asset_info.asset.m_PathID] = container_path
                except Exception as e:
                    debug_log(f"读取 AssetBundle container 失败: {e}")
        if not collect_assets:
            return self.assets
        for obj in self.env.objects:
            class_name = obj.type.name if hasattr(obj.type, 'name') else str(obj.type)
            name = ''
            container = ''
            try:
                data = obj.read()
                name = getattr(data, 'm_Name', '') or ''
                if not name and hasattr(data, 'name'):
                    name = data.name
                if not name and hasattr(data, 'm_PathName'):
                    name = data.m_PathName
                container = container_map.get(obj.path_id, '')
            except Exception:
                try:
                    tree = obj.read_typetree()
                    if isinstance(tree, dict):
                        name = tree.get('m_Name', '') or ''
                    elif hasattr(tree, 'm_Name'):
                        name = tree.m_Name or ''
                except Exception as e:
                    debug_log(f"read_typetree 也失败 path_id={obj.path_id}: {e}")
            if not name:
                name = f"{class_name}_{obj.path_id}"
            self.assets.append({
                'path_id': obj.path_id,
                'class_id': obj.type_id,
                'class_name': class_name,
                'container': container,
                'name': name,
            })
        return self.assets

    def get_object(self, path_id):
        for obj in self.env.objects:
            if obj.path_id == path_id:
                return obj
        return None

    def import_texture(self, path_id, input_path):
        debug_log(f"Unity3DEditor.import_texture: path_id={path_id}, input={input_path}")
        obj = self.get_object(path_id)
        if obj is None:
            raise RuntimeError("未找到对象")
        data = obj.read()
        data.set_image(input_path)
        data.save()
        self.modified = True

    def save(self, output_path=None):
        if output_path is None:
            output_path = self.filepath
        debug_log(f"Unity3DEditor.save: {output_path}")
        with open(output_path, 'wb') as f:
            try:
                f.write(self.env.file.save(packer='original'))
            except Exception:
                f.write(self.env.file.save(packer='lz4'))
        self.modified = False
