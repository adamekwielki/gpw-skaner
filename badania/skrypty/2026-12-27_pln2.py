from pln import *
print('\n\n#### WARIANTY')
for seas in (False,True):
    U2.seas=seas; u=U2('pl_x.pkl'); print('==','dojrzałe' if seas else 'wszystkie')
    for n,ty in (('cofnięcie+rsi2+5sp',['cofniecie','rsi2','5spadkow']),('cofnięcie+rsi2',['cofniecie','rsi2']),('cofnięcie',['cofniecie']),('bez paniki',['cofniecie','rsi2','5spadkow','wystrzal']),('bez wystrzału',['cofniecie','rsi2','5spadkow','panika'])):
        S,tr,i=u.run(K=5,lim3=True,filtr=F2,typy=ty,start='2015-07-01'); stat(S,n,tr,i)
