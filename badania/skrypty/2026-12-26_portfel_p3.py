from portfel_sim import *
exec(open('2026-12-26_portfel_p2.py').read().split("print('### wyb")[0].split("w=U('dw.pkl')")[1]); u=U('d.pkl'); w=U('dw.pkl')
def Fpr(a,t,j,typ): return F(a,t,j,typ)
C=dict(lim3=True,filtr=F2,K=5)
S,tr,i=u.run(**C); _,yr=stat(S,'PLAN: odbicia+filtry+limit, 5 miejsc',tr,i); print(yr.round(1).to_dict())
S0,tr0,i0=u.run(K=5); _,y0=stat(S0,'obecny skaner 5 miejsc',tr0,i0); print(y0.round(1).to_dict())
b=(1+u.ret.clip(-.3,.3).where(u.el.shift(1).fillna(False)).mean(axis=1).fillna(0)).cumprod(); b=b[b.index>='2014']; _,yb=stat(b,'rynek'); print(yb.round(1).to_dict())
for nm,q,k in (('+reżim rynku',u,dict(rynek=u.mup)),('koszt 0,8%',u,dict(cost=.008)),('koszt 1,2%',u,dict(cost=.012)),('szeroka lista 366',w,{}),('szeroka + koszt 0,8%',w,dict(cost=.008)),('szeroka + reżim',w,dict(rynek=w.mup)),('10 miejsc (po 10%)',u,dict(K=10)),('3 miejsca',u,dict(K=3)),('bez połówek przy ATR>5',u,dict(half=False)),('tylko TOP3',u,dict(top=3))):
    a={**C,**k}; S1,t1,i1=q.run(**a); stat(S1,nm,t1,i1)
for p,nm in ((1e-4,'bankructwo: ok. 2,5%/rok na pozycję'),(1e-3,'bankructwo: 22%/rok (skrajnie)')):
    z=[]; 
    for sd in range(12): S1,t1,_=w.run(**C,szok=p,seed=sd); z.append(stat(S1,'',pr=False)[0])
    print(nm,'szeroka: mediana rocznie',round(np.median([x['cagr'] for x in z]),1),'najgorzej',round(min(x['cagr'] for x in z),1),'obsun. mediana',round(np.median([x['dd'] for x in z]),1))
print(tr.groupby('typ').r.agg(['size','mean',lambda x:(x>0).mean(),'min',lambda x:(x<-.1).mean()]).round(3))
m=S.resample('ME').last().pct_change().dropna(); print('mies. na plus',(m>0).mean().round(2),'najgorszy',m.min().round(3),m.idxmin().date(),'bez transakcji',(m==0).mean().round(2)); l=(tr.sort_values('wy').r<=0).astype(int); print('najdłuższa seria strat',max(len(list(g)) for k,g in __import__('itertools').groupby(l) if k), 'suma bez 10 najlepszych',tr.r.nsmallest(len(tr)-10).mean().round(4))
dd=S/S.cummax()-1; print('dno',dd.idxmin().date(),'od',S[:dd.idxmin()].idxmax().date())
for a_ in (.3,.5): 
    r=S.pct_change().fillna(0)*(1-a_)+b.pct_change().fillna(0)*a_; stat((1+r).cumprod(),f'mieszanka: {a_:.0%} rynek + reszta PLAN')
# na żywo
J=pd.read_csv('/home/claude/gpw-repo/docs/dziennik_sygnalow.csv'); z=J[J.status=='zamknieta'].copy(); z['wynik_proc']=pd.to_numeric(z.wynik_proc); ok=[]
for x in z.itertuples():
    try: t=u.idx.get_loc(pd.Timestamp(x.data_sygnalu)); j=list(u.C.columns).index(x.spolka); ok.append(F(u.a,t,j,x.typ))
    except Exception: ok.append(None)
z['ok']=ok; print('na żywo:'); print(z.groupby('ok').wynik_proc.agg(['size','mean','median',lambda x:(x>0).mean(),'min']).round(2)); print(z.groupby(['typ','ok']).wynik_proc.agg(['size','mean','min']).round(2)); q=z[z.ok==True]; print('F2:',q[q.typ!='wybicie'].wynik_proc.agg(['size','mean','min']).round(2).tolist(),(q[q.typ!='wybicie'].wynik_proc>0).mean().round(2)); print(z.wynik_proc.agg(['size','mean','min']).tolist())
