# -*- coding: utf-8 -*-
"""长沙公交地铁电视 1920×1080 和云玺潮汇三联屏（左下 7392×1632、右 3648×2304、中上 2240×2120）的手排版
（10-23 用户：今天下午 1 点前交；动效视频、15 秒、60fps、原生分辨率）。A/B/C 用手排坐标，时间轴、纸面开场、文字涟漪、转场照 ratios.build_scene。
    python3 layout_screens.py 静帧 [屏名…]          出 A/B/C 静帧 → 输出/分比例/<屏名>/
    python3 layout_screens.py 导出 <屏名> [短边px] [fps]   写 public/v3_<slug>h_15 + manifest（合成 id v3-<slug>h-15）
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cs as C
import shots_v2 as S
import ratios as R
import parts_v3 as P3
from cs import f, RH, G1, G2, CREAM, HALO, YEL

def tt_place(head, cx_vis, cy_vis):
    """抬头那张：「脸到胸口」的视觉重心（两眼中点往下 0.3 头宽、往右 0.1 头宽）落在 (cx_vis, cy_vis)"""
    s = C.SRC['tt']; sc = head / s['head']; ex, ey = s['eye']
    return sc, cx_vis - .1 * head - ex * sc, cy_vis - .3 * head - ey * sc

def tt_item(role, sc, ox, oy, ax, ay, Lw, Hs):
    if 'tt' in C.SEQ: return C._it(role, C.seq_figure('tt', sc, ox, oy), ax, ay)
    return C._it(role, C.figure(C.place_img('tt', 'char', sc, ox, oy, (-200, -RH - 60, Lw + 200, Hs + 60))), ax, ay)

def meet_hand(Fr, cfg):
    """A 相遇手排：圆窗（她的视觉重心对准圆心）、明信片（新版）、信封、邮票画在最上面不被挡、精致邮戳、纸飞机"""
    Lw, Hs = Fr['L'], Fr['Hs']; cx, cy, Rw, rw, head = cfg['cx'], cfg['cy'], cfg['R'], cfg['rw'], cfg['head']; Ro = Rw + rw
    its = R._tile_glow(Lw, Hs, cx, cy - Rw * .4, Rw)
    sc, ox, oy = tt_place(head, cx, cy)
    inside, ring, waves, _ = S.postmark_window(cx, cy, Rw, rw, S.ring_text(), cfg['ts'], fig=(head, cy - .3 * head, -.1 * head), waves_side=1)
    pcx, pcy, pw, pr = cfg['card']
    if cfg.get('env'): ex_, ey_, ew_, er_ = cfg['env']; its.append(C._it('envelope', S.envelope_back(ex_, ey_, ew_, er_), ex_, ey_))
    px_, py_, ps_, pr_ = cfg['plane']
    its.append(C._it('trail', C.dashed_path('M%s,%s Q%s,%s %s,%s' % (f(cx + Rw * .55), f(cy - Rw * .72), f((cx + px_) / 2 + 6), f(min(py_, cy - Ro) + 4), f(px_ - 5), f(py_ + 2)), '#d6ec9c', .6, (1.8, 1.4), .9), (cx + px_) / 2, py_ + 8))
    its.append(C._it('window', inside, cx, cy)); its.append(C._it('ring', ring, cx, cy))
    its.append(tt_item('hero', sc, ox, oy, cx, cy - head * .3, Lw, Hs))
    its.append(C._it('card', S.postcard_v2(pcx, pcy, pw, pr, v3=True), pcx, pcy))
    its.append(C._it('stickers', C.png('K3_点点爱心', pcx - pw * .46, pcy + pw * .3, pw * .085, -10) + C.png('K3_四角星黄', pcx + pw * .47, pcy - pw * .33, pw * .06), pcx, pcy))
    for ci, (kind, x, y, w, rot) in enumerate(cfg['stamps']):
        h = w * (1.22 if kind == 'luggage' else 1.2)
        inner = dict(luggage=S.stamp_inner_luggage, city=S.stamp_inner_city, seal=S.stamp_inner_seal)[kind](x, y, w, h)
        its.append(C._it('stamps', S.stamp_piece(x, y, w, h, inner, rot, S.CITY['cn'] if kind == 'city' else None), x, y, ci))
    kind, x, y, w, rot = cfg['stamps'][0]; h = w * 1.22; pr2 = w * .44
    its.append(C._it('stamp_pm', '<circle cx="%s" cy="%s" r="%s" fill="#fbfdf0" opacity=".25"/>' % (f(x + w * .48), f(y + h * .42), f(pr2 * .86))
                     + S.postmark_fine(x + w * .48, y + h * .42, pr2, col='#fbfdf0', rot=-16, paper='#8dc01e'), x + w * .48, y + h * .42))
    its.append(C._it('plane', C.paper_plane(px_, py_, ps_, pr_), px_, py_))
    return its, dict(cx=cx, cy=cy, R=Rw, rw=rw)

def c_square(Fr, title=(33.0, 60.0), fig=(85.0, 90.0), sun=(79.0, 46.0, 25.0), badge=(15.5, 77.0, 8.0)):
    """中上（近方形）C 总构图手排：标题在左、旅行箱在右（太阳圆在她身后），左下一枚花边徽章；不硬塞两个人。
    参数默认是中上验收过的那套；横 4:3 只挪位置、字号不变（用户 10-23：已经验收的大小尽量参考）"""
    Lw, Hs = Fr['L'], Fr['Hs']; its = []
    b = dict(C.BAND['light']); b['giant'] = None
    its.append(C._it('band', C.band_fill(b, C.rect_d(-30, -2, Lw + 30, Hs + 2), -30, Lw + 30, 0), Lw / 2, Hs / 2))
    scx, scy, sr = sun
    sun = ('<circle cx="%s" cy="%s" r="%s" fill="#f8f4d6"/>' % (f(scx), f(scy), f(sr))
           + C.clip(C.circle_d(scx, scy, sr), '<g fill="#efe6b4">%s</g>' % C.CC.halftone(scx - sr, scy, scx + sr, scy + sr, 2.2, .85, lambda x, y: max(0, (y - scy) / sr) ** 1.2, '#f4e6a2'))
           + '<circle cx="%s" cy="%s" r="%s" fill="none" stroke="#efe0a0" stroke-width=".8"/>' % (f(scx), f(scy), f(sr + 2.2)))
    its.append(C._it('backdrop', sun, scx, scy))
    s_ = C.SRC['xl']; bx0, by0, bx1, by1 = s_['bbox']; fx, hh = fig; sc2 = hh / (by1 - by0)          # 10-23：往右、稍小，行李箱别压到标题丝带
    ox2 = fx - (bx0 + bx1) / 2 * sc2; oy2 = 6.0 - by0 * sc2
    if 'xl' in C.SEQ: its.append(C._it('person', C.seq_figure('xl', sc2, ox2, oy2), fx - 5, 50))
    else: its.append(C._it('person', C.figure(C.place_img('xl', 'char', sc2, ox2, oy2, (-50, -RH, Lw + 50, Hs + 40))), fx - 5, 50))
    for role, svg_, ax, ay, ci in C.lockup_title_parts(*title, False):          # 标题缩小、上移，左右各留 ≥5，「乐」不贴她的手臂
        its.append(C._it(role, '<g transform="translate(0 -8)">%s</g>' % svg_, ax, ay - 8, ci))
    its.append(C._it('date', P3.rosette_badge(*badge), badge[0], badge[1]))
    its.append(C._it('ground', C.png_b('K1_草丛1', 6, Hs - 5.6, 15) + C.png_b('K1_草丛5', Lw - 5, Hs - 5, 13), Lw / 2, Hs - 6))
    its.append(C._it('stickers', C.png('K4_纸飞机航迹', 12, 9, 12, 0) + C.png('K3_闪光', title[0] + 29, 15, 3.6), 30, 12))
    its.append(C._it('bank', C.rail_bottom(Lw, clouds=True), Lw / 2, 95))          # 地面云带（和长卷引擎的 C 一样）
    return its

def c_portrait(Fr, title_w=84.0, fig=(38.0, 78.0), win=(73.0, 104.0, 15.5, 4.5, 16.0), badge=(89.0, 124.0, 6.6), title_dy=0.0):
    """竖 3:4 的 C：照 9:16 验收过的对角线构图（标题在上 → 行李箱的她在左下、脸朝右上 → A 的邮戳圆窗缩小放右下、她伸出的手够到圆窗 → 徽章收在右下角），
    整体压矮；标题、环字字号按 9:16 的单位（画面宽 = 100）"""
    import layout_916 as L9
    Lw, Hs = Fr['L'], Fr['Hs']; its = []
    b = dict(C.BAND['light']); b['giant'] = None
    its.append(C._it('band', C.band_fill(b, C.rect_d(-30, -2, Lw + 30, Hs + 2), -30, Lw + 30, 0), Lw / 2, Hs / 2))
    s_ = C.SRC['xl']; bx0, by0, bx1, by1 = s_['bbox']; fx, hh = fig; sc2 = hh / (by1 - by0)
    ox2 = fx - (bx0 + bx1) / 2 * sc2; oy2 = (Hs - 7.0 - hh * .985) - by0 * sc2
    if 'xl' in C.SEQ: its.append(C._it('person', C.seq_figure('xl', sc2, ox2, oy2), fx, Hs - hh * .45))
    else: its.append(C._it('person', C.figure(C.place_img('xl', 'char', sc2, ox2, oy2, (-50, -RH, Lw + 50, Hs + 40))), fx, Hs - hh * .45))
    cx, cy, Rw, rw, head = win
    # 10-24 用户：小圆窗的环字挤、压在环带细线上 →「增大一下外圈就可以，其他尽量不动」：窗口不变，环带加宽到 6.5（调用处的 win），字还是整圈朝外
    inside, ring, waves, (sc1, ox1, oy1) = S.postmark_window(cx, cy, Rw, rw, L9.c_ring(), 4.0, fig=(head, cy + 1.0, -.1 * head), waves_side=1, punct=True)
    its.append(C._it('backdrop', inside, cx, cy)); its.append(C._it('backdrop', ring, cx, cy))
    rr_ = Rw + .3
    clipd = ('M%s,%s A%s,%s 0 1 1 %s,%s A%s,%s 0 1 1 %s,%s Z ' % (f(cx - rr_), f(cy), f(rr_), f(rr_), f(cx + rr_), f(cy), f(rr_), f(rr_), f(cx - rr_), f(cy))
             + 'M%s,%s H%s V%s H%s Z' % (f(cx - Rw * .5), f(cy - Rw - rw - 16), f(cx + Rw * .45), f(cy - Rw * .7), f(cx - Rw * .5)))
    pt = tt_item('person', sc1, ox1, oy1, cx, cy - 4, Lw, Hs); pt['clipd'] = clipd; its.append(pt)
    for role, svg_, ax, ay, ci in C.lockup_title_parts(Lw / 2, title_w, False):
        its.append(C._it(role, '<g transform="translate(0 %s)">%s</g>' % (f(title_dy - 8), svg_), ax, ay - 8 + title_dy, ci))
    its.append(C._it('badge', P3.rosette_badge(*badge), badge[0], badge[1]))
    its.append(C._it('ground', C.png_b('K1_草丛1', 6, Hs - 6.5, 15) + C.png_b('K1_草丛5', 58, Hs - 6, 12), 30, Hs - 6))
    its.append(C._it('stickers', C.png('K3_闪光', cx - 12, cy - 22, 3.4) + C.png('K3_四角星黄', Lw - 8, cy - 18, 3.2), cx, cy - 20))
    return its

# ---------------------------------------------------------------------------------------------------------------
CITY_OF = {'曲江银泰竖': '西安', '曲江银泰横': '西安', '南京新街口': '南京', '金华竖': '金华', '金华横': '金华',
           '寿县横屏': '淮南', '寿县大屏': '淮南', '寿县侧屏': '淮南', '沈阳3840': '沈阳', '沈阳4000': '沈阳', '信阳新玛特': '信阳', '哈尔滨红博': '哈尔滨'}          # 六城解锁大屏：屏名 → 城市（不在表里的是长沙）
BASE_OF = {'南京新街口': '地铁', '曲江银泰竖': '竖3比4', '曲江银泰横': '横4比3', '金华竖': '竖3比4', '金华横': '横4比3',
           '寿县横屏': '国金', '寿县大屏': '横4比3', '寿县侧屏': '竖窄', '沈阳3840': '国金', '沈阳4000': '横4比3', '信阳新玛特': '地铁', '哈尔滨红博': '地铁'}          # 屏名 → 用哪套手排：同比例只排一次、导出时换分辨率（用户 10-23）

def screen(name):
    """返回 (frame, ov)：每块屏的手排坐标都在这里"""
    S.set_city(CITY_OF.get(name, '长沙'))
    title, W, H = R.RATIOS[name]; Fr = R.frame(W, H); Lw, Hs = Fr['L'], Fr['Hs']; ov = {}
    name = BASE_OF.get(name, name)
    if name == '地铁':          # 16:9，L ≈ 177.8
        cfg = dict(cx=111.0, cy=58.0, R=47.0, rw=8.0, ts=4.4, head=42.0, card=(42.0, 57.0, 74.0, -4), env=(30.0, 71.0, 64.0, 9),
                   stamps=[('luggage', 14.0, 15.0, 15.0, -8), ('city', 29.0, 11.5, 11.5, 7)], plane=(Lw - 10, 9.0, 8.0, -24))
        ov['A'] = lambda: meet_hand(Fr, cfg)
        def B():
            P = R.depart_layout(Fr); x0, x1, ym, two, cap = P['slogan']; P['slogan'] = (x0, x1, 45.0, two, cap)          # 用户 10-23：标语向下移动一些
            return R.depart_custom(Fr, P)
        ov['B'] = B
    elif name == '云玺右':      # 3648×2304，L ≈ 158.3
        cfg = dict(cx=99.0, cy=58.0, R=47.0, rw=8.0, ts=4.4, head=42.0, card=(33.0, 58.0, 60.0, -4), env=(26.0, 72.0, 52.0, 9),
                   stamps=[('luggage', 12.5, 14.0, 13.5, -8)], plane=(Lw - 9, 8.0, 7.5, -24))
        ov['A'] = lambda: meet_hand(Fr, cfg)
        def B():
            P = R.depart_layout(Fr); x0, x1, ym, two, cap = P['slogan']; P['slogan'] = (Lw * .54, x1, 45.0, two, cap)          # 她的手别挡住英文开头；和地铁一样标语下移
            return R.depart_custom(Fr, P)
        ov['B'] = B
    elif name == '云玺中上':    # 2240×2120，L ≈ 105.7
        # 10-23 用户："方形的明信片还没修好" → 明信片贴着左边、压到底部跑马灯：缩到 46 宽、四周留 ≥5；圆窗收一点、整体上移，她和圆都不被明信片挡太多
        cfg = dict(cx=61.0, cy=46.0, R=35.0, rw=6.0, ts=3.6, head=31.0, card=(30.0, 70.0, 46.0, -5), env=None,          # 信封从明信片左边露出一条白边像双层边，方形版不放
                   stamps=[('luggage', 11.5, 12.5, 12.5, -8)], plane=(Lw - 8, 7.0, 6.5, -24))
        ov['A'] = lambda: meet_hand(Fr, cfg)
        def B():          # 用户 10-23：视觉重心（脸到胸口）往左下移到她左臂和裙摆那里（≈(31, 47)）；右边太挤 →
            # 右栏从上到下只放三样：标语（x ≥ 61，英文不碰她伸出的手）→ 路牌 → 缩小的地标；太阳缩成右上角露出的四分之一；去掉云、纸飞机、热气球
            P = R.depart_layout(Fr); P['hero'] = (21.5, 94.0); P['hero_top'] = 12.4
            P['slogan'] = (61.0, Lw - 5, 35.0, True, 10.0); P['sign'] = (80.0, 67.5, 11.0)          # 英文放到马尾发梢下面、她伸出的手右边
            P['sun'] = (Lw - 3.0, 4.0, 9.0, False, 0); P['clouds'] = []; P['plane'] = None; P['balloon'] = None; P['lmk_scale'] = .8
            return R.depart_custom(Fr, P)
        ov['B'] = B
        ov['C'] = lambda: c_square(Fr)
    elif name in ('国金', '国美'):          # W 档：第二版分镜定稿版（v6），明信片换新版（按 124 宽排、窄了整体缩放），B 接长沙定制地标
        ov['A'] = lambda: (S.shot_meet(Lw, .56, pc_v3=True), dict(cx=Lw * .56, cy=72.0, R=60.0, rw=10.0))
        ov['B'] = lambda: (S.shot_depart(Lw), (Lw - 34, 31.0, 15.5))
    elif name == '横4比3':      # 1333×1000、4000×3000（L ≈ 133.3）：在中上（105.7）和云玺右（158.3）两套验收过的手排之间按宽度取位置，字号沿用验收过的
        cfg = dict(cx=Lw - 52.0, cy=52.0, R=41.5, rw=7.0, ts=4.0, head=37.0, card=(31.0, 66.0, 52.0, -4), env=(25.0, 79.0, 44.0, 9),
                   stamps=[('luggage', 12.5, 14.0, 13.5, -8), ('city', 27.5, 10.5, 10.5, 7)], plane=(Lw - 9, 8.0, 7.0, -24))
        ov['A'] = lambda: meet_hand(Fr, cfg)
        def B():          # 标语拆两行、字号 = 中上验收过的 10（单行放不下，字会缩到 6.4）
            P = R.depart_layout(Fr); P['slogan'] = (Lw * .56, Lw - 5, 37.0, True, 10.0); P['sign'] = (Lw - 27, 77.0, 13.0)
            return R.depart_custom(Fr, P)
        ov['B'] = B
        ov['C'] = lambda: c_square(Fr, title=(42.0, 70.0), fig=(Lw - 22.0, 90.0), sun=(Lw - 28.0, 46.0, 25.0), badge=(16.0, 80.0, 8.0))          # 10-24 用户：徽章飘带被云带挡一截不算问题、不用改（只有西安横屏那条的 C 段是按 (13, 74) 渲的，没交付过、保留）
    elif name == '竖3比4':      # 1000×1333、1080×1440（宽 100、高 133.3）：照 9:16 的手排（同一单位）压矮
        cfg = dict(cx=51.0, cy=50.0, R=40.0, rw=7.0, ts=4.0, head=35.0, card=(47.0, 104.0, 78.0, -4), env=(31.5, 86.0, 64.0, -9),          # 明信片放宽到盖住她的靴子
                   stamps=[('luggage', 12.5, 13.5, 13.5, -8)], plane=(88.0, 9.0, 6.5, -24))
        ov['A'] = lambda: meet_hand(Fr, cfg)
        def B():          # 照 9:16 验收过的：标语在上（两行，字号 11.5，介于中上 10 和 9:16 的 15 之间）→ 她在下面放大、脚踩底边 → 路牌和地标在右下
            P = R.depart_layout(Fr); hh = 98.0; P['hero'] = (44.0, hh); P['hero_top'] = Hs - hh * .9 + 7          # 头顶发饰别碰到英文；脚被底边裁掉一点
            P['slogan'] = (8.0, 92.0, 28.0, True, 11.5); P['clouds'] = [('J2b_云朵', 86.0, 62.0, 13)]; P['balloon'] = (13.0, 58.0, 9.0)
            return R.depart_custom(Fr, P)
        ov['B'] = B
        ov['C'] = lambda: c_portrait(Fr, title_w=78.0, fig=(36.0, 74.0), win=(77.0, 105.0, 15.5, 6.5, 16.0), badge=(90.0, 75.0, 6.6))          # 10-24 徽章上移：原来飘带和闪光压住环字「HAPPY」；环带加宽后圆窗上移 3，别压进底部字带
    elif name == '竖窄':        # 寿县舞台侧屏 769×1792（宽 100、高 233）：照 9:16 的手排（同一单位、同字号），多出来的高度放内容不留空
        cfg = dict(cx=50.0, cy=66.0, R=47.0, rw=7.5, ts=4.0, head=40.5, card=(49.0, 146.0, 90.0, -4), env=(31.0, 124.5, 75.6, -9),
                   stamps=[('luggage', 27.0, 200.0, 21.0, -7), ('city', 56.0, 204.0, 17.0, 6), ('seal', 80.0, 196.0, 11.0, 10)], plane=(88.0, 10.0, 7.0, -24))
        ov['A'] = lambda: meet_hand(Fr, cfg)          # 圆窗、明信片和 9:16 一样大；底下一排邮票（旅行箱的她 / 城市 / 四叶印）+ 精致邮戳
        def B():          # 9:16 的公式按高度换算：标语在上、她在中下放大、路牌和地标在底
            P = R.depart_layout(Fr); hh = Hs * .64; P['hero'] = (48.0, hh); P['hero_top'] = Hs - hh * .9 - 11
            x0, x1, ym, two, cap = P['slogan']; P['slogan'] = (x0, x1, Hs * .19, two, cap)
            return R.depart_custom(Fr, P)
        ov['B'] = B
        import layout_916 as L9
        ov['D'] = lambda: L9.shot_D(H=Hs, win=(50.0, 26.0, 66.0, 92.0), pass_y=184.0)          # 登机牌用 9:16 的手排拉高（通用版底下空四分之一）
        ov['C'] = lambda: c_portrait(Fr, title_w=96.0, fig=(40.0, 112.0), win=(74.0, 186.0, 17.5, 6.5, 18.0), badge=(88.0, 150.0, 7.4), title_dy=26.0)          # 标题往下放，和她之间别空一大块
    elif name == '云玺左下':    # 7392×1632，L ≈ 452.9（U 档：国金那套宽屏版式，明信片换新版）
        ov['A'] = lambda: (S.shot_meet(Lw, .5, pc_v3=True), dict(cx=Lw * .5, cy=72.0, R=60.0, rw=10.0))
        ov['B'] = lambda: R.depart_custom(Fr, R.depart_layout(Fr))
    return Fr, ov

def c_svg(Fr, ov):
    """C 总构图的 SVG（屏幕坐标）：手排的直接用（带 clipd 的就地裁好），自动排的按长卷引擎缩放进屏幕"""
    if 'C' in ov: return ''.join(C.clip(e['clipd'], e['svg']) if e.get('clipd') else e['svg'] for e in ov['C']())
    Cm, rows, rr, n, sC = R.main_r(Fr); return '<g transform="scale(%s)">%s</g>' % (f(sC), ''.join(e['svg'] for e in Cm))

def with_e3(Fr, ov):
    """30 秒版：E 邮票页（layout_e3 按比例自动排），D 用 ratios 的通用登机牌，D→E 是扒纸转场"""
    import layout_e3 as LE
    ov = dict(ov); ov['E3'] = lambda: LE.shot_E3(Fr, lambda: c_svg(Fr, ov)); return ov

def stills(names, short=700):
    for nm in names:
        Fr, ov = screen(nm); C.SEQ.clear(); od = os.path.join(C.WS, '输出', '分比例', nm); os.makedirs(od, exist_ok=True); outs = []
        A, _ = ov['A']() if 'A' in ov else R.shot_meet_r(Fr); B, _ = ov['B']() if 'B' in ov else R.shot_depart_r(Fr)
        outs.append(R.render_items(''.join(e['svg'] for e in A) + R.hud_svg(Fr), Fr, os.path.join(od, 'A相遇.png'), short))
        outs.append(R.render_items(''.join(e['svg'] for e in B) + R.hud_svg(Fr), Fr, os.path.join(od, 'B出发.png'), short))
        if 'C' in ov: body = ''.join(e['svg'] for e in ov['C']())
        else:
            Cm, rows, rr, n, sC = R.main_r(Fr); body = '<g transform="scale(%s)">%s</g>' % (f(sC), ''.join(e['svg'] for e in Cm))
        outs.append(R.render_items(body, Fr, os.path.join(od, 'C总构图.png'), short))
        print(nm, outs, flush=True)

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else '静帧'
    if cmd == '静帧': stills(sys.argv[2:] or ['地铁', '云玺右', '云玺中上', '云玺左下', '国美', '国金'])
    elif cmd == '导出':
        a_ = sys.argv[2:]; nm = a_[0]; Fr, ov = screen(nm)
        ver = a_[3] if len(a_) > 3 else '15'
        R.export(nm, ver, int(a_[1]) if len(a_) > 1 else 600, int(a_[2]) if len(a_) > 2 else 30, ov=with_e3(Fr, ov) if ver == '30' else ov, tag='h')
