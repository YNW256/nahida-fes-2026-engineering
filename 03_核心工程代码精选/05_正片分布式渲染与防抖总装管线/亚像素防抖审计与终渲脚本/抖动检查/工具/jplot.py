# 画位置曲线：把几块的逐帧位移累加成位置（减掉起点），一条曲线一种颜色；本机没有 matplotlib，用 PIL 画
# 用法：python3 jplot.py npz 输出.png 标题 "块j,i:名字:颜色" ... [--axis=y] [--detrend] [--f0=起始帧号]
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
args = [a for a in sys.argv[1:] if not a.startswith('--')]
axis = 1 if '--axis=y' in sys.argv else 0
detrend = '--detrend' in sys.argv
F0 = next((int(a[5:]) for a in sys.argv if a.startswith('--f0=')), None)
z = np.load(args[0]); D = z['D']; F = z['F'] if 'F' in z else np.arange(1, len(D) + 1)
out, title = args[1], args[2]
curves = []
for spec in args[3:]:
    ij, name, col = spec.split(':'); j, i = map(int, ij.split(','))
    p = np.concatenate([[0], np.cumsum(D[:, j, i, axis])])
    if detrend: p = p - np.linspace(p[0], p[-1], len(p))
    curves.append((name, col, p))
FONT = '/System/Library/Fonts/Hiragino Sans GB.ttc'
f1 = ImageFont.truetype(FONT, 28); f2 = ImageFont.truetype(FONT, 20)
W, H, L, R, T, B = 1600, 720, 110, 40, 120, 80
img = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(img)
d.text((L, 24), title, font=f1, fill='#222')
lo = min(c[2].min() for c in curves); hi = max(c[2].max() for c in curves); pad = (hi - lo) * .08 + .2; lo -= pad; hi += pad
n = len(curves[0][2])
X = lambda k: L + (W - L - R) * k / (n - 1); Y = lambda v: T + (H - T - B) * (hi - v) / (hi - lo)
step = 1 if hi - lo < 12 else 2 if hi - lo < 25 else 5
for v in np.arange(np.ceil(lo), hi, step):
    d.line([(L, Y(v)), (W - R, Y(v))], fill='#e6e6e6'); d.text((L - 70, Y(v) - 12), f'{v:+.0f} px', font=f2, fill='#888')
f0 = F0 if F0 is not None else int(F[0]) - 1
for k in range(0, n, 10):
    d.line([(X(k), T), (X(k), H - B)], fill='#f0f0f0'); d.text((X(k) - 16, H - B + 10), f'{f0 + k}', font=f2, fill='#888')
d.text((W - R - 120, H - B + 40), '帧（60 fps）', font=f2, fill='#888')
for li, (name, col, p) in enumerate(curves):
    pts = [(X(k), Y(v)) for k, v in enumerate(p)]
    d.line(pts, fill=col, width=3)
    for q in pts: d.ellipse([q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3], fill=col)
    d.rectangle([L + 10 + li * 330, 78, L + 34 + li * 330, 94], fill=col); d.text((L + 42 + li * 330, 72), name, font=f2, fill='#333')
img.save(out); print(out)
