import glob; from sl import *
from joblib import Parallel,delayed
def rynek(r):
    try: m=wcz(r)
    except Exception: return []
    O,H,L,C=m.O,m.H,m.L,m.C; wiek=m.el.astype(float).rolling(250,min_periods=200).mean().shift(250)>=.8; el=m.el&wiek; yr=m.idx.year; S=sygnaly(m)
    if el.sum(axis=1)[yr>=2016].median()<12: return []
    pc=C.shift(1); TR=np.maximum(H-L,np.maximum((H-pc).abs(),(L-pc).abs())); atr=(TR.rolling(14).mean()/C)
    r5=C/C.shift(5)-1
    G={'cofnięcie/RSI2':S['📉 mocne cofnięcie']|S['📉 RSI2<5 w trendzie'],'cofnięcie':S['📉 mocne cofnięcie'],'KONTROLA każda spółka':el,'KONTROLA trend, bez spadku':el&(C>C.rolling(200,min_periods=180).mean())&(r5>0),'KONTROLA spadek ≥8% pod SMA200':el&(r5<=-.08)&(C<C.rolling(200,min_periods=180).mean())}
    o1,l1,c1=O.shift(-1),L.shift(-1),C.shift(-1); vk=m.V.shift(-1)>0; C5=C.ffill(limit=5); out=[]
    LM={'otwarcie':None,'−3%':C*.97,'−5%':C*.95,'−7%':C*.93,'−1 ATR':C*(1-atr),'−1,5 ATR':C*(1-1.5*atr)}
    for ln,lv in LM.items():
        for pn,pp in (('dotyk',1.),('przebicie 0,5%',.995)):
            if lv is None and pp<1: continue
            if lv is None: e=o1.where(vk)
            else: e=np.minimum(o1,lv).where((l1<=lv*pp)&vk)
            zam=(c1/e-1).clip(-.5,.5)   # do zamknięcia tego samego dnia
            for k,s in G.items():
                s=s&el
                for h in (1,2,3,5):
                    x=(zam if h==1 else (C5.shift(-h)/e-1).clip(-.5,.5)).where(s)
                    for ok,a in (('tr',(yr>=2015)&(yr<=2020)),('te',yr>=2021)):
                        v=x[a].values; v=v[np.isfinite(v)]
                        if len(v)>=30: out.append((r,ln,pn,k,h,ok,len(v),v.mean()*100,(v>.004).mean()*100,len(v)/max(1,int(s[a].sum().sum()))*100))
    return out
R=[os.path.basename(x)[:-4] for x in glob.glob('sw/*.pkl')]; R=[x for x in R if x not in('fx','ee','lv','lt')]
D=pd.DataFrame([x for z in Parallel(n_jobs=2)(delayed(rynek)(r) for r in R) for x in z],columns='r lim pn k h ok n raw win fill'.split()); D.to_pickle('lim.pkl')
g=D.groupby(['k','lim','pn','h','ok']); A=pd.DataFrame(dict(raw=g.raw.mean(),plus=g.raw.apply(lambda v:(v>.3).mean()*100),win=g.win.mean(),fill=g.fill.mean())).unstack('ok'); pd.set_option('display.width',220); print(A[A.index.get_level_values('h').isin([1,3])].round(2).to_string())
