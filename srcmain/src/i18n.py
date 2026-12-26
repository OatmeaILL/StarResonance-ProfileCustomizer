# -*- coding: utf-8 -*-
"""国际化模块：语言管理 + 三语翻译字典（zh/en/ja）

使用方式：
    from .i18n import t, set_language, get_language, get_card_steps, get_avatar_steps
    label.setText(t('btn_select_dir'))
"""

import json
import os

SUPPORTED_LANGUAGES = ['zh', 'en', 'ja']
DEFAULT_LANGUAGE = 'zh'

_current_lang = DEFAULT_LANGUAGE


def set_language(lang):
    global _current_lang
    if lang in SUPPORTED_LANGUAGES:
        _current_lang = lang


def get_language():
    return _current_lang


def t(key):
    texts = _TRANSLATIONS.get(_current_lang, _TRANSLATIONS[DEFAULT_LANGUAGE])
    return texts.get(key, _TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key))


def load_language_from_config(config_path):
    global _current_lang
    try:
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            lang = cfg.get('language', '')
            if lang in SUPPORTED_LANGUAGES:
                _current_lang = lang
    except Exception:
        pass


def get_card_steps():
    return _CARD_STEPS.get(_current_lang, _CARD_STEPS[DEFAULT_LANGUAGE])


def get_avatar_steps():
    return _AVATAR_STEPS.get(_current_lang, _AVATAR_STEPS[DEFAULT_LANGUAGE])


def get_eula_html(version):
    template = _EULA_TEMPLATES.get(_current_lang, _EULA_TEMPLATES[DEFAULT_LANGUAGE])
    return template.format(version=version)


def get_tutorial_html():
    return _TUTORIAL_HTML.get(_current_lang, _TUTORIAL_HTML[DEFAULT_LANGUAGE])


def get_faq_html():
    return _FAQ_HTML.get(_current_lang, _FAQ_HTML[DEFAULT_LANGUAGE])


def get_about_html():
    return _ABOUT_HTML.get(_current_lang, _ABOUT_HTML[DEFAULT_LANGUAGE])


# ============================================================
# 翻译文本字典
# ============================================================

_TRANSLATIONS = {
    # ==================== 中文 ====================
    'zh': {
        # 通用
        'ok': '确定',
        'cancel': '取消',
        'yes': '是',
        'no': '否',
        'close': '关闭',
        'win_minimize': '最小化',
        'win_maximize': '最大化',
        'win_restore': '向下还原',
        'win_close': '关闭',
        'tip': '提示',
        'warning': '警告',
        'error': '错误',
        'info': '信息',
        'preview': '预览',

        # app.py - EULA
        'eula_title': '用户协议',
        'eula_agree': '同意',
        'eula_disagree': '不同意',

        # app.py - 语言选择
        'lang_select_title': '选择语言 / Select Language / 言語を選択',
        'lang_select_prompt': '选择语言 / Select Language / 言語を選択：',
        'lang_zh': '简体中文',
        'lang_en': 'English',
        'lang_ja': '日本語',

        # 主窗口标题
        'app_title_prefix': '麦麦子名片头像修改工具 v',
        'app_title_debug': ' [debug mode]',

        # 顶栏按钮
        'game_dir_label': '游戏安装目录:',
        'btn_select_dir': '选择目录',
        'btn_restore': '还原',
        'btn_tutorial': '教程',
        'btn_faq': '常见问题',
        'btn_settings': '设置',
        'placeholder_game_path': '首次使用请选择游戏安装目录...',

        # 状态栏
        'status_ready': '就绪',
        'status_loaded_config': '已加载配置: {}',
        'status_scanned': '已扫描 {} 个数据包',
        'status_searching': '正在查找资源...',
        'status_searching_progress': '查找中 {}/{}: {}',
        'status_full_searching': '正在全量查找资源...',
        'status_search_done': '查找完成 | 扫描 {} 数据包 | 找到 {} 个有效匹配',
        'status_applying': '正在应用修改...',
        'status_applied': '修改已应用到游戏文件',
        'status_apply_failed': '应用修改失败',
        'status_restored': '已还原 {} 个文件',

        # Tab 标题
        'tab_search': '查找资源',
        'tab_edit': '编辑图片',
        'tab_apply': '更换操作',

        # 查找 Tab
        'group_search_mode': '查找方式',
        'radio_quick': '快速查找',
        'radio_full': '完整查找',
        'label_quick_n': '  找到几个数据包后停止:',
        'btn_scan': '扫描数据包',
        'btn_search': '开始查找',
        'btn_stop': '停止查找',
        'col_pkg': '数据包',
        'col_type': '类型',
        'col_name': '名称',
        'col_usage': '用途',
        'btn_assign_card': ' 设为名片',
        'btn_assign_avatar': ' 设为头像',
        'assigned_label': '名片: {} | 头像: {}',
        'not_selected': '未选择',

        # 编辑 Tab
        'btn_import_card': ' 选择名片',
        'btn_import_card_tip': '选择要使用的名片图片',
        'btn_import_avatar': ' 选择头像',
        'btn_import_avatar_tip': '选择要使用的头像图片',
        'btn_reset_pos': ' 复位图片',
        'btn_reset_img': ' 重置图片',
        'edit_color_comp_hint': '对齐游戏内色调',
        'edit_color_comp_tip': '勾选后写包前会对图片做反向色彩补偿（含 Bloom 反演），抵消游戏内后处理导致的偏色、暗部抬亮与高光压缩；取消勾选则写入原图，便于对比',
        'btn_ingame_preview': '效果预览',
        'btn_ingame_preview_tip': '离线预览裁剪图写入游戏后的效果，不消耗拍照道具',
        'ingame_title': '游戏内效果预览',
        'ingame_mode': '目标：{}（{}x{}）',
        'ingame_target': '目标：',
        'ingame_mode_tip': '切换要预览的类型（名片/头像），使用当前裁剪图或已保存的缓存图',
        'ingame_no_source_for_mode': '还没有{}的裁剪图片，请先在主界面选择并确认裁剪',
        'ingame_chk_comp': '启用游戏内补偿（含 Bloom 反演）',
        'ingame_chk_bloom': '启用 Bloom 模型',
        'ingame_bloom_scale': 'Bloom 强度：',
        'ingame_bloom_scale_tip': '1.0 为校准值；调小暗部更暗，调大暗部更亮',
        'ingame_limit': '高光上限：',
        'ingame_limit_tip': '源图高光超过该值时按比例压到该值（保色相）；255 表示不处理',
        'ingame_panel_src': '① 处理后源图',
        'ingame_panel_written': '② 写入贴图（预补偿）',
        'ingame_panel_sim': '③ 预测游戏内效果',
        'ingame_stats': '{}x{} | 均值 {} | 最大 {}',
        'ingame_summary': '预测输出 vs 源图：均值差 {} | MAE {} | RMSE {}',
        'ingame_note': '游戏输出上限约 R231/G224/B223，纯白会被压到约 222 中性灰；预览为离线模型预测，建议进游戏先看预览再提交，避免浪费道具。',
        'ingame_save_sim': '保存预测图',
        'ingame_save_written': '保存写入贴图',
        'ingame_save_title_sim': '保存预测图',
        'ingame_save_title_written': '保存写入贴图',
        'ingame_saved': '已保存：{}',
        'ingame_no_image': '请先选择图片并裁剪（或先确认一次裁剪），再预览游戏内效果',
        'ingame_computing': '计算中…',
        'preset_label': '预设:',
        'preset_load': '载入预设',
        'preset_save': '保存为预设',
        'preset_delete': '删除预设',
        'preset_none': '（暂无预设）',
        'preset_placeholder': '（不选择预设）',
        'preset_item_format': '[{}] {}',
        'preset_combo_tip': '在下拉框中选中预设后会立即载入并写入对应类型缓存（也可点“载入预设”重新载入）。\n展开预设列表时，鼠标指向某个预设可在右下角预览效果。\n预设保存位置：{}',
        'crop_keyboard_tip': '拖动蓝框选择截取位置；方向键微调 1 像素，Shift+方向键移动 10 像素；滚轮缩放',
        'preset_save_tip': '把当前编辑的图片（含裁剪与调色）保存为预设，方便以后一键切换',
        'preset_load_tip': '重新载入所选预设到编辑器，并写入对应类型的缓存',
        'preset_delete_tip': '删除所选预设（不会影响已写入的缓存）',
        'preset_name_title': '保存预设',
        'preset_name_label': '预设名称：',
        'preset_name_empty': '预设名称不能为空',
        'preset_overwrite_confirm': '已存在同名预设「{}」，是否覆盖？',
        'preset_saved': '已保存预设：{}',
        'preset_loaded': '已载入预设：{}（可继续调整后重新确认裁剪）',
        'preset_delete_confirm': '确定删除预设「{}」吗？',
        'preset_deleted': '已删除预设：{}',
        'preset_no_image': '没有可保存的图片，请先选择图片并裁剪',
        'preset_no_selection': '请先在下拉列表中选择一个预设',
        'preset_save_failed': '保存预设失败：{}',
        'preset_load_failed': '载入预设失败：{}',
        'preset_delete_failed': '删除预设失败：{}',
        'btn_next_step': ' 下一步',
        'btn_crop_ok': ' 确认裁剪',
        'tip_must_enter_guild': "<span style='color:#C42B1C; font-weight:bold;'>注意：务必先进入协会，再进行下一步。</span>",
        'edit_type_none': '当前: 无',
        'edit_type_card': '当前: 名片 ({}x{})',
        'edit_type_avatar': '当前: 头像 ({}x{}, 1:1)',
        'label_brightness': '亮度:',
        'label_contrast': '对比度:',
        'label_saturation': '饱和度:',
        'label_temperature': '色温:',
        'label_zoom': '缩放:',
        'tooltip_reset_default': '重置为默认值',
        'tooltip_click_preview': '点击预览',
        'thumb_label': '预览',

        # 更换 Tab
        'game_status_not_detected': '游戏状态: 未检测到游戏',
        'game_status_connected': '游戏状态: 已连接 ({})',
        'game_status_running_no_window': '游戏状态: 游戏进程运行中 (未找到游戏窗口)',
        'btn_capture_window': '手动捕获游戏窗口',
        'tooltip_capture': '若检测不到游戏或点击游戏窗口无反应，请以管理员权限运行本程序',
        'capture_prompt': '请点击游戏窗口... (ESC取消)',
        'btn_start_card': ' 开始更换名片',
        'btn_start_avatar': ' 开始更换头像',
        'btn_step_next': ' 下一步',
        'window_title_default': '游戏窗口',
        'no_title': '(无标题)',

        # 工作流
        'workflow_card': '名片',
        'workflow_avatar': '头像',
        'workflow_card_title': '更换名片流程',
        'workflow_avatar_title': '更换头像流程',
        'workflow_done_card': '更换名片步骤完毕。',
        'workflow_done_avatar': '更换头像步骤完毕。',
        'msg_no_game_window': '未检测到游戏窗口，请先启动游戏',
        'msg_no_game_window_debug': '未检测到游戏窗口，请先启动游戏或手动捕获',
        'window_resized': '[窗口已调整为 {}x{}]',
        'window_resize_failed': '[窗口调整失败，请尝试以管理员权限运行工具后重试。]',

        # 对话框消息
        'msg_select_dir': '选择游戏安装目录',
        'msg_no_container': '未找到container目录\n路径: {}\n\n请确保路径正确，或直接选择container目录',
        'msg_scan_done': '扫描完成: {} 个数据包 (跳过{}个>1G, {}个meta), 线程数: {}',
        'msg_no_pkg_scanned': '请先扫描数据包',
        'msg_search_start': '开始查找 | 方式: {}, 类型: {}, 名称: {}, 数据包数: {}, 线程: {}',
        'msg_pre_search': '[预查找] 尝试读取上次记录的 {} 个数据包',
        'msg_pre_search_hit': '[预查找] 命中，跳过全量扫描',
        'msg_pre_search_miss': '[预查找] 未达目标，回退全量扫描',
        'msg_search_found': '[找到] {} ({}) in {} 条目#{}',
        'msg_search_excluded': '[排除废弃] {} in {}',
        'msg_quick_stop': '[快速查找] 已找到{}个数据包，停止查找',
        'msg_search_stopped': '用户已停止查找',
        'msg_search_complete': '找到 {} 个有效匹配资源\n已自动分配名片和头像资源',
        'msg_search_no_result': '在 {} 个数据包中未找到匹配资源',
        'msg_select_result': '请先选择一条搜索结果',
        'msg_no_crop_image': '没有可裁剪的图片',
        'msg_crop_done': '{}图片已保存到缓存\n分辨率: {}x{}',
        'msg_no_task': '请先选择并裁剪图片',
        'msg_apply_done': '数据包文件已修改。如遇游戏无法启动等问题，请点击「还原」按钮后重新尝试封包操作。',
        'msg_apply_error': '应用修改时出错，请查看日志',
        'msg_asset_index_high': '当前资源的编号较大（超过12），在游戏中排列位置较靠后。\n如果未在预期位置找到替换的资源，请向下滚动查找。',
        'msg_no_backup': '没有找到备份文件',
        'msg_restore_done': '已还原 {} 个备份文件。\n请重新启动游戏验证。',
        'msg_confirm_exit': '退出程序将自动还原本工具所做的文件修改（若还原失败会保留备份文件）。\n是否继续？',
        'msg_confirm_exit_title': '确认退出',
        'msg_exit_while_applying': '正在应用修改到游戏文件，请等待完成后再退出',
        'msg_busy_applying': '当前有任务正在进行（搜索或写入数据包），请等待完成或停止后再执行此操作',
        'msg_restore_skipped_confirm': '以下 {0} 个备份对应的目标文件已被外部修改（可能游戏已更新），为避免覆盖新版本文件已跳过自动还原：\n{1}\n\n是否仍要用旧备份强制覆盖还原？（游戏若刚更新，选“否”更安全）',
        'msg_restore_partial_fail': '已还原 {0} 个文件，但仍有 {1} 个未成功还原，对应备份已保留在用户数据目录的 bak 文件夹中：\n{2}',
        'msg_exit_unrestored': '有 {0} 个备份未能自动还原，备份已保留在：\n{1}\n\n游戏下次启动前建议手动处理，或在工具中点击「还原」。',
        'msg_same_target_assign': '名片与头像不能指向同一个资源，请选择其他资源',
        'msg_cross_client_pkg': '上次记录的包路径不属于当前选择的游戏目录，请重新扫描并查找资源',
        'msg_not_admin': '程序未使用管理员权限运行，可能会导致部分功能异常。若出现功能异常，请尝试以管理员权限运行。',
        'msg_image_load_failed': '无法加载图片:\n{}\n\n错误: {}',
        'msg_image_invalid': '无法加载图片:\n{}\n\n图片数据无效',
        'msg_image_process_failed': '处理图片时出错:\n{}\n\n错误: {}',
        'msg_image_load_title': '图片加载失败',
        'msg_image_process_title': '图片处理失败',
        'msg_image_too_large': '图片尺寸超出安全上限（解压炸弹保护）: {}',

        # 备份还原（退出清理/还原备份时的状态说明）
        'bak_err_orig_missing': '原始路径不存在: {}',
        'bak_err_pkg_missing': '无法定位原始 PKG 路径',
        'bak_err_bak_missing': '备份文件不存在',
        'bak_err_state_unreadable': '无法读取目标文件状态',
        'bak_err_modified': '目标文件已被外部修改（可能游戏已更新），为避免覆盖新文件已跳过',
        'bak_err_verify': '还原后文件校验不一致',
        'bak_err_legacy': '旧版残留备份缺少清单记录，未自动覆盖，可在还原按钮中处理',

        # 文件对话框
        'file_select_card': '选择名片图片',
        'file_select_avatar': '选择头像图片',
        'file_filter_image': '图片 (*.png *.jpg *.jpeg *.bmp *.webp *.gif);;All (*)',

        # 预览窗口
        'preview_title': '预览',
        'preview_title_size': '预览 - {}x{}',
        'easter_egg_hint': '你还没有选择图片呢！无法放大预览哦~',

        # 日志文本
        'log_card_saved': '[名片] 裁剪结果已保存到系统临时缓存',
        'log_avatar_saved': '[头像] 裁剪结果已保存到系统临时缓存',

        # 信息对话框标题
        'dialog_tutorial_title': '使用教程',
        'dialog_faq_title': '常见问题',
        'dialog_about_title': '关于',
        'dialog_settings_title': '设置',

        'update_mirror_v4': '国内IPv4镜像下载',
        'update_mirror_v6': '国内IPv4/IPv6镜像下载',


        # 设置窗口
        'settings_language': '界面语言',
        'settings_debug': '调试模式 (Debug)',
        'settings_debug_hint': '开启后将在用户数据目录的 logs 文件夹生成调试日志',
        'settings_confirm_exit': '退出时显示确认对话框',
        'settings_confirm_exit_hint': '退出程序时弹出还原窗口',
        'settings_other': '其他设置',
        'settings_data_dir': '数据目录',
        'settings_open_data_dir': '打开数据文件夹',
        'msg_data_dir_open_fail': '无法打开数据文件夹，请手动前往：\n{}',
        'msg_data_migrated': '已从旧版本目录迁移配置与备份：{}',
        'settings_saved': '设置已保存',
        'settings_about': '关于本工具',
        'settings_about_btn': '打开关于',
        'settings_nav_general': '常规',
        'settings_nav_data': '数据',
        'settings_nav_about': '关于',
        'settings_confirm_exit_desc': '关闭程序前先询问，避免误触退出。',
        'settings_about_author': '作者：麦片',
        'settings_restart_hint': '语言切换后需要重启程序才能完整生效',
        'settings_btn_save': '保存设置',
        'settings_btn_close': '关闭',
        'settings_restart_now': '语言已更改，需要重启程序才能生效。\n是否立即重启？',
        'settings_restart_title': '需要重启',
        'settings_debug_restarted': '调试模式设置已保存，重启后生效',

        # 窗口捕获确认
        'capture_confirm_title': '确认游戏窗口',
        'capture_confirm_text': '<b>窗口标题:</b> {}<br><b>进程名称:</b> {}<br><b>PID:</b> {}<br><b>窗口句柄:</b> {}<br><br>确认将此窗口作为游戏窗口吗？',
        'capture_pid_label': '(PID: {})',

        # 调试面板
        'debug_resize_title': '【调试】窗口分辨率测试',
        'debug_label_w': '宽:',
        'debug_label_h': '高:',
        'debug_label_scale': '缩放%:',
        'debug_btn_apply': '应用',
        'debug_resize_log': '[调试] 窗口已调整为 {}x{} (原始 {}x{} @ {}%)',
        'debug_resize_fail': '[调试] 窗口调整失败',
    },

    # ==================== English ====================
    'en': {
        # Common
        'ok': 'OK',
        'cancel': 'Cancel',
        'yes': 'Yes',
        'no': 'No',
        'close': 'Close',
        'win_minimize': 'Minimize',
        'win_maximize': 'Maximize',
        'win_restore': 'Restore Down',
        'win_close': 'Close',
        'tip': 'Tip',
        'warning': 'Warning',
        'error': 'Error',
        'info': 'Info',
        'preview': 'Preview',

        # app.py - EULA
        'eula_title': 'User Agreement',
        'eula_agree': 'Agree',
        'eula_disagree': 'Disagree',

        # app.py - Language selection
        'lang_select_title': 'Select Language / 选择语言 / 言語を選択',
        'lang_select_prompt': 'Please select interface language:',
        'lang_zh': '简体中文',
        'lang_en': 'English',
        'lang_ja': '日本語',

        # Main window title
        'app_title_prefix': 'Maimai BPSR Profile & Avatar Customizer v',
        'app_title_debug': ' [debug mode]',

        # Top bar
        'game_dir_label': 'Game Directory:',
        'btn_select_dir': 'Select Dir',
        'btn_restore': 'Restore',
        'btn_tutorial': 'Tutorial',
        'btn_faq': 'FAQ',
        'btn_settings': 'Settings',
        'placeholder_game_path': 'Select game installation directory on first use...',

        # Status bar
        'status_ready': 'Ready',
        'status_loaded_config': 'Config loaded: {}',
        'status_scanned': 'Scanned {} packages',
        'status_searching': 'Searching resources...',
        'status_searching_progress': 'Searching {}/{}: {}',
        'status_full_searching': 'Full searching resources...',
        'status_search_done': 'Search done | Scanned {} packages | Found {} matches',
        'status_applying': 'Applying changes...',
        'status_applied': 'Changes applied to game files',
        'status_apply_failed': 'Apply changes failed',
        'status_restored': 'Restored {} files',

        # Tabs
        'tab_search': 'Find Resources',
        'tab_edit': 'Edit Image',
        'tab_apply': 'Apply Changes',

        # Search Tab
        'group_search_mode': 'Search Mode',
        'radio_quick': 'Quick Search',
        'radio_full': 'Full Search',
        'label_quick_n': '  Stop after finding N packages:',
        'btn_scan': 'Scan Packages',
        'btn_search': 'Start Search',
        'btn_stop': 'Stop',
        'col_pkg': 'Package',
        'col_type': 'Type',
        'col_name': 'Name',
        'col_usage': 'Usage',
        'btn_assign_card': ' Set as Card',
        'btn_assign_avatar': ' Set as Avatar',
        'assigned_label': 'Card: {} | Avatar: {}',
        'not_selected': 'Not selected',

        # Edit Tab
        'btn_import_card': ' Card',
        'btn_import_card_tip': 'Choose the card image file',
        'btn_import_avatar': ' Avatar',
        'btn_import_avatar_tip': 'Choose the avatar image file',
        'btn_reset_pos': ' Reset Pos',
        'btn_reset_img': ' Reset Img',
        'edit_color_comp_hint': 'Match tone',
        'edit_color_comp_tip': 'When checked, the image is pre-compensated (including Bloom inversion) before writing to pkg to cancel the in-game post-processing color shift, shadow lift and highlight compression; uncheck to write the raw image for comparison',
        'btn_ingame_preview': 'Preview',
        'btn_ingame_preview_tip': 'Preview the in-game result offline without consuming photo items',
        'ingame_title': 'In-Game Result Preview',
        'ingame_mode': 'Target: {} ({}x{})',
        'ingame_target': 'Target:',
        'ingame_mode_tip': 'Switch the preview target (Card/Avatar); uses the current crop or the saved cache image',
        'ingame_no_source_for_mode': 'No cropped {} image yet. Please select an image and confirm the crop in the main window first.',
        'ingame_chk_comp': 'Enable in-game compensation (with Bloom inversion)',
        'ingame_chk_bloom': 'Enable Bloom model',
        'ingame_bloom_scale': 'Bloom strength:',
        'ingame_bloom_scale_tip': '1.0 is calibrated; lower darkens shadows, higher brightens them',
        'ingame_limit': 'Highlight limit:',
        'ingame_limit_tip': 'Highlights above this value are scaled down proportionally (hue preserved); 255 disables it',
        'ingame_panel_src': '① Processed source',
        'ingame_panel_written': '② Written texture (pre-compensated)',
        'ingame_panel_sim': '③ Predicted in-game result',
        'ingame_stats': '{}x{} | mean {} | max {}',
        'ingame_summary': 'Predicted vs source: mean diff {} | MAE {} | RMSE {}',
        'ingame_note': 'Game output limit is about R231/G224/B223, pure white is compressed to about neutral 222. Preview is an offline model; check the in-game preview before submitting to save items.',
        'ingame_save_sim': 'Save prediction',
        'ingame_save_written': 'Save written texture',
        'ingame_save_title_sim': 'Save prediction',
        'ingame_save_title_written': 'Save written texture',
        'ingame_saved': 'Saved: {}',
        'ingame_no_image': 'Please select and crop an image (or confirm a crop) before previewing the in-game result',
        'ingame_computing': 'Computing…',
        'preset_label': 'Preset:',
        'preset_load': 'Load preset',
        'preset_save': 'Save preset',
        'preset_delete': 'Delete preset',
        'preset_none': '(No presets)',
        'preset_placeholder': '(No preset selected)',
        'preset_item_format': '[{}] {}',
        'preset_combo_tip': 'Selecting a preset in the list loads it immediately and updates the cache for its type (or click "Load preset" to reload).\nWhen the preset list is open, hover over a preset to preview it in the bottom-right thumbnail.\nPresets are stored in: {}',
        'crop_keyboard_tip': 'Drag the blue box to choose the crop area; arrow keys nudge by 1px, Shift+arrow keys by 10px; mouse wheel zooms',
        'preset_save_tip': 'Save the current edited image (crop and adjustments) as a preset for quick switching later',
        'preset_load_tip': 'Reload the selected preset into the editor and write it to the cache for its type',
        'preset_delete_tip': 'Delete the selected preset (does not affect the current cache)',
        'preset_name_title': 'Save Preset',
        'preset_name_label': 'Preset name:',
        'preset_name_empty': 'Preset name cannot be empty',
        'preset_overwrite_confirm': 'A preset named "{}" already exists. Overwrite it?',
        'preset_saved': 'Preset saved: {}',
        'preset_loaded': 'Preset loaded: {} (adjust and confirm crop again if needed)',
        'preset_delete_confirm': 'Delete preset "{}"?',
        'preset_deleted': 'Preset deleted: {}',
        'preset_no_image': 'No image to save. Please select and crop an image first.',
        'preset_no_selection': 'Please select a preset from the list first',
        'preset_save_failed': 'Failed to save preset: {}',
        'preset_load_failed': 'Failed to load preset: {}',
        'preset_delete_failed': 'Failed to delete preset: {}',
        'btn_next_step': ' Next',
        'btn_crop_ok': ' Confirm Crop',
        'tip_must_enter_guild': "<span style='color:#C42B1C; font-weight:bold;'>Note: Make sure to enter the guild before proceeding.</span>",
        'edit_type_none': 'Current: None',
        'edit_type_card': 'Current: Card ({}x{})',
        'edit_type_avatar': 'Current: Avatar ({}x{}, 1:1)',
        'label_brightness': 'Brightness:',
        'label_contrast': 'Contrast:',
        'label_saturation': 'Saturation:',
        'label_temperature': 'Temp:',
        'label_zoom': 'Zoom:',
        'tooltip_reset_default': 'Reset to default',
        'tooltip_click_preview': 'Click to preview',
        'thumb_label': 'Preview',

        # Apply Tab
        'game_status_not_detected': 'Game Status: Not detected',
        'game_status_connected': 'Game Status: Connected ({})',
        'game_status_running_no_window': 'Game Status: Process running (window not found)',
        'btn_capture_window': 'Capture Game Window',
        'tooltip_capture': 'If the game cannot be detected, try running as administrator',
        'capture_prompt': 'Click the game window... (ESC to cancel)',
        'btn_start_card': ' Replace Card',
        'btn_start_avatar': ' Replace Avatar',
        'btn_step_next': ' Next',
        'window_title_default': 'Game Window',
        'no_title': '(No title)',

        # Workflow
        'workflow_card': 'Card',
        'workflow_avatar': 'Avatar',
        'workflow_card_title': 'Replace Card Workflow',
        'workflow_avatar_title': 'Replace Avatar Workflow',
        'workflow_done_card': 'Card replacement completed.',
        'workflow_done_avatar': 'Avatar replacement completed.',
        'msg_no_game_window': 'Game window not detected. Please launch the game first.',
        'msg_no_game_window_debug': 'Game window not detected. Please launch the game or capture manually.',
        'window_resized': '[Window resized to {}x{}]',
        'window_resize_failed': '[Window resize failed. Try running as administrator.]',

        # Dialog messages
        'msg_select_dir': 'Select Game Installation Directory',
        'msg_no_container': 'container directory not found\nPath: {}\n\nPlease verify the path or select the container directory directly',
        'msg_scan_done': 'Scan complete: {} packages (skipped {} >1G, {} meta), workers: {}',
        'msg_no_pkg_scanned': 'Please scan packages first',
        'msg_search_start': 'Search started | Mode: {}, Type: {}, Name: {}, Packages: {}, Workers: {}',
        'msg_pre_search': '[Pre-search] Trying {} cached packages',
        'msg_pre_search_hit': '[Pre-search] Hit, skipping full scan',
        'msg_pre_search_miss': '[Pre-search] Not enough, falling back to full scan',
        'msg_search_found': '[Found] {} ({}) in {} entry#{}',
        'msg_search_excluded': '[Excluded] {} in {}',
        'msg_quick_stop': '[Quick] Found {} packages, stopping',
        'msg_search_stopped': 'Search stopped by user',
        'msg_search_complete': 'Found {} valid matches\nCard and avatar resources auto-assigned',
        'msg_search_no_result': 'No matches found in {} packages',
        'msg_select_result': 'Please select a search result first',
        'msg_no_crop_image': 'No image to crop',
        'msg_crop_done': '{} image saved to cache\nResolution: {}x{}',
        'msg_no_task': 'Please select and crop an image first',
        'msg_apply_done': 'Package files modified. If the game fails to start, click "Restore" and try again.',
        'msg_apply_error': 'Error applying changes. Check the log.',
        'msg_asset_index_high': 'The current resource has a high index (over 12) and will appear in a later position in the game.\nIf you can\'t find the replacement at the expected location, scroll down to look for it.',
        'msg_no_backup': 'No backup files found',
        'msg_restore_done': 'Restored {} backup files.\nPlease restart the game to verify.',
        'msg_confirm_exit': 'Exiting will restore backups modified by this tool (backups are kept if restoration fails).\nContinue?',
        'msg_confirm_exit_title': 'Confirm Exit',
        'msg_exit_while_applying': 'Changes are being applied to game files. Please wait until it finishes before exiting.',
        'msg_busy_applying': 'A task is still running (searching or writing packages). Please wait or stop it before doing this.',
        'msg_restore_skipped_confirm': '{0} backup(s) were skipped because the target files changed externally (e.g. a game update):\n{1}\n\nForce-overwrite them with the old backups anyway? (Choosing "No" is safer right after a game update.)',
        'msg_restore_partial_fail': 'Restored {0} file(s), but {1} could not be restored. Their backups were kept in the bak folder of the user data directory:\n{2}',
        'msg_exit_unrestored': '{0} backup(s) could not be restored automatically. Backups were kept in:\n{1}\n\nHandle them before launching the game, or use the "Restore" button next time.',
        'msg_same_target_assign': 'Card and avatar cannot target the exact same asset. Please pick a different one.',
        'msg_cross_client_pkg': 'Cached package paths belong to a different game directory. Please scan and search again.',
        'msg_not_admin': 'The program is not running with administrator privileges, which may cause some features to malfunction. If you encounter issues, try running as administrator.',
        'msg_image_load_failed': 'Cannot load image:\n{}\n\nError: {}',
        'msg_image_invalid': 'Cannot load image:\n{}\n\nInvalid image data',
        'msg_image_process_failed': 'Error processing image:\n{}\n\nError: {}',
        'msg_image_load_title': 'Image Load Failed',
        'msg_image_process_title': 'Image Process Failed',
        'msg_image_too_large': 'Image exceeds the safety limit (decompression bomb protection): {}',

        # Backup restore status messages
        'bak_err_orig_missing': 'Original path not found: {}',
        'bak_err_pkg_missing': 'Cannot locate the original PKG path',
        'bak_err_bak_missing': 'Backup file not found',
        'bak_err_state_unreadable': 'Cannot read the target file state',
        'bak_err_modified': 'Target file was modified externally (the game may have updated); skipped to avoid overwriting it',
        'bak_err_verify': 'Restored file failed verification',
        'bak_err_legacy': 'Legacy backup without a manifest record; not overwritten automatically (use the Restore button)',

        # File dialogs
        'file_select_card': 'Select Card Image',
        'file_select_avatar': 'Select Avatar Image',
        'file_filter_image': 'Images (*.png *.jpg *.jpeg *.bmp *.webp *.gif);;All (*)',

        # Preview
        'preview_title': 'Preview',
        'preview_title_size': 'Preview - {}x{}',
        'easter_egg_hint': "You haven't selected an image yet! Nothing to preview~",

        # Log
        'log_card_saved': '[Card] Crop saved to the system temp cache',
        'log_avatar_saved': '[Avatar] Crop saved to the system temp cache',

        # Info dialog titles
        'dialog_tutorial_title': 'Tutorial',
        'dialog_faq_title': 'FAQ',
        'dialog_about_title': 'About',
        'dialog_settings_title': 'Settings',

        'update_mirror_v4': 'IPv4 Mirror',
        'update_mirror_v6': 'IPv4/IPv6 Mirror',


        # Settings
        'settings_language': 'Interface Language',
        'settings_debug': 'Debug Mode',
        'settings_debug_hint': 'Enable to generate debug logs in the logs folder of the user data directory',
        'settings_confirm_exit': 'Show confirmation dialog on exit',
        'settings_confirm_exit_hint': 'A confirmation dialog pops up when exiting the program',
        'settings_other': 'Other Settings',
        'settings_data_dir': 'Data Folder',
        'settings_open_data_dir': 'Open Data Folder',
        'msg_data_dir_open_fail': 'Cannot open the data folder. Please navigate to it manually:\n{}',
        'msg_data_migrated': 'Migrated from the old program folder: {}',
        'settings_saved': 'Settings saved',
        'settings_about': 'About This Tool',
        'settings_about_btn': 'Open About',
        'settings_nav_general': 'General',
        'settings_nav_data': 'Data',
        'settings_nav_about': 'About',
        'settings_confirm_exit_desc': 'Ask before closing so the app is not closed by accident.',
        'settings_about_author': 'Author: OatmeaILL',
        'settings_restart_hint': 'Language change requires restart to take full effect',
        'settings_btn_save': 'Save',
        'settings_btn_close': 'Close',
        'settings_restart_now': 'Language has been changed. Restart is required.\nRestart now?',
        'settings_restart_title': 'Restart Required',
        'settings_debug_restarted': 'Debug mode setting saved. Restart to take effect.',

        # Window capture
        'capture_confirm_title': 'Confirm Game Window',
        'capture_confirm_text': '<b>Title:</b> {}<br><b>Process:</b> {}<br><b>PID:</b> {}<br><b>HWND:</b> {}<br><br>Use this window as the game window?',
        'capture_pid_label': '(PID: {})',

        # Debug panel
        'debug_resize_title': '[Debug] Window Resolution Test',
        'debug_label_w': 'W:',
        'debug_label_h': 'H:',
        'debug_label_scale': 'Scale%:',
        'debug_btn_apply': 'Apply',
        'debug_resize_log': '[Debug] Window resized to {}x{} (original {}x{} @ {}%)',
        'debug_resize_fail': '[Debug] Window resize failed',
    },

    # ==================== 日本語 ====================
    'ja': {
        # 共通
        'ok': 'OK',
        'cancel': 'キャンセル',
        'yes': 'はい',
        'no': 'いいえ',
        'close': '閉じる',
        'win_minimize': '最小化',
        'win_maximize': '最大化',
        'win_restore': '元に戻す',
        'win_close': '閉じる',
        'tip': 'ヒント',
        'warning': '警告',
        'error': 'エラー',
        'info': '情報',
        'preview': 'プレビュー',

        # app.py - EULA
        'eula_title': '利用規約',
        'eula_agree': '同意',
        'eula_disagree': '同意しない',

        # app.py - 言語選択
        'lang_select_title': '言語を選択 / Select Language / 选择语言',
        'lang_select_prompt': 'インターフェース言語を選択してください：',
        'lang_zh': '简体中文',
        'lang_en': 'English',
        'lang_ja': '日本語',

        # メインウィンドウタイトル
        'app_title_prefix': '麦麦子 BPSR 名刺・アバター変更ツール v',
        'app_title_debug': ' [debug mode]',

        # トップバー
        'game_dir_label': 'ゲームディレクトリ:',
        'btn_select_dir': 'ディレクトリ選択',
        'btn_restore': '復元',
        'btn_tutorial': 'チュートリアル',
        'btn_faq': 'FAQ',
        'btn_settings': '設定',
        'placeholder_game_path': '初回使用時にゲームインストールディレクトリを選択してください...',

        # ステータスバー
        'status_ready': '準備完了',
        'status_loaded_config': '設定読込完了: {}',
        'status_scanned': '{}個のパッケージをスキャン',
        'status_searching': 'リソース検索中...',
        'status_searching_progress': '検索中 {}/{}: {}',
        'status_full_searching': '全量リソース検索中...',
        'status_search_done': '検索完了 | {}パッケージスキャン | {}件一致',
        'status_applying': '変更を適用中...',
        'status_applied': '変更をゲームファイルに適用しました',
        'status_apply_failed': '変更適用失敗',
        'status_restored': '{}個のファイルを復元',

        # タブ
        'tab_search': 'リソース検索',
        'tab_edit': '画像編集',
        'tab_apply': '交換作業',

        # 検索タブ
        'group_search_mode': '検索方式',
        'radio_quick': 'クイック検索',
        'radio_full': '完全検索',
        'label_quick_n': '  N個見つかったら停止:',
        'btn_scan': 'パッケージスキャン',
        'btn_search': '検索開始',
        'btn_stop': '停止',
        'col_pkg': 'パッケージ',
        'col_type': 'タイプ',
        'col_name': '名前',
        'col_usage': '用途',
        'btn_assign_card': ' 名刺に設定',
        'btn_assign_avatar': ' アバターに設定',
        'assigned_label': '名刺: {} | アバター: {}',
        'not_selected': '未選択',

        # 編集タブ
        'btn_import_card': ' 名刺',
        'btn_import_card_tip': '名刺に使用する画像を選択',
        'btn_import_avatar': ' アバター',
        'btn_import_avatar_tip': 'アバターに使用する画像を選択',
        'btn_reset_pos': ' 位置を戻す',
        'btn_reset_img': ' 画像を戻す',
        'edit_color_comp_hint': '色味補正',
        'edit_color_comp_tip': 'チェックすると書き込み前に画像へ逆補正（Bloom 反転を含む）を適用し、ゲーム内後処理による色ずれ・暗部の持ち上がり・ハイライト圧縮を打ち消します。オフにすると原図をそのまま書き込み、比較できます',
        'btn_ingame_preview': 'プレビュー',
        'btn_ingame_preview_tip': '撮影アイテムを消費せずに、書き込み後のゲーム内結果をオフラインでプレビューします',
        'ingame_title': 'ゲーム内結果プレビュー',
        'ingame_mode': '対象：{}（{}x{}）',
        'ingame_target': '対象：',
        'ingame_mode_tip': 'プレビュー対象（名刺/アバター）を切り替えます。現在の切り抜きまたは保存済みキャッシュを使用します',
        'ingame_no_source_for_mode': '{}の切り抜き画像がまだありません。先にメイン画面で画像を選択し、切り抜きを確定してください。',
        'ingame_chk_comp': 'ゲーム内補正を有効化（Bloom 反転を含む）',
        'ingame_chk_bloom': 'Bloom モデルを有効化',
        'ingame_bloom_scale': 'Bloom 強度：',
        'ingame_bloom_scale_tip': '1.0 が校正値。小さくすると暗部が暗く、大きくすると明るくなります',
        'ingame_limit': 'ハイライト上限：',
        'ingame_limit_tip': 'この値を超えるハイライトを比例縮小します（色相を保持）。255 で無効',
        'ingame_panel_src': '① 処理後の元画像',
        'ingame_panel_written': '② 書き込みテクスチャ（事前補正）',
        'ingame_panel_sim': '③ ゲーム内予測結果',
        'ingame_stats': '{}x{} | 平均 {} | 最大 {}',
        'ingame_summary': '予測 vs 元画像：平均差 {} | MAE {} | RMSE {}',
        'ingame_note': 'ゲームの出力上限は約 R231/G224/B223 で、純白は約 222 の中性グレーに圧縮されます。プレビューはオフラインモデルの予測です。提出前にゲーム内プレビューを確認し、アイテムの消費を抑えてください。',
        'ingame_save_sim': '予測画像を保存',
        'ingame_save_written': '書き込みテクスチャを保存',
        'ingame_save_title_sim': '予測画像を保存',
        'ingame_save_title_written': '書き込みテクスチャを保存',
        'ingame_saved': '保存しました：{}',
        'ingame_no_image': 'プレビューする前に、画像を選択して切り抜く（または切り抜きを確定する）必要があります',
        'ingame_computing': '計算中…',
        'preset_label': 'プリセット:',
        'preset_load': '読み込み',
        'preset_save': '保存',
        'preset_delete': '削除',
        'preset_none': '（プリセットなし）',
        'preset_placeholder': '（プリセット未選択）',
        'preset_item_format': '[{}] {}',
        'preset_combo_tip': '一覧でプリセットを選ぶとすぐに読み込まれ、対応する種類のキャッシュに書き込まれます（「読み込み」で再読み込みも可能）。\n一覧を開いている間、項目にカーソルを合わせると右下のサムネイルにプレビューが表示されます。\n保存場所：{}',
        'crop_keyboard_tip': '青い枠をドラッグして切り抜き位置を選択。矢印キーで 1px、Shift+矢印キーで 10px 微調整、ホイールでズーム',
        'preset_save_tip': '現在編集中の画像（切り抜きと色調整を含む）をプリセットとして保存します',
        'preset_load_tip': '選択したプリセットをエディターに再読み込みし、対応する種類のキャッシュに書き込みます',
        'preset_delete_tip': '選択したプリセットを削除します（現在のキャッシュには影響しません）',
        'preset_name_title': 'プリセットを保存',
        'preset_name_label': 'プリセット名：',
        'preset_name_empty': 'プリセット名は空にできません',
        'preset_overwrite_confirm': '同じ名前のプリセット「{}」が存在します。上書きしますか？',
        'preset_saved': 'プリセットを保存しました：{}',
        'preset_loaded': 'プリセットを読み込みました：{}（必要なら調整して切り抜きを再確定してください）',
        'preset_delete_confirm': 'プリセット「{}」を削除しますか？',
        'preset_deleted': 'プリセットを削除しました：{}',
        'preset_no_image': '保存できる画像がありません。先に画像を選択して切り抜いてください。',
        'preset_no_selection': '先に一覧からプリセットを選択してください',
        'preset_save_failed': 'プリセットの保存に失敗しました：{}',
        'preset_load_failed': 'プリセットの読み込みに失敗しました：{}',
        'preset_delete_failed': 'プリセットの削除に失敗しました：{}',
        'btn_next_step': ' 次へ',
        'btn_crop_ok': ' 切り抜き確定',
        'tip_must_enter_guild': "<span style='color:#C42B1C; font-weight:bold;'>注意：必ずギルドに入ってから次へ進んでください。</span>",
        'edit_type_none': '現在: なし',
        'edit_type_card': '現在: 名刺 ({}x{})',
        'edit_type_avatar': '現在: アバター ({}x{}, 1:1)',
        'label_brightness': '明るさ:',
        'label_contrast': 'コントラスト:',
        'label_saturation': '彩度:',
        'label_temperature': '色温度:',
        'label_zoom': 'ズーム:',
        'tooltip_reset_default': 'デフォルトに戻す',
        'tooltip_click_preview': 'クリックでプレビュー',
        'thumb_label': 'プレビュー',

        # 交換タブ
        'game_status_not_detected': 'ゲーム状態: 未検出',
        'game_status_connected': 'ゲーム状態: 接続済み ({})',
        'game_status_running_no_window': 'ゲーム状態: プロセス実行中 (ウィンドウ未検出)',
        'btn_capture_window': 'ゲームウィンドウをキャプチャ',
        'tooltip_capture': 'ゲームが検出できない場合、管理者として実行してください',
        'capture_prompt': 'ゲームウィンドウをクリック... (ESCでキャンセル)',
        'btn_start_card': ' 名刺を交換',
        'btn_start_avatar': ' アバターを交換',
        'btn_step_next': ' 次へ',
        'window_title_default': 'ゲームウィンドウ',
        'no_title': '(タイトルなし)',

        # ワークフロー
        'workflow_card': '名刺',
        'workflow_avatar': 'アバター',
        'workflow_card_title': '名刺交換フロー',
        'workflow_avatar_title': 'アバター交換フロー',
        'workflow_done_card': '名刺交換ステップ完了。',
        'workflow_done_avatar': 'アバター交換ステップ完了。',
        'msg_no_game_window': 'ゲームウィンドウが未検出。ゲームを起動してください。',
        'msg_no_game_window_debug': 'ゲームウィンドウが未検出。ゲームを起動するか手動キャプチャしてください。',
        'window_resized': '[ウィンドウを {}x{} にリサイズ]',
        'window_resize_failed': '[ウィンドウリサイズ失敗。管理者として実行してください。]',

        # ダイアログメッセージ
        'msg_select_dir': 'ゲームインストールディレクトリを選択',
        'msg_no_container': 'containerディレクトリが見つかりません\nパス: {}\n\nパスを確認するか、containerディレクトリを直接選択してください',
        'msg_scan_done': 'スキャン完了: {}個のパッケージ (スキップ{}個>1G, {}個meta), ワーカー: {}',
        'msg_no_pkg_scanned': '先にパッケージをスキャンしてください',
        'msg_search_start': '検索開始 | 方式: {}, タイプ: {}, 名前: {}, パッケージ: {}, ワーカー: {}',
        'msg_pre_search': '[事前検索] キャッシュされた{}個のパッケージを試行',
        'msg_pre_search_hit': '[事前検索] ヒット、全スキャンをスキップ',
        'msg_pre_search_miss': '[事前検索] 不十分、全スキャンにフォールバック',
        'msg_search_found': '[発見] {} ({}) in {} エントリ#{}',
        'msg_search_excluded': '[除外] {} in {}',
        'msg_quick_stop': '[クイック] {}個のパッケージを発見、停止',
        'msg_search_stopped': 'ユーザーが検索を停止',
        'msg_search_complete': '{}件の有効な一致を発見\n名刺とアバターリソースを自動割り当てしました',
        'msg_search_no_result': '{}個のパッケージに一致なし',
        'msg_select_result': '検索結果を先に選択してください',
        'msg_no_crop_image': '切り抜く画像がありません',
        'msg_crop_done': '{}画像をキャッシュに保存\n解像度: {}x{}',
        'msg_no_task': '先に画像を選択して切り抜いてください',
        'msg_apply_done': 'パッケージファイルを変更しました。ゲームが起動できない場合は「復元」をクリックしてください。',
        'msg_apply_error': '変更適用エラー。ログを確認してください。',
        'msg_asset_index_high': '現在のリソースは番号が大きく（12超）、ゲーム内の表示位置が後方になります。\n予期した場所に置き換えが見つからない場合は、下にスクロールして探してください。',
        'msg_no_backup': 'バックアップファイルが見つかりません',
        'msg_restore_done': '{}個のバックアップファイルを復元しました。\nゲームを再起動して確認してください。',
        'msg_confirm_exit': '終了すると本ツールによる変更をバックアップから復元します（失敗時はバックアップを保持します）。\n続行しますか？',
        'msg_confirm_exit_title': '終了確認',
        'msg_exit_while_applying': 'ゲームファイルに変更を適用中です。完了してから終了してください。',
        'msg_busy_applying': '別の処理（検索またはパック書込み）を実行中です。完了または停止してから操作してください。',
        'msg_restore_skipped_confirm': '{0} 件のバックアップは対象ファイルが外部で変更されているためスキップされました（ゲーム更新など）：\n{1}\n\n古いバックアップで強制的に上書き復元しますか？（ゲーム更新直後は「いいえ」が安全です）',
        'msg_restore_partial_fail': '{0} 件を復元しましたが、{1} 件の復元に失敗しました。バックアップはユーザーデータディレクトリの bak フォルダに保持されています：\n{2}',
        'msg_exit_unrestored': '{0} 件のバックアップを自動復元できませんでした。バックアップは以下に保持されています：\n{1}\n\nゲーム起動前に手動で確認するか、次回ツールの「復元」ボタンをご使用ください。',
        'msg_same_target_assign': '名刺とアバターに同じリソースは指定できません。別のリソースを選択してください。',
        'msg_cross_client_pkg': '前回のパッケージパスは現在選択されたゲームフォルダのものではありません。再スキャンして検索してください。',
        'msg_not_admin': 'プログラムが管理者権限で実行されていないため、一部の機能が正常に動作しない可能性があります。問題が発生した場合は、管理者としての実行をお試しください。',
        'msg_image_load_failed': '画像を読み込めません:\n{}\n\nエラー: {}',
        'msg_image_invalid': '画像を読み込めません:\n{}\n\n無効な画像データ',
        'msg_image_process_failed': '画像処理エラー:\n{}\n\nエラー: {}',
        'msg_image_load_title': '画像読込失敗',
        'msg_image_process_title': '画像処理失敗',
        'msg_image_too_large': '画像サイズが安全上限を超えています（展開サイズ保護）: {}',

        # バックアップ復元の状態説明
        'bak_err_orig_missing': '元のパスが存在しません: {}',
        'bak_err_pkg_missing': '元の PKG パスを特定できません',
        'bak_err_bak_missing': 'バックアップファイルが存在しません',
        'bak_err_state_unreadable': '対象ファイルの状態を読み取れません',
        'bak_err_modified': '対象ファイルが外部で変更されています（ゲーム更新の可能性）。上書きを避けるためスキップしました',
        'bak_err_verify': '復元後のファイル検証が一致しません',
        'bak_err_legacy': '旧バージョンのバックアップにマニフェスト記録がないため自動上書きしません（復元ボタンで処理できます）',

        # ファイルダイアログ
        'file_select_card': '名刺画像を選択',
        'file_select_avatar': 'アバター画像を選択',
        'file_filter_image': '画像 (*.png *.jpg *.jpeg *.bmp *.webp *.gif);;All (*)',

        # プレビュー
        'preview_title': 'プレビュー',
        'preview_title_size': 'プレビュー - {}x{}',
        'easter_egg_hint': 'まだ画像が選択されていません！拡大プレビューできませんよ～',

        # ログ
        'log_card_saved': '[名刺] 切り抜きをシステム一時キャッシュに保存',
        'log_avatar_saved': '[アバター] 切り抜きをシステム一時キャッシュに保存',

        # 情報ダイアログタイトル
        'dialog_tutorial_title': 'チュートリアル',
        'dialog_faq_title': 'FAQ',
        'dialog_about_title': 'このツールについて',
        'dialog_settings_title': '設定',

        'update_mirror_v4': 'IPv4ミラー',
        'update_mirror_v6': 'IPv4/IPv6ミラー',


        # 設定
        'settings_language': 'インターフェース言語',
        'settings_debug': 'デバッグモード',
        'settings_debug_hint': '有効にするとユーザーデータディレクトリの logs フォルダにデバッグログを生成',
        'settings_confirm_exit': '終了時に確認ダイアログを表示',
        'settings_confirm_exit_hint': 'プログラム終了時に確認ダイアログが表示されます',
        'settings_other': 'その他の設定',
        'settings_data_dir': 'データフォルダ',
        'settings_open_data_dir': 'データフォルダを開く',
        'msg_data_dir_open_fail': 'データフォルダを開けませんでした。手動で移動してください：\n{}',
        'msg_data_migrated': '旧バージョンのフォルダから移行しました：{}',
        'settings_saved': '設定を保存しました',
        'settings_about': 'このツールについて',
        'settings_about_btn': 'このツールについて',
        'settings_nav_general': '一般',
        'settings_nav_data': 'データ',
        'settings_nav_about': 'このツール',
        'settings_confirm_exit_desc': '誤って終了しないよう、閉じる前に確認します。',
        'settings_about_author': '作者：OatmeaILL',
        'settings_restart_hint': '言語変更は再起動後に完全反映されます',
        'settings_btn_save': '保存',
        'settings_btn_close': '閉じる',
        'settings_restart_now': '言語が変更されました。再起動が必要です。\n今すぐ再起動しますか？',
        'settings_restart_title': '再起動が必要',
        'settings_debug_restarted': 'デバッグモード設定を保存しました。再起動後に有効になります',

        # ウィンドウキャプチャ
        'capture_confirm_title': 'ゲームウィンドウ確認',
        'capture_confirm_text': '<b>タイトル:</b> {}<br><b>プロセス:</b> {}<br><b>PID:</b> {}<br><b>HWND:</b> {}<br><br>このウィンドウをゲームウィンドウとして使用しますか？',
        'capture_pid_label': '(PID: {})',

        # デバッグパネル
        'debug_resize_title': '【デバッグ】ウィンドウ解像度テスト',
        'debug_label_w': '幅:',
        'debug_label_h': '高:',
        'debug_label_scale': '倍率%:',
        'debug_btn_apply': '適用',
        'debug_resize_log': '[デバッグ] ウィンドウを {}x{} にリサイズ (元 {}x{} @ {}%)',
        'debug_resize_fail': '[デバッグ] ウィンドウリサイズ失敗',
    },
}


# ============================================================
# CARD_STEPS / AVATAR_STEPS 三语版本
# action 配置从 constants.py 导入，这里只提供 text/hint
# ============================================================

_CARD_STEP_ACTIONS = [
    None,
    ('resize', 500, 2000, 100),
    ('resize', 500, 5735, 20),
    ('resize', 500, 5735, 100),
    ('resize', 1600, 900, 100),
]

_AVATAR_STEP_ACTIONS = [
    None,
    ('resize', 545, 2152, 100),
    None,
    ('resize', 1600, 900, 100),
]


def _build_steps(texts, actions):
    assert len(texts) == len(actions), f"steps/actions length mismatch: {len(texts)} vs {len(actions)}"
    result = []
    for text_info, action in zip(texts, actions):
        step = {
            'text': text_info['text'],
            'hint': text_info['hint'],
            'hint_color': text_info.get('hint_color', 'green'),
            'action': action,
        }
        result.append(step)
    return result


_CARD_STEPS_TEXTS = {
    'zh': [
        {'text': '1.进入协会并站在拍照点位。', 'hint': '完成后点击「下一步」进入下一步。', 'hint_color': 'green'},
        {'text': '2.选中"拍名片"后按F进入界面。在角色动作中选择「坐下」坐下后点击暂停动作。随后在背景中选中我们要自定义的图片。', 'hint': '完成后点击「下一步」进入下一步。', 'hint_color': 'green'},
        {'text': '3.游戏窗口变得更细长后，回到游戏，拖动鼠标将橙色的摄像框向上拖到最顶端。', 'hint': '完成后点击「下一步」进入下一步。', 'hint_color': 'green'},
        {'text': '4.游戏窗口分辨率发生变化后，再次手动上下随意拖动一下橙色摄像框，<span style="color:#C42B1C;">否则名片会无法正常显示。</span>拖动完毕后按 Z 或 V 键拍照。', 'hint': '完成后点击「下一步」进入下一步。', 'hint_color': 'green'},
        {'text': '5.名片已更改完毕。点击确认上传即可。', 'hint': '完成后点击「下一步」完成流程。', 'hint_color': 'green'},
    ],
    'en': [
        {'text': '1. Enter the guild and stand at the photo spot.', 'hint': 'Click "Next" when done.', 'hint_color': 'green'},
        {'text': '2. Select "Take Profile Card", press F to enter. Choose the "Sit" pose and pause it. Then select the background image to customize.', 'hint': 'Click "Next" when done.', 'hint_color': 'green'},
        {'text': '3. After the window becomes tall and narrow, go back to the game and drag the orange camera frame to the very top.', 'hint': 'Click "Next" when done.', 'hint_color': 'green'},
        {'text': '4. After the resolution changes, <span style="color:#C42B1C;">manually drag the orange camera frame up and down a bit, otherwise the card will not display correctly.</span> Then press Z or V to take a photo.', 'hint': 'Click "Next" when done.', 'hint_color': 'green'},
        {'text': '5. Card replacement is complete. Click confirm to upload.', 'hint': 'Click "Next" to finish.', 'hint_color': 'green'},
    ],
    'ja': [
        {'text': '1. ギルドに入り、撮影スポットに立つ。', 'hint': '完了したら「次へ」をクリック。', 'hint_color': 'green'},
        {'text': '2. 「プロフィールカード撮影」を選択し、Fキーで入力。「座る」ポーズを選択して一時停止。カスタマイズしたい背景画像を選択。', 'hint': '完了したら「次へ」をクリック。', 'hint_color': 'green'},
        {'text': '3. ウィンドウが細長くなったら、ゲームに戻り、オレンジ色の撮影フレームを一番上までドラッグ。', 'hint': '完了したら「次へ」をクリック。', 'hint_color': 'green'},
        {'text': '4. 解像度が変更されたら、<span style="color:#C42B1C;">オレンジ色の撮影フレームを上下にドラッグしてください。そうしないとカードが正しく表示されません。</span>その後 Z または V キーで撮影。', 'hint': '完了したら「次へ」をクリック。', 'hint_color': 'green'},
        {'text': '5. 名刺の変更が完了しました。アップロードを確認してください。', 'hint': '「次へ」をクリックして完了。', 'hint_color': 'green'},
    ],
}

_AVATAR_STEPS_TEXTS = {
    'zh': [
        {'text': '1.进入协会并站在拍照点位。', 'hint': '完成后点击「下一步」进入下一步。', 'hint_color': 'green'},
        {'text': '2.选中"拍头像"后按F进入界面。在角色动作中选择「坐下」坐下后点击暂停动作。随后在背景中选中我们要自定义的图片。', 'hint': '完成后点击「下一步」进入下一步。', 'hint_color': 'green'},
        {'text': '3.拖动橙色摄像框到合适的位置后，按 Z 或 V 键拍照。', 'hint': '完成后点击「下一步」进入下一步。', 'hint_color': 'green'},
        {'text': '4.头像已更改完毕。点击确认上传即可。', 'hint': '完成后点击「下一步」完成流程。', 'hint_color': 'green'},
    ],
    'en': [
        {'text': '1. Enter the guild and stand at the photo spot.', 'hint': 'Click "Next" when done.', 'hint_color': 'green'},
        {'text': '2. Select "Take Avatar", press F to enter. Choose the "Sit" pose and pause it. Then select the background image to customize.', 'hint': 'Click "Next" when done.', 'hint_color': 'green'},
        {'text': '3. Drag the orange camera frame to the desired position, then press Z or V to take a photo.', 'hint': 'Click "Next" when done.', 'hint_color': 'green'},
        {'text': '4. Avatar replacement is complete. Click confirm to upload.', 'hint': 'Click "Next" to finish.', 'hint_color': 'green'},
    ],
    'ja': [
        {'text': '1. ギルドに入り、撮影スポットに立つ。', 'hint': '完了したら「次へ」をクリック。', 'hint_color': 'green'},
        {'text': '2. 「アバター撮影」を選択し、Fキーで入力。「座る」ポーズを選択して一時停止。カスタマイズしたい背景画像を選択。', 'hint': '完了したら「次へ」をクリック。', 'hint_color': 'green'},
        {'text': '3. オレンジ色の撮影フレームを適切な位置にドラッグし、Z または V キーで撮影。', 'hint': '完了したら「次へ」をクリック。', 'hint_color': 'green'},
        {'text': '4. アバターの変更が完了しました。アップロードを確認してください。', 'hint': '「次へ」をクリックして完了。', 'hint_color': 'green'},
    ],
}


_CARD_STEPS = {
    lang: _build_steps(texts, _CARD_STEP_ACTIONS)
    for lang, texts in _CARD_STEPS_TEXTS.items()
}

_AVATAR_STEPS = {
    lang: _build_steps(texts, _AVATAR_STEP_ACTIONS)
    for lang, texts in _AVATAR_STEPS_TEXTS.items()
}


# ============================================================
# EULA / Tutorial / FAQ / About HTML 三语版本
# ============================================================

_EULA_TEMPLATES = {
    'zh': (
        "<h3>用户协议</h3><hr>"
        "<p>本工具仅供交流与学习使用，原理为修改本地游戏文件，"
        "可能导致游戏损坏、数据异常，并存在封号风险。<br>"
        "请自行决定是否使用，作者不对任何后果负责。</p>"
        "<p style='color:#C42B1C;'><b>程序版本为v{version} 可能存在漏洞，若发现漏洞可以拷打麦片。</b></p>"
    ),
    'en': (
        "<h3>User Agreement</h3><hr>"
        "<p>This tool is for learning and communication purposes only. "
        "It modifies local game files, which may cause game corruption, "
        "data anomalies, and account suspension risk.<br>"
        "Use at your own risk. The author assumes no responsibility.</p>"
        "<p style='color:#C42B1C;'><b>Version v{version} may have bugs. Report any issues to the author.</b></p>"
    ),
    'ja': (
        "<h3>利用規約</h3><hr>"
        "<p>このツールは学習・交流目的のみです。ローカルゲームファイルを変更するため、"
        "ゲームの破損、データ異常、アカウント停止のリスクがあります。<br>"
        "自己責任でご使用ください。作者は一切の責任を負いません。</p>"
        "<p style='color:#C42B1C;'><b>バージョン v{version} にはバグがある可能性があります。問題があれば報告してください。</b></p>"
    ),
}


_TUTORIAL_HTML = {
    'zh': """
<h2 style="color:#111827;">使用教程</h2>
<p style="color:#6B7280; font-size:11px;">按以下四步完成名片 / 头像更换；<span style="color:#0067C0;"><b>蓝色文字</b></span> 为界面按钮或选项名称。</p>

<h3><span style="color:#0067C0;">01</span>&nbsp;&nbsp;选择游戏目录</h3>
<p>点击 <span style="color:#0067C0;"><b>选择目录</b></span>，选中游戏安装文件夹，程序会自动定位数据包。</p>
<p style="color:#6B7280; font-size:11px;">示例路径：<span style="background-color:#EEF2F7;">D:\\WeGameApps\\rail_apps\\STAR RESONANSE(2001991)</span></p>

<h3><span style="color:#0067C0;">02</span>&nbsp;&nbsp;查找资源</h3>
<ol>
<li>点击 <span style="color:#0067C0;"><b>扫描数据包</b></span>，等待扫描完成。</li>
<li>点击 <span style="color:#0067C0;"><b>开始查找</b></span>，程序会搜索名片与头像贴图。</li>
<li>结果在下方表格中自动分配为 <b>名片</b> 和 <b>头像</b>；如需修改，选中一行后点击 <span style="color:#0067C0;"><b>设为名片</b></span> 或 <span style="color:#0067C0;"><b>设为头像</b></span>（名片、头像各只能设置一个数据包）。</li>
</ol>

<h3><span style="color:#0067C0;">03</span>&nbsp;&nbsp;编辑图片</h3>
<table width="100%" cellspacing="0" cellpadding="8" bgcolor="#FDECEA"><tr><td><b style="color:#C42B1C;">注意：请先启动游戏并进入协会，再进行本步骤，否则加载页面会卡死。</b></td></tr></table>
<p>切换到 <span style="color:#0067C0;"><b>编辑图片</b></span> 选项卡：</p>
<ol>
<li><b>导入：</b>点击 <span style="color:#0067C0;"><b>选择名片</b></span> 或 <span style="color:#0067C0;"><b>选择头像</b></span> 选择图片。</li>
<li><b>调整选框：</b>拖动蓝框内部移动选框；拖动框外平移图片；方向键微调 1px（Shift + 方向键 10px）；滚轮或缩放滑块调整选框大小。</li>
<li><b>调色：</b>调整亮度、对比度、饱和度、色温，<b>R / - / +</b> 可微调；<span style="color:#0067C0;"><b>复位图片</b></span> 重置位置与缩放，<span style="color:#0067C0;"><b>重置图片</b></span> 恢复调色参数。</li>
<li><b>对齐游戏内色调</b>（默认开启）：写入前自动做反向色彩补偿，抵消游戏内偏色与明暗变化；取消勾选则写入原图，便于对比。</li>
<li><b>效果预览：</b>点击 <span style="color:#0067C0;"><b>效果预览</b></span> 离线查看游戏内效果（左：处理后源图，中：写入贴图，右：预测效果），可调 Bloom / 高光上限并保存图片，不消耗拍照道具。</li>
<li><b>预设：</b><span style="color:#0067C0;"><b>保存为预设</b></span> 保存当前裁剪与调色（不含原始大图）；在下拉框中选中预设会立即载入（也可点 <span style="color:#0067C0;"><b>载入预设</b></span> 重新载入）；<span style="color:#0067C0;"><b>删除预设</b></span> 清理；悬停预设可在右下角预览。</li>
<li><b>确认：</b>点击右下角预览框可看大图；点击 <span style="color:#0067C0;"><b>确认裁剪</b></span> 保存裁剪结果，再点 <span style="color:#0067C0;"><b>下一步</b></span>。</li>
</ol>

<h3><span style="color:#0067C0;">04</span>&nbsp;&nbsp;更换操作</h3>
<table width="100%" cellspacing="0" cellpadding="8" bgcolor="#FDECEA"><tr><td><b style="color:#C42B1C;">开始前：游戏必须为窗口模式；先启动游戏、进入协会并站到拍照点。</b></td></tr></table>
<p>切换到 <span style="color:#0067C0;"><b>更换操作</b></span> 选项卡：</p>
<ol>
<li>确认游戏状态为绿色 <span style="color:#0C650C;"><b>已连接</b></span>。未检测到（台服 / 日服 / 国际服等）：点 <span style="color:#0067C0;"><b>手动捕获游戏窗口</b></span>，再点击游戏窗口；仍无效则以管理员身份运行本程序。</li>
<li>点击 <span style="color:#0067C0;"><b>开始更换名片</b></span> 或 <span style="color:#0067C0;"><b>开始更换头像</b></span>。</li>
<li>按界面提示逐步操作，每完成一步点击 <span style="color:#0067C0;"><b>下一步</b></span>；程序会自动调整游戏窗口大小。</li>
</ol>

<h3>注意事项</h3>
<ul>
<li>替换过程中不要切换场景或关闭游戏。</li>
<li>提交前先用 <span style="color:#0067C0;"><b>效果预览</b></span> 确认效果，避免浪费拍照道具。</li>
<li>出现异常可点击 <span style="color:#0067C0;"><b>还原</b></span> 恢复原文件；退出程序时会自动还原备份。</li>
</ul>
""",
    'en': """
<h2 style="color:#111827;">Tutorial</h2>
<p style="color:#6B7280; font-size:11px;">Four steps to replace your card / avatar. <span style="color:#0067C0;"><b>Blue text</b></span> marks buttons and options in the app.</p>

<h3><span style="color:#0067C0;">01</span>&nbsp;&nbsp;Select Game Folder</h3>
<p>Click <span style="color:#0067C0;"><b>Select Dir</b></span> and choose the game installation folder; the app locates the packages automatically.</p>
<p style="color:#6B7280; font-size:11px;">Example: <span style="background-color:#EEF2F7;">...\\Steam\\steamapps\\common\\Star Resonance</span></p>

<h3><span style="color:#0067C0;">02</span>&nbsp;&nbsp;Find Resources</h3>
<ol>
<li>Click <span style="color:#0067C0;"><b>Scan Packages</b></span> and wait until scanning finishes.</li>
<li>Click <span style="color:#0067C0;"><b>Start Search</b></span> to search for card and avatar textures.</li>
<li>Results appear in the table and are auto-assigned to <b>Card</b> and <b>Avatar</b>. To change, select a row and click <span style="color:#0067C0;"><b>Set as Card</b></span> or <span style="color:#0067C0;"><b>Set as Avatar</b></span> (one package each).</li>
</ol>

<h3><span style="color:#0067C0;">03</span>&nbsp;&nbsp;Edit Image</h3>
<table width="100%" cellspacing="0" cellpadding="8" bgcolor="#FDECEA"><tr><td><b style="color:#C42B1C;">Important: launch the game and enter the guild BEFORE this step, or the loading screen will freeze.</b></td></tr></table>
<p>Switch to the <span style="color:#0067C0;"><b>Edit Image</b></span> tab:</p>
<ol>
<li><b>Import:</b> click <span style="color:#0067C0;"><b>Card</b></span> or <span style="color:#0067C0;"><b>Avatar</b></span> to choose an image.</li>
<li><b>Selection box:</b> drag inside the blue box to move it; drag outside to pan the image; arrow keys nudge 1px (Shift + arrows 10px); wheel or zoom slider resizes the box.</li>
<li><b>Color:</b> adjust brightness, contrast, saturation and temperature; use <b>R / - / +</b> for fine steps. <span style="color:#0067C0;"><b>Reset Pos</b></span> resets position and zoom, <span style="color:#0067C0;"><b>Reset Img</b></span> restores color settings.</li>
<li><b>Match tone</b> (on by default): pre-compensates the image to cancel in-game color shift and tone changes; uncheck to write the raw image for comparison.</li>
<li><b>Preview:</b> click <span style="color:#0067C0;"><b>Preview</b></span> to check the in-game result offline (left: processed source, middle: written texture, right: predicted result). Tune Bloom / highlight limit and save images without using photo items.</li>
<li><b>Presets:</b> <span style="color:#0067C0;"><b>Save preset</b></span> stores the current crop and color settings (without the original large image); selecting a preset in the list loads it immediately (or click <span style="color:#0067C0;"><b>Load preset</b></span> to reload it); <span style="color:#0067C0;"><b>Delete preset</b></span> removes it; hover a preset to preview it at bottom right.</li>
<li><b>Confirm:</b> click the bottom-right preview box for a large view; click <span style="color:#0067C0;"><b>Confirm Crop</b></span> to save the crop, then <span style="color:#0067C0;"><b>Next</b></span>.</li>
</ol>

<h3><span style="color:#0067C0;">04</span>&nbsp;&nbsp;Apply Changes</h3>
<table width="100%" cellspacing="0" cellpadding="8" bgcolor="#FDECEA"><tr><td><b style="color:#C42B1C;">Before starting: the game must be in windowed mode; launch it, enter the guild and stand at the photo spot.</b></td></tr></table>
<p>Switch to the <span style="color:#0067C0;"><b>Apply Changes</b></span> tab:</p>
<ol>
<li>Make sure the status is green <span style="color:#0C650C;"><b>Connected</b></span>. If not detected (TW / JP / international servers), click <span style="color:#0067C0;"><b>Capture Game Window</b></span> and then click the game window; if that fails, run the app as administrator.</li>
<li>Click <span style="color:#0067C0;"><b>Replace Card</b></span> or <span style="color:#0067C0;"><b>Replace Avatar</b></span>.</li>
<li>Follow the prompts and click <span style="color:#0067C0;"><b>Next</b></span> after each step; the app resizes the game window automatically.</li>
</ol>

<h3>Notes</h3>
<ul>
<li>Do not switch scenes or close the game during replacement.</li>
<li>Use <span style="color:#0067C0;"><b>Preview</b></span> before submitting to avoid wasting photo items.</li>
<li>If anything goes wrong, click <span style="color:#0067C0;"><b>Restore</b></span> to recover original files; backups are restored automatically on exit.</li>
</ul>
""",
    'ja': """
<h2 style="color:#111827;">チュートリアル</h2>
<p style="color:#6B7280; font-size:11px;">次の 4 ステップで名刺 / アバターを変更します。<span style="color:#0067C0;"><b>青色の文字</b></span> は画面のボタンや項目名です。</p>

<h3><span style="color:#0067C0;">01</span>&nbsp;&nbsp;ゲームフォルダを選択</h3>
<p><span style="color:#0067C0;"><b>ディレクトリ選択</b></span> をクリックし、ゲームのインストールフォルダを選びます（データパッケージは自動検出されます）。</p>
<p style="color:#6B7280; font-size:11px;">例：<span style="background-color:#EEF2F7;">...\\Steam\\steamapps\\common\\Star Resonance</span></p>

<h3><span style="color:#0067C0;">02</span>&nbsp;&nbsp;リソースを検索</h3>
<ol>
<li><span style="color:#0067C0;"><b>パッケージスキャン</b></span> をクリックし、完了まで待ちます。</li>
<li><span style="color:#0067C0;"><b>検索開始</b></span> をクリックすると、名刺とアバターのテクスチャを検索します。</li>
<li>結果は下の表に表示され、<b>名刺</b> と <b>アバター</b> に自動割り当てされます。変更する場合は行を選び、<span style="color:#0067C0;"><b>名刺に設定</b></span> または <span style="color:#0067C0;"><b>アバターに設定</b></span> をクリックします（それぞれ 1 つのみ）。</li>
</ol>

<h3><span style="color:#0067C0;">03</span>&nbsp;&nbsp;画像を編集</h3>
<table width="100%" cellspacing="0" cellpadding="8" bgcolor="#FDECEA"><tr><td><b style="color:#C42B1C;">注意：先にゲームを起動してギルドに入ってからこの手順を行ってください。そうしないとロード画面がフリーズします。</b></td></tr></table>
<p><span style="color:#0067C0;"><b>画像編集</b></span> タブに切り替えます：</p>
<ol>
<li><b>読み込み：</b><span style="color:#0067C0;"><b>名刺</b></span> または <span style="color:#0067C0;"><b>アバター</b></span> をクリックして画像を選択します。</li>
<li><b>選択枠：</b>青い枠の内側をドラッグすると枠が移動し、外側をドラッグすると画像が移動します。方向キーで 1px（Shift + 方向キーで 10px）、ホイールまたはズームスライダーで枠のサイズを調整します。</li>
<li><b>色調整：</b>明るさ・コントラスト・彩度・色温度を調整し、<b>R / - / +</b> で微調整できます。<span style="color:#0067C0;"><b>位置を戻す</b></span> で位置とズーム、<span style="color:#0067C0;"><b>画像を戻す</b></span> で色設定を初期化します。</li>
<li><b>色味補正</b>（既定でオン）：書き込み前に逆補正を行い、ゲーム内の色ずれや明暗の変化を打ち消します。オフにすると原図をそのまま書き込みます。</li>
<li><b>プレビュー：</b><span style="color:#0067C0;"><b>プレビュー</b></span> でゲーム内の結果をオフライン確認できます（左：処理後の元画像、中央：書き込むテクスチャ、右：予測結果）。Bloom / ハイライト上限の調整や画像保存が可能で、撮影アイテムは消費しません。</li>
<li><b>プリセット：</b><span style="color:#0067C0;"><b>保存</b></span> で現在の切り抜きと色設定を保存し（元の大容量画像は含みません）、一覧で選ぶとすぐに読み込まれます（<span style="color:#0067C0;"><b>読み込み</b></span> で再読み込みも可能）。<span style="color:#0067C0;"><b>削除</b></span> で削除できます。項目にカーソルを合わせると右下にプレビューが表示されます。</li>
<li><b>確定：</b>右下のプレビュー枠をクリックすると拡大表示できます。<span style="color:#0067C0;"><b>切り抜き確定</b></span> で保存し、<span style="color:#0067C0;"><b>次へ</b></span> をクリックします。</li>
</ol>

<h3><span style="color:#0067C0;">04</span>&nbsp;&nbsp;交換作業</h3>
<table width="100%" cellspacing="0" cellpadding="8" bgcolor="#FDECEA"><tr><td><b style="color:#C42B1C;">開始前に：ゲームはウィンドウモードにしてください。ゲームを起動し、ギルドに入って撮影スポットに立ちます。</b></td></tr></table>
<p><span style="color:#0067C0;"><b>交換作業</b></span> タブに切り替えます：</p>
<ol>
<li>状態が緑色の <span style="color:#0C650C;"><b>接続済み</b></span> であることを確認します。未検出の場合（台湾・日本・国際サーバーなど）は <span style="color:#0067C0;"><b>ゲームウィンドウをキャプチャ</b></span> をクリックしてゲームウィンドウを選択します。失敗する場合は管理者として実行してください。</li>
<li><span style="color:#0067C0;"><b>名刺を交換</b></span> または <span style="color:#0067C0;"><b>アバターを交換</b></span> をクリックします。</li>
<li>画面の指示に従い、各ステップ完了後に <span style="color:#0067C0;"><b>次へ</b></span> をクリックします。ゲームウィンドウのサイズは自動調整されます。</li>
</ol>

<h3>注意事項</h3>
<ul>
<li>交換中はシーンを切り替えたりゲームを閉じたりしないでください。</li>
<li>提出前に <span style="color:#0067C0;"><b>プレビュー</b></span> で確認し、撮影アイテムの無駄を防ぎましょう。</li>
<li>問題が発生した場合は <span style="color:#0067C0;"><b>復元</b></span> で元のファイルに戻せます。終了時にもバックアップは自動復元されます。</li>
</ul>
""",
}


_FAQ_HTML = {
    'zh': """
<h2>常见问题 FAQ</h2>
<hr>
<p><b>Q. 为什么图片能选择的位置那么小？</b><br>
A. 因为要适配星痕共鸣的名片大小。请你选一张基础分辨率没那么大的图片进行替换。</p>

<p><b>Q. 为什么查找的进度条这么慢？</b><br>
A. 使用的是适用性很高的自搜索方法寻找替换的文件。优点是游戏更新也不影响使用、国际服、港澳台服也适配。缺点是依赖CPU、内存、磁盘性能。</p>

<p><b>Q. 为什么替换时窗口分辨率没有改变？</b><br>
A. 请在开始前先手动将全屏的游戏窗口改为窗口化。或尝试以管理员权限启动本程序。</p>

<p><b>Q. 为什么进度条卡45%？</b><br>
A. 请不要替换文件之后再启动游戏/切换场景。请先进入协会，再进行文件的替换。</p>

<p><b>Q. 游戏出问题了！闪退/游戏内有诡异现象（如建模消失等）</b><br>
A. 可能是替换后还原功能出问题了，请在WEGAME手动点击修复游戏尝试修复。</p>

<p><b>Q. 为什么替换出来的名片拍出来是灰色的？</b><br>
A. 未在向上拖动完橙色取相框后的下一步再次上下拖动一下取相框，请认真看提示。</p>

<p><b>Q. 为什么替换后游戏内偏亮/偏色，或者白底图过曝？</b><br>
A. 游戏会对名片和头像做额外的后处理（Bloom 泛光、色彩分级、高光压缩），所以原图直接写进去会变样。程序现在默认勾选「对齐游戏内色调」，写入前会做反向补偿；如果仍有偏差，可以点「效果预览」对比预测效果后再重新裁剪替换。</p>

<p><b>Q. 国服之外的比如国际服、港澳台服可以使用吗？</b><br>
A. 理论上是没问题，可以试试，有问题就找我反馈。</p>

<p><b>Q. 替换/写入失败怎么办？常见原因和处理方法</b><br>
A. 失败时程序会自动尝试从备份还原已改动的文件，可对照日志提示处理：<br>
· 权限不足/文件被占用：先完全退出游戏（包括 WeGame 等后台进程），再以管理员身份运行本程序重试。<br>
· 磁盘空间不足：清理游戏所在磁盘和系统盘（备份目录）空间后重试。<br>
· 备份失败：检查 %LOCALAPPDATA%\\SRProfileCustomizer\\bak 是否可写、磁盘是否已满。<br>
· 数据包解析失败/找不到贴图：游戏更新后资源可能变化，请重新「扫描数据包」并「开始查找」；仍失败可用 WeGame 修复游戏。<br>
· 贴图写入/打包失败：确认使用最新版本（1.1.2 已修复打包版缺少运行文件导致的写入失败）；将程序加入杀毒软件白名单后重试。<br>
· 提示回滚失败：备份仍保留在 %LOCALAPPDATA%\\SRProfileCustomizer\\bak，可点击「还原」或手动把备份覆盖回游戏目录，也可用 WeGame 修复游戏。</p>

<p><b>Q. 新版本用不了，想回退到以前能正常使用的旧版本？</b><br>
A. 先点击「还原」恢复游戏原始文件，再到 GitHub Releases（或网盘）下载之前能正常使用的历史版本 exe 直接运行即可；若旧版本无法自动读取现有配置，重新选择游戏目录并扫描数据包即可。</p>
""",
    'en': """
<h2>FAQ</h2>
<hr>
<p><b>Q. Why is the image selection area so small?</b><br>
A. It must fit the BPSR card size. Choose an image with smaller base resolution.</p>

<p><b>Q. Why is the search progress bar so slow?</b><br>
A. The program uses a self-search method that works after game updates and supports all servers. Speed depends on CPU, memory, and disk performance.</p>

<p><b>Q. Why doesn't the window resolution change during replacement?</b><br>
A. Switch the game from fullscreen to windowed mode before starting. Or try running as administrator.</p>

<p><b>Q. Why is the progress bar stuck at 45%?</b><br>
A. Do not launch the game or switch scenes after replacing files. Enter the guild first, then replace.</p>

<p><b>Q. The game is broken! Crashes or missing models?</b><br>
A. The restore function may have failed. Manually repair the game through Steam or your game launcher.</p>

<p><b>Q. Why is the card photo gray?</b><br>
A. You didn't drag the orange camera frame up and down in Step 4. Follow the instructions carefully.</p>

<p><b>Q. Why does the result look brighter, shifted in color, or blown out on white backgrounds?</b><br>
A. The game applies extra post-processing to cards and avatars (Bloom, color grading, highlight compression), so raw images change on screen. "Match tone" is now enabled by default and pre-compensates the image before writing. If it still looks off, use "Preview" to compare the predicted result before cropping and replacing again.</p>

<p><b>Q. Can I use this on international, TW, HK/Macau servers?</b><br>
A. Theoretically yes. Try it and report any issues.</p>

<p><b>Q. Replacement/writing failed. What are the common causes and fixes?</b><br>
A. On failure the tool automatically tries to restore modified files from backup. Check the log and try the following:<br>
· Permission denied / file in use: fully exit the game (including launcher background processes), then run this tool as administrator and retry.<br>
· Not enough disk space: free up space on the game drive and the system drive (backup folder), then retry.<br>
· Backup failed: make sure %LOCALAPPDATA%\\SRProfileCustomizer\\bak is writable and the disk is not full.<br>
· Package parse failed / texture not found: game updates may change resources. Click "Scan Packages" and "Start Search" again; if it still fails, repair the game in WeGame.<br>
· Texture write/pack failed: make sure you are using the latest version (1.1.2 fixed the missing runtime file in the packaged build); add the tool to your antivirus whitelist and retry.<br>
· Rollback failed: the backup is still kept in %LOCALAPPDATA%\\SRProfileCustomizer\\bak. Click "Restore", or manually copy the backup back into the game folder, or repair the game in WeGame.</p>

<p><b>Q. The new version does not work for me. How do I go back to an older version that worked?</b><br>
A. Click "Restore" first to revert the game files, then download a previously working version from GitHub Releases (or the mirror) and run it directly. If the old version cannot read the current configuration automatically, just select the game folder and scan packages again.</p>
""",
    'ja': """
<h2>よくある質問</h2>
<hr>
<p><b>Q. 画像の選択範囲がとても小さいのはなぜ？</b><br>
A. 星痕共鳴のカードサイズに合わせる必要があるためです。解像度が小さめの画像を選んでください。</p>

<p><b>Q. 検索の進行状況がとても遅いのはなぜ？</b><br>
A. ゲームアップデート後も使用可能で、全サーバーに対応した自己検索方式を使用しています。速度はCPU、メモリ、ディスク性能に依存します。</p>

<p><b>Q. 交換時にウィンドウ解像度が変わらないのはなぜ？</b><br>
A. 開始前にゲームをフルスクリーンからウィンドウモードに切り替えてください。または管理者として実行してください。</p>

<p><b>Q. 進行状況バーが45%で止まるのはなぜ？</b><br>
A. ファイル置換後にゲームを起動したりシーンを切り替えたりしないでください。先にギルドに入ってから置換してください。</p>

<p><b>Q. ゲームが壊れた！クラッシュやモデル消失？</b><br>
A. 復元機能に問題があった可能性があります。Steamやゲームランチャーで手動修復してください。</p>

<p><b>Q. カード写真がグレーになるのはなぜ？</b><br>
A. ステップ4でオレンジ色の撮影フレームを上下にドラッグしていません。指示に従ってください。</p>

<p><b>Q. 置換後に明るすぎる・色がおかしい・白背景が白飛びするのはなぜ？</b><br>
A. ゲームは名刺とアバターに追加の後処理（Bloom、カラーグレーディング、ハイライト圧縮）を適用するため、原図をそのまま書き込むと見た目が変わります。現在は「色味補正」が既定でオンになっており、書き込み前に逆補正を行います。それでもずれる場合は「プレビュー」で予測結果を確認してから切り抜き直してください。</p>

<p><b>Q. 国際サーバーや台湾、香港/澳門サーバーでも使えますか？</b><br>
A. 理論上は可能です。試して問題があれば報告してください。</p>

<p><b>Q. 置換/書き込みに失敗しました。よくある原因と対処法は？</b><br>
A. 失敗時は変更したファイルをバックアップから自動復元します。ログの内容を確認して以下をお試しください：<br>
・権限不足/ファイル使用中：ゲーム（ランチャーのバックグラウンドプロセスを含む）を完全に終了し、管理者として実行してから再試行してください。<br>
・ディスク容量不足：ゲームのドライブとシステムドライブ（バックアップ先）の空き容量を確保してから再試行してください。<br>
・バックアップ失敗：%LOCALAPPDATA%\\SRProfileCustomizer\\bak に書き込めるか、ディスクが満杯でないか確認してください。<br>
・パッケージ解析失敗/テクスチャが見つからない：ゲーム更新でリソースが変わった可能性があります。「パッケージスキャン」と「検索開始」をやり直してください。それでも失敗する場合は WeGame でゲームを修復してください。<br>
・テクスチャ書き込み/パッケージング失敗：最新版を使用しているか確認してください（1.1.2 でパッケージ版に不足していたランタイムファイルを修正済み）。セキュリティソフトの除外設定に追加してから再試行してください。<br>
・ロールバック失敗：バックアップは %LOCALAPPDATA%\\SRProfileCustomizer\\bak に残っています。「復元」をクリックするか、手動でバックアップをゲームフォルダに戻すか、WeGame でゲームを修復してください。</p>

<p><b>Q. 新しいバージョンが使えないので、以前正常に使えていた旧バージョンに戻したい</b><br>
A. まず「復元」をクリックしてゲームの元のファイルに戻し、GitHub Releases（またはミラー）から以前正常に使えていたバージョンの exe をダウンロードして直接実行してください。旧バージョンが現在の設定を自動で読み込めない場合は、ゲームフォルダを選択してパッケージを再スキャンしてください。</p>
""",
}


_ABOUT_HTML = {
    'zh': """
<h2>关于</h2>
<hr>
<p><b>麦麦子名片头像修改工具</b></p>
<p>作者：麦片</p>
<p>GitHub：<a href="https://github.com/OatmeaILL" style="color: #0067C0;">https://github.com/OatmeaILL</a></p>
<br>
<p style="font-size: 14px; color: #9D5D00;">
<b>作者本人8级活跃协会【瑝珑】，编号40384，<br>
交流群150+，收人拉！！<br>
进群咨询、获取最新版本！！！</b></p>
<hr>
<p style="font-size: 11px; color: #8A8A8A;">
<b>免责声明</b><br>
本工具仅供交流与学习使用，完全免费，禁止任何形式的倒卖，<br>
原理为修改本地游戏文件，可能导致游戏损坏、数据异常，并存在封号风险。<br>
请自行决定是否使用，作者不对任何后果负责。</p>
""",
    'en': """
<h2>About</h2>
<hr>
<p><b>Maimai BPSR Profile &amp; Avatar Customizer</b></p>
<p>Author: OatmeaILL</p>
<p>GitHub: <a href="https://github.com/OatmeaILL" style="color: #0067C0;">https://github.com/OatmeaILL</a></p>
<br>
<p style="font-size: 14px; color: #9D5D00;">
<b>Level 8 active guild【瑝珑】, ID: 40384<br>
Join the community for support and latest versions!</b></p>
<hr>
<p style="font-size: 11px; color: #8A8A8A;">
<b>Disclaimer</b><br>
This tool is for learning and communication purposes only. It is completely free.<br>
Reselling is strictly prohibited. It modifies local game files, which may cause<br>
game corruption, data anomalies, and account suspension risk.<br>
Use at your own risk. The author assumes no responsibility.</p>
""",
    'ja': """
<h2>このツールについて</h2>
<hr>
<p><b>麦麦子 BPSR 名刺・アバター変更ツール</b></p>
<p>作者：OatmeaILL</p>
<p>GitHub：<a href="https://github.com/OatmeaILL" style="color: #0067C0;">https://github.com/OatmeaILL</a></p>
<br>
<p style="font-size: 14px; color: #9D5D00;">
<b>レベル8アクティブギルド【瑝珑】、ID: 40384<br>
コミュニティに参加してサポートと最新バージョンを入手！</b></p>
<hr>
<p style="font-size: 11px; color: #8A8A8A;">
<b>免責事項</b><br>
このツールは学習・交流目的のみです。完全無料で、転売は固く禁止します。<br>
ローカルゲームファイルを変更するため、ゲームの破損、データ異常、<br>
アカウント停止のリスクがあります。<br>
自己責任でご使用ください。作者は一切の責任を負いません。</p>
""",
}
