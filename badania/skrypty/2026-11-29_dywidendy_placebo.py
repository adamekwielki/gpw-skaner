# Kontrola dla "przed10": czy przewaga to efekt dywidendy, czy po prostu tych spółek (placebo: to samo okno 10 sesji przesunięte).
import sys, pickle, numpy as np, pandas as pd
P=pickle.load(open(sys.argv[1],"rb")); T=pd.read_pickle(sys.argv[2])
O,C,V,DV=P["Open"],P["Close"],P["Volume"],P["Dividends"]
C=C.where(V>0); O=O.where(V>0); COST=0.004
elig=((C*V).rolling(20,min_periods=10).median()>=200_000)&(C>=1)
idx=C.index; pos={d:i for i,d in enumerate(idx)}; Cv,Ov,Ev=C.values,O.values,elig.values
DVv=DV.fillna(0).values; col={c:i for i,c in enumerate(C.columns)}
def exc(j,a,b):  # otwarcie a → zamknięcie b, przewaga nad wszystkimi płynnymi
    if a<1 or b>=len(idx): return np.nan
    if DVv[a+1:b+1,j].sum()>0: return np.nan   # placebo nie może zawierać innej dywidendy
    x=Cv[b,j]/Ov[a,j]-1; m=Cv[b]/Ov[a]-1; m=np.nanmean(np.where(Ev[a-1],m,np.nan)); return (x-m)*100
res=[]
for _,r in T.iterrows():
    e=pos[r.date]; j=col[r.t]; d=dict(okres=r.okres,rok=r.rok,y=r.y,date=r.date)
    for lab,(a,b) in {"e-60→e-51":(e-60,e-51),"e-30→e-21":(e-30,e-21),"e-20→e-11":(e-20,e-11),"e-15→e-6":(e-15,e-6),
                      "e-10→e-1 (sygnał)":(e-10,e-1),"e-7→e-1":(e-7,e-1),"e-10→e-4":(e-10,e-4),"e+20→e+29":(e+20,e+29),"e+40→e+49":(e+40,e+49)}.items():
        d[lab]=exc(j,a,b)
    res.append(d)
R=pd.DataFrame(res); pd.set_option("display.width",250)
cols=[c for c in R.columns if "→" in c]
print("Średnia przewaga (pkt %) nad wszystkimi płynnymi spółkami w tym samym oknie:")
print(R.groupby("okres")[cols].mean().round(2).to_string())
print("\nMediana:"); print(R.groupby("okres")[cols].median().round(2).to_string())
print("\nStopa ≥3% / <3%:"); print(R.groupby([R.y>=3,"okres"])[cols].mean().round(2).to_string())
s="e-10→e-1 (sygnał)"
print("\nprzed10 – przewaga per rok:"); print(R.groupby("rok")[s].agg(["count","mean","median"]).round(2).T.to_string())
print("bez 2020:",R[R.rok!=2020].groupby("okres")[s].mean().round(2).to_dict())
print("obcięte 5%/95%:",R.groupby("okres")[s].apply(lambda x:x.clip(x.quantile(.05),x.quantile(.95)).mean()).round(2).to_dict())
q=R.groupby(R.date.dt.to_period("Q"))[s].agg(["mean","count"]); q=q[q["count"]>=5]
print("kwartały (≥5 zdarzeń) z przewagą>0:",(q["mean"]>0).sum(),"/",len(q), " trening:",(q[q.index.year<=2021]["mean"]>0).sum(),"/",(q.index.year<=2021).sum()," test:",(q[q.index.year>2021]["mean"]>0).sum(),"/",(q.index.year>2021).sum())
