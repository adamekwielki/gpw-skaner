import warnings; warnings.filterwarnings('ignore')
import pandas as pd, numpy as np
def ew(x,n): return x.ewm(alpha=1/n,adjust=False,min_periods=n).mean()
def rsi(c,n): d=c.diff(); return 100-100/(1+ew(d.clip(lower=0),n)/ew(-d.clip(upper=0),n).replace(0,1e-9))
def load(f):
    d=pd.read_pickle(f); return {t:pd.DataFrame({k:d[k][t] for k in('Open','High','Low','Close')}).dropna() for t in d['Close'].columns}
IX=load('x_ix.pkl'); ST=load('x_st.pkl')
IDX=[t for t in IX if t[0]=='^']; FX=[t for t in IX if t.endswith('=X')]; CM=[t for t in IX if t.endswith('=F')]; KR=['BTC-USD','ETH-USD']
swap={**{t:.00020 for t in IDX},**{t:.00015 for t in FX},**{t:.00025 for t in CM},**{t:.0008 for t in KR}}
cost={**{t:.0003 for t in IDX},**{t:.00015 for t in FX},**{t:.0006 for t in CM},**{t:.0015 for t in KR}}
def sygn(x):
    c=x.Close; r2=rsi(c,2); s200=c.rolling(200).mean(); s50=c.rolling(50).mean(); s5=c.rolling(5).mean(); ibs=(c-x.Low)/(x.High-x.Low).replace(0,np.nan); d=x.index.to_series()
    dom=pd.Series(x.index.to_period('M'),index=x.index); od=pd.Series(1,index=x.index).groupby(dom).cumsum(); do=pd.Series(1,index=x.index)[::-1].groupby(dom[::-1]).cumsum()[::-1]
    def st(en,ex,mx=10):
        p=np.zeros(len(x)); on=0;k=0; e=en.fillna(False).values; q=ex.fillna(False).values
        for i in range(len(x)):
            if on:
                k+=1
                if q[i] or k>=mx: on=0
            elif e[i]: on=1;k=0
            p[i]=on
        return pd.Series(p,index=x.index)
    hi,lo=c.rolling(100).max(),c.rolling(100).min(); tr=pd.Series(np.where(c>=hi,1.,np.where(c<=lo,-1.,np.nan)),index=x.index).ffill().fillna(0)
    m=np.sign(c/c.shift(250)-1).fillna(0)
    return {'RSI2<10 nad SMA200':st((r2<10)&(c>s200),r2>70),'IBS<0,2 nad SMA200':st((ibs<.2)&(c>s200),ibs>.7,5),'RSI2<10+IBS<0,3 (bez trendu)':st((r2<10)&(ibs<.3),r2>70),'3 spadki nad SMA200':st((c.diff()<0).rolling(3).sum().eq(3)&(c>s200),c>s5),'przełom miesiąca':((do<=2)|(od<=3)).astype(float).shift(-1).fillna(0) if False else ((do<=3)|(od<=2)).astype(float),'trend 100 dni (long/short)':tr,'momentum 12m (long/short)':m,'long zawsze':pd.Series(1.,index=x.index)}
def ret(x,p,t):   # pozycja ustalona na zamknięciu t (kupno na zamknięciu), wynik t+1
    r=x.Close.pct_change(); q=p.shift(1).fillna(0); w=(x.index.to_series().diff().dt.days.fillna(1)); return q*r-q.abs()*swap.get(t,.0002)*w-(p-p.shift(1).fillna(0)).abs().shift(1).fillna(0)*cost.get(t,.0003)
def pod(R,n):
    R=R[R.index>='2006-01-01']; a,b=R[R.index<'2016'],R[R.index>='2016']; f=lambda z:(z.mean()*252*100,z.mean()/z.std()*252**.5 if z.std()>0 else 0); s=(1+R).cumprod(); dd=(s/s.cummax()-1).min()*100
    print(f"  {n:<32s} 06–15: {f(a)[0]:+5.1f}%/rok Sh {f(a)[1]:+.2f} | 16–26: {f(b)[0]:+5.1f}%/rok Sh {f(b)[1]:+.2f} | obsun. {dd:5.1f}% | w grze {100*(R!=0).mean():.0f}%")
if __name__=='__main__':
    S={}
    for g,nm in ((IDX,'INDEKSY (12)'),(FX,'WALUTY (8)'),(CM,'SUROWCE (6)'),(KR,'KRYPTO')):
        print('##',nm)
        for k in sygn(IX[g[0]]):
            R=pd.concat({t:ret(IX[t],sygn(IX[t])[k],t) for t in g},axis=1).fillna(0).mean(axis=1); S[(nm,k)]=R; pod(R,k)
    print('## AKCJE duże (38, dzisiejsi zwycięzcy – zawyżone)')
    for k in ('RSI2<10 nad SMA200','IBS<0,2 nad SMA200','long zawsze'):
        R=pd.concat({t:ret(ST[t],sygn(ST[t])[k],t) for t in ST},axis=1).fillna(0).mean(axis=1); pod(R,k)
    pd.to_pickle(S,'ixS.pkl')
