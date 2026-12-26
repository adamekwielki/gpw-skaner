import warnings; warnings.filterwarnings("ignore")
import pandas as pd, numpy as np, re, sys
sys.path.insert(0,'/home/claude/gpw-repo')
d=pd.read_pickle(__import__('os').environ.get('DANE','d.pkl')); f=lambda k:d[k].rename(columns=lambda c:c.replace('.WA','')).sort_index()
O,H,L,C,V=[f(k).astype(float) for k in ('Open','High','Low','Close','Volume')]
zle=(C<=0).any(); O,H,L,C,V=[x.loc[:,~zle.reindex(x.columns).values] for x in (O,H,L,C,V)]
ok=C.notna()&(C>0); COST=.004
turn=(C*V).rolling(20,min_periods=15).median(); elig=ok&(V>0)&(turn>=2e5)&(C>=1)&(ok.rolling(60).sum()>=55)
ret=C.pct_change(fill_method=None); bad=ret.abs()>.6
idx=C.index; TR=idx<'2022-01-01'; TE=~TR
sma=lambda x,n:x.rolling(n,min_periods=n).mean()
def rsi(c,n):
    x=c.diff(); u=x.clip(lower=0).ewm(alpha=1/n,adjust=False,min_periods=n).mean(); w=(-x.clip(upper=0)).ewm(alpha=1/n,adjust=False,min_periods=n).mean()
    return 100-100/(1+u/w.replace(0,1e-9))
R2=rsi(C,2); S200=sma(C,200); S50=sma(C,50); S20=sma(C,20); HI52=C.rolling(250,min_periods=200).max()
IBS=(C-L)/(H-L).replace(0,np.nan); VR=V/V.rolling(20).median().shift(1)
mret=ret.where(elig).mean(axis=1); MI=(1+mret.fillna(0)).cumprod(); MR2=rsi(MI.to_frame('m'),2)['m']; MUP=MI>MI.rolling(200).mean()
fx=lambda s:pd.DataFrame(np.repeat(s.values[:,None],C.shape[1],1),index=idx,columns=C.columns)
o,h,l,c,r2=[x.values for x in (O,H,L,C,R2)]; el=elig.values; bd=bad.values
def exits(S,kind,N,tp=None,lim=None):
    """S sygnał na zamkn. t; wejscie open t+1 (lub limit lim*C ważny 1 sesję); wyjscie: hold N / rsi2>70 / tp"""
    S=S.fillna(False).values.astype(bool)&el; T=len(idx); out=[]
    for j in range(S.shape[1]):
        free=0
        for t in np.flatnonzero(S[:,j]):
            if t<free or t+1>=T or np.isnan(o[t+1,j]): continue
            e=o[t+1,j]
            if lim is not None:
                P=c[t,j]*lim
                if not l[t+1,j]<=P: continue
                e=min(e,P)
            x=None
            for k in range(t+1,min(t+1+N,T)):
                if np.isnan(c[k,j]) : continue
                if tp and k>t+1 and o[k,j]>=e*tp: x=o[k,j];break
                if tp and h[k,j]>=e*tp and (lim is None or k>t+1): x=e*tp;break
                if kind=='rsi2' and r2[k,j]>70: x=c[k,j];break
            if x is None:
                if t+N>=T: continue
                k=t+N; x=c[k,j]
                if np.isnan(x): continue
            if bd[t+1:k+1,j].any(): continue
            out.append((t,j,k,x/e-1-COST)); free=k
    return pd.DataFrame(out,columns=['t','j','k','r'])
_b={}
def base(kind,N,tp):
    """średnia wszystkich płynnych spółek przy tym samym wyjściu, dla kazdego dnia"""
    key=(kind,N,tp)
    if key not in _b:
        n=len(idx); acc=np.full(c.shape,np.nan)
        for j in range(c.shape[1]):
            for t in np.flatnonzero(el[:,j]):
                if t+N>=n or np.isnan(o[t+1,j]): continue
                e=o[t+1,j]; x=None
                for k in range(t+1,t+1+N):
                    if tp and k>t+1 and o[k,j]>=e*tp: x=o[k,j];break
                    if tp and h[k,j]>=e*tp: x=e*tp;break
                    if kind=='rsi2' and r2[k,j]>70: x=c[k,j];break
                if x is None: x=c[t+N,j]
                acc[t,j]=x/e-1-COST
        _b[key]=np.nanmean(np.where(np.abs(acc)<1.5,acc,np.nan),axis=1)
    return _b[key]
def ev(name,S,kind='hold',N=10,tp=None,lim=None,show=True):
    X=exits(S,kind,N,tp,lim); b=base(kind,N,tp); X['ex']=X.r-b[X.t.values]; X['d']=idx[X.t.values]
    row=[name]
    for m in (X.d<'2022',X.d>='2022'):
        x=X[m]; 
        if len(x)<15: row+=[len(x)]+[np.nan]*5; continue
        w=x.groupby(x.d.dt.to_period('M')).ex.mean(); t=w.mean()/w.std()*np.sqrt(len(w))
        row+=[len(x),(x.r>0).mean()*100,x.r.mean()*100,x.r.median()*100,x.ex.mean()*100,t]
    y=X.groupby(X.d.dt.year).ex.mean(); row+=[f"{(y>0).sum()}/{len(y)}",(X.r<-.1).mean()*100 if len(X) else np.nan]
    if show: print("{:<44s}|TR n={:<5} {:5.1f}% śr{:+6.2f} med{:+6.2f} prz{:+6.2f} t{:+5.1f} |TE n={:<5} {:5.1f}% śr{:+6.2f} med{:+6.2f} prz{:+6.2f} t{:+5.1f} |lata {} <-10%:{:.1f}%".format(*row),flush=True)
    return X
