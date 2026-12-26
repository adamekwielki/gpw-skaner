from sim import *
import sim
from f import trades
def F2(a,t,j,typ):
    hi=a['m'][t,j]>=.5
    if typ in('chop','wybicie'): return False
    if typ=='panika': return hi and not a['dol'][t,j]
    if typ=='wystrzal': return bool(a['nad'][t,j]) and not a['dol'][t,j]
    return hi if typ=='rsi2' else True
import re
src=open('sim.py').read()
for k in ('d','eu_Szwecja','eu_Norwegia','eu_Niemcy','eu_Włochy','eu_Grecja','eu_Dania','eu_Turcja'):
    fn=k+'.pkl'
    # nazwy bez obcinania przyrostka
    d=pd.read_pickle(fn); suf=len(d['Close'].columns[0].split('.')[-1])+1
    if suf!=3: pass
    u=U(fn); S,tr,i=u.run(K=5,lim3=True,filtr=F2); b=(1+u.ret.clip(-.3,.3).where(u.el.shift(1).fillna(False)).mean(axis=1).fillna(0)).cumprod(); b=b[b.index>='2014']
    print('=====',k,u.C.shape[1]); stat(b,'rynek'); stat(S,'PLAN',tr,i); S2,t2,i2=u.run(K=5,lim3=True,filtr=F2,cost=.002); stat(S2,'PLAN koszt 0,2%',t2,i2)
    print('  ',{ty:(len(g),round(g.r.mean()*100,2),round((g.r>0).mean()*100)) for ty,g in tr.groupby('typ')}); S.to_pickle(f'S_{k}.pkl')
