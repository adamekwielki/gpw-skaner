import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np,yfinance as yf
d=pd.read_pickle('d.pkl'); C=d['Close'].astype(float); O=d['Open'].astype(float); V=d['Volume']; C.columns=[c[:-3] for c in C]; O.columns=C.columns; V.columns=C.columns
x=yf.download('LBW.WA PRT.WA ZRE.WA CRI.WA NWA.WA ARL.WA PKO.WA PEO.WA KGH.WA PKN.WA ETFBW20TR.WA EURPLN=X USDPLN=X RHM.DE SAAB-B.ST KOG.OL LDO.MI HAG.DE GC=F BZ=F'.split(),start='2013-06-01',auto_adjust=True,progress=False); X=x['Close']; XO=x['Open']
print({c:(str(X[c].first_valid_index())[:10],int(X[c].notna().sum())) for c in X})
el=C.notna()&((C*V).rolling(20,min_periods=15).median()>=2e5)&(C>=1); r=C.pct_change(fill_method=None).clip(-.3,.3).where(el.shift(1).fillna(False).astype(bool)); M=(1+r.mean(axis=1).fillna(0)).cumprod(); idx=C.index
gap=(O/C.shift(1)-1).clip(-.3,.3).where(el).mean(axis=1)*100
INC=[('2022-11-16','Przewodów'),('2023-12-29','rakieta w PL'),('2024-03-25','rakieta Osiedlin?'),('2024-08-26','dron w PL'),('2025-08-20','dron Osiny'),('2025-09-10','19 dronów'),('2025-09-19','MiG-i Estonia'),('2026-07-30','Ch-101 lubelskie'),('2026-11-20','3 rakiety'),('2026-11-24','dron Dorohusk')]
WOJ=[('2014-03-03','Krym'),('2014-07-18','MH17'),('2015-11-24','Su-24 Turcja'),('2020-01-03','Solejmani'),('2022-02-24','inwazja'),('2023-10-09','Hamas'),('2024-04-15','Iran→Izrael'),('2024-11-19','ATACMS/doktryna'),('2025-06-13','Izrael→Iran'),('2026-01-05','Wenezuela'),('2026-03-02','USA→Iran')]
E=X['ETFBW20TR.WA'].reindex(idx)
def f(s,t,a,b):
    i=idx.searchsorted(pd.Timestamp(t)); 
    if i+b>=len(idx): return np.nan
    v=s.values; return (v[i+b]/v[i+a]-1)*100
def tab(L,n):
    rows=[]
    for t,k in L:
        q=dict(d=t,k=k,luka=gap.asof(pd.Timestamp(t)))
        for nm,s in (('ryn',M),('W20',E),*[(z,X[z+'.WA'].reindex(idx)) for z in('LBW','ZRE','PRT','PKO','PKN')],('RHM',X['RHM.DE'].reindex(idx).ffill()),('EURPLN',X['EURPLN=X'].reindex(idx).ffill())):
            q[nm+'0']=f(s,t,-1,0); q[nm+'5']=f(s,t,0,5); q[nm+'20']=f(s,t,0,20)
        rows.append(q)
    T=pd.DataFrame(rows).set_index(['d','k']).round(1); print('\n##',n); print(T.to_string()); print('ŚR ',T.mean().round(1).to_dict()); print('MED',T.median().round(1).to_dict()); return T
pd.set_option('display.width',300)
tab(INC,'incydenty nad Polską/NATO'); tab(WOJ,'duże wydarzenia'); print('zwykłe: dzień',round(M.pct_change().mean()*100,2),'5d',round(M.pct_change(5).mean()*100,2),'20d',round(M.pct_change(20).mean()*100,2))
L=X['LBW.WA'].dropna(); print('LBW zwykłe 5d',round(L['2022-06':].pct_change(5).mean()*100,1),'20d',round(L['2022-06':].pct_change(20).mean()*100,1)); print(L.tail(3))
# Lubawa: kupno na otwarciu dnia incydentu
Lo=XO['LBW.WA'].dropna(); 
for t,k in INC+WOJ:
    i=L.index.searchsorted(pd.Timestamp(t)); 
    if i+5<len(L): print(t,k,'luka LBW',round((Lo.iloc[i]/L.iloc[i-1]-1)*100,1),'otw→zam',round((L.iloc[i]/Lo.iloc[i]-1)*100,1),'otw→5s',round((L.iloc[i+5]/Lo.iloc[i]-1)*100,1),'otw→20s',round((L.iloc[min(i+20,len(L)-1)]/Lo.iloc[i]-1)*100,1))
# kto traci i zyskuje w dni wojenne (śr. nadwyżka nad rynek, dni 0–1)
ev=[t for t,_ in INC+WOJ if t>='2022']; Z={}
for c in C:
    v=[f(C[c],t,-1,1)-f(M,t,-1,1) for t in ev]; v=[q for q in v if np.isfinite(q)]
    if len(v)>=9: Z[c]=(round(np.mean(v),1),round(np.median(v),1),sum(q>0 for q in v),len(v))
z=pd.DataFrame(Z,index=['sr','med','plus','n']).T; print(z.sort_values('med').head(12).T.to_string()); print(z.sort_values('med').tail(12).T.to_string())
