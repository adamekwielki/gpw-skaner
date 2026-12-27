# Pobranie danych dziennych (max historia) dla TICKERY + WIG20 – hipoteza 9 (przełom roku)
import re, time, pickle, sys, yfinance as yf, pandas as pd
src=open("skaner.py").read()
tick=re.search(r'TICKERY = """(.*?)"""',src,re.S).group(1).split()
out=sys.argv[1] if len(sys.argv)>1 else "dzienne_max.pkl"
D={}
for i in range(0,len(tick),40):
    part=tick[i:i+40]
    df=yf.download([t+".WA" for t in part],period="max",interval="1d",auto_adjust=True,group_by="ticker",progress=False,threads=True)
    for t in part:
        try:
            x=df[t+".WA"].dropna(subset=["Close"])
            if len(x)>100: D[t]=x
        except KeyError: pass
    time.sleep(3)
for ix in ["WIG20.WA","^GSPC"]:
    x=yf.download(ix,period="max",auto_adjust=True,progress=False)
    if isinstance(x.columns,pd.MultiIndex): x.columns=x.columns.get_level_values(0)
    D[ix]=x.dropna(subset=["Close"])
print(len(tick),len(D),{k:str(v.index[0].date()) for k,v in list(D.items())[:10]})
pickle.dump(D,open(out,"wb"))
