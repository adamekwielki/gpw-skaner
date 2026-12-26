import warnings; warnings.filterwarnings('ignore')
import yfinance as yf,pandas as pd,numpy as np,os
K='EPOL EWG EWQ EWU EWI EWP EWN EWK EWL EWO EWD NORW EDEN EFNL EIRL GREK TUR EZA EWZ EWW ECH EPU ICOL ARGT INDA EIDO THD EWM EPHE VNM EWY EWT EWH FXI EWS EWJ EWA EWC KSA QAT UAE SPY'.split()
if not os.path.exists('kr.pkl'): yf.download(K+['TLT','SHY','GLD'],start='2005-01-01',auto_adjust=True,progress=False)['Close'].to_pickle('kr.pkl')
C=pd.read_pickle('kr.pkl'); K=[k for k in K if k in C and C[k].notna().sum()>800]; EU='EPOL EWG EWQ EWU EWI EWP EWN EWK EWL EWO EWD NORW EDEN EFNL EIRL GREK TUR'.split(); EM='EPOL GREK TUR EZA EWZ EWW ECH EPU ICOL ARGT INDA EIDO THD EWM EPHE VNM EWY EWT FXI KSA QAT UAE'.split()
P=C.ffill().resample('ME').last(); R=P.pct_change()
def st(r):
    r=r.dropna(); e=(1+r).cumprod(); return ((e.iloc[-1])**(12/len(r))-1)*100,(e/e.cummax()-1).min()*100,r.mean()/r.std()*12**.5
def rot(U,L,n,skip=0,tr=False,koszt=.002,odwr=False):
    M=P[U].shift(skip)/P[U].shift(L)-1; rk=M.rank(axis=1,ascending=odwr); w=(rk<=n)&M.notna()
    if tr: w&=P[U]>P[U].rolling(10).mean()
    w=w.astype(float)/n; g=(w.shift(1)*R[U]).sum(axis=1); t=(w-w.shift(1)).abs().sum(axis=1).shift(1); return g-t*koszt
for nm,U in (('świat',K),('Europa',EU),('rozwijające się',EM)):
    U=[u for u in U if u in K]; b=R[U].mean(axis=1)
    print('\n##',nm,len(U)); 
    f=lambda r:' | '.join('%5.1f%%/%4.0f%%/%.2f'%st(r[a:z]) for a,z in (('2008','2016'),('2017','2026'),('2021','2026')))
    print('%-26s'%'równo wszystkie',f(b))
    for L in(3,6,9,12):
        for n in(3,5): print('%-26s'%f'mom {L}m top{n}',f(rot(U,L,n)),' +trend',f(rot(U,L,n,tr=True)))
    print('%-26s'%'mom 12-1 top3',f(rot(U,12,3,1))); print('%-26s'%'najsłabsze 12m, 3',f(rot(U,12,3,odwr=True))); print('%-26s'%'najsłabsze 36m, 3',f(rot(U,36,3,odwr=True))); print('%-26s'%'najsłabsze 1m, 3',f(rot(U,1,3,odwr=True)))
    w=(P[U]>P[U].rolling(10).mean()).shift(1); print('%-26s'%'każdy gdy >SMA10m',f((R[U].where(w.fillna(False).astype(bool),0)).mean(axis=1)))
print('SPY',f(R['SPY']))
