src=open('tr2.py').read(); exec(src[:src.index("# czysty kurs")]); exec(src[src.index("def brk2"):src.index("for n,k in (('wybicie EM'")])
N=['us','jp','hk','au','ca','il','nz','sg','cn']
import gc
def jeden(r):
    A=zl([r],True); 
    if np.nansum(A['el'][-300])<15: print(NAZ[r],'za mało'); return
    B=ben(A); a,b=st(B[:'2020']),st(B['2021':]); s,t=brk2(A,A['br'],K=10); x,y=st(s[:'2020']),st(s['2021':]); rng=np.random.default_rng(1); L=[]
    for z in range(5):
        S=np.zeros_like(A['br'])
        for q in np.flatnonzero(((A['br']==1)&(A['el']==1)).any(axis=1)): c=np.flatnonzero((A['el'][q]==1)&(A['s100'][q]==1)); n=int(((A['br'][q]==1)&(A['el'][q]==1)).sum()); S[q,rng.choice(c,min(n,len(c)),replace=False)]=1
        g=brk2(A,S,K=10)[0]; L.append((st(g[:'2020'])[0],st(g['2021':])[0]))
    L=np.array(L); print(f"{NAZ[r]:<11s} spółek {int(np.nansum(A['el'][-300])):3d} | rynek {a[0]:5.1f} / {b[0]:5.1f} | WYBICIE {x[0]:5.1f} / {y[0]:5.1f} (obs. {x[1]:.0f}/{y[1]:.0f}) | losowe {L[:,0].mean():5.1f} / {L[:,1].mean():5.1f} | {len(t)/12:.0f}/rok śr {t.r.mean()*100:+.1f}%",flush=True); return A
for r in N: jeden(r); gc.collect()
A=zl(N,True); print('spółek',int(np.nansum(A['el'][-300]))); pr('9 nowych: rynek',ben(A))
for n,k in (('9 nowych: wybicie',{}),('zysk obcięty +100%',dict(cap=1.)),('60 sesji',dict(h=60)),('koszt 1%',dict(koszt=.01)),('bez Chin',dict(bez=('cn',)))): s,t=brk2(A,A['br'],**k); pr(n,s,f'śr {t.r.mean()*100:+.1f}% wygr {(t.r>0).mean()*100:.0f}%')
s,o=rank(A,score=lambda t:A['m12'][t]); pr('momentum top20',s)
