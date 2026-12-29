import warnings;warnings.filterwarnings('ignore')
import pandas as pd,numpy as np,yfinance as yf
P=pd.read_pickle('pw.pkl');C=P['C'].ffill(limit=5);V=P['V'];m60=P['m60'];T=P['T']
IT=[s for s in 'SEV PAS ATD CMP ALL NTT WAS OPM ASE ABS SGN TLX IFI MLB DAT XTP BBT QNT LSI SIM SPR ELZ BTC UNI PRO K2H VRC SHO CTE EUC BCM TXT DTR SFT ESK INC XPL AIN OPT'.split() if s in C]
print('IT:',[(s,T.get(s,{}).get('n','')[:18]) for s in IT])
IT=[s for s in IT if any(k in s for k in 'SEV PAS ATD CMP ALL NTT WAS OPM ASE ABS SGN TLX IFI MLB DAT XTP BBT K2H VRC SHO'.split())]
c=C[IT];r5=c/c.shift(5)-1;ob=m60[IT]
liq=ob>2e4
rel5=r5
f=c.shift(-20)/c-1; allm=C.where(m60>2e4); base=(allm.shift(-20)/allm-1).clip(-.6,1.5).median(axis=1); basem=(allm.shift(-20)/allm-1).clip(-.6,1.5).mean(axis=1)
rows=[]; last=None
for i in range(260,len(c)-21):
    x=r5.iloc[i].where(liq.iloc[i]); L=x[x>.25]
    if len(L)==0 or (last is not None and i-last<10): continue
    last=i; peers=x.drop(L.index).dropna(); sl=peers[peers<.05].index
    if len(sl)<3: continue
    rows.append((c.index[i],len(L),f.iloc[i][sl].mean(),f.iloc[i][sl].median(),(f.iloc[i][sl]>.25).mean(),basem.iloc[i],f.iloc[i][L.index].mean()))
R=pd.DataFrame(rows,columns='d n peers med skok rynek lider'.split()).set_index('d')
for a,b in(('2014','2020'),('2021','2026')):
    q=R.loc[a:b]; print(a,b,'epizodów',len(q),'maruderzy śr',round(q.peers.mean()*100,1),'rynek',round(q.rynek.mean()*100,1),'nadw.',round((q.peers-q.rynek).mean()*100,1),'% epiz. lepiej',round((q.peers>q.rynek).mean()*100),'skok25',round(q.skok.mean()*100,1),'| liderzy dalej',round(q.lider.mean()*100,1))
    q=q[q.n>=2]; print("   >=2:",len(q),(q.peers*100).mean(),((q.peers-q.rynek)*100).mean())
# NTT
d=yf.download('NTT.WA',period='6mo',auto_adjust=False,progress=False,actions=True);d.columns=d.columns.get_level_values(0)
w=d.resample('W').agg({'High':'max','Low':'min','Close':'last','Volume':'mean'});print(w.tail(14).round(2));print(d[['Open','High','Low','Close','Volume']].tail(24).round(2)); print(d.filter(like='Div').ne(0).any().to_dict())
h=yf.download('NTT.WA',period='1y',auto_adjust=False,progress=False);h.columns=h.columns.get_level_values(0);print('ruch śr dzienny %',round(h.Close.pct_change().abs().tail(20).mean()*100,1),'SMA50',round(h.Close.tail(50).mean(),2),'SMA200',round(h.Close.tail(200).mean(),2))
q=yf.download([s+'.WA' for s in IT],period='5d',interval='15m',auto_adjust=False,progress=False)['Close'].ffill();h=yf.download([s+'.WA' for s in IT],period='1y',auto_adjust=False,progress=False)['Close'].ffill()
for s in IT:
    try:
        a=q[s+'.WA'].iloc[-1];z=h[s+'.WA'].dropna();z=z[z.index<'2026-12-28'];print(s,round(a,2),'5s',round((a/z.iloc[-4]-1)*100),'20s',round((a/z.iloc[-19]-1)*100),'rok',round((a/z.iloc[0]-1)*100),'od szczytu',round((a/max(a,z.max())-1)*100),'cap mln',round(T.get(s,{}).get('cap') or 0),'C/Z',T.get(s,{}).get('pe') and round(T[s]['pe']),'obr tys',round((m60[s].iloc[-1] or 0)/1e3))
    except Exception as e: print(s,e)
# luka po >=20% spadku w 1 sesji: odbicie przy przełomie/po 20 sesjach?
r=C.pct_change(); ev=(r<-.2)&(m60>2e4); fw=C.shift(-40)/C.shift(-20)-1; 
ys=C.shift(-20)
for a,b in(('2014','2020'),('2021','2026')):
    z=fw[ev].loc[a:b].stack().clip(-.6,1.5); 
    bb=(allm.shift(-40)/allm.shift(-20)-1).clip(-.6,1.5).mean(axis=1); n=z-bb.reindex(z.index.get_level_values(0)).values
    print('krach dnia<=-20%, kupno 20 s. później, trzymanie 20 s.',a,b,'n',len(z),'śr',round(z.mean()*100,1),'med',round(z.median()*100,1),'wygr',round((z>0).mean()*100),'nadw',round(n.mean()*100,1),'skok25',round((z>.25).mean()*100))
