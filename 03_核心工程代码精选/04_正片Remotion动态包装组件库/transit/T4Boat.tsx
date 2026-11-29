// 换站 T4 · 上海 → 黄山（新安江的船）。规矩和交接见 04_视觉/视觉语言/v3/延伸/transit/记录.md
//
// 水路图照游船的「航道图」（长江、莱茵河游船发的那种条状图）：把一路的江拉成一条从左到右的水道，往前 = 往右 = 溯江而上，
// 两岸只标码头和城市点、支流汇进来的口子；不画陆地和省界。水道从上海那头的杭州湾（最宽）一路收窄：
//   杭州湾 → 钱塘江（杭州、闻堰，浦阳江汇入）→ 富春江（富阳、桐庐、梅城，兰江汇入）→ 新安江（建德、千岛湖、深渡、歙县）→ 屯溪。
// 来信 4 最后一帧 → 一条船从左往右穿过画面（俯视，镜头离得很近），船后的开尔文尾迹（半角 19.47°）张开的地方就露出水面 →
// 尾迹盖满画面后镜头拉远、慢半拍跟着船，船匀速溯江到屯溪 → 硬切黄山站名卡。
// 水的物理：
//   尾迹：开尔文尾迹两条边界线和船身夹角 19.47°，不随船速变；边界上是一排斜的散波（和航线约成 35°），船后是横波，波长 2πU²/g；
//         整个波形跟着船走（在船上看是静止的），离船越远越弱。只画在水面上。
//   水流：江水往下游（左）流，流量处处相同，所以流速和河宽成反比：窄的地方水纹跑得快，千岛湖里几乎不动。
import React, {useMemo} from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Cap, EASE, Txt, V, prog} from '../../travel/kit';
import {LetterEnd, Pt, TransitProps, add, clamp01, cruise, lagged, lerp, mul, sub} from './common';
import {BoatTop} from './vehicles';

export const T4_FRAMES = 216;

// ───────── 水道（世界坐标 px）：中线 y(x)、宽 w(x) ─────────
const X_SH = -700, X_END = 3900;                        // 上海、屯溪
const WK: [number, number][] = [                       // 宽度关键点（x, 宽）
  [-1400, 560], [-700, 430], [-200, 330], [300, 210], [520, 120], [800, 96], [1100, 84], [1500, 76], [2000, 70], [2250, 64],
  [2500, 58], [2650, 120], [2800, 210], [3000, 230], [3180, 140], [3300, 60], [3600, 50], [3900, 44], [4300, 40],
];
const widthAt = (x: number) => {
  if (x <= WK[0][0]) return WK[0][1];
  for (let i = 0; i < WK.length - 1; i++) {
    const [xa, wa] = WK[i], [xb, wb] = WK[i + 1];
    if (x <= xb) { const u = (x - xa) / (xb - xa); return lerp(wa, wb, (1 - Math.cos(Math.PI * u)) / 2); }
  }
  return WK[WK.length - 1][1];
};
const midY = (x: number) => 46 * Math.sin(x / 430 + .6) + 22 * Math.sin(x / 190 + 2.1) - 30 * clamp01((x + 200) / 1200);

// 沿江的点：码头 / 城市（side：标在北岸 -1 还是南岸 1）
type Stop = {n: string; x: number; side: 1 | -1; big?: boolean};
const STOPS: Stop[] = [
  {n: '上海', x: X_SH, side: -1, big: true}, {n: '杭州', x: 560, side: -1, big: true}, {n: '富阳', x: 1300, side: -1},
  {n: '桐庐', x: 1760, side: 1}, {n: '建德', x: 2420, side: -1}, {n: '千岛湖', x: 2900, side: -1}, {n: '深渡', x: 3360, side: 1},
  {n: '歙县', x: 3640, side: -1}, {n: '屯溪', x: X_END, side: 1, big: true},
];
// 支流汇进来的口子：浦阳江（钱塘江、富春江分界）、兰江（富春江、新安江分界）、练江
const TRIBS: {n: string; x: number; side: 1 | -1; dx: number}[] = [{n: '浦阳江', x: 1040, side: 1, dx: -90}, {n: '兰江', x: 2200, side: 1, dx: 60}, {n: '练江', x: 3560, side: -1, dx: -40}];
// 三段江名
const REACHES: {n: string; en: string; a: number; b: number}[] = [
  {n: '钱塘江', en: 'QIANTANG RIVER', a: 300, b: 1040}, {n: '富春江', en: 'FUCHUN RIVER', a: 1040, b: 2200}, {n: '新安江', en: "XIN'AN RIVER", a: 2200, b: X_END},
];

const buildWater = () => {
  const xs = Array.from({length: 241}, (_, i) => -1600 + i * 25);
  const top = xs.map((x) => [x, midY(x) - widthAt(x) / 2] as Pt), bot = xs.map((x) => [x, midY(x) + widthAt(x) / 2] as Pt).reverse();
  const band = 'M' + [...top, ...bot].map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' L') + ' Z';
  const tribs = TRIBS.map((t) => {
    const y0 = midY(t.x) + t.side * widthAt(t.x) * .4;
    return `M${t.x - 18},${y0} C${t.x - 18},${y0 + t.side * 160} ${t.x + t.dx - 10},${y0 + t.side * 260} ${t.x + t.dx - 14},${y0 + t.side * 420} L${t.x + t.dx + 14},${y0 + t.side * 420} C${t.x + t.dx + 10},${y0 + t.side * 260} ${t.x + 18},${y0 + t.side * 160} ${t.x + 18},${y0} Z`;
  });
  // 水纹的流动时间表：τ(x) = ∫ dx / u(x)，u = Q / w（往左流）
  const Q = 320;
  const tx: number[] = [], tau: number[] = [];
  let acc = 0;
  for (let x = -1600; x <= 4400; x += 10) { tx.push(x); tau.push(acc); acc += 10 / (Q / widthAt(x)); }
  return {band, tribs, tx, tau, Q};
};
type Water = ReturnType<typeof buildWater>;
/** 流动时间 τ → x（二分） */
const xOfTau = (w: Water, t: number) => {
  let a = 0, b = w.tau.length - 1;
  if (t <= 0) return w.tx[0];
  if (t >= w.tau[b]) return w.tx[b];
  while (b - a > 1) { const m = (a + b) >> 1; if (w.tau[m] < t) a = m; else b = m; }
  return lerp(w.tx[a], w.tx[b], (t - w.tau[a]) / (w.tau[b] - w.tau[a]));
};

// ───────── 船：沿中线匀速，两头各 8% ─────────
const F_GO = 0, F_ARR = T4_FRAMES - 4;
const X_START = X_SH + 40;
const boatX = (f: number) => lerp(X_START, X_END, cruise((f - F_GO) / (F_ARR - F_GO), 0, .07));   // 进画面时已经在开，只在到屯溪那头减速
const boatAt = (f: number): Pt => { const x = boatX(f); return [x, midY(x)]; };
const headingOf = (x: number) => Math.atan2(midY(x + 8) - midY(x - 8), 16);
const BOAT_L = 120;                                      // 船长（世界 px）
const KELVIN = Math.asin(1 / 3);                         // 19.47°
const LAMBDA = .8 * BOAT_L;                              // 横波波长（取船长的 0.8，约等于 Fr ≈ 0.36 的航速）

// ───────── 镜头：开头贴近（4 倍）看船穿过画面，尾迹盖满后拉远、慢半拍跟着船 ─────────
const S_NEAR = 6, S_FAR = .7;
const NEAR_C: Pt = [X_START + 220, midY(X_START + 220)];         // 第 0 帧船头刚好在画面左缘
/** 船尾在屏幕上的位置和船头朝向（贴近的那段镜头不动） */
const nearStern = (f: number) => {
  const bp = boatAt(f), hd = headingOf(bp[0]);
  const st = sub(bp, mul([Math.cos(hd), Math.sin(hd)], BOAT_L / 2));
  return {p: [960 + (st[0] - NEAR_C[0]) * S_NEAR, 540 + (st[1] - NEAR_C[1]) * S_NEAR] as Pt, hd};
};
/** 尾迹楔形第一次盖满整个画面（四个角都落在 19.47° 以内，留 0.6° 余量）的那一帧 */
const T_COVER = (() => {
  for (let f = 0; f < 150; f++) {
    const {p, hd} = nearStern(f), back = hd + Math.PI;
    const ok = ([[0, 0], [1920, 0], [0, 1080], [1920, 1080]] as Pt[]).every((q) => {
      const a = Math.atan2(q[1] - p[1], q[0] - p[0]) - back;
      return Math.abs(Math.atan2(Math.sin(a), Math.cos(a))) < KELVIN - .01;
    });
    if (ok) return f;
  }
  return 150;
})();
const T_PULL = T_COVER + 2, T_PULLED = T_PULL + 54;
const camAt = (f: number): {s: number; c: Pt} => {
  const k = prog(f, T_PULL, T_PULLED - T_PULL, EASE.move);   // 拉远缓出
  const s = S_NEAR * Math.pow(S_FAR / S_NEAR, k);        // 按对数插值，拉远的速度看起来是匀的
  const follow = add(lagged(boatAt, f, 36), [300, 40]);   // 船在画面里略靠左，前面留空
  return {s, c: [lerp(NEAR_C[0], follow[0], k), lerp(NEAR_C[1], follow[1], k)]};
};

/** 尾迹：在船的坐标系里画（船头朝 +x，原点在船尾）。len = 画多长 */
const Wake: React.FC<{len: number; s: number}> = ({len, s}) => {
  const tk = Math.tan(KELVIN);
  const feathers: React.ReactNode[] = [];
  for (let d = 30; d < len; d += 34) {
    const fade = Math.pow(30 / d, 1 / 3), half = d * tk;
    const l = 16 + d * .03;
    [1, -1].forEach((sd) => {
      // 散波：在尾迹边界上，波峰和航线约成 35°，往里斜
      const a = (180 - 35.26) * Math.PI / 180;
      const x0 = -d, y0 = sd * half;
      feathers.push(<line key={`${d}${sd}`} x1={x0} y1={y0} x2={x0 + Math.cos(a) * l} y2={y0 - sd * Math.sin(a) * l} stroke={V.cream} strokeWidth={Math.max(2.4 / s, 3.2 * fade)} strokeLinecap="round" opacity={.9 * fade + .1} />);
    });
  }
  const trans: React.ReactNode[] = [];
  for (let k = 1; k * LAMBDA < len * .7; k++) {
    const d = k * LAMBDA, half = d * tk * .8, fade = Math.pow(1 / k, .5);
    trans.push(<path key={k} d={`M${-d - half * .25},${-half} Q${-d + half * .1},0 ${-d - half * .25},${half}`} fill="none" stroke={V.cream} strokeWidth={Math.max(2 / s, 3 * fade)} opacity={.75 * fade} strokeLinecap="round" />);
  }
  return (
    <g>
      {trans}
      {feathers}
      {/* 船头推开的两道浪 */}
      <path d={`M${BOAT_L + 6},0 L${BOAT_L * .55},${-BOAT_L * .2} M${BOAT_L + 6},0 L${BOAT_L * .55},${BOAT_L * .2}`} stroke={V.cream} strokeWidth={Math.max(2.4 / s, 4)} strokeLinecap="round" fill="none" />
      {/* 船尾翻起的白水 */}
      <path d={`M0,${-BOAT_L * .1} Q${-BOAT_L * .6},0 0,${BOAT_L * .1}`} fill={V.cream} opacity={.8} />
    </g>
  );
};

export const T4Boat: React.FC<TransitProps> = ({under, pal = 'green'}) => {
  const f = useCurrentFrame();
  const W = useMemo(buildWater, []);
  const native = pal === 'native';
  const water = native ? '#9fd0e8' : V.mid, bank = native ? '#6fb3d6' : V.shadow, ripple = native ? '#e6f4fb' : V.light;
  const {s, c} = camAt(f);
  const tx = 960 - c[0] * s, ty = 540 - c[1] * s;
  const sc = (p: Pt): Pt => [tx + p[0] * s, ty + p[1] * s];
  const bp = boatAt(f), hd = headingOf(bp[0]);
  const bl = BOAT_L * Math.max(1, 1 / s);                   // 拉远以后船按图标处理：屏幕上不小于 BOAT_L 像素
  const stern = sub(bp, mul([Math.cos(hd), Math.sin(hd)], bl / 2));
  // 尾迹在屏幕上的楔形（揭开新画面用）：顶点在船尾，两条边往后张 19.47°
  const ss = sc(stern), back = hd + Math.PI;
  const edge = (sd: 1 | -1): Pt => { const a = back + sd * KELVIN; return [ss[0] + Math.cos(a) * 9000, ss[1] + Math.sin(a) * 9000]; };
  const wedge = [ss, edge(1), edge(-1)];
  // 水纹：220 条，每条按流动时间往左漂（按流动时间均匀撒，所以单位面积的条数处处一样）
  const streaks = Array.from({length: 220}, (_, i) => {
    const per = W.tau[W.tau.length - 1];
    const t = ((i * 0.618 * per + f) % per + per) % per;
    const x = xOfTau(W, per - t), w = widthAt(x), u = W.Q / w;
    const eta = (((i * 0.37) % 1) - .5) * .7;
    const y = midY(x) + eta * w, l = Math.min(70, 10 + u * 3.2);
    return <line key={i} x1={x} y1={y} x2={x + l} y2={y} stroke={ripple} strokeWidth={4 / Math.max(s, 1)} strokeLinecap="round" opacity={.85} />;
  });
  const progress = clamp01((bp[0] - X_START) / (X_END - X_START));
  return (
    <AbsoluteFill style={{background: V.cream, overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: 0, top: 0, transformOrigin: '0 0', transform: `translate(${tx}px, ${ty}px) scale(${s})`}}>
        <svg width={10} height={10} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
          <defs><clipPath id="t4-water"><path d={W.band} />{W.tribs.map((d, i) => <path key={i} d={d} />)}</clipPath></defs>
          {/* 里程格：每 500 px 一道竖线（航道图的里程桩） */}
          <g stroke={V.light} strokeWidth={3 / s}>
            {Array.from({length: 14}, (_, i) => -1500 + i * 500).map((x) => <line key={x} x1={x} y1={-1200} x2={x} y2={1200} />)}
            {[-600, -300, 300, 600].map((y) => <line key={y} x1={-1700} y1={y} x2={4500} y2={y} />)}
          </g>
          {W.tribs.map((d, i) => <path key={i} d={d} fill={water} stroke={bank} strokeWidth={3 / s} />)}
          <path d={W.band} fill={water} stroke={bank} strokeWidth={3 / s} />
          <g clipPath="url(#t4-water)">
            {streaks}
            {/* 千岛湖里的小岛 */}
            {[[2760, -40, 26], [2850, 50, 18], [2930, -70, 14], [3020, 30, 30], [3100, -30, 16], [2980, 90, 12]].map(([x, y, r], i) => <circle key={i} cx={x} cy={midY(x) + y} r={r} fill={V.cream} stroke={bank} strokeWidth={3 / s} />)}
            <g transform={`translate(${stern[0]},${stern[1]}) rotate(${hd * 180 / Math.PI})`}><g transform={`scale(${bl / BOAT_L})`}><Wake len={f < T_COVER + 6 ? 1400 : 700} s={s * bl / BOAT_L} /></g></g>
          </g>
          {/* 航线：已经走过的一段 */}
          <path d={'M' + Array.from({length: 80}, (_, i) => lerp(X_START, bp[0], i / 79)).map((x) => `${x.toFixed(1)},${midY(x).toFixed(1)}`).join(' L')} fill="none" stroke={V.g} strokeWidth={6 / Math.max(s, .5)} strokeDasharray={`${14 / s} ${12 / s}`} />
          {/* 码头点 */}
          {STOPS.map((p) => {
            const y = midY(p.x) + p.side * (widthAt(p.x) / 2 + 22);
            const reached = bp[0] >= p.x - 4;
            return <circle key={p.n} cx={p.x} cy={y} r={(p.big ? 15 : 10) / Math.min(s, 1.4)} fill={reached ? V.g : V.cream} stroke={V.g} strokeWidth={5 / Math.min(s, 1.4)} />;
          })}
          {/* 船 */}
          <g transform={`translate(${bp[0]},${bp[1]}) rotate(${hd * 180 / Math.PI}) scale(${bl})`}><BoatTop native={native} /></g>
        </svg>
        {/* 地名、江名：只随镜头移动，不随比例变大小 */}
        {STOPS.map((p) => {
          const y = midY(p.x) + p.side * (widthAt(p.x) / 2 + 22 + 30 / Math.min(s, 1.4));
          return (
            <div key={p.n} style={{position: 'absolute', left: p.x, top: y, transform: `translate(-50%, ${p.side < 0 ? '-100%' : '0%'}) scale(${1 / s})`, transformOrigin: `50% ${p.side < 0 ? '100%' : '0%'}`, whiteSpace: 'nowrap'}}>
              <Txt size={p.big ? 40 : 28} color={p.big ? V.g : V.deep} w={p.big ? 700 : 600} ls={.04}>{p.n}</Txt>
            </div>
          );
        })}
        {TRIBS.map((t) => {
          const y0 = midY(t.x) + t.side * widthAt(t.x) * .4 + t.side * 300;
          return <div key={t.n} style={{position: 'absolute', left: t.x + t.dx + 34, top: y0, transform: `translateY(-50%) scale(${1 / s})`, transformOrigin: '0 50%', whiteSpace: 'nowrap'}}><Txt size={22} color={V.shadow} w={600} ls={.06}>{t.n}</Txt></div>;
        })}
        {REACHES.map((r) => {
          const xm = (r.a + r.b) / 2 + (r.n === '新安江' ? -380 : 0);
          return (
            <div key={r.n} style={{position: 'absolute', left: xm, top: midY(xm) - widthAt(xm) / 2 - 150 / Math.min(s, 1), transform: `translate(-50%, -100%) scale(${1 / s})`, transformOrigin: '50% 100%', textAlign: 'center', whiteSpace: 'nowrap'}}>
              <Txt size={58} color={V.g} ls={.18}>{r.n}</Txt>
              <Cap size={15} color={V.g} style={{marginTop: 10}}>{r.en}</Cap>
            </div>
          );
        })}
      </div>
      {/* 航道图的抬头：在屏幕上固定 */}
      <div style={{position: 'absolute', left: 120, top: 120}}>
        <Cap size={18} color={V.g}>溯江而上 UPSTREAM</Cap>
        <div style={{marginTop: 16, width: 360, height: 8, borderRadius: 4, background: V.light, position: 'relative'}}>
          <div style={{position: 'absolute', left: 0, top: 0, height: 8, borderRadius: 4, width: `${progress * 100}%`, background: V.g}} />
        </div>
      </div>
      {/* 来信最后一帧：尾迹还没张到的地方 */}
      {f < T_COVER + 2 && (
        <AbsoluteFill style={{clipPath: `polygon(evenodd, 0px 0px, 1920px 0px, 1920px 1080px, 0px 1080px, 0px 0px, ${wedge.map((p) => `${p[0].toFixed(1)}px ${p[1].toFixed(1)}px`).join(', ')}, ${wedge[0][0].toFixed(1)}px ${wedge[0][1].toFixed(1)}px)`}}>
          <LetterEnd n={4} under={under} />
        </AbsoluteFill>
      )}
      {/* 贴近的那几帧：船压在来信画面上面 */}
      {f < T_COVER + 2 && (
        <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
          <g transform={`translate(${tx},${ty}) scale(${s})`}>
            <g transform={`translate(${bp[0]},${bp[1]}) rotate(${hd * 180 / Math.PI}) scale(${bl})`}><BoatTop native={native} /></g>
          </g>
        </svg>
      )}
    </AbsoluteFill>
  );
};
