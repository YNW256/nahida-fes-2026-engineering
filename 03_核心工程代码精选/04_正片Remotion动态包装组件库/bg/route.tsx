// 路线大弧：这一章的交通路线画成两三条半透明的大弧，从左下斜穿到右上（大屏的构图规矩：一条斜线把左下和右上连起来）。
// 地铁线（45° 折角的两条色带 + 站点）、高铁轨道（道床 + 两根轨 + 轨枕）、江水（宽水带 + 水纹往下游走）、
// 绿皮铁轨和电线（轨道 + 一跨一跨垂下来的电线）、航线（点线大弧）、索道（两根直缆 + 一个小轿厢）、须弥线（大点线）。
// 坐标是这一层的世界坐标：按 period 沿 x 重复，镜头走到哪都有一两条穿过画面。
import React from 'react';
import {BgPal, V, mix} from './pal';

export type RouteKind = 'metro' | 'hsr' | 'river' | 'rail' | 'flight' | 'cable' | 'journey';

/** 一段三次曲线的点（采样用） */
const cub = (a: number[], t: number) => {
  const u = 1 - t;
  return [0, 1].map((i) => u * u * u * a[i] + 3 * u * u * t * a[2 + i] + 3 * u * t * t * a[4 + i] + t * t * t * a[6 + i]);
};
/** 一段三次曲线上 t 处的切线角（度） */
const cubAng = (a: number[], t: number) => {
  const p = cub(a, Math.max(0, t - .002)), q = cub(a, Math.min(1, t + .002));
  return Math.atan2(q[1] - p[1], q[0] - p[0]) * 180 / Math.PI;
};
/** 江面的浪尖：两头尖的一小片（不是车道虚线，检查点 2 审查第 4 条），沿着水流方向摆，随水往下游漂 */
const crests = (segs: number[][], lanes: number[], f: number, fill: string, n = 9, len = 90) => (
  <g fill={fill}>
    {segs.flatMap((a, si) => lanes.flatMap((o, li) => Array.from({length: n}, (_, i) => {
      const t = ((i + .37 * li + f * .004 * (1 + li * .2)) % n) / n, [x, y] = cub(a, t), ang = cubAng(a, t);
      const L = len * (.7 + .3 * ((i * 7 + li * 3) % 5) / 4), w = 7;
      return <path key={`${si}-${li}-${i}`} transform={`translate(${x.toFixed(1)} ${(y + o).toFixed(1)}) rotate(${ang.toFixed(1)})`} d={`M${-L / 2},0 Q0,${-w} ${L / 2},0 Q0,${w * .35} ${-L / 2},0 Z`} />;
    })))}
  </g>
);
const C = (a: number[]) => `M${a[0]},${a[1]} C${a[2]},${a[3]} ${a[4]},${a[5]} ${a[6]},${a[7]}`;

const PERIOD: Record<RouteKind, number> = {metro: 2600, hsr: 2400, river: 3000, rail: 2400, flight: 2200, cable: 2800, journey: 2200};
const PHASE: Record<RouteKind, number> = {metro: 0, hsr: 1300, river: 400, rail: 900, flight: 1700, cable: 2200, journey: 600};

const One: React.FC<{kind: RouteKind; x0: number; p: BgPal; f: number}> = ({kind, x0, p, f}) => {
  const [c0, c1, c2] = p.arc;
  if (kind === 'metro') {
    const line = (o: number) => `M${x0 - 300},${1180 + o} L${x0 + 360 - o * .41},${520 + o} Q${x0 + 400},${480 + o} ${x0 + 470},${480 + o} L${x0 + 1220},${480 + o} Q${x0 + 1290},${480 + o} ${x0 + 1330 + o * .41},${440 + o} L${x0 + 1760 + o * .41},${10 + o} Q${x0 + 1800},${-30 + o} ${x0 + 1870},${-30 + o} L${x0 + 2700},${-30 + o}`;
    return (
      <g fill="none" strokeLinecap="round" strokeLinejoin="round">
        <path d={line(0)} stroke={c0} strokeWidth={46} />
        <path d={line(78)} stroke={c1} strokeWidth={30} />
        {[[x0 + 700, 480], [x0 + 1050, 480], [x0 + 2100, -30]].map(([x, y]) => <circle key={x} cx={x} cy={y + 39} r={52} fill={p.skyTop} stroke={c2} strokeWidth={14} />)}
      </g>
    );
  }
  if (kind === 'hsr' || kind === 'rail') {
    const lo = kind === 'rail' ? 220 : 0;
    const a = [x0 - 400, 1300, x0 + 400, 1000 + lo * .4, x0 + 900, 620 + lo, x0 + 2600, 360 + lo];
    const d = C(a);
    return (
      <g fill="none">
        <path d={d} stroke={c0} strokeWidth={kind === 'rail' ? 150 : 190} strokeLinecap="round" />
        <path d={d} stroke={c1} strokeWidth={kind === 'rail' ? 96 : 118} strokeDasharray="12 34" />
        <path d={d} stroke={c2} strokeWidth={kind === 'rail' ? 74 : 92} opacity={0} />
        {[-1, 1].map((s) => <path key={s} d={d} stroke={c2} strokeWidth={9} transform={`translate(${s * 22} ${s * 30})`} />)}
        {kind === 'rail' && <Wires x0={x0} p={p} />}
      </g>
    );
  }
  if (kind === 'river') {
    const a = [x0 - 700, 1350, x0 + 200, 760, x0 + 1300, 980, x0 + 2700, 420];
    const d = C(a);
    return (
      <g fill="none" strokeLinecap="round">
        <path d={d} stroke={c0} strokeWidth={420} />
        <path d={d} stroke={c1} strokeWidth={250} opacity={.5} />
        {crests([a], [-120, -40, 50, 130], f, c2, 10)}
      </g>
    );
  }
  if (kind === 'flight' || kind === 'journey') {
    const big = kind === 'journey';
    const arcs = big ? [[x0 - 300, 1150, x0 + 300, 300, x0 + 1300, 60, x0 + 2300, 260]] : [[x0 - 300, 1100, x0 + 400, 200, x0 + 1400, 0, x0 + 2200, 520], [x0 + 100, 1250, x0 + 900, 620, x0 + 1700, 420, x0 + 2600, 150]];
    return (
      <g>
        {arcs.map((a, j) => Array.from({length: big ? 70 : 90}, (_, i) => {
          const [x, y] = cub(a, i / (big ? 69 : 89));
          return <circle key={`${j}-${i}`} cx={x} cy={y} r={big ? 13 : j ? 7 : 10} fill={j ? c1 : c2} />;
        }))}
        {!big && <path d={C(arcs[0].map((v, i) => v + (i % 2 ? 70 : 40)))} fill="none" stroke={c0} strokeWidth={26} strokeLinecap="round" />}
      </g>
    );
  }
  // cable：两根直缆从左下斜上到右上，轿厢沿着慢慢走
  const A = [x0 - 300, 900], B = [x0 + 2500, -40];
  const t = ((f / 60) * .012 + .35) % 1, cx = A[0] + (B[0] - A[0]) * t, cy = A[1] + (B[1] - A[1]) * t;
  const ang = Math.atan2(B[1] - A[1], B[0] - A[0]) * 180 / Math.PI;
  return (
    <g>
      {[0, 26].map((o) => <line key={o} x1={A[0]} y1={A[1] + o} x2={B[0]} y2={B[1] + o} stroke={c2} strokeWidth={6} />)}
      <g transform={`translate(${cx} ${cy + 13})`}>
        <rect x={-4} y={0} width={8} height={70} fill={c2} />
        <g transform={`rotate(${ang * 0})`}><rect x={-70} y={66} width={140} height={86} rx={16} fill={c2} /><rect x={-56} y={80} width={112} height={34} rx={8} fill={c0} /></g>
      </g>
    </g>
  );
};

/** 绿皮的电线：一跨一跨垂下来（悬链），杆子很细 */
const Wires: React.FC<{x0: number; p: BgPal}> = ({x0, p}) => {
  const span = 700, poles = [0, 1, 2, 3].map((i) => x0 - 300 + i * span);
  return (
    <g>
      {poles.map((x) => <rect key={x} x={x - 7} y={60} width={14} height={1100} fill={p.arc[1]} />)}
      {poles.slice(0, -1).map((x) => [120, 160, 230].map((y, j) => <path key={`${x}-${y}`} d={`M${x},${y} Q${x + span / 2},${y + 70 - j * 12} ${x + span},${y}`} fill="none" stroke={p.arc[2]} strokeWidth={j === 2 ? 5 : 4} />))}
    </g>
  );
};

/** 一章的路线层（世界坐标，左端 x = −800，到 width） */
/** 「路线大弧主导」家族专用：两三条宽弧绕着卡走——从左下角沿卡的下边扫过去，再从卡的右边升到右上角，整条露在卡外的留白里。
 *  第一种路线画宽（江水一整条宽带 / 铁路道床 + 轨枕 + 两根轨 / 地铁三条色带 / 航线大点），第二种路线在外侧平行一条细的。屏幕坐标，外面按视差 .55 横移 */
export const Swoosh: React.FC<{kinds: RouteKind[]; p: BgPal; f: number}> = ({kinds, p, f}) => {
  const to = lum(p.skyLow) > .75 ? V.g : V.cream, c = p.arc.map((x, i) => mix(x, to, [.5, .6, .72][i]));
  const path = (o: number) => `M${-300},${1000 + o} C${500},${930 + o} ${1450 + o * .4},${1010 + o * .2} ${1720 + o},${700} S${1860 + o},${120} ${2150 + o},${-260}`;
  /** 同一条弧的两段三次曲线（取样放浪尖用；第二段的第一个控制点是 S 的反射点） */
  const segs = (o: number) => [[-300, 1000 + o, 500, 930 + o, 1450 + o * .4, 1010 + o * .2, 1720 + o, 700], [1720 + o, 700, 1990 + o * 1.6, 390 - o * .2, 1860 + o, 120, 2150 + o, -260]];
  const one = (k: RouteKind, o: number, wide: boolean) => {
    const d = path(o), W = wide ? 1 : .45;
    if (k === 'river') return <g key={k + o}><path d={d} stroke={c[0]} strokeWidth={300 * W} fill="none" /><path d={d} stroke={c[1]} strokeWidth={170 * W} fill="none" opacity={.6} />
      {crests(segs(o), [-70 * W, 0, 70 * W], f, c[2], 8, 110)}</g>;
    if (k === 'hsr' || k === 'rail') return <g key={k + o}><path d={d} stroke={c[0]} strokeWidth={200 * W} fill="none" /><path d={d} stroke={c[1]} strokeWidth={130 * W} fill="none" strokeDasharray="14 38" />
      {[-1, 1].map((sg) => <path key={sg} d={path(o + sg * 30 * W)} stroke={c[2]} strokeWidth={10} fill="none" />)}</g>;
    if (k === 'metro') return <g key={k + o}>{[-1, 0, 1].map((i) => <path key={i} d={path(o + i * 70 * W)} stroke={c[(i + 1) % 3]} strokeWidth={46 * W} fill="none" strokeLinecap="round" />)}</g>;
    if (k === 'cable') return <g key={k + o}>{[0, 28].map((dy) => <path key={dy} d={path(o + dy)} stroke={c[2]} strokeWidth={8} fill="none" />)}</g>;
    // flight / journey：一排大点 + 一条实线
    // 航线：一条宽的天带（和江水、道床一样是一整条大形），上面一排大点（检查点 4：只画细线和点，黄山的大弧和大特写分不出来）
    return <g key={k + o}><path d={d} stroke={c[0]} strokeWidth={200 * W} fill="none" strokeLinecap="round" /><path d={d} stroke={c[2]} strokeWidth={26 * W} fill="none" strokeDasharray={`0 ${54 * W}`} strokeLinecap="round" /></g>;
  };
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
      {one(kinds[0], 0, true)}
      {kinds[1] && one(kinds[1], 230, false)}
    </svg>
  );
};

const lum = (c: string) => { const n = parseInt(c.slice(1), 16); return (.3 * (n >> 16) + .59 * ((n >> 8) & 255) + .11 * (n & 255)) / 255; };
/** strong：「路线大弧主导」家族——大弧要读成实实在在的几条大形：颜色往和天相反的方向推一档（浅底推深、绿底推亮），几乎不透明 */
/** 路线大弧画在远景城后面、不透明（检查点 3 统一决定第 2 条：路线不能半透明地叠在地标上）：颜色预先和天色混好（按原来的透明度），整组不透明度 1，地标把它挡住 */
export const Routes: React.FC<{kinds: RouteKind[]; p: BgPal; f: number; width: number; bold?: boolean; strong?: boolean; op?: number}> = ({kinds, p, f, width, bold, strong, op = 1}) => {
  const to = lum(p.skyLow) > .75 ? V.g : V.cream;
  const k = Math.min(.92, p.arcK * (bold ? 1.65 : 1)) * op;
  const pp: BgPal = strong ? {...p, arc: p.arc.map((c, i) => mix(c, to, [.55, .65, .75][i])) as [string, string, string]} : {...p, arc: p.arc.map((c) => mix(p.skyLow, c, k)) as [string, string, string]};
  return (
    <svg width={width} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
      <g opacity={strong ? .95 : 1}>
        {kinds.map((k) => {
          const xs: number[] = [];
          for (let x = -2600 + PHASE[k]; x < width + 800; x += PERIOD[k]) xs.push(x);
          return <g key={k}>{xs.map((x) => <One key={x} kind={k} x0={x} p={pp} f={f} />)}</g>;
        })}
      </g>
    </svg>
  );
};
