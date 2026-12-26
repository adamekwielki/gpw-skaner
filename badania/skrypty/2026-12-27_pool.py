from sl import *
import sys
from joblib import Parallel,delayed
EUR='de fr es it nl be pt fi at'.split(); XT=EUR[:-1]+'gb ch se no dk cz'.split(); EMK='ro gr tr id th my sa za br mx cl kr tw in'.split()
def pol(r,seas):
    m=wcz(r,2e5); C=m.C; el=m.el
    if seas: el=el&(m.el.astype(float).rolling(250,min_periods=200).mean().shift(250)>=.8)
    r2=rsi(C,2); s200=C.rolling(200,min_periods=180).mean(); r5=(C/C.shift(5)-1)*100; mo=(C.shift(10)/C.shift(130)-1).where(el).rank(axis=1,pct=True)
    pc=C.shift(1); atr=(np.maximum(m.H-m.L,np.maximum((m.H-pc).abs(),(m.L-pc).abs())).rolling(14).mean()/C)
    sg=(r2<10)&(C>s200)&(r5<=-8)&el; b=(1+m.mr); q=lambda x:x.add_prefix('')
    return dict(o=m.O,l=m.L,h=m.H,c=C,r2=r2,sg=sg,mo=mo,atr=atr,r5=r5),m.mr
def zlacz(R,seas):
    P=Parallel(n_jobs=2)(delayed(pol)(r,seas) for r in R); idx=sorted(set().union(*[p[0]['c'].index for p in P])); idx=pd.DatetimeIndex(idx); idx=idx[idx>='2013-12-01']
    A={k:np.hstack([p[0][k].reindex(idx).astype('float64').values for p in P]) for k in P[0][0]}; A['sg']=np.nan_to_num(A['sg']).astype(bool); A['idx']=idx
    A['ryn']=pd.concat([p[1].reindex(idx) for p in P],axis=1).mean(axis=1).fillna(0); A['cf']=pd.DataFrame(A['c']).ffill().values; A['kr']=np.concatenate([[r]*p[0]['c'].shape[1] for r,p in zip(R,P)]); A['nz']=np.concatenate([list(p[0]['c'].columns) for p in P])
    # następna sesja danej spółki: używamy przesuniętych tablic własnych
    return A
def sim(A,K=10,lim=.03,h=3,wy='h',pen=.995,koszt=.004,start='2015-01-01',end=None,mno=1,mom=None,tp=None,seed=0,pri='r5',lew=1.):
    o,l,c,hh,cf=A['o'],A['l'],A['c'],A['h'],A['cf']; idx=A['idx']; t0=idx.searchsorted(pd.Timestamp(start)); T=len(idx) if end is None else idx.searchsorted(pd.Timestamp(end)); rng=np.random.default_rng(seed); cash=1.; P={}; eq=[]; tr=[]; Z=[]; inv=[]
    for t in range(t0,T):
        E=eq[-1] if eq else 1.; F=[]
        for j,L,s in Z:
            if j in P: continue
            if not np.isfinite(o[t,j]): F and None; continue
            if L is None: F.append((j,o[t,j]))
            elif l[t,j]<=L*pen: F.append((j,min(o[t,j],L)))
        rng.shuffle(F)
        for j,e in F:
            if len(P)>=K: break
            k=E/K*lew; k=min(k,cash) if lew==1 else k
            if k<=1e-9: break
            cash-=k; P[j]=[e,k*(1-koszt/2),0,t]
        v=0
        for j in list(P):
            q=P[j]; x=None
            if np.isfinite(c[t,j]):
                q[2]+=1
                if tp and q[2]>1 and hh[t,j]>=q[0]*(1+tp): x=max(o[t,j],q[0]*(1+tp)) if np.isfinite(o[t,j]) else q[0]*(1+tp)
                elif q[2]>=h or (wy=='r2' and A['r2'][t,j]>70): x=c[t,j]
            elif t-q[3]>15: x=cf[t,j]
            if x is not None:
                g=float(np.clip(x/q[0],.4,1.6)); cash+=q[1]*g*(1-koszt/2); tr.append((idx[q[3]],j,g-1-koszt)); del P[j]
            else: v+=q[1]*np.clip(cf[t,j]/q[0],.4,1.6)
        eq.append(cash+v); inv.append(v/(cash+v)); S=A['sg'][t].copy()
        if mom: S&=A['mo'][t]>=mom
        J=[j for j in np.flatnonzero(S) if j not in P]
        J.sort(key=lambda j:A['r5'][t,j] if pri=='r5' else -A['mo'][t,j])
        n=(K-len(P))*mno; Z=[(j,None if lim is None else c[t,j]*(1-(lim if lim<1 else (lim-1)*10*A['atr'][t,j])),t) for j in J[:n]]
    s=pd.Series(eq,index=idx[t0:T]); return s,pd.DataFrame(tr,columns=['d','j','r']),float(np.mean(inv))
def st(s): return ((s.iloc[-1]/s.iloc[0])**(250/len(s))-1)*100,(s/s.cummax()-1).min()*100
def op(n,s,tr,inv):
    a,b=s[:'2020'],s['2021':]; t1,t2=tr[tr.d<'2021'],tr[tr.d>='2021']; y=s.groupby(s.index.year).last(); y=(y/y.shift(1).fillna(s.iloc[0])-1)*100
    print(f"{n:<44s} 15–20 {st(a)[0]:5.1f}%/{st(a)[1]:4.0f} ({t1.r.mean()*100:+.2f}% {(t1.r>0).mean()*100:.0f}%) | 21–26 {st(b)[0]:5.1f}%/{st(b)[1]:4.0f} ({t2.r.mean()*100:+.2f}% {(t2.r>0).mean()*100:.0f}%) szt/rok {len(tr)/12:.0f} zainw {inv*100:.0f}% lata+ {(y>0).sum()}/{len(y)}",flush=True)
if __name__=='__main__':
    for nm,R in (('EUROPA XTB (14 giełd)',XT),('STREFA EURO',EUR),('ROZWIJAJĄCE SIĘ',EMK)):
        A=zlacz(R,True); pd.to_pickle(A,f'A_{nm[:6]}.pkl'); m=(1+A['ryn']['2015':]).cumprod(); print('\n#####',nm,A['c'].shape,'rynek 15–20 %.1f/%.0f 21–26 %.1f/%.0f'%(*st(m[:'2020']),*st(m['2021':])),'sygnałów/dzień',round(A['sg'][270:].sum(axis=1).mean(),1))
        for mno in (1,4):
            for lim in (None,.03,.05,.07,1.1,1.15,1.2):
                if lim is None and mno>1: continue
                for h,wy in ((3,'h'),(7,'r2')): op(f'lim {lim} {wy}{h} zleceń×{mno}',*sim(A,lim=lim,h=h,wy=wy,mno=mno))
