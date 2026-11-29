// 第四阶段 · 旅行包装：五张站名卡，每站照「坐什么来的」换一种站牌（旅行包装/01_分章方案 第四节）。规矩和交接见 04_视觉/视觉语言/v3/延伸/屏/记录.md「第四阶段」
//
// 五张同一个节奏（重复镜头 1.5 秒内到位）：第 0 帧已经在动（换站在动作上硬切进来）→ 84–130 帧停稳 → 100 帧旅行笔记升上来 → 停着读
//   → 约 300 帧起出站，用这种交通工具自己的东西换到主线第一帧，最后十几帧停在主线第一帧上。
//   1 重庆 · 轻轨（2 号线李子坝）：车窗看出去，牌子吊在站台上方，背后是山城的楼，有一栋楼里穿着轨道梁；前景半高站台门。
//          出站：车开出车站，站房的端墙贴着车窗掠过，墙过去就是主线。
//   2 成都 · 动车：沿用高铁站名牌（StationCard），出站时一列高铁贴着镜头开过去擦出主线。
//   3 北京 · 飞机：到达大厅。走向到达口（镜头推进、一路减速），头顶「到达 ARRIVALS」，墙上「北京」；
//          出站：自动门往两边滑开，推着穿过门洞，门洞撑满画面就是主线。
//   4 上海 · 绿皮卧铺：站在站台上，绿皮车厢贴着镜头减速开进来停下，车门边挂着水牌「北京 — 上海」；
//          出站：车再开走，最后一节的车尾擦过画面，后面是主线。
//   5 黄山 · 新安江的船：船上看屯溪码头，码头立着站牌，背后黄山的峰一层层；船在水上一起一伏。
//          出站：顺着站牌色带的箭头往右甩镜头，甩到主线。
import React from 'react';
import {AbsoluteFill, Img, useCurrentFrame} from 'remotion';
import {bez} from '../../lib/motion';
import {Cap, EASE, Ogee, Plane, Txt, V, kf, prog} from '../../travel/kit';
import {LINE, NOTES} from './StationSign';
import {MAIN_FRAME, StationCard, mainAfter} from './StationCard';
import shapes from '../../../public/travel/shapes.json';
import {COACH_GY, Coach, coachViewBox} from '../svg/Coach';
import {U as U_SVG} from '../svg/style';

export const STA_FRAMES = 420;
const T_NOTE = 100;
/** 旅行笔记的位置：五张站名卡都在左下这一处（成都那张走 StationCard 的 noteY） */
export const NOTE_X = 120, NOTE_Y = 840;
const brake = (t: number) => 1 - Math.pow(1 - t, 2.2);
/** 这一帧的速度（每帧位移）。第 0 帧取不到前一帧（关键帧会夹在起点，算出来是 0），就用第 0 → 1 帧：换站在动作上切进来，第 0 帧就该有运动模糊 */
const vAt = (fn: (f: number) => number, f: number) => (f > 0 ? fn(f) - fn(f - 1) : fn(1) - fn(0));
const stopOf = (city: string) => LINE.find((s) => s.cn === city)!;
const prevOf = (city: string) => LINE[stopOf(city).no - 1];
const nextOf = (city: string) => LINE[stopOf(city).no < 5 ? stopOf(city).no + 1 : 0];

/** 这一站后面接的主线第一帧（没有就用纯绿占位） */
const MainFrame: React.FC<{city: string; style?: React.CSSProperties}> = ({city, style}) => {
  const src = MAIN_FRAME[mainAfter(city) ?? ''];
  const box: React.CSSProperties = {position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, ...style};
  return src ? <Img src={src} style={{...box, objectFit: 'cover'}} /> : <div style={{...box, background: V.g}} />;
};

/** 只往水平方向糊的运动模糊：放一个 HBlur，再给要糊的层加 blurOf(id, s) */
const HBlur: React.FC<{id: string; s: number}> = ({id, s}) => (
  <svg width={0} height={0} style={{position: 'absolute'}}>
    <filter id={id} x="-10%" y="0" width="120%" height="100%"><feGaussianBlur stdDeviation={`${Math.max(0, s)} 0`} /></filter>
  </svg>
);
const blurOf = (id: string, s: number): React.CSSProperties => (s > .6 ? {filter: `url(#${id})`} : {});

/** 旅行笔记：停稳后一拍成组升上来（标签、正文错开 3 帧），跟着它所在的那一层走 */
const Note: React.FC<{f: number; city: string; x: number; y: number; cap: string; ink: string}> = ({f, city, x, y, cap, ink}) => {
  const rise = (d: number) => {
    const q = prog(f, T_NOTE + d, 26, bez(.33, 1, .68, 1));
    return {opacity: prog(f, T_NOTE + d, 16), transform: `translateY(${(1 - q) * 16}px)`};
  };
  return (
    <div style={{position: 'absolute', left: x, top: y}}>
      <div style={rise(0)}><Cap size={20} color={cap}>旅行笔记 TRAVEL NOTE</Cap></div>
      <div style={{marginTop: 18, ...rise(3)}}><Txt size={40} color={ink}>{NOTES[stopOf(city).no]}</Txt></div>
    </div>
  );
};

/** 两个字的站名拉开字距，逐字排 */
const Spaced: React.FC<{text: string; size: number; color: string}> = ({text, size, color}) => (
  <div style={{display: 'flex', gap: [...text].length <= 2 ? size * .34 : size * .06}}>
    {[...text].map((ch, i) => <Txt key={i} size={size} color={color}>{ch}</Txt>)}
  </div>
);

/** 色带里的箭头（‹ ›） */
const Chev: React.FC<{dir: 'l' | 'r'; s: number; color: string}> = ({dir, s, color}) => (
  <svg width={s * .6} height={s} viewBox="0 0 12 20" style={{transform: dir === 'l' ? 'scaleX(-1)' : undefined}}>
    <path d="M2,2 L10,10 L2,18" fill="none" stroke={color} strokeWidth={3.4} strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

/** 吊着的牌子被车带起的风吹一下：阻尼摆 + 一直在的微风（同站名卡） */
const swayOf = (f: number, at: number, amp: number) => {
  const t = f - at;
  const gust = t > 0 ? amp * Math.exp(-t / 60) * Math.sin(2 * Math.PI * t / 96) : 0;
  const breeze = 1.1 * Math.sin(f / 53 + .7) + .7 * Math.sin(f / 31 + 2.1);
  return gust + breeze * prog(f, at, 60);
};

// ═════════ 1 重庆 · 轻轨 ═════════
const QW = 1680, QH = 400, QX = 120, QY = 156;

/** 轻轨站台的站名牌：左上线路号方块，本站大字 + 拼音，底边一条线路色带写上一站 / 下一站 */
export const CqBoard: React.FC<{city: string}> = ({city}) => {
  const s = stopOf(city), prev = prevOf(city), next = nextOf(city);
  const bandH = 84;
  return (
    <div style={{position: 'relative', width: QW, height: QH, background: V.cream, borderRadius: 18, overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: 48, top: 40, display: 'flex', alignItems: 'center', gap: 16}}>
        <div style={{width: 88, height: 88, borderRadius: 18, background: V.g, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
          <Txt size={72} color={V.cream}>2</Txt>
        </div>
        <div>
          <Txt size={34} color={V.g}>号线</Txt>
          <Cap size={18} color={V.g} style={{marginTop: 10}}>LINE 2</Cap>
        </div>
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 36, display: 'flex', justifyContent: 'center'}}><Spaced text={s.cn} size={186} color={V.g} /></div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 238, display: 'flex', justifyContent: 'center'}}>
        <Txt size={38} color={V.g} ls={.16} style={{paddingLeft: '.16em'}}>{s.en}</Txt>
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: bandH, background: V.g, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 48px'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
          <Chev dir="l" s={36} color={V.cream} />
          <Txt size={42} color={V.cream} ls={.12}>{prev.cn}</Txt>
          <Cap size={18} color={V.light}>上一站 PREV</Cap>
        </div>
        <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
          <Cap size={18} color={V.light}>下一站 NEXT</Cap>
          <Txt size={42} color={V.cream} ls={.12}>{next.cn}</Txt>
          <Chev dir="r" s={36} color={V.cream} />
        </div>
      </div>
    </div>
  );
};

// 远处山城的楼：两层深浅的塔楼，楼顶高低错落、一格格窗；一道轨道梁架在墩子上，穿过其中一栋（李子坝）
const TOWERS: [number, number, number, number][] = [   // x、宽、楼顶 y、远近（0 远 1 近）
  // 停稳时旅行笔记在左下（x 120–760），那一段只有架在墩子上的轨道梁，楼从 x 900 往右才有
  [900, 170, 684, 0], [1090, 230, 716, 1], [1350, 160, 696, 0], [1520, 200, 738, 1], [1740, 150, 690, 0], [1910, 190, 724, 1],
  [2120, 170, 702, 0], [2310, 220, 744, 1], [2560, 160, 688, 0], [2740, 200, 730, 1], [2960, 150, 698, 0], [3130, 190, 740, 1],
];
const BEAM_Y = 776, THRU = 1;              // 轨道梁高度、穿楼的是第几栋
const Skyline: React.FC<{x: number}> = ({x}) => (
  <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
    <g transform={`translate(${x},0)`}>
      {TOWERS.map(([tx, w, top, near], i) => {
        const body = near ? V.mid : V.light, win = near ? V.light : V.mid;
        const cols = Math.floor((w - 24) / 34), rows = Math.ceil((1080 - top) / 40);
        return (
          <g key={i}>
            <rect x={tx} y={top} width={w} height={1080 - top} fill={body} />
            <rect x={tx + w * .3} y={top - 22} width={w * .26} height={22} fill={body} />
            {Array.from({length: rows * cols}, (_, k) => (
              <rect key={k} x={tx + 12 + (k % cols) * 34 + ((w - 24 - cols * 34) / 2) + 6} y={top + 20 + Math.floor(k / cols) * 40} width={20} height={20} rx={3} fill={win} />
            ))}
            {i === THRU && <rect x={tx - 4} y={BEAM_Y - 20} width={w + 8} height={70} rx={6} fill={V.shadow} />}
          </g>
        );
      })}
      {/* 轨道梁和墩子：梁在楼前面，只在穿楼那一栋里藏进楼洞 */}
      {[-700, -180, 1000, 1700, 2400, 3000].map((px) => <rect key={px} x={px} y={BEAM_Y + 30} width={30} height={300} fill={V.cream} />)}
      <rect x={-600} y={BEAM_Y} width={5000} height={30} fill={V.cream} />
    </g>
  </svg>
);

/** 半高站台门：一道顶梁 + 立柱 + 玻璃。离车窗最近，跑得最快；跑快了立柱按半个快门拉宽 */
const Gates: React.FC<{x: number; v: number}> = ({x, v}) => {
  const step = 440, pw = 24, top = 960;
  const w = pw + Math.min(Math.abs(v) * .5, step * .6);
  const off = ((x % step) + step) % step;
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
      <defs>
        <pattern id="cq-post" width={step} height={1080} patternUnits="userSpaceOnUse" x={off}>
          <rect x={(step - w) / 2} y={top} width={w} height={1080 - top} fill={V.mid} opacity={pw / w} />
        </pattern>
      </defs>
      <rect x={0} y={top + 14} width={1920} height={1080 - top} fill={V.light} opacity={.55} />
      <rect x={0} y={0} width={1920} height={1080} fill="url(#cq-post)" />
      <rect x={0} y={top} width={1920} height={16} fill={V.mid} />
    </svg>
  );
};

const CQ_DEP = 300, CQ_ACC = 1, NEAR = 1.45;
const WALL_X = 4040, WALL_W = 2400;       // 站房端墙（近处，和站台门一样快）：镜头在 0 时左缘的屏幕 x、宽
const cqCam = (f: number) => kf(f, [0, 84, 110], [-1500, 7, 0], [brake, EASE.sineInOut]) + (f > CQ_DEP ? .5 * CQ_ACC * (f - CQ_DEP) ** 2 : 0);

export const CardCQ: React.FC = () => {
  const f = useCurrentFrame();
  const city = '重庆';
  const cam = cqCam(f), v = vAt(cqCam, f);
  const sw = swayOf(f, 70, 11);
  const rod = QY + 26;
  const ang = Math.asin(Math.max(-1, Math.min(1, sw / rod)));
  const lift = rod * (1 - Math.cos(ang));
  const sx = QX - cam;
  const wallL = WALL_X - NEAR * cam;
  const swapped = NEAR * cam >= WALL_X + (WALL_W - 1920) / 2;
  return (
    <AbsoluteFill style={{background: V.g, overflow: 'hidden'}}>
      {swapped ? <MainFrame city={city} /> : (
        <>
          <Ogee w={1920} h={1080} ground={V.g} line={V.gd} id="cq-sky" dx={-cam * .12} />
          <Skyline x={-cam * .3} />
          {sx > -QW - 120 && sx < 2000 && (
            <div style={{position: 'absolute', left: sx, top: 0, width: QW, height: 1080}}>
              {[300, QW - 300].map((x) => (
                <div key={x}>
                  <div style={{position: 'absolute', left: x - 7, top: -20, width: 14, height: rod + 6, background: V.light, borderRadius: 7, transformOrigin: '50% 0', transform: `rotate(${-ang * 180 / Math.PI}deg)`}} />
                  <div style={{position: 'absolute', left: x - 26 + sw, top: QY - 12 - lift, width: 52, height: 16, background: V.light, borderRadius: 5}} />
                </div>
              ))}
              <div style={{position: 'absolute', left: -12 + sw * .6, top: QY + 14 - lift, width: QW, height: QH, background: 'rgba(60,96,2,.42)', borderRadius: 18}} />
              <div style={{position: 'absolute', left: sw, top: QY - lift}}><CqBoard city={city} /></div>
              <div style={{position: 'absolute', left: NOTE_X - QX, top: NOTE_Y}}><Note f={f} city={city} x={0} y={0} cap={V.light} ink={V.cream} /></div>
            </div>
          )}
          <Gates x={-cam * NEAR} v={v * NEAR} />
        </>
      )}
      {/* 站房端墙：贴着车窗掠过，挡满画面的那一帧换成主线 */}
      <HBlur id="cq-wall" s={v * NEAR * .3} />
      {wallL < 1920 && wallL + WALL_W > 0 && (
        <div style={{position: 'absolute', left: wallL, top: 0, width: WALL_W, height: 1080, background: V.light, ...blurOf('cq-wall', v * NEAR * .3)}}>
          {[0, 1, 2, 3, 4, 5, 6, 7].map((k) => <div key={k} style={{position: 'absolute', left: 160 + k * 300, top: 0, width: 14, height: 1080, background: V.mid}} />)}
          <div style={{position: 'absolute', left: 0, right: 0, top: 640, height: 22, background: V.mid}} />
        </div>
      )}
    </AbsoluteFill>
  );
};

// ═════════ 2 成都 · 动车：沿用高铁站名牌 ═════════
export const CardCD: React.FC = () => <StationCard city="成都" noteY={NOTE_Y} />;

// ═════════ 3 北京 · 飞机：到达大厅 ═════════
const DX0 = 1000, DX1 = 1800, DY0 = 560, DOOR_W = (DX1 - DX0) / 2;
const FOC = {x: (DX0 + DX1) / 2, y: 820};
const BJ_OPEN = 300, BJ_OPEN_LEN = 26, BJ_PUSH = 318, BJ_FULL = 392, S_END = 4.4;
/** 墙的放大倍数：走过来一路减速（0.74 → 1），开门后推着穿过门洞（对数上匀加速） */
const bjScale = (f: number) => (f < BJ_PUSH ? kf(f, [0, 96], [.74, 1], [brake]) : Math.pow(S_END, Math.pow(prog(f, BJ_PUSH, BJ_FULL - BJ_PUSH), 2)));
const layerS = (s: number, D: number) => {
  const go = 1 - 1 / s;
  return D - go <= .02 ? 0 : D / (D - go);
};

/** 到达图标：飞机往右下落 + 一道地面线，框在圆角方框里 */
const ArrIcon: React.FC<{s: number; color: string}> = ({s, color}) => (
  <div style={{width: s, height: s, border: `${s * .05}px solid ${color}`, borderRadius: s * .14, boxSizing: 'border-box', position: 'relative'}}>
    <div style={{position: 'absolute', left: s * .2, top: s * .14}}><Plane w={s * .56} color={color} rot={26} /></div>
    <div style={{position: 'absolute', left: s * .16, right: s * .16, bottom: s * .17, height: s * .06, background: color, borderRadius: s}} />
  </div>
);

const ogeeD = shapes.ogee as string;
/** 墙：奶白底 + 葫芦菱格，中间挖掉门洞 */
const HallWall: React.FC = () => {
  const cell = 70, ch = cell / .776;
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
      <defs>
        <pattern id="bj-wall" width={cell} height={ch} patternUnits="userSpaceOnUse">
          <rect width={cell} height={ch} fill={V.cream} />
          <path d={ogeeD} transform={`scale(${cell})`} fill={V.crd} />
        </pattern>
      </defs>
      <path d={`M-3000,-3000 H6000 V4000 H-3000 Z M${DX0},${DY0} V4000 H${DX1} V${DY0} Z`} fill="url(#bj-wall)" fillRule="evenodd" />
      {/* 门框：门楣 + 两边门柱，门楣上一颗感应灯 */}
      <rect x={DX0 - 24} y={DY0 - 46} width={DX1 - DX0 + 48} height={46} fill={V.mid} />
      <rect x={DX0 - 24} y={DY0} width={24} height={1200} fill={V.mid} />
      <rect x={DX1} y={DY0} width={24} height={1200} fill={V.mid} />
      <circle cx={FOC.x} cy={DY0 - 23} r={9} fill={V.g} />
    </svg>
  );
};

/** 自动门的一扇：浅色门板 + 门框 + 一道防撞色带 */
const Leaf: React.FC<{x: number}> = ({x}) => (
  <div style={{position: 'absolute', left: x, top: 0, width: DOOR_W, height: 1400, background: V.light, boxShadow: `inset 0 0 0 8px ${V.mid}`}}>
    <div style={{position: 'absolute', left: 34, right: 34, top: 34, height: 1400, borderRadius: 10, boxShadow: `inset 0 0 0 4px ${V.mid}`}} />
    <div style={{position: 'absolute', left: 8, right: 8, top: 236, height: 26, background: V.g}} />
  </div>
);

/** 到达航班屏：一块液晶屏，表头一条主绿，下面一行从上一站飞来的航班「已落地」；停稳时状态闪三下 */
const Fids: React.FC<{f: number; city: string}> = ({f, city}) => {
  const from = prevOf(city), no = `NH${String(stopOf(city).no).padStart(2, '0')}`;
  const on = !(f >= T_NOTE && f < T_NOTE + 36 && Math.floor((f - T_NOTE) / 6) % 2 === 1);
  const cols = [34, 236, 516];
  return (
    <div style={{position: 'absolute', left: 120, top: 576, width: 800, height: 204, background: V.cream, borderRadius: 14, overflow: 'hidden', boxShadow: `inset 0 0 0 6px ${V.g}`}}>
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 62, background: V.g}}>
        {['航班 FLIGHT', '始发 FROM', '状态 STATUS'].map((t, i) => <Cap key={t} size={20} color={V.cream} style={{position: 'absolute', left: cols[i], top: 22}}>{t}</Cap>)}
      </div>
      <Txt size={56} color={V.g} style={{position: 'absolute', left: cols[0], top: 100}}>{no}</Txt>
      <div style={{position: 'absolute', left: cols[1], top: 100, display: 'flex', alignItems: 'baseline', gap: 12}}>
        <Txt size={56} color={V.g} ls={.06}>{from.cn}</Txt><Cap size={22} color={V.g}>{from.code}</Cap>
      </div>
      {on && (
        <div style={{position: 'absolute', left: cols[2], top: 104, display: 'flex', alignItems: 'baseline', gap: 12}}>
          <Txt size={48} color={V.g} ls={.06}>已落地</Txt><Cap size={20} color={V.g}>LANDED</Cap>
        </div>
      )}
    </div>
  );
};

export const CardBJ: React.FC = () => {
  const f = useCurrentFrame();
  const city = '北京', s = stopOf(city);
  const sc = bjScale(f);
  const open = DOOR_W * EASE.sineInOut(prog(f, BJ_OPEN, BJ_OPEN_LEN));
  const at = (k: number): React.CSSProperties => ({position: 'absolute', inset: 0, transformOrigin: `${FOC.x}px ${FOC.y}px`, transform: `scale(${k})`});
  const sSign = layerS(sc, .82);
  const done = f >= BJ_FULL;
  return (
    <AbsoluteFill style={{background: V.cream, overflow: 'hidden'}}>
      <MainFrame city={city} />
      {!done && (
        <>
          <div style={at(sc)}>
            {/* 门：两扇往两边滑进墙里 */}
            <div style={{position: 'absolute', left: DX0, top: DY0, width: DX1 - DX0, height: 1400, overflow: 'hidden'}}>
              <Leaf x={-open} />
              <Leaf x={DOOR_W + open} />
            </div>
            <HallWall />
            {/* 墙上的站名 */}
            <div style={{position: 'absolute', left: 120, top: 190}}>
              <Spaced text={s.cn} size={250} color={V.g} />
              <div style={{display: 'flex', alignItems: 'center', gap: 18, marginTop: 30}}>
                <Txt size={44} color={V.g} ls={.2}>{s.en}</Txt>
                <div style={{border: `3px solid ${V.g}`, borderRadius: 7, padding: '5px 9px 4px'}}><Txt size={24} color={V.g} ls={.06}>{s.code}</Txt></div>
              </div>
              <div style={{position: 'absolute', left: NOTE_X - 120, top: NOTE_Y - 190}}><Note f={f} city={city} x={0} y={0} cap={V.g} ink={V.g} /></div>
            </div>
            <Fids f={f} city={city} />
          </div>
          {/* 头顶吊着的「到达」牌：比墙近，推的时候放大得多一点 */}
          {sSign > 0 && (
            <div style={at(sSign)}>
              {[DX0 + 140, DX1 - 140].map((x) => <div key={x} style={{position: 'absolute', left: x - 7, top: -400, width: 14, height: 400 + 330, background: V.mid, borderRadius: 7}} />)}
              <div style={{position: 'absolute', left: DX0 - 60, top: 330, width: DX1 - DX0 + 120, height: 150, background: V.g, borderRadius: 16,
                display: 'flex', alignItems: 'center', gap: 30, padding: '0 40px', boxSizing: 'border-box'}}>
                <ArrIcon s={100} color={V.cream} />
                <Txt size={72} color={V.cream} ls={.12}>到达</Txt>
                <Cap size={28} color={V.cream} style={{letterSpacing: '.24em'}}>ARRIVALS</Cap>
              </div>
            </div>
          )}
        </>
      )}
    </AbsoluteFill>
  );
};

// ═════════ 4 上海 · 绿皮卧铺：上海站 ═════════
// 镜头站在站台上，隔着一条空股道看对面：绿皮 25G（SVG 会话的 svg/Coach.tsx，和换站 T3 是同一节车）刹车开进来停下，车厢正中窗下挂着水牌「北京—上海」；
// 车顶上面是对面站台立着的老式站名牌「上海」。上海是这趟车的终点，车停下就不走了。
// 出站：一台东风 4B 单机从近处这条空股道往右开过去（车身擦屏），挡满画面时换主线，车尾擦出去就是主线。
const SH_PPM = 150;                                   // 每米多少像素（对面那节车）
const SH_S = SH_PPM / U_SVG, SH_VB = coachViewBox(3, true);    // 三节客车 + 机车，挂水牌的这一节是最后一节（最左边）
const SH_BOT = 940, SH_PLATE_X = 1290;                // 车体下沿的屏幕 y；停稳时水牌中心的屏幕 x
const SH_REST = SH_PLATE_X - 12.75 * SH_PPM;
/** 车尾（这一节的左端）在屏幕上的 x：约 46 px/帧刹车开进来、停稳轻轻一顿 */
const carX = (f: number) => SH_REST + kf(f, [0, 96, 122], [-2000, 8, 0], [brake, EASE.sineInOut]);
// 近处股道上开过去的单机：离镜头近，车体比画面还高
const LOCO_PPM = 400, LOCO_S = LOCO_PPM / U_SVG, LOCO_VB = coachViewBox(0, true), LOCO_L = 20.5 * LOCO_PPM;
const PASS0 = 330, PASS_V = 150;                      // 车头从画面左边进来的帧、匀速每帧多少像素
const locoFront = (f: number) => (f - PASS0) * PASS_V;

/** 老式国铁站名牌：奶白牌子、一圈细边线，站名大字，下一行拼音，两头写上一站、下一站 */
export const ShBoard: React.FC<{city: string}> = ({city}) => {
  const s = stopOf(city), prev = prevOf(city), next = nextOf(city);
  const W = 1680, H = 300;
  return (
    <div style={{position: 'relative', width: W, height: H, background: V.cream, borderRadius: 12}}>
      <svg width={W} height={H} style={{position: 'absolute', inset: 0}}><rect x={16} y={16} width={W - 32} height={H - 32} rx={6} fill="none" stroke={V.g} strokeWidth={5} /></svg>
      <div style={{position: 'absolute', left: 0, right: 0, top: 34, display: 'flex', justifyContent: 'center'}}><Spaced text={s.cn} size={160} color={V.g} /></div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 216, display: 'flex', justifyContent: 'center'}}>
        <Txt size={38} color={V.g} ls={.16} style={{paddingLeft: '.16em'}}>{s.en}</Txt>
      </div>
      <div style={{position: 'absolute', left: 56, top: 214, display: 'flex', alignItems: 'center', gap: 14}}>
        <Chev dir="l" s={34} color={V.g} /><Txt size={40} color={V.g} ls={.12}>{prev.cn}</Txt>
      </div>
      <div style={{position: 'absolute', right: 56, top: 214, display: 'flex', alignItems: 'center', gap: 14}}>
        <Txt size={40} color={V.g} ls={.12}>{next.cn}</Txt><Chev dir="r" s={34} color={V.g} />
      </div>
    </div>
  );
};

export const CardSH: React.FC = () => {
  const f = useCurrentFrame();
  const city = '上海';
  const x = carX(f), v = vAt(carX, f);
  const mb = Math.abs(v) * .3;
  const front = locoFront(f), swapped = front >= LOCO_L / 2 + 960;
  const lmb = f >= PASS0 ? PASS_V * .3 : 0;
  return (
    <AbsoluteFill style={{background: V.cream, overflow: 'hidden'}}>
      {swapped ? <MainFrame city={city} /> : (
        <>
          <Ogee w={1920} h={1080} ground={V.cream} line={V.crd} id="sh-field" />
          {/* 对面站台的站名牌：两根立柱立在站台上，下半截被车挡住 */}
          {[420, 1500].map((px) => <div key={px} style={{position: 'absolute', left: px - 14, top: 400, width: 28, height: 200, background: V.mid}} />)}
          <div style={{position: 'absolute', left: 114, top: 132, width: 1680, height: 300, background: V.shadow, borderRadius: 12}} />
          <div style={{position: 'absolute', left: 120, top: 124}}><ShBoard city={city} /></div>
          {/* 对面那条股道的道床 + 近处这条空股道 */}
          <div style={{position: 'absolute', left: 0, right: 0, top: SH_BOT - 40, height: 80, background: V.shadow}} />
          <div style={{position: 'absolute', left: 0, right: 0, top: SH_BOT, bottom: 0, background: V.mid}} />
          {[992, 1046].map((y) => <div key={y} style={{position: 'absolute', left: 0, right: 0, top: y, height: 10, background: V.light}} />)}
          <HBlur id="sh-mb" s={mb} />
          <div style={{position: 'absolute', left: -300, top: 0, width: 2520, height: 1080, overflow: 'hidden', ...blurOf('sh-mb', mb)}}>
            <div style={{position: 'absolute', left: x + SH_VB.x * SH_S + 300, top: SH_BOT - (COACH_GY - 1.05 * U_SVG - SH_VB.y) * SH_S}}>
              <Coach cars={3} loco shadow={false} plate="北京—上海" wheel={((x - SH_REST) / SH_PPM / .46) * 180 / Math.PI} width={SH_VB.w * SH_S} />
            </div>
          </div>
          <div style={{position: 'absolute', left: NOTE_X, top: NOTE_Y}}><Note f={f} city={city} x={0} y={0} cap={V.light} ink={V.cream} /></div>
        </>
      )}
      {/* 近处股道上的单机：匀速往右，车体高过画面；糊的那一层左右各多出 300 px */}
      {front > 0 && front - LOCO_L < 1920 + 200 && (
        <>
          <HBlur id="sh-loco" s={lmb} />
          <div style={{position: 'absolute', left: -300, top: 0, width: 2520, height: 1080, overflow: 'hidden', ...blurOf('sh-loco', lmb)}}>
            <div style={{position: 'absolute', left: front - LOCO_L + LOCO_VB.x * LOCO_S + 300, top: -60 - (COACH_GY - 4.3 * U_SVG - LOCO_VB.y) * LOCO_S}}>
              <Coach cars={0} loco shadow={false} width={LOCO_VB.w * LOCO_S} wheel={(front / LOCO_PPM / .52) * 180 / Math.PI} />
            </div>
          </div>
        </>
      )}
    </AbsoluteFill>
  );
};

// ═════════ 5 黄山 · 新安江的船：屯溪码头 ═════════
const HW = 1440, HH = 360, HX = 240, HY = 300;

/** 码头站牌：左上「新安江」，站名大字，下一行码头名，底边一条波浪色带写上一站 / 下一站，右端箭头 */
export const HsBoard: React.FC<{city: string}> = ({city}) => {
  const s = stopOf(city), prev = prevOf(city), next = nextOf(city);
  const bandY = 282;
  let wave = `M0,${bandY + 8}`;
  for (let x = 0; x <= HW; x += 10) wave += ` L${x},${(bandY + 8 + 7 * Math.sin(x / 120 * Math.PI * 2)).toFixed(1)}`;
  wave += ` L${HW},${HH} L0,${HH} Z`;
  return (
    <div style={{position: 'relative', width: HW, height: HH, background: V.g, borderRadius: 18, overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: 48, top: 36, display: 'flex', alignItems: 'center', gap: 14}}>
        <svg width={40} height={30} viewBox="0 0 40 30">
          {[6, 15, 24].map((y) => <path key={y} d={`M2,${y} q6,-6 12,0 t12,0 t12,0`} fill="none" stroke={V.cream} strokeWidth={3.2} strokeLinecap="round" />)}
        </svg>
        <Cap size={20} color={V.cream}>新安江 XIN'AN RIVER</Cap>
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 30, display: 'flex', justifyContent: 'center'}}><Spaced text={s.cn} size={164} color={V.cream} /></div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 210, display: 'flex', justifyContent: 'center', alignItems: 'baseline', gap: 20}}>
        <Txt size={40} color={V.cream} ls={.12}>屯溪码头</Txt>
        <Cap size={24} color={V.light} style={{letterSpacing: '.2em'}}>TUNXI PIER</Cap>
      </div>
      <svg width={HW} height={HH} style={{position: 'absolute', inset: 0}}><path d={wave} fill={V.cream} /></svg>
      <div style={{position: 'absolute', left: 48, right: 40, top: bandY + 10, bottom: 0, display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
          <Txt size={40} color={V.g} ls={.12}>{prev.cn}</Txt>
          <Cap size={18} color={V.g}>上一站 PREV</Cap>
        </div>
        <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
          <Cap size={18} color={V.g}>下一站 NEXT</Cap>
          <Txt size={40} color={V.g} ls={.12}>{next.cn}</Txt>
          <Chev dir="r" s={40} color={V.g} />
        </div>
      </div>
    </div>
  );
};

/** 黄山的峰：一根根圆顶的石柱叠在一起 */
const peak = (x: number, w: number, h: number, base: number) =>
  `M${x},${base} C${x},${base - h * .7} ${x + w * .12},${base - h} ${x + w / 2},${base - h} C${x + w * .88},${base - h} ${x + w},${base - h * .7} ${x + w},${base} Z`;
const FAR = [[-500, 260, 520], [-280, 180, 600], [-120, 240, 480], [120, 200, 640], [300, 260, 540], [520, 170, 620], [660, 240, 500],
  [900, 210, 600], [1080, 260, 470], [1300, 190, 630], [1460, 250, 540], [1690, 200, 610], [1870, 260, 490], [2100, 190, 620], [2280, 250, 520], [2500, 210, 590]];
const MID = [[-400, 520, 170], [60, 460, 120], [460, 560, 200], [960, 480, 140], [1380, 560, 190], [1880, 500, 130], [2300, 540, 180]];

const HS_PAN = 372, PAN_LEN = 10, LAND = 18, PAN_D = 2400;
const hsCam = (f: number) => kf(f, [0, 104, 134], [-1300, 6, 0], [brake, EASE.sineInOut]);
const land = bez(.12, .8, .3, 1);
/** 甩镜头：先往右甩（画面往左飞），甩到一半换成主线，主线从右边落进来 */
const panOf = (f: number) => (f < HS_PAN + PAN_LEN ? PAN_D * Math.pow(prog(f, HS_PAN, PAN_LEN), 2.2) : -PAN_D * (1 - land(prog(f, HS_PAN + PAN_LEN, LAND))));

/** 水面：一排排短波纹，越近跑得越快 */
const WATER_Y = 752;
const ROWS = [[772, 1.02, 70, 260, 0], [806, 1.1, 90, 300, 120], [944, 1.32, 130, 380, 200], [1034, 1.45, 150, 420, 90]];   // 中间空出一条放旅行笔记
const Water: React.FC<{cam: number; v: number}> = ({cam, v}) => (
  <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
    <rect x={-400} y={WATER_Y} width={2800} height={600} fill={V.g} />
    <defs>
      {ROWS.map(([y, k, w, step, o], i) => {
        const len = w + Math.min(Math.abs(v * k) * .5, step * .5);
        return (
          <pattern key={i} id={`hs-rip-${i}`} width={step} height={20} patternUnits="userSpaceOnUse" x={((-cam * k + o) % step + step) % step} y={y - 10}>
            <rect x={0} y={6} width={len} height={8} rx={4} fill={V.light} opacity={.5} />
          </pattern>
        );
      })}
    </defs>
    {ROWS.map(([y], i) => <rect key={i} x={-400} y={y - 10} width={2800} height={20} fill={`url(#hs-rip-${i})`} />)}
  </svg>
);

export const CardHS: React.FC = () => {
  const f = useCurrentFrame();
  const city = '黄山';
  const cam = hsCam(f), v = vAt(hsCam, f);
  const p = panOf(f), dp = Math.abs(p - panOf(f - 1));
  const swapped = f >= HS_PAN + PAN_LEN;
  // 船一起一伏：整个世界跟着上下、轻轻侧倾（船上的栏杆跟着镜头，不动）
  const bob = 5 * Math.sin(2 * Math.PI * f / 118), roll = .3 * Math.sin(2 * Math.PI * f / 166 + 1);
  const world: React.CSSProperties = {position: 'absolute', inset: 0, transform: `translateY(${bob}px) rotate(${roll}deg) scale(1.03)`};
  const sx = HX - cam;
  return (
    <AbsoluteFill style={{background: V.cream, overflow: 'hidden'}}>
      <HBlur id="hs-pan" s={Math.min(dp * .45, 260)} />
      {swapped ? <MainFrame city={city} style={{transform: `translateX(${-p}px)`, ...blurOf('hs-pan', Math.min(dp * .45, 260))}} /> : (
        <div style={{position: 'absolute', inset: 0, transform: `translateX(${-p}px)`, ...blurOf('hs-pan', Math.min(dp * .45, 260))}}>
          <div style={world}>
            <Ogee w={1920} h={1080} ground={V.cream} line={V.crd} id="hs-sky" />
            <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
              <g transform={`translate(${-cam * .1},0)`}>{FAR.map(([x, w, h], i) => <path key={i} d={peak(x, w, h, 760)} fill={V.light} />)}</g>
              <g transform={`translate(${-cam * .3},0)`}>{MID.map(([x, w, h], i) => <path key={i} d={peak(x, w, h, 770)} fill={V.mid} />)}</g>
            </svg>
            {/* 码头：栈桥、桩子、站牌的两根立柱 */}
            <div style={{position: 'absolute', left: sx, top: 0, width: HW, height: 1080}}>
              {[-200, 60, 320, 580, 840, 1100, 1360, 1620, 1880].map((x) => <div key={x} style={{position: 'absolute', left: x, top: 724, width: 26, height: 70, background: V.light}} />)}
              <div style={{position: 'absolute', left: -400, top: 700, width: HW + 800, height: 30, background: V.cream}} />
              <div style={{position: 'absolute', left: -400, top: 730, width: HW + 800, height: 10, background: V.light}} />
              {[360, HW - 360].map((x) => <div key={x} style={{position: 'absolute', left: x - 14, top: HY + HH - 10, width: 28, height: 700 - HY - HH + 10, background: V.light}} />)}
              <div style={{position: 'absolute', left: 0, top: HY}}><HsBoard city={city} /></div>
            </div>
            <Water cam={cam} v={v} />
            <div style={{position: 'absolute', left: sx - HX + NOTE_X, top: NOTE_Y}}><Note f={f} city={city} x={0} y={0} cap={V.light} ink={V.cream} /></div>
          </div>
          {/* 船舷栏杆：跟着镜头，不跟着水晃 */}
          <svg width={1920} height={1080} style={{position: 'absolute', inset: 0}}>
            <rect x={0} y={1006} width={1920} height={16} rx={8} fill={V.cream} />
            {[150, 510, 870, 1230, 1590].map((x) => <rect key={x} x={x} y={1006} width={14} height={80} fill={V.cream} />)}
          </svg>
        </div>
      )}
    </AbsoluteFill>
  );
};

export const ARR_CARDS: {id: string; comp: React.FC}[] = [
  {id: 'X14-Card-1-Monorail', comp: CardCQ},
  {id: 'X14-Card-2-Hsr', comp: CardCD},
  {id: 'X14-Card-3-Arrivals', comp: CardBJ},
  {id: 'X14-Card-4-Coach', comp: CardSH},
  {id: 'X14-Card-5-Pier', comp: CardHS},
];
