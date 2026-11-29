# 应急垫片的声音（60 秒一圈、首尾无缝）：翻牌声借开场前的 make_sfx.py（B 版：真翻牌 + 加厚 + 车站混响 + 风声，不要雨），
#   按 slate_events.json 配出剧本 0~72 秒，取第 10~70 秒，第 70 秒以后的混响尾巴叠回开头（下一圈接上时不断）。
#   python3 slate_sound.py <slate_events.json> <出：一圈翻牌声.wav>
import importlib.util, json, sys
import numpy as np
ENG = '<正片工程>/05_动效工程'
spec = importlib.util.spec_from_file_location('make_sfx', f'{ENG}/src/preshow/make_sfx.py')
ms = importlib.util.module_from_spec(spec); spec.loader.exec_module(ms)
ms.rain_layer = lambda d, n: (np.zeros((2, n)), np.zeros(n))      # 垫片不下雨
SR = ms.SR
d = json.load(open(sys.argv[1], encoding='utf-8'))
B = ms.bank(ms.cut_grains(ms.load(ms.SRC)))
mix, _ = ms.render('B', d, B)
a, b = 10 * SR, 70 * SR
loop = mix[:, a:b].copy()
tail = mix[:, b:]
loop[:, :tail.shape[1]] += tail
ms.write_wav(sys.argv[2], loop)
print('一圈', loop.shape[1] / SR, '秒，峰值', round(20 * np.log10(np.abs(loop).max() + 1e-9), 1), 'dB')
