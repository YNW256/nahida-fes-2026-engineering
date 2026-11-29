# 一块区域相对起始帧的绝对位置（每帧都和起始帧直接做相位相关，不累加，免得亚像素偏差越积越多）
# 用法（当模块用）：pos(视频, 起帧, 止帧, x, y, w, h, ref_last=False) -> (dx 列表, dy 列表)；帧号是视频文件里的帧号
import cv2, numpy as np
def pos(path, f0, f1, x, y, w, h, ref_last=False):
    cap = cv2.VideoCapture(path); cap.set(cv2.CAP_PROP_POS_FRAMES, f0)
    win = cv2.createHanningWindow((w, h), cv2.CV_32F); G = []
    for _ in range(f1 - f0 + 1):
        ok, fr = cap.read()
        if not ok: break
        G.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)[y:y + h, x:x + w])
    ref = G[-1] if ref_last else G[0]   # ref_last：和最后一帧比（比如字淡入，起始帧还看不见）
    X, Y = [], []
    for g in G:
        (dx, dy), _ = cv2.phaseCorrelate(ref.copy(), g.copy(), win); X.append(dx); Y.append(dy)
    return X, Y
