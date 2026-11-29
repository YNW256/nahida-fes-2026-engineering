---
name: nahida-final-render-dual-machine
description: 正片终渲分到Mac + Windows台式机（Codex接手）：Mac打包/转节目/总装、台式机只渲包装段；dist_render.py + lan_channel.py；像素字体不在工程里是最大的坑；10-26方案待用户点头
metadata:
  node_type: memory
  type: project
  modified: 2026-10-26T08:00:29.770Z
---

10-26下午用户开「最终渲染」分支会话：「拿到台式机（windows）上进行并行最终渲染……windows上会有codex gpt接手」。用户补充：「拷贝的可以多，我有雷电硬盘，或者你可以搭建局域网通道，我让那边的codex接应你」。

**方案**（文档在 `纳西妲生日会正片/06_总装/最终渲染_交接/`：00_方案、01_交接说明_给台式机Codex、背景/）：
- Mac打包 `out/v3x/full1080/bundle/<入口>`，整份拷给台式机。台式机不自己打包，两边画同一份代码；任务单jobs.json按每个包的指纹（全部文件内容哈希）认版本。
- 台式机渲全部38个包装段，长段2400帧一块并行，齐了自动无损拼接。Mac同时 `build_rough.py --v2 --hd --prep` 先转节目。
- 台式机交回pkg，Mac用 `dist_render.py collect` 核帧数、sha256、指纹后放进full1080/pkg，再 `render_full_1080.py --skip-render` 总装。
- 两个阶段：
  - 阶段一（不用等定稿）：台式机装环境、出14张对照静帧和Mac比、测速。
  - 阶段二：主会话定稿 → 清旧缓存约4.2 GB（work/v###.mp4、pkg/P-Preshow-*、pkg/_旧_来信预览占位、preshow_video.mp4）→ 全部入口重新打包 → plan → pack → 台式机渲 → collect → 总装 → 检查。

**脚本**（归最终渲染会话，在 `05_动效工程/scripts/assemble/`）：
- `dist_render.py`：plan / pack / doctor / verify / stills / bench / render / stop / collect / compare。只用标准库；用node直接跑remotion-cli.js；没有系统ffprobe/ffmpeg就用Remotion自带的。
- `lan_channel.py`：Mac上开带口令的服务，只读出件夹、只写收件夹；有取件（断点续传、sha256、--mirror删旧文件）、交件、留言板。
- 试过：120帧切两块拼接，和整段直接渲比PSNR 43–44 dB；stop停整棵进程树、重跑跳过已完成的块。

**坑**：
- 片尾小票、paper针打字、点阵屏用的Fusion Pixel 8/10/12px只装在Mac的 <本地字体目录>。台式机漏装不报错、字会画错；pack会带上字体。
- Remotion 4.0.532用的浏览器是chrome-headless-shell 149.0.7790.0。国内镜像cdn.npmmirror.com/binaries/chrome-for-testing/… 能下。
- `remotion gpu` 在headless shell里读不到chrome://gpu，要看bench。
- `remotion compositions` 加 --log=error就不输出表格。
- public/v3x/sfx有822 MB，画面不用，但每个包都会拷一份（包约1.2 GB）。
- G1-Guests（嘉宾口播）合成里带 `<Audio>`，按包装 --muted渲会丢声音，已问主会话怎么接。

**主会话10-26下午确认的事**：
- 终渲前transit、screen一定要重新打包（去抖修复）。
- ending（60胶囊）、credits（299.1秒）、screen（北京首帧、public/v3x/prog/main-*）也都改过，同样要重新打包。
- 五站note / MAIN_VOICE文字改过的话，先跑 `src/v3x/screen/make_note_glyphs.py` 再打包。
- 开场前preshow_1080p60.mp4已定稿（14:16版，605.5秒），只读。

**10-26 15:25台式机发现的大坑**：
- 现象：Windows上的Chrome（headless shell和完整版都一样）不认方圆体FangYuan-VF的可变轴，字是方头、字宽不同，「生」也不是wght700的那个字形；看着像默认细体被合成加粗。
- 非文字画面两边几乎一致（PSNR 50 dB）。
- 台式机配置：Ryzen 5 7500F（6核）、RTX 4070 SUPER、32 GB内存，像素字体已装。
- 片尾在台式机上6.5帧/秒，比Mac慢。
- 正在用探针（outbox/probe：bevl.html + probe.py）试Fontations开关；交给Codex自查，我并行查。

**10-26 15:50根因和后续**：
- 根因：Codex查到，Windows上的Chrome加载方圆体时直接失败（OTS：Unable to instantiate font face），画面用的是后备字体。
- 真正的根因（Codex 16:00查到）：FangYuan-VF.ttf的STAT表只有2根DesignAxis（wght、BEVL），却有一条AxisValue的AxisIndex=2，越界了。DirectWrite因此拒绝加载（CreateFontFace返回0x88985000），fontTools的instancer也报IndexError。删掉这条坏记录（或删整张STAT）后，Windows能正常加载，fvar/gvar都保留。
- 用户10-26回复「允许授权」，同意为修台式机把方圆体固定成静态实例。这只用于台式机修字体；用之前必须和Mac逐张比静帧。
- 当天的分工改成以快为先（用户：「画质质量并不算太重要，重要的是尽快给我」）：包装段全部由Mac渲，台式机只做节目转码（prog_prep.py export/run/check/collect）。总装是 -c copy拼片，所以台式机转出的文件要先用check比编码头。

**10-26 17:00起磨合双机流程（为4K准备，用户：「后续可能还有渲染需求哦，比如我们需要渲染4K」）**：
- 台式机用修复版字体：`plan --win-font 06_总装/最终渲染_交接/字体修复_STAT/FangYuan-VF-STAT-fixed.ttf`，任务单另记 `指纹_win`，pack时只给台式机的包换字体。13张对照帧通过。
- 片尾彩带滚动相位跨平台不同，所以同一合成不能拆给两台渲。
- 片序60现在是NoCTA，要两版结尾都渲就用 `--add ending/E1-Ending`（别再add NoCTA，会重复）。
- 4K实测（Mac，scale 2）：报幕卡 / 站名卡每个进程5.5–7.3帧/秒，约是1080的1/4；全部包装段4K单靠Mac要一个多小时。
- 台式机关掉自己的Claude应用后CPU才空出来；Codex要用户叫它定时看留言板才会自己接活。

**10-26晚4K素材**（用户17:29：「做完4K的全部素材，后续我们只要拼接就能用的那种」）：
- 20:02复查：除片尾C5外全部就绪。`prog_prep.py export --pkg --args "--v2 --uhd" --also-swap 60=E1-Ending --exclude full4k/pkg/C5-Credits.mp4` 要转0条，两版结尾的中间文件都在。
- 位置：out/v3x/full4k/pkg（Remotion 4K包装段），out/v3x/full4k/work（中间文件，约8.8 GB）。总装用主会话加的 `build_rough.py --v2 --uhd --final`，开场前是1080放大。
- 片尾4K等用户定3处（写信人名单、配音ID、叶幕降临顺序）。定了以后：重新打包credits → 台式机渲C5（4K每个进程约8.5帧/秒，2×2加 `--video-cache-mb 1024` 才不爆内存）→ export --pkg转片尾的中间文件 → 总装。
- 坑：
  - 台式机32 GB内存，4K片尾3×4、2×3都触发过内存保护；视频帧缓存默认很大，所以加了 `--video-cache-mb`。
  - Mac渲4K加转码同时跑，交换区快满，所以重活一次只跑一样。
  - 台式机新开的终端可能没有ffmpeg的PATH。
  - 收件改成硬链接（collect）。
  - 用户允许直接清渲染缓存，事后报给主会话。

**10-26 20:47的教训**：
- 主会话按「20:00开演、19:50开播」第二次改字。它的消息里漏了screen/Sta.tsx（重庆月台钟），我照消息只打包了ending和paper，拼出的2047版就漏了这处。是出4K任务单时plan的「包比源码旧」检查拦下的，补拼成2051版。
- 以后每次按别人的改动重渲1080之前，先跑 `stale_files()`（或者plan）查全部入口，别只信消息里列的文件。
- 后来又漏了一处：transit的Hop.tsx引用了screen/Sta.tsx（H1-Hop-09-Rail最后4帧露出重庆月台钟），老检查只看入口自己的目录没拦住，补拼成2056版。`stale_files()` 已改成读包里 *.map的sources（实际引用的源文件）；素材查public/，但不算其他入口专属的目录。
- 改了共用组件，要渲哪些段，用「重渲后和旧版逐帧比PSNR」来确认（这次H1只有236–239帧变了，H2完全没变）。
- 入口之间的连带关系：transit引用screen/Sta.tsx（各换站末尾露出下一站的站名卡）；ending引用credits/Credits的CreditsFirst（结尾最后把片尾第一帧擦进来）。所以片尾第一帧一变，两版E1结尾都要重渲比对；站名卡一变，换站（尤其H1、H4）要重渲比对。
- 备份旧渲染用 `cp -p` 保留修改时间，否则放回去以后总装的签名对不上，还是会重转。
- 写 `plan … | grep` 时管道会吞掉退出码，plan失败了后面的pack照样跑；要先存退出码再判断。

**10-26 22:40起：Mac不再渲染**（用户：「现在的渲染需求都记下来，不需要在本机渲染。把脚本什么的制作好就行」「渲染都放到台式机去」）：
- Mac只打包、出任务单、收件核对、导出转码命令、最后混音加 -c copy拼接。渲染和转码全在台式机。
- 清单：06_总装/最终渲染_交接/待渲染清单_1026夜.md。
- 任务单两份：out/v3x/dist/jobs_1080.json（16段）、jobs.json（4K，37段）。dist_render的 `--jobs` 用来选用哪一份。
- 1080台式机渲的段不和Mac的旧版做PSNR比较（跨平台抗锯齿差34–50 dB，一定会被判成变了），直接采用。
- 片尾C5第5版、顿挫走纸，17895帧，整片应为341730帧。

**另一条待渲的片子**：花神诞祭轮播（不进正片），渲染交给本会话。
- 位置和用法：线下_现场轮播屏/动效 下的 `render_huashen_final.sh`，合成huashen，27048帧。
- 它用的是Mac系统里装的方圆体，台式机同样有可变轴的问题。
- 要等用户给无水印宣传片（替换public/video/huashen_pv.mp4）才渲，排在正片之后。

**10-26终渲完成**（用户：「赶上DDL啦，我们任务大功告成。接下里最多只有小量返修需求」）：
- 两版成片都在 纳西妲生日会正片/06_总装/终版_1080p60/：
  - 账号主页版 `旅叶知微_正片_终版_1026_1623_1080p60.mp4`
  - 保守版 `…_1026_1630_1080p60.mp4`（片序60现为E1-Ending-NoCTA）
  - 都是95.0分钟、341824帧，音画差不到1毫秒，约3.7 GB；时间码表各另存了一份（_1623_账号主页版 / _1630_保守版）。
  - 检查报告在成片旁的 _检查/ 里（qa_final.py）。
- 实际耗时：Mac渲全部40段包装约30分钟（片尾17.7分钟 + 其余12分钟）；节目转码两台从两头往中间转，约25分钟；总装5.5分钟（换一段再拼约2.4分钟）。
- 审片用的硬链接文件夹：06_总装/终渲审片_1026/。
- 坑：
  - 导出转码命令前要先让主会话冻结build_rough。10-26 15:39导出后3秒主会话改了颜色处理，签名全变，25条白转。补救是按「段号 + 源 + 入点 + 帧数」把旧文件硬链接成新文件名（颜色只差约1/255，用户接受）。
  - 台式机CPU被它自己的Claude桌面版和内嵌Claude Code吃掉约77%，所以转码只有约78帧/秒；Mac转码三路约165–350帧/秒，更快。
  - 局域网通道大文件约40 MB/s，小文件多时约10 MB/s。
- 补渲某段：重新打包那个入口 → `dist_render.py render --machine mac --only=合成`（或render_full_1080.py --only=）→ render_full_1080.py --skip-render --final。
- 局域网通道（lan_channel.py serve，端口8790）当天还开着；Codex的四项实验（字体全面验证、调优、Remotion直出统一格式、NVENC摸底）发出后它还没接。

**状态（10-26 15:00）**：方案和交接说明已写好，等用户点头。点头后：在Mac出对照静帧、开通道、给用户一段话转给Codex。相关：[[remotion-1080-render-settings]]、[[pixel-fonts-for-dot-matrix]]、[[long-renders-hog-the-computer]]、[[freeze-assembly-code-during-final-render]]

**10-26 23:15台式机这条线已收尾**（用户：「后续暂时不需要在你这里作业了，你把windows的任务收束就好」）
- 台式机23:07回复已停，没有残留，队列全部取消。它23:05交的4K片尾没收。局域网通道关了，出件夹和收件夹里的大文件都删了。
- 之后由别的会话在Mac上全量渲（用户定的，截止10-27中午12点）。命令、时长和硬盘说明在主会话共享笔记 `最终渲染_台式机收尾和Mac全量渲染须知_1026.md`：
  - `dist_render render --take win`：Mac接手原本分给台式机的段。
  - 4K分块改放 `parts/<合成>@2x/`，原来和1080同名会被误拼。
  - 全范围的旧中间文件可以删。
  - 1080总装完，时间码表要另存成 `_<时分>_保守版`。
- 当晚工具改动：
  - dist_render：plan加了 --only-add和 --ref；collect加了 --rename；pack只删所有任务单都用不到的包。
  - prog_prep check加了颜色比对，只比编码头查不出矩阵没换。
- 测过：ffmpeg 9的scale加out_range=tv、编码标bt709时，会把BT.601矩阵一起转过来，和源片差约1级。
- 23:16用户让台式机把4K片尾C5-Credits交到Mac（它23:05交过一次，被我清缓存时误删）。局域网通道为此重新打开，还在后台跑。留言板第276条已发，台式机还没回。到了只核对、放在inbox/pkg4k不动，用不用由主会话定。用户随后让本会话暂时结束。
