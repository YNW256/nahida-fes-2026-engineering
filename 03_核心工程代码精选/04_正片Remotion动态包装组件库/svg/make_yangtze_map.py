# 第七轮第 10 项 · 长江航道图的数据：从真实的河湖海岸几何（Natural Earth 1:1000 万，Y1_长江航道图/真实河道/*.geojson）生成条状航道图，写 yangtzeData.ts。
# 用法：python3 -I src/v3x/svg/make_yangtze_map.py <Y1_长江航道图 文件夹>
#
# 条状图的做法：
#   x 按经度（往右 = 往东 = 往下游），y 按纬度，但先减掉江的「大走向」（江中心线纬度按经度做高斯平滑，σ = 0.8°），
#   这样局部的弯（三峡的折、荆江的九曲回肠、武汉往九江的拐）都是真形状，整条江又躺成一条横带，镜头跟着船横移就行。
#   比例：1 公里 = K 像素（K = 10），x、y 同一比例，局部形状不变形。
#   江宽不按真实（真实的江在这个比例下只有几像素）：峡谷最窄，往下游越来越宽；镇江以下接真实海岸线，江口、崇明岛、东海都是真形状。
import json, math, sys, os
import numpy as np, cv2

REF = sys.argv[1]
GJ = os.path.join(REF, '真实河道', '长江重庆至出海口_真实河湖海岸_原始几何.geojson')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'yangtzeData.ts')
K = 10.0
LON0 = 106.3
KX, KY = 95.9 * K, 111.0 * K       # 30.5°N 处 1° 经度 ≈ 95.9 公里

d = json.load(open(GJ))
F = d['features']
def parts(name, layer='rivers_lake_centerlines'):
    out = []
    for f in F:
        p = f['properties']
        if p.get('layer') == layer and p.get('name') == name:
            g = f['geometry']
            out += g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
    return out
def polys(layer, name=None):
    out = []
    for f in F:
        p = f['properties']
        if p.get('layer') == layer and (name is None or p.get('name') == name):
            g = f['geometry']
            out += [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    return out
def near(a, b, tol=.02): return abs(a[0] - b[0]) < tol and abs(a[1] - b[1]) < tol

# ───────── 长江中心线：重庆 → 镇江（Natural Earth 的几段接起来），镇江以下沿江口手工给几个点 ─────────
cj, yz = parts('Chang Jiang'), parts('Yangtze')
A = next(p for p in cj if p[0][0] <= 106.31)
B = next(p for p in cj if near(p[0], (113.1276, 29.4628)))[::-1]
C = next(p for p in yz if near(p[0], (114.3032, 30.5930)))[::-1]
D = next(p for p in yz if near(p[0], (114.2964, 30.5869)) and len(p) > 100)
chain = A + B[1:] + C[1:] + D[1:]
ESTUARY = [(119.9, 32.23), (120.12, 32.06), (120.3, 31.96), (120.55, 31.98), (120.8, 31.93), (121.0, 31.76), (121.25, 31.56), (121.5, 31.39), (121.85, 31.22), (122.3, 31.05), (122.7, 30.95)]
chain = [tuple(p[:2]) for p in chain] + ESTUARY

def resample(pts, step_km=1.0):
    """按弧长等距重采样（公里）"""
    out = [pts[0]]
    acc = 0
    for a, b in zip(pts, pts[1:]):
        dx, dy = (b[0] - a[0]) * 95.9, (b[1] - a[1]) * 111.0
        L = math.hypot(dx, dy)
        acc_end = acc + L
        t = step_km - (acc % step_km) if acc % step_km else step_km
        while acc + t <= acc_end and L > 0:
            u = t / L
            out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
            t += step_km
        acc = acc_end
    return out
cl = resample(chain, 1.0)
cl_lon = np.array([p[0] for p in cl]); cl_lat = np.array([p[1] for p in cl])

# 大走向：江中心线纬度按经度做高斯平滑
SIG = .8
grid = np.arange(105.5, 124.0, .01)
w = np.exp(-.5 * ((grid[:, None] - cl_lon[None, :]) / SIG) ** 2)
trend = (w * cl_lat[None, :]).sum(1) / w.sum(1)
tr = lambda lon: np.interp(lon, grid, trend)
def P(lon, lat): return ((lon - LON0) * KX, -(lat - tr(lon)) * KY)
def proj(pts): return [P(p[0], p[1]) for p in pts]

# ───────── 共用：平滑、路径 ─────────
def smooth_path(pts, closed=False):
    n = len(pts)
    if n < 2: return ''
    if n == 2: return 'M%.1f,%.1fL%.1f,%.1f' % (*pts[0], *pts[1])
    Q = lambda i: pts[i % n] if closed else pts[max(0, min(n - 1, i))]
    s = 'M%.1f,%.1f' % tuple(pts[0])
    for i in range(n if closed else n - 1):
        p0, p1, p2, p3 = Q(i - 1), Q(i), Q(i + 1), Q(i + 2)
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        s += 'C%.1f,%.1f %.1f,%.1f %.1f,%.1f' % (c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    return s + ('Z' if closed else '')
def decimate(pts, step):
    out, acc = [pts[0]], 0
    for a, b in zip(pts, pts[1:]):
        acc += math.hypot(b[0] - a[0], b[1] - a[1])
        if acc >= step: out.append(b); acc = 0
    if out[-1] != pts[-1]: out.append(pts[-1])
    return out
def movavg(pts, k):
    a = np.array(pts); out = a.copy()
    for i in range(len(a)):
        lo, hi = max(0, i - k), min(len(a), i + k + 1)
        out[i] = a[lo:hi].mean(0)
    out[0], out[-1] = a[0], a[-1]
    return [tuple(p) for p in out]
def ribbon(pts, wfun):
    """中心线 + 宽度函数 → 闭合的带（左边一路 + 右边倒回来）"""
    a = np.array(pts); n = len(a)
    tang = np.gradient(a, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None] + 1e-9
    nor = np.stack([-tang[:, 1], tang[:, 0]], 1)
    ws = np.array([wfun(i, p) for i, p in enumerate(a)])
    L = a + nor * ws[:, None] / 2; R = a - nor * ws[:, None] / 2
    return [tuple(p) for p in L] + [tuple(p) for p in R[::-1]]

# ───────── 江口和东海：真实海岸（陆地多边形栅格化，水面取轮廓，崇明岛等是洞） ─────────
EX0, EX1, EY0, EY1, S = (119.95 - LON0) * KX, (123.2 - LON0) * KX, -1300, 1300, 2.0
cw, ch = int((EX1 - EX0) / S), int((EY1 - EY0) / S)
mask = np.zeros((ch, cw), np.uint8)
for poly in polys('land'):
    for ri, ring in enumerate(poly):
        pts = np.array([[(x - EX0) / S, (y - EY0) / S] for x, y in proj(ring)], np.int32)
        cv2.fillPoly(mask, [pts], 255 if ri == 0 else 0)
water = (mask == 0).astype(np.uint8) * 255
water = cv2.morphologyEx(water, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
# 只留和东海连着的那一大片（去掉内陆的小洞）
n, lab, stats, _ = cv2.connectedComponentsWithStats(water, 4)
big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
water = (lab == big).astype(np.uint8) * 255
water = cv2.GaussianBlur(water, (0, 0), 1.6); water = (water > 127).astype(np.uint8) * 255
cs, hier = cv2.findContours(water, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
est = []
for c in cs:
    if cv2.contourArea(c) < 30: continue
    c = cv2.approxPolyDP(c, 1.2, True)[:, 0, :]
    est.append(smooth_path([(EX0 + x * S, EY0 + y * S) for x, y in c], closed=True))
estuary = ' '.join(est)

# ───────── 江心线（投影后）：重庆 → 镇江用 Natural Earth 的线；镇江以下从真实江口水面里逐列找江道中线（走崇明岛南边的主航道，过吴淞口），出海后一直往东 ─────────
NE_END = 119.6
cen_ne = movavg([p for p in proj(cl) if p[0] <= (NE_END - LON0) * KX], 3)
def runs(col):
    ys = np.where(col > 0)[0]
    if len(ys) == 0: return []
    br = np.where(np.diff(ys) > 1)[0]
    starts = np.r_[ys[0], ys[br + 1]]; ends = np.r_[ys[br], ys[-1]]
    return list(zip(starts, ends))
est_cen = []
prev = (cen_ne[-1][1] - EY0) / S
for cx in range(0, cw, 4):
    rs = runs(water[:, cx])
    if not rs: continue
    if any(e - s0 > 500 for s0, e in rs): break                   # 到了外海（整列几乎都是水）
    best = min(rs, key=lambda r: abs((r[0] + r[1]) / 2 - (prev + 6)))   # 离上一列最近，略偏南（崇明岛那里走南支）
    yc = (best[0] + best[1]) / 2
    if abs(yc - prev) > 60 and est_cen: continue
    prev = yc
    est_cen.append((EX0 + cx * S, EY0 + yc * S))
est_cen = movavg(est_cen, 4)
x_sea = est_cen[-1][0]
sea_tail = [(x, est_cen[-1][1] + (x - x_sea) * .02) for x in np.arange(x_sea + 40, (122.7 - LON0) * KX, 40)]
# 从 NE 的末端接到江口水面的起点：中间补一段直线
gap = np.linspace(0, 1, 12)[1:-1]
bridge_pts = [(cen_ne[-1][0] + (est_cen[0][0] - cen_ne[-1][0]) * t, cen_ne[-1][1] + (est_cen[0][1] - cen_ne[-1][1]) * t) for t in gap]
cen_all = cen_ne + bridge_pts + est_cen + sea_tail

# ───────── 江面：重庆 → 江阴一带（之后就是真实江口的水面，同一个水色） ─────────
cen = decimate(cen_all, 12)
W_TAB = [(106.3, 26), (107.6, 28), (109.3, 24), (109.5, 15), (110.95, 15), (111.15, 24), (111.5, 30), (112.5, 36), (113.2, 40), (114.3, 46), (116.0, 52), (117.2, 56), (118.8, 64), (119.5, 68), (119.9, 62), (120.25, 58), (121.0, 120)]
wl = np.array([t[0] for t in W_TAB]); wv = np.array([t[1] for t in W_TAB])
def width_at(i, p):
    lon = p[0] / KX + LON0
    return float(np.interp(lon, wl, wv)) * (1 + .07 * math.sin(i * .045) + .04 * math.sin(i * .13 + 1.3))
END_LON = 120.25
cen_r = [p for p in cen if p[0] <= (END_LON - LON0) * KX]
river = smooth_path(decimate(ribbon(cen_r, width_at), 26), closed=True)

# ───────── 支流：从汇口往上游走一段（离江超过 keep 就停），汇口那端宽、上游那端细 ─────────
cx_arr = np.array([p[0] for p in cen]); cy_arr = np.array([p[1] for p in cen])
def river_y(x): return float(np.interp(x, cx_arr, cy_arr))
TRIBS = [('Jialing', 620), ('Wu', 520), ('Han', 520)]
tribs = []
for name, keep in TRIBS:
    best = None
    for p in parts(name):
        q = proj([tuple(v[:2]) for v in p])
        for qq in (q, q[::-1]):
            dd = abs(qq[0][1] - river_y(qq[0][0]))
            if best is None or dd < best[0]: best = (dd, qq)
    q = best[1]
    out = []
    for v in q:
        if abs(v[1] - river_y(v[0])) > keep: break
        out.append(v)
    q = decimate(movavg(out, 1), 14)
    if len(q) < 3: continue
    n = len(q)
    tribs.append(smooth_path(decimate(ribbon(q, lambda i, p, n=n: 10 - 6.5 * i / (n - 1)), 18), closed=True))

# ───────── 两个湖口：湖按湖口缩到一半（真实的湖在江南边很远，一屏里看不见），一小段水道接到江上 ─────────
LAKES = [('Dongting Hu', (113.13, 29.46)), ('Poyang Hu', (116.2, 29.76))]
lakes, lake_mouths = [], []
for nm, mouth in LAKES:
    mx, my = P(*mouth)
    mx = float(mx); my = river_y(mx)
    for poly in polys('lakes', nm):
        q = proj(poly[0])
        near_pt = min(q, key=lambda v: math.hypot(v[0] - mx, v[1] - my))
        k = .4 if nm == 'Poyang Hu' else .5
        q2 = [(near_pt[0] + (v[0] - near_pt[0]) * k, near_pt[1] + (v[1] - near_pt[1]) * k) for v in q]
        # 缩完以后整体挪到湖口下方：最近点放在江的南岸外 40 px
        dx, dy = mx - near_pt[0], (my + 70) - near_pt[1]
        q2 = [(v[0] + dx, v[1] + dy) for v in q2]
        lakes.append(smooth_path(decimate(q2, 8), closed=True))
        ch = [(mx + 6 * t, my + 75 * t) for t in np.linspace(0, 1, 8)]
        lakes.append(smooth_path(decimate(ribbon(ch, lambda i, p: 16 - 4 * i / 7), 4), closed=True))
        lake_mouths.append({'name': nm, 'x': round(mx, 1), 'y': round(my, 1)})

# ───────── 船的路线：江心线一路到海里，每 20 px 一点 ─────────
route = decimate(movavg(cen_all, 4), 20)
route = [p for p in route if p[0] >= (106.56 - LON0) * KX]

# ───────── 江里的长水纹：沿江心线两侧偏一点，一段段长曲线（不是短线） ─────────
def flow_lines(cen, seed):
    a = np.array(cen); n = len(a)
    tang = np.gradient(a, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None] + 1e-9
    nor = np.stack([-tang[:, 1], tang[:, 0]], 1)
    rng = np.random.default_rng(seed); out = []
    i = int(rng.integers(5, 30))
    side = 1
    while i < n - 10:
        L = int(rng.integers(28, 70)); g = int(rng.integers(14, 40))
        seg = []
        for j in range(i, min(n, i + L)):
            wv_ = width_at(j, a[j])
            seg.append(tuple(a[j] + nor[j] * side * wv_ * (.18 + .06 * math.sin(j * .07))))
        if len(seg) > 4: out.append(smooth_path(decimate(seg, 30)))
        i += L + g; side = -side
    return out
flows = flow_lines([p for p in cen if p[0] <= (121.6 - LON0) * KX], 7)

# ───────── 地标落点（江边，side = 1 北岸 / 画面上方，-1 南岸 / 下方） ─────────
LM = [
    ('chaotianmen', '重庆·朝天门', 106.585, 1),
    ('kuimen', '夔门', 109.56, 1),
    ('shennv', '巫峡·神女峰', 109.98, 1),
    ('dam', '三峡大坝', 111.003, -1),
    ('jingzhou', '荆州古城', 112.22, 1),
    ('yueyang', '岳阳楼', 113.09, -1),
    ('huanghelou', '武汉·黄鹤楼', 114.31, -1),
    ('whbridge', '武汉长江大桥', 114.28, 1),
    ('lushan', '九江·庐山', 115.68, -1),
    ('njbridge', '南京长江大桥', 118.74, 1),
    ('jinshan', '镇江·金山寺', 119.42, -1),
    ('sutong', '苏通大桥', 120.99, 1),
    ('wusong', '吴淞口灯塔', 121.5, -1),
]
marks = []
for mid, name, lon, side in LM:
    x = (lon - LON0) * KX
    yc = river_y(x)
    wv_ = float(np.interp(lon, wl, wv))
    marks.append({'id': mid, 'name': name, 'x': round(x, 1), 'riverY': round(yc, 1), 'side': side, 'w': round(wv_, 1)})
dam_x = (111.003 - LON0) * KX
i = int(np.argmin(abs(cx_arr - dam_x)))
t = np.array(cen[min(i + 1, len(cen) - 1)]) - np.array(cen[max(i - 1, 0)])
dam = {'x': round(cen[i][0], 1), 'y': round(cen[i][1], 1), 'ang': round(math.degrees(math.atan2(t[1], t[0])), 1), 'w': float(np.interp(111.003, wl, wv))}

ys = [p[1] for p in route]
meta = {'k': K, 'lon0': LON0, 'w': round((122.7 - LON0) * KX), 'yMin': round(min(ys)), 'yMax': round(max(ys))}
with open(OUT, 'w') as fp:
    fp.write('// make_yangtze_map.py 生成，别手改。单位：像素（1 公里 = %g px）；x 往右是往东（下游），y 已减掉江的大走向。\n' % K)
    fp.write('export const YZ_META = %s;\n' % json.dumps(meta))
    fp.write('export const YZ_RIVER = %s;\n' % json.dumps(river))
    fp.write('export const YZ_ESTUARY = %s;\n' % json.dumps(estuary))
    fp.write('export const YZ_TRIBS: string[] = %s;\n' % json.dumps(tribs))
    fp.write('export const YZ_LAKES: string[] = %s;\n' % json.dumps(lakes))
    fp.write('export const YZ_FLOWS: string[] = %s;\n' % json.dumps(flows))
    fp.write('/** 船的路线（下行）：[x0, y0, x1, y1, ...]，每 20 px 一点 */\nexport const YZ_ROUTE: number[] = %s;\n' % json.dumps([round(v, 1) for p in route for v in p]))
    fp.write('export const YZ_MARKS = %s;\n' % json.dumps(marks, ensure_ascii=False))
    fp.write('export const YZ_DAM = %s;\n' % json.dumps(dam))
    cen40 = decimate(cen, 40)
    fp.write('/** 江心线和江宽：[x, y, w, ...]，每 40 px 一点（地标、桥按它落在江边） */\nexport const YZ_CEN: number[] = %s;\n' % json.dumps([round(v, 1) for p in cen40 for v in (p[0], p[1], float(np.interp(p[0] / KX + LON0, wl, wv)))]))
    fp.write('/** 两个湖口在江上的位置 */\nexport const YZ_LAKE_MOUTHS = %s;\n' % json.dumps(lake_mouths))
print('river pts', len(cen_r), 'route', len(route), 'tribs', len(tribs), 'lakes', len(lakes), 'flows', len(flows), 'estuary rings', len(est), meta)
