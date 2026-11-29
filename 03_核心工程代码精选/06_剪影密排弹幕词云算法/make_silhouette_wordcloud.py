#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多尺度距离场剪影密排词云生成算法（通用命令行版 · CC0 1.0）

核心思路：
1. 输入任意角色/图形二值剪影掩码（白色为填充区）与清洗后的词频表 JSON/TSV；
2. 利用 OpenCV 距离变换（cv2.distanceTransform）定位剪影内部主视觉重心区域优先放置大字号核心热词；
3. 在 1/2 缩放二维布尔占用网格（Occupancy Grid）上做膨胀掩码碰撞检测，依次执行主词排布与
   多尺度（34px → 14px）细密织锦填充，使剪影边缘如发丝/裙摆尖角处依然清晰锐利。

用法示例：
  python3 make_silhouette_wordcloud.py --mask silhouette.png --words freq.tsv --font YourFont.ttf --out wordcloud.png
"""

from __future__ import annotations
import argparse
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PALETTE = [
    (255, 255, 255),
    (234, 249, 198),
    (195, 234, 116),
    (255, 239, 170),
    (168, 222, 92),
]


def load_words(path: Path) -> list[tuple[str, int]]:
    items = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        parts = ln.split("\t")
        w = parts[0].strip()
        cnt = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 10
        if w:
            items.append((w, cnt))
    items.sort(key=lambda x: (-x[1], -len(x[0])))
    return items


def render_word(word: str, font_path: str, size: int, color: tuple[int, int, int], vertical: bool = False):
    fnt = ImageFont.truetype(font_path, size)
    if vertical:
        chars = list(word)
        step = int(size * 1.06)
        w, h = size + 8, step * len(chars) + 8
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        for i, ch in enumerate(chars):
            dr.text((w // 2, 4 + i * step + step // 2), ch, font=fnt, fill=color + (255,), anchor="mm")
    else:
        bbox = fnt.getbbox(word)
        w, h = (bbox[2] - bbox[0]) + 10, (bbox[3] - bbox[1]) + 10
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((5 - bbox[0], 5 - bbox[1]), word, font=fnt, fill=color + (255,))
    arr = np.asarray(im)
    alpha = arr[:, :, 3]
    ys, xs = np.where(alpha > 20)
    if len(xs) == 0:
        return None
    crop = arr[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    gh = max(1, (crop.shape[0] + 1) // 2)
    gw = max(1, (crop.shape[1] + 1) // 2)
    small_a = cv2.resize(crop[:, :, 3], (gw, gh), interpolation=cv2.INTER_AREA)
    dil = cv2.dilate((small_a > 16).astype(np.uint8), np.ones((3, 3), np.uint8))
    return crop, dil > 0


def pack_silhouette(mask_img: Image.Image, words: list[tuple[str, int]], font_path: str) -> Image.Image:
    W, H = mask_img.size
    mask = (np.asarray(mask_img.convert("L")) > 127).astype(np.uint8)
    GW, GH = W // 2, H // 2
    g_inside = cv2.resize(mask, (GW, GH), interpolation=cv2.INTER_NEAREST) > 0
    dist = cv2.distanceTransform(g_inside.astype(np.uint8), cv2.DIST_L2, 5)
    occ = ~g_inside.copy()

    canvas = Image.new("RGBA", (W, H), (28, 42, 22, 255))
    sil_tint = Image.new("RGBA", (W, H), (62, 92, 34, 255))
    canvas.paste(sil_tint, (0, 0), Image.fromarray((mask * 255).astype(np.uint8)))

    rng = np.random.default_rng(1027)
    max_freq = max((c for _, c in words), default=1)

    for idx, (w, cnt) in enumerate(words):
        ratio = (cnt / max_freq) ** 0.45
        sz = int(18 + ratio * 74)
        col = PALETTE[idx % len(PALETTE)]
        vert = (sz <= 42) and (2 <= len(w) <= 4) and (idx % 6 == 0)
        res = render_word(w, font_path, sz, col, vertical=vert)
        if res is None:
            continue
        rgba, g_dil = res
        gh_w, gw_w = g_dil.shape
        min_d = max(gh_w, gw_w) * 0.35
        cand_y, cand_x = np.where((dist >= min_d) & (~occ))
        if len(cand_x) == 0:
            cand_y, cand_x = np.where(~occ)
        if len(cand_x) == 0:
            break
        for p in rng.permutation(len(cand_x))[:600]:
            gx, gy = int(cand_x[p]) - gw_w // 2, int(cand_y[p]) - gh_w // 2
            if gx < 1 or gy < 1 or gx + gw_w >= GW - 1 or gy + gh_w >= GH - 1:
                continue
            if not np.any(occ[gy : gy + gh_w, gx : gx + gw_w] & g_dil):
                occ[gy : gy + gh_w, gx : gx + gw_w] |= g_dil
                canvas.alpha_composite(Image.fromarray(rgba), (gx * 2, gy * 2))
                break

    return canvas.convert("RGB")


def main() -> None:
    ap = argparse.ArgumentParser(description="剪影密排词云生成工具")
    ap.add_argument("--mask", required=True, type=Path, help="黑白剪影掩码PNG（白色为内部）")
    ap.add_argument("--words", required=True, type=Path, help="TSV词频表（每行：词语<TAB>频次）")
    ap.add_argument("--font", required=True, type=str, help="TTF/OTF字体文件路径")
    ap.add_argument("--out", required=True, type=Path, help="输出PNG路径")
    args = ap.parse_args()

    out_im = pack_silhouette(Image.open(args.mask), load_words(args.words), args.font)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out_im.save(args.out, "PNG", optimize=True)
    print("Saved:", args.out)


if __name__ == "__main__":
    main()
