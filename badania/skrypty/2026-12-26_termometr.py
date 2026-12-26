import warnings; warnings.filterwarnings('ignore')
from sim import *
import yfinance as yf
u=U('d.pkl'); C=u.C; el=u.el; idx=u.idx
x=yf.download(['^VIX','^GSPC','USDPLN=X','EEM','^TNX'],start='2012-06-01',auto_adjust=True,progress=False)['Close']; x.to_pickle('makro.pkl'); print(x.notna().sum().to_dict())
X=x.ffill().reindex(idx.union(x.index)).ffill().shift(1).reindex(idx)   # wiadome przed sesją t+1: zamkniecie USA z dnia t znane dopiero w nocy -> uzywamy t-1 (ostroznie)
r=u.ret.clip(-.3,.3).where(el.shift(1).fillna(False)).mean(axis=1).fillna(0); MI=(1+r).cumprod()
F=pd.DataFrame(index=idx)
F['rsi2']=rsi(MI.to_frame('m'),2)['m']; F['rsi14']=rsi(MI.to_frame('m'),14)['m']; F['d200']=(MI/MI.rolling(200).mean()-1)*100; F['d50']=(MI/MI.rolling(50).mean()-1)*100
F['szer50']=((C>C.rolling(50).mean())&el).sum(axis=1)/el.sum(axis=1)*100; F['szer200']=((C>u.s200)&el).sum(axis=1)/el.sum(axis=1)*100
F['r20']=(MI/MI.shift(20)-1)*100; F['r5']=(MI/MI.shift(5)-1)*100; F['zm']=r.rolling(20).std()*250**.5*100; F['dd']=(MI/MI.rolling(250,min_periods=100).max()-1)*100
F['vix']=X['^VIX']; F['vix5']=(X['^VIX']/X['^VIX'].shift(5)-1)*100; F['sp5']=(X['^GSPC']/X['^GSPC'].shift(5)-1)*100; F['spd200']=(X['^GSPC']/X['^GSPC'].rolling(200).mean()-1)*100
F['usd20']=(X['USDPLN=X']/X['USDPLN=X'].shift(20)-1)*100; F['wzrost_z_rzedu']=(r>0).groupby((r<=0).cumsum()).cumsum()
hl=(C>=C.rolling(250,min_periods=200).max()); ll=(C<=C.rolling(250,min_periods=200).min()); F['nowe_szczyty']=(hl&el).sum(axis=1)/el.sum(axis=1)*100; F['nowe_dolki']=(ll&el).sum(axis=1)/el.sum(axis=1)*100
Y={h:(MI.shift(-h)/MI-1)*100 for h in(5,10,20)}; mn=pd.concat([MI.shift(-k) for k in range(1,21)],axis=1).min(axis=1); Y['dd20']=(mn/MI-1)*100; Y['dd20'][-20:]=np.nan
ok=(idx>='2014-01-01'); 
def w(m,n):
    m=m&ok; o=[]
    for a in (idx<'2021',idx>='2021'):
        k=m&a&Y[20].notna().values; b=ok&a&Y[20].notna().values
        ep=(k&~pd.Series(k,index=idx).shift(1).rolling(10,min_periods=1).max().fillna(0).astype(bool)).sum()
        o.append(f"dni {k.sum():4d} ep {ep:3d} | 10s {Y[10][k].mean():+5.2f} ({Y[10][b].mean():+.2f}) | 20s {Y[20][k].mean():+5.2f} ({Y[20][b].mean():+.2f}) na minus {(Y[20][k]<0).mean()*100:3.0f}% ({(Y[20][b]<0).mean()*100:.0f}) | spadek>5%: {(Y['dd20'][k]<=-5).mean()*100:3.0f}% ({(Y['dd20'][b]<=-5).mean()*100:.0f})")
    print(f'{n:<34s}',' || '.join(o))
print('w nawiasie: zwykły dzień; lewa 2014–20, prawa 2021–26')
for n,m in (('RSI2 rynku>95',F.rsi2>95),('RSI2 rynku<10',F.rsi2<10),('RSI14>70',F.rsi14>70),('RSI14<30',F.rsi14<30),('8+ wzrostów z rzędu',F.wzrost_z_rzedu>=8),('rynek >15% nad SMA200',F.d200>15),('rynek pod SMA200',F.d200<0),('rynek >6% nad SMA50',F.d50>6),('szerokość: >80% nad SMA50',F.szer50>80),('szerokość: <20% nad SMA50',F.szer50<20),('<50% spółek nad SMA200',F.szer200<50),('nowe dołki >8% spółek',F.nowe_dolki>8),('nowe szczyty >12% spółek',F.nowe_szczyty>12),
 ('VIX>25',F.vix>25),('VIX>30',F.vix>30),('VIX<13',F.vix<13),('VIX +30% w 5 dni',F.vix5>30),('S&P −3% w 5 dni',F.sp5<-3),('S&P pod SMA200',F.spd200<0),('USD/PLN +3% w 20 dni',F.usd20>3),('USD/PLN −3% w 20 dni',F.usd20<-3),('zmienność rynku >20%',F.zm>20),('zmienność <8%',F.zm<8),('obsunięcie rynku 5–10%',(F.dd<-5)&(F.dd>-10)),('przy szczycie (<1%)',F.dd>-1)): w(m.values,n)
print('MIESIĄCE (śr. % rynku, ile lat na plus)'); mm=MI[MI.index>='2013-12-20'].resample('ME').last().pct_change().dropna()*100; print(mm.groupby(mm.index.month).agg(['mean','median',lambda z:f'{(z>0).sum()}/{len(z)}']).round(1).T.to_string())
fr=pd.Series(idx,index=idx); tr=[(d.weekday()==4 and 15<=d.day<=21 and d.month in(3,6,9,12)) for d in idx]; k=np.flatnonzero(tr); print('trzy wiedźmy: tydzień wygaśnięcia',round(np.mean([MI.iloc[i]/MI.iloc[i-5]-1 for i in k if i>300])*100,2),' tydzień po',round(np.mean([MI.iloc[min(i+5,len(MI)-1)]/MI.iloc[i]-1 for i in k if i>300])*100,2),' zwykły tydzień',round(MI.pct_change(5)[300:].mean()*100,2),len(k))
print(F.iloc[-1].round(1).to_dict()); F.to_pickle('F.pkl'); pd.to_pickle(Y,'Y.pkl'); MI.to_pickle('MI.pkl')
