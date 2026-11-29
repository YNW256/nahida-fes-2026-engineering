# 慢放放大对比片：从视频里裁一块、最近邻放大、每帧重复 n 次（慢放），叠固定的参考竖线和中文标注
# 用法：python3 jslow.py 输入.mp4 输出.mp4 x y w h 放大 慢放 "标注" [起始帧号] [参考线x,...（裁剪坐标）]
import sys, os, subprocess, tempfile, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
src, out, x, y, w, h, k, slow, label = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:9]), sys.argv[9]
f0 = int(sys.argv[10]) if len(sys.argv) > 10 else 0
lines = [int(v) for v in sys.argv[11].split(',')] if len(sys.argv) > 11 else []
font = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 30)
tmp = tempfile.mkdtemp(); cap = cv2.VideoCapture(src); n = 0; idx = 0
while True:
    ok, fr = cap.read()
    if not ok: break
    c = cv2.resize(fr[y:y + h, x:x + w], (w * k, h * k), interpolation=cv2.INTER_NEAREST)
    im = Image.fromarray(cv2.cvtColor(c, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(im)
    for lx in lines: d.line([(lx * k, 0), (lx * k, h * k)], fill=(230, 30, 30), width=2)
    d.rectangle([0, 0, w * k, 50], fill=(255, 255, 255))
    d.text((14, 8), f'{label}   第 {f0 + n} 帧', font=font, fill=(30, 30, 30))
    for _ in range(slow):
        im.save(f'{tmp}/{idx:05d}.png'); idx += 1
    n += 1
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '60', '-i', f'{tmp}/%05d.png', '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-threads', '4', out], check=True)
print(out, n, '帧 ×', slow)
