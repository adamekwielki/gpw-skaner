# Koszyk obserwacyjny na przełom 2026/27: płynne spółki z dolnej 1/3 obrotu (60 sesji) i górnej 1/3 (do porównania).
import sys, pickle, pandas as pd
D=pickle.load(open(sys.argv[1],"rb"))
rows=[]
for t,x in D.items():
    if t.startswith(("^","WIG")): continue
    x=x[x.Close>0]; obr=(x.Close*x.Volume).rolling(20).median()
    if x.index[-1]<pd.Timestamp("2026-12-22") or not(obr.iloc[-1]>=200_000 and x.Close.iloc[-1]>=1): continue
    y0=x[x.index>=pd.Timestamp("2026-01-01")]
    rows.append(dict(spolka=t,kurs=round(x.Close.iloc[-1],2),obr60=(x.Close*x.Volume).iloc[-60:].median(),rytd=round((x.Close.iloc[-1]/y0.Close.iloc[0]-1)*100,1)))
R=pd.DataFrame(rows); q1,q2=R.obr60.quantile([1/3,2/3])
R["grupa"]=["male" if o<=q1 else "duze" if o>=q2 else "srodek" for o in R.obr60]
print(len(R),"płynnych; próg małych obrót60 <=",round(q1/1e3),"tys. zł")
for g in ["male","duze"]:
    s=R[R.grupa==g].sort_values("spolka"); print(g,len(s),", ".join(f"{a} {b}" for a,b in zip(s.spolka,s.kurs)))
R.to_csv(sys.argv[2],index=False)
