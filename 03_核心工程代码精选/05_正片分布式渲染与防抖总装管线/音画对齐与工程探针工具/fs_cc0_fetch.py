#!/usr/bin/env python3
"""Freesound CC0 音效补货（10-26 第二批）：按「用途 → 搜索词 → 时长范围」去 Freesound 搜（只要 CC0，按相关度排），
每个用途取时长合适、下载量至少 30 的前 N 条，下页面上公开的 HQ 预览 MP3（不注册不登录，和第一批同一个做法）。
原件放 02_资料/原始素材/音效/下载原件/fs<编号>_<作者>.mp3，处理后的 WAV 放 05_动效工程/public/v3x/sfx/<用途>_<序号>.wav，
清单追加到 02_资料/原始素材/音效/00_下载清单.md 的「第二批」一节。
用法：python3 tools/fs_cc0_fetch.py（首轮）/ retry（换词补搜）/ retry2（第二次补搜）/ station（第三批：开场预热的车站、机场环境声）/ rain（第四批：开场预热的雨声）
"""
import html, json, os, re, subprocess, time, urllib.parse

ROOT = '<正片工程>'
RAW = f'{ROOT}/02_资料/原始素材/音效/下载原件'
OUT = f'{ROOT}/05_动效工程/public/v3x/sfx'
LIST = f'{ROOT}/02_资料/原始素材/音效/00_下载清单.md'
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15'

# 用途 id, 中文用途, 搜索词, 最短秒, 最长秒, 取几条
CUES = [
    ('firework_launch', '58 大合唱：烟花升空的哨音', 'firework launch whistle', .8, 8, 2),
    ('firework_burst', '58 大合唱：烟花炸开（闷响 + 噼啪）', 'firework explosion', 1, 10, 3),
    ('star_shimmer', '58 星河显影 / 标题从星点凝成：细碎的闪光', 'magic shimmer twinkle', 1, 8, 2),
    ('shooting_star', '58 流星划过', 'shooting star whoosh', .4, 4, 2),
    ('theatre_murmur', '58 选座页底下：剧场里很轻的人声嗡嗡（场灯暗下前）', 'theater audience murmur', 8, 60, 2),
    ('page_turn', '33→34 手帐翻页 / 33 手帐', 'page turn', .3, 3, 3),
    ('tape_stick', '33 和纸胶带贴上去', 'tape stick', .2, 3, 2),
    ('paperclip', '19 / 49 回形针夹上去', 'paper clip', .2, 3, 2),
    ('hook_clink', '42 / 44 卧铺牌的 S 钩碰横杆', 'metal hook clink', .2, 3, 2),
    ('rail_slide', '42 卧铺牌挂钩沿横杆滑进来', 'curtain rings slide', .5, 4, 2),
    ('paper_whoosh', '50 登机牌飞过去擦屏 / 票飞走', 'paper whoosh', .3, 3, 2),
    ('wind_whoosh', '50 / 51 穿云', 'wind whoosh', 1, 5, 2),
    ('mountain_wind', '51 / 53 / 55 黄山：山风（底）', 'mountain wind ambience', 10, 90, 2),
    ('birds_distant', '55 小鸟飞过 / 黄山白天', 'birds chirping distant', 5, 60, 2),
    ('tube_hum', '60 公交站顶棚灯管的嗡嗡声', 'fluorescent light hum', 3, 60, 2),
    ('light_flicker', '60 灯箱背光闪一下', 'fluorescent flicker', .5, 8, 2),
    ('insect_buzz', '60 绕灯管飞的小虫', 'fly buzz', 1, 12, 2),
    ('camera_shutter', '60 截屏那一下', 'camera shutter', .1, 2, 2),
    ('cart_wheels', '60 花车进站 / 起步：木头车轮滚过路面', 'wooden cart wheels', 2, 20, 2),
    ('ribbon_swish', '60 花车飘带', 'cloth swish', .3, 3, 2),
    ('neon_buzz', '28 霓虹灯管', 'neon sign buzz', 2, 30, 2),
    ('crowd_cheer', '36 / 38 演唱会观众', 'concert crowd cheer', 3, 30, 2),
    ('plastic_sleeve', '38 票插进透明卡套', 'plastic sleeve', .3, 3, 2),
    ('riser', '25 船上时间流逝 / 各种推近', 'whoosh riser', 1, 6, 2),
    ('boom_impact', '02 每一级地图硬切的「咚」/ 落地', 'cinematic boom impact', .8, 6, 3),
    ('swoosh_short', '02 切换前的「呼」/ 卡片进出', 'swoosh transition', .2, 2, 3),
    ('door_chime', '07 车门关闭提示（通用的蜂鸣，不用真实线路音）', 'door closing beep', .5, 6, 2),
    ('door_hiss', '13 复兴号车门打开的气声', 'train door open', 1, 6, 2),
    ('airport_amb', '47 值机大厅（底）', 'airport terminal ambience', 10, 90, 2),
    ('scan_beep', '49 登机口扫码「嘀」', 'barcode scanner beep', .1, 2, 2),
    ('cafe_night', '来信卡：夜里露台咖啡馆（底）', 'outdoor cafe night ambience', 10, 90, 2),
    ('phone_swipe', '60 手机划开 / 推回', 'phone swipe', .1, 2, 2),
]

# 第一轮搜不到或搜歪的，换词补搜（编号接着往后排）
CUES_RETRY = [
    ('firework_launch', '58 大合唱：烟花升空的哨音', 'firework whistle', .8, 8, 2),
    ('star_shimmer', '58 星河显影 / 标题从星点凝成：细碎的闪光', 'magic sparkle', .8, 8, 3),
    ('shooting_star', '58 流星划过', 'magic whoosh', .4, 4, 2),
    ('theatre_murmur', '58 选座页底下：剧场里很轻的人声嗡嗡（场灯暗下前）', 'crowd murmur indoor', 8, 90, 2),
    ('tape_stick', '33 和纸胶带贴上去', 'tape', .2, 3, 2),
    ('paperclip', '19 / 49 回形针夹上去', 'metal clip', .1, 3, 2),
    ('hook_clink', '42 / 44 卧铺牌的 S 钩碰横杆', 'metal clink', .1, 3, 3),
    ('rail_slide', '42 卧铺牌挂钩沿横杆滑进来', 'curtain rail', .5, 5, 2),
    ('mountain_wind', '51 / 53 / 55 黄山：山风（底）', 'wind howling', 8, 90, 2),
]

# 第二次补搜：上面两轮都没有或者搜歪了的（搜歪的已挪到 sfx/_弃用/）
CUES_RETRY2 = [
    ('tape_stick', '33 和纸胶带贴上去', 'scotch tape', .2, 4, 2),
    ('plastic_sleeve', '38 票插进透明卡套', 'plastic wrapper', .3, 4, 2),
    ('cafe_night', '来信卡：夜里露台咖啡馆（底）', 'cafe ambience', 10, 120, 2),
    ('phone_swipe', '60 手机划开 / 推回', 'swipe', .1, 2, 2),
    ('ribbon_swish', '60 花车飘带', 'fabric whoosh', .3, 3, 2),
]

# 第三批（10-26 用户：「现在有那种机场或者车站的白噪声吗？开场预热要用」）：开场前 10 分钟垫在翻牌声底下的长环境声，要一分钟以上、能循环
CUES_STATION = [
    ('station_hall', '开场预热：火车站候车大厅（底）', 'train station hall ambience', 60, 1200, 3),
    ('station_amb', '开场预热：火车站站台 / 车站环境（底）', 'railway station ambience', 60, 1200, 3),
    ('terminal_amb', '开场预热：机场航站楼（底）', 'airport terminal ambience', 60, 1200, 3),
    ('concourse_amb', '开场预热：大厅里远远的人声（底）', 'concourse ambience', 60, 1200, 2),
]


# 第四批（10-26 夜，开场预热第七轮：「微雨到大雨的过渡不够自然……注意风声 / 雨声的衔接」）：雨声分层，跟画面的雨量曲线交叉渐变
CUES_RAIN = [
    ('rain_light', '开场预热：零星小雨（滴答）', 'light rain drops', 20, 900, 2),
    ('rain_steady', '开场预热：中雨（连成片的雨）', 'rain ambience', 30, 900, 2),
    ('rain_heavy', '开场预热：大雨（哗哗）', 'heavy rain', 30, 900, 2),
    ('rain_umbrella', '开场预热：雨打在伞上', 'rain on umbrella', 10, 900, 2),
    ('thunder', '开场预热：滚雷', 'thunder rumble', 4, 60, 2),
    ('water_drip', '开场预热：雨停后的零星水滴', 'water drips', 2, 60, 2),
]
# 第四批补搜：第一次的滚雷一条下坏了（不是 MP3）、一条只有 4 秒
CUES_RAIN2 = [('thunder', '开场预热：滚雷', 'thunder', 6, 60, 2)]

def get(url: str) -> str:
    r = subprocess.run(['curl', '-s', '-m', '30', '-A', UA, url], capture_output=True, text=True)
    return r.stdout


def search(q: str):
    url = 'https://freesound.org/search/?' + urllib.parse.urlencode({'q': q, 'f': 'license:"Creative Commons 0"'})
    h = get(url)
    out = []
    # 一条结果一个 bw-search__result 块：块里的播放器带编号、作者、标题、时长、下载量、预览地址，块尾有授权图标的 title
    for blk in h.split('class="bw-search__result"')[1:]:
        blk = blk.split('class="bw-search__result"')[0]
        a = lambda k: (re.search(rf'data-{k}="([^"]*)"', blk) or [None, ''])[1]
        sid = a('sound-id')
        if not sid:
            continue
        lic = 'CC0' if 'License: Creative Commons 0' in blk else '?'
        out.append({'id': sid, 'user': html.unescape(a('username')), 'title': html.unescape(a('title')), 'dur': float(a('duration') or 0),
                    'dl': int(a('num-downloads') or 0), 'mp3': a('mp3').replace('-lq.mp3', '-hq.mp3'), 'lic': lic})
    return out


def main(retry=False):
    os.makedirs(RAW, exist_ok=True)
    rows, got = [], {}
    J = f'{OUT}/_第三批.json' if retry == 'station' else f'{OUT}/_第四批.json' if retry in ('rain', 'rain2') else f'{OUT}/_第二批.json'   # 第三、四批另记一份，不混进第二批的试听
    if retry and os.path.exists(J):
        got = json.load(open(J))
    cues = CUES_STATION if retry == 'station' else CUES_RAIN if retry == 'rain' else CUES_RAIN2 if retry == 'rain2' else (CUES_RETRY2 if retry == 2 else CUES_RETRY) if retry else CUES
    for cid, cn, q, d0, d1, n in cues:
        # 按搜索的相关度顺序取（下载量排序会把不相干但热门的顶上来），只要时长合适、下载量至少 30 的
        res = [r for r in search(q) if r['lic'] == 'CC0' and d0 <= r['dur'] <= d1 and r['dl'] >= 30]
        pick = res[:n]
        # 序号接着已有的往后排（挪去 _弃用 的也算，不重名）
        have = [f for dd in (OUT, f'{OUT}/_弃用') if os.path.isdir(dd) for f in os.listdir(dd) if f.startswith(cid + '_') and f.endswith('.wav')]
        k0 = max([int(f[len(cid) + 1:-4]) for f in have if f[len(cid) + 1:-4].isdigit()] or [0])
        if retry:   # 补搜：已经下过的（第一批、第二批里已有的）不再要
            res = [r for r in res if not os.path.exists(f'{RAW}/fs{r["id"]}_{re.sub(r"[^0-9A-Za-z_.-]", "_", r["user"])}.mp3')]
            pick = res[:n]
        for k, r in enumerate(pick, k0 + 1):
            safe = re.sub(r'[^0-9A-Za-z_.-]', '_', r['user'])
            raw = f'{RAW}/fs{r["id"]}_{safe}.mp3'
            if not os.path.exists(raw):
                subprocess.run(['curl', '-s', '-m', '600', '-A', UA, '-o', raw, r['mp3']])   # 长环境声的预览有好几 MB，60 秒会截断（第三批踩过）
                time.sleep(.8)
            wav = f'{OUT}/{cid}_{k:02d}.wav'
            # 处理：转 48 kHz 双声道，切掉开头的静音，峰值归一到 -1 dBFS
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'silenceremove=start_periods=1:start_threshold=-50dB,aresample=48000,alimiter=limit=0.89',
                            '-ac', '2', '-ar', '48000', wav])
            size = os.path.getsize(raw) if os.path.exists(raw) else 0
            rows.append((cn, r['title'], r['id'], r['user'], r['dur'], r['dl'], os.path.basename(wav), os.path.basename(raw), size))
            got.setdefault(cid, []).append(os.path.basename(wav))
        print(cid, len(pick), [p['title'][:30] for p in pick], flush=True)
        time.sleep(1)
    with open(LIST, 'a') as f:
        f.write(('\n\n## 第三批（2026-10-26，用户：「现在有那种机场或者车站的白噪声吗？开场预热要用」）\n\n' if retry == 'station' else
                 '\n\n## 第四批（2026-10-26 夜，开场预热第七轮：雨声分层，用户：「注意风声 / 雨声的衔接，不要过于生硬」）\n\n' if retry == 'rain' else
                 '\n\n### 第四批补搜（滚雷）\n\n' if retry == 'rain2' else
                 '\n\n### 第二批补搜（换词）\n\n' if retry else '\n\n## 第二批（2026-10-26，用户：「准备一些备用音效……可以在网上搜索开放音效包等」）\n\n') +
                '来源同第一批：Freesound 搜索时加 CC0 过滤、按相关度排，每个用途取时长合适、下载量 ≥ 30 的前几条，下公开的 HQ 预览 MP3（不登录）。处理：转 48 kHz、切开头静音、峰值归一。\n\n'
                '| 用途 / cue | 标题 | 页面 URL | 作者 | 授权 | 时长 | 下载量 | 处理后 | 原件 | 实际大小 |\n|---|---|---|---|---|---|---|---|---|---|\n')
        for cn, t, sid, u, d, dl, w, rw, sz in rows:
            f.write(f'| {cn} | {t} | https://freesound.org/people/{urllib.parse.quote(u)}/sounds/{sid}/ | {u} | CC0 | {d:.1f} 秒 | {dl} | `{w}` | `{rw}` | {sz // 1024} KB |\n')
    json.dump(got, open(J, 'w'), ensure_ascii=False, indent=1)
    print('done', len(rows))


if __name__ == '__main__':
    import sys
    main(retry='station' if 'station' in sys.argv else 'rain2' if 'rain2' in sys.argv else 'rain' if 'rain' in sys.argv else 2 if 'retry2' in sys.argv else 'retry' in sys.argv)
