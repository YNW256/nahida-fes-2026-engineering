// 直播结束后的轮播（合成 afterlive，10-26 傍晚起）新加的几屏：③ 联动同人文活动、⑤ 正片已发布。
// 用户 10-26（主会话转述）：轮播分五块——网页会场引导、线下回顾、联动同人文社团「联动同人文活动」宣传、淘宝店（谨慎）、正片发布；
//   "你或者负责轮播的会话可以先主动做起来，按照之前线下轮播视频的模式，参考那种就可以了，需要做的精良一些"
// 10-26 晚素材到了（整理脚本 prep_dawen.py → src/dawen.json、public/img/dawen/）。用户："今年的主题名：「驿路行笺」"；给了编辑部流转表（21 篇，主会场顺序）和
//   "需要单独展示的三篇"（同人文作者B、同人文作者A、同人文作者C）；"网页活动的长度可以压缩，联动同人文社团的长度可以增加"
// ③ 七屏：历届（驿路七站，封面原比例）→ 第一届文集 → 历届作者 → 本届目录（竖排行笺）→ 三篇选读 → 联动那屏（Carousel 的 S4，AL 时换了文案）
// 七次活动 = 四届生日会 + 三届新春会（资料提醒：2026 生日会不能写成「第七届」）
// 和 Carousel 互相 import：模块顶层不能用 Carousel 里的常量（颜色只在组件里用），数字直接写。
import React from 'react';
import {AbsoluteFill, Img, Easing} from 'remotion';
import {G, G0, LIGHT, L2, CREAM, PAPER, BG, DARK, MID, MUTED, LINE, FY, Sticker, LatticeBg, spring, ramp, clamp01, lerp, E_SOFT, E_IN, E_WIPE, InkFilter, stampK, ripT, Rip, img, Spark} from './Carousel';
import parts from '../public/parts.json';
import {Clip, ClipSrc, CLIP_HS} from './Huashen';
import DW from './dawen.json';

const TAU = Math.PI * 2;
const AMBER = '#ffe57a';

// ---- 占位 ------------------------------------------------------------------------------------------------------
export const PhTag: React.FC<{text?: string; style?: React.CSSProperties}> = ({text = '占位', style}) => (
  <span style={{position: 'absolute', background: AMBER, color: DARK, fontSize: 20, lineHeight: 1, padding: '6px 12px 7px', borderRadius: 8, letterSpacing: '.06em', whiteSpace: 'nowrap', boxShadow: '0 2px 6px rgba(70,104,12,.22)', zIndex: 5, ...style}}>{text}</span>
);
// 白边相片卡（封面、文集、题图共用）
const Photo: React.FC<{src: string; w: number; h: number; b?: number; r?: number; style?: React.CSSProperties; imgStyle?: React.CSSProperties; children?: React.ReactNode}> = ({src, w, h, b = 12, r = 8, style, imgStyle, children}) => (
  <div style={{position: 'relative', width: w + 2 * b, height: h + 2 * b, background: PAPER, borderRadius: r, ...style}}>
    <div style={{position: 'absolute', left: b, top: b, width: w, height: h, borderRadius: Math.max(2, r - 4), overflow: 'hidden'}}>
      <Img src={img(src)} style={{width: w, height: h, display: 'block', ...imgStyle}} />
    </div>
    {children}
  </div>
);
const sheenBg = (u: number) => `linear-gradient(105deg, rgba(255,255,255,0) ${lerp(-30, 130, u) - 16}%, rgba(255,255,255,.5) ${lerp(-30, 130, u)}%, rgba(255,255,255,0) ${lerp(-30, 130, u) + 16}%)`;
// 本届邮戳（油墨不足）：圆环 + 「本届」
const NowStamp: React.FC<{x: number; y: number; t: number; a: number; id: string; r?: number}> = ({x, y, t, a, id, r = 72}) => {
  const pm = stampK(t, a), k = r / 72;
  return (
    <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', pointerEvents: 'none', zIndex: 20}}>
      <defs><InkFilter id={id} cut={2.1} seed={11} /></defs>
      <g filter={`url(#${id})`} opacity={0.95 * pm.o} transform={`translate(${x} ${y}) scale(${pm.s * k}) rotate(-14)`}>
        <circle r={72} fill={PAPER} fillOpacity={0.55} stroke={G0} strokeWidth={7} />
        <circle r={60} fill="none" stroke={G0} strokeWidth={2.5} />
        <text y={14} textAnchor="middle" style={{...FY, fontSize: 40, fill: G0, letterSpacing: '.04em'}}>本届</text>
        <text y={-28} textAnchor="middle" style={{...FY, fontSize: 15, fill: G0, letterSpacing: '.2em'}}>NOW</text>
        <text y={46} textAnchor="middle" style={{...FY, fontSize: 15, fill: G0, letterSpacing: '.2em'}}>2026</text>
      </g>
    </svg>
  );
};

// ==== ③-1 历届：驿路七站 ========================================================================================
// 饱和绿底；中间一张大封面（原比例，不裁），左右两张邻站的封面缩小压暗；下面一条驿路，小车厢一站站往前开，换站时封面整排平移（弹簧）；
// 封面下一行：年份·第几届什么会 / 主题（大）/ 作者和篇数；最后一站（本届「驿路行笺」）盖「本届」邮戳，涟漪传到这一行和站名
const EV = DW.events, NE = EV.length;
const RT = {x0: 250, x1: 1670, y: 876};
const stX = (i: number) => lerp(RT.x0, RT.x1, i / (NE - 1));
const BOX = {w: 1240, h: 360, cy: 452};          // 封面统一成 3.5:1（用户 10-26 晚："这个比例统一一下吧"）：当中那张 1240 宽，邻站缩一半、只在屏幕边露一截
const fitBox = (w: number, h: number) => {
  const s = Math.min(BOX.w / w, BOX.h / h);
  return {w: Math.round(w * s), h: Math.round(h * s)};
};
const MOVE0 = 4.4, DWELL = 3.0;          // 第一站停 4.4 秒，之后每 3 秒开往下一站；最后一站停到这屏结束（约 7 秒）
const moveAt = (i: number) => MOVE0 + (i - 1) * DWELL;
const arriveAt = (i: number) => (i === 0 ? 0.5 : moveAt(i) + 0.55);
export const DawenRoute: React.FC<{t: number; T: number}> = ({t, T}) => {
  let c = 0;
  for (let i = 1; i < NE; i++) c += spring(t, moveAt(i), 1.15, 0.8);
  const last = fitBox(EV[NE - 1].w, EV[NE - 1].h), tStamp = arriveAt(NE - 1) + 0.45;
  const SX = 960 + last.w / 2 + 12 - 40, SY = BOX.cy - last.h / 2 - 12 + 48;
  const ripS: Rip = {t: tStamp, x: SX, y: SY, v: 1500};
  const draw = ramp(t, 0.15, 1.1, E_SOFT), carX = lerp(RT.x0, RT.x1, clamp01(c / (NE - 1)));
  return (
    <AbsoluteFill style={{background: G, overflow: 'hidden'}}>
      <LatticeBg T={T} fill="#7cad03" gap={G} />
      <div style={{position: 'absolute', left: 260, top: 120, width: 1400, height: 760, background: 'radial-gradient(closest-side, rgba(226,240,170,.26), rgba(226,240,170,0))'}} />
      <div style={{position: 'absolute', left: 112, top: 64, fontSize: 22, letterSpacing: '.36em', color: CREAM, opacity: 0.75 * ramp(t, 0.2, 0.4)}}>DAWEN ARCHIVE·2023—2026</div>
      <Sticker text="妲文四年" size={96} t={t} a={0.15} variant="cream" style={{position: 'absolute', left: 100, top: 94}} />
      <div style={{position: 'absolute', left: 512, top: 142, fontSize: 30, color: CREAM, letterSpacing: '.06em', opacity: 0.85 * ramp(t, 0.6, 0.3), whiteSpace: 'nowrap'}}>四届生日会·三届新春会</div>
      {/* 封面：一整排，当前那张在正中 */}
      {EV.map((e, i) => {
        const rel = i - c, ar = Math.abs(rel), sg = Math.sign(rel);
        if (ar >= 2) return null;
        const dx = sg * (ar < 1 ? ar * 1000 : 1000 + (ar - 1) * 700), s = ar < 1 ? lerp(1, 0.5, ar) : lerp(0.5, 0.36, Math.min(1, ar - 1));
        const ent = spring(t, 0.25 + i * 0.07, 1.4, 0.72), entO = ramp(t, 0.25 + i * 0.07, 0.15) * (ar <= 1 ? 1 : clamp01(2 - ar));
        const box = fitBox(e.w, e.h), on = ar < 0.5, fl = on ? Math.sin(TAU * T / 5.2) * 4 : 0;
        const su = (t - arriveAt(i) - 0.35) / 0.85;
        return (
          <div key={i} style={{position: 'absolute', left: 960 + dx, top: BOX.cy, zIndex: 10 - Math.round(ar * 2), opacity: entO,
            transform: `translate(-50%, -50%) translateY(${(1 - ent) * 260 + fl}px) scale(${s}) ${i === NE - 1 ? '' : ripT(t, ripS, 960 + dx, BOX.cy)}`}}>
            <Photo src={e.img} w={box.w} h={box.h} style={{boxShadow: `0 ${18 - 8 * Math.min(1, ar)}px ${30 - 10 * Math.min(1, ar)}px rgba(30,60,4,.34)`}}>
              <div style={{position: 'absolute', inset: 0, borderRadius: 8, background: G0, opacity: 0.42 * Math.min(1, ar)}} />
              {su > 0 && su < 1 ? <div style={{position: 'absolute', inset: 12, borderRadius: 4, background: sheenBg(su)}} /> : null}
            </Photo>
          </div>
        );
      })}
      {/* 封面下一行：随换站上下错开淡入淡出 */}
      {EV.map((e, i) => {
        const d = i - c, o = clamp01(1 - Math.abs(d) * 2.4) * ramp(t, 0.7, 0.3);
        if (o <= 0) return null;
        return (
          <div key={i} style={{position: 'absolute', left: 0, width: 1920, top: 692, height: 76, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 26, opacity: o, transform: `translateY(${d * 50}px) ${ripT(t, ripS, 960, 730)}`, whiteSpace: 'nowrap'}}>
            <span style={{background: G0, color: CREAM, fontSize: 28, padding: '7px 22px 9px', borderRadius: 999, letterSpacing: '.04em'}}>{e.year}·{e.nth}{e.kind}</span>
            <span style={{fontSize: 66, color: CREAM, letterSpacing: '.06em', textShadow: `4px 5px 0 ${G0}`}}>{e.theme}</span>
            <span style={{fontSize: 30, color: 'rgba(247,252,232,.9)', letterSpacing: '.04em'}}>{e.authors} 位作者·{e.works} 篇</span>
          </div>
        );
      })}
      {/* 驿路：七站 + 小车厢 */}
      <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
        <line x1={RT.x0} y1={RT.y} x2={lerp(RT.x0, RT.x1, draw)} y2={RT.y} stroke="rgba(247,252,232,.35)" strokeWidth={8} strokeLinecap="round" />
        <line x1={RT.x0} y1={RT.y} x2={carX} y2={RT.y} stroke={CREAM} strokeWidth={8} strokeLinecap="round" opacity={ramp(t, 0.6, 0.3)} />
        {EV.map((e, i) => {
          const passed = i <= c + 0.01, on = Math.abs(i - c) < 0.5, x = stX(i), q = ripT(t, ripS, x, RT.y);
          return (
            <g key={i} opacity={ramp(t, 0.25 + i * 0.12, 0.25)}>
              <circle cx={x} cy={RT.y} r={on ? 15 : 11} fill={passed ? CREAM : G} stroke={CREAM} strokeWidth={4} />
              <foreignObject x={x - 120} y={RT.y + 24} width={240} height={70}>
                <div style={{display: 'flex', justifyContent: 'center', alignItems: 'baseline', gap: 8, color: CREAM, opacity: on ? 1 : 0.62, transform: q, whiteSpace: 'nowrap'}}>
                  <span style={{fontSize: on ? 28 : 24}}>{e.year}</span><span style={{fontSize: on ? 22 : 20}}>{e.kind}</span>
                </div>
              </foreignObject>
            </g>
          );
        })}
        <g transform={`translate(${carX} ${RT.y})`} opacity={ramp(t, 0.6, 0.3)}>
          <rect x={-20} y={-17} width={40} height={34} rx={11} fill={G0} stroke={CREAM} strokeWidth={4} />
          <rect x={-12} y={-10} width={24} height={10} rx={3} fill={CREAM} />
          <circle cx={-9} cy={8} r={2.6} fill={AMBER} /><circle cx={9} cy={8} r={2.6} fill={AMBER} />
        </g>
      </svg>
      <NowStamp x={SX} y={SY} t={t} a={tStamp} id="inkRoute" />
    </AbsoluteFill>
  );
};

// ==== ③-2 第一届文集 ============================================================================================
// 奶白菱格底；左边实物照片（白边、和纸胶带，落下来）；右边渲染图（从右边滑进来、之后轻轻转）；左上贴纸大字 + 一行是哪一届
// 用户 10-26 晚："实体文集左上角删掉「第一届」字样，下方删掉实物、渲染"
const BK = DW.book, BPW = 600, BRW = 640, BRH = Math.round((BRW * BK.renderSize[1]) / BK.renderSize[0]);
export const DawenBook: React.FC<{t: number; T: number}> = ({t, T}) => {
  const ph = spring(t, 0.3, 1.5, 0.7), phO = ramp(t, 0.3, 0.15), rd = spring(t, 0.6, 1.3, 0.72), rdO = ramp(t, 0.6, 0.2);
  const push = 1 + 0.025 * clamp01(t / 10), sway = Math.sin(TAU * T / 6) * 7, e0 = EV[0];
  return (
    <AbsoluteFill style={{background: BG, overflow: 'hidden'}}>
      <div style={{position: 'absolute', inset: 0, transform: `scale(${push})`, transformOrigin: '960px 520px'}}>
        <LatticeBg T={T} op={0.9} />
        <div style={{position: 'absolute', left: 112, top: 64, fontSize: 22, letterSpacing: '.36em', color: MUTED, opacity: ramp(t, 0.2, 0.4)}}>ANTHOLOGY·2023</div>
        <Sticker text="实体文集" size={92} t={t} a={0.15} style={{position: 'absolute', left: 100, top: 94}} />
        <div style={{position: 'absolute', left: 108, top: 214, fontSize: 30, color: MID, letterSpacing: '.04em', opacity: ramp(t, 0.7, 0.3), whiteSpace: 'nowrap'}}>{e0.year} 生日会「{e0.theme}」·{e0.authors} 位作者·{e0.works} 篇</div>
        <div style={{position: 'absolute', left: 250, top: 296, opacity: phO, transform: `translateY(${(1 - ph) * -80}px) scale(${1.1 - 0.1 * ph}) rotate(${-2.5 + (1 - ph) * -6}deg)`, filter: 'drop-shadow(0 16px 24px rgba(70,104,12,.24))'}}>
          <Photo src={BK.photo} w={BPW} h={BPW} b={14} r={6} />
          <div style={{position: 'absolute', left: 240, top: -18, width: 150, height: 36, transform: 'rotate(-4deg)', background: 'repeating-linear-gradient(-45deg, rgba(207,231,140,.95) 0 9px, rgba(226,240,170,.95) 9px 18px)', opacity: 0.9}} />
        </div>
        <div style={{position: 'absolute', left: 1020, top: 300, opacity: rdO, transform: `translateX(${(1 - rd) * 420}px) rotate(${2.5 + (1 - rd) * 10}deg)`}}>
          <div style={{transform: `perspective(1400px) rotateY(${sway}deg)`, filter: 'drop-shadow(0 18px 28px rgba(70,104,12,.26))'}}>
            <Photo src={BK.render} w={BRW} h={BRH} b={14} r={18} />
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ==== ③-3 历届作者 ==============================================================================================
// 饱和绿底；中间贴纸大字「历届作者」；上下各三排名字胶囊，一排往左一排往右慢慢走（每排两份首尾相接，走满一份就接上，循环无缝）；
// 彩蛋：写过好几次的作者是奶白实心胶囊、带「×N 届」小签；七次全到的那位是暖黄小签「×7 全勤」
// 胶囊宽按字数估（方圆体中文一字一格；英文大写 0.7、数字 0.6、小写 0.56 格），每个胶囊定宽，一份的总长就是精确的
function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let x = s;
    x = Math.imul(x ^ (x >>> 15), x | 1);
    x ^= x + Math.imul(x ^ (x >>> 7), x | 61);
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}
const NFS = 28, NGAP = 22;
const chW = (ch: string) => (/[A-Z]/.test(ch) ? 0.7 : /[0-9]/.test(ch) ? 0.6 : /[a-z]/.test(ch) ? 0.56 : /[\x20-\x7e]/.test(ch) ? 0.45 : 1);
const textW = (s: string, px: number) => Array.from(s).reduce((w, ch) => w + chW(ch) * px, 0) + 6;
const badgeW = (k: number) => (k >= 7 ? 112 : k >= 2 ? 84 : 0);
const pillW = (n: {n: string; k: number}) => Math.ceil(textW(n.n, NFS)) + 56 + (badgeW(n.k) ? badgeW(n.k) + 12 : 0);
const ROWS = (() => {
  const rows: {n: string; k: number}[][] = Array.from({length: 6}, () => []);
  DW.names.forEach((n, i) => rows[[0, 3, 1, 4, 2, 5][i % 6]].push(n));          // 按届数从多到少轮着发，每排的老作者差不多一样多
  return rows.map((r, ri) => {
    const R = rng(31 + ri * 17), a = r.map((n) => ({n, o: R()})).sort((x, y) => x.o - y.o).map((x) => x.n);
    return {pills: a, len: a.reduce((s, n) => s + pillW(n) + NGAP, 0)};
  });
})();
const NamePill: React.FC<{n: {n: string; k: number}}> = ({n}) => {
  const vet = n.k >= 2, all = n.k >= 7;
  return (
    <span style={{flex: 'none', width: pillW(n), height: 62, borderRadius: 999, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 12, boxSizing: 'border-box',
      border: `3px solid ${vet ? CREAM : 'rgba(247,252,232,.7)'}`, background: vet ? CREAM : 'rgba(79,130,5,.25)'}}>
      <span style={{fontSize: NFS, color: vet ? G0 : CREAM, whiteSpace: 'nowrap', letterSpacing: 0}}>{n.n}</span>
      {vet ? <span style={{flex: 'none', width: badgeW(n.k), boxSizing: 'border-box', textAlign: 'center', fontSize: 22, color: all ? DARK : CREAM, background: all ? AMBER : G0, borderRadius: 999, padding: '3px 0 5px', whiteSpace: 'nowrap'}}>×{n.k} {all ? '全勤' : '届'}</span> : null}
    </span>
  );
};
export const DawenNames: React.FC<{t: number; T: number}> = ({t, T}) => {
  const ys = [92, 182, 272, 694, 784, 874];
  return (
    <AbsoluteFill style={{background: G, overflow: 'hidden'}}>
      <LatticeBg T={T} fill="#7cad03" gap={G} />
      <div style={{position: 'absolute', left: 0, top: 380, width: 1920, height: 250, background: 'radial-gradient(closest-side, rgba(79,130,5,.5), rgba(79,130,5,0))'}} />
      {ROWS.map((row, r) => {
        const dir = r % 2 ? 1 : -1, v = 34 + (r % 3) * 9, a = 0.15 + (r < 3 ? 2 - r : r - 3) * 0.12, e = spring(t, a, 1.2, 0.75);
        const off = (((t * v) % row.len) + row.len) % row.len, x0 = dir < 0 ? -off : off - row.len;
        return (
          <div key={r} style={{position: 'absolute', left: 0, top: ys[r], height: 62, display: 'flex', gap: NGAP, transform: `translateX(${x0 + (1 - e) * dir * -500}px)`, opacity: ramp(t, a, 0.25)}}>
            {[0, 1].flatMap((rep) => row.pills.map((p, i) => <NamePill key={rep + '_' + i} n={p} />))}
          </div>
        );
      })}
      <div style={{position: 'absolute', left: 0, width: 1920, top: 382, display: 'flex', justifyContent: 'center', fontSize: 22, letterSpacing: '.36em', color: CREAM, opacity: 0.8 * ramp(t, 0.5, 0.4)}}>AUTHORS · 2023—2026</div>
      <Sticker text="历届作者" size={132} t={t} a={0.35} variant="cream" gap={0.02} style={{position: 'absolute', left: 0, width: 1920, top: 420, justifyContent: 'center'}} />
      <div style={{position: 'absolute', left: 0, width: 1920, top: 592, display: 'flex', justifyContent: 'center', opacity: ramp(t, 0.9, 0.3), fontSize: 34, color: CREAM, letterSpacing: '.08em', whiteSpace: 'nowrap'}}>
        七次活动·{DW.total.authors} 位作者·{DW.total.works} 篇作品
      </div>
    </AbsoluteFill>
  );
};

// ==== ③-4 本届目录：驿路行笺 ======================================================================================
// 奶白菱格底；一整张竖排信笺（行笺）：右边是竖排贴纸大字「驿路行笺」和一行小字；左边 21 列，一列一篇，从右往左一列列写出来（篇名在上、作者在下）；
// 写完盖联动同人文活动 10.27 邮戳（涟漪）；接着三篇选读那三列依次铺上浅绿底，列头亮出 01 02 03（下面三屏按这个顺序）
const TOC = DW.toc, NT = TOC.length;
const PP = {x: 80, y: 52, w: 1760, h: 904};          // 信笺纸
const CX1 = 1478, CX0 = 178, CPT = (CX1 - CX0) / (NT - 1), CY0 = 142, CY1 = 900;          // 列中心 x（第 1 篇最右）、列的上下沿
const colX = (i: number) => CX1 - i * CPT;
const T_COL = 0.9, COL_STEP = 0.11;
export const DawenToc: React.FC<{t: number; T: number}> = ({t, T}) => {
  const pp = spring(t, -0.15, 1.2, 0.78), tStamp = T_COL + NT * COL_STEP + 0.75;
  const ripS: Rip = {t: tStamp, x: 1690, y: 806, v: 1300};
  const picks = DW.picks.map((p) => p.toc), tPick = tStamp + 1.0;
  return (
    <AbsoluteFill style={{background: BG, overflow: 'hidden'}}>
      <LatticeBg T={T} op={0.9} />
      <div style={{position: 'absolute', left: PP.x, top: PP.y, width: PP.w, height: PP.h, transform: `translateY(${(1 - pp) * 120}px) rotate(${-0.5 + (1 - pp) * 2}deg) scale(${1 + 0.015 * clamp01(t / 16)})`, transformOrigin: '50% 60%', opacity: ramp(t, -0.15, 0.2)}}>
        <div style={{position: 'absolute', inset: 0, background: PAPER, borderRadius: 10, boxShadow: '0 16px 32px rgba(70,104,12,.2)'}} />
        <div style={{position: 'absolute', inset: 24, borderRadius: 4, border: `3px solid ${LIGHT}`}} />
        <div style={{position: 'absolute', inset: 32, borderRadius: 2, border: `1.5px solid ${LIGHT}`}} />
        {/* 选读三列：铺浅绿底，列头一个编号圆 */}
        {picks.map((ci, k) => {
          const a = tPick + k * 0.45, s = ramp(t, a, 0.5, E_SOFT), b = spring(t, a + 0.15, 2.0, 0.55);
          return (
            <React.Fragment key={k}>
              <div style={{position: 'absolute', left: colX(ci) - CPT / 2 + 4 - PP.x, top: CY0 - 30 - PP.y, width: CPT - 8, height: CY1 - CY0 + 42, background: L2, borderRadius: 8, transformOrigin: '50% 0', transform: `scaleY(${s})`}} />
              <span style={{position: 'absolute', left: colX(ci) - 19 - PP.x, top: CY0 - 49 - PP.y, width: 38, height: 38, borderRadius: 99, background: G, color: CREAM, fontSize: 19, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${b})`, opacity: ramp(t, a + 0.15, 0.1)}}>{String(k + 1).padStart(2, '0')}</span>
            </React.Fragment>
          );
        })}
        {/* 列线 */}
        {Array.from({length: NT + 1}, (_, i) => (
          <div key={i} style={{position: 'absolute', left: CX1 + CPT / 2 - i * CPT - PP.x, top: CY0 - 30 - PP.y, height: (CY1 - CY0 + 42) * ramp(t, 0.2 + i * 0.03, 0.5, E_SOFT), borderLeft: `2px solid ${L2}`}} />
        ))}
        {/* 21 列：篇名（上）、作者（下），竖排 */}
        {TOC.map((it, i) => {
          const a = T_COL + i * COL_STEP, k = E_SOFT(clamp01((t - a) / 0.55)), k2 = E_SOFT(clamp01((t - a - 0.25) / 0.4));
          const x = colX(i), q = ripT(t, ripS, x, 500);
          const vt: React.CSSProperties = {position: 'absolute', writingMode: 'vertical-rl', whiteSpace: 'nowrap', lineHeight: 1};
          return (
            <React.Fragment key={i}>
              <div style={{...vt, left: x - 15 - PP.x, top: CY0 - PP.y, fontSize: 30, color: DARK, letterSpacing: '.04em', transform: q, WebkitMaskImage: `linear-gradient(180deg, #000 ${k * 120 - 20}%, transparent ${k * 120}%)`}}>{it.t}</div>
              <div style={{...vt, left: x - 11 - PP.x, bottom: PP.y + PP.h - CY1, fontSize: 22, color: MID, letterSpacing: '.04em', transform: q, opacity: k2}}>{it.a}</div>
            </React.Fragment>
          );
        })}
        {/* 右边抬头：竖排贴纸大字 + 一行小字 */}
        <Sticker text="驿路行笺" size={118} t={t} a={0.3} step={0.08} gap={0} style={{position: 'absolute', left: 1660 - PP.x, top: 96 - PP.y, flexDirection: 'column', transform: ripT(t, ripS, 1720, 400)}} />
        <div style={{position: 'absolute', left: 1580 - PP.x, top: 112 - PP.y, writingMode: 'vertical-rl', fontSize: 30, color: MID, letterSpacing: '.12em', whiteSpace: 'nowrap', opacity: ramp(t, 0.8, 0.4), transform: ripT(t, ripS, 1600, 300)}}>
          第四届联动同人文活动·本届<span style={{textCombineUpright: 'all'}}>{NT}</span>篇
        </div>
      </div>
      {/* 邮戳：联动同人文活动 10.27（油墨不足），压在抬头下面 */}
      <svg width={1920} height={1080} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', pointerEvents: 'none'}}>
        <defs><InkFilter id="inkToc" cut={2.05} seed={8} /></defs>
        <g filter="url(#inkToc)" opacity={0.92 * stampK(t, tStamp).o} transform={`translate(1690 806) scale(${0.78 * stampK(t, tStamp).s}) rotate(-12)`} dangerouslySetInnerHTML={{__html: parts.pm_dw}} />
      </svg>
    </AbsoluteFill>
  );
};

// ==== ③-5 本届选读（三篇，各一屏 32 秒，分两页）=====================================================================
// 用户 10-26 晚："需要占比大一些的是本届选读部分，可以仔细展示一下摘录、开头预览、作者的话等等"（并发了主专栏这三篇的截图：题图、图注、作者、作者的话）
// 第一页（0–12.6 秒）：左边题图（白边相片，原比例，慢慢推近）；右上「本届选读 01/03」、篇名、作者；右下压一张横线稿纸写题图旁边那段（主专栏的图注 / 摘录），压住题图一角
// 翻页：整张往左平移一屏（镜头往右走），题图不走，缩小落到第二页左上角（同一张照片接过去）
// 第二页：左边题图下面一张「作者的话」卡；右边一张稿纸「开头」，正文开头几段一段段浮上来，下沿渐隐，最下面一行全文在哪看
// 写法：ink 软边从左往右扫出来；poem 一行行浮上来；同人文作者A 的作者的话像在编辑器里打字，打完光标回去选中最后一句、删掉重打（正文结尾的反转）
// 顺序 同人文作者A → 同人文作者B → 同人文作者C（用户 10-26 晚："同人文作者A的顺序排到第一个"）
// 底色：同人文作者A 那张偏灰，放奶白上；同人文作者B那张题图很亮，放饱和绿上；同人文作者C那张放奶白上（三屏白绿白交替）
type PickT = (typeof DW.picks)[number];
const PICK_BG = [false, true, false];          // true = 饱和绿底
const TITLE_SMALL0 = [false, false, true];          // 篇名第一行是「(生日文)——」这种前缀的，第一行小一号
const PICK_FOCUS = ['50% 38%', '42% 34%', '46% 38%'];          // 推近的中心（脸）
const NFONT = [54, 58, 42], NLP = [84, 90, 66], NPAD = 52;          // 第一页稿纸：字号、行距、上下留白
const PAN_T = 10.6, PAN_D = 1.7, P2 = PAN_T + PAN_D;          // 翻到第二页（每篇 40 秒，第二页约 28 秒）
const CAMP = Easing.bezier(0.65, 0, 0.35, 1);
const pickLayout = (p: PickT, k: number) => {
  const ar = p.size[0] / p.size[1], wide = ar > 1.3;
  const iw = wide ? 1080 : 760, ih = Math.round(iw / ar);
  const nh = Math.round(2 * NPAD + NFONT[k] * 1.2 + (p.quote.length - 1) * NLP[k]), ny = 958 - nh;
  const th = 48 + 26 + p.title.reduce((s, _, i) => s + (i === 0 && TITLE_SMALL0[k] ? 48 : 70) + (i ? 4 : 0), 0) + 24 + 48;          // 编号胶囊 + 篇名 + 作者
  const ty = Math.max(90, Math.round((ny - th) / 2 + 10));
  // 第二页：题图缩到左栏（宽 700 的栏里；方图用户说要大一点，给 480），作者的话卡压住题图下沿 40；这一组在 130–960 里上下居中
  const fsW = p.words.length > 2 ? 34 : 40, lpW = Math.round(fsW * 1.55), wh = Math.round(36 + 46 + 22 + (p.words.length - 1) * lpW + fsW * 1.2 + 20 + 40 + 34);
  const ov = wide ? 40 : 10;          // 作者的话卡压住题图下沿多少（方图左下角有作者签名，少压一点）
  const iw2 = wide ? 572 : 480, ih2 = Math.round(iw2 / ar), ix2 = 90 + (700 - iw2 - 28) / 2, iy2 = Math.max(130, Math.round(130 + (830 - (ih2 + 28 + wh - ov)) / 2));
  return {ar, ix: wide ? 84 : 112, iy: 70, iw, ih, tx: wide ? 1250 : 1000, ty, nx: wide ? 860 : 924, nw: wide ? 960 : 900, nh, ny, ix2, iy2, iw2, ih2, wy: iy2 + ih2 + 28 - ov, fsW, lpW, wh};
};
const Caret: React.FC<{h: number; on: boolean}> = ({h, on}) => <span style={{display: 'inline-block', width: 4, height: h, margin: '0 2px', verticalAlign: 'middle', background: G, borderRadius: 2, opacity: on ? 1 : 0}} />;
// 编辑器写法：从 ty0 起逐字打出全部几行；停一会儿（tSel），光标从最后一句末尾往回选中整句（浅绿选区），删掉，重打一句
const EditLines: React.FC<{lines: string[]; ed: {line: number; to: string}; t: number; ty0: number; tSel: number; fs: number; lp: number; x: number; y0: number}> = ({lines: ls, ed, t, ty0, tSel, fs, lp, x, y0}) => {
  const CPS = 13, lines = ls.map((l) => Array.from(l)), tot = lines.reduce((s, l) => s + l.length, 0), tDone = ty0 + tot / CPS;
  const tDel = tSel + 0.75, tRe = tDel + 0.3, CPS2 = 9, re = Array.from(ed.to), n = Math.max(0, Math.floor((t - ty0) * CPS));
  const blink = (a: number) => Math.floor((t - a) * 2) % 2 === 0;
  return (
    <>
      {lines.map((l, i) => {
        const before = lines.slice(0, i).reduce((s, q) => s + q.length, 0), m = Math.max(0, Math.min(l.length, n - before));
        const typing = t >= ty0 && t < tDone && n >= before && n < before + l.length + (i === lines.length - 1 ? 1 : 0);
        let body: React.ReactNode = <>{l.slice(0, m).join('')}{typing ? <Caret h={fs * 1.05} on /> : null}</>;
        if (i === ed.line && t >= tDone) {
          if (t < tSel) body = <>{l.join('')}<Caret h={fs * 1.05} on={blink(tDone)} /></>;
          else if (t < tDel) {
            const sel = Math.round(ramp(t, tSel, 0.5, E_SOFT) * l.length);
            body = <><span>{l.slice(0, l.length - sel).join('')}</span><Caret h={fs * 1.05} on /><span style={{background: LIGHT, borderRadius: 4}}>{l.slice(l.length - sel).join('')}</span></>;
          } else {
            const m2 = Math.max(0, Math.min(re.length, Math.floor((t - tRe) * CPS2) + 1)), doneRe = t > tRe + re.length / CPS2;
            body = <>{t >= tRe ? re.slice(0, m2).join('') : ''}<Caret h={fs * 1.05} on={!doneRe || blink(tRe)} /></>;
          }
        }
        return <div key={i} style={{position: 'absolute', left: x, top: y0 + i * lp, height: fs * 1.2, display: 'flex', alignItems: 'center', fontSize: fs, color: DARK, whiteSpace: 'nowrap', letterSpacing: '.02em'}}>{body}</div>;
      })}
    </>
  );
};
// 一行行写出来：ink 软边扫 / poem 浮上来（poem 最后一行晚一点、绿色、大一号）
const InkLines: React.FC<{lines: string[]; mode: string; t: number; a0: number; fs: number; lp: number; x: number; y0: number}> = ({lines, mode, t, a0, fs, lp, x, y0}) => (
  <>
    {lines.map((ln, i) => {
      const poem = mode === 'poem', last = poem && i === lines.length - 1, a = a0 + i * (poem ? 0.85 : 1.0) + (last ? 0.35 : 0);
      const kk = E_SOFT(clamp01((t - a) / (poem ? 0.7 : 1.1)));
      const st: React.CSSProperties = poem ? {opacity: kk, transform: `translateY(${(1 - kk) * 16}px)`} : {WebkitMaskImage: `linear-gradient(90deg, #000 ${kk * 120 - 20}%, transparent ${kk * 120}%)`};
      return <div key={i} style={{position: 'absolute', left: x, top: y0 + i * lp, height: fs * 1.2, display: 'flex', alignItems: 'center', fontSize: last ? fs + 4 : fs, color: last ? G : DARK, whiteSpace: 'pre', letterSpacing: '.03em', ...st}}>{ln}</div>;
    })}
  </>
);
// 第一页右下的横线稿纸
const QuoteNote: React.FC<{p: PickT; k: number; t: number; L: ReturnType<typeof pickLayout>}> = ({p, k, t, L}) => {
  const fs = NFONT[k], lp = NLP[k];
  return (
    <div style={{position: 'absolute', inset: 0, background: PAPER, borderRadius: 10, overflow: 'hidden', boxShadow: '0 16px 30px rgba(40,70,5,.26)'}}>
      {p.quote.map((_, i) => <div key={i} style={{position: 'absolute', left: 50, right: 50, top: NPAD + i * lp + fs * 1.2 + (lp - fs * 1.2) * 0.45, borderTop: `2.5px solid ${L2}`}} />)}
      <div style={{position: 'absolute', left: 80, top: 0, bottom: 0, borderLeft: `3px solid ${LIGHT}`}} />
      <div style={{position: 'absolute', left: L.nw - 150, top: -10, fontSize: 200, lineHeight: 1, color: L2, ...FY}}>”</div>
      <InkLines lines={p.quote} mode={p.mode} t={t} a0={1.5} fs={fs} lp={lp} x={110} y0={NPAD} />
    </div>
  );
};
// 第二页「开头」：按读小说的速度往上滚（用户 10-26 晚："可以按照大家看小说的速度滚动一下文章啦……像是Apple Music那种滚动模式"；又说"不要真的做歌词这种高亮"）
//   只学 Apple Music 歌词的滚法，不做高亮：所有字一样亮；读完一行就往上滚一行（每行用时 = 字数 ÷ 每秒 15 字，一句读完多停 0.33 秒；
//   用户又说"滚动速度增加1.5x"），每次滚动是一个弹簧，下面的行依次晚 0.04 秒起步，滚起来像一道波
//   "末尾停住就行，不用继续向上（最后一行留够阅读时间就行，这样一来你可以多展示一些文字量）"：正文从原文多取几段，只放这一屏读得完的句子；
//   剩下的字都露在框里以后就不再往上滚（最后一行停在框里看得清的位置），接着读完
//   断行自己算（方圆体中文一字一格）：行首不放标点、行尾不放开引号；一句一块，同一段里句距小、换段句距大
const LY = {fs: 38, lh: 60, w: 850, gapS: 16, gapP: 44, anchor: 150, cps: 15, base: 0.33, vis: 506};          // vis：框里看得清的下沿（框高 616，下面 120 渐隐）
const NO_HEAD = '，。、；：？！?!”」』）》…', NO_TAIL = '“「『（《';
const advW = (ch: string) => chW(ch) * LY.fs + 0.02 * LY.fs;
function wrapLine(text: string) {
  const out: string[] = [];
  let cur: string[] = [], w = 0;
  for (const ch of Array.from(text)) {
    if (w + advW(ch) > LY.w && cur.length && !NO_HEAD.includes(ch)) {
      const carry: string[] = [];
      while (cur.length && NO_TAIL.includes(cur[cur.length - 1])) carry.unshift(cur.pop()!);
      out.push(cur.join(''));
      cur = carry;
      w = carry.reduce((a, c) => a + advW(c), 0);
    }
    cur.push(ch);
    w += advW(ch);
  }
  if (cur.length) out.push(cur.join(''));
  return out;
}
type LyLine = {text: string; y: number; t: number};
function lyLines(paras: string[], t0: number, tEnd: number) {
  const sents: {lines: string[]; para: number}[] = [];
  paras.forEach((para, pi) => {
    const cs = Array.from(para.trim());
    let cur = '';
    cs.forEach((ch, i) => {
      cur += ch;
      const end = ('。！？!?；'.includes(ch) && !'”」』'.includes(cs[i + 1] ?? '')) || ('”」』'.includes(ch) && '。！？!?'.includes(cs[i - 1] ?? ''));
      if (end || i === cs.length - 1) {
        sents.push({lines: wrapLine(cur), para: pi});
        cur = '';
      }
    });
  });
  const out: LyLine[] = [];
  let y = 0, t = t0;
  for (let si = 0; si < sents.length; si++) {
    const s = sents[si], need = s.lines.reduce((a, ln) => a + Array.from(ln).length / LY.cps, 0) + LY.base;
    if (si && t + need > tEnd) break;          // 这一句在这一屏读不完：到上一句为止
    if (si) y += s.para !== sents[si - 1].para ? LY.gapP : LY.gapS;
    s.lines.forEach((ln, j) => {
      out.push({text: ln, y, t});
      y += LY.lh;
      t += Array.from(ln).length / LY.cps + (j === s.lines.length - 1 ? LY.base : 0);
    });
  }
  return {lines: out, maxS: Math.max(0, LY.anchor + y - LY.vis)};
}
const Lyrics: React.FC<{paras: string[]; t: number; t0: number; tEnd: number}> = ({paras, t, t0, tEnd}) => {
  const {lines: ls, maxS} = lyLines(paras, t0, tEnd);
  const yy = (k: number) => Math.min(ls[k].y, maxS);          // 滚到剩下的字都露出来就停
  return (
    <>
      {ls.map((l, i) => {
        // 这一行的滚动量：每读完一行一个弹簧（滚一行的高度，换句、换段时多滚句距）；这一行比刚读完那行每低一行就晚 0.04 秒
        let sc = 0;
        for (let k = 1; k < ls.length; k++) sc += (yy(k) - yy(k - 1)) * spring(t, ls[k].t + Math.min(0.3, Math.max(0, (i - k + 1) * 0.04)), 0.95, 0.82);
        return <div key={i} style={{position: 'absolute', left: 0, top: LY.anchor + l.y, transform: `translateY(${-sc}px)`, height: LY.lh, display: 'flex', alignItems: 'center', fontSize: LY.fs, color: DARK, letterSpacing: '.02em', whiteSpace: 'nowrap'}}>{l.text}</div>;
      })}
    </>
  );
};
const chipSt = (bg: string): React.CSSProperties => ({display: 'inline-flex', alignItems: 'center', gap: 12, background: bg, color: CREAM, fontSize: 26, padding: '7px 22px 9px', borderRadius: 999, letterSpacing: '.08em', whiteSpace: 'nowrap'});
const DawenPick: React.FC<{t: number; T: number; k: number}> = ({t, T, k}) => {
  const p = DW.picks[k] as PickT & {edit?: {line: number; to: string}}, L = pickLayout(p, k), green = PICK_BG[k];
  const im = spring(t, 0.1, 1.3, 0.72), imO = ramp(t, 0.1, 0.15), nt = spring(t, 0.6, 1.3, 0.74), ntO = ramp(t, 0.6, 0.15);
  const kb = 1 + 0.06 * E_SOFT(clamp01(t / 32)), fg = green ? CREAM : DARK;
  const pu = CAMP(clamp01((t - PAN_T) / PAN_D)), dip = Math.sin(Math.PI * pu), pan = -1920 * pu;          // 翻页：整张往左一屏，中间稍微退远一点
  const page = (dx: number, z = 3): React.CSSProperties => ({position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, zIndex: z, transform: `translateX(${pan + dx}px) scale(${1 - 0.04 * dip})`, transformOrigin: `${960 - pan - dx}px 520px`});
  // 题图：第一页的位置大小 → 第二页左上角（跟着翻页一起走，不跟着整张平移）
  const ix = lerp(L.ix, L.ix2, pu), iy = lerp(L.iy, L.iy2, pu), iw = lerp(L.iw, L.iw2, pu), ih = iw / L.ar, ir = lerp(-1.2, -2.2, pu), ib = lerp(14, 10, pu);
  const {fsW, lpW, wh} = L;
  const wa = P2 + 0.3, oa = P2 + 0.5, tO = p.edit ? wa + 8.0 : wa + 2.6;          // 开头从作者的话写完以后开始跟读（同人文作者A 要等删改那下做完）
  return (
    <AbsoluteFill style={{background: green ? G : BG, overflow: 'hidden'}}>
      {green ? <LatticeBg T={T} fill="#7cad03" gap={G} /> : <LatticeBg T={T} op={0.9} />}
      {/* ---- 第一页（篇名一层在题图下面，稿纸一层压在题图上面）---- */}
      <div style={page(0, 1)}>
        <div style={{position: 'absolute', left: L.tx, top: L.ty}}>
          <div style={{...chipSt(green ? G0 : G), opacity: ramp(t, 0.3, 0.2), transform: `scale(${0.7 + 0.3 * spring(t, 0.3, 2.0, 0.6)})`, transformOrigin: '0 50%'}}>
            本届选读<span style={{opacity: 0.7, letterSpacing: '.04em'}}>{String(k + 1).padStart(2, '0')} / {String(DW.picks.length).padStart(2, '0')}</span>
          </div>
          {p.title.map((ln, i) => {
            const s = ramp(t, 0.45 + i * 0.12, 0.5);
            return <div key={i} style={{marginTop: i ? 4 : 26, fontSize: i === 0 && TITLE_SMALL0[k] ? 40 : 58, lineHeight: 1.2, color: fg, letterSpacing: '.04em', whiteSpace: 'nowrap', opacity: s, transform: `translateY(${(1 - s) * 24}px)`, textShadow: green ? `3px 4px 0 ${G0}` : undefined}}>{ln}</div>;
          })}
          <div style={{marginTop: 24, display: 'flex', alignItems: 'center', gap: 14, opacity: ramp(t, 0.8, 0.3)}}>
            <span style={{fontSize: 24, color: green ? G0 : MID, background: green ? CREAM : L2, borderRadius: 8, padding: '3px 12px 5px'}}>作者</span>
            <span style={{fontSize: 36, color: fg, letterSpacing: '.02em'}}>{p.by}</span>
          </div>
        </div>
      </div>
      <div style={page(0)}>
        <div style={{position: 'absolute', left: L.nx, top: L.ny, width: L.nw, height: L.nh, zIndex: 3, opacity: ntO, transform: `translateX(${(1 - nt) * 180}px) rotate(${1.2 + (1 - nt) * 6}deg)`, transformOrigin: '30% 50%'}}>
          <QuoteNote p={p} k={k} t={t} L={L} />
        </div>
      </div>
      {/* ---- 第二页 ---- */}
      {pu > 0 ? (
        <div style={page(1920, 1)}>
          <div style={{...chipSt(green ? G0 : G), position: 'absolute', left: 90, top: 58}}>
            本届选读<span style={{opacity: 0.7, letterSpacing: '.04em'}}>{String(k + 1).padStart(2, '0')} / {String(DW.picks.length).padStart(2, '0')}</span>
          </div>
          {/* 开头 */}
          <div style={{position: 'absolute', left: 860, top: 110, width: 970, height: 830, background: PAPER, borderRadius: 12, overflow: 'hidden', boxShadow: '0 16px 32px rgba(40,70,5,.24)', transform: 'rotate(-0.6deg)'}}>
            <div style={{position: 'absolute', left: 60, top: 44, display: 'flex', alignItems: 'center', gap: 18, whiteSpace: 'nowrap'}}>
              <span style={{...chipSt(G), fontSize: 24, padding: '6px 20px 8px'}}>开头</span>
              <span style={{fontSize: 28, color: MUTED, letterSpacing: '.03em'}}>{p.title.join('')}</span>
            </div>
            <div style={{position: 'absolute', left: 60, right: 60, top: 118, bottom: 96, overflow: 'hidden', opacity: ramp(t, oa, 0.5), WebkitMaskImage: 'linear-gradient(180deg, transparent 0, #000 96px, #000 calc(100% - 120px), transparent 100%)'}}>
              <Lyrics paras={p.open} t={t} t0={tO} tEnd={38.6} />
            </div>
            <div style={{position: 'absolute', left: 60, right: 60, bottom: 36, display: 'flex', alignItems: 'center', gap: 12, fontSize: 26, color: MUTED, letterSpacing: '.04em', borderTop: `2.5px dashed ${LINE}`, paddingTop: 18, opacity: ramp(t, oa + 1.6, 0.4)}}>
              全文在「联动同人文社团」主专栏
            </div>
          </div>
        </div>
      ) : null}
      {pu > 0 ? (
        <div style={page(1920)}>
          {/* 作者的话 */}
          <div style={{position: 'absolute', left: 90, top: L.wy, width: 700, height: wh, zIndex: 3, background: PAPER, borderRadius: 14, boxShadow: '0 14px 28px rgba(40,70,5,.24)', transform: 'rotate(1deg)'}}>
            <span style={{...chipSt(G), position: 'absolute', left: 36, top: 36, fontSize: 24, padding: '6px 20px 8px'}}>作者的话</span>
            {p.edit ? <EditLines lines={p.words} ed={p.edit} t={t} ty0={wa + 0.2} tSel={wa + 5.6} fs={fsW} lp={lpW} x={40} y0={36 + 46 + 22} />
              : <InkLines lines={p.words} mode="ink" t={t} a0={wa} fs={fsW} lp={lpW} x={40} y0={36 + 46 + 22} />}
            <div style={{position: 'absolute', right: 40, bottom: 34, fontSize: 30, color: MID, letterSpacing: '.04em', opacity: ramp(t, wa + 0.8, 0.4)}}>—— {p.by}</div>
          </div>
        </div>
      ) : null}
      {/* 题图（两页共用一张） */}
      <div style={{position: 'absolute', left: ix, top: iy, zIndex: 2, opacity: imO, transform: `translateY(${(1 - im) * -70}px) rotate(${ir + (1 - im) * -5}deg) scale(${(1.06 - 0.06 * im) * (1 - 0.04 * dip)})`, transformOrigin: '50% 30%', filter: `drop-shadow(0 18px 28px rgba(${green ? '30,60,4,.36' : '70,104,12,.24'}))`}}>
        <Photo src={p.img} w={iw} h={ih} b={ib} r={8} imgStyle={{transform: `scale(${kb})`, transformOrigin: PICK_FOCUS[k]}} />
      </div>
    </AbsoluteFill>
  );
};
export const DawenPick0: React.FC<{t: number; T: number}> = (q) => <DawenPick {...q} k={0} />;
export const DawenPick1: React.FC<{t: number; T: number}> = (q) => <DawenPick {...q} k={1} />;
export const DawenPick2: React.FC<{t: number; T: number}> = (q) => <DawenPick {...q} k={2} />;

// ==== ⑤ 正片已发布 ==============================================================================================
// 饱和绿底；左边白边大照片里放正片片段（七段各 8.6 秒，从开场曲一路坐到大合唱），下沿写这一站和节目名；
// 右栏：贴纸大字「正片已发布」、活动名、竖着的一条线路（七站，坐过的站点亮，小车厢跟着滑），最下面入口胶囊
// 片段文件 public/video/film_hl.mp4：从正片保守版里按 STOPS 的时间码截出来接成一条（60 帧、1080p、不带声音），截法在 make_film_hl.sh
export const FILM_SEG = 8.6;
export const STOPS = [
  {name: '开场', sub: '开场曲《夙愿》'},
  {name: '北京', sub: '主线·北京'},
  {name: '重庆', sub: '主线·重庆'},
  {name: '上海', sub: '主线·上海'},
  {name: '成都', sub: '主线·成都'},
  {name: '黄山', sub: '主线·黄山'},
  {name: '终点', sub: '大合唱《旅叶知微》'},
];
const CLIP_FILM: ClipSrc = {src: 'video/film_hl.mp4', skip: 0, last: Math.round(7 * 8.6 * 60) - 1};
const V0 = 0.65;          // 片段从局部 0.65 秒起放（卡片先落定）；7 × 8.6 = 60.2 秒，出去的转场擦完时正好放完
const FW = 1184, FH = 666, FB = 14, FCAP = 96, FX = 84, RC = 1366, FY0 = (1004 - (FB + FH + FCAP)) / 2;
export const FilmOut: React.FC<{t: number; T: number}> = ({t, T}) => {
  const vt = t - V0, i = Math.max(0, Math.min(STOPS.length - 1, Math.floor(vt / FILM_SEG))), c0 = i * FILM_SEG, ct = vt - c0;
  const card = spring(t, -0.2, 1.3, 0.75);
  const inK = clamp01(ct / 0.32), outK = i < STOPS.length - 1 ? clamp01((ct - (FILM_SEG - 0.18)) / 0.18) : 0;
  const cy = (1 - E_IN(inK)) * 26 - outK * 18, co = E_IN(inK) * (1 - outK);
  const flash = vt > 0 && i > 0 ? clamp01(1 - ct / 0.22) : 0;
  // 线路：小车厢从上一站滑到这一站（弹簧，换段时出发）
  const RX = RC + 26, RY0 = 362, RSTEP = 66;
  const car = i + (i > 0 ? spring(ct, 0, 1.4, 0.72) - 1 : 0), carY = RY0 + Math.max(0, car) * RSTEP;
  const tPill = 1.2;
  return (
    <AbsoluteFill style={{background: G, overflow: 'hidden'}}>
      <LatticeBg T={T} fill="#7cad03" gap={G} />
      <div style={{position: 'absolute', left: -200, top: -100, width: 1500, height: 1200, background: 'radial-gradient(closest-side, rgba(79,130,5,.42), rgba(79,130,5,0))'}} />
      {/* 大照片 */}
      <div style={{position: 'absolute', left: FX, top: FY0, width: FW + 2 * FB, height: FB + FH + FCAP, transform: `rotate(-1deg) scale(${0.96 + 0.04 * card})`, opacity: ramp(t, -0.2, 0.2), filter: 'drop-shadow(0 18px 30px rgba(30,60,4,.38))'}}>
        <div style={{position: 'absolute', inset: 0, background: PAPER, borderRadius: 8}} />
        <div style={{position: 'absolute', left: FB, top: FB, width: FW, height: FH, overflow: 'hidden', borderRadius: 4, background: '#000'}}>
          <Clip clip={CLIP_FILM} t={Math.max(0, vt)} style={{position: 'absolute', left: 0, top: 0, width: FW, height: FH}} />
          <div style={{position: 'absolute', inset: 0, background: '#fff', opacity: 0.55 * flash}} />
        </div>
        <div style={{position: 'absolute', left: FB + 26, right: FB + 26, top: FB + FH, height: FCAP, display: 'flex', alignItems: 'center'}}>
          <span style={{display: 'inline-block', fontSize: 50, color: DARK, letterSpacing: '.04em', transform: `translateY(${cy}px)`, opacity: co, whiteSpace: 'nowrap'}}>{STOPS[i].name}</span>
          <span style={{display: 'inline-block', marginLeft: 22, background: G, color: CREAM, fontSize: 26, padding: '6px 20px 8px', borderRadius: 999, letterSpacing: '.04em', transform: `translateY(${cy * 0.8}px)`, opacity: co, whiteSpace: 'nowrap'}}>{STOPS[i].sub}</span>
          <span style={{flex: 1}} />
          <span style={{fontSize: 24, color: MUTED, letterSpacing: '.1em', marginRight: 22}}>正片《旅叶知微》</span>
          <span style={{fontSize: 26, color: G, minWidth: 76, textAlign: 'right'}}>{String(i + 1).padStart(2, '0')}<span style={{color: LIGHT}}>/{STOPS.length}</span></span>
        </div>
      </div>
      {/* 右栏 */}
      <div style={{position: 'absolute', left: RC, top: 86, fontSize: 22, letterSpacing: '.36em', color: CREAM, opacity: 0.75 * ramp(t, 0.2, 0.4)}}>THE FULL FILM</div>
      <Sticker text="正片已发布" size={88} t={t} a={0.2} variant="cream" style={{position: 'absolute', left: RC - 10, top: 116}} />
      <div style={{position: 'absolute', left: RC + 2, top: 250, fontSize: 28, color: CREAM, letterSpacing: '.04em', opacity: ramp(t, 0.6, 0.3), whiteSpace: 'nowrap'}}>「旅叶知微」第四届纳西妲生日会</div>
      <svg width={520} height={520} style={{position: 'absolute', left: RX - 40, top: RY0 - 40, overflow: 'visible'}}>
        <line x1={40} y1={40} x2={40} y2={40 + 6 * RSTEP} stroke="rgba(247,252,232,.35)" strokeWidth={8} strokeLinecap="round" />
        <line x1={40} y1={40} x2={40} y2={40 + Math.max(0, car) * RSTEP} stroke={CREAM} strokeWidth={8} strokeLinecap="round" />
        {STOPS.map((s, k) => {
          const passed = k <= car + 0.01, on = k === i;
          return (
            <g key={k} opacity={ramp(t, 0.4 + k * 0.08, 0.25)}>
              <circle cx={40} cy={40 + k * RSTEP} r={on ? 15 : 11} fill={passed ? CREAM : G} stroke={CREAM} strokeWidth={4} />
            </g>
          );
        })}
        <g transform={`translate(40 ${carY - RY0 + 40})`}>
          <rect x={-20} y={-17} width={40} height={34} rx={11} fill={G0} stroke={CREAM} strokeWidth={4} />
          <rect x={-12} y={-10} width={24} height={10} rx={3} fill={CREAM} />
          <circle cx={-9} cy={8} r={2.6} fill={AMBER} /><circle cx={9} cy={8} r={2.6} fill={AMBER} />
        </g>
      </svg>
      {STOPS.map((s, k) => {
        const on = k === i;
        return (
          <div key={k} style={{position: 'absolute', left: RX + 44, top: RY0 + k * RSTEP - 22, height: 44, display: 'flex', alignItems: 'baseline', gap: 14, opacity: ramp(t, 0.4 + k * 0.08, 0.25) * (on ? 1 : 0.62), whiteSpace: 'nowrap'}}>
            <span style={{fontSize: on ? 36 : 30, color: CREAM}}>{s.name}</span>
            <span style={{fontSize: 22, color: 'rgba(247,252,232,.8)'}}>{s.sub}</span>
          </div>
        );
      })}
      <div style={{position: 'absolute', left: RC, top: 832, opacity: ramp(t, tPill, 0.3), transform: `translateY(${(1 - ramp(t, tPill, 0.5)) * 14}px)`}}>
        <div style={{position: 'relative', display: 'inline-flex', alignItems: 'center', gap: 10, background: CREAM, color: G0, borderRadius: 999, padding: '12px 20px', fontSize: 22, letterSpacing: '.02em', whiteSpace: 'nowrap', boxShadow: '0 8px 18px rgba(30,60,4,.25)'}}>
          <svg width={22} height={22} viewBox="0 0 20 20" style={{flex: 'none'}}><circle cx={10} cy={10} r={9} fill={G0} /><path d="M8 6.2 L14 10 L8 13.8 Z" fill={CREAM} /></svg>
          正片已在「纳西妲相关收集站」发布
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ==== 互动会场进行中：角落弹窗（春晚那种）==========================================================================
// 用户 10-26 夜："互动会场的部分其实很枯燥的……后面节目中可以提醒大家互动会场活动正在进行中。不要出现前往xxxx查看入口的引导"；
//   "这个可以用下面的滚动播报，或者类似春晚那种角落的弹出提醒，做好动效"；看了第一版："这个弹窗看起来完成度不足，可以大幅优化吗？有设计感一些哦"；
//   第二版："把logo放在票据的左边试试"；再看："logo可以挂在外面，不需要让票伸出来一截……现在弹窗有点太大，文字部分加了上面的胶囊之后又导致视觉不平衡。文字部分还有重复"
// 第三版：花间同游的贴纸标志挂在票卡左边外面（只压住卡左沿一点、比卡中线偏上），先弹出来（弹簧 + 转 + 两圈涟漪），车票卡从标志身后往右展开；
//   卡里白边小窗放花车巡游（三次各放一段没字幕的），一道撕票虚线和上下两个半圆缺口，右边两行字：呼吸红点 + 贴纸大字「互动会场进行中」、小字「花神诞祭·花车巡游」
//   （标志已经写了花间同游，字里不再重复；不要上面的胶囊）；落定后闪几颗星、一道光扫过卡面，标志轻轻晃；收的时候字先淡掉、卡往左折回标志后面、标志转着缩没
const TOAST_D = 6.6, TY = '#ffd25a';          // 黄：取标志上那圈黄线的颜色
const TL = {w: 170, h: Math.round((170 * 663) / 876), x: 0, y: -16};          // 标志
const TK = {w: 764, h: 150, cx: 144, cy: 6, cw: 590, ch: 136, r: 22, nx: 238, nr: 11, vx: 36, vw: 182};          // 容器、卡（左上角 cx/cy）、撕票线位置、缺口半径、小窗
// 容器比卡右沿多留 30：卡外圈的奶白描边和投影伸出卡外，展开用的裁切贴着卡右沿会把它们切成一刀平的（用户："是不是有切断？右侧"）
const ticketPath = () => {
  const {cx: x, cy: y, cw: w, ch: h, r, nx, nr} = TK;
  return `M${x + r},${y} H${x + nx - nr} A${nr},${nr} 0 0 0 ${x + nx + nr},${y} H${x + w - r} A${r},${r} 0 0 1 ${x + w},${y + r} V${y + h - r} A${r},${r} 0 0 1 ${x + w - r},${y + h}`
    + ` H${x + nx + nr} A${nr},${nr} 0 0 0 ${x + nx - nr},${y + h} H${x + r} A${r},${r} 0 0 1 ${x},${y + h - r} V${y + r} A${r},${r} 0 0 1 ${x + r},${y} Z`;
};
export const LiveToast: React.FC<{T: number; times: number[]}> = ({T, times}) => {
  const k = times.findIndex((a) => T >= a - 0.1 && T < a + TOAST_D);
  if (k < 0) return null;
  const u = T - times[k], D = TOAST_D;
  // 进
  const lg = spring(u, 0, 2.0, 0.55), lgO = ramp(u, 0, 0.08);
  const unfold = ramp(u, 0.28, 0.6, E_WIPE), vid = ramp(u, 0.6, 0.5, E_SOFT), sub = ramp(u, 1.0, 0.4), dotIn = spring(u, 0.62, 2.4, 0.55);
  const su = clamp01((u - 1.3) / 0.85);
  // 出
  const fadeTxt = 1 - ramp(u, D - 0.85, 0.2), fold = ramp(u, D - 0.72, 0.42, E_WIPE), lgOut = ramp(u, D - 0.32, 0.32, E_WIPE);
  const open = unfold * (1 - fold);
  const lcx = TL.x + TL.w / 2, lcy = TL.y + TL.h / 2;
  const vh = Math.round((TK.vw - 10) * 9 / 16) + 10, vy = TK.cy + (TK.ch - vh) / 2;
  const vt = [44, 131, 182][k % 3] + u - CLIP_HS.skip;          // 三次各放一段没字幕的：花车出发、纳西妲跳舞、花瓣和人群
  const pulse = (T * 0.9) % 1;
  const tx = TK.cx + TK.nx + 22, ty = TK.cy + (TK.ch - (38 * 1.18 + 6 + 27)) / 2;          // 两行字在撕票线右边上下居中
  return (
    <div style={{position: 'absolute', right: 10, top: 40, width: TK.w, height: TK.h, zIndex: 50, pointerEvents: 'none'}}>
      {/* 卡：车票形（撕票缺口），从标志身后往右展开 */}
      <div style={{position: 'absolute', inset: 0, clipPath: `inset(-20px ${(1 - open) * 100}% -40px -20px)`, transform: `scaleY(${0.86 + 0.14 * open})`, transformOrigin: `${TK.cx}px 50%`, opacity: open > 0.001 ? 1 : 0}}>
        <svg width={TK.w} height={TK.h} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', filter: 'drop-shadow(0 10px 18px rgba(30,60,4,.42))'}}>
          <defs>
            <pattern id="tkLat" width={30} height={30} patternUnits="userSpaceOnUse" patternTransform={`translate(${-(T * 6) % 30} 0)`}>
              <path d="M15 3 L27 15 L15 27 L3 15 Z" fill="rgba(255,255,255,.07)" />
            </pattern>
            <linearGradient id="tkG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#93c40a" /><stop offset="1" stopColor="#6c9f03" /></linearGradient>
          </defs>
          <path d={ticketPath()} fill="url(#tkG)" stroke={CREAM} strokeWidth={10} strokeLinejoin="round" paintOrder="stroke" />          {/* 奶白描边和标志的贴纸白边一样，压在饱和绿屏上也分得开 */}
          <path d={ticketPath()} fill="url(#tkLat)" />
          <rect x={TK.cx + 8} y={TK.cy + 8} width={TK.cw - 16} height={TK.ch - 16} rx={TK.r - 7} fill="none" stroke="rgba(247,252,232,.42)" strokeWidth={2} strokeDasharray="2 7" strokeLinecap="round" />
          <line x1={TK.cx + TK.nx} y1={TK.cy + TK.nr + 7} x2={TK.cx + TK.nx} y2={TK.cy + TK.ch - TK.nr - 7} stroke={CREAM} strokeWidth={3} strokeDasharray="6 7" strokeLinecap="round" opacity={0.85} />
        </svg>
        {/* 小窗：花车巡游 */}
        <div style={{position: 'absolute', left: TK.cx + TK.vx, top: vy, width: TK.vw, height: vh, borderRadius: 13, background: CREAM, padding: 5, boxSizing: 'border-box', transform: 'rotate(-2deg)', boxShadow: '0 6px 12px rgba(30,60,4,.3)', opacity: fadeTxt}}>
          <div style={{position: 'relative', width: '100%', height: '100%', borderRadius: 9, overflow: 'hidden', background: '#000', clipPath: `inset(0 ${(1 - vid) * 100}% 0 0 round 9px)`}}>
            <Clip clip={CLIP_HS} t={vt} style={{position: 'absolute', left: 0, top: 0, width: TK.vw - 10, height: vh - 10}} />
          </div>
        </div>
        {/* 字：呼吸红点 + 大字；小字 */}
        <div style={{position: 'absolute', left: tx, top: ty, opacity: fadeTxt}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 10}}>
            <span style={{position: 'relative', width: 13, height: 13, flex: 'none', transform: `scale(${dotIn})`}}>
              <span style={{position: 'absolute', inset: 0, borderRadius: 99, background: '#ff6b3d', opacity: 0.6 * (1 - pulse), transform: `scale(${1 + 1.7 * pulse})`}} />
              <span style={{position: 'absolute', inset: 0, borderRadius: 99, background: '#ff6b3d', boxShadow: `0 0 0 2.5px ${CREAM}`}} />
            </span>
            <Sticker text="互动会场进行中" size={38} t={u} a={0.7} step={0.05} variant="cream" />
          </div>
          <div style={{marginTop: 6, paddingLeft: 23, fontSize: 21, color: CREAM, opacity: 0.88 * sub, letterSpacing: '.08em', whiteSpace: 'nowrap', transform: `translateY(${(1 - sub) * 8}px)`}}>花神诞祭·花车巡游</div>
        </div>
        {su > 0 && su < 1 ? <div style={{position: 'absolute', left: TK.cx, top: TK.cy, width: TK.cw, height: TK.ch, borderRadius: TK.r, background: sheenBg(su), mixBlendMode: 'screen', opacity: 0.8}} /> : null}
      </div>
      {/* 标志弹出来时的两圈涟漪、落定后的星星 */}
      <svg width={TK.w} height={TK.h} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
        {[0.05, 0.22].map((d, i) => {
          const q = clamp01((u - d) / 0.8);
          return q > 0 && q < 1 ? <circle key={i} cx={lcx} cy={lcy} r={40 + 110 * E_SOFT(q)} fill="none" stroke={i ? TY : CREAM} strokeWidth={4.5 * (1 - q)} opacity={0.9 * (1 - q)} /> : null;
        })}
        {[[lcx - 92, lcy + 52, 11, 1.0], [lcx + 44, lcy - 70, 9, 1.15], [lcx - 70, lcy - 52, 7, 1.3]].map(([x, y, r, d], i) => {
          const q = clamp01((u - d) / 0.55), tw = Math.sin(Math.PI * q);
          return tw > 0.01 ? <Spark key={i} x={x} y={y} r={r * tw} col={i === 1 ? CREAM : TY} rot={45 * q} o={tw} /> : null;
        })}
      </svg>
      {/* 花间同游标志：挂在卡左边外面 */}
      <Img src={img('hjty.png')} style={{position: 'absolute', left: TL.x, top: TL.y, width: TL.w, height: TL.h, opacity: lgO * (1 - lgOut),
        transform: `scale(${(0.2 + 0.8 * lg) * (1 - 0.7 * lgOut)}) rotate(${-8 + (1 - lg) * -40 + lgOut * 50 + Math.sin(T * 1.6) * 2}deg)`, transformOrigin: '50% 55%',
        filter: 'drop-shadow(0 6px 10px rgba(30,60,4,.4))'}} />
    </div>
  );
};
