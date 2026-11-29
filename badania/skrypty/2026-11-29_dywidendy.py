# Hipoteza 5: zachowanie kursu przed dniem odcięcia dywidendy (ex-date z Yahoo) i po nim.
# Surowe ceny (auto_adjust=False). Koszt 0,4%/transakcję. Przewaga = wynik − średnia wszystkich płynnych spółek
# z tym samym oknem (losowe wejście, to samo wyjście). Trening 2013–2021, test 2022–2026.
import sys, pickle, numpy as np, pandas as pd
P=pickle.load(open(sys.argv[1],"rb"))
O,H,L,C,V,DV=(P[k] for k in ("Open","High","Low","Close","Volume","Dividends"))
COST=0.004; TAX=0.19
C=C.where(V>0); O=O.where(V>0); H=H.where(V>0)
turn=(C*V).rolling(20,min_periods=10).median()
elig=(turn>=200_000)&(C>=1)
idx=C.index; n=len(idx); cols=C.columns
Cv,Ov,Hv,Lv,DVv,Ev=C.values,O.values,H.values,L.values,DV.fillna(0).values,elig.values
def ret(a,ia,b,ib):  # macierz wyników: wejście a[ia], wyjście b[ib] (wszystkie spółki), np.nan gdy brak
    return b[ib]/a[ia]-1
rows=[]
for j,t in enumerate(cols):
    for e in np.where(DVv[:,j]>0)[0]:
        if e<25 or e+12>=n: continue
        cprev=Cv[e-1,j]
        if not np.isfinite(cprev) or not Ev[e-11,j]: continue
        y=DVv[e,j]/cprev
        if y>0.25: continue
        r=dict(t=t,date=idx[e],y=y*100)
        # wyrównanie: luka nocna w jednostkach stopy dywidendy na dniach e-1,e,e+1
        for k in (-1,0,1):
            r[f"gap{k}"]=(Ov[e+k,j]/Cv[e+k-1,j]-1)/y
        def W(ia,a,ib,b,divin=False):
            x=b[ib,j]/a[ia,j]-1+(DVv[e,j]*(1-TAX)/a[ia,j] if divin else 0)-COST
            m=(b[ib]/a[ia]-1); m=np.nanmean(np.where(Ev[ia-1]&np.isfinite(m),m,np.nan))-COST
            return x*100,(x-m)*100
        S={"przed10: otw. e-10 → zamk. e-1":(e-10,Ov,e-1,Cv,False),
           "przed5: otw. e-5 → zamk. e-1":(e-5,Ov,e-1,Cv,False),
           "przed3: otw. e-3 → zamk. e-1":(e-3,Ov,e-1,Cv,False),
           "capture: zamk. e-1 → otw. e (+dyw. netto)":(e-1,Cv,e,Ov,True),
           "capture: zamk. e-1 → zamk. e (+dyw. netto)":(e-1,Cv,e,Cv,True),
           "po5: otw. e → zamk. e+4":(e,Ov,e+4,Cv,False),
           "po10: otw. e → zamk. e+9":(e,Ov,e+9,Cv,False),
           "po10z: zamk. e → zamk. e+10":(e,Cv,e+10,Cv,False),
           "całość: otw. e-10 → zamk. e+9 (+dyw.)":(e-10,Ov,e+9,Cv,True)}
        for k,(ia,a,ib,b,dvin) in S.items():
            r[k],r["P|"+k]=W(ia,a,ib,b,dvin)
        # po ex: TP +3% na High, najpóźniej 10 sesji (wejście na otwarciu e)
        en=Ov[e,j]; tp=en*1.03; out=Cv[e+9,j]
        for d in range(e,e+10):
            if d>e and Ov[d,j]>=tp: out=Ov[d,j];break
            if Hv[d,j]>=tp: out=tp;break
        x=out/en-1-COST
        # losowe: wszystkie płynne spółki kupione na otwarciu e z tym samym wyjściem TP3/10
        eo=Ov[e]; ok=Ev[e-1]&np.isfinite(eo)

        rr=[]
        tpv=eo*1.03; done=np.zeros(len(cols),bool); res=Cv[e+9]/eo-1
        for d in range(e,e+10):
            hit=(~done)&(Hv[d]>=tpv); 
            if d>e: g=(~done)&(Ov[d]>=tpv); res=np.where(g,Ov[d]/eo-1,res); done|=g; hit&=~g
            res=np.where(hit,0.03,res); done|=hit
        m=np.nanmean(np.where(ok,res,np.nan))-COST
        r["po_tp3: otw. e, TP+3%/10 sesji"]=x*100; r["P|po_tp3: otw. e, TP+3%/10 sesji"]=(x-m)*100
        rows.append(r)
T=pd.DataFrame(rows); T["rok"]=T.date.dt.year; T["okres"]=np.where(T.rok<=2021,"trening","test")
T=T[T.rok>=2013]; T.to_pickle(sys.argv[2] if len(sys.argv)>2 else "/tmp/dyw.pkl")
print("zdarzeń:",len(T),"spółek:",T.t.nunique()," trening/test:",(T.okres=="trening").sum(),(T.okres=="test").sum())
print("mediana stopy dyw. %:",T.y.median().round(2))
print("\nWyrównanie dat (mediana luki nocnej / stopa dywidendy; prawdziwy dzień odcięcia ≈ −1):")
print(T[["gap-1","gap0","gap1"]].median().round(2).to_dict(), " udział gap0<−0,5:",(T.gap0<-0.5).mean().round(2))
strat=[c for c in T.columns if ":" in c and not c.startswith("P|")]
def tab(G,label):
    out=[]
    for s in strat:
        for ok,g in G.groupby("okres",sort=False):
            out.append(dict(strategia=s,okres=ok,n=len(g),win=(g[s]>0).mean()*100,sr=g[s].mean(),med=g[s].median(),
                            przewaga=g["P|"+s].mean(),strata10=(g[s]<-10).mean()*100))
        yr=G.groupby("rok")["P|"+s].mean(); out[-1]["lata_przew+"]=f"{(yr>0).sum()}/{len(yr)}"
        q=G.groupby(G.date.dt.to_period("Q"))["P|"+s].mean(); q=q[G.groupby(G.date.dt.to_period("Q")).size()>=5]
        out[-1]["kw_przew+"]=f"{(q>0).sum()}/{len(q)}"
    print(f"\n=== {label}"); print(pd.DataFrame(out).round(2).fillna("").to_string(index=False))
pd.set_option("display.width",250)
tab(T,"wszystkie dywidendy")
tab(T[T.y>=3],"stopa dywidendy ≥ 3%")
tab(T[T.y<3],"stopa dywidendy < 3%")
