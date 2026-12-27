# Przegląd tygodnia: statystyki na żywo z docs/dziennik_sygnalow.csv per reguła, plan / poza planem (przybliżenie bez oceny wykresu),
# wariant limitu −3% (tylko sesja t+1) dla rsi2 / 5spadkow / cofniecie.
import sys, pickle, numpy as np, pandas as pd
D=pickle.load(open(sys.argv[1],"rb")); COST=0.4
d=pd.read_csv("docs/dziennik_sygnalow.csv",parse_dates=["data_sygnalu","data_wejscia","data_wyjscia"])
z=d[d.status=="zamknieta"].copy()
def st(g): return pd.Series(dict(n=len(g),win=(g.wynik_proc>0).mean()*100,sr=g.wynik_proc.mean(),med=g.wynik_proc.median(),najg=g.wynik_proc.min()))
pd.set_option("display.width",200)
print("=== wszystkie zamknięte ==="); print(z.groupby("typ").apply(st).round(2)); print(st(z).round(2))
tyg=z[(z.data_wyjscia>="2026-12-19")]
print("=== zamknięte 21–24.12 ==="); print(tyg[["data_sygnalu","spolka","typ","cena_wejscia","cena_wyjscia","wynik_proc","dni"]].to_string()); print(st(tyg).round(2) if len(tyg) else "brak")
print("otwarte:",(d.status=="otwarta").sum(),"śr.",d[d.status=="otwarta"].wynik_proc.mean().round(2),"oczekuje",(d.status=="oczekuje").sum())
# moment 6 mies. (t-130..t-10) – górna połowa listy w dniu sygnału; dołek 52 tyg. w 20 sesjach; SMA200
C=pd.DataFrame({t:x.Close for t,x in D.items() if not t.startswith(("^","WIG"))})
mom=(C.shift(10)/C.shift(130)-1).rank(axis=1,pct=True)
low52=(C<=C.rolling(250,min_periods=200).min()).rolling(20).max()
s200=C.rolling(200).mean()
def plan(r):
    t,dt=r.spolka,r.data_sygnalu
    if t not in C or dt not in C.index: return "brak danych"
    if r.typ=="wybicie": return "wybicie (osobno)"
    if r.typ=="chop": return "poza"
    if r.typ in("panika","rsi2") and not(mom.at[dt,t]>=0.5): return "poza"
    if r.typ in("panika","wystrzal") and low52.at[dt,t]==1: return "poza"
    if r.typ=="wystrzal" and not(C.at[dt,t]>s200.at[dt,t]): return "poza"
    return "plan"
z["plan"]=z.apply(plan,axis=1)
print("=== plan / poza planem (przybliżenie, bez oceny wykresu) ==="); print(z.groupby("plan").apply(st).round(2))
print(z.groupby(["plan","typ"]).apply(st).round(2))
# limit −3%
rows=[]
for _,r in z[z.typ.isin(["rsi2","5spadkow","cofniecie"])].iterrows():
    x=D.get(r.spolka)
    if x is None or r.data_wejscia not in x.index: continue
    b=x.loc[r.data_wejscia]; L=0.97*r.kurs
    if b.Low<=L:
        e=min(b.Open,L); rows.append(dict(spolka=r.spolka,typ=r.typ,otw=r.wynik_proc,lim=(r.cena_wyjscia/e-1)*100-COST))
    else: rows.append(dict(spolka=r.spolka,typ=r.typ,otw=r.wynik_proc,lim=np.nan))
L=pd.DataFrame(rows)
print("=== limit -3% (t+1) ==="); print("sygnałów",len(L),"wypełnionych",L.lim.notna().sum())
f=L[L.lim.notna()]; print(f.to_string()); print("otwarcie (wszystkie): śr",L.otw.mean().round(2),"win",(L.otw>0).mean().round(2),"| wypełnione: otwarcie",f.otw.mean().round(2),"limit",f.lim.mean().round(2),"win",(f.lim>0).mean().round(2))
