# -*- coding: utf-8 -*-
"""撕邮票的运动（10-23 第三版，用户："撕下票的动画还不够自然与流畅"）。
上一版问题（逐帧看出来的）：揭下那一刻卷曲像弹簧一样弹平、整张又落回原位；之后在原地停了一秒才翻、才飞；翻转是原地转卡片；
最后放大拖着长尾巴慢慢蹭到位。几个摆动周期互不相干，看着乱。
这版在引擎里按物理逐帧算好（240 Hz 积分、120 Hz 输出给播放器插值），所有通道都一阶连续：
  · 揭（Tp）：手指从右下角斜着往左上拉，卷曲沿对角线推进、越拉越快；纸被揭起的部分朝镜头抬起。
  · 揭下：卷曲不会瞬间弹平——每一条的角度是一个欠阻尼弹簧，从揭下时的角度和角速度出发，追着「慢慢放松的残余卷曲 + 飘动」走；
    整张以自己的中心为转心（揭的时候用平移补偿保证没揭的部分不动，揭下以后这个平移直接接上飞行路线，速度连续）。
  · 飞（Tf）：先顺着揭的方向往左上、朝镜头飘起来（放大一点、带一点侧倾），同时整张翻一圈（翻转和移动绑在一起，像树叶翻身），
    再划一道弧到屏幕中央、放大到图案区刚好盖满；飘动是一条从下往上走的弯曲波 + 整张前后摇，幅度先起后落，落地前归零。
  · 落：最后 0.3 秒摊平，缩放只有 1% 的轻顿，没有长尾巴。
输出给播放器：每个采样 [X, Y, Z, S, rz, ry, wB, sh, oy, oz, θ_0 … θ_{N-1}]（长度单位是画面单位，播放器乘 px/单位）"""
import math
import numpy as np

def hermite(ts, keys):
    """keys = [(t, v, dv)]，分段三次埃尔米特（一阶连续）"""
    out = np.empty_like(ts)
    for i, t in enumerate(ts):
        if t <= keys[0][0]: out[i] = keys[0][1]; continue
        if t >= keys[-1][0]: out[i] = keys[-1][1]; continue
        for (t0, v0, d0), (t1, v1, d1) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                h = t1 - t0; u = (t - t0) / h
                h00, h10, h01, h11 = 2*u**3 - 3*u**2 + 1, u**3 - 2*u**2 + u, -2*u**3 + 3*u**2, u**3 - u**2
                out[i] = h00 * v0 + h10 * h * d0 + h01 * v1 + h11 * h * d1; break
    return out

def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def simulate(tear_box, art, L, H, Tp=.6, Tf=1.95, N=46, phi=-35.0, hz=120, sub=2):
    x0, y0, x1, y1 = tear_box; ax0, ay0, ax1, ay1 = art
    SW, SH = x1 - x0, y1 - y0; PHI = math.radians(phi)
    Wb = SW * abs(math.cos(PHI)) + SH * abs(math.sin(PHI)); Hb = SW * abs(math.sin(PHI)) + SH * abs(math.cos(PHI))
    hs = Hb / N; s = (np.arange(N) + .5) * hs
    k = L / (ax1 - ax0); c2 = np.array([SW / 2, SH / 2]); A = np.array([(ax0 + ax1) / 2 - x0, (ay0 + ay1) / 2 - y0])
    dt = 1.0 / (hz * sub); T = Tp + Tf; nS = int(round(T * hz)) + 1
    # ---- 揭：卷曲前沿和抬起角 ----
    s_det = .22 * Hb; Rc = .13 * Hb
    def peel_theta(tau):
        u = min(1.0, tau / Tp); e = u * u * (1.6 - .6 * u)
        s0 = Hb - (Hb - s_det) * e; thmax = .55 + .95 * (u * u * (3 - 2 * u))
        return np.minimum(thmax, np.maximum(0.0, (s - s0) / Rc))
    def chain(th):
        ys = np.concatenate([[0], np.cumsum(hs * np.cos(th))]); zs = np.concatenate([[0], np.cumsum(hs * np.sin(th))])
        m = N // 2; return ys, zs, ys[m], zs[m]          # 中点（第 m 条的起点 = 纸的中线）
    def rotphi(dy): return np.array([-dy * math.sin(PHI), dy * math.cos(PHI)])
    # 揭的阶段：中心锚定 + 平移补偿（没揭的部分不动）
    def peel_state(tau):
        th = peel_theta(tau); ys, zs, ym, zm = chain(th)
        dy = ym - Hb / 2; xy = rotphi(dy)
        return th, xy, zm, (Hb / 2 - ym), -zm          # θ、容器平移 XY、Z、链起点 oy、oz
    th_d, xy_d, z_d, _, _ = peel_state(Tp); eps = 1e-3
    th_m, xy_m, z_m, _, _ = peel_state(Tp - eps)
    vth = (th_d - th_m) / eps; vxy = (xy_d - xy_m) / eps; vz = (z_d - z_m) / eps
    # ---- 飞：主路线（埃尔米特，落地位置精确）----
    tf = np.arange(0, Tf + 1e-9, dt)
    XYf = np.array([L / 2 - x0 - c2[0] - k * (A[0] - c2[0]), H / 2 - y0 - c2[1] - k * (A[1] - c2[1])])          # 落地：图案中心对屏幕中心
    # 第二版路线（逐帧看 v6：揭下后还在原地翻了半秒，最后又拖着尾巴慢慢蹭到位）：揭下立刻顺势往左上飘起来、边飘边翻身边变大，
    # 到最高点后再轻轻地往右下「落」进画面中央；最后 0.4 秒只剩 1% 的轻顿
    rest_c = np.array([x0 + c2[0], y0 + c2[1]])
    m = min(L, H); t1 = .72          # 飘到的最高点：顺着揭的方向往左上（偏离「起点—终点」那条线，轨迹是一道不打结的弧）；按短边算，任何比例都一样的手感
    Sa = 1 + (k - 1) * .37
    apex = rest_c + np.array([-.45 * m, -.30 * H])          # 最高点别把放大后的纸甩出画面太多（超宽屏的全景票本来就大）
    apex = np.array([max(.16 * L, .42 * Sa * SW, apex[0]), max(.24 * H, .42 * Sa * SH, apex[1])])
    P1 = apex - rest_c
    dv = XYf - P1; ca, sa = math.cos(math.radians(-45)), math.sin(math.radians(-45))
    v1 = np.array([dv[0] * ca - dv[1] * sa, dv[0] * sa + dv[1] * ca]) / (Tf - t1) * .9          # 朝终点的方向往「上」偏 45°：到最高点后先往前滑、再落下来
    P2 = XYf + (P1 - XYf) * .03; t2 = Tf - .4
    X = hermite(tf, [(0, xy_d[0], vxy[0]), (t1, P1[0], v1[0]), (t2, P2[0], (XYf[0] - P1[0]) * .12), (Tf, XYf[0], 0)])
    Y = hermite(tf, [(0, xy_d[1], vxy[1]), (t1, P1[1], v1[1]), (t2, P2[1], (XYf[1] - P1[1]) * .12), (Tf, XYf[1], 0)])
    Zt = hermite(tf, [(0, z_d, vz), (.7, 0, 0), (Tf, 0, 0)])
    Sa = 1 + (k - 1) * .37
    S = hermite(tf, [(0, 1, .9), (t1, Sa, (k - 1) * .78), (t2, k * .975, k * .25), (Tf - .17, k * 1.008, 0), (Tf, k, 0)])
    ry = hermite(tf, [(0, 0, -150), (.42, -180, -480), (1.0, -360, 0), (Tf, -360, 0)])          # 翻身和飘起来绑在一起；背面只露约 0.3 秒，中间转得最快（一甩）
    rz = hermite(tf, [(0, 0, -45), (t1 * .7, -20, 0), (t2 - .2, 5, 0), (Tf, 0, 0)])
    wB = sstep(tf / 1.25)
    # ---- 飞：每一条的角度 = 欠阻尼弹簧，追着「残余卷曲 + 飘动 + 整张前后摇」----
    env = sstep(tf / .3) * (1 - sstep((tf - .55) / (Tf - 1.0)))
    th = th_d.copy(); vt = vth.copy(); om = 2 * math.pi * 1.7; ze = .5
    flat_w = 1 - sstep((tf - (Tf - .45)) / .3)          # 落地前压平
    TH = np.empty((len(tf), N))
    for i, t in enumerate(tf):
        resid = th_d * .45 * math.exp(-t / .8)
        rock = env[i] * .42 * math.sin(2 * math.pi * 1.05 * t + .2)
        wave = env[i] * .38 * np.sin(2 * math.pi * 1.35 * t - 2.4 * s / Hb)
        bow = env[i] * .55 * (s / Hb - .5) * math.sin(2 * math.pi * .8 * t + 1.1)
        tgt = resid + rock + wave + bow
        acc = om * om * (tgt - th) - 2 * ze * om * vt
        vt = vt + acc * dt; th = th + vt * dt
        TH[i] = th * flat_w[i]
    # ---- 合起来、按 hz 采样 ----
    rows = []
    for j in range(nS):
        t = j / hz
        if t <= Tp:
            thp, xy, z, oy, oz = peel_state(t)
            lift = min(1.0, t / Tp)
            rows.append([xy[0], xy[1], z, 1.0, 0.0, 0.0, 0.0, lift, oy, oz] + list(thp))
        else:
            i = min(len(tf) - 1, int(round((t - Tp) / dt)))
            thv = TH[i]; ys, zs, ym, zm = chain(thv)
            shadow = max(0.0, 1 - (t - Tp) / .45)
            rows.append([X[i], Y[i], Zt[i], S[i], rz[i], ry[i], wB[i], shadow, Hb / 2 - ym, -zm] + list(thv))
    return dict(hz=hz, n=nS, N=N, Hb=Hb, Wb=Wb, phi=phi, Tp=Tp, Tf=Tf, rows=[[round(v, 4) for v in r] for r in rows])
