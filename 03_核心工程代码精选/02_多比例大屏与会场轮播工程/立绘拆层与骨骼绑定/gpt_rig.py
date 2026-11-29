# GPT 全套拆分的动作引擎（运动/motion-engine.js）移植到 Python：同一套动作渲任意一组同名分层，方便对比。
# 身体 / 头 / 锁定层共用一个父级轻晃；1–4 披帛、5 马尾、14/15 鬓发沿一个轴做根部固定的条带变形（这里用逐像素反向映射，等价于 JS 的 40 条带）。
# python3 gpt_rig.py 对比   → 优化实验_原画回贴/对比_GPT原版_vs_原画回贴_8秒.mp4
# python3 gpt_rig.py 质检   → 优化实验_原画回贴/品红底_*.jpg
import json, sys, math, subprocess, shutil
import numpy as np, cv2
from PIL import Image
from common import *

G = os.path.join(PACK, 'GPT全套拆分_20261022'); HY = os.path.join(PACK, '优化实验_原画回贴')
OMEGA = 2 * math.pi / 4
PROFILES = {1: dict(axis='x', start=2700, end=1750, vector=(3, 18), f=.70, d=.86), 2: dict(axis='x', start=4200, end=5550, vector=(3, 22), f=.70, d=.86),
            3: dict(axis='x', start=2850, end=1550, vector=(4, 26), f=.70, d=.86), 4: dict(axis='x', start=4420, end=5600, vector=(4, 24), f=.70, d=.86),
            5: dict(axis='x', start=4010, end=5060, vector=(7, 58), f=.90, d=.80), 14: dict(axis='y', start=1900, end=2350, vector=(32, 7), f=.90, d=.80),
            15: dict(axis='y', start=1550, end=1990, vector=(16, 3), f=.90, d=.80)}
CLOTH = {1: (.54, .92), 2: (.64, .89), 3: (.48, .96), 4: (.58, .93)}
BODY = dict(rotation=.28, x=4, bob=4)                    # 确认版「轻柔重心」
PC = (3510, 2260)

def response(t, s, f, d, w=OMEGA):
    wn = 2 * math.pi * f; re = wn * wn - w * w; im = 2 * d * wn * w; gain = wn * wn / math.hypot(re, im); lag = math.atan2(im, re)
    return (1 - s) * gain * np.sin(w * t - lag) + s * gain * gain * np.sin(w * t - 2 * lag)

def follower(i, t, s, p):
    if i > 4: return response(t, s, p['f'], p['d'])
    f, d = CLOTH[i]; return .55 * response(t, s, f, d) + .70 * response(t, s, f, d, OMEGA / 2)

def offset(i, c, t, amp):
    """层 i 在轴坐标 c（画布）处的偏移 (dx, dy)"""
    p = PROFILES[i]; s = np.clip((c - p['start']) / (p['end'] - p['start']), 0, 1); w = s * s * (3 - 2 * s)
    a = amp * w * follower(i, t, s, p); return p['vector'][0] * a, p['vector'][1] * a

def load(pack, s):
    doc = json.load(open(os.path.join(pack, 'layers.json'))); out = []
    face = dict(name='99_面部覆盖', alignedFile='面部覆盖/原画五官与面颊_覆盖.png', x=2250, y=220, z=99)
    for L in sorted(doc['layers'], key=lambda l: l['z']) + [face]:
        im = np.asarray(Image.open(os.path.join(pack, L['alignedFile'])).convert('RGBA')).astype(np.float32) / 255.
        im[..., :3] *= im[..., 3:]
        sm = cv2.resize(im, (max(1, int(im.shape[1] * s)), max(1, int(im.shape[0] * s))), interpolation=cv2.INTER_AREA)
        out.append(dict(id=int(L['name'].split('_')[0]), x=L['x'], y=L['y'], w=im.shape[1], h=im.shape[0], img=sm))
    return out

def render(layers, t, amp, view, s, bg):
    vx0, vy0, vx1, vy1 = view; RW, RH = int((vx1 - vx0) * s), int((vy1 - vy0) * s)
    fr = np.ones((RH, RW, 3), np.float32) * np.float32(bg)
    wave = math.sin(OMEGA * t); ang = math.radians(amp * BODY['rotation'] * wave); tx, ty = amp * BODY['x'] * wave, amp * BODY['bob'] * wave
    ca, sa = math.cos(-ang), math.sin(-ang)
    for L in layers:
        pad = 140
        X0, Y0 = int((L['x'] - pad - vx0) * s), int((L['y'] - pad - vy0) * s); X1, Y1 = int((L['x'] + L['w'] + pad - vx0) * s), int((L['y'] + L['h'] + pad - vy0) * s)
        X0, Y0, X1, Y1 = max(0, X0), max(0, Y0), min(RW, X1), min(RH, Y1)
        if X1 <= X0 or Y1 <= Y0: continue
        yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
        cx_, cy_ = xx / s + vx0, yy / s + vy0                               # 输出像素 → 画布
        qx, qy = cx_ - PC[0] - tx, cy_ - PC[1] - ty                         # 去掉父级（绕身体中心转 + 平移）
        px, py = PC[0] + ca * qx - sa * qy, PC[1] + sa * qx + ca * qy
        if L['id'] in PROFILES and amp:
            ax = PROFILES[L['id']]['axis']; sx, sy = px, py
            for _ in range(3):                                              # 反解条带变形：源点 + 偏移(源点轴坐标) = 当前点
                dx, dy = offset(L['id'], sx if ax == 'x' else sy, t, amp); sx, sy = px - dx, py - dy
            px, py = sx, sy
        u = ((px - L['x']) * s).astype(np.float32); v = ((py - L['y']) * s).astype(np.float32)
        src = cv2.remap(L['img'], u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        fr[Y0:Y1, X0:X1] = src[..., :3] + fr[Y0:Y1, X0:X1] * (1 - src[..., 3:])
    return fr

def main(mode):
    if mode == '对比':
        view, s, fps = (1000, 0, 6100, 4300), .18, 24
        A, B = load(G, s), load(HY, s)
        tmp = os.path.join(CACHE, 'frames_cmp'); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
        for f in range(8 * fps):
            t = f / fps
            a = render(A, t, 1, view, s, (.93, .94, .9)); b = render(B, t, 1, view, s, (.93, .94, .9))
            im = np.concatenate([a, np.ones((a.shape[0], 8, 3), np.float32), b], 1)
            Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(tmp, '%04d.png' % f))
        mp4 = os.path.join(HY, '对比_左GPT原版_右原画回贴_8秒.mp4')
        subprocess.run(['nice', '-n', '10', 'ffmpeg', '-y', '-loglevel', 'error', '-threads', '6', '-framerate', str(fps), '-i', os.path.join(tmp, '%04d.png'),
                        '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', mp4], check=True)
        print('出片', mp4)
    if mode == '质检':
        # 原画回贴版，品红底，幅度 ×1.5，取四个时刻；再放大披帛、马尾、鬓发、刘海四处
        s = .3; B = load(HY, s); view = (1000, 0, 6100, 4300)
        for t in (1, 3, 5, 7):
            fr = render(B, t, 1.5, view, s, (1, 0, 1))
            Image.fromarray((np.clip(fr, 0, 1) * 255).astype(np.uint8)).save(os.path.join(HY, '品红底_幅度1.5倍_t%ds.jpg' % t), quality=88)
        print('质检图已出')

if __name__ == '__main__':
    main(sys.argv[1])
