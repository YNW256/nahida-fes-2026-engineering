// 第七轮 #25 换站 · 长江 重庆 → 上海（替换 H2-Hop-14-Boat 的旧版，合成名不变）。
// 用户 10-25 晚：「水位上涨的效果……肯定不行呀，正确的是妙用镜头变动」「水需要有波浪感，但不可以有短波浪线、短实线……抽象化的波浪曲线」
//   「之前有做过一个航线的那种图，把长江整个绘制出来……一直从上游开到下游，也就是长江出海口上海」。
// 一个镜头，全靠镜头运动：
//   1. 接收卡最后一帧（重庆章第 3 机位的天）→ 镜头往下摇：城市往上出画，下面露出江面，一直摇到垂直往下看（江面占满画面）。
//      水是一层层长波浪色带（越近越深、浪峰一道亮边），按真透视算：远处挤、近处疏；垂直往下看时变成两道平行的长水纹。
//   2. 俯视：船从左边开进来（离得很近，船很大），镜头一边升高一边跟上 → 江变成航道图上的一条水带（svg 会话的 YangtzeMap）。
//   3. 镜头跟着船顺江而下：峡谷段镜头近、江窄；中下游镜头拉远、江宽。船在画面上的速度大致不变（越拉远，地图上走得越快）。
//      三峡大坝：船拐进北岸的五级船闸，镜头停住推近，船一级一级往下降（闸室水色深一档、船略缩一点 = 离镜头远了一点），闸门开、关。
//   4. 到上海（崇明岛南支）：镜头往下扎进江面，江面占满画面 → 镜头抬头：上海站名卡第 0 帧从画面上方落下来，正好落定（同物接）。
// 地图坐标是 px（x 0–13600，往右是下游），镜头是 (k = 每地图 px 多少屏幕 px, 中心)；地图的描边按屏幕宽度画（不随 k 变粗）。
import React from 'react';
import {AbsoluteFill, Freeze, useCurrentFrame} from 'remotion';
import {bez} from '../../lib/motion';
import {V} from '../../travel/kit';
import {mix} from '../svg/style';
import {TravelBack, TravelFront, slowCam} from '../bg/TravelSpace';
import {SHOU_T_FRAMES} from '../paper/ShouT';
import {YangtzeMap, YZ_STOPS, YZ_WATER_PATHS, yzBank, yzPal, yzRiverY, yzWidth} from '../svg/YangtzeMap';
import {BoatTop, BOAT_TOP_VB} from '../svg/BoatTop';
import {Sta15Shanghai} from '../screen/Sta';
import {useFangYuanReady} from './coachEnd';
import {F_LEN as F_LEN_W, PHI_SH, PerspWater, WaterLook, lookRiver, lookShanghai} from '../bg/PerspWater';

type Pt = [number, number];
const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const smooth = (a: number, b: number, x: number) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const inOut = bez(.45, 0, .25, 1);
const P = yzPal('green');

// ───────── 时间表（60 fps） ─────────
const T_TILT = 80;                   // 0 → 80：镜头往下摇到垂直往下看
const T_ENTER = 70;                  // 船头从画面左边进来
const T_UP0 = 78, T_UP1 = 190;       // 镜头升高（k 40 → 航道图的 k）
const K_NEAR = 40;                   // 俯视贴近：江（宽 33）放大 40 倍 = 1320 px，盖满画面
const BOAT_L = 30;                   // 船长（地图 px），闸室长 44
const ICON = 100;                    // 拉远以后船按图标画：屏幕上不短于 100 px
const LEAD = 200;                    // 船停在画面中线左边 200 px（前面留空）
const DIVE = 56, PITCH = 76;         // 到上海：往下扎 56 帧，抬头 76 帧
const X_ARR = 12000, X_DIVE = 11820; // 船停在上海（崇明岛南支）；船过 X_DIVE 镜头开始往下扎

// ───────── 路线：江心线（崇明岛那里走南支，同 yzRoute），三峡大坝那一段拐进北岸的船闸 ─────────
const routeY = (x: number) => yzRiverY(x) + (x > 11500 && x < 12900 ? 70 * Math.sin(Math.PI * Math.min(1, (x - 11500) / 1400)) : 0);
const DAM = (() => { const x = 4300, a = yzRiverY(x - 20), b = yzRiverY(x + 20); return {x, y: yzRiverY(x), ang: Math.atan2(b - a, 40), w: yzWidth(x)}; })();
/** 船闸平面的局部坐标（svg 会话 DamPlan：坝体在原点、x 顺江，北岸 y < 0）→ 地图 */
const damToMap = (lx: number, ly: number): Pt => { const c = Math.cos(DAM.ang), s = Math.sin(DAM.ang); return [DAM.x + lx * c - ly * s, DAM.y + lx * s + ly * c]; };
const LANE_Y = -DAM.w / 2 - 92 + 8;                  // 双线船闸靠江那一线的中线
const GATE_X = Array.from({length: 6}, (_, i) => -20 + i * 44);
const CHAMBER_X = Array.from({length: 5}, (_, i) => 2 + i * 44);
const catmull = (pts: Pt[], step = 4): Pt[] => {
  const out: Pt[] = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
    const n = Math.max(2, Math.ceil(Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / step));
    for (let k = 0; k < n; k++) {
      const t = k / n, t2 = t * t, t3 = t2 * t;
      out.push([0, 1].map((j) => .5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3)) as Pt);
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
};
const X_LOCK_A = DAM.x - 330, X_LOCK_B = DAM.x + 380;
const PATH: Pt[] = (() => {
  const pre: Pt[] = [], post: Pt[] = [];
  for (let x = 40; x < X_LOCK_A - 100; x += 6) pre.push([x, routeY(x)]);
  for (let x = X_LOCK_B + 100; x <= 13000; x += 6) post.push([x, routeY(x)]);
  const ctrl: Pt[] = [
    [X_LOCK_A - 100, routeY(X_LOCK_A - 100)], [X_LOCK_A, routeY(X_LOCK_A)], [DAM.x - 230, routeY(DAM.x - 230)],
    damToMap(-160, -18), damToMap(-112, -58), damToMap(-62, LANE_Y + 6), damToMap(-34, LANE_Y),
    ...CHAMBER_X.map((x) => damToMap(x, LANE_Y)), damToMap(206, LANE_Y), damToMap(234, LANE_Y + 8), damToMap(258, -60), damToMap(278, -18),
    [DAM.x + 300, routeY(DAM.x + 300)], [X_LOCK_B, routeY(X_LOCK_B)], [X_LOCK_B + 100, routeY(X_LOCK_B + 100)],
  ];
  return [...pre, ...catmull(ctrl, 3).slice(1, -1), ...post];
})();
const ARC: number[] = (() => { const a = [0]; for (let i = 1; i < PATH.length; i++) a.push(a[i - 1] + Math.hypot(PATH[i][0] - PATH[i - 1][0], PATH[i][1] - PATH[i - 1][1])); return a; })();
const idxAt = (s: number) => { let a = 0, b = ARC.length - 1; if (s <= 0) return 0; if (s >= ARC[b]) return b - 1; while (b - a > 1) { const m = (a + b) >> 1; if (ARC[m] < s) a = m; else b = m; } return a; };
const pointAt = (s: number): Pt => { const i = idxAt(s), t = clamp01((s - ARC[i]) / (ARC[i + 1] - ARC[i] || 1)); return [lerp(PATH[i][0], PATH[i + 1][0], t), lerp(PATH[i][1], PATH[i + 1][1], t)]; };
const headingAt = (s: number) => { const a = pointAt(s - 6), b = pointAt(s + 6); return Math.atan2(b[1] - a[1], b[0] - a[0]); };
const arcOfX = (x: number) => { let i = 0; while (i < PATH.length - 1 && PATH[i][0] < x) i++; return ARC[i]; };
const arcNear = (p: Pt) => { let best = 0, d = 1e9; PATH.forEach((q, i) => { const e = Math.hypot(q[0] - p[0], q[1] - p[1]); if (e < d) { d = e; best = i; } }); return ARC[best]; };
const S_CH = CHAMBER_X.map((x) => arcNear(damToMap(x, LANE_Y)));
const S_EXIT = arcNear(damToMap(234, LANE_Y + 8));

// ───────── 镜头随江段变：峡谷近（江窄）、中下游远（江宽）；大坝推近看船闸 ─────────
const K_KEYS: Pt[] = [[0, 1.05], [2250, 1.05], [2600, 1.2], [3900, 1.2], [4800, 1.0], [5700, .6], [10300, .6], [11100, .58], [13000, .58]];
const kOfX = (x: number) => {
  for (let i = 0; i < K_KEYS.length - 1; i++) {
    const [xa, ka] = K_KEYS[i], [xb, kb] = K_KEYS[i + 1];
    if (x <= xb) return Math.exp(lerp(Math.log(ka), Math.log(kb), smooth(xa, xb, x)));
  }
  return K_KEYS[K_KEYS.length - 1][1];
};
const K_LOCK = 3.0;
const LOCK_C: Pt = (() => { const p = damToMap(100, LANE_Y + 40); return [p[0], p[1]]; })();
/** 船在大坝前后多少「属于船闸那一段」：镜头按它从跟船换成停在船闸上 */
const lockW = (x: number) => smooth(DAM.x - 300, DAM.x - 160, x) * (1 - smooth(DAM.x + 230, DAM.x + 400, x));
const yAvg = (x: number, k: number) => { let s = 0; for (let i = -5; i <= 5; i++) s += routeY(x + (i * 60) / k); return s / 11; };

// ───────── 逐帧算好：船（弧长、朝向、缩放）、镜头（k、中心）、闸门和闸室 ─────────
type Frame = {s: number; v: number; k: number; c: Pt; sink: number; gates: number[]; dark: number[]};
const C0: Pt = [150, yzRiverY(150)];
const S_START = arcOfX(C0[0]) - (960 + (BOAT_L * K_NEAR) / 2) / K_NEAR;
const SIM = (() => {
  const out: Frame[] = [];
  let s = S_START, mode: 'cruise' | 'lock' | 'after' = 'cruise', fL = 0, sL = 0, fA = 0, fDive = -1, cDive: Pt = [0, 0], kDive = 1;
  const PD = pointAt(arcOfX(X_ARR + 150));
  for (let f = 0; f < 4000; f++) {
    const p = pointAt(s);
    // 镜头
    let k: number, c: Pt;
    const kFollow = Math.exp(lerp(Math.log(kOfX(p[0] + LEAD / kOfX(p[0]))), Math.log(K_LOCK), lockW(p[0])));
    const follow = (kk: number): Pt => [lerp(p[0] + LEAD / kk, LOCK_C[0], lockW(p[0])), lerp(yAvg(p[0] + LEAD / kk, kk), LOCK_C[1], lockW(p[0]))];
    if (f < T_UP1) {
      const u = inOut(clamp01((f - T_UP0) / (T_UP1 - T_UP0)));
      k = Math.exp(lerp(Math.log(K_NEAR), Math.log(kFollow), u));
      const fo = follow(k);
      c = [lerp(C0[0], fo[0], u), lerp(C0[1], fo[1], u)];
    } else { k = kFollow; c = follow(k); }
    if (fDive < 0 && p[0] >= X_DIVE) { fDive = f; cDive = c; kDive = k; }
    if (fDive >= 0) {
      const u = inOut(clamp01((f - fDive) / DIVE));
      k = Math.exp(lerp(Math.log(kDive), Math.log(K_NEAR), u));
      c = [lerp(cDive[0], PD[0], u), lerp(cDive[1], PD[1], u)];
    }
    // 闸门、闸室、船的缩放（船闸里按时间表走）
    const gates = [0, 0, 0, 0, 0, 0], dark = [0, 0, 0, 0, 0];
    let sink = 0;
    if (mode !== 'cruise' || s > S_CH[0] - 60) {
      const t = mode === 'cruise' ? -1e3 : f - fL;
      gates[0] = mode === 'cruise' ? smooth(S_CH[0] - 60, S_CH[0] - 30, s) : 1 - smooth(3, 8, t);
      for (let i = 0; i < 5; i++) {
        const t0 = 8 + i * 13;                      // 第 i 级：降水 t0 → t0+5，开门 t0+4 → t0+8，船走 t0+5 → t0+13，关门 t0+13 → t0+17
        dark[i] = smooth(t0, t0 + 5, t) * (1 - smooth(t0 + 16, t0 + 40, t));
        sink += smooth(t0, t0 + 5, t);
        gates[i + 1] = smooth(t0 + 4, t0 + 8, t) * (1 - smooth(t0 + 13, t0 + 17, t));
      }
    }
    // 船：屏幕上的速度 sp（px / 帧）÷ k = 地图上走多少
    let v = 0;
    if (f >= T_ENTER - 2) {
      if (mode === 'cruise') {
        const sp = f < T_UP1 ? 26 : lerp(26, 30, smooth(T_UP1, T_UP1 + 30, f)) * (1 - .3 * smooth(DAM.x - 330, DAM.x - 200, p[0]));
        v = sp / k;
        if (s + v >= S_CH[0] - 14) { mode = 'lock'; fL = f; sL = s; }
      } else if (mode === 'lock') {
        const t = f - fL;
        let sN: number;
        if (t <= 8) sN = lerp(sL, S_CH[0], bez(.2, .5, .4, 1)(t / 8));
        else {
          const i = Math.min(4, Math.floor((t - 8) / 13)), tt = t - 8 - i * 13;
          const a = S_CH[i], b = i < 4 ? S_CH[i + 1] : S_EXIT;
          sN = tt < 5 ? a : lerp(a, b, inOut(clamp01((tt - 5) / 8)));
          if (i === 4 && tt >= 13) { mode = 'after'; fA = f; }
        }
        v = sN - s;
      } else {
        const ramp = smooth(0, 36, f - fA);
        let sp = 30 * ramp;
        // 到上海：船在 X_ARR 前慢慢停下（不冲过往下扎的那一点）
        if (p[0] > 11200) sp *= Math.max(.06, 1 - smooth(11200, X_ARR, p[0]));
        if (fDive >= 0) sp *= 1 - .7 * smooth(fDive, fDive + DIVE, f);
        v = sp / k;
      }
    }
    out.push({s, v, k, c, sink, gates, dark});
    s += v;
    if (fDive >= 0 && f >= fDive + DIVE + PITCH) break;
  }
  return {frames: out, fDive: out.findIndex((_, i) => i >= 0 && pointAt(out[i].s)[0] >= X_DIVE)};
})();
const F_DIVE = SIM.fDive;
const F_PITCH = F_DIVE + DIVE - 18;                  // 江面一盖满（扎到底前 18 帧）就开始抬头
export const YANGTZE_FRAMES = F_PITCH + PITCH;
const frameAt = (f: number) => SIM.frames[Math.max(0, Math.min(SIM.frames.length - 1, f))];
/** 每站第一次被船经过的那一帧（站点亮起来） */
const REACH: Record<string, number> = {};
YZ_STOPS.forEach((st) => { REACH[st.n] = SIM.frames.findIndex((fr) => pointAt(fr.s)[0] >= st.x); });

// ───────── 透视的江面：第九轮起挪到 bg/PerspWater.tsx（全片统一的一种波浪），这里只留两种水色 ─────────
const F_LEN = F_LEN_W;
// 开头：重庆的江（航道图同一档绿）。平视时远浅近深，摇到垂直往下看时整片变成航道图的水色，只剩两道水纹
const PHI0 = Math.atan(540 / F_LEN);                 // 收卡最后一帧画面下沿 = 江岸水线
const lookOpen = (th: number): WaterLook => lookRiver(1 / Math.tan(PHI0), smooth(.95, 1.5, th));   // 55° → 86°：越往下看颜色越平（和结尾上海同一套 lookRiver）
// 结尾：上海站名卡的黄浦江（和 26 同一个 lookShanghai，抬到平视时和 26 第 0 帧一模一样）
const lookEnd = lookShanghai;

// ───────── 船闸的闸门、闸室（压在 svg 会话的 DamPlan 上：只画靠江那一线） ─────────
const LockOverlay: React.FC<{gates: number[]; dark: number[]}> = ({gates, dark}) => (
  <g transform={`translate(${DAM.x} ${DAM.y}) rotate(${(DAM.ang * 180) / Math.PI})`}>
    {dark.map((d, i) => d > 0 && <rect key={`d${i}`} x={GATE_X[i] + 2} y={LANE_Y - 5} width={40} height={10} fill={mix(P.water, P.bank, .75)} opacity={d} />)}
    {gates.map((g, i) => g > 0 && <rect key={`g${i}`} x={GATE_X[i] - 2.5} y={LANE_Y - 5} width={5} height={10} fill={P.water} opacity={g} />)}
  </g>
);

/** 船后的开尔文尾迹：两道从船尾张开 19.47° 的长线（只在水上），越远越淡 */
const KELVIN = Math.asin(1 / 3);
const Wake: React.FC<{p: Pt; hd: number; L: number; op: number}> = ({p, hd, L, op}) => {
  if (op <= .01) return null;
  const st: Pt = [p[0] - Math.cos(hd) * L * .5, p[1] - Math.sin(hd) * L * .5], len = L * 2.8;
  return (
    <g transform={`translate(${st[0]} ${st[1]}) rotate(${(hd * 180) / Math.PI})`} opacity={op}>
      <defs><linearGradient id="yz-wake" gradientUnits="userSpaceOnUse" x1={0} y1={0} x2={-len} y2={0}><stop offset={0} stopColor={P.ripple} stopOpacity={.95} /><stop offset={1} stopColor={P.ripple} stopOpacity={0} /></linearGradient></defs>
      {[1, -1].map((sd) => <path key={sd} d={`M0,${sd * L * .06} Q${-len * .5},${sd * len * .5 * Math.tan(KELVIN) * .92} ${-len},${sd * len * Math.tan(KELVIN)}`} fill="none" stroke="url(#yz-wake)" strokeWidth={4} strokeLinecap="round" />)}
    </g>
  );
};

const RIVER_CLIP = (() => {
  const top: string[] = [], bot: string[] = [];
  for (let x = -300; x <= 13400; x += 12) { top.push(`${x},${(yzRiverY(x) - yzWidth(x) / 2).toFixed(1)}`); bot.push(`${x},${(yzRiverY(x) + yzWidth(x) / 2).toFixed(1)}`); }
  return `M${top.join(' L')} L${bot.reverse().join(' L')} Z`;
})();

/** 第九轮回看（用户 25：「船开的过程中可以有时间带来的光影变化？制造时间加速的时间流逝感」）：按船走到哪（u 0 → 1）过一整天——
 *  白天 → 午后金光 → 傍晚（暖橙、慢慢压暗）→ 夜里（整张压深、沿江经过的城市点亮一圈暖灯）→ 黎明（偏冷再转暖）→ 到上海是白天。
 *  一团太阳的光从左往右划过画面（白天那两段），叠在航道图上；全用加 / 乘的平涂光，不加纹理 */
const TL_KEYS: [number, number, string, number][] = [   // u、压暗、色、暖光
  [0, 0, '#ffffff', 0], [.16, 0, '#ffffff', .12], [.3, .14, '#f2b85b', .3], [.4, .34, '#c9874a', .18], [.5, .58, '#1e2d10', 0],
  [.68, .6, '#1e2d10', 0], [.78, .36, '#5a6f7a', 0], [.86, .16, '#f2c27a', .26], [.95, 0, '#ffffff', .08], [1, 0, '#ffffff', 0],
];
const tlAt = (u: number) => {
  let i = 0;
  while (i < TL_KEYS.length - 2 && u > TL_KEYS[i + 1][0]) i++;
  const [u0, d0, c0, w0] = TL_KEYS[i], [u1, d1, c1, w1] = TL_KEYS[i + 1], t = smooth(0, 1, (u - u0) / (u1 - u0 || 1));
  return {dark: lerp(d0, d1, t), col: mix(c0, c1, t), warm: lerp(w0, w1, t)};
};
const TimeLapse: React.FC<{u: number; f: number; stops: {x: number; y: number; on: boolean}[]}> = ({u, f, stops}) => {
  const {dark, col, warm} = tlAt(u);
  const sunX = -200 + 2300 * clamp01(u / .42), sun2X = -200 + 2300 * clamp01((u - .82) / .18);
  const night = smooth(.35, .6, dark);
  return (
    <>
      {dark > .005 && <AbsoluteFill style={{background: col, mixBlendMode: 'multiply', opacity: dark}} />}
      {warm > .005 && <AbsoluteFill style={{background: `radial-gradient(60% 80% at ${u < .5 ? sunX : sun2X}px 18%, rgba(242,209,107,${.55 * warm}), rgba(242,209,107,0) 70%)`, mixBlendMode: 'screen'}} />}
      {night > .01 && (
        <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
          <defs><radialGradient id="yz-tl-lamp"><stop offset="0" stopColor="#f6dc8a" stopOpacity={.95} /><stop offset=".35" stopColor="#f2d16b" stopOpacity={.4} /><stop offset="1" stopColor="#f2d16b" stopOpacity={0} /></radialGradient></defs>
          {stops.filter((s) => s.on && s.x > -100 && s.x < 2020).map((s, i) => <circle key={i} cx={s.x} cy={s.y} r={46 + 6 * Math.sin(f / 13 + i)} fill="url(#yz-tl-lamp)" opacity={night} />)}
        </svg>
      )}
    </>
  );
};

export const Yangtze: React.FC = () => {
  useFangYuanReady();
  const f = useCurrentFrame();
  const fr = frameAt(f), {k, c} = fr;
  const p = pointAt(fr.s), hd = headingAt(fr.s);
  const tx = 960 - c[0] * k, ty = 540 - c[1] * k;
  // 镜头角度：开头往下摇、结尾抬头
  const thOpen = (Math.PI / 2) * inOut(clamp01(f / T_TILT));
  const thEnd = (Math.PI / 2) * (1 - inOut(clamp01((f - F_PITCH) / PITCH)));
  const showMap = f >= T_TILT - 10 && f < F_PITCH + 12;
  const mapOp = f < T_TILT ? clamp01((f - (T_TILT - 10)) / 10) : 1;
  const labOp = f < T_UP1 || f > F_DIVE ? clamp01((3.2 - k) / 1.2) : 1;
  // 船：贴近时按真大小，拉远以后不短于 ICON；船闸里一级比一级小一点（降下去离镜头远了）
  const Ls = Math.max(BOAT_L * k, ICON) * (1 - .012 * fr.sink), Lm = Ls / k;
  const bw = (Ls * BOAT_TOP_VB.w) / 1255;
  const traveled = (() => { const a = idxAt(S_START), b = idxAt(fr.s); const pts = PATH.slice(a, b + 1); pts.push(p); return pts.length > 1 ? `M${pts.filter((_, i) => i % 3 === 0 || i === pts.length - 1).map((q) => `${q[0].toFixed(1)},${q[1].toFixed(1)}`).join(' L')}` : ''; })();
  // 开头背景：和收卡 W5 最后一帧一样（重庆章第 3 机位、慢漂接着走），镜头往下摇 = 整张往上走（转动没有视差）
  const ybOpen = 540 + F_LEN * Math.tan(PHI0 - thOpen), dyOpen = ybOpen - 1080;
  const camB = 20 + .45 * f - slowCam({f: SHOU_T_FRAMES + f, total: SHOU_T_FRAMES, drift: 40}).extra;
  // 结尾：上海站名卡第 0 帧从上面落下来
  const ybEnd = 540 + F_LEN * Math.tan(PHI_SH - thEnd), dyEnd = ybEnd - 780;
  return (
    <AbsoluteFill style={{background: P.land, overflow: 'hidden'}}>
      {f < T_TILT && (
        <>
          {ybOpen > -40 && (
            <div style={{position: 'absolute', inset: 0, transform: `translateY(${dyOpen}px)`}}>
              <TravelBack chapter="chongqing" shot={3} f={SHOU_T_FRAMES + f} total={SHOU_T_FRAMES} drift={40} calm={1} strip={1} cam={camB} camRange={[-100, 90]} zoom={0} origin={[960, 540]} />
              <TravelFront chapter="chongqing" shot={3} f={SHOU_T_FRAMES + f} total={SHOU_T_FRAMES} drift={40} calm={1} cam={camB} camRange={[-100, 90]} zoom={0} origin={[960, 540]} />
            </div>
          )}
          <PerspWater th={thOpen} f={f} look={lookOpen(thOpen)} clipTop={Math.max(-10, ybOpen)} id="yz-w0" />
        </>
      )}
      {showMap && (
        <div style={{position: 'absolute', inset: 0, opacity: mapOp}}>
          <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
            <style>{'.yz path, .yz line, .yz rect, .yz circle, .yz ellipse, .yz polygon, .yz polyline { vector-effect: non-scaling-stroke; }'}</style>
            <defs><clipPath id="yz-river">{YZ_WATER_PATHS.map((d, i) => <path key={i} d={d} clipRule="evenodd" />)}</clipPath></defs>   {/* 第九轮：svg 会话新画的江口（崇明岛是洞），尾迹不画到岛上 */}
            <g className="yz" transform={`translate(${tx} ${ty}) scale(${k})`}>
              <YangtzeMap layers={['base', 'marks']} />
              <LockOverlay gates={fr.gates} dark={fr.dark} />
              <g clipPath="url(#yz-river)"><Wake p={p} hd={hd} L={Lm} op={clamp01((fr.v * k) / 10)} /></g>
              <g opacity={labOp}>
                <YangtzeMap layers={['labels']} />
                {traveled && <path d={traveled} fill="none" stroke={V.g} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />}
                {YZ_STOPS.map((st) => {
                  const r0 = REACH[st.n];
                  if (r0 < 0 || f < r0) return null;
                  const t = clamp01((f - r0) / 14), pop = 1 + .35 * Math.sin(Math.PI * t) * (1 - t * .4);
                  const r = (st.big ? 15 : 10) * pop, cy = yzBank(st.x, st.side as 1 | -1) - st.side * 26;   // 第九轮：按新岸线对齐 svg labels 层的城市点
                  return <circle key={st.n} cx={st.x} cy={cy} r={r} fill={V.g} stroke={V.g} strokeWidth={5} />;
                })}
              </g>
            </g>
          </svg>
          {/* 船：按屏幕尺寸画（不放进上面那层整体放大，免得描边跟着变粗） */}
          <div style={{position: 'absolute', left: tx + p[0] * k, top: ty + p[1] * k, width: 0, height: 0}}>
            <div style={{position: 'absolute', left: (BOAT_TOP_VB.x / BOAT_TOP_VB.w) * bw, top: (BOAT_TOP_VB.y / BOAT_TOP_VB.w) * bw, transformOrigin: `${(-BOAT_TOP_VB.x / BOAT_TOP_VB.w) * bw}px ${(-BOAT_TOP_VB.y / BOAT_TOP_VB.w) * bw}px`, transform: `rotate(${(hd * 180) / Math.PI}deg)`}}>
              <BoatTop tone="solid" width={bw} flag={Math.sin(f / 9) * 18} />
            </div>
          </div>
          <TimeLapse u={clamp01((p[0] - C0[0]) / (X_ARR - C0[0]))} f={f} stops={YZ_STOPS.map((st) => ({x: tx + st.x * k, y: ty + (yzBank(st.x, st.side as 1 | -1) - st.side * 26) * k, on: REACH[st.n] >= 0 && f >= REACH[st.n]}))} />
        </div>
      )}
      {f >= F_PITCH - 2 && (
        <>
          {ybEnd > -1100 && (
            <div style={{position: 'absolute', inset: 0, transform: `translateY(${dyEnd}px)`}}>
              <Freeze frame={0}><Sta15Shanghai /></Freeze>
            </div>
          )}
          <div style={{position: 'absolute', inset: 0, opacity: clamp01((f - F_PITCH + 2) / 10)}}>
            <PerspWater th={thEnd} f={f - (YANGTZE_FRAMES - 1)} look={lookEnd(thEnd)} clipTop={Math.max(-10, 1080 + dyEnd)} id="yz-w1" />
          </div>
        </>
      )}
    </AbsoluteFill>
  );
};
/** 排查用：几处关键帧 */
export const YZ_DEBUG = () => ({F_DIVE, F_PITCH, YANGTZE_FRAMES, lockAt: SIM.frames.findIndex((fr) => fr.sink > 0), reach: REACH,
  xs: [300, 330, 360, 400, 440, 470, 600, 610, 620, 630, 640, 650, 660].map((f) => ({f, x: Math.round(pointAt(frameAt(f).s)[0]), k: +frameAt(f).k.toFixed(2), cx: Math.round(frameAt(f).c[0]), sx: Math.round(960 + (pointAt(frameAt(f).s)[0] - frameAt(f).c[0]) * frameAt(f).k)}))});
