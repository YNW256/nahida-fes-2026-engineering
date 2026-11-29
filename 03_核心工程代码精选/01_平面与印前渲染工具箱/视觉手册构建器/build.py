"""「旅叶知微」视觉手册（整本）。

    python3 build.py

写出 输出/视觉手册.html，用本机 Chrome 无头打印成 输出/旅叶知微视觉手册.pdf（16:9，文字是矢量），再把每页出一张 PNG 方便检查。

图都取自素材库（只读），经素材浏览网站已经做好的预览图和成品图（00素材浏览/cache）缩到页面上要用的大小，存在 素材/ 里。
页面上不用滤镜：成品的影子是缩图时一起画进去的，很淡。各件的用色是从成品图上数出来的，不是手填的。
"""
import os, re, sys, json, math, time, hashlib, subprocess, urllib.parse
import numpy as np
from PIL import Image, ImageFilter, ImageChops
Image.MAX_IMAGE_PIXELS = None

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = '<美术素材库>'
SITE = LIB + '/00素材浏览'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
A = HERE + '/素材/'
os.makedirs(A, exist_ok=True)
u = lambda p: 'file://' + urllib.parse.quote(p)
CAT = json.loads(open(SITE + '/data/library.js', encoding='utf-8').read()[len('window.LIBRARY = '):-2])
F = {f['p']: f for f in CAT['files']}
FONT = LIB + '/01品牌基础/字体/'
BG = (251, 252, 247)
GREEN, LIGHT, CREAM, DEEP = (132, 180, 3), (226, 236, 198), (247, 252, 232), (74, 99, 1)
BRAND = [('主绿', '#84b403'), ('浅绿', '#e2ecc6'), ('奶白', '#f7fce8'), ('深绿', '#4a6301')]
KNOWN = BRAND + [('', '#539108'), ('', '#b5d268')]      # 后两个没有名字：总负责人那一档绿、渐变里的嫩绿
PANEL = (240, 244, 227)      # 格子和展台的底色，比页面深一点（这个值存成 JPEG 再读出来不会变）
P1, P2, P3, P4, P5, P6 = '01品牌基础/', '02插画/', '03平面素材/', '04宣发图/', '05印制品/', '06界面设计/'

# ---------- 取图 ----------
def raster(rel, show=False):
    """这张图在本机上最合适的一份位图：成品图 > 网站的中等预览 > 缩略图 > 原图。"""
    f = F[rel]
    if show and f.get('sh'): return SITE + '/cache/s/' + f['sh']
    if f.get('v'): return SITE + '/cache/p/' + f['v']
    if f['k'] in ('source', 'doc') and f.get('t'): return SITE + '/cache/t/' + f['t']
    return LIB + '/' + rel

_size = {}
def size(path):
    if path not in _size:
        if path.endswith('.svg'):
            head = open(path, encoding='utf-8', errors='ignore').read(4000)
            m = re.search(r'viewBox\s*=\s*["\']\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([-\d.]+)[\s,]+([-\d.]+)', head)
            _size[path] = (float(m.group(1)), float(m.group(2))) if m else (1, 1)
        else:
            with Image.open(path) as im: _size[path] = im.size
    return _size[path]

_trim = {}
def trim(path):
    """带透明边的图：只取有东西的那一块（按比例的裁切框）。没有透明边就返回 None。"""
    if path not in _trim:
        box = None
        if not path.endswith('.svg'):
            with Image.open(path) as im:
                if im.mode in ('RGBA', 'LA', 'P'):
                    a = im.convert('RGBA').getchannel('A'); bb = a.point(lambda v: 255 if v > 8 else 0).getbbox()
                    if bb and (bb[2] - bb[0]) * (bb[3] - bb[1]) < im.width * im.height * .97:
                        box = (bb[0] / im.width, bb[1] / im.height, bb[2] / im.width, bb[3] / im.height)
        _trim[path] = box
    return _trim[path]

def ar(path, crop=None):
    w, h = size(path)
    if crop: w, h = w * (crop[2] - crop[0]), h * (crop[3] - crop[1])
    return w / h

def _key(*a): return hashlib.sha1(repr(a).encode()).hexdigest()[:16]
KEEP = set()
def keep(p): KEEP.add(os.path.basename(p)); return p

def solid(c):
    """一小块纯色图。页面、展台、格子的底都用它来铺，而不是直接写颜色：
    PDF 里色块和图片各走各的取整，有的阅读器会差出一级，图的四周就露出一圈淡淡的方框；底也用图来铺就一定对得上。"""
    dst = A + '底_%02x%02x%02x.png' % tuple(c)
    if not os.path.exists(dst): Image.new('RGB', (16, 16), tuple(c)).save(dst)
    return 'rgb(%d,%d,%d) url(%s) 0 0/100%% 100%% no-repeat' % (tuple(c) + (u(dst),))

def prep(path, dw, dh, shadow=False, bg=BG, crop=None, edge=False):
    """缩到页面上的大小（两倍像素），铺在底色上存成 JPEG；要影子的话一起画进去。返回 (文件, 四周多出来的边)。"""
    pad = 16 if shadow else 0
    dst = A + _key(path, os.stat(path).st_mtime_ns, round(dw), round(dh), shadow, bg, crop, edge) + '.jpg'
    if not os.path.exists(dst):
        im = Image.open(path)
        if crop: im = im.crop(tuple(round(v * s) for v, s in zip(crop, (im.width, im.height, im.width, im.height))))
        im = im.convert('RGBA').resize((max(1, round(dw * 2)), max(1, round(dh * 2))), Image.LANCZOS, reducing_gap=2.0)
        P = pad * 2
        cv = Image.new('RGB', (im.width + 2 * P, im.height + 2 * P), bg)
        if shadow:      # 很淡的两层：贴着边的一圈，加往下一点的一片
            a = Image.new('L', cv.size, 0); a.paste(im.getchannel('A'), (P, P + 6))
            cv.paste((40, 60, 0), (0, 0), a.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * .09)))
            a = Image.new('L', cv.size, 0); a.paste(im.getchannel('A'), (P, P + 1))
            cv.paste((40, 60, 0), (0, 0), a.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: int(v * .10)))
        cv.paste(im, (P, P), im)
        if edge:        # 白纸放在浅底上：加一圈很细的线
            from PIL import ImageDraw
            ov = Image.new('RGBA', cv.size, (0, 0, 0, 0))
            ImageDraw.Draw(ov).rectangle([P, P, P + im.width - 1, P + im.height - 1], outline=(31, 42, 18, 46), width=2)
            cv.paste(ov, (0, 0), ov)
        cv.save(dst, quality=90)
    return keep(dst), pad

def flat(path, bg=BG, maxpx=720, crop=None, cover=False):
    """铺在底色上、缩小，给小格子用。带透明的图存 PNG，底色才和格子分毫不差；不透明的和铺满格子的存 JPEG，省地方。"""
    im = Image.open(path)
    lossy = cover or im.mode not in ('RGBA', 'LA', 'P')
    dst = A + _key('flat', path, os.stat(path).st_mtime_ns, bg, maxpx, crop) + ('.jpg' if lossy else '.png')
    if not os.path.exists(dst):
        if crop: im = im.crop(tuple(round(v * s) for v, s in zip(crop, (im.width, im.height, im.width, im.height))))
        im = im.convert('RGBA'); im.thumbnail((maxpx, maxpx), Image.LANCZOS)
        cv = Image.new('RGB', im.size, bg); cv.paste(im, (0, 0), im)
        cv.save(dst, quality=90) if lossy else cv.save(dst, optimize=True)
    return keep(dst)

def imgtag(path, dw, dh, shadow=False, bg=BG, crop=None, edge=False):
    if path.endswith('.svg'):
        return '<img src="%s" style="width:%.1fpx;height:%.1fpx" alt="">' % (u(path), dw, dh)
    dst, pad = prep(path, dw, dh, shadow, bg, crop, edge)
    return '<img src="%s" style="width:%.1fpx;height:%.1fpx;margin:-%dpx" alt="">' % (u(dst), dw + 2 * pad, dh + 2 * pad, pad)

def tinted(name, src, rgb, maxpx=1000):
    dst = A + name + '.png'
    if not os.path.exists(dst):
        a = np.asarray(Image.open(src).convert('RGBA')).copy()
        ys, xs = np.where(a[..., 3] > 8); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        a[..., 0], a[..., 1], a[..., 2] = rgb
        im = Image.fromarray(a); im.thumbnail((maxpx, maxpx), Image.LANCZOS); im.save(dst)
    return dst

def on_stage(path, bg=PANEL, reach=.15, strength=.75):
    """渲染图放到展台上：物体原样，地面只留下贴着物体的那一圈影子，离得越远越淡，到图边之前就没了。"""
    dst = A + _key('stage', path, os.stat(path).st_mtime_ns, bg, reach, strength) + '.png'
    if not os.path.exists(dst):
        import cv2
        im = Image.open(path).convert('RGBA'); im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox())
        a = np.asarray(im).astype(np.float32) / 255; al, col = a[..., 3:], a[..., :3]
        obj = cv2.morphologyEx((al[..., 0] > .985).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        d = cv2.distanceTransform(1 - obj, cv2.DIST_L2, 5)
        fade = np.clip(1 - d / (reach * max(im.size)), 0, 1)[..., None] ** 1.6
        white = col * al + (1 - al)                                   # 铺在白上
        dark = np.clip(1 - white.mean(axis=2, keepdims=True), 0, 1)   # 地面比白暗多少
        ground = (1 - dark * fade * strength) * (np.array(bg, np.float32) / 255)
        edge = cv2.GaussianBlur(obj.astype(np.float32), (0, 0), 1.2)[..., None]
        out = col * edge + ground * (1 - edge)
        Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)).save(dst)
    return keep(dst)

def palette(path, n=5, box=None):
    """从图上数出占得最多的几种颜色：[(#hex, 占比)]。透明的地方不算；和已知颜色够近的就写成已知的那个。"""
    im = Image.open(path).convert('RGBA')
    if box: im = im.crop(tuple(round(v * s) for v, s in zip(box, (im.width, im.height, im.width, im.height))))
    im.thumbnail((240, 240))
    a = np.asarray(im).reshape(-1, 4); px = a[a[:, 3] > 200][:, :3]
    q = Image.fromarray(px.reshape(1, -1, 3)).quantize(16, method=Image.Quantize.MEDIANCUT)
    cnt = np.bincount(np.asarray(q).ravel(), minlength=16); pal = np.array(q.getpalette()[:48]).reshape(16, 3)
    groups = []
    for i in np.argsort(-cnt):
        if not cnt[i]: continue
        for g in groups:
            if np.abs(g[0] - pal[i]).sum() < 60: g[1] += cnt[i]; break
        else: groups.append([pal[i].astype(float), int(cnt[i])])
    tot = sum(g[1] for g in groups)
    out = [('#%02x%02x%02x' % tuple(int(v) for v in g[0]), g[1] / tot) for g in sorted(groups, key=lambda g: -g[1]) if g[1] / tot > 0.03][:n]
    merged = {}
    for c, w in out:
        v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        for _, k in KNOWN:
            if sum(abs(v[j] - int(k[i:i + 2], 16)) for j, i in enumerate((1, 3, 5))) < 36: c = k; break
        merged[c] = merged.get(c, 0) + w
    s = sum(merged.values())
    return [(c, w / s) for c, w in sorted(merged.items(), key=lambda x: -x[1])]

name_of = lambda h: dict((v, n) for n, v in BRAND).get(h, '')

def label(rel, drop=''):
    stem = os.path.splitext(os.path.basename(rel))[0].replace('，矢量', '').replace('（矢量）', '')
    stem = re.sub(r'[（(]([^（()）]*)[)）]', r' \1', stem).strip()
    if drop and stem.startswith(drop) and len(stem) > len(drop): stem = stem[len(drop):].lstrip(' -·')
    return stem

# ---------- 排图 ----------
# 版心：左右各留 120，内容从 268 起到 968 止（宽 1680，高 700）。所有页都从同一条线开始，靠左靠上。
CW, CH = 1680, 700
rgb = lambda c: 'rgb(%d,%d,%d)' % c

def fit_rows(ars, W, H, gap, caph, max_rows, free=False):
    """返回 (各行的高, 各行的图)。free：各行高度可以不同，把高度分给还能再大的那几行。"""
    best = None
    for r in range(1, min(max_rows, len(ars)) + 1):
        per = math.ceil(len(ars) / r); rows = [ars[i:i + per] for i in range(0, len(ars), per)]
        if len(rows) != r: continue
        hw = [(W - gap * (len(row) - 1)) / sum(row) for row in rows]
        avail = H - gap * (r - 1) - caph * r
        if free:
            lo, hi = 0, max(hw)
            for _ in range(40):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if sum(min(h, mid) for h in hw) <= avail else (lo, mid)
            hs = [min(h, lo) for h in hw]
        else: hs = [min(min(hw), avail / r)] * r
        score = sum(h * h * sum(row) for h, row in zip(hs, rows))
        if not best or score > best[0]: best = (score, hs, rows)
    return best[1], best[2]

def gallery(items, W, H, gap=28, shadow=False, bg=BG, max_rows=3, edge=False, free=False):
    """items: [(位图或 svg 的路径, 图下的小字, 裁切)]。按原比例排成一到三行，尽量大。"""
    items = [(i, '', None) if isinstance(i, str) else (tuple(i) + ('', None))[:3] for i in items]
    items = [(p, l, c or trim(p)) for p, l, c in items]
    caph = 38 if any(l for _, l, _ in items) else 0
    hs, rows = fit_rows([ar(p, c) for p, _, c in items], W, H, gap, caph, max_rows, free)
    html, k = '', 0
    for h, row in zip(hs, rows):
        html += '<div class="grow" style="gap:%dpx">' % gap
        for a in row:
            p, l, c = items[k]; k += 1
            html += '<figure>%s%s</figure>' % (imgtag(p, a * h, h, shadow, bg, c, edge), '<figcaption>%s</figcaption>' % l if caph else '')
        html += '</div>'
    return '<div class="gal" style="gap:%dpx">%s</div>' % (gap, html)

def tiles(items, cols, W=CW, H=CH, gapx=24, gapy=28, ratio=None, fill=False, inner=62, tall=.8, sort=True):
    """items: [(素材库里的相对路径, 小字, 底色或 None)]。等大的格子，每格一块底；浅色的图垫主绿，并排到后面连成一片。"""
    its = []
    for it in items:
        rel, lab, bg = (tuple(it) + (None, None))[:3]
        if lab is None: lab = label(rel)
        if bg is None: bg = GREEN if F[rel].get('d') else PANEL
        its.append((rel, lab, bg))
    if sort: its.sort(key=lambda t: t[2] == GREEN)
    rows = math.ceil(len(its) / cols)
    cw = (W - gapx * (cols - 1)) / cols - .5
    ch = min((H - gapy * (rows - 1)) / rows - 38, cw / (ratio or tall))
    html = ''
    for rel, lab, bg in its:
        f = F[rel]
        if fill:
            src = u(flat(raster(rel), bg, 1200, cover=True)); st = 'width:100%;height:100%;object-fit:cover'
        else:
            if rel.endswith('.svg') and f['s'] < 2_000_000: path, crop = LIB + '/' + rel, None
            else: path = raster(rel); crop = trim(path)
            a = ar(path, crop); bw, bh = cw * inner / 100, ch * inner / 100
            w = min(bw, bh * a)
            src = u(path if path.endswith('.svg') else flat(path, bg, 900, crop)); st = 'width:%.1fpx;height:%.1fpx' % (w, w / a)
        html += ('<figure style="width:%.1fpx"><div class="tl" style="height:%.1fpx;background:%s"><img src="%s" style="%s" alt=""></div><figcaption>%s</figcaption></figure>'
                 % (cw, ch, solid(bg), src, st, lab))
    return '<div class="tiles" style="gap:%dpx %dpx">%s</div>' % (gapy, gapx, html)

def columns(path, W, H, gap=24):
    """很长的图：切成几段并排，从左往右读。"""
    w, h = size(path); n = 1
    while H * w * (n + 1) ** 2 / h + gap * n <= W: n += 1
    cw = H * w * n / h
    return '<div class="gal"><div class="grow" style="gap:%dpx">%s</div></div>' % (gap, ''.join(imgtag(path, cw, H, False, BG, (0, i / n, 1, (i + 1) / n)) for i in range(n)))

def rows(pairs, cls='', cols=''):
    """一行一条细线的表：[(左, 右)]。"""
    return '<div class="rows %s">%s</div>' % (cls, ''.join('<div%s><b>%s</b><span>%s</span></div>' % (' style="grid-template-columns:%s"' % cols if cols else '', a, b) for a, b in pairs))

# ---------- 页面 ----------
pages = []          # {s 节名, t 标题, path 页脚左边的出处, html}
strip = lambda s: re.sub(r'<[^>]+>', '', s)
def page(section, title, lead, body, path='', note='', cls='', size=0):
    h2 = '<h2%s>%s</h2>' % (' style="font-size:%dpx"' % size if size else '', title)
    head = '<header>%s%s</header>' % (h2, '<p>%s</p>' % lead if lead else '')
    pages.append(dict(s=section, t=strip(title), path=path,
                      html='<section class="page %s">%s%s%s__FOOT__</section>' % (cls, head, body, '<p class="note"><b>约定</b>%s</p>' % note if note else '')))

def wide(section, title, lead, inner, path='', note=''):
    page(section, title, lead, '<div class="body">%s</div>' % inner, path, note)

def chips(pal):
    return '<div class="chips">%s</div>' % ''.join('<div><i style="background:%s"></i>%s%s</div>' % (c, '<b>%s</b>' % name_of(c) if name_of(c) else '', c.upper()) for c, w in pal)

def work(section, title, lead, items, path, pal=None, shadow=True, max_rows=3, extra='', free=False):
    """左边一栏说明，右边一整块展台放成品。"""
    stage = '<div class="stage"><div class="pic">%s</div></div>' % gallery(items, 1064, 850, shadow=shadow, bg=PANEL, max_rows=max_rows, free=free)
    page(section, title, lead, stage + (chips(pal) if pal else '') + extra, path, cls='work', size=52 if len(title) > 7 else 0)

def bleed(section, title, rel, path):
    dst, _ = prep(raster(rel), 1920, 1080)
    pages.append(dict(s=section, t=title, path='<b>%s</b>%s' % (title, path), html='<section class="page bleed"><img src="%s" alt="">__FOOT__</section>' % u(dst)))

def swatch(name, hexv, grow, light=False, edge=False):
    v = ' '.join(str(int(hexv[i:i + 2], 16)) for i in (1, 3, 5))
    return ('<div class="sw" style="flex:%s;background:%s;color:%s;%s"><div><b>%s</b><span>%s</span><span>RGB %s</span></div></div>'
            % (grow, hexv, '#1f2a12' if light else '#fff', 'box-shadow:inset 0 0 0 1px rgba(31,42,18,.12);' if edge else '', name, hexv.upper(), v))

def bar(pal):
    seg = ''.join('<i style="flex:%.3f;background:%s;%s"></i>' % (w, c, 'box-shadow:inset 0 0 0 1px rgba(31,42,18,.1);' if sum(int(c[i:i + 2], 16) for i in (1, 3, 5)) > 700 else '') for c, w in pal)
    lab = ''.join('<span style="flex:%.3f">%s</span>' % (w, (name_of(c) or c.upper()) if w > 0.15 else '') for c, w in pal)
    return '<div class="bar">%s</div><div class="hex">%s</div>' % (seg, lab)

def site_shot():
    dst = A + '网站首页.png'
    if not os.path.exists(dst):
        p = subprocess.Popen([CHROME, '--headless=new', '--hide-scrollbars', '--force-device-scale-factor=1', '--window-size=1600,1000', '--virtual-time-budget=9000',
                              '--user-data-dir=' + os.path.join(os.environ.get('TMPDIR', '/tmp'), 'chrome-handbook-shot'), '--screenshot=' + dst, u(SITE + '/index.html') + '#/05' + urllib.parse.quote('印制品')],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(120):
            time.sleep(0.25)
            if os.path.exists(dst) and os.path.getsize(dst) > 1000: break
        time.sleep(0.8); p.terminate()
    return dst

FONTS = [('FY', '免费商用/阿里妈妈方圆体/AlimamaFangYuanTiVF-Thin.ttf', '200 700')]
for wt, fn in ((100, '35-Thin'), (300, '45-Light'), (400, '55-Regular'), (500, '65-Medium'), (600, '75-SemiBold'), (700, '85-Bold'), (800, '95-ExtraBold'), (900, '105-Heavy'), (950, '115-Black')):
    FONTS.append(('PH', '免费商用/阿里巴巴普惠体/AlibabaPuHuiTi-3-%s.ttf' % fn, str(wt)))
OTHER = [('得意黑', '免费商用/得意黑/SmileySans-Oblique.ttf'), ('霞鹜文楷', '免费商用/霞鹜文楷/LXGWWenKai-Regular.ttf'), ('霞鹜文楷等宽', '免费商用/霞鹜文楷/LXGWWenKaiMono-Regular.ttf'),
         ('小赖字体', '免费商用/小赖字体/Xiaolai-Regular.ttf'), ('优设好身体', '免费商用/优设好身体/优设好身体.ttf'),
         ('方正VDL哥特明朝', '非商用/方正VDL哥特明朝简/FZVDLGTMCJW-B.TTF'), ('汉仪文黑', '非商用/汉仪文黑/hk4e_zh-cn.ttf'), ('义启简圆体', '非商用/义启简圆体/义启简圆体.ttf'), ('尔雅棉花糖', '非商用/雅尔棉花糖/ddb5a0a0f895bd6b0ab1b587613686f5.ttf')]
for i, (_, fn) in enumerate(OTHER): FONTS.append(('X%d' % i, fn, '400'))

CSS = ''.join('@font-face { font-family: "%s"; src: url("%s"); font-weight: %s; }\n' % (fam, u(FONT + fn), wt) for fam, fn, wt in FONTS) + '''
@page { size: 1920px 1080px; margin: 0; }
* { box-sizing: border-box; margin: 0; }
html, body { background: #fbfcf7; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font: 400 26px/1.6 "PH", "PingFang SC", sans-serif; color: #1f2a12; text-autospace: normal; }
a { color: inherit; text-decoration: none; }
img { display: block; }
.page { position: relative; width: 1920px; height: 1080px; overflow: hidden; page-break-after: always; background: __BG__; }
h1, h2, .fy { font-family: "FY", "PingFang SC", sans-serif; font-weight: 700; font-variation-settings: "wght" 700, "BEVL" 100; }

/* 页眉、页脚 */
header { position: absolute; left: 120px; top: 86px; width: 1300px; }
h2 { font-size: 60px; line-height: 1.15; letter-spacing: .03em; white-space: nowrap; }
header p { margin-top: 20px; font-size: 26px; line-height: 1.55; color: #56633f; text-wrap: pretty; }
.foot { position: absolute; left: 120px; right: 120px; bottom: 52px; display: flex; justify-content: space-between; align-items: center; font: 400 16px/1 "PH"; color: #8a9575; letter-spacing: .07em; font-variant-numeric: tabular-nums; }
.foot b { font-weight: 400; margin-right: 22px; }
.body { position: absolute; left: 120px; right: 120px; top: 268px; bottom: 112px; }
.note { position: absolute; left: 120px; bottom: 112px; font-size: 26px; line-height: 1.4; }
.note b { font-weight: 500; color: #84b403; margin-right: 22px; letter-spacing: .1em; }
small { font: 400 19px/1.4 "PH"; color: #6f7a5a; letter-spacing: .04em; }

/* 图 */
.gal { height: 100%; display: flex; flex-direction: column; align-items: flex-start; justify-content: flex-start; }
.grow { display: flex; align-items: flex-start; }
figure { margin: 0; display: flex; flex-direction: column; align-items: flex-start; }
figcaption { margin-top: 13px; font: 400 16px/1.4 "PH"; color: #6f7a5a; letter-spacing: .04em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
.tiles { display: flex; flex-wrap: wrap; align-content: flex-start; }
.tl { width: 100%; display: flex; align-items: center; justify-content: center; border-radius: 10px; overflow: hidden; }
.band { background: __PANEL__; border-radius: 10px; display: flex; align-items: center; justify-content: center; }
.band .gal { height: auto; align-items: center; }

/* 成品页：左栏说明，右边展台 */
.work header { width: 440px; }
.work header p { font-size: 25px; }
.stage { position: absolute; left: 640px; top: 0; right: 0; bottom: 0; background: __PANEL__; }
.stage .pic { position: absolute; left: 96px; top: 108px; width: 1064px; height: 850px; }
.stage .gal { align-items: center; justify-content: center; }
.stage .grow { justify-content: center; }
.chips { position: absolute; left: 120px; bottom: 112px; display: grid; row-gap: 13px; }
.chips div { display: flex; align-items: center; gap: 16px; font: 400 19px/1 "PH"; color: #56633f; letter-spacing: .05em; font-variant-numeric: tabular-nums; }
.chips b { font-weight: 500; color: #1f2a12; min-width: 54px; }
.chips i { width: 28px; height: 28px; border-radius: 4px; box-shadow: inset 0 0 0 1px rgba(31, 42, 18, .1); }
.side { position: absolute; left: 120px; top: 330px; width: 440px; display: grid; row-gap: 18px; font-size: 24px; color: #56633f; }

/* 整版图 */
.bleed img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.bleed .foot { bottom: 44px; }
.bleed .foot span { background: #f7fce8; color: #1f2a12; padding: 11px 20px; border-radius: 999px; }
.bleed .foot b { font-weight: 500; }

/* 封面、目录、章节页 */
.cover { background: #84b403; color: #f7fce8; }
.cover h1 { position: absolute; left: 112px; top: 356px; font-size: 208px; line-height: 1; letter-spacing: .05em; }
.cover .sub { position: absolute; left: 124px; top: 616px; font: 300 50px/1 "PH"; letter-spacing: .36em; }
.cover footer { position: absolute; left: 124px; right: 120px; bottom: 76px; display: flex; justify-content: space-between; font: 400 20px/1 "PH"; letter-spacing: .08em; opacity: .86; }
.toc { position: absolute; left: 680px; right: 120px; top: 190px; }
.toc a { display: grid; grid-template-columns: 110px 1fr auto; align-items: baseline; padding: 24px 0; border-top: 1px solid rgba(31, 42, 18, .13); }
.toc a:last-child { border-bottom: 1px solid rgba(31, 42, 18, .13); }
.toc b { font: 300 30px/1 "PH"; color: #84b403; font-variant-numeric: tabular-nums; }
.toc span { font-size: 44px; line-height: 1.25; letter-spacing: .03em; }
.toc i { font: 400 24px/1 "PH"; font-style: normal; color: #6f7a5a; font-variant-numeric: tabular-nums; letter-spacing: .06em; }
.divider { background: #e2ecc6; }
.divider .no { position: absolute; left: 112px; top: 84px; font-family: "FY"; font-variation-settings: "wght" 200, "BEVL" 100; font-size: 230px; line-height: 1; color: #84b403; }
.divider h2 { position: absolute; left: 116px; bottom: 104px; font-size: 136px; line-height: 1; letter-spacing: .04em; }
.divider .list { position: absolute; left: 1100px; right: 120px; bottom: 112px; }
.divider .list.two { column-count: 2; column-gap: 44px; }
.divider .list a { display: flex; justify-content: space-between; align-items: baseline; padding: 11px 0; border-top: 1px solid rgba(31, 42, 18, .16); font: 400 23px/1.4 "PH"; break-inside: avoid; }
.divider .list i { font-style: normal; font-size: 19px; color: #56633f; font-variant-numeric: tabular-nums; letter-spacing: .06em; }

/* 各页自己的东西 */
.hero { font-size: 336px; line-height: 1; letter-spacing: .05em; color: #84b403; margin: 44px 0 0 -12px; white-space: nowrap; }
.spec { position: absolute; left: 0; right: 0; bottom: 0; display: grid; grid-template-columns: repeat(3, 1fr); column-gap: 24px; }
.spec div { border-top: 1px solid rgba(31, 42, 18, .14); padding-top: 18px; font: 500 28px/1.3 "PH"; }
.spec small { display: block; margin-bottom: 8px; }
.marks { display: grid; grid-template-columns: repeat(3, 1fr); column-gap: 24px; }
.marks div { height: 520px; display: flex; align-items: center; justify-content: center; border-radius: 10px; }
.marks img { height: 270px; }
.swatches { display: flex; height: 540px; border-radius: 10px; overflow: hidden; }
.sw { position: relative; }
.sw div { position: absolute; left: 34px; bottom: 30px; }
.sw b { display: block; font: 500 28px/1.2 "PH"; }
.sw span { display: block; margin-top: 8px; font: 400 19px/1.2 "PH"; letter-spacing: .06em; font-variant-numeric: tabular-nums; opacity: .82; }
.pairs { display: grid; grid-template-columns: repeat(4, 1fr); column-gap: 24px; }
.pairs div { height: 520px; display: flex; align-items: center; justify-content: center; font-size: 78px; letter-spacing: .06em; border-radius: 10px; }
.uses { display: grid; grid-template-columns: repeat(3, 1fr); column-gap: 48px; row-gap: 34px; }
.uses .th { height: 200px; display: flex; align-items: center; }
.uses figure { align-items: stretch; } .uses figcaption { margin-top: 14px; font: 500 23px/1.2 "PH"; color: #1f2a12; }
.bar { display: flex; height: 30px; margin-top: 18px; border-radius: 4px; overflow: hidden; } .bar i { display: block; }
.hex { display: flex; margin-top: 8px; }
.hex span { font: 400 15px/1 "PH"; color: #6f7a5a; letter-spacing: .04em; font-variant-numeric: tabular-nums; overflow: hidden; white-space: nowrap; }
.two { display: grid; grid-template-columns: 1fr 1fr; column-gap: 96px; align-items: start; }
.colhead { font: 500 21px/1 "PH"; color: #84b403; letter-spacing: .12em; margin-bottom: 18px; }
.rows > div { display: grid; grid-template-columns: 300px 1fr; align-items: baseline; padding: 17px 0; border-top: 1px solid rgba(31, 42, 18, .12); }
.rows > div:last-child { border-bottom: 1px solid rgba(31, 42, 18, .12); }
.rows b { font: 400 21px/1.4 "PH"; color: #6f7a5a; letter-spacing: .05em; }
.rows span { font: 500 32px/1.4 "PH"; letter-spacing: .01em; }
.rows.lg > div { padding: 30px 0; grid-template-columns: 360px 1fr; } .rows.lg b { font-size: 24px; } .rows.lg span { font-size: 42px; }
.rows.sm > div { padding: 13px 0; } .rows.sm b { font: 500 26px/1.4 "PH"; color: #1f2a12; letter-spacing: .01em; } .rows.sm span { font: 400 26px/1.4 "PH"; color: #56633f; }
.rows.xs > div { padding: 10px 0; } .rows.xs b { font: 500 24px/1.4 "PH"; color: #1f2a12; letter-spacing: 0; } .rows.xs span { font: 400 24px/1.4 "PH"; color: #56633f; }
.rows.type > div { grid-template-columns: 1fr auto; padding: 11px 0; }
.rows.type b { order: 2; font: 400 19px/1.4 "PH"; }
.rows.type span { order: 1; white-space: nowrap; overflow: hidden; font-weight: 400; letter-spacing: 0; }
.rule > div { display: grid; grid-template-columns: 96px 1fr; align-items: baseline; padding: 24px 0; border-top: 1px solid rgba(31, 42, 18, .12); font: 400 44px/1.35 "PH"; }
.rule > div:last-child { border-bottom: 1px solid rgba(31, 42, 18, .12); }
.rule b { font: 300 44px/1.35 "PH"; color: #84b403; font-variant-numeric: tabular-nums; }
code { font: 500 .92em/1 ui-monospace, "SF Mono", Menlo, monospace; background: rgba(132, 180, 3, .13); padding: 3px 9px; border-radius: 6px; }
'''
CSS = CSS.replace('__BG__', solid(BG)).replace('__PANEL__', solid(PANEL))

# ======================================================================
S = '基础'
mark_src = LIB + '/' + P1 + '生日会标题/生日会标题(260330版).png'
wide(S, '活动名', '直接用方圆体排：粗，最圆。',
     '<div class="hero fy">旅叶知微</div>'
     '<div class="spec"><div><small>字体</small>阿里妈妈方圆体</div><div><small>粗细</small>Bold · 700</div><div><small>圆角</small>最圆 · 100</div></div>')
wide(S, '手写字标', '放在需要它的成品上，不必每件都放。',
     '<div class="marks"><div style="background:%s"><img src="%s" alt=""></div><div style="background:#84b403"><img src="%s" alt=""></div><div style="background:#f7fce8;box-shadow:inset 0 0 0 1px rgba(31,42,18,.1)"><img src="%s" alt=""></div></div>'
     % (rgb(PANEL), u(tinted('字标_墨', mark_src, (31, 42, 18))), u(tinted('字标_奶白', mark_src, CREAM)), u(tinted('字标_主绿', mark_src, GREEN))),
     path='01品牌基础 / 生日会标题', note='字标不改形，旁边不加装饰。')
org = P1 + '组织Logo/导出/'
wide(S, '组织标识', '', tiles([(org + '彩色/妲站logo（全称）（绿色）.png', '妲站 全称', PANEL), (org + '彩色/妲站logo（简称）（绿色）.png', '妲站 简称', PANEL), (org + '彩色/技术协力团队Logo（蓝色）.png', '技术协力团队', PANEL),
                             (org + '白色/妲站logo（全称）.png', '妲站 全称 白色', GREEN), (org + '白色/妲站logo（简称）.png', '妲站 简称 白色', GREEN), (org + '白色/技术协力团队Logo.png', '技术协力团队 白色', GREEN)],
                            3, sort=False), path='01品牌基础 / 组织Logo')
wide(S, '颜色', '三档绿，加一个奶白。',
     '<div class="swatches">%s</div>' % (swatch('主绿', '#84b403', 5) + swatch('浅绿', '#e2ecc6', 2, light=True) + swatch('奶白', '#f7fce8', 2, light=True) + swatch('深绿', '#4a6301', 1.5)),
     note='印刷品不做大面积的深绿。')
pairs = [('#84b403', '#f7fce8', '主绿底 · 奶白字', ''), ('#f7fce8', '#84b403', '奶白底 · 主绿字', 'box-shadow:inset 0 0 0 1px rgba(31,42,18,.1);'), ('#e2ecc6', '#84b403', '浅绿底 · 主绿字', ''), ('#539108', '#f7fce8', '#539108 底 · 奶白字', '')]
wide(S, '颜色怎么搭', '工作证的三种身份就是这样换出来的。',
     '<div class="pairs">%s</div>' % ''.join('<figure style="align-items:stretch"><div class="fy" style="background:%s;color:%s;%s">旅叶知微</div><figcaption>%s</figcaption></figure>' % p for p in [(b, f, e, n) for b, f, n, e in pairs]))

show = lambda rel: raster(rel, show=True)
badge, stamp, hand = show(P5 + '工作证/工作证（印刷）.png'), show(P5 + '集章卡/集章卡（印刷）.png'), show(P5 + '手幅/手幅（印刷）.png')
ticket, ticket_print = raster(P5 + '门票/门票（展示）.png'), show(P5 + '门票/门票（纸质部分印刷）.png')
uses = [('工作证 · 工作人员', badge, (0, 0, .345, .5), badge), ('工作证 · 总负责人', badge, (.33, 0, .67, .5), badge), ('工作证 · 志愿者', badge, (.655, 0, 1, .5), badge),
        ('集章卡', stamp, None, stamp), ('门票', ticket, None, ticket_print), ('手幅 · 背面', hand, (0, .5, 1, 1), hand)]
html = ''
for name, img, box, src in uses:
    a = ar(img, box); h = min(200, 520 / a)
    html += '<figure><div class="th">%s</div>%s<figcaption>%s</figcaption></figure>' % (imgtag(img, a * h, h, True, BG, box), bar(palette(src, 6, box if src == img else None)), name)
wide(S, '各件的用色', '色条的宽度是这种颜色在成品上占的面积。', '<div class="uses">%s</div>' % html)

fy = lambda w, b: '<span class="fy" style="font-size:64px;line-height:1.2;font-variation-settings:&quot;wght&quot; %d, &quot;BEVL&quot; %d">旅叶知微</span>' % (w, b)
wide(S, '方圆体', '标题、活动名、大字。一个文件，粗细和圆角都可以调。',
     '<div class="two">%s%s</div>' % (rows([('粗细 %d' % w, fy(w, 100)) for w in (200, 300, 400, 500, 600, 700)], 'type'), rows([('圆角 %d' % b, fy(700, b)) for b in (1, 34, 67, 100)], 'type')),
     path='01品牌基础 / 字体 / 免费商用 / 阿里妈妈方圆体')
wide(S, '普惠体', '正文和小字。',
     rows([(n, '<span style="font:%d 40px/1.25 PH">这一次，在现实里与你相约 Nahida 2026</span>' % w)
           for w, n in ((100, 'Thin'), (300, 'Light'), (400, 'Regular'), (500, 'Medium'), (600, 'SemiBold'), (700, 'Bold'), (800, 'ExtraBold'), (900, 'Heavy'), (950, 'Black'))], 'type'),
     path='01品牌基础 / 字体 / 免费商用 / 阿里巴巴普惠体')
spec = lambda i: (OTHER[i][0], '<span style="font:400 50px/1.3 &quot;X%d&quot;">纳西妲生日快乐 2026</span>' % i)
wide(S, '其他字体', '',
     '<div class="two"><div><p class="colhead">免费商用</p>%s</div><div><p class="colhead">非商用</p>%s</div></div>' % (rows([spec(i) for i in range(5)], 'type'), rows([spec(i) for i in range(5, 9)], 'type')),
     path='01品牌基础 / 字体')
wide(S, '写法', '成品上是这样写的。',
     rows([('活动名', '「旅叶知微」2026第四届纳西妲生日会'), ('英文', 'THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026'), ('日期', '2026.10.27'),
           ('航线', 'SMR 须弥 → ERT 地球'), ('航班', 'NAHIDA FES'), ('身份', 'STF 工作人员&emsp;&emsp;DIR 总负责人&emsp;&emsp;VOL 志愿者'), ('编号', 'YCSG-2026-TET-001&emsp;&emsp;TET 门票 · SLC 工作证 · BDG 吧唧')]))

# ======================================================================
S = '图形'
def folder(sub, pick=None, drop=''):
    fs = [f['p'] for f in CAT['files'] if f['p'].startswith(P3 + sub + '/') and f['p'].count('/') == 2 + sub.count('/') and (f.get('t') or f['k'] == 'vector')]
    return [(p, label(p, drop)) for p in fs if not pick or pick(os.path.basename(p))]
G = lambda title, lead, items, cols, sub, **kw: wide(S, title, lead, tiles(items, cols, **kw), path='03平面素材 / ' + sub)
G('四叶印', '', folder('四叶印'), 6, '四叶印')
G('邮票和邮戳', '', folder('邮票邮戳'), 3, '邮票邮戳')
G('边框', '', folder('边框'), 3, '边框')
G('花藤装饰', '', folder('花藤装饰'), 7, '花藤装饰', tall=.42)
is_small = lambda n: n.startswith(('贴纸小图标', '星星'))
is_code = lambda n: n.startswith(('条形码', '彩蛋', '生日会彩蛋'))
G('图标', '', folder('图标图形', lambda n: not is_small(n) and not is_code(n)), 7, '图标图形')
G('贴纸小图标', '', folder('图标图形', is_small, '贴纸小图标'), 7, '图标图形')
G('条形码', '', folder('图标图形', is_code, '条形码'), 4, '图标图形', inner=70)
G('艺术字', '', folder('艺术字'), 3, '艺术字')
wide(S, '纹理和特效', '', tiles(folder('纹理') + folder('条形') + folder('特效'), 5), path='03平面素材 / 纹理 · 条形 · 特效')
wide(S, '背景', '', tiles(folder('背景') + folder('元素素材库'), 5, tall=.6, inner=74), path='03平面素材 / 背景 · 元素素材库')
G('城市剪影', '二十三个城市，每个有白、奶白、浅绿、主绿、深绿五个颜色。', [(p, l.replace('城市剪影-', '').replace(' 主绿', '')) for p, l in folder('城市剪影/主绿')], 6, '城市剪影', gapy=18, inner=84)
hz = P3 + '城市剪影/'
wide(S, '城市剪影的颜色', '', tiles([(hz + '城市剪影-杭州.png', '白', GREEN), (hz + '奶白/城市剪影-杭州（奶白）.png', '奶白', DEEP), (hz + '浅绿/城市剪影-杭州（浅绿）.png', '浅绿', GREEN),
                                  (hz + '主绿/城市剪影-杭州（主绿）.png', '主绿', CREAM), (hz + '深绿/城市剪影-杭州（深绿）.png', '深绿', LIGHT)], 3, sort=False, inner=70), path='03平面素材 / 城市剪影')

# ======================================================================
S = '插画'
kv = P2 + '主视觉图原图/'
bleed(S, '主视觉', kv + '完整.png', '02插画 / 主视觉图原图')
wide(S, '主视觉的分层', '', tiles([(kv + n + '.png', n, LIGHT) for n in ('人物', '前景（全部）', '前景（装饰）', '背景（含阴影）', '背景（不含阴影）')], 3, ratio=16 / 9, fill=True), path='02插画 / 主视觉图原图')
big = P2 + '线下活动大屏原图/'
bleed(S, '线下活动大屏', big + '线下活动.jpg', '02插画 / 线下活动大屏原图')
wide(S, '大屏的分层', '', tiles([(big + n, '', LIGHT) for n in ('大屏229384984.png', '大屏22938948.png', '大屏29283984.png')], 3, ratio=16 / 9, fill=True), path='02插画 / 线下活动大屏原图')
work(S, '其他插画', '', [(raster(P2 + '妲站头像/妲站头像.jpg'), '妲站头像'), (raster(P2 + '剪影图/纳西妲剪影.psd'), '剪影图'), (raster(P2 + '招募图（接龙创作）/招募图原画接龙.psd'), '招募图（接龙创作）'),
                         (raster(P2 + '表情包/纳西妲表情包A组.psd'), '表情包')], '02插画', shadow=False, max_rows=2)
wide(S, '妲猫猫', '七个姿势，整只使用。',
     '<div class="band" style="height:600px">%s</div>' % gallery([(LIB + '/' + P2 + '妲猫猫/妲猫猫-%s.svg' % c, c) for c in ('指向', '思考', '竖指', '抱胸', '看手机', '挥手', '闭眼挥手')], 1560, 500, gap=8, bg=PANEL, max_rows=1),
     path='02插画 / 妲猫猫')
wide(S, '蝴蝶', '', tiles([('07动图工程/Spine/蝴蝶%d.png' % i, '蝴蝶%d' % i) for i in range(1, 9)], 4), path='07动图工程 / Spine')

# ======================================================================
S = '屏幕上的图'
def shots(title, lead, sub, names, labels=None, shadow=False, rows=3, free=False):
    items = [(raster(P4 + sub + '/' + n), (labels[i] if labels else label(n))) for i, n in enumerate(names)]
    work(S, title, lead, items, '04宣发图 / ' + sub.replace('/', ' / '), shadow=shadow, max_rows=rows, free=free)
def longpage(title, rel, path):
    wide(S, title, '', columns(raster(rel), CW, CH), path=path)
shots('主视觉宣发', '背景从半调网点里露出来。', '主视觉图宣发', ['16-9（浅色）.png', '16-9（深色）.png'], ['16-9 浅色', '16-9 深色'])
shots('主视觉宣发', '其他比例。', '主视觉图宣发', ['1-1（浅色）.png', '1-1（深色）.png', '3-4（深色）.png', '4-3（深色）.png'], ['1-1 浅色', '1-1 深色', '3-4 深色', '4-3 深色'], rows=2)
shots('公告封面', '', '公告', ['公告封面1.png', '公告封面2.jpg', '公告封面3.png', '公告封面4.png'], ['1', '2', '3', '4'], rows=2)
longpage('公告长图', P4 + '公告/宣发公告（一图流-最终稿）.png', '04宣发图 / 公告')
shots('大合唱招募', '', '大合唱招募', ['大合唱招募封面1-1.png', '大合唱征集管理系统图标.png'], ['封面', '征集管理系统图标'], rows=2, free=True)
shots('抖音合作', '', '抖音合作', ['背景图.png', '头图（方形）.png', '头图banner.png', '直播banner（示意）.png', '话题banner.png'], ['背景图', '头图 方形', '头图 banner', '直播 banner', '话题 banner'], rows=3)
shots('生日会序章宣发', '', '生日会序章宣发', ['序章宣发16-9.jpeg', '序章宣发4-3.jpeg', '序章宣发3-4.jpeg'], ['16-9', '4-3', '3-4'], rows=2)
shots('OST 封面', '', 'OST封面', ['OST封面（样式1）.png', 'OST封面（样式2）.png'], ['样式1', '样式2'], rows=1)
shots('回忆预告', '', '回忆预告', ['回忆预告封面16-9.png', '回忆预告封面4-3.png', '回忆预告封面3-4.png', '回忆预告封面9-16.png'], ['16-9', '4-3', '3-4', '9-16'], rows=2)
pre = '线下活动/预热封面'
shots('线下预热封面', '', pre, ['线下应援宣发预热.png', '线下应援宣发预热（广州）.png', '线下应援宣发预热（上海）.jpg', '线下应援宣发预热（杭州）.png', '线下应援宣发预热（十城生咖）.png',
                             '线下应援宣发预热（妲站账号-空白）.png', '线下应援宣发（商场账号-空白）.png'], ['预热', '广州', '上海', '杭州', '十城生咖', '空白 妲站账号', '空白 商场账号'], rows=2)
det = '线下活动/详情长图'
work(S, '线下详情长图', '四个版本的开头。', [(raster(P4 + det + '/切图/%s/切图-1.png' % c), c) for c in ('广州', '上海', '杭州', '十城生咖')], '04宣发图 / 线下活动 / 详情长图', shadow=False, max_rows=1)
longpage('线下详情长图 · 广州', P4 + det + '/线下活动详情长图（广州）.png', '04宣发图 / 线下活动 / 详情长图')
longpage('线下招募长图', P4 + '线下活动/招募长图/线下应援招募宣传长图（非私有头图）.png', '04宣发图 / 线下活动 / 招募长图')
shots('商场大屏', '', '线下活动/商场大屏', ['大屏（16-9）.png'])

# ======================================================================
S = '印出来的东西'
def made(title, lead, name, items, pal=None, shadow=True, rows=3, free=False):
    work(S, title, lead, items, '05印制品 / ' + name, pal, shadow, rows, free=free)
made('门票', '邀请函加票根；开窗处是一片印着剪影的透明片。', '门票', [ticket], palette(ticket_print, 5))
made('工作证', '同一副骨架，换颜色的位置来区分三种身份。', '工作证', [badge], palette(badge, 5))
made('集章卡', '', '集章卡', [(stamp, '', (0, 0, .5, 1)), (stamp, '', (.5, 0, 1, 1))], palette(stamp, 5), rows=2)
made('手幅', '正面是画，背面只有一行大字。', '手幅', [hand], palette(hand, 5, (0, .5, 1, 1)))
made('易拉宝', '画满版，人物大，字分在人物前后两层。', '易拉宝', [(show(P5 + '易拉宝/易拉宝样式%d（80x200-印刷）.png' % i), '样式%d　80 × 200' % i) for i in (1, 2)], rows=1)
made('蛋糕插', '', '蛋糕插', [show(P5 + '蛋糕插/蛋糕插（印刷）.png')])
made('妲猫猫贴纸', '', '妲猫猫贴纸', [show(P5 + '妲猫猫贴纸/妲猫猫贴纸（印刷）.png')])
made('香片小卡', '', '香片小卡', [show(P5 + '香片小卡/香片小卡（印刷）.png')])
made('信件', '', '信件', [(raster(P5 + '信件/信件内页%s.png' % n), l) for n, l in (('1（横线）', '横线'), ('2（空白）', '空白'), ('3（点阵）', '点阵'), ('4（点阵）', '点阵'))], rows=1)
made('吧唧', '', '吧唧', [raster(P5 + '吧唧/背板设计-展示.png')], shadow=False)
made('贴纸', '', '贴纸', [raster(P5 + '贴纸/贴纸设计（预览1）.png'), raster(P5 + '贴纸/贴纸设计（预览2）.png')], shadow=False, rows=1)
box_print = raster(P5 + '包装盒/包装盒（CMYK，无出血）.png')
made('包装盒', '', '包装盒', [(on_stage(raster(P5 + '包装盒/包装盒（展示）.png')), '合上盖子的样子'), (box_print, '展开的印刷稿')], shadow=False, rows=2, free=True)
made('纪念章', '', '纪念章', [on_stage(raster(P5 + '纪念章/纪念章（展示）.png'))], shadow=False)
made('发饰', '', '生日会发饰', [raster(P5 + '生日会发饰/生日会发饰（展示）.png'), raster(P5 + '生日会发饰/生日会发饰（线条）.png')], shadow=False, rows=1)
made('空调毯标签', '', '空调毯标签', [show(P5 + '空调毯标签/空调毯标签（印刷）.png')])

# ======================================================================
S = '界面'
lg = P6 + '互动会场/Logo/'
wide(S, '花间同游', '互动会场的标识。', tiles([(lg + '花间同游logo（中文版）.svg', '中文版'), (lg + '花间同游logo（英文版）.svg', '英文版')] + [(lg + '拆分/花间同行logo拆分%d.svg' % i, '拆分 %d' % i) for i in range(1, 9)], 5), path='06界面设计 / 互动会场 / Logo')
wide(S, '互动会场的界面草稿', '', gallery([raster(P6 + '互动会场/UI/草稿图/UI设计草稿%d.png' % i) for i in range(1, 7)], CW, CH, gap=24, max_rows=2), path='06界面设计 / 互动会场 / UI / 草稿图')
wide(S, '聚合页', '', gallery([raster(P6 + '聚合页/图片/图片-截图%d.png' % i) for i in range(1, 7)], CW, CH, gap=24, max_rows=2), path='06界面设计 / 聚合页 / 图片')

# ======================================================================
S = '约定和文件'
rules = ['字标不改形，旁边不加装饰。', '印刷品不做大面积的深绿。', '印刷品不用毛玻璃和背景模糊。', '成品不用扩散模型生成的图。', '插画源文件不外传，素材只用在这场活动里。']
wide(S, '约定', '只有这五条。其余的都是做过的例子。', '<div class="rule">%s</div>' % ''.join('<div><b>%d</b><span>%s</span></div>' % (i + 1, r) for i, r in enumerate(rules)))
where = [('01 品牌基础', 'Logo、标题字、字体'), ('02 插画', '插画原图和分层，妲猫猫'), ('03 平面素材', '可以反复用的图形、艺术字、城市剪影、纹理、背景'),
         ('04 宣发图', '给人在屏幕上看的图：封面、公告、长图、商场大屏'), ('05 印制品', '要印出来或做出来的东西'), ('06 界面设计', '网页和互动会场的界面稿'),
         ('07 动图工程', '动图的工程文件'), ('99 归档', '整件作废或过时的东西'), ('00 素材浏览', '翻看整个素材库的网页')]
wide(S, '素材在哪', '都在美术主文件夹里，按成品是什么来分。', rows(where, 'sm', '340px 1fr'))
wide(S, '每件一个文件夹', '里面固定四格，没有的不用建。', rows([('根目录', '当前定稿的导出图'), ('源文件', '.af、.psd'), ('素材', '这一件专用的输入：条形码、厂家线版、背景图'), ('归档', '这一件的旧版本')], 'lg'))
wide(S, '起名', '名称后面用全角括号写变体。',
     '<p class="fy" style="font-size:84px;line-height:1.2;letter-spacing:.02em;color:#84b403;margin-bottom:54px">名称（变体，变体）.png</p>'
     + rows([('门票（纸质部分印刷）.png', '用途'), ('易拉宝样式1（80x200-印刷）.png', '尺寸'), ('主视觉图宣发 / 16-9（浅色）.png', '比例和深浅'),
             ('线下活动详情长图（广州，哔哩哔哩版）.png', '城市和平台'), ('城市剪影-杭州（主绿）.png', '颜色'), ('四叶印（粗线，矢量，261009版）.svg', '进归档的旧版本加日期')], 'xs', '760px 1fr'))
st = P5 + '妲猫猫贴纸/妲猫猫贴纸'
wide(S, '印刷文件', '同一件东西的几个文件，靠括号里的词区分。',
     '<div style="height:318px">%s</div>' % gallery([(raster(st + '（印刷）.png'), '印刷'), (raster(st + '（刀线）.png'), '刀线'), (raster(st + '（白墨层）.png'), '白墨层'), (show(st + '（印刷）.png'), '展示')], CW, 318, gap=24, bg=LIGHT, max_rows=1)
     + '<div style="margin-top:44px">%s</div>' % rows([('印刷', '给印厂的图，带出血'), ('刀线', '裁切的线，单独一张'), ('刀线示意', '印刷和刀线叠在一起，用来看位置'), ('白墨层', '透明材质上要垫白的地方'), ('展示', '给人看的成品图，不拿去印')], 'xs', '220px 1fr'),
     path='05印制品 / 妲猫猫贴纸')
shot = site_shot()
page(S, '素材网站', '翻看、搜索整个素材库；单色的图形可以换颜色再导出。',
     '<div class="stage"><div class="pic">%s</div></div><div class="side"><span>双击 <code>打开素材库.command</code></span><span>照整理规则往库里放东西，网站会自己长出来。</span></div>'
     % gallery([shot], 1064, 850, shadow=True, bg=PANEL), path='00素材浏览', cls='work')

# ---------- 章节页、目录、页码、输出 ----------
order = []
for p in pages:
    if p['s'] not in order: order.append(p['s'])
plan, n = [], 3                                         # 封面 1、目录 2，正文从 3 起
for s in order:
    plan.append((n, s, None)); n += 1
    for p in pages:
        if p['s'] == s: plan.append((n, s, p)); n += 1
first = {s: k for k, s, p in plan if p is None}
body = ['<section id="p1" class="page cover"><h1>旅叶知微</h1><p class="sub">视觉手册</p><footer><span>2026 第四届纳西妲生日会</span><span>2026.10</span></footer></section>',
        '<section id="p2" class="page"><header><h2>目录</h2></header><div class="toc">%s</div></section>'
        % ''.join('<a href="#p%d"><b>%02d</b><span class="fy">%s</span><i>%02d</i></a>' % (first[s], i + 1, s, first[s]) for i, s in enumerate(order))]
outline = [[1, '封面', 1], [1, '目录', 2]]
for k, s, p in plan:
    if p is None:
        seen, items = set(), []
        for kk, ss, pp in plan:
            if ss == s and pp and pp['t'] not in seen: seen.add(pp['t']); items.append((pp['t'], kk))
        body.append('<section id="p%d" class="page divider"><p class="no">%02d</p><h2>%s</h2><div class="list%s">%s</div></section>'
                    % (k, order.index(s) + 1, s, ' two' if len(items) > 8 else '', ''.join('<a href="#p%d"><span>%s</span><i>%02d</i></a>' % (kk, t, kk) for t, kk in items)))
        outline.append([1, s, k])
    else:
        foot = '<footer class="foot"><span>%s</span><span><b>%s</b>%02d</span></footer>' % (p['path'], s, k)
        body.append(p['html'].replace('<section class="page', '<section id="p%d" class="page' % k, 1).replace('__FOOT__', foot))
        outline.append([2, p['t'], k])
HTML = '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>旅叶知微 视觉手册</title><style>%s</style></head><body>\n%s\n</body></html>' % (CSS, '\n'.join(body))
out = HERE + '/输出'
os.makedirs(out, exist_ok=True)
open(out + '/视觉手册.html', 'w', encoding='utf-8').write(HTML)
pdf = out + '/旅叶知微视觉手册.pdf'
if os.path.exists(pdf): os.remove(pdf)
p = subprocess.Popen([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--virtual-time-budget=30000',
                      '--user-data-dir=' + os.path.join(os.environ.get('TMPDIR', '/tmp'), 'chrome-handbook'), '--print-to-pdf=' + pdf, u(out + '/视觉手册.html')],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
last = -1
for _ in range(400):
    time.sleep(0.5)
    s = os.path.getsize(pdf) if os.path.exists(pdf) else 0
    if s > 1000 and s == last: break
    last = s
p.terminate()
import fitz
d = fitz.open(pdf)
if len(d) == len(body):                                 # 书签：章节一层，各页一层
    d.set_toc(outline); d.save(pdf + '.tmp', garbage=3, deflate=True); d.close(); os.replace(pdf + '.tmp', pdf); d = fitz.open(pdf)
print('pages', len(d), '(built %d)' % len(body), 'pdf %.1f MB' % (os.path.getsize(pdf) / 1e6), first, 'links on toc:', len(d[1].get_links()))
for f in os.listdir(out):
    if f.startswith('页_'): os.remove(out + '/' + f)
for i, pg in enumerate(d):
    pg.get_pixmap(matrix=fitz.Matrix(.75, .75)).save('%s/页_%02d.png' % (out, i + 1))
for f in os.listdir(A):                                 # 素材/ 里这次没用到的缩图清掉
    if re.fullmatch(r'[0-9a-f]{16}\.(jpg|png)', f) and f not in KEEP: os.remove(A + f)
