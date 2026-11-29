// 传送锚点（Teleport Waypoint）：正立面扁平矢量 + 四个状态（沉睡 / 解锁 / 激活 / 传送）。参考、量法和 API 见 04_视觉/视觉语言/v3/延伸/anchor/记录.md
//
// 形状照游戏里的锚点。英文 wiki 的「解锁 / 锁定」两张截图都是沿对角线看的（锚点四面对称），这里照它画：
//   顶冠：四只角十字排开的轭，对角线看只见左右两只；角尖正面刻同心菱形；两角中间一颗四棱锥晶石。
//   冠下：方形领圈（前角朝下成 V）→ 碗底 → 颈（金环、柱、金环、短柱）→ 钟形往下张开（两侧各一块金边三角）
//         → 金色圆沿 → 倒锥（一道金 V 带），尖朝下。
//   底座：圆台，顶上一个圆凹口（激活后亮成漩涡）；下面一块四角圆方石板，左右两角刻卷纹。
//   锁着：整个上半身沉下去，倒锥插进凹口，钟形的圆沿坐在台面上。解锁：升起、悬空，凹口和锥尖之间有一束光。
// 单位 = 参考截图的像素（上半身角尖到锥尖 495）。原点 = 石板最前面的底边，y 向下为正，所以锚点画在 y < 0。
// 光照从右上来：每个部件右半边亮、左半边暗（对角线看，正前方那条棱正好在 x = 0）。
import React from 'react';
import {EASE, V, kf, prog, rand} from '../../travel/kit';
import {bez} from '../../lib/motion';

// ───────── 颜色 ─────────
export type WpPal = {
  stoneTop: string; stone: string; stoneShade: string; groove: string;
  metal: string; metalShade: string; collar: string; collarShade: string;
  body: string; bodyShade: string; trimOff: string; trimOn: string;
  gemOff: string; gemOffShade: string; gemOn: string; gemOnShade: string;
  padOff: string; padOn: string; ring: string; glow: string; gemEdge: string; gemLine: string;
};
export type WpPalId = 'v' | 'vn' | 'cyan';
export const WP_PAL: Record<WpPalId, WpPal> = {
  // 项目三档绿：石头奶白 / 浅绿，金属冠浅绿（比石头低一档，好让亮起来的晶石最亮），身子深绿，金边浅绿（亮起来变奶白），
  // 晶石沉睡时是一块透着夜空的绿玻璃，亮起来是奶白、留一圈主绿描边和冠分开
  v: {
    stoneTop: V.cream, stone: V.light, stoneShade: V.mid, groove: V.shadow,
    metal: V.light, metalShade: V.mid, collar: V.mid, collarShade: V.shadow,
    body: V.deep, bodyShade: V.ink, trimOff: V.shadow, trimOn: V.cream,
    gemOff: V.g, gemOffShade: V.deep, gemOn: V.cream, gemOnShade: V.light,
    padOff: V.shadow, padOn: V.cream, ring: V.g, glow: V.cream, gemEdge: V.g, gemLine: V.deep,
  },
  // 三档绿 · 夜里（10-24 夜景规则：天 deep、剪影 ink）：身子换成比夜空亮的 g / gd 之间，不然深绿身子会化进夜空；
  // 沉睡晶石左面 ink、右面 g，描边 ink。石头照样是被月光照着的奶白
  vn: {
    stoneTop: V.cream, stone: V.light, stoneShade: V.mid, groove: V.shadow,
    metal: V.light, metalShade: V.mid, collar: V.mid, collarShade: V.shadow,
    body: V.g, bodyShade: '#6aa104', trimOff: V.shadow, trimOn: V.cream,
    gemOff: V.g, gemOffShade: V.ink, gemOn: V.cream, gemOnShade: V.light,
    padOff: V.shadow, padOn: V.cream, ring: V.g, glow: V.cream, gemEdge: V.g, gemLine: V.ink,
  },
  // 游戏原色：白石、浅金冠、藏青身子、金边，激活是青蓝光（游戏里锁着是红色，片里不用红）
  cyan: {
    stoneTop: '#f1eee6', stone: '#dcd7cb', stoneShade: '#bfb8a8', groove: '#9a927f',
    metal: '#f1e9d3', metalShade: '#cdbf9b', collar: '#d5b062', collarShade: '#a9853b',
    body: '#36499c', bodyShade: '#253470', trimOff: '#b8954a', trimOn: '#ffe9a6',
    gemOff: '#3d5db3', gemOffShade: '#2a4290', gemOn: '#a8f6ff', gemOnShade: '#56c7ef',
    padOff: '#8f8775', padOn: '#cdf9ff', ring: '#2fb9e6', glow: '#8ef0ff', gemEdge: '#3fc6ee', gemLine: '#36499c',
  },
};

/** 两套颜色按 k 混（重庆黎明转白天时，锚点从夜版慢慢变成白天版） */
export const mixPal = (a: WpPal, b: WpPal, k: number): WpPal =>
  Object.fromEntries(Object.keys(a).map((key) => [key, mix(a[key as keyof WpPal], b[key as keyof WpPal], k)])) as WpPal;
const palOf = (p: WpPalId | WpPal) => (typeof p === 'string' ? WP_PAL[p] : p);

// ───────── 几何（单位见上） ─────────
const KZ = .2;                          // 台面、石板这些水平面压扁成椭圆的比例（镜头略高于台面）
const SLAB_R = 240, SLAB_P = 1.5, SLAB_T = 24;
const SLAB_CY = -(SLAB_T + KZ * SLAB_R); // 石板顶面中心（-72）
// 圆台（10-24 第二轮照截图改）：不是平顶，是从凹口边一圈小沿（半径 92）往外斜着降到外缘（半径 172），外缘再有一截矮直壁
const DAIS_R0 = 172, DAIS_LIP = 92, DAIS_WALL = 14, DAIS_SLOPE = 32;
const DAIS_EDGE_Y = SLAB_CY - DAIS_WALL;  // 斜坡外缘（-84）
export const PAD_Y = DAIS_EDGE_Y - DAIS_SLOPE;  // 凹口中心（-118）
const PAD_R = 80;
/** 上半身用截图坐标画：截图里凹口中心在 673，所以平移 OFF 把它对到 PAD_Y */
const OFF = 673 - PAD_Y;
/** 锁着时上半身沉下去多少（截图量的：锁定图比解锁图低 205–218，取圆沿刚好坐到台面） */
export const SINK = 205;
const TIP_REF = 590, GEM_REF = 172, HORN_REF = 89;
/** 激活时整座锚点的高度（角尖到底边） */
export const WP_H = OFF - HORN_REF;

/** 沉睡时晶石右面（亮面）能推满屏的那一点和它到三条边的最近距离（截图坐标），开场推镜头用 */
export const GEM_FACE = {x: 16, y: 194, r: 14};
/** 截图坐标 → 本体坐标（相对石板底边中点，单位） */
export const refToLocal = (x: number, y: number, lift = 1) => ({x, y: y - OFF + SINK * (1 - lift)});

/** 激活时晶石中心在哪（相对石板底边中点、乘 s 以后是像素）。纸与章的来信卡可以拿它对齐光 */
export const wpGemAt = (s = 1, lift = 1) => ({x: 0, y: (GEM_REF - OFF + SINK * (1 - lift)) * s});

// 上半身（截图坐标，x 以中线为 0）
// 10-24 第二轮：和截图叠在一起放大核过——晶石尖抬到 111、U 底降到 214、轭的下沿往下兜；领圈正面一道 V 形金边，下沿 V 到 274；
// 倒锥是陀螺那样上快收下慢收的内凹锥（第一版画成了外鼓的盾形），圆沿下面一圈暗影；锥上的金 V 带更低更窄；钟形三角底角往里收
const YOKE =
  'M-84,214 C-73,203 -66,190 -65,170 C-64,145 -64,112 -62,97 Q-60,88 -51,89 L-27,94 Q-20,96 -20,104 ' +
  'C-21,125 -29,150 -33,170 C-36,193 -20,214 0,214 C20,214 36,193 33,170 C29,150 21,125 20,104 ' +
  'Q20,96 27,94 L51,89 Q60,88 62,97 C64,112 64,145 65,170 C66,190 73,203 84,214 Q0,232 -84,214 Z';
const GEM_L = 'M0,111 L-38,210 L0,218 Z', GEM_R = 'M0,111 L38,210 L0,218 Z';
const COLLAR = 'M-82,205 L82,205 L95,234 L86,246 L0,274 L-86,246 L-95,234 Z';
/** 领圈顶面（V 形金边以上那一小块，比侧面亮） */
const COLLAR_TOP = 'M-82,205 L82,205 L90,213 L0,227 L-90,213 Z';
const COLLAR_RIM = 'M-90,213 L0,227 L90,213 L91,220 L0,234 L-91,220 Z';
const CUP = 'M-80,244 C-60,260 -36,270 -29,278 L29,278 C36,270 60,260 80,244 Z';
const RING_A = 'M-30,276 H30 V290 H-30 Z', CYL = 'M-25,290 H25 V336 H-25 Z';
const RING_B = 'M-28,336 H28 V350 H-28 Z', RING_C = 'M-24,350 H24 V362 H-24 Z';
const BELL = 'M-22,360 C-24,420 -50,450 -88,463 L88,463 C50,450 24,420 22,360 Z';
const TRI_L = 'M-30,415 L-58,461 L-13,459 Z', TRI_R = 'M30,415 L58,461 L13,459 Z';
const RIM = 'M-90,463 Q0,453 90,463 Q93,468 88,472 Q0,481 -88,472 Q-93,468 -90,463 Z';
const CONE = 'M-84,471 L-74,483 C-58,496 -44,512 -34,532 C-24,552 -10,578 0,590 C10,578 24,552 34,532 C44,512 58,496 74,483 L84,471 Z';
/** 圆沿下面那一圈暗影（圆沿挑出来挡的光） */
const UNDER_RIM = 'M-84,471 L84,471 L74,483 L71,487 L-71,487 L-74,483 Z';
const CHEV = 'M-50,504 L0,528 L50,504 L47,513 L0,537 L-47,513 Z';
/** 角尖正面的同心菱形 */
const hornGlyph = (cx: number) => `M${cx},101 L${cx + 11},113 L${cx},125 L${cx - 11},113 Z M${cx},107 L${cx + 5},113 L${cx},119 L${cx - 5},113 Z`;
const SIL = [YOKE, GEM_L, GEM_R, COLLAR, CUP, RING_A, CYL, RING_B, RING_C, BELL, RIM, CONE];

// 底座
const slabPt = (a: number, dy = 0): [number, number] => {
  const c = Math.cos(a), s = Math.sin(a);
  const u = SLAB_R * Math.sign(c) * Math.pow(Math.abs(c), 2 / SLAB_P);
  const v = SLAB_R * Math.sign(s) * Math.pow(Math.abs(s), 2 / SLAB_P);
  return [u, SLAB_CY + KZ * v + dy];
};
const pts = (a0: number, a1: number, n: number, dy = 0) =>
  Array.from({length: n + 1}, (_, i) => slabPt(a0 + ((a1 - a0) * i) / n, dy).map((v) => v.toFixed(1)).join(','));
const SLAB_TOP = `M${pts(0, Math.PI * 2, 96).join(' L')} Z`;
const SLAB_FRONT = `M${pts(0, Math.PI, 48).join(' L')} L${pts(Math.PI, 0, 48, SLAB_T).join(' L')} Z`;
const ell = (cx: number, cy: number, rx: number, ry: number) => `M${cx - rx},${cy} A${rx},${ry} 0 1 0 ${cx + rx},${cy} A${rx},${ry} 0 1 0 ${cx - rx},${cy} Z`;
/** 圆台的直壁（外缘一圈矮墙） */
const DAIS_WALLP = `M${-DAIS_R0},${DAIS_EDGE_Y} A${DAIS_R0},${DAIS_R0 * KZ} 0 0 0 ${DAIS_R0},${DAIS_EDGE_Y} L${DAIS_R0},${SLAB_CY} A${DAIS_R0},${DAIS_R0 * KZ} 0 0 1 ${-DAIS_R0},${SLAB_CY} Z`;
/** 圆台的斜坡顶：外缘椭圆前半 + 小沿椭圆后半，两侧连起来 */
const DAIS_SLOPEP = `M${-DAIS_R0},${DAIS_EDGE_Y} A${DAIS_R0},${DAIS_R0 * KZ} 0 0 0 ${DAIS_R0},${DAIS_EDGE_Y} L${DAIS_LIP},${PAD_Y} A${DAIS_LIP},${DAIS_LIP * KZ} 0 0 0 ${-DAIS_LIP},${PAD_Y} Z`;
const DAIS_LIPP = ell(0, PAD_Y, DAIS_LIP, DAIS_LIP * KZ);
const PAD = ell(0, PAD_Y, PAD_R, PAD_R * KZ);
/** 斜坡上的点：平面半径 r、方位角 a（a = 90° 正对镜头） */
const slopePt = (r: number, a: number) => {
  const y0 = PAD_Y + ((r - DAIS_LIP) / (DAIS_R0 - DAIS_LIP)) * DAIS_SLOPE;
  return [r * Math.cos(a), y0 + KZ * r * Math.sin(a)].map((v) => v.toFixed(1)).join(',');
};
/** 斜坡上分格：几道放射的棱 + 靠外一圈环槽（截图里坡面是一块块凹下去的格子） */
const DAIS_GROOVES = (() => {
  let d = '';
  for (const deg of [16, 52, 90, 128, 164]) {
    const a = (deg * Math.PI) / 180;
    d += ` M${slopePt(DAIS_LIP + 8, a)} L${slopePt(DAIS_R0 - 10, a)}`;
  }
  d += ' M' + Array.from({length: 41}, (_, i) => slopePt(150, (Math.PI * (4 + i * 172 / 40)) / 180)).join(' L');
  return d;
})();
/** 石板左右角上刻的卷纹（压扁在顶面上） */
const curl = (cx: number, cy: number, m: number) =>
  `M${cx - 20 * m},${cy + 3} C${cx - 22 * m},${cy - 6} ${cx - 4 * m},${cy - 9} ${cx + 2 * m},${cy - 4} C${cx + 7 * m},${cy} ${cx + 1 * m},${cy + 5} ${cx - 5 * m},${cy + 2} ` +
  `M${cx + 2 * m},${cy - 4} C${cx + 10 * m},${cy - 11} ${cx + 22 * m},${cy - 9} ${cx + 26 * m},${cy - 2}`;

// ───────── 动作 ─────────
/** 一帧里锚点的样子。lift 0 = 沉着，1 = 浮起；band = 往上爬的光到了截图坐标的哪一行（它下面的金边都亮了）；
 *  其余 0–1。ripple / spark / beamUp / beamDown 小于 0 表示没有 */
export type WpPose = {
  lift: number; band: number; bandOn: number; gem: number; glow: number; pad: number;
  rings: number; ringK: number; spin: number; ripple: number; spark: number;
  beamUp: number; beamDown: number; beamW: number; gap: number; burst: number; time: number; seed: number;
};
export const DORMANT: WpPose = {
  lift: 0, band: 700, bandOn: 0, gem: 0, glow: 0, pad: 0, rings: 0, ringK: 1, spin: 0, ripple: -1, spark: -1,
  beamUp: -1, beamDown: -1, beamW: 1, gap: 0, burst: 0, time: 0, seed: 1,
};

/** 欠阻尼弹簧的阶跃响应：从 0 走到 1，有一点过冲再落稳（悬浮的东西有浮力，不是纸） */
const ZETA = .66, WN = (2 * Math.PI) / 46;   // 过冲 exp(-ζπ/√(1-ζ²)) ≈ 6.3%（验收表：≤ 8%）
const WD = WN * Math.sqrt(1 - ZETA * ZETA);
const spring = (t: number) => (t <= 0 ? 0 : 1 - Math.exp(-ZETA * WN * t) * (Math.cos(WD * t) + ((ZETA * WN) / WD) * Math.sin(WD * t)));
const T_PEAK = Math.PI / WD;            // 第一次冲到顶的时刻

// 解锁的时间线（帧，从解锁那一下算）
const climbEase = bez(.45, 0, .7, .85);  // 光往上爬：起步慢，越爬越快，到顶前收一点
const U_CLIMB0 = 2, U_CLIMB = 26;
const bandAt = (t: number) => 600 - 520 * climbEase(Math.min(1, Math.max(0, (t - U_CLIMB0) / U_CLIMB)));
/** 光爬到晶石底（截图 205）的那一帧 */
const U_GEM = (() => { for (let t = 0; t < 60; t += .25) if (bandAt(t) <= 205) return t; return 24; })();
const U_LIFT = U_GEM - 2;                // 晶石一亮，上半身就松开往上浮
export const UNLOCK_FRAMES = Math.ceil(U_LIFT + T_PEAK * 2.2); // 落稳、光环转匀
const BOB_A = .028, BOB_P = 168;         // 激活后的上下漂：SINK 的 2.8%（约 6 单位），2.8 秒一个来回
const W_STEADY = .022, W_PEAK = .16;     // 光环角速度（弧度/帧）：转起来先冲到峰值再回到匀速

/** 光环角速度：解锁时从 0 转起来冲到峰值，再慢慢回到匀速；传送前再加速 */
const omega = (t: number, tt: number) => {
  let w = 0;
  if (t > U_GEM) {
    const a = t - U_GEM;
    w = W_STEADY * (1 - Math.exp(-a / 14)) + (W_PEAK - W_STEADY) * (a / 16) * Math.exp(1 - a / 16);
  }
  if (tt > 0) w += W_PEAK * 1.6 * (1 - Math.exp(-tt / 8));
  return w;
};

/** speed：解锁放快几倍（同类镜头第二次出现要 1.5 秒内到位，用 1.3 左右） */
export type WpEvents = {unlockAt?: number; teleportAt?: number; arriveAt?: number; hitAt?: number; seed?: number; speed?: number};
/** 传送：0–12 蓄力（往下一沉、光环加速收紧、光聚起来），12 放出光柱冲上去，24 起整屏白，TELEPORT_CUT 时盖满 */
export const TELEPORT_CUT = 46;
/** 到达：光柱从天上落下来，ARRIVE_HIT 帧打到凹口上，那一下就是解锁的第 0 帧 */
export const ARRIVE_HIT = 14;

/** 从绝对帧号和几个事件时刻算出这一帧的样子。没给 unlockAt = 一直沉睡；unlockAt 很早（比如 -9999）= 一直激活 */
export const wpPose = (f: number, ev: WpEvents = {}): WpPose => {
  const seed = ev.seed ?? 1;
  let unlockAt = ev.unlockAt ?? Infinity;
  if (ev.arriveAt !== undefined) unlockAt = Math.min(unlockAt, ev.arriveAt + ARRIVE_HIT);
  const teleportAt = ev.teleportAt ?? Infinity;
  const p: WpPose = {...DORMANT, time: f, seed};
  // 落下来的光柱（到达）
  if (ev.arriveAt !== undefined) {
    const v = f - ev.arriveAt;
    if (v >= 0 && v < ARRIVE_HIT + 18) {
      p.beamDown = prog(v, 0, ARRIVE_HIT, EASE.inAccel);
      p.beamW = v < ARRIVE_HIT ? .55 : .55 * (1 - prog(v, ARRIVE_HIT, 18, EASE.outExpo));
    }
  }
  const t = (f - unlockAt) * (ev.speed ?? 1);
  if (t < 0) return p;
  // 光柱落地（arriveAt）或者外面传进来的 hitAt：那一下从凹口荡出一圈涟漪
  const hit = ev.hitAt ?? (ev.arriveAt !== undefined ? unlockAt : undefined);
  const tt = f - teleportAt;
  // 解锁那一下：上半身先往下一顿（卡扣松开），再随弹簧浮起来
  const click = -.016 * Math.sin(Math.PI * Math.min(1, t / 8)) * (t < 8 ? 1 : 0);
  p.lift = click + spring(t - U_LIFT);
  p.pad = prog(t, 0, 5, EASE.outExpo);
  p.band = bandAt(t);
  p.bandOn = t < U_CLIMB0 + U_CLIMB + 6 ? prog(t, U_CLIMB0, 4) * (1 - prog(t, U_CLIMB0 + U_CLIMB - 2, 8)) : 0;
  p.gem = prog(t, U_GEM, 6, EASE.outExpo);
  p.spark = t >= U_GEM && t < U_GEM + 22 ? (t - U_GEM) / 22 : -1;
  p.rings = prog(t, U_GEM + 1, 26, EASE.outExpo);
  p.ripple = t >= U_LIFT + T_PEAK - 4 && t < U_LIFT + T_PEAK + 40 ? (t - (U_LIFT + T_PEAK - 4)) / 44 : -1;
  p.gap = prog(t, U_LIFT + T_PEAK - 8, 24);
  if (hit !== undefined && f - hit >= 0 && f - hit < 30) p.ripple = (f - hit) / 30;
  // 光晕：浮到顶时开到最大，落稳后跟着上下漂一起呼吸（高处亮、低处暗：光只跟着动）
  const bloom = kf(t, [U_GEM, U_LIFT + T_PEAK, U_LIFT + T_PEAK * 2.2], [0, 1.18, 1], [EASE.outExpo, EASE.sineInOut]);
  const ta = t - (U_LIFT + T_PEAK * 2);
  const bobIn = prog(ta, 0, 60, EASE.sineInOut);
  const ph = Math.sin((2 * Math.PI * Math.max(0, ta)) / BOB_P);
  p.lift += BOB_A * ph * bobIn;
  p.glow = bloom * (1 + .14 * ph * bobIn);
  // 光环转过的角度：逐帧积分角速度
  let a = 0;
  for (let k = Math.max(0, Math.floor(U_GEM)); k < t; k++) a += omega(k, k - (teleportAt - unlockAt) * (ev.speed ?? 1));
  p.spin = a;
  if (tt >= 0) {
    // 蓄力：漂停在原处、往下一沉；光环收紧；光往晶石聚
    const gather = prog(tt, 0, 12, EASE.sineInOut);
    const release = prog(tt, 12, 10, EASE.outExpo);
    p.lift -= .05 * gather * (1 - release) - .07 * Math.sin(Math.PI * Math.min(1, prog(tt, 12, 26))) * release;
    p.ringK = 1 - .28 * gather + .5 * release;
    p.rings = Math.max(0, 1 - prog(tt, 14, 20));
    p.glow = p.glow * (1 + .5 * gather) + 1.4 * release;
    // 光柱从凹口往上长：起步慢、越长越快，约 8 帧冲出画面上沿（检查点 1 审查：原来一帧就整根出现）
    p.beamUp = tt < 12 ? -1 : prog(tt, 12, 12, bez(.55, 0, .75, .6));
    // 光柱的芯先比纺锤窄（锚点的剪影在光里还认得出），快盖满前才胀开
    p.beamW = kf(tt, [12, 24, 34, TELEPORT_CUT], [.3, .7, 1.1, 3], [EASE.outExpo, EASE.linear, EASE.inAccel]);
    p.burst = tt < 12 ? 0 : tt - 12;
    p.gap = Math.max(p.gap, 1);
  }
  return p;
};

/** 传送时整屏的白（0–1），场景自己在上面盖一层 */
export const wpFlash = (f: number, teleportAt: number) => kf(f - teleportAt, [22, 38, TELEPORT_CUT], [0, .92, 1], [EASE.inAccel, EASE.linear]);

// ───────── 画 ─────────
function mix(a: string, b: string, k: number) {
  const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
  const c = [16, 8, 0].map((s) => Math.round(((pa >> s) & 255) * (1 - k) + ((pb >> s) & 255) * k));
  return '#' + c.map((v) => v.toString(16).padStart(2, '0')).join('');
}

/** 锚点本体。(x, y) = 石板最前面的底边在画面上的位置，s = 每单位多少像素（s = 1 时激活高 701 px）。
 *  id 要在同一画面里唯一。pose 用 wpPose 算，或者直接给 DORMANT / wpPose(f, {unlockAt: -9999}) 这类 */
export const WaypointArt: React.FC<{pose: WpPose; x: number; y: number; s?: number; pal?: WpPalId | WpPal; id: string; base?: boolean; style?: React.CSSProperties}> = ({
  pose, x, y, s = 1, pal = 'v', id, base = true, style,
}) => {
  const P = palOf(pal);
  const ty = -OFF + SINK * (1 - pose.lift);               // 上半身（截图坐标）往下平移多少
  const L = -360, Wd = 720, T = -1000, Ht = 1080;         // 画布范围（单位）；光柱、光晕溢出画布照样画
  const lit = pose.band < 650;
  const gemC = (k: number) => [mix(P.gemOff, P.gemOn, k), mix(P.gemOffShade, P.gemOnShade, k)];
  const [gL, gR] = gemC(pose.gem);
  const tipY = TIP_REF + ty, gemY = GEM_REF + ty;
  const beamTop = (k: number) => PAD_Y - k * 4200;
  const R = (i: number) => rand(pose.seed * 97 + i);
  return (
    // 第九轮回看（用户 03：「传送锚点为什么一直在抖动？」）：原来 svg 的 width / height / left / top 都按 s 算成小数，
    // 镜头往前走时 s 每帧变一点，浏览器把这几个值吸到整像素，锚点隔几帧跳一下（逐帧测到每 4 帧跳 0.6 px）。
    // 第十轮：svg 元素本身固定在 (0, 0)、一屏大小、不变换；位置和缩放写进 svg 里面一层 <g transform>（和 svg/WaypointV2 同一个改法）
    <svg width={1920} height={1080} viewBox="0 0 1920 1080" overflow="visible" style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', ...style}}>
     <g transform={`translate(${x} ${y}) scale(${s})`}>
      <defs>
        <clipPath id={`${id}-sil`}>{SIL.map((d) => <path key={d} d={d} />)}</clipPath>
        <clipPath id={`${id}-right`}><rect x={0} y={-2000} width={2000} height={4000} /></clipPath>
        <clipPath id={`${id}-left`}><rect x={-2000} y={-2000} width={2000} height={4000} /></clipPath>
        <clipPath id={`${id}-lit`}><rect x={-500} y={pose.band} width={1000} height={2000} /></clipPath>
        {/* 沉着时：凹口前沿挡住插进去的那截 */}
        <clipPath id={`${id}-hole`}><rect x={-2000} y={-6000} width={4000} height={6000 + PAD_Y} /><path d={PAD} /></clipPath>
        <radialGradient id={`${id}-halo`}>
          <stop offset="0" stopColor={P.glow} stopOpacity={.75} />
          <stop offset=".35" stopColor={P.glow} stopOpacity={.32} />
          <stop offset="1" stopColor={P.glow} stopOpacity={0} />
        </radialGradient>
        <linearGradient id={`${id}-band`} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor={P.glow} stopOpacity={0} />
          <stop offset=".5" stopColor={P.glow} stopOpacity={1} />
          <stop offset="1" stopColor={P.glow} stopOpacity={0} />
        </linearGradient>
        <linearGradient id={`${id}-beam`} x1="0" x2="1" y1="0" y2="0">
          <stop offset="0" stopColor={P.glow} stopOpacity={0} />
          <stop offset=".3" stopColor={P.glow} stopOpacity={.55} />
          <stop offset=".5" stopColor={P.glow} stopOpacity={1} />
          <stop offset=".7" stopColor={P.glow} stopOpacity={.55} />
          <stop offset="1" stopColor={P.glow} stopOpacity={0} />
        </linearGradient>
      </defs>

      {base && (
        <g>
          {/* 石板：顶面 + 正面，左边一截暗面；左右两角刻卷纹 */}
          <path d={SLAB_FRONT} fill={P.stone} />
          <path d={SLAB_FRONT} fill={P.stoneShade} clipPath={`url(#${id}-left)`} />
          <path d={SLAB_TOP} fill={P.stoneTop} />
          <path d={curl(-196, SLAB_CY + 4, -1) + ' ' + curl(196, SLAB_CY + 4, 1)} fill="none" stroke={P.groove} strokeWidth={4.5} strokeLinecap="round" />
          {/* 圆台：矮直壁 + 斜坡顶（坡面分格）+ 凹口边一圈小沿 */}
          <path d={DAIS_WALLP} fill={P.stone} />
          <path d={DAIS_WALLP} fill={P.stoneShade} clipPath={`url(#${id}-left)`} />
          <path d={DAIS_SLOPEP} fill={P.stoneTop} />
          <path d={DAIS_SLOPEP} fill={P.stone} clipPath={`url(#${id}-left)`} />
          <path d={DAIS_GROOVES} fill="none" stroke={P.groove} strokeWidth={3.2} strokeLinecap="round" strokeLinejoin="round" />
          <path d={DAIS_LIPP} fill={P.stoneTop} />
          <path d={DAIS_LIPP} fill="none" stroke={P.groove} strokeWidth={3} />
          {/* 凹口：沉睡时暗，激活后亮 */}
          <path d={PAD} fill={mix(P.padOff, P.padOn, pose.pad)} />
        </g>
      )}

      {/* 凹口上的光：漩涡光环（从中心张开、越转越快），解锁浮稳那一下的涟漪 */}
      {pose.pad > 0 && (
        <g>
          <ellipse cx={0} cy={PAD_Y} rx={PAD_R * 1.5} ry={PAD_R * 1.5 * KZ * 1.4} fill={`url(#${id}-halo)`} opacity={.55 * pose.pad * Math.min(1.2, pose.glow + .3)} />
          {[30, 52, 72].map((r0, i) => {
            const k = Math.max(0, Math.min(1, pose.rings * 1.25 - i * .12));
            if (k <= 0) return null;
            const r = r0 * pose.ringK * (.25 + .75 * k);
            const dir = i % 2 ? -1 : 1;
            const dash = [[16, 9], [24, 8, 6, 8], [34, 10]][i];
            return (
              <ellipse key={r0} cx={0} cy={PAD_Y} rx={r} ry={r * KZ} fill="none" stroke={P.ring} strokeWidth={4.2 - i * .5}
                pathLength={100} strokeDasharray={dash.join(' ')} strokeDashoffset={(dir * pose.spin * (1.15 - i * .2) * 100) / (2 * Math.PI)} opacity={k} />
            );
          })}
          {pose.ripple >= 0 && (() => {
            const q = EASE.outExpo(pose.ripple), r = PAD_R + q * 260;
            return <ellipse cx={0} cy={PAD_Y} rx={r} ry={r * KZ} fill="none" stroke={P.glow} strokeWidth={6 * (1 - pose.ripple) + .5} opacity={.9 * (1 - pose.ripple)} />;
          })()}
        </g>
      )}

      {/* 凹口和锥尖之间那一束光、往上飘的光点 */}
      {pose.gap > 0 && (
        <g opacity={pose.gap}>
          <rect x={-58} y={tipY - 10} width={116} height={PAD_Y - tipY + 10} fill={`url(#${id}-beam)`} opacity={.32} />
          {Array.from({length: 9}, (_, i) => {
            const per = 54 + R(i) * 40, age = ((pose.time + R(i + 20) * per) % per) / per;
            const yy = PAD_Y - age * (PAD_Y - tipY + 24), xx = (R(i + 40) - .5) * 84 * (1 - age * .4);
            return <circle key={i} cx={xx} cy={yy} r={2.2 + R(i + 60) * 2.4} fill={P.glow} opacity={Math.sin(Math.PI * age) * .95} />;
          })}
        </g>
      )}

      {/* 上半身：沉着时插在凹口里（凹口前沿挡住下面那截） */}
      <g clipPath={pose.lift < .99 ? `url(#${id}-hole)` : undefined}>
        <g transform={`translate(0 ${ty})`}>
          {/* 碗底在领圈下面 */}
          <path d={CUP} fill={P.body} />
          <path d={CUP} fill={P.bodyShade} clipPath={`url(#${id}-left)`} />
          {/* 领圈：侧面（左暗右亮）、顶面、正面那道 V 形金边 */}
          <path d={COLLAR} fill={P.collar} />
          <path d={COLLAR} fill={P.collarShade} clipPath={`url(#${id}-left)`} />
          <path d={COLLAR_TOP} fill={P.metal} />
          <path d={COLLAR_RIM} fill={P.trimOff} />
          {/* 晶石坐在领圈上、角的中间（底边被轭挡住） */}
          <path d={GEM_L} fill={gR} />
          <path d={GEM_R} fill={gL} />
          <path d={GEM_L + GEM_R} fill="none" stroke={mix(P.gemLine, P.gemEdge, pose.gem)} strokeWidth={3} strokeLinejoin="round" />
          {/* 轭和两只角 */}
          <path d={YOKE} fill={P.metal} />
          <path d={YOKE} fill={P.metalShade} clipPath={`url(#${id}-left)`} />
          <path d={hornGlyph(-42) + hornGlyph(42)} fill={P.collarShade} fillRule="evenodd" />
          {/* 颈、钟、倒锥；圆沿下面一圈暗影 */}
          {[CYL, RING_C, BELL, CONE].map((d) => <path key={d} d={d} fill={P.body} />)}
          <g clipPath={`url(#${id}-left)`}>{[CYL, RING_C, BELL, CONE].map((d) => <path key={d} d={d} fill={P.bodyShade} />)}</g>
          <path d={UNDER_RIM} fill={P.bodyShade} />
          {/* 金边（沉睡色）；亮的那层只在光爬过的地方 */}
          <g>
            {[RING_A, RING_B, RIM].map((d) => <path key={d} d={d} fill={P.trimOff} />)}
            <path d={TRI_L + TRI_R} fill="none" stroke={P.trimOff} strokeWidth={6} strokeLinejoin="round" />
            <g clipPath={`url(#${id}-sil)`}><path d={CHEV} fill={P.trimOff} /></g>
          </g>
          {lit && (
            <g clipPath={`url(#${id}-lit)`}>
              {[RING_A, RING_B, RIM, COLLAR_RIM].map((d) => <path key={d} d={d} fill={P.trimOn} />)}
              <path d={TRI_L + TRI_R} fill="none" stroke={P.trimOn} strokeWidth={6} strokeLinejoin="round" />
              <g clipPath={`url(#${id}-sil)`}><path d={CHEV} fill={P.trimOn} /></g>
            </g>
          )}
          {/* 往上爬的那道光：只在锚点身上 */}
          {pose.bandOn > 0 && (
            <g clipPath={`url(#${id}-sil)`}>
              <rect x={-120} y={pose.band - 26} width={240} height={52} fill={`url(#${id}-band)`} opacity={pose.bandOn} />
            </g>
          )}
        </g>
      </g>

      {/* 晶石的光晕；点亮那一下的四角星（点缀，不占时间） */}
      {pose.glow > 0 && <circle cx={0} cy={gemY} r={150 + 40 * pose.glow} fill={`url(#${id}-halo)`} opacity={Math.min(1, .62 * pose.glow)} />}
      {pose.spark >= 0 && (() => {
        const k = Math.sin(Math.PI * pose.spark) * 40, cy = 128 + ty;
        return <path d={`M0,${cy - k} Q0,${cy} ${k * .5},${cy} Q0,${cy} 0,${cy + k} Q0,${cy} ${-k * .5},${cy} Q0,${cy} 0,${cy - k} Z`} fill={P.glow} />;
      })()}

      {/* 传送：光柱从凹口冲上去，越来越宽；光点顺着光柱往上冲 */}
      {pose.beamUp >= 0 && (
        <g>
          <rect x={-70 * pose.beamW} y={beamTop(pose.beamUp)} width={140 * pose.beamW} height={PAD_Y - beamTop(pose.beamUp)} fill={`url(#${id}-beam)`} />
          <rect x={-16 * pose.beamW} y={beamTop(pose.beamUp)} width={32 * pose.beamW} height={PAD_Y - beamTop(pose.beamUp)} fill={P.glow} />
          {Array.from({length: 22}, (_, i) => {
            const t0 = R(i + 80) * 14, a = pose.burst - t0;
            if (a < 0) return null;
            const yy = PAD_Y - 40 - a * a * (1.6 + R(i + 100) * 2.4), xx = (R(i + 120) - .5) * 150 * Math.min(2.2, pose.beamW);
            return <circle key={i} cx={xx} cy={yy} r={2.5 + R(i + 140) * 3.5} fill={P.glow} opacity={Math.max(0, 1 - a / 34)} />;
          })}
        </g>
      )}
      {/* 到达：光柱从天上落到凹口 */}
      {pose.beamDown >= 0 && pose.beamW > .01 && (() => {
        const front = -4200 + pose.beamDown * (4200 + PAD_Y);
        return (
          <g>
            <rect x={-70 * pose.beamW} y={-4200} width={140 * pose.beamW} height={front + 4200} fill={`url(#${id}-beam)`} />
            <rect x={-16 * pose.beamW} y={-4200} width={32 * pose.beamW} height={front + 4200} fill={P.glow} />
          </g>
        );
      })()}
     </g>
    </svg>
  );
};

/** 方便用：给帧号和事件时刻，直接画 */
export const Waypoint: React.FC<{f: number; x: number; y: number; s?: number; pal?: WpPalId | WpPal; id: string; ev?: WpEvents; base?: boolean}> = ({f, ev, ...rest}) => (
  <WaypointArt pose={wpPose(f, ev)} {...rest} />
);

/** 单独一团锚点的光（不带锚点）：给来信卡用——光一亮，信从光里落出来。
 *  (x, y) = 光心，r = 光晕半径（像素），at = 亮起的那一帧；亮起 10 帧冲到最大、再落到 breath 档跟着 f 呼吸 */
export const WpGlow: React.FC<{f: number; x: number; y: number; r?: number; at?: number; pal?: WpPalId | WpPal; id: string; rays?: boolean}> = ({
  f, x, y, r = 220, at = 0, pal = 'v', id, rays = true,
}) => {
  const P = palOf(pal);
  const t = f - at;
  if (t < 0) return null;
  const k = kf(t, [0, 10, 40], [0, 1.25, 1], [EASE.outExpo, EASE.sineInOut]) * (1 + .1 * Math.sin((2 * Math.PI * Math.max(0, t - 40)) / BOB_P) * prog(t, 40, 60));
  const star = t < 26 ? Math.sin((Math.PI * t) / 26) * r * .42 : 0;
  return (
    <svg width={r * 4} height={r * 4} viewBox={`${-2 * r} ${-2 * r} ${4 * r} ${4 * r}`} style={{position: 'absolute', left: x - 2 * r, top: y - 2 * r, overflow: 'visible'}}>
      <defs>
        <radialGradient id={`${id}-g`}>
          <stop offset="0" stopColor={P.glow} stopOpacity={.9} />
          <stop offset=".3" stopColor={P.glow} stopOpacity={.4} />
          <stop offset="1" stopColor={P.glow} stopOpacity={0} />
        </radialGradient>
      </defs>
      <circle r={r * (.7 + .3 * Math.min(1, k))} fill={`url(#${id}-g)`} opacity={Math.min(1, k)} />
      {rays && star > 0 && <path d={`M0,${-star} Q0,0 ${star * .5},0 Q0,0 0,${star} Q0,0 ${-star * .5},0 Q0,0 0,${-star} Z`} fill={P.glow} />}
    </svg>
  );
};
