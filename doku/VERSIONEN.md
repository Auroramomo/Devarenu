# Devarenu — die Fassungen

Was sich für Gemeinde und Pult geändert hat. Ausführlich:
`AENDERUNGEN.md`. Hier stehen nur die letzten Fassungen — ältere
fallen heraus, damit dies ein Blatt bleibt.

**0.6.4 — 11.12.2026**

- **Für die Gemeinde ändert sich nichts.** Der Bericht nach einem
  Update fasst gleiche Zeilen zum Ton zusammen und zeigt so auch, wann
  es anfing; aus Meldungen der Dienste geht nie eine Zeile mit
  Predigttext hinaus.
- Für die Fehlersuche beim Ton gibt es eine Nachlese, die das ganze
  Journal liest. Das Update startet sie einmal von selbst.

**0.6.3 — 10.12.2026**

- **Für die Gemeinde ändert sich nichts; der Bericht nach einem Update
  sagt jetzt auch, ob der Ton ankommt.**

**0.6.2 — 07.12.2026**

- **Fehlt in einer Übersetzung ein Satz, wird der Abschnitt einmal neu
  übersetzt.** Bisher kam etwa „Ich hab euch lieb! Ihr seid toll! Amen“
  manchmal ohne einen der Sätze auf den Handys an.
- **Ist der vorige Abschnitt derselbe Text wie der neue, übersetzt das
  Modell jetzt ohne den vorigen als Kontext.**
- Nach einem Update meldet der Rechner nur noch fehlende Teile, die er
  für die eingeschalteten Sprachen braucht, und nennt sie beim Namen.
- Scheitert nach einem Update die Probe des Sprachmodells, übersetzt
  der Rechner mit der bisherigen Einrichtung weiter.

**0.6.1 — 16.11.2026**

- **Für die Gemeinde ändert sich nichts.** Vorlagen, Daten und Hörerseite
  liegen jetzt in eigenen Ordnern (`system/`, `daten/`, `web/`).
- **Der Gesundheitscheck nach einem Update prüft auch die Hörerseite,
  den Namensindex und die Zählung.** Fehlt etwas davon, geht das Update
  von selbst zurück. Dafür meldet `/api/zustand` neu `geladene_daten`.
- Nach jedem Update schickt der Rechner einmal einen Systembericht
  (Start, Speicher, oom) über die Rückmeldung.

**0.6.0 — 14.11.2026**

- **Der Arbeitsspeicher läuft nicht mehr voll** (Sprachmodell 2 statt
  10 GB). Wird es doch eng, startet nur der betroffene Teil neu.
- **Beim Einschalten zeigt das Pult, wie weit der Start ist.** Landet
  ein Teil auf dem Prozessor, startet er von selbst neu, höchstens
  zweimal; danach ein roter Hinweis.
- **Ausschalten in Sekunden**, die Aufnahme wird ordentlich geschlossen.
- **Kein Bibeltext, den niemand gelesen hat.** *Aus dem Netz
  aktualisieren* nimmt jede Verbindung mit Internet.

**0.5.5 — 13.11.2026**

- **Die Durchsicht prüft das Saalnetz wieder** (Adressvergabe, Namen,
  Internetprüfung der Handys). Seit langem übersprang sie das still.
- Der Adress-Code zum Herunterladen zeigt immer dieselbe Adresse wie
  die Seite für den Beamer.
- **Auf dem Handy rückt der Text wieder von selbst nach**, und der
  neueste Abschnitt steht ganz über der Leiste. Wer zum Nachlesen
  hochschiebt, bekommt einen Knopf ↓ zurück zum Neuesten.
- **Bibelstellen werden nachgeprüft.** Kommt eine Angabe falsch an,
  wird der Abschnitt einmal neu übersetzt. Persisch: ohne Umrechnung.
- „Ich glaube“ gilt nicht mehr als der Begriff *Glaube*.

**0.5.4 — 06.11.2026**

- **Nach dem Einschalten warten Erkennung und Übersetzung, bis die
  Grafikkarte bereit ist** (höchstens zwei Minuten). Bis 0.5.3 starteten
  sie manchmal zu früh und rechneten dann zu langsam auf dem Prozessor.
- Rechnet die Erkennung trotzdem auf dem Prozessor, steht der Grund im
  roten Hinweis am Pult.

**0.2.1 bis 0.5.3 — die Anfänge**

- Übersetzung in mehrere Sprachen zugleich, Ton und Text auf jedem
  Handy, ohne App, WLAN vom Rechner selbst. Aufnahmen nur nach
  Rückfrage. Update per Stick und aus dem Netz, signiert geprüft.
  GPLv3, DATENSCHUTZ.md, Aufnahme als MP3.
- 0.4.x: das Pult mit vier Reitern, Spanisch und Portugiesisch,
  Bibelstellen in der Zählung der Zielsprache, Rückmeldeknöpfe, eine
  Bedienleiste, der Bildschirm bleibt an.
- 0.5.0 bis 0.5.3: Ukrainisch geprüft, Twi als Versuchssprache; das
  Pult ganz vom Handy, auch auf Englisch; llama-server statt Ollama,
  Ollama bleibt, wenn die Probe scheitert (0.5.2 und 0.5.3:
  29.10.2026).
