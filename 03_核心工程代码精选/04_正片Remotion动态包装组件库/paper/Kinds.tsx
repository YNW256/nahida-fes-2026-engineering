// 第三阶段·报幕卡分四种票（10-23 用户："报幕卡 18 张一样的话似乎还是有些太单调啦，要不分为不同种类的？"）。
// 按形式分，每种照一个最常见的真实版本照搬版式：
//   演出票（原创曲、翻唱、开场曲）  大麦纸质票：左上票务标、二维码；中间一行演出名、时间 / 场馆 / 座位 / 阵容一条条、
//                                   一行加粗的提醒；打孔线边上竖印「副券撕下无效」和流水号；右边副券顶上一条「副券 SUB TICKET」色带；
//                                   正券底下一条色带，排一行小图标
//   电影票（动画、MMD、手书、混剪）  影院取票机打出来的热敏票（万达那种）：顶上一条影城色带，下面一行行热敏字——
//                                   店、日期、影厅、座号、加粗的片名、「票亮话」那一框留言（这里放署名）、流水号和条码；右边副券
//   游戏厅彩票（音游、MC）           电玩城出票口吐出来的一长条彩票：每张一样，只有流水号往上跳；彩色印框、左上字母方块 + 白底流水号、
//                                   一大行描边贴纸字；张与张之间是半圆缺口 + 圆孔；这里把每张做成「全票」，右边一截是能撕下的「半票」
//   景区门票（原摄、原壶、Cosplay）   沿用打磨版（ScenicTicket / Baomu.tsx 的 TicketFace）
// 四种共用的零件：封面窗（V.g 细框）、形式签（带形式图标）、骑在打孔线上的地标章、副券上的大序号——看得出是一家。
import React from 'react';
import {Img} from 'remotion';
import {Barcode, Cap, Clover, Ogee, StickerText, Tag, Txt, V} from '../../travel/kit';
import {Rip, RipLine, RippleSrc} from '../../travel/Security';
import {textEm} from '../../kit/text';
import {program} from '../../pack/program';
import {CN_NUM, CardInfo, pad2} from './data';
import {Ground, measure, perfPaths} from './parts';
import {PICTO_EXTRA, PICTO_ORDER, PictoGlyph, pictoOf} from './Pictos';
import {ShapedStamp} from './stamps';
import {TicketFace, TicketSeed} from './Baomu';
import {MAIN as S_MAIN, PX as S_PX, STUB as S_STUB, TH as S_TH, TW as S_TW, X0 as S_X0, Y0 as S_Y0, credSize} from './ScenicTicket';

// ═════════ 10-25 票面模板（层级自查的改法：纸/记录.md「10-24 层级与排版自查」） ═════════
/** 字号四档（1080 画面上的 px）：一档节目名 120–160；二档卡名 / 路线 / 站名 48–56；三档值和署名名字 32–36；四档标签 22。档和档差距要大 */
export const TY = {title: 150, titleMin: 92, head: 52, val: 34, lab: 24};   // 检查点 5：全片最小字 24（四档标签从 22 提到 24）
/** 卡内边距（横 56、竖 44）；组内 14、组和组之间 48 */
export const PAD = {x: 56, y: 44};
export const GAP = {in: 14, out: 48};
/** 卡在画面里：宽约画宽 70–75%，高不过 840（上下守 120），中心在画面正中 */
export const CARD = {w: 1380, maxW: 1440, maxH: 840};
/** 每张卡唯一的暖色焦点：落下的那枚章（白天用夜景暖灯同一个色） */
export const WARM = '#f2d16b';
/** 两层投影（贴地 + 环境）和 3 px 白边，光从右上来 */
export const CARD_SHADOW = 'drop-shadow(-4px 8px 6px rgba(74,99,1,.18)) drop-shadow(-24px 48px 45px rgba(74,99,1,.14))';

/** 四档标签：中英小字，拉开字距 */
export const Lab: React.FC<{children: React.ReactNode; color?: string; style?: React.CSSProperties}> = ({children, color = V.deep, style}) => (
  <Cap size={TY.lab} color={color} style={style}>{children}</Cap>
);

/** 署名一组：职位（四档标签）+ 名字（三档），一组一组往右排，放不下就换行；maxW 是这一栏的宽 */
export const CredBlock: React.FC<{c: CardInfo; maxW: number; size?: number; color?: string; lab?: string; justify?: 'flex-start' | 'center'}> = ({c, maxW, size = 32, color = V.ink, lab = V.deep, justify = 'flex-start'}) => (
  <div style={{width: maxW, display: 'flex', flexWrap: 'wrap', justifyContent: justify, columnGap: 36, rowGap: 12, alignItems: 'baseline'}}>
    {c.credits.map(([r, n]) => (
      <div key={r} style={{display: 'flex', alignItems: 'baseline', gap: 12, flexWrap: 'wrap', maxWidth: maxW}}>
        <Lab color={lab}>{r}</Lab>
        <Txt size={size} color={n === '待补' ? V.shadow : color} style={{whiteSpace: 'normal', lineHeight: 1.25}}>{n}</Txt>
      </div>
    ))}
  </div>
);

/** 署名排进一块固定的区域：按名字整个换行（不在名字中间断，职位不落单在行尾），字号从 max 往下试到 min（24，协调会话 10-25：署名不能小于 22），放得下为止。
 *  到 min 还放不下就是区域给小了——各张票要自己让地方，不许压到别的东西上 */
export const credLayout = (c: CardInfo, w: number, size: number) => {
  const toks: {t: string; lab: boolean; x: number; line: number}[] = [];
  let x = 0, line = 0;
  const put = (t: string, lab: boolean, tw: number, gap: number, need = tw) => {
    if (x > 0 && x + gap + need > w) { line++; x = 0; }
    const tx = x === 0 ? 0 : x + gap;
    toks.push({t, lab, x: tx, line}); x = tx + tw;
  };
  for (const [r, n] of c.credits) {
    const names = n.split('、').map((nm, i, a) => nm + (i < a.length - 1 ? '、' : ''));
    const rw = measure(r, TY.lab, 600) + r.length * TY.lab * .18;
    put(r, true, rw, 34, rw + 10 + measure(names[0], size));
    names.forEach((nm, i) => put(nm, false, measure(nm, size), i === 0 ? 10 : 0));
  }
  const lh = size * 1.22 + 10, widths = Array.from({length: line + 1}, (_, k) => Math.max(0, ...toks.filter((t) => t.line === k).map((t) => t.x + measure(t.t, t.lab ? TY.lab : size, t.lab ? 600 : 700) + (t.lab ? t.t.length * TY.lab * .18 : 0))));
  return {toks, lines: line + 1, h: (line + 1) * lh - 10, lh, widths};
};
/** 署名表：标签一栏、名字一栏（每一栏只有一条对齐线；审查 10-25）。一个职位一行，名字在名字栏里按整个名字换行。
 *  职位多、区域矮的时候分成几张并排的小表（每张各自一栏标签）。字号从 max 往下试到 min（24），表数从 1 往上试到 4，先保字号 */
export const credTables = (c: CardInfo, w: number, h: number, max = 30, min = 24) => {
  const GAPX = 56, ROWG = 10;
  const tryLay = (size: number, k: number) => {
    const per = Math.ceil(c.credits.length / k), tw = (w - GAPX * (k - 1)) / k;
    const tables = Array.from({length: k}, (_, t) => c.credits.slice(t * per, t * per + per)).filter((t) => t.length);
    let H = 0;
    const lay = tables.map((rows) => {
      const lw = Math.max(...rows.map(([r]) => measure(r, TY.lab, 600) + r.length * TY.lab * .18)) + 14;
      const nw = tw - lw;
      let y = 0;
      const out = rows.map(([r, n]) => {
        const names = n.split('、').map((nm, i, a) => nm + (i < a.length - 1 ? '、' : ''));
        const lines: string[][] = [[]];
        let x = 0;
        for (const nm of names) {
          const ww = measure(nm, size);
          if (x > 0 && x + ww > nw) { lines.push([]); x = 0; }
          lines[lines.length - 1].push(nm); x += ww;
        }
        const row = {r, lines, y};
        y += lines.length * size * 1.22 + ROWG;
        return row;
      });
      H = Math.max(H, y - ROWG);
      return {lw, rows: out, tw};
    });
    const fitsW = lay.every((t) => t.rows.every((row) => row.lines.every((ln) => ln.reduce((a, nm) => a + measure(nm, size), 0) <= t.tw - t.lw + 1)));
    return {size, k, lay, H, ok: H <= h && fitsW};
  };
  // 先保字号；同一个字号里挑最矮的排法（一样高就挑表少的），短署名就会排成一行几组，不会挤成两行留一大块空
  for (let size = max; size >= min; size -= 2) {
    const ok = [1, 2, 3, 4].filter((k) => k <= c.credits.length).map((k) => tryLay(size, k)).filter((L) => L.ok);
    if (ok.length) return ok.reduce((a, b) => (b.H < a.H - 1 ? b : a));
  }
  return tryLay(min, Math.min(4, c.credits.length));
};
export const CredFit: React.FC<{c: CardInfo; x: number; y: number; w: number; h: number; rp?: RippleSrc; max?: number; min?: number; align?: 'top' | 'bottom'; center?: boolean; color?: string; lab?: string}> = ({
  c, x, y, w, h, rp, max = 30, min = 24, align = 'top', center, color = V.ink, lab = V.deep,
}) => {
  const L = credTables(c, w, h, max, min);
  const y0 = align === 'bottom' ? y + h - L.H : y;
  const used = L.lay.reduce((a, t) => a + t.lw + Math.max(...t.rows.flatMap((r) => r.lines.map((ln) => ln.reduce((s, nm) => s + measure(nm, L.size), 0)))), 0) + 56 * (L.lay.length - 1);
  const x0 = center ? x + (w - used) / 2 : x;
  let tx = x0;
  return (
    <At rp={rp} x={x0} y={y0} cx={x + w / 2} cy={y0 + L.H / 2}>
      <div style={{position: 'relative', width: w, height: L.H}}>
        {L.lay.map((t, ti) => {
          const left = tx - x0, nwMax = Math.max(...t.rows.flatMap((r) => r.lines.map((ln) => ln.reduce((s, nm) => s + measure(nm, L.size), 0))));
          tx += t.lw + nwMax + 56;
          return t.rows.map((row) => (
            <React.Fragment key={`${ti}-${row.r}`}>
              <div style={{position: 'absolute', left, top: row.y + .86 * (L.size - TY.lab)}}><Lab color={lab}>{row.r}</Lab></div>
              {row.lines.map((ln, li) => (
                <div key={li} style={{position: 'absolute', left: left + t.lw, top: row.y + li * L.size * 1.22}}><Txt size={L.size} color={ln.join('') === '待补' ? V.shadow : color}>{ln.join('')}</Txt></div>
              ))}
            </React.Fragment>
          ));
        })}
      </div>
    </At>
  );
};

export type KindId = 'show' | 'film' | 'arcade' | 'scenic';

/** 用户定的分法（10-23）；以后加节目，没写在表里的按形式关键词归类 */
export const KIND_OF: Record<string, KindId> = {
  suyuan: 'show', 'item-shilihua': 'show', 'item-yiqiannian': 'show', 'pend-rugou': 'show', 'pend-senlin': 'show', 'pend-cunzai': 'show',
  'item-xukong': 'film', 'item-zuikeai': 'film', 'item-renshimao': 'film', 'item-shuangfen': 'film', 'pend-qidai': 'film',
  'item-huashenyinyou': 'arcade', 'item-mitang': 'arcade', 'item-hongshi': 'arcade', 'pend-doudou': 'arcade',
  'item-huayushu': 'scenic', 'pend-yuanhu': 'scenic', 'pend-chongfeng': 'scenic',
};
export const kindOf = (c: CardInfo): KindId => KIND_OF[c.id]
  ?? (/原创曲|翻唱|填词|开场曲/.test(c.form) ? 'show' : /音游|MC/.test(c.form) ? 'arcade' : /原摄|原壶|Cosplay/i.test(c.form) ? 'scenic' : 'film');

export type FaceProps = {c: CardInfo; f: number; rp?: RippleSrc; seal: {s: number; o: number}; sd: TicketSeed; serial?: number};
export type Kind = {
  id: KindId; name: string;
  TW: number; TH: number; PX: number;                 // 票的大小、打孔线
  X0: number; Y0: number;                             // 落定时票在画面上的位置
  cover: {x: number; y: number; w: number; h: number};
  seal: {x: number; y: number};                       // 地标章中心（加种子偏移之前）
  main: string; stub: string;                         // 正券、副券的外形
  Face: React.FC<FaceProps>;
};

const total = program.sequence.filter((s) => s.type === 'card').length;
export const station = (c: CardInfo) => (c.station ? `第${CN_NUM[c.station]}站·${c.city}` : '出发·须弥');
export const flow = (c: CardInfo, no = c.no) => `NHD 1027 ${pad2(no)}${c.station}${c.nth}`;

// ───────── 共用零件 ─────────
/** 一块东西跟着涟漪起伏：放在 (x, y)，起伏按它的中心 (cx, cy) 算 */
export const At: React.FC<{rp?: RippleSrc; x: number; y: number; cx?: number; cy?: number; k?: number; children: React.ReactNode}> = ({rp, x, y, cx, cy, k = 1, children}) => (
  <Rip r={rp} px={cx ?? x + 40} py={cy ?? y + 16} k={k}><div style={{position: 'absolute', left: x, top: y}}>{children}</div></Rip>
);

/** 封面：官方封面 / 视频截帧（按裁切框）/ 都没有就印形式图标占位。w × h 是窗口大小 */
export const CoverBox: React.FC<{c: CardInfo; w: number; h: number}> = ({c, w, h}) => {
  if (c.cover && c.crop) {
    const [x0, y0, x1, , iw, ih] = c.crop, k = w / (x1 - x0);
    return <Img src={c.cover} style={{position: 'absolute', left: -x0 * k, top: -y0 * k, width: iw * k, height: ih * k}} />;
  }
  if (c.cover) return <Img src={c.cover} style={{width: '100%', height: '100%', objectFit: 'cover', display: 'block'}} />;
  const pk = pictoOf(c.form), s = w / 1024;
  return (
    <>
      {/* 10-25 审查：占位不能是全卡最花的东西——平涂浅色 + 一个形式图标，不印菱格、不印小字 */}
      <div style={{position: 'absolute', inset: 0, background: V.light}} />
      <div style={{position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 26 * s}}>
        {pk && <PictoGlyph k={pk} s={200 * Math.max(.45, s)} fg={V.mid} bg={V.light} />}
      </div>
    </>
  );
};
/** 封面窗：V.g 细框 + 封面（推进时就推进这一块） */
export const CoverWin: React.FC<{c: CardInfo; x: number; y: number; w: number; h: number; rp?: RippleSrc; frame?: number}> = ({c, x, y, w, h, rp, frame = 10}) => (
  <>
    <div style={{position: 'absolute', left: x - frame, top: y - frame, width: w + frame * 2, height: h + frame * 2, border: `3px solid ${V.g}`, borderRadius: 4, boxSizing: 'border-box'}} />
    <Rip r={rp} px={x + w / 2} py={y + h / 2} k={.22}>
      <div style={{position: 'absolute', left: x, top: y, width: w, height: h, overflow: 'hidden', background: V.light}}><CoverBox c={c} w={w} h={h} /></div>
    </Rip>
  </>
);

/** 形式签（带形式图标）；tagFit 算出放得进 maxW 的字号 */
export const tagFit = (c: CardInfo, maxW: number, max = 28, suffix = '') => {
  const pk = pictoOf(c.form);
  return Math.min(max, Math.floor(maxW / (textEm(c.form + suffix) * 1.1 + 1.6 + (pk ? 60 / 28 : 0))));
};
export const FormTag: React.FC<{c: CardInfo; size: number; suffix?: string}> = ({c, size, suffix = ''}) => {
  const pk = pictoOf(c.form);
  return (
    <Tag size={size}>
      {pk ? (
        <span style={{display: 'inline-flex', alignItems: 'center', gap: size * .36}}>
          <span style={{margin: `${-size * .36}px 0 ${-size * .36}px ${-size * .36}px`}}><PictoGlyph k={pk} s={size * 1.8} fg={V.cream} bg={V.g} /></span>{c.form + suffix}
        </span>
      ) : c.form + suffix}
    </Tag>
  );
};

/** 署名一行：职位小字 + 名字；放不下就把名字缩小（最小 22） */
export const CredRow: React.FC<{c: CardInfo; x: number; y: number; maxW: number; rp?: RippleSrc; max?: number}> = ({c, x, y, maxW, rp, max = 32}) => {
  const ns = Math.min(max, credSize(c.credits, maxW));
  let cx = x;
  return (
    <>
      {c.credits.map(([r, n]) => {
        const x0 = cx, rw = measure(r, 20, 600) + r.length * 20 * .18;      // Cap 的字距 .18em；按方圆体真实字宽量（「·」比估的宽）
        cx += rw + 12 + textEm(n) * ns + 44;
        return (
          <React.Fragment key={r}>
            <At rp={rp} x={x0} y={y - 10} cx={x0 + rw / 2} cy={y}><Cap size={20}>{r}</Cap></At>
            <div style={{position: 'absolute', left: x0 + rw + 12, top: y - ns * .62}}><RipLine text={n} x={x0 + rw + 12} y={y - ns * .62} size={ns} r={rp} style={{color: n === '待补' ? V.shadow : V.ink}} /></div>
          </React.Fragment>
        );
      })}
    </>
  );
};

/** 地标章：骑在打孔线上，撕开时一分为二 */
const Seal: React.FC<{c: CardInfo; k: Kind; sd: TicketSeed; seal: {s: number; o: number}}> = ({c, k, sd, seal}) => (seal.o > 0 ? (
  <div style={{position: 'absolute', left: k.seal.x + sd.stDx - 90, top: k.seal.y + sd.stDy - 111.5, opacity: seal.o, transform: `rotate(${sd.stRot}deg) scale(${seal.s})`, transformOrigin: '90px 111.5px'}}>
    <ShapedStamp code={c.code} w={180} id={`${k.id}-${c.id}`} seed={c.no + 3} />
  </div>
) : null);

/** 副券上的大序号 */
export const BigNo: React.FC<{c: CardInfo; x: number; y: number; size?: number; rp?: RippleSrc; no?: number; stack?: boolean}> = ({c, x, y, size = 130, rp, no = c.no, stack}) => (
  <At rp={rp} x={x} y={y} cx={x + size * .6} cy={y + size * .4} k={.8}>
    <div style={{display: 'flex', flexDirection: stack ? 'column' : 'row', alignItems: stack ? 'flex-start' : 'baseline', gap: stack ? size * .14 : 10}}>
      <Txt size={size} ls={-.02} style={{lineHeight: .82}}>{pad2(no)}</Txt>
      <Txt size={size * .22} color={V.shadow} w={600}>/{c.total}</Txt>
    </div>
  </At>
);

/** 一行字放进 maxW：返回字号 */
export const fit = (s: string, maxW: number, max: number, min = 24) => Math.max(min, Math.min(max, Math.floor(maxW / (measure(s, 100) / 100))));

// ═════════ 演出票（大麦纸质票） ═════════
const SH = {TW: 1680, TH: 560, PX: 1250};
const SH_COVER = {x: 764, y: 120, w: 400, h: 225};
const ShowFace: React.FC<FaceProps> = ({c, f, rp, seal, sd}) => {
  const {TW, TH, PX} = SH;
  const tS = fit(c.main, SH_COVER.x - 40 - 344, 66, 40);
  const sub = c.sub ? fit(c.sub, SH_COVER.x - 40 - 344, 28, 18) : 0;
  // 少小字（10-23 主会话）：字段并成两行、字放大；场馆写成左栏的大字（大麦票左边那个「内场」的位置），不再重复一遍
  const field = (y: number, label: string, value: string) => (
    <At rp={rp} x={344} y={y} cx={480} cy={y + 16}>
      <div style={{display: 'flex', alignItems: 'baseline', gap: 8}}><Txt size={26} color={V.g} w={600}>{label}</Txt><Txt size={32} color={V.ink}>{value}</Txt></div>
    </At>
  );
  const zone = c.station ? `${c.city}站` : '须弥';
  const kinds = [...PICTO_ORDER, ...PICTO_EXTRA];
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <Ground w={TW} h={TH} f={f} r={rp} color={V.light} />
      {/* 底纹上淡淡一枚大四叶（大麦票上印的是演出的标） */}
      <div style={{position: 'absolute', left: 560, top: 70, opacity: .55}}><Clover s={460} color={V.crd} /></div>
      {/* 左栏：票务标、形式签、场馆大字、入场码。入场码只印数字，不印二维码——引导段的公交牌上有会场入口的真二维码，票上不能有像能扫的码 */}
      <At rp={rp} x={40} y={36} cx={150} cy={58}>
        <div style={{display: 'flex', alignItems: 'center', gap: 12}}><Clover s={46} color={V.g} /><Txt size={32} ls={.08}>叶间票务</Txt></div>
      </At>
      <At rp={rp} x={40} y={118} cx={150} cy={140}><FormTag c={c} size={tagFit(c, 270, 26)} /></At>
      <At rp={rp} x={40} y={204} cx={150} cy={246} k={1.1}><Txt size={fit(zone, 270, 84, 48)} ls={.04}>{zone}</Txt></At>
      <At rp={rp} x={40} y={300} cx={150} cy={330}><Txt size={28} color={V.g} w={600}>{c.station ? `第${CN_NUM[c.station]}站` : '出发站'}</Txt></At>
      <At rp={rp} x={40} y={372} cx={150} cy={400}>
        <div style={{border: `3px solid ${V.g}`, borderRadius: 10, padding: '8px 14px 10px'}}>
          <Txt size={20} color={V.g} w={600} ls={.2}>入场码</Txt>
          <Txt size={32} color={V.ink} ls={.08} style={{marginTop: 6}}>{`1027 ${pad2(c.no)}${c.station}${c.nth}`}</Txt>
        </div>
      </At>
      {/* 中间：演出名、两行字段、阵容、提醒 */}
      <At rp={rp} x={344} y={40} cx={500} cy={70}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 16}}>
          <Txt size={tS} color={V.ink}>{c.main}</Txt>
          {c.sub && <Txt size={sub} color={V.ink} w={600}>{c.sub}</Txt>}
        </div>
      </At>
      {field(150, '时间：', '10月27日·线上')}
      {field(220, '座位：', `${pad2(c.no)}号　共${c.total}场`)}
      <At rp={rp} x={344} y={368} cx={420} cy={384}><Txt size={26} color={V.g} w={600}>阵容：</Txt></At>
      <CredRow c={c} x={430} y={384} maxW={PX - 90 - 430} rp={rp} max={30} />
      <At rp={rp} x={344} y={432} cx={560} cy={446}><Txt size={26} color={V.ink}>凭票入场·副券撕下无效</Txt></At>
      <CoverWin c={c} {...SH_COVER} rp={rp} frame={8} />
      {/* 打孔线边上竖印的一行 */}
      <At rp={rp} x={PX - 52} y={70} cx={PX - 36} cy={260}>
        <div style={{writingMode: 'vertical-rl', whiteSpace: 'nowrap'}}><Txt size={20} color={V.g} w={600} ls={.12}>{`副券撕下无效　${flow(c)}`}</Txt></div>
      </At>
      {/* 正券底下的色带：一行形式图标 */}
      <div style={{position: 'absolute', left: 18, top: TH - 74, width: PX - 36, height: 52, borderRadius: 10, background: V.g}} />
      <At rp={rp} x={40} y={TH - 66} cx={420} cy={TH - 48}>
        <div style={{display: 'flex', gap: 22}}>{kinds.map((k) => <PictoGlyph key={k} k={k} s={36} fg={V.cream} bg={V.g} />)}</div>
      </At>
      {/* 副券 */}
      <div style={{position: 'absolute', left: PX + 18, top: 18, width: TW - PX - 36, height: 82, borderRadius: 8, background: V.g}} />
      <At rp={rp} x={PX + 40} y={36} cx={PX + 120} cy={58}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 14}}><Txt size={36} color={V.cream} ls={.3}>副券</Txt><Cap size={18} color={V.light}>SUB TICKET</Cap></div>
      </At>
      <BigNo c={c} x={PX + 34} y={122} size={112} rp={rp} />
      <At rp={rp} x={PX + 40} y={240} cx={PX + 140} cy={256}><Txt size={30} color={V.ink}>10月27日</Txt></At>
      <At rp={rp} x={PX + 40} y={282} cx={PX + 140} cy={298}><Txt size={30} color={V.ink}>{zone}</Txt></At>
      <At rp={rp} x={PX + 196} y={444} cx={PX + 300} cy={466}><Barcode w={TW - PX - 236} h={48} /></At>
      <Seal c={c} k={KINDS.show} sd={sd} seal={seal} />
    </>
  );
};

// ═════════ 电影票（影院取票机的热敏票） ═════════
const FI = {TW: 1440, TH: 760, PX: 1000};
const FI_COVER = {x: 560, y: 140, w: 396, h: 223};
const FilmFace: React.FC<FaceProps> = ({c, f, rp, seal, sd}) => {
  const {TW, TH, PX} = FI;
  const title = `《${c.main}》`;
  const tS = fit(title, PX - 88, 84, 40);
  const line = (i: number, node: React.ReactNode) => <At rp={rp} x={48} y={140 + i * 46} cx={200} cy={154 + i * 46}>{node}</At>;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <Ground w={TW} h={TH} f={f} r={rp} color={V.light} gap={22} />
      {/* 预印：影城色带（正券、副券各一条） */}
      <div style={{position: 'absolute', left: 0, top: 0, width: PX - 2, height: 108, background: V.g}} />
      <div style={{position: 'absolute', left: PX + 2, top: 0, width: TW - PX, height: 108, background: V.g}} />
      <At rp={rp} x={44} y={28} cx={200} cy={54}>
        <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
          <Clover s={50} color={V.cream} />
          <div><Txt size={40} color={V.cream} ls={.12}>叶间影城</Txt><Cap size={14} color={V.light} style={{marginTop: 6}}>NAHIDA CINEMA</Cap></div>
        </div>
      </At>
      <At rp={rp} x={PX - 250} y={44} cx={PX - 150} cy={54}><Cap size={15} color={V.light}>电影票·MOVIE TICKET</Cap></At>
      <At rp={rp} x={PX + 44} y={32} cx={PX + 120} cy={54}><Txt size={40} color={V.cream} ls={.3}>副券</Txt></At>
      {/* 热敏打出来的字：店、日期、影厅、座号 */}
      {line(0, <Txt size={26} color={V.ink}>{`${station(c)}店`}</Txt>)}
      {line(1, <Txt size={26} color={V.ink}>2026-10-27</Txt>)}
      {line(2, <div style={{paddingTop: 2}}><FormTag c={c} size={tagFit(c, 460, 22, '厅')} suffix="厅" /></div>)}
      {line(4, <Txt size={26} color={V.ink}>{`${pad2(c.no)}排　${pad2(c.nth)}座`}</Txt>)}
      <CoverWin c={c} {...FI_COVER} rp={rp} frame={8} />
      {/* 片名（加粗大字）；副标题另起一行 */}
      {/* 有副标题时片名往上让一点，副标题不碰「票亮话」那一框 */}
      <At rp={rp} x={40} y={c.sub ? 374 : 396} cx={400} cy={410}><Txt size={tS} color={V.ink}>{title}</Txt></At>
      {c.sub && <At rp={rp} x={66} y={380 + tS} cx={400} cy={394 + tS}><Txt size={fit(c.sub, PX - 120, 28, 20)} color={V.ink} w={600}>{c.sub}</Txt></At>}
      {/* 「票亮话」那一框：放署名 */}
      <div style={{position: 'absolute', left: 44, top: 520, width: PX - 88, height: 76, border: `3px solid ${V.g}`, borderRadius: 38, boxSizing: 'border-box'}} />
      <CredRow c={c} x={76} y={558} maxW={PX - 150} rp={rp} max={28} />
      <At rp={rp} x={48} y={622} cx={200} cy={632}><Txt size={22} color={V.ink} ls={.12}>{flow(c)}</Txt></At>
      <At rp={rp} x={48} y={660} cx={260} cy={688}><Barcode w={440} h={56} /></At>
      <At rp={rp} x={PX - 300} y={668} cx={PX - 150} cy={680}><Cap size={14} color={V.deep}>票类·线上庆典票</Cap></At>
      {/* 副券 */}
      <At rp={rp} x={PX + 44} y={140} cx={PX + 140} cy={154}><Txt size={26} color={V.ink}>2026-10-27</Txt></At>
      <At rp={rp} x={PX + 44} y={186} cx={PX + 140} cy={200}><Txt size={26} color={V.ink}>{station(c)}</Txt></At>
      <BigNo c={c} x={PX + 38} y={252} size={124} rp={rp} />
      <At rp={rp} x={PX + 44} y={392} cx={PX + 140} cy={404}><Txt size={24} color={V.deep}>{`${c.form}厅`}</Txt></At>
      <At rp={rp} x={PX + 150} y={672} cx={PX + 260} cy={694}><Barcode w={TW - PX - 194} h={44} /></At>
      <Seal c={c} k={KINDS.film} sd={sd} seal={seal} />
    </>
  );
};

// ═════════ 游戏厅彩票（电玩城的连条彩票） ═════════
const AR = {TW: 1560, TH: 640, PX: 1236};
const AR_COVER = {x: 696, y: 182, w: 464, h: 261};
const NC = 34, HC = 26;                                      // 张与张之间：四角的半圆缺口（两张拼成一个半圆）、中间的圆孔（两张各一半）
/** 彩票的外形：两头是连接处的缺口和半个圆孔；中间一道打孔线分出右边的半票 */
const arcadePaths = (TW: number, TH: number, PX: number) => {
  // 打孔线上的孔和 perfPaths 一样排（孔半径 5、孔距 17、两端各一个半径 17 的缺口）
  const n = Math.floor((TH - 2 * (17 + 16)) / 17), y0 = (TH - n * 17) / 2;
  const holes = Array.from({length: n + 1}, (_, i) => y0 + i * 17);
  const holesMain = holes.map((y) => ` V${y - 5} A5,5 0 0 0 ${PX},${y + 5}`).join('');
  const holesStub = [...holes].reverse().map((y) => ` V${y + 5} A5,5 0 0 0 ${PX},${y - 5}`).join('');
  const main = `M0,${NC} A${NC},${NC} 0 0 0 ${NC},0 H${PX - 17} A17,17 0 0 0 ${PX},17${holesMain} V${TH - 17} A17,17 0 0 0 ${PX - 17},${TH}`
    + ` H${NC} A${NC},${NC} 0 0 0 0,${TH - NC} V${TH / 2 + HC} A${HC},${HC} 0 0 0 0,${TH / 2 - HC} Z`;
  const stub = `M${PX + 17},0 H${TW - NC} A${NC},${NC} 0 0 0 ${TW},${NC} V${TH / 2 - HC} A${HC},${HC} 0 0 0 ${TW},${TH / 2 + HC} V${TH - NC} A${NC},${NC} 0 0 0 ${TW - NC},${TH}`
    + ` H${PX + 17} A17,17 0 0 0 ${PX},${TH - 17}${holesStub} V17 A17,17 0 0 0 ${PX + 17},0 Z`;
  return [main, stub];
};
/** 印上去的四角星（彩票上围着大字的那几颗） */
const Star: React.FC<{x: number; y: number; s: number; color?: string}> = ({x, y, s, color = V.g}) => (
  <svg width={s} height={s} viewBox="-10 -10 20 20" style={{position: 'absolute', left: x - s / 2, top: y - s / 2}}>
    <path d="M0,-10 Q1.4,-1.4 10,0 Q1.4,1.4 0,10 Q-1.4,1.4 -10,0 Q-1.4,-1.4 0,-10 Z" fill={color} />
  </svg>
);
const ArcadeFace: React.FC<FaceProps> = ({c, f, rp, seal, sd, serial}) => {
  const {TW, TH, PX} = AR;
  const no = serial ?? c.no;
  const titleW = AR_COVER.x - 40 - 76;
  const tS = Math.max(52, Math.min(118, Math.floor(titleW / (measure(c.main, 100) / 100 + .6))));        // 贴纸字左右各留两圈描边宽
  const tagS = tagFit(c, AR_COVER.x - 40 - 480 - 12, 26), tagIn = tagS >= 22;
  const frame = (x: number, w: number) => <div style={{position: 'absolute', left: x, top: 30, width: w, height: TH - 60, border: `12px solid ${V.g}`, borderRadius: 22, boxSizing: 'border-box'}} />;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.paper}} />
      <Ground w={TW} h={TH} f={f} r={rp} color={V.crd} gap={20} />
      {frame(30, PX - 52)}
      {frame(PX + 22, TW - PX - 52)}
      {/* 左上：字母方块 + 白底流水号（出票时这一格一张张往上跳） */}
      <At rp={rp} x={64} y={64} cx={110} cy={100}>
        <div style={{width: 76, height: 76, borderRadius: 10, background: V.g, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><Txt size={54} color={V.cream}>N</Txt></div>
      </At>
      <At rp={rp} x={152} y={64} cx={300} cy={100}>
        <div style={{width: 300, height: 76, borderRadius: 10, background: V.cream, border: `4px solid ${V.g}`, boxSizing: 'border-box', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
          <Txt size={50} color={V.ink} ls={.14}>{String(no).padStart(6, '0')}</Txt>
        </div>
      </At>
      {/* 形式签：流水号右边放得下（字号 ≥ 22）就放那，放不下挪到第二行 */}
      {tagIn ? <At rp={rp} x={480} y={78} cx={560} cy={100}><FormTag c={c} size={tagS} /></At>
        : <At rp={rp} x={64} y={164} cx={200} cy={184}><FormTag c={c} size={tagFit(c, AR_COVER.x - 40 - 64, 24)} /></At>}
      {/* 一大行描边贴纸字 + 几颗星 */}
      <At rp={rp} x={70} y={290 - tS * .62} cx={70 + titleW / 2} cy={290} k={1.1}><StickerText text={c.main} size={tS} fill={V.g} ring={V.cream} outer={V.g} /></At>
      {c.sub && <At rp={rp} x={84} y={300 + tS * .55} cx={300} cy={320 + tS * .55}><Txt size={fit(c.sub, titleW, 32, 20)} color={V.g} w={600}>{c.sub}</Txt></At>}
      <Star x={tagIn ? 84 : titleW + 50} y={tagIn ? 196 : 150} s={34} />
      <Star x={titleW + 40} y={212} s={24} color={V.mid} />
      <Star x={titleW + 20} y={380} s={38} />
      <Star x={120} y={420} s={22} color={V.mid} />
      <CoverWin c={c} {...AR_COVER} rp={rp} frame={8} />
      <CredRow c={c} x={70} y={502} maxW={PX - 150} rp={rp} max={30} />
      <At rp={rp} x={70} y={548} cx={250} cy={556}><Cap size={15} color={V.deep}>叶间游戏厅·凭票兑奖·撕下的半票留作纪念</Cap></At>
      {/* 半票 */}
      <At rp={rp} x={PX + 60} y={66} cx={PX + 130} cy={90}><Txt size={40} ls={.2}>彩票</Txt></At>
      <At rp={rp} x={PX + 62} y={118} cx={PX + 130} cy={126}><Cap size={15}>TICKET</Cap></At>
      <BigNo c={c} x={PX + 54} y={162} size={118} rp={rp} no={no} stack />
      <At rp={rp} x={PX + 62} y={322} cx={PX + 130} cy={336}><Txt size={30} color={V.ink}>× 1 张</Txt></At>
      <At rp={rp} x={PX + 62} y={368} cx={PX + 130} cy={376}><Cap size={14} color={V.deep}>{`N ${String(no).padStart(6, '0')}`}</Cap></At>
      <Seal c={c} k={KINDS.arcade} sd={sd} seal={seal} />
    </>
  );
};

const [AR_MAIN, AR_STUB] = arcadePaths(AR.TW, AR.TH, AR.PX);
const [SH_MAIN, SH_STUB] = perfPaths(SH.TW, SH.TH, SH.PX);
const [FI_MAIN, FI_STUB] = perfPaths(FI.TW, FI.TH, FI.PX);

export const KINDS: Record<KindId, Kind> = {
  scenic: {id: 'scenic', name: '景区门票', TW: S_TW, TH: S_TH, PX: S_PX, X0: S_X0, Y0: S_Y0, cover: {x: 272, y: 58, w: 1024, h: 576}, seal: {x: S_PX + 40, y: 535}, main: S_MAIN, stub: S_STUB, Face: TicketFace},
  show: {id: 'show', name: '演出票', ...SH, X0: 120, Y0: (1080 - SH.TH) / 2, cover: SH_COVER, seal: {x: SH.PX + 30, y: 398}, main: SH_MAIN, stub: SH_STUB, Face: ShowFace},
  film: {id: 'film', name: '电影票', ...FI, X0: 190, Y0: (1080 - FI.TH) / 2, cover: FI_COVER, seal: {x: FI.PX + 36, y: 530}, main: FI_MAIN, stub: FI_STUB, Face: FilmFace},
  arcade: {id: 'arcade', name: '游戏厅彩票', ...AR, X0: 120, Y0: (1080 - AR.TH) / 2, cover: AR_COVER, seal: {x: AR.PX + 30, y: 478}, main: AR_MAIN, stub: AR_STUB, Face: ArcadeFace},
};

/** 一张票（正券 + 副券，各带影子）。stubTf = 副券的变换（撕的时候用）；serial 只给彩票用（连条里前面几张的流水号） */
export const KindBody: React.FC<FaceProps & {k: Kind; stubTf?: string; hideStub?: boolean; sheen?: React.ReactNode}> = ({k, stubTf = '', hideStub = false, sheen, ...p}) => {
  const piece = (path: string, tf: string, origin: string, shadow: boolean) => (
    <div style={{position: 'absolute', inset: 0, transform: tf, transformOrigin: origin}}>
      {shadow
        ? <svg width={k.TW} height={k.TH} style={{position: 'absolute', left: -12, top: 16, overflow: 'visible'}}><path d={path} fill={V.deep} opacity={.42} /></svg>
        : <div style={{position: 'absolute', inset: 0, clipPath: `path('${path}')`}}><k.Face {...p} />{sheen}</div>}
    </div>
  );
  const so = `${k.PX}px ${k.TH}px`;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: k.TW, height: k.TH}}>
      {piece(k.main, '', '0 0', true)}
      {!hideStub && piece(k.stub, stubTf, so, true)}
      {piece(k.main, '', '0 0', false)}
      {!hideStub && piece(k.stub, stubTf, so, false)}
    </div>
  );
};

/** 只画副券（局部坐标：左上角是打孔线顶端）；dashed = 还没检的空位，只画虚线外形 */
export const KindStub: React.FC<FaceProps & {k: Kind; dashed?: boolean}> = ({k, dashed, ...p}) => (
  <div style={{position: 'relative', width: k.TW - k.PX, height: k.TH}}>
    {dashed ? (
      <svg width={k.TW - k.PX} height={k.TH} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
        <path d={k.stub} transform={`translate(${-k.PX} 0)`} fill="none" stroke={V.light} strokeWidth={5} strokeDasharray="16 12" opacity={.5} />
      </svg>
    ) : (
      <>
        <svg width={k.TW - k.PX} height={k.TH} style={{position: 'absolute', left: -10, top: 14, overflow: 'visible'}}><path d={k.stub} transform={`translate(${-k.PX} 0)`} fill={V.deep} opacity={.42} /></svg>
        <div style={{position: 'absolute', left: -k.PX, top: 0, width: k.TW, height: k.TH, clipPath: `path('${k.stub}')`}}><k.Face {...p} /></div>
      </>
    )}
  </div>
);
