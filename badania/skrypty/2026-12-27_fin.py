exec(open('cechy_l.py').read())
kr=A['kr'][j]; p=r.predict(ZZ); cut=np.quantile(p[tr],[.6,.8]); XTBK='de fr gb es it nl be pt ch se no dk fi'.split()
for n,L in (('Polska',['pl']),('giełdy XTB bez PL',XTBK),('Niemcy',['de']),('Szwecja',['se']),('W.Brytania',['gb']),('Włochy',['it']),('USA',['us']),('EM IBKR','ro br mx sa my tw kr'.split()),('Azja+',['jp','hk','cn','sg'])):
    m=np.isin(kr,L); print(f'{n:18s}',' | '.join(f"{o}: wszystkie {y[m&w].mean()*100:+.1f}% (n={int((m&w).sum())}), górne 40% {y[m&w&(p>cut[0])].mean()*100:+.1f}%, górne 20% {y[m&w&(p>cut[1])].mean()*100:+.1f}% (n={int((m&w&(p>cut[1])).sum())})" for o,w in(('15–20',tr),('21–26',te))))
S3=(A['h250']>0)&(A['rv']>=3); kk=A['kr']; maska=lambda L:np.isin(kk,L)[None,:]
def rynek(L): c=np.isin(kk,L); x=pd.Series(np.nanmean(np.where(q[:,c],R[:,c],np.nan),axis=1),index=idx)['2015':].fillna(0); return (1+x).cumprod()
EMX='ro br mx sa my tw kr'.split()
for n,L in (('XTB zagranica',XTBK),('XTB + Polska',XTBK+['pl']),('świat bez USA',[x for x in SW if x!='us']),('IBKR EM+Azja+Kanada',EMX+['jp','hk','cn','sg','ca','il'])):
    pr('rynek '+n,rynek(L))
    for w in('s50','s100'): a,b=sim(A,S3&maska(L),wyj=w,rk='ridge'); pr(f'  wybicie {w} ridge',a,b)
# portfel łączony
W,b=sim(A,S3,wyj='s100',rk='ridge'); W2,b2=sim(A,S3,wyj='s50',rk='ridge'); W=(1+(W.pct_change().fillna(0)+W2.pct_change().fillna(0))/2).cumprod()
import pln_s
g=pln_s.S.pct_change().fillna(0); c=pd.read_pickle('x_c.pkl')[['BTC-USD','ETH-USD']]; rc=c.pct_change(fill_method=None); Zc=sum((c>c.rolling(L).mean()).astype(float) for L in(20,50,100,200))/4; pp=Zc.shift(1).fillna(0)/2; k=((pp*rc).sum(axis=1)-pp.diff().abs().sum(axis=1)*.0025); kc=(1+k).cumprod()
D=pd.DataFrame(dict(gpw=(1+g).cumprod(),swiat=W)).ffill(); D['krypto']=kc.reindex(D.index.union(kc.index)).ffill().reindex(D.index); D=D['2016':].pct_change().fillna(0); print('korelacje tyg.\n',(1+D).resample('W').prod().sub(1).corr().round(2).to_string())
for n,w in (('tylko GPW plan (ostrożny)',(1,0,0)),('tylko wybicia świat',(0,1,0)),('tylko krypto trend',(0,0,1)),('50% świat, 40% GPW, 10% krypto',(.4,.5,.1)),('40/40/20',(.4,.4,.2)),('33/33/33',(1/3,1/3,1/3))): x=(1+(D*np.array(w)).sum(axis=1)).cumprod(); pr(n,x); print('   ',((x.groupby(x.index.year).last()/x.groupby(x.index.year).last().shift(1).fillna(1)-1)*100).round(0).astype(int).to_dict())
