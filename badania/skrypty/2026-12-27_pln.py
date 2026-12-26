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
for f in ('d.pkl','sw/pl.pkl'):
    if f=='sw/pl.pkl': x=pd.read_pickle(f).astype('float64'); x=x.drop(columns=[c for c in x.columns if c[1]=='MOL.WA']); x.to_pickle('pl_x.pkl'); f='pl_x.pkl'
    for seas in (False,True):
        U2.seas=seas; u=U2(f); b=(1+u.ret.clip(-.3,.3).where(u.el.shift(1).fillna(False).astype(bool)).mean(axis=1).fillna(0)).cumprod(); b=b[b.index>='2015-07']
        print('==',f,'dojrzałe' if seas else 'wszystkie',u.C.shape[1],'płynnych śr.',round(u.el[u.idx>='2016'].sum(axis=1).mean())); stat(b,'rynek'); S,tr,i=u.run(K=5,lim3=True,filtr=F2,start='2015-07-01'); stat(S,'PLAN',tr,i); S,tr,i=u.run(K=5,lim3=True,filtr=F2,cost=.008,start='2015-07-01'); stat(S,'PLAN koszt 0,8%',tr,i); print({k:(len(g),round(g.r.mean()*100,2),round((g.r>0).mean()*100)) for k,g in tr.groupby('typ')})
