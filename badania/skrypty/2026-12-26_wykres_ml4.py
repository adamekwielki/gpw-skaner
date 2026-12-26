import sys,json; sys.path.insert(0,'/home/claude/gpw-repo')
import mlb; from mlb import *; from ocena_wykresu import cechy,ocen
def pack(u):
    F=cechy(u.O,u.H,u.L,u.C,u.V); el=u.el&(u.C.notna().cumsum()>=260); nm=list(F)
    return nm,el,np.nan_to_num(np.stack([F[k].where(el).rank(axis=1,pct=True).values for k in nm],-1)-.5)
nm,el1,Q=pack(u); print(len(nm),'cech')
S,co,Y,ya=walk(20,X=Q+.5)
s=U('d.pkl'); _,els,Qs=pack(s); i=s.idx.get_indexer(u.idx); 
yy=(s.C.shift(-20)/s.O.shift(-1)-1).where(els&~s.bad.rolling(20).max().shift(-20).fillna(0).astype(bool)); yy=yy.sub(yy.mean(axis=1),axis=0).clip(-.25,.25).values
o=[[] for _ in range(10)]
for t in range(0,len(s.idx),20):
    y0=s.idx[t].year
    if y0<2017: continue
    p=pd.Series(Qs[t]@co[y0-2017]).where(els.values[t]).rank(pct=True).values
    for a in range(10):
        k=(p>a/10)&(p<=(a+1)/10)&np.isfinite(yy[t]); 
        if k.sum(): o[a].append((y0,yy[t][k].mean()))
print('decyle rankingu wewnątrz listy skanera, 20 sesji nad średnią %:',[round(np.mean([x[1] for x in z])*100,2) for z in o])
for a in (0,9): z=pd.DataFrame(o[a]); g=z.groupby(0)[1].mean(); print(a+1,(g>0).sum(),'/',len(g),(z[z[0]>=2022][1].mean()*100).round(2))
ok=E_&np.isfinite(Y)&(np.arange(T)[:,None]>260); m=Ridge(1000).fit(Q[ok],Y[ok]); 
json.dump(dict(opis='Ridge(1000), cel: 20 sesji ponad średnią dnia, 366 spółek 2014–12.2026',wagi={k:round(float(c),6) for k,c in zip(nm,m.coef_)}),open('/home/claude/gpw-repo/model_wykresu.json','w'),ensure_ascii=False,indent=0)
D={c:pd.DataFrame({k:getattr(s,k[0])[c] for k in('Open','High','Low','Close','Volume')}).dropna().tail(500) for c in s.C}
R=ocen(D); z=pd.DataFrame(R).T.sort_values('pkt'); print(z.tail(8).drop(columns='uklad').to_string()); print(z.head(5).drop(columns='uklad').to_string()); print(z[z.uklad.notna()].to_string()); print(z.loc[[x for x in ('ASB','BMC','CBF') if x in z.index]].to_string())
