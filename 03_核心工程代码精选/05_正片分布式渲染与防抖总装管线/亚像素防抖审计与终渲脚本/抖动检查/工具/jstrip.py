# 逐帧小条：每一行是一个东西的边（裁一小块、最近邻放大），一列一帧，红线是固定参考，看边是匀速走还是「停停跳」
# 用法：python3 jstrip.py 视频 输出.png 起始帧(视频内) 帧数 放大 起始帧号显示 "名字:x:y:w:h:参考x" ...
import sys, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
src, out, s0, n, k, show0 = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7])
rows = [r.split(':') for r in sys.argv[7:]]
cap = cv2.VideoCapture(src); cap.set(cv2.CAP_PROP_POS_FRAMES, s0)
frames = []
for _ in range(n):
    ok, fr = cap.read(); frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
font = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 26); fs = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 20)
LW, GAP, TOP = 190, 8, 44
cw = max(int(r[3]) for r in rows) * k
H = TOP + sum(int(r[4]) * k + 40 for r in rows)
img = Image.new('RGB', (LW + n * (cw + GAP), H), 'white'); d = ImageDraw.Draw(img)
for c in range(n): d.text((LW + c * (cw + GAP) + cw // 2 - 22, 10), f'{show0 + c}', font=fs, fill='#555')
yy = TOP
for name, x, y, w, h, ref in rows:
    x, y, w, h, ref = map(int, (x, y, w, h, ref))
    d.text((10, yy + h * k // 2 - 14), name, font=font, fill='#222')
    for c, fr in enumerate(frames):
        crop = Image.fromarray(fr[y:y + h, x:x + w]).resize((w * k, h * k), Image.NEAREST)
        X0 = LW + c * (cw + GAP); img.paste(crop, (X0, yy))
        d.line([(X0 + (ref - x) * k, yy), (X0 + (ref - x) * k, yy + h * k)], fill=(230, 30, 30), width=2)
    yy += h * k + 40
img.save(out); print(out)
