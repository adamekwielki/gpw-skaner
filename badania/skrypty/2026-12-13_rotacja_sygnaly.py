# Hipoteza 7 – czy ranga sektora (miara skanera: mediana 0,5·zwrot 21 + 0,5·zwrot 63 sesji) poprawia sygnał 📉 RSI2<5 nad SMA200?
# Kontrole: moment własny spółki (tercyle), placebo (losowe sektory), wynik per rok. Wyjście uproszczone: zamknięcie 10. sesji, koszt 0,4%.
import pickle, sys, numpy as np, pandas as pd, importlib.util
spec = importlib.util.spec_from_file_location("rot", "badania/skrypty/2026-12-13_rotacja.py"); rot = importlib.util.module_from_spec(spec)
_a = sys.argv; sys.argv = [_a[0], _a[1], "/dev/null"]; spec.loader.exec_module(rot)
C, O, P, V = rot.C, rot.O, rot.plyn, rot.V
d1 = C.pct_change(); g = d1.clip(lower=0); l = (-d1).clip(lower=0)
rsi2 = 100 - 100 / (1 + g.ewm(alpha=0.5, adjust=False).mean() / l.ewm(alpha=0.5, adjust=False).mean())
S = (rsi2 < 5) & (C > C.rolling(200).mean()) & P
fwd = C.shift(-10) / O.shift(-1) - 1 - rot.COST
los = fwd.where(P).mean(axis=1); m = rot.R["mix"]
def zbierz(SEK):
    sek = pd.Series(SEK); rows = []
    for d in C.index[260:-11]:
        if not S.loc[d].any(): continue
        p = P.loc[d]; ok = p[p].index.intersection(m.loc[d].dropna().index)
        if len(ok) < 30: continue
        s = sek[ok]; med = m.loc[d, ok].groupby(s).median(); cnt = s.value_counts(); med = med[cnt[med.index] >= 2]
        rk = med.rank(ascending=False); own = m.loc[d, ok].rank(pct=True)
        for t in S.columns[S.loc[d].fillna(False).values]:
            if t not in ok or SEK[t] not in rk.index or pd.isna(fwd.loc[d, t]): continue
            rows.append(dict(d=d, t=t, top=rk[SEK[t]] <= 3, own=own[t], r=fwd.loc[d, t] * 100, ex=(fwd.loc[d, t] - los.loc[d]) * 100))
    k = pd.DataFrame(rows); k["okres"] = np.where(k.d < "2022-01-01", "tr", "te"); return k
k = zbierz(rot.SEK)
k["own3"] = pd.cut(k.own, [0, 1/3, 2/3, 1], labels=["słaby", "średni", "mocny"])
print("== RSI2: TOP3 sektor vs reszta, w tercylach momentu własnego ==")
print(k.groupby(["own3", "top", "okres"], observed=True).agg(n=("r", "size"), sr=("r", "mean"), win=("r", lambda x: (x > 0).mean() * 100), prz=("ex", "mean")).round(2).to_string())
print("== RSI2: różnica przewagi TOP3 − reszta per rok ==")
y = k.groupby([k.d.dt.year, "top"]).ex.mean().unstack(); y["roznica"] = y[True] - y[False]
n = k.groupby([k.d.dt.year, "top"]).size().unstack()
print(pd.concat([y.round(2), n.add_prefix("n_")], axis=1).to_string()); print("lata z różnicą > 0:", (y.roznica > 0).sum(), "/", len(y))
q = k.groupby([k.d.dt.to_period("Q"), "top"]).ex.mean().unstack().dropna(); print("kwartały z różnicą > 0:", ((q[True] - q[False]) > 0).sum(), "/", len(q))
# różnica po odjęciu dni (przewaga liczona tylko w dniach, gdy były sygnały w obu grupach)
print("== Placebo: losowe sektory (20×), różnica przewagi TOP3 − reszta ==")
rng = np.random.default_rng(3); tk = list(rot.SEK); lab = list(rot.SEK.values()); wy = []
for i in range(20):
    kk = zbierz(dict(zip(tk, rng.permutation(lab))))
    wy.append([kk[(kk.okres == o) & kk.top].ex.mean() - kk[(kk.okres == o) & ~kk.top].ex.mean() for o in ("tr", "te")])
wy = np.array(wy)
real = [k[(k.okres == o) & k.top].ex.mean() - k[(k.okres == o) & ~k.top].ex.mean() for o in ("tr", "te")]
print(f"prawdziwe: tr {real[0]:+.2f} te {real[1]:+.2f} | placebo śr. tr {wy[:,0].mean():+.2f} (95%: {np.percentile(wy[:,0],95):+.2f}) te {wy[:,1].mean():+.2f} (95%: {np.percentile(wy[:,1],95):+.2f})")
print("== Odsetek transakcji tracących > 10% ==")
print(k.groupby(["top", "okres"]).r.apply(lambda x: (x < -10).mean() * 100).round(1).to_string())
