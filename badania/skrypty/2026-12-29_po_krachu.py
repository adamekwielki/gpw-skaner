import pandas as pd
P=pd.read_pickle('pw.pkl');C=P['C'].ffill(limit=5);m=P['m60'];r=C.pct_change();ev=(r<-.2)&(m>2e4)
A=C.where(m>2e4)
for od,do in((20,30),(20,40)):
    fw=(C.shift(-do)/C.shift(-od)-1);b=(A.shift(-do)/A.shift(-od)-1).clip(-.6,1.5).mean(axis=1)
    for a,e in(('2014','2020'),('2021','2026')):
        z=fw.where(ev).loc[a:e].stack().dropna().clip(-.6,1.5);n=z-b.reindex(z.index.get_level_values(0)).values
        print(od,do,a,'n',len(z),'śr %.1f med %.1f wygr %.0f nadw %.1f skok25 %.0f'%(z.mean()*100,z.median()*100,(z>0).mean()*100,n.mean()*100,(z>.25).mean()*100))
