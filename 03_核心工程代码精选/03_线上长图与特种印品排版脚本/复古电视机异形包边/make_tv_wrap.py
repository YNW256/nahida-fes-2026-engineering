# 四个上沿方案各出一包（用户 10-19："分成四个包一次性交付"）。方案四 = 方案三去掉字，两颗四叶星留在方案三的位置
import make_tv as T
V = [('_方案一_旅叶知微+slogan', dict(text='旅叶知微', h=110, bar='这一次，在现实里与你相约', bar_h=46)),
     ('_方案二_旅叶知微+杭州分会场', dict(text='旅叶知微', h=110, bar='杭州分会场·线下庆典', bar_h=50)),
     ('_方案三_只放slogan', dict(text='这一次，在现实里与你相约', h=100)),
     ('_方案四_不放字', dict(text=None, h=0, sparks=[(884.3, 125, 78, T.GOLD, -10), (2408.0, 125, 66, 'white', 8)]))]
for suf, t in V: T.VARIANT, T.TITLE = suf, t; T.deliver()
