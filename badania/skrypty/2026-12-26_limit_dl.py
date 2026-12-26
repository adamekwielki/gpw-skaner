import yfinance as yf, pandas as pd, time, warnings; warnings.filterwarnings('ignore')
s=open('/home/claude/gpw-repo/skaner.py').read()
t=s[s.index('TICKERY = """')+13:].split('"""')[0].split()
fr=[]
for i in range(0,len(t),40):
    fr.append(yf.download([x+'.WA' for x in t[i:i+40]],start='2013-01-01',auto_adjust=True,progress=False,threads=True)); time.sleep(2)
d=pd.concat(fr,axis=1); d.to_pickle('d.pkl'); print(d['Close'].shape,d.index[-1], d['Close'].notna().any().sum())
