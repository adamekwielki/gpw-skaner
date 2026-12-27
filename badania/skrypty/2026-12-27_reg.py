import sys,gc; from sl import *
from joblib import Parallel,delayed
from swp import sim as bsim, st
import pool
REG={'Ameryka Płd. (BR,CL,AR)':['br','cl','ar'],'Latynoskie w USA':['lat'],'Południe Europy':['es','it','pt','gr'],'Skandynawia':['se','no','dk','fi'],'Europa Zach.':['de','fr','nl','be','at','ch'],'W.Brytania':['gb'],'Europa Śr.-Wsch. bez PL':['ro','hu','cz','ba','at'],'Turcja':['tr'],'RPA':['za'],'Zatoka':['sa','kw','qa'],'Azja Płd.-Wsch.':['id','th','my'],
 'Brazylia':['br'],'Chile':['cl'],'Argentyna':['ar'],'Meksyk':['mx'],'Niemcy':['de'],'Francja':['fr'],'Hiszpania':['es'],'Włochy':['it'],'Grecja':['gr'],'Szwecja':['se'],'Norwegia':['no'],'Dania':['dk'],'Finlandia':['fi'],'Szwajcaria':['ch'],'Holandia':['nl'],'Belgia':['be'],'Austria':['at']}
def dane(R):
    P=[]
    for r in R:
        m=wcz(r,1e5); C=m.C; ret=C.pct_change(fill_method=None); zle=(ret.max()>1.2)|(ret.min()<-.75); e=m.el&~zle&(m.el.astype(float).rolling(250,min_periods=200).mean().shift(250)>=.8); d=lambda x:x.div(m.fx,axis=0)
        r2=rsi(C,2); s200=C.rolling(200,min_periods=180).mean(); r5=(C/C.shift(5)-1)*100; vm=m.V.rolling(20,min_periods=15).median().shift(1); sm=lambda n:(C>C.rolling(n,min_periods=int(n*.9)).mean()).where(C.notna()); mr2=rsi(m.MI.to_frame('m'),2)['m'].values
        P.append((dict(u=d(C),o=d(m.O),h=d(m.H),l=d(m.L),c=d(C),e1=e,h250=C/C.shift(1).rolling(250,min_periods=200).max()-1,rv=m.V/vm,ret=ret,s50=sm(50),s100=sm(100),r2=r2,r5=r5,cof=(r2<10)&(C>s200)&(r5<=-8)&e,rs=(r2<5)&(C>s200)&e,pan=(r5<=-10)&e&pd.DataFrame(np.repeat((mr2<10)[:,None],C.shape[1],1),index=C.index,columns=C.columns),
          m12=(C.shift(21)/C.shift(250)-1).where(e),m6=(C.shift(10)/C.shift(130)-1).where(e),m1=(C/C.shift(21)-1).where(e),m36=(C.shift(21)/C.shift(750)-1).where(e),vol=ret.rolling(120,min_periods=100).std()),m))
    idx=pd.DatetimeIndex(sorted(set().union(*[p[0]['u'].index for p in P]))); idx=idx[(idx>='2014-06-01')&(idx.weekday<5)]; A={}
    for k in P[0][0]:
        L=[]
        for p,_ in P: x=p[k].reindex(idx).astype('float64'); L.append((x.ffill(limit=4) if k in('u','s50','s100','e1','m12','m6','m1','m36','vol') else x).values)
        A[k]=np.hstack(L)
    A['idx']=idx; A['cf']=pd.DataFrame(A['u']).ffill().values; A['mo']=A['m6']; A['atr']=A['vol']; return A
def ben(A):
    u=A['cf']; R=np.vstack([np.zeros((1,u.shape[1])),u[1:]/u[:-1]-1]).clip(-.4,.4); q=np.vstack([np.zeros((1,u.shape[1]),bool),A['e1'][:-1]==1]); return (1+pd.Series(np.nanmean(np.where(q,R,np.nan),axis=1),index=A['idx'])['2015':].fillna(0)).cumprod()
def rank(A,s,n,koszt,ryn=None,start='2015-01-01'):
    idx=A['idx']; u=A['cf']; R=np.nan_to_num(np.vstack([np.zeros((1,u.shape[1])),u[1:]/u[:-1]-1])).clip(-.5,.5); t0=idx.searchsorted(pd.Timestamp(start)); w=np.zeros(u.shape[1]); e=1.; eq=[]; nx=None; mc=idx.to_period('M')
    for t in range(t0,len(idx)):
        g=(w*R[t]).sum(); e*=1+g; w=w*(1+R[t])/(1+g)
        if nx is not None: e*=1-np.abs(nx-w).sum()*koszt/2; w=nx; nx=None
        eq.append(e)
        if t+1<len(idx) and mc[t+1]!=mc[t]:
            v=np.where(A['e1'][t]==1,s[t],np.nan); o=[j for j in np.argsort(-np.nan_to_num(v,nan=-1e9))[:n] if np.isfinite(v[j])]; nx=np.zeros(len(w)); 
            if ryn is None or ryn[t]: nx[o]=1/n
    return pd.Series(eq,index=idx[t0:])
def reg(nm):
    try: A=dane(REG[nm])
    except Exception as x: return nm,None,str(x)
    n=(A['e1']==1).sum(axis=1); 
    if np.median(n[A['idx']>='2015'])<12: return nm,None,'za mało płynnych: '+str(int(np.median(n[A['idx']>='2015'])))
    K=10 if np.median(n)>=40 else 5; ko=.005; B=ben(A); full=B.reindex(A['idx']).ffill().fillna(1); mt=(full>full.rolling(200,min_periods=100).mean()).values; O={}
    br=(A['h250']>0)&(A['e1']==1)
    O['wybicie 3×, SMA100']=bsim(A,br&(A['rv']>=3),K=K,koszt=ko)[0]; O['wybicie 3×, SMA50']=bsim(A,br&(A['rv']>=3),K=K,wyj='s50',koszt=ko)[0]; O['wybicie 3×, 60 sesji']=bsim(A,br&(A['rv']>=3),K=K,h=60,koszt=ko)[0]; O['wybicie bez obrotu, SMA100']=bsim(A,br,K=K,koszt=ko)[0]
    O['momentum 12m']=rank(A,A['m12'],K,ko); O['momentum 12m, rynek↑']=rank(A,A['m12'],K,ko,mt); O['momentum 6m']=rank(A,A['m6'],K,ko); O['mom/zmienność']=rank(A,A['m12']/A['vol'],K,ko); O['mała zmienność']=rank(A,-A['vol'],K,ko); O['najsłabsze 1m']=rank(A,-A['m1'],K,ko); O['najsłabsze 3 lata']=rank(A,-A['m36'],K,ko); O['cały rynek gdy trend↑']=(1+B.pct_change().fillna(0)*pd.Series(mt,index=A['idx']).shift(1).reindex(B.index).fillna(False).astype(float)).cumprod()
    for k,s,l,h in(('cofnięcie −3%','cof',.03,5),('cofnięcie −5%','cof',.05,5),('RSI2 −3%','rs',.03,5),('panika −5%','pan',.05,5)):
        A['sg']=np.nan_to_num(A[s])==1; O[k]=pool.sim(A,K=K,lim=l,h=h,koszt=ko,mno=3,start='2015-01-01')[0]
    return nm,dict(B=B,O=O,n=int(np.median(n[-500:])),K=K),'ok'
if __name__=='__main__':
    Z=Parallel(n_jobs=2)(delayed(reg)(r) for r in REG); print([(z[0],z[2]) for z in Z if z[1] is None]); Z={z[0]:z[1] for z in Z if z[1]}; pd.to_pickle(Z,'reg.pkl')
    sh=lambda s:s.pct_change().mean()/s.pct_change().std()*16.1; F=lambda s:'%.0f/%.0f'%st(s)
    for nm,z in Z.items():
        B=z['B']; T=[(sh(s[:'2020']),sh(s['2021':]),k,s) for k,s in z['O'].items()]; T.sort(key=lambda x:-x[0]); print(f"\n{nm} (n={z['n']}, K={z['K']}) rynek {F(B[:'2020'])} Sh{sh(B[:'2020']):.2f} | {F(B['2021':])} Sh{sh(B['2021':]):.2f}")
        for a,b,k,s in T[:4]: print(f"   {k:<28s} {F(s[:'2020'])} Sh{a:.2f} | {F(s['2021':])} Sh{b:.2f}{'  <<<' if b>sh(B['2021':]) and st(s['2021':])[0]>st(B['2021':])[0] else ''}")
        c=sorted(T,key=lambda x:-min(x[0]-sh(B[:'2020']),x[1]-sh(B['2021':])))[0]; print('   najrówniejsza:',c[2],F(c[3][:'2020']),'|',F(c[3]['2021':]))
    ks=list(next(iter(Z.values()))['O']); print('\nTAKTYKA: w ilu miejscach bije rynek zwrotem (15–20, 21–26, oba) i śr. przewaga pp')
    for k in ks: a=np.array([st(z['O'][k][:'2020'])[0]-st(z['B'][:'2020'])[0] for z in Z.values()]); b=np.array([st(z['O'][k]['2021':])[0]-st(z['B']['2021':])[0] for z in Z.values()]); print(f'{k:<28s} {(a>0).sum()} {(b>0).sum()} {((a>0)&(b>0)).sum()} / {len(a)}   {np.median(a):+.1f} {np.median(b):+.1f}')
