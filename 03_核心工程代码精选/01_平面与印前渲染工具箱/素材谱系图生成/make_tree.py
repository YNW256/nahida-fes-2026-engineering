"""素材谱系图：把美术主文件夹的文件树画成一张大图（放射状的树 + 几圈数据环 + 展开图和三张小图）。

    python3 make_tree.py            # 写出 素材谱系图.html，再用 Chrome 出 PNG
    python3 make_tree.py --dark     # 深色版

数据取自素材库里 00素材浏览/data/library.js（文件清单、大小、修改时间、缩略图），只读。
这张图是给人看的，不是给人查的：小字不保证看得清。
"""
import sys, os, re, json, math, time, base64, io, collections, hashlib, urllib.parse
from PIL import Image

LIB = '<美术素材库>'
SITE = LIB + '/00素材浏览'
HERE = os.path.dirname(os.path.abspath(__file__))
DARK = '--dark' in sys.argv

W, H = 6000, 7300
CX, CY = 3000, 2950
R_C, R_IN, R_LEAF = 250, 285, 1640
R_DOT, R_LAB, LAB_MAX = 1653, 1666, 400
R_DATE0, R_DATE1 = 2092, 2108
R_BAR0, BAR_MAX = 2120, 150
R_ITEM = 2290
R_TH0, TH = 2340, 27.0                       # 缩略图错开排成两圈
R_IDX = 2412                                 # 每十个文件一道刻度
R_CAT = 2452
R_OUT = 2660
TOPGAP, CATGAP = 7.0, 1.5

if DARK:
    PAPER, PAPER2, INK, INK2, INK3, LINE = '#10160a', '#151d0d', '#eef4dc', '#b7c698', '#6f7d55', 'rgba(226,236,198,.16)'
    GREEN, GOLD = '#a2cf22', '#e0bf4a'
    CATS = ['#cfe07a', '#b6dc3c', '#9fcc1e', '#84c23a', '#62b55a', '#49a67c', '#8fb060', '#7f8a6c']
    CATI = ['#e4efae', '#d6ee8a', '#c8e670', '#b4e086', '#a0d99a', '#8fd0b2', '#bcd69a', '#aab396']
else:
    PAPER, PAPER2, INK, INK2, INK3, LINE = '#f7fce8', '#eef6d6', '#27340a', '#5f7226', '#a3b47a', 'rgba(74,99,1,.16)'
    GREEN, GOLD = '#84b403', '#b8911f'
    CATS = ['#a9c43c', '#84b403', '#6fa312', '#57932a', '#3f8440', '#2f7558', '#5c7f3a', '#a2ab8e']
    CATI = ['#5d7a05', '#4a6301', '#3e5c07', '#33570f', '#244d22', '#1c4533', '#344a1f', '#6b745a']
KIND = dict(image='#84b403', vector='#4a6301', source='#253201', font=GOLD, doc='#b5d268', code='#9db180', video=GOLD, other='#c3d1a6')
if DARK:
    KIND.update(image='#a2cf22', vector='#d6ee8a', source='#f1f7de', doc='#7fa046', code='#6f8a5a')
KIND_ZH = dict(image='位图', vector='矢量', source='源文件', font='字体', doc='文档', code='代码', video='视频', other='其他')

esc = lambda s: str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
nat = lambda s: [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]


def tw(s, size, ascii_w=0.56):
    """估一段字有多宽。"""
    n = 0.0
    for ch in s:
        o = ord(ch)
        n += 1.0 if o > 0x2e7f else (0.3 if ch == ' ' else 0.34 if ch in '.,-_()[]\'·:;!|' else ascii_w)
    return n * size


def clip(s, size, maxw):
    if tw(s, size) <= maxw: return s
    while s and tw(s + '…', size) > maxw: s = s[:-1]
    return s + '…'


def mix(a, b, t):
    A = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; B = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(round(A[i] + (B[i] - A[i]) * t) for i in range(3))


def P(a, r):
    """a 从正上方顺时针量（度）。"""
    t = math.radians(a)
    return CX + r * math.sin(t), CY - r * math.cos(t)


def pt(a, r):
    x, y = P(a, r); return f'{x:.1f},{y:.1f}'


def sector(a0, a1, r0, r1):
    big = 1 if a1 - a0 > 180 else 0
    return f'M{pt(a0, r0)}L{pt(a0, r1)}A{r1:.1f},{r1:.1f} 0 {big},1 {pt(a1, r1)}L{pt(a1, r0)}A{r0:.1f},{r0:.1f} 0 {big},0 {pt(a0, r0)}Z'


def arc(a0, a1, r):
    big = 1 if a1 - a0 > 180 else 0
    return f'M{pt(a0, r)}A{r:.1f},{r:.1f} 0 {big},1 {pt(a1, r)}'


# ---------- 读清单，搭树 ----------
lib = json.loads(open(SITE + '/data/library.js', encoding='utf-8').read()[len('window.LIBRARY = '):-2])
FILES = lib['files']


class Node:
    def __init__(self, name, parent=None, f=None):
        self.name, self.parent, self.f, self.kids = name, parent, f, {}
        self.depth = parent.depth + 1 if parent else 0

root = Node('')
for f in FILES:
    parts = f['p'].split('/'); n = root
    for seg in parts[:-1]:
        if seg not in n.kids: n.kids[seg] = Node(seg, n)
        n = n.kids[seg]
    n.kids['\0' + parts[-1]] = Node(parts[-1], n, f)


def squash(n):
    for key, k in list(n.kids.items()):
        if k.f: continue
        while len(k.kids) == 1 and not next(iter(k.kids.values())).f and n is not root:
            only = next(iter(k.kids.values()))
            k.name, k.kids = k.name + '/' + only.name, only.kids
            for c in k.kids.values(): c.parent = k
        squash(k)
squash(root)
def redepth(n, d):
    n.vdepth = d
    for k in n.kids.values(): redepth(k, d + 1)
redepth(root, 0)


def order(n):
    fs = sorted((k for k in n.kids.values() if k.f), key=lambda k: nat(k.name))
    ds = sorted((k for k in n.kids.values() if not k.f), key=lambda k: nat(k.name))
    n.children = fs + ds
    for d in ds: order(d)
order(root)

groups = [k for k in root.children if not k.f]            # 八个大类
loose = [k for k in root.children if k.f]                 # 根目录的散文件
leaves = []


def walk(n, cat):
    n.cat = cat
    if n.f: leaves.append(n); n.leaves, n.height = 1, 0; return
    for k in n.children: walk(k, cat)
    n.leaves = sum(k.leaves for k in n.children); n.height = 1 + max(k.height for k in n.children)

N = len(FILES)
pitch = (360 - TOPGAP - CATGAP * (len(groups) + 1)) / N
cur = TOPGAP / 2
for k in loose: k.cat = -1; k.leaves, k.height = 1, 0; leaves.append(k); k.a = cur + pitch / 2; cur += pitch
cur += CATGAP
for ci, g in enumerate(groups):
    i0 = len(leaves); walk(g, ci)
    for lf in leaves[i0:]: lf.a = cur + pitch / 2; cur += pitch
    cur += CATGAP


def place(n):
    if not n.f:
        for k in n.children: place(k)
        n.a0, n.a1 = n.children[0].a0, n.children[-1].a1
        n.a = (n.children[0].a + n.children[-1].a) / 2
        frac = n.vdepth / (n.vdepth + n.height)
        n.r = R_IN + (R_LEAF - R_IN) * frac ** 0.92
    else:
        n.a0, n.a1, n.r = n.a - pitch / 2, n.a + pitch / 2, R_LEAF
for g in groups: place(g)
for k in loose: k.a0, k.a1, k.r = k.a - pitch / 2, k.a + pitch / 2, R_LEAF
col = lambda n: CATS[n.cat] if n.cat >= 0 else INK3
ink = lambda n: CATI[n.cat] if n.cat >= 0 else INK2

out = []
A = out.append

# ---------- 底 ----------
A(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
A(f'<rect width="{W}" height="{H}" fill="url(#vig)"/>')
A(f'<rect width="{W}" height="{H}" fill="url(#grid)"/>')
# 中心背后一枚很淡的四叶印
leaf4 = 'M0,-1C.17,-.45 .45,-.17 1,0C.45,.17 .17,.45 0,1C-.17,.45 -.45,.17 -1,0C-.45,-.17 -.17,-.45 0,-1Z'
A(f'<path d="{leaf4}" transform="translate({CX},{CY}) scale(1380)" fill="{GREEN}" opacity="{0.035 if not DARK else 0.05}"/>')
for fr in (0.25, 0.5, 0.75):
    A(f'<circle cx="{CX}" cy="{CY}" r="{R_IN + (R_LEAF - R_IN) * fr ** 0.92:.0f}" fill="none" stroke="{LINE}" stroke-width="1.2" stroke-dasharray="2 9"/>')

# ---------- 枝 ----------
links = []


def collect(n):
    for k in n.children:
        links.append((n, k))
        if not k.f: collect(k)
for g in groups: collect(g)
links.sort(key=lambda e: -e[1].leaves)
for p, k in links:
    w = 0.6 if k.f else min(15, 0.7 + 1.2 * k.leaves ** 0.5)
    rm = (p.r + k.r) / 2
    d = f'M{pt(p.a, p.r)}C{pt(p.a, rm)} {pt(k.a, rm)} {pt(k.a, k.r)}'
    A(f'<path d="{d}" fill="none" stroke="{col(k)}" stroke-width="{w:.2f}" stroke-linecap="round" opacity="{0.42 if k.f else 0.78}"/>')
for g in groups:                                          # 主干：从中心环直出
    w = min(20, 1.4 + 1.2 * g.leaves ** 0.5)
    A(f'<path d="M{pt(g.a, R_C + 26)}L{pt(g.a, g.r)}" stroke="{col(g)}" stroke-width="{w:.1f}" stroke-linecap="round" opacity=".9"/>')
for k in loose:
    A(f'<path d="M{pt(k.a, R_C + 26)}L{pt(k.a, k.r)}" stroke="{INK3}" stroke-width=".7" opacity=".6"/>')


# ---------- 金线：同名的文件（不同文件夹里的版本、差分），沿着树的走向捆成束 ----------
def chain(n):
    c = []
    while n is not None and n is not root: c.append(n); n = n.parent
    return c


def bundle(a, b, beta=0.84):
    ca, cb = chain(a), chain(b)
    ida = {id(x): i for i, x in enumerate(ca)}
    ib = next((i for i, x in enumerate(cb) if id(x) in ida), None)
    ns = ca + cb[::-1] if ib is None else ca[:ida[id(cb[ib])] + 1] + cb[:ib][::-1]
    pts = [P(n.a, R_LEAF - 5 if n.f else n.r) for n in ns]
    m = len(pts) - 1
    pts = [(beta * x + (1 - beta) * (pts[0][0] + (pts[-1][0] - pts[0][0]) * i / m), beta * y + (1 - beta) * (pts[0][1] + (pts[-1][1] - pts[0][1]) * i / m)) for i, (x, y) in enumerate(pts)]
    d = f'M{pts[0][0]:.1f},{pts[0][1]:.1f}'
    if len(pts) == 2: return d + f'L{pts[1][0]:.1f},{pts[1][1]:.1f}'
    for i in range(1, len(pts) - 1):
        ex, ey = pts[-1] if i == len(pts) - 2 else ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)
        d += f'Q{pts[i][0]:.1f},{pts[i][1]:.1f} {ex:.1f},{ey:.1f}'
    return d

fam = collections.defaultdict(list)
for i, lf in enumerate(leaves):
    key = re.sub(r'[（(][^（()）]*[)）]', '', lf.name.rsplit('.', 1)[0]).strip()
    if len(key) >= 2: fam[key].append(lf)
kin = []
for key, ms in fam.items():
    for x, y in zip(ms, ms[1:]):
        if x.parent is not y.parent: kin.append((x, y))
by_path = {lf.f['p']: lf for lf in leaves}
by_size = collections.defaultdict(list)                   # 内容完全相同的文件：先按大小找，再比对内容
for lf in leaves:
    if lf.f['s'] > 200: by_size[lf.f['s']].append(lf)
same = []
for ms in by_size.values():
    if len(ms) < 2: continue
    h = collections.defaultdict(list)
    for lf in ms:
        try:
            with open(LIB + '/' + lf.f['p'], 'rb') as fh: h[hashlib.md5(fh.read(4_000_000)).hexdigest()].append(lf)
        except OSError: pass
    same += [v for v in h.values() if len(v) > 1 and len({id(x.parent) for x in v}) > 1]
twins = [(x, y) for g in same for x, y in zip(g, g[1:])]
for x, y in kin:
    A(f'<path d="{bundle(x, y)}" fill="none" stroke="{GOLD}" stroke-width="1" opacity=".34"/>')
for x, y in twins:
    A(f'<path d="{bundle(x, y, .8)}" fill="none" stroke="{GOLD}" stroke-width="2.6" stroke-linecap="round" opacity=".92"/>')
    for e in (x, y):
        ex, ey = P(e.a, R_LEAF - 5)
        A(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="4.200" fill="{GOLD}"/>')


def nodes(n):
    if n.f: return
    x, y = P(n.a, n.r)
    A(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{1.6 + 0.62 * n.leaves ** 0.5:.1f}" fill="{PAPER}" stroke="{col(n)}" stroke-width="{1.1 if n.leaves < 30 else 2.2}"/>')
    for k in n.children: nodes(k)
for g in groups: nodes(g)


def names(n):
    if n.f: return
    if n.vdepth >= 2:
        size = min(15, 8.5 + 0.9 * n.leaves ** 0.5)
        r0 = n.r + 4 + 0.62 * n.leaves ** 0.5
        x, y = P(n.a, r0); right = n.a < 180
        A(f'<text transform="translate({x:.1f},{y:.1f}) rotate({n.a - 90 if right else n.a + 90:.2f})" text-anchor="{"start" if right else "end"}" dy="{size * .35:.1f}" font-size="{size:.1f}" font-weight="600" fill="{ink(n)}" stroke="{PAPER}" stroke-width="3.200" paint-order="stroke" stroke-linejoin="round">{esc(clip(n.name, size, max(24, min(300, R_DOT - 10 - r0))))}</text>')
    for k in n.children: names(k)
for g in groups: names(g)

# ---------- 叶：文件名、类型点、日期环、体量柱、缩略图 ----------
mt = [f['m'] for f in FILES]; t_new = max(mt); t_old = t_new - 30 * 86400
archived = lambda lf: '归档' in lf.f['p']
th_cache = {}


def thumb(f):
    if not f.get('t'): return None
    try:
        im = Image.open(f'{SITE}/cache/t/{f["t"]}').convert('RGBA')
        s = min(im.size); im = im.crop(((im.width - s) // 2, 0 if im.height > im.width * 1.5 else (im.height - s) // 2, (im.width - s) // 2 + s, (0 if im.height > im.width * 1.5 else (im.height - s) // 2) + s))
        bg = Image.new('RGBA', im.size, (76, 91, 56, 255) if f.get('d') else ((198, 208, 176, 255) if DARK else (244, 246, 236, 255))); bg.alpha_composite(im)   # 深色版里浅底压暗一档，免得一圈白块太跳
        b = io.BytesIO(); bg.convert('RGB').resize((64, 64), Image.LANCZOS).save(b, 'JPEG', quality=78)
        return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
    except Exception:
        return None

FS = 9.6
for lf in leaves:
    f, a = lf.f, lf.a
    name = clip(lf.name, FS, LAB_MAX)
    right = a < 180
    x, y = P(a, R_LAB)
    rot = a - 90 if right else a + 90
    op = 0.42 if archived(lf) else 0.95
    A(f'<text transform="translate({x:.1f},{y:.1f}) rotate({rot:.2f})" text-anchor="{"start" if right else "end"}" dy="3.3" font-size="{FS}" font-weight="500" fill="{ink(lf)}" opacity="{op}">{esc(name)}</text>')
    x, y = P(a, R_DOT)
    A(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.3" fill="{KIND.get(f["k"], KIND["other"])}"/>')
    # 文件名末端到数据环的一条点线
    r_end = R_LAB + tw(name, FS) + 8
    if r_end < R_DATE0 - 14:
        A(f'<path d="M{pt(a, r_end)}L{pt(a, R_DATE0 - 5)}" stroke="{INK3}" stroke-width=".5" stroke-dasharray="1 3.2" opacity=".55"/>')
    t = max(0.0, min(1.0, (f['m'] - t_old) / (t_new - t_old)))
    dc = mix('#e2ecc6', '#3d5200', t ** 1.6) if not DARK else mix('#26331a', '#c9e77a', t ** 1.6)
    A(f'<path d="{sector(a - pitch * .42, a + pitch * .42, R_DATE0, R_DATE1)}" fill="{dc}"/>')
    bl = BAR_MAX * max(0.02, min(1.0, (math.log10(max(f['s'], 300)) - 2.5) / (8.6 - 2.5)))
    A(f'<path d="{sector(a - pitch * .34, a + pitch * .34, R_BAR0, R_BAR0 + bl)}" fill="{col(lf)}" opacity="{.5 if archived(lf) else .92}"/>')
    x, y = P(a, R_TH0 + TH / 2 + (TH + 3) * (leaves.index(lf) % 2))
    uri = thumb(f)
    tf = f'transform="translate({x:.1f},{y:.1f}) rotate({a:.2f}) translate({-TH / 2},{-TH / 2})"'
    kc = KIND.get(f['k'], KIND['other'])
    if uri:
        A(f'<image href="{uri}" width="{TH}" height="{TH}" {tf} preserveAspectRatio="none"/>')
    elif f['k'] == 'vector' and f['s'] < 600_000:
        A(f'<g {tf}><rect width="{TH}" height="{TH}" rx="2" fill="{"#4c5b38" if f.get("d") else ("#c6d0b0" if DARK else "#f4f6ec")}"/><image href="file://{urllib.parse.quote(LIB + "/" + f["p"])}" x="3" y="3" width="{TH - 6}" height="{TH - 6}"/></g>')
    else:
        ext = lf.name.rsplit('.', 1)[-1].upper()[:4] if '.' in lf.name else '·'
        A(f'<g {tf}><rect width="{TH}" height="{TH}" rx="2" fill="{kc}" fill-opacity=".13" stroke="{kc}" stroke-width=".9" stroke-opacity=".75"/><text x="{TH / 2}" y="{TH / 2 + 2.600}" text-anchor="middle" font-family="WK" font-size="7.200" fill="{kc}">{esc(ext)}</text></g>')
for i, lf in enumerate(leaves):                           # 序号刻度，像基因组图外圈的坐标
    if i % 10 == 0:
        A(f'<path d="M{pt(lf.a0, R_IDX)}L{pt(lf.a0, R_IDX + (13 if i % 50 == 0 else 7))}" stroke="{INK2}" stroke-width="{1.6 if i % 50 == 0 else 1}"/>')
    if i % 50 == 0 and i:
        x, y = P(lf.a0, R_IDX + 24); rot = lf.a0 if not 90 < lf.a0 < 270 else lf.a0 + 180
        A(f'<text transform="translate({x:.1f},{y:.1f}) rotate({rot:.2f})" text-anchor="middle" dy="5" font-family="WK" font-size="14" fill="{INK3}">{i}</text>')
A(f'<path d="{arc(TOPGAP / 2, 360 - TOPGAP / 2, R_IDX)}" fill="none" stroke="{INK2}" stroke-width="1"/>')
for r in (R_BAR0, R_BAR0 + BAR_MAX * (3 - 2.5) / 6.1, R_BAR0 + BAR_MAX * (6 - 2.5) / 6.1, R_BAR0 + BAR_MAX * (8 - 2.5) / 6.1):
    A(f'<path d="{arc(TOPGAP / 2 - 1.2, 360 - TOPGAP / 2 + 1.2, r)}" fill="none" stroke="{LINE}" stroke-width="1"/>')

# ---------- 弧上的字 ----------
defs, aid = [], [0]


def arc_text(a0, a1, r, text, size, fill, weight=500, family='PH', spacing=0, opacity=1, extra=''):
    """沿圆弧排一行字，居中；下半圈自动反过来写，免得倒着。"""
    mid = (a0 + a1) / 2; aid[0] += 1; i = f'a{aid[0]}'
    if 90 < mid % 360 < 270:
        rr = r + size * 0.74
        big = 1 if a1 - a0 > 180 else 0
        defs.append(f'<path id="{i}" d="M{pt(a1, rr)}A{rr:.1f},{rr:.1f} 0 {big},0 {pt(a0, rr)}"/>')
    else:
        defs.append(f'<path id="{i}" d="{arc(a0, a1, r)}"/>')
    A(f'<text font-size="{size}" fill="{fill}" font-weight="{weight}" font-family="{family}" letter-spacing="{spacing}" opacity="{opacity}" {extra}><textPath href="#{i}" startOffset="50%" text-anchor="middle">{text}</textPath></text>')


# 第二层（每一件 / 每一组）：一段弧加名字
for g in groups:
    for k in g.children:
        if k.f: continue
        A(f'<path d="{arc(k.a0 + pitch * .18, k.a1 - pitch * .18, R_ITEM)}" fill="none" stroke="{col(k)}" stroke-width="4.5" stroke-linecap="round"/>')
        span = math.radians(k.a1 - k.a0) * (R_ITEM + 14)
        size = 17
        while size > 9 and tw(k.name, size) > span - 6: size -= 0.5
        if tw(k.name, size) <= span - 4:
            arc_text(k.a0 - 3, k.a1 + 3, R_ITEM + 13, esc(k.name), size, ink(k), 600)

# 第一层：大类
ZH_COUNT = lambda g: sum(1 for k in g.children if not k.f)
for ci, g in enumerate(groups):
    m = re.match(r'^(\d+)\s*(.+)$', g.name); num, lab = (m.group(1), m.group(2)) if m else ('', g.name)
    A(f'<path d="{arc(g.a0 + pitch * .1, g.a1 - pitch * .1, R_CAT)}" fill="none" stroke="{CATS[ci]}" stroke-width="9" stroke-linecap="round"/>')
    for e in (g.a0 + pitch * .1, g.a1 - pitch * .1):
        A(f'<path d="M{pt(e, R_CAT - 16)}L{pt(e, R_CAT + 16)}" stroke="{CATS[ci]}" stroke-width="2.4"/>')
    span = math.radians(g.a1 - g.a0) * (R_CAT + 60)
    big = 150 if span > 520 else 110
    t1 = f'<tspan font-family="FY" font-weight="250" font-size="{big}" fill="{CATS[ci]}">{num}</tspan><tspan dx="{big * .16:.0f}" font-family="FY" font-weight="700" font-size="{big * .38:.0f}" fill="{CATI[ci]}" letter-spacing="{big * .02:.1f}">{esc(lab)}</tspan>'
    arc_text(g.a0 - 6, g.a1 + 6, R_CAT + 34, t1, big, CATI[ci], 400, 'FY')
    if span > 420:
        cnt = f'{g.leaves} 个文件 · {ZH_COUNT(g)} 个文件夹'
        arc_text(g.a0, g.a1, R_CAT + 34 + big * .86, esc(cnt), 22, INK2, 500, 'PH', 3, .9)

# 顶上的缺口：各圈是什么
gx = lambda r: P(0, r)
for r, zh, en in ((R_IN + 60, '层级', 'DEPTH'), (R_LAB + 150, '文件名', 'NAME'), (R_DATE0 + 7, '日期', 'DATE'), (R_BAR0 + 80, '体量', 'SIZE'), (R_ITEM + 6, '件', 'ITEM'), (R_TH0 + TH, '样貌', 'LOOK')):
    x, y = gx(r)
    A(f'<text transform="translate({x - 9:.1f},{y:.1f}) rotate(-90)" text-anchor="middle" font-size="15" font-weight="600" fill="{INK2}" font-family="PH" letter-spacing="2">{zh}</text>')
    A(f'<text transform="translate({x + 15:.1f},{y:.1f}) rotate(-90)" text-anchor="middle" font-size="10.500" fill="{INK3}" font-family="WK" letter-spacing="2.4">{en}</text>')
A(f'<path d="M{pt(0, R_C + 30)}L{pt(0, R_CAT + 20)}" stroke="{LINE}" stroke-width="1.2"/>')

# ---------- 中心 ----------
A(f'<circle cx="{CX}" cy="{CY}" r="{R_C + 24}" fill="{PAPER}" stroke="{GREEN}" stroke-width="2"/>')
for lf in leaves:
    A(f'<path d="M{pt(lf.a, R_C + 8)}L{pt(lf.a, R_C + (20 if lf.f["k"] in ("image", "vector") else 14))}" stroke="{col(lf)}" stroke-width="1"/>')
A(f'<circle cx="{CX}" cy="{CY}" r="{R_C}" fill="{PAPER2}" stroke="{LINE}" stroke-width="1.5"/>')
# 根节点只放文字：这棵树的根就是素材库这个文件夹
A(f'<text x="{CX}" y="{CY - 62}" text-anchor="middle" font-family="WK" font-size="15" fill="{INK3}" letter-spacing="7">ROOT</text>')
A(f'<text x="{CX}" y="{CY + 36}" text-anchor="middle" font-family="FY" font-weight="250" font-size="128" fill="{GREEN}" letter-spacing="2">2026</text>')
A(f'<text x="{CX}" y="{CY + 84}" text-anchor="middle" font-family="PH" font-weight="600" font-size="26" fill="{INK}" letter-spacing="5">生日会平面美术素材</text>')
A(f'<path d="M{CX - 150},{CY + 112}H{CX + 150}" stroke="{LINE}" stroke-width="1.5"/>')
A(f'<text x="{CX}" y="{CY + 146}" text-anchor="middle" font-family="WK" font-size="15" fill="{INK3}" letter-spacing="5">{N} FILES · {len(groups)} BRANCHES</text>')

# ---------- 左上：标题 ----------
TX, TY = 300, 330
A(f'<text x="{TX}" y="{TY + 60}" font-family="WK" font-size="26" fill="{INK2}" letter-spacing="9">FIG. 1 ── THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026</text>')
A(f'<text x="{TX - 10}" y="{TY + 330}" font-family="FY" font-weight="700" font-size="270" fill="url(#ttl)" letter-spacing="10">素材谱系</text>')
A(f'<text x="{TX}" y="{TY + 420}" font-family="PH" font-weight="500" font-size="40" fill="{INK}" letter-spacing="3">「旅叶知微」平面美术素材库的树</text>')
A(f'<path d="{leaf4}" transform="translate({TX + 16},{TY + 492}) scale(16)" fill="{GREEN}"/><path d="M{TX + 44},{TY + 492}H{TX + 560}" stroke="{GREEN}" stroke-width="2"/>')
A(f'<text x="{TX}" y="{TY + 560}" font-family="PH" font-size="24" fill="{INK2}" letter-spacing="1.5"><tspan x="{TX}">每一条枝是一个文件夹，每一片叶是一个文件。</tspan><tspan x="{TX}" dy="40">从中心往外读：层级、名字、日期、体量、样貌。</tspan></text>')

# ---------- 右上：几个数 ----------
total = sum(f['s'] for f in FILES)
ndirs = 0


def cnt(n):
    global ndirs
    for k in n.children:
        if not k.f: ndirs += 1; cnt(k)
cnt(root)
stats = [(str(N), '文件', 'FILES'), (str(ndirs), '文件夹', 'FOLDERS'), (f'{total / 1e9:.1f}', '体量 GB', 'TOTAL SIZE'), (str(max(lf.depth for lf in leaves)), '最深层级', 'MAX DEPTH')]
SX = W - 300
for i, (v, zh, en) in enumerate(stats):
    y = 390 + i * 190
    A(f'<text x="{SX}" y="{y + 120}" text-anchor="end" font-family="FY" font-weight="250" font-size="170" fill="{GREEN}" letter-spacing="-2">{v}</text>')
    A(f'<text x="{SX - tw(v, 170, .6) - 40}" y="{y + 70}" text-anchor="end" font-family="PH" font-weight="600" font-size="28" fill="{INK}" letter-spacing="3">{zh}</text>')
    A(f'<text x="{SX - tw(v, 170, .6) - 40}" y="{y + 108}" text-anchor="end" font-family="WK" font-size="18" fill="{INK3}" letter-spacing="5">{en}</text>')
A(f'<text x="{SX}" y="330" text-anchor="end" font-family="WK" font-size="26" fill="{INK2}" letter-spacing="9">{time.strftime("%Y.%m.%d", time.localtime(t_new))} ── SMR → ERT</text>')

# ---------- 左下：注记 ----------
big = max(leaves, key=lambda l: l.f['s']); new = max(leaves, key=lambda l: l.f['m']); deep = max(leaves, key=lambda l: l.depth)
longn = max(leaves, key=lambda l: tw(l.name, 1)); old = min(leaves, key=lambda l: l.f['m'])
marks = [(big, '最大', f'{big.f["s"] / 1e6:.0f} MB'), (new, '最新', time.strftime('%m-%d %H:%M', time.localtime(new.f['m']))),
         (old, '最早', time.strftime('%Y-%m-%d', time.localtime(old.f['m']))), (deep, '最深', f'第 {deep.depth} 层'), (longn, '名字最长', f'{len(longn.name)} 个字符')]
NX, NY = 300, CY + 1990
A(f'<text x="{NX}" y="{NY}" font-family="PH" font-weight="700" font-size="30" fill="{INK}" letter-spacing="6">注记</text><text x="{NX + 100}" y="{NY}" font-family="WK" font-size="19" fill="{INK3}" letter-spacing="6">NOTES</text>')
for i, (lf, zh, val) in enumerate(marks):
    y = NY + 70 + i * 104
    A(f'<circle cx="{NX + 20}" cy="{y - 8}" r="19" fill="none" stroke="{GOLD}" stroke-width="2.2"/><text x="{NX + 20}" y="{y}" text-anchor="middle" font-family="FY" font-weight="600" font-size="23" fill="{GOLD}">{i + 1}</text>')
    A(f'<text x="{NX + 62}" y="{y}" font-family="PH" font-weight="600" font-size="25" fill="{INK}">{zh}<tspan dx="16" font-family="WK" font-weight="400" font-size="21" fill="{INK2}">{esc(val)}</tspan></text>')
    A(f'<text x="{NX + 62}" y="{y + 34}" font-family="PH" font-size="18.500" fill="{INK2}">{esc(clip(lf.name, 18.5, 640))}</text>')
    x, yy = P(lf.a, R_BAR0 + BAR_MAX + 9)
    A(f'<circle cx="{x:.1f}" cy="{yy:.1f}" r="10" fill="{PAPER}" stroke="{GOLD}" stroke-width="2"/><text x="{x:.1f}" y="{yy + 4.300:.1f}" text-anchor="middle" font-family="FY" font-weight="600" font-size="12.500" fill="{GOLD}">{i + 1}</text>')
    A(f'<path d="M{pt(lf.a, R_LEAF + 6)}L{pt(lf.a, R_BAR0 + BAR_MAX - 2)}" stroke="{GOLD}" stroke-width="1.1" opacity=".8"/>')

# ---------- 右下：怎么读 ----------
LX, LY = W - 1130, CY + 1990
A(f'<text x="{LX}" y="{LY}" font-family="PH" font-weight="700" font-size="30" fill="{INK}" letter-spacing="6">图例</text><text x="{LX + 100}" y="{LY}" font-family="WK" font-size="19" fill="{INK3}" letter-spacing="6">LEGEND</text>')
y = LY + 62
for k in ('image', 'vector', 'source', 'font', 'doc', 'code'):
    n = sum(1 for f in FILES if f['k'] == k)
    A(f'<circle cx="{LX + 12}" cy="{y - 8}" r="9" fill="{KIND[k]}"/><text x="{LX + 40}" y="{y}" font-family="PH" font-weight="500" font-size="23" fill="{INK}">{KIND_ZH[k]}<tspan dx="14" font-family="WK" font-size="20" fill="{INK3}">{n}</tspan></text>')
    y += 44
x2 = LX + 330; y = LY + 62
A(f'<text x="{x2}" y="{y}" font-family="PH" font-weight="500" font-size="23" fill="{INK}">日期环：近三十天，越近越深</text>')
for i in range(30):
    A(f'<rect x="{x2 + i * 16}" y="{y + 18}" width="13" height="18" fill="{mix("#e2ecc6", "#3d5200", (i / 29) ** 1.6) if not DARK else mix("#26331a", "#c9e77a", (i / 29) ** 1.6)}"/>')
y += 96
A(f'<text x="{x2}" y="{y}" font-family="PH" font-weight="500" font-size="23" fill="{INK}">体量柱：对数刻度</text>')
for i, (lab_, v) in enumerate((('1 KB', 3), ('1 MB', 6), ('100 MB', 8))):
    bl = BAR_MAX * (v - 2.5) / 6.1
    A(f'<rect x="{x2 + i * 150}" y="{y + 20}" width="{bl:.0f}" height="10" fill="{GREEN}"/><text x="{x2 + i * 150}" y="{y + 56}" font-family="WK" font-size="18" fill="{INK3}">{lab_}</text>')
y += 104
A(f'<text x="{x2}" y="{y}" font-family="PH" font-weight="500" font-size="23" fill="{INK}">枝的粗细：下面有多少文件</text>')
for i, n_ in enumerate((1, 8, 40, 200)):
    A(f'<path d="M{x2 + i * 150},{y + 34}h{90}" stroke="{GREEN}" stroke-width="{min(15, 0.7 + 1.2 * n_ ** .5):.1f}" stroke-linecap="round"/><text x="{x2 + i * 150}" y="{y + 70}" font-family="WK" font-size="18" fill="{INK3}">{n_}</text>')
y += 118
A(f'<path d="M{x2},{y - 8}c40,-34 80,-34 120,0" fill="none" stroke="{GOLD}" stroke-width="1.2" opacity=".7"/><text x="{x2 + 140}" y="{y}" font-family="PH" font-weight="500" font-size="23" fill="{INK}">同名的文件<tspan dx="12" font-family="WK" font-size="20" fill="{INK3}">{len(kin)}</tspan></text>')
y += 46
A(f'<path d="M{x2},{y - 8}c40,-34 80,-34 120,0" fill="none" stroke="{GOLD}" stroke-width="3" stroke-linecap="round"/><text x="{x2 + 140}" y="{y}" font-family="PH" font-weight="500" font-size="23" fill="{INK}">内容完全相同<tspan dx="12" font-family="WK" font-size="20" fill="{INK3}">{len(twins)}</tspan></text>')
y += 50
A(f'<text x="{x2}" y="{y}" font-family="PH" font-size="21" fill="{INK2}">淡色的名字在「归档」里。</text>')

# ---------- 下面：展开图 ----------
BX, BW, BY = 400, 5200, CY + R_OUT + 250
A(f'<path d="{leaf4}" transform="translate({BX + 14},{BY - 70}) scale(15)" fill="{GREEN}"/>')
A(f'<text x="{BX + 46}" y="{BY - 60}" font-family="PH" font-weight="700" font-size="30" fill="{INK}" letter-spacing="6">展开</text><text x="{BX + 150}" y="{BY - 60}" font-family="WK" font-size="19" fill="{INK3}" letter-spacing="6">FIG. 2 ── UNROLLED ── 同一棵树，从左到右摊平；柱高是体量</text>')
A(f'<path d="M{BX + 1150},{BY - 68}H{BX + BW}" stroke="{LINE}" stroke-width="1.5"/>')
lx = lambda i: BX + (i + .5) / N * BW
idx = {id(lf): i for i, lf in enumerate(leaves)}
rows = [(0, 30), (34, 22), (60, 17), (81, 13), (98, 10)]


def span(n):
    ls = []
    def go(m):
        if m.f: ls.append(idx[id(m)])
        else:
            for k in m.children: go(k)
    go(n); return min(ls), max(ls)


def ice(n, d):
    if n.f or d >= len(rows): return
    i0, i1 = span(n); y0, hh = rows[d]
    x0, x1 = BX + i0 / N * BW + .8, BX + (i1 + 1) / N * BW - .8
    A(f'<rect x="{x0:.1f}" y="{BY + y0}" width="{max(1.2, x1 - x0):.1f}" height="{hh}" rx="{min(4, hh / 3):.1f}" fill="{col(n)}" opacity="{1 - d * .15:.2f}"/>')
    if d <= 1:
        size = 19 if d == 0 else 12.5
        label = n.name if d else re.sub(r'^(\d+)', r'\1 ', n.name)
        if tw(label, size) < x1 - x0 - 8:
            A(f'<text x="{x0 + 7:.1f}" y="{BY + y0 + hh * .5 + size * .36:.1f}" font-family="PH" font-weight="600" font-size="{size}" fill="{PAPER}">{esc(label)}</text>')
    for k in n.children: ice(k, d + 1)
for g in groups: ice(g, 0)
base = BY + 118 + 150
for i, lf in enumerate(leaves):
    f = lf.f
    hgt = 150 * max(0.03, min(1.0, (math.log10(max(f['s'], 300)) - 2.5) / 6.1))
    A(f'<rect x="{lx(i) - 2.1:.1f}" y="{base - hgt:.1f}" width="4.2" height="{hgt:.1f}" fill="{KIND.get(f["k"], KIND["other"])}" opacity="{.45 if archived(lf) else 1}"/>')
A(f'<path d="M{BX},{base + 6}H{BX + BW}" stroke="{INK2}" stroke-width="1.5"/>')
for v, lab_ in ((3, '1 KB'), (6, '1 MB'), (8, '100 MB')):
    yy = base - 150 * (v - 2.5) / 6.1
    A(f'<path d="M{BX - 14},{yy:.1f}H{BX + BW}" stroke="{LINE}" stroke-width="1" stroke-dasharray="2 8"/><text x="{BX - 24}" y="{yy + 6:.1f}" text-anchor="end" font-family="WK" font-size="17" fill="{INK3}">{lab_}</text>')

# ---------- 三张小图 ----------
PY = BY + 560
def head(x, zh, en):
    A(f'<text x="{x}" y="{PY}" font-family="PH" font-weight="700" font-size="30" fill="{INK}" letter-spacing="6">{zh}</text><text x="{x + 34 * len(zh) + 26}" y="{PY}" font-family="WK" font-size="19" fill="{INK3}" letter-spacing="6">{en}</text>')

# a. 格式：一个文件一粒点
head(400, '格式', 'FIG. 3 ── FORMATS ── 一粒是一个文件')
exts = collections.Counter(f['p'].rsplit('.', 1)[-1].lower() if '.' in f['p'].split('/')[-1] else '—' for f in FILES)
kind_of = {}
for f in FILES: kind_of.setdefault(f['p'].rsplit('.', 1)[-1].lower() if '.' in f['p'].split('/')[-1] else '—', f['k'])
x, y0, i, cols_, step = 400, PY + 50, 0, 20, 17
gx_ = 400; row_ = 0
for ext, n in exts.most_common():
    if n < 5: continue
    wcols = math.ceil(n / cols_)
    for j in range(n):
        A(f'<circle cx="{gx_ + (j // cols_) * step + 7}" cy="{y0 + (j % cols_) * step + 7}" r="5.600" fill="{KIND.get(kind_of[ext], KIND["other"])}"/>')
    yl = y0 + cols_ * step + 34 + row_ * 62
    A(f'<text x="{gx_}" y="{yl}" font-family="FY" font-weight="600" font-size="24" fill="{INK}">{esc(ext.upper())}</text><text x="{gx_}" y="{yl + 28}" font-family="WK" font-size="19" fill="{INK3}">{n}</text>')
    gx_ += max(wcols * step, 66) + 26
rest = sum(n for e, n in exts.items() if n < 5)
A(f'<text x="{gx_}" y="{y0 + cols_ * step + 34}" font-family="FY" font-weight="600" font-size="24" fill="{INK2}">其他</text><text x="{gx_ + 60}" y="{y0 + cols_ * step + 34}" font-family="WK" font-size="19" fill="{INK3}">{rest}</text>')
for j in range(rest):
    A(f'<circle cx="{gx_ + (j // cols_) * step + 7}" cy="{y0 + (j % cols_) * step + 7}" r="5.600" fill="none" stroke="{INK3}" stroke-width="1.4"/>')

# b. 体量分布
X2 = 2560
head(X2, '体量', 'FIG. 4 ── SIZE ── 文件大小的分布，对数刻度')
bins = [0] * 36
for f in FILES:
    v = (math.log10(max(f['s'], 300)) - 2.5) / 6.1
    bins[min(35, max(0, int(v * 36)))] += 1
bw_, bh_ = 1300 / 36, 300
for i, n in enumerate(bins):
    hh = bh_ * n / max(bins)
    A(f'<rect x="{X2 + i * bw_ + 2:.1f}" y="{PY + 60 + bh_ - hh:.1f}" width="{bw_ - 4:.1f}" height="{hh:.1f}" rx="3" fill="{mix("#b5d268", "#3d5200", i / 35) if not DARK else mix("#3c5214", "#d6ee8a", i / 35)}"/>')
A(f'<path d="M{X2},{PY + 66 + bh_}h1300" stroke="{INK2}" stroke-width="1.5"/>')
for v, lab_ in ((3, '1 KB'), (4, '10 KB'), (5, '100 KB'), (6, '1 MB'), (7, '10 MB'), (8, '100 MB')):
    xx = X2 + 1300 * (v - 2.5) / 6.1
    A(f'<path d="M{xx:.1f},{PY + 66 + bh_}v10" stroke="{INK2}" stroke-width="1.5"/><text x="{xx:.1f}" y="{PY + 104 + bh_}" text-anchor="middle" font-family="WK" font-size="18" fill="{INK3}">{lab_}</text>')

# c. 时间
X3 = 4120
head(X3, '时间', 'FIG. 5 ── TIME ── 近三十天每天改过多少文件')
days = collections.Counter(int((t_new - f['m']) // 86400) for f in FILES)
older = sum(n for d_, n in days.items() if d_ >= 30)
mx = max(days[d_] for d_ in range(30))
dw = 1400 / 31
for d_ in range(30):
    n = days.get(29 - d_, 0); hh = bh_ * (n / mx) ** .5
    A(f'<rect x="{X3 + dw + d_ * dw + 3:.1f}" y="{PY + 60 + bh_ - hh:.1f}" width="{dw - 6:.1f}" height="{max(hh, 2):.1f}" rx="3" fill="{mix("#e2ecc6", "#3d5200", (d_ / 29) ** 1.6) if not DARK else mix("#26331a", "#c9e77a", (d_ / 29) ** 1.6)}"/>')
    if n and (n == mx or d_ % 7 == 1):
        A(f'<text x="{X3 + dw + d_ * dw + dw / 2:.1f}" y="{PY + 50 + bh_ - hh:.1f}" text-anchor="middle" font-family="WK" font-size="17" fill="{INK2}">{n}</text>')
    if d_ % 7 == 1 or d_ == 29:
        A(f'<text x="{X3 + dw + d_ * dw + dw / 2:.1f}" y="{PY + 104 + bh_}" text-anchor="middle" font-family="WK" font-size="18" fill="{INK3}">{time.strftime("%m-%d", time.localtime(t_new - (29 - d_) * 86400))}</text>')
hh = bh_ * min(1, (older / mx) ** .5)
A(f'<rect x="{X3 + 3}" y="{PY + 60 + bh_ - hh:.1f}" width="{dw - 6:.1f}" height="{hh:.1f}" rx="3" fill="none" stroke="{INK3}" stroke-width="1.5"/><text x="{X3 + dw / 2:.1f}" y="{PY + 104 + bh_}" text-anchor="middle" font-family="PH" font-size="17" fill="{INK3}">更早</text><text x="{X3 + dw / 2:.1f}" y="{PY + 50 + bh_ - hh:.1f}" text-anchor="middle" font-family="WK" font-size="17" fill="{INK2}">{older}</text>')
A(f'<path d="M{X3},{PY + 66 + bh_}h1400" stroke="{INK2}" stroke-width="1.5"/>')

# ---------- 页脚：机读码和条码 ----------
FY_ = H - 150
mrz = f'P<SMR<<NAHIDA<<BIRTHDAY<FESTIVAL<2026<<ASSET<TREE<<{N:04d}<FILES<<{ndirs:04d}<FOLDERS<<{time.strftime("%y%m%d", time.localtime(t_new))}<<SMR<ERT<<'
mrz = (mrz + '<' * 120)[:112]
A(f'<path d="M{BX},{FY_ - 60}H{BX + BW}" stroke="{LINE}" stroke-width="1.5"/>')
A(f'<text x="{BX}" y="{FY_ + 10}" font-family="WK" font-size="30" fill="{INK2}" letter-spacing="6.5">{esc(mrz)}</text>')
bx = BX + BW - 620
for i, f in enumerate(FILES[:150]):
    wbar = 1 + (f['s'] % 4)
    A(f'<rect x="{bx:.1f}" y="{FY_ + 40}" width="{wbar}" height="52" fill="{INK}"/>'); bx += wbar + 1 + (f['m'] % 3)
    if bx > BX + BW: break
A(f'<text x="{BX}" y="{FY_ + 78}" font-family="PH" font-size="22" fill="{INK2}" letter-spacing="2">「旅叶知微」2026 第四届纳西妲生日会 · 平面美术素材库 · 目录取自 {lib["built"]} · 条码的粗细来自文件的大小</text>')

for cx_, cy_, sx_, sy_ in ((150, 150, 1, 1), (W - 150, 150, -1, 1), (150, H - 150, 1, -1), (W - 150, H - 150, -1, -1)):
    A(f'<path d="M{cx_ - sx_ * 70},{cy_}h{sx_ * 50}M{cx_},{cy_ - sy_ * 70}v{sy_ * 50}" stroke="{INK2}" stroke-width="2"/><circle cx="{cx_}" cy="{cy_}" r="9" fill="none" stroke="{INK2}" stroke-width="1.5"/>')
for i, c in enumerate(('#ffffff', '#f7fce8', '#e2ecc6', '#84b403', '#4a6301')):
    A(f'<rect x="{BX + BW - 620 - 260 + i * 44}" y="{FY_ + 48}" width="34" height="34" rx="6" fill="{c}" stroke="{LINE}" stroke-width="1.5"/>')

# ---------- 写出 ----------
font = lambda fam, path, w: f'@font-face{{font-family:"{fam}";src:url("file://{LIB}/01品牌基础/字体/免费商用/{path}");font-weight:{w};}}'
css = '\n'.join([
    font('FY', '阿里妈妈方圆体/AlimamaFangYuanTiVF-Thin.ttf', '200 700'),
    font('PH', '阿里巴巴普惠体/AlibabaPuHuiTi-3-55-Regular.ttf', '400'),
    font('PH', '阿里巴巴普惠体/AlibabaPuHuiTi-3-65-Medium.ttf', '500'),
    font('PH', '阿里巴巴普惠体/AlibabaPuHuiTi-3-75-SemiBold.ttf', '600'),
    font('PH', '阿里巴巴普惠体/AlibabaPuHuiTi-3-85-Bold.ttf', '700'),
    font('WK', '霞鹜文楷/LXGWWenKaiMono-Regular.ttf', '400'),
])
flood = '#3d5200' if not DARK else '#d6ee8a'
svg_defs = f'''<defs>
<radialGradient id="vig" cx="50%" cy="41%" r="75%"><stop offset="0" stop-color="{PAPER}" stop-opacity="0"/><stop offset="1" stop-color="{PAPER2}"/></radialGradient>
<pattern id="grid" width="100" height="100" patternUnits="userSpaceOnUse"><path d="M50,46v8M46,50h8" stroke="{INK3}" stroke-width="1" opacity=".28"/></pattern>
<linearGradient id="ttl" x1="0" x2="1"><stop offset="0" stop-color="{'#5e8f04' if not DARK else '#86b410'}"/><stop offset=".55" stop-color="{GREEN}"/><stop offset="1" stop-color="{'#a9d23b' if not DARK else '#d6ee8a'}"/></linearGradient>
<filter id="ink" color-interpolation-filters="sRGB"><feFlood flood-color="{flood}"/><feComposite in2="SourceAlpha" operator="in"/></filter>
{''.join(defs)}
</defs>'''
name = '素材谱系图' + ('（深色）' if DARK else '')
html = f'<!doctype html><html><head><meta charset="utf-8"><style>{css}\nhtml,body{{margin:0;background:{PAPER}}}svg{{display:block}}text{{font-family:PH,"PingFang SC",sans-serif}}</style></head><body><svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{svg_defs}{"".join(out)}</svg><script>/* 分块出图用：地址后面加 #x,y,w,h 只显示那一块 */var t=location.hash.slice(1).split(",").map(Number);if(t.length===4){{var v=document.querySelector("svg");v.setAttribute("viewBox",t.join(" "));v.setAttribute("width",t[2]);v.setAttribute("height",t[3]);}}</script></body></html>'
open(f'{HERE}/{name}.html', 'w', encoding='utf-8').write(html)
print(name, len(html) // 1024, 'KB;', N, 'leaves;', len(links), 'links; pitch', round(pitch, 4))
