// 一台热敏小票机（照前出纸的收银小票机，如 Epson TM-T82 一类）：深灰机身、顶面一道出纸口、口前一条锯齿撕纸刀、
//   正面一条上盖接缝、电源灯和走纸键、铭牌。坐标原点 = 出纸口中点；纸从口里往上走。
//   分两层画：back 在纸后面（顶面后半、口里的暗缝），front 在纸前面（口前的唇和撕纸刀、正面），纸从缝里出来——口的前沿压着纸。
import React from 'react';
import {PIX} from './Receipt';

const HW = 384;                                   // 机身半宽
const C = {top: '#3d4540', topFront: '#353c38', face: '#2a302c', seam: '#1b201d', rim: '#5c6760', slot: '#070908', blade: '#a9b1ab', bladeDk: '#7d8680', led: '#a6d83c'};

const rr = (x: number, y: number, w: number, h: number, r: [number, number, number, number]) =>
  `M${x + r[0]},${y} H${x + w - r[1]} Q${x + w},${y} ${x + w},${y + r[1]} V${y + h - r[2]} Q${x + w},${y + h} ${x + w - r[2]},${y + h} H${x + r[3]} Q${x},${y + h} ${x},${y + h - r[3]} V${y + r[0]} Q${x},${y} ${x + r[0]},${y} Z`;

export const PrinterBack: React.FC = () => (
  <svg width={HW * 2 + 40} height={120} style={{position: 'absolute', left: -HW - 20, top: -70, overflow: 'visible'}}>
    <g transform={`translate(${HW + 20} 70)`}>
      <path d={rr(-HW, -52, HW * 2, 60, [30, 30, 0, 0])} fill={C.top} />
      <path d={`M${-HW + 30},-51 H${HW - 30}`} stroke={C.rim} strokeWidth={2} opacity={.7} />
      {/* 纸卷仓的盖缝：纸两边露出来的那一截顶面上 */}
      <path d={`M${-HW + 22},-28 H${-312} M${312},-28 H${HW - 22}`} stroke={C.seam} strokeWidth={3} strokeLinecap="round" />
      <rect x={-330} y={-9} width={660} height={13} rx={4} fill={C.slot} />
    </g>
  </svg>
);

/** led：电源灯亮度（打印时轻轻闪）；jolt：撕纸那一下机身的抖动（px） */
export const PrinterFront: React.FC<{led?: number; jolt?: number}> = ({led = 1, jolt = 0}) => {
  const teeth = Array.from({length: 56}, (_, i) => `L${-322 + i * 11.6 + 5.8},${-1} L${-322 + (i + 1) * 11.6},${6}`).join(' ');
  return (
    <svg width={HW * 2 + 40} height={520} style={{position: 'absolute', left: -HW - 20, top: -20, transform: `translateY(${jolt}px)`, overflow: 'visible'}}>
      <g transform={`translate(${HW + 20} 20)`}>
        {/* 口前的唇（顶面前半）+ 撕纸刀 */}
        <path d={rr(-HW, 2, HW * 2, 52, [0, 0, 0, 0])} fill={C.topFront} />
        <path d={`M-330,6 ${teeth} L330,6 L330,14 L-330,14 Z`} fill={C.blade} />
        <rect x={-330} y={12} width={660} height={4} fill={C.bladeDk} />
        {/* 正面：光从右上来——右边一条亮一档的倒角、左边一条暗一档的侧面，平涂三档 */}
        <path d={rr(-HW, 50, HW * 2, 470, [16, 16, 0, 0])} fill={C.face} />
        <path d={`M${-HW + 16},50 L${-HW + 30},50 L${-HW + 30},520 L${-HW},520 L${-HW},66 Q${-HW},50 ${-HW + 16},50 Z`} fill={C.seam} opacity={.55} />
        <path d={`M${HW - 30},50 L${HW - 16},50 Q${HW},50 ${HW},66 L${HW},520 L${HW - 22},520 L${HW - 22},50 Z`} fill={C.rim} opacity={.28} />
        <path d={`M${-HW + 18},51 H${HW - 18}`} stroke={C.rim} strokeWidth={2} opacity={.55} />
        <path d={`M${-HW},118 H${HW}`} stroke={C.seam} strokeWidth={4} />
        {/* 上盖前沿一道圆角高光（上盖是翻盖，换纸卷从这里打开） */}
        <path d={`M${-HW + 40},121 H${HW - 40}`} stroke={C.rim} strokeWidth={2} opacity={.22} />
        {/* 铭牌（像素字）、电源灯、走纸键 */}
        <circle cx={HW - 66} cy={86} r={7} fill={C.led} opacity={.35 + .65 * led} />
        <circle cx={HW - 66} cy={86} r={16} fill={C.led} opacity={.12 * led} />
        <rect x={HW - 132} y={74} width={40} height={24} rx={12} fill={C.seam} />
      </g>
    </svg>
  );
};

/** 铭牌：像素字，单独一层（SVG 里不方便用系统像素字体） */
export const Nameplate: React.FC = () => (
  <div style={{position: 'absolute', left: -HW + 34, top: 52, fontFamily: PIX, fontSize: 24, lineHeight: 1, color: '#c9cfc9', opacity: .55, letterSpacing: 2, whiteSpace: 'pre'}}>LYZW-1027  THERMAL</div>
);
