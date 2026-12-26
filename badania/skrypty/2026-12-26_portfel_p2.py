from portfel_sim import *
u=U('d.pkl'); w=U('dw.pkl')
def F(a,t,j,typ):
    m=a['m'][t,j]; hi=m>=.5
    if typ=='chop': return False
    if typ=='panika': return hi and not a['dol'][t,j]
    if typ=='wystrzal': return bool(a['nad'][t,j]) and not a['dol'][t,j]
    if typ=='rsi2': return hi
    return True
def F2(a,t,j,typ): return typ!='wybicie' and F(a,t,j,typ)
def G(a,t,j,typ): return typ!='chop'
print('### wybór na treningu; test tylko do wglądu')
for nm,fl in (('obecny',None),('bez chop',G),('FILTRY',F),('FILTRY bez wybić',F2)):
    for K in (5,8,10):
        for l3 in (False,True):
            S,tr,i=u.run(K=K,filtr=fl,lim3=l3); stat(S,f'{nm}, K={K}{", lim−3%" if l3 else ""}',tr,i)
print('### filtry + rynek pod SMA200 = pół miejsc'); 
for fl,nm in ((F,'F'),(F2,'F2')):
    for K in (5,8): S,tr,i=u.run(K=K,filtr=fl,rynek=u.mup); stat(S,f'{nm} K={K} reżim',tr,i)
print('### pełny ranking zamiast TOP5 (top=20)')
for K in (8,10): S,tr,i=u.run(K=K,filtr=F,top=20); stat(S,f'F K={K} top20',tr,i)
print('### szeroka lista')
b=(1+w.ret.clip(-.3,.3).where(w.el.shift(1).fillna(False)).mean(axis=1).fillna(0)).cumprod(); stat(b[b.index>='2014'],'rynek 366 po równo')
for nm,fl in (('obecny',None),('FILTRY',F),('FILTRY bez wybić',F2)):
    for K in (5,8): S,tr,i=w.run(K=K,filtr=fl); stat(S,f'{nm} K={K}',tr,i)
