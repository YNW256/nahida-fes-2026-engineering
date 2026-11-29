# -*- coding: utf-8 -*-
"""第二版分镜·多比例（用户 10-23："我们有更多比例需求……从竖屏到超超超长横屏都可以尝试……不同比例的呈现可能需要你按需调整，仔细思考方案"）
单位：短边 = 100（横屏高 100、宽 L = W/H×100；竖屏宽 100、高 = H/W×100）。六档 P/S/M/W/U/X 的做法见 设计规范.md 第八节。
    python3 ratios.py 总览                 每个比例出 A/B/C 静帧，拼成 输出/多比例/多比例总览.jpg
    python3 ratios.py 导出 <名字> [短边px] [fps]   导出动效场景 + 写 public/v3/manifest.json（合成 id = v3_<slug>）
"""
import os, sys, math, re, json, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cs as C
import shots_v2 as S
from cs import f, RH, G1, G2, CREAM, HALO, YEL

OUTD = os.path.join(C.WS, '输出', '多比例'); os.makedirs(OUTD, exist_ok=True)
PUB = os.path.join(C.WS, '动效', 'public')

RATIOS = {          # 名字: (标题, W, H)
    '竖屏9比16': ('竖屏 9:16', 1080, 1920), '竖屏3比4': ('竖屏 3:4', 1536, 2048),
    '云玺中上': ('云玺潮汇·中上', 2240, 2120), '云玺右': ('云玺潮汇·右', 3648, 2304), '地铁': ('公交地铁电视 16:9', 1920, 1080),
    '国美': ('黄兴国美', 4860, 1512), '国金': ('长沙之星国金屏', 8616, 2400), '云玺左下': ('云玺潮汇·左下', 7392, 1632),
    '超长8比1': ('超长横屏 8:1', 8000, 1000), '天府式': ('天府式长卷 15.7:1', 15700, 1000),
    '曲江银泰竖': ('西安曲江银泰·竖屏', 1000, 1333), '曲江银泰横': ('西安曲江银泰·横屏', 1333, 1000),
    '南京新街口': ('南京新街口苏宁·16:9', 1920, 1080),
    '金华竖': ('金华江北银泰·竖屏', 1080, 1440), '金华横': ('金华江北银泰·横屏', 1440, 1080),          # 主办写 1080*1440（横图），同西安两版都做
    '寿县横屏': ('寿春环球港·舞台横屏', 4096, 1088), '寿县大屏': ('寿春环球港·舞台大屏', 2560, 1792), '寿县侧屏': ('寿春环球港·舞台侧屏', 769, 1792),
    '信阳新玛特': ('大商信阳新玛特·16:9', 1920, 1080),
    '哈尔滨红博': ('哈尔滨红博会展购物广场·16:9', 1920, 1080),
    '沈阳3840': ('沈阳北一路万达·3840×1080', 3840, 1080), '沈阳4000': ('沈阳北一路万达·4000×3000', 4000, 3000),          # 10-23：主办写 1000*1333【横板】，方向对不上，两版都做
}
SLUG3 = {'竖屏9比16': 'p916', '竖屏3比4': 'p34', '云玺中上': 'yxt', '云玺右': 'yxr', '地铁': 'metro', '国美': 'guomei', '国金': 'guojin',
         '云玺左下': 'yxl', '超长8比1': 'x8', '天府式': 'tianfu', '曲江银泰竖': 'qjytp', '曲江银泰横': 'qjytl', '南京新街口': 'njxjk', '金华竖': 'jhp', '金华横': 'jhl',
         '寿县横屏': 'sxh', '寿县大屏': 'sxd', '寿县侧屏': 'sxc', '沈阳3840': 'sy38', '沈阳4000': 'sy40', '信阳新玛特': 'xyxmt', '哈尔滨红博': 'hebhb'}

def frame(W, H):
    a = W / float(H)
    L, Hs = (100.0, 100.0 / a) if a < .85 else (a * 100.0, 100.0)
    k = 'P' if a < .85 else 'S' if a < 1.3 else 'M' if a < 2.4 else 'W' if a < 4.2 else 'U' if a < 6.5 else 'X'
    return dict(W=W, H=H, a=a, L=L, Hs=Hs, k=k)

def panels(F):
    """X 档：切成几张 W/U 比例的「邮票」，每张 3.2–4.6 : 1"""
    n = max(2, int(round(F['a'] / 3.9))); return n, frame(F['W'] / n, F['H'])

# ---------------------------------------------------------------------------------------------------------------
# A 相遇
def _tile_glow(L, Hs, cx, gy, R):
    its = []; tdefs, tfill = S.icon_tile()
    its.append(C._it('tile', tdefs + '<rect x="-60" y="-30" width="%s" height="%s" fill="%s"/>' % (f(L + 120), f(Hs + 60), tfill), L / 2, Hs / 2))
    gid = C.uid('ag')
    its.append(C._it('glow', ('<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#c2e25a" stop-opacity=".7"/>'
                              '<stop offset=".55" stop-color="#9ccb2c" stop-opacity=".28"/><stop offset="1" stop-color="#9ccb2c" stop-opacity="0"/></radialGradient>'
                              '<rect x="-30" y="-2" width="%s" height="%s" fill="url(#%s)"/>') % (gid, f(cx), f(gy), f(R * 2.3), f(L + 60), f(Hs + 4), gid), cx, gy))
    return its

RING_TXT = S.ring_text()          # 只是长沙的默认值；排版时用 S.ring_text()（跟着 set_city 走）

def meet_layout(F):
    """P / S / M 三档 A 的版式参数（W、U 档直接用 shots_v2.shot_meet）"""
    k, L, Hs = F['k'], F['L'], F['Hs']
    if k == 'P':
        R, rw, ts = 42.0, 7.0, 3.8; Ro = R + rw; cx, cy = 50.0, Hs * .41          # 圆窗几乎占满宽，她在窗里小一点（披帛别把圆窗挡没了）
        top = cy + Ro * .5; bot = Hs - 10; pw = min(88.0, (bot - top) / .62); pcy = (top + bot) / 2; pcx = 48.0
        card = (pcx, pcy, pw, -4); env = (pcx - pw * .16, pcy - pw * .2, pw * .86, -8)
        if cy - Ro >= 24:          # 圆窗上面放得下：邮票组在右上
            sw = min(20.0, (cy - Ro) * .62)
            stamps = [('seal', 15, (cy - Ro) * .5 + 2, sw * .62, 10), ('luggage', 78, (cy - Ro) * .5, sw, -6), ('city', 92, (cy - Ro) * .62, sw * .7, 8)]
            plane = (13.0, 8.0, 7.0, -24)
        else:                      # 放不下：邮票压在明信片右上角
            sw = 15.0
            stamps = [('luggage', pcx + pw * .42, pcy - pw * .36, sw, 8), ('seal', pcx + pw * .3, pcy - pw * .44, sw * .6, -10)]
            plane = (90.0, 8.0, 6.5, -24)
        return dict(cx=cx, cy=cy, R=R, rw=rw, ts=ts, card=card, env=env, stamps=stamps, cancel=None, plane=plane, fig_k=.74, stamps_on_card=cy - Ro < 24)
    if k == 'S':
        R, rw, ts = 35.0, 6.0, 3.6; Ro = R + rw; cx, cy = L - Ro - 5, 47.0
        pw = min(L * .52, 58.0); card = (pw / 2 + 3, 72.0, pw, -5); env = (pw / 2 + 10, 56.0, pw * .84, 9)
        stamps = [('luggage', 15, 17, 17.0, -6), ('seal', 31, 9.5, 10.0, 10)]
        return dict(cx=cx, cy=cy, R=R, rw=rw, ts=ts, card=card, env=env, stamps=stamps, cancel=None, plane=(L - 8, 7.0, 7.0, -24))
    # M
    R, rw, ts = 46.0, 8.0, 4.2; Ro = R + rw; cx, cy = L * .6, 2.0 + Ro
    edge = cx - Ro + 20; pw = min(edge - 5, 100.0); card = (edge - pw / 2, 57.0, pw, -4); env = (edge - pw * .7, 70.0, pw * .9, 9)
    rz0, rz1 = cx + Ro + 2, L - 4
    if rz1 - rz0 >= 18:
        sw = min((rz1 - rz0) * .9, 26.0); xm = (rz0 + rz1) / 2
        stamps = [('luggage', xm, 40, sw, -6), ('city', xm + 2, 66, sw * .8, 8)]
    else:
        stamps = [('luggage', 15, 15, 16.0, -6), ('seal', 30, 8.5, 10.0, 10)]
    return dict(cx=cx, cy=cy, R=R, rw=rw, ts=ts, card=card, env=env, stamps=stamps, cancel=(cx + R * .7, L + 6, cy + 6), plane=(L - 12, 9.0, 8.5, -24))

def meet_custom(F, P):
    L, Hs = F['L'], F['Hs']; cx, cy, R, rw = P['cx'], P['cy'], P['R'], P['rw']; Ro = R + rw; its = _tile_glow(L, Hs, cx, cy - R * .4, R)
    fk = P.get('fig_k', 52 / 60.)
    inside, ring, waves, (sc, ox, oy) = S.postmark_window(cx, cy, R, rw, S.ring_text(), P['ts'], fig=(R * fk, cy - R * 28 / 60, -R * 5 / 60), waves_side=1)
    if P['env']: ex, ey, ew, er = P['env']; its.append(C._it('envelope', S.envelope_back(ex, ey, ew, er), ex, ey))
    if P['cancel']: x0, x1, yy = P['cancel']; its.append(C._it('cancel', S.cancel_lines(x0, x1, yy, 5.0, col='#9fcf34', w=1.4, op=1), (x0 + x1) / 2, yy))
    st = []; late = []          # 邮票压在明信片上时要等明信片画完再画（10-23 修：之前被明信片盖住了）
    tgt = late if P.get('stamps_on_card') else its
    for ci, (kind, x, y, w, rot) in enumerate(P['stamps']):
        h = w * (1.22 if kind == 'luggage' else 1.2)
        inner = dict(luggage=S.stamp_inner_luggage, city=S.stamp_inner_city, seal=S.stamp_inner_seal)[kind](x, y, w, h)
        tgt.append(C._it('stamps', S.stamp_piece(x, y, w, h, inner, rot, S.CITY['cn'] if kind == 'city' else None), x, y, ci)); st.append((x, y, w, h))
    if st:
        x, y, w, h = max(st, key=lambda q: q[2]); pmr = w * .36
        tgt.append(C._it('stamp_pm', '<circle cx="%s" cy="%s" r="%s" fill="#fbfdf0" opacity=".3"/>' % (f(x + w * .45), f(y + h * .4), f(pmr * .72))
                         + S.day_stamp(x + w * .45, y + h * .4, pmr, col=G1, rot=-14, top=S.CITY['en'], bottom='2026', simple=True), x + w * .45, y + h * .4))
    px_, py_, ps_, pr_ = P['plane']
    its.append(C._it('trail', C.dashed_path('M%s,%s Q%s,%s %s,%s' % (f(cx + (R * .5 if px_ > cx else -R * .5)), f(cy - R * .7), f((cx + px_) / 2), f(min(py_, cy - Ro) - 4), f(px_ + (-5 if px_ > cx else 5)), f(py_ + 2)),
                                             '#d6ec9c', .6, (1.8, 1.4), .9), (cx + px_) / 2, py_ + 8))
    its.append(C._it('window', inside, cx, cy)); its.append(C._it('ring', ring, cx, cy))
    if 'tt' in C.SEQ: its.append(C._it('hero', C.seq_figure('tt', sc, ox, oy), cx, cy - R * .45))
    else:
        pl = C.place_img('tt', 'char', sc, ox, oy, (cx - 3 * R, -RH - 60, cx + 3 * R, Hs + 60))
        its.append(C._it('hero', C.figure(pl), cx, cy - R * .45))
    if P['card']:
        pcx, pcy, pw, pr = P['card']
        its.append(C._it('card', S.postcard_v2(pcx, pcy, pw, pr), pcx, pcy))
        its.append(C._it('stickers', C.png('K3_点点爱心', pcx - pw * .46, pcy + pw * .3, pw * .09, -10) + C.png('K3_四角星黄', pcx - pw * .48, pcy - pw * .32, pw * .065), pcx, pcy))
    its += late
    its.append(C._it('plane', C.paper_plane(px_, py_, ps_, pr_), px_, py_))
    return its

def shot_meet_r(F):
    """返回 (items, 圆窗参数)"""
    k, L = F['k'], F['L']
    if k in ('W', 'U'):
        cxf = .56 if k == 'W' else .5
        return S.shot_meet(L, cxf), dict(cx=L * cxf, cy=72.0, R=60.0, rw=10.0)
    P = meet_layout(F); return meet_custom(F, P), dict(cx=P['cx'], cy=P['cy'], R=P['R'], rw=P['rw'])

# ---------------------------------------------------------------------------------------------------------------
# B 出发
def sun_svg(sx, sy, sr, ring=True, ring_size=4.8):
    sun = '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width=".6"/>' % (f(sx), f(sy), f(sr + 2.8), '#f3e6ad')
    sun += '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(sx), f(sy), f(sr), '#fbeea6')
    sun += C.clip(C.circle_d(sx, sy, sr), '<g fill="#f5df84">%s</g>' % C.CC.halftone(sx - sr, sy, sx + sr, sy + sr, 1.9, .55, lambda x, y: max(0, (y - sy) / sr) ** 1.2, '#f5df84'))
    if ring:
        sun += S.ring_text_even(sx, sy, sr + ring_size * 1.9, "✦ NAHIDA'S BIRTHDAY ✦ 10.27 ", ring_size, '#e2cf84')
        sun += '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="%s" stroke-width=".5" stroke-dasharray="1.4 1.2"/>' % (f(sx), f(sy), f(sr + ring_size * 3.1), '#f0e3a8')
    return sun

def slogan_items(x0, x1, ym, two=False, s_cap=None, rot=-3):
    """标语「这一次，/ 在现实里与你相约 / SEE YOU IN REALITY」拆成动效部件（和 shots_v2.shot_depart 同一套角色）。two=True 拆两行（窄屏）"""
    its = []; lines = ['在现实里', '与你相约'] if two else ['在现实里与你相约']
    tw = x1 - x0; tx = (x0 + x1) / 2
    s1 = tw * (.86 if two else .9) / max(C.big_text_w(l_, 1, 900, .02) for l_ in lines)
    if s_cap and s1 > s_cap: s1 = s_cap; tw = max(C.big_text_w(l_, s1, 900, .02) for l_ in lines) / (.86 if two else .9)
    s0 = s1 * (.82 if two else 1.12); lh = s1 * 1.22
    bh_ = s1 * 1.36 + lh * (len(lines) - 1); h_top = 3 + s0 * .88; h_bot = bh_ + 4.5 + 4.6 * .8
    by0 = ym - (h_bot - h_top) / 2; by1 = by0 + bh_; bym = (by0 + by1) / 2
    line1 = '这一次，'; w0 = C.big_text_w(line1, s0, 900, .03); x_ = tx - tw * (.25 if two else .2) - w0 / 2
    for i, ch in enumerate(line1):
        l_, gw = C.glyph_w(ch, s0, 900); gw += s0 * .1 if ch in '，' else 0
        its.append(C._it('sl_c1', C.big_text(ch, s0, x_, by0 - 3, cols=((G1, G2)[i % 2],))[0], x_ + gw / 2, by0 - 3 - s0 * .36, i))
        x_ += gw + s0 * .03
    rg = lambda body: '<g transform="rotate(%s %s %s)">%s</g>' % (f(rot), f(tx), f(bym), body)
    its.append(C._it('sl_block', rg('<rect x="%s" y="%s" width="%s" height="%s" rx="1.8" fill="%s"/>' % (f(tx - tw * .5 + 2), f(by0 + 2.2), f(tw), f(by1 - by0), '#b9dc62')
                                    + '<rect x="%s" y="%s" width="%s" height="%s" rx="1.8" fill="%s" stroke="%s" stroke-width="1"/>' % (f(tx - tw * .5), f(by0), f(tw), f(by1 - by0), G1, HALO)), tx - tw * .5, bym))
    ci = 0
    for j, line2 in enumerate(lines):
        w2 = C.big_text_w(line2, s1, 900, .02); x_ = tx - w2 / 2; cyj = by0 + s1 * .68 + j * lh
        for ch in line2:
            l_, gw = C.glyph_w(ch, s1, 900)
            its.append(C._it('sl_c2', rg(C.big_text(ch, s1, x_, cyj + s1 * .36, cols=(('#fbfdf0', '#eaf6c8')[ci % 2],), ring=None, edge=None, shadow=False)[0]), x_ + gw / 2, cyj, ci))
            x_ += gw + s1 * .02; ci += 1
    bh = by1 - by0
    its.append(C._it('sl_shine', rg('<path d="M%s,%s l%s,0 l%s,%s l%s,0 Z" fill="#ffffff" opacity=".55"/>' % (f(tx - tw * .5 - 10), f(by0 + .6), f(6), f(-bh * .35), f(bh - 1.2), f(-6))), tx - tw * .5, bym))
    es, els = 4.6, .5; _, eb = C.caps('SEE YOU IN REALITY', es, G2, els, cx=tx, top=by1 + 4.5)
    if eb[2] - eb[0] > tw * 1.04 and two:          # 窄屏（用户 10-23："这个英文字看着很怪，缩小到一行即可"）：字距收到 .3、字号缩到放得下
        els = .3; _, eb = C.caps('SEE YOU IN REALITY', es, G2, els, cx=tx, top=by1 + 4.5); es = max(2.8, es * tw * 1.04 / (eb[2] - eb[0]))
        en = C.caps('SEE YOU IN REALITY', es, G2, els, cx=tx, top=by1 + 4.0)[0]; eb = None
    elif eb[2] - eb[0] > tw * 1.04 and (eb[2] - eb[0]) * 3.6 / es <= tw * 1.04: es = es * tw * 1.04 / (eb[2] - eb[0])          # 先缩字号保持一行
    if eb is not None: _, eb = C.caps('SEE YOU IN REALITY', es, G2, .5, cx=tx, top=by1 + 4.5)
    if eb is None: pass
    elif eb[2] - eb[0] <= tw * 1.05: en = C.caps('SEE YOU IN REALITY', es, G2, .5, cx=tx, top=by1 + 4.5)[0]
    else:          # 窄屏：英文不比色块宽 → 拆两行
        _, e1 = C.caps('IN REALITY', es, G2, .45, cx=tx, top=0); es = min(es, max(3.4, es * tw * 1.0 / (e1[2] - e1[0])))
        t1, b1 = C.caps('SEE YOU', es, G2, .45, cx=tx, top=by1 + 4.0); en = t1 + C.caps('IN REALITY', es, G2, .45, cx=tx, top=b1[3] + es * .45)[0]
    its.append(C._it('sl_en', en, tx, by1 + 7))
    its.append(C._it('sl_star', C.sparkle(tx + tw * .52, by0 - 1, 2.0, YEL) + C.sparkle(tx - tw * .5 - 3, by1 + 1, 1.5, '#fbfdf0'), tx, bym))
    return its, (tx - tw / 2, by0 - 3 - s0, tx + tw / 2, by1 + 9)

def depart_layout(F):
    k, L, Hs = F['k'], F['L'], F['Hs']
    if k == 'P':
        return dict(sun=(78.0, 16.0, 9.5, True, 3.4), sign=(76.0, Hs - 30, 13.0), slogan=(8.0, 92.0, Hs * (.27 if Hs > 150 else .235), True, min(15.0, Hs * .095)),
                    hero=(48.0, Hs * (.62 if Hs > 150 else .58)), city=(Hs - 7.5, 26.0, 70.0), route=False, plane=(60.0, 9.0, 7.0, -18),
                    clouds=[('J2b_云朵', L * .72, Hs * .36, 20), ('J2a_云朵', L * .16, Hs * .47, 15), ('J2b_云朵', L * .86, Hs * .58, 12)], balloon=(12.0, Hs * .36, 10.0))
    if k == 'S':
        return dict(sun=(L - 11, 11.0, 7.0, False, 0), sign=(L - 26, 80.0, 13.0), slogan=(54.0, L - 5, 37.0, True, 12.5),
                    hero=(36.0, 100.0), city=(87.1, 20.0, L - 24), route=False, plane=(L - 28, 8.0, 6.5, -18),
                    clouds=[('J2b_云朵', L * .62, 9, 15), ('J2a_云朵', L * .8, 58, 11)], balloon=None)
    if k == 'M':
        return dict(sun=(L - 16, 14.0, 9.5, True, 3.6), sign=(L - 32, 77.0, 15.0), slogan=(L * .5, L - 8, 39.0, False, None),
                    hero=(L * .22, 124.0), city=(87.1, 24.0, L - 34), route=True, plane=None,
                    clouds=[('J2b_云朵', L * .55, 12, 18), ('J2a_云朵', L * .5, 71, 12)], balloon=(L * .43, 12.0, 11.0))          # 云别压在英文后面
    # U
    sx, sy, sr = L - 34, 31.0, 15.5
    return dict(sun=(sx, sy, sr, True, 4.8), sign=(sx - 52, 70.0, 24.0), slogan=None, hero=(L * .15, 152.0), city=(87.1, 30.0, sx - 4), route=True, plane=None,
                clouds=[('J2b_云朵', L * .5, 14, 26), ('J2a_云朵', L * .66, 52, 18), ('J2b_云朵', L * .36, 82, 15), ('J2a_云朵', L * .26, 20, 14)], balloon=(sx - sr - 30, 14.0, 14.0))

def depart_custom(F, P):
    L, Hs = F['L'], F['Hs']; its = []
    sx, sy, sr, sring, ssize = P['sun']
    b = dict(C.BAND['light']); b['giant'] = None
    bg = C.band_fill(b, C.rect_d(-30, -2, L + 30, Hs + 2), -30, L + 30, 0); gid = C.uid('bg')
    bg += ('<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#fff6c8" stop-opacity=".9"/><stop offset="1" stop-color="#fff6c8" stop-opacity="0"/></radialGradient>'
           '<rect x="-30" y="-2" width="%s" height="%s" fill="url(#%s)"/>') % (gid, f(sx), f(sy), f(sr * 4.2), f(L + 60), f(Hs + 4), gid)
    its.append(C._it('band', bg, L / 2, Hs / 2))
    grid = ''.join('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="#e3efc4" stroke-width=".55" stroke-dasharray="1.6 1.6"/>' % (f(-10), f(y_), f(L / 2), f(y_ - 18), f(L + 10), f(y_)) for y_ in np.arange(24, Hs - 20, 22.0))
    grid += ''.join('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="#e3efc4" stroke-width=".55" stroke-dasharray="1.6 1.6"/>' % (f(x_), f(-4), f(x_ + 14), f(Hs / 2), f(x_), f(Hs + 4)) for x_ in np.arange(40, L, 64.0))
    its.append(C._it('grid', grid, L / 2, Hs / 2))
    its.append(C._it('clouds', ''.join(C.png(n_, x, y, w, 0) for n_, x, y, w in P['clouds']), L / 2, Hs * .4))
    its.append(C._it('sun', sun_svg(sx, sy, sr, sring, ssize), sx, sy))
    base, ch, ccx = P['city']
    if S.LMK_CITY:          # 定制地标（窄屏按 priority 只留前几件）+ 地面云带盖住地基
        lsvg = S.city_landmarks(L, base, P.get('lmk_top', dict(M=3, S=2, P=2).get(F['k']))); k_ = P.get('lmk_scale', 1.0)
        if k_ != 1.0: lsvg = '<g transform="translate(%s %s) scale(%s) translate(%s %s)">%s</g>' % (f(L), f(base), f(k_), f(-L), f(-base), lsvg)          # 以右下角（画面右边、地平线）为原点缩小
        its.append(C._it('city', lsvg, ccx, base))
        its.append(C._it('bank', '<g transform="translate(0 %s)">%s</g>' % (f(base - 87.1), C.rail_bottom(L, clouds=True)), L / 2, base + 8))
    else: its.append(C._it('city', S.city_silhouette(L, base, ch, t1='#deedbc', t2='#c9e296', ccx=ccx), ccx, base))
    hx, hh = P['hero']; s = C.SRC['xl']; x0, y0, x1, y1 = s['bbox']; sc = hh / (y1 - y0)
    top = P.get('hero_top', (Hs - hh * .9) if F['k'] == 'P' else (-hh * .105))
    ox = hx - (x0 + x1) / 2 * sc; oy = top - y0 * sc
    rs, rb = S.road_sign(*P['sign'])
    if P['route']:
        rx0, ry0 = hx + 8, Hs - 8; rx1, ry1 = rb[0] + 4, rb[3] + .5
        P0, P1, P2, P3 = (rx0, ry0), (hx + 70, Hs - 20), (rx1 - 50, Hs - 4), (rx1, ry1)
        d = 'M%s,%s C%s,%s %s,%s %s,%s' % (f(P0[0]), f(P0[1]), f(P1[0]), f(P1[1]), f(P2[0]), f(P2[1]), f(P3[0]), f(P3[1]))
        route = '<path d="%s" fill="none" stroke="%s" stroke-width="2.4" stroke-linecap="round"/>' % (d, HALO)
        route += '<path d="%s" fill="none" stroke="%s" stroke-width=".9" stroke-dasharray="2.6 1.9" stroke-linecap="round"/>' % (d, G1)
        its.append(C._it('route', route, (rx0 + rx1) / 2, Hs - 15))
        bz = lambda t: tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b_ + 3 * (1 - t) * t * t * c + t ** 3 * e for a, b_, c, e in zip(P0, P1, P2, P3))
        (qx, qy), (qx2, qy2) = bz(.8), bz(.82); plane = (qx, qy - 1.2, 9.0, math.degrees(math.atan2(qy2 - qy, qx2 - qx)))
    else: plane = P['plane']
    if 'xl' in C.SEQ: its.append(C._it('hero', C.seq_figure('xl', sc, ox, oy), hx, top + hh * .4, foot=oy + 3309 * sc * .97))
    else:
        pl = C.place_img('xl', 'char', sc, ox, oy, (ox + x0 * sc - 1, -RH - 60, ox + x1 * sc + 1, Hs + 60))
        its.append(C._it('hero', C.figure(pl), hx, top + hh * .4))
    its.append(C._it('sign', rs, (rb[0] + rb[2]) / 2, (rb[1] + rb[3]) / 2))
    if plane: its.append(C._it('plane', C.paper_plane(*plane), plane[0], plane[1]))
    if P['slogan']:
        x0_, x1_, ym, two, cap = P['slogan']; sl, _ = slogan_items(x0_, x1_, ym, two, cap); its += sl
    else:          # U：标语在人物和路牌之间居中，限最大字号
        left_ = hx + 60; right_ = rb[0] - 16; sl, _ = slogan_items(left_, right_, S.HUD_TOP / 2, False, 14.0); its += sl
    if P['balloon']: bx, by, bw = P['balloon']; its.append(C._it('stickers', C.png('K4_热气球一对', bx, by, bw, 0), bx, by))
    return its, (sx, sy, sr)

def shot_depart_r(F):
    """返回 (items, 太阳 (x, y, r))"""
    if F['k'] == 'W':
        L = F['L']; return S.shot_depart(L), (L - 34, 31.0, 15.5)
    return depart_custom(F, depart_layout(F))

# ---------------------------------------------------------------------------------------------------------------
# D 登机牌（动效版：SMR → CSX 和日期 / 航班 / 登机口像机场翻牌屏一样翻到位；舷窗遮光板往上拉开、窗外云在飘、她升进窗里；扫描光扫过条码、日戳砸下）
FLAP_L, FLAP_D = 'ABCDEFGHKLMNPRSTUVWXYZ', '0123456789'

def boarding_pass_parts(cx, cy, w, rot=-3, seed=3):
    """登机牌拆成：静态底（票面、标签、条码）+ 每个会翻的字一个部件 + 条码扫描光。返回 (静态 svg, [(svg, x, y, 候选字)], 扫描 (svg, x, y, 宽))"""
    rng = np.random.RandomState(seed)
    h = w * .42; x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    plate, d, xs = S.ticket_plate(x0, y0, x1, y1, stub=.27, fill='#fbfdf0', ring='#cfe78c')
    o = [plate]; hb = h * .2
    o.append(C.clip(d, '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(x0), f(y0), f(w), f(hb), G1)))
    o.append(C.T('BOARDING PASS', hb * .42, CREAM, 800, .32, left=x0 + w * .05, cy=y0 + hb / 2)[0])
    o.append(C.T('登机牌', hb * .5, CREAM, 900, .1, right=xs - w * .03, cy=y0 + hb / 2)[0])
    mx0, mx1 = x0 + w * .05, xs - w * .04; Y = lambda k: y0 + h * k
    o.append(C.T('FROM', h * .065, G2, 800, .3, left=mx0, top=Y(.25))[0]); o.append(C.T('TO', h * .065, G2, 800, .3, right=mx1, top=Y(.25))[0])
    o.append(C.T('须弥 SUMERU', h * .072, G2, 800, .1, left=mx0, top=Y(.58))[0]); o.append(C.T('%s %s' % (S.CITY['cn'], S.CITY['en']), h * .072, G2, 800, .1, right=mx1, top=Y(.58))[0])
    pmx = (mx0 + mx1) / 2; pmy = Y(.44)
    o.append('<path d="M%s,%s H%s" stroke="%s" stroke-width=".6" stroke-dasharray="1.6 1.2"/>' % (f(pmx - w * .06), f(pmy), f(pmx + w * .03), C.G3))
    o.append(C.paper_plane(pmx + w * .065, pmy, h * .13, 0))
    o.append('<path d="M%s,%s H%s" stroke="%s" stroke-width=".45"/>' % (f(mx0), f(Y(.7)), f(mx1), '#cfe78c'))
    sx = (xs + x1) / 2
    o.append(C.T('NAHIDA', h * .09, G1, 900, .12, cx=sx, top=y0 + hb + h * .1)[0]); o.append(C.T('FES 2026', h * .06, G2, 800, .3, cx=sx, top=y0 + hb + h * .23)[0])
    bx0, bw_ = sx - h * .26, h * .03 * 17 + h * .02
    o.append(''.join('<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(bx0 + k * h * .03), f(y1 - h * .42), f(h * (.012 if k % 3 else .02)), f(h * .26), G1) for k in range(18)))
    flaps = []; ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    R_ = lambda x, y: (cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca)
    def word(text, size, x_start, top, align='left', col=G1):
        cw = [size * (.34 if ch in '.' else .6 if ch.isdigit() else .68) for ch in text]; tot = sum(cw); x = x_start if align == 'left' else x_start - tot          # 翻牌是等宽格
        for i, ch in enumerate(text):
            xc = x + cw[i] / 2; pool = FLAP_D if ch.isdigit() else FLAP_L
            alts = [] if ch == '.' else [pool[rng.randint(len(pool))] for _ in range(4 + len(flaps) % 5)]
            svg = '<g transform="rotate(%s %s %s)">%s</g>' % (f(rot), f(cx), f(cy), C.T(ch, size, col, 900, 0, cx=xc, bottom=top + size * .72)[0])          # 按基线对齐（小数点不会跑到字顶）
            px, py = R_(xc, top + size * .36); flaps.append((svg, px, py, alts)); x += cw[i]
    word('SMR', h * .3, mx0, Y(.33)); word(S.CITY['code'], h * .3, mx1, Y(.33), 'right')
    cells = [('DATE', '2026.10.27'), ('FLIGHT', 'NHDFES'), ('GATE', '1027')]; cws = [.34, .27, .2]; xx = mx0
    for (k, v), cw in zip(cells, cws):
        o.append(C.T(k, h * .055, G2, 800, .3, left=xx, top=Y(.75))[0]); word(v, h * .078, xx, Y(.84)); xx += (mx1 - mx0) * cw
    static = '<g transform="rotate(%s %s %s)">%s</g>' % (f(rot), f(cx), f(cy), ''.join(o))
    scan = ('<g transform="rotate(%s %s %s)"><rect x="%s" y="%s" width="%s" height="%s" fill="#ffffff" opacity=".85"/><rect x="%s" y="%s" width="%s" height="%s" fill="#e9f7b8" opacity=".5"/></g>'
            % (f(rot), f(cx), f(cy), f(bx0 - h * .02), f(y1 - h * .45), f(h * .022), f(h * .32), f(bx0 - h * .05), f(y1 - h * .45), f(h * .08), f(h * .32)))
    return static, flaps, (scan, *R_(bx0, y1 - h * .29), bw_ + h * .04)

def board_layout(F):
    k, L, Hs = F['k'], F['L'], F['Hs']
    if k == 'P':  return dict(pass_=(50.0, Hs * .71, 94.0, -4), win=(50.0, 8.0, 70.0, Hs * .5))
    if k == 'S':  return dict(pass_=(L * .45, 70.0, L * .8, -4), win=(L * .76, 5.0, 34.0, 52.0))
    if k == 'M':
        bw = L * .56; bx = bw / 2 + 8; rx = bx + bw / 2; ww = min(L - rx - 24, 70.0)
        return dict(pass_=(bx, 47.0, bw, -3), win=(rx + (L - rx) / 2 + 2, 12.0, ww, RH + 10))
    if k == 'U':  return dict(pass_=(L * .32, 46.0, 176.0, -3), win=(L * .68, 12.0, 96.0, RH + 10))
    bw = min(L * .5, 176); bx = bw / 2 + 20; ww = min(L - (bx + bw / 2) - 40, 96)          # W：和第二版分镜一样
    return dict(pass_=(bx, 46.0, bw, -3), win=(bx + bw / 2 + (L - (bx + bw / 2)) / 2 + 4, 12.0, ww, RH + 10))

def shot_board_r(F):
    L, Hs = F['L'], F['Hs']; P = board_layout(F); bx, by, bw, rot = P['pass_']; h = bw * .42; its = []
    tdefs, tfill = S.icon_tile(base='#8dc01e', ink='#98ca2d'); mid = C.uid('pe')
    bites = ''.join('<circle cx="0" cy="%s" r="1.5"/>' % f(y) for y in np.arange(1.8, Hs + 2, 4.2))          # 推进来时左边是一排票据齿孔
    its.append(C._it('tile', '<mask id="%s"><rect x="-1" y="-10" width="%s" height="%s" fill="#fff"/><g fill="#000">%s</g></mask>' % (mid, f(L + 80), f(Hs + 20), bites)
                     + '<rect x="-3.5" y="-10" width="4" height="%s" fill="#5f9a0b" opacity=".25"/>' % f(Hs + 20)
                     + '<g mask="url(#%s)">%s<rect x="-1" y="-30" width="%s" height="%s" fill="%s"/></g>' % (mid, tdefs, f(L + 80), f(Hs + 60), tfill), L / 2, Hs / 2))
    gid = C.uid('dg')
    its.append(C._it('glow', ('<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#d6ef80" stop-opacity=".75"/><stop offset="1" stop-color="#a6d236" stop-opacity="0"/></radialGradient>'
                              '<rect x="-30" y="-2" width="%s" height="%s" fill="url(#%s)"/>') % (gid, f(bx), f(by), f(bw * .75), f(L + 60), f(Hs + 4), gid), bx, by))
    arcs = ''.join('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="#c2e26a" stroke-width=".9" stroke-dasharray="2.6 2.1" opacity=".9"/>' % (f(-10), f(yy), f(L * .55), f(yy - amp), f(L + 10), f(yy - 14))
                   for yy, amp in ((Hs * .82, Hs * .7), (Hs, Hs * .96)))
    its.append(C._it('arcs', arcs, L / 2, Hs * .6))
    if P['win']:
        wx, wt, ww, wh = P['win']; r = ww * .46; x0, x1, y1 = wx - ww / 2, wx + ww / 2, wt + wh; wd = C.Q.rounded((x0, wt, x1, y1), r)
        gidk = C.uid('sky')
        sky = ('<linearGradient id="%s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbf3c8"/><stop offset="1" stop-color="#e6f3c4"/></linearGradient>' % gidk
               + C.clip(wd, '<rect x="%s" y="%s" width="%s" height="%s" fill="url(#%s)"/>' % (f(x0), f(wt), f(ww), f(wh), gidk)))
        its.append(C._it('sky', sky, wx, wt + wh / 2, box=(x0, wt, x1, y1)))
        cl = ''
        for (ux, uy, kk) in ((.28, .3, 1.0), (.74, .52, .8), (.4, .72, .7), (1.1, .4, .9), (1.45, .62, .75)):
            X, Y_, Rr = x0 + ww * ux, wt + wh * uy, ww * .1 * kk
            cl += ''.join('<circle cx="%s" cy="%s" r="%s" fill="#ffffff"/>' % (f(X + dx * Rr), f(Y_ + dy * Rr), f(Rr * rr)) for dx, dy, rr in ((-1.1, .2, .7), (0, 0, 1), (1.1, .25, .75)))
            cl += '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="#ffffff"/>' % (f(X - Rr * 1.8), f(Y_), f(Rr * 3.6), f(Rr * .9), f(Rr * .45))
        its.append(C._it('wclouds', cl, wx, wt + wh / 2, clipd=wd))
        shade = ('<rect x="%s" y="%s" width="%s" height="%s" fill="#f4f9e4"/>' % (f(x0 - 2), f(wt - 2), f(ww + 4), f(wh + 4))
                 + ''.join('<path d="M%s,%s H%s" stroke="#dcebb8" stroke-width=".7"/>' % (f(x0), f(wt + wh * k_), f(x1)) for k_ in (.2, .4, .6, .8))
                 + '<rect x="%s" y="%s" width="%s" height="%s" rx="1.4" fill="#c9e296"/>' % (f(wx - ww * .14), f(y1 - wh * .07), f(ww * .28), f(wh * .03)))
        its.append(C._it('shade', shade, wx, wt + wh / 2, clipd=wd, wh=wh))          # 遮光板：先拉着，再往上推开
        frame = ('<path d="%s" fill="none" stroke="%s" stroke-width="%s"/>' % (C.Q.rounded((x0 - 3, wt - 3, x1 + 3, y1 + 3), r + 3), CREAM, f(min(7.5, ww * .08)))
                 + '<path d="%s" fill="none" stroke="%s" stroke-width=".6"/>' % (C.Q.rounded((x0 - 6.8, wt - 6.8, x1 + 6.8, y1 + 6.8), r + 6.8), G2)
                 + '<path d="%s" fill="none" stroke="%s" stroke-width="2.2"/>' % (C.Q.rounded((x0 + 1.1, wt + 1.1, x1 - 1.1, y1 - 1.1), r - 1.1), '#d6ec9c')
                 + '<path d="%s" fill="none" stroke="%s" stroke-width=".5" stroke-dasharray="1.6 1.2"/>' % (C.Q.rounded((x0 - 3, wt - 3, x1 + 3, y1 + 3), r + 3), '#b9dc62'))
        its.append(C._it('wframe', frame, wx, wt + wh / 2))
        s_ = C.SRC['tt']; head = min(ww * .45, 42); sc = head / s_['head']; ex, ey = s_['eye']; eye = wt + ww * .46
        ox, oy = wx - ex * sc, eye - ey * sc
        if 'tt' in C.SEQ: its.append(C._it('hero', C.seq_figure('tt', sc, ox, oy), wx, eye))
        else:
            pl = C.place_img('tt', 'char', sc, ox, oy, (wx - 3 * ww, -RH - 60, wx + 3 * ww, Hs + 60)); its.append(C._it('hero', C.figure(pl), wx, eye))
    static, flaps, (scan, scx, scy, scw) = boarding_pass_parts(bx, by, bw, rot)
    its.append(C._it('pass', static, bx, by))
    for i, (svg, px, py, alts) in enumerate(flaps): its.append(C._it('flap', svg, px, py, i, alts=alts))
    its.append(C._it('scan', scan, scx, scy, w_scan=scw))
    a_ = math.radians(rot); lx_, ly_ = bw * .33, h * .2
    sx_, sy_ = bx + lx_ * math.cos(a_) - ly_ * math.sin(a_), by + lx_ * math.sin(a_) + ly_ * math.cos(a_)
    its.append(C._it('stamp', '<circle cx="%s" cy="%s" r="%s" fill="#fbfdf0" opacity=".85"/>' % (f(sx_), f(sy_), f(h * .2)) + S.day_stamp(sx_, sy_, h * .2, col=G1, rot=-16, top=S.CITY['en'], bottom='NAHIDA FES', simple=h < 50), sx_, sy_))
    its.append(C._it('stickers', C.png('K3_四角星黄', bx + bw / 2 + 2, by - h * .5, bw * .05) + C.png('K3_闪光', bx - bw / 2 - 2, by + h * .45, bw * .045), bx, by))
    pp = (min(L - 12, bx + bw * .7), by - h * .9)
    its.append(C._it('plane', C.paper_plane(pp[0], max(6, pp[1]), bw * .05, -14), pp[0], max(6, pp[1])))
    return its, (bx, by, bw, h)

# ---------------------------------------------------------------------------------------------------------------
# E 祝福（动效版：整屏一张大邮票从中线翻过来；主字像盖章一样砸下；同心环一直往外荡；贴纸弹出）
E_DEFAULT = 'name'          # 30 秒版用「旅叶知微」全名（10.27 在 A 的明信片里、标题在 C 里，E 补上活动全名）

def shot_wish_r(F, variant=E_DEFAULT):
    L, Hs = F['L'], F['Hs']; v = S.E_VARIANTS[variant]; its = []
    fill = {'main': '#8dc01e', 'deep': '#78ad0f'}[v['band']]; ring_col = {'main': '#a8d63e', 'deep': '#8cbf24'}[v['band']]
    inset, bw_ = 3.0, 4.6; x0, y0, x1, y1 = inset, inset, L - inset, Hs - 7.6
    fr = ['<rect x="%s" y="%s" width="%s" height="%s" fill="#fbfdf0"/>' % (f(x0), f(y0), f(x1 - x0), f(y1 - y0))]
    rr_, step = 1.25, 3.6
    bites = ''.join('<circle cx="%s" cy="%s" r="%s"/>' % (f(x), f(yy), f(rr_)) for x in np.arange(x0 + step / 2, x1, step) for yy in (y0, y1))
    bites += ''.join('<circle cx="%s" cy="%s" r="%s"/>' % (f(xx), f(y), f(rr_)) for y in np.arange(y0 + step / 2, y1, step) for xx in (x0, x1))
    fr.append('<g fill="%s">%s</g>' % (fill, bites)); ix0, iy0, ix1, iy1 = x0 + bw_, y0 + bw_, x1 - bw_, y1 - bw_
    cxE, cyE = L / 2, (iy0 + iy1) / 2
    gid = C.uid('eg')
    glow = ('<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#ffffff" stop-opacity=".22"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>'
            '<rect x="%s" y="%s" width="%s" height="%s" fill="url(#%s)"/>') % (gid, f(cxE), f(cyE), f(min(L, Hs) * .6), f(ix0), f(iy0), f(ix1 - ix0), f(iy1 - iy0), gid)
    ln = '<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="%s" stroke-width=".5"/>' % (f(ix0 + 2.2), f(iy0 + 2.2), f(ix1 - ix0 - 4.4), f(iy1 - iy0 - 4.4), '#e8f4c8')
    cs_ = 4.6 if L > 150 else 3.6
    corner = (C.T('NAHIDA FES·2026', cs_, '#eef7d6', 800, .3, left=ix0 + 6, top=iy0 + 5.5)[0] + C.T(S.city_tag(), cs_, '#eef7d6', 800, .3, right=ix1 - 6, bottom=iy1 - 5.5)[0])
    its.append(C._it('band', '<rect x="-30" y="-2" width="%s" height="%s" fill="%s"/>' % (f(L + 60), f(Hs + 4), fill) + ''.join(fr)
                     + '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(ix0), f(iy0), f(ix1 - ix0), f(iy1 - iy0), fill) + glow + ln + corner, cxE, cyE))
    its.append(C._it('ripple', '', cxE, cyE, r0=14.0, r1=math.hypot(ix1 - ix0, iy1 - iy0) * .55, gap=9.0, speed=7.0, col=ring_col, box=(ix0, iy0, ix1, iy1)))
    box_d = C.rect_d(ix0, iy0, ix1, iy1); bw2 = (ix1 - ix0)
    its.append(C._it('shine', '<path d="M%s,%s l%s,0 l%s,%s l%s,0 Z" fill="#ffffff" opacity=".28"/>' % (f(ix0 - 40), f(iy0), f(16), f(-26), f(iy1 - iy0), f(-16)), ix0 - 40, cyE, clipd=box_d, w_shine=bw2 + 80))
    Rp = min(14.0, (iy1 - iy0) * .17, bw2 * .12) if F['k'] != 'S' else min(9.0, bw2 * .1)
    if F['k'] in ('P', 'S'):          # 窄屏：字块占满上半，邮戳盖在左下角、注销线往右拖
        pmx, pmy = ix0 + Rp * 1.7, iy1 - Rp * 1.35; cl = S.cancel_lines(pmx + Rp * .9, pmx + Rp * 4.6, pmy, Rp * .38, col='#eef7d6', w=Rp * .09, op=.9)
    else:          # 邮戳盖在邮票右上角，注销线往左拖
        pmx, pmy = ix1 - Rp * 1.7, iy0 + Rp * 1.35; cl = S.cancel_lines(pmx - Rp * 4.6, pmx - Rp * .9, pmy, Rp * .38, col='#eef7d6', w=Rp * .09, op=.9)
    its.append(C._it('pm', cl + S.day_stamp(pmx, pmy, Rp, col='#fbfdf0', rot=-12, top=S.CITY['en'], bottom='NAHIDA FES', simple=Rp < 11), pmx, pmy))
    if F['k'] in ('P', 'S') and variant == 'name':          # 窄屏：「旅叶 / 知微」拆两行竖着堆，字放大
        res = Rp * (2.5 if F['k'] == 'P' else 2.0); t0_ = iy0 + 9          # 上面让开角上的小字，底下留给邮戳
        its += wish_stack(cxE, (t0_ + iy1 - res) / 2, ix0, t0_, ix1, iy1 - res, english=F['k'] == 'P'); return its, (ix0, iy0, ix1, iy1)
    # 中心字和贴纸：用国金版排好的（以 359 宽、中心 (179.5, 47.5) 排），按这块屏内框能放下的大小整体缩放
    W_ = S.shot_wish(359.0, variant); gw = dict(name=280.0, en=250.0, title=210.0)[variant] if variant in ('name', 'en', 'title') else 250.0; gh = 78.0
    k = min(1.0, (ix1 - ix0 - 10) / gw, (iy1 - iy0 - 12) / gh)
    tf = 'translate(%s %s) scale(%s) translate(-179.5 -47.5)' % (f(cxE), f(cyE), f(k))
    for e in W_:
        if e['role'] in ('big', 'sub', 'stickers'):
            its.append(C._it(e['role'], '<g transform="%s">%s</g>' % (tf, e['svg']), cxE + (e['x'] - 179.5) * k, cyE + (e['y'] - 47.5) * k))
    return its, (ix0, iy0, ix1, iy1)

def wish_stack(cx, cy, ix0, iy0, ix1, iy1, english=True):
    """E「旅叶知微」窄屏版：「旅叶 / 知微」两行大字 + 第四届纳西妲生日会 + 两行英文，整组垂直居中；贴纸贴在字块的对角"""
    av = (ix1 - ix0) * .8
    sb = min(av / C.big_text_w('「旅叶', 1, 900, .04), (iy1 - iy0) * (.21 if english else .3)); ss = min(av * 1.02 / C.big_text_w('第四届纳西妲生日会', 1, 900, .16), sb * .42); es = 3.6
    hb = sb * .86; gap = sb * .14; blk = hb * 2 + gap + 5 + ss * .85 + (3.5 + es * 2.6 if english else 0)
    top = cy - blk / 2; b1 = top + hb; b2 = b1 + gap + hb
    rw = 1.4 * sb / 36
    big = ''.join(C.big_text_c(t_, sb, cx + dx_, base, cols=(CREAM, '#eef7d6'), ring=G1, ring_w=rw, edge=None, shadow=True, ls=.04) for t_, base, dx_ in (('「旅叶', b1, -sb * .18), ('知微」', b2, sb * .18)))
    t1, bb1 = C.T('第四届纳西妲生日会', ss, CREAM, 900, .16, cx=cx, top=b2 + 5)
    t2 = t3 = ''
    if english:
        t2, bb2 = C.T('THE 4TH NAHIDA BIRTHDAY', es, '#dff0b0', 800, .3, cx=cx, top=bb1[3] + 3.5)
        t3, _ = C.T('FESTIVAL 2026', es, '#dff0b0', 800, .3, cx=cx, top=bb2[3] + es * .55)
    w_ = C.big_text_w('「旅叶', sb, 900, .04); xl, xr = cx - w_ / 2 - sb * .18, cx + w_ / 2 + sb * .18
    st = C.png('K4_相机挂带', xl + sb * .02, b2 - sb * .42, sb * .5, -10) + C.png('J2a_指南针', xr - sb * .02, b1 - sb * .45, sb * .5, 8) + C.png('K3_四角星绿', xl + sb * .1, top - sb * .02, sb * .2, 0)          # 两行错开留出的空角里
    return [C._it('big', big, cx, (top + b2) / 2), C._it('sub', t1 + t2 + t3, cx, bb1[3]), C._it('stickers', st, cx, cy)]

# ---------------------------------------------------------------------------------------------------------------
# C 总构图（长卷引擎排；窄屏折成几行，整体缩放进屏幕）
ROWS_P = [['T_date', 'P_tt_face'], ['T_title', 'S_emo'], ['P_xl_full', 'V_tag']]          # 竖屏三行：日期 + 抬头 / 标题 / 旅行箱（自动排会让抬头出现两次）

def main_r(F):
    n, rr, rows = C.solve(F['W'], F['H'])
    if F['k'] == 'P' and n == 3:
        fx = [C.fit_row(m, rr) for m in ROWS_P]
        if all(fx): rows = [(m, fr[1], 0) for m, fr in zip(ROWS_P, fx)]
    its = C.main_items(rows, rr)
    return its, rows, rr, n, F['L'] / rr

def hud_svg(F):
    return '<g transform="translate(0 %s)">%s</g>' % (f(F['Hs'] - RH), C.rail_bottom(F['L'], clouds=False))

# ---------------------------------------------------------------------------------------------------------------
# 时间轴（设计规范第六节：10 秒 A→C；15 秒 A→B→C（= 已定稿的国金版）；20 秒 A→B→D→C；30 秒 A→B→D→E→C）
VERSIONS = {
    '10': dict(seq='AC', DUR=10.0, SW_IN=4.5, SW_OUT=5.25, C0=5.45, CLOSE=9.0),
    '15': dict(seq='ABC', DUR=15.0, T_AB=4.1, SW_IN=8.75, SW_OUT=9.5, C0=9.7, CLOSE=14.0),
    '20': dict(seq='ABDC', DUR=20.0, T_AB=4.1, T_BD=8.7, SW_IN=13.7, SW_OUT=14.45, C0=14.65, CLOSE=19.0),
    '30': dict(seq='ABDEC', DUR=30.0, T_AB=4.1, T_BD=9.0, T_DE=14.3, SW_IN=19.3, SW_OUT=20.05, C0=20.25, CLOSE=29.0),
}

def choreo_board(its, L, Hs, T0, T_DE=None, cover=None, sweep=False):
    """D 的动效：底从右边推进来（左沿是票据齿孔）→ 登机牌滑进来 → 舷窗框弹出、遮光板往上拉开、窗外云在飘、她升进窗里 → 航站和日期翻牌翻到位 →
    扫描光扫过条码 → 日戳砸下、登机牌一震 → 贴纸。T_DE：接 E 时登机牌冲镜头、绕中线翻面（各部件一起，刚性），其他东西让开"""
    pc = next(((e['x'], e['y']) for e in its if e['role'] == 'pass'), (L / 2, Hs / 2))
    for it in its:
        r = it['role']; a = dict(enter='none', t=T0, dur=.3, par=.5, idle=None)
        if r == 'tile': a.update(enter='push', t=T0, dur=.95, dx=L * 1.06, par=.12)
        elif r == 'glow': a.update(enter='fade', t=T0 + .55, dur=.9, par=.3, idle=dict(kind='breathe', amp=.04, per=3.4))
        elif r == 'arcs': a.update(enter='wipeL', t=T0 + .7, dur=1.5, par=.35)
        elif r == 'wframe': a.update(enter='pop', t=T0 + .6, dur=.8, s0=.86, fade=True, par=.8)
        elif r == 'sky': a.update(enter='fade', t=T0 + .6, dur=.35, par=.8)
        elif r == 'shade': a.update(enter='fade', t=T0 + .6, dur=.3, par=.8, clipd=it['clipd'], exit=dict(t=T0 + 1.0, dur=.85, dy=it['shade_dy'] if 'shade_dy' in it else -(it['wh'] + 8)))
        elif r == 'wpanel': a.update(enter='pop', t=T0 + .5, dur=.8, s0=.9, fade=True, par=.8)
        elif r == 'glare': a.update(enter='fade', t=T0 + 1.6, dur=.6, par=.8)
        elif r == 'wclouds': a.update(enter='fade', t=T0 + 1.0, dur=.8, par=.8, idle=dict(kind='drift', speed=-4.2), clipd=it['clipd'])
        elif r == 'wplane': a.update(enter='cross', t=T0 + 2.0, dur=2.6, fromX=-it['ww'] * .8, toX=it['ww'] * .8, par=.8, clipd=it['clipd'])
        elif r == 'hero': a.update(enter='rise', t=T0 + 1.5, dur=1.3, dy=34, par=1.0, idle=dict(kind='bob', amp=.5, per=4.0))          # 遮光板拉开一大半再升进来
        elif r == 'pass': a.update(enter='toss', t=T0 + .3, dur=1.15, dx=-L * .42, dy=Hs * .16, arc=10.0, rot0=-15.0, s0=1.12, par=.9)          # 10-23：抛到桌上
        elif r == 'flap': a.update(enter='flap', t=T0 + 1.42 + .042 * it['ci'], dur=.3, step=.065, alts=it['alts'], par=.9)          # 等登机牌落定再翻
        elif r == 'scan': a.update(enter='sweep', t=T0 + 2.75, dur=.6, dx=it['w_scan'], par=.9)
        elif r == 'stamp': a.update(enter='pop', t=T0 + 3.2, dur=.5, s0=1.6, fade=True, par=.95)
        elif r == 'stickers': a.update(enter='pop', t=T0 + 3.5, dur=.7, s0=.3, rot0=-12, par=1.0, idle=dict(kind='bob', amp=.6, per=2.8))
        elif r == 'plane': a.update(enter='slide', t=T0 + 1.6, dur=1.4, dx=-40, dy=18, par=1.0, idle=dict(kind='bob', amp=1.0, per=2.4))
        if T_DE is not None and sweep:          # 10-23 用户："登机牌到邮票页的转场像古早 PPT" → 改成桌上的纸被扒开：登机牌先被抽走（往左上甩、转、离镜头近一点），
            # 舷窗那一层紧跟着往左滑走，最后底下那张淡绿的纸也被抽走，露出桌面上斜放的邮票页（播放器 SheetScene）；都是越走越快
            pv = pc; wc = next(((e['x'], e['y']) for e in its if e['role'] in ('wpanel', 'wframe')), (L / 2, Hs * .3))
            if r in ('pass', 'flap', 'scan', 'stamp', 'stickers'): a['exit'] = dict(t=T_DE, dur=.6, gx=-L * 1.0, gy=-Hs * .36, grot=-30.0, gs=1.2, pvx=pv[0], pvy=pv[1])
            elif r in ('wpanel', 'wframe', 'sky', 'wclouds', 'glare', 'shade', 'hero', 'plane'): a['exit'] = dict(t=T_DE + .05, dur=.68, gx=-L * 1.3, gy=Hs * .1, grot=-12.0, gs=1.0, pvx=wc[0], pvy=wc[1])
            else: a['exit'] = dict(t=T_DE + .06, dur=.78, gx=-L * 1.25, gy=Hs * .04, grot=-5.0, gs=1.0, pvx=L / 2, pvy=Hs / 2)          # 底下那张纸和上面两层几乎同时被抽走，邮票页是一路露出来的
        elif T_DE is not None:
            if r in ('pass', 'flap', 'scan', 'stamp'):          # 冲镜头翻面：锚点按刚性缩放算目标位置
                a['exit'] = dict(t=T_DE, dur=.6, x=L / 2 + cover * (it['x'] - pc[0]), y=Hs / 2 + cover * (it['y'] - pc[1]), s=cover, flip=True, fx=L / 2)
                if r == 'scan': a['exit'] = dict(t=T_DE, dur=.2, op=0)
            elif r not in ('tile', 'glow', 'arcs'): a['exit'] = dict(t=T_DE - .05, dur=.45, dx=L * .25, op=0)
        it['a'] = a
    st = next((e for e in its if e['role'] == 'stamp'), None)
    if st: ripple_bumps(its, st['x'], st['y'], T0 + 3.36, skip=('tile', 'glow', 'arcs', 'sky', 'wclouds', 'wplane', 'shade', 'glare', 'stamp', 'scan'), amp=.04, fall=50.0)          # 日戳砸下：涟漪荡过登机牌和舷窗

def choreo_wish(its, L, Hs, E0):
    """E 的动效：大邮票从中线翻过来（接 D 的翻面）→ 同心环开始往外荡 → 主字像盖章一样砸下 → 副字收字距 → 贴纸弹出；中段主字再轻轻一跳"""
    for it in its:
        r = it['role']; a = dict(enter='none', t=E0, dur=.3, par=.5, idle=None)
        if r == 'band': a.update(enter='flipin', t=E0, dur=.55, par=.3, bump=dict(t=E0 + 2.55, dur=.35, amp=.008))
        elif r == 'ripple': a.update(t=E0 + .35, r0=it['r0'], r1=it['r1'], gap=it['gap'], speed=it['speed'], col=it['col'], box=list(it['box']), par=0)
        elif r == 'big': a.update(enter='pop', t=E0 + .3, dur=.6, s0=1.45, fade=True, par=.95, bump=dict(t=E0 + 2.75, dur=.5, amp=.05))
        elif r == 'shine': a.update(enter='sweep', t=E0 + 1.9, dur=.9, dx=it['w_shine'], par=.9, clipd=it['clipd'])
        elif r == 'pm': a.update(enter='pop', t=E0 + 2.55, dur=.45, s0=1.7, fade=True, par=.95)          # 邮戳砸下：这张邮票「寄出去了」
        elif r == 'sub': a.update(enter='track', t=E0 + .95, dur=.8, par=.9)
        elif r == 'stickers': a.update(enter='pop', t=E0 + 1.25, dur=.75, s0=.3, rot0=-12, par=1.05, idle=dict(kind='bob', amp=.6, per=2.6))
        it['a'] = a

def ripple_bumps(its, ox, oy, t_hit, skip=(), amp=.045, fall=45.0, speed=.006, dur=.5):
    """冲击用涟漪（用户 10-22 的动效原则：不硬抖，元素按离冲击点的距离依次起伏一次）：给每个部件追加一个 bump"""
    for it in its:
        if it['role'] in skip or it.get('x') is None: continue
        d = math.hypot(it['x'] - ox, it['y'] - oy); a = it['a']; b = dict(t=t_hit + d * speed, dur=dur, amp=amp * math.exp(-d / fall))
        a['bump'] = ([a['bump']] if isinstance(a.get('bump'), dict) else list(a.get('bump') or [])) + [b]

def choreo_wish2(its, L, Hs, E0, abox):
    """E 四方连的动效（第二版，用户 10-23："动态感不足……撕邮票转场更精彩，弯曲、透视、运动节奏，展现邮票的轻盈和可弯曲"）：
    整张版张跟着 D 的翻面从中线翻进来 → 四枚依次轻轻一跳（像在介绍每一枚）→ 一道光扫过 → 注销邮戳砸在 (4-3)、涟漪荡过整张版张 →
    第四枚交给播放器的 TearOverlay：底边先卷起、揭下、轻飘飘地摆着飞向屏幕中心、放大摊平，图案区盖满整屏 = C。返回撕邮票的时间"""
    t_pm = E0 + 2.3; t_hit = t_pm + .17
    t_tear = E0 + 3.2; t_peel = t_tear + .62; t_fill = t_peel + 1.8
    pm = next(e for e in its if e['role'] == 'pm')
    for it in its:
        r = it['role']; a = dict(enter='flipin', t=E0, dur=.55, par=.3, idle=None, fx=L / 2)          # 整张版张绕屏幕中线一起翻进来（接 D 登机牌的翻面）
        if r in ('stamp', 'tear'): a['bump'] = [dict(t=E0 + .72 + .2 * it['ci'], dur=.5, amp=.05)]
        if r == 'tear': a['fade_out'] = [t_tear, .001]          # 揭的那一刻起由 TearOverlay 接着画
        elif r == 'shine': a.update(enter='sweep', t=E0 + 1.55, dur=.85, dx=it.get('w_shine', L), par=.9, clipd=it.get('clipd'))
        elif r == 'pm': a.update(enter='pop', t=t_pm, dur=.45, s0=1.7, fade=True, par=.95)
        it['a'] = a
    ripple_bumps(its, pm['x'], pm['y'], t_hit, skip=('band', 'shine', 'pm', 'hole'), amp=.05, fall=40.0)
    for it in its:          # 整张纸也跟着轻轻一沉
        if it['role'] in ('sheet', 'selvage'): it['a']['bump'] = [dict(t=t_hit, dur=.45, amp=.008)]
    return dict(t0=t_tear, t_peel=t_peel, t_fill=t_fill, handover=t_fill, fade=.22)

def swarm_r(L, Hs):
    """圆泡群（同 cs.shot_swarm，高度按这块屏）"""
    rng = np.random.RandomState(11); its = []; n = int(L * Hs / 420) + 16
    for i in range(n):
        r = rng.uniform(7, 24) if rng.rand() < .7 else rng.uniform(4, 8)
        x = rng.uniform(-8, L + 8); y = rng.uniform(-6, Hs + 4)
        fill = ['#fbfdf0', '#eef6d8', '#dcefb0', '#c2e06c', '#ffffff', '#f4eab0'][rng.randint(6)]
        st = C.STICKER_POOL[rng.randint(len(C.STICKER_POOL))] if (rng.rand() < .4 and r > 10) else None
        its.append(C._it('bubble', '<g transform="translate(%s %s)">%s</g>' % (f(x), f(y), C.bubble(r, fill, st)), x, y, i, k=float(rng.uniform(.6, 1.45)), r=float(r)))
    its.insert(0, C._it('cover', '<rect x="-30" y="-2" width="%s" height="%s" fill="#f6fbe6"/>' % (f(L + 60), f(Hs + 4)), L / 2, Hs / 2))
    return its

def build_scene(F, ver='15', short=600, fps=30, e_variant=E_DEFAULT, ov=None):
    """一块屏（或长卷的一张）一个版本的整段动效 → scene dict（图片路径还是 file://，由 write_scene 拷贝）"""
    import json as J
    V = VERSIONS[ver]; seq = V['seq']; L, Hs = F['L'], F['Hs']; DUR = V['DUR']
    pw, ph = (int(round(short * L / Hs)), short) if L >= Hs else (short, int(round(short * Hs / L)))
    C.CC.PX = pw / L; ppu = short / 100.0; C.SEQ.clear(); sqroot = os.path.join(PUB, '_seq')
    for k_ in ('xl', 'tt'):
        cands = sorted(((float(d.split('_', 1)[1]), d) for d in os.listdir(sqroot) if d.startswith(k_ + '_') and os.path.exists(os.path.join(sqroot, d, '位置.json'))), key=lambda c: c[0])
        pick = next((c for c in cands if c[0] >= ppu - .05), cands[-1] if cands else None)
        if pick: C.SEQ[k_] = (pick[1], J.load(open(os.path.join(sqroot, pick[1], '位置.json'))))
    corners = [(0, 0), (L, 0), (0, Hs), (L, Hs)]; dmax = lambda x, y: max(math.hypot(x - a, y - b) for a, b in corners)
    shots = []
    # A
    ov = ov or {}          # 手排镜头（10-23 起分比例手排）：ov['A']() / ov['B']() / ov['C']() 换掉自动排的
    A, wp = ov['A']() if 'A' in ov else shot_meet_r(F); cxw, cyw, Rw, rww = wp['cx'], wp['cy'], wp['R'], wp['rw']; Ro = Rw + rww
    rmax1 = dmax(cxw, cyw) + 12; k1 = S.open_keys(Rw, rmax1)
    has_B = 'B' in seq
    if has_B:
        B, (sx, sy, sr) = ov['B']() if 'B' in ov else shot_depart_r(F); sun = (sx, sy, (sr + 1.5) / Ro)
        kr = next(i for i, e in enumerate(A) if e['role'] == 'ring')
        A.insert(kr + 1, C._it('sunfill', '<circle cx="%s" cy="%s" r="%s" fill="#fbeea6"/>' % (f(cxw), f(cyw), f(Rw + 1)), cxw, cyw))
        hole_r = dmax(sx, sy) * 1.15
        S.choreo_meet(A, L, sun, V['T_AB'], keys=k1, ctr=(cxw, cyw), Ro=Ro, hole_r=hole_r)
        rim = C._it('rim', '', sx, sy); rim['a'] = dict(enter='none', t=V['T_AB'] + .35, dur=1.25, r=hole_r, par=0, idle=None); A.append(rim)
        a_end = V['T_AB'] + 1.5
    else:
        S.choreo_meet(A, L, (L / 2, Hs / 2, 1), 99.0, keys=k1, ctr=(cxw, cyw), Ro=Ro); a_end = V['SW_OUT'] + .4
    ring = next(e for e in A if e['role'] == 'ring')
    stamp = dict(id='ring_stamp', role='ring_stamp', x=ring['x'], y=ring['y'], svg=ring['svg'],
                 a=dict(enter='pop', t=.1, dur=.55, s0=1.4, rot0=-14, fade=True, par=.7, idle=dict(kind='rotate', speed=10.0), exit=dict(t=S.paper_reach(k1, Ro + 1) - .05, dur=.4, op=0)))
    shots.append(dict(name='A', t0=-1, t1=a_end, cam=dict(t0=.5, t1=V.get('T_AB', V['SW_IN']), s0=1.0, s1=1.025, x0=0, x1=0, sway=.8, per=6.0, zb=.003), items=A))
    # B
    if has_B:
        nxt = 'D' if 'D' in seq else 'C'; T_end = V['T_BD'] if nxt == 'D' else V['SW_IN']
        S.choreo_depart(B, L, V['T_AB'], T_end)
        if F['k'] == 'P':          # 竖屏：A 的她和明信片要沉得更深才出画（画面更高），不然和 B 升上来的她撞在一起
            for e in A:
                if e['role'] in ('hero', 'card', 'envelope', 'stickers') and e['a'].get('exit') and 'dy' in e['a']['exit']: e['a']['exit']['dy'] = Hs * 1.1
        if F['k'] == 'P':          # 竖屏：她从下面升上来（横着滑进来会一开始就占满屏）
            for e in B:
                if e['role'] == 'hero': e['a'].update(enter='rise', dy=60, ghost=False)
        if nxt == 'D':
            for e in B: e['a']['exit'] = dict(t=V['T_BD'], dur=.95, dx=-L * .35)
        shots.insert(0, dict(name='B', t0=V['T_AB'], t1=(V['T_BD'] + 1.1) if nxt == 'D' else V['SW_OUT'] + .6,
                             cam=dict(t0=V['T_AB'] + .8, t1=T_end, s0=1.0, s1=1.02, x0=0, x1=0, sway=1.0, per=6.0, zb=.003), items=B))
    # D
    if 'D' in seq:
        D, (bx, by, bw, bh) = ov['D']() if 'D' in ov else shot_board_r(F); to_E = 'E' in seq
        cover = max(L / (bw * .9), Hs / (bh * .9)) * 1.05
        choreo_board(D, L, Hs, V['T_BD'], V['T_DE'] if to_E else None, cover, sweep='E3' in ov)
        shots.append(dict(name='D', t0=V['T_BD'] - .05, t1=(V['T_DE'] + .85) if to_E else V['SW_OUT'] + .6,
                          cam=dict(t0=V['T_BD'] + .9, t1=V['T_DE'] if to_E else V['SW_IN'], s0=1.0, s1=1.05, x0=0, x1=0, sway=.7, per=6.0, zb=.002), items=D))
    tear = None
    tear_spec = None; sheet3d = None
    def at_frame(svg, for_png, ho):          # 序列帧人物：第四枚里冻结在交接那一刻的那一帧（和真正的 C 对上）
        def rp(m_):
            d_ = m_.group(1); meta = next((v[1] for v in C.SEQ.values() if v[0] == d_), None)
            n_ = meta.get('frames', 120) if meta else 120; T_ = meta.get('period', 4) if meta else 4
            fr = int(math.floor(ho * n_ / T_ + 1e-6)) % n_
            return ('href="file://%s/%s/%04d.png"' % (sqroot, d_, fr)) if for_png else ('href="@@SEQ@@%s/%04d.png"' % (d_, fr))
        return re.sub(r'href="@@SEQ@@([^/"]+)/0000\.png"', rp, svg)
    if 'E' in seq and 'E3' in ov:          # 第三版：整页是桌上的一张纸（播放器 SheetScene 用 CSS 3D 画），D 的纸被扒开就露出来
        E0 = V['T_DE']; sp = ov['E3']()
        tm_ = dict(t_in=E0, t_shine=E0 + 1.0, t_pm=E0 + 1.8, t0=E0 + 2.6, t_peel=E0 + 3.2, t_fill=E0 + 5.15, fade=.2)
        import tear_sim as TS_          # 10-23 第三版：撕邮票在引擎里按物理逐帧算好，播放器插值
        tm_['sim'] = TS_.simulate(sp['tear_box'], sp['art'], L, Hs, Tp=tm_['t_peel'] - tm_['t0'], Tf=tm_['t_fill'] - tm_['t_peel'])
        tear = dict(handover=tm_['t_fill'])
        sheet3d = dict(sp, **tm_); sheet3d['code'] = S.CITY['code']; sheet3d['tear'] = at_frame(sp['tear'], True, tm_['t_fill'])
    elif 'E' in seq and 'E2' in ov:          # 10-23 用户："最后一张就是 E 中的某一张，然后转场直接是撕下来飘到整个屏幕"
        E0 = V['T_DE'] + .6; Ei, abox, tinfo = ov['E2'](); tear = choreo_wish2(Ei, L, Hs, E0, abox)
        shots.append(dict(name='E', t0=E0 - .02, t1=tear['handover'] + .1, cam=None, items=Ei))
        for it in Ei:
            if it['role'] == 'tear': it['svg'] = at_frame(it['svg'], False, tear['handover'])
        tear_spec = dict(svg=at_frame(tinfo['svg'], True, tear['handover']), box=list(tinfo['box']), art=list(abox), t0=tear['t0'], t_peel=tear['t_peel'], t_fill=tear['t_fill'], fade=tear['fade'])
    elif 'E' in seq:
        E0 = V['T_DE'] + .6; Ei, _ = shot_wish_r(F, e_variant); choreo_wish(Ei, L, Hs, E0)
        shots.append(dict(name='E', t0=E0 - .02, t1=V['SW_OUT'] + .6, cam=dict(t0=E0 + .3, t1=V['SW_IN'], s0=1.0, s1=1.03, x0=0, x1=0, sway=.5, per=6.0, zb=.002), items=Ei))
    # C
    if 'C' in ov: Cm = ov['C'](); rr, sC = L, 1.0          # 手排的总构图直接用屏幕坐标
    else: Cm, rows, rr, n, sC = main_r(F)
    Cm.append(C.flyby(rr)); C.choreo_main(Cm, rr, V['C0'])
    for it in Cm:          # 手排镜头里带固定裁剪的部件（9:16 C 圆窗里的抬头）：裁剪交给播放器，序列帧照样动
        if it.get('clipd'): it['a']['clipd'] = it['clipd']
    for it in Cm:
        if it['role'] == 'title_char': it['a']['bump'] = dict(t=V['C0'] + 3.2 + .09 * it['ci'], dur=.5, amp=.07)
        if it['role'] == 'sparkle': it['a']['bump'] = dict(t=V['C0'] + 3.7, dur=.55, amp=.5)
        if it['a'].get('dur'): it['a']['dur'] *= 1.2
    fy0, famp = ov.get('flyby', (9.0, 3.5))          # 10-23：纸飞机贴着上沿飞（原来 y 24±8 会从人物脸前划过）
    Cm[-1]['a'] = dict(enter='flyby', t=V['C0'] + 2.3, dur=2.0, par=0, idle=None, y0=fy0, amp=famp)
    tc = [e for e in Cm if e['role'] == 'title_char']
    tcx, tcy = ((sum(e['x'] for e in tc) / len(tc)) * sC, (sum(e['y'] for e in tc) / len(tc)) * sC) if tc else (L / 2, Hs / 2)
    if tear:          # 撕下来的邮票盖满屏时，C 已经是排好的样子（不再逐个入场），只保留之后的待机小动作和标题波浪；镜头不推不晃，和邮票里的图严丝合缝
        ho = tear['handover']
        for it in Cm:
            if it['role'] == 'flyby': continue
            it['a'].update(enter='none', t=ho, dur=.3)
        shots.append(dict(name='C', t0=ho - .02, t1=99, cam=None, items=Cm, tf=('scale(%s)' % f(sC)) if abs(sC - 1) > 1e-6 else None))
    else:
        shots.append(dict(name='C', t0=V['C0'] - .3, t1=99, cam=dict(t0=V['C0'] + .2, t1=V['CLOSE'] + .6, s0=1.0, s1=1.012, x0=0, x1=0, sway=1.2, per=5.2, zb=.004), items=Cm,
                          tf=('scale(%s)' % f(sC)) if abs(sC - 1) > 1e-6 else None))
        Sw = swarm_r(L, Hs); C.choreo_swarm(Sw, L, V['SW_IN'], V['SW_OUT'], tcx, tcy, H=Hs)
        for it in Sw:
            it['a']['dur'] *= 1.3
            if 'out_dur' in it['a']: it['a']['out_dur'] *= 1.25
        shots.append(dict(name='S', t0=V['SW_IN'] - .05, t1=V['SW_OUT'] + 2.0, cam=None, items=Sw))
    hud = C._it('hud', hud_svg(F), L / 2, Hs - 5); hud['a'] = dict(enter='fade', t=S.paper_reach(k1, Ro + 1) - .1, dur=.45, par=0, idle=None)
    shots.append(dict(name='HUD', t0=-1, t1=99, cam=None, items=[hud]))
    rings = S.blessing_rings(cxw, cyw, Ro + 9.5, rmax1 - 4, t_mid=S.paper_reach(k1, Rw - .5), view=None if F['k'] == 'W' else (L, Hs))
    rmax2 = dmax(tcx, tcy) + 12
    paper = [dict(cx=cxw, cy=cyw, keys=k1, rmax=rmax1, rim_from=Ro, shot='A', over=[stamp], rings=rings,
                  pulses=[dict(t=.32, v=340.0, r0=74.0 * Rw / 60, amp=.45, w=9.0), dict(t=S.paper_reach(k1, Rw - .5), v=300.0, r0=74.0 * Rw / 60, amp=.4, w=11.0)]),
             dict(cx=tcx, cy=tcy, keys=[[V['CLOSE'], rmax2, None], [V['CLOSE'] + .95, 0.0, [.55, 0, .35, 1]]], rmax=rmax2, rim_from=0.0)]
    return dict(L=L, H=Hs, W_px=pw, H_px=ph, fps=fps, dur=DUR, defs=C.PD.DEFS, paper=paper, wipes={}, tear=tear_spec, sheet3d=sheet3d,
                seq={v[0]: v[1].get('frames', 120) for v in C.SEQ.values()}, seqT={v[0]: v[1].get('period', 4) for v in C.SEQ.values()}, shots=shots)

def write_scene(sc, slug, key, title):
    od = os.path.join(PUB, slug); imd = os.path.join(od, 'img')
    if os.path.isdir(od): shutil.rmtree(od)
    os.makedirs(imd); copied = {}
    def rew(m_):
        src = m_.group(1)
        if src not in copied:
            nm = '%03d%s' % (len(copied), os.path.splitext(src)[1]); shutil.copy(src, os.path.join(imd, nm)); copied[src] = nm
        return 'href="@@IMG@@/%s"' % copied[src]
    def clean(e):
        d = dict(id=e['id'], role=e['role'], x=e['x'], y=e['y'], a=e['a'], svg=re.sub(r'href="file://([^"]+)"', rew, e['svg']))
        return d
    sc = dict(sc); sc['key'] = key; sc['title'] = title
    sc['shots'] = [dict(name=sh['name'], t0=sh['t0'], t1=sh['t1'], cam=sh['cam'], tf=sh.get('tf'), items=[clean(e) for e in sh['items']]) for sh in sc['shots']]
    for p_ in sc['paper']:
        if 'over' in p_: p_['over'] = [clean(e) for e in p_['over']]
    if sc.get('sheet3d'):          # E 第三版各层光栅化：桌面全屏；版张、邮戳、第四枚按各自的框，分辨率留够（第四枚放大到满屏也清楚）
        s3 = dict(sc['sheet3d']); ppx = sc['W_px'] / sc['L']
        def ras(key, box, scale, name):
            x0, y0, x1, y1 = box; tw = int(min(12000, round((x1 - x0) * ppx * scale))); th = int(round(tw * (y1 - y0) / (x1 - x0)))          # 10-23：不再卡 4096（国金原生 8616 宽，邮票放大到满屏要够清楚）
            svg = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d" viewBox="%s %s %s %s"><defs>%s</defs>%s</svg>' % (
                tw, th, f(x0), f(y0), f(x1 - x0), f(y1 - y0), C.PD.DEFS, re.sub(r'href="@@IMG@@/([^"]+)"', lambda m_: 'href="file://%s"' % os.path.join(imd, m_.group(1)), s3.pop(key)))
            C.K.render_svg(svg, os.path.join(imd, name), tw, th, C.CACHE); s3[key] = name
        ras('desk', [0, 0, sc['L'], sc['H']], 1.0, 'desk.png')
        ras('sheet', s3['sheet_box'], 1.25, 'sheet.png'); ras('pm', s3['pm_box'], 1.3, 'pm.png')
        ax0, ay0, ax1, ay1 = s3['art']; ras('tear', s3['tear_box'], 1.05 * sc['L'] / (ax1 - ax0), 'tear.png')
        from PIL import Image as _Im          # 明暗层和背面用的遮罩：只要第四枚的外形，缩到 ≤ 900 px（原来每一条都拿整张高清图当遮罩，国金那种尺寸渲得极慢）
        tim = _Im.open(os.path.join(imd, 'tear.png')).convert('RGBA'); kk = min(1.0, 900.0 / tim.width)
        am = tim.split()[3].resize((max(1, int(tim.width * kk)), max(1, int(tim.height * kk))), _Im.LANCZOS)
        mk = _Im.new('RGBA', am.size, (255, 255, 255, 0)); mk.putalpha(am); mk.save(os.path.join(imd, 'tear_mask.png')); s3['tear_mask'] = 'tear_mask.png'
        sc['sheet3d'] = s3
    if sc.get('tear'):          # 撕下来的那一枚光栅化成 PNG（给 TearOverlay 切条做 3D 弯曲）：图案区放大到满屏时也够清楚
        tr = dict(sc['tear']); x0, y0, x1, y1 = tr['box']; ax0, ay0, ax1, ay1 = tr['art']
        tw = int(min(4096, round(sc['W_px'] * (x1 - x0) / (ax1 - ax0) * 1.05))); th = int(round(tw * (y1 - y0) / (x1 - x0)))
        svg = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d" viewBox="%s %s %s %s"><defs>%s</defs>%s</svg>' % (
            tw, th, f(x0), f(y0), f(x1 - x0), f(y1 - y0), C.PD.DEFS, tr.pop('svg'))
        C.K.render_svg(svg, os.path.join(imd, 'tear.png'), tw, th, C.CACHE); tr['png'] = 'tear.png'; sc['tear'] = tr
    json.dump(sc, open(os.path.join(od, 'scene.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    return od, len(copied)

def export(name, ver='15', short=600, fps=30, ov=None, tag=''):
    """导出一个比例一个版本：public/v3_<slug>_<版本>/scene.json，并把合成写进 public/v3/manifest.json（id = v3-<slug>-<版本>）"""
    title, W, H = RATIOS[name]; F = frame(W, H); slug = 'v3_%s%s_%s' % (SLUG3[name], tag, ver)
    if F['k'] == 'X':
        n, Fp = panels(F); sc = build_scene(Fp, ver, short, fps); od, nimg = write_scene(sc, slug, name, title)
        spec = dict(id='v3-%s-%s' % (SLUG3[name], ver), title=title, W_px=sc['W_px'] * n, H_px=sc['H_px'], fps=fps, dur=sc['dur'], perf=True,
                    panels=[dict(slug=slug, x=i / float(n), w=1.0 / n, t_off=sc['dur'] * i / n) for i in range(n)])
    else:
        sc = build_scene(F, ver, short, fps, ov=ov); od, nimg = write_scene(sc, slug, name, title)
        spec = dict(id='v3-%s%s-%s' % (SLUG3[name], tag, ver), title=title, W_px=sc['W_px'], H_px=sc['H_px'], fps=fps, dur=sc['dur'], perf=False, panels=[dict(slug=slug, x=0, w=1, t_off=0)])
    mp = os.path.join(PUB, 'v3', 'manifest.json'); man = json.load(open(mp)) if os.path.exists(mp) else []
    man = [m for m in man if m['id'] != spec['id']] + [spec]; json.dump(man, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('导出', spec['id'], od, '图片', nimg, spec['W_px'], spec['H_px'], C.SEQ.keys()); return spec

# ---------------------------------------------------------------------------------------------------------------
# 静帧总览
def render_items(svg_body, F, out, short=300):
    L, Hs = F['L'], F['Hs']
    pw, ph = (int(round(short * L / Hs)), short) if L >= Hs else (short, int(round(short * Hs / L)))
    C.CC.PX = pw / L
    svg = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="%d" height="%d" viewBox="0 0 %s %s"><defs>%s</defs><rect x="-5" y="-5" width="%s" height="%s" fill="%s"/>%s</svg>' % (
        pw, ph, f(L), f(Hs), C.PD.DEFS, f(L + 10), f(Hs + 10), CREAM, svg_body)
    C.K.render_svg(svg, out, pw, ph, C.CACHE); return out

def boards(name, short=300):
    title, W, H = RATIOS[name]; F = frame(W, H); outs = []
    if F['k'] == 'X':
        n, Fp = panels(F); ps = boards_frame(Fp, name + '_单张', short); ims = [Image.open(p).convert('RGB') for p in ps]
        # 邮票联张：同一时刻每张在不同阶段（A / B / C 轮流）
        w1, h1 = ims[0].size; strip = Image.new('RGB', (w1 * n, h1), (251, 253, 240))
        for i in range(n): strip.paste(ims[i % len(ims)], (i * w1, 0))
        d = ImageDraw.Draw(strip)
        for i in range(1, n):
            x = i * w1; d.rectangle([x - 4, 0, x + 4, h1], fill=(251, 253, 240))
            for y in range(4, h1, 11): d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(127, 181, 26))
        p = os.path.join(OUTD, '%s_联张.png' % name); strip.save(p); return [p], F
    return boards_frame(F, name, short), F

def boards_frame(F, name, short=300, outdir=None):
    C.SEQ.clear(); outs = []; OUTD_ = OUTD
    if outdir: globals()['OUTD'] = outdir          # 高清版另存一个文件夹（旧图可能已被用户批注）
    A, win = shot_meet_r(F)
    outs.append(render_items(''.join(e['svg'] for e in A) + hud_svg(F), F, os.path.join(OUTD, '%s_A.png' % name), short))
    B, sun = shot_depart_r(F)
    outs.append(render_items(''.join(e['svg'] for e in B) + hud_svg(F), F, os.path.join(OUTD, '%s_B.png' % name), short))
    D, _ = shot_board_r(F)
    outs.append(render_items(''.join(e['svg'] for e in D) + hud_svg(F), F, os.path.join(OUTD, '%s_D.png' % name), short))
    E, _ = shot_wish_r(F)
    outs.append(render_items(''.join(e['svg'] for e in E) + hud_svg(F), F, os.path.join(OUTD, '%s_E.png' % name), short))
    Cm, rows, rr, n, s = main_r(F)
    outs.append(render_items('<g transform="scale(%s)">%s</g>' % (f(s), ''.join(e['svg'] for e in Cm)), F, os.path.join(OUTD, '%s_C.png' % name), short))
    globals()['OUTD'] = OUTD_
    return outs          # A B D E C（30 秒版的顺序）

def overview(names=None, short=260):
    names = names or list(RATIOS)
    fnt = lambda z: ImageFont.truetype('<本地字体目录>/AlibabaPuHuiTi-3-85-Bold.ttf', z)
    rows = []
    for nm in names:
        ps, F = boards(nm, short); ims = [Image.open(p).convert('RGB') for p in ps]; rows.append((nm, F, ims)); print(nm, F['k'], [im.size for im in ims], flush=True)
    W_ = 3000; pad = 24; out = []
    for nm, F, ims in rows:
        title, W, H = RATIOS[nm]
        if F['k'] == 'X': cells = [ims[0].resize((W_ - 2 * pad, int(ims[0].height * (W_ - 2 * pad) / ims[0].width)))]
        elif F['a'] < 2.4:          # 窄的一排横放，按总宽缩到放得下
            hh = min(720 if F['k'] == 'P' else 560, (W_ - 2 * pad - 18 * (len(ims) - 1)) / sum(im.width / im.height for im in ims))
            cells = [im.resize((int(im.width * hh / im.height), int(hh))) for im in ims]
        else:                        # 宽的三张竖排
            ww = W_ - 2 * pad; cells = [im.resize((ww, int(im.height * ww / im.width))) for im in ims]
        out.append((title, '%d×%d  ·  %s 档' % (W, H, F['k']), cells, F['k'] == 'X' or F['a'] >= 2.4))
    Htot = sum(70 + (sum(c.height + 12 for c in cells) if vert else max(c.height for c in cells)) + pad for _, _, cells, vert in out) + pad
    g = Image.new('RGB', (W_, Htot), (246, 248, 240)); d = ImageDraw.Draw(g); y = pad
    for title, sub, cells, vert in out:
        d.text((pad, y), title, fill=(60, 100, 10), font=fnt(40)); d.text((pad + 520, y + 10), sub, fill=(120, 140, 90), font=fnt(28)); y += 70
        if vert:
            for c in cells: g.paste(c, (pad, y)); y += c.height + 12
        else:
            x = pad
            for c in cells: g.paste(c, (x, y)); x += c.width + 18
            y += max(c.height for c in cells)
        y += pad
    p = os.path.join(OUTD, '多比例总览.jpg'); g.save(p, quality=86); print(p); return p

SHOT_NAMES = ['A 相遇', 'B 出发', 'D 登机牌', 'E 祝福', 'C 总构图']
NARROW = ['竖屏9比16', '竖屏3比4', '云玺中上', '云玺右', '地铁']; WIDE = ['国美', '国金', '云玺左下', '超长8比1', '天府式']

def overview_hd():
    """给用户批注用的高清总览（10-23 用户："可以给我一张高清的吗，我做一下批注，也可以拆成两张"）：
    1 窄屏（竖屏 / 近方 / 常规横）每个比例一排五镜头，放不下就折两排；2 宽屏和长卷，每个镜头占满宽。每张小图上方标镜头名"""
    hd = os.path.join(OUTD, '高清'); os.makedirs(hd, exist_ok=True)
    fnt = lambda z: ImageFont.truetype('<本地字体目录>/AlibabaPuHuiTi-3-85-Bold.ttf', z)
    def sheet(blocks, Wd, out):
        pad, gap, lab, head = 40, 26, 58, 96
        Ht = pad + sum(head + sum(lab + max(im.height for im in row) + gap for row in rows) + pad for _, _, rows in blocks)
        g = Image.new('RGB', (Wd, Ht), (246, 248, 240)); d = ImageDraw.Draw(g); y = pad
        for title, sub, rows in blocks:
            d.text((pad, y + 10), title, fill=(60, 100, 10), font=fnt(56)); d.text((pad + 40 + d.textlength(title, font=fnt(56)), y + 30), sub, fill=(120, 140, 90), font=fnt(34)); y += head
            for row in rows:
                x = pad; rh = max(im.height for im in row)
                for im in row:
                    d.text((x + 4, y + 8), im.info.get('lab', ''), fill=(95, 154, 11), font=fnt(38)); g.paste(im, (x, y + lab)); x += im.width + gap
                y += lab + rh + gap
            y += pad
        g.save(out, quality=90); print(out, g.size, flush=True); return out
    def labeled(ims, names):
        for im, nm in zip(ims, names): im.info['lab'] = nm
        return ims
    # 1 窄屏
    Wd = 4200; avail = Wd - 2 * 40; blocks = []
    for nm in NARROW:
        title, W, H = RATIOS[nm]; F = frame(W, H)
        ims = labeled([Image.open(p_).convert('RGB') for p_ in boards_frame(F, nm, 820, hd)], SHOT_NAMES)
        asp = [im.width / im.height for im in ims]; h = min(1300, (avail - 26 * 4) / sum(asp))
        rows = [ims] if h >= 700 else [ims[:3], ims[3:]]
        out_rows = []
        for row in rows:
            hh = min(1300, (avail - 26 * (len(row) - 1)) / sum(im.width / im.height for im in row), 900 if len(rows) > 1 else 1300)
            rr = [im.resize((int(im.width * hh / im.height), int(hh)), Image.LANCZOS) for im in row]
            out_rows.append(labeled(rr, [im.info['lab'] for im in row]))
        blocks.append((title, '%d×%d · %s 档' % (W, H, F['k']), out_rows)); print(nm, flush=True)
    sheet(blocks, Wd, os.path.join(OUTD, '多比例总览_高清_1窄屏.jpg'))
    # 2 宽屏和长卷
    Wd = 3600; avail = Wd - 2 * 40; blocks = []
    for nm in WIDE:
        title, W, H = RATIOS[nm]; F = frame(W, H)
        if F['k'] == 'X':
            n, Fp = panels(F); pw_ = avail / n; ps = boards_frame(Fp, nm + '_单张', int(pw_ / Fp['a'] * 1.3) + 1, hd)
            one = [Image.open(p_).convert('RGB') for p_ in ps]; rows = []
            for k0 in (0, 2):          # 两个时刻：同一时刻每张在不同阶段
                w1, h1 = one[0].size; strip = Image.new('RGB', (w1 * n, h1), (251, 253, 240)); d = ImageDraw.Draw(strip); names = []
                for i in range(n): strip.paste(one[(i + k0) % 5], (i * w1, 0)); names.append(SHOT_NAMES[(i + k0) % 5][0])
                bw, r_, st = h1 * .032, h1 * .0105, h1 * .036
                for i in range(1, n):
                    x = i * w1; d.rectangle([x - bw / 2, 0, x + bw / 2, h1], fill=(251, 253, 240))
                    yy = st * .25
                    while yy < h1: d.ellipse([x - r_, yy - r_, x + r_, yy + r_], fill=(127, 181, 26)); yy += st
                strip = strip.resize((int(avail), int(h1 * avail / strip.width)), Image.LANCZOS); strip.info['lab'] = '联张（%d 张错开）：' % n + ' / '.join(names)
                rows.append([strip])
        else:
            short = int(avail / F['a']) + 1
            ims = labeled([Image.open(p_).convert('RGB') for p_ in boards_frame(F, nm, short, hd)], SHOT_NAMES)
            rows = [[labeled([im.resize((int(avail), int(im.height * avail / im.width)), Image.LANCZOS)], [im.info['lab']])[0]] for im in ims]
        blocks.append((title, '%d×%d · %s 档' % (W, H, F['k']), rows)); print(nm, flush=True)
    sheet(blocks, Wd, os.path.join(OUTD, '多比例总览_高清_2宽屏.jpg'))

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else '总览'
    if cmd == '总览': overview(sys.argv[2:] or None)
    elif cmd == '静帧': [print(boards(n)[0]) for n in sys.argv[2:]]
    elif cmd == '高清总览': overview_hd()
    elif cmd == '导出':
        a_ = sys.argv[2:]; export(a_[0], a_[1] if len(a_) > 1 else '15', int(a_[2]) if len(a_) > 2 else 600, int(a_[3]) if len(a_) > 3 else 30)
