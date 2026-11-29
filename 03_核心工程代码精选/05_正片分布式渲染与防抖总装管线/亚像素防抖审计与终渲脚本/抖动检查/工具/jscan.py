# 逐帧分区量位移（相位相关，亚像素），找抖动：
#   把画面切成 GX×GY 块，每块和上一帧比出 (dx, dy)；
#   抖 = 位移在平滑趋势上下来回跳（残差大、正负交替），或者本该静止/匀速的块突然跳一下。
# 用法：python3 jscan.py 视频 [t0 t1] [--grid 8x6] [--csv out.csv]
import sys, cv2, numpy as np, argparse
ap = argparse.ArgumentParser()
ap.add_argument('path'); ap.add_argument('t0', nargs='?', type=float, default=0); ap.add_argument('t1', nargs='?', type=float, default=1e9)
ap.add_argument('--grid', default='8x6'); ap.add_argument('--csv'); ap.add_argument('--npz')
a = ap.parse_args()
GX, GY = map(int, a.grid.split('x'))
cap = cv2.VideoCapture(a.path); fps = cap.get(cv2.CAP_PROP_FPS)
cap.set(cv2.CAP_PROP_POS_FRAMES, int(a.t0 * fps))
W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
tw, th = W // GX, H // GY
win = cv2.createHanningWindow((tw, th), cv2.CV_32F)
prev = None; D = []; R = []; M = []; F = []
fi = int(a.t0 * fps)
while fi < a.t1 * fps:
    ok, fr = cap.read()
    if not ok: break
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    if prev is not None:
        d = np.zeros((GY, GX, 2), np.float32); r = np.zeros((GY, GX), np.float32); m = np.zeros((GY, GX), np.float32)
        for j in range(GY):
            for i in range(GX):
                A = prev[j*th:(j+1)*th, i*tw:(i+1)*tw]; B = g[j*th:(j+1)*th, i*tw:(i+1)*tw]
                m[j, i] = np.abs(A - B).mean()
                if A.std() < 1.5 and B.std() < 1.5:   # 没纹理的块（纯色）量不出位移
                    r[j, i] = 0; continue
                (dx, dy), rr = cv2.phaseCorrelate(A.copy(), B.copy(), win)  # 注意：phaseCorrelate 会把窗乘进输入里，必须传副本
                d[j, i] = (dx, dy); r[j, i] = rr
        D.append(d); R.append(r); M.append(m); F.append(fi)
    prev = g; fi += 1
D = np.array(D); R = np.array(R); M = np.array(M); F = np.array(F)
if a.npz: np.savez(a.npz, D=D, R=R, M=M, F=F, fps=fps, grid=(GX, GY), size=(W, H))
print(f'{a.path}  fps {fps:.0f}  帧 {F[0] if len(F) else 0}–{F[-1] if len(F) else 0}  {W}x{H}  块 {GX}x{GY}')
