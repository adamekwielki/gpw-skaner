import pandas as pd,numpy as np; from sl import NAZ
D=pd.read_pickle('doj.pkl'); pd.set_option('display.width',260); EU='fr be no se de gb it dk fi nl at es ch gr'.split(); EM='id th kw sa kr br mx cl tw my qa tr in za pl'.split()
for un in('wszystkie','dojrzałe'):
    g=D[D.un==un].groupby(['tak','h','ok']); A=pd.DataFrame(dict(x=g.x.mean(),plus=g.x.apply(lambda v:(v>0).mean()*100),z=g.t.sum()/g.t.count()**.5,raw=g.raw.mean(),win=g.win.mean(),n=g.n.sum())).unstack('ok'); A=A[[(a,b) for b in('tr','te') for a in('x','plus','z','raw','win')]+[('n','te')]]; A['m']=A[[('z','tr'),('z','te')]].min(axis=1)
    print('\n#####',un,D[D.un==un].r.nunique()); print(A.sort_values('m').round(2).groupby(level=0).tail(1).sort_values('m',ascending=False).to_string())
for nm,L in (('EUROPA',EU),('ROZWIJAJĄCE',EM)):
    g=D[(D.un=='dojrzałe')&D.r.isin(L)].groupby(['tak','h','ok']); A=pd.DataFrame(dict(x=g.x.mean(),plus=g.x.apply(lambda v:(v>0).mean()*100),z=g.t.sum()/g.t.count()**.5,raw=g.raw.mean(),win=g.win.mean())).unstack('ok'); A['m']=A[[('z','tr'),('z','te')]].min(axis=1); print('\n###',nm); print(A.sort_values('m').round(2).groupby(level=0).tail(1).sort_values('m',ascending=False).head(12).to_string())
