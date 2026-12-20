# Hipoteza 8 – część godzinowa: o której kupować spółki z luką ≤ −4% (warianty ≤ −2%) w dzień, gdy średnia luka
# płynnych spółek ≤ −1,5% / −1,0% / −0,75%, i kiedy wychodzić. Dane: godzinowe yfinance (~01.2024–12.2026).
# Świeca „9” ma otwarcie = otwarcie dnia (99% zgodności) i mały wolumen, świeca „17” = fixing (zamknięcie dnia).
# Wejście „hH” = zamknięcie świecy H (≈ kurs o H+1:00). Wyjścia: zamknięcie t, otwarcie t+1, zamknięcie świecy 10 t+1
# (≈11:00), zamknięcie t+1, zamknięcie t+2. Koszt 0,4%. Porównanie: ta sama luka w zwykłe dni (rynek > −0,5%)
# oraz wszystkie płynne spółki tego samego dnia. Uruchom: python ... dane.pkl (po 2026-12-20_luka_paniki.py)
import pickle, sys, numpy as np, pandas as pd
COST = 0.004
data = pickle.load(open(sys.argv[1], "rb")); G = pickle.load(open(sys.argv[1] + ".gap.pkl", "rb"))
gap, mgap = G["gap"], G["mgap"]
rows = []
for t, h in data["h"].items():
    if t not in gap.columns: continue
    h = h.copy(); h.index = h.index.tz_convert("Europe/Warsaw").tz_localize(None); h = h[h.Close > 0]
    day = h.index.normalize(); hr = h.index.hour
    piv = h.Close.groupby([day, hr]).last().unstack()          # zamknięcie świecy H
    op = h[hr == 9].Open.groupby(day[hr == 9]).first()
    lo = h.Low.groupby(day).min()
    piv["open"] = op; piv["low"] = lo
    piv = piv.dropna(subset=["open", 17] if 17 in piv.columns else ["open"])
    days = piv.index
    g = gap[t].reindex(days); m = mgap.reindex(days)
    for i in range(len(days) - 2):
        if not np.isfinite(g.iloc[i]) or g.iloc[i] > -0.02: continue
        r = piv.iloc[i]; n1 = piv.iloc[i + 1]; n2 = piv.iloc[i + 2]
        ent = {"otwarcie": r["open"], **{f"h{H}": r.get(H, np.nan) for H in range(9, 17)}, "fixing": r.get(17, np.nan)}
        exits = {"zamkn. t": r.get(17), "otw. t+1": n1["open"], "11:00 t+1": n1.get(10), "zamkn. t+1": n1.get(17), "zamkn. t+2": n2.get(17)}
        for en, e in ent.items():
            for xn, xv in exits.items():
                if xn == "zamkn. t" and en == "fixing": continue
                if np.isfinite(e) and np.isfinite(xv) and e > 0:
                    rr = xv / e - 1
                    if abs(rr) < 0.8: rows.append((t, days[i], g.iloc[i], m.iloc[i], en, xn, rr - COST))
        # dołek dnia: o której świecy
        rows.append((t, days[i], g.iloc[i], m.iloc[i], "dolek_proc", "", r["low"] / r["open"] - 1))
D = pd.DataFrame(rows, columns=["tic", "date", "gap", "mgap", "wej", "wyj", "r"])
pd.set_option("display.width", 250)
for thr in (-0.015, -0.01, -0.0075):
    ev = D[(D.mgap <= thr)]; dni = sorted(ev.date.unique())
    print(f"\n=== rynek ≤ {thr*100:.2f}%: {len(dni)} dni: {[str(pd.Timestamp(d).date()) for d in dni]}")
    for sg in (-0.04, -0.02):
        e = ev[(ev.gap <= sg) & (ev.wej != "dolek_proc")]; nrm = D[(D.mgap > -0.005) & (D.gap <= sg) & (D.wej != "dolek_proc")]
        ntr = e[(e.wej == "otwarcie") & (e.wyj == "zamkn. t")].shape[0]
        # średnia po dniach (każdy dzień ta sama waga), potem średnia
        pd_ = e.groupby(["wej", "wyj", "date"]).r.mean().groupby(["wej", "wyj"]).mean().unstack() * 100
        pt = e.groupby(["wej", "wyj"]).r.mean().unstack() * 100
        pn = nrm.groupby(["wej", "wyj"]).r.mean().unstack() * 100
        order = ["otwarcie"] + [f"h{H}" for H in range(9, 17)] + ["fixing"]; cols = ["zamkn. t", "otw. t+1", "11:00 t+1", "zamkn. t+1", "zamkn. t+2"]
        print(f"-- spółka ≤ {sg*100:.0f}%: {ntr} transakcji (otwarcie). Średnia na transakcję [%]:")
        print(pt.reindex(order)[cols].round(2).to_string())
        print("   średnia po dniach [%]:"); print(pd_.reindex(order)[cols].round(2).to_string())
        print(f"   zwykłe dni (rynek > −0,5%), ta sama luka: n={nrm[(nrm.wej=='otwarcie')&(nrm.wyj=='zamkn. t')].shape[0]}"); print(pn.reindex(order)[cols].round(2).to_string())
        if sg == -0.04:
            # per dzień: otwarcie→zamkn. t+1 i h10→zamkn. t+1
            x = e[e.wyj.isin(["zamkn. t", "zamkn. t+1"]) & e.wej.isin(["otwarcie", "h10", "h12", "fixing"])]
            print((x.groupby(["date", "wej", "wyj"]).r.mean().unstack([1, 2]) * 100).round(2).to_string())
