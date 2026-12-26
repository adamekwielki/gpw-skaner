import warnings; warnings.filterwarnings('ignore')
import yfinance as yf,pandas as pd,numpy as np,time,os
I=dict(zip('^GSPC ^NDX ^RUT ^GDAXI ^MDAXI ^FCHI ^FTSE ^FTMC ^STOXX50E ^IBEX FTSEMIB.MI ^AEX ^BFX ^SSMI ^ATX ^OMX ^OMXC25 ^OMXH25 OBX.OL PSI20.LS GD.AT XU100.IS ^BVSP ^MXX ^IPSA ^MERV ^N225 ^HSI 000001.SS 399001.SZ ^KS11 ^KQ11 ^TWII ^BSESN ^NSEI ^JKSE ^KLSE ^STI ^SET.BK ^AXJO ^NZ50 ^TA125.TA ^TASI.SR ^CASE30 ^GSPTSE ^J203.JO'.split(),'USA Nasdaq Russell Niemcy MDAX Francja UK UK250 Stoxx50 Hiszpania Włochy Holandia Belgia Szwajcaria Austria Szwecja Dania Finlandia Norwegia Portugalia Grecja Turcja Brazylia Meksyk Chile Argentyna Japonia Hongkong Szanghaj Shenzhen Korea Kosdaq Tajwan IndieSX IndieN Indonezja Malezja Singapur Tajlandia Australia N.Zelandia Izrael Arabia Egipt Kanada RPA'.split()))
d=yf.download(list(I),start='2000-01-01',auto_adjust=True,progress=False); d.to_pickle('ind.pkl'); C=d['Close'].rename(columns=I); C=C[[c for c in C if C[c].notna().sum()>2000]]; print({c:str(C[c].first_valid_index())[:4] for c in C})
sp=C['USA'].dropna().pct_change()
rows=[]
for c in C:
    s=C[c].dropna(); s=s[(s.pct_change().abs()<.25)|s.pct_change().isna()]; r=s.pct_change(); ix=s.index; m=ix.to_period('M'); p=pd.Series(range(len(ix)),index=ix); fz=p-p.groupby(m).transform('min'); lz=p.groupby(m).transform('max')-p
    luka=pd.Series(ix,index=ix).diff().shift(-1).dt.days; pre=((luka>=4)|((luka>=2)&(ix.weekday<4)))
    E=(s-s.rolling(5).min()); r2=None; dl=s.diff(); e=lambda x:x.ewm(alpha=.5,adjust=False).mean(); r2=100-100/(1+e(dl.clip(lower=0))/e(-dl.clip(upper=0)).replace(0,1e-9))
    us=sp.reindex(ix.union(sp.index)).shift(1).reindex(ix) if c not in('USA','Nasdaq','Russell') else r.shift(1)
    Q={'przełom mies. (ost.+3)':(lz==0)|(fz<=2),'reszta miesiąca':~((lz==0)|(fz<=2)),'przed świętem':pre,'poniedziałek':ix.weekday==0,'piątek':ix.weekday==4,'dzień po wzroście':r.shift(1)>0,'dzień po spadku':r.shift(1)<0,'dzień po S&P>+1%':us>.01,'dzień po S&P<−1%':us<-.01,'RSI2<10, >SMA200':(r2.shift(1)<10)&(s>s.rolling(200).mean()).shift(1),'nad SMA200':(s>s.rolling(200).mean()).shift(1),'pod SMA200':(s<s.rolling(200).mean()).shift(1),'XI–IV':ix.month.isin([11,12,1,2,3,4]),'V–X':ix.month.isin([5,6,7,8,9,10])}
    for k,q in Q.items():
        q=pd.Series(np.asarray(q),index=ix).fillna(False).astype(bool)
        for o,a in(('00-13',ix<'2014'),('14-26',ix>='2014')):
            x=r[q&a]; 
            if len(x)>30: rows.append((c,k,o,x.mean()*1e4,x.mean()/x.std()*len(x)**.5,len(x)))
D=pd.DataFrame(rows,columns='c k o bp t n'.split()); D.to_pickle('indD.pkl'); g=D.groupby(['k','o']); print(pd.DataFrame(dict(bp=g.bp.mean(),med=g.bp.median(),plus=g.bp.apply(lambda v:(v>0).mean()*100),t=g.t.mean())).unstack().round(1).to_string())
P=D[D.o=='14-26'].pivot(index='c',columns='k',values='bp').round(0); print(P[['dzień po wzroście','dzień po spadku','dzień po S&P>+1%','dzień po S&P<−1%','przełom mies. (ost.+3)','reszta miesiąca','przed świętem']].to_string())
