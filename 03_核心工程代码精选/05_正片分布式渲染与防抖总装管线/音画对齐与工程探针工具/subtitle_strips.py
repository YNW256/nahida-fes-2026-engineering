"""把视频里压制的字幕条逐条切出来，拼成长图，方便人工读字幕。

用法: /usr/bin/python3 subtitle_strips.py <视频> <输出jpg> [y0 y1]
y0/y1 是字幕条在 1080p 画面中的上下边（默认 940–1050）。
按 5fps 取帧，字幕区变化超过阈值就算新的一条，每条取中间那帧。
"""
import subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

video, out = sys.argv[1], sys.argv[2]
y0, y1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (940, 1050)
FPS, W = 5, 1920
h = y1 - y0
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', video, '-vf',
                      f'fps={FPS},scale={W}:-2,crop={W}:{h}:0:{y0},format=gray',
                      '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
frames = []
while True:
    buf = p.stdout.read(W * h)
    if len(buf) < W * h:
        break
    frames.append(np.frombuffer(buf, np.uint8).reshape(h, W))

# 字幕是亮字：二值化后比较
masks = [(f > 170) for f in frames]
segs, start = [], 0
for i in range(1, len(masks)):
    diff = np.logical_xor(masks[i], masks[i - 1]).mean()
    if diff > 0.004:
        segs.append((start, i))
        start = i
segs.append((start, len(masks)))
segs = [(a, b) for a, b in segs if b - a >= 2 and masks[(a + b) // 2].mean() > 0.002]

font = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 22)
TW = 1560  # 字幕在中间，裁掉两侧空白
x0 = (W - TW) // 2
sh = h // 2
sheet = Image.new('L', (TW // 2 + 90, sh * len(segs) + 4), 0)
dr = ImageDraw.Draw(sheet)
for k, (a, b) in enumerate(segs):
    f = frames[(a + b) // 2][:, x0:x0 + TW]
    im = Image.fromarray(f).resize((TW // 2, sh))
    sheet.paste(im, (90, k * sh))
    t = a / FPS
    dr.text((4, k * sh + sh // 2 - 11), f'{int(t // 60)}:{t % 60:04.1f}', fill=255, font=font)
sheet.save(out, quality=85)
print(len(segs), 'subtitles ->', out)
