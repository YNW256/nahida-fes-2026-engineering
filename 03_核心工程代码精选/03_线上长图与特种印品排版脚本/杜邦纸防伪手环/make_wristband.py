"""Tyvek wristband (entry + seat mark), 250 x 25 mm, drawn in millimetres. x = 0 is the adhesive end.

    python3 make_wristband.py           print files (600 dpi PNG + SVG, 2 mm bleed) and the overview
    python3 make_wristband.py --fast    the same without the safe-area check
    python3 make_wristband.py --h=19    250 × 19 band (印刷稿_250×19/); --h and --len can be combined
    python3 make_wristband.py --len=240 shorter band (印刷稿_240×25/, 输出/手环_总览_240×25.png); 250 is the default and keeps the old folders

2026-10-16 (user): "最新需求是手环缩短10mm或15mm……简单微调排版即可" - --len=240 and --len=235. Only the tail band gets shorter:
the tab, the band with the wordmark and the seat field (everything that shows on the wrist, up to about x = 150) stay where they were.
240: the row of crosses keeps its distance from the end. 235: the tail text moves 2.5 mm left and the row has three crosses, so it
does not run into the event name.

2026-10-16 later (user): "新的需求是250x19" - --h=19. The layout is the 25 mm one scaled to 19/25 in height (lettering, wordmark,
field height, 妲猫猫, lattice), but the zones keep their places along the band, because how much of it shows on the wrist does not
depend on its width: the tab is still 27 mm, the field still ends at x = 146.5. The small lettering stays at 2.6 mm or more, the two
lines on the tab at 3.4 mm. The wordmark block is centred in its band (it is narrower now), the field is 3 mm wider, and the tail
starts at 164.3 so that 妲猫猫 (smaller, still next to the field) keeps running her ponytail over the hairline.

2026-10-12 (user): three kinds, A = 深绿, B = 主绿, C = 浅绿; each kind in several variants, one per 妲猫猫 pose (handed out at random).
Later the same day (user): "手环变体去掉'手机'那个就行，只留六个" - six variants now, renumbered 1-6; the seven-variant files are in 归档_第二稿_七个变体/.
The lattice on the pale band of C was too dark; it now uses the tone of the user's own pale bands (工作证 VOL: #dee9c0 on #e2ecc6).
The first draft (one band per colour, pointing pose only) is in 归档_第一稿_三色单款/.

The look follows the user's own finished pieces (用户成品参考_20261007/): three greens and cream, a band / middle / band
skeleton with the "gap + hairline" edge, few large elements, one 妲猫猫 in its own colours with a thick outline, cut by the edge.
All copy except the wordmark is a placeholder; the size is an assumption until the printer sends a template.
"""
import json, os, re, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '工具'))
import kit as K
from kit import f

LEN = next((float(a[6:]) for a in sys.argv if a.startswith('--len=')), 250.0)
HT = next((float(a[4:]) for a in sys.argv if a.startswith('--h=')), 25.0)
TAG = '' if (LEN, HT) == (250, 25) else '%g×%g' % (LEN, HT)
BASE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(BASE, '输出'); PRINT = os.path.join(BASE, '印刷稿' + ('_' + TAG if TAG else ''))
SYM = json.load(open(os.path.join(BASE, '..', '信封信纸', '素材', '图形.json'), encoding='utf-8'))

# ---- sizes (mm): change here, the layout follows -------------------------------------------------
W, H, BLEED, SAFE = LEN, HT, 2.0, 2.5
X_TAB, X_MID, X_TAIL = 27.0, 90.0, (170.0 if H == 25 else 164.3)          # adhesive tab | band with the wordmark | seat field | tail band
LINE, GAP = .5, .7                                # the "gap + hairline" that edges every colour band
N_X = 4 if W >= 240 else 3                       # crosses in the row at the end
# everything across the band (sizes in mm, y = baselines). 19 is 25 scaled by .76, with the small lettering kept at 2.6 or more
LAY = {25: dict(tab=(4.0, 10.7, 17.3), wm_h=16.0, wm_gap=4.2, eyebrow=(3.1, 9.7), date=(5.2, 17.8),
                seat=(14.0, 5.2, 12.7, 3.0, 17.5), box=(110.5, 4.5, 36.0, 16.0, 2.2, .4), cat=(14.5, 3.0, 38.0, 1.0), cell=7.0,
                tail_in=(9.5 if W >= 240 else 7.0), route=(7.4, 12.7), event=(3.1, 18.7), xr=(17.55, 2.3, 3.5, .5, 4.75)),
       19: dict(tab=(3.4, 8.05, 13.55), wm_h=12.16, wm_gap=3.2, eyebrow=(2.6, 7.4), date=(4.0, 13.5),
                seat=(10.9, 4.0, 9.65, 2.6, 13.3), box=(107.5, 3.42, 39.0, 12.16, 1.7, .35), cat=(11.0, 2.28, 28.88, .8), cell=5.32,
                tail_in=7.2, route=(5.6, 9.65), event=(2.6, 14.2), xr=(13.34, 1.75, 2.66, .4, 3.6))}[int(H)]
BOX = LAY['box'][:4]                              # the write-in field: x, y, w, h; it ends before x = 150 so the tab never covers it on an adult wrist
# ---- copy (PLACEHOLDER except the wordmark) -------------------------------------------------------
TAB_1, TAB_2 = '当日有效', '撕毁无效'
EYEBROW, DATE = 'NAHIDA FES', '2026.10.24'
SEAT_CN, SEAT_EN = '座位', 'SEAT'
ROUTE, EVENT = 'SMR → ERT', '2026第四届纳西妲生日会'

GREEN, PALE, CREAM, DEEP = '#84b403', '#e2ecc6', '#f7fce8', '#539108'
VARIANTS = {   # band = the two coloured ends, mid = the seat field; "strong" is the darker of the two and draws the hairlines
    '主绿': dict(band=GREEN, band_pat='#7bae02', on_band=CREAM, mid=CREAM, mid_pat='#f0f7de', on_mid=GREEN, strong=GREEN, band_strong=True, cat_ring='#ffffff'),
    '深绿': dict(band=DEEP, band_pat='#4c8607', on_band=CREAM, mid=CREAM, mid_pat='#f0f7de', on_mid=DEEP, strong=DEEP, band_strong=True, cat_ring='#ffffff'),
    '浅绿': dict(band=PALE, band_pat='#dee9c0', on_band=GREEN, mid=GREEN, mid_pat='#7bae02', on_mid=CREAM, strong=GREEN, band_strong=False, cat_ring='#c9e283'),
}
KINDS = [('A', '深绿'), ('B', '主绿'), ('C', '浅绿')]                                  # the user's naming (2026-10-12)
POSES = ['指向', '思考', '竖指', '抱胸', '挥手', '闭眼挥手']                            # six 妲猫猫 (the user dropped '手机'); variant number = position in this list + 1
CAT_DX = {'闭眼挥手': 1.5}                                                              # per-pose nudge of her centre (mm): this drawing is wider on the right (the raised hand), so her body sat 1.5 mm left of the others
def stem(letter, colour, pose): return '手环_%s款%s_%d%s' % (letter, colour, POSES.index(pose) + 1, pose) + ('（%smm）' % TAG if TAG else '')

def rect(x0, x1, fill): return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(x0), f(-BLEED), f(x1 - x0), f(H + 2 * BLEED), fill)

def edge(x, left, right, strong_left, strong):
    """the edge between two areas at x. The darker area keeps a hairline of itself detached by a gap in the lighter colour"""
    if strong_left:  return rect(x, x + GAP, right) + rect(x + GAP, x + GAP + LINE, strong)        # dark | gap | hairline | light
    return rect(x, x + LINE, strong) + rect(x + LINE, x + LINE + GAP, left)                         # light | hairline | gap | dark

def wordmark(x, cy, h, fill):
    a = K.ASSETS['wordmark']; k = h / a['h']
    return '<path transform="translate(%s,%s) scale(%s)" d="%s" fill="%s" fill-rule="evenodd"/>' % (f(x), f(cy - h / 2), f(k), a['d'], fill), a['w'] * k

def cat(name, cx, top, full_h, ring, ring_mm):
    """one of the user's 妲猫猫, taken whole from their SVG export, colours untouched; the thick outline is the same drawing underneath in one colour with a round stroke"""
    c = SYM['猫_' + name]; w, h = float(c['w']), float(c['h']); k = full_h / h
    under = K.ring_copy(c['svg'], ring, 2 * ring_mm / k)          # nested parts that are scaled up get a thinner line, so the ring is even (抱胸 used to get a blob)
    return '<g transform="translate(%s,%s) scale(%.5f)">%s%s</g>' % (f(cx - w * k / 2), f(top), k, under, c['svg'])

def band(v, part='all', pose='指向'):
    """part: 'all', or 'key' = only what has to stay inside the safe area (lettering, wordmark, field), for the check"""
    c = VARIANTS[v]; o = []; bg = o.append if part == 'all' else (lambda s: None); key = o.append
    cell = LAY['cell']; y0 = H / 2 - 1.5 * (cell / .776)                # three whole rows of the lattice, centred on the band
    bg('<defs><clipPath id="cb"><rect x="%s" y="-3" width="%s" height="40"/><rect x="%s" y="-3" width="%s" height="40"/></clipPath>'
       '<clipPath id="cm"><rect x="%s" y="-3" width="%s" height="40"/></clipPath></defs>' % (f(X_TAB), f(X_MID - X_TAB), f(X_TAIL), f(W + BLEED - X_TAIL), f(X_MID), f(X_TAIL - X_MID)))
    bg(rect(-BLEED, X_TAB, CREAM) + rect(X_TAB, X_MID, c['band']) + rect(X_MID, X_TAIL, c['mid']) + rect(X_TAIL, W + BLEED, c['band']))
    bg('<path clip-path="url(#cb)" d="%s" fill="%s"/>' % (K.pattern(X_TAB - 8, y0, W + BLEED, H + BLEED, cell, cx=(X_TAB + X_MID) / 2), c['band_pat']))
    bg('<path clip-path="url(#cm)" d="%s" fill="%s"/>' % (K.pattern(X_MID - 8, y0, X_TAIL, H + BLEED, cell, cx=(X_MID + X_TAIL) / 2), c['mid_pat']))
    bg(rect(X_TAB, X_TAB + LINE, c['strong']) + rect(X_TAB + LINE, X_TAB + LINE + GAP, CREAM))            # tab | hairline | gap | band
    bg(edge(X_MID, c['band'], c['mid'], c['band_strong'], c['strong']) + edge(X_TAIL, c['mid'], c['band'], not c['band_strong'], c['strong']))
    # adhesive end: two lines, nothing else (the security cuts run through here)
    ts, t1, t2 = LAY['tab']; v = H / 25.0
    key(K.text(TAB_1, X_TAB / 2, t1, 'middle', size=ts, wght=700, ls=.08, fill=c['strong']) + K.text(TAB_2, X_TAB / 2, t2, 'middle', size=ts, wght=700, ls=.08, fill=c['strong']))
    # band with the wordmark and the date
    (es, ey), (ds, dy) = LAY['eyebrow'], LAY['date']; a = K.ASSETS['wordmark']; ww = LAY['wm_h'] * a['w'] / a['h']
    wx = X_TAB + 5.8 if H == 25 else (X_TAB + LINE + GAP + X_MID) / 2 - (ww + LAY['wm_gap'] + 27.4 * ds / 5.2) / 2     # 19: the block is centred (the date is 27.4 mm wide at 5.2)
    wm, ww = wordmark(wx, H / 2, LAY['wm_h'], c['on_band']); key(wm); tx = wx + ww + LAY['wm_gap']
    key(K.text(EYEBROW, tx + .15 * v, ey, size=es, wght=700, ls=.16, fill=c['on_band']) + K.text(DATE, tx, dy, size=ds, wght=700, ls=.02, fill=c['on_band']))
    # seat field: label, a white box to write in, and she points at it
    bx, by, bw, bh = BOX
    sd, cs, cy, ens, eny = LAY['seat']; rx, sw = LAY['box'][4:]; cdx, ctop, ch, cring = LAY['cat']
    key(K.text(SEAT_CN, bx - sd, cy, size=cs, wght=700, ls=.04, fill=c['on_mid']) + K.text(SEAT_EN, bx - sd + .15 * v, eny, size=ens, wght=700, ls=.24, fill=c['on_mid']))
    key('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="#ffffff" stroke="%s" stroke-width="%s"/>' % (f(bx), f(by), f(bw), f(bh), f(rx), c['strong'], f(sw).lstrip('0')))
    bg(cat(pose, bx + bw + cdx + CAT_DX.get(pose, 0.0) * v, ctop, ch, c['cat_ring'], cring))          # she stands on the edge: her ponytail runs over the hairline into the tail band
    # tail: the route, the event name, a row of crosses
    ti, (rs, ry), (evs, evy), (xy, xs, xp, xsw, xm) = LAY['tail_in'], LAY['route'], LAY['event'], LAY['xr']
    key(K.text(ROUTE, X_TAIL + ti, ry, size=rs, wght=700, ls=.02, fill=c['on_band']) + K.text(EVENT, X_TAIL + ti + .15 * v, evy, size=evs, wght=600, ls=.08, fill=c['on_band']))
    key(K.xrow(W - xm - xs / 2 - (N_X - 1) * xp, xy, n=N_X, size=xs, pitch=xp, colour=c['on_band'], sw=xsw))   # on the line of the event name, its right end xm from the cut (250 × 25: x = 233.6)
    return ''.join(o)

def doc(v, part='all', dpi=600, pose='指向'):
    return K.svg_doc(band(v, part, pose), -BLEED, -BLEED, W + 2 * BLEED, H + 2 * BLEED, dpi=dpi)

def check(v, tmp):
    """lettering, wordmark and field must stay SAFE mm inside every cut edge; prints the smallest distance"""
    svg, pw, ph = doc(v, 'key', dpi=300); p = os.path.join(tmp, '_key_%s.png' % v); K.render_svg(svg, p, pw, ph, tmp)
    a = np.array(Image.open(p).convert('RGBA'))[..., 3] > 40; os.unlink(p); ys, xs = np.nonzero(a); k = 25.4 / 300
    d = min(xs.min() * k - BLEED, W + BLEED - (xs.max() + 1) * k, ys.min() * k - BLEED, H + BLEED - (ys.max() + 1) * k)
    print('  %s: 文字和写字框离裁切边最近 %.2f mm（要求 ≥ %.1f）%s' % (v, d, SAFE, '' if d >= SAFE else '  ← 越界'))

def overview(pngs):
    """pngs[(letter, pose)] = print file. The three kinds at 12 px/mm, the variants of kind B enlarged around her, and the zones with their sizes"""
    S = 12.0; bw, bh = W * S, H * S
    def strip(key, scale, x0=0.0, x1=W, radius=18):
        return ('<div class="strip" style="width:%dpx;height:%dpx;border-radius:%dpx"><img src="%s" style="width:%.1fpx;left:%.1fpx;top:%.1fpx"></div>'
                % (round((x1 - x0) * scale), round(H * scale), radius, pngs[key], (W + 2 * BLEED) * scale, -(x0 + BLEED) * scale, -BLEED * scale))
    notes = {'A': '深一档，和工作证总负责人那档同色', 'B': '主绿色带配奶白写字区', 'C': '浅绿色带配主绿写字区'}
    rows = ''.join('<div class="one">%s<div class="cap"><b>%s 款 · %s</b>%s</div></div>' % (strip((l, POSES[0]), S), l, c, notes[l]) for l, c in KINDS)
    faces = ''.join('<div class="one">%s<div class="cap"><b>%d</b>%s</div></div>' % (strip(('B', q), 9.5, 104.0, 180.0, 16), i + 1, q) for i, q in enumerate(POSES))
    # zones diagram, in mm, drawn over a pale copy of the band
    z = ['<svg viewBox="-6 -13 262 50" width="%d" height="%d" style="display:block">' % (262 * S, 50 * S),
         '<image href="%s" x="%s" y="%s" width="%s" height="%s" opacity=".3"/>' % (pngs[('B', POSES[0])], -BLEED, -BLEED, W + 2 * BLEED, H + 2 * BLEED),
         '<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#e23b2e" stroke-width=".3"/>' % (-BLEED, -BLEED, W + 2 * BLEED, H + 2 * BLEED),
         '<rect x="0" y="0" width="%s" height="%s" fill="none" stroke="#4a6301" stroke-width=".35"/>' % (W, H),
         '<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#4a6301" stroke-width=".25" stroke-dasharray="1.6 1.2"/>' % (SAFE, SAFE, W - 2 * SAFE, H - 2 * SAFE)]
    def span(x0, x1, y, label, below=False):
        t = y + (4.6 if below else -1.6)
        return ('<path d="M%s,%s V%s M%s,%s V%s M%s,%s H%s" stroke="#4a6301" stroke-width=".3" fill="none"/>' % (f(x0), f(y - 1.2), f(y + 1.2), f(x1), f(y - 1.2), f(y + 1.2), f(x0), f(y), f(x1))
                + K.text(label, (x0 + x1) / 2, t, 'middle', size=3.3, wght=600, fill='#4a6301'))
    z += [span(0, W, -7.5, '成品 %g × %g mm，四边各 2 mm 出血（红线）；虚线是 2.5 mm 安全线' % (W, H)),
          span(0, X_TAB, 30.5, '粘贴端 27', True), span(X_TAB, 150, 30.5, '成人手腕都会露在外面的一段（到约 150）', True), span(150, W, 30.5, '手腕细时会被粘贴端盖住一截，或成为多出来的尾巴', True), '</svg>']
    body = """<div class="col"><div class="h">三款</div>%s<div class="h" style="margin-top:60px">每款六个变体（妲猫猫的六个姿势，这里放大看 B 款）</div><div class="faces">%s</div>
<div class="h" style="margin-top:60px">尺寸和分区</div><div class="zones">%s</div></div>""" % (rows, faces, ''.join(z))
    css = """.col{position:absolute;left:300px;top:610px;width:%dpx}.h{font-size:54px;font-variation-settings:'wght' 700,'BEVL' 100;margin-bottom:26px}
.one{margin-bottom:34px}.strip{position:relative;overflow:hidden;box-shadow:0 0 0 3px rgba(74,99,1,.28)}.strip img{position:absolute;display:block}
.cap{font-size:38px;color:#4a6301;margin-top:14px;text-align:left}.cap b{color:#84b403;margin-right:22px;font-variation-settings:'wght' 700,'BEVL' 100}
.faces{display:flex;flex-wrap:wrap;gap:0 30px;width:%dpx}.faces .one{margin-bottom:26px}.zones{background:rgba(255,255,255,.55);border-radius:18px;padding:8px 0}""" % (bw, bw)
    K.preview_sheet('入场手环（杜邦纸） · %g × %g mm' % (W, H), body, os.path.join(OUT, '手环_总览%s.png' % ('_' + TAG if TAG else '')), OUT, w=3600, h=4060 - round((25 - H) * 12 * 3 + (25 - H) * 9.5 * 2), css=css, note='A 深绿 · B 主绿 · C 浅绿，每款六个变体 · 尺寸为常见规格')

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); os.makedirs(PRINT, exist_ok=True); fast = '--fast' in sys.argv; pngs = {}
    for letter, v in KINDS:
        for pose in POSES:
            svg, pw, ph = doc(v, pose=pose); p = os.path.join(PRINT, stem(letter, v, pose) + '（印刷）.png'); pngs[(letter, pose)] = p
            K.render_svg(svg, p, pw, ph, PRINT); Image.open(p).convert('RGB').save(p, dpi=(600, 600))
            open(p[:-4] + '.svg', 'w', encoding='utf-8').write(svg)
        if not fast: check(v, PRINT)                                    # lettering and the field are the same for every pose
    overview(pngs); print('ok', len(pngs))
