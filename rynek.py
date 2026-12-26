"""Termometr całego rynku: temperatura 0–100, aktywne sygnały z historią, sezon i wydarzenia.
Statystyki: rynek_statystyki.json (2014–12.2026, badania/BADANIA.md). Temperatura OPISUJE nastrój, nie przewiduje spadków."""
import datetime as dt
import html
import json
from pathlib import Path
import numpy as np
import pandas as pd

TU = Path(__file__).parent


def _rsi(c, n):
    d = c.diff()
    e = lambda x: x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + e(d.clip(lower=0)) / e(-d.clip(upper=0)).replace(0, 1e-9))


def wskazniki(C, V, vix=None, sp=None, usd=None, min_obrot=200_000):
    """C, V: tabele zamknięć i wolumenu (kolumny = spółki). Zwraca tabelę wskaźników rynku dzień po dniu."""
    C = C.where(C > 0)
    el = C.notna() & ((C * V).rolling(20, min_periods=15).median() >= min_obrot) & (C >= 1)
    r = C.pct_change(fill_method=None).clip(-.3, .3).where(el.shift(1, fill_value=False)).mean(axis=1).fillna(0)
    M = (1 + r).cumprod()
    F = pd.DataFrame(index=C.index)
    F["rsi2"], F["rsi14"] = _rsi(M, 2), _rsi(M, 14)
    F["d50"], F["d200"] = (M / M.rolling(50).mean() - 1) * 100, (M / M.rolling(200).mean() - 1) * 100
    n = el.sum(axis=1)
    F["szer50"] = ((C > C.rolling(50).mean()) & el).sum(axis=1) / n * 100
    F["r20"] = (M / M.shift(20) - 1) * 100
    F["zm"] = r.rolling(20).std() * 250 ** .5 * 100
    F["dolki"] = ((C <= C.rolling(250, min_periods=200).min()) & el).sum(axis=1) / n * 100
    F["szczyty"] = ((C >= C.rolling(250, min_periods=200).max()) & el).sum(axis=1) / n * 100
    for k, s in (("vix", vix), ("sp", sp), ("usd", usd)):
        if s is not None and len(s):
            s = s.dropna()
            s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
            F[k] = s.reindex(F.index.union(s.index)).ffill().reindex(F.index)
    if "vix" in F:
        F["vix5"] = (F.vix / F.vix.shift(5) - 1) * 100
    if "sp" in F:
        F["sp5"] = (F.sp / F.sp.shift(5) - 1) * 100
    F["M"] = M
    return F


def temperatura(F, progi):
    """0 = panika, 100 = euforia: średnie miejsce w historii 2014–2026 (VIX odwrotnie)."""
    w = [np.interp(F[k], progi[k], np.linspace(0, 100, len(progi[k]))) for k in ("rsi14", "szer50", "d50", "r20") if k in F]
    if "vix" in F:
        w.append(100 - np.interp(F["vix"].ffill(), progi["vix"], np.linspace(0, 100, len(progi["vix"]))))
    return pd.Series(np.mean(w, axis=0), index=F.index)


SYGNALY = {   # kod: (warunek, ikona + opis)
    "wykupiony": (lambda f: f.rsi2 > 95, "🔥 Rynek krótkoterminowo wykupiony (RSI2 {rsi2:.0f})"),
    "rsi14g": (lambda f: f.rsi14 > 70, "🔥 Rynek przegrzany (RSI14 {rsi14:.0f})"),
    "wyprzedany": (lambda f: f.rsi2 < 10, "🧊 Rynek wyprzedany (RSI2 {rsi2:.0f}) – możliwe sygnały 🔥 paniki"),
    "rsi14d": (lambda f: f.rsi14 < 30, "🧊 Głębokie wyprzedanie (RSI14 {rsi14:.0f})"),
    "szer_d": (lambda f: f.szer50 < 20, "🧊 Tylko {szer50:.0f}% spółek nad średnią z 50 sesji"),
    "szer_g": (lambda f: f.szer50 > 80, "🚀 Aż {szer50:.0f}% spółek nad średnią z 50 sesji – szeroka hossa"),
    "pod200": (lambda f: f.d200 < 0, "📉 Rynek pod średnią z 200 sesji"),
    "dolki": (lambda f: f.dolki > 8, "⚠️ {dolki:.0f}% spółek na rocznym dołku"),
    "zm": (lambda f: f.zm > 20, "🌊 Duża zmienność rynku ({zm:.0f}% rocznie)"),
    "vix30": (lambda f: f.vix > 30, "😱 VIX {vix:.0f} – panika w USA"),
    "vix25": (lambda f: (f.vix > 25) & (f.vix <= 30), "😟 VIX {vix:.0f} – podwyższony strach w USA"),
    "vix13": (lambda f: f.vix < 13, "😴 VIX {vix:.0f} – w USA pełny spokój, rynek uśpiony"),
    "vixskok": (lambda f: f.vix5 > 30, "⚡ VIX skoczył o {vix5:.0f}% w 5 sesji"),
    "sp5": (lambda f: f.sp5 < -3, "🇺🇸 S&P 500 spadł o {sp5a:.1f}% w 5 sesji"),
}
MIES = ["styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec", "lipiec", "sierpień", "wrzesień", "październik", "listopad", "grudzień"]
pl = lambda x, z=1: f"{x:+.{z}f}%".replace(".", ",").replace("-", "−")


def wydarzenia(dzis, dni=14):
    try:
        W = json.loads((TU / "wydarzenia.json").read_text(encoding="utf-8"))
    except Exception:
        return []
    return [(dt.date.fromisoformat(d), waga, t, op) for d, waga, t, op in W
            if 0 <= (dt.date.fromisoformat(d) - dzis).days <= dni]


def uwagi(dzis):
    """Ręcznie wpisane alerty (uwagi.json) – znikają same po dacie „do”."""
    try:
        U = json.loads((TU / "uwagi.json").read_text(encoding="utf-8"))
    except Exception:
        return ""
    return "".join(f'<div class="box warnb"><b>{html.escape(u["tytul"])}</b><br>{html.escape(u["tekst"])}</div>'
                   for u in U if u["od"] <= dzis.isoformat() <= u["do"])


def sekcja(F, dzis):
    S = json.loads((TU / "rynek_statystyki.json").read_text(encoding="utf-8"))
    T = temperatura(F, S["progi"])
    t = float(T.iloc[-1])
    f = F.iloc[-1].to_dict()
    f["sp5a"] = abs(f.get("sp5", 0))
    kat = next(k for k in S["temp"] if t <= k["do"])
    nazwa = "strach" if t < 20 else "chłodno" if t < 40 else "neutralnie" if t < 60 else "ciepło" if t < 80 else "gorąco"
    b = S["baza"]
    akt = []
    for k, (war, op) in SYGNALY.items():
        try:
            if bool(war(F.iloc[-1])):
                s = S["sygnaly"][k]
                akt.append((s["sr"] - b["sr"], op.format(**f).replace(".", ","), s))
        except (AttributeError, KeyError, ValueError):
            continue
    h = uwagi(dzis) + (f'<div class="box ryn"><div class="rh"><b>🌡️ Temperatura rynku: {t:.0f}/100</b> <span>{nazwa}</span></div>'
         f'<div class="skala"><i style="left:{min(98, max(2, t)):.0f}%"></i></div><div class="rs"><span>strach</span><span>euforia</span></div>'
         f'<p>Przy podobnej temperaturze rynek po 4 tygodniach był wyżej w <b>{kat["plus"]:.0f}%</b> przypadków, średnio <b>{pl(kat["sr"])}</b> '
         f'(zwykle {b["plus"]:.0f}%, {pl(b["sr"])}). Spadek o co najmniej 5% po drodze: <b>{kat["dd"]:.0f}%</b> (zwykle {b["dd"]:.0f}%).</p>')
    if akt:
        akt.sort(key=lambda a: -abs(a[0]))
        wiersze = []
        for d, op, s in akt:
            oc = "historycznie dobry znak" if d > 1 else "historycznie słabszy okres" if d < -.6 else "historycznie bez większego znaczenia"
            ry = f'<b class="ryz">⚠️ spadek ≥5% po drodze: {s["dd"]:.0f}%</b>' if s["dd"] >= b["dd"] + 5 else f'spadek ≥5% po drodze: {s["dd"]:.0f}%'
            wiersze.append(f'<li>{op}<br><small>{oc}: po 4 tyg. średnio {pl(s["sr"])}, wyżej w {s["plus"]:.0f}% · {ry} '
                           f'· takich okresów: {s["ep"]}</small></li>')
        h += f'<ul>{"".join(wiersze[:4])}</ul>'
        if len(wiersze) > 4:
            h += f'<details><summary>Pozostałe sygnały ({len(wiersze) - 4})</summary><ul>{"".join(wiersze[4:])}</ul></details>'
    m = S["mies"][str(dzis.month)]
    nx = S["mies"][str(dzis.month % 12 + 1)]
    h += (f'<p class="rm">📅 {MIES[dzis.month - 1].capitalize()} od 2014: średnio {pl(m["sr"])}, na plus {m["plus"]} z {m["n"]} lat'
          + (f' · {MIES[dzis.month % 12]}: {pl(nx["sr"])}, {nx["plus"]} z {nx["n"]}' if dzis.day >= 20 else "") + ".</p>")
    W = wydarzenia(dzis)
    if W:
        DN = ["pon.", "wt.", "śr.", "czw.", "pt.", "sob.", "niedz."]
        li = ""
        for d, waga, tt, op in W:
            ile = (d - dzis).days
            kiedy = "DZIŚ" if ile == 0 else "JUTRO" if ile == 1 else f"{DN[d.weekday()]} {d:%d.%m}"
            li += f'<li{" class=waz" if waga >= 2 else ""}><b>{kiedy}</b> {html.escape(tt)}{f"<br><small>{html.escape(op)}</small>" if op else ""}</li>'
        blisko = [x for x in W if x[1] >= 2 and (x[0] - dzis).days <= 3]
        h += (f'<details{" open" if blisko else ""}><summary>🗓️ Ważne wydarzenia w 2 tygodnie ({len(W)})'
              f'{" – najbliższe: " + html.escape(blisko[0][2]) if blisko else ""}</summary><ul>{li}</ul></details>')
    return h + ('<details><summary>ℹ️ Jak to czytać</summary><p>Temperatura to nastrój, a nie prognoza. Sprawdziliśmy na latach 2014–2026: '
                'nawet wszystkie wskaźniki razem nie pozwalały przewidzieć większego spadku. Mocno wykupiony rynek zwykle rósł dalej, a panika częściej '
                'była okazją niż początkiem krachu. Dlatego traktuj to jako tło, a o wejściu niech decyduje plan gry.</p></details></div>')


CSS = """
.ryn p{margin:8px 0 0;font-size:14.5px}.ryn ul{margin:8px 0 0;padding-left:18px;font-size:14.5px}.ryn li{margin:6px 0}.ryn small{color:var(--mut);font-size:13px}
.rh{display:flex;justify-content:space-between;gap:10px;font-size:16px}.rh span{color:var(--mut)}
.skala{position:relative;height:10px;border-radius:6px;margin:10px 0 3px;background:linear-gradient(90deg,#4f8dff,#58c7c0 30%,#9aa1b1 50%,#f5b84b 72%,#f06a6a)}
.skala i{position:absolute;top:-4px;width:6px;height:18px;border-radius:3px;background:var(--tx);border:1px solid var(--card);transform:translateX(-3px)}
.rs{display:flex;justify-content:space-between;color:var(--mut);font-size:12.5px}.ryn details{margin-top:10px}.ryn summary{cursor:pointer;font-weight:600;font-size:14.5px}.waz b,.ryz{color:var(--warn)}
"""
