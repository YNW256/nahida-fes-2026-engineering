#!/usr/bin/env python3
"""成都纪念戳里的熊猫（10-26 用户：「成都的大熊猫纪念戳需要优化，现在的很诡异」）：
照片子里新换的 Codex 熊猫（public/v3x/svg/panda_sit.png，坐着抱竹子吃）描成单色章面：
  黑毛 → 墨；竹竿竹叶 → 墨（竹节的浅色环留成纸色缝）；白毛 → 纸色，整只外轮廓一道墨线；
  竹子和黑毛挨着的地方，黑毛往回让 3 px，留一道纸缝（不然爪子和竹竿糊成一团）；眼睛里的高光是纸色小洞。
输出 src/v3x/svg/stamps/pandaMark.ts（局部坐标：脚底 y = 0、横向居中，整只高 560）。
用法：python3 tools/trace_stamp_panda.py
"""
import cv2
import numpy as np

SRC = '<正片工程>/05_动效工程/public/v3x/svg/panda_sit.png'
OUT = '<正片工程>/05_动效工程/src/v3x/svg/stamps/pandaMark.ts'
H_LOCAL = 560

im = cv2.imread(SRC, cv2.IMREAD_UNCHANGED)
alpha = im[..., 3] > 128
b, g, r = [im[..., i].astype(np.float32) for i in range(3)]
luma = .299 * r + .587 * g + .114 * b
fur = alpha & (luma < 118)
bamboo = alpha & (luma >= 118) & (luma < 156)
k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
fur = fur & ~cv2.dilate(bamboo.astype(np.uint8), k3).astype(bool)
# 去掉零星小斑点
def clean(m, k=3):
    m = m.astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    return m
fur, bamboo, sil = clean(fur), clean(bamboo), clean(alpha, 5)
# 脸上的眼圈、鼻子、嘴和嘴边那几片叶子不照描（章这么小，描出来的眯眼和叶子糊成一团、像愁眉苦脸），在 Stamp.tsx 里另画干净的
FACE_FUR = [(-32, -382), (102, -341), (17, -344), (7, -323), (21, -295)]
FACE_BAMBOO = [(-65, -331), (-18, -320), (37, -299)]

ys, xs = np.nonzero(sil)
cx, bottom = (xs.min() + xs.max()) / 2, ys.max()
K = H_LOCAL / (ys.max() - ys.min())


def drop(mask: np.ndarray, centers) -> np.ndarray:
    n, lab, _, cen = cv2.connectedComponentsWithStats(mask)
    out = mask.copy()
    for i in range(1, n):
        lx, ly = (cen[i][0] - cx) * K, (cen[i][1] - bottom) * K
        if any(abs(lx - x) < 12 and abs(ly - y) < 12 for x, y in centers):
            out[lab == i] = 0
    return out


fur, bamboo = drop(fur, FACE_FUR), drop(bamboo, FACE_BAMBOO)


def smooth_path(cnt: np.ndarray) -> str:
    """一圈轮廓 → 平滑闭合路径：先抽稀，再以每个点为控制点、相邻两点中点为端点画二次曲线"""
    pts = cv2.approxPolyDP(cnt, 1.1, True).reshape(-1, 2).astype(np.float64)
    if len(pts) < 3:
        return ''
    P = [((x - cx) * K, (y - bottom) * K) for x, y in pts]
    n = len(P)
    mid = lambda a, c: ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
    m0 = mid(P[-1], P[0])
    d = f'M{m0[0]:.1f},{m0[1]:.1f}'
    for i in range(n):
        m = mid(P[i], P[(i + 1) % n])
        d += f' Q{P[i][0]:.1f},{P[i][1]:.1f} {m[0]:.1f},{m[1]:.1f}'
    return d + ' Z'


def trace(mask: np.ndarray, min_area: float = 30) -> str:
    cnts, _ = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    return ' '.join(p for c in cnts if cv2.contourArea(c) >= min_area for p in [smooth_path(c)] if p)


sil_d = trace(sil, 200)
fur_d = trace(fur, 40)
bam_d = trace(bamboo, 40)
w = (xs.max() - xs.min()) * K
with open(OUT, 'w') as f:
    f.write('// 成都纪念戳的熊猫：tools/trace_stamp_panda.py 照 public/v3x/svg/panda_sit.png（Codex 扁平熊猫，清理过）描出来的，别手改。\n')
    f.write(f'// 局部坐标：脚底 y = 0、横向居中，高 {H_LOCAL}、宽 {w:.0f}。sil = 整只外轮廓（纸色 + 墨线），fur = 黑毛（墨，眼睛高光是洞），bamboo = 竹竿竹叶（墨）\n')
    f.write(f"export const PANDA_SIL = '{sil_d}';\n")
    f.write(f"export const PANDA_FUR = '{fur_d}';\n")
    f.write(f"export const PANDA_BAMBOO = '{bam_d}';\n")
    f.write(f'export const PANDA_W = {w:.0f}, PANDA_H = {H_LOCAL};\n')
print('ok', OUT, len(sil_d), len(fur_d), len(bam_d), f'w={w:.0f}')
