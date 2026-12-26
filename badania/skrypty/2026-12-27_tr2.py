from tr import *
import sl
# czysty kurs walut: mediana krocząca zabija pojedyncze błędne notowania
fx=pd.read_pickle('sw/fx.pkl').ffill(); med=fx.rolling(7,center=True,min_periods=1).median(); fx=fx.where((fx/med-1).abs()<.08,med); fx.to_pickle('sw/fx.pkl')
A=zl(EMK,True); pd.to_pickle(A,'T_ROZW.pkl'); B=ben(A); pr('EM dojrzałe: średnia',B)
def brk2(A,sig,K=20,koszt=.005,cap=None,maxkr=None,start='2015-01-01',bez=(),wyj='s100',op=1,h=None):
    idx=A['idx']; u=A['u']; cf=pd.DataFrame(u).ffill().values; t0=idx.searchsorted(pd.Timestamp(start)); cash=1.; P={}; eq=[]; tr=[]; Z=[]; X=[]
    for t in range(t0,len(idx)):
        E=eq[-1] if eq else 1.
        for j in X: q=P.pop(j); g=min(cf[t,j]/q[0],1+cap if cap else 9e9); cash+=q[1]*g*(1-koszt/2); tr.append((idx[q[2]],A['kr'][j],g-1-koszt,t-q[2]))
        c={}; 
        for j in P: c[A['kr'][j]]=c.get(A['kr'][j],0)+1
        for j in Z:
            if len(P)>=K or not np.isfinite(u[t,j]) or (maxkr and c.get(A['kr'][j],0)>=maxkr): continue
            k=min(E/K,cash)
            if k<=1e-9: break
            cash-=k; P[j]=[u[t,j],k*(1-koszt/2),t]; c[A['kr'][j]]=c.get(A['kr'][j],0)+1
        eq.append(cash+sum(q[1]*min(cf[t,j]/q[0],1+cap if cap else 9e9) for j,q in P.items())); X=[j for j in P if (A['s100'][t,j]!=1 if h is None else t-P[j][2]>=h)]
        J=[j for j in np.flatnonzero((sig[t]==1)&(A['el'][t]==1)) if j not in P and A['kr'][j] not in bez]; J.sort(key=lambda j:-np.nan_to_num(A['rv'][t,j])); Z=J[:(K-len(P)+len(X))*(3 if maxkr else 1)]
    return pd.Series(eq,index=idx[t0:]),pd.DataFrame(tr,columns=['d','kr','r','h'])
for n,k in (('wybicie EM',{}),('max 3 na kraj',dict(maxkr=3)),('zysk obcięty do +100%',dict(cap=1.)),('zysk obcięty +60%',dict(cap=.6)),('koszt 1,5%',dict(koszt=.015)),('bez Turcji, Indii, Tajwanu',dict(bez=('tr','in','tw'))),('trzymaj 60 sesji',dict(h=60)),('tylko dostępne u IBKR? mx br my tw za kr',dict(bez=('ro','gr','tr','id','th','sa','cl','in')))):
    s,t=brk2(A,A['br'],**k); a=t[t.d<'2021'].r; b=t[t.d>='2021'].r; pr(n,s,f'śr {a.mean()*100:+.1f}/{b.mean()*100:+.1f}% wygr {(t.r>0).mean()*100:.0f}% dni {t.h.mean():.0f}')
    if n=='wybicie EM': g=t.assign(o=np.where(t.d<'2021','15-20','21-26')).groupby(['kr','o']).r.agg(['count','mean']).unstack(); print((g*[1,1,100,100]).round(1).rename(index=NAZ).T.to_string())
A=pd.read_pickle('T_EURO.pkl')
for n,k in (('wybicie EU',{}),('max 3 na kraj',dict(maxkr=3)),('zysk obcięty +60%',dict(cap=.6)),('koszt 1,2%',dict(koszt=.012))):
    s,t=brk2(A,A['br'],**k); pr(n,s,f'śr {t.r.mean()*100:+.1f}%')
    if n=='wybicie EU': g=t.assign(o=np.where(t.d<'2021','15-20','21-26')).groupby(['kr','o']).r.agg(['count','mean']).unstack(); print((g*[1,1,100,100]).round(1).rename(index=NAZ).T.to_string())
