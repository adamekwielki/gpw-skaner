import sys,glob; from sl import *
from joblib import Parallel,delayed
HZ=(1,5,10,20)
def rynek(r):
    try: m=wcz(r)
    except Exception as e: return r,str(e),None,None
    O,C,el=m.O,m.C,m.el; i=(m.idx>='2013-06-01')&(m.n.values>=8); out=[]
    if i.sum()<500: return r,'za mało',None,None
    en=O.shift(-1).where(O.shift(-1).notna(),C.shift(-1)); F={}
    for h in HZ:
        cl=C.ffill(limit=5).shift(-h); f=(cl/en-1).clip(-.5,.5).where(m.V.shift(-1)>0); b=f.where(el).mean(axis=1); F[h]=(f,f.sub(b,axis=0),b)
    S=sygnaly(m); yr=m.idx.year
    for k,s in S.items():
        s=s[i]
        for h in HZ:
            f,x,b=F[h]; xx=x[i].where(s); ff=f[i].where(s)
            for nm,a in (('tr',yr[i]<=2020),('te',yr[i]>=2021)):
                q=xx[a]; n=int(q.notna().sum().sum()); 
                if n<30: continue
                dn=q.mean(axis=1).dropna(); w=q.sum(axis=1).groupby(np.arange(len(q))//max(h,5)).sum(); c=q.notna().sum(axis=1).groupby(np.arange(len(q))//max(h,5)).sum(); mu=w.sum()/c.sum(); se=np.sqrt(((w-mu*c)**2).sum())/c.sum()
                raw=ff[a].stack(); yy=q.stack().groupby(level=0).mean(); 
                out.append((r,k,h,nm,n,mu*100,mu/se if se>0 else 0,raw.mean()*100,(raw>0).mean()*100,raw.median()*100))
    ov=(O/C.shift(1)-1).clip(-.2,.2).where(el.shift(1).fillna(False).astype(bool)); it=(C/O-1).clip(-.2,.2).where(el.shift(1).fillna(False).astype(bool)); MI=m.mr[i]; ac=[MI[a].autocorr(1) for a in(yr[i]<=2020,yr[i]>=2021)]
    y=(1+MI).groupby(MI.index.year).prod()
    info=dict(r=r,n=int(m.n[-250:].median()),od=str(m.idx[i][0])[:7],cagr=((1+MI).prod()**(250/len(MI))-1)*100,cagr_te=((1+MI[MI.index>='2021']).prod()**(250/max(1,(MI.index>='2021').sum()))-1)*100,ac_tr=ac[0],ac_te=ac[1],noc=ov[i].mean(axis=1).mean()*1e4,dzien=it[i].mean(axis=1).mean()*1e4,ob=float(m.ob.where(el).iloc[-250:].median().median()/1e3))
    return r,'ok',out,info
if __name__=='__main__':
    R=[os.path.basename(x)[:-4] for x in glob.glob('sw/*.pkl')]; R=[x for x in R if x not in('fx','ee','lv','lt')]+['ba']
    Z=Parallel(n_jobs=2)(delayed(rynek)(r) for r in R); print([(z[0],z[1]) for z in Z if z[1]!='ok'])
    D=pd.DataFrame([x for z in Z if z[2] for x in z[2]],columns='r tak h ok n x t raw win med'.split()); I=pd.DataFrame([z[3] for z in Z if z[3]]).set_index('r'); D.to_pickle('swiat_D.pkl'); I.to_pickle('swiat_I.pkl'); I['kraj']=[NAZ[x] for x in I.index]; print(I.round(2).to_string())
