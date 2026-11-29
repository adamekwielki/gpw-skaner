# Pobranie danych dziennych (surowe ceny, auto_adjust=False) + dywidend dla TICKERY. Wynik: pickle z O,H,L,C,V,DIV.
import sys, time, pickle, re, pandas as pd, yfinance as yf
src=open("skaner.py").read()
T=re.search(r'TICKERY = """(.*?)"""',src,re.S).group(1).split()
out=sys.argv[1]
frames=[]
for i in range(0,len(T),40):
    s=[t+".WA" for t in T[i:i+40]]
    d=yf.download(s,start="2012-01-01",actions=True,auto_adjust=False,progress=False,group_by="ticker",threads=True)
    frames.append(d); time.sleep(3)
D=pd.concat(frames,axis=1)
res={k:pd.DataFrame({t:D[t+".WA"][k] for t in T if t+".WA" in D.columns.get_level_values(0)}) for k in ("Open","High","Low","Close","Volume","Dividends")}
pickle.dump(res,open(out,"wb")); print({k:v.shape for k,v in res.items()}, (res["Dividends"]>0).sum().sum())
