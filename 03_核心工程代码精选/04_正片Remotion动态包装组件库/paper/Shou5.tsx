// 检查点 5·收卡第五版（合成 W5-<节目 id>，150 帧）。旧的 T2（ShouT.tsx）原样留着。
// 用户 10-25：收卡不是每个都要；撕副券好，但别每次都撕，想更多形式承载「收集」；一叠票里有的带节目信息有的不带，不公平——
//   所以不再收成一叠：每次只有这一张票，做一个这种票在现实里用完以后会有的动作（每张不一样）：
//     高铁票  检票钳在票边剪一个梯形缺口      索道票  撕副券（用户点名好的那个）
//     船票    剪角                            小票    对折收起来
//     展览票  盖「已检」章                    硬板票  插进透明票夹
//     卧铺牌  翻过来：换回车票                登机牌  登机口扫码、「已登机」
//     集章卡  护照合上
//   开头接节目：用 transit 转场库的「转出」（第 0 帧 = 节目最后一帧，不用封面），每段挑的种类不和前后连着重复；
//   结尾整组往左转走，最后 8 帧只剩背景（换站从同一片背景起步）。
import React from 'react';
import {AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {Baomu5, PROG_PH, V5_TOTAL} from './Baomu5';
import {EASE, Txt, V, prog} from '../../travel/kit';
import {bez} from '../../lib/motion';
import {TravelBack, TravelFront, subjectStyle} from '../bg/TravelSpace';
import {OutKind, PhotoLand, ProgOut, progFrame} from '../transit/Trans';
import {card} from './data';
import {seedOf} from './Baomu';
import {BG_OF} from './BaomuT';
import {BR, BR_HOLE, BT_PC, Body5, ML, R5, VS, r5Of} from './Ride5';
import {PERSP, Pose3, breathe, exit3, tf3} from './Card3D';
import {Aff, PaperClip, PhotoPrint, about, angleOf, ap, clipSwing, css, inv, mul, printSize, rot, sc, tr} from './ClipPhoto';
import {slowCam} from '../bg/TravelSpace';
import {mix} from '../svg/style';
import {SnackCounter} from '../svg/SnackCounter';
import {ConcertBack} from './ConcertScene';
import {EmuDoor} from '../svg/EmuDoor';
import {TicketPunch} from '../svg/TicketPunch';
import {JournalCollage, JournalPage, MemoStamp} from './Journal';
import {LETTER_DRIFT, LetterCityDay} from '../anchor/Letters';
import {PaperClipBack, PaperClipFront} from '../svg/PaperClip';
// 蜜糖的曲调最后几秒是暗的（_lastlit 也只有 34 的亮度），照片显影到节目第 147 秒的成绩页（亮、认得出是这个节目）
import mitangLit from './covers/mitang-lit-147s.jpg';
const LIT: Record<string, string> = {'item-mitang': mitangLit};

export const SHOU5_TOTAL = 150;
const G = 60, EXIT_AT = 108, EXIT = 34;
const RED = '#a6584a';

/** 转出用转场库的哪一种（前面那张报幕卡的转入、后面那一镜都不重样） */
export const TRANS_OUT: Record<string, OutKind | undefined> = {
  'pend-doudou': undefined, 'item-zuikeai': 'photo', 'item-xukong': undefined, 'item-mitang': 'photo', 'item-huayushu': 'photo',
  'item-huashenyinyou': undefined, 'item-yiqiannian': undefined, 'item-hongshi': 'photo', 'item-renshimao': 'flap',
};
/** 票在收卡里停的位置（中心）和缩放；照片落在哪。
 *  检查点 6：票一律原大（缩到 0.76–0.84 时 24 的标签只剩 18–20，1080 下最小字要 24）；照片放在票旁边的空里，不压票上的字 */
const LAY: Partial<Record<R5['id'], {cx: number; cy: number; s: number; photo?: PhotoLand}>> = {
  // 第七轮：照片落在副券右上、上边和票的上沿齐，伸出票的右边；落定那一帧回形针从上沿夹住它（见下面 CLIP_OUT）
  cable: {cx: 860, cy: 560, s: 1, photo: {x: 1636, y: 318, w: 380, rot: 6}},
  meal: {cx: 1200, cy: 540, s: 1, photo: {x: 580, y: 430, w: 640, rot: -4}},
  // 第七轮（49）：照片的左上角压在登机牌右上角、被回形针夹住，大半伸在票外
  board: {cx: 760, cy: 560, s: 1, photo: {x: 1440, y: 365, w: 400, rot: -1.5}},     // 第九轮：照片上沿和登机牌上沿对齐（按票停稳的 −1.5° 算的），回形针跨在这条边上；第十一轮（用户 49：「照片和登机牌重叠的更多一些」）：叠的那截从约 80 px 加到约 160 px
  // 第七轮（33）：手帐上，票偏左下，照片用和纸胶带贴在右上、压住副券一角（手帐拼贴本来就是叠着贴）
  expo: {cx: 880, cy: 600, s: 1, photo: {x: 1530, y: 290, w: 430, rot: 5}},
};
const layOf = (k: R5) => LAY[k.id] ?? {cx: 960, cy: 545, s: 1};
/** 第七轮（44，用户：「站台门还是有点怪……这个地方是想用地铁吗？……要找和票据更加相关的专场」）：一千年以后最后一帧是全黑的，
 *  转出做成卧铺车厢天亮开灯——先亮牌子上的一点夜灯，再一排排亮起顶灯（每亮一排闪一下），和 42 报幕卡的熄灯前后对称 */
const LIGHTS_ON = new Set(['item-yiqiannian']);
/** 第十轮：44 的背景换成 45 成都夜景的白天版（anchor/Letters 的 LetterCityDay），最后一帧和 45 第 0 帧同一幅画；没有近景 */
const CITY_DAY = new Set(['item-yiqiannian']);
const LON_D = 56;
// 第九轮（用户 44：「刚开始的时候从黑屏到能够看清现在的画面，好像也有一顿一顿的感觉」）：分档亮灯改成平滑渐亮（和 42 的渐黑对称）
const lightsOnDark = (t: number) => 1 - bez(.42, 0, .58, 1)(Math.max(0, Math.min(1, t / (LON_D - 6))));

/** 第七轮（33，用户：撕票「把纳西妲角色给P成两半了」「你是想检在摄影展检测什么呢？……或者用手帐之类的做收集？这个意象似乎还没有用过」）：
 *  花与书的收卡放在一页手帐上（点阵纸、左边一排线圈）：节目最后一帧缩成照片、用和纸胶带贴在手帐上（胶带贴在纸上，不是贴在天上），
 *  再在手帐上盖一枚外滩摄影展的纪念章（展览现场给观众盖手帐的那种），不盖「已检」 */
const JOURNAL = new Set(['item-huayushu']);
// 第九轮：JournalPage、MemoStamp 挪到 Journal.tsx（33 换成整页拼贴手帐 JournalCollage）

/** 第七轮（19，用户：「十九的这个收卡就可以成为另一张照片，也被回形针夹在票上，然后一起随着票根撕下飞走」）：
 *  节目最后一帧缩成照片落到副券上，落定那一帧（CLIP_H）照片交给副券自己画、回形针夹上；撕副券时照片跟着票根一起飞走，绕夹子扑动 */
const CLIP_OUT = new Set(['item-zuikeai', 'item-hongshi']);
const CLIP_H = 42;                                   // 照片转场里照片落定（e = 1）的那一帧
/** 回形针在副券上的位置（票的局部坐标）：从上沿往下夹，夹住的那一点（照片绕它转） */
const CLIP_AT = {x: 1372, y: -14, pivotY: 46};
/** 第七轮（30，用户：照片用胶带贴在天上不对，「是不是应该给它粘到某一个板子上」；小票突然对折看不懂，「换成更有内涵的」）：
 *  蜜糖的曲调收卡放进 svg 会话画的老上海小吃店（夜里，柜台外往里看）：节目最后一帧缩成照片，用图钉别在墙上软木留言板的空位上；
 *  小票被收银的人插到柜台上的单据插针上（老式小吃店收单子就是这样）——票飞到针尖上方，往下一按，针穿过小票，小票顺着针落到旧单子上、倒平 */
const SNACK = new Set(['item-mitang']);
const SNACK_LAY = {cx: 1150, cy: 520, s: .72, photo: {x: 691, y: 430, w: 228, rot: -3}};
const SPIKE_TIP = {x: 1352, y: 500}, SPIKE_STACK = 736, SNACK_HOLE_Y = 70;
const NEEDLE = mix(V.light, V.mid, .5);                 // 和 svg 会话画的针同色
/** 第七轮（38，用户：「在这个地方根本没有飞机的，你放飞机舷窗干什么」）：花神音游祭的收卡在演唱会舞台前——第 0 帧节目最后一帧铺满（其实是舞台大屏），
 *  镜头往后拉出舞台和满场荧光棒、票升起来 → 票插进透明卡套（看完演出收藏票）→ 甩镜头到上海的天（= 39 换站第 0 帧，背景和原来一样） */
const STAGE_OUT = new Set(['item-huashenyinyou']);
const STAGE_OUT_D = 56, WHIP0 = 110, WHIP_D = 28;
/** 49 登机牌：夹在右上角（副联右沿往里 18 px） */
const CLIP_AT_BOARD = {x: 1160, y: 0, pivotY: 46};   // 第九轮：新回形针的夹口在登机牌上沿（照片上沿和它对齐），x 落在照片和票叠着的那一截里（第十一轮叠得多了，跟着往左挪到那一截正中）
/** 照片转场（Trans 的 Photo）在第 t 帧画的照片：外框局部坐标 → 屏幕（落定以后 ry、rx 都是 0；不算呼吸） */
const photoScreen = (land: PhotoLand, t: number): Aff => {
  const W = land.w, Hh = W * 9 / 16, b = W * .05;
  const rz = land.rot + (t >= 40 ? land.rot * .6 * Math.exp(-(t - 40) / 5) * Math.sin(((t - 40) / 16) * Math.PI * 2) : 0);
  return mul(about(land.x, land.y, rot(rz)), tr(land.x - W / 2 - b, land.y - Hh / 2 - b));
};
const wobble = (land: PhotoLand, t: number) => (t >= 40 ? land.rot * .6 * Math.exp(-(t - 40) / 5) * Math.sin(((t - 40) / 16) * Math.PI * 2) : 0);

/** 第七轮（24，用户：「翻牌器转场并不好，根本没有单个单元这么长的翻牌器，而且这个意象在这里的关联性不大」）：
 *  转出换成「从船舱的舷窗往外看」：第 0 帧节目最后一帧铺满，其实是隔着一扇舷窗看出去；镜头往后拉，窗框和票一起从四边进画，
 *  拉到底这扇窗就是船票上的舷窗；一道光扫过，窗里换成封面。窗里的节目画面一直 1:1 不动（窗外的景不随镜头放大），所以第 0 帧正好接节目最后一帧 */
const PORT_OUT = new Set(['item-xukong']);
const PORT_D = 48, PORT_WIPE = 24;

/** 第七轮（13，用户：「开门的这个做法也挺好的，但是现在的这个门设计的还有点敷衍……找找实物图……精修一下」）：开门照旧，门换成 svg 会话照实拍画的复兴号塞拉门。
 *  第 0 帧镜头贴着开着的车门，门洞盖满整屏、门洞里是节目最后一帧（1:1 不动）；镜头往后让一点、门扇滑回来塞上（节目被关在车里）；
 *  停一下，门再弹出、往左滑开，镜头推回门洞，门洞里已经是收卡这一镜，门洞盖满整屏时交给卡 */
const DOOR_OUT = new Set(['pend-doudou']);
const DOOR_D = 64;
/** 第九轮：车门这一段比别的收卡长 DOOR_X 帧（合成时长 = SHOU5_TOTAL + DOOR_X，见 shou5Len） */
const DOOR_X = 44;
export const shou5Len = (id: string) => SHOU5_TOTAL + (DOOR_OUT.has(id) ? DOOR_X : 0);

/** 收卡后面紧接换站（Hop 的第 0 帧照收卡的背景接） */
const HOP_NEXT = new Set(['pend-doudou', 'item-xukong', 'item-huashenyinyou', 'item-hongshi']);

const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
const thump = (f: number, at: number) => (f >= at ? Math.exp(-(f - at) * .3) * Math.sin((f - at) * .9) : 0);

export const Shou5: React.FC<{id: string; total?: number; at?: number; noFront?: boolean}> = ({id, total = SHOU5_TOTAL, at, noFront}) => {
  const cur = useCurrentFrame();
  // 第九轮（13）：车门这一段多了 DOOR_X 帧（关门后拉开看清站台），票这一镜整体往后挪 DOOR_X 帧，开门时露出来的还是它原来的那几帧
  const raw = at ?? cur, xtra = DOOR_OUT.has(id) ? DOOR_X : 0;
  const f = Math.max(0, raw - xtra);
  const c = card(id), k = r5Of(c), sd = seedOf(c), bg = BG_OF[id], L = SNACK.has(id) ? SNACK_LAY : layOf(k);
  if (JOURNAL.has(id)) return <JournalCollage id={id} f={f} last={PROG_PH[id]?.last ?? progFrame(id, 'last')} lit={LIT[id] ?? PROG_PH[id]?.lit ?? progFrame(id, 'lastlit')} />;
  const out = TRANS_OUT[id];
  const seal = {s: 1, o: .92};
  // 票：停着、轻轻呼吸；手势时颠一下；最后往左转走
  const base: Pose3 = {x: L.cx - (k.rest.x + k.TW / 2), y: L.cy - (k.rest.y + k.TH / 2), z: 0, rx: 0, ry: 0, rz: -1.5, s: L.s};
  /** 票这一帧的 2D 姿态（不含呼吸那点 3D 转角）：回形针照片换算坐标用 */
  const poseAt = (t: number): Pose3 => {
    let q: Pose3 = {...base, y: base.y + thump(t, G + 12) * 6};
    const v = prog(t, EXIT_AT, EXIT);
    if (v > 0) q = exit3(v, q, L.cx + k.TW * L.s * .7 + 600);
    return q;
  };
  const br = breathe(f + 200, 0);
  const jolt = thump(f, G + 12) * 6;
  let p: Pose3 = {...base, rx: base.rx + br.rx, ry: base.ry + br.ry, y: base.y + jolt};
  const u = prog(f, EXIT_AT, EXIT);
  if (u > 0) p = exit3(u, p, L.cx + k.TW * L.s * .7 + 600);
  // 30：插单子（不往外走）。先飞到针尖上方（缩小、转一点），再往下一按：针穿过小票上的孔，小票顺着针落到旧单子上，同时往后倒平（rotateX）
  let holeY = -1;
  if (SNACK.has(id)) {
    const fly = prog(f, G, 28, bez(.4, 0, .25, 1)), drop = prog(f, G + 30, 20, bez(.55, 0, .85, .55));
    const s1 = L.s + (.42 - L.s) * fly, rz = -1.5 + 4.5 * fly;
    const th = 74 * drop + (f >= G + 50 ? 3 * Math.exp(-(f - G - 50) / 5) * Math.sin((f - G - 50) / 2.2) : 0);   // 落到底轻轻弹一下
    holeY = (SPIKE_TIP.y - 30) + (SPIKE_STACK - (SPIKE_TIP.y - 30)) * drop;
    const off = (SNACK_HOLE_Y - k.TH / 2) * s1, r = (rz * Math.PI) / 180;
    // 孔在票上的位置（中线、离上沿 SNACK_HOLE_Y）落到 (SPIKE_TIP.x, holeY)：中心 = 孔 − 旋转后的偏移（倒平时偏移按 cos 缩短）
    const hx0 = L.cx - Math.sin(-r) * off, hy0 = L.cy + Math.cos(r) * off;     // 起点（未飞时孔在哪）
    const hx = hx0 + (SPIKE_TIP.x - hx0) * fly, hy = hy0 + (holeY - hy0) * fly;
    const cy2 = hy - Math.cos(r) * off * Math.cos((th * Math.PI) / 180), cx2 = hx + Math.sin(-r) * off;
    p = {...base, x: cx2 - (k.rest.x + k.TW / 2), y: cy2 - (k.rest.y + k.TH / 2), s: s1, rz, rx: th + br.rx * (1 - fly), ry: br.ry * (1 - fly)};
    if (fly < 1) holeY = -1;
  }
  const g = (a: number, d: number, e = bez(.33, 0, .2, 1)) => prog(f, G + a, d, e);   // 手势里的进度

  /** 回形针照片（第七轮 19、49）：节目最后一帧缩成照片落定的那一帧（CLIP_H），照片交给副券自己画、回形针从上沿夹住；之后照片绕夹子摆。
   *  stubAt = 副券相对票的运动（撕下来飞走；不撕就是 0），clip = 夹子在票上的位置；
   *  screen = 摆的驱动按屏幕上夹子那一点算（含票自己颠一下、往外走），否则按副券在票上的运动算（19 照旧） */
  const clipPhoto = (stubAt: (t: number) => {x: number; y: number; a: number}, clip: {x: number; y: number; pivotY: number}, screen: boolean, rigid = false, gem = false,
    soft?: {period: number; zeta: number; gain: number; om0: number}) => {
    if (!L.photo) return null;
    // 交接：落定那一帧照片在屏幕上的样子，换算到副券的局部坐标（慢漂镜头、票的姿态、副券的变换一层层倒回去）
    const stubScreen = (t: number) => {
      const s = slowCam({f: t, total, drift: 40}), q = poseAt(t), sa = stubAt(t);
      const SUBJ = about(960, 540, mul(tr(-s.pan * .85, 0), sc(1 + s.zoom * .85)));
      const TK = mul(about(k.rest.x + k.TW / 2, k.rest.y + k.TH / 2, mul(tr(q.x, q.y), mul(rot(q.rz), sc(q.s)))), tr(k.rest.x, k.rest.y));
      return mul(SUBJ, mul(TK, about(k.PX, k.TH, mul(tr(sa.x, sa.y), rot(sa.a)))));
    };
    const Lp = mul(inv(stubScreen(CLIP_H)), photoScreen(L.photo, CLIP_H));
    const pv = {x: clip.x, y: clip.pivotY};
    const {h: ph, b: pb} = printSize(L.photo.w);
    const c0 = ap(Lp, L.photo.w / 2 + pb, ph / 2 + pb);
    // 物理：夹子那一点怎么动，照片落后多少；落定时转场里那一下回弹接着算
    const drive = screen
      ? (t: number) => { const M = stubScreen(t), [x, y] = ap(M, pv.x, pv.y); return {x, y, a: angleOf(M)}; }
      : (t: number) => { const sa = stubAt(t), [x, y] = ap(about(k.PX, k.TH, mul(tr(sa.x, sa.y), rot(sa.a))), pv.x, pv.y); return {x, y, a: sa.a}; };
    // rigid（第九轮 49，用户：「你把照片回形针和票据这样子夹，会给人带来一种非常不安全的感觉」）：照片和票叠一大截、夹死，不再绕夹子晃
    // soft（第十一轮 49，用户：「夹上去的时候和之后稍微晃动的感觉，更加灵动（但要注意物理规律，夹住的那个点最好不要移动）」）：
    //   照片只绕夹口那一点转（夹口不动），夹上去那一下给一点初速，之后跟着票的颠动小幅摆两三下就停；摆幅控制在 2° 以内，叠得多也不显得要掉
    const th = rigid ? 0 : soft ? clipSwing(drive, CLIP_H, f, [c0[0] - pv.x, c0[1] - pv.y], {period: soft.period, zeta: soft.zeta, gain: soft.gain, om0: soft.om0})
      : clipSwing(drive, CLIP_H, f, [c0[0] - pv.x, c0[1] - pv.y], {period: 26, zeta: .16, gain: 1.1});
    const d = rigid ? 0 : soft ? th : wobble(L.photo, f) - wobble(L.photo, CLIP_H) + th;
    const pop = prog(f, CLIP_H, 8, bez(.3, 1.6, .5, 1));
    return (
      <>
        {gem && (
          <svg width={k.TW} height={k.TH} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', opacity: Math.min(1, pop)}}>
            <defs><clipPath id={`gem-${id}`}><rect x={-4000} y={-4000} width={8000} height={4000 + clip.y} /></clipPath></defs>
            <g clipPath={`url(#gem-${id})`}><PaperClipBack x={clip.x} y={clip.y} L={140} angle={0} /></g>
          </svg>
        )}
        <div style={{position: 'absolute', left: 0, top: 0, width: 0, height: 0, transformOrigin: '0 0', transform: css(mul(about(pv.x, pv.y, rot(d)), Lp))}}>
          <PhotoPrint w={L.photo.w}>
            <Img src={LIT[id] ?? PROG_PH[id]?.lit ?? staticFile(`v3x/prog/${id}_lastlit.jpg`)} style={{position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover'}} />
            {/* 转场里落定时那道斜光还没扫完，接着扫（和 Trans 的 Photo 一样：第 40 帧起 18 帧） */}
            {(() => { const sh = prog(f, 40, 18, EASE.sineInOut); return sh > 0 && sh < 1 ? <div style={{position: 'absolute', inset: 0, background: `linear-gradient(118deg, transparent ${sh * 140 - 30}%, rgba(247,252,232,.35) ${sh * 140 - 15}%, transparent ${sh * 140}%)`}} /> : null; })()}
          </PhotoPrint>
        </div>
        {!gem && <div style={{position: 'absolute', left: clip.x, top: clip.y, transform: 'rotate(90deg)', transformOrigin: '0 0'}}><PaperClip len={150} wd={36} pop={pop} id={`clip-${id}`} /></div>}
        {/* 第九轮（49）：svg 会话照实物画的回形针，跨在照片和登机牌共同的上沿上——外圈在纸前面、里圈在纸后面（纸后面那截只露出纸边外的弯） */}
        {gem && <svg width={k.TW} height={k.TH} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', opacity: Math.min(1, pop)}}><PaperClipFront x={clip.x} y={clip.y} L={140} angle={0} /></svg>}
      </>
    );
  };

  // ── 各种手势 ──
  let bodyProps: {stubTf?: string; hole?: string; stubHole?: string; cut?: string; over?: React.ReactNode; stubExtra?: React.ReactNode} = {};
  let extra: React.ReactNode = null;       // 跟着票走、画在票上面的东西（票的局部坐标）
  let face: React.ReactNode = null;        // 整张票换个画法（对折、翻面）
  if (k.id === 'cable') {
    // 撕副券：先往下掰一点（缓入），撕开后副券打着转往右下飞出画面（第七轮：带着夹在上面的照片一起飞走，所以往右多走一些）
    const stubAt = (t: number) => {
      const bend = prog(t, G, 16, EASE.inAccel), fall = prog(t, G + 14, 34, bez(.5, 0, .9, .6));
      return {x: fall * 520, y: fall * 1100, a: bend * 10 + fall * 48};
    };
    const st = stubAt(f);
    bodyProps.stubTf = `translate(${st.x}px, ${st.y}px) rotate(${st.a}deg)`;
    if (CLIP_OUT.has(id) && f >= CLIP_H && L.photo) bodyProps.stubExtra = clipPhoto(stubAt, CLIP_AT, false);
  } else if (k.id === 'crh') {
    // 检票钳：人工检票在票边剪一个梯形缺口（检查点 6：原来的四叶形孔换掉——叶形慎用），剪下来那一小块掉下去。
    // 剪在右沿上段：钳子从右边伸进来，钳头、转轴、两根手柄看得全（上沿离画面顶只有 120，钳子会出画）。
    // 缺口坐标系：原点在右沿 (TW, NY)，+y 朝票里（往左）
    // 第七轮（用户：剪票「可以更明显一点」）：钳子换成 svg 会话照藏品画的整把检票钳，放大 1.3 倍，从右下斜着伸进来、咬在右沿中上段；剪口跟着放大
    const PS = 1.3, NY = 270, D = 34 * PS, TW0 = 54 * PS, TW1 = 36 * PS;
    const O = `translate(${k.TW} ${NY}) rotate(90)`;
    if (f >= G + 12) {
      bodyProps.cut = `polygon(0 0, 100% 0, 100% ${NY - TW0 / 2}px, ${k.TW - D}px ${NY - TW1 / 2}px, ${k.TW - D}px ${NY + TW1 / 2}px, 100% ${NY + TW0 / 2}px, 100% 100%, 0 100%)`;
      const t = f - G - 12;
      extra = <svg width={k.TW} height={k.TH + 1400} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}><g transform={`translate(${t * 1.6} ${.9 * t * t * .5}) ${O} rotate(${t * 8} 0 ${D / 2})`} opacity={clamp01(1 - t / 40)}><path d={`M-${TW0 / 2},0 L${TW0 / 2},0 L${TW1 / 2},${D} L-${TW1 / 2},${D} Z`} fill={V.light} stroke={V.mid} strokeWidth={2} /></g></svg>;
    }
    // 先张着从右边伸进来，手柄一捏冲头压进去，再张开退走
    const come = g(-14, 14, bez(.2, 0, .3, 1)), shut = g(4, 8, EASE.inAccel), open = g(14, 6), go = g(18, 14, bez(.5, 0, .9, .6));
    const close = shut * (1 - open);                                  // 手柄捏紧的程度
    const away = (1 - come) * 480 + go * 560;                         // 沿钳子的轴往外退的距离
    const dz = (-46 + 46 * close) * PS;                               // 钳头离缺口那一点多远（咬合时冲模宽边正好落在票边上）
    if (f >= G - 14 && go < 1) {
      const A = 120, ux = Math.sin((A * Math.PI) / 180), uy = -Math.cos((A * Math.PI) / 180);  // 钳子的轴（往右下）
      extra = (
        <>
          {extra}
          <svg width={k.TW} height={k.TH} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', filter: 'drop-shadow(-6px 12px 10px rgba(40,60,0,.3))'}}>
            <g transform={`translate(${k.TW + ux * away} ${NY + uy * away}) rotate(${A}) translate(0 ${dz})`}>
              <TicketPunch open={1 - close} s={PS} />
            </g>
          </svg>
        </>
      );
    }
  } else if (k.id === 'boat') {
    // 第七轮（用户：「剪去票角是非常草率的，看不出意义，而且这不是都有副券吗？」）：照老船票（2004 年重庆川东轮船散席票）登船检票——
    // 检票员用打孔钳在副券上打一个圆孔，冲下来的小圆片弹出去掉落。老船票正面还印着「撕角无效」，所以不剪角。
    // 打孔钳从右边伸进来（钳头、转轴、两根手柄看得全），张着到位 → 一捏，冲头压穿副券 → 张开退走
    const HX = 1396, HY = 640, HR = 19;                                      // 副券右下、章的右边
    if (f >= G + 12) {
      bodyProps.stubHole = `M${HX + HR},${HY} A${HR},${HR} 0 1 0 ${HX - HR},${HY} A${HR},${HR} 0 1 0 ${HX + HR},${HY} Z`;
      const t = f - G - 12;
      extra = <svg width={k.TW} height={k.TH + 1400} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}><g transform={`translate(${HX + t * 2.2} ${HY - 10 * t + .9 * t * t * .5})`} opacity={clamp01(1 - t / 46)}><ellipse cx={0} cy={0} rx={HR} ry={HR * Math.abs(Math.cos(t * .35))} fill={V.cream} stroke={V.mid} strokeWidth={2} /></g></svg>;
    }
    const come = g(-14, 14, bez(.2, 0, .3, 1)), shut = g(4, 8, EASE.inAccel), open = g(14, 6), go = g(18, 14, bez(.5, 0, .9, .6));
    const close = shut * (1 - open), away = (1 - come) * 520 + go * 600;
    if (f >= G - 14 && go < 1) {
      const A = 150, sp = 24 + 44 * (1 - close), dz = -40 + 52 * close;     // 钳子从右下斜着伸进来（手柄朝右下），钳头放大 1.35 倍才看得清；冲头下沿到孔心的距离
      extra = (
        <>
          {extra}
          <svg width={k.TW} height={k.TH} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', filter: 'drop-shadow(-6px 12px 10px rgba(40,60,0,.3))'}}>
            <g transform={`translate(${HX + away * .5} ${HY + away * .87}) rotate(${A}) scale(1.35) translate(0 ${dz / 1.35})`}>
              <path d={`M-14,-130 C-24,-240 ${-sp - 4},-400 ${-sp},-600`} stroke={V.ink} strokeWidth={32} strokeLinecap="round" fill="none" />
              <path d={`M14,-130 C24,-240 ${sp + 4},-400 ${sp},-600`} stroke={V.deep} strokeWidth={32} strokeLinecap="round" fill="none" />
              {/* 上下两片钳口夹住副券：上片带圆冲头，下片带圆孔模 */}
              <path d={`M-40,-130 Q-44,-30 -24,-4 L24,-4 Q44,-30 40,-130 Z`} fill={V.ink} />
              <circle cx={0} cy={-4} r={HR + 2} fill={V.deep} /><circle cx={0} cy={-4} r={HR - 6} fill={mix(V.deep, V.mid, .4)} />
              <circle cx={0} cy={-130} r={20} fill={V.deep} /><circle cx={0} cy={-130} r={7} fill={V.mid} />
            </g>
          </svg>
        </>
      );
    }
  } else if (k.id === 'expo') {
    // 第七轮：手帐上盖纪念章（见 JOURNAL），章画在场景里（盖在纸上，票走了章还在）；这里不在票上盖东西
  } else if (k.id === 'hard' || k.id === 'concert') {
    // 第九轮（38，用户：「透明收纳袋……表现力还稍微差点意思，甚至我得思考一下我才能想到，原来这是一个收纳袋，而不是莫名其妙给这个票据加了一圈白框」）：
    // 换成演唱会最常见的透明挂绳卡套：顶上一条磨砂边、中间一个挂孔、金属扣、一根印着字的挂绳往上出画；卡套挂在挂绳上从上面落下来套住票，
    // 落到位弹一下；卡套面上两道斜反光、四周一圈厚边，一眼看得出是塑料套
    const P = 22, TOP = 70, W2 = k.TW + P * 2, H2 = k.TH + P + TOP;
    const dropT = g(0, 30, bez(.3, 0, .25, 1)), bounce = f >= G + 30 ? 10 * Math.exp(-(f - G - 30) / 6) * Math.sin((f - G - 30) / 2.4) : 0;
    const dy = (1 - dropT) * -(k.TH + 1100) + bounce;
    const glass = 'rgba(251,253,243,.16)', edge = 'rgba(251,253,243,.92)', frost = 'rgba(244,250,226,.62)';
    extra = (
      <svg width={W2} height={H2} style={{position: 'absolute', left: -P, top: -TOP + dy, overflow: 'visible', filter: 'drop-shadow(-4px 10px 10px rgba(40,60,0,.22))'}}>
        <defs><clipPath id={`slv-${id}`}><rect x={0} y={0} width={W2} height={H2} rx={30} /></clipPath></defs>
        {/* 挂绳：两股带子从金属扣往上出画，印一行字 */}
        <path d={`M${W2 / 2 - 60},${-2600} L${W2 / 2 - 14},${-30} M${W2 / 2 + 60},${-2600} L${W2 / 2 + 14},${-30}`} stroke={V.g} strokeWidth={40} fill="none" />
        <path d={`M${W2 / 2 - 60},${-2600} L${W2 / 2 - 14},${-30} M${W2 / 2 + 60},${-2600} L${W2 / 2 + 14},${-30}`} stroke={V.light} strokeWidth={3} strokeDasharray="26 18" fill="none" opacity={.8} />
        {/* 金属扣 */}
        <rect x={W2 / 2 - 22} y={-44} width={44} height={30} rx={8} fill={mix(V.light, V.mid, .4)} stroke={mix(V.mid, V.shadow, .4)} strokeWidth={3} />
        <path d={`M${W2 / 2},-16 L${W2 / 2},${TOP * .34}`} stroke={mix(V.mid, V.shadow, .4)} strokeWidth={6} />
        <g clipPath={`url(#slv-${id})`}>
          <rect x={0} y={0} width={W2} height={H2} fill={glass} />
          {/* 顶上一条磨砂边：中间挂孔、右边插口拇指缺口 */}
          <rect x={0} y={0} width={W2} height={TOP} fill={frost} />
          <rect x={W2 / 2 - 70} y={TOP * .3} width={140} height={22} rx={11} fill={mix(V.deep, V.ink, .3)} opacity={.75} />
          <path d={`M${W2 * .5 - 90},${TOP} A90,46 0 0 0 ${W2 * .5 + 90},${TOP}`} fill={frost} />
          <rect x={0} y={TOP - 2} width={W2} height={4} fill={edge} />
          {/* 两道斜反光 */}
          <path d={`M${W2 * .16},${H2 + 20} L${W2 * .16 + 90},${H2 + 20} L${W2 * .16 + 90 + H2 * .55},-20 L${W2 * .16 + H2 * .55},-20 Z`} fill="rgba(255,255,255,.22)" />
          <path d={`M${W2 * .16 + 130},${H2 + 20} L${W2 * .16 + 160},${H2 + 20} L${W2 * .16 + 160 + H2 * .55},-20 L${W2 * .16 + 130 + H2 * .55},-20 Z`} fill="rgba(255,255,255,.18)" />
        </g>
        {/* 一圈厚边 + 里面一道细亮边 */}
        <rect x={3} y={3} width={W2 - 6} height={H2 - 6} rx={28} fill="none" stroke={edge} strokeWidth={6} />
        <rect x={12} y={12} width={W2 - 24} height={H2 - 24} rx={22} fill="none" stroke="rgba(251,253,243,.45)" strokeWidth={2} />
      </svg>
    );
  } else if (k.id === 'board') {
    // 登机口扫码：一道光扫过副联条码，亮一下「已登机」
    const sc = g(0, 26, EASE.sineInOut), on = g(26, 10, bez(.3, 1.6, .5, 1));
    const BX = 930 + 40, BY = 620 - 52 - 62, BW = 1240 - 930 - 80;
    // 第七轮（49，用户：「照片」可以用回形针夹在票据上）：节目最后一帧缩成照片，回形针夹在登机牌右上角（照片大半伸在票外，不压副联的字）
    if (CLIP_OUT.has(id) && f >= CLIP_H) bodyProps.stubExtra = clipPhoto(() => ({x: 0, y: 0, a: 0}), CLIP_AT_BOARD, true, false, true, {period: 30, zeta: .2, gain: .45, om0: .32});
    extra = (
      <>
        {sc > 0 && sc < 1 && <div style={{position: 'absolute', left: BX - 10 + sc * (BW + 20) - 4, top: BY - 14, width: 8, height: 90, borderRadius: 4, background: '#b8e86a', boxShadow: '0 0 18px 6px rgba(184,232,106,.55)'}} />}
        {/* 闸机屏的回执：浮在副联上方（检查点 6：原来压在「登机口 GATE」上） */}
        {on > 0 && <div style={{position: 'absolute', left: 930 + (1240 - 930) / 2, top: -26, transform: `translate(-50%, -100%) scale(${on})`, transformOrigin: '50% 100%', display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
          <div style={{padding: '10px 20px', borderRadius: 30, background: V.g, display: 'flex', alignItems: 'center', gap: 10, boxShadow: '0 6px 14px rgba(40,60,0,.25)'}}>
            <svg width={30} height={30}><path d="M5,16 L12,23 L26,7" stroke={V.cream} strokeWidth={5} fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg><Txt size={30} color={V.cream}>已登机</Txt>
          </div>
          <svg width={28} height={14} style={{marginTop: -1}}><path d="M0,0 L14,14 L28,0 Z" fill={V.g} /></svg>
        </div>}
      </>
    );
  } else if (k.id === 'meal' && !SNACK.has(id)) {
    // 对折收起来：下半截沿折线往后折到上半截背后（店名、品名还露在前面）
    const th = g(0, 26, bez(.45, 0, .25, 1)) * 180, cs = Math.cos((th * Math.PI) / 180), H2 = 566;    // 折在「合计」上面那条虚线（检查点 6：原来 470 压在署名行中间）
    face = (
      <div style={{position: 'absolute', left: 0, top: 0, width: k.TW, height: k.TH}}>
        <div style={{position: 'absolute', inset: 0, transformOrigin: `50% ${H2}px`, transform: `scaleY(${cs})`}}>
          {cs > 0 ? <div style={{position: 'absolute', inset: 0, clipPath: `inset(${H2}px 0 0 0)`}}><Body5 k={k} c={c} f={f} seal={seal} sd={sd} /></div>
            : <div style={{position: 'absolute', left: 0, top: H2, width: k.TW, height: k.TH - H2, background: '#e9eedb'}} />}
        </div>
        <div style={{position: 'absolute', inset: 0, clipPath: `inset(0 0 ${k.TH - H2}px 0)`}}><Body5 k={k} c={c} f={f} seal={seal} sd={sd} /></div>
        {th > 0 && <div style={{position: 'absolute', left: 0, top: H2 - 3, width: k.TW, height: 6, background: 'rgba(74,99,1,.16)', opacity: Math.min(1, th / 40)}} />}
      </div>
    );
  } else if (k.id === 'berth') {
    // 翻过来：背面写「换回车票」
    const th = g(0, 30, bez(.45, 0, .25, 1)) * 180, cs = Math.cos((th * Math.PI) / 180);
    const path = `M40,0 H${BR.TW - 40} A40,40 0 0 1 ${BR.TW},40 V${BR.TH - 40} A40,40 0 0 1 ${BR.TW - 40},${BR.TH} H40 A40,40 0 0 1 0,${BR.TH - 40} V40 A40,40 0 0 1 40,0 Z M${BR_HOLE.x - BR_HOLE.r},${BR_HOLE.y} A${BR_HOLE.r},${BR_HOLE.r} 0 1 0 ${BR_HOLE.x + BR_HOLE.r},${BR_HOLE.y} A${BR_HOLE.r},${BR_HOLE.r} 0 1 0 ${BR_HOLE.x - BR_HOLE.r},${BR_HOLE.y} Z`;
    face = (
      <div style={{position: 'absolute', left: 0, top: 0, width: k.TW, height: k.TH, transform: `scaleX(${Math.max(.004, Math.abs(cs))})`}}>
        {cs > 0 ? <Body5 k={k} c={c} f={f} seal={seal} sd={sd} /> : (
          <div style={{position: 'absolute', inset: 0, filter: 'drop-shadow(-4px 8px 6px rgba(74,99,1,.18)) drop-shadow(-24px 48px 45px rgba(74,99,1,.14))'}}>
            {/* 背面（第七轮，用户：「那个反面设计确实感觉有点不够精致」）：照真卧铺牌的背面——上面一条路局抬头，
                正中车厢、铺位两大格（和正面同一套），下面「上 中 下」，底边一行「到站前请凭此证换回车票」 */}
            <div style={{position: 'absolute', inset: 0, clipPath: `path(evenodd, '${path}')`, background: V.cream}}>
              <div style={{position: 'absolute', left: 0, top: 0, width: k.TW, height: 96, background: V.g}} />
              <div style={{position: 'absolute', left: 104, top: 30}}><Txt size={30} color={V.cream} ls={.1}>成都铁路局</Txt></div>
              <div style={{position: 'absolute', right: 104, top: 30}}><Txt size={30} color={V.cream} ls={.2}>K27 次　上海—成都</Txt></div>
              <div style={{position: 'absolute', left: 0, right: 0, top: 128, display: 'flex', justifyContent: 'center', gap: 36}}>
                {[['车厢', '04'], ['铺位', '09']].map(([lab, num]) => (
                  <div key={lab} style={{width: 300, height: 250, borderRadius: 24, background: V.deep, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>
                    <Txt size={26} color={V.light} ls={.2}>{lab}</Txt><Txt size={150} color={V.cream} style={{lineHeight: 1, marginTop: 8}}>{num}</Txt>
                  </div>
                ))}
              </div>
              <div style={{position: 'absolute', left: 0, right: 0, top: 404, display: 'flex', justifyContent: 'center', gap: 22}}>
                {['上', '中', '下'].map((t) => (
                  <div key={t} style={{width: 120, height: 64, borderRadius: 12, boxSizing: 'border-box', border: `3px solid ${V.g}`, background: t === '中' ? V.deep : 'transparent', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                    <Txt size={38} color={t === '中' ? V.cream : V.g} ls={.1}>{t}</Txt>
                  </div>
                ))}
              </div>
              <div style={{position: 'absolute', left: 104, right: 104, top: 500, borderTop: `3px solid ${V.mid}`}} />
              <div style={{position: 'absolute', left: 0, right: 0, top: 526, textAlign: 'center'}}><Txt size={40} color={V.ink} ls={.2}>到站前请凭此证换回车票</Txt></div>
            </div>
          </div>
        )}
      </div>
    );
  } else if (k.id === 'visa') {
    // 护照合上：封面绕左边的书脊翻过来盖住签证页
    const th = 180 - g(0, 34, bez(.45, 0, .2, 1)) * 180, cs = Math.cos((th * Math.PI) / 180);
    extra = f >= G ? (
      <div style={{position: 'absolute', left: 0, top: 0, width: k.TW, height: k.TH, transformOrigin: '0 50%', transform: `scaleX(${cs})`, filter: 'drop-shadow(-6px 10px 10px rgba(74,99,1,.25))'}}>
        {cs < 0 ? <div style={{position: 'absolute', inset: 0, borderRadius: 22, background: V.light}} /> : (
          <div style={{position: 'absolute', inset: 0, borderRadius: 22, background: V.g, overflow: 'hidden'}}>
            <div style={{position: 'absolute', inset: 26, border: `3px solid ${V.light}`, borderRadius: 14}} />
            <div style={{position: 'absolute', left: 0, right: 0, top: 230, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
              <Txt size={110} color={V.cream} ls={.2}>PASSPORT</Txt>
              <div style={{width: 560, height: 4, background: V.cream, margin: '30px 0 26px'}} />
              <Txt size={56} color={V.cream} ls={.3}>集章护照</Txt>
              <Txt size={30} color={V.light} ls={.12} w={600} style={{marginTop: 120}}>「旅叶知微」第四届纳西妲生日会</Txt>
            </div>
          </div>
        )}
      </div>
    ) : null;
  }

  const ticket = (
    <div style={{position: 'absolute', inset: 0, perspective: PERSP, perspectiveOrigin: '960px 540px'}}>
      <div style={{position: 'absolute', left: k.rest.x, top: k.rest.y, width: k.TW, height: k.TH, transformOrigin: '50% 50%', transform: tf3(p)}}>
        {face ?? <Body5 k={k} c={c} f={f} seal={seal} sd={sd} {...bodyProps} />}
        {extra}
      </div>
    </div>
  );
  // 背景和旧收卡（ShouT）同一套参数：f、total 150、drift 40、calm 1、最后一帧不推近——换站 Hop 的第 0 帧照这个接（transit 的 Hop.tsx 开头注释）。
  // 后面接换站的（单品作者D、虚空终端、花神音游祭、我不曾忘记）subject 不传，近景、日盘的位置和 Hop 第 0 帧一样；
  // 后面不接换站的（检查点 6）传票的框，近景躲开票上的字（票原大以后，默认的框装不下）
  const hide = id === 'item-mitang' ? (['light'] as ('light')[]) : undefined;
  const W = k.TW * L.s, H = k.TH * L.s;
  const subject = HOP_NEXT.has(id) ? undefined : {x: L.cx - W / 2 - 28, y: L.cy - H / 2 - 28, w: W + 56, h: H + 56};
  const nearIn = k.id === 'visa' ? {b: 0} : undefined;        // 集章卡底边是机读码带，近景不压下边（同报幕卡）
  if (STAGE_OUT.has(id)) {
    const u = 1 - bez(.25, 0, .3, 1)(prog(f, 0, STAGE_OUT_D)), whip = bez(.55, 0, .3, 1)(prog(f, WHIP0, WHIP_D));
    const vel = Math.abs(whip - bez(.55, 0, .3, 1)(prog(f - 1, WHIP0, WHIP_D))) * 1920, blur = Math.min(220, vel * .45);
    const fl = blur > .5 ? 'url(#s38-whip)' : undefined;
    return (
      <AbsoluteFill style={{background: V.g, overflow: 'hidden'}}>
        <svg width={0} height={0} style={{position: 'absolute'}}><defs><filter id="s38-whip" x="-20%" y="0" width="140%" height="100%"><feGaussianBlur stdDeviation={`${blur} 0`} /></filter></defs></svg>
        {whip < 1 && (
          <AbsoluteFill style={{transform: `translateX(${-1920 * whip}px)`, filter: fl}}>
            <ConcertBack f={f} total={total} u={u} screen={<Img src={PROG_PH[id]?.last ?? progFrame(id, 'last')} style={{position: 'absolute', inset: 0, width: '100%', height: '100%'}} />} />
            <div style={{position: 'absolute', inset: 0, ...subjectStyle({f, total, drift: 40}), ...(u > 0 ? {transform: `${subjectStyle({f, total, drift: 40}).transform} translateY(${1150 * Math.pow(u, 1.6)}px)`} : {})}}>{ticket}</div>
          </AbsoluteFill>
        )}
        {whip > 0 && bg && (
          <AbsoluteFill style={{transform: `translateX(${1920 * (1 - whip)}px)`, filter: fl}}>
            <TravelBack {...bg} f={f} total={total} drift={40} calm={1} strip={prog(f, EXIT_AT, EXIT, EASE.sineInOut)} />
            {!noFront && <TravelFront {...bg} f={f} total={total} drift={40} calm={1} />}
          </AbsoluteFill>
        )}
      </AbsoluteFill>
    );
  }
  const scene = (
    <AbsoluteFill style={{background: V.g, overflow: 'hidden'}}>
      {/* 后面接换站的四张：票出场时背景里的路线弧、纹样、天气一起淡掉，最后一帧和换站第 0 帧（strip = 1）一样（第七轮 14） */}
      {CITY_DAY.has(id) ? <LetterCityDay f={f} drift={(f - (total - 1)) * LETTER_DRIFT} /> : JOURNAL.has(id) ? <JournalPage /> : SNACK.has(id) ? null : bg && <TravelBack {...bg} f={f} total={total} drift={40} calm={1} hide={hide} subject={subject} nearIn={nearIn} strip={HOP_NEXT.has(id) ? prog(f, EXIT_AT, EXIT, EASE.sineInOut) : undefined} />}
      {JOURNAL.has(id) && (() => {
        // 纪念章：票落定以后，章悬 6 帧、4 帧砸下，盖在票左下角外面的纸上（压一点票边）
        const hov = prog(f, G, 6, bez(.33, 1, .68, 1)), sl = prog(f, G + 6, 4, EASE.inAccel);
        const sc = f < G + 6 ? 1.25 : 1.25 - .25 * sl, o = f < G ? 0 : f < G + 6 ? hov * .25 : .25 + .67 * sl;
        return o > 0 ? <MemoStamp x={420} y={880} s={sc} o={o} rot={-12} /> : null;
      })()}
      <div style={{position: 'absolute', inset: 0, ...subjectStyle({f, total, drift: 40})}}>
        {/* 30：小吃店（和票在同一个慢漂里，针尖和票上的孔对得准） */}
        {SNACK.has(id) && <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}><SnackCounter id="snk30" /></svg>}
        {ticket}
        {/* 针穿过孔以后，孔上面那截针在票前面 */}
        {holeY > SPIKE_TIP.y + 4 && <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
          <path d={`M${SPIKE_TIP.x - 4},${SPIKE_TIP.y + 9} L${SPIKE_TIP.x},${SPIKE_TIP.y} L${SPIKE_TIP.x + 4},${SPIKE_TIP.y + 9} Z`} fill={NEEDLE} />
          <rect x={SPIKE_TIP.x - 4} y={SPIKE_TIP.y + 8} width={8} height={holeY - SPIKE_TIP.y - 10} fill={NEEDLE} />
          <rect x={SPIKE_TIP.x - 3} y={SPIKE_TIP.y + 8} width={2.5} height={holeY - SPIKE_TIP.y - 10} fill={V.paper} opacity={.8} />
        </svg>}
      </div>
      {bg && !noFront && !JOURNAL.has(id) && !SNACK.has(id) && !CITY_DAY.has(id) && <TravelFront {...bg} f={f} total={total} drift={40} calm={1} hide={hide} subject={subject} nearIn={nearIn} />}
    </AbsoluteFill>
  );
  if (LIGHTS_ON.has(id) && f < LON_D) {
    const d = lightsOnDark(f);
    return (
      <AbsoluteFill>
        {scene}
        <AbsoluteFill style={{background: '#0b1100', opacity: d}} />
        {d > 0 && d < 1 && <AbsoluteFill style={{background: `radial-gradient(ellipse 640px 360px at 960px 520px, rgba(242,209,107,${.16 * Math.min(1, d / .3)}), transparent 70%)`}} />}
      </AbsoluteFill>
    );
  }
  if (DOOR_OUT.has(id) && raw < DOOR_D + xtra) return <DoorOut f={raw} last={PROG_PH[id]?.last ?? progFrame(id, 'last')}>{scene}</DoorOut>;
  if (PORT_OUT.has(id) && f < PORT_D + PORT_WIPE) return <PortOut f={f} total={total} k={k} L={L} p0={poseAt(0)} last={PROG_PH[id]?.last ?? progFrame(id, 'last')}>{scene}</PortOut>;
  if (!out) return scene;
  const clipOut = CLIP_OUT.has(id);
  if (SNACK.has(id) && L.photo) {
    // 照片别在软木板上：落定那一帧图钉按下去（钉在照片上沿正中）
    const ph = L.photo, {h: hh, b: bb} = printSize(ph.w), pin = prog(f, 40, 8, bez(.3, 1.6, .5, 1));
    const px = ph.x + Math.sin((ph.rot * Math.PI) / 180) * (hh / 2 + bb - 14), py = ph.y - Math.cos((ph.rot * Math.PI) / 180) * (hh / 2 + bb - 14);
    return (
      <AbsoluteFill>
        <ProgOut kind={out} prog={id} src={PROG_PH[id]?.last} lit={LIT[id] ?? PROG_PH[id]?.lit} f={f} land={ph} tape={false}>{scene}</ProgOut>
        {pin > 0 && <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
          <g transform={`translate(${px} ${py}) scale(${pin})`}>
            <ellipse cx={-3} cy={7} rx={11} ry={6} fill="rgba(20,30,0,.35)" />
            <circle r={11} fill={V.g} /><circle r={11} fill="none" stroke={mix(V.g, V.deep, .5)} strokeWidth={2} /><circle cx={-3.5} cy={-3.5} r={3.6} fill={V.cream} opacity={.8} />
          </g>
        </svg>}
      </AbsoluteFill>
    );
  }
  return <ProgOut kind={out} prog={id} src={PROG_PH[id]?.last} lit={LIT[id] ?? PROG_PH[id]?.lit} f={f} land={L.photo} exitAt={out === 'photo' && !clipOut ? EXIT_AT : undefined} exitTo="left" tape={!clipOut} until={clipOut ? CLIP_H : undefined}>{scene}</ProgOut>;
};

/** 复兴号车门开合（见 DOOR_OUT）：s = 每米多少 px；门洞宽 0.8 米，s ≥ 2400 时门洞盖满整屏。门洞中心对画面中心。
 *  第九轮（用户 13：「先关了个门，然后再开了个门……关上门之后我都不知道那个场景是什么」）：关门时拉开到每米 900 px 以后接着往后拉到每米 300 px，
 *  看得见这是站台上的一节复兴号（车身窗带、红线、车厢号牌、门灯，脚下站台和黄色盲道，头顶站台雨棚的灯带），停一会儿（极慢地推），再推回去开门、钻进门洞接票这一镜 */
const DoorOut: React.FC<{f: number; last: string; children: React.ReactNode}> = ({f, last, children}) => {
  const S0 = 2460, S1 = 900, S2 = 300, sm = (t: number) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t));
  const lg = (a: number, b: number, t: number) => Math.exp(Math.log(a) + (Math.log(b) - Math.log(a)) * t);
  const T_BACK = 26, T_HOLD = 60, T_IN = DOOR_X + 34, D_IN = 30;           // 拉开到 S1 → 再拉到 S2（26–60）→ 停着慢推 → T_IN 起推回去
  const wide = S2 * (1 + .05 * prog(f, T_HOLD - 10, T_IN - T_HOLD + 10, EASE.sineInOut));
  const sc = f < T_BACK ? lg(S0, S1, sm(f / T_BACK)) : f < T_IN ? (f < T_HOLD ? lg(S1, S2, bez(.35, 0, .3, 1)(prog(f, T_BACK, T_HOLD - T_BACK))) * (1 + .05 * prog(f, T_HOLD - 10, T_IN - T_HOLD + 10, EASE.sineInOut)) : wide)
    : lg(S2 * 1.05, S0, sm((f - T_IN) / D_IN));
  const open = f < T_IN ? 1 - sm((f - 6) / 20) : sm((f - T_IN - 2) / 18);
  const hy = 1.15 + .07 * Math.min(1, Math.log(S0 / sc) / Math.log(S0 / S2));   // 拉得越开画面中线越高一点（头顶雨棚、脚下站台都在画里）
  const x = 960 - .4 * sc, y = 540 + hy * sc;
  const Y = (m: number) => y - m * sc, Xm = (m: number) => x + m * sc;
  const floor = mix(V.light, V.paper, .55), canopy = mix(V.deep, V.ink, .35);
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: canopy}}>
      {/* 门洞后面：关门前是节目最后一帧，关上以后换成收卡这一镜（都 1:1 不动） */}
      {f < 30 ? <Img src={last} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080}} /> : children}
      <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
        {/* 站台雨棚底面和灯带（车顶以上） */}
        <rect x={-100} y={-100} width={2120} height={Y(2.75) + 100} fill={canopy} />
        {Array.from({length: 9}, (_, i) => <rect key={i} x={Xm(-6.2 + i * 1.6)} y={Y(3.18)} width={1.1 * sc} height={.07 * sc} rx={.035 * sc} fill={V.cream} opacity={.9} />)}
        <rect x={-100} y={Y(2.95)} width={2120} height={.05 * sc} fill={mix(canopy, V.mid, .35)} />
        <EmuDoor x={x} y={y} s={sc} open={open} interior={false} car="03" span={[6.5, 6.5]} />
        {/* 站台：门槛平着站台面，站台沿一道白边，往外一条黄色盲道（三绿版用亮绿），地砖缝 */}
        <rect x={-100} y={Y(-.02)} width={2120} height={1300} fill={floor} />
        <rect x={-100} y={Y(-.02)} width={2120} height={.05 * sc} fill={V.paper} />
        <rect x={-100} y={Y(-.26)} width={2120} height={.12 * sc} fill={mix(V.light, V.mid, .55)} />
        {Array.from({length: 80}, (_, i) => <circle key={i} cx={Xm(-8 + i * .2)} cy={Y(-.32)} r={.022 * sc} fill={mix(V.mid, V.g, .3)} opacity={.7} />)}
        {Array.from({length: 14}, (_, i) => <rect key={`s${i}`} x={Xm(-7 + i * 1.2)} y={Y(-.4)} width={2} height={1200} fill={mix(V.light, V.mid, .3)} opacity={.6} />)}
      </svg>
    </AbsoluteFill>
  );
};

/** 从舷窗往外看 → 拉回船票（见 PORT_OUT）。窗 = 船票上的圆舷窗（BT_PC），位置照慢漂镜头和票的停稳姿态算 */
const PortOut: React.FC<{f: number; total: number; k: R5; L: {cx: number; cy: number; s: number}; p0: Pose3; last: string; children: React.ReactNode}> = ({f, total, k, p0, last, children}) => {
  const s = slowCam({f, total, drift: 40});
  const SUBJ = about(960, 540, mul(tr(-s.pan * .85, 0), sc(1 + s.zoom * .85)));
  const TK = mul(about(k.rest.x + k.TW / 2, k.rest.y + k.TH / 2, mul(tr(p0.x, p0.y), mul(rot(p0.rz), sc(p0.s)))), tr(k.rest.x, k.rest.y));
  const W = mul(SUBJ, TK);
  const [px, py] = ap(W, BT_PC.x, BT_PC.y), kk = Math.hypot(W[0], W[1]);
  // 拉镜头：一开始放大到圆窗把整屏盖住（离窗心最远的那个角也在圆里 = 节目最后一帧原样铺满），对数插值拉回 1 倍；起步快、落定缓（像往后一撤）
  const rr = BT_PC.r * kk;
  const need = (Math.max(Math.hypot(px, py), Math.hypot(1920 - px, py), Math.hypot(px, 1080 - py), Math.hypot(1920 - px, 1080 - py)) + 40) / rr;
  const u = prog(f, 0, PORT_D, bez(.2, .6, .3, 1)), Z = Math.exp(Math.log(need) * (1 - u));
  const wipe = prog(f, PORT_D - 6, PORT_WIPE, EASE.sineInOut), tan = Math.tan((28 * Math.PI) / 180);
  const R = rr * Z, x0 = px - R, x1 = px + R, y0 = py - R, y1 = py + R;
  const xb = x0 - (y1 - y0) * tan - 40 + (x1 - x0 + (y1 - y0) * tan + 80) * wipe;
  const xl = (y: number) => xb + (y1 - y) * tan;
  const ang = p0.rz;
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: V.g}}>
      <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080, transformOrigin: `${px}px ${py}px`, transform: `scale(${Z})`}}>{children}</div>
      {/* 窗里：节目最后一帧，1:1 不动；窗口随票转 ang、跑道形；扫光扫过的地方露出票上的封面 */}
      {wipe < 1 && (
        <div style={{position: 'absolute', inset: 0, transformOrigin: `${px}px ${py}px`, transform: `rotate(${ang}deg)`, clipPath: `circle(${R}px at ${px}px ${py}px)`}}>
          <div style={{position: 'absolute', inset: 0, transformOrigin: `${px}px ${py}px`, transform: `rotate(${-ang}deg)`, clipPath: wipe > 0 ? `polygon(${xl(-4000)}px -4000px, 6000px -4000px, 6000px 6000px, ${xl(6000)}px 6000px)` : undefined}}>
            <Img src={last} style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 1080}} />
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};

export const Shou5Stills: React.FC<{ids: string[]; frames: number[]; noFront?: boolean}> = ({ids, frames, noFront}) => {
  const i = useCurrentFrame();
  return <Shou5 id={ids[Math.min(i, ids.length - 1)]} noFront={noFront} at={frames[Math.min(i, frames.length - 1)]} />;
};
export const Shou5Reel: React.FC<{ids: string[]}> = ({ids}) => (
  <AbsoluteFill>{ids.map((id, i) => <Sequence key={id} from={i * SHOU5_TOTAL} durationInFrames={SHOU5_TOTAL}><Shou5 id={id} /></Sequence>)}</AbsoluteFill>
);
export {ML, VS};

/** 审片连放：报幕卡 → 节目第一帧停 0.5 秒 → 节目最后一帧停 0.5 秒 → 收卡（看接点）。没有收卡的（双份月亮）节目第一帧后面直接下一个；单品作者D用占位帧 */
const HOLD = 30;
const progImg = (id: string, which: 'first' | 'last') => PROG_PH[id]?.[which] ?? staticFile(`v3x/prog/${id}_${which}.jpg`);
const hasShou = (id: string) => id !== 'item-shuangfen';
export const flowLen = (id: string) => V5_TOTAL + HOLD * (hasShou(id) ? 2 : 1) + (hasShou(id) ? SHOU5_TOTAL : 0);
export const V5Flow: React.FC<{ids: string[]}> = ({ids}) => {
  let t = 0;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {ids.map((id) => {
        const a = t, s = hasShou(id);
        t += flowLen(id);
        return (
          <React.Fragment key={id}>
            <Sequence from={a} durationInFrames={V5_TOTAL}><Baomu5 id={id} /></Sequence>
            <Sequence from={a + V5_TOTAL} durationInFrames={HOLD}><Img src={progImg(id, 'first')} style={{width: 1920, height: 1080}} /></Sequence>
            {s && <Sequence from={a + V5_TOTAL + HOLD} durationInFrames={HOLD}><Img src={progImg(id, 'last')} style={{width: 1920, height: 1080}} /></Sequence>}
            {s && <Sequence from={a + V5_TOTAL + HOLD * 2} durationInFrames={SHOU5_TOTAL}><Shou5 id={id} /></Sequence>}
          </React.Fragment>
        );
      })}
    </AbsoluteFill>
  );
};
