// 大合唱导入 · 第二轮（10-25 晚开工；方案和用户原话见共享笔记「大合唱_烟花成字方案.md」末尾「第二轮讨论定下来的」）。烟花成字 A、B 两版（ChorusStars.tsx）留着。
// 用户定的：
//   · 烟花还是烟花，星河是障眼法——烟花照真物理炸开、下垂、褪去；银河一开始就淡淡挂在天上，烟花的光褪去时它才亮起来，像是烟花留下的；
//   · 银河带斜跨上半区，中间密两边疏，只有点，亮度有长尾（少数很亮、多数很暗）；
//   · 标题从星河里显影：标题笔画附近的星河点变亮、轻轻挪一点补齐笔画——第一行大「旅叶知微」、第二行小「大合唱」；
//   · 标题最后缩成页眉；视角巧思（协调会话提的，用户：「可以试试看」）：抬头看烟花 → 低头找座位 = 往下滑页面：
//     镜头往下俯，选座页从下面升上来，星河往上走得比页面慢（远）；大标题像系统的大标题一样，一滑就收成导航栏里的小标题；
//   · 星星从星河里一颗颗落进座位（落的时候照物理）；
//   · 去掉「已入座 x / 95」计数、底下一排名字胶囊（用户：快到看不清）、「开始合唱」按钮（用户：有点儿戏）。
//     名字只在前十几位慢慢落座时弹在座位上方（看得清），后面越来越快、只亮座位不弹名字（表现人多）；
//   · 71 位（第十轮：一人一座）都坐下以后，剩下的空座一起轻轻亮起来，配一行「以及，屏幕前的你」；然后照影院开场：场灯慢慢暗下，App 界面淡出，舞台的光越来越亮、铺满整屏，接大合唱视频。
// 配乐《净善的遐歌》从原曲 27.1 秒起放（第 0 帧），重拍隔 85–86 帧：296 382 467 553 639 725 810 895 982 1068 1153 1239 1325 1410 1496 1582。
import React, {useLayoutEffect, useRef} from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {bez} from '../../lib/motion';
import {EASE, FY, V, prog, rand} from '../../travel/kit';
import {CHORUS} from '../paper/chorus';
import {mixc} from './scene';
import {BAR as BAR0, CHORUS_U, COLS, Corners, G, GX, GY as GY0, N, NIGHT, Person, STACK, STAGE, SZ, Sky, StageScene, T_LAUNCH, TILT, WARM, makeSchedule, outE, seats, sx, tagW} from './Chorus';
import {G2_LINE, G2_PTS} from './chorusGlyphs2';

const W = 1920, H = 1080;
const smooth = (a: number, b: number, x: number) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
// 第十轮（用户 58：「人数对吗？怎么感觉变少了。去掉下面滚动的那一条，舞台下移，上面的标题就可以放大一些了」）：
//   人数没错——合唱组 71 人里本来就包含全部领唱、和声（领唱 11、和声 13 都是合唱组的人），一人一座就是 71 座；显得少是因为
//   ① 图例数字按「座位颜色」数（和声 8、合唱 52），② 座位表 7 排里最后两排整排空着。现在：图例按声部真人数滚（11 / 13 / 71，
//   一位同时在两个声部的人坐下，两个数字都加一）；座位只留用得上的 5 排，排距略放宽；入座动态条去掉；整页下移 DY，页眉标题放大
const DY = 66, ROWS = 6, PITCH_R = 74;   // 第十一轮（用户：「再加一排空座位，下面反正还稍微有点空」）：5 → 6 排，整页上提 14 留出下面的字
const BAR = {...BAR0, y: BAR0.y + DY}, GY = GY0 + DY, sy = (r: number) => GY + r * PITCH_R;

// ───────── 时间轴（60 fps）─────────
const T_BURST = 200;                     // 原曲 30.4 秒：第一个渐强的顶点
const T_REVEAL = 258;                    // 整段最响的那一下：标题开始从星河里显影（中间先亮，往两边）
const T_RIPPLE = 382;                    // 重拍：亮度涟漪从中间扫出去
const T_SCROLL = 467, SCROLL_D = 86;     // 重拍：低头找座位（页面往下滑一屏），下一个重拍 553 滑完
const T_SEAT0 = 639, T_SEAT1 = 1410;
const SCHED = makeSchedule(T_SEAT0, T_SEAT1);
const T_FULL = SCHED.T_FULL;
const T_EMPTY = T_FULL + 24;             // 空座一起亮
const T_CAP = T_FULL + 46;               // 「以及，屏幕前的你」
const T_DIM = T_FULL + 172;              // 两个重拍以后：场灯暗下
const T_BLOOM = T_DIM + 40;              // 舞台的光铺开
const T_MORPH = T_DIM + 14;              // 第九轮：舞台那条屏开始补间成整屏
export const GALAXY_FRAMES = T_BLOOM + 76;
export const GALAXY_FULL_FRAME = T_CAP + 60;
const NAMED = 14;                        // 前 14 位落座时弹名字（这时候每人隔 20 帧以上，看得清）

// 镜头：暗场就开始慢慢升，烟花升空时跟上去，炸开那一帧停稳（同 A、B 两版）
const camYOf = (f: number) => TILT * prog(f, 0, T_BURST, bez(.6, .03, .42, 1));
const BURST_C = {x: 960, y: 430};
const APEX_W = {x: BURST_C.x, y: BURST_C.y - TILT};
const G_ROCKET = (2 * (STAGE.y - APEX_W.y)) / ((T_BURST - T_LAUNCH) ** 2);
const rocketY = (t: number) => STAGE.y - G_ROCKET * (T_BURST - T_LAUNCH) * t + .5 * G_ROCKET * t * t;
/** 往下滑：0 → 1（系统滚动那样先快后慢） */
const scrollE = (f: number) => bez(.3, .05, .2, 1)(Math.max(0, Math.min(1, (f - T_SCROLL) / SCROLL_D)));
const PAGE_RISE = 760;                   // 选座页从下面升上来多少
const SKY_K = .42;                       // 星河往上走的比例（比页面远，走得慢）

// ───────── 颜色和光点贴图 ─────────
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

// ───────── 烟花（真物理，同 A、B 两版：阻力和速度平方成正比 + 重力；主花炸开后悬停一会儿再下垂褪去，副花一直往下垂） ─────────
type Shell = {x: number; y: number; t0: number; n: number; v0: number; v1: number; col: number[]; main: boolean};
// 第九轮（用户 58：「烟花，它的粒子数量再增加，再增加许多倍」）：每朵花的星体数加到约 3.5 倍，单颗画小一点、淡一点（总亮度不过曝）
const SHELLS: Shell[] = [
  {x: BURST_C.x, y: BURST_C.y, t0: T_BURST, n: 3800, v0: 50, v1: 57, col: [0, 0, 1, 3], main: true},
  {x: BURST_C.x, y: BURST_C.y, t0: T_BURST + 3, n: 1500, v0: 25, v1: 31, col: [2, 3, 0], main: true},
  {x: 380, y: 300, t0: T_BURST + 16, n: 900, v0: 26, v1: 32, col: [3, 2], main: false},
  {x: 1540, y: 250, t0: T_BURST + 30, n: 900, v0: 26, v1: 32, col: [1, 0], main: false},
];
const FW_A = .55, FW_R = .72;
const SIM_END = 420, SUB = 4;
type P = {sh: number; t0: number; col: number; fr: number; ph: number; sz: number; life: number; xs: Float32Array; ys: Float32Array};
const PARTS: P[] = (() => {
  const parts: P[] = [];
  let seed = 0;
  SHELLS.forEach((S, si) => {
    for (let i = 0; i < S.n; i++, seed++) {
      const u = rand(seed * 5 + 1) * 2 - 1, phi = rand(seed * 5 + 2) * Math.PI * 2, s2 = Math.sqrt(1 - u * u);
      const sp = S.v0 + (S.v1 - S.v0) * rand(seed * 5 + 3);
      let vx = sp * s2 * Math.cos(phi), vy = sp * s2 * Math.sin(phi), x = S.x, y = S.y;
      const nf = SIM_END - S.t0;
      const xs = new Float32Array(nf + 1), ys = new Float32Array(nf + 1);
      xs[0] = x; ys[0] = y;
      for (let k = 1; k <= nf; k++) {
        for (let s = 0; s < SUB; s++) {
          const t = k - 1 + s / SUB, dt = 1 / SUB;
          // 主花：先悬停（阻力大、重力弱），40 帧后慢慢恢复下垂（真烟花的星体烧完往下落）
          const h = S.main ? smooth(16, 56, t) * (1 - .6 * smooth(70, 130, t)) : smooth(16, 40, t);
          const kd = S.main ? .0042 + (.03 - .0042) * h : .0042 + (.011 - .0042) * h;
          const g = S.main ? .12 + (.014 - .12) * h : .1 + (.05 - .1) * h;
          const v = Math.hypot(vx, vy);
          vx -= kd * v * vx * dt; vy += (g - kd * v * vy) * dt;
          x += vx * dt; y += vy * dt;
        }
        xs[k] = x; ys[k] = y;
      }
      parts.push({sh: si, t0: S.t0, col: S.col[i % S.col.length], fr: 2 + 3 * rand(seed * 5 + 4), ph: rand(seed * 7 + 9) * Math.PI * 2, sz: .75 + .5 * rand(seed * 3 + 11), life: .7 + .6 * rand(seed * 11 + 5), xs, ys});
    }
  });
  return parts;
})();
const posAt = (p: P, f: number) => {
  const t = Math.max(0, Math.min(p.xs.length - 1, f - p.t0)), k = Math.floor(t), a = t - k, k1 = Math.min(p.xs.length - 1, k + 1);
  return {x: p.xs[k] + (p.xs[k1] - p.xs[k]) * a, y: p.ys[k] + (p.ys[k1] - p.ys[k]) * a};
};

// ───────── 银河：一条斜跨上半区的带（往右上升 12°，穿过标题），横截面是高斯分布、中间密两边疏；亮度长尾（多数很暗、少数很亮） ─────────
type Star = {x: number; y: number; b: number; sz: number; fr: number; ph: number; col: number};
const BAND_ANG = (-12 * Math.PI) / 180, BAND_C = {x: 960, y: 430}, BAND_SIG = 165;
const gauss = (i: number) => { const u = Math.max(1e-6, rand(i * 2 + 1)), v = rand(i * 2 + 2); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
const GALAXY: Star[] = (() => {
  const out: Star[] = [];
  const ca = Math.cos(BAND_ANG), sa = Math.sin(BAND_ANG);
  // 第九轮（用户：「银河的星星数量也完全不够，就是各种亮度的星星应该会有很多很多」）：2600 → 11000 颗，亮度照旧长尾
  for (let i = 0; out.length < 11000 && i < 40000; i++) {
    const t = (rand(i * 7 + 31) - .5) * 2500, v = gauss(i * 5 + 17) * BAND_SIG * (1 + .25 * Math.sin(t / 260));
    const x = BAND_C.x + t * ca - v * sa, y = BAND_C.y + t * sa + v * ca;
    if (x < -20 || x > W + 20 || y < -20 || y > 900) continue;
    const r = rand(i * 7 + 33);
    out.push({x, y, b: .05 + .95 * Math.pow(r, 7), sz: .55 + .5 * rand(i * 7 + 34), fr: .6 + 1.6 * rand(i * 7 + 35), ph: rand(i * 7 + 36) * 6.28, col: [3, 3, 0, 2, 1][Math.floor(rand(i * 7 + 37) * 5)]});
  }
  return out;
})();
// 标题的点：每个笔画点在星河里有一颗「伴星」，起初离它 6–28 px、和普通星一样暗；显影时挪到笔画上、变亮
const NG = G2_PTS.length / 2;
const GLY = Array.from({length: NG}, (_, j) => {
  const tx = G2_PTS[j * 2], ty = G2_PTS[j * 2 + 1], a = rand(j * 3 + 701) * 6.28, d = 6 + 22 * rand(j * 3 + 702);
  const ts = T_REVEAL + 40 * Math.min(1, Math.abs(tx - 960) / 460) + 14 * rand(j * 3 + 703);
  return {tx, ty, x0: tx + Math.cos(a) * d, y0: ty + Math.sin(a) * d, b0: .08 + .2 * rand(j * 3 + 704), ts, line: G2_LINE[j], fr: 1 + 2 * rand(j + 9), ph: rand(j + 19) * 6.28};
});
/** 页眉（导航栏里的小标题）：两行整体缩到 0.27，第一行中心 y 112 */
const HEAD_K = .42, HEAD_Y = 136, LINE0_Y = 392;
const headOf = (x: number, y: number) => ({x: 960 + (x - 960) * HEAD_K, y: HEAD_Y + (y - LINE0_Y) * HEAD_K});

// N 颗亮星（第九轮去重以后 71 位）：滑完以后在舞台条上方那一带天上（让开页眉），挑最亮的，彼此隔开 ≥ 44 px
const SKY_SHIFT = PAGE_RISE * SKY_K;
const BRIGHT: number[] = (() => {
  const cand = GALAXY.map((s, i) => ({i, x: s.x, y: s.y - SKY_SHIFT, b: s.b}))
    .filter((c) => c.x > 340 && c.x < 1580 && c.y > 40 && c.y < BAR.y - 30 && !(Math.abs(c.x - 960) < 360 && c.y < 255))
    .sort((a, b) => b.b - a.b);
  // 隔不开就把间距一点点放小，保证正好 N 颗
  let out: typeof cand = [];
  for (let gap = 44; out.length < N && gap > 4; gap -= 4) {
    out = [];
    for (const c of cand) { if (out.length >= N) break; if (out.every((o) => (o.x - c.x) ** 2 + (o.y - c.y) ** 2 > gap * gap)) out.push(c); }
  }
  return out.map((o) => o.i);
})();
const BRIGHT_SET = new Set(BRIGHT);
/** 第九轮（用户：「后面的星河既不够闪耀，也不够动态，你可以把它再做的炫酷很多」）：选座以后星河活起来——
 *  闪烁加深、一道亮光沿着星河一遍遍扫过去、星点轻轻漂、带子上几团很淡的星云雾起伏，天上不时划过流星（避开正上方的页眉） */
const BAND_CA = Math.cos(BAND_ANG), BAND_SA = Math.sin(BAND_ANG);
const SHOOT = Array.from({length: 16}, (_, j) => {
  const left = rand(j * 5 + 905) < .5, a = ((left ? 152 : 28) + (rand(j * 5 + 904) - .5) * 18) * Math.PI / 180;
  return {t0: T_SCROLL + SCROLL_D + 30 + j * 46 + Math.floor(rand(j * 5 + 901) * 20), x: left ? 1340 + rand(j * 5 + 902) * 420 : 180 + rand(j * 5 + 902) * 420,
    y: 30 + rand(j * 5 + 903) * 170, a, len: 230 + 130 * rand(j * 5 + 906), d: 22 + Math.floor(rand(j * 5 + 907) * 10)};
});

// ───────── 落座：亮星和座位都按横坐标排、一一对应（落向正下方附近），竖直一维积分：先轻轻一弹，重力 + 速度平方阻力 ─────────
type Fall = {g: number; land: number; ys: Float32Array; x0: number; y0: number; x1: number; y1: number; z: number; sway: number};
const FALLS: Fall[] = (() => {
  const out: Fall[] = [];
  const seatsByX = [...SCHED.order].sort((a, b) => seats[a].c - seats[b].c || seats[a].r - seats[b].r);
  const starsByX = [...BRIGHT].sort((a, b) => GALAXY[a].x - GALAXY[b].x);
  const pair = new Map(seatsByX.map((pi, i) => [pi, starsByX[i]]));
  SCHED.order.forEach((pi) => {
    const P = seats[pi], x1 = sx(P.c) + SZ / 2, y1 = sy(P.r) + SZ / 2, g = pair.get(pi)!, s = GALAXY[g];
    const r = (n: number) => rand(pi * 17 + n);
    const gr = .38 + .2 * r(1), vt = 17 + 7 * r(2), kd = gr / (vt * vt);
    let y = s.y - SKY_SHIFT, vy = -(3 + 3 * r(3));
    const ys: number[] = [y];
    for (let fr = 0; fr < 400 && !(vy > 0 && y >= y1); fr++) {
      for (let k = 0; k < 4; k++) { vy += (gr - kd * Math.abs(vy) * vy) / 4; y += vy / 4; }
      ys.push(Math.min(y, y1 + 40));
    }
    const n = ys.length - 1, over = ys[n] - y1;
    out.push({g, land: SCHED.timeOf.get(pi)!, ys: Float32Array.from(ys, (v, i) => v - over * (i / n) ** 2), x0: s.x, y0: s.y - SKY_SHIFT, x1, y1, z: .7 + .75 * r(4), sway: (r(5) - .5) * 70});
  });
  return out;
})();
const FALL_OF = new Map(FALLS.map((F) => [F.g, F]));
const fallPos = (F: Fall, f: number) => {
  const n = F.ys.length - 1, t0 = F.land - n, t = Math.max(0, Math.min(n, f - t0)), k = Math.floor(t), a = t - k;
  const y = F.ys[k] + (F.ys[Math.min(n, k + 1)] - F.ys[k]) * a, u = t / n;
  const hx = (1 - Math.exp(-2.2 * u)) / (1 - Math.exp(-2.2));
  return {x: F.x0 + (F.x1 - F.x0) * hx + F.sway * Math.sin(Math.PI * u), y, u};
};

// ───────── 画（canvas，加法混合）：back = 烟花、星河、标题；front = 落下的星和落座闪光 ─────────
const springStep = (t: number, dur: number) => {
  if (t <= 0) return 0;
  const z = .8, wd = Math.PI / (dur * .9), wn = wd / Math.sqrt(1 - z * z);
  return 1 - Math.exp(-z * wn * t) * (Math.cos(wd * t) + ((z * wn) / wd) * Math.sin(wd * t));
};
const draw = (ctx: CanvasRenderingContext2D, f: number, layer: 'back' | 'front') => {
  const spr = sprites();
  ctx.globalCompositeOperation = 'lighter';
  const dot = (x: number, y: number, r: number, a: number, c: number) => {
    if (a <= .003 || r <= .2 || y < -60 || y > H + 60) return;
    ctx.globalAlpha = Math.min(1, a); ctx.drawImage(spr[c], x - r, y - r, r * 2, r * 2);
  };
  const e = scrollE(f), skyDy = -SKY_SHIFT * e;
  if (layer === 'back') {
    // 烟花：炸开后头 30 帧画彗星尾巴；主花悬停后下垂、余烬慢慢淡掉（障眼法：它淡掉的时候星河亮起来）
    PARTS.forEach((p) => {
      const t = f - p.t0;
      if (t < 0 || t > SIM_END - p.t0) return;
      const main = SHELLS[p.sh].main;
      const fade = main ? 1 - smooth(T_REVEAL - 30, T_REVEAL + 90 * p.life, f) : 1 - smooth(50, 50 + 50 * p.life, t);
      if (fade <= 0) return;
      const pos = posAt(p, f), hot = Math.exp(-t / 10);
      const tw = t > 14 ? .55 + .45 * (.5 + .5 * Math.sin((2 * Math.PI * f * p.fr) / 60 + p.ph)) : 1;
      const a = fade * (.62 + .25 * hot) * tw * (main ? .3 + .7 * smooth(0, 12, t) : 1);
      if (t < 30) {
        ctx.lineCap = 'round';
        for (let j = 1; j <= 4; j++) {
          const q0 = posAt(p, f - (j - 1) * 1.3), q1 = posAt(p, f - j * 1.3);
          ctx.globalAlpha = a * FW_A * (1 - j / 5) * .6 * (1 - t / 30);
          ctx.strokeStyle = COLORS[p.col]; ctx.lineWidth = (3.2 - j * .5) * p.sz;
          ctx.beginPath(); ctx.moveTo(q0.x, q0.y); ctx.lineTo(q1.x, q1.y); ctx.stroke();
        }
      }
      dot(pos.x, pos.y, (7 + 3 * hot) * FW_R * p.sz * (1 - .25 * (1 - fade)), a * FW_A, t < 8 ? 3 : p.col);
    });
    // 星河：炸开前就有、极淡（被烟花的光盖住看不出来），烟花褪去时亮起来；滑页面时往上走（比页面慢）
    const gv = .16 * smooth(T_BURST - 20, T_BURST + 10, f) + .84 * smooth(T_BURST + 40, T_REVEAL + 80, f);
    // 炸开那一下的涟漪：星按离炸点的远近晚一点跳一下
    const live = smooth(T_SCROLL + SCROLL_D - 20, T_SCROLL + SCROLL_D + 40, f) * (1 - smooth(T_DIM, T_DIM + 40, f));
    const wpos = ((f - T_SCROLL) * 12) % 3600 - 1200;
    if (live > 0) {
      // 星云雾：沿带子九团很淡的大光晕
      for (let j = 0; j < 9; j++) {
        const t = -1100 + j * 275 + 40 * Math.sin(f / 300 + j);
        dot(BAND_C.x + t * BAND_CA, BAND_C.y + t * BAND_SA + skyDy, 250 + 60 * Math.sin(f / 240 + j * 1.7), live * .085 * (.7 + .3 * Math.sin(f / 150 + j)), j % 2 ? 2 : 3);
      }
      // 流星：一道带渐隐尾巴的亮线 + 亮头
      SHOOT.forEach((S) => {
        const q = (f - S.t0) / S.d;
        if (q < 0 || q > 1) return;
        const hx = S.x + Math.cos(S.a) * S.len * 1.6 * q, hy = S.y + Math.sin(S.a) * S.len * 1.6 * q, L = S.len * Math.min(1, q * 2.2);
        const tx = hx - Math.cos(S.a) * L, ty = hy - Math.sin(S.a) * L, al = live * Math.sin(Math.PI * q);
        const gr = ctx.createLinearGradient(tx, ty, hx, hy);
        gr.addColorStop(0, 'rgba(244,250,226,0)'); gr.addColorStop(1, 'rgba(255,252,236,.95)');
        ctx.globalAlpha = al; ctx.strokeStyle = gr; ctx.lineWidth = 3.2; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(hx, hy); ctx.stroke();
        dot(hx, hy, 16, al, 0);
      });
    }
    GALAXY.forEach((s, i) => {
      if (BRIGHT_SET.has(i) && FALL_OF.has(i) && f >= FALL_OF.get(i)!.land - (FALL_OF.get(i)!.ys.length - 1)) return;
      const twA = .45 + .35 * live, tw = (1 - twA) + twA * (.5 + .5 * Math.sin((2 * Math.PI * f * s.fr * (1 + .6 * live)) / 60 + s.ph)) * 2 - twA;
      const u = (s.x - BAND_C.x) * BAND_CA + (s.y - BAND_C.y) * BAND_SA, sweep = live * Math.exp(-(((u - wpos) / 170) ** 2));
      const drift = BRIGHT_SET.has(i) ? 0 : live;
      const ddx = drift * 6 * Math.sin(f / 170 + s.ph), ddy = drift * 3 * Math.cos(f / 210 + s.ph * 1.3);
      const d = Math.hypot(s.x - BURST_C.x, s.y - BURST_C.y), tb = f - T_BURST - d / 30;
      const bump = tb > 0 ? Math.sin(Math.min(Math.PI, tb / 6)) * Math.exp(-tb / 16) * .8 : 0;
      // 亮星：滑页面时亮起来（要落座的那 95 颗），其余星在页面升上来后压暗一点（页面后面的天）
      const br = BRIGHT_SET.has(i) ? Math.max(s.b, .55 * smooth(T_SCROLL + 40, T_SEAT0 - 20, f) + s.b) : s.b * (1 - .35 * e);
      // 页面升上来以后，舞台条以下（座位区）的星淡掉：那里是页面，不是天
      const below = BRIGHT_SET.has(i) ? 0 : e * smooth(BAR.y - 60, BAR.y + 80, s.y + skyDy);
      dot(s.x + ddx, s.y + skyDy + ddy, (2.2 + 5.5 * br) * s.sz * (1 + bump + .45 * sweep), gv * (.12 + .88 * br) * (.7 + .3 * tw) * (1 + bump + 1.6 * sweep) * (1 - .85 * below), s.col);
    });
    // 标题：伴星挪到笔画上、变亮（中间先、往两边）→ 涟漪 → 滑页面时收进导航栏、凝成实字后星点淡掉
    const ripple = (x: number) => { const r = (f - T_RIPPLE) * 15; return f > T_RIPPLE - 4 && f < T_SCROLL ? .9 * Math.exp(-(((Math.abs(x - 960) - r) / 80) ** 2)) : 0; };
    GLY.forEach((g) => {
      const k = springStep(f - g.ts, 46), lit = smooth(g.ts - 6, g.ts + 30, f);
      let x = g.x0 + (g.tx - g.x0) * k, y = g.y0 + (g.ty - g.y0) * k;
      const big = g.line === 0;
      let r = (2.4 + 5.5 * g.b0) + ((big ? 10 : 8) - (2.4 + 5.5 * g.b0)) * lit, a = gv * (.18 + .82 * g.b0) + (.95 - gv * (.18 + .82 * g.b0)) * lit;
      if (e > 0) {
        const st = Math.abs(g.tx - 960) / 460 * .18, ee = Math.max(0, Math.min(1, (e - st) / (1 - st))), h = headOf(g.tx, g.ty);
        const arc = Math.sin(Math.PI * ee) * 30;
        x = x + (h.x - x) * ee; y = y + (h.y - y) * ee - arc;
        r *= 1 - .6 * ee;
        a *= 1 - smooth(T_SCROLL + SCROLL_D * .7, T_SCROLL + SCROLL_D + 20, f);
      }
      const tw = .85 + .15 * Math.sin((2 * Math.PI * f * g.fr) / 60 + g.ph);
      dot(x, y, r * (1 + .5 * ripple(x)), a * tw * (1 + ripple(x)), big ? 0 : 2);
    });
  } else {
    FALLS.forEach((Fl) => {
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
        const q = (f - Fl.land) / 16;
        dot(Fl.x1, Fl.y1, 30 + 50 * q, (1 - q) * .9, 0);
      }
    });
  }
  ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
};
const Canvas: React.FC<{f: number; layer: 'back' | 'front'}> = ({f, layer}) => {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext('2d')!;
    ctx.clearRect(0, 0, W, H);
    draw(ctx, f, layer);
  }, [f, layer]);
  return <canvas ref={ref} width={W} height={H} style={{position: 'absolute', inset: 0, width: W, height: H}} />;
};

// ───────── 夜里的选座页（同 A、B 两版的深色页，去掉底栏） ─────────
const GROUP_D: Record<G, {name: string; fill: string; tick: string}> = {
  lead: {name: '领唱', fill: V.cream, tick: V.deep},
  harmony: {name: '和声', fill: V.mid, tick: V.deep},
  chorus: {name: '合唱', fill: V.g, tick: V.cream},
};
const DSeat: React.FC<{p?: Person; fill: number; tick: number; glow?: number}> = ({p, fill, tick, glow = 0}) => {
  const G0 = p ? GROUP_D[p.g] : GROUP_D.chorus;
  return (
    <svg width={SZ} height={SZ} viewBox="0 0 56 56" style={{display: 'block', overflow: 'visible'}}>
      <rect x={2} y={2} width={52} height={52} rx={12} fill={mixc(NIGHT, V.ink, .25)} fillOpacity={.55} stroke={V.cream} strokeOpacity={.42 + .5 * glow} strokeWidth={2.6} />
      <path d="M15,45 H41" stroke={V.cream} strokeOpacity={.32} strokeWidth={2.6} strokeLinecap="round" />
      {glow > 0 && <rect x={2} y={2} width={52} height={52} rx={12} fill={WARM} opacity={.4 * glow} />}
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

/** 图例旁的人数：每坐下一位，他所在的声部数字往上滚一格（第九轮，用户：「可以做成滚动的，进入了几个右边这个数字就有一些小小的滚动效果」）；
 *  第十轮：按声部真人数（同时在两个声部的人两边都算），最后是领唱 11、和声 13、合唱 71 */
const GROUP_TIMES: Record<G, number[]> = (() => {
  const out: Record<G, number[]> = {lead: [], harmony: [], chorus: []};
  SCHED.order.forEach((pi) => (Object.keys(out) as G[]).forEach((g) => { if (CHORUS[g].includes(seats[pi].name)) out[g].push(SCHED.timeOf.get(pi)!); }));
  (Object.keys(out) as G[]).forEach((g) => out[g].sort((a, b) => a - b));
  return out;
})();
const RollNum: React.FC<{f: number; g: G}> = ({f, g}) => {
  const ts = GROUP_TIMES[g], n = ts.filter((t) => t <= f).length, tc = n ? ts[n - 1] : -999, r = prog(f, tc, 9, outE);
  const st = (o: number, dy: number): React.CSSProperties => ({position: 'absolute', left: 0, top: 0, width: '100%', textAlign: 'center', transform: `translateY(${dy}px)`, opacity: o});
  return (
    <span style={{position: 'relative', display: 'inline-block', width: 40, height: 30, overflow: 'hidden', ...FY(700), fontSize: 26, lineHeight: '30px', color: V.cream}}>
      {n > 0 && r < 1 && <span style={st(1 - r, -26 * r)}>{n - 1}</span>}
      <span style={st(n > 0 ? r : 1, 26 * (1 - (n > 0 ? r : 1)))}>{n}</span>
    </span>
  );
};
export const ChorusGalaxy: React.FC<{at?: number; clean?: boolean}> = ({at, clean}) => {
  const cur = useCurrentFrame();
  const f = at ?? cur;
  const sch = SCHED;
  const camY = camYOf(f);
  const e = scrollE(f);
  const flash = clean ? 0 : Math.min(.65, (f >= T_BURST ? Math.exp(-(f - T_BURST) / 16) : 0) * .62 + [216, 230].reduce((s, t) => s + (f >= t ? Math.exp(-(f - t) / 14) * .22 * prog(f, t, 3) : 0), 0));
  const ui = (d: number, len = 24) => prog(f, T_SCROLL + 30 + d, len, outE);
  const headO = smooth(T_SCROLL + SCROLL_D * .72, T_SCROLL + SCROLL_D + 14, f);
  const recent = sch.order.map((p) => ({p, t: sch.timeOf.get(p)!})).filter((x) => f >= x.t && f < x.t + 40);
  const ripple = (r: number, c: number) => recent.reduce((s, x) => {
    const P = seats[x.p], d = Math.hypot(P.c - c, (P.r - r) * 1.2);
    if (d === 0 || d > 3.2) return s;
    const t = f - x.t - d * 2.5;
    return s + (t > 0 ? Math.sin(Math.min(Math.PI, t / 4)) * Math.exp(-t / 10) * 3.4 * (1 - d / 3.4) : 0);
  }, 0);
  const wave = (r: number, c: number) => {
    const d = Math.hypot(sx(c) + SZ / 2 - 960, sy(r) - BAR.y), t = f - T_FULL - 6 - d / 22;
    return t > 0 ? -Math.sin(Math.min(Math.PI, t / 6)) * Math.exp(-t / 16) * 12 : 0;
  };
  const seatIdx = new Map(seats.map((p, i) => [`${p.r}-${p.c}`, i]));
  // 影院开场：场灯暗下（页面压暗、界面淡出），舞台条越来越亮，光往上下铺开，最后一帧整屏奶白
  const dim = smooth(T_DIM, T_DIM + 50, f);
  const barGlow = Math.max(smooth(T_DIM - 10, T_BLOOM, f), .25 * smooth(T_FULL, T_FULL + 30, f));
  const bloom = prog(f, T_BLOOM, GALAXY_FRAMES - 1 - T_BLOOM, bez(.5, 0, .4, 1));
  const pageY = PAGE_RISE * (1 - e);
  return (
    <AbsoluteFill style={{background: mixc(NIGHT, '#1d2600', .5), overflow: 'hidden'}}>
      {/* ───── 剧场和夜空（世界坐标；滑页面时一起往上走，和星河一样远）───── */}
      <div style={{position: 'absolute', inset: 0, transform: `translateY(${camY - SKY_SHIFT * e}px)`, transformOrigin: '960px 600px', opacity: 1 - .55 * e}}>
        <Sky f={f} />
        <svg width={1920} height={2000} viewBox="0 -920 1920 2000" style={{position: 'absolute', left: 0, top: -920, opacity: flash}}>
          <defs><radialGradient id="cg-fl" cx={APEX_W.x} cy={APEX_W.y} r={1500} gradientUnits="userSpaceOnUse"><stop offset="0" stopColor={V.mid} stopOpacity={.9} /><stop offset="1" stopColor={V.mid} stopOpacity={0} /></radialGradient></defs>
          <rect x={0} y={-920} width={1920} height={2000} fill="url(#cg-fl)" />
        </svg>
        <StageScene f={f} lit={Math.min(1, flash * 1.7)} on={0} camY={camY} />
        {f < T_BURST && (
          <svg width={1920} height={2000} viewBox="0 -920 1920 2000" style={{position: 'absolute', left: 0, top: -920, overflow: 'visible'}}>
            {(() => {
              const t = Math.max(0, f - T_LAUNCH), fuse = f < T_LAUNCH ? prog(f, 6, 40) : 1, NT = 26;
              const pts = Array.from({length: NT}, (_, j) => Math.max(0, t - j * 1.4)).map((tt) => ({x: APEX_W.x + Math.sin(tt / 6) * 3.2, y: rocketY(tt)}));
              const head = pts[0], pre = smooth(168, 199, f);
              return (
                <g>
                  <defs><radialGradient id="cg-rk"><stop offset="0" stopColor={WARM} stopOpacity={.7} /><stop offset="1" stopColor={WARM} stopOpacity={0} /></radialGradient></defs>
                  <circle cx={STAGE.x} cy={STAGE.y} r={60} fill="url(#cg-rk)" opacity={fuse * (.6 + .4 * Math.sin(f * .9)) * (1 - prog(f, T_LAUNCH, 30))} />
                  {t > 0 && <circle cx={head.x} cy={head.y} r={34 + 26 * pre * (.8 + .2 * Math.sin(f * 1.9))} fill="url(#cg-rk)" opacity={.9} />}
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
      {/* 接《人是猫》（第七轮：57 收卡去掉，用户要别的转场）：节目最后一帧是全黑的——黑场里先亮起一点引信的火种，剧场再从黑里慢慢显出来 */}
      {f < 48 && (
        <>
          <AbsoluteFill style={{background: '#000', opacity: 1 - smooth(10, 46, f)}} />
          <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
            <defs><radialGradient id="cg-spark"><stop offset="0" stopColor={V.cream} stopOpacity={1} /><stop offset=".25" stopColor={WARM} stopOpacity={.7} /><stop offset="1" stopColor={WARM} stopOpacity={0} /></radialGradient></defs>
            <circle cx={STAGE.x} cy={STAGE.y} r={22 + 6 * Math.sin(f * .9)} fill="url(#cg-spark)" opacity={smooth(2, 12, f) * (1 - smooth(30, 48, f))} />
          </svg>
        </>
      )}

      {/* ───── 星（烟花、星河、标题）───── */}
      {f >= T_BURST - 20 && <Canvas f={f} layer="back" />}

      {/* ───── 选座页：低头的时候从下面升上来 ───── */}
      {f >= T_SCROLL && (
        <div style={{position: 'absolute', inset: 0, filter: dim > 0 ? `brightness(${1 - .62 * dim})` : undefined, opacity: 1 - .55 * dim}}>
          <div style={{position: 'absolute', inset: 0, transform: `translateY(${pageY}px)`}}>
            {/* 舞台条：实心弧形条，舞台的暖光往座位上铺；开场时越来越亮 */}
            {(() => {
              const x0 = 960 - BAR.w / 2, x1 = 960 + BAR.w / 2, y0 = BAR.y, y1 = BAR.y + BAR.h;
              const d = `M${x0},${y0 + 12} Q960,${y0 - 22} ${x1},${y0 + 12} L${x1 - 26},${y1} Q960,${y1 - 26} ${x0 + 26},${y1} Z`;
              return (
                <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
                  <defs>
                    <linearGradient id="cg-bar" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stopColor={V.deep} /><stop offset=".5" stopColor={V.g} /><stop offset="1" stopColor={V.deep} /></linearGradient>
                    <linearGradient id="cg-spill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor={WARM} stopOpacity={.32} /><stop offset="1" stopColor={WARM} stopOpacity={0} /></linearGradient>
                  </defs>
                  <path d={`M${x0 + 26},${y1 - 6} L${x1 - 26},${y1 - 6} L${x1 + 240},${sy(ROWS - 1) + SZ} L${x0 - 240},${sy(ROWS - 1) + SZ} Z`} fill="url(#cg-spill)" opacity={.7 + .3 * barGlow} />
                  <path d={d} fill="url(#cg-bar)" />
                  <path d={`M${x0 + 8},${y0 + 11} Q960,${y0 - 21} ${x1 - 8},${y0 + 11}`} fill="none" stroke={mixc(V.g, V.cream, .55 + .45 * barGlow)} strokeWidth={3} opacity={.85} />
                </svg>
              );
            })()}
            <div style={{position: 'absolute', left: 0, width: 1920, top: BAR.y + 10, textAlign: 'center', ...FY(700), fontSize: 28, letterSpacing: '.6em', paddingLeft: '.6em', color: V.cream}}>舞台</div>
            {/* 图例 */}
            <div style={{position: 'absolute', left: 0, width: 1920, top: 276, display: 'flex', justifyContent: 'center', gap: 44}}>
              {([['可选', undefined], ['领唱', 'lead'], ['和声', 'harmony'], ['合唱', 'chorus']] as [string, G | undefined][]).map(([label, g]) => (
                <div key={label} style={{display: 'flex', alignItems: 'center', gap: 12}}>
                  <div style={{width: 36, height: 36}}><div style={{transform: 'scale(.643)', transformOrigin: '0 0'}}><DSeat p={g ? {name: '', g, r: 0, c: 0} : undefined} fill={g ? 1 : 0} tick={g ? 1 : 0} /></div></div>
                  <span style={{...FY(700), fontSize: 26, color: V.cream, whiteSpace: 'nowrap'}}>{label}</span>
                  {g && <RollNum f={f} g={g} />}
                </div>
              ))}
            </div>
            {/* 排号条 */}
            <div style={{position: 'absolute', left: GX - 64, top: GY - 10, width: 40, height: sy(ROWS - 1) + SZ + 10 - (GY - 10), borderRadius: 20, background: `${V.cream}14`}}>
              {Array.from({length: ROWS}, (_, r) => <div key={r} style={{position: 'absolute', left: 0, width: 40, top: sy(r) - (GY - 10) + 12, textAlign: 'center', ...FY(700), fontSize: 24, color: `${V.cream}99`}}>{r + 1}</div>)}
            </div>
            {/* 座位：落座的填色打勾、周围往下压一下；满座后从舞台往后起伏一遍；剩下的空座一起轻轻亮起来（屏幕前的你） */}
            {Array.from({length: ROWS * COLS}, (_, i) => {
              const r = Math.floor(i / COLS), c = i % COLS, k = seatIdx.get(`${r}-${c}`);
              const t0 = k === undefined ? Infinity : sch.timeOf.get(k)!, t = f - t0;
              const fill = k === undefined ? 0 : prog(f, t0, 5, outE), tick = k === undefined ? 0 : prog(f, t0 + 3, 9, bez(.4, 0, .2, 1));
              const pop = t >= 0 ? 1 + .16 * Math.exp(-t / 5) * Math.cos(t / 3.2) : 1;
              const dS = Math.hypot(sx(c) + SZ / 2 - 960, sy(r) - BAR.y);
              const glow = k === undefined ? smooth(T_EMPTY + dS / 30, T_EMPTY + dS / 30 + 26, f) * (.75 + .25 * Math.sin((f - T_EMPTY) / 14 + c * .7)) : 0;
              return (
                <div key={i} style={{position: 'absolute', left: sx(c), top: sy(r), transform: `translateY(${ripple(r, c) + wave(r, c)}px) scale(${pop})`}}>
                  <DSeat p={k === undefined ? undefined : seats[k]} fill={fill} tick={tick} glow={glow} />
                </div>
              );
            })}
            {/* 名字牌。第十二轮（用户：「58 的后入座的名字似乎又丢失了」——上一轮按要求去掉了底下的滚动名字条，第 15 位以后就没地方显示了）：
                71 位每人落座都弹名字牌，和前面那种效果一样。前 14 位每人停 70 帧以上；后面入座快（约 8 帧一位），牌子按时间表的停留（46–90 帧）收，
                时间表排顺序时已经让新牌子不压在还挂着的牌子和座位上，挤不开就往上叠一层 */}
            {!clean && sch.order.map((pi, k) => {
              const t0 = sch.timeOf.get(pi)!, hold = k < NAMED ? Math.max(70, sch.holdBy.get(pi)!) : sch.holdBy.get(pi)!;
              if (f < t0 || f > t0 + hold + 12) return null;
              const o = prog(f, t0 + 1, 7) * (1 - prog(f, t0 + hold, 12)), lift = 10 * (1 - prog(f, t0 + 1, 12, outE));
              return <DTag key={pi} p={seats[pi]} o={o} lift={lift} st={sch.stackBy.get(pi)} />;
            })}
            {/* 以及，屏幕前的你。第十一轮（用户：「这句话可以加微特效（克制一些）」）：字一个接一个从虚到实浮上来（每字晚 4 帧），
                全部到位以后一道很淡的暖光从左往右扫过一次，之后光晕极慢地呼吸 */}
            {(() => {
              const chars = [...'以及，屏幕前的你'], sweep = prog(f, T_CAP + chars.length * 4 + 14, 46, EASE.sineInOut);
              const breathe = .55 + .25 * Math.sin((f - T_CAP) / 40) * smooth(T_CAP + 60, T_CAP + 120, f);
              return (
                <div style={{position: 'absolute', left: 0, width: 1920, top: sy(ROWS - 1) + SZ + 50, display: 'flex', justifyContent: 'center', ...FY(700), fontSize: 40, letterSpacing: '.18em', paddingLeft: '.18em'}}>
                  {chars.map((ch, i) => {
                    const o = smooth(T_CAP + i * 4, T_CAP + i * 4 + 22, f), x = (i + .5) / chars.length;
                    const lit = sweep > 0 && sweep < 1 ? Math.max(0, 1 - Math.abs(x - sweep) * 5) : 0;
                    return <span key={i} style={{display: 'inline-block', opacity: o, transform: `translateY(${(1 - o) * 12}px)`, filter: o < 1 ? `blur(${(1 - o) * 5}px)` : undefined,
                      color: mixc(V.cream, '#fffbe8', lit), textShadow: `0 0 ${18 + 14 * lit}px ${WARM}${Math.round(255 * Math.min(1, breathe * .35 + lit * .5)).toString(16).padStart(2, '0')}`}}>{ch}</span>;
                  })}
                </div>
              );
            })()}
          </div>
          {/* 导航栏（不跟页面走）：返回、标题（星点收进来以后凝成实字）、场次 */}
          <div style={{position: 'absolute', left: 0, width: 1920, top: 0, opacity: headO}}>
            <div style={{position: 'absolute', left: 0, width: 1920, top: HEAD_Y - 30, textAlign: 'center', ...FY(700), fontSize: 210 * HEAD_K, lineHeight: '60px', letterSpacing: '.12em', paddingLeft: '.12em', color: V.cream, textShadow: `0 0 18px ${WARM}55`}}>旅叶知微</div>
            <div style={{position: 'absolute', left: 0, width: 1920, top: HEAD_Y + (580 - LINE0_Y) * HEAD_K - 15, textAlign: 'center', ...FY(700), fontSize: 96 * HEAD_K, lineHeight: '30px', letterSpacing: '.3em', paddingLeft: '.3em', color: V.mid}}>大合唱</div>
          </div>
          <svg width={40} height={56} style={{position: 'absolute', left: 120, top: HEAD_Y - 28, opacity: ui(20)}}><path d="M28,8 L10,28 L28,48" fill="none" stroke={V.cream} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" /></svg>
          {/* 第九轮（用户：「右上角的 10.27 线上是要删掉，换成三个点、或者分享按钮之类的都会更好一点」） */}
          <div style={{position: 'absolute', right: 120, top: HEAD_Y - 23, width: 84, height: 46, borderRadius: 23, background: mixc(mixc(NIGHT, '#1d2600', .5), V.cream, .12), display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 9, opacity: ui(20)}}>
            {[0, 1, 2].map((i) => <div key={i} style={{width: 9, height: 9, borderRadius: 5, background: V.cream}} />)}
          </div>
          {/* 主屏幕小白条（用户：「下面反而可以加一个那种导航条……home screen bar」） */}
          <div style={{position: 'absolute', left: 960 - 140, top: 1080 - 30, width: 280, height: 10, borderRadius: 5, background: V.cream, opacity: .78 * ui(20)}} />
        </div>
      )}

      {/* ───── 落下的星、落座闪光 ───── */}
      {f >= T_SEAT0 - 120 && <Canvas f={f} layer="front" />}

      {/* 第九轮（用户：全员入座后的转场「就像是屏幕突然裂开了一条缝……你想要把舞台下面那块屏幕给做成一个转场元素的话，你应该也要把补间给做好」）：
          场灯暗下以后，舞台那条弧形屏亮起来，形状平滑地补间成整块屏幕——左右往外伸、上下拉开、弧度收平、两头的斜角收直——一直铺满整屏，最后一帧整屏奶白（接大合唱视频） */}
      {f >= T_MORPH && (() => {
        const u = bez(.55, 0, .22, 1)(prog(f, T_MORPH, GALAXY_FRAMES - 1 - T_MORPH)), L = (a: number, b: number) => a + (b - a) * u;
        const x0 = L(960 - BAR.w / 2, -80), x1 = L(960 + BAR.w / 2, 2000), y0 = L(BAR.y, -80), y1 = L(BAR.y + BAR.h, 1160);
        const cv = 22 * (1 - u), lip = 12 * (1 - u), tp = 26 * (1 - u);
        const d = `M${x0},${y0 + lip} Q960,${y0 - cv} ${x1},${y0 + lip} L${x1 - tp},${y1} Q960,${y1 - tp} ${x0 + tp},${y1} Z`;
        const on = prog(f, T_MORPH, 10), lit = Math.pow(u, .55);
        return (
          <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
            <defs>
              <linearGradient id="cg-bar2" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stopColor={V.deep} /><stop offset=".5" stopColor={V.g} /><stop offset="1" stopColor={V.deep} /></linearGradient>
              <filter id="cg-glow" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation={30} /></filter>
            </defs>
            <path d={d} fill={WARM} opacity={on * .55 * (1 - u)} filter="url(#cg-glow)" />
            <path d={d} fill="url(#cg-bar2)" opacity={on} />
            <path d={d} fill={V.cream} opacity={on * lit} />
            <path d={`M${x0 + 8},${y0 + lip - 1} Q960,${y0 - cv + 1} ${x1 - 8},${y0 + lip - 1}`} fill="none" stroke={V.cream} strokeWidth={3} opacity={on * (1 - u)} />
          </svg>
        );
      })()}
    </AbsoluteFill>
  );
};

/** 结尾第 0 帧用：全员入座、空座亮着、「以及，屏幕前的你」，没有名字牌和落下的星（干净的一张） */
export const ChorusGalaxyHall: React.FC = () => <ChorusGalaxy at={GALAXY_FULL_FRAME} clean />;
