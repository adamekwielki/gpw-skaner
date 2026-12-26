import sys; from sl import *
from joblib import Parallel,delayed
XTB=['de','fr','gb','es','it','nl','be','pt','ch','se','no','dk','fi','cz']
KO={**{r:.003 for r in 'de fr gb es it nl be ch se no dk fi kr tw in br za'.split()}}
def prep(r):
    m=wcz(r); S=sygnaly(m); C=m.C; vm=m.V.rolling(20,min_periods=15).median().shift(1)
    d=dict(r=r,idx=m.idx,o=m.O.values,l=m.L.values,c=C.values,cf=C.ffill().values,s50=C.rolling(50,min_periods=45).mean().values,s100=C.rolling(100,min_periods=90).mean().values,r2=rsi(C,2).values,rv=(m.V/vm).values,mup=(m.MI>m.MI.rolling(200).mean()).values,el=m.el.values,MI=m.MI,n=m.n.values,
      m12=(C.shift(21)/C.shift(250)-1).where(m.el).values,hi20=C.rolling(20).max().values,lo50=C.shift(1).rolling(50).min().values)
    d['sig']={k:S[k].values for k in ('szczyt 52 tyg., obrót 3×','wystrzał +8% przy szczycie','szczyt 52 tyg.','📉 mocne cofnięcie','RSI2<5, top momentum','panika, top momentum','wybicie 120 sesji, obrót 1,5×')}; return d
def sim(d,sig,K=10,wy=('h',20),lim=None,rynek=False,koszt=.004,start='2014-01-01',reg=None):
    T,N=d['c'].shape; t0=d['idx'].searchsorted(pd.Timestamp(start)); o,l,c,cf=d['o'],d['l'],d['c'],d['cf']; cash=1.; P={}; eq=[]; tr=[]; od=[]; X=set(); rng=np.random.default_rng(0)
    for t in range(t0,T):
        E=eq[-1] if eq else 1.
        for j in list(X):
            if np.isfinite(o[t,j]): q=P.pop(j); cash+=q[1]*o[t,j]/q[0]*(1-koszt/2); tr.append((d['idx'][q[2]],o[t,j]/q[0]-1-koszt,t-q[2])); X.discard(j)
        for j in od:
            if j in P or len(P)>=K: continue
            x=o[t,j]
            if lim is not None:
                L=c[t-1,j]*(1-lim); x=min(x,L) if (np.isfinite(l[t,j]) and l[t,j]<=L) else np.nan
            if not np.isfinite(x): continue
            k=min(E/K,cash)
            if k<=1e-9: break
            cash-=k; P[j]=[x,k*(1-koszt/2),t,x]
        v=0
        for j,q in P.items(): 
            v+=q[1]*cf[t,j]/q[0]; q[3]=max(q[3],cf[t,j])
            if t-q[2]>10 and not np.isfinite(c[max(0,t-10):t+1,j]).any(): X.add(j)
            k,a=wy; z=(k=='h' and t-q[2]+1>=a) or (k=='sma' and (c[t,j]<d[a][t,j])) or (k=='tr' and cf[t,j]<q[3]*(1-a)) or (k=='r2' and (d['r2'][t,j]>70 or t-q[2]>=a))
            if z: X.add(j)
        eq.append(cash+v); od=[]
        if (not rynek or d['mup'][t]):
            J=np.flatnonzero(sig[t]&d['el'][t])
            if len(J): J=J[np.argsort(-np.nan_to_num(d['rv'][t,J]))]; od=[j for j in J if j not in P][:K-len(P)+len(X)]
    # wymuszenie zamknięcia pozycji bez notowań pominięte
    return pd.Series(eq,index=d['idx'][t0:T]),tr
def mom(d,n=10,rynek=False,koszt=.004,start='2014-01-01',co=1):
    idx=d['idx']; t0=idx.searchsorted(pd.Timestamp(start)); C=pd.DataFrame(d['cf'],index=idx); R=C.pct_change().clip(-.5,.5).values; w=np.zeros(C.shape[1]); e=1.; eq=[]; mies=idx.to_period('M')
    nast=None
    for t in range(t0,len(idx)):
        g=np.nansum(w*np.nan_to_num(R[t])); e*=1+g; w=w*(1+np.nan_to_num(R[t]))/(1+g)
        if nast is not None: e*=1-np.abs(nast-w).sum()*koszt/2; w=nast; nast=None
        eq.append(e)
        if t+1<len(idx) and mies[t+1]!=mies[t] and (idx[t].month%co==0):
            m=d['m12'][t].copy(); m[~d['el'][t]]=np.nan; k=np.isfinite(m).sum(); nast=np.zeros(len(m))
            if k>=2*n and (not rynek or d['mup'][t]): nast[np.argsort(-np.nan_to_num(m,nan=-9))[:n]]=1/n
    return pd.Series(eq,index=idx[t0:]),[]
def st(s,a=None,b=None):
    s=s[a:b]; return ((s.iloc[-1]/s.iloc[0])**(250/len(s))-1)*100,(s/s.cummax()-1).min()*100
def fm(S): x,y=st(S,None,'2020'),st(S,'2021'); return f"{x[0]:5.1f}/{x[1]:4.0f}  {y[0]:5.1f}/{y[1]:4.0f}"
W={'rynek':None,'A 52t+3×, 20 s.':('szczyt 52 tyg., obrót 3×',('h',20)),'B 52t+3×, 60 s.':('szczyt 52 tyg., obrót 3×',('h',60)),'C 52t+3×, do SMA50':('szczyt 52 tyg., obrót 3×',('sma','s50')),'D 52t+3×, do SMA100':('szczyt 52 tyg., obrót 3×',('sma','s100')),'E 52t+3×, stop kroczący 20%':('szczyt 52 tyg., obrót 3×',('tr',.2)),'F jak C, rynek↑':('szczyt 52 tyg., obrót 3×',('sma','s50'),1),
 'G +8% szczyt, 20 s.':('wystrzał +8% przy szczycie',('h',20)),'H cofnięcie −3%, RSI2>70':('📉 mocne cofnięcie',('r2',7),0,.03),'I RSI2 mom −3%':('RSI2<5, top momentum',('r2',7),0,.03),'J momentum 12m top10':'m','K momentum, rynek↑':'mr'}
def kraj(r):
    try: d=prep(r)
    except Exception as e: return r,None,str(e)
    if (d['n'][-2500:]>=20).mean()<.8: return r,None,'mało'
    k=KO.get(r,.006); o={}
    for n,w in W.items():
        if w is None: o[n]=d['MI'][d['MI'].index>='2014'],[]
        elif w=='m': o[n]=mom(d,koszt=k)
        elif w=='mr': o[n]=mom(d,rynek=True,koszt=k)
        else: o[n]=sim(d,d['sig'][w[0]],wy=w[1],rynek=len(w)>2 and w[2]==1,lim=w[3] if len(w)>3 else None,koszt=k)
    return r,o,'ok'
if __name__=='__main__':
    import glob; R=[os.path.basename(x)[:-4] for x in glob.glob('sw/*.pkl')]; R=[x for x in R if x not in('fx','ee','lv','lt','hu','cz')]
    Z=Parallel(n_jobs=2)(delayed(kraj)(r) for r in R); print([(z[0],z[2]) for z in Z if z[1] is None]); Z={z[0]:z[1] for z in Z if z[1]}; pd.to_pickle(Z,'sp2.pkl')
    q=[]
    for r,o in Z.items():
        for n,(s,tr) in o.items(): a,b=st(s,None,'2020'),st(s,'2021'); q.append((r,n,a[0],a[1],b[0],b[1],np.mean([x[1] for x in tr])*100 if tr else np.nan,np.mean([x[1]>0 for x in tr])*100 if tr else np.nan,len(tr)))
    q=pd.DataFrame(q,columns='r n c1 d1 c2 d2 sr win nt'.split()); q.to_pickle('sp2q.pkl')
    p1=q.pivot(index='r',columns='n',values='c1'); p2=q.pivot(index='r',columns='n',values='c2'); dd=q.pivot(index='r',columns='n',values='d2')
    for nm,p in (('2014–20',p1),('2021–26',p2),('obsunięcie 21–26',dd)): p.index=[NAZ[x] for x in p.index]; print('\n##',nm); print(p[list(W)].round(0).astype(int).rename(columns=lambda s:s[:11]).to_string()); print('śr.',p[list(W)].mean().round(1).tolist()); print('lepsze od rynku',[int((p[n]>p['rynek']).sum()) for n in W],'z',len(p))
