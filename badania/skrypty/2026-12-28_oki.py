import warnings; warnings.filterwarnings('ignore')
import sys,json; sys.path.insert(0,'/home/claude/gpw-repo'); import pandas as pd,numpy as np,yfinance as yf
from skaner import TICKERY
from bot_gpw import rsi
T=sorted(set((TICKERY if isinstance(TICKERY,list) else TICKERY.split())+'ERB FRO MGT MFO MUR ODL OND PXM TOA TEN UNI UNT DVL CLN COG APT 1AT ANR'.split()))
d=yf.download([t+'.WA' for t in T],start='2012-01-01',auto_adjust=True,progress=False); d.columns=pd.MultiIndex.from_tuples([(a,b[:-3]) for a,b in d.columns]); d.to_pickle('oki.pkl')
O,H,L,C,V=[d[k].astype(float) for k in('Open','High','Low','Close','Volume')]; zy=pd.Timestamp('2026-12-28'); C0=C[C.index<zy]; V0=V[V.index<zy]
ob=(C*V).rolling(60,min_periods=40).median().shift(1); m20=(C*V).rolling(20,min_periods=15).median().shift(1)
P=C.shift(1); f=dict(nadSMA200=P>P.rolling(200,min_periods=150).mean(),mom6=P.shift(5)/P.shift(125)-1,rytd=P/P.shift(245)-1,m1=P/P.shift(20)-1,od52=P/P.rolling(250,min_periods=150).max()-1,vol=P.pct_change(fill_method=None).rolling(60,min_periods=40).std(),obr=-ob,rv=(V*C).rolling(5).mean().shift(1)/(V*C).rolling(60).mean().shift(1))
rows=[]
for y in range(2012,2026):
    ix=C.index[(C.index>=f'{y}-12-27')&(C.index<=f'{y+1}-01-15')]
    if len(ix)<5: continue
    a,b=ix[0],ix[-1]; r=(C.loc[b]/O.loc[a].fillna(C.loc[a])-1-.006); e=(m20.loc[a]>=2e5)&(P.loc[a]>=1)&r.notna(); r=r[e]; q=ob.loc[a][e].rank(pct=True); hm=(H.loc[ix].max()/O.loc[a]-1)[e]
    for s in r.index: rows.append(dict(y=y,s=s,r=r[s],hm=hm[s],q=q[s],**{k:float(v.loc[a,s]) if pd.notna(v.loc[a,s]) else np.nan for k,v in f.items()}))
R=pd.DataFrame(rows); R['x']=R.r-R.groupby('y').r.transform('mean'); M=R[R.q<=.5].copy()
def s(n,g): 
    z=g.groupby('y').agg(x=('x','mean'),r=('r','mean')); print(f'{n:<44s} n={len(g):4d} wynik {g.r.mean()*100:+.1f}% nadwyżka {z.x.mean()*100:+.1f} pkt, lat>rynku {(z.x>0).sum()}/{len(z)}, zyskownych {(g.r>0).mean()*100:.0f}%, dotknęło +5%: {(g.hm>=.05).mean()*100:.0f}%')
s('wszystkie płynne',R); s('mniejsza połowa obrotu',M); s('najmniejsza 1/3',R[R.q<=1/3]); s('większa połowa',R[R.q>.5])
for k in('mom6','rytd','m1','od52','vol','rv'):
    g=M.groupby('y')[k].rank(pct=True); s(f'małe, {k} dolna 1/3',M[g<=1/3]); s(f'małe, {k} górna 1/3',M[g>2/3])
s('małe nad SMA200',M[M.nadSMA200>0]); s('małe pod SMA200',M[M.nadSMA200==0]); r_=lambda k:M.groupby('y')[k].rank(pct=True)
s('małe, nad SMA200, zmienne (górna 1/2)',M[(M.nadSMA200>0)&(r_('vol')>.5)]); s('małe, nad SMA200, mom6 górna 1/2',M[(M.nadSMA200>0)&(r_('mom6')>.5)]); s('małe, nad SMA200, do 15% od szczytu',M[(M.nadSMA200>0)&(M.od52>-.15)])
R.to_pickle('okiR.pkl')
