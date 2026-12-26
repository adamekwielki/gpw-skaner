import warnings; warnings.filterwarnings('ignore')
import yfinance as yf,pandas as pd,numpy as np
T='LBW.WA ZRE.WA PRT.WA CRI.WA RHM.DE SAAB-B.ST KOG.OL LDO.MI HAG.DE HO.PA BA.L ETFBW20TR.WA PKO.WA'.split()
X=yf.download(T,start='2021-06-01',auto_adjust=True,progress=False)['Close']
ev=[pd.Timestamp(x) for x in '2022-11-16 2023-12-29 2024-03-25 2024-08-26 2025-08-20 2025-09-10 2025-09-19 2026-07-30 2026-11-20 2026-11-24'.split()]
rng=np.random.default_rng(1)
for c in T:
    s=X[c].dropna(); v=s.values; I=[s.index.searchsorted(e) for e in ev if e>=s.index[0]]
    for h in (1,3,5,10):
        J=[i for i in I if i+h<len(v)]; r=np.array([v[i+h]/v[i]-1 for i in J]); al=v[h:]/v[:-h]-1; al=al[s.index[:-h]>='2022-05']; sim=np.array([rng.choice(al,len(r)).mean() for _ in range(20000)])
        print(c,h,'śr %.1f%% med %.1f%% plus %d/%d zwykle %.1f%% p=%.3f'%(r.mean()*100,np.median(r)*100,(r>0).sum(),len(r),al.mean()*100,(sim>=r.mean()).mean()),end=' | ')
    print()
