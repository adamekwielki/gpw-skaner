# Hipoteza 8 – dodatkowe: wyjście na otwarciu t+1 po dniach/latach, bez 2020/2022, losowy dzień (wszystkie spółki, te same wejście/wyjście)
import pickle, sys, numpy as np, pandas as pd
exec(open("badania/skrypty/2026-12-20_luka_paniki.py").read().split("def opis")[0])
SPL = pd.Timestamp("2022-01-01")
for thr in (-0.015, -0.01):
    for sg in (-0.04, -0.02):
        ev = gap.le(sg) & (mgap <= thr).values[:, None]
        for k in ("zamkn. t", "otw. t+1", "zamkn. t+1", "TP3%/10"):
            r = ex[k]; d1 = r.where(ev).mean(axis=1).dropna()
            rnd = r.where(gap.notna()).stack().mean()           # losowy dzień, losowa spółka
            nrm = r.where(gap.le(sg) & (mgap > -0.005).values[:, None]).stack().mean()
            tr_, te_ = d1[d1.index < SPL], d1[d1.index >= SPL]
            bez = d1[~d1.index.year.isin([2020, 2022])]
            print(f"rynek≤{thr*100:.1f} spółka≤{sg*100:.0f} {k:11s} dni {len(tr_)}/{len(te_)} | po dniach tr {tr_.mean()*100:5.2f} te {te_.mean()*100:5.2f} |"
                  f" dni>0 {(d1>0).mean()*100:3.0f}% | lata>0 {(d1.groupby(d1.index.year).mean()>0).sum()}/{d1.index.year.nunique()} | bez 2020/22 {bez.mean()*100:5.2f} |"
                  f" losowy dzień {rnd*100:5.2f} | ta luka w zwykły dzień {nrm*100:5.2f} | mediana dnia {d1.median()*100:5.2f} | najgorszy {d1.min()*100:6.2f}")
