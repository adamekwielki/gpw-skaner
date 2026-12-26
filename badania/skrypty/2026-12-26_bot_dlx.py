import yfinance as yf, pandas as pd, warnings, logging; warnings.filterwarnings('ignore'); logging.disable(50)
ix='^GSPC ^NDX ^DJI ^RUT ^GDAXI ^FTSE ^FCHI ^STOXX50E ^N225 ^AXJO ^HSI ^IBEX GC=F SI=F CL=F BZ=F NG=F HG=F EURUSD=X GBPUSD=X USDJPY=X AUDUSD=X USDCAD=X EURJPY=X GBPJPY=X USDCHF=X BTC-USD ETH-USD'.split()
st='AAPL AMZN BAC BABA GOOG GE META MSFT NFLX NVDA PFE RACE T TSLA V WMT ZM AIR.PA MC.PA ALV.DE BAYN.DE DBK.DE VOW3.DE IBE.MC XOM JPM KO DIS BA INTC AMD CSCO PG JNJ SAP.DE SIE.DE BMW.DE BAS.DE'.split()
for n,t in (('ix',ix),('st',st)):
    d=yf.download(t,start='2005-01-01',auto_adjust=True,progress=False,threads=True); d.to_pickle(f'x_{n}.pkl'); print(n,d['Close'].notna().sum().to_dict())
