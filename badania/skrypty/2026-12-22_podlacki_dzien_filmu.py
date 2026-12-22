import pandas as pd, numpy as np
# data publikacji (czas PT z YouTube) -> typy GPW (long), shorty osobno
V=[
('2024-02-05T08:10-08','ASB WLT 11B PKN VOT CDR',''),
('2024-03-04T04:00-08','ACP PXM LBW ATT KER BMC BDX',''),
('2024-04-02T08:10-07','CDR BDX ACP XTB LPP KRU PXM TXT',''),
('2024-05-06T08:05-07','KGH KRU ALE CDR DNP CIG SNT 11B ASB',''),
('2024-06-03T08:10-07','ATC ASB DVL DOM BHW KGH PCO CDR 11B LBW COG VOT JSW',''),
('2025-02-04T08:15-08','PCO XTB PXM KER',''),
('2025-03-04T08:10-08','WLT ATT',''),
('2025-04-02T08:10-07','ALR BRS PCO JSW',''),
('2025-05-05T08:10-07','PKO ZAB ATT LBW WLT CDR',''),
('2025-06-02T23:00-07','KGH ATT LBW WLT TXT',''),
('2025-07-01T23:00-07','CDR KGH XTB SNT BFT MOC ATC',''),
('2025-08-01T10:00-07','PKO CDR RBW KER WLT',''),
('2025-09-01T22:30-07','KGH PXM LBW MDG CRI 11B','PZU'),
('2025-10-01T22:30-07','DNP LBW CDR TPE JSW ATT',''),
('2025-11-03T22:30-08','PCO LBW PXM PKO WTN','MBK'),
('2025-12-01T22:30-08','EUR AMC XTB PXM CPS PLW','PKO KGH'),
('2026-02-02T22:30-08','CDR PGE XTB GPW',''),
('2026-03-02T22:30-08','MDV CDR KRU XTB RBW LBW','MBK'),
('2026-04-07T22:30-07','KGH MDV VOX XTB GPW','JSW PKN'),
('2026-05-04T22:30-07','PKN CDR DIA JSW MDV LBW',''),
('2026-06-02T22:30-07','KGH MDV JSW ATT LBW WLT','DNP'),
('2026-07-01T22:30-07','CDR RBW PKO ATC','PKO'),
('2026-08-03T22:30-07','MDG LBW DNP MDV CDR WTN',''),
('2026-11-04T22:25-08','DNP MDV CPS RBW','PKN'),
('2026-12-01T22:30-08','DNP PKN ATT WLT COG',''),
]
d=pd.read_pickle('ohlc.pkl')
O,H,L,C=[d[k].rename(columns=lambda c:c.replace('.WA','')) for k in ['Open','High','Low','Close']]
R=C.pct_change(fill_method=None); M=R.clip(-.3,.3).mean(axis=1)
days=C.index
rows=[]
for ts,lo,sh in V:
    t=pd.Timestamp(ts).tz_convert('Europe/Warsaw'); dd=t.tz_localize(None).normalize()
    i=days.searchsorted(dd)
    if i<len(days) and days[i]==dd and t.hour>=17: i+=1
    for side,lst in (('L',lo),('S',sh)):
        for k in lst.split():
            if k not in C or np.isnan(C[k].iloc[i]): continue
            pc=C[k].iloc[i-1]
            rows.append(dict(film=str(days[i].date()),t=k,side=side,
              gap=O[k].iloc[i]/pc-1, high=H[k].iloc[i]/pc-1, close=C[k].iloc[i]/pc-1, mkt=M.iloc[i],
              pre5=C[k].iloc[i-1]/C[k].iloc[i-6]-1-(M.iloc[i-5:i].sum()),
              d5=C[k].iloc[i+5]/C[k].iloc[i]-1-M.iloc[i+1:i+6].sum() if i+5<len(days) else np.nan,
              m20=C[k].iloc[min(i+20,len(days)-1)]/C[k].iloc[i-1]-1-M.iloc[i:i+21].sum(),
              # typowy dzien tej spolki (baza)
              base_high=(H[k]/C[k].shift(1)-1).iloc[max(0,i-250):i].median(),
              base_gap=(O[k]/C[k].shift(1)-1).iloc[max(0,i-250):i].median(),
              # strategia: kup na zamknieciu 2 sesje przed, sprzedaj na otwarciu w dniu filmu
              strat_open=O[k].iloc[i]/C[k].iloc[i-2]-1, strat_high=H[k].iloc[i]/C[k].iloc[i-2]-1))
E=pd.DataFrame(rows); E.to_pickle('pod_events.pkl')
pd.set_option('display.width',220)
def s(g):
    f=lambda c:f"{g[c].mean()*100:+.2f}"
    return pd.Series({'N':len(g),'luka_otw':f('gap'),'(typowa)':f('base_gap'),'szczyt_dnia':f('high'),'(typowy)':f('base_high'),
      'zamkn':f('close'),'rynek':f('mkt'),'wzrost_5d_przed':f('pre5'),'5d_po':f('d5'),'miesiac':f('m20'),
      'win_szczyt>2%':f"{(g.high>0.02).mean()*100:.0f}%"})
L=E[E.side=='L']
print('LONG wszystkie'); print(s(L).to_string())
print('\nwg roku'); print(L.groupby(L.film.str[:4]).apply(s).to_string())
print('\nwg filmu'); print(L.groupby('film').apply(s)[['N','luka_otw','szczyt_dnia','zamkn','rynek','miesiac']].to_string())
print('\nSHORT'); print(s(E[E.side=='S']).to_string())
x=L.gap-L.base_gap; print('\nluka ponad typowa: %.2f%% t=%.1f'%(x.mean()*100,x.mean()/x.std()*np.sqrt(len(x))))
x=L.high-L.base_high; print('szczyt ponad typowy: %.2f%% t=%.1f'%(x.mean()*100,x.mean()/x.std()*np.sqrt(len(x))))
x=L.close-L.mkt; print('zamkn ponad rynek: %.2f%% t=%.1f'%(x.mean()*100,x.mean()/x.std()*np.sqrt(len(x))))
x=L.m20; print('miesiac ponad rynek: %.2f%% t=%.1f, win %.0f%%'%(x.mean()*100,x.mean()/x.std()*np.sqrt(len(x)),(x>0).mean()*100))
