import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np
c=pd.read_pickle('x_c.pkl'); B=c[['BTC-USD','ETH-USD']].dropna(how='all'); r=B.pct_change(fill_method=None)
def st(q,a,b): q=q[a:b]; e=(1+q).cumprod(); return f"{(e.iloc[-1]**(365/len(q))-1)*100:5.0f}%/{(e/e.cummax()-1).min()*100:4.0f}/{q.mean()/q.std()*365**.5:4.2f}"
CK=(('2018','2020'),('2021','2023'),('2024','2026')); f=lambda q:' | '.join(st(q,*x) for x in CK)
def port(p,k=.0025): p=p.shift(1).fillna(0)/2; return (p*r).sum(axis=1)-p.diff().abs().sum(axis=1)*k
print('trzymaj 50/50',f((r/2).sum(axis=1)))
print('siatka SMA (Sharpe 18–20/21–23/24–26):'); 
for L in (15,20,30,40,50,60,75,90,100,120,150,200): print(L,f(port((B>B.rolling(L).mean()).astype(float))))
Z=sum((B>B.rolling(L).mean()).astype(float) for L in(20,50,100,200))/4; print('zestaw 20/50/100/200',f(port(Z)))
Z7=Z[Z.index.weekday==0].reindex(Z.index).ffill(); print('zestaw, raz w tygodniu',f(port(Z7)))
v=(.5/(r.rolling(30).std()*365**.5)).clip(upper=1); print('zestaw + zmienność 50%',f(port((Z*v).where(lambda x:(x-x.shift(1)).abs()>.05).ffill())))
q=port(Z7); y=(1+q).groupby(q.index.year).prod()-1; h=(1+(r/2).sum(axis=1)).groupby(r.index.year).prod()-1; print(pd.DataFrame(dict(zestaw=y,trzymaj=h)).mul(100).round(0).T.to_string()); print('zainwest.',Z7['2018':].mean().mean().round(2),'obrót/rok',round(Z7['2018':].diff().abs().sum().mean()/9,1)); print(Z.tail(1),B.tail(1))
