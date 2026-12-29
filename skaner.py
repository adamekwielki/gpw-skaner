"""
SKANER GPW v3 – reguły przetestowane na 717 spółkach GPW/NC (08.2024–11.2026)

Moduły (każdy podaje: gdzie kupić, gdzie sprzedać, stop awaryjny):
  🔥 PANIKA       indeks małych spółek mocno wyprzedany (RSI2<10) + spółka -10% w 5 dni
  🚀 WYSTRZAŁ     skok >=8% na wolumenie >=2,5x -> zlecenie z limitem na 61,8% korekty
  📉 5 SPADKÓW    5 spadkowych sesji z rzędu, kurs nad SMA100
  📉 RSI2<5       mocne wyprzedanie w trendzie (kurs nad SMA200)
  📈 WYBICIE      nowy szczyt zamknięcia ze 120 sesji, wolumen >=1,5x, nad SMA200
  🌀 CHOP+STOCH   rozładowanie konsolidacji + zakręt Stoch RSI (słabsza przewaga)
  ⛔ OSTRZEŻENIA  krach na wolumenie, gonienie wystrzału
  ⭐              spółka historycznie dobrze reaguje na te sygnały

Uruchomienie:  python skaner.py                 (otwiera raport w przeglądarce)
               python skaner.py --out docs/index.html --no-open   (GitHub Actions)
Wymaga: pip install yfinance pandas numpy
Narzędzie pomocnicze, nie rekomendacja inwestycyjna.
"""
import argparse
import datetime as dt
import html
import os
import sys
import warnings
import webbrowser
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

import rynek as termo
from rynek import CSS as CSS_RYNEK

warnings.filterwarnings("ignore")

# ======================= USTAWIENIA =======================
MIN_OBROT = 200_000          # mediana dziennego obrotu z 20 sesji [zł]
SPIKE_RET, SPIKE_VOL, SPIKE_OKNO = 0.08, 2.5, 15
EXIT_K = 80                  # dzienny Stoch RSI >= 80 -> strefa realizacji
# wyniki z testów (średnio na transakcję po kosztach 0,4%) – pokazywane na kartach
STATY = {
    "panika":   "test: ~95% zyskownych, śr. +2,5% w ~3 dni (rzadkie, kilkanaście razy w roku)",
    "wystrzal": "test: ~90% zyskownych, śr. +1,5% (rzadkie duże straty – mała pozycja)",
    "5spadkow": "test: śr. +1,1–1,5%/transakcję, 63–69% zyskownych",
    "rsi2":     "test (14 lat): śr. +0,9–1,5% i ~65% zyskownych, gdy kurs jest ≥10% pod rocznym szczytem; bliżej szczytu tylko +0,3%",
    "wybicie":  "test (14 lat): śr. +1,2–1,6% w 10 sesji, +2,3% w 20 sesji, ~52% zyskownych (zysk z nielicznych dużych ruchów)",
    "cofniecie": "test (14 lat): ~83% zyskownych, śr. +0,5–1,1% (co 20. transakcja traci ponad 10%)",
    "chop":     "test: ~73% zyskownych, śr. +0,5–1% (tylko gdy rynek wyprzedany)",
}
PRIORYTET = {"panika": 100, "wystrzal": 90, "cofniecie": 75, "5spadkow": 70, "wybicie": 65, "rsi2": 60, "chop": 55}
# ==========================================================

TICKERY = """
11B 1AT ABE ACP ACT AGO ALE ALR AMC ANR APR APT ART ASB ASE AST ATC ATR ATT BCX BDF BDX
BFT BHW BLO BMC BNP BRS CAR CBF CDR CIG CLD CLN CMP COG CPS CRI CRJ CRQ CTX DAD DAT DBC
DIA DIG DNP DOM DVL EAT EBP ELT ENA ENG ENT EUR FRO GNS GPP GPW GRN GRX HUG ICE ING JSW
KGH KGN KPL KRU KTY LBW LMU LPP LWB MBK MBR MDG MDI MDV MIL MOC MQR MRB MRC MUR NEU
NWG ODL OML OPL OPN PAS PBX PCO PCR PEO PEP PGE PKN PKO PKP PLW PXM PZU QRS RBW ROB RVU
S2B SCP SCW SEL SGN SLV SNT STX TEN TOA TOR TPE TRK TRN TXT UNT VGO VOT VOX VRC WAS WLT
WPL XTB XTP ZAB ZRE NTT SEV APE ALL ATD BOW
""".split()

SEKTORY = {
    "Banki": "PKO PEO MBK ALR SPL ING MIL BHW",
    "Finanse": "PZU KRU GPW XTB VOT",
    "Energetyka": "PGE TPE ENA PEP KGN GRN",
    "Elektro / zasilanie": "APE ELT",
    "Surowce i górnictwo": "KGH JSW LWB",
    "Paliwa i chemia": "PKN ATT PCR",
    "IT sprzęt (AI, pamięci)": "ASB ABE ACT NTT",
    "IT i software": "ACP TXT CBF SEV ASE DAT ICE SGN WAS CMP 1AT ALL ATD",
    "Gry": "CDR TEN 11B PLW HUG CIG BLO CRJ",
    "Biotech": "SLV RVU SCP MOC CLN GNS",
    "Zdrowie i medtech": "NEU MRC SNT VOX MDG DIA",
    "Handel": "DNP ALE PCO EUR APR CAR AMC ZAB",
    "Odzież": "LPP CCC VRG ANR",
    "Nieruchomości": "DOM ECH ARH DVL",
    "Budownictwo": "BDX PXM TOR PBX MRB TRK",
    "Przemysł i obronność": "KTY STP BRS ATC LBW",
    "Kosmos": "CRI SCW",
    "Telekom i media": "CPS OPL WPL GPP AGO",
    "Turystyka i usługi": "RBW ENT BFT MBR",
}
SEKTOR_SPOLKI = {t: s for s, l in SEKTORY.items() for t in l.split()}
# nazwy do wyszukiwarki (ticker -> nazwy, po których można szukać)
NAZWY = {"ALL": "Ailleron", "ATD": "Atende", "BOW": "Bowim", "SEV": "Sevenet", "PAS": "Passus", "BCX": "Bioceltix", "OML": "One More Level", "MQR": "MultiQure", "S2B": "Syn2bio", "ANR": "Answear", "AST": "Astarta", "ICE": "Medinice",
         "11B": "11 bit studios|11bit", "ACP": "Asseco Poland", "ALE": "Allegro", "ALR": "Alior Bank", "ASB": "Asbis",
         "ATT": "Grupa Azoty", "BDX": "Budimex", "BHW": "Bank Handlowy", "BNP": "BNP Paribas", "CAR": "Inter Cars",
         "CDR": "CD Projekt", "CIG": "CI Games", "CPS": "Cyfrowy Polsat", "DNP": "Dino", "DOM": "Dom Development",
         "EAT": "AmRest", "ENA": "Enea", "EUR": "Eurocash", "GPW": "GPW|Giełda Papierów", "ING": "ING Bank Śląski|ING",
         "JSW": "JSW|Jastrzębska Spółka Węglowa", "KGH": "KGHM", "KRU": "Kruk", "KTY": "Kęty|Kety", "LPP": "LPP", "LWB": "Bogdanka",
         "MBK": "mBank", "MIL": "Millennium", "OPL": "Orange", "PCO": "Pepco", "PEO": "Pekao", "PGE": "PGE",
         "PKN": "Orlen|PKN", "PKO": "PKO BP", "PKP": "PKP Cargo", "PZU": "PZU", "TPE": "Tauron", "TEN": "Ten Square Games",
         "TXT": "Text|LiveChat", "WAS": "Wasko", "WPL": "Wirtualna Polska", "XTB": "XTB", "ZAB": "Żabka|Zabka",
         "NTT": "NTT System", "PLW": "PlayWay", "MRB": "Mirbud", "PXM": "Polimex Mostostal|Polimex", "SNT": "Synektik",
         "VRC": "Vercom", "BFT": "Benefit Systems", "GPP": "Grupa Pracuj", "APR": "Auto Partner", "AMC": "Amica",
         "DVL": "Develia", "MUR": "Murapol", "KGN": "Kogeneracja", "ABE": "AB", "DAT": "DataWalk", "CRI": "Creotech",
         "CBF": "cyber_Folks|Cyberfolks", "HUG": "Huuuge", "MOC": "Molecure", "SLV": "Selvita", "RVU": "Ryvu",
         "MDG": "Medicalgorithmics", "OPN": "Oponeo", "TOR": "Torpol", "TRK": "Trakcja", "UNT": "Unimot", "VOX": "Voxel",
         "WLT": "Wielton", "STX": "Stalexport", "RBW": "Rainbow Tours", "COG": "Cognor", "BRS": "Boryszew",
         "NEU": "Neuca", "ASE": "Asseco SEE", "ACT": "Action", "AGO": "Agora", "APT": "Apator", "ELT": "Elektrotim",
         "ENT": "Enter Air", "GRX": "Grenevia|Famur", "LBW": "Lubawa", "MRC": "Mercator", "SEL": "Selena",
         "PEP": "Polenergia", "ZRE": "Zremb", "BMC": "Bumech", "FRO": "Ferro", "ATC": "Arctic Paper",
         "PCR": "PCC Rokita", "SGN": "Sygnity", "VOT": "Votum", "VGO": "Vigo Photonics", "BLO": "Bloober Team",
         "CMP": "Comp", "XTP": "XTPL", "SCP": "Scope Fluidics", "CRJ": "Creepy Jar", "PBX": "Pekabex",
         "TOA": "Toya", "1AT": "Atal", "CLN": "Celon Pharma", "DIG": "Digital Network", "KPL": "Kino Polska"}

# ---- 👔 zakupy insiderów (Bankier.pl / Notoria) ----
# Test 2024-2026: zarząd kupuje za >=100 tys. zł -> ok. +1% ponad rynek w 10 sesji, 55% zyskownych.
# UWAGA: zakup zarządu PO spadku kursu (>5% w 20 sesji) wypadał źle (-3% vs rynek) -> ostrzeżenie.
INSIDER_MIN_ZL = 100_000
INSIDER_DNI = 14
BANKIER_TICKER = {
    "11BIT": "11B", "ATAL": "1AT", "ABPL": "ABE", "ASSECOPOL": "ACP", "ACTION": "ACT", "AGORA": "AGO",
    "ALLEGRO": "ALE", "ALIOR": "ALR", "AMICA": "AMC", "ANSWEAR": "ANR", "AUTOPARTN": "APR", "APATOR": "APT",
    "ARTIFEX": "ART", "ASBIS": "ASB", "ASSECOSEE": "ASE", "ASTARTA": "AST", "ARCTIC": "ATC", "ATREM": "ATR",
    "GRUPAAZOTY": "ATT", "BIOCELTIX": "BCX", "BUDIMEX": "BDX", "BENEFIT": "BFT", "HANDLOWY": "BHW",
    "BLOOBER": "BLO", "BUMECH": "BMC", "BNPPPL": "BNP", "BORYSZEW": "BRS", "INTERCARS": "CAR",
    "CYBERFLKS": "CBF", "CDPROJEKT": "CDR", "CIGAMES": "CIG", "CLOUD": "CLD", "CLNPHARMA": "CLN", "COMP": "CMP",
    "COGNOR": "COG", "CYFRPLSAT": "CPS", "CREOTECH": "CRI", "CREEPYJAR": "CRJ", "CAPTORTX": "CTX",
    "DADELO": "DAD", "DATAWALK": "DAT", "DEBICA": "DBC", "DIAG": "DIA", "DIGITANET": "DIG", "DINOPL": "DNP",
    "DOMDEV": "DOM", "DEVELIA": "DVL", "AMREST": "EAT", "ELEKTROTI": "ELT", "ENEA": "ENA", "ENERGOINS": "ENG",
    "ENTER": "ENT", "EUROCASH": "EUR", "FERRO": "FRO", "GENOMTEC": "GNS", "GRUPRACUJ": "GPP", "GPW": "GPW",
    "GRENEVIA": "GRN", "GREENX": "GRX", "HUUUGE": "HUG", "ICECODE": "ICE", "INGBSK": "ING", "JSW": "JSW",
    "KGHM": "KGH", "KOGENERA": "KGN", "KINOPOL": "KPL", "KRUK": "KRU", "KETY": "KTY", "LUBAWA": "LBW",
    "LPP": "LPP", "BOGDANKA": "LWB", "MBANK": "MBK", "MOBRUK": "MBR", "MEDICALG": "MDG", "MDIENERGIA": "MDI",
    "MILLENNIUM": "MIL", "MOLECURE": "MOC", "MIRBUD": "MRB", "MERCATOR": "MRC", "MURAPOL": "MUR",
    "NEUCA": "NEU", "NEWAG": "NWG", "ODLEWNIE": "ODL", "ORANGEPL": "OPL", "OPONEO.PL": "OPN", "PASSUS": "PAS",
    "PEKABEX": "PBX", "PEPCO": "PCO", "PCCROKITA": "PCR", "PEKAO": "PEO", "PEP": "PEP", "PGE": "PGE",
    "PKNORLEN": "PKN", "PKOBP": "PKO", "PKPCARGO": "PKP", "PLAYWAY": "PLW", "POLIMEXMS": "PXM", "PZU": "PZU",
    "QUERCUS": "QRS", "RAINBOW": "RBW", "RYVU": "RVU", "SCPFL": "SCP", "SCANWAY": "SCW", "SELENAFM": "SEL",
    "SYGNITY": "SGN", "SELVITA": "SLV", "SYNEKTIK": "SNT", "STALEXP": "STX", "TSGAMES": "TEN", "TOYA": "TOA",
    "TORPOL": "TOR", "TAURONPE": "TPE", "TRAKCJA": "TRK", "TEXT": "TXT", "UNIMOT": "UNT", "VIGOPHOTN": "VGO",
    "VOTUM": "VOT", "VOXEL": "VOX", "VERCOM": "VRC", "WASKO": "WAS", "WIELTON": "WLT", "WIRTUALNA": "WPL",
    "XTB": "XTB", "XTPL": "XTP", "ZABKA": "ZAB", "NTTSYSTEM": "NTT", "SEVENET": "SEV", "APSENERGY": "APE",
}


def pobierz_insiderow():
    """Zakupy insiderów z ostatnich dni (zarząd, >= INSIDER_MIN_ZL). Zwraca {ticker: [dict]}."""
    import json
    import urllib.request
    out = {}
    try:
        req = urllib.request.Request(
            "https://api.bankier.pl/quotes/public/insiders-table/?offset=0&limit=300&transaction_type=kupno",
            headers={"User-Agent": "Mozilla/5.0 (skaner-gpw)", "Accept": "application/json"})
        dane = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
    except Exception as e:
        print("insiderzy: nie udało się pobrać –", e)
        return out
    granica = (dt.date.today() - dt.timedelta(days=INSIDER_DNI)).isoformat()
    for x in dane.get("results", []):
        t = BANKIER_TICKER.get(x.get("symbol", ""))
        funkcja = (x.get("insider_function") or "").lower()
        if not t or "zarząd" not in funkcja or (x.get("message_date") or "") < granica:
            continue
        out.setdefault(t, []).append(dict(data=x["message_date"], wart=float(x.get("value") or 0),
                                          kto=x.get("insider_function") or ""))
    # tylko łączne zakupy >= progu
    return {t: v for t, v in out.items() if sum(i["wart"] for i in v) >= INSIDER_MIN_ZL}


# ---------------------- wskaźniki ----------------------
def rsi_parts(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return up, dn, 100 - 100 / (1 + up / dn.replace(0, np.nan))


def rsi(c, n):
    return rsi_parts(c, n)[2]


def stoch_rsi(c):
    r = rsi(c, 14)
    lo, hi = r.rolling(14).min(), r.rolling(14).max()
    k = (100 * (r - lo) / (hi - lo).replace(0, np.nan)).rolling(3).mean()
    return k, k.rolling(3).mean()


def tr(df):
    pc = df["Close"].shift()
    return pd.concat([df["High"] - df["Low"], (df["High"] - pc).abs(), (df["Low"] - pc).abs()], axis=1).max(axis=1)


def chop(df, n=14):
    rng = df["High"].rolling(n).max() - df["Low"].rolling(n).min()
    return 100 * np.log10(tr(df).rolling(n).sum() / rng.replace(0, np.nan)) / np.log10(n)


def zl(x):
    if x is None or not np.isfinite(x):
        return "-"
    return f"{x:,.2f}".replace(",", " ").replace(".", ",") + " zł"


def pct(x, plus=True):
    return (f"{x:+.1f}" if plus else f"{x:.1f}").replace(".", ",") + "%"


def data_za(dfd, sesji):
    """przybliżona data za N sesji (dni robocze)"""
    return (dfd.index[-1] + pd.offsets.BDay(sesji)).strftime("%d.%m")


# ---------------------- dane ----------------------
def pobierz(symbole, interval, period):
    out = {}
    for i in range(0, len(symbole), 40):
        part = symbole[i:i + 40]
        try:
            raw = yf.download(part, interval=interval, period=period, group_by="ticker",
                              progress=False, auto_adjust=True, threads=True)
        except Exception as e:
            print("błąd pobierania:", e)
            continue
        for s in part:
            try:
                df = raw[s] if isinstance(raw.columns, pd.MultiIndex) else raw
                df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
                if len(df):
                    out[s] = df
            except Exception:
                pass
    print(f"pobrano {interval}: {len(out)}/{len(symbole)}")
    return out


def to_4h(h):
    if h is None or len(h) < 100:
        return None
    h = h.copy()
    if h.index.tz is None:
        h.index = h.index.tz_localize("UTC")
    h.index = h.index.tz_convert("Europe/Warsaw")
    return h.resample("4h", offset="1h").agg(
        {"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}).dropna()


# ---------------------- dane do zakładki „📈 Wykresy” ----------------------
def zapisz_dane_wykresow(D, H, outdir, n_d=520, n_4h=420, M15=None):
    """zapisuje świece (1D i 4H) do docs/dane/<TICKER>.json + lista.json dla strony wykresy.html"""
    import json
    from zoneinfo import ZoneInfo
    od = Path(outdir) / "dane"
    od.mkdir(parents=True, exist_ok=True)
    lista = []

    def rows(df, czas):
        out = []
        for ix, r in df.iterrows():
            out.append([czas(ix)] + [round(float(r[k]), 4) for k in ("Open", "High", "Low", "Close")] + [int(r["Volume"])])
        return out

    def t_dzien(ix):
        return pd.Timestamp(ix).strftime("%Y-%m-%d")

    def t_4h(ix):  # czas lokalny „udający” UTC, żeby wykres pokazywał polskie godziny
        ts = pd.Timestamp(ix)
        if ts.tzinfo is None:
            ts = ts.tz_localize("UTC")
        ts = ts.tz_convert(ZoneInfo("Europe/Warsaw"))
        return int(ts.replace(tzinfo=None).tz_localize("UTC").timestamp())

    for s, df in D.items():
        t = s.replace(".WA", "")
        try:
            dane = {"t": t, "d": rows(df.tail(n_d), t_dzien)}
            h1 = H.get(s) if H else None
            if h1 is not None and len(h1) > 50:
                dane["h1"] = rows(h1.tail(420), t_4h)
            h4 = None
            if h1 is not None and len(h1) > 50:
                x = h1.copy()
                if x.index.tz is None:
                    x.index = x.index.tz_localize("UTC")
                x.index = x.index.tz_convert("Europe/Warsaw")
                # świeca z aukcji zamknięcia (17:00) doklejona do sesji 13–17, żeby nie było „pustych” świec 4h
                x.index = x.index.where(x.index.hour < 17, x.index.normalize() + pd.Timedelta(hours=16))
                h4 = x.resample("4h", offset="1h").agg({"Open": "first", "High": "max", "Low": "min",
                                                         "Close": "last", "Volume": "sum"}).dropna()
            if h4 is not None and len(h4):
                dane["h4"] = rows(h4.tail(n_4h), t_4h)
            m15 = (M15 or {}).get(s)
            if m15 is not None and len(m15) > 50:
                dane["m15"] = rows(m15.tail(340), t_4h)
                m30 = m15.resample("30min").agg({"Open": "first", "High": "max", "Low": "min",
                                                  "Close": "last", "Volume": "sum"}).dropna()
                dane["m30"] = rows(m30.tail(340), t_4h)
            (od / f"{t}.json").write_text(json.dumps(dane, separators=(",", ":")), encoding="utf-8")
            lista.append({"t": t, "n": NAZWY.get(t, "").split("|")[0]})
        except Exception as ex:
            print("wykres – pominięto", t, ex)
    lista.sort(key=lambda x: x["t"])
    (od / "lista.json").write_text(json.dumps({"stan": dt.datetime.now(ZoneInfo("Europe/Warsaw")).strftime("%Y-%m-%d %H:%M"), "spolki": lista},
                                              ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"dane wykresów: {len(lista)} spółek")


# ---------------------- mini-backtest per spółka (⭐) ----------------------
def historia_sygnalow(D, koniec_bez=20):
    """Średni wynik reguł na tej spółce w przeszłości (bez ostatnich 20 sesji)."""
    D = D.iloc[:-koniec_bez] if len(D) > koniec_bez + 150 else None
    if D is None:
        return None, 0
    o, hi, lo, c, v = (D[x].values for x in ("Open", "High", "Low", "Close", "Volume"))
    n = len(c)
    r2 = rsi(D["Close"], 2).values
    s100 = D["Close"].rolling(100).mean().values
    s200 = D["Close"].rolling(200).mean().values
    trend = np.where(np.isfinite(s200), c > s200, c > s100)
    vmed = pd.Series(v).rolling(20).median().shift(1).values
    vavg = pd.Series(v).rolling(20).mean().shift(1).values
    hh = pd.Series(c).rolling(120).max().shift(1).values
    down = pd.Series(np.r_[False, c[1:] < c[:-1]]).rolling(5).sum().values
    ret = np.r_[np.nan, c[1:] / c[:-1] - 1]
    wyn, busy = [], -1
    for t in range(130, n - 8):
        if t <= busy:
            continue
        x = None
        if (r2[t] < 5 and trend[t]) or (down[t] >= 5 and np.isfinite(s100[t]) and c[t] > s100[t]):
            for d in range(t + 1, t + 8):
                if r2[d] > 70 or d == t + 7:
                    x = (c[d] / o[t + 1] - 1, d); break
        elif np.isfinite(hh[t]) and c[t] > hh[t] and v[t] >= 1.5 * vmed[t] and trend[t]:
            x = (c[t + 7] / o[t + 1] - 1, t + 7)
        elif ret[t] >= SPIKE_RET and vavg[t] > 0 and v[t] >= SPIKE_VOL * vavg[t]:
            L = c[t] - 0.618 * (c[t] - c[t - 1])
            for j in range(t + 1, min(t + 16, n - 6)):
                if lo[j] <= L:
                    e = min(o[j], L)
                    for d in range(j, j + 6):
                        if d > j and hi[d] >= hi[t]:
                            x = (max(o[d], hi[t]) / e - 1, d); break
                        if d == j + 5:
                            x = (c[d] / e - 1, d); break
                    break
        if x:
            wyn.append(x[0] - 0.004)
            busy = x[1]
    if not wyn:
        return None, 0
    return float(np.mean(wyn) * 100), len(wyn)


# ---------------------- analiza spółki ----------------------
def analiza(t, D, H, panika_rynku, r2_rynku=50.0, wymus=False):
    if D is None or len(D) < 130:
        return None
    o, hi, lo, c, v = (D[x] for x in ("Open", "High", "Low", "Close", "Volume"))
    close = float(c.iloc[-1])
    obrot = float((c * v).tail(20).median())
    if (obrot < MIN_OBROT or close < 1) and not wymus:
        return None
    atr = float(tr(D).rolling(14).mean().iloc[-1])
    sma100, sma200, sma50 = (float(c.rolling(n).mean().iloc[-1]) for n in (100, 200, 50))
    nad200 = np.isfinite(sma200) and close > sma200
    trend_ok = nad200 if np.isfinite(sma200) else (np.isfinite(sma100) and close > sma100)
    up2, dn2, r2s = rsi_parts(c, 2)
    r2 = float(r2s.iloc[-1])
    au, ad = float(up2.iloc[-1]), float(dn2.iloc[-1])
    # cena zamknięcia, przy której RSI2 jutro przebije 70 (cel wyjścia)
    cel_rsi2 = close + max(0.0, (7 / 3) * ad - au)
    k, d = stoch_rsi(c)
    k1, d1, k0 = float(k.iloc[-1]), float(d.iloc[-1]), float(k.iloc[-2])
    ch = chop(D)
    ch1 = float(ch.iloc[-1])
    ret = c.pct_change()
    vavg = v.rolling(20).mean().shift(1)
    vmed = v.rolling(20).median().shift(1)
    ret5 = float(close / c.iloc[-6] - 1) * 100
    r60 = float(close / c.iloc[-61] - 1) * 100

    # kotwica 52 tygodni (250 sesji)
    h52 = float(c.iloc[-251:-1].max()) if len(c) >= 200 else float("nan")
    od52 = (close / h52 - 1) * 100 if np.isfinite(h52) else float("nan")
    szczyt52 = bool(np.isfinite(h52) and close > h52)
    lo250 = c.rolling(250, min_periods=200).min().shift(1)
    dolek52 = bool((c < lo250).tail(20).any())

    mod, ostrz = [], []
    stop_awaryjny = close - 2 * atr

    # 🔥 PANIKA
    if panika_rynku and ret5 <= -10:
        mod.append(dict(typ="panika", tytul="🔥 PANIKA NA RYNKU – odbicie",
            kup=f"{SESJA['kup']} (do ok. {zl(close * 1.02)})",
            sprzedaj=f"od razu zlecenie z limitem <b>+3% od ceny zakupu</b> (przy zakupie po {zl(close)} → {zl(close * 1.03)}); jeśli nie wejdzie – na zamknięciu {data_za(D, 10)}",
            stop="bez stopu (w testach stopy szkodziły) – trzymaj małą pozycję",
            opis=f"Indeks małych spółek mocno wyprzedany, spółka {pct(ret5)} w 5 sesji."))

    # 🚀 WYSTRZAŁ – ostatni skok w oknie
    n = len(c)
    for s in range(n - 1, max(n - 1 - SPIKE_OKNO, 21), -1):
        if ret.iloc[s] >= SPIKE_RET and vavg.iloc[s] > 0 and v.iloc[s] >= SPIKE_VOL * vavg.iloc[s]:
            Cs, Cpre, Hs = float(c.iloc[s]), float(c.iloc[s - 1]), float(hi.iloc[s])
            gain = Cs - Cpre
            L618, L382 = Cs - 0.618 * gain, Cs - 0.382 * gain
            dni = n - 1 - s
            wyp = [j for j in range(s + 1, n) if lo.iloc[j] <= L618]
            wyp382 = [j for j in range(s + 1, n) if lo.iloc[j] <= L382]
            odd = (Cs - close) / gain * 100
            odd_txt = f"Oddane {odd:.0f}% skoku." if odd >= 0 else "Kurs wciąż wyżej niż w dniu skoku."
            info = (f"Wystrzał {D.index[s]:%d.%m} ({dni} ses. temu): {pct(ret.iloc[s] * 100)} przy "
                    f"{v.iloc[s] / vavg.iloc[s]:.1f}× wolumenie. {odd_txt}")
            if close < Cpre - 0.5 * atr:
                ostrz.append("⛔ Po wystrzale kurs spadł poniżej ceny sprzed skoku – historia się skończyła, odpuść.")
            elif wyp:
                j = wyp[0]
                po = n - 1 - j
                if po <= 5:
                    e = min(float(o.iloc[j]), L618)
                    mod.append(dict(typ="wystrzal", tytul="🚀 PO WYSTRZALE – zlecenie wypełnione",
                        kup=f"wypełnione {D.index[j]:%d.%m} po ok. {zl(e)} ({pct((close / e - 1) * 100)} od wejścia)",
                        sprzedaj=f"z limitem <b>{zl(e * 1.02)}</b> (+2% od wejścia) albo na zamknięciu {data_za(D, 10 - po)}",
                        stop=f"awaryjny {zl(Cpre - 0.5 * atr)}", opis=info, aktywny=False))
            elif dni <= SPIKE_OKNO:
                if wyp382:
                    odl = (close / L618 - 1) * 100
                    kup_txt = (f"płytszy limit {zl(L382)} wypełniony {D.index[wyp382[0]]:%d.%m}; głębszy <b>{zl(L618)}</b> "
                               f"(61,8% korekty) wciąż czeka · kurs jest {pct(odl)} nad nim")
                else:
                    odl = (close / L382 - 1) * 100
                    kup_txt = (f"dwa zlecenia z limitem, po pół pozycji: <b>{zl(L382)}</b> (38,2% korekty – wchodzi w ok. 3 z 4 "
                               f"przypadków) i <b>{zl(L618)}</b> (61,8% – w ok. 6 z 10) · kurs jest {pct(odl)} nad pierwszym")
                mod.append(dict(typ="wystrzal", tytul=("🚀 PO WYSTRZALE – nie goń! Ustaw limity" if dni == 0
                                                      else "🚀 PO WYSTRZALE – czekaj na limit"),
                    kup=kup_txt,
                    sprzedaj=f"z limitem <b>+2% od każdej ceny zakupu</b> ({zl(L382)} → {zl(L382 * 1.02)}, {zl(L618)} → {zl(L618 * 1.02)}) albo po 10 sesjach od zakupu",
                    stop=f"awaryjny {zl(Cpre - 0.5 * atr)} (pod ceną sprzed skoku)",
                    opis=info + f" Zlecenie ważne do ok. {data_za(D, SPIKE_OKNO - dni)}.", odl=odl, aktywny=True,
                    limit=float(L618)))
            break

    # 📉 5 SPADKÓW
    spadki = int((c.diff().tail(5) < 0).sum())
    if spadki == 5 and np.isfinite(sma100) and close > sma100:
        mod.append(dict(typ="5spadkow", tytul="📉 5 SPADKÓW Z RZĘDU w trendzie",
            kup=f"{SESJA['kup']} (do ok. {zl(close * 1.01)})",
            sprzedaj=f"gdy RSI2 &gt; 70 – dziś to zamknięcie ≥ {zl(cel_rsi2)}; najpóźniej {data_za(D, 7)}",
            stop=f"awaryjny {zl(stop_awaryjny)}", opis=f"Kurs {pct((close / sma100 - 1) * 100)} nad SMA100."))

    # 📉 MOCNE COFNIĘCIE w trendzie (spółka −8% w 5 sesji, nad SMA200, RSI2 < 10)
    if r2 < 10 and nad200 and ret5 <= -8 and not any(m["typ"] == "panika" for m in mod):
        mod.append(dict(typ="cofniecie", tytul="📉 MOCNE COFNIĘCIE w trendzie",
            kup=f"{SESJA['kup']} (do ok. {zl(close * 1.01)})",
            sprzedaj=f"od razu zlecenie z limitem <b>+3% od ceny zakupu</b> (przy {zl(close)} → {zl(close * 1.03)}); jeśli nie wejdzie – na zamknięciu {data_za(D, 10)}",
            stop="bez stopu (w testach stopy szkodziły) – mała pozycja",
            opis=f"Spółka {pct(ret5)} w 5 sesji, RSI2 = {r2:.0f}, kurs nadal nad SMA200."))

    # 📉 RSI2 < 5 w trendzie
    if r2 < 5 and trend_ok and not any(m["typ"] in ("5spadkow", "panika", "cofniecie") for m in mod):
        blisko = bool(np.isfinite(od52) and od52 > -10)
        mod.append(dict(typ="rsi2", tytul="📉 RSI2 &lt; 5 w trendzie" + (" (blisko szczytu – słabsze)" if blisko else ""),
            kup=f"{SESJA['kup']} (do ok. {zl(close * 1.01)})",
            sprzedaj=f"gdy RSI2 &gt; 70 – dziś to zamknięcie ≥ {zl(cel_rsi2)}; najpóźniej {data_za(D, 7)}",
            stop=f"awaryjny {zl(stop_awaryjny)}", slabe=blisko,
            opis=f"RSI2 = {r2:.1f}, kurs nad SMA200" + (f", {pct(od52)} od rocznego szczytu." if np.isfinite(od52) else ".")))

    # 🧹 filtry z badania 26.12.2026 (portfel 2014–2026): takie sygnały robiły większość dużych strat
    mom = MOMENT.get(t)
    slaby_moment = mom is None or mom < 0.5
    for m in mod:
        pow = []
        if m["typ"] in ("panika", "rsi2") and slaby_moment:
            pow.append("spółka słabsza od połowy rynku przez ostatnie pół roku")
        if m["typ"] in ("panika", "wystrzal") and dolek52:
            pow.append("świeży dołek 52 tyg.")
        if m["typ"] == "wystrzal" and not nad200:
            pow.append("kurs pod SMA200")
        if m["typ"] in ("rsi2", "5spadkow") and WYK.get(t, {}).get("pkt", 1) < 0.3:
            pow.append("brzydki wykres (ocena 1–3 na 10) – w testach takie odbicia traciły")
        if m["typ"] == "chop":
            pow.append("ta reguła w 13-letniej symulacji portfela pogarszała wynik")
        if pow:
            m["slabe"] = m["poza"] = True
            m["opis"] += f" 🧹 <b>Poza planem:</b> {', '.join(pow)}."
        elif m["typ"] == "wybicie":
            m["opis"] += " ℹ️ Wybicia są poza planem gry – to osobna, bardziej ryzykowna gra (zyskowna co druga transakcja)."

    # 🎯 wejście z limitem 3% poniżej zamknięcia (badanie 26.12.2026) – informacja przy regułach odbicia
    for m in mod:
        if m["typ"] in ("rsi2", "5spadkow", "cofniecie") and not SESJA.get("trwa"):
            m["opis"] += (f" 🎯 <b>Według planu:</b> zlecenie kupna z limitem {zl(close * 0.97)} (−3% od zamknięcia), ważne "
                          f"tylko {nastepna_sesja(pd.Timestamp(D.index[-1]).date()):%d.%m}; niewypełnione – odpuść. W testach wchodzi ok. co "
                          "trzecie, ale średni zysk na transakcję jest 2–3× większy niż przy kupnie na otwarciu.")

    # 📈 WYBICIE na szczyt 120 sesji
    hh = float(c.iloc[-121:-1].max())
    if close > hh and v.iloc[-1] >= 1.5 * vmed.iloc[-1] and nad200:
        roczny = szczyt52 or not np.isfinite(h52)
        mod.append(dict(typ="wybicie", tytul=("📈 WYBICIE na roczny szczyt (52 tyg.)" if roczny
                                              else "📈 Wybicie na szczyt 120 sesji (nie roczny – słabsze)"),
            kup=f"{SESJA['kup']} (do ok. {zl(close * 1.02)})",
            sprzedaj=f"po 10 sesjach ({data_za(D, 10)}), a gdy idzie dobrze – nawet do 20 sesji; albo stop kroczący: najwyższe zamknięcie − 2×ATR",
            stop=f"stop kroczący, dziś {zl(close - 2 * atr)}", slabe=not roczny,
            opis=(f"Poprzedni szczyt {zl(hh)}, wolumen {v.iloc[-1] / vmed.iloc[-1]:.1f}× mediany."
                  + ("" if roczny else f" Do rocznego szczytu brakuje {pct(-od52, plus=False)} – w testach takie wybicia dawały tylko ok. +0,5%."))))
        if atr / close * 100 > 5:
            ostrz.append(f"⚠️ Duża zmienność ({atr / close * 100:.1f}% dziennie) – wybicie to tu loteria: w testach co 5. "
                         "transakcja traciła ponad 10%. Najwyżej pół pozycji.".replace(".", ",", 1))

    # 🌀 CHOP rozładowanie przy wyprzedanym rynku (k4 tylko informacyjnie)
    k4 = None
    H4 = to_4h(H)
    if H4 is not None and len(H4) > 60:
        k4 = float(stoch_rsi(H4["Close"])[0].iloc[-1])
    rozl = ch.tail(10).max() > 60 and ch1 < 50
    if rozl and trend_ok and r2_rynku < 30 and not any(m["typ"] == "panika" for m in mod):
        mod.append(dict(typ="chop", tytul="🌀 CHOP rozładowanie + rynek wyprzedany",
            kup=f"{SESJA['kup']} (do ok. {zl(close * 1.01)})",
            sprzedaj=f"od razu zlecenie z limitem <b>+3% od ceny zakupu</b> (przy {zl(close)} → {zl(close * 1.03)}); jeśli nie wejdzie – na zamknięciu {data_za(D, 10)}",
            stop="bez stopu (w testach stopy szkodziły) – mała pozycja",
            opis=f"CHOP spadł z {ch.tail(10).max():.0f} do {ch1:.0f}, RSI2 rynku {r2_rynku:.0f} (&lt; 30), kurs w trendzie."))

    # ⛔ ostrzeżenia
    for j in range(n - 3, n):
        if ret.iloc[j] <= -0.10 and vavg.iloc[j] > 0 and v.iloc[j] >= 3 * vavg.iloc[j]:
            ostrz.append(f"⛔ Krach {D.index[j]:%d.%m} ({pct(ret.iloc[j] * 100)} na wolumenie) – nie łap noża (w teście średnio −3,9%).")
            break
    if ret.iloc[-1] >= SPIKE_RET and v.iloc[-1] >= SPIKE_VOL * (vavg.iloc[-1] or 1):
        ostrz.append("⛔ Dziś wystrzał – NIE kupuj jutro rano (gonienie traci 1–3%). Ustaw limit na 61,8% korekty.")

    if dolek52 and not any(m["typ"] == "panika" for m in mod):
        ostrz.append("⚠️ Nowy dołek 52 tyg. w ostatnich 20 sesjach – w testach takie spółki dalej przegrywały z rynkiem "
                     "(o 1–2,7 pkt w 2–4 tygodnie). Nie łap spadającego noża.")

    # 👔 insiderzy
    ins = INSIDERZY.get(t)
    insider = None
    if ins:
        suma = sum(i["wart"] for i in ins)
        ost = max(i["data"] for i in ins)
        ret20 = float(close / c.iloc[-21] - 1) * 100
        tys = f"{suma / 1000:,.0f}".replace(",", " ")
        if ret20 < -5:
            ostrz.append(f"⚠️ Zarząd kupił akcje ({ost[8:10]}.{ost[5:7]}, {tys} tys. zł) po spadku kursu "
                         f"({pct(ret20)} w 20 sesji) – w teście takie zakupy NIE pomagały (średnio −3% vs rynek).")
        else:
            insider = f"👔 Zarząd kupił akcje: {tys} tys. zł (ostatnio {ost[8:10]}.{ost[5:7]}) – w teście ok. +1% ponad rynek w 2 tyg."

    wyjscie = k1 >= EXIT_K
    sr_hist, n_hist = historia_sygnalow(D)
    return dict(spolka=t, data=f"{D.index[-1]:%Y-%m-%d}", kurs=close, atr=atr / close * 100, obrot=obrot, mod=mod, ostrz=ostrz,
                wyjscie=wyjscie, k1=k1, k4=k4, r2=r2, ch1=ch1, nad200=nad200, r60=r60,
                od52=od52, szczyt52=szczyt52, dolek52=dolek52,
                sektor=SEKTOR_SPOLKI.get(t, "Inne"), sr_hist=sr_hist, n_hist=n_hist, insider=insider)


# ---------------------- raport ----------------------
CSS = """
.biore{margin-top:10px;padding:8px 14px;border-radius:10px;border:1px solid var(--ln);background:transparent;color:var(--tx);font:600 14.5px system-ui,sans-serif;cursor:pointer}.biore.on{background:rgba(61,220,151,.16);border-color:var(--acc);color:var(--acc)}
h1 .tabw{display:inline-block;margin-top:4px}
.tabw{font-size:.55em;margin-left:10px;padding:4px 10px;border:1px solid var(--ln);border-radius:8px;color:var(--acc);text-decoration:none;vertical-align:middle}.wyk{margin-left:5px;text-decoration:none;font-size:.85em}
:root{--bg:#0f1115;--card:#171a21;--tx:#eef0f4;--mut:#9aa1b1;--ln:#2a2f3a;--acc:#3ddc97;--warn:#f5b84b;--bad:#f06a6a;--blue:#7aa2ff;--gold:#f5c84b}
@media (prefers-color-scheme: light){:root{--bg:#f4f5f7;--card:#fff;--tx:#12151c;--mut:#5d6474;--ln:#e0e3e9;--acc:#0e9a63;--warn:#b77c08;--bad:#d03f3f;--blue:#3a64d8;--gold:#c99a10}}
*{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.5 system-ui,Segoe UI,Arial,sans-serif}
.wrap{max-width:820px;margin:0 auto;padding:18px 16px 40px}
h1{margin:0;font-size:22px} .sub{color:var(--mut);font-size:13.5px;margin:2px 0 14px}
h2{font-size:18px;margin:26px 0 10px} h2 small{font-weight:400;color:var(--mut);font-size:13.5px}
.box{padding:11px 14px;border-radius:12px;margin:0 0 10px;border:1px solid var(--ln);font-size:15px}
.ok{background:rgba(61,220,151,.10)} .warnb{background:rgba(245,184,75,.13)} .badb{background:rgba(240,90,90,.14)}
/* TOP 5 */
.top{display:flex;gap:12px;background:var(--card);border:1px solid var(--ln);border-radius:16px;padding:14px;margin-bottom:12px}
.top.r1{border:2px solid var(--acc)}
.nr{flex:none;width:38px;height:38px;border-radius:50%;background:var(--acc);color:#04130c;font-weight:800;font-size:19px;display:grid;place-items:center}
.top:not(.r1) .nr{background:rgba(127,127,127,.18);color:var(--tx)}
.tb{flex:1;min-width:0}
.th{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.th a{font-size:23px;font-weight:800;color:var(--tx);text-decoration:none} .th a:hover{color:var(--acc)}
.th .kurs{margin-left:auto;font-size:17px;font-weight:600}
.sila{color:var(--gold);letter-spacing:1px;font-size:15px}
.tt{font-weight:600;margin:2px 0 10px;color:var(--mut)}
.tg{display:grid;gap:8px}
.tg div{padding:8px 11px;border-radius:10px;background:rgba(127,127,127,.08);font-size:15px}
.tg span{display:inline-block;min-width:82px;font-size:12px;font-weight:800;letter-spacing:.5px}
.tg .kp span{color:var(--acc)} .tg .sp span{color:var(--blue)} .tg .st span{color:var(--bad)}
.tw{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.bd{font-size:12.5px;padding:3px 9px;border-radius:12px;background:rgba(127,127,127,.14);color:var(--mut)}
.bd.g{background:rgba(61,220,151,.14);color:var(--acc)} .bd.b{background:rgba(122,162,255,.15);color:var(--blue)}
.bd.y{background:rgba(245,200,75,.16);color:var(--gold)} .bd.r{background:rgba(240,90,90,.14);color:var(--bad);font-weight:700}
/* lista */
.ctl{display:flex;flex-wrap:wrap;gap:7px;margin:4px 0 12px}
.ctl button{background:var(--card);color:var(--tx);border:1px solid var(--ln);border-radius:20px;padding:7px 12px;font:inherit;font-size:14px;cursor:pointer}
.ctl button.on{background:var(--acc);border-color:var(--acc);color:#05140d;font-weight:700}
.k{background:var(--card);border:1px solid var(--ln);border-radius:14px;padding:12px 14px;margin-bottom:10px}
.kh{display:flex;align-items:center;gap:9px;flex-wrap:wrap}
.kh a{font-size:19px;font-weight:800;color:var(--tx);text-decoration:none} .kh a:hover{color:var(--acc)}
.kh .kurs{margin-left:auto;font-weight:600}
.tag{font-size:12px;padding:2px 8px;border-radius:10px;background:rgba(127,127,127,.14);color:var(--mut)}
.mod{margin-top:9px;padding:9px 11px;border-radius:11px;border-left:4px solid var(--acc);background:rgba(61,220,151,.07)}
.mod.wystrzal{border-color:var(--blue);background:rgba(122,162,255,.08)} .mod.panika{border-color:var(--bad);background:rgba(240,90,90,.08)}
.mod.chop{border-color:var(--mut);background:rgba(127,127,127,.07)}
.mod h3{margin:0 0 5px;font-size:15px}
.plan{display:grid;grid-template-columns:auto 1fr;gap:3px 10px;font-size:14.5px}
.plan .l{color:var(--mut);font-weight:600} .op{color:var(--mut);font-size:13px;margin-top:6px}
.ost{margin-top:8px;padding:8px 10px;border-radius:10px;background:rgba(240,90,90,.12);color:var(--bad);font-size:14px}
.ins{margin-top:8px;padding:8px 10px;border-radius:10px;background:rgba(122,162,255,.12);color:var(--blue);font-size:14px}
.ex{margin-top:8px;padding:8px 10px;border-radius:10px;background:rgba(245,184,75,.13);font-size:14px}
.info{color:var(--mut);font-size:12.5px;margin-top:8px}
details{background:var(--card);border:1px solid var(--ln);border-radius:14px;padding:10px 14px;margin:12px 0}
summary{cursor:pointer;font-weight:700;font-size:15.5px}
details[open] summary{margin-bottom:10px}
details .k{border-color:var(--ln);background:var(--bg)}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{background:var(--bg);border:1px solid var(--ln);border-radius:16px;padding:5px 10px;font-size:13.5px}
.chip.top3{border-color:var(--acc)} .chip.top3 b{color:var(--acc)}
.leg{color:var(--mut);font-size:14px;line-height:1.6}
.stopka{color:var(--mut);font-size:12.5px;margin-top:20px;text-align:center}
.szuk{display:flex;gap:8px;margin:0 0 6px} .szuk input{flex:1;min-width:0;background:var(--card);color:var(--tx);border:1px solid var(--ln);border-radius:12px;padding:11px 13px;font:inherit;font-size:16px}
.szuk input:focus{outline:2px solid var(--acc);border-color:var(--acc)} .szuk button{background:var(--card);color:var(--mut);border:1px solid var(--ln);border-radius:12px;padding:0 14px;font:inherit;cursor:pointer}
.tb .wer+.tg{margin-top:8px}
.wer{margin-top:8px;padding:8px 10px;border-radius:10px;font-size:14.5px;font-weight:600}
.wer.ex{background:rgba(245,184,75,.16)} .wer.ost{background:rgba(240,90,90,.12);color:var(--bad)} .wer.okb{background:rgba(61,220,151,.12);color:var(--acc)} .wer.neu{background:rgba(127,127,127,.10);color:var(--mut);font-weight:500}
.nazwa{color:var(--mut);font-size:13.5px}
details.deb{margin:10px 0 0;padding:8px 11px;background:rgba(127,127,127,.07);border-radius:11px;border:1px solid var(--ln)}
details.deb summary{font-size:14.5px;font-weight:600} details.deb[open] summary{margin-bottom:8px}
.wv{padding:2px 8px;border-radius:10px;font-size:12.5px} .wv.okb{background:rgba(61,220,151,.16);color:var(--acc)} .wv.ex{background:rgba(245,184,75,.2)} .wv.ost{background:rgba(240,90,90,.14);color:var(--bad)} .wv.neu{background:rgba(127,127,127,.14)}
.dr{font-size:14px;margin:6px 0} .dr ul{margin:3px 0 0;padding-left:20px} .dr li{margin:2px 0}
.tw2{width:100%;border-collapse:collapse;font-size:14px} .tw2 td,.tw2 th{padding:5px 6px;border-bottom:1px solid var(--ln);text-align:left}
.tw2 th{color:var(--mut);font-weight:600;font-size:12.5px}
@media (max-width:560px){.top{padding:12px;gap:9px}.nr{width:30px;height:30px;font-size:16px}.tg span{display:block;min-width:0}.th a{font-size:21px}}
"""

NAZWA = {"panika": "Odbicie po panice na rynku", "wystrzal": "Wejście na korekcie po wystrzale",
         "cofniecie": "Mocne cofnięcie w trendzie (wysoka skuteczność)",
         "5spadkow": "5 spadków z rzędu w trendzie", "rsi2": "Mocne wyprzedanie w trendzie (RSI2)",
         "wybicie": "Wybicie na nowy szczyt", "chop": "CHOP rozładowanie przy wyprzedanym rynku"}

INSIDERZY = {}
BRAK_POZ = []
DEBATY = {}
SPREAD = {}  # spółka -> typowy spread w % (mediana z ostatnich 20 pomiarów w trakcie sesji)
WYK = {}     # spółka -> ocena wyglądu wykresu (ocena_wykresu.py), ustawiane w main()
MOMENT = {}  # spółka -> miejsce (0–1) w rankingu siły z ostatnich ~6 miesięcy, ustawiane w main()
SESJA = {"kup": "jutro na otwarciu"}  # ustawiane w main() wg daty danych

# dni bez sesji na GPW (poza weekendami)
SWIETA_GPW = {"2026-12-24", "2026-12-25", "2026-12-31", "2027-01-01", "2027-01-06", "2027-03-26", "2027-03-29",
              "2027-05-03", "2027-05-27", "2027-11-01", "2027-11-11", "2027-12-24"}


def sesja_trwa(t):
    """True od 9:00 do 17:20 w dniu sesji (Yahoo podaje kursy z ok. 15-min opóźnieniem, fixing kończy się po 17:00)"""
    return czy_sesja(t.date()) and (9, 0) <= (t.hour, t.minute) < (17, 20)


def czy_sesja(d):
    return d.weekday() < 5 and d.isoformat() not in SWIETA_GPW


def nastepna_sesja(d):
    d = d + dt.timedelta(days=1)
    while not czy_sesja(d):
        d += dt.timedelta(days=1)
    return d


def oczekiwana_sesja(teraz):
    """ostatnia sesja, która powinna już być w danych (dzisiejsza od 10:00, inaczej poprzednia)"""
    d = teraz.date()
    if czy_sesja(d) and teraz.hour >= 10:
        return d
    d -= dt.timedelta(days=1)
    while not czy_sesja(d):
        d -= dt.timedelta(days=1)
    return d


def uzupelnij_luki(D, H, dni=15):
    """Yahoo czasem gubi świecę dzienną (np. 19.11.2026) – odtwarzamy ją z danych godzinowych."""
    luki = {}
    for s, df in D.items():
        h = H.get(s)
        if h is None or not len(h) or not len(df):
            continue
        h = h.copy()
        if h.index.tz is None:
            h.index = h.index.tz_localize("UTC")
        h.index = h.index.tz_convert("Europe/Warsaw")
        dz = h.groupby(h.index.date).agg({"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"})
        dz.index = pd.to_datetime(dz.index)
        if df.index.tz is not None:
            dz.index = dz.index.tz_localize(df.index.tz)
        start = df.index[-1] - pd.Timedelta(days=dni)
        brak = [d for d in dz.index if d > start and d not in df.index]
        if brak:
            D[s] = pd.concat([df, dz.loc[brak]]).sort_index()
            for d in brak:
                luki.setdefault(d.date(), 0)
                luki[d.date()] += 1
    return luki
DEBATA_DNI = 6   # jak długo debata jest „świeża” i pokazywana na karcie


def wczytaj_debaty(plik):
    """docs/debaty.json – zapisywany przez zespół agentów (analityk, byk, niedźwiedź, ryzyko)."""
    import json
    try:
        d = json.loads(Path(plik).read_text(encoding="utf-8"))
    except Exception:
        return {}
    dzis = dt.date.today()
    out = {}
    for t, v in d.items():
        try:
            if (dzis - dt.date.fromisoformat(v["data"])).days <= DEBATA_DNI:
                out[t.upper()] = v
        except Exception:
            pass
    return out


def debata_html(t):
    v = DEBATY.get(t)
    if not v:
        return ""
    e = lambda x: html.escape(str(x))
    lista = lambda xs: "".join(f"<li>{e(x)}</li>" for x in (xs if isinstance(xs, list) else [xs]) if x)
    klasa = {"bez zastrzeżeń": "okb", "z zastrzeżeniami": "ex", "poważne zastrzeżenia": "ost"}.get(v.get("werdykt", ""), "neu")
    zr = " · ".join(f'<a href="{e(z.get("u", ""))}" target="_blank" rel="noopener">{e(z.get("t", "źródło"))}</a>'
                    for z in v.get("zrodla", [])[:5] if str(z.get("u", "")).startswith("http"))
    return (f'<details class="deb"><summary>🗣️ Debata agentów · {e(v["data"][8:10])}.{e(v["data"][5:7])} · '
            f'<span class="wv {klasa}">{e(v.get("werdykt", "–"))}</span></summary>'
            f'<div class="dr"><b>🧾 Analityk:</b> {e(v.get("analityk", ""))}</div>'
            f'<div class="dr"><b>🐂 Byk:</b><ul>{lista(v.get("byk", []))}</ul></div>'
            f'<div class="dr"><b>🐻 Niedźwiedź:</b><ul>{lista(v.get("niedzwiedz", []))}</ul></div>'
            f'<div class="dr"><b>⚖️ Ryzyko:</b> {e(v.get("ryzyko", ""))}</div>'
            f'{f"<div class=info>Źródła: {zr}</div>" if zr else ""}</details>')


def przycisk(t, kurs, skad):
    """„👍 biorę” – wybór zapisuje się tylko w przeglądarce użytkownika (strona wybory.html liczy wyniki)."""
    return (f'<button class="biore" data-b="{t}" data-c="{kurs:.4f}" data-y="{skad}" data-d="{SESJA.get("dane") or ""}">👍 biorę</button>')


def zapisz_kursy(D, plik, n=90):
    """Otwarcia i zamknięcia z ostatnich sesji – dla strony „Moje wybory”."""
    import json
    dni = sorted({d for df in D.values() for d in df.index[-n:]})[-n:]
    kt = lambda v: [None if x != x else round(float(x), 4) for x in v]
    out = {s[:-3]: [kt(df["Open"].reindex(dni)), kt(df["Close"].reindex(dni))] for s, df in D.items()}
    Path(plik).write_text(json.dumps(dict(dni=[f"{pd.Timestamp(d):%Y-%m-%d}" for d in dni], k=out), separators=(",", ":")), encoding="utf-8")


def zmierz_spready(tickery, plik):
    """Spread = główny koszt w XTB (prowizja 0%). Pomiar tylko w trakcie sesji, trzymamy 20 ostatnich."""
    import json
    from zoneinfo import ZoneInfo
    p = Path(plik)
    try:
        S = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        S = {}
    t = dt.datetime.now(ZoneInfo("Europe/Warsaw"))
    if sesja_trwa(t) and (9, 30) <= (t.hour, t.minute) <= (17, 5):
        try:
            from yfinance.data import YfData
            n = 0
            for i in range(0, len(tickery), 50):
                j = YfData().get_raw_json("https://query1.finance.yahoo.com/v7/finance/quote",
                                          params={"symbols": ",".join(f"{x}.WA" for x in tickery[i:i + 50]), "formatted": "false"})
                for q in j["quoteResponse"]["result"]:
                    b, a = q.get("bid") or 0, q.get("ask") or 0
                    swieze = dt.datetime.fromtimestamp(q.get("regularMarketTime", 0), ZoneInfo("Europe/Warsaw")).date() == t.date()
                    if swieze and 0 < b <= a < b * 1.2:
                        k = q["symbol"][:-3]
                        S[k] = (S.get(k, []) + [round((a / b - 1) * 100, 2)])[-20:]
                        n += 1
            p.write_text(json.dumps(S, separators=(",", ":")), encoding="utf-8")
            print(f"spready: {n} pomiarów")
        except Exception as ex:
            print("spready: błąd pomiaru", ex)
    SPREAD.update({k: float(np.median(v)) for k, v in S.items() if v})


def linia_spreadu(t):
    x = SPREAD.get(t)
    if x is None:
        return ""
    ile = f"{x:.1f}".replace(".", ",") if x >= 0.1 else "poniżej 0,1"
    if x < 0.4:
        return f'<div class="wer neu">💸 Spread ok. {ile}% – tanio wejść i wyjść</div>'
    if x < 1:
        return f'<div class="wer neu">💸 Spread ok. {ile}% – kupuj i sprzedawaj zleceniem z limitem</div>'
    return (f'<div class="wer ex">💸 Spread ok. {ile}% – drogo. Wejście i wyjście „od ręki” zjada tyle z zysku. '
            'Tylko zlecenia z limitem, bez podbijania ceny.</div>')


def linia_wykresu(t):
    """Krótka linia wysoko na karcie: ocena wykresu, układ, wolumen i werdykt debaty."""
    w, cz = WYK.get(t), []
    if w:
        kl = "okb" if w["ocena"] >= 8 else "ost" if w["ocena"] <= 2 else "neu"
        op = " · ".join(x for x in (("➕ " + w["plus"]) if w["plus"] else "", ("➖ " + w["minus"]) if w["minus"] else "") if x)
        cz.append(f'<div class="wer {kl}">📐 <b>Wykres {w["ocena"]}/10</b>{" · " + op if op else ""}</div>')
        u = w["uklad"]
        if u:
            if u["stan"] == "przed":
                txt = f'👀 {u["opis"]}. Wybicie: zamknięcie powyżej <b>{zl(u["poziom"])}</b>, najlepiej na wolumenie ponad 2× średniej.'
            elif u["vr"] > 2:
                txt = f'🚩 Wybicie z układu na wolumenie {u["vr"]:.1f}× średniej ({u["opis"]}).'.replace(".", ",", 1)
            else:
                txt = f'🚩 Wybicie z układu, ale wolumen tylko {u["vr"]:.1f}× średniej – słabszy sygnał ({u["opis"]}).'.replace(".", ",", 1)
            cz.append(f'<div class="wer neu">{txt}</div>')
    v = DEBATY.get(t)
    if v and v.get("werdykt"):
        kl = {"bez zastrzeżeń": "okb", "poważne zastrzeżenia": "ost"}.get(v["werdykt"], "ex")
        cz.append(f'<div class="wer {kl}">🗣️ Debata {v["data"][8:10]}.{v["data"][5:7]}: <b>{html.escape(v["werdykt"])}</b></div>')
    return "".join(cz) + linia_spreadu(t)


def sekcja_ladne(wyniki):
    """Spółki z układem na wykresie: świeże wybicia i te tuż przed wybiciem (ocena wykresu 9–10)."""
    kurs = {r["spolka"]: r["kurs"] for r in wyniki}
    A = [(t, w) for t, w in WYK.items() if t in kurs and w["uklad"] and w["ocena"] >= 9]
    wyb = sorted([x for x in A if x[1]["uklad"]["stan"] == "wybicie"], key=lambda x: -x[1]["uklad"]["vr"])
    prz = sorted([x for x in A if x[1]["uklad"]["stan"] == "przed"], key=lambda x: -x[1]["pkt"])[:6]
    if not wyb and not prz:
        return ""
    h = ""
    for t, w in wyb + prz:
        u = w["uklad"]
        naz = html.escape(NAZWY.get(t, "").split("|")[0])
        if u["stan"] == "wybicie":
            mocne = u["vr"] > 2
            kl, st = ("okb", "🚩 wybicie potwierdzone wolumenem") if mocne else ("neu", "🚩 wybicie bez wolumenu – słabsze")
            krot = f"{u['vr']:.1f}".replace(".", ",")
            tr = f'Zamknięcie ponad {zl(u["poziom"])}, wolumen {krot}× średniej. '
            tr += "W testach: kupno na otwarciu następnej sesji i trzymanie 20 sesji." if mocne else "W testach takie wybicia dawały niewiele – poczekaj na wolumen."
        else:
            kl, st = "ex", f'👀 {(u["poziom"] / kurs[t] - 1) * 100:.1f}% do wybicia'.replace(".", ",")
            ile = f"{2 * u['vm']:,.0f}".replace(",", " ")
            tr = (f'Czekaj na zamknięcie powyżej <b>{zl(u["poziom"])}</b> i obrót ponad {ile} akcji (2× średniej).')
        h += (f'<div class="k"><div class="kh"><a href="wykresy.html#{t}">{t}</a><span class="nazwa">{naz}</span>'
              f'<span class="tag">📐 {w["ocena"]}/10</span><span class="kurs">{zl(kurs[t])}</span></div>'
              f'<div class="wer {kl}">{st}</div>{linia_spreadu(t)}<div class="info">{u["opis"][0].upper() + u["opis"][1:]}. {tr}</div>{przycisk(t, kurs[t], "wykres")}</div>')
    return ('<h2>👀 Ładne wykresy <small>układ tuż przed wybiciem albo świeże wybicie – w obserwacji</small></h2>'
            '<div class="box">W testach 2017–2026 wybicie z układu przy ocenie wykresu 9–10 i wolumenie ponad 2× dawało średnio ok. +2,2% '
            'w 20 sesji, ale zyskowna była tylko co druga transakcja. To dłuższa gra niż plan i osobna pula pieniędzy.</div>' + h)


def zapisz_uklady(wyniki, plik):
    """Dziennik wybić z układów (docs/uklady.csv) – do oceny na żywo przez agenta niedzielnego."""
    p = Path(plik)
    J = pd.read_csv(p, dtype=str) if p.exists() else pd.DataFrame(columns=["data", "spolka", "kurs", "poziom", "ocena", "wolumen_x", "uklad"])
    nowe = []
    for r in wyniki:
        w = WYK.get(r["spolka"])
        if w and w["uklad"] and w["uklad"]["stan"] == "wybicie" and not ((J.data == r["data"]) & (J.spolka == r["spolka"])).any():
            u = w["uklad"]
            nowe.append(dict(data=r["data"], spolka=r["spolka"], kurs=round(r["kurs"], 4), poziom=round(u["poziom"], 4),
                             ocena=w["ocena"], wolumen_x=round(u["vr"], 2), uklad=u["opis"].split(":")[0]))
    if nowe:
        pd.concat([J, pd.DataFrame(nowe)], ignore_index=True).to_csv(p, index=False)
    print(f"układy: dopisano {len(nowe)} wybić")


def ocena(r):
    """Punkty do rankingu TOP 5: siła reguły z testów + dodatki. None = nie do kupna."""
    if any(x.startswith("⛔") for x in r["ostrz"]):
        return None, None
    kup = [m for m in r["mod"] if m.get("aktywny", True)]
    if not kup:
        return None, None
    m = max(kup, key=lambda m: (not m.get("poza"), PRIORYTET[m["typ"]]))
    p = float(PRIORYTET[m["typ"]])
    if m.get("slabe"):          # wybicie nie na roczny szczyt / RSI2 tuż pod szczytem – w testach słabe
        p -= 18
    elif m["typ"] == "rsi2":
        p += 6
    if m["typ"] == "wystrzal":  # daleko od limitu = mała szansa wypełnienia
        p -= min(30.0, max(0.0, m.get("odl", 0) - 3) * 3)
    if r.get("insider"):
        p += 8
    if r.get("gwiazda"):
        p += 6
    if r["sr_hist"] is not None and r["n_hist"] >= 3:
        p += max(-6.0, min(6.0, r["sr_hist"] * 2))
    if any(x.startswith("⚠️") for x in r["ostrz"]):
        p -= 8
    if r["wyjscie"]:
        p -= 5
    return p, m


def pozycja(r):
    if r["atr"] > 5:
        return '<span class="bd r">½ pozycji – duża zmienność</span>'
    return '<span class="bd g">pełna pozycja</span>'


def kropki(p):
    n = 3 if p >= 80 else 2 if p >= 55 else 1
    return "★" * n + "☆" * (3 - n)


def karta_top(i, r):
    p, m = r["_p"], r["_m"]
    tv = f"wykresy.html#{r['spolka']}"
    bd = [f'<span class="bd g">{STATY[m["typ"]].replace("test: ", "w testach: ")}</span>']
    if r.get("insider"):
        bd.append('<span class="bd b">👔 zarząd kupił akcje</span>')
    if r.get("gwiazda"):
        bd.append('<span class="bd y">⭐ spółka dobrze reaguje na sygnały</span>')
    if r["sr_hist"] is not None and r["n_hist"] >= 3:
        bd.append(f'<span class="bd">historia tej spółki: {r["sr_hist"]:+.1f}% śr. z {r["n_hist"]}</span>'.replace(".", ",", 1))
    bd.append(f'<span class="bd">zmienność dzienna {r["atr"]:.1f}%</span>'.replace(".", ","))
    bd.insert(0, pozycja(r))
    bd.insert(0, '<span class="bd y">poza planem gry</span>' if m["typ"] == "wybicie" else '<span class="bd g">✅ w planie gry</span>')
    ostrz = "".join(f'<div class="ost">{html.escape(x)}</div>' for x in r["ostrz"])
    return (f'<div class="top{" r1" if i == 0 else ""}"><div class="nr">{i + 1}</div><div class="tb">'
            f'<div class="th"><a href="{tv}">{r["spolka"]}</a><a class="wyk" href="wykresy.html#{r["spolka"]}" title="wykres z naszymi wskaźnikami">📈</a><span class="sila" title="siła sygnału">{kropki(p)}</span>'
            f'<span class="kurs">{zl(r["kurs"])}</span></div>'
            f'<div class="tt">{m["tytul"].split(" ", 1)[0]} {NAZWA[m["typ"]]} · {html.escape(r["sektor"])}</div>{linia_wykresu(r["spolka"])}'
            f'<div class="tg"><div class="kp"><span>KUP</span>{m["kup"]}</div>'
            f'<div class="sp"><span>SPRZEDAJ</span>{m["sprzedaj"]}</div>'
            f'<div class="st"><span>STOP</span>{m["stop"]}</div></div>'
            f'{ostrz}<div class="tw">{"".join(bd)}</div><div class="info">{m["opis"]}</div>{przycisk(r["spolka"], r["kurs"], m["typ"])}{debata_html(r["spolka"])}</div></div>')


def werdykt(r):
    """Krótka ocena dla posiadacza akcji (wyszukiwarka / moje spółki)."""
    w = []
    if r["wyjscie"]:
        w.append(("ex", f"🔔 Strefa realizacji zysku – dzienny Stoch RSI = {r['k1']:.0f} (≥ {EXIT_K})."))
    elif r["r2"] > 70 and not r.get("szczyt52"):
        w.append(("ex", f"🔔 RSI2 = {r['r2']:.0f} (> 70) – typowy moment wyjścia z pozycji kupionych w dołku."))
    if r.get("dolek52"):
        w.append(("ost", "⚠️ Nowy dołek 52 tyg. w ostatnich 20 sesjach – słabość, w testach takie spółki dalej traciły do rynku."))
    elif r.get("szczyt52"):
        w.append(("okb", "📈 Nowy roczny szczyt – trend mocny; w testach takie spółki rosły jeszcze przez 10–20 sesji."))
    elif not r["nad200"]:
        w.append(("ost", "📉 Kurs pod SMA200 – trend spadkowy."))
    if any(x.startswith("⛔") for x in r["ostrz"]):
        w.append(("ost", "⛔ Jest ostrzeżenie – szczegóły niżej."))
    if not w:
        w.append(("neu", "Brak sygnału wyjścia – trzymaj wg swojego planu."))
    o52 = r.get("od52")
    od = "" if o52 is None or o52 != o52 else (f" · {pct(o52)} nad poprzednim rocznym szczytem" if o52 > 0 else f" · {pct(o52)} od rocznego szczytu")
    pz = r.get("_poz")
    if pz and pz.get("cena"):
        wyn = (r["kurs"] / pz["cena"] - 1) * 100
        od += f' · <b>kupione{" " + pz["data"] if pz.get("data") else ""} po {zl(pz["cena"])} → {pct(wyn)}</b>'
    return "".join(f'<div class="wer {k}">{html.escape(t)}</div>' for k, t in w) + f'<div class="info">Kurs {zl(r["kurs"])}{od}</div>'


def karta(r, z_werdyktem=False):
    tv = f"wykresy.html#{r['spolka']}"
    typy = (" ".join(m["typ"] for m in r["mod"]) + (" ostrz" if r["ostrz"] else "") + (" exit" if r["wyjscie"] else "")
            + (" insider" if r.get("insider") else "") + (" star" if r.get("gwiazda") else ""))
    star = '<span class="tag">⭐ dobrze reaguje</span>' if r.get("gwiazda") else ""
    mods = ""
    for m in r["mod"]:
        mods += (f'<div class="mod {m["typ"]}"><h3>{m["tytul"]}</h3><div class="plan">'
                 f'<span class="l">Kup</span><span>{m["kup"]}</span>'
                 f'<span class="l">Sprzedaj</span><span>{m["sprzedaj"]}</span>'
                 f'<span class="l">Stop</span><span>{m["stop"]}</span></div>'
                 f'<div class="op">{m["opis"]} <i>{STATY[m["typ"]]}</i></div></div>')
    ost = "".join(f'<div class="ost">{html.escape(x)}</div>' for x in r["ostrz"])
    if r.get("insider"):
        ost = f'<div class="ins">{html.escape(r["insider"])}</div>' + ost
    ex = (f'<div class="ex">🔔 Dzienny Stoch RSI = {r["k1"]:.0f} – jeśli masz tę spółkę, to strefa realizacji zysku.</div>'
          if r["wyjscie"] else "")
    hist = (f" · historia sygnałów: {r['sr_hist']:+.1f}% śr. z {r['n_hist']}".replace(".", ",")
            if r["sr_hist"] is not None else "")
    sek = r["sektor"] + (f" (#{r['sek_msc']})" if r.get("sek_msc") else "")
    naz_all = NAZWY.get(r["spolka"], "")
    naz = naz_all.split("|")[0]
    if z_werdyktem:
        ex = werdykt(r)
    return (f'<div class="k" data-typy="{typy}" data-t="{r["spolka"]}" data-n="{html.escape(naz_all.replace("|", " "))}"><div class="kh"><a href="{tv}">{r["spolka"]}</a><a class="wyk" href="wykresy.html#{r["spolka"]}" title="wykres z naszymi wskaźnikami">📈</a>'
            f'{f"<span class=nazwa>{html.escape(naz)}</span>" if z_werdyktem and naz else ""}'
            f'{star}<span class="tag">{html.escape(sek)}</span><span class="kurs">{zl(r["kurs"])}</span></div>'
            f'{linia_wykresu(r["spolka"])}{ex if z_werdyktem else ""}{mods}{przycisk(r["spolka"], r["kurs"], r["mod"][0]["typ"] if r["mod"] else "wlasny")}{ost}{"" if z_werdyktem else ex}{debata_html(r["spolka"])}<div class="info">{"<b>½ pozycji</b> · " if r["atr"] > 5 and r["mod"] else ""}Zmienność {r["atr"]:.1f}% · RSI2 {r["r2"]:.0f} · Stoch RSI 1D {r["k1"]:.0f}'
            f'{" · 4H " + format(r["k4"], ".0f") if r["k4"] is not None else ""} · CHOP {r["ch1"]:.0f} · '
            f'{"nad" if r["nad200"] else "pod"} SMA200{hist}</div></div>')


def raport(wyniki, plik, rynek, sektory, panika, wyniki_html="", pozycje=(), termometr=""):
    from zoneinfo import ZoneInfo
    teraz = dt.datetime.now(ZoneInfo("Europe/Warsaw")).strftime("%d.%m.%Y, godz. %H:%M")
    for r in wyniki:
        r["_p"], r["_m"] = ocena(r)
    kupno = sorted([r for r in wyniki if r["_p"] is not None], key=lambda r: (-r["_p"], r["spolka"]))
    poza_top = lambda r: (r["_m"]["typ"] in ("chop", "rsi2") and r["atr"] > 5) or r["_m"].get("slabe")  # słabe w testach
    top = [r for r in kupno if not poza_top(r)][:5]
    for r in top:
        r["_top"] = True
    reszta = [r for r in kupno if r not in top]
    inne = sorted([r for r in wyniki if r["_p"] is None and (r["mod"] or r["ostrz"] or r["wyjscie"] or r.get("insider"))],
                  key=lambda r: (0 if r["mod"] else 1 if r.get("insider") else 2 if r["ostrz"] else 3, r["spolka"]))
    rk = {"ok": "ok", "warn": "warnb", "bad": "badb"}[rynek[0]]
    pan = ('<div class="box badb">🔥 <b>PANIKA NA MAŁYCH SPÓŁKACH</b> – historycznie najlepszy moment na odbicia.</div>'
           if panika else "")
    if top:
        top_html = "".join(karta_top(i, r) for i, r in enumerate(top))
        if len(top) < 5:
            top_html += f'<div class="box">Dziś tylko {len(top)} {"sygnał" if len(top) == 1 else "sygnały"} kupna – nie dobieraj na siłę.</div>'
    else:
        top_html = '<div class="box">Dziś brak sygnałów kupna. Czekamy – brak pozycji to też pozycja.</div>'
    licz = {t: sum(1 for r in reszta if any(m["typ"] == t for m in r["mod"])) for t in PRIORYTET}
    btn = "".join(f'<button data-f="{t}">{lab} ({licz[t]})</button>' for t, lab in
                  (("panika", "🔥 Panika"), ("wystrzal", "🚀 Wystrzał"), ("cofniecie", "📉 Cofnięcie"), ("5spadkow", "📉 5 spadków"),
                   ("rsi2", "📉 RSI2"), ("wybicie", "📈 Wybicie"), ("chop", "🌀 CHOP")) if licz[t])
    reszta_html = (f'<h2>Pozostałe sygnały kupna <small>({len(reszta)}, od najmocniejszych)</small></h2>'
                   f'<div class="ctl"><button class="on" data-f="">Wszystkie</button>{btn}</div>'
                   f'<div id="cards">{"".join(karta(r) for r in reszta)}</div>') if reszta else ""
    n_ex = sum(1 for r in inne if r["wyjscie"])
    inne_html = (f'<details><summary>⛔ Ostrzeżenia, 🔔 do realizacji i pozostałe ({len(inne)})'
                 f'{f" – {n_ex} do realizacji" if n_ex else ""}</summary>{"".join(karta(r) for r in inne)}</details>'
                 if inne else "")
    dzis = dt.datetime.now(ZoneInfo("Europe/Warsaw")).date()
    md = (dzis.month, dzis.day)
    if (11, 15) <= md <= (12, 15):
        sezon = ('<div class="box warnb">📅 <b>Sezon:</b> od połowy listopada do połowy grudnia rynek bywał słaby '
                 '(średnio −1,2%, na plus tylko w 4 z 12 lat) – ostrożniej z nowymi pozycjami. Od 27.12 zwykle mocny okres.</div>')
    elif md >= (12, 22) or md <= (1, 15):
        sezon = ('<div class="box ok">📅 <b>Sezon:</b> 27.12 → 15.01 bywał mocny: płynne spółki średnio +3,5% (10 z 13 lat), '
                 'a najsłabsze spółki mijającego roku +4,6% (12 z 13 lat).</div>')
    else:
        sezon = ""
    wszystkie_html = "".join(karta(r, True) for r in sorted(wyniki, key=lambda r: r["spolka"]))
    if pozycje:
        n_real = sum(1 for r in pozycje if stan_pozycji(r)[0] == "exit")
        poz_html = (f'<h2>💼 Moje pozycje <small>({len(pozycje)}{f", {n_real} do realizacji" if n_real else ""})</small></h2>'
                    + "".join(karta(r, True) for r in pozycje))
    else:
        poz_html = ""
    if BRAK_POZ:
        poz_html += f'<div class="box">Nie mam notowań dla pozycji: {html.escape(", ".join(BRAK_POZ))} – sprawdź skrót w pliku pozycji.</div>'
    chipy = "".join(f'<span class="chip{" top3" if i < 3 else ""}">{i + 1}. {html.escape(s)} <b>{m:+.1f}%</b></span>'
                    for i, (s, m) in enumerate(sektory))
    DNI = ["pon.", "wt.", "śr.", "czw.", "pt.", "sob.", "niedz."]
    d_dane = SESJA.get("dane")
    if d_dane is None:
        dane_html = ""
        top_h2 = '<h2>🏆 TOP 5 na dziś <small>najmocniejsze sygnały kupna wg testów</small></h2>'
    elif SESJA.get("stale"):
        ocz = SESJA["oczekiwana"]
        dane_html = (f'<div class="box badb">⚠️ <b>DANE NIEAKTUALNE</b> – ostatnia sesja w danych to {DNI[d_dane.weekday()]} '
                     f'{d_dane:%d.%m}, brakuje sesji {ocz:%d.%m}. Sygnały i ceny poniżej są stare – nie graj według nich, '
                     f'poczekaj na kolejny skan.</div>')
        top_h2 = f'<h2>🏆 TOP 5 – ⚠️ nieaktualne <small>dane z {d_dane:%d.%m}</small></h2>'
    else:
        nast = nastepna_sesja(d_dane)
        luki = SESJA.get("luki") or []
        dop = (f' · sesję {", ".join(f"{d:%d.%m}" for d in luki)} odtworzono z danych godzinowych (Yahoo jej nie podał)'
               if luki else "")
        if SESJA.get("trwa"):
            dane_html = (f'<div class="box warnb">⏳ <b>Sesja {d_dane:%d.%m} jeszcze trwa</b> – sygnały są wstępne (z niepełnej świecy), '
                         f'ostateczne po skanie ok. 17:35. Kupno najwcześniej na otwarciu {DNI[nast.weekday()]} {nast:%d.%m}{dop}.</div>')
        else:
            dane_html = (f'<div class="box ok">📅 <b>Dane z sesji {DNI[d_dane.weekday()]} {d_dane:%d.%m}</b> → '
                         f'kupno na otwarciu {DNI[nast.weekday()]} {nast:%d.%m}{dop}</div>')
        top_h2 = (f'<h2>🏆 TOP 5 na {DNI[nast.weekday()]} {nast:%d.%m} '
                  f'<small>sygnały z sesji {d_dane:%d.%m}, najmocniejsze wg testów</small></h2>')
    wersja = int(dt.datetime.now().timestamp())
    strona = f"""<!doctype html><html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Skaner GPW</title><style>{CSS}{CSS_RYNEK}</style></head>
<body><div class="wrap"><h1>Skaner GPW <a class="tabw" href="wykresy.html">📈 Wykresy</a> <a class="tabw" href="plan.html">📋 Plan gry</a> <a class="tabw" href="wybory.html">👍 Moje wybory</a> <a class="tabw" href="bot.html">🤖 Bot</a></h1>
<div class="sub">Stan na {teraz}<b id="wiek"></b> · {len(wyniki)} spółek · kliknij nazwę spółki, żeby otworzyć wykres</div>
{dane_html}
<div class="box {rk}">{rynek[1]}</div>{termometr}{pan}{sezon}
{poz_html}
<h2>🔎 Moje spółki <small>wpisz skróty lub nazwy – zapamiętam je na tym urządzeniu</small></h2>
<div class="szuk"><input id="q" type="text" inputmode="text" placeholder="np. PKN, CDR, Allegro" autocomplete="off" autocapitalize="characters"><button id="qx" title="Wyczyść">✕</button></div>
<div id="wyn"></div>
<div id="all" hidden>{wszystkie_html}</div>
{top_h2}
{top_html}
{sekcja_ladne(wyniki)}
{reszta_html}
{inne_html}
{wyniki_html}
<details><summary>📊 Najmocniejsze sektory (ostatnie 1–3 miesiące)</summary><div class="chips">{chipy}</div></details>
<details><summary>❓ Jak czytać</summary><div class="leg">
<b>🗣️ Debata agentów</b>: po sesji czterech agentów AI omawia spółki z TOP 5 – analityk zbiera fakty i komunikaty, byk i niedźwiedź podają najmocniejsze argumenty za i przeciw, a agent ryzyka ocenia, co może pójść źle. Werdykt mówi o zastrzeżeniach do sygnału, nie jest rekomendacją.<br>
<b>💼 Moje pozycje</b>: lista z pliku docs/moje_pozycje.csv (spółka, cena i data zakupu). Gdy pozycja wejdzie w strefę realizacji (🔔), wyprzedanie (RSI2 &lt; 10) albo pojawi się ostrzeżenie, przychodzi powiadomienie na telefon.<br>
<b>Moje spółki</b>: wpisz skróty (np. PKN, CDR) albo nazwy – zobaczysz, czy spółka jest w strefie realizacji zysku (🔔), przy rocznym szczycie (📈) albo czy jest ostrzeżenie. Skaner zna ok. 140 najpłynniejszych spółek.<br>
<b>Kolejność TOP 5</b> = siła reguły w testach (🔥 panika &gt; 🚀 wystrzał &gt; 📉 mocne cofnięcie &gt; 📉 5 spadków &gt; 📈 wybicie &gt; 📉 RSI2 &gt; 🌀 CHOP),
plus dodatkowe punkty za 👔 zakup zarządu, ⭐ i dobrą historię sygnałów na tej spółce. ★★★ = mocny, ★☆☆ = słaby.<br>
<b>Kup na otwarciu dd.mm</b> = zlecenie na otwarcie następnej sesji (data podana przy sygnale), najwyżej do podanej ceny.
<b>Zlecenie z limitem</b> = kupno tylko, jeśli kurs spadnie do tej ceny (w XTB: zlecenie z limitem).<br>
<b>Stop</b>: w testach stopy −5%/−8% pogarszały wynik, dlatego przy 🔥/🚀/🌀 go nie ma – zamiast tego trzymaj małe pozycje (maks. 3–4 naraz). Limit +2/3% ustaw zaraz po zakupie.
<b>½ pozycji</b> = spółka rusza się średnio ponad 5% dziennie – w testach co 10. transakcja traciła tam ponad 10%, więc wchodź mniejszą kwotą. 🌀 CHOP i 📉 RSI2 na takich spółkach nie trafiają do TOP 5.
Wyniki „w testach” to średnie z 08.2024–11.2026 (oznaczone „14 lat”: 2013–2026) po kosztach 0,4% – realnie licz na mniej.
<b>Roczny szczyt</b>: wybicia zarabiały tylko na szczycie z 52 tygodni; 📉 RSI2 działa dużo lepiej, gdy kurs jest co najmniej 10% pod tym szczytem. Słabsze wersje nie trafiają do TOP 5.
Nie wchodź na 3 sesje przed raportem okresowym spółki.<br>
👔 = członek zarządu kupił akcje za ≥ 100 tys. zł w ostatnich {INSIDER_DNI} dniach (Bankier.pl). ⭐ = spółka w najlepszych 20% pod względem historycznych wyników sygnałów.
</div></details>
<div class="stopka">Narzędzie pomocnicze, nie rekomendacja inwestycyjna. Zawsze sprawdź wykres.</div></div>
<script>
document.querySelectorAll('.ctl button').forEach(b=>b.onclick=()=>{{
document.querySelectorAll('.ctl button').forEach(x=>x.classList.remove('on'));b.classList.add('on');const f=b.dataset.f;
document.querySelectorAll('#cards .k').forEach(k=>{{k.style.display=(!f||k.dataset.typy.split(' ').includes(f))?'':'none';}});}});
(function(){{
const q=document.getElementById('q'),wyn=document.getElementById('wyn'),all=[...document.querySelectorAll('#all .k')];
const norm=x=>x.toUpperCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').replace(/Ł/g,'L').replace(/[^A-Z0-9]/g,'');
const idx=all.map(k=>({{k:k,t:k.dataset.t,n:(k.dataset.n||'').split(' ').map(norm).filter(Boolean),nn:norm(k.dataset.n||'')}}));
function znajdz(seg){{const s=norm(seg);if(!s)return null;
let m=idx.filter(o=>o.t===s);if(m.length)return m;
if(s.length>=3){{m=idx.filter(o=>o.nn.startsWith(s)||o.n.some(w=>w.startsWith(s)));if(m.length)return m.slice(0,4);}}
if(s.length>=2){{m=idx.filter(o=>o.t.startsWith(s));if(m.length)return m.slice(0,4);}}
return [];}}
function pokaz(){{const v=q.value;try{{localStorage.setItem('moje',v);}}catch(e){{}}
wyn.innerHTML='';const juz=new Set(),brak=[];
v.split(/[,;\\n]+/).forEach(seg=>{{seg=seg.trim();if(!seg)return;let m=znajdz(seg);
if(m&&!m.length&&/\\s/.test(seg)){{m=[];seg.split(/\\s+/).forEach(x=>{{const mm=znajdz(x);if(mm&&mm.length)m.push(...mm);else if(mm)brak.push(x);}});}}
else if(m&&!m.length)brak.push(seg);
(m||[]).forEach(o=>{{if(!juz.has(o.t)){{juz.add(o.t);wyn.appendChild(o.k.cloneNode(true));}}}});}});
if(brak.length){{const d=document.createElement('div');d.className='box';d.textContent='Nie mam w skanerze: '+brak.join(', ')+' (sprawdzam ok. 140 najpłynniejszych spółek z GPW).';wyn.appendChild(d);}}}}
let t;q.addEventListener('input',()=>{{clearTimeout(t);t=setTimeout(pokaz,250);}});
document.getElementById('qx').onclick=()=>{{q.value='';pokaz();q.focus();}};
try{{const z=localStorage.getItem('moje');if(z){{q.value=z;pokaz();}}}}catch(e){{}}
}})();

// „👍 biorę”
(()=>{{const K='wybory',cz=()=>{{try{{return JSON.parse(localStorage.getItem(K))||[]}}catch(e){{return[]}}}};
const mal=()=>{{const w=cz();document.querySelectorAll('.biore').forEach(b=>{{const on=w.some(x=>x.t===b.dataset.b&&x.d===b.dataset.d);b.classList.toggle('on',on);b.textContent=on?'✅ wzięte · cofnij':'👍 biorę'}})}};
document.addEventListener('click',e=>{{const b=e.target.closest('.biore');if(!b)return;let w=cz();const i=w.findIndex(x=>x.t===b.dataset.b&&x.d===b.dataset.d);
if(i>=0)w.splice(i,1);else w.push({{t:b.dataset.b,d:b.dataset.d,c:+b.dataset.c,y:b.dataset.y}});try{{localStorage.setItem(K,JSON.stringify(w))}}catch(e){{}}mal()}});mal();
new MutationObserver(m=>{{if(m.some(x=>[...x.addedNodes].some(n=>n.querySelector&&n.querySelector('.biore'))))mal()}}).observe(document.body,{{childList:true,subtree:true}})}})();
// świeżość: wiek raportu + automatyczne przeładowanie, gdy na serwerze jest nowszy
(()=>{{const W={wersja};const el=document.getElementById('wiek');
const pokaz=()=>{{const m=Math.max(0,Math.round((Date.now()/1000-W)/60));el.textContent=m<60?` · ${{m}} min temu`:m<2880?` · ${{Math.round(m/60)}} godz. temu`:` · ${{Math.round(m/1440)}} dni temu`}};
const spr=async()=>{{pokaz();try{{const r=await fetch('wersja.json?'+Date.now(),{{cache:'no-store'}});const w=(await r.json()).w;
if(w>W&&sessionStorage.getItem('odsw')!==String(w)){{sessionStorage.setItem('odsw',String(w));location.replace(location.pathname+'?v='+w+location.hash)}}}}catch(e){{}}}};
spr();setInterval(spr,300000);document.addEventListener('visibilitychange',()=>{{if(!document.hidden)spr()}})}})();
</script></body></html>"""
    Path(plik).parent.mkdir(parents=True, exist_ok=True)
    Path(plik).write_text(strona, encoding="utf-8")
    (Path(plik).parent / "wersja.json").write_text(f'{{"w":{wersja}}}', encoding="utf-8")


# ---------------------- dziennik sygnałów (śledzenie wyników na żywo) ----------------------
WYJSCIE = {"panika": ("tp", 1.03, 10), "chop": ("tp", 1.03, 10), "wystrzal": ("tp", 1.02, 10), "cofniecie": ("tp", 1.03, 10),
           "5spadkow": ("rsi2", None, 7), "rsi2": ("rsi2", None, 7), "wybicie": ("hold", None, 10)}
KOLUMNY = ["data_sygnalu", "spolka", "typ", "punkty", "gwiazdki", "w_top5", "kurs", "limit", "atr",
           "status", "data_wejscia", "cena_wejscia", "data_wyjscia", "cena_wyjscia", "wynik_proc", "dni"]


def zapisz_sygnaly(wyniki, plik):
    """Dopisuje dzisiejsze sygnały kupna (tylko po sesji / przed otwarciem, bez duplikatów)."""
    from zoneinfo import ZoneInfo
    teraz = dt.datetime.now(ZoneInfo("Europe/Warsaw"))
    if sesja_trwa(teraz):
        print("dziennik: sesja trwa – nie zapisuję sygnałów z niepełnej świecy")
        return
    p = Path(plik)
    J = pd.read_csv(p, dtype=object, keep_default_na=False) if p.exists() else pd.DataFrame(columns=KOLUMNY)
    klucze = set(zip(J.data_sygnalu, J.spolka, J.typ))
    kupno = sorted([r for r in wyniki if r.get("_p") is not None], key=lambda r: -r["_p"])
    top = {id(r) for r in kupno if r.get("_top")}
    nowe = []
    for r in kupno:
        m = r["_m"]
        d = r["data"]
        if (d, r["spolka"], m["typ"]) in klucze:
            continue
        if ((J.spolka == r["spolka"]) & (J.typ == m["typ"]) & J.status.isin(["oczekuje", "otwarta"])).any():
            continue  # ta sama reguła na tej spółce jeszcze trwa
        if m["typ"] == "wystrzal" and m.get("limit") and ((J.spolka == r["spolka"]) & (J.typ == "wystrzal") & (
                pd.to_numeric(J.limit, errors="coerce").round(3) == round(m["limit"], 3))).any():
            continue  # ten sam wystrzał (ten sam limit) już zapisany
        nowe.append(dict(data_sygnalu=d, spolka=r["spolka"], typ=m["typ"], punkty=round(r["_p"], 1),
                         gwiazdki=kropki(r["_p"]).count("★"), w_top5=int(id(r) in top), kurs=round(r["kurs"], 4),
                         limit=round(m["limit"], 4) if m.get("limit") else "", atr=round(r["atr"], 2), status="oczekuje"))
    if nowe:
        J = pd.concat([J, pd.DataFrame(nowe)], ignore_index=True)
        p.parent.mkdir(parents=True, exist_ok=True)
        J[KOLUMNY].to_csv(p, index=False)
    print(f"dziennik: dopisano {len(nowe)} sygnałów")


def ocen_sygnaly(D, plik):
    """Liczy wyniki zapisanych sygnałów na podstawie notowań dziennych (wejście na otwarciu / limicie)."""
    p = Path(plik)
    if not p.exists():
        return None
    J = pd.read_csv(p, dtype=object, keep_default_na=False).reindex(columns=KOLUMNY)
    for i, w in J.iterrows():
        if w.status in ("zamknieta", "niewypelnione"):
            continue
        df = D.get(f"{w.spolka}.WA")
        if df is None:
            continue
        df = df.copy()
        df.index = pd.to_datetime(df.index).tz_localize(None) if getattr(df.index, "tz", None) else pd.to_datetime(df.index)
        po = df[df.index.normalize() > pd.Timestamp(w.data_sygnalu)]
        if len(po) == 0:
            continue
        rodz, tp, maxd = WYJSCIE.get(w.typ, ("hold", None, 7))
        o, h, l, c = (po[x].values for x in ("Open", "High", "Low", "Close"))
        # wejście
        j0, e = 0, float(o[0])
        if w.typ == "wystrzal" and str(w.limit) not in ("", "nan"):
            L = float(w.limit)
            j0 = next((k for k in range(min(len(po), SPIKE_OKNO)) if l[k] <= L), None)
            if j0 is None:
                if len(po) >= SPIKE_OKNO:
                    J.loc[i, "status"] = "niewypelnione"
                continue
            e = min(float(o[j0]), L)
        r2 = rsi(df["Close"], 2).reindex(po.index).values
        wyj = None
        for k in range(j0, len(po)):
            dzien = k - j0 + 1
            if rodz == "tp":
                cel = e * tp
                if k > j0 and o[k] >= cel:
                    wyj = (o[k], k); break
                if h[k] >= cel and (k > j0 or w.typ != "wystrzal"):
                    wyj = (cel, k); break
            elif rodz == "rsi2" and r2[k] > 70:
                wyj = (c[k], k); break
            if dzien >= maxd:
                wyj = (c[k], k); break
        J.loc[i, ["data_wejscia", "cena_wejscia"]] = [f"{po.index[j0]:%Y-%m-%d}", round(e, 4)]
        if wyj:
            J.loc[i, ["status", "data_wyjscia", "cena_wyjscia", "dni"]] = [
                "zamknieta", f"{po.index[wyj[1]]:%Y-%m-%d}", round(float(wyj[0]), 4), wyj[1] - j0 + 1]
            J.loc[i, "wynik_proc"] = round((float(wyj[0]) / e - 1 - 0.004) * 100, 2)
        else:
            J.loc[i, ["status", "dni"]] = ["otwarta", len(po) - j0]
            J.loc[i, "wynik_proc"] = round((float(c[-1]) / e - 1 - 0.004) * 100, 2)
    J.to_csv(p, index=False)
    return J


def sekcja_wynikow(J):
    if J is None or len(J) == 0:
        return ('<details><summary>📒 Wyniki sygnałów na żywo</summary><div class="leg">Dziennik dopiero się zapełnia – '
                'pierwsze wyniki po kilku sesjach.</div></details>')
    J = J.copy()
    J["wynik_proc"] = pd.to_numeric(J.wynik_proc, errors="coerce")
    z = J[J.status == "zamknieta"]
    nazwy = {"panika": "🔥 Panika", "wystrzal": "🚀 Wystrzał", "5spadkow": "📉 5 spadków", "rsi2": "📉 RSI2",
             "wybicie": "📈 Wybicie", "chop": "🌀 CHOP", "cofniecie": "📉 Cofnięcie"}
    wiersze = ""
    for t, g in z.groupby("typ"):
        wiersze += (f'<tr><td>{nazwy.get(t, t)}</td><td>{len(g)}</td><td>{(g.wynik_proc > 0).mean() * 100:.0f}%</td>'
                    f'<td>{g.wynik_proc.mean():+.2f}%</td></tr>')
    t5 = z[z.w_top5.astype(str) == "1"]
    if len(z):
        wiersze += (f'<tr><td><b>Razem</b></td><td><b>{len(z)}</b></td><td><b>{(z.wynik_proc > 0).mean() * 100:.0f}%</b></td>'
                    f'<td><b>{z.wynik_proc.mean():+.2f}%</b></td></tr>')
    if len(t5):
        wiersze += (f'<tr><td>w tym TOP 5</td><td>{len(t5)}</td><td>{(t5.wynik_proc > 0).mean() * 100:.0f}%</td>'
                    f'<td>{t5.wynik_proc.mean():+.2f}%</td></tr>')
    otw = J[J.status == "otwarta"]
    ost = J[J.status.isin(["zamknieta", "otwarta"])].sort_values("data_wejscia").tail(12).iloc[::-1]
    lista = "".join(f'<tr><td>{w.spolka}</td><td>{nazwy.get(w.typ, w.typ)}</td><td>{w.data_wejscia}</td>'
                    f'<td>{"✅" if w.status == "zamknieta" else "⏳"}</td><td>{w.wynik_proc:+.2f}%</td></tr>'
                    for w in ost.itertuples())
    return (f'<details open><summary>📒 Wyniki sygnałów na żywo <small>(zamkniętych {len(z)}, otwartych {len(otw)}, '
            f'po kosztach 0,4%)</small></summary>'
            f'<table class="tw2"><tr><th>Reguła</th><th>Transakcji</th><th>Zyskownych</th><th>Śr. wynik</th></tr>{wiersze}</table>'
            f'<div class="leg" style="margin-top:10px">Ostatnie:</div>'
            f'<table class="tw2"><tr><th>Spółka</th><th>Reguła</th><th>Wejście</th><th></th><th>Wynik</th></tr>{lista}</table>'
            f'<div class="leg">Liczone automatycznie wg reguł skanera (wejście na otwarciu lub na limicie, wyjście wg reguły). '
            f'Do porównania z wynikami testów.</div></details>')


# ---------------------- alerty na telefon (ntfy.sh) ----------------------
STRONA = "https://adamekwielki.github.io/gpw-skaner/"


def _ntfy(topic, tytul, tekst, tagi="chart_with_upwards_trend", prio=4):
    import json, urllib.request
    dane = json.dumps({"topic": topic, "title": tytul, "message": tekst, "tags": [tagi],
                       "priority": prio, "click": STRONA}).encode("utf-8")
    req = urllib.request.Request("https://ntfy.sh/", data=dane, method="POST",
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=15).read()


def wczytaj_pozycje(plik):
    """docs/moje_pozycje.csv: spolka,cena_zakupu,data_zakupu (cena i data opcjonalne)."""
    p = Path(plik)
    if not p.exists():
        return {}
    out = {}
    try:
        T = pd.read_csv(p, dtype=object, keep_default_na=False)
        for w in T.itertuples():
            t = str(getattr(w, "spolka", "")).strip().upper()
            if not t or t.startswith("#"):
                continue
            try:
                cena = float(str(getattr(w, "cena_zakupu", "")).replace(",", ".").replace(" ", "")) or None
            except ValueError:
                cena = None
            d = str(getattr(w, "data_zakupu", "")).strip()
            out[t] = dict(cena=cena, data=f"{d[8:10]}.{d[5:7]}" if len(d) >= 10 and d[4] == "-" else d)
    except Exception as e:
        print("pozycje: błąd odczytu", e)
    return out


def stan_pozycji(r):
    """(kod, opis) dla posiadanej spółki – do powiadomień."""
    if any(x.startswith("⛔") for x in r["ostrz"]) or r.get("dolek52"):
        return "ostrz", ("⚠️ nowy dołek 52 tyg." if r.get("dolek52") else "⛔ ostrzeżenie – zobacz kartę")
    if r["wyjscie"]:
        return "exit", f"🔔 strefa realizacji zysku (Stoch RSI {r['k1']:.0f})"
    if r["r2"] > 70 and not r.get("szczyt52"):
        return "exit", f"🔔 RSI2 = {r['r2']:.0f} – typowy moment wyjścia"
    if r["r2"] < 10:
        return "wyprz", f"📉 wyprzedanie (RSI2 = {r['r2']:.0f})"
    return "", ""


def alerty(wyniki, panika, plik_stanu="docs/alerty.json", pozycje=()):
    """Wysyła powiadomienie o sygnałach ★★★ (bez powtórek tej samej spółki i reguły przez 5 dni)."""
    import json, re
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if SESJA.get("stale"):
        print("alerty: dane nieaktualne – nie wysyłam sygnałów")
        return
    if not topic:
        print("alerty: brak NTFY_TOPIC – pomijam")
        return
    dzis = dt.date.today()
    try:
        stan = json.loads(Path(plik_stanu).read_text(encoding="utf-8"))
    except Exception:
        stan = {}
    stan = {k: v for k, v in stan.items() if (dzis - dt.date.fromisoformat(v)).days < 5}
    czysc = lambda x: re.sub(r"<[^>]+>", "", x).replace("&gt;", ">").replace("&lt;", "<")
    nowe = []
    # w trakcie sesji świeca jest niepełna – sygnałów kupna nie wysyłamy (tylko alerty o posiadanych pozycjach)
    kandydaci = [] if SESJA.get("trwa") else [r for r in wyniki if r.get("_p") is not None and r["_p"] >= 80 and not r["_m"].get("poza")]
    if SESJA.get("trwa"):
        print("alerty: sesja trwa – sygnały kupna wyślę po zamknięciu")
    for r in sorted(kandydaci, key=lambda r: -r["_p"]):
        m = r["_m"]
        klucz = f'{r["spolka"]}:{m["typ"]}'
        if klucz in stan:
            continue
        stan[klucz] = dzis.isoformat()
        nowe.append(f'{m["tytul"].split(" ", 1)[0]} {r["spolka"]} ★★★ – {NAZWA[m["typ"]]}\n'
                    f'KUP: {czysc(m["kup"])}\nSPRZEDAJ: {czysc(m["sprzedaj"])}')
    poz = []
    for r in pozycje:
        kod, opis = stan_pozycji(r)
        if not kod or f'poz:{r["spolka"]}:{kod}' in stan:
            continue
        stan[f'poz:{r["spolka"]}:{kod}'] = dzis.isoformat()
        pz = r.get("_poz") or {}
        wyn = f', {pct((r["kurs"] / pz["cena"] - 1) * 100)} od zakupu' if pz.get("cena") else ""
        poz.append(f'{r["spolka"]} ({zl(r["kurs"])}{wyn}): {opis}')
    try:
        if poz:
            _ntfy(topic, f"💼 Moje pozycje ({len(poz)})", "\n".join(poz), "briefcase", 4)
            print(f"alerty: pozycje – wysłano {len(poz)}")
        if os.environ.get("NTFY_TEST") == "true":
            _ntfy(topic, "Skaner GPW – test", "Powiadomienia działają. Sygnały ★★★ będą przychodzić tutaj.", "white_check_mark", 3)
            print("alerty: wysłano test")
        if nowe:
            _ntfy(topic, f"Skaner GPW: mocne sygnały ★★★ ({len(nowe)})",
                  ("🔥 PANIKA NA RYNKU!\n\n" if panika else "") + "\n\n".join(nowe[:5]), "rotating_light", 4)
            print(f"alerty: wysłano {len(nowe)}")
        else:
            print("alerty: brak nowych sygnałów ★★★")
        Path(plik_stanu).parent.mkdir(parents=True, exist_ok=True)
        Path(plik_stanu).write_text(json.dumps(stan, indent=0), encoding="utf-8")
    except Exception as e:
        print(f"alerty: błąd wysyłki {e}")


# ---------------------- start ----------------------
def zrob_termometr(D):
    """Pasek „Temperatura rynku” na górę raportu; bez niego raport i tak powstanie."""
    from zoneinfo import ZoneInfo
    try:
        def kol(k):
            T = pd.DataFrame({s: df[k] for s, df in D.items() if len(df) > 60})
            T.index = pd.to_datetime(T.index).tz_localize(None).normalize()
            return T.sort_index()
        try:
            U = yf.download(["^VIX", "^GSPC"], period="6mo", auto_adjust=True, progress=False)["Close"]
            vix, sp = U["^VIX"], U["^GSPC"]
        except Exception as ex:
            print("termometr: brak danych z USA:", ex)
            vix = sp = None
        F = termo.wskazniki(kol("Close"), kol("Volume"), vix, sp)
        print("termometr:", F.iloc[-1].round(1).to_dict())
        return termo.sekcja(F, dt.datetime.now(ZoneInfo("Europe/Warsaw")).date())
    except Exception as ex:
        print("błąd termometru rynku:", ex)
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="raport_gpw.html")
    ap.add_argument("--no-open", action="store_true")
    args, _ = ap.parse_known_args()

    symbole = [f"{t}.WA" for t in TICKERY]
    DEBATY.update(wczytaj_debaty(str(Path(args.out).parent / "debaty.json")))
    print(f"debaty: {len(DEBATY)} świeżych")
    MOJE = wczytaj_pozycje(str(Path(args.out).parent / "moje_pozycje.csv"))
    symbole += [f"{t}.WA" for t in MOJE if t not in TICKERY]
    print(f"moje pozycje: {len(MOJE)}")
    INSIDERZY.update(pobierz_insiderow())
    print(f"insiderzy: {len(INSIDERZY)} spółek z zakupami zarządu w ostatnich {INSIDER_DNI} dniach")
    D = pobierz(symbole, "1d", "2y")
    H = pobierz(symbole, "1h", "1y")
    luki = uzupelnij_luki(D, H)
    try:
        M15 = pobierz(symbole, "15m", "1mo")
        zapisz_dane_wykresow(D, H, Path(args.out).parent, M15=M15)
    except Exception as ex:
        print("błąd zapisu danych wykresów:", ex)
    # luka „rynkowa” = brakowało świecy dziennej w co najmniej 20% spółek
    SESJA["luki"] = sorted(d for d, n in luki.items() if n >= 0.2 * len(D))
    if luki:
        print("uzupełniono z danych godzinowych:", {str(d): n for d, n in sorted(luki.items())})

    # rynek: indeks równowagowy płynnych spółek (zastępuje sWIG80)
    rets = []
    for s, df in D.items():
        if len(df) > 150 and (df["Close"] * df["Volume"]).tail(20).median() >= MIN_OBROT:
            rets.append(df["Close"].pct_change().rename(s))
    R = pd.concat(rets, axis=1)
    R.index = pd.to_datetime(R.index).tz_localize(None) if getattr(R.index, "tz", None) else R.index
    idx = (1 + R.mean(axis=1).fillna(0)).cumprod()
    idx_r2 = float(rsi(idx, 2).iloc[-1])
    panika = idx_r2 < 10
    s200, s50 = idx.rolling(200).mean(), idx.rolling(50).mean()
    if idx.iloc[-1] > s200.iloc[-1]:
        rynek = ("ok", "🟢 Rynek (średnia płynnych spółek) nad SMA200 – gramy normalnie.")
    elif s50.iloc[-1] > s50.iloc[-11]:
        rynek = ("warn", "🟡 Rynek pod SMA200, ale SMA50 rośnie – mniejsze pozycje.")
    else:
        rynek = ("bad", "🔴 Rynek pod SMA200 i SMA50 spada – ostrożnie, połowa stawki. (Wyjątek: tryb 🔥 paniki.)")
    rynek = (rynek[0], rynek[1] + f" RSI2 rynku: {idx_r2:.0f}.")
    termometr = zrob_termometr(D)

    # sektory
    mom = {}
    for s, df in D.items():
        t = s[:-3]
        if len(df) > 61:
            c = df["Close"]
            m = 0.5 * (c.iloc[-1] / c.iloc[-21] - 1) + 0.5 * (c.iloc[-1] / c.iloc[-61] - 1)
            mom.setdefault(SEKTOR_SPOLKI.get(t, "Inne"), []).append(m * 100)
    sektory = sorted(((k, float(np.median(v))) for k, v in mom.items() if k != "Inne"), key=lambda x: -x[1])
    msc = {k: i + 1 for i, (k, _) in enumerate(sektory)}

    zmierz_spready([s[:-3] for s in symbole], Path(args.out).parent / "spready.json")

    # siła spółki: zmiana z ~6 miesięcy bez ostatnich 2 tygodni, miejsce wśród płynnych spółek
    sila = {}
    for s, df in D.items():
        c = df["Close"]
        if len(c) > 131 and (c * df["Volume"]).tail(20).median() >= MIN_OBROT:
            sila[s[:-3]] = float(c.iloc[-11] / c.iloc[-131] - 1)
    MOMENT.update(pd.Series(sila).rank(pct=True).to_dict())
    try:
        from ocena_wykresu import ocen
        WYK.update(ocen({s[:-3]: df for s, df in D.items()}, MIN_OBROT))
        print(f"ocena wykresów: {len(WYK)} spółek, układów: {sum(1 for w in WYK.values() if w['uklad'])}")
    except Exception as ex:
        print("ocena wykresów: błąd", ex)

    ostatnia = max(df.index[-1] for df in D.values())
    from zoneinfo import ZoneInfo
    dane = pd.Timestamp(ostatnia).date()
    _t = dt.datetime.now(ZoneInfo("Europe/Warsaw"))
    ocz = oczekiwana_sesja(_t)
    SESJA.update(dane=dane, oczekiwana=ocz, stale=dane < ocz, trwa=dane == _t.date() and sesja_trwa(_t),
                 kup=f"na otwarciu {nastepna_sesja(dane):%d.%m}")
    print(f"dane z sesji {dane}, oczekiwana {ocz}{' – NIEAKTUALNE' if dane < ocz else ''}")
    wyniki = []
    for s in symbole:
        t = s[:-3]
        df = D.get(s)
        if df is None or df.index[-1] < ostatnia - pd.Timedelta(days=6):
            continue  # brak świeżych notowań (zawieszona / wycofana)
        try:
            r = analiza(t, df, H.get(s), panika, idx_r2)
        except Exception as e:
            print(f"  {t}: błąd {e}")
            continue
        if r:
            r["sek_msc"] = msc.get(r["sektor"])
            wyniki.append(r)

    # ⭐ najlepsze 20% spółek wg historii sygnałów (min. 4 sygnały)
    hist = sorted([r for r in wyniki if r["n_hist"] >= 4 and r["sr_hist"] is not None], key=lambda r: -r["sr_hist"])
    for r in hist[:max(1, len(hist) // 5)]:
        r["gwiazda"] = True

    print(f"\nPrzeskanowano {len(wyniki)} spółek. {rynek[1]}{'  🔥 PANIKA!' if panika else ''}")
    for r in wyniki:
        if r["mod"]:
            print(f"  {r['spolka']:>4} {'⭐' if r.get('gwiazda') else '  '} " + " | ".join(m['tytul'] for m in r['mod']))
    plik_dz = str(Path(args.out).parent / "dziennik_sygnalow.csv")
    try:
        # w trakcie sesji oceniamy tylko pełne świece – inaczej transakcja zamykałaby się po kursie ze środka dnia
        Dz = {s: df[df.index < ostatnia] for s, df in D.items()} if SESJA.get("trwa") else D
        J = ocen_sygnaly(Dz, plik_dz)
    except Exception as e:
        print("dziennik: błąd oceny", e); J = None
    pozycje = []
    for t, pz in MOJE.items():
        r = next((x for x in wyniki if x["spolka"] == t), None)
        if r is None:
            try:
                r = analiza(t, D.get(f"{t}.WA"), H.get(f"{t}.WA"), panika, idx_r2, wymus=True)
            except Exception as e:
                print(f"  pozycja {t}: błąd {e}")
            if r:
                r["sek_msc"] = msc.get(r["sektor"])
        if r:
            r["_poz"] = pz
            pozycje.append(r)
        else:
            BRAK_POZ.append(t)
            print(f"  pozycja {t}: brak danych")
    raport(wyniki, args.out, rynek, sektory, panika, sekcja_wynikow(J), pozycje, termometr)
    try:
        if SESJA.get("stale"):
            print("dziennik: dane nieaktualne – nie zapisuję nowych sygnałów")
        else:
            zapisz_sygnaly(wyniki, plik_dz)
            if not SESJA.get("trwa"):
                zapisz_uklady(wyniki, Path(args.out).parent / "uklady.csv")
    except Exception as e:
        print("dziennik: błąd zapisu", e)
    try:
        zapisz_kursy(D, Path(args.out).parent / "kursy.json")
    except Exception as ex:
        print("kursy: błąd", ex)
    alerty(wyniki, panika, str(Path(args.out).parent / "alerty.json"), pozycje)
    if SESJA.get("trwa") and not SESJA.get("stale"):
        try:
            import poziomy
            poziomy.sprawdz()
        except Exception as ex:
            print("poziomy: błąd", ex)
    print("\nRaport:", os.path.abspath(args.out))

    try:
        from IPython import get_ipython
        if get_ipython() is not None:
            from IPython.display import HTML, display
            display(HTML(Path(args.out).read_text(encoding="utf-8")))
            return
    except ImportError:
        pass
    if not args.no_open:
        webbrowser.open(Path(args.out).resolve().as_uri())


if __name__ == "__main__":
    main()
