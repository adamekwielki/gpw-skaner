import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np,os
FX=dict(pl='PLN=X',ro='RON=X',hu='HUF=X',cz='CZK=X',tr='TRY=X',se='SEK=X',no='NOK=X',dk='DKK=X',ch='CHF=X',id='IDR=X',th='THB=X',my='MYR=X',sa='SAR=X',kw='KWD=X',qa='QAR=X',eg='EGP=X',za='ZAR=X',br='BRL=X',mx='MXN=X',cl='CLP=X',kr='KRW=X',tw='TWD=X'); FX['in']='INR=X'
FX.update(us='USD',jp='JPY=X',hk='HKD=X',au='AUDUSD=X',ca='CAD=X',il='ILS=X',nz='NZDUSD=X',sg='SGD=X',cn='CNY=X')
SUB=dict(il=100,gb=100,za=100,kw=1000)
NAZ=dict(pl='Polska',ro='Rumunia',hu='Węgry',cz='Czechy',ee='Estonia',lv='Łotwa',lt='Litwa',gr='Grecja',tr='Turcja',fi='Finlandia',se='Szwecja',no='Norwegia',dk='Dania',es='Hiszpania',pt='Portugalia',it='Włochy',fr='Francja',be='Belgia',nl='Holandia',de='Niemcy',gb='W.Brytania',at='Austria',ch='Szwajcaria',id='Indonezja',th='Tajlandia',my='Malezja',sa='Arabia S.',kw='Kuwejt',qa='Katar',eg='Egipt',za='RPA',br='Brazylia',mx='Meksyk',cl='Chile',kr='Korea',tw='Tajwan',ba='Bałtyckie'); NAZ['in']='Indie'; NAZ.update(us='USA',jp='Japonia',hk='Hongkong',au='Australia',ca='Kanada',il='Izrael',nz='N.Zelandia',sg='Singapur',cn='Chiny')
def rsi(C,n):
    d=C.diff(); e=lambda x:x.ewm(alpha=1/n,adjust=False,min_periods=n).mean(); return 100-100/(1+e(d.clip(lower=0))/e(-d.clip(upper=0)).replace(0,1e-9))
class M: pass
def wcz(r,prog=1e5):
    if r=='ba': d=pd.concat([pd.read_pickle(f'sw/{x}.pkl') for x in('ee','lv','lt') if os.path.exists(f'sw/{x}.pkl')],axis=1).sort_index()
    else: d=pd.read_pickle(f'sw/{r}.pkl')
    d=d[~d.index.duplicated()]; m=M(); m.r=r
    O,H,L,C,V=[d[k].astype('float64') for k in('Open','High','Low','Close','Volume')]
    ok=C.notna().sum(axis=1)>=(.15*C.notna().sum(axis=1).rolling(250,min_periods=1).median()).clip(lower=3); O,H,L,C,V=[x[ok] for x in(O,H,L,C,V)]
    zl=(C<=0)|(L<=0)|(O<=0); O,H,L,C=[x.mask(zl) for x in(O,H,L,C)]; V=V.fillna(0)
    # błędne tiki: skok i natychmiastowy powrót >40%
    a=C/C.shift(1)-1; b=C.shift(-1)/C-1; bad=((a.abs()>.4)&(b.abs()>.28)&(((1+a)*(1+b)-1).abs()<.1)); O,H,L,C=[x.mask(bad) for x in(O,H,L,C)]
    O=O.where((O<=H*1.001)&(O>=L*.999))
    fx=pd.read_pickle('sw/fx.pkl') if os.path.exists('sw/fx.pkl') else None
    k=FX.get(r)
    if r=='gb': f=1/fx['GBPUSD=X']
    elif k: f=fx[k]
    else: f=1/fx['EURUSD=X']
    f=f.ffill().reindex(C.index.union(f.index)).ffill().reindex(C.index).bfill()*SUB.get(r,1); m.fx=f
    ob=(C*V).rolling(20,min_periods=15).median().div(f,axis=0); ret=C.pct_change(fill_method=None)
    m.el=C.notna()&(ob>=prog)&((ret.abs()<1e-6).rolling(60,min_periods=40).mean()<.3)&(C.notna().cumsum()>=130)
    m.O,m.H,m.L,m.C,m.V,m.ret=O,H,L,C,V,ret; m.idx=C.index
    rr=ret.clip(-.3,.3).where(m.el.shift(1).fillna(False).astype(bool)); m.mr=rr.mean(axis=1).fillna(0); m.n=m.el.sum(axis=1); m.MI=(1+m.mr).cumprod(); m.ob=ob
    return m
def sygnaly(m):
    O,H,L,C,V,ret,el=m.O,m.H,m.L,m.C,m.V,m.ret,m.el
    s200=C.rolling(200,min_periods=180).mean(); s100=C.rolling(100,min_periods=90).mean(); s50=C.rolling(50,min_periods=45).mean(); r2=rsi(C,2); r5=(C/C.shift(5)-1)*100
    P=lambda x:pd.DataFrame(np.repeat(np.asarray(x)[:,None],C.shape[1],1),index=C.index,columns=C.columns)
    mr2=rsi(m.MI.to_frame('m'),2)['m']; mup=P(m.MI>m.MI.rolling(200).mean()); vm=V.rolling(20,min_periods=15).median().shift(1); va=V.rolling(20,min_periods=15).mean().shift(1)
    h120=C.shift(1).rolling(120,min_periods=100).max(); h250=C.shift(1).rolling(250,min_periods=200).max(); l250=C.shift(1).rolling(250,min_periods=200).min()
    mom=(C.shift(10)/C.shift(130)-1).where(el).rank(axis=1,pct=True); mom12=(C.shift(21)/C.shift(250)-1).where(el).rank(axis=1,pct=True); r20=(C/C.shift(20)-1).where(el).rank(axis=1,pct=True); vol=ret.rolling(60,min_periods=50).std().where(el).rank(axis=1,pct=True)
    bb=(C.rolling(20).std()/C.rolling(20).mean()); sq=bb<=bb.rolling(120,min_periods=100).quantile(.1); ibs=(C-L)/(H-L).replace(0,np.nan)
    rel=ret.sub(m.mr,axis=0); nad=C>s200
    S={'📉 mocne cofnięcie':(r2<10)&nad&(r5<=-8),'📉 RSI2<5 w trendzie':(r2<5)&nad,'RSI2<5, top momentum':(r2<5)&nad&(mom>=.7),'5 spadków > SMA100':(C.diff()<0).rolling(5).sum().eq(5)&(C>s100),'🔥 panika':(r5<=-10)&(P(mr2)<10),
     'panika, top momentum':(r5<=-10)&(P(mr2)<10)&(mom>=.5),'rynek wyprzedany (RSI2 r.<5)':P(mr2)<5,'spadek ≥10% dnia, obrót 3×':(ret<=-.10)&(V>=3*va),'spadek ≥10% dnia, w trendzie':(ret<=-.10)&nad,'10 dni słabość (dolne 10% r20)':r20<=.1,
     '🚀 dzień po wystrzale +8%':(ret>=.08)&(V>=2.5*va),'wystrzał +8% przy szczycie':(ret>=.08)&(V>=2.5*va)&(C>h250),'wybicie 120 sesji, obrót 1,5×':(C>h120)&(V>=1.5*vm)&nad,'szczyt 52 tyg.':(C>h250)&(C.shift(1)<=h250.shift(1)),'szczyt 52 tyg., obrót 3×':(C>h250)&(V>=3*vm),
     'wybicie ze ściśnięcia':sq.shift(1).fillna(False).astype(bool)&(ret>.02)&(V>=1.5*vm)&(C>C.shift(1).rolling(20).max()),'obrót 5× bez ruchu ceny':(V>=5*vm)&(ret.abs()<.01),'silny dzień vs rynek +4–8%':(rel>=.04)&(rel<.08)&(V>=1.5*vm),
     'IBS<0,1 w trendzie':(ibs<.1)&nad,'nowy dołek 52 tyg.':(C<l250),'momentum 6m top 10%':(mom>=.9),'momentum 12m top 10%':(mom12>=.9),'momentum top 20%, mała zmienność':(mom>=.8)&(vol<=.5),'momentum top 20%, rynek w trendzie':(mom>=.8)&mup,'mała zmienność (dolne 20%)':vol<=.2,'rynek rósł wczoraj >1%':P(m.mr>.01),'rynek spadł wczoraj >1%':P(m.mr<-.01)}
    return {k:(v.fillna(False)&el) for k,v in S.items()}
