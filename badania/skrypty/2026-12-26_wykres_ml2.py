from mlb import *
from f import trades,op
S,co,Y,ya=walk(20); RK=S.rank(axis=1,pct=True); RK.to_pickle('rk20.pkl')
c=pd.DataFrame(co,columns=names); z=pd.DataFrame({'wsp':c.mean()*100,'stab':(np.sign(c)==np.sign(c.mean())).mean()}); print(z.reindex(z.wsp.abs().sort_values(ascending=False).index).head(22).round(2).T.to_string())
d=np.arange(T)%20==0
def dec(mask,nm):
    r=RK.where(mask).rank(axis=1,pct=True).values if mask is not None else RK.values; o=[]
    for a in range(10):
        o.append(np.nanmean([np.nanmean(Y[t][(r[t]>a/10)&(r[t]<=(a+1)/10)]) for t in np.flatnonzero(d&(yr>=2017)) if ((r[t]>a/10)&(r[t]<=(a+1)/10)).sum()>1])*100)
    print(nm,'decyle, 20 sesji nad rynek %:',np.round(o,2))
dec(None,'366 spółek'); sk=[c[:-3] for c in pd.read_pickle('d.pkl')['Close'].columns]; dec(pd.DataFrame(np.repeat(np.isin(C.columns,sk)[None,:],T,0),index=u.idx,columns=C.columns),'lista skanera'); dec((C*V).rolling(20).median()>2e6,'obrót >2 mln')
# sygnały
def Fil(x,typ):
    hi=x.m>=.5; nd=~x.dol.astype(bool)
    return {'panika':hi&nd,'wystrzal':x.nad.astype(bool)&nd,'rsi2':hi,'chop':hi&False}.get(typ,hi|True)
vr=(V/V.rolling(20).median().shift(1)).values; cols=list(C.columns); allx=[]
for typ in ('panika','wystrzal','cofniecie','5spadkow','rsi2','wybicie'):
    x=trades(u,typ,lim3=typ in('cofniecie','5spadkow','rsi2')); x=x[Fil(x,typ)&(x.d>='2017')]; ti=u.idx.get_indexer(x.d)
    x['rk']=RK.values[ti,x.j]; x['vr']=vr[ti,x.j]; x['typ']=typ; allx.append(x)
X_=pd.concat(allx); X_.to_pickle('sig.pkl')
def q(z): y=z.groupby(z.d.dt.year).r.mean(); return f"n={len(z):<4} win {(z.r>0).mean()*100:3.0f}% śr {z.r.mean()*100:+.2f}% <-10%:{(z.r<-.1).mean()*100:4.1f}% najg {z.r.min()*100:+.0f}% | 17–21 {z[z.d<'2022'].r.mean()*100:+.2f} | 22–26 {z[z.d>='2022'].r.mean()*100:+.2f}"
P=X_[X_.typ!='wybicie']; B=X_[X_.typ=='wybicie']
for nm,Z in (('PLAN',P),('WYBICIA',B)):
    print('##',nm); print('wszystkie        ',q(Z))
    for a,b in ((0,.2),(.2,.5),(.5,.8),(.8,1.01)): print(f'ocena wykresu {a:.1f}-{b:.1f}',q(Z[(Z.rk>=a)&(Z.rk<b)]))
    for a,b in ((0,.7),(.7,1.5),(1.5,3),(3,99)): print(f'wolumen {a}-{b}x      ',q(Z[(Z.vr>=a)&(Z.vr<b)]))
for typ,g in P.groupby('typ'): print(typ,'| wykres dolne 30%:',q(g[g.rk<.3])); print(typ,'| reszta:          ',q(g[g.rk>=.3]))
