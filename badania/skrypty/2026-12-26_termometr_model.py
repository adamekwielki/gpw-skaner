import warnings; warnings.filterwarnings('ignore')
import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
F=pd.read_pickle('F.pkl'); Y=pd.read_pickle('Y.pkl'); idx=F.index
yd=(Y['dd20']<=-5).astype(float).where(Y['dd20'].notna()); yu=(Y[20]>0).astype(float).where(Y[20].notna())
Z=pd.DataFrame({'zm':np.log(F.zm),'vix':np.log(F.vix),'d200':F.d200.clip(-25,25),'szer50':F.szer50,'dd':F.dd,'r20':F.r20.clip(-20,20),'nd':np.sqrt(F.nowe_dolki),'sp200':F.spd200,'sp5':F.sp5.clip(-8,8),'us':F.usd20})
sets={'zm':['zm'],'zm+vix':['zm','vix'],'zm+szer50':['zm','szer50'],'zm+d200+szer50':['zm','d200','szer50'],'zm+szer50+vix+dd':['zm','szer50','vix','dd'],'wszystko':list(Z)}
for nm,y in (('spadek>=5% w 20 ses.',yd),('wyżej za 20 ses.',yu)):
    print('##',nm,'baza',round(y[idx>='2014'].mean()*100,1))
    for k,c in sets.items():
        P=pd.Series(np.nan,index=idx); B=P.copy()
        for yr in range(2018,2027):
            tr=(idx>='2013-11-01')&(idx<pd.Timestamp(f'{yr}-01-01')-pd.Timedelta(days=32))&Z[c].notna().all(axis=1)&y.notna(); te=(idx.year==yr)&Z[c].notna().all(axis=1)
            mu,sd=Z[c][tr].mean(),Z[c][tr].std(); m=LogisticRegression(C=.02).fit((Z[c][tr]-mu)/sd,y[tr]); P[te]=m.predict_proba((Z[c][te]-mu)/sd)[:,1]; B[te]=y[tr].mean()
        q=P.notna()&y.notna(); br=((P-y)**2)[q].mean(); bb=((B-y)**2)[q].mean(); g=pd.qcut(P[q],4,labels=False,duplicates='drop')
        print(f"{k:<20s} AUC {roc_auc_score(y[q],P[q]):.2f} Brier {br:.4f} vs baza {bb:.4f} | przewidziane→rzeczywiste ćwiartki:",[(round(P[q][g==i].mean()*100),round(y[q][g==i].mean()*100)) for i in sorted(g.unique())])
