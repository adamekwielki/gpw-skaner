# Pamięć badań – Skaner GPW

Plik czytają agenci przed każdą pracą i uzupełniają po niej. Zasada: **nie testujemy drugi raz tego, co już tu jest**, chyba że są nowe dane albo nowy pomysł na wariant.

## Protokół testów (obowiązkowy)
- Decyzja na zamknięciu dnia t, wejście na otwarciu t+1 (albo zlecenie z limitem). Koszt 0,4% na transakcję (GPW).
- Filtr płynności: mediana obrotu 20 sesji ≥ 200 tys. zł, cena ≥ 1 zł. Jedna pozycja naraz na spółkę na regułę.
- Take-profit / stop symulowane na świecach godzinowych; przy remisie TP/stop liczymy stop.
- Parametry wybierane tylko na okresie treningowym, wynik raportowany na teście (dane spoza dopasowania) + wynik kwartalny.
- **Zawsze porównanie z losowym wejściem przy tym samym wyjściu** – przy TP 2–3% nawet losowe wejście ma ~70% winrate.
- Uwaga na przeuczenie: im więcej wariantów, tym ostrzej oceniać. Min. ~40 transakcji w treningu.

## Reguły w skanerze (potwierdzone)
| Reguła | Definicja | Wyjście | Wynik testów |
|---|---|---|---|
| 🔥 Panika | RSI2 indeksu równowagowego płynnych spółek < 10 i spółka −10% w 5 sesji | limit +3%, najpóźniej 10 sesji, bez stopu | ~95% zyskownych, śr. +2,5% w ~3 dni; ~20 epizodów w 2 lata |
| 🚀 Wystrzał | +8% przy wolumenie ≥ 2,5× średniej 20d → limit L = C − 0,618·(C − C_pre), ważny 15 sesji | limit +2%, najpóźniej 10 sesji | ~90% zyskownych, śr. +1,5%; rzadkie straty do −30% |
| 📉 5 spadków | 5 spadkowych zamknięć z rzędu, kurs nad SMA100 | RSI2 > 70 lub 7 sesji | +1,1–1,5% |
| 📈 Wybicie | nowy szczyt zamknięcia 120 sesji, wolumen ≥ 1,5× mediany, nad SMA200 | trzymaj 10 sesji (TP szkodzi) | +1,5–2%, ~50% zyskownych |
| 📉 RSI2 | RSI2 < 5 nad SMA200 | RSI2 > 70 lub 7 sesji | +0,7% |
| 🌀 CHOP | CHOP był > 60 w 10 sesjach, teraz < 50, kurs w trendzie, RSI2 rynku < 30 | limit +3%, 10 sesji | ~73% zyskownych, +0,5–1%, pewność umiarkowana; **14 lat (06.12.2026): 64% / 71%, −0,4% / +0,3%, przewaga nad losowym +0,2 / +0,5 pkt – słaba** |
| 👔 Insiderzy | zakup członka zarządu ≥ 100 tys. zł (14 dni) | – | +1% vs rynek w 10 dni; po spadku kursu −3% (ostrzeżenie) |
| 📉 Mocne cofnięcie (od 15.11.2026) | RSI2 < 10, kurs nad SMA200, spółka −8% lub więcej w 5 sesji (bez paniki rynku) | limit +3%, najpóźniej 10 sesji, bez stopu | 14 lat: 85% / 82% zyskownych, śr. +1,1% / +0,5% (trening/test), 13/14 lat na plus; 5% transakcji traci >10%; losowe wejście z tym wyjściem: 64%, −0,4% |

Ryzyko: ATR > 5% dziennie → pół pozycji (co 10. transakcja traci >10%). CHOP i RSI2 przy ATR > 5% nie trafiają do TOP 5. Stopy −5%/−8% pogarszały każdą regułę.

## Przetestowane – NIE działa (nie powtarzać bez nowego pomysłu)
- Stoch RSI zakręcający z dołu (1D, 4H, tygodniowy, poziomy <10/<20/<30, przecięcie K>D) – gorzej niż losowo.
- Odbicie od SMA200 + zakręt Stoch RSI; „naładowany” CHOP ≥ 60 sam; zwężenie zakresu (ATR spada) + CHOP; Bollinger squeeze.
- Zaokrąglone dno (round bottom) – w trakcie miski −0,4%, wybicie ponad krawędź miski −2% (pułapka).
- Gonienie dzień po wystrzale (−1 do −3%), kupno po krachu na wolumenie (−3,9%), wybicie drugiej fali.
- Odbicia od SMA na 1H; ciasny stop na 10-dniowym dołku; wyjście na Stoch RSI 4H ≥ 80.
- TP przy wybiciu (szkodzi), TP przy RSI2/5 spadkach (nic nie daje), TP zależny od ATR (nie lepszy od stałego %).
- Wolumen: dotknięcie POC/VAL, VWAP 20d, AVWAP od wystrzału, udział fixingu, OBV/dywergencje – średnia ~0.
- Dywidendy (29.11.2026): kupno „pod dywidendę” 3–10 sesji przed odcięciem (przewaga = placebo), gra na dzień odcięcia (po podatku ujemna).
- Wejście 🔥 paniki / 🌀 CHOP na fixingu dnia sygnału zamiast na otwarciu t+1 (06.12.2026) – CHOP bez różnicy, panika +0,2–0,4 pkt tylko dzięki 2020/2022 (szczegóły niżej).
- Filtr wielkości spółki: małe spółki NIE są bardziej stratne w % strat >10%, a zarabiają najwięcej – nie wycinać.

## Słabe ślady (do obserwacji na żywo)
- Profil wolumenu: cena w „dziurze” profilu 60 sesji nad POC, TP 5% – +0,4–0,6%, przewaga nad losowym 8/8 kwartałów.
- Wybicie ponad VAH60 przy wolumenie > 2× – +0,5%.
- Wysychanie wolumenu na korekcie, potem wzrost na wolumenie – mało transakcji.
- ⚠️ **2026-12-03 – 🔥 Panika na żywo poniżej tabeli reguł:** 36 zamkniętych, 86% zyskownych, śr. +0,57% vs „~95%, +2,5%” w tabeli (średnia o ~1,9 pkt gorsza). Zgodne z badaniem 14-letnim (84–85%, +0,3% / +0,9%). Cała różnica z kilku strat po 10 sesjach (BMC −41,4% – dołek 52 tyg., ujemny kapitał; ODL −9,9%; S2B −5,4%), mediana +2,6%. Traktować tabelę jako zawyżoną; filtr dla paniki (hipoteza 10, np. bez spółek z ⚠️ dołkiem 52 tyg.) – priorytet.

## Zmiany w skanerze 15.11.2026 (po badaniu na 14 latach)
- 📈 Wybicie: pełną rangę ma tylko wybicie na roczny szczyt (52 tyg.); wybicie 120 sesji, które nie jest rocznym szczytem, jest oznaczone „słabsze” (−18 pkt, poza TOP 5). Trzymanie 10–20 sesji.
- 📉 RSI2: +6 pkt, gdy kurs ≥10% pod rocznym szczytem; tuż pod szczytem „słabsze” (poza TOP 5).
- 🚀 Wystrzał: dwa limity po pół pozycji – 38,2% i 61,8% korekty. Na 14 latach (TP +2%, 10 sesji): limit 38,2% wypełnia się w 74% przypadków (84–85% zyskownych, +1,4% / +1,0%), limit 61,8% w 59% (87% / 86%, +1,4% / +1,4%), limit 50% w 65% (+1,3% / +1,0%). Dziennik na żywo dalej liczy tylko limit 61,8%.
- ⚠️ Ostrzeżenie „nowy dołek 52 tyg.” (ostatnie 20 sesji), ramka sezonowa (15.11–15.12 słabo, 27.12–15.01 mocno), wyszukiwarka „Moje spółki” z oceną dla posiadacza.
- Sprawdzone i odrzucone jako nowa reguła: cofnięcie po świeżym szczycie 52 tyg. (RSI2 < 15): 66–80% zyskownych z TP, ale średnio tylko +0,1–0,3%. TP dla RSI2 / 5 spadków: winrate 76–85%, ale średnia spada do +0,3–0,7% (wyjście RSI2 > 70 lepsze).
- Harmonogram: cron GitHuba spóźnia się nawet o kilka godzin (13.11: skan z 17:20 ruszył o 23:00) – skan po sesji i poranny uruchamiają agenci przez workflow_dispatch.

## Psychologia inwestorów – badanie 14.11.2026 (386 spółek, dzienne 2013–2026, trening 2013–21 / test 2022–26)
Metoda: wejście na otwarciu t+1, koszt 0,4%, „przewaga” = wynik minus średnia wszystkich płynnych spółek kupionych tego samego dnia. Skrypty: `badania/skrypty/2026-11-14_psychologia_*.py` (dane: yfinance, auto_adjust=False; uwaga – lista to spółki notowane dziś, więc wyniki bezwzględne są lekko zawyżone).

**Potwierdzenie starych reguł na 14 latach (pierwotne testy miały 2 lata):** RSI2<5 nad SMA200: 63% zyskownych, +0,9% / +0,6% (trening/test), 14/14 lat; 5 spadków nad SMA100: 65%, +1,1% / +1,0%, 13/14 lat; wybicie 120 sesji + wolumen: +1,5% / +1,2% w 10 sesji, 13/14 lat.

**Działa:**
- **Kotwica 52 tygodni (anchoring).** Nowy szczyt 52 tyg. + wolumen ≥1,5×: +1,6% / +1,2% w 10 sesji, +2,3% / +2,3% w 20 sesji; przewaga +1,9 pkt, 14/14 lat; ~52% zyskownych (zysk z dużych ruchów), 12% transakcji traci >10%. Wybicie 120 sesji, które NIE jest szczytem 52 tyg.: tylko +0,4% / +0,8%, nieistotne → cała siła reguły 📈 pochodzi ze szczytu 52 tyg.
- **Nowy dołek 52 tyg. = nie łapać.** Przewaga −1,5 / −1,0 pkt w 10 sesji i −2,7 / −1,8 pkt w 20 sesji (1/14 lat na plus), także z RSI2<5.
- **RSI2<5 nad SMA200 działa dużo lepiej, gdy kurs jest ≥10% pod szczytem 52 tyg.:** +1,5% / +0,9% (65% zyskownych, 14/14 lat) vs +0,3% / +0,35% blisko szczytu. Dla 5 spadków podobnie (+1,5/+1,1 vs +0,7/+1,0).
- **Wybicia: wejście na zamknięciu dnia sygnału zamiast na otwarciu t+1 daje +0,2–0,5 pkt** (noc po wybiciu jest dodatnia). Przy RSI2 / 5 spadkach bez różnicy.
- **Noc vs sesja:** średnio cały zysk rynku powstaje w nocy (zamknięcie→otwarcie +0,13%/dzień), a w trakcie sesji rynek traci (−0,08%/dzień, wt–czw najgorzej); stabilne w obu okresach. Po wystrzale (+8%, wolumen 2,5×): noc +1,5% / +0,9%, następna sesja −0,6% → kupowanie rano po wystrzale to płacenie za emocje tłumu.
- **Kalendarz:** poniedziałek najlepszy dzień (+0,14%, oba okresy); pierwsze 3 sesje miesiąca +0,15%/dzień vs +0,02% w reszcie; sesja przed świętem +0,2% (mała próba). Za małe na samodzielną grę, dobre do wyboru momentu.
- **Przełom roku:** 27.12 → 15.01 wszystkie płynne spółki średnio +3,5% (10/13 lat na plus), 20% najgorszych spółek roku +4,6% (12/13 lat na plus). Okres 15.11 → 15.12 słaby: −1,2% (4/12 lat na plus). Tylko 13 obserwacji – sezonowość, nie pewnik.

**Efekt loterii (ostrzeżenie):** 20% najbardziej zmiennych spółek przegrywa z rynkiem o ~0,7 pkt na 20 sesji (2/14 lat na plus); 10% spółek z największym jednodniowym skokiem w ostatnich 20 sesjach: −0,6 / −0,9 pkt. Zmienne spółki opłacają się tylko z sygnałem (np. szczyt 52 tyg. przy ATR ≥5%: +6% w 20 sesji, ale mała próba i duży rozrzut).

**Nie działa:** okrągłe ceny (przebicia i odbicia identyczne jak przy losowych poziomach „placebo”); serie 4–6 wzrostów z rzędu (brak efektu); powrót kursu „na zero” do średniego kosztu zakupu po stracie >20% (lekko ujemny, mała próba, nieistotny); cofnięcie RSI2<10 tuż przy szczycie 52 tyg. (przewaga +0,5 pkt, ale wynik po kosztach ~+0,2%).

**Słaby ślad:** luka paniki – gdy cały rynek otwiera się ≤ −1,5% (24 dni w 13 lat), spółki z luką ≤ −4% kupione na otwarciu dają po 2 sesjach +1,3% / +4,3% (61–78% zyskownych); tego samego dnia do zamknięcia wynik niestabilny.

## Wpływ USA na GPW (badanie 11.2026, 550 sesji)
- Wczorajszy S&P 500 silnie wpływa na lukę na otwarciu GPW (korelacja ~0,45), ale prawie wcale na sesję po otwarciu (~0,05).
- Po spadku S&P > 2%: otwarcie GPW średnio −0,5 do −0,7%, potem w ciągu dnia brak dalszego spadku (mniejsze spółki lekko odrabiają).
- VIX: korelacja z luką −0,40. Powiązania sektorowe (SMH→CDR, XLE→PKN, XLF→banki) słabsze niż sam S&P.
- Wniosek: po złej nocy w USA nie sprzedawać na otwarciu; wejścia „na otwarciu” można ustawiać limitem nieco niżej.

## Rynek USA jako miejsce gry (badanie 11.2026)
- Proste przewagi z GPW w USA w większości nie działają (wybicia ujemne, RSI2/IBS +0,1–0,4%).
- „SPY RSI2 < 10 + spółka −10% w 5 dni nad SMA200”: przewaga ~+0,5%, krucha; przy koszcie 1% (konto PLN w XTB) strata.
- Wystrzał z limitem w USA: przewaga pozorna (artefakt porównania); ślad tylko przy wystrzałach ≥ 15%.
- Decyzja: skupiamy się na GPW, USA tylko jako tło.

## USA → 🔥 panika na GPW – badanie 15.11.2026 (hipoteza 1; 140 spółek z TICKERY, dzienne 2013–2026, trening 2013–21 / test 2022–26)
Skrypt: `badania/skrypty/2026-11-15_usa_panika.py`. Panika = RSI2 indeksu równowagowego < 10; sygnał USA dla sesji t = ostatnia sesja USA przed t. TP +3% na High dziennym, 10 sesji, koszt 0,4%.
- **Jako ostrzeżenie – słabe.** Po S&P < −2% szansa, że tego samego dnia RSI2 rynku spadnie < 10, rośnie z ~7% do 15% / 19% (trening/test), a w ciągu 3 sesji z ~18% do ~38%. Gdy rynek już słaby (RSI2 < 30): 35% / 45% vs 29% / 25%. Ale tylko ~5% początków paniki poprzedza spadek S&P > 2% lub VIX +20% – paniki na GPW są w większości „domowe”. VIX > 30 sam nic nie mówi.
- **Jako filtr reguły – NIE działa.** 🔥 panika z sygnałem z USA w 3 dni: −0,16% / +0,82% (2020 i 2022 ciągną w dół, 9% transakcji traci >10%); bez sygnału z USA: +0,33% / +0,89%. Nie dodawać.
- **Wczesne wejście (open t po S&P < −2%, spółka już −10%/5d): +0,31% / +0,71%**, 23/30 kwartałów – tyle samo co obecna reguła, nie lepiej.
- **Słaby ślad (ten sam co „luka paniki”):** S&P < −2% i średnia luka otwarcia płynnych spółek < −1% → kupno wszystkiego na otwarciu, TP +3%/10 sesji: +0,8% / +1,6% na transakcję vs losowy dzień −0,4% / −0,3%, 11/12 kwartałów. Ale tylko 21 dni w 13 lat (5 w teście), średnia po dniach ~+0,2% przez 6.03.2020 (−14,6%); bez tego ~+0,9%. Luka ≥ −1% przy tym samym S&P: nic (+0,0%). Wniosek praktyczny: po złej nocy w USA nie sprzedawać na otwarciu, a duża luka w dół to raczej okazja niż sygnał ucieczki – ale za mało danych na regułę.
- Przy okazji: 🔥 panika (obecna definicja) na 14 latach: 84% / 85% zyskownych, +0,29% / +0,86%, 10/14 lat i 36/55 kwartałów na plus, przewaga nad losowym dniem +0,7 / +1,2 pkt, 7% transakcji traci >10% → dodatnia, ale daleko od „95%, +2,5%” (hipoteza 10).

## 🌙 Dogrywka (hipoteza 2) – badanie 22.11.2026
Skrypty: `badania/skrypty/2026-11-22_dogrywka*.py`. Dane: godzinowe yfinance (137 spółek z TICKERY, 22.01.2024–18.11.2026; trening < 1.06.2025, test ≥ 1.06.2025) + przybliżenie na dziennych 2013–2026 (trening 2013–21 / test 2022–26). Sygnał: kurs o 16:00 (zamknięcie świecy 15:00) ≥ +8% do wczorajszego zamknięcia → kupno po kursie zamknięcia (fixing), sprzedaż następnego dnia. Koszt 0,4%. Przewaga = wynik − średnia wszystkich płynnych spółek kupionych na fixingu tego samego dnia (losowe wejście, to samo wyjście; losowe daje −0,2 do −0,3% po koszcie).
- **Godzinowe, +8% o 16:00 (n = 144 / 255):** sprzedaż na otwarciu t+1: +0,08% / +0,22%, 42% / 48% zyskownych, przewaga +0,37 / +0,38 pkt; **sprzedaż o 10:00 t+1: +0,32% / +0,54%, przewaga +0,62 / +0,83 pkt**; zamknięcie t+1: +0,02% / +0,44%; zamknięcie t+2: +0,74% / +0,87% (większy rozrzut). Przewaga dodatnia w 11/12 kwartałów (otwarcie) i 10/12 (10:00), ale wynik bezwzględny > 0 tylko w 8/12 kwartałów – cały 2024 ≈ 0 lub lekko pod kreską.
- Progi: im większy skok, tym lepiej – +10%: wyjście 10:00 +0,62% / +0,84%; +15%: +1,5% / +3,3% (mała próba 16 / 40). Pasmo +5–8% ≈ nic (+0,0%). Wolumen ≥ 2,5× do 16:00 nie poprawia stabilnie. Spółka, która o 16:00 jest > 3% pod szczytem dnia, gorsza na zamknięciu t+1.
- **Dzienne 2013–2026 (dzień ≥ +8%, n = 1262 / 1095):** noc (zamknięcie → otwarcie t+1) +0,63% / +0,34% po koszcie, przewaga +0,68 / +0,55 pkt, **13/14 lat z przewagą, 10/14 lat na plus po koszcie**; bez 2020: +0,25%, przewaga +0,51. Mediana ~0, tylko ~2% nocy traci > 5% (najgorsza w godzinowych −16%, LWB 7.04.2026). Kontrola: spółki −8% o 16:00 – brak efektu.
- Cena między 16:00 a fixingiem średnio bez zmian (+0,02%) – decyzja o 16:00 nic nie traci.
- **Ocena: działa, ale cienko.** Przewaga nad losowym wejściem stabilna (oba okresy, oba źródła danych), wynik netto +0,2–0,5% na noc przy ~45–50% zyskownych – opłaca się tylko przy niskim koszcie i wielu małych transakcjach. Pewność umiarkowana (2,9 roku danych godzinowych, lista spółek dzisiejsza). Do sprawdzenia przez Adama: czy XTB przyjmuje zlecenia na fazę zamknięcia (16:50–17:00) / dogrywki (17:00–17:05).

## 💰 Dywidendy (hipoteza 5) – badanie 29.11.2026
Skrypty: `badania/skrypty/2026-11-29_dywidendy*.py`. Dane: yfinance dzienne surowe (auto_adjust=False) + dywidendy z Yahoo dla TICKERY, 2013–2026: **588 odcięć w 96 spółkach** (trening 2013–21: 285, test 2022–26: 303), mediana stopy 3,4%. Daty Yahoo = pierwszy dzień bez dywidendy (mediana luki nocnej w tym dniu = −0,72× dywidenda, 69% zdarzeń z luką < −0,5×) – w większości poprawne, ale Yahoo nie ma wszystkich dywidend. Koszt 0,4%, podatek 19% od dywidendy. Przewaga = wynik − średnia wszystkich płynnych spółek w tym samym oknie.
- **Wzrost przed odcięciem (otwarcie 10 sesji przed → zamknięcie ostatniego dnia z prawem):** cena +0,9% / +0,7%, przewaga **+1,0 / +1,0 pkt**, 11/14 lat, 24/33 kwartałów (14/20 / 10/13), ale tylko 45% / 53% zyskownych; bez 2020 +0,7 / +1,0; obcięte 5/95% +0,4 / +1,0. **Placebo zabija efekt:** te same spółki w oknie 30→21 sesji przed odcięciem: +0,8 / +1,5 pkt, 20→11: +0,6 / +0,8, 15→6: +0,7 / +0,6 → to w większości ogólna przewaga spółek dywidendowych z dzisiejszej listy (survivorship + wiosna), a nie efekt dywidendy (dodatkowo ~+0,3–0,6 pkt w treningu, ~0 w teście). Okna 5 i 3 sesje przed: +0,4 / +0,0 pkt – nic.
- **Gra „na dywidendę” (kupno na zamknięciu ostatniego dnia z prawem, sprzedaż w dniu odcięcia) – NIE działa:** po podatku i koszcie −0,2% / −0,7% (do zamknięcia) i +0,1% / −0,3% (na otwarciu), 34–52% zyskownych. Kurs spada średnio o ~70–100% dywidendy.
- **Po odcięciu dużej dywidendy (≥ 3%) – słabo (ostrzeżenie):** kupno na otwarciu w dniu odcięcia, 10 sesji: przewaga −0,8 / −1,5 pkt, 5 sesji: −1,0 / −1,0, z TP +3%/10 sesji: −0,5 / −0,7 pkt (5/14 lat); okno 0→9 sesji z przewagą tylko 1/14 lat. Przy małej dywidendzie (< 3%) bez efektu (±0,3, niestabilnie). Placebo 20→29 sesji po: −1,0 / +0,8 → słabość głównie w pierwszych 2 tygodniach.
- Ocena: **brak nowej reguły**. Praktycznie: nie kupować „bo zaraz dywidenda” (zysk z wzrostu przed odcięciem to w większości efekt spółki, nie daty), nie grać na odcięcie (podatek), a sygnały odbicia w spółce tuż po odcięciu dużej dywidendy traktować ostrożniej (hipoteza 12). Skaner używa cen skorygowanych (auto_adjust=True), więc sam spadek o dywidendę nie generuje fałszywych sygnałów.

## ⏱️ Panika / CHOP – wejście na fixingu zamiast na otwarciu t+1 (hipoteza 6) – badanie 06.12.2026
Skrypty: `badania/skrypty/2026-12-06_fixing_*.py`. Dane: yfinance dzienne 136 spółek z TICKERY 2013–2026 (trening 2013–21 / test 2022–26) + godzinowe ~2024–11.2026 (trening < 1.12.2025, test ≥ 1.12.2025). Wyjście jak w skanerze: limit +3% od ceny zakupu, najpóźniej zamknięcie 10. sesji po dniu sygnału, bez stopu, koszt 0,4%, jedna pozycja na spółkę. Losowe = wszystkie płynne spółki kupione tego samego dnia tym samym sposobem (fixing / otwarcie).
- **🔥 Panika, dzienne (n = 568 / 526):** fixing +0,66% / +1,15% (85% / 86% zyskownych) vs otwarcie t+1 +0,37% / +0,67% (83% / 83%) → **różnica +0,29 / +0,48 pkt**, po odjęciu losowej „nocy” tych samych dni +0,44 / +0,17 pkt; 10/14 lat, ale tylko 28/55 kwartałów (w większości transakcji oba wejścia dają ten sam wynik – limit +3% i tak wchodzi). **Bez 2020 i 2022: +0,17 / +0,07, ponad losowe +0,18 / −0,05 → efekt to kilka dużych luk w górę po panice (2020, 2022).** Fixing wygrywa przy luce w górę (> 3%: +4,4% vs +0,6%), przegrywa przy luce w dół (> 1%: −0,2…+0,1% vs +0,6…+1,0%).
- **🔥 Panika, godzinowe:** sygnał da się liczyć o 16:00 (RSI2 rynku 16:00 vs zamknięcie: korelacja 0,95), ale zbiory się różnią: 305 sygnałów na zamknięciu, 327 o 16:00, wspólnych 247 (~20% fałszywych / przegapionych). Ten sam zbiór: fixing − otwarcie +0,18 / +0,06 pkt (losowe +0,13 / +0,20) → nic ponad zwykłą noc. Realna strategia „sygnał 16:00 → fixing”: +1,06% / +0,86% vs obecna „zamknięcie → otwarcie” +0,91% / +1,58% (test gorszy). Wejście o 10:00 t+1: bez stabilnej różnicy.
- **🌀 CHOP – NIE (n = 952 / 927):** fixing −0,31% / +0,34% vs otwarcie −0,38% / +0,31%, różnica +0,07 / +0,03 (mniej niż losowa noc +0,11 / +0,15), 8/14 lat, 32/56 kwartałów; godzinowe −0,03 pkt.
- **Przy okazji – 🌀 CHOP na 14 latach jest słaby:** limit +3%/10 sesji: 64% / 71% zyskownych, średnio −0,4% / +0,3% (wejście na otwarciu), przewaga nad losowym +0,2 / +0,5 pkt; 2013–2019 co roku pod kreską, 2020–26 lekko na plus. Na żywo (12 zamkniętych: 58%, +0,14%) zgodne z tym, a nie z „~73%, +0,5–1%” w tabeli.
- **Ocena: brak zmiany w skanerze.** Panika: słaby ślad (+0,2–0,4 pkt) skupiony w dwóch latach, w godzinowych i w teście bez 2020/2022 znika, a decyzja o 16:00 myli się w ~1/5 przypadków. Praktycznie: kto i tak siedzi przy rynku w dniu paniki, może kupić na fixingu – średnio nie traci – ale reguła zostaje „otwarcie t+1”.

## Kolejka hipotez do zbadania (agent badawczy bierze pierwszą niezbadaną)
4. Reakcja na raporty kwartalne: luka po raporcie i dryf w kolejnych 5–10 sesjach. **29.11.2026: brak danych** – historii dat raportów nie da się pobrać z tego środowiska (Yahoo earnings_dates, bankier.pl, gpw.pl zablokowane przez proxy; t.calendar daje tylko najbliższą datę). Potrzebne źródło dat (np. plik CSV z kalendarzem raportów od Adama albo zbieranie dat na żywo przez skaner od teraz).
7. Rotacja sektorowa: czy najsilniejszy sektor z 1–3 miesięcy dalej wygrywa przez kolejny miesiąc.
8. Luka paniki na otwarciu (rynek ≤ −1,5%): potwierdzić na danych godzinowych, o której najlepiej kupować i kiedy wychodzić.
9. Przełom roku: czy efekt 27.12→15.01 jest silniejszy dla małych spółek / przegranych roku po odjęciu rynku; jak wyglądał w latach 2005–2012.
10. 🔥 Panika na 14 latach wypada dużo słabiej niż w pierwotnym teście 2-letnim (84–85% zyskownych, śr. +0,3% / +0,9%, 36/55 kwartałów na plus vs „~95%, +2,5%”) – sprawdzić na danych godzinowych i szukać filtra (głębsze RSI2 rynku < 5, spółka −15%, RSI2 spółki, odległość od szczytu 52 tyg.), zanim uznamy ją za najsilniejszą regułę.
11. 🌙 Dogrywka – filtry nocy: czy wynik zależy od sesji w USA po 17:00 (S&P od 17:00 do zamknięcia), od siły całego rynku tego dnia i od ESPI/raportu w dniu skoku; oraz czy łączenie z 🚀 wystrzałem (sprzedaż rano, potem limit 38,2/61,8%) poprawia łączny wynik.
12. Po odcięciu dużej dywidendy (≥ 3%): czy sygnały 📉 RSI2 / 📉 mocne cofnięcie / 5 spadków w ciągu 10 sesji od odcięcia są słabsze niż zwykle (badanie 29.11: sama spółka po odcięciu traci do rynku ~1 pkt w 10 sesji) – jeśli tak, ostrzeżenie w skanerze.
13. 🔥 Panika – wejście limitem poniżej zamknięcia (np. −1…−3% od zamknięcia t, ważny tylko sesję t+1) zamiast na otwarciu: badanie 06.12 pokazało, że po sygnale paniki luka w dół > 1% zdarza się w ~17% przypadków i wtedy wejście na otwarciu daje +0,6–1,0% vs −0,2–0,1% na fixingu. Sprawdzić, czy limit łapie te luki bez utraty zbyt wielu transakcji (koszt niewypełnienia = przegapione odbicia z luką w górę).

## Dziennik prac (najnowsze na górze)
- 2026-12-07: po sesji – ręczny skan 18:15 OK; 2 zamknięte, obie zyskowne: 📈 WAS +6,0% (10 sesji), 🔥 CTX +2,6% (TP); na żywo 83 zamknięte, 77% zyskownych, śr. +1,26% (TOP 5: 28, 75%, +0,16%); 🔥 panika 37: 86%, +0,63% – ostrzeżenie bez zmian, brak nowych; NTT (📉 cofnięcie) kupiona dziś 20,30 → 19,00 (−6,8%), CRQ wypełnił limit 38,2% (dziennik go nie liczy); lekka przecena (równowagowa −0,46%, ETF WIG20TR +0,5%), RSI2 rynku 32 (z 94); nowe 📈 ACP; brak 🔥/nowych 📉 cofnięć; TOP 5: NTT, TXT, CRQ ★★★, MDV, TOR.
- 2026-12-06: badanie tygodniowe – hipoteza 6 (wejście 🔥 paniki / 🌀 CHOP na fixingu): CHOP bez różnicy; panika +0,3 / +0,5 pkt na 14 latach, ale tylko dzięki 2020/2022, w godzinowych ≈ losowa noc, sygnał o 16:00 różny od zamknięcia w ~20% → brak zmiany; przy okazji CHOP na 14 latach słaby (−0,4% / +0,3%). Nowa hipoteza 13 (limit poniżej zamknięcia dla paniki). Na żywo (stan 4.12): 81 zamkniętych, 77% zyskownych, śr. +1,19%; tydzień 30.11–4.12: 24 zamknięte, 50%, śr. −0,85% (paniki z 19.11: BMC −41%).
- 2026-12-04: po sesji – ręczny skan 18:15 OK; 1 zamknięta: 📉 mocne cofnięcie NTT +2,6% w 1 dzień (TP), i od razu nowy sygnał cofnięcia NTT (TOP 5 #1); na żywo 81 zamkniętych, 77% zyskownych, śr. +1,19% (TOP 5: 26, 73%, −0,15%); brak nowych ostrzeżeń (tylko 🔥 panika ≥ 15, bez zmian); sesja płaska (równowagowa −0,02%, ETF WIG20TR +0,5%, LPP +18,2%), RSI2 rynku 94; nowe: 🚀 CRQ (limity), 📈 LPP, OPN; TOP 5: NTT, TXT, CRQ, MDV ★★★, TOR.
- 2026-12-03: po sesji – ręczny skan 18:15 OK; 5 zamkniętych, wszystkie stratne (śr. −12,3%): 🔥 paniki z 19.11 po 10 sesjach **BMC −41,4%**, ODL −9,9%, S2B −5,4%, ATT −2,7%, 🌀 PCO −2,0%; na żywo 80 zamkniętych, 76% zyskownych, śr. +1,17% (TOP 5: 25, 72%, −0,26%); **🔥 panika 36: 86%, +0,57% → ostrzeżenie** (vs tabela ~95%/+2,5%; zgodne z 14 latami); sesja płaska (równowagowa −0,06%, ETF WIG20TR −0,9%), RSI2 rynku 91; nowe 📉 mocne cofnięcie NTT (zmienność 16%, blokada krachu zniknęła); TOP 5: MDV ★★★, NTT ★★★, TXT ★★★, DNP, TOR.
- 2026-12-02: po sesji – ręczny skan 18:15 OK; 7 zamkniętych (4 zyskowne, śr. +5,1%): 📈 wybicia z 19.11 MDV +19,6%, KGN +18,9%, CAR −3,1%, CBF −0,1%; 🔥 DAD +2,6%, **CRQ −3,5% (pierwsza stratna panika na żywo)**, PCO 📉 RSI2 +1,1%; na żywo 75 zamkniętych, 81% zyskownych, śr. +2,07% (🔥 32: 97%, +2,50% – bez ostrzeżenia; 📈 12: 42%, +2,56%); jutro koniec 10 sesji dla paniki BMC −37,6%, ODL −11,3%; sesja spokojna (równowagowa +0,35%, ETF WIG20TR +0,2%), RSI2 rynku 94; brak 🔥/📉 cofnięć; TOP 5 (4): TXT ★★★, MDV ★★★, TOR (🚀), KGN (📈).
- 2026-12-01: debata agentów – WAS (TOP 5 #4, 📈 wybicie): poważne zastrzeżenia – aktywne ostrzeżenie zmienności (7,1%, co 5. transakcja < −10%) po rajdzie +330% r/r i niewyjaśniona umowa z ESPI 37/2026; unieważnia zamknięcie < 10,50 zł lub stop 9,61 zł. TOR i MBR: z zastrzeżeniami.
- 2026-12-01: po sesji – ręczny skan 18:16 OK; 9 zamkniętych (5 zyskownych, śr. −0,26%): 4× 🌀 CHOP z 17.11 po 10 sesjach na minusie (BNP −7,0%, PKO −4,7%, LPP −1,5%, KTY −1,3%), 3× 📉 RSI2 na plus (ALR +3,6%), ALE 🌀 i CAR 📉 cofnięcie +2,6%; na żywo 68 zamkniętych, 84% zyskownych, śr. +1,76% (🌀 CHOP 11: 64%, +0,33%); 19 otwartych śr. −0,3% (**BMC 🔥 −35%**); mocna sesja: równowagowa +1,05%, ETF WIG20TR +2,1%, RSI2 rynku 91; brak 🔥, 📉 cofnięcie tylko NTT z blokadą krachu; TOP 5: TXT ★★★, TOR, MDV (🚀), WAS, MBR (📈).
- 2026-11-30: po sesji – ręczny skan 18:16 OK; 2 zamknięte dziś (🔥 CRI, RBW: +2,6%) + zaległe z 27.11: 12 (11 zyskownych, śr. +3,2%; ACT 📈 +10,5%, AGO 📉 RSI2 −2,8%); na żywo 59 zamkniętych, 88% zyskownych, śr. +2,07% (🔥 30/30, 📈 wybicia 3/8, śr. −0,6%); 23 otwarte śr. −2,0% (paniki śr. −8,4%, BMC −20,9%); sesja płaska (równowagowa −0,1%, ETF WIG20TR +0,4%), RSI2 rynku 82, rynek wrócił nad SMA200; brak nowych 🔥/📉 cofnięć; TOP 5: MDV, TXT (🚀), ACT, KGN, BFT (📈).
- 2026-11-29: badanie tygodniowe – hipoteza 4 (raporty) odłożona: brak danych o datach raportów; hipoteza 5 (💰 dywidendy, 588 odcięć 2013–26): wzrost przed odcięciem +1 pkt nad rynkiem, ale placebo (te same spółki 3–6 tyg. wcześniej) daje tyle samo → brak reguły; gra na odcięcie po podatku ujemna; po dużej dywidendzie (≥3%) spółka −1 pkt do rynku w 10 sesji (ostrzeżenie, hipoteza 12). Na żywo (stan 27.11): 57 zamkniętych, 88% zyskownych, śr. +2,05%; 📈 wybicia 3/8, śr. −0,6%.
- 2026-11-26: debata agentów – DAT (TOP 5 #1, 🚀 wystrzał): poważne zastrzeżenia – aktywne ostrzeżenie dołka 52 tyg., niewyjaśniona przyczyna wystrzału 06.11, przychody 9M −53% r/r; unieważnia zamknięcie < 71,01 zł lub przesunięcie dużych umów na 2027.
- 2026-11-26: po sesji – ręczny skan 18:16 OK; **20 zamkniętych** (14 zyskownych, śr. +0,66%): 11× TP +2,6% (🔥, 📉 cofnięcie, 🌀), pierwsze 7 📈 wybić z 12.11 po 10 sesjach: 2/7 na plus, śr. −2,15% (ACT +12,0%, MIL −8,4%, MBK −8,2%, ING −8,0%); 🔥 panika 20/20 zyskownych (≥ 15, lepiej niż testy – bez ostrzeżenia); 37 otwartych śr. −3,0%; odbicie: średnia równowagowa +2,5%, ETF WIG20TR +1,7%, RSI2 rynku 67 (z 9); brak nowych sygnałów w dzienniku; TOP 5 tylko DAT, TOA (stare limity 🚀); nowy wystrzał TXT +16,5%.
- 2026-11-25: debata agentów – CRI (🔥 panika, TOP 3): **poważne zastrzeżenia** – raport za III kw. 26.11 w dniu wejścia, drugi epizod paniki z rzędu, spadek −11,4% bez komunikatu, NWZ 1.12. ASB i BDF z zastrzeżeniami (BDF: prawa poboru po 1,50 zł do 3.12, zajęcie akcji Bumechu).
- 2026-11-25: po sesji – ręczny skan 18:16 OK; 1 zamknięta (📉 mocne cofnięcie AGO +2,6%), na żywo 25/25 zyskownych (panika 14); 41 otwartych śr. −5,3% (paniki śr. −8,7%: CRQ −21,2%, BMC −14,6%); trzecia sesja przeceny: średnia równowagowa −1,2% (5 sesji −5,6%), ETF WIG20TR −1,9%, **RSI2 rynku 9 → drugi epizod 🔥 paniki** (10 nowych), 4× 📉 mocne cofnięcie; TOP 5: ASB, BDF, CRI, MQR, CTX (wszystkie 🔥).
- 2026-11-24: po sesji – ręczny skan 18:15 OK; 2 zamknięte (🔥 ATR, 🌀 ALE: +2,6%), na żywo 24/24 zyskownych (panika 14 – blisko progu oceny); 38 otwartych śr. −4,5% (paniki śr. −7,6%: CRQ −17,9%, BMC −17,3%); przecena: średnia równowagowa −2,0%, ETF WIG20TR −2,7%, RSI2 rynku 15, rynek pod SMA200; nowe 📉 mocne cofnięcia ASE, AGO, GPP; TOP 5: EUR ★★★, ASE, AGO, GPP, ACT.
- 2026-11-23: debata agentów – EUR (TOP 5 #1, 🚀 wystrzał): poważne zastrzeżenia – aktywne ostrzeżenie dołka 52 tyg. i wciąż niewyjaśniony spadek 29.10 (−13%); unieważnia zamknięcie < 4,36 zł. TOA i GPP: z zastrzeżeniami.
- 2026-11-23: po sesji – ręczny skan 18:15 OK; 15 zamkniętych (9× 🔥, 4× 📉 mocne cofnięcie – pierwsze na żywo, ACT 🌀, ELT 📉 RSI2; wszystkie ok. +2,6%), na żywo 22/22 zyskownych (jeden epizod odbicia); 39 otwartych śr. −2,1% (BMC −16,5%, CRQ −10,4%); odbicie: średnia równowagowa +0,9%, ETF WIG20TR +3,9%, RSI2 rynku 39 (z 1); TOP 5: EUR, TOA, WAS, GPP, DAT.
- 2026-11-22: badanie hipotezy 2 (🌙 dogrywka: +8% o 16:00 → fixing → sprzedaż rano): przewaga nad losowym +0,4–0,8 pkt w obu okresach, 11/12 kwartałów, 13/14 lat (dzienne), ale netto tylko +0,2–0,5% na noc, ~45–50% zyskownych → „działa, cienko”; propozycja etykiety w skanie przedsesyjnym 16:xx w raporcie. Na żywo (stan 20.11): 7/7 zamkniętych zyskownych (+2,6%), 29 otwartych śr. −5%.
- 2026-11-20: po sesji – cron 17:17 i ręczny skan 18:15 OK; 2 zamknięte (🔥 VOT, SLV: +2,6%), na żywo 7/7 zyskownych, ale 29 otwartych śr. −4,7% (3 na plusie; CRQ −13,9%, BMC −10,7%); przecena: średnia równowagowa −3,0%, ETF WIG20TR −4,6%, RSI2 rynku 1; 15 nowych 🔥 paniki, pierwsze 4× 📉 mocne cofnięcie (MIL, MBK, KTY, PKO); TOP 5: ICE, KGH, OML, SEV, RVU.
- 2026-11-20: Yahoo zgubił dzienną świecę 19.11 → nocny i poranny skan pokazały TOP 5 z 18.11. Skaner: odtwarza brakujące sesje z danych godzinowych, pokazuje na górze datę danych („kupno na otwarciu dd.mm”), przy nieaktualnych danych czerwony baner, brak alertów i zapisu do dziennika; w trakcie sesji baner „sygnały wstępne”.
- 2026-11-19: po sesji – cron 17:43 i ręczny skan 18:16 OK; 3 zamknięte (🔥 KGH, BMC, 🌀 ASB: każda +2,6%), na żywo razem 5/5 zyskownych; otwarte wybicia śr. −1,3% (12.11) / −0,8% (18.11), CHOP −1,8%; RSI2 rynku 6, WIG −0,6%; 8 sygnałów 🔥 paniki; TOP 5: KGH, BMC, CRQ, S2B, VOT.
- 2026-11-18: debata agentów – BMC (🔥 panika, TOP 2): **poważne zastrzeżenia** – aktywne ostrzeżenie „nowy dołek 52 tyg.”, ujemny kapitał, raport III kw. przesunięty bez daty (termin ok. 29.11 w oknie), 3 niewyjaśnione ESPI z 17.11. KGH bez zastrzeżeń, CRQ z zastrzeżeniami (raport w oknie).
- 2026-11-18: po sesji – cron 17:40 i ręczny skan 18:15 OK; 2 zamknięte (🌀 CHOP MDV, ALE: +2,6% w 1 dzień); 8 otwartych wybić (śr. −0,7%), 5 otwartych CHOP (śr. −1,2%); **RSI2 rynku 9 → pierwsze sygnały 🔥 paniki** (CRI, KGH, BMC, CRQ); WIG −0,5%; TOP 5: KGH, BMC, CRQ, TOA, EUR.
- 2026-11-17: po sesji – cron 17:59 i ręczny skan 18:16 OK; 0 zamkniętych, 8 otwartych wybić (śr. −0,4%), 7 nowych 🌀 CHOP; RSI2 rynku 11 (tuż nad progiem paniki), WIG −1,5%; TOP 5: WAS, TOA, EUR, ACT, KTY. Dziennik nie śledzi nowego wystrzału WAS z 16.11 (stary wpis z limitem 6,51).
- 2026-11-16: po sesji – ręczny skan 18:15 OK; 0 zamkniętych, 8 otwartych wybić (śr. −0,1%), 4 limity 🚀 czekają; RSI2 rynku 48 (z 88); TOP 5 tylko 3 pozycje (EUR, TOA, DAT); WAS nowy wystrzał +14,8%.
- 2026-11-15: badanie hipotezy 1 (USA → panika na GPW): ostrzeżenie słabe (2–3× większa szansa paniki, ale tylko ~5% panik poprzedzonych przez USA), filtr nie działa; ślad „S&P −2% + luka < −1%”; panika na 14 latach słabsza niż sądziliśmy → hipoteza 10. Na żywo: 0 zamkniętych transakcji.
- 2026-11-15: skaner – wyszukiwarka „Moje spółki”, nowa reguła 📉 mocne cofnięcie, kotwica 52 tyg. w wybiciach i RSI2, dwa limity po wystrzale, ostrzeżenie o dołku 52 tyg., ramka sezonowa; dziennik nie dubluje trwających sygnałów.
- 2026-11-14: badanie „psychologia inwestorów” na 14 latach danych dziennych (kotwica 52 tyg., loteria, okrągłe ceny, kalendarz, noc/sesja, przełom roku); hipoteza nr 3 (dni tygodnia) zamknięta.
- 2026-11-13: po sesji – cron 17:20 się nie uruchomił (był tylko skan 16:37 sprzed zamknięcia), ręczny skan 18:16 OK; 0 zamkniętych, 7 otwartych wybić (śr. ~0%); RSI2 rynku 88.
- 2026-11-12: po sesji – skan 17:09 OK, 8 sygnałów w dzienniku (4 wystrzał, 4 wybicie), 0 zamkniętych; RSI2 rynku 95.
- 2026-11-12: utworzono plik; dziennik sygnałów na żywo w `docs/dziennik_sygnalow.csv`.
