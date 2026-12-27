# Hipoteza 9 – przełom roku 27.12 → 15.01: małe spółki / przegrani roku po odjęciu rynku, lata 2001–2025.
# Wejście: otwarcie pierwszej sesji >= 27.12 (decyzja na zamknięciu poprzedniej), wyjście: zamknięcie ostatniej sesji <= 15.01. Koszt 0,4%.
# "Rynek" = równowagowa średnia płynnych spółek z tej samej listy w tym samym oknie. Placebo = to samo okno długości ~12 sesji w losowych terminach roku.
import sys, pickle, numpy as np, pandas as pd
D=pickle.load(open(sys.argv[1],"rb")); COST=0.004
W20=D.pop("WIG20.WA"); D.pop("^GSPC",None)
rng=np.random.default_rng(7)
prep={}
for t,x in D.items():
    x=x[(x.Close>0)&(x.Open>0)].copy()
    x["obr"]=(x.Close*x.Volume).rolling(20).median()
    prep[t]=x

def okno(t0,t1,start_mmdd=None):
    """dla każdej spółki: (wynik, cechy) przy wejściu na otwarciu pierwszej sesji >= t0, wyjściu na zamknięciu ostatniej <= t1"""
    rows=[]
    for t,x in prep.items():
        before=x[x.index<t0]
        if len(before)<260: continue
        d=before.iloc[-1]
        if not(d.obr>=200_000 and d.Close>=1): continue
        ins=x[(x.index>=t0)&(x.index<=t1)]
        if len(ins)<3: continue
        r=ins.Close.iloc[-1]/ins.Open.iloc[0]-1-COST
        # zwrot "roku": 250 sesji do decyzji (dla okna grudniowego ≈ od początku roku) i zwrot od 1.01
        r250=before.Close.iloc[-1]/before.Close.iloc[-250]-1
        y0=before[before.index>=pd.Timestamp(t0.year,1,1)]
        rytd=before.Close.iloc[-1]/y0.Close.iloc[0]-1 if len(y0)>150 else r250
        rows.append(dict(spolka=t,r=r,obr=before.obr.iloc[-60:].median(),rytd=rytd,
                         vol=before.Close.pct_change().iloc[-60:].std()))
    return pd.DataFrame(rows)

def grupy(df):
    if len(df)<10: return None
    m=df.r.mean()
    df=df.assign(nad=df.r-m)
    q=lambda s,p:s.quantile(p)
    res=dict(n=len(df),rynek=m)
    res["male"]=df[df.obr<=q(df.obr,1/3)].nad.mean()
    res["duze"]=df[df.obr>=q(df.obr,2/3)].nad.mean()
    res["przegr"]=df[df.rytd<=q(df.rytd,0.2)].nad.mean()
    res["zwyc"]=df[df.rytd>=q(df.rytd,0.8)].nad.mean()
    res["male_przegr"]=df[(df.obr<=q(df.obr,0.5))&(df.rytd<=q(df.rytd,0.3))].nad.mean()
    res["zmienne"]=df[df.vol>=q(df.vol,0.8)].nad.mean()
    res["przegr_abs"]=df[df.rytd<=q(df.rytd,0.2)].r.mean()
    res["n_przegr"]=(df.rytd<=q(df.rytd,0.2)).sum()
    return res

def wig_okno(t0,t1):
    w=W20[(W20.index>=t0)&(W20.index<=t1)]
    return w.Close.iloc[-1]/w.Open.iloc[0]-1 if len(w)>3 and w.Open.iloc[0]>0 else np.nan

def raport(start=(12,27),stop=(1,15),label=""):
    out=[]
    for y in range(2001,2026):
        t0=pd.Timestamp(y,*start); t1=pd.Timestamp(y+1,*stop)
        g=grupy(okno(t0,t1))
        if g: g["rok"]=y; g["wig20"]=wig_okno(t0,t1); out.append(g)
    R=pd.DataFrame(out).set_index("rok")
    return R

if __name__=="__main__":
    pd.set_option("display.width",220)
    R=raport()
    print("=== 27.12 -> 15.01, nadwyżka nad równowagową średnią (pkt %) ===")
    print((R.drop(columns=["n","n_przegr"])*100).round(2).assign(n=R.n,n_przegr=R.n_przegr).to_string())
    for nm,sel in [("2001-2012",R.index<=2012),("2005-2012",(R.index>=2005)&(R.index<=2012)),("2013-2025",R.index>=2013)]:
        S=R[sel]
        print(nm,"lat",len(S),{c:f"{S[c].mean()*100:+.2f} ({(S[c]>0).sum()}/{S[c].notna().sum()})" for c in ["rynek","wig20","male","duze","przegr","zwyc","male_przegr","zmienne","przegr_abs"]})
    R.to_pickle(sys.argv[2] if len(sys.argv)>2 else "przelom.pkl")
    # placebo: okna 19 dni kalendarzowych zaczynające się w losowe dni roku (poza 15.12-20.01)
    P=[]
    for y in range(2001,2026):
        for _ in range(6):
            while True:
                t0=pd.Timestamp(y,1,1)+pd.Timedelta(days=int(rng.integers(20,330)))
                if not (t0.month==12 and t0.day>=10): break
            g=grupy(okno(t0,t0+pd.Timedelta(days=19)))
            if g: g["rok"]=y; g["wig20"]=wig_okno(t0,t0+pd.Timedelta(days=19)); P.append(g)
    P=pd.DataFrame(P)
    for nm,sel in [("2001-2012",P.rok<=2012),("2005-2012",(P.rok>=2005)&(P.rok<=2012)),("2013-2025",P.rok>=2013)]:
        S=P[sel]
        print("PLACEBO",nm,"okien",len(S),{c:f"{S[c].mean()*100:+.2f} ({(S[c]>0).mean()*100:.0f}%)" for c in ["rynek","wig20","male","duze","przegr","zwyc","male_przegr","zmienne","przegr_abs"]})
    P.to_pickle((sys.argv[2] if len(sys.argv)>2 else "przelom.pkl")+".placebo")
