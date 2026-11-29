// 结尾引导 v5（检查点 5，E1-Ending）：
//   手机（状态栏 → 横幅 → 下拉通知中心 → 消息按配乐的拍子进来）→ 手指往上推回去，底下露出夜里的候车亭 →
//   等车四五秒（到站屏「开往须弥城 / 还有1站 / 约1分钟」轮换，灯管闪一下，飞蛾绕着筒灯）→ 一团暖光从右边过来，花车（svg 照三视图画的那辆，镂空花亭）滑行进站，
//   停在候车亭右头 → 拉远看全 → 推近到灯箱和到站屏：灯箱上是会场地址，电子站牌倒数 20 秒，几秒后出「来不及输入？先截屏」→
//   发车，花车往左开走，沿车尾的外轮廓把片尾第一帧（credits 的 CreditsFirst）擦进来。
// 第六轮（10-25 下午）：候车亭换成 svg 的 BusShelter（Shelter6.tsx），镜头、花车停的位置跟着它重排；落叶去掉（用户：叶子慎用）。
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {EASE, Txt, V, prog} from '../../travel/kit';
import {bez} from '../../lib/motion';
import {CreditsFirst} from '../credits/Credits';
import {ACCOUNT, ADDR, CLOCK, Cta, LIVE_CAP, NOCTA_LINE} from './copy';
import {Pal, Under} from './Messages';
import {DISMISS_AT, HomeBar, PHONE_END, Phone, StatusBar, Wall, beat, dismissAt} from './Phone';
import {Cam, StopBack, StopFront, camT} from './Stop';
import {BoardState, CANOPY_X, ROAD_Y, SIDEWALK, Shelter6} from './Shelter6';
import {FloatKind, FloatView, floatLen, seamPts, seamReach} from './Float6';
import {flash3} from './led';

// ───────── 时间线（全段的帧，60 fps） ─────────
// 第九轮（用户 60）：
//   · 上滑回主屏幕，聊天窗口缩小露出公交站（公交站 = 主屏幕那一层，状态栏和小白条一直在）；
//   · 「在这个公交车站等车，我们甚至可以让观众等十五秒时间，我们直接硬控它」：电子站牌从「还有 15 秒」倒数到 0，
//     然后「即将进站」，一团暖光从右边过来（公交进站的声音由远及近），花车进站停稳；
//   · 车停稳、拉开看全以后，左上角逐条浮现真正的互动会场引导（「就要回须弥了，大家准备好了吗？」→ 上车方式：看置顶动态 / 输入网址 → 先截个屏），
//     这一段直播版约一分钟、上传版短一些（secs 参数），之后发车、车尾把片尾擦进来。
//   · 不再推近到灯箱看地址和倒数（灯箱换成生日会广告，地址进了左上角的引导）。
export const WAIT_SECS = 15;
export const T5 = (() => {
  const STOP0 = DISMISS_AT;               // 手指往上推，聊天窗口开始缩小，底下的候车亭露出来
  const WAIT0 = STOP0 + 40;               // 电子站牌开始倒数「还有 15 秒」
  const COMING = WAIT0 + WAIT_SECS * 60;  // 倒数到 0：「即将进站」，暖光从右边照过来
  const IN = COMING + 50;                 // 花车车头进画
  const STOP = IN + 100;                  // 刹停
  const HERE = STOP + 6;                  // 「已到站」
  const LIGHTS = STOP + 14;               // 花车的灯全亮（24 帧）
  const PULL = STOP + 36, PULL_LEN = 72;  // 拉远看全（花车 + 候车亭）
  const GUIDE = PULL + PULL_LEN + 10;     // 左上角的引导开始一条条出来
  return {STOP0, WAIT0, COMING, IN, STOP, HERE, LIGHTS, PULL, PULL_LEN, GUIDE};
})();
const times = (secs: number) => {
  const zero = T5.GUIDE + Math.round(secs * 60);      // 引导停够 secs 秒：电子站牌「发车」闪三下，镜头推近一点
  const go = zero + 40;                   // 花车起步
  return {zero, go};
};

// ───────── 花车：进站匀速、最后 14 帧收住；出站 24 帧平滑起步，之后匀速往左 ─────────
const CAR_Y = ROAD_Y;                      // 轮子落在马路上（路沿前面 0.3 米）
/** 车头（最前那一点）停在哪：都不挡站牌、到站屏和灯箱的字。
 *  占位剪影：车头停在候车亭右头，只挡最右那根立柱和雨棚的头；
 *  svg 花车：最前面是贴地的台阶和卷涡，可以伸到灯箱腿前面，花亭本身（车头后 365–692 px）落在雨棚外头，等车那一镜右边就看得到 */
/*  第三版花车：最前面是半腰的花瓣翼（不是贴地的台阶），伸到灯箱前会挡住会场地址——车头停在灯箱右边（灯箱到 1460），车身往右到 2384 */
/*  第十一轮（用户：「花车开到公交车站从右往左 1/3 处，差不多挡住广告牌」）：车头停在候车亭右边三分之一那条线（1130），车身盖住灯箱 */
const X_STOP: Record<FloatKind, number> = {placeholder: CANOPY_X.x1 - 135, svg: 1330, pf3: 1130};
const X_IN = 2160;                         // 整辆车在画外
const TD = 14;
const carIn = (f: number, xs: number) => {
  const D = X_IN - xs, Tt = T5.STOP - T5.IN, vc = D / (Tt - TD + TD / 3);
  const t = f - T5.IN;
  if (t <= 0) return X_IN;
  if (t >= Tt) return xs;
  if (t < Tt - TD) return X_IN - vc * t;
  const u = (t - (Tt - TD)) / TD;
  return X_IN - vc * (Tt - TD) - vc * TD / 3 * (1 - (1 - u) ** 3);
};
const V_GO = 20, A_GO = 24;
const carX = (f: number, go: number, xs: number) => {
  if (f < go) return carIn(f, xs);
  const t = f - go;
  if (t >= A_GO) return xs - V_GO * A_GO / 2 - V_GO * (t - A_GO);
  const u = t / A_GO;
  return xs - V_GO * A_GO * (u * u * u - u * u * u * u / 2);
};

// ───────── 镜头 ─────────
const CAM_R: Cam = {s: 1.2, x: 920, y: 640};        // 推回去的那一刻：离得近一点、低一点（像刚从手机上抬起头）
const CAM_WAIT: Cam = {s: 1.1, x: 930, y: 600};     // 等车：整座候车亭（177–1632）和上面的夜空，右边留出花车来的那一截
const CAM_WAIT2: Cam = {s: 1.12, x: 960, y: 604};   // 等车时极慢地往右推一点（花车从右边来）
/** 第九轮：等车那 15 秒里镜头慢慢推近到电子站牌和广告灯箱（两块屏一起框进来），倒数快完时退回 CAM_WAIT2 迎花车 */
const CAM_SCREENS: Cam = {s: 1.3, x: 915, y: 628};
/** 花车进站时镜头往右迎过去（svg 花车停在候车亭右边，等车那个机位只看得到台阶）：停稳时框住到站屏、灯箱和整座花亭，
 *  画面左边裁在站牌和第二根立柱之间（不切字），尖塔尖出一点画；占位剪影停在候车亭里，不用迎 */
const CAM_ARRIVE: Record<FloatKind, Cam> = {placeholder: CAM_WAIT2, svg: {s: 1.17, x: 1320, y: 600}, pf3: {s: .97, x: 1115, y: 590}};   // 第十一轮：车停到候车亭右三分之一，框住整座候车亭和整辆车（177–2046）
/** 拉远：候车亭 + 整辆花车（候车亭里最小的字 28，上屏 24 以上） */
const CAM_HERO: Record<FloatKind, Cam> = {placeholder: {s: .86, x: 1250, y: 560}, svg: {s: .9, x: 1150, y: 572}, pf3: {s: .8, x: 1150, y: 560}};
const CAM_HERO2: Record<FloatKind, Cam> = {placeholder: {s: .868, x: 1242, y: 563}, svg: {s: .908, x: 1144, y: 575}, pf3: {s: .83, x: 1140, y: 566}};
const CAM_BOX: Cam = {s: 2.4, x: 1130, y: 650};     // 到站屏和灯箱（屏顶 355、灯箱底 900，上下守住 120），花车在右边露一截
const CAM_BOX2: Cam = {s: 2.46, x: 1136, y: 650};   // 倒数 20 秒里慢慢再推一点
/** 「发车」闪的那 36 帧里镜头怎么走：
 *  占位剪影：推近到车厢那么高，开走时车厢盖满画面上下，车尾把下一镜擦进来；
 *  svg 花车（镂空的）：拉开到整车刚好塞满画面上下（尖塔尖、轮子下沿各裁掉一点，接缝的上下两头不露），到站屏和灯箱都在画面里；
 *    画面右边正好卡在车尾外轮廓最靠前那一点（尖塔，车头后 532 px）的左边——起步那一刻轮廓整条都在画外，
 *    车往左开，轮廓从画面右边进来，把下一镜一路擦过去，不会有哪一块一下子跳过去 */
/*  第三版花车：车尾轮廓最靠前的是尖塔（车头后 445 px），画面右边卡在它左边 4 px（1490 + 445 − 960 / 1.18 − 4 = 1117） */
const CAM_GO: Record<FloatKind, Cam> = {placeholder: {s: 2.5, x: 1136, y: 687}, svg: {s: 1.18, x: 1040, y: 620},
  // 第十一轮：车身翻过来、停的位置也变了，画面右边按车尾轮廓最靠前那一点现算（卡在它左边 4 px），起步那一刻轮廓整条都在画外
  pf3: (() => { const r = seamPts('pf3', X_STOP.pf3, CAR_Y).slice(1, -1), s = 1.18; return {s, x: Math.min(...r.map((p) => p[0])) - 4 - 960 / s, y: 610}; })()};
const lerpCam = (a: Cam, b: Cam, t: number): Cam => ({s: Math.exp(Math.log(a.s) + (Math.log(b.s) - Math.log(a.s)) * t), x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t});
const pullOut = bez(.45, 0, .2, 1);
const pushIn = bez(.55, 0, .25, 1);
const camAt = (f: number, zero: number, kind: FloatKind): Cam => {
  if (f < T5.STOP0 + 60) return lerpCam(CAM_R, CAM_WAIT, dismissAt(f, 3));
  // 等车：推近到两块屏 → 倒数最后两秒退回来迎花车
  const back0 = T5.COMING - 150;
  if (f < back0) return lerpCam(CAM_WAIT, CAM_SCREENS, prog(f, T5.STOP0 + 60, back0 - T5.STOP0 - 60, EASE.sineInOut));
  const meet = T5.IN + 10;
  if (f < meet) return lerpCam(CAM_SCREENS, CAM_WAIT2, prog(f, back0, meet - back0, EASE.sineInOut));
  if (f < T5.PULL) return lerpCam(CAM_WAIT2, CAM_ARRIVE[kind], prog(f, meet, T5.STOP + 10 - meet, EASE.sineInOut));
  const wide = T5.PULL + T5.PULL_LEN;
  if (f < wide) return lerpCam(CAM_ARRIVE[kind], CAM_HERO[kind], prog(f, T5.PULL, T5.PULL_LEN, pullOut));
  if (f < zero) return lerpCam(CAM_HERO[kind], CAM_HERO2[kind], prog(f, wide, zero - wide, EASE.sineInOut));   // 引导那段极慢地推
  return lerpCam(CAM_HERO2[kind], CAM_GO[kind], prog(f, zero, 36, EASE.sineInOut));
};
const toScreenX = (c: Cam, x: number) => 960 + (x - c.x) * c.s;

/** 花车能动的部件（svg 花车用；占位剪影不吃）。幅度照 svg 会话的建议：秋千 ±8°、约 2 秒一个来回；藤蔓小花 ±3°、约 1.6 秒；
 *  花瓣翼 ±4°、比藤蔓慢；尖塔 ±1.5°。滑行进站时藤蔓往后顺一点（风）；刹停那一下秋千往前荡、几个来回收住，起步时往后荡一下；
 *  停稳亮灯以后笼子绕竖轴慢慢转 20°（svg 会话提的小彩蛋，倒数那 20 秒里画面也一直有一点动） */
const damped = (t: number, a: number, per: number, tau: number) => (t <= 0 ? 0 : a * Math.exp(-t / tau) * Math.sin((t / per) * 2 * Math.PI));
const motion = (f: number, x: number, go: number, xs: number) => {
  const v = Math.abs(carX(f, go, xs) - carX(f - 1, go, xs));      // 这一帧走了多少（世界 px）
  const wind = Math.min(1, v / 8);
  const brake = T5.STOP - 14;
  return {
    sway: 2.2 * Math.sin(f / 96 * 2 * Math.PI) - 2.5 * wind + damped(f - brake, 2, 64, 40),
    swing: damped(f - brake, -8, 120, 90) + damped(f - go, 6, 120, 80) + 1.2 * Math.sin(f / 240 * 2 * Math.PI),
    wing: 3 * Math.sin(f / 140 * 2 * Math.PI + .6) + damped(f - brake, 2, 70, 34),
    spire: 1 * Math.sin(f / 170 * 2 * Math.PI + 1) + damped(f - brake, 1.5, 50, 26) + damped(f - go, -1.2, 50, 26),
    spin: 20 * prog(f, T5.LIGHTS + 20, go - T5.LIGHTS - 60, EASE.sineInOut),
  };
};

/** 花车的暖光：「即将进站」时先从画面右边照过来（车还没进画）；停稳以后收掉，暖交给车自己的灯 */
const glowAt = (f: number) => prog(f, T5.COMING - 30, 60, EASE.sineInOut) * (1 - prog(f, T5.STOP + 10, 50, EASE.sineInOut));

/** 互动会场引导（第九轮，用户：「在屏幕的左上角比较靠上的位置，逐次出现那种真正的引导用户去互动会场的话……就要回须弥了，大家准备好了吗？
 *  然后再是参与的方式，去动态查看也好，去输入网址也好，然后引导大家截个屏」）：左上一块很淡的暗角托着字，四行按顺序浮上来（往上 14 px + 淡入）；
 *  截屏那一行出来时四个角的取景框亮一下 */
// 第十二轮（用户：「60 的最后信息展示（背景高斯模糊那个），信息排版可以优化的好一些」）：按语义分三组、组内紧组间松，整块在左半边上下居中——
//   ① 标题拆两行、大一号，下面一道短的强调条；② 「上车方式」小标题 + 两步（序号圆 + 字），第二步的网址单独起一行放大成胶囊；
//   ③ 截屏提示退一档（小一号、淡一点），和上面隔开。出现的节奏照旧：标题 → 上车方式 → ① → ② → 网址 → 截屏
const GROW = (f: number, t: number) => { const e = prog(f, t, 26, bez(.25, .6, .3, 1)); return {opacity: e, transform: `translateY(${(1 - e) * 14}px)`}; };
const Num: React.FC<{n: number}> = ({n}) => <div style={{width: 52, height: 52, borderRadius: 26, background: V.g, display: 'flex', alignItems: 'center', justifyContent: 'center', flex: 'none'}}><Txt size={30} color={V.cream}>{n}</Txt></div>;
// 保守版（cta = 'none'）：不说去哪参与——只留标题、强调条和一句 NOCTA_LINE，没有上车方式、没有截屏提示和白闪；整块往下放，在左半边上下居中
const GUIDE_TOP: Record<Cta, number> = {account: 250, none: 360, off: 360};
const Guide: React.FC<{f: number; t0: number; out: number; addr: string; cta: Cta}> = ({f, t0, out, addr, cta}) => {
  const o = 1 - prog(f, out, 24, EASE.sineInOut);
  const shot = cta === 'none' ? 0 : prog(f, t0 + 330, 10) * (1 - prog(f, t0 + 352, 18));
  const T = (d: number) => GROW(f, t0 + d);
  return (
    <AbsoluteFill style={{opacity: o, pointerEvents: 'none'}}>
      {/* 第十一轮（用户：「左上角文字可视性优化：加渐变背景模糊？（整个左侧？）」）：整个左侧一片往右淡掉的背景模糊 + 压暗，字后面干净 */}
      <AbsoluteFill style={{opacity: prog(f, t0, 30, EASE.sineInOut)}}>
        <AbsoluteFill style={{backdropFilter: 'blur(16px)', WebkitBackdropFilter: 'blur(16px)',
          maskImage: 'linear-gradient(90deg, #000 0%, #000 38%, rgba(0,0,0,0) 66%)', WebkitMaskImage: 'linear-gradient(90deg, #000 0%, #000 38%, rgba(0,0,0,0) 66%)'}} />
        <AbsoluteFill style={{background: 'linear-gradient(90deg, rgba(10,20,0,.55) 0%, rgba(10,20,0,.4) 34%, rgba(10,20,0,0) 66%)'}} />
      </AbsoluteFill>
      <div style={{position: 'absolute', left: 150, top: GUIDE_TOP[cta], display: 'flex', flexDirection: 'column', alignItems: 'flex-start'}}>
        {/* ① 标题 */}
        <div style={T(0)}><Txt size={64} color={V.cream} ls={.04} style={{textShadow: '0 2px 18px rgba(10,20,0,.5)', lineHeight: 1.2}}>就要回须弥啦，</Txt></div>
        <div style={{...T(14), marginTop: 6}}><Txt size={64} color={V.cream} ls={.04} style={{textShadow: '0 2px 18px rgba(10,20,0,.5)', lineHeight: 1.2}}>大家准备好了吗？</Txt></div>
        <div style={{...T(40), marginTop: 26, width: 84, height: 7, borderRadius: 4, background: V.g}} />
        {cta === 'none' && <div style={{...T(110), marginTop: 56}}><Txt size={44} color={V.cream}>{NOCTA_LINE}</Txt></div>}
        {cta === 'account' && <>
        {/* ② 上车方式 */}
        <div style={{...T(110), marginTop: 64}}><Txt size={28} color={V.light} ls={.32}>上车方式</Txt></div>
        {/* 10-26 用户：网址换成「前往「纳西妲相关收集站」账号主页查看入口」——① 去账号主页（账号名放进原来网址那颗奶白胶囊）② 找到入口 */}
        <div style={{...T(140), marginTop: 24, display: 'flex', alignItems: 'center', gap: 20}}><Num n={1} /><Txt size={44} color={V.cream}>前往账号主页</Txt></div>
        <div style={{...T(170), marginTop: 16, marginLeft: 72, padding: '8px 26px', borderRadius: 16, background: V.cream, boxShadow: '0 6px 24px rgba(10,20,0,.25)'}}><Txt size={46} color={V.deep} ls={.04}>{ACCOUNT}</Txt></div>
        <div style={{...T(220), marginTop: 26, display: 'flex', alignItems: 'center', gap: 20}}><Num n={2} /><Txt size={44} color={V.cream}>查看会场入口</Txt></div>
        {/* ③ 截屏提示 */}
        <div style={{...T(330), marginTop: 58, display: 'flex', alignItems: 'center', gap: 14}}>
          <svg width={36} height={36} viewBox="0 0 28 28"><path d="M3,9 V3 H9 M19,3 H25 V9 M25,19 V25 H19 M9,25 H3 V19" fill="none" stroke={V.light} strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" /><circle cx={14} cy={14} r={4} fill={V.light} /></svg>
          <Txt size={34} color={V.light}>来不及记？先截个屏～</Txt>
        </div>
        </>}
      </div>
      {/* 第十一轮（用户：「截屏加个全屏小闪烁」）：截屏那一下整屏白光闪一下（像手机截屏），很快收掉 */}
      {cta === 'account' && f >= t0 + 330 && f < t0 + 344 && <AbsoluteFill style={{background: V.paper, opacity: .5 * (1 - prog(f, t0 + 330, 14, EASE.sineInOut))}} />}
      {/* 截屏提示出来时：画面四角的取景框亮一下 */}
      {shot > 0 && (
        <svg width={1920} height={1080} style={{position: 'absolute', inset: 0, opacity: shot}}>
          <path d="M60,170 V100 H130 M1790,100 H1860 V170 M1860,910 V980 H1790 M130,980 H60 V910" fill="none" stroke={V.cream} strokeWidth={8} strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      )}
    </AbsoluteFill>
  );
};

// 第十三轮（用户 10-26：「需要在合适的地方加个胶囊（网页活动会场活动正在进行中类似这种句子）」，文案用户定「● 互动会场 · 花神诞祭活动进行中」，
//   方圆体「·」两边不加空格）：引导标题正上方一颗「进行中」状态胶囊，比标题早 0.3 秒浮上来；绿点像直播的 LIVE 一样一秒呼吸一次、往外散一圈。
//   引导收掉以后它还留着（自己有底，不靠左边的模糊压暗），发车后跟着车尾的外轮廓一起被擦走——最后留在画面上的是「活动还在进行」
const LiveCapsule: React.FC<{f: number; t0: number; cta: Cta}> = ({f, t0, cta}) => {
  const t = f - t0;
  const breathe = .5 + .5 * Math.cos((t / 60) * 2 * Math.PI);
  const ring = ((t % 60) + 60) % 60 / 60;
  return (
    <div style={{position: 'absolute', left: 150, top: GUIDE_TOP[cta] - 84, ...GROW(f, t0)}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 14, padding: '10px 26px 10px 20px', borderRadius: 999,
        background: 'rgba(20,36,4,.62)', boxShadow: `inset 0 0 0 1.5px rgba(247,252,232,.32), 0 6px 22px rgba(10,20,0,.28)`}}>
        <div style={{position: 'relative', width: 16, height: 16, flex: 'none'}}>
          <div style={{position: 'absolute', inset: 0, borderRadius: 8, background: V.g, opacity: .5 * (1 - ring), transform: `scale(${1 + 1.4 * ring})`}} />
          <div style={{position: 'absolute', inset: 0, borderRadius: 8, background: V.g, opacity: .55 + .45 * breathe}} />
        </div>
        <Txt size={30} color={V.cream} ls={.06}>{LIVE_CAP[cta]}</Txt>
      </div>
    </div>
  );
};

/** wall：锁屏壁纸，'flat' = 扁平的黄山长卷（默认），'photo' = 检查点 5 那张照片式的；
 *  float：'pf3' = 第三版花车（10-25 晚用户定的，默认）、'svg' = svg 会话照三视图画的旧花车，'placeholder' = 检查点 5 的占位剪影 */
export type Ending5Props = {secs?: number; addr?: string; pal?: Pal; under?: Under; wall?: Wall; float?: FloatKind; cta?: Cta};
const HOLD = 20;
/** 投稿版（cta = 'off'）停站多久：没有引导要读，比 20 秒少一整句配乐（净善变奏曲 32 拍 = 847 帧），
 *  发车、车尾擦进片尾都还落在原来的拍子上；配乐也照这个从「引导」那段中间剪掉同样一句（同一个拍位接上） */
export const UPLOAD_SECS = (1200 - 847) / 60;
export const ending5Frames = (secs: number, kind: FloatKind = 'pf3') => {
  const {go} = times(secs);
  // 接缝最靠车尾的那一段擦过 CAM_GO 画面左边以后，再停 HOLD 帧
  const left = CAM_GO[kind].x - 960 / CAM_GO[kind].s, need = X_STOP[kind] + seamReach(kind) - left;
  return go + A_GO + Math.ceil((need - V_GO * A_GO / 2) / V_GO) + HOLD;
};

export const Ending5: React.FC<Ending5Props> = ({secs = 20, addr = ADDR, pal = 'green', under = 'hall', wall = 'flat', float: kind = 'pf3', cta = 'account'}) => {
  const f = useCurrentFrame();
  const {zero, go} = times(secs);
  const total = ending5Frames(secs, kind);
  if (f < T5.STOP0) return <Phone f={f} pal={pal} under={under} wall={wall} cta={cta} />;
  const cam = camAt(f, zero, kind);
  const x = carX(f, go, X_STOP[kind]);
  // 电子站牌：等车倒数 → 即将进站（闪三下）→ 已到站（闪三下）→ 请上车 → 发车（闪三下）
  const st: BoardState = f < T5.COMING ? {k: 'wait', sec: Math.max(1, Math.ceil((T5.COMING - Math.max(f, T5.WAIT0)) / 60))}
    : f < T5.HERE ? {k: 'coming', blank: flash3(f, T5.COMING)}
    : f < T5.GUIDE ? {k: 'here', blank: flash3(f, T5.HERE)}
    : f < zero ? {k: 'board'}
    : {k: 'go', blank: flash3(f, zero)};
  // 等车时雨棚下的灯管闪一下（暗 3 帧、亮、再暗 2 帧）
  const fl = f - (T5.STOP0 + 150);
  const dim = (fl >= 0 && fl < 3) || (fl >= 7 && fl < 9) ? .8 : 0;
  const lights = .25 + .75 * prog(f, T5.LIGHTS, 24, EASE.sineInOut);
  // 车尾擦进下一镜：接缝（占位剪影是车厢尾巴那一竖，svg 花车是车尾的外轮廓）右边就是下一镜，接缝藏在车身后面
  const seamS = f >= go ? seamPts(kind, x, CAR_Y).map(([sx, sy]) => [960 + (sx - cam.x) * cam.s, 540 + (sy - cam.y) * cam.s]) : null;
  const seam = seamS ? Math.min(...seamS.map(([sx]) => sx)) : 99999;          // 接缝最靠左的地方（到了画面右边才开始擦）
  const seamMax = seamS ? Math.max(...seamS.map(([sx]) => sx)) : 99999;
  const poly = (side: 'L' | 'R') => {
    const p = seamS!.map(([sx, sy]) => `${sx.toFixed(1)}px ${sy.toFixed(1)}px`).join(', ');
    const e = side === 'L' ? -6000 : 8000, y0 = seamS![0][1], y1 = seamS![seamS!.length - 1][1];
    return `polygon(${e}px ${y0}px, ${p}, ${e}px ${y1}px)`;
  };
  const m = motion(f, x, go, X_STOP[kind]);
  // 飘带有一截绕在车尾外面（接缝外），最后 50 帧淡掉，末帧干干净净是片尾第一帧
  const ribbons = 1 - prog(f, ending5Frames(secs, kind) - 56, 50, EASE.sineInOut);   // 第十轮：飘带拖在车尾后面（车进画时它还在画外），不用再等车进画才淡进来；末帧前淡掉
  const car = <FloatView kind={kind} x={x} y={CAR_Y} dist={X_IN - x} lights={lights} chase={f} m={m} ribbons={ribbons} />;
  const settle = 1 + .03 * (1 - prog(f, go + 30, total - HOLD + 6 - go - 30, bez(.25, .45, .3, 1)));
  const reveal = dismissAt(f, 3);
  const g = glowAt(f);
  return (
    <AbsoluteFill style={{overflow: 'hidden', background: '#000'}}>
      <AbsoluteFill style={{clipPath: seam < 1920 ? poly('L') : undefined}}>
        <StopBack f={f} cam={cam} calm={.6 * prog(f, T5.LIGHTS, 40, EASE.sineInOut)} />
        <AbsoluteFill style={{transform: camT(cam), transformOrigin: '0 0'}}>
          <Shelter6 f={f} st={st} dim={dim} />
          {car}
        </AbsoluteFill>
        {g > 0 && <AbsoluteFill style={{background: `radial-gradient(60% 70% at 112% 78%, rgba(242,209,107,${.32 * g}), rgba(242,209,107,0))`}} />}
        {/* 右上的松枝：花车进画时往右上出画（不压在车顶上） */}
        <StopFront cam={cam} f={f} calm={prog(f, T5.IN - 20, 70, EASE.sineInOut)} />
        {/* 刚推回去时整片暗一点（还在手机的光里），跟着推的进度亮起来 */}
        {reveal < 1 && <AbsoluteFill style={{background: '#0c1400', opacity: .45 * (1 - reveal)}} />}
      </AbsoluteFill>
      {seam < 1920 && (
        <AbsoluteFill style={{clipPath: poly('R')}}>
          <AbsoluteFill style={{transform: `scale(${settle})`}}><CreditsFirst /></AbsoluteFill>
        </AbsoluteFill>
      )}
      {/* 左上角的互动会场引导（车停稳、拉开看全以后一条条浮现；发车前收掉）。画在胶囊和车厢层下面：它左边那片背景模糊不能糊到胶囊 */}
      {cta !== 'off' && f >= T5.GUIDE && f < go + 10 && <Guide f={f} t0={T5.GUIDE} out={zero - 20} addr={addr} cta={cta} />}
      {/* 「进行中」胶囊：引导收掉后留着，发车后花车从它前面开过、车尾的接缝把它和这一镜一起擦走（画在车厢那层下面） */}
      {cta !== 'off' && f >= T5.GUIDE - 18 && seamMax > 0 && (
        <AbsoluteFill style={{clipPath: seam < 1920 ? poly('L') : undefined}}>
          <LiveCapsule f={f} t0={T5.GUIDE - 18} cta={cta} />
        </AbsoluteFill>
      )}
      {/* 车厢在接缝上面（接缝藏在车身后面） */}
      {seam < 1920 && seamMax > -100 && (
        <AbsoluteFill style={{transform: camT(cam), transformOrigin: '0 0'}}>
          {car}
        </AbsoluteFill>
      )}
      {/* 公交站就是主屏幕那一层：状态栏和小白条一直在（车尾擦进片尾时淡掉） */}
      {f >= T5.STOP0 && (
        <div style={{position: 'absolute', inset: 0, opacity: 1 - prog(f, go, 30, EASE.sineInOut)}}>
          <StatusBar clock={CLOCK[1]} c={V.cream} style={{zIndex: 40}} />
          <HomeBar c={V.cream} />
        </div>
      )}
      {f < PHONE_END && <Phone f={f} pal={pal} under={under} wall={wall} cta={cta} />}
    </AbsoluteFill>
  );
};

/** 检查用 */
export const T5_INFO = (secs: number, kind: FloatKind = 'pf3') => ({...times(secs), total: ending5Frames(secs, kind), SIDEWALK, X_STOP: X_STOP[kind], len: floatLen(kind)});
