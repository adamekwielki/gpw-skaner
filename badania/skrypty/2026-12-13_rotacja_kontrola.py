# Hipoteza 7 – kontrole: (1) placebo – losowe „sektory” tej samej wielkości, (2) moment pojedynczych spółek (bez sektorów),
# (3) bez sektora prowadzącego (czy efekt to 1–2 sektory), (4) ranga sektora jako filtr sygnałów skanera (RSI2<5 nad SMA200, szczyt 52 tyg.+wolumen).
import pickle, sys, numpy as np, pandas as pd
sys.argv = [sys.argv[0], sys.argv[1], "/dev/null"]
import importlib.util
spec = importlib.util.spec_from_file_location("rot", "badania/skrypty/2026-12-13_rotacja.py"); rot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rot)
SEK0 = dict(rot.SEK)

def placebo(look, tryb, H, topn, n=40):
    rng = np.random.default_rng(7); wy = []
    tk = list(rot.C.columns); lab = [SEK0[t] for t in tk]
    for k in range(n):
        p = rng.permutation(lab); rot.SEK = dict(zip(tk, p))
        df = rot.symuluj(look, tryb, H, topn)
        tr = df[df.d < "2022-01-01"]; te = df[df.d >= "2022-01-01"]
        wy.append(((tr.sig - tr.los).mean() * 100, (te.sig - te.los).mean() * 100))
    rot.SEK = dict(SEK0); a = np.array(wy)
    print(f"PLACEBO {tryb} L={look} TOP{topn}: przewaga tr {a[:,0].mean():+.2f} (95%: {np.percentile(a[:,0],95):+.2f}) te {a[:,1].mean():+.2f} (95%: {np.percentile(a[:,1],95):+.2f})", flush=True)

def spolki(look, tryb, H, frac=0.2):
    # moment pojedynczych spółek: górne 20% płynnych spółek wg momentu
    rows = []
    for d in rot.okresy(tryb):
        i = rot.idx.get_loc(d)
        if i < 130 or i + H >= len(rot.idx) or d < pd.Timestamp("2013-01-01"): continue
        p = rot.plyn.loc[d]; m = rot.R[look].loc[d]; ok = p[p].index.intersection(m.dropna().index)
        if len(ok) < 30: continue
        r = (rot.C.iloc[i + H][ok] / rot.O.iloc[i + 1][ok] - 1 - rot.COST).dropna()
        top = m[r.index].sort_values(ascending=False).index[:max(3, int(len(r) * frac))]
        rows.append(dict(d=d, sig=r[top].mean(), los=r.mean()))
    df = pd.DataFrame(rows)
    for nm, g in (("tr", df[df.d < "2022-01-01"]), ("te", df[df.d >= "2022-01-01"])):
        ex = g.sig - g.los; print(f"  SPÓŁKI {tryb} L={look} top20% {nm}: przewaga {ex.mean()*100:+.2f} (t={ex.mean()/ex.std()*np.sqrt(len(ex)):+.1f})")

def koncentracja(df):
    rows = []
    for _, r in df.iterrows():
        for s in r.sektory.split("|"): rows.append(dict(sek=s, ex=(r.sig - r.los) * 100, te=r.d >= pd.Timestamp("2022-01-01")))
    k = pd.DataFrame(rows); print(k.groupby(["sek", "te"]).ex.agg(["count", "mean"]).round(2).unstack().to_string())

def bez_sektora(look, tryb, H, topn, wyklucz):
    for t, s in SEK0.items():
        if s in wyklucz: rot.SEK.pop(t, None)
    keep = [t for t in rot.C.columns if t in rot.SEK]
    C0, O0, P0, R0 = rot.C, rot.O, rot.plyn, rot.R
    rot.C, rot.O, rot.plyn = C0[keep], O0[keep], P0[keep]; rot.R = {k: v[keep] for k, v in R0.items()}
    rot.opis(rot.symuluj(look, tryb, H, topn), f"bez {','.join(wyklucz)[:20]} {tryb} L={look} TOP{topn}")
    rot.C, rot.O, rot.plyn, rot.R = C0, O0, P0, R0; rot.SEK = dict(SEK0)

def sygnaly():
    # ranga sektora (miara skanera „mix”) w dniu sygnału → wynik 10 sesji (otwarcie t+1 → zamknięcie t+10), przewaga nad wszystkimi płynnymi tego dnia
    C, O, P = rot.C, rot.O, rot.plyn
    d1 = C.pct_change(); g = d1.clip(lower=0); l = (-d1).clip(lower=0)
    rsi2 = 100 - 100 / (1 + g.ewm(alpha=0.5, adjust=False).mean() / l.ewm(alpha=0.5, adjust=False).mean())
    sma200 = C.rolling(200).mean(); hi252 = C.rolling(252).max()
    V = rot.V; volm = V.rolling(20).median()
    S_rsi = (rsi2 < 5) & (C > sma200) & P
    S_52 = (C >= hi252) & (C.shift(1) < hi252.shift(1)) & (V >= 1.5 * volm) & P
    fwd = C.shift(-10) / O.shift(-1) - 1 - rot.COST
    los = fwd.where(P).mean(axis=1)
    m = rot.R["mix"]; sek = pd.Series(rot.SEK)
    rows = []
    for d in C.index[260:-11]:
        p = P.loc[d]; ok = p[p].index.intersection(m.loc[d].dropna().index)
        if len(ok) < 30: continue
        s = sek[ok]; med = m.loc[d, ok].groupby(s).median(); cnt = s.value_counts(); med = med[cnt[med.index] >= 2]
        rk = med.rank(ascending=False); nsek = len(med)
        for nm, S in (("rsi2", S_rsi), ("szczyt52", S_52)):
            for t in S.columns[S.loc[d].fillna(False).values]:
                if t not in ok or SEK[t] not in rk.index or pd.isna(fwd.loc[d, t]): continue
                r = rk[SEK[t]]
                grp = "TOP3" if r <= 3 else ("DÓŁ3" if r > nsek - 3 else "środek")
                rows.append(dict(d=d, typ=nm, grp=grp, r=fwd.loc[d, t] * 100, ex=(fwd.loc[d, t] - los.loc[d]) * 100))
    k = pd.DataFrame(rows); k["okres"] = np.where(k.d < "2022-01-01", "tr", "te")
    print(k.groupby(["typ", "grp", "okres"]).agg(n=("r", "size"), sr=("r", "mean"), win=("r", lambda x: (x > 0).mean() * 100), prz=("ex", "mean")).round(2).to_string())

SEK = SEK0
if __name__ == "__main__":
    print("== Placebo (losowe sektory, 40 losowań) ==")
    for a in (("mix", "msc", 21, 3), (63, "msc", 21, 3), ("mix", "10", 10, 3), (63, "10", 10, 3), (63, "10", 10, 1)):
        placebo(*a, n=40 if a[1] == "msc" else 20)
    print("== Moment pojedynczych spółek ==")
    for a in (("mix", "msc", 21), (63, "msc", 21), ("mix", "10", 10), (63, "10", 10)): spolki(*a)
    print("== Koncentracja: msc mix TOP3 ==")
    koncentracja(rot.symuluj("mix", "msc", 21, 3))
    print("== Koncentracja: 10s 63 TOP3 ==")
    koncentracja(rot.symuluj(63, "10", 10, 3))
    print("== Sygnały skanera wg rangi sektora ==")
    sygnaly()
