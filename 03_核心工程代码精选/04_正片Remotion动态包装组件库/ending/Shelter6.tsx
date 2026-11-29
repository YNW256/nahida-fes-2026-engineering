// 结尾 · 公交站（10-25 第六轮）：候车亭统一用 svg 会话画的那一座（src/v3x/svg/BusShelter.tsx，正立面、三格各 3 米），
//   ending 只往它留的三个框里叠自己的内容，再补几样它没有的东西：
//   站牌框 → 1027 路的站牌（线路、开往、一列站名，本站高亮）；到站屏框 → 两行点阵（线路 / 到站信息、倒数）；
//   广告灯箱框 → 会场入口的海报（地址是主角、底下一条截屏提示）；
//   到站屏加宽到 1.23 米（screenW）、棚顶站名灯牌（nameSign）、雨棚下一排筒灯（downlights）是 svg 会话 10-25 下午照 ending 的要求收进 BusShelter 的，
//   这里只往灯牌面上叠「公交图标 + 黄山站」；ending 自己补的只剩绕灯飞的小飞蛾、候车亭背后一排矮树丛的剪影。
//   检查点 5 自己搭的那座留在 Shelter.tsx，不再用。
// 世界坐标和 Stop.tsx 同一套（第一个镜头 s = 1 时的画面坐标）。比例 SH.s = 每米 150 px。
import React, {useMemo} from 'react';
import {Img, staticFile} from 'remotion';
import {Txt, V, rand} from '../../travel/kit';
import {newBuf} from '../screen/LedBoard';
import {put, textW, useCjkFont} from '../screen/LedLow';
import {BUS_SHELTER_SLOTS, BusShelter, shelterPal} from '../svg/BusShelter';
import {EBOARD, POSTER, ROUTE, SHELTER_NAME, STOP_DIR, STOPS, TERMINUS} from './copy';
import {LED_DEEP, LedPanel} from './led';
import {CloverMark} from './Shelter';

/** 候车亭：x = 最左那根立柱脚、y = 人行道面、s = 每米多少 px */
export const SH = {x: 230, y: 885, s: 150};
/** 到站屏 1.23 米宽（svg 默认 1.04，拉远那一镜点阵字只有 20 px；这么宽点距 3.1，拉远时一个字 24 px） */
const SCREEN_W = 1.23;
export const SL = BUS_SHELTER_SLOTS(SH.x, SH.y, SH.s, {screenW: SCREEN_W});
const M = (m: number) => m * SH.s, X = (m: number) => SH.x + m * SH.s, Y = (m: number) => SH.y - m * SH.s;
export const SIDEWALK = SH.y;
/** 路沿下沿（马路从这里开始）、花车轮子落地的线（路沿前面 0.3 米） */
export const CURB_BOT = SH.y + M(.78);
export const ROAD_Y = CURB_BOT + M(.3);
/** 雨棚两头（往外挑 0.35 米） */
export const CANOPY_X = {x0: SL.canopy.x0, x1: SL.canopy.x1, top: SL.canopy.y, front: SL.canopy.front};   // 第九轮：svg 重画的平顶，直接用它给的框

const P = shelterPal(1, 1);
const BUSH = '#1e3304', BUSH_HI = '#29440a';
/** 字的最小号：拉远看全的那一镜镜头约 0.86 倍，世界里 28 px 的字上屏 24 px */
const MIN = 28;

// ───────── 到站屏：58 × 22 点，两行原大点阵字（上行线路、下行到站信息 / 倒数），放在 svg 留的框正中 ─────────
const LED_COLS = 58, LED_ROWS = 22, LED_P = 3.1;
export const LED_BOX = (() => {
  const w = (LED_COLS + 1.6) * LED_P, h = (LED_ROWS + 1.6) * LED_P;
  return {x: SL.screen.x + SL.screen.w / 2 - w / 2, y: SL.screen.y + SL.screen.h / 2 - h / 2, w, h};
})();
const EBoard: React.FC<{line2: string; blank?: boolean}> = ({line2, blank}) => {
  const ready = useCjkFont();
  const b = useMemo(() => {
    const buf = newBuf(LED_COLS, LED_ROWS);
    if (!ready) return buf;
    put(buf, EBOARD.route, Math.floor((LED_COLS - textW(EBOARD.route)) / 2), 1, 1);
    if (!blank && line2) put(buf, line2, Math.floor((LED_COLS - textW(line2)) / 2), 12, 1);
    return buf;
  }, [ready, line2, blank]);
  return <LedPanel b={b} pitch={LED_P} pal={LED_DEEP} r={3} shadow={false} res={6} style={{position: 'absolute', left: LED_BOX.x, top: LED_BOX.y}} />;
};

// ───────── 站牌：线路号 + 开往，下面一列站名（走过的空心圆点、本站高亮、终点站四叶印）─────────
const Board: React.FC = () => {
  const {x, y, w, h} = SL.board;
  const head = 88, rows = STOPS.length + 1, rowH = (h - head - 8) / rows;
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w, height: h, background: V.paper, overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: -10, boxShadow: '0 0 60px 10px rgba(247,252,232,.16)'}} />
      <div style={{position: 'absolute', left: 0, top: 0, width: w, height: head, background: V.g, paddingLeft: 14, boxSizing: 'border-box', display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
        <div style={{display: 'flex', alignItems: 'baseline'}}>
          <Txt size={42} color={V.cream} style={{lineHeight: .92}}>{ROUTE}</Txt>
          <Txt size={MIN} color={V.cream} style={{marginLeft: 3}}>路</Txt>
        </div>
        <Txt size={MIN} color={V.cream} style={{marginTop: 4, whiteSpace: 'nowrap'}}>{STOP_DIR}</Txt>
      </div>
      <div style={{position: 'absolute', left: 25, top: head + 4 + rowH / 2, width: 5, height: rowH * (rows - 1), background: V.mid, borderRadius: 3}} />
      {[...STOPS, ''].map((s, i) => {
        const yy = head + 4 + i * rowH, here = i === STOPS.length - 1, end = i === STOPS.length;
        return (
          <div key={i} style={{position: 'absolute', left: 0, top: yy, height: rowH, width: w, display: 'flex', alignItems: 'center'}}>
            {end ? (
              <div style={{position: 'absolute', left: 14, top: rowH / 2 - 13.5, width: 27, height: 27, borderRadius: '50%', background: V.g, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><CloverMark s={17} color={V.cream} /></div>
            ) : (
              <div style={{position: 'absolute', left: 27.5 - 8, top: rowH / 2 - 8, width: 16, height: 16, borderRadius: '50%', background: here ? V.g : V.paper, boxShadow: `0 0 0 4px ${here ? V.g : V.mid} inset`}} />
            )}
            {here ? (
              <div style={{position: 'absolute', left: 46, background: V.g, borderRadius: 7, padding: '0 8px'}}><Txt size={MIN} color={V.cream}>{s}</Txt></div>
            ) : (
              <Txt size={MIN} color={end ? V.g : V.gd} style={{position: 'absolute', left: 54}}>{end ? TERMINUS : s}</Txt>
            )}
          </div>
        );
      })}
    </div>
  );
};

// ───────── 广告灯箱：会场入口的海报（横的，2.9 × 1.42 米）。hint = 底下一条「来不及输入？先截屏」淡进来（0 → 1）─────────
const Poster: React.FC<{addr: string; hint: number; f: number}> = ({addr, hint, f}) => {
  const {x, y, w, h} = SL.ad;
  const band = 50, row = 42, url = 66, pad = 14;
  return (
    <div style={{position: 'absolute', left: x, top: y, width: w, height: h}}>
      {/* 灯箱是这一镜最亮的面：一圈冷奶白的光，像灯管一样很慢地呼吸（4 秒一次，倒数那 20 秒画面不冻住） */}
      <div style={{position: 'absolute', inset: -4, boxShadow: `0 0 110px 26px rgba(247,252,232,${.16 + .05 * Math.sin(f / 240 * 2 * Math.PI)})`}} />
      <div style={{position: 'absolute', inset: 0, background: V.paper, overflow: 'hidden'}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: w, height: band, background: V.g, display: 'flex', alignItems: 'center', gap: 10, paddingLeft: pad, boxSizing: 'border-box'}}>
          <CloverMark s={30} color={V.cream} />
          <Txt size={30} color={V.cream} ls={.04}>{POSTER.title}</Txt>
        </div>
        <div style={{position: 'absolute', left: pad, right: pad, top: band, height: row, display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
          <Txt size={MIN} color={V.gd}>{POSTER.label}</Txt>
          <Txt size={MIN} color={V.gd}>{POSTER.sub}</Txt>
        </div>
        <div style={{position: 'absolute', left: pad - 4, right: pad - 4, top: band + row, height: url, background: V.deep, borderRadius: 10, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
          <Txt size={35} color={V.cream} style={{letterSpacing: '.01em'}}>{addr}</Txt>
        </div>
        {/* 截屏提示：倒数开始几秒以后淡进来（来不及输网址的人先截屏） */}
        <div style={{position: 'absolute', left: 0, top: band + row + url + 6, width: w, bottom: 0, background: V.light, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, opacity: hint}}>
          <svg width={28} height={28} viewBox="0 0 28 28" style={{transform: `scale(${.8 + .2 * hint})`}}>
            <path d="M3,9 V3 H9 M19,3 H25 V9 M25,19 V25 H19 M9,25 H3 V19" fill="none" stroke={V.deep} strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" />
            <circle cx={14} cy={14} r={4} fill={V.deep} />
          </svg>
          <Txt size={MIN} color={V.deep} style={{transform: `translateY(${(1 - hint) * 5}px)`}}>{POSTER.hint}</Txt>
        </div>
      </div>
    </div>
  );
};

// ───────── 第九轮：svg 重画的候车亭只有两块 16:9 的屏（用户：「三块牌子……都太小，而且文字又很拥挤，不建议这样设计」）─────────
/** 电子站牌（液晶）：上面一条窄条是公交图标 + 线路；屏里按状态排两行——等车时「下一班 1027路 / 还有 15 秒」倒数，进站、到站、请上车、发车 */
export type BoardState = {k: 'wait'; sec: number} | {k: 'coming'; blank: boolean} | {k: 'here'; blank: boolean} | {k: 'board'} | {k: 'go'; blank: boolean};
const LCD_BG = '#101a02', LCD_ON = '#e9ffb4', LCD_DIM = 'rgba(233,255,180,.62)';
const EBoard2: React.FC<{st: BoardState; f: number}> = ({st, f}) => {
  const {x, y, w, h} = SL.board, H = SL.boardHead;
  const big = (t: string, blank = false) => <Txt size={52} color={LCD_ON} style={{opacity: blank ? .15 : 1, textShadow: '0 0 14px rgba(233,255,180,.45)'}}>{t}</Txt>;
  return (
    <>
      <div style={{position: 'absolute', left: H.x, top: H.y, width: H.w, height: H.h, background: V.g, display: 'flex', alignItems: 'center', gap: 8, paddingLeft: 10, boxSizing: 'border-box'}}>
        <svg width={20} height={20} viewBox="0 0 30 30"><rect x={4} y={2} width={22} height={21} rx={5} fill={V.cream} /><rect x={7.5} y={6} width={15} height={8} rx={2} fill={V.g} /><circle cx={9.5} cy={18.5} r={1.8} fill={V.g} /><circle cx={20.5} cy={18.5} r={1.8} fill={V.g} /></svg>
        <Txt size={22} color={V.cream}>{ROUTE}路 · {STOP_DIR}</Txt>
      </div>
      <div style={{position: 'absolute', left: x, top: y, width: w, height: h, background: LCD_BG, overflow: 'hidden', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 10,
        boxShadow: '0 0 50px 8px rgba(233,255,180,.10)'}}>
        {st.k === 'wait' && <><Txt size={30} color={LCD_DIM}>下一班 {ROUTE}路</Txt>{big(`还有 ${st.sec} 秒`)}</>}
        {st.k === 'coming' && <><Txt size={30} color={LCD_DIM}>{ROUTE}路</Txt>{big(EBOARD.coming, st.blank)}</>}
        {st.k === 'here' && <><Txt size={30} color={LCD_DIM}>{ROUTE}路</Txt>{big(EBOARD.here, st.blank)}</>}
        {st.k === 'board' && <><Txt size={30} color={LCD_DIM}>{STOP_DIR}</Txt>{big('请上车')}</>}
        {st.k === 'go' && <><Txt size={30} color={LCD_DIM}>{ROUTE}路</Txt>{big(EBOARD.go, st.blank)}</>}
        {/* 液晶屏上一道很淡的扫描反光，几秒扫一次 */}
        <div style={{position: 'absolute', top: 0, bottom: 0, width: 60, left: -80 + ((f % 300) / 300) * (w + 160), background: 'linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,.06), rgba(255,255,255,0))'}} />
      </div>
    </>
  );
};
/** 广告灯箱（16:9）：联动同人文社团的生日会广告（用户：「广告的话，要放关于联动同人文社团联动同人文活动的那个广告」）。
 *  第十轮（用户 60：「广告屏希望不要有抖动，注意色调和灯光效果哦（想象一下那种灯箱公交广告牌，甚至看你会有轻微的背光闪烁）（稍微标记"联动活动"）」，
 *  广告换成用户给的「2026 同人文生日会」宣传图）：做成夜里的背光灯箱——
 *   · 画面完全静止（原来托腮表情包在轻轻摇，看着像抖），整块只跟着镜头走；
 *   · 背光：中间亮、四边略暗，背后三根灯管各透出一道很淡的竖亮带；外面一圈冷白光晕，脚下人行道上一摊光；
 *   · 背光闪烁：每隔 4–6 秒灯管闪一下（暗一成多、三四帧），三次里大约有一次连闪两下，光晕和地上的光跟着一起暗；
 *   · 玻璃：一道斜反光、上沿一条细亮边；左上角一枚小小的「联动活动」角标 */
// 第十一轮（用户：「广告屏用这个：……/线下_关注引导海报/素材/联动同人文活动专栏封面3-4.png」，图是 3:2；灯箱跟着改成 3:2，图正好铺满）
const AD_POSTER = {src: 'v3x/ending/ad_dawen.png', aspect: 1444 / 964} as {src: string; aspect: number} | null;
const FLICKS = (() => {
  const out: {t: number; dbl: boolean}[] = [];
  for (let t = 80, i = 0; t < 8000; i++) { out.push({t, dbl: rand(i * 3 + 51) < .35}); t += 240 + Math.floor(rand(i * 3 + 52) * 120); }
  return out;
})();
/** 背光亮度（1 = 常亮）：闪的那几帧往下掉一点 */
export const adBacklight = (f: number) => {
  let b = 1;
  for (const e of FLICKS) {
    const d = f - e.t;
    if (d < 0) break;
    if (d < 4) b = Math.min(b, [.84, .92, .87, .97][d]);
    else if (e.dbl && d >= 8 && d < 11) b = Math.min(b, [.9, .83, .95][d - 8]);
  }
  return b;
};
const AdPoster: React.FC<{w: number; h: number}> = ({w, h}) => {
  if (AD_POSTER) {
    // 宣传图比 16:9 窄：按高度放满、居中，两边用同一张图放大糊开垫底（不裁掉图上的字）
    const pw = Math.min(w, h * AD_POSTER.aspect), src = staticFile(AD_POSTER.src);
    return (
      <>
        <Img src={src} style={{position: 'absolute', left: -w * .1, top: -h * .1, width: w * 1.2, height: h * 1.2, objectFit: 'cover', filter: 'blur(10px) saturate(.9)', opacity: .9}} />
        <Img src={src} style={{position: 'absolute', left: (w - pw) / 2, top: 0, width: pw, height: h}} />
      </>
    );
  }
  return (
    <>
      <Img src={staticFile('lang/kv-bg.jpg')} style={{position: 'absolute', left: -w * .25, top: -h * .1, width: w * 1.5, height: h * 1.5 * 1350 / 2400 * 16 / 9, objectFit: 'cover'}} />
      <Img src={staticFile('lang/kv-fg.png')} style={{position: 'absolute', left: -w * .25, top: -h * .1, width: w * 1.5, height: h * 1.5 * 1350 / 2400 * 16 / 9, objectFit: 'cover'}} />
      <div style={{position: 'absolute', left: 0, top: 0, width: w * .62, height: h, background: 'linear-gradient(90deg, rgba(251,253,243,.92) 60%, rgba(251,253,243,0))'}} />
      <div style={{position: 'absolute', left: 16, top: 40, display: 'flex', flexDirection: 'column', gap: 6}}>
        <Txt size={30} color={V.g} w={600}>联动同人文社团</Txt>
        <Txt size={52} color={V.deep} ls={.04}>旅叶知微</Txt>
        <Txt size={28} color={V.gd}>第四届纳西妲生日会</Txt>
      </div>
      <Img src={staticFile('v3x/ending/sticker/cheek.png')} style={{position: 'absolute', right: -6, bottom: -14, height: h * .92, objectFit: 'contain'}} />
    </>
  );
};
const AdBox: React.FC<{f: number}> = ({f}) => {
  const {x, y, w, h} = SL.ad, b = adBacklight(f);
  return (
    <>
      {/* 脚下人行道上的一摊光（灯箱下沿离地 0.74 米） */}
      <div style={{position: 'absolute', left: x - w * .2, top: SH.y - 34, width: w * 1.4, height: 80, borderRadius: '50%',
        background: 'radial-gradient(closest-side, rgba(236,248,214,.30), rgba(236,248,214,0))', opacity: b}} />
      <div style={{position: 'absolute', left: x, top: y, width: w, height: h}}>
        <div style={{position: 'absolute', inset: 0, boxShadow: `0 0 40px 6px rgba(240,250,226,${.26 * b}), 0 0 150px 46px rgba(214,236,182,${.13 * b})`}} />
        <div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: V.paper}}>
          <AdPoster w={w} h={h} />
          {/* 背光：灯管三道竖亮带 + 中间亮四边暗 */}
          <div style={{position: 'absolute', inset: 0, mixBlendMode: 'screen',
            background: 'linear-gradient(90deg, rgba(255,255,240,0) 10%, rgba(255,255,240,.07) 20%, rgba(255,255,240,0) 30%, rgba(255,255,240,0) 40%, rgba(255,255,240,.07) 50%, rgba(255,255,240,0) 60%, rgba(255,255,240,0) 70%, rgba(255,255,240,.07) 80%, rgba(255,255,240,0) 90%)'}} />
          <div style={{position: 'absolute', inset: 0, mixBlendMode: 'screen', background: 'radial-gradient(ellipse 60% 70% at 50% 48%, rgba(255,255,244,.12), rgba(255,255,244,0))'}} />
          <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(ellipse 78% 90% at 50% 50%, rgba(28,42,0,0) 62%, rgba(28,42,0,.2) 100%)'}} />
          {/* 色调：夜里灯箱的白不是纯白——整块乘一层浅奶绿，和全片的绿调接上 */}
          <div style={{position: 'absolute', inset: 0, background: '#e3efc6', mixBlendMode: 'multiply', opacity: .55}} />
          {/* 「联动活动」角标 */}
          <div style={{position: 'absolute', left: 8, top: 8, height: 22, padding: '0 9px 0 6px', borderRadius: 11, background: V.g, display: 'flex', alignItems: 'center', gap: 4, boxShadow: '0 1px 3px rgba(40,60,0,.25)'}}>
            <CloverMark s={13} color={V.cream} /><Txt size={13} color={V.cream} ls={.08}>联动活动</Txt>
          </div>
          {/* 闪的那几帧：整块暗下去 */}
          {b < 1 && <div style={{position: 'absolute', inset: 0, background: '#1a2600', opacity: (1 - b) * 1.15}} />}
          {/* 玻璃：斜反光 + 上沿细亮边 */}
          <div style={{position: 'absolute', inset: 0, background: 'linear-gradient(112deg, rgba(255,255,255,0) 28%, rgba(255,255,255,.11) 36%, rgba(255,255,255,.04) 44%, rgba(255,255,255,0) 50%)'}} />
          <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 2, background: 'rgba(255,255,255,.35)'}} />
        </div>
      </div>
    </>
  );
};

// ───────── 补的几样 ─────────
/** 棚顶站名灯牌的面上：公交图标 + 站名（灯牌本身是 svg 的 nameSign） */
const NameSign: React.FC = () => (
  <div style={{position: 'absolute', left: SL.name.x, top: SL.name.y, width: SL.name.w, height: SL.name.h, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 12}}>
    <div style={{width: 36, height: 36, borderRadius: 9, background: V.g, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
      <svg width={25} height={25} viewBox="0 0 30 30"><rect x={4} y={2} width={22} height={21} rx={5} fill={V.cream} /><rect x={7.5} y={6} width={15} height={8} rx={2} fill={V.g} /><circle cx={9.5} cy={18.5} r={1.8} fill={V.g} /><circle cx={20.5} cy={18.5} r={1.8} fill={V.g} /></svg>
    </div>
    <Txt size={36} color={V.deep} ls={.16}>{SHELTER_NAME}</Txt>
  </div>
);

/** 候车亭背后一排矮树丛的剪影（隔开远处的峰） */
const bushPath = (() => {
  let d = `M-900,${SIDEWALK}`;
  let x = -900;
  for (let i = 0; x < 3900; i++) {
    const w = 80 + 70 * Math.abs(Math.sin(i * 2.3)), top = SIDEWALK - 210 + 40 * Math.sin(i * 1.7) + 22 * Math.sin(i * 4.1);
    d += ` L${x.toFixed(0)},${(top + 26).toFixed(0)} Q${(x + w / 2).toFixed(0)},${(top - 30).toFixed(0)} ${(x + w).toFixed(0)},${(top + 26).toFixed(0)}`;
    x += w * .8;
  }
  return `${d} L3900,${SIDEWALK} Z`;
})();

/** 第十一轮（用户：「公交车站的灯光不太对，现在的像是筒灯？实际上还可以加一些灯下的浮尘或小飞虫（很小）」）：
 *  顶棚下沿换成每格一根长灯管（BusShelter 的 tubes），灯管下面一片很小很淡的浮尘慢慢飘、一闪一闪，三只小虫绕着灯管飞（只在灯管下方的那截空里，不飞到字上） */
const TUBE_Y = SH.y - (2.72 - .03) * SH.s;
const bayX = (b: number, u: number) => SH.x + (b * 3 + .3 + u * 2.4) * SH.s;
const MOTES = Array.from({length: 42}, (_, i) => ({b: i % 3, u: rand(i * 7 + 1), y: 22 + rand(i * 7 + 2) * 250, r: .9 + rand(i * 7 + 3) * 1.4, ph: rand(i * 7 + 4) * 6.28, sp: .4 + rand(i * 7 + 5) * .8}));
const BUGS: [number, number, number][] = [[0, .7, 21], [1, .25, 17], [2, .55, 19]];
const LightMotes: React.FC<{f: number; on: number}> = ({f, on}) => (
  <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', opacity: on}}>
    {MOTES.map((m, i) => {
      const t = f / 60, y = TUBE_Y + ((m.y - t * 6 * m.sp) % 270 + 270) % 270 + 20, x = bayX(m.b, m.u) + 10 * Math.sin(t * m.sp + m.ph);
      const fade = Math.min(1, (y - TUBE_Y - 20) / 40, (TUBE_Y + 290 - y) / 60);
      return <circle key={i} cx={x} cy={y} r={m.r} fill={V.cream} opacity={Math.max(0, fade) * (.18 + .22 * (.5 + .5 * Math.sin(t * 3.1 + m.ph)))} />;
    })}
    {BUGS.map(([b, u, per], i) => {
      const t = f / per, cx = bayX(b, u), x = cx + 46 * Math.sin(t * 1.3 + i * 2) + 9 * Math.sin(t * 5.3), y = TUBE_Y + 26 + 16 * Math.sin(t * 2.1 + i) + 6 * Math.cos(t * 4.7);
      return <circle key={`b${i}`} cx={x} cy={y} r={2.1} fill={V.light} opacity={.85} />;
    })}
  </svg>
);

/** 整座候车亭 + 脚下的人行道和马路（画在花车后面） */
export const Shelter6: React.FC<{f: number; st: BoardState; dim?: number}> = ({f, st, dim = 0}) => (
  <>
    <svg width={4800} height={2400} viewBox="-900 0 4800 2400" style={{position: 'absolute', left: -900, top: 0, overflow: 'visible'}}>
      <path d={bushPath} fill={BUSH} />
      <path d={bushPath} fill="none" stroke={BUSH_HI} strokeWidth={4} opacity={.8} />
      {/* 等车时灯管闪一下：筒灯跟着 dim 暗下去 */}
      <BusShelter x={SH.x} y={SH.y} s={SH.s} night={1} lights={1} pal={P} board={<g />} ad={<g />} screen={<g />} screenW={SCREEN_W}
        nameSign downlights={1 - .7 * dim} tubes ground={{x0: -900, x1: 3900, roadTo: 2400}} />
    </svg>
    <NameSign />
    <EBoard2 st={st} f={f} />
    <AdBox f={f} />
    <LightMotes f={f} on={1 - .7 * dim} />
  </>
);
