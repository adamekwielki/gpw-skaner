import warnings; warnings.filterwarnings('ignore')
from sim import *
def F2(a,t,j,typ):
    hi=a['m'][t,j]>=.5
    if typ in('chop','wybicie'): return False
    if typ=='panika': return hi and not a['dol'][t,j]
    if typ=='wystrzal': return bool(a['nad'][t,j]) and not a['dol'][t,j]
    return hi if typ=='rsi2' else True
u=U('d.pkl'); S,tr,_=u.run(K=5,lim3=True,filtr=F2); mw=tr.w.mean(); print('śr. waga zlecenia',round(mw,2))
print('--- IBKR Tiered: 0,05% min 5 zł + giełda 0,07% na stronę; + 0,1% poślizg na całość')
for kap in (5000,10000,20000,50000,100000):
    z=kap*.2*mw; c=2*(max(5/z,.0005)+.0007)+.001; S1,t1,i1=u.run(K=5,lim3=True,filtr=F2,cost=c); r,_=stat(S1,'',pr=False); print(f'kapitał {kap}: śr. zlecenie {z:.0f} zł, koszt transakcji {c*100:.2f}%, rocznie {r["cagr"]:.1f}% (od 22: {r["te"]:.1f}%), obsun. {r["dd"]:.0f}%')
import ix
def mieszanka(D,ks):
    out=[]
    for k in ks: out.append(pd.concat({t:ix.ret(D[t],ix.sygn(D[t])[k],t) for t in D},axis=1).fillna(0).mean(axis=1))
    return pd.concat(out,axis=1).mean(axis=1)
A=mieszanka({t:ix.IX[t] for t in ix.IDX},['RSI2<10 nad SMA200','3 spadki nad SMA200','IBS<0,2 nad SMA200']); B=mieszanka(ix.ST,['RSI2<10 nad SMA200','IBS<0,2 nad SMA200']); 
rng=np.random.default_rng(1)
def ftmo(r,vol,n=4000,H=750,bl=10,opis=''):
    r=r[r.index>='2016-01-01'].dropna().values; r=r/r.std()*vol; T=len(r); W=H+252
    ix0=rng.integers(0,T-bl,(n,W//bl+1)); P=(ix0[:,:,None]+np.arange(bl)).reshape(n,-1)[:,:W]; X=r[P]; zal=0; czas=[]; wypl=[]; pad=0
    for x in X:
        d=0; ok=True
        for cel in (.10,.05):
            e=0.
            while d<H:
                y=x[d]; d+=1; e+=y
                if y*1.3<=-.05 or e<=-.10: ok=False;break      # 1,3 = zapas na ruch w ciagu dnia
                if e>=cel: break
            else: ok=False
            if not ok: break
        if not ok: pad+=(d<H); continue
        zal+=1; czas.append(d); e=0.; w=0.
        for m in range(252):
            y=x[d+m] if d+m<W else 0; e+=y
            if y*1.3<=-.05 or e<=-.10: break
            if (m+1)%21==0 and e>0: w+=e*.8; e=0.
        wypl.append(w)
    return zal/n,pad/n,np.median(czas) if czas else np.nan,np.mean(wypl) if wypl else 0
for nm,r in (('INDEKSY odbicia',A),('AKCJE USA/EU odbicia (zawyżone)',B),('GPW plan – hipotetycznie, FTMO nie ma GPW',S.pct_change().fillna(0)),('ZERO przewagi',pd.Series(rng.standard_t(4,3000),index=pd.date_range('2016-01-01',periods=3000)))):
    q=r[r.index>='2016']; print(nm,'Sharpe',round(q.mean()/q.std()*252**.5,2))
    for v in (.004,.007,.01,.015): z=ftmo(r,v); print(f'   zmienność dzienna {v*100:.1f}%: zalicza {z[0]*100:.0f}%, oblewa {z[1]*100:.0f}%, reszta bez wyniku w 3 lata; mediana {z[2]:.0f} sesji; wypłaty w 1. roku śr. {z[3]*100:.1f}% konta')
