from plib import *
pc=C.shift(1); TRr=np.maximum(H-L,np.maximum((H-pc).abs(),(L-pc).abs())); ATR=TRr.rolling(14).mean(); up=C>S200; S20=sma(C,20)
hi=lambda n:H.rolling(n).max().shift(1); lo=lambda n:L.rolling(n).min().shift(1); hc=lambda n:C.rolling(n).max().shift(1)
rng=lambda n,s=1:(H.rolling(n).max()/L.rolling(n).min()-1).shift(s)
P={}
# 1 płaska baza pod oporem i wybicie
for n in (20,40):
    for w_ in (.10,.15): P[f'wybicie z ciasnej bazy {n}s (<{w_:.0%})']=(rng(n)<w_)&(C>hi(n))&up
    P[f'  j.w. {n}s <15% + wol>2x']=(rng(n)<.15)&(C>hi(n))&up&(VR>2)
# 2 VCP – coraz węższe wahania
v1,v2,v3=rng(20,21),rng(10,11),rng(10,1); vc=(v1>v2)&(v2>v3)&(v3<.08)&(v1>.15)&up&(C>S50)
P['VCP: zwężanie, wybicie szczytu 10s']=vc&(C>hi(10)); P['  j.w. + wol>1.5x']=vc&(C>hi(10))&(VR>1.5)
# 3 opór testowany >=3 razy (trójkąt zwyżkujący: opór płaski, dołki rosną)
R=H.rolling(40).max().shift(1); near=(H.shift(1)>=R.values*.98) if False else None
tests=sum(((H.shift(k)>=R*.98)&(H.shift(k+1)<R*.98)).astype(int) for k in range(1,40)); hl=(L.rolling(13).min().shift(1)>L.rolling(13).min().shift(14))&(L.rolling(13).min().shift(14)>L.rolling(13).min().shift(27))
P['opór 40s testowany 3x, wybicie']=(tests>=3)&(C>R); P['trójkąt zwyżkujący, wybicie']=(tests>=2)&hl&(C>R); P['  j.w. + wol>1.5x']=(tests>=2)&hl&(C>R)&(VR>1.5)
P['trójkąt zwyżk. PRZED wybiciem (<2% pod oporem)']=(tests>=2)&hl&(C<=R)&(C>R*.98)
# 4 flaga
for f in (5,8,12):
    pole=(C.shift(f)/C.shift(f+10)-1)>.15; top=H.rolling(3).max().shift(f-1); pull=(C/top-1).shift(1); fl=pole&(pull>-.10)&(pull<-.02)&(rng(f-1)<.12)
    P[f'flaga {f}s po +15%, wybicie']=fl&(C>H.rolling(3).max().shift(1))
# 5 podwójne dno + przebicie szyi
a1=L.rolling(20).min().shift(21); a2=L.rolling(15).min().shift(1); neck=H.rolling(20).max().shift(10)
P['podwójne dno (±3%), przebicie szyi']=((a2/a1-1).abs()<.03)&(neck/a2>1.08)&(C>neck)&(C.shift(1)<=neck.shift(1))&(a1<=L.rolling(120).min().shift(1)*1.03)
# 6 linia trendu spadkowego: niższe szczyty 3x i przebicie
h1,h2,h3=H.rolling(15).max().shift(31),H.rolling(15).max().shift(16),H.rolling(15).max().shift(1)
P['przebicie po 3 niższych szczytach']=(h1>h2)&(h2>h3)&(C>h3)&(C.shift(1)<=h3.shift(1)); P['  j.w. nad SMA200']=P['przebicie po 3 niższych szczytach']&up
# 7 rosnące dołki i szczyty, cofnięcie do SMA20
P['schodki w górę (HH+HL), start']=(h3>h2)&(h2>h1)&hl&(C>S20)&(C.shift(1)<=S20.shift(1))
P['golden cross 50/200']=(S50>S200)&(S50.shift(1)<=S200.shift(1))
# świece
body=(C-O)/ATR; P['objęcie hossy po spadku, nad 200']=(C>O.shift(1))&(O<C.shift(1))&(C.shift(1)<O.shift(1))&(body>.7)&(C.shift(1)/C.shift(6)<.95)&up
P['młot po spadku, nad 200']=((np.minimum(O,C)-L)>2*(C-O).abs())&(IBS>.6)&(C/C.shift(5)<.95)&up
print('##### UKŁADY, trzymanie 10 sesji'); 
for k,S in P.items(): ev(k,S,'hold',10)
print('##### te same, 20 sesji (wybrane)')
for k in P:
    if any(z in k for z in ('bazy 40','VCP','trójkąt','flaga 8','dno','niższych')): ev(k,P[k],'hold',20)
print('##### WOLUMEN SKRAJNY, 10 sesji')
r1=ret; W={}
for v in (3,5,10): 
    W[f'wol>{v}x, dzień −2..+2%']=(VR>v)&(r1.abs()<.02); W[f'wol>{v}x, dzień +2..+8%']=(VR>v)&(r1>.02)&(r1<.08); W[f'wol>{v}x, dzień >+8%']=(VR>v)&(r1>=.08); W[f'wol>{v}x, dzień <−5%']=(VR>v)&(r1<-.05)
W['wol>5x, −5% i mocne odbicie z dołka (IBS>.6)']=(VR>5)&(r1<-.02)&(IBS>.6)
W['wol rekord roku, dzień <0']=(V>=V.rolling(250,min_periods=200).max())&(r1<0); W['wol rekord roku, 0..+8%, nad 200']=(V>=V.rolling(250,min_periods=200).max())&(r1>0)&(r1<.08)&up
V5=V.rolling(5).mean()/V.rolling(60).median().shift(5); r5=C/C.shift(5)-1
W['tydzień wol>3x, kurs stoi (±3%) – akumulacja']=(V5>3)&(r5.abs()<.03); W['  j.w. nad SMA200']=(V5>3)&(r5.abs()<.03)&up
W['wol wyschnięty <0.3x mediany przez 5 dni, nad 200']=(V5<.3)&up; W['  j.w. przy szczycie (<5%)']=(V5<.3)&up&(C>HI52*.95)
for k,S in W.items(): ev(k,S,'hold',10)
