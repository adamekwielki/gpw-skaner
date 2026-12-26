import warnings; warnings.filterwarnings('ignore')
import yfinance as yf,pandas as pd,numpy as np
K='BTC ETH XRP LTC BCH ADA LINK XLM TRX DOGE ETC XMR DASH ZEC EOS NEO IOTA BNB XTZ ATOM ALGO VET THETA FIL DOT SOL AVAX UNI7083 AAVE MATIC NEAR'.split()
F='ES=F NQ=F YM=F RTY=F GC=F SI=F HG=F PL=F CL=F NG=F HO=F RB=F ZC=F ZW=F ZS=F KC=F SB=F CC=F CT=F LE=F HE=F ZN=F ZB=F ZF=F'.split()
W='EURUSD=X GBPUSD=X USDJPY=X AUDUSD=X USDCAD=X USDCHF=X NZDUSD=X EURJPY=X GBPJPY=X EURPLN=X USDPLN=X USDSEK=X USDNOK=X USDMXN=X USDZAR=X USDTRY=X'.split()
c=yf.download([k+'-USD' for k in K],start='2014-09-01',auto_adjust=True,progress=False)['Close']; f=yf.download(F,start='2001-01-01',auto_adjust=True,progress=False)['Close']; w=yf.download(W,start='2004-01-01',auto_adjust=True,progress=False)['Close']
for x,n in((c,'c'),(f,'f'),(w,'w')): x.to_pickle(f'x_{n}.pkl')
def st(r,an): r=r.dropna(); e=(1+r).cumprod(); return f"{(e.iloc[-1]**(an/len(r))-1)*100:6.1f}%/{(e/e.cummax()-1).min()*100:4.0f}/Sh {r.mean()/r.std()*an**.5:4.2f}"
def fm(r,an,cut): return ' | '.join(st(r[a:b],an) for a,b in cut)
CK=(('2015','2020'),('2021','2026'),('2024','2026'))
for nm in('BTC-USD','ETH-USD'):
    s=c[nm].dropna(); r=s.pct_change(); print('##',nm,'trzymaj',fm(r,365,CK))
    for L in (10,20,50,100,200): p=(s>s.rolling(L).mean()).shift(1).fillna(False).astype(float); print(f'  >SMA{L}',fm(p*r-p.diff().abs()*.001,365,CK))
    for L in (20,55): 
        hi=s>=s.rolling(L).max(); lo=s<=s.rolling(L//2).min(); p=pd.Series(np.where(hi,1.,np.where(lo,0.,np.nan)),index=s.index).ffill().fillna(0).shift(1); print(f'  Donchian {L}/{L//2}',fm(p*r-p.diff().abs()*.001,365,CK)); v=(.4/(r.rolling(30).std()*365**.5)).clip(upper=1).shift(1); print(f'  jw. + zmienność 40%',fm(p*v*r-(p*v).diff().abs()*.001,365,CK))
    d=r.index.weekday; print('  dni tyg. bp',[round(r[(d==i)&(r.index>='2021')].mean()*1e4) for i in range(7)],[round(r[(d==i)&(r.index<'2021')].mean()*1e4) for i in range(7)])
R=c.pct_change(fill_method=None).clip(-.6,2); T={}
for L in(20,50,100): p=(c>c.rolling(L).mean()).shift(1).fillna(False).astype(float).where(c.notna(),0); n=c.notna().sum(axis=1); w0=p.div(n,axis=0); T[f'kosz krypto >SMA{L}']=(w0*R).sum(axis=1)-w0.diff().abs().sum(axis=1)*.002
T['kosz krypto trzymaj']=R.mean(axis=1)
for L in(7,30,90): m=c.pct_change(L,fill_method=None).rank(axis=1,ascending=False); g=(m<=5).astype(float)/5; g=g[g.index.weekday==0].reindex(c.index).ffill().shift(1); T[f'krypto top5 mom {L}d tyg.']=(g*R).sum(axis=1)-g.diff().abs().sum(axis=1)*.002; b=(c['BTC-USD']>c['BTC-USD'].rolling(50).mean()).shift(1).fillna(False).astype(float); gg=g.mul(b,axis=0); T[f'  jw. gdy BTC>SMA50']=(gg*R).sum(axis=1)-gg.diff().abs().sum(axis=1)*.002; print(f'mom{L}',fm(T[f'krypto top5 mom {L}d tyg.'],365,(('2018','2020'),('2021','2026'),('2024','2026'))),' BTC>SMA50',fm(T['  jw. gdy BTC>SMA50'],365,(('2018','2020'),('2021','2026'),('2024','2026'))))
for k in T:
    if 'kosz' in k: print(k,fm(T[k],365,(('2018','2020'),('2021','2026'),('2024','2026'))))
CF=(('2003','2013'),('2014','2020'),('2021','2026'))
def trend(X,nm,an,koszt,vol=.1):
    X=X.where(X>0); r=X.pct_change(fill_method=None).clip(-.25,.25); sg=r.ewm(span=60).std()*an**.5
    for n,s in (('SMA200',np.sign(X-X.rolling(200).mean())),('SMA50',np.sign(X-X.rolling(50).mean())),('mom 12m',np.sign(X/X.shift(250)-1)),('zestaw 1/3/12m',(np.sign(X/X.shift(21)-1)+np.sign(X/X.shift(63)-1)+np.sign(X/X.shift(250)-1))/3)):
        p=(s*(vol*1.8/sg).clip(upper=3)).div(X.notna().sum(axis=1),axis=0); p=p[p.index.weekday==4].reindex(X.index).ffill(limit=6).shift(1); q=(p*r).sum(axis=1)-p.diff().abs().sum(axis=1)*koszt; print(f'{nm} {n:<16s} L/S',fm(q,an,CF),'| tylko L',fm((p.clip(lower=0)*r).sum(axis=1)-p.clip(lower=0).diff().abs().sum(axis=1)*koszt,an,CF))
trend(f,'surowce+indeksy+obligacje',250,.0005); trend(w,'waluty',260,.0003)
# rewers walut krótkoterminowy
X=w; r=X.pct_change(fill_method=None).clip(-.1,.1); z=(X-X.rolling(20).mean())/X.rolling(20).std(); p=(-z.clip(-2,2)/2).div(X.notna().sum(axis=1),axis=0).shift(1); print('waluty rewers 20d',fm(((p*r).sum(axis=1)-p.diff().abs().sum(axis=1)*.0002)*5,260,CF))
