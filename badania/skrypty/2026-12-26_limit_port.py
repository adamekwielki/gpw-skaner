from limit_lib import *
up=C>S200; r5=C/C.shift(5)-1; A=(R2<5)&up; B=(R2<10)&up&(r5<=-.08)
def port(S,kind,N,tp,lim,K=5,start='2013-06-01',name=''):
    X=exits(S,kind,N,tp,lim); X=X[idx[X.t.values]>=start]; X['r2']=r2[X.t.values,X.j.values]; X=X.sort_values(['t','r2'])
    # zlecenia: tylko K wolnych miejsc; przy limicie rezerwujemy miejsce zleceniem (wybor po RSI2 PRZED poznaniem wypelnienia)
    eq=1.; pos=[]; curve={}; ntr=0; Sg=S.fillna(False).values&el; T=len(idx); w=1/K
    Xk={(a,b):(k,r) for a,b,k,r in zip(X.t,X.j,X.k,X.r)}
    for t in range(np.searchsorted(idx,pd.Timestamp(start)),T-1):
        for q in [q for q in pos if q[0]<=t]: eq+=q[2]*q[1]; pos.remove(q)
        held={q[3] for q in pos}; cand=[j for j in np.flatnonzero(Sg[t]) if j not in held]; cand.sort(key=lambda j:r2[t,j])
        for j in cand[:K-len(pos)]:
            z=Xk.get((t,j))
            if z is None: continue
            pos.append((z[0],z[1],eq*w,j)); ntr+=1
        curve[idx[t]]=eq
    s=pd.Series(curve); y=len(s)/250; dd=(s/s.cummax()-1).min()
    a=s[s.index<'2022']; b=s[s.index>='2022']; g=lambda q:((q.iloc[-1]/q.iloc[0])**(250/len(q))-1)*100
    print(f'{name:<40s} CAGR {g(s):5.1f}% (13-21 {g(a):5.1f}%, 22-26 {g(b):5.1f}%) maxDD(zamkn.) {dd*100:5.1f}% transakcji/rok {ntr/y:.0f}')
for li in (None,.98,.97,.96): port(A,'rsi2',7,None,li,name=f'RSI2<5 lim {li}')
for li in (None,.98,.97,.96): port(B,'hold',10,1.03,li,name=f'cofniecie lim {li}')
m=MI[MI.index>='2013-06-01']; print('rynek rownowagowo CAGR',round(((m.iloc[-1]/m.iloc[0])**(250/len(m))-1)*100,1),'DD',round((m/m.cummax()-1).min()*100,1))
