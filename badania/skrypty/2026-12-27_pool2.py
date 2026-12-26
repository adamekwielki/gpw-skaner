from pool import *
for f in ('EUROPA','ROZWIJ'):
    A=pd.read_pickle(f'A_{f}.pkl'); print('\n###',f,'odbicia: inny wybór')
    for mm in (None,.7):
        for pri in ('r5','mo'):
            for lim,h in ((.03,3),(.05,3),(.05,7)): op(f'lim {lim} h{h} mom≥{mm} wybór {pri} ×4',*sim(A,lim=lim,h=h,mno=4,mom=mm,pri=pri))
