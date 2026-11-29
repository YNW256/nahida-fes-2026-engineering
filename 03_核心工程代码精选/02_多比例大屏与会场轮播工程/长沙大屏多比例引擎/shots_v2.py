# -*- coding: utf-8 -*-
"""第二版分镜（规范见 ../设计规范.md 第五、六节）：每个镜头一个独立的图形创意。这里先出各镜头"落定"那一帧的静帧分镜板。
    python3 shots_v2.py 国金          → ../输出/分镜v2/国金_*.png 和总览
镜头都按宽度 L（单位）自适应：主体位置、副模块放不放由剩余宽度决定。"""
import os, sys, math, re
ME = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ME)
import cs as C
from cs import f, RH, G1, G2, G3, LIME, LIGHT, CREAM, HALO, OUTL, GOLD_F, GOLD_S
import numpy as np
from PIL import Image

OUTD = os.path.join(C.WS, '输出', '分镜v2'); os.makedirs(OUTD, exist_ok=True)
YEL = '#ffe57a'
HUD_TOP = 94.6          # 底部跑马灯（HUD）的上沿；镜头内容的地面线在它上面

def ring_text(cx, cy, r, text, size, col, start_deg=-90, ls=.22, uid_=None):
    """沿整圈排字（SVG textPath，字头朝外）"""
    i = uid_ or C.uid('rt')
    d = 'M%s,%s a%s,%s 0 1 1 %s,0 a%s,%s 0 1 1 %s,0' % (f(cx - r), f(cy), f(r), f(r), f(2 * r), f(r), f(r), f(-2 * r))
    return ('<path id="%s" d="%s" fill="none" transform="rotate(%s %s %s)"/>' % (i, d, f(start_deg + 180), f(cx), f(cy))
            + '<text style="font-family:%s;font-size:%spx;font-variation-settings:\'wght\' 800,\'BEVL\' 100;letter-spacing:%spx;fill:%s"><textPath href="#%s">%s</textPath></text>' % (C.FONT, f(size), f(size * ls), col, i, text))

def ring_dy(ch, size):
    """环字逐字按墨迹居中时，句点/逗号会跑到字中间、撇号也是（「2026·10·27」「XI·AN」「NAHIDA·S」，10-24 发现）→ 句点逗号对齐 H 的底，撇号对齐 H 的顶"""
    if ch not in ".,'’": return 0
    H = C.T('H', size, '#000', 800, 0, cx=0, cy=0)[1]; b = C.T(ch, size, '#000', 800, 0, cx=0, cy=0)[1]
    return H[3] - b[3] if ch in '.,' else H[1] - b[1]

RING_LOG = []
def ring_text_even(cx, cy, r, text, size, col, punct=False):
    """环字：按字数把整圈等分，每个字转到切线方向、字的中线压在半径 r 上（不会挤在一边、也不靠 textPath 的起点）"""
    o = []; n = len(text)
    # 10-24：小圆环（C 的缩小圆窗）上等分会让中文挤成一团（中文宽 3.7、英文 2.0，等分每字才 2.7–3.0）。
    # 等分放不下时改成按字宽分配：每个字占「字宽（按内沿半径放大）+ 同样的空隙」，第一个字仍在正上方；放得下的大圆环保持等分不变
    ws = [(lambda b: (b[2] - b[0]) * r / (r - .4 * size))(C.T(ch, size, col, 800, 0, cx=0, cy=0)[1]) if ch.strip() else size * .3 for ch in text]
    circ = 2 * math.pi * r
    if max((ws[i] + ws[(i + 1) % n]) / 2 for i in range(n)) + .3 > circ / n:
        g = (circ - sum(ws)) / n; acc = [0.0]
        for i in range(1, n): acc.append(acc[-1] + (ws[i - 1] + ws[i]) / 2 + g)
        angs = [-90 + 360 * s / circ for s in acc]; RING_LOG.append((text, round(r, 2), round(g, 2)))
    else: angs = [-90 + 360 * i / n for i in range(n)]
    for i, ch in enumerate(text):
        a = angs[i]; x, y = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
        if ch.strip(): o.append('<g transform="translate(%s %s) rotate(%s)">%s</g>' % (f(x), f(y), f(a + 90), C.T(ch, size, col, 800, 0, cx=0, cy=ring_dy(ch, size) if punct else 0)[0]))          # punct：只给 C 的小圆窗用，大圆环（A 和 B 的太阳环）保持验收时的样子
    return ''.join(o)

def postmark_window(cx, cy, R, ring_w, text, size, fig=(50.0, 60.0, -10.0), waves_side=-1, punct=False):
    """邮戳圆窗：里面是抬头那张画的背景（林子），外面一圈奶白环带写环字，再外一道虚线；右边伸出三道注销波浪线"""
    s = C.SRC['tt']; head, eye, fdx = fig; sc = head / s['head']; ex, ey = s['eye']
    ox, oy = cx + fdx - ex * sc, eye - ey * sc          # 人物在窗里偏左下，右上露出环带和环字
    bg = C.place_img('tt', 'bg', sc * 1.08, cx - ex * sc * 1.08, eye - ey * sc * 1.08 - 4, (cx - R - 2, cy - R - 2, cx + R + 2, cy + R + 2))
    win = C.circle_d(cx, cy, R)
    inside = C.clip(win, C.CC.img(bg) + '<rect x="%s" y="%s" width="%s" height="%s" fill="%s" opacity=".18"/>' % (f(cx - R), f(cy - R), f(2 * R), f(2 * R), G1))
    Ro = R + ring_w
    ring = ('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(cx), f(cy), f(R + ring_w / 2), CREAM, f(ring_w))
            + '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width=".55"/>' % (f(cx), f(cy), f(R + .9), G2)
            + '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width=".55"/>' % (f(cx), f(cy), f(Ro - .9), G2)
            + '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width=".5" stroke-dasharray="1.8 1.4"/>' % (f(cx), f(cy), f(Ro + 2.6), '#b9dc62')
            + ring_text_even(cx, cy, R + ring_w / 2, text, size, G1, punct))
    waves = ''
    for k in (-1, 0, 1):
        y = cy + k * R * .3; x0 = cx + waves_side * (Ro + 2) + (-30 if waves_side < 0 else 0)
        d = 'M%s,%s' % (f(x0), f(y)) + ''.join(' q%s,%s %s,0 q%s,%s %s,0' % (f(5), f(-3.2), f(10), f(5), f(3.2), f(10)) for _ in range(3))
        waves += '<path d="%s" fill="none" stroke="%s" stroke-width="2.2" stroke-linecap="round"/>' % (d, '#cfe78c')
    return inside, ring, waves, (sc, ox, oy)

def arc_text(cx, cy, r, text, size, col, top=True, wght=800, ls=.28):
    """沿弧居中排一段字：top=True 在上半圈（字头朝外），False 在下半圈（字头朝里、从左往右读）"""
    i = C.uid('at')
    if top: d = 'M%s,%s A%s,%s 0 0 1 %s,%s' % (f(cx - r), f(cy), f(r), f(r), f(cx + r), f(cy))
    else: d = 'M%s,%s A%s,%s 0 0 0 %s,%s' % (f(cx - r), f(cy), f(r), f(r), f(cx + r), f(cy))
    return ('<path id="%s" d="%s" fill="none"/><text text-anchor="middle" style="font-family:%s;font-size:%spx;font-variation-settings:\'wght\' %d,\'BEVL\' 100;letter-spacing:%spx;fill:%s"><textPath href="#%s" startOffset="50%%">%s</textPath></text>'
            % (i, d, C.FONT, f(size), wght, f(size * ls), col, i, text))

# 换城市开关（10-23：六座解锁大屏做城市定制版）。所有写地名的地方都从 CITY 取：圆窗环字、明信片地址和邮编、日戳/邮戳、城市邮票、
# B 的路牌和右下角地标、登机牌的三字码、祝福语里的「××也在为你庆生」、底部跑马灯。切换只调 set_city('西安')，默认长沙
CITIES = {
    '长沙': dict(cn='长沙', en='CHANGSHA', code='CSX', zip='410000'),
    '西安': dict(cn='西安', en="XI'AN", code='XIY', zip='710000'),
    '北京': dict(cn='北京', en='BEIJING', code='PEK', zip='100000'),
    '南京': dict(cn='南京', en='NANJING', code='NKG', zip='210000'),
    '金华': dict(cn='金华', en='JINHUA', code='YIW', zip='321000'),
    '沈阳': dict(cn='沈阳', en='SHENYANG', code='SHE', zip='110000'),
    '淮南': dict(cn='淮南', en='HUAINAN', code='HFE', zip='232000'),          # 寿县那块：写淮南还是寿县等规格来了再定
    '哈尔滨': dict(cn='哈尔滨', en='HARBIN', code='HRB', zip='150000'),          # 10-24：红博会展购物广场
    '信阳': dict(cn='信阳', en='XINYANG', code='XAI', zip='464000'),          # 10-24：大商信阳新玛特一楼中厅（XAI = 信阳明港机场）
}
CITY = dict(CITIES['长沙'])

def city_tag(): return '%s·%s' % (CITY['en'], CITY['cn'])
def ring_text(): return "✦%s✦2026.10.27✦NAHIDA'S BIRTHDAY✦旅叶知微✦HAPPY BIRTHDAY" % city_tag()

def set_city(name):
    global LMK_CITY
    old = CITY['cn']; CITY.clear(); CITY.update(CITIES[name]); LMK_CITY = name; C.CITY_EN = CITY['en']
    for i, b in enumerate(BLESSINGS):
        if b == old + '也在为你庆生': BLESSINGS[i] = name + '也在为你庆生'

def day_stamp(cx, cy, R, col=CREAM, rot=-6, top=None, bottom="NAHIDA'S BIRTHDAY", year='2026', date='10.27', wk='TUE.', simple=False):
    """邮局日戳的版式：外圈粗环 + 内圈细环，环之间上弧写地名、下弧写活动；中间一条横带放日期——
    10.27 只占横带高度的六成、字距拉开，上面小字年份、下面小字星期，四周都留空（用户 10-22：10.27 有点拥挤）"""
    o = []; top = top or city_tag()
    o.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(cx), f(cy), f(R), col, f(R * .045)))
    ri = R * .74
    o.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(cx), f(cy), f(ri), col, f(R * .02)))
    ts = R * .115
    if not simple:
        o.append(arc_text(cx, cy, (R + ri) / 2 - ts * .36, top, ts, col, True))
        o.append(arc_text(cx, cy, (R + ri) / 2 + ts * .36, bottom, ts * .9, col, False))
    else:          # 小尺寸：环之间的字小到看不清，换成一圈短刻度
        o.append(''.join('<path d="M%s,%s L%s,%s" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (
            f(cx + (ri + (R - ri) * .3) * math.cos(a_)), f(cy + (ri + (R - ri) * .3) * math.sin(a_)), f(cx + (ri + (R - ri) * .7) * math.cos(a_)), f(cy + (ri + (R - ri) * .7) * math.sin(a_)), col, f(R * .03))
            for a_ in [math.radians(i * 15) for i in range(24) if i % 6 not in (0,)]))
    for a in (180, 0): o.append('<path d="%s" transform="translate(%s %s) scale(%s)" fill="%s"/>' % (C.K.seal(1, notch=.31), f(cx + (R + ri) / 2 * math.cos(math.radians(a))), f(cy), f(ts * .55), YEL))
    bh = ri * .7; bw = math.sqrt(ri * ri - (bh / 2) ** 2) * 2
    o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(cx - bw / 2), f(cy - bh / 2), f(bw), f(bh), col))
    ds = bh * .66
    o.append(C.T(date, ds, G1 if col in (CREAM, HALO, '#fbfdf0') else CREAM, 900, .1, cx=cx, cy=cy)[0])
    if not simple:
        o.append(C.T(year, ri * .17, col, 800, .4, cx=cx, bottom=cy - bh / 2 - ri * .08)[0])
        o.append(C.T(wk, ri * .15, col, 800, .4, cx=cx, top=cy + bh / 2 + ri * .1)[0])
    return '<g transform="rotate(%s %s %s)">%s</g>' % (f(rot), f(cx), f(cy), ''.join(o))

def postmark_fine(cx, cy, R, col=G1, rot=-12, top=None, bottom='NAHIDA FES', date='10.27', year='2026', paper=None):
    """精致邮戳（10-23 用户："邮戳不够精致，需要再仔细做一下"）：外圈粗环（墨色有几处极细的断口，像真盖出来的）+ 内圈细环；
    两环之间上弧地名、下弧活动名，左右各一颗四角星；中间一条两头圆的日期带（反白 10.27），带上小字年份、带下一道短线。paper = 反白字的颜色"""
    paper = paper or '#fcfdf3'; o = []; C_ = 2 * math.pi * R; top = top or city_tag()
    o.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s" stroke-dasharray="%s %s %s %s"/>' % (
        f(cx), f(cy), f(R), col, f(R * .065), f(C_ * .31), f(C_ * .006), f(C_ * .44), f(C_ * .004)))
    ri = R * .7
    o.append('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(cx), f(cy), f(ri), col, f(R * .028)))
    ts = R * .16; rm = (R + ri) / 2
    o.append(arc_text(cx, cy, rm - ts * .36, top, ts, col, True, 800, .2))
    o.append(arc_text(cx, cy, rm + ts * .36, bottom, ts * .92, col, False, 800, .2))
    for a in (180, 0): o.append(C.sparkle(cx + rm * math.cos(math.radians(a)), cy, ts * .55, col))          # 四角星
    bh = ri * .62; bw = math.sqrt(max(ri * ri - (bh / 2) ** 2, 1)) * 2 * .96
    o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (f(cx - bw / 2), f(cy - bh / 2), f(bw), f(bh), f(bh / 2), col))
    ds = min(bh * .72, bw * .82 / max(C.big_text_w(date, 1, 900, .04), .1))
    o.append(C.T(date, ds, paper, 900, .04, cx=cx, cy=cy)[0])
    o.append(C.T(year, ri * .2, col, 800, .18, cx=cx, bottom=cy - bh / 2 - ri * .08)[0])
    o.append('<path d="M%s,%s H%s" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (f(cx - ri * .22), f(cy + bh / 2 + ri * .17), f(cx + ri * .22), col, f(R * .03)))
    return '<g transform="rotate(%s %s %s)">%s</g>' % (f(rot), f(cx), f(cy), ''.join(o))

def cancel_lines(x0, x1, cy, gap, col=CREAM, w=1.6, n=3, wl=11.0, amp=2.4, op=.85):
    """注销线：n 道等距的波浪线，两头收细（每道画成一根线 + 两端的圆点渐小）"""
    o = []
    for k in range(n):
        y = cy + (k - (n - 1) / 2) * gap; m = int((x1 - x0) / wl)
        d = 'M%s,%s' % (f(x0), f(y)) + ''.join(' q%s,%s %s,0 q%s,%s %s,0' % (f(wl / 4), f(-amp), f(wl / 2), f(wl / 4), f(amp), f(wl / 2)) for _ in range(m))
        o.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" opacity="%s"/>' % (d, col, f(w), f(op)))
    return ''.join(o)

def icon_tile(base='#78ad0f', ink='#84b81a', size=26.0, uid_=None):
    """低对比图案平铺（照《咔库库与阿乔》的底：和底色只差约 ±10 色阶的小几何图标，整片一直慢慢平移）。
    一格 size 单位，里面放 6 个我们自己的图标：四叶印、叶子、圆环、三道波浪、菱形、纸飞机；返回 (defs, fill 用的 url)"""
    i = uid_ or C.uid('tile'); u = size / 26.0
    def at(x, y, k=1, rot=0, body=''): return '<g transform="translate(%s %s) rotate(%s) scale(%s)">%s</g>' % (f(x * u), f(y * u), f(rot), f(k * u), body)
    ic = [at(5, 5, 1, 0, '<path d="%s" fill="%s"/>' % (C.K.seal(3.6, notch=.31), ink)),
          at(18.5, 6, 1, 35, '<path d="%s" fill="%s"/>' % (C.K.leaf(7.0), ink)),
          at(12, 14, 1, 0, '<circle r="2.8" fill="none" stroke="%s" stroke-width="1.1"/>' % ink),
          at(3.5, 19, 1, 0, '<path d="M-2.6,-1.4 q.65,-.9 1.3,0 t1.3,0 t1.3,0 t1.3,0 M-2.6,.6 q.65,-.9 1.3,0 t1.3,0 t1.3,0 t1.3,0" fill="none" stroke="%s" stroke-width=".8" stroke-linecap="round"/>' % ink),
          at(21, 18.5, 1, 0, '<path d="M0,-2.6 L2,0 L0,2.6 L-2,0 Z" fill="%s"/>' % ink),
          at(12.5, 24, 1, -12, '<path d="M2.6,0 L-2.6,-1.6 L-1.2,.1 L-1.6,1.6 Z" fill="%s"/>' % ink)]
    defs = '<pattern id="%s" patternUnits="userSpaceOnUse" width="%s" height="%s"><rect width="%s" height="%s" fill="%s"/>%s</pattern>' % (i, f(size), f(size), f(size), f(size), base, ''.join(ic))
    return defs, 'url(#%s)' % i

def hero_date(x0, cy, w, dark=True):
    """A 镜头左边的大字组（第四轮，代替明信片）：小字眉题 HAPPY BIRTHDAY ✦ NAHIDA / 超大 10.27（奶白字 + 深绿边 + 平涂影）/ 浅色胶囊里的活动名。三级，左对齐"""
    o = []
    size = min(w / C.big_text_w('10.27', 1, 900, -.01), 41.0); w = C.big_text_w('10.27', size, 900, -.01)
    big_base = cy + size * .36
    o.append(C.big_text('10.27', size, x0, big_base, cols=(CREAM, '#f1f9dc'), ring=G1, ring_w=size * .07, edge=None, shadow=True, ls=-.01)[0])
    ls_ = .3
    while True:          # 眉题和 10.27 等宽
        l_, r_, _, _ = C.M3.inkm('HAPPY BIRTHDAY ✦ NAHIDA', 800, ls_); lsz = w * .98 / (r_ - l_)
        if lsz <= 5.2 or ls_ > .9: break
        ls_ += .08
    lab, lb = C.T('HAPPY BIRTHDAY ✦ NAHIDA', min(lsz, 5.2), '#e6f4c0', 800, ls_, left=x0 + size * .03, bottom=cy - size * .45)
    o.append(lab)
    nm = '「旅叶知微」第四届纳西妲生日会'; l_, r_, _, _ = C.M3.inkm(nm, 900, .04); ns = min(w * .98 / ((r_ - l_) + 1.4), 6.0)
    l_, r_, t_, b_ = C.M3.inkm(nm, 900, .04); nw = (r_ - l_) * ns
    py = cy + size * .48; ph = ns * 1.75
    o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (f(x0 + size * .03), f(py), f(nw + ns * 1.4), f(ph), f(ph / 2), CREAM))
    o.append(C.T(nm, ns, G1, 900, .04, left=x0 + size * .03 + ns * .7, cy=py + ph / 2)[0])
    return ''.join(o), (x0, lb[1], x0 + w, py + ph)

def hero_date_parts(x0, cy, w):
    """同 hero_date，但拆成部件：[(角色, svg, 锚点 x, 锚点 y, 序号)]"""
    size = min(w / C.big_text_w('10.27', 1, 900, -.01), 41.0); w = C.big_text_w('10.27', size, 900, -.01)
    base = cy + size * .36; parts = []; x = x0
    for i, ch in enumerate('10.27'):
        l, gw = C.glyph_w(ch, size, 900)
        parts.append(('date_char', C.big_text(ch, size, x, base, cols=((CREAM, '#f1f9dc')[i % 2],), ring=G1, ring_w=size * .07, edge=None, shadow=True)[0], x + gw / 2, cy, i))
        x += gw + size * -.01
    ls_ = .3
    while True:
        l_, r_, _, _ = C.M3.inkm('HAPPY BIRTHDAY ✦ NAHIDA', 800, ls_); lsz = w * .98 / (r_ - l_)
        if lsz <= 5.2 or ls_ > .9: break
        ls_ += .08
    lab, lb = C.T('HAPPY BIRTHDAY ✦ NAHIDA', min(lsz, 5.2), '#e6f4c0', 800, ls_, left=x0 + size * .03, bottom=cy - size * .45)
    parts.insert(0, ('date_label', lab, x0, lb[1], 0))
    nm = '「旅叶知微」第四届纳西妲生日会'; l_, r_, _, _ = C.M3.inkm(nm, 900, .04); ns = min(w * .98 / ((r_ - l_) + 1.4), 6.0); nw = (r_ - l_) * ns
    py = cy + size * .48; ph = ns * 1.75
    pill = '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (f(x0 + size * .03), f(py), f(nw + ns * 1.4), f(ph), f(ph / 2), CREAM)
    pill += C.T(nm, ns, G1, 900, .04, left=x0 + size * .03 + ns * .7, cy=py + ph / 2)[0]
    parts.append(('date_pill', pill, x0 + size * .03 + (nw + ns * 1.4) / 2, py + ph / 2, 0))
    return parts, (x0, lb[1], x0 + w, py + ph)

def postcard(cx, cy, w, h, rot=-5):
    """明信片（A 镜头左半边的结构）：奶白卡 + 一圈航空信斜纹边（主绿 / 暖黄 / 奶白交替）+ 右上用户的四叶印邮票 + 地址线；
    左边两行大字 To. 旅行者 / From. 纳西妲（纳西妲写给旅行者的信，字高 ≥ 4 单位）"""
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    card = C.Q.rounded((x0, y0, x1, y1), 2.2); bd = 3.0
    inner = C.Q.rounded((x0 + bd, y0 + bd, x1 - bd, y1 - bd), 1.0)
    stripes = ''.join('<path d="M%s,%s l%s,%s l%s,0 l%s,%s Z" fill="%s"/>' % (f(x0 - h + k * 4.2), f(y1 + 2), f(h + 4), f(-h - 4), f(2.1), f(-h - 4), f(h + 4), (G2, YEL)[k % 2]) for k in range(int((w + h) / 4.2) + 4))
    o = ['<path d="%s" fill="%s" opacity=".22" transform="translate(1.6 2)"/>' % (card, C.SHC),
         '<path d="%s" fill="#fbfdf0"/>' % card,
         '<mask id="pcm"><path d="%s" fill="#fff"/><path d="%s" fill="#000"/></mask><g mask="url(#pcm)">%s</g>' % (card, inner, stripes),
         '<path d="%s" fill="none" stroke="%s" stroke-width=".4"/>' % (inner, '#cfe78c')]
    mid = cx + w * .06
    o.append('<path d="M%s,%s V%s" stroke="%s" stroke-width=".45"/>' % (f(mid), f(y0 + h * .2), f(y1 - h * .14), '#cfe78c'))
    # 右半：邮票 + 三道地址线
    sw = w * .2
    o.append(C.lib('邮票邮戳/邮票（不带字）.svg', x1 - bd - 3 - sw / 2, y0 + bd + 3 + sw * .37, sw, colour=None))
    for k in range(3):
        yy = y0 + h * (.55 + .13 * k)
        o.append('<path d="M%s,%s H%s" stroke="%s" stroke-width=".5" stroke-linecap="round"/>' % (f(mid + 4), f(yy), f(x1 - bd - 4), '#b9dc62'))
    # 左半：To. / From.
    lx = x0 + bd + 5
    o.append(C.T('To.', h * .085, G2, 800, .04, left=lx, top=y0 + h * .2)[0])
    o.append(C.T('旅行者', h * .15, G1, 900, .06, left=lx, top=y0 + h * .32)[0])
    o.append(C.T('From.', h * .085, G2, 800, .04, left=lx, top=y0 + h * .58)[0])
    o.append(C.T('纳西妲', h * .15, G1, 900, .06, left=lx, top=y0 + h * .7)[0])
    return '<g transform="rotate(%s %s %s)">%s</g>' % (f(rot), f(cx), f(cy), ''.join(o))

def postcard_v2(cx, cy, w, rot=-4, v3=False):
    """明信片（第五轮，用户 10-22："明信片其实挺好的，只是设计得不好看，再大胆尝试，做完成度更高的"）。照真的明信片背面排：
      · 卡：奶白、圆角、平涂错开影；外沿一圈航空信斜纹（主绿 / 暖黄、细而整齐），里面一道细线框；
      · 顶上 POST CARD ✦ 明信片 眉题，中间一道竖分隔线（线上竖排 NAHIDA FES 2026）；
      · 左半是信：「旅行者：」/ 超大 10.27 / 「来和我一起过生日吧！」/ 右下角用户的 Nahida 签名（金色）——一句完整、看得懂的话；
      · 右半是地址：右上用户的四叶印邮票，深绿日戳压在邮票左下角、注销线从日戳往右压过邮票；
        下面三道地址线：To. 旅行者 / 地球 · 长沙 CHANGSHA / 邮编格 410000（长沙）。所有字 ≥ 4 单位"""
    if v3 and abs(w - 124.0) > .5:          # 新版：先按国金那张的 124 宽排好，再整体缩放（10-23 用户圈出：缩小后邮戳、地址线、签名挤在一起）
        return '<g transform="translate(%s %s) scale(%s)">%s</g>' % (f(cx), f(cy), f(w / 124.0), postcard_v2(0.0, 0.0, 124.0, rot, v3=True))
    h = w * .62; x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    card = C.Q.rounded((x0, y0, x1, y1), 2.6); bw = 2.0; ins = bw + 1.0
    o = ['<path d="%s" fill="%s" opacity=".24" transform="translate(1.8 2.2)"/>' % (card, C.SHC), '<path d="%s" fill="#fcfdf3"/>' % card]
    per = 5.6; stripes = ''.join('<path d="M%s,%s l%s,%s h%s l%s,%s Z" fill="%s"/>' % (f(x0 - h + k * per), f(y1 + 1), f(h + 2), f(-h - 2), f(per * .36), f(-h - 2), f(h + 2), (G2, '#f3df6a')[k % 2]) for k in range(int((w + h) / per) + 3))
    inner = C.Q.rounded((x0 + bw, y0 + bw, x1 - bw, y1 - bw), 1.4)
    o.append('<mask id="pcm2"><path d="%s" fill="#fff"/><path d="%s" fill="#000"/></mask><g mask="url(#pcm2)">%s</g>' % (card, inner, stripes))
    o.append('<path d="%s" fill="none" stroke="%s" stroke-width=".45"/>' % (C.Q.rounded((x0 + ins + .6, y0 + ins + .6, x1 - ins - .6, y1 - ins - .6), 1.0), '#c9e38f'))
    # 版心（第六轮，用户 10-22："10.27 太挤，有些文字边距不符合规范"）：四周统一留 PAD，左右两栏各自的字都量过宽度再定字号，组内紧、组间松
    PAD = 5.0; ix0, iy0, ix1, iy1 = x0 + ins + PAD, y0 + ins + PAD - .6, x1 - ins - PAD, y1 - ins - PAD
    dx = x0 + w * .55; gap = 4.5
    lx0, lx1 = ix0, dx - gap; rx0, rx1 = dx + gap, ix1; lw = lx1 - lx0
    def fit(text, size, wght, ls, maxw):
        l_, r_, _, _ = C.M3.inkm(text, wght, ls); return min(size, maxw / (r_ - l_))
    # 竖分隔线 + 竖排小字
    o.append('<path d="M%s,%s V%s" stroke="%s" stroke-width=".5"/>' % (f(dx), f(iy0 + 1), f(iy1), '#c9e38f'))
    if v3:          # 新版（10-23 用户批注："中间的分割线再细一些（字大幅缩小），可以重复两次"）
        dl = iy1 - iy0 - 1; vs = 2.5; _, vb = C.T('NAHIDA FES 2026', vs, '#a9cf5a', 800, .34, cx=0, cy=0); tl = vb[2] - vb[0]
        if 2 * tl + dl * .25 > dl: vs *= (dl * .75) / (2 * tl); tl *= (dl * .75) / (2 * tl)          # 两段之间至少留四分之一线长
        vt, vb = C.T('NAHIDA FES 2026', vs, '#a9cf5a', 800, .34, cx=0, cy=0); g_ = (dl - 2 * tl) / 3
        for k_ in range(2):
            yc = iy0 + 1 + g_ * (k_ + 1) + tl * (k_ + .5)
            o.append('<g transform="translate(%s %s) rotate(-90)"><rect x="%s" y="%s" width="%s" height="%s" fill="#fcfdf3"/>%s</g>' % (f(dx), f(yc), f(vb[0] - .9), f(vb[1] - .6), f(vb[2] - vb[0] + 1.8), f(vb[3] - vb[1] + 1.2), vt))
    else:
        vt, vb = C.T('NAHIDA FES 2026', 3.8, '#a9cf5a', 800, .3, cx=0, cy=0)
        o.append('<g transform="translate(%s %s) rotate(-90)"><rect x="%s" y="%s" width="%s" height="%s" fill="#fcfdf3"/>%s</g>' % (f(dx), f((iy0 + iy1) / 2 + 1), f(vb[0] - 1.2), f(vb[1] - .8), f(vb[2] - vb[0] + 2.4), f(vb[3] - vb[1] + 1.6), vt))
    # 左栏：眉题 / 旅行者： / 10.27 / 一句话 / 签名
    hs = fit('POST CARD ✦ 明信片', 4.2, 800, .32, lw)
    t, hb = C.T('POST CARD ✦ 明信片', hs, G2, 800, .32, left=lx0, top=iy0); o.append(t)
    t, b1 = C.T('旅行者：', 6.0, G2, 900, .06, left=lx0, top=hb[3] + 4.2); o.append(t)
    bs = min(lw * .78 / C.big_text_w('10.27', 1, 900, .05), h * .26)
    big_top = b1[3] + 2.6; big_base = big_top + bs * .74
    o.append(C.big_text('10.27', bs, lx0 - .3, big_base, cols=(G1, G3), ring=None, edge=None, shadow=False, ls=.05)[0])
    ss = fit('来和我一起过生日吧！', 5.6, 900, .04, lw)
    t, b3 = C.T('来和我一起过生日吧！', ss, G1, 900, .04, left=lx0, top=big_base + 3.2); o.append(t)
    sig = open(C.FLAT + '艺术字/Nahida签名（矢量）.svg', encoding='utf-8').read()
    inner_sig = re.sub(r'fill="[^"]*"', '', sig[sig.index('>', sig.index('<svg')) + 1:sig.rindex('</svg>')]).replace('<?xml', '')
    sw_ = lw * .4; k = sw_ / 1827; sh_ = 1204 * k
    sy_ = max(b3[3] + 1.0, iy1 - sh_ + 1.5)
    o.append('<g transform="translate(%s %s) rotate(-6) scale(%s)" fill="%s">%s</g>' % (f(lx1 - sw_), f(sy_), f(k), '#c9a94e', inner_sig))
    if not v3: o.append(C.T('——', 4.2, '#c9a94e', 800, 0, right=lx1 - sw_ - 1.2, cy=sy_ + sh_ * .45)[0])          # 新版去掉签名前的横线（用户 10-23）
    # 右栏：右上邮票（四周留 PAD），日戳压在邮票左下角、注销线往右压过邮票；下面三道地址线，字都量过宽度
    stw = min(24.0, (rx1 - rx0) * .5); sth = stw * 375.274 / 512.439; stx, sty = rx1 - stw / 2 - 1.6, iy0 + 1.6 + sth / 2
    o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width=".45" stroke-dasharray="1.2 .9"/>' % (f(stx - stw / 2 - 1.6), f(sty - sth / 2 - 1.6), f(stw + 3.2), f(sth + 3.2), '#c9e38f'))
    o.append(C.lib('邮票邮戳/邮票（不带字）.svg', stx, sty, stw))
    pmR = sth * .6; pmx, pmy = stx - stw * .52, sty + sth * .3
    o.append(cancel_lines(pmx + pmR * .9, rx1 + 1, pmy, 3.4, col=G1, w=.75, n=3, wl=6.6, amp=1.3, op=.75))
    o.append('<circle cx="%s" cy="%s" r="%s" fill="#fcfdf3" opacity=".55"/>' % (f(pmx), f(pmy), f(pmR * .74)))
    o.append(postmark_fine(pmx, pmy, pmR, col=G1, rot=-14, top=CITY['en'], bottom='NAHIDA FES') if v3 else day_stamp(pmx, pmy, pmR, col=G1, rot=-14, top=CITY['en'], bottom='2026', simple=True))
    rw_ = rx1 - rx0; ly0 = sty + sth / 2 + 7.0; lstep = (iy1 - ly0) / 2.6
    ly = [ly0 + lstep * .9, ly0 + lstep * 1.8, iy1]
    for yy in ly: o.append('<path d="M%s,%s H%s" stroke="%s" stroke-width=".5" stroke-linecap="round"/>' % (f(rx0), f(yy), f(rx1), '#bcdc76'))
    o.append(C.T('To. 旅行者', fit('To. 旅行者', 5.4, 900, .06, rw_ - 2), G1, 900, .06, left=rx0 + .8, bottom=ly[0] - 1.2)[0])
    adr = '%s %s' % (CITY['cn'], CITY['en'])
    o.append(C.T(adr, fit(adr, 4.5, 800, .1, rw_ - 2), G2, 800, .1, left=rx0 + .8, bottom=ly[1] - 1.2)[0])
    bsz = min(5.2, (rw_ - 2 - 5 * 1.0) / 6); bx_ = rx0 + .8
    for i, d in enumerate(CITY['zip']):
        o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width=".5"/>' % (f(bx_ + i * (bsz + 1.0)), f(ly[2] - bsz - 1.3), f(bsz), f(bsz), G3))
        o.append(C.T(d, bsz * .78, G1, 800, 0, cx=bx_ + i * (bsz + 1.0) + bsz / 2, cy=ly[2] - 1.3 - bsz / 2)[0])
    return '<g transform="rotate(%s %s %s)">%s</g>' % (f(rot), f(cx), f(cy), ''.join(o))

def envelope_back(cx, cy, w, rot=8):
    """航空信封（在明信片后面露出一截）：奶白、航空斜纹边、信封盖的 V 形折线"""
    h = w * .62; x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    d = C.Q.rounded((x0, y0, x1, y1), 2.2); bw = 2.4; per = 5.6
    stripes = ''.join('<path d="M%s,%s l%s,%s h%s l%s,%s Z" fill="%s"/>' % (f(x0 - h + k * per), f(y1 + 1), f(h + 2), f(-h - 2), f(per * .36), f(-h - 2), f(h + 2), ('#f08a8a', '#6d9ee0')[k % 2] if False else (G2, '#f3df6a')[k % 2]) for k in range(int((w + h) / per) + 3))
    inner = C.Q.rounded((x0 + bw, y0 + bw, x1 - bw, y1 - bw), 1.2)
    i = C.uid('env')
    o = ['<path d="%s" fill="%s" opacity=".22" transform="translate(1.6 2)"/>' % (d, C.SHC), '<path d="%s" fill="#f4f8e2"/>' % d,
         '<mask id="%s"><path d="%s" fill="#fff"/><path d="%s" fill="#000"/></mask><g mask="url(#%s)">%s</g>' % (i, d, inner, i, stripes),
         '<path d="M%s,%s L%s,%s L%s,%s" fill="none" stroke="%s" stroke-width=".55" stroke-linejoin="round"/>' % (f(x0 + bw), f(y0 + bw), f(cx), f(cy + h * .08), f(x1 - bw), f(y0 + bw), '#c9e38f')]
    return '<g transform="rotate(%s %s %s)">%s</g>' % (f(rot), f(cx), f(cy), ''.join(o))

def stamp_piece(cx, cy, w, h, inner, rot=0, val='1027'):
    """一枚邮票：奶白齿孔边 + 平涂错开影 + 里面的图（裁进内框）+ 一道细线 + 角上的面值小字"""
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    d = C.Q.stamp((x0, y0, x1, y1), n=max(5, int(round(w / 3.4))))
    bi = 2.6; ix0, iy0, ix1, iy1 = x0 + bi, y0 + bi, x1 - bi, y1 - bi
    o = ['<path d="%s" fill="%s" opacity=".24" transform="translate(1.3 1.6)"/>' % (d, C.SHC), '<path d="%s" fill="#fbfdf0"/>' % d,
         C.clip(C.rect_d(ix0, iy0, ix1, iy1), inner),
         '<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width=".4"/>' % (f(ix0), f(iy0), f(ix1 - ix0), f(iy1 - iy0), '#ffffff')]
    if val: o.append(C.T(val, h * .1, '#fbfdf0', 900, .06, right=ix1 - 1.2, top=iy0 + 1.2)[0])
    return '<g transform="rotate(%s %s %s)">%s</g>' % (f(rot), f(cx), f(cy), ''.join(o))

def stamp_inner_luggage(cx, cy, w, h):
    """邮票里的图：旅行箱那张的她（画师原画：背景 + 人物，只裁头和肩）"""
    s = C.SRC['xl']; head = w * .78; sc = head / s['head']; ex, ey = s['eye']
    ox, oy = cx - ex * sc, cy - h * .02 - ey * sc
    box = (cx - w, cy - h, cx + w, cy + h)
    bg = C.place_img('xl', 'bg', sc, ox, oy, box); ch = C.place_img('xl', 'char', sc, ox, oy, box)
    return C.CC.img(bg) + C.CC.img(ch)

def stamp_inner_city(cx, cy, w, h):
    """邮票里的图：长沙的双塔 + 太阳 + 湘江（自己画的平涂）；别的城市用定制地标里 priority 1 那件（加深一档）"""
    if CITY['cn'] != '长沙' and LMK_CITY: return stamp_inner_landmark(cx, cy, w, h)
    o = ['<rect x="%s" y="%s" width="%s" height="%s" fill="#e6f3c4"/>' % (f(cx - w), f(cy - h), f(2 * w), f(2 * h)),
         '<circle cx="%s" cy="%s" r="%s" fill="#fbeea6"/>' % (f(cx + w * .18), f(cy - h * .12), f(w * .22))]
    base = cy + h * .26
    for x_, ww, hh in ((-.16, .17, .62), (.06, .14, .5), (-.38, .12, .3), (.26, .13, .34)):
        X = cx + x_ * w; st = ww * w * .18; y = base - hh * h
        o.append('<path d="M%s,%s V%s H%s V%s H%s V%s Z" fill="%s"/>' % (f(X), f(base), f(y + st), f(X + st), f(y), f(X + ww * w), f(base), '#9cc93a' if hh > .45 else '#b9dc62'))
    o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#cfe78c"/>' % (f(cx - w), f(base), f(2 * w), f(h)))
    o.append(''.join('<path d="M%s,%s h%s" stroke="#f3f9e2" stroke-width=".5" stroke-linecap="round"/>' % (f(cx - w * .4 + k * w * .25), f(base + 2 + (k % 2) * 1.6), f(w * .14)) for k in range(4)))
    return ''.join(o)

def stamp_inner_seal(cx, cy, w, h):
    return ('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(cx - w), f(cy - h), f(2 * w), f(2 * h), G2)
            + '<path d="%s" transform="translate(%s %s)" fill="#fbfdf0"/>' % (C.K.seal(w * .3, notch=.31), f(cx), f(cy)))

def shot_meet(L, cxf=.56, pc_v3=False):
    """A 相遇（第五轮，按用户 10-22 批注）：圆继续放大（上沿不动、下面出画更多）；她稍往左对圆心；明信片右移、和圆窗贴近（中间不再空）；
    外围补上东西：明信片后面露出一只航空信封，右边是一组邮票（旅行箱的她 / 长沙双塔 / 四叶印）+ 一枚日戳，注销线从圆窗连到邮票；纸飞机在右上"""
    its = []; wide = L >= 230
    R = 60.0; ring_w = 10.0; cy = 2.0 + R + ring_w; cx = L * cxf if wide else L * .5
    tdefs, tfill = icon_tile()
    its.append(C._it('tile', tdefs + '<rect x="-60" y="-30" width="%s" height="%s" fill="%s"/>' % (f(L + 120), f(RH + 60), tfill), L / 2, 50))
    gid = C.uid('ag')
    its.append(C._it('glow', ('<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#c2e25a" stop-opacity=".7"/><stop offset=".55" stop-color="#9ccb2c" stop-opacity=".28"/><stop offset="1" stop-color="#8cbf1e" stop-opacity="0"/></radialGradient>'
                              '<rect x="-30" y="-2" width="%s" height="%s" fill="url(#%s)"/>') % (gid, f(cx), f(cy - 24), f(R * 2.3), f(L + 60), f(RH + 4), gid), cx, cy - 24))
    ring_txt = ring_text()
    inside, ring, waves, (sc, ox, oy) = postmark_window(cx, cy, R, ring_w, ring_txt, 5.2, fig=(52.0, 44.0, -5.0), waves_side=1)
    Ro = R + ring_w
    if wide:
        pw_ = min(cx - Ro - 14, 124); pcx = cx - Ro + 8 - pw_ / 2; pcy = 49.0          # 右边压住环带一点（明信片在圆窗前面）
        its.append(C._it('envelope', envelope_back(pcx - pw_ * .22, pcy + 13, pw_ * .92, 9), pcx - pw_ * .2, pcy + 12))
        rz0 = cx + Ro + 2; rz1 = L - 6; rw = rz1 - rz0
        s1w, s1h = min(rw * .5, 40), min(rw * .5, 40) * 1.22; s1x, s1y = rz0 + rw * .42, 58.0
        s2w, s2h = s1w * .78, s1w * .78 * 1.2; s2x, s2y = s1x + s1w * .62, 74.0
        s3w = s1w * .5; s3x, s3y = s1x + s1w * .66, 36.0
        its.append(C._it('cancel', cancel_lines(cx + R * .7, L + 6, 64, 6.0, col='#9fcf34', w=1.6, op=1), (cx + L) / 2, 64))
        its.append(C._it('stamps', stamp_piece(s3x, s3y, s3w, s3w * 1.2, stamp_inner_seal(s3x, s3y, s3w, s3w * 1.2), 10, val=None), s3x, s3y, 2))
        its.append(C._it('stamps', stamp_piece(s1x, s1y, s1w, s1h, stamp_inner_luggage(s1x, s1y, s1w, s1h), -6, None), s1x, s1y, 0))
        its.append(C._it('stamps', stamp_piece(s2x, s2y, s2w, s2h, stamp_inner_city(s2x, s2y, s2w, s2h), 8, CITY['cn']), s2x, s2y, 1))
        pmx, pmy, pmr = s1x + s1w * .5, s1y + s1h * .46, s1w * .36          # 日戳盖在两枚邮票的交界（不压她的脸）
        its.append(C._it('stamp_pm', '<circle cx="%s" cy="%s" r="%s" fill="#fbfdf0" opacity=".3"/>' % (f(pmx), f(pmy), f(pmr * .72)) + day_stamp(pmx, pmy, pmr, col=G1, rot=-14, top=CITY['en'], bottom='2026', simple=True), pmx, pmy))
    px_, py_ = L - 18, 14
    its.append(C._it('trail', C.dashed_path('M%s,%s C%s,%s %s,%s %s,%s' % (f(cx + R * .45), f(cy - R * .6), f(cx + R * .9), f(cy - R * 1.05), f(px_ - 26), f(py_ + 14), f(px_ - 6), f(py_ + 2)), '#d6ec9c', .6, (1.8, 1.4), .9), (cx + px_) / 2, py_ + 10))
    its.append(C._it('window', inside, cx, cy)); its.append(C._it('ring', ring, cx, cy))
    if 'tt' in C.SEQ: its.append(C._it('hero', C.seq_figure('tt', sc, ox, oy), cx - 5, 44))          # 动效：GPT 分层烘的摇摆序列
    else:
        pl = C.place_img('tt', 'char', sc, ox, oy, (cx - 180, -RH - 60, cx + 180, RH + 60))
        its.append(C._it('hero', C.figure(pl), cx - 5, 44))
    if wide:
        its.append(C._it('card', postcard_v2(pcx, pcy, pw_, -4, v3=pc_v3), pcx, pcy))
        its.append(C._it('stickers', C.png('K3_点点爱心', pcx - pw_ * .46, pcy + pw_ * .3, 11, -10) + C.png('K3_四角星黄', pcx - pw_ * .48, pcy - pw_ * .32, 8), pcx, pcy))
    its.append(C._it('plane', C.paper_plane(px_, py_, 10.0, -24), px_, py_))
    return its

LMK_CITY = '长沙'          # B 右下角的城市：用子会话做的定制地标（素材/城市地标（Codex生成，扁平）/<城市>/）；None = 代码画的剪影；换城市用 set_city()

def stamp_inner_landmark(cx, cy, w, h):
    """城市邮票的图（非长沙）：天、太阳、地面云带和长沙那枚一样，中间放定制地标 priority 1 那件；主体和暗面各加深一档，免得和浅底糊在一起"""
    import json as J
    city = os.path.join(C.WS, '素材', '城市地标（Codex生成，扁平）', LMK_CITY); cfg = J.load(open(os.path.join(city, '摆放.json'), encoding='utf-8'))
    p = sorted([q for q in cfg['pieces'] if not q.get('needs')], key=lambda q: q.get('priority', 99))[0]
    svg = open(os.path.join(city, p['name'] + '.svg'), encoding='utf-8').read()
    vw, vh = [float(v) for v in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups()]
    body = svg[svg.index('>', svg.index('<svg')) + 1:svg.rindex('</svg>')].replace('#c9e296', '#9cc93a').replace('#b5d77a', '#7fae25')
    hh = p['height']; tot = hh + cfg['foot']; k = min(w * .8 / vw, h * .5 * tot / hh / vh)          # 宽占八成、地面以上最高占一半
    base = cy + h * .26; gx, gy = cx - vw * k / 2, base - vh * k * hh / tot
    o = ['<rect x="%s" y="%s" width="%s" height="%s" fill="#e6f3c4"/>' % (f(cx - w), f(cy - h), f(2 * w), f(2 * h)),
         '<circle cx="%s" cy="%s" r="%s" fill="#fbeea6"/>' % (f(cx + w * .2), f(cy - h * .2), f(w * .2)),
         '<g transform="translate(%s %s) scale(%s)">%s</g>' % (f(gx), f(gy), f(k), body),
         '<rect x="%s" y="%s" width="%s" height="%s" fill="#cfe78c"/>' % (f(cx - w), f(base), f(2 * w), f(h))]
    o.append(''.join('<path d="M%s,%s h%s" stroke="#f3f9e2" stroke-width=".5" stroke-linecap="round"/>' % (f(cx - w * .4 + k_ * w * .25), f(base + 2 + (k_ % 2) * 1.6), f(w * .14)) for k_ in range(4)))
    return ''.join(o)

def city_landmarks(L, base, top_n=None):
    """定制地标（用户 10-23："最好把子会话的城市剪影接入"）：靠右等距排（摆放.json 的 layout），窄屏只留 priority 前 top_n 件；地平线对到 base"""
    import json as J
    LMK = os.path.join(C.WS, '素材', '城市地标（Codex生成，扁平）')
    if os.path.join(LMK, '工具') not in sys.path: sys.path.insert(0, os.path.join(LMK, '工具'))
    import landmark_kit as LK
    city = os.path.join(LMK, LMK_CITY); cfg = J.load(open(os.path.join(city, '摆放.json'), encoding='utf-8'))
    if top_n: cfg = LK.top_pieces(cfg, top_n)
    svg = LK.landmarks_svg(LK.apply_layout(cfg), city, L); dy = base - cfg['ground_y']
    return '<g transform="translate(0 %s)">%s</g>' % (f(dy), svg) if abs(dy) > 1e-6 else svg

def city_silhouette(L, base, h, t1='#e2efc2', t2='#d3e8a8', water='#dcecba', seed=4, ccx=None):
    """长沙城市剪影（第三版：自己用代码画，不用 Codex 图）。用户 10-22：城市插画比重太大、Codex 图不能占视觉重心、古建筑辨识度不高。
    所以只取辨识度最高的现代天际线：国金双塔（台阶式收顶）、梅溪湖文化艺术中心（花瓣曲面）、湘江 + 橘子洲大桥；平涂两档、无描边、和底色只差一点，当背景用。
    h = 国金高塔的高度（单位）。整片从中间往两边铺满宽度，两头渐低"""
    rng = np.random.RandomState(seed); cx = L * .5 if ccx is None else ccx; o = []
    # 后排楼群（t1）：越靠两边越矮
    x = -6
    while x < L + 6:
        w = rng.uniform(5, 10); d = abs(x - cx) / (L * .5); hh = h * rng.uniform(.28, .62) * (1 - .55 * d)
        o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (f(x), f(base - hh), f(w - .6), f(hh + 2), f(min(2.2, w * .3)), t1))
        if rng.rand() < .25: o.append('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(x + w / 2 - .4), f(base - hh - h * .08), f(.8), f(h * .08), t1))
        x += w
    # 远山（t1）
    o.append(''.join('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"/>' % (f(xx), f(base), f(rng.uniform(20, 34)), f(rng.uniform(6, 11)), t1) for xx in np.arange(-10, L + 30, 26.0)))
    # 国金双塔（t2）：台阶式收顶 + 一道竖向亮缝
    def tower(x0, w, hh):
        st = w * .16; y = base - hh
        d = 'M%s,%s V%s H%s V%s H%s V%s H%s V%s H%s V%s H%s V%s Z' % (f(x0), f(base), f(y + st * 2), f(x0 + st), f(y + st), f(x0 + st * 2), f(y), f(x0 + w - st * 2), f(y + st), f(x0 + w - st), f(y + st * 2), f(x0 + w), f(base))
        return '<path d="%s" fill="%s"/><rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (d, t2, f(x0 + w * .58), f(y + st * 2.5), f(w * .06), f(hh - st * 3), t1)
    tx = cx - 8          # 双塔正好在 cx 两侧（B 镜头里图钉就钉在它上面）
    o.append(tower(tx, 8.5, h) + tower(tx + 11, 7.0, h * .8))
    # 梅溪湖文化艺术中心（t2）：两片花瓣
    mx = cx - 30
    o.append('<path d="M%s,%s C%s,%s %s,%s %s,%s C%s,%s %s,%s %s,%s Z" fill="%s"/>' % (f(mx - 14), f(base), f(mx - 12), f(base - h * .36), f(mx + 2), f(base - h * .4), f(mx + 6), f(base - h * .2), f(mx + 2), f(base - h * .1), f(mx - 6), f(base), f(mx - 14), f(base), t2))
    o.append('<path d="M%s,%s C%s,%s %s,%s %s,%s C%s,%s %s,%s %s,%s Z" fill="%s"/>' % (f(mx - 2), f(base), f(mx + 2), f(base - h * .28), f(mx + 14), f(base - h * .3), f(mx + 18), f(base - h * .12), f(mx + 12), f(base - h * .04), f(mx + 6), f(base), f(mx - 2), f(base), t2))
    # 其他前排塔楼（t2，矮一些）
    for xx, w, k in ((cx - 12, 6, .55), (cx + 26, 6.5, .5), (cx + 36, 5, .38), (cx - 50, 6, .42)):
        o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="1.6" fill="%s"/>' % (f(xx), f(base - h * k), f(w), f(h * k + 2), t2))
        o.append(''.join('<circle cx="%s" cy="%s" r=".45" fill="%s"/>' % (f(xx + w * (.3 + .4 * (j % 2))), f(base - h * k + 3 + 3 * (j // 2)), t1) for j in range(int(h * k / 3.2) * 2 - 2)))
    # 湘江 + 橘子洲大桥：底下一条水带，几孔拱桥（t2）
    o.append('<rect x="-5" y="%s" width="%s" height="%s" fill="%s"/>' % (f(base - .2), f(L + 10), f(4.2), water))
    bx0, bx1 = cx - 78, cx - 40; deck = base - 2.6
    o.append('<rect x="%s" y="%s" width="%s" height="1.1" fill="%s"/>' % (f(bx0), f(deck), f(bx1 - bx0), t2))
    n = 5; aw = (bx1 - bx0) / n
    o.append(''.join('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="%s" stroke-width=".9"/>' % (f(bx0 + i * aw), f(base + 1.2), f(bx0 + (i + .5) * aw), f(deck - 1.2), f(bx0 + (i + 1) * aw), f(base + 1.2), t2) for i in range(n)))
    o.append(''.join('<path d="M%s,%s h%s" stroke="#f0f7dc" stroke-width=".7" stroke-linecap="round"/>' % (f(xx), f(base + 1.6 + (k % 2) * 1.2), f(rng.uniform(4, 9))) for k, xx in enumerate(np.arange(4, L, 17.0))))
    return ''.join(o)

def route_pin(x0, y0, x1, y1, label=None, sub=None):
    """一条从左到右的虚线航线（中间拱起），终点一个图钉 + 地名牌"""
    label = label or CITY['cn']; sub = sub or CITY['en']
    mx = (x0 + x1) / 2; d = 'M%s,%s Q%s,%s %s,%s' % (f(x0), f(y0), f(mx), f(min(y0, y1) - 6), f(x1), f(y1))
    o = '<path d="%s" fill="none" stroke="%s" stroke-width="1.9" stroke-linecap="round"/>' % (d, HALO)
    o += '<path d="%s" fill="none" stroke="%s" stroke-width=".8" stroke-dasharray="2.4 1.8" stroke-linecap="round"/>' % (d, G1)
    o += C.png('J2a_地图钉', x1, y1 - 7, 12)
    tag, box = C.T(label, 7.0, CREAM, 900, .08, cx=x1, top=y1 + 1.5)
    t2, b2 = C.T(sub, 4.0, G1, 800, .3, cx=x1, top=box[3] + 1.8)
    pw = max(box[2] - box[0], b2[2] - b2[0]) + 6
    plate = '<rect x="%s" y="%s" width="%s" height="%s" rx="2.4" fill="%s" stroke="%s" stroke-width="1.2"/>' % (f(x1 - pw / 2), f(y1), f(pw), f(b2[3] - y1 + 2), G1, HALO)
    plate += '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(x1 - pw / 2 + .6), f(box[3] + .9), f(pw - 1.2), f(b2[3] - box[3] + .5), YEL)
    return o, plate + tag + t2, d

def road_sign(cx, cy, h, name=None, en=None, code='G1027'):
    """中国路牌的印象（用户 10-22：有一些中国路牌的感觉，但不要真的加根杆子，要的是印象设计）：
    深绿底 + 奶白内框线、左边一个粗圆头的 ↗ 箭头、右边大字地名 + 拼音；左上角一枚高速编号牌（暖黄顶条 + G1027，小彩蛋：日期）"""
    name = name or CITY['cn']; en = en or CITY['en']
    l1, r1, _, _ = C.M3.inkm(name, 900, .06); l2, r2, _, _ = C.M3.inkm(en, 800, .22)
    ns, es = h * .44, h * .16; tw = max((r1 - l1) * ns, (r2 - l2) * es); aw = h * .52
    w = tw + aw + h * .62; x0, y0 = cx - w / 2, cy - h / 2
    o = ['<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" opacity=".22"/>' % (f(x0 + 1.4), f(y0 + 1.8), f(w), f(h), f(h * .1), C.SHC),
         '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s" stroke-width="1.2"/>' % (f(x0), f(y0), f(w), f(h), f(h * .1), '#4f8d0a', HALO),
         '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (f(x0 + h * .07), f(y0 + h * .07), f(w - h * .14), f(h * .86), f(h * .06), CREAM, f(h * .035))]
    ax, ay = x0 + h * .2 + aw / 2, cy; L_ = aw * .78
    arr = 'M%s,%s L%s,%s M%s,%s L%s,%s L%s,%s' % (f(ax - L_ / 2), f(ay + L_ / 2), f(ax + L_ / 2), f(ay - L_ / 2), f(ax - L_ * .05), f(ay - L_ / 2), f(ax + L_ / 2), f(ay - L_ / 2), f(ax + L_ / 2), f(ay + L_ * .05))
    o.append('<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/>' % (arr, CREAM, f(h * .11)))
    tx = x0 + h * .3 + aw
    o.append(C.T(name, ns, CREAM, 900, .06, left=tx, bottom=cy + h * .1)[0])
    o.append(C.T(en, es, '#dff0b0', 800, .22, left=tx + .3, top=cy + h * .18)[0])
    # 高速编号牌
    sw_, sh_ = h * .62, h * .36; sx_, sy_ = x0 - h * .08, y0 - sh_ * .7
    o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s" stroke-width="1"/>' % (f(sx_), f(sy_), f(sw_), f(sh_), f(sh_ * .2), G2, HALO))
    o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>' % (f(sx_ + .8), f(sy_ + .8), f(sw_ - 1.6), f(sh_ * .26), f(sh_ * .12), YEL))
    o.append(C.T(code, sh_ * .44, CREAM, 900, .04, cx=sx_ + sw_ / 2, cy=sy_ + sh_ * .62)[0])
    return ''.join(o), (x0, y0, x0 + w, y0 + h)

def shot_depart(L):
    """B 出发（第四轮，按用户 10-22 批注）：人物更大；标语保留、放大；太阳的环字放大、整圈环绕；「长沙」改成中国路牌的印象；城市剪影以后每个城市各做一套（city_silhouette 的 ccx / 颜色已参数化）"""
    its = []; wide = L >= 230
    b = dict(C.BAND['light']); b['giant'] = None
    bg = C.band_fill(b, C.rect_d(-30, -2, L + 30, RH + 2), -30, L + 30, 0)
    sx, sy, sr = (L - 34, 31.0, 15.5) if wide else (L * .8, 28, 13)
    gid = C.uid('bg')
    bg += ('<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff6c8" stop-opacity=".9"/><stop offset="1" stop-color="#fff6c8" stop-opacity="0"/></radialGradient>'
           '<rect x="-30" y="-2" width="%s" height="%s" fill="url(#%s)"/>') % (gid, f(sx), f(sy), f(sr * 4.2), f(L + 60), f(RH + 4), gid)
    its.append(C._it('band', bg, L / 2, 50))
    # 天上：很淡的经纬线（地图的印象）+ 三朵扁平云，让画面不空
    grid = ''.join('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="#e3efc4" stroke-width=".55" stroke-dasharray="1.6 1.6"/>' % (f(-10), f(y_), f(L / 2), f(y_ - 18), f(L + 10), f(y_)) for y_ in (24, 46, 68))
    grid += ''.join('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="#e3efc4" stroke-width=".55" stroke-dasharray="1.6 1.6"/>' % (f(x_), f(-4), f(x_ + 14), f(50), f(x_), f(104)) for x_ in np.arange(40, L, 64.0))
    its.append(C._it('grid', grid, L / 2, 50))
    its.append(C._it('clouds', C.png('J2b_云朵', L * .55, 14, 26, 0) + C.png('J2a_云朵', L * .72, 52, 18, 0) + C.png('J2b_云朵', L * .4, 82, 15, 0), L / 2, 40))
    sr = sr + 1.5
    sun = '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width=".6"/>' % (f(sx), f(sy), f(sr + 2.8), '#f3e6ad')
    sun += '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(sx), f(sy), f(sr), '#fbeea6')
    sun += C.clip(C.circle_d(sx, sy, sr), '<g fill="#f5df84">%s</g>' % C.CC.halftone(sx - sr, sy, sx + sr, sy + sr, 1.9, .55, lambda x, y: max(0, (y - sy) / sr) ** 1.2, '#f5df84'))
    sun += ring_text_even(sx, sy, sr + 9.2, "✦ NAHIDA'S BIRTHDAY ✦ 10.27 ", 4.8, '#e2cf84')          # 用户 10-22：外圈字太挤、太深 → 字少、圈大、颜色淡
    sun += '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width=".5" stroke-dasharray="1.4 1.2"/>' % (f(sx), f(sy), f(sr + 14.8), '#f0e3a8')
    its.append(C._it('sun', sun, sx, sy))
    base = HUD_TOP - 7.5; ccx = sx - 4
    if LMK_CITY:          # 地标 + 地面云带（盖住地标的地基）
        its.append(C._it('city', city_landmarks(L, base), ccx, base)); its.append(C._it('bank', C.rail_bottom(L, clouds=True), L / 2, 95))
    else: its.append(C._it('city', city_silhouette(L, base, 30.0, t1='#deedbc', t2='#c9e296', ccx=ccx), ccx, base))
    hx = L * .19 if wide else L * .4
    s = C.SRC['xl']; x0, y0, x1, y1 = s['bbox']; sc = 152.0 / (y1 - y0)          # 用户 10-22：角色更大一点
    ox = hx - (x0 + x1) / 2 * sc; oy = -16 - y0 * sc
    # 路牌（在双塔左边，挂在城市上空）+ 航线
    rs, rb = road_sign(ccx - 48, 70.0, 24.0)
    rx0, ry0 = hx + 8, 92; rx1, ry1 = rb[0] + 4, rb[3] + .5
    P0, P1, P2, P3 = (rx0, ry0), (hx + 70, 80), (rx1 - 50, 96), (rx1, ry1)
    d = 'M%s,%s C%s,%s %s,%s %s,%s' % (f(P0[0]), f(P0[1]), f(P1[0]), f(P1[1]), f(P2[0]), f(P2[1]), f(P3[0]), f(P3[1]))
    bz = lambda t: tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b_ + 3 * (1 - t) * t * t * c + t ** 3 * e for a, b_, c, e in zip(P0, P1, P2, P3))
    route = '<path d="%s" fill="none" stroke="%s" stroke-width="2.4" stroke-linecap="round"/>' % (d, HALO)
    route += '<path d="%s" fill="none" stroke="%s" stroke-width=".9" stroke-dasharray="2.6 1.9" stroke-linecap="round"/>' % (d, G1)
    its.append(C._it('route', route, (rx0 + rx1) / 2, 85))
    if 'xl' in C.SEQ: its.append(C._it('hero', C.seq_figure('xl', sc, ox, oy), hx, 50, foot=oy + 3309 * sc * .97))
    else:
        pl = C.place_img('xl', 'char', sc, ox, oy, (ox + x0 * sc - 1, -RH - 60, ox + x1 * sc + 1, RH + 60))
        its.append(C._it('hero', C.figure(pl), hx, 50))
    its.append(C._it('sign', rs, (rb[0] + rb[2]) / 2, (rb[1] + rb[3]) / 2))
    (qx, qy), (qx2, qy2) = bz(.8), bz(.82)
    its.append(C._it('plane', C.paper_plane(qx, qy - 1.2, 9.0, math.degrees(math.atan2(qy2 - qy, qx2 - qx))), qx, qy))
    if wide:          # 标语拆成部件给动效用：「这一次，」逐字落下、深绿色块从左往右展开、白字逐字弹出、一道光扫过、英文收字距、两颗星闪
        left_ = hx + 56 + max(0.0, (359 - L) * .16); right_ = min(rb[0] - 14, sx - sr - 20); tx = (left_ + right_) / 2; tw = right_ - left_          # 屏越窄她的披帛越靠近标语（国美 +6）
        s1 = tw * .9 / C.big_text_w('在现实里与你相约', 1, 900, .02); s0 = s1 * 1.12
        bh_ = s1 * 1.36; h_top = 3 + s0 * .88; h_bot = bh_ + 4.5 + 4.6 * .8          # 用户 10-22：标语整组垂直居中（「这一次，」顶 → 英文底，中线对画面内容区的中线）
        by0 = (HUD_TOP / 2) - (h_bot - h_top) / 2; by1 = by0 + bh_; bym = (by0 + by1) / 2; rot = -3
        line1 = '这一次，'; w0 = C.big_text_w(line1, s0, 900, .03); x_ = tx - tw * .2 - w0 / 2
        for i, ch in enumerate(line1):
            l_, gw = C.glyph_w(ch, s0, 900); gw += s0 * .1 if ch in '，' else 0
            its.append(C._it('sl_c1', C.big_text(ch, s0, x_, by0 - 3, cols=((G1, G2)[i % 2],))[0], x_ + gw / 2, by0 - 3 - s0 * .36, i))
            x_ += gw + s0 * .03
        rg = lambda body: '<g transform="rotate(%s %s %s)">%s</g>' % (f(rot), f(tx), f(bym), body)
        its.append(C._it('sl_block', rg('<rect x="%s" y="%s" width="%s" height="%s" rx="1.8" fill="%s"/>' % (f(tx - tw * .5 + 2), f(by0 + 2.2), f(tw), f(by1 - by0), '#b9dc62')
                                        + '<rect x="%s" y="%s" width="%s" height="%s" rx="1.8" fill="%s" stroke="%s" stroke-width="1"/>' % (f(tx - tw * .5), f(by0), f(tw), f(by1 - by0), G1, HALO)), tx - tw * .5, bym))
        line2 = '在现实里与你相约'; w2 = C.big_text_w(line2, s1, 900, .02); x_ = tx - w2 / 2
        for i, ch in enumerate(line2):
            l_, gw = C.glyph_w(ch, s1, 900)
            its.append(C._it('sl_c2', rg(C.big_text(ch, s1, x_, bym + s1 * .36, cols=(('#fbfdf0', '#eaf6c8')[i % 2],), ring=None, edge=None, shadow=False)[0]), x_ + gw / 2, bym, i))
            x_ += gw + s1 * .02
        bh = by1 - by0
        its.append(C._it('sl_shine', rg('<path d="M%s,%s l%s,0 l%s,%s l%s,0 Z" fill="#ffffff" opacity=".55"/>' % (f(tx - tw * .5 - 10), f(by0 + .6), f(6), f(-bh * .35), f(bh - 1.2), f(-6))), tx - tw * .5, bym))
        es_, els_ = 4.6, .5; _, eb_ = C.caps('SEE YOU IN REALITY', es_, G2, els_, cx=tx, top=by1 + 4.5)
        if eb_[2] - eb_[0] > tw: els_ = .4; _, eb_ = C.caps('SEE YOU IN REALITY', es_, G2, els_, cx=tx, top=by1 + 4.5); es_ = max(3.6, es_ * tw / (eb_[2] - eb_[0]))          # 10-23 国美：英文比色块宽、左头被她的手挡住 → 收到色块宽
        its.append(C._it('sl_en', C.caps('SEE YOU IN REALITY', es_, G2, els_, cx=tx, top=by1 + 4.5)[0], tx, by1 + 7))          # 用户 10-22：文字居中
        its.append(C._it('sl_star', C.sparkle(tx + tw * .52, by0 - 1, 2.0, YEL) + C.sparkle(tx - tw * .5 - 3, by1 + 1, 1.5, '#fbfdf0'), tx, bym))
    its.append(C._it('stickers', C.png('K4_热气球一对', sx - sr - 30, 14, 14, 0), sx, 20))
    return its

LIME = C.LIME
def ticket_plate(x0, y0, x1, y1, stub=.24, fill='#fbfcef', ring=LIME):
    """车票底板：四角往里凹的圆缺（芙宁娜第四格的票签），右边 stub 比例是票根（齿孔虚线隔开，上下各一个半圆缺口）"""
    r = (y1 - y0) * .11
    d = C.Q.ticket((x0, y0, x1, y1), r=r)
    xs = x1 - (x1 - x0) * stub
    notch = '<circle cx="%s" cy="%s" r="%s"/><circle cx="%s" cy="%s" r="%s"/>' % (f(xs), f(y0), f(r * .55), f(xs), f(y1), f(r * .55))
    cid = C.uid('tk')
    mask = '<mask id="%s"><path d="%s" fill="#fff"/><g fill="#000">%s</g></mask>' % (cid, d, notch)
    o = [mask, '<g mask="url(#%s)">' % cid,
         '<path d="%s" fill="%s" stroke="%s" stroke-width="1.4" stroke-linejoin="round"/>' % (d, HALO, HALO),
         '<path d="%s" fill="%s"/>' % (d, fill),
         C.sp(d, (x0 + x1) / 2, (y0 + y1) / 2, 1 - 3.2 / (x1 - x0), 1 - 3.2 / (y1 - y0), 'fill="none" stroke="%s" stroke-width=".3"' % ring),
         '<path d="M%s,%s V%s" stroke="%s" stroke-width=".34" stroke-dasharray=".9 .8" stroke-linecap="round"/>' % (f(xs), f(y0 + r * .9), f(y1 - r * .9), '#a9d04a'),
         '</g>']
    return ''.join(o), d, xs

def boarding_pass(cx, cy, w, rot=-3):
    """登机牌（自己画的版式，不用 Codex 图）：SMR 须弥 → CSX 长沙。左边主票、右边票根；字都 ≥ 4 单位"""
    h = w * .42; x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    plate, d, xs = ticket_plate(x0, y0, x1, y1, stub=.27, fill='#fbfdf0', ring='#cfe78c')
    o = [plate]
    hb = h * .2          # 顶上一条主绿色带
    o.append(C.clip(d, '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(x0), f(y0), f(w), f(hb), G1)))
    o.append(C.T('BOARDING PASS', hb * .42, CREAM, 800, .32, left=x0 + w * .05, cy=y0 + hb / 2)[0])
    o.append(C.T('登机牌', hb * .5, CREAM, 900, .1, right=xs - w * .03, cy=y0 + hb / 2)[0])
    mx0, mx1 = x0 + w * .05, xs - w * .04
    Y = lambda k: y0 + h * k
    o.append(C.T('FROM', h * .065, G2, 800, .3, left=mx0, top=Y(.25))[0])
    o.append(C.T('TO', h * .065, G2, 800, .3, right=mx1, top=Y(.25))[0])
    o.append(C.T('SMR', h * .3, G1, 900, .04, left=mx0, top=Y(.33))[0])
    o.append(C.T(CITY['code'], h * .3, G1, 900, .04, right=mx1, top=Y(.33))[0])
    o.append(C.T('须弥 SUMERU', h * .072, G2, 800, .1, left=mx0, top=Y(.58))[0])
    o.append(C.T('%s %s' % (CITY['cn'], CITY['en']), h * .072, G2, 800, .1, right=mx1, top=Y(.58))[0])
    pmx = (mx0 + mx1) / 2; pmy = Y(.44)
    o.append('<path d="M%s,%s H%s" stroke="%s" stroke-width=".6" stroke-dasharray="1.6 1.2"/>' % (f(pmx - w * .06), f(pmy), f(pmx + w * .03), G3))
    o.append(C.paper_plane(pmx + w * .065, pmy, h * .13, 0))
    o.append('<path d="M%s,%s H%s" stroke="%s" stroke-width=".45"/>' % (f(mx0), f(Y(.7)), f(mx1), '#cfe78c'))
    cells = [('DATE', '2026.10.27'), ('FLIGHT', 'NHDFES'), ('GATE', '1027')]          # 右边空出来给日戳
    cws = [.34, .27, .2]; xx = mx0
    for (k, v), cw in zip(cells, cws):
        o.append(C.T(k, h * .055, G2, 800, .3, left=xx, top=Y(.75))[0])
        o.append(C.T(v, h * .078, G1, 900, .04, left=xx, top=Y(.84))[0]); xx += (mx1 - mx0) * cw
    sx = (xs + x1) / 2
    o.append(C.T('NAHIDA', h * .09, G1, 900, .12, cx=sx, top=y0 + hb + h * .1)[0])
    o.append(C.T('FES 2026', h * .06, G2, 800, .3, cx=sx, top=y0 + hb + h * .23)[0])
    bars = ''.join('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(sx - h * .26 + k * h * .03), f(y1 - h * .42), f(h * (.012 if k % 3 else .02)), f(h * .26), G1) for k in range(18))
    o.append(bars)
    return '<g transform="rotate(%s %s %s)">%s</g>' % (f(rot), f(cx), f(cy), ''.join(o))

def cabin_window(cx, top, w, h):
    """飞机舷窗：竖向的大圆角窗，外圈奶白框 + 里圈浅绿框，窗里是淡黄到浅绿的天空和两朵扁平云；返回 (窗里, 框)"""
    r = w * .46; x0, x1, y1 = cx - w / 2, cx + w / 2, top + h
    d = C.Q.rounded((x0, top, x1, y1), r)
    gid = C.uid('sky')
    sky = ('<linearGradient id="%s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbf3c8"/><stop offset="1" stop-color="#e6f3c4"/></linearGradient>' % gid
           + '<rect x="%s" y="%s" width="%s" height="%s" fill="url(#%s)"/>' % (f(x0), f(top), f(w), f(h), gid))
    for (ux, uy, k) in ((.28, .3, 1.0), (.74, .52, .8), (.4, .72, .7)):
        X, Y, Rr = x0 + w * ux, top + h * uy, w * .1 * k
        sky += ''.join('<circle cx="%s" cy="%s" r="%s" fill="#ffffff"/>' % (f(X + dx * Rr), f(Y + dy * Rr), f(Rr * rr)) for dx, dy, rr in ((-1.1, .2, .7), (0, 0, 1), (1.1, .25, .75)))
        sky += '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="#ffffff"/>' % (f(X - Rr * 1.8), f(Y), f(Rr * 3.6), f(Rr * .9), f(Rr * .45))
    inside = C.clip(d, sky)
    frame = ('<path d="%s" fill="none" stroke="%s" stroke-width="7.5"/>' % (C.Q.rounded((x0 - 3, top - 3, x1 + 3, y1 + 3), r + 3), CREAM)
             + '<path d="%s" fill="none" stroke="%s" stroke-width=".6"/>' % (C.Q.rounded((x0 - 6.8, top - 6.8, x1 + 6.8, y1 + 6.8), r + 6.8), G2)
             + '<path d="%s" fill="none" stroke="%s" stroke-width="2.2"/>' % (C.Q.rounded((x0 + 1.1, top + 1.1, x1 - 1.1, y1 - 1.1), r - 1.1), '#d6ec9c')
             + '<path d="%s" fill="none" stroke="%s" stroke-width=".5" stroke-dasharray="1.6 1.2"/>' % (C.Q.rounded((x0 - 3, top - 3, x1 + 3, y1 + 3), r + 3), '#b9dc62'))
    return inside, frame

def shot_landmarks(L):
    """D 登机牌（第四轮，按用户 10-22 批注）：登机牌放大、占左半边；她不再叠在票后面，移到右边、站在一扇飞机舷窗前（头发冲出窗框）；
    背景和 A 一样加设计感：主绿底 + 低对比图标平铺（动效里慢慢平移）+ 票后面一团柔光 + 两条很淡的大弧航线"""
    its = []; wide = L >= 230
    tdefs, tfill = icon_tile(base='#8dc01e', ink='#98ca2d')
    its.append(C._it('tile', tdefs + '<rect x="-60" y="-30" width="%s" height="%s" fill="%s"/>' % (f(L + 120), f(RH + 60), tfill), L / 2, 50))
    bw = min(L * .5, 176) if wide else L * .8; bx = (bw / 2 + 20) if wide else L * .5; h = bw * .42; by = 46.0
    gid = C.uid('dg')
    its.append(C._it('glow', ('<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#d6ef80" stop-opacity=".75"/><stop offset="1" stop-color="#a6d236" stop-opacity="0"/></radialGradient>'
                              '<rect x="-30" y="-2" width="%s" height="%s" fill="url(#%s)"/>') % (gid, f(bx), f(by), f(bw * .75), f(L + 60), f(RH + 4), gid), bx, by))
    arcs = ''.join('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="#c2e26a" stroke-width=".9" stroke-dasharray="2.6 2.1" opacity=".9"/>' % (f(-10), f(yy), f(L * .55), f(yy - amp), f(L + 10), f(yy - 14)) for yy, amp in ((82, 70), (100, 96)))
    its.append(C._it('arcs', arcs, L / 2, 60))
    if wide:
        wx = bx + bw / 2 + (L - (bx + bw / 2)) / 2 + 4; ww = min(L - (bx + bw / 2) - 40, 96); wt = 12.0
        inside, frame = cabin_window(wx, wt, ww, RH + 10)
        its.append(C._it('window', inside + frame, wx, 50))
        s = C.SRC['tt']; head = min(ww * .45, 42); sc = head / s['head']; ex, ey = s['eye']
        ox, oy = wx - ex * sc, 56 - ey * sc          # 头顶上露出一截天空和云，舷窗读得出来
        if 'tt' in C.SEQ: its.append(C._it('hero', C.seq_figure('tt', sc, ox, oy), wx, 56))
        else:
            pl = C.place_img('tt', 'char', sc, ox, oy, (wx - 120, -RH - 60, wx + 120, RH + 60))
            its.append(C._it('hero', C.figure(pl), wx, 56))
    its.append(C._it('pass', boarding_pass(bx, by, bw, rot=-3), bx, by))
    a_ = math.radians(-3); lx_, ly_ = bw * .33, h * .2
    sx_, sy_ = bx + lx_ * math.cos(a_) - ly_ * math.sin(a_), by + lx_ * math.sin(a_) + ly_ * math.cos(a_)
    its.append(C._it('stamp', '<circle cx="%s" cy="%s" r="%s" fill="#fbfdf0" opacity=".85"/>' % (f(sx_), f(sy_), f(h * .2)) + day_stamp(sx_, sy_, h * .2, col=G1, rot=-16, top=CITY['en'], bottom='NAHIDA FES', simple=False), sx_, sy_))
    its.append(C._it('stickers', C.png('K3_四角星黄', bx + bw / 2 + 2, by - h * .5, 9) + C.png('K3_闪光', bx - bw / 2 - 2, by + h * .45, 8), bx, by))
    return its

E_VARIANTS = {          # E 的中心文字可以换（用户 10-22：10.27 / 纳西妲生日快乐 / 生日会全名 / 英文都可以，或者轮动）；每版换一套贴纸和底色
    '1027': dict(band='main', stickers=('K4_明信片', 'J2b_登机牌票根', 'K3_闪光')),
    'title': dict(band='deep', stickers=('K3_礼物盒', 'K4_热气球一对', 'K3_四角星黄')),
    'name': dict(band='main', stickers=('K4_相机挂带', 'J2a_指南针', 'K3_四角星绿')),
    'en': dict(band='deep', stickers=('K3_蝴蝶结', 'K3_音符', 'K3_点点爱心')),
}

def stamp_frame(L, fill, y1=92.4, inset=3.0, bw=4.6):
    """整屏做成一张大邮票（E 的第三轮排版）：奶白齿孔边（一圈半圆小缺口）+ 里面一道细线；返回 (边框 svg, 内框矩形)"""
    x0, y0, x1 = inset, inset, L - inset
    o = ['<rect x="%s" y="%s" width="%s" height="%s" fill="#fbfdf0"/>' % (f(x0), f(y0), f(x1 - x0), f(y1 - y0))]
    r = 1.25; step = 3.6
    bites = ''.join('<circle cx="%s" cy="%s" r="%s"/>' % (f(x), f(y0), f(r)) for x in np.arange(x0 + step / 2, x1, step))
    bites += ''.join('<circle cx="%s" cy="%s" r="%s"/>' % (f(x), f(y1), f(r)) for x in np.arange(x0 + step / 2, x1, step))
    bites += ''.join('<circle cx="%s" cy="%s" r="%s"/>' % (f(x0), f(y), f(r)) for y in np.arange(y0 + step / 2, y1, step))
    bites += ''.join('<circle cx="%s" cy="%s" r="%s"/>' % (f(x1), f(y), f(r)) for y in np.arange(y0 + step / 2, y1, step))
    o.append('<g fill="%s">%s</g>' % (fill, bites))
    ix0, iy0, ix1, iy1 = x0 + bw, y0 + bw, x1 - bw, y1 - bw
    return ''.join(o), (ix0, iy0, ix1, iy1)

def shot_wish(L, variant='1027'):
    """E 祝福（第三轮）：整屏是一张大邮票——齿孔奶白边、里面是同心环（邮戳荡开的波纹）、两个对角印着小字（像邮票上的面值和国名）；
    中心文字四版可换 / 轮动，比上一版大；三张贴纸贴着文字块的两个对角（不再散在屏幕两边）；不放底部云带"""
    v = E_VARIANTS[variant]; its = []; wide = L >= 230; cy = 47.5
    fill = {'main': '#8dc01e', 'deep': '#78ad0f'}[v['band']]
    ring_col = {'main': '#a8d63e', 'deep': '#8cbf24'}[v['band']]
    frame, (ix0, iy0, ix1, iy1) = stamp_frame(L, fill)
    inner = '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(ix0), f(iy0), f(ix1 - ix0), f(iy1 - iy0), fill)
    rings = ''.join('<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width="%s" opacity="%s"/>' % (f(L / 2), f(cy), f(r_), ring_col, f(1.3 if k % 2 == 0 else .55), f(max(.25, 1 - k * .09))) for k, r_ in enumerate(range(36, 220, 10)))
    gid = C.uid('eg')
    glow = ('<radialGradient id="%s" cx="%s" cy="%s" r="60" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ffffff" stop-opacity=".22"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>'
            '<rect x="%s" y="%s" width="%s" height="%s" fill="url(#%s)"/>') % (gid, f(L / 2), f(cy), f(ix0), f(iy0), f(ix1 - ix0), f(iy1 - iy0), gid)
    ln = '<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width=".5"/>' % (f(ix0 + 2.2), f(iy0 + 2.2), f(ix1 - ix0 - 4.4), f(iy1 - iy0 - 4.4), '#e8f4c8')
    corner = (C.T('NAHIDA FES·2026', 4.6, '#eef7d6', 800, .3, left=ix0 + 6, top=iy0 + 5.5)[0]
              + C.T(city_tag(), 4.6, '#eef7d6', 800, .3, right=ix1 - 6, bottom=iy1 - 5.5)[0])
    its.append(C._it('band', '<rect x="-30" y="-2" width="%s" height="%s" fill="%s"/>' % (f(L + 60), f(RH + 4), fill) + frame + inner
                     + C.clip(C.rect_d(ix0, iy0, ix1, iy1), rings + glow) + ln + corner, L / 2, cy))
    if variant == '1027':
        size = 58.0; w = C.big_text_w('10.27', size, 900, .08)
        its.append(C._it('big', C.big_text_c('10.27', size, L / 2, cy + size * .36, cols=(CREAM, '#eef7d6'), ring=G1, ring_w=1.5, edge=None, shadow=True, ls=.08), L / 2, cy))
        t1, b1 = C.T('HAPPY BIRTHDAY', 7.2, CREAM, 800, .58, cx=L / 2, bottom=cy - size * .42 - 4.5)
        t2, b2 = C.T('「旅叶知微」第四届纳西妲生日会', 6.4, '#f3fae0', 900, .12, cx=L / 2, top=cy + size * .42 + 4.5)
        its.append(C._it('sub', t1 + t2 + '<path d="M%s,%s h%s M%s,%s h%s" stroke="%s" stroke-width=".8"/>' % (f(b1[0] - 26), f((b1[1] + b1[3]) / 2), f(18), f(b1[2] + 8), f((b1[1] + b1[3]) / 2), f(18), '#d6ec9c'), L / 2, cy))
        tb = (L / 2 - w / 2, b1[1], L / 2 + w / 2, b2[3])
    elif variant == 'title':
        k = 98.0 / 1073; lt, box = C.PS.title_chars(L / 2, cy - 24, k, cols=(CREAM, '#eef7d6'), shadow=HALO, sh=(0, 0))
        its.append(C._it('big', '<g opacity=".25" transform="translate(1.1 1.4)">%s</g>' % C.K.ring_copy(lt, C.SHC, 4.4) + C.K.ring_copy(lt, G1, 4.0) + lt, L / 2, cy))
        sc_, sh_ = C.ET.script(L / 2, 0, 60)
        t2, b2 = C.T('2026.10.27', 6.0, '#f3fae0', 900, .3, cx=L / 2, top=box[3] + 3)
        its.append(C._it('sub', '<g transform="translate(0 %s)">%s%s</g>' % (f(box[1] - sh_ * .8), C.K.ring_copy(sc_, '#4f8d0a', 2.2), sc_) + t2, L / 2, cy))
        tb = (box[0], box[1] - sh_ * .8, box[2], b2[3])
    elif variant == 'name':
        s0 = 36.0; w = C.big_text_w('「旅叶知微」', s0, 900, .04)
        its.append(C._it('big', C.big_text_c('「旅叶知微」', s0, L / 2, cy - 1, cols=(CREAM, '#eef7d6'), ring=G1, ring_w=1.4, edge=None, shadow=True, ls=.04), L / 2, cy))
        t1, b1 = C.T('第四届纳西妲生日会', 13.0, CREAM, 900, .16, cx=L / 2, top=cy + 6)
        t2, b2 = C.T('THE 4TH NAHIDA BIRTHDAY FESTIVAL 2026', 4.8, '#dff0b0', 800, .42, cx=L / 2, top=b1[3] + 4)
        its.append(C._it('sub', t1 + t2, L / 2, cy))
        tb = (min(L / 2 - w / 2, b2[0]), cy - 1 - s0 * .8, max(L / 2 + w / 2, b2[2]), b2[3])
    else:
        s0 = 13.0; s1 = 46.0; w = C.big_text_w('NAHIDA', s1, 900, .06)
        t1, b1 = C.T('HAPPY BIRTHDAY', s0, '#f3fae0', 900, .34, cx=L / 2, bottom=cy - 15)
        its.append(C._it('sub', t1, L / 2, b1[1]))
        its.append(C._it('big', C.big_text_c('NAHIDA', s1, L / 2, cy - 9 + s1 * .74, cols=(CREAM, '#eef7d6'), ring=G1, ring_w=1.5, edge=None, shadow=True, ls=.06), L / 2, cy))
        tb = (min(L / 2 - w / 2, b1[0]), b1[1], max(L / 2 + w / 2, b1[2]), cy - 9 + s1 * .74)
    if wide:          # 两张主贴纸贴着文字块的左上角、右下角（压住一点），小的点在另一个对角
        a_, b_, c_ = v['stickers']
        its.append(C._it('stickers', C.png(a_, tb[0] - 24, tb[1] + 18, 28, -10) + C.png(b_, tb[2] + 24, tb[3] - 12, 28, 8) + C.png(c_, tb[2] + 12, tb[1] + 3, 9, 0), L / 2, cy))
    return its

# 开场纸面上的祝福语涟漪（用户 10-23：圆形创意不错，但旁边还有点空 → 涟漪用文字，几千上万个对纳西妲的祝福语，多圈交错反向环绕）
BLESSINGS = ['纳西妲生日快乐', 'Happy Birthday, Nahida', '小吉祥草王生日快乐', '10.27 生日快乐', '愿你被这个世界温柔以待', '愿每一个梦都开出花',
             '旅叶知微', '和你一起看遍须弥之外的风景', '今天也想对你说一声谢谢', 'See you in reality', '愿你永远好奇、永远自由', '草木都在为你生长',
             '第四届纳西妲生日会', '这一次，在现实里与你相约', '世界因你而更清澈', '岁岁年年，与你相约', 'Nahida, you are loved', '小草神生日快乐',
             '愿你天天开心', '欢迎来到现实世界', '整座城市都在为你亮灯', '每一片叶子都在说生日快乐', '愿你的笑容一直这样明亮', '谢谢你守护了须弥的梦',
             '世上所有的知识都会奔向你', '一路繁花，一路有你', '快快乐乐，平平安安', '每年的 10.27 都想陪你过', '来自旅行者的祝福', 'Happy 10.27',
             '愿智慧的光照亮每一天', '生辰吉乐', '和你一起去旅行', 'Wishing you a world of wonder', '今天的风也在祝你生日快乐', '%s也在为你庆生' % CITY['cn'],
             '一起读懂这个世界', '愿所有美好如约而至', 'With love from all travelers', '永远的小吉祥草王']          # 不写「长沙见」之类的线下约定（长沙没有确认的线下场）

def _tw(txt, size, ls=.06):
    """粗估一段字的排版宽度（只用来决定一圈放多少字，最后由 textLength 精确撑满）"""
    w = 0.0
    for ch in txt:
        if ch == ' ': w += .3
        elif ord(ch) >= 0x2E80: w += 1.0
        elif ch == '✦': w += .9
        elif ch.isalpha() or ch.isdigit(): w += .58
        else: w += .35
    return size * (w + ls * len(txt))

CAPS_RING = "HAPPY BIRTHDAY NAHIDA  ✦  10.27  ✦  FROM ALL TRAVELERS WITH LOVE  ✦  "
# 层次（用户 10-23：文字涟漪缺层次，看不清每句没关系，但要有重点）：三层拉开大小、粗细、深浅、疏密、转速——
#   重点句 hero：又大又深、认得出，一圈只摆两句，正好落在屏幕左右两边看得见的弧段里，左边的走逆时针路径，两边都从上往下读；圈上一道细虚线连着
#   中层 mid：中号、偏深的祝福语，整圈排满
#   底纹 tex：最小字号（4 单位，规范下限）、很淡、转得快，铺满其余的圈；英文大写圈 caps 字距拉开、更疏
RING_PLAN = ['tex', ('hero', '纳西妲生日快乐', 8.2, G1), 'tex', 'mid', 'tex', 'caps', 'tex', 'tex',
             ('hero', 'Happy Birthday, Nahida', 5.6, '#6aa513'), 'tex', 'mid', 'tex', 'tex', 'caps', 'tex',
             ('hero', '愿你被这个世界温柔以待', 6.0, '#86bb2a'), 'tex', 'tex', 'mid', 'tex', 'tex', 'caps', 'tex', 'tex', 'tex', 'mid', 'tex', 'tex', 'tex']
TIER = dict(tex=dict(size=4.0, wght=600, ls=.06, col='#c2df84', op=.5, v=(12.0, 17.0)),
            mid=dict(size=5.3, wght=800, ls=.06, col='#86bb2a', op=.85, v=(7.0, 10.0)),
            caps=dict(size=4.2, wght=800, ls=.5, col='#a9d356', op=.7, v=(14.0, 18.0)))

def visible_arcs(cx, cy, r, view, margin=3.0):
    """半径 r 的圆在画面 view=(L, H) 里看得见的弧段（底部跑马灯那 7 个单位不算）：[(中心角°, 弧长单位)]，按弧长从长到短"""
    L, H = view; ang = np.arange(0, 360, .5); xs = cx + r * np.cos(np.radians(ang)); ys = cy + r * np.sin(np.radians(ang))
    vis = (xs > margin) & (xs < L - margin) & (ys > margin) & (ys < H - 7.5)
    if vis.all(): return [(-90.0, 2 * math.pi * r)]
    if not vis.any(): return []
    k0 = int(np.argmin(vis)); vis = np.roll(vis, -k0); ang = np.roll(ang, -k0); runs = []; i = 0
    while i < len(vis):
        if vis[i]:
            j = i
            while j < len(vis) and vis[j]: j += 1
            a0, a1 = ang[i], ang[j - 1]; a1 = a1 + 360 if a1 < a0 else a1
            runs.append(((a0 + a1) / 2, math.radians(a1 - a0) * r)); i = j
        else: i += 1
    return sorted(runs, key=lambda q: -q[1])

def blessing_rings(cx, cy, r_start=80.0, r_end=224.0, seed=7, t_mid=1.0, view=None):
    """一圈圈祝福语（SVG textPath），按 RING_PLAN 分重点 / 中层 / 底纹三层；越往外整体越淡；相邻两圈反向转。
    每圈带一份金色的同款（hi），脉冲经过时叠上去闪一下。t_mid = 重点句摆正的时刻（开场纸面开满前后）。
    返回给播放器的列表：svg / hi / r / 出现时刻 / 角速度 / 不透明度"""
    rng = np.random.RandomState(seed); out = []; nb = len(BLESSINGS); kb = 0
    half = lambda e: (e[2] if isinstance(e, tuple) else TIER[e]['size']) * .55
    def circle_d(r, cw=True):
        sw = 1 if cw else 0
        return 'M%s,%s a%s,%s 0 1 %d %s,0 a%s,%s 0 1 %d %s,0' % (f(cx - r), f(cy), f(r), f(r), sw, f(2 * r), f(r), f(r), sw, f(-2 * r))
    def tstyle(size, wght, ls, fill, halo=False):
        st = "font-family:%s;font-size:%spx;font-variation-settings:'wght' %d,'BEVL' 100;letter-spacing:%spx;fill:%s" % (C.FONT, f(size), wght, f(size * ls), fill)
        if halo: st += ';stroke:%s;stroke-width:%s;stroke-linejoin:round;paint-order:stroke' % (CREAM, f(size * .24))
        return st
    r = r_start; prev = None
    for idx, e in enumerate(RING_PLAN):
        if prev is not None: r += half(prev) + half(e) + (2.4 if isinstance(e, tuple) or isinstance(prev, tuple) else 1.1)
        if r > r_end: break
        prev = e; fade = (1 - (r - r_start) / (r_end - r_start + 60)) ** .7; circ = 2 * math.pi * r
        sgn = 1 if idx % 2 == 0 else -1
        if isinstance(e, tuple):
            _, phrase, size, col = e
            v = 4.0 * sgn; w = math.degrees(v / r)
            s_lo, s_hi = max(-1, (0 - cy) / r), min(1, (RH - cy) / r)
            thR = (math.degrees(math.asin(s_lo)) + math.degrees(math.asin(s_hi))) / 2 - w * t_mid          # 右边可见弧段的正中（t_mid 时转到这里）
            thL = 180 - thR - 2 * w * t_mid                                                                 # 左边对称位置（转动方向相同，所以也要补偿）
            spots = [(thR, True), (thL, False)]
            if view is not None:          # 多比例：取最长的两段看得见的弧，放得下这句才放；上半圈和右边走顺时针、下半圈和左边走逆时针（字都是正的 / 从上往下读）
                plen = _tw(phrase, size, .08) * 1.08; spots = []
                for thc, alen in visible_arcs(cx, cy, r, view)[:2]:
                    if alen < plen: continue
                    a_ = (thc + 180) % 360 - 180
                    spots.append((thc - w * t_mid, -135 < a_ < 45))
                if not spots: continue
            def ring_svg(fill, deco=True):
                # 每句一条自己的圆路径，起点放在这句的正对面 → 句子落在路径正中（startOffset 50%），不会跨过路径接头被截掉
                o = ''
                if deco: o += '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width=".5" stroke-dasharray="1.4 1.8" opacity=".7"/>' % (f(cx), f(cy), f(r), col)
                for th, cw in spots:
                    uid = C.uid('bh'); ph = math.radians(th + 180); sw = 1 if cw else 0
                    x0, y0 = cx + r * math.cos(ph), cy + r * math.sin(ph)
                    d = 'M%s,%s A%s,%s 0 1 %d %s,%s A%s,%s 0 1 %d %s,%s' % (f(x0), f(y0), f(r), f(r), sw, f(2 * cx - x0), f(2 * cy - y0), f(r), f(r), sw, f(x0), f(y0))
                    o += '<path id="%s" d="%s" fill="none"/><text dy="%s" text-anchor="middle" style="%s"><textPath href="#%s" startOffset="50%%">%s</textPath></text>' % (uid, d, f(size * .36), tstyle(size, 900, .08, fill, halo=deco), uid, phrase)
                return o
            out.append(dict(svg=ring_svg(col), hi=ring_svg('#e0b232', False), r=r, t_in=.32 + (r - 74) / 340.0, w=w, op=min(1, .55 + .45 * fade), tier='hero'))
            continue
        T = TIER[e]; size = T['size']
        if e == 'caps':
            n = max(1, int(round(circ / _tw(CAPS_RING, size, T['ls'])))); txt = CAPS_RING * n
        else:
            txt = ''
            while _tw(txt, size) < circ * .985:
                txt += BLESSINGS[kb % nb] + '  ✦  '; kb += 1
            while _tw(txt, size) > circ * 1.02 and '  ✦  ' in txt[:-5]:          # 去掉多出来的一段，再用 textLength 撑满整圈（接缝就是一个 ✦）
                txt = txt[:txt[:-5].rfind('  ✦  ') + 5]
        def ring_svg(fill):
            uid = C.uid('br')
            return ('<path id="%s" d="%s" fill="none"/><text dy="%s" style="%s"><textPath href="#%s" textLength="%s" lengthAdjust="spacing">%s</textPath></text>'
                    % (uid, circle_d(r), f(size * .36), tstyle(size, T['wght'], T['ls'], fill), uid, f(circ * .997), txt.replace('&', '&amp;')))
        v = (T['v'][0] + (T['v'][1] - T['v'][0]) * rng.rand()) * sgn
        out.append(dict(svg=ring_svg(T['col']), hi=ring_svg('#e4bb3c'), r=r, t_in=.32 + (r - 74) / 340.0, w=math.degrees(v / r), op=max(.16, T['op'] * fade), tier=e))
    return out

def cbez(p1x, p1y, p2x, p2y):
    """CSS cubic-bezier 缓动（和 Remotion Easing.bezier 一样），给 Python 这边算纸面圆洞什么时候扫到哪"""
    def f(x):
        if x <= 0: return 0.0
        if x >= 1: return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(42):
            u = (lo + hi) / 2
            if 3 * (1 - u) ** 2 * u * p1x + 3 * (1 - u) * u * u * p2x + u ** 3 < x: lo = u
            else: hi = u
        u = (lo + hi) / 2
        return 3 * (1 - u) ** 2 * u * p1y + 3 * (1 - u) * u * u * p2y + u ** 3
    return f

def paper_r(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (t0, r0, _), (t1, r1, ez) in zip(keys, keys[1:]):
        if t <= t1:
            e = (t - t0) / max(1e-6, t1 - t0); return r0 + (r1 - r0) * (cbez(*ez)(e) if ez else e)
    return keys[-1][1]

def paper_reach(keys, r):
    """纸面圆洞半径第一次到 r 的时刻"""
    lo, hi = keys[0][0], keys[-1][0]
    for _ in range(50):
        m = (lo + hi) / 2
        if paper_r(keys, m) < r: lo = m
        else: hi = m
    return hi

def open_keys(R, rmax, t0=.4):
    """开场纸面：邮戳盖下 → 圆洞先开到圆窗大小（她在窗里升起）→ 停一下 → 从圆窗往外退开露出整个画面"""
    return [[t0, 0.0, None], [t0 + .72, R, [.3, .6, .25, 1]], [t0 + .87, R, None], [t0 + 2.07, rmax, [.5, 0, .18, 1]]]

def choreo_meet(its, L, sun, T_out=4.1, keys=None, ctr=None, Ro=70.0, hole_r=None):
    """A 的动效（第三版，用户 10-22：开头的擦屏"不太清楚这是什么东西"）：满屏奶白纸上先盖一个邮戳（就是圆窗的环），
    圆窗从邮戳里打开、她在窗里升起；纸面再从圆窗往外退开（洞边带涟漪），外围的明信片、信封、邮票等纸面扫到哪里就从哪里被推出来——
    重要的东西先到、次要的按离圆心远近叠着出；T_out 起转场到 B（同物接）"""
    sx, sy, ss = sun; cx, cy = ctr
    t_ro = paper_reach(keys, Ro + 1)
    def reach(it, back=22.0):
        d = math.hypot(it['x'] - cx, it['y'] - cy); return paper_reach(keys, max(Ro + 1, d - back))
    def push(it, k=12.0):          # 从更靠近圆心的地方往外推到位（涟漪推开的感觉）
        d = max(1e-6, math.hypot(it['x'] - cx, it['y'] - cy)); return -(it['x'] - cx) / d * k, -(it['y'] - cy) / d * k
    for it in its:
        r = it['role']; a = dict(enter='none', t=0, dur=.3, par=.5, idle=None)
        hole = dict(t=T_out + .35, dur=1.25, hole=True, x=sx, y=sy, r=hole_r or L * 1.25)
        fly = dict(t=T_out + .15, dur=1.15, x=sx, y=sy, s=ss)
        if r == 'tile': a.update(par=.2, idle=dict(kind='scroll', vx=-8.0, vy=-4.0, size=26.0), exit=hole)          # 用户：最下层背景平移再快一点
        elif r == 'glow': a.update(enter='fade', t=t_ro, dur=1.0, par=.3, idle=dict(kind='breathe', amp=.04, per=3.6), exit=hole)
        elif r == 'card':
            dx, dy = push(it, 14); a.update(enter='slide', t=reach(it, 40) - .1, dur=1.05, dx=dx, dy=dy, par=.85, exit=dict(t=T_out, dur=.9, dy=120))
        elif r == 'envelope':
            dx, dy = push(it, 16); a.update(enter='slide', t=reach(it, 40) - .16, dur=1.1, dx=dx, dy=dy, par=.8, exit=dict(t=T_out - .04, dur=.9, dy=120))
        elif r == 'stamps': a.update(enter='pop', t=reach(it, 14) - .06 + .08 * it['ci'], dur=.8, s0=.7, rot0=-10, fade=True, par=.95, idle=dict(kind='bob', amp=.5, per=3.2, ph=it['ci']), exit=dict(t=T_out, dur=.8, dy=110))
        elif r == 'window': a.update(par=.7, exit=fly, fade_out=[T_out + 1.25, .2])          # 和 sunfill 一起淡掉（不然 B 的太阳位置留着一个森林小圆）
        elif r == 'ring': a.update(t=.1, par=.7, idle=dict(kind='rotate', speed=10.0), exit=dict(fly, op=0))
        elif r == 'hero': a.update(enter='rise', t=.6, dur=1.5, dy=46, par=1.0, idle=dict(kind='bob', amp=.6, per=4.0), exit=dict(t=T_out, dur=.8, dy=120))          # 下沉快一点，少和 B 的她同框
        elif r == 'cancel': a.update(enter='wipeL', t=t_ro + .05, dur=.95, par=.6, exit=dict(t=T_out - .05, dur=.6, op=0))
        elif r == 'trail': a.update(enter='wipeL', t=t_ro + .35, dur=1.0, par=.9, exit=dict(t=T_out, dur=.5, op=0))
        elif r == 'plane':
            dx, dy = push(it, 18); a.update(enter='slide', t=reach(it, 10) - .05, dur=1.1, dx=dx, dy=dy, par=1.0, idle=dict(kind='bob', amp=1.2, per=2.2), exit=dict(t=T_out - .1, dur=.9, dx=60, dy=-50))
        elif r == 'stickers': a.update(enter='pop', t=reach(it, 8) + .06 * it['ci'], dur=.75, s0=.3, rot0=-12, par=1.05, idle=dict(kind='bob', amp=.6, per=2.6), exit=dict(t=T_out, dur=.7, dy=100))
        elif r == 'sunfill': a.update(enter='fade', t=T_out + .3, dur=.7, par=.7, exit=fly, fade_out=[T_out + 1.3, .25])          # 10-23：飞到位、B 的太阳出来后就淡掉（A 的层在 B 上面，不淡掉会压住 B 的标语卡）
        it['a'] = a
    for it in its:          # stamp_pm 等邮票都落定了再盖
        if it['role'] == 'stamp_pm':
            t_st = max([e['a']['t'] for e in its if e['role'] == 'stamps'] or [1.6])
            it['a'] = dict(enter='pop', t=t_st + .45, dur=.55, s0=1.5, fade=True, par=.95, idle=None, exit=dict(t=T_out, dur=.8, dy=110))
    # 用户 10-23：「可能是层级问题」——A 的层在 B 上面，圆洞只裁了底纸，她和明信片、邮票往下退时压在 B 的新纸面和洞边涟漪上。
    # 纸面上的东西都跟底纸一起被同一个圆洞裁掉（退场动作照旧）；圆窗和环字飞进太阳（同物接），不裁
    cut = dict(t=T_out + .35, dur=1.25, x=sx, y=sy, r=hole_r or L * 1.25)
    for it in its:
        if it['role'] in ('hero', 'card', 'envelope', 'stamps', 'stamp_pm', 'stickers', 'cancel', 'trail', 'plane'): it['a']['cut'] = cut

def choreo_depart(its, L, T0=4.1, T_end=8.8, pre=.4):
    """B 的动效（第二版，节奏放舒展）：底被 A 的圆洞露出来；太阳接住 A 飞过来的圆窗；城市往上长、她带残影滑进来、标语和城市生长重叠；路牌翻出来、航线画到路牌"""
    for it in its:
        r = it['role']; a = dict(enter='none', t=T0, dur=.3, par=.5, idle=None)
        if r == 'band': a.update(par=.2)
        elif r == 'sun': a.update(enter='fade', t=T0 + 1.22, dur=.3, par=.4, idle=dict(kind='breathe', amp=.02, per=3.4))
        elif r == 'city': a.update(enter='grow', t=T0 + .75, dur=1.1, par=.5)
        elif r == 'hero': a.update(enter='slide', t=T0 + .85, dur=1.6, dx=-L * .4, par=1.0, ghost=True, idle=dict(kind='rock', amp=.6, per=4.0, bob=.25, px=it['x'], py=it.get('foot', 92)))          # 用户：弹簧感太强 → 摇摆幅度 2°→0.6°、周期 2→4 秒（和序列帧同步）、上下颠几乎去掉
        elif r == 'sl_c1': a.update(enter='pop', t=T0 + 1.15 + .1 * it['ci'], dur=.9, s0=.3, dy=-18, rot0=-16, fade=True, par=.9, bump=dict(t=T0 + 3.7 + .07 * it['ci'], dur=.5, amp=.06))
        elif r == 'sl_block': a.update(enter='unroll', t=T0 + 1.45, dur=.85, par=.9)
        elif r == 'sl_c2': a.update(enter='pop', t=T0 + 1.75 + .06 * it['ci'], dur=.75, s0=.55, dy=7, fade=True, par=.9)
        elif r == 'sl_shine': a.update(enter='sweep', t=T0 + 2.55, dur=.85, dx=it['x'] * 0 + 140, par=.9)
        elif r == 'sl_en': a.update(enter='track', t=T0 + 2.3, dur=1.0, par=.9)
        elif r == 'sl_star': a.update(enter='pop', t=T0 + 3.0, dur=.6, s0=0, par=.9, idle=dict(kind='twinkle', per=1.8))
        elif r == 'grid': a.update(enter='fade', t=T0 + .6, dur=1.0, par=.3)
        elif r == 'clouds': a.update(enter='fade', t=T0 + .9, dur=1.2, par=.45, idle=dict(kind='bob', amp=.8, per=4.0))
        elif r == 'route': a.update(enter='wipeL', t=T0 + 1.8, dur=1.3, par=.8)
        elif r == 'sign': a.update(enter='unroll', t=T0 + 2.0, dur=.8, par=.9)
        elif r == 'plane': a.update(enter='slide', t=T0 + 1.9, dur=1.3, dx=-70, dy=8, par=1.0, idle=dict(kind='bob', amp=1.2, per=2.0))
        elif r == 'stickers': a.update(enter='pop', t=T0 + 2.3, dur=.8, s0=.3, par=1.05, idle=dict(kind='bob', amp=1.2, per=2.8))
        if r not in ('sun', 'band'):          # 用户：A→B 中间帧太空 → B 整体提前，A 的圆洞打开时底下已经在长
            a['t'] -= pre
            if a.get('bump'): a['bump']['t'] -= pre
        it['a'] = a

def export_test(key, which='A', ph=600, dur=4.8):
    """单镜动效小样：动效/public/test_<镜头>/scene.json（Remotion 合成 id = test<镜头>）"""
    import shutil, json as J
    title, W, H = C.SCREENS[key]; n, rr, rows = C.solve(W, H); L = rr
    pw = int(round(ph * L / RH)); C.CC.PX = pw / L
    slug = 'test_' + which.lower(); od = os.path.join(C.WS, '动效', 'public', slug); imd = os.path.join(od, 'img')
    if os.path.isdir(od): shutil.rmtree(od)
    os.makedirs(imd)
    its = shot_meet(L)
    sun = (L * .83 + 4, 27.0, 15.0 / 61.0)
    b = dict(C.BAND['light']); b['giant'] = None
    light = C._it('lightbg', C.band_fill(b, C.rect_d(-30, -2, L + 30, RH + 2), -30, L + 30, 0), sun[0], sun[1])
    k = next(i for i, it in enumerate(its) if it['role'] == 'trail'); its.insert(k, light)
    choreo_meet(its, L, sun)
    copied = {}
    def rew(m_):
        src = m_.group(1)
        if src not in copied:
            nm = '%03d%s' % (len(copied), os.path.splitext(src)[1]); shutil.copy(src, os.path.join(imd, nm)); copied[src] = nm
        return 'href="@@IMG@@/%s"' % copied[src]
    items = [dict(id=e['id'], role=e['role'], x=e['x'], y=e['y'], a=e['a'], svg=re.sub(r'href="file://([^"]+)"', rew, e['svg'])) for e in its]
    hud = C.rail_bottom(L)
    items.append(dict(id='hud', role='hud', x=L / 2, y=95, a=dict(enter='none', t=0, dur=.3, par=0, idle=None), svg=hud))
    data = dict(key=key, title=title, L=L, H=RH, W_px=pw, H_px=ph, fps=30, dur=dur, defs=C.PD.DEFS, rows=1, seq={},
                wipes=dict(leaf_in=[0.0, .62]), shots=[dict(name=which, t0=-1, t1=99, cam=dict(t0=.3, t1=3.7, s0=1.0, s1=1.03, x0=1.5, x1=-1.5), items=items)])
    J.dump(data, open(os.path.join(od, 'scene.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('导出', od, len(items), '元素', pw, ph)

def export_seq(key, ph=600, fps=30, ver='15'):
    """第二版分镜的整段动效（15 秒：A → B → 圆泡 → C，叶子擦屏首尾相接）→ 动效/public/v2_<slug>/scene.json，Remotion 合成 id = v2<slug>"""
    import shutil, json as J
    title, W, H = C.SCREENS[key]; n, rr, rows = C.solve(W, H); L = rr
    pw = int(round(ph * L / RH)); C.CC.PX = pw / L
    slug = 'v2_' + C.SLUG[key]; od = os.path.join(C.WS, '动效', 'public', slug); imd = os.path.join(od, 'img')
    if os.path.isdir(od): shutil.rmtree(od)
    os.makedirs(imd)
    ppu = ph / RH; C.SEQ.clear(); sqroot = os.path.join(C.WS, '动效', 'public', '_seq')
    for k_ in ('xl', 'tt'):          # tt = 抬头 GPT 全套拆分烘的序列（用户 10-22：现在就用 GPT 给的）
        cands = sorted(((float(d.split('_', 1)[1]), d) for d in os.listdir(sqroot) if d.startswith(k_ + '_') and os.path.exists(os.path.join(sqroot, d, '位置.json'))), key=lambda c: c[0])
        pick = next((c for c in cands if c[0] >= ppu - .05), cands[-1] if cands else None)
        if pick: C.SEQ[k_] = (pick[1], J.load(open(os.path.join(sqroot, pick[1], '位置.json'))))
    T_AB, B0, SW_IN, SW_OUT, C0 = 4.1, 4.1, 8.75, 9.5, 9.7          # 第二版：A 多停 0.5 秒、转场拉长到约 1.2 秒
    sun = (L - 34, 31.0, 17.0 / 70.0)
    A = shot_meet(L)
    win = next(e for e in A if e['role'] == 'window'); k_ = next(i for i, e in enumerate(A) if e['role'] == 'ring')
    A.insert(k_ + 1, C._it('sunfill', '<circle cx="%s" cy="%s" r="%s" fill="#fbeea6"/>' % (f(win['x']), f(win['y']), f(52.0 + 9.0)), win['x'], win['y']))
    ring = A[k_]; Rw, Ro = 60.0, 70.0          # shot_meet 的圆窗半径和环带外沿
    corners = [(0, 0), (L, 0), (0, RH), (L, RH)]
    rmax1 = max(math.hypot(win['x'] - x_, win['y'] - y_) for x_, y_ in corners) + 12
    k1 = open_keys(Rw, rmax1)
    choreo_meet(A, L, sun, T_AB, keys=k1, ctr=(win['x'], win['y']), Ro=Ro)
    rim = C._it('rim', '', sun[0], sun[1]); rim['a'] = dict(enter='none', t=T_AB + .35, dur=1.25, r=L * 1.25, par=0, idle=None); A.append(rim)
    stamp = dict(id='ring_stamp', role='ring_stamp', x=ring['x'], y=ring['y'], svg=ring['svg'],
                 a=dict(enter='pop', t=.1, dur=.55, s0=1.4, rot0=-14, fade=True, par=.7, idle=dict(kind='rotate', speed=10.0), exit=dict(t=paper_reach(k1, Ro + 1) - .05, dur=.4, op=0)))
    B = shot_depart(L); choreo_depart(B, L, B0, SW_IN)
    Cm = C.main_items(rows, L); Cm.append(C.flyby(L)); C.choreo_main(Cm, L, C0)
    for it in Cm:
        if it['role'] == 'title_char': it['a']['bump'] = dict(t=C0 + 3.2 + .09 * it['ci'], dur=.5, amp=.07)
        if it['role'] == 'sparkle': it['a']['bump'] = dict(t=C0 + 3.7, dur=.55, amp=.5)
        if it['a'].get('dur'): it['a']['dur'] *= 1.2          # C 的入场也放舒展一点
    Cm[-1]['a'] = dict(enter='flyby', t=C0 + 2.3, dur=2.0, par=0, idle=None, y0=24.0, amp=8.0)
    tc = [e for e in Cm if e['role'] == 'title_char']
    tcx, tcy = (sum(e['x'] for e in tc) / len(tc), sum(e['y'] for e in tc) / len(tc)) if tc else (L / 2, 45)
    Sw = C.shot_swarm(L); C.choreo_swarm(Sw, L, SW_IN, SW_OUT, tcx, tcy)
    for it in Sw:          # 圆泡涌进来、散开都放慢一点
        it['a']['dur'] *= 1.3
        if 'out_dur' in it['a']: it['a']['out_dur'] *= 1.25
    hud = C._it('hud', C.rail_bottom(L, clouds=False), L / 2, 95); hud['a'] = dict(enter='fade', t=paper_reach(k1, Ro + 1) - .1, dur=.45, par=0, idle=None)          # 圆窗打开时跑马灯条别横在窗里，纸面退开再出来
    rmax2 = max(math.hypot(tcx - x_, tcy - y_) for x_, y_ in corners) + 12
    rings = blessing_rings(win['x'], win['y'], Ro + 9.5, rmax1 - 4, t_mid=paper_reach(k1, Rw - .5))
    print('祝福语涟漪', len(rings), '圈，约', sum(len(re.sub(r'<[^>]+>', '', r_['svg'])) for r_ in rings), '字')
    paper = [dict(cx=win['x'], cy=win['y'], keys=k1, rmax=rmax1, rim_from=Ro, shot='A', over=[stamp], rings=rings,
                  pulses=[dict(t=.32, v=340.0, r0=74.0, amp=.45, w=9.0), dict(t=paper_reach(k1, Rw - .5), v=300.0, r0=74.0, amp=.4, w=11.0)]),
             dict(cx=tcx, cy=tcy, keys=[[14.0, rmax2, None], [14.95, 0.0, [.55, 0, .35, 1]]], rmax=rmax2, rim_from=0.0)]          # 结尾往标题收拢成满屏奶白 = 开头
    # 镜头：不再往一边平移（用户 10-22：画面慢慢往左飘走、不稳定）→ 只有很轻的推近 + 左右轻晃 + 呼吸
    shots = [dict(name='B', t0=B0, t1=SW_OUT + .6, cam=dict(t0=B0 + .8, t1=SW_IN, s0=1.0, s1=1.02, x0=0, x1=0, sway=1.0, per=6.0, zb=.003), items=B),
             dict(name='A', t0=-1, t1=T_AB + 1.5, cam=dict(t0=.5, t1=T_AB, s0=1.0, s1=1.025, x0=0, x1=0, sway=.8, per=6.0, zb=.003), items=A),
             dict(name='C', t0=C0 - .3, t1=99, cam=dict(t0=C0 + .2, t1=14.6, s0=1.0, s1=1.012, x0=0, x1=0, sway=1.2, per=5.2, zb=.004), items=Cm),
             dict(name='S', t0=SW_IN - .05, t1=SW_OUT + 2.0, cam=None, items=Sw),
             dict(name='HUD', t0=-1, t1=99, cam=None, items=[hud])]
    copied = {}
    def rew(m_):
        src = m_.group(1)
        if src not in copied:
            nm = '%03d%s' % (len(copied), os.path.splitext(src)[1]); shutil.copy(src, os.path.join(imd, nm)); copied[src] = nm
        return 'href="@@IMG@@/%s"' % copied[src]
    out = [dict(name=sh['name'], t0=sh['t0'], t1=sh['t1'], cam=sh['cam'], items=[dict(id=e['id'], role=e['role'], x=e['x'], y=e['y'], a=e['a'], svg=re.sub(r'href="file://([^"]+)"', rew, e['svg'])) for e in sh['items']]) for sh in shots]
    data = dict(key=key, title=title, L=L, H=RH, W_px=pw, H_px=ph, fps=fps, dur=15.0, defs=C.PD.DEFS, seq={v[0]: v[1].get('frames', 120) for v in C.SEQ.values()}, seqT={v[0]: v[1].get('period', 4) for v in C.SEQ.values()},
                wipes=dict(), paper=paper, shots=out)          # 第三版：叶尖擦屏换成邮戳纸面开合
    J.dump(data, open(os.path.join(od, 'scene.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('导出', od, [(sh['name'], len(sh['items'])) for sh in out], '图片', len(copied), pw, ph, C.SEQ.keys())

def render_board(items, L, out, ph=600, hud=True, clouds=True):
    body = ''.join(it['svg'] for it in items)
    if hud: body += C.rail_bottom(L, clouds)
    pw = int(round(ph * L / RH)); C.CC.PX = pw / L
    svg = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d" viewBox="0 0 %s %s"><defs>%s</defs>%s</svg>' % (pw, ph, f(L), f(RH), C.PD.DEFS, body)
    C.K.render_svg(svg, out, pw, ph, C.CACHE); print(out)

if __name__ == '__main__':
    key = sys.argv[1] if len(sys.argv) > 1 else '国金'
    title, W, H = C.SCREENS[key]; n, rr, rows = C.solve(W, H); L = rr
    C.CC.PX = 600 / RH
    which = sys.argv[2] if len(sys.argv) > 2 else 'AB'
    if which == '小样A': export_test(key, 'A'); sys.exit()
    if which == '整段': export_seq(key, int(sys.argv[3]) if len(sys.argv) > 3 else 600, int(sys.argv[4]) if len(sys.argv) > 4 else 30); sys.exit()
    if 'A' in which: render_board(shot_meet(L), L, os.path.join(OUTD, '%s_A相遇.png' % key), clouds=False)
    if 'B' in which: render_board(shot_depart(L), L, os.path.join(OUTD, '%s_B出发.png' % key))
    if 'D' in which: render_board(shot_landmarks(L), L, os.path.join(OUTD, '%s_D地标.png' % key), clouds=False)
    if 'E' in which:
        for v in E_VARIANTS: render_board(shot_wish(L, v), L, os.path.join(OUTD, '%s_E祝福_%s.png' % (key, v)), clouds=False)
        ims = [Image.open(os.path.join(OUTD, '%s_E祝福_%s.png' % (key, v))) for v in E_VARIANTS]
        w_, h_ = ims[0].size; g = Image.new('RGB', (w_ * 2 + 24, h_ * 2 + 24), (250, 250, 246))
        for i, im in enumerate(ims): g.paste(im.convert('RGB'), ((i % 2) * (w_ + 24), (i // 2) * (h_ + 24)))
        g.save(os.path.join(OUTD, '%s_E祝福.png' % key))
    if 'C' in which:
        body = ''; band = 0
        for i, (mods, xs, idx) in enumerate(rows):
            svg, band = C.build_row(mods, xs, L, band); body += svg
        render_board([dict(svg=body)], L, os.path.join(OUTD, '%s_C总构图.png' % key), hud=False)
