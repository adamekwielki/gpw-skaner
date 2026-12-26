from limit_lib import *
from skaner import SEKTOR_SPOLKI as SEK
up=C>S200
print('--- punkt odniesienia'); ev('RSI2<5 nad SMA200',(R2<5)&up,'rsi2',7)
print('--- A luka/raport proxy (dryf po zdarzeniu)')
gap=O/C.shift(1)-1
for g,v in ((.03,2),(.04,3),(.06,3)):
    ev(f'luka>{g:.0%} wol>{v}x zamk. gorna cwiartka H10',(gap>g)&(VR>v)&(IBS>.75),N=10)
    ev(f'  j.w. H20',(gap>g)&(VR>v)&(IBS>.75),N=20)
ev('luka<-4% wol>3x, zamk>otw (odrzucona panika) H10',(gap<-.04)&(VR>3)&(C>O),N=10)
print('--- B IBS')
for q in (.1,.2):
    ev(f'IBS<{q} nad SMA200, rsi2-exit',(IBS<q)&up,'rsi2',7)
    ev(f'IBS<{q}+RSI2<10 nad SMA200',(IBS<q)&up&(R2<10),'rsi2',7)
print('--- C slabosc wzgledem sektora')
r5=C/C.shift(5)-1
sec=pd.Series({k:SEK.get(k,'Inne') for k in C.columns}); sr=pd.DataFrame(index=idx,columns=C.columns,dtype=float)
for s_,g in sec.groupby(sec):
    x=r5[g.index].where(elig[g.index]); n=x.notna().sum(axis=1); 
    for k in g.index: sr[k]=(x.sum(axis=1)-x[k].fillna(0))/(n-x[k].notna()).where(lambda z:z>=2)
sr=sr.where(sec.ne('Inne').values[None,:].repeat(len(idx),0))
rel=r5-sr
for q in (-.06,-.1):
    ev(f'5d vs sektor <{q:.0%}, sektor>=0, nad SMA200 H10',(rel<q)&(sr>=0)&up,N=10)
    ev(f'  j.w. rsi2-exit',(rel<q)&(sr>=0)&up,'rsi2',7)
ev('maruder: sektor 5d>5%, spolka<1%, nad SMA50 H10',(sr>.05)&(r5<.01)&(C>S50),N=10)
print('--- D trend/momentum')
m126=(C.shift(10)/C.shift(130)-1).where(elig); rk=m126.rank(axis=1,pct=True); vol=ret.rolling(60).std().where(elig).rank(axis=1,pct=True)
ev('mom 6m top10% + RSI2<15 H10',(rk>.9)&(R2<15),N=10)
ev('mom 6m top20% + RSI2<10 rsi2-exit',(rk>.8)&(R2<10)&up,'rsi2',7)
ev('mom 6m top20% + dotkniecie SMA20 H10',(rk>.8)&(L<=S20)&(C>S20)&(S20>S50),N=10)
ev('mom top20% + niska zmiennosc(dolna 50%) H20',(rk>.8)&(vol<.5)&(rk.shift(1)<=.8),N=20)
print('--- E spadek na malym/duzym wolumenie')
dn=(R2<10)&up&(C/C.shift(3)<.95)
ev('cofniecie 3d -5%, wol<0.8x',dn&(VR<.8),'rsi2',7); ev('cofniecie 3d -5%, wol>2x',dn&(VR>2),'rsi2',7)
print('--- F limit ponizej zamkniecia')
for nm,S in (('RSI2<5 nad200',(R2<5)&up),('RSI2<10,-8%/5d nad200',(R2<10)&up&(r5<=-.08)),('panika: rynek<10, -10%/5d',(fx(MR2)<10)&(r5<=-.10))):
    for li in (None,.98,.97,.95):
        ev(f'{nm} lim {li}',S,'rsi2' if 'RSI2<5' in nm else 'hold',7 if 'RSI2<5' in nm else 10,None if 'RSI2<5' in nm else 1.03,li)
