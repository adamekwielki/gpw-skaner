# Hipoteza 6 – 🔥 panika / 🌀 CHOP: wejście na zamknięciu dnia sygnału (fixing) zamiast na otwarciu t+1.
# Dane dzienne yfinance (TICKERY, 2013–2026, auto_adjust=False). Trening 2013–2021, test 2022–2026.
# Wyjście identyczne jak w skanerze: limit +3% od ceny zakupu (High dzienny; luka ponad limit → otwarcie),
# najpóźniej zamknięcie 10. sesji po dniu sygnału, bez stopu. Koszt 0,4%.
# Losowe = średnia wszystkich płynnych spółek kupionych tego samego dnia tym samym sposobem, to samo wyjście.
import pickle, sys, numpy as np, pandas as pd
sys.path.insert(0, "badania")
from wskazniki import rsi, chop
COST = 0.004; TP = 1.03; N = 10; SPLIT = pd.Timestamp("2022-01-01")
data = pickle.load(open(sys.argv[1], "rb"))["d"]
D = {}
for t, d in data.items():
    d = d.copy(); d.index = pd.to_datetime(d.index).tz_localize(None) if d.index.tz is not None else pd.to_datetime(d.index)
    d = d[d.index >= "2012-01-01"]
    d = d[(d.Open > 0) & (d.High > 0) & (d.Low > 0)]
    if len(d) > 300: D[t] = d
# indeks równowagowy płynnych spółek (jak w skanerze)
rets = pd.concat([d.Close.pct_change().where((d.Close * d.Volume).rolling(20).median() >= 200_000).rename(t)
                  for t, d in D.items()], axis=1).sort_index()
idx = (1 + rets.mean(axis=1).fillna(0)).cumprod(); ir2 = rsi(idx, 2)


def tp_exit(o, hi, c, e, start, first_open_ok):
    """Zwraca (wynik, dni) dla wejścia po cenie e; sprawdzamy dni start..start+n-1."""
    tp = e * TP
    for k, d in enumerate(range(start[0], start[1] + 1)):
        if (k > 0 or first_open_ok) and o[d] >= tp: return o[d] / e - 1 - COST
        if hi[d] >= tp: return TP - 1 - COST
    return c[start[1]] / e - 1 - COST


rows = []
for tic, d in D.items():
    o, hi, lo, c, v = (d[x].values for x in ("Open", "High", "Low", "Close", "Volume"))
    n = len(c); dates = d.index
    turn = pd.Series(c * v).rolling(20).median().values
    s100 = pd.Series(c).rolling(100).mean().values; s200 = pd.Series(c).rolling(200).mean().values
    trend = np.where(np.isfinite(s200), c > s200, np.isfinite(s100) & (c > s100))
    ret5 = pd.Series(c).pct_change(5).values
    ch = chop(d).values; chmax = pd.Series(ch).rolling(10).max().values
    r2m = ir2.reindex(dates).values
    for t in range(130, n - N - 1):
        if not (turn[t] >= 200_000 and c[t] >= 1) or dates[t] < pd.Timestamp("2013-01-01"): continue
        pan = np.isfinite(r2m[t]) and r2m[t] < 10 and ret5[t] <= -0.10
        chp = (not pan) and chmax[t] > 60 and ch[t] < 50 and trend[t] and np.isfinite(r2m[t]) and r2m[t] < 30
        # fixing: wejście c[t], sesje t+1..t+N; otwarcie: wejście o[t+1], sesje t+1..t+N
        fx = tp_exit(o, hi, c, c[t], (t + 1, t + N), True)
        op = tp_exit(o, hi, c, o[t + 1], (t + 1, t + N), False)
        rows.append((tic, dates[t], pan, chp, fx, op, o[t + 1] / c[t] - 1, c[t + N] / c[t] - 1 - COST, c[t + N] / o[t + 1] - 1 - COST))
A = pd.DataFrame(rows, columns=["tic", "date", "pan", "chp", "fx", "op", "noc", "h_fx", "h_op"])
for k in ("fx", "op", "noc", "h_fx", "h_op"): A["m_" + k] = A.groupby("date")[k].transform("mean")
A["okres"] = np.where(A.date < SPLIT, "trening", "test"); A["rok"] = A.date.dt.year; A["kw"] = A.date.dt.to_period("Q").astype(str)
pd.set_option("display.width", 250)
print("spółek", A.tic.nunique(), "spółko-dni", len(A), A.date.min().date(), A.date.max().date())


def blok(S, lab):
    out = []
    for okr in ("trening", "test", "razem"):
        s = S if okr == "razem" else S[S.okres == okr]
        if not len(s): continue
        out.append(dict(reg=lab, okres=okr, n=len(s), dni=s.date.nunique(),
                        win_fx=(s.fx > 0).mean() * 100, sr_fx=s.fx.mean() * 100, prz_fx=(s.fx - s.m_fx).mean() * 100,
                        win_op=(s.op > 0).mean() * 100, sr_op=s.op.mean() * 100, prz_op=(s.op - s.m_op).mean() * 100,
                        roznica=(s.fx - s.op).mean() * 100, fx_lepsze=(s.fx > s.op).mean() * 100,
                        noc=s.noc.mean() * 100, noc_med=s.noc.median() * 100, m_noc=s.m_noc.mean() * 100,
                        h10_fx=s.h_fx.mean() * 100, h10_op=s.h_op.mean() * 100,
                        straty10_fx=(s.fx < -0.10).mean() * 100, straty10_op=(s.op < -0.10).mean() * 100))
    return out


# jedna pozycja naraz na spółkę na regułę (blokada 10 sesji po sygnale)
def jedna(S):
    keep, last = [], {}
    for i, r in S.sort_values("date").iterrows():
        if r.tic in last and r.date <= last[r.tic]: continue
        keep.append(i); last[r.tic] = r.date + pd.tseries.offsets.BDay(14)
    return S.loc[keep]


P = jedna(A[A.pan]); C = jedna(A[A.chp])
R = pd.DataFrame(blok(P, "PANIKA") + blok(C, "CHOP") + blok(A, "LOSOWE (wszystkie)")).round(2)
print(R.to_string(index=False))
for lab, S in (("PANIKA", P), ("CHOP", C)):
    print(f"\n{lab} per rok: różnica fixing − otwarcie (pkt), noc, n")
    g = S.groupby("rok").apply(lambda s: pd.Series(dict(n=len(s), fx=s.fx.mean() * 100, op=s.op.mean() * 100,
                                                       roz=(s.fx - s.op).mean() * 100, noc=s.noc.mean() * 100,
                                                       prz_fx=(s.fx - s.m_fx).mean() * 100, prz_op=(s.op - s.m_op).mean() * 100))).round(2)
    print(g.to_string())
    q = S.groupby("kw").apply(lambda s: (s.fx - s.op).mean())
    print(f"kwartały z fixing > otwarcie: {(q > 0).sum()}/{len(q)};  lata: {(g.roz > 0).sum()}/{len(g)}")
    # wg głębokości nocnej luki
    S = S.assign(luka=pd.cut(S.noc, [-1, -0.03, -0.01, 0.01, 0.03, 1]))
    print(S.groupby("luka", observed=True).apply(lambda s: pd.Series(dict(n=len(s), fx=s.fx.mean() * 100, op=s.op.mean() * 100))).round(2).to_string())
A.to_pickle(sys.argv[2] if len(sys.argv) > 2 else "fix_dzienne.pkl")
