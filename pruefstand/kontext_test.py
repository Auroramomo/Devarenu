#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kein Kontext, wenn er dem Abschnitt gleicht. (0.6.2)

    .venv/bin/python pruefstand/kontext_test.py

Was zugesagt ist (server.Lauf.kontext_waehlen, server.gleicher_wortlaut):

  * Ist der Kontext -- der angefangene Satz oder der zuletzt
    uebersetzte -- nach Gross- und Kleinschreibung, Satzzeichen und
    Leerraum gleich dem neuen Abschnitt, wird ohne Kontext uebersetzt.
  * Sonst geht der Kontext mit wie bisher.

Der Fall aus der Messung vom 05.12.2026: Abschnitt und Kontext beide
"Ich hab euch lieb! Ihr seid toll! Amen". Das Modell fragte dann in 17
von 80 Laeufen nach dem Text. Hier ist das Modell ein Nachbau (wie in
zusatztext_test.py); geprueft wird, was es zu sehen bekommt.
"""
import contextlib
import io
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
import config  # noqa: E402
import server  # noqa: E402
import zaehlung  # noqa: E402
from glossar import Glossar  # noqa: E402

ROT, GRUEN, AUS = "\033[31m", "\033[32m", "\033[0m"
FEHLER = 0
KOPF = "Davor wurde bereits gesprochen und uebersetzt"


def pruefe(was, erwartet, ist):
    global FEHLER
    if erwartet == ist:
        print(f"   ok    {was}")
    else:
        print(f"   {ROT}FEHL{AUS}  {was}: erwartet {erwartet!r}, ist {ist!r}")
        FEHLER += 1


def titel(t):
    print(f"\n\033[1m== {t}\033[0m")


class Modell:
    def __init__(self, *antworten):
        self.antworten = list(antworten)
        self.prompts = []

    def post(self, url, json=None, timeout=None, headers=None):
        self.prompts.append(json["messages"][0]["content"])
        inhalt = self.antworten.pop(0)

        class Antwort:
            def raise_for_status(self):
                pass

            def json(self):
                return {"message": {"content": inhalt}}
        return Antwort()


GLOSSAR = Glossar.laden(config.GLOSSAR_CSV)


def werk_bauen(*antworten):
    w = server.Werk.__new__(server.Werk)
    w.requests = Modell(*antworten)
    w.sprachmodell = {"art": "ollama", "grund": ""}
    w.quelle = "de"
    w.glossar = GLOSSAR
    w.zaehlung = zaehlung.Tabelle.laden()
    w.thema_im_prompt = False
    w.kontext_stellen = []
    w.kontext_namen = []
    w.nur_text = True
    w.stimmen = {}
    w.letzter_satz = None
    return w


def lauf_bauen(werk, betrieb="kontext"):
    L = server.Lauf.__new__(server.Lauf)
    L.betrieb = betrieb
    L.werk = werk
    return L


def kontext_und_journal(lauf, vorlauf, text):
    journal = io.StringIO()
    with contextlib.redirect_stdout(journal):
        k = lauf.kontext_waehlen(vorlauf, text)
    return k, journal.getvalue()


ABSCHNITT = "Ich hab euch lieb! Ihr seid toll! Amen"
ANDERER = "Und so komme ich zum Schluss meiner Gedanken."
GUT = "I love you! You are wonderful! Amen"

titel("1) Was als gleich gilt")
g = server.gleicher_wortlaut
pruefe("derselbe Text", True, g(ABSCHNITT, ABSCHNITT))
pruefe("Gross- und Kleinschreibung zaehlen nicht", True,
       g(ABSCHNITT, ABSCHNITT.upper()))
pruefe("Satzzeichen zaehlen nicht", True,
       g(ABSCHNITT, "Ich hab euch lieb, ihr seid toll. Amen!"))
pruefe("Leerraum zaehlt nicht", True,
       g(ABSCHNITT, "  Ich hab euch   lieb!\nIhr seid toll!  Amen "))
pruefe("Umlaute bleiben Buchstaben", True,
       g("Schön, dass ihr da seid!", "schön dass ihr da seid"))
pruefe("ein Wort mehr ist nicht gleich", False,
       g(ABSCHNITT, "Ich hab euch lieb! Ihr seid toll! Amen, amen"))
pruefe("ein Teil ist nicht gleich", False,
       g(ABSCHNITT, "Ich hab euch lieb!"))
pruefe("ein anderes Wort ist nicht gleich", False,
       g("Gott ist gut!", "Gott ist groß!"))
pruefe("eine Ziffer bleibt ein Wort", False,
       g("Johannes 3,16.", "Johannes 3,17."))

titel("2) Der Fall aus der Messung: der vorige Abschnitt war derselbe")
w = werk_bauen(GUT)
w.letzter_satz = ABSCHNITT
L = lauf_bauen(w)
k, journal = kontext_und_journal(L, None, ABSCHNITT)
pruefe("kein Kontext", None, k)
pruefe("im Journal ein Satz ohne ein Wort des Abschnitts", True,
       "Kontext gleich dem Abschnitt" in journal
       and "lieb" not in journal and "toll" not in journal)
with contextlib.redirect_stdout(io.StringIO()):
    t, _ = w.uebersetzen_mit_befund(ABSCHNITT, "en", k)
pruefe("das Modell sieht keinen Kontext-Teil", False, KOPF in w.requests.prompts[0])
pruefe("ein Aufruf, die Uebersetzung geht hinaus", (1, GUT),
       (len(w.requests.prompts), t))

titel("3) Ebenso der angefangene Satz, anders geschrieben")
w = werk_bauen(GUT)
w.letzter_satz = ANDERER
k, _j = kontext_und_journal(lauf_bauen(w), "ich hab euch lieb ihr seid toll amen",
                            ABSCHNITT)
pruefe("kein Kontext", None, k)
k, _j = kontext_und_journal(lauf_bauen(w, "satz"), None, ANDERER)
pruefe("im Betrieb 'satz' gilt dasselbe", None, k)

titel("4) Der Normalfall: der Kontext geht mit")
w = werk_bauen(GUT)
w.letzter_satz = ANDERER
k, journal = kontext_und_journal(lauf_bauen(w), None, ABSCHNITT)
pruefe("der vorige Abschnitt ist der Kontext", ANDERER, k)
pruefe("nichts im Journal", "", journal)
with contextlib.redirect_stdout(io.StringIO()):
    w.uebersetzen_mit_befund(ABSCHNITT, "en", k)
pruefe("das Modell sieht ihn", True,
       KOPF in w.requests.prompts[0] and ANDERER in w.requests.prompts[0])
k, _j = kontext_und_journal(lauf_bauen(w), "Und zum Schluss sage ich euch noch",
                            ABSCHNITT)
pruefe("der angefangene Satz geht vor", "Und zum Schluss sage ich euch noch", k)
k, _j = kontext_und_journal(lauf_bauen(w), "Ich hab euch lieb!", ABSCHNITT)
pruefe("ein Kontext, der nur den Anfang enthaelt, bleibt", "Ich hab euch lieb!", k)
k, _j = kontext_und_journal(lauf_bauen(w, "einzeln"), None, ABSCHNITT)
pruefe("ohne Betrieb mit Kontext: keiner", None, k)
w.letzter_satz = None
k, journal = kontext_und_journal(lauf_bauen(w), None, ABSCHNITT)
pruefe("der erste Abschnitt: keiner, ohne Journal", (None, ""), (k, journal))

titel("5) _ausliefern waehlt den Kontext hier")
quelle = (WURZEL / "server.py").read_text(encoding="utf-8")
block = quelle.split("    async def _ausliefern(", 1)[1].split("\n    async def ", 1)[0]
pruefe("kontext = self.kontext_waehlen(vorlauf, text)", True,
       "kontext = self.kontext_waehlen(vorlauf, text)" in block)
pruefe("und nirgends sonst ein eigener Weg zum Kontext", False,
       "vorlauf or self.werk.letzter_satz" in block)

print()
if FEHLER:
    print(f"{ROT}{FEHLER} Fehler.{AUS}")
    sys.exit(1)
print(f"{GRUEN}Alle Faelle wie erwartet.{AUS}")
