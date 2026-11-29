# 读 大屏2.psd 的图层（第一次跑会把各层像素存到 _缓存/psd/，以后直接读），按 Photoshop 的混合公式在原画布上合成。
# 要用 python3 psd_tools），不能加 -I。
import os, json, warnings
import numpy as np
from PIL import Image
from common import *

PD = os.path.join(CACHE, 'psd')

def dump():
    warnings.filterwarnings('ignore')
    from psd_tools import PSDImage
    os.makedirs(PD, exist_ok=True)
    p = PSDImage.open(PSD); info = []; n = [0]
    def walk(g, path):
        for l in g:
            n[0] += 1; i = n[0]
            r = dict(i=i, name=path + '/' + l.name, kind=l.kind, bbox=list(l.bbox), visible=l.visible, opacity=l.opacity, blend=str(l.blend_mode).split('.')[-1])
            if l.kind == 'pixel' and l.width > 0:
                l.topil().convert('RGBA').save(os.path.join(PD, '%02d.png' % i), compress_level=1); r['file'] = '%02d.png' % i
                if l.mask and l.mask.width > 0:
                    l.mask.topil().save(os.path.join(PD, '%02d_mask.png' % i)); r['mask_bbox'] = list(l.mask.bbox); r['mask_default'] = l.mask.background_color
            info.append(r)
            if l.is_group(): walk(l, r['name'])
    walk(p, '')
    json.dump(info, open(os.path.join(PD, 'layers.json'), 'w'), ensure_ascii=False, indent=1)

def info():
    if not os.path.exists(os.path.join(PD, 'layers.json')): dump()
    return {r['i']: r for r in json.load(open(os.path.join(PD, 'layers.json')))}

_L = {}
def layer(i):
    """返回 (uint8 RGBA 数组, x0, y0)；带蒙版的层把蒙版乘进 alpha"""
    if i in _L: return _L[i]
    r = info()[i]; a = np.asarray(Image.open(os.path.join(PD, r['file'])).convert('RGBA')).copy()
    x0, y0 = r['bbox'][:2]
    mf = os.path.join(PD, '%02d_mask.png' % i)
    if 'mask_bbox' in r and os.path.exists(mf):
        m = np.asarray(Image.open(mf).convert('L')); mx, my = r['mask_bbox'][:2]
        full = np.full(a.shape[:2], r['mask_default'], np.uint8)
        ys, xs = my - y0, mx - x0
        sy0, sx0 = max(0, -ys), max(0, -xs); dy0, dx0 = max(0, ys), max(0, xs)
        hh = min(m.shape[0] - sy0, a.shape[0] - dy0); ww = min(m.shape[1] - sx0, a.shape[1] - dx0)
        full[dy0:dy0 + hh, dx0:dx0 + ww] = m[sy0:sy0 + hh, sx0:sx0 + ww]
        a[..., 3] = (a[..., 3].astype(np.uint16) * full // 255).astype(np.uint8)
    _L[i] = (a, x0, y0); return _L[i]

def strip(i, y0, y1, x0=0, x1=W):
    """图层 i 在画布 [y0,y1)×[x0,x1) 的 float32 RGBA（0–1），层外为透明"""
    a, lx, ly = layer(i); out = np.zeros((y1 - y0, x1 - x0, 4), np.float32)
    sy0, sy1 = max(y0, ly), min(y1, ly + a.shape[0]); sx0, sx1 = max(x0, lx), min(x1, lx + a.shape[1])
    if sy1 > sy0 and sx1 > sx0:
        out[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = a[sy0 - ly:sy1 - ly, sx0 - lx:sx1 - lx] / 255.
    return out

def blend(b, t, mode, op=1.0):
    c = t[..., :3]; a = t[..., 3:4] * op
    if mode == 'NORMAL': r = c
    elif mode == 'SCREEN': r = 1 - (1 - b) * (1 - c)
    elif mode == 'MULTIPLY': r = b * c
    elif mode == 'OVERLAY': r = np.where(b < .5, 2 * b * c, 1 - 2 * (1 - b) * (1 - c))
    elif mode == 'HARD_LIGHT': r = np.where(c < .5, 2 * b * c, 1 - 2 * (1 - b) * (1 - c))
    elif mode == 'COLOR_DODGE': r = np.clip(b / np.maximum(1 - c, 1e-4), 0, 1)
    else: raise ValueError(mode)
    return b * (1 - a) + r * a

def over_stack(ids, y0, y1):
    """几层普通混合叠成一张带 alpha 的图（预乘后再除回），给中景、前景这种独立的透明层用"""
    acc = np.zeros((y1 - y0, W, 3), np.float32); al = np.zeros((y1 - y0, W, 1), np.float32)
    for i in ids:
        t = strip(i, y0, y1); a = t[..., 3:4] * info()[i]['opacity'] / 255.
        acc = t[..., :3] * a + acc * (1 - a); al = a + al * (1 - a)
    return np.concatenate([acc / np.maximum(al, 1e-6), al], -1)

# 整体调色（色阶 + 曲线 + 色彩平衡，psd_tools 合成不了）：用背景层合成 → 素材库导出的背景图拟合出一张 33³ 的 3D LUT
N = 33
def lut_apply(lut, img):
    sh = img.shape; s = np.clip(img.reshape(-1, 3), 0, 1) * (N - 1); i0 = np.clip(np.floor(s).astype(int), 0, N - 2); f = s - i0
    out = np.zeros_like(s)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out += w[:, None] * lut[i0[:, 0] + dx, i0[:, 1] + dy, i0[:, 2] + dz]
    return out.reshape(sh).astype(np.float32)

def lut_fit(src, dst):
    s = src.reshape(-1, 3); d = dst.reshape(-1, 3)
    g = s * (N - 1); i0 = np.clip(np.floor(g).astype(int), 0, N - 2); f = g - i0
    acc = np.zeros((N, N, N, 3)); wt = np.zeros((N, N, N))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                idx = (i0[:, 0] + dx, i0[:, 1] + dy, i0[:, 2] + dz); np.add.at(wt, idx, w)
                for c in range(3): np.add.at(acc[..., c], idx, w * d[:, c])
    grid = np.stack(np.meshgrid(*[np.linspace(0, 1, N)] * 3, indexing='ij'), -1)
    ok = wt > 1e-3; off = np.zeros_like(grid); off[ok] = acc[ok] / wt[ok][:, None] - grid[ok]; known = ok.copy()
    for _ in range(80):                       # 没样本的格子从邻格扩散偏移量
        if known.all(): break
        s_ = np.zeros_like(off); c_ = np.zeros(known.shape)
        for ax in range(3):
            for sh in (1, -1): s_ += np.roll(off * known[..., None], sh, ax); c_ += np.roll(known, sh, ax)
        new = (~known) & (c_ > 0); off[new] = s_[new] / c_[new][:, None]; known |= new
    return grid + off

RECT = (487, 315, 7474, 4245)                 # 画师背景实际画到的矩形（外面是白边）；线下活动.jpg 就是这块放大 1.09921 倍
FAR_IDS = [4, 5, 6, 7, 8, 9, 10]              # 组 1：底图 1211、暗叶剪影、两层滤色光、阴影、草、强光光斑
MID_IDS = [11, 42, 43, 51, 52, 53]            # 图层 14 顶上暗树冠、图层 8 亮叶、图层 18 暗叶、图层 15/17/16 顶上垂叶
FG_IDS = [47, 49]                             # 组 2：图层 4 两侧大虚化叶、图层 7 左上虚化叶
FG_PART, FG_GLOW = 48, 50                     # 组 2：图层 6 光点、图层 12 颜色减淡光晕

def get_lut():
    p = os.path.join(CACHE, 'lut_bg.npy')
    if os.path.exists(p): return np.load(p)
    S = 4; bg = np.asarray(Image.open(BG).convert('RGB').resize((W // S, H // S), Image.BILINEAR)).astype(np.float32) / 255.
    rows = []
    for y0 in range(0, H, 540):
        b = np.ones((540, W, 3), np.float32)
        for i in FAR_IDS + MID_IDS + [45]:
            r = info()[i]; b = blend(b, strip(i, y0, y0 + 540), r['blend'], r['opacity'] / 255.)
        rows.append(np.asarray(Image.fromarray((b * 255).astype(np.uint8)).resize((W // S, 540 // S), Image.BILINEAR)))
    c = np.concatenate(rows).astype(np.float32) / 255.
    x0, y0, x1, y1 = RECT; m = np.zeros(c.shape[:2], bool); m[(y0 + 20) // S:(y1 - 20) // S, (x0 + 20) // S:(x1 - 20) // S] = True
    lut = lut_fit(c[m], bg[m]); np.save(p, lut); return lut
