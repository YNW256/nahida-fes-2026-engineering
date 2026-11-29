// 第二轮第 7 项：选座图（大合唱名单）。照猫眼、淘票票的在线选座页：
//   顶上影厅名和一道弧线「银幕中央」（这里是舞台）；座位是一格格圆角方块，横平竖直排满整个厅，两条过道留空；
//   左边一条半透明的排号条；正中一条竖虚线（中线），中间一块虚线框「最佳观影区」；左上角一张全厅缩略图；
//   空座白底细边，已选的填绿打勾；下面一块面板：场次信息、已选座位一张张小标签（「5排8座」）、一个「确认选座」按钮。
// 动法：一个人亮一个座位——从最佳观影区第一排正中开始，每排从中间往两边坐满再到下一排；
//   亮的那一下座位弹一下，下面的已选标签从右边推进来一张（写名字和排座），满了整条往左挪；按钮上的人数跟着加。
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {bez} from '../../lib/motion';
import {Cap, FY, V, prog} from '../../travel/kit';
import {program} from '../../pack/program';
import {getCredits} from '../_shared/credits';
import {measure} from './parts';

// 名单：先用 program.json 里全部节目的署名顶上（按第一次出现的顺序，「待补」不算），记下每人第一次出现在哪一站
const people = (() => {
  const seen = new Map<string, number>();
  let st = 0;
  for (const s of program.sequence) {
    if (s.type === 'station') st = s.n;
    if (s.type !== 'card') continue;
    for (const [, n] of getCredits(s.item)) for (const x of n.split('、')) if (x !== '待补' && !seen.has(x)) seen.set(x, st);
  }
  for (const id of Object.keys(program.items)) for (const [, n] of getCredits(id)) for (const x of n.split('、')) if (x !== '待补' && !seen.has(x)) seen.set(x, 0);
  return [...seen.entries()].map(([name, st]) => ({name, st}));
})();

// ───────── 厅：9 排 × 22 座，第 4、18 座后面是过道 ─────────
const ROWS = 9, COLS = 22, SZ = 42, PITCH = 52, AISLE = 26;
const colX = (c: number) => c * PITCH + (c >= 4 ? AISLE : 0) + (c >= 18 ? AISLE : 0);
const GW = colX(COLS - 1) + SZ, GX = 960 - GW / 2, GY = 268;
const sx = (c: number) => GX + colX(c), sy = (r: number) => GY + r * PITCH;
// 最佳观影区：第 4–7 排、第 7–16 座（下标从 0 起）
const BEST = {r0: 3, r1: 6, c0: 6, c1: 15};
// 就座顺序：最佳观影区里一排排往后，每排从左往右（打磨时改的：名字气泡跟着一格格往右挪，眼睛顺着读）
const order = (() => {
  const out: [number, number][] = [];
  for (let r = BEST.r0; r <= BEST.r1; r++) for (let c = BEST.c0; c <= BEST.c1; c++) out.push([r, c]);
  return out;
})();

// 多彩版：按这个人第一次出现的那一站上色
const ST_COLOR = ['#8a8f99', '#e0604f', '#f0a23a', '#e8c43a', '#4fa3d9', '#7a68c9'];

/** 座位：圆角方块；选中填色打勾 */
export const Seat: React.FC<{lit: boolean; color: string}> = ({lit, color}) => (
  <svg width={SZ} height={SZ} viewBox="0 0 42 42" style={{display: 'block', overflow: 'visible'}}>
    <rect x={1.5} y={1.5} width={39} height={39} rx={8} fill={lit ? color : V.paper} stroke={lit ? color : V.mid} strokeWidth={2.5} />
    {lit && <path d="M12,21.5 L18.5,28 L30,15" fill="none" stroke={V.cream} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" />}
  </svg>
);

const T0 = 30, OUTRO = 90;
/** each = 每个人亮座的间隔（帧）。默认 20 帧（三分之一秒）：气泡里的名字停这么久，底下标签条里还能再看一秒多 */
export const seatFrames = (each = 20) => T0 + Math.min(people.length, order.length) * each + OUTRO;
export const SEAT_FRAMES = seatFrames(6);
/** 镜头表要 8 秒：按人数自动排每人几帧（最少 6 帧），余下的都给收尾；名单换了不用改 */
export const SEAT_TOTAL = 480;
export const eachFor = (total: number) => Math.max(6, Math.floor((total - T0 - 60) / Math.min(people.length, order.length)));
const PANEL = {x: 220, y: 806, w: 1480, h: 150};
const STRIP = {x: 640, w: 730};                          // 已选标签那一条

export const SeatMap: React.FC<{pal?: 'green' | 'real'; each?: number; total?: number}> = ({pal = 'green', each: each0 = 6, total}) => {
  const each = total ? eachFor(total) : each0;
  const f = useCurrentFrame();
  const n = Math.min(people.length, order.length);
  const at = (k: number) => T0 + k * each;
  const seated = Math.max(0, Math.min(n, Math.floor((f - T0) / each) + 1));
  // 名字气泡：只有一个，跟着当前的座位走（换人时 6 帧滑过去）；全坐满后再停一会儿淡掉
  const cur = Math.max(0, Math.min(n - 1, Math.floor((f - T0) / each)));
  const seatC = (k: number) => [sx(order[k][1]) + SZ / 2, sy(order[k][0])];
  const mv = cur > 0 ? prog(f, at(cur), 6, bez(.5, 0, .2, 1)) : 1;
  const [bx0, by0] = seatC(Math.max(0, cur - 1)), [bx1, by1] = seatC(cur);
  const bx = bx0 + (bx1 - bx0) * mv, by = by0 + (by1 - by0) * mv;
  const bIn = prog(f, T0, 8, bez(.33, 1, .68, 1)) * (1 - prog(f, at(n - 1) + 50, 12));
  // 镜头：整段慢慢推近最佳观影区一点
  const camS = 1 + .05 * prog(f, 0, total ?? seatFrames(each), bez(.4, 0, .6, 1));
  const camO = `${(sx(BEST.c0) + sx(BEST.c1) + SZ) / 2}px ${(sy(BEST.r0) + sy(BEST.r1) + SZ) / 2}px`;
  const seatOf = new Map(order.slice(0, n).map(([r, c], k) => [`${r}-${c}`, k]));
  const colorOf = (k: number) => (pal === 'real' ? ST_COLOR[people[k].st] : V.g);
  // 已选标签：宽度按名字量；新的一张推进来，整条超出就往左挪
  const label = (k: number) => `${order[k][0] + 1}排${order[k][1] + 1}座`;
  const chipW = (k: number) => Math.max(measure(people[k].name, 23), measure(label(k), 14, 600) * 1.25) + 36;
  const xs: number[] = []; let acc = 0;
  for (let k = 0; k < n; k++) { xs.push(acc); acc += chipW(k) + 12; }
  const over = (k: number) => Math.max(0, xs[k] + chipW(k) - STRIP.w);
  const shift = Array.from({length: n}, (_, k) => (over(k) - (k ? over(k - 1) : 0)) * prog(f, at(k), 10, bez(.5, 0, .2, 1))).reduce((a, b) => a + b, 0);
  return (
    <AbsoluteFill style={{background: V.light, overflow: 'hidden'}}>
      {/* 顶上：影厅名、全厅缩略图、舞台中央 */}
      <div style={{position: 'absolute', left: 0, width: 1920, top: 118, textAlign: 'center', ...FY(700), fontSize: 28, color: V.ink}}>须弥大剧院·1号厅</div>
      <div style={{position: 'absolute', left: 120, top: 120, width: 170, height: 104, borderRadius: 10, background: V.cream, border: `2px solid ${V.mid}`, overflow: 'hidden'}}>
        {Array.from({length: ROWS * COLS}, (_, i) => {
          const r = Math.floor(i / COLS), c = i % COLS, k = seatOf.get(`${r}-${c}`);
          const lit = k !== undefined && f >= at(k);
          return <div key={i} style={{position: 'absolute', left: 10 + colX(c) * .15, top: 12 + r * PITCH * .15, width: 5, height: 5, borderRadius: 1.5, background: lit ? colorOf(k!) : V.mid}} />;
        })}
        <div style={{position: 'absolute', left: 10 + colX(BEST.c0) * .15 - 4, top: 12 + BEST.r0 * PITCH * .15 - 4, width: (colX(BEST.c1) - colX(BEST.c0)) * .15 + 13, height: (BEST.r1 - BEST.r0) * PITCH * .15 + 13, border: `2px solid ${V.g}`, borderRadius: 3}} />
      </div>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${camS})`, transformOrigin: camO}}>
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
        <path d={`M${960 - 330},${222} Q960,${196} ${960 + 330},${222}`} fill="none" stroke={V.mid} strokeWidth={6} strokeLinecap="round" />
        {/* 中线、最佳观影区 */}
        <path d={`M960,${GY - 14} V${sy(ROWS - 1) + SZ + 14}`} stroke={V.shadow} strokeWidth={2} strokeDasharray="6 6" />
        <rect x={sx(BEST.c0) - 9} y={sy(BEST.r0) - 9} width={sx(BEST.c1) + SZ - sx(BEST.c0) + 18} height={sy(BEST.r1) + SZ - sy(BEST.r0) + 18} rx={12} fill="none" stroke={V.g} strokeWidth={2.5} strokeDasharray="9 7" />
      </svg>
      <div style={{position: 'absolute', left: 0, width: 1920, top: 226, textAlign: 'center'}}><Cap size={13} color={V.g}>舞台中央 STAGE</Cap></div>
      {/* 图例（选座页顶上那一行）：可选 / 已选 / 最佳观影区 */}
      <div style={{position: 'absolute', right: 120, top: 150, display: 'flex', alignItems: 'center', gap: 14, ...FY(700), fontSize: 18, color: V.ink}}>
        <div style={{transform: 'scale(.6)', margin: '-8px'}}><Seat lit={false} color={V.g} /></div><span>可选</span>
        <div style={{transform: 'scale(.6)', margin: '-8px 0 -8px 12px'}}><Seat lit color={V.g} /></div><span>已选</span>
        <div style={{width: 30, height: 22, border: `2.5px dashed ${V.g}`, borderRadius: 5, marginLeft: 14}} /><span>最佳观影区</span>
      </div>
      {/* 排号条 */}
      <div style={{position: 'absolute', left: GX - 74, top: GY - 8, width: 34, height: ROWS * PITCH + 6, borderRadius: 17, background: V.mid, opacity: .55}} />
      {Array.from({length: ROWS}, (_, r) => (
        <div key={r} style={{position: 'absolute', left: GX - 74, width: 34, top: sy(r) + 9, textAlign: 'center', ...FY(700), fontSize: 18, color: V.ink}}>{r + 1}</div>
      ))}
      {/* 座位 */}
      {Array.from({length: ROWS * COLS}, (_, i) => {
        const r = Math.floor(i / COLS), c = i % COLS, k = seatOf.get(`${r}-${c}`);
        const lit = k !== undefined && f >= at(k);
        const pop = lit ? 1 + .26 * (1 - prog(f, at(k!), 9, bez(.3, 1.5, .5, 1))) : 1;
        return <div key={i} style={{position: 'absolute', left: sx(c), top: sy(r), transform: `scale(${pop})`}}><Seat lit={lit} color={lit ? colorOf(k!) : V.g} /></div>;
      })}
      {/* 名字气泡：选座页点一个座位时冒出来的那种提示 */}
      {f >= T0 && bIn > 0 && (() => {
        const w = Math.max(150, measure(people[cur].name, 32) + 48);
        return (
          <div style={{position: 'absolute', left: bx - w / 2, top: by - 104, width: w, height: 84, opacity: bIn, transform: `scale(${.9 + .1 * bIn})`, transformOrigin: '50% 100%'}}>
            <div style={{position: 'absolute', inset: 0, borderRadius: 14, background: pal === 'real' ? colorOf(cur) : V.g, boxShadow: `0 6px 0 ${V.shadow}`}} />
            <svg width={24} height={14} style={{position: 'absolute', left: w / 2 - 12, top: 83}}><path d="M0,0 H24 L12,13 Z" fill={pal === 'real' ? colorOf(cur) : V.g} /></svg>
            <div style={{position: 'absolute', left: 0, width: w, top: 10, textAlign: 'center', ...FY(700), fontSize: 32, color: V.cream, whiteSpace: 'nowrap'}}>{people[cur].name}</div>
            <div style={{position: 'absolute', left: 0, width: w, top: 52, textAlign: 'center'}}><Cap size={14} color={V.light}>{label(cur)}</Cap></div>
          </div>
        );
      })()}
      </div>
      {/* 下面的面板：场次、已选座位、确认按钮 */}
      <div style={{position: 'absolute', left: PANEL.x + 10, top: PANEL.y + 12, width: PANEL.w, height: PANEL.h, borderRadius: 20, background: V.shadow, opacity: .6}} />
      <div style={{position: 'absolute', left: PANEL.x, top: PANEL.y, width: PANEL.w, height: PANEL.h, borderRadius: 20, background: V.paper}} />
      <div style={{position: 'absolute', left: PANEL.x + 40, top: PANEL.y + 36}}>
        <div style={{...FY(700), fontSize: 30, color: V.ink}}>终曲·大合唱</div>
        <Cap size={14} color={V.g} style={{marginTop: 12}}>10月27日 21:30·线上</Cap>
      </div>
      <div style={{position: 'absolute', left: STRIP.x, top: PANEL.y + 38, width: STRIP.w, height: 76, overflow: 'hidden', WebkitMaskImage: 'linear-gradient(90deg, transparent 0, #000 60px)'}}>
        {Array.from({length: n}, (_, k) => {
          if (f < at(k)) return null;
          const p = prog(f, at(k), 10, bez(.33, 1, .68, 1));
          return (
            <div key={k} style={{position: 'absolute', left: xs[k] - shift + (1 - p) * 60, top: 0, width: chipW(k), height: 72, borderRadius: 12, opacity: p,
              background: pal === 'real' ? `${colorOf(k)}22` : V.light, border: `2px solid ${pal === 'real' ? colorOf(k) : V.mid}`, boxSizing: 'border-box', padding: '9px 0 0 16px'}}>
              <div style={{...FY(700), fontSize: 23, color: V.ink, whiteSpace: 'nowrap'}}>{people[k].name}</div>
              <Cap size={14} color={V.g} style={{marginTop: 6}}>{label(k)}</Cap>
            </div>
          );
        })}
      </div>
      <div style={{position: 'absolute', left: PANEL.x + PANEL.w - 300, top: PANEL.y + 38, width: 260, height: 74, borderRadius: 37, background: V.g, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10}}>
        <span style={{...FY(700), fontSize: 34, color: V.cream}}>{seated}</span><span style={{...FY(700), fontSize: 24, color: V.cream}}>人 确认就座</span>
      </div>
      {pal === 'real' && (
        <div style={{position: 'absolute', right: 120, top: 196, display: 'flex', gap: 18}}>
          {['开场·主线', ...program.stations].map((c, k) => <div key={c} style={{display: 'flex', alignItems: 'center', gap: 7}}><div style={{width: 16, height: 16, borderRadius: 4, background: ST_COLOR[k]}} /><span style={{...FY(700), fontSize: 16, color: V.ink}}>{c}</span></div>)}
        </div>
      )}
    </AbsoluteFill>
  );
};
