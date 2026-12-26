from limit_lib import *
# 1) wariant: laczny zysk na wszystkich sygnalach (niewypelnione = 0), 2) wieksza kontrola: limit vs. kupno na zamknieciu t+1 tych samych dni
up=C>S200; A=(R2<5)&up; r5=C/C.shift(5)-1
D5=(ret<0).rolling(5).sum().eq(5)&(C>sma(C,100)); B=(R2<10)&up&(r5<=-.08); U=A|D5|B
for li in (None,.98,.97,.96): ev(f'wszystkie 3 reguly, rsi2-exit, lim {li}',U,'rsi2',7,None,li)
X=exits(U,'rsi2',7,None,.97); Y=exits(U,'rsi2',7,None,None)
print('suma zysku otwarcie',Y.r.sum().round(1),'limit',X.r.sum().round(1),'sygnalow',len(Y),'wejsc',len(X))
print('ost. 12 mies. limit:',X[idx[X.t.values]>='2025-12-23'].r.agg(['size','mean','median']).round(4).tolist(),(X[idx[X.t.values]>='2025-12-23'].r>0).mean().round(3),' otwarcie:',Y[idx[Y.t.values]>='2025-12-23'].r.agg(['size','mean','median']).round(4).tolist())
# kiedy caly rynek leci vs. sama spolka
mr=mret.values[X.t.values+1]; print('dzien wejscia rynek <-1%:',X.r[mr<-.01].agg(['size','mean']).round(4).tolist(),' rynek >=-0.3%:',X.r[mr>=-.003].agg(['size','mean']).round(4).tolist())
q=X.sort_values('t').groupby(idx[X.t.values].to_period('Q').astype(str)); 
qq=pd.Series(X.r.values,index=idx[X.t.values]).groupby(lambda z:(z.year,(z.month-1)//3)).mean(); print('kwartaly na plus',(qq>0).sum(),'/',len(qq))
