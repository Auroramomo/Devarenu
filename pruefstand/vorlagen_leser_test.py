#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Findet jeder Leser einer Unit-Vorlage sie dort, wo er sucht? (0.6.1)

    .venv/bin/python pruefstand/vorlagen_leser_test.py

Vier Dateien lesen die Vorlagen: aktualisierung.sh (bei jedem Update),
dienst.sh (Ersteinrichtung), llama_einrichten.py und systemcheck.py.
Drei davon ueberspringen eine Vorlage, die sie nicht finden, ohne ein
Wort: "[ -f ... ] || continue" in aktualisierung.sh, "continue" in
systemcheck.py. Ein falscher Pfad bricht dort nichts -- es werden nur
nie wieder Units geschrieben oder verglichen.

Darum liest dieser Pruefstand den Pfad aus dem Text des Lesers, so wie
der Leser ihn zusammensetzt, und sieht nach, ob dort eine Datei liegt.
Er weiss nicht, in welchem Ordner die Vorlagen liegen sollen; er
verlangt nur, dass Leser und Ablage zusammenpassen. Darum gilt er vor
und nach dem Umzug nach system/.

Jede Stelle wird gezaehlt. Findet das Muster weniger oder mehr Stellen
als erwartet, ist der Pruefstand rot: dann hat sich der Leser veraendert,
und ein Pruefstand, der eine umgebaute Stelle nicht mehr sieht, waere
selbst ein stiller Ueberspringer.
"""

import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent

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


def ohne_kommentare(text):
    """Kommentarzeilen werden leer, die Zeilennummern bleiben."""
    return "\n".join("" if z.lstrip().startswith("#") else z
                     for z in text.splitlines())


def zeile(text, stelle):
    return text.count("\n", 0, stelle) + 1


# Jeder Leser liefert [(Zeile, Pfad relativ zum Projektordner), ...].
# Der Projektordner ist bei allen vier derselbe: aktualisierung.sh und
# dienst.sh setzen ORDNER auf ihren eigenen Ort, llama_einrichten.py
# BASIS, systemcheck.py config.BASIS.

def leser_aktualisierung(text):
    funde = []
    # Die beiden Schleifen ueber "unit:vorlage"-Paare. Der Name steht im
    # Paar, der Ordner im Ausdruck "$ORDNER/<ordner>$vorlage" -- je
    # Schleife zweimal: [ -f ... ] und sed.
    for schleife in re.finditer(r"for paar in (.*?)\n\s*done\b", text, re.S):
        rumpf = schleife.group(1)
        namen = re.findall(r'"[^":]+:([^"]+\.vorlage)"', rumpf)
        for ausdruck in re.finditer(r'"\$ORDNER/([^"$]*)\$vorlage"', rumpf):
            z = zeile(text, schleife.start(1) + ausdruck.start())
            funde += [(z, ausdruck.group(1) + n) for n in namen]
    # Die udev-Regel, mit festem Namen.
    for m in re.finditer(r'"\$ORDNER/([^"$]*stick\.udev\.vorlage)"', text):
        funde.append((zeile(text, m.start()), m.group(1)))
    return funde


def leser_dienst(text):
    funde = []
    # "$ORDNER/<pfad>.vorlage": sed, cp und die Probe vor dem Schreiben.
    for m in re.finditer(r'"\$ORDNER/([^"$]+\.vorlage)"', text):
        funde.append((zeile(text, m.start()), m.group(1)))
    # Die Listen "for datei in ...; do [ -f "$ORDNER/$datei" ]".
    for liste in re.finditer(
            r'for datei in ([^;]*); do\s*\n\s*\[ -f "\$ORDNER/\$datei" \]',
            text):
        for m in re.finditer(r"[^\s\\]+\.vorlage", liste.group(1)):
            funde.append((zeile(text, liste.start(1) + m.start()),
                          m.group(0)))
    # Die Unit selbst: sed mit einem Pfad relativ zum Arbeitsordner.
    # Der ist der Projektordner, weil dienst.sh dorthin wechselt.
    if re.search(r'^cd "\$ORDNER"$', text, re.M):
        for m in re.finditer(r'\|g" ([^\s"$]+\.vorlage)\)"', text):
            funde.append((zeile(text, m.start()), m.group(1)))
    return funde


def teile_zu_pfad(teile):
    return "/".join(re.findall(r'"([^"]+)"', teile))


def leser_llama(text):
    funde = []
    if not re.search(r"^BASIS = Path\(__file__\)\.resolve\(\)\.parent$",
                     text, re.M):
        return funde
    for m in re.finditer(r'BASIS((?:\s*/\s*"[^"]+")+)', text):
        pfad = teile_zu_pfad(m.group(1))
        if pfad.endswith(".vorlage"):
            funde.append((zeile(text, m.start()), pfad))
    return funde


def leser_systemcheck(text):
    funde = []
    m = re.search(r"^def _units_veraltet\(.*?(?=^def )", text, re.S | re.M)
    if not m or "ordner = Path(config.BASIS)" not in m.group(0):
        return funde
    rumpf = m.group(0)
    namen = re.findall(r'\(\s*"[^"]+",\s*"([^"]+\.vorlage)"\s*\)', rumpf)
    for q in re.finditer(
            r'quelle\s*=\s*ordner((?:\s*/\s*"[^"]+")*)\s*/\s*vorlage\b', rumpf):
        ordner = teile_zu_pfad(q.group(1))
        z = zeile(text, m.start() + q.start())
        funde += [(z, f"{ordner}/{n}" if ordner else n) for n in namen]
    return funde


# Datei, Leser, wie viele Stellen er heute hat.
#   aktualisierung.sh: 4 + 5 Paare, je zweimal; die udev-Regel dreimal
#   dienst.sh: 10 Pfade mit $ORDNER, 4 + 5 in den Listen, 1 sed
LESER = [
    ("aktualisierung.sh", leser_aktualisierung, 2 * 4 + 2 * 5 + 3),
    ("dienst.sh", leser_dienst, 10 + 9 + 1),
    ("llama_einrichten.py", leser_llama, 1),
    ("systemcheck.py", leser_systemcheck, 5),
]


def fehlende(da):
    """{Datei: [(Zeile, Pfad), ...]} -- was ein Leser nicht findet."""
    aus = {}
    for datei, leser, _ in LESER:
        text = ohne_kommentare((WURZEL / datei).read_text(encoding="utf-8"))
        aus[datei] = [(z, p) for z, p in leser(text) if not da(p)]
    return aus


def liegt_da(pfad):
    return (WURZEL / pfad).is_file()


titel("1) Jeder Leser hat so viele Stellen wie erwartet")
for datei, leser, erwartet in LESER:
    text = ohne_kommentare((WURZEL / datei).read_text(encoding="utf-8"))
    pruefe(f"{datei}: Stellen, die eine Vorlage lesen", erwartet,
           len(leser(text)))

titel("2) Jede Vorlage liegt dort, wo ihr Leser sucht")
for datei, funde in fehlende(liegt_da).items():
    pruefe(f"{datei}: alle gefunden", [], funde)

titel("3) Der Pruefstand sieht es, wenn eine fehlt")
# Ohne echten Umzug: dieselbe Suche, nur dass eine Vorlage als fehlend
# gilt. Ein Pruefstand, der nie rot werden kann, prueft nichts.
for weg, leser_dateien in (
        ("devarenu-update.timer.vorlage", ["aktualisierung.sh", "dienst.sh"]),
        ("devarenu.service.vorlage",
         ["aktualisierung.sh", "dienst.sh", "systemcheck.py"]),
        ("devarenu-llama.service.vorlage", ["llama_einrichten.py"]),
        ("stick.udev.vorlage", ["aktualisierung.sh", "dienst.sh"])):
    funde = fehlende(lambda p, weg=weg: Path(p).name != weg and liegt_da(p))
    pruefe(f"ohne {weg}: rot bei", leser_dateien,
           sorted(d for d, f in funde.items() if f))

print()
if FEHLER:
    print(f"{ROT}{FEHLER} Fehler.{AUS}")
    sys.exit(1)
print(f"{GRUEN}Alle Faelle wie erwartet.{AUS}")
