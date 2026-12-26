from sim import *
import sim,numpy as np
def F2(a,t,j,typ):
    hi=a['m'][t,j]>=.5
    if typ in('chop','wybicie'): return False
    if typ=='panika': return hi and not a['dol'][t,j]
    if typ=='wystrzal': return bool(a['nad'][t,j]) and not a['dol'][t,j]
    return hi if typ=='rsi2' else True
import pandas as pd
class U2(U):
    def kand(s):
        if getattr(s,'seas',False):
            e=s.el.astype(float).rolling(250,min_periods=200).mean().shift(250)>=.8; s.el=s.el&e; s.a['el']=s.el.values
        super().kand()
U2.seas=True; u=U2('pl_x.pkl'); S,trp,inv=u.run(K=5,lim3=True,filtr=F2,start='2015-07-01')
