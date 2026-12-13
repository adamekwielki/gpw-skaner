# Pobieranie danych do hipotezy 7 (rotacja sektorowa): dzienne od 2012 (auto_adjust=True) dla TICKERY + spółek z mapy SEKTORY
import pickle, time, sys, pandas as pd, yfinance as yf
s=open("skaner.py").read(); TIC=s.split('TICKERY = """')[1].split('"""')[0].split()
ns={}; exec("SEKTORY="+s.split("SEKTORY = ")[1].split("\n}")[0]+"\n}",ns)
for l in ns["SEKTORY"].values():
    for t in l.split():
        if t not in TIC: TIC.append(t)
out={}
for i in range(0,len(TIC),40):
    ch=[t+".WA" for t in TIC[i:i+40]]
    for k in range(3):
        try: df=yf.download(ch,start="2012-01-01",auto_adjust=True,group_by="ticker",progress=False,threads=True); break
        except Exception as e: print("retry",e); time.sleep(10)
    for t in ch:
        try:
            d=df[t].dropna(subset=["Close"])
            if len(d)>50: out[t[:-3]]=d[["Open","High","Low","Close","Volume"]].astype(float)
        except Exception: pass
    time.sleep(3); print(i,len(out),flush=True)
pickle.dump(out,open(sys.argv[1],"wb"))
