import yfinance as yf, pandas as pd, numpy as np
from yfinance.data import YfData
s=open('/home/claude/gpw-repo/skaner.py').read(); T=s[s.index('TICKERY = """')+13:].split('"""')[0].split(); r=[]
for i in range(0,len(T),50):
    j=YfData().get_raw_json("https://query1.finance.yahoo.com/v7/finance/quote",params={"symbols":",".join(t+'.WA' for t in T[i:i+50]),"formatted":"false"}); r+=j['quoteResponse']['result']
q=pd.DataFrame(r); q['t']=q.symbol.str[:-3]; q=q.set_index('t'); q['sp']=(q.ask/q.bid-1)*100
d=pd.read_pickle('d.pkl'); ob=(d['Close']*d['Volume']).tail(20).median(); ob.index=[x[:-3] for x in ob.index]; q['ob']=ob
v=q[(q.bid>0)&(q.ask>0)&(q.sp>=0)]; print(len(q),len(v)); print('mediana %.2f, 75%% %.2f, 90%% %.2f'%tuple(v.sp.quantile([.5,.75,.9])))
v['gr']=pd.cut(v.ob,[0,2e5,5e5,1e6,3e6,1e7,1e12]); print(v.groupby('gr').sp.describe()[['count','50%','75%','max']].round(2)); print(v.loc[['ICE','KGH','TXT','CMP','OPL','MRB','GPP','NEU','1AT','CAR','TOA','BFT'],['bid','ask','sp','ob']].round(2)); v[['sp','ob']].to_pickle('sp.pkl')
