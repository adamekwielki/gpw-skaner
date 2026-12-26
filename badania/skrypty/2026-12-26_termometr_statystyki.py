import sys,json,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'/home/claude/gpw-repo')
import pandas as pd,numpy as np, rynek as R
d=pd.read_pickle('d.pkl'); x=pd.read_pickle('makro.pkl'); C=d['Close'].drop(columns='MOL.WA'); V=d['Volume'].drop(columns='MOL.WA')
sh=lambda s:s.dropna().shift(1)   # przed sesją znane jest zamknięcie USA z poprzedniego dnia
F=R.wskazniki(C,V,sh(x['^VIX']),sh(x['^GSPC'])); M=F.M; ok=pd.Series(F.index>='2014-01-01',index=F.index)
y=(M.shift(-20)/M-1)*100; dd=(pd.concat([M.shift(-k) for k in range(1,21)],axis=1).min(axis=1)/M-1)*100; g=ok&y.notna()
pr={k:[round(float(v),3) for v in np.nanquantile(F[k][ok],np.linspace(0,1,21))] for k in('rsi14','szer50','d50','r20','vix')}
def st(m):
    m=m&g; ep=int((m&~(m.shift(1).rolling(10,min_periods=1).max().fillna(0)>0)).sum()); return dict(sr=round(y[m].mean(),1),plus=round((y[m]>0).mean()*100),dd=round((dd[m]<=-5).mean()*100),n=int(m.sum()),ep=ep)
T=R.temperatura(F,pr); te=[]; kr=[0,20,40,60,80,100]
for a,b in zip(kr,kr[1:]): te.append(dict(do=b if b<100 else 101,**st((T>a)&(T<=b)))); m=(T>a)&(T<=b); print(a,b,te[-1],'2014-20:',round(y[m&g&(F.index<'2021')].mean(),1),'2021-26:',round(y[m&g&(F.index>='2021')].mean(),1))
sg={}
for k,(w,o) in R.SYGNALY.items(): sg[k]=st(w(F).fillna(False)); print(k,sg[k])
mm=M[M.index>='2013-12-20'].resample('ME').last().pct_change().dropna()*100; mi={str(k):dict(sr=round(v.mean(),1),plus=int((v>0).sum()),n=len(v)) for k,v in mm.groupby(mm.index.month)}
b=st(ok); print('baza',b,'dziś T',round(T.iloc[-1],1)); json.dump(dict(okres='2014–12.2026',baza=b,progi=pr,temp=te,sygnaly=sg,mies=mi),open('/home/claude/gpw-repo/rynek_statystyki.json','w'),ensure_ascii=False,indent=0)
