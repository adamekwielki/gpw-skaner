from portfel_sim import *
u=U('d.pkl'); a=u.a; h=pd.read_pickle('h1.pkl'); hc={c[:-3]:pd.DataFrame({k:h[k][c] for k in('Open','High','Low','Close')}).dropna() for c in h['Close'].columns}
cols=list(u.C.columns); T=len(u.idx); start=u.idx.searchsorted(pd.Timestamp('2024-01-25')); out=[]
def F(t,j,typ):
    hi=a['m'][t,j]>=.5; nd=not a['dol'][t,j]
    return {'panika':hi and nd,'wystrzal':bool(a['nad'][t,j]) and nd,'rsi2':hi,'chop':False,'wybicie':False}.get(typ,True)
busy={}
days={t:x.index.normalize().tz_localize(None) for t,x in hc.items()}
for t in range(start,T-1):
    for p,j,typ,lim,ok in u.K[t]:
        s=cols[j]
        if not ok or not F(t,j,typ) or s not in hc or t<busy.get((s,typ),-1): continue
        x=hc[s]; dd=days[s]; D1=u.idx[t+1]; m=np.flatnonzero(dd==D1)
        if len(m)<4 or not np.isfinite(a['c'][t+1,j]): continue
        cl=x.Close.values; fac=cl[m[-1]]/a['c'][t+1,j]
        if not .2<fac<5: continue
        Ls=[L for L in lim if L] if lim else [a['c'][t,j]*.97 if typ in('cofniecie','rsi2','5spadkow') else None]
        for L in Ls:
            if L is None: k=m[0]; e=x.Open.values[k]
            else:
                L*=fac; z=[q for q in m if x.Low.values[q]<=L]
                if not z: continue
                k=z[0]; e=min(x.Open.values[k],L)
            last=np.flatnonzero(dd<=u.idx[min(T-1,t+10)])[-1]; rec=dict(d=D1,s=s,typ=typ,e=e,bar=k)
            n1=min(k+1,len(cl)-1); eod=[q for q in m if x.index[q].hour<=16][-1]
            rec['po1h']=cl[n1]/e-1 if n1<=m[-1] else cl[k]/e-1; rec['koniec dnia']=cl[max(eod,k)]/e-1
            d2=np.flatnonzero(dd>D1); rec['otw nast']=x.Open.values[d2[0]]/e-1 if len(d2) else np.nan
            d2=d2[dd[d2]==dd[d2[0]]] if len(d2) else d2; rec['zamk nast']=cl[d2[-1]]/e-1 if len(d2) else np.nan
            hi=x.High.values; op=x.Open.values
            for tp in (.01,.015,.02,.03,.05,.08):
                r=None
                for q in range(k,last+1):
                    if q>k and op[q]>=e*(1+tp): r=op[q]/e-1; break
                    if hi[q]>=e*(1+tp) and (q>k or (L is None)): r=tp; break
                rec[f'tp{tp*100:g}']=r if r is not None else cl[last]/e-1; rec[f'w{tp*100:g}']=r is not None
                if tp==.03: rec['godz3']=(q-k) if r is not None else np.nan
            # czy w ciagu ~2 pierwszych swiec byl zysk
            rec['max2h']=hi[k+1:k+3].max()/e-1 if k+2<len(hi) else np.nan
            # reguła mieszana: jesli po 1h zysk>=1% sprzedaj, inaczej tp3
            rec['mix']=rec['po1h'] if rec['po1h']>=.01 else rec['tp3']
            # sprzedaj na plusie po 1h, reszta tp3
            rec['mix0']=rec['po1h'] if rec['po1h']>0 else rec['tp3']
            out.append(rec); busy[(s,typ)]=t+3
X=pd.DataFrame(out); X.to_pickle('fast.pkl'); print(len(X),X.typ.value_counts().to_dict(),X.d.min().date())
K=['po1h','koniec dnia','otw nast','zamk nast','tp1','tp1.5','tp2','tp3','tp5','tp8','mix0','mix']
def tab(g): return pd.DataFrame({k:[g[k].mean()*100,g[k].median()*100,(g[k]>0).mean()*100,g[k].min()*100] for k in K},index=['śr','mediana','win','najg']).T.round(2)
print('RAZEM (bez kosztów)\n',tab(X).to_string())
for ty,g in X.groupby('typ'): print(ty,len(g)); print(tab(g)['śr win'.split()].T.to_string())
print('śr. wg roku'); print(X.groupby(X.d.dt.year)[['po1h','koniec dnia','tp1','tp2','tp3','tp5','mix0']].mean().mul(100).round(2)); print('mediana świec 1h do +3%:',X.godz3.median(),' +3% tego samego dnia:',(X.godz3<=6).mean().round(2))
