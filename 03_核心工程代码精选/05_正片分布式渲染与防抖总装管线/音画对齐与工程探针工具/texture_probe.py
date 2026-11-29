"""质感探测：取原分辨率帧，量颗粒/暗角/主色，裁出 1:1 的纸面和线条局部。

用法: /usr/bin/python3 texture_probe.py <视频> <秒> <输出目录> <名字>
- 静态颗粒：低梯度区域里高通残差的标准差（含压缩噪声，只做相对比较）
- 动态颗粒：相隔 2 帧的两帧，在低梯度区域的逐像素差中位数；接近 0 说明没有逐帧变化的颗粒层
- 暗角：四角 10% 区域平均亮度 / 中心 20% 区域平均亮度
- 主色：k-means 6 色（按像素占比排序）
- 局部：纸面（梯度最小且偏亮的 256 块）和线条（边缘最多的 256 块），1:1 裁切
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image

src, t, outdir, name = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
os.makedirs(outdir, exist_ok=True)


def grab(ts):
    r = subprocess.run(['nice', '-n', '10', 'ffmpeg', '-v', 'error', '-threads', '4', '-ss', f'{ts:.3f}', '-i', src,
                        '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True)
    from io import BytesIO
    return np.asarray(Image.open(BytesIO(r.stdout)).convert('RGB'))


a = grab(t)
b = grab(t + 2 / 60)
H, W, _ = a.shape
g = a.mean(2)
gy, gx = np.gradient(g)
grad = np.hypot(gx, gy)
B = 64
hb, wb = H // B, W // B
blk = grad[:hb * B, :wb * B].reshape(hb, B, wb, B).mean((1, 3))
lum = g[:hb * B, :wb * B].reshape(hb, B, wb, B).mean((1, 3))
flat = blk < np.percentile(blk, 25)
mask = np.kron(flat, np.ones((B, B), bool))
from scipy.ndimage import uniform_filter
hp = g[:hb * B, :wb * B] - uniform_filter(g[:hb * B, :wb * B], 5)
grain = float(hp[mask].std())
dyn = float(np.median(np.abs(a.astype(int) - b.astype(int)).mean(2)[:hb * B, :wb * B][mask]))
cy, cx = H // 2, W // 2
center = g[int(H * .4):int(H * .6), int(W * .4):int(W * .6)].mean()
ch, cw = int(H * .1), int(W * .1)
corners = np.mean([g[:ch, :cw].mean(), g[:ch, -cw:].mean(), g[-ch:, :cw].mean(), g[-ch:, -cw:].mean()])
vign = float(corners / (center + 1e-6))

# 主色
px = a[::8, ::8].reshape(-1, 3).astype(float)
rng = np.random.default_rng(0)
cent = px[rng.choice(len(px), 6, replace=False)]
for _ in range(20):
    lab = ((px[:, None] - cent[None]) ** 2).sum(2).argmin(1)
    cent = np.array([px[lab == k].mean(0) if (lab == k).any() else cent[k] for k in range(6)])
share = np.bincount(lab, minlength=6) / len(lab)
order = np.argsort(-share)
pal = [('#%02x%02x%02x' % tuple(int(v) for v in cent[k]), round(float(share[k]), 3)) for k in order]

# 局部裁切
C = 256
def best_block(score):
    best, bxy = None, None
    for y in range(0, H - C, C // 2):
        for x in range(0, W - C, C // 2):
            s = score(y, x)
            if s is not None and (best is None or s > best):
                best, bxy = s, (x, y)
    return bxy


paper = best_block(lambda y, x: (-grad[y:y + C, x:x + C].mean()) if 150 < g[y:y + C, x:x + C].mean() < 245 else None)
lines = best_block(lambda y, x: float((grad[y:y + C, x:x + C] > 25).mean()))
for tag, xy in (('纸面', paper), ('线条', lines)):
    if xy:
        x, y = xy
        Image.fromarray(a[y:y + C, x:x + C]).save(os.path.join(outdir, f'{name}_{tag}_x{x}y{y}.png'))
Image.fromarray(a).resize((W * 960 // W, H * 960 // W)).save(os.path.join(outdir, f'{name}_全图.jpg'), quality=85)
res = {'name': name, 'src': os.path.basename(src), 't': t, 'size': [W, H], 'static_grain_std': round(grain, 2),
       'dynamic_grain_median_diff': round(dyn, 2), 'vignette_corner_over_center': round(vign, 3),
       'palette': pal, 'crops': {'纸面': paper, '线条': lines}}
print(json.dumps(res, ensure_ascii=False))
