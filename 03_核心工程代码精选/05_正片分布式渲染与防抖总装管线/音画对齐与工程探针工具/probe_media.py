"""给正片素材建清单：规格、响度、代表帧。

用法: /usr/bin/python3 probe_media.py <输出目录>
输出: <输出目录>/节目素材.json 和 <输出目录>/代表帧/<id>/*.jpg
清单里的标题、类别、制作人员是暂定值，以后从飞书或主办处拿到正式信息再改 json。
"""
import json, os, re, subprocess, sys

DL = '<本地下载目录>/'

# kind: mainline 主线城市 / item 单品
ITEMS = [
    ('main-chongqing', 'mainline', '重庆', '重庆 粗剪.mp4', {}),
    ('main-sichuan', 'mainline', '四川·成都', '四川 粗剪.mp4', {}),
    ('main-shanghai', 'mainline', '上海', '上海 粗剪.mp4', {}),
    ('main-beijing', 'mainline', '北京', '北京 粗剪.mp4', {}),
    ('main-anhui', 'mainline', '安徽·黄山', '安徽 粗剪.mp4', {}),
    ('item-zuikeai', 'item', '还是纳西妲最可爱', '还是纳西妲最可爱.mp4',
     {'form': 'MMD 舞蹈', 'credits': [['制作', '单品作者J']]}),
    ('item-shilihua', 'item', '十里花入梦', '十里花入梦.mp4',
     {'form': '原创曲', 'credits': [['制作', '单品作者J']]}),
    ('item-yiqiannian', 'item', '一千年以后', '《一千年以后》.mp4',
     {'form': '填词 / 翻唱 / 混剪',
      'credits': [['制作', '评审组同伴、评审组同伴、单品协力A、词曲协力A、单品协力B']]}),
    ('item-huayushu', 'item', '花与书丨纳西妲原摄', '单品作者的单品.mp4',
     {'form': '原摄', 'credits': [['摄影', '单品作者']],
      'intro': '原神游戏内摄影作品，多场景拍摄，拍出纳西妲的新风采'}),
    ('item-renshimao', 'item', '人是猫', '《纳西妲_人是猫》-单品作者.mp4',
     {'form': '手书', 'credits': [['视频制作', '单品作者'], ['翻唱', '单品翻唱嘉宾'], ['绘画', '单品画师']]}),
    ('item-shuangfen', 'item', '双份月亮：送过纳西妲的生日蛋糕', '《双份月亮：送过纳西妲的生日蛋糕》-单品作者K.mp4',
     {'form': 'MMD 动画', 'credits': [['制作', '单品作者K']]}),
    ('item-xukong', 'item', '虚空终端', '《虚空终端》-单品作者L.mp4',
     {'form': '动画', 'credits': [['制作', '单品作者L、单品作者C、大合唱协力、单品作者E、作者、单品作者F、评审组同伴']],
      'intro': '学者的耐心与坚定，使虚空终端重获新生。'}),
    ('item-huashenyinyou', 'item', '花神音游祭', '音游接力-单品作者I.mp4',
     {'form': '音游接力', 'credits': [['制作', '单品作者I']]}),
    ('item-mitang', 'item', '蜜糖的曲调', '《蜜糖的曲调》-单品作者B.mp4',
     {'form': '原创音游', 'credits': [['制作', '单品作者B']],
      'intro': '纳西妲在花神诞祭开始前想做一些哈瓦玛玛兹，于是开启了一段原创玩法的节奏型音游'}),
    ('item-hongshi', 'item', '我不曾忘记（改编版）', '【红石音乐x纳西妲生贺】我不曾忘记（改编版）.mp4',
     {'form': 'MC 红石音乐', 'credits': [['制作', '待补']]}),
]


def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                        'format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels',
                        '-of', 'json', path], capture_output=True, text=True)
    j = json.loads(r.stdout)
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)
    num, den = v['r_frame_rate'].split('/')
    return {'duration': round(float(j['format']['duration']), 3),
            'width': v['width'], 'height': v['height'],
            'fps': round(int(num) / int(den), 3), 'vcodec': v['codec_name'],
            'audio': None if a is None else {'codec': a['codec_name'],
                                             'rate': int(a['sample_rate']), 'ch': a['channels']}}


def loudness(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-vn', '-i', path,
                        '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)
    tail = r.stderr[r.stderr.rfind('Summary:'):]
    I = re.search(r'I:\s+(-?[\d.]+) LUFS', tail)
    LRA = re.search(r'LRA:\s+(-?[\d.]+) LU', tail)
    TP = re.search(r'Peak:\s+(-?[\d.]+) dBFS', tail)
    return {'I': float(I.group(1)) if I else None, 'LRA': float(LRA.group(1)) if LRA else None,
            'truePeak': float(TP.group(1)) if TP else None}


def frames(path, dur, outdir):
    os.makedirs(outdir, exist_ok=True)
    ts = [0.5, dur * 0.12, dur * 0.3, dur * 0.5, dur * 0.7, dur * 0.88, max(dur - 0.6, 0)]
    names = ['首帧', '12', '30', '50', '70', '88', '尾帧']
    out = []
    for t, n in zip(ts, names):
        f = os.path.join(outdir, f'{n}_{t:07.2f}.jpg')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', path,
                        '-frames:v', '1', '-vf', 'scale=960:-2', '-q:v', '3', f], check=False)
        out.append(os.path.relpath(f, os.path.dirname(os.path.dirname(outdir.rstrip('/')))))
    return out


def main(outroot):
    os.makedirs(outroot, exist_ok=True)
    data = []
    for id_, kind, title, fn, meta in ITEMS:
        path = DL + fn
        rec = {'id': id_, 'kind': kind, 'title': title, 'file': path, **meta}
        rec.update(probe(path))
        rec['loudness'] = loudness(path) if rec['audio'] else None
        rec['frames'] = frames(path, rec['duration'], os.path.join(outroot, '代表帧', id_))
        data.append(rec)
        print(id_, rec['duration'], rec['width'], rec['height'], rec['fps'], rec['loudness'], flush=True)
    json.dump(data, open(os.path.join(outroot, '节目素材.json'), 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main(sys.argv[1])
