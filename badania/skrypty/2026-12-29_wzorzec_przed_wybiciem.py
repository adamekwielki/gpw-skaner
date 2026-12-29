import warnings; warnings.filterwarnings('ignore')
import pandas as pd,numpy as np,json
d=pd.read_pickle('nc.pkl'); O,H,L,C,V=[d[k].astype(float) for k in('Open','High','Low','Close','Volume')]; 
for x in(O,H,L,C,V): x.columns=[c[:-3] for c in x]
T={k[:-3]:v for k,v in json.load(open('nc.json')).items()}
dz=pd.Timestamp('2026-12-29'); full=C.index<dz; ob=C*V; m20=ob.rolling(20,min_periods=12).median(); m60=ob.rolling(60,min_periods=30).median(); r=C.pct_change(fill_method=None)
F=dict(m12=C.shift(1)/C.shift(250)-1,m5=C/C.shift(5)-1,m20=C/C.shift(20)-1,od52=C/H.rolling(250,min_periods=120).max()-1,s200=C/C.rolling(200,min_periods=120).mean()-1,s50=C/C.rolling(50,min_periods=40).mean()-1,szer=H.rolling(40).max()/L.rolling(40).min()-1,sucho=m20/m60,rv5=ob.rolling(5).mean()/m60,vol=r.rolling(60,min_periods=40).std(),zyje=(V>0).rolling(40).mean())
print('SEV'); print(pd.DataFrame({k:v['SEV'] for k,v in F.items()}).assign(c=C.SEV,m20=m20.SEV/1e3).tail(9).round(2).to_string())
el=(m20>=3e4)&(m20<=1.5e6)&(C>=.5)&(F['zyje']>=.9)&(r.abs().rolling(60).max()<1)
en=O.shift(-1).where(O.shift(-1)>0,C.shift(-1)); 
out={}
for h in(10,20,40): f=(C.ffill(limit=5).shift(-h)/en-1).clip(-.6,1.5).where(V.shift(-1)>0); out[h]=(f,f.sub(f.where(el).mean(axis=1),axis=0))
mx=(H.shift(-1)[::-1].rolling(20,min_periods=5).max()[::-1]/en-1)
def t(n,s,k=3):
    s=(s&el).fillna(False); s=s&~s.shift(1).rolling(10,min_periods=1).max().fillna(0).astype(bool)   # pierwszy dzień
    o=f'{n:<50s}'
    for a,b in(('2014','2020'),('2021','2026')):
        q=s[a:b]; m=q&full[:,None][C.index.slice_indexer(a,b)]; z=[out[h][1][a:b].where(m).stack().dropna() for h in(10,20,40)]; f=out[20][0][a:b].where(m).stack().dropna(); mm=mx[a:b].where(m).stack().dropna()
        o+=f' | n={len(f):4d} nadw 10/20/40: '+'/'.join(f'{x.mean()*100:+.1f}' for x in z)+f' śr20 {f.mean()*100:+.1f} med {f.median()*100:+.1f} wygr {(f>.01).mean()*100:.0f}% skok≥25%: {(mm>=.25).mean()*100:.0f}%'
    print(o)
B=(F['m12']>.5)&(F['s200']>0)
t('każda mała płynna (co 10 dni)',C>0)
t('A: rok >+50%, nad SMA200',B)
t('B: A + baza 40 s. <35%, do 25% od szczytu',B&(F['szer']<.35)&(F['od52']>-.25))
t('C: B + nie ruszyła (5s <8%)',B&(F['szer']<.35)&(F['od52']>-.25)&(F['m5'].abs()<.08))
t('D: C + obrót wysechł',B&(F['szer']<.35)&(F['od52']>-.25)&(F['m5'].abs()<.08)&(F['sucho']<.8))
bud=(F['rv5']>1.5)&(F['m5']>=.02)&(F['m5']<=.15)
t('E: B + budzi się (obrót 5 dni 1,5×, +2–15%)',B&(F['szer']<.35)&(F['od52']>-.25)&bud)
t('F: rok >+20%, baza <35%, budzi się',(F['m12']>.2)&(F['s200']>0)&(F['szer']<.35)&(F['od52']>-.25)&bud)
t('G: rok >+100%, baza <40%',(F['m12']>1)&(F['s200']>0)&(F['szer']<.40)&(F['od52']>-.30))
t('H: dzień +7–15% z obrotem 3×, rok>50%, baza',B&(F['szer'].shift(1)<.35)&(r>=.07)&(r<=.15)&(ob>3*m60.shift(1)))
t('I: SEV teraz: 5s >+25%, rok >50%',B&(F['m5']>.25)); t('J: szczyt 52t z obrotem 3×',(C>=H.shift(1).rolling(250,min_periods=120).max())&(ob>3*m60.shift(1)))
pd.to_pickle(dict(F=F,C=C,ob=ob,m20=m20,m60=m60,H=H,L=L,r=r,T=T,V=V,O=O),'pw.pkl')
