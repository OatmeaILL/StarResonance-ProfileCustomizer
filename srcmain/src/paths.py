# -*- coding: utf-8 -*-
"""资源路径与数据目录工具，兼容开发环境与 PyInstaller 打包

数据布局（Windows 10/11）：
- 持久化数据：%LOCALAPPDATA%\\SRProfileCustomizer
  config.json / .eula_accepted / bak（游戏文件备份）/ logs（调试日志）
- 可丢弃缓存：%TEMP%\\SRProfileCustomizer
  裁剪后的临时图片，随系统清理，丢失后重新导入即可
- 程序资源：打包后位于 PyInstaller 的 _MEIPASS，开发环境位于项目目录
"""

import json
import os
import shutil
import sys
import tempfile

APP_FOLDER_NAME = 'SRProfileCustomizer'
_MIGRATION_MARKER = '.migrated_from_program_dir'


def program_dir():
    """程序自身所在目录（只读资源与重启时的工作目录），不用于存放用户数据"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resource_path(relative_path):
    """获取资源文件的绝对路径，兼容开发环境和PyInstaller打包"""
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = program_dir()
    return os.path.join(base_path, relative_path)


def _local_appdata():
    base = os.environ.get('LOCALAPPDATA')
    if not base:
        base = os.path.join(os.path.expanduser('~'), 'AppData', 'Local')
    return base


def user_data_dir():
    """持久化用户数据目录：%LOCALAPPDATA%\\SRProfileCustomizer"""
    path = os.path.join(_local_appdata(), APP_FOLDER_NAME)
    try:
        os.makedirs(path, exist_ok=True)
        return path
    except OSError:
        # 用户目录不可用时回退到程序目录，保证功能不中断
        return program_dir()


def cache_dir():
    """可丢弃缓存目录：%TEMP%\\SRProfileCustomizer"""
    path = os.path.join(tempfile.gettempdir(), APP_FOLDER_NAME)
    try:
        os.makedirs(path, exist_ok=True)
        return path
    except OSError:
        return os.path.join(user_data_dir(), 'cache')


def _is_valid_config(path):
    """校验配置文件是否为可解析的 JSON

    用 utf-8-sig 读取，兼容用户用记事本编辑后带 BOM 的配置；
    只判断语法是否完整，避免把正在写入的半截文件当成有效配置搬走。
    """
    try:
        with open(path, 'r', encoding='utf-8-sig') as f:
            json.load(f)
        return True
    except (OSError, ValueError):
        return False


def _write_migration_marker(target):
    try:
        with open(os.path.join(target, _MIGRATION_MARKER), 'w', encoding='utf-8') as f:
            f.write('migrated from program dir')
    except OSError:
        # 标记写不进去只会导致下次重复执行，而重复执行是幂等的
        pass


def migrate_legacy_data():
    """把旧版本写在程序目录的用户数据静默迁移到 %LOCALAPPDATA%

    返回 {'migrated': [...], 'failed': [...]}。
    - 全部成功才写入标记，失败项在下次启动重试，避免配置/备份永久停在旧位置
    - 备份目录先复制到临时目录再改名，中途失败不会留下残缺备份被误认为完整
    """
    empty = {'migrated': [], 'failed': []}
    target = user_data_dir()
    legacy = program_dir()
    if os.path.normcase(os.path.abspath(target)) == os.path.normcase(os.path.abspath(legacy)):
        return empty
    if os.path.exists(os.path.join(target, _MIGRATION_MARKER)):
        return empty

    result = {'migrated': [], 'failed': []}

    for name in ('config.json', '.eula_accepted'):
        src = os.path.join(legacy, name)
        dst = os.path.join(target, name)
        if os.path.isfile(src) and not os.path.exists(dst):
            try:
                shutil.copy2(src, dst)
                # 源文件可能正被写入或已损坏：不把坏配置带进新位置，留待下次重试
                if name.endswith('.json') and not _is_valid_config(dst):
                    os.remove(dst)
                    result['failed'].append(name)
                    continue
                result['migrated'].append(name)
            except OSError:
                result['failed'].append(name)

    # 备份直接关系到游戏文件能否还原：先完整复制到临时目录，改名成功后才删源
    legacy_bak = os.path.join(legacy, 'bak')
    target_bak = os.path.join(target, 'bak')
    if os.path.isdir(legacy_bak) and not os.path.exists(target_bak):
        staging = f'{target_bak}.migrating.{os.getpid()}'
        try:
            shutil.rmtree(staging, ignore_errors=True)
            shutil.copytree(legacy_bak, staging)
            os.rename(staging, target_bak)
            result['migrated'].append('bak')
            shutil.rmtree(legacy_bak, ignore_errors=True)
        except OSError:
            result['failed'].append('bak')
            shutil.rmtree(staging, ignore_errors=True)

    if not result['failed']:
        _write_migration_marker(target)
    return result


def _safe_listdir(path):
    try:
        if path and os.path.isdir(path):
            return os.listdir(path)
    except OSError:
        pass
    return []


def _find_data_dir_container(base):
    """在目录的 *_Data/StreamingAssets/container 下查找"""
    for item in sorted(_safe_listdir(base)):
        if not item.lower().endswith('_data'):
            continue
        sa_c = os.path.join(base, item, 'StreamingAssets', 'container')
        if os.path.isdir(sa_c):
            return sa_c
    return None


def find_container_dir(path):
    """根据游戏目录推断 container 目录；路径无效、不存在或无权限时返回 None（不抛异常）"""
    if not path:
        return None
    try:
        path = os.path.normpath(path)
        if not os.path.isdir(path):
            return None
    except OSError:
        return None

    if os.path.basename(path).lower() == 'container':
        return path
    container_sub = os.path.join(path, 'container')
    if os.path.isdir(container_sub):
        return container_sub
    sa_container = os.path.join(path, 'Star_Data', 'StreamingAssets', 'container')
    if os.path.isdir(sa_container):
        return sa_container

    found = _find_data_dir_container(path)
    if found:
        return found

    parent = os.path.dirname(path)
    if parent and os.path.normcase(parent) != os.path.normcase(path):
        return _find_data_dir_container(parent)
    return None
