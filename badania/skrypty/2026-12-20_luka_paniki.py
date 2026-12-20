# Hipoteza 8 – luka paniki na otwarciu: dzień, w którym średnia luka otwarcia płynnych spółek ≤ −1,5% (warianty −1,0%).
# Pytanie: o której kupować spółki z dużą luką w dół (≤ −4%, warianty ≤ −2% / wszystkie) i kiedy wychodzić.
# Część 1 – dzienne 2013–2026 (trening 2013–21 / test 2022–26): wejście na otwarciu t, wyjścia: zamknięcie t,
#   otwarcie t+1, zamknięcie t+1 / t+2 / t+5, limit +3% (High dzienne) najpóźniej 10 sesji.
# Część 2 – godzinowe (~01.2024–12.2026): wejścia otwarcie / zamknięcie świecy 9…15 / fixing, te same wyjścia.
# Porównania: (a) losowe = wszystkie płynne spółki kupione tego samego dnia tym samym sposobem,
#   (b) zwykły dzień = spółki z tą samą luką w dni bez paniki rynku (te same wejście/wyjście),
#   (c) dowolny dzień, wszystkie płynne spółki. Koszt 0,4% na transakcję. Uruchom: python ... dane.pkl
import pickle, sys, numpy as np, pandas as pd
COST = 0.004; SPLIT = pd.Timestamp("2022-01-01")
data = pickle.load(open(sys.argv[1], "rb"))
DD = {}
for t, d in data["d"].items():
    d = d.copy(); d.index = pd.to_datetime(d.index)
    if d.index.tz is not None: d.index = d.index.tz_localize(None)
    d = d[(d.Open > 0) & (d.Low > 0) & (d.Close > 0)]
    if len(d) > 300: DD[t] = d
idx = sorted(set().union(*[d.index for d in DD.values()]))
idx = pd.DatetimeIndex(idx)
def P(k): return pd.concat([DD[t][k].rename(t) for t in DD], axis=1).reindex(idx)
O, H, L, C, V = P("Open"), P("High"), P("Low"), P("Close"), P("Volume")
liq = (((C * V).rolling(20, min_periods=15).median() >= 200_000) & (C >= 1)).shift(1).fillna(False).astype(bool)
gap = O / C.shift(1) - 1
gap = gap.where(liq & (gap.abs() < 0.5))
mgap = gap.mean(axis=1)
# wyjścia od wejścia na otwarciu t
ex = {"zamkn. t": C / O, "otw. t+1": O.shift(-1) / O, "zamkn. t+1": C.shift(-1) / O,
      "zamkn. t+2": C.shift(-2) / O, "zamkn. t+5": C.shift(-5) / O}
# limit +3% od otwarcia t, najpóźniej zamknięcie t+9 (10 sesji z dniem wejścia)
tp = pd.DataFrame(np.nan, index=idx, columns=C.columns)
Hv, Cv, Ov = H.values, C.values, O.values
out = np.full(Cv.shape, np.nan)
for j in range(Cv.shape[1]):
    for i in range(len(idx) - 10):
        e = Ov[i, j]
        if not np.isfinite(e): continue
        lim = e * 1.03; r = np.nan
        for k in range(i, i + 10):
            if k > i and np.isfinite(Ov[k, j]) and Ov[k, j] >= lim: r = Ov[k, j] / e; break
            if np.isfinite(Hv[k, j]) and Hv[k, j] >= lim: r = 1.03; break
        if not np.isfinite(r): r = Cv[i + 9, j] / e
        out[i, j] = r
ex["TP3%/10"] = pd.DataFrame(out, index=idx, columns=C.columns)
ex = {k: (v - 1 - COST).where(gap.notna() & ((v - 1).abs() < 0.8)) for k, v in ex.items()}  # >80% = błąd danych

def opis(mask_days, sgap, nazwa):
    rows = []
    sel = gap.le(sgap) if sgap is not None else gap.notna()
    ev = sel & pd.DataFrame(np.repeat(mask_days.values[:, None], gap.shape[1], 1), index=idx, columns=gap.columns)
    norm = sel & ~pd.DataFrame(np.repeat((mgap <= -0.01).values[:, None], gap.shape[1], 1), index=idx, columns=gap.columns)
    for k, r in ex.items():
        a = r.where(ev); allday = r.where(gap.notna() & ev.any(axis=1).values[:, None])
        for nm, per in (("tr", idx < SPLIT), ("te", idx >= SPLIT)):
            x = a[per].stack().dropna(); b = allday[per].stack().dropna(); nn = r.where(norm)[per].stack().dropna(); anyd = r[per].stack().dropna()
            rows.append(dict(wariant=nazwa, wyjscie=k, okres=nm, n=len(x), dni=int(a[per].notna().any(axis=1).sum()),
                             sr=x.mean() * 100, win=(x > 0).mean() * 100, los_ten_dzien=b.mean() * 100,
                             zwykly_dzien=nn.mean() * 100, dowolny=anyd.mean() * 100))
    return rows

R = []
for thr in (-0.015, -0.01):
    md = mgap <= thr
    for sg in (-0.04, -0.02, None):
        R += opis(md, sg, f"rynek≤{thr*100:.1f}% spółka≤{'' if sg is None else round(sg*100)}{'wszystkie' if sg is None else '%'}")
R = pd.DataFrame(R)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
print("Dni z luką rynku ≤ −1,5%:", (mgap <= -0.015).sum(), " ≤ −1,0%:", (mgap <= -0.01).sum())
print(mgap[mgap <= -0.015].round(4).to_string())
print(R.round(2).to_string())

# per rok / kwartał dla głównego wariantu (rynek ≤ −1,5%, spółka ≤ −4%) – wynik po dniach (średnia spółek tego dnia)
for thr in (-0.015, -0.01):
    ev = gap.le(-0.04) & (mgap <= thr).values[:, None]
    for k in ("zamkn. t", "zamkn. t+1", "zamkn. t+2", "TP3%/10"):
        r = ex[k]; d1 = r.where(ev).mean(axis=1).dropna(); dl = r.where(gap.notna()).mean(axis=1).reindex(d1.index)
        pr = (d1 - dl)
        yrs = pr.groupby(pr.index.year).mean()
        print(f"\nrynek≤{thr*100}% spółka≤−4% | {k}: dni={len(d1)}, śr. po dniach {d1.mean()*100:.2f}%, przewaga nad tym dniem {pr.mean()*100:.2f} pkt,"
              f" dni z przewagą {(pr>0).mean()*100:.0f}%, lata z przewagą {(yrs>0).sum()}/{len(yrs)}, lata z wynikiem>0 {(d1.groupby(d1.index.year).mean()>0).sum()}/{len(yrs)}")
        if thr == -0.015 and k in ("zamkn. t", "zamkn. t+2"): print((pd.concat([d1, pr], axis=1) * 100).round(2).to_string())
pickle.dump(dict(gap=gap, mgap=mgap), open(sys.argv[1] + ".gap.pkl", "wb"))
