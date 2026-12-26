import os; os.environ['DANE']='dw.pkl'
from plib import *
RK=pd.read_pickle('rk20.pkl').reindex(index=idx,columns=C.columns); el[:]=el&(idx>='2017-01-01')[:,None]; elig=elig&fx(pd.Series(idx>='2017-01-01',index=idx))
up=C>S200; R=H.rolling(40).max().shift(1); rng=lambda n,s=1:(H.rolling(n).max()/L.rolling(n).min()-1).shift(s)
tests=sum(((H.shift(k)>=R*.98)&(H.shift(k+1)<R*.98)).astype(int) for k in range(1,40)); lm=L.rolling(13).min(); hl=(lm.shift(1)>lm.shift(14))&(lm.shift(14)>lm.shift(27))
R0=H.rolling(40).max(); t0=sum(((H.shift(k)>=R0*.98)&(H.shift(k+1)<R0*.98)).astype(int) for k in range(0,39)); hl0=(lm>lm.shift(13))&(lm.shift(13)>lm.shift(26))
tri=(t0>=2)&hl0&(C>R0*.95)&(C<R0)&up; baza=(rng(40,0)<.15)&(C>R0*.95)&(C<R0)&up; us=tri|baza
brk=((tests>=2)&hl|(rng(40)<.15))&(C>R)&up
dwu=0
print('okres: TR=2017–21, TE=2022–26, spółki 366')
for N in (10,20):
    print('--- trzymanie',N)
    ev('ładny układ (trójkąt/baza <5% pod oporem)',us,'hold',N)
    for a,b in ((0,.5),(.5,.8),(.8,1.01),(.9,1.01)): ev(f'  układ + ocena wykresu {a}-{b}',us&(RK>=a)&(RK<b),'hold',N)
    ev('wybicie z układu',brk,'hold',N)
    for a,b in ((0,.5),(.5,.8),(.8,1.01)): ev(f'  wybicie + ocena {a}-{b}',brk&(RK>=a)&(RK<b),'hold',N)
    ev('  wybicie + ocena>.8 + wol>2x',brk&(RK>=.8)&(VR>2),'hold',N); ev('  wybicie + ocena>.8 + wol<1.5x',brk&(RK>=.8)&(VR<1.5),'hold',N)
    ev('sama ocena >.9 (świeżo)',(RK>=.9)&(RK.shift(1)<.9),'hold',N); ev('sama ocena <.1',(RK<.1),'hold',N)
# portfel: 10 najlepszych wykresów, wymiana co 20 sesji (4 transze co 5 sesji)
def port(mask,K=10,h=20,cost=.004,reż=None,lista=None):
    s=RK.where(elig&mask) ; Cc=C.ffill(); t0_=idx.searchsorted(pd.Timestamp('2017-01-10')); rr=Cc.pct_change(fill_method=None).clip(-.6,1).fillna(0).values
    W=np.zeros((4,C.shape[1])); eq=[1.]; prev=None; val=np.ones(4)/4; hold=[None]*4
    for t in range(t0_,len(idx)-1):
        tot=0
        for q in range(4):
            if hold[q] is not None: g=hold[q]*(1+rr[t]); val[q]+=0; new=g.sum()+cashq[q]; hold[q]=g; val[q]=new
        eq.append(val.sum())
        q=((t-t0_)//5)%4
        if (t-t0_)%5==0:
            top=s.iloc[t].dropna().nlargest(K).index; w=np.zeros(C.shape[1]); inv=1. if reż is None or reż.iloc[t] else .0
            for k in top: w[C.columns.get_loc(k)]=val[q]*inv/K
            old=hold[q] if hold[q] is not None else 0*w; val[q]-=np.abs(w-old).sum()*cost/2; w*=(val[q]*inv)/max(w.sum(),1e-9) if inv else 0; hold[q]=w; cashq[q]=val[q]-w.sum()
    return pd.Series(eq[1:],index=idx[t0_:len(idx)-1])
from sim import stat
cashq=np.zeros(4); b=MI[MI.index>='2017-01-10']; stat(b,'rynek 366 po równo')
al=elig|True; sk=[c[:-3] for c in pd.read_pickle('d.pkl')['Close'].columns]; ms=pd.DataFrame(np.repeat(np.isin(C.columns,sk)[None,:],len(idx),0),index=idx,columns=C.columns)
for nm,m,k in (('10 najlepszych wykresów',al,{}),('20 najlepszych',al,dict(K=20)),('10, tylko lista skanera',ms,{}),('10, gotówka gdy rynek<SMA200',al,dict(reż=MUP)),('10, obrót>1 mln',turn>1e6,{}),('10, koszt 0,8%',al,dict(cost=.008))):
    cashq=np.zeros(4); stat(port(m,**k),nm)
