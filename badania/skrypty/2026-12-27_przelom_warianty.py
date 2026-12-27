# Hipoteza 9 – warianty: niższy próg płynności, placebo "koniec miesiąca" (27. → 15. kolejnego), daty wejścia/wyjścia, t-stat.
import sys, importlib.util, numpy as np, pandas as pd
spec=importlib.util.spec_from_file_location("p","badania/skrypty/2026-12-27_przelom.py"); P=importlib.util.module_from_spec(spec)
sys.argv=[sys.argv[0],sys.argv[1]]; spec.loader.exec_module(P)
COLS=["rynek","male","duze","przegr","zwyc","male_przegr","zmienne"]
def tstat(s): s=s.dropna(); return s.mean()/(s.std(ddof=1)/np.sqrt(len(s))) if len(s)>2 else np.nan
def podsum(R,nm):
    R=R.copy(); R["male_m_duze"]=R.male-R.duze
    for per,sel in [("2001-12",R.index<=2012),("2013-25",R.index>=2013)]:
        S=R[sel]
        print(f"  {nm:28s} {per} lat={len(S):2d} "+" ".join(f"{c}={S[c].mean()*100:+.2f}({(S[c]>0).sum()}/{S[c].notna().sum()},t={tstat(S[c]):.1f})" for c in COLS+["male_m_duze"]))
# próg płynności niższy (50 tys. zł) – więcej spółek w starych latach
orig=P.okno
def okno_lim(lim):
    def f(t0,t1):
        rows=[]
        for t,x in P.prep.items():
            b=x[x.index<t0]
            if len(b)<260: continue
            d=b.iloc[-1]
            if not(d.obr>=lim and d.Close>=1): continue
            ins=x[(x.index>=t0)&(x.index<=t1)]
            if len(ins)<3: continue
            y0=b[b.index>=pd.Timestamp(t0.year,1,1)]
            rows.append(dict(spolka=t,r=ins.Close.iloc[-1]/ins.Open.iloc[0]-1-P.COST,obr=b.obr.iloc[-60:].median(),
                rytd=b.Close.iloc[-1]/y0.Close.iloc[0]-1 if len(y0)>150 else b.Close.iloc[-1]/b.Close.iloc[-250]-1,
                vol=b.Close.pct_change().iloc[-60:].std()))
        return pd.DataFrame(rows)
    return f
pd.set_option("display.width",250)
print("=== Okno 27.12->15.01 ===")
for lim in (200_000,50_000):
    P.okno=okno_lim(lim); podsum(P.raport(),f"prog {lim//1000} tys.")
P.okno=okno_lim(200_000)
print("=== Inne daty (próg 200 tys.) ===")
for st,sp in [((12,20),(1,15)),((12,31),(1,15)),((12,27),(1,8)),((12,27),(1,31)),((1,2),(1,15))]:
    if st==(1,2):
        out=[]
        for y in range(2001,2026):
            g=P.grupy(P.okno(pd.Timestamp(y+1,1,2),pd.Timestamp(y+1,1,15)))
            if g: g["rok"]=y; out.append(g)
        R=pd.DataFrame(out).set_index("rok")
    else: R=P.raport(st,sp)
    podsum(R,f"{st[1]}.{st[0]}->{sp[1]}.{sp[0]}")
print("=== Placebo koniec miesiąca: 27. -> 15. kolejnego miesiąca, miesiące I–XI ===")
out=[]
for y in range(2001,2026):
    for m in range(1,12):
        t0=pd.Timestamp(y,m,27); t1=pd.Timestamp(y,m+1,15)
        g=P.grupy(P.okno(t0,t1))
        if g: g["rok"]=y; g["mies"]=m; out.append(g)
Q=pd.DataFrame(out)
for per,sel in [("2001-12",Q.rok<=2012),("2013-25",Q.rok>=2013)]:
    S=Q[sel]; S=S.assign(male_m_duze=S.male-S.duze)
    print(f"  PLACEBO kon.mies. {per} okien={len(S)} "+" ".join(f"{c}={S[c].mean()*100:+.2f}({(S[c]>0).mean()*100:.0f}%)" for c in COLS+["male_m_duze"]))
# percentyl grudniowego wyniku "male" na tle 11 innych miesięcy, rok po roku
R=P.raport()
rank=[]
for y in R.index:
    s=Q[Q.rok==y].male.dropna()
    if len(s)>=8: rank.append((R.loc[y,"male"]>s).mean())
print("  grudzień 'male' – odsetek innych miesięcy tego roku, które pobił: śr.",np.mean(rank).round(2),"n lat",len(rank),"lat >= 0.5:",sum(r>=0.5 for r in rank))
Q.to_pickle(sys.argv[0]+".pkl") if False else None
