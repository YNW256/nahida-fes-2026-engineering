# 全片包装段抖动初筛：每段逐帧分区（8×6 块）量位移（相位相关，亚像素），找两种抖：
#   吸附：本来每帧走零点几像素，被浏览器吸到整像素以后变成「停停停跳」——位移扎堆在整数上、方向一致；
#   来回抖：相邻两帧位移方向相反。
# 用法：python3 jflag.py 输出目录 视频1 视频2 ...      （量完存 npz）
#       python3 jflag.py --re 输出目录                 （不重新量，拿存好的 npz 重新判）
import sys, os, json, cv2, numpy as np
GX, GY, WIN = 8, 6, 24
def scan(path):
    cap = cv2.VideoCapture(path); fps = cap.get(cv2.CAP_PROP_FPS)
    W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    tw, th = W // GX, H // GY
    win = cv2.createHanningWindow((tw, th), cv2.CV_32F)
    prev = None; D = []; R = []; M = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        if prev is not None:
            d = np.zeros((GY, GX, 2), np.float32); r = np.zeros((GY, GX), np.float32); m = np.zeros((GY, GX), np.float32)
            for j in range(GY):
                for i in range(GX):
                    A = prev[j*th:(j+1)*th, i*tw:(i+1)*tw]; B = g[j*th:(j+1)*th, i*tw:(i+1)*tw]
                    m[j, i] = np.abs(A - B).mean()
                    if A.std() < 1.5 or B.std() < 1.5: continue
                    (dx, dy), rr = cv2.phaseCorrelate(A.copy(), B.copy(), win)
                    d[j, i] = (dx, dy); r[j, i] = rr
            D.append(d); R.append(r); M.append(m)
        prev = g
    return np.array(D), np.array(R), np.array(M), fps
def sm(v, n=7):
    p = np.pad(v, n // 2, mode='edge'); return np.convolve(p, np.ones(n) / n, 'valid')
def flags(D, R, M):
    """吸附：位移扎堆在整数上（|d - round(d)| < .12 的帧 ≥ 85%）、却又不是一直同一个整数（有跳）、方向一致——
         = 本来每帧走零点几像素，被吸到整像素后变成「停停停跳」。
       来回抖：相邻两帧位移方向相反（都 > .2 px）的比例 ≥ 25%。
       都只看慢动的块（窗口内 |d| 最大 < 3 px/帧，960 宽），相位相关不可信的窗口跳过。"""
    T = len(D); snap = np.zeros((T, GY, GX), bool); osc = np.zeros((T, GY, GX), bool)
    for j in range(GY):
        for i in range(GX):
            for c in (0, 1):
                v = D[:, j, i, c]
                for t0 in range(0, max(1, T - WIN + 1), WIN // 3):
                    sl = slice(t0, t0 + WIN)
                    if (R[sl, j, i] > .2).mean() < .9: continue
                    w = v[sl]
                    if np.abs(w).max() > 3 or (M[sl, j, i] > .02).mean() < .3: continue
                    q = (np.abs(w - np.round(w)) < .12).mean()
                    jumps = w[np.abs(w) > .4]
                    same = len(jumps) and max((jumps > 0).mean(), (jumps < 0).mean())
                    if q >= .85 and len(jumps) >= 2 and len(jumps) <= WIN - 2 and same >= .8 and np.abs(np.round(w)).max() <= 2:
                        snap[sl, j, i] = True
                    s = np.sign(np.where(np.abs(w) > .2, w, 0))
                    if np.mean((s[1:] * s[:-1]) < 0) >= .25: osc[sl, j, i] = True
    return snap, osc
re_ = sys.argv[1] == '--re'; args = sys.argv[2:] if re_ else sys.argv[1:]
out = args[0]; os.makedirs(out, exist_ok=True)
summary = {}
items = sorted(f for f in os.listdir(out) if f.endswith('.npz')) if re_ else args[1:]
for path in items:
    name = os.path.splitext(os.path.basename(path))[0]
    if re_:
        z = np.load(f'{out}/{path}'); D, R, M, fps = z['D'], z['R'], z['M'], float(z['fps'])
    else:
        D, R, M, fps = scan(path)
        np.savez_compressed(f'{out}/{name}.npz', D=D, R=R, M=M, fps=fps)
    snap, osc = flags(D, R, M)
    segs = []
    for kind, arr in (('吸附', snap), ('来回抖', osc)):
        n = arr.reshape(len(arr), -1).sum(1); t = 0
        while t < len(n):
            if n[t] >= 1:
                s = t
                while t < len(n) and n[t] >= 1: t += 1
                tiles = sorted({(int(j), int(i)) for j, i in zip(*np.where(arr[s:t].any(0)))})
                segs.append({'类': kind, '帧': [s + 1, t], '秒': [round((s + 1) / fps, 2), round(t / fps, 2)], '块数峰值': int(n[s:t].max()), '块': tiles})
            t += 1
    summary[name] = {'帧数': len(D) + 1, 'fps': fps, '疑点': segs}
    print(name, len(D) + 1, '帧', ' | '.join(f"{g['类']} {g['秒'][0]}–{g['秒'][1]}s 块{g['块数峰值']} {g['块'][:6]}" for g in segs) or '无', flush=True)
json.dump(summary, open(f'{out}/summary{"_re" if re_ else "_" + str(os.getpid())}.json', 'w'), ensure_ascii=False, indent=1)
