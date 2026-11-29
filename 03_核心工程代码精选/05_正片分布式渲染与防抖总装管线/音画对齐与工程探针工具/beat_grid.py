"""估节拍网格，再看给定的画面事件离最近的拍差几帧。

用法: [BPM_RANGE=最小,最大] /usr/bin/python3 beat_grid.py <视频> <事件秒,逗号分隔> [起 止]
做法：频谱通量做起音包络 → 自相关找 70–180 BPM 的拍长 → 扫相位让拍点落在包络最大处。
输出：BPM、拍长、相位，每个事件离最近拍点（也看半拍）差几帧（60fps）。
"""
import subprocess, sys
import numpy as np

src = sys.argv[1]
events = [float(v) for v in sys.argv[2].split(',') if v]
t_lo = float(sys.argv[3]) if len(sys.argv) > 3 else 0
t_hi = float(sys.argv[4]) if len(sys.argv) > 4 else 1e9
SR, HOP = 22050, 220  # 包络分辨率约 10 ms
a = subprocess.run(['nice', '-n', '10', 'ffmpeg', '-v', 'error', '-i', src, '-vn', '-ac', '1', '-ar', str(SR),
                    '-f', 'f32le', '-'], capture_output=True).stdout
x = np.frombuffer(a, np.float32)
N = 1024
win = np.hanning(N)
frames = (len(x) - N) // HOP
S = np.log1p(10 * np.abs(np.array([np.fft.rfft(x[i * HOP:i * HOP + N] * win) for i in range(frames)])))
env = np.concatenate([[0], np.maximum(S[1:] - S[:-1], 0).sum(1)])
t = np.arange(len(env)) * HOP / SR
sel = (t >= t_lo) & (t <= min(t_hi, t[-1]))
e = env[sel] - np.median(env[sel])
e[e < 0] = 0
ac = np.correlate(e, e, 'full')[len(e) - 1:]
lags = np.arange(len(ac)) * HOP / SR
import os
BMIN, BMAX = (float(v) for v in os.environ.get('BPM_RANGE', '70,180').split(','))
ok = (lags >= 60 / BMAX) & (lags <= 60 / BMIN)
best = lags[ok][np.argmax(ac[ok])]
# 细化：在最优拍长附近用梳状滤波打分
cands = np.linspace(best * 0.97, best * 1.03, 121)
tt = t[sel]


def comb(P, ph):
    beats = np.arange(tt[0] + ph, tt[-1], P)
    idx = np.clip(((beats - tt[0]) * SR / HOP).astype(int), 0, len(e) - 1)
    return e[idx].sum()


score, P, ph = max((comb(P, ph), P, ph) for P in cands for ph in np.linspace(0, P, 50, endpoint=False))
print(f'BPM {60 / P:.2f}  拍长 {P:.4f}s  首拍 {tt[0] + ph:.3f}s')
for ev in events:
    k = round((ev - tt[0] - ph) / P)
    nb = tt[0] + ph + k * P
    d = (ev - nb) * 60
    half = ' (约在半拍上)' if abs(abs(d) - P * 30) < 4 else ''
    print(f'事件 {ev:7.2f}s  最近拍 {nb:7.3f}s  差 {d:+6.1f} 帧{half}')
