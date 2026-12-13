# Hipoteza 7 – rotacja sektorowa: czy najsilniejszy sektor z 1–3 miesięcy dalej wygrywa?
# Dane: badania/skrypty/2026-12-13_rotacja_dl.py (dzienne, auto_adjust=True). Mapa sektorów: SEKTORY ze skaner.py (dzisiejsza!).
# Co rebalans (koniec miesiąca albo co 10 sesji): moment sektora = mediana momentu płynnych spółek sektora (min. 2 spółki).
# Kupno wszystkich płynnych spółek z TOP-N sektorów na otwarciu t+1, sprzedaż na zamknięciu po H sesjach, koszt 0,4%.
# „Losowe” = wszystkie płynne spółki z mapy sektorów kupione tego samego dnia tak samo (to samo wyjście). Przewaga = różnica.
# Trening 2013–2021, test 2022–2026.
import pickle, sys, numpy as np, pandas as pd
D = pickle.load(open(sys.argv[1], "rb"))
s = open("skaner.py").read(); ns = {}; exec("SEKTORY=" + s.split("SEKTORY = ")[1].split("\n}")[0] + "\n}", ns)
SEK = {t: k for k, l in ns["SEKTORY"].items() for t in l.split()}
tk = [t for t in D if t in SEK]
C = pd.DataFrame({t: D[t]["Close"] for t in tk}).sort_index()
O = pd.DataFrame({t: D[t]["Open"] for t in tk}).reindex(C.index)
V = pd.DataFrame({t: D[t]["Volume"] for t in tk}).reindex(C.index)
C = C[C.index >= "2012-01-01"]; O = O.loc[C.index]; V = V.loc[C.index]
obrot = (C * V).rolling(20, min_periods=15).median()
plyn = (obrot >= 2e5) & (C >= 1)
R = {L: C / C.shift(L) - 1 for L in (5, 10, 21, 63, 126)}
R["mix"] = 0.5 * R[21] + 0.5 * R[63]          # dokładnie jak w skanerze
COST = 0.004
idx = C.index

def okresy(tryb):
    if tryb == "msc":   # ostatnia sesja miesiąca
        s = pd.Series(idx, index=idx); return list(s.groupby([idx.year, idx.month]).last().values)
    return list(idx[130::10])

def symuluj(look, tryb, H, topn, odwrot=False, min_n=2):
    rows = []
    for d in okresy(tryb):
        i = idx.get_loc(d)
        if i < 130 or i + H >= len(idx) or d < pd.Timestamp("2013-01-01"): continue
        p = plyn.loc[d]; m = R[look].loc[d]
        ok = p[p].index.intersection(m.dropna().index)
        if len(ok) < 30: continue
        sek = pd.Series({t: SEK[t] for t in ok})
        mom = m[ok].groupby(sek).median(); cnt = sek.value_counts()
        mom = mom[cnt[mom.index] >= min_n]
        if len(mom) < 8: continue
        rank = mom.sort_values(ascending=odwrot)
        wyb = set(rank.index[:topn])
        wej = O.iloc[i + 1][ok]; wyj = C.iloc[i + H][ok]
        r = (wyj / wej - 1 - COST).dropna()
        if len(r) < 20: continue
        rs = r.groupby(sek[r.index]).mean()          # wynik sektora (równe wagi spółek)
        rr = r[[t for t in r.index if SEK[t] in wyb]]
        if len(rr) == 0: continue
        rows.append(dict(d=d, n=len(rr), sig=rr.mean(), sig_sek=rs[list(wyb & set(rs.index))].mean(),
                         los=r.mean(), los_sek=rs.mean(), win=(rr > 0).mean(), sektory="|".join(rank.index[:topn])))
    return pd.DataFrame(rows)

def opis(df, nazwa):
    out = {}
    for okres, g in (("tr", df[df.d < "2022-01-01"]), ("te", df[df.d >= "2022-01-01"])):
        ex = g.sig - g.los; exs = g.sig_sek - g.los_sek
        out[okres] = (len(g), int(g.n.sum()), g.sig.mean() * 100, g.los.mean() * 100, ex.mean() * 100,
                      ex.mean() / ex.std() * np.sqrt(len(ex)) if len(ex) > 2 else np.nan, (ex > 0).mean() * 100, exs.mean() * 100)
    y = df.assign(ex=df.sig - df.los).groupby(df.d.dt.year).ex.mean()
    q = df.assign(ex=df.sig - df.los).groupby(df.d.dt.to_period("Q")).ex.mean()
    tr, te = out["tr"], out["te"]
    print(f"{nazwa:34s} TR okr={tr[0]:3d} tr={tr[1]:5d} wyn={tr[2]:+.2f}% los={tr[3]:+.2f}% prz={tr[4]:+.2f} (t={tr[5]:+.1f}, {tr[6]:.0f}% okr.) sek={tr[7]:+.2f} | "
          f"TE okr={te[0]:3d} tr={te[1]:5d} wyn={te[2]:+.2f}% los={te[3]:+.2f}% prz={te[4]:+.2f} (t={te[5]:+.1f}, {te[6]:.0f}% okr.) sek={te[7]:+.2f} | "
          f"lata+ {(y > 0).sum()}/{len(y)} kw+ {(q > 0).sum()}/{len(q)}", flush=True)
    return out, y, q

if __name__ == "__main__":
    wyn = {}
    print("== Miesięczny rebalans, trzymanie 21 sesji ==")
    for look in ("mix", 21, 63, 126):
        for topn in (1, 3):
            df = symuluj(look, "msc", 21, topn); wyn[("msc", look, topn)] = df
            opis(df, f"msc L={look} TOP{topn}")
        df = symuluj(look, "msc", 21, 3, odwrot=True); opis(df, f"msc L={look} DÓŁ3 (odwrócenie)")
    print("== Co 10 sesji, trzymanie 10 sesji (horyzont swingu) ==")
    for look in ("mix", 5, 10, 21, 63):
        for topn in (1, 3):
            df = symuluj(look, "10", 10, topn); wyn[("10", look, topn)] = df
            opis(df, f"10s L={look} TOP{topn}")
        df = symuluj(look, "10", 10, 3, odwrot=True); opis(df, f"10s L={look} DÓŁ3 (odwrócenie)")
    pickle.dump(wyn, open(sys.argv[2], "wb"))
