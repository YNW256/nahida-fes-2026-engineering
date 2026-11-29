# 改前 / 改后并排的曲线：每个面板一处，红 = 改前、蓝 = 改后；abs = 相对起始帧的位置（jpos.py 量的；锯齿、台阶 = 抖），vel = 每帧走多少（台阶乱跳 = 不匀），pos = 把逐帧位移累加（有偏差，少用）
# 用法：python3 jcompare.py 规格.json 输出.png   规格：[{title, mode, f0, before:[…], after:[…], unit}]
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
spec = json.load(open(sys.argv[1])); out = sys.argv[2]
FONT = '/System/Library/Fonts/Hiragino Sans GB.ttc'
ft = ImageFont.truetype(FONT, 26); fs = ImageFont.truetype(FONT, 18)
PW, PH, COLS = 900, 420, 2
rows = (len(spec) + COLS - 1) // COLS
img = Image.new('RGB', (PW * COLS + 40, PH * rows + 90), 'white'); d = ImageDraw.Draw(img)
d.text((24, 20), '红 = 改前　　蓝 = 改后　　（台阶、锯齿 = 被吸到整像素；平滑的线 = 正常）', font=ft, fill='#222')
for n, p in enumerate(spec):
    ox, oy = 20 + (n % COLS) * PW, 80 + (n // COLS) * PH
    L, R, T, B = ox + 80, ox + PW - 30, oy + 50, oy + PH - 50
    ser = []
    for key, col in (('before', (214, 39, 40)), ('after', (31, 119, 180))):
        v = np.array(p[key], float)
        ser.append((np.concatenate([[0], np.cumsum(v)]) if p['mode'] == 'pos' else v, col))   # abs / vel：直接画
    lo = min(s.min() for s, _ in ser); hi = max(s.max() for s, _ in ser); pad = (hi - lo) * .08 + .2; lo -= pad; hi += pad
    n_ = max(len(s) for s, _ in ser)
    X = lambda k: L + (R - L) * k / (n_ - 1); Y = lambda v: T + (B - T) * (hi - v) / (hi - lo)
    d.text((ox + 10, oy + 8), p['title'], font=ft, fill='#111')
    d.rectangle([L, T, R, B], outline='#ddd')
    span = hi - lo; step = [s for s in (.5, 1, 2, 5, 10, 20, 50) if span / s <= 8][0]
    for v in np.arange(np.ceil(lo / step) * step, hi, step):
        d.line([(L, Y(v)), (R, Y(v))], fill='#eee'); d.text((ox + 6, Y(v) - 10), f'{v:+g}', font=fs, fill='#888')
    for k in range(0, n_, 10): d.text((X(k) - 14, B + 8), f'{p["f0"] + k}', font=fs, fill='#888')
    d.text((R - 210, B + 28), f'帧（60 fps）· {p["unit"]}', font=fs, fill='#888')
    for s, col in ser:
        pts = [(X(k), Y(v)) for k, v in enumerate(s)]
        d.line(pts, fill=col, width=3)
        for q in pts: d.ellipse([q[0] - 2.5, q[1] - 2.5, q[0] + 2.5, q[1] + 2.5], fill=col)
img.save(out); print(out)
