from sp2 import *
import sl
Z=pd.read_pickle('sp2.pkl')
for r in Z:
    s,tr=Z[r]['D 52t+3×, do SMA100']; b=sorted(tr,key=lambda x:-x[1])[:2]; print(NAZ[r],[(str(x[0])[:10],round(x[1]*100),x[2]) for x in b],end=' ; ')
print()
def test(r):
    d=prep(r); k=KO.get(r,.006); T,N=d['c'].shape; out={}
    # czyszczenie: spółki z jednodniowym ruchem >+100% lub < -70% wyrzucamy całkiem
    R=d['cf'][1:]/d['cf'][:-1]-1; zle=(np.nanmax(np.where(np.isfinite(R),R,0),axis=0)>1)|(np.nanmin(np.where(np.isfinite(R),R,0),axis=0)<-.7); el0=d['el'].copy(); d['el']=el0&~zle
    b=pd.Series(np.nan_to_num(np.nanmean(np.where(np.vstack([np.zeros((1,N),bool),d['el'][:-1]]),np.vstack([np.zeros((1,N)),R]).clip(-.3,.3),np.nan),axis=1)),index=d['idx']); b=(1+b).cumprod(); out['rynek']=b[b.index>='2014'],[]
    sg=d['sig']['szczyt 52 tyg., obrót 3×']; w=('sma','s100')
    out['D czyste']=sim(d,sg,wy=w,koszt=k); out['B 60 sesji']=sim(d,sg,wy=('h',60),koszt=k); out['D koszt 1,2%']=sim(d,sg,wy=w,koszt=.012); out['D 20 miejsc']=sim(d,sg,K=20,wy=w,koszt=k)
    J=mom(d,koszt=k); out['momentum top10']=J; out['momentum top20']=mom(d,n=20,koszt=k)
    ob=np.nan_to_num(d['el']).astype(bool); y=d['idx'].year; st20=ob[(y==2020)|(y==2019)].mean(axis=0)>.8 if ((y==2020)|(y==2019)).any() else np.zeros(N,bool)
    e=d['el']; d['el']=e&st20[None,:]; x=sim(d,sg,wy=w,koszt=k,start='2021-01-01'); b2=pd.Series(np.nan_to_num(np.nanmean(np.where(np.vstack([np.zeros((1,N),bool),d['el'][:-1]]),np.vstack([np.zeros((1,N)),R]).clip(-.3,.3),np.nan),axis=1)),index=d['idx']); b2=(1+b2).cumprod(); out['D tylko stare spółki (od 21)']=x; out['rynek starych (od 21)']=b2[b2.index>='2021'],[]
    d['el']=e
    rng=np.random.default_rng(3); L=[]
    for z in range(4):   # losowe spółki nad SMA100, tego samego dnia co prawdziwe sygnały, te same wyjścia
        rs=np.zeros_like(sg)
        for t in np.flatnonzero((sg&e).any(axis=1)):
            c=np.flatnonzero(e[t]&(d['c'][t]>d['s100'][t])); n=int((sg[t]&e[t]).sum())
            if len(c): rs[t,rng.choice(c,min(n,len(c)),replace=False)]=True
        L.append(sim(d,rs,wy=w,koszt=k)[0])
    out['losowe w trendzie']=pd.concat(L,axis=1).mean(axis=1),[]
    return r,out
Q=Parallel(n_jobs=2)(delayed(test)(r) for r in Z); Q=dict(Q); pd.to_pickle(Q,'sp3.pkl')
nm=list(next(iter(Q.values()))); T1=pd.DataFrame({NAZ[r]:{n:st(o[n][0],None,'2020')[0] if o[n][0].index[0].year<2020 else np.nan for n in nm} for r,o in Q.items()}).T; T2=pd.DataFrame({NAZ[r]:{n:st(o[n][0],'2021')[0] for n in nm} for r,o in Q.items()}).T; T3=pd.DataFrame({NAZ[r]:{n:st(o[n][0],'2021')[1] for n in nm} for r,o in Q.items()}).T
print('\n## 14–20'); print(T1.round(0).to_string(header=[x[:13] for x in nm])); print(T1.mean().round(1).to_dict(),'\nMED',T1.median().round(1).to_dict()); print('\n## 21–26'); print(T2.round(0).to_string(header=[x[:13] for x in nm])); print(T2.mean().round(1).to_dict(),'\nMED',T2.median().round(1).to_dict()); print('DD med',T3.median().round(0).to_dict())
for n in nm: print(n,'> rynek: 14–20',int((T1[n]>T1['rynek']).sum()),' 21–26',int((T2[n]>T2['rynek']).sum()),'/',len(T2))
print('stare: D>rynek starych',int((T2['D tylko stare spółki (od 21)']>T2['rynek starych (od 21)']).sum()),' D>losowe',int((T1['D czyste']>T1['losowe w trendzie']).sum()),int((T2['D czyste']>T2['losowe w trendzie']).sum()))
