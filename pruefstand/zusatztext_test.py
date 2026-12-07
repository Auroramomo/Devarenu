#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Text, den niemand gesagt hat: jede Uebersetzung wird bewacht. (0.6.0)

    .venv/bin/python pruefstand/zusatztext_test.py

Was zugesagt ist (zusatztext.py, config.py,
server.Werk.zusatztext_abweisen):

  * Ist eine Uebersetzung laenger als 2,0 x Abschnitt + 40 Zeichen,
    oder steht ein Zitat darin, das der Abschnitt nicht hat, wird
    EINMAL neu uebersetzt, mit Hinweis.
  * Besteht die zweite, gilt sie. Besteht sie nicht, geht die
    KUERZERE hinaus, und es steht als Warnung im Journal.
  * Das gilt fuer JEDE Uebersetzung: auch eine zweite, die wegen einer
    Fehlform oder einer Bibelstelle entstanden ist, darf keinen Text
    enthalten, den die erste nicht hatte.
  * Hoechstens ein zweiter Aufruf je Abschnitt und Sprache.
  * Der zweite Versuch laeuft ohne Kontext (0.6.2): eine Rueckfrage,
    die der Kontext ausgeloest hat, kommt nicht zweimal (Abschnitt 10).
  * Im Journal und im Testprotokoll stehen nur Zahlen.
  * Abschaltbar.

Ohne Sprachmodell: das Modell ist ein Nachbau (wie in
stellenpruefung_test.py). Der "erfundene" Text hier ist Fuelltext --
im Repo steht kein Bibeltext und kein Predigttext.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
import pruefprotokoll  # noqa: E402
import server  # noqa: E402
import zaehlung  # noqa: E402
import zusatztext as zt  # noqa: E402
from glossar import Glossar  # noqa: E402
from hilfe import wegwerfordner  # noqa: E402

ROT, GRUEN, AUS = "\033[31m", "\033[32m", "\033[0m"
FEHLER = 0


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
        if isinstance(inhalt, Exception):
            raise inhalt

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
    return w


def uebersetzen(satz, sprache, *antworten, neu_bis=None):
    """(Text, Fund, Prompts, Journal, uebrige Antworten)"""
    w = werk_bauen(*antworten)
    journal = io.StringIO()
    with contextlib.redirect_stdout(journal):
        t, befund = w.uebersetzen_mit_befund(satz, sprache, None, neu_bis)
    return (t, befund["zusatz"], w.requests.prompts, journal.getvalue(),
            w.requests.antworten)


# Fuelltext: kein Bibeltext, kein Predigttext.
FUELL = ("Aqui segue um texto comprido que ninguem disse, com muitas "
         "palavras a mais, e depois ainda mais palavras sem fim. ")
STELLE = "Roemerbrief, Kapitel 8, ab Vers 28."        # 35 Zeichen
GUT = "Romanos 8:28 em diante."
# Ohne Leerzeichen am Ende: die Antwort des Modells wird bereinigt.
LANG = ("Romanos 8:28 " + FUELL * 2).strip()           # ueber der Grenze
LAENGER = ("Romanos 8:28 " + FUELL * 3).strip()

titel("1) Die Grenze")
pruefe("2,0 x Abschnitt + 40", 2 * 20 + 40, zt.grenze_zeichen("x" * 20))
pruefe("genau auf der Grenze besteht", False,
       zt.ist_zu_lang("x" * 20, "y" * 80))
pruefe("ein Zeichen darueber nicht", True,
       zt.ist_zu_lang("x" * 20, "y" * 81))
pruefe("ein kurzer Abschnitt darf sich vervielfachen", "",
       zt.grund("Amen.", "So be it, amen, and amen again."))
pruefe("das Groesste aus der Messung (1,8-fach) besteht", "",
       zt.grund("x" * 30, "y" * 54))
pruefe("das Kleinste Erfundene (7,2-fach) nicht", "laenge",
       zt.grund("x" * 20, "y" * 145))
pruefe("Leerzeichen am Rand zaehlen nicht", "",
       zt.grund("  " + "x" * 20 + "  ", "y" * 80 + "    "))
pruefe("leere Uebersetzung ist kein Zusatztext", "", zt.grund("Satz.", ""))

titel("2) Ein Zitat, das im Abschnitt nicht steht")
pruefe("drei Woerter in Anfuehrungszeichen", "zitat",
       zt.grund("Er hat es uns gesagt und wir haben es gehoert.",
                "He told us «this is not there» and we heard."))
pruefe("auch mit geraden und deutschen Zeichen",
       ["uno dos tres", "vier fuenf sechs"],
       zt.zitate_ohne_vorlage("ohne", 'a "uno dos tres" b „vier fuenf sechs“'))
pruefe("zwei Woerter sind eine Hervorhebung, kein Zitat", "",
       zt.grund("Er nannte es das neue Leben, immer wieder.",
                "He called it \"new life\", again and again."))
pruefe("hat der Abschnitt Anfuehrungszeichen, wird nicht geprueft", "",
       zt.grund("Er sagte: „Kommt alle her zu mir.“ Und sie kamen.",
                "He said: \"Come here to me, all of you.\" And they came."))
pruefe("ein Apostroph ist kein Anfuehrungszeichen", "",
       zt.grund("Das ist Gottes Wort und nicht unseres, sagt er.",
                "That's God's word and not ours, he says, it's his."))

titel("3) Die erste besteht nicht, die zweite besteht")
t, fund, prompts, journal, rest = uebersetzen(STELLE, "pt", LANG, GUT)
pruefe("die zweite gilt", GUT, t)
pruefe("genau zwei Aufrufe", 2, len(prompts))
pruefe("der zweite mit dem Hinweis", (False, True),
       ("Schreibe den Bibeltext NICHT dazu" in prompts[0],
        "Schreibe den Bibeltext NICHT dazu" in prompts[1]))
pruefe("der Hinweis nennt kein Beispiel mit Text", False,
       "zum Beispiel" in zt.hinweis_bauen("laenge"))
pruefe("Fund: Grund, Laengen, Ausgang",
       ("laenge", len(STELLE), 2 * len(STELLE) + 40, len(LANG), len(GUT),
        "behoben"),
       (fund["grund"], fund["abschnitt_z"], fund["grenze_z"],
        fund["erste_z"], fund["zweite_z"], fund["ausgang"]))
pruefe("im Journal steht es, ohne Warnstufe", (True, False),
       ("Zusatztext pt (laenge)" in journal and "neu uebersetzt" in journal,
        "<4>" in journal or "WARNUNG" in journal))
pruefe("im Journal steht kein Wort der Uebersetzung", False,
       "texto" in journal or "Romanos" in journal or "Roemer" in journal)

titel("4) Auch die zweite besteht nicht: die kuerzere geht hinaus")
t, fund, prompts, journal, rest = uebersetzen(STELLE, "pt", LAENGER, LANG)
pruefe("die zweite ist kuerzer und geht hinaus", LANG, t)
pruefe("Ausgang", "blieb_zweite", fund["ausgang"])
pruefe("genau zwei Aufrufe, kein dritter", 2, len(prompts))
pruefe("als Warnung im Journal", True,
       "auch der zweite Versuch besteht nicht" in journal
       and f"die kuerzere ({len(LANG)} Zeichen)" in journal)
pruefe("auch die Warnung enthaelt kein Wort der Uebersetzung", False,
       "texto" in journal or "Romanos" in journal or "Roemer" in journal)
t, fund, _p, _j, _r = uebersetzen(STELLE, "pt", LANG, LAENGER)
pruefe("ist die erste kuerzer, bleibt die erste", (LANG, "blieb_erste"),
       (t, fund["ausgang"]))
t, fund, _p, journal, _r = uebersetzen(STELLE, "pt", LANG,
                                       RuntimeError("Zeit um"))
pruefe("antwortet der zweite Aufruf nicht, bleibt die erste",
       (LANG, "blieb_erste", 0), (t, fund["ausgang"], fund["zweite_z"]))

titel("5) Der Normalfall kostet nichts")
t, fund, prompts, journal, rest = uebersetzen(STELLE, "pt", GUT)
pruefe("ein Aufruf", 1, len(prompts))
pruefe("kein Fund", None, fund)
pruefe("nichts im Journal", "", journal)

titel("6) Auch bei Rueckstand wird neu uebersetzt")
t, fund, prompts, _j, _r = uebersetzen(STELLE, "pt", LANG, GUT, neu_bis=0.0)
pruefe("zwei Aufrufe trotz abgelaufener Frist", (2, GUT), (len(prompts), t))

titel("7) Hoechstens ein zweiter Aufruf je Abschnitt")
# Die Stellenpruefung faende hier etwas (Vers fehlt) -- sie darf nach
# dem zweiten Aufruf der Wache keinen dritten ausloesen.
OHNE_VERS = "Romanos 8 em diante."
t, fund, prompts, journal, rest = uebersetzen(
    STELLE, "pt", LANG, OHNE_VERS, "DARF NICHT GEFRAGT WERDEN")
pruefe("zwei Aufrufe", 2, len(prompts))
pruefe("die dritte Antwort bleibt unverbraucht", 1, len(rest))
pruefe("die Stellenpruefung schreibt nur mit", True,
       "schon einmal neu uebersetzt" in journal)

titel("8) Eine zweite Uebersetzung der Stellenpruefung wird bewacht")
# Die erste hat den Vers nicht; die zweite hat ihn, schreibt aber Text
# dazu. Dann bleibt die erste.
t, fund, prompts, journal, rest = uebersetzen(
    STELLE, "pt", OHNE_VERS, LANG)
pruefe("die erste bleibt", OHNE_VERS, t)
pruefe("zwei Aufrufe", 2, len(prompts))
pruefe("der Fund der Wache ist leer (die erste bestand)", None, fund)
pruefe("die Stellenpruefung meldet: blieb", True,
       "auch der zweite Versuch stimmt nicht" in journal)

titel("9) Abschaltbar")
vorher = config.ZUSATZTEXT_WACHE
config.ZUSATZTEXT_WACHE = False
try:
    t, fund, prompts, journal, rest = uebersetzen(
        "Ein Satz ohne jede Stelle darin.", "pt", LANG)
    pruefe("ein Aufruf, die lange geht hinaus", (1, LANG, None),
           (len(prompts), t, fund))
finally:
    config.ZUSATZTEXT_WACHE = vorher

titel("10) Kontext fast gleich dem Abschnitt: Rueckfrage, dann ohne "
      "Kontext (0.6.2)")
# Gemessen am 07.12.2026 mit gemma4 12b: steht der Abschnitt im Kontext,
# fragt das Modell nach dem Text, statt zu uebersetzen -- ru lang und
# auf Deutsch, en kurz. Mit demselben Kontext fragte es im zweiten
# Versuch wieder (2 von 20 gingen hinaus). kontext_waehlen nimmt den
# Kontext nur bei GLEICHEM Wortlaut weg; ein Wort mehr kommt durch.
# Der Nachbau hier fragt zurueck, solange er einen Kontext sieht, und
# uebersetzt ohne.
KOPF = "Davor wurde bereits gesprochen und uebersetzt"
ABSCHNITT = "Ich hab euch lieb! Ihr seid toll! Amen"
FAST = "Ich hab euch lieb! Ihr seid so toll! Amen"      # ein Wort mehr
RUECKFRAGE_LANG = ("Da du mir keinen neuen Textabschnitt zum Übersetzen "
                   "gegeben hast, kann ich die Übersetzung nicht ausführen. "
                   "Bitte sende mir den deutschen Text, den ich übersetzen "
                   "soll.")
RUECKFRAGE_KURZ = "Please provide the German text you would like me to translate."
UEBERSETZT = {"ru": "Я люблю вас! Вы замечательные! Аминь",
              "en": "I love you! You are wonderful! Amen"}


class FragtMitKontext:
    """Antwortet mit Kontext im Auftrag mit einer Rueckfrage, sonst mit
    der Uebersetzung."""

    def __init__(self, rueckfrage, uebersetzung):
        self.rueckfrage, self.uebersetzung = rueckfrage, uebersetzung
        self.prompts = []
        self.antworten = []

    def post(self, url, json=None, timeout=None, headers=None):
        p = json["messages"][0]["content"]
        self.prompts.append(p)
        inhalt = self.rueckfrage if KOPF in p else self.uebersetzung

        class Antwort:
            def raise_for_status(self):
                pass

            def json(self):
                return {"message": {"content": inhalt}}
        return Antwort()


L = server.Lauf.__new__(server.Lauf)
L.betrieb = "kontext"
L.werk = werk_bauen()
L.werk.letzter_satz = FAST
with contextlib.redirect_stdout(io.StringIO()):
    kontext = L.kontext_waehlen(None, ABSCHNITT)
pruefe("kontext_waehlen laesst den fast gleichen Kontext durch", FAST, kontext)
pruefe("die lange Rueckfrage liegt ueber der Grenze", "laenge",
       zt.grund(ABSCHNITT, RUECKFRAGE_LANG))

w = werk_bauen()
w.requests = FragtMitKontext(RUECKFRAGE_LANG, UEBERSETZT["ru"])
journal = io.StringIO()
with contextlib.redirect_stdout(journal):
    t, befund = w.uebersetzen_mit_befund(ABSCHNITT, "ru", kontext)
pr = w.requests.prompts
pruefe("ru: die Uebersetzung geht hinaus, keine Rueckfrage",
       UEBERSETZT["ru"], t)
pruefe("zwei Aufrufe: der erste mit, der zweite ohne Kontext",
       (2, True, False), (len(pr), KOPF in pr[0], KOPF in pr[1]))
pruefe("der zweite mit dem Hinweis der Zusatztext-Wache", True,
       "Schreibe den Bibeltext NICHT dazu" in pr[1])
pruefe("der Kontext steht im zweiten nirgends", False, FAST in pr[1])
pruefe("Zusatztext: behoben; Vollstaendigkeit: behoben ueber ihren Aufruf",
       ({"zusatz": "behoben", "vollstaendigkeit": "behoben"}, "zusatz"),
       (befund["wachen"], befund["vollstaendig"]["aufruf"]))
pruefe("im Journal keine Warnstufe, kein Wort", (False, False),
       ("<4>" in journal.getvalue() or "WARNUNG" in journal.getvalue(),
        "lieb" in journal.getvalue() or "люблю" in journal.getvalue()))

# Die kurze Rueckfrage bleibt unter der Grenze: dann hat die
# Vollstaendigkeits-Wache den zweiten Aufruf, ebenfalls ohne Kontext.
w = werk_bauen()
w.requests = FragtMitKontext(RUECKFRAGE_KURZ, UEBERSETZT["en"])
with contextlib.redirect_stdout(io.StringIO()):
    t, befund = w.uebersetzen_mit_befund(ABSCHNITT, "en", kontext)
pr = w.requests.prompts
pruefe("en, kurze Rueckfrage: die Uebersetzung geht hinaus, zwei Aufrufe",
       (UEBERSETZT["en"], 2, False), (t, len(pr), KOPF in pr[1]))
pruefe("   ueber die Vollstaendigkeits-Wache",
       {"vollstaendigkeit": "behoben"}, befund["wachen"])

titel("11) Das Testprotokoll schreibt den Fund mit, nur Zahlen")
ordner = wegwerfordner("devarenu-zusatz-")
w = werk_bauen(LANG, GUT)
with contextlib.redirect_stdout(io.StringIO()):
    e = w.eine_sprache(STELLE, "pt", 1)
pruefe("eine_sprache gibt den Fund weiter", "behoben",
       (e.get("zusatz") or {}).get("ausgang"))
p = pruefprotokoll.Protokoll(ordner)
quelle = (WURZEL / "pruefprotokoll.py").read_text(encoding="utf-8")
pruefe("pruefprotokoll.py uebernimmt das Feld", True,
       'ziel["zusatz"] = e["zusatz"]' in quelle)
pruefe("im Fund stehen nur Zahlen und feste Woerter", True,
       all(isinstance(v, (int, float)) or v in
           ("laenge", "zitat", "behoben", "blieb_erste", "blieb_zweite")
           for v in e["zusatz"].values()))
pruefe("der Fund laesst sich als JSON schreiben", True,
       bool(json.dumps(e["zusatz"])))

print()
if FEHLER:
    print(f"{ROT}{FEHLER} Fehler.{AUS}")
    sys.exit(1)
print(f"{GRUEN}Alle Faelle wie erwartet.{AUS}")
