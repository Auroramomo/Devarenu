#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fehlende Saetze: Wache, zweiter Versuch ohne Kontext. (0.6.2)

    .venv/bin/python pruefstand/vollstaendigkeit_test.py

Was zugesagt ist (vollstaendigkeit.py, config.py,
server.Werk.fehlende_saetze_nachholen):

  * Gezaehlt wird wie gemessen: Satzzeichen mit Leerraum oder Ende
    dahinter, nicht nach einer Ziffer.
  * Die Messwerte laufen wieder so: kein Fehlalarm bei 2265
    vollstaendigen ersten Antworten der eigenen Laeufe, 134 von 135
    unvollstaendigen erkannt, kein Fehlalarm bei den Stellensaetzen,
    an denen die einfache Zaehlweise 144-mal falsch anschlug
    (pruefstand/vollstaendigkeit_proben.json). Die Abnahme gegen ALLE
    Daten des Berichts -- darunter 844 Predigtuebersetzungen, die nicht
    ins Repo gehoeren -- lief ausserhalb davon mit demselben Modul.
  * Schlaegt sie an: EINMAL neu, ohne Kontext. Hoechstens ein zweiter
    Aufruf je Abschnitt und Sprache, gemeinsam mit allen Wachen.
  * Der zweite Aufruf der Zusatztext-Wache laeuft ebenfalls ohne
    Kontext, mit ihrem Hinweis (T8 bis T10, Abschnitt 3).
  * Jede Zeile der Entscheidungstabelle in vollstaendigkeit.py ist
    hier ein Fall (T1 bis T19).
  * Im Journal und im Fund nur Zahlen, keine Warnstufe.

Das Modell ist ein Nachbau (wie in zusatztext_test.py). Die Texte sind
ausgedacht oder stammen aus der Messung (Saetze ohne Bibeltext).
"""
import contextlib
import io
import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
import config  # noqa: E402
import server  # noqa: E402
import vollstaendigkeit as vs  # noqa: E402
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


class Ergebnis:
    pass


def uebersetzen(satz, sprache, *antworten, kontext=None, neu_bis=None,
                quelle="de"):
    w = werk_bauen(*antworten)
    w.quelle = quelle
    journal = io.StringIO()
    with contextlib.redirect_stdout(journal):
        t, befund = w.uebersetzen_mit_befund(satz, sprache, kontext, neu_bis)
    e = Ergebnis()
    e.text, e.befund, e.fund = t, befund, befund.get("vollstaendig")
    e.prompts, e.journal, e.rest = (w.requests.prompts, journal.getvalue(),
                                    w.requests.antworten)
    e.ausgang = (e.fund or {}).get("ausgang")
    return e


def nur_zahlen(fund):
    return all(v is None or isinstance(v, (int, float)) or v in (
        "behoben", "blieb", "nicht_neu_rueckstand", "nicht_neu_schon_einmal",
        "zweite_verworfen", "zusatz", "fehlform", "stelle",
        "vollstaendigkeit") for v in fund.values())


# ------------------------------------------------------------- Texte
DE = "Ich hab euch lieb! Ihr seid toll! Amen"                 # 3 Saetze
VOLL = "I love you! You are wonderful! Amen"
KURZ = "You are wonderful! Amen"
C3 = "Ich hab euch lieb!"            # der Kontext aus der Messung
FUELL = (" and here follows a long text that nobody said with many more "
         "words and then even more words without any end at all")
LANG_VOLL = VOLL + "." + FUELL * 2                            # Zusatztext
LANG_KURZ = "Amen." + FUELL * 2                               # kuerzer
# Mit Bibelstelle (pt, Stellenpruefung gilt).
DE_STELLE = ("Lesen wir heute zusammen. Wir lesen im Roemerbrief, "
             "Kapitel 8, ab Vers 28.")
PT_VOLL = "Vamos ler juntos hoje. Lemos em Romanos 8:28 em diante."
PT_KURZ = "Lemos em Romanos 8:28 em diante."
PT_OHNE_VERS = "Vamos ler juntos hoje. Lemos em Romanos 8 em diante."
PT_OHNE_VERS_KURZ = "Lemos em Romanos 8 em diante."
# Mit Fehlform (uk, Glossar C041; wie fehlformen_test.py).
DE_FEHL = ("Heute ist ein besonderer Tag. Vor dem Abendmahl feiern wir die "
           "Fußwaschung.")
UK_FEHL_VOLL = "Сьогодні особливий день. Перед Вечернею ми відзначаємо обмивання ніг."
UK_FEHL_KURZ = "Перед Вечернею ми відзначаємо обмивання ніг."
UK_VOLL = ("Сьогодні особливий день. Перед Вечерею Господньою ми звершуємо "
           "обряд обмивання ніг.")
UK_KURZ = "Перед Вечерею Господньою ми звершуємо обряд обмивання ніг."
WOERTER = ("love", "wonderful", "lieb", "toll", "Romanos", "Roemer",
           "Вечер", "Lesen", "Vamos", "Amen", "Fußwaschung")


def journal_sauber(e):
    return (not any(w in e.journal for w in WOERTER if w != "Amen")
            and "<4>" not in e.journal and "WARNUNG" not in e.journal)


titel("1) Die Zaehlweise")
z = vs.saetze_zaehlen
pruefe("drei Saetze", 3, z(DE))
pruefe("das letzte Stueck zaehlt auch ohne Satzzeichen", 2, z("Gut! Amen"))
pruefe("'1. Koenige' trennt nicht", 1, z("In 1. Könige 1,7 finden wir es."))
pruefe("'Vers 28.' mitten im Text trennt nicht", 1,
       z("Vers 28. und weiter"))
pruefe("ein Satzzeichen ohne Leerraum dahinter trennt nicht", 1,
       z("Johannes 3,16.17 steht da"))
pruefe("mehrere Zeichen sind eine Grenze", 2, z("Wirklich?! Ja"))
pruefe("Auslassungspunkte", 2, z("Und dann… Stille."))
pruefe("persisches Fragezeichen", 2, z("آیا آمدید؟ بله"))
pruefe("Anfuehrungszeichen und Klammern allein sind kein Satz", 1,
       z("Er kam. »"))
pruefe("leer", 0, z(""))
pruefe("weniger_saetze", (True, False),
       (vs.weniger_saetze(DE, KURZ), vs.weniger_saetze(DE, VOLL)))
pruefe("ersetzt_nicht: zweite kuerzer, erste voll", True,
       vs.ersetzt_nicht(DE, VOLL, KURZ))
pruefe("ersetzt_nicht: beide kurz", False, vs.ersetzt_nicht(DE, KURZ, KURZ))
pruefe("die Sprachen in config.py", {"en", "ru", "uk", "es", "pt", "fa"},
       set(config.VOLLSTAENDIGKEIT_SPRACHEN))
pruefe("Twi nicht", False, vs.gilt_fuer("tw"))
pruefe("nur aus dem Deutschen", (True, False),
       (vs.gilt_fuer("en", "de"), vs.gilt_fuer("en", "ru")))

titel("2) Die Messwerte laufen wieder so (vollstaendigkeit_proben.json)")
P = json.loads((WURZEL / "pruefstand/vollstaendigkeit_proben.json")
               .read_text(encoding="utf-8"))
voll = sum(n for a, s, t, n, f in P["eigene_laeufe"] if not f)
fa = sum(n for a, s, t, n, f in P["eigene_laeufe"]
         if not f and vs.weniger_saetze(a, t))
unvoll = sum(n for a, s, t, n, f in P["eigene_laeufe"] if f)
erkannt = sum(n for a, s, t, n, f in P["eigene_laeufe"]
              if f and vs.weniger_saetze(a, t))
pruefe("eigene Laeufe: 2265 vollstaendige, 0 Fehlalarme", (2265, 0),
       (voll, fa))
pruefe("eigene Laeufe: 134 von 135 erkannt", (135, 134), (unvoll, erkannt))
nicht = [t for a, s, t, n, f in P["eigene_laeufe"]
         if f and not vs.weniger_saetze(a, t)]
pruefe("nicht erkannt: nur die deutsche Antwort statt Persisch",
       ["Ich liebe euch! Ihr seid wunderbar! Amen."], nicht)
stellen = sum(n for a, s, t, n in P["stellensaetze"])
stellen_fa = sum(n for a, s, t, n in P["stellensaetze"]
                 if vs.weniger_saetze(a, t))
r1 = sum(n for a, s, t, n in P["stellensaetze"]
         if len([x for x in __import__("re").split(r"[.!?…؟]+", t)
                 if x.strip(" \"'")])
         < len([x for x in __import__("re").split(r"[.!?…؟]+", a)
                if x.strip(" \"'")]))
pruefe("Stellensaetze: 144, an denen jedes Satzzeichen falsch anschlug",
       (144, 144), (stellen, r1))
pruefe("   hier kein einziger Fehlalarm", 0, stellen_fa)

titel("3) Die echten unvollstaendigen Antworten, durch den Nachbau")
# Je unvollstaendige Antwort: der Abschnitt mit dem Anfang als Kontext
# (wie C3), das Modell antwortet zuerst unvollstaendig, dann mit der
# haeufigsten vollstaendigen Antwort derselben Sprache.
haeufigste = {}
for a, s, t, n, f in P["eigene_laeufe"]:
    if not f and n > haeufigste.get((a, s), ("", 0))[1]:
        haeufigste[(a, s)] = (t, n)
#
# Fuenf davon sind lange deutsche Rueckfragen statt einer Uebersetzung:
# an ihnen schlaegt ZUERST die Zusatztext-Wache an (Laenge). Sie hat
# Vorrang und den zweiten Aufruf -- seit 0.6.2 ohne Kontext, mit ihrem
# Hinweis; die Vollstaendigkeit zaehlt danach nur nach und schreibt
# "behoben" mit dem Aufruf "zusatz".
import zusatztext  # noqa: E402

ohne_kontext = durch_zusatz = blieb_eine = 0
for a, s, t, n, f in P["eigene_laeufe"]:
    if not f:
        continue
    gut = haeufigste[(a, s)][0]
    e = uebersetzen(a, s, t, gut, "DARF NICHT GEFRAGT WERDEN",
                    kontext=a.split("!")[0] + "!")
    zwei_mit_vollstaendiger = (e.text == gut and len(e.prompts) == 2
                               and e.ausgang == "behoben"
                               and KOPF in e.prompts[0])
    if not vs.weniger_saetze(a, t):
        blieb_eine += (e.text == t and len(e.prompts) == 1)
    elif zusatztext.grund(a, t):
        durch_zusatz += (zwei_mit_vollstaendiger
                         and e.fund["aufruf"] == "zusatz"
                         and KOPF not in e.prompts[1]
                         and "Schreibe den Bibeltext NICHT" in e.prompts[1])
    else:
        ohne_kontext += (zwei_mit_vollstaendiger
                         and e.fund["aufruf"] == "vollstaendigkeit"
                         and KOPF not in e.prompts[1])
pruefe("13 erkannte: neu ohne Kontext, die vollstaendige geht hinaus",
       13, ohne_kontext)
pruefe("5 lange Rueckfragen: die Zusatztext-Wache zuerst, ohne Kontext, "
       "dann vollstaendig", 5, durch_zusatz)
pruefe("die nicht erkannte: ein Aufruf, wie sie ist", 1, blieb_eine)

titel("4) Die Fehlalarm-Proben, durch den Nachbau: nie ein Fund")
funde = 0
for a, s, t, n, f in P["eigene_laeufe"]:
    if not f:
        e = uebersetzen(a, s, t, "DARF NICHT GEFRAGT WERDEN", kontext=C3)
        funde += e.fund is not None or len(e.prompts) != 1
for a, s, t, n in P["stellensaetze"]:
    # Die Stellenpruefung darf hier fragen; die Wache nicht.
    e = uebersetzen(a, s, t, t)
    funde += e.fund is not None
pruefe("kein Fund, kein zweiter Aufruf der Wache", 0, funde)

titel("T1) E vollstaendig, keine Wache: ein Aufruf, kein Fund")
e = uebersetzen(DE, "en", VOLL, kontext=C3)
pruefe("ein Aufruf, E", (1, VOLL, None), (len(e.prompts), e.text, e.fund))
pruefe("nichts im Journal", "", e.journal)

titel("T2) E unvollstaendig: neu ohne Kontext, Z gilt")
e = uebersetzen(DE, "en", KURZ, VOLL, kontext=C3)
pruefe("Z geht hinaus", VOLL, e.text)
pruefe("zwei Aufrufe, der erste mit, der zweite ohne Kontext",
       (2, True, False),
       (len(e.prompts), KOPF in e.prompts[0], KOPF in e.prompts[1]))
pruefe("sonst derselbe Auftrag", e.prompts[0].split("\n\nDavor")[0],
       e.prompts[1].split("\n\nWortwahl")[0])
pruefe("Fund: Zahlen und Ausgang",
       {"saetze_abschnitt": 3, "saetze_erste": 2, "saetze_zweite": 3,
        "saetze_gesendet": 3, "aufruf": "vollstaendigkeit",
        "ausgang": "behoben"},
       {k: v for k, v in e.fund.items() if k != "dauer_s"})
pruefe("im Fund nur Zahlen und feste Woerter", True, nur_zahlen(e.fund))
pruefe("der Fund laesst sich als JSON schreiben", True,
       bool(json.dumps(e.fund)))
pruefe("im Journal die Zahlen, kein Wort, keine Warnstufe", (True, True),
       ("Vollstaendigkeit en: 2 von 3 Saetzen -- neu ohne Kontext" in e.journal,
        journal_sauber(e)))

titel("T3) Z auch unvollstaendig: E bleibt")
e = uebersetzen(DE, "en", KURZ, "Amen", "DARF NICHT GEFRAGT WERDEN",
                kontext=C3)
pruefe("E, zwei Aufrufe, blieb", (KURZ, 2, "blieb"),
       (e.text, len(e.prompts), e.ausgang))
pruefe("kein dritter", 1, len(e.rest))
pruefe("Journal", True, "auch ohne Kontext nur 1" in e.journal
       and journal_sauber(e))

titel("T4) Z vollstaendig, aber mit Zusatztext: E bleibt")
e = uebersetzen(DE, "en", KURZ, LANG_VOLL, "DARF NICHT GEFRAGT WERDEN",
                kontext=C3)
pruefe("E, blieb, kein dritter", (KURZ, "blieb", 1),
       (e.text, e.ausgang, len(e.rest)))
pruefe("der Grund im Journal", True, "Zusatztext" in e.journal)

titel("T5) Z vollstaendig, aber die Bibelstelle fehlt: E bleibt")
e = uebersetzen(DE_STELLE, "pt", PT_KURZ, PT_OHNE_VERS,
                "DARF NICHT GEFRAGT WERDEN")
pruefe("E, blieb, zwei Aufrufe", (PT_KURZ, "blieb", 2),
       (e.text, e.ausgang, len(e.prompts)))
pruefe("der Grund im Journal, ohne die Stelle", (True, True),
       ("fehlt eine Bibelstelle" in e.journal, journal_sauber(e)))

titel("T6) Der zweite Aufruf scheitert: E bleibt")
e = uebersetzen(DE, "en", KURZ, RuntimeError("Zeit um"), kontext=C3)
pruefe("E, blieb, keine Zahl fuer Z", (KURZ, "blieb", None),
       (e.text, e.ausgang, e.fund["saetze_zweite"]))

titel("T7) Rueckstand: nicht neu, nur mitgeschrieben")
e = uebersetzen(DE, "en", KURZ, "DARF NICHT GEFRAGT WERDEN", kontext=C3,
                neu_bis=0.0)
pruefe("ein Aufruf, E, nicht_neu_rueckstand",
       (1, KURZ, "nicht_neu_rueckstand"), (len(e.prompts), e.text, e.ausgang))
pruefe("Journal", True, "haengt schon hinterher" in e.journal
       and journal_sauber(e))

titel("T8) Zusatztext in E, Z sauber und vollstaendig: Z, kein Fund")
e = uebersetzen(DE, "en", LANG_VOLL, VOLL, "DARF NICHT GEFRAGT WERDEN",
                kontext=C3)
pruefe("Z, zwei Aufrufe, kein Fund", (VOLL, 2, None),
       (e.text, len(e.prompts), e.fund))
pruefe("die Zusatztext-Wache hat behoben", "behoben",
       e.befund["zusatz"]["ausgang"])
pruefe("ihr zweiter Aufruf: ohne Kontext, mit ihrem Hinweis (0.6.2)",
       (True, False, True),
       (KOPF in e.prompts[0], KOPF in e.prompts[1],
        "Schreibe den Bibeltext NICHT" in e.prompts[1]))
pruefe("   sonst derselbe Auftrag", e.prompts[0].split("\n\nDavor")[0],
       e.prompts[1].split("\n\nWortwahl")[0].split("\n- WICHTIG")[0])

titel("T9) Zusatztext in E, Z sauber aber unvollstaendig: Z, kein dritter")
e = uebersetzen(DE, "en", LANG_VOLL, KURZ, "DARF NICHT GEFRAGT WERDEN",
                kontext=C3)
pruefe("Z geht hinaus -- erfundener Text gewinnt nie", KURZ, e.text)
pruefe("zwei Aufrufe, kein dritter", (2, 1), (len(e.prompts), len(e.rest)))
pruefe("nicht_neu_schon_einmal, Aufruf der Zusatztext-Wache",
       ("nicht_neu_schon_einmal", "zusatz", 2),
       (e.ausgang, e.fund["aufruf"], e.fund["saetze_gesendet"]))

titel("T10) Zusatztext in E und Z: die kuerzere, wie bisher")
e = uebersetzen(DE, "en", LANG_VOLL, LANG_KURZ, "DARF NICHT GEFRAGT WERDEN",
                kontext=C3)
pruefe("auch hier der zweite Aufruf ohne Kontext", False,
       KOPF in e.prompts[1])
pruefe("die kuerzere geht hinaus, auch wenn sie unvollstaendig ist",
       LANG_KURZ, e.text)
pruefe("Zusatztext: blieb_zweite", "blieb_zweite",
       e.befund["zusatz"]["ausgang"])
pruefe("Vollstaendigkeit: nur mitgeschrieben, kein dritter",
       ("nicht_neu_schon_einmal", 1), (e.ausgang, len(e.rest)))

titel("T11) Fehlform in E, Z vollstaendig: Z, kein Fund")
e = uebersetzen(DE_FEHL, "uk", UK_FEHL_VOLL, UK_VOLL,
                "DARF NICHT GEFRAGT WERDEN")
pruefe("Z, zwei Aufrufe, kein Fund", (UK_VOLL, 2, None),
       (e.text, len(e.prompts), e.fund))

titel("T12) Fehlform in E, Z unvollstaendig, E vollstaendig: E bleibt")
e = uebersetzen(DE_FEHL, "uk", UK_FEHL_VOLL, UK_KURZ,
                "DARF NICHT GEFRAGT WERDEN")
pruefe("E geht hinaus, zwei Aufrufe", (UK_FEHL_VOLL, 2),
       (e.text, len(e.prompts)))
pruefe("zweite_verworfen, Aufruf fehlform, Z hatte 1 von 2",
       ("zweite_verworfen", "fehlform", 1, 2),
       (e.ausgang, e.fund["aufruf"], e.fund["saetze_zweite"],
        e.fund["saetze_gesendet"]))
pruefe("die Zeile der Wache nennt nur Zahlen", True,
       "die zweite Uebersetzung (fehlform) hat 1 von 2 Saetzen" in e.journal)

titel("T13) Fehlform, E und Z unvollstaendig: Z, nur mitgeschrieben")
e = uebersetzen(DE_FEHL, "uk", UK_FEHL_KURZ, UK_KURZ,
                "DARF NICHT GEFRAGT WERDEN")
pruefe("Z, kein dritter", (UK_KURZ, 1), (e.text, len(e.rest)))
pruefe("nicht_neu_schon_einmal, fehlform",
       ("nicht_neu_schon_einmal", "fehlform"), (e.ausgang, e.fund["aufruf"]))

titel("T14) Stelle fehlt in E, Z hat sie und ist vollstaendig: Z")
e = uebersetzen(DE_STELLE, "pt", PT_OHNE_VERS, PT_VOLL,
                "DARF NICHT GEFRAGT WERDEN")
pruefe("Z, kein Fund der Wache", (PT_VOLL, None), (e.text, e.fund))
pruefe("die Stellenpruefung: behoben", ["behoben"],
       [f["ausgang"] for f in e.befund["stellen"]])

titel("T15) Stelle fehlt in E, Z hat sie, ist aber unvollstaendig: E")
e = uebersetzen(DE_STELLE, "pt", PT_OHNE_VERS, PT_KURZ,
                "DARF NICHT GEFRAGT WERDEN")
pruefe("E geht hinaus, kein dritter", (PT_OHNE_VERS, 1),
       (e.text, len(e.rest)))
pruefe("die Stellenpruefung: blieb_unvollstaendig", ["blieb_unvollstaendig"],
       [f["ausgang"] for f in e.befund["stellen"]])
pruefe("die Wache: zweite_verworfen, Aufruf stelle",
       ("zweite_verworfen", "stelle"), (e.ausgang, e.fund["aufruf"]))
pruefe("im Journal kein Satz, auch nicht in der Stellen-Zeile", True,
       "weniger Saetze als die erste" in e.journal
       and "Vamos" not in e.journal and "Lemos" not in e.journal)

titel("T16) Stelle fehlt, E und Z unvollstaendig, Z hat die Stelle: Z")
e = uebersetzen(DE_STELLE, "pt", PT_OHNE_VERS_KURZ, PT_KURZ,
                "DARF NICHT GEFRAGT WERDEN")
pruefe("Z, kein dritter", (PT_KURZ, 1), (e.text, len(e.rest)))
pruefe("nicht_neu_schon_einmal, stelle",
       ("nicht_neu_schon_einmal", "stelle"), (e.ausgang, e.fund["aufruf"]))

titel("T17) E unvollstaendig und mit Fehlform, Z vollstaendig: Z, behoben")
e = uebersetzen(DE_FEHL, "uk", UK_FEHL_KURZ, UK_VOLL,
                "DARF NICHT GEFRAGT WERDEN")
pruefe("Z, zwei Aufrufe", (UK_VOLL, 2), (e.text, len(e.prompts)))
pruefe("behoben durch den Aufruf der Fehlform-Wache", ("behoben", "fehlform"),
       (e.ausgang, e.fund["aufruf"]))

titel("T18) Abgeschaltet: wie bis 0.6.1")
vorher = config.VOLLSTAENDIGKEIT_WACHE
config.VOLLSTAENDIGKEIT_WACHE = False
try:
    e = uebersetzen(DE, "en", KURZ, "DARF NICHT GEFRAGT WERDEN", kontext=C3)
    pruefe("ein Aufruf, E, kein Fund", (1, KURZ, None),
           (len(e.prompts), e.text, e.fund))
    pruefe("nichts im Journal", "", e.journal)
    e = uebersetzen(DE_STELLE, "pt", PT_OHNE_VERS, PT_KURZ)
    pruefe("die zweite der Stellenpruefung gilt wieder ohne Zaehlen",
           (PT_KURZ, ["behoben"]),
           (e.text, [f["ausgang"] for f in e.befund["stellen"]]))
finally:
    config.VOLLSTAENDIGKEIT_WACHE = vorher

titel("T19) Twi und andere Sprachen ohne Messung: wie bis 0.6.1")
for sp in ("tw", "fr"):
    e = uebersetzen(DE, sp, "Amen", "DARF NICHT GEFRAGT WERDEN", kontext=C3)
    pruefe(f"{sp}: ein Aufruf, kein Fund", (1, None), (len(e.prompts), e.fund))
e = uebersetzen("Ich bin da! Amen", "en", "Amen", "DARF NICHT",
                quelle="ru")
pruefe("andere Ausgangssprache: ein Aufruf, kein Fund", (1, None),
       (len(e.prompts), e.fund))

titel("5) eine_sprache gibt den Fund weiter")
w = werk_bauen(KURZ, VOLL)
with contextlib.redirect_stdout(io.StringIO()):
    erg = w.eine_sprache(DE, "en", 1, C3)
pruefe("Text und Fund", (VOLL, "behoben"),
       (erg["text"], (erg.get("vollstaendig") or {}).get("ausgang")))
quelle = (WURZEL / "server.py").read_text(encoding="utf-8")
pruefe("die Frist ist die der Stellenpruefung (neu_bis aus _ausliefern)",
       True, 'getattr(config, "STELLEN_NEU_BIS_S"' in quelle)

titel("6) Fuer das Testprotokoll: welche Wache, mit Ausgang (0.6.2)")
FAELLE = [
    ("T1 keine", (DE, "en", VOLL), {}),
    ("T2", (DE, "en", KURZ, VOLL), {"vollstaendigkeit": "behoben"}),
    ("T7", (DE, "en", KURZ), {"vollstaendigkeit": "nicht_neu_rueckstand"}),
    ("T8", (DE, "en", LANG_VOLL, VOLL), {"zusatz": "behoben"}),
    ("T9", (DE, "en", LANG_VOLL, KURZ),
     {"zusatz": "behoben", "vollstaendigkeit": "nicht_neu_schon_einmal"}),
    ("T11", (DE_FEHL, "uk", UK_FEHL_VOLL, UK_VOLL), {"fehlform": "behoben"}),
    ("T12", (DE_FEHL, "uk", UK_FEHL_VOLL, UK_KURZ),
     {"fehlform": "blieb", "vollstaendigkeit": "zweite_verworfen"}),
    ("T14", (DE_STELLE, "pt", PT_OHNE_VERS, PT_VOLL), {"stelle": "behoben"}),
    ("T15", (DE_STELLE, "pt", PT_OHNE_VERS, PT_KURZ),
     {"stelle": "blieb_unvollstaendig",
      "vollstaendigkeit": "zweite_verworfen"}),
]
for name, args, soll in FAELLE:
    e = uebersetzen(*args, kontext=C3,
                    neu_bis=0.0 if name == "T7" else None)
    pruefe(f"{name}: {soll or 'leer'}", soll, e.befund["wachen"])
w = werk_bauen(LANG_VOLL, VOLL)
with contextlib.redirect_stdout(io.StringIO()):
    erg = w.eine_sprache(DE, "en", 1, None)
pruefe("eine_sprache gibt 'wachen' weiter", {"zusatz": "behoben"},
       erg.get("wachen"))
pruefe("_ausliefern gibt den Kontext ans Testprotokoll", True,
       "ergebnisse, kontext=kontext)" in quelle)

print()
if FEHLER:
    print(f"{ROT}{FEHLER} Fehler.{AUS}")
    sys.exit(1)
print(f"{GRUEN}Alle Faelle wie erwartet.{AUS}")
