// 结尾 · 第一拍：须弥朋友的消息。只画屏幕上的界面，不画手机。
//
// 版式照平板横屏的锁屏 / 通知中心：左边日期和大钟，右边一列通知，新的压在最上面、旧的往下让（锁屏通知的真实排法）。
// 每条通知 = 头像位（一个字，不画脸）+ 名字 + 「现在」+ 一句话。
// 接法（under = 'hall'，10-25 第六轮起的默认）：第 0 帧是大合唱视频放完以后回到的全员入座剧场（第七轮起是 anchor 的 ChorusGalaxyHall：深色选座页、全员入座、空座亮着，
//   = A4-Chorus 第 CHORUS_FULL_FRAME 帧），冻住；'seats' = 原来 paper 的选座图 SeatMapT 最后一帧（留档，paper 不再更新）。
//   18 帧 第一条横幅从顶上落下来盖在选座页上（app 里收到消息）→ 84 帧 通知中心从顶上拉下来盖住选座页，
//   第一条已经在列表最上面 → 之后一条条进来。under = 'none'：直接从锁屏开始。
import React from 'react';
import {AbsoluteFill, Freeze, Img, spring, staticFile} from 'remotion';
import {Clover, EASE, Ogee, Txt, V, prog} from '../../travel/kit';
import {bez} from '../../lib/motion';
import {FPS} from '../../theme';
import {SEAT_T_TOTAL, SeatMapT} from '../paper/SeatT';
import {ChorusGalaxyHall} from '../anchor/ChorusGalaxy';
import {CLOCK, DATE, El, MSGS, Msg} from './copy';

export type Pal = 'green' | 'element';
/** 底下那个全屏 app：'hall' = 全员入座的剧场（anchor）；'seats' = paper 的旧选座图；'none' = 不接 app，直接从锁屏开始 */
export type Under = 'hall' | 'seats' | 'none';
/** 结尾第 0 帧冻住的那张 app 画面（E0、E1 共用） */
export const AppUnder: React.FC<{under: Under}> = ({under}) =>
  under === 'hall' ? <ChorusGalaxyHall /> : under === 'seats' ? <Freeze frame={SEAT_T_TOTAL - 1}><SeatMapT /></Freeze> : null;
const EL_COLOR: Record<El, string> = {dendro: V.g, electro: '#9a6fd0', hydro: '#3d9ad8', pyro: '#e2733a', cryo: '#5fb6d0', anemo: '#36ad94'};

// ───────── 时间线（本段的帧） ─────────
export const BANNER_AT = 18, SHEET_AT = 84, SHEET_LEN = 22;
const SHEET_DONE = SHEET_AT + SHEET_LEN;
/** 每条进来的帧：分三拍（1 条 → 2 条 → 3 条），同一拍里相邻两条交叠约 9 帧，不做一条一停的 PPT 式。
 *  第一条是横幅那条（拉下通知中心时已经在列表里） */
export const arrivals = (under: Under) => (under !== 'none' ? [SHEET_DONE, 196, 205, 318, 327, 336] : [24, 120, 129, 250, 259, 268]);
export const MSG_END = 790;                // 这一段多长（最后一拍进来后读约 6 秒，推近「1027」时还读得到）
/** 同物接：最后 62 帧镜头推近到艾尔海森那条里的「1027」（第 4 条，这时在列表第 3 行），切到站牌上的「1027」。
 *  ZOOM_PT = 卡片里「1027」四个数字的中心（画面坐标），推到 ZOOM_S 倍时字高和站牌那边 1.5 倍时一样（40 × 4.2 = 112 × 1.5） */
export const ZOOM_AT = MSG_END - 62, ZOOM_LEN = 62, ZOOM_S = 4.2;   // 推到切点那一帧才到位，切点前不停
const ZOOM_PT = {x: 1033.1, y: 485.2};   // 卡片高 118、第 3 格（10-25 第五轮）
/** 锁屏的镜头：通知中心落定以后一直慢慢推（到推近「1027」之前约 9%），最后 1 秒推进「1027」。
 *  慢推是匀速的，推近那一段叠在它上面（推近起步时速度接得上，不会先停一下） */
const lockCam = (f: number, from: number) => {
  const p = Math.max(0, (f - from) / (ZOOM_AT + ZOOM_LEN - from));
  const bs = 1 + .07 * p, bx = 960 + (ZOOM_PT.x - 960) * .4 * p, by = 540 + (ZOOM_PT.y - 540) * .4 * p;   // 约 9%，拍和拍之间也看得出在推
  const e = prog(f, ZOOM_AT, ZOOM_LEN, EASE.sineInOut);
  const s = Math.exp(Math.log(bs) + (Math.log(ZOOM_S) - Math.log(bs)) * e), cx = bx + (ZOOM_PT.x - bx) * e, cy = by + (ZOOM_PT.y - by) * e;
  return `translate(${960 - cx * s}px, ${540 - cy * s}px) scale(${s})`;
};

// ───────── 版式 ─────────
/** 光从右上来：两层投影往左下（贴地小而实、环境大而软）+ 一圈白边 */
const CARD_SHADOW = `-4px 8px 12px rgba(74,99,1,.18), -24px 48px 90px rgba(74,99,1,.14), 0 0 0 3px rgba(247,252,232,.7)`;
const LX = 860, LW = 940, CARD_H = 118, GAP = 12, TOP = 144;   // 慢推到最大时最上、最下两条都还守住 120

const Chip: React.FC<{m: Msg; pal: Pal; s?: number}> = ({m, pal, s = 80}) => m.img ? (
  <Img src={staticFile(m.img)} style={{width: s, height: s, borderRadius: '50%', objectFit: 'cover', flex: 'none'}} />
) : (
  <div style={{width: s, height: s, borderRadius: '50%', background: pal === 'element' ? EL_COLOR[m.el] : V.g, display: 'flex', alignItems: 'center', justifyContent: 'center', flex: 'none'}}>
    <Txt size={s * .48} color={V.cream} style={{marginTop: s * .02}}>{m.chip}</Txt>
  </div>
);

export const Card: React.FC<{m: Msg; pal: Pal}> = ({m, pal}) => (
  <div style={{width: LW, height: CARD_H, background: V.cream, borderRadius: 30, boxShadow: CARD_SHADOW, display: 'flex', alignItems: 'center', gap: 26, padding: '0 34px 0 24px', boxSizing: 'border-box'}}>
    <Chip m={m} pal={pal} />
    <div style={{flex: 1, minWidth: 0}}>
      {/* 原来右上角每条都写「现在」，同一个信息说六遍，删掉 */}
      <Txt size={30} color={V.g} ls={.04}>{m.who}</Txt>
      <Txt size={40} color={V.deep} style={{marginTop: 14}}>{m.body}</Txt>
    </div>
  </div>
);

/** 锁屏壁纸：晚上 21:37，平板是深色壁纸（deep 平涂），一个被画面左下角裁掉的大四叶印（只比底深一档），右上一片柔光；
 *  菱格只在四叶印里面、很淡。底里有一个大形、有光的方向，奶白的通知卡片是全画面最亮最实的东西；
 *  从选座页的浅色进来、到公交站的夜，一路往暗走 */
export const LOCK_BG = V.deep;
const Wallpaper: React.FC = () => (
  <>
    <div style={{position: 'absolute', right: -360, top: -420, width: 1500, height: 1500, borderRadius: '50%', background: 'radial-gradient(closest-side, rgba(247,252,232,.12), rgba(247,252,232,.04) 60%, rgba(247,252,232,0))'}} />
    <div style={{position: 'absolute', left: -520, top: 200, width: 1500, height: 1500, transform: 'rotate(-12deg)'}}>
      <Clover s={1500} color="#4a8106" />
    </div>
    <div style={{position: 'absolute', left: -520, top: 200, width: 1500, height: 1500, transform: 'rotate(-12deg)', WebkitMaskImage: 'radial-gradient(closest-side, #000 30%, transparent 100%)', opacity: .5}}>
      <Ogee w={1500} h={1500} ground="transparent" line="#447705" id="end-lock-in" />
    </div>
  </>
);

/** 锁屏底：壁纸 + 左边日期大钟 + 右边通知列表 */
const LockScreen: React.FC<{f: number; pal: Pal; at: number[]}> = ({f, pal, at}) => {
  const n = at.filter((t) => f >= t).length;
  const clock = n >= 4 ? CLOCK[1] : CLOCK[0];
  return (
    <AbsoluteFill style={{background: LOCK_BG, overflow: 'hidden'}}>
      <Wallpaper />
      <div style={{position: 'absolute', left: 120, width: LX - 120 - 60, top: 0, bottom: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>
        <Txt size={40} color={V.cream} w={600} ls={.08}>{DATE}</Txt>
        <Txt size={236} color={V.cream} style={{marginTop: 10, lineHeight: .9, fontVariantNumeric: 'tabular-nums'}}>{clock}</Txt>
      </div>
      {MSGS.map((m, i) => {
        const t = at[i];
        if (f < t) return null;
        // 每条自己落下来（弹簧，过冲约 3%）；后面每进来一条，就用那一条的弹簧把它往下推一格——
        //   几个弹簧叠加，交叠进来时位置也是连续的
        const sp = (t0: number) => spring({frame: f - t0, fps: FPS, config: {damping: 17, stiffness: 150, mass: .9}});
        const own = i === 0 && t === SHEET_DONE ? 1 : sp(t);               // 第一条是跟着通知中心一起下来的，不再落一次
        const push = at.slice(i + 1).reduce((a, t1) => (f >= t1 ? a + (CARD_H + GAP) * sp(t1) : a), 0);
        const y = -24 * (1 - own) + push;                                   // 从上面 24 px 落下来（最上沿不压进 120）
        const s = .94 + .06 * own;
        const o = own === 1 ? 1 : Math.min(1, (f - t) / 7);
        return (
          // 位置用浮点的 translate（left / top 会被对齐到整像素，弹簧落定时一帧跳 1–2 px）
          <div key={i} style={{position: 'absolute', left: 0, top: 0, transform: `translate(${LX}px, ${TOP + y}px) scale(${s})`, transformOrigin: `${LW / 2}px 0px`, opacity: o, zIndex: 10 + i}}>
            <Card m={m} pal={pal} />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

/** 拉下通知中心：手指往下一划，起步缓入、后半段收住（不过冲） */
const pull = bez(.42, 0, .2, 1);                 // 起步有 4–6 帧缓入，再快、到位前收住

export const Messages: React.FC<{f: number; pal: Pal; under: Under}> = ({f, pal, under}) => {
  const at = arrivals(under);
  if (under === 'none') return <AbsoluteFill style={{overflow: 'hidden'}}><AbsoluteFill style={{transform: lockCam(f, 0), transformOrigin: '0 0'}}><LockScreen f={f} pal={pal} at={at} /></AbsoluteFill></AbsoluteFill>;
  // app 里的横幅：从顶上落下（弹簧，几乎不过冲）；通知中心拉下来之前先往上收走
  const drop = spring({frame: f - BANNER_AT, fps: FPS, config: {damping: 18, stiffness: 170, mass: .8}});
  const up = prog(f, SHEET_AT - 4, 10, bez(.4, 0, .8, .6));
  const by = TOP + (-CARD_H - 40) * (1 - drop) + (-CARD_H - 60) * up;
  const sheet = prog(f, SHEET_AT, SHEET_LEN, pull);
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      {/* 横幅落下以后选座页不死住：从第 18 帧起慢慢推近约 1.5%（第 0–17 帧一动不动，和 #29 最后一帧一模一样） */}
      <AbsoluteFill style={{transform: `scale(${1 + .015 * prog(f, BANNER_AT, SHEET_DONE - BANNER_AT, EASE.sineInOut)})`}}>
        {f < SHEET_DONE && <AppUnder under={under} />}
        {f >= BANNER_AT && f < SHEET_DONE && (
          <div style={{position: 'absolute', left: (1920 - LW) / 2, top: by}}><Card m={MSGS[0]} pal={pal} /></div>
        )}
      </AbsoluteFill>
      {f >= SHEET_AT && (
        <AbsoluteFill style={{transform: f < SHEET_DONE ? `translateY(${-1080 * (1 - sheet)}px)` : lockCam(f, SHEET_DONE), transformOrigin: '0 0'}}>
          <LockScreen f={Math.max(f, SHEET_DONE)} pal={pal} at={at} />
          {/* 底边的主屏幕指示条：拉下来的时候它跟着通知中心一起走 */}
          <div style={{position: 'absolute', left: 900, top: 1080 - 22, width: 120, height: 8, borderRadius: 4, background: V.cream, opacity: .7}} />
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
