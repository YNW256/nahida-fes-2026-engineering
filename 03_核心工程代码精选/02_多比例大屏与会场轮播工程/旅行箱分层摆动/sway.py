# 按 动效分层.json 让旅行箱插画动起来：逐帧合成（预乘 RGBA），4 秒无缝循环。
#   bend      沿用户 aep 里的图钉链弯曲（每个关节绕自己的静止位置转，越往末端角度越累加，关节间有相位滞后 = AutoSway 的效果）
#   rotate    绕 pivot 刚体旋转
#   flap_fly  蝴蝶：沿翅展方向压扁 = 扇翅，绕原位画 8 字小圈，轻微侧倾
#   twinkle   光斑：逐个粒子随机相位明暗闪
# 用法（系统 python3；重活记得 nice）：
#   python3 sway.py 预览 out.mp4 [--box x0,y0,x1,y1] [--width 960] [--fps 30] [--gain 1] [--bg 原图|#rrggbb]
#   python3 sway.py 烘焙 头发 输出文件夹 [--scale 1] [--fps 30] [--gain 1]   → 一个部件的 PNG 序列 + 位置.json（给 Remotion 用）
import argparse, json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
PK = os.path.dirname(HERE)
BG = '<美术素材库>/02插画/主视觉图原图/背景（含阴影）.png'
TAU = 2 * math.pi


def load_pm(path, s):
    im = np.array(Image.open(path).convert('RGBA')).astype(np.float32) / 255
    im[..., :3] *= im[..., 3:4]
    if s != 1:
        h, w = im.shape[:2]
        im = cv2.resize(im, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
        im = np.clip(im, 0, None); im[..., :3] = np.minimum(im[..., :3], im[..., 3:4])
    return im


def rot(px, py, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, px - c * px + s * py], [s, c, py - s * px - c * py]], np.float64)


class Part:
    def __init__(self, spec, s, gain):
        self.sp = spec; self.s = s; self.m = dict(spec['motion']); self.gain = gain
        self.img = load_pm(os.path.join(PK, spec['file']), s)
        k = self.m['kind']
        if k == 'bend':
            pad = int(math.ceil(self.m['tip_px'] * gain * s * 1.6)) + 4
        elif k == 'rotate':
            r = math.hypot(max(abs(spec['x'] - spec['pivot'][0]), abs(spec['x'] + spec['w'] - spec['pivot'][0])),
                           max(abs(spec['y'] - spec['pivot'][1]), abs(spec['y'] + spec['h'] - spec['pivot'][1])))
            pad = int(math.ceil(r * math.radians(self.m['rigid_deg'] * gain) * s)) + 4
        elif k == 'flap_fly':
            pad = int(math.ceil(max(self.m['fly_px']) * gain * s * 1.3)) + 4
        elif k == 'twinkle':
            pad = int(math.ceil(self.m['drift_px'] * s)) + 2
        else:
            pad = 0
        self.pad = pad
        h, w = self.img.shape[:2]
        self.canvas = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.float32)
        self.canvas[pad:pad + h, pad:pad + w] = self.img
        self.ox = spec['x'] * s - pad; self.oy = spec['y'] * s - pad     # 本地画布左上角在输出里的位置（输出 = 原图 × s）
        if k == 'bend':
            self._prep_bend()
        if k == 'twinkle':
            a = self.canvas[..., 3]
            n, self.lab = cv2.connectedComponents((a > .02).astype(np.uint8), connectivity=8)
            rng = np.random.default_rng(7)
            self.ph = rng.uniform(0, 1, n); self.ph[0] = 0

    def local(self, p):
        return (p[0] * self.s - self.ox, p[1] * self.s - self.oy)

    def _prep_bend(self):
        H, W = self.canvas.shape[:2]
        g = 4                                                # 粗网格步长（像素），算完再放大
        gx, gy = np.meshgrid(np.arange(0, W + g, g, dtype=np.float64), np.arange(0, H + g, g, dtype=np.float64))
        self.grid = (gx, gy, g)
        self.chains = []
        for ch in self.sp['chains']:
            P = np.array([self.local(p) for p in ch])
            seg = P[1:] - P[:-1]; L2 = (seg ** 2).sum(1)
            best_d = np.full(gx.shape, np.inf); best_s = np.zeros(gx.shape)
            for k in range(len(seg)):
                t = ((gx - P[k, 0]) * seg[k, 0] + (gy - P[k, 1]) * seg[k, 1]) / L2[k]
                raw = t.copy()
                t = np.clip(t, 0, 1)
                d = np.hypot(gx - (P[k, 0] + t * seg[k, 0]), gy - (P[k, 1] + t * seg[k, 1]))
                sv = k + t if not (k == 0) else np.where(raw < 0, raw, t)   # 根部再往前（压在别的层下面的那截）s<0，不动
                if k == len(seg) - 1:
                    sv = np.where(raw > 1, k + raw, sv)
                upd = d < best_d
                best_d = np.where(upd, d, best_d); best_s = np.where(upd, sv, best_s)
            # 每个关节的单位角：让链末端的位移 ≈ tip_px
            tip = P[-1]
            lever = sum(np.hypot(*(tip - P[j])) for j in range(len(seg)))
            A = self.m['tip_px'] * self.s / max(lever, 1e-6)
            self.chains.append(dict(P=P, d=best_d, s=best_s, A=A, n=len(seg)))
        if len(self.chains) > 1:
            sig = np.median([np.hypot(*(c['P'][-1] - c['P'][0])) for c in self.chains]) * .45
            ws = np.stack([np.exp(-(c['d'] / sig) ** 2) + 1e-9 for c in self.chains])
            self.wts = ws / ws.sum(0)
        else:
            self.wts = np.ones((1,) + gx.shape)

    def angle(self, t, j=0):
        m = self.m
        return math.radians(m.get('rigid_deg', 0)) * self.gain * math.sin(TAU * (t / m['period'] + m['phase']))

    def render(self, t):
        """返回 (本地画布 RGBA 预乘, ox, oy)"""
        k = self.m['kind']; C = self.canvas
        if k == 'static':
            return C, self.ox, self.oy
        H, W = C.shape[:2]
        if k == 'rotate':
            px, py = self.local(self.sp['pivot'])
            M = rot(px, py, self.angle(t))
            out = cv2.warpAffine(C, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
            return out, self.ox, self.oy
        if k == 'bend':
            gx, gy, g = self.grid
            mx = np.zeros(gx.shape); my = np.zeros(gx.shape)
            m = self.m
            for ci, c in enumerate(self.chains):
                qx, qy = gx.copy(), gy.copy()
                base = TAU * (t / m['period'] + m['phase'] + ci * .13)
                for j in range(c['n']):                      # 逆映射：先撤根部关节，再往末端
                    th = c['A'] * self.gain * math.sin(base - j * m['lag'])
                    w = np.clip((c['s'] - j) / .5, 0, 1); w = w * w * (3 - 2 * w)
                    a = -th * w
                    px, py = c['P'][j]
                    ca, sa = np.cos(a), np.sin(a)
                    dx, dy = qx - px, qy - py
                    qx, qy = px + ca * dx - sa * dy, py + sa * dx + ca * dy
                mx += self.wts[ci] * qx; my += self.wts[ci] * qy
            # 放大的是位移场（不是坐标本身），免得粗网格放大的半格偏移把整层挪 1–2 px
            dx = cv2.resize((mx - gx).astype(np.float32), (gx.shape[1] * g, gx.shape[0] * g), interpolation=cv2.INTER_LINEAR)[:H, :W]
            dy = cv2.resize((my - gy).astype(np.float32), (gx.shape[1] * g, gx.shape[0] * g), interpolation=cv2.INTER_LINEAR)[:H, :W]
            xs, ys = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
            out = cv2.remap(C, xs + dx, ys + dy, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            return out, self.ox, self.oy
        if k == 'flap_fly':
            m = self.m; ph = m['phase']
            px, py = self.local(self.sp['pivot'])
            f = m['flap_min'] + (1 - m['flap_min']) * (.5 + .5 * math.cos(TAU * (t / m['flap_period'] + ph)))
            u = TAU * (t / m['loop_period'] + ph)
            fx, fy = m['fly_px'][0] * self.gain * self.s, m['fly_px'][1] * self.gain * self.s
            dx, dy = fx * math.sin(u), fy * math.sin(2 * u)              # 8 字
            tilt = math.radians(m['tilt_deg']) * math.cos(u)
            ax = math.radians(self.sp['wing_axis_deg'])
            # 绕中心：转到翅展方向 → 沿翅展压扁 → 转回 → 侧倾 → 平移
            T = np.eye(3)
            for M in (np.array([[1, 0, -px], [0, 1, -py], [0, 0, 1]]),
                      np.array([[math.cos(-ax), -math.sin(-ax), 0], [math.sin(-ax), math.cos(-ax), 0], [0, 0, 1]]),
                      np.diag([f, 1, 1]),
                      np.array([[math.cos(ax + tilt), -math.sin(ax + tilt), 0], [math.sin(ax + tilt), math.cos(ax + tilt), 0], [0, 0, 1]]),
                      np.array([[1, 0, px + dx], [0, 1, py + dy], [0, 0, 1]])):
                T = M @ T
            out = cv2.warpAffine(C, T[:2], (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
            return out, self.ox, self.oy
        if k == 'twinkle':
            m = self.m
            k_ = .55 + .45 * np.sin(TAU * (t / m['period'] + self.ph))
            k_[0] = 1
            out = C * k_[self.lab][..., None].astype(np.float32)
            u = TAU * t / 4
            d = m['drift_px'] * self.s
            M = np.array([[1, 0, d * math.sin(u)], [0, 1, d * .6 * math.sin(2 * u)]])
            out = cv2.warpAffine(out, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
            return out, self.ox, self.oy
        raise ValueError(k)


def over(dst, src, x, y):
    """预乘 over：src 贴到 dst 的 (x, y)，越界自动裁"""
    x = int(round(x)); y = int(round(y))
    H, W = dst.shape[:2]; h, w = src.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    d *= 1 - s[..., 3:4]; d += s


class Rig:
    def __init__(self, box, scale, gain=1., names=None):
        self.spec = json.load(open(os.path.join(PK, '动效分层.json')))
        self.box = box; self.s = scale
        self.parts = []
        for l in self.spec['layers']:
            if names and l['name'] not in names:
                continue
            m = 300                                           # 跟画面不相交的层不载入
            if l['x'] > box[2] + m or l['x'] + l['w'] < box[0] - m or l['y'] > box[3] + m or l['y'] + l['h'] < box[1] - m:
                continue
            self.parts.append(Part(l, scale, gain))

    def frame(self, t, bg=None):
        W = round((self.box[2] - self.box[0]) * self.s); H = round((self.box[3] - self.box[1]) * self.s)
        out = np.zeros((H, W, 4), np.float32) if bg is None else bg.copy()
        for p in self.parts:
            img, ox, oy = p.render(t)
            over(out, img, ox - self.box[0] * self.s, oy - self.box[1] * self.s)
        return out


def background(box, s, spec):
    W = round((box[2] - box[0]) * s); H = round((box[3] - box[1]) * s)
    if spec.startswith('#'):
        c = np.array([int(spec[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
        out = np.ones((H, W, 4), np.float32); out[..., :3] = c
        return out
    im = Image.open(BG).convert('RGB').crop(tuple(box)).resize((W, H), Image.LANCZOS)
    out = np.ones((H, W, 4), np.float32); out[..., :3] = np.array(im).astype(np.float32) / 255
    return out


def preview(a):
    box = [int(v) for v in a.box.split(',')]
    s = a.width / (box[2] - box[0])
    rig = Rig(box, s, a.gain)
    bg = background(box, s, a.bg)
    n = round(4 * a.fps)
    W = round((box[2] - box[0]) * s); H = round((box[3] - box[1]) * s)
    W2, H2 = W + W % 2, H + H % 2
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W2}x{H2}', '-r', str(a.fps), '-i', '-',
           '-threads', '6', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        f = rig.frame(i / a.fps, bg)
        rgb = np.clip(f[..., :3] * 255 + .5, 0, 255).astype(np.uint8)
        if (W2, H2) != (W, H):
            rgb = np.pad(rgb, ((0, H2 - H), (0, W2 - W), (0, 0)), mode='edge')
        pr.stdin.write(rgb.tobytes())
        if a.stills and i in (0, n // 4, n // 2):
            Image.fromarray(rgb).save(a.out.replace('.mp4', f'_f{i:03d}.png'))
    pr.stdin.close(); pr.wait()
    print('写出', a.out, f'{W2}x{H2}', n, '帧')


def bake(a):
    rig = Rig([0, 0, 6299, 3543], a.scale, a.gain, names=[a.part])
    p = rig.parts[0]
    os.makedirs(a.outdir, exist_ok=True)
    n = round(4 * a.fps)
    for i in range(n):
        img, ox, oy = p.render(i / a.fps)
        u8 = np.zeros(img.shape, np.uint8)
        al = img[..., 3:4]
        u8[..., :3] = np.clip(img[..., :3] / np.maximum(al, 1e-6) * 255 + .5, 0, 255).astype(np.uint8)
        u8[..., 3] = np.clip(al[..., 0] * 255 + .5, 0, 255).astype(np.uint8)
        Image.fromarray(u8, 'RGBA').save(os.path.join(a.outdir, f'{i:04d}.png'))
    json.dump(dict(part=a.part, scale=a.scale, fps=a.fps, frames=n, loop_s=4,
                   x=p.ox / a.scale, y=p.oy / a.scale, note='每帧 PNG 的左上角在 6299 原图坐标 (x, y)；PNG 已按 scale 缩放'),
              open(os.path.join(a.outdir, '位置.json'), 'w'), ensure_ascii=False, indent=1)
    print('烘焙', a.part, n, '帧 →', a.outdir)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd')
    p1 = sub.add_parser('预览'); p1.add_argument('out'); p1.add_argument('--box', default='0,0,6299,3543')
    p1.add_argument('--width', type=int, default=960); p1.add_argument('--fps', type=int, default=30)
    p1.add_argument('--gain', type=float, default=1.); p1.add_argument('--bg', default='原图'); p1.add_argument('--stills', action='store_true')
    p2 = sub.add_parser('烘焙'); p2.add_argument('part'); p2.add_argument('outdir')
    p2.add_argument('--scale', type=float, default=1.); p2.add_argument('--fps', type=int, default=30); p2.add_argument('--gain', type=float, default=1.)
    a = ap.parse_args()
    {'预览': preview, '烘焙': bake}[a.cmd](a)
