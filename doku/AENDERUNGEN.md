# Was sich geändert hat

Die neueste Fassung steht oben. Ältere Einträge bleiben stehen — wer
einen Rechner vor sich hat, der seit einem Jahr läuft, soll nachlesen
können, was seither dazugekommen ist.

---

## 0.6.4 — Gleiche Zeilen einmal, und eine Nachlese für den Ton

*11.12.2026. Anlass: der erste Bericht von 0.6.3 aus Rostock. Das
Tongerät ist eine Behringer UMC202HD; es steckte am Morgen an USB 1-2,
am Abend an 1-10.4 hinter einem Hub. Im Kernel-Journal standen
123 Zeilen „clock source 41 is not valid, cannot use“, vom Dienst
27 Zeilen zum Ton — der Bericht zeigte davon je nur die ersten 2 und
die letzten 3, der Morgen fehlte. Und das Journal reichte nur noch bis
zum 05.12. um 10:03 zurück, obwohl der Rechner an dem Tag schon um
09:24 lief: die Größengrenze des Journals schneidet bereits.*

**Für die Gemeinde ändert sich nichts.** Diagnose und Werkzeuge; am
Tonweg, am Aufseher und an den Diensten ist nichts geändert.

### Im Bericht: gleiche Zeilen einmal

In den beiden Ton-Abschnitten des Systemberichts wird aus gleichen
Zeilen eine — Zeitstempel und Prozesskennung weg, dann je Text
„erste Zeit – letzte Zeit ×N Text“, in der Reihenfolge des ersten
Auftretens. 115 gleiche Zeilen zur Uhr des Geräts sind so eine Zeile
mit ×115; dieselbe Meldung an einer anderen USB-Adresse bleibt eine
eigene. Erst danach gilt „die ersten und die letzten“.

Wird die Ton-Meldung zu lang, wird zuerst der Block „was das System
sieht“ kleiner — ohne `arecord -l`, wenn `/proc/asound/cards` dasteht,
und von `lsusb` nur die Audiogeräte und die Hubs davor —, erst dann
werden es weniger Journalzeilen.

### Auch bei oom nie eine Zeile mit Predigttext

Von den Diensten gingen bis 0.6.3 alle Zeilen mit „oom“, „memory“ oder
„kill“ hinaus. Ist die Mitschrift im Protokoll eingeschaltet, kann ein
solches Wort in einem Abschnitt der Predigt stehen. Jetzt fallen dort
dieselben Zeilen heraus wie beim Ton: Abschnitte, Zuschriften aus dem
Saal, Manuskriptzeilen.

### Eine Nachlese für den Ton, einmal nach dem Update

`werkzeuge/ton_nachlese.sh` liest das **ganze** vorhandene Journal —
nicht nur 24 Stunden —, fasst es wie oben zusammen und schickt es über
`meldung.sh` in Teilen unter 4000 Bytes. Die Datei
`ergebnisse/ton_nachlese_<Datum>_<Uhrzeit>.txt` (600) wird immer zuerst
geschrieben; fehlt die Rückmeldung oder geht nichts hinaus, sagt das
Werkzeug, wo sie liegt.

**Das Update startet sie selbst, einmal.** Nach dem Systembericht läuft
sie höchstens 120 Sekunden; danach liegt
`ergebnisse/ton_nachlese.erledigt`, und bei keinem späteren Update läuft
sie wieder — gleich, wie sie ausging. Ein Fehler der Nachlese ändert
nichts am Ergebnis des Updates und hält ein Herunterfahren danach
höchstens diese 120 Sekunden auf. Im Protokoll steht nur eine Zeile, ob
sie lief.

Von Hand geht es weiterhin, etwa vom USB-Stick — dann gehören
`ton_nachlese.sh` und `tonjournal.sh` in denselben Ordner:

    sudo bash <Stick>/ton_nachlese.sh --zeigen   ansehen, nichts senden
    sudo bash <Stick>/ton_nachlese.sh            speichern und senden

Die Muster dafür — welche Zeilen zum Ton gehören und welche nie
hinausgehen — stehen jetzt in `tonjournal.sh`, und der Systembericht
liest sie von dort: zwei Werkzeuge, eine Liste.

### Reparaturvorrat ohne plasma-x11-session

Seit Plasma 6.8 gibt es das Paket in Arch nicht mehr, und `pacman -Sw`
scheiterte daran als Ganzes — mit ihm auch `dnsmasq`. Es ist aus der
Liste genommen. Der Hinweis bei einem Fehlschlag empfahl bisher
`sudo pacman -Sy` — neue Paketlisten ohne Update sind auf Arch ein
halbes Update. Er empfiehlt jetzt gar keinen pacman-Befehl mehr, auch
nicht `-Syu`: das zieht auf einem Devarenu-Rechner Kernel,
NVIDIA-Treiber und CUDA mit. Stattdessen: „Systempakete nicht
nachgezogen. Kein Systemupdate ohne Absprache mit der Betreuung.“

### oeffentlich_pruefen.sh: nur echte Adressen

Das Muster für private Adressen erkennt nur noch echte IPv4-Adressen —
vier Teile, je 0 bis 255, mit Grenzen davor und danach. Ein Datum wie
10.12.2026 und Versionsnummern gelten nicht mehr als Adresse; die
beiden Ausnahmen dafür sind wieder weg. Das Saalnetz 10.0.0.x ist ein
eigener Schritt danach: es wird in der Fundzeile herausgenommen und
dann noch einmal gesucht, so bleibt eine fremde Adresse daneben ein
Fund. (`pruefstand/oeffentlich_pruefen_test.sh`)

### Offen: das Journal hält zu kurz

Damit Diagnosedaten mindestens vier Wochen halten, bräuchte
`journald` eine größere Grenze (`SystemMaxUse=1G` unter
`/etc/systemd/journald.conf.d/`). Einen Weg, auf dem das Update so eine
Datei einspielt **und sichert**, gibt es bisher nur für die Units unter
`/etc/systemd/system`, mit fester Liste im installierten Kern. Das ist
in dieser Fassung nicht gebaut.

---

## 0.6.3 — Der Bericht nach dem Update sagt, ob der Ton ankommt

*10.12.2026. Anlass: in Rostock kam das Signal am Rechner an, aber der
Pegel am Pult sprang nur alle paar Sekunden auf einen neuen Wert und
blieb dann stehen; es wurde kein Ton verarbeitet.*

**Für die Gemeinde ändert sich nichts; der Bericht nach einem Update
sagt jetzt auch, ob der Ton ankommt.** Nur Diagnose, am Tonweg ist
nichts geändert.

`systembericht.sh` hat einen neuen Abschnitt „== Ton“, nach dem Warten
auf die Startkette:

- **Tonstrom:** sechsmal im Abstand von 5 s `/api/zustand` und
  `/api/pegel`, davon nur das Alter des letzten Tonblocks, die Lage der
  Tonquelle, „live“, Pegel und Spitze. In der Kurzfassung eine Zeile
  „Ton:“ — etwa „Bloecke kommen“, „stockt“ oder „letzter Block vor
  N s, haengt“, dazu, ob der Aufseher die Tonquelle neu geöffnet hat.
- **Gewähltes Gerät** aus `zustand.json`: nur Name und Kanal. Die
  Abtastrate steht dort nicht; der Server wählt sie beim Öffnen
  („Mikrofon offen“ im Journal).
- **Was das System sieht:** `/proc/asound/cards`, offene
  Aufnahmekanäle, `arecord -l`, `lsusb`, USB-Audiogeräte aus `/sys`.
  PipeWire wird nicht gefragt: der Bericht läuft als root ohne
  Benutzersitzung.
- **Journal, 24 Stunden:** vom Dienst die Zeilen zum Ton, ohne jede
  Zeile, die einen Abschnitt zeigt. Vom Kernel, was von USB-Audio kommt
  (snd-usb-audio, nicht die eingebaute Soundkarte; urb, Frequenz, Uhr
  des Geräts), und Fehler des xhci-Controllers.
- **Abriss, Reset und Deskriptorfehler** nur für die USB-Adressen des
  Audiogeräts und der Hubs davor — die, an denen `/sys` es jetzt zeigt,
  und die, die im Journal in einer Tonzeile stehen. Steckt das Gerät
  inzwischen an einem anderen Anschluss, bleiben die Abrisse am alten
  im Bericht; Tastatur und Stick fluten den Abschnitt nicht. Die
  Überschrift nennt die Adressen.
- **Bei vielen Treffern** die ersten und die letzten Zeilen, dazwischen
  „… N Zeilen ausgelassen …“, in der Überschrift die Gesamtzahl.

Kein Passwort, keine WLAN-Daten, kein ntfy-Thema, kein Predigttext.
Wird der Bericht zu lang, sind es bis zu drei Meldungen, die
Kurzfassung bleibt oben in der ersten. Passt der Ton nicht unter
4096 Bytes, werden seine Journalzeilen stufenweise weniger, erst beim
Dienst, dann beim Kernel. Die Tonprobe dauert höchstens
30 s; die Zeitgrenze in `aktualisierung.sh` steigt darum von 160 auf
190 s.

---

## 0.6.2 — Fehlende Sätze, und ein Update, das sagt, was fehlt

*07.12.2026. Anlass: im Gottesdienst kam „Ich hab euch lieb! Ihr seid
toll! Amen“ ohne einen der Sätze an, und das Update von 0.5.5 auf 0.6.1
meldete in Rostock wieder „Nach dem Update fehlen grosse Teile“, ohne
Befund am Pult. Gemessen am 05. und 06.12.2026 mit gemma4 12b
(llama-server b11962), 2400 Übersetzungen in Englisch, Russisch,
Persisch und Ukrainisch.*

**Fehlt in einer Übersetzung ein Satz, wird der Abschnitt einmal neu
übersetzt, ohne Kontext. Ist der vorige Abschnitt derselbe Text wie der
neue, geht er nicht als Kontext mit. Nach dem Update sagt die Meldung, welches Teil fehlt,
und eine gescheiterte Probe des Sprachmodell-Servers lässt die
bisherige Unit stehen.**

### Kein Kontext, wenn er dem Abschnitt gleicht

Ist der Kontext, abgesehen von Groß- und Kleinschreibung, Satzzeichen
und Leerraum, derselbe Text wie der neue Abschnitt, wird ohne Kontext
übersetzt (`Lauf.kontext_waehlen` in `server.py`). Im Journal steht
dann „Kontext gleich dem Abschnitt -- ohne Kontext uebersetzt“.

Gemessen am 05.12.2026, 80 Läufe in vier Sprachen: mit dem Abschnitt
selbst als Kontext fragte das Modell in 17 Läufen nach dem Text, statt
zu übersetzen — auf Russisch sogar auf Deutsch; ohne Kontext in keinem.
Ob das Modell aus anderem Anlass nachfragt, ist damit nicht gemessen.

### Die Wache gegen fehlende Sätze

Neu: `vollstaendigkeit.py`. Gezählt werden Sätze: die Stücke zwischen
`.`, `!`, `?`, `…` und dem persischen Fragezeichen, aber nur, wo
Leerraum oder das Ende folgt und keine Ziffer davorsteht — sonst
trennten „1. Könige“ und „2. Buch“. Hat die Übersetzung weniger Sätze
als der Abschnitt, wird sie einmal neu angefragt, **ohne Kontext**: mit
demselben Kontext kam in der Messung fast immer dasselbe heraus, ohne
Kontext fehlte in 480 Läufen kein Satz.

- **Gemessen:** kein Fehlalarm bei 2265 vollständigen ersten Antworten
  der eigenen Läufe und bei 2716 aus früheren Proben; 134 von 135
  unvollständigen erkannt. Nicht erkannt: eine persische Antwort, die
  stattdessen auf Deutsch kam, mit allen Sätzen.
- **Für welche Sprachen:** Englisch, Russisch, Ukrainisch, Spanisch,
  Portugiesisch, Persisch (`config.VOLLSTAENDIGKEIT_SPRACHEN`), nur aus
  dem Deutschen. Twi nicht.
- **Rückstand:** dieselbe Frist wie die Stellenprüfung
  (`config.STELLEN_NEU_BIS_S`); ist der Abschnitt älter, wird nur
  mitgeschrieben.
- **Abschalten:** `config.VOLLSTAENDIGKEIT_WACHE = False`.
- **Zusammen mit den anderen Wachen:** weiter höchstens ein zweiter
  Aufruf je Abschnitt und Sprache. Die Zusatztext-Wache hat Vorrang —
  eine Fassung mit erfundenem Text gewinnt nie, auch nicht, weil sie
  vollständiger ist. Jede zweite Übersetzung, gleich aus welcher Wache,
  wird nachgezählt, bevor sie die erste ersetzt; hat sie weniger Sätze
  und die erste nicht, bleibt die erste. Ist der zweite Aufruf
  verbraucht, wird nur mitgeschrieben. Die Entscheidungstabelle, Fall
  für Fall, steht im Kopf von `vollstaendigkeit.py`.
- **Im Journal** nur Zahlen (Sätze vorher und nachher, Dauer, Ausgang),
  kein Wort des Satzes, keine Warnstufe.

Die Stellenprüfung kennt dazu einen neuen Ausgang
`blieb_unvollstaendig`: die zweite Übersetzung hatte die Stelle, aber
weniger Sätze als die erste.

**Auch die Zusatztext-Wache fragt ohne Kontext nach**, mit ihrem
Hinweis wie bisher. Gemessen am 07.12.2026: Ging der Abschnitt selbst
als Kontext an das Modell, kam auf Russisch in 6 von 20 Läufen eine
lange deutsche Rückfrage statt einer Übersetzung. Die Wache fragte mit
demselben Kontext noch einmal, und in 2 Läufen ging die zweite Rückfrage
hinaus. Ohne Kontext im zweiten Versuch, 100 Läufe in vier Sprachen:
17 Rückfragen, alle neu übersetzt, keine ging hinaus. Die Probe aus
0.6.0 (26 Abschnitte, sechs Sprachen, drei Durchgänge) ergibt dieselben
Zahlen wie damals: 3-mal der Vers dazugeschrieben, 3-mal bestand der
zweite Versuch, nichts über der Grenze. Ein Kontext, der dem Abschnitt
fast gleicht (ein Wort oder ein Satzzeichen anders, ein Wort mehr;
1920 Übersetzungen), ergab keine Rückfrage und keinen fehlenden Satz.

### Das Testprotokoll

Je Abschnitt steht jetzt auch der `kontext`, der mitging (ungekürzt wie
der Satz selbst), und je Zielsprache `vollstaendig` (nur Zahlen) und
`wachen` — welche Wache eingegriffen hat, je mit Ausgang. Keine neue
Art von Daten: der Kontext ist der vorige erkannte Satz. Einwilligung
und Löschfrist wie bisher.

### Die Unit von llama-server

`devarenu-llama.service` steht jetzt in allen drei Listen
`UNITS_GESICHERT` (`stick_update.sh`, `aktualisierung.sh`,
`aktualisieren.sh`) und wird beim Zurückrollen zurückgeholt. Besteht
eine neue Unit die Probe nicht und gab es vorher eine, setzt
`llama_einrichten.py` die bisherige wieder ein und startet, was vorher
lief — statt sie zu löschen; seit dem Umstieg ist Ollama aus, und dann
übersetzte nichts mehr. Gab es vorher keine, bleibt es beim Verhalten
von 0.5.3: entfernen, Ollama bleibt.

Beim Einspielen von 0.6.2 läuft noch der Kern der alten Fassung: die
Listen in `stick_update.sh` und `aktualisieren.sh` wirken erst ab dem
Update **nach** 0.6.2, die in `aktualisierung.sh` nur, wenn der
Aufrufer keine Sicherung mitbrachte. Das Wiedereinsetzen wirkt schon
beim Sprung auf 0.6.2: `llama_einrichten.py` nimmt die Unit aus der
Sicherung, und wo sie dort fehlt, seine eigene Abschrift von vor dem
Umschreiben.

### Der Systembericht

- **Er wartet zuerst auf die Startkette**, höchstens 60 Sekunden, bis
  kein Schritt von `startkette.py --stand` mehr läuft oder wartet. Nach
  dem Sprung von 0.5.x stand Whisper sonst mitten im Laden im Bericht.
  In der Kurzfassung neu: „Gewartet: N s auf die Startkette“; wird sie
  nicht fertig, steht das unter „Auffaellig“.
- **Gezählt werden nur echte oom-Ereignisse** (oom-kill, „OOM killer“,
  „Out of memory“, „Killed process“), nicht mehr jedes normale Beenden
  mit TERM und jede Zeile „memory peak“ — in Rostock waren es 2072. Die
  Auflistung darunter bleibt breiter.
- `timeout -k 5` beim Senden: wer SIGTERM überhört, wird nach fünf
  Sekunden beendet.
- Die Zeitgrenze in `aktualisierung.sh` steigt von 90 auf 160 Sekunden.
  Weiter eine Zeile auf dem Bildschirm, ohne Einfluss auf das Ergebnis
  des Updates.

### „Nach dem Update fehlen grosse Teile“

`teile.py --aus-dem-netz` zählt nur noch, was dieser Rechner für seine
eingeschalteten Sprachen braucht — dieselbe Auswahl wie der Befund
`stimme_fehlt` am Pult. Stimmen anderer Sprachen werden geholt, wenn es
geht, ihr Fehlen zählt nicht. Die letzte Zeile `FEHLT|…` nennt die
Teile, und die Meldung heißt jetzt „Nach dem Update fehlen grosse
Teile: <Teil>“. Welcher Grund es in Rostock war, lässt sich aus dem
Code allein nicht sagen; beim nächsten Mal steht er in der Meldung.

### meldung.sh --zeigen

zeigte bis 0.6.1 den Teil des ntfy-Themas nach `/devarenu-` — gerade
den geheimen. Jetzt nur „Meldekanal gesetzt (<Server>)“.

### Prüfstände

Neu: `vollstaendigkeit_test.py` (mit `vollstaendigkeit_proben.json`,
nur selbst ausgedachte Sätze und Stellenangaben), `kontext_test.py`,
`meldung_zeigen_test.sh`.
Erweitert: `zusatztext_test.py` (Kontext fast gleich dem Abschnitt,
Rückfrage), `pruefprotokoll_test.py`, `llama_einrichten_test.py` (Probe
scheitert mit alter Unit), `online_test.sh` (zehn Units, Zurückrollen
mit llama-Unit), `systembericht_test.sh` (Warten auf die Startkette,
oom-Zählung, schlechtester Fall), `teile_netz_test.py` (eingeschaltete
Sprachen, Zeile `FEHLT|`).

---

## 0.6.1 — Ordnung im Projektordner, und der Gesundheitscheck sieht mehr

*16.11.2026. Aufräumen vor dem Testmonat, in kleinen Schritten, jeder
für sich gegen alle Prüfstände gelaufen.*

**Am Gemeinderechner ziehen Vorlagen, Daten und Hörerseite in Ordner
um, der Gesundheitscheck prüft jetzt auch Hörerseite, Namensindex und
Zählung, und nach jedem Update geht einmal ein Systembericht hinaus;
sonst ändert sich am Verhalten nichts.**

### Was umzieht

- **`system/`**: die elf Unit-Vorlagen (`devarenu*.vorlage`,
  `stick.udev.vorlage`), im Text um kein Zeichen geändert. Gelesen
  werden sie dort von `aktualisierung.sh`, `dienst.sh`,
  `llama_einrichten.py` und dem Systemcheck.
- **`daten/`**: das aktive Glossar `glossar_v1.2.csv`,
  `namen_block_b.csv` und `zaehlung.json`; dazu die älteren
  Glossarfassungen (v0.4, v0.8 bis v1.1) und `testsaetze_v0.4.csv`.
  `start.sh` und `einrichten.sh` nennen das Glossar jetzt mit Ordner.
- **`web/client.html`**: die Hörerseite, neben Pult, Anmeldung und
  QR-Seite. Unter `/` kommt sie wie bisher.
- **`doku/`**: `AENDERUNGEN.md`, `AUFSTELLEN.md`,
  `ERSTINSTALLATION.md`, `FAHRPLAN-1.0.md`, `VM-TESTUMGEBUNG.md`,
  `VERSIONEN.md`.
- **`werkzeuge/`**: `stick_bauen.sh`, `release_zip.sh`,
  `vm_pruefstand.sh` — sie laufen nur am Arbeitsrechner. Aufruf jetzt
  `bash werkzeuge/stick_bauen.sh …`.
- **Entfernt**: `glossar_v0.5.csv`, `glossar_v0.6.csv`,
  `glossar_v0.7.csv`. Niemand las sie.

**Was oben bleibt:** alles, was eine Unit, das Schreibtischsymbol, der
pre-push-Haken oder der Updater einer älteren Fassung mit festem Pfad
nennt — `server.py`, `aktualisierung.sh`, `wartungsfenster.sh`,
`stick_update.sh`, `gesundheit.sh`, `start.sh`, `logo.png`, `VERSION`
und die übrigen in `pruefstand/wurzelpfade_test.sh`. `requirements.txt`,
`pakete.sperre` und `teile.json` sind byte-gleich mit 0.6.0.

### Der Gesundheitscheck

Fehlten bisher `client.html`, `namen_block_b.csv` oder
`zaehlung.json`, lief der Server weiter: `/api/zustand` und `/pult`
antworteten, nur die Handys bekamen eine Fehlerseite, oder Bibelnamen
und Bibelstellen kamen schlechter an. Das Update galt als gesund.
`gesundheit.sh` prüft jetzt nach einem Update zusätzlich:

- **`/` liefert die Hörerseite.** 200 allein reicht nicht — während des
  Starts antwortet dort die Startanzeige, ebenfalls mit 200. Gezählt
  wird nur eine Seite mit der Sprachwahl (`id="sprachwahl"`), die allein
  in `client.html` steht. Wiederholt wird bis zu 30 Sekunden.
- **Der laufende Server hat Namensindex und Zählung geladen.** Gefragt
  wird nicht, ob die Dateien daliegen, sondern was der Server geladen
  hat. Dafür steht in `/api/zustand` das neue Feld
  `"geladene_daten": {"namensindex": <Anzahl>, "zaehlung": true|false}`
  — nur Anzahl und ja/nein, kein Inhalt.

Fehlt etwas davon, ist das Update nicht gesund und geht zurück. Ein
fehlendes Glossar war schon vorher abgedeckt: ohne die Datei startet
der Server nicht.

### Das Update von 0.6.0

schreibt keine Unit neu („Units unveraendert“), baut kein venv und
startet keinen Selbsttest. Von 0.5.5 aus werden beide Units wie beim
Sprung auf 0.6.0 neu geschrieben: `devarenu.service` über
`aktualisierung.sh`, `devarenu-llama.service` über
`llama_einrichten.py`, mit Neustart und Probe.

### Der Systembericht nach dem Update

Am Ende jedes Updates, nach Neustart und Gesundheitscheck, schickt
`systembericht.sh` einmal per `meldung.sh` einen Systembericht: bereit,
Startdauer, Speicher und Swap, oom-Zeilen aus dem Journal, die
einschlägigen Zeilen der Units. Er läuft im neuen `aktualisierung.sh`
und wirkt deshalb schon beim Sprung auf 0.6.1, auch wenn der alte
Fensterlauf gleich danach herunterfährt. Geschickt wird nur, wenn
`meldung.json` eingerichtet ist. Das Kernel-Journal wird über
`_TRANSPORT=kernel` gelesen, 14 Tage zurück. Höchstens 90 Sekunden,
auf dem Bildschirm eine Zeile, ohne Einfluss auf das Ergebnis des
Updates. Die Kurzfassung steht oben; ist der Bericht zu lang, werden es
zwei Meldungen.

### Prüfstände

Neu: `wurzelpfade_test.sh` (die festen Pfade liegen oben; Vorlagen,
`requirements.txt`, `pakete.sperre` und `teile.json` wortgleich mit
v0.6.0), `vorlagen_leser_test.py` (jeder Leser findet jede Vorlage dort,
wo er sucht — `aktualisierung.sh` und der Systemcheck überspringen eine
fehlende sonst still), `gesundheit_hoererseite_test.sh` und
`gesundheit_echt_test.py` (dasselbe gegen einen echten Server),
`systembericht_test.sh`.
Erweitert: `einspielweg_test.sh` (auch von v0.6.0 aus),
`webseiten_test.py` (`/` ist die Hörerseite), `gesundheit_pult_test.sh`
und die curl-Attrappe (kennen `/` und `geladene_daten`).

---

## 0.6.0 — Arbeitsspeicher, ein sauberes Ende, eine Startkette, die sich beweist

*14.11.2026. Anlass: die Berichte aus Rostock vom 12. und 13.11.2026 —
ein oom-kill, ein Dienst, der beim Herunterfahren 90 Sekunden nicht
reagiert, zwei falsche Meldungen beim Update, und zweimal (31.10.,
06.11.) ein Start, der still auf dem Prozessor landete.*

Zur Nummer: nach 0.5.2 sollte keine 0.6 mehr kommen, sondern der
Testmonat und dann 1.0. Das ist aufgehoben (FAHRPLAN-1.0.md). B8, der
Monat mit genau der Fassung, die 1.0 werden soll, gilt unverändert.

### Der Arbeitsspeicher

**Rostock, 12.11.2026, 22:07:44:** `devarenu.service` „Failed with
result 'oom-kill'“, eine Viertelstunde nach einem Neustart, an einem
Abend, an dem ein Helfer mit mehreren Handys getestet hat. Auf dem
Rechner läuft nur Devarenu. Wie viel Arbeitsspeicher er hat, wusste
niemand.

**Gemessen** auf dem Entwicklungsrechner, mit dem Aufruf der Unit
(llama-server b11962, gemma4 12b, `-ngl 999 -c 16384 -np 4`), Whisper
large-v3-turbo auf der Karte, vier Zielsprachen mit Stimme, Dateiton
ohne Pause; nacheinander 0, 1, 3 und 6 Hörer mit Text und Ton, ab
Minute 10 Sprachwechsel und Neuverbindungen, ab Minute 15 Aufnahme und
Testprotokoll. Arbeitsspeicher (RSS) in GB:

| | geladen | 1 min | 2 min | 10 min | 20 min | 45 min |
|---|---|---|---|---|---|---|
| llama-server bis 0.5.5 | 1,3 | 6,2 | 10,0 | 9,9 | 9,9 | — |
| llama-server, `--cache-ram 0` | 1,3 | 2,0 | 2,0 | 2,0 | 2,1 | 2,0 |
| devarenu | 1,3 | 1,8 | 1,8 | 2,2 | 2,4 | 2,5 |

(Bis 0.5.5 gemessen 20 Minuten, mit `--cache-ram 0` 45 Minuten;
devarenu in beiden Läufen gleich. Höchstwert llama-server bis 0.5.5:
10,3 GB.)

**llama-server war es.** Er legt die Zwischenstände beantworteter
Anfragen im Arbeitsspeicher ab, um spätere mit gleichem Anfang schneller
zu beginnen — in der Vorgabe bis 8192 MiB (`--cache-ram`). Davon waren
9,0 GB anonymer Speicher; im Journal 681-mal „making room for prompt
cache entry“. Für Devarenu bringt das nichts: jede Anfrage hat einen
anderen Abschnitt. Mit `--cache-ram 0` braucht ein Abschnitt Ende zu
Ende gleich lang (Median 2,10 s gegen 2,12 s, je 235 Abschnitte). Der
Schalter steht jetzt in `devarenu-llama.service.vorlage`.

**Die Gewichte hält llama-server nicht zusätzlich im Arbeitsspeicher.**
`--mmap`, `--no-mmap` und `--mlock` heißen in b11962 `--load-mode`. Mit
jedem Modus (auto, mmap, none, mlock, mmap+mlock) bleiben nach dem
Laden 1,3 GB; mit mmap steigt die Spitze beim Laden kurz auf 7,5 GB
Dateipuffer, der wieder freigegeben werden kann. Daran ist nichts zu
ändern.

**devarenu hat kein Leck.** Es wächst in den ersten zehn Minuten von
1,3 auf 2,2 GB und danach kaum noch (30 MB in den letzten 25 Minuten).
Hörer, Sprachwechsel und Neuverbindungen machen keinen sichtbaren
Unterschied, Aufnahme und Testprotokoll rund 0,1 GB. Weniger
Speicherbereiche für malloc (`MALLOC_ARENA_MAX=2`) sparten 0,06 GB —
nicht der Rede wert, nicht eingebaut.

**Offen, nur in Rostock zu klären:** warum es `devarenu.service` traf
und nicht llama-server, der fast viermal so viel hielt. Entweder hat
`systemd-oomd` nach Druck entschieden und nicht der Kern nach Größe,
oder llama-server lag zu dem Zeitpunkt unter devarenu. Das Journal vom
12.11. sagt es (Befehle im Bericht zu 0.6.0).

**Grenzen in beiden Units**, damit ein wachsender Dienst erst gebremst
und dann allein neu gestartet wird, statt dass der Kern wählt:

| | gemessen | `MemoryHigh` | `MemoryMax` |
|---|---|---|---|
| llama-server, auf der Karte | 0,5 GB in der Kontrollgruppe, 2,2 GB RSS | | |
| llama-server, auf der CPU | 7,5 GB | 9G | 10G |
| devarenu | 2,5 GB, auf der CPU 2,8 GB | 5G | 7G |

Die Grenze von llama-server richtet sich nach dem CPU-Fall: nach dem
dritten gescheiterten Start läuft er so weiter (Startkette, unten). Mit
4G/6G gemessen wurde er dabei auf 0,3 Token/s ausgebremst und lagerte
3,4 GB aus; ohne Swap wäre er bei 6G getötet und neu gestartet worden,
immer wieder. 10G fängt trotzdem den Zwischenspeicher von bis 0.5.5
(10,3 GB). Kein `OOMScoreAdjust`: auf dem Rechner läuft nichts, das man
stattdessen opfern wollte.

**Die Speicherwacht** (`speicherwacht.py`) schreibt alle 30 Sekunden
mit, wie der Grafikwacht: gesamt, verfügbar, Swap, die fünf größten
Prozesse — nur Name und Größe, nach Namen zusammengezählt, keine
Befehlszeilen. Eine Zeile je Tag mit dem knappsten Augenblick in
`ergebnisse/speicher.csv`, der Stand von eben in
`update/speicher-zuletzt.json`. Im Fehlerbericht neuer Abschnitt
*Arbeitsspeicher* (sieben Tage wie die Grafikkarte), unter *Rechner*
steht, wie viel er hat, am Pult unter *Einrichtung → Fehlersuche* der
Tag.

**Nach einem oom-kill** steht es jetzt im Bericht. `devarenu.service`
ruft nach jedem Ende `dienst_ende.py` (`ExecStopPost`), das aufschreibt,
was systemd mitgibt (`SERVICE_RESULT`: success, signal, timeout,
oom-kill …). Der nächste Start legt bei oom-kill einen Bericht mit
Anlass **„speicher“** ab, oben der Speicherstand von höchstens 30
Sekunden davor. Hilfsweise: ist der Zähler `oom_kill` in `/proc/vmstat`
seit dem letzten Stand gestiegen, auch. Echt nachgestellt mit einer
Wegwerf-Unit (`MemoryMax=300M`): systemd schrieb „oom-kill (killed,
KILL)“, `dienst_ende.py` kam an. Nach jedem anderen unsauberen Ende
steht im Bericht „neustart“ jetzt auch, wie es ausging.

**`pruefen.sh` und Systemcheck** zeigen Arbeitsspeicher und Swap. Hat
der Rechner weniger als rund 8000 MB (llama-server 2300, devarenu 3000,
Desktop mit Pult 2000, Kern 700 — die beiden letzten geschätzt), ist
das ein Hinweis `speicher_knapp`. Die Zahl steht an einer Stelle,
`speicherwacht.BEDARF_MB`.

### Der Dienst beendet sich sauber

**Rostock, 12.11.2026, 19:15:55:** „State 'stop-sigterm' timed out.
Killing.“ — und darum beim nächsten Start fast immer „nicht sauber
beendet“. **Nachgestellt:** ein Handy, das einen Ton angefordert hat
und nicht mehr liest (Bildschirm aus, aus dem WLAN gegangen). Über
`lo` verschwindet die ganze Antwort im ersten Sendefenster, und es
passiert nichts; mit der Segmentgröße einer echten Strecke reagierte
der Server mit 12 solchen Verbindungen über 100 Sekunden nicht, die
Marke `dienst-laeuft` blieb liegen. Ohne sie: 0,3 s. uvicorn wartete
beim Herunterfahren ohne Frist auf jede angefangene Antwort und rief
erst danach den Abschluss der Anwendung.

Jetzt wartet uvicorn höchstens 3 Sekunden. Der Abschluss schließt, was
offen ist: Marke weg, **Aufnahme und Testprotokoll zu** (bis 0.5.5
wurde die Aufnahme beim Herunterfahren gar nicht geschlossen),
Tonstrom zu. Bleibt der Dienst trotzdem hängen, beendet ihn ein
Notausgang nach 12 Sekunden — vorher schließt er dasselbe ab und sagt
es als Warnung. `TimeoutStopSec=30` liegt darüber. Die Tracebacks, die
uvicorn für jede abgebrochene Antwort schrieb, fallen weg.

### Was beim Update und am Pult falsch gemeldet wurde

**„Nach dem Update fehlen große Teile (Stimmen oder Modell)“** stand
nach 0.5.3→0.5.4 und 0.5.4→0.5.5 da, obwohl alles da war. `teile.json`
führt die sechs Dateien des Modells in Ollamas Ablage. Seit llama-server
übersetzt, braucht sie niemand mehr — und in Rostock darf der
Dienstbenutzer die Ablage nicht lesen. Also galt sie als fehlend,
`teile.py --aus-dem-netz` gab 1 zurück. Jetzt zählt nur, was dieser
Rechner wirklich braucht (`teile.wirklich_fehlend`, aus der Vorarbeit
übernommen).

**„Kein Internet … eine andere Verbindung gibt es nicht“** beim Knopf
*Jetzt aus dem Netz aktualisieren*, während `meldung.sh` und
`aktualisieren.sh` durchgingen. `wartungsfenster.sh` hielt das Netz
nur für da, wenn NetworkManager wörtlich „connected“ sagt — und das
sagt er nur nach bestandener eigener Internetprobe (auf CachyOS gegen
ping.archlinux.org). Drei Wege dahin: die Probe ist direkt nach dem
Verbinden noch nicht bestanden; ein Filter lässt die Probeadresse
nicht durch; das Verbinden des Wartungs-WLANs räumt eine von Hand
hergestellte Verbindung ab. Welcher es in Rostock war, steht im Journal
von `devarenu-onlineupdate.service`. Jetzt fragt der Knopf den
Update-Server selbst: antwortet er über die bestehende Verbindung,
wird sie benutzt und das WLAN nicht angefasst; erst sonst das
Wartungs-WLAN, bis zu 20 Sekunden lang nachgefragt. Die Sätze sagen,
was nicht ging.

**Host und X-Forwarded-Host** werden geprüft, bevor sie in QR-Seite
und Code landen (vorgemerkt bei 0.5.5): nur ein Rechnername oder eine
Adresse, wahlweise mit Port 1–65535 (`gastgeber_ist_adresse`). Alles
andere — Schrägstrich, Klammeraffe, Leerzeichen, Listen — ergibt keine
Adresse.

### Kein Bibeltext, den niemand gelesen hat

**Probe vom 13.11.2026:** zu „Römer 8, ab Vers 28.“ schrieb das Modell
im ersten Versuch, ohne jeden Hinweis, 16-mal den Vers dazu (spanisch
261 bis 479 Zeichen, portugiesisch 145). Jetzt wird **jede**
Übersetzung gegen ihren Abschnitt gemessen (`zusatztext.py`): länger
als 2,0 × Abschnitt + 40 Zeichen, oder ein Zitat in Anführungszeichen,
das der Abschnitt nicht hat → einmal neu, mit Hinweis. Besteht auch die
zweite nicht, geht die kürzere hinaus, als Warnung im Journal — nur mit
Zahlen. Das gilt auch für eine zweite Übersetzung wegen einer Fehlform
oder einer Bibelstelle: ein Hinweis darf keinen Text hervorbringen, den
die erste nicht hatte. Höchstens ein zweiter Aufruf je Abschnitt.

**Die Grenze ist gemessen**, an 2152 Übersetzungen in sechs Sprachen:
die gewöhnlichen sind höchstens 1,8-mal so lang wie ihr Abschnitt (99
von 100 höchstens 1,5), die erfundenen 7,2- bis 24-mal. Jede Grenze von
1,3/20 bis 2,5/40 trifft genau die 16 und keine andere; 2,0/40 liegt in
der Mitte der Lücke — 44 Zeichen über der längsten gewöhnlichen, 65
unter der kürzesten erfundenen. Anführungszeichen, die der Abschnitt
nicht hatte, kamen in keiner gewöhnlichen vor (und auch in keiner der
erfundenen). **Probe mit dem echten Modell** (26 Abschnitte × 6
Sprachen × 3 Durchgänge): dreimal schrieb das Modell den Vers wieder
dazu (132, 443, 132 Zeichen), dreimal bestand der zweite Versuch (33
Zeichen, Stelle richtig), Kosten 0,24 bis 0,26 s. Über der Grenze ging
nichts hinaus. Was die Wache nicht findet: einen erfundenen Zusatz,
der kurz ist. Abschalten: `ZUSATZTEXT_WACHE = False`.

### Die Startkette

Zweimal liefen nach dem Einschalten llama-server und Whisper still auf
dem Prozessor, weil CUDA noch nicht bereit war. 0.5.4 wartet seitdem
vor dem Start — ein Zeitpolster, kein Beweis. Und belegt war: ein
gescheiterter CUDA-Start klebt am Prozess. Jetzt beweist sich jeder
Schritt selbst (`startkette.py`):

1. **Grafikkarte:** CUDA meldet ein Gerät (`cuda_abwarten.py`, wie
   bisher; schreibt jetzt auf, was es fand).
2. **Sprachmodell:** llama-server lauscht, hält laut nvidia-smi
   Grafikspeicher (mindestens 2 GB, unter seiner PID) und übersetzt
   einen Probesatz in höchstens 6 Sekunden mit mindestens 20 Token/s.
   Gemessen: auf der Karte 0,35 s bei 85 Token/s, auf der CPU 5,3 s
   bei 6,8 Token/s — die Zeit allein trennt das nicht sicher, die Rate
   schon.
3. **Spracherkennung:** Whisper geladen und eine Probe auf der Karte
   gerechnet.
4. **Bereit:** erst dann antwortet das Pult.

**Der Weg:** Der Server läuft ohne root und kann keine Unit neu starten.
Er muss es auch nicht. Schritt 2 ist `ExecStartPost` von
`devarenu-llama.service`: besteht llama-server nicht, endet die Prüfung
mit 1, systemd wertet den Start als gescheitert, beendet llama-server
und startet ihn nach 5 Sekunden neu (`Restart=on-failure`) — ein neuer
Prozess, ein neuer Versuch an CUDA. Schritt 3 ist der Server selbst:
kommt Whisper nicht auf die Karte, beendet er sich mit Rückgabe 3, und
`Restart=always` startet einen neuen. Die Wiederholung im selben
Prozess (0.5.4) konnte den Rostocker Fall nie beheben; im Dienst gibt
es sie nicht mehr.

**Keine Endlosschleife.** Je Schritt zählt eine Datei die gescheiterten
Starts (`update/startkette/*.zaehler`). Beim dritten bleibt es beim
Verhalten bis 0.5.5: läuft auf der CPU, roter Hinweis am Pult,
Systemcheck-Befund FEHLT (`startkette_llama`, `startkette_whisper`,
`startkette_karte`), Fehlerbericht mit Anlass „startkette“, Schritt und
Grund, Warnung im Journal. Ein Erfolg und das endgültige Scheitern
setzen den Zähler zurück; ein Neustart von Hand bekommt wieder alle
Versuche.

**Rechner ohne NVIDIA und der Testmodus** starten wie bisher, ohne
Warten und ohne Neustarts (die Schritte heißen dort „entfällt“). Für
den Server gilt die Kette nur im Dienst (`DEVARENU_STARTKETTE=1` in der
Unit): von Hand oder im Prüfstand gestartet beendet er sich nie von
selbst.

**Während des Starts** lauscht der Server sofort, auf denselben Sockets,
und zeigt eine Startanzeige („Devarenu startet“, deutsch oder englisch
nach dem Browser) mit dem Stand jedes Schritts. `/api/zustand` antwortet
bis dahin 503 mit `{"startet": true, "kette": […]}`, danach mit dem Feld
`kette` (Schritt, Zustand, Grund, Dauer, Versuch). Das Pult zeigt den
Stand unter *Einrichtung → Fehlersuche → Start des Dienstes*, einen
gescheiterten Schritt in der Störungsansicht. Bis 0.5.5 stand während
des Ladens „Verbindung fehlgeschlagen“ da.

**Wer auf den Server wartet, zählt nur 200.** Der Gesundheitscheck nach
einem Update (`gesundheit.sh`), `stick_update.sh`, `dienst.sh` und
`pruefen.sh` fragten mit `curl -s` und nahmen jede Antwort — auch die
der Startanzeige, die schon die neue Fassung meldet. Ein Update wäre
für gesund erklärt worden, bevor der Server geladen hatte. Jetzt gilt
nur 200. Solange die Startanzeige antwortet oder systemd den Dienst
gerade startet (`activating` — während des Wartens auf CUDA lauscht
noch niemand), wartet der Check bis zu 720 statt 120 Sekunden, und der
Dienst gilt nicht als abgebrochen. Durchgerechnet: der schlimmste Fall
der Kette für devarenu (drei Starts, je bis 150 s Warten auf CUDA, je
10 s Pause) sind rund 500 s, der Server wartet höchstens 600 s auf die
Prüfung von llama-server. **Meldet sich die Karte gar nicht**
(`startkette_karte`), rollt das Update deswegen nicht zurück: die alte
Fassung säße auf demselben Prozessor. Kommt die Karte, und llama-server
oder Whisper landen trotzdem auf der CPU, bleibt es ein neuer Fehler.
`pruefen.sh` sagt während des Starts, wo die Kette steht.

**Im guten Fall dauert der Start nicht länger.** `devarenu.service`
steht nicht mehr `After=devarenu-llama.service` — beide laden
nebeneinander wie bisher, der Server wartet nur auf das Ergebnis der
Prüfung. Auf dem Entwicklungsrechner, echt, mit Benutzer-Units nach den
Vorlagen: Pult erreichbar nach 5,6 s (Karte 0,3 s, Sprachmodell 2,4 s,
Spracherkennung 1,6 s, bereit 4,5 s). Mit `CUDA_VISIBLE_DEVICES=` für
llama-server: zwei Neustarts, nach 43 s Pult mit rotem Hinweis. Für
Whisper: zwei Neustarts, nach 49 s. Jede Stufe schreibt ihre Dauer ins
Journal.

**Eine Quelle der Wahrheit.** Die Probe beim Update
(`llama_einrichten.probe`) ruft dieselbe Prüfung wie der Start
(`startkette.llama_pruefen`); den eigenen Probesatz gibt es nicht mehr.
Ob `--list-devices` eine Karte nennt, entscheidet überall
`cuda_abwarten.geraete_in`. **Behoben:** `programm_pruefen` suchte das
Wort „CUDA“ irgendwo in der Ausgabe — und fand es auch in „failed to
initialize CUDA“. Der Fehlschlag zählte als Erfolg.

`TimeoutStartSec` von llama-server steigt auf 420 s (Warten auf CUDA
bis 150 s, Laden bis 150 s, Probesatz bis 60 s, eine Minute Luft);
`llama_einrichten.py` wartet beim Neustart entsprechend und nennt den
Grund der Startprüfung. Die Prüfung zählt ihren Versuch gleich zu
Beginn: bricht systemd einen Start ab, ehe sie fertig ist, zählt er
trotzdem — sonst startete `Restart=on-failure` ohne Ende neu.

**Der Server wartet nur auf eine Prüfung, die wirklich läuft:** die
installierte Unit ruft sie auf, und systemd startet llama-server gerade.
Gefunden beim Durchrechnen des Updates von 0.5.5: `aktualisierung.sh`
startet devarenu neu und prüft die Gesundheit, **bevor**
`llama_einrichten.py` die Unit von llama-server neu schreibt. Bis dahin
läuft llama-server mit der Unit von 0.5.5, ohne Prüfung. Der Server
hätte bis zur Frist auf ein Ergebnis gewartet, das nie kommt, den
Schritt „gescheitert“ genannt, und der neue Befund hätte das gute
Update zurückgerollt. Jetzt heißt der Schritt dann „entfällt“, mit
Grund; nach dem Neustart von llama-server durch `llama_einrichten.py`
steht dort sein Ergebnis.

**Ein Handy, das während des Starts den QR-Code scannt**, bekommt auf
`/` die Startanzeige und danach von selbst die Hörerseite. Ob der
Server da ist, fragt sie an `/api/sprachen` — dem Weg der Hörerseite,
auch mit Pult-Passwort offen. Gefunden vor dem Commit: zuerst fragte sie
`/api/zustand`, und das beantwortet der Server einem Handy bei gesetztem
Pult-Passwort mit 401; die Seite hätte nie gewechselt
(`startanzeige_test.mjs`). Eine schon offene Hörerseite verbindet ihren
Strom von selbst neu, in wachsendem Abstand bis 15 Sekunden.

### Aus der Vorarbeit übernommen (Stash vom 01.11.)

Übernommen, angepasst: `teile.wirklich_fehlend` und
`teile.llama_eingerichtet`; im Fehlerbericht der Abschnitt *Anlass*,
`bauen(anlass_zeilen, mit_pruefen)` statt des Austauschs von
`_pruefen_zusammen` (zwei gleichzeitige Abrufe sahen den Tausch des
anderen), das Journal bis vor den letzten Sabbat (mindestens acht Tage,
bisher zwei) und `devarenu-llama` unter den Diensten im Journal; die
Texte der Befunde *Whisper auf der CPU* und *llama-server nicht auf der
Karte*, jetzt aus der Startkette gespeist. **Nicht übernommen:** Pause
im Fenster, Update-Sperre, atomares Schreiben der Units und der übrige
Rückstand.

### Das Update von 0.5.5

schreibt beide Units neu: `devarenu.service` über `aktualisierung.sh`
(Stoppfrist, `ExecStopPost`, Speichergrenzen, Startkette, ohne `After=`
auf llama-server), `devarenu-llama.service` über `llama_einrichten.py`
(`--cache-ram 0`, `ExecStartPost`, Speichergrenzen, ohne `Before=`) —
mit Neustart und Probe wie bei jedem Umbau der Unit. Der Systemcheck
vergleicht jetzt auch `ExecStartPost` und `ExecStopPost`.

### Prüfstände

Neu: `speicherwacht_test.py`, `abschalten_test.py`,
`zusatztext_test.py`, `startkette_test.py` (jeder Schritt scheitert
einmal, mehrmals, dauerhaft; ohne NVIDIA; Testmodus; Zähler
zurückgesetzt; ein echter Server mit `DEVARENU_STARTKETTE=1`, der sich
zweimal beendet und beim dritten Mal läuft), `kette_pult_test.mjs`
(Pult während des Starts und danach, deutsch und englisch),
`startanzeige_test.mjs` (das Handy wechselt von selbst, auch mit
Pult-Passwort). Erweitert:
`teile_netz_test.py`, `online_test.sh`, `qrseite_test.py`,
`llama_einrichten_test.py` (0.5.5 → 0.6.0), `gesundheit_pult_test.sh`
(Startanzeige ist nicht der Server), `einspielweg_test.sh` (auch von
v0.5.4 und v0.5.5 aus). `llama_systemd_test.py` legt in
seiner Kopie die Marke TESTMODUS: seine Units laufen unter dem
Benutzer-systemd und sähen dort die echte Karte.

---

## 0.5.5 — Die Durchsicht sieht das Saalnetz wieder

*13.11.2026. Anlass: wieder Verbindungsprobleme im Saal, und die
Durchsicht sagte dazu nichts.*

**`pruefen.sh` hat den Abschnitt „Saalnetz“ seit 0.2.12 auf keinem
Rechner ausgeführt.** Er hing an `config.NETZ_ROUTER`, und das gibt es
seit 0.2.12 nicht mehr — ob ein Rechner Router ist, steht seither in
`netz.json`. Die Abfrage hatte eine Vorgabe (`getattr(config,
'NETZ_ROUTER', False)`), also gab es weder einen Fehler noch eine
Zeile: ob dnsmasq läuft, ob der DNS die Prüfnamen auf uns zeigt und
alles andere unauflösbar lässt, ob die Prüfadressen byte-genau
antworten und ob ein zweiter DHCP-Server Adressen verteilt, blieb
ungeprüft, und die Zusammenzählung am Ende war trotzdem grün. Die
Firewall-Prüfung ein paar Zeilen darüber fragte schon `netzzustand.py`;
jetzt fragen beide dieselbe Stelle, einmal.

**Die dnsmasq-Konfiguration wurde am Ort von vor 0.2.12 gesucht**
(`/etc/dnsmasq.d/devarenu.conf`). Wäre der Abschnitt gelaufen, hätte er
auf jedem seither umgebauten Rechner „fehlt“ gemeldet. Wo sie liegt,
sagt jetzt `netzzustand.dnsmasq_konf_finden()`: `/etc/devarenu/`, und
der alte Ort nur noch, wenn dort etwas liegt und am neuen nicht.

**Nach diesem Update kann `bash pruefen.sh` in Rostock rote Zeilen
zeigen, die es vorher nicht gab.** Das sind dann Befunde am Netz, keine
Folge des Updates — sie wurden bisher nur nie angesehen. Kein
automatischer Weg wertet den Abschnitt aus: der Gesundheitscheck nach
einem Update (`gesundheit.sh`) und die Hinweise am Pult kommen aus
`systemcheck.py`, das `pruefen.sh` nicht aufruft; die Berichte, die von
selbst entstehen, überspringen `pruefen.sh`. Ein roter Saalnetz-Befund
rollt also kein Update zurück und löst am Pult nichts aus. Nur der
ausführliche Fehlerbericht, von Hand am Pult abgerufen, lässt
`pruefen.sh` laufen und übernimmt daraus die eine Zeile mit den drei
Zahlen.

**Seite, PNG und Berichtlink fragen dieselbe Adresse**
(`hoereradresse()` in `server.py`). Bis 0.5.4 rechneten `/qr`,
`/qr.png` und der Link auf den Fehlerbericht jeweils selbst, unter
welcher Adresse ein Handy im Saal den Rechner erreicht. Die Reihenfolge
ist unverändert: als Router die feste Adresse aus `netz.json` (Port
80), sonst die erkannte LAN-Adresse mit Port. Für die QR-Seite und den
Berichtlink ändert sich nichts.

**Eine Änderung am Adress-Code als PNG:** Kennt der Rechner gar keine
Saaladresse, nahm die QR-Seite schon bisher als Letztes die Adresse,
mit der der Aufrufer gekommen ist (`X-Forwarded-Host`, sonst `Host`;
gedacht für den Tunnel der Fernwartung), `/qr.png` antwortete dagegen
404 — die Seite zeigte einen Code und bot darunter einen Verweis an,
der ins Leere ging. Jetzt nimmt das PNG denselben Weg. Diese Angabe
des Aufrufers wird **nicht geprüft**, nur `localhost` und `127.*`
fallen heraus. Sie erreicht aber allein den, der sie geschickt hat: die
Antwort wird nirgends für andere zwischengespeichert (`no-store` beim
PNG, die Seite je Browser), und auf einem Rechner, der Router ist oder
eine LAN-Adresse hat, kommt der Weg gar nicht zum Zug. Wer der Wand
eine andere Adresse geben will, konnte das mit `/qr?adresse=…` schon
immer, und zwar ausdrücklich.

Prüfstände. Neu: `pruefen_saalnetz_test.py` — das echte `pruefen.sh` in
einer Wegwerfkopie, mit den Attrappen und ohne ein Paket nach draußen:
der Abschnitt erscheint genau dann, wenn `netz.json` Router sagt; die
Konfiguration wird am neuen Ort gesucht, am alten nur ersatzweise; und
jeder Name, den `pruefen.sh` aus `config.py` liest, steht dort auch —
die Prüfung, die den Fehler von vornherein gefangen hätte. Gegen das
`pruefen.sh` von 0.5.4: 14 Fehler. Erweitert: `qrseite_test.py` — als
Router tragen die Seite, ihr Code, das PNG und der Berichtlink dieselbe
Adresse, und die des Aufrufers steht nicht darin.

### Die Hörerseite läuft wieder mit

*13.11.2026. Anlass: ein Helfer an einem neuen Android-Handy — neue
Abschnitte kommen unten dazu, die Seite bleibt stehen, der neueste
liegt unter dem sichtbaren Bereich.*

**Das Mitlaufen gab es, es schaltete sich aber selbst ab.** Kam ein
Abschnitt, schob `scrollIntoView(block:"end")` seine Unterkante an den
unteren Bildrand — also hinter die klebende Leiste. Danach galt die
Seite nur als „am Ende“, wenn bis zum Seitenende weniger als 120 px
blieben. Übrig waren der Abstand unter dem Abschnitt (46 px) und die
Höhe der Leiste. Gemessen mit der echten Seite in Chromium und Firefox:

| Lage | Rest nach dem eigenen Rollen | läuft mit |
|---|---|---|
| Deutsch, 390 × 780 | 118 px | ja, zwei Pixel unter der Grenze — 73 px jedes Abschnitts hinter der Leiste |
| dazu 24 px Rand unten (Gestenleiste) | 142 px | nein |
| Russisch, zweireihige Leiste | 182 px | nein |
| Schrift 130 %, 360 × 640 | 240 px | nein |

Lag der Rest über der Grenze, erklärte sich die Seite nach ihrem
**eigenen** ersten Rollen für „nicht am Ende“ und rückte nie wieder
nach. Am Entwicklungsrechner fiel das nicht auf: dort fehlten zwei
Pixel. Der Vermerk in `hoererbilder.mjs`, der neueste Abschnitt ende
46 px über der Leiste, stimmt am Seitenende — dorthin rollte die Seite
aber nie. Ob am Handy des Helfers der Rand für die Gestenleiste den
Ausschlag gab, ist eine Vermutung; am Rechner lässt er sich nur
nachstellen.

**Jetzt:**

- **Gerollt wird ans Seitenende.** Dort steht die Leiste im Fluss unter
  dem Text, der neueste Abschnitt ganz darüber, und der Rest ist 0 —
  gleich wie hoch die Leiste ist. Die Reihenfolge bleibt, Neues kommt
  unten dazu.
- **Ob jemand nachliest, sagt die Richtung, nicht der Abstand.** Das
  eigene Rollen geht immer nach unten; nach oben rollt nur ein Mensch.
  Geht es nach oben und ist das Ende weiter als 40 px weg (gut eine
  Zeile), ist das Mitlaufen aus. Das Seitenende schaltet es wieder ein.
- **Der Knopf „zum Neuesten“** erscheint sofort beim Hochrollen, nicht
  erst mit dem nächsten Abschnitt. Ein Zeichen (↓) mit der Zahl der
  neuen Abschnitte statt der Pille „Neue Abschnitte (n) ↓“; sein
  `aria-label` in Deutsch, Englisch, Russisch und Persisch. Er steht am
  Zeilenende — auf Persisch links — und über der Leiste, so hoch sie
  gerade ist. Ein Tipp springt ans Ende und schaltet das Mitlaufen ein.
- **Ein Abschnitt, höher als der Platz zwischen den Leisten** (lange
  Abschnitte bei großer Schrift): gezeigt wird sein Anfang, gleich
  unter der Kopfleiste.
- **`prefers-reduced-motion`:** dann springt die Seite, sonst gleitet
  sie.
- Nach *Sprache wechseln* und *Zurück* blieb die alte Pille mit ihrer
  Zahl stehen; beides wird jetzt zurückgesetzt.

**Die russische und die persische Beschriftung des Knopfs** („К
последнему отрывку“, „رفتن به تازه‌ترین بخش“) hat kein Muttersprachler
gesehen. Zu lesen sind sie nicht, nur für Vorleseprogramme zu hören.

Neu: `pruefstand/mitlaufen_test.mjs` — die echte `client.html` in
Chromium (electron) und Firefox, ohne Fenster und ohne Grafikkarte,
sieben Lagen je Browser: Deutsch, 24 px Rand unten, Russisch
zweireihig, Persisch, Schrift 130 %, ohne Leiste, weniger Bewegung. Je
Lage: am Ende läuft sie mit und jeder neue Abschnitt ist ganz zu sehen;
20 px zurück zählt nicht; hochgerollt bleibt sie stehen; der Knopf
springt und schaltet ein; von Hand wieder hinunter läuft sie mit; ein
Abschnitt höher als der Bildschirm. Gegen die `client.html` von 0.5.4:
181 Fehlschläge. `browsernachbau.mjs` kennt dafür
`getBoundingClientRect` und `scrollTo`.

**Nicht geprüft und nur am Gerät zu sehen:** ein echter Finger mit
seinem Nachschwingen, die ein- und ausfahrende Adressleiste, der echte
untere Rand eines Handys, Safari.

### Bibelstellen werden nachgeprüft

*13.11.2026. Anlass: eine Messung, keine Meldung aus dem Saal.*

**Eine falsche Stellenangabe bemerkt kein Zuhörer, bis er sie
aufschlägt.** Gemessen am 12.11.2026 mit gemma4 12b über
`Werk.uebersetzen`, wie im Betrieb: 79 Stellen aus allen 66 Büchern, in
erfundenen Sätzen, nach en, ru, fa, es, pt und uk, dreimal. Je Lauf
waren 6 bis 7 von 474 Angaben falsch, in allen drei Läufen dieselben:

| | was ankam |
|---|---|
| fa, uk | „Maleachi 1,10“ als 1:1 |
| en | „Joel 3,1“ als „Joel 2:1“ — das Kapitel umgerechnet, der Vers nicht; diese Angabe gibt es in keiner Zählung |
| ru | „Joel 3,1“ und „Maleachi 3,23“ in der deutschen Zählung |
| es (in zwei Läufen auch pt) | „Maleachi 3,23“ in der deutschen Zählung |
| ru | „1. Könige“ als „1-й Царств“ — das ist 1. Samuel; das Glossar gibt „3-я Царств“ vor |

Das Nachtragen von 0.4.0 (`zaehlung.nachtragen`) fing davon nur auf,
wo das Buch in der Zielsprache heißt wie im Deutschen („Joel“ spanisch
und portugiesisch): es sucht die deutsche Angabe wörtlich in der
Übersetzung. Für Russisch und Ukrainisch und für „Maleachi“ →
„Malaquías“ kann es nie greifen.

**Jetzt wird nachgesehen** (`stellenpruefung.py`,
`Werk.stellen_nachpruefen`): Stehen Kapitel und Vers jeder Stelle des
Abschnitts als Zahl in der Übersetzung — bei Stellen, die in der
Zielbibel anders zählen, die umgerechnete Angabe; dazu die Ziffer im
Buchnamen, wo das Buch in der Zielsprache eine **andere** Nummer trägt
(1. Könige ist russisch „3-я Царств“)? An den gespeicherten
Übersetzungen der Messung: 486 Stellen je Sprache, 7 Funde, jeder
echt, kein falscher.

- **Bei einem Fund wird der Abschnitt einmal neu übersetzt**, mit
  einem Hinweis, der die Sollangabe nennt — der Weg der Fehlformen von
  0.5.0. In der Messung: 7 Funde, je dreimal, 21 von 21 behoben.
- **Stimmt die zweite Übersetzung, gilt sie. Stimmt sie nicht, bleibt
  die erste.** Ersetzt wird nie: ein eingesetztes „2:28“ kann in einem
  Satz landen, der von etwas anderem handelt.
- **Kein zweiter Versuch bei Rückstand.** Ist der Abschnitt älter als
  4 Sekunden (`config.STELLEN_NEU_BIS_S`, gerechnet ab dem Ende seiner
  Aufnahme), wird der Fund nur mitgeschrieben. Gewöhnlich ist ein
  Abschnitt nach 1,1 bis 1,4 s ausgeliefert, in 95 von 100 Fällen nach
  2,1 s; der zweite Aufruf kostet gut eine halbe Sekunde. Mit 4 s wird
  im gewöhnlichen Betrieb immer neu übersetzt und bei einem Stau nie.
  Der zweite Aufruf hält den Abschnitt in **allen** Sprachen so lange
  auf — sie gehen gemeinsam hinaus.
- **Höchstens ein zweiter Aufruf je Abschnitt und Sprache.** Hat die
  Fehlformen-Kontrolle schon neu übersetzt, wird der Fund nur
  mitgeschrieben.
- **Jeder Fund wird mitgeschrieben:** die Stelle, die Sollangabe, was
  vorher und nachher dastand, die Dauer, der Ausgang. Im
  Testprotokoll, wenn es läuft (Feld `stellen` beim Ziel), und im
  Journal — dort **nicht als Warnung**, damit die Angabe nicht mit dem
  Fehlerbericht aus dem Haus geht. Vom Satz steht in beiden nichts;
  herausgeschnitten wird der Buchname bis zur letzten Ziffer danach.
- **Abschalten:** `STELLENPRUEFUNG = False` in `config.py`.
- **Sprachen** (`config.STELLENPRUEFUNG_SPRACHEN`): en, ru, uk, es, pt
  mit Umrechnung; **fa ohne** — dort müssen Kapitel und Vers ankommen,
  wie sie gesagt wurden. Alle anderen werden nicht geprüft; an ihnen
  ist nichts gemessen.

**Was die Prüfung nicht sieht:** Zahlen in Worten („Johannes drei, Vers
sechzehn“ ist keine Stelle, und „verse sixteen“ in der Übersetzung gilt
als fehlend); halbe Angaben ohne Buch („in Vers 5“); Spannen;
Vertauschtes — geprüft wird, *dass* die Zahlen dastehen; einen falsch
geschriebenen Buchnamen ohne Ziffer; und was Whisper schon falsch
gehört hat.

**Probe mit dem echten Modell, 13.11.2026** (gemma4 12b, llama-server,
`Werk.uebersetzen_mit_befund` wie im Betrieb): 26 erfundene Sätze,
gesprochene und knappe Stellen, in sechs Sprachen, je dreimal — vier
Durchgänge, weil Regel und Hinweis dabei zweimal nachgebessert wurden.
Der Endstand:

| | je Lauf (156 Übersetzungen) |
|---|---|
| Abschnitte mit Fund | 31 bis 32 |
| davon behoben | 30 bis 31 |
| davon geblieben (gesendet wie zuerst) | 1 |
| Dauer mit zweitem Aufruf | 0,69 s statt 0,36 s; der zweite allein 0,33 s, längster 0,55 s |

- **Gesprochene Stellen, die umzurechnen sind, kommen im ersten
  Versuch nie umgerechnet an.** „Joel Kapitel 3, Vers 1“ blieb in allen
  fünf Sprachen 3:1, „Maleachi Kapitel 3, Vers 23“ ebenso 3:23; „Psalm
  51, Vers 12“ wurde portugiesisch 51:1. Der Hinweis in der ersten
  Anfrage (seit 0.4.0) wirkt nur bei knappen Angaben. Mit dem zweiten
  Versuch stimmen sie — bis auf eine.
- **Was bleibt:** Russisch macht aus „Maleachi Kapitel 3, Vers 23“ auch
  beim zweiten Versuch „4:23“ (das Kapitel neu, den Vers alt). Dann
  geht die erste Übersetzung hinaus, in der deutschen Zählung, und der
  Fall steht im Journal.
- **Verändert der Hinweis den übrigen Satz?** Bei 31 von 48
  verschiedenen Funden steht außerhalb der Stellenangabe Wort für Wort
  dasselbe. Bei den übrigen 17 ein anderes Wort oder eine andere
  Stellung („then“ → „after that“, „cántico“ → „canto“, „In Malachi …
  there is“ → „There is … in Malachi“), nichts, was den Sinn ändert.
  Zum Vergleich: ganz ohne Hinweis unterscheiden sich zwei Läufe
  desselben Satzes in rund einem Fünftel der Fälle (124 von 156
  wortgleich). Einmal war die zweite Übersetzung deutlich besser als
  die erste — der persische Satz mit „Maleachi 1,10“ war im ersten
  Versuch verstümmelt.
- **Zwei Dinge, die die Probe geändert hat.** Die Ziffer im Buchnamen
  war zuerst überall Pflicht; damit schlug die Regel rund zehnmal je
  Lauf an, wo nichts falsch war („Во втором послании к Коринфянам“),
  und der zweite Versuch schrieb „В 2-е Коринфянам“ — schlechter als
  vorher. Jetzt gilt sie nur, wo das Buch anders zählt. Und drei
  Versuche, den Hinweis zu schärfen, haben nichts verbessert oder etwas
  verschlechtert; sie stehen in `stellenpruefung.hinweis_bauen`, damit
  sie niemand ein zweites Mal macht.

**In der Probe aufgefallen, nicht behoben:** Besteht ein Abschnitt nur
aus einer Stellenangabe, schreibt das Modell manchmal den Bibeltext
dazu, den niemand gesagt hat — „Römer 8, ab Vers 28.“ wurde spanisch
in jedem Lauf zu „Romanos 8:28 Sabemos que en todas las cosas …“, bis
zu 479 Zeichen, einmal auch portugiesisch. Die Stellenprüfung sieht
das nicht (die Zahlen stimmen). Und Persisch schreibt Buchnamen ohne
Ziffer manchmal falsch („مرده‌ای‌های“ für Römer). Beides ist älter als
diese Fassung und gehört in den Testmonat.

**Stellen, wie Whisper sie schreibt** (`bibelstellen.py`). Am Pult wird
„1. Mose 15“ getippt, im Gottesdienst gesprochen. Erkannt werden jetzt
auch „zum ersten Mose 15“, „im ersten Buch Mose“, „im zweiten
Korintherbrief“, „im 2. Buch der Könige“, „Im Johannesevangelium,
Kapitel 3, Vers 16“ (mit Kommas) und „1. Mose 15, ab Vers 1“. **Damit
fällt ein Fehler weg, der bis 0.5.4 bestand:** „Joel Kapitel 3, Vers 1“
endete als Treffer vor dem Vers, galt als „Joel 3“, die Vorgabe an das
Modell hieß englisch „Joel 2“ — und mit dem stehengebliebenen Vers
stand da „Joel 2, verse 1“ statt Joel 2:28. Der Whisper-Prompt aus dem
Thema am Pult erkennt dieselben Formen.

**Wofür die Umrechnung gilt**, je Sprache nachgezählt
(`pruefstand/stellen_quellen_test.py`, neu): jede der 2655 Sollangaben
für Psalmen, Joel und Maleachi, Vers für Vers, gegen die Verszahlen
einer genannten Ausgabe — King James (en), Synodalübersetzung 1876
(ru), Ohienko 1962 (uk), Reina Valera 1909 (es), Almeida Atualizada
(pt). Die Zahlen liegen in `pruefstand/verszahlen.json`, mit Herkunft
und Abrufdatum, ohne Bibeltext. **Für Spanisch und Portugiesisch war
„folgt der englischen Zählung“ bis hierher eine Behauptung**
(`zaehlung.py`); sie stimmt für diese beiden Ausgaben, Kapitel für
Kapitel. Nicht gezählt sind die Ausgaben, die Zuhörer eher haben —
Reina-Valera 1960, neuere Almeida —, und die Schlachter 2000 gegen die
1951.

**Offen, für den Testmonat: Persisch.** Welche Zählung persische
Bibeln bei Joel, Maleachi und den Psalmen haben, ist nicht belegt.
Darum wird dort nichts umgerechnet. Zu klären mit einem Zuhörer und
seiner Bibel: Wie viele Kapitel haben Joel und Maleachi, und ist
Psalm 51,1 die Überschrift?

### Das Glossar achtet auf den Anfangsbuchstaben

**„Ich glaube, das kann …“ galt als der Begriff Glaube**, „nach der
Weise Melchisedeks“ als Weisheit — gesucht wurde ohne Rücksicht auf
Groß- und Kleinschreibung. Das Sprachmodell bekam dazu „Verbindliche
Terminologie: Glaube = вера“ für einen Satz, in dem „glaube“ „meine“
heißt. In einem Predigtausschnitt war das ein Viertel bis ein Drittel
der Treffer auf harte Begriffe.

Jetzt zählt bei Suchvarianten aus **einem** Wort der Anfangsbuchstabe
(`glossar.py`): Eine groß geschriebene Variante („Glaube“) trifft nur
ein groß geschriebenes Wort. Eine kleine („weise“, „gesegnet“) trifft
ein kleines — und ein großes nur am Satzanfang. Varianten aus mehreren
Wörtern bleiben, wie sie waren („das Ewige Leben“ und „das ewige
Leben“). Für andere Ausgangssprachen als Deutsch ändert sich nichts.

Über alle deutschen Texte, die im Projekt liegen (673), fallen 16
Treffer weg und keiner kommt dazu: Glaube 10 („ich glaube“), Weisheit 4
(„nach der Weise“), Leiden 1 („wenn wir leiden“), Liebe 1 („der liebe
Michael“). **Zu wissen:** das Zeitwort „leiden“ bekommt damit keine
Vorgabe mehr. Soll es eine bekommen, gehört „leiden“ als klein
geschriebene Variante ins Glossar — das ist dann eine neue
Glossarfassung, kein Eingriff hier.

### Zahlen werden mitgeschrieben

Zahlen, die im Abschnitt als Ziffern stehen und in der Übersetzung
nicht, kommen ins Testprotokoll (Feld `zahlen_fehlen` beim Ziel;
`config.ZAHLEN_MITSCHREIBEN`). **Nur mitgeschrieben, keine Wirkung auf
die Ausgabe, nichts im Journal.** In der Messung wichen 20 von 180
Übersetzungen so ab und keine war falsch („12 Körbe“ → „twelve
baskets“, „18 Uhr“ → „6 p.m.“); der eine echte Zahlenfehler („Vierzig
Jahre“ → „Cincuenta años“) stand in Worten, die ein Ziffernvergleich
nicht sieht. Es steht im Protokoll, damit sich nach einem Gottesdienst
sagen lässt, wie oft es vorkommt.

Prüfstände. Neu: `stellenpruefung_test.py` — die Formen, wie Whisper
sie schreibt (in Worten, mit „Vers“ und „Kapitel“, halb, mehrere in
einem Satz, Zahl im Buchnamen); die Regel an den echten falschen
Ausgaben der Messung; einmal neu; die erste bleibt; Rückstand;
abschaltbar; Persisch; Journal und Testprotokoll ohne ein Wort des
Satzes. `stellen_quellen_test.py` — siehe oben. Erweitert:
`glossar_test.py`, `bibelstellen_test.py`, `zaehlung_test.py`. Sie
arbeiten mit einem Nachbau des Sprachmodells; die falschen Antworten
darin sind echte aus den Messungen.

---

## 0.5.4 — Erst starten, wenn die Grafikkarte bereit ist

*06.11.2026. Anlass: Rostock, Kaltstart am 06.11. (ebenso am 31.10.).*

**Der Befund aus dem Journal.** 09:13:05 sind `nvidia`, `nvidia_uvm`
und `nvidia_drm` geladen. 09:13:07,9 startet devarenu-llama, 0,4 s
später meldet llama-server „ggml_cuda_init: failed to initialize CUDA:
no CUDA-capable device is detected“ und läuft still auf der CPU weiter.
09:13:11,5 startet devarenu, Whisper meldet „CUDA failed with error no
CUDA-capable device is detected“ und fällt auf die CPU zurück. Später,
ohne jede Änderung am System, beide Dienste neu gestartet: beide auf der
Karte. Der Treiber ist also geladen, CUDA aber einige Sekunden noch
nicht bereit. Seit 0.5.2 startet llama-server sehr früh, devarenu direkt
danach; vorher verschaffte der Start von Ollama genug Zeit.

**Ein Fehlschlag klebt am Prozess** (gemessen auf dem
Entwicklungsrechner): ein Prozess, der CUDA einmal ohne Gerät gesehen
hat, sieht auch dann keines, wenn es danach da wäre. Abhilfe ist darum
nur ein Warten **vor** dem Start, in einem eigenen Prozess.

**Beide Units warten auf CUDA** (`cuda_abwarten.py`, als
`ExecStartPre=-` in `devarenu-llama.service` und `devarenu.service`):
llama, bis `llama-server --list-devices` eine Zeile `CUDAn:` nennt
(b11962 gibt in beiden Fällen 0 zurück, ohne Gerät steht dort
„(none)“); devarenu, bis `ctranslate2.get_cuda_device_count()` im venv
mindestens 1 sagt. Alle 2 s, höchstens 120 s, danach eine Warnung
(Stufe 4) und trotzdem Start, damit ein Rechner ohne Karte nicht hängt.
Ohne `nvidia-smi` und im Testmodus wird nicht gewartet. Jede Wartezeit
steht im Journal, auch 0 s. Die Startfrist beider Units ist 300 s (die
Vorgabe von systemd, 90 s, bräche das Warten ab).

**Whisper versucht die Karte bis zu dreimal weiter,** je 15 s Abstand
(`whisper_laden.py`, `config.WHISPER_KARTE_*`), jeder Grund als
Warnung im Journal, erst dann die CPU. Wegen des klebenden Fehlschlags
hilft das bei vorübergehenden Fehlern auf der Karte (Speicher,
Bibliotheken), nicht beim Rostocker Fall — gegen den steht das Warten
oben. Ein gescheiterter Versuch gibt sein Modell frei (`unload_model`);
gemessen auf der RTX 5080 mit large-v3-turbo float16: Modell gehalten
2212 MiB, nach drei gescheiterten Versuchen jeweils 260 MiB (der
CUDA-Kontext des Prozesses), kein Wachsen.

**Der Grund des Rückfalls steht am Pult** im roten Hinweis, deutsch und
englisch, gekürzt und ohne Pfade (`/api/zustand`: `rechenwerk_grund`).
Sieht nach dem Rückfall ein frischer Prozess die Karte, sagt der
Hinweis: Rechner neu starten (`rechenwerk_neustart`). **Der Rückfall
ist eine Warnung im Journal**, eine Zeile mit Grund.

**Das Update schreibt beide Units neu**, auf jedem Weg (Pult-Knopf,
Fenster, Stick, von Hand): `devarenu.service` in `aktualisierung.sh`,
`devarenu-llama.service` in `llama_einrichten.py` (die Vorlage kennt
dafür jetzt `@ORDNER@`); beide danach `daemon-reload`, llama-server
wird neu gestartet und geprüft.

Neue Prüfstände: `cuda_abwarten_test.py` (Gerät kommt nach 1 s, nie,
kein nvidia-smi, Testmodus, Kaputtes; beide Units gerendert, mit
`systemd-analyze verify`), `whisper_laden_test.py` (Wiederholung mit
Attrappe, Freigabe, Warnstufe, `/api/zustand`), `rechenwerk_grund_test.mjs`
(Hinweis am Pult, DE/EN). `llama_einrichten_test.py`: die Unit von
0.5.3 wird neu geschrieben. `einspielweg_test.sh` spielt auch von
v0.5.3 aus ein und prüft dort die neu geschriebene `devarenu.service`;
er nimmt dafür auch neue, noch nicht verfolgte Dateien in den neuen
Stand.

---

## 0.5.3 — Ollama bleibt, wenn llama-server die Probe nicht besteht

*29.10.2026.*

**Nach einer gescheiterten Probe startete beim Hochfahren llama-server
statt Ollama.** `llama_einrichten.py` schaltete devarenu-llama dann nur
ab. `devarenu.service` hat aber `Wants=` auf devarenu-llama.service, und
das fragt nicht nach „abgeschaltet“: beim nächsten Start zog es
llama-server hoch, und dessen `Conflicts=ollama.service` stoppte Ollama.
Es lief der Server, der die Probe nicht bestanden hatte. Jetzt wird die
Unit nach einer gescheiterten Probe entfernt; Ollama bleibt, wie es
war, auch nach dem Hochfahren.

Besteht die Probe, läuft wie bisher llama-server — nach dem Neustart von
devarenu und nach dem Hochfahren, obwohl `Wants=` auch Ollama nachzieht:
systemd startet bei zwei gewünschten, einander ausschließenden Units die,
die den Konflikt erklärt (systemd.unit, `Conflicts=`). Ollama zu
maskieren ist darum nicht nötig, und es ginge auch nicht verlässlich:
das Installierskript von ollama.com legt die Unit nach
`/etc/systemd/system`, und dort verweigert `systemctl mask` mit „already
exists“. `Wants=ollama.service` bleibt in devarenu.service — ohne es
bekäme ein Rechner, dessen Ollama nur über devarenu hochkommt, beim
Hochfahren keines mehr.

Prüfstand `pruefstand/llama_systemd_test.py`: echtes systemd über
Benutzer-Units, mit den Abhängigkeiten aus den Vorlagen, die
Ollama-Unit einmal wie aus `/etc`, einmal wie aus `/usr/lib`. Gegen
0.5.2 zwei Fehler (nach dem Hochfahren llama-server statt Ollama),
danach grün. `einspielweg_test.sh` spielt jetzt auch von v0.5.2 aus ein.

---

## 0.5.2 — Lesbarer Code, ehrliche Prüfstände, Liegengebliebenes

*29.10.2026. Danach kommt keine 0.6, sondern ein Testmonat in Rostock
und dann 1.0. Alles hier wird im Testmonat mitgeprüft.*

### Für alle

**Der Ton-Knopf sagt, was ein Druck tut.** Solange Ton läuft, steht
dort *Ton aus*, ist er aus, *Ton an* — in allen Sprachen der
Hörerseite (Russisch *Выкл. звук* / *Вкл. звук*, Persisch
*صدا خاموش* / *صدا روشن*, sonst Englisch). Bis 0.5.1 stand der
Zustand dort: *Ton* bei laufendem Ton, *Ton aus* bei abgeschaltetem.
Wer *Ton aus* las, drückte, um abzuschalten, und bekam den Ton zurück.
*Dunkler* daneben arbeitete schon so; jetzt tun es beide. Für die
Vorlesefunktion bleibt der Zustand („gedrückt“) wie er war.

**Das Pult auf Englisch nennt die Sprachen englisch** — in der Auswahl
der gesprochenen Sprache, an den Kacheln und bei den Zuhörern je
Sprache, sortiert nach dem englischen Namen. `/api/sprachen` liefert
dafür zu jeder Sprache auch `name_en`. Die Handys bleiben bei den
Eigennamen.

**Nach dem Umstellen der gesprochenen Sprache** steht unter den
Kacheln: *Russisch bleibt angewählt. Nicht mehr gebraucht? Abwählen.*
Ein Tipp auf *Abwählen* nimmt den Haken heraus; die Zeile verschwindet
beim nächsten Klick in der Sprachwahl. Sie erscheint nach jedem
Wechsel, bei dem die bisherige Sprache angewählt bleibt — das
Zurückstellen nach einem Gastprediger ist der häufigste.

**Das Pult lädt sich nach einem Update selbst neu**, mit demselben
Weg wie die Hörerseite seit 0.5.0: Der Server setzt seine Fassung in
die Seite ein; meldet er später eine andere, lädt sie sich einmal neu,
mit `fassung=` in der Adresse gegen eine Schleife. Ein Pult, das von
0.5.1 her offen steht, kennt das noch nicht; es lädt sich erst ab dem
nächsten Update selbst.

**Russische Abspannsätze werden herausgefiltert.** Whisper erfindet in
Pausen Sätze aus seinem Trainingsmaterial; der Filter kannte bisher nur
deutsche. Aufgenommen sind nur Formeln, die belegt bei Whisper auf
Rauschen vorkommen: *Субтитры …*, *Редактор субтитров …*, *Спасибо за
субтитры / просмотр*, *Смотрите продолжение в … части / серии*,
*Продолжение следует*, *Подпишись (на канал)*, *Подписывайтесь на мой
канал*. Belege: ein Gist mit whisper-large-v2 auf 13 Stunden
Rauschaufnahmen (waveletdeboshir), der Datensatz
sachaarbonel/whisper-hallucinations und arXiv 2609.32560. Die
Geräuschbeschriftungen aus derselben Liste (*СМЕХ*, *ПЕСНЯ* …) sind
nicht aufgenommen — kein Abspann, und manche davon stehen auch in einer
Predigt allein.

### Für die Technik

**Pult, Anmeldung und QR-Seite liegen in `web/`.** Bis 0.5.1 standen
sie als Zeichenketten in `server.py`, das damit über 10.000 Zeilen
hatte; jetzt sind es 6.700. Die Seiten sind zeichengleich mit dem, was
der Browser bisher bekam, und werden wie `client.html` bei jedem Aufruf
gelesen. Eine `pult.html` im Hauptordner hat keinen Vorrang mehr; fehlt
eine Datei unter `web/`, kommt eine Fehlerseite statt eines stillen
Rückfalls. `client.html` bleibt, wo sie ist: `start.sh`,
`einrichten.sh`, `selbsttest.py` und der laufende alte Server während
eines Updates erwarten sie dort.

**`start.sh`, `einrichten.sh` und `selbsttest.py`** nennen die Dateien
unter `web/` in ihren Listen, wie `client.html`.

**Der Gesundheitscheck prüft auch das Pult.** Nach einem Update muss
`/pult` mit 200 kommen und darf nicht die Fehlerseite sein, sonst gilt
das Update als gescheitert und der Rücksprung greift. Es läuft dabei
die `gesundheit.sh` des neuen Stands — die Prüfung wirkt also schon
beim Sprung von 0.5.0 oder 0.5.1 auf 0.5.2.

**Scheitert ein Update, steht der Grund am Pult** unter *Einrichtung →
Update* — auf jedem Weg. `aktualisieren.sh` (Wartungsfenster, Knopf
*Jetzt aus dem Netz*, von Hand) schreibt ihn in
`update/stand-online.json`: vor dem Einspielen mit „nichts geändert“,
nach einem Rücksprung mit dem Grund aus der Update-Logik und der
wiederhergestellten Fassung, und eigens, wenn auch der Rücksprung
scheitert. Der Stick tat das schon. Ein Update von Hand meldet sein
Ergebnis zusätzlich über `meldung.sh`, wenn `meldung.json` da ist.
Signatur und Rücksprung sind unverändert. Wirksam ab dem Update, das
nach 0.5.2 kommt — beim Sprung auf 0.5.2 läuft noch das
`aktualisieren.sh` der alten Fassung.

**Einrichtung → Autostart:** Ist der Autostart aus oder der Dienst
nicht eingerichtet, steht dort der Befehl zum Abtippen, mit dem
Ordner, in dem Devarenu auf diesem Rechner liegt
(`bash ~/Devarenu/dienst.sh`). Kein Knopf.

**`INSTALLIEREN.sh` fragt nach dem Dienst mit „Ja“ als Vorgabe**
(`[J/n]`). Wer bei der Einrichtung in der Gemeinde Enter drückte, hatte
bis 0.5.1 danach keinen Autostart.

**Prüfstände.** Wer den Server startet, liest jetzt seine Ausgabe mit
und schlägt bei „Systemcheck fehlgeschlagen“ und „Traceback“ an — so
wäre der Fehler in 765b1d7 aufgefallen. Fünf Prüfstände endeten bei
„Server kam nicht hoch“ mit Rückgabe 0 und galten damit als bestanden;
jetzt 1. Alle laufen ohne Grafikkarte (`CUDA_VISIBLE_DEVICES` leer) und
ohne Ollama: eine Attrappe (`pruefstand/attrappen/ollama_attrappe.py`)
auf einem freien Port, auf den die Wegwerfkopie gelenkt wird. Firefox
in den Prüfständen läuft mit Software-GL; `--disable-gpu` kennt er
nicht. Neu: `webseiten_test.py`, `tonknopf_test.mjs`,
`pult_fassung_test.mjs`, `autostart_befehl_test.mjs`,
`installieren_dienst_test.sh`, `gesundheit_pult_test.sh`,
`updatestand_test.sh`, `web_dateilisten_test.sh`; erweitert:
`zielwahl_test.mjs` (englische Namen, die Zeile unter den Kacheln),
`sprachen_test.py`, `floskeln_test.py`.

**CLAUDE.md:** neue Funktionen und Variablen heißen nach dem, was sie
tun oder enthalten.

### Nachtrag 28.10.2026: Rostock und llama.cpp

**Das Pult geht vom Handy — alles.** Der Gemeinde-PC läuft ohne
Bildschirm. Was bisher nur am Rechner selbst ging (Aufnahmen abrufen,
löschen und ihre Frist, Testprotokoll schalten und abrufen, *Jetzt aus
dem Netz aktualisieren*), geht jetzt überall, wo das Pult offen ist.
Geschützt ist es allein durch das Pult-Passwort: ist eines gesetzt,
braucht jede dieser Handlungen es; ist keines gesetzt, ist das Pult
offen. Ohne Pult-Passwort kann jeder im Saal-WLAN das Pult bedienen,
auch die Aufnahmen. Wer Aufnahmen macht, sollte ein Pult-Passwort
setzen. Das Passwort geht über HTTP unverschlüsselt durchs Saal-WLAN.
Am Rechner selbst (localhost) wird wie bisher nie gefragt. Der
Datenschutzhinweis für die Zuhörer sagt das jetzt auch so.

**Das Pult-Passwort verschwand von selbst.** Wer es am Pult setzte und
danach irgendeinen Schalter bediente (Mitschrift, Thema, WLAN,
Versuchssprachen), hatte wieder keines: der Server schrieb seinen
Zustand vom Start zurück, samt leerem Passwort. Umgekehrt kam ein mit
`werkzeuge/pult_passwort.py --loeschen` gelöschtes beim nächsten
Schalter zurück. Das Feld gehört jetzt der Datei (`zustand.speichern`).
**Wer in Rostock ein Pult-Passwort gesetzt hat, sollte nachsehen, ob es
noch gilt.**

**Meldekanal und Wartungs-WLAN** stehen unter *Einrichtung → Update*,
nur als „gesetzt“ oder „nicht gesetzt“. Den Meldekanal kann man dort
ändern; er geht nie an den Browser zurück. Das WLAN-Passwort ändern geht
nicht über das Pult — es steht in der Netzwerkverwaltung, die nur root
ändert; der Befehl dafür steht dabei.

**Ohne Internet** sagt *Jetzt aus dem Netz aktualisieren* „Kein
Internet“ — auch wenn eine Verbindung steht, aber nicht ins Internet
führt, oder der Update-Server nicht antwortet.

**Stimmen kamen nie aus dem Netz.** Die Probe, ob der Piper-Vorrat
erreichbar ist, fragte `…/resolve/main` ohne Dateinamen ab; darauf
antwortet Hugging Face 404, und es hieß bei jedem Versuch „nicht
erreichbar (HTTPError)“. Jetzt wird nach einer Datei gefragt, und jede
HTTP-Antwort gilt als erreichbar. Die ukrainische Stimme kommt damit
(echt geprüft, sha256 stimmt). `teile.py --pruefen` nennt alle
fehlenden Teile statt der ersten zehn, und die „6 Teile außer Stimmen“
heißen, was sie sind: Manifest und Blobs von gemma4:12b in der
Ollama-Ablage, die teile.py nicht fand.

**Veraltete Anzeigen.** `stick_update.sh --stand` zeigt den jüngeren
Stand und nennt einen älteren Fehlschlag „erledigt“, wenn danach ein
Update gelang. „hier läuft schon ?“ hat die Fassung zurück. Nach dem
Nachziehen des Reparaturvorrats läuft der Systemcheck neu — „Der Vorrat
gehört zu Fassung 0.5.0“ verschwindet ohne Neustart.

**Das Symbol.** Jede Seite nennt `logo.png` ausdrücklich; unter
10.0.0.1 zeigte der Browser sonst das der Fritzbox.

**Text-Knopf.** Wie der Ton-Knopf: *Text aus* / *Text an* (Russisch
*Выкл. текст* / *Вкл. текст*, Persisch *متن خاموش* / *متن روشن*).

**Hilfetext.** Unter „Was erkannt wurde“ steht jetzt der Unterschied
zwischen „Silas“ und „Sie las“.

**Russische Floskeln: die Quellen.** arXiv 2609.32560 ist gestrichen —
der Aufsatz nennt keine Einzelbeispiele. Jede Formel ist gegen den Gist
von waveletdeboshir oder `phrases.csv` des Datensatzes
sachaarbonel/whisper-hallucinations nachgesehen.

### Für die Technik: llama-server

**Übersetzt wird über llama-server oder Ollama** (`sprachmodell.py`).
Erst llama-server (127.0.0.1:8091), dann Ollama; ein Update schaltet
nichts um. llama-server über `/v1/chat/completions` mit
`chat_template_kwargs: {"enable_thinking": false}`, Ollama weiter über
`/api/chat` mit `"think": false` — Ollamas `/v1` versteht den Schalter
nicht und lieferte ohne ihn leere Übersetzungen. Gemessen mit derselben
Modelldatei (Q4_K_M): 3 Sprachen 0,75 s je Abschnitt, 4 Sprachen 0,96 s;
llama-server 9,6 GB, mit Whisper 12,0 GB. Glossar, Bibelstellen und
ukrainische Fehlformen wie mit Ollama (eine Glossarabweichung von 162,
ein Trennzeichen von 40).

**Das Update im Wartungsfenster und über den Knopf *Jetzt aus dem
Netz* läuft als root.** Seit 0.3.3 rief das Fenster `aktualisieren.sh`
per `runuser` als Dienstbenutzer auf; das holte sich jeden
privilegierten Schritt mit `sudo` — ohne Terminal, ohne Passwort, also
gar nicht. Fenster und Knopf scheiterten an der ersten Stelle, die root
brauchte. `aktualisieren.sh` ist für root gebaut (git weiter über
`als_benutzer` beim Dienstbenutzer). Wirkt ab dem Update NACH 0.5.2:
beim Sprung auf 0.5.2 läuft noch der Kern von 0.5.1.

**Ein fester Link auf das Update.** `stick_bauen.sh --zip ORDNER`
schreibt immer `Devarenu-Update.zip`; `release_zip.sh` hängt es an das
Release des Tags. Damit zeigt
https://github.com/Auroramomo/Devarenu/releases/latest/download/Devarenu-Update.zip
immer auf die neueste Fassung — am Pult unter *Einrichtung → Update*
als Text und QR-Code, mit einem Satz für Helfer. Ab 0.5.2 liest der
Stick-Weg das ZIP auch **unausgepackt** (gegen Pfadtricks und
übergroße Inhalte geschützt; danach dieselben Prüfungen wie bei einem
ausgepackten Stick).

**Die Python-Pakete sind festgenagelt.** Bis 0.5.1 installierte das
Update mit `pip install --no-index --find-links wheels -r
requirements.txt` — der passende Dateiname genügte, und die Signatur
deckt nur das Bundle. Ein manipuliertes `wheels/` wäre durchgegangen.
Jetzt steht jedes Wheel mit sha256 in `pakete.sperre` (im signierten
Baum, erzeugt mit `stick_bauen.sh --nur-sperre`), und installiert wird
mit `--require-hashes`. Eine manipulierte ZIP kommt damit nur durch
Signatur und Prüfsummen.

**Keine NVIDIA-Dateien im öffentlichen ZIP.** Ob man sie weitergeben
darf, ist ungeklärt. Draußen bleiben die Wheels `nvidia_*` (jetzt
`nvidia-cublas-cu12`, das Whisper auf der Grafikkarte braucht und das
bisher nur mit torch über `einrichten.sh` kam) und die CUDA-Laufzeit
für llama-server. Fehlen sie, holt das Update sie von PyPI bzw.
ggml-org, gegen die sha256 aus `pakete.sperre` bzw. `teile.json`; ohne
Internet sagt es, was fehlt. Ein privater Stick mit allem:
`stick_bauen.sh --zip ORDNER --mit-fremdteilen`.

**Lizenzen des öffentlichen ZIP geprüft.** Jedes der 53 Pakete aus
`pakete.sperre` steht jetzt mit Fassung und Lizenz in LIZENZEN.md,
nachgesehen an den Wheels selbst. Neben NVIDIA bleiben drei weitere
Pakete aus dem öffentlichen ZIP, weil sie Binärteile unter GPL ohne
Lizenztext oder Quellenangabe mitbringen: `av` (FFmpeg mit x264/x265),
`ctranslate2` (libgomp, und kein eigener Lizenztext) und `piper-tts`
(espeak-ng). Sie kommen von PyPI, gegen die sha256 aus der Sperre.
LIZENZEN.md und der Apache-2.0-Text liegen lose im ZIP; `release_zip.sh`
sieht im fertigen ZIP nach allem, was nicht hinaus darf.

**Der Dienst startet ohne Sprachmodell-Server** und sagt es am Pult
(„Kein Sprachmodell-Server antwortet“, „das Modell fehlt dort“), statt
nur im Journal. Solange etwas fehlt, sieht er alle 30 Sekunden neu nach.

**Der Umstieg geschieht beim Update** (`llama_einrichten.py`, am Ende
von `aktualisierung.sh`, als root, auf jedem Weg: Netz, Stick, Fenster,
von Hand; oder `sudo bash dienst.sh --llama`). Das fertige Archiv von
ggml-org, Build b11962 mit CUDA-Laufzeit, sha256 geprüft, nach
`/opt/devarenu-llama/b11962` — es heißt „ubuntu“ und läuft unter
CachyOS, getestet. Das Modell kommt aus Ollamas Blob (sha256 geprüft,
`cp --reflink=auto`) oder aus der Ollama-Bibliothek. Dann Unit
`devarenu-llama.service` (nur 127.0.0.1, vier Plätze à 4096 Token,
`Conflicts=ollama.service`) und eine **Probe**: ein echter
Übersetzungsaufruf mit abgeschaltetem Denken, Grafikspeicher mit
Whisper unter 16 GB. Erst wenn sie besteht, wird Ollama abgeschaltet,
nicht deinstalliert. **Der Schritt ist nie tödlich**: scheitert er,
bleibt das Update bestehen und Ollama an, und der Grund steht im
Protokoll, am Pult und in der Meldung. Ohne Internet und ohne Teile
wird er übersprungen und gemeldet; ein zweiter Lauf ändert nichts.
Gemessen bei einem Rechner mit Ollama-Blob auf demselben btrfs und den
Archiven vom Stick: 12 s. Der Gemeinde-PC in Rostock läuft **CachyOS**,
nicht Ubuntu, wie bisher in AUFSTELLEN.md stand.

`teile.json` führt Archiv, CUDA-Laufzeit und Modell als Art `llama`.
Sie sind wahlweise: fehlen sie auf einem Stick, bricht das Update nicht
ab. Das Modell liegt auf dem Stick nur einmal, obwohl es als Ollama-Blob
und als llama-Modell darin steht (gleiche sha256).

Der Systemcheck prüft „Sprachmodell-Server“ statt „ollama“ und meldet, wenn
Ollama und llama-server zugleich ein Modell im Grafikspeicher halten —
erkannt am Pfad, denn Ollama rechnet selbst in einem Prozess namens
`llama-server`. `gesundheit.sh` zählt den umbenannten Befund
(`dienst_ollama` → `sprachmodell_dienst`) nicht als neu.

**Prüfstände** laufen weiter ohne Grafikkarte und ohne Sprachmodell; die
Attrappe kann jetzt auch llama-server. Neu: `pult_handy_test.py`,
`hilfetext_silas_test.py`, `teile_netz_test.py`,
`update_anzeigen_test.sh`, `update_satz_test.mjs`,
`vorrat_nachziehen_test.py`, `symbol_test.py`, `sprachmodell_test.py`,
`dienst_llama_test.sh`, `llama_einrichten_test.py`,
`fenster_wurzel_test.sh`, `wheels_sperre_test.py`,
`update_zip_link_test.py`, `lizenzen_zip_test.py`; erweitert:
`updater_test.sh` (ZIP mit
festem Namen, unausgepackt auf dem Stick, ZIP mit `../`),
`einspielweg_test.sh` (der
llama-Schritt von jeder Startfassung aus, ausdrücklich von v0.5.1),
`tonknopf_test.mjs`,
`fussleiste_test.mjs`, `floskeln_test.py`, `online_test.sh`,
`gesundheit_pult_test.sh`, `pultschutz_test.py`, `aufnahme_test.py`,
`pruefprotokoll_test.py`, `betriebslage_test.py`, `pult_test.mjs`.

### Nachtrag 29.10.2026: vor dem Tag

**Ein fehlendes Sprachmodell rollt das Update nicht mehr zurück.** Beim
Sprung von 0.5.1 läuft der Selbsttest immer mit (teile.json ist neu).
Er zählte „kein Sprachmodell-Server antwortet“ als Fehler, und das
Update sprang zurück, bevor der llama-Schritt kam — ein Rechner mit
kaputtem Ollama blieb so ohne jede Übersetzung. Beim Update meldet der
Selbsttest das jetzt nur (`selbsttest.py --sprachmodell-nur-melden`);
von Hand bleibt er streng. Prüfstand: `update_ohne_ollama_test.sh`.

**Keine Zeitgrenze mehr für Units, die ein Update ausführen.**
`devarenu-fenster.service` hatte 120 s, `devarenu-onlineupdate.service`
und `devarenu-update.service` je 900 s, `devarenu-stick@.service` 300 s.
Seit 0.5.2 läuft das Update in Fenster und Knopf als root und mit dem
llama-Schritt bis zu 50 Minuten; systemd hätte es mittendrin beendet,
ohne Rücksprung. Jetzt `TimeoutStartSec=infinity`; die Grenzen stehen in
den Schritten selbst. Das Fenster spielt weiter synchron ein: solange
das Update läuft, startet der Timer den Dienst nicht erneut, und niemand
trennt das WLAN oder schaltet ab. Die Units kommen mit dem Update selbst
(aktualisierung.sh schreibt sie neu), auch beim Sprung von 0.5.1.
Prüfstände: `update_zeitgrenzen_test.sh` (echtes systemd, Benutzer-Units),
`update_handlauf_test.sh`.

**Das Update sagt am Ende, ob übersetzt wird:** „Übersetzung: bereit
über llama-server“, „… über Ollama“ oder rot „Übersetzung: NICHT bereit
– <Grund>“. Beim Sprung von 0.5.1 steht die Zeile am Ende der
Update-Logik, ein paar Zeilen über „Alles bereit“ (das schreibt noch der
alte Kern); ab dem nächsten Update direkt davor.

### Aus dem Handytest am 28.10.2026

- **Pult auf Englisch:** Platzhalter, `title` und `aria-label` blieben
  deutsch, darunter der Platzhalter „Predigt über Vergebung …“ im Feld
  „Topic and Bible passages“, „Netzname“, „Passwort“ und der Titel des
  QR-Knopfs. Sie stehen jetzt in der Texttabelle (`data-tp`, `data-tt`,
  `data-ta`) und folgen der Sprache des Pults.
- **Einrichtung → Update am Handy** war breiter als der Bildschirm: Der
  Link auf Devarenu-Update.zip brach in Chromium (Samsung, Chrome)
  nirgends um. Die Seite war dadurch 577 px breit, die untere Leiste
  verrutschte. Der Link bricht jetzt am Element selbst um, ebenso die
  Adresse des Fehlerberichts unter „Fehler melden“, die dieselbe
  Bauart hat. Firefox bricht nach jedem „/“ um und zeigte den Fehler
  nicht.
- **Hörerseite:** Die Zeile „Gottesdienst · Service · Богослужение ·
  مراسم عبادت“ auf der Startseite hatte keine Umbruchstelle (auf
  360 px in Firefox zu breit, bei 150 % Schrift überall). Die untere
  Leiste lief russisch bei 150 % Schrift über den Rand, „Язык“ war
  angeschnitten. Passt eine Beschriftung nicht in fünf Spalten, geht
  die Leiste jetzt auf zwei Reihen, statt Wörter abzuschneiden; russisch
  geschieht das auch auf 320 px bei normaler Schrift.

Neu: `seitenbreite_test.py`. Jede Ansicht und Unterseite des Pults und
der Hörerseite wird auf DE und EN bei 360 und 390 px gerendert, dazu
russisch mit 150 % Schrift. Die Seiten laufen in einem echten Firefox
und in Chromium, dem Electron vom Arbeitsrechner, beide ohne
Grafikkarte. Geprüft wird, dass `scrollWidth` die Fensterbreite nicht
übersteigt und die untere Leiste ganz zu sehen ist; gegen den Stand
davor waren 40 Fälle rot. Ebenfalls neu: `pult_attribute_test.mjs`.

---

## 0.5.1 — Keine Zielsprache geht mehr verloren

*11.10.2026.*

### Für alle

**Die Sprachwahl am Pult behält alle Zielsprachen.** Bis 0.5.0 konnte
eine Zielsprache still wegfallen, wenn die Sprache des Predigers
umgestellt wurde: Deutsch → Englisch, Russisch, Persisch; dann
Predigtsprache Russisch und Deutsch als Ziel angehakt; zurück auf
Deutsch — und Russisch lief nicht mehr, die Zuhörer auf Russisch waren
getrennt. Jetzt bleibt eine Zielsprache gewählt, auch während sie
selbst gesprochen wird; sie läuft in der Zeit nur nicht als
Übersetzung.

**Die gesprochene Sprache steht mit in der Liste**, fest angehakt und
mit dem Zusatz *Original, ohne Übersetzung*. Wird sie umgestellt,
bleibt die bisherige angehakt und wird ab dann übersetzt; kein Haken
springt, nur der Zusatz wandert. Rostock: gesprochen Deutsch, Ziele
Englisch, Russisch, Persisch; umgestellt auf Russisch ist Deutsch
angehakt (Russisch nach Deutsch), Englisch und Persisch bleiben;
zurück auf Deutsch ist Russisch angehakt. Wer bisher zuhörte, wird
beim Umstellen nicht mehr getrennt. Danach lässt sich jede Sprache
außer der gesprochenen wie gewohnt abwählen — auch nach einem
Gastprediger dessen Sprache, die sonst angehakt bleibt und Rechenzeit
kostet.

**Englisches Datenschutz-Fenster:** hinter „Full version“ fehlte ein
Punkt, es las sich „Full version It is kept on this computer …“.
Ebenso auf Deutsch, Russisch und Persisch. Der Text ist weiter ein
Entwurf vor Freigabe.

**Das Schreibtischsymbol macht den Dienst nicht mehr kaputt.** Bis
0.5.0 beendete ein Doppelklick den laufenden Dienst, und systemd
startete ihn danach alle zehn Sekunden neu, jedes Mal mit der
Spracherkennung im Grafikspeicher. Jetzt sieht das Symbol zuerst nach:
Läuft Devarenu schon mit Ton, startet es nichts und zeigt die Adressen.
Läuft es ohne Ton, hält es den Dienst nach Rückfrage (Passwort des
Rechners) für diese Sitzung an und startet Devarenu im Fenster. Kurz
nach dem Einschalten wartet es, bis der Dienst fertig geladen hat.

**Unter Einrichtung steht, was am Rechner passiert**, für alle, die
nicht davorsitzen: ob der Autostart an ist und der Dienst läuft
(*Autostart*), was das Schreibtischsymbol zuletzt getan hat, ob der
Rechner zum letzten Wartungsfenster aufgewacht ist und warum ein
Update gescheitert ist, und wann er das nächste Mal von selbst
aufwacht (*Update*).

**Das Pult wechselt zwischen DE und EN jetzt vollständig.** Bisher
blieben dabei Sprachwahl, Update, Autostart, Aufnahmen und der Stand
unter WLAN in der alten Sprache stehen, bis man die Seite neu öffnete.

**Deutsch als Übersetzung kommt mit Stimme.** Wird eine andere Sprache
als Deutsch gepredigt und Deutsch übersetzt, wird die deutsche Stimme
jetzt nachgeladen. Bisher kam Deutsch dann nur als Text — seit 0.2.6.

### Für die Technik

* **Zielwahl.** Die Kachel der gesprochenen Sprache war ausgeblendet,
  und `sprachenSetzen()` schickte nur die sichtbaren angehakten
  Kacheln. Jetzt gehen dazu die Ziele aus dem letzten
  `/api/sprachen` mit, deren Kachel gerade nicht zu sehen ist;
  Reihenfolge wie bisher, Neues hinten an. `Lauf.sprachen` lässt die
  Quelle heraus, wenn sie zugleich unter den Zielen steht, die
  Hörerseite sieht sie einmal, als Original, und der Glossar-Hinweis
  gilt ihr erst, wenn sie übersetzt wird.
* **Originalkachel und Quellwechsel.** Die gesprochene Sprache hat
  wieder eine Kachel, an ihrem Platz in der Liste: angehakt, Klasse
  `an original`, Zusatz `original_tag` (de/en). Gesperrt über
  `onclick="return false"` statt `disabled`, damit der Haken nicht grau
  aussieht. Die Regel „die bisherige Quelle bleibt Ziel“ sitzt in
  `Lauf.sprachen_setzen()`: wechselt die Quelle, kommt die alte an die
  Ziele, falls sie dort fehlt, mit einer Zeile im Journal. Damit gilt
  sie auch für `/api/sprachwahl` am Pult vorbei und für eine noch
  offene Pult-Seite von 0.5.0. Das Pult schickt die alte Quelle beim
  Wechsel zusätzlich selbst mit, damit es nicht vom Server abhängt.
  Ohne Wechsel bleibt die Zielliste frei, auch für die frühere
  Quelle. Eine `zustand.json` von 0.5.0 gilt unverwandelt. Unverändert:
  Versuchssprachen-Schalter (die alte Quelle kommt nach seinem Filter
  dazu; eine Versuchssprache kann heute nie Quelle gewesen sein, Twi
  steht in `NUR_ZIEL`), `NUR_ZIEL` (abgelehnte Quelle heißt kein
  Wechsel),
  Trennen der Hörer abgewählter Sprachen, Hörerseite, Zählung der
  Grafikwacht. Prüfstand `zielwahl_test.mjs`: Rostock hin und zurück,
  Originalkachel nicht klickbar, frühere Quelle abwählen,
  Versuchssprache und `NUR_ZIEL`, die Pult-Fälle je gegen einen
  nachgebauten Server mit und ohne die Regel, dazu der echte Server am
  Pult vorbei (Kopie, `--nur-text`); gegen den ersten Commit von 0.5.1
  48 Fehler. `sprachen_test.py`, Abschnitt 5.
* **Grafikwacht** zählt die laufenden Zielsprachen
  (`len(lauf.sprachen) - 1`) statt `len(lauf.ziele)` — sonst stünde
  die Quelle, wenn sie unter den Zielen steht, als vierte Zielsprache
  in der Tageszeile. Ebenso die Zeile `Sprachen: …` im Journal.
* **Datenschutz.** `datenschutz.py`, Stufe 1: der Linktext (`mehr`)
  endet in allen vier Sprachen mit einem Punkt. Inhalt unverändert
  (`datenschutz_test.py`).
* **Autostart sichtbar (A1).** Neues Modul `betriebslage.py`, nur
  lesend, ohne sudo, jede Abfrage mit drei bis fünf Sekunden Frist;
  fehlt `systemctl` oder eine Datei, entfällt die Zeile. Neue
  Unterseite *Einrichtung → Autostart*: eingerichtet, eingeschaltet,
  aktiv, `NRestarts` (aus einem `systemctl show`), ob der Server als
  Dienst oder aus der Sitzung läuft (an der cgroup), und die letzten
  zehn Zeilen von `start-protokoll.txt`. Endpunkt `/api/betriebslage`,
  gerufen erst beim Öffnen der Seite, zehn Sekunden zwischengespeichert.
  Systemcheck: „nicht eingerichtet“, „Autostart ist aus“ und
  „eingeschaltet, läuft aber nicht“ sind getrennte Sätze (Kennung
  weiter `dienst_devarenu` bzw. `dienst_devarenu_tot`), neu
  `dienst_neustarts` ab drei Neustarts. In den Briefkasten geht
  davon nichts — der Systemcheck legt seit 0.4.2 nichts mehr hinein.
* **Update-Lage (A2).** Unter *Einrichtung → Update* der Satz des
  Updaters vollständig und mit Umbruch, darunter das letzte
  Wartungsfenster: aufgewacht ja/nein/unbekannt (aus
  `journalctl --list-boots`, der Marke `autoupdate-<Fenster>` in der
  Ablage oder dem letzten Lauf des Fenster-Timers), Internet, Ziel,
  Ergebnis und bei Fehlschlag der Grund — aus dem Journal von
  `devarenu-fenster.service`, wenn der Benutzer es lesen darf (Gruppe
  adm, wheel oder systemd-journal), sonst „unbekannt“. Protokollzeilen
  gehen durch `schwaerzen()`: WLAN-Passwort, ntfy-Thema, Betreuer,
  Kontakt, Mailadressen, Adressen mit http und Heimatordner fallen
  heraus.
* **Wecker (A3).** Das nächste Aufwachen aus
  `/sys/class/rtc/rtc0/wakealarm` (für alle lesbar), daneben das
  geplante aus `wartungsfenster.py`.
* **`start.sh` (B4).** Fünf Zweige statt `fuser -k`: kein Dienst →
  wie bisher; Dienst lädt → bis zu 180 s warten; Dienst mit Ton
  (`audio_quelle` in `/api/zustand` höchstens 10 s alt; der Block kommt
  auch bei Stille) → nichts starten; ohne Ton oder nicht feststellbar →
  `sudo systemctl stop devarenu`, warten bis Port, Hauptprozess und
  Grafikspeicher (`nvidia-smi`) frei sind, dann starten; scheitert das
  Anhalten, startet nichts. Beendet werden nur noch Reste früherer
  Sitzungen, nie der Dienst (Hauptprozess oder seine cgroup). Jeder
  Lauf schreibt eine Zeile nach `start-protokoll.txt` (in
  `.gitignore`). Prüfstand `startskript_test.sh` (alle Zweige, beide
  Symbole; mit dem `start.sh` von 0.5.0 35 Fehler).
* **„Port belegt“ (B5).** `starten_auf()` wirft `PortBelegt`, `main()`
  erkennt es und gibt den vorgesehenen Hinweis samt Rückgabe 1 statt
  eines Tracebacks (`portbelegt_test.py`).
* Neue Prüfstände: `betriebslage_test.py` (mit nachgebautem
  `systemctl show` und `journalctl` in `pruefstand/attrappen`),
  `betriebsanzeige_test.mjs`, `startskript_test.sh`,
  `portbelegt_test.py`.
* Der Einspielweg prüft jetzt von neun Startfassungen aus, `v0.3.7`
  bis `v0.5.0`.
* **Pult DE/EN.** `uiSprache()` zeichnete nur die `data-t`-Felder neu.
  Jetzt holt es auch Sprachwahl, Update, WLAN-Stand und Aufnahmen neu,
  bei offener Unterseite *Update* oder *Autostart* auch deren Lage;
  ebenso der Reiterwechsel nach *Einrichtung*
  (`zielwahl_test.mjs` Block 7, `betriebsanzeige_test.mjs`).
* **Stimme der früheren Quelle.** `Werk.stimme_nachladen()` fragte
  `stimmen_finden()` mit der Quelle vom Start und übersprang sie
  deshalb: nach dem Wechsel de → ru blieb de ohne Stimme, obwohl
  thorsten auf der Platte lag (seit 0.2.6). Jetzt zählt die Quelle,
  die gerade gilt.
* **Startausgabe.** „Ohne Stimme, nur Text“ nannte immer die
  Predigtsprache mit (`ohne_stimme()` lässt sie aus). Die Zustandszeile
  nennt die Quelle nicht mehr als Ziel und den Schwellenmodus so, wie
  der Server ihn setzt: aus, automatisch oder fest mit Wert — seit
  0.4.1 stand bei „aus“ fälschlich „mitlaufend“. Der Kopf des
  Messprotokolls nennt nur die Ziele, die übersetzt werden.
  Prüfstand `systemcheck_start_test.py`: der echte Server mit Quelle
  unter den Zielen, ohne Mikrofon und ohne Dienst.

---

## 0.5.0 — Sprachen und Stimmen

*07.10.2026.*

### Für alle

**Ukrainisch ist geprüft.** Ein ukrainischer Muttersprachler hat die
Fachbegriffe durchgesehen. Ukrainisch spricht jetzt mit einer neuen
Stimme (*Mykyta*), und Bibelstellen kommen in der Zählung der
Ohienko-Bibel.

**Twi (Asante) liegt bereit, aber hinter einem Schalter.** Mit Stimme,
nur als Sprache der Übersetzung (nicht als Sprache des Predigers).
Das Sprachmodell schreibt Twi bisher so schlecht, dass es für den
Gottesdienst nicht taugt; darum erscheint Twi weder am Pult noch auf
dem Handy, solange unter *Einrichtung → Fehlersuche → Erweitert* der
Schalter **„Versuchssprachen“** aus ist (Vorgabe). Twi wartet auf ein
Übersetzungsmodell, das Twi kann: gemma4:26b wäre besser, passt aber
neben Whisper nicht in 16 GB Grafikspeicher.

**Arabisch spricht wieder**, mit der Stimme *Miro*. Weiterhin
ungeprüft.

**Ungeprüfte Sprachen sagen es in ihrer eigenen Sprache** — und bitten
um Hilfe: wer die Sprache spricht, meldet sich über „Rückmeldung“.

**Datenschutz unter „Mehr“.** Ganz unten, klein neben „Schließen“:
was mit Ton und Text geschieht. Dazu ein Aushang für den Eingang und
ein Blatt für Gastprediger. **Alles als Entwurf, vor Freigabe durch den
Datenschutzbeauftragten.** Auf dem Handy steht jetzt nicht nur, wenn
eine Aufnahme läuft, sondern auch, wenn der Predigttext zur
Fehlersuche mitgeschrieben wird (Testprotokoll oder Mitschrift).

**Nach einem Update lädt sich die Seite auf dem Handy selbst neu**, und
wer kurz die Verbindung verliert, bekommt den verpassten Text
nachgereicht.

### Für die Technik

* **Ukrainisch** (Teil A). `glossar_v1.2.csv`, aktiv, uk in
  `GEPRUEFT`. 93 Begriffe vom Prüfer (eine Korrektur, ein Hinweis als
  Nebenform); die übrigen Bibelbücher aus Ohienko; von 128
  maschinellen Begriffen waren 30 falsch — Kreuzigung als „Хрещення“
  (Taufe) — und sind durch belegte Formen ersetzt, drei bleiben leer.
  Alles mit Begründung in `werkzeuge/glossar_rueck_uk.py`.
  Vergleichslauf über 1498 Texte: keine andere Sprache ändert sich.
  Stimme `uk_UA-mykyta-high` statt `ukrainian_tts` (Längenfaktor 1,51
  statt 1,03 — nahe am Höchsttempo). і ї є ґ und alle drei
  Apostroph-Formen belegt (`stimmzeichen_test.py`). Bibelstellen:
  Ohienko zählt die Psalmen hebräisch und Joel/Maleachi englisch —
  belegt an der Ausgabe der Bibelgesellschaft, nicht an der
  umnummerierten getbible-Datei. `pruefung/fallstricke_uk.csv`.
  Vorbereitet, nicht umgestellt: die alte Stimme `ukrainian_tts` mit
  dem Sprecher *mykyta* — eine Zeile in `config.py` (bei `STIMMEN`).
  Neu dafür `config.STIMM_SPRECHER` (wer in einer Mehrsprecher-Stimme
  spricht; ohne Eintrag wie bisher Sprecher 0) und
  `server.zeichen_angleichen`: `ukrainian_tts` kennt nur
  Kleinbuchstaben, und Piper ließ jeden Großbuchstaben still weg — bis
  0.4.6 hörte man „аступної“ statt „Наступної“. Für alle ausgelieferten
  Stimmen ändert sich nichts (`sprecherwahl_test.py`).
  Neu `config.FEHLFORMEN`: Formen, die nicht in der Übersetzung stehen
  dürfen, wenn ein bestimmter Glossarbegriff im Abschnitt steht. Erster
  Eintrag: bei „Abendmahl“ keine Вечірня/Вечерня (die Vesper) — so
  übersetzte gemma4:12b F04 fünfmal von fünf —, und kein „Вечерє…“
  (falsch geschrieben). Trifft die Kontrolle, wird einmal mit Hinweis
  neu übersetzt, der die Formen mit ihrem Fall nennt (Instrumental
  nach „перед“: Вечерею Господньою); danach F04 fünfmal von fünf
  „Перед Вечерею Господньою …“. Trifft sie wieder, geht der
  Satz trotzdem hinaus und das Wort ins Journal. Ersetzt wird nie.
  Ohne den Glossarbegriff kein zusätzlicher Aufruf
  (`fehlformen_test.py`).
* **Twi** (Teil B). `NUR_ZIEL`: Whisper kennt Twi nicht. Die Stimme ist
  ein Coqui-Modell, umgewandelt nach ONNX (`werkzeuge/twi_stimme.py`)
  und mit Coqui verglichen: dieselben Zeichennummern, dieselben
  Abtastwerte. Dabei einen Fehler in Coquis Export berichtigt (die
  Rauschwerte kamen nicht an). Läuft über den gewöhnlichen Piper-Weg.
  Längenfaktor 1,66, gestutzt auf 1,6. Neu `config.STIMM_QUELLE`:
  Stimmen, die nicht im Piper-Vorrat liegen. Neu `SCHLEIFE_KAPPEN`:
  gemma läuft auf Twi in Wiederholungsschleifen; sie werden gekappt —
  nur für Twi. Neu `config.VERSUCHSSPRACHEN` (heute nur `tw`) und das
  Feld `versuchssprachen` in `zustand.json`, Vorgabe aus: dann fehlt
  Twi in `/api/sprachen` (`moeglich`), und `/api/sprachwahl` nimmt es
  nicht an. War Twi vor dem Update schon an, bleibt es an; der
  Systemcheck meldet es als Hinweis (`versuchssprache`). Prüfstand
  `versuchssprachen_test.py`.
* **Arabisch** (Teil C). `ar_miro_espeak_V2`, CC BY-NC-ND 4.0. Piper
  lädt die Datei unverändert (sha256 = Veröffentlichung); die
  Vokalzeichen setzt Pipers eingebaute Diakritisierung. Mit Whisper
  zurückgehört 0,98 Übereinstimmung. Längenfaktor 1,00.
* **Hinweis zu ungeprüften Sprachen** (Teil D) in 14 Sprachen,
  maschinell und gekennzeichnet; mit Bitte um Mithilfe, nur wenn es
  eine Rückmeldeadresse gibt.
* **Datenschutz** (Teil E). `DATENSCHUTZ.md` umgebaut: neutrales
  Verzeichnis, Rechtsrahmen für Adventgemeinden (DSVO 2018) und für
  andere Träger (DSGVO). `datenschutz.py` mit Stufe 1 und 2,
  `/datenschutz` vom Gerät, Feld *Kontakt* am Pult, zwei Druckvorlagen,
  eine Zeile auf der QR-Seite. Gespeicherter Predigttext wird ehrlich
  benannt: Stufe 1 nennt „Aufnahme, Protokoll oder Mitschrift der
  Predigt“ (de, en, ru, fa); der Zustand an die Handys trägt neu
  `mitschrift` (Testprotokoll oder Mitschrift im Protokoll), sofort
  beim Umschalten, und Handy wie Pult (*Gottesdienst*) zeigen es wie
  die Aufnahme. Prüfstand `mitschrift_hinweis_test.py`. Die Mitschrift
  im Journal braucht jetzt dieselbe Einwilligung wie das Testprotokoll
  (die sprechende Person wurde gefragt; vom Server geprüft) und
  übersteht wie dieses keinen Neustart — auch ein Rechner, auf dem sie
  vor dem Update an war, startet mit ihr aus. Prüfstand
  `mitschrift_einwilligung_test.py`.
* **Lizenz** (Teil F). Namensschutz als zusätzliche Bedingung nach § 7
  GPLv3 (`COPYING.ZUSATZ`). Der Wechsel auf AGPL ist vorbereitet, nicht
  aktiv.
* **Robustheit** (Teil G). Die Seite kennt ihre Fassung und lädt sich
  bei Abweichung einmal neu, mit Schutz gegen die Schleife.
  Nachgereichter Text nach einem Abbruch (`seit`, `lauf`), ohne Ton,
  ohne Doppel. Der 90-Prozent-Hinweis zur Grafikkarte fällt auf dem
  Entwicklungsrechner weg.
* **Kleinigkeiten** (Teil H). Bildschirmtest am Fold 7 eingetragen;
  das Protokoll sagt, woher „aus“ kommt; der Vorführmodus räumt beim
  Schließen des Fensters nachweislich auf.
* Neue Prüfstände: `sprachen_test.py`, `stimmzeichen_test.py`,
  `datenschutz_test.py`, `nachholen_test.py`, `fassung_test.mjs`,
  `hinweisband_test.mjs`. Der Einspielweg prüft jetzt von acht
  Startfassungen aus, `v0.3.7` bis `v0.4.6`.

---

## 0.4.6 — Der Bildschirm bleibt an

*04.10.2026.*

### Für alle

**Die Seite hält den Bildschirm selbst an.** Bis 0.4.5 stand dort nur
„Bildschirm anlassen, sonst stoppt die Wiedergabe" — und wer das Handy
hinlegte, verlor nach 30 Sekunden den Ton. Jetzt bleibt der Bildschirm
an, sobald man die Seite einmal berührt hat, auch wer nur mitliest und
nie „Zuhören" drückt. Unter **Mehr** lässt es sich mit **„Bildschirm
anlassen"** abschalten; die Wahl merkt sich das Handy.

**Auf dem iPhone ist das noch nicht erprobt.** Wer dort Probleme hat,
schaltet es unter *Mehr* aus und lässt den Bildschirm von Hand an.

**Nach einem Update kommt sicher die neue Seite.** Bis hierher konnte
ein Handy, das die Seite schon kannte, nach einem Update noch tagelang
die alte zeigen.

### Für die Technik

* **Bildschirm anlassen als Normalfall.** Erst der echte Wake Lock, wo
  es ihn gibt (nur unter https, im Saal also nicht); fehlt er, wird er
  abgelehnt oder geht er verloren, das Video mit stiller Tonspur aus
  0.4.5. Gestartet in der **ersten Geste** — das Dokument horcht im
  Einfang auf `click`, `touchend` und `keydown`, also liegt `play()`
  noch in derselben Geste wie der Tipp auf eine Sprachkachel. Der
  Schalter unter *Mehr* steht im Browser unter `bildschirm`; aus heißt
  Wake Lock freigegeben und kein Video im Dokument.
* **Adresszusätze:** `?versuch=wach` und `?versuch=aus` setzen den
  Schalter. Neu `?versuch=protokoll`: das Protokollkästchen sieht ein
  normaler Zuhörer nicht mehr; der Zusatz wird nicht gemerkt. Mehrere
  gehen zusammen, Leerzeichen und Groß/Klein zählen nicht.
* Der Hinweis „Bildschirm anlassen" kommt nur noch, wenn nichts den
  Bildschirm anhält. „Zurück" hält das Video nicht mehr an.
* **Zwischenspeicher.** Hörerseite, Pult, QR-Seite, Logo und
  Anleitungs-PDFs kommen mit `Cache-Control: no-cache` und einem ETag
  aus dem Inhalt; unverändert antwortet der Server mit 304 ohne
  Inhalt. Vorher: kein `Cache-Control`, aber `Last-Modified` — damit
  durfte ein Browser die Seite heuristisch ein Zehntel ihres Alters
  lang für frisch halten. Mit einem echten Firefox belegt, bevor
  etwas geändert war.
* **Wake Lock robuster.** Geht er bei sichtbarer Seite verloren oder
  lehnt die erneute Anforderung nach der Rückkehr ab, springt das Video
  ein. Vorher wurde das Ergebnis nicht angesehen.
* **Der Entwicklungsrechner** wird erkannt — an der Marke
  `ENTWICKLUNG` (in `.gitignore`, nie auf dem Stick) **und** dem
  privaten Signierschlüssel. Nur dann: keine Fehlerberichte, kein
  Senden über `meldung.sh`, im Systemcheck ein Hinweis statt FEHLT für
  Dienst und Autologin. Eine Bedingung allein bewirkt nichts.
  `entwicklung.py`, Abschnitt in `AUFSTELLEN.md`.
* **Grafikspeicher.** Ein Hinweis, sobald die Tagesspitze 90 Prozent
  erreicht, und einer, sobald `ollama ps` mehr als ein Modell zeigt —
  im Systemcheck und, aus der laufenden Messung, in der
  Störungsansicht, mit einem Satz für Laien. Gemessen: Devarenu
  selbst braucht rund 10,8 GB, gleich ob mit einer oder vier
  Zielsprachen. Die Grafikwacht zählt in „sprachen" nur noch
  Zielsprachen; die neue Spalte `zaehlt` sagt in der Datei selbst,
  welche Zeile wie zählt.
* **Prüfstände räumen auf**, auch wenn sie scheitern
  (`hilfe.wegwerfordner`). Unter `/tmp` lagen über 700 Ordner.
* **Fahrplan nachgezogen:** `joe`, `dmitri` und `denis` sind aus
  `lessac` feinabgestimmt, nur `ljspeech` von Grund auf trainiert —
  das betrifft Englisch und Russisch. Neu darin: ein Versuch mit einer
  arabischen Stimme, das iPhone, und das Löschen der beiden
  herausgenommenen Stimmdateien in Rostock von Hand.
* Im Mehr-Blatt wurde „schwer verständlich" bei 150 Prozent Schrift
  abgeschnitten (seit 0.4.5). Behoben.
* Neue Prüfstände: `zwischenspeicher_test.py`, `aufraeumen_test.py`,
  `entwicklung_test.py`; `wachvideo_test.mjs` neu geschrieben,
  `grafikwacht_test.py` erweitert.

---

## 0.4.5 — Eine Leiste, zwei Stimmen weniger

*04.10.2026.*

### Für alle

**Die Bedienung steht in einer Leiste.** Vorher waren es neun Knöpfe in
drei Reihen; „Zurück" und „Sprache" führten dabei beinahe zum selben
Ziel. Jetzt fünf Einträge nebeneinander:

| | |
|---|---|
| **Ton** | Ton an und aus |
| **Text** | Mitlesen an und aus |
| **Dunkler** | Bildschirm abdunkeln, zwei Stufen, zurück zu hell |
| **Sprache** | eine andere Sprache wählen |
| **Mehr** | alles Übrige |

Unter **Mehr** steht, was seltener gebraucht wird: *verständlich* und
*schwer verständlich*, *Melden*, *Rückmeldung* und *Zurück*. **Keine
Funktion ist weggefallen.** Abdunkeln ist mit einem Tipp erreichbar
geblieben — wer im dunklen Saal sitzt, soll dafür kein Blatt
aufklappen müssen.

**Georgisch und Arabisch haben keine Stimme mehr.** Beide laufen
weiter, aber als reiner Untertitel. Der Grund ist die Lizenz der
Stimmen, nicht ihre Qualität; Einzelheiten unten. Wer die Dateien
schon auf dem Rechner hat, behält sie — gelöscht wird nichts.

### Für die Technik

* **Eine Leiste.** Die Knöpfe unter „Mehr" haben dieselben Kennungen
  wie vorher, also auch dieselben Handler; `rueckmeldungSetzen()` und
  `urteilZeichnen()` sind unverändert. Der Prüfstand
  `pruefstand/fussleiste_test.mjs` zählt alle neun Funktionen einzeln
  nach.
* **Fünf Spalten auf 320 px sind knapp.** Die Beschriftungen sind kurz
  gehalten und brechen nicht um. Russisch hieß „Звук выкл." und
  „Текст выкл." und heißt jetzt „Без звука" und „Без текста". Der
  Abdunkeln-Knopf hat zwei Wörter statt dreier: solange es dunkler
  werden kann „Dunkler", auf der letzten Stufe „Heller".
* **Der Abdunkler ist von 0,82 auf 0,78 zurück.** Eine schwarze Decke
  senkt jede Leuchtdichte auf (1−d), im Kontrastbruch steht aber die
  0,05 im Nenner — das Verhältnis fällt also schneller als die
  Helligkeit. Bei 0,82 lag der Abschnittstext bei **4,33:1** und damit
  unter den 4,5:1 aus WCAG 1.4.3. Bei 0,78 sind es 5,02:1, die
  Zeitstempel 3,08:1. Gerechnet im Prüfstand, nicht geschätzt.
* **Die Decke liegt auch über der Leiste**, und daran ist nichts zu
  machen: `.schirm` hat `z-index:1` und damit einen eigenen
  Stapelkontext. Die bisherigen Regeln dagegen waren wirkungslos — an
  den Bildpunkten nachgemessen wurde die Leiste genauso dunkel wie der
  Rest. Sie sind heraus; dunkel werden soll ohnehin der ganze
  Bildschirm.
* **Versuch `?versuch=wach`.** Wake Lock gibt es im Saal nicht (kein
  sicherer Kontext unter `http://10.0.0.1`), und Handys sperren nach 30
  Sekunden bis 2 Minuten ohne Berührung. Der Versuch hält stattdessen
  ein winziges Video in Schleife — Prinzip wie bei NoSleep.js,
  nachgebaut, nichts kopiert. **Ohne den Adresszusatz ändert sich
  nichts**, und ohne ihn steht auch kein `video` im Dokument.
  Testanleitung in `AUFSTELLEN.md`.
* **Der erste Anlauf dazu war wirkungslos — nachgebessert.** Das Video
  war stumm und 16×16 groß. Auf einem Galaxy Z Fold 7 ging der
  Bildschirm trotzdem nach 30 Sekunden aus, mit und ohne Zusatz. Der
  Grund steht im Quelltext beider Browser-Familien:
  `HTMLVideoElement.cpp` verlangt `HasVideo() && (mSrcStream ||
  HasAudio())`, `video_wake_lock.cc` verlangt `(is_visible_ &&
  is_big_enough) || has_audio` mit `kSizeThreshold = 0.2f` und
  `has_audio = HasAudio() && EffectiveMediaVolume() > 0`. Ein stummes
  Miniaturvideo fällt durch beide. Jetzt: **stille Tonspur** (AAC im
  MP4, Opus im WebM), **nicht stumm** bei Lautstärke 0,01, und
  **bildschirmfüllend** hinter dem Inhalt mit `pointer-events: none`.
  Weiterhin vier Sekunden — `media_content_type.cc` stuft erst über
  fünf Sekunden als `kPersistent` ein. 2507 Byte als MP4 und 3325 Byte
  als WebM, weiterhin als `data:`-URI.
* **Zwei Stimmen heraus.** `ka_GE-natia-medium` ist ausdrücklich nur
  für Privatpersonen freigegeben, Organisationen sind untersagt;
  `ar_JO-kareem-medium` nennt gar keine Lizenz. „Nicht eingeschaltet"
  genügte dafür nicht: beide lagen trotzdem auf jedem Stick, und ein
  Stick wird von Gemeinde zu Gemeinde weitergereicht. Sie sind aus
  `config.STIMMEN` und `teile.json` heraus, 126 MB weniger. Grund und
  Datum in `LIZENZEN.md`, geprüft in
  `pruefstand/stimmlizenz_test.py` — einschließlich dessen, dass
  Rostock (en, ru, fa) unberührt bleibt.
* Neu: `pruefstand/hoererbilder.mjs` rendert die Höransicht bei
  320×568, 390×844 und 390×844 mit 150 Prozent Schrift. Die Bilder
  gehen nach `.tmp/` und nie ins Repo, wie bei `pultbilder.mjs`.
* Neu: `CLAUDE.md` mit den Arbeitsregeln für dieses Repo.

---

## 0.4.4 — Roter Balken behoben, Strom erprobt und verworfen

*04.10.2026.*

### Für alle

**Der rote Balken ist weg.** Auf jedem Handy stand dauerhaft ein roter
Streifen mit einem roten Punkt — und ohne Text. Gemeint war der Hinweis
„Von dieser Predigt wird eine Tonaufnahme gemacht", der nur bei einer
laufenden Aufnahme erscheinen soll. Der Fehler saß in einer einzigen
fehlenden Zeile Gestaltung; Einzelheiten unten.

**Der Bildschirm lässt sich abdunkeln.** Anbleiben muss er, sonst
stoppen manche Handys die Wiedergabe — hell sein muss er nicht. Ein
Knopf unten legt die Seite in zwei Stufen dunkler. Ton und Text laufen
unverändert weiter.

**Zwei Versuche zum Ton bei gesperrtem Handy sind verworfen.** Für
Zuhörer ändert das nichts: eingeschaltet war keiner von beiden. Der
Hinweis „Bildschirm anlassen" bleibt, und dabei bleibt es bis 1.0.

### Ton bei gesperrtem Handy: was versucht wurde und warum es nicht geht

Damit niemand denselben Weg ein zweites Mal geht. Die Untersuchung zu
0.4.2 (Anhang G) hatte vier Gründe gefunden, warum der Ton beim Sperren
aufhört. Zwei davon wurden angegriffen.

**Versuch B, der Stille-Füller** (0.4.2, `?versuch=stille`). Das
`audio`-Element wird zwischen zwei Häppchen leer, und iOS wie Android
behandeln ein leeres Element im Hintergrund als beendet. Also lief bei
leerer Schlange eine Sekunde Stille in Schleife. **Gemessen auf einem
Galaxy Z Fold 7, Firefox Android:** nach zehn bis fünfzehn Sekunden
gesperrt war der Ton weg. Das Tonprotokoll zeigte, woran — ständig
`ended`, auch beim Stille-Füller selbst. Jedes Ende eines Mediums ist
dem Browser ein Anlass, die Tonsitzung abzuräumen, und davon gab es im
Sekundentakt eines.

**Versuch C, der durchgehende Strom** (0.4.4, `?versuch=strom`). Dann
eben ein Medium, das nie endet: ein MP3-Strom je Sprache vom Server,
einmal in der Nutzergeste gestartet, danach kein Quellenwechsel mehr.
Serverseitig funktionierte das vollständig:

* je Koder 0,75 Prozent eines Kerns, fünf Sprachen zusammen 3,7
* Zuschlag auf die Verzögerung 25 bis 60 ms, also im Rauschen
* Auslieferung exakt in Echtzeit, mit `curl` nachgemessen: 60 Sekunden
  Abruf ergeben 59,977 Sekunden Ton; mit drei Sekunden Vorrat 63,164
* lückenlose Rahmenfolge auch in Pausen, zwei Zuhörer auf derselben
  Zeitachse

**Gescheitert ist es am Puffer im Browser**, und zwar dreimal
hintereinander an derselben Stelle:

1. *Aufholen mit einem Sprung* leerte den Puffer. Kreislauf auf dem
   Handy: aufgeholt 4,3 s → Abstand 0,0 → nach zwei bis sechs Sekunden
   `waiting` → Abstand 4,3 bis 5,3 → wieder aufgeholt. Firefox puffert
   nach jedem Leerlauf rund fünf Sekunden neu, und der nächste Sprung
   wirft genau diese fünf Sekunden weg.
2. *Aufholen über das Tempo* (`playbackRate` 1,06 mit erhaltener
   Tonhöhe) baut Abstand nur ab, nie auf. Firefox Android startet ohne
   Vorpuffer; bei Lieferung in Echtzeit kann danach nie einer
   entstehen, und jedes Zögern des WLAN wird zur Lücke.
3. *Vorrat beim Verbinden* (die letzten Sekunden als ganze MP3-Rahmen
   auf einen Schlag, wie bei Icecast) brachte den Puffer zwar zustande
   — aber nicht in der verlangten Größe. **Gefordert sind höchstens
   0,5 Sekunden Abstand.** Gemessen mit `?versuch=strom&ziel=0.5` auf
   dem Galaxy Z Fold 7:

| Browser | Verhalten bei Ziel 0,5 s |
|---|---|
| Chrome Android | läuft bei 0,4 s Abstand regelmäßig leer (`waiting`) und puffert dann **von selbst auf 2 bis 3 s** auf |
| Firefox Android | nimmt sich **6 s Vorrat** und bleibt trotz Tempo 1,06 bei **3 bis 6 s** |

**Der Grund ist grundsätzlich: mit einem gewöhnlichen `audio`-Element
steuert der Browser den Puffer, nicht wir.** Wir können eine Quelle
angeben und das Tempo verstellen; wie viel der Browser vorhält, wann er
nachlädt und wann er von selbst aufpuffert, entscheidet er. Jede
weitere Nachbesserung an diesem Weg wäre ein Ratespiel gegen zwei
verschiedene Browser.

Die Messwerte stehen vollständig in
`messungen/tonstrom_verzoegerung.json`. Was nach 1.0 noch möglich wäre,
steht in `FAHRPLAN-1.0.md` unter „Nach 1.0" — kurz: ein eigener
Abspieler mit Media Source Extensions, der den Puffer selbst führt.

### Für die Technik

* **Der rote Balken.** `client.html` hatte **keine** Regel für das
  Attribut `hidden`. Der Browser setzt dafür `[hidden]{display:none}`
  in seinem eigenen Stilblatt — und jede Regel mit einer Klasse schlägt
  ihn. `.aufnahmehinweis{display:flex}` tat genau das. Behoben mit
  `[hidden]{display:none !important}` (dieselbe Regel steht aus
  demselben Grund im Pult) und damit, dass `aufnahmeHinweis()` die
  Sichtbarkeit am Text entscheidet statt am Schalter: kein Text, kein
  Balken. Geprüft in `pruefstand/hinweisbalken_test.mjs`.
* **Abdunkeln.** Keine Helligkeitsregelung — die kann eine Webseite
  nicht stellen —, sondern eine schwarze Decke über der Seite,
  `pointer-events:none`, zwei Stufen (0,55 und 0,82). Die Fußleiste
  liegt darüber und bleibt heller, sonst findet niemand zurück. Die
  Stufe steht im Browser, ohne Datum. Prüfstand
  `pruefstand/abdunkeln_test.mjs`.
* **Ausgebaut:** `tonstrom.py`, der Endpunkt `/strom/<sprache>.mp3`,
  Koder und Vorrat im Lauf, `?versuch=strom` und `?versuch=stille` in
  `client.html` samt Tonprotokoll, `pruefstand/tonstrom_test.py` und
  `pruefstand/versuch_test.mjs`, das Versuchskapitel in
  `AUFSTELLEN.md`. Ein im Browser gemerkter Versuch hat danach keine
  Wirkung und keinen Fehler.
* Der Systemcheck sagt bei fehlendem MP3-Koder wieder nur das, was
  stimmt: die Predigt wird als WAV aufgenommen.
* **Nicht verwertbar und darum nur hier vermerkt:** die Zielmessung am
  Schreibtisch. Headless Firefox ohne Tonausgabe lässt seine Medienuhr
  mit 0,867 der Echtzeit laufen; der Abstand schließt sich damit nie,
  und die Zielwerte 1, 2, 3 und 4 Sekunden ergaben alle denselben
  mittleren Abstand von 4,5 bis 4,6 Sekunden. Chromium war auf dem
  Entwicklungsrechner nicht vorhanden.

---

## 0.4.3 — Konturen, Stimmen, und ein Versuch mit dem Handy

*04.10.2026.*

### Für alle

**Die Umrisse sind wieder zu sehen.** Knöpfe, Felder, Kacheln und die
Sprachkacheln auf der Zuhörerseite hatten einen Rand von 1,26:1 gegen
Weiß — praktisch unsichtbar. Ein weißer Knopf auf weißem Grund ist
aber nur an seiner Kante als Knopf zu erkennen. Es gibt jetzt zwei
Graus: eines, das trennt (unauffällig, so gewollt), und eines, das
begrenzt (3,6:1). Beim Darüberfahren wird die Kante dunkler statt
heller — vorher verblasste der Knopf beim Hinzeigen.

**Ein Versuch für den Ton bei gesperrtem Handy.** Die Seite sagt
heute „Bildschirm anlassen". Woran es liegt, steht seit 0.4.2
geschrieben; der erste von vier Gründen wird jetzt geprüft: das
Abspielelement wird zwischen zwei Abschnitten leer, und dann räumt
das Handy die Tonsitzung ab. Mit dem Adresszusatz `?versuch=stille`
läuft stattdessen Stille in Schleife, und auf der Seite steht ein
Protokoll, woran es hängen blieb. **Ohne den Zusatz ändert sich
nichts** — der Hinweis bleibt, bis auf echten Geräten gemessen ist.

**Die Grafikkarte schreibt mit.** Solange übersetzt wird, alle 30
Sekunden: wie voll der Speicher wird, wie hoch die Auslastung geht,
und ob das Sprachmodell noch ganz auf der Karte liegt. Das letzte ist
das wichtigste — fällt ein Teil auf die CPU, läuft alles weiter, nur
zehnmal langsamer. Je Tag eine Zeile, zu sehen unter *Einrichtung →
Fehlersuche*.

**Ein Hörprobenpaket für Englisch und Russisch.** Beide laufen mit
einer Stimme, deren Lizenz fraglich ist. Drei Kandidaten je Sprache,
zehn Sätze, blind — die Stimmen heißen A, B und C, und die Zuordnung
wechselt von Satz zu Satz. Wer das Paket bekommt, hört die Stimme und
nicht seine eigene Vermutung.

### Für die Technik

* **Vier Stimmlizenzen geklärt** (`LIZENZEN.md`): Italienisch ist
  CC0, Suaheli erlaubt „non-profit, educational, public benefit",
  Arabisch nennt gar keine, und Georgisch verbietet die Nutzung
  **durch Organisationen** ausdrücklich. Dazu ein Haken, der vorher
  nicht gesehen war: drei der vier lizenzfreien Kandidaten sind aus
  `lessac` feinabgestimmt — also aus genau der Stimme, derer man sich
  entledigen wollte. Nur `en_US-ljspeech-medium` ist von Grund auf
  trainiert.
* **Laptop ans Saalnetz** (`AUFSTELLEN.md`): per Kabel an die
  Fritzbox, feste Adresse, Gateway und DNS leer — dann bleibt das
  Internet des Laptops unberührt. Schritte für Windows und macOS.
* Der Wake-Lock-Zweig der Zuhörerseite trägt jetzt den Kommentar,
  dass er unter `http://10.0.0.1` **nie** läuft: Wake Lock gibt es
  nur im sicheren Kontext. Am Schreibtisch über `localhost` greift
  er, und genau das hat glauben lassen, er helfe im Saal.
* Der Fehlerbericht trägt zwei neue Abschnitte: Grafikkarte und die
  Rückmeldungen der Zuhörer. In beiden steht nichts über Menschen.
* Neu im Prüfstand: `versuch_test.mjs`, `grafikwacht_test.py`, und
  eine Regel, die jede Kante eines Bedienelements auf 3:1 prüft.
  Neu in den Werkzeugen: `werkzeuge/hoerprobe.py`.

---

## 0.4.2 — Alles auf dem Stick, und das Pult sagt, was es meint

*04.10.2026.*

### Für alle

**Ein Rechner ohne Internet bekommt jetzt alles.** `teile.json` steht
im Repo und nennt jede Stimme aus der Konfiguration, die
Spracherkennung und das Sprachmodell mit Größe und Prüfsumme — 61
Teile, 10,5 GB. Ein voller Stick bringt sie mit, ein Update spielt
nach Prüfsumme nach, und `ERSTINSTALLATION.md` hat einen Weg ganz ohne
Leitung, mit der Kontrolle „alle Stimmen da".

Bis dahin lud nur `einrichten.sh` die Stimmen aus dem Netz, der Vorrat
sicherte nur, was zufällig in `voices/` lag, und `teile.json` fehlte,
obwohl das Programm behauptete, sie stehe im Repo.

**Fehlt die Stimme einer eingeschalteten Sprache, steht das am Pult.**
Vorher stand es nur im Journal — eine Gemeinde schaltet Farsi ein, und
am Sonntag kommt Text ohne Ton.

**Die Statuspille ist ein Knopf.** Ein Tipp darauf zeigt, was gerade
nicht stimmt: in einfachen Worten, jeweils mit einem Satz, was zu tun
ist. Die Befehle für die Technik stehen darunter eingeklappt. Neu ist
eine vierte Stufe *Hinweis* (gelb): es läuft, es steht nur etwas
offen.

**Der Briefkasten ist nur noch für den Saal.** „Dienst startet nicht
von selbst" und „keine automatische Anmeldung" standen dort zwischen
den Zuschriften der Zuhörer. Wer drei Wochen dieselben zwei Punkte
wegklickt, klickt die vierte Woche auch die eine Zeile weg, auf die es
ankommt.

**Zwei Knöpfe auf der Hörerseite:** *verständlich* und *schwer
verständlich*, in der gewählten Sprache. Gezählt wird nur, je Sprache
— keine Adresse, keine Kennung, kein Zeitpunkt. Am Pult steht es in
der Zuhörer-Kachel.

**Die Ton-Kachel** hat ein Zahnrad in die Feineinstellung, sagt bei
Stille neutral *still* statt grün *gut*, und im Modus *Aus* nicht mehr
„Mindestlautstärke zu hoch?" — dort gibt es keine.

**Bibelstellen auf Englisch und Russisch** mit Doppelpunkt, auch in
der Vorgabe der Umrechnung: „Joel 2:28", „Ин. 3:16".

### Für die Technik

* `glossar_v1.0.csv`: zwei neue Suchvarianten, „Geist der Weissagung"
  an D009 und „28 Glaubensüberzeugungen" an D034. Vergleichslauf
  gegen v0.4: für en, ru und fa ändert sich nur, was die erste
  bewirkt.
* Neu hinter einem Schalter (**Vorgabe aus**): Thema und Bibelstellen
  gehen auch in den Übersetzungsprompt. Gemessen an 20 Abschnitten
  ändert das bei en 8, bei ru 12 Abschnitte; der deutlichste Treffer
  ist „Prediger", das ohne Einordnung zu „Ecclesiastes" wurde.
* `werkzeuge/hook_einrichten.sh` legt `oeffentlich_pruefen.sh` als
  `pre-push`-Hook an. Ein Push mit Fund bricht ab.
* Der Stick-Knopf „Jetzt einspielen" bleibt ausdrücklich aus dem Saal
  erreichbar — das ist der Update-Weg ab 1.0.
* Gemessen, nichts umgestellt: die Untergrenze der mitlaufenden
  Schwelle (0,0025) liegt bei Leitungston dicht am Median der
  Tonblöcke. Mit 0,001 liefert die Automatik 2664 statt 2576 Wörter
  und schneidet weiter nur 1,7 % der Abschnitte an der Höchstdauer —
  gegen 12,3 % bei *Aus*.
* `.teile-pruefsummen.json` stand nicht in `.gitignore` und nannte
  volle Pfade. Jetzt steht er drin.

---

## 0.4.1 — Das Pult neu geordnet

*03.10.2026.*

### Für alle

**Das Pult hat vier Reiter.** Gottesdienst, Vorbereiten, Aufnahmen,
Einrichtung. Vorher war es eine lange Seite, auf der am Sonntag
gescrollt werden musste; jetzt passt die Startseite auf einen
Handybildschirm. Am Handy stehen die Reiter als feste Leiste unten, am
Laptop als Zeile unter dem Kopf.

**Die Funktion ändert sich nicht.** Jede Bedienung von 0.4.0 ist
weiter erreichbar, jede Prüfung im Server steht unverändert. Was
verschwunden aussieht, ist umgezogen.

**Drei Kacheln sagen in einem Wort, wie es steht:** Ton (*gut*,
*knapp*, *kein Ton*), Zuhörer (Gesamtzahl groß, je Sprache Kürzel und
Zahl) und Thema (*fehlt* oder *gesetzt*). Darunter steht, was zuletzt
erkannt wurde und wie lange es gebraucht hat.

**Rote Meldungen stehen in jedem Reiter.** Wer in der Einrichtung
steht, während der Ton ausfällt, sieht es dort. Gelbe Hinweise genügen
als Punkt am Reiter. Die Statuspille oben rechts — *Läuft*,
*Angehalten*, *Störung* — ist immer zu sehen.

**Farbe hat wieder eine Bedeutung.** Dunkelblau nur noch für die eine
Hauptaktion und den aktiven Reiter, grün/gelb/rot nur für Zustände,
alle übrigen Knöpfe weiß mit grauem Rand. Die sieben Erklärabsätze, die
bisher dauerhaft offen standen, hängen hinter einem „?" — gelöscht ist
keiner.

**Die Mindestlautstärke hat drei ausdrückliche Modi:** *Aus*,
*Automatisch* und *Fest*. Vorgabe für neue Installationen ist *Aus*.
Der Grund kommt aus Rostock: der Helfer stellte die Schwelle jeden
Gottesdienst auf null, weil mit Automatik oder eingemessener Schwelle
mehr Erkennungsfehler kamen. Der Server machte daraus die kleinste
feste Schwelle — sein Wunsch war nirgends gespeichert und beim
nächsten Einmessen weg. Jetzt steht der Modus in `zustand.json` und
übersteht Neustarts. Eine gespeicherte Schwelle von 0,0005 oder
darunter wird beim Update als *Aus* übernommen.

Gemessen an einer Predigt von 21 Minuten: *Aus* lieferte 2743 Wörter,
*Automatisch* 2576, *Fest* mit der eingemessenen Schwelle 1091 — die
verwarf drei Fünftel. Dafür schneidet *Aus* jeden achten Abschnitt an
der Höchstdauer, *Automatisch* nur jeden fünfzigsten.

**„Vielen Dank fürs Zuhören" fällt endlich weg.** Im Filter für
erfundene Sätze fehlte ein Leerzeichen, und genau die Abspannfloskeln,
die Whisper auf Orgel und Gesang erfindet, gingen durch und liefen in
vier Sprachen auf die Handys. Steht die Floskel am Ende eines sonst
echten Abschnitts, wird jetzt nur sie abgeschnitten — „Gott segne
euch." bleibt stehen. „Danke." allein gilt nicht mehr als Floskel: im
Gottesdienst ist das ein normaler Satz.

### Auf der Zuhörerseite

**Der Hinweis „Diese Übersetzung erstellt ein Computer" folgt jetzt
der gewählten Sprache.** Er stand fest auf Deutsch in der Seite — auch
dann, wenn jemand Russisch oder Farsi gewählt hatte, und gerade dieser
Satz richtet sich an jemanden, der kein Deutsch kann. Der zweite,
kürzere Hinweis unter dem Knopf sagte dasselbe noch einmal und ist
weg.

**Der Deko-Streifen unten rechts** schnitt auf schmalen Schirmen in
den Knopf *Zuhören*. Er ist dort jetzt kleiner und bleibt darunter.

### Für die Technik

* Das Pult ist zuerst fürs Handy gebaut (390 px), dann für den Laptop.
  Die feste Leiste rechnet die Fußzone des Geräts ein
  (`viewport-fit=cover`, `env(safe-area-inset-bottom)`) und weicht,
  solange jemand in einem Textfeld tippt.
* Der gewählte Reiter steht im Anker der Adresse (`#gottesdienst`).
  Die Reiter sind Knöpfe mit `role=tab` und `aria-selected` und mit den
  Pfeiltasten bedienbar.
* `color-scheme: light`, damit Chromes erzwungener Dunkelmodus die
  Zustandsfarben nicht umrechnet. Farbige Ränder sitzen auf logischen
  Seiten, damit Farsi das Layout nicht spiegelt. Knöpfe und Reiter sind
  mindestens 44 px hoch. Alle Farbpaare erreichen mindestens 4,6:1.
* Alle Beschriftungen laufen über die Übersetzungstabellen, 199
  Schlüssel in Deutsch und Englisch. „Abbrechen" im
  Einwilligungsdialog und der Erklärtext zum Testprotokoll standen
  bisher in keiner Tabelle.
* `zustand.json` ist in Fassung 4. Ein Gerätewechsel verwirft eine
  feste Schwelle wie bisher, fällt aber auf den zuletzt gewählten Modus
  zurück statt stur auf Automatik.
* Neu im Prüfstand: `pruefstand/pult_test.mjs` (mit
  `pultnachbau.mjs` und `pultbilder.mjs`),
  `pruefstand/floskeln_test.py`, `pruefstand/schwellenmodus_test.py`.
  Neu in den Werkzeugen: `werkzeuge/schwellenmessung.py`.

---

## 0.4.0 — Spanisch und Portugiesisch, und sechs Dinge, die niemand sah

*03.10.2026.*

### Für alle

**Spanisch und Portugiesisch sind freigegeben.** Je ein
Muttersprachler hat die 72 Fachbegriffe durchgesehen und rund 80
weitere beigetragen. Eine Gemeinde wählt sie am Pult unter *Übersetzt
nach*; **in Rostock ändert sich dadurch nichts**, die Zielsprachen
bleiben Englisch, Russisch und Persisch.

**Bibelstellen stehen in der Zählung der Zielsprache.** Die Schlachter
zählt wie der hebräische Text — aus „Joel 3,1" wird englisch „Joel
2:28", aus „Psalm 23" russisch „Псалом 22". Wer mitliest, findet die
Stelle in seiner eigenen Bibel.

**„Jetzt aus dem Netz aktualisieren"** als Knopf am Pult, unter
*Einrichtung*. Nur am Gemeinde-PC selbst, nie während einer laufenden
Übersetzung.

**Aufnahmen lassen sich von Hand löschen**, je Aufnahme, mit einer
Rückfrage, die den Dateinamen nennt.

**Fehlen Thema und Bibelstellen, erinnert das Pult daran** — eine gelbe
Zeile, die nichts aufhält.

**Acht Schreibweisen von Bibelstellen wurden nicht erkannt** und
trotzdem aus dem Thema gelöscht: „1. Kor 13", „1 Mose 1", „5 Mose 6"
und fünf weitere. Behoben.

### Für Techniker

**A — Spanisch und Portugiesisch.** Neuer Glossarstand
`glossar_v0.9.csv`, und er ist der erste, der aktiv wird: bis 0.3.8
zeigte `config.GLOSSAR_CSV` über vier Arbeitsstände hinweg auf `v0.4`.
`werkzeuge/glossar_rueck_es_pt.py` liest die beiden `.docx` mit der
Standardbibliothek und trägt ein: 3 Tabellenkorrekturen, 13
Nebenformen, 18 geänderte Zellen aus den Zusatzlisten, 43 neue Zeilen.
Jede Entscheidung steht als Tabelle im Quelltext.

*Die Falle dabei:* das Glossar wirkt über die **Suchvarianten**, nicht
über die Spalte. `glossar.finde()` sortiert nach Länge; eine neue Zeile
„28 Glaubensüberzeugungen" verdrängt D034 „Glaubensüberzeugungen", und
weil die neue Zeile für Englisch leer ist, fehlt der Begriff im
englischen Prompt. **Neun von 52 Kandidaten hätten das getan.** Sie
sind abgewiesen. `werkzeuge/glossar_vergleich.py` vergleicht nicht die
Datei, sondern das Ergebnis — `glossarzeilen()` über 1444 Texte, dazu
Whisper-Prompt und persische Vokalisierung. en, ru und fa kommen
Zeichen für Zeichen gleich heraus.

**Bibelbuchnamen brauchen keine Einstellung je Gemeinde.** Je zwei
unabhängige Übersetzungen verglichen (es: Reina Valera 1909 gegen
Sagradas Escrituras 1569; pt: Almeida Atualizada gegen Bíblia Livre):
**0 von 66** Namen verschieden. Dabei fielen fünf eigene Fehler auf
(`Nahú`, `Cânticos`, `Abdias`, `Miqueias`, `Filemão`) — berichtigt.
Dazu die **Anrede** als feste Vorgabe (`config.ANREDE`): ustedes/vocês
für die Gemeinde, tú/tu für Gott, wie in Reina-Valera und Almeida.

**I — Vorbereitung am Pult.** `bibelstellen.py` normalisierte beim
Nachschlagen nur die Leerzeichen, nicht die Punkte: in der Tabelle
stand `1.korinther` und `1kor`, gesucht wurde `1.kor`. Beide Seiten
normalisieren jetzt gleich (null Kollisionen über alle Formen aller
Sprachen). Neu erkannt: „Kapitel 3 Vers 16", die langen Buchtitel
(`Offenbarung des Johannes` ergab bis 0.3.8 *Johannes* 14), Umlaute als
ae/oe/ue. Nicht mehr erkannt: Abkürzungen, die gewöhnliche Wörter sind
— „Zum zweiten Mal 2 Lesungen" ergab Maleachi 2, „am 3. Oktober" hätte
Amos 3 ergeben.

**Grundregel: aus dem Thema-Text werden nur anerkannte Treffer
entfernt.** Was nicht erkannt wird, bleibt stehen.

**Der Whisper-Prompt** wurde als „die letzten 700 **Zeichen**" gebaut.
Whisper schneidet bei 223 **Token** ab. Gemessen am Beispiel „Nehemia
baut die Mauer. Nehemia 1-4": alt 258 Token **und der Kopf war weg**,
neu 210 Token mit Kopf. Jetzt gilt eine Rangfolge — Kopf bleibt, dann
weichen die Namen von hinten, der Verlauf zuerst —, gezählt mit dem
Tokenizer des eingesetzten Modells.

`namen_block_b.csv` ist **nicht** neu gebaut: die Bibel-PDF liegt nicht
im Repo und an keiner dokumentierten Stelle. Was fehlt, steht jetzt mit
Zahlen im Modulkommentar von `namen_aus_bibel.py` — 25 von 66 Büchern,
und die Lücke ist keine Absicht: `buch_abkuerzungen()` filtert gegen
die Querverweisspalte und nimmt dabei 76 ausgeschriebene Buchnamen mit,
also gerade Mose, Petrus, Johannes, Daniel und Nehemia.

**J — Löschen.** `aufnahme.loeschen()` behandelt den Namen **nicht als
Pfad**: gesucht wird in der Liste, die `aufnahmen()` ohnehin aufbaut,
auf Gleichheit des Dateinamens. `../../zustand.json` steht in keiner
Liste. Eine laufende Aufnahme ist nicht löschbar (409). Ins Journal
geht nur der Dateiname.

**B — Der Update-Knopf.** Der Server läuft als `devarenu`, das Update
braucht root. Statt einer `sudo`-Regel, die dauerhaft offenstünde, legt
der Server eine Datei in seinem eigenen Ordner an
(`update/online-jetzt`), und `devarenu-onlineupdate.timer` sieht als
root alle 30 Sekunden danach — **kein Parameter, den der Dienst
unterschieben könnte, und kein Befehl, den er wählen kann.** Derselbe
Weg, den der Stick-Knopf seit 0.2.12 geht. Gibt es kein
Wartungs-WLAN, wird die Verbindung benutzt, die gerade steht (ein
Handy-Hotspot); getrennt wird nur, was Devarenu selbst verbunden hat.
Stromausfall mitten im Update wird beim nächsten Start erkannt und als
*abgebrochen* vermerkt.

**K — Zählungen.** `werkzeuge/zaehlung_bauen.py` vergleicht die
Verszahlen je Kapitel aus drei gemeinfreien Übersetzungen und leitet
`zaehlung.json` ab: 4 kB, **nur Zahlen, keine Zeile Bibeltext**.
Umgerechnet wird nur, wo die Regel eindeutig folgt — Psalmenversatz für
die englische Zählung (62 von 150, Versatz ausschließlich 1 oder 2),
Psalmennummer für die Synodalzählung (132), Joel und Maleachi. **Nicht**
umgerechnet: 29 weitere Bücher mit abweichenden Verszahlen, Spannen,
Verse ohne Gegenstück, und Persisch. Live-Lauf mit `gemma4:12b`: 12 von
12 Sätzen richtig. Einen Fall hat erst der Lauf aufgedeckt — das Modell
schrieb „в Псалме 22" statt „Псалом 22", denselben Psalm im
Präpositiv; seitdem prüft `steht_drin()` den Stamm des Buchnamens.

**D — Sicherung.** `sichern.sh` und `zuruecksichern.sh`. Geheimnisse
(WLAN-Passwort, ntfy-Thema, RustDesk-Kennwort) nur verschlüsselt, mit
einer Passphrase, die abgefragt und nirgends gespeichert wird und auch
nicht in der Befehlszeile steht. **Ohne Passphrase sind die Geheimnisse
weg; alles andere lässt sich trotzdem wiederherstellen.** Die Aufnahmen
gehen ausdrücklich nicht mit. Neu: **ERSTINSTALLATION.md**, zehn
Abschnitte von der Kiste bis zur Abnahme, nach jedem eine Kontrolle.

**E — Signierschlüssel.** Dass `schluessel.erlaubt` mehrere Schlüssel
führen kann, stand seit 0.3.1 darin — geprüft wurde es nie. Jetzt
steht es im Prüfstand. *Dabei fiel ein Fehler in der eigenen
Dokumentation auf:* die Adresse vor dem Schlüssel ist ein **Etikett,
keine Bedingung**. `git verify-tag` nimmt ein Tag an, solange der
**Schlüssel** in der Datei steht — auch unter fremder Adresse. Wer
einen Schlüssel sperren will, löscht die **Zeile**.

**F — Lizenzen.** `werkzeuge/stimmlizenzen.py` liest die `MODEL_CARD`
aller 21 Stimmen. Zwei Befunde betreffen Sprachen, die in Rostock
laufen: **Englisch** hängt an den Blizzard-2013-Daten, deren Lizenz die
Nutzung „exclusively for Research Purposes only" gewährt, und
**Russisch** nennt gar keine Lizenz. Entfernt ist nichts; die Tabelle
in `LIZENZEN.md` ist die Grundlage für eine Entscheidung.

**C — Die Testumgebung.** `VM-TESTUMGEBUNG.md`,
`vm_pruefstand.sh`, `testmodus.py`. Der Testmodus greift nur, wenn die
Datei `TESTMODUS` daliegt **und** der Rechner keine NVIDIA-Karte hat.
Die zweite Bedingung ist die eigentliche Sperre: die erste allein wäre
eine Datei, und Dateien wandern — kopierte Ordner, zurückgespielte
Sicherungen, Sticks aus Testverzeichnissen. Dann lief am Sonntag ein
`tiny`-Modell, und am Pult sähe man es nicht: die Übersetzung käme ja,
nur als Unsinn. Fällt `nvidia-smi` aus, gilt „Karte da" — im Zweifel
Betrieb, nicht Test. Liegt die Marke doch auf einem Rechner mit Karte,
sagt der Systemcheck es trotzdem.

Die ehrliche Liste, **was die VM nicht prüft**, steht in
`VM-TESTUMGEBUNG.md` zuerst und nicht zuletzt: NVIDIA-Treiber,
Übersetzungsqualität, Ton, Wayland-Sitzung, BIOS-Wecker, Handys im
Saal, Hardware-Untergrenze. „Grün auf der VM" heißt nicht „grün im
Saal".

**G — Der Fahrplan.** `FAHRPLAN-1.0.md` ist neu geschnitten: **sieben
Blocker** (Update-Weg mehrfach ohne Eingriff, VM-Testumgebung,
Signierschlüssel gesichert plus zweiter, der Update-Knopf im Feld,
Erstinstallation von Fremden durchgespielt, Lizenzen der Bausteine
entschieden, Datenschutz abgenommen), **sechs Sollte** (freigegebene
Sprachen, Qualität im Betrieb, Kaltstart, Netz je Gemeinde, Stick-Weg,
Bus-Faktor) und ein Abschnitt *nicht mehr auf der Liste* — **RustDesk
unter Wayland ist kein Blocker mehr**, der Weg über
RustDesk-Terminal plus TCP-Tunnel trägt, und über ihn geht auch der
neue Update-Knopf.

### Was offen ist

- Der Prüfstand für den Einspielweg auf die jeweils neue Fassung ist
  angefangen und noch rot: der Gesundheitscheck fragt den laufenden
  Dienst über HTTP und trifft dabei den echten statt den der
  Sandbox. Es fehlt eine Attrappe dafür. **Der Weg auf 0.4.0 ist
  damit nicht geprüft.**
- Der Release-Text ist nicht geschrieben.
- `namen_block_b.csv` wartet auf die Bibel-PDF.
- Neun Glossarzeilen warten auf geprüfte Werte für en, ru, fa.
- Das pt-Tempo 1,15 ist im Betrieb nicht bestätigt.
- Zwei Stimmlizenzen sind offen (`en` nur Forschung, `ru` ungenannt).
- `ERSTINSTALLATION.md` hat noch niemand abgearbeitet, der das Projekt
  nicht kennt.

---

## 0.3.8 — die Predigt als MP3, und sechs Meldungen, die logen

*28.09.2026.*

### Für alle

**Die Predigtaufnahme ist jetzt eine MP3.** Sie heißt
`Predigt_03_10_2026.mp3` — mit dem Datum des Tages, an dem sie
angefangen hat. Gibt es den Namen schon, kommt `_2` dahinter, dann
`_3`; überschrieben wird nie. Eine Stunde belegt rund 22 MB statt
bisher 115, sie passt also an eine Mail. Einwilligung, die sieben
Tage und der Abruf nur am Gemeinde-PC bleiben, wie sie waren.

**Die Fehlerberichte lassen sich einschalten, ohne vorher das
Wartungsfenster einzuschalten.** Bisher brach der Befehl mit einer
Meldung über das Autoupdate ab — um das es gar nicht ging.

**Am Pult unter Einrichtung steht jetzt der neueste Update-Stand.**
Auf dem Gemeinderechner stand dort monatelang „Update 0.3.1 ist
fehlgeschlagen", obwohl seitdem mehrere Fassungen sauber eingespielt
worden waren.

**Der Erklärtext zum Testprotokoll erscheint nur noch da, wo es auch
den Schalter dazu gibt.**

### Für Techniker

**MP3: 48 kbit/s, mono, feste Bitrate.** Der Ton kommt mit 16 kHz vom
Mikrofon, mehr als 8 kHz Bandbreite steckt nicht darin. LAME arbeitet
dort im MPEG-2-Modus. 32 kbit/s verschmiert hörbar die Zischlaute,
64 kbit/s kostet ein Drittel mehr Platz für nichts, was bei dieser
Bandbreite noch ankäme. Feste Bitrate, damit sich Größe und Dauer
auseinander ausrechnen lassen.

Geschrieben wird weiter fortlaufend, in einen Koder-Prozess hinein.
Ohne Xing- und ohne ID3-Kopf: die Datei ist damit nichts als eine
Folge von MP3-Rahmen, an jeder Stelle abschneidbar und trotzdem
abspielbar. Fällt der Strom aus, ist alles bis dahin da — das galt
für WAV und gilt weiter.

**Geprüft wird, nicht angenommen.** `ffmpeg` ist seit jeher eine feste
Abhängigkeit, MP3 schreibt es aber nur mit `libmp3lame`, und das ist
eine Übersetzungsoption. `aufnahme.koder_pruefen()` fragt einmal beim
Start: ffmpeg mit libmp3lame, sonst das Programm `lame`, sonst WAV wie
bisher. Die Aufnahme fällt nie aus. Der Systemcheck meldet den dritten
Fall als Hinweis, samt Nachrüstweg ohne Netz
(`pacman -U lame-*.pkg.tar.zst` vom Stick).

Der Altbestand wird nicht umbenannt: `aufnahme.aufnahmen()` listet
`.mp3` und `.wav`, groß wie klein geschrieben, und die Frist läuft
für beide weiter. `/mitschnitt/<name>` liefert den passenden
Medientyp.

**`wartungsfenster.sh --berichte ja` bei ausgeschaltetem Fenster.**
Zwei Stellen waren schuld. Die Sperre in `wartungsfenster.py` fragte
`autoupdate or berichte_senden` ab und gab dazu die Autoupdate-Meldung
aus; sie fragt jetzt nur noch `autoupdate`. Und `einstellung()` setzte
`berichte_senden` bei ausgeschaltetem Fenster stumm auf `False`
zurück — wer den Schalter setzte, bekam ihn kommentarlos aberkannt.
Das gilt jetzt nur noch fürs Autoupdate. Gesendet wird ohnehin nur im
Fenster; der Schalter merkt vor, und die Ausgabe sagt das.

**`rtcwake` als Dienstbenutzer.** `/dev/rtc0` gehört `root:clock 0660`
— von Hand aufgerufen kam `wartungsfenster.sh --einschalten` dort
nicht hinein und zeigte trotzdem den BIOS-Hinweis. Wer dem folgte,
schraubte am falschen Ende. Jetzt drei Wege in dieser Reihenfolge:
geradeaus (als root und für jeden in der Gruppe `clock`), `sudo -n`,
und ein Neustart von `devarenu-fenster-wecker.service`, die als root
genau diesen Wecker stellt. Sitzt jemand am Rechner, darf `sudo` am
Ende nach dem Passwort fragen. Schlägt alles fehl, unterscheidet die
Meldung fehlende Rechte von einem widerspenstigen BIOS und nennt
jeweils die passende Abhilfe.

**`zustand.json`: Zuwachs ist kein Befund.** Der Updater verglich eine
sha256-Summe über die ganze Datei; nach 0.3.4 → 0.3.7 meldete er
darum `FEHLT zustand.json hat sich geändert`, obwohl nichts Schlimmes
passiert war. Verglichen wird jetzt Schlüssel für Schlüssel:

* **neue** Schlüssel sind in Ordnung — `gemeinde` und
  `nutzung_melden` gab es in 0.3.4 noch nicht;
* ein **erstes Füllen** ist in Ordnung — war der Wert `0`, leer oder
  `null` und steht jetzt etwas darin. Genau das ist
  `aufnahme_frist_ab`: `0` heißt „die Frist läuft noch nicht", und der
  erste Start einer Fassung mit Aufnahmefrist trägt den Zeitpunkt ein,
  damit der Altbestand nicht sofort gelöscht wird. **Gewollt**, und
  nur einmal;
* ein **geänderter** Wert, ein **weggefallener** Schlüssel und andere
  Rechte als 600 bleiben ein Befund, mit Namen.

`true`/`false` zählt ausdrücklich nicht als „leer": ein Schalter, der
von selbst umspringt, soll auffallen. Gemerkt wird nur ein Abdruck je
Schlüssel, nie der Wert — in `zustand.json` steht das WLAN-Passwort im
Klartext. **Die Sperre sitzt in `aktualisieren.sh`, der stabilen
Hälfte: sie greift erst beim Update *von* 0.3.8 aus, nicht bei diesem.**

**Der Update-Stand am Pult.** `stand.json` schreibt der Stick-Kern,
`stand-online.json` schreibt `aktualisierung.sh` auf dem Netzweg. Der
Fehlerbericht nahm seit 0.3.5 den jüngeren von beiden, das Pult las
nur den ersten. Die Auswahl steht jetzt einmal, in
`fehlerbericht.juengerer_stand()`, und beide benutzen sie.

**Der Erklärtext zum Testprotokoll** wurde in `pruefprotokollAnzeigen()`
unabhängig von `pruefprotokollreihe` ein- und ausgeblendet. Aus dem
Saal oder über den Tunnel las man drei Zeilen über einen Schalter, den
es auf dieser Seite nicht gab.

**`/run/devarenu/dnsmasq.leases` ist `0640`** statt `0644`. Darin
stehen MAC-Adressen und die Namen, die die Handys von sich aus melden.
`UMask=0137` im systemd-Zusatz; der Ordner bleibt `0755`, darin steht
nur ein Dateiname. `pruefen.sh` prüft die Rechte mit.

**Nebenbei gefunden.** `abschalten_faellig(..., stunden=None)` hieß
zugleich „nicht angegeben" und „Laufzeit unbekannt". Der Prüfstandfall
„Laufzeit unbekannt: keine Behauptung" prüfte dadurch in Wahrheit die
Betriebszeit des Rechners, auf dem er lief — auf einem eben
gestarteten ging er durch, nach einem Tag nicht mehr.

**Prüfstand.** Neue Fälle: Name, Endung, `_2`/`_3` und Größenordnung
der MP3 sowie die Kollision über Endungsgrenzen hinweg
(`aufnahme_test.py`); Berichte-Schalter bei ausgeschaltetem Fenster
und die Gegenprobe fürs Autoupdate, dazu `zustand.json`-Zuwachs gegen
geänderten Wert am echten `aktualisieren.sh` (`online_test.sh`); die
Auswahl des jüngeren Update-Standes (`bericht_test.py`); und eine
statische Prüfung, dass der Erklärtext am Schalter hängt
(`pruefprotokoll_test.py`).

---

## 0.3.7 — GPLv3, und eine Messung, die zweimal gemacht werden musste

*28.09.2026.*

### Für alle

**Devarenu steht jetzt unter GPLv3.** Bis 0.3.6 war es MIT. Der
Grund: Piper, das die Stimmen erzeugt, ist selbst GPL und läuft im
selben Prozess. Für eine Gemeinde ändert sich dadurch nichts — das
Programm bleibt kostenlos und darf weitergegeben werden.

**Persisch spricht Bibelstellen etwas flüssiger.** Der Doppelpunkt
in „۳:۱۶" machte dort eine unnötige Pause.

**Spanisch und Portugiesisch schreiben Bibelstellen wieder mit
Doppelpunkt** — so, wie es in spanischen und portugiesischen Bibeln
üblich ist. In 0.3.6 war das aus einem falschen Grund
zurückgenommen worden.

### Für Techniker

**Die Lizenz.** `COPYING` mit dem GPLv3-Text (Fassung von gnu.org;
inhaltlich dieselbe, die Piper mitliefert — Unterschied nur `http`
gegen `https`). Die MIT-Datei `LICENSE` ist entfernt, `LIESMICH.md`
und `LIZENZEN.md` sind angepasst. Im Quelltext standen keine
MIT-Kopfzeilen. Was bis 0.3.6 unter MIT veröffentlicht wurde, bleibt
unter MIT — das lässt sich nicht rückwirkend ändern, und es steht so
in `LIZENZEN.md`.

**Der Doppelpunkt bei Piper — und warum ich zweimal messen musste.**

Der erste Anlauf verglich `53, 5` gegen `53: 5`, beide **mit**
Leerzeichen, und fand den Doppelpunkt überall teurer: ru +0,33 s,
fa +0,18 s, en +0,06 s.

Nur schreibt das Modell keine Leerzeichen. Es schreibt `53:5`, und
in dieser Form ist der Doppelpunkt etwas ganz anderes:

```
Исаия 53:5   1,68 s        Исаия 53 5    1,68 s
Исаия 53,5   2,12 s        Исаия 53: 5   2,68 s
```

Ohne Leerzeichen behandelt espeak `53:5` wie `53 5` — **gar keine
Pause**. Das Komma macht dort eine. Der erste Anlauf hat also eine
Frage beantwortet, die niemand gestellt hatte.

Zweiter Anlauf, auf den **echten Modellausgaben** aus
`messungen/bibelstellen_trenner.json`:

| Sprache | Sätze | Median | Summe | |
|---|---|---|---|---|
| en | 7 | ±0,00 s | −0,73 s | an der Schwelle |
| ru | 5 | **+0,57 s** | +3,08 s | das Komma **kostet** |
| fa | 4 | **−0,47 s** | −1,79 s | das Komma spart |

Also **nur Persisch**. Bei Russisch wäre es eine Verschlechterung
gewesen — genau das Gegenteil dessen, was der erste Anlauf nahelegte.

Der `SPRECHFORM`-Eintrag ersetzt `Zahl:Zahl` durch `Zahl,Zahl`, ohne
Leerzeichen (mit wäre es langsamer als vorher), und deckt
lateinische, arabisch-indische und persische Ziffern ab. Persische
und lateinische Ziffern verhalten sich identisch, ebenso arabisches
und lateinisches Komma — espeak normalisiert beides, auf die
Millisekunde. Das Muster deckt sie trotzdem alle ab.

Mitgetroffen wird eine Uhrzeit (`18:30`). Auch dort wird der
Doppelpunkt nicht gesprochen, es entstehen keine falschen Wörter —
nur eine andere Pause. Hingenommen. Ein Doppelpunkt nach einem Wort
bleibt unberührt.

**Vergleichslauf** über die acht Sätze je Sprache:

| | Untertitel | Sprechdauer vorher | nachher | |
|---|---|---|---|---|
| de | 8/8 gleich | 29,42 s | 29,42 s | ±0 |
| en | 8/8 gleich | 24,33 s | 24,33 s | ±0 |
| ru | 8/8 gleich | 33,98 s | 33,98 s | ±0 |
| fa | 8/8 gleich | 33,79 s | **32,00 s** | −1,79 s |

Der Untertitel ist in allen vier Sprachen Zeile für Zeile
unverändert — `SPRECHFORM` greift ausschließlich vor Piper.

**Und dieselbe Fehlmessung hatte noch etwas gekostet.** Die
Entscheidung von 0.3.6, es und pt beim Komma zu lassen, beruhte auf
genau demselben Vergleich mit Leerzeichen. Nachgemessen auf den
echten Modellausgaben, mit den gewählten Stimmen:

| Sprache | Stimme | Sätze | Median | Summe |
|---|---|---|---|---|
| es | es_MX-claude-high | 7 | **+0,27 s** | +2,09 s |
| pt | pt_BR-jeff-medium | 7 | **+0,29 s** | +2,10 s |

Das **Komma** ist dort das teurere Zeichen, nicht der Doppelpunkt.
`STELLEN_TRENNER` steht für es und pt wieder auf `:` — die
Schreibweise, die Reina-Valera und Almeida ohnehin verwenden. Die
falsche Begründung ist in `config.py`, in der Messdatei und im
Eintrag zu 0.3.6 richtiggestellt; der alte Absatz bleibt stehen,
damit nachvollziehbar ist, was schiefging.

---

## 0.3.6 — weniger speichern, und aufschreiben, was bleibt

*28.09.2026.*

### Für alle

**Der Rechner merkt sich weniger von den Zuhörern.** Die Liste, wer
wann welche Netzwerkadresse bekommen hat, lag auf der Platte und
jede Aushandlung im Journal — mit Geräteadresse und dem Namen, den
das Handy sich gibt, oft ein Vorname. Jetzt liegt die Liste im
Arbeitsspeicher und ist nach dem Ausschalten weg, und ins Journal
kommt davon nichts mehr.

**Neu: `DATENSCHUTZ.md`** — ein Textbaustein, den eine Gemeinde in
ihre eigene Datenschutzerklärung übernehmen kann, und darunter das
Verzeichnis aller elf Verarbeitungen. Auf der Zuhörerseite und am
Pult steht dazu bewusst nichts.

**Spanisch und Portugiesisch** haben ihre Stimme bekommen. Beide
Sprachen bleiben aus. *(Bibelstellen dort seit 0.3.7 mit
Doppelpunkt.)*

### Für Techniker

**Datensparsamkeit** (`netz_einrichten.sh`): `quiet-dhcp`,
`quiet-dhcp6`, `quiet-ra`, und die Mietliste unter
`/run/devarenu/dnsmasq.leases` statt auf der Platte — `systemd` legt
den Ordner über `RuntimeDirectory` an. **Wirkt erst nach einem
erneuten `sudo bash netz_einrichten.sh`.**

Im Server gehen zwei Zeilen, die eine Zuhöreradresse nannten, jetzt
über `geraetekennung()`: `Geraet a3f1` statt `10.0.0.57`, mit einem
Salz, das mit dem Prozess entsteht und mit ihm verschwindet. Was die
Technik braucht — ein Gerät zwanzigmal oder zwanzig Geräte — steht
weiter da. Die Zugriffsprotokolle von uvicorn waren schon aus
(`log_level="warning"`).

**Piper ist GPLv3, nicht MIT.** In `LIZENZEN.md` stand „MIT"; das war
einmal richtig (`rhasspy/piper`), das installierte Paket ist der
Nachfolger `OHF-voice/piper1-gpl` und trägt die GPL im eigenen
`COPYING`. Benutzt wird es als Python-Modul im selben Prozess — der
Fall, den die GPL streng sieht. Der Sachverhalt, drei Wege und eine
Empfehlung stehen jetzt dort. **An der Lizenz ist nichts geändert.**

**Die Sitzung steht je Rechner in `netz.json`** (`wayland` oder
`x11`, Vorgabe `wayland`). `rechner_einrichten.sh` schreibt danach
die passende Zeile, und der Systemcheck vergleicht gegen diesen Wert
statt gegen eine feste Erwartung — er meldet jetzt auch den Fall,
dass Anmeldung und Lauf zwar zusammenpassen, aber nicht zu dem, was
eingetragen ist. Umgestellt wird nur vor Ort.

**Bibelstellen-Trennzeichen: geprüft und verworfen** — *und in 0.3.7
zurückgenommen, weil die Messung unten falsch war. Der Absatz bleibt
stehen, damit nachvollziehbar ist, was entschieden wurde und warum es
nicht trug.* Gemessen mit
`gemma4:12b`, acht Sätzen, `temperature 0.1`, `seed 7`, ohne jede
Anweisung: en `:` (7/7), fa `:` (4/4), ru gemischt (5× `:`, 2× `,`),
es und pt durchweg `,` — obwohl Reina-Valera und Almeida den
Doppelpunkt setzen.

Die Anweisung für es und pt war gebaut und geprüft: sie wirkt (7/7),
und der Vergleichslauf zeigte **de, en, ru und fa Zeile für Zeile
identisch** (8/8), Trennzeichen unverändert.

Sie ist trotzdem wieder draußen. Der Doppelpunkt geht auch an Piper,
und dort ist er ein **Pausenzeichen**: gemessen **+0,27 bis +0,49 s
je Bibelstelle**. Gesprochen wird er nicht — der Phonemisierer macht
daraus keine Wörter (`…tɾˈes: θˈinko` gegen `…ðˈos pˈuntos`) —, aber
die Pause kostet Zeit, und Zeit ist das, woran die Übersetzung im
Gottesdienst knapp ist. Der Preis: im Untertitel steht ein Komma, wo
eine spanische Bibel einen Doppelpunkt setzt.

Beide Messungen stehen in `messungen/bibelstellen_trenner.json`.

> **Diese Begründung trägt nicht.** Gemessen wurde `53, 5` gegen
> `53: 5`, beide **mit** Leerzeichen — das Modell schreibt aber
> `53:5`, und ohne Leerzeichen kostet der Doppelpunkt gar nichts.
> Nachgemessen in 0.3.7: das *Komma* ist dort das teurere Zeichen.
> Die Anweisung ist seit 0.3.7 wieder da.

**`laengenfaktor.py` reicht `--speaker` durch** und misst jeden
Sprecher einzeln. Damit ist `fr_FR-upmc-medium` geklärt: der alte
Wert 0,447 war Sprecher 0, und dieser Sprecher spricht mit **46
Zeichen je Sekunde** — rund doppelt so schnell wie jede andere Stimme
(siwis 20,7, Sprecher 1 21,3). Das ist keine Rede mehr. Sprecher 1
läge bei 1,091 und wäre brauchbar, lässt sich aber nicht eintragen:
die Tempotabelle kennt nur Stimmnamen, und der Server wählt beim
Sprechen keinen Sprecher. Die Stimme bleibt draußen — jetzt aus
einem gemessenen Grund statt aus einer Vermutung.

**es und pt:** Stimme B aus den Prüfpaketen ist
`es_MX-claude-high` und `pt_BR-jeff-medium` (A/B/C sind die drei
gemessenen Stimmen, nach Faktor sortiert). Für `pt_BR-jeff-medium`
steht das Tempo jetzt auf **1,15 statt der gemessenen 1,366** — der
Prüfer sagt zu schnell, Wörter verschluckt. Wenn Stoppuhr und Ohr
auseinandergehen, gewinnt das Ohr; die Zahl ist eine Entscheidung
und keine Messung und gehört beim nächsten Rücklauf bestätigt.

Dazu **Kommapausen**: Piper 1.7 kennt dafür keine Einstellung —
`SynthesisConfig` hat nur `length_scale`, `noise_*` und `volume`.
Der Satz wird deshalb an den Kommas geteilt, stückweise gesprochen
und mit Stille verbunden, 180 ms für diese eine Stimme. Steht eine
Stimme nicht in `PAUSE_KOMMA_MS`, läuft alles wie bisher.

**Ellen G. White** heißt auf Spanisch „Elena G. de White" (Glossar
D010, nur diese eine Zeile geändert). Gesprochen wird das Initial
nicht: Piper liest ein einzelnes „G." als Buchstaben vor. Dafür gibt
es `SPRECHFORM` — Ersetzungen, die **nur** vor Piper greifen, nicht
im Untertitel. Die vier Glossarbegriffe, die auf den Prüfer warten,
sind unberührt.

**`FAHRPLAN-1.0.md`** hat drei neue Abschnitte: die
Erstinstallation Schritt für Schritt (Punkt 4), was beim Kaltstart
passieren soll und was davon geprüft wird (Punkt 3), und die
Hardware-Untergrenze aus den 26 Messläufen im Repo (Punkt 8) —
Median 1,1 bis 1,4 s Verzögerung, kein Drift, Warteschlange
durchgehend 0. Was unbekannt ist, steht als unbekannt da: auf
welcher Karte die Läufe entstanden, ob der Rückstand über eine
dreiviertel Stunde wächst, wo die Untergrenze liegt.

### Was offen ist

- Russisch schreibt Bibelstellen uneinheitlich (5× Doppelpunkt,
  2× Komma). Das zu vereinheitlichen wäre eine Verbesserung — aber
  eine Änderung am laufenden Betrieb, die niemand verlangt hat.
- Die Lizenzfrage ist dargestellt, nicht entschieden.
- Die Erstinstallation hat noch niemand abgearbeitet, der das
  Projekt nicht kennt.

---

## 0.3.5 — die Ablage war zu, und das Programm sagt jetzt, was es sendet

*28.09.2026.*

### Für alle

**Der Name der Gemeinde steht auf der QR-Seite.** Unter dem Titel als
„Devarenu · <Name>", einzutragen am Pult unter Einrichtung. Leer
lassen heißt: keine Anzeige.

**Ein Schalter „Nutzung an den Entwickler melden".** Gesendet werden
Name der Gemeinde, Fassung und Datum — sonst nichts. Das steht auch am
Pult neben dem Schalter. Vorgabe aus, jederzeit wieder abschaltbar.

**`AUFSTELLEN.md` listet jetzt vollständig auf, was dieser Rechner
nach draußen sendet** — alle vier Wege, mit Inhalt und Schalter. Ohne
Wartungsfenster und ohne `meldung.json` ist die Liste leer. Es gibt
keine verdeckten Übermittlungen.

**Das Spendenkonto wird beim Start geprüft.** Stimmt die Prüfziffer
nicht, steht am Pult und auf der QR-Seite ein Hinweis. Es wird nichts
gelöscht und nichts abgeschaltet.

### Für Techniker

**Die Ablage war zu.** `/var/lib/devarenu/updates` stand auf `710` —
das gibt das Durchgehen der **Gruppe**, und der Ordner gehört
`root:root`. Der Dienstbenutzer ist dort „andere" und bekam nichts;
für ihn war der Ordner so zu wie mit `700`. Er kam damit nicht an
seine eigene Sicherung. Jetzt `711`: hindurchgehen ja, hineinsehen
nein. Gesetzt an einer Stelle (`ablage_rechte()` im Kern), und der
Prüfstand verbietet `700` und `710` auf `$DATEN`/`$ABLAGE`.

Mein Kommentar von 0.3.2 sagte das Richtige („der Dienstbenutzer muss
hindurchgehen können"), die Zahl war falsch.

**`gesundheit.sh --vorher` meldete Erfolg, wenn nichts geschrieben
wurde.** `mkdir` und die Umleitung scheiterten mit „Keine
Berechtigung", die nächste Zeile sagte trotzdem „Befunde vor dem
Update gemerkt", und die Aufrufer hängten ein `|| true` an. Beides ist
weg: ein Schreibfehler ist jetzt ein Fehler, und das Update wird
angehalten. Ohne Grundlinie gilt hinterher jeder vorhandene Befund als
neu — dann rollt ein tadelloses Update zurück.

Dabei fiel eine dritte Stelle derselben Machart auf: `if ! cmd | sed`
prüft den Rückgabewert von **sed**, und sed gelingt immer. Jetzt wird
erst aufgefangen, dann ausgegeben.

**Der Rechtewege-Prüfstand kennt den Elternordner.** Es genügt nicht,
die Rechte einer Datei zu prüfen — jeder Ordner auf dem Weg dorthin
muss durchgehbar sein. Genau daran lag es.

**„Letztes Update" zeigte die Stick-Meldung vom 27.09.**, obwohl
danach zweimal über das Netz eingespielt worden war. `aktualisierung.sh`
schreibt den Stand jetzt selbst nach `update/stand-online.json` — sie
läuft auf beiden Wegen, auch bei einer Überbrückung von Hand. In eine
eigene Datei, weil `update/stand.json` zugleich die Verständigung
zwischen Stick-Kern und Pult ist. `pruefen.sh` und der Fehlerbericht
zeigen den jüngeren der beiden.

**`spendenkonto.py`**: mod 97 nach ISO 13616, ohne Ländertabelle —
eine Tabelle im Repo wäre eine Liste, die veraltet. Bei einem Fehler
geht eine Meldung hinaus, **aber nur, wenn auf diesem Rechner ein
Kanal eingerichtet ist**. Es steht kein Meldeziel im Code; der
Prüfstand sieht nach.

**`LIESMICH.md`** hat einen Abschnitt „Spenden und offizielle
Fassung": ein Spendenkonto, der Fingerabdruck des Signierschlüssels
(`SHA256:EklvDQh9QDDh7a5z9PhdUKXTcH0N+4aNcycsFYQnu+Q`, derselbe wie in
`schluessel.erlaubt`), und die Bitte, veränderte Fassungen nicht unter
dem Namen Devarenu weiterzugeben.

---

## 0.3.4 — der Auszug gehört root, und das Update sah nicht hinein

*28.09.2026. Eine Fassung für genau einen Fehler — und für die
Fehlerart dahinter.*

### Für alle

0.3.3 ließ sich nicht einspielen. Das Update brach ab mit „v0.3.3
bringt keine aktualisierung.sh mit" und änderte **nichts** — der
Rechner blieb heil auf 0.3.2. Die Datei lag sehr wohl im Tag; das
Update durfte nur nicht hinsehen.

### Für Techniker

`aktualisieren.sh` legt den Auszug als `root` mit `700` an — mit
gutem Grund: darin liegt Code, der gleich ausgeführt wird, und
zwischen Prüfen und Ausführen soll ihn niemand tauschen können.
Zwei Zeilen weiter prüfte ein blankes `[ -f "$AUSZUG/…" ]`, ob die
Logik darin liegt. Das lief als Dienstbenutzer und fand nichts.

**„Nichts gefunden" und „darf nicht hineinsehen" sehen gleich aus.**
Deshalb zeigte die Meldung in die falsche Richtung — man sucht im
Tag statt in den Rechten. Jetzt `als_wurzel test -f`.

**Dieselbe Fehlerart ein zweites Mal, an anderer Stelle.** Die
Sicherung gehörte ebenfalls `root` mit `700`, und `gesundheit.sh
--vorher` schreibt seine Grundlinie hinein — als Dienstbenutzer. Der
Schreibversuch scheiterte still (der Aufrufer hängt `|| true` an).
Ohne Grundlinie zählt hinterher **jeder** vorhandene Befund als neu,
und ein tadelloses Update wäre zurückgerollt worden. Das betraf auch
den Stick-Weg, seit es die Sicherung gibt.

Die Sicherung gehört jetzt dem Dienstbenutzer. Sie enthält eine Kopie
von `zustand.json` samt WLAN-Passwort — aber das Original gehört ihm
ohnehin, mit denselben `600`. Der Wurzel zu geben schützte nichts und
kostete die Grundlinie. Der Auszug bleibt `root`-`700`: dort liegt
ausführbarer Code, das ist etwas anderes.

**Die Fehlerart steht jetzt im Prüfstand**, nicht nur die zwei Fälle.
`pruefstand/rechtewege_test.py` liest die Skripte: wo ein Pfad auf
`700` oder `root:root` gesetzt wird, muss jeder spätere Zugriff
darauf durch `als_wurzel` oder `sudo` gehen. Ob ein Skript selbst
Wurzelrechte hat, sagt es an seinen Hilfsfunktionen — wer
`als_wurzel` definiert, muss fragen und hat also keine; wer
`als_benutzer` definiert, ist die Wurzel und steigt herab.

Dazu ein Laufzeitfall in `online_test.sh` mit einer `sudo`-Attrappe,
die Rechte wirklich simuliert: was durch sie läuft, darf in den
Ordner sehen, was daran vorbeigeht, nicht. **Und die `id`-Attrappe
musste dafür weg** — sie meldet `id -u` als `0`, `als_wurzel` nimmt
dann den Wurzel-Zweig, ruft `sudo` nie auf, und der Ordner gehört dem
Prüfbenutzer. Genau so ist der Fehler durch alle bisherigen Läufe
gekommen. Beide Fälle wurden gegen den alten Code geprüft: rot.

---

## 0.3.3 — der Rechner hält sich selbst auf Stand

*28.09.2026.*

### Für alle

**Der Rechner kann sich donnerstags von selbst aktualisieren.** Im
Wartungsfenster, ohne dass jemand dabei ist — und er meldet danach
aufs Handy, was er getan hat. **Vorgabe ist aus.**

Geht dabei etwas schief, **holt er den alten Stand selbst zurück**:
Code, Dienste, Einstellungen. Ohne diesen Rückweg gäbe es den
Schalter nicht.

**Am Pult steht nur noch, was heute jemanden angeht.** Wer sonntags
den Ton fährt, bekommt keine Meldungen mehr über Reparaturvorräte und
Dienstvorlagen. Die liegen jetzt unter Einrichtung im eingeklappten
Abschnitt „Wartung" — und vollständig in `bash pruefen.sh`.

**Spricht jemand in einer anderen Sprache als eingestellt, fällt das
auf.** Am Pult erscheint eine gelbe Zeile. Umgeschaltet wird nichts
von selbst.

**„Mobile Daten ausschalten" ist aus der Anleitung verschwunden** — in
allen vier Sprachen. Mit neuem und älterem iPhone und einem Samsung
geprüft: kein Anmeldefenster, die Seite lädt, der Ton läuft durch.

### Für Techniker

**Der Online-Weg lief in 0.3.2 gar nicht.** `aktualisierung.sh`
verlangte `DEV_SICHERUNG` mit `${...:?fehlt}`, `aktualisieren.sh`
übergab es nicht — das Skript brach ab, bevor es vorspulte. Ohne
Schaden, aber auch ohne Update. Der Prüfstand sah es nicht: er rief
eine **Attrappe** statt der echten Datei auf. Jetzt läuft mindestens
ein Fall gegen die echte, und die Sicherung ist keine Pflicht mehr —
fehlt sie, legt `aktualisierung.sh` sie selbst an. Nur deshalb lässt
sich 0.3.3 mit dem Skript aus 0.3.2 überhaupt einspielen.

Zwei weitere Fehler fielen im selben Zug auf, beide nur sichtbar, weil
gegen die echte Datei geprüft wurde:

- `aktualisieren.sh` setzte **keine Gesundheits-Grundlinie**
  (`gesundheit.sh --vorher`). Jeder vorhandene Befund galt danach als
  neu, und ein tadelloses Update wäre zurückgerollt worden.
- `aktualisierung.sh` reichte `DEV_SICHERUNG` und `DEV_VERSION` nicht
  an `gesundheit.sh` weiter. `sudo -H` räumt die Umgebung ab; die
  Grundlinie wurde unter `/tmp` gesucht und nie gefunden. Das betraf
  auch den Stick-Weg.

**Rückweg auf dem Online-Weg**, Schritt für Schritt wie im Kern: Code
auf die alte SHA, venv-Symlink, Units aus der Sicherung,
`zustand.json` und `netz.json` nur, wenn das Update sie verändert hat.
Danach ein Gesundheitscheck — ein Rückweg, der selbst scheitert, darf
nicht als „zurückgerollt" durchgehen.

**Die Unit-Listen kannten das Wartungsfenster nicht.** Gesichert und
zurückgeholt wurden vier Units, seit 0.3.2 gibt es sieben. Ein
Rückfall hätte ein halb zurückgerolltes Fenster hinterlassen. Jetzt
führen Kern, versionierte Logik und Online-Weg dieselbe Liste, und der
Prüfstand vergleicht alle drei.

**`aktualisieren.sh` kennt jetzt `als_benutzer` und `als_wurzel`.** Es
lief bisher als Besitzer und holte sich Privilegiertes mit `sudo`; der
Fenster-Timer ruft es aber als Wurzel auf, und dann lägen root-eigene
Objekte in `.git`.

**Ein abgelöster HEAD hält nicht mehr grundlos an.** Zeigt ein lokaler
Zweig auf genau denselben Commit, wird wieder angehängt — `main`
bevorzugt, keine Datei angefasst, rückgängig mit `git checkout
--detach`. Zeigt keiner darauf, bleibt es beim Abbruch: dort läge
Arbeit, die ein Anhängen verlöre. Gilt in `stick_update.sh`,
`bootstrap.sh` und `aktualisieren.sh`.

**„Ohne Stimme, laufen als Untertitel" gibt es wieder.** Der Hinweis
fehlte seit 0.3.0, weil niemand mehr `stimmen_fehlen()` aufrief. Er
kommt jetzt aus der versionierten Logik über `melden` — damit erreicht
er das Pult auch mit einem älteren Kern. Das tote Feld `stimmen` und
`upd_stimmen` sind entfernt.

**Testprotokoll** (`pruefprotokoll.py`). Je Abschnitt eine Zeile JSON:
Zeitstempel, Ausgangssprache, erkannter Satz, jede Übersetzung, und
die Dauer jedes Schrittes. Gemessen wurde das alles längst — es fehlte
nur jemand, der es aufschreibt. Regeln wie bei der Aufnahme, aber
**ein** Haken statt zwei; der Schalter steht nur im Arbeitsspeicher
und hört beim Neustart von selbst auf.

**Sprachwache** (`sprachwache.py`). `detect_language` auf jedem
vierten tauglichen Segment. Gemessen mit `large-v3-turbo`, float16,
RTX 5080: 76 ms, unabhängig von der Tondauer — gegen 85 ms für ein
`transcribe` über fünf Sekunden. Bei jedem Segment zu prüfen würde den
Whisper-Anteil fast verdoppeln. Drei Bedingungen gegen Fehlalarme:
mindestens drei Sekunden, mindestens 0,8 Wahrscheinlichkeit, dieselbe
fremde Sprache dreimal hintereinander.

Beide hängen in der Segmentschleife und sind bei ausgeschaltetem
Schalter je ein einzelnes `if`. Was darin schiefgeht, wird gefangen —
ein Protokoll, das den Gottesdienst anhält, wäre schlimmer als keins.

**Nach einem gelungenen Autoupdate wird der Reparaturvorrat
nachgezogen**, solange das WLAN steht. Sonst meldete der Systemcheck
nach jedem Update „Der Vorrat gehört zu Fassung X". Scheitert es,
steht das nur in der Rückmeldung.

**Fehlerberichte gehen von selbst hinaus** (`berichtpost.py`). Vier
Anlässe: der Käfer am Pult, ein Dienst, der nicht sauber beendet
wurde, ein FEHLT beim Start, ein fehlgeschlagenes Update. Sie sammeln
sich lokal (`700`/`600`) und gehen im Fenster über denselben Kanal
hinaus; als gesendet gilt einer erst nach der Bestätigung. Inhalt nur
nach der Erlaubnisliste aus `fehlerbericht.py` — hier kommt nichts
dazu. Eigener Schalter, Vorgabe aus.

Text und kein Anhang, nachgesehen in der ntfy-Dokumentation: über 4096
Bytes macht der Server selbst einen Anhang daraus, und Anhänge
verfallen nach drei Stunden. Ein Bericht vom Donnerstagabend wäre
freitags weg.

**Rückmeldung über ntfy** (`meldung.sh`). Das Thema steht in
`meldung.json` mit `600`, in `.gitignore`, und
`oeffentlich_pruefen.sh` sucht nach solchen Adressen in verfolgten
Dateien. Telegram wäre derselbe Aufwand gewesen; dagegen sprach das
Schadensmaß — ein Bot-Token ist ein Schlüssel, ein ntfy-Thema eine
Adresse zum Mitlesen.

**Echte exFAT- und vfat-Sticks im Prüfstand.** Ohne Wurzelrechte wird
der Abschnitt übersprungen und sagt es. Geprüft wird auf `$EUID` und
nicht auf `id -u`: in `pruefstand/attrappen/` liegt eine `id`-Attrappe,
die eine Wurzel vorspielt — sie hätte den Abschnitt auf einem
Arbeitsrechner losgehen lassen.

`plasma-x11-session` liegt im Reparaturvorrat. Benutzt wird es nicht;
es liegt da, falls der Rechner einmal auf X11 muss, und vor Ort gibt
es keine Leitung, über die es nachkäme.

Neu: **`VERSIONEN.md`**, eine Seite, neueste Fassung oben. Sie wird ab
jetzt mitgepflegt; `AUFSTELLEN.md` führt sie in der Liste „Bei jeder
Fassung mitzupflegen".

### Was offen ist

- Der erste echte Autoupdate-Lauf ist 0.3.3 nach 0.3.4. Die
  Änderungen an `aktualisieren.sh` wirken erst dann.
- Der Bildschirm ist nach einem Neustart unter Wayland nicht
  verlässlich erreichbar. Der Weg ist RustDesk-Terminal und ein
  Tunnel auf Port 8000.

---

## 0.3.2 — Fernwartung ohne jemanden vor Ort

*27.09.2026. Nach dem ersten Einspielen auf dem Gemeinderechner — die
meisten Punkte hier sind Befunde von diesem Tag.*

### Für alle

**Der Rechner ist donnerstags erreichbar.** An einem festen Wochentag,
in einer festen Stunde, verbindet er sich mit dem Gemeinde-WLAN und
trennt sich danach wieder. Er weckt sich dafür selbst und fährt am
Ende von selbst herunter. Dazwischen ist er so offline wie zuvor.
**Per Vorgabe ist das aus** — es gilt vorerst nur für Rostock.

**Wichtig am Rechner:** normal herunterfahren, und **den Schalter
hinten am Netzteil anlassen**. Ohne Strom kann die Uhr ihn nicht
wecken.

Eingeschaltet wird das Fenster mit einem Befehl, nicht von Hand in
einer Datei: `bash wartungsfenster.sh --einschalten "<WLAN-Profil>" Do
18:00 22:00`. Er prüft die Werte, bevor er schreibt, stellt das Profil
auf `autoconnect no` und sagt danach, wie die Lage ist.

**Läuft gerade eine Übersetzung, wartet das Abschalten.** Höchstens
bis 36 Stunden Laufzeit — danach geht er aus, denn ein Rechner, der
seit anderthalb Tagen „live" meldet, hat keinen Gottesdienst, sondern
einen Tonstrom, den niemand abgestellt hat.

**Ein neues Handy ist drei Sekunden schneller im Netz.**

### Für Techniker

**`aktualisieren.sh` prüft jetzt Signaturen.** Bis 0.3.1 stand dort
`git pull --ff-only`: es galt, worauf `origin/main` gerade zeigte —
ohne Signatur, ohne Tag, ohne Prüfung. Über den Stick war das seit
0.2.12 unmöglich, über das Netz blieb es offen. Jetzt gelten dieselben
vier Regeln: nur Tags, nur mit einem Schlüssel aus der **hier**
liegenden `schluessel.erlaubt`, nur über die geprüfte Commit-SHA, nur
aufwärts.

**Und die Units kommen mit.** Der Online-Weg lief nie durch
`aktualisierung.sh`, deshalb liefen nach dem 27.09. alle Units in
alter Fassung, bis jemand `dienst.sh` von Hand aufrief. Jetzt
übergeben beide Wege an dieselbe versionierte Hälfte.

**Die Vorprüfung des Sprachmodells gab es seit 0.3.0 nicht mehr.**
`vorpruefung()` stand noch im Kern, aber niemand rief sie auf — die
Warnung war ersatzlos weg, ohne dass es auffiel. Sie steht jetzt in
`aktualisierung.sh`, wo das **neue** `config.py` schon gilt, und fragt
Ollama über HTTP statt über die Kommandozeile.

Das war der zweite Fehler: `ollama list` braucht `$HOME`. Ein
root-Dienst ohne `User=` bekommt von systemd keines, der Befehl bricht
mit `panic: $HOME is not defined` ab — und weil stderr verworfen wurde,
stand am Pult „das Sprachmodell liegt hier nicht", auf einem Rechner,
auf dem es lag. Dreimal wird jetzt im Abstand von zehn Sekunden
gefragt; ist Ollama dann immer noch stumm, heißt das **unbekannt** und
nicht „fehlt", und das Update läuft weiter.

**Das Bundle vom Stick war für den Dienstbenutzer nicht lesbar.** Der
Kern legte die ganze Nutzlast auf `700 root` — mit der Begründung, in
den Sicherungen stehe das WLAN-Passwort. Das stimmt, nur steht es
nicht im Bundle. `git bundle verify` läuft als Dienstbenutzer und
scheiterte; gemeldet wurde „beschädigt oder passt nicht zu diesem
Rechner". Bundle, Wheels und große Teile liegen jetzt in
`updates/stick/` mit `640`, die Sicherungen bleiben `700`. Unlesbar,
beschädigt und „passt nicht" sind drei verschiedene Meldungen, und
`stderr` von git geht ins Journal.

**Der Prüfstand war bei all dem grün** — er konnte nicht anders: er
lief als ein einziger Benutzer, `als_benutzer` wechselte nie wirklich,
und die Umgebung blieb stehen. Jetzt bildet er den Dienstkontext ab
(`runuser` mit `env -i`) und prüft die Rechte der Nutzlast.

**Fehlalarme, die auf einen gesunden Rechner zeigten:**

- „Diese Dienste laufen mit einer älteren Fassung ihrer Vorlage" —
  dauerhaft, auch nach zweimal `dienst.sh`. Verglichen wurden die
  `ExecStart`-Zeilen, aber nur `@ORDNER@` wurde ersetzt; in
  `devarenu.service.vorlage` steht `--port @PORT@`, in der Unit
  `--port 8000`. Die restlichen Platzhalter gelten jetzt als „hier
  steht irgendetwas" — ein anderer Port ist keine veraltete Vorlage.
- „Der Server nimmt etwas anderes auf als eingestellt" — nach dem
  Anstecken eines zweiten Mikrofons rutschte die UMC von `hw:0,0` auf
  `hw:1,0`. Der Server nahm weiter das richtige Gerät, er kennt
  `_namenskern()`; `pruefen.sh` verglich wortwörtlich. Es benutzt
  jetzt dieselbe Regel aus dem Server statt einer zweiten Kopie.
- `vorrat_bauen.sh --nur-systempakete` schrieb erst die Prüfsummen und
  danach `vorrat.json` — worauf `--pruefen` genau diese Datei
  beanstandete. Der volle Bau macht es richtig und sagt sogar, warum.

**Wayland ist jetzt der Normalfall.** `rechner_einrichten.sh` schrieb
`Session=plasmax11`; eine Sitzung dieses Namens gibt es auf dem
Gemeinderechner gar nicht, der Anmeldemanager nahm wortlos Wayland,
und die Konfiguration behauptete das Gegenteil. Ton, Übersetzung und
RustDesk sind dort unter Wayland gemessen. Gemeldet wird nur noch,
wenn Eingestelltes und Laufendes auseinandergehen.

**Hinweise von `zustand.py` gehen nach stderr.** Eine
Kommandosubstitution fing sie sonst mit ein, und am Pult stand „Ohne
Stimme, laufen als Untertitel: zustand.json umgezogen: 2->3". Die
Meldung war richtig, sie stand nur in der falschen Zeile.

**`no-ping` in der dnsmasq-Konfiguration.** Wirkt erst nach einem
erneuten `sudo bash netz_einrichten.sh` — ein Update schreibt
`/etc/devarenu/dnsmasq.conf` nicht neu.

### Was offen ist

- Ein abgelöster HEAD hält den Updater weiterhin an. Kein Weg im Repo
  hinterlässt ihn so; auf dem Gemeinderechner stand der Ordner
  trotzdem auf `tags/v0.2.11^0`. Das automatische Wiederanhängen kommt
  in 0.3.3.
- Der Hinweis „Ohne Stimme, laufen als Untertitel" fehlt seit 0.3.0
  am Pult. `stimmen_fehlen()` steht noch im Kern, ruft aber niemand
  auf. Kommt in 0.3.3 denselben Weg wie die Modellprüfung.
- Der Rat „mobile Daten ausschalten" ist überholt — mit neuem und
  älterem iPhone und einem Samsung geprüft, kein Anmeldefenster, Ton
  läuft durch. Steht noch in der Anleitung, kommt in 0.3.3 heraus.
- Echte exFAT- und vfat-Sticks im Prüfstand: braucht Wurzelrechte,
  kommt in 0.3.3 als Abschnitt, der sich ohne `sudo` überspringt.

---

## 0.3.1 — Aufnahme nur mit Einwilligung

*26.09.2026.*

### Für alle

**Eine Aufnahme wird jetzt gefragt, nicht vorausgesetzt.** Der
Schalter steht neben „Übersetzung starten". Wer ihn drückt, bekommt
zwei Häkchen: die predigende Person wurde gefragt, und es wird nur
die Predigt aufgenommen. **Beide sind Pflicht** — auch für ein
Programm, das den Server direkt anspricht.

**Was läuft, sieht man.** Roter Punkt, „Aufnahme läuft", die Dauer —
am Pult und auf jedem Handy im Saal.

**Sie hört von selbst auf.** Wenn die Übersetzung angehalten wird
(dann kommen Gebet und Abkündigungen), und bei jedem Neustart. Von
selbst wieder an geht sie nie.

**Sie verschwindet von selbst.** Nach sieben Tagen, einstellbar.
Aufnahmen, die es vor diesem Update schon gab, werden **nicht**
sofort gelöscht: die Frist läuft ab dem Update, und das Pult sagt,
wie viele es sind und wann sie gehen.

**Sie bleibt auf dem Rechner.** Liste und Download gehen nur am
Gemeinde-PC selbst — unabhängig davon, ob ein Pult-Passwort gesetzt
ist. Aus dem Saal steht dort: „Nur am Gemeinde-PC abrufbar."

**Die Meldefunktion ist gegen Unfug gesichert.** Höchstens eine
Meldung alle fünf Sekunden je Gerät, 200 Zeichen, zwanzig am Tag. Ein
normaler Zuhörer merkt davon nichts. Wer abgewiesen wird, bekommt
einen freundlichen Satz in seiner Sprache statt stiller Ablehnung.

**Reißt die Verbindung ab, bleibt die Seite ruhig.** Statt „keine
Verbindung" steht dort jetzt „Warte auf das Devarenu-WLAN … die
Übersetzung geht gleich weiter" — und sie holt sie sich selbst
zurück, ohne dass jemand neu lädt.

### Für Techniker

**Aufnahme.** `aufnahme.py` — Einwilligung, Frist, Rechte (700/600),
Platzgrenze. Neben jeder Aufnahme liegt ein Vermerk mit dem Zeitpunkt
der Bestätigung, **ohne Namen**: er belegt, dass gefragt wurde, nicht
wer geantwortet hat. Stündlicher Aufräumlauf, Stopp bei unter 2 GB
freiem Platz mit Meldung ins Pult.

**Drossel.** `drossel.py`, je Schreibweg aus dem Saal eine eigene.
Dazu höchstens acht offene Datenströme je Gerät — ein Skript, das
Verbindungen aufmacht, bis die Dateizeiger ausgehen, legte sonst den
ganzen Gottesdienst still.

**Kein Service Worker.** Geprüft und verworfen: Browser erlauben ihn
nur in einem *secure context*, und `http://10.0.0.1` ist keiner. Das
Wiederverbinden läuft im normalen Skript, mit wachsendem Abstand und
einem Zufallsanteil — ohne den klopfen vierzig Handys gleichzeitig an,
sobald der Zugangspunkt zurückkommt.

**Selbsttest.** Er wurde in fünf von acht Läufen gelb. Nachgemessen
lag es **nicht** am Prüfsatz, sondern an der Sprachausgabe: gesprochen
wurde mit dem Tempo-Rückfall 1,15 statt dem gemessenen 1,00 dieser
Stimme, und Pipers Dauervorhersage ist stochastisch. Beides behoben,
acht Läufe hintereinander grün.

**`start.sh`** prüft jetzt die Glossardatei aus `config.GLOSSAR_CSV`
statt eines festen Namens — ein fehlendes Glossar fällt damit beim
Start auf und nicht mitten im Gottesdienst.

**FAT32 geht jetzt auch mit großen Teilen.** `teile.py` stückelt alles
über 3,5 GB, der Zielrechner setzt zusammen und prüft gegen die
`sha256` aus `teile.json` — **bevor** etwas ersetzt wird. Fehlendes
Stück und verfälschtes Stück werden getrennt gemeldet: das eine ist
ein abgebrochener Kopiervorgang, das andere ein defekter Stick.

**Das Helferblatt sagt nur noch einen Weg:** die vier Dateien direkt
oben auf den Stick, in keinen Ordner. Kerne vor 0.2.13 suchen
`upd-dev.txt` nur ganz oben, und der Gemeinderechner läuft auf 0.2.11
— liegen die Dateien in einem Ordner, tut er gar nichts, ohne Meldung.
Genau daran ist ein Versuch schon gescheitert.

**Der Systemcheck sieht nach, welche Sitzung wirklich läuft.** Bisher
las er nur, was in der automatischen Anmeldung *eingestellt* ist. Auf
dem Gemeinderechner stand dort `plasmax11` und es lief trotzdem
Wayland — gemeldet wurde nichts. Jetzt fragt er `loginctl`, und wenn
beides auseinandergeht, sagt er es und nennt die wahrscheinliche
Ursache: eine Sitzung `plasmax11` gibt es auf dem Rechner gar nicht,
also nimmt der Anmeldemanager wortlos die, die er hat. Am
Anmeldeverfahren ändert sich **nichts** — es wird nur geprüft und
gemeldet.

### Was offen ist

- Der Stick-Weg auf dem echten Gemeinde-PC. **Das ist der Grund für
  0.3.x** — siehe `FAHRPLAN-1.0.md`, wo alles steht, was vor einer
  zweiten Gemeinde erfüllt sein muss.
- Das Glossar mit Polnisch ist nicht aktiv geschaltet.
- `fr_FR-upmc-medium` ist ohne gemessenes Tempo. Der Wert 0,447 ist
  nicht plausibel; die Stimme hat zwei Sprecher, und
  `laengenfaktor.py` kennt `--speaker` noch nicht. Die Schritte zum
  Nachmessen stehen in `AUFSTELLEN.md`.
- Das Pult ist per Vorgabe offen im Saalnetz. Das Passwort ist
  freiwillig und bleibt es.

---

## 0.3.0 — der erste Meilenstein

*25.09.2026. Fasst alles zusammen, was seit 0.2.0 entstanden ist.*

> Das Tag **v0.2.15** steht im Repo und ist derselbe Stand, nur eine
> Zahl davor. Es bleibt stehen, weil ein veroeffentlichtes Tag nicht
> zurueckgenommen wird — wer es schon geholt hat, behielte sonst etwas,
> das es angeblich nie gab. **Gueltig ist 0.3.0.**

> **Noch nicht erprobt.** Der Weg über den USB-Stick ist auf dem
> Gemeinde-PC **noch nicht gelaufen** — geprüft ist er nur am
> Prüfstand, mit Attrappen. Die Fassungen 0.3.x sind die Erprobung in
> **einer** Gemeinde. **An weitere Gemeinden erst mit Version 1.0.**

### Für alle

**Der Rechner sagt, wenn ihm etwas fehlt.** Früher musste man wissen,
wonach man sucht. Jetzt steht am Pult, was nicht stimmt — und daneben,
was dagegen zu tun ist. Auf Deutsch und auf Englisch.

**Fehler melden geht mit dem Handy.** Oben rechts am Pult sitzt ein
kleiner Käfer. Ein Tippen darauf, zwei Quadratmuster erscheinen: das
eine öffnet eine fertige E-Mail, das andere lädt einen Bericht aufs
Handy, der sich anhängen lässt. Im Gemeindehaus gibt es kein Internet;
die Mail bleibt im Postausgang und geht von selbst raus, sobald das
Handy wieder Empfang hat.

**Der Bericht verrät nichts.** Er enthält nur technische Angaben —
Fassung, Rechner, was der Selbsttest sagt. Keine Predigtsätze, keine
Übersetzungen, keine Zuschriften aus dem Saal, keine Namen, kein
WLAN-Passwort. Das ist keine Absichtserklärung, sondern geprüft: ein
Testlauf füttert das Programm mit erfundenen Daten und sucht sie im
Bericht.

**Was gesprochen wird, bleibt nicht liegen.** Bis 0.2.13 schrieb der
Rechner bei jedem Abschnitt ein Stück des gesprochenen Satzes in sein
Protokoll. Über Monate sammelten sich dort Predigtinhalte. Das ist
abgestellt; im Protokoll steht nur noch, wie lang ein Satz war.

**Jede Stimme hat ihr eigenes Tempo.** Vorher liefen alle Sprachen
gleich schnell — mal hetzte die Übersetzung, mal schleppte sie.

**Updates kommen per USB-Stick.** Stick einstecken, am Pult auf „Jetzt
einspielen" tippen, fertig. Kein Passwort, kein Fachwissen. Geht dabei
etwas schief, holt der Rechner sich selbst auf den alten Stand zurück
und läuft weiter.

**Eine Anleitung zum Ausdrucken.** Für die Zuhörer in vier Sprachen
(Deutsch, Englisch, Russisch, Farsi), für das Pult, für die Technik.
Und ein **einzelnes Blatt** für den, der die Umstellung vor Ort macht:
ohne Fachbegriffe, eine Seite.

### Für Techniker

**Netz.** Der Rechner ist Router im Saalnetz: dnsmasq unter
`/etc/devarenu/dnsmasq.conf` mit eigenem systemd-Zusatz statt
`/etc/dnsmasq.d/` — unter Arch sind dort alle `conf-dir`-Zeilen ab Werk
auskommentiert, eine Datei darin wird schlicht nie gelesen.
`local=/#/` und `host-record=` statt `address=/…/`, sonst antwortet
dnsmasq mit REFUSED. Die Freigaben hängen an der Kabelkarte;
`ip_forward` bleibt aus, zwischen WLAN und Saal wird nie geleitet.

**Updater, zweigeteilt.** Ein Kern, der auf dem Rechner bleibt (Trust
und Rückweg), und die Update-Logik, die aus dem geprüften Tag kommt.
Ausgepackt wird über `git archive` auf die **Objekt-SHA**, nicht über
den Tagnamen — ein Tag lässt sich überschatten. Die Signatur wird gegen
die **installierte** Schlüsselliste geprüft, nie gegen eine vom Stick.
Ab 0.3.0 zieht ein Update auch die Units und die udev-Regel nach.

**venv.** Zwei Umgebungen, `.venv-a` und `.venv-b`, umgeschaltet über
eine Verknüpfung. venvs sind nicht verschiebbar — die Pfade stehen
eingebrannt darin —, deshalb bleibt der alte Name als Verknüpfung
stehen.

**Einstellungen überleben jede Fassung.** `zustand.json` trägt eine
Formatnummer und wird beim Start hochgezogen. Vor jedem Umzug eine
Sicherung; eine Datei aus der Zukunft wird nur gelesen, nie
überschrieben. Unbekannte Schlüssel bleiben erhalten.

**Protokollstufen.** systemd legt stdout *und* stderr auf Stufe 6 —
`journalctl -p warning` lieferte von diesem Dienst also gar nichts.
Warnungen tragen jetzt `<4>`, Fehler `<3>`, aber nur, wenn die Ausgabe
wirklich ins Journal geht: `JOURNAL_STREAM` wird vererbt, ein Terminal
unter systemd trägt es mit.

**Prüfstand.** 73 Zusicherungen ohne Wurzelrechte, ohne systemd, ohne
Modell. Darunter der echte Kern von 0.2.11, der sich beim Update selbst
überschreibt; ein Stick, der seine eigenen Schlüssel mitbringt und
abgelehnt wird; und der ganze Weg vom ZIP über Windows bis zur
Vormerkung am Pult.

### Was offen ist

- Der Stick-Weg auf dem echten Gemeinde-PC. **Das ist der Grund für
  0.3.x.**
- Das Netz steht dort noch nach dem alten Aufbau. Es läuft; die
  Umstellung bleibt Handarbeit beim nächsten Wartungsbesuch.
- Der Selbsttest hört seinen eigenen Prüfsatz nicht zuverlässig
  („mangeln" wird zu „manneln") und wird deshalb ohne Grund gelb. Der
  Satz gehört ersetzt.
