// 换站 T2 · 成都 → 北京（飞机）。规矩和交接见 04_视觉/视觉语言/v3/延伸/transit/记录.md
//
// 来信 2 最后一帧 → 一架飞机从头顶掠过（SVG 会话的 plane_top 机腹剪影，往右上飞，比画面还大）：机翼底下藏着擦屏的分界线，
// 机翼扫过的地方换成机上航线图 → 航线图：成都 → 北京，飞机匀速（两头各 8%），镜头慢半拍跟着 → 快落地的那一拍硬切北京站名卡。
// 航线图照屏与导视的 FlightMap 打磨版：不画陆地，只有经纬格、城市点、云；飞过的一段实线、没飞的一段点。
// FlightMap 只有去程、回程两段且不能传航线，这里按它的画法另画一段（城市坐标、云、飞机图标都 import 它那边的）。
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {Cap, EASE, Plane, Txt, V, prog} from '../../travel/kit';
import {CELL, CITIES} from '../screen/RailNet';
import {Clouds} from '../screen/Weather';
import {LetterEnd, Pt, TransitProps, add, cruise, lagged, lerp, mul, sub} from './common';
import {PLANE_SPLIT, PlaneTop} from './vehicles';

export const T2_FRAMES = 210;
const W = (c: string): Pt => mul(CITIES[c].p, CELL);
// 航线：成都起飞先往东，再转向北京（一段二次曲线）
const ROUTE: [Pt, Pt, Pt] = [W('成都'), [10.5 * CELL, 12.5 * CELL], W('北京')];
const qb = ([a, c, b]: [Pt, Pt, Pt], t: number): Pt => add(add(mul(a, (1 - t) ** 2), mul(c, 2 * t * (1 - t))), mul(b, t * t));
const qd = ([a, c, b]: [Pt, Pt, Pt], t: number): Pt => add(mul(sub(c, a), 2 * (1 - t)), mul(sub(b, c), 2 * t));
const F0 = 14, F1 = T2_FRAMES - 3, T0 = .03, T1 = .985;      // 航线图上的飞机：F0 帧从 3% 出发，最后一帧到 98.5%（快落地）
const tOf = (f: number) => T0 + (T1 - T0) * cruise((f - F0) / (F1 - F0));
const KM = 1520;                                           // 成都—北京约 1520 km；航班号 NH03 照屏与导视北京到达卡（NH + 站号）

// 头顶掠过的大飞机：机头朝 HEAD（往右上），匀速 VP，FC 帧时机身中点过 C0
const HEAD = -12 * Math.PI / 180, DIR: Pt = [Math.cos(HEAD), Math.sin(HEAD)];
const LP = 2000, VP = 120, FC = 18, C0: Pt = [960, 600];
const bigAt = (f: number): Pt => add(C0, mul(DIR, VP * (f - FC)));
/** 飞机局部坐标（单位 = 机身长）→ 屏幕 */
const toScreen = (c: Pt, q: Pt): Pt => [c[0] + LP * (q[0] * DIR[0] - q[1] * DIR[1]), c[1] + LP * (q[0] * DIR[1] + q[1] * DIR[0])];
/** 机翼弦线中点以前（机头那一边）还是来信的画面 */
const aheadPoly = (c: Pt) => {
  const r = PLANE_SPLIT.root, d = sub(PLANE_SPLIT.tip, r);
  const far = (s: number): Pt => [r[0] + d[0] * 5, s * (r[1] + d[1] * 5)];
  return [r, far(1), [10, 2.5] as Pt, [10, -2.5] as Pt, far(-1)].map((q) => toScreen(c, q));
};
const WIPE_END = 64;

const SKY: [number, number, number, number][] = [[3, 11, 2.6, 1], [8.5, 15.5, 3, 1.1], [7, 8.5, 2.4, .9], [12, 10, 2.8, 1], [15.5, 5, 2.6, 1], [10, 3.2, 2.2, .8], [4.5, 17.5, 2.4, .9], [14.5, 13.5, 2.4, .9]];
const fmt = (n: number) => Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');

export const T2Fly: React.FC<TransitProps> = ({under, pal = 'green'}) => {
  const f = useCurrentFrame();
  const t = tOf(f), plane = qb(ROUTE, t), d = qd(ROUTE, t), rot = Math.atan2(d[1], d[0]) * 180 / Math.PI;
  // 镜头：对准飞机最近 30 帧的平均位置（慢半拍），比例从近到稍远
  const cw = lagged((g) => qb(ROUTE, tOf(g)), f, 30);
  const s = lerp(2.05, 1.62, prog(f, 30, 170, EASE.sineInOut));
  const tx = 960 - cw[0] * s, ty = 560 - cw[1] * s;
  const N = 120, pts = Array.from({length: N + 1}, (_, i) => qb(ROUTE, i / N));
  const flown = 'M' + [...pts.filter((_, i) => i / N <= t), plane].map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' L');
  const rest = pts.filter((_, i) => i / N > t && i % 4 === 0);
  const dest = ROUTE[2], breathe = 1 + .12 * Math.sin(f / 9);
  const km = KM * (1 - t), min = Math.ceil(km / 860 * 60);
  const big = bigAt(f);
  const ends = ['成都'];                                    // 起点的名字挪到点的正下方（飞机起飞时压在点上）
  return (
    <AbsoluteFill style={{background: V.light, overflow: 'hidden'}}>
      {/* ───── 机上航线图 ───── */}
      <div style={{position: 'absolute', left: 0, top: 0, transformOrigin: '0 0', transform: `translate(${tx}px, ${ty}px) scale(${s})`}}>
        <Clouds f={f + 400} list={SKY} id="t2-sky" opacity={.8} />
        <svg width={10} height={10} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
          <g stroke={V.mid} strokeWidth={3 / s} opacity={.4}>
            {Array.from({length: 12}, (_, i) => -3 + i * 3).map((x) => <line key={'x' + x} x1={x * CELL} y1={-6 * CELL} x2={x * CELL} y2={30 * CELL} />)}
            {Array.from({length: 12}, (_, i) => -3 + i * 3).map((y) => <line key={'y' + y} x1={-6 * CELL} y1={y * CELL} x2={30 * CELL} y2={y * CELL} />)}
          </g>
          <path d={flown} fill="none" stroke={V.g} strokeWidth={8 / s} strokeLinecap="round" strokeLinejoin="round" />
          {rest.map((p, i) => <circle key={i} cx={p[0]} cy={p[1]} r={4.5 / s} fill={V.g} />)}
          {Object.entries(CITIES).map(([n, c]) => <circle key={n} cx={c.p[0] * CELL} cy={c.p[1] * CELL} r={(c.stop ? 9 : 6) / s} fill={c.stop ? V.g : V.shadow} />)}
          <circle cx={dest[0]} cy={dest[1]} r={18 * breathe / s} fill={V.cream} />
          <circle cx={dest[0]} cy={dest[1]} r={10 / s} fill={V.g} />
        </svg>
        {Object.entries(CITIES).map(([n, c]) => {
          const stop = !!c.stop;
          return ends.includes(n)
            ? <div key={n} style={{position: 'absolute', left: c.p[0] * CELL, top: c.p[1] * CELL + 64 / s, transform: `translateX(-50%) scale(${1 / s})`, transformOrigin: '50% 0'}}>
              <Txt size={34} color={V.g} ls={.04}>{n}</Txt>
            </div>
            : <div key={n} style={{position: 'absolute', left: c.p[0] * CELL + (n === '北京' ? 72 : 14) / s, top: c.p[1] * CELL, transform: `translateY(-50%) scale(${1 / s})`, transformOrigin: '0 50%'}}>
              <Txt size={stop ? 34 : 24} color={stop ? V.g : V.deep} w={stop ? 700 : 600} ls={.04}>{n}</Txt>
            </div>;
        })}
        <div style={{position: 'absolute', left: plane[0], top: plane[1], transform: `translate(-50%, -50%) scale(${1 / s})`}}>
          <div style={{width: 104, height: 104, borderRadius: 52, background: V.cream, boxShadow: `0 0 0 6px ${V.mid}`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <Plane w={76} color={V.g} rot={rot} />
          </div>
        </div>
      </div>
      {/* 数据：屏上的数字直接跳 */}
      <div style={{position: 'absolute', left: 120, bottom: 120, background: V.g, borderRadius: 24, padding: '26px 34px 24px', display: 'flex', gap: 44, alignItems: 'flex-end'}}>
        <div><Cap size={16} color={V.light}>航班 FLIGHT</Cap><Txt size={44} color={V.cream} ls={.06} style={{marginTop: 10}}>NH03</Txt></div>
        <div><Cap size={16} color={V.light}>距目的地 TO GO</Cap>
          <div style={{display: 'flex', alignItems: 'baseline', gap: 8, marginTop: 10}}><Txt size={44} color={V.cream} style={{fontVariantNumeric: 'tabular-nums'}}>{fmt(km)}</Txt><Txt size={20} color={V.light}>km</Txt></div>
        </div>
        <div><Cap size={16} color={V.light}>剩余时间 TIME</Cap><Txt size={44} color={V.cream} style={{marginTop: 10, fontVariantNumeric: 'tabular-nums'}}>{`${Math.floor(min / 60)}:${String(min % 60).padStart(2, '0')}`}</Txt></div>
      </div>
      {/* ───── 来信最后一帧：机翼还没扫到的部分 ───── */}
      {f < WIPE_END && (
        <AbsoluteFill style={{clipPath: `polygon(${aheadPoly(big).map((p) => `${p[0].toFixed(1)}px ${p[1].toFixed(1)}px`).join(', ')})`}}>
          <LetterEnd n={2} under={under} />
        </AbsoluteFill>
      )}
      {/* ───── 头顶掠过的飞机 ───── */}
      {f < WIPE_END && (
        <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
          <g transform={`translate(${big[0]},${big[1]}) rotate(${HEAD * 180 / Math.PI}) scale(${LP})`}><PlaneTop id="t2-big" blur={VP * .12 / LP} native={pal === 'native'} /></g>
        </svg>
      )}
    </AbsoluteFill>
  );
};
