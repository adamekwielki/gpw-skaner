import warnings; warnings.filterwarnings('ignore')
import yfinance as yf,pandas as pd,numpy as np
D={'PL':'2022-11-15 2022-12-16 2023-08-01 2023-12-29 2024-03-24 2025-02-11 2025-04-25 2025-08-20 2025-09-04 2025-09-08 2025-09-09 2025-09-19 2026-05-08 2026-07-30 2026-09-23 2026-11-20 2026-11-23',
'PL rakieta/dron (głośne)':'2022-11-15 2023-12-29 2024-03-24 2025-08-20 2025-09-09 2026-07-30 2026-11-20 2026-11-23',
'NATO bez PL':'2023-09-04 2023-09-13 2023-09-30 2023-12-14 2024-06-14 2024-07-24 2024-09-07 2024-09-27 2025-01-17 2025-07-10 2025-07-28 2025-09-13 2025-10-23 2025-11-11 2025-11-19 2025-11-25 2025-12-01 2025-12-15 2026-02-25 2026-03-13 2026-03-18 2026-03-25 2026-04-16 2026-04-25 2026-05-07 2026-05-19 2026-05-29 2026-06-08 2026-07-24 2026-08-02 2026-08-13 2026-08-20 2026-09-08 2026-09-15 2026-09-24 2026-10-03 2026-10-17 2026-10-31 2026-11-10',
'NATO strącenia/szkody (głośne)':'2024-09-07 2025-07-28 2025-09-13 2025-09-19 2025-12-15 2026-03-25 2026-04-25 2026-05-07 2026-05-19 2026-05-29 2026-06-08 2026-07-24 2026-08-14 2026-09-15 2026-10-17 2026-11-10'}
X=yf.download('LBW.WA ZRE.WA CRI.WA RHM.DE SAAB-B.ST KOG.OL LDO.MI HAG.DE BA.L HO.PA ^STOXX ETFBW20TR.WA'.split(),start='2021-09-01',auto_adjust=True,progress=False)['Close']; X=X[X.index.weekday<5].ffill()
B=X[['RHM.DE','SAAB-B.ST','LDO.MI','KOG.OL','HAG.DE','BA.L','HO.PA']].pct_change().mean(axis=1); X['koszyk']=(1+B).cumprod(); X['koszyk−STOXX']=(1+B-X['^STOXX'].pct_change().fillna(0)).cumprod(); X['LBW−W20']=(1+X['LBW.WA'].pct_change()-X['ETFBW20TR.WA'].pct_change()).cumprod()
rng=np.random.default_rng(2)
for n,s in D.items():
    ev=[]; 
    for e in map(pd.Timestamp,s.split()):
        i=X.index.searchsorted(e+pd.Timedelta(days=0 if e.strftime('%F') not in('2022-11-15','2025-09-09','2026-11-23') else 1)); ev.append(i)
    print('##',n,len(ev))
    for c in ('koszyk','koszyk−STOXX','RHM.DE','LBW.WA','LBW−W20','ZRE.WA','CRI.WA','ETFBW20TR.WA','^STOXX'):
        v=X[c].values; o=f'{c:<14s}'
        for a,b in((-1,0),(0,3),(0,5),(0,10)):
            J=[i for i in ev if i+b<len(v)]; r=np.array([v[i+b]/v[i+a]-1 for i in J]); L=b-a; al=pd.Series(v[L:]/v[:-L]-1,index=X.index[:-L]); 
            sim=np.zeros(5000)
            for i in J:
                w=al.values[max(0,i-120):min(len(al),i+120)]; sim+=rng.choice(w,5000)
            sim/=len(J); o+=f' | {a}→{b}: {r.mean()*100:+5.1f}% (tło {sim.mean()*100:+.1f}) +{(r>0).sum()}/{len(r)} p={(sim>=r.mean()).mean():.3f}'
        print(o)
