from limit_lib import *
up=C>S200; r5=C/C.shift(5)-1; r3=C/C.shift(3)-1
m126=(C.shift(10)/C.shift(130)-1).where(elig); rk=m126.rank(axis=1,pct=True)
A=(R2<5)&up; B=(R2<10)&up&(r5<=-.08); D5=(ret<0).rolling(5).sum().eq(5)&(C>sma(C,100))
print('--- placebo: limit bez sygnalu / zly sygnal')
ev('kazda plynna, lim -3% rsi2-exit',elig,'rsi2',7,None,.97)
ev('nad SMA200 bez RSI2, lim -3%',up,'rsi2',7,None,.97)
ev('nad SMA200, RSI2 40-60, lim -3%',up&(R2>40)&(R2<60),'rsi2',7,None,.97)
ev('RSI2<5 POD SMA200, lim -3%',(R2<5)&~up&S200.notna(),'rsi2',7,None,.97)
print('--- sasiednie poziomy RSI2<5 nad200')
for li in (.99,.985,.975,.965,.96,.94): ev(f'lim {li}',A,'rsi2',7,None,li)
print('--- 5 spadkow'); 
for li in (None,.98,.97,.96): ev(f'5 spadkow lim {li}',D5,'rsi2',7,None,li)
print('--- RSI2<10 nad200 (szerzej)')
for li in (None,.97,.96): ev(f'RSI2<10 lim {li}',(R2<10)&up,'rsi2',7,None,li)
print('--- z momentem top30% / bez');
for li in (None,.97):
    ev(f'RSI2<5 mom gora 30% lim {li}',A&(rk>.7),'rsi2',7,None,li); ev(f'RSI2<5 mom dol 50% lim {li}',A&(rk<.5),'rsi2',7,None,li)
print('--- wyjscia dla RSI2<5 lim -3%')
for k,N,tp in (('hold',3,None),('hold',5,None),('hold',10,None),('hold',10,1.03),('hold',10,1.05),('rsi2',10,None)): ev(f'{k}{N} tp{tp}',A,k,N,tp,.97)
print('--- jakosc danych: gdzie jest wypelnienie')
X=exits(A,'rsi2',7,None,.97); t1=X.t.values+1; j=X.j.values; P=c[X.t.values,j]*.97
X['luka']=o[t1,j]<=P; X['pen']=l[t1,j]/P-1; X['cl']=c[t1,j]/P-1; X['yr']=idx[X.t.values].year; X['vol']=V.values[t1,j]*c[t1,j]
print(X.groupby('luka').r.agg(['size','mean','median',lambda x:(x>0).mean()]).round(4))
print('przebicie limitu >0.5%:',X[X.pen<-.005].r.agg(['size','mean']).round(4).tolist(),' tylko dotkniecie:',X[X.pen>=-.005].r.agg(['size','mean']).round(4).tolist())
print('zamkniecie dnia wejscia vs limit (mediana,sr):',X.cl.median().round(4),X.cl.mean().round(4))
print(X.groupby('yr').r.agg(['size','mean',lambda x:(x>0).mean()]).round(3).T.to_string())
big=X.vol>X.vol.median(); print('obrot dnia wysoki/niski:',X[big].r.mean().round(4),X[~big].r.mean().round(4)); print('najgorsze:',X.r.nsmallest(6).round(3).tolist(),' bez 5% najlepszych:',X.r[X.r<X.r.quantile(.95)].mean().round(4))
print('skupienie: dni z wejsciem',X.t.nunique(),' wejsc w 10 najwiekszych dniach',X.groupby('t').size().nlargest(10).sum())
