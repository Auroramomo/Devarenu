#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bibelstellen nachpruefen, einmal neu uebersetzen, nie ersetzen. (0.5.5)

    .venv/bin/python pruefstand/stellenpruefung_test.py

Was zugesagt ist (config.py, stellenpruefung.py,
server.Werk.stellen_nachpruefen):

  * Stehen Kapitel und Vers einer Bibelstelle nicht in der
    Uebersetzung, wird EINMAL neu uebersetzt, mit einem Hinweis.
  * Stimmt die zweite, gilt sie. Stimmt sie nicht, BLEIBT DIE ERSTE.
    Ersetzt wird nie.
  * Jeder Fund steht im Journal und im Testprotokoll: Stelle,
    Sollangabe, vorher, nachher, Dauer -- und kein Wort des Satzes
    darueber hinaus.
  * Abschaltbar; bei Rueckstand kein zweiter Versuch.
  * Persisch: keine Umrechnung, Kapitel und Vers muessen unveraendert
    ankommen.

Ohne Sprachmodell: das Modell ist ein Nachbau, der vorgegebene
Antworten liefert (wie in fehlformen_test.py). Die falschen Antworten
darin sind ECHT -- gemma4 12b am 12.11.2026 zu erfundenen Saetzen.
Ob die Angaben selbst stimmen, prueft stellen_quellen_test.py.
"""
import contextlib
import io
import json
import sys
import time
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bibelstellen  # noqa: E402
import config  # noqa: E402
import pruefprotokoll  # noqa: E402
import server  # noqa: E402
import stellenpruefung as sp  # noqa: E402
import zaehlung  # noqa: E402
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
    """Liefert der Reihe nach die vorgegebenen Antworten und merkt sich
    jeden Systemprompt. Eine Ausnahme als Antwort wird geworfen."""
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
    # Fuer eine_sprache: kein Ton.
    w.nur_text = True
    w.stimmen = {}
    return w


def uebersetzen(satz, sprache, *antworten, neu_bis=None):
    """(Text, Funde, Prompts, Journal)"""
    w = werk_bauen(*antworten)
    journal = io.StringIO()
    with contextlib.redirect_stdout(journal):
        t, befund = w.uebersetzen_mit_befund(satz, sprache, None, neu_bis)
    return t, befund["stellen"], w.requests.prompts, journal.getvalue()


def soll(satz, sprache):
    """[(Stelle, Kapitel, Vers, umgerechnet)] -- durch den Weg des
    Betriebs."""
    w = werk_bauen()
    um = w.stellen_umrechnen(satz, sprache)
    if sprache == "fa":
        assert um == []
    return [(s["stelle"], s["kapitel"], s["vers"], s["umgerechnet"])
            for s in sp.sollangaben(
                satz, um, lambda nr, b: w.buchname_in(nr, b, sprache))]


titel("1) Stellen, wie Whisper sie schreibt")
# Was der Prediger SAGT, schreibt Whisper -- nicht, was am Pult getippt
# wuerde. Je Form: was als Stelle gilt und was verlangt wird (Englisch).
for was, satz, erwartet in [
    ("knapp, mit Komma",
     "Wir lesen Johannes 3,16.", [("Johannes 3,16", 3, 16, False)]),
    ("mit Leerzeichen nach dem Komma",
     "Wir lesen Johannes 3, 16.", [("Johannes 3, 16", 3, 16, False)]),
    ("mit 'Kapitel' und 'Vers'",
     "Johannes Kapitel 3 Vers 16.",
     [("Johannes Kapitel 3 Vers 16", 3, 16, False)]),
    ("mit Komma vor 'Vers'",
     "Lukas Kapitel 15, Vers 11.",
     [("Lukas Kapitel 15, Vers 11", 15, 11, False)]),
    ("Buchtitel, Komma, 'Kapitel', Komma, 'Vers'",
     "Im Johannesevangelium, Kapitel 3, Vers 16, steht das.",
     [("Johannesevangelium, Kapitel 3, Vers 16", 3, 16, False)]),
    ("mit 'ab Vers'",
     "Römer 8, ab Vers 28.", [("Römer 8, ab Vers 28", 8, 28, False)]),
    ("nur das Kapitel",
     "Wir gehen jetzt zum 1. Mose 15.", [("1. Mose 15", 15, None, False)]),
    # ---- Zahl im Buchnamen
    ("Zahl im Buchnamen, als Ziffer",
     "Schlagt bitte 1. Samuel 15, 22 auf.",
     [("1. Samuel 15, 22", 15, 22, False)]),
    ("Zahl im Buchnamen, gesprochen",
     "Wir gehen jetzt zum ersten Mose 15, ab Vers 1.",
     [("ersten Mose 15, ab Vers 1", 15, 1, False)]),
    ("'im ersten Buch Mose'",
     "Im ersten Buch Mose 15, Vers 6.",
     [("ersten Buch Mose 15, Vers 6", 15, 6, False)]),
    ("'im zweiten Korintherbrief'",
     "Im zweiten Korintherbrief 5, 17.",
     [("zweiten Korintherbrief 5, 17", 5, 17, False)]),
    ("'im 2. Buch der Könige'",
     "Im 2. Buch der Könige 5,14.",
     [("2. Buch der Könige 5,14", 5, 14, False)]),
    # ---- mehrere in einem Satz
    ("zwei Stellen in einem Satz",
     "Wir lesen Johannes 3,16 und danach Römer 8,28.",
     [("Johannes 3,16", 3, 16, False), ("Römer 8,28", 8, 28, False)]),
    ("drei, eine davon umzurechnen",
     "Jesaja 53,5, Joel 3,1 und Hebräer 11,1 gehören zusammen.",
     [("Jesaja 53,5", 53, 5, False), ("Joel 3,1", 2, 28, True),
      ("Hebräer 11,1", 11, 1, False)]),
    # ---- umgerechnet, auch gesprochen
    ("umgerechnet, knapp",
     "In Maleachi 3,23 steht eine Verheißung.",
     [("Maleachi 3,23", 4, 5, True)]),
    ("umgerechnet, gesprochen -- bis 0.5.4 wurde daraus 'Joel 2'",
     "Joel Kapitel 3, Vers 1.", [("Joel Kapitel 3, Vers 1", 2, 28, True)]),
    # ---- in Worten: KEINE Stelle, also auch kein neuer Versuch
    ("Zahlen in Worten: keine Stelle",
     "Johannes drei, Vers sechzehn.", []),
    ("Vers in Worten: nur das Kapitel wird verlangt",
     "Johannes 3, Vers sechzehn.", [("Johannes 3", 3, None, False)]),
    # ---- halb
    ("halb, nur der Vers: keine Stelle",
     "Und in Vers 5 heißt es weiter.", []),
    ("halb, ohne Buch: keine Stelle",
     "Im selben Kapitel, Vers 12.", []),
    ("das Buch hinter dem Kapitel: keine Stelle",
     "Im 3. Kapitel des Johannesevangeliums.", []),
    # ---- Spannen bleiben, wie sie sind
    ("eine Versspanne: keine einzelne Stelle",
     "Wir lesen heute aus Matthäus 18, 21 bis 35.", []),
    # ---- kein Trennzeichen, keine Stelle mit Vers
    ("zwei Zahlen ohne Trennzeichen: nur das Kapitel",
     "Römer 8 12 Leute waren da.", [("Römer 8", 8, None, False)]),
    ("'zum zweiten Mal 2 Lesungen' ist keine Stelle",
     "Zum zweiten Mal 2 Lesungen.", []),
]:
    pruefe(f"{was}: {satz}", erwartet, soll(satz, "en"))

titel("2) Die Regel: stehen die Zahlen da?")
WERK = werk_bauen()


def fehlt(satz, sprache, uebersetzung):
    um = WERK.stellen_umrechnen(satz, sprache)
    s = sp.sollangaben(satz, um,
                       lambda nr, b: WERK.buchname_in(nr, b, sprache))
    return [f["stelle"] for f in sp.fehlende_angaben(s, uebersetzung)]


# Echte Ausgaben von gemma4 12b (12.11.2026), zu erfundenen Saetzen.
pruefe("en: Kapitel umgerechnet, Vers nicht ('Joel 2:1')", ["Joel 3,1"],
       fehlt("Lesen wir gemeinsam Joel 3,1.", "en",
             "Let us read Joel 2:1 together."))
pruefe("ru: in der deutschen Zaehlung geblieben", ["Maleachi 3,23"],
       fehlt("In Maleachi 3,23 steht eine Verheißung.", "ru",
             "В Малахия 3:23 дано обетование."))
pruefe("fa: aus Vers 10 wurde Vers 1", ["Maleachi 1,10"],
       fehlt("In Maleachi 1,10 finden wir dazu einen wichtigen Gedanken.",
             "fa", "در ملاکی ۱:۱، ما در این رابطه با اندیشه‌ای مهم مواجه "
                   "می‌شویم."))
pruefe("ru: das falsche Buch ('1-й Царств' ist 1. Samuel)",
       ["1. Könige 1,7"],
       fehlt("In 1. Könige 1,7 finden wir dazu einen wichtigen Gedanken.",
             "ru", "В 1-й Царств 1:7 мы находим по этому поводу важную "
                   "мысль."))
# Und was richtig ist, bleibt in Ruhe.
pruefe("ru: richtig umgerechnet, gebeugt ('в Псалме 22')", [],
       fehlt("Psalm 23 kennt fast jeder.", "ru", "В Псалме 22 сказано."))
pruefe("fa: persische Ziffern zaehlen", [],
       fehlt("Wir lesen Joel 1,7.", "fa", "ما یوئیل ۱:۷ را می‌خوانیم."))
pruefe("fa: 'Kapitel 2, Vers 7' ausgeschrieben ist kein Fehler", [],
       fehlt("Schlagt bitte Sacharja 2, 7 auf.", "fa",
             "لطفاً سفر زکریا، فصل ۲، آیه ۷ را باز کنید."))
pruefe("ru: '4-я Царств' fuer 2. Koenige ist richtig", [],
       fehlt("Vergleicht das einmal mit 2. Könige 2, 10.", "ru",
             "Сравните это с 4-я Царств 2:10."))
# Die Ziffer im Buchnamen: Pflicht nur, wo das Buch in der Zielsprache
# eine ANDERE Nummer traegt. Aus der Probe mit dem echten Modell
# (13.11.2026): mit der Ziffer als Pflicht ueberall schlug die Regel
# rund zehnmal je Lauf falsch an.
pruefe("ru: 'Во втором послании к Коринфянам' ist richtig -- dieselbe "
       "Nummer, ausgeschrieben", [],
       fehlt("Im zweiten Korintherbrief 5, Vers 17 lesen wir davon.", "ru",
             "Во втором послании к Коринфянам 5:17 мы читаем об этом."))
pruefe("pt: 'No primeiro livro de Reis' auch", [],
       fehlt("Im ersten Buch der Könige 1, Vers 7 finden wir das.", "pt",
             "No primeiro livro de Reis 1:7, encontramos isso."))
pruefe("uk: 'У першій книзі Самуїла' auch", [],
       fehlt("Im ersten Samuel 15, Vers 22 steht das.", "uk",
             "У першій книзі Самуїла 15, вірш 22, написано це."))
pruefe("ru: 'Вторую книгу Царств' fuer 2. Koenige ist FALSCH -- das ist "
       "2. Samuel, es muss 4-я heissen",
       ["2. Buch der Könige 5, Vers 14"],
       fehlt("Schlagt bitte im 2. Buch der Könige 5, Vers 14 auf.", "ru",
             "Пожалуйста, откройте Вторую книгу Царств 5:14."))
pruefe("   '4-я Царств' ist richtig", [],
       fehlt("Schlagt bitte im 2. Buch der Könige 5, Vers 14 auf.", "ru",
             "Пожалуйста, откройте 4-я Царств 5:14."))
pruefe("en: 'Genesis' hat keine Ziffer, also wird keine verlangt", [],
       fehlt("Wir gehen jetzt zum ersten Mose 15, ab Vers 1.", "en",
             "We are now going to Genesis 15, starting at verse 1."))
pruefe("jeder Trenner gilt: Punkt, Komma, Doppelpunkt", [[], [], []],
       [fehlt("Wir lesen Johannes 3,16.", "en", f"We read John 3{t}16.")
        for t in ".,:"])
pruefe("eine Zahl zaehlt nur einmal: die zweite 3 fehlt", ["Römer 8,3"],
       fehlt("Johannes 3,16 und Römer 8,3.", "en", "John 3:16 and Romans 8."))
pruefe("   stehen beide da, fehlt nichts", [],
       fehlt("Johannes 3,16 und Römer 8,3.", "en",
             "John 3:16 and Romans 8:3."))
pruefe("der Vers in Worten ('verse sixteen') gilt als fehlend -- "
       "die Grenze der Regel", ["Johannes 3,16"],
       fehlt("Wir lesen Johannes 3,16.", "en",
             "We read John three, verse sixteen."))

titel("3) Einmal neu, mit Hinweis")
SATZ_FA = "In Maleachi 1,10 finden wir dazu einen wichtigen Gedanken."
FALSCH_FA = "در ملاکی ۱:۱، ما در این رابطه با اندیشه‌ای مهم مواجه می‌شویم."
RICHTIG_FA = "در ملاکی 1,10، ما در این رابطه با اندیشه‌ای مهم مواجه می‌شویم."

t, funde, prompts, journal = uebersetzen(SATZ_FA, "fa", FALSCH_FA, RICHTIG_FA)
pruefe("zwei Aufrufe", 2, len(prompts))
pruefe("die zweite Uebersetzung gilt", RICHTIG_FA, t)
pruefe("der zweite Aufruf ist der erste plus Hinweis", True,
       prompts[1].startswith(prompts[0]) and len(prompts[1]) > len(prompts[0]))
hinweis = prompts[1][len(prompts[0]):]
pruefe("der Hinweis nennt die Stelle und die Sollangabe",
       [True, True, True],
       ["„Maleachi 1,10“" in hinweis, "Kapitel 1, Vers 10" in hinweis,
        "ملاکی 1,10" in hinweis])
pruefe("ein Fund", 1, len(funde))
f = funde[0]
pruefe("   die Stelle", "Maleachi 1,10", f["stelle"])
pruefe("   die Sollangabe", "ملاکی 1,10", f["soll"])
pruefe("   vorher: nur die Angabe", "ملاکی 1:1", f["vorher"])
pruefe("   nachher: nur die Angabe", "ملاکی 1,10", f["nachher"])
pruefe("   die Dauer ist eine Zahl", True,
       isinstance(f["dauer_s"], float) and f["dauer_s"] >= 0)
pruefe("   der Ausgang", "behoben", f["ausgang"])
pruefe("im Journal steht der Fund", True,
       "Stelle fa: Maleachi 1,10" in journal and "neu uebersetzt" in journal)
# Kein Predigttext ueber die Stellenangabe hinaus -- weder deutsch noch
# uebersetzt.
pruefe("   und kein Wort des Satzes", [],
       [w for w in ("Gedanken", "finden", "wichtigen", "اندیشه", "مواجه")
        if w in journal or w in json.dumps(funde, ensure_ascii=False)])

titel("4) Stimmt auch die zweite nicht, bleibt die ERSTE")
zweite_falsch = "در ملاکی ۱:۱۱ چیزی دیگر است."
t, funde, prompts, journal = uebersetzen(SATZ_FA, "fa", FALSCH_FA,
                                         zweite_falsch)
pruefe("zwei Aufrufe, kein dritter", 2, len(prompts))
pruefe("gesendet wird die erste, unveraendert", FALSCH_FA, t)
pruefe("der Fall ist mitgeschrieben: vorher, nachher, Ausgang",
       ["ملاکی 1:1", "ملاکی 1:11", "blieb"],
       [funde[0]["vorher"], funde[0]["nachher"], funde[0]["ausgang"]])
pruefe("und steht im Journal", True,
       "auch der zweite Versuch stimmt nicht" in journal)
# NICHT als Warnung. Der Fehlerbericht sammelt das Journal ab Stufe 4
# und geht aus dem Haus -- eine Stellenangabe aus der Predigt gehoert
# dort nicht hinein. Unter systemd darf die Zeile darum keine Marke
# tragen (ohne Marke liegt sie auf Stufe 6).
unter_systemd = server._UNTER_SYSTEMD
try:
    server._UNTER_SYSTEMD = True
    _, _, _, journal = uebersetzen(SATZ_FA, "fa", FALSCH_FA, zweite_falsch)
    _, _, _, journal2 = uebersetzen(SATZ_FA, "fa", FALSCH_FA,
                                    neu_bis=time.perf_counter() - 0.1)
finally:
    server._UNTER_SYSTEMD = unter_systemd
pruefe("   nicht auf Warnstufe -- sie geraet nicht in den Fehlerbericht",
       [True, False, False],
       ["Stelle fa:" in journal and "Stelle fa:" in journal2,
        "<4>" in journal + journal2, "<3>" in journal + journal2])
pruefe("ersetzt wird nie: die Sollangabe steht in keiner Ausgabe", False,
       "1,10" in t or "۱:۱۰" in t)

t, funde, prompts, journal = uebersetzen(
    SATZ_FA, "fa", FALSCH_FA, RuntimeError("Zeitueberschreitung"))
pruefe("antwortet das Modell beim zweiten Mal nicht: die erste bleibt",
       [FALSCH_FA, "blieb", ""],
       [t, funde[0]["ausgang"], funde[0]["nachher"]])

titel("5) Ohne Fund: ein Aufruf, nichts mitgeschrieben")
t, funde, prompts, journal = uebersetzen(SATZ_FA, "fa", RICHTIG_FA)
pruefe("ein Aufruf, kein Fund, nichts im Journal",
       [1, [], False], [len(prompts), funde, "Stelle fa" in journal])
t, funde, prompts, _ = uebersetzen("Guten Morgen, liebe Gemeinde.", "en",
                                   "Good morning, dear church.")
pruefe("ein Abschnitt ohne Stelle: ein Aufruf", [1, []],
       [len(prompts), funde])
t, funde, prompts, _ = uebersetzen("Johannes drei, Vers sechzehn.", "en",
                                   "John three, verse sixteen.")
pruefe("Zahlen in Worten: nichts geprueft, ein Aufruf", [1, []],
       [len(prompts), funde])

titel("6) Umgerechnete Stellen")
JOEL = "Lesen wir gemeinsam Joel 3,1."
t, funde, prompts, _ = uebersetzen(
    JOEL, "en", "Let us read Joel 2:1 together.",
    "Let us read Joel 2:28 together.")
pruefe("en 'Joel 2:1': neu uebersetzt, behoben",
       ["Let us read Joel 2:28 together.", "behoben", "Joel 2:28",
        "Joel 2:1", "Joel 2:28"],
       [t, funde[0]["ausgang"], funde[0]["soll"], funde[0]["vorher"],
        funde[0]["nachher"]])
pruefe("   der Hinweis nennt die fertige Angabe", True,
       "„Joel 3,1“ wird in der Uebersetzung als Joel 2:28 angegeben"
       in prompts[1])
t, funde, prompts, _ = uebersetzen(
    "In Maleachi 3,23 steht eine Verheißung.", "ru",
    "В Малахия 3:23 дано обетование.",
    "В Малахия 4:5 содержится обетование.")
pruefe("ru 'Малахия 3:23': neu uebersetzt, behoben",
       ["В Малахия 4:5 содержится обетование.", "behoben"],
       [t, funde[0]["ausgang"]])
# Das Nachtragen von 0.4.0 bleibt und kommt ZUERST: steht die deutsche
# Angabe woertlich da ("Joel" heisst spanisch "Joel"), wird sie
# eingesetzt -- und danach gibt es nichts mehr zu finden.
t, funde, prompts, _ = uebersetzen(JOEL, "es", "Leamos juntos Joel 3:1.")
pruefe("es: das Nachtragen genuegt, kein zweiter Aufruf",
       ["Leamos juntos Joel 2:28.", 1, []], [t, len(prompts), funde])

titel("7) Persisch: keine Umrechnung, unveraendert ankommen")
pruefe("Joel 3,1 soll als 3,1 ankommen", [("Joel 3,1", 3, 1, False)],
       soll(JOEL, "fa"))
t, funde, prompts, _ = uebersetzen(JOEL, "fa",
                                   "بیایید با هم یوئیل ۳:۱ را بخوانیم.")
pruefe("so uebersetzt: ein Aufruf, kein Fund", [1, []],
       [len(prompts), funde])
pruefe("kein Hinweis auf eine andere Zaehlung im Prompt", False,
       "Zaehlung der Zielsprache" in prompts[0])
t, funde, prompts, _ = uebersetzen(
    JOEL, "fa", "بیایید با هم یوئیل ۲:۲۸ را بخوانیم.",
    "بیایید با هم یوئیل ۳:۱ را بخوانیم.")
pruefe("rechnet das Modell von sich aus um: neu, mit 3,1 als Soll",
       ["بیایید با هم یوئیل ۳:۱ را بخوانیم.", "یوئیل 3,1", "behoben"],
       [t, funde[0]["soll"], funde[0]["ausgang"]])

titel("8) Ausgesprochene Stellen: Ziffern verlangen, nicht die Form")
MOSE = "Wir gehen jetzt zum ersten Mose 15, ab Vers 1."
t, funde, prompts, _ = uebersetzen(
    MOSE, "ru",
    "Мы переходим к Бытию 15, начиная с первого стиха.",
    "Мы переходим к Бытию 15, начиная с 1-го стиха.")
hinweis = prompts[1][len(prompts[0]):]
pruefe("neu uebersetzt, behoben",
       ["Мы переходим к Бытию 15, начиная с 1-го стиха.", "behoben"],
       [t, funde[0]["ausgang"]])
pruefe("der Hinweis verlangt Ziffern", True,
       "Kapitel 15, Vers 1. Diese Zahlen muessen als Ziffern in der "
       "Uebersetzung stehen." in hinweis)
pruefe("   und schreibt KEINE knappe Form vor ('15:1')", False,
       "Schreibe sie als" in hinweis or "15:1" in hinweis)
pruefe("   und nennt den Buchnamen nicht -- er traegt keine andere Nummer",
       False, "Das Buch heisst" in hinweis)
pruefe("   'nachher' reicht bis zur letzten Ziffer, nicht weiter",
       "Бытию 15, начиная с 1", funde[0]["nachher"])
# Wo das Buch in der Zielsprache anders zaehlt, steht sein Name im
# Hinweis. Die erste Antwort ist echt (gemma4 12b, 13.11.2026).
t, funde, prompts, _ = uebersetzen(
    "Schlagt bitte im 2. Buch der Könige 5, Vers 14 auf.", "ru",
    "Пожалуйста, откройте Вторую книгу Царств 5:14.",
    "Пожалуйста, откройте 4-я Царств 5:14.")
pruefe("2. Buch der Könige, russisch: der Hinweis nennt '4-я Царств'",
       [True, "behoben"],
       ["Diese Zahlen muessen als Ziffern in der Uebersetzung stehen. Das "
        "Buch heisst in der Zielsprache 4-я Царств." in prompts[1],
        funde[0]["ausgang"]])
# Umgerechnet und ausgesprochen: die fertige Zielangabe. Der zweite
# Versuch hier ist echt -- das Kapitel neu, der Vers alt. Dann bleibt
# die erste.
t, funde, prompts, _ = uebersetzen(
    "In Maleachi Kapitel 3, Vers 23 steht eine Verheißung.", "ru",
    "В Малахия 3:23 содержится обетование.",
    "В Малахия 4:23 содержится обетование.")
pruefe("umgerechnet, ausgesprochen: der Hinweis nennt die fertige Angabe",
       True,
       "„Maleachi Kapitel 3, Vers 23“ wird in der Uebersetzung als Малахия "
       "4:5 angegeben, genau mit diesen Zahlen." in prompts[1])
pruefe("   schreibt das Modell danach '4:23': die erste bleibt",
       ["В Малахия 3:23 содержится обетование.", "blieb", "Малахия 4:23"],
       [t, funde[0]["ausgang"], funde[0]["nachher"]])

titel("9) Zwei Stellen, eine falsch")
ZWEI = "Wir lesen Johannes 3,16 und danach Maleachi 3,23."
t, funde, prompts, _ = uebersetzen(
    ZWEI, "en", "We read John 3:16 and then Malachi 3:23.",
    "We read John 3:16 and then Malachi 4:5.")
hinweis = prompts[1][len(prompts[0]):]
pruefe("ein Fund, und nur diese Stelle steht im Hinweis",
       [["Maleachi 3,23"], False],
       [[f["stelle"] for f in funde], "Johannes" in hinweis])
pruefe("behoben", "We read John 3:16 and then Malachi 4:5.", t)
t, funde, _, _ = uebersetzen(
    ZWEI, "en", "We read John 3:16 and then Malachi 3:23.",
    "We read John 3 and then Malachi 4:5.")
pruefe("macht der zweite Versuch die ANDERE Stelle kaputt: die erste bleibt",
       ["We read John 3:16 and then Malachi 3:23.", "blieb"],
       [t, funde[0]["ausgang"]])

titel("10) Rueckstand: kein zweiter Versuch")
t, funde, prompts, journal = uebersetzen(
    SATZ_FA, "fa", FALSCH_FA, neu_bis=time.perf_counter() - 0.1)
pruefe("ein Aufruf, die erste Uebersetzung geht hinaus",
       [1, FALSCH_FA], [len(prompts), t])
pruefe("mitgeschrieben, mit dem Grund",
       ["nicht_neu_rueckstand", "ملاکی 1:1", "", 0.0],
       [funde[0]["ausgang"], funde[0]["vorher"], funde[0]["nachher"],
        funde[0]["dauer_s"]])
pruefe("im Journal steht der Grund", True,
       "haengt schon hinterher" in journal)
t, funde, prompts, _ = uebersetzen(
    SATZ_FA, "fa", FALSCH_FA, RICHTIG_FA,
    neu_bis=time.perf_counter() + 60)
pruefe("ist noch Zeit: zwei Aufrufe", [2, "behoben"],
       [len(prompts), funde[0]["ausgang"]])
pruefe("die Grenze steht in config, in Sekunden, und ist begruendet",
       [4.0, True],
       [config.STELLEN_NEU_BIS_S,
        "STELLEN_NEU_BIS_S" in (WURZEL / "config.py").read_text("utf-8")
        .split("# 4 Sekunden, weil:")[1][:1200]])
quelltext = (WURZEL / "server.py").read_text(encoding="utf-8")
pruefe("gerechnet ab dem Ende der Aufnahme des Abschnitts", True,
       'neu_bis = audio_ende + getattr(config, "STELLEN_NEU_BIS_S"'
       in quelltext)

titel("11) Hoechstens ein zweiter Aufruf je Abschnitt")
# Ukrainisch: derselbe Abschnitt hat eine bekannte Fehlform (0.5.0,
# einmal neu) UND eine falsche Stelle. Es bleibt bei einem neuen Versuch.
BEIDES = "Vor dem Abendmahl lesen wir Maleachi 1,10."
t, funde, prompts, journal = uebersetzen(
    BEIDES, "uk", "Перед Вечернею ми читаємо Малахії 1,1.",
    "Перед Вечерею Господньою ми читаємо Малахії 1,1.")
pruefe("zwei Aufrufe, nicht drei", 2, len(prompts))
pruefe("der Fund ist mitgeschrieben, ohne dritten Versuch",
       "nicht_neu_schon_einmal", funde[0]["ausgang"])
t, funde, prompts, _ = uebersetzen(
    BEIDES, "uk", "Перед Вечерею Господньою ми читаємо Малахії 1,1.",
    "Перед Вечернею ми читаємо Малахії 1,10.")
pruefe("bringt der zweite Versuch eine Fehlform mit: die erste bleibt",
       ["Перед Вечерею Господньою ми читаємо Малахії 1,1.", "blieb"],
       [t, funde[0]["ausgang"]])

titel("12) Abschaltbar, und nur fuer die genannten Sprachen")
alt = config.STELLENPRUEFUNG
try:
    config.STELLENPRUEFUNG = False
    t, funde, prompts, journal = uebersetzen(SATZ_FA, "fa", FALSCH_FA)
    pruefe("STELLENPRUEFUNG = False: ein Aufruf, kein Fund, nichts im "
           "Journal", [1, [], FALSCH_FA, False],
           [len(prompts), funde, t, "Stelle fa" in journal])
finally:
    config.STELLENPRUEFUNG = alt
pruefe("die Vorgabe ist AN", True, config.STELLENPRUEFUNG)
pruefe("geprueft werden en, ru, uk, es, pt, fa",
       {"en", "ru", "uk", "es", "pt", "fa"}, config.STELLENPRUEFUNG_SPRACHEN)
t, funde, prompts, _ = uebersetzen(
    "In Maleachi 1,10 steht das.", "pl", "W Malachiasza 1,1 to jest.")
pruefe("eine andere Sprache (pl): ein Aufruf, nichts geprueft", [1, []],
       [len(prompts), funde])
pruefe("uebersetzen() gibt weiter nur den Text zurueck", RICHTIG_FA,
       werk_bauen(RICHTIG_FA).uebersetzen(SATZ_FA, "fa"))

titel("13) Zahlen: nur mitschreiben")
pruefe("eine Zahl, die als Wort ankommt, wird vermerkt", ["12"],
       sp.zahlen_die_fehlen("Sie sammelten 12 Körbe voll.",
                            "They gathered twelve baskets full."))
pruefe("steht sie da, wird nichts vermerkt", [],
       sp.zahlen_die_fehlen("Unsere Gemeinde wurde 1987 gegründet.",
                            "Our church was founded in 1987."))
pruefe("1.250 und 1,250 sind dieselbe Zahl", [],
       sp.zahlen_die_fehlen("Die Sammlung ergab 1.250 Euro.",
                            "The collection yielded 1,250 euros."))
pruefe("persische Ziffern zaehlen", [],
       sp.zahlen_die_fehlen("Am Sabbat waren 142 Besucher da.",
                            "در روز سبت ۱۴۲ نفر بودند."))
pruefe("die Zahlen einer Bibelstelle bleiben draussen", [],
       sp.zahlen_die_fehlen("Lesen wir gemeinsam Joel 3,1.",
                            "Let us read Joel 2:28 together."))
pruefe("die einer Spanne nicht -- sie ist keine einzelne Stelle",
       ["21", "35"],
       sp.zahlen_die_fehlen("Wir lesen Matthäus 18, 21 bis 35.",
                            "We read Matthew 18."))
t, funde, prompts, _ = uebersetzen("Sie sammelten 12 Körbe voll.", "en",
                                   "They gathered twelve baskets full.")
pruefe("es loest nichts aus: ein Aufruf, die Uebersetzung bleibt",
       [1, "They gathered twelve baskets full.", []],
       [len(prompts), t, funde])

titel("14) Im Testprotokoll")
w = werk_bauen(FALSCH_FA, RICHTIG_FA, "They gathered twelve baskets full.")
with contextlib.redirect_stdout(io.StringIO()):
    e1 = w.eine_sprache(SATZ_FA, "fa", 7)
    e2 = w.eine_sprache("Sie sammelten 12 Körbe voll.", "en", 8)
    e3 = w.eine_sprache(SATZ_FA, "de", 7)
pruefe("eine_sprache reicht den Fund weiter",
       [RICHTIG_FA, "Maleachi 1,10", "behoben"],
       [e1["text"], e1["stellen"][0]["stelle"], e1["stellen"][0]["ausgang"]])
pruefe("und die fehlende Zahl", ["12"], e2["zahlen_fehlen"])
pruefe("die Ausgangssprache hat nichts von beidem", [[], []],
       [e3["stellen"], e3["zahlen_fehlen"]])
ordner = wegwerfordner("devarenu-stellenpruefung-")
protokoll = pruefprotokoll.Protokoll(ordner)
protokoll.starten({"person_gefragt": True, "nur_predigt": True})
protokoll.segment(7, "de", SATZ_FA, 3.0, 0.1, 1.2, [e1, e3])
protokoll.segment(8, "de", "Sie sammelten 12 Körbe voll.", 2.0, 0.1, 0.9,
                  [e2])
zeilen = [json.loads(z) for z in
          protokoll.datei.read_text(encoding="utf-8").splitlines()]
pruefe("das Protokoll schreibt ohne Fehler", "", protokoll.fehler)
fa = next(z for z in zeilen[0]["ziele"] if z["sprache"] == "fa")
pruefe("der Fund steht beim Ziel: Stelle, Soll, vorher, nachher, Dauer, "
       "Ausgang",
       ["ausgang", "dauer_s", "nachher", "soll", "stelle", "vorher"],
       sorted(fa["stellen"][0]))
pruefe("   mit den Werten",
       ["Maleachi 1,10", "ملاکی 1,10", "ملاکی 1:1", "ملاکی 1,10", "behoben"],
       [fa["stellen"][0][k] for k in ("stelle", "soll", "vorher", "nachher",
                                      "ausgang")])
pruefe("   und in diesen Feldern kein Wort des Satzes", [],
       [w_ for w_ in ("Gedanken", "wichtigen", "اندیشه", "مواجه")
        if w_ in json.dumps(fa["stellen"], ensure_ascii=False)])
de = next(z for z in zeilen[0]["ziele"] if z["sprache"] == "de")
pruefe("ohne Fund kein Feld (die Ausgangssprache)", [False, False],
       ["stellen" in de, "zahlen_fehlen" in de])
pruefe("die fehlende Zahl steht beim Ziel", ["12"],
       zeilen[1]["ziele"][0]["zahlen_fehlen"])

print()
if FEHLER:
    print(f"{ROT}{FEHLER} Fehler.{AUS}")
    sys.exit(1)
print(f"{GRUEN}Alle Faelle wie erwartet.{AUS}")
