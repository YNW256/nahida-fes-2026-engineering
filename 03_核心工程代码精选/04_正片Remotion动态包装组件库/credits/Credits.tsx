// 片尾名单 + 结束卡（10-25 重做，用户上午的意见）：一台小票机，一张一张打。
//   左：小票机斜放（不同段落斜的方向不同），委员会、各组、主线、每个单品、大合唱、鸣谢各打一张；打完往上一扯、在锯齿刀上撕下飞走。
//   右：跟着这张小票——单品和主线放作品画面，制作组和鸣谢放一句感谢或祝福。
//   底：绝区零 / 异环式的文字滚动背景（BgType.tsx），换段落时强调带换字、滚动加速一把。
//   最后一张就是结束卡：打完不扔，被拿起来放到画面正中，盖上须弥的章，整片淡出。
// 片尾和结束卡是同一条时间线（Master），两个合成各取一段，所以接缝天然对上。第 0 帧是静止的待机画面（结尾引导冻的就是它）。
import React from 'react';
import {AbsoluteFill, Easing, useCurrentFrame} from 'remotion';
import {RoundStamp} from '../paper/stamps';
import {BgType} from './BgType';
import {CREDITS_FRAMES, END_FRAMES, LAID, LAST_LAID, LAST_TM, Laid, SEC_GAP, TEAR, TILTS, TIMES, Tm, fed, sectionAt} from './layout';
import {PanelView} from './Panel';
import {ScatterLayer} from './Scatter';
import {Nameplate, PrinterBack, PrinterFront} from './Printer';
import {ReceiptBody} from './Receipt';
import {Section} from './roster';

const clamp = (x: number) => Math.min(1, Math.max(0, x));
const PX = 612, PY = 930;                 // 出纸口中点（屏幕坐标）
const STUB = 8;                           // 撕完以后口外露着的一截纸头
const PAPER_SHADOW = 'drop-shadow(-4px 8px 12px rgba(0,0,0,.30)) drop-shadow(-24px 48px 90px rgba(0,0,0,.26))';

/** 打印机的倾斜：每段一个方向；换段落时（上一段最后一张撕下那一刻起）40 帧转过去，弹簧过冲小于 8% */
const tiltAt = (f: number) => {
  let cur = TILTS[TIMES[0].section];
  for (let i = 1; i < TIMES.length; i++) {
    const tm = TIMES[i];
    if (!tm.secStart) continue;
    const t0 = TIMES[i - 1].tear;
    if (f < t0) break;
    const prev = TILTS[TIMES[i - 1].section], next = TILTS[tm.section];
    const k = Easing.bezier(.34, 1.18, .5, 1)(clamp((f - t0) / 40));
    cur = prev + (next - prev) * k;
  }
  return cur;
};

/** 一张小票在打印机坐标里的样子：attached = 还连着纸卷（下沿在出纸口），撕下以后往上一扯飞走 */
const ReceiptOnPrinter: React.FC<{l: Laid; tm: Tm; f: number; side: number; keep?: boolean}> = ({l, tm, f, side, keep}) => {
  const s = fed(tm, f) + STUB;
  // 撕：前 6 帧往上绷紧一点，撕下后飞走（4 帧缓入起步，越来越快），带一点往外翻的透视
  const tense = keep ? 0 : Easing.bezier(.5, 0, .9, .5)(clamp((f - tm.tear + 6) / 6)) * (1 - clamp((f - tm.tear) / 2));
  const u = keep ? 0 : clamp((f - tm.tear) / TEAR);
  const fly = u * u * (1.15 - .15 * u);
  const ty = -s - tense * 5 - fly * 1500;
  const tx = side * fly * 260;
  const rot = side * (fly * 9 + tense * .4);
  return (
    // 10-26 抖动检查：走纸的位置原来写在 top 上，被吸到整像素，滚动按 1、1、2 像素一顿一顿；挪进 transform（亚像素）
    <div style={{position: 'absolute', left: -l.W / 2, top: 0, width: l.W, height: l.L, transformOrigin: '50% 100%',
      transform: `translate(${tx}px, ${ty}px) rotate(${rot}deg) perspective(1800px) rotateX(${fly * 26}deg)`, filter: PAPER_SHADOW}}>
      <ReceiptBody l={l} />
      {/* 刚从口里出来的那一截被机盖挡着光，暗一点 */}
      {u === 0 && <div style={{position: 'absolute', left: 0, top: Math.max(0, s - 46), width: l.W, height: Math.min(46, s), background: 'linear-gradient(rgba(20,26,22,0), rgba(20,26,22,.22))'}} />}
    </div>
  );
};

export const Master: React.FC<{f: number}> = ({f}) => {
  const cam = {x: 14 * Math.sin((f / 900) * Math.PI * 2), y: 8 * Math.sin((f / 1300) * Math.PI * 2 + 1)};
  const camK = clamp(f / 60);                         // 第 0 帧镜头在原位，慢慢开始漂
  cam.x *= camK; cam.y *= camK;
  const at = sectionAt(f);
  const prevSecIdx = TIMES.findIndex((t) => t.secStart && t.section === at.sec);
  let sec: Section = at.sec, since = at.since;
  let prevSec: Section | undefined = prevSecIdx > 0 ? TIMES[prevSecIdx - 1].section : undefined;
  if (f >= CREDITS_FRAMES + END_BAND) { prevSec = sec; sec = 'end'; since = CREDITS_FRAMES + END_BAND; }      // 盖完章，色带换成 THANK YOU
  const kicks = [...TIMES.filter((t, i) => i > 0 && t.secStart).map((t) => t.start - SEC_GAP), CREDITS_FRAMES + END_BAND];
  const tilt = tiltAt(f);
  // 结束卡阶段（f ≥ CREDITS_FRAMES）：打印机沉下去、背景慢下来变暗，最后一张被拿到画面正中
  const e = f - CREDITS_FRAMES;
  const sink = Easing.bezier(.5, 0, .75, 0)(clamp((e - 6) / 46));
  const calm = Easing.bezier(.3, 0, .3, 1)(clamp(e / 120));
  const fadeOut = Easing.bezier(.4, 0, .6, 1)(clamp((e - (END_FRAMES - 82)) / 70));     // 最后 12 帧全黑
  // 正在打的、正在飞走的
  const live: {l: Laid; tm: Tm; i: number}[] = [];
  // 上一张撕下那一刻起，下一张的纸头（8 px）就露在口外
  TIMES.forEach((tm, i) => { if (f >= (i ? TIMES[i - 1].tear : -1e9) && f < tm.gone + 1) live.push({l: LAID[i], tm, i}); });
  const lastOn = f >= TIMES[TIMES.length - 1].tear && f < CREDITS_FRAMES;
  const jolt = TIMES.reduce((a, tm) => a + (f >= tm.tear && f < tm.tear + 8 ? 2.2 * Math.exp(-(f - tm.tear) * .5) * Math.cos((f - tm.tear) * 1.6) : 0), 0);
  const printing = TIMES.some((tm) => f >= tm.start && f < tm.stop) || (f >= LAST_TM.start && f < LAST_TM.stop);
  const led = printing ? .75 + .25 * Math.sin(f * .9) : 1;
  const side = (t: number) => (t < 0 ? -1 : 1);
  const push = 1 + .035 * Easing.bezier(.45, 0, .55, 1)(clamp((e - 40) / (END_FRAMES - 40)));     // 结束卡：镜头极慢地往前靠
  return (
    <AbsoluteFill style={{background: '#000', overflow: 'hidden'}}>
      <AbsoluteFill style={{opacity: 1 - fadeOut, transform: `scale(${push})`, transformOrigin: '960px 540px'}}>
        <BgType f={f} sec={sec} secSince={since} kicks={kicks} prevSec={prevSec} cam={cam} calm={calm} dim={.38 * calm} />
        {/* 线下活动的照片：散落在整个背景上（色带之上、小票之下） */}
        <ScatterLayer f={f} cam={cam} />
        {/* 右半边 */}
        {live.map(({l, tm, i}) => <PanelView key={i} f={f} l={l} tm={tm} cam={cam} tilt={tilt} />)}
        {/* 打印机 + 纸：绕出纸口转 tilt */}
        {/* 位置跟着镜头漂、是小数：写在 left / top 上会被吸到整像素（10-26 抖动检查：名单每隔一阵少走 1 像素），一律放进 transform */}
        <div style={{position: 'absolute', left: 0, top: 0, width: 0, height: 0, transform: `translate(${PX + cam.x * .85}px, ${PY + cam.y * .85 + sink * 420}px) rotate(${tilt}deg)`}}>
          <PrinterBack />
          {lastOn && <ReceiptOnPrinter l={LAST_LAID} tm={LAST_TM} f={f} side={1} keep />}
          {live.map(({l, tm, i}) => <ReceiptOnPrinter key={i} l={l} tm={tm} f={f} side={side(tilt)} />)}
          <PrinterFront led={led} jolt={jolt} />
          <Nameplate />
        </div>
        {f >= CREDITS_FRAMES && <EndReceipt e={e} cam={cam} tilt={tilt} />}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ───────── 结束卡：最后一张被拿到画面正中，盖章（章盖在小票上留好的「纪念章」框里，不压字） ─────────
const END_LIFT = 50, HOVER = 6, SLAM = 4;
const END_BAND = END_LIFT + 14 + HOVER + SLAM + 20;
const SEAL_ROW = LAST_LAID.rows.find((r) => r.k === 'seal')!;
const SEAL_Y = SEAL_ROW.y, SEAL_H = SEAL_ROW.h, SEAL_D = 236;
const FIT = Math.min(1.12, 836 / LAST_LAID.L);          // 放到正中时上下守住 120 边距
const EndReceipt: React.FC<{e: number; cam: {x: number; y: number}; tilt: number}> = ({e, cam, tilt}) => {
  const l = LAST_LAID;
  // 从打印机上的位置（下沿在出纸口）到画面正中：位置用弹簧（过冲 < 8%），角度从打印机的斜度转到 -1.5°
  const k = (() => { const t = clamp(e / END_LIFT); return t >= 1 ? 1 : 1 - Math.exp(-5.6 * t) * Math.cos(4.6 * t) * (1 - t * .2); })();
  // 起点 = 它在打印机上的位置：绕出纸口转了 tilt，中心离出纸口 L/2 + STUB
  const d = l.L / 2 + STUB, th = (tilt * Math.PI) / 180;
  const fromX = PX + cam.x * .85 + d * Math.sin(th), fromY = PY + cam.y * .85 - d * Math.cos(th);
  const toX = 960, toY = 540;
  const s = 1 + (FIT - 1) * k;
  const cx = fromX + (toX - fromX) * k, cy = fromY + (toY - fromY) * k;
  const rot = tilt + (-1.5 - tilt) * k + .4 * Math.sin(e / 60) * clamp((e - END_LIFT) / 60);
  const rx = 10 * Math.sin(Math.PI * clamp(e / END_LIFT)) * (1 - clamp(e / END_LIFT) * .6);
  const s0 = END_LIFT + 14;
  const hover = clamp((e - s0) / HOVER), slam = Easing.in(Easing.quad)(clamp((e - s0 - HOVER) / SLAM));
  const seal = e < s0 ? null : e < s0 + HOVER ? {s: 1.3, o: hover * .25} : {s: 1.3 - .3 * slam, o: .25 + .7 * slam};
  const hit = s0 + HOVER + SLAM;
  const press = e >= hit ? Math.exp(-(e - hit) * .32) * Math.cos((e - hit) * .9) : 0;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, perspective: 2000, perspectiveOrigin: '960px 540px'}}>
      {/* 10-26 抖动检查：进场减速的尾巴一格一格（位置写在 left / top 上被吸整像素），挪进 transform */}
      <div style={{position: 'absolute', left: 0, top: 0, width: l.W, height: l.L,
        transform: `translate(${cx - l.W / 2}px, ${cy - l.L / 2}px) rotate(${rot}deg) rotateX(${rx}deg) scale(${s * (1 - press * .008)})`, filter: PAPER_SHADOW}}>
        <ReceiptBody l={l} />
        {k < 1 && <div style={{position: 'absolute', left: 0, top: l.L - 46, width: l.W, height: 46, opacity: 1 - clamp(e / 10), background: 'linear-gradient(rgba(20,26,22,0), rgba(20,26,22,.22))'}} />}
        {seal && (
          <div style={{position: 'absolute', left: l.W / 2 - SEAL_D / 2, top: SEAL_Y + SEAL_H / 2 - SEAL_D / 2, width: SEAL_D, height: SEAL_D, opacity: seal.o, transform: `rotate(-14deg) scale(${seal.s})`}}>
            <RoundStamp code="SMR" d={SEAL_D} id="creditsEndSMR" seed={27} date="2026.10.27" color="#d9a92c" />
          </div>
        )}
      </div>
    </div>
  );
};

/** 片尾合成（0 – CREDITS_FRAMES） */
export const CreditsRoll: React.FC = () => <Master f={useCurrentFrame()} />;
/** 结束卡合成（接在片尾后面，同一条时间线） */
export const CreditsEnd: React.FC = () => <Master f={useCurrentFrame() + CREDITS_FRAMES} />;
/** 片尾第 0 帧（给结尾引导：车尾擦过去以后露出来的就是这一帧，<Freeze> 不用包） */
export const CreditsFirst: React.FC = () => <Master f={0} />;
/** 审片用：片尾 + 结束卡连着 */
export const CreditsAll: React.FC<{from?: number}> = ({from = 0}) => <Master f={useCurrentFrame() + from} />;
