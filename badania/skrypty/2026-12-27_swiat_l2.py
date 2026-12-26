import yfinance as yf, pandas as pd, numpy as np, re, time, os, json, warnings, logging
from yfinance import EquityQuery as Q
warnings.filterwarnings('ignore'); logging.disable(50)
R=dict(us='',jp='T',hk='HK',au='AX',ca='TO',il='TA',nz='NZ',sg='SI',cn='SS')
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
    if os.path.exists(f'sw/{r}.json'): continue
    q=ekran(r)
    T={}
    for z in q:
        s=z['symbol']
        if suf and not s.endswith('.'+suf): continue
        b=s[:-len(suf)-1] if suf else s
        if not suf and ('.' in s or '-' in s or z.get('quoteType')!='EQUITY'): continue
        if r=='br' and re.search(r'(3[1-9]|11|39)$',b) and not re.search(r'[A-Z]{4}11$',b): continue
        if r=='th' and re.search(r'\d',b): continue
        if r=='id' and '-' in b: continue
        if r=='eg' and b.startswith('EG') and len(b)>8: continue
        if r in LOK and z.get('financialCurrency') not in (LOK[r],None) and r in('mx','ch','at','de','it','nl'): continue
        ob=(z.get('averageDailyVolume3Month') or 0)*(z.get('regularMarketPrice') or 0); T[s]=(ob,z.get('longName') or z.get('shortName') or '',z.get('marketCap') or 0)
    top=sorted(T,key=lambda s:-T[s][0])[:(300 if r in('us','jp') else 200)]; META[r]={s:T[s] for s in top}
    if top: json.dump(META[r],open(f'sw/{r}.json','w'))
    print(r,len(q),len(T),len(top),flush=True)
