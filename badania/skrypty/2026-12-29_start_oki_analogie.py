import warnings;warnings.filterwarnings('ignore')
import pandas as pd,numpy as np,yfinance as yf
ev=[('Japonia NISA 1.01.2014','^N225','2014-01-01'),('Japonia nowa NISA 1.01.2024','^N225','2024-01-01'),('Szwecja ISK 1.01.2012','^OMX','2012-01-01'),('Wlochy PIR 1.01.2017','FTSEMIB.MI','2017-01-01'),('swiat','URTH',None),('SP','^GSPC',None)]
sp=yf.download('^GSPC',start='2011-06-01',progress=False,auto_adjust=False)['Close'].squeeze()
def w(s,d):
    s=s.dropna();i=s.index.searchsorted(pd.Timestamp(d))-1;p=lambda k:s.iloc[i+k]/s.iloc[i]-1
    return [round(x*100,1) for x in (s.iloc[i]/s.iloc[i-20]-1,s.iloc[i]/s.iloc[i-60]-1,p(10),p(20),p(40),p(60),(s.iloc[i:i+41].min()/s.iloc[i]-1))]
print('kolumny: -20s, -60s, +10, +20, +40, +60, najgłębiej w 40')
for n,t,d in ev:
    if d is None: continue
    try:
        s=yf.download(t,start=str(int(d[:4])-1)+'-06-01',end=d[:4]+'-06-15',progress=False,auto_adjust=False)['Close'].squeeze()
        print(n,w(s,d),'| S&P',w(sp,d))
    except Exception as e: print(n,'blad',e)
P=pd.read_pickle('pw.pkl');C=P['C'].ffill(limit=5);m=P['m60'];r=C.pct_change().clip(-.4,.6).where(m.shift(1)>5e4)
ix=(1+r.mean(axis=1)).cumprod()
rows=[]
for y in range(2013,2027):
    s=ix;i=s.index.searchsorted(pd.Timestamp(f'{y}-01-01'))-1
    if i<30: continue
    b=s.iloc[i]
    f=lambda a:s.iloc[:s.index.searchsorted(pd.Timestamp(a)+pd.Timedelta(days=1))].iloc[-1]
    q=s.loc[f'{y}-01-01':f'{y}-02-28']
    rows.append((y,(b/s.iloc[i-8]-1)*100,(f(f'{y}-01-15')/b-1)*100,(f(f'{y}-01-31')/f(f'{y}-01-15')-1)*100,(f(f'{y}-02-15')/f(f'{y}-01-31')-1)*100,(f(f'{y}-02-28')/f(f'{y}-02-15')-1)*100,(f(f'{y}-02-28')/b-1)*100,str(q.idxmax())[5:10],(q.min()/b-1)*100))
R=pd.DataFrame(rows,columns='rok gru8s do15.01 16-31.01 1-15.02 16-28.02 razem szczyt najnizej'.split()).set_index('rok')
print(R.round(1));num=R.drop(columns='szczyt');md=R.gru8s.median();print('mediana grudnia',round(md,1));print('mocny grudzien',num[R.gru8s>=md].mean().round(1).to_dict());print('slaby',num[R.gru8s<md].mean().round(1).to_dict());print('% lat na plus',(num>0).mean().round(2).to_dict())
i=ix.index;print('teraz ostatnie 8 sesji',round((ix.iloc[-1]/ix.iloc[-9]-1)*100,1),i[-1])
