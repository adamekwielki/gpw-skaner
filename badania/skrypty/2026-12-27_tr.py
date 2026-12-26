from pool import *
def pol2(r,seas):
    m=wcz(r,3e5); C=m.C; el=m.el; R=C.pct_change(fill_method=None); zle=(R.max()>1.2)|(R.min()<-.75); el=el&~zle
    if seas: el=el&(m.el.astype(float).rolling(250,min_periods=200).mean().shift(250)>=.8)
    if r in FX or r=='gb': fx=m.fx/m.fx.iloc[-1]
    else: fx=m.fx/m.fx.iloc[-1]
    U=C.div(m.fx,axis=0)    # w USD
    vm=m.V.rolling(20,min_periods=15).median().shift(1); h=C.shift(1).rolling(250,min_periods=200).max()
    d=dict(u=U,el=el,m12=(C.shift(21)/C.shift(250)-1).where(el),m6=(C.shift(10)/C.shift(130)-1).where(el),vol=R.rolling(120,min_periods=100).std(),br=(C>h)&(m.V>=3*vm)&el,br1=(C>h)&(C.shift(1)<=h.shift(1))&el,s100=C>C.rolling(100,min_periods=90).mean(),hi=C/C.rolling(250,min_periods=200).max(),rv=m.V/vm,mup=pd.DataFrame(np.repeat((m.MI>m.MI.rolling(200).mean()).values[:,None],C.shape[1],1),index=C.index,columns=C.columns))
    return d
def zl(R,seas):
    P=[pol2(r,seas) for r in R]; idx=pd.DatetimeIndex(sorted(set().union(*[p['u'].index for p in P]))); idx=idx[(idx>='2013-06-01')&(idx.weekday<5)]
    A={k:pd.concat([p[k].reindex(idx).astype('float64') for p in P],axis=1) for k in P[0]}; 
    for k in A: A[k]=A[k].ffill(limit=4).values if k not in('br','br1') else np.nan_to_num(A[k].values)
    A['idx']=idx; A['kr']=np.concatenate([[r]*p['u'].shape[1] for r,p in zip(R,P)]); return A
def rank(A,score,n=20,koszt=.005,krok=1,start='2015-01-01',ryn=False,maxkr=None,kraj_z=False):
    idx=A['idx']; u=A['u']; R=np.vstack([np.zeros((1,u.shape[1])),u[1:]/u[:-1]-1]); R=np.nan_to_num(R).clip(-.5,.5); t0=idx.searchsorted(pd.Timestamp(start)); w=np.zeros(u.shape[1]); e=1; eq=[]; nx=None; obr=0; mc=idx.to_period('M')
    for t in range(t0,len(idx)):
        g=(w*R[t]).sum(); e*=1+g; w=w*(1+R[t])/(1+g)
        if nx is not None: z=np.abs(nx-w).sum(); obr+=z/2; e*=1-z*koszt/2; w=nx; nx=None
        eq.append(e)
        if t+1<len(idx) and mc[t+1]!=mc[t] and idx[t].month%krok==0:
            s=score(t).copy(); s[A['el'][t]!=1]=np.nan
            if ryn: s[A['mup'][t]!=1]=np.nan
            if kraj_z:
                for k in np.unique(A['kr']): q=A['kr']==k; v=s[q]; s[q]=(v-np.nanmean(v))/np.nanstd(v) if np.isfinite(v).sum()>9 else np.nan
            o=np.argsort(-np.nan_to_num(s,nan=-1e9)); o=[j for j in o[:n*6] if np.isfinite(s[j])]; pick=[]; c={}
            for j in o:
                if maxkr and c.get(A['kr'][j],0)>=maxkr: continue
                pick.append(j); c[A['kr'][j]]=c.get(A['kr'][j],0)+1
                if len(pick)==n: break
            nx=np.zeros(len(w)); nx[pick]=1/n
    return pd.Series(eq,index=idx[t0:]),obr/12
def ben(A,start='2015-01-01'):
    u=A['u']; R=np.vstack([np.zeros((1,u.shape[1])),u[1:]/u[:-1]-1]).clip(-.5,.5); e=np.vstack([np.zeros((1,u.shape[1])),A['el'][:-1]])==1; r=pd.Series(np.nanmean(np.where(e,R,np.nan),axis=1),index=A['idx']).fillna(0); return (1+r[start:]).cumprod()
def brk(A,sig,K=20,koszt=.005,start='2015-01-01',ryn=False,maxkr=None):
    idx=A['idx']; u=A['u']; cf=pd.DataFrame(u).ffill().values; t0=idx.searchsorted(pd.Timestamp(start)); cash=1.; P={}; eq=[]; tr=[]; Z=[]; X=[]
    for t in range(t0,len(idx)):
        E=eq[-1] if eq else 1.
        for j in X:
            q=P.pop(j); cash+=q[1]*cf[t,j]/q[0]*(1-koszt/2); tr.append(cf[t,j]/q[0]-1-koszt)
        for j in Z:
            if len(P)>=K or not np.isfinite(u[t,j]): continue
            k=min(E/K,cash); 
            if k<=1e-9: break
            cash-=k; P[j]=[u[t,j],k*(1-koszt/2)]      # wejście/wyjście po zamknięciu następnej sesji
        v=sum(q[1]*cf[t,j]/q[0] for j,q in P.items()); eq.append(cash+v); X=[j for j in P if A['s100'][t,j]!=1]
        S=(sig[t]==1)&(A['el'][t]==1)
        if ryn: S&=A['mup'][t]==1
        J=[j for j in np.flatnonzero(S) if j not in P]; J.sort(key=lambda j:-np.nan_to_num(A['rv'][t,j])); Z=J[:K-len(P)+len(X)]
    return pd.Series(eq,index=idx[t0:]),np.array(tr)
def pr(n,s,x=''):
    y=s.groupby(s.index.year).last(); y=(y/y.shift(1).fillna(s.iloc[0])-1)*100; a,b=st(s[:'2020']),st(s['2021':]); d=s.pct_change(); print(f"{n:<46s} 15–20 {a[0]:5.1f}%/{a[1]:4.0f} | 21–26 {b[0]:5.1f}%/{b[1]:4.0f} | Sharpe {d.mean()/d.std()*250**.5:.2f} lata+ {(y>0).sum()}/{len(y)} {x}",flush=True)
if __name__=='__main__':
    for nm,R in (('EUROPA XTB',[r for r in XT if r!='cz']),('EUROPA + PL',[r for r in XT if r!='cz']+['pl']),('ROZWIJAJĄCE SIĘ',EMK)):
        for seas in (True,False):
            A=zl(R,seas); print('\n####',nm,'dojrzałe' if seas else 'wszystkie',int(np.nansum(A['el'][-300])),'spółek (w USD, koszt 0,5%)'); B=ben(A); pr('średnia spółka',B)
            sh=lambda t:A['m12'][t]/A['vol'][t]
            for n,k in (('momentum 12m top20',dict(score=lambda t:A['m12'][t])),('mom/zmienność top20',dict(score=sh)),('mom/zm top20, max 4 na kraj',dict(score=sh,maxkr=4)),('mom/zm top20, kraj w trendzie',dict(score=sh,ryn=True)),('mom/zm top40 kwartalnie',dict(score=sh,n=40,krok=3)),('blisko szczytu 52t top20',dict(score=lambda t:A['hi'][t]-A['vol'][t]*.5)),('mała zmienność top20',dict(score=lambda t:-A['vol'][t]))):
                s,o=rank(A,**k); pr(n,s,f'obrót/rok {o:.1f}×')
            s,t=brk(A,A['br']); pr('wybicie 52t+3× do SMA100, 20 miejsc',s,f'{len(t)/12:.0f}/rok śr {t.mean()*100:+.1f}% wygr {(t>0).mean()*100:.0f}%'); s,t=brk(A,A['br'],ryn=True); pr('  jw., kraj w trendzie',s,f'{len(t)/12:.0f}/rok śr {t.mean()*100:+.1f}%')
            if seas and nm!='EUROPA + PL': pd.to_pickle(A,f'T_{nm[:4]}.pkl')
