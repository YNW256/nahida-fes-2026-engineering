// 旅行包装（10-24）·报幕卡跟着每一章的交通工具出票。一个节目一种实物，每种照一个最常见的真实版本照搬版式：
//   夙愿            邀请函：卡片 + 丝带 + 火漆印（地球寄给纳西妲的生日会邀请）
//   还是纳西妲最可爱  动车票：2008–2024 年的蓝色磁介质票（四边半圆缺口，红字流水号，「始发站 —车次→ 终到站」带拼音）
//   蜜糖的曲调       登机牌：华航 CI0101 那种 ATB（左边一块机读码、关键字段压在浅色底上、副联在右）
//   十里花入梦       老式硬板火车票：1983 年北京铁路局的车票（竖版：路局、车票、红字号码、席别、「北京 —— 南京」、限乘日期、开点、记事，左下贴卧铺签）
//   我不曾忘记       新安江客船票：轮船公司客票（自 X 至 X、船名、舱位、座号、开航；右边副券）
// 统一的映射：票是「从这一站出发，开往这个节目」——终到站 / 目的地 = 节目名（全票最大的字），出发站 = 这一站；旅客是纳西妲。
// 四种票留下来的共用零件照旧：封面窗（推进它接节目）、带形式图标的形式签、地标章、副券上的大序号；票上只用条形码和数字，不放像二维码的东西。
import React from 'react';
import {Barcode, Cap, Clover, Txt, V, prog} from '../../travel/kit';
import {bez} from '../../lib/motion';
import {RippleSrc} from '../../travel/Security';
import {CN_NUM, CardInfo, pad2} from './data';
import {Ground, leafD, measure, perfPaths} from './parts';
import {At, BigNo, CARD_SHADOW, CoverWin, CredBlock, CredFit, CredRow, FaceProps, FormTag, GAP, Lab, PAD, TY, WARM, fit, station, tagFit} from './Kinds';
import {ORDER, ShapedStamp} from './stamps';
import {TicketFace} from './Baomu';
import {MAIN as S_MAIN, PX as S_PX, STUB as S_STUB, TH as S_TH, TW as S_TW, X0 as S_X0, Y0 as S_Y0} from './ScenicTicket';

export type RideId = 'invite' | 'crh' | 'board' | 'hard' | 'boat' | 'metro' | 'scenic' | 'cable' | 'bagtag' | 'berth' | 'meal' | 'stamps';
/** 01_分章方案 第三节：节目 → 报幕卡用哪种实物 */
export const RIDE_OF: Record<string, RideId> = {
  // 10-25 新顺序（08_新顺序镜头表）：城里的单品用这座城本地的卡，路上的单品用这段路的交通票
  suyuan: 'invite',
  'item-shuangfen': 'metro', 'pend-doudou': 'crh',                   // 北京：地铁单程票；北京→重庆 高铁
  'item-zuikeai': 'cable', 'item-xukong': 'boat',                    // 重庆：长江索道；重庆→上海 长江游船
  'item-mitang': 'meal', 'item-huayushu': 'scenic', 'item-huashenyinyou': 'hard',   // 上海：小吃店小票、景区门票；上海→成都 绿皮
  'item-yiqiannian': 'berth', 'item-hongshi': 'board',               // 成都：卧铺换票牌；成都→黄山 飞机
  'item-renshimao': 'stamps',                                        // 黄山：集章卡
};
export const rideOf = (c: CardInfo): RideId => RIDE_OF[c.id] ?? 'crh';

export type RideFace = React.FC<FaceProps & {tint?: boolean}>;
export type Ride = {
  id: RideId; name: string;
  TW: number; TH: number; PX: number;                 // PX = 打孔线；没有副券的票 PX = TW
  X0: number; Y0: number;
  cover: {x: number; y: number; w: number; h: number};
  seal: {x: number; y: number; type: 'landmark' | 'wax' | 'own'; w?: number};   // own = 票面自己画章（沿用的景区门票）
  main: string; stub: string | null;
  Face: RideFace;
  Back?: React.FC<{c: CardInfo; f: number; tint?: boolean}>;   // 票后面、跟着票一起动的东西（邀请函的信封）
  tinted: boolean;                                    // 有没有带本色的版本
  warm?: boolean;                                     // false = 章不用暖色（卡本身就是暖色焦点的时候）
};

/** 本色点缀：真实物件本来靠颜色区分的（动车蓝票、船票的水、硬板票的红字号码）。大面积仍是三档绿 */
/** 章的颜色：每张卡唯一的暖色焦点（00_共用规范的暖灯色压深一点，奶白纸上才看得出） */
const SEAL_INK = '#e0b53c';
const TINT = {blue: '#7fb2d9', blueL: '#d6e8f5', blueC: '#e6f0f8', red: '#d2524a', water: '#8cc3e0', waterL: '#d4eaf5', pink: '#efd3d0'};

/** 10-25 定的路线和车次（今晚打磨_总说明，三个会话一致；1027 彩蛋只放在 G1027） */
const ROUTE = {
  crh: {from: '北京西', fromPy: 'Beijingxi', to: '重庆西', toPy: 'Chongqingxi', no: 'G1027'},
  boat: {from: '重庆朝天门', to: '上海十六铺', name: '旅叶知微号'},
  hard: {from: '上海', to: '成都', no: 'K27', kind: '硬座快速'},
  board: {from: '成都', fromCode: 'CTU', to: '黄山', toCode: 'TXN', no: 'NH05'},
  meal: {shop: '老上海小吃', sub: '第三站·上海'},
};

const STN: Record<string, string> = {重庆: '重庆北', 成都: '成都东', 北京: '北京西', 上海: '上海', 黄山: '黄山北', 须弥: '须弥'};
const PY: Record<string, string> = {重庆北: 'Chongqingbei', 成都东: 'Chengdudong', 北京西: 'Beijingxi', 上海: 'Shanghai', 黄山北: 'Huangshanbei'};
/** 节目名的拼音（照蓝票：终到站下面一行拼音） */
const TITLE_PY: Record<string, string> = {'item-zuikeai': "Haishi Naxida Zuike'ai"};

/** 圆角矩形 + 左右两边各两个半圆缺口（蓝票的外形） */
const notchCard = (W: number, H: number, R = 44, NR = 20, ys = [.28, .72]) => {
  const [Y1, Y2] = ys.map((k) => H * k);
  return `M${R},0 H${W - R} A${R},${R} 0 0 1 ${W},${R} V${Y1 - NR} A${NR},${NR} 0 0 0 ${W},${Y1 + NR} V${Y2 - NR} A${NR},${NR} 0 0 0 ${W},${Y2 + NR} V${H - R} A${R},${R} 0 0 1 ${W - R},${H}`
    + ` H${R} A${R},${R} 0 0 1 0,${H - R} V${Y2 + NR} A${NR},${NR} 0 0 0 0,${Y2 - NR} V${Y1 + NR} A${NR},${NR} 0 0 0 0,${Y1 - NR} V${R} A${R},${R} 0 0 1 ${R},0 Z`;
};
const roundRect = (W: number, H: number, R: number) => `M${R},0 H${W - R} A${R},${R} 0 0 1 ${W},${R} V${H - R} A${R},${R} 0 0 1 ${W - R},${H} H${R} A${R},${R} 0 0 1 0,${H - R} V${R} A${R},${R} 0 0 1 ${R},0 Z`;

/** 一行「小标签 + 值」 */
const Field: React.FC<{rp?: RippleSrc; x: number; y: number; label: string; value: React.ReactNode; size?: number; lab?: number; color?: string}> = ({rp, x, y, label, value, size = 36, lab = 26, color = V.g}) => (
  <At rp={rp} x={x} y={y} cx={x + 100} cy={y + size / 2}>
    <div style={{display: 'flex', alignItems: 'baseline', gap: 12}}><Txt size={lab} color={color} w={600}>{label}</Txt>{typeof value === 'string' ? <Txt size={size} color={V.ink}>{value}</Txt> : value}</div>
  </At>
);

/** 署名一人一行（职位小字 + 名字），名字放不下就缩字（最小 20） */
const CredLines: React.FC<{c: CardInfo; x: number; y: number; lh: number; maxW: number; rp?: RippleSrc; max?: number}> = ({c, x, y, lh, maxW, rp, max = 26}) => (
  <>
    {c.credits.map(([r, n], i) => {
      const rw = measure(r, 18, 600) * 1.18 + 10, ns = Math.max(20, Math.min(max, Math.floor((maxW - rw) / (measure(n, 100) / 100))));
      return (
        <At key={r} rp={rp} x={x} y={y + i * lh} cx={x + 100} cy={y + i * lh + 12}>
          <div style={{display: 'flex', alignItems: 'baseline', gap: 10}}><Cap size={18}>{r}</Cap><Txt size={ns} color={n === '待补' ? V.shadow : V.ink}>{n}</Txt></div>
        </At>
      );
    })}
  </>
);

// ───────── 10-25 模板的几样共用零件 ─────────
/** 带副券的票统一的大小：宽 1440（画宽 75%），高 720，打孔线在 1080 */
const SW = 1440, SH = 720, SPX = 1080;
/** 卡头色带：深绿（和底的主绿分开） */
const Band: React.FC<{x?: number; w: number; h?: number}> = ({x = 0, w, h = 100}) => <div style={{position: 'absolute', left: x, top: 0, width: w, height: h, background: V.deep}} />;
/** 节目名一行（一档）；sub = 括号里的副标题，跟在后面小一档 */
const Title: React.FC<{c: CardInfo; x: number; y: number; size: number; rp?: RippleSrc; color?: string; sub?: boolean}> = ({c, x, y, size, rp, color = V.ink, sub}) => (
  <At rp={rp} x={x - 4} y={y} cx={x + 260} cy={y + size * .5} k={1.15}>
    <div style={{display: 'flex', alignItems: 'baseline', gap: 18}}>
      <Txt size={size} color={color}>{c.main}</Txt>
      {sub && c.sub && <Txt size={TY.val} color={color} w={600}>{`（${c.sub}）`}</Txt>}
    </div>
  </At>
);
/** 副券上的节目编号：大号、浅色，不抢节目名 */
const StubNo: React.FC<{c: CardInfo; x: number; y: number; rp?: RippleSrc; size?: number; label?: string}> = ({c, x, y, rp, size = 128, label}) => (
  <At rp={rp} x={x} y={y} cx={x + size * .6} cy={y + size * .4} k={.8}>
    {label && <div style={{marginBottom: 14}}><Lab>{label}</Lab></div>}
    <Txt size={size} color={V.mid} ls={-.02} style={{lineHeight: .82}}>{pad2(c.no)}</Txt>
  </At>
);
/** 副券：站名（三档）+ 条码，贴着副券底边 */
const StubFoot: React.FC<{c: CardInfo; x: number; w: number; rp?: RippleSrc; th?: number}> = ({c, x, w, rp, th = SH}) => (
  <>
    <At rp={rp} x={x} y={th - PAD.y - 56 - 28 - TY.val} cx={x + 100} cy={th - 140}><Txt size={TY.val} color={V.ink}>{station(c)}</Txt></At>
    <div style={{position: 'absolute', left: x, top: th - PAD.y - 56}}><Barcode w={w} h={56} color={V.ink} /></div>
  </>
);


// ═════════ 景区门票（上海外滩；10-25 按模板重排，替掉沿用的打磨版） ═════════
// 原票：横版，一大张风景照占正券，景区名、票种印在照片旁边；右边副券（编号、条码）。
// 巧思：外滩是老上海的样子，正券四角各一枚装饰艺术风的扇形角花，一圈细线框；风景照（封面窗）放左边、最大。
const SC2 = {TW: SW, TH: 660, PX: 1140};
const SN_COVER = {x: 80, y: 80, w: 520, h: 293};
const Fan: React.FC<{x: number; y: number; rot: number}> = ({x, y, rot}) => (
  <svg width={60} height={60} viewBox="0 0 60 60" style={{position: 'absolute', left: x - 30, top: y - 30, transform: `rotate(${rot}deg)`}}>
    <path d="M6,6 L54,6 A48,48 0 0 1 6,54 Z" fill={V.light} />
    {[0, 1, 2, 3, 4].map((i) => { const a = (i / 4) * Math.PI / 2; return <path key={i} d={`M6,6 L${6 + 44 * Math.cos(a)},${6 + 44 * Math.sin(a)}`} stroke={V.g} strokeWidth={2.5} />; })}
    <path d="M6,6 L54,6 A48,48 0 0 1 6,54 Z" fill="none" stroke={V.g} strokeWidth={3} />
  </svg>
);
const ScenicFace: RideFace = ({c, rp}) => {
  const {TW, PX} = SC2, RX = SN_COVER.x + SN_COVER.w + GAP.out, RW = PX - 80 - RX;
  const tS = fit(c.main, RW, TY.title, TY.titleMin);
  const yTitle = SN_COVER.y + TY.head + GAP.out;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <div style={{position: 'absolute', left: 30, top: 30, width: PX - 60, height: SC2.TH - 60, border: `3px solid ${V.deep}`, borderRadius: 6, boxSizing: 'border-box'}} />
      <Fan x={44} y={44} rot={0} /><Fan x={PX - 44} y={44} rot={90} /><Fan x={PX - 44} y={SC2.TH - 44} rot={180} /><Fan x={44} y={SC2.TH - 44} rot={270} />
      <CoverWin c={c} {...SN_COVER} rp={rp} frame={0} />
      <At rp={rp} x={RX} y={SN_COVER.y} cx={RX + 100} cy={SN_COVER.y + 26}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 14}}><Txt size={TY.head} color={V.deep} ls={.1}>外滩</Txt><Lab>THE BUND</Lab></div>
      </At>
      <Title c={c} x={RX} y={yTitle} size={tS} rp={rp} />
      {c.sub && <At rp={rp} x={RX} y={yTitle + tS + 20} cx={RX + 100} cy={yTitle + tS + 36}><Txt size={TY.val} color={V.ink} w={600}>{c.sub}</Txt></At>}
      {/* 副标题里已经有形式（「纳西妲原摄」），就不再挂形式签（一个信息只说一次） */}
      {!(c.sub && c.sub.includes(c.form)) && <At rp={rp} x={RX} y={yTitle + tS + 24 + (c.sub ? TY.val + 24 : 0)} cx={RX + 100} cy={yTitle + tS + 60}><FormTag c={c} size={tagFit(c, RW, 26)} /></At>}
      <CredFit c={c} x={SN_COVER.x} y={SN_COVER.y + SN_COVER.h + 40} w={760} h={SC2.TH - 80 - SN_COVER.y - SN_COVER.h - 40} rp={rp} />
      <At rp={rp} x={PX + 44} y={PAD.y} cx={PX + 110} cy={PAD.y + 18}><Txt size={TY.val} color={V.g} ls={.3}>副券</Txt></At>
      <StubNo c={c} x={PX + 44} y={PAD.y + TY.val + 52} rp={rp} label="NO." />
      <StubFoot c={c} x={PX + 44} w={TW - PX - 88} rp={rp} th={SC2.TH} />
    </>
  );
};

// ═════════ 高铁票（2008–2024 年的蓝色磁介质票；10-25 按模板重排） ═════════
// 原票自上而下：红字流水号 / 「始发站 —车次→ 终到站」带拼音 / 日期车厢座号 / 票价席别 / 身份证姓名 / 虚线框 / 右下二维码。
// 留下认票的几样：红字号、站名—车次→站名、车厢座号；节目名是全票最大的一行；二维码的位置是封面窗。删：票价、限乘、虚线框、售票站、长流水号。
const CRH = {TW: 1344, TH: 840};
const CRH_COVER = {x: 1344 - PAD.x - 600, y: 840 - PAD.y - 338, w: 600, h: 338};
const CrhFace: RideFace = ({c, rp, tint}) => {
  const {TW} = CRH, L = PAD.x, R = ROUTE.crh;
  // 节目名占卡宽 1/3–2/3（审查 10-25：MinecraftDa's travel 一行占了 85%）：一行放不进 60% 就在最后一个空格处断成两行
  const TMAX = TW * .6, one = fit(c.main, TMAX, TY.title, TY.titleMin);
  const sp = c.main.lastIndexOf(' ');
  const lines = measure(c.main, one) > TMAX + 1 && sp > 0 ? [c.main.slice(0, sp), c.main.slice(sp + 1)] : [c.main];
  const tS = lines.length > 1 ? Math.min(...lines.map((l) => fit(l, TMAX, 120, 80))) : one;
  const tH = lines.length * tS * 1.04;
  const yRoute = 108, yTitle = 296, yInfo = yTitle + tH + 44;
  const stn = (x: number, name: string, py: string) => (
    <At rp={rp} x={x} y={yRoute} cx={x + 90} cy={yRoute + 30}>
      <div style={{display: 'flex', alignItems: 'baseline', gap: 6}}><Txt size={TY.head} color={V.ink}>{name}</Txt><Txt size={30} color={V.ink}>站</Txt></div>
      <div style={{marginTop: 12}}><Txt size={TY.lab} color={V.deep} w={600} ls={.04}>{py}</Txt></div>
    </At>
  );
  const w1 = measure(R.from, TY.head) + 36 + 30;
  const ax = L + w1 + 36, AW = 200;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: tint ? TINT.blueC : V.cream}} />
      <At rp={rp} x={L} y={PAD.y} cx={L + 80} cy={PAD.y + 14}><Txt size={30} color={tint ? TINT.red : V.deep} ls={.08}>{`E${pad2(c.station)}${pad2(c.no)}`}</Txt></At>
      {stn(L, R.from, R.fromPy)}
      <At rp={rp} x={ax} y={yRoute - 8} cx={ax + AW / 2} cy={yRoute + 20}>
        <div style={{width: AW, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10}}>
          <Txt size={TY.val} color={V.ink}>{`${R.no}次`}</Txt>
          <svg width={AW} height={20} style={{overflow: 'visible'}}><path d={`M2,10 H${AW - 12} M${AW - 24},2 L${AW - 6},10`} stroke={V.ink} strokeWidth={4} fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
        </div>
      </At>
      {stn(ax + AW + 36, R.to, R.toPy)}
      <At rp={rp} x={L - 4} y={yTitle} cx={L + 300} cy={yTitle + tH * .5} k={1.15}>{lines.map((l) => <Txt key={l} size={tS} color={V.ink} style={{lineHeight: 1.04}}>{l}</Txt>)}</At>
      <At rp={rp} x={L} y={yInfo} cx={L + 160} cy={yInfo + 18}>
        <div style={{display: 'flex', alignItems: 'center', gap: 28}}>
          <Txt size={TY.val} color={V.ink}>{`${pad2(c.station)}车${pad2(c.no)}号`}</Txt>
          <Txt size={TY.val} color={V.ink}>二等座</Txt>
          <FormTag c={c} size={tagFit(c, CRH_COVER.x - 48 - L - 330, 26)} />
        </div>
      </At>
      <CredFit c={c} x={L} y={yInfo + TY.val + GAP.out} w={CRH_COVER.x - GAP.out - L} h={CRH.TH - PAD.y - (yInfo + TY.val + GAP.out)} rp={rp} />
      <CoverWin c={c} {...CRH_COVER} rp={rp} frame={0} />
    </>
  );
};

// ═════════ 登机牌（ATB 登机牌；10-25 按模板重排） ═════════
// 原票：上缘航司色带；大字「始发 → 目的地」三字码；旅客、航班、日期、登机时间、登机口、座位一格格；左边机读码；右边副联。
// 留：色带、三字码路线、航班和登机口两格、副联座位；删：旅客、日期、登机时间、左边竖条码。节目名另起一行最大。
const BD = {TW: SW, TH: SH, PX: SPX};
const BD_COVER = {x: SPX - 96 - 440, y: SH - PAD.y - 248, w: 440, h: 248};
const BoardFace: RideFace = ({c, rp}) => {
  const {PX} = BD, L = PAD.x, R = ROUTE.board;
  const tS = fit(c.main, PX - L * 2, 130, TY.titleMin);
  const yRoute = 100 + 40, yTitle = yRoute + TY.head + 40;
  const city = (x: number, name: string, code: string) => (
    <div style={{display: 'flex', alignItems: 'baseline', gap: 12}}><Txt size={TY.head} color={V.ink}>{name}</Txt><Txt size={TY.val} color={V.g} ls={.06}>{code}</Txt></div>
  );
  const cell = (label: string, value: string) => (
    <div><Lab>{label}</Lab><div style={{marginTop: GAP.in}}><Txt size={TY.val} color={V.ink}>{value}</Txt></div></div>
  );
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <Band w={PX - 2} /><Band x={PX + 2} w={SW - PX} />
      <At rp={rp} x={L} y={30} cx={L + 120} cy={50}>
        <div style={{display: 'flex', alignItems: 'center', gap: 14}}><Clover s={44} color={V.cream} /><Txt size={40} color={V.cream} ls={.12}>叶间航空</Txt></div>
      </At>
      <At rp={rp} x={PX - L - 320} y={40} cx={PX - L - 160} cy={50}><div style={{width: 320, textAlign: 'right'}}><Lab color={V.light}>登机牌 BOARDING PASS</Lab></div></At>
      <At rp={rp} x={PX + 44} y={30} cx={PX + 110} cy={50}><Txt size={40} color={V.cream} ls={.3}>副联</Txt></At>
      {/* 路线：始发 ✈ 目的地 */}
      <At rp={rp} x={L} y={yRoute} cx={L + 200} cy={yRoute + 26}>
        <div style={{display: 'flex', alignItems: 'center', gap: 28}}>
          {city(L, R.from, R.fromCode)}
          <svg width={70} height={26} viewBox="0 0 70 26" style={{overflow: 'visible'}}><path d="M2,13 H60 M48,4 L64,13 L48,22" stroke={V.ink} strokeWidth={4} fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
          {city(L, R.to, R.toCode)}
        </div>
      </At>
      <Title c={c} x={L} y={yTitle} size={tS} rp={rp} />
      {/* 形式签跟在节目名后面（放得下才放；放不下就放到节目名上面那行的末尾） */}
      {L + measure(c.main, tS) + 40 + 220 < PX - PAD.x
        ? <At rp={rp} x={L + measure(c.main, tS) + 40} y={yTitle + tS - 52} cx={L + measure(c.main, tS) + 140} cy={yTitle + tS - 30}><FormTag c={c} size={26} /></At>
        : <At rp={rp} x={PX - PAD.x - 260} y={yRoute + 6} cx={PX - PAD.x - 130} cy={yRoute + 26}><FormTag c={c} size={24} /></At>}
      {/* 航班、登机口两格挪到路线那一行的右边（左下整块给署名） */}
      <At rp={rp} x={PX - PAD.x - 370} y={yRoute - 14} cx={PX - PAD.x - 200} cy={yRoute + 20}>
        <div style={{display: 'flex', gap: 56, alignItems: 'flex-start'}}>{cell('航班 FLIGHT', R.no)}{cell('登机口 GATE', pad2(c.station))}</div>
      </At>
      <CredFit c={c} x={L} y={BD_COVER.y} w={BD_COVER.x - GAP.out - L} h={SH - PAD.y - BD_COVER.y} rp={rp} max={30} />
      <CoverWin c={c} {...BD_COVER} rp={rp} frame={0} />
      {/* 副联：座位（= 节目编号）、站、条码 */}
      <StubNo c={c} x={PX + 44} y={100 + 40} rp={rp} label="座位 SEAT" />
      <StubFoot c={c} x={PX + 44} w={SW - PX - 88} rp={rp} />
    </>
  );
};

// ═════════ 硬板火车票（Edmondson 卡片票，横版 57 × 30；10-25 按模板重排） ═════════
// 原票：路局 + 「车票」、右上红字号码；中间一大行「上海 → 成都」；席别、票价；限乘日期、有效期。
// 留：路局、车票、红字号码、路线、席别；删：限乘日期、有效期、开点、站售（四行）和卧铺签。节目名另起一行，是全票最大的字。
const HD = {TW: 1380, TH: 726};
const HD_COVER = {x: 1380 - PAD.x - 580, y: 150, w: 580, h: 326};
const HardFace: RideFace = ({c, rp, tint}) => {
  const {TW, TH} = HD, L = PAD.x, R = ROUTE.hard;
  const colW = HD_COVER.x - GAP.out - L;
  const red = tint ? TINT.red : V.deep;
  const tS = fit(c.main, colW, TY.title, TY.titleMin);
  const yRoute = HD_COVER.y, yTitle = yRoute + TY.head + 40, yTag = yTitle + tS + 32;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      {/* 硬卡片的样子（审查 10-25：改成横卡以后认不出是硬板票）：一圈细内框（厚卡的压边）+ 右上一个检票钳打的圆孔（外形里挖掉）+ 抬头里那句「限乘当日当次车」 */}
      <div style={{position: 'absolute', inset: 18, border: `2px solid ${V.mid}`, borderRadius: 8}} />
      {/* 抬头一行：路局·车票（左）、红字号码（右） */}
      <At rp={rp} x={L} y={PAD.y} cx={L + 120} cy={PAD.y + 18}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 26}}><Txt size={TY.val} color={V.g} ls={.12}>叶间铁路局</Txt><Txt size={TY.val} color={V.ink} ls={.6}>车票</Txt><Txt size={28} color={V.deep} w={600} style={{marginLeft: 30}}>限乘当日当次车</Txt></div>
      </At>
      <At rp={rp} x={TW - L - 300} y={PAD.y} cx={TW - L - 100} cy={PAD.y + 18}><div style={{width: 300, textAlign: 'right'}}><Txt size={TY.val} color={red} ls={.1}>{`0${pad2(c.station)}${pad2(c.no)}`}</Txt></div></At>
      {/* 路线 */}
      <At rp={rp} x={L} y={yRoute} cx={L + 160} cy={yRoute + 26}>
        <div style={{display: 'flex', alignItems: 'center', gap: 22}}>
          <Txt size={TY.head} color={V.ink} ls={.3}>{R.from}</Txt>
          <svg width={110} height={20} style={{overflow: 'visible'}}><path d="M2,10 H102 M90,2 L106,10" stroke={V.ink} strokeWidth={4} fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
          <Txt size={TY.head} color={V.ink} ls={.3}>{R.to}</Txt>
        </div>
      </At>
      <At rp={rp} x={L - 4} y={yTitle} cx={L + 260} cy={yTitle + tS * .5} k={1.15}><Txt size={tS} color={V.ink}>{c.main}</Txt></At>
      <At rp={rp} x={L} y={yTag} cx={L + 160} cy={yTag + 18}>
        <div style={{display: 'flex', alignItems: 'center', gap: 24}}><Txt size={TY.val} color={V.ink} ls={.12}>{`${R.no}次　${R.kind}`}</Txt><FormTag c={c} size={tagFit(c, colW - 200, 26)} /></div>
      </At>
      {/* 底下一组：署名 */}
      {/* 署名区放宽到章左边（封面窗下沿在这一区上面），九人接力那一行也能到 24 号以上 */}
      <CredFit c={c} x={L} y={yTag + 44 + 40} w={1196 - 75 - 32 - L} h={TH - PAD.y - (yTag + 44 + 40)} rp={rp} align="bottom" max={30} />
      <CoverWin c={c} {...HD_COVER} rp={rp} frame={0} />
    </>
  );
};

// ═════════ 长江游船船票（轮船公司客票；10-25 按模板重排） ═════════
// 原票：公司名 + 「客船票」；「自 ×× 至 ××」；船名、舱位；右边副券。
// 巧思：封面窗做成舷窗（圆角大、框厚）；整张票底下一条江水（这张的大形），一直流到副券。
const BT = {TW: SW, TH: SH, PX: SPX};
const BT_COVER = {x: SPX - PAD.x - 440, y: 150, w: 440, h: 248};
const BoatFace: RideFace = ({c, f, rp, tint}) => {
  const {TW, TH, PX} = BT, L = PAD.x, R = ROUTE.boat, colW = BT_COVER.x - GAP.out - 12 - L;
  const tS = fit(c.main, colW, 120, 80);
  const water = tint ? TINT.water : V.mid, waterL = tint ? TINT.waterL : V.light;
  const wave = (y: number, amp: number, per: number, ph: number) => {
    let d = `M-20,${y}`;
    for (let x = -20; x <= TW + 20; x += 12) d += ` L${x},${(y + amp * Math.sin((x / per) * Math.PI * 2 + ph + f * .03)).toFixed(1)}`;
    return d + ` L${TW + 20},${TH + 20} L-20,${TH + 20} Z`;
  };
  const yRoute = 120, yTitle = yRoute + TY.head * 2 + GAP.in + 40, yCred = Math.max(BT_COVER.y + BT_COVER.h, yTitle + tS) + GAP.out;
  const word = (s: string) => <Txt size={TY.val} color={V.g} w={600}>{s}</Txt>;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <svg width={TW} height={TH} style={{position: 'absolute', left: 0, top: 0}}>
        <path d={wave(TH - 92, 8, 300, 0)} fill={waterL} />
        <path d={wave(TH - 56, 7, 210, 1.7)} fill={water} />
      </svg>
      <At rp={rp} x={L} y={PAD.y} cx={L + 140} cy={PAD.y + 18}>
        <div style={{display: 'flex', alignItems: 'center', gap: 14}}><Clover s={40} color={V.g} /><Txt size={40} color={V.g} ls={.12}>叶间航运</Txt><Txt size={TY.val} color={V.ink} ls={.3} style={{marginLeft: 10}}>客船票</Txt></div>
      </At>
      {/* 船名放到抬头右边（原票船名也印在抬头一带），给下面的署名让出整块地方 */}
      <At rp={rp} x={PX - L - 320} y={PAD.y + 4} cx={PX - L - 160} cy={PAD.y + 20}><div style={{width: 320, display: 'flex', justifyContent: 'flex-end', alignItems: 'baseline', gap: 14}}><Lab>船名</Lab><Txt size={TY.val} color={V.ink}>{R.name}</Txt></div></At>
      <At rp={rp} x={PX + 44} y={PAD.y} cx={PX + 110} cy={PAD.y + 18}><Txt size={TY.val} color={V.g} ls={.3}>副券</Txt></At>
      <At rp={rp} x={L} y={yRoute} cx={L + 200} cy={yRoute + 26}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 14}}>{word('自')}<Txt size={TY.head} color={V.ink}>{R.from}</Txt></div>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 14, marginTop: GAP.in}}>{word('至')}<Txt size={TY.head} color={V.ink}>{R.to}</Txt><div style={{marginLeft: 18, alignSelf: 'center'}}><FormTag c={c} size={tagFit(c, 150, 24)} /></div></div>
      </At>
      <Title c={c} x={L} y={yTitle} size={tS} rp={rp} sub />
      <CredFit c={c} x={L} y={yCred} w={PX - L * 2 - 90} h={TH - 104 - yCred} rp={rp} max={30} />
      {/* 舷窗：厚框、大圆角 */}
      <div style={{position: 'absolute', left: BT_COVER.x - 16, top: BT_COVER.y - 16, width: BT_COVER.w + 32, height: BT_COVER.h + 32, borderRadius: 140, background: V.deep}} />
      <div style={{position: 'absolute', left: BT_COVER.x - 6, top: BT_COVER.y - 6, width: BT_COVER.w + 12, height: BT_COVER.h + 12, borderRadius: 130, border: `3px solid ${V.g}`, boxSizing: 'border-box'}} />
      <div style={{position: 'absolute', left: BT_COVER.x, top: BT_COVER.y, width: BT_COVER.w, height: BT_COVER.h, borderRadius: 124, overflow: 'hidden'}}><CoverWin c={c} x={0} y={0} w={BT_COVER.w} h={BT_COVER.h} rp={rp} frame={0} /></div>
      <StubNo c={c} x={PX + 44} y={PAD.y + TY.val + 52} rp={rp} label="座号 SEAT" />
      <At rp={rp} x={PX + 44} y={300} cx={PX + 100} cy={316}><Txt size={TY.val} color={V.ink}>{station(c)}</Txt></At>
      <div style={{position: 'absolute', left: PX + 44, top: 362}}><Barcode w={TW - PX - 88} h={56} color={V.ink} /></div>
    </>
  );
};

// ═════════ 邀请函（卡片 + 丝带 + 火漆印；10-25 按模板重排） ═════════
// 一圈单线框，四叶只留对角两枚；称呼、正文、落款压成一组；节目名最大；丝带改深绿（不和底同色），火漆印是暖色焦点。
const IV = {TW: 1380, TH: 780};
// 10-25 审查：丝带原来在卡宽 88% 处，右边只剩一条窄边、右下空一大块——改成竖着穿过两栏中间，左栏信、右栏封面和署名
const RIB = {x: 540, w: 64};
const IV_COVER = {x: 672, y: 92, w: 640, h: 360};
const InviteFace: RideFace = ({c, rp}) => {
  const {TW, TH} = IV, P = 92, colW = RIB.x - 28 - P;
  const tS = fit(c.main, colW, 190, 120);
  const line = (y: number, s: string, size = 30, color = V.ink) => <At rp={rp} x={P} y={y} cx={P + 200} cy={y + size / 2}><Txt size={size} color={color} w={size < 34 ? 600 : 700}>{s}</Txt></At>;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <div style={{position: 'absolute', inset: 30, border: `3px solid ${V.g}`, borderRadius: 6}} />
      {[[52, 52], [TW - 52, TH - 52]].map(([x, y]) => <div key={`${x}${y}`} style={{position: 'absolute', left: x - 14, top: y - 14}}><Clover s={28} color={V.g} /></div>)}
      <div style={{position: 'absolute', left: RIB.x, top: 0, width: RIB.w, height: TH, background: V.deep}} />
      <At rp={rp} x={P} y={92} cx={P + 120} cy={118}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 16}}><Txt size={TY.head} color={V.g} ls={.4}>邀请函</Txt><Lab>INVITATION</Lab></div>
      </At>
      {line(92 + TY.head + GAP.out, '致 须弥的纳西妲：', 36)}
      {line(92 + TY.head + GAP.out + 36 + 26, '十月二十七日，我们在地球')}
      {line(92 + TY.head + GAP.out + 36 + 26 + 46, '为你办一场生日会，诚邀你来。')}
      {line(92 + TY.head + GAP.out + 36 + 26 + 46 * 2 + 10, '第四届纳西妲生日会 敬邀', 28, V.deep)}
      <At rp={rp} x={P} y={TH - 92 - tS - 26 - 44} cx={P + 80} cy={TH - 92 - tS - 50}><FormTag c={c} size={26} /></At>
      <Title c={c} x={P} y={TH - 92 - tS} size={tS} rp={rp} />
      <CoverWin c={c} {...IV_COVER} rp={rp} frame={0} />
      <CredFit c={c} x={IV_COVER.x} y={IV_COVER.y + IV_COVER.h + 40} w={IV_COVER.w} h={TH - 92 - IV_COVER.y - IV_COVER.h - 40} rp={rp} />
    </>
  );
};

/** 火漆印：一滴压扁的蜡（边缘不规则）、一圈压痕、中间四叶印。d = 直径 */
export const WaxSeal: React.FC<{d: number; seed?: number}> = ({d, seed = 3}) => {
  const n = 22, r0 = d / 2;
  let path = '';
  for (let i = 0; i <= n; i++) {
    const a = (i / n) * Math.PI * 2, k = 1 + .05 * Math.sin(i * 2.7 + seed) + .035 * Math.sin(i * 5.3 + seed * 2);
    path += `${i ? 'L' : 'M'}${(r0 + Math.cos(a) * r0 * k * .96).toFixed(1)},${(r0 + Math.sin(a) * r0 * k * .96).toFixed(1)}`;
  }
  return (
    <div style={{position: 'relative', width: d, height: d}}>
      <svg width={d} height={d} style={{position: 'absolute', left: -6, top: 8, overflow: 'visible'}}><path d={path + 'Z'} fill={V.deep} opacity={.42} /></svg>
      <svg width={d} height={d} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
        <path d={path + 'Z'} fill={SEAL_INK} />
        <circle cx={r0} cy={r0} r={r0 * .7} fill="#d6a733" />
        <circle cx={r0} cy={r0} r={r0 * .7} fill="none" stroke="#b8892a" strokeWidth={d * .025} />
      </svg>
      <div style={{position: 'absolute', left: r0 - d * .27, top: r0 - d * .27}}><Clover s={d * .54} color="#b8892a" /></div>
    </div>
  );
};

// ═════════ 北京地铁单程票（卡片票：整面印图，左上路网标；10-25 按模板重排） ═════════
// 原票：上缘一条色带（路网标、运营方、「单程票」），票面大半是一张印图；出站时闸机回收。
// 留：色带、大印图（封面窗）、到达 + 节目名、线路；删：两行须知、流水号、16 号英文。
const MT = {TW: 1344, TH: 744};
const MT_COVER = {x: PAD.x, y: 120 + PAD.y, w: 720, h: 405};
const MetroFace: RideFace = ({c, rp}) => {
  const {TW, TH} = MT, RX = MT_COVER.x + MT_COVER.w + GAP.out, RW = TW - PAD.x - RX;
  const tS = fit(c.main, RW, TY.title, 80);
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <Band w={TW} h={120} />
      <At rp={rp} x={PAD.x} y={26} cx={260} cy={60}>
        <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
          <div style={{width: 68, height: 68, borderRadius: 34, background: V.cream, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><Clover s={46} color={V.deep} /></div>
          <div><Txt size={40} color={V.cream} ls={.08}>叶间轨道交通</Txt><div style={{marginTop: 8}}><Lab color={V.light}>BEIJING SUBWAY</Lab></div></div>
        </div>
      </At>
      <At rp={rp} x={TW - PAD.x - 240} y={42} cx={TW - 160} cy={60}><div style={{width: 240, textAlign: 'right'}}><Txt size={TY.val + 2} color={V.cream} ls={.3}>单程票</Txt></div></At>
      <CoverWin c={c} {...MT_COVER} rp={rp} frame={0} />
      <At rp={rp} x={RX} y={MT_COVER.y} cx={RX + 60} cy={MT_COVER.y + 10}><Lab>到达 TO</Lab></At>
      <Title c={c} x={RX} y={MT_COVER.y + TY.lab + GAP.in + 8} size={tS} rp={rp} />
      <At rp={rp} x={RX} y={MT_COVER.y + TY.lab + GAP.in + 8 + tS + 28} cx={RX + 100} cy={MT_COVER.y + 260}><FormTag c={c} size={tagFit(c, RW, 26)} /></At>
      <At rp={rp} x={RX} y={MT_COVER.y + MT_COVER.h - TY.val} cx={RX + 100} cy={MT_COVER.y + MT_COVER.h - 16}><Txt size={TY.val} color={V.ink}>{`${c.city}·6号线`}</Txt></At>
      <CredFit c={c} x={PAD.x} y={MT_COVER.y + MT_COVER.h + 36} w={TW - PAD.x * 2} h={TH - PAD.y - MT_COVER.y - MT_COVER.h - 36} rp={rp} />
    </>
  );
};

// ═════════ 长江索道票（10-25 按模板重排） ═════════
// 原票：抬头「长江索道 · 单程票」；票面一道索道线路（新华路站 —— 上新街站）；班次；右边副券。
// 巧思：线路画大当这张的大形，轿厢在停留的 8 秒里沿着索慢慢从新华路站滑到上新街站。封面窗放左下（和别的票反过来）。
const CB = {TW: SW, TH: SH, PX: SPX};
const CB_COVER = {x: PAD.x, y: SH - PAD.y - 248, w: 440, h: 248};
const CableFace: RideFace = ({c, f, rp}) => {
  const {TW, PX} = CB, L = PAD.x;
  const tS = fit(c.main, PX - L * 2, 120, TY.titleMin);
  // 审查 10-25：轿厢滑过去时不能压到节目名——索在节目名上方，轿厢最低处离节目名还有 ≥ 16 px
  const y0 = 148, xa = L + 14, xb = PX - L - 14, sag = 18;
  const t = .12 + .76 * prog(f, 20, 440, bez(.42, 0, .58, 1));         // 轿厢走到哪
  const gx = xa + (xb - xa) * t, gy = y0 + sag * 4 * t * (1 - t);
  const yTitle = y0 + sag + 16 + 44 + 44, RX = CB_COVER.x + CB_COVER.w + GAP.out, RW = PX - PAD.x - RX;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <At rp={rp} x={L} y={PAD.y} cx={L + 140} cy={PAD.y + 18}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 22}}><Txt size={40} color={V.deep} ls={.12}>长江索道</Txt><Txt size={TY.val} color={V.ink} ls={.3}>单程票</Txt></div>
      </At>
      <At rp={rp} x={PX + 44} y={PAD.y} cx={PX + 110} cy={PAD.y + 18}><Txt size={TY.val} color={V.g} ls={.3}>副券</Txt></At>
      {/* 线路：两站之间一根索，吊一个轿厢 */}
      <svg width={TW} height={SH} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
        <path d={`M${xa},${y0} Q${(xa + xb) / 2},${y0 + sag * 2} ${xb},${y0}`} stroke={V.ink} strokeWidth={4} fill="none" />
        <circle cx={xa} cy={y0} r={11} fill={V.cream} stroke={V.ink} strokeWidth={5} />
        <circle cx={xb} cy={y0} r={11} fill={V.deep} stroke={V.ink} strokeWidth={5} />
        <g transform={`translate(${gx} ${gy}) rotate(${(t - .5) * 6})`}>
          <path d="M0,0 V16" stroke={V.ink} strokeWidth={4} />
          <rect x={-34} y={16} width={68} height={44} rx={9} fill={V.deep} />
          <rect x={-25} y={24} width={50} height={15} rx={3} fill={V.cream} />
        </g>
      </svg>
      <At rp={rp} x={xa + 24} y={y0 - 44} cx={xa + 80} cy={y0 - 34}><Lab>新华路站</Lab></At>
      <At rp={rp} x={xb - 144} y={y0 - 44} cx={xb - 60} cy={y0 - 34}><div style={{width: 120, textAlign: 'right'}}><Lab>上新街站</Lab></div></At>
      <Title c={c} x={L} y={yTitle} size={tS} rp={rp} />
      <CoverWin c={c} {...CB_COVER} rp={rp} frame={0} />
      <At rp={rp} x={RX} y={CB_COVER.y} cx={RX + 150} cy={CB_COVER.y + 20}>
        <div style={{display: 'flex', alignItems: 'center', gap: 22}}><Lab>班次</Lab><Txt size={TY.val} color={V.ink}>19:30</Txt><div style={{marginLeft: 12}}><FormTag c={c} size={tagFit(c, RW - 200, 24)} /></div></div>
      </At>
      <CredFit c={c} x={RX} y={CB_COVER.y + 34 + 40} w={RW - 70} h={SH - PAD.y - CB_COVER.y - 74} rp={rp} align="bottom" />
      <StubNo c={c} x={PX + 44} y={PAD.y + TY.val + 52} rp={rp} label="NO." />
      <StubFoot c={c} x={PX + 44} w={TW - PX - 88} rp={rp} />
    </>
  );
};

// ═════════ 行李牌（热敏不干胶行李条：两边绿边，目的地特大，一块大条码，右端一截行李票） ═════════
const BG = {TW: 1680, TH: 400, PX: 1290};
const BG_COVER = {x: 818, y: 74, w: 420, h: 236};
const BagFace: RideFace = ({c, f, rp}) => {
  const {TW, TH, PX} = BG, P = 48, EDGE = 18;
  const tS = fit(c.main, 470, 150, 70);
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.paper}} />
      <div style={{position: 'absolute', left: 0, top: 0, width: TW, height: EDGE, background: V.g}} />
      <div style={{position: 'absolute', left: 0, top: TH - EDGE, width: TW, height: EDGE, background: V.g}} />
      <At rp={rp} x={P} y={52} cx={P + 120} cy={66}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 14}}><Txt size={30} color={V.ink}>{`${c.city} ${c.code}`}</Txt><Txt size={26} color={V.g} w={600}>→</Txt><Cap size={18} color={V.deep}>TO</Cap></div>
      </At>
      <At rp={rp} x={P - 6} y={104} cx={P + 200} cy={104 + tS * .4} k={1.15}><Txt size={tS} color={V.ink}>{c.main}</Txt></At>
      <At rp={rp} x={P} y={290} cx={P + 100} cy={310}><FormTag c={c} size={tagFit(c, 300, 24)} /></At>
      <At rp={rp} x={P + 330} y={300} cx={P + 420} cy={316}><Txt size={32} color={V.ink}>NH1027 / 27OCT</Txt></At>
      {/* 一块大条码（横印），下面行李牌号明码 */}
      <At rp={rp} x={590} y={74} cx={680} cy={160}><Barcode w={190} h={170} color={V.ink} /></At>
      <At rp={rp} x={590} y={256} cx={680} cy={268}><Txt size={24} color={V.ink} ls={.1}>{`NH ${String(1027000 + c.no).padStart(6, '0')}`}</Txt></At>
      <CoverWin c={c} {...BG_COVER} rp={rp} frame={8} />
      <At rp={rp} x={BG_COVER.x} y={330} cx={BG_COVER.x + 160} cy={346}><CredRow c={c} x={0} y={16} maxW={PX - BG_COVER.x - 40} max={26} /></At>
      {/* 行李票（撕下来贴在登机牌背面的那截） */}
      <At rp={rp} x={PX + 40} y={44} cx={PX + 120} cy={62}><Txt size={36} color={V.g} ls={.2}>行李票</Txt></At>
      <BigNo c={c} x={PX + 36} y={106} size={118} rp={rp} />
      <At rp={rp} x={PX + 40} y={236} cx={PX + 140} cy={252}><Txt size={30} color={V.ink}>{station(c)}</Txt></At>
      <At rp={rp} x={PX + 150} y={290} cx={PX + 250} cy={316}><Barcode w={TW - PX - 190} h={56} color={V.ink} /></At>
    </>
  );
};

// ═════════ 卧铺换票牌（硬塑料牌：上面一个挂孔；10-25 按模板重排） ═════════
// 牌身改成深绿（原来和底同一个主绿，分不开）；车厢铺号降到二档、浅色；「到站前换回车票」去掉；署名收进底下一条奶白条，章盖在条上。
const BR = {TW: 1380, TH: 700};
const BR_COVER = {x: 1380 - PAD.x - 620, y: 150, w: 620, h: 349};
const BerthFace: RideFace = ({c, rp}) => {
  const {TW, TH} = BR, L = PAD.x + 8, colW = BR_COVER.x - GAP.out - L;
  const tS = fit(c.main, colW, TY.title, TY.titleMin);
  // 左栏一组（开往、节目名、车厢铺号）和封面上下居中对齐，下面不留一大块空的深绿（审查 10-25）
  const gH = TY.lab + GAP.in + 8 + tS + 36 + TY.head, gY = BR_COVER.y + (BR_COVER.h - gH) / 2;
  const yTitle = gY + TY.lab + GAP.in + 8, yNo = yTitle + tS + 36;
  const BAR = {y: TH - PAD.y - 124, h: 124};
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.deep}} />
      <div style={{position: 'absolute', inset: 20, border: `3px solid ${V.g}`, borderRadius: 32}} />
      <At rp={rp} x={L} y={60} cx={L + 160} cy={80}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 22}}><Txt size={TY.val} color={V.light} ls={.1}>叶间铁路局</Txt><Txt size={TY.head} color={V.cream} ls={.3}>卧铺牌</Txt></div>
      </At>
      <At rp={rp} x={L} y={gY} cx={L + 40} cy={gY + 10}><Lab color={V.light}>开往</Lab></At>
      <Title c={c} x={L} y={yTitle} size={tS} rp={rp} color={V.cream} />
      <At rp={rp} x={L} y={yNo} cx={L + 200} cy={yNo + 26}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 8}}>
          <Txt size={TY.head} color={V.light}>{pad2(c.station)}</Txt><Txt size={TY.val - 6} color={V.light}>车</Txt>
          <Txt size={TY.head} color={V.light} style={{marginLeft: 14}}>{pad2(c.no)}</Txt><Txt size={TY.val - 6} color={V.light}>号</Txt>
          <Txt size={TY.val} color={V.light} style={{marginLeft: 18}}>中铺</Txt>
          <div style={{marginLeft: 28, alignSelf: 'center'}}><FormTag c={c} size={tagFit(c, colW - 330, 24)} /></div>
        </div>
      </At>
      <CoverWin c={c} {...BR_COVER} rp={rp} frame={0} />
      <div style={{position: 'absolute', left: PAD.x - 8, top: BAR.y, width: TW - (PAD.x - 8) * 2, height: BAR.h, borderRadius: 16, background: V.cream}} />
      <CredFit c={c} x={PAD.x + 16} y={BAR.y + 14} w={TW - PAD.x * 2 - 220} h={BAR.h - 28} rp={rp} max={30} />
    </>
  );
};
/** 卧铺牌的外形：圆角 + 上缘正中一个挂孔 */
const berthPath = () => roundRect(BR.TW, BR.TH, 48) + ` M${BR.TW / 2 - 30},44 A30,30 0 1 0 ${BR.TW / 2 + 30},44 A30,30 0 1 0 ${BR.TW / 2 - 30},44 Z`;

// ═════════ 小吃店热敏小票（10-25：上海主线开头在「老上海小吃」；照收银机打的热敏小票） ═════════
// 小票很窄很长，镜头离得近：纸从画面下沿的打印机里往上吐，只看得见上面一截（下半截还在机器里）。
// 一栏居中：店里的小图（封面窗）、店名、一行小字、一道虚线、品名（节目名）、形式签、署名。删：×1、¥10.27、送至座位、车次座位行。
const ML = {TW: 1060, TH: 880};
const ML_COVER = {x: (1060 - 560) / 2, y: 56, w: 560, h: 315};
const MealFace: RideFace = ({c, rp}) => {
  const {TW} = ML, R = ROUTE.meal;
  const tS = fit(c.main, TW - 160, 120, 80);
  const center = (y: number, node: React.ReactNode, k = 1) => <At rp={rp} x={0} y={y} cx={TW / 2} cy={y + 20} k={k}><div style={{width: TW, display: 'flex', justifyContent: 'center'}}>{node}</div></At>;
  const yName = ML_COVER.y + ML_COVER.h + 36, yDash = yName + TY.head + 12 + TY.lab + 28, yTitle = yDash + 32;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.paper}} />
      <CoverWin c={c} {...ML_COVER} rp={rp} frame={0} />
      {center(yName, <Txt size={TY.head} color={V.ink} ls={.16}>{R.shop}</Txt>)}
      {center(yName + TY.head + 12, <Lab>{`${R.sub}　桌号 ${pad2(c.station)}　单号 ${pad2(c.station)}${pad2(c.no)}`}</Lab>)}
      <div style={{position: 'absolute', left: 80, top: yDash, width: TW - 160, borderTop: `3px dashed ${V.mid}`}} />
      {center(yTitle, <Txt size={tS} color={V.ink}>{c.main}</Txt>, 1.15)}
      {center(yTitle + tS + 20, <FormTag c={c} size={26} />)}
      <CredFit c={c} x={80} y={yTitle + tS + 20 + 44 + 28} w={TW - 160} h={ML.TH - 36 - (yTitle + tS + 20 + 44 + 28)} rp={rp} max={30} center />
    </>
  );
};
/** 热敏纸：上沿一道锯齿撕口；下沿还在打印机里（平的，压在出纸口底下） */
const mealPath = () => {
  const {TW, TH} = ML, n = 22, a = TW / n, d = 12;
  let p = `M0,${d}`;
  for (let i = 0; i < n; i++) p += ` L${(i + .5) * a},0 L${(i + 1) * a},${d}`;
  return p + ` V${TH} H0 Z`;
};

// ═════════ 集章卡（五站纪念章集齐；10-25 按模板重排） ═════════
// 前四站的章已经盖好（主绿，章上写第几站），最后一枚黄山落下来（暖色，这张的焦点；10.27 一张票上只出现这一次）。盖了章的位置不再画虚线圈，只留还没盖的那一个。
const SC = {TW: SW, TH: 840};
const SC_COVER = {x: SW - PAD.x - 600, y: PAD.y + 20, w: 600, h: 338};
const STAMP_ROW = ['PEK', 'CKG', 'SHA', 'CTU', 'TXN'];                // 新站序：北京、重庆、上海、成都、黄山
const SLOT = (i: number) => ({x: 190 + i * 265, y: 668});
const StampsFace: RideFace = ({c, rp}) => {
  const {TW, TH} = SC, L = PAD.x + 16, colW = SC_COVER.x - GAP.out - L;
  const tS = fit(c.main, colW, 140, TY.titleMin);
  const yTitle = SC_COVER.y + TY.head + GAP.out;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <div style={{position: 'absolute', inset: 24, border: `3px solid ${V.deep}`, borderRadius: 14}} />
      <At rp={rp} x={L} y={SC_COVER.y} cx={L + 160} cy={SC_COVER.y + 26}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 18}}><Txt size={TY.head} color={V.deep} ls={.2}>集章卡</Txt><Lab>五站纪念章</Lab></div>
      </At>
      <Title c={c} x={L} y={yTitle} size={tS} rp={rp} />
      <At rp={rp} x={L} y={yTitle + tS + 32} cx={L + 100} cy={yTitle + tS + 52}><FormTag c={c} size={26} /></At>
      <CredFit c={c} x={L} y={yTitle + tS + 32 + 44 + 28} w={colW} h={500 - 24 - (yTitle + tS + 32 + 44 + 28)} rp={rp} max={28} />
      <CoverWin c={c} {...SC_COVER} rp={rp} frame={0} />
      <div style={{position: 'absolute', left: L, top: 500, width: TW - L * 2, borderTop: `3px dashed ${V.mid}`}} />
      {STAMP_ROW.map((code, i) => {
        const s = SLOT(i);
        return i < 4 ? (
          <At key={code} rp={rp} x={s.x - 80} y={s.y - 99} cx={s.x} cy={s.y}>
            <div style={{transform: `rotate(${[-8, 6, -4, 9][i]}deg)`, opacity: .9}}><ShapedStamp code={code} w={160} id={`sc-${c.id}-${code}`} seed={i + 5} date={`第${CN_NUM[i + 1]}站`} flat /></div>
          </At>
        ) : <div key={code} style={{position: 'absolute', left: s.x - 100, top: s.y - 100, width: 200, height: 200, borderRadius: 100, border: `3px dashed ${V.mid}`, boxSizing: 'border-box'}} />;
      })}
    </>
  );
};

const [BD_MAIN, BD_STUB] = perfPaths(BD.TW, BD.TH, BD.PX);
const [CB_MAIN, CB_STUB] = perfPaths(CB.TW, CB.TH, CB.PX);
const [BG_MAIN, BG_STUB] = perfPaths(BG.TW, BG.TH, BG.PX, 6);
const [BT_MAIN, BT_STUB] = perfPaths(BT.TW, BT.TH, BT.PX);
const [SN_MAIN, SN_STUB] = perfPaths(SC2.TW, SC2.TH, SC2.PX);
/** 10-25：同类卡在画面里统一放在正中 */
const mid = (TW: number, TH: number) => ({X0: (1920 - TW) / 2, Y0: (1080 - TH) / 2});

export const RIDES: Record<RideId, Ride> = {
  invite: {id: 'invite', name: '邀请函', ...IV, PX: IV.TW, ...mid(IV.TW, IV.TH), cover: IV_COVER, seal: {x: RIB.x + RIB.w / 2, y: 600, type: 'wax', w: 140},
    main: roundRect(IV.TW, IV.TH, 10), stub: null, Face: InviteFace, tinted: false},
  crh: {id: 'crh', name: '高铁票', ...CRH, PX: CRH.TW, ...mid(CRH.TW, CRH.TH), cover: CRH_COVER, seal: {x: 1180, y: 150, type: 'landmark', w: 190},
    main: notchCard(CRH.TW, CRH.TH), stub: null, Face: CrhFace, tinted: true},
  board: {id: 'board', name: '登机牌', ...BD, ...mid(BD.TW, BD.TH), cover: BD_COVER, seal: {x: BD.PX, y: 420, type: 'landmark', w: 180},
    main: BD_MAIN, stub: BD_STUB, Face: BoardFace, tinted: false},
  hard: {id: 'hard', name: '硬板火车票', ...HD, PX: HD.TW, ...mid(HD.TW, HD.TH), cover: HD_COVER, seal: {x: 1196, y: 610, type: 'landmark', w: 170}, warm: false,
    main: roundRect(HD.TW, HD.TH, 12) + ` M${HD.TW - 92},116 a16,16 0 1 0 32,0 a16,16 0 1 0 -32,0 Z`, stub: null, Face: HardFace, tinted: true},
  boat: {id: 'boat', name: '船票', ...BT, ...mid(BT.TW, BT.TH), cover: BT_COVER, seal: {x: BT.PX, y: 560, type: 'landmark', w: 180},
    main: BT_MAIN, stub: BT_STUB, Face: BoatFace, tinted: true},
  metro: {id: 'metro', name: '地铁单程票', ...MT, PX: MT.TW, ...mid(MT.TW, MT.TH), cover: MT_COVER, seal: {x: 1200, y: 450, type: 'landmark', w: 180}, warm: false,
    main: roundRect(MT.TW, MT.TH, 56), stub: null, Face: MetroFace, tinted: false},
  scenic: {id: 'scenic', name: '景区门票', ...SC2, ...mid(SC2.TW, SC2.TH), cover: SN_COVER, seal: {x: 980, y: 520, type: 'landmark', w: 160}, warm: false,
    main: SN_MAIN, stub: SN_STUB, Face: ScenicFace, tinted: false},
  cable: {id: 'cable', name: '索道票', ...CB, ...mid(CB.TW, CB.TH), cover: CB_COVER, seal: {x: CB.PX, y: 420, type: 'landmark', w: 180},
    main: CB_MAIN, stub: CB_STUB, Face: CableFace, tinted: false},
  bagtag: {id: 'bagtag', name: '行李牌', ...BG, X0: 120, Y0: (1080 - BG.TH) / 2, cover: BG_COVER, seal: {x: BG.PX + 10, y: 300, type: 'landmark', w: 150},
    main: BG_MAIN, stub: BG_STUB, Face: BagFace, tinted: false},
  berth: {id: 'berth', name: '卧铺换票牌', ...BR, PX: BR.TW, ...mid(BR.TW, BR.TH), cover: BR_COVER, seal: {x: 1260, y: 610, type: 'landmark', w: 130},
    main: berthPath(), stub: null, Face: BerthFace, tinted: false},
  meal: {id: 'meal', name: '小吃店小票', ...ML, PX: ML.TW, X0: (1920 - ML.TW) / 2, Y0: 100, cover: ML_COVER, seal: {x: 940, y: 300, type: 'landmark', w: 150},
    main: mealPath(), stub: null, Face: MealFace, tinted: false},
  stamps: {id: 'stamps', name: '集章卡', ...SC, PX: SC.TW, ...mid(SC.TW, SC.TH), cover: SC_COVER, seal: {x: SLOT(4).x, y: SLOT(4).y, type: 'landmark', w: 180}, warm: false,
    main: roundRect(SC.TW, SC.TH, 18), stub: null, Face: StampsFace, tinted: false},
};

/** 章：地标章（骑在打孔线上，或盖在票角）/ 火漆印 */
export const RideSeal: React.FC<{c: CardInfo; k: Ride; sd: {stRot: number; stDx: number; stDy: number}; seal: {s: number; o: number}}> = ({c, k, sd, seal}) => {
  if (seal.o <= 0 || k.seal.type === 'own') return null;
  if (k.seal.type === 'wax') {
    const d = k.seal.w ?? 180;
    return <div style={{position: 'absolute', left: k.seal.x - d / 2, top: k.seal.y - d / 2, opacity: Math.min(1, seal.o / .92), transform: `rotate(${sd.stRot * .5}deg) scale(${seal.s})`}}><WaxSeal d={d} seed={c.no} /></div>;
  }
  const w = k.seal.w ?? 180, h = (w * 268) / 216;
  return (
    <div style={{position: 'absolute', left: k.seal.x + sd.stDx - w / 2, top: k.seal.y + sd.stDy - h / 2, opacity: seal.o, transform: `rotate(${sd.stRot}deg) scale(${seal.s})`, transformOrigin: `${w / 2}px ${h / 2}px`}}>
      <ShapedStamp code={c.code} w={w} id={`r-${k.id}-${c.id}`} seed={c.no + 3} color={k.warm === false ? V.g : SEAL_INK} flat />
    </div>
  );
};

/** 一张票（正券 + 副券）。10-25 模板：整张票一组两层投影（贴地 + 环境）+ 3 px 白边；章印在纸上（各块各自裁），撕开时骑缝章一分为二 */
export const RideBody: React.FC<FaceProps & {k: Ride; tint?: boolean; stubTf?: string; hideStub?: boolean; sheen?: React.ReactNode; hole?: string; flat?: boolean}> = ({k, tint, stubTf = '', hideStub = false, sheen, hole, flat, ...p}) => {
  // hole = 检票钳剪出来的孔（附加在正券外形上，evenodd 挖空）
  const piece = (path0: string, tf: string, origin: string) => {
    const path = hole && path0 === k.main ? `${path0} ${hole}` : path0;
    return (
      <div style={{position: 'absolute', inset: 0, transform: tf, transformOrigin: origin}}>
        <div style={{position: 'absolute', inset: 0, clipPath: `path(evenodd, '${path}')`}}>
          <k.Face {...p} tint={tint} />
          <svg width={k.TW} height={k.TH} style={{position: 'absolute', left: 0, top: 0}}><path d={path} fill="none" stroke="#ffffff" strokeOpacity={.7} strokeWidth={6} /></svg>
          <RideSeal c={p.c} k={k} sd={p.sd} seal={p.seal} />{sheen}
        </div>
      </div>
    );
  };
  const so = `${k.PX}px ${k.TH}px`;
  const stub = k.stub && !hideStub ? k.stub : null;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: k.TW, height: k.TH}}>
      {k.Back && <k.Back c={p.c} f={p.f} tint={tint} />}
      <div style={{position: 'absolute', inset: 0, filter: flat ? undefined : CARD_SHADOW}}>
        {piece(k.main, '', '0 0')}
        {stub && piece(stub, stubTf, so)}
      </div>
    </div>
  );
};

export const rideName = (c: CardInfo) => RIDES[rideOf(c)].name;
export {CN_NUM, measure};

/** 没有副券的票：检票钳剪口的位置（票的局部坐标，避开字和封面） */
export const PUNCH: Partial<Record<RideId, {x: number; y: number}>> = {
  crh: {x: 1290, y: 400}, hard: {x: 1320, y: 520}, metro: {x: 1290, y: 680}, berth: {x: 1270, y: 96}, meal: {x: 960, y: 520}, stamps: {x: 1360, y: 760}, invite: {x: 1340, y: 720},
};
export const punchHole = (k: Ride) => { const p = PUNCH[k.id]!; return leafD(p.x, p.y, 64, -38); };
