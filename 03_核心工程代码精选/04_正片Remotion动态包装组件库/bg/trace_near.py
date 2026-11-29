"""近景描矢量：Codex 出的近景元素表（out/v3x/bg/codex/near_*.png，扁平、贴角、被边裁掉）→ 每件分三档明暗 → 描成带洞的 path → near_traced.json。
做法照长沙大屏城市地标（landmark_kit.py）：去底、分色、多数滤波去毛边、沿轮廓高斯平滑再简化。
三档按亮度排：暗 → A、中 → B、亮 → C，成品里分别填 nearA / nearB / nearC（随底、时段、夜变色）。画的顺序：整件剪影铺 B → A → C。
用法：python3 src/v3x/bg/trace_near.py [件名 ...]   （在 05_动效工程 下跑；不给件名就全描）
"""
import json, os, sys
import numpy as np, cv2

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, '../../../out/v3x/bg/codex')
OUT = os.path.join(ROOT, 'near_traced.json')
BG = (245, 251, 230)

# 件名: (元素表, 角, 裁切框 x0 y0 x1 y1)。角 = 这一件在元素表里贴着的那个角（tl tr bl br；free = 不贴边的散件）
PIECES = {
    'bj_willow': ('near_beijing', 'tl', (0, 0, 470, 600)),
    'bj_eave': ('near_beijing', 'tr', (1185, 0, 1672, 445)),
    'bj_trees': ('near_beijing', 'bl', (0, 605, 505, 941)),
    'bj_roof': ('near_beijing', 'br', (1170, 695, 1672, 941)),
    'cq_fig': ('near_chongqing', 'tl', (0, 0, 640, 365)),
    'cq_cable': ('near_chongqing', 'tr', (1120, 0, 1672, 320)),
    'cq_fern': ('near_chongqing', 'bl', (0, 505, 650, 941)),
    'cq_stilt': ('near_chongqing', 'br', (1070, 310, 1672, 941)),
    'sh_plane': ('near_shanghai', 'tl', (0, 0, 575, 420)),
    'sh_shikumen': ('near_shanghai', 'tr', (1300, 10, 1672, 435)),
    'sh_leaves': ('near_shanghai', 'free', (100, 530, 555, 890)),
    'sh_balustrade': ('near_shanghai', 'br', (880, 410, 1672, 941)),
    'cd_bamboo': ('near_chengdu', 'tl', (0, 0, 640, 445)),
    'cd_eave': ('near_chengdu', 'tr', (1185, 25, 1672, 480)),
    'cd_hibiscus': ('near_chengdu', 'bl', (0, 500, 555, 941)),
    'cd_bamboo2': ('near_chengdu', 'br', (1215, 525, 1672, 941)),
    'hs_pine': ('near_huangshan', 'tl', (0, 0, 735, 320)),
    'hs_pine2': ('near_huangshan', 'free', (1375, 65, 1630, 235)),
    'hs_cloud': ('near_huangshan', 'bl', (0, 685, 1120, 941)),
    'hs_rock': ('near_huangshan', 'br', (1225, 440, 1672, 941)),
    'su_monstera': ('near_sumeru', 'tl', (0, 0, 690, 485)),
    'su_vine': ('near_sumeru', 'tr', (1405, 0, 1645, 440)),
    'su_flowers': ('near_sumeru', 'br', (1110, 485, 1672, 941)),
    # 第三套（near2_*，每张两件：左上一件、右下一件）
    'bj_sophora': ('near2_beijing', 'tl', (0, 0, 580, 555)), 'bj_gate': ('near2_beijing', 'br', (1260, 340, 1672, 940)),
    'cq_lantern': ('near2_chongqing', 'tl', (0, 0, 565, 310)), 'cq_stairs': ('near2_chongqing', 'br', (1010, 430, 1672, 941)),
    'sh_balcony': ('near2_shanghai', 'tl', (0, 0, 540, 560)), 'sh_bollard': ('near2_shanghai', 'br', (1225, 520, 1672, 941)),
    'cd_ginkgo': ('near2_chengdu', 'tl', (0, 0, 475, 410)), 'cd_teahouse': ('near2_chengdu', 'br', (1080, 505, 1672, 941)),
    'hs_trunk': ('near2_huangshan', 'tl', (0, 0, 590, 470)), 'hs_chain': ('near2_huangshan', 'br', (1095, 440, 1672, 941)),
    'su_mushroom': ('near2_sumeru', 'tl', (0, 0, 550, 615)), 'su_arch': ('near2_sumeru', 'br', (1080, 390, 1672, 941)),
}


# 细东西多的几件，让 Codex 照原裁切重画成大图（out/v3x/bg/codex/hi/，比例和原裁切一致），从大图描
HI = {n: f'hi/{n}-1.png' for n in ['cq_stilt', 'sh_balustrade', 'sh_shikumen', 'bj_eave', 'bj_roof', 'cd_eave', 'cq_cable', 'bj_willow']}


def piece_img(name):
    """这一件的图，放大到 裁切框 × UP"""
    sheet, corner, (x0, y0, x1, y1) = PIECES[name]
    src = os.path.join(SRC, HI[name]) if name in HI else os.path.join(SRC, sheet + '-1.png')
    img = cv2.cvtColor(cv2.imread(src), cv2.COLOR_BGR2RGB)
    if name not in HI: img = img[y0:y1, x0:x1]
    return cv2.resize(img, ((x1 - x0) * UP, (y1 - y0) * UP), interpolation=cv2.INTER_CUBIC)


def lab(img):
    return cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)


UP = 3          # 先放大 3 倍再分色、描边：细栏杆、柳丝这种细东西保得住，边也顺；坐标最后除回去


def classify(img):
    """0 = 底；1–3 = 暗、中、亮（按 L 排）。img 已经放大过 UP 倍"""
    im = cv2.medianBlur(img, 5)
    L = lab(im)
    bg = lab(np.uint8([[BG]]))[0, 0]
    fg = np.sqrt(((L - bg) ** 2).sum(-1)) > 9
    fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    px = L[fg]
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, .5)
    _, lb, ctr = cv2.kmeans(px, 3, None, crit, 4, cv2.KMEANS_PP_CENTERS)
    order = np.argsort(ctr[:, 0])          # L 从暗到亮
    rank = np.empty(3, np.int32); rank[order] = np.arange(3)
    out = np.zeros(fg.shape, np.uint8)
    out[fg] = rank[lb.ravel()] + 1
    # 零星的小碎块（重画时画面边上多出来的一点别的东西）整块删掉
    n, cc, st, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8), 8)
    if n > 2:
        tot = st[1:, 4].sum()
        for j in range(1, n):
            if st[j, 4] < tot * .004: out[cc == j] = 0
    for _ in range(2):          # 多数滤波：去掉抗锯齿那一圈亮边和小杂点
        votes = np.stack([cv2.boxFilter((out == i).astype(np.float32), -1, (9, 9)) for i in range(4)], 0)
        out = votes.argmax(0).astype(np.uint8)
    # 很小的色块（叶子里的斑点）并进周围最多的那一档
    amin = 40 * UP * UP
    for i in (1, 2, 3):
        n, cc, st, _ = cv2.connectedComponentsWithStats((out == i).astype(np.uint8), 8)
        for j in range(1, n):
            if st[j, 4] >= amin: continue
            m = cc == j
            ring = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~m
            vals = out[ring]
            out[m] = np.bincount(vals, minlength=4).argmax() if vals.size else 0
    return out


def contours(mask, eps=.9 * UP, sigma=1.4 * UP):
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    r = int(sigma * 3); k = np.exp(-.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    out = []
    for c in cs:
        if cv2.contourArea(c) < 12 * UP * UP: continue
        pts = c.reshape(-1, 2).astype(np.float32)
        if len(pts) > 2 * r + 2:
            ext = np.concatenate([pts[-r:], pts, pts[:r]], 0)
            pts = np.stack([np.convolve(ext[:, i], k, 'valid') for i in (0, 1)], 1).astype(np.float32)
        a = cv2.approxPolyDP(pts.reshape(-1, 1, 2), eps, True).reshape(-1, 2)
        if len(a) >= 3: out.append(a)
    return ' '.join(smooth_path(p / UP) for p in out)


def smooth_path(P, corner_deg=55):
    """闭合折线 → 三次曲线（4K 自查：折线放到 4K 能看出棱，圆瓦当像八角）。
    平滑点用 Catmull-Rom 的切线，手柄长度不超过相邻那一段的 1/3（不鼓包）；拐角大于 corner_deg 的点当尖角（手柄为 0），
    所以贴画面边的直边、屋檐的尖角照样是直的、尖的"""
    P = np.asarray(P, float); n = len(P)
    if n < 3: return ''
    tang = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        u, v = b - a, c - b
        lu, lv = np.hypot(*u), np.hypot(*v)
        if lu < 1e-6 or lv < 1e-6: tang.append(None); continue
        cosang = float(np.dot(u, v) / (lu * lv))
        if np.degrees(np.arccos(max(-1, min(1, cosang)))) > corner_deg: tang.append(None); continue
        t = c - a; lt = np.hypot(*t)
        tang.append(t / lt if lt > 1e-6 else None)
    f = lambda q: '%.1f,%.1f' % (q[0], q[1])
    d = ['M' + f(P[0])]
    for i in range(n):
        j = (i + 1) % n; seg = np.hypot(*(P[j] - P[i])); h = seg / 3
        c1 = P[i] + tang[i] * h if tang[i] is not None else P[i]
        c2 = P[j] - tang[j] * h if tang[j] is not None else P[j]
        d.append('C' + f(c1) + ' ' + f(c2) + ' ' + f(P[j]))
    return ' '.join(d) + 'Z'


def trace(name):
    sheet, corner, (x0, y0, x1, y1) = PIECES[name]
    lb = classify(piece_img(name))
    # 贴着元素表边的那几条边：剪影一直铺到边上（不留一像素的缝）
    H, W = lb.shape[0] // UP, lb.shape[1] // UP
    fg = lb > 0
    k3 = np.ones((1 + 2 * UP, 1 + 2 * UP), np.uint8)
    layers = {'B': fg}
    layers['A'] = cv2.dilate((lb == 1).astype(np.uint8), k3).astype(bool) & fg
    layers['C'] = cv2.dilate((lb == 3).astype(np.uint8), k3).astype(bool) & fg
    pad = lambda m: np.pad(m, 2 * UP, mode='edge')          # 边上的形状描出去 2 px，贴边处不会缩进来
    return {'sheet': sheet, 'corner': corner, 'w': W, 'h': H, 'box': [x0, y0, x1, y1],
            'layers': [{'role': r, 'd': shift(contours(pad(layers[r])), -2)} for r in ('B', 'A', 'C')]}


def shift(d, o):
    import re
    return re.sub(r'(-?\d+\.\d),(-?\d+\.\d)', lambda m: '%.1f,%.1f' % (float(m.group(1)) + o, float(m.group(2)) + o), d)


# ───────── 摆位：每件沿对角往画面外推，推到不进卡的字区为止 ─────────
BASE = 1920 / 1672
CARD = (269, 220, 1651, 860)            # 报幕卡 72% 宽、居中
KEEP = (CARD[0] + 50, CARD[1] + 50, CARD[2] - 50, CARD[3] - 50)   # 卡里写字的地方
SCALE = {'bj_willow': .9, 'bj_eave': .9, 'bj_trees': .9, 'bj_roof': 1, 'cq_fig': .92, 'cq_cable': .9, 'cq_fern': .88, 'cq_stilt': .88,
         'sh_plane': .88, 'sh_shikumen': .9, 'sh_balustrade': .9, 'cd_bamboo': .92, 'cd_eave': .9, 'cd_hibiscus': .85, 'cd_bamboo2': .9,
         'hs_pine': .92, 'hs_cloud': 1, 'hs_rock': .9, 'su_monstera': .88, 'su_vine': .9, 'su_flowers': .78}
FREE = {'sh_leaves': {'s': .7, 'x': -40, 'y': 790}, 'hs_pine2': {'s': .85, 'x': 1690, 'y': 300}}


def fit(name, margin=16):
    sheet, corner, (x0, y0, x1, y1) = PIECES[name]
    if corner == 'free': return dict(FREE[name])
    fg = (classify(piece_img(name)) > 0).astype(np.uint8)
    s = SCALE.get(name, .9); k = BASE * s / UP
    m = cv2.resize(fg, (max(1, round(fg.shape[1] * k)), max(1, round(fg.shape[0] * k))), interpolation=cv2.INTER_NEAREST)
    m = cv2.dilate(m, np.ones((2 * margin + 1, 2 * margin + 1), np.uint8))
    h, w = m.shape
    sx, sy = {'tl': (-1, -1), 'tr': (1, -1), 'bl': (-1, 1), 'br': (1, 1)}[corner]
    for t in range(0, 600, 4):
        ox = (0 if sx < 0 else 1920 - w) + sx * t
        oy = (0 if sy < 0 else 1080 - h) + sy * t
        # 在画面里、又落在字区里的像素
        X0, Y0, X1, Y1 = max(KEEP[0], ox), max(KEEP[1], oy), min(KEEP[2], ox + w), min(KEEP[3], oy + h)
        if X1 <= X0 or Y1 <= Y0 or not m[Y0 - oy:Y1 - oy, X0 - ox:X1 - ox].any():
            return {'s': s, 'dx': t, 'dy': t}
    return {'s': s, 'dx': 600, 'dy': 600}


GRID = 8


def occupancy(name):
    """这一件放大到画面尺寸后的粗网格占位图（每格 GRID px，有一点前景就算占），给运行时按真卡的框重新算摆位用"""
    fg = (classify(piece_img(name)) > 0).astype(np.uint8)
    s = SCALE.get(name, .9) if PIECES[name][1] != 'free' else FREE[name]['s']
    k = BASE * s / UP
    m = cv2.resize(fg, (max(1, round(fg.shape[1] * k)), max(1, round(fg.shape[0] * k))), interpolation=cv2.INTER_AREA if False else cv2.INTER_NEAREST)
    H, W = m.shape; cols, rows = -(-W // GRID), -(-H // GRID)
    pad = np.zeros((rows * GRID, cols * GRID), np.uint8); pad[:H, :W] = m
    occ = pad.reshape(rows, GRID, cols, GRID).max(axis=(1, 3))
    return {'g': GRID, 'cols': cols, 'rows': rows, 'w': W, 'h': H, 'bits': [''.join('1' if v else '0' for v in r) for r in occ]}


def place_from_mask(m, corner, s, margin=16):
    """m：已经是摆进画面那么大的剪影（0/1）。返回 {s, dx, dy, occ}：沿对角推到不进字区的距离 + 粗网格"""
    md = cv2.dilate(m.astype(np.uint8), np.ones((2 * margin + 1, 2 * margin + 1), np.uint8))
    h, w = md.shape
    sx, sy = {'tl': (-1, -1), 'tr': (1, -1), 'bl': (-1, 1), 'br': (1, 1)}[corner]
    t_ok = 600
    for t in range(0, 600, 4):
        ox = (0 if sx < 0 else 1920 - w) + sx * t
        oy = (0 if sy < 0 else 1080 - h) + sy * t
        X0, Y0, X1, Y1 = max(KEEP[0], ox), max(KEEP[1], oy), min(KEEP[2], ox + w), min(KEEP[3], oy + h)
        if X1 <= X0 or Y1 <= Y0 or not md[Y0 - oy:Y1 - oy, X0 - ox:X1 - ox].any():
            t_ok = t; break
    H, W = m.shape; cols, rows = -(-W // GRID), -(-H // GRID)
    pad = np.zeros((rows * GRID, cols * GRID), np.uint8); pad[:H, :W] = m
    occ = pad.reshape(rows, GRID, cols, GRID).max(axis=(1, 3))
    return {'s': s, 'dx': t_ok, 'dy': t_ok, 'occ': {'g': GRID, 'cols': cols, 'rows': rows, 'w': W, 'h': H, 'bits': [''.join('1' if v else '0' for v in r) for r in occ]}}


# SVG 会话手画的近景（没有位图）：BG-Occ 合成把每件画成黑剪影（occ_<件名>_000.png），这里读进来算摆位，合进 near_place.json
if __name__ == '__main__' and sys.argv[1:2] == ['occsvg']:
    src = sys.argv[2]
    svg = json.load(open(os.path.join(ROOT, '../svg/near/near_svg.json')))
    pp = os.path.join(ROOT, 'near_place.json'); place = json.load(open(pp))
    k = 1          # SVG 会话那几件已经是画面 px（10-25 重新导出）
    for n, P in svg.items():
        img = cv2.imread(os.path.join(src, f'occ_{n}_000.png'), cv2.IMREAD_GRAYSCALE)
        m = (img[:round(P['h'] * k), :round(P['w'] * k)] < 128).astype(np.uint8)
        place[n] = place_from_mask(m, P['corner'], 1)
        print(n, P['corner'], {x: place[n][x] for x in ('dx', 'dy')})
    json.dump(place, open(pp, 'w'), ensure_ascii=False, separators=(',', ':'))
    sys.exit()

if __name__ == '__main__' and sys.argv[1:2] == ['fit']:
    place = {n: {**fit(n), 'occ': occupancy(n)} for n in PIECES}
    for n, v in place.items(): print(n, {k: v[k] for k in v if k != 'occ'})
    json.dump(place, open(os.path.join(ROOT, 'near_place.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    sys.exit()

if __name__ == '__main__':
    only = sys.argv[1:] or list(PIECES)
    data = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for n in only:
        data[n] = trace(n)
        print(n, data[n]['w'], data[n]['h'], sum(len(l['d']) for l in data[n]['layers']) // 1024, 'KB')
    json.dump(data, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('→', OUT, os.path.getsize(OUT) // 1024, 'KB')
