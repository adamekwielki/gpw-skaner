import re
src=open('tr2.py').read(); exec(src[:src.index("A=zl(EMK")]); exec(src[src.index("def brk2"):src.index("for n,k in (('wybicie EM'")])
A=pd.read_pickle('T_ROZW.pkl'); ok=('ro','br','mx','sa','my','tw','kr'); q=np.isin(A['kr'],ok); B={k:(v[:,q] if getattr(v,'ndim',0)==2 else v) for k,v in A.items()}; B['kr']=A['kr'][q]
pr('IBKR EM: rynek',ben(B))
for n,k in (('wybicie, IBKR EM',{}),('koszt 1%',dict(koszt=.01)),('zysk obcięty +100%',dict(cap=1.)),('max 5 na kraj',dict(maxkr=5))):
    s,t=brk2(B,B['br'],**k); pr(n,s,f'{len(t)/12:.0f}/rok śr {t.r.mean()*100:+.1f}% wygr {(t.r>0).mean()*100:.0f}%'); 
    if not k: y=s.groupby(s.index.year).last(); print(((y/y.shift(1).fillna(1)-1)*100).round(0).to_dict())
rng=np.random.default_rng(5); L=[]
for z in range(6):
    S=np.zeros_like(B['br'])
    for t in np.flatnonzero((B['br']==1).any(axis=1)): c=np.flatnonzero((B['el'][t]==1)&(B['s100'][t]==1)); n=int((B['br'][t]==1).sum()); S[t,rng.choice(c,min(n,len(c)),replace=False)]=1
    L.append(brk2(B,S)[0])
for s in L: pr('  losowe w trendzie',s)
