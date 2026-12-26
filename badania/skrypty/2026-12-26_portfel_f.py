from portfel_sim import *
import sys
def trades(u,typ,lim3=False):
    """wszystkie sygnały reguły (bez portfela), jedna pozycja na spółkę"""
    a=u.a; T,N=a['c'].shape; out=[]; rd,tp,mx=WY[typ]; busy=np.full(N,-1)
    for t in range(200,T-1):
        for p,j,ty,lim,_ in u.K[t]:
            if ty!=typ or t<=busy[j]: continue
            legs=[x for x in (lim or (None,)) if lim is None or x]; r=[]
            for L in legs:
                if L is None and lim3: L=a['c'][t,j]*.97
                o=a['o'][t+1,j]
                if not np.isfinite(o): continue
                if L is None: e=o
                elif a['l'][t+1,j]<=L: e=min(o,L)
                else: continue
                x=None
                for k in range(t+1,min(T,t+1+mx)):
                    if not np.isfinite(a['c'][k,j]): continue
                    if rd=='tp' and k>t+1 and a['o'][k,j]>=e*tp: x=a['o'][k,j]
                    elif rd=='tp' and a['h'][k,j]>=e*tp and (k>t+1 or L is None): x=e*tp
                    elif rd=='r' and a['r2'][k,j]>70: x=a['c'][k,j]
                    elif k==t+mx: x=a['c'][k,j]
                    if x: break
                if x and not a['bad'][t+1:k+1,j].any(): r.append((x/e-1.004,k))
            if r:
                busy[j]=max(q[1] for q in r)
                out.append((u.idx[t],np.mean([q[0] for q in r]),a['m'][t,j],a['dol'][t,j],a['nad'][t,j],a['atr'][t,j],a['r5'][t,j],a['od52'][t,j],u.mup.iloc[t],u.mr.iloc[t],u.mi.iloc[t]/u.mi.iloc[max(0,t-20)]-1,j))
    return pd.DataFrame(out,columns='d r m dol nad atr r5 od52 mup mr m20 j'.split())
def op(x,n):
    q=lambda z:f"n={len(z):<5}win {(z.r>0).mean()*100:3.0f}% śr {z.r.mean()*100:+5.2f} <-10%:{(z.r<-.1).mean()*100:4.1f}%" if len(z)>9 else f"n={len(z)}"
    y=x.groupby(x.d.dt.year).r.mean(); print(f"  {n:<26s}| {q(x[x.d<'2022']):<48s}| {q(x[x.d>='2022']):<48s}| lata+ {(y>0).sum()}/{len(y)}",flush=True)
if __name__=='__main__':
    for plik,nm in (('d.pkl','LISTA SKANERA'),('dw.pkl','SZEROKA (366)')):
        u=U(plik); print('=====',nm,u.C.shape[1])
        for typ in PRI:
            x=trades(u,typ); print(typ); op(x,'wszystkie')
            for n,m in (('bez dołka 52t',~x.dol.astype(bool)),('z dołkiem 52t',x.dol.astype(bool)),('moment górna połowa',x.m>=.5),('moment dolna połowa',x.m<.5),('spółka nad SMA200',x.nad.astype(bool)),('pod SMA200',~x.nad.astype(bool)),('rynek nad SMA200',x.mup.astype(bool)),('rynek pod SMA200',~x.mup.astype(bool)),('ATR<=5',x.atr<=5),('ATR>5',x.atr>5)): 
                if nm[0]=='L' or n in('bez dołka 52t','moment górna połowa','rynek nad SMA200'): op(x[m],n)
