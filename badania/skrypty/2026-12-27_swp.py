import sys,gc; from sl import *
from joblib import Parallel,delayed
SW='de fr gb es it nl be pt ch se no dk fi at pl ro br mx sa my tw kr us jp hk au ca il sg'.split()
def p1(r):
    m=wcz(r,3e5); C=m.C; R=C.pct_change(fill_method=None); zle=(R.max()>1.2)|(R.min()<-.75); el0=m.el&~zle; f=lambda k:el0&(m.el.astype(float).rolling(250,min_periods=200).mean().shift(k)>=.8)
    vm=m.V.rolling(20,min_periods=15).median().shift(1); H=lambda n:C.shift(1).rolling(n,min_periods=int(n*.8)).max(); sm=lambda n:(C>C.rolling(n,min_periods=int(n*.9)).mean()).where(C.notna())
    U=C.div(m.fx,axis=0); Uo=m.O.div(m.fx,axis=0)
    d=dict(u=U,o=Uo,e1=f(250),e3=f(750),h250=C/H(250)-1,h120=C/H(120)-1,h500=C/H(500)-1,rv=m.V/vm,ret=R,s50=sm(50),s100=sm(100),s200=sm(200),ob=m.ob)
    return {k:v.astype('float32') for k,v in d.items()},m.mr
def zbuduj():
    P=[p1(r) for r in SW]; idx=pd.DatetimeIndex(sorted(set().union(*[p[0]['u'].index for p in P]))); idx=idx[(idx>='2014-06-01')&(idx.weekday<5)]; A={}
    for k in list(P[0][0]):
        L=[]
        for p in P: x=p[0].pop(k).reindex(idx); x=x.ffill(limit=4) if k in('u','s50','s100','s200','e1','e3') else x; L.append(x.values)
        A[k]=np.hstack(L); del L; gc.collect()
        if k=='u': kol=None
    A['idx']=idx; A['kr']=np.concatenate([[r]*p[1] for r,p in zip(SW,[(0,n) for n in N_])]) if False else None; return A,P
def sim(A,sg,el='e1',wyj='s100',K=20,koszt=.005,rk='rv',cap=None,haz=0.,seed=0,h=None,start='2015-01-01',lewar=1.,wej='c'):
    idx=A['idx']; u=A['cf']; t0=idx.searchsorted(pd.Timestamp(start)); rng=np.random.default_rng(seed); cash=1.; P={}; eq=[]; tr=[]; Z=[]; X=[]; E_=A[el]; W=A[wyj]; RV=A['rv']
    for t in range(t0,len(idx)):
        E=eq[-1] if eq else 1.
        for j in X: q=P.pop(j); g=u[t,j]/q[0]; g=min(g,1+cap) if cap else g; cash+=q[1]*g*(1-koszt/2); tr.append((idx[q[2]],j,g-1-koszt,t-q[2]))
        if haz:
            for j in list(P):
                if rng.random()<haz/250: q=P.pop(j); cash+=q[1]*u[t,j]/q[0]*.3; tr.append((idx[q[2]],j,u[t,j]/q[0]*.3-1,t-q[2]))
        for j in Z:
            if len(P)>=K or not np.isfinite(A['u'][t,j]) or j in P: continue
            k=min(E/K,cash)
            if k<=1e-9: break
            cash-=k; P[j]=[u[t,j],k*(1-koszt/2),t]
        eq.append(cash+sum(q[1]*(min(u[t,j]/q[0],1+cap) if cap else u[t,j]/q[0]) for j,q in P.items())); X=[j for j in P if (W[t,j]!=1 if h is None else t-P[j][2]>=h)]
        J=np.flatnonzero(sg[t]&(E_[t]==1)); J=[j for j in J if j not in P]
        if rk=='los': rng.shuffle(J)
        else: J.sort(key=lambda j:-np.nan_to_num(A[rk][t,j]))
        Z=J[:K-len(P)+len(X)]
    return pd.Series(eq,index=idx[t0:]),pd.DataFrame(tr,columns=['d','j','r','h'])
def st(s): return ((s.iloc[-1]/s.iloc[0])**(261/len(s))-1)*100,(s/s.cummax()-1).min()*100
def pr(n,s,t=None):
    y=s.groupby(s.index.year).last(); y=(y/y.shift(1).fillna(s.iloc[0])-1)*100; a,b=st(s[:'2020']),st(s['2021':]); d=s.pct_change(); print(f"{n:<34s} 15–20 {a[0]:5.1f}/{a[1]:4.0f} | 21–26 {b[0]:5.1f}/{b[1]:4.0f} | Sh {d.mean()/d.std()*16.1:.2f} lata+ {(y>0).sum()}/{len(y)}"+('' if t is None else f" | {len(t)/12:.0f}/rok śr {t.r.mean()*100:+.1f}% wygr {(t.r>0).mean()*100:.0f}% dni {t.h.mean():.0f}"),flush=True)
if __name__=='__main__':
    P=[p1(r) for r in SW]; idx=pd.DatetimeIndex(sorted(set().union(*[p[0]['u'].index for p in P]))); idx=idx[(idx>='2014-06-01')&(idx.weekday<5)]; A={}; kr=np.concatenate([[r]*p[0]['u'].shape[1] for r,p in zip(SW,P)]); nz=np.concatenate([list(p[0]['u'].columns) for p in P])
    for k in list(P[0][0]):
        L=[]
        for p in P: x=p[0].pop(k).reindex(idx); x=x.ffill(limit=4) if k in('u','s50','s100','s200','e1','e3') else x; L.append(x.values)
        A[k]=np.hstack(L); del L; gc.collect()
    A['idx']=idx; A['kr']=kr; A['nz']=nz; A['cf']=pd.DataFrame(A['u']).ffill().values.astype('float64'); pd.to_pickle(A,'SW.pkl'); print(A['u'].shape,'płynnych',int(np.nansum(A['e1'][-300])),int(np.nansum(A['e3'][-300])))
    for e in('e1','e3'):
        R=np.vstack([np.zeros((1,len(kr))),A['cf'][1:]/A['cf'][:-1]-1]).clip(-.4,.4); q=np.vstack([np.zeros((1,len(kr)),bool),A[e][:-1]==1]); b=pd.Series(np.nanmean(np.where(q,R,np.nan),axis=1),index=idx)['2015':].fillna(0); pr('ŚREDNIA SPÓŁKA '+e,(1+b).cumprod())
    S=lambda h='h250',v=3,mx=99:(A[h]>0)&(A['rv']>=v)&(A['rv']<mx)
    s,t=sim(A,S()); pr('BAZA 52t, 3×, SMA100',s,t); t.assign(kr=kr[t.j]).to_pickle('SWt.pkl'); s.to_pickle('SWs.pkl')
    for n,k,q in (('obrót ≥2×',{},S(v=2)),('obrót ≥5×',{},S(v=5)),('obrót ≥10×',{},S(v=10)),('szczyt 120 s.',{},S('h120')),('szczyt 2 lata',{},S('h500')),('wyjście SMA50',dict(wyj='s50'),S()),('wyjście SMA200',dict(wyj='s200'),S()),('trzymaj 60 s.',dict(h=60),S()),('kolejność losowa 1',dict(rk='los',seed=1),S()),('kolejność losowa 2',dict(rk='los',seed=2),S()),('kolejność losowa 3',dict(rk='los',seed=3),S()),('10 miejsc',dict(K=10),S()),('40 miejsc',dict(K=40),S()),('koszt 1%',dict(koszt=.01),S()),('koszt 1,5%',dict(koszt=.015),S()),('zysk ≤+100%',dict(cap=1.),S()),('DOJRZAŁE 3 LATA',dict(el='e3'),S()),('dojrzałe 3 lata, losowa kol.',dict(el='e3',rk='los'),S()),('bankructwa 3%/rok −70%',dict(haz=.03),S()),('bankructwa 6%/rok −70%',dict(haz=.06),S())): s,t=sim(A,q,**k); pr(n,s,t)
    rng=np.random.default_rng(7); B=S()&(A['e1']==1)
    for z in range(4):
        q=np.zeros_like(B)
        for d in np.flatnonzero(B.any(axis=1)):
            c=np.flatnonzero((A['e1'][d]==1)&(A['s100'][d]==1)); n=int(B[d].sum()); q[d,rng.choice(c,min(n,len(c)),replace=False)]=1
        s,t=sim(A,q,rk='los',seed=z); pr('LOSOWE spółki w trendzie',s,t)
