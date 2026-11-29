# 优化实验「原画回贴」：保留 GPT 全套拆分的 18 个部件（形状、层序、位置、动作参数），每层看得见的像素换回画师原画，
# 只在静止时被前面完全盖住的地方保留 GPT 画的像素。输出和 GPT 的 分层_对齐/ 同名、同位置、同尺寸，可以直接替换。
# python3 hybrid.py   → 优化实验_原画回贴/分层_对齐/*.png、layers.json（照抄）、面部覆盖（照抄）
import json, shutil
import numpy as np, cv2
from PIL import Image
from common import *
from decompose import CR, CW, CH, paste, smooth, lab, glow_fix

G = os.path.join(PACK, 'GPT全套拆分_20261022')
OUTD = os.path.join(PACK, '优化实验_原画回贴')

def main():
    doc = json.load(open(os.path.join(G, 'layers.json')))
    Ls = sorted(doc['layers'], key=lambda l: -l['z'])                     # 前 → 后
    face = dict(name='面部覆盖', alignedFile='面部覆盖/原画五官与面颊_覆盖.png', x=2250, y=220, z=99)
    Ls = [face] + Ls                                                       # 面部覆盖本来就是原画，放最前
    n = len(Ls)
    R = glow_fix(paste(load(CHAR), (0, 0, W, H)))
    Ra0 = R[..., 3].copy(); Rc = R[..., :3] * Ra0[..., None]; Ra = Ra0.copy()
    X, box = [], []
    for L in Ls:
        im = np.asarray(Image.open(os.path.join(G, L['alignedFile'])).convert('RGBA'))
        h_, w_ = im.shape[:2]; b = (L['x'], L['y'], L['x'] + w_, L['y'] + h_)
        X.append(paste(im, b)); box.append(b)
    # ---- 给原画每个像素挑归属层（半分辨率算） -------------------------------------------------------------
    S = 2; sw, sh = CW // S, CH // S
    rs = lambda a: cv2.resize(a, (sw, sh), interpolation=cv2.INTER_AREA)
    O = rs(np.clip(R[..., :3], 0, 1)); Olab = lab(cv2.GaussianBlur(O, (0, 0), 1.5))
    a0 = rs(Ra0)
    best = np.full((sh, sw), 1e9, np.float32); pick = np.full((sh, sw), 255, np.uint8)
    dE = np.full((n, sh, sw), 1e9, np.float32)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))           # 半分辨率 8 px = 原图 16 px
    for i in range(n):
        A = rs(X[i][..., 3]); m = (A > .5).astype(np.uint8)
        if not m.any(): continue
        dil = cv2.dilate(m, ker) > 0
        # 颜色往外延到放宽的那一圈（取最近的部件像素）
        _, idx = cv2.distanceTransformWithLabels(1 - m, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.nonzero(m); lutc = np.zeros((idx.max() + 1, 3), np.float32)
        C = rs(X[i][..., :3]); lutc[idx[ys, xs]] = C[ys, xs]
        Cext = lutc[idx]
        d = np.linalg.norm(lab(cv2.GaussianBlur(Cext, (0, 0), 1.5)) - Olab, axis=-1)
        dE[i] = np.where(dil, d, 1e9)
    dE = dE.astype(np.float16)
    best = dE.min(0).astype(np.float32)
    solid = a0 > .5
    for i in range(n):                                                     # 前面的层优先，除非它的颜色明显不如别的层像原画
        sel = solid & (pick == 255) & (dE[i] <= best + 10) & (dE[i] < 1e8)
        pick[sel] = i
    # 没被任何层盖住的实心像素、以及外圈柔光：归最近的已定像素
    ok = pick < 255
    _, idx = cv2.distanceTransformWithLabels((~ok).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(ok); lutl = np.zeros(idx.max() + 1, np.uint8); lutl[idx[ys, xs]] = pick[ys, xs]
    pick = lutl[idx]
    # 去掉零星的碎点：每层 one-hot 糊一下取最大
    acc = np.zeros((sh, sw), np.float32); lab2 = np.zeros((sh, sw), np.uint8)
    for i in range(n):
        v = cv2.GaussianBlur((pick == i).astype(np.float32), (0, 0), 1.5)
        lab2 = np.where(v > acc, i, lab2).astype(np.uint8); acc = np.maximum(acc, v)
    # 会动的 7 层：GPT 的范围是它重画那一版的，和原画的发缕、布边对不齐（它的躯干层里还画了一部分头发）。
    # 用 GPT 范围当种子（往里收 10 px 肯定是、往外放 30 px 外肯定不是），中间交给 GrabCut 按原画自己的颜色分；
    # 只和身后不动的层交换像素，不碰前面的层和别的会动层
    MOV0 = [i for i, L in enumerate(Ls) if L['name'].split('_')[0].isdigit() and int(L['name'].split('_')[0]) in (1, 2, 3, 4, 5, 14, 15)]
    zof = lambda i: Ls[i]['z']
    # 只用在鬓发（白绿头发 vs 深色衣领、肤色）和两只胳膊（肤色、金色 vs 绿色披帛）这种颜色分得开的地方；
    # 披帛几片颜色太像、马尾和头发都是白的，用了反而分错
    GC = [i for i, L in enumerate(Ls) if L['name'].split('_')[0].isdigit() and int(L['name'].split('_')[0]) in (14, 15, 9, 10)]
    for i in GC:
        x0, y0, x1, y1 = [int(v) for v in box[i]]
        bx0, by0 = max(0, (x0 - CR[0]) // S), max(0, (y0 - CR[1]) // S); bx1, by1 = min(sw, (x1 - CR[0]) // S), min(sh, (y1 - CR[1]) // S)
        A = rs(X[i][..., 3])[by0:by1, bx0:bx1] > .5
        if A.sum() < 50: continue
        img = (np.clip(O[by0:by1, bx0:bx1], 0, 1) * 255).astype(np.uint8)[..., ::-1].copy()
        k10 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)); k30 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))
        mk = np.full(A.shape, cv2.GC_PR_BGD, np.uint8)
        mk[cv2.dilate(A.astype(np.uint8), k10) > 0] = cv2.GC_PR_FGD
        mk[cv2.erode(A.astype(np.uint8), k10) > 0] = cv2.GC_FGD
        mk[cv2.dilate(A.astype(np.uint8), k30) == 0] = cv2.GC_BGD
        mk[a0[by0:by1, bx0:bx1] < .3] = cv2.GC_BGD
        cur = lab2[by0:by1, bx0:bx1]
        front = np.zeros(A.shape, bool)
        for j in range(n):                                                 # 不能从前面的层拿；会动的层之间也不互相拿
            if zof(j) > zof(i) or (i in MOV0 and j in MOV0 and j != i): front |= cur == j
        mk[front] = cv2.GC_BGD
        bg_, fg_ = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(img, mk, None, bg_, fg_, 5, cv2.GC_INIT_WITH_MASK)
        fg = (mk == cv2.GC_FGD) | (mk == cv2.GC_PR_FGD)
        took = fg & ~front & (cur != i); gave = (cur == i) & ~fg & (a0[by0:by1, bx0:bx1] > .5)
        cur[took] = i
        if gave.any():                                                     # 让出去的像素：交给周围最近的、身后不动的层
            other = (cur != i) & ~gave
            _, idx2 = cv2.distanceTransformWithLabels((~other).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
            ys2, xs2 = np.nonzero(other); lt = np.zeros(idx2.max() + 1, np.uint8); lt[idx2[ys2, xs2]] = cur[ys2, xs2]
            cur[gave] = lt[idx2][gave]
        lab2[by0:by1, bx0:bx1] = cur
        print('GrabCut', Ls[i]['name'], '多认领 %d、让出 %d（半分辨率像素）' % (took.sum(), gave.sum()))
    # 会动的 7 层（披帛 1–4、马尾 5、鬓发 14/15）把自己外缘一圈（描线、抗锯齿边）也认领走，只从不动的层里拿，免得摆动时留下一串描线碎点
    MOV = [i for i, L in enumerate(Ls) if L['name'].split('_')[0].isdigit() and int(L['name'].split('_')[0]) in (1, 2, 3, 4, 5, 14, 15)]
    movmask = np.isin(lab2, MOV)
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))                     # 半分辨率 3 px = 原图约 6 px
    behind = lambda i: np.isin(lab2, [j for j in range(n) if Ls[j]['z'] < Ls[i]['z'] and j not in MOV])
    for i in MOV:                                                          # 只拿身后那层的边：前面的东西（手、头发）的描线是它自己的
        grow = (cv2.dilate((lab2 == i).astype(np.uint8), k3) > 0) & behind(i) & (a0 > .02)
        lab2[grow] = i
    # 每层只能放进它自己的框（输出要和 GPT 的框同位置同尺寸）：落在框外的像素，改给框装得下、颜色最像的那层
    inb = np.zeros((n, sh, sw), bool)
    for i in range(n):
        x0, y0, x1, y1 = [int(v) for v in box[i]]
        inb[i, max(0, (y0 - CR[1] + 1) // S):max(0, (y1 - CR[1]) // S), max(0, (x0 - CR[0] + 1) // S):max(0, (x2 := x1 - CR[0]) // S)] = True
    bad = ~np.take_along_axis(inb, lab2[None].astype(np.int64), 0)[0] & (a0 > .02)
    if bad.any():
        ys, xs = np.nonzero(bad); dd = np.minimum(dE[:, ys, xs].astype(np.float32), 1e4)          # 不在任何放宽范围里的，只要框装得下也行
        cand = np.where(inb[:, ys, xs], dd, np.inf)
        alt = cand.argmin(0); okb = np.isfinite(cand.min(0))
        lab2[ys[okb], xs[okb]] = alt[okb]
        print('框外像素改派：%d（其中没有框装得下的 %d）' % (bad.sum(), (~okb).sum()))
    labF = cv2.resize(lab2, (CW, CH), interpolation=cv2.INTER_NEAREST)
    print('归属层像素数（半分辨率）：', {Ls[i]['name']: int((lab2 == i).sum()) for i in range(n)})
    # ---- 从前往后剥 ---------------------------------------------------------------------------------------
    K = np.ones((CH, CW), np.float32); out = []; msum = np.zeros((CH, CW), np.float32)
    for i, L in enumerate(Ls):
        bm = np.zeros((CH, CW), np.float32); x0, y0, x1, y1 = box[i]
        bm[max(y0, CR[1]) - CR[1]:min(y1, CR[3]) - CR[1], max(x0, CR[0]) - CR[0]:min(x1, CR[2]) - CR[0]] = 1
        mi = cv2.GaussianBlur((labF == i).astype(np.float32), (0, 0), 1.2) * bm
        m = np.clip(mi / np.maximum(1 - msum, 1e-3), 0, 1); msum = np.minimum(msum + mi, 1)   # 按剩余份额剥，各层份额加起来正好 = 1
        mc = X[i][..., 3] * bm
        kap = smooth(K, .001, .03); va = kap * m * Ra; hcx = (1 - kap) * mc * (L['name'] != '面部覆盖')
        Pc = kap[..., None] * m[..., None] * Rc + ((1 - va) * hcx)[..., None] * X[i][..., :3]
        Pa = va + (1 - va) * hcx
        v2 = m * Ra; den = 1 - v2; okd = den > 1e-3
        Rc = np.where(okd[..., None], Rc * (1 - m)[..., None] / np.maximum(den, 1e-3)[..., None], 0)
        Ra = np.where(okd, Ra * (1 - m) / np.maximum(den, 1e-3), 0)
        K = K * (1 - v2)
        out.append((Pc, Pa, hcx))
        print('剥完', L['name'], '原画 %.0f px，GPT 补 %.0f px' % ((kap * m * Ra0).sum(), (hcx * (1 - va)).sum()))
    print('剩余没分出去的 alpha：%.0f px → 并进所属的层' % (Ra * K).sum())
    for i in range(n):
        Pc, Pa, hc = out[i]; w = (labF == i).astype(np.float32)
        out[i] = (Pc + ((1 - Pa) * w)[..., None] * Rc * K[..., None], Pa + (1 - Pa) * w * Ra * K, hc)
    # ---- 存图（裁回 GPT 的框）+ 自检 -------------------------------------------------------------------------
    os.makedirs(os.path.join(OUTD, '分层_对齐'), exist_ok=True); os.makedirs(os.path.join(OUTD, '面部覆盖'), exist_ok=True)
    comp_c = np.zeros((CH, CW, 3), np.float32); comp_a = np.zeros((CH, CW), np.float32)
    lost = 0.
    for i in reversed(range(n)):
        Pc, Pa, _ = out[i]; L = Ls[i]; x0, y0, x1, y1 = box[i]
        full = np.zeros((H, W, 4), np.float32)
        full[CR[1]:CR[3], CR[0]:CR[2], :3] = np.clip(Pc / np.maximum(Pa, 1e-4)[..., None], 0, 1); full[CR[1]:CR[3], CR[0]:CR[2], 3] = np.clip(Pa, 0, 1)
        crop = np.zeros((y1 - y0, x1 - x0, 4), np.float32)
        sx0, sy0, sx1, sy1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        crop[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = full[sy0:sy1, sx0:sx1]
        lost += Pa.sum() - crop[..., 3].sum()
        Image.fromarray((crop * 255 + .5).astype(np.uint8)).save(os.path.join(OUTD, L['alignedFile']), compress_level=6)
        comp_c = Pc + comp_c * (1 - Pa[..., None]); comp_a = Pa + comp_a * (1 - Pa)
    shutil.copy(os.path.join(G, 'layers.json'), os.path.join(OUTD, 'layers.json'))
    oc = R[..., :3] * R[..., 3:]
    d = np.abs(comp_c - oc).max(-1) * 255
    print('裁回框外丢掉的 alpha：%.0f px' % lost)
    print('静止叠回 vs 原画：平均 %.3f，99.9%% 分位 %.2f，最大 %.1f' % (d.mean(), np.percentile(d, 99.9), d.max()))

if __name__ == '__main__':
    main()
