# -*- coding: utf-8 -*-
"""游戏内色彩离线模拟：预补偿 / 正向模拟 / 高光限制 / 统计。

与 color_comp.py 共用同一套模型参数（F、逆 LUT、Bloom），
供主程序「预览游戏内结果」对话框与离线模拟脚本复用，避免逻辑分叉。
"""

import numpy as np
from PIL import Image

from . import color_comp as cc


def _bloom_scaled(rgb, width, k_scale=1.0):
    """按宽度缩放后的 Bloom 附加线性光分量 (H,W,3)。"""
    lin = cc._srgb_to_lin(rgb)
    out = np.zeros_like(lin)
    scale = max(width, 1) / 300.0
    for c in range(3):
        exc = np.maximum(0.0, lin[..., c] - cc._BLOOM_T[c]) * 255.0
        blurred = cc._gaussian_blur_l(exc, cc._BLOOM_SIGMA300[c] * scale) / 255.0
        out[..., c] = cc._BLOOM_K[c] * k_scale * blurred
    return out


def limit_highlights(im, limit):
    """把超过 limit 的高光按比例压到 limit（保色相）；limit>=255 表示不处理。"""
    rgb = im.convert("RGB")
    if limit >= 255:
        return rgb
    arr = np.asarray(rgb, dtype=np.float32)
    m = arr.max(axis=2, keepdims=True)
    scale = np.where(m > limit, limit / np.maximum(m, 1e-6), 1.0)
    out = np.clip(arr * scale, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def precompensate(im, k_scale=1.0, compensate_bloom=True):
    """与 color_comp.apply_to_image 相同的预补偿逻辑，但 Bloom 强度可调。"""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    h, w = arr.shape[:2]
    u = cc._apply_inverse_lut(arr.reshape(-1, 3)).reshape(h, w, 3)
    if not compensate_bloom:
        s = u
    else:
        lin_u = cc._srgb_to_lin(u)
        s = u
        for _ in range(2):
            s = cc._lin_to_srgb(np.maximum(0.0, lin_u - _bloom_scaled(s, w, k_scale)))
        out_max = np.array(cc._OUT_MAX, dtype=np.float32)[None, None, :]
        lin = cc._srgb_to_lin(u) + _bloom_scaled(u, w, k_scale)
        pred_u = np.minimum(cc._apply_forward_lut(cc._lin_to_srgb(lin)), out_max)
        lin = cc._srgb_to_lin(s) + _bloom_scaled(s, w, k_scale)
        pred_s = np.minimum(cc._apply_forward_lut(cc._lin_to_srgb(lin)), out_max)
        pick_s = np.abs(pred_s - arr).sum(axis=2) < np.abs(pred_u - arr).sum(axis=2)
        s = np.where(pick_s[..., None], s, u)
    return Image.fromarray(np.clip(np.rint(s), 0, 255).astype(np.uint8), "RGB")


def simulate_game(written, k_scale=1.0, with_bloom=True):
    """正向模型预测游戏内输出：min(OUT_MAX, F(srgb(lin(S) + bloom(S))))。"""
    arr = np.asarray(written.convert("RGB"), dtype=np.float32)
    h, w = arr.shape[:2]
    lin = cc._srgb_to_lin(arr)
    if with_bloom:
        lin = lin + _bloom_scaled(arr, w, k_scale)
    out = cc._apply_forward_lut(cc._lin_to_srgb(lin))
    out = np.minimum(out, np.array(cc._OUT_MAX, dtype=np.float32)[None, None, :])
    return Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8), "RGB")


def preview_pipeline(im, compensate=True, k_scale=1.0, with_bloom=True, highlight_limit=255):
    """预览用一体化计算：返回 (processed, written, simulated)，复用中间结果减少重复 LUT/Bloom 运算。"""
    processed = limit_highlights(im, highlight_limit)
    arr = np.asarray(processed, dtype=np.float32)
    h, w = arr.shape[:2]
    if not compensate:
        written = processed.copy()
        simulated = simulate_game(written, k_scale=k_scale, with_bloom=with_bloom)
        return processed, written, simulated
    u = cc._apply_inverse_lut(arr.reshape(-1, 3)).reshape(h, w, 3)
    if not with_bloom:
        written = Image.fromarray(np.clip(np.rint(u), 0, 255).astype(np.uint8), "RGB")
        simulated = simulate_game(written, k_scale=k_scale, with_bloom=False)
        return processed, written, simulated
    out_max = np.array(cc._OUT_MAX, dtype=np.float32)[None, None, :]
    lin_u = cc._srgb_to_lin(u)
    s = u
    for _ in range(2):
        s = cc._lin_to_srgb(np.maximum(0.0, lin_u - _bloom_scaled(s, w, k_scale)))
    lin = cc._srgb_to_lin(u) + _bloom_scaled(u, w, k_scale)
    pred_u = np.minimum(cc._apply_forward_lut(cc._lin_to_srgb(lin)), out_max)
    lin = cc._srgb_to_lin(s) + _bloom_scaled(s, w, k_scale)
    pred_s = np.minimum(cc._apply_forward_lut(cc._lin_to_srgb(lin)), out_max)
    pick_s = np.abs(pred_s - arr).sum(axis=2) < np.abs(pred_u - arr).sum(axis=2)
    sel = np.where(pick_s[..., None], s, u)
    sim = np.where(pick_s[..., None], pred_s, pred_u)
    written = Image.fromarray(np.clip(np.rint(sel), 0, 255).astype(np.uint8), "RGB")
    simulated = Image.fromarray(np.clip(np.rint(sim), 0, 255).astype(np.uint8), "RGB")
    return processed, written, simulated


def compute_stats(source_im, simulated_im):
    """计算预测输出相对源图的误差统计。"""
    s = np.asarray(source_im.convert("RGB"), dtype=np.float32)
    o = np.asarray(simulated_im.convert("RGB"), dtype=np.float32)
    d = o - s
    return {
        "bias": d.mean(axis=(0, 1)),
        "mae": np.abs(d).mean(axis=(0, 1)),
        "rmse": np.sqrt((d ** 2).mean(axis=(0, 1))),
    }
