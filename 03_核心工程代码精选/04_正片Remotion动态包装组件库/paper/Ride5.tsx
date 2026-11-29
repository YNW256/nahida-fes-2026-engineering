// 检查点 5（10-25 用户看完包装层 v1 的意见）·票件第五版。旧的 Trip.tsx / T1 不动（送审前挑稳定的那版）。
// 统一改法：
//   - 票照真实票件做（12306 蓝票、北京地铁卡票、热敏小票、展览门票、卧铺换票牌、ATB 登机牌、签证页集章卡）；
//   - 封面不必塞进票里：单程票的封面在售票机屏幕上，小票的封面是店里的霓虹灯箱，登机牌的封面在值机机屏幕上，
//     集章卡的封面是签证页上的「照片」，展览门票的封面就是展览主视觉；高铁票、卧铺牌不放封面；
//   - 形式签只留字、去掉前面的小图标；单品作者D的高铁票不挂形式签（用户点名删）；
//   - 章换成 svg 会话的新地标章（平涂、两种墨），票上用章红；北京章是祈年殿；
//   - 全片最小字 24。
import React from 'react';
import {Img, getInputProps} from 'remotion';
import {Barcode, Cap, Clover, Rosette, Signature, Txt, V, WaveLines, prog} from '../../travel/kit';
import {bez} from '../../lib/motion';
import {RippleSrc} from '../../travel/Security';
import {Stamp, StampCity} from '../svg/stamps/Stamp';
import {mix} from '../svg/style';
import huashenPoster from './covers/huashen-poster-wobucengwangji.jpg';
import {BjSubwayLogo} from '../svg/BjSubwayLogo';
import {PortholeFrame, PortholeGlass} from '../svg/Porthole';
import {CardInfo, pad2} from './data';
import {measure, perfPaths} from './parts';
import {At, CARD_SHADOW, CoverWin, CredFit, FaceProps, GAP, PAD, TY, fit} from './Kinds';
import {TicketSeed} from './Baomu';
import {ScenicPrint} from './ScenicPrint';

export type R5Id = 'metro' | 'crh' | 'cable' | 'boat' | 'meal' | 'expo' | 'hard' | 'concert' | 'berth' | 'board' | 'visa' | 'scenic';
export const R5_OF: Record<string, R5Id> = {
  'item-shuangfen': 'metro', 'pend-doudou': 'crh',
  'item-zuikeai': 'cable', 'item-xukong': 'boat',
  'item-mitang': 'meal', 'item-huayushu': 'expo', 'item-huashenyinyou': 'concert',   // 第七轮：硬板火车票 → 演出票（用户 36）
  'item-yiqiannian': 'berth', 'item-hongshi': 'board',
  'item-renshimao': 'visa',
  'pend-senlin': 'scenic',                                                            // 10-26：森林之梦（黄山风景区门票）
};
/** 入场方式：hand = 递过来（右边 3D 转进来）；eject = 机器出票口往下吐（短边先出）再拿出来；feed = 热敏打印机往上吐；hang = 挂钩沿横杆滑进来 */
export type Mode = 'hand' | 'eject' | 'feed' | 'hang';
export type R5 = {
  id: R5Id; name: string; TW: number; TH: number; PX: number;
  rest: {x: number; y: number};                // 停稳时左上角（画面坐标）
  main: string; stub: string | null; Face: React.FC<FaceProps>;
  seal: {x: number; y: number; w: number; ink?: string};
  mode: Mode;
};

const RED = '#a6584a';                      // 章红（svg 会话地标章的墨）；高铁票流水号、硬板票号码也用它
const LB = 24;                              // 最小字
const THERMAL = V.ink;                      // 热敏单色
const CITY5: Record<string, StampCity> = {PEK: 'beijing', CKG: 'chongqing', SHA: 'shanghai', CTU: 'chengdu', TXN: 'huangshan', SMR: 'sumeru'};
export const cityOf = (c: CardInfo): StampCity => CITY5[c.code] ?? 'sumeru';

const Lb: React.FC<{children: React.ReactNode; color?: string; style?: React.CSSProperties}> = ({children, color = V.deep, style}) => <Cap size={LB} color={color} style={style}>{children}</Cap>;
/** 形式签：只留字（检查点 5 第 8 条）。第七轮（用户：右下角的「MMD 动画」看起来有点违和）：不再是一块主绿底的小贴纸，
 *  改成和票面其他字段一样印上去的字（墨绿、不加底），读起来是票的一部分 */
const FormText: React.FC<{c: CardInfo; size?: number}> = ({c, size = 26}) => <Txt size={size} color={V.deep} ls={.12}>{c.form.replace(/·/g, ' · ')}</Txt>;

const roundRect = (W: number, H: number, R: number) => `M${R},0 H${W - R} A${R},${R} 0 0 1 ${W},${R} V${H - R} A${R},${R} 0 0 1 ${W - R},${H} H${R} A${R},${R} 0 0 1 0,${H - R} V${R} A${R},${R} 0 0 1 ${R},0 Z`;
const notchCard = (W: number, H: number, R = 40, NR = 20, ys = [.3, .7]) => {
  const [Y1, Y2] = ys.map((k) => H * k);
  return `M${R},0 H${W - R} A${R},${R} 0 0 1 ${W},${R} V${Y1 - NR} A${NR},${NR} 0 0 0 ${W},${Y1 + NR} V${Y2 - NR} A${NR},${NR} 0 0 0 ${W},${Y2 + NR} V${H - R} A${R},${R} 0 0 1 ${W - R},${H}`
    + ` H${R} A${R},${R} 0 0 1 0,${H - R} V${Y2 + NR} A${NR},${NR} 0 0 0 0,${Y2 - NR} V${Y1 + NR} A${NR},${NR} 0 0 0 0,${Y1 - NR} V${R} A${R},${R} 0 0 1 ${R},0 Z`;
};
/** 防伪底纹：一片相位错开的细正弦线（只是纹理，不放微缩字） */
const Guilloche: React.FC<{x: number; y: number; w: number; h: number; color?: string; n?: number; period?: number; f?: number}> = ({x, y, w, h, color = V.light, n = 7, period = 220, f = 0}) => (
  <div style={{position: 'absolute', left: x, top: y}}><WaveLines w={w} h={h} n={n} amp={h * .42} period={period} color={color} sw={1.6} phase={f * .004} /></div>
);
const Arrow: React.FC<{w: number; color?: string; sw?: number}> = ({w, color = V.ink, sw = 4}) => (
  <svg width={w} height={24} style={{overflow: 'visible', display: 'block'}}><path d={`M2,12 H${w - 4} M${w - 18},3 L${w - 3},12 L${w - 18},21`} stroke={color} strokeWidth={sw} fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
);
const SW = 1440, SH = 720;
const mid = (TW: number, TH: number) => ({x: (1920 - TW) / 2, y: (1080 - TH) / 2});

// ═════════ 07 北京地铁单程票（卡片票：圆角卡，上缘色带；票从售票机出票口短边先出，封面在售票机屏幕上） ═════════
// 真票：「北京地铁 单程票 Single Journey Ticket」、线路站名、限当日当站有效。票面本来是一张印图——这里印图换成 8 号线的线路条。
const MT = {TW: 960, TH: 605};
const MetroFace: React.FC<FaceProps> = ({c, rp}) => {
  const {TW, TH} = MT, L = 56;
  const tS = fit(c.main, TW - L * 2, 140, 96);
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <Guilloche x={0} y={300} w={TW} h={200} />
      <div style={{position: 'absolute', left: 0, top: 0, width: TW, height: 112, background: V.deep}} />
      <At rp={rp} x={L} y={24} cx={220} cy={56}>
        <div style={{display: 'flex', alignItems: 'center', gap: 16}}>
          <svg width={64} height={64} style={{display: 'block'}}><BjSubwayLogo x={32} y={32} d={56} color={V.deep} plate={V.cream} plateR={.57} /></svg>
          <div><Txt size={34} color={V.cream} ls={.08}>北京轨道交通</Txt><div style={{marginTop: 6}}><Lb color={V.light}>BEIJING SUBWAY</Lb></div></div>
        </div>
      </At>
      <At rp={rp} x={TW - L - 300} y={24} cx={TW - 150} cy={56}>
        <div style={{width: 300, textAlign: 'right'}}><Txt size={40} color={V.cream} ls={.3}>单程票</Txt><div style={{marginTop: 8}}><Lb color={V.light}>SINGLE JOURNEY</Lb></div></div>
      </At>
      {/* 进站：8 号线 什刹海站 */}
      <At rp={rp} x={L} y={150} cx={L + 160} cy={176}>
        <div style={{display: 'flex', alignItems: 'center', gap: 16}}>
          <div style={{width: 52, height: 52, borderRadius: 10, background: V.g, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><Txt size={36} color={V.cream}>8</Txt></div>
          <Txt size={TY.val} color={V.ink}>什刹海站</Txt><Lb>进站</Lb>
        </div>
      </At>
      <At rp={rp} x={L - 4} y={232} cx={L + 260} cy={232 + tS / 2} k={1.15}><Txt size={tS} color={V.ink}>{c.main}</Txt></At>
      {c.sub && <At rp={rp} x={L} y={232 + tS + 22} cx={L + 200} cy={232 + tS + 38}><Txt size={30} color={V.deep} w={600}>{c.sub}</Txt></At>}
      <CredFit c={c} x={L} y={TH - 44 - 92} w={600} h={92} rp={rp} max={28} align="bottom" />
      <At rp={rp} x={TW - L - 220} y={TH - 44 - 50} cx={TW - L - 110} cy={TH - 70}><div style={{width: 220, display: 'flex', justifyContent: 'flex-end'}}><FormText c={c} size={24} /></div></At>
    </>
  );
};

// ═════════ 14 高铁票（2008–2024 年的蓝色磁介质票，照 12306 版式） ═════════
// 真票自上而下：红字票号 / 「北京西 站 —G1027次→ 重庆西 站」带拼音 / 日期开点、车厢座位 / 票价、席别 / 限乘当日当次车 / 身份证号 姓名 /
// 虚线框里两行字 / 底下长票号 + 售票站；右下二维码。这里：日期去掉（10.27 只在章上），票价去掉；虚线框里放节目名（全票最大）；二维码位置空着盖章。
const CRH = {TW: 1344, TH: 840};
/** 单品作者D高铁票的节目名做法（见 CrhFace 里的说明）：默认 knock，渲染时传 props {"crhTitle": "print"} 换另一种 */
const CRH_TITLE: 'knock' | 'print' = (getInputProps() as {crhTitle?: 'knock' | 'print'}).crhTitle ?? 'knock';
const CrhFace: React.FC<FaceProps> = ({c, rp}) => {
  const {TW, TH} = CRH, L = 76, R = TW - 76;
  const BOX = {x: L, y: 452, w: TW - L * 2 - 230, h: 236};
  const TMAX = BOX.w - 80, sp = c.main.lastIndexOf(' '), one = fit(c.main, TMAX, 120, 80);
  const lines = measure(c.main, one) > TMAX + 1 && sp > 0 ? [c.main.slice(0, sp), c.main.slice(sp + 1)] : [c.main];
  const tS = Math.min(...lines.map((l) => fit(l, TMAX, 110, 72))), tP = Math.min(...lines.map((l) => fit(l, BOX.w, 124, 80)));
  const stn = (name: string, py: string) => (
    <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
      <div style={{display: 'flex', alignItems: 'baseline', gap: 8}}><Txt size={64} color={V.ink} ls={.06}>{name}</Txt><Txt size={34} color={V.ink}>站</Txt></div>
      <div style={{marginTop: 12}}><Txt size={LB} color={V.deep} w={600} ls={.06}>{py}</Txt></div>
    </div>
  );
  const row = (y: number, left: React.ReactNode, right?: React.ReactNode) => (
    <At rp={rp} x={L} y={y} cx={L + 200} cy={y + 17}>
      <div style={{width: 760, display: 'flex', justifyContent: 'space-between', alignItems: 'baseline'}}>{left}{right}</div>
    </At>
  );
  return (
    <>
      {/* 真票是浅蓝的磁票：换成三档绿里最浅的 light，放在北京的奶白底上也分得开 */}
      <div style={{position: 'absolute', inset: 0, background: V.light}} />
      <Guilloche x={0} y={60} w={TW} h={TH - 120} color="#d5e4ad" n={9} period={260} />
      <At rp={rp} x={L} y={46} cx={L + 100} cy={62}><Txt size={34} color={RED} ls={.08}>{`E0${pad2(c.station)}${pad2(c.no)}36`}</Txt></At>
      <At rp={rp} x={R - 260} y={46} cx={R - 130} cy={62}><div style={{width: 260, textAlign: 'right'}}><Txt size={30} color={V.ink}>检票：B12</Txt></div></At>
      {/* 站名—车次→站名：整行在票宽里居中，三栏等宽 */}
      <At rp={rp} x={L} y={112} cx={TW / 2} cy={150}>
        <div style={{width: TW - L * 2, display: 'grid', gridTemplateColumns: '1fr 300px 1fr', alignItems: 'start'}}>
          {stn('北京西', 'Beijingxi')}
          <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6, paddingTop: 6}}><Txt size={40} color={V.ink} ls={.04}>G1027</Txt><Arrow w={240} /></div>
          {stn('重庆西', 'Chongqingxi')}
        </div>
      </At>
      {row(250, <Txt size={TY.val} color={V.ink}>第一站·北京　20:16开</Txt>, <Txt size={TY.val} color={V.ink}>{`${pad2(c.station)}车${pad2(c.no)}号`}</Txt>)}
      {row(304, <Txt size={30} color={V.deep} w={600}>限乘当日当次车</Txt>, <Txt size={TY.val} color={V.ink}>二等座</Txt>)}
      {row(358, <Txt size={TY.val} color={V.ink}>纳西妲　Nahida</Txt>)}
      {/* 节目名（第七轮，用户：「标题看起来有点草率……比如打个方框，然后用负形文字？……需要再仔细思考一下」）。两种都做了，渲染时用 props 的 crhTitle 切：
          knock = 实心墨绿方框里反白字（用户提的；全票唯一一块深色实底，视觉重心一定在它上面）；
          print = 不要框，节目名照票面上印的字放大、靠左，上下各一道细线把它和别的字段隔开（更像票本身印出来的） */}
      {CRH_TITLE === 'knock' ? (
        <>
          <div style={{position: 'absolute', left: BOX.x, top: BOX.y, width: BOX.w, height: BOX.h, background: V.deep, borderRadius: 12}} />
          <At rp={rp} x={BOX.x} y={BOX.y + (BOX.h - lines.length * tS * 1.06) / 2} cx={BOX.x + BOX.w / 2} cy={BOX.y + BOX.h / 2} k={1.15}>
            <div style={{width: BOX.w, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>{lines.map((l) => <Txt key={l} size={tS} color={V.cream} style={{lineHeight: 1.06}}>{l}</Txt>)}</div>
          </At>
        </>
      ) : (
        <>
          <svg width={TW} height={TH} style={{position: 'absolute', left: 0, top: 0}}><path d={`M${BOX.x},${BOX.y + 8} H${BOX.x + BOX.w} M${BOX.x},${BOX.y + BOX.h - 8} H${BOX.x + BOX.w}`} stroke={V.ink} strokeWidth={3} /></svg>
          <At rp={rp} x={BOX.x} y={BOX.y + (BOX.h - lines.length * tP * 1.04) / 2} cx={BOX.x + 300} cy={BOX.y + BOX.h / 2} k={1.15}>
            <div style={{width: BOX.w, display: 'flex', flexDirection: 'column', alignItems: 'flex-start'}}>{lines.map((l) => <Txt key={l} size={tP} color={V.ink} style={{lineHeight: 1.04}}>{l}</Txt>)}</div>
          </At>
        </>
      )}
      <CredFit c={c} x={L} y={BOX.y + BOX.h + 26} w={BOX.w} h={TH - 40 - (BOX.y + BOX.h + 26)} rp={rp} max={28} />
    </>
  );
};

// ═════════ 20 长江索道票（用户：很好，加一点透视——只去掉形式签的图标） ═════════
const CB = {TW: SW, TH: SH, PX: 1080};
export const CB_COVER = {x: PAD.x, y: SH - PAD.y - 248, w: 440, h: 248};
const CableFace: React.FC<FaceProps> = ({c, f, rp}) => {
  const {TW, PX} = CB, L = PAD.x;
  const tS = fit(c.main, PX - L * 2, 120, TY.titleMin);
  const y0 = 148, xa = L + 14, xb = PX - L - 14, sag = 18;
  const t = .12 + .76 * prog(f, 20, 440, bez(.42, 0, .58, 1));
  const gx = xa + (xb - xa) * t, gy = y0 + sag * 4 * t * (1 - t);
  const yTitle = y0 + sag + 16 + 44 + 44, RX = CB_COVER.x + CB_COVER.w + GAP.out, RW = PX - PAD.x - RX;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <At rp={rp} x={L + 50} y={PAD.y} cx={L + 190} cy={PAD.y + 18}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 22}}><Txt size={40} color={V.deep} ls={.12}>长江索道</Txt><Txt size={TY.val} color={V.ink} ls={.3}>单程票</Txt></div>
      </At>
      <At rp={rp} x={PX + 44} y={PAD.y} cx={PX + 110} cy={PAD.y + 18}><Txt size={TY.val} color={V.g} ls={.3}>副券</Txt></At>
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
      <At rp={rp} x={xa + 24} y={y0 - 46} cx={xa + 80} cy={y0 - 34}><Lb>新华路站</Lb></At>
      <At rp={rp} x={xb - 154} y={y0 - 46} cx={xb - 60} cy={y0 - 34}><div style={{width: 130, textAlign: 'right'}}><Lb>上新街站</Lb></div></At>
      <At rp={rp} x={L - 4} y={yTitle} cx={L + 260} cy={yTitle + tS / 2} k={1.15}><Txt size={tS} color={V.ink}>{c.main}</Txt></At>
      {/* 第七轮：封面不再印在票上，改成回形针夹在左下角的一张照片（Baomu5 的 mainExtra，ClipPhoto.tsx），票面这一块留空给它 */}
      <At rp={rp} x={RX} y={CB_COVER.y} cx={RX + 150} cy={CB_COVER.y + 20}>
        <div style={{display: 'flex', alignItems: 'center', gap: 22}}><Lb>班次</Lb><Txt size={TY.val} color={V.ink}>20:24</Txt><div style={{marginLeft: 12}}><FormText c={c} size={24} /></div></div>
      </At>
      <CredFit c={c} x={RX} y={CB_COVER.y + 34 + 40} w={RW - 70} h={SH - PAD.y - CB_COVER.y - 74} rp={rp} align="bottom" />
      <At rp={rp} x={PX + 44} y={PAD.y + TY.val + 52} cx={PX + 110} cy={PAD.y + 140}>
        <div style={{marginBottom: 14}}><Lb>NO.</Lb></div><Txt size={128} color={V.mid} ls={-.02} style={{lineHeight: .82}}>{pad2(c.no)}</Txt>
      </At>
      <At rp={rp} x={PX + 44} y={SH - PAD.y - 56 - 28 - TY.val} cx={PX + 140} cy={SH - 140}><Txt size={TY.val} color={V.ink}>第二站·重庆</Txt></At>
      <div style={{position: 'absolute', left: PX + 44, top: SH - PAD.y - 56}}><Barcode w={TW - PX - 88} h={56} color={V.ink} /></div>
    </>
  );
};

// ═════════ 25 长江客船票（第七轮重排：照老船票的格子排） ═════════
// 用户 10-25 晚：「上面的信息非常多，所以说如果使用现代排版，看起来是很杂乱的，在短暂的时间内不知道看哪个位置比较好。
//   此外，封面采用的舷窗设计，配合上面那个不知道是什么东西，显得似乎设计的不是很完善」。
// 照 1990 年重庆长江轮船公司四等船票（参考 02_资料/原始素材/参考_GPT整理/T2_长江客船票/）：
//   米色纸上一层很淡的锚纹底；抬头公司名、右上红字流水号；「到达港」一格；船名、舱位、铺位、开航印在一行格子里；副券一道红色双竖线隔开。
// 看的顺序：节目名（到达港，全票最大）→ 舷窗里的封面 → 航线一行 → 格子 → 署名（最小，收成一块）。信号旗、缆绳边、波浪都去掉。
const BT = {TW: SW, TH: SH, PX: 1080};
export const BT_PORT = {x: 744, y: 128, w: 296, h: 196};
/** 圆舷窗的开口（票的局部坐标）：法兰外沿 1.48 r，r = 86 时整扇约 254 px，上沿不压右上角的红字流水号 */
export const BT_PC = {x: BT_PORT.x + BT_PORT.w / 2, y: BT_PORT.y + BT_PORT.h / 2 + 4, r: 86};
const BT_INK = V.ink, BT_RULE = mix(V.mid, V.shadow, .5);
/** 锚纹底：很淡的小锚一格格铺满（老船票的防伪底纹），只差纸色一档 */
const AnchorGround: React.FC<{w: number; h: number}> = ({w, h}) => {
  const step = 58, col = mix(V.cream, V.mid, .3);
  const cells: React.ReactNode[] = [];
  for (let y = 18, r = 0; y < h; y += step, r++) for (let x = 14 + (r % 2) * step / 2; x < w; x += step) cells.push(<g key={`${x}-${y}`} transform={`translate(${x} ${y}) scale(.42)`}><circle cx={24} cy={9} r={4.5} /><path d="M24,13.5 V43 M15,21 H33 M8,30 C9,38 16,43 24,43 C32,43 39,38 40,30" /></g>);
  return <svg width={w} height={h} style={{position: 'absolute', left: 0, top: 0}}><g fill="none" stroke={col} strokeWidth={4} strokeLinecap="round">{cells}</g></svg>;
};
const BoatFace: React.FC<FaceProps> = ({c, rp}) => {
  const {TW, TH, PX} = BT, L = 72, R = PX - 48;
  const tS = fit(c.main, BT_PORT.x - 60 - L, 124, 96);
  // 格子紧跟航线一行，下面给署名留出两行两列的高度（四组署名排成一行会挤出票、压到副券）
  const yHead = 50, yLab = 140, yTitle = 170, yRoute = yTitle + tS + 26, yGrid = yRoute + 56, gH = 84, yCred = yGrid + gH + 22;
  const serial = `A ${String(1027 + c.no * 7).padStart(7, '0')}`;
  const cells: [string, string][] = [['船名', '旅叶知微号'], ['舱位', '二等'], ['铺位', `${pad2(c.no)}号`], ['开航', '10.27 20:30']];
  const cw = (R - L) / cells.length;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <AnchorGround w={TW} h={TH} />
      {/* 抬头：公司名；右上红字流水号 */}
      <At rp={rp} x={L} y={yHead} cx={L + 200} cy={yHead + 20}><Txt size={36} color={V.deep} ls={.16}>重庆长江轮船公司</Txt></At>
      <At rp={rp} x={R - 300} y={yHead + 2} cx={R - 150} cy={yHead + 20}><div style={{width: 300, textAlign: 'right'}}><Txt size={38} color={RED} ls={.06}>{serial}</Txt></div></At>
      <svg width={TW} height={TH} style={{position: 'absolute', left: 0, top: 0}}><path d={`M${L},${yHead + 64} H${R}`} stroke={BT_INK} strokeWidth={3} /></svg>
      {/* 到达港 = 节目名 */}
      <At rp={rp} x={L} y={yLab} cx={L + 60} cy={yLab + 12}><Lb>到达港</Lb></At>
      <At rp={rp} x={L - 4} y={yTitle} cx={L + 260} cy={yTitle + tS / 2} k={1.15}><Txt size={tS} color={BT_INK}>{c.main}</Txt></At>
      {/* 第九轮（用户 22：「这个设计目前的信息还是太多了，你直接删掉那个由重庆朝天门至上海十六铺，然后把船名舱位铺位开行的视觉重心给稍微降低一些」）：
          航线一行删掉，只留形式签；下面一行格子线变细变淡、字变小变淡，重心留给节目名 */}
      <At rp={rp} x={L} y={yRoute} cx={L + 300} cy={yRoute + 20}><FormText c={c} size={24} /></At>
      <svg width={TW} height={TH} style={{position: 'absolute', left: 0, top: 0}}>
        <rect x={L} y={yGrid} width={R - L} height={gH} fill="none" stroke={BT_RULE} strokeWidth={2} />
        {cells.slice(1).map((_, i) => <path key={i} d={`M${L + cw * (i + 1)},${yGrid + 14} V${yGrid + gH - 14}`} stroke={BT_RULE} strokeWidth={2} />)}
      </svg>
      {cells.map(([lab, val], i) => (
        <At key={lab} rp={rp} x={L + cw * i + 20} y={yGrid + 16} cx={L + cw * i + cw / 2} cy={yGrid + gH / 2}>
          <Lb>{lab}</Lb><div style={{marginTop: 6}}><Txt size={26} color={mix(BT_INK, V.cream, .35)}>{val}</Txt></div>
        </At>
      ))}
      <CredFit c={c} x={L} y={yCred} w={R - L - 20} h={TH - 40 - yCred} rp={rp} max={26} />
      {/* 舷窗（第七轮换成 svg 会话照实物画的真舷窗：法兰一圈螺栓、铰链、两个压紧螺栓、玻璃反光）：封面剪成圆放在开口里，框和玻璃盖在上面 */}
      <div style={{position: 'absolute', left: BT_PC.x - BT_PC.r, top: BT_PC.y - BT_PC.r, width: BT_PC.r * 2, height: BT_PC.r * 2, borderRadius: '50%', overflow: 'hidden'}}>
        <CoverWin c={c} x={(BT_PC.r * 2 - BT_PORT.w) / 2} y={(BT_PC.r * 2 - BT_PORT.h) / 2} w={BT_PORT.w} h={BT_PORT.h} rp={rp} frame={0} />
      </div>
      <svg width={TW} height={TH} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
        <PortholeFrame cx={BT_PC.x} cy={BT_PC.y} r={BT_PC.r} />
        <PortholeGlass cx={BT_PC.x} cy={BT_PC.y} r={BT_PC.r} id={`bt-port-${c.id}`} />
      </svg>
      {/* 副券：红色双竖线隔开；铺位号最大，船名、舱位，红字流水号（老船票副券上只有号码，没有条码） */}
      <svg width={TW} height={TH} style={{position: 'absolute', left: 0, top: 0}}><path d={`M${PX + 20},30 V${TH - 30} M${PX + 32},30 V${TH - 30}`} stroke={RED} strokeWidth={4} opacity={.8} /></svg>
      <At rp={rp} x={PX + 60} y={52} cx={PX + 120} cy={70}><Txt size={TY.val} color={V.g} ls={.3}>副券</Txt></At>
      <At rp={rp} x={PX + 60} y={130} cx={PX + 120} cy={200}><Lb>铺位</Lb><Txt size={96} color={mix(BT_INK, V.cream, .25)} ls={-.02} style={{lineHeight: .82, marginTop: 14}}>{pad2(c.no)}</Txt></At>
      <At rp={rp} x={PX + 60} y={300} cx={PX + 120} cy={330}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 10}}><Lb>船名</Lb><Txt size={26} color={mix(BT_INK, V.cream, .35)}>旅叶知微号</Txt></div>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 10, marginTop: 12}}><Lb>舱位</Lb><Txt size={26} color={mix(BT_INK, V.cream, .35)}>二等</Txt></div>
      </At>
      <At rp={rp} x={PX + 60} y={428} cx={PX + 120} cy={446}><Txt size={30} color={RED} ls={.06}>{serial}</Txt></At>
    </>
  );
};

// ═════════ 31 小吃店热敏小票（单色热敏，照收银小票的版式；封面是店里的霓虹灯箱，不在小票上） ═════════
// 真小票：店名（倍高）、地址一行、单号桌号收银员、虚线、品名数量金额、明细缩进、合计、虚线、条码、「谢谢惠顾」。
export const ML = {TW: 560, TH: 900};
const MealFace: React.FC<FaceProps> = ({c, rp}) => {
  const {TW} = ML, L = 40, W = TW - L * 2;
  const tS = fit(c.main, W, 96, 64);
  const dash = (y: number) => <div style={{position: 'absolute', left: L, top: y, width: W, borderTop: `3px dashed ${THERMAL}`, opacity: .8}} />;
  const lr = (y: number, a: React.ReactNode, b: React.ReactNode) => <At rp={rp} x={L} y={y} cx={TW / 2} cy={y + 14}><div style={{width: W, display: 'flex', justifyContent: 'space-between', alignItems: 'baseline'}}>{a}{b}</div></At>;
  const t = (s: string, size = 26, w = 600) => <Txt size={size} color={THERMAL} w={w}>{s}</Txt>;
  const yItem = 262, yCred = yItem + 44 + tS + 16;
  const credH = c.credits.length * 40;
  const yTot = yCred + credH + 30;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: '#fcfdf7'}} />
      <At rp={rp} x={0} y={42} cx={TW / 2} cy={80}><div style={{width: TW, textAlign: 'center'}}><Txt size={40} color={THERMAL} ls={.12} style={{transform: 'scaleY(1.25)', transformOrigin: '50% 0'}}>老上海小吃</Txt></div></At>
      <At rp={rp} x={0} y={128} cx={TW / 2} cy={140}><div style={{width: TW, textAlign: 'center'}}>{t('第三站·上海　城隍庙店', LB)}</div></At>
      {lr(176, t(`单号：${pad2(c.station)}${pad2(c.no)}`), t('桌号：03'))}
      {dash(222)}
      {lr(236, t('品名', LB), t('数量', LB))}
      <At rp={rp} x={L} y={yItem + 10} cx={TW / 2} cy={yItem + tS / 2}>
        <div style={{width: W, display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end'}}><Txt size={tS} color={THERMAL}>{c.main}</Txt>{t('×1', 30, 700)}</div>
      </At>
      {/* 明细（署名）：缩进、点线引到右边，像加料备注 */}
      {c.credits.map(([r, n], i) => (
        <At key={r} rp={rp} x={L + 20} y={yCred + i * 40} cx={TW / 2} cy={yCred + i * 40 + 14}>
          <div style={{width: W - 20, display: 'flex', alignItems: 'baseline', gap: 8}}>
            {t(`- ${r}`, 26, 600)}<div style={{flex: 1, borderBottom: `3px dotted ${THERMAL}`, opacity: .55, transform: 'translateY(-6px)'}} />{t(n, 28, 700)}
          </div>
        </At>
      ))}
      {dash(yTot)}
      {lr(yTot + 18, t('合计', 34, 700), t('1 首', 34, 700))}
      {lr(yTot + 66, t('备注', 26), t(c.form, 26))}
      {dash(yTot + 116)}
      <div style={{position: 'absolute', left: L, top: yTot + 150}}><Barcode w={290} h={64} color={THERMAL} /></div>
      <At rp={rp} x={0} y={yTot + 248} cx={TW / 2} cy={yTot + 262}><div style={{width: TW, textAlign: 'center'}}>{t('谢谢惠顾　欢迎再来', 28)}</div></At>
    </>
  );
};
/** 热敏纸：上沿锯齿撕口；下面还在打印机里 */
const mealPath = () => {
  const {TW, TH} = ML, n = 20, a = TW / n, d = 12;
  let p = `M0,${d}`;
  for (let i = 0; i < n; i++) p += ` L${(i + .5) * a},0 L${(i + 1) * a},${d}`;
  return p + ` V${TH} H0 Z`;
};

// ═════════ 34 外滩·摄影展门票（重做：展览门票，一眼看得出是门票） ═════════
// 花与书是纳西妲原摄，票做成外滩一场摄影展的门票：左边整块主视觉（封面），右边展名最大、展览信息、ADMIT ONE；副券竖排票号和条码。
const EX = {TW: SW, TH: 660, PX: 1110};
const KV = {x: 0, y: 0, w: 560, h: 660};
const ExpoFace: React.FC<FaceProps> = ({c, rp}) => {
  const {TW, TH, PX} = EX, RX = KV.w + 64, RW = PX - 56 - RX;
  const tS = fit(c.main, RW, 170, 110);
  const sub = c.sub ?? c.form;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <div style={{position: 'absolute', left: KV.x, top: KV.y, width: KV.w, height: KV.h, overflow: 'hidden', background: V.light}}>
        {/* 第七轮（31，用户：纳西妲不在照片中心、取景框被截掉一块）：封面里纳西妲在 x≈0.52、取景框 0.36–0.70，裁切中心挪到 0.53，框整个在画里 */}
        {c.cover && <Img src={c.cover} style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: '56% 50%'}} />}
      </div>
      <div style={{position: 'absolute', left: KV.w, top: 0, width: 10, height: TH, background: V.g}} />
      <At rp={rp} x={RX} y={56} cx={RX + 200} cy={78}>
        <Txt size={34} color={V.deep} ls={.2}>外滩·摄影展</Txt>
      </At>
      <At rp={rp} x={RX - 6} y={150} cx={RX + 200} cy={150 + tS / 2} k={1.15}><Txt size={tS} color={V.ink} ls={.04}>{c.main}</Txt></At>
      <At rp={rp} x={RX} y={150 + tS + 26} cx={RX + 200} cy={150 + tS + 44}><Txt size={TY.val} color={V.deep} w={600}>{sub}</Txt></At>
      <div style={{position: 'absolute', left: RX, top: 430, width: RW, borderTop: `3px solid ${V.mid}`}} />
      <At rp={rp} x={RX} y={456} cx={RX + 200} cy={480}>
        <div style={{display: 'flex', gap: 60}}>
          <div><Lb>场馆 VENUE</Lb><div style={{marginTop: 12}}><Txt size={30} color={V.ink}>第三站·上海</Txt></div></div>
          <div><Lb>票种 TICKET</Lb><div style={{marginTop: 12}}><Txt size={30} color={V.ink}>单人票</Txt></div></div>
        </div>
      </At>
      <CredFit c={c} x={RX} y={560} w={RW} h={60} rp={rp} max={30} />
      {/* 副券：ADMIT ONE 竖排、票号、条码 */}
      <At rp={rp} x={PX + 40} y={56} cx={PX + 110} cy={74}><Txt size={30} color={V.g} ls={.3}>副券</Txt></At>
      <div style={{position: 'absolute', left: PX + 40, top: 120, writingMode: 'vertical-rl'}}><Txt size={64} color={V.ink} ls={.16}>ADMIT ONE</Txt></div>
      <At rp={rp} x={PX + 140} y={130} cx={PX + 200} cy={170}><Lb>NO.</Lb><Txt size={80} color={V.mid} style={{marginTop: 10}}>{pad2(c.no)}</Txt></At>
      <div style={{position: 'absolute', left: PX + 132, top: TH - 56 - 64}}><Barcode w={TW - PX - 132 - 40} h={64} color={V.ink} /></div>
    </>
  );
};

// ═════════ 36 花神音游祭·演出票（第七轮，用户：「既然前面已经有小吃有摄影展，那音游这个……改成一个类似演唱会啊或者演出活动之类的」） ═════════
// 上海章成了吃（小吃店小票）、看（摄影展门票）、听（演出票）三种。照国内演出纸质票的版式：左边一整块海报（封面），右边演出名最大、
// 场馆和座位两格、署名；最下面一条音游的「判定线」和几道音符轨道当防伪底纹（只用浅色，不压字），海报边上一条镭射防伪带；副券是排座和条码。
// 场馆用真场馆「上海大舞台」（上海体育馆，演唱会常用）。
export const CT = {TW: 1320, TH: 640, PX: 1040};
const CT_KV = {w: 360};
const ConcertFace: React.FC<FaceProps> = ({c, rp, f}) => {
  const {TW, TH, PX} = CT, RX = CT_KV.w + 56, RW = PX - 50 - RX;
  const tS = fit(c.main, RW, 128, 96);
  const JL = TH - 76;                                        // 判定线
  const sheen = (((f ?? 0) / 90) % 1);
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      {/* 音游底纹：四道竖的音符轨道 + 一条横的判定线，轨道上几个长条音符（浅色） */}
      <svg width={TW} height={TH} style={{position: 'absolute', inset: 0}}>
        {[0, 1, 2, 3].map((i) => { const x = RX + 30 + i * (RW - 60) / 3; return <line key={i} x1={x} y1={70} x2={x} y2={JL} stroke={V.crd} strokeWidth={3} />; })}
        {[[0, 140, 60], [1, 220, 40], [2, 110, 90], [3, 300, 50], [1, 360, 40], [2, 330, 30]].map(([i, y, h], j) => { const x = RX + 30 + i * (RW - 60) / 3; return <rect key={j} x={x - 26} y={y} width={52} height={h} rx={10} fill={V.crd} />; })}
        <rect x={RX} y={JL - 3} width={PX - 40 - RX} height={6} rx={3} fill={V.light} />
      </svg>
      <div style={{position: 'absolute', left: 0, top: 0, width: CT_KV.w, height: TH, overflow: 'hidden', background: V.light}}>
        {/* 第九轮（用户：「想要放在这个演唱会的门票上，最好用这个」）：演出票的海报位放《我不曾忘记》原曲视频封面（没有字，更像演出海报） */}
        <Img src={huashenPoster} style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: '50% 40%'}} />
      </div>
      {/* 镭射防伪带：浅色渐变，一道亮光慢慢往下走 */}
      <div style={{position: 'absolute', left: CT_KV.w, top: 0, width: 16, height: TH, background: `linear-gradient(180deg, ${V.mid}, ${V.cream} ${sheen * 100}%, ${V.light} ${Math.min(100, sheen * 100 + 18)}%, ${V.mid})`}} />
      <At rp={rp} x={RX} y={48} cx={RX + 200} cy={66}>
        <div style={{display: 'flex', alignItems: 'center', gap: 22}}><Txt size={30} color={V.deep} ls={.2}>演出票</Txt><Lb>ADMIT ONE</Lb><FormText c={c} size={24} /></div>
      </At>
      <At rp={rp} x={RX - 6} y={118} cx={RX + 200} cy={118 + tS / 2} k={1.15}><Txt size={tS} color={V.ink} ls={.04}>{c.main}</Txt></At>
      <At rp={rp} x={RX} y={118 + tS + 34} cx={RX + 200} cy={118 + tS + 60}>
        <div style={{display: 'flex', gap: 56}}>
          <div><Lb>场馆 VENUE</Lb><div style={{marginTop: 12}}><Txt size={30} color={V.ink}>上海大舞台</Txt></div></div>
          <div><Lb>时间 TIME</Lb><div style={{marginTop: 12}}><Txt size={30} color={V.ink}>10.27 20:44</Txt></div></div>
        </div>
      </At>
      {/* 音游接力的署名很长：给一整块（判定线以上），从上往下排，不往副券里溢 */}
      <CredFit c={c} x={RX} y={118 + tS + 34 + LB + 60} w={RW} h={JL - 14 - (118 + tS + 34 + LB + 60)} rp={rp} max={26} min={22} />
      {/* 副券：区、排、座 */}
      <At rp={rp} x={PX + 40} y={48} cx={PX + 110} cy={66}><Txt size={30} color={V.g} ls={.3}>副券</Txt></At>
      <At rp={rp} x={PX + 40} y={116} cx={PX + 120} cy={200}>
        <Lb>内场 A 区</Lb>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 10, marginTop: 14}}><Txt size={84} color={V.deep} style={{lineHeight: .9}}>{pad2(c.station + 4)}</Txt><Txt size={30} color={V.ink}>排</Txt></div>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 10, marginTop: 14}}><Txt size={84} color={V.deep} style={{lineHeight: .9}}>{pad2(c.no + 20)}</Txt><Txt size={30} color={V.ink}>号</Txt></div>
      </At>
      <div style={{position: 'absolute', left: PX + 40, top: TH - 48 - 56}}><Barcode w={TW - PX - 80} h={56} color={V.ink} /></div>
    </>
  );
};

// ═════════ 39 硬板火车票（Edmondson 卡片票；照旧，加底纹、形式签去图标） ═════════
const HD = {TW: 1380, TH: 726};
const HD_COVER = {x: 1380 - PAD.x - 580, y: 150, w: 580, h: 326};
const HardFace: React.FC<FaceProps> = ({c, rp}) => {
  const {TW, TH} = HD, L = PAD.x;
  const colW = HD_COVER.x - GAP.out - L;
  const tS = fit(c.main, colW, TY.title, TY.titleMin);
  const yRoute = HD_COVER.y, yTitle = yRoute + TY.head + 40, yTag = yTitle + tS + 32;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <Guilloche x={0} y={90} w={TW} h={TH - 160} color={V.crd} n={10} period={180} />
      <div style={{position: 'absolute', inset: 18, border: `2px solid ${V.mid}`, borderRadius: 8}} />
      <At rp={rp} x={L} y={PAD.y} cx={L + 120} cy={PAD.y + 18}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 26}}><Txt size={TY.val} color={V.g} ls={.12}>上海铁路局</Txt><Txt size={TY.val} color={V.ink} ls={.6}>车票</Txt><Txt size={28} color={V.deep} w={600} style={{marginLeft: 30}}>限乘当日当次车</Txt></div>
      </At>
      <At rp={rp} x={TW - L - 300} y={PAD.y} cx={TW - L - 100} cy={PAD.y + 18}><div style={{width: 300, textAlign: 'right'}}><Txt size={TY.val} color={RED} ls={.1}>{`A0${pad2(c.station)}${pad2(c.no)}`}</Txt></div></At>
      <At rp={rp} x={L} y={yRoute} cx={L + 160} cy={yRoute + 26}>
        <div style={{display: 'flex', alignItems: 'center', gap: 22}}>
          <Txt size={TY.head} color={V.ink} ls={.3}>上海</Txt><Arrow w={110} /><Txt size={TY.head} color={V.ink} ls={.3}>成都</Txt>
        </div>
      </At>
      <At rp={rp} x={L - 4} y={yTitle} cx={L + 260} cy={yTitle + tS * .5} k={1.15}><Txt size={tS} color={V.ink}>{c.main}</Txt></At>
      <At rp={rp} x={L} y={yTag} cx={L + 160} cy={yTag + 18}>
        <div style={{display: 'flex', alignItems: 'center', gap: 24}}><Txt size={TY.val} color={V.ink} ls={.12}>K27次　硬座快速</Txt><FormText c={c} size={24} /></div>
      </At>
      <CredFit c={c} x={L} y={yTag + 44 + 40} w={1196 - 75 - 32 - L} h={TH - PAD.y - (yTag + 44 + 40)} rp={rp} align="bottom" max={30} />
      <CoverWin c={c} {...HD_COVER} rp={rp} frame={0} />
    </>
  );
};

// ═════════ 45 卧铺换票牌（照真实换票牌：小塑料牌，车厢铺位号特大；奶白牌，不再整块深绿；挂在横杆的 S 钩上，钉子去掉） ═════════
export const BR = {TW: 1300, TH: 640};
const BerthFace: React.FC<FaceProps> = ({c, rp}) => {
  const {TW, TH} = BR, L = 104;
  const BOX = {x: TW - 64 - 400, y: 128, w: 400, h: 330};
  const colW = BOX.x - 48 - L, tS = fit(c.main, colW, 140, 90);
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <div style={{position: 'absolute', left: 0, top: 0, width: TW, height: 96, background: V.g}} />
      <At rp={rp} x={L} y={28} cx={L + 160} cy={50}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 22}}><Txt size={30} color={V.cream} ls={.1}>成都铁路局</Txt><Txt size={40} color={V.cream} ls={.3}>卧铺换票证</Txt></div>
      </At>
      <At rp={rp} x={TW - L - 300} y={36} cx={TW - L - 150} cy={50}><div style={{width: 300, textAlign: 'right'}}><Lb color={V.cream}>K27 次　上海—成都</Lb></div></At>
      <At rp={rp} x={L} y={150} cx={L + 40} cy={162}><Lb>开往</Lb></At>
      <At rp={rp} x={L - 4} y={150 + LB + 22} cx={L + 260} cy={150 + LB + 22 + tS / 2} k={1.15}><Txt size={tS} color={V.ink}>{c.main}</Txt></At>
      <At rp={rp} x={L} y={150 + LB + 22 + tS + 30} cx={L + 100} cy={150 + LB + 22 + tS + 50}><FormText c={c} size={24} /></At>
      {/* 车厢、铺位号（第七轮，用户：「04号车09那个方块里面的排版似乎很糟糕」）：照真卧铺牌，车厢、铺位各占一格（小标签在上、大号数字居中），
          中间一道分隔线；下面一排「上 中 下」三格，中铺那格填实（真牌子是印好三格、在对应那格打孔或涂实） */}
      <div style={{position: 'absolute', left: BOX.x, top: BOX.y, width: BOX.w, height: BOX.h, borderRadius: 24, background: V.deep}} />
      <div style={{position: 'absolute', left: BOX.x + BOX.w / 2 - 1.5, top: BOX.y + 30, width: 3, height: 190, background: V.g}} />
      {[['车厢', pad2(c.station)], ['铺位', pad2(c.no)]].map(([lab, num], i) => (
        <At key={lab} rp={rp} x={BOX.x + i * BOX.w / 2} y={BOX.y + 30} cx={BOX.x + i * BOX.w / 2 + BOX.w / 4} cy={BOX.y + 120}>
          <div style={{width: BOX.w / 2, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
            <Lb color={V.light}>{lab}</Lb>
            <Txt size={120} color={V.cream} style={{lineHeight: 1, marginTop: 10}}>{num}</Txt>
          </div>
        </At>
      ))}
      <At rp={rp} x={BOX.x + 34} y={BOX.y + 236} cx={BOX.x + BOX.w / 2} cy={BOX.y + 274}>
        <div style={{width: BOX.w - 68, display: 'flex', justifyContent: 'space-between'}}>
          {['上', '中', '下'].map((t) => (
            <div key={t} style={{width: 96, height: 62, borderRadius: 12, boxSizing: 'border-box', border: `3px solid ${V.light}`, background: t === '中' ? V.cream : 'transparent', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
              <Txt size={38} color={t === '中' ? V.deep : V.light} ls={.1}>{t}</Txt>
            </div>
          ))}
        </div>
      </At>
      <div style={{position: 'absolute', left: L, top: TH - 44 - 100 - 24, width: TW - L * 2, borderTop: `3px solid ${V.mid}`}} />
      <CredFit c={c} x={L} y={TH - 44 - 100} w={TW - L * 2 - 210} h={100} rp={rp} max={28} />
    </>
  );
};
/** 卧铺牌外形：圆角 + 上缘一个挂孔（孔外一圈金属垫圈另画） */
export const BR_HOLE = {x: BR.TW / 2, y: 48, r: 20};
const berthPath = () => roundRect(BR.TW, BR.TH, 40) + ` M${BR_HOLE.x - BR_HOLE.r},${BR_HOLE.y} A${BR_HOLE.r},${BR_HOLE.r} 0 1 0 ${BR_HOLE.x + BR_HOLE.r},${BR_HOLE.y} A${BR_HOLE.r},${BR_HOLE.r} 0 1 0 ${BR_HOLE.x - BR_HOLE.r},${BR_HOLE.y} Z`;

// ═════════ 50 登机牌（照以前登机牌实验的精度：防伪底纹、花环、翻牌航班号、机读码带、签名；副联） ═════════
const BD = {TW: 1240, TH: 620, PX: 930};
const Flap: React.FC<{ch: string; s: number}> = ({ch, s}) => (
  <div style={{position: 'relative', width: s * .72, height: s, borderRadius: 6, background: V.cream, boxShadow: `inset 0 -3px 0 ${V.mid}`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
    <Txt size={s * .7} color={V.deep}>{ch}</Txt>
    <div style={{position: 'absolute', left: 0, right: 0, top: s / 2 - 1, height: 2, background: V.mid}} />
  </div>
);
const BoardFace: React.FC<FaceProps> = ({c, f, rp}) => {
  const {TW, TH, PX} = BD, L = 56;
  const tS = fit(c.main, PX - L - 300, 104, 80);
  const BAND = 150;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      {/* 防伪底纹：机身一片细波纹 + 右边一枚花环（只用浅色，不压字） */}
      <Guilloche x={0} y={BAND + 20} w={TW} h={TH - BAND - 40} color={V.crd} n={12} period={240} f={f} />
      {/* 抬头色带 */}
      <div style={{position: 'absolute', left: 0, top: 0, width: TW, height: BAND, background: V.g}} />
      <div style={{position: 'absolute', left: 0, top: BAND - 10, width: TW, height: 4, background: V.cream, opacity: .8}} />
      <At rp={rp} x={L} y={26} cx={L + 200} cy={40}>
        <div style={{display: 'flex', alignItems: 'center', gap: 14}}><Clover s={34} color={V.cream} /><Txt size={30} color={V.cream} ls={.1}>四川航空</Txt><Lb color={V.light} style={{marginLeft: 18}}>登机牌 · BOARDING PASS</Lb></div>
      </At>
      <At rp={rp} x={L} y={72} cx={L + 300} cy={100}>
        <div style={{display: 'flex', alignItems: 'center', gap: 22}}>
          <Txt size={64} color={V.cream} ls={.06}>CTU</Txt>
          <svg width={150} height={30} style={{overflow: 'visible'}}><path d="M4,15 H138" stroke={V.cream} strokeWidth={4} strokeDasharray="2 12" strokeLinecap="round" /><path d="M118,4 L142,15 L118,26" stroke={V.cream} strokeWidth={4} fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
          <Txt size={64} color={V.cream} ls={.06}>TXN</Txt>
        </div>
      </At>
      <At rp={rp} x={PX - 300} y={36} cx={PX - 150} cy={80}>
        <div style={{width: 260, display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: 10}}>
          <Lb color={V.light}>航班 FLIGHT</Lb>
          <div style={{display: 'flex', gap: 6}}>{'NH05'.split('').map((ch, i) => <Flap key={i} ch={ch} s={64} />)}</div>
        </div>
      </At>
      {/* 第七轮（47，用户：左半边信息量太大、没有层级）：城市名一行（色带里已有 CTU → TXN）、签名、机读码带（那是护照上的，登机牌没有）、花环都去掉；
          只留三级：色带（航空公司、航线、航班）→ 节目名最大 → 署名小字 */}
      <At rp={rp} x={L} y={BAND + 52} cx={L + 40} cy={BAND + 64}><div style={{display: 'flex', alignItems: 'center', gap: 24}}><Lb>目的地 DESTINATION</Lb><FormText c={c} size={24} /></div></At>
      <At rp={rp} x={L - 4} y={BAND + 52 + LB + 18} cx={L + 260} cy={BAND + 90 + tS / 2} k={1.15}><Txt size={tS} color={V.ink}>{c.main}</Txt></At>
      <CredFit c={c} x={L} y={BAND + 52 + LB + 18 + tS + 30} w={PX - L - 280} h={TH - 52 - (BAND + 52 + LB + 18 + tS + 30)} rp={rp} max={26} align="bottom" />
      {/* 副联 */}
      <At rp={rp} x={PX + 40} y={30} cx={PX + 110} cy={50}><Txt size={30} color={V.cream} ls={.3}>副联</Txt></At>
      <At rp={rp} x={PX + 40} y={BAND + 26} cx={PX + 110} cy={BAND + 120}>
        <div><Lb>登机口 GATE</Lb><Txt size={44} color={V.ink} style={{marginTop: 10}}>{pad2(c.station)}</Txt></div>
        <div style={{marginTop: 26}}><Lb>座位 SEAT</Lb><Txt size={112} color={V.deep} style={{marginTop: 8, lineHeight: .86}}>{`${pad2(c.no)}A`}</Txt></div>
      </At>
      <div style={{position: 'absolute', left: PX + 40, top: TH - 52 - 62}}><Barcode w={TW - PX - 80} h={62} color={V.ink} /></div>
    </>
  );
};

// ═════════ 58 人是猫·集章卡（照用户线下的集章卡：VISA 入境签证页） ═════════
// 用户的成品：上一条主绿色带（VISA 入境签证 / SUMERU → EARTH），左边圆角照片框（这里放《人是猫》的封面当证件照），
// 字段「持证人 HOLDER」「航班 FLIGHT」「集章站点 STOPS」，一排取景框章位（四角四芒星 + 圆点），底下一条机读码带 + 条码。
export const VS = {TW: 1240, TH: 800};
/** 第九轮：签证卡的纵向排布——色带下沿 165 → 标签行(24) → 18 → 节目名(132) → 章位(75) → 16 → 站名(28) → 底带 688，三段空白相等（各 ≈ 77），
 *  所以章位中线从 536 挪到 530 */
const VS_G = (688 - 165 - (24 + 18 + 132 + 75 + 16 + 28)) / 3;
const VS_Y = {lab: 165 + VS_G, title: 165 + VS_G + 24 + 18};
export const VS_SLOT = (i: number) => ({x: 190 + i * 215, y: VS_Y.title + 132 + VS_G + 75 / 2});
const SLOT_W = 150;
const Viewfinder: React.FC<{x: number; y: number; w: number; color?: string}> = ({x, y, w, color = V.g}) => {
  const h = w / 2, star = (cx: number, cy: number, r: number) => `M${cx},${cy - r} Q${cx},${cy} ${cx + r},${cy} Q${cx},${cy} ${cx},${cy + r} Q${cx},${cy} ${cx - r},${cy} Q${cx},${cy} ${cx},${cy - r} Z`;
  const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
  return (
    <svg width={w + 40} height={w + 40} style={{position: 'absolute', left: x - h - 20, top: y - h - 20, overflow: 'visible'}}>
      <g transform={`translate(${h + 20} ${h + 20})`}>
        <rect x={-h} y={-h} width={w} height={w} fill="none" stroke={color} strokeWidth={3} />
        {corners.map(([sx, sy], i) => (
          <g key={i}>
            <path d={star(sx * h, sy * h, 14)} fill={color} />
            {[22, 34].map((d) => <React.Fragment key={d}><circle cx={sx * (h - d)} cy={sy * h} r={4.2} fill={color} /><circle cx={sx * h} cy={sy * (h - d)} r={4.2} fill={color} /></React.Fragment>)}
          </g>
        ))}
      </g>
    </svg>
  );
};
const VisaFace: React.FC<FaceProps> = ({c, rp}) => {
  const {TW, TH} = VS, BAND = 150, PHOTO = {x: 64, y: 58, w: 196, h: 236}, RX = 304, MRZ = {y: TH - 112, h: 112};
  const field = (x: number, y: number, label: string, value: string) => (
    <At rp={rp} x={x} y={y} cx={x + 100} cy={y + 30}><Lb>{label}</Lb><div style={{marginTop: 10}}><Txt size={32} color={V.ink}>{value}</Txt></div></At>
  );
  const stops = ['北京', '重庆', '上海', '成都', '黄山'];
  const tS = fit(c.main, 420, 132, 96);
  // 第七轮（55，用户：照入境签证做是对的，但信息太杂——那是拿在手上的印刷品，视频在手机上看画面很小，要精简、分层）：
  //   去掉 SUMERU → EARTH、持证人 / 航班 / 集章站点三格、备注、ENTRY 编号、机读码两行；只留三级：VISA 抬头 → 节目名最大（署名在右边小字）→ 五个章位和站名
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <div style={{position: 'absolute', left: 0, top: 0, width: TW, height: BAND, background: V.g}} />
      <div style={{position: 'absolute', left: 0, top: BAND + 8, width: TW, height: 7, background: V.g}} />
      <At rp={rp} x={RX} y={34} cx={RX + 200} cy={80}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 22}}><Txt size={88} color={V.cream} ls={.04}>VISA</Txt><Txt size={42} color={V.cream} ls={.1}>入境签证</Txt></div>
      </At>
      {/* 证件照：人是猫的封面（取纳西妲那一块） */}
      <div style={{position: 'absolute', left: PHOTO.x - 10, top: PHOTO.y - 10, width: PHOTO.w + 20, height: PHOTO.h + 20, borderRadius: 26, background: V.light, border: `4px solid ${V.g}`, boxSizing: 'border-box'}} />
      <div style={{position: 'absolute', left: PHOTO.x, top: PHOTO.y, width: PHOTO.w, height: PHOTO.h, borderRadius: 18, overflow: 'hidden', background: V.light}}>
        {c.cover && <Img src={c.cover} style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: '82% 30%'}} />}
      </div>
      {/* 第九轮（用户 55：「人是猫到下面盖章框为什么会有这么大的间距，这不符合设计原则。设计原则是间距尽量相等」）：
          抬头色带下沿（158）→ 标签行 → 节目名 → 章位 → 站名 → 底带（688），三段空白相等（约 77） */}
      <At rp={rp} x={RX} y={VS_Y.lab} cx={RX + 80} cy={VS_Y.lab + 12}><div style={{display: 'flex', alignItems: 'center', gap: 18}}><Lb>节目 PROGRAM</Lb><FormText c={c} size={24} /></div></At>
      <At rp={rp} x={RX - 6} y={VS_Y.title} cx={RX + 160} cy={VS_Y.title + tS / 2} k={1.15}><Txt size={tS} color={V.ink}>{c.main}</Txt></At>
      <CredFit c={c} x={RX + 470} y={VS_Y.lab + 4} w={TW - 64 - RX - 470} h={200} rp={rp} max={28} />
      {/* 五个取景框章位 */}
      {stops.map((s, i) => {
        const p = VS_SLOT(i);
        return (
          <React.Fragment key={s}>
            <Viewfinder x={p.x} y={p.y} w={SLOT_W} />
            <At rp={rp} x={p.x - 90} y={p.y + SLOT_W / 2 + 16} cx={p.x} cy={p.y + 100}><div style={{width: 180, display: 'flex', justifyContent: 'center'}}><Txt size={28} color={V.g}>{s}</Txt></div></At>
          </React.Fragment>
        );
      })}
      {/* 底边一条浅色带 + 条码（照用户成品的位置；机读码两行字去掉） */}
      <div style={{position: 'absolute', left: 0, top: MRZ.y, width: TW, height: MRZ.h, background: V.light}} />
      <div style={{position: 'absolute', left: TW - 64 - 220, top: MRZ.y + 20}}><Barcode w={220} h={72} color={V.ink} /></div>
    </>
  );
};

// ═════════ 57 森林之梦·黄山风景区门票（10-26） ═════════
// 照国内景区纸质门票（黄山老门票、张家界、陈家祠那一路）：正券上半一张横的风景照、景区名印在照片上，下面一条白底印说明；右边沿打孔线是副券。
// 照片换成扁平印刷画（ScenicPrint：峰林、云海、迎客松）；节目名当「景点名」印在照片的天上（全票最大），形式签贴在它下面；
// 下半白底只放署名（六组、十二位画师，排成两栏）；副券只留「副券」、序号（浅色）、站名、章、条码。票价、监制单位、游览须知都不印（手机上看是噪音）。
// 看的顺序：节目名 → 风景印图 → 章 → 署名
export const SC = {TW: SW, TH: 720, PX: 1110};
const SC_PHOTO = {h: 404};
/** 门票下半的署名：短的四组两两并排（左右两栏），名字长的组（一栏放不下的）占一整行、按名字折行。字 26，标签 24 */
const ScenicCred: React.FC<{c: CardInfo; x: number; y: number; w: number; rp?: RippleSrc}> = ({c, x, y, w, rp}) => {
  const S = 26, LH = S * 1.22, ROWG = 14, COLW = w * .5;
  const labW = (rows: [string, string][]) => Math.max(...rows.map(([r]) => measure(r, TY.lab, 600) + r.length * TY.lab * .18)) + 16;
  const wide = c.credits.filter(([r, n]) => measure(n, S) > COLW - labW([[r, n]]) - 24), short = c.credits.filter((r) => !wide.includes(r));
  const left = short.filter((_, i) => i % 2 === 0), right = short.filter((_, i) => i % 2 === 1);
  const lwA = labW([...left, ...wide]), lwB = right.length ? labW(right) : 0;
  const wrap = (n: string, maxW: number) => {
    const out: string[] = [''];
    for (const nm of n.split('、').map((s, i, a) => s + (i < a.length - 1 ? '、' : ''))) {
      if (out[out.length - 1] && measure(out[out.length - 1] + nm, S) > maxW) out.push('');
      out[out.length - 1] += nm;
    }
    return out;
  };
  const cells: {lx: number; nx: number; y: number; r: string; lines: string[]}[] = [];
  let yy = 0;
  for (let i = 0; i < Math.max(left.length, right.length); i++) {
    if (left[i]) cells.push({lx: 0, nx: lwA, y: yy, r: left[i][0], lines: [left[i][1]]});
    if (right[i]) cells.push({lx: COLW, nx: COLW + lwB, y: yy, r: right[i][0], lines: [right[i][1]]});
    yy += LH + ROWG;
  }
  for (const [r, n] of wide) {
    const lines = wrap(n, w - lwA);
    cells.push({lx: 0, nx: lwA, y: yy, r, lines});
    yy += lines.length * LH + ROWG;
  }
  return (
    <At rp={rp} x={x} y={y} cx={x + w / 2} cy={y + yy / 2}>
      <div style={{position: 'relative', width: w, height: yy - ROWG}}>
        {cells.map((cl) => (
          <React.Fragment key={cl.r}>
            <div style={{position: 'absolute', left: cl.lx, top: cl.y + .86 * (S - TY.lab)}}><Lb>{cl.r}</Lb></div>
            {cl.lines.map((ln, li) => <div key={li} style={{position: 'absolute', left: cl.nx, top: cl.y + li * LH}}><Txt size={S} color={V.ink}>{ln}</Txt></div>)}
          </React.Fragment>
        ))}
      </div>
    </At>
  );
};
const ScenicFace: React.FC<FaceProps> = ({c, rp}) => {
  const {TW, TH, PX} = SC, L = 64, SX = PX + 48;
  const tS = fit(c.main, 590, 140, 110);
  const yHead = 48, yTitle = 108, yForm = yTitle + tS + 26;
  const yCred = SC_PHOTO.h + 46;
  return (
    <>
      <div style={{position: 'absolute', inset: 0, background: V.cream}} />
      <Guilloche x={0} y={SC_PHOTO.h + 20} w={TW} h={TH - SC_PHOTO.h - 40} color={V.crd} n={8} period={260} />
      <div style={{position: 'absolute', left: 0, top: 0, width: PX, height: SC_PHOTO.h, overflow: 'hidden'}}><ScenicPrint w={PX} h={SC_PHOTO.h} id={`sp-${c.id}`} /></div>
      {/* 照片上印的景区名（左上，小一档）和景点名（节目名） */}
      <At rp={rp} x={L} y={yHead} cx={L + 160} cy={yHead + 18}>
        <div style={{display: 'flex', alignItems: 'baseline', gap: 18}}><Txt size={36} color={V.deep} ls={.14}>黄山风景区</Txt><Txt size={30} color={V.ink} ls={.4}>门票</Txt></div>
      </At>
      <At rp={rp} x={L - 6} y={yTitle} cx={L + 260} cy={yTitle + tS / 2} k={1.15}><Txt size={tS} color={V.ink} ls={.04}>{c.main}</Txt></At>
      <At rp={rp} x={L} y={yForm} cx={L + 80} cy={yForm + 14}><FormText c={c} size={30} /></At>
      <div style={{position: 'absolute', left: 0, top: SC_PHOTO.h, width: PX, height: 8, background: V.g}} />
      {/* 署名（六组、十二位画师）：手排成两栏，长的两组（演唱、画师）各占一整行；标签一栏对齐，名字一栏对齐 */}
      <ScenicCred c={c} x={L} y={yCred} w={PX - L - 56} rp={rp} />
      {/* 副券 */}
      <At rp={rp} x={SX} y={yHead} cx={SX + 60} cy={yHead + 18}><Txt size={30} color={V.g} ls={.3}>副券</Txt></At>
      <At rp={rp} x={SX} y={122} cx={SX + 80} cy={180}>
        <Lb>NO.</Lb><Txt size={112} color={V.mid} ls={-.02} style={{lineHeight: .82, marginTop: 12}}>{pad2(c.no)}</Txt>
      </At>
      <At rp={rp} x={SX} y={272} cx={SX + 100} cy={290}><Txt size={TY.val} color={V.ink}>{`第${'零一二三四五六'[c.station]}站·${c.city}`}</Txt></At>
      <div style={{position: 'absolute', left: SX, top: TH - 48 - 60}}><Barcode w={TW - SX - 48} h={60} color={V.ink} /></div>
    </>
  );
};

const [CB_MAIN, CB_STUB] = perfPaths(CB.TW, CB.TH, CB.PX);
const [BT_MAIN, BT_STUB] = perfPaths(BT.TW, BT.TH, BT.PX);
const [EX_MAIN, EX_STUB] = perfPaths(EX.TW, EX.TH, EX.PX);
const [BD_MAIN, BD_STUB] = perfPaths(BD.TW, BD.TH, BD.PX);
const [CT_MAIN, CT_STUB] = perfPaths(CT.TW, CT.TH, CT.PX);
const [SC_MAIN, SC_STUB] = perfPaths(SC.TW, SC.TH, SC.PX);

export const R5S: Record<R5Id, R5> = {
  metro: {id: 'metro', name: '地铁单程票', ...MT, PX: MT.TW, rest: {x: 830, y: 250}, main: roundRect(MT.TW, MT.TH, 44), stub: null, Face: MetroFace, seal: {x: 800, y: 300, w: 190}, mode: 'eject'},
  crh: {id: 'crh', name: '高铁票', ...CRH, PX: CRH.TW, rest: mid(CRH.TW, CRH.TH), main: notchCard(CRH.TW, CRH.TH), stub: null, Face: CrhFace, seal: {x: 1176, y: 600, w: 190}, mode: 'hand'},
  cable: {id: 'cable', name: '索道票', ...CB, rest: mid(CB.TW, CB.TH), main: CB_MAIN, stub: CB_STUB, Face: CableFace, seal: {x: CB.PX, y: 420, w: 190}, mode: 'hand'},
  boat: {id: 'boat', name: '船票', ...BT, rest: mid(BT.TW, BT.TH), main: BT_MAIN, stub: BT_STUB, Face: BoatFace, seal: {x: 1262, y: 566, w: 170}, mode: 'hand'},
  meal: {id: 'meal', name: '小吃店小票', ...ML, PX: ML.TW, rest: {x: 1100, y: 952 - (ML.TH - 36)}, main: mealPath(), stub: null, Face: MealFace, seal: {x: 436, y: 732, w: 128}, mode: 'feed'},
  expo: {id: 'expo', name: '摄影展门票', ...EX, rest: mid(EX.TW, EX.TH), main: EX_MAIN, stub: EX_STUB, Face: ExpoFace, seal: {x: 1327, y: 400, w: 170}, mode: 'hand'},
  concert: {id: 'concert', name: '演出票', ...CT, rest: mid(CT.TW, CT.TH), main: CT_MAIN, stub: CT_STUB, Face: ConcertFace, seal: {x: CT_KV.w - 70, y: CT.TH - 120, w: 160}, mode: 'hand'},
  hard: {id: 'hard', name: '硬板火车票', ...HD, PX: HD.TW, rest: mid(HD.TW, HD.TH), main: roundRect(HD.TW, HD.TH, 12) + ` M${HD.TW - 92},116 a16,16 0 1 0 32,0 a16,16 0 1 0 -32,0 Z`, stub: null, Face: HardFace, seal: {x: 1196, y: 604, w: 180}, mode: 'hand'},
  berth: {id: 'berth', name: '卧铺换票证', ...BR, PX: BR.TW, rest: {x: (1920 - BR.TW) / 2, y: 236}, main: berthPath(), stub: null, Face: BerthFace, seal: {x: 1150, y: 548, w: 170}, mode: 'hang'},
  board: {id: 'board', name: '登机牌', ...BD, rest: {x: 130, y: 250}, main: BD_MAIN, stub: BD_STUB, Face: BoardFace, seal: {x: BD.PX - 150, y: 312, w: 170}, mode: 'eject'},
  scenic: {id: 'scenic', name: '景区门票', ...SC, rest: mid(SC.TW, SC.TH), main: SC_MAIN, stub: SC_STUB, Face: ScenicFace, seal: {x: SC.PX + 165, y: 470, w: 180}, mode: 'hand'},
  visa: {id: 'visa', name: '集章卡', ...VS, PX: VS.TW, rest: {x: (1920 - VS.TW) / 2, y: 112}, main: roundRect(VS.TW, VS.TH, 22), stub: null, Face: VisaFace, seal: {x: VS_SLOT(4).x, y: VS_SLOT(4).y, w: 136}, mode: 'hand'},
};
export const r5Of = (c: CardInfo) => R5S[R5_OF[c.id] ?? 'crh'];

/** 章：svg 会话的地标章，章红墨；集章卡上前四站已盖（深绿墨），落下的是黄山 */
export const Seal5: React.FC<{c: CardInfo; k: R5; sd: TicketSeed; seal: {s: number; o: number}}> = ({c, k, sd, seal}) => {
  if (seal.o <= 0) return null;
  const w = k.seal.w;
  return (
    <div style={{position: 'absolute', left: k.seal.x + sd.stDx * .5 - w / 2, top: k.seal.y + sd.stDy * .5 - w / 2, width: w, height: w, opacity: Math.min(1, seal.o / .92) * .94, transform: `rotate(${sd.stRot * .6}deg) scale(${seal.s})`}}>
      <Stamp city={cityOf(c)} ink={k.seal.ink ?? 'red'} size={w} id={`s5-${c.id}`} />
    </div>
  );
};

/** 集章卡上已经盖好的前四枚（深绿墨，各自歪一点） */
export const VisaStamps: React.FC<{c: CardInfo}> = ({c}) => (
  <>
    {(['beijing', 'chongqing', 'shanghai', 'chengdu'] as StampCity[]).map((city, i) => {
      const p = VS_SLOT(i), w = 136;
      return <div key={city} style={{position: 'absolute', left: p.x - w / 2 + [4, -6, 2, -3][i], top: p.y - w / 2 + [-4, 5, -2, 6][i], transform: `rotate(${[-9, 7, -4, 11][i]}deg)`, opacity: .9}}><Stamp city={city} ink="green" size={w} date={`0${i + 1}`} id={`vs-${c.id}-${city}`} /></div>;
    })}
  </>
);

/** 一张票：两层投影 + 白边；章印在纸上（各块各自裁） */
/** hole = 剪出来的孔（evenodd 挖空，加在正券外形上）；cut = 正券外面再套一层 polygon 裁（剪角）；over = 印在正券纸上的东西（盖的「已检」章） */
/** mainExtra / stubExtra（第七轮）：跟着那一块票走、但不被票的轮廓裁掉的东西（回形针夹着的照片会伸出票边） */
export const Body5: React.FC<FaceProps & {k: R5; stubTf?: string; hideStub?: boolean; sheen?: React.ReactNode; flat?: boolean; hole?: string; stubHole?: string; cut?: string; over?: React.ReactNode; mainExtra?: React.ReactNode; stubExtra?: React.ReactNode}> = ({k, stubTf = '', hideStub = false, sheen, flat, hole, stubHole, cut, over, mainExtra, stubExtra, ...p}) => {
  const piece = (path0: string, tf: string, origin: string, isMain: boolean) => {
    const path = isMain ? (hole ? `${path0} ${hole}` : path0) : (stubHole ? `${path0} ${stubHole}` : path0);
    return (
      <div data-piece={isMain ? 'main' : 'stub'} style={{position: 'absolute', inset: 0, transform: tf, transformOrigin: origin, clipPath: isMain && cut ? cut : undefined}}>
        <div style={{position: 'absolute', inset: 0, clipPath: `path(evenodd, '${path}')`}}>
          <k.Face {...p} />
          {k.id === 'visa' && <VisaStamps c={p.c} />}
          <svg width={k.TW} height={k.TH} style={{position: 'absolute', left: 0, top: 0}}><path d={path} fill="none" stroke="#ffffff" strokeOpacity={.7} strokeWidth={6} /></svg>
          <Seal5 c={p.c} k={k} sd={p.sd} seal={p.seal} />{isMain && over}{sheen}
        </div>
        {isMain ? mainExtra : stubExtra}
      </div>
    );
  };
  const stub = k.stub && !hideStub ? k.stub : null;
  return (
    <div data-card={k.id} style={{position: 'absolute', left: 0, top: 0, width: k.TW, height: k.TH}}>
      <div style={{position: 'absolute', inset: 0, filter: flat ? undefined : CARD_SHADOW}}>
        {piece(k.main, '', '0 0', true)}
        {stub && piece(stub, stubTf, `${k.PX}px ${k.TH}px`, false)}
      </div>
    </div>
  );
};
