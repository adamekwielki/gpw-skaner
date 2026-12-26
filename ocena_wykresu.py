"""Ocena wyglądu wykresu (1–10) i układy przed wybiciem. Badanie: badania/BADANIA.md, 26.12.2026.
Model liniowy: 46 cech kształtu wykresu, każda jako miejsce w rankingu płynnych spółek danego dnia; wagi w model_wykresu.json."""
import json
from pathlib import Path
import numpy as np
import pandas as pd


def _ew(x, n):
    return x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def _rsi(C, n):
    d = C.diff()
    return 100 - 100 / (1 + _ew(d.clip(lower=0), n) / _ew(-d.clip(upper=0), n).replace(0, 1e-9))


def cechy(O, H, L, C, V):
    F, lc = {}, np.log(C)
    r, pc = lc.diff(), C.shift(1)
    A = np.maximum(H - L, np.maximum((H - pc).abs(), (L - pc).abs())).rolling(14).mean()
    atr = A / C * 100
    for n in (1, 2, 3, 5, 10, 20, 40, 60, 120, 250):
        F[f"r{n}"] = lc - lc.shift(n)
    for n in (10, 20, 60, 120, 250):
        F[f"hi{n}"] = C / H.rolling(n).max() - 1
        F[f"lo{n}"] = C / L.rolling(n).min() - 1
    for n in (5, 10, 20, 40):
        F[f"rng{n}"] = H.rolling(n).max() / L.rolling(n).min() - 1
    F["zwez"], F["atr"], F["atrz"] = F["rng10"] / F["rng40"], atr, atr / atr.shift(20)
    for n in (20, 50, 200):
        F[f"sma{n}"] = C / C.rolling(n).mean() - 1
    s50 = C.rolling(50).mean()
    F["nach50"] = s50 / s50.shift(10) - 1
    vm = V.rolling(60).median()
    for n in (1, 3, 5, 20):
        F[f"v{n}"] = np.log((V.rolling(n).mean() + 1) / (vm + 1))
    F["vup"] = V.where(r > 0, 0).rolling(20).sum() / V.rolling(20).sum()
    F["vmax"] = np.log((V.rolling(20).max() + 1) / (vm + 1))
    F["ibs"] = (C - L) / (H - L).replace(0, np.nan)
    F["body"], F["knot"] = (C - O) / A, (np.minimum(O, C) - L) / A
    F["rsi2"], F["rsi14"] = _rsi(C, 2), _rsi(C, 14)
    F["prosta20"] = r.rolling(20).sum() / r.abs().rolling(20).sum()
    F["prosta60"] = r.rolling(60).sum() / r.abs().rolling(60).sum()
    F["dniw"] = (r > 0).astype(float).where(r.notna()).rolling(10).sum()
    F["obr"] = np.log((C * V).rolling(20).median() + 1)
    return F


GRUPY = {
    "trend": (("r60", "r120", "r250", "hi60", "hi120", "hi250", "lo60", "lo120", "lo250", "sma50", "sma200", "nach50", "prosta60", "r40"),
              "mocny trend blisko rocznego szczytu", "słaby trend, daleko od szczytu"),
    "spokoj": (("atr", "atrz", "rng5", "rng10", "rng20", "rng40", "zwez"), "spokojne, uporządkowane ruchy", "szarpany, nerwowy kurs"),
    "krotko": (("r1", "r2", "r3", "r5", "r10", "r20", "hi10", "hi20", "lo10", "lo20", "sma20", "rsi2", "rsi14", "ibs", "body", "knot", "dniw", "prosta20"),
               "ostatnio bez przegrzania", "świeżo po mocnym ruchu"),
    "wolumen": (("v1", "v3", "v5", "v20", "vup", "vmax", "obr"), "zdrowy wolumen", "wolumen nie pomaga"),
}


def uklad(H, L, C, V):
    """Układ na ostatniej świecy jednej spółki: trójkąt zwyżkujący albo ciasna baza pod oporem, lub świeże wybicie."""
    if len(C) < 200:
        return None
    h, l, c = H.values, L.values, C.values
    if not c[-1] > np.nanmean(c[-200:]):
        return None

    def opis(e):   # układ na świecach [e-40, e)
        R = np.nanmax(h[e - 40:e])
        test = sum(1 for k in range(e - 39, e) if h[k] >= R * .98 > h[k - 1])
        d1, d2, d3 = np.nanmin(l[e - 13:e]), np.nanmin(l[e - 26:e - 13]), np.nanmin(l[e - 39:e - 26])
        szer = R / np.nanmin(l[e - 40:e]) - 1
        if test >= 2 and d1 > d2 > d3:
            return R, f"trójkąt zwyżkujący: opór testowany {test}×, dołki coraz wyżej"
        if .05 <= szer < .15:   # poniżej 5% to zwykle spółka po wezwaniu
            return R, f"ciasna baza: 40 sesji w przedziale {szer * 100:.0f}%"
        return None

    n = len(c)
    vm = max(float(V.iloc[-21:-1].median()), 1)
    vr = float(V.iloc[-1] / vm)
    w = opis(n - 1)
    if w and c[-1] > w[0]:
        return dict(stan="wybicie", poziom=float(w[0]), opis=w[1], vr=vr, vm=vm)
    p = opis(n)
    if p and p[0] * .95 < c[-1] < p[0]:
        return dict(stan="przed", poziom=float(p[0]), opis=p[1], vr=vr, vm=vm)
    return None


def ocen(D, min_obrot=200_000):
    """D: {spółka: DataFrame OHLCV}. Zwraca {spółka: dict(ocena 1–10, pkt 0–1, plus, minus, uklad)}."""
    M = json.loads((Path(__file__).parent / "model_wykresu.json").read_text(encoding="utf-8"))["wagi"]
    ok = {t: d for t, d in D.items() if len(d) >= 260 and d["Close"].iloc[-1] >= 1 and (d["Close"] > 0).all()
          and (d["Close"] * d["Volume"]).tail(20).median() >= min_obrot}
    if len(ok) < 30:
        return {}
    P = {k: pd.concat({t: d[k] for t, d in ok.items()}, axis=1).sort_index() for k in ("Open", "High", "Low", "Close", "Volume")}
    F = cechy(*(P[k] for k in ("Open", "High", "Low", "Close", "Volume")))
    X = pd.DataFrame({k: v.ffill(limit=3).iloc[-1] for k, v in F.items()}).rank(pct=True).sub(.5).fillna(0)
    W = X.mul(pd.Series(M)[X.columns], axis=1)
    pk = W.sum(axis=1).rank(pct=True)
    G = pd.DataFrame({g: W[list(k)].sum(axis=1) for g, (k, _, _) in GRUPY.items()})
    G = G / G.abs().stack().median()
    out = {}
    for t in ok:
        g = G.loc[t]
        out[t] = dict(pkt=float(pk[t]), ocena=int(min(10, np.ceil(pk[t] * 10))),
                      plus=GRUPY[g.idxmax()][1] if g.max() > .3 else "", minus=GRUPY[g.idxmin()][2] if g.min() < -.3 else "",
                      uklad=uklad(ok[t]["High"], ok[t]["Low"], ok[t]["Close"], ok[t]["Volume"]))
    return out
