import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np,yfinance as yf,json
P=pd.read_pickle('pw.pkl'); T=P['T']; C,O,H,L,V=[P[k].copy() for k in 'C O H L V'.split()]
S=[s for s in C if (P['m20'][s].iloc[-6:].max()>=3e4) and (P['m20'][s].iloc[-6:].min()<=3e6)]; print('kandydatów płynność',len(S))
x=yf.download([s+'.WA' for s in S],period='5d',interval='15m',auto_adjust=False,progress=False); x.columns=pd.MultiIndex.from_tuples([(a,b[:-3]) for a,b in x.columns]); x.index=x.index.tz_convert('Europe/Warsaw'); print('ost.',x.index[-1])
for dd in('2026-12-28','2026-12-29'):
    y=x[x.index.strftime('%F')==dd]; t=pd.Timestamp(dd)
    for A,k,f in((O,'Open','first'),(H,'High','max'),(L,'Low','min'),(C,'Close','last'),(V,'Volume','sum')):
        v=getattr(y[k],f)() if f not in('first','last') else (y[k].bfill().iloc[0] if f=='first' else y[k].ffill().iloc[-1]); 
        if t not in A.index: A.loc[t]=np.nan
        A.loc[t,v.index]=v.combine_first(A.loc[t,v.index]) if k!='Volume' else v
for A in(O,H,L,C,V): A.sort_index(inplace=True)
C=C[S].ffill(limit=5); H=H[S]; L=L[S]; V=V[S]; ob=C*V; m60=ob.rolling(60,min_periods=30).median(); m20=ob.rolling(20,min_periods=12).median()
i=-2 # stan na 28.12
hh=H.shift(1).rolling(250,min_periods=120).max(); r=C.pct_change()
R=pd.DataFrame(dict(kurs=C.iloc[-1],dzis=r.iloc[-1]*100,wcz=r.iloc[-2]*100,m5=(C.iloc[-1]/C.iloc[-6]-1)*100,m12=(C.iloc[i]/C.iloc[-251]-1)*100,szcz=hh.iloc[-1],od=(C.iloc[-1]/hh.iloc[-1]-1)*100,s200=(C.iloc[-1]/C.iloc[-200:].mean()-1)*100,szer=(H.iloc[-42:-2].max()/L.iloc[-42:-2].min()-1)*100,obr=m20.iloc[i]/1e3,rv_w=ob.iloc[-2]/m60.iloc[-3],rv5=ob.iloc[-6:-1].mean()/m60.iloc[-3],rv_d=ob.iloc[-1]/m60.iloc[-3]))
R['cap']=[T.get(s,{}).get('cap') for s in R.index]; R['pe']=[T.get(s,{}).get('pe') for s in R.index]; R['cur']=[T.get(s,{}).get('cur') for s in R.index]; R['n']=[T.get(s,{}).get('n','')[:22] for s in R.index]
R=R.replace([np.inf,-np.inf],np.nan); pd.set_option('display.width',260); f=lambda q:q.round(1).to_string()
print('\n## świeże wybicia (szczyt 52t, obrót>=3x) 28–29.12'); print(f(R[((R.od>=-1)&((R.rv_w>=3)|(R.rv_d>=1.5)))|((C.iloc[-2]>=hh.iloc[-2])&(R.rv_w>=3))]))
q=R[(R.m12>40)&(R.s200>0)&(R.szer<42)&(R.od>-22)&(R.od<-.5)&(R.m5.abs()<13)&(R.kurs>=.5)&(R.cap.fillna(0)<1500)]; q=q.assign(p=q.m12.rank(pct=True)+q.rv5.rank(pct=True)-q.szer.rank(pct=True)*.5+q.od.rank(pct=True)*.7).sort_values('p',ascending=False); print('\n## układ jak SEV przed wybiciem',len(q)); print(f(q.head(24)))
R.to_pickle('R.pkl'); print(R.loc[['SEV']].round(1).to_string())
