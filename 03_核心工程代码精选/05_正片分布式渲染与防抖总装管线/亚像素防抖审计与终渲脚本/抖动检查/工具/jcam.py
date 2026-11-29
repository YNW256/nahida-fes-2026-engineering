# 实拍素材的镜头晃动：整帧（缩到 480 宽）逐帧相位相关量全局位移，减掉 15 帧滑动平均剩下的就是「高频晃」；
# 按每秒统计高频晃的幅度（px，换算到 1920 宽），和镜头本身的平移速度分开
# 用法：python3 jcam.py 视频 [起秒 止秒]
import sys, cv2, numpy as np
p = sys.argv[1]; t0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0; t1 = float(sys.argv[3]) if len(sys.argv) > 3 else 1e9
cap = cv2.VideoCapture(p); fps = cap.get(cv2.CAP_PROP_FPS); W = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
cap.set(cv2.CAP_PROP_POS_MSEC, t0 * 1000)
prev = None; D = []; Rr = []; k = 1920 / 480
win = None
while cap.get(cv2.CAP_PROP_POS_MSEC) < t1 * 1000:
    ok, fr = cap.read()
    if not ok: break
    g = cv2.cvtColor(cv2.resize(fr, (480, int(480 * fr.shape[0] / fr.shape[1]))), cv2.COLOR_BGR2GRAY).astype(np.float32)
    if win is None: win = cv2.createHanningWindow((g.shape[1], g.shape[0]), cv2.CV_32F)
    if prev is not None:
        (dx, dy), r = cv2.phaseCorrelate(prev.copy(), g.copy(), win); D.append((dx * k, dy * k)); Rr.append(r)
    prev = g
D = np.array(D); Rr = np.array(Rr)
def sm(v, n=15): return np.convolve(np.pad(v, n // 2, mode='edge'), np.ones(n) / n, 'valid')
print(f'{p.split("/")[-1]}  {fps:.2f} fps  {len(D)} 帧  原宽 {W:.0f}')
print(' 秒   平移速度x/y(px/帧)  高频晃 x/y sd(px/帧)  可信')
for s in range(0, len(D) // int(round(fps))):
    sl = slice(int(s * fps), int((s + 1) * fps)); ok = Rr[sl] > .1
    vx, vy = D[sl, 0], D[sl, 1]
    hx = (D[:, 0] - sm(D[:, 0]))[sl]; hy = (D[:, 1] - sm(D[:, 1]))[sl]
    print(f'{t0 + s:5.0f}  {vx.mean():+6.2f} {vy.mean():+6.2f}       {hx.std():5.2f} {hy.std():5.2f}        {ok.mean():.2f}')
