// 右半边：跟着左边那张小票走。单品、主线放作品画面（public/v3x/credits/clips/，低码率代理），制作组、线下、鸣谢放图（public/v3x/credits/images/，慢慢推近）。
//   用户 10-26：右边尽量不放文字，都放视频或图片；只有还没交片的单品暂时留一句话。
//   入场照检查点 5 统一做法：perspective 2000，从 rotateY 16°、rotateX -9°、translateZ -420 转到停稳（≤ 2°），弹簧过冲 < 8%，停稳后极轻的呼吸；
//   出场往右后方翻走。画面框下面一行：和小票同一个编号 + 作品名（让人对上左右）。
import React from 'react';
import {Easing, Freeze, Img, OffthreadVideo, Sequence, staticFile} from 'remotion';
import {FY} from '../../travel/kit';
import {BG} from './BgType';
import {Laid, Tm, fed} from './layout';
import {Panel as PanelT} from './roster';
import LEN from './clips.json';
import WALL from './wall.json';

const clamp = (x: number) => Math.min(1, Math.max(0, x));
const clipSrc = (id: string) => staticFile(`v3x/credits/clips/${id}.mp4`);
/** 每段代理多长（帧）：make_clips.sh 切完写进 clips.json */
const CLIP_FRAMES = (id: string) => (LEN as Record<string, number>)[id] ?? 600;
const CX = 1352, CY = 500;
const SHADOW = 'drop-shadow(-4px 8px 12px rgba(0,0,0,.30)) drop-shadow(-24px 48px 90px rgba(0,0,0,.34))';

/** 弹簧：0 → 1，过冲约 6% */
const spring1 = (t: number) => {
  if (t <= 0) return 0;
  if (t >= 1) return 1;
  return 1 - Math.exp(-6.2 * t) * Math.cos(5.2 * t) * (1 - t * .15);
};

const Clip: React.FC<{id: string; from: number; w: number; h: number}> = ({id, from, w, h}) => {
  const n = CLIP_FRAMES(id);
  return (
    <>
      <Sequence from={from} durationInFrames={n} layout="none"><OffthreadVideo src={clipSrc(id)} muted style={{width: w, height: h, objectFit: 'cover', display: 'block'}} /></Sequence>
      <Sequence from={from + n} layout="none"><Freeze frame={n - 1}><OffthreadVideo src={clipSrc(id)} muted style={{width: w, height: h, objectFit: 'cover', display: 'block'}} /></Freeze></Sequence>
    </>
  );
};

// ───────── 物料墙（设计组那张）─────────
// 用户 10-26：设计要展示宣发海报和物料、线下物料，用非常丰富的形式，做出「原来做了这么多」的感觉。
// 开场第一张（主视觉）占满画面框，然后镜头拉远、整面墙转到 -8°：九列瀑布流，中间一列不动，两边各列一上一下慢慢走；
// 其余的图按离中心的距离一圈圈翻出来（涟漪），越拉越远、越翻越多。
type WT = {src: string; w: number; h: number};
const WT_ = WALL as WT[];
const NC = 9, CW = 170, GAP = 12, MID = (NC - 1) / 2, COL_H = 3200;
const rnd = (seed: number) => () => ((seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296);
const WALL_TILES = (() => {
  const r = rnd(1027);
  const order = WT_.slice(1).map((_, i) => i + 1).sort(() => r() - .5);   // 打散，免得 Coser、海报扎堆
  let q = 0;
  const next = () => order[q++ % order.length];
  const th = (k: number) => CW * WT_[k].h / WT_[k].w;
  const tiles: {k: number; c: number; y: number; h: number}[] = [];
  for (let c = 0; c < NC; c++) {
    if (c === MID) {
      const hh = th(0);
      tiles.push({k: 0, c, y: -hh / 2, h: hh});
      for (let y = hh / 2 + GAP; y < COL_H / 2;) { const k = next(); tiles.push({k, c, y, h: th(k)}); y += th(k) + GAP; }
      for (let y = -hh / 2 - GAP; y > -COL_H / 2;) { const k = next(); y -= th(k); tiles.push({k, c, y, h: th(k)}); y -= GAP; }
    } else {
      for (let y = -COL_H / 2 + r() * 160; y < COL_H / 2;) { const k = next(); tiles.push({k, c, y, h: th(k)}); y += th(k) + GAP; }
    }
  }
  return tiles;
})();
const ease3 = (t: number) => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

const Wall: React.FC<{t: number; dur: number; w: number; h: number}> = ({t, dur, w, h}) => {
  const hh = CW * WT_[0].h / WT_[0].w;
  const S0 = Math.max(w / CW, h / hh) * 1.01, S1 = .76, S2 = .62;
  const k = ease3(clamp((t - 20) / 130));                       // 0.33 秒后开始拉远，2.2 秒拉完
  const s = k < 1 ? S0 * Math.pow(S1 / S0, k) : S1 * Math.pow(S2 / S1, clamp((t - 150) / Math.max(1, dur - 150)));
  const rot = -8 * k;
  const cos = Math.cos(rot * Math.PI / 180), sin = Math.sin(rot * Math.PI / 180);
  return (
    <div style={{position: 'absolute', inset: 0, background: '#1c2a1b'}}>
      <div style={{position: 'absolute', left: w / 2, top: h / 2, width: 0, height: 0, transform: `scale(${s}) rotate(${rot}deg)`}}>
        {WALL_TILES.map((tl, i) => {
          const dir = tl.c === MID ? 0 : (tl.c % 2 ? 1 : -1);
          const y = tl.y + dir * (34 + 5 * Math.abs(tl.c - MID)) * t / 60;
          const x = (tl.c - MID) * (CW + GAP);
          const sx = s * ((x) * cos - (y + tl.h / 2) * sin), sy = s * ((x) * sin + (y + tl.h / 2) * cos);
          if (Math.abs(sx) > w / 2 + s * CW || Math.abs(sy) > h / 2 + s * (tl.h / 2 + 20)) return null;   // 画面框外的不画
          const d = Math.hypot(x, y + tl.h / 2);
          const a = tl.k === 0 && tl.c === MID ? 1 : spring1((t - 6 - d / 12) / 18);
          if (a <= 0) return null;
          return (
            <div key={i} style={{position: 'absolute', left: 0, top: 0, width: CW, height: tl.h, padding: 3, boxSizing: 'border-box', borderRadius: 6,
              background: BG.cream, boxShadow: '0 3px 10px rgba(0,0,0,.38)', opacity: clamp(a * 1.4), transform: `translate(${x - CW / 2}px, ${y}px) scale(${.72 + .28 * a})`}}>   {/* 位置在 transform 里（亚像素，不一顿一顿） */}
              <Img src={staticFile(`v3x/credits/${WT_[tl.k].src}`)} style={{width: '100%', height: '100%', objectFit: 'cover', display: 'block', borderRadius: 4}} />
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const PanelView: React.FC<{f: number; l: Laid; tm: Tm; cam: {x: number; y: number}; tilt: number}> = ({f, l, tm, cam, tilt}) => {
  const p: PanelT = l.r.panel;
  // 上一张的画面在撕纸那一刻起 14 帧内翻走；这一张晚 2 帧进来，两张不在同一个位置叠着
  const enter0 = tm.start + 2, exit0 = tm.tear;
  if (f < enter0 || f > exit0 + 16) return null;
  const e = spring1((f - enter0) / 44);
  const x = Easing.bezier(.55, 0, .85, .4)(clamp((f - exit0) / 14));
  const breathe = .5 * Math.sin((f - enter0) / 52);
  const ry = 16 * (1 - e) - 2 + breathe * .6 - 34 * x, rx = -9 * (1 - e) + .3 * Math.sin((f - enter0) / 70), z = -420 * (1 - e) - 520 * x;
  const op = clamp((f - enter0) / 10) * (1 - clamp((f - exit0 - 2) / 12));
  const no = `NO.${String(l.i + 1).padStart(2, '0')}`;
  const tiltZ = -tilt * .35;          // 和打印机反着轻轻斜一点
  const wrap = (node: React.ReactNode) => (
    <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, perspective: 2000, perspectiveOrigin: `${CX}px ${CY}px`, transform: `translate(${cam.x * .85}px, ${cam.y * .85}px)`}}>
      <div style={{position: 'absolute', left: CX, top: CY, width: 0, height: 0, transformStyle: 'preserve-3d', opacity: op,
        transform: `translateX(${x * 160}px) translateZ(${z}px) rotateY(${ry}deg) rotateX(${rx}deg) rotateZ(${tiltZ}deg)`}}>{node}</div>
    </div>
  );
  if (p.kind === 'scatter') return null;   // 线下照片散落在整个背景上（Scatter.tsx），没有画面框
  if (p.kind === 'text') {
    // 一句话：两行大字，四拍内就位（一起进来，每行只差 4 帧）
    return wrap(
      <div style={{position: 'absolute', left: -330, top: -150, width: 760}}>
        {p.kicker && <div style={{...FY(700), fontSize: 30, color: BG.cream, opacity: .62, letterSpacing: 4, marginBottom: 26}}>{p.kicker}</div>}
        {p.lines.map((s, i) => {
          const k = spring1((f - enter0 - 4 - i * 4) / 40);
          return <div key={i} style={{...FY(700), fontSize: 92, lineHeight: 1.22, color: BG.cream, whiteSpace: 'nowrap', transform: `translateY(${(1 - k) * 40}px)`, opacity: clamp(k * 1.6)}}>{s}</div>;
        })}
        <div style={{width: 120 * clamp((f - enter0 - 14) / 24), height: 6, borderRadius: 3, background: BG.band, marginTop: 34}} />
      </div>,
    );
  }
  const aspect = p.aspect;
  const w = p.kind === 'wall' ? 900 : aspect > 2 ? 860 : aspect < 1.2 ? 640 * aspect : 780, h = w / aspect;   // 竖图（3:4）高 640；物料墙放大一点
  // 主线：小票上打到哪一城（那一城的署名从出纸口往上走 220 px），右边就换到哪一城
  // 几段画面（主线五城、多图）：有 block 的跟着小票打到哪一组换；没有 block 的在出纸这段时间里平均分
  let parts: {clip?: string; img?: string; from: number; label?: string}[] = [];
  let label = '';
  if (p.kind === 'clips') {
    const at = p.parts.map((pt, k) => {
      if (pt.block === undefined) return {...pt, from: Math.round(enter0 + (k * (tm.stop - enter0)) / p.parts.length)};
      const y = l.blockY[pt.block] + 220;
      let t = tm.start;
      while (t < tm.tear && fed(tm, t) < y) t++;
      return {...pt, from: t};
    });
    at[0].from = enter0;
    parts = at.map((a) => ({clip: a.clip, img: a.img, from: a.from, label: a.label}));
    const cur = [...at].reverse().find((a) => f >= a.from) ?? at[0];
    label = cur.label;
  } else if (p.kind === 'clip') parts = [{clip: p.clip, from: enter0}];
  return wrap(
    <div style={{position: 'absolute', left: -Math.min(w, 780) / 2, top: -h / 2 - 40}}>   {/* 物料墙比别的宽：左边和别的对齐（不压小票），往右多出来 */}
      <div style={{position: 'relative', width: w + 16, height: h + 16, borderRadius: 18, background: BG.cream, filter: SHADOW}}>
        <div style={{position: 'absolute', left: 8, top: 8, width: w, height: h, borderRadius: 12, overflow: 'hidden', background: '#000'}}>
          {p.kind === 'wall' && <Wall t={f - enter0} dur={exit0 - enter0} w={w} h={h} />}
          {p.kind === 'image' && <Img src={staticFile(`v3x/credits/images/${p.src}.jpg`)}
            style={{width: w, height: h, objectFit: 'cover', display: 'block', transform: `scale(${1.02 + .06 * clamp((f - enter0) / Math.max(1, exit0 - enter0))})`}} />}
          {parts.map((pt, i) => {
            const next = parts[i + 1]?.from ?? 1e9;
            if (f < pt.from - 1 || f >= next + 12) return null;
            const wipe = i === 0 ? 1 : Easing.bezier(.2, .8, .2, 1)(clamp((f - pt.from) / 16));   // 换城：斜着擦进来（和背景的斜带同一个角度）
            return (
              <div key={pt.clip ?? pt.img} style={{position: 'absolute', inset: 0, clipPath: `polygon(${-30 + wipe * 160}% 0, ${-60 + wipe * 160}% 100%, -60% 100%, -30% 0)`}}>
                {pt.img
                  ? <Img src={staticFile(`v3x/credits/images/${pt.img}.jpg`)} style={{width: w, height: h, objectFit: 'cover', display: 'block',
                      transform: `scale(${1.02 + .06 * clamp((f - pt.from) / Math.max(60, Math.min(next, exit0) - pt.from))})`}} />
                  : <Clip id={pt.clip!} from={pt.from} w={w} h={h} />}
              </div>
            );
          })}
        </div>
      </div>
      <div style={{display: 'flex', alignItems: 'center', gap: 18, marginTop: 30, paddingLeft: 6}}>
        <div style={{...FY(700), fontSize: 26, color: '#151a17', background: BG.cream, borderRadius: 8, padding: '7px 12px 6px', letterSpacing: 1}}>{no}</div>
        <div style={{...FY(700), fontSize: 44, color: BG.cream, whiteSpace: 'nowrap'}}>{p.title}</div>
        {label && <div style={{...FY(700), fontSize: 30, color: BG.cream, opacity: .62, marginLeft: 8, whiteSpace: 'nowrap'}}>{label}</div>}
      </div>
    </div>,
  );
};
