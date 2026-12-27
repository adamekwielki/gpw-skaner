"""Silnik sygnałów GPW dla bota na sucho – ten sam kod co w badaniach (portfel_sim.py)."""
import warnings; warnings.filterwarnings('ignore')
import pandas as pd, numpy as np
PRI=dict(panika=100,wystrzal=90,cofniecie=75,**{'5spadkow':70},wybicie=65,rsi2=60,chop=55)
WY=dict(panika=('tp',1.03,10),chop=('tp',1.03,10),wystrzal=('tp',1.02,10),cofniecie=('tp',1.03,10),**{'5spadkow':('r',0,7)},rsi2=('r',0,7),wybicie=('h',0,10))
def ew(x,n): return x.ewm(alpha=1/n,adjust=False,min_periods=n).mean()
def rsi(C,n): d=C.diff(); return 100-100/(1+ew(d.clip(lower=0),n)/ew(-d.clip(upper=0),n).replace(0,1e-9))
class U:
    def __init__(s,plik,tick=None):
        d=pd.read_pickle(plik) if isinstance(plik,str) else plik; f=lambda k:d[k].rename(columns=lambda c:c[:-3])
        s.O,s.H,s.L,s.C,s.V=[f(k).astype(float) for k in ('Open','High','Low','Close','Volume')]
        zle=(s.C<=0).any()|(s.L<=0).sum().gt(20); ok=[c for c in s.C if not zle[c]]; s.O,s.H,s.L,s.C,s.V=[x[ok] for x in (s.O,s.H,s.L,s.C,s.V)]
        if tick is not None: s.O,s.H,s.L,s.C,s.V=[x[[t for t in tick if t in x]] for x in (s.O,s.H,s.L,s.C,s.V)]
        O,H,L,C,V=s.O,s.H,s.L,s.C,s.V; s.idx=C.index; ret=C.pct_change(fill_method=None)
        s.bad=ret.abs()>.6
        s.el=C.notna()&(V>0)&((C*V).rolling(20,min_periods=15).median()>=2e5)&(C>=1)&(C.notna().cumsum()>=130)
        s.r2=rsi(C,2); s.s100=C.rolling(100).mean(); s.s200=C.rolling(200).mean()
        s.nad=C>s.s200; s.tr=s.nad.where(s.s200.notna(),C>s.s100)
        m=ret.clip(-.3,.3).where(s.el).mean(axis=1).fillna(0); s.mi=(1+m).cumprod(); s.mr=rsi(s.mi.to_frame('m'),2)['m']; s.mup=s.mi>s.mi.rolling(200).mean()
        pc=C.shift(1); TR=np.maximum(H-L,np.maximum((H-pc).abs(),(L-pc).abs())); s.atrz=TR.rolling(14).mean(); s.atr=s.atrz/C*100
        s.r5=(C/C.shift(5)-1)*100; h52=C.shift(1).rolling(250,min_periods=199).max(); s.od52=(C/h52-1)*100; s.sz=C>h52
        lo=C.rolling(250,min_periods=200).min().shift(1); s.dol=(C<lo).rolling(20,min_periods=1).max().fillna(0).astype(bool)
        s.m126=(C.shift(10)/C.shift(130)-1).where(s.el).rank(axis=1,pct=True)
        va=V.rolling(20).mean().shift(1); vm=V.rolling(20).median().shift(1); s.ret=ret
        spike=(ret>=.08)&(V>=2.5*va)&(va>0); krach=((ret<=-.10)&(V>=3*va)&(va>0)).rolling(3,min_periods=1).max().astype(bool)
        ch=100*np.log10(TR.rolling(14).sum()/(H.rolling(14).max()-L.rolling(14).min()))/np.log10(14)
        r14=rsi(C,14); st=100*(r14-r14.rolling(14).min())/(r14.rolling(14).max()-r14.rolling(14).min()); s.k1=st.rolling(3).mean()
        P=lambda x:np.repeat(x.values[:,None],C.shape[1],1)
        s.sig=dict(panika=(s.r5<=-10)&(P(s.mr)<10), cofniecie=(s.r2<10)&s.nad&(s.r5<=-8), wybicie=(C>C.shift(1).rolling(120).max())&(V>=1.5*vm)&s.nad,
          rsi2=(s.r2<5)&s.tr, chop=(ch.rolling(10).max()>60)&(ch<50)&s.tr&(P(s.mr)<30))
        s.sig['5spadkow']=(C.diff()<0).rolling(5).sum().eq(5)&(C>s.s100)
        s.sig['cofniecie']&=~s.sig['panika']; s.sig['rsi2']&=~(s.sig['panika']|s.sig['cofniecie']|s.sig['5spadkow']); s.sig['chop']&=~s.sig['panika']
        s.a={k:v.values for k,v in dict(o=O,h=H,l=L,c=C,r2=s.r2,atr=s.atr,atrz=s.atrz,el=s.el,dol=s.dol,m=s.m126,k1=s.k1,krach=krach,spike=spike,bad=s.bad,od52=s.od52,sz=s.sz,h52=h52,r5=s.r5,nad=s.nad).items()}
        s.sa={k:v.fillna(False).values.astype(bool) for k,v in s.sig.items()}
        s.kand()
    def kand(s):
        """kandydaci na każdy wieczór: (punkty, j, typ, limity|None, top?)"""
        a=s.a; T,N=a['c'].shape; s.K=[[] for _ in range(T)]
        last=np.full(N,-99)
        hist=[[] for _ in range(N)]
        for t in range(130,T):
            for j in np.flatnonzero(a['spike'][t]): last[j]=t
            for j in np.flatnonzero(a['el'][t]):
                if a['krach'][t,j] or a['spike'][t,j]: continue
                best=None; sp=last[j]; c=a['c'][t,j]
                if 0<t-sp<15:
                    Cs,Cp=a['c'][sp,j],a['c'][sp-1,j]; g=Cs-Cp; L6,L3=Cs-.618*g,Cs-.382*g
                    if not np.isfinite(Cp): pass
                    elif c<Cp-.5*a['atrz'][t,j]: continue
                    elif np.nanmin(a['l'][sp+1:t+1,j])>L6:
                        odl=(c/L6-1)*100; best=(90-min(30,max(0,odl-3)*3),'wystrzal',(None if np.nanmin(a['l'][sp+1:t+1,j])<=L3 else L3,L6),False)
                if best is None or True:
                    for typ in ('panika','cofniecie','5spadkow','wybicie','rsi2','chop'):
                        if s.sa[typ][t,j]:
                            if best and PRI[best[1]]>PRI[typ]: break
                            sl=(typ=='rsi2' and a['od52'][t,j]>-10) or (typ=='wybicie' and np.isfinite(a['h52'][t,j]) and not a['sz'][t,j])
                            best=(PRI[typ]-(18 if sl else 0)+(6 if typ=='rsi2' and not sl else 0),typ,None,sl); break
                if best is None: continue
                p,typ,lim,sl=best
                if a['dol'][t,j] and typ!='panika' or (typ=='wybicie' and a['atr'][t,j]>5): p-=8
                if a['k1'][t,j]>=80: p-=5
                s.K[t].append((p,j,typ,lim,not(sl or (typ in('chop','rsi2') and a['atr'][t,j]>5))))
            s.K[t].sort(key=lambda x:(-x[0],x[1]))
    def run(s,K=5,start='2014-01-01',end=None,lim3=False,filtr=None,typy=None,cost=.004,top=5,szok=0,seed=0,half=True,los=False,rynek=None):
        a=s.a; T=len(s.idx); t0=s.idx.searchsorted(pd.Timestamp(start)); t1=T if end is None else s.idx.searchsorted(pd.Timestamp(end))
        rng=np.random.default_rng(seed); cash=1.; pos=[]; eq=[]; tr=[]; inv=[]; lastc=np.full(a['c'].shape[1],np.nan); orders=[]
        for t in range(t0,t1):
            E=eq[-1] if eq else 1.
            # wejścia z zleceń z wczoraj
            for (j,typ,w,L) in orders:
                o=a['o'][t,j]
                if not np.isfinite(o): continue
                if L is None: e=o
                elif a['l'][t,j]<=L: e=min(o,L)
                else: continue
                kw=min(E*w/K,cash)
                if kw<=1e-9: continue
                cash-=kw; pos.append([j,typ,t,e,kw*(1-cost/2),w,L is not None])
            # wyjścia
            np.copyto(lastc,a['c'][t],where=np.isfinite(a['c'][t])); zost=[]
            for q in pos:
                j,typ,te,e,kw,w,isl=q; c=a['c'][t,j]; rd,tp,mx=WY[typ]; x=None
                if np.isfinite(c):
                    if a['bad'][t,j] and t>te: x=lastc[j] if False else c
                    if rd=='tp':
                        if t>te and a['o'][t,j]>=e*tp: x=a['o'][t,j]
                        elif a['h'][t,j]>=e*tp and (t>te or not isl): x=e*tp
                    elif rd=='r' and a['r2'][t,j]>70: x=c
                    if x is None and t-te+1>=mx: x=c
                    if szok and rng.random()<szok: x=e*.3        # sztuczne bankructwo
                if x is None: zost.append(q)
                else: cash+=kw*x/e*(1-cost/2); tr.append((s.idx[te],s.idx[t],s.C.columns[j],typ,x/e-1-cost,w))
            pos=zost; v=sum(q[4]*lastc[q[0]]/q[3] for q in pos); eq.append(cash+v); inv.append(v/(cash+v))
            # wieczór: nowe zlecenia
            orders=[]; wolne=K-sum(q[5] for q in pos); held={q[0] for q in pos}; n=0
            if rynek is not None and not rynek.iloc[t]: wolne-=K/2
            kk=[x for x in s.K[t] if x[4]]
            if los: el=np.flatnonzero(a['el'][t]); kk=[(0,int(rng.choice(el)),x[2],None if x[3] is None else None,True) for x in kk[:top]]
            for p,j,typ,lim,_ in kk[:top]:
                if typy and typ not in typy or j in held: continue
                if filtr and not filtr(a,t,j,typ): continue
                w=.5 if (half and a['atr'][t,j]>5) else 1.
                if wolne<w-1e-9: 
                    if wolne>=.5: w=.5
                    else: break
                wolne-=w; held.add(j)
                if lim: 
                    if lim[0]: orders+=[(j,typ,w/2,lim[0]),(j,typ,w/2,lim[1])]
                    else: orders.append((j,typ,w/2,lim[1]))
                elif lim3 and typ in('rsi2','5spadkow','cofniecie'): orders.append((j,typ,w,a['c'][t,j]*.97))
                else: orders.append((j,typ,w,None))
        S=pd.Series(eq,index=s.idx[t0:t1]); return S,pd.DataFrame(tr,columns=['we','wy','sp','typ','r','w']),float(np.mean(inv))
def stat(S,name='',tr=None,inv=None,pr=True):
    def g(x): return ((x.iloc[-1]/x.iloc[0])**(250/max(len(x)-1,1))-1)*100
    y=S.groupby(S.index.year).last(); yr=(y/y.shift(1).fillna(S.iloc[0])-1)*100; dd=(S/S.cummax()-1).min()*100
    r=dict(cagr=g(S),tr=g(S[S.index<'2022']) if (S.index<'2022').sum()>50 else np.nan,te=g(S[S.index>='2022']),dd=dd,najg=yr.min(),plus=f"{(yr>0).sum()}/{len(yr)}",sh=S.pct_change().mean()/S.pct_change().std()*250**.5)
    if pr:
        q='' if tr is None else f"| trans/rok {len(tr)/(len(S)/250):4.0f} win {(tr.r>0).mean()*100:3.0f}% śr {tr.r.mean()*100:+.2f}% zainw. {inv*100:3.0f}%"
        print(f"{name:<38s} rocznie {r['cagr']:5.1f}% (do 21: {r['tr']:5.1f} | od 22: {r['te']:5.1f}) obsun. {dd:6.1f}% najg.rok {yr.min():5.1f}% lata+ {r['plus']} Sh {r['sh']:.2f} {q}",flush=True)
    return r,yr

def w_planie(a,t,j,typ):
    """Filtry planu gry (docs/plan.html)."""
    hi=a['m'][t,j]>=.5
    if typ in('chop','wybicie'): return False
    if typ=='panika': return bool(hi and not a['dol'][t,j])
    if typ=='wystrzal': return bool(a['nad'][t,j]) and not a['dol'][t,j]
    return bool(hi) if typ=='rsi2' else True
def zlecenia(u,wolne,trzymane,K=5):
    """Zlecenia na następną sesję: (spółka, typ, waga, limit jako ułamek zamknięcia | None)."""
    a=u.a; t=len(u.idx)-1; O=[]; held=set(trzymane)
    if not bool(u.mup.iloc[t]): wolne-=K/2
    for p,j,typ,lim,_ in [x for x in u.K[t] if x[4]][:5]:
        s=u.C.columns[j]
        if s in held or not w_planie(a,t,j,typ): continue
        w=.5 if a['atr'][t,j]>5 else 1.
        if wolne<w-1e-9:
            if wolne<.5: break
            w=.5
        wolne-=w; held.add(s); c=a['c'][t,j]
        if lim: O+=[(s,typ,w/2,lim[0]/c),(s,typ,w/2,lim[1]/c)] if lim[0] else [(s,typ,w/2,lim[1]/c)]
        elif typ in('rsi2','5spadkow','cofniecie'): O.append((s,typ,w,.97))
        else: O.append((s,typ,w,None))
    return O
