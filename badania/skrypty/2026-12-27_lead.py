import glob; from sl import *
from joblib import Parallel,delayed
sp=pd.read_pickle('ind.pkl')['Close']['^GSPC'].dropna().pct_change()
def f(r):
    try: m=wcz(r)
    except Exception: return []
    O,C,V=m.O,m.C,m.V; wiek=m.el.astype(float).rolling(250,min_periods=200).mean().shift(250)>=.8; el=(m.el&wiek).shift(1).fillna(False).astype(bool); ix=m.idx
    s=sp.reindex(ix.union(sp.index)).shift(1).reindex(ix)   # ostatnia sesja USA przed dzisiejszym otwarciem
    gap=(O/C.shift(1)-1).clip(-.2,.2).where(el); oc=(C/O-1).clip(-.2,.2).where(el&(V>0)); o3=(C.shift(-2)/O-1).clip(-.3,.3).where(el&(V>0)); on=(O.shift(-1)/C-1).clip(-.2,.2).where(el&(V>0)); rk=m.ob.shift(1).where(el).rank(axis=1,pct=True); out=[]
    beta=m.ret.rolling(120,min_periods=90).cov(m.mr).div(m.mr.rolling(120).var(),axis=0).shift(1).where(el).rank(axis=1,pct=True)
    if el.sum(axis=1)[ix>='2016'].median()<10: return []
    ruch=m.ret.shift(0); 
    for k,q in (('S&P>+1%',s>.01),('S&P>+2%',s>.02),('S&P<−1%',s<-.01),('S&P<−2%',s<-.02),('S&P ±0,3%',s.abs()<.003)):
        for gn,gm in (('wszystkie',el),('duże',rk>.7),('małe',rk<.3),('małe, luka<0,2%',(rk<.3)&(gap.abs()<.002)),('wysoka beta',beta>.8)):
            for o,a in (('15-20',(ix>='2015')&(ix<'2021')),('21-26',ix>='2021')):
                d=q&a; g=gap[d].where(gm[d]).mean(axis=1); x=oc[d].where(gm[d]).mean(axis=1).dropna(); y=o3[d].where(gm[d]).mean(axis=1).dropna()
                if len(x)>20: out.append((r,k,gn,o,len(x),g.mean()*1e4,x.mean()*1e4,x.mean()/x.std()*len(x)**.5,y.mean()*1e4))
    # noc: silne zamknięcie spółki dziś → jutrzejsze otwarcie
    sily=((C-m.L)/(m.H-m.L)).where(el)
    for gn,gm in (('noc: wszystkie',el),('noc: dzień ≥+5%, zamkn. przy maks.',(m.ret>=.05)&(sily>=.9)&el),('noc: dzień ≥+5%, obrót 3×',(m.ret>=.05)&(V>=3*V.rolling(20).median().shift(1))&(sily>=.9)&el),('noc: dzień ≤−5%, przy min.',(m.ret<=-.05)&(sily<=.1)&el)):
        for o,a in (('15-20',(ix>='2015')&(ix<'2021')),('21-26',ix>='2021')):
            x=on[a].where(gm[a]); z=x.mean(axis=1).dropna(); v=x.values; v=v[np.isfinite(v)]
            if len(v)>40: out.append((r,gn,'-',o,len(v),0,v.mean()*1e4,z.mean()/z.std()*len(z)**.5,np.median(v)*1e4))
    return out
R=[os.path.basename(x)[:-4] for x in glob.glob('sw/*.pkl')]; R=[x for x in R if x not in('fx','ee','lv','lt','us','jp','hk','au','ca','il','nz','sg','cn')]
D=pd.DataFrame([x for z in Parallel(n_jobs=2)(delayed(f)(r) for r in R) for x in z],columns='r k g o n luka oc t d3'.split()); D.to_pickle('lead.pkl'); g=D.groupby(['k','g','o']); print(pd.DataFrame(dict(luka=g.luka.mean(),oc=g.oc.mean(),med=g.oc.median(),plus=g.oc.apply(lambda v:(v>0).mean()*100),t=g.t.mean(),d3=g.d3.mean())).unstack().round(1).to_string())
q=D[(D.k=='noc: dzień ≥+5%, zamkn. przy maks.')].pivot(index='r',columns='o',values='oc').round(0); q.index=[NAZ[x] for x in q.index]; print(q.sort_values('21-26').T.to_string())
