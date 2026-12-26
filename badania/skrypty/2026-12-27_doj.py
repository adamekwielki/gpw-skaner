import glob; from sl import *
from joblib import Parallel,delayed
HZ=(3,5,10,20,60)
def rynek(r):
    try: m=wcz(r)
    except Exception as e: return []
    ela=m.el.copy(); wiek=ela.astype(float).rolling(250,min_periods=200).mean().shift(250)>=.8; S=sygnaly(m); out=[]; O,C,L=m.O,m.C,m.L; C5=C.ffill(limit=5); yr=m.idx.year
    en0=O.shift(-1).where(O.shift(-1).notna(),C.shift(-1)); lim=C*.97; hit=L.shift(-1)<=lim; enL=np.minimum(O.shift(-1),lim).where(hit)
    for nm,el in (('wszystkie',ela),('dojrzałe',ela&wiek)):
        if el.sum(axis=1)[yr>=2016].median()<12: continue
        F={}
        for h in HZ:
            f=(C5.shift(-h)/en0-1).clip(-.6,.8).where(m.V.shift(-1)>0); b=f.where(el).mean(axis=1); F[h]=(f,b,(C5.shift(-h)/enL-1).clip(-.6,.8))
        for k,s0 in S.items():
            s=s0&el
            for lm in ((0,1) if k in('📉 mocne cofnięcie','📉 RSI2<5 w trendzie','RSI2<5, top momentum','5 spadków > SMA100','🔥 panika','panika, top momentum') else (0,)):
                for h in HZ:
                    f,b,fl=F[h]; q=(fl if lm else f).where(s); x=q.sub(b,axis=0)
                    for ok,a in (('tr',(yr>=2015)&(yr<=2020)),('te',yr>=2021)):
                        z=x[a]; n=int(z.notna().sum().sum())
                        if n<40: continue
                        g=np.arange(len(z))//max(h,5); w=z.sum(axis=1).groupby(g).sum(); c=z.notna().sum(axis=1).groupby(g).sum(); mu=w.sum()/c.sum(); se=np.sqrt(((w-mu*c)**2).sum())/c.sum(); v=q[a].values; v=v[np.isfinite(v)]
                        out.append((r,nm,k+(' LIMIT −3%' if lm else ''),h,ok,n,mu*100,mu/se,v.mean()*100,(v>.004).mean()*100,z.median(axis=1).median()*100))
    return out
if __name__=='__main__':
    R=[os.path.basename(x)[:-4] for x in glob.glob('sw/*.pkl')]; R=[x for x in R if x not in('fx','ee','lv','lt')]
    D=pd.DataFrame([x for z in Parallel(n_jobs=2)(delayed(rynek)(r) for r in R) for x in z],columns='r un tak h ok n x t raw win med'.split()); D.to_pickle('doj.pkl')
