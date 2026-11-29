// 大合唱导入 · 烟花成字（10-25 用户新想法，方案见共享笔记「大合唱_烟花成字方案.md」）。A4-Chorus 原版留着不动。
// 从头到尾是同一批光一路变形：火种 → 烟花（真烟花物理）→ 悬停闪烁的星尘（锦冠、柳树型烟花）→ 像无人机灯光秀那样编队拼成「大合唱 / 旅叶知微」
//   → 停住闪烁、一道亮度涟漪扫过 → 进会场。字里分出 95 颗更亮的星，就是 95 位参与者，进会场时一颗颗落进座位、弹出名字。
// 进会场两种（都做，给协调会话和用户挑）：
//   A：字缩成页眉（最后由点渐变成实字），其余星尘散成背景里一直闪的星空；95 颗亮星从页眉里一颗颗脱出来落进座位。
//   B：字整体散成满天星，页眉另外淡出；95 颗亮星从满天星里一颗颗落下来。
// 会场是夜里的购票 App 选座页（深色页面：星空当背景，座位、舞台条、名字牌、底栏都照 App 做），座位排法、入座顺序（随机、牌子不压、先慢后快再慢）照 A4-Chorus。
// 物理（都在模块加载时一次算好、固定随机种子，每次渲出来一样）：
//   · 炸开：每粒初速沿半径（3D 球面方向投影到画面，边缘一圈密），空气阻力和速度平方成正比，加重力；
//   · 悬停：阻力加大、重力减弱，火花减速挂在空中，每粒 2–5 Hz 各自闪；分不进字的那些像余烬继续慢慢下垂、淡掉；
//   · 成字：每粒走一条弧线，出发时间按离中线的远近错开（字从中间往两边拼齐），到位用欠阻尼弹簧（约 3% 回弹）；
//   · 落座：先往上轻轻一弹，再受重力下落，空气阻力和速度平方成正比、到终端速度；横向速度被阻力慢慢吃掉，所以走的是弧线；
//     拖尾长度跟速度走；有的远有的近（大小、亮度不同）；落进座位一下闪光，座位亮起、打勾，周围座位按距离往下压一下，名字牌弹出。
import React, {useLayoutEffect, useRef} from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {bez} from '../../lib/motion';
import {FY, V, kf, prog, rand} from '../../travel/kit';
import {CHORUS} from '../paper/chorus';
import {mixc} from './scene';
import {BAR, COLS, Corners, G, GX, GY, N, NIGHT, Person, ROWS, STACK, STAGE, SZ, Sky, StageScene, T_LAUNCH, TILT, WARM, chipText, chipW, makeSchedule, outE, seats, sx, sy, tagW} from './Chorus';
import {GLYPH_BRIGHT, GLYPH_PTS} from './chorusGlyphs';

export type StarMode = 'A' | 'B';
const W = 1920, H = 1080;
const smooth = (a: number, b: number, x: number) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// ───────── 时间轴（60 fps）─────────
// 配乐《净善的遐歌》从原曲 27.1 秒起放（第 0 帧）。量出来约 84 BPM，每拍 0.715 秒 ≈ 43 帧，重拍隔一拍一个（1.43 秒）：
//   重拍 296 382 467 553 639 725 810 895 982 1068 1153 1239 1325 1410 1496；其间的弱拍 340 425 510 596 …
//   200（30.4 秒）是第一个渐强的顶点，258（31.4 秒）是整段最响的一下，296（32.0 秒）是第一个重击。
const T_BURST = 200;                     // 踩原曲 30.4 秒
const T_FORM0 = 258;                     // 开始编队：最响的那一下；中间的字先到，两边约 340 拼齐
const T_RIPPLE = 382;                    // 字拼齐后的第一个重拍：亮度涟漪从中间扫出去
const T_HOLD = 467;                      // 重拍：开始进会场
const T_SEAT0 = {A: 596, B: 639}, T_SEAT1 = 1410;   // 第一颗落座：A 弱拍、B 重拍；最后一颗落在重拍 1410
const SCHED = {A: makeSchedule(T_SEAT0.A, T_SEAT1), B: makeSchedule(T_SEAT0.B, T_SEAT1)};
const T_FULL = {A: SCHED.A.T_FULL, B: SCHED.B.T_FULL};
const T_GO = {A: T_FULL.A + 86, B: T_FULL.B + 86};  // 按下「开始合唱」：重拍 1496
export const STARS_FRAMES = {A: T_GO.A + 72, B: T_GO.B + 72};
export const STARS_FULL_FRAME = {A: T_FULL.A + 40, B: T_FULL.B + 40};

// 镜头：暗场就开始慢慢升，烟花升空时跟上去，正好在炸开那一帧停稳（之后星星都在画面坐标里）
const camYOf = (f: number) => TILT * prog(f, 0, T_BURST, bez(.6, .03, .42, 1));
const BURST_C = {x: 960, y: 430};       // 主烟花炸开的位置（画面坐标）
const APEX_W = {x: BURST_C.x, y: BURST_C.y - TILT};
const G_ROCKET = (2 * (STAGE.y - APEX_W.y)) / ((T_BURST - T_LAUNCH) ** 2);
const rocketY = (t: number) => STAGE.y - G_ROCKET * (T_BURST - T_LAUNCH) * t + .5 * G_ROCKET * t * t;

// ───────── 颜色：暖白和金为主，夹一点浅绿和奶白 ─────────
const COLORS = ['#fff3cf', WARM, V.mid, V.cream];
let SPRITES: HTMLCanvasElement[] | null = null;
const sprites = () => {
  if (SPRITES) return SPRITES;
  SPRITES = COLORS.map((c) => {
    const cv = document.createElement('canvas'); cv.width = cv.height = 64;
    const x = cv.getContext('2d')!;
    const g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.12, c); g.addColorStop(.3, c + '88'); g.addColorStop(.6, c + '22'); g.addColorStop(1, c + '00');
    x.fillStyle = g; x.fillRect(0, 0, 64, 64);
    return cv;
  });
  return SPRITES;
};

// ───────── 烟花：主花 1500 粒（外壳 1080、内壳 420）+ 两朵副花各 250 粒 ─────────
type Shell = {x: number; y: number; t0: number; n: number; v0: number; v1: number; col: number[]; main: boolean};
const SHELLS: Shell[] = [
  {x: BURST_C.x, y: BURST_C.y, t0: T_BURST, n: 1080, v0: 50, v1: 57, col: [0, 0, 1, 3], main: true},
  {x: BURST_C.x, y: BURST_C.y, t0: T_BURST + 3, n: 420, v0: 25, v1: 31, col: [2, 3, 0], main: true},
  {x: 380, y: 300, t0: T_BURST + 16, n: 250, v0: 26, v1: 32, col: [3, 2], main: false},
  {x: 1540, y: 250, t0: T_BURST + 30, n: 250, v0: 26, v1: 32, col: [1, 0], main: false},
];
const SIM_END = 400, SUB = 4;
type P = {sh: number; t0: number; col: number; fr: number; ph: number; sz: number; life: number; xs: Float32Array; ys: Float32Array; glyph: number};
const SIM: {parts: P[]; letters: number[]} = (() => {
  const parts: P[] = [];
  let seed = 0;
  SHELLS.forEach((S, si) => {
    for (let i = 0; i < S.n; i++, seed++) {
      // 3D 球面上均匀的方向，投影到画面：边缘一圈最密，像真的球形烟花
      const u = rand(seed * 5 + 1) * 2 - 1, phi = rand(seed * 5 + 2) * Math.PI * 2, s2 = Math.sqrt(1 - u * u);
      const sp = S.v0 + (S.v1 - S.v0) * rand(seed * 5 + 3);
      let vx = sp * s2 * Math.cos(phi), vy = sp * s2 * Math.sin(phi), x = S.x, y = S.y;
      const nf = SIM_END - S.t0;
      const xs = new Float32Array(nf + 1), ys = new Float32Array(nf + 1);
      xs[0] = x; ys[0] = y;
      for (let k = 1; k <= nf; k++) {
        for (let s = 0; s < SUB; s++) {
          const t = k - 1 + s / SUB, dt = 1 / SUB;
          // 主花：炸开后约 18 帧起阻力加大、重力减弱 → 悬停；副花：阻力中等、一直往下垂（柳树）
          const h = S.main ? smooth(16, 56, t) : smooth(16, 40, t);
          const kd = S.main ? .0042 + (.03 - .0042) * h : .0042 + (.011 - .0042) * h;
          const g = S.main ? .12 + (.014 - .12) * h : .1 + (.05 - .1) * h;
          const v = Math.hypot(vx, vy);
          vx -= kd * v * vx * dt; vy += (g - kd * v * vy) * dt;
          x += vx * dt; y += vy * dt;
        }
        xs[k] = x; ys[k] = y;
      }
      parts.push({sh: si, t0: S.t0, col: S.col[i % S.col.length], fr: 2 + 3 * rand(seed * 5 + 4), ph: rand(seed * 7 + 9) * Math.PI * 2, sz: .75 + .5 * rand(seed * 3 + 11), life: .7 + .6 * rand(seed * 11 + 5), xs, ys, glyph: -1});
    }
  });
  // 字要的点从主花里挑：悬停时离字中心最近的那些（外圈的留作余烬，像柳树一样往下垂）
  const NG = GLYPH_PTS.length / 2;
  const at = (p: P, f: number) => { const k = Math.max(0, Math.min(p.xs.length - 1, Math.round(f - p.t0))); return {x: p.xs[k], y: p.ys[k]}; };
  const mains = parts.map((p, i) => ({p, i})).filter(({p}) => SHELLS[p.sh].main);
  mains.sort((a, b) => {
    const pa = at(a.p, T_FORM0), pb = at(b.p, T_FORM0);
    return Math.hypot((pa.x - 960) / 1.4, pa.y - 470) - Math.hypot((pb.x - 960) / 1.4, pb.y - 470);
  });
  const chosen = mains.slice(0, NG).map(({i}) => i);
  // 配对：两边都按 x 排、切成竖条，条里再按 y 排，一一对应——大多数点只走短距离、路线少交叉（无人机编队那样）
  const tg = Array.from({length: NG}, (_, j) => j).sort((a, b) => GLYPH_PTS[a * 2] - GLYPH_PTS[b * 2]);
  const pc = [...chosen].sort((a, b) => at(parts[a], T_FORM0).x - at(parts[b], T_FORM0).x);
  const SL = 36;
  for (let s = 0; s < NG; s += SL) {
    const tgS = tg.slice(s, s + SL).sort((a, b) => GLYPH_PTS[a * 2 + 1] - GLYPH_PTS[b * 2 + 1]);
    const pcS = pc.slice(s, s + SL).sort((a, b) => at(parts[a], T_FORM0).y - at(parts[b], T_FORM0).y);
    pcS.forEach((pi, j) => { parts[pi].glyph = tgS[j]; });
  }
  return {parts, letters: chosen};
})();
const posAt = (p: P, f: number) => {
  const t = Math.max(0, Math.min(p.xs.length - 1, f - p.t0)), k = Math.floor(t), a = t - k, k1 = Math.min(p.xs.length - 1, k + 1);
  return {x: p.xs[k] + (p.xs[k1] - p.xs[k]) * a, y: p.ys[k] + (p.ys[k1] - p.ys[k]) * a};
};

// ───────── 成字：每粒一条弧线，欠阻尼弹簧到位 ─────────
const NG = GLYPH_PTS.length / 2;
const BRIGHT = new Set(GLYPH_BRIGHT);
type Fly = {ts: number; dur: number; x0: number; y0: number; cx: number; cy: number; tx: number; ty: number};
const FLY: Fly[] = Array(NG);
SIM.letters.forEach((pi) => {
  const p = SIM.parts[pi], g = p.glyph, tx = GLYPH_PTS[g * 2], ty = GLYPH_PTS[g * 2 + 1];
  const ts = T_FORM0 + 34 * Math.min(1, Math.abs(tx - 960) / 400) + 10 * rand(g * 3 + 7);
  const s = posAt(p, ts), d = Math.hypot(tx - s.x, ty - s.y);
  const dur = Math.max(26, Math.min(52, 26 + d / 22));
  const off = (rand(g * 5 + 1) - .5) * 2 * d * .24, nx = -(ty - s.y) / (d || 1), ny = (tx - s.x) / (d || 1);
  FLY[g] = {ts, dur, x0: s.x, y0: s.y, cx: (s.x + tx) / 2 + nx * off, cy: (s.y + ty) / 2 + ny * off - d * .06, tx, ty};
});
const springStep = (t: number, dur: number) => {
  if (t <= 0) return 0;
  const z = .75, wd = Math.PI / (dur * .9), wn = wd / Math.sqrt(1 - z * z);
  return 1 - Math.exp(-z * wn * t) * (Math.cos(wd * t) + ((z * wn) / wd) * Math.sin(wd * t));
};
const bezQ = (F: Fly, s: number) => ({x: (1 - s) * (1 - s) * F.x0 + 2 * (1 - s) * s * F.cx + s * s * F.tx, y: (1 - s) * (1 - s) * F.y0 + 2 * (1 - s) * s * F.cy + s * s * F.ty});
const glyphPos = (g: number, f: number) => {
  const F = FLY[g], pi = GLYPH_OWNER[g];
  if (f < F.ts) return posAt(SIM.parts[pi], f);
  return bezQ(F, springStep(f - F.ts, F.dur));
};
const GLYPH_OWNER: number[] = Array(NG);
SIM.letters.forEach((pi) => { GLYPH_OWNER[SIM.parts[pi].glyph] = pi; });

// ───────── 进会场：A 页眉 + 星尘散开；B 散成满天星 ─────────
const TEXT_C = {x: 960, y: 480};
const HEAD = {y: 138, s: .27};          // 页眉：整块字缩到 0.27、中心 y 138（「大合唱」约 64 px，「旅叶知微」约 30 px）
const headPos = (g: number) => ({x: 960 + (GLYPH_PTS[g * 2] - TEXT_C.x) * HEAD.s, y: HEAD.y + (GLYPH_PTS[g * 2 + 1] - TEXT_C.y) * HEAD.s});
// 散开的去处：整屏的星空（泊松盘一样尽量不扎堆）；B 里 95 颗亮星放在舞台条上面那一带天上
const SKY_PTS: {x: number; y: number}[] = (() => {
  const out: {x: number; y: number}[] = [];
  for (let i = 0; out.length < NG && i < NG * 30; i++) {
    const x = 30 + rand(i * 3 + 101) * (W - 60), y = 20 + rand(i * 3 + 102) * (H - 40);
    if (out.every((q) => (q.x - x) ** 2 + (q.y - y) ** 2 > 30 * 30)) out.push({x, y});
  }
  while (out.length < NG) out.push({x: rand(out.length + 7) * W, y: rand(out.length + 9) * H});
  return out;
})();
const BAND_PTS: {x: number; y: number}[] = (() => {
  const out: {x: number; y: number}[] = [];
  // 横向只铺座位区那么宽（座位 352–1568），每颗星落下去横向只挪一点（速度曲线检查）
  for (let i = 0; out.length < 95 && i < 20000; i++) {
    const x = 320 + rand(i * 3 + 501) * (W - 640), y = 30 + rand(i * 3 + 502) * 240;
    if (Math.abs(x - 960) < 330 && y > 66) continue;            // 让开页眉那块
    if (out.every((q) => (q.x - x) ** 2 + (q.y - y) ** 2 > 42 * 42)) out.push({x, y});
  }
  for (let i = 0; out.length < 95; i++) out.push({x: 320 + rand(i + 901) * (W - 640), y: 30 + rand(i + 902) * 36});
  return out;
})();
// 星尘去哪：按离字中心的方向往外散（不乱穿），每颗挑方向上最近的一个空位
const SCATTER: number[] = (() => {
  const order = Array.from({length: NG}, (_, g) => g).filter((g) => !BRIGHT.has(g));
  const used = new Set<number>(), res: number[] = Array(NG).fill(-1);
  order.sort((a, b) => Math.hypot(GLYPH_PTS[a * 2] - 960, GLYPH_PTS[a * 2 + 1] - 480) - Math.hypot(GLYPH_PTS[b * 2] - 960, GLYPH_PTS[b * 2 + 1] - 480));
  order.forEach((g) => {
    const gx = GLYPH_PTS[g * 2], gy = GLYPH_PTS[g * 2 + 1], ang = Math.atan2(gy - 480, gx - 960);
    let best = -1, bv = Infinity;
    SKY_PTS.forEach((q, j) => {
      if (used.has(j)) return;
      const a2 = Math.atan2(q.y - 480, q.x - 960), da = Math.abs(Math.atan2(Math.sin(a2 - ang), Math.cos(a2 - ang)));
      const v = da * 900 + Math.hypot(q.x - gx, q.y - gy) * .15;
      if (v < bv) { bv = v; best = j; }
    });
    used.add(best); res[g] = best;
  });
  return res;
})();
// A 里 95 颗亮星：字缩成页眉时从字里脱出来，挂成舞台条上方一排灯（两排错开，像台口的一串灯泡），再一颗颗落进座位
// （检查点 6 自查：留在页眉里的话，亮星叠在奶白的实字上根本看不出来）
const ARC_PTS: {x: number; y: number}[] = (() => {
  const xs = [...GLYPH_BRIGHT].sort((a, b) => GLYPH_PTS[a * 2] - GLYPH_PTS[b * 2]);
  const res: {x: number; y: number}[] = Array(NG);
  xs.forEach((g, i) => {
    const x = 960 - 470 + (940 * (i + .5)) / xs.length, u = (x - 960) / 490;
    res[g] = {x, y: BAR.y - 4 - 30 * (1 - u * u) + 12 - (i % 2 ? 14 : 0)};
  });
  return res;
})();
// A 里留在页眉的点：每三颗留一颗，其余散成星空
const KEEP_A = (g: number) => !BRIGHT.has(g) && g % 3 === 0;
const brightList = [...GLYPH_BRIGHT];

// ───────── 落座：95 颗亮星各配一个人，一维竖直方向积分 ─────────
// 配对：座位和亮星都按横坐标排、一一对应，每颗星都落向它正下方附近的座位
// （检查点 6 速度曲线：原来按入座顺序挑最近的，越到后面剩下的星越远，B 最后一颗横着甩了 1337 px）
type Fall = {g: number; land: number; ys: Float32Array; x0: number; y0: number; x1: number; y1: number; z: number; sway: number};
const makeFalls = (mode: StarMode): Map<number, Fall> => {
  const sch = SCHED[mode], out = new Map<number, Fall>();
  const home = (g: number) => (mode === 'A' ? ARC_PTS[g] : BAND_PTS[brightList.indexOf(g)]);
  const seatsByX = [...sch.order].sort((a, b) => seats[a].c - seats[b].c || seats[a].r - seats[b].r);
  const starsByX = [...brightList].sort((a, b) => home(a).x - home(b).x || home(a).y - home(b).y);
  const pair = new Map(seatsByX.map((pi, i) => [pi, starsByX[i]]));
  sch.order.forEach((pi) => {
    const P = seats[pi], x1 = sx(P.c) + SZ / 2, y1 = sy(P.r) + SZ / 2;
    const g = pair.get(pi)!, h = home(g);
    // 竖直：先往上一弹（A 从页眉弹起来高一点），重力 + 速度平方阻力，到终端速度
    const r = (n: number) => rand(pi * 17 + n);
    const gr = .38 + .2 * r(1), vt = 17 + 7 * r(2), kd = gr / (vt * vt);
    let y = h.y, vy = -(mode === 'A' ? 7 + 4 * r(3) : 3 + 3 * r(3));
    const ys: number[] = [y];
    for (let fr = 0; fr < 400 && !(vy > 0 && y >= y1); fr++) {
      for (let s = 0; s < 4; s++) { vy += (gr - kd * Math.abs(vy) * vy) / 4; y += vy / 4; }
      ys.push(Math.min(y, y1 + 40));
    }
    // 最后一帧正好落在座位中心：把整条竖直曲线按比例拉一点（差不到 1 帧的距离）
    const n = ys.length - 1, over = ys[n] - y1;
    const fixed = Float32Array.from(ys, (v, i) => v - over * (i / n) ** 2);
    out.set(pi, {g, land: sch.timeOf.get(pi)!, ys: fixed, x0: h.x, y0: h.y, x1, y1, z: .7 + .75 * r(4), sway: (r(5) - .5) * 70});
  });
  return out;
};
const FALLS = {A: makeFalls('A'), B: makeFalls('B')};
const fallPos = (F: Fall, f: number) => {
  const n = F.ys.length - 1, t0 = F.land - n, t = Math.max(0, Math.min(n, f - t0)), k = Math.floor(t), a = t - k;
  const y = F.ys[k] + (F.ys[Math.min(n, k + 1)] - F.ys[k]) * a, u = t / n;
  const hx = (1 - Math.exp(-2.2 * u)) / (1 - Math.exp(-2.2));          // 横向速度被阻力慢慢吃掉
  return {x: F.x0 + (F.x1 - F.x0) * hx + F.sway * Math.sin(Math.PI * u), y, u, t0, n};
};

// ───────── 画星（canvas，加法混合）─────────
type Layer = 'back' | 'front';
const drawStars = (ctx: CanvasRenderingContext2D, f: number, mode: StarMode, layer: Layer) => {
  const spr = sprites();
  ctx.globalCompositeOperation = 'lighter';
  const dot = (x: number, y: number, r: number, a: number, c: number) => {
    if (a <= .003 || r <= .2) return;
    ctx.globalAlpha = Math.min(1, a); ctx.drawImage(spr[c], x - r, y - r, r * 2, r * 2);
  };
  const tw = (p: {fr: number; ph: number}, k = .45) => 1 - k + k * (.5 + .5 * Math.sin((2 * Math.PI * f * p.fr) / 60 + p.ph));
  const falls = FALLS[mode];
  if (layer === 'back') {
    // 烟花：炸开后头 26 帧画彗星尾巴（每粒往回取 4 帧的位置，越快尾巴越长），头先白后转本色
    SIM.parts.forEach((p) => {
      const t = f - p.t0;
      if (t < 0) return;
      const isLetter = p.glyph >= 0;
      if (isLetter && f >= FLY[p.glyph].ts) return;                  // 已经飞去编队的，下面另画
      const main = SHELLS[p.sh].main;
      // 亮度：炸开一瞬最亮；余烬（没分进字的）从编队开始慢慢淡掉，副花 70 帧后淡掉
      const fade = isLetter ? 1 : main ? 1 - smooth(T_FORM0 - 10, T_FORM0 + 70 * p.life, f) : 1 - smooth(50, 50 + 50 * p.life, t);
      if (fade <= 0) return;
      const pos = posAt(p, f);
      const hot = Math.exp(-t / 10);
      // 悬停时要亮得起来（拆帧：原来 .42 在夜色上几乎看不见，炸完到成字之间掉了一截），和下面飞去编队的字点亮度接得上
      const a = fade * (.62 + .25 * hot) * (t > 14 ? tw(p) : 1) * (main ? .3 + .7 * smooth(0, 12, t) : 1);   // 加法混合：刚炸开时一千多粒叠在一处，先暗后亮，不然糊成一块白
      if (t < 30) {
        ctx.lineCap = 'round';
        for (let j = 1; j <= 4; j++) {
          const q0 = posAt(p, f - (j - 1) * 1.3), q1 = posAt(p, f - j * 1.3);
          ctx.globalAlpha = a * (1 - j / 5) * .6 * (1 - t / 30);
          ctx.strokeStyle = COLORS[p.col]; ctx.lineWidth = (3.2 - j * .5) * p.sz;
          ctx.beginPath(); ctx.moveTo(q0.x, q0.y); ctx.lineTo(q1.x, q1.y); ctx.stroke();
        }
      }
      dot(pos.x, pos.y, (7 + 3 * hot) * p.sz, a, t < 8 ? 3 : p.col);
    });
  }
  // 字的每个点
  const ripple = (x: number) => { const r = (f - T_RIPPLE) * 15; return f > T_RIPPLE - 4 && f < T_HOLD ? .9 * Math.exp(-(((Math.abs(x - 960) - r) / 80) ** 2)) : 0; };
  for (let g = 0; g < NG; g++) {
    const F = FLY[g];
    if (f < F.ts) continue;
    const p = SIM.parts[GLYPH_OWNER[g]], br = BRIGHT.has(g);
    let pos = glyphPos(g, f), r = br ? 12 : 9, a = br ? 1 : .92, c = br ? 0 : p.col === 2 ? 2 : p.col === 1 ? 1 : 0;
    // 飞的时候略拖一点尾巴（子帧采样）
    const moving = f - F.ts < F.dur;
    // 进会场
    if (f >= T_HOLD) {
      if (mode === 'A') {
        const hp = headPos(g), d0 = Math.abs(GLYPH_PTS[g * 2] - 960) / 400, st = T_HOLD + 8 * d0 + 6 * rand(g + 3);
        if (br) {
          const q = ARC_PTS[g], e = bez(.35, .1, .25, 1)(Math.max(0, Math.min(1, (f - st - 6) / 70)));
          pos = {x: pos.x + (q.x - pos.x) * e + Math.sin(Math.PI * e) * (q.x - 960) * .12, y: pos.y + (q.y - pos.y) * e - Math.sin(Math.PI * e) * 40};
          r *= 1 - .2 * e;
        } else if (KEEP_A(g)) {
          const e = bez(.5, 0, .2, 1)(Math.max(0, Math.min(1, (f - st) / 58)));
          pos = {x: pos.x + (hp.x - pos.x) * e, y: pos.y + (hp.y - pos.y) * e};
          r *= 1 - .45 * e;
          a *= 1 - smooth(T_HOLD + 64, T_HOLD + 96, f);                   // 页眉凝成实字后，星点淡掉
        } else {
          const q = SKY_PTS[SCATTER[g]], e = bez(.2, .6, .3, 1)(Math.max(0, Math.min(1, (f - st) / 84)));
          pos = {x: pos.x + (q.x - pos.x) * e, y: pos.y + (q.y - pos.y) * e};
          r *= 1 - .5 * e; a *= 1 - .55 * e;
        }
      } else {
        const d0 = Math.hypot(GLYPH_PTS[g * 2] - 960, GLYPH_PTS[g * 2 + 1] - 480) / 420, st = T_HOLD + 22 * d0 + 6 * rand(g + 3);
        const q = br ? BAND_PTS[brightList.indexOf(g)] : SKY_PTS[SCATTER[g]];
        const e = bez(.3, .55, .25, 1)(Math.max(0, Math.min(1, (f - st) / 76)));
        pos = {x: pos.x + (q.x - pos.x) * e, y: pos.y + (q.y - pos.y) * e};
        if (!br) { r *= 1 - .3 * e; a *= 1 - .3 * e; } else r *= 1 - .1 * e;   // 满天星要铺得起来（原来缩一半、暗一半，散开后天上一度是空的）
      }
    }
    // 亮星落座：起飞以后由 front 层画
    let fallen = false;
    if (br) {
      for (const [, Fl] of falls) if (Fl.g === g) { if (f >= Fl.land - (Fl.ys.length - 1)) fallen = true; break; }
    }
    if (fallen) continue;
    if ((layer === 'front') !== (br && f >= T_HOLD + 40)) continue;     // 亮星进会场后画在页面前面
    const twk = f - F.ts > F.dur ? tw(p, br ? .35 : .55) : 1;
    if (moving && layer === 'back') {
      const q = glyphPos(g, f - 1.2);
      ctx.lineCap = 'round'; ctx.globalAlpha = .35 * a; ctx.strokeStyle = COLORS[c]; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(pos.x, pos.y); ctx.lineTo(q.x, q.y); ctx.stroke();
    }
    dot(pos.x, pos.y, r * (1 + .5 * ripple(pos.x)), a * twk * (1 + ripple(pos.x)), c);
  }
  // 落下的星：拖尾跟速度走、远近不同；落进座位时一下闪光
  if (layer === 'front') {
    falls.forEach((Fl) => {
      const n = Fl.ys.length - 1, t0 = Fl.land - n;
      if (f < t0 || f > Fl.land + 16) return;
      if (f <= Fl.land) {
        const p = fallPos(Fl, f), m = Fl.z + (1 - Fl.z) * p.u * p.u;
        ctx.lineCap = 'round';
        for (let j = 1; j <= 6; j++) {
          const q0 = fallPos(Fl, f - (j - 1) * .9), q1 = fallPos(Fl, f - j * .9);
          ctx.globalAlpha = (1 - j / 7) * .55 * Math.min(1, m); ctx.strokeStyle = COLORS[j < 3 ? 3 : 1]; ctx.lineWidth = (5 - j * .6) * m;
          ctx.beginPath(); ctx.moveTo(q0.x, q0.y); ctx.lineTo(q1.x, q1.y); ctx.stroke();
        }
        dot(p.x, p.y, 13 * m, .95, 0);
      } else {
        const e = (f - Fl.land) / 16;
        dot(Fl.x1, Fl.y1, 30 + 50 * e, (1 - e) * .9, 0);
      }
    });
  }
  ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
};
const StarCanvas: React.FC<{f: number; mode: StarMode; layer: Layer}> = ({f, mode, layer}) => {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext('2d')!;
    ctx.clearRect(0, 0, W, H);
    drawStars(ctx, f, mode, layer);
  }, [f, mode, layer]);
  return <canvas ref={ref} width={W} height={H} style={{position: 'absolute', inset: 0, width: W, height: H}} />;
};

// ───────── 夜里的选座页（深色：星空当背景，照购票 App 的选座页）─────────
const GROUP_D: Record<G, {name: string; fill: string; tick: string}> = {
  lead: {name: '领唱', fill: V.cream, tick: V.deep},
  harmony: {name: '和声', fill: V.mid, tick: V.deep},
  chorus: {name: '合唱', fill: V.g, tick: V.cream},
};
const DSeat: React.FC<{p?: Person; fill: number; tick: number}> = ({p, fill, tick}) => {
  const G0 = p ? GROUP_D[p.g] : GROUP_D.chorus;
  return (
    <svg width={SZ} height={SZ} viewBox="0 0 56 56" style={{display: 'block', overflow: 'visible'}}>
      <rect x={2} y={2} width={52} height={52} rx={12} fill={mixc(NIGHT, V.ink, .25)} fillOpacity={.55} stroke={V.cream} strokeOpacity={.42} strokeWidth={2.6} />
      <path d="M15,45 H41" stroke={V.cream} strokeOpacity={.32} strokeWidth={2.6} strokeLinecap="round" />
      {fill > 0 && <rect x={2} y={2} width={52} height={52} rx={12} fill={G0.fill} opacity={fill} />}
      {tick > 0 && <path d="M16,28.5 L24.5,37 L40,20" fill="none" stroke={G0.tick} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - tick} />}
    </svg>
  );
};
const DTag: React.FC<{p: Person; o: number; lift: number; st?: number}> = ({p, o, lift, st = 0}) => {
  const w = tagW(p), bg = V.paper;
  return (
    <div style={{position: 'absolute', left: sx(p.c) + SZ / 2 - w / 2, top: sy(p.r) - 56 - st * STACK + lift, width: w, height: 44, opacity: o, pointerEvents: 'none'}}>
      <div style={{position: 'absolute', inset: 0, borderRadius: 22, background: bg, boxShadow: '0 6px 18px rgba(0,0,0,.35)'}} />
      <svg width={18} height={10} style={{position: 'absolute', left: w / 2 - 9, top: 43}}><path d="M0,0 H18 L9,9 Z" fill={bg} /></svg>
      {st > 0 && <div style={{position: 'absolute', left: w / 2 - 1.5, top: 50, width: 3, height: st * STACK - 4, borderRadius: 2, background: bg}} />}
      <div style={{position: 'absolute', left: 16, top: 17, width: 10, height: 10, borderRadius: 5, background: p.g === 'lead' ? WARM : GROUP_D[p.g].fill === V.mid ? V.mid : V.g}} />
      <div style={{position: 'absolute', left: 34, top: 6, ...FY(700), fontSize: 26, lineHeight: '32px', color: V.ink, whiteSpace: 'nowrap'}}>{p.name}</div>
    </div>
  );
};

export const ChorusStars: React.FC<{mode: StarMode; at?: number; clean?: boolean}> = ({mode, at, clean}) => {
  const cur = useCurrentFrame();
  const f = at ?? cur;
  const sch = SCHED[mode], falls = FALLS[mode];
  const tFull = T_FULL[mode], tGo = T_GO[mode], END = STARS_FRAMES[mode];
  const camY = camYOf(f);
  // 天被照亮：主花一下硬亮，副花各一下
  const flash = clean ? 0 : Math.min(.65, (f >= T_BURST ? Math.exp(-(f - T_BURST) / 16) : 0) * .62 + [216, 230].reduce((s, t) => s + (f >= t ? Math.exp(-(f - t) / 14) * .22 * prog(f, t, 3) : 0), 0));
  // 会场：A 页眉凝成实字后再出；B 页眉自己淡出
  const pg = mode === 'A' ? T_HOLD + 40 : T_HOLD + 56;
  const ui = (d: number, len = 24) => prog(f, pg + d, len, outE);
  const headO = mode === 'A' ? smooth(T_HOLD + 56, T_HOLD + 90, f) : smooth(T_HOLD + 50, T_HOLD + 92, f);
  const seatIn = (r: number, c: number) => ui(24 + r * 5 + Math.abs(c - 10.5) * .9, 18);
  // 落座后：座位填色打勾、周围往下压一下；满座：从舞台条往后起伏一遍
  const recent = sch.order.map((p) => ({p, t: sch.timeOf.get(p)!})).filter((x) => f >= x.t && f < x.t + 40);
  const ripple = (r: number, c: number) => recent.reduce((s, x) => {
    const P = seats[x.p], d = Math.hypot(P.c - c, (P.r - r) * 1.2);
    if (d === 0 || d > 3.2) return s;
    const t = f - x.t - d * 2.5;
    return s + (t > 0 ? Math.sin(Math.min(Math.PI, t / 4)) * Math.exp(-t / 10) * 3.4 * (1 - d / 3.4) : 0);
  }, 0);
  const wave = (r: number, c: number) => {
    const d = Math.hypot(sx(c) + SZ / 2 - 960, sy(r) - BAR.y), t = f - tFull - 6 - d / 22;
    return t > 0 ? -Math.sin(Math.min(Math.PI, t / 6)) * Math.exp(-t / 16) * 12 : 0;
  };
  const seatIdx = new Map(seats.map((p, i) => [`${p.r}-${p.c}`, i]));
  const seatedList = sch.order.filter((p) => f >= sch.timeOf.get(p)!);
  const seated = seatedList.length, full = f >= tFull;
  const btn = prog(f, tFull + 16, 18, outE), press = kf(f, [tGo - 6, tGo, tGo + 10], [0, 1, 0]);
  const bloom = prog(f, tGo + 2, END - 1 - (tGo + 2), bez(.5, 0, .4, 1));
  const barGlow = Math.max(btn * (.5 + .5 * Math.sin((f - tFull) / 9) ** 2) * .6, prog(f, tGo - 4, 10));
  const pageO = smooth(pg - 10, pg + 30, f);
  return (
    <AbsoluteFill style={{background: mixc(NIGHT, '#1d2600', .5), overflow: 'hidden'}}>
      {/* ───── 剧场和夜空（世界坐标）───── */}
      <div style={{position: 'absolute', inset: 0, transform: `translateY(${camY}px)`, transformOrigin: '960px 600px'}}>
        <Sky f={f} />
        <svg width={1920} height={2000} viewBox="0 -920 1920 2000" style={{position: 'absolute', left: 0, top: -920, opacity: flash}}>
          <defs><radialGradient id="cs-fl" cx={APEX_W.x} cy={APEX_W.y} r={1500} gradientUnits="userSpaceOnUse"><stop offset="0" stopColor={V.mid} stopOpacity={.9} /><stop offset="1" stopColor={V.mid} stopOpacity={0} /></radialGradient></defs>
          <rect x={0} y={-920} width={1920} height={2000} fill="url(#cs-fl)" />
        </svg>
        <StageScene f={f} lit={Math.min(1, flash * 1.7)} on={0} camY={camY} />
        {/* 火种升空 */}
        {f < T_BURST && (
          <svg width={1920} height={2000} viewBox="0 -920 1920 2000" style={{position: 'absolute', left: 0, top: -920, overflow: 'visible'}}>
            {(() => {
              const t = Math.max(0, f - T_LAUNCH), fuse = f < T_LAUNCH ? prog(f, 6, 40) : 1, NT = 26;
              const pts = Array.from({length: NT}, (_, j) => Math.max(0, t - j * 1.4)).map((tt) => ({x: APEX_W.x + Math.sin(tt / 6) * 3.2, y: rocketY(tt)}));
              const head = pts[0];
              // 到顶前约半秒：火种按抛体减速、镜头也停稳，画面几乎不动（拆帧查出 172–199 停顿）→ 引信烧到头，火种一闪一闪变亮、往外溅小火星，蓄力
              const pre = smooth(168, 199, f);
              return (
                <g>
                  <defs><radialGradient id="cs-rk"><stop offset="0" stopColor={WARM} stopOpacity={.7} /><stop offset="1" stopColor={WARM} stopOpacity={0} /></radialGradient></defs>
                  <circle cx={STAGE.x} cy={STAGE.y} r={60} fill="url(#cs-rk)" opacity={fuse * (.6 + .4 * Math.sin(f * .9)) * (1 - prog(f, T_LAUNCH, 30))} />
                  {t > 0 && <circle cx={head.x} cy={head.y} r={34 + 26 * pre * (.8 + .2 * Math.sin(f * 1.9))} fill="url(#cs-rk)" opacity={.9} />}
                  {pre > 0 && Array.from({length: 60}, (_, j) => {
                    const born = 170 + Math.floor(j / 2), age = f - born;
                    if (age < 0 || age > 9) return null;
                    const tb = Math.max(0, born - T_LAUNCH), a = rand(j * 7 + 811) * Math.PI * 2, v = 2.4 + 3.2 * rand(j * 7 + 812);
                    return <circle key={`p${j}`} cx={APEX_W.x + Math.sin(tb / 6) * 3.2 + Math.cos(a) * v * age} cy={rocketY(tb) + Math.sin(a) * v * age + .06 * age * age} r={3.4 * (1 - age / 14)} fill={j % 2 ? V.cream : WARM} opacity={(1 - age / 9) * .95} />;
                  })}
                  {t > 0 && pts.slice(1).map((q, j) => <line key={j} x1={pts[j].x} y1={pts[j].y} x2={q.x} y2={q.y} stroke={j < 5 ? V.cream : WARM} strokeWidth={7.5 * (1 - j / NT) + .5} strokeLinecap="round" opacity={(1 - j / NT) ** 1.4 * .95} />)}
                  <circle cx={head.x} cy={head.y} r={t > 0 ? 6.5 + 2.5 * pre * (.75 + .25 * Math.sin(f * 2.7)) : 5 + 1.5 * Math.sin(f * .9)} fill={V.cream} opacity={fuse} />
                  {Array.from({length: 18}, (_, j) => {
                    const born = j * 6, age = t - born;
                    if (age < 0 || age > 40) return null;
                    return <circle key={`s${j}`} cx={APEX_W.x + Math.sin(born / 6) * 4 + (rand(j + 300) - .5) * 2.2 * age} cy={rocketY(born) + .045 * age * age} r={2.6} fill={j % 3 ? V.cream : WARM} opacity={(1 - age / 40) * .85} />;
                  })}
                </g>
              );
            })()}
          </svg>
        )}
      </div>
      {f < T_BURST && <div style={{position: 'absolute', inset: 0}}><Corners f={f} dy={camY * 1.7} on={0} /></div>}

      {/* ───── 星（背后一层：烟花、余烬、字、星空）───── */}
      {f >= T_BURST && <StarCanvas f={f} mode={mode} layer="back" />}

      {/* ───── 选座页（深色，照 App）───── */}
      {f >= pg - 10 && (
        <div style={{position: 'absolute', inset: 0, opacity: pageO}}>
          {/* 页眉：实字（A 从星点凝成，B 自己淡出） */}
          <div style={{position: 'absolute', left: 0, width: 1920, top: 0, opacity: headO}}>
            <div style={{position: 'absolute', left: 0, width: 1920, top: 138 + (408 - 480) * .27 - 32, textAlign: 'center', ...FY(700), fontSize: 236 * .27, lineHeight: '64px', letterSpacing: '.16em', paddingLeft: '.16em', color: V.cream, textShadow: `0 0 18px ${WARM}55`}}>大合唱</div>
            <div style={{position: 'absolute', left: 0, width: 1920, top: 138 + (606 - 480) * .27 - 16, textAlign: 'center', ...FY(700), fontSize: 112 * .27, lineHeight: '32px', letterSpacing: '.12em', paddingLeft: '.12em', color: V.mid}}>旅叶知微</div>
          </div>
          <svg width={40} height={56} style={{position: 'absolute', left: 120, top: 104, opacity: ui(0)}}><path d="M28,8 L10,28 L28,48" fill="none" stroke={V.cream} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" /></svg>
          {/* 实色底：半透明的话背后的星正好透出来，像「10.27⁺·」多了个字 */}
          <div style={{position: 'absolute', right: 120, top: 110, height: 46, padding: '0 22px', borderRadius: 23, background: mixc(mixc(NIGHT, '#1d2600', .5), V.cream, .12), display: 'flex', alignItems: 'center', ...FY(700), fontSize: 26, color: V.cream, opacity: ui(0), whiteSpace: 'nowrap'}}>10.27 · 线上</div>
          {/* 图例 */}
          <div style={{position: 'absolute', left: 0, width: 1920, top: 216, display: 'flex', justifyContent: 'center', gap: 44, opacity: ui(8), transform: `translateY(${(1 - ui(8)) * 12}px)`}}>
            {([['可选', undefined], ['领唱', 'lead'], ['和声', 'harmony'], ['合唱', 'chorus']] as [string, G | undefined][]).map(([label, g]) => (
              <div key={label} style={{display: 'flex', alignItems: 'center', gap: 12}}>
                <div style={{width: 36, height: 36}}><div style={{transform: 'scale(.643)', transformOrigin: '0 0'}}><DSeat p={g ? {name: '', g, r: 0, c: 0} : undefined} fill={g ? 1 : 0} tick={g ? 1 : 0} /></div></div>
                <span style={{...FY(700), fontSize: 26, color: V.cream, whiteSpace: 'nowrap'}}>{g ? `${label} ${g === 'lead' ? CHORUS.lead.length : g === 'harmony' ? CHORUS.harmony.length : CHORUS.chorus.length}` : label}</span>
              </div>
            ))}
          </div>
          {/* 舞台条：实心弧形条，舞台的暖光往座位上铺 */}
          {(() => {
            const k = ui(14, 30), x0 = 960 - BAR.w / 2, x1 = 960 + BAR.w / 2, y0 = BAR.y, y1 = BAR.y + BAR.h;
            const d = `M${x0},${y0 + 12} Q960,${y0 - 22} ${x1},${y0 + 12} L${x1 - 26},${y1} Q960,${y1 - 26} ${x0 + 26},${y1} Z`;
            return (
              <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible', opacity: k}}>
                <defs>
                  <linearGradient id="cs-bar" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stopColor={V.deep} /><stop offset=".5" stopColor={V.g} /><stop offset="1" stopColor={V.deep} /></linearGradient>
                  <linearGradient id="cs-spill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor={WARM} stopOpacity={.32} /><stop offset="1" stopColor={WARM} stopOpacity={0} /></linearGradient>
                  <radialGradient id="cs-barglow"><stop offset="0" stopColor={WARM} stopOpacity={.75} /><stop offset="1" stopColor={WARM} stopOpacity={0} /></radialGradient>
                </defs>
                <path d={`M${x0 + 26},${y1 - 6} L${x1 - 26},${y1 - 6} L${x1 + 240},${sy(ROWS - 1) + SZ} L${x0 - 240},${sy(ROWS - 1) + SZ} Z`} fill="url(#cs-spill)" opacity={.7 + .3 * barGlow} />
                <ellipse cx={960} cy={y0 + BAR.h / 2} rx={BAR.w * .62} ry={90} fill="url(#cs-barglow)" opacity={.35 + .65 * barGlow} />
                <path d={d} fill="url(#cs-bar)" transform={`translate(0 ${(1 - k) * -14})`} />
                <path d={`M${x0 + 8},${y0 + 11} Q960,${y0 - 21} ${x1 - 8},${y0 + 11}`} fill="none" stroke={mixc(V.g, V.cream, .55 + .45 * barGlow)} strokeWidth={3} opacity={.85} />
              </svg>
            );
          })()}
          <div style={{position: 'absolute', left: 0, width: 1920, top: BAR.y + 10, textAlign: 'center', ...FY(700), fontSize: 28, letterSpacing: '.6em', paddingLeft: '.6em', color: V.cream, opacity: ui(20)}}>舞台</div>
          {/* 排号条 */}
          <div style={{position: 'absolute', left: GX - 64, top: GY - 10, width: 40, height: sy(ROWS - 1) + SZ + 10 - (GY - 10), borderRadius: 20, background: `${V.cream}14`, opacity: ui(24)}}>
            {Array.from({length: ROWS}, (_, r) => <div key={r} style={{position: 'absolute', left: 0, width: 40, top: sy(r) - (GY - 10) + 12, textAlign: 'center', ...FY(700), fontSize: 24, color: `${V.cream}99`}}>{r + 1}</div>)}
          </div>
          {/* 座位 */}
          {Array.from({length: ROWS * COLS}, (_, i) => {
            const r = Math.floor(i / COLS), c = i % COLS, k = seatIdx.get(`${r}-${c}`);
            const t0 = k === undefined ? Infinity : sch.timeOf.get(k)!, t = f - t0, inK = seatIn(r, c);
            if (inK <= 0) return null;
            const fill = k === undefined ? 0 : prog(f, t0, 5, outE), tick = k === undefined ? 0 : prog(f, t0 + 3, 9, bez(.4, 0, .2, 1));
            const pop = t >= 0 ? 1 + .16 * Math.exp(-t / 5) * Math.cos(t / 3.2) : 1;
            return (
              <div key={i} style={{position: 'absolute', left: sx(c), top: sy(r), opacity: inK, transform: `translateY(${ripple(r, c) + wave(r, c) + (1 - inK) * 18}px) scale(${pop * (.8 + .2 * inK)})`}}>
                <DSeat p={k === undefined ? undefined : seats[k]} fill={fill} tick={tick} />
              </div>
            );
          })}
          {/* 名字牌 */}
          {!clean && sch.order.map((pi) => {
            const t0 = sch.timeOf.get(pi)!, hold = sch.holdBy.get(pi)!;
            if (f < t0 || f > t0 + hold + 12) return null;
            const o = prog(f, t0 + 1, 7) * (1 - prog(f, t0 + hold, 12)), lift = 10 * (1 - prog(f, t0 + 1, 12, outE));
            return <DTag key={pi} p={seats[pi]} o={o} lift={lift} st={sch.stackBy.get(pi)} />;
          })}
          {/* 底栏：夜色半透明面板；左计数和进度，中间最近入座的标签，右边实心按钮 */}
          <div style={{position: 'absolute', left: 0, top: 912, width: 1920, height: 168, background: `${mixc(NIGHT, '#1d2600', .4)}e6`, borderTop: `2px solid ${V.cream}1c`, opacity: ui(30), transform: `translateY(${(1 - ui(30)) * 40}px)`}}>
            <div style={{position: 'absolute', left: 120, top: 26, display: 'flex', alignItems: 'baseline', gap: 12, whiteSpace: 'nowrap'}}>
              <span style={{...FY(700), fontSize: 26, color: `${V.cream}bb`}}>{full ? '全员入座' : '已入座'}</span>
              <span style={{...FY(700), fontSize: 56, lineHeight: 1, color: V.cream}}>{seated}</span>
              <span style={{...FY(700), fontSize: 30, color: `${V.cream}bb`}}>{`/ ${N}`}</span>
            </div>
            <div style={{position: 'absolute', left: 120, top: 98, width: 300, height: 8, borderRadius: 4, background: `${V.cream}26`}}>
              <div style={{width: `${(100 * seated) / N}%`, height: '100%', borderRadius: 4, background: full ? WARM : V.cream}} />
            </div>
            {!clean && (() => {
              const last = seatedList.slice(-4).reverse().map((pi) => seats[pi]);
              if (!last.length) return null;
              const tNew = sch.timeOf.get(seatedList[seatedList.length - 1])!;
              const gapPrev = seatedList.length > 1 ? tNew - sch.timeOf.get(seatedList[seatedList.length - 2])! : 10;
              const q = prog(f, tNew, Math.max(4, Math.min(10, gapPrev)), outE);
              const xs = (list: Person[]) => { let x = 1380; return list.map((p) => { x -= chipW(p); const r = x; x -= 16; return r; }); };
              const curX = xs(last.slice(0, 3)), prevX = xs(last.slice(1, 4));
              return last.map((p, j) => {
                const xNow = j < 3 ? curX[j] : (curX[2] ?? curX[curX.length - 1]) - 16 - chipW(p);
                const xWas = j === 0 ? curX[0] + 40 : prevX[j - 1];
                const x = xWas + (xNow - xWas) * q, o = j === 0 ? q : j === 3 ? 1 - q : 1;
                if (x < 500) return null;
                return (
                  <div key={seatedList[seatedList.length - 1 - j]} style={{position: 'absolute', left: x, top: 34, height: 52, padding: '0 22px', borderRadius: 26, background: `${V.cream}14`, border: `2px solid ${GROUP_D[p.g].fill}`, boxSizing: 'border-box',
                    display: 'flex', alignItems: 'center', ...FY(700), fontSize: 26, color: V.cream, whiteSpace: 'nowrap', opacity: o}}>{chipText(p)}</div>
                );
              });
            })()}
            <div style={{position: 'absolute', right: 120, top: 24, width: 340, height: 88, borderRadius: 44, transform: `scale(${1 - .05 * press})`,
              background: btn > 0 ? mixc(mixc(NIGHT, V.cream, .14), V.g, btn) : `${V.cream}1f`, display: 'flex', alignItems: 'center', justifyContent: 'center',
              boxShadow: btn > 0 ? `0 0 ${24 + 18 * Math.sin((f - tFull) / 9) ** 2}px rgba(242,209,107,${.45 * btn})` : undefined}}>
              <span style={{...FY(700), fontSize: 36, letterSpacing: '.12em', paddingLeft: '.12em', color: btn > 0 ? mixc('#9aa58a', V.cream, btn) : `${V.cream}88`}}>开始合唱</span>
            </div>
          </div>
        </div>
      )}

      {/* ───── 星（前面一层：进会场后的亮星、落下的星、落座闪光）───── */}
      {f >= T_HOLD && <StarCanvas f={f} mode={mode} layer="front" />}

      {/* 转场：舞台条的光往上、往下铺开（上下边缘各一道暖光），最后一帧正好整屏奶白 */}
      {bloom > 0 && (() => {
        const sy0 = BAR.y + BAR.h / 2, soft = 60, e = bloom, top = sy0 * (1 - e), bot = sy0 + (1080 - sy0) * e;
        return (
          <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
            <defs>
              <linearGradient id="cs-wash" gradientUnits="userSpaceOnUse" x1={0} x2={0} y1={top - soft} y2={bot + soft}>
                <stop offset="0" stopColor={V.cream} stopOpacity={0} />
                <stop offset={soft / (bot - top + soft * 2)} stopColor={V.cream} stopOpacity={1} />
                <stop offset={1 - soft / (bot - top + soft * 2)} stopColor={V.cream} stopOpacity={1} />
                <stop offset="1" stopColor={V.cream} stopOpacity={0} />
              </linearGradient>
            </defs>
            <rect x={0} y={top - soft} width={1920} height={bot - top + soft * 2} fill="url(#cs-wash)" opacity={prog(f, tGo + 2, 8, bez(.4, 0, .6, 1))} />
            {e < 1 && [top - soft * .4, bot + soft * .4].map((y, i) => <rect key={i} x={0} y={y - 4} width={1920} height={8} fill={WARM} opacity={.6 * (1 - e) * prog(f, tGo + 2, 8)} />)}
          </svg>
        );
      })()}
    </AbsoluteFill>
  );
};

/** 结尾第 0 帧用：全员入座、按钮亮着，没有名字牌和落下的星（干净的一张） */
export const ChorusStarsHall: React.FC<{mode: StarMode}> = ({mode}) => <ChorusStars mode={mode} at={STARS_FULL_FRAME[mode]} clean />;
