import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open('oki.py').read().replace("yf.download([t+'.WA' for t in T],start='2012-01-01',auto_adjust=True,progress=False); d.columns=pd.MultiIndex.from_tuples([(a,b[:-3]) for a,b in d.columns]); d.to_pickle('oki.pkl')","pd.read_pickle('oki.pkl')"))
rk=lambda g,k:g[k].rank(pct=True)
def wyn(g): return (rk(g,'vol')-rk(g,'m1')-rk(g,'od52'))
M['sc']=M.groupby('y',group_keys=False).apply(wyn)
for n in(4,6,8,10):
    b=M.sort_values('sc',ascending=False).groupby('y').head(n); z=b.groupby('y').agg(r=('r','mean'),x=('x','mean')); print(f'koszyk {n}: śr {z.r.mean()*100:+.1f}% nadw {z.x.mean()*100:+.1f}, na plus {(z.r>0).sum()}/14, >rynku {(z.x>0).sum()}/14, najgorszy {z.r.min()*100:.1f}%, bez najlepszego roku {z.r.drop(z.r.idxmax()).mean()*100:+.1f}% | pojedyncza spółka: zyskownych {(b.r>0).mean()*100:.0f}%, najgorsza {b.r.min()*100:.0f}%, mediana {b.r.median()*100:+.1f}%'); 
    if n==6: print((z*100).round(1).T.to_string())
# dziś
POZA='EAT ASB AST HUG GRX PCO ZAB KER MOL TMR MLK'.split(); a=C0.index[-1]; c=C0.loc[a]; r6=C0/C0.shift(120)-1
X=pd.DataFrame(dict(kurs=c,dzis=C.iloc[-1]/c-1 if C.index[-1]>=zy else np.nan,m1=c/C0.iloc[-21]-1,od52=c/C0.iloc[-250:].max()-1,vol=C0.pct_change(fill_method=None).iloc[-60:].std(),ob=(C0*V0).iloc[-60:].median(),ob20=(C0*V0).iloc[-20:].median(),s200=c/C0.iloc[-200:].mean()-1,rytd=c/C0[C0.index<'2026'].iloc[-1]-1,rsi2=rsi(C0,2).iloc[-1],r5=c/C0.iloc[-6]-1)); X=X[(X.ob20>=2e5)&(X.kurs>=1)]; print('ost. sesja',a.date(),'dzisiejsze dane:',C.index[-1].date(),'płynnych',len(X)); X['q']=X.ob.rank(pct=True); S=X[X.q<=.5].copy(); S['sc']=wyn(S); S=S[~S.index.isin(POZA)].sort_values('sc',ascending=False)
sp=json.load(open('/home/claude/gpw-repo/docs/spready.json')); f_=lambda t:sp.get(t) if not isinstance(sp.get(t),dict) else sp[t]
S['spread']=[str(f_(t))[:40] for t in S.index]; print((S.assign(**{k:S[k]*100 for k in('dzis','m1','od52','vol','s200','rytd','r5')},ob=S.ob/1e3)).round(1).head(20).to_string())
print('rynek dziś śr.',round(X.dzis.mean()*100,2), 'małe',round(S.dzis.mean()*100,2)); N='ALR ANR APT 1AT CDR CLN COG DVL ERB EUR FRO MGT MFO MUR ODL OND PXM TOA TEN UNI'.split(); print('Noble w połowie małych:',[(t,round(S.sc[t],2)) for t in N if t in S.index])
