# -*- coding: utf-8 -*-
"""长沙大屏 · 长卷引擎（第二版：精细化）。规范见 ../设计规范.md。
一条固定高度、可无限延长的胶带：模块（人物 P / 字组 T / 竖条 V / 贴纸 S）是刚体、间隙是弹簧；屏幕 = 胶带上的窗口，太窄就折行。
单位：行高 = 100（≈ 合作自拍机品牌卡片的 mm，那边的零件直接复用，同一套线宽）。
    python3 cs.py 预览              # 六块屏 + 天府式长卷，出低清预览和总览
    python3 cs.py 国金 [高]          # 单块屏，可给预览高度（px）；不给就按原生分辨率
"""
import os, sys, math, re, json
ME = os.path.dirname(os.path.abspath(__file__)); WS = os.path.dirname(ME); ROOT = os.path.dirname(WS)
PAI = os.path.join(ROOT, '线下_合作自拍机品牌相框'); sys.path.insert(0, PAI)
import numpy as np, cv2
from PIL import Image
import pai_party_strip as PS
import e_title as ET
import grass_vec as GV
P, Q, K, CC, M3, PD = PS.P, PS.Q, PS.K, PS.CC, PS.M3, PS.PD
f = K.f
Image.MAX_IMAGE_PIXELS = None

CACHE = os.path.join(WS, '素材', '_缓存'); OUT = os.path.join(WS, '输出')
for d in (CACHE, OUT): os.makedirs(d, exist_ok=True)
CC.TMP = M3.TMP = CACHE
LIB = P.LIB; ART = LIB + '02插画/'; FLAT = LIB + '03平面素材/'
RH = 100.0                                   # 行高

# ---- 颜色（合作自拍机品牌贴纸派对那套） ------------------------------------------------------------------
G1, G2, G3 = '#5f9a0b', '#84b403', '#7fb51a'          # 深绿 / 主绿 / 标题浅绿
LIME, LIGHT, MINT, CREAM, YEL = '#cfe78c', '#e2ecc6', '#edf6d8', '#f7fce8', '#fbf3c8'
OUTL, HALO, SHC = PS.OUT, PS.HALO, PS.SHC
GOLD_F, GOLD_D, GOLD_S = PS.GOLD_F, PS.GOLD_D, ET.GOLD_S
FONT = K.FONT
_uid = [0]
CITY_EN = 'CHANGSHA'          # 底部跑马灯里的城市（shots_v2.set_city 会改它）

def uid(p='u'):
    _uid[0] += 1; return '%s%d' % (p, _uid[0])

def T(s, size, fill, wght=700, ls=0.0, **pos): return M3.T(s, size, fill, wght, ls, **pos)
def tr(x, y, rot=0, k=1, body=''): return '<g transform="translate(%s %s) rotate(%s) scale(%s)">%s</g>' % (f(x), f(y), f(rot), f(k), body)
def clip(d, body, id_=None):
    i = id_ or uid('c'); return '<clipPath id="%s"><path d="%s"/></clipPath><g clip-path="url(#%s)">%s</g>' % (i, d, i, body)
def sp(d, cx, cy, kx, ky, attrs):
    """把路径 d 绕 (cx, cy) 缩放 kx, ky 后画成一根线（内收一圈的细线用）"""
    return '<path d="%s" transform="translate(%s %s) scale(%s %s) translate(%s %s)" %s/>' % (d, f(cx), f(cy), f(kx), f(ky), f(-cx), f(-cy), attrs)
def rect_d(x0, y0, x1, y1): return 'M%s,%s H%s V%s H%s Z' % (f(x0), f(y0), f(x1), f(y1), f(x0))

# ---- 插画 ----------------------------------------------------------------------------------------
# 眼睛中点、头宽都是原图像素（放大细看量的）；背景和人物是同一张画布，同一个变换放进窗里就是原画
SRC = {
    'xl': dict(char=ART + '主视觉图原图/人物.png', bg=ART + '主视觉图原图/背景（含阴影）.png', eye=(3305, 935), head=940, size=(6299, 3543), bbox=(1165, 0, 4955, 3309)),
    'tt': dict(char=ART + '线下活动大屏原图/大屏229384984.png', bg=ART + '线下活动大屏原图/大屏22938948.png', eye=(3270, 1615), head=1560, size=(7680, 4320), bbox=(1014, 120, 6095, 4231)),
}
_ARR = {}
def _arr(path):
    if path not in _ARR: _ARR[path] = np.asarray(Image.open(path).convert('RGBA'))
    return _ARR[path]

def place_img(key, which, sc, ox, oy, crop_units=None):
    """把原图（人物或背景）按 sc（单位/原图像素）放到 (ox, oy)（原图左上角的位置）。crop_units=(x0,y0,x1,y1) 只取看得见的那块。返回 CC.placed 的 dict"""
    s = SRC[key]; arr = _arr(s[which]); H_, W_ = arr.shape[:2]
    if crop_units:
        x0, y0, x1, y1 = crop_units
        c = [max(0, int((x0 - ox) / sc)), max(0, int((y0 - oy) / sc)), min(W_, int(math.ceil((x1 - ox) / sc))), min(H_, int(math.ceil((y1 - oy) / sc)))]
        if c[2] <= c[0] or c[3] <= c[1]: return None
    else: c = [0, 0, W_, H_]
    return CC.placed('%s_%s_%s' % (key, which, uid('p')), arr, sc, ox + c[0] * sc, oy + c[1] * sc, c)

# ---- 贴纸画法 --------------------------------------------------------------------------------------
sticker = PS.sticker
def star(x, y, s, fill=GOLD_F, rot=0): return PS.star(x, y, s, fill, rot)
def soft_star(x, y, s, col='#fff6c6', op=.95): return PS.soft_star(x, y, s, col, op)
def sparkle(x, y, r, col=GOLD_S): return ET.sparkle(x, y, r, col)

def lib(rel, cx, cy, w, colour=None, rot=0, op=1): return PS.lib_svg(rel, cx, cy, w, colour, rot, op)[0]
def lib_st(rel, cx, cy, w, colour=None, rot=0): return PS.lib_sticker(rel, cx, cy, w, colour, rot)[0]

AIST = os.path.join(WS, '素材', 'AI贴纸（Codex生成，扁平）')
def png(name, cx, cy, w, rot=0, op=1):
    """Codex 生成的扁平透明底贴纸（素材/AI贴纸…，登记在 素材来源备注.md）：按宽 w 放到 (cx, cy)"""
    p_ = os.path.join(AIST, name + '.png'); im = Image.open(p_); h = w * im.height / im.width
    return '<g transform="translate(%s %s) rotate(%s)" opacity="%s"><image href="file://%s" x="%s" y="%s" width="%s" height="%s"/></g>' % (f(cx), f(cy), f(rot), f(op), p_, f(-w / 2), f(-h / 2), f(w), f(h))

def png_b(name, cx, base, w, rot=0):
    """同上，底边对齐 base（落地的草丛用）"""
    im = Image.open(os.path.join(AIST, name + '.png')); h = w * im.height / im.width
    return png(name, cx, base - h / 2, w, rot)

def paper_plane(x, y, s, rot=0):
    """纸飞机贴纸（照 Codex 旅行贴纸表 J2a）：两片机翼 + 中缝折痕。s = 机身长；坐标直接按 s 算（不用 scale，线宽才不跟着放大）"""
    P_ = lambda u, v: '%s,%s' % (f(u * s), f(v * s))
    shape = '<path d="M%s L%s L%s L%s Z"/>' % (P_(0, 0), P_(-1, -.36), P_(-.6, .02), P_(-.68, .32))
    inner = ('<path d="M%s L%s L%s Z" fill="%s"/>' % (P_(0, 0), P_(-.6, .02), P_(-.68, .32), LIME)
             + '<path d="M%s L%s" stroke="%s" stroke-width=".24" fill="none" stroke-linecap="round"/>' % (P_(0, 0), P_(-.6, .02), OUTL))
    return tr(x, y, rot, 1, sticker(shape, '#fbfdf0', inner, lw=.26, hw=.6))

def hot_air_balloon(x, y, s, rot=0, a=LIME, b='#fbfdf0'):
    """热气球贴纸（照 Codex J2a）：球囊（上圆下收）两色竖条 + 下沿一道带 + 两根绳 + 小吊篮。s = 球囊宽"""
    r = s / 2
    env = 'M0,%s C%s,%s %s,%s %s,%s A%s,%s 0 1 1 %s,%s C%s,%s %s,%s 0,%s Z' % (f(r * 1.5), f(-r * .35), f(r * 1.3), f(-r), f(r * .6), f(-r), f(0), f(r), f(r), f(r), f(0), f(r), f(r * .6), f(r * .35), f(r * 1.3), f(r * 1.5))
    cid = uid('hb')
    gores = ''.join('<path d="M%s,%s Q%s,%s %s,%s L%s,%s Q%s,%s %s,%s Z" fill="%s"/>' % (f(-r * k), f(-r * 1.1), f(-r * k * 1.6), f(r * .4), f(-r * k * .25), f(r * 1.6),
               f(r * k * .25), f(r * 1.6), f(r * k * 1.6), f(r * .4), f(r * k), f(-r * 1.1), a) for k in (.36,)) + \
            ''.join('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(sx * r * .36), f(-r * 1.1), f(sx * r * .36 * 1.6), f(r * .4), f(sx * r * .09), f(r * 1.6), OUTL, f(.2)) for sx in (-1, 1))
    band = '<path d="M%s,%s Q0,%s %s,%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(-r * .56), f(r * .95), f(r * 1.08), f(r * .56), f(r * .95), GOLD_F, f(r * .16))
    body = sticker('<path d="%s"/>' % env, b, clip(env, gores + band, cid), lw=.24, hw=.55)
    ropes = ''.join('<path d="M%s,%s L%s,%s" stroke="%s" stroke-width=".2"/>' % (f(sx * r * .28), f(r * 1.42), f(sx * r * .2), f(r * 1.95), OUTL) for sx in (-1, 1))
    basket = sticker('<rect x="%s" y="%s" width="%s" height="%s" rx="%s"/>' % (f(-r * .26), f(r * 1.92), f(r * .52), f(r * .42), f(r * .08)), '#e8c98a', '', lw=.22, hw=.5)
    return tr(x, y, rot, 1, ropes + basket + body)

def dashed_path(d, col=G2, w=.32, dash=(1.1, .9), op=.9):
    return '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s" stroke-linecap="round" opacity="%s"/>' % (d, col, f(w), f(dash[0]), f(dash[1]), f(op))

def luggage_tag(cx, top, w, h, fill='#fbf6dc', band=G2, rot=0, string_to=None):
    """行李牌：上端两角切掉、一个孔，外圈色带 + 内细线；string_to = 绳子另一头（相对牌子坐标）"""
    c = w * .26
    d = 'M%s,%s L%s,%s L%s,%s L%s,%s L%s,%s L%s,%s Z' % (f(-w / 2 + c), f(0), f(w / 2 - c), f(0), f(w / 2), f(c), f(w / 2), f(h), f(-w / 2), f(h), f(-w / 2), f(c))
    inner = sp(d, 0, h / 2, (w / 2 - 1.1) / (w / 2), (h / 2 - 1.1) / (h / 2), 'fill="none" stroke="%s" stroke-width=".22" stroke-dasharray=".7 .5"' % band)
    hole = '<circle cx="0" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width=".22"/>' % (f(c * .75), f(w * .09), GOLD_S, OUTL)
    o = ''
    if string_to:
        sx, sy = string_to
        o += '<path d="M0,%s C%s,%s %s,%s %s,%s" fill="none" stroke="%s" stroke-width=".26" stroke-linecap="round"/>' % (f(c * .75), f(-w * .3), f(c * .75 - 4), f(sx), f(sy + 3), f(sx), f(sy), GOLD_S)
    body = sticker('<path d="%s"/>' % d, fill, inner + hole, lw=.26, hw=.6)
    return tr(cx, top, rot, 1, o + body)

def postmark(cx, cy, r, col=G2, op=.75, waves=True):
    """邮戳：双圆环 + 右边三道注销波浪线（素材库邮戳的做法，自己画成单根曲线）"""
    o = ['<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(cx), f(cy), f(rr), col, f(w)) for rr, w in ((r, r * .07), (r * .8, r * .035))]
    if waves:
        for k in (-1, 0, 1):
            y = cy + k * r * .32; x0 = cx + r * .55
            d = 'M%s,%s' % (f(x0), f(y)) + ''.join(' q%s,%s %s,0 q%s,%s %s,0' % (f(r * .25), f(-r * .16), f(r * .5), f(r * .25), f(r * .16), f(r * .5)) for _ in range(2))
            o.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (d, col, f(r * .06)))
    return '<g opacity="%s">%s</g>' % (f(op), ''.join(o))

def bunting(x0, x1, y, sag, n, cols=(LIME, '#fbfdf0', GOLD_F, '#ffd6dc', '#fbfdf0')):
    """串旗：一根下垂的绳 + n 面三角旗（合作自拍机品牌串旗贴纸的画法）"""
    pt = lambda t: (x0 + (x1 - x0) * t, y + sag * 4 * t * (1 - t))
    o = ['<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width=".26"/>' % (f(x0), f(y), f((x0 + x1) / 2), f(y + 2 * sag), f(x1), f(y), GOLD_S)]
    fw = (x1 - x0) / n * .62
    for i in range(n):
        t = (i + .5) / n; cx, cy = pt(t); ang = math.degrees(math.atan2(sag * 4 * (1 - 2 * t), x1 - x0))
        tri = '<path d="M%s,0 L%s,0 L0,%s Z"/>' % (f(-fw / 2), f(fw / 2), f(fw * 1.05))
        o.append(tr(cx, cy, ang * .8, 1, sticker(tri, cols[i % len(cols)], '', lw=.22, hw=.45, shadow=False)))
    return ''.join(o)

# ---- 窗框 ------------------------------------------------------------------------------------------
def arch_d(cx, top, bottom, hw):
    r = hw
    return 'M%s,%s V%s A%s,%s 0 0 1 %s,%s V%s Z' % (f(cx - hw), f(bottom), f(top + r), f(r), f(r), f(cx + hw), f(top + r), f(bottom))

def circle_d(cx, cy, r): return 'M%s,%s a%s,%s 0 1 0 %s,0 a%s,%s 0 1 0 %s,0 Z' % (f(cx - r), f(cy), f(r), f(r), f(2 * r), f(r), f(r), f(-2 * r))

def cloud_d(cx, top, bottom, hw):
    """大瓣云窗（芙宁娜第二格）：上沿三瓣中间最大、两侧各两瓣，下边一直延到 bottom（藏在票带后面）"""
    q = (cx - hw, top, cx + hw, bottom + 30)
    return Q.cloud(q, L=hw * .62)

def window(kind, cx, top, bottom, hw, band=CREAM, line='#a9d04a', crest=True):
    """窗：返回 (外形 d, 框 svg（画在窗里内容的上面）, 顶饰 svg)。框 = 奶白色带（外沿一道细绿线）+ 往里一道细线 + 一圈虚线"""
    if kind == 'arch': d = arch_d(cx, top, bottom, hw)
    elif kind == 'port': d = circle_d(cx, (top + bottom) / 2, hw)
    elif kind == 'cloud': d = cloud_d(cx, top, bottom, hw)
    else: d = Q.ticket((cx - hw, top, cx + hw, bottom), r=hw * .16)
    if kind == 'port':
        cy = (top + bottom) / 2
        rim = ('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(cx), f(cy), f(hw + 2.2), HALO, f(4.4 + .9))
               + '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="4.4"/>' % (f(cx), f(cy), f(hw + 2.2), '#eef6d4')
               + '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width=".32"/>' % (f(cx), f(cy), f(hw + 4.4), '#8cc63f')
               + '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width=".26"/>' % (f(cx), f(cy), f(hw), line)
               + '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width=".22" stroke-dasharray=".8 .6"/>' % (f(cx), f(cy), f(hw + 2.2), '#bcdc76')
               + ''.join('<circle cx="%s" cy="%s" r=".62" fill="%s" stroke="%s" stroke-width=".2"/>' % (f(cx + (hw + 2.2) * math.cos(a)), f(cy + (hw + 2.2) * math.sin(a)), GOLD_F, GOLD_D)
                         for a in [math.radians(45 + 90 * i) for i in range(4)]))
        return d, rim, ''
    rim = ('<path d="%s" fill="none" stroke="%s" stroke-width="5.2" stroke-linejoin="round"/>' % (d, HALO)
           + '<path d="%s" fill="none" stroke="%s" stroke-width="4.2" stroke-linejoin="round"/>' % (d, band)
           + sp(d, cx, (top + bottom) / 2, (hw + 2.15) / hw, 1 + 4.3 / (bottom - top), 'fill="none" stroke="#8cc63f" stroke-width=".3"')
           + '<path d="%s" fill="none" stroke="%s" stroke-width=".26"/>' % (d, line)
           + sp(d, cx, (top + bottom) / 2, (hw + 1.05) / hw, 1 + 2.1 / (bottom - top), 'fill="none" stroke="#bcdc76" stroke-width=".22" stroke-dasharray=".8 .6"'))
    cr = ''
    if crest:
        cy = top - 3.2
        cr = (PS.scroll_curl(cx + 4.2, cy + 1.2, 1.4, HALO, .3) + PS.mirror(PS.scroll_curl(cx + 4.2, cy + 1.2, 1.4, HALO, .3), cx)
              + PS.leaf(cx - .5, cy + .4, 4.6, -150) + PS.leaf(cx + .5, cy + .4, 4.6, -30) + star(cx, cy + .2, 3.6))
    return d, rim, cr

# ---- 人物模块（第三版：照灰模的尺度放大，从底边裁；后面垫一个超大的形） ------------------------------------------
# eye：眼线高；head：头宽；back：背后大形的种类
CROPS = {
    'P_tt_face': dict(src='tt', eye=50.0, head=70.0, back='circle', dx=0.0),
    'P_xl_face': dict(src='xl', eye=54.0, head=62.0, back='arch', dx=0.0),
    'P_tt_half': dict(src='tt', eye=47.0, head=58.0, back='cloud', dx=-12.0),
    'P_xl_full': dict(src='xl', full=True, top=-9.0, height=140.0, back='sun', dx=8.0),
}

def figure(pl, outline=True):
    """抠图贴纸化：平涂影子 + 深绿细边 + 奶白粗边 + 原图"""
    sh = CC.img(CC.shifted(CC.flat_shape(pl, SHC, grow=1.2, tag='sh'), 1.3, 1.5))
    o = '<g opacity=".2">%s</g>' % sh
    if outline: o += CC.img(CC.flat_shape(pl, OUTL, grow=1.55, tag='ol'))
    return o + CC.img(CC.flat_shape(pl, HALO, grow=1.15, tag='halo')) + CC.img(pl)

def backdrop(kind, cx, w):
    """人物背后的超大形：比人物还大、被上下边裁掉；形里一层很淡的纹样 + 两道细线"""
    if kind == 'circle':
        r = 58.0; cy = 52.0; d = circle_d(cx, cy, r)
        lines = ('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#f3f9e2" stroke-width=".5" opacity=".8"/>' % (f(cx), f(cy), f(r - 3.2))
                 + '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#f3f9e2" stroke-width=".32" stroke-dasharray="1 .8" opacity=".8"/>' % (f(cx), f(cy), f(r - 5.4)))
        pat = '<g fill="#cde697">%s</g>' % CC.halftone(cx - r, cy, cx + r, cy + r, 2.6, .85, lambda x, y: max(0, (y - cy) / r) ** 1.1, '#dcefb0')
        ticks = ''.join('<path d="M%s,%s L%s,%s" stroke="%s" stroke-width=".55" stroke-linecap="round"/>' % (
            f(cx + (r + 2.2) * math.cos(a_)), f(cy + (r + 2.2) * math.sin(a_)), f(cx + (r + 5.2) * math.cos(a_)), f(cy + (r + 5.2) * math.sin(a_)), '#fbfdf0')
            for a_ in [math.radians(-90 + i * 9) for i in range(40)])
        return '<g opacity=".7">%s</g>' % ticks + '<path d="%s" fill="#dcefb0" stroke="#f3f9e2" stroke-width=".8"/>' % d + clip(d, pat) + lines
    if kind == 'arch':
        hw = w * .46; top = 7.0; d = arch_d(cx, top, RH + 10, hw)
        inner = sp(d, cx, (top + RH + 10) / 2, 1 - 5.0 / (2 * hw), 1 - 5.0 / (RH + 3), 'fill="none" stroke="#b9da70" stroke-width=".4"')
        dash = sp(d, cx, (top + RH + 10) / 2, 1 - 8.4 / (2 * hw), 1 - 8.4 / (RH + 3), 'fill="none" stroke="#cfe6a0" stroke-width=".32" stroke-dasharray="1 .8"')
        pat = '<path d="%s" fill="#d6eba8" opacity=".7"/>' % K.pattern(cx - hw, top, cx + hw, RH + 10, 8.0, cx=cx)
        return '<path d="%s" fill="#e3f2bd" stroke="#f3f9e2" stroke-width=".8"/>' % d + clip(d, pat) + inner + dash
    if kind == 'cloud':
        hw = w * .5; q = (cx - hw, 10.0, cx + hw, RH + 30); d = Q.cloud(q, L=hw * .5)
        pat = '<g fill="#cde697">%s</g>' % ''.join('<circle cx="%s" cy="%s" r=".55"/>' % (f(x), f(y)) for y in np.arange(14, RH, 4.4) for x in np.arange(cx - hw, cx + hw, 4.4))
        return '<path d="%s" fill="#dcefb0" stroke="#f3f9e2" stroke-width=".8"/>' % d + ('' if CALM else clip(d, pat)) + sp(d, cx, 60, 1 - 4.5 / (2 * hw), 1 - 4.5 / 120, 'fill="none" stroke="#c4e083" stroke-width=".4" stroke-dasharray="1 .8"')
    if kind == 'sun':          # 第二版：A 的邮戳圆 → B 的太阳 → C 里旅行箱背后的这个圆（同一个东西贯穿三镜）
        r = min(w * .34, 38.0); cy = 44.0
        tid = uid('sr'); rr = r + 5.2
        dd = 'M%s,%s a%s,%s 0 1 1 %s,0 a%s,%s 0 1 1 %s,0' % (f(cx - rr), f(cy), f(rr), f(rr), f(2 * rr), f(rr), f(rr), f(-2 * rr))
        txt = ('<path id="%s" d="%s" fill="none" transform="rotate(90 %s %s)"/>' % (tid, dd, f(cx), f(cy))
               + '<text style="font-family:%s;font-size:4.2px;font-variation-settings:\'wght\' 800,\'BEVL\' 100;letter-spacing:.9px;fill:#d9c46a"><textPath href="#%s">NAHIDA\'S BIRTHDAY ✦ 2026.10.27 ✦ HAPPY BIRTHDAY ✦ %s ✦ </textPath></text>' % (FONT, tid, CITY_EN))          # 10-24：原来写死 CHANGSHA，超宽屏的 C 里露出「GSHA」
        return ('<circle cx="%s" cy="%s" r="%s" fill="#f8f4d6"/>' % (f(cx), f(cy), f(r))
                + clip(circle_d(cx, cy, r), '<g fill="#efe6b4">%s</g>' % CC.halftone(cx - r, cy, cx + r, cy + r, 2.6, .85, lambda x, y: max(0, (y - cy) / r) ** 1.2, '#f4e6a2'))
                + '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#efe0a0" stroke-width=".9"/>' % (f(cx), f(cy), f(r + 2.2)) + txt)
    if kind == 'stamp':
        hw = w * .4; d = Q.stamp((cx - hw, 9.0, cx + hw, RH + 14), n=11)
        body = ('<path d="%s" fill="#e8f4c6"/>' % d
                + '<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#b9da70" stroke-width=".45"/>' % (f(cx - hw + 4.6), f(13.6), f(2 * hw - 9.2), f(RH))
                + clip(d, '<g fill="#d6eba8">%s</g>' % CC.halftone(cx - hw, 40, cx + hw, RH + 10, 2.4, .8, lambda x, y: max(0, (y - 40) / 60) ** 1.2, '#e6f3c6'))
                + postmark(cx + hw * .5, 26, 9.5, '#b9da70', .9))
        return '<g transform="rotate(-5 %s 55)">%s</g>' % (f(cx), '<path d="%s" fill="none" stroke="#f3f9e2" stroke-width="1.2"/>' % d + body)
    return ''

try:          # 量字缓存：M3 的缓存文件存在但 import 时没读进内存，每次运行都重新开 Chrome 量所有字（10-23 地标子会话查到）
    if os.path.exists(M3._INKF): M3._INK.update(json.load(open(M3._INKF, encoding='utf-8')))
except Exception: pass

SEQ = {}          # 导出动效时填：{'xl': (序列文件夹名, 位置.json)}，人物换成烘好的摇摆序列帧（引擎/bake_figure.py）
def seq_figure(key, sc, ox, oy):
    """用序列帧第 0 帧占位（Remotion 逐帧换成第 n 帧）；sc = 单位 / 原图 px，(ox, oy) = 原图左上角的位置"""
    name, meta = SEQ[key]; b = meta['box']
    return '<image href="@@SEQ@@%s/0000.png" x="%s" y="%s" width="%s" height="%s" preserveAspectRatio="none"/>' % (
        name, f(ox + b[0] * sc), f(oy + b[1] * sc), f((b[2] - b[0]) * sc), f((b[3] - b[1]) * sc))

def person(m, cx, w):
    """返回 (背后大形, 人物)"""
    c = CROPS[m]; s = SRC[c['src']]
    if c.get('full'):
        x0, y0, x1, y1 = s['bbox']; sc = c['height'] / (y1 - y0)
        ox = cx + c['dx'] - (x0 + x1) / 2 * sc; oy = c['top'] - y0 * sc
    else:
        sc = c['head'] / s['head']; ex, ey = s['eye']; ox = cx + c['dx'] - ex * sc; oy = c['eye'] - ey * sc
    if c['src'] in SEQ: return backdrop(c['back'], cx + c['dx'], w), seq_figure(c['src'], sc, ox, oy)          # 背后的大形跟人物对齐
    pl = place_img(c['src'], 'char', sc, ox, oy, (cx - 1.6 * w, -RH - 60, cx + 1.6 * w, RH + 40))          # 上下多留：入场时会上下挪
    return backdrop(c['back'], cx + c['dx'], w), figure(pl)

# ---- 字（第三版：直接压在色面上做大；字效 = 两色 + 奶白粗边 + 深绿细边 + 错开的平涂影） ----------------------------------
def txt(ch, x, base, size, fill, wght=900, extra=''):
    return '<text x="%s" y="%s" style="font-family:%s;font-size:%spx;font-variation-settings:\'wght\' %d,\'BEVL\' 100;fill:%s%s">%s</text>' % (f(x), f(base), FONT, f(size), wght, fill, extra, ch)

def glyph_w(ch, size, wght=900):
    l, r, t_, b = M3.inkm(ch, wght, 0); return l * size, (r - l) * size

def big_text(text, size, x_left, base, cols=(G1, G2), ring=HALO, ring_w=None, edge=OUTL, shadow=True, wght=900, ls=.03):
    """逐字排的大字：每个字换色，外面一圈奶白粗边、再一道深绿细边，后面一层错开的平涂影。返回 (svg, 右边 x)"""
    rw = ring_w if ring_w is not None else size * .16
    passes = {'sh': [], 'edge': [], 'ring': [], 'fill': []}; x = x_left
    for i, ch in enumerate(text):
        l, w_ = glyph_w(ch, size, wght); gx = x - l
        if ch in '，。':
            w_ += size * .1
        if shadow: passes['sh'].append(txt(ch, gx + size * .05, base + size * .06, size, SHC, wght, ';stroke:%s;stroke-width:%spx;stroke-linejoin:round' % (SHC, f(rw * 2 + size * .05))))
        if edge: passes['edge'].append(txt(ch, gx, base, size, edge, wght, ';stroke:%s;stroke-width:%spx;stroke-linejoin:round' % (edge, f(rw * 2 + size * .05))))
        if ring: passes['ring'].append(txt(ch, gx, base, size, ring, wght, ';stroke:%s;stroke-width:%spx;stroke-linejoin:round' % (ring, f(rw * 2))))
        passes['fill'].append(txt(ch, gx, base, size, cols[i % len(cols)] if ch not in '，。' else cols[0], wght))
        x += w_ + size * ls
    return ('<g opacity=".28">%s</g>' % ''.join(passes['sh']) if shadow else '') + ''.join(passes['edge']) + ''.join(passes['ring']) + ''.join(passes['fill']), x - size * ls

def big_text_w(text, size, wght=900, ls=.03):
    return sum(glyph_w(c, size, wght)[1] + (size * .1 if c in '，。' else 0) for c in text) + size * ls * (len(text) - 1)

def big_text_c(text, size, cx, base, **kw):
    return big_text(text, size, cx - big_text_w(text, size, kw.get('wght', 900), kw.get('ls', .03)) / 2, base, **kw)[0]

def caps(text, size, col, ls=.3, **pos): return T(text, size, col, 800, ls, **pos)

def arc_caps(text, cx, cy, R, size, col=G2, wght=800, ls=.32, up=True):
    """沿弧排的小英文（拉开字距）"""
    ws = [(M3.inkm(c, wght, 0)[1] - M3.inkm(c, wght, 0)[0]) * size if c != ' ' else size * .35 for c in text]
    tot = sum(ws) + size * ls * (len(text) - 1); ang = tot / R; a = -math.pi / 2 - ang / 2 if up else math.pi / 2 + ang / 2
    o = []
    for c, w in zip(text, ws):
        mid = a + (w / 2) / R * (1 if up else -1); x, y = cx + R * math.cos(mid), cy + R * math.sin(mid)
        rot = math.degrees(mid) + (90 if up else -90)
        if c != ' ': o.append('<g transform="translate(%s %s) rotate(%s)">%s</g>' % (f(x), f(y), f(rot), T(c, size, col, wght, 0, cx=0, cy=0)[0]))
        a += (w + size * ls) / R * (1 if up else -1)
    return ''.join(o), tot

def lockup_title(cx, w, dark):
    """主标题：用户的手写字放大到撑满行高（不进底板）+ 奶白粗边 + 深绿细边；上面金色花体（带奶白晕），下面日期丝带"""
    k = min(w * .94 / 1073, 50.0 / 560); top = 21.0 + max(0, (50.0 - 560 * k) * .5)
    lt, box = PS.title_chars(cx, top, k, cols=(G1, G2), shadow=HALO, sh=(0, 0))
    ring = K.ring_copy(lt, HALO, 3.4); edge = K.ring_copy(lt, OUTL, 4.4); shadow = K.ring_copy(lt, SHC, 4.4)
    o = ['<g opacity=".25" transform="translate(1.1 1.4)">%s</g>' % shadow, edge, ring, lt]
    sw = w * .62; sc_, sh_ = ET.script(cx, 0, sw)
    sy = box[1] - sh_ * .78
    scr = '<g transform="translate(0 %s)">%s</g>' % (f(sy), sc_)
    o.insert(0, '<g transform="translate(0 %s)">%s</g>' % (f(sy), K.ring_copy(sc_, HALO, 2.0)))
    o.append(scr)
    o.append(ET.ribbon(cx, min(box[3] + 6.0, 82.5), w * .6, P.DATE, 3.4, FONT))
    o.append(sparkle(box[0] - 2, box[1] + 4, 2.2) + sparkle(box[2] + 3, box[1] + 10, 1.6) + sparkle(box[2] + 1, box[3] - 6, 2.4, '#fbfdf0'))
    return ''.join(o)

_TSVG = None
def _glyph(ch):
    """用户手写标题字里某一个字的路径组（去掉填色）"""
    global _TSVG
    if _TSVG is None: _TSVG = open(FLAT + '艺术字/纳西妲生日快乐（矢量）.svg', encoding='utf-8').read()
    S = _TSVG
    if '<g id="%s"' % ch not in S: g = re.search(r'<path[^>]*\sid="%s"[^>]*/>' % ch, S).group(0)
    else:
        i = S.index('<g id="%s"' % ch); depth = 0
        for mm in re.finditer(r'<g\b|</g>', S[i:]):
            depth += 1 if mm.group() == '<g' else -1
            if depth == 0: g = S[i:i + mm.end()]; break
    return re.sub(r'\sfill="[^"]*"', '', g)

def lockup_title_parts(cx, w, dark):
    """主标题的部件表：[(角色, svg, 锚点 x, 锚点 y, 序号)]。静帧把它们按顺序叠起来，和 lockup_title 一样"""
    k = min(w * .94 / 1073, 50.0 / 560); top = 21.0 + max(0, (50.0 - 560 * k) * .5)
    X0, Y0 = cx - 866.5 * k, top - 171 * k; t = 'translate(%s %s) scale(%.6f)' % (f(X0), f(Y0), k)
    chars = ['纳', '西', '妲', '生', '日', '快', '乐']
    # 每个字的大致中心（原图单位，按字形分组的位置量的；动效只用它当缩放中心）
    cen = {'纳': (420, 330), '西': (640, 330), '妲': (860, 330), '生': (520, 610), '日': (740, 610), '快': (950, 610), '乐': (1180, 610)}
    parts = []
    gs = [('<g transform="%s" fill="%s">%s</g>' % (t, (G1, G2)[i % 2], _glyph(c))) for i, c in enumerate(chars)]
    for layer, fn in (('sh', lambda g: '<g opacity=".25" transform="translate(1.1 1.4)">%s</g>' % K.ring_copy(g, SHC, 4.4)), ('edge', lambda g: K.ring_copy(g, OUTL, 4.4)),
                      ('ring', lambda g: K.ring_copy(g, HALO, 3.4)), ('fill', lambda g: g)):
        for i, c in enumerate(chars):
            parts.append(('title_char', fn(gs[i]), X0 + cen[c][0] * k, Y0 + cen[c][1] * k, i))
    box = (X0 + 311 * k, Y0 + 171 * k, X0 + 1384 * k, Y0 + 731 * k)
    sw = w * .62; sc_, sh_ = ET.script(cx, 0, sw); sy = box[1] - sh_ * .78
    parts.insert(0, ('title_script', '<g transform="translate(0 %s)">%s</g>' % (f(sy), K.ring_copy(sc_, HALO, 2.0)) + '<g transform="translate(0 %s)">%s</g>' % (f(sy), sc_), cx, sy + sh_ / 2, 0))
    ry = min(box[3] + 6.0, 82.5)
    parts.append(('title_ribbon', ET.ribbon(cx, ry, w * .6, P.DATE, 3.4, FONT), cx, ry, 0))
    parts.append(('sparkle', sparkle(box[0] - 2, box[1] + 4, 2.2), box[0] - 2, box[1] + 4, 0))
    parts.append(('sparkle', sparkle(box[2] + 3, box[1] + 10, 1.6), box[2] + 3, box[1] + 10, 1))
    parts.append(('sparkle', sparkle(box[2] + 1, box[3] - 6, 2.4, '#fbfdf0'), box[2] + 1, box[3] - 6, 2))
    return parts

def ticket_stub(cx, cy, w, h, rot=0):
    """小票根贴纸：四角凹 + 一侧齿孔，里面纸飞机 + ADMIT ONE"""
    r = w * .16; d = Q.ticket((-w / 2, -h / 2, w / 2, h / 2), r=r)
    inner = (sp(d, 0, 0, 1 - 2.4 / w, 1 - 2.4 / h, 'fill="none" stroke="#b9da70" stroke-width=".3" stroke-dasharray=".8 .6"')
             + paper_plane(w * .2, -h * .12, w * .62, -16) + T('ADMIT', w * .13, G2, 800, .2, cx=0, cy=h * .2)[0] + T('ONE', w * .13, G2, 800, .2, cx=0, cy=h * .34)[0])
    return tr(cx, cy, rot, 1, sticker('<path d="%s"/>' % d, '#fbf3c8', inner, lw=.28, hw=.7))

def lockup_slogan(cx, w, dark):
    """标语：「这一次，」两色大字 + 「在现实里与你相约」压在一块斜放的深绿色块上（奶白字）+ 小英文 + 票根贴纸 + 纸飞机航迹"""
    o = []
    s2 = (w * .8) / big_text_w('在现实里与你相约', 1, 900, .02); s1 = s2 * 1.18
    bx0, bx1 = cx - w * .45, cx + w * .45; by0, by1 = 55.0, 55.0 + s2 * 1.32
    blk = '<g transform="rotate(-2.5 %s %s)">%s%s%s</g>' % (f(cx), f((by0 + by1) / 2),
        '<rect x="%s" y="%s" width="%s" height="%s" rx="1.6" fill="%s"/>' % (f(bx0 + 2.2), f(by0 + 2.4), f(bx1 - bx0), f(by1 - by0), LIME),
        '<rect x="%s" y="%s" width="%s" height="%s" rx="1.6" fill="%s" stroke="%s" stroke-width="1.0"/>' % (f(bx0), f(by0), f(bx1 - bx0), f(by1 - by0), G1, HALO),
        big_text_c('在现实里与你相约', s2, cx, by0 + (by1 - by0) * .5 + s2 * .36, cols=('#fbfdf0', '#e9f6c4'), ring=None, edge=None, shadow=False, ls=.02))
    o.append(ticket_stub(bx1 + 4, by0 - 6, 24, 36, 8))
    o.append(blk)
    o.append(big_text_c('这一次，', s1, cx - w * .1, by0 - 5.0, cols=(G1, G2) if not dark else ('#fbfdf0', '#f3fae0'), ring=HALO if not dark else G1, edge=OUTL if not dark else HALO))
    en_col = G1 if not dark else '#fbfdf0'
    o.append(caps('SEE YOU IN REALITY', s2 * .2, en_col, .45, cx=cx - w * .1, bottom=by0 - s1 - 2.2)[0])
    o.append(star(bx0 - 3, by0 - s1 * .5, 5.0) + sparkle(cx + w * .3, by0 - s1 * .8, 1.8, '#fbfdf0'))
    o.append(dashed_path('M%s,%s C%s,%s %s,%s %s,%s' % (f(bx0 - 6), f(by1 + 8), f(bx0 + 10), f(by1 + 14), f(cx), f(by1 + 6), f(cx + w * .2), f(by1 + 9)), '#fbfdf0' if dark else G2, .5, (1.4, 1.1)))
    return ''.join(o)

def lockup_date(cx, w, dark):
    """日期：大邮戳（双圆环 + 环字 + 注销波浪线），10.27 大数字压出圆环；2026 丝带；左上斜压一张邮票"""
    R = min(w * .4, 42); cy = 49.0; o = []; cx = cx - R * .22
    for k_ in range(3):
        y = cy - R * .36 + k_ * R * .32; x0 = cx + R * .7
        dd = 'M%s,%s' % (f(x0), f(y)) + ' q%s,%s %s,0 q%s,%s %s,0' % (f(R * .12), f(-R * .08), f(R * .24), f(R * .12), f(R * .08), f(R * .24))
        o.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (dd, HALO, f(R * .05 + 1.6)))
        o.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (dd, G1, f(R * .05)))
    o.append('<circle cx="%s" cy="%s" r="%s" fill="#fbfdf0" stroke="%s" stroke-width="2.4"/>' % (f(cx), f(cy), f(R), HALO))
    o.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(cx), f(cy), f(R - 1.8), G1, f(R * .04)))
    o.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(cx), f(cy), f(R * .72), G2, f(R * .022)))
    o.append(arc_caps("NAHIDA'S BIRTHDAY", cx, cy, R * .86, R * .1, G1, 800, .26)[0] + arc_caps('HAPPY BIRTHDAY', cx, cy, R * .86, R * .1, G1, 800, .26, up=False)[0])
    for a in (180, 0): o.append(star(cx + R * .86 * math.cos(math.radians(a)), cy, R * .11))
    size = R * .86
    o.append(big_text_c('10.27', size, cx, cy + size * .34, cols=(G1, G2), ls=-.01))
    o.append(ET.ribbon(cx, cy + R * .66, R * 1.1, '2026', R * .14, FONT))
    o.append(tr(cx - R * .82, cy - R * .74, -12, 1, sticker('<rect x="%s" y="%s" width="%s" height="%s" rx=".4"/>' % (f(-R * .22), f(-R * .27), f(R * .44), f(R * .54)), '#fbfdf0',
             '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(-R * .16), f(-R * .21), f(R * .32), f(R * .42), LIGHT) + PS.leaf(0, 0, R * .32, -60), lw=.26, hw=.65)))
    o.append(sparkle(cx + R * .98, cy + R * .78, R * .08, '#fbfdf0'))
    return ''.join(o)

def lockup_hb_sign(cx, w, dark):
    """气泡字 HAPPY BIRTHDAY（沿弧、放大）+ 细绳吊着的卷边挂牌（活动名）"""
    o = []; size = w * .155; top = 1.0
    aw = PS.arc_word('HAPPY', cx, top + w * .56, w * .4, size, -90 - 24, 12) + PS.arc_word('BIRTHDAY', cx, top + w * .74, w * .4, size * .9, -90 - 38, 10.8)
    if not dark: aw = aw.replace('fill:#f3fae0', 'fill:%s' % G2).replace('stroke:%s;stroke-width:.9px' % OUTL, 'stroke:%s;stroke-width:.9px' % G1)
    o.append(aw)
    sy = 69.0; sh_ = 18.0; sw = w * .92
    for sx in (cx - sw * .34, cx + sw * .34): o.append('<path d="M%s,%s V%s" stroke="%s" stroke-width=".4"/>' % (f(sx), f(sy - 12), f(sy + 1), GOLD_S))
    pl = 'M%s,%s Q%s,%s %s,%s L%s,%s Q%s,%s %s,%s Z' % (f(cx - sw / 2), f(sy), f(cx), f(sy - 2.4), f(cx + sw / 2), f(sy), f(cx + sw / 2), f(sy + sh_), f(cx), f(sy + sh_ - 2.4), f(cx - sw / 2), f(sy + sh_))
    o.append(sticker('<path d="%s"/>' % pl, G1, sp(pl, cx, sy + sh_ / 2, 1 - 3.0 / sw, 1 - 3.0 / sh_, 'fill="none" stroke="%s" stroke-width=".35" stroke-dasharray="1 .7"' % LIME), lw=.3, hw=.8))
    for sx in (cx - sw * .34, cx + sw * .34): o.append('<circle cx="%s" cy="%s" r="1.0" fill="%s" stroke="%s" stroke-width=".25"/>' % (f(sx), f(sy + 1.2), GOLD_F, GOLD_D))
    o.append(caps('THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026', sh_ * .13, LIME, .22, cx=cx, cy=sy + sh_ * .3)[0])
    o.append(T('「旅叶知微」第四届纳西妲生日会', sh_ * .3, '#fbfdf0', 900, .03, cx=cx, cy=sy + sh_ * .64)[0])
    o.append(sparkle(cx - sw * .55, sy + sh_ * .2, 1.8, '#fbfdf0') + star(cx + sw * .53, sy - 2, 5.0))
    return ''.join(o)

def lockup_tag(cx, w, dark):
    """竖条：NAHIDA 行李牌，细绳挂到顶上的绳子"""
    h = 76.0; tw = 25.0; top = 13.0
    o = [luggage_tag(cx, top, tw, h, string_to=(0, RAIL_Y - top))]
    size = 8.2; y = top + 12.5
    for i, ch in enumerate('NAHIDA'):
        o.append(T(ch, size, (G1, G2)[i % 2], 900, 0, cx=cx, top=y)[0]); y += size * 1.04
    o.append(lib('图标图形/贴纸小图标-四叶草.svg', cx, top + h - 6, tw * .42))
    return ''.join(o)

# ---- 模块表 ----------------------------------------------------------------------------------------
M = {
    'T_title': dict(k='T', w=118, tag='主标题'),
    'P_xl_full': dict(k='P', w=146, tag='旅行箱全身'),
    'V_tag': dict(k='V', w=30, tag='行李牌'),
    'T_slogan': dict(k='T', w=190, tag='标语'),
    'P_xl_face': dict(k='P', w=130, tag='旅行箱特写'),
    'S_emo': dict(k='S', w=62, tag='表情贴纸'),
    'T_date': dict(k='T', w=112, tag='日期邮戳'),
    'P_tt_face': dict(k='P', w=140, tag='抬头特写'),
    'T_hb': dict(k='T', w=140, tag='气泡字挂牌'),
    'P_tt_half': dict(k='P', w=160, tag='抬头半身'),
}
TAPE = ['T_title', 'P_xl_full', 'V_tag', 'T_slogan', 'P_xl_face', 'S_emo', 'T_date', 'P_tt_face', 'T_hb', 'P_tt_half']
SC = {'T': (.72, 1.08), 'P': (.62, 1.25), 'V': (1, 1.2), 'S': (.85, 1.25)}

def grange(a, b):
    ka, kb = M[a]['k'], M[b]['k']
    if {ka, kb} == {'P', 'T'}: return (-34, 8)
    return (2, 22)

def fit_row(mods, rr):
    ws = [M[m]['w'] for m in mods]
    lo = sum(w * SC[M[m]['k']][0] for m, w in zip(mods, ws)); hi = sum(w * SC[M[m]['k']][1] for m, w in zip(mods, ws))
    gs = [grange(a, b) for a, b in zip(mods, mods[1:])]; edge = (0, 22)
    lo += sum(g[0] for g in gs) + 2 * edge[0]; hi += sum(g[1] for g in gs) + 2 * edge[1]
    nom = sum(ws) + sum((g[0] + g[1]) / 2 * .5 for g in gs) + 2 * 6
    if not (lo <= rr <= hi): return None
    t = (rr - lo) / (hi - lo); tn = (nom - lo) / (hi - lo)
    xs = []; x = edge[0] + (edge[1] - edge[0]) * t
    for i, m in enumerate(mods):
        a, b = SC[M[m]['k']]; w = ws[i] * (a + (b - a) * t); xs.append((x, w)); x += w
        if i < len(gs): x += gs[i][0] + (gs[i][1] - gs[i][0]) * t
    return abs(t - tn), xs

def _pen_window(mods_all, rr_total):
    pen = 0
    if 'T_title' not in mods_all: pen += 5
    srcs = {CROPS[m]['src'] for m in mods_all if m in CROPS}
    if not srcs: pen += 6
    if rr_total >= 240: pen += 3 * (('xl' not in srcs) + ('tt' not in srcs))
    return pen

def solve(W, H):
    """单行：所有起点 × 所有长度一起比（整窗的罚分算进去）；多行：逐行贪心"""
    n = 1
    while W / (H / n) < 1.5: n += 1
    rr = W / (H / n) * RH; best = None
    for s in range(len(TAPE)):
        idx = s; rows = []; pen = 0; ok = True
        for r in range(n):
            cands = []
            for k in range(1, 3 * len(TAPE) + 1):
                mods = [TAPE[(idx + j) % len(TAPE)] for j in range(k)]
                fr = fit_row(mods, rr)
                if not fr: continue
                sc = fr[0] + (2 if not any(M[m]['k'] == 'P' for m in mods) else 0) + (2 if not any(M[m]['k'] == 'T' for m in mods) else 0)
                sc += sum(.6 for e in (M[mods[0]]['k'], M[mods[-1]]['k']) if e in 'VS')
                if n == 1: sc += _pen_window(mods, rr)
                cands.append((sc, mods, fr[1], k))
            if not cands: ok = False; break
            sc, mods, xs_, k = min(cands, key=lambda c: c[0])
            pen += sc; rows.append((mods, xs_, idx)); idx += k
        if not ok: continue
        if n > 1: pen += _pen_window([m for r in rows for m in r[0]], n * rr)
        if best is None or pen < best[0]: best = (pen, rows)
    return n, rr, best[1]

# ---- 段底（第三版：饱和的主绿 / 深绿和浅色段交替，同色调巨型字） ---------------------------------------------
# 绿色分远中近：段底是"远"（两端最深、字段最浅），背后大形是"中"，人物和字是"近"
BAND = {
    'deep': dict(fill='#78ad0f', dark=True, pat='halftone', giant='NAHIDA', gcol='#83b71a', ht='#6da10a'),
    'main': dict(fill='#8dc01e', dark=True, pat='stripes', giant='NAHIDA', gcol='#98c92c'),
    'light': dict(fill='#eef6d8', dark=False, pat='ogee', giant='NAHIDA', gcol='#e6f1cb', glow=True),
    'lime': dict(fill='#dbeeab', dark=False, pat='dots', giant='1027', gcol='#e4f2bb', glow=True),
}
def band_kind(mods_in, edge_i):
    """这一段里有什么：有主标题 / 日期 → 最浅；有标语 / 气泡字 → 浅绿；只有竖条、贴纸 → 中绿；两端没有字的段 → 深绿"""
    if any(m in ('T_title', 'T_date') for m in mods_in): return 'light'
    if any(M[m]['k'] == 'T' for m in mods_in): return 'lime'
    if mods_in: return 'main'
    return 'deep' if edge_i % 2 == 0 else 'main'

def band_fill(b, d, x0, x1, i):
    o = ['<path d="%s" fill="%s"/>' % (d, b['fill'])]
    pat = b['pat']; inner = ''
    if pat == 'ogee': inner = '<path d="%s" fill="#e2efc3" opacity=".5"/>' % K.pattern(x0 - 10, -10, x1 + 10, RH + 10, 9.0)
    elif pat == 'dots':
        inner = '<g fill="#ffffff" opacity=".45">%s</g>' % ''.join('<circle cx="%s" cy="%s" r=".5"/>' % (f(x + (2.2 if j % 2 else 0)), f(y)) for j, y in enumerate(np.arange(4, RH, 4.4)) for x in np.arange(x0 - 6, x1 + 6, 4.4))
    elif pat == 'stripes':
        inner = '<g stroke="#ffffff" stroke-width="2.2" opacity=".06">%s</g>' % ''.join('<path d="M%s,-5 l-%s,%s"/>' % (f(x), f(RH * .5), f(RH + 10)) for x in np.arange(x0 - 10, x1 + 60, 7.0))
    elif pat == 'grid':
        inner = '<g stroke="#eadb9a" stroke-width=".22">%s</g>' % (''.join('<path d="M%s,0 V%s"/>' % (f(x), f(RH)) for x in np.arange(x0 - 5, x1 + 5, 5.0)) + ''.join('<path d="M%s,%s H%s"/>' % (f(x0 - 5), f(y), f(x1 + 5)) for y in np.arange(2.5, RH, 5.0)))
    elif pat == 'halftone':
        inner = '<g fill="%s">%s</g>' % (b.get('ht', '#76a802'), CC.halftone(x0 - 5, 40, x1 + 5, RH, 2.6, .95, lambda x, y: max(0, (y - 40) / 60) ** 1.4, '#76a802'))
    if b.get('giant'):
        g = b['giant']; size = RH * (.92 if g == 'NAHIDA' else 1.0)
        inner += '<text x="%s" y="%s" text-anchor="middle" style="font-family:%s;font-size:%spx;font-variation-settings:\'wght\' 900,\'BEVL\' 100;letter-spacing:%spx;fill:%s;stroke:%s;stroke-width:.7;paint-order:stroke">%s</text>' % (
            f((x0 + x1) / 2), f(RH * .8), FONT, f(size), f(-size * .02), b['gcol'], b['gcol'], g)
    beams = ''.join('<path d="M%s,-5 l%s,0 l%s,%s l%s,0 Z"/>' % (f(x), f(w_), f(-RH * .42), f(RH + 10), f(-w_)) for x, w_ in zip(np.arange(x0 - 20, x1 + 60, 37.0), [9, 5, 12, 6] * 99))
    if b.get('beams', True): inner += '<g fill="#ffffff" opacity="%s">%s</g>' % ('.05' if b['dark'] else '.22', beams)
    if b.get('glow'):          # 字段中间一团柔光：视觉重心收到字上
        gid = uid('gl'); mx = (x0 + x1) / 2
        inner += ('<radialGradient id="%s" cx="%s" cy="48" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ffffff" stop-opacity=".85"/><stop offset=".55" stop-color="#ffffff" stop-opacity=".35"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>'
                  '<rect x="%s" y="-2" width="%s" height="%s" fill="url(#%s)"/>') % (gid, f(mx), f(max(60, (x1 - x0) * .55)), f(x0), f(x1 - x0), f(RH + 4), gid)
    o.append(clip(d, inner))
    return ''.join(o)

# ---- 一行 ------------------------------------------------------------------------------------------
RAIL_Y = 3.6
CALM = True          # 用户 10-22（C 总构图批注）：信息密度太高、太花。CALM=True 时按"信息量 × 重要程度"减掉花而不重要的东西（见 ../设计规范.md 第七节）
def rail_top(L, protect, span=None, per=4, hang_on=True):
    """顶上贯穿全长的串旗：钉子之间下垂的细绳 + 三角小旗（暖黄 / 浅绿 / 奶白 / 主绿轮流），每隔一段垂一颗星。画在人物后面（人物的头从旗子前面伸出来）"""
    o = []; sag = 2.6; hang = []
    if span: n_ = 3; xs = list(np.linspace(span[0], span[1], n_ + 1)); sag = 3.4
    else: xs = list(np.arange(-6, L + 40, 34.0))
    cols = ('#c2e06c', '#eef7d6', '#a9d443', '#e2f1b8', '#c2e06c', '#f4eab0'); ci = 0
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        o.append('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width=".32"/>' % (f(a), f(RAIL_Y), f((a + b) / 2), f(RAIL_Y + 2 * sag), f(b), f(RAIL_Y), GOLD_S))
        n = per
        for j in range(n):
            t = (j + .5) / n; x_ = a + (b - a) * t; y_ = RAIL_Y + 4 * sag * t * (1 - t); ang = math.degrees(math.atan2(4 * sag * (1 - 2 * t), b - a))
            fw = (b - a) / n * .7
            o.append(tr(x_, y_, ang, 1, '<path d="M%s,0 L%s,0 L0,%s Z" fill="%s" stroke="#86b81c" stroke-width=".2" stroke-linejoin="round" opacity=".92"/>' % (f(-fw / 2), f(fw / 2), f(fw * 1.2), cols[ci % len(cols)]))); ci += 1
        if hang_on and i % 4 == 1:
            mx = b; hang.append(dict(x=mx, y=RAIL_Y, svg='<path d="M%s,%s V%s" stroke="%s" stroke-width=".24"/>' % (f(mx), f(RAIL_Y), f(RAIL_Y + 5), GOLD_S) + star(mx, RAIL_Y + 7.2, 4.2)))
    for a in xs: o.append('<circle cx="%s" cy="%s" r=".9" fill="%s" stroke="%s" stroke-width=".22"/>' % (f(a), f(RAIL_Y), GOLD_F, GOLD_D))
    return ''.join(o), hang

BANK_Y = 89.6
def rail_bottom(L, clouds=True, blobs_on=None):
    """底部：两层扇贝云带 + 一条主绿车票带（上沿一排齿孔，跑马灯小字）。clouds=False 只留车票带（用户 10-22：没必要每个镜头下面都是云朵，按需来）"""
    y0 = 94.6
    blobs = ''.join('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(x), f(BANK_Y + 6.5 + (1.5 if i % 2 else 0)), f(6.5 + 1.6 * ((i * 7) % 3)), ('#cfe78c', '#b9dc62', '#d6eb9e', '#f2e6a2')[i % 4]) for i, x in enumerate(np.arange(-4, L + 20, 14.0)))
    if blobs_on is None: blobs_on = not CALM
    o = ([blobs if blobs_on else '', PS.cloud_bank(-6, L + 6, BANK_Y, int(L / 13), 1.5, '#e3f1c0'), PS.cloud_bank(-12, L + 12, BANK_Y + 2.2, int(L / 10), 1.3, '#f6fbe6', '#cfe6a0')] if clouds else []) + [
         '<rect x="-2" y="%s" width="%s" height="%s" fill="%s"/>' % (f(y0), f(L + 4), f(RH - y0 + 2), G2),
         ''.join('<circle cx="%s" cy="%s" r=".62" fill="%s"/>' % (f(x), f(y0), '#fbfdf0') for x in np.arange(1.2, L, 2.4))]
    parts = ['THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026', '「旅叶知微」第四届纳西妲生日会', 'NAHIDA FES·' + CITY_EN, 'HAPPY BIRTHDAY·10.27']
    size = 1.95; cy = (y0 + RH) / 2 + .2
    def lay(k):
        x = 3.0; i = 0; out = []; box = None
        while x < L:
            t_, box = T(parts[i % len(parts)], size, '#f3fae0', 800, .2, left=x, cy=cy); out.append(t_); x = box[2] + 2.8 * k
            out.append('<path d="%s" transform="translate(%s %s) scale(1)" fill="%s"/>' % (K.seal(1, notch=.31), f(x), f(cy), GOLD_F)); x += 3.8 * k; i += 1
        return out, box, i
    seq, box, n = lay(1.0)
    # 10-24：最后一段正好是城市名、又被右边裁掉（沈阳 4000×3000 成了「SHENYAN」）时，只收紧段间空隙让它整段放进来，字号不变
    if (n - 1) % len(parts) == 2 and box[2] > L - .5 and n > 1:
        k = 1 - (box[2] - (L - 2.4)) / ((n - 1) * 6.6)
        if k > .6: seq = lay(k)[0][:-1]          # 末尾那颗四叶印落在屏外半颗，去掉
    return ''.join(o + seq)

LAYERS = ('band', 'seam', 'route', 'rail', 'hang', 'back', 'person', 'bank', 'ground', 'hero', 'lock', 'deco', 'ticker')

class Scene:
    """一行里的所有元素，各自登记层、角色、锚点（动效按元素调度；静帧 = 按层叠起来）"""
    def __init__(s): s.items = []
    def add(s, layer, svg, role, x=None, y=None, mod=None, ci=0):
        if svg: s.items.append(dict(layer=layer, svg=svg, role=role, x=x, y=y, mod=mod, ci=ci, id=uid('e')))
    def ordered(s):
        return [it for L_ in LAYERS for it in s.items if it['layer'] == L_]
    def svg(s):
        return ''.join(it['svg'] for L_ in LAYERS for it in s.items if it['layer'] == L_)

def vine_shoulder(cx, top, hw, side):
    """拱窗肩上的一小段花藤（合作自拍机品牌 back6 的做法，按 1.7 倍放大）"""
    k = 1.7; sx = 1 if side > 0 else -1
    pts = [(sx * 4.8, -2.6), (sx * 8.6, -1.2), (sx * 12.0, -1.1), (sx * (hw / k), 1.8), (sx * (hw / k + .4), 6.0)]
    v = PS.vine(pts, leaves=[(.2, 1.4, sx), (.52, 1.4, -sx), (.86, 1.3, sx)], flowers=[(.34, .95, '白'), (.72, 1.05, '黄')])
    return '<g transform="translate(%s %s) scale(%s)">%s</g>' % (f(cx), f(top), f(k), v)

def build_row(mods, xs, L, band_i):
    S_ = Scene()
    cuts = [(x + w / 2) for m, (x, w) in zip(mods, xs) if M[m]['k'] == 'P']
    edges = [-20] + cuts + [L + 20]; lean = 14.0; segs = []
    for i in range(len(edges) - 1):
        a, b = edges[i], edges[i + 1]
        inside = [m for m, (x, w) in zip(mods, xs) if a < x + w / 2 < b and M[m]['k'] != 'P']
        bd = BAND[band_kind(inside, band_i + i)]
        if CALM:          # 底只留一种很淡的纹样，去掉巨字、光带；字段只要一团柔光
            bd = dict(bd); bd['giant'] = None; bd['beams'] = False
            if bd.get('glow'): bd['pat'] = 'none'
        segs.append((a, b, bd))
        d = 'M%s,-2 L%s,-2 L%s,%s L%s,%s Z' % (f(a + lean / 2), f(b + lean / 2), f(b - lean / 2), f(RH + 2), f(a - lean / 2), f(RH + 2))
        S_.add('band', band_fill(bd, d, a - lean, b + lean, i), 'band', (a + b) / 2, 50)
    for i, c in enumerate([] if CALM else cuts):
        S_.add('seam', '<path d="M%s,-2 L%s,%s" stroke="#f3f9e2" stroke-width=".9" opacity=".5"/>' % (f(c + lean / 2), f(c - lean / 2), f(RH + 2)), 'seam', c, 50)
    dark_at = lambda x: next(bd['dark'] for a, b, bd in segs if a <= x <= b)
    pts = [(-5, 72)]
    for m, (x, w) in zip(mods, xs): pts += [(x, 80 if M[m]['k'] == 'T' else 64), (x + w, 74 if M[m]['k'] == 'T' else 84)]
    if not CALM: S_.add('route', dashed_path(PS._cr(pts), '#ffffff', .5, (1.6, 1.3), .5), 'route')
    protect = [(x - 2, x + w + 2) for m, (x, w) in zip(mods, xs) if m in ('T_hb', 'V_tag')]
    tspan = next(((x + w * .02, x + w * .98) for m, (x, w) in zip(mods, xs) if m == 'T_title'), None)
    if not CALM:          # 用户 10-22：C 顶部彩旗不太符合风格，去掉（CALM 版不挂串旗）
        rail, hang = rail_top(L, protect)
        S_.add('rail', rail, 'rail')
        for h_ in hang: S_.add('hang', h_['svg'], 'hanger', h_['x'], h_['y'])
    for m, (x, w) in zip(mods, xs):
        cx = x + w / 2; k = M[m]['k']; dk = dark_at(cx)
        if k == 'P':
            back, fig = person(m, cx, w)
            S_.add('back', back, 'backdrop', cx, 50, m); S_.add('person', fig, 'person', cx, CROPS[m].get('eye', 40), m)
            pi = sum(1 for mm in mods[:mods.index(m)] if M[mm]['k'] == 'P')
            g1, g2 = ('K1_草丛1', 'K1_草丛5') if pi % 2 == 0 else ('K1_草丛4', 'K1_草丛2')
            if CALM:          # 每个人物只在外侧放一丛草（靠标题那侧留空）
                outer = -1 if cx < L / 2 else 1
                S_.add('ground', png_b(g1 if outer < 0 else g2, cx + outer * w * .46, BANK_Y + 3.4, 22), 'ground', cx, BANK_Y, m)
            else: S_.add('ground', png_b(g1, cx - w * .44, BANK_Y + 3.2, 24) + png_b(g2, cx + w * .44, BANK_Y + 3.6, 19), 'ground', cx, BANK_Y, m)
            j = mods.index(m); right_T = j + 1 < len(mods) and M[mods[j + 1]]['k'] in 'TV'; left_T = j > 0 and M[mods[j - 1]]['k'] in 'TV'
            side = -1 if right_T and not left_T else (1 if left_T and not right_T else (1 if pi % 2 else -1))
            spray = ('K2_枝叶_右下起' if side < 0 else 'K2_枝叶_左下起', cx + side * w * .46, 18, 24, 0)
            if m != 'P_xl_full' and not CALM: S_.add('deco', png(*spray), 'spray', spray[1], spray[2], m)          # 旅行箱的马尾往右上甩，那边不放枝叶（会挤在一起）
        elif m == 'T_title':
            rays = ''.join('<path d="M%s,%s L%s,%s L%s,%s Z"/>' % (f(cx), f(50), f(cx + 140 * math.cos(math.radians(a_))), f(50 + 140 * math.sin(math.radians(a_))), f(cx + 140 * math.cos(math.radians(a_ + 7))), f(50 + 140 * math.sin(math.radians(a_ + 7)))) for a_ in range(0, 360, 15))
            if not CALM: S_.add('back', '<g fill="%s" opacity="%s">%s</g>' % ('#ffffff' if not dk else '#fbfdf0', .45 if not dk else .16, rays), 'rays', cx, 50, m)
            for role, svg_, ax, ay, ci in lockup_title_parts(cx, w, dk): S_.add('lock', svg_, role, ax, ay, m, ci)
            if not CALM: S_.add('deco', png('J2b_热气球', cx - w * .5, 24, 13, -8) + png('K3_闪光', cx - w * .38, 44, 9, 0), 'stickers', cx - w * .45, 30, m)
            S_.add('deco', png('K4_纸飞机航迹', cx + w * .5, 20, 17, 0), 'stickers', cx + w * .48, 22, m)
        elif m == 'T_slogan':
            S_.add('lock', lockup_slogan(cx, w, dk), 'slogan', cx, 50, m)
            S_.add('deco', png('J2b_邮票叶子', cx - w * .47, 26, 13, -12) + png('K3_彩带圈黄', cx - w * .36, 14, 11, 0), 'stickers', cx - w * .45, 22, m)
            S_.add('deco', png('J2a_指南针', cx + w * .47, 80, 10, 10), 'stickers', cx + w * .45, 78, m)
        elif m == 'T_date':
            S_.add('lock', lockup_date(cx, w, dk), 'date', cx, 50, m)
            S_.add('deco', png('K4_相机挂带', cx + w * .4, 20, 16, 10) + png('K3_四角星绿', cx - w * .44, 80, 9, 0), 'stickers', cx, 50, m)
        elif m == 'T_hb':
            S_.add('lock', lockup_hb_sign(cx, w, dk), 'hb', cx, 40, m)
            S_.add('deco', png('K3_气泡爱心', cx + w * .42, 30, 12, 8), 'stickers', cx, 32, m)
        elif m == 'V_tag': S_.add('lock', lockup_tag(cx, w, dk), 'tag', cx, 50, m)
        elif m == 'S_emo':
            e = PS.P.EMO['抱心']; arr = _arr(e); hh = w * .95; sc = hh / arr.shape[0]
            pl = CC.placed('emo_%s' % uid(), arr, sc, cx - arr.shape[1] * sc / 2, 48 - hh / 2)
            S_.add('lock', figure(pl), 'emo', cx, 46, m)
            S_.add('deco', png('K3_点点爱心', cx + w * .36, 76, 13, 6) + png('K4_热气球一对', cx + w * .05, 14, 21, 4), 'stickers', cx, 50, m)
    S_.add('bank', rail_bottom(L), 'bank', L / 2, 95)
    build_row.last = S_
    return S_.svg(), band_i + len(edges) - 1

def render(W, H, out_png, disp_h=None):
    """整块屏：W×H 是屏的原生像素；disp_h 给了就按这个高度出预览"""
    n, rr, rows = solve(W, H)
    L = rr; total_h = RH * n
    body = []; band = 0
    for i, (mods, xs, idx) in enumerate(rows):
        svg, band = build_row(mods, xs, L, band)
        body.append('<g transform="translate(0 %s)"><clipPath id="row%d"><rect x="0" y="0" width="%s" height="%s"/></clipPath><g clip-path="url(#row%d)">%s</g></g>' % (f(i * RH), i, f(L), f(RH), i, svg))
    if L < 1200:          # 普通屏：两端压一层深绿渐变，把视线往中间收
        vg = ('<linearGradient id="vgL" x1="0" x2="1"><stop offset="0" stop-color="#3f7a06" stop-opacity=".42"/><stop offset="1" stop-color="#3f7a06" stop-opacity="0"/></linearGradient>'
              '<linearGradient id="vgR" x1="1" x2="0"><stop offset="0" stop-color="#3f7a06" stop-opacity=".42"/><stop offset="1" stop-color="#3f7a06" stop-opacity="0"/></linearGradient>')
        vw = min(L * .12, 34)
        body.append(vg + ''.join('<rect x="0" y="%s" width="%s" height="%s" fill="url(#vgL)"/><rect x="%s" y="%s" width="%s" height="%s" fill="url(#vgR)"/>' % (
            f(i * RH), f(vw), f(RH - 5.4), f(L - vw), f(i * RH), f(vw), f(RH - 5.4)) for i in range(n)))
    ph = disp_h or H; pw = int(round(ph * L / total_h))
    CC.PX = pw / L
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d" viewBox="0 0 %s %s"><defs>%s</defs>%s</svg>'
           % (pw, ph, f(L), f(total_h), PD.DEFS, ''.join(body)))
    K.render_svg(svg, out_png, pw, ph, CACHE)
    return n, rows

# ---- 动效导出（v2：一段循环里三种排版 + 转场；分镜见 ../动效/分镜_v2.md） ----------------------------------------
DUR = 15.0
STICKER_POOL = ['J2b_纸飞机', 'J2b_热气球', 'J2b_行李牌', 'J2b_行李箱', 'J2b_邮票叶子', 'J2b_指南针', 'J2b_相机', 'J2b_登机牌票根', 'J2b_舷窗', 'J2b_地球仪',
                'J2b_四叶草', 'J2b_蝴蝶', 'J2a_地图钉', 'K3_点点爱心', 'K3_气泡爱心', 'K3_蝴蝶结', 'K3_礼物盒', 'K4_护照', 'K4_明信片']

def _it(role, svg, x, y, ci=0, **kw):
    d = dict(layer='x', svg=svg, role=role, x=x, y=y, mod=None, ci=ci, id=uid('h')); d.update(kw); return d

def giant_line(text, y, size, col, L, op=1):
    """一行慢漂的巨型字（重复铺满 2 倍宽，漂移时不会露底）"""
    l, r, _, _ = M3.inkm(text + ' ', 900, 0); w1 = (r - l) * size; n = int(L * 2.2 / max(w1, 1)) + 2
    return '<text x="%s" y="%s" opacity="%s" style="font-family:%s;font-size:%spx;font-variation-settings:\'wght\' 900,\'BEVL\' 100;fill:%s">%s</text>' % (
        f(-L * .6), f(y), f(op), FONT, f(size), col, (text + '  ') * n)

def bubble(r, fill, sticker_name=None):
    o = '<circle cx="0" cy="0" r="%s" fill="%s" stroke="#fbfdf0" stroke-width="%s"/>' % (f(r), fill, f(max(.6, r * .07)))
    o += '<circle cx="0" cy="0" r="%s" fill="none" stroke="#ffffff" stroke-width="%s" opacity=".5"/>' % (f(r * .82), f(r * .025))
    if sticker_name: o += png(sticker_name, 0, 0, r * 1.25, 0)
    o += '<path d="M%s,%s A%s,%s 0 0 1 %s,%s" fill="none" stroke="#ffffff" stroke-width="%s" stroke-linecap="round" opacity=".75"/>' % (
        f(-r * .62), f(-r * .2), f(r * .66), f(r * .66), f(-r * .2), f(-r * .62), f(r * .08))
    return o

def shot_hero_tt(L):
    """A 抬头特写：深绿底 + 巨字 + 三圈圆环 + 大脸；宽屏两侧补日期邮戳、气泡字挂牌"""
    its = []; hx = L / 2; cy = 50.0
    b = dict(BAND['deep']); b['giant'] = None
    its.append(_it('band', band_fill(b, rect_d(-30, -2, L + 30, RH + 2), -30, L + 30, 0), hx, 50))
    its.append(_it('giant', giant_line('NAHIDA', RH * .78, RH * .9, '#83b71a', L), hx, 50, speed=-2.2))
    rings = [
        '<circle cx="%s" cy="%s" r="54" fill="#93c41f"/>' % (f(hx), f(cy)) + clip(circle_d(hx, cy, 54), '<g fill="#86b81a">%s</g>' % CC.halftone(hx - 54, cy, hx + 54, cy + 54, 2.6, .9, lambda x, y: max(0, (y - cy) / 54) ** 1.2, '#86b81a')),
        '<circle cx="%s" cy="%s" r="60" fill="none" stroke="#c2e06c" stroke-width="1.6"/>' % (f(hx), f(cy)),
        '<g opacity=".7">%s</g>' % ''.join('<path d="M%s,%s L%s,%s" stroke="#eef7d6" stroke-width=".7" stroke-linecap="round"/>' % (
            f(hx + 64 * math.cos(a_)), f(cy + 64 * math.sin(a_)), f(hx + 68.5 * math.cos(a_)), f(cy + 68.5 * math.sin(a_))) for a_ in [math.radians(i * 7.5) for i in range(48)]),
        '<circle cx="%s" cy="%s" r="77" fill="none" stroke="#c2e06c" stroke-width=".6" stroke-dasharray="1.4 1.2"/>' % (f(hx), f(cy)),
    ]
    for i, g in enumerate(rings): its.append(_it('ring', g, hx, cy, i))
    s = SRC['tt']; head = 84.0; eye = 50.0; sc = head / s['head']; ex, ey = s['eye']
    if 'tt' in SEQ: its.append(_it('hero', seq_figure('tt', sc, hx - ex * sc, eye - ey * sc), hx, eye))
    else:
        pl = place_img('tt', 'char', sc, hx - ex * sc, eye - ey * sc, (hx - 160, -RH - 60, hx + 160, RH + 4))          # 上面多留：升入时整个往下挪，裁得紧会露出一道直线切口
        its.append(_it('hero', figure(pl), hx, eye))
    free = (L - 160) / 2
    if free >= 95:          # 两侧放得下完整的日期邮戳和挂牌才放（国美 3.2:1 放不下，只留主角）
        lx, rx = free / 2 + 7, L - free / 2 - 3          # 日期邮戳往里收一点，别贴左边
        its.append(_it('side', lockup_date(lx, min(free * .95, 112), True), lx, 47, 0))
        its.append(_it('side', lockup_hb_sign(rx, min(free * .92, 128), True), rx, 40, 1))
    ang = [-150, -28, 200, -8, 160, 30] if free >= 95 else [-158, -22, 196, -4, 168, 16]
    rng = np.random.RandomState(7)
    for i, a_ in enumerate(ang):
        r_ = 74 + rng.uniform(-4, 6); x = hx + r_ * math.cos(math.radians(a_)); y = cy + r_ * .82 * math.sin(math.radians(a_))
        its.append(_it('stickers', png(STICKER_POOL[(i * 5) % len(STICKER_POOL)], x, y, 13 + rng.uniform(0, 5), rng.uniform(-14, 14)), x, y, i))
    its.append(_it('bank', rail_bottom(L), L / 2, 95))
    return its

def shot_hero_xl(L):
    """B 旅行箱出发：浅底 + 航线；她从左边滑进来（往右走，前方留空）；宽屏右边是标语车票"""
    its = []
    b = dict(BAND['light']); b['giant'] = None
    wide = L >= 300
    hx = L * .34 if wide else L * .46
    its.append(_it('band', band_fill(b, rect_d(-30, -2, L + 30, RH + 2), -30, L + 30, 0), hx, 50))
    its.append(_it('giant', giant_line('SEE YOU IN REALITY', RH * .66, RH * .44, '#e3f0c4', L), hx, 50, speed=2.0))
    pts = [(-10, 74)] + [(x, 74 + 7 * math.sin(x / 23.0)) for x in np.arange(0, L + 10, 12)]
    its.append(_it('route_draw', dashed_path(PS._cr(pts), G2, .6, (1.8, 1.4), .55), L / 2, 74))
    s = SRC['xl']; x0, y0, x1, y1 = s['bbox']; sc = 132.0 / (y1 - y0)
    ox = hx - (x0 + x1) / 2 * sc; oy = -10 - y0 * sc
    if 'xl' in SEQ: its.append(_it('hero', seq_figure('xl', sc, ox, oy), hx, 50, foot=oy + 3309 * sc * .97))
    else:
        pl = place_img('xl', 'char', sc, ox, oy, (ox + x0 * sc - 1, -RH - 60, ox + x1 * sc + 1, RH + 40))
        its.append(_it('hero', figure(pl), hx, 50))
    its.append(_it('ground', png_b('K1_草丛3', hx - 62, BANK_Y + 3.2, 26) + png_b('K1_草丛6', hx + 58, BANK_Y + 3.4, 22), hx, BANK_Y))
    its.append(_it('plane', png('K4_纸飞机航迹', hx + 66, 22, 24, 4), hx + 66, 22))
    if wide:
        rs = L - (hx + 75); sx = hx + 75 + rs / 2; sw = min(rs * .9, 190)
        its.append(_it('side', lockup_slogan(sx, sw, False), sx, 50, 0))
        its.append(_it('stickers', png('K4_明信片', sx + sw * .46, 80, 20, 8), sx + sw * .46, 80, 0))
        its.append(_it('stickers', png('K4_相机挂带', sx - sw * .5, 20, 17, -10), sx - sw * .5, 20, 1))
    its.append(_it('stickers', png('K4_护照', hx - 70, 26, 19, -12), hx - 70, 26, 2))
    its.append(_it('bank', rail_bottom(L), L / 2, 95))
    return its

def shot_swarm(L):
    """圆泡群：从下方和两侧沿曲线飘进来铺满，再从标题那里往外散开（路径参数在 choreo_swarm 里定）"""
    rng = np.random.RandomState(11); its = []
    n = int(L / 4.2) + 16
    for i in range(n):
        r = rng.uniform(7, 24) if rng.rand() < .7 else rng.uniform(4, 8)
        x = rng.uniform(-8, L + 8); y = rng.uniform(-6, RH + 4)
        fill = ['#fbfdf0', '#eef6d8', '#dcefb0', '#c2e06c', '#ffffff', '#f4eab0'][rng.randint(6)]
        st = STICKER_POOL[rng.randint(len(STICKER_POOL))] if (rng.rand() < .4 and r > 10) else None
        its.append(_it('bubble', '<g transform="translate(%s %s)">%s</g>' % (f(x), f(y), bubble(r, fill, st)), x, y, i, k=float(rng.uniform(.6, 1.45)), r=float(r)))
    its.insert(0, _it('cover', '<rect x="-30" y="-2" width="%s" height="%s" fill="#f6fbe6"/>' % (f(L + 60), f(RH + 4)), L / 2, 50))
    return its

def flyby(L):
    return _it('flyby', paper_plane(0, 0, 9.0, 0), 0, 30)

def main_items(rows, L):
    items = []; band = 0
    for i, (mods, xs, idx) in enumerate(rows):
        _, band = build_row(mods, xs, L, band)
        for it in build_row.last.ordered():
            e = dict(it); e['row'] = i; e['y'] = (e['y'] if e['y'] is not None else 50) + i * RH
            e['svg'] = '<g transform="translate(0 %s)">%s</g>' % (f(i * RH), e['svg']) if i else e['svg']
            items.append(e)
    return items

def choreo_main(items, L, T0):
    """C 总构图：大形在圆泡后面已经摆好；飘走时露出来 → 标题逐字弹 → 丝带 → 贴纸晚到 → 串旗落下；8.0 s 标题波浪、10.2 s 纸飞机横穿"""
    order = {}
    for it in items:
        if it['mod'] is not None and (it.get('row', 0), it['mod']) not in order: order[(it.get('row', 0), it['mod'])] = None
    ks = sorted(order, key=lambda k: min(i['x'] for i in items if (i.get('row', 0), i['mod']) == k and i['x'] is not None))
    for n_, k in enumerate(ks): order[k] = n_
    k_st = 0
    for it in items:
        r, x = it['role'], (it['x'] if it['x'] is not None else L / 2); u = x / L; o = order.get((it.get('row', 0), it['mod']), 0)
        a = dict(enter='none', t=T0, dur=.3, par=.5, idle=None)
        if r == 'band': a.update(par=.25)
        elif r in ('seam', 'route'): a.update(par=.4)
        elif r == 'rail': a.update(enter='drop', t=T0 + 1.3, dur=.9, dy=-14, par=.35, idle=dict(kind='sway', amp=.5, per=4.2, px=x, py=0))
        elif r == 'hanger': a.update(enter='drop', t=T0 + 1.45 + .5 * u, dur=.9, dy=-16, par=.35, idle=dict(kind='sway', amp=5, per=2.6, px=x, py=it['y']))
        elif r == 'backdrop': a.update(enter='pop', t=T0 + .15 + .06 * o, dur=.55, s0=.86, par=.7, idle=dict(kind='breathe', amp=.008, per=5.0, ph=o))
        elif r == 'rays': a.update(enter='spin', t=T0 + .3, dur=.9, par=.6, idle=dict(kind='rotate', speed=4.0))
        elif r == 'person':
            a.update(enter='rise', t=T0 + .15 + .12 * o, dur=.9, dy=12, par=1.0, idle=dict(kind='bob', amp=.8, per=3.4, ph=o * 1.3))
            if it['mod'] == 'P_xl_full': a['idle'] = dict(kind='rock', amp=1.6, per=4.0, bob=1.1, px=x, py=BANK_Y)
        elif r == 'title_script': a.update(enter='reveal', t=T0 + 1.15, dur=.85, par=.9)
        elif r == 'title_char': a.update(enter='pop', t=T0 + .5 + .08 * it['ci'], dur=.6, s0=1.35, dy=5, fade=True, par=.9, bump=dict(t=10.4 + .08 * it['ci'], dur=.42, amp=.09))
        elif r == 'title_ribbon': a.update(enter='unroll', t=T0 + 1.3, dur=.65, par=.9)
        elif r == 'sparkle': a.update(enter='pop', t=T0 + 1.7 + .14 * it['ci'], dur=.5, s0=0, par=.9, idle=dict(kind='twinkle', per=1.9, ph=it['ci'] * .6), bump=dict(t=10.85, dur=.5, amp=.6))
        elif r in ('slogan', 'date', 'hb', 'tag', 'emo'): a.update(enter='pop', t=T0 + .55 + .1 * o, dur=.65, s0=.6, fade=True, par=.9)
        elif r in ('stickers', 'spray'): a.update(enter='pop', t=T0 + 1.05 + .07 * k_st, dur=.6, s0=0, rot0=-18, par=1.08, idle=dict(kind='bob', amp=.6, per=3.0, ph=k_st * .7)); k_st += 1
        elif r == 'ground': a.update(enter='grow', t=T0 + .8 + .06 * k_st, dur=.55, par=1.0); k_st += 1
        elif r == 'vignette': a.update(par=0)
        it['a'] = a

def choreo_hero_tt(items, T0):
    for it in items:
        r = it['role']; a = dict(enter='none', t=T0, dur=.3, par=.5, idle=None)
        if r == 'band': a.update(par=.2)
        elif r == 'giant': a.update(enter='fade', t=T0 + .1, dur=.6, par=.3, idle=dict(kind='drift', speed=it['speed']))
        elif r == 'ring': a.update(enter='pop', t=T0 + .3 + .11 * it['ci'], dur=.85, s0=0, par=.6, idle=dict(kind='rotate', speed=6.0) if it['ci'] == 2 else None)
        elif r == 'hero': a.update(enter='rise', t=T0 + .42, dur=1.15, dy=90, par=1.0, ghost=True, idle=dict(kind='bob', amp=.9, per=2.4))
        elif r == 'side': a.update(enter='pop', t=T0 + 1.05 + .16 * it['ci'], dur=.7, s0=.55, fade=True, dy=6, par=.85)
        elif r == 'stickers': a.update(enter='pop', t=T0 + 1.35 + .11 * it['ci'], dur=.62, s0=0, rot0=-22, par=1.1, idle=dict(kind='bob', amp=.8, per=2.2, ph=it['ci']))
        it['a'] = a

def choreo_hero_xl(items, L, T0):
    for it in items:
        r = it['role']; a = dict(enter='none', t=T0, dur=.3, par=.5, idle=None)
        if r == 'band': a.update(par=.2)
        elif r == 'giant': a.update(par=.3, idle=dict(kind='drift', speed=it['speed']))
        elif r == 'route_draw': a.update(enter='wipe', t=T0 + .15, dur=1.2, par=.5)
        elif r == 'hero': a.update(enter='slide', t=T0 + .12, dur=1.3, dx=-L * .55, par=1.0, ghost=True, idle=dict(kind='rock', amp=2.0, per=2.0, bob=1.3, px=it['x'], py=it.get('foot', 92)))
        elif r == 'ground': a.update(enter='grow', t=T0 + .85, dur=.6, par=1.0)
        elif r == 'plane': a.update(enter='slide', t=T0 + .3, dur=1.5, dx=-L * .75, dy=14, par=1.15, idle=dict(kind='bob', amp=1.6, per=1.6))
        elif r == 'side': a.update(enter='pop', t=T0 + .95, dur=.7, s0=.6, fade=True, dy=6, par=.85)
        elif r == 'stickers': a.update(enter='pop', t=T0 + 1.3 + .12 * it['ci'], dur=.62, s0=0, rot0=-20, par=1.1, idle=dict(kind='bob', amp=.7, per=2.0, ph=it['ci']))
        it['a'] = a

def choreo_swarm(items, L, T_in, T_out, cx, cy, H=RH):
    rng = np.random.RandomState(5); dmax = math.hypot(max(cx, L - cx), max(cy, H - cy))
    for it in items:
        if it['role'] == 'cover':
            it['a'] = dict(enter='cover', t=T_in + .28, dur=.22, out_t=T_out, out_dur=.7, cx=cx, cy=cy, rmax=dmax * 1.15, par=0, idle=None); continue
        x, y, r = it['x'], it['y'], it['r']; k = rng.rand()
        if k < .62:          # 从底下浮上来，带一点左右的弧
            sx, sy = x + rng.uniform(-L * .12, L * .06), H + 18 + r + rng.uniform(0, 30)
        elif k < .82:        # 从右边飘进来
            sx, sy = L + 20 + r + rng.uniform(0, L * .2), y + rng.uniform(-10, 25)
        else:                # 从左边飘进来
            sx, sy = -20 - r - rng.uniform(0, L * .15), y + rng.uniform(-10, 25)
        mx, my = (sx + x) / 2, (sy + y) / 2; nx, ny = -(y - sy), (x - sx); nl = math.hypot(nx, ny) or 1
        bend = rng.uniform(-.28, .28) * math.hypot(x - sx, y - sy)
        ux, uy = x - cx, y - cy; d = math.hypot(ux, uy) or 1
        it['a'] = dict(enter='swarm', t=T_in + rng.uniform(0, .32) + .1 * (1 - y / H), dur=rng.uniform(.65, .9),
                       sx=sx - x, sy=sy - y, qx=mx + nx / nl * bend - x, qy=my + ny / nl * bend - y,
                       ox=ux / d * (L * .38 + 30) * rng.uniform(.8, 1.3), oy=uy / d * (H * .5) * rng.uniform(.7, 1.2) - rng.uniform(8, 22),
                       out_t=T_out + .3 * d / dmax + rng.uniform(0, .05), out_dur=rng.uniform(.6, .8), spin=rng.uniform(-25, 25), par=0, idle=None)

def export(key, disp_h=None, outroot=None, fps=30):
    """导出一块屏的动效场景：动效/public/<slug>/scene.json + img/"""
    import shutil
    title, W, H = SCREENS[key]
    n, rr, rows = solve(W, H); L = rr; total_h = RH * n
    od = os.path.join(outroot or os.path.join(WS, '动效', 'public'), SLUG[key]); imd = os.path.join(od, 'img')
    if os.path.isdir(od): shutil.rmtree(od)
    os.makedirs(imd)
    ph = disp_h or H; pw = int(round(ph * L / total_h)); CC.PX = pw / L
    ppu = ph / total_h; SEQ.clear(); sqroot = os.path.join(WS, '动效', 'public', '_seq')
    for k_ in ('xl', 'tt'):
        cands = sorted(((float(d.split('_', 1)[1]), d) for d in os.listdir(sqroot) if d.startswith(k_ + '_') and os.path.exists(os.path.join(sqroot, d, '位置.json'))), key=lambda c: c[0]) if os.path.isdir(sqroot) else []
        pick = next((c for c in cands if c[0] >= ppu - .05), cands[-1] if cands else None)
        if pick: SEQ[k_] = (pick[1], json.load(open(os.path.join(sqroot, pick[1], '位置.json'))))
        else: print('没有 %s 的序列帧，用静止图（python3 bake_figure.py %s %g <文件夹>）' % (k_, k_, ppu))
    print('密度', round(ppu, 3), '序列帧', {k: v[0] for k, v in SEQ.items()})
    # 时间轴（秒）
    A0, B0, SW_IN, SW_OUT, C0 = 0.0, 3.45, 6.3, 6.95, 6.8          # v4：前两个镜头各拉长约 1.2 s（用户：前两个镜头太快）
    shots = []
    def tall(its):          # 多行的屏：特写和全身镜头每行一份，第二行错开一点时间
        if n == 1: return its
        out = []
        for i in range(n):
            for e in its:
                e2 = dict(e); e2['id'] = uid('r'); e2['y'] = (e['y'] or 50) + i * RH
                e2['svg'] = '<g transform="translate(0 %s)">%s</g>' % (f(i * RH), e['svg']); out.append(e2)
        return out
    A = shot_hero_tt(L); choreo_hero_tt(A, A0); shots.append(dict(name='A', t0=-1, t1=B0 + .52, cam=dict(t0=0, t1=B0 + .4, s0=1.0, s1=1.06, x0=1.5, x1=-1.5), items=tall(A)))
    B = shot_hero_xl(L); choreo_hero_xl(B, L, B0); shots.append(dict(name='B', t0=B0, t1=C0 + .02, cam=dict(t0=B0, t1=C0 + .2, s0=1.0, s1=1.03, x0=5, x1=-6), items=tall(B)))
    Cm = main_items(rows, L)
    if L < 1200:
        vw = min(L * .12, 34)
        vsvg = ('<linearGradient id="vgL" x1="0" x2="1"><stop offset="0" stop-color="#3f7a06" stop-opacity=".42"/><stop offset="1" stop-color="#3f7a06" stop-opacity="0"/></linearGradient>'
                '<linearGradient id="vgR" x1="1" x2="0"><stop offset="0" stop-color="#3f7a06" stop-opacity=".42"/><stop offset="1" stop-color="#3f7a06" stop-opacity="0"/></linearGradient>'
                + ''.join('<rect x="0" y="%s" width="%s" height="%s" fill="url(#vgL)"/><rect x="%s" y="%s" width="%s" height="%s" fill="url(#vgR)"/>' % (f(i * RH), f(vw), f(RH - 5.4), f(L - vw), f(i * RH), f(vw), f(RH - 5.4)) for i in range(n)))
        Cm.append(_it('vignette', vsvg, L / 2, 50))
    Cm.append(flyby(L)); choreo_main(Cm, L, C0)
    Cm[-1]['a'] = dict(enter='flyby', t=12.0, dur=1.9, par=0, idle=None, y0=26.0, amp=9.0)
    shots.append(dict(name='C', t0=C0, t1=99, cam=dict(t0=C0 + .2, t1=14.6, s0=1.0, s1=1.035, x0=2, x1=-6), items=Cm))
    tc = [e for e in Cm if e['role'] == 'title_char']
    tcx, tcy = (sum(e['x'] for e in tc) / len(tc), sum(e['y'] for e in tc) / len(tc)) if tc else (L / 2, 45)
    Sw = shot_swarm(L * 1.0); choreo_swarm(Sw, L, SW_IN, SW_OUT, tcx, tcy); shots.append(dict(name='S', t0=SW_IN - .05, t1=SW_OUT + 1.6, cam=None, items=tall(Sw) if n > 1 else Sw))
    copied = {}
    def rew(m_):
        src = m_.group(1)
        if src not in copied:
            nm = '%03d%s' % (len(copied), os.path.splitext(src)[1]); shutil.copy(src, os.path.join(imd, nm)); copied[src] = nm
        return 'href="@@IMG@@/%s"' % copied[src]
    out = []
    for si, sh in enumerate(shots):
        its = []
        for e in sh['items']:
            svg = re.sub(r'href="file://([^"]+)"', rew, e['svg'])
            its.append(dict(id=e['id'], role=e['role'], x=e['x'], y=e['y'], a=e['a'], svg=svg, k=e.get('k'), r=e.get('r')))
        out.append(dict(name=sh['name'], t0=sh['t0'], t1=sh['t1'], cam=sh['cam'], items=its))
    data = dict(key=key, title=title, L=L, H=total_h, W_px=pw, H_px=ph, fps=fps, dur=DUR, defs=PD.DEFS, rows=n, seq={v[0]: v[1].get('frames', 120) for v in SEQ.values()},
                wipes=dict(cloud=[B0, .5], zig_in=[0.0, .55], zig_out=[14.45, .55]), shots=out)
    json.dump(data, open(os.path.join(od, 'scene.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('导出', od, '镜头', [(s_['name'], len(s_['items'])) for s_ in out], '图片', len(copied), '尺寸', pw, ph)
    return od

SLUG = {'国金': 'guojin', '国美': 'guomei', '云玺左下': 'yunxi_l', '云玺右': 'yunxi_r', '云玺中上': 'yunxi_t', '地铁': 'metro', '天府式': 'tianfu'}
SCREENS = {
    '国金': ('长沙之星国金屏', 8616, 2400), '国美': ('黄兴国美', 4860, 1512), '云玺左下': ('云玺潮汇·左下', 7392, 1632),
    '云玺右': ('云玺潮汇·右', 3648, 2304), '云玺中上': ('云玺潮汇·中上', 2240, 2120), '地铁': ('公交地铁电视', 1920, 1080),
    '天府式': ('假想·天府式长卷 408×26 m', 15700, 1000),
}

def overview(disp=300):
    """六块屏 + 天府式长卷各出一张预览，拼成一张总览"""
    R = []
    for key in ('云玺中上', '云玺右', '地铁', '国美', '国金', '云玺左下', '天府式'):
        title, W, H = SCREENS[key]; dh = disp if key != '天府式' else 220
        out = os.path.join(OUT, '%s_预览.png' % key); n, rows = render(W, H, out, dh if key not in ('云玺中上', '云玺右', '地铁') else 330)
        R.append((title, '%d×%d' % (W, H), Image.open(out).convert('RGB'), n)); print(key, n, [r[0] for r in rows])
    from PIL import ImageDraw, ImageFont
    fnt = lambda z: ImageFont.truetype('<本地字体目录>/AlibabaPuHuiTi-3-85-Bold.ttf', z)
    SW = 2000; sheet = Image.new('RGB', (SW, 4000), (26, 30, 24)); d = ImageDraw.Draw(sheet)
    d.text((30, 24), '长沙大屏 · 长卷引擎第二版（同一条胶带、同一套规则自动排；静帧，动效另做）', font=fnt(28), fill=(240, 240, 230))
    x, y, rowh = 30, 80, 0
    for title, size, im, n in R[:-1]:
        if x + im.width > SW - 20: x = 30; y += rowh + 60; rowh = 0
        sheet.paste(im, (x, y)); d.text((x, y + im.height + 8), '%s %s%s' % (title, size, '（折 %d 行）' % n if n > 1 else ''), font=fnt(19), fill=(235, 235, 225))
        x += im.width + 30; rowh = max(rowh, im.height)
    y += rowh + 70; title, size, im, n = R[-1]
    d.text((30, y), '%s：折成几行预览（每行接着上一行）' % title, font=fnt(19), fill=(235, 235, 225)); y += 34
    seg = SW - 60; k = 0
    while k * seg < im.width:
        sheet.paste(im.crop((k * seg, 0, min(im.width, (k + 1) * seg), im.height)), (30, y)); y += im.height + 14; k += 1
    p = os.path.join(OUT, '总览_第二版.jpg'); sheet.crop((0, 0, SW, y + 10)).save(p, quality=88); print(p)

if __name__ == '__main__':
    a = sys.argv[1:] or ['国金', '540']
    if a[0] == '预览': overview(); sys.exit()
    if a[0] == '导出': export(a[1], int(a[2]) if len(a) > 2 else None); sys.exit()
    if a[0] == '导出4K':          # 用户 10-22：不需要屏幕分辨率，4K 即可 → 宽 3840
        title, W, H = SCREENS[a[1]]; n, rr, rows = solve(W, H); export(a[1], int(round(3840 * RH * n / rr / 2)) * 2, fps=int(a[2]) if len(a) > 2 else 30); sys.exit()          # python3 cs.py 导出4K 国金 60
    name = a[0]; dh = int(a[1]) if len(a) > 1 else None
    title, W, H = SCREENS[name]
    out = os.path.join(OUT, '%s%s.png' % (name, '' if dh is None else '_预览'))
    n, rows = render(W, H, out, dh)
    print(out, n, [r[0] for r in rows])
