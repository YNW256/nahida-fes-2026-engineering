// 结尾 v5（检查点 5）· 第一拍：手机上收到须弥朋友的消息。只画屏幕上的系统界面，不画手机。
//
// 照 iPadOS / iOS 横屏锁屏做（用户 10-25：精致的系统感）：
//   全员入座的剧场（全屏 app，anchor 的 ChorusHall）→ 顶上先出状态栏 → 第一条消息的横幅落下来 → 手指下拉通知中心（系统弹簧，带视差）→
//   其余消息按配乐的拍子一条条进来（卡片弹出、头像弹一下、正文从左往右显出来）→ 手指往上推回去，露出底下的公交站。
// 第七轮（10-25 晚）：锁屏上只进提纳里、莱依拉两条短的 → 手指点通知，从卡片放大打开群聊（Chat.tsx），其余的消息和纳西妲自己发的两条都在群里 →
//   上推回到主屏幕露出公交站。手机这一段整整加长一句（32 拍、14.1 秒），后面的公交站、花车跟着往后挪一句，乐句对得上。
// 锁屏左边：日期、大钟、一张「1027路」实时活动卡（公交还有 1 站，车标慢慢往前挪）；右边：通知列表，新的压在最上面。
// 壁纸（不再是整屏的绿）：默认是扁平版——svg 的黄山白天长卷原样平涂
//   （镜头慢慢拉远、几层错开）；wall = 'photo' 是检查点 5 那版：只取天都峰一段，加傍晚的暖光，整张随手轻轻晃，像一张设成壁纸的照片。
import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {EASE, Txt, V, prog} from '../../travel/kit';
import {FPS} from '../../theme';
import {bez} from '../../lib/motion';

const sineOut = bez(.25, .6, .4, 1);
import {HuangshanBg} from '../svg/HuangshanBg';
import {mix} from '../svg/style';
import {BATTERY, CLOCK, DATE, DATE_SHORT, LIVE, MSGS_V7, Msg, Cta} from './copy';
import {AppUnder, Pal, Under} from './Messages';
import {ChatApp} from './Chat';
import {beat, pop, sysSpring} from './rhythm';
export {beat, pop, sysSpring};
/** 锁屏上的两条（群里最早的两条） */
const MSGS = MSGS_V7.slice(0, 2);

const EL_COLOR: Record<Msg['el'], string> = {dendro: V.g, electro: '#9a6fd0', hydro: '#3d9ad8', pyro: '#e2733a', cryo: '#5fb6d0', anemo: '#36ad94'};


// ───────── 时间线（这一段的帧） ─────────
export const SB_AT = 8;                 // 状态栏从顶上滑下来
export const BANNER_AT = beat(2);       // 第一条横幅（54）
export const PULL_AT = beat(6);         // 手指下拉通知中心（160）
const PULL_DRAG = 14;
/** 锁屏上每条进来的帧：第 1 条是横幅那条（拉下通知中心时跟着进列表），第 2 条莱依拉 */
export const ARRIVE = [-1, beat(9)];
export const TAP_AT = beat(12);         // 手指点莱依拉那条通知
export const OPEN_AT = TAP_AT + 6;      // 第九轮：通知中心收回去，露出底下已经打开的群聊
export const DISMISS_AT = beat(62);     // 手指往上推回去，下一句的句头（beat 64）公交站已经露出来
const DISMISS_DRAG = 12;
export const PHONE_END = DISMISS_AT + 60;   // 推走以后这一段就不画了

// ───────── 系统动画曲线 ─────────
/** 手势：手指先拖 drag 帧（缓入，走 d），松手以后系统弹簧接着走完，速度接得上。返回 0 → 1 */
export const gesture = (f: number, at: number, drag: number, d: number, response = .42, zeta = 1) => {
  const t = f - at;
  if (t <= 0) return 0;
  if (t < drag) { const u = t / drag; return d * u * u; }
  return 1 - sysSpring((t - drag) / FPS, 1 - d, -(2 * d / drag) * FPS, response, zeta);
};
export const pullAt = (f: number, lag = 0) => gesture(f, PULL_AT + lag, PULL_DRAG, .42, .46, 1);
export const dismissAt = (f: number, lag = 0) => gesture(f, DISMISS_AT + lag, DISMISS_DRAG, .38, .4, 1);

// ───────── 颜色和版式 ─────────
/** 系统界面上的字：壁纸是浅的（白天的云海），字用最深的绿；卡片是纸白 */
const UI_INK = mix(V.deep, V.ink, .55);
/** 底下那个 app（anchor 的剧场 ChorusHall）上面的状态栏字色：系统按状态栏底下是深是浅来定。
 *  anchor 14:42 的 v2 是深色剧场上盖一张浅色的页，页顶上留出一条深色剧场，正好是状态栏的位置 → 奶白。
 *  它要是把页一直铺到顶（状态栏底下变浅），这里改成 UI_INK */
const APP_INK: string = V.cream;
const CARD_BG = 'rgba(251,253,243,.95)';
const CARD_SHADOW = '0 2px 6px rgba(52,70,1,.10), 0 18px 48px rgba(52,70,1,.16)';
/** app 里的横幅：底下是 anchor 那张奶白的选座页，和卡片几乎一样白，所以多一圈很细的描边、阴影深一档（系统横幅在浅色 app 上也是这样靠描边和阴影浮起来） */
const BANNER_SHADOW = `0 0 0 1.5px rgba(52,70,1,.14), 0 3px 8px rgba(52,70,1,.16), 0 22px 56px rgba(52,70,1,.26)`;
export const SB_H = 60;
const LX = 900, LW = 900, CARD_H = 120, GAP = 12, TOP = 150;   // 六条摞起来到 930，守住底边 120
const BX = (1920 - LW) / 2, BY = 84;                            // 横幅在状态栏下面居中

// ───────── 状态栏 ─────────
const Wifi: React.FC<{c: string}> = ({c}) => (
  <svg width={34} height={26} viewBox="0 0 34 26">
    <path d="M17,24 L12.4,19 Q17,15 21.6,19 Z" fill={c} />
    <path d="M7.5,14 Q17,5.4 26.5,14" fill="none" stroke={c} strokeWidth={3.6} strokeLinecap="round" />
    <path d="M2.6,8.6 Q17,-3.6 31.4,8.6" fill="none" stroke={c} strokeWidth={3.6} strokeLinecap="round" />
  </svg>
);
const Battery: React.FC<{c: string; level: number}> = ({c, level}) => (
  <svg width={50} height={24} viewBox="0 0 50 24">
    <rect x={1.5} y={1.5} width={42} height={21} rx={6} fill="none" stroke={c} strokeWidth={2.4} opacity={.45} />
    <rect x={5} y={5} width={35 * level} height={14} rx={3.5} fill={c} />
    <path d="M46.5,8.5 Q49,9 49,12 Q49,15 46.5,15.5 Z" fill={c} opacity={.45} />
  </svg>
);
const Padlock: React.FC<{c: string}> = ({c}) => (
  <svg width={26} height={32} viewBox="0 0 26 32">
    <path d="M6.5,14 V9.5 Q6.5,3 13,3 Q19.5,3 19.5,9.5 V14" fill="none" stroke={c} strokeWidth={3.4} />
    <rect x={2} y={13} width={22} height={17} rx={5} fill={c} />
  </svg>
);
/** 状态栏：左边时间和日期，右边 Wi-Fi 和电量；lock = 锁屏时中间多一把小锁 */
export const StatusBar: React.FC<{clock: string; c: string; lock?: number; style?: React.CSSProperties}> = ({clock, c, lock = 0, style}) => (
  <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: SB_H, ...style}}>
    <div style={{position: 'absolute', left: 52, top: 0, height: SB_H, display: 'flex', alignItems: 'center', gap: 16}}>
      <Txt size={27} color={c} style={{fontVariantNumeric: 'tabular-nums'}}>{clock}</Txt>
      <Txt size={26} color={c} w={600}>{DATE_SHORT}</Txt>
    </div>
    {lock > 0 && <div style={{position: 'absolute', left: 960 - 13, top: (SB_H - 32) / 2 + 2, opacity: lock}}><Padlock c={c} /></div>}
    <div style={{position: 'absolute', right: 52, top: 0, height: SB_H, display: 'flex', alignItems: 'center', gap: 12}}>
      <Wifi c={c} />
      <Txt size={26} color={c} style={{marginLeft: 4}}>{BATTERY}%</Txt>
      <Battery c={c} level={BATTERY / 100} />
    </div>
  </div>
);

/** 主屏幕小白条（第九轮，用户：「一开始就可以有底部的那个小白条以及顶部的状态栏，不需要后面才出现……可以直接成为一部分」） */
export const HomeBar: React.FC<{c: string; o?: number}> = ({c, o = 1}) => (
  <div style={{position: 'absolute', left: 960 - 130, top: 1080 - 26, width: 260, height: 9, borderRadius: 5, background: c, opacity: .7 * o, zIndex: 41}} />
);

// ───────── 一条通知 ─────────
/** 小四叶（app 图标上的）：四片圆叶 + 中间一点空，小尺寸用内联 svg（遮罩图在 20 px 下会糊成一块） */
const CloverGlyph: React.FC<{s: number; c: string}> = ({s, c}) => (
  <svg width={s} height={s} viewBox="-12 -12 24 24">
    {[[0, -5.4], [5.4, 0], [0, 5.4], [-5.4, 0]].map(([x, y]) => <circle key={`${x},${y}`} cx={x} cy={y} r={4.9} fill={c} />)}
    <circle r={2} fill={V.g} />
  </svg>
);
/** 头像位：用户会给原神官方立绘头像（裁好的圆图，放 public/v3x/ending/avatar/，copy.ts 里填 img）；没给之前是一个字 */
const Avatar: React.FC<{m: Msg; pal: Pal; s?: number; k?: number}> = ({m, pal, s = 80, k = 1}) => (
  <div style={{position: 'relative', width: s, height: s, flex: 'none', transform: `scale(${k})`}}>
    {m.img ? (
      <Img src={staticFile(m.img)} style={{width: s, height: s, borderRadius: '50%', objectFit: 'cover'}} />
    ) : (
      <div style={{width: s, height: s, borderRadius: '50%', background: pal === 'element' ? EL_COLOR[m.el] : V.g, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
        <Txt size={s * .46} color={V.cream} style={{marginTop: s * .02}}>{m.chip}</Txt>
      </div>
    )}
    {/* 右下角一枚小 app 图标（iOS 的通讯类通知：大头像 + 角上的 app） */}
    <div style={{position: 'absolute', right: -6, bottom: -6, width: 34, height: 34, borderRadius: 10, background: V.g, boxShadow: `0 0 0 3px ${V.paper}`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      <CloverGlyph s={22} c={V.cream} />
    </div>
  </div>
);

/** 卡片：头像 + 名字 + 一句话。a = 头像弹出（0 → 1，可以过一点），r = 正文从左往右显出来（0 → 1） */
const Card: React.FC<{m: Msg; pal: Pal; a?: number; r?: number; shadow?: string; glass?: boolean}> = ({m, pal, a = 1, r = 1, shadow = CARD_SHADOW, glass}) => {
  const edge = r * 130 - 15;
  const mask = r >= 1 ? undefined : `linear-gradient(90deg, #000 ${edge - 15}%, transparent ${edge}%)`;
  return (
    <div style={{width: LW, height: CARD_H, background: glass ? 'rgba(251,253,243,.56)' : CARD_BG, borderRadius: 30, boxShadow: shadow, display: 'flex', alignItems: 'center', gap: 26, padding: '0 36px 0 24px', boxSizing: 'border-box',
      ...(glass ? {backdropFilter: 'blur(28px) saturate(1.6)', WebkitBackdropFilter: 'blur(28px) saturate(1.6)'} : {})}}>
      <Avatar m={m} pal={pal} k={.55 + .45 * a} />
      <div style={{flex: 1, minWidth: 0}}>
        <Txt size={28} color={V.gd} ls={.04}>{m.who}</Txt>
        <div style={{marginTop: 14, WebkitMaskImage: mask, transform: `translateX(${(1 - r) * 10}px)`}}>
          <Txt size={38} color={UI_INK}>{m.body}</Txt>
        </div>
      </div>
    </div>
  );
};

// ───────── 实时活动：1027 路还有 1 站 ─────────
const BusGlyph: React.FC<{c: string; s?: number}> = ({c, s = 30}) => (
  <svg width={s} height={s} viewBox="0 0 30 30">
    <rect x={4} y={2} width={22} height={21} rx={5} fill={c} />
    <rect x={7.5} y={6} width={15} height={8} rx={2} fill={V.paper} />
    <circle cx={9.5} cy={18.5} r={1.8} fill={V.paper} /><circle cx={20.5} cy={18.5} r={1.8} fill={V.paper} />
    <rect x={6} y={23} width={4.5} height={4} rx={1.5} fill={c} /><rect x={19.5} y={23} width={4.5} height={4} rx={1.5} fill={c} />
  </svg>
);
const LIVE_W = 640, LIVE_H = 214;
/** 车标从 k0 慢慢挪到 k1（整段消息的时间里），离「黄山」那一点越来越近 */
const LiveCard: React.FC<{f: number}> = ({f}) => {
  const k = .62 + .2 * prog(f, PULL_AT, DISMISS_AT - PULL_AT, EASE.sineInOut);
  const tw = LIVE_W - 72, x0 = 36;
  return (
    <div style={{position: 'relative', width: LIVE_W, height: LIVE_H, background: CARD_BG, borderRadius: 34, boxShadow: CARD_SHADOW, overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: 32, top: 28, display: 'flex', alignItems: 'center', gap: 12}}>
        <div style={{width: 44, height: 44, borderRadius: 12, background: V.g, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><BusGlyph c={V.cream} /></div>
        <Txt size={28} color={V.gd}>{LIVE.route}</Txt>
        <Txt size={26} color={V.gd} w={600} style={{opacity: .8}}>{LIVE.dir}</Txt>
      </div>
      <Txt size={58} color={UI_INK} style={{position: 'absolute', left: 34, top: 92}}>{LIVE.left}</Txt>
      <Txt size={28} color={V.gd} style={{position: 'absolute', right: 34, top: 108}}>{LIVE.here}</Txt>
      {/* 进度：一条线，起点上一站、终点本站，车标在中间往前挪 */}
      <div style={{position: 'absolute', left: x0, top: 176, width: tw, height: 8, borderRadius: 4, background: V.light}} />
      <div style={{position: 'absolute', left: x0, top: 176, width: tw * k, height: 8, borderRadius: 4, background: V.g}} />
      <div style={{position: 'absolute', left: x0 + tw - 9, top: 171, width: 18, height: 18, borderRadius: '50%', background: V.paper, boxShadow: `0 0 0 5px ${V.g} inset`}} />
      <div style={{position: 'absolute', left: x0 + tw * k - 20, top: 160, width: 40, height: 40, borderRadius: '50%', background: V.g, boxShadow: `0 0 0 4px ${V.paper}`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><BusGlyph c={V.cream} s={26} /></div>
    </div>
  );
};

// ───────── 壁纸 ─────────
export type Wall = 'flat' | 'photo';
/** 扁平版（默认，10-25 第六轮）：svg 的黄山白天长卷第二屏原样平涂（svg 本来的构图：天都峰落在左边钟的后面，右下大石头上的迎客松），
 *  不加光晕、不加暖色罩，和全片别的城市长卷是同一种画法。
 *  动态：从下拉开始约 13 秒慢慢拉远（1.10 → 1.04，首尾缓），同时几层往左错开——近处的石头和迎客松走得最多、远山最少，像镜头往右挪了一点；云海自己漂。
 *  （往左右平移会把第一屏的宏村切出一条，所以不平移；宏村、南湖、宏村后面的青山三层不画，左边缘不露出村尾那一角） */
const FlatWallpaper: React.FC<{f: number}> = ({f}) => {
  const u = prog(f, PULL_AT - 30, DISMISS_AT + 90 - (PULL_AT - 30), EASE.sineInOut);
  return (
    <AbsoluteFill style={{transform: `scale(${1.1 - .06 * u})`, transformOrigin: '720px 320px'}}>
      <HuangshanBg f={f} view={[1920, 1920]} width={1920} id="end-wall-flat" moon={false} layers={['sky', 'far', 'peaks', 'clouds', 'near']}
        shift={{far: -8 * u, peaks: -20 * u, clouds: -36 * u, near: -80 * u}} />
    </AbsoluteFill>
  );
};
/** 照片版：一张黄山的照片（白天，用户这一趟拍的），动态壁纸 */
/** 天都峰那一段（HuangshanBg 的右半张），云海慢慢漂；整张随手轻轻晃（几层按远近错开几个像素，像 iOS 的透视缩放） */
const WALL_VIEW: [number, number] = [1880, 1920];
const PhotoWallpaper: React.FC<{f: number}> = ({f}) => {
  const w = Math.sin(f / 260 * 2 * Math.PI), w2 = Math.sin(f / 410 * 2 * Math.PI + 1);
  return (
    <AbsoluteFill style={{transform: `scale(${1.06 + .012 * w2}) translate(${4 * w}px, ${3 * w2}px)`}}>
      <HuangshanBg f={f} view={WALL_VIEW} width={1920} id="end-wall" moon={false} layers={['sky', 'far', 'peaks', 'clouds']}
        shift={{far: 3 * w, peaks: 6 * w, clouds: 12 * w}} />
      {/* 傍晚的太阳：右上角一团暖奶白的光（压在最上面一层、很淡），天从这里往外由暖到冷，整张不再是一片绿 */}
      <div style={{position: 'absolute', left: 1230, top: -380, width: 1200, height: 1200, borderRadius: '50%', background: `radial-gradient(closest-side, rgba(253,246,214,${.9 + .05 * w2}), rgba(248,232,170,.5) 30%, rgba(247,236,190,.16) 66%, rgba(247,236,190,0))`}} />
      {/* 暖光压在山和云上一层（很淡），受光的一侧偏暖 */}
      <AbsoluteFill style={{background: 'linear-gradient(200deg, rgba(246,226,160,.32), rgba(246,226,160,.08) 45%, rgba(246,226,160,0) 70%)'}} />
    </AbsoluteFill>
  );
};

/** 锁屏内容。lagL / lagR = 左右两组各自的竖直错位（下拉、上推时的视差），wall = 壁纸的错位 */
const LockScreen: React.FC<{f: number; pal: Pal; wallKind: Wall; wall?: number; lagL?: number; lagR?: number; hideFirst?: boolean; press?: number}> = ({f, pal, wallKind, wall = 0, lagL = 0, lagR = 0, hideFirst, press = 0}) => {
  const n = ARRIVE.filter((t) => f >= t).length;
  const clock = n >= 2 ? CLOCK[1] : CLOCK[0];
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: V.cream}}>
      <AbsoluteFill style={{transform: `translateY(${wall}px)`}}>{wallKind === 'photo' ? <PhotoWallpaper f={f} /> : <FlatWallpaper f={f} />}</AbsoluteFill>
      {/* 左边：日期、大钟、实时活动 */}
      <div style={{position: 'absolute', left: 120, width: LX - 120 - 80, top: 0, height: 1080, transform: `translateY(${lagL}px)`}}>
        <div style={{position: 'absolute', left: 0, right: 0, top: 168, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
          <Txt size={40} color={UI_INK} w={600} ls={.08}>{DATE}</Txt>
          <Txt size={220} color={UI_INK} style={{marginTop: 8, lineHeight: .92, fontVariantNumeric: 'tabular-nums'}}>{clock}</Txt>
        </div>
        <div style={{position: 'absolute', left: (LX - 200 - LIVE_W) / 2, top: 560}}><LiveCard f={f} /></div>
      </div>
      {/* 右边：通知列表 */}
      <div style={{position: 'absolute', left: 0, top: 0, transform: `translateY(${lagR}px)`}}>
        {MSGS.map((m, i) => {
          const t = ARRIVE[i];
          if (i === 0 && hideFirst) return null;
          if (f < t) return null;
          // 自己弹进来：在第一格从上面 18 px、小一号落下来（系统弹簧，过一点点）；头像晚 3 帧弹一下；正文晚 8 帧从左往右显出来
          const own = i === 0 ? 1 : pop(f, t, .5, .78);
          const a = i === 0 ? 1 : pop(f, t + 3, .38, .55);
          const r = i === 0 ? 1 : prog(f, t + 8, 20, sineOut);
          // 后面每进来一条，就被它往下推一格：紧挨着的那条和新的同一帧起步、比新的快（让出位置，不叠在一起），
          //   再往下的每条晚 2 帧（涟漪）；几个弹簧叠起来，位置一直是连续的
          //   （j = 新的那条和我之间隔了几条）
          const push = ARRIVE.slice(i + 1).reduce((acc, t1, j) => (f >= t1 ? acc + (CARD_H + GAP) * pop(f, t1 + 2 * j, .4, .92) : acc), 0);
          const y = -18 * (1 - own) + push;
          const s = (.9 + .1 * own) * (i === MSGS.length - 1 ? 1 - .035 * press : 1);   // 最上面那条被手指按下去一点
          const o = i === 0 ? 1 : Math.min(1, Math.max(0, (f - t - 2) / 8));
          return (
            <div key={i} style={{position: 'absolute', left: 0, top: 0, transform: `translate(${LX}px, ${TOP + y}px) scale(${s})`, transformOrigin: `${LW / 2}px 0px`, opacity: o, zIndex: 10 + i}}>
              <Card m={m} pal={pal} a={a} r={r} />
            </div>
          );
        })}
      </div>

    </AbsoluteFill>
  );
};

/** 整段手机：under = 'hall'（默认）第 0 帧是全员入座的剧场、'seats' 是旧选座图（都冻住）；'none' 直接从锁屏开始。
 *  第九轮（用户 60）：
 *   · 状态栏和主屏幕小白条从第 0 帧就在（不再从顶上滑下来）；
 *   · 纳西妲收到的横幅是毛玻璃（背后的剧场糊开透出来）；
 *   · 下拉通知中心不再让横幅飞进列表（「现实中的系统也不是这样」）：通知中心整张滑下来直接把横幅盖住，列表里本来就有这一条；
 *   · 点通知：不再从卡片放大，照 iPhone——通知中心整张收回去，底下已经是聊天软件；
 *   · 上滑回主屏幕：聊天窗口往前一丢、缩到无限小，露出底下的公交站（公交站 = 主屏幕那一层，Ending5 在底下画）。 */
export const Phone: React.FC<{f: number; pal: Pal; under: Under; wall?: Wall; cta?: Cta}> = ({f, pal, under, wall: wallKind = 'flat', cta}) => {
  const n = ARRIVE.filter((t) => f >= t).length;
  const clock = n >= 2 ? CLOCK[1] : CLOCK[0];
  const p = under === 'none' ? 1 : pullAt(f);
  const press = Math.max(0, Math.min(1, (f - TAP_AT + 4) / 4)) * (1 - prog(f, OPEN_AT, 8));
  const rt = gesture(f, OPEN_AT, 10, .4, .42, 1);                  // 通知中心收回去
  const chatOn = f >= OPEN_AT - 2;
  const q = dismissAt(f);                                          // 上滑回主屏幕：窗口缩小
  const sheetY = -1080 * (1 - p) - 1080 * rt;
  const wall = 1080 * .2 * (1 - p) + 1080 * .15 * rt;
  const lagL = 1080 * (pullAt(f, 2) - p) - 1080 * .06 * rt;
  const lagR = 1080 * (pullAt(f, 4) - p) - 1080 * .14 * rt;
  const drop = pop(f, BANNER_AT, .5, .8);
  const by = BY - (CARD_H + 40) * (1 - drop);
  const bannerOn = under !== 'none' && f >= BANNER_AT && p < .999;
  // 状态栏 / 小白条的颜色跟着底下的东西：剧场（深）上奶白，锁屏和聊天软件（浅）上深绿；通知中心的下沿扫过状态栏时分两截
  const lightUnder = chatOn;
  const baseInk = lightUnder ? UI_INK : APP_INK;
  const edge = Math.max(0, Math.min(SB_H, 1080 * (p - rt)));
  // 窗口缩小：往画面正中略偏上缩，圆角越来越大，最后几帧淡掉
  const ws = 1 - .985 * q, wr = 20 + 60 * q;
  const winT: React.CSSProperties = q > 0 ? {transform: `translateY(${-60 * q}px) scale(${ws})`, transformOrigin: '960px 560px', borderRadius: wr / Math.max(.02, ws), overflow: 'hidden', opacity: 1 - prog(q, .82, .18)} : {};
  const homeInk = q > .02 ? V.cream : baseInk;
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <AbsoluteFill style={winT}>
        {under !== 'none' && !chatOn && (
          <AbsoluteFill style={{transform: `scale(${1 + .012 * prog(f, 0, PULL_AT, EASE.sineInOut)})`, filter: `brightness(${1 - .35 * p})`}}>
            <AppUnder under={under} />
          </AbsoluteFill>
        )}
        {chatOn && <ChatApp f={f} cta={cta} />}
        {bannerOn && (
          <div style={{position: 'absolute', left: 0, top: 0, transform: `translate(${BX}px, ${by}px)`, opacity: Math.min(1, (f - BANNER_AT) / 5)}}>
            <Card m={MSGS[0]} pal={pal} shadow={BANNER_SHADOW} glass />
          </div>
        )}
        {/* 第十一轮（用户 60：「0:06-0:08 顶部有阴影，后来消失了。直接去掉这个通知中心的阴影」）：通知中心这一层去掉投影 */}
        {p > 0 && rt < 1 && (
          <AbsoluteFill style={{transform: `translateY(${sheetY}px)`}}>
            <LockScreen f={f} pal={pal} wallKind={wallKind} wall={wall} lagL={lagL} lagR={lagR} press={press} />
            {f >= TAP_AT - 4 && f < OPEN_AT + 10 && (
              <div style={{position: 'absolute', left: LX + LW * .62 - 40, top: TOP + CARD_H / 2 - 40, width: 80, height: 80, borderRadius: '50%', background: 'rgba(83,145,8,.18)', boxShadow: '0 0 0 3px rgba(251,253,243,.7)',
                opacity: Math.min(1, (f - TAP_AT + 4) / 4) * (1 - prog(f, OPEN_AT, 10)), transform: `scale(${.8 + .2 * Math.min(1, (f - TAP_AT + 4) / 4)})`}} />
            )}
          </AbsoluteFill>
        )}
      </AbsoluteFill>
      {q < .02 && edge < SB_H && <StatusBar clock={clock} c={baseInk} style={{zIndex: 40, clipPath: `inset(${edge}px 0 0 0)`}} />}
      {q < .02 && edge > 0 && <StatusBar clock={clock} c={UI_INK} lock={p * (1 - rt)} style={{zIndex: 40, clipPath: `inset(0 0 ${SB_H - edge}px 0)`}} />}
      {q < .02 && <HomeBar c={homeInk} />}
    </AbsoluteFill>
  );
};
