# -*- coding: utf-8 -*-
"""9:16 竖屏手排版（10-23 用户："还是分开做吧……竖版 9:16/3:4，方形 1:1，横屏 4:3、16:9……"，顺序 9:16 → 16:9 → 1:1 → 4:3）。
单位：宽 100、高 177.8。每个镜头的坐标都在这里手调，零件来自 shots_v2 / ratios / parts_v3。
    python3 layout_916.py        出五张静帧 + 拼板 → 输出/分比例/9比16/
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cs as C
import shots_v2 as S
import ratios as R
import parts_v3 as P3
from cs import f, RH, G1, G2, CREAM, HALO, YEL

L, H = 100.0, 1920 / 1080 * 100.0
F = R.frame(1080, 1920)
OUT = os.path.join(C.WS, '输出', '分比例', '9比16'); os.makedirs(OUT, exist_ok=True)

def tt_place(head, cx_vis, cy_vis):
    """抬头那张：让「脸到胸口」的视觉重心（两眼中点往下 0.3 头宽、往右 0.1 头宽）落在 (cx_vis, cy_vis)；返回 (sc, ox, oy)"""
    s = C.SRC['tt']; sc = head / s['head']; ex, ey = s['eye']
    eye_x, eye_y = cx_vis - .1 * head, cy_vis - .3 * head
    return sc, eye_x - ex * sc, eye_y - ey * sc

def tt_item(role, sc, ox, oy, ax, ay):
    if 'tt' in C.SEQ: return C._it(role, C.seq_figure('tt', sc, ox, oy), ax, ay)
    pl = C.place_img('tt', 'char', sc, ox, oy, (-200, -RH - 60, L + 200, H + 60)); return C._it(role, C.figure(pl), ax, ay)

# ---------------------------------------------------------------------------------------------------------------
def shot_A():
    """A 相遇（用户 10-23 批注：顶部太空，圆 + 角色上移；红圈里的视觉重心对准圆心；角色放大 30–50%；邮票崩坏了；邮戳不够精致；
    去掉签名前的横线；中间分割线再细一些、字大幅缩小、可以重复两次）"""
    cx, cy, Rw, rw = 50.0, 64.0, 47.0, 7.5; Ro = Rw + rw; head = 40.5          # 人物放大约 30%；圆跟着放大到左右出血，圆环上沿才能从头顶露出来
    its = R._tile_glow(L, H, cx, cy - Rw * .4, Rw)
    sc, ox, oy = tt_place(head, cx, cy)
    inside, ring, waves, _ = S.postmark_window(cx, cy, Rw, rw, S.ring_text(), 4.0, fig=(head, cy - .3 * head, -.1 * head), waves_side=1)
    pw = 90.0; pcx, pcy = 49.0, 133.0
    its.append(C._it('envelope', S.envelope_back(pcx - pw * .2, pcy - pw * .24, pw * .84, -9), pcx - pw * .2, pcy - pw * .24))
    px_, py_ = 88.0, 10.0
    its.append(C._it('trail', C.dashed_path('M%s,%s Q%s,%s %s,%s' % (f(cx + Rw * .55), f(cy - Rw * .72), f(78), f(16), f(px_ - 5), f(py_ + 2)), '#d6ec9c', .6, (1.8, 1.4), .9), 80, 14))
    its.append(C._it('window', inside, cx, cy)); its.append(C._it('ring', ring, cx, cy))
    its.append(tt_item('hero', sc, ox, oy, cx, cy - head * .3))
    its.append(C._it('card', S.postcard_v2(pcx, pcy, pw, -4, v3=True), pcx, pcy))
    its.append(C._it('stickers', C.png('K3_点点爱心', pcx - pw * .46, pcy + pw * .3, 7.5, -10) + C.png('K3_四角星黄', pcx + pw * .47, pcy - pw * .33, 5.5), pcx, pcy))
    # 左上角一枚邮票 + 精致邮戳（压在邮票右下角，整枚都看得见、不被任何东西挡）
    sx, sy, sw = 14.0, 19.5, 16.5; sh = sw * 1.22
    its.append(C._it('stamps', S.stamp_piece(sx, sy, sw, sh, S.stamp_inner_luggage(sx, sy, sw, sh), -8, None), sx, sy, 0))
    its.append(C._it('stamp_pm', '<circle cx="%s" cy="%s" r="%s" fill="#fbfdf0" opacity=".25"/>' % (f(sx + sw * .48), f(sy + sh * .42), f(6.2))
                     + S.postmark_fine(sx + sw * .48, sy + sh * .42, 7.2, col='#fbfdf0', rot=-16, paper='#8dc01e'), sx + sw * .48, sy + sh * .42))
    its.append(C._it('plane', C.paper_plane(px_, py_, 7.0, -24), px_, py_))
    return its, dict(cx=cx, cy=cy, R=Rw, rw=rw)

def shot_B():
    """B 出发（用户 10-23：角色再上移一些）"""
    P = R.depart_layout(F); hh = H * .64
    P['hero'] = (48.0, hh); P['hero_top'] = H - hh * .9 - 11
    x0, x1, ym, two, cap = P['slogan']; P['slogan'] = (x0, x1, H * .214, two, cap)          # 标语跟着上移，英文别被她的马尾盖住
    return R.depart_custom(F, P)

def shot_D(H=H, win=(50.0, 21.0, 60.0, 76.0), pass_y=141.0):
    """D 登机牌（用户 10-23：舷窗要更精致；红圈里的视觉重心对准舷窗中心；后面的白方块看不懂（是遮光板在静帧里没裁）；登机牌边距问题多；下方太空，两个元素下移）"""
    its = []; tdefs, tfill = S.icon_tile(base='#8dc01e', ink='#98ca2d'); mid = C.uid('pe')
    bites = ''.join('<circle cx="0" cy="%s" r="1.5"/>' % f(y) for y in np.arange(1.8, H + 2, 4.2))
    gid_ = C.uid('te')          # 右边沿刚好在画面外，往左一抽就露出底下的邮票页；右边沿带一道影子，看得出是一张纸被抽走
    its.append(C._it('tile', '<mask id="%s"><rect x="-1" y="-10" width="%s" height="%s" fill="#fff"/><g fill="#000">%s</g></mask>' % (mid, f(L + 1.5), f(H + 20), bites)
                     + '<linearGradient id="%s" x1="0" x2="1"><stop offset="0" stop-color="#1e4600" stop-opacity=".35"/><stop offset="1" stop-color="#1e4600" stop-opacity="0"/></linearGradient>' % gid_
                     + '<rect x="%s" y="-10" width="6" height="%s" fill="url(#%s)"/>' % (f(L + 1.5), f(H + 20), gid_)
                     + '<rect x="-3.5" y="-10" width="4" height="%s" fill="#5f9a0b" opacity=".25"/>' % f(H + 20)
                     + '<g mask="url(#%s)">%s<rect x="-1" y="-30" width="%s" height="%s" fill="%s"/></g>' % (mid, tdefs, f(L + 1.5), f(H + 60), tfill), L / 2, H / 2))
    wx, wt, ww, wh = win          # 默认 = 9:16 验收过的；寿县侧屏（高 233）传自己的
    win = P3.cabin_window_v3(wx, wt, ww, wh)
    gid = C.uid('dg')
    its.append(C._it('glow', ('<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#d6ef80" stop-opacity=".7"/><stop offset="1" stop-color="#a6d236" stop-opacity="0"/></radialGradient>'
                              '<rect x="-30" y="-2" width="%s" height="%s" fill="url(#%s)"/>') % (gid, f(wx), f(wt + wh / 2), f(70), f(L + 60), f(H + 4), gid), wx, wt + wh / 2))
    arcs = ''.join('<path d="M%s,%s Q%s,%s %s,%s" fill="none" stroke="#c2e26a" stroke-width=".8" stroke-dasharray="2.4 2" opacity=".9"/>' % (f(-10), f(yy), f(60), f(yy - 40), f(L + 10), f(yy - 10)) for yy in (pass_y - 23, pass_y + 27))
    its.append(C._it('arcs', arcs, L / 2, 140))
    its.append(C._it('wpanel', win['panel'], wx, wt + wh / 2))
    its.append(C._it('sky', win['sky'], wx, wt + wh / 2))
    its.append(C._it('wclouds', win['clouds'], wx, wt + wh / 2, clipd=win['wd']))
    its.append(C._it('glare', win['glare'], wx, wt + wh / 2))
    its.append(C._it('shade', win['shade'], wx, wt + wh / 2, clipd=win['wd'], shade_dy=win['shade_dy']))
    head = ww * .52; sc, ox, oy = tt_place(head, wx, wt + wh / 2)
    its.append(tt_item('hero', sc, ox, oy, wx, wt + wh / 2))
    bp = P3.boarding_pass_v3(50.0, pass_y, 94.0, -4)
    its.append(C._it('pass', bp['static'], 50.0, pass_y))
    for i, (svg, px, py, alts) in enumerate(bp['flaps']): its.append(C._it('flap', svg, px, py, i, alts=alts))
    scan, scx, scy, scw = bp['scan']; its.append(C._it('scan', scan, scx, scy, w_scan=scw))
    stx, sty, sr = bp['stamp']
    its.append(C._it('stamp', '<circle cx="%s" cy="%s" r="%s" fill="#fbfdf0" opacity=".8"/>' % (f(stx), f(sty), f(sr * .8)) + S.postmark_fine(stx, sty, sr, col=G1, rot=-16, top=S.CITY['en'], bottom='NAHIDA FES'), stx, sty))
    its.append(C._it('stickers', C.png('K3_四角星黄', 93, pass_y - 20, 5.0) + C.png('K3_闪光', 7, pass_y + 20, 4.5), 50, pass_y - 1))
    its.append(C._it('plane', C.paper_plane(86, 12, 6.5, -18), 86, 12))
    return its, (50.0, pass_y, 94.0, bp['h'])

def shot_E():
    """E 祝福（用户 10-23：这一页非常混乱、边距问题多 → 做成邮票小版张：四方连，每枚放不同内容，参考真邮票）"""
    its = []; bg = '#78ad0f'
    tdefs, tfill = S.icon_tile(base=bg, ink='#82b61a')
    its.append(C._it('band', tdefs + '<rect x="-30" y="-10" width="%s" height="%s" fill="%s"/>' % (f(L + 60), f(H + 20), tfill), L / 2, H / 2))
    sx0, sy0, sx1, sy1 = 6.0, 8.0, 94.0, H - 13.0          # 版张纸
    sheet = ('<rect x="%s" y="%s" width="%s" height="%s" rx="1.2" fill="%s" opacity=".22" transform="translate(1.2 1.8)"/>' % (f(sx0), f(sy0), f(sx1 - sx0), f(sy1 - sy0), C.SHC)
             + '<rect x="%s" y="%s" width="%s" height="%s" rx="1.2" fill="#fbfdf0"/>' % (f(sx0), f(sy0), f(sx1 - sx0), f(sy1 - sy0))
             + '<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#cfe6a0" stroke-width=".4"/>' % (f(sx0 + 2.2), f(sy0 + 2.2), f(sx1 - sx0 - 4.4), f(sy1 - sy0 - 4.4)))
    t1, b1 = C.T('「旅叶知微」第四届纳西妲生日会', 4.6, G1, 900, .08, cx=L / 2, top=sy0 + 7.5)
    t2, b2 = C.T('纪念邮票 · COMMEMORATIVE STAMPS', 2.9, G2, 800, .22, cx=L / 2, top=b1[3] + 2.2)
    deco = '<path d="M%s,%s H%s M%s,%s H%s" stroke="#bcdc76" stroke-width=".45"/>' % (f(sx0 + 8), f((b2[1] + b2[3]) / 2), f(b2[0] - 2.5), f(b2[2] + 2.5), f((b2[1] + b2[3]) / 2), f(sx1 - 8))
    its.append(C._it('sheet', sheet + t1 + t2 + deco, L / 2, H / 2))
    # 四方连：两列两排，枚与枚之间一排齿孔（孔里露出底下的深绿）
    gx0, gx1 = sx0 + 6.0, sx1 - 6.0; gy0 = b2[3] + 7.0; gut = 4.0
    cw = (gx1 - gx0 - gut) / 2; ch = cw * 1.42; gy1 = gy0 + ch * 2 + gut
    cells = [(gx0, gy0), (gx0 + cw + gut, gy0), (gx0, gy0 + ch + gut), (gx0 + cw + gut, gy0 + ch + gut)]
    arts = []
    # (4-1) 相遇：抬头的脸
    x0, y0 = cells[0]; scc, oxx, oyy = tt_place(cw * .78, x0 + cw / 2, y0 + ch * .52)
    a1 = C.figure(C.place_img('tt', 'char', scc, oxx, oyy, (x0, y0, x0 + cw, y0 + ch)), outline=False) if 'tt' not in C.SEQ else C.seq_figure('tt', scc, oxx, oyy)
    leaves = C.png('K2_枝叶_左下起', x0 + cw * .22, y0 + ch * .75, cw * .5)
    arts.append(P3.stamp_cell(x0, y0, x0 + cw, y0 + ch, leaves + a1, '1027', '相遇', '(4-1)', art_bg='#e3f2bd'))
    # (4-2) 出发：旅行箱
    x0, y0 = cells[1]; s_ = C.SRC['xl']; bx0, by0, bx1, by1 = s_['bbox']; sc2 = ch * 1.05 / (by1 - by0)
    ox2 = x0 + cw * .5 - (bx0 + bx1) / 2 * sc2; oy2 = y0 + ch * .1 - by0 * sc2
    a2 = C.figure(C.place_img('xl', 'char', sc2, ox2, oy2, (x0, y0, x0 + cw, y0 + ch)), outline=False)
    sun2 = '<circle cx="%s" cy="%s" r="%s" fill="#fbeea6"/>' % (f(x0 + cw * .72), f(y0 + ch * .24), f(cw * .2))
    arts.append(P3.stamp_cell(x0, y0, x0 + cw, y0 + ch, sun2 + a2, '1027', '出发', '(4-2)', art_bg='#f3f6dc'))
    # (4-3) 旅叶知微：字票
    x0, y0 = cells[2]; ss = cw * .3
    a3 = ''.join(C.big_text_c(t_, ss, x0 + cw * .47, y0 + ch * yy, cols=('#fbfdf0', '#eef7d6'), ring=G1, ring_w=.9, edge=None, shadow=False, ls=.02) for t_, yy in (('旅叶', .42), ('知微', .62)))
    a3 += C.T('第四届纳西妲生日会', cw * .066, '#f3fae0', 900, .08, cx=x0 + cw * .47, top=y0 + ch * .67)[0]
    a3 += '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#a8d63e" stroke-width=".7"/>' % (f(x0 + cw * .47), f(y0 + ch * .5), f(cw * .44))
    arts.append(P3.stamp_cell(x0, y0, x0 + cw, y0 + ch, a3, '1027', '', '(4-3)', art_bg='#8dc01e', face_ink='#fbfdf0'))
    # (4-4) 10.27：日期票，底下一条很淡的城市剪影
    x0, y0 = cells[3]; ds = cw * .34
    a4 = S.city_silhouette(cw * 3, y0 + ch * .86, ch * .22, t1='#e6f1c8', t2='#d6eaa8', ccx=x0 + cw * .7)
    a4 += C.big_text_c('10.27', ds, x0 + cw / 2, y0 + ch * .5, cols=(G1, G2), ring=HALO, ring_w=.9, edge=None, shadow=False, ls=0)
    a4 += C.T('HAPPY BIRTHDAY', cw * .07, G2, 800, .3, cx=x0 + cw / 2, top=y0 + ch * .55)[0]
    arts.append(P3.stamp_cell(x0, y0, x0 + cw, y0 + ch, a4, '1027', '', '(4-4)', art_bg='#f7f9e6'))
    perf = ''.join(P3.perf_rect(x, y, x + cw, y + ch, r=.75, step=2.4, fill=bg) for x, y in cells)
    its.append(C._it('stamps4', ''.join(arts) + perf, L / 2, (gy0 + gy1) / 2))
    # 版边：底部编号 + 套色标记
    ft = C.T('NAHIDA FES 2026 · (4-1)—(4-4)', 2.6, G2, 800, .2, left=sx0 + 5, cy=sy1 - 6)[0]
    marks = ''.join('<circle cx="%s" cy="%s" r="1.1" fill="%s"/>' % (f(sx1 - 6 - i * 3.2), f(sy1 - 6), c_) for i, c_ in enumerate(('#e8a5b0', YEL, G2, G1)))
    its.append(C._it('selvage', ft + marks, L / 2, sy1 - 6))
    # 注销邮戳：盖在 (4-4) 右下角并压出版边（动效里最后砸下）
    x0, y0 = cells[3]; pmx, pmy = x0 + cw * .8, y0 + ch * .92
    its.append(C._it('pm', S.cancel_lines(pmx - 26, pmx - 7, pmy + 1, 3.0, col=G1, w=.8, op=.85) + S.postmark_fine(pmx, pmy, 9.0, col=G1, rot=-14, top=S.CITY['en'], bottom='NAHIDA FES'), pmx, pmy))
    return its

def shot_E2(c_items=None):
    """E 祝福第二版（用户 10-23："四方连最好要连起来……最后一张就是 E 中的某一张，然后转场直接是撕下来飘到整个屏幕"）：
    四枚连在一起，只隔一排齿孔；第四枚的图案区按屏幕比例（9:16）放 C 总构图的缩小版——动效里它沿齿孔撕下来、放大到满屏，正好接成 C。
    返回 (items, 第四枚图案区 (x0, y0, x1, y1))"""
    its = []; bg = '#78ad0f'
    tdefs, tfill = S.icon_tile(base=bg, ink='#82b61a')
    its.append(C._it('band', tdefs + '<rect x="-30" y="-10" width="%s" height="%s" fill="%s"/>' % (f(L + 60), f(H + 20), tfill), L / 2, H / 2))
    sx0, sy0, sx1, sy1 = 5.0, 6.5, 95.0, H - 10.5
    sheet = ('<rect x="%s" y="%s" width="%s" height="%s" rx="1.2" fill="%s" opacity=".22" transform="translate(1.2 1.8)"/>' % (f(sx0), f(sy0), f(sx1 - sx0), f(sy1 - sy0), C.SHC)
             + '<rect x="%s" y="%s" width="%s" height="%s" rx="1.2" fill="#fbfdf0"/>' % (f(sx0), f(sy0), f(sx1 - sx0), f(sy1 - sy0))
             + '<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#cfe6a0" stroke-width=".4"/>' % (f(sx0 + 2), f(sy0 + 2), f(sx1 - sx0 - 4), f(sy1 - sy0 - 4)))
    t1, b1 = C.T('「旅叶知微」第四届纳西妲生日会', 4.2, G1, 900, .08, cx=L / 2, top=sy0 + 5.0)
    t2, b2 = C.T('纪念邮票 · COMMEMORATIVE STAMPS', 2.6, G2, 800, .22, cx=L / 2, top=b1[3] + 1.8)
    deco = '<path d="M%s,%s H%s M%s,%s H%s" stroke="#bcdc76" stroke-width=".45"/>' % (f(sx0 + 7), f((b2[1] + b2[3]) / 2), f(b2[0] - 2.5), f(b2[2] + 2.5), f((b2[1] + b2[3]) / 2), f(sx1 - 7))
    its.append(C._it('sheet', sheet + t1 + t2 + deco, L / 2, H / 2))
    cw = 38.0; mg = cw * .07; aw = cw - 2 * mg; ah = aw * H / L; ch = ah + mg * 3.6          # 图案区比例 = 屏幕比例
    gx0 = L / 2 - cw; gy0 = b2[3] + 3.2; gx1, gy1 = gx0 + 2 * cw, gy0 + 2 * ch
    cells = [(gx0, gy0), (gx0 + cw, gy0), (gx0, gy0 + ch), (gx0 + cw, gy0 + ch)]
    arts = []
    x0, y0 = cells[0]; scc, oxx, oyy = tt_place(cw * .8, x0 + cw / 2, y0 + ch * .5)
    a1 = C.png('K2_枝叶_左下起', x0 + cw * .24, y0 + ch * .76, cw * .5) + (C.figure(C.place_img('tt', 'char', scc, oxx, oyy, (x0, y0, x0 + cw, y0 + ch)), outline=False) if 'tt' not in C.SEQ else C.seq_figure('tt', scc, oxx, oyy))
    arts.append((P3.stamp_cell(x0, y0, x0 + cw, y0 + ch, a1, '1027', '相遇', '(4-1)', art_bg='#e3f2bd'), x0, y0))
    x0, y0 = cells[1]; s_ = C.SRC['xl']; bx0, by0, bx1, by1 = s_['bbox']; sc2 = ch * .98 / (by1 - by0)
    ox2 = x0 + cw * .5 - (bx0 + bx1) / 2 * sc2; oy2 = y0 + ch * .1 - by0 * sc2
    a2 = '<circle cx="%s" cy="%s" r="%s" fill="#fbeea6"/>' % (f(x0 + cw * .72), f(y0 + ch * .22), f(cw * .2)) + C.figure(C.place_img('xl', 'char', sc2, ox2, oy2, (x0, y0, x0 + cw, y0 + ch)), outline=False)
    arts.append((P3.stamp_cell(x0, y0, x0 + cw, y0 + ch, a2, '1027', '出发', '(4-2)', art_bg='#f3f6dc'), x0, y0))
    x0, y0 = cells[2]; ss = cw * .3
    a3 = '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#a8d63e" stroke-width=".7"/>' % (f(x0 + cw * .5), f(y0 + ch * .46), f(cw * .42))
    a3 += ''.join(C.big_text_c(t_, ss, x0 + cw * .5, y0 + ch * yy, cols=('#fbfdf0', '#eef7d6'), ring=G1, ring_w=.9, edge=None, shadow=False, ls=.02) for t_, yy in (('旅叶', .41), ('知微', .58)))
    a3 += C.T('第四届纳西妲生日会', cw * .066, '#f3fae0', 900, .08, cx=x0 + cw * .5, top=y0 + ch * .63)[0]
    arts.append((P3.stamp_cell(x0, y0, x0 + cw, y0 + ch, a3, '1027', '', '(4-3)', art_bg='#8dc01e', face_ink='#fbfdf0'), x0, y0))
    for ci, (sv, xx, yy) in enumerate(arts):
        its.append(C._it('stamp', sv + P3.perf_rect(xx, yy, xx + cw, yy + ch, r=.75, step=2.4, fill=bg), xx + cw / 2, yy + ch / 2, ci))
    # 第四枚：C 总构图的缩小版（撕下来的就是它）。底下先画一个沿齿孔的「缺口」，撕走以后露出来
    x0, y0 = cells[3]; ax0, ay0 = x0 + mg, y0 + mg
    its.append(C._it('hole', '<path d="%s" fill="%s"/>' % (P3.torn_edge_d(x0, y0, x0 + cw, y0 + ch), bg), x0 + cw / 2, y0 + ch / 2))
    c_items = c_items if c_items is not None else shot_C()
    mini = '<g transform="translate(%s %s) scale(%s)">%s</g>' % (f(ax0), f(ay0), f(aw / L), ''.join(e['svg'] for e in c_items) + R.hud_svg(F))
    t4 = P3.stamp_cell(x0, y0, x0 + cw, y0 + ch, mini, '', '', '1027摩拉 (4-4)', art_bg='#f7f9e6', inscr='须弥邮政')          # 面值挪到底边（放大到满屏时不压标题）
    td = P3.torn_edge_d(x0, y0, x0 + cw, y0 + ch)
    tsvg = C.clip(td, t4); tbox = (x0, y0, x0 + cw, y0 + ch); its.append(C._it('tear', tsvg, x0 + cw / 2, y0 + ch / 2, 3))
    ft = C.T('NAHIDA FES 2026 · (4-1)—(4-4)', 2.4, G2, 800, .2, left=sx0 + 5, cy=sy1 - 4.2)[0]
    marks = ''.join('<circle cx="%s" cy="%s" r="1.0" fill="%s"/>' % (f(sx1 - 6 - i * 3.0), f(sy1 - 4.2), c_) for i, c_ in enumerate(('#e8a5b0', YEL, G2, G1)))
    its.append(C._it('selvage', ft + marks, L / 2, sy1 - 4))
    # 动效用：一道光扫过整张版张；注销邮戳盖在 (4-3) 右下角（不压第四枚，撕走的时候它留在版张上）
    sd = C.rect_d(sx0, sy0, sx1, sy1)
    its.append(C._it('shine', '<path d="M%s,%s l%s,0 l%s,%s l%s,0 Z" fill="#ffffff" opacity=".35"/>' % (f(sx0 - 30), f(sy0), f(12), f(-20), f(sy1 - sy0), f(-12)), sx0 - 30, H / 2, clipd=sd, w_shine=sx1 - sx0 + 60))
    x0, y0 = cells[2]; pmx, pmy = x0 + cw * .7, y0 + ch * .84
    its.insert(len(its) - 3, C._it('pm', S.cancel_lines(pmx - 22, pmx - 6, pmy + .5, 2.6, col=G1, w=.75, op=.85) + S.postmark_fine(pmx, pmy, 7.5, col=G1, rot=-14, top=S.CITY['en'], bottom='NAHIDA FES'), pmx, pmy))
    return its, (ax0, ay0, ax0 + aw, ay0 + ah), dict(svg=tsvg, box=tbox)          # 第三项给动效光栅化撕下来的那一枚

PERF_STEP, PERF_R = 2.1, .62          # 齿孔：孔距约 2.1、孔径约 1.24（孔径 / 孔距 ≈ 0.6，接近真邮票 13–14 度齿）

def shot_E3():
    """E 第三版（用户 10-23："登机牌到邮票页的转场像古早 PPT，不要；打孔不够规范；撕之前别让每枚弹一下；邮票页太横平竖直；撕邮票更灵动更大胆"）：
    整页做成桌上的一张纸，交给播放器的 SheetScene 用 CSS 3D 斜放、慢慢漂；这里只出各层的 SVG（引擎光栅化成 PNG）：
      desk  桌面（深绿图标平铺，全屏）
      sheet 版张（纸 + 标题 + 前三枚 + 版边），齿孔和第四枚的位置都挖空成真的洞（透出桌面）
      pm    注销邮戳 + 波浪线（单独一层，砸下来）
      tear  第四枚（沿齿孔撕下来的形状），图案区是缩小的 C（带跑马灯）"""
    bg = '#78ad0f'; tdefs, tfill = S.icon_tile(base=bg, ink='#82b61a')
    desk = tdefs + '<rect x="-30" y="-10" width="%s" height="%s" fill="%s"/>' % (f(L + 60), f(H + 20), tfill)
    sx0, sy0, sx1, sy1 = 5.0, 6.5, 95.0, H - 10.5
    paper = ('<rect x="%s" y="%s" width="%s" height="%s" rx="1.2" fill="#fbfdf0"/>' % (f(sx0), f(sy0), f(sx1 - sx0), f(sy1 - sy0))
             + '<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#cfe6a0" stroke-width=".4"/>' % (f(sx0 + 2), f(sy0 + 2), f(sx1 - sx0 - 4), f(sy1 - sy0 - 4)))
    t1, b1 = C.T('「旅叶知微」第四届纳西妲生日会', 4.2, G1, 900, .08, cx=L / 2, top=sy0 + 5.0)
    t2, b2 = C.T('纪念邮票 · COMMEMORATIVE STAMPS', 2.6, G2, 800, .22, cx=L / 2, top=b1[3] + 1.8)
    deco = '<path d="M%s,%s H%s M%s,%s H%s" stroke="#bcdc76" stroke-width=".45"/>' % (f(sx0 + 7), f((b2[1] + b2[3]) / 2), f(b2[0] - 2.5), f(b2[2] + 2.5), f((b2[1] + b2[3]) / 2), f(sx1 - 7))
    cw = 38.0; mg = cw * .07; aw = cw - 2 * mg; ah = aw * H / L; ch = ah + mg * 3.6
    gx0 = L / 2 - cw; gy0 = b2[3] + 4.0
    cells = [(gx0, gy0), (gx0 + cw, gy0), (gx0, gy0 + ch), (gx0 + cw, gy0 + ch)]
    st = []
    x0, y0 = cells[0]; scc, oxx, oyy = tt_place(cw * .8, x0 + cw / 2, y0 + ch * .5)
    a1 = C.png('K2_枝叶_左下起', x0 + cw * .24, y0 + ch * .76, cw * .5) + C.figure(C.place_img('tt', 'char', scc, oxx, oyy, (x0, y0, x0 + cw, y0 + ch)), outline=False)
    st.append(P3.stamp_cell(x0, y0, x0 + cw, y0 + ch, a1, '1027', '相遇', '(4-1)', art_bg='#e3f2bd'))
    x0, y0 = cells[1]; s_ = C.SRC['xl']; bx0, by0, bx1, by1 = s_['bbox']; sc2 = ch * .98 / (by1 - by0)
    ox2 = x0 + cw * .5 - (bx0 + bx1) / 2 * sc2; oy2 = y0 + ch * .1 - by0 * sc2
    a2 = '<circle cx="%s" cy="%s" r="%s" fill="#fbeea6"/>' % (f(x0 + cw * .72), f(y0 + ch * .22), f(cw * .2)) + C.figure(C.place_img('xl', 'char', sc2, ox2, oy2, (x0, y0, x0 + cw, y0 + ch)), outline=False)
    st.append(P3.stamp_cell(x0, y0, x0 + cw, y0 + ch, a2, '1027', '出发', '(4-2)', art_bg='#f3f6dc'))
    x0, y0 = cells[2]; ss = cw * .3
    a3 = '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#a8d63e" stroke-width=".7"/>' % (f(x0 + cw * .5), f(y0 + ch * .46), f(cw * .42))
    a3 += ''.join(C.big_text_c(t_, ss, x0 + cw * .5, y0 + ch * yy, cols=('#fbfdf0', '#eef7d6'), ring=G1, ring_w=.9, edge=None, shadow=False, ls=.02) for t_, yy in (('旅叶', .41), ('知微', .58)))
    a3 += C.T('第四届纳西妲生日会', cw * .066, '#f3fae0', 900, .08, cx=x0 + cw * .5, top=y0 + ch * .63)[0]
    st.append(P3.stamp_cell(x0, y0, x0 + cw, y0 + ch, a3, '1027', '', '(4-3)', art_bg='#8dc01e', face_ink='#fbfdf0'))
    ft = C.T('NAHIDA FES 2026 · (4-1)—(4-4)', 2.4, G2, 800, .2, left=sx0 + 5, cy=sy1 - 4.2)[0]
    marks = ''.join('<circle cx="%s" cy="%s" r="1.0" fill="%s"/>' % (f(sx1 - 6 - i * 3.0), f(sy1 - 4.2), c_) for i, c_ in enumerate(('#e8a5b0', YEL, G2, G1)))
    holes = P3.perf_holes(gx0, gy0, cw, ch, 2, 2, PERF_STEP)
    x4, y4 = cells[3]; mid = C.uid('sm')
    sheet = ('<mask id="%s"><rect x="%s" y="%s" width="%s" height="%s" rx="1.2" fill="#fff"/><rect x="%s" y="%s" width="%s" height="%s" fill="#000"/>%s</mask>'
             % (mid, f(sx0), f(sy0), f(sx1 - sx0), f(sy1 - sy0), f(x4), f(y4), f(cw), f(ch), P3.holes_svg(holes, PERF_R))
             + '<g mask="url(#%s)">%s</g>' % (mid, paper + t1 + t2 + deco + ''.join(st) + ft + marks))
    x0, y0 = cells[2]; pmx, pmy = x0 + cw * .7, y0 + ch * .84
    pm = S.cancel_lines(pmx - 22, pmx - 6, pmy + .5, 2.6, col=G1, w=.75, op=.85) + S.postmark_fine(pmx, pmy, 7.5, col=G1, rot=-14, top=S.CITY['en'], bottom='NAHIDA FES')
    ax0, ay0 = x4 + mg, y4 + mg
    mini = '<g transform="translate(%s %s) scale(%s)">%s</g>' % (f(ax0), f(ay0), f(aw / L), flat_svg(shot_C()) + R.hud_svg(F))
    t4 = P3.stamp_cell(x4, y4, x4 + cw, y4 + ch, mini, '', '', '1027摩拉 (4-4)', art_bg='#f7f9e6', inscr='须弥邮政')
    tm = C.uid('tm')
    tear = ('<mask id="%s"><rect x="%s" y="%s" width="%s" height="%s" fill="#fff"/>%s</mask>' % (tm, f(x4), f(y4), f(cw), f(ch), P3.holes_svg(holes, PERF_R))
            + '<g mask="url(#%s)">%s</g>' % (tm, t4))
    return dict(desk=desk, sheet=sheet, sheet_box=[sx0, sy0, sx1, sy1], pm=pm, pm_box=[pmx - 24, pmy - 9, pmx + 9, pmy + 9],
                tear=tear, tear_box=[x4, y4, x4 + cw, y4 + ch], art=[ax0, ay0, ax0 + aw, ay0 + ah])

def c_ring(): return "✦HAPPY BIRTHDAY✦旅叶知微✦2026.10.27✦" + S.city_tag()

def shot_C():
    """C 总构图（10-23 第二版，用户："最后一个页面还是太草率，两张插画被比较随意地叠在一起，需要思考怎么重排"）。
    把前面两镜的母题收在一起：左边是 A 的邮戳圆窗（抬头那张在窗里，头发冲出圆窗上沿、身子留在窗里），右边是 B 拉着行李箱的她（全身、前景），
    两者之间一条虚线航线 + 纸飞机串起来；标题压在最上面，徽章收在左下角。层次：标题 → 行李箱的她（主体）→ 圆窗（次）→ 徽章（点缀）"""
    its = []
    b = dict(C.BAND['light']); b['giant'] = None
    its.append(C._it('band', C.band_fill(b, C.rect_d(-30, -2, L + 30, H + 2), -30, L + 30, 0), L / 2, H / 2))
    # 对角线构图：行李箱的她（主体）在左、脸在右上方；A 的邮戳圆窗缩小放在右下，她伸出的手正好够到圆窗；两张脸一大一小、一高一低
    s_ = C.SRC['xl']; bx0, by0, bx1, by1 = s_['bbox']; hh = 100.0; sc2 = hh / (by1 - by0)
    ox2 = 40.0 - (bx0 + bx1) / 2 * sc2; oy2 = (H - 8.0 - hh * .985) - by0 * sc2
    if 'xl' in C.SEQ: its.append(C._it('person', C.seq_figure('xl', sc2, ox2, oy2), 40, 120))
    else: its.append(C._it('person', C.figure(C.place_img('xl', 'char', sc2, ox2, oy2, (-50, -RH, L + 50, H + 40))), 40, 120))
    cx, cy, Rw, rw = 73.5, 133.0, 17.5, 5.0; head = 18.0          # 环带加宽，环字 4 单位（最小字高规范）
    inside, ring, waves, (sc1, ox1, oy1) = S.postmark_window(cx, cy, Rw, rw, c_ring(), 4.0, fig=(head, cy + 1.0, -.1 * head), waves_side=1)
    its.append(C._it('backdrop', inside, cx, cy)); its.append(C._it('backdrop', ring, cx, cy))
    rr_ = Rw + .3          # 她收在圆窗里，只有头顶的发饰从圆窗上沿冒出来（环字整圈露着）；两段都顺时针画，非零规则下是并集
    clipd = ('M%s,%s A%s,%s 0 1 1 %s,%s A%s,%s 0 1 1 %s,%s Z ' % (f(cx - rr_), f(cy), f(rr_), f(rr_), f(cx + rr_), f(cy), f(rr_), f(rr_), f(cx - rr_), f(cy))
             + 'M%s,%s H%s V%s H%s Z' % (f(cx - Rw * .5), f(cy - Rw - rw - 16), f(cx + Rw * .45), f(cy - Rw * .7), f(cx - Rw * .5)))
    pt = tt_item('person', sc1, ox1, oy1, cx, cy - 4); pt['clipd'] = clipd; its.append(pt)
    its.append(C._it('stickers', C.png('K4_纸飞机航迹', 13, 84, 12, 0), 13, 84))          # 放到她头的左上方（右上是马尾）
    for role, svg_, ax, ay, ci in C.lockup_title_parts(50.0, 98.0, False):
        its.append(C._it(role, '<g transform="translate(0 -8)">%s</g>' % svg_, ax, ay - 8, ci))
    its.append(C._it('badge', P3.rosette_badge(89.5, 156.0, 7.4), 89.5, 156))
    its.append(C._it('ground', C.png_b('K1_草丛1', 6, H - 6.5, 15) + C.png_b('K1_草丛5', 58, H - 6, 12), 30, H - 6))
    its.append(C._it('stickers', C.png('K3_闪光', 63, 108, 3.4) + C.png('K3_四角星黄', 92, 112, 3.2), 75, 110))
    return its

def flat_svg(items):
    """静帧 / 第四枚里用：带 clipd 的部件直接裁好"""
    return ''.join(C.clip(e['clipd'], e['svg']) if e.get('clipd') else e['svg'] for e in items)

# ---------------------------------------------------------------------------------------------------------------
def render(items, name, short=820, hud=True):
    body = flat_svg([e for e in items if e['role'] != 'shade']) + (R.hud_svg(F) if hud else '')          # 遮光板只在动效里出现（静帧画最后打开的状态）
    out = os.path.join(OUT, '%s.png' % name); R.render_items(body, F, out, short); return out

def boards():
    C.SEQ.clear()
    A, _ = shot_A(); B, _ = shot_B(); D, _ = shot_D(); E = shot_E2()[0]; Cc = shot_C()
    ps = [render(A, 'A相遇'), render(B, 'B出发'), render(D, 'D登机牌'), render(E, 'E祝福'), render(Cc, 'C总构图')]
    ims = [Image.open(p_).convert('RGB') for p_ in ps]; w, h = ims[0].size; pad = 30; lab = 60
    fnt = ImageFont.truetype('<本地字体目录>/AlibabaPuHuiTi-3-85-Bold.ttf', 40)
    g = Image.new('RGB', (pad + (w + pad) * 5, h + lab + pad * 2), (246, 248, 240)); d = ImageDraw.Draw(g)
    for i, (im, nm) in enumerate(zip(ims, R.SHOT_NAMES)):
        x = pad + i * (w + pad); d.text((x, pad - 6), nm, fill=(95, 154, 11), font=fnt); g.paste(im, (x, pad + lab - 10))
    p = os.path.join(OUT, '9比16_五镜头.jpg'); g.save(p, quality=90); print(p, g.size); return p

def ov916():
    """给 ratios.build_scene / export 的手排镜头（30 秒版 A→B→D→E→C：E 是四方连，第四枚撕下来飘到满屏接 C）"""
    return dict(A=shot_A, B=shot_B, D=shot_D, E3=shot_E3, C=shot_C, flyby=(7.0, 2.5))

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '导出':          # python3 layout_916.py 导出 30 [短边px] [fps] → 合成 v3-p916h-30
        a_ = sys.argv[2:]; R.export('竖屏9比16', a_[0] if a_ else '30', int(a_[1]) if len(a_) > 1 else 600, int(a_[2]) if len(a_) > 2 else 30, ov=ov916(), tag='h')
    else: boards()
