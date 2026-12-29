"""Alerty o przebiciu poziomów (poziomy.json) na telefon.
Każdy poziom daje jeden alert; uzbraja się ponownie, gdy kurs cofnie się o 2% na drugą stronę.
Przy wybiciu w górę przychodzi osobne potwierdzenie, gdy obrót dnia dojdzie do 3× normy.
Użycie: python poziomy.py [--sucho]   (stan: docs/poziomy_stan.json)"""
import datetime as dt, json, os, sys
from pathlib import Path
from zoneinfo import ZoneInfo

TU = Path(__file__).parent
STAN = TU / "docs/poziomy_stan.json"
OBROT_X = 3.0
COFKA = 0.02


def pl(x, m=2):
    return f"{x:.{m}f}".replace(".", ",")


def decyzja(p, kurs, obrot_x, st):
    """Zwraca (nowy_stan, lista_wiadomości). st: {} | {"a": 1} | {"a": 1, "ob": 1}"""
    gora = "nad" in p
    lv = p["nad"] if gora else p["pod"]
    przebity = kurs > lv if gora else kurs < lv
    cofniety = kurs < lv * (1 - COFKA) if gora else kurs > lv * (1 + COFKA)
    st, msg = dict(st), []
    if cofniety:
        return {}, []
    if not przebity:
        return st, []
    duzy = obrot_x >= OBROT_X
    if not st.get("a"):
        st["a"] = 1
        if gora:
            st["ob"] = int(duzy)
            dop = "✅ duży obrót" if duzy else "obrót jeszcze bez potwierdzenia"
            msg.append(f"🚀 {p['nazwa']} {pl(kurs)} – powyżej {pl(lv)} ({p['opis']}). Obrót dziś {pl(obrot_x, 1)}× normy, {dop}.")
        else:
            msg.append(f"🔻 {p['nazwa']} {pl(kurs)} – poniżej {pl(lv)} ({p['opis']}).")
    elif gora and duzy and not st.get("ob"):
        st["ob"] = 1
        msg.append(f"✅ {p['nazwa']} {pl(kurs)} – nad {pl(lv)} i obrót już {pl(obrot_x, 1)}× normy. Wybicie z dużym obrotem.")
    return st, msg


def notowania(tickery):
    import yfinance as yf
    dzis = dt.datetime.now(ZoneInfo("Europe/Warsaw")).date()
    s = [t + ".WA" for t in tickery]
    m = yf.download(s, period="5d", interval="5m", auto_adjust=False, progress=False, group_by="ticker")
    d = yf.download(s, period="4mo", interval="1d", auto_adjust=False, progress=False, group_by="ticker")
    out = {}
    for t in tickery:
        try:
            q = m[t + ".WA"].dropna(subset=["Close"])
            q = q[q.index.tz_convert("Europe/Warsaw").date == dzis]
            h = d[t + ".WA"].dropna(subset=["Close"])
            h = h[h.index.date < dzis]
            if len(q):
                norma = float((h["Close"] * h["Volume"]).tail(60).median()) or 1.0
                out[t] = (float(q["Close"].iloc[-1]), float((q["Close"] * q["Volume"]).sum()) / norma)
        except Exception as e:
            print("poziomy:", t, "błąd", e)
    return out


def sprawdz(sucho=False):
    """True, jeśli zmienił się stan (trzeba go opublikować)."""
    dzis = dt.datetime.now(ZoneInfo("Europe/Warsaw")).date()
    try:
        stan = json.loads(STAN.read_text(encoding="utf-8"))
    except Exception:
        stan = {}
    stary, msg = json.dumps(stan, sort_keys=True), []
    P = [p for p in json.loads((TU / "poziomy.json").read_text(encoding="utf-8"))["poziomy"] if dzis.isoformat() <= p["do"]]
    N = notowania(sorted({p["t"] for p in P})) if P else {}
    for p in P:
        if p["t"] not in N:
            continue
        kurs, ox = N[p["t"]]
        k = f"{p['t']}:{'nad' if 'nad' in p else 'pod'}:{p.get('nad', p.get('pod'))}"
        n, w = decyzja(p, kurs, ox, stan.get(k, {}))
        print(f"poziomy: {k} kurs {kurs:.2f} obrót {ox:.1f}x {n}")
        stan[k] = n
        msg += w
    for u in json.loads((TU / "uwagi.json").read_text(encoding="utf-8")):
        k = "uwaga:" + u["od"] + u["tytul"]
        if u.get("telefon") and u["od"] <= dzis.isoformat() <= u["do"] and k not in stan:
            stan[k] = 1
            msg.append(f"{u['tytul']}\n{u['tekst']}")
    stan = {k: v for k, v in stan.items() if v}
    zmiana = json.dumps(stan, sort_keys=True) != stary
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if sucho or (msg and not topic):
        print("SUCHO:\n" + "\n".join(msg))
        return False
    if msg:
        from skaner import _ntfy
        _ntfy(topic, "🎯 Poziomy na GPW", "\n\n".join(msg), "dart", 4)
        print(f"poziomy: wysłano {len(msg)}")
    if zmiana:
        STAN.write_text(json.dumps(stan, indent=1, ensure_ascii=False), encoding="utf-8")
    return zmiana


if __name__ == "__main__":
    sys.exit(0 if sprawdz("--sucho" in sys.argv) is not None else 1)
