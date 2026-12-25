# -*- coding: utf-8 -*-
"""游戏内色彩补偿（名片/头像）。

拍名片/拍头像走的是 UnrealScene `unrealscene_backdrop_season_01`，背景贴图会经过该场景的
Volume 后处理（色调曲线 + 跨通道混色 + Bloom），与相机直出不同；直接写入裁剪图会导致
游戏内偏色、高光压缩、过曝感。

本模块内置：
  1) 17x17x17 的逆补偿 3D LUT（中性色用欧氏逆变换，彩色用 Lab 色域映射，避免高光偏灰）
  2) 6x6x6 的正向点态 LUT
  3) 近似 Bloom 模型（线性光空间、亮部阈值 + 高斯扩散）
  4) 逐像素在“点态补偿”与“Bloom 反演补偿”之间择优（用正向模型预测后选误差更小者）

流程：期望输出 -> 点态逆 LUT 得 U；再按线性光空间扣除估计 Bloom 得 S；用正向模型分别预测
U、S 在游戏内的输出，逐像素选择更接近期望的那个，最终写入 pkg。
仅在写包时应用，缓存中的 card_custom.png / avatar_custom.png 仍保持裁剪原图不变。
可在编辑页勾选/取消「对齐游戏内色调」（config.json 的 color_compensation，默认开启）。
"""

import base64
import json
import os
import zlib

_LUT_SIZE = 17
_F_LEVELS = (0.0, 32.0, 64.0, 128.0, 192.0, 255.0)

# 17^3 x 3 的 uint8 逆 LUT（zlib 压缩 + base64）
_LUT_B64 = (
    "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"
)

# 6^3 x 3 的 uint8 正向点态 LUT（按 r,g,b 顺序展开，共 216 项）
_F_B64 = (
    "eNpFz89PknEAx/EPBgj0UMNm6jRjgIA8D0rTrGU/Zh60cmpWtlpb81ZtVoeypZOfCjM3V2mmkq1OXTo7azwoPA9PMA/Ns9/nARIZutkGWufYOvj+B157A8UU"
    "gAkYBkLqagJtKbRqlNYBIwCraRFBHwJDwU7D7ATNqm8QOAGnCu4GeDzwh+QLBDGAV4A/i+gEouHyxEb5tqZi21CV62nMLNxPC4MpkQJkUMhg/G/VnCBajVKr"
    "UZWoitZo0dK3SjJaLmMoGUPD4gTDnuwncAGuA6sqKII/sGqjYSa+Ycodtm4b7Lme9kzwYVp4liJFwwjKBJMBLy0ItRuIRaM0a9RWtdWCURtCnRckmpbTjJa2"
    "M7Z6F21nO24TvQt6t0rvaajzeM1+tiNIjDyMvNLMtZ6LTlyLhPvipDdH9eUMN3O9A5ngSEoYT5EHwCNQg7C+wKgTobcW8lipHCzVPFHZhuF0IzTTJg0x8iG7"
    "7rnD4aTdPgc7fZcUb9wetcfb5PX5/AF25oMY4ODnqAB3fjIyOb0afh8nc9lj81nrfPb64ubil5TwVSJLwBKOLoPh4U6AXW8i36Balum+lzTy8CYQXr+aZB1y"
    "9lRZqLmZa/QlWsI/B8TYGPixMn78zEogEHsVXlsUOa4kyumi3KVIZCqyuiL8EIWtamHLIWT6hfTHeDK+Jol5SlXQ1uSPXNyjpv5Wxva7knnL8UJ9TcHeVrC9"
    "/nNa2LuXzF/RFrpq892X891v9m8J+afS7ozi97vK3dn2ndnpnbnYzmcpm5Bl4xXZROcvYU4SYuk4SWfq05mW1OadZOqTJCUkSfwHploOeg=="
)

# 近似 Bloom 参数（在线性光空间计算；sigma 以 300px 输出宽度为基准，按实际图片宽度缩放）
_BLOOM_K = (0.08, 0.08, 0.08)
_BLOOM_T = (0.10, 0.20, 0.10)
_BLOOM_SIGMA300 = (32.0, 26.0, 20.0)
# 游戏输出上限（用于正向预测时截断）
_OUT_MAX = (231.0, 224.0, 223.0)

_lut_cache = None
_f_cache = None
_inv_tables = None
_fwd_tables = None
_srgb_tables = None


def _get_lut():
    global _lut_cache
    if _lut_cache is None:
        import numpy as np
        raw = zlib.decompress(base64.b64decode(_LUT_B64))
        _lut_cache = np.frombuffer(raw, dtype=np.uint8).reshape(_LUT_SIZE, _LUT_SIZE, _LUT_SIZE, 3).astype(np.float32)
    return _lut_cache


def _get_f():
    global _f_cache
    if _f_cache is None:
        import numpy as np
        raw = zlib.decompress(base64.b64decode(_F_B64))
        _f_cache = np.frombuffer(raw, dtype=np.uint8).reshape(6, 6, 6, 3).astype(np.float32)
    return _f_cache


def _get_inv_tables():
    global _inv_tables
    if _inv_tables is None:
        import numpy as np
        pos = np.arange(256, dtype=np.float32) / 255.0 * (_LUT_SIZE - 1)
        i0 = np.clip(np.floor(pos).astype(np.int32), 0, _LUT_SIZE - 2)
        _inv_tables = (i0, (pos - i0).astype(np.float32))
    return _inv_tables


def _get_fwd_tables():
    global _fwd_tables
    if _fwd_tables is None:
        import numpy as np
        levels = np.array(_F_LEVELS, dtype=np.float32)
        pos = np.interp(np.arange(256, dtype=np.float32), levels, np.arange(len(levels)))
        i0 = np.clip(np.floor(pos).astype(np.int32), 0, len(levels) - 2)
        _fwd_tables = (i0, (pos - i0).astype(np.float32))
    return _fwd_tables


def _apply_inverse_lut(rgb):
    """rgb: (N,3) float 0..255 -> 逆 LUT 插值结果 (N,3) float（整数输入查表加速）"""
    import numpy as np
    lut = _get_lut().reshape(-1, 3)
    idx, wt = _get_inv_tables()
    shape = rgb.shape
    xi = np.clip(np.rint(rgb.reshape(-1, 3)), 0, 255).astype(np.int32)
    i0 = idx[xi]
    w = wt[xi]
    s1 = _LUT_SIZE
    s2 = _LUT_SIZE * _LUT_SIZE
    base = i0[:, 0] * s2 + i0[:, 1] * s1 + i0[:, 2]
    out = np.zeros((xi.shape[0], 3), dtype=np.float32)
    for dr in (0, 1):
        wr = w[:, 0] if dr else (1.0 - w[:, 0])
        for dg in (0, 1):
            wg = wr * (w[:, 1] if dg else (1.0 - w[:, 1]))
            for db in (0, 1):
                wb = wg * (w[:, 2] if db else (1.0 - w[:, 2]))
                out += lut[base + dr * s2 + dg * s1 + db] * wb[:, None]
    return out.reshape(shape)


def _apply_forward_lut(rgb):
    """rgb: (H,W,3) 0..255 -> 正向点态 LUT（非均匀 6 级网格三线性插值，整数输入查表加速）"""
    import numpy as np
    f = _get_f().reshape(-1, 3)
    idx, wt = _get_fwd_tables()
    shape = rgb.shape
    xi = np.clip(np.rint(rgb.reshape(-1, 3)), 0, 255).astype(np.int32)
    i0 = idx[xi]
    w = wt[xi]
    base = i0[:, 0] * 36 + i0[:, 1] * 6 + i0[:, 2]
    out = np.zeros((xi.shape[0], 3), dtype=np.float32)
    for dr in (0, 1):
        wr = w[:, 0] if dr else (1.0 - w[:, 0])
        for dg in (0, 1):
            wg = wr * (w[:, 1] if dg else (1.0 - w[:, 1]))
            for db in (0, 1):
                wb = wg * (w[:, 2] if db else (1.0 - w[:, 2]))
                out += f[base + dr * 36 + dg * 6 + db] * wb[:, None]
    return out.reshape(shape)


def _get_srgb_tables():
    global _srgb_tables
    if _srgb_tables is None:
        import numpy as np
        x = np.linspace(0.0, 255.0, 4096, dtype=np.float32)
        v = x / 255.0
        lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).astype(np.float32)
        lg = np.linspace(0.0, 1.0, 4096, dtype=np.float32)
        srgb = np.where(lg <= 0.0031308, lg * 12.92,
                        1.055 * np.power(lg, 1.0 / 2.4) - 0.055).astype(np.float32) * 255.0
        _srgb_tables = (lin, srgb)
    return _srgb_tables


def _srgb_to_lin(x):
    import numpy as np
    tab = _get_srgb_tables()[0]
    xi = np.clip(np.rint(x * (4095.0 / 255.0)), 0, 4095).astype(np.int32)
    return tab[xi]


def _lin_to_srgb(lin):
    import numpy as np
    tab = _get_srgb_tables()[1]
    xi = np.clip(np.rint(lin * 4095.0), 0, 4095).astype(np.int32)
    return tab[xi]


def _gaussian_blur_l(img, sigma):
    """对 8-bit 单通道图（numpy 0..255）做高斯模糊，使用 PIL 的 C 实现。"""
    import numpy as np
    from PIL import Image, ImageFilter
    im = Image.fromarray(np.clip(img, 0, 255).astype('uint8'), 'L')
    return np.asarray(im.filter(ImageFilter.GaussianBlur(float(sigma))), dtype=np.float32)


def _bloom_linear_light(rgb, width):
    """按近似 Bloom 模型计算线性光空间的附加光晕分量 (H,W,3)。"""
    import numpy as np
    lin = _srgb_to_lin(rgb)
    out = np.zeros_like(lin)
    scale = max(width, 1) / 300.0
    for c in range(3):
        exc = np.maximum(0.0, lin[..., c] - _BLOOM_T[c]) * 255.0
        blurred = _gaussian_blur_l(exc, _BLOOM_SIGMA300[c] * scale) / 255.0
        out[..., c] = _BLOOM_K[c] * blurred
    return out


def _predict_game_output(s_rgb, width):
    """用正向模型预测游戏内输出：min(OUT_MAX, F(srgb(lin(S) + bloom(S))))"""
    import numpy as np
    lin = _srgb_to_lin(s_rgb) + _bloom_linear_light(s_rgb, width)
    out = _apply_forward_lut(_lin_to_srgb(lin))
    return np.minimum(out, np.array(_OUT_MAX, dtype=np.float32)[None, None, :])


def apply_to_image(pil_img, compensate_bloom=True):
    """对 PIL 图像应用游戏内色彩预补偿（保留 alpha 通道），返回新的 PIL 图像。"""
    import numpy as np
    from PIL import Image

    if pil_img.mode not in ("RGB", "RGBA"):
        pil_img = pil_img.convert("RGBA" if "A" in pil_img.mode else "RGB")
    arr = np.asarray(pil_img, dtype=np.float32)
    rgb = arr[..., :3]
    h, w = rgb.shape[:2]
    desired = rgb
    u = _apply_inverse_lut(rgb.reshape(-1, 3)).reshape(h, w, 3)
    if compensate_bloom:
        # Bloom 反演：在点态补偿 U 的基础上，按线性光空间扣除估计的 Bloom 分量
        lin_u = _srgb_to_lin(u)
        s = u
        for _ in range(2):
            s = _lin_to_srgb(np.maximum(0.0, lin_u - _bloom_linear_light(s, w)))
        # 逐像素择优：高光（如白底）保持点态补偿不被压暗，暗部/中间调用 Bloom 反演避免过亮
        pred_u = _predict_game_output(u, w)
        pred_s = _predict_game_output(s, w)
        err_u = np.abs(pred_u - desired).sum(axis=2)
        err_s = np.abs(pred_s - desired).sum(axis=2)
        pick_s = err_s < err_u
        s = np.where(pick_s[..., None], s, u)
    else:
        s = u
    out = np.clip(np.rint(s), 0, 255).astype(np.uint8)
    if pil_img.mode == "RGBA":
        res = np.dstack([out, arr[..., 3].astype(np.uint8)])
        return Image.fromarray(res, "RGBA")
    return Image.fromarray(out, "RGB")


# 运行时开关（由主界面勾选框设置，优先于 config.json）
_runtime_enabled = None


def set_enabled(enabled):
    """设置本次运行的补偿开关（界面勾选框调用）。"""
    global _runtime_enabled
    _runtime_enabled = bool(enabled)


def is_enabled():
    """返回当前是否启用补偿：优先取运行时开关，否则读取 config.json（默认开启）。"""
    if _runtime_enabled is not None:
        return _runtime_enabled
    try:
        from .paths import user_data_dir
        p = os.path.join(user_data_dir(), "config.json")
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if isinstance(cfg, dict) and "color_compensation" in cfg:
                return bool(cfg.get("color_compensation"))
    except Exception:
        pass
    return True
