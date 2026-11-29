# 04 启程 GTA 式切换的地图套件：把参考图和地理数据描成平滑轮廓，写成 switchMapsData.ts（SwitchMaps.tsx 读）。
# 用法：python3 -I src/v3x/svg/make_switch_maps.py <参考/地图 文件夹>
#
# 每一级地图都是「定位针在 (0, 0)、标称画面 1920 × 1080」的本地坐标：镜头停在这一级时，这一级正好铺满画面。
# 相邻两级的比例 = 两级标称宽度之比，所以 transit 只要对着 (0, 0) 按比例推拉就能嵌套对齐。
#   提瓦特一侧（拉远）：须弥城 city → 须弥 region → 提瓦特 teyvat。单位是 HoYoLAB 互动地图最大一级（P0）的像素，
#     官方各级图块之间正好是 2 的倍数（SIFT 核过：P0 → N1 ×0.5，N1 → N3 ×0.25），定位针 = 净善宫。
#   地球一侧（推近）：地球 globe → 东亚 eastasia → 华北 huabei → 北京环路 rings → 北京城区 beijing。
#     全部用以什刹海站为中心的正射投影，单位是公里；不画国界，只有海岸线、湖、河（Natural Earth）和北京的环路、水系（OSM）。
import json, math, sys, os
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

REF = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'switchMapsData.ts')
NW, NH = 1920, 1080

# ───────── 共用：轮廓 → 平滑路径 ─────────
def smooth_ring(pts, closed=True):
    """Catmull-Rom 过点的三次曲线（点已经抽稀过）"""
    n = len(pts)
    if n == 2 and not closed:
        return 'M%.1f,%.1fL%.1f,%.1f' % (pts[0][0], pts[0][1], pts[1][0], pts[1][1])
    if n < 3:
        return ''
    P = lambda i: pts[i % n] if closed else pts[max(0, min(n - 1, i))]
    d = 'M%.1f,%.1f' % tuple(pts[0])
    segs = n if closed else n - 1
    for i in range(segs):
        p0, p1, p2, p3 = P(i - 1), P(i), P(i + 1), P(i + 2)
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += 'C%.1f,%.1f %.1f,%.1f %.1f,%.1f' % (c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    return d + ('Z' if closed else '')

def merge_lines(feats):
    """首尾相接的路段连成长线（OSM 的路段共用端点）"""
    segs = []
    for f in feats:
        g = f['geometry']
        if g['type'] == 'LineString':
            segs.append([tuple(p[:2]) for p in g['coordinates']])
        elif g['type'] == 'MultiLineString':
            segs += [[tuple(p[:2]) for p in L] for L in g['coordinates']]
    merged = []
    while segs:
        cur = segs.pop()
        grown = True
        while grown:
            grown = False
            for i, sg in enumerate(segs):
                if sg[0] == cur[-1]: cur = cur + sg[1:]
                elif sg[-1] == cur[0]: cur = sg + cur[1:]
                elif sg[0] == cur[0]: cur = sg[::-1] + cur[1:]
                elif sg[-1] == cur[-1]: cur = cur + sg[::-1][1:]
                else: continue
                segs.pop(i); grown = True; break
        merged.append(cur)
    return [{'geometry': {'type': 'LineString', 'coordinates': L}} for L in merged]

def mask_paths(mask, to_local, eps, min_area, blur=0, open_r=0, close_r=0):
    """二值图 → 平滑闭合路径（洞用 evenodd）。to_local: 像素 → 本地坐标；eps 抽稀容差（像素）"""
    m = mask.astype(np.uint8) * 255
    if open_r:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * open_r + 1, 2 * open_r + 1)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k)
    if close_r:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * close_r + 1, 2 * close_r + 1)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
    if blur:
        m = cv2.GaussianBlur(m, (0, 0), blur); m = ((m > 127) * 255).astype(np.uint8)
    cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in cs:
        if abs(cv2.contourArea(c)) < min_area:
            continue
        a = cv2.approxPolyDP(c, eps, True)[:, 0, :].astype(float)
        if len(a) < 3:
            continue
        out.append(smooth_ring([to_local(x, y) for x, y in a]))
    return ' '.join(out)

def fill_holes(mask, max_area):
    """陆地里被误判成水的小洞补上（大湖留着）"""
    inv = (~mask).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv, 8)
    h, w = mask.shape
    out = mask.copy()
    for i in range(1, n):
        x, y, ww, hh, a = st[i]
        if a < max_area and x > 0 and y > 0 and x + ww < w and y + hh < h:
            out[lab == i] = True
    return out

def classes(rgb, alpha=None, white_void=False):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(int)
    H, S, V = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2]
    void = (V < 48)
    if alpha is not None:
        void |= alpha < 128
    if white_void:
        void |= (S < .06) & (V > 235)
    sea = (~void) & (H >= 165) & (H <= 215) & (((V < 175) & (S > .25)) | (S > .34))   # 亮青的那圈地图边界线也算海
    snow = (~void) & (~sea) & (V >= 165) & (S < .33) & (((H >= 160) & (H <= 230)) | (S < .12))
    desert = (~void) & (~sea) & (H >= 18) & (H <= 48) & (S > .3) & (V > 110)
    return dict(void=void, sea=sea, snow=snow, desert=desert, H=H, S=S, V=V)

def load(path, scale=1.0):
    im = Image.open(path).convert('RGBA')
    if scale != 1:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    a = np.array(im)
    return a[..., :3].copy(), a[..., 3].copy()

O = os.path.join(REF, 'genshin_official')
DATA = {}

# ───────── 提瓦特一侧 ─────────
PIN_P0 = (1093.9, 1113.1)                       # 净善宫在 P0（sumeru_city_hoyolab_P0_2304）上的像素
PIN_N1 = (3106.8, 1708.4)
PIN_N3 = (2568.6, 1451.0)
W_CITY, W_REGION, W_TEYVAT = 900, 3600, 24000   # 各级标称宽度（P0 像素）：×4、×6.67
TEYVAT_CENTER_N3 = (2300, 1150)                 # 整片大陆的视觉中心（最后一跳可以往这里漂）

def lv_tf(pin, w_px):
    k = NW / w_px
    return lambda x, y: ((x - pin[0]) * k, (y - pin[1]) * k)

# 须弥城：P0 原尺寸
rgb, al = load(os.path.join(O, 'sumeru_city_hoyolab_P0_2304.png'))
c = classes(rgb, al)
tf = lv_tf(PIN_P0, W_CITY)
H, S, V = c['H'], c['S'], c['V']
land = fill_holes(~c['void'] & ~c['sea'], 400)
water = ~land & ~c['void']
# 城区范围（crop900 坐标的几个椭圆）：树冠上一片、右边一片、南边下城、北边广场
C9 = (700, 680)                                   # crop900 在 P0 里的偏移
ZONES = [(420, 420, 72, 52), (585, 462, 46, 52), (598, 540, 78, 46), (500, 362, 70, 24)]
yy, xx = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
zone = np.zeros(rgb.shape[:2], bool)
for zx, zy, rx, ry in ZONES:
    zone |= ((xx - zx - C9[0]) / rx) ** 2 + ((yy - zy - C9[1]) / ry) ** 2 < 1
city = zone & (((S < .25) & (V > 150)) | ((H >= 160) & (H <= 245) & (S > .25) & (V > 110)))
city = cv2.morphologyEx(city.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
water = water & ~zone
# 树冠：手定的一团圆（crop900 坐标），盖在主干西头（净善宫就在树冠上）
CANOPY9 = [(330, 430, 30), (362, 402, 34), (378, 456, 36), (412, 420, 40), (440, 468, 28), (300, 455, 22), (346, 486, 24), (422, 386, 26), (452, 432, 26), (395, 488, 22)]
canopy_c = [(*tf(x + C9[0], y + C9[1]), r * NW / W_CITY) for x, y, r in CANOPY9]
cmask = np.zeros(rgb.shape[:2], bool)
for x, y, r in CANOPY9:
    cmask |= np.hypot(xx - x - C9[0], yy - y - C9[1]) < r + 4
# 屋顶：城区里按最小间距撒一个个小圆顶
pts = np.argwhere((cv2.erode(city.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~cmask)
rng = np.random.default_rng(7); rng.shuffle(pts)
roofs = []
for yv, xv in pts:
    if cmask[yv, xv]:
        continue
    if all((xv - a) ** 2 + (yv - b) ** 2 > 9.5 ** 2 for a, b, _ in roofs):
        roofs.append((xv, yv, 4.6 + rng.random() * 1.8))
roofs_l = [(*tf(x, y), r * NW / W_CITY) for x, y, r in roofs]
DOMES9 = [(472, 451, 19), (528, 467, 11)]       # 两座蓝色大圆顶
domes_l = [(*tf(x + C9[0], y + C9[1]), r * NW / W_CITY) for x, y, r in DOMES9]
hi = land & (V > 150)
road = land & (H >= 30) & (H <= 55) & (S > .18) & (S < .5) & (V > 175) & ~zone
DATA['city'] = dict(
    land=mask_paths(land, tf, 1.6, 300, blur=2.5, open_r=2),
    hi=mask_paths(hi & ~zone, tf, 3.0, 1400, blur=7, open_r=3),
    water=mask_paths(water, tf, 1.6, 200, blur=2.5, open_r=2),
    road=mask_paths(road, tf, 1.2, 160, blur=1.2, open_r=1),
    zone=mask_paths(zone & land, tf, 2, 400, blur=6),
)
CIRCLES = dict(canopy=[[round(v, 1) for v in c] for c in canopy_c], roofs=[[round(v, 1) for v in c] for c in roofs_l], domes=[[round(v, 1) for v in c] for c in domes_l])
# 给须弥地区那一级用：同一团树冠和城区按 ×1/4 缩
k4 = W_CITY / W_REGION
CIRCLES['regionCanopy'] = [[round(x * k4, 1), round(y * k4, 1), round(r * k4, 1)] for x, y, r in canopy_c]
DATA['_cityInRegion'] = dict(city=mask_paths(zone, lv_tf(PIN_P0, W_REGION), 1.5, 100, blur=3), canopy='')
CITY_LABEL = tf(1150, 1150)

# 须弥地区：N1（P0 的 1/2）
rgb, al = load(os.path.join(O, 'sumeru_region_hoyolab_N1_4096.png'))
c = classes(rgb, al)
tf = lv_tf(PIN_N1, W_REGION / 2)
land = fill_holes(~c['void'] & ~c['sea'], 1500)
green = land & ~c['desert'] & ~c['snow']
DATA['region'] = dict(
    world=mask_paths(~c['void'], tf, 2, 4000, blur=3, open_r=3),
    land=mask_paths(land, tf, 1.8, 900, blur=3, open_r=3),
    forest=mask_paths(green & (c['V'] < 140), tf, 2.4, 6000, blur=8, open_r=4),
    desert=mask_paths(c['desert'], tf, 2, 3000, blur=6, open_r=4),
    city=DATA['_cityInRegion']['city'],
)
REGION_LABELS = dict(desert=tf(1800, 1900), forest=tf(3300, 2300))

# 提瓦特：N3 原尺寸
rgb, al = load(os.path.join(O, 'teyvat_hoyolab_N3_4608x2304.png'))
c = classes(rgb, al)
tf = lv_tf(PIN_N3, W_TEYVAT / 8)
world = ~c['void']
land = fill_holes(world & ~c['sea'], 3000)
DATA['teyvat'] = dict(
    world=mask_paths(world, tf, 1.8, 2500, blur=3, open_r=4),
    land=mask_paths(land, tf, 1.5, 300, blur=2.4, open_r=2),
    desert=mask_paths(c['desert'], tf, 1.6, 600, blur=3, open_r=2),
    snow=mask_paths(land & (c['snow'] | ((c['V'] > 150) & (c['S'] < .35))), tf, 1.6, 900, blur=3, open_r=2),
)
DATA.pop('_cityInRegion')
TEYVAT_CENTER = tf(*TEYVAT_CENTER_N3)

# ───────── 地球一侧：以什刹海站为中心的正射投影（公里） ─────────
R_EARTH = 6371.0
line8 = json.load(open(os.path.join(REF, 'osm_beijing', 'beijing_subway_line8.geojson')))
PIN_LL = None
for f in line8['features']:
    if f['geometry']['type'] == 'Point' and '什刹海' in (f['properties'].get('name') or ''):
        PIN_LL = tuple(f['geometry']['coordinates']); break
assert PIN_LL, '找不到什刹海站'
LON0, LAT0 = math.radians(PIN_LL[0]), math.radians(PIN_LL[1])

def ortho(lon, lat):
    l, p = math.radians(lon), math.radians(lat)
    cosc = math.sin(LAT0) * math.sin(p) + math.cos(LAT0) * math.cos(p) * math.cos(l - LON0)
    x = R_EARTH * math.cos(p) * math.sin(l - LON0)
    y = R_EARTH * (math.cos(LAT0) * math.sin(p) - math.sin(LAT0) * math.cos(p) * math.cos(l - LON0))
    return x, -y, cosc

W_KM = dict(globe=2 * R_EARTH * NW / 760, eastasia=6000, huabei=1000, rings=40, beijing=12)

def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    a = np.array(pts)
    keep = np.zeros(len(a), bool); keep[0] = keep[-1] = True
    stack = [(0, len(a) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        p, q = a[i], a[j]; d = q - p; L = math.hypot(*d) or 1e-9
        dist = np.abs(np.cross(d, a[i + 1:j] - p)) / L
        k = int(np.argmax(dist))
        if dist[k] > eps:
            keep[i + 1 + k] = True; stack += [(i, i + 1 + k), (i + 1 + k, j)]
    return [tuple(v) for v in a[keep]]

def geo_paths(features, level, closed=True, eps_px=1.2, min_px=2.0, box=1.6):
    """GeoJSON → 本地坐标路径；只留在画面 box 倍范围里的部分"""
    k = NW / W_KM[level]
    lim_x, lim_y = NW / 2 * box, NH / 2 * box
    out = []
    def ring(coords):
        pts = []
        for lon, lat, *_ in coords:
            x, y, cc = ortho(lon, lat)
            if cc < 0:
                continue
            pts.append((x * k, y * k))
        if len(pts) < 2:
            return
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        if max(xs) < -lim_x or min(xs) > lim_x or max(ys) < -lim_y or min(ys) > lim_y:
            return
        if closed and (max(xs) - min(xs)) < min_px and (max(ys) - min(ys)) < min_px:
            return
        if closed:
            # 闭合环首尾是同一点：从离起点最远的点切开，两半各抽稀
            if pts[0] == pts[-1]:
                pts = pts[:-1]
            if len(pts) < 3:
                return
            m = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
            pts = rdp(pts[:m + 1], eps_px)[:-1] + rdp(pts[m:] + [pts[0]], eps_px)[:-1]
            if len(pts) < 3:
                return
        elif pts[0] == pts[-1] and len(pts) > 3:
            # 首尾相接的线（五环连成了一整圈）：从离起点最远的点切开抽稀，不然整圈会被抽成一个点
            m = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
            pts = rdp(pts[:m + 1], eps_px)[:-1] + rdp(pts[m:], eps_px)
        else:
            pts = rdp(pts, eps_px)
        out.append(smooth_ring(pts, closed))
    for f in features:
        g = f['geometry']
        if g is None:
            continue
        T, C = g['type'], g['coordinates']
        if T == 'Polygon':
            for r in C: ring(r)
        elif T == 'MultiPolygon':
            for poly in C:
                for r in poly: ring(r)
        elif T == 'LineString':
            ring(C)
        elif T == 'MultiLineString':
            for r in C: ring(r)
    return ' '.join(p for p in out if p)

EA = os.path.join(REF, 'eastasia_clipped')
gj = lambda p: json.load(open(p))['features']
land50 = gj(os.path.join(EA, 'ne_50m_land_eastasia.geojson'))
land10 = gj(os.path.join(EA, 'ne_10m_land_eastasia.geojson'))
isl10 = gj(os.path.join(EA, 'ne_10m_minor_islands_eastasia.geojson'))
lakes50 = gj(os.path.join(EA, 'ne_50m_lakes_eastasia.geojson'))
rivers50 = gj(os.path.join(EA, 'ne_50m_rivers_lake_centerlines_eastasia.geojson'))
DATA['eastasia'] = dict(land=geo_paths(land50 + isl10, 'eastasia', eps_px=1.1, min_px=3), lakes=geo_paths(lakes50, 'eastasia', eps_px=1, min_px=6),
                        rivers=geo_paths(rivers50, 'eastasia', closed=False, eps_px=1.2))
DATA['huabei'] = dict(land=geo_paths(land10 + isl10, 'huabei', eps_px=2.2, min_px=3, box=1.4), lakes=geo_paths(lakes50, 'huabei', eps_px=1, min_px=4),
                      rivers=geo_paths(rivers50, 'huabei', closed=False, eps_px=1.0))

# 地球：全世界陆地（50m），存经纬度，组件里按自转角现投影。
# 大块陆地先按 15° 经纬格切成小块（平面上 Sutherland–Hodgman 裁），贴着圆边那一块被压到边上时不会绕一圈
def clip_rect(poly, x0, y0, x1, y1):
    def clip(pts, inside, inter):
        out = []
        for i in range(len(pts)):
            P, Q = pts[i - 1], pts[i]
            if inside(Q):
                if not inside(P): out.append(inter(P, Q))
                out.append(Q)
            elif inside(P):
                out.append(inter(P, Q))
        return out
    def ix(x):
        return lambda P, Q: (x, P[1] + (Q[1] - P[1]) * (x - P[0]) / ((Q[0] - P[0]) or 1e-12))
    def iy(y):
        return lambda P, Q: (P[0] + (Q[0] - P[0]) * (y - P[1]) / ((Q[1] - P[1]) or 1e-12), y)
    pts = poly
    for inside, inter in ((lambda p: p[0] >= x0, ix(x0)), (lambda p: p[0] <= x1, ix(x1)), (lambda p: p[1] >= y0, iy(y0)), (lambda p: p[1] <= y1, iy(y1))):
        if not pts: break
        pts = clip(pts, inside, inter)
    return pts
world_land = gj(os.path.join(REF, 'naturalearth_raw', 'ne_50m_land.geojson'))
globe = []
for f in world_land:
    g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    for poly in polys:
        r = poly[0]
        xs = [p[0] for p in r]; ys = [p[1] for p in r]
        if (max(xs) - min(xs)) * (max(ys) - min(ys)) < 1.5 or max(ys) < -58:
            continue
        q = [(p[0], p[1]) for p in r][:-1]
        m = max(range(len(q)), key=lambda i: (q[i][0] - q[0][0]) ** 2 + (q[i][1] - q[0][1]) ** 2)
        s = rdp(q[:m + 1], .45)[:-1] + rdp(q[m:] + [q[0]], .45)[:-1]
        if len(s) < 4:
            continue
        if (max(xs) - min(xs)) <= 15 and (max(ys) - min(ys)) <= 15:
            globe.append([[round(x, 2), round(y, 2)] for x, y in s]); continue
        for gx in range(int(math.floor(min(xs) / 15)) * 15, int(max(xs)) + 15, 15):
            for gy in range(int(math.floor(min(ys) / 15)) * 15, int(max(ys)) + 15, 15):
                piece = clip_rect(s, gx, gy, gx + 15, gy + 15)
                if len(piece) >= 3:
                    globe.append([[round(x, 2), round(y, 2)] for x, y in piece])

# 北京：OSM
BJ = os.path.join(REF, 'osm_beijing')
ring2 = gj(os.path.join(BJ, 'beijing_ring2_mainline.geojson'))  # 合并在后面
water = gj(os.path.join(BJ, 'beijing_water.geojson'))
water = [f for f in water if '盖板' not in json.dumps(f['properties'], ensure_ascii=False)]
shapes = gj(os.path.join(BJ, 'beijing_axis_landmarks_shapes.geojson'))
points = gj(os.path.join(BJ, 'beijing_axis_landmarks_points.geojson'))
l8 = [f for f in line8['features'] if f['geometry']['type'] in ('LineString', 'MultiLineString')]
rings_rel = json.load(open(os.path.join(REF, 'osm_rings_raw', 'rings_rel.json')))['elements']
ring_feats = {}
for e in rings_rel:
    nm = e['tags']['name']
    lines = [[(p['lon'], p['lat']) for p in m['geometry']] for m in e['members'] if m['type'] == 'way' and 'geometry' in m]
    ring_feats[nm] = [{'geometry': {'type': 'LineString', 'coordinates': L}} for L in lines]
def bridge(feats, tol=.006):
    """环路数据里有几处路段端点没接上（立交处），离得近的端点连起来；自己首尾很近的就闭合"""
    L = [list(map(tuple, f['geometry']['coordinates'])) for f in feats]
    dist = lambda a, b: math.hypot((a[0] - b[0]) * .766, a[1] - b[1])
    while True:
        best = None
        for i in range(len(L)):
            for j in range(len(L)):
                if i == j:
                    continue
                for ei in (0, -1):
                    for ej in (0, -1):
                        dd = dist(L[i][ei], L[j][ej])
                        if dd < tol and (best is None or dd < best[0]):
                            best = (dd, i, ei, j, ej)
        if best is None:
            break
        _, i, ei, j, ej = best
        a = L[i] if ei == -1 else L[i][::-1]
        b = L[j] if ej == 0 else L[j][::-1]
        L = [x for k, x in enumerate(L) if k not in (i, j)] + [a + b]
    for x in L:
        if x[0] != x[-1] and dist(x[0], x[-1]) < tol:
            x.append(x[0])
    return [{'geometry': {'type': 'LineString', 'coordinates': x}} for x in L]
ring2 = bridge(merge_lines(ring2))
ring_feats = {k: bridge(merge_lines(v)) for k, v in ring_feats.items()}
print('环路段数', {k: len(v) for k, v in ring_feats.items()}, len(ring2))
l8 = merge_lines(l8)
def named(feats, *keys):
    return [f for f in feats if any(k in (f['properties'].get('name') or '') for k in keys)]
palace = named(shapes, '故宫', '紫禁城')
jingshan = named(shapes, '景山')
square = named(shapes, '天安门广场')
DATA['rings'] = dict(
    ring2=geo_paths(ring2, 'rings', closed=False, eps_px=.8),
    ring3=geo_paths(ring_feats.get('三环路', []), 'rings', closed=False, eps_px=.8),
    ring4=geo_paths(ring_feats.get('北京四环路', []), 'rings', closed=False, eps_px=.8),
    ring5=geo_paths(ring_feats.get('五环路', []), 'rings', closed=False, eps_px=.8),
    water=geo_paths(water, 'rings', eps_px=.8, min_px=2),
)

# ── 环路一级加内容（10-25 检查点 7：二到五环的白路压在浅绿底上发白、停的半秒发空）──
#    各环之间分层上色（越往里越深一档）、公园、湖、河、西山、8 号线；北京城区那一级的底色跟着二环、三环内外对上
RR = os.path.join(REF, 'osm_rings_raw')
def ov_feats(path, keep=lambda t: True):
    """Overpass（out geom）→ GeoJSON 样的要素；关系的外圈首尾连起来"""
    out = []
    for e in json.load(open(path))['elements']:
        t = e.get('tags', {})
        if not keep(t):
            continue
        if e['type'] == 'way' and 'geometry' in e:
            pts = [(q['lon'], q['lat']) for q in e['geometry']]
            if len(pts) > 3 and pts[0] == pts[-1]:
                out.append({'properties': t, 'geometry': {'type': 'Polygon', 'coordinates': [pts]}})
            else:
                out.append({'properties': t, 'geometry': {'type': 'LineString', 'coordinates': pts}})
        elif e['type'] == 'relation':
            ws = [{'geometry': {'type': 'LineString', 'coordinates': [(q['lon'], q['lat']) for q in m['geometry']]}}
                  for m in e['members'] if m['type'] == 'way' and m.get('role', 'outer') in ('outer', '') and 'geometry' in m]
            for f in merge_lines(ws):
                c = f['geometry']['coordinates']
                if len(c) > 3 and c[0] == c[-1]:
                    out.append({'properties': t, 'geometry': {'type': 'Polygon', 'coordinates': [c]}})
    return out

class Grid:
    """以什刹海站为中心的公里网格（栅格化用）：px_km 每公里几像素，半宽半高按公里"""
    def __init__(self, px_km, hw, hh):
        self.k, self.W, self.H = px_km, int(2 * hw * px_km), int(2 * hh * px_km)
    def pts(self, coords):
        a = []
        for lon, lat, *_ in coords:
            x, y, _ = ortho(lon, lat); a.append((x * self.k + self.W / 2, y * self.k + self.H / 2))
        return np.round(np.array(a) * 16).astype(np.int32)
    def lines(self, feats, w):
        m = np.zeros((self.H, self.W), np.uint8)
        for f in feats:
            g = f['geometry']; Ls = [g['coordinates']] if g['type'] == 'LineString' else (g['coordinates'] if g['type'] == 'MultiLineString' else [r for r in g['coordinates']])
            for L in Ls:
                cv2.polylines(m, [self.pts(L)], False, 255, int(w), cv2.LINE_8, 4)
        return m > 0
    def polys(self, feats):
        m = np.zeros((self.H, self.W), np.uint8)
        for f in feats:
            g = f['geometry']
            if g['type'] == 'Polygon':
                cv2.fillPoly(m, [self.pts(g['coordinates'][0])], 255, cv2.LINE_8, 4)
        return m > 0
    def to(self, level):
        k = NW / W_KM[level]
        return lambda x, y: ((x - self.W / 2) / self.k * k, (y - self.H / 2) / self.k * k)
    def inside(self, feats, w=7):
        """环路围住的那一块（从中心灌水，灌到路的中线）"""
        wall = self.lines(feats, w).astype(np.uint8) * 255
        ff = wall.copy(); msk = np.zeros((self.H + 2, self.W + 2), np.uint8)
        cv2.floodFill(ff, msk, (self.W // 2, self.H // 2), 128)
        m = ff == 128
        assert m.mean() < .6, '环路没有闭合，灌出去了'
        r = int(w // 2) + 1
        return cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0

GZ = Grid(40, 32, 26)
ring_lines = {'ring2': ring2, 'ring3': ring_feats.get('三环路', []), 'ring4': ring_feats.get('北京四环路', []), 'ring5': ring_feats.get('五环路', [])}
zones = {n: GZ.inside(f) for n, f in ring_lines.items()}
for n, z in zones.items():
    print('环内', n, round(z.sum() / GZ.k ** 2, 1), 'km²')
for lv, eps in (('rings', .8), ('beijing', .6)):
    for n in ('ring2', 'ring3', 'ring4', 'ring5'):
        if lv == 'beijing' and n in ('ring4', 'ring5'):
            continue
        DATA.setdefault('zones_' + lv, {})['z' + n[-1]] = mask_paths(zones[n], GZ.to(lv), eps, 40, blur=1.2)

# 公园（大的才留）、西山
parks_all = ov_feats(os.path.join(RR, 'parks.overpass.json'), lambda t: t.get('leisure') == 'park' and '街道' not in t.get('name', '') and '小区' not in t.get('name', ''))
zoo = ov_feats(os.path.join(RR, 'hills.overpass.json'), lambda t: t.get('tourism') == 'zoo')
HILL_KEYS = ('西山国家森林公园', '香山公园', '八大处公园', '国家植物园', '百望山森林公园', '鹫峰国家森林公园', '凤凰岭自然风景公园')
hills = ov_feats(os.path.join(RR, 'hills.overpass.json'), lambda t: any(k in t.get('name', '') for k in HILL_KEYS))
print('公园', len(parks_all), '西山', sorted(set(f['properties']['name'] for f in hills)))
GH = Grid(16, 32, 26)
hm = GH.polys(hills)
# 西山：几处山地公园连成一片山体，往西接到画外。山前那条线照实际地形取几个点（凤凰岭 → 百望山 → 香山 → 八大处 → 石景山 → 门头沟），线以西都是山
FRONT = [(116.06, 40.16), (116.12, 40.09), (116.205, 40.045), (116.258, 40.035), (116.245, 40.012), (116.205, 39.995), (116.196, 39.965),
         (116.182, 39.94), (116.155, 39.915), (116.115, 39.89), (116.08, 39.86), (116.05, 39.82), (116.03, 39.74), (115.5, 39.74), (115.5, 40.16)]
cv2.fillPoly(fm := np.zeros((GH.H, GH.W), np.uint8), [GH.pts(FRONT)], 255, cv2.LINE_8, 4)
hm = (hm | (fm > 0)).astype(np.uint8) * 255
hm = cv2.morphologyEx(hm, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
hm = cv2.GaussianBlur(hm, (0, 0), 4) > 127
lines_h = []
for d in (8, 18, 30, 44):
    e = cv2.erode(hm.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * d + 1, 2 * d + 1))) > 0
    lines_h.append(e)
DATA['rings'].update(
    parks=geo_paths(parks_all + zoo, 'rings', eps_px=.8, min_px=9),
    hills=mask_paths(hm, GH.to('rings'), 1.5, 200),
    hillLines=' '.join(mask_paths(e, GH.to('rings'), 1.5, 200) for e in lines_h),
    lakes=geo_paths(ov_feats(os.path.join(RR, 'water_rings.overpass.json'), lambda t: t.get('natural') == 'water'), 'rings', eps_px=.8, min_px=5),
    line8=geo_paths(l8, 'rings', closed=False, eps_px=.8),
    **{z: p for z, p in DATA.pop('zones_rings').items()},
)
RIV_BIG = ('永定河', '京密引水渠', '温榆河', '北运河', '通惠河', '凉水河', '清河')
RIV_SMALL = ('南长河', '北长河', '坝河', '亮马河', '北小河', '萧太后河', '万泉河', '护城河', '南护城河', '转河', '小月河', '土城沟')
riv = ov_feats(os.path.join(RR, 'water_rings.overpass.json'), lambda t: t.get('waterway') in ('river', 'canal'))
def riv_named(keys):
    fs = [f for f in riv if f['properties'].get('name') in keys and f['geometry']['type'] == 'LineString']
    return merge_lines(fs)
DATA['rings'].update(rivers=geo_paths(riv_named(RIV_BIG), 'rings', closed=False, eps_px=.9), streams=geo_paths(riv_named(RIV_SMALL), 'rings', closed=False, eps_px=.9))

DATA['beijing'] = dict(
    ring2=geo_paths(ring2, 'beijing', closed=False, eps_px=.7),
    water=geo_paths(water, 'beijing', eps_px=.7, min_px=3),
    palace=geo_paths(palace, 'beijing', eps_px=.7, min_px=10),
    jingshan=geo_paths(jingshan, 'beijing', eps_px=.7, min_px=10),
    square=geo_paths(square, 'beijing', eps_px=.7, min_px=10),
    line8=geo_paths(l8, 'beijing', closed=False, eps_px=.7),
    ring3=geo_paths(ring_lines['ring3'], 'beijing', closed=False, eps_px=.7),
    parks=geo_paths(parks_all + zoo, 'beijing', eps_px=.7, min_px=14),
    **{z: p for z, p in DATA.pop('zones_beijing').items()},
)
# 中轴线上的点（从南到北）
AXIS_KEYS = ['永定门', '正阳门', '天安门', '午门', '神武门', '万春亭', '鼓楼', '钟楼']
axis = []
for key in AXIS_KEYS:
    for f in points:
        nm = f['properties'].get('name') or ''
        if nm.startswith(key) or key in nm:
            x, y, _ = ortho(*f['geometry']['coordinates'][:2]); k = NW / W_KM['beijing']
            axis.append({'name': key, 'x': round(x * k, 1), 'y': round(y * k, 1)}); break
# 8 号线的站（北京城区那一级画面里的）
stations = []
for f in line8['features']:
    if f['geometry']['type'] == 'Point':
        x, y, _ = ortho(*f['geometry']['coordinates'][:2]); k = NW / W_KM['beijing']
        if abs(x * k) < NW and abs(y * k) < NH:
            stations.append({'name': f['properties'].get('name'), 'x': round(x * k, 1), 'y': round(y * k, 1)})

meta = dict(
    pinP0=PIN_P0, pinLL=PIN_LL, widthsP0=dict(city=W_CITY, region=W_REGION, teyvat=W_TEYVAT), widthsKm=W_KM,
    teyvatCenter=[round(v, 1) for v in TEYVAT_CENTER], cityCenter=[round(v, 1) for v in CITY_LABEL],
    regionLabels={k: [round(a, 1) for a in v] for k, v in REGION_LABELS.items()},
    axis=axis, stations=stations, circles=CIRCLES,
)
with open(OUT, 'w') as fo:
    fo.write('// 由 make_switch_maps.py 生成，别手改。来源见 旅行包装/打磨/svg/检查点6/参考/地图/来源.md\n')
    fo.write('// © OpenStreetMap contributors（北京环路、水系、8 号线，ODbL）；Natural Earth（公有领域）；提瓦特各级轮廓照 HoYoLAB 官方互动地图描\n')
    fo.write('export const SWM_META = ' + json.dumps(meta, ensure_ascii=False) + ' as const;\n')
    fo.write('export const SWM: Record<string, Record<string, string>> = ' + json.dumps(DATA, ensure_ascii=False) + ';\n')
    fo.write('export const SWM_GLOBE: number[][][] = ' + json.dumps(globe, separators=(',', ':')) + ';\n')
print('写好', OUT, os.path.getsize(OUT) // 1024, 'KB')
for k, v in DATA.items():
    print(k, {kk: len(vv) // 1024 for kk, vv in v.items()})
print('pin', PIN_LL, 'axis', [a['name'] for a in axis], 'stations', len(stations))
