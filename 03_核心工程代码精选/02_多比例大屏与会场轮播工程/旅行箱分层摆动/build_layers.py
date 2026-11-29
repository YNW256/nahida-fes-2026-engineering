# 旅行箱插画 → 6299×3543 高清动效分层
# 拆件的形状来自 07动图工程/主视觉图分层.psd（3840 版，用户当年做 AE 摇摆用的拆件）；
# 看得见的像素一律取 02插画/主视觉图原图/人物.png（6299，画师原图），
# 被上层挡住的补画像素只有 3840 版有，放大 1.64 倍 + 校色后补在下面。
# 用法（必须用系统 python3，不能加 -I）：
#   nice -n 10 python3 build_layers.py
import json, os, sys
import numpy as np, cv2
from PIL import Image
from psd_tools import PSDImage

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), '分层')
LIB = '<美术素材库>/'
PSD = LIB + '07动图工程/主视觉图分层.psd'
SRC = LIB + '02插画/主视觉图原图/'
W6, H6 = 6299, 3543

A = np.load(os.path.join(HERE, 'A_char.npy'))          # 3840 → 6299（SIFT 拟合：缩放 1.64065，平移 1.8/0.7 px）
LUT = np.load(os.path.join(HERE, 'lut_3840_to_6299.npy'))  # 3840 拆件 → 6299 的逐通道色调曲线（差 1–3 级）
S = A[0, 0]

# 人物部件，从后往前；id 给代码用
CHAR = [
    ('头发', 'hair_tail'), ('飘带3', 'ribbon_back_long'), ('飘带2', 'ribbon_back_short'), ('飘带', 'ribbon_front'),
    ('胳膊', 'arm_open'), ('叶子', 'leaf_ornament'), ('行李箱', 'suitcase'), ('身体', 'body'), ('衣服', 'dress'),
    ('左胸刘海', 'lock_chest_l'), ('左腮刘海', 'lock_cheek_l'), ('右胸刘海', 'lock_chest_r'), ('右肩刘海', 'lock_shoulder_r'),
    ('右腮刘海', 'lock_cheek_r'), ('右耳刘海', 'lock_ear_r'), ('刘海右', 'bang_r'), ('刘海左', 'bang_l'), ('刘海中', 'bang_c'),
    ('挂坠', 'charm'),
]
DECO = [('蝴蝶%d' % i, 'butterfly_%d' % i) for i in range(8, 0, -1)] + [('光斑', 'sparkles')]


def load_psd_layers():
    p = PSDImage.open(PSD)
    L = {}
    for l in p:
        im = np.array(l.topil().convert('RGBA'))
        L[l.name] = dict(img=im, x=l.bbox[0], y=l.bbox[1])
    # 右耳刘海：图层里除了那一缕头发，还有一圈沿人物外轮廓的选区残留（α ≤ 64），只留主体
    e = L['右耳刘海']; a = e['img'][..., 3]
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > 40).astype(np.uint8), 8)
    main = 1 + int(np.argmax(st[1:, 4]))
    keep = cv2.dilate((lab == main).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    e['img'] = e['img'].copy(); e['img'][~keep] = 0
    # 图层 4 / 图层 5 是裙子投在腿上的阴影（一个在身体下、一个在身体上），并进身体
    b = L['身体']; x0 = min(b['x'], L['图层 4']['x'], L['图层 5']['x']); y0 = min(b['y'], L['图层 4']['y'], L['图层 5']['y'])
    x1 = max(b['x'] + b['img'].shape[1], L['图层 5']['x'] + L['图层 5']['img'].shape[1])
    y1 = max(b['y'] + b['img'].shape[0], L['图层 5']['y'] + L['图层 5']['img'].shape[0])
    can = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0))
    for nm in ('图层 4', '身体', '图层 5'):
        can.alpha_composite(Image.fromarray(L[nm]['img']), (L[nm]['x'] - x0, L[nm]['y'] - y0))
    L['身体'] = dict(img=np.array(can), x=x0, y=y0)
    for e in L.values():                        # 裁到 α>0 的外框，省内存
        ys, xs = np.nonzero(e['img'][..., 3] > 0)
        if len(xs):
            e['img'] = e['img'][ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            e['x'] += int(xs.min()); e['y'] += int(ys.min())
    return L


def to_pm(img):
    f = img.astype(np.float32) / 255.
    f[..., :3] *= f[..., 3:4]
    return f


def warp(entry, region, M=A, colour=True, lut=False):
    """把 3840 的一层按 M 放大进 6299 的 region=(rx,ry,rw,rh)。返回预乘 RGBA float（colour=False 只返回 α）"""
    rx, ry, rw, rh = region
    img = entry['img']
    if lut and colour:
        img = img.copy()
        for c in range(3):
            img[..., c] = np.clip(np.interp(img[..., c], np.arange(256), LUT[:, c]), 0, 255).astype(np.uint8)
    T = np.array([[M[0, 0], M[0, 1], M[0, 0] * entry['x'] + M[0, 1] * entry['y'] + M[0, 2] - rx],
                  [M[1, 0], M[1, 1], M[1, 0] * entry['x'] + M[1, 1] * entry['y'] + M[1, 2] - ry]])
    src = to_pm(img) if colour else img[..., 3].astype(np.float32) / 255.
    out = cv2.warpAffine(src, T, (rw, rh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if colour:
        out[..., 3] = np.clip(out[..., 3], 0, 1)
        out[..., :3] = np.clip(out[..., :3], 0, out[..., 3:4])
    else:
        out = np.clip(out, 0, 1)
    return out


def bbox6(entry, pad, M=A):
    h, w = entry['img'].shape[:2]
    pts = np.array([[entry['x'], entry['y']], [entry['x'] + w, entry['y'] + h]], np.float64)
    q = pts @ M[:, :2].T + M[:, 2]
    x0 = max(0, int(np.floor(q[0, 0])) - pad); y0 = max(0, int(np.floor(q[0, 1])) - pad)
    x1 = min(W6, int(np.ceil(q[1, 0])) + pad); y1 = min(H6, int(np.ceil(q[1, 1])) + pad)
    return (x0, y0, x1 - x0, y1 - y0)


def inter(r1, r2):
    return not (r1[0] + r1[2] <= r2[0] or r2[0] + r2[2] <= r1[0] or r1[1] + r1[3] <= r2[1] or r2[1] + r2[3] <= r1[1])


def smoothstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def label_map(L, names, M, thr=0.5, reach=60):
    """3840 上每个像素归哪一层（最上面那层）；空白像素归最近的层（reach 以内），放大到 6299 用最近邻"""
    lab = np.full((2160, 3840), -1, np.int16)
    for i, nm in enumerate(names):
        e = L[nm]; a = e['img'][..., 3] > thr * 255
        h, w = a.shape; x, y = e['x'], e['y']
        x0, y0 = max(0, x), max(0, y); x1, y1 = min(3840, x + w), min(2160, y + h)
        sub = a[y0 - y:y1 - y, x0 - x:x1 - x]
        lab[y0:y1, x0:x1][sub] = i
    zero = (lab < 0).astype(np.uint8)
    dist, idx = cv2.distanceTransformWithLabels(zero, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(zero == 0)               # 行优先，标签号按这个顺序从 1 开始
    lookup = np.concatenate([[-1], lab[ys, xs]]).astype(np.int16)
    full = lookup[idx]
    full[(lab < 0) & (dist > reach)] = -1
    full[lab >= 0] = lab[lab >= 0]
    big = cv2.warpAffine(full.astype(np.float32), M, (W6, H6), flags=cv2.INTER_NEAREST, borderValue=-1)
    return big.astype(np.int16)


def fill_under_charm(C, alpha, a_charm, keep_above):
    """挂坠下面那块箱面：3840 的补画有绿 / 灰污点。用挂坠四周露出来的箱面拟合二次渐变补平（深色拉杆那块不动）"""
    lum = C.mean(2)
    surf = (alpha > .99) & (lum > .40)          # 拉杆、挂绳是深色（<0.35），污点是中间调
    fp = cv2.dilate((a_charm > .02).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    hole = fp & surf
    ring = (cv2.dilate(fp.astype(np.uint8), np.ones((41, 41), np.uint8)) > 0) & ~fp & surf & (keep_above > .99)
    ys, xs = np.nonzero(ring)
    cx, cy = xs.mean(), ys.mean(); sc = max(xs.std(), ys.std())
    def basis(x, y):
        u, v = (x - cx) / sc, (y - cy) / sc
        return np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], 1)
    coef = np.linalg.lstsq(basis(xs, ys), C[ys, xs], rcond=None)[0]
    hy, hx = np.nonzero(hole)
    fit = np.clip(basis(hx, hy) @ coef, 0, 1)
    out = C.copy()
    w = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 1.5)[hy, hx][:, None]
    out[hy, hx] = w * fit + (1 - w) * C[hy, hx]
    print(f'    挂坠下补平 {len(hx)} px（四周取样 {len(xs)} px）')
    return out


def build_char(L, report):
    real = np.array(Image.open(SRC + '人物.png').convert('RGBA'))
    names = [n for n, _ in CHAR]
    lab6 = label_map(L, names, A, reach=85)
    regions = {nm: bbox6(L[nm], 140) for nm in names}   # 原图人物外面有一圈宽约 120 px 的白色柔光，按就近分给各部件
    out = {}
    for i, (nm, pid) in enumerate(CHAR):
        R = regions[nm]; rx, ry, rw, rh = R
        P = warp(L[nm], R, lut=True)
        aP = P[..., 3]
        keep_above = np.ones((rh, rw), np.float32)    # Π(1 − α) 上面各层
        keep_below = np.ones((rh, rw), np.float32)    # Π(1 − α) 下面各层
        for j, other in enumerate(names):
            if j == i or not inter(regions[other], R):
                continue
            a = warp(L[other], R, colour=False)
            if j > i: keep_above *= 1 - a
            else: keep_below *= 1 - a
        cover_above = 1 - keep_above; cover_below = 1 - keep_below
        union = 1 - keep_above * keep_below * (1 - aP)
        Rl = to_pm(real[ry:ry + rh, rx:rx + rw])
        Areal = Rl[..., 3]
        Creal = Rl[..., :3] / np.maximum(Areal[..., None], 1e-4)
        Cup = P[..., :3] / np.maximum(aP[..., None], 1e-4)
        # 1) 本层完全露出、不透明的地方：颜色用 6299 原图（向内收 3 px，避开相邻层的抗锯齿边）
        f = smoothstep(keep_above, .85, 1.) * smoothstep(aP, .85, 1.)
        f = cv2.erode(f, np.ones((7, 7), np.uint8))
        f = cv2.GaussianBlur(f, (0, 0), 1.0)
        # 2) 本层下面、上面都没有别的层（人物外轮廓）：α 也用原图的（边更利，带上原图那圈白色光晕）
        own = (lab6[ry:ry + rh, rx:rx + rw] == i)
        g = smoothstep(cv2.erode(keep_above * keep_below, np.ones((7, 7), np.uint8)), .9, 1.)   # 离别的层 3 px 以外才算
        glow = own & (union < .05) & (Areal > 0)
        g_use = np.where((aP > .01) | glow, g, 0.)
        w = np.maximum(f, g_use)
        C = w[..., None] * Creal + (1 - w[..., None]) * Cup
        alpha = aP * (1 - g_use) + Areal * g_use
        alpha = np.where(glow, Areal, alpha)
        alpha = np.clip(alpha, 0, 1)
        if not nm.startswith('飘带'):
            # 原图人物.png 在行李箱等实体上有几处 α 0.5–0.99 的擦除残留，放在饱和底上会透色；离边 6 px 以上的补成不透明
            # （飘带是画师画的薄纱，半透明是本意，不动）
            inner = cv2.erode((alpha > .5).astype(np.uint8), np.ones((13, 13), np.uint8)) > 0
            snap = inner & (alpha > .5) & (alpha < 1.)
            if snap.sum() > 50: print(f'    {nm} 实体内半透明补实 {int(snap.sum())} px')
            alpha = np.where(snap, 1., alpha)
        if nm == '行李箱':
            C = fill_under_charm(C, alpha, warp(L['挂坠'], R, colour=False), keep_above)
        rgba = np.dstack([np.clip(C, 0, 1), alpha])
        out[nm] = dict(rgba=rgba.astype(np.float32), region=R)
        print(f'  {nm:5s} region={R}  可见={float((aP * keep_above > .5).sum()) / max(1, (aP > .5).sum()):.2f}', flush=True)
    return out, real


def recomposite(out, order, size=(W6, H6)):
    can = np.zeros((size[1], size[0], 4), np.float32)
    for nm in order:
        o = out[nm]; rx, ry, rw, rh = o['region']
        src = o['rgba']; a = src[..., 3:4]
        dst = can[ry:ry + rh, rx:rx + rw]
        rgb = src[..., :3] * a + dst[..., :3] * dst[..., 3:4] * (1 - a)
        aa = a + dst[..., 3:4] * (1 - a)
        dst[..., :3] = rgb / np.maximum(aa, 1e-6); dst[..., 3:4] = aa
    return can


def deco_transform(L):
    """蝴蝶、光斑在 前景（装饰）.png 里；单独用 SIFT 校一次"""
    fg = np.array(Image.open(SRC + '前景（装饰）.png').convert('RGBA'))
    can = Image.new('RGBA', (3840, 2160), (0, 0, 0, 0))
    for nm, _ in DECO:
        can.alpha_composite(Image.fromarray(L[nm]['img']), (L[nm]['x'], L[nm]['y']))
    c3 = np.array(can)
    def g(a, bg=60):
        al = a[..., 3:4] / 255.
        return cv2.cvtColor((a[..., :3] * al + bg * (1 - al)).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    sift = cv2.SIFT_create(6000)
    k3, d3 = sift.detectAndCompute(g(c3), None); k6, d6 = sift.detectAndCompute(g(fg), None)
    m = cv2.BFMatcher().knnMatch(d3, d6, k=2)
    good = [x for x, y in m if x.distance < .7 * y.distance]
    P3 = np.float32([k3[x.queryIdx].pt for x in good]); P6 = np.float32([k6[x.trainIdx].pt for x in good])
    M, inl = cv2.estimateAffinePartial2D(P3, P6, ransacReprojThreshold=2)
    res = np.hypot(*((P3 @ M[:, :2].T + M[:, 2]) - P6)[inl.ravel() == 1].T)
    print(f'  装饰层对位：{inl.sum()} 点，缩放 {np.hypot(M[0,0], M[1,0]):.5f}，残差中位 {np.median(res):.2f} px')
    return M, fg


def build_deco(L, report):
    M, fg = deco_transform(L)
    names = [n for n, _ in DECO]
    prio = ['光斑'] + [n for n in names if n != '光斑']      # 光斑优先级最低：粒子落在蝴蝶身上就归蝴蝶，免得蝴蝶动起来留个洞
    lab6 = label_map(L, prio, M, thr=0.02, reach=30)
    lab6 = np.where(lab6 >= 0, np.array([names.index(n) for n in prio], np.int16)[np.maximum(lab6, 0)], -1).astype(np.int16)
    out = {}
    for i, (nm, pid) in enumerate(DECO):
        R = bbox6(L[nm], 24, M)
        rx, ry, rw, rh = R
        Rl = to_pm(fg[ry:ry + rh, rx:rx + rw])
        own = (lab6[ry:ry + rh, rx:rx + rw] == i)
        own = cv2.GaussianBlur(own.astype(np.float32), (0, 0), 1.0)
        a = Rl[..., 3] * own
        C = Rl[..., :3] / np.maximum(Rl[..., 3:4], 1e-4)
        out[nm] = dict(rgba=np.dstack([np.clip(C, 0, 1), a]), region=R)
    return out, M, fg


def save_layer(o, path):
    rgba = o['rgba']; a = rgba[..., 3]
    ys, xs = np.nonzero(a > 1 / 255.)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    crop = rgba[y0:y1, x0:x1]
    u8 = np.clip(np.round(crop * 255), 0, 255).astype(np.uint8)
    u8[u8[..., 3] == 0, :3] = 0
    Image.fromarray(u8, 'RGBA').save(path, optimize=False, compress_level=6)
    rx, ry = o['region'][:2]
    return [int(rx + x0), int(ry + y0), int(x1 - x0), int(y1 - y0)]


def main():
    os.makedirs(OUT, exist_ok=True)
    print('读 PSD …', flush=True)
    L = load_psd_layers()
    report = {}
    print('人物部件 …', flush=True)
    out, real = build_char(L, report)
    print('复合校验 …', flush=True)
    regs = [out[n]['region'] for n, _ in CHAR]
    bx0 = min(r[0] for r in regs); by0 = min(r[1] for r in regs)
    bx1 = max(r[0] + r[2] for r in regs); by1 = max(r[1] + r[3] for r in regs)
    for o in out.values():
        o['region'] = (o['region'][0] - bx0, o['region'][1] - by0) + tuple(o['region'][2:])
    comp = recomposite(out, [n for n, _ in CHAR], size=(bx1 - bx0, by1 - by0))
    for o in out.values():
        o['region'] = (o['region'][0] + bx0, o['region'][1] + by0) + tuple(o['region'][2:])
    ra = real[by0:by1, bx0:bx1].astype(np.float32) / 255.
    del real
    da = np.abs(comp[..., 3] - ra[..., 3])
    m = (ra[..., 3] > .98) & (comp[..., 3] > .98)
    dcmax = np.where(m, np.abs(comp[..., :3] - ra[..., :3]).max(2), 0) * 255
    report['复合校验'] = dict(alpha_平均差=round(float(da.mean() * 255), 3), alpha_差大于8级像素=int((da > 8 / 255).sum()),
                         颜色_平均差=round(float(dcmax[m].mean()), 3), 颜色_差大于12级像素=int((dcmax > 12).sum()), 不透明像素=int(m.sum()))
    print('  ', report['复合校验'])
    heat = np.clip(np.maximum(da * 255, dcmax) * 8, 0, 255).astype(np.uint8)
    full = np.zeros((H6, W6), np.uint8); full[by0:by1, bx0:bx1] = heat
    Image.fromarray(full).resize((W6 // 4, H6 // 4), Image.BOX).save(os.path.join(os.path.dirname(HERE), '检查', '复合差异热图.png'))
    del comp, ra, da, m, dcmax, heat, full
    print('装饰 …', flush=True)
    deco, Md, fg = build_deco(L, report)
    layers = []
    z = 0
    for nm, pid in CHAR:
        z += 1
        fn = f'{z:02d}_{nm}.png'
        xywh = save_layer(out[nm], os.path.join(OUT, fn))
        layers.append(dict(id=pid, name=nm, file='分层/' + fn, z=z, group='人物', x=xywh[0], y=xywh[1], w=xywh[2], h=xywh[3]))
    for nm, pid in DECO:
        z += 1
        fn = f'{z:02d}_{nm}.png'
        xywh = save_layer(deco[nm], os.path.join(OUT, fn))
        layers.append(dict(id=pid, name=nm, file='分层/' + fn, z=z, group='装饰', x=xywh[0], y=xywh[1], w=xywh[2], h=xywh[3]))
    json.dump(dict(layers=layers, report=report, A_char=A.tolist(), A_deco=Md.tolist()),
              open(os.path.join(HERE, '_build_out.json'), 'w'), ensure_ascii=False, indent=1)
    print('完成', len(layers), '层')


if __name__ == '__main__':
    main()
