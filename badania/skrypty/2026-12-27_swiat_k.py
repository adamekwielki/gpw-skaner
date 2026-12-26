import yfinance as yf, pandas as pd, numpy as np, re, time, os, json, warnings, logging
from yfinance import EquityQuery as Q
warnings.filterwarnings('ignore'); logging.disable(50)
R=dict(pl='WA',ro='RO',hu='BD',cz='PR',ee='TL',lv='RG',lt='VS',gr='AT',tr='IS',fi='HE',se='ST',no='OL',dk='CO',es='MC',pt='LS',it='MI',fr='PA',be='BR',nl='AS',de='DE',gb='L',at='VI',ch='SW',id='JK',th='BK',my='KL',sa='SR',kw='KW',qa='QA',eg='CA',za='JO',br='SA',mx='MX',cl='SN',kr='KS',tw='TW')
R['in']='NS'
LOK=dict(pl='PLN',ro='RON',hu='HUF',cz='CZK',mx='MXN',ch='CHF',at='EUR',de='EUR',it='EUR',nl='EUR',fr='EUR',be='EUR',es='EUR',pt='EUR',fi='EUR',gb='GBP')
META={}
import sys
def ekran(r):
    q=[]
    for sort in ('avgdailyvol3m','intradaymarketcap'):
        for off in (0,250,500):
            for pr in range(4):
                try: x=yf.screen(Q('eq',['region',r]),size=250,offset=off,sortField=sort,sortAsc=False); break
                except Exception as e:
                    from yfinance.data import YfData
                    y=YfData(); y._crumb=None; y._cookie=None; time.sleep(4+6*pr); x=None
            if x is None: return q
            q+=x['quotes']; time.sleep(.4)
            if off+250>=x['total']: break
    return q
for r,suf in R.items():
    if os.path.exists(f'sw/{r}.pkl') or not os.path.exists(f'sw/{r}.json'): continue
    META[r]=json.load(open(f'sw/{r}.json')); T=META[r]; top=list(T)
    try:
        d=[]
        for i in range(0,len(top),60):
            d.append(yf.download(top[i:i+60],start='2012-06-01',auto_adjust=True,progress=False,threads=True)); time.sleep(1.5)
        d=pd.concat(d,axis=1); n=d['Close'].notna().sum(); d=d.loc[:,d.columns.get_level_values(1).isin(n[n>300].index)]
        for c in d.columns.levels[0]: pass
        d.astype('float32').to_pickle(f'sw/{r}.pkl'); json.dump(META[r],open(f'sw/{r}.json','w')); print(r,len(T),'->',len(set(d.columns.get_level_values(1))),len(d),flush=True)
    except Exception as e: print(r,'DL',e,flush=True)
fx=yf.download(['PLN=X','EURUSD=X','RON=X','HUF=X','CZK=X','TRY=X','SEK=X','NOK=X','DKK=X','GBPUSD=X','CHF=X','IDR=X','THB=X','MYR=X','SAR=X','KWD=X','QAR=X','EGP=X','ZAR=X','BRL=X','MXN=X','CLP=X','KRW=X','TWD=X','INR=X'],start='2012-06-01',progress=False)['Close']; fx.to_pickle('sw/fx.pkl'); print('KONIEC')
