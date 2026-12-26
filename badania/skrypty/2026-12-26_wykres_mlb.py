from sim import *
from sklearn.ensemble import HistGradientBoostingRegressor as G
from sklearn.linear_model import Ridge
import time; t0=time.time()
u=U('dw.pkl'); O,H,L,C,V=u.O,u.H,u.L,u.C,u.V; el=u.el&(C.notna().cumsum()>=260)
F={}; lc=np.log(C); r=lc.diff()
for n in (1,2,3,5,10,20,40,60,120,250): F[f'r{n}']=lc-lc.shift(n)
for n in (10,20,60,120,250): F[f'hi{n}']=C/H.rolling(n).max()-1; F[f'lo{n}']=C/L.rolling(n).min()-1
for n in (5,10,20,40): F[f'rng{n}']=H.rolling(n).max()/L.rolling(n).min()-1
F['zwez']=F['rng10']/F['rng40']; F['atr']=u.atr; F['atrz']=u.atr/u.atr.shift(20)
for n in (20,50,200): F[f'sma{n}']=C/C.rolling(n).mean()-1
F['nach50']=C.rolling(50).mean()/C.rolling(50).mean().shift(10)-1
vm=V.rolling(60).median()
for n in (1,3,5,20): F[f'v{n}']=np.log((V.rolling(n).mean()+1)/(vm+1))
up_=V.where(r>0,0).rolling(20).sum()/V.rolling(20).sum(); F['vup']=up_; F['vmax']=np.log((V.rolling(20).max()+1)/(vm+1))
F['ibs']=(C-L)/(H-L).replace(0,np.nan); F['body']=(C-O)/u.atrz; F['knot']=(np.minimum(O,C)-L)/u.atrz; F['r2']=u.r2; F['r14']=rsi(C,14)
x_=np.arange(20); 
F['prosta20']=r.rolling(20).sum()/r.abs().rolling(20).sum(); F['prosta60']=r.rolling(60).sum()/r.abs().rolling(60).sum()
F['dniw']=(r>0).rolling(10).sum(); F['obr']=np.log((C*V).rolling(20).median()+1)
E_=el.values; names=list(F); T,N=C.shape
X=np.stack([F[k].where(el).rank(axis=1,pct=True).values for k in names],-1)   # ranking dnia – sam kształt, bez poziomu rynku
def target(h): 
    y=(C.shift(-h)/O.shift(-1)-1).where(~u.bad.rolling(h).max().shift(-h).fillna(0).astype(bool)); y=y.where(el); return y.sub(y.mean(axis=1),axis=0).clip(-.25,.25), y
yr=u.idx.year; from scipy.stats import spearmanr

def walk(h,X=X,al=1000):
    ye,ya=target(h); Y=ye.values; ok=E_&np.isfinite(Y)&(np.arange(T)[:,None]>260); S=np.full((T,N),np.nan); co=[]
    q=np.nan_to_num(X-.5)
    for y0 in range(2017,2027):
        cut=np.searchsorted(u.idx,pd.Timestamp(f'{y0}-01-01'))-h-1; tr=ok.copy(); tr[cut:]=False; te=E_&(yr==y0)[:,None]
        m=Ridge(al).fit(q[tr],Y[tr]); S[te]=m.predict(q[te]); co.append(m.coef_)
    return pd.DataFrame(S,index=u.idx,columns=C.columns),np.array(co),Y,ya
