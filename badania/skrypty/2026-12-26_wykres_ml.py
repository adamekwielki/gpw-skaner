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
for h in (5,10,20):
    ye,ya=target(h); Y=ye.values; ok=E_&np.isfinite(Y)&(np.arange(T)[:,None]>260); S=np.full((T,N),np.nan); S2=S.copy()
    for y0 in range(2017,2027):
        cut=np.searchsorted(u.idx,pd.Timestamp(f'{y0}-01-01'))-h-1; tr=ok.copy(); tr[cut:]=False; te=E_&(yr==y0)[:,None]
        y=Y[tr]; m=G(max_iter=200,learning_rate=.03,max_leaf_nodes=16,min_samples_leaf=800,l2_regularization=10,random_state=0).fit(X[tr],y); S[te]=m.predict(X[te])
        q=np.nan_to_num(X-.5); S2[te]=Ridge(1000).fit(q[tr],y).predict(q[te])
    if h==10: np.save('ml10.npy',S)
    for nm,s in (('drzewa',S),('liniowy',S2)):
        rk=pd.DataFrame(s,index=u.idx).rank(axis=1,pct=True).values; d=np.arange(T)%h==0
        ic=[spearmanr(s[t][k],Y[t][k])[0] for t in np.flatnonzero(d) if (k:=np.isfinite(s[t])&np.isfinite(Y[t])).sum()>40]
        out=[]
        for a,b in ((.95,1.01),(.9,1.01),(0,.1)):
            z=np.array([[u.idx[t].year,np.nanmean(Y[t][k]),np.nanmean(ya.values[t][k])] for t in np.flatnonzero(d) if (k:=(rk[t]>a if a else rk[t]<=b)&np.isfinite(Y[t])).sum()>2]); e=z[:,1]
            ys=pd.Series(e).groupby(z[:,0]).mean(); out.append(f"{'górne' if a else 'dolne'} {100-a*100 if a else b*100:.0f}%: nad rynek {e.mean()*100:+.2f}% (t{e.mean()/e.std()*len(e)**.5:+.1f}, od 2022 {e[z[:,0]>=2022].mean()*100:+.2f}%) brutto {z[:,2].mean()*100:+.2f}% lata {(ys>0).sum()}/{len(ys)}")
        print(f'H{h} {nm}: IC {np.mean(ic):+.3f} (t{np.mean(ic)/np.std(ic)*len(ic)**.5:.1f}) | '+' | '.join(out),flush=True)
print(round(time.time()-t0),'s')
