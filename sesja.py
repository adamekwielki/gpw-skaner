"""Odświeżanie skanera w trakcie sesji. Cron GitHuba spóźnia się o kilka godzin, więc jedno zadanie
czeka na kolejne godziny samo. Użycie: python sesja.py 1|2 (część dnia – limit GitHuba to 6 h na zadanie)."""
import datetime as dt, subprocess, sys, time
from zoneinfo import ZoneInfo
from skaner import czy_sesja

PL = ZoneInfo("Europe/Warsaw")
GODZINY = {"1": ["09:20", "10:20", "11:20", "12:20", "13:20"], "2": ["14:20", "15:20", "16:20", "17:35"]}


def teraz():
    return dt.datetime.now(PL)


def pilnuj_poziomow(cel):
    """Do czasu kolejnego skanu co 5 minut sprawdza poziomy.json (alerty na telefon)."""
    while (zostalo := (cel - teraz()).total_seconds()) > 0:
        if zostalo > 120 and dt.time(9, 5) <= teraz().time() <= dt.time(17, 10):
            subprocess.run("timeout 90 python poziomy.py && bash zapisz_poziomy.sh", shell=True)
        time.sleep(max(0, min(300, (cel - teraz()).total_seconds())))


def main():
    t = teraz()
    if not czy_sesja(t.date()):
        print("dziś nie ma sesji"); return
    if not dt.time(7, 45) <= t.time() <= dt.time(17, 45):
        print("poza godzinami sesji"); return
    for g in GODZINY[sys.argv[1]]:
        cel = dt.datetime.combine(t.date(), dt.time.fromisoformat(g), PL)
        czekaj = (cel - teraz()).total_seconds()
        if czekaj < -600:      # ta godzina już minęła
            continue
        pilnuj_poziomow(cel)
        print("==", teraz().strftime("%H:%M"), "skan", flush=True)
        for cmd in ("git fetch -q origin main && git reset -q --hard origin/main",
                    "timeout 900 python skaner.py --out docs/index.html --no-open", "bash publikuj.sh"):
            if subprocess.run(cmd, shell=True).returncode:
                print("błąd:", cmd, flush=True); break


if __name__ == "__main__":
    main()
