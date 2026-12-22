import pandas as pd, numpy as np
C=pd.read_pickle('close.pkl'); V=pd.read_pickle('vol.pkl')
C.columns=[c.replace('.WA','') for c in C.columns]; V.columns=C.columns
C=C.drop(columns=['WIG20','^WIG'],errors='ignore'); V=V[C.columns]
R=C.pct_change(fill_method=None)
M=R.clip(-.3,.3).mean(axis=1)
AR=R.sub(M,axis=0)
days=C.index
rows=[]
for l in open('badania/dane/yt_wzmianki.txt'):
    l=l.strip()
    if not l or l.startswith('#'): continue
    a,v,tt,dt=l.split(',')
    ch=a[0]; ts=pd.Timestamp('20'+a[1:3]+'-'+a[3:5]+'-'+a[5:7]+' '+a[7:9]+':'+a[9:11],tz='UTC').tz_convert('Europe/Warsaw')
    for typ,tk in (('T',tt),('D',dt)):
        for t in [x for x in tk.split('.') if x]:
            rows.append((ch,ts,int(v),typ,t,len(tk.split('.'))))
ev=pd.DataFrame(rows,columns=['ch','ts','views','typ','t','n'])
def day0(ts):
    d=ts.tz_localize(None).normalize()
    i=days.searchsorted(d)
    if i<len(days) and days[i]==d and ts.hour>=17: i+=1
    return i
out=[]
for r in ev.itertuples():
    if r.t not in C.columns: continue
    i=day0(r.ts)
    if i<61 or i+10>=len(days): continue
    ar=AR[r.t].values; vv=V[r.t].values
    base=np.nanmedian(vv[i-60:i-10])
    out.append(dict(ch=r.ch,typ=r.typ,t=r.t,views=r.views,n=r.n,date=days[i],
        pre10=np.nansum(ar[i-10:i]), pre20=np.nansum(ar[i-20:i]), ar0=ar[i], ar1=ar[i+1],
        car1_5=np.nansum(ar[i+1:i+6]), car1_10=np.nansum(ar[i+1:i+11]),
        vol0=vv[i]/base if base>0 else np.nan, volm1=vv[i-1]/base if base>0 else np.nan))
E=pd.DataFrame(out); E.to_pickle('events.pkl')
def summ(g):
    s={}
    for c in ['pre10','ar0','ar1','car1_5','car1_10']:
        x=g[c].dropna()*100; s[c]=f"{x.mean():+.2f} (t={x.mean()/(x.std()/np.sqrt(len(x))):.1f})"
    s['vol0_med']=round(g.vol0.median(),2); s['N']=len(g)
    return pd.Series(s)
pd.set_option('display.width',250)
print(E.groupby(['ch','typ']).apply(summ))
print(summ(E[E.typ=='T']))
# single-ticker title videos
print('single-ticker title:'); print(E[(E.typ=='T')&(E.n==1)].groupby('ch').apply(summ))
