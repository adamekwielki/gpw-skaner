from swp import *
from sklearn.linear_model import Ridge
from sklearn.ensemble import HistGradientBoostingRegressor
A=pd.read_pickle('SW.pkl'); idx=A['idx']; u=A['cf']; T,N=u.shape; e=A['e1']==1; sg=(A['h250']>0)&(A['rv']>=2)&e
R=np.vstack([np.zeros((1,N)),u[1:]/u[:-1]-1]).clip(-.4,.4); q=np.vstack([np.zeros((1,N),bool),e[:-1]]); mk=pd.Series(np.nanmean(np.where(q,R,np.nan),axis=1)).fillna(0); MI=(1+mk).cumprod().values
sh=lambda x,k:np.vstack([np.full((k,N),np.nan),x[:-k]])
vol=pd.DataFrame(R).rolling(60).std().values; m6=u/sh(u,126)-1; m1=u/sh(u,21)-1; m12=u/sh(u,250)-1
nh=(A['h250']>0); last=np.full(N,-999); baza=np.full((T,N),np.nan,dtype='float32')
for t in range(T): baza[t]=t-last; last[nh[t]]=t
km=np.zeros((T,N),bool)
for k in np.unique(A['kr']): c=A['kr']==k; x=pd.Series(np.nanmean(np.where(q[:,c],R[:,c],np.nan),axis=1)).fillna(0); p=(1+x).cumprod(); km[:,c]=(p>p.rolling(200,min_periods=100).mean()).values[:,None]
t,j=np.nonzero(sg&(np.arange(T)[:,None]>270)&(np.arange(T)[:,None]<T-42))
X=pd.DataFrame(dict(rv=np.log(A['rv'][t,j]),ret=A['ret'][t,j],m1=m1[t,j],m6=m6[t,j],m12=m12[t,j],vol=vol[t,j],ob=np.log(A['ob'][t,j]),baza=np.log(np.clip(baza[t,j],1,300)),kraj=km[t,j].astype(float),nad=A['h250'][t,j])).replace([np.inf,-np.inf],np.nan)
y=np.clip(u[t+41,j]/u[t+1,j]-1,-.5,1)-(MI[t+41]/MI[t+1]-1); d=idx[t]; tr=(d<'2020-11'); te=(d>='2021'); print('zdarzeń',tr.sum(),te.sum(),'śr. nadwyżka 40 s.',round(y[tr].mean()*100,2),round(y[te].mean()*100,2))
for c in X: 
    b=pd.qcut(X[c][tr],5,labels=False,duplicates='drop',retbins=True)[1] if X[c].nunique()>5 else np.array([-1,.5,2]); b[0]=-1e9; b[-1]=1e9; z=pd.cut(X[c],b,labels=False); print(f'{c:5s} trening',[round(y[tr&(z==i)].mean()*100,1) for i in range(len(b)-1)],' test',[round(y[te&(z==i)].mean()*100,1) for i in range(len(b)-1)])
Z=X.fillna(X[tr].median()); mu,sd=Z[tr].mean(),Z[tr].std(); ZZ=((Z-mu)/sd).clip(-3,3); r=Ridge(alpha=300).fit(ZZ[tr],y[tr]); g=HistGradientBoostingRegressor(max_depth=3,learning_rate=.03,max_iter=150,min_samples_leaf=300).fit(Z[tr],y[tr]); print(pd.Series(r.coef_*100,X.columns).round(2).to_dict())
for n,p in (('ridge',r.predict(ZZ)),('drzewa',g.predict(Z))):
    b=np.quantile(p[tr],[0,.2,.4,.6,.8,1]); b[0]=-9; b[-1]=9; z=np.digitize(p,b)-1; print(n,'trening',[round(y[tr&(z==i)].mean()*100,1) for i in range(5)],'TEST',[round(y[te&(z==i)].mean()*100,1) for i in range(5)])
    P=np.full((T,N),np.nan,dtype='float32'); P[t,j]=p; A[n]=P
S3=(A['h250']>0)&(A['rv']>=3)
for w in('s50','s100'):
    for n,s,k in (('baza',S3,{}),('wybór ridge',S3,dict(rk='ridge')),('wybór drzewa',S3,dict(rk='drzewa')),('ridge, górne 40%',sg&(np.nan_to_num(A['ridge'],nan=-9)>np.quantile(r.predict(ZZ)[tr],.6)),dict(rk='ridge')),('kraj w trendzie',S3&km,{}),('dzień +4…15%',S3&(A['ret']>.04)&(A['ret']<.15),{}),('obrót>1 mln $',S3&(A['ob']>1e6),{}),('obrót>5 mln $',S3&(A['ob']>5e6),{})): a,b=sim(A,s,wyj=w,**k); pr(w+' '+n,a,b)
