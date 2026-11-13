#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stimmen die Sollangaben der Stellenpruefung mit den Bibeln ueberein?
Je Zielsprache gegen eine GENANNTE Quelle. (0.5.5)

    .venv/bin/python pruefstand/stellen_quellen_test.py

Die Stellenpruefung (stellenpruefung.py) verlangt, dass in der
Uebersetzung eine bestimmte Angabe steht -- fuer Joel, Maleachi und die
Psalmen eine UMGERECHNETE. Verlangt sie die falsche, macht sie aus
einer richtigen Uebersetzung eine falsche. Darum wird hier jede
Sollangabe nachgezaehlt, Vers fuer Vers, an den Verszahlen der Bibel,
fuer die sie gelten soll:

    en  King James Version
    ru  Synodaluebersetzung 1876
    uk  Ohienko 1962 (Ukrainische Bibelgesellschaft)
    es  Reina Valera 1909
    pt  Almeida Atualizada
    fa  KEINE -- dort wird nichts umgerechnet, und das wird geprueft

Die Zahlen stehen in pruefstand/verszahlen.json, mit Herkunft und
Abrufdatum; kein Bibeltext, nur Verse je Kapitel. Die deutsche Seite
ist die Schlachter 1951.

Bis hierher pruefte zaehlung_test.py rund vierzig Beispiele, deren
Sollwerte von Hand dastanden, und fuer Spanisch und Portugiesisch war
"folgt der englischen Zaehlung" eine Behauptung. Hier wird jeder der
2655 Verse der drei Buecher gerechnet, durch denselben Weg wie im
Betrieb: Text -> Werk.stellen_umrechnen -> stellenpruefung.sollangaben.

WAS DAS NICHT BELEGT: dass die Zuhoerer diese Ausgaben haben. Eine
Reina-Valera 1960, eine neuere Almeida oder eine ukrainische Bibel
nach Chomenko sind hier nicht gezaehlt.
"""
import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
import config  # noqa: E402
import server  # noqa: E402
import stellenpruefung  # noqa: E402
import zaehlung  # noqa: E402
from glossar import Glossar  # noqa: E402

ROT, GRUEN, AUS = "\033[31m", "\033[32m", "\033[0m"
FEHLER = 0


def pruefe(was, erwartet, ist):
    global FEHLER
    if erwartet == ist:
        print(f"   ok    {was}")
    else:
        kurz = repr(ist)
        if len(kurz) > 300:
            kurz = kurz[:300] + " ..."
        print(f"   {ROT}FEHL{AUS}  {was}: erwartet {erwartet!r}, ist {kurz}")
        FEHLER += 1


def titel(t):
    print(f"\n\033[1m== {t}\033[0m")


DATEN = json.loads((WURZEL / "pruefstand" / "verszahlen.json")
                   .read_text(encoding="utf-8"))
VERSE = {name: {int(n): k for n, k in buecher.items()}
         for name, buecher in DATEN["verse_je_kapitel"].items()}
SCHLACHTER = VERSE["schlachter"]
PSALMEN, JOEL, MALEACHI = 19, 29, 39
BUCHNAME = {PSALMEN: "Psalm", JOEL: "Joel", MALEACHI: "Maleachi"}

# Welche Quelle fuer welche Sprache steht.
QUELLE = {"en": "kjv", "ru": "synodal", "uk": "ubio", "es": "valera",
          "pt": "almeida"}

# Ein Werk ohne Whisper, ohne Stimmen, ohne Sprachmodell -- nur das, was
# stellen_umrechnen braucht. Wie in fehlformen_test.py.
werk = server.Werk.__new__(server.Werk)
werk.quelle = "de"
werk.glossar = Glossar.laden(config.GLOSSAR_CSV)
werk.zaehlung = zaehlung.Tabelle.laden()


def soll_fuer(buch, kapitel, vers, sprache):
    """(Kapitel, Vers), die die Stellenpruefung fuer diese Stelle in
    dieser Sprache verlangt -- durch den Weg des Betriebs."""
    text = f"Wir lesen {BUCHNAME[buch]} {kapitel},{vers}."
    um = werk.stellen_umrechnen(text, sprache)
    soll = stellenpruefung.sollangaben(
        text, um, lambda nr, name: werk.buchname_in(nr, name, sprache))
    if len(soll) != 1:
        return None
    return soll[0]["kapitel"], soll[0]["vers"]


def der_reihe_nach(verse_je_kapitel):
    """[(Kapitel, Vers), ...] in der Reihenfolge des Buches."""
    return [(k, v) for k, anzahl in enumerate(verse_je_kapitel, 1)
            for v in range(1, anzahl + 1)]


titel("0) Die Zahlen")
pruefe("jede Quelle ist genannt, mit Herkunft", [],
       [n for n in VERSE if not DATEN["quellen"].get(n, "").strip()])
pruefe("fuer jede umgerechnete Sprache gibt es eine", [],
       [sp for sp in QUELLE if QUELLE[sp] not in VERSE])
pruefe("die Datei enthaelt keinen Bibeltext (nur Zahlen und Herkunft)", True,
       all(isinstance(z, int) for b in VERSE.values() for k in b.values()
           for z in k))
pruefe("Schlachter: 150 Psalmen, Joel 4 Kapitel, Maleachi 3",
       [150, 4, 3], [len(SCHLACHTER[b]) for b in (PSALMEN, JOEL, MALEACHI)])
pruefe("geprueft werden genau die Sprachen aus config", sorted(QUELLE) + ["fa"],
       sorted(config.STELLENPRUEFUNG_SPRACHEN, key=lambda s: (s == "fa", s)))


def joel_und_maleachi(sprache):
    """Dieselben Verse in derselben Reihenfolge, nur anders auf Kapitel
    verteilt: der n-te Vers der Schlachter ist der n-te der Zielbibel.
    Das folgt allein aus den Verszahlen -- und muss mit jeder
    Sollangabe uebereinstimmen."""
    ziel = VERSE[QUELLE[sprache]]
    for buch in (JOEL, MALEACHI):
        hier, dort = der_reihe_nach(SCHLACHTER[buch]), \
            der_reihe_nach(ziel[buch])
        pruefe(f"{BUCHNAME[buch]}: gleich viele Verse "
               f"({len(hier)}), anders verteilt "
               f"({SCHLACHTER[buch]} -> {ziel[buch]})",
               [len(hier), True],
               [len(dort), SCHLACHTER[buch] != ziel[buch]])
        falsch = [f"{k},{v}: soll {s}, Quelle {d}"
                  for (k, v), d in zip(hier, dort)
                  if (s := soll_fuer(buch, k, v, sprache)) != d]
        pruefe(f"{BUCHNAME[buch]}: jede der {len(hier)} Sollangaben steht "
               f"so in der Quelle", [], falsch)


def psalmen_mit_versatz(sprache):
    """Englische Zaehlung: die Ueberschrift ist kein Vers. Ein Psalm
    mit Ueberschrift hat dort einen oder zwei Verse weniger, und jeder
    Vers rueckt um so viel nach vorn."""
    ziel = VERSE[QUELLE[sprache]][PSALMEN]
    pruefe("150 Psalmen, dieselben Nummern", 150, len(ziel))
    falsch, ohne, versaetze = [], 0, set()
    for nummer, (hier, dort) in enumerate(zip(SCHLACHTER[PSALMEN], ziel), 1):
        versatz = hier - dort
        versaetze.add(versatz)
        for v in range(1, hier + 1):
            soll = soll_fuer(PSALMEN, nummer, v, sprache)
            if v <= versatz:
                # Der Vers IST die Ueberschrift. Dort gibt es ihn
                # nicht; verlangt wird, was dasteht (nichts umgerechnet).
                ohne += 1
                erwartet = (nummer, v)
            else:
                erwartet = (nummer, v - versatz)
            if soll != erwartet:
                falsch.append(f"{nummer},{v}: soll {soll}, Quelle {erwartet}")
    pruefe("der Versatz ist 0, 1 oder 2 -- die Laenge einer Ueberschrift",
           {0, 1, 2}, versaetze)
    pruefe("jede der 2527 Sollangaben steht so in der Quelle", [], falsch)
    pruefe("   davon Ueberschriften ohne Gegenstueck (nicht umgerechnet)",
           2527 - sum(ziel), ohne)


titel(f"1) Englisch -- {DATEN['quellen']['kjv']}")
joel_und_maleachi("en")
psalmen_mit_versatz("en")

titel(f"2) Russisch -- {DATEN['quellen']['synodal']}")
joel_und_maleachi("ru")
# Die Synodalbibel zaehlt die Psalmen wie die Septuaginta: 9 und 10
# sind dort EIN Psalm, 114 und 115 auch, 116 und 147 sind geteilt.
# Dazwischen ist die Nummer um eins kleiner, der Vers bleibt.
synodal = VERSE["synodal"][PSALMEN]
umgerechnet, falsch, bleibt = 0, [], []
for nummer, hier in enumerate(SCHLACHTER[PSALMEN], 1):
    ziele = {soll_fuer(PSALMEN, nummer, v, "ru")[0]
             for v in range(1, hier + 1)}
    if ziele == {nummer}:
        bleibt.append(nummer)
        continue
    umgerechnet += 1
    dort = ziele.pop() if len(ziele) == 1 else None
    if dort != nummer - 1 or synodal[dort - 1] != hier:
        falsch.append(f"Psalm {nummer} -> {dort}")
    falsch += [f"{nummer},{v}" for v in range(1, hier + 1)
               if soll_fuer(PSALMEN, nummer, v, "ru") != (nummer - 1, v)]
pruefe("umgerechnete Psalmen: Nummer minus eins, gleich viele Verse, "
       "jeder Vers bleibt", [], falsch)
pruefe("   das sind 132 von 150", 132, umgerechnet)
# Was NICHT umgerechnet wird, und warum -- jeder Grund an den Zahlen.
pruefe("nicht umgerechnet: 1-8, 9, 10, 114-116, 142, 147-150",
       list(range(1, 11)) + [114, 115, 116, 142, 147, 148, 149, 150], bleibt)
pruefe("   1-8 und 148-150: dort dieselbe Nummer, gleich viele Verse", [],
       [n for n in list(range(1, 9)) + [148, 149, 150]
        if synodal[n - 1] != SCHLACHTER[PSALMEN][n - 1]])
pruefe("   9 und 10 sind dort EIN Psalm (21 + 18 = 39)", 39, synodal[8])
pruefe("   114 und 115 auch (8 + 18 = 26, Synodal 113)", 26, synodal[112])
pruefe("   116 ist dort geteilt (Synodal 114 und 115: 8 + 10 Verse gegen "
       "19) -- kein Vers fuer Vers", [19, 8, 10],
       [SCHLACHTER[PSALMEN][115], synodal[113], synodal[114]])
pruefe("   147 auch (20 = 11 + 9, Synodal 146 und 147)",
       20, synodal[145] + synodal[146])
pruefe("   142: Synodal 141 hat einen Vers weniger (8 gegen 7) -- "
       "kein Vers fuer Vers, also bleibt es", [8, 7],
       [SCHLACHTER[PSALMEN][141], synodal[140]])

titel(f"3) Ukrainisch -- {DATEN['quellen']['ubio']}")
joel_und_maleachi("uk")
# Ohienko zaehlt die Psalmen hebraeisch, wie die Schlachter: nichts
# wird umgerechnet.
ubio = VERSE["ubio"][PSALMEN]
pruefe("150 Psalmen, dieselben Nummern", 150, len(ubio))
pruefe("kein Psalmvers wird umgerechnet", [],
       [f"{n},{v}" for n, hier in enumerate(SCHLACHTER[PSALMEN], 1)
        for v in range(1, hier + 1)
        if soll_fuer(PSALMEN, n, v, "uk") != (n, v)])
anders = [n for n, (a, b) in enumerate(zip(SCHLACHTER[PSALMEN], ubio), 1)
          if a != b]
pruefe("148 Psalmen haben dieselbe Verszahl; anders nur 7 und 13", [7, 13],
       anders)
print("         In Psalm 7 und 13 ist je ein Vers anders geteilt (belegt in")
print("         werkzeuge/zaehlung_bauen.py). Dort kann eine Angabe um eins")
print("         danebenliegen; umgerechnet wird sie nicht.")

titel(f"4) Spanisch -- {DATEN['quellen']['valera']}")
pruefe("zaehlt in Psalmen, Joel und Maleachi Kapitel fuer Kapitel wie die "
       "King James", VERSE["kjv"], VERSE["valera"])
joel_und_maleachi("es")
psalmen_mit_versatz("es")

titel(f"5) Portugiesisch -- {DATEN['quellen']['almeida']}")
pruefe("zaehlt in Psalmen, Joel und Maleachi Kapitel fuer Kapitel wie die "
       "King James", VERSE["kjv"], VERSE["almeida"])
joel_und_maleachi("pt")
psalmen_mit_versatz("pt")

titel("6) Persisch -- KEINE Quelle, also keine Umrechnung")
pruefe("fa steht in keiner Zaehlung", False,
       "fa" in zaehlung.ZAEHLUNG_JE_SPRACHE)
pruefe("fa wird trotzdem geprueft", True,
       "fa" in config.STELLENPRUEFUNG_SPRACHEN)
pruefe("jede Sollangabe ist die Angabe, wie sie gesagt wurde", [],
       [f"{BUCHNAME[b]} {k},{v}" for b in (PSALMEN, JOEL, MALEACHI)
        for k, v in der_reihe_nach(SCHLACHTER[b])
        if soll_fuer(b, k, v, "fa") != (k, v)])
pruefe("und nichts davon gilt als umgerechnet", [],
       werk.stellen_umrechnen("Joel 3,1, Maleachi 3,23, Psalm 51,12", "fa"))
print("         OFFEN: Welche Zaehlung persische Bibeln bei Joel und Maleachi")
print("         haben, ist nicht belegt. Zaehlen sie wie die englischen,")
print("         nennt die Uebersetzung dort eine Stelle, die der Zuhoerer")
print("         anders findet -- gesagt wie auf Deutsch, aber nicht falsch")
print("         uebertragen. Zu klaeren im Testmonat, mit einem Zuhoerer und")
print("         seiner Bibel.")

print()
if FEHLER:
    print(f"{ROT}{FEHLER} Fehler.{AUS}")
    sys.exit(1)
print(f"{GRUEN}Alle Faelle wie erwartet.{AUS}")
