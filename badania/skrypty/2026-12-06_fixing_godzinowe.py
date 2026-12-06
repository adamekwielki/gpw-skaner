# Hipoteza 6 – część godzinowa (730 dni yfinance). Pytanie praktyczne: czy da się rozpoznać 🔥 panikę / 🌀 CHOP
# o 16:00 (zamknięcie świecy 15:00) i kupić na fixingu zamknięcia, i czy to lepsze niż otwarcie t+1 lub 10:00 t+1.
# Sygnał 16:00: wszystkie wskaźniki liczone z kursem 16:00 jako dzisiejszym zamknięciem (rynek: indeks równowagowy
# z kursów 16:00, RSI2 aktualizowany o jeden krok). Wyjście: limit +3% od ceny zakupu (świece godzinowe),
# najpóźniej zamknięcie 10. sesji po dniu sygnału; koszt 0,4%. Trening < 2025-12-01, test ≥ 2025-12-01.
import pickle, sys, numpy as np, pandas as pd
sys.path.insert(0, "badania")
from wskazniki import rsi, chop, tr
COST = 0.004; TP = 1.03; N = 10; SPLIT = pd.Timestamp("2025-12-01")
data = pickle.load(open(sys.argv[1], "rb"))
H, DD = {}, {}
for t, h in data["h"].items():
    h = h.copy(); h.index = h.index.tz_convert("Europe/Warsaw").tz_localize(None); h = h[h.Close > 0]
    if len(h) > 500: H[t] = h
for t, d in data["d"].items():
    d = d.copy(); d.index = pd.to_datetime(d.index).tz_localize(None) if d.index.tz is not None else pd.to_datetime(d.index)
    DD[t] = d[(d.Open > 0) & (d.Low > 0)]
F = {}
for t, h in H.items():
    if t not in DD: continue
    day = h.index.normalize(); hr = h.index.hour
    b = h[hr <= 15]; g = b.groupby(b.index.normalize())
    x = DD[t].copy()
    x["p16"] = h[hr == 15].Close.groupby(day[hr == 15]).last().reindex(x.index)
    x["hi16"] = g.High.max().reindex(x.index); x["lo16"] = g.Low.min().reindex(x.index)
    x["p10"] = h[hr == 9].Close.groupby(day[hr == 9]).last().reindex(x.index)
    F[t] = x
# indeks równowagowy: zamknięcia i wersja „o 16:00”
liq = {t: ((x.Close * x.Volume).rolling(20).median() >= 200_000) for t, x in F.items()}
rc = pd.concat([x.Close.pct_change().where(liq[t]).rename(t) for t, x in F.items()], axis=1).sort_index()
r16 = pd.concat([(x.p16 / x.Close.shift(1) - 1).where(liq[t].shift(1, fill_value=False)).rename(t) for t, x in F.items()], axis=1).sort_index()
idx = (1 + rc.mean(axis=1).fillna(0)).cumprod(); ir2 = rsi(idx, 2)
dif = idx.diff(); a = 0.5
up = dif.clip(lower=0).ewm(alpha=a, adjust=False).mean(); dn = (-dif.clip(upper=0)).ewm(alpha=a, adjust=False).mean()
g16 = idx.shift(1) * (1 + r16.mean(axis=1)) - idx.shift(1)
up16 = up.shift(1) * (1 - a) + a * g16.clip(lower=0); dn16 = dn.shift(1) * (1 - a) + a * (-g16).clip(lower=0)
ir2_16 = 100 - 100 / (1 + up16 / dn16.replace(0, np.nan))
print("korelacja RSI2 rynku 16:00 vs zamknięcie:", round(ir2.corr(ir2_16), 3))

rows = []
for tic, x in F.items():
    hh = H[tic]; hday = hh.index.normalize()
    o, hi, c, v = (x[k].values for k in ("Open", "High", "Close", "Volume")); dates = x.index; n = len(c)
    turn = pd.Series(c * v).rolling(20).median().values
    s100 = pd.Series(c).rolling(100).mean().values; s200 = pd.Series(c).rolling(200).mean().values
    ch = chop(x).values; chmax = pd.Series(ch).rolling(10).max().values
    # CHOP o 16:00 (dzisiejsza świeca = 9:00–16:00)
    TR = tr(x).values; p16, hi16, lo16 = x.p16.values, x.hi16.values, x.lo16.values
    sumtr13 = pd.Series(TR).rolling(13).sum().shift(1).values
    mh13 = x.High.rolling(13).max().shift(1).values; ml13 = x.Low.rolling(13).min().shift(1).values
    pc = np.r_[np.nan, c[:-1]]
    tr16 = np.nanmax(np.c_[hi16 - lo16, np.abs(hi16 - pc), np.abs(lo16 - pc)], axis=1)
    ch16 = 100 * np.log10((sumtr13 + tr16) / (np.maximum(mh13, hi16) - np.minimum(ml13, lo16))) / np.log10(14)
    chmax16 = np.fmax(pd.Series(ch).rolling(9).max().shift(1).values, ch16)
    c5 = np.r_[[np.nan] * 5, c[:-5]]
    m_r2, m_r216 = ir2.reindex(dates).values, ir2_16.reindex(dates).values
    hstart = hh.index[0].normalize()
    for t in range(200, n - N - 1):
        if dates[t] < hstart + pd.Timedelta(days=3) or not (turn[t] >= 200_000 and c[t] >= 1) or not np.isfinite(p16[t]): continue
        trend = c[t] > s200[t] if np.isfinite(s200[t]) else c[t] > s100[t]
        trend16 = p16[t] > s200[t - 1] if np.isfinite(s200[t - 1]) else p16[t] > s100[t - 1]
        pan = m_r2[t] < 10 and c[t] / c5[t] - 1 <= -0.10
        pan16 = m_r216[t] < 10 and p16[t] / c5[t] - 1 <= -0.10
        chp = (not pan) and chmax[t] > 60 and ch[t] < 50 and trend and m_r2[t] < 30
        chp16 = (not pan16) and chmax16[t] > 60 and ch16[t] < 50 and trend16 and m_r216[t] < 30
        # ścieżka godzinowa od t+1 do t+N
        seg = hh[(hday > dates[t]) & (hday <= dates[t + N])]
        if len(seg) < 20 or seg.index[0].normalize() != dates[t + 1]: continue
        so, sh, sc = seg.Open.values, seg.High.values, seg.Close.values
        first = seg.index.normalize() == dates[t + 1]
        res = {}
        for nm, e, i0 in (("fx", c[t], 0), ("op", o[t + 1], 0), ("h10", x.p10.values[t + 1], int((seg.index.hour[first] <= 9).sum()))):
            if not np.isfinite(e): res[nm] = np.nan; continue
            tp = e * TP; out = None
            for i in range(i0, len(seg)):
                if (i > 0 or nm == "fx") and so[i] >= tp: out = so[i]; break
                if sh[i] >= tp: out = tp; break
            res[nm] = (out if out is not None else c[t + N]) / e - 1 - COST
        rows.append(dict(tic=tic, date=dates[t], pan=pan, pan16=pan16, chp=chp, chp16=chp16, **res,
                         r2=m_r2[t], r216=m_r216[t]))
A = pd.DataFrame(rows)
for k in ("fx", "op", "h10"): A["m_" + k] = A.groupby("date")[k].transform("mean")
A["okres"] = np.where(A.date < SPLIT, "trening", "test"); A["kw"] = A.date.dt.to_period("Q").astype(str)
pd.set_option("display.width", 250)
print("spółek", A.tic.nunique(), "spółko-dni", len(A), A.date.min().date(), A.date.max().date())
for a_, b_ in (("pan", "pan16"), ("chp", "chp16")):
    print(f"{a_}: zamknięcie {A[a_].sum()}, 16:00 {A[b_].sum()}, oba {(A[a_] & A[b_]).sum()}")


def jedna(S):
    keep, last = [], {}
    for i, r in S.sort_values("date").iterrows():
        if r.tic in last and r.date <= last[r.tic]: continue
        keep.append(i); last[r.tic] = r.date + pd.tseries.offsets.BDay(14)
    return S.loc[keep]


out = []
for lab, mask in (("PANIKA zamkn.", "pan"), ("PANIKA 16:00", "pan16"), ("CHOP zamkn.", "chp"), ("CHOP 16:00", "chp16"), ("LOSOWE", None)):
    S = A if mask is None else jedna(A[A[mask]])
    for okr in ("trening", "test", "razem"):
        s = S if okr == "razem" else S[S.okres == okr]
        if not len(s): continue
        d = dict(war=lab, okres=okr, n=len(s), dni=s.date.nunique())
        for k in ("fx", "op", "h10"):
            d["win_" + k] = (s[k] > 0).mean() * 100; d["sr_" + k] = s[k].mean() * 100; d["prz_" + k] = (s[k] - s["m_" + k]).mean() * 100
        d["fx-op"] = (s.fx - s.op).mean() * 100; d["h10-op"] = (s.h10 - s.op).mean() * 100
        out.append(d)
print(pd.DataFrame(out).round(2).to_string(index=False))
for lab, mask in (("PANIKA 16:00", "pan16"), ("CHOP 16:00", "chp16")):
    S = jedna(A[A[mask]])
    print(f"\n{lab} per kwartał"); print(S.groupby("kw").apply(lambda s: pd.Series(dict(n=len(s), fx=s.fx.mean() * 100, op=s.op.mean() * 100, h10=s.h10.mean() * 100))).round(2).to_string())
