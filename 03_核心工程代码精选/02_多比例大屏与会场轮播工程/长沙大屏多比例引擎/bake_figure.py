# -*- coding: utf-8 -*-
"""把旅行箱人物（动效素材/旅行箱 的 01–19 层）烘成 4 秒循环的透明序列帧，每帧已经带好贴纸边（平涂影子 + 深绿细边 + 奶白粗边，和 cs.figure 一样），
这样马尾、飘带甩出去的时候白边跟着走。用户 10-22：角色可以稍稍摇晃（整体摇在 Remotion 里做），进一步加大裙摆、马尾等的晃动幅度。
    python3 bake_figure.py xl <每单位多少 px> <输出文件夹>        例：python3 bake_figure.py xl 6 ../动效/public/_seq/xl_6
    python3 bake_figure.py tt 6 ../动效/public/_seq/tt_6           抬头（动效素材/抬头 的分层，旧版作废）
    python3 bake_figure.py tt2 6 ../动效/public/_seq/tt_6          抬头 GPT 全套拆分（8 秒循环，现行）
每单位 = 行高的 1/100；国金预览 600 px 高 → 6，国金原生 2400 → 24。"""
import os, sys, json, math
import numpy as np, cv2
from PIL import Image
ME = os.path.dirname(os.path.abspath(__file__)); WS = os.path.dirname(ME)
sys.path.insert(0, os.path.join(WS, '动效素材', '旅行箱', '脚本'))
import sway as SW

# 每个部件的幅度倍数（在分层包"已放大"的基础上再加；分层包说明：马尾、飘带再加 30% 也不露洞，刘海鬓发别再加）
GAIN = {'头发': 1.45, '飘带3': 1.35, '飘带2': 1.35, '飘带': 1.35, '衣服': 2.2, '挂坠': 1.3, '胳膊': 1.2, '叶子': 1.2, '行李箱': 1.0}
UNIT_H = 132.0          # 人物在画面里的高度（单位），和 cs.shot_hero_xl 一样；总构图里是 126，用同一套帧缩小放
BBOX = (1165, 0, 4955, 3309)
SHC, OUTL, HALO = (47, 98, 5), (106, 165, 10), (252, 255, 238)

def grow_mask(a, r_px):
    """alpha 外扩 r_px（距离场，边缘抗锯齿）"""
    if r_px <= 0: return a
    pad = int(math.ceil(r_px)) + 2
    a2 = np.pad(a, pad)
    d = cv2.distanceTransform((a2 < .5).astype(np.uint8), cv2.DIST_L2, 5)
    g = np.clip(r_px - d + .5, 0, 1)
    return np.maximum(g, a2)[pad:-pad, pad:-pad]

def bake(key, ppu, outdir, fps=30, part=(0, 1)):
    assert key == 'xl'
    sc = UNIT_H / (BBOX[3] - BBOX[1])          # 单位 / 原图 px
    s = sc * ppu                               # 输出 px / 原图 px
    m = 260                                    # 四周留出甩动和描边的余量（原图 px）
    box = [BBOX[0] - m, BBOX[1] - m, BBOX[2] + m, BBOX[3] + m // 3]
    names = [l['name'] for l in json.load(open(os.path.join(SW.PK, '动效分层.json')))['layers'] if l['z'] <= 19]
    rig = SW.Rig(box, s, 2.4, names=names)
    for p in rig.parts: p.gain = GAIN.get(p.sp['name'], 1.0)
    os.makedirs(outdir, exist_ok=True)
    n = int(4 * fps)
    r_ol, r_ha = 1.55 * ppu, 1.15 * ppu; sh_dx, sh_dy = int(round(1.3 * ppu)), int(round(1.5 * ppu))
    for i in range(part[0], n, part[1]):
        f = rig.frame(i / float(fps))                              # 预乘 RGBA
        a = f[..., 3]
        H, W = a.shape; out = np.zeros((H, W, 4), np.float32)
        def lay(col, al, op=1.0):
            al = al * op; out[..., :3] = out[..., :3] * (1 - al[..., None]) + np.array(col, np.float32)[None, None] / 255 * al[..., None]
            out[..., 3] = out[..., 3] * (1 - al) + al
        g_sh = grow_mask(a, r_ha); M = np.float32([[1, 0, sh_dx], [0, 1, sh_dy]])
        lay(SHC, cv2.warpAffine(g_sh, M, (W, H)), .2)
        lay(OUTL, grow_mask(a, r_ol)); lay(HALO, grow_mask(a, r_ha))
        rgb = f[..., :3]                                           # 预乘 over
        out[..., :3] = out[..., :3] * (1 - a[..., None]) + rgb; out[..., 3] = out[..., 3] * (1 - a) + a
        u8 = np.zeros((H, W, 4), np.uint8)
        al = np.maximum(out[..., 3:4], 1e-6)
        u8[..., :3] = np.clip(out[..., :3] / al * 255 + .5, 0, 255).astype(np.uint8); u8[..., 3] = np.clip(out[..., 3] * 255 + .5, 0, 255).astype(np.uint8)
        Image.fromarray(u8, 'RGBA').save(os.path.join(outdir, '%04d.png' % i), compress_level=3)
        if i % 30 == 0: print('帧', i, W, H, flush=True)
    json.dump(dict(key=key, ppu=ppu, unit_h=UNIT_H, box=box, scale=s, units_per_srcpx=sc, frames=n, fps=fps, gain=GAIN,
                   note='每帧 PNG 的左上角在原图坐标 (box[0], box[1])；PNG 像素 = 原图像素 × scale'), open(os.path.join(outdir, '位置.json'), 'w'), ensure_ascii=False, indent=1)
    print('烘焙完成', outdir)

# ---- 抬头（动效素材/抬头 的 35–50 层；子会话 taitou-anim-layers 做的分层，渲染算法照它的 脚本/anim.py，去掉镜头和视差、输出透明） ----
TT_PACK = os.path.join(WS, '动效素材', '抬头')
TT_GAIN = {'ponytail': 1.15, 'ribbon_right': 1.15, 'ribbon_left': 1.15}
TT_HEAD = 84.0          # 头宽（单位），和 cs.shot_hero_tt 一样；总构图里的半身和特写用同一套帧缩小放
TT_BBOX = (1014, 120, 6095, 4231)

def tt_frame(layers, s, view, t):
    W = int(round((view[2] - view[0]) * s)); H = int(round((view[3] - view[1]) * s))
    fr = np.zeros((H, W, 4), np.float32)
    for it in layers:
        L = it['L']; m = L['motion']; img = it['img']; h_, w_ = img.shape[:2]; ox, oy = it['ox'], it['oy']
        X0, Y0 = max(0, int(ox) - 90), max(0, int(oy) - 90); X1, Y1 = min(W, int(ox + w_) + 90), min(H, int(oy + h_) + 90)
        if X1 <= X0 or Y1 <= Y0: continue
        yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32); u = xx - ox; v = yy - oy
        if m['kind'] in ('bend', 'rotate'):
            px = (L['pivot'][0] - (L['x'] - 8)) * s; py = (L['pivot'][1] - (L['y'] - 8)) * s
            dx, dy = u - px, v - py; w = 2 * np.pi * (t / m['period'] + m.get('phase', 0)); g = TT_GAIN.get(L['id'], 1.0)
            if m['kind'] == 'bend':
                ch = np.array(L['chains'][0]); Ln = np.hypot(*(ch[-1] - ch[0])); nj = len(ch) - 1
                sd = np.clip(np.hypot(dx, dy) / (Ln * s), 0, 1.3)
                a = g * (m['tip_px'] / Ln) * sd ** 1.5 * np.sin(w - m.get('lag', 0) * nj * sd)
            else: a = g * np.radians(m['rigid_deg']) * np.sin(w)
            ca, sa = np.cos(-a), np.sin(-a); u = px + ca * dx - sa * dy; v = py + sa * dx + ca * dy
        src = cv2.remap(img, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        d = fr[Y0:Y1, X0:X1]; al = src[..., 3:4]; d *= 1 - al; d += src
    return fr

def bake_tt(ppu, outdir, fps=30, part=(0, 1)):
    from PIL import Image as _I
    doc = json.load(open(os.path.join(TT_PACK, '动效分层.json')))
    sc = TT_HEAD / 1560.0; s = sc * ppu; m_ = 380
    view = (TT_BBOX[0] - m_, TT_BBOX[1] - m_, TT_BBOX[2] + m_, TT_BBOX[3] + 60)
    layers = []
    for L in doc['layers']:
        if not (35 <= L['z'] <= 50): continue
        im = _I.open(os.path.join(TT_PACK, L['file'])).convert('RGBA')
        x0, y0 = L['x'] - 8, L['y'] - 8; c = _I.new('RGBA', (L['w'] + 16, L['h'] + 16), (0, 0, 0, 0)); c.paste(im, (8, 8))
        a = np.asarray(c).astype(np.float32) / 255.; pm = a.copy(); pm[..., :3] *= a[..., 3:]
        pm = cv2.resize(pm, (max(1, int(round(c.width * s))), max(1, int(round(c.height * s)))), interpolation=cv2.INTER_AREA)
        layers.append(dict(L=L, img=pm, ox=(x0 - view[0]) * s, oy=(y0 - view[1]) * s))
    os.makedirs(outdir, exist_ok=True)
    r_ol, r_ha = 1.55 * ppu, 1.15 * ppu; sh_dx, sh_dy = int(round(1.3 * ppu)), int(round(1.5 * ppu))
    n = int(4 * fps)
    for i in range(part[0], n, part[1]):
        f = tt_frame(layers, s, view, i / float(fps)); write_sticker_frame(f, r_ol, r_ha, sh_dx, sh_dy, os.path.join(outdir, '%04d.png' % i))
        if i % 30 == 0: print('帧', i, f.shape[1], f.shape[0], flush=True)
    json.dump(dict(key='tt', ppu=ppu, head=TT_HEAD, box=list(view), scale=s, units_per_srcpx=sc, frames=n, fps=fps, gain=TT_GAIN,
                   note='每帧 PNG 的左上角在 7680 原画布坐标 (box[0], box[1])'), open(os.path.join(outdir, '位置.json'), 'w'), ensure_ascii=False, indent=1)
    print('烘焙完成', outdir)

# ---- 抬头 GPT 全套拆分（动效素材/抬头/GPT全套拆分_20261022；用户 10-22："人物是整体重画的没问题哦，先用这个吧……现在就用GPT给的"）----
# 运动照它自带的 运动/motion-engine.js 确认版（轻柔重心 + 分层风感、幅度 1×、8 秒循环）移植：全身共用一个父级轻晃，
# 马尾 / 鬓发 / 四片披帛按世界坐标沿一条轴从根部往梢部渐进位移（引擎里是 40 条仿射带，这里用连续位移场，效果一样更顺），面部保护层最后盖上。
GPT_PACK = os.path.join(TT_PACK, 'GPT全套拆分_20261022')
GPT_OMEGA = 2 * math.pi / 4
GPT_BODY = dict(rotation=.28, x=4, bob=4)          # gentle
GPT_CLOTH = {1: (.54, .92), 2: (.64, .89), 3: (.48, .96), 4: (.58, .93)}

def _gpt_resp(t, s, fr, dmp, drive=GPT_OMEGA):
    wn = 2 * math.pi * fr; re = wn * wn - drive * drive; im = 2 * dmp * wn * drive
    gain = wn * wn / math.hypot(re, im); lag = math.atan2(im, re)
    return (1 - s) * gain * np.sin(drive * t - lag) + s * gain * gain * np.sin(drive * t - 2 * lag)

def _gpt_disp(lid, p, q, t, amp):
    """世界坐标沿轴位置 q（数组）→ 位移 (dx, dy)（原画布 px）"""
    s = np.clip((q - p['start']) / (p['end'] - p['start']), 0, 1); w = s * s * (3 - 2 * s)
    if lid <= 4:
        fr, dmp = GPT_CLOTH[lid]; fol = .55 * _gpt_resp(t, s, fr, dmp) + .70 * _gpt_resp(t, s, fr, dmp, GPT_OMEGA / 2)
    else: fol = _gpt_resp(t, s, p['frequency'], p['damping'])
    a = amp * w * fol
    return p['vector'][0] * a, p['vector'][1] * a

def tt2_frame(layers, prof, s, view, t, amp=1.0):
    W = int(round((view[2] - view[0]) * s)); H = int(round((view[3] - view[1]) * s))
    fr = np.zeros((H, W, 4), np.float32)
    wv = math.sin(GPT_OMEGA * t); ang = amp * GPT_BODY['rotation'] * wv * math.pi / 180
    tx, ty = amp * GPT_BODY['x'] * wv, amp * GPT_BODY['bob'] * wv; ca, sa = math.cos(ang), math.sin(ang); PX, PY = 3510, 2260
    for it in layers:
        img = it['img']; h_, w_ = img.shape[:2]; lx, ly = it['x'], it['y']; p = prof.get(it['id'])
        mg = 140 if p else 40
        X0, Y0 = max(0, int(((lx - mg) - view[0]) * s)), max(0, int(((ly - mg) - view[1]) * s))
        X1, Y1 = min(W, int(((lx + it['w'] + mg) - view[0]) * s) + 1), min(H, int(((ly + it['h'] + mg) - view[1]) * s) + 1)
        if X1 <= X0 or Y1 <= Y0: continue
        yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
        Xw = xx / s + view[0] - PX - tx; Yw = yy / s + view[1] - PY - ty          # 去掉父级：P = R(Q - c) + c + T  →  Q = R⁻¹(P - c - T) + c
        Qx = ca * Xw + sa * Yw + PX; Qy = -sa * Xw + ca * Yw + PY
        if p and amp:
            ax = p['axis'] == 'x'; lo, hi = (lx - mg, lx + it['w'] + mg) if ax else (ly - mg, ly + it['h'] + mg)
            qs = np.linspace(lo, hi, 600); dx, dy = _gpt_disp(it['id'], p, qs, t, amp)
            fw = qs + (dx if ax else dy)                                       # 正向：源位置 qs 挪到 fw（单调）
            if ax:
                Sx = np.interp(Qx, fw, qs); Sy = Qy - np.interp(Sx, qs, dy)
            else:
                Sy = np.interp(Qy, fw, qs); Sx = Qx - np.interp(Sy, qs, dx)
        else: Sx, Sy = Qx, Qy
        u = ((Sx - lx) * s).astype(np.float32); v = ((Sy - ly) * s).astype(np.float32)
        src = cv2.remap(img, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        d = fr[Y0:Y1, X0:X1]; al = src[..., 3:4]; d *= 1 - al; d += src
    return fr

def bake_tt2(ppu, outdir, fps=30, part=(0, 1), amp=1.0):
    from PIL import Image as _I
    doc = json.load(open(os.path.join(GPT_PACK, 'layers.json'))); rig = doc['motionRig']
    prof = {int(k): v for k, v in rig['profiles'].items()}
    sc = TT_HEAD / 1560.0; s = sc * ppu; m_ = 380
    view = (TT_BBOX[0] - m_, TT_BBOX[1] - m_, TT_BBOX[2] + m_, TT_BBOX[3] + 60)
    def load(path, x, y):
        im = _I.open(path).convert('RGBA'); a = np.asarray(im).astype(np.float32) / 255.; pm = a.copy(); pm[..., :3] *= a[..., 3:]
        # 先按整数原点对齐再缩小：输出像素 (X) ↔ 原画布 X/s + view0；层内像素 u ↔ (Sx - x)·s
        return cv2.resize(pm, (max(1, int(round(im.width * s))), max(1, int(round(im.height * s)))), interpolation=cv2.INTER_AREA), im.width, im.height
    layers = []
    for L in sorted(doc['layers'], key=lambda l: l['z']):
        img, w_, h_ = load(os.path.join(GPT_PACK, L['alignedFile']), L['x'], L['y'])
        layers.append(dict(id=int(L['name'].split('_')[0]), img=img, x=L['x'], y=L['y'], w=w_, h=h_))
        if L.get('protectedFaceFile'): face = (L['protectedFaceFile'], L['protectedFaceTransform'])
    img, w_, h_ = load(os.path.join(GPT_PACK, face[0]), face[1][4], face[1][5])
    layers.append(dict(id=0, img=img, x=face[1][4], y=face[1][5], w=w_, h=h_))          # 面部保护层：跟头一起，只随父级
    os.makedirs(outdir, exist_ok=True)
    r_ol, r_ha = 1.55 * ppu, 1.15 * ppu; sh_dx, sh_dy = int(round(1.3 * ppu)), int(round(1.5 * ppu))
    per = rig['period']; n = int(per * fps)
    for i in range(part[0], n, part[1]):
        f = tt2_frame(layers, prof, s, view, i / float(fps), amp); write_sticker_frame(f, r_ol, r_ha, sh_dx, sh_dy, os.path.join(outdir, '%04d.png' % i))
        if i % 30 == 0: print('帧', i, f.shape[1], f.shape[0], flush=True)
    if part[0] == 0:
        json.dump(dict(key='tt', ppu=ppu, head=TT_HEAD, box=list(view), scale=s, units_per_srcpx=sc, frames=n, fps=fps, period=per, amp=amp, source='GPT全套拆分_20261022（人物重画，用户 10-22 同意先用）',
                       note='每帧 PNG 的左上角在 7680 原画布坐标 (box[0], box[1])'), open(os.path.join(outdir, '位置.json'), 'w'), ensure_ascii=False, indent=1)
    print('烘焙完成', outdir)

def write_sticker_frame(f, r_ol, r_ha, sh_dx, sh_dy, path):
    a = f[..., 3]; H, W = a.shape; out = np.zeros((H, W, 4), np.float32)
    def lay(col, al, op=1.0):
        al = al * op; out[..., :3] = out[..., :3] * (1 - al[..., None]) + np.array(col, np.float32)[None, None] / 255 * al[..., None]
        out[..., 3] = out[..., 3] * (1 - al) + al
    g_sh = grow_mask(a, r_ha); M = np.float32([[1, 0, sh_dx], [0, 1, sh_dy]])
    lay(SHC, cv2.warpAffine(g_sh, M, (W, H)), .2); lay(OUTL, grow_mask(a, r_ol)); lay(HALO, grow_mask(a, r_ha))
    out[..., :3] = out[..., :3] * (1 - a[..., None]) + f[..., :3]; out[..., 3] = out[..., 3] * (1 - a) + a
    u8 = np.zeros((H, W, 4), np.uint8); al = np.maximum(out[..., 3:4], 1e-6)
    u8[..., :3] = np.clip(out[..., :3] / al * 255 + .5, 0, 255).astype(np.uint8); u8[..., 3] = np.clip(out[..., 3] * 255 + .5, 0, 255).astype(np.uint8)
    Image.fromarray(u8, 'RGBA').save(path, compress_level=3)

if __name__ == '__main__':
    # 可选：--fps 60（4 秒循环 240 帧，给 60fps 成片）、--part i/n（n 路并行，这一路烘第 i, i+n, … 帧）
    a = sys.argv[1:]; fps = 30; part = (0, 1)
    if '--fps' in a: fps = int(a[a.index('--fps') + 1])
    if '--part' in a: i_, n_ = a[a.index('--part') + 1].split('/'); part = (int(i_), int(n_))
    if a[0] == 'tt2': bake_tt2(float(a[1]), a[2], fps, part)
    elif a[0] == 'tt': bake_tt(float(a[1]), a[2], fps, part)
    else: bake(a[0], float(a[1]), a[2], fps, part)
