# 04 · 正片Remotion动态包装组件库

本目录收录85分钟正片38段旅途动态包装的核心终版组件源码（基于Remotion 4.0 + React + TypeScript）：

- `_shared_kit/`：全片共用的色彩字体主题（`theme.ts`）、贝塞尔缓动曲线（`lib/motion.ts`）与四叶草/伊斯兰拱券/票据基础图元库（`travel/kit.tsx`）；
- `anchor/`：启程、城市航点、航空信封折页展开穿镜（`Letters.tsx`）及95颗星点物理烟花化作银河落座剧场（`ChorusStars.tsx`、`ChorusGalaxy.tsx`）；
- `paper/`：终版第五轮城市报幕票与收票卡（`Baomu5.tsx`、`Shou5.tsx`）、上海外滩热敏小票（`Ride5.tsx`）、全程车票集（`Trip.tsx`、`Kinds.tsx`）、剧场选座图与城市纪念印章；
- `screen/`：基于开源像素字体`Fusion Pixel 12px`整数格点对点渲染的火车站候车厅LED点阵大屏（`LedBoard.tsx`）、到站导视与航线屏；
- `transit/`：GTA式「一帧硬切＋单帧过曝闪白」跨星跃迁（`Switch8.tsx`）、基于NASA MODIS水陆轮廓的长江口三岛航道（`Yangtze.tsx`）及高铁/航班/夕发朝至夜车/游船四类换乘动画；
- `ending/`与`credits/`：1027路公交站亭、花车巡游、锁屏群聊收尾，以及58mm/80mm双规格热敏小票逐字排宽与顿挫走纸打印引擎（演职员与大合唱数据结构见`roster.example.ts`与`chorus.example.ts`）。
