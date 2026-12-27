"""Bot na sucho: cztery wirtualne portfele po 10 000 zł. Nie łączy się z żadnym brokerem i nie składa zleceń.
Zasada: zlecenie powstaje na zamkniętych świecach, a realizuje się dopiero na PÓŹNIEJSZEJ świecy (docs/bot.json trzyma stan)."""
import datetime as dt
import json
import sys
import time
import warnings
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import yfinance as yf

warnings.filterwarnings("ignore")
TU = Path(__file__).parent
PLIK = TU / "docs/bot.json"
START = 10_000.0
FX = dict(pl="PLN=X", ro="RON=X", se="SEK=X", no="NOK=X", dk="DKK=X", ch="CHF=X", my="MYR=X", sa="SAR=X", br="BRL=X", mx="MXN=X",
          kr="KRW=X", tw="TWD=X", jp="JPY=X", hk="HKD=X", ca="CAD=X", il="ILS=X", sg="SGD=X")   # ile waluty za 1 USD
ODWR = dict(gb="GBPUSD=X", au="AUDUSD=X")
SUB = dict(gb=100, il=100)
KRAJ = dict(pl="Polska", ro="Rumunia", se="Szwecja", no="Norwegia", dk="Dania", fi="Finlandia", es="Hiszpania", pt="Portugalia", it="Włochy",
            fr="Francja", be="Belgia", nl="Holandia", de="Niemcy", gb="W. Brytania", at="Austria", ch="Szwajcaria", my="Malezja", sa="Arabia S.",
            br="Brazylia", mx="Meksyk", kr="Korea", tw="Tajwan", us="USA", jp="Japonia", hk="Hongkong", au="Australia", ca="Kanada", il="Izrael", sg="Singapur")
MOM = "de fr gb es it nl be pt ch se no dk fi at br mx".split()
KOSZT = dict(gpw=.004, wybicia=.005, momentum=.005, krypto=.0025)   # kupno + sprzedaż
K_WYB, K_MOM, K_GPW = 20, 5, 5


def pobierz(T, start):
    cz = []
    for i in range(0, len(T), 80):
        cz.append(yf.download(T[i:i + 80], start=start, auto_adjust=True, progress=False, threads=True, group_by="column"))
        time.sleep(1)
    d = pd.concat([x for x in cz if len(x)], axis=1) if any(len(x) for x in cz) else pd.DataFrame()
    if not len(d):
        return d
    d.index = pd.to_datetime(d.index).tz_localize(None).normalize()
    d = d.sort_index()
    ma = d["Close"].notna().sum()
    return d.loc[:, d.columns.get_level_values(1).isin(ma[ma > 30].index)]


def przytnij(d, rynek, teraz):
    """Tylko zamknięte świece: do wczoraj (UTC); GPW także dzisiejsza po 17:20."""
    dzis = pd.Timestamp(teraz.astimezone(dt.timezone.utc).date())
    if rynek == "pl":
        w = teraz.astimezone(ZoneInfo("Europe/Warsaw"))
        dzis = pd.Timestamp(w.date()) + pd.Timedelta(days=int((w.hour, w.minute) >= (17, 20)))
    return d[d.index < dzis]


def czysc(d):
    O, H, L, C, V = [d[k].astype(float) for k in ("Open", "High", "Low", "Close", "Volume")]
    ok = C.notna().sum(axis=1) >= max(2, .15 * C.shape[1])
    O, H, L, C, V = [x[ok] for x in (O, H, L, C, V)]
    z = (C <= 0) | (L <= 0) | (O <= 0)
    O, H, L, C = [x.mask(z) for x in (O, H, L, C)]
    a, b = C / C.shift(1) - 1, C.shift(-1) / C - 1
    z = (a.abs() > .4) & (b.abs() > .28) & (((1 + a) * (1 + b) - 1).abs() < .1)
    O, H, L, C = [x.mask(z) for x in (O, H, L, C)]
    return O.where((O <= H * 1.001) & (O >= L * .999)), H, L, C, V.fillna(0)


class Kursy:
    """Ile złotych kosztuje jednostka waluty danego rynku."""
    def __init__(s, start):
        t = sorted(set(FX.values()) | set(ODWR.values()) | {"EURUSD=X", "PLN=X"})
        f = yf.download(t, start=start, progress=False)["Close"].ffill()
        f.index = pd.to_datetime(f.index).tz_localize(None).normalize()
        m = f.rolling(7, min_periods=1).median()
        s.f = f.where((f / m - 1).abs() < .08, m)

    def usd(s, r, d):
        """waluty lokalnej (w jednostkach notowań) za 1 USD"""
        w = s.f[s.f.index <= pd.Timestamp(d)].ffill().iloc[-1]
        x = 1. if r == "us" else 1 / w[ODWR[r]] if r in ODWR else w[FX[r]] if r in FX else 1 / w["EURUSD=X"]
        if not np.isfinite(x):
            raise ValueError(f"brak kursu waluty: {r}")
        return float(x) * SUB.get(r, 1)

    def pln(s, r, d):
        return s.usd("pl", d) / s.usd(r, d)


def nowy():
    return dict(got=START, poz=[], zlec=[], hist=[], krzywa=[], por=1., stan={})


def wartosc(P):
    return P["got"] + sum(q["wart"] for q in P["poz"])


def wycen(q, C, kur):
    """Aktualna wartość pozycji; liczona od zamknięcia z dnia zakupu, więc odporna na korekty o dywidendy i splity."""
    c = C[q["s"]].dropna() if q["s"] in C else pd.Series(dtype=float)
    b = c[c.index <= q["we"]]
    if not len(c) or not len(b):
        return
    q["ruch"] = float(c.iloc[-1] / (b.iloc[-1] * q["wsp"]))
    q["wart"] = q["kw"] * q["ruch"] * kur.pln(q["r"], c.index[-1]) / q["fx"]
    q["kurs"], q["ost"] = float(c.iloc[-1]), str(c.index[-1].date())


def zamknij(P, q, cena_ruch, dzien, kur, koszt, powod):
    w = q["kw"] * cena_ruch * kur.pln(q["r"], dzien) / q["fx"] * (1 - koszt / 2)
    P["got"] += w
    P["poz"].remove(q)
    P["hist"].append(dict(s=q["s"], n=q["n"], r=q["r"], typ=q["typ"], we=q["we"], wy=str(pd.Timestamp(dzien).date()),
                          wyn=round((w / (q["kw"] / (1 - koszt / 2)) - 1) * 100, 2), powod=powod))


def otworz(P, z, cena, dzien, C, E, udzial, kur, koszt, n):
    kw = min(E * udzial, P["got"])
    if kw < 5:
        return False
    zam = C.at[dzien, z["s"]]
    if not np.isfinite(zam):
        zam = cena
    P["got"] -= kw
    P["poz"].append(dict(s=z["s"], n=n, r=z["r"], typ=z["typ"], we=str(dzien.date()), cena=round(float(cena), 4), wsp=float(cena / zam),
                         kw=kw * (1 - koszt / 2), wart=kw * (1 - koszt / 2), fx=kur.pln(z["r"], dzien), waga=z.get("w", 1.), lim=z.get("lim") is not None))
    return True


def nast_swieca(z, O, C, V=None):
    """Pierwsza świeca spółki po dniu sygnału."""
    if z["s"] not in C:
        return None
    c = C[z["s"]].dropna()
    c = c[c.index > z["d"]]
    return c.index[0] if len(c) else None


def zysk_dnia(P, C, el, klucz):
    """Porównanie: średnia płynna spółka z tej samej listy, dzień po dniu."""
    od = P["stan"].get("por_" + klucz)
    r = C.pct_change(fill_method=None).clip(-.3, .3)
    if od is not None:
        x = (1 + r[r.index > od][[c for c in C if c in el]].mean(axis=1).fillna(0)).prod()
    else:
        x = 1.
    P["stan"]["por_" + klucz] = str(C.index[-1].date())
    return float(x)


# ---------- portfel 1: odbicia na GPW ----------
def gpw(P, d, kur, nazwy):
    from bot_gpw import U, WY, zlecenia
    k = KOSZT["gpw"]
    u = U(d)
    O, H, L, C = u.O, u.H, u.L, u.C
    ost = str(u.idx[-1].date())
    P["por"] *= zysk_dnia(P, C, set(C.columns[u.a["el"][-1]]), "pl")
    zost, E = [], wartosc(P)
    for z in sorted(P["zlec"], key=lambda z: z["d"]):
        t = nast_swieca(z, O, C)
        if t is None:
            if (u.idx[-1] - pd.Timestamp(z["d"])).days < 6:
                zost.append(z)
            continue
        o = O.at[t, z["s"]]
        o = o if np.isfinite(o) else C.at[t, z["s"]]
        if z["lim"] is None:
            cena = o
        else:
            b = C[z["s"]].dropna()
            lim = float(b[b.index <= z["d"]].iloc[-1]) * z["lim"]
            if not L.at[t, z["s"]] <= lim:
                continue            # limit ważny jedną sesję
            cena = min(o, lim)
        otworz(P, z, cena, t, C, E, z["w"] / K_GPW, kur, k, nazwy.get(z["s"], z["s"]))
    P["zlec"] = zost
    for q in list(P["poz"]):
        if q["s"] not in C:
            continue
        rd, tp, mx = WY[q["typ"]]
        c = C[q["s"]].dropna()
        c = c[c.index >= q["we"]]
        baza = float(c.iloc[0]) * q["wsp"] if len(c) else np.nan
        for n, t in enumerate(c.index, 1):
            if str(t.date()) <= q.get("spr", ""):
                continue
            q["spr"] = str(t.date())
            h, o, x = H.at[t, q["s"]] / baza, O.at[t, q["s"]] / baza, None
            if rd == "tp" and n > 1 and o >= tp:
                x = o, "zysk"
            elif rd == "tp" and h >= tp and (n > 1 or not q["lim"]):
                x = tp, "zysk"
            elif rd == "r" and u.r2.at[t, q["s"]] > 70:
                x = c[t] / baza, "RSI2 > 70"
            elif n >= mx:
                x = c[t] / baza, f"{mx}. sesja"
            if x:
                zamknij(P, q, float(x[0]), t, kur, k, x[1])
                break
    for q in P["poz"]:
        wycen(q, C, kur)
    if P["stan"].get("sygnal", "") < ost:
        P["stan"]["sygnal"] = ost
        wolne = K_GPW - sum(q["waga"] for q in P["poz"]) - sum(z["w"] for z in P["zlec"])
        for s, typ, w, lim in zlecenia(u, wolne, [q["s"] for q in P["poz"]] + [z["s"] for z in P["zlec"]], K_GPW):
            c = float(C[s].dropna().iloc[-1])
            P["zlec"].append(dict(s=s, r="pl", typ=typ, d=ost, w=w, lim=lim, n=nazwy.get(s, s), kurs=c, cena=None if lim is None else round(c * lim, 4)))


# ---------- portfele 2 i 3: świat ----------
def cechy(d, r, kur):
    O, H, L, C, V = czysc(d)
    ret = C.pct_change(fill_method=None)
    ob = (C * V).rolling(20, min_periods=15).median() / kur.usd(r, C.index[-1])
    pl = (ob >= 3e5) & ((ret.abs() < 1e-6).rolling(60, min_periods=40).mean() < .3) & C.notna()
    h = C / C.shift(1).rolling(250, min_periods=200).max() - 1
    rv = V / V.rolling(20, min_periods=15).median().shift(1)
    cf = C.ffill(limit=4)
    e = pl.iloc[-1] & (ret.abs().max() < 1.2)
    ind = (1 + ret.clip(-.3, .3).where(pl.shift(1, fill_value=False)).mean(axis=1).fillna(0)).cumprod()
    nh = h > 0
    baza = {}
    for s in C.columns[nh.iloc[-1]]:
        p = np.flatnonzero(nh[s].values[:-1])
        baza[s] = min(300, len(nh) - 1 - p[-1]) if len(p) else 300
    X = pd.DataFrame(dict(rv=np.log(rv.iloc[-1].clip(lower=.01)), ret=ret.iloc[-1], m1=cf.iloc[-1] / cf.iloc[-22] - 1, m6=cf.iloc[-1] / cf.iloc[-127] - 1,
                          m12=cf.iloc[-1] / cf.iloc[-251] - 1, vol=ret.clip(-.4, .4).rolling(60, min_periods=50).std().iloc[-1], ob=np.log(ob.iloc[-1].clip(lower=1)),
                          baza=np.log(pd.Series(baza, dtype=float).reindex(C.columns).fillna(300)),
                          kraj=float(ind.iloc[-1] > ind.rolling(200, min_periods=100).mean().iloc[-1]), nad=h.iloc[-1]))
    s100 = (C > C.rolling(100, min_periods=90).mean()).iloc[-1]
    return dict(O=O, H=H, L=L, C=C, X=X, e=e, syg=e & nh.iloc[-1] & (rv.iloc[-1] >= 3), rv=rv.iloc[-1], s100=s100, el=set(C.columns[pl.iloc[-1]]))


def realizuj(P, D, kur, koszt, udzial, maks, nazwy):
    """Kupno i sprzedaż na otwarciu pierwszej świecy po sygnale."""
    def cena(z, t):
        o, c = D[z["r"]]["O"].at[t, z["s"]], D[z["r"]]["C"].at[t, z["s"]]
        return float(o if np.isfinite(o) else c)
    for q in list(P["poz"]):
        if q["r"] in D and q.get("sprzedaj"):
            t = nast_swieca(dict(s=q["s"], d=q["sprzedaj"]), None, D[q["r"]]["C"])
            if t is not None:
                c = D[q["r"]]["C"][q["s"]].dropna()
                b = float(c[c.index <= q["we"]].iloc[-1]) * q["wsp"]
                zamknij(P, q, cena(q, t) / b, t, kur, koszt, q.get("powod", "sygnał"))
    E, zost = wartosc(P), []
    for z in P["zlec"]:
        if z["r"] not in D:
            zost.append(z)
            continue
        C = D[z["r"]]["C"]
        t = nast_swieca(z, None, C)
        if t is None:
            if (C.index[-1] - pd.Timestamp(z["d"])).days < 8:
                zost.append(z)
        elif len(P["poz"]) < maks:
            otworz(P, z, cena(z, t), t, C, E, udzial(P), kur, koszt, z["n"])
    P["zlec"] = zost
    for q in list(P["poz"]):
        if q["r"] in D:
            wycen(q, D[q["r"]]["C"], kur)
            if (D[q["r"]]["C"].index[-1] - pd.Timestamp(q.get("ost", q["we"]))).days > 20:
                zamknij(P, q, q.get("ruch", 1.), D[q["r"]]["C"].index[-1], kur, koszt, "brak notowań")


def wybicia(P, D, kur, nazwy, M):
    realizuj(P, D, kur, KOSZT["wybicia"], lambda p: 1 / K_WYB, K_WYB, nazwy)
    kand = []
    trz = {q["s"] for q in P["poz"]} | {z["s"] for z in P["zlec"]}
    for r, x in D.items():
        ost = str(x["C"].index[-1].date())
        for q in P["poz"]:
            if q["r"] == r and q["s"] in x["C"] and not q.get("sprzedaj") and q.get("ost") == ost and not bool(x["s100"][q["s"]]):
                q["sprzedaj"], q["powod"] = ost, "pod średnią ze 100 sesji"
        if P["stan"].get("syg_" + r, "") >= ost:
            continue
        P["stan"]["syg_" + r] = ost
        for s in x["C"].columns[x["syg"]]:
            if s not in trz:
                f = x["X"].loc[s].replace([np.inf, -np.inf], np.nan)
                z = sum(M["coef"][c] * np.clip(((f[c] if np.isfinite(f[c]) else M["mediana"][c]) - M["mu"][c]) / M["sd"][c], -3, 3) for c in M["coef"])
                kand.append((z + M["wyraz"], s, r, ost, float(x["rv"][s]), float(x["C"][s].iloc[-1])))
    wolne = K_WYB - len([q for q in P["poz"] if not q.get("sprzedaj")]) - len(P["zlec"])
    kand.sort(reverse=True)
    for z, s, r, ost, rv, c in kand[:max(0, wolne)]:
        P["zlec"].append(dict(s=s, r=r, typ="wybicie", d=ost, lim=None, n=nazwy[r].get(s, s), kurs=c, opis=f"obrót {rv:.0f}× większy niż zwykle"))
    print("wybicia: kandydatów", len(kand), "zleceń", len(P["zlec"]))


def momentum(P, D, kur, nazwy, dzis):
    ile = lambda p: 1 / (K_MOM * len(MOM))
    realizuj(P, D, kur, KOSZT["momentum"], ile, K_MOM * len(MOM), nazwy)
    mies = f"{dzis:%Y-%m}"
    R = [r for r in MOM if r in D]
    if P["stan"].get("mies") is None:
        P["stan"]["mies"] = mies            # pierwszy zakup z początkiem nowego miesiąca
    if P["stan"]["mies"] == mies or dzis.day > 10 or len(R) < 13:
        return
    P["stan"]["mies"] = mies
    for r in R:
        x = D[r]
        X = x["X"][x["e"]].dropna(subset=["m6", "m12"])
        if len(X) < 8:
            continue
        top = (X.m6.rank(pct=True) + X.m12.rank(pct=True)).sort_values(ascending=False).index[:K_MOM]
        ost = str(x["C"].index[-1].date())
        mam = {q["s"] for q in P["poz"] if q["r"] == r}
        for q in P["poz"]:
            if q["r"] == r and q["s"] not in top:
                q["sprzedaj"], q["powod"] = ost, "wypadła z najsilniejszych"
        for s in top:
            if s not in mam:
                P["zlec"].append(dict(s=s, r=r, typ="siła", d=ost, lim=None, n=nazwy[r].get(s, s), kurs=float(x["C"][s].iloc[-1]),
                                      opis=f"{X.m12[s] * 100:+.0f}% w 12 mies.".replace("-", "−")))


# ---------- portfel 4: krypto ----------
def krypto(P, C):
    Z = sum((C > C.rolling(n).mean()).astype(float) for n in (20, 50, 100, 200)) / 4 / 2
    S = P["stan"]
    ost = str(C.index[-1].date())
    if "dzien" not in S:
        S.update(dzien=ost, w={c: 0. for c in C}, E=START)
    else:
        r = C.pct_change(fill_method=None)
        for t in C.index[C.index > S["dzien"]]:
            g = sum(S["w"][c] * r.at[t, c] for c in C)
            S["E"] *= 1 + g
            S["w"] = {c: S["w"][c] * (1 + r.at[t, c]) / (1 + g) for c in C}
            P["por"] *= 1 + float(r.loc[t].mean())
            S["dzien"] = str(t.date())
            przestaw(P, S, Z.loc[t], C.loc[t], t)
        return
    przestaw(P, S, Z.iloc[-1], C.iloc[-1], C.index[-1])


def przestaw(P, S, cel, kurs, t):
    zm = {c: float(cel[c]) - S["w"][c] for c in S["w"]}
    if max(abs(v) for v in zm.values()) > .06:
        S["E"] *= 1 - sum(abs(v) for v in zm.values()) * KOSZT["krypto"]
        for c, v in zm.items():
            if abs(v) > .06:
                P["hist"].append(dict(s=c[:3], n="Bitcoin" if c[:3] == "BTC" else "Ethereum", r="krypto", typ="zmiana udziału", we=str(t.date()), wy=str(t.date()), wyn=None,
                                      powod=f"{'dokupienie' if v > 0 else 'sprzedaż'}: udział {S['w'][c] * 100:.0f}% → {float(cel[c]) * 100:.0f}%"))
        S["w"] = {c: float(cel[c]) for c in S["w"]}
    P["got"] = S["E"] * (1 - sum(S["w"].values()))
    P["poz"] = [dict(s=c[:3], n="Bitcoin" if c[:3] == "BTC" else "Ethereum", r="krypto", typ="trend", we="", wart=S["E"] * w, kurs=float(kurs[c])) for c, w in S["w"].items() if w > 0]


def main():
    teraz = dt.datetime.now(dt.timezone.utc)
    lok = teraz.astimezone(ZoneInfo("Europe/Warsaw"))
    pelny = "--swiat" in sys.argv or (lok.hour < 15 and "--gpw" not in sys.argv)
    B = json.loads(PLIK.read_text(encoding="utf-8")) if PLIK.exists() else dict(start=str(lok.date()), portfele={k: nowy() for k in KOSZT})
    PF = B["portfele"]
    if B.get("swiat") == str(lok.date()) and "--swiat" not in sys.argv:
        pelny = False                       # świat raz dziennie wystarczy
    od = str((teraz - dt.timedelta(days=560)).date())
    kur = Kursy(od)
    bledy = []

    def proba(nazwa, f):
        import copy
        kopia = copy.deepcopy(PF[nazwa])
        try:
            f()
        except Exception as ex:
            import traceback
            traceback.print_exc()
            PF[nazwa] = kopia
            bledy.append(f"{nazwa}: {type(ex).__name__}")

    def f_gpw():
        from skaner import NAZWY, TICKERY
        T = [t for t in TICKERY.split()] if isinstance(TICKERY, str) else list(TICKERY)
        d = przytnij(pobierz([t if t.endswith(".WA") else t + ".WA" for t in T], str((teraz - dt.timedelta(days=760)).date())), "pl", teraz)
        ost = d["Close"].notna().sum(axis=1)
        d = d[ost > .3 * ost.median()]
        gpw(PF["gpw"], d, kur, {k: v.split("|")[0] for k, v in NAZWY.items()})
    proba("gpw", f_gpw)

    def f_kr():
        d = pobierz(["BTC-USD", "ETH-USD"], str((teraz - dt.timedelta(days=420)).date()))
        krypto(PF["krypto"], przytnij(d["Close"], "krypto", teraz).dropna())
    proba("krypto", f_kr)

    if pelny:
        S = json.loads((TU / "bot_spolki.json").read_text(encoding="utf-8"))
        M = json.loads((TU / "badania/model_wybic_swiat.json").read_text(encoding="utf-8"))
        D = {}
        for r, n in S.items():
            try:
                d = przytnij(pobierz(list(n), od), r, teraz)
                if len(d) < 260 or d["Close"].shape[1] < .7 * len(n):
                    raise ValueError(f"za mało danych ({len(d)} sesji, {d['Close'].shape[1] if len(d) else 0}/{len(n)} spółek)")
                D[r] = cechy(d, r, kur)
                print(r, d["Close"].shape[1], "/", len(n), D[r]["C"].index[-1].date(), "sygnałów", int(D[r]["syg"].sum()), flush=True)
            except Exception as ex:
                print("pominięty rynek", r, ex, flush=True)
        B["rynki"] = len(D)
        if len(D) >= 15:
            for nazwa, zb in (("wybicia", list(D)), ("momentum", [r for r in MOM if r in D])):
                def f(nazwa=nazwa, zb=zb):
                    P = PF[nazwa]
                    zm = [zysk_dnia(P, D[r]["C"], D[r]["el"], r) for r in zb]
                    P["por"] *= float(np.mean(zm))
                    wybicia(P, D, kur, S, M) if nazwa == "wybicia" else momentum(P, D, kur, S, lok.date())
                proba(nazwa, f)
            B["swiat"] = str(lok.date())
        else:
            bledy.append(f"świat: dane tylko z {len(D)} rynków")
    dz = str(lok.date())
    for P in PF.values():
        w = [dz, round(wartosc(P), 2), round(P["por"] * START, 2)]
        P["krzywa"] = [x for x in P["krzywa"] if x[0] != dz] + [w]
        P["hist"] = P["hist"][-400:]
    B.update(stan=f"{lok:%d.%m.%Y, %H:%M}", bledy=bledy)
    PLIK.write_text(json.dumps(B, ensure_ascii=False, separators=(",", ":"), default=float, allow_nan=False), encoding="utf-8")
    for k, P in PF.items():
        print(k, round(wartosc(P), 2), "pozycji", len(P["poz"]), "zleceń", len(P["zlec"]))
    print("błędy:", bledy)


if __name__ == "__main__":
    main()
