"""声画对位：在一个时间窗里，对齐画面运动和音频起音，画成一张图。

用法: /usr/bin/python3 av_align.py <视频> <起点秒> <时长秒> <输出png> [标题]
按 60fps 对齐。打印:
- 画面运动峰值（逐帧平均像素差的局部峰）
- 音频起音点（频谱通量的局部峰），附音色亮度（频谱质心 Hz）、响度（dBFS），
  以及离它最近的画面峰差几帧（正数 = 声音晚于画面）
- 窗口前 0.5 s、中段、后 0.5 s 的平均响度，用来看转场时音乐有没有压低
"""
import subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

src, t0, dur, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
title = sys.argv[5] if len(sys.argv) > 5 else ''
FPS, SR = 60, 48000
HOP = SR // FPS
W, H = 320, 180


def nice(cmd):
    return ['nice', '-n', '10'] + cmd


# 画面：逐帧运动量
p = subprocess.Popen(nice(['ffmpeg', '-v', 'error', '-threads', '4', '-ss', str(t0), '-i', src, '-t', str(dur),
                           '-vf', f'fps={FPS},scale={W}:{H},format=gray', '-f', 'rawvideo', '-']),
                     stdout=subprocess.PIPE)
frames = []
while True:
    b = p.stdout.read(W * H)
    if len(b) < W * H:
        break
    frames.append(np.frombuffer(b, np.uint8).astype(np.int16))
motion = np.array([0.0] + [np.abs(frames[i] - frames[i - 1]).mean() for i in range(1, len(frames))])
luma = np.array([f.mean() for f in frames])

# 音频：响度、通量、质心
a = subprocess.run(nice(['ffmpeg', '-v', 'error', '-ss', str(t0), '-i', src, '-t', str(dur), '-vn',
                         '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']), capture_output=True).stdout
x = np.frombuffer(a, np.float32)
N = 2048
win = np.hanning(N)
nh = max(1, (len(x) - N) // HOP)
spec = np.array([np.abs(np.fft.rfft(x[i * HOP:i * HOP + N] * win)) for i in range(nh)])
freqs = np.fft.rfftfreq(N, 1 / SR)
rms_db = np.array([20 * np.log10(np.sqrt(np.mean(x[i * HOP:i * HOP + N] ** 2)) + 1e-9) for i in range(nh)])
logspec = np.log1p(spec * 10)
flux = np.concatenate([[0], np.maximum(logspec[1:] - logspec[:-1], 0).sum(1)])
cent = (spec * freqs).sum(1) / (spec.sum(1) + 1e-9)


def peaks(v, k=3.0, gap=4):
    med = np.median(v)
    mad = np.median(np.abs(v - med)) + 1e-9
    th = med + k * mad
    idx = [i for i in range(1, len(v) - 1)
           if v[i] > th and v[i] == v[max(0, i - gap):i + gap + 1].max()]
    return idx, th


vp, _ = peaks(motion, 4.0, 6)
ap, _ = peaks(flux, 3.5, 4)

fmt = lambda i: f'{t0 + i / FPS:7.2f}s(f{i:3d})'
print(f'== {title} [{t0}–{t0 + dur}]')
print('画面峰:', ', '.join(f'{fmt(i)} {motion[i]:.1f}' for i in vp))
for i in ap:
    near = min(vp, key=lambda j: abs(j - i)) if vp else None
    d = '' if near is None else f'离画面峰 {i - near:+d} 帧'
    print(f'起音 {fmt(i)} 质心 {cent[i]:6.0f}Hz 响度 {rms_db[i]:6.1f}dB 通量 {flux[i]:6.1f} {d}')
n = len(rms_db)
seg = lambda s, e: float(np.mean(rms_db[max(0, s):max(s + 1, e)]))
print(f'平均响度 前0.5s {seg(0, 30):.1f} | 中段 {seg(30, n - 30):.1f} | 后0.5s {seg(n - 30, n):.1f} dBFS')

# 画图：上=画面运动+亮度，下=响度+通量，竖线=起音
PW, PH = 1400, 520
img = Image.new('RGB', (PW, PH), 'white')
dr = ImageDraw.Draw(img)
font = ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc', 16)
L, R = 60, PW - 20
n_all = max(len(motion), len(flux))
X = lambda i: L + (R - L) * i / max(1, n_all - 1)


def plot(v, y0, y1, color, lo=None, hi=None):
    lo = np.min(v) if lo is None else lo
    hi = np.max(v) if hi is None else hi
    pts = [(X(i), y1 - (y1 - y0) * (float(val) - lo) / (hi - lo + 1e-9)) for i, val in enumerate(v)]
    dr.line(pts, fill=color, width=2)


dr.text((L, 4), title, fill='black', font=font)
plot(motion, 30, 230, (40, 120, 40))
plot(luma, 30, 230, (180, 180, 180), 0, 255)
plot(rms_db, 280, 480, (60, 60, 200), -60, 0)
plot(flux, 280, 480, (220, 120, 0))
for i in ap:
    dr.line([(X(i), 270), (X(i), 490)], fill=(220, 60, 60), width=1)
for i in vp:
    dr.line([(X(i), 25), (X(i), 235)], fill=(40, 120, 40), width=1)
for s in range(0, int(dur * FPS) + 1, 30):
    dr.line([(X(s), 490), (X(s), 498)], fill='black')
    dr.text((X(s) - 14, 500), f'{t0 + s / FPS:.1f}', fill='black', font=font)
dr.text((4, 120), '画面', fill=(40, 120, 40), font=font)
dr.text((4, 370), '声音', fill=(60, 60, 200), font=font)
img.save(out)
