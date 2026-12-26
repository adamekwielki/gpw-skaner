from portfel_sim import *
import time; t=time.time(); u=U('d.pkl'); print('przygotowanie',round(time.time()-t),'s; kandydatów TOP na wieczór śr.',np.mean([min(5,sum(x[4] for x in k)) for k in u.K[300:]]).round(2))
b=(1+u.ret.clip(-.3,.3).where(u.el.shift(1).fillna(False)).mean(axis=1).fillna(0)).cumprod(); stat(b[b.index>='2014'],'rynek: 140 spółek po równo')
for s in ('ETFBW20TR.WA',):
    x=pd.read_pickle('i_'+s+'.pkl'); x=x[x.index>='2014'] if len(x) else x
    if len(x)>100: stat(x,s)
for l3 in (False,True):
    for K in (3,5,8,10): S,tr,i=u.run(K=K,lim3=l3); stat(S,f"skaner TOP5, {K} miejsc, limit−3%={'tak' if l3 else 'nie'}",tr,i)
S,tr,i=u.run(K=5); print(tr.groupby('typ').r.agg(['size','mean',lambda x:(x>0).mean(),'min',lambda x:(x<-.1).mean()]).round(3))
_,yr=stat(S,'',tr,i,False); print(yr.round(1).to_dict())
z=[stat(u.run(K=5,los=True,seed=q)[0],'',pr=False)[0]['cagr'] for q in range(8)]; print('losowe spółki zamiast sygnałów, te same wyjścia:',np.round(z,1))
