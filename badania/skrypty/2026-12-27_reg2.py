import pandas as pd,numpy as np
from swp import st
Z=pd.read_pickle('reg.pkl'); EU='Niemcy Francja Hiszpania Włochy Grecja Szwecja Norwegia Dania Finlandia Szwajcaria Holandia Belgia Austria W.Brytania'.split(); SA=['Brazylia','Chile','Meksyk']
def z(L,k): 
    D=pd.DataFrame({c:(Z[c]['B'] if k=='B' else Z[c]['O'][k]).pct_change() for c in L}).fillna(0); return D.mean(axis=1)
def pr(n,r):
    s=(1+r).cumprod(); a,b=st(s[:'2020']),st(s['2021':]); y=s.groupby(s.index.year).last(); y=y/y.shift(1).fillna(1)-1; print(f"{n:<44s} {a[0]:5.1f}/{a[1]:4.0f} | {b[0]:5.1f}/{b[1]:4.0f} | Sh {r.mean()/r.std()*16.1:.2f} lata+ {(y>0).sum()}/{len(y)} {(y*100).round(0).astype(int).tolist()}")
for n,L in (('EUROPA 14 krajów',EU),('AMERYKA ŁAC.',SA),('EUROPA+AM.ŁAC.',EU+SA),('+Turcja, RPA, Zatoka, Azja PW',EU+SA+['Turcja','RPA','Zatoka','Azja Płd.-Wsch.'])):
    print('##',n); B=z(L,'B'); pr('rynek',B); m=(z(L,'momentum 12m')+z(L,'momentum 6m'))/2; w=(z(L,'wybicie 3×, SMA100')+z(L,'wybicie 3×, SMA50'))/2
    pr('momentum 6+12m',m); pr('wybicia',w); pr('pół na pół',(m+w)/2); pr('mała zmienność',z(L,'mała zmienność'))
    f=(1+B).cumprod(); up=(f>f.rolling(200,min_periods=60).mean()).shift(1).fillna(True).astype(float); q=.5+.5*up; pr('pół na pół, połowa stawki gdy rynek↓',(m+w)/2*q-q.diff().abs().fillna(0)*.005)
    for c in ('2018','2020','2022'): x=(1+((m+w)/2)[c]).cumprod(); print('   ',c,'obs.',round((x/x.cummax()-1).min()*100),end='')
    print()
# wybór najlepszej taktyki dla kraju na treningu
sh=lambda r:r.mean()/r.std(); K=[k for k in Z['Niemcy']['O']]; ile=0; r1=[]; r2=[]
C=EU+SA
for c in C: 
    b=max(K,key=lambda k:sh(Z[c]['O'][k][:'2020'].pct_change().dropna())); r1.append(Z[c]['O'][b].pct_change()); ile+=st(Z[c]['O'][b]['2021':])[0]>st(Z[c]['B']['2021':])[0]
print('najlepsza z treningu bije rynek 21–26 w',ile,'/',len(C)); pr('portfel: najlepsza taktyka kraju',pd.concat(r1,axis=1).fillna(0).mean(axis=1))
